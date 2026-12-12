# The merge gate

## Part one: the procedure

Only the orchestrator merges. For each finished PR, from the main checkout, in order:

1. **Read the PR's verification claims**: its description, its diff, and whatever it
   says it ran. There may be no CI at all: a from-scratch automatic test run costs real
   money for marginal benefit once a local gate exists, so treat "the gate" as whatever
   the worker ran plus whatever you re-run yourself. Nothing downstream catches what this
   step misses. A release ships whatever builds, gated by the same local commands you're
   running here. Re-verify anything touching shared code or a server.

2. **Verify the sign-off language.** Don't presume fabrication, and don't presume good
   faith either: [provenance](provenance.md) has the full rule and the recovery order.
   Hold the merge while a claim is unconfirmed; phrase the check as confirmation, not
   accusation.

3. **Merge, pull, and re-verify on the merged tree**, not on the branch. A textually
   clean merge can still be semantically broken (part two below), so the gate that
   matters runs after the merge exists, not before:

   ```sh
   gh pr merge <N> --squash                    # github
   glab mr merge <N> -y --auto-merge=false     # gitlab: see the warning below
   ```

   **`glab mr merge` schedules an auto-merge by default whenever a pipeline is
   running.** It returns success and merges nothing; the merge fires later, if CI
   goes green, with nobody watching. Every step after this one then runs against a
   main branch that never received the change: the re-verify reports green for the
   code that was already there, and the ancestry check below has no commit to look
   for, so the one safety net reads as a tooling error instead of a caught bug.
   `--auto-merge=false` on every merge. More GitLab differences of this kind are in
   [trackers.md](trackers.md#gitlab-the-parts-that-are-not-a-rename).

   - The build plus the typechecker, after **every** merge. This is the only step that
     catches an interface break or a disallowed import into a shared module.
   - The full unit suite **per merge batch, not per PR.** Merging a batch of unrelated
     changes and gating once is the same evidence for a fraction of the wall-clock cost.
     Gate a PR **individually** instead of batching it when it touches the shared graph,
     touches a server, touches a file another in-flight PR also edits, or **widens a
     shared type or renames a shared symbol**: that last case is part of what makes
     part two worth reading.
   - Affected e2e when the PR moves a UI flow, or crosses another PR in a shared entry
     file (main wiring, the root HTML shell, the global stylesheet).
   - The full browser suite runs **once, at wind-down**, never per merge.

   If the PR added dependencies, install them in the main checkout too. That's what
   every worktree resolves against.

Three checks a merge tool will not do for you, because they read as healthy on exactly
the branch that is broken:

**A green merge is not proof the code is on the main branch.** A PR opened against
another worker's branch merges into *that* branch, not into main. If the base PR merged
to main first, the base branch is now dead weight: the tool still reports the stacked PR
"merged," and its closing keyword still closes the issue, while the commits are nowhere
on main. This has shipped a silent hole more than once in a single round. After every
merge, check ancestry explicitly:

```sh
# github
sha=$(gh pr view <N> --json mergeCommit -q .mergeCommit.oid)
# gitlab: squashing puts the sha in a different field, and merge_commit_sha is then null
sha=$(glab api projects/:fullpath/merge_requests/<N> \
        | jq -r '.merge_commit_sha // .squash_commit_sha')

git merge-base --is-ancestor "$sha" origin/main
```

An empty or `null` sha is its own verdict, and on GitLab the likeliest cause is the
auto-merge default above: nothing has merged yet. Treat it as "not on main," never as
a check that didn't apply.

If it fails, cherry-pick the merge commit onto main (`-m 1` for the merge parent),
re-gate the cherry-pick, push, and reopen or re-close the issue against what's actually
true, not what the tool printed.

**The API cannot tell you whether a PR is stale, and it looks like it can.** A "mergeable"
flag, a clean merge state, and a base SHA can all read healthy on a branch that hasn't
seen main in twenty merges. The base SHA field is the base **branch's current head**, not
the point where the PR actually branched off, so comparing it to main's current head is
a tautology that passes for every PR, fresh or not, and "mergeable" only answers "would
this apply," which a stale branch usually would. Nothing in the API exposes the real
merge base. Ask git instead, against the **pushed** ref:

```sh
git fetch origin -q
git merge-base --is-ancestor origin/main origin/<branch>; rc=$?
case $rc in
  0) echo FRESH ;;
  1) echo STALE ;;
  *) echo "CHECK BROKE (rc=$rc)" ;;
esac
```

Capture the exit code explicitly and branch on a three-way case, never
`command && echo FRESH || echo STALE`. That shorthand prints STALE when the *check itself*
errors (a bad ref, an unfetched branch, a shell word-splitting bug), and a broken check
then reads identically to a real stale verdict. And make the merge **conditional on the
answer** (`if [ "$rc" = 0 ]; then <merge> …`), never a merge that runs regardless with
a verdict printed next to it for the record. A verdict that doesn't gate anything is
decoration.

**Mergeable is textual, not semantic.** The classic trap is a rename: one PR renames a
helper; a second PR, last synced before the rename, adds a fresh call to the old name;
the tool merges both green because neither hunk textually conflicts, and main now calls a
helper that no longer exists. This is exactly why the re-verify in step 3 is
non-negotiable: a clean merge state has nothing to say about whether the result runs.

When merging one of several stacked or parallel PRs causes a later one to conflict, wait
roughly twenty seconds and re-check. The merge tool often reports an intermediate
"unknown" state while it recomputes, then auto-merges disjoint hunks on its own. If it's
a genuine conflict, send the resolution to whoever owns that branch's context rather than
resolving it blind, with a summary of what landed on main since they branched. The branch
name is the routing table: under `<agent>/<issue>-<slug>` its first segment **is** the
herdr agent name, so the routing is `herdr agent prompt <first segment> "…"` with nothing
to look up in between.

**Bounce a stale PR to its owner once. After that, resolve it yourself.** In a busy round
the owner re-syncs correctly and is stale again by the time they finish, because two more
PRs merged in the meantime, bouncing repeatedly just loops. To resolve it yourself:
check out the pushed branch into a throwaway local name, merge main into it, re-run the
gate there, push that result back onto the PR's branch, then merge. Choose bounce vs.
resolve on what kind of conflict it is: **bounce when the conflict is semantic** and the
owner holds context you don't have; **resolve when it's a clean auto-merge and only the
base moved**: nothing about it needs their judgment.

**Fix forward, and push immediately.** A small orphaned-reference fix (the rename trap,
an obviously dead import) is the orchestrator's to make and commit directly on main
rather than routing back through an owner who has moved on to other work. Push it right
away: a merge advances the shared remote, so a fix committed locally but not yet pushed
means the *next* merge lands on the pre-fix remote state, which both diverges your local
tree from origin and leaves origin broken with nothing to catch it, since there's no
automatic gate watching the remote.

**Falsify a fix-forward before pushing it.** Fixing forward at speed is exactly how you
trade a red main for an intermittently red one, which is strictly worse: an intermittent
failure passes the gate that would have caught a deterministic one. If the fix asserts
something about a value that's chosen by randomness or a pool, don't trust one green run:
probe the actual distribution (print the value in a way the test framework won't
swallow) and deliberately break the code to confirm the assertion goes red before you
trust it going green.

## Part two: what a green branch does not prove

The general statement first: **a test can depend on your change without importing
anything you touched.** A typechecker only sees imports. The four mechanisms below don't
go through imports at all, which is why a type-check-and-unit-test-per-PR regime can be
honestly green on both sides and still break at the merge.

**Two independently green PRs break each other.** The shape to expect: a symbol one PR
*widens* and another PR *newly calls*, or a constant one PR *stops emitting* and another
*starts depending on*. Neither author can see it: the conflicting change doesn't exist
on their branch, and neither PR's own verification is dishonest. This is why the
build-plus-typecheck step in part one runs after **every** merge rather than being folded
into a batched unit-test pass: it's the only check positioned to see the combination.

**A roll call breaks on adoption changes, and it's rarely near your diff.** A "roll call"
here means a test that enumerates the adopters of some shared seam **by name**: a shared
config object, a registry, an allowlist test. Such a test reds on a PR that adds, renames,
or *drops* an adopter, and dropping one breaks it exactly as surely as adding one does. A
targeted or scoped test run keyed on keywords from the diff will not catch this, because
the enumerating test lives wherever the seam's owner put it, often nowhere near the
directory you touched. Before merging a PR that changes who adopts a shared seam, grep
the test suite for the seam's name:

```sh
grep -rn '<seam-name>' --include='*.test.ts' .
```

**A roll call that walks module structure instead of a name list is invisible to that
grep.** Some roll calls don't enumerate adopters by string at all; they derive the set by
reading the import graph or scanning for a syntactic pattern (an `await`, a particular
call shape) across files. Such a test names none of its adopters, so grepping for a seam
name finds nothing, even though the test exists and will red. Any PR that moves an
`await`, turns a static import into a dynamic one, or relocates a call between modules
(every consolidation refactor does this) needs the **structural test subset** run
regardless of what the name-grep turned up. Naming a fixed handful of "the structural
tests" by hand in your own notes reproduces the exact defect this section is about, one
level up: a hand-maintained list goes stale the moment a new structural test is added
elsewhere and nobody remembers to list it. Prefer (or build, if this codebase lacks one) a
derived structural subset: a test-runner filter keyed on what a tree-reading test
actually does (reads the filesystem, walks a module manifest) rather than on a
maintained roster of filenames, so a census added later is picked up automatically.

**Exact-arity mock assertions break on a purely additive change.** A mock assertion
library's "called with these arguments" checks are typically exact-arity: adding a new
*optional* parameter to a function is backward compatible by construction (every call
site still compiles, nothing behaves differently, the type checker has nothing to flag),
and it still reddens every existing mock expectation on that symbol, because the
recorded call now carries one more argument than the expectation lists. This defeats both
checks above: the breaking file enumerates no adopters (so the seam-name grep misses it)
and it isn't a shape change (so the structural subset misses it too), and it's invisible
to the author because the widened signature genuinely is safe. Before merging a PR that
widens any signature, even additively, even optionally, grep for exact-arity mock
assertions on that symbol:

```sh
grep -rn 'toHaveBeenCalledWith' --include='*.test.ts' . | grep '<symbol>'
```

The same applies to any "called exactly once with" variant and to any destructure of
recorded call arguments that indexes past the old arity.

**A copy change reddens tests that quote the copy.** Renaming a player-facing string
breaks whichever test pinned the *old* wording as a literal, and that test is very
often not the one that imports the string catalog or tests the copy itself; it can be a
completely unrelated test (a pricing test, a state-machine test) that happened to assert
against the rendered string as an incidental check. Grep the English values you're
changing across the test suite, not the key you're changing them under:

```sh
grep -rn '<old-copy-value>' --include='*.test.ts' .
```

When you fix a hit like this, don't just re-type the new wording into the assertion:
point the assertion at the catalog entry instead of a literal. The claim such a test is
actually trying to make is "labelled with its real text," which survives the next rename;
a re-typed literal just re-arms the same trap. Falsify the fix afterward: change the
lookup key and confirm the assertion still catches a real drift.

**A fixture that quotes a shape breaks when a field is removed, not added.** This one is
distinct in direction. The other three all break on something you *added* or *renamed*,
so your diff shows you the new thing to grep for. Removing a field from a wire type or a
stored shape can break a fixture that uses the *same* literal object both as the input it
feeds a parser and as the expected output it asserts the parse equals, so a field the
producer stopped emitting makes the fixture disagree with itself, off by exactly one
field, with no import between the two files and nothing for a typechecker to say (the
fixture is an untyped object literal). The string to grep for here is not in your diff's
added lines at all: it's only in the removed lines, and it's a field name, not a symbol:

```sh
grep -rn '<removed-field-name>' --include='*.test.ts' .
```

Expect the hits to be self-referential fixtures rather than assertions about the module
you actually changed.

**What ties all four together, because the specific greps will keep multiplying:** ask
what a test would have written down about the thing you just changed (added *or*
removed), and grep for that. Arity, module shape, quoted copy, and a quoted fixture are
four ways a test can depend on something by *describing* it rather than importing it;
there will be a fifth.

Two operational rules sit beside the mechanisms above:

**A piped gate command reports the pipe's exit code, not the gate's.** Piping a test
runner's output through a truncating filter (`| tail -40`, `| head`) can exit `0` because
the filter succeeded, even when the test run underneath it failed. Never trust the exit
status of a piped test command: read the actual "N passed / N failed" line in the
output. And never pipe a failing run through `tail` inside a redirect: that discards the
failure text and the trace pointer, and a passing re-run afterward then overwrites
whatever was left, so the one time you needed the log, it's gone.

**The full-suite wind-down gate exists because per-PR affected e2e structurally cannot
catch cross-PR breakage.** Two concrete shapes, both real: **positional selectors**, one
PR adds or reorders elements ahead of an existing one in a shared list or row; a
*different* spec, belonging to a *different* feature, that selects "the first button in
this row" now silently clicks the wrong element, while the PR's own spec (which selects
by label, or doesn't share the row) passes clean. And **rendered string formats**: one
PR changes how a value renders (a duration format, a timestamp format) and dutifully
updates the spec that already covers that screen, but two *other* specs elsewhere assert
the same rendered field against the old pattern and nobody thought to check them because
they don't touch the changed screen. When a PR adds or reorders elements in a shared
list, or changes a rendered string's format, grep every spec in the suite, not just the
ones the PR's own change touches, for positional selectors (`.first()`, `.nth(`, an
nth-child accessor) and for the old format string.
