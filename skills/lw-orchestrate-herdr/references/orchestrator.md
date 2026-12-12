# The orchestrator

One session, in the main checkout, runs several coding agents in parallel against one
repository: it scouts the issue tracker, proposes a slate, dispatches workers into their
own worktrees and herdr workspaces, watches their states, merges green PRs, re-verifies
main after every merge, and winds the round down. Workers never merge: that stays here, in
one place.

## Kick off a round

Trigger: the maintainer says "you are the orchestrator." Then:

0. **Be inside herdr** (`test "${HERDR_ENV:-}" = 1`) and **settle the tracker**: which CLI,
   authenticated against which host. See [trackers.md](trackers.md); every command below has
   a spelling in both.
1. **Scout the board** (below).
2. **Surface unsettled decisions** for each candidate issue.
3. **Checkpoint**: show the slate and open questions, wait for the go-ahead.
4. **Fan out**: wake one agent from the roster per issue. Reset every slot first: re-park
   the worktree on latest main and rebuild the agent. Bake answered decisions into the
   dispatch, name siblings so hunks stay disjoint.
5. **Monitor**, merge each green PR with a re-verify on main, route conflicts to the branch
   owner, route escalations to the maintainer through the worker's own pane.
6. **Wind down** when the maintainer calls it.

This assumes agents launched with permissions that do not stall on confirmation prompts
(see [herdr-mechanics.md](herdr-mechanics.md#starting-the-agent); the flags go after `--`).

One thing the multiplexer used to make hard is now free. Worker workspaces live on the
herdr server the orchestrator is already talking to, addressed by opaque ids read out of
JSON, so there is no session name to drift, no prefix to match by accident, and no way to
put the round's panes somewhere the maintainer is not looking. What is still worth knowing
is where the maintainer's focus *is*, and every agent, pane and workspace carries a
`focused` flag that answers it.

## Scout the board

**Use the tracker's REST API, paginated, not its convenience list command.** The convenience
list often reads a cached index that lags issue creation by minutes, with no warning: a
complete-looking list simply missing the newest issues. One round's scout ran minutes after
a large batch was filed, got a fraction of the open issues, and reported the board nearly
empty while a dozen dispatchable issues sat unlisted. The same command worked correctly an
hour later, and a freshly-filed batch is exactly when a scout is most likely to hit this.

```sh
# github
gh api --paginate 'repos/:owner/:repo/issues?state=open&per_page=100' \
  --jq '.[] | select(.pull_request == null) | "\(.number)\t[\([.labels[].name]|join(","))]\t\(.title)"'

# gitlab: no --jq on the CLI, state is "opened", and .iid is the number people use
glab api --paginate 'projects/:fullpath/issues?state=opened&per_page=100' \
  | jq -r '.[] | "\(.iid)\t[\(.labels|join(","))]\t\(.title)"'
```

Cross-check the total against the repo's reported open-issue count. On GitHub that is an
upper bound, since the issues endpoint counts PRs too; on GitLab the endpoints are separate
and the two should match exactly.

**But agreement proves nothing.** One later round pulled a list, a count and an open-PR
total that all reconciled exactly, a clean bill of health by the paragraph above. An issue
filed an hour earlier was in **neither**: the count derives from the same cached index as
the list, so both go stale together and by the same amount. That round dispatched against a
board it believed complete, and the missing issue surfaced only because a worker mentioned
it by number.

**Cross-check against a query that is NOT that index: sort by creation date and look above
your maximum.** Verified directly: the same morning the plain listing dropped an issue, a
creation-sorted query returned it correctly.

```sh
# github
gh api 'repos/:owner/:repo/issues?state=all&sort=created&direction=desc&per_page=10' \
  --jq '.[] | select(.pull_request == null) | "\(.number)\t\(.created_at)\t\(.state)\t\(.title[0:60])"'

# gitlab
glab api 'projects/:fullpath/issues?order_by=created_at&sort=desc&per_page=10' \
  | jq -r '.[] | "\(.iid)\t\(.created_at)\t\(.state)\t\(.title[0:60])"'
```

Any number missing from your open list and not closed is one the scout missed. Run it as a
second command, not a replacement: a recency probe, not a source of labels.

Read candidates' **comment threads, not just the body**: a decision already recorded as a
comment is invisible in the body, and asking again produces a second, conflicting answer
instead of a confirmation. Propose a slate grouped so each worker's file footprint is
disjoint.

## Surface unsettled decisions

Flag, per candidate, any product or design choice a user would notice and might dislike that
the issue, docs, or existing pattern do not already settle. Do not guess. Settling these up
front keeps a worker from building the wrong thing.

**Offering a closed set of options is itself a claim the set is complete.** One issue
already carried a settled instruction in a comment ("no picking between options, show
both") that the orchestrator missed by reading only the body, then asked "which one?" with
single-option choices and got a pick, so dispatch and issue held contradictory instructions,
both attributed to the maintainer the same day. The worker spotted the contradiction and
idled rather than guess, which is the only reason it cost minutes and not a wrong PR. When
a fresh answer contradicts something already on the issue, treat the **issue** as the
considered call and confirm, rather than taking the later timestamp as the winner.

## The checkpoint

Show the slate plus open questions and **wait for the go-ahead** before starting anything. A
fan-out burns budget on its own; a wrong product call wastes a whole PR on top.

## Labels

The label is the only thing on the board that says an issue is *available*. Five carry
meaning for dispatch; the rest are taxonomy.

| label | means | orchestrator does |
|---|---|---|
| `afk` | Nothing needs a maintainer answer | **Dispatch freely, including unattended**, the pool an overnight round draws from. |
| `hitl` | Needs the maintainer mid-flight | **Never dispatch while they are away.** Awake, dispatch and expect to route a question. |
| `in-progress` | An agent is actively on it | Skip: verify against a live worktree, not just the label. |
| `manual-wip` | Another machine, or the maintainer's own checkout, is on it | Skip; do not dispatch a worker onto its branch. |
| `human` | Not automatable at all | Never dispatch. |

`afk` and `hitl` are opposites; an issue with neither is untriaged, which for an unattended
round means treat it as `hitl`. Guessing a product decision overnight costs a whole PR;
idling only costs a slot.

**`manual-wip` exists because a PR can appear that no round dispatched.** A branch authored
outside any agent round, under the same account and indistinguishable from a worker's PR,
once came within a step of getting an agent dispatched onto it. Two habits close it: label
the issue the moment another machine picks it up, and name the authoring machine in the PR
body. Read that note at merge time: a PR from elsewhere has not run this checkout's full
verification, so re-verify here rather than trusting its green.

If the tracker's own label-edit command fails silently against a legacy project board, fall
back to the raw API and verify the result; the same bug can hit editing a PR body. Both
spellings are in [trackers.md](trackers.md#the-operations). Send a body from a **file**,
since inline markdown mangles quotes and backticks through the shell, and verify against
the per-issue label read rather than a list command that may serve a cache.

## Dispatch

**Write the issue so the worker can DISPUTE it, and say so in the dispatch.** The
highest-yield thing an orchestrator does. One round measured it directly: nearly every
result worth more than the ticket came from a worker arguing with it rather than
implementing it as written, and several of that round's own issues turned out wrong in ways
caught only because the issue invited an argument first:

- a grep pattern meant to find every defective site that missed most of them, omitting one
  matcher variant whose whole family retries;
- a suggested fix worse than the bug: polling for liveness at a rate low enough that the
  idle heartbeat alone would make the poll go green on a board that never woke;
- an enumerated set of claims where two of three were false once checked, invalidating an
  assertion and the numeric floor built on it;
- a proposed interface shape an order of magnitude more expensive at runtime than the one
  that shipped;
- an instruction that was backwards: moving a pinned value the direction that hands back
  resources already spent, not the direction that reduces them;
- an enumeration missing members: a list of reaction sites that left out two real ones;
- a line reference pointing at the wrong function entirely.

State the finding, name the failure, then ask for the argument: "argue for one of these
shapes before building it," "if you conclude X, propose the smaller thing instead," "verify
claim Y before building on it; if it's wrong I want to know," and for anything speculative,
"a documenting-only PR is a complete answer." Name what you do *not* want, too, or a small
finding comes back as a refactor.

Corollary: a worker who returns "I did what the issue said" on a non-trivial ticket usually
skipped the most valuable step, and a PR body with no disagreement in it is worth a second
read, not a fast merge.

**Send a pointer to the brief, not the brief.** The standing behaviour already lives in a
file: the worker contract. What differs per worker is only its name, its issue, its siblings
and the decisions settled since.

```sh
issue_view='gh issue view'      # or 'glab issue view', per trackers.md
msg="You are the worker '${name}' in a parallel round. Read ${brief} in full, then run: ${issue_view} ${issue} --comments. That issue is your task, and it is arguable: say so if it's wrong. Work on branch ${name}/${issue}-<slug>, never on your parking branch park/${name}. Settled decisions: ${decisions:-none}. Your siblings hold ${others} at the same time, so stay inside your own files. Start now. --- ORCHESTRATOR (round ${round}) ---"

herdr agent prompt "$name" "$msg" --wait --timeout 60000
```

One call. The text and its Enter go together, bracketed paste is handled, and a `--wait`
that returns means herdr observed the agent change state. The tmux version's whole
choreography around this has no equivalent here: a `sleep` between text and Enter, a paste
chip that swallowed both, a dispatch shortened until it stopped tripping the chip.
Length is therefore no longer the reason to point at a brief. The two reasons that remain
are the ones that mattered:

1. **The brief is reviewable and versioned.** It sits in the repo, so it can be read before
   the round, corrected between rounds, and diffed after one goes badly. A prompt that
   exists only as an argument in a shell history is none of those.
2. **Every worker provably reads the same brief.** With per-worker prompts, drift between
   four dispatches is invisible until two workers behave differently and nobody can
   reconstruct why.

Quote decisions verbatim so the worker builds the agreed thing
and can cite them; name siblings so convergent edits stay disjoint. "None" is fine: the
contract tells it to escalate anything it hits. **Sign the line**, as above: a worker cannot
tell a relay from a direct answer, and the signature is the only thing that says which it is.

The branch clause is short because it has to survive being read once. The parking branch
`park/<name>` is already checked out when the worker arrives, so committing before cutting
a work branch lands the work there without any decision being made. That is invisible
until the reset, whose `checkout -B` would orphan the commits; the reset's
unmerged-commit check is what catches it.

If the dispatch comes back `agent_prompt_stalled`, read the agent before re-sending: a
stall has two causes and only one of them wants a retry
([the two](herdr-mechanics.md#prompting)). If it comes back `agent_blocked`, the agent is
sitting on a dialog and nothing was sent; inspect it rather than answering it.

Mark the issue taken:

```sh
# github
gh issue edit <N> --add-label in-progress
gh issue comment <N> --body "In progress: agent **<name>** on branch \`<name>/<N>-<slug>\`."

# gitlab
glab issue update <N> --label in-progress
glab issue note <N> -m "In progress: agent **<name>** on branch \`<name>/<N>-<slug>\`."
```

Name the agent in that comment even though the roster is reused: for the life of the round
it is the fastest answer to "whose branch is this," and afterwards it is a record of which
slot did the work, which is exactly what a bisect wants six weeks later.

**Never dispatch without it, and understand what it does and does not prove.** The label
reserves the issue, which is what stops a second round or another machine dispatching onto
the same work. It does **not** prove an agent picked it up. herdr narrows that gap (a
prompt that returns success was delivered, and a prompt that was refused says so) but it
does not close it: a delivered prompt is not a read one, and a worker can die on its first
turn. The worker closes it from the other side: its contract has it read the label back and
add it if missing, as its second act after reading the issue. Two writers of one label is
safe, since adding a label already present is a no-op.

Removing the label stays yours alone. The case that needs it is a worker that died or was
reassigned, which is exactly the case where the worker is not around to do it.

No cleanup is needed on the happy path: a PR that closes the issue drops it off the board.
If work is abandoned or reassigned, remove the label by hand and say so in a comment.

## Monitor

One call gives you the whole round:

```sh
herdr agent list | jq -r '.result.agents[]
  | select(.name != null)
  | "\(.name)\t\(.agent_status)\tfocused=\(.focused)\t\(.cwd)"'
```

Read `idle` and `done` as one verdict, ready, and `unknown` as *investigate*, never as
finished. [What each state proves](herdr-mechanics.md#what-each-state-proves) has the full
table and the two readings that still lie: an agent that backgrounded a long command is
ready while its run saturates the box, and a dead session shows up as `unknown` rather than
as an error you can see.

Because state is reported rather than inferred, escalation stops being a polling problem:

```sh
herdr agent wait "$name" --until blocked --timeout 600000
```

Waiting on a worker's *readiness* is the completion signal; waiting on `blocked` is the
question signal. Neither needs a regex, a tail length, or a spinner glyph.

When a worker does need the maintainer, say so where they will see it, then get out of the
way:

```sh
herdr notification show "ben is blocked" --body "issue 142: needs a product call" --sound request
herdr agent focus ben      # only if the maintainer asked to be taken there
```

Ready with no open PR means the worker finished setup chatter or is waiting on an escalated
decision: read it before concluding. An open PR from the agent's branch is the reliable
completion signal:

```sh
gh pr list --state open        # github
glab mr list                   # gitlab: opened is the default, there is no --state
```

Under `<agent>/<issue>-<slug>` that listing answers "who owns this" without a second lookup,
and the first segment is the herdr agent name, so routing a conflict back is a single
`herdr agent prompt`.

## Between issues

Once a PR is open (or merged) and nothing is uncommitted, reset the slot before the next
issue: re-park the worktree on the parking branch at the current tip of main **and** rebuild
the agent. The full ritual, including what a non-silent `git status` means at that moment,
is [in herdr-mechanics](herdr-mechanics.md#resetting-a-slot-between-issues).

Both halves are load-bearing and they fail differently. Skipping the rebuild wastes tokens
and bleeds last issue's assumptions into the next task. Skipping the re-park leaves a
blank-memory agent sitting on a merged feature branch, where it will branch the next issue
off stale code and produce a PR that is honestly green and quietly behind, the exact shape
the merge gate's freshness check exists to catch, arriving through the one door nobody
watches.

Exception: a linear dependency chain keeps its agent and does **not** rebuild (see
Multi-track rounds). It still re-parks: the exception is about the session's memory, never
about where the worktree sits.

## Ground rules

- One end-to-end run at a time across all agents on the suite's default ports; concurrent
  runs are fine once each takes its own port assignment.
- Shared dependency directories mean never running two installs at once, and a dependency
  change in one worktree affects all of them.
- Assign issues with disjoint file footprints. Two agents editing the same module conflict;
  two agents each adding a hunk to the same shared top-level file usually merge fine.
- Workers open PRs; only the orchestrator merges: merge order, conflict resolution and
  post-merge verification stay in one place.
- **The orchestrator never re-asks a worker's question.** An escalated decision gets answered
  by the maintainer in the worker's own pane; the orchestrator only surfaces *where* an
  answer is needed, since restating it loses the agent's framing and splits the answer from
  the session that needs it. Read the worker first: it may already show that the answer
  arrived and it is back at work.
- **Do not answer a worker's interactive dialog for it.** `herdr agent prompt` refuses a
  blocked agent outright, which removes the accident where a relay was typed into a modal
  and vanished. Driving the dialog deliberately with `agent send-keys` is still available and
  still fragile: a tall option list makes cursor position hard to read and a keypress meant
  to select can land on a decline path. A clean pick matching an offered option can be driven
  carefully; the moment the answer is custom or a hybrid, back out instead: the worker idles
  gracefully at its prompt, and the decision goes in as a plain message.

## Multi-track rounds

Running two or more feature tracks at once surfaces failure modes beyond the single-track
model above.

- **Push orchestrator fix-forwards to the remote immediately.** A merge command advances the
  remote, not your local checkout. A fix-forward committed locally but not pushed means the
  next merge lands the following PR on the pre-fix remote: local and remote diverge, and the
  remote is now broken with nothing to catch it. If caught late: stash any local-only tweak
  blocking a clean rebase, rebase onto the remote, push, restore the tweak, re-verify on the
  true merged tree. An unexpected test count is the tell that an aborted pull never applied
  the merged PR.

- **Sequential slices keep the same agent: do not rebuild it.** For a genuine linear
  dependency chain, each slice's just-written code IS the next slice's foundation, not stale
  baggage, and each re-branches from the freshly merged main. Enforcing that re-branch is the
  orchestrator's job: a chained worker that branches slice N+1 before slice N merges cannot
  see the break coming, because slice N's files are not in its tree yet: its build is
  honestly clean and the tracker calls the PR mergeable while the slices are textually
  disjoint. Main goes red only at the merge. Gate every merge on this:

  ```sh
  git fetch origin -q
  git merge-base --is-ancestor origin/main origin/<source branch>; rc=$?
  case $rc in 0) echo FRESH;; 1) echo STALE;; *) echo "CHECK BROKE (rc=$rc)";; esac
  ```

  Read it through an explicit exit code and a three-way case, never through an `&&`/`||`
  pair: that form prints STALE when the *check itself* errors, and a broken check is then
  indistinguishable from a real verdict. See [the merge gate](merge-gate.md) for the rest of
  that argument.

  On stale, bounce it back to the owner rather than merge-and-fix-forward. Do not chain a
  third slice onto an agent already deep in context: past roughly two slices, the dependency
  context is outweighed by the mistakes a loaded session makes.

  The exception applies only to an ACTUAL dependency. One round chained the same worker a
  third time across two unrelated issues, and the session came up carrying a huge, mostly
  irrelevant context load. Chaining *feels* like continuity, which is the trap; the test is
  one question: does the next issue actually consume what the last one built? If not, it is
  an ordinary reassignment: rebuild the agent.

- **Convergent hot files produce conflicting PRs; route to the branch owner.** Parallel
  tracks editing the same handful of shared files throw conflicts, or worse auto-merge and
  then break, even when logically additive. Tell each agent upfront which *slice* of a shared
  file it owns; at merge time sequence them: merge the first, nudge the second owner with
  exactly what landed, have it resolve keeping **both** sides, re-verify. Never resolve a
  cross-agent semantic conflict blind, and watch for enum or union drift: a later PR adding a
  member an earlier-branched worker's local union lacks must **extend** the union, not pick a
  side.

- **The orchestrator may resolve a cross-agent conflict itself when the owner is
  unavailable**, never blind. Tracking exactly what landed, resolve directly from the
  worker's worktree via git (no agent turn needed), verify inside it, commit, push, then merge
  and re-verify on main. Document the resolution on the PR.

- **HITL ship-gates: agent proposes, maintainer approves, PR quotes it.** A slice gating
  user-visible or ranked behaviour must not self-approve. The agent implements, proposes
  concrete values, surfaces them and idles; the orchestrator points the maintainer at that
  pane; the agent quotes the sign-off verbatim in the PR. Validate with a deterministic
  fixtured test, never a live self-play run that can hang.

- **A design already settled in the issue gets sliced, not re-brainstormed.** When an epic
  already carries a settled, written-out design, extract it into tracer-bullet child issues
  referencing the parent, and leave the parent as the deferred remainder.
