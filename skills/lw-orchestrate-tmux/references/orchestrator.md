# The orchestrator

One session, in the main checkout, runs several coding agents in parallel
against one repository: it scouts the issue tracker, proposes a slate,
dispatches workers into their own worktrees and terminal-multiplexer windows,
monitors their panes, merges green PRs, re-verifies main after every merge,
and winds the round down. Workers never merge: that stays here, in one place.

## Kick off a round

Trigger: the maintainer says "you are the orchestrator." Then:

0. **Settle the tracker**: which CLI, authenticated against which host. See
   [trackers.md](trackers.md); every command below has a spelling in both.
1. **Scout the board** (below).
2. **Surface unsettled decisions** for each candidate issue.
3. **Checkpoint**: show the slate and open questions, wait for the go-ahead.
4. **Fan out**: wake one agent from the roster per issue, each with its own
   standing worktree and window. Reset every slot first: clear the session and
   re-park the worktree on latest main. Bake answered decisions into the
   dispatch, name siblings so hunks stay disjoint.
5. **Monitor**, merge each green PR with a re-verify on main, route conflicts
   to the branch owner, route escalations to the maintainer via the worker's
   own pane.
6. **Wind down** when the maintainer calls it.

This assumes permissions that don't stall on confirmation prompts, and a live
multiplexer session for worker windows to land in.

**Don't assume the orchestrator shares the maintainer's multiplexer session,
or is in one at all.** One round launched the orchestrator outside the
multiplexer, which spun up a session for the workers. Only then did it discover that
the maintainer was attached to a *different* one the whole time, so the
round's panes and escalations were invisible to the one person meant to
answer them. Check both session names at startup and put workers where the
maintainer already is; moving a window to another session re-parents it with
its process untouched, at no cost. Re-check each pane afterwards: panes
reflow to the new client's width, so a tail that used to show the spinner may
now read as idle when the agent is fine.

**The session name is a literal baked into every command below, and it
drifts.** A repo directory gets renamed, a reboot puts the maintainer under a
different session, and a doc's cached name falls out of sync in either
direction, and the two directions fail differently, since the multiplexer
matches by exact name then prefix. A stale name **longer** than the live one
matches nothing and errors harmlessly. A stale name **shorter** resolves by
prefix and **silently works**, until a session actually named that prefix
exists and commands land in the wrong one with no error at all. Read the live
name off the box (`tmux list-sessions -F '#{session_name}'`) before targeting
a pane, rather than trusting a doc.

## Scout the board

**Use the tracker's REST API, paginated, not its convenience list command.**
The convenience list often reads a cached index that lags issue creation by
minutes, with no warning: a complete-looking list that's simply missing the
newest issues. One round's scout ran minutes after a large batch was filed,
got a fraction of the open issues, and reported the board nearly empty while
a dozen dispatchable issues sat unlisted. The same command worked correctly an
hour later (nothing to notice, no error to catch), and a freshly-filed batch
is exactly when a scout is most likely to hit this: the worst possible time
for it.

```sh
# github
gh api --paginate 'repos/:owner/:repo/issues?state=open&per_page=100' \
  --jq '.[] | select(.pull_request == null) | "\(.number)\t[\([.labels[].name]|join(","))]\t\(.title)"'

# gitlab: no --jq on the CLI, state is "opened", and .iid is the number people use
glab api --paginate 'projects/:fullpath/issues?state=opened&per_page=100' \
  | jq -r '.[] | "\(.iid)\t[\(.labels|join(","))]\t\(.title)"'
```

Cross-check the total against the repo's reported open-issue count. On GitHub
that's an upper bound, since the issues endpoint counts PRs too (with none
open, the two match exactly); on GitLab the endpoints are separate and the two
should match exactly. A mismatch means the list is stale.

**But agreement proves nothing.** One later round pulled a list, a count, and
an open-PR total that all reconciled exactly, a clean bill of health by the
paragraph above. An issue filed an hour earlier was in **neither**: the count
derives from the same cached index as the list, so both go stale together and
by the same amount. That round dispatched against a board it believed
complete, and the missing issue surfaced only because a worker mentioned it
by number. This cross-check catches a list stale *relative to the count* and
nothing else: the rarer failure, not the one that costs a round.

**Cross-check against a query that is NOT that index: sort by creation date
and look above your maximum.** Verified directly: the same morning the plain
listing dropped an issue, a creation-sorted query returned it correctly. Two
different freshness domains, not one cache with two doors.

```sh
# github
gh api 'repos/:owner/:repo/issues?state=all&sort=created&direction=desc&per_page=10' \
  --jq '.[] | select(.pull_request == null) | "\(.number)\t\(.created_at)\t\(.state)\t\(.title[0:60])"'

# gitlab
glab api 'projects/:fullpath/issues?order_by=created_at&sort=desc&per_page=10' \
  | jq -r '.[] | "\(.iid)\t\(.created_at)\t\(.state)\t\(.title[0:60])"'
```

The caching mechanism above is GitHub's; the GitLab API is not known to share
it. Run the probe on both anyway: a list agreeing with a count derived from the
same index is self-consistency, not freshness.

Any number missing from your open list and not closed is one the scout
missed. Run this as a second command, not a replacement: a recency probe,
not a source of labels.

Read candidates' **comment threads, not just the body**: a decision already
recorded as a comment is invisible in the body, and asking again produces a
second, conflicting answer instead of a confirmation. Propose a slate grouped
so each worker's file footprint is disjoint.

## Surface unsettled decisions

Flag, per candidate, any product or design choice a user would notice and
might dislike that the issue, docs, or existing pattern don't already settle.
Don't guess. Settling these up front keeps a worker from building the wrong
thing.

**Offering a closed set of options is itself a claim the set is complete.**
One issue already carried a settled instruction in a comment ("no picking
between options, show both") that the orchestrator missed by reading only
the body, then asked "which one?" with single-option choices and got a pick,
so dispatch and issue held contradictory instructions, both attributed to the
maintainer the same day. The worker spotted the contradiction and idled
rather than guess, which is the only reason it cost minutes, not a wrong PR.
When a fresh answer contradicts something already on the issue, treat the
**issue** as the considered call and confirm, rather than taking the later
timestamp as the winner.

## The checkpoint

Show the slate plus open questions and **wait for the go-ahead** before
spawning anything. A fan-out burns budget on its own; a wrong product call
wastes a whole PR on top.

## Labels

The label is the only thing on the board that says an issue is *available*.
Five carry meaning for dispatch; the rest are taxonomy.

| label | means | orchestrator does |
|---|---|---|
| `afk` | Nothing needs a maintainer answer | **Dispatch freely, including unattended**, the pool an overnight round draws from. |
| `hitl` | Needs the maintainer mid-flight | **Never dispatch while they're away.** Awake, dispatch and expect to route a question to the pane. |
| `in-progress` | An agent is actively on it | Skip: verify against a live worktree, not just the label. |
| `manual-wip` | Another machine, or the maintainer's own checkout, is on it, not this round | Skip; don't dispatch a worker onto its branch. |
| `human` | Not automatable at all | Never dispatch. |

`afk` and `hitl` are opposites; an issue with neither is untriaged, which for
an unattended round means treat it as `hitl`. Guessing a product decision
overnight costs a whole PR; idling only costs a window.

**`manual-wip` exists because a PR can appear that no round dispatched.** A
branch authored outside any agent round, under the same account and
indistinguishable from a worker's PR, once came within a step of getting an
agent dispatched onto it. Two habits close it: label the issue the moment
another machine picks it up, and name the authoring machine in the PR body.
Read that note at merge time: a PR from elsewhere hasn't run this checkout's
full verification (a dependency that only builds on one machine's toolchain
is the classic shape), so re-verify here rather than trusting its green.

If the tracker's own label-edit command fails silently against a legacy
project board, fall back to the raw API and verify the result; the same bug can
hit editing a PR body. Both spellings are in
[trackers.md](trackers.md#the-operations). Two things carry across either:
send a body from a **file**, since inline markdown mangles quotes and backticks
through the shell, and verify against the per-issue label read rather than a
list command that may serve a cache. Comments work fine through the plain CLI;
only edits need the fallback.

## Dispatch

**Write the issue so the worker can DISPUTE it, and say so in the dispatch.**
The highest-yield thing an orchestrator does. One round measured it directly:
nearly every result worth more than the ticket came from a worker arguing
with it rather than implementing it as written, and several of that round's
own issues turned out wrong in ways caught only because the issue invited an
argument first:

- a grep pattern meant to find every defective site that missed most of
  them, omitting one matcher variant whose whole family retries;
- a suggested fix worse than the bug: polling for liveness at a rate low
  enough that the idle heartbeat alone would make the poll go green on a
  board that never woke;
- an enumerated set of claims where two of three were false once checked,
  invalidating an assertion and the numeric floor built on it;
- a proposed interface shape an order of magnitude more expensive at runtime
  than the one that shipped;
- an instruction that was backwards: moving a pinned value the direction
  that hands back resources already spent, not the direction that reduces
  them;
- an enumeration missing members: a list of reaction sites that left out two
  real ones;
- a line reference pointing at the wrong function entirely.

State the finding, name the failure, then ask for the argument: "argue for
one of these shapes before building it," "if you conclude X, propose the
smaller thing instead," "verify claim Y before building on it; if it's wrong
I want to know," and for anything speculative, "a documenting-only PR is a
complete answer." Name what you do *not* want, too, or a small finding comes
back as a refactor.

Corollary: a worker who returns "I did what the issue said" on a non-trivial
ticket usually skipped the most valuable step, and a PR body with no
disagreement in it is worth a second read, not a fast merge.

**Send a pointer to the brief, not the brief.** The standing behavior already
lives in a file: the worker contract. What differs per worker is only its name,
its issue, its siblings and the decisions settled since, and that fits on one
line:

```sh
issue_view='gh issue view'      # or 'glab issue view', per trackers.md
msg="You are the worker '${name}' in a parallel round. Read ${brief} in full, then run: ${issue_view} ${issue} --comments. That issue is your task, and it is arguable: say so if it's wrong. Work on branch ${name}/${issue}-<slug>, never on your parking branch park/${name}. Settled decisions: ${decisions:-none}. Your siblings hold ${others} at the same time, so stay inside your own files. Start now. --- ORCHESTRATOR (round ${round}) ---"
tmux send-keys -t "${session}:${name}" "$msg"
sleep 1
tmux send-keys -t "${session}:${name}" Enter
```

`brief` is the worker contract's path on disk: [worker.md](worker.md), or the
project's own copy of it. Four workers dispatched this way picked up on the
first Enter with no paste chips to clear.

The branch clause is short because it has to survive being read once. The parking
branch `park/<name>` is already checked out when the worker arrives, so committing
before cutting a work branch lands the work there without any decision being made.
That is invisible until the reset, whose `checkout -B` would orphan the commits;
the reset's unmerged-commit check is what catches it.

Three things this buys, and the second is the one that matters most:

1. A single line doesn't trip the paste-chip behavior at all, so the "send
   extra Enters and hope" step in
   [session-mechanics.md](session-mechanics.md) disappears rather than being
   worked around.
2. **The brief is reviewable and versioned.** It sits in the repo, so it can be
   read before the round, corrected between rounds, and diffed after one goes
   badly. A prompt that exists only as a `send-keys` argument in a shell
   history is none of those.
3. Every worker provably reads the **same** brief. With per-worker pastes,
   drift between four dispatches is invisible until two workers behave
   differently and nobody can reconstruct why.

Quote decisions verbatim so the worker builds the agreed thing and can cite
them; name siblings so convergent edits stay disjoint. "None" is fine: the
contract tells it to escalate anything it hits. Sign the line, as above: a
worker can't tell a relay from a direct answer, and the signature is the only
thing that says which it is.

The Enter stays a separate keypress even for one line, since a multiplexer
delivers pasted text as a bracketed paste that swallows a trailing one.

A message sent to a busy agent queues and is picked up when its current step
ends. Use that for mid-work corrections without interrupting.

Mark the issue taken:

```sh
# github
gh issue edit <N> --add-label in-progress
gh issue comment <N> --body "In progress: agent **<name>** on branch \`<name>/<N>-<slug>\`."

# gitlab
glab issue update <N> --label in-progress
glab issue note <N> -m "In progress: agent **<name>** on branch \`<name>/<N>-<slug>\`."
```

Name the agent in that comment even though the roster is reused: for the life of
the round it is the fastest answer to "whose branch is this," and after the
round it is a record of which slot did the work, which is exactly what a bisect
wants six weeks later.

**Never dispatch without it, and understand what it does and does not prove.**
The label reserves the issue, which is what stops a second round or another
machine dispatching onto the same work. It does **not** prove an agent picked
it up: you wrote it when you *sent* a message, and a dispatch can be swallowed
by a paste chip or a folder-trust modal without ever landing. So the board can
read "claimed" over a window where nothing at all is happening, which is the
same lie the wind-down reaper exists to clean up, arriving a step earlier.

The worker closes that gap from the other side: its contract has it read the
label back and add it if missing, as its second act after reading the issue.
Two writers of one label is safe, since adding a label already present is a
no-op, and it buys a check neither side could make alone: the label edit can
fail silently, and yours is unwitnessed.

Removing the label stays yours alone. The case that needs it is a worker that
died or was reassigned, which is exactly the case where the worker is not
around to do it.

No cleanup needed on the happy path: a PR that closes the issue drops it off
the board, and the stale label on the closed issue is harmless. If work is
abandoned or reassigned, remove the label by hand and say so in a comment.

## Monitor

Poll the pane instead of watching it live:

```sh
tmux capture-pane -pt "${session}:${name}" | tail -20
```

Twenty lines is the whole window you get, which is why a worker's contract
should keep output to short phase lines, since a chatty worker pushes its own
blocked-on-a-decision line out of the tail, reading as healthy while idle.

Busy while a spinner line is visible, but don't match its verb; it's
randomized, and any fixed list eventually misses one. Match structure instead:
an active line ends in an ellipsis, bare or followed by a timer (elapsed
time, token count, "still thinking"); a finished block reads past-tense, no
ellipsis, no timer.

**Do not match a bare trailing ellipsis alone: anchor on the spinner's own
glyph.** These panes are narrow enough that every line long enough to
truncate, status line included, ends in an ellipsis; matching that alone
reads every pane as permanently busy. One round's watcher fired nothing all
round, and a stuck worker sat blocked on a question unnoticed until the
session ended. The real spinner line begins with a distinct leading glyph and
carries a live timer beside it. Test any idle-detector against a pane you
*know* is idle before trusting it.

Use two arms together: **the elapsed timer** in parentheses, primary, and **a
glyph-anchored ellipsis line** covering the first seconds before the timer
renders. Don't match the spinner's prose itself: its
suffix is randomized along with the verb, so a word list reports false idle
on whichever phrasing it lacks. A finished block matches neither arm: the
regression to check before trusting any rewrite.

**A third arm: background shells still running.** Both arms above read the
model's own state; an agent that backgrounds a long command and parks on its
completion notification shows neither, and the pane settles into the
finished form while the run is still going. Two arms alone call such a
worker done mid-suite, and the orchestrator starts merging or gating against
a machine that suite is still saturating. Match "shells still running" as
busy too. This is distinct from a genuinely non-terminating run where the
poller never fires at all: here the run does end and the agent does wake,
the pane just isn't evidence of it yet. Confirm with a process check before
acting on an idle reading while such a run could plausibly still be up.

Idle with no open PR means the agent finished setup chatter, or is waiting on
an escalated decision: read the tail before concluding, and if it's a
question, point the maintainer at the pane rather than restating it (see
Ground rules). An open PR from the agent's branch is the reliable completion
signal:

```sh
gh pr list --state open        # github
glab mr list                   # gitlab: opened is the default, there is no --state
```

Under the `<agent>/<issue>-<slug>` convention the listing answers "who owns
this" without a second lookup, which is what the merge gate needs when it
bounces a conflict back to a branch's owner.

## Between issues

Once a PR is open (or merged) and nothing is uncommitted, reset the agent
before the next issue: clear the session **and** re-park the worktree on the
slot's parking branch at the current tip of main. The full ritual, including
what a non-silent `git status` means at that moment, is
[in session-mechanics](session-mechanics.md#resetting-an-agent-between-issues).

Both halves are load-bearing and they fail differently. Skipping the clear
wastes tokens and bleeds last issue's assumptions into the next task. Skipping
the re-park leaves a blank-memory agent sitting on a merged feature branch,
where it will branch the next issue off stale code and produce a PR that is
honestly green and quietly behind, the exact shape the merge gate's freshness
check exists to catch, arriving through the one door nobody watches.

**Check the model on the same pass, and fix it before dispatching.** A model
switch inside one worker session rewrites the shared profile the launcher
reads for every session opened afterward, silently, and a whole round once ran
on the wrong model with nobody noticing until well in. See
[session-mechanics.md](session-mechanics.md) for the launcher mechanics and
quota detail behind this.

Exception: a linear dependency chain keeps its agent and does **not**
clear (see Multi-track rounds below). It still re-parks: the exception is
about the session's memory, never about where the worktree sits.

## Ground rules

- One end-to-end run at a time across all agents on the suite's default
  ports; concurrent runs are fine once each takes its own port assignment.
- Shared dependency directories mean never running two installs at once, and
  a dependency change in one worktree affects all of them.
- Assign issues with disjoint file footprints. Two agents editing the same
  module conflict; two agents each adding a hunk to the same shared
  top-level file usually merge fine.
- Workers open PRs; only the orchestrator merges: merge order, conflict
  resolution, and post-merge verification stay in one place.
- **The orchestrator never re-asks a worker's question.** An escalated
  decision gets answered by the maintainer in the worker's own pane; the
  orchestrator only surfaces *where* an answer is needed ("`<name>` is
  waiting in `<session>:<name>`"), since restating it loses the agent's framing
  and splits the answer from the session that needs it. Read the pane first:
  it may already show the worker got its answer and is back at work.
- **Driving a worker's interactive question form by remote keystrokes is
  fragile.** A tall option list makes cursor position hard to read, and a
  keypress meant to select an option can land on a decline path and dismiss
  the form. A clean pick matching an offered option can sometimes be driven
  carefully; the moment the answer is custom or a hybrid, back out instead:
  the worker idles gracefully at its prompt, and paste the decision in as a
  plain message.

## Multi-track rounds

Running two or more feature tracks at once surfaces failure modes beyond the
single-track model above.

- **Push orchestrator fix-forwards to the remote immediately.** A merge
  command advances the remote, not your local checkout. A fix-forward
  committed locally but not pushed means the next merge lands the following
  PR on the pre-fix remote: local and remote diverge, and the remote is now
  broken with nothing to catch it. Push main after any fix-forward, before
  the next merge. If caught anyway: stash any local-only tweak blocking a
  clean rebase, rebase onto the remote, push, restore the tweak, re-verify on
  the true merged tree. An unexpected test count is the tell that an aborted
  pull never applied the merged PR.

- **Sequential slices keep the same agent: do not clear it.** For a genuine
  linear dependency chain, each slice's just-written code IS the next
  slice's foundation, not stale baggage, and each re-branches from the
  freshly merged main. Enforcing that re-branch is the orchestrator's job:
  a chained worker that branches slice N+1 before slice N merges can't see
  the break coming, because slice N's files aren't in its tree yet: its
  build is honestly clean and the tracker calls the PR mergeable while the
  slices are textually disjoint. Main goes red only at the merge. Gate every
  merge on this:

  ```sh
  git fetch origin -q
  git merge-base --is-ancestor origin/main origin/<source branch>; rc=$?
  case $rc in 0) echo FRESH;; 1) echo STALE;; *) echo "CHECK BROKE (rc=$rc)";; esac
  ```

  Read it through an explicit exit code and a three-way case, never through
  an `&&`/`||` pair: that form prints STALE when the *check itself* errors,
  and a broken check is then indistinguishable from a real verdict. See
  [the merge gate](merge-gate.md) for the rest of that argument.

  On stale, bounce it back to the owner rather than merge-and-fix-forward:
  cheap, and it catches what per-PR verification structurally cannot. Don't
  chain a third slice onto an agent already deep in context: past roughly
  two slices, the dependency context is outweighed by the mistakes a loaded
  session makes.

  The exception only applies to an ACTUAL dependency. One round chained the
  same worker a third time across two issues with nothing to do with each
  other, and the session came up carrying a huge, mostly irrelevant context
  load (caught within seconds, window rebuilt fresh). Chaining *feels* like
  continuity, which is the trap; the test is one question: does the next
  issue actually consume what the last one built? If not, it's an ordinary
  reassignment: a fresh, cleared window, not this exception.

- **Convergent hot files produce conflicting PRs; route to the branch
  owner.** Parallel tracks editing the same handful of shared files throw
  conflicts, or worse auto-merge and then break, even when logically
  additive. Tell each agent upfront which *slice* of a shared file it owns;
  at merge time sequence them: merge the first, nudge the second owner with
  exactly what landed, have it resolve keeping **both** sides, re-verify.
  Never resolve a cross-agent semantic conflict blind, and watch for
  enum/union drift: a later PR adding a member an earlier-branched worker's
  local union lacks must **extend** the union, not pick a side.

- **The orchestrator may resolve a cross-agent conflict itself when the
  owner is unavailable**, never blind. Tracking exactly what landed, resolve
  directly from the worker's worktree via git (no agent window needed),
  verify inside it (build, typecheck, targeted tests), commit, push, then
  merge and re-verify on main. Document the resolution on the PR.

- **HITL ship-gates: agent proposes, maintainer approves, PR quotes it.** A
  slice gating user-visible or ranked behavior must not self-approve. The
  agent implements, proposes concrete values, surfaces them, and idles; the
  orchestrator points the maintainer at that pane; the agent quotes the
  sign-off verbatim in the PR. Validate with a deterministic fixtured test,
  never a live self-play run that can hang.

- **A design already settled in the issue gets sliced, not re-brainstormed.**
  When an epic already carries a settled, written-out design, extract it
  into tracer-bullet child issues referencing the parent, and leave the
  parent as the deferred remainder. Don't reopen a decision that's already
  made.
