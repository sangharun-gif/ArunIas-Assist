# herdr mechanics

Everything about slots, agents, accounts and state that the round runs on. herdr's own
CLI is the authority on syntax: run `herdr agent`, `herdr pane`, `herdr worktree` or
`herdr workspace` with no subcommand to print the current group, and read ids out of the
JSON responses rather than predicting them.

## First, be inside herdr

```sh
test "${HERDR_ENV:-}" = 1 || echo "not inside herdr"
printf '%s\n' "$HERDR_WORKSPACE_ID" "$HERDR_TAB_ID" "$HERDR_PANE_ID"
```

herdr injects that caller context into every managed pane, so the orchestrator knows its
own address without asking. If the check fails you are outside herdr and **cannot move
yourself in**: a running process is not adoptable after the fact. Note this session's id,
exit, start herdr in the repo, launch the agent there and resume from *inside* it. That
is the same argument as any multiplexer, with one fewer thing to get wrong: there is no
session name to read off the box and no prefix to match by accident. Named sessions, if
the project uses them, are `herdr session list`.

Do not run bare `herdr` to find things out. It launches or attaches the TUI.

## Provisioning a slot

Once per agent, ever. One call makes the git worktree, the workspace that holds it, and
the shell pane the agent will run in:

```sh
name=<roster name>            # [a-z][a-z0-9_-]{0,31}
herdr worktree create --workspace "$HERDR_WORKSPACE_ID" \
  --branch "park/$name" --base main --label "$name" --no-focus
```

Read `.result.workspace.workspace_id`, `.result.root_pane.pane_id` and
`.result.worktree.path` out of the response. The worktree lands at
`~/.herdr/worktrees/<repo>/<name>`, outside the repo, so there is nothing to add to an
ignore file.

`--workspace "$HERDR_WORKSPACE_ID"` names the repo by the workspace you are already
sitting in. The `--cwd <path>` form is equivalent **except** that on a repo herdr has no
workspace for yet it opens one for the source checkout as well, so you get two new
workspaces instead of one. Neither is wrong; know which you asked for before you go
looking for a stray workspace at wind-down.

The branch `park/<name>` is the slot's **parking branch**: where the worktree sits between
issues, and the only branch it holds while idle. Work goes on `<name>/<issue>-<slug>`,
branched from latest main at dispatch and deleted once merged. Keeping the two apart is
what makes the reset a checkout rather than a rebuild, and it is what the wind-down's
branch filter protects.

The `park/` prefix is load-bearing, not decoration. Git stores refs as files, so
`refs/heads/dana` and `refs/heads/dana/187-serialiser` cannot exist at once: parking on
the bare name blocks re-parking whenever a work branch still exists (`fatal: cannot lock
ref`), and blocks deleting a merged work branch while the slot sits on it. One round hit
both, three times, in a day. `park/dana` collides with nothing. A repo whose slots still
park on bare names migrates one slot at a time: `checkout -B park/<name> origin/main` in
the worktree, then delete the bare branch.

Symlink every dependency directory the project has, not just the top-level one; a nested
package with its own dependency tree fails its tests without the same treatment. The
worktree is outside the repo, so use absolute sources:

```sh
wt=~/.herdr/worktrees/<repo>/"$name"
ln -s "$PWD/node_modules"        "$wt/node_modules"
ln -s "$PWD/server/node_modules" "$wt/server/node_modules"
```

The consequence to hold onto: every worktree shares one dependency tree, so **never run
two installs at once** across worktrees, and a dependency change made in one worktree
reaches every sibling immediately, whether that sibling asked for it or not.

## The roster file

A herdr agent name is bound to a live process. It is cleared when the agent exits, is
released, or is replaced, and it must be unique among *live* agents. So the name alone is
not the slot. The durable slot is the workspace, the worktree and the parking branch; the
name is re-attached every time the agent starts.

Which means the roster has to be written down somewhere the next round can read it. One
row per slot:

| name | kind | workspace | worktree | parking branch | account | web port | api port |
|---|---|---|---|---|---|---|---|
| `ben` | claude | `w6` | `~/.herdr/worktrees/<repo>/ben` | `park/ben` | `<config dir>` | 52NN | 88NN |

Two columns exist here that the tmux version had no place for. **kind**: herdr starts any
agent it recognises, so a round can mix claude and codex workers, and the row is where
that choice is recorded rather than remembered. **account**: see below.

Workspace ids are opaque and are not reused after a close, so treat the id as a cache and
the label as the handle: re-derive ids from `herdr workspace list` at the start of every
round instead of trusting a written-down `w6`.

Names are lowercase by herdr's own rule, and that is the whole constraint. No shell
quoting hazard survives here, because nothing addresses an agent by concatenating a
session name with a colon.

## Accounts: the wrapper stops working

Quotas are per account, and a round put entirely on one hits the ceiling with every
worker mid-diff while the other sits untouched. Ask the maintainer how many accounts they
run agents on before sizing the round.

Then the herdr-specific half, which bites on the first round if it is missed:
**`herdr agent start` execs the agent kind's own binary from the pane's environment.** A
shell alias, a function or a wrapper script that exports a config dir is not consulted.
Measured: a herdr-created pane had no `CLAUDE_CONFIG_DIR` at all while the maintainer's
own session had one, and the agent started in that pane came up unauthenticated, on the
wrong account, with nothing but a small line of UI text to say so.

So the account is chosen when the **pane** is created, not when the agent starts:

```sh
wt=~/.herdr/worktrees/<repo>/"$name"
pane=$(herdr pane split "<slot root pane>" --direction down \
         --cwd "$wt" --env CLAUDE_CONFIG_DIR=<account config dir> --no-focus \
       | jq -r '.result.pane.pane_id')
```

`--cwd` is mandatory, not tidiness: **a split does not inherit the parent pane's working
directory.** Measured: it came back at `$HOME`. An agent started in that pane is in the
wrong repo entirely, and its first `git status` is the only thing that would tell you.

`herdr worktree create` takes no `--env`, so a slot on a non-default account puts its
agent in a split pane inside the slot's workspace rather than in the workspace's root
pane. A slot on the default account can use the root pane directly.

Read the account back off the process rather than off any UI. `pane process-info` gives
you the shell pid and the foreground argv as JSON, and on Linux the environment follows
from the pid:

```sh
pid=$(herdr pane process-info --pane "$pane" | jq -r '.result.process_info.shell_pid')
tr '\0' '\n' < /proc/$pid/environ | grep -m1 '^CLAUDE_CONFIG_DIR=' || echo 'NO ACCOUNT READ'
```

`NO ACCOUNT READ` covers both a pane launched with no account variable and an environment
that could not be read, and both want the same treatment: neither is a reading you can
split a round on. On macOS there is no `/proc`; `ps eww -p "$pid" -o command=` shows the
environment only for processes owned by the caller. Make the failure loud either way, or
you get a clean-looking table with an empty column that reads as an answer.

## The integration hook is per config dir

herdr recognises agents two ways: by reading the screen, and by an integration the agent
itself reports through. The integration installs into the agent's config directory, which
means **it installs per account**:

```sh
herdr integration status                       # resolves against the CURRENT environment
CLAUDE_CONFIG_DIR=<account> herdr integration status
CLAUDE_CONFIG_DIR=<account> herdr integration install claude
```

Measured: `integration status` reported claude "not installed" for the config dir actually
in use, while the default config dir had it installed and current. Nothing fails when the
hook is missing (screen detection carries on and the states below still work), but the
agent's own session id stops being reported, so `agent get` loses a field the round is
otherwise entitled to. Install and verify once per account, before the round, not after a
state reads oddly.

## Starting the agent

`agent start` needs a pane that is already at an interactive shell prompt with nothing
running in the foreground. It never creates, splits or moves layout.

```sh
herdr agent start "$name" --kind claude --pane "$pane" -- --dangerously-skip-permissions
```

Native agent flags go **after `--`**; the response echoes the resolved `argv`, so read it
back rather than assuming the flag landed. Without them the binary starts bare, which is
usually not what a worker wants: an orchestrator cannot answer permission prompts on a
worker's behalf and a worker stalled on one reads as blocked all round.

A successful start returns only once herdr has detected the expected agent in that pane
and considers it ready for input, measured at three to four seconds. If the agent comes
up blocked, the call returns `agent_not_ready` immediately but keeps the name usable for
`agent read` and `agent send-keys`: inspect it, clear whatever it is sitting on, and wait
for idle before prompting.

The first-run folder-trust prompt that used to swallow a tmux dispatch has nowhere to hide
here. A slot's worktree is a directory the agent has never seen, so the first start in a
fresh slot is exactly where it fires. Measured, on the first start into a new worktree:

```
agent_not_ready: agent ben is blocked during startup and is not ready for prompts
```

The agent reads `blocked`, not idle, and `agent read` shows the trust prompt itself. Mind
the selection before clearing it: the dialog's default highlighted option is **"No, exit"**
(measured, claude 2.1.x), so a bare `enter` quits the agent instead of trusting the folder.
Step down to "Yes, I trust this folder", confirm, wait, then dispatch:

```sh
herdr agent read     "$name" --source visible --lines 30   # confirm what it is sitting on
herdr agent send-keys "$name" down enter
herdr agent wait      "$name" --until idle --timeout 30000
```

Under tmux this same prompt was the worst kind of trap: the modal *is* the agent's UI, so a
"not a bare shell" check called the pane healthy, and the dispatch was typed into the modal
and lost. Here it is an error code and a state, before any work exists to lose. It does not
recur: the second start into the same worktree came up idle.

## What each state proves

`herdr agent list` returns every live agent with its status in one JSON call. This is the
whole monitoring apparatus; there is no pane to scrape and no spinner to match.

```sh
herdr agent list | jq -r '.result.agents[]
  | "\(.name // "-")\t\(.agent_status)\t\(.pane_id)\tfocused=\(.focused)\t\(.cwd)"'
```

| state | means | do |
|---|---|---|
| `working` | a turn is running | wait |
| `idle` | ready for input, and its tab has been seen in the focused UI | read it: finished, or waiting on an escalation |
| `done` | the same ready state, reached while nobody was looking | identical to `idle` for your purposes |
| `blocked` | herdr recognised an approval or question UI | inspect before sending anything; `agent prompt` will refuse |
| `unknown` | an agent is present that herdr cannot classify | **not** completion; investigate |

**Treat `idle` and `done` as one verdict.** The difference is only whether a human has had
that tab in view. CLI reads do not mark a tab seen, so an orchestrator that watches
through `agent list` will see `done` almost every time, and a round that treats `done` as
special is inventing a distinction that is about the maintainer's eyes, not the work.

**`unknown` is where the dead session hides.** A session that exhausted its retries on a
server error leaves a pane that is neither working nor ready, and `unknown` is what that
looks like from outside. Give a watcher a third verdict beside busy and ready: an agent
that is `unknown`, or is ready with an error or a resume hint on screen, is **dead** and
needs re-dispatching rather than more waiting. `herdr agent explain <name>` prints the
detection rule and the evidence behind whatever herdr decided, which is the instrument for
a state you do not believe.

**Ready is about the model, not the machine.** An agent that backgrounds a long command and
parks on its completion notification is ready by every measure herdr has, while the run it
started is still saturating the box. That trap survives the port intact: before acting on
a ready reading while such a run could plausibly still be up, confirm with a process check.

**Idle with no open PR** means the worker finished setup chatter or is waiting on an
escalated decision. Read it before concluding. An open PR from the agent's branch is the
reliable completion signal, and under `<agent>/<issue>-<slug>` the PR listing answers "who
owns this" without a second lookup.

## Reading an agent

```sh
herdr agent read "$name" --source recent-unwrapped --lines 120
```

`recent-unwrapped` joins soft wraps and is what you want for transcripts. `visible` is the
rendered viewport, `detection` is the snapshot herdr classifies against. Output is plain
text on stdout, not JSON.

If raising `--lines` reveals no more of a completed response, the agent is drawing on the
terminal's alternate screen and those rows never entered scrollback; no line count
recovers them. The fallback is to ask the agent to write its full response to a file in a
temporary directory and reply with the path, then read the file. Use that only after a
read has actually failed, never as the default shape of a request.

## Prompting

```sh
herdr agent prompt "$name" "<one line>" --wait --timeout 120000
```

`agent prompt` sends the text and an encoded Enter as one operation, honouring the pane's
live bracketed-paste mode. The tmux ritual around this is gone: a `sleep`, a separate
Enter, a paste chip that swallowed both, a long prompt that had to be shortened to survive
being sent. The reasons to point at a brief instead of pasting one are in
[orchestrator.md](orchestrator.md#dispatch); length is no longer among them.

`--wait` waits for the first settled `idle`, `done` or `blocked`. Do not restate those
with `--until`; use `--until` only for a state-specific wait, most usefully:

```sh
herdr agent wait "$name" --until blocked --timeout 600000
```

That is the escalation detector, and it is a first-class call rather than a poller with a
regex in it.

Three failure modes, all reported rather than silent:

**`agent_blocked`.** The agent is sitting at an approval or question dialog, and the
prompt is refused *before any bytes are written*. Inspect the dialog and ask the
maintainer; do not answer it on their behalf.

**`agent_prompt_stalled`.** No observed lifecycle change within five seconds. It has two
causes and they want opposite responses, so read the agent before doing anything:

- The input was genuinely swallowed. Seen twice on a freshly started agent, intermittently,
  in a session where a later prompt to the same agent worked. Recovery is to read the
  agent, clear the input line with `herdr agent send-keys <name> ctrl+u` if the text is
  sitting there unsent, and prompt again.
- The text was a client-side command that starts no turn. `/clear` is the one you will hit:
  measured, the transcript showed it had submitted and the screen had cleared while the
  agent's state and sequence number never moved, and the call still returned
  `agent_prompt_stalled`. Nothing is wrong and re-sending is a mistake.

**A prompt to an already-working agent is not evidence of anything.** herdr's wait tracks
lifecycle state, not your individual turn, so completion of the turn that was *already*
running satisfies it. Text sent to a busy agent queues in its input and is picked up when
the current step ends, which is exactly what you want for a mid-work correction, but
`--wait` returning does not mean your message was read.

Logical keys, validated before any bytes are written, cover the interactive UI:

```sh
herdr agent send-keys "$name" esc
herdr agent send-keys "$name" ctrl+c
```

## Resetting a slot between issues

Run it after a PR merges, before the next dispatch, and over the whole roster at the start
of a round. Both halves matter: a fresh agent on last issue's branch is as broken as a
stale agent on the right one.

```sh
wt=~/.herdr/worktrees/<repo>/"$name"

git -C "$wt" status --porcelain          # silent FIRST, or stop here
git -C "$wt" fetch origin -q
git -C "$wt" log --oneline origin/main..HEAD   # silent too, or stop here
git -C "$wt" checkout -B "park/$name" origin/main

herdr agent prompt "$name" "/exit"       # returns; the name is released
herdr agent start  "$name" --kind claude --pane "$pane" -- --dangerously-skip-permissions
```

**Both checks go first.** `checkout -B` moves the branch pointer and keeps the
working tree, so uncommitted work does not fail loudly at reset: it follows the agent into
its next issue and turns up later as an unexplained hunk in an unrelated PR. The `log`
check catches the committed counterpart: work sitting on the parking branch because an
agent committed before cutting its work branch, which the checkout would orphan without
a word. A non-silent
answer from either means the last issue did not finish. Find out what it is before resetting anything,
because after the checkout you no longer know which branch it belonged to.

**Rebuild the agent; do not `/clear` it.** This is the one place the tmux version's
difficulty survives, and the fix is to stop trying. A clear is not machine-verifiable:
it moves no state herdr can report, so the only witness is a context meter rendered in the
UI, which is exactly the thing that was truncated off a narrow status line and read as a
successful clear when it was not. A rebuild is verifiable by construction: `/exit` frees
the name, `agent start` returns JSON naming the agent and its state, and a fresh session
starts at zero because it is a fresh session. Measured at under four seconds, against a
worktree, a workspace and a parking branch that all survive it untouched. That separation
is why provisioning happens once and this is cheap.

One exception, in [orchestrator.md](orchestrator.md#multi-track-rounds): a genuine linear
dependency chain keeps its agent and does **not** rebuild, because the previous slice's
code is this slice's foundation. It still re-parks on the freshly merged main.

**Check the model on the same pass.** A model switch inside one worker session rewrites the
shared profile every session opened afterwards reads, silently; a whole round has run on
the wrong model with nobody noticing until well in.

## Quotas and meters

Usage limits are per-session rolling windows with staggered resets, not one account-wide
daily ceiling. Agents started at different times carry different reset clocks: one can
hard-stop while a sibling started an hour earlier still has headroom.

The meter itself lives in the agent's UI, so reading it costs one `agent read` per agent
and there is no cheaper source:

```sh
herdr agent read "$name" --source visible --lines 40 | grep -m1 'weekly:'
```

Three traps carry over unchanged. A **just-started** agent renders the meter before it has
real numbers, so wait for the reset date to fill in. The meter is per **account**, so every
agent on one account moves together and the useful question is never "how is this worker
doing" but "which account has headroom". And **a parked agent's meter is stale, and a stale
one impersonates the other account**: two clean groups at different percentages resetting
the same day look exactly like a two-account split and have been one account with one
group's figure hours old. Read the account off the process, per the section above, and take
headroom from an agent that has just transacted.

Level the round rather than alternating: which account is behind inverts between rounds. A
whole round on one account is correct when the other has no week left.

**Local shell work does not consume the model's usage window**, so the orchestrator keeps
merging, verifying and resolving conflicts while agents sit limited. A hard limit is a
message in the transcript, not a meter reading, and a limited agent's "stop and wait versus
spend money to continue" prompt is never the agent's call: relay it up.

**Re-home a limited worker rather than winding it down.** A hard limit stops the agent, not
the slot: the worktree, the parking branch and any commits survive. If the other account
has headroom, free the name, put a new pane on that account, and re-dispatch the same
issue. Winding the worker down without a replacement donates the rest of its issue's
wall-clock to nothing.

```sh
herdr agent prompt "$name" "/exit"    # or close its pane: the name frees when the process dies
pane=$(herdr pane split "<slot root pane>" --direction down --cwd "$wt" \
         --env CLAUDE_CONFIG_DIR=<healthy account> --no-focus | jq -r '.result.pane.pane_id')
herdr agent start "$name" --kind claude --pane "$pane" -- --dangerously-skip-permissions
```

Close the limited pane and update the roster row's account column, or the next round reads
a stale binding. What does not survive is the session's memory: transcripts live in the
account's own config dir, so a resume cannot cross accounts. The re-dispatch names the
branch and tells the worker to read `git status` and `git log` there first and continue
from what exists instead of restarting. Two boundaries: re-homing spends no money, so it
is the orchestrator's own call, unlike the pay-to-continue prompt; and a worker near its
ceiling with an issue nearly done finishes cheaper than it re-homes, so re-home at the
hard stop rather than on a projection.

## Watchers

`herdr agent wait` covers most of what a poller used to do, and it is a blocking call with
a timeout rather than a loop with a heuristic in it. What survives from the tmux version:

- **Scope any waiting to actively-working agents.** A parked or merged agent is ready by
  definition and satisfies a ready-wait instantly.
- **A rebased branch keeps its PR's identity**, so a re-push alone will not trip a "new PR"
  trigger. Catch that completion through the agent's state instead.
- **A watcher outlives the session that armed it, and its events are indistinguishable from
  your own.** Census running watchers before arming a new one, kill anything older than the
  current round by pid, and name the round in the watcher's own description so a stray
  event self-identifies. A kill pattern matching on process name self-matches the shell
  that launched it; inside an `until ! pgrep -f <name>` loop that is worse than a wrong
  kill, because the waiting shell's own argv satisfies the pattern forever.

## Worktree traps

**A worker worktree that ends up on the main branch holds a staged reversion of every
sibling's merged work.** A forced checkout gets there; then main keeps moving under it
while its index stays frozen, and the index becomes a diff from the *new* main back to the
*old* one: dozens of staged deletions across files the worker never touched, one commit
from looking like a deliberate revert of everyone else's work.

The trigger is ordinary: the instant a worker's own PR merges and it syncs once its feature
branch is gone. Run the census as part of the merge step, not only at wind-down:

```sh
git worktree list | grep -E 'worktrees/.*\[main\]' || echo "none on main"
git -C ~/.herdr/worktrees/<repo>/<name> checkout -B park/<name> origin/main   # recovery
```

Caught right after the merge the tree is still clean and the fix costs nothing and needs no
agent turn. Tell the worker afterwards, so it does not sync back onto main again. The
reusable symptom: **when a worktree shows deletions of code you never touched, check what
its HEAD is on before treating them as a conflict.**

**The stash is repo-wide.** `git stash` lives in the shared git directory, so `stash@{0}` is
"the newest entry pushed by anybody". Two workers stashing around the same moment can swap
each other's work. **Workers must not stash at all**: build a baseline in a throwaway
worktree at the commit you want to compare against, or copy a file out by hand. If it
happens anyway, do not simply tell the loser to pop. By then they have often redone and
committed the same work, so popping conflicts with their own newer commit and reads as lost
work twice over. Turn the entry into a real branch ref so it survives, diff it against what
their branch holds now, and drop it only once nothing is missing.

**Renaming the repo directory orphans every worktree.** Each worktree records the absolute
path of the main checkout's git directory. The fix is `git worktree repair <path>...` from
the main checkout, **never `git worktree prune`**, which takes "unreachable" at face value
and deletes the administrative records. Repair fixes the git pointer only: absolute
dependency symlinks now dangle, scripts holding a literal old path break, and the agent
harness's per-project state is keyed by directory path, so a rename silently starts an
empty memory store unless you move it across by hand.

## Round wind-down

1. Merge whatever PRs remain (see [the merge gate](merge-gate.md)).
2. Run the full gate on the result: build, unit suite, typechecker, whole end-to-end suite.
   **Kill stale servers first** (a config that reuses an already-running dev server will
   happily reuse one left from an earlier run against an old build) and **run at a reduced
   worker count**, since timing-sensitive tests flake under full-core parallelism and retry
   identically under the same load. A test flaky only under load is a hardening follow-up,
   not a release blocker; confirm it by re-running that spec alone.
3. Reset every slot, per [the reset above](#resetting-a-slot-between-issues): re-park each
   worktree on its parking branch at the new tip and rebuild each agent. A worktree can
   never sit on main; the primary checkout owns that. **Re-park before deleting branches**:
   deleting one still checked out in a worktree is refused.
4. Branch hygiene:
   - Delete local and remote branches **from their own separate listings**: a feature branch
     is often already gone locally while still on the remote.
   - **Delete only merged branches with a slash outside `park/`.** Every feature branch is
     `<agent>/<issue>-<slug>` and every parking branch is `park/<name>`, so one grep and one
     exclusion protect every parking branch, present or retired, with nothing to derive and
     nothing to maintain. It is not a heuristic that happens to work: the two kinds of
     branch are named by different rules on purpose.
   - Keep a retired agent's parking branch. Waking that slot later needs it to exist.
   - Build the delete list once, eyeball it, then interrogate **that** list. A guard that
     re-derives its own protected filter from the raw listing matches every protected branch
     every time, which is a false alarm on every clean wind-down, worse than no guard:
     because the one real fire looks identical to the noise you have learned to click past.
5. Reap stale in-progress labels, and **sweep the open issues too**: a closed issue wearing
   the label is harmless noise, an open one is a lie the next scouting pass acts on. Check
   against live agents rather than issue state, cross-referencing open, labelled issues
   against branches currently checked out in worktrees, and comment when you clear one
   rather than silently unlabelling, since the label was often the only record the item was
   underway. Verify removal against the per-issue label read, not a list command that may
   serve a cache.
6. Release, per whatever release process the project defines.

## Retiring a slot

Rare, and usually wrong. A slot between issues costs a worktree and an idle pane, and the
reset above returns it to a clean state far more cheaply than provisioning rebuilds it.
Retire one when the roster is genuinely oversized for the box, or a worktree is damaged past
repair.

```sh
herdr agent prompt "$name" "/exit"
herdr worktree remove --workspace <slot workspace id> --force   # removes worktree AND workspace
git push origin --delete "$name/<issue>-<slug>"                 # merged feature branches only
```

**Do not delete the parking branch.** It holds nothing but a pointer at some past main,
and keeping it is what lets the slot be re-opened later with
`herdr worktree open --workspace "$HERDR_WORKSPACE_ID" --branch "park/$name"`: no `-b`, no
history to reconstruct. Deleting it saves nothing and costs the next round a decision about
whether the name is safe to reuse.

Do not close workspaces, tabs or panes you did not create, and never run `herdr server stop`
from inside a live session: it takes the server and every pane process with it.
