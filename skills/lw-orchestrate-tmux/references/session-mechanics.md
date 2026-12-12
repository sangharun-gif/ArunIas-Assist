# Session mechanics

## Provisioning an agent slot

Once per agent, ever. The name comes from the roster (see
[orchestrate-tmux.md](orchestrate-tmux.md#the-roster-and-the-slot)) and is a person's, not the work's: the slot outlives
every issue it takes. From the main checkout:

```sh
session=<session> name=<roster name>     # every window target below is "${session}:${name}"
git worktree add .claude/worktrees/"$name" -b park/"$name" main   # park/"$name" is the parking branch
ln -s "$PWD/node_modules"        .claude/worktrees/"$name"/node_modules
ln -s "$PWD/server/node_modules" .claude/worktrees/"$name"/server/node_modules
tmux new-window -d -t "$session" -n "$name" -c "$PWD/.claude/worktrees/$name"
tmux send-keys  -t "${session}:${name}" '<launcher>' Enter

# a fresh worktree can stop on a first-run folder-trust prompt: clear it before dispatching
tmux capture-pane -pt "${session}:${name}" | grep -q 'trust this folder' &&
  tmux send-keys -t "${session}:${name}" Enter
```

The branch `park/"$name"` is the slot's **parking branch**: where the worktree sits
between issues, and the only branch it ever holds while idle. Actual work goes on
`<agent>/<issue>-<slug>`, branched from latest main at dispatch and deleted once merged.
Keep the two apart deliberately: the parking branch is what makes the reset below a
checkout rather than a rebuild, and it is what the wind-down's branch filter protects.

The `park/` prefix is load-bearing, not decoration. Git stores refs as files, so
`refs/heads/dana` and `refs/heads/dana/187-serialiser` cannot exist at once: parking on
the bare name blocks re-parking whenever a work branch still exists (`fatal: cannot
lock ref`), and blocks deleting a merged work branch while the slot sits on it. One
round hit both, three times, in a day. `park/dana` shares a prefix with nothing and
collides with nothing. A repo whose slots still park on bare names migrates one slot at
a time: `checkout -B park/<name> origin/main` in the worktree, then delete the bare
branch.

**Brace every window target**, as above. The braces are not style: a target
written `"$session:<literal>"` is a live bug under zsh, and the round it bites
is the round that hand-writes one send to one worker. See the pane traps below.

Symlink every dependency directory the project has, not just the top-level
one: a nested package with its own dependency tree fails its tests without
the same treatment. The consequence to hold onto: every worktree shares one
dependency tree, so **never run two installs at once** across worktrees, and
a dependency change made in one worktree reaches every sibling immediately,
whether that sibling asked for it or not.

## Resetting an agent between issues

The counterpart to provisioning, and the reason provisioning happens once. Run it
after a PR merges, before the next dispatch, and over the whole roster at the start of
a round. Both halves matter: clearing the session without re-parking the worktree
leaves an agent with a blank memory sitting on last issue's branch.

```sh
tmux send-keys -t "${session}:${name}" '/clear'; sleep 1
tmux send-keys -t "${session}:${name}" Enter
# then read the context meter back: it must show empty

git -C .claude/worktrees/"$name" status --porcelain     # silent, or stop here
git -C .claude/worktrees/"$name" fetch origin -q
git -C .claude/worktrees/"$name" log --oneline origin/main..HEAD   # silent too, or stop here
git -C .claude/worktrees/"$name" checkout -B park/"$name" origin/main
```

**Both checks go first, not last.** `checkout -B` moves the branch pointer and
keeps the working tree, so uncommitted work does not fail loudly at reset: it follows
the agent into its next issue and turns up later as an unexplained hunk in an unrelated
PR. The `log` check catches the committed counterpart: work sitting on the parking
branch because an agent committed before cutting its work branch, which the checkout
would orphan without a word. A non-silent answer from either means the last issue did
not actually finish. Find out what it is before resetting anything, because after the
checkout you no longer know which branch it belonged to.

**Verify the clear took.** The context meter is the only honest answer. A pending
confirmation dialog swallows the clear command; answer it first, then the queued clear
needs one more Enter. If it still won't take, stop retrying and rebuild the window: a
fresh session starts at zero, and the worktree and parking branch survive it untouched,
which is the point of keeping them separate from the session in the first place.

The old issue's context costs tokens and bleeds stale assumptions into the next task,
and an agent that still remembers last issue's branch will try to build on it.

One exception, in [orchestrator.md](orchestrator.md#multi-track-rounds): a genuine
linear dependency chain keeps its agent and does **not** clear, because the previous
slice's code is this slice's foundation. It still re-parks on the freshly merged main.

## Spread a round across accounts

If your launcher supports more than one account, each has its own quota, and
a round run entirely on one account can hit its ceiling within minutes while
the other sits untouched. A round once started every worker on the same
account and watched most of them hit a hard weekly limit within the same two
minutes, mid-diff, while the other account sat well under half used. One
exhausted account took the whole round down at once; splitting the load would
have let the other carry half of it and neither would have run out.

**Read the meters before choosing the split.** The goal is *level*, and which
account is behind inverts between rounds, so a mechanical alternation is wrong
exactly when the two have already diverged. A later round opened with one
account over 90% of its weekly window and the other in single digits, the
mirror image of the round that motivated the rule. Alternation was about to
send two workers onto the nearly-exhausted account; caught at the first pane
read, before either had committed anything, the fix cost only a re-dispatch.

Corollary: **a whole round on one account is correct when the other has no
week left.** An account with hours left before reset and 90%+ used has
nothing to level against: putting every worker on its healthier sibling
isn't a violation, it's the rule doing its job.

## Reading a usage meter

The meter lives in the terminal UI, not on disk. Reading it costs one
capture per window, and there's no cheaper source:

```sh
for w in $(tmux list-windows -t "$session" -F '#{window_name}'); do
  printf '%s: ' "$w"; tmux capture-pane -pt "${session}:${w}" | grep -m1 'weekly:'
done
```

Four traps. A **just-launched** window renders the meter before it has real
numbers, so wait for the `resets <date>` field to fill in before trusting a
blank or saturated-looking percentage. The meter is per **account**, not per
window, so every window on one account moves together; the useful question is
never "how is this worker doing" but "which account has headroom".

**A parked pane's meter is stale, and a stale one impersonates the other
account.** This is the dangerous one: because the meter really is
per-account, a disagreement between windows normally *is* proof they're on
different accounts, which is exactly the read you're trying to make. Six
parked panes once formed two clean groups at different percentages resetting
the same day: a textbook two-account split. It was one account, one group's
figure was hours stale from before those panes were last touched, and the
moment they were nudged they all snapped to the other group's number. Believed
as read, "spread the load" would have piled everything onto the fuller half of
a single account while thinking it was choosing between two.

So **read the account off the process, not the meter**. It cannot go stale:

```sh
for w in $(tmux list-windows -t "$session" -F '#{window_name}'); do
  pid=$(tmux list-panes -t "${session}:${w}" -F '#{pane_pid}' | head -1)
  child=$(pgrep -P "$pid" | head -1); pid=${child:-$pid}
  if [ -r /proc/$pid/environ ]; then                              # Linux
    env=$(tr '\0' '\n' < /proc/$pid/environ)
  else                                                            # macOS
    env=$(ps eww -p "$pid" -o command= | tr ' ' '\n')
  fi
  printf '%-8s %s\n' "$w" \
    "$(printf '%s\n' "$env" | grep -m1 '^CLAUDE_CONFIG_DIR=' || echo 'NO ACCOUNT READ')"
done
```

**Both halves of that branch matter, and so does the fallback string.** There is
no `/proc` on macOS, which is the platform the rest of these mechanics assume:
the `tr` fails, the substitution yields an empty string, and the loop prints a
clean-looking table with an empty account column for every window. That is the
worst possible shape for this particular check, because the section above has
just told you this is the reading that cannot go stale, the one to trust when
the meters disagree. An empty result does not look like a broken command; it
looks like an answer. A check whose failure mode is indistinguishable from a
valid answer is worse than no check, so make it fail loudly.

`NO ACCOUNT READ` covers two cases and both want the same treatment. Either the
environment couldn't be read, or it was read and holds no account variable at
all, which means that window was launched bare rather than through an
account wrapper, the one thing kickoff says never to do. Neither is a reading
you can split a round on.

The macOS form has one caveat worth stating: `ps eww` shows the environment
only for processes owned by the caller. Fine for your own round, not for a
shared box.

Take that account's actual headroom from a pane that has just transacted (a
freshly dispatched worker, or a one-word probe sent for the purpose), never
from a parked one. Last: **a hard limit is a message in the transcript, not a
meter reading**, and that one is real. The literal "you've hit your limit"
text means the agent has stopped and will not resume on its own.

## Rolling windows, not a daily cap

Usage limits are per-session rolling windows with staggered resets, not one
account-wide daily ceiling. Agents started at different times carry different
reset clocks: one can hard-stop while a sibling started an hour earlier still
has full headroom, so read each agent's own meter rather than declaring a
blanket stall across the round.

Two corollaries. **Local shell work (build, tests, git, the tracker CLI)
does not consume the model's usage window**, so the orchestrator keeps
merging, verifying, and resolving conflicts even while agents sit limited.
And a limited agent's "stop and wait" versus "spend money to continue" prompt
is never the agent's call: relay it up rather than letting either the agent
or habit decide. Re-homing the worker onto an account with headroom (next
section) is a third answer to that prompt, and that one is yours to make.

## Re-home a limited worker on the account that still has a week

A hard limit stops the agent, not the slot. The worktree, the parking branch
and any commits survive, which is the separation the slot design pays for, so
the recovery is a rebuild on the other account, not a wind-down: kill the
window, recreate it against the same worktree with the healthy account's
launcher, and re-dispatch the same issue. Winding the worker down without a
replacement donates the rest of its issue's wall-clock to nothing; if the
round is worth continuing, the slot is worth re-homing.

```sh
tmux kill-window -t "${session}:${name}"
tmux new-window -d -t "$session" -n "$name" -c "$PWD/.claude/worktrees/$name"
tmux send-keys  -t "${session}:${name}" '<healthy account launcher>' Enter
# then the folder-trust check from provisioning, then re-dispatch
```

What does not survive is the session's memory: transcripts live in the
account's own config dir, so `/resume` cannot cross accounts. Say so in the
re-dispatch rather than pretending the slot is fresh: name the branch, and
tell the worker to read `git status` and `git log` there first and continue
from what exists instead of restarting.

Two boundaries keep this from churning. Re-homing spends no money, so unlike
the pay-to-continue prompt it is the orchestrator's own call. And don't
pre-empt on a projection: a worker near its ceiling with an issue nearly done
finishes cheaper than it re-homes, because the lost session memory costs a
full re-read. Re-home at the hard stop; between issues, when the meters have
diverged, move a slot with the same rebuild, which is already the escalation
path when a clear will not take.

## Launcher gotchas

Start the launcher bare (no inline task, no flags) and deliver the task as
a separate message once the UI is up. A session started with the prompt baked
into the launch command, or with a resume flag, has died mid-run instead of
starting clean.

**A fresh window can eat the first keystroke.** Shell startup can throw up a
prompt of its own that swallows the leading character of whatever you send
next, landing a truncated command at the shell instead of launching the
agent. Confirm the UI actually came up before dispatching, and read that check
as three states rather than two: the agent's own prompt glyph and status line,
**and no modal**. If the pane still shows a bare shell, send the launch command
again.

**A first-run folder-trust prompt passes a "not a bare shell" check.** A newly
provisioned slot launches the agent in a directory it has never seen, and one of four
has stopped here instead of coming up:

```
 ❯ 1. Yes, I trust this folder
   2. No, exit
```

It survives the skip-permissions flag the launcher wrappers use: a different
gate from the permission mode. The trap is that the trust prompt **is** the
agent's UI, so a pane sitting on it is not a bare shell, the stated check says
"up", and the dispatch lands in a modal that consumes it. The stated recovery
makes it worse: sending the launch command again types the launcher into the
modal. This is the same class as the dead pane that reads as busy, and wants
the same treatment: a pane is up, down, or **waiting on a modal**, and only the
third is fixed by a bare Enter. Clear it in the setup block, before dispatch,
as shown above. A round creates N new directories at once, so a round is where
this fires N times, on the first launch, before there is any work to lose; it
showed on one of four windows launched identically seconds apart, so whatever
makes it intermittent is not something an orchestrator can rely on.

## Recover a dead session

If a pane has dropped to a shell prompt showing a resume hint with a session
id, don't run that printed resume command from the shell: it starts without
your usual permission mode, on the wrong profile, and stalls on prompts you
can no longer answer non-interactively. Launch a fresh session in the window
and resume *from within* it instead:

```sh
tmux send-keys -t "${session}:${name}" '<launcher>' Enter
# wait for the UI, then:
tmux send-keys -t "${session}:${name}" '/resume <id>'
sleep 1
tmux send-keys -t "${session}:${name}" Enter
```

Check the worktree's git state before nudging. If the branch already holds
the finished commits, the recovery is just "push and open the PR".

## Resetting a session between issues

A clear command can land as a literal chat message instead of taking effect.
It echoes into the transcript as if typed, and context size doesn't move.
Extra Enters don't help. **Verify against the context meter, not the usage
meter beside it**: usage is unrelated to conversation size and will mislead
you into believing a reset took when it didn't.

**And that verification isn't always available.** At a narrow enough pane
width the context meter is truncated off the status line entirely. That's not
a reason to squint at an ambiguous transcript and guess. It's a reason to
skip verification and rebuild outright, since a freshly launched session needs
none: it starts at zero by construction. One round read an unclear status
line as a successful clear, dispatched into it, and watched the context climb
from the old session's baseline instead of from zero: the new task had
landed on top of the old session's unfinished context.

## Pane and window traps

**Two windows with the same name make sends land somewhere you didn't
choose, and nothing errors.** The multiplexer resolves a target by exact
match, then prefix, then glob, and with two windows sharing a name it silently
picks one. A rebuild that leaves the old window alive while creating a
same-named replacement can send the relaunch to the old window and the
dispatch to the new, empty one; the new window sits at a shell prompt and
swallows the paste into a shell continuation, with no error and no agent
output. It reads as a worker that took its task and went quiet. Never let two
windows share a name, even briefly. Kill the old one and confirm it's gone
before creating the replacement.

**An unbraced target with a literal window name lands on a different window
under zsh, which is the default login shell on macOS.** zsh reads `$var:x` as a
[parameter modifier](https://zsh.sourceforge.io/Doc/Release/Expansion.html#Modifiers)
when `x` is a modifier letter: the modifier eats its letter and the rest of the
word is concatenated to the result, so with `session=mysession`,
`"$session:registry"` is not the `registry` window: `:r` takes the extension off
the session name and the leftover `egistry` is appended, giving
`mysessionegistry`. The failure isn't silent, but the error names a target
nobody typed (`can't find pane: mysessionegistry`), so it reads as a
multiplexer problem rather than a quoting one. The biting first letters are
`a c e h l q r s t u`.

That list is why a round names its agents rather than inheriting names from the work;
the safe and unsafe roster names are in
[orchestrate-tmux.md](orchestrate-tmux.md#the-roster-and-the-slot). A clear roster is a
second line of defence, not the fix: brace anyway.

And it's intermittent in
the worst way: `-t "$session:$name"` inside a loop is safe, because the character
after the colon is `$`. The same command hand-written for one specific window is
not. So a round sets four workers up correctly through a loop, and then a single
hand-written send to one of them goes somewhere else, minutes later. Brace every
target, everywhere: `-t "${session}:${name}"`.

**Killing windows by index inside a loop over a pre-computed list kills the
wrong windows.** The session renumbers after every kill, so indices collected
up front go stale after the first kill: the second kill hits whatever moved
into that slot, not what you meant. This has taken out a worker mid-issue
with uncommitted work in its tree, purely because two kills were queued
together. Kill one window at a time, re-list after each, or target by name
once names are unique.

**A session that died on an API error leaves a corpse that reads as busy.**
An agent that exhausts its retries on a transient server error dies without
picking up its dispatch, but the pane keeps showing the error text frozen on
screen, exactly what a naive activity watcher treats as ongoing work. A round
lost real time blocked behind a PR that was never coming, from a session that
had, in fact, stopped. Give a watcher a third verdict beside busy and idle: a
pane that's idle but showing an error or a resume hint is **dead**, and needs
re-dispatching, not more waiting.

**A pasted dispatch prompt can collapse into a paste chip that the trailing
Enter does not submit.** A long prompt into a freshly launched session can
sit unsent as a paste indicator. Extra Enters treat the symptom; the cause is
that the dispatch is long, and the fix is upstream of the keypress: send one
line pointing at a brief file instead of pasting the brief, per
[dispatch](orchestrator.md#dispatch). If you paste a long prompt anyway, send a
few additional bare Enters and confirm pickup by watching the session actually
start working. Never assume the first Enter landed.

## Watchers and pollers

Traps in event-polling loops that watch panes for you:

- **Baseline-exclude** whatever's already open at poll start and fire only on
  genuinely new events, or the loop busy-loops on something you're
  intentionally holding.
- **Scope idle detection to actively-working agents**: a parked or merged
  agent is idle by definition and fires spuriously if left in scope.
- **A rebased branch or PR keeps its identity** across the rebase, so a
  re-push alone won't trip a "new PR" trigger: catch that completion through
  the idle detector instead.
- A kill pattern matching on process name (`pkill -f <name>`) **self-matches
  the shell that launched it**: bracket the pattern, and never run the kill
  in the same compound command as whatever relaunches the thing, since the
  relaunch's own command line contains the name too. The same trap inside a
  wait loop (`until ! pgrep -f <name>`) is worse: it spins forever instead of
  failing, because the waiting shell's own argv satisfies the pattern it's
  waiting to see disappear: no exit code, no error, just a loop that never
  ends while the thing it's "waiting" on finished long ago.
- **Launch a watcher tracked, not with a trailing ampersand**: an ampersand
  orphans it with no way to be notified; tracked, it can wake you back up.
- **A watcher outlives the session that armed it, and its events are
  indistinguishable from your own.** Nothing stops a persistent poller when
  its launching session ends, and its events get delivered to whichever
  session is live now. A stale watcher from a previous round can fire false
  verdicts off state that has nothing to do with the current workers, and a
  second watcher's verdicts silently compete with yours on any pane you both
  cover. Census running watchers before arming a new one, kill anything
  visibly older than the current round by pid (never `pkill -f`, per the trap
  above), and name the round in your watcher's own description so a stray
  event self-identifies as belonging to the wrong one.

## Worktree traps

**A worker worktree that ends up on the main branch holds a staged reversion
of every sibling's merged work.** Not something a worker drifts into
casually: checking out main a second time normally refuses, since one
worktree already holds it, but a forced checkout, or an equivalent override,
lands there anyway. Once it has, main keeps moving under it as the
orchestrator merges and pulls on the primary checkout, while the worktree's
index stays frozen at the moment it checked out. The index becomes a diff
from the *new* main back to the *old* one: dozens of staged deletions across
files the worker never touched, one commit from looking like a deliberate
revert of everyone else's landed work.

The trigger: **the instant a worker's own PR merges and it syncs once its
feature branch is gone.** That's the ordinary case, not a rare misstep: every
worker about to be reassigned is a candidate the moment its PR lands, because
syncing "back to main" after your own branch disappears is a natural next
move. Caught right after merge, before main advances further, the fix is
free: a clean tree, nothing at risk. Caught late, the staged diff has grown
with every subsequent merge.

Run the census as part of the merge step itself, not only at wind-down: one
line, checked by worktree, not by branch name:

```sh
git worktree list | grep -E 'worktrees/.*\[main\]' || echo "none on main"
```

Recovery needs no agent turn. Do it yourself:

```sh
git -C .claude/worktrees/<name> checkout -B park/<name> origin/main
```

Then tell the worker, so it doesn't sync back onto main again. The reusable
symptom, wherever you notice it: **when a worktree shows deletions of code
you never touched, don't resolve them as a conflict: check what its HEAD is
on first.**

## The stash is repo-wide

`git stash` lives in the shared git directory, not inside any one worktree.
`stash@{0}` means "the newest entry pushed by anybody", not by you. Two
workers stashing around the same moment can swap each other's work: one pops
expecting its own change and gets a sibling's, while its own sits one entry
further down, unseen.

**Workers must not stash at all.** To measure a before/after delta, build the
baseline in a throwaway worktree checked out at the commit you want to
compare against, rather than stashing your own branch to get a clean tree.
For a one-off local tweak you need to set aside temporarily, copy the file
out by hand and restore it by hand.

Recovery, if it happens anyway, is not the obvious move. **Don't just tell
the loser to pop the entry**: by the time you notice, they've often already
redone and committed the same work, so popping an older snapshot conflicts
with their own newer commit and reads as lost work twice over. Diff the
stashed entry against what their branch holds now, and only act if something
is genuinely missing. While you decide, preserve rather than drop it: turn
it into a real branch ref first, so it survives even if another stash
operation touches the stack again, and only drop it once nothing is missing.
If you must pop a specific entry, pop it by explicit index after confirming
which branch it belongs to, never the bare form, which always grabs
whatever is newest; the stash list is essentially never empty in an active
repo, so a bare pop reliably lands *something*, just not necessarily yours.

## Renaming the repo directory orphans every worktree

Each worktree's git pointer records the *absolute path* of the main
checkout's git directory. Rename that directory and every worktree still
points at the old path: `git worktree list` marks all of them prunable, and
any git command run directly against a worktree fails.

**The fix is `git worktree repair <path>...` from the main checkout, never
`git worktree prune`.** Repair rewrites both halves of the broken pointer with
no data loss and nothing to re-add. Prune is the trap: it takes "unreachable"
at face value and deletes the administrative records, turning a cosmetic path
mismatch into actual data loss. If a prune already happened, the checkouts
usually still exist on disk as orphan directories. Diff each against the
repo before assuming its contents are gone, then re-add it against its
still-existing branch (no `-b`; the branch survived the prune even though the
worktree registration didn't).

Repair fixes the git-level pointer only: finish the job by hand for
everything else the old path was baked into: absolute symlinks into the old
path (the dependency symlinks from setup) now dangle; any script that `cd`s
to a literal old path breaks; documentation naming the checkout in prose is
now wrong; and the agent harness's own per-project state is typically keyed by
directory path, so a rename silently starts a brand-new, empty memory store
unless you move the old path's contents across by hand.

## Round wind-down

When the round is called done:

1. Merge whatever PRs remain (see [the merge gate](merge-gate.md)).
2. Run the full gate on the result: build, unit suite, typechecker, and the
   whole end-to-end suite. Two traps: **kill stale servers first**. A test
   config that reuses an already-running dev server will happily reuse one
   left from an earlier run against an *old build*, failing every
   server-backed spec for reasons unrelated to the release; and **run at a
   reduced worker count**: timing-sensitive tests asserting inside a short
   fixed window can flake under full-core parallelism, since CPU contention
   pushes the assertion past its window and retries fail identically under
   the same load. A test flaky only under load but clean in isolation isn't a
   release blocker: file it as a hardening follow-up, confirmed by re-running
   that one spec alone.
3. Reset every agent, per [the reset above](#resetting-an-agent-between-issues):
   clear each session, verified against the context meter (never the usage meter), and
   re-park each worktree on its own parking branch at the new tip. A worktree can never
   sit on main itself: the primary checkout owns that. **Re-park before deleting
   branches**: deleting one still checked out in a worktree is refused.
4. Branch hygiene:
   - **Delete only merged branches with a slash outside `park/`.** Every
     feature branch is `<agent>/<issue>-<slug>` and every parking branch is
     `park/<name>`, so one grep and one exclusion protect every parking
     branch, present or retired, with nothing to derive and nothing to
     maintain. This is not a heuristic that happens to work: it holds because
     the two kinds of branch are named by different rules on purpose. Keep a
     retired agent's parking branch rather than deleting it: waking that slot
     later needs it to still exist (re-adding a worktree against an existing
     branch needs no `-b`).
   - Delete local and remote branches **from their own separate listings**:
     a feature branch is often already gone locally while still on the
     remote, so a list derived from one side misses the other.
   - If you parse `git branch` output for anything beyond that filter, strip
     both the current-branch marker and the checked-out-elsewhere marker
     before matching: every parking branch carries the second, and a pattern
     that missed it once deleted a branch out from under a live worktree.
   - **Run safety checks against the already-filtered delete list, not the
     raw listing.** A guard that re-derives its own "protected" filter from
     scratch, instead of interrogating the list you're about to act on, will
     match every protected branch every time: a protected branch is by
     definition present in the raw listing before filtering. That's a false
     alarm on every clean wind-down, worse than no guard: a check that cries
     wolf every time is one you learn to click past, and the one real fire
     looks identical to the false ones. Build the delete list once, eyeball
     it, then interrogate that same variable.
5. Reap stale in-progress labels. **Sweep the open issues too: that's the
   half that actually misleads.** A closed issue wearing the label is
   harmless noise. An *open* one is a lie the next scouting pass acts on: it
   reads the label as "already claimed" and skips it. This accumulates around
   multi-part work labelled once when the first slice is dispatched and never
   cleared when that slice's agent moves on, because closing one slice never
   touches the parent. Check against live agents, not issue state: cross-
   reference open, labelled issues against branches currently checked out in
   worktrees; anything left over is stale. **Comment when you clear it**
   rather than silently unlabelling: the label was often the only record the
   item was underway, so say what landed and what remains. Verify removal
   against the authoritative per-issue label read, not a list command that
   may serve a cache still showing a label you just deleted.
6. Release, per whatever release process the project defines.

## Retiring an agent slot

Rare, and usually wrong. An agent between issues costs nothing but a worktree and an
idle window, and the reset above returns it to a clean state more cheaply than
provisioning rebuilds it. Retire a slot when the roster is genuinely oversized for the
box, or when a worktree is damaged past repair.

```sh
tmux send-keys   -t "${session}:${name}" '/exit' Enter
tmux kill-window -t "${session}:${name}"
git worktree remove .claude/worktrees/"$name"
git push origin --delete "$name/<issue>-<slug>"   # merged feature branches only
```

**Do not delete the parking branch.** It holds nothing but a pointer at some past
main, and keeping it is what lets the slot be woken later with a plain
`git worktree add .claude/worktrees/"$name" park/"$name"`: no `-b`, no history to
reconstruct. Deleting it saves nothing and costs the next round a decision about
whether this name is safe to reuse.
