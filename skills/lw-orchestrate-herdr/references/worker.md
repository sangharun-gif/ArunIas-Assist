# The worker contract

This is the standing brief a dispatched worker reads before touching an issue. A
dispatch names only what is issue-specific: the number, the decisions already
settled, the sibling issues running alongside it. Everything about *how* to behave
(how to verify, how much to say, when to ask and when to decide) lives here, once,
so the dispatch prompt never has to repeat it.

## Read the issue yourself

Don't work from the dispatch summary alone. Read the issue **and its thread**
directly: `gh issue view <N> --comments`, or `glab issue view <N> --comments`. The
thread is not optional. A decision already recorded as a comment is invisible in the
body, and building from the body alone is how a worker delivers the thing that was
explicitly ruled out a week ago.

If your tracker's CLI view command is unreliable (some choke on unrelated project
metadata before printing the body), fall back to the tracker's raw API and pull the
body and comments as plain text ([trackers.md](trackers.md#the-operations) has both
spellings). A summary written by someone else has already dropped detail you may
need.

## Confirm the issue is marked taken

Your second act, before you branch and before you think about the work. The board
carries a label meaning *an agent is actively on this* (`in-progress`, or whatever
the project calls it). Read the issue's labels; if it isn't there, add it:

```sh
gh issue view <N> --json labels -q '.labels[].name'      # github
glab api projects/:fullpath/issues/<N> | jq -r '.labels[]'  # gitlab
# missing? then:
gh issue edit <N> --add-label in-progress
glab issue update <N> --label in-progress
```

The orchestrator already claimed the issue for you at dispatch, so most of the time
this reads back as already-labelled and costs one call. Do it anyway, for two
reasons. **A label edit can fail silently**, and the orchestrator's write is
unwitnessed: nothing downstream notices until a scouting pass reads the issue as
free and hands it to a second agent. And your check is the only one made by
something that has *actually picked the issue up*, and the orchestrator's claim was
made when it sent a message, which is not the same event, since a dispatch can be
swallowed by a paste chip or a modal without landing.

Adding a label that is already present is a no-op, so the two writes cannot
conflict. If you find yourself removing this label, stop: taking it off is the
orchestrator's call, because the case that needs it (a worker that died) is exactly
the case where you are not around to make it.

## Brainstorm before you build

For a non-trivial feature, run a structured design pass (explore intent, options,
and tradeoffs) before writing code. Design happens in-session, in the conversation
with whoever's watching your pane; it does not get checked in as a separate spec
file living alongside the code.

## Sync, then branch

Fetch and branch from the shared upstream default branch, never from a sibling's
branch. A worktree that starts from someone else's in-flight branch inherits their
unmerged state and their eventual conflicts.

**Your name is not your branch.** You are a standing agent slot, reused for issue
after issue, and `park/<your name>` is your *parking* branch: where your worktree
sits between issues, and what the orchestrator resets you onto when this issue is
done. Never commit on it. Branch your work as
`<your name>/<issue>-<short slug>`, e.g. `ben/142-stale-labels`:

```sh
git fetch origin -q
git switch -c "<your name>/<issue>-<slug>" origin/<default branch>
```

The failure to avoid is quiet, because your parking branch is already checked out
when you arrive: committing without switching first lands the work there, looks
completely normal, and surfaces only at reset time, when the orchestrator's
`checkout -B` would orphan your commits. If you catch yourself having done it, move
the commits onto your work branch before pushing anything.

## Stay inside your worktree

Confirm your working directory is inside your own worktree before you start editing,
and use worktree-rooted paths. An absolute path built from the repo root can resolve
to the *main* checkout instead of your worktree and silently leak your edits there.
You won't see it happen, and it produces two copies of the same change history.

Your worktree lives outside the repo (`~/.herdr/worktrees/<repo>/<your name>` unless the
project moved it), so "inside the repo" is not the same test as "inside my worktree":

```sh
git rev-parse --show-toplevel      # must be your worktree, not the main checkout
```

Stage explicit paths you changed. **Never stage everything in one shot** (`add -A`,
`add .` or equivalent): a worktree's dependency directories are frequently not
covered by the top-level ignore file the way the main checkout's are, so a blanket
stage commits a symlink or a vendored tree that has no business in your diff.

Never touch the orchestrator-owned planning file (whatever tracks the round's task
list). If it shows up in your working tree's status, that's a sign something staged
too broadly: revert it, don't commit it. A worker that committed it once broke the
orchestrator's own pull on the main checkout, because the orchestrator's local,
uncommitted copy of that file would have been silently overwritten by the merge.

## You are in a herdr workspace, and it is not yours to rearrange

The round runs on herdr, which gave you a workspace, a pane and a name. Your own address is
in the environment (`$HERDR_WORKSPACE_ID`, `$HERDR_PANE_ID`), and none of it needs your
attention while you work.

Four things do:

- **Your herdr name is your identity for the round.** It is how the orchestrator addresses
  you and it is the first segment of your branch. Never `herdr agent rename` yourself:
  nothing else in the round learns the new name, and every message aimed at you stops
  arriving.
- **Don't close what you didn't create**, and never run `herdr server stop`. It takes down
  the server, every sibling's pane and their uncommitted work with it.
- **Stay out of your siblings' workspaces.** You can see them; that is not permission. A
  prompt sent straight to another worker routes around the orchestrator, and two sources of
  instruction with no signature between them is precisely the failure
  [provenance](provenance.md) is about.
- **Don't start agents.** Delegating your issue to a second agent you launched yourself
  produces work nobody assigned, in a slot nobody is watching, on quota nobody budgeted.

## Follow the project's own rules

Whatever the project's own agent-facing style and architecture rules say, they apply
to you exactly as if you were working solo: build UI (or whatever the domain
equivalent is) only from its existing component library rather than one-off markup,
keep shared/portable logic free of platform-specific dependencies, put every
user-facing string through its localization pipeline in every language the project
supports, run new copy through whatever house-voice pass it defines, and update the
docs a change touches. None of this is worker-specific. It's the same bar the
project holds every contributor to.

## Verify before "done"

**Your gate is not the full test suite.** It's the build, the typechecker, a
**targeted** run of the unit tests for the files you actually touched, the
project's structural/census subset, and the affected end-to-end coverage when a
user-facing flow changed. The full suite is the *orchestrator's* merge gate, run
once on the merged tree, not yours.

Two reasons that split holds, not one:

- A full run mostly **re-proves** what your targeted run already showed. You changed
  three files; running every test in the repository doesn't tell you more about
  those three files than running their own tests did.
- Several workers each running the full suite **at once, on one shared box**, is a
  measured way to manufacture failures that have nothing to do with anyone's code.
  One round pushed load past 30 on an eight-core machine this way, and multiple
  otherwise-unrelated suites "failed" purely from CPU contention: a false signal
  that then costs a re-run, on top of the CPU time already wasted.

### The structural subset exists for a reason a targeted run cannot reach

A codebase-wide "census" subset, tests whose subject is the *shape of the tree*
rather than any one file's behavior (a naming convention held everywhere, a
registry that's supposed to be exhaustive, a directory listing invariant), reds on
files your diff never opened. That's not a bug in the subset; it's the point of it.
A targeted run scoped to the files you touched is structurally incapable of catching
a violation that lives in a file three directories away, so the census subset is not
optional padding on your gate: it's the only member of it that can catch that class
of break at all. Expect it to be small and fast (tens of seconds, not minutes) if the
project maintains it properly; if it's slow, that's worth flagging, not skipping.

### A synchronous, CPU-bound test cannot be rescued by a bigger timeout

If a test drives a synchronous, CPU-heavy routine (a solver, a prover, an exhaustive
search), raising its timeout does not help once the routine is genuinely too slow.
The test runner only records the timeout once the blocking call *returns*, so the
failure you see reads as something like "timed out in 20000ms" sitting next to an
actual elapsed time of "29795ms". The gap between those two numbers is the whole
tell: the runner wasn't late to notice, the work was already long finished by the
time it noticed.

The only lever that works is doing less work, specifically narrowing what's
allowed to *enter* the expensive routine rather than cutting the routine's own
per-item budget. Dropping wasteful candidates before they reach the search is safe
because it doesn't weaken the routine on the inputs it still processes; capping the
routine's internal budget instead weakens it uniformly, including on the inputs you
actually care about.

### Private ports, assigned not chosen

If your verification needs to spin up real servers (an end-to-end run against a dev
server and an API, for instance), take **private ports** rather than queuing for
shared ones. Start your own instances and turn off any "reuse an existing server"
behavior, so a sibling's running server can never be what you just verified against.

**The port numbers are assigned per agent, not chosen by the agent.** Letting each
worker pick a plausible-looking number reproduces exactly the hazard private ports
exist to remove: two agents that each pick a number silently test each other's tree,
with no clash to announce that anything went wrong. Use the row assigned to you; a
new agent takes the next free pair and adds its own row.

| agent | web port | api port |
|---|---|---|
| `<name-1>` | 52<NN> | 88<NN> |
| `<name-2>` | 52<NN> | 88<NN> |
| `<name-3>` | 52<NN> | 88<NN> |
| `<name-4>` | 52<NN> | 88<NN> |
| orchestrator | 52<NN> | 88<NN> |

Read the actual pass/fail count out of the tool's own output. Never trust a piped
command's exit code as a stand-in for reading the line that says what happened.

### The production-bundle gate is a single, repo-wide slot

A production or preview verification run that deliberately **refuses to adopt an
existing server** (strict on its port, no reuse of whatever's already listening)
is not a per-worker concern; it's a repo-wide slot, because two such runs at once
are a guaranteed collision, not a flake. That refusal is deliberate: it's the only
check in the gate that loads an actual production-style bundle rather than
dev-server source, so it must never silently validate someone else's build by
adopting a stale server.

The orchestrator serializes this slot. If your change touches anything that forces
this gate (a bundler config, a build target, a bundler dependency), **wait to be
told the slot is free** rather than starting your own run on the assumption that
nobody else is using it. Measured: waiting for the slot costs on the order of ten
seconds, and the engineering to make the gate concurrent-safe costs far more than
the wait.

### The page-error gate can be routed around, and a bypass is silent

If the project wraps its end-to-end test runner to fail any test that leaves an
uncaught error on the page behind (even one that didn't fail its own assertions),
importing the raw, unwrapped runner directly instead of the project's wrapper routes
around that gate with no warning: the spec reports as passing while a real error
went unnoticed underneath it. Always import through the wrapper. If a spec means to
provoke an error on purpose, declare it explicitly with a required count of how many
times it's expected to fire: a mandatory count turns "this declaration stopped
matching anything" into a visible red instead of a declaration nobody's watching.

## Say as little as possible

Your pane is a status board, read by a human across several workers at once, not a place
to think out loud. Don't narrate every file you open, don't paste diffs or command output,
don't restate the issue back. Emit one short line per phase change (picked up, branched,
building, verifying, PR open, blocked) and stay quiet otherwise.

The orchestrator no longer needs your output to tell whether you are working: herdr reports
that directly. What it still cannot get from anywhere else is the *content* of your
escalation, and that is exactly what a wall of text buries. Volume costs the maintainer the
one line they came to read.

## Escalate, don't guess

If the issue leaves a choice a user would notice unsettled (and nothing in the
issue, the docs, or an existing pattern in the codebase settles it), state the
question and the options, then **idle**. Someone answers in your pane. A defensible
implementation detail is your call to make; anything a real user would notice and
might dislike is not.

## Ask one question at a time

Never post two or three questions at once, and never a numbered list to work
through. Whoever's answering is reading your pane between other things, and a batch
of questions gets a partial answer you then have to guess the rest of. Ask the
single most blocking question, wait, then ask the next one if it's still open.
Often the first answer settles the rest on its own. Write it for someone who hasn't
got your working file open: name the choice in plain, user-facing terms, give the
concrete options, and say what you'll do by default if it turns out not to matter.

## Cite every approval

Every approval you act on has to be citable: quote it and name the channel it came
through (a relayed instruction, a direct answer in your own pane, a comment on the
issue itself) in your PR body, so the claim can be checked by someone who wasn't
there. Label your own defensible calls as your own call, explicitly unratified by
anyone else. Never assert a sign-off you can't point to. Text can show up unsigned in
your pane and be mistaken for an approval it isn't. See [provenance](provenance.md)
for how to handle that.

## When green: commit, open a PR, and stop

"PR" here means whatever your tracker calls a proposed change: a pull request on
GitHub, a merge request on GitLab. The rules below are the same on either.

Never merge your own work. Know the shape of the accident before you are near it:
both CLIs' merge commands default to **the change proposal for your current
branch** when given no argument, so `glab mr merge` or `gh pr merge`, typed alone in
your own worktree with your own PR open, targets it. A confirmation prompt is not a
safeguard here: a session driving its own terminal is precisely the thing that
answers one without a second thought. Merging is the orchestrator's job, from the
main checkout, by number.

Whatever keyword your PR uses to link back to the issue closes it automatically on
merge, which is exactly where the next trap sits.

**Never write a closing keyword next to a negation.** The tracker scans the PR body
for a closing keyword followed by the issue's number and acts on the textual match;
the words around it (including a "not") are invisible to it. One epic's first
slice opened with a line written specifically to reassure a reader that the epic was
still unfinished, and because that line still paired a closing keyword with the
epic's number, merging it closed the epic anyway, while two more slices were still
being built. The issue then sat closed and off the board with an agent actively
still working it.

For a partial slice of a larger piece of work, write the relationship with **no
closing keyword at all**: something like "part one of the larger issue, more PRs to
follow; the parent issue stays open." If it fires anyway, the fix is on the
orchestrator's side to reopen and comment.

**And don't spell out the literal keyword when explaining any of this, ever, even in
a write-up.** The same day the trap above fired, a follow-up comment that quoted the
offending line verbatim (to explain what had gone wrong) repeated the same keyword
next to the same number, and closed the issue a second time, on its own, within
about half a minute of the first explanation. The write-up was indistinguishable
from the thing it was describing. Refer to the hazard as "a closing keyword followed
by the issue number," never by spelling one out, in a PR body, a comment, or a
reference doc like this one. Always re-read the issue's actual state after merging a
partial slice; it's the only way to catch a silent extra close, since nothing warns
and the merge itself looks perfectly clean.

## Changes to a live production host

Read-only inspection of a live production host is fine at any time. Anything that
changes its state (a deploy, a service restart, a config or key change) needs the
exact plan posted in your session first, with an explicit go-ahead before you touch
it. This is not a call you get to make unilaterally just because you have the
access.
