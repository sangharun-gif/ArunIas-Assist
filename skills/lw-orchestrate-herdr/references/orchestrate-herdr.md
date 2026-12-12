# The round model

The framework the skill runs on: what a round is, who does what, the vocabulary the other
reference files assume, and the rules that hold whatever the work turns out to be. Load
this before starting a round. The operational detail lives in
[SKILL.md](../SKILL.md) and the reference files it lists.

## A round

One orchestrator plus a handful of workers, running at the same time on one repository.
Each worker takes a single issue in its own git worktree and its own herdr workspace,
implements it, verifies it, opens a pull request and stops. The orchestrator assigns the
issues, relays product decisions, merges the PRs and re-verifies on the main branch after
every merge.

**Workers never merge.** That division is the whole design. Merge order, conflict
resolution and post-merge verification live in one place, so no worker has to reason about
what its siblings are doing, and one session is accountable for the state of the main
branch.

The failure it exists to prevent is not a bad diff. It is four honestly-green branches that
break each other on contact, with nobody positioned to see it, and no single session that
can be asked what state the main branch is in.

## The three roles

| Role | Where it runs | Owns |
|---|---|---|
| Orchestrator | the main checkout, in a herdr pane | the slate, dispatch, the merge gate, the main branch, wind-down |
| Worker | its own herdr workspace on `~/.herdr/worktrees/<repo>/<agent>`, name persists across rounds | one issue, to a PR, and nothing else |
| Maintainer | wherever they are | product and design decisions, and the go signal |

The maintainer is a role, not a spectator. A worker that reaches an unsettled product
decision idles until a human answers it, which is cheap, and guesses only when nobody has
made that possible, which is not.

## The lifecycle

1. **Scout** the issue tracker through its API rather than its list command.
2. **Propose a slate** of two to four issues whose file footprints barely overlap.
3. **Surface unsettled decisions** on each candidate, and do not guess them.
4. **Checkpoint.** Wait for the maintainer's go before starting anything.
5. **Fan out.** Reset each slot, dispatch one signed line per worker, mark every dispatched
   issue in progress.
6. **Monitor, merge, re-verify** on the main branch after every merge, routing conflicts to
   the branch owner.
7. **Wind down.** Full suite at reduced worker count, reset every slot, branch hygiene,
   reap stale labels.

## The roster and the slot

**Agents are named people, not the work they happen to hold.** Ben, Dana, Nia. The name,
the worktree, the herdr workspace and the parking branch `park/ben` are one permanent
slot, provisioned once and reused for every issue that slot ever takes. Between issues the
agent is rebuilt and its worktree re-parked on `park/ben` at the current tip of main.

Three things fall out of that, and the third is the one that gets skipped:

1. **The expensive part is done once.** A slot costs a worktree, a workspace, a symlink per
   dependency tree and a launched agent. Naming slots after issues throws all of it away at
   the end of every issue and rebuilds it at the start of the next.
2. **The parking branch lives under `park/`, never on the bare name.** Git stores refs as
   files, so `refs/heads/ben` and `refs/heads/ben/142-stale-labels` cannot coexist: a
   bare-name parking branch blocks re-parking, blocks deleting the merged work branch,
   and turns the slot's own naming convention against it. `park/ben` collides with
   nothing, and branch hygiene keeps a rule instead of a list: wind-down deletes merged
   branches with a slash outside `park/` and can never touch a parking branch, with
   nothing to derive and nothing to keep up to date.
3. **The agent name is not the branch name.** Work goes on `<agent>/<issue>-<slug>`:
   `ben/142-stale-labels`. Committing on the parking branch instead leaves work where the
   next reset's `checkout -B` would silently orphan it, which is why the reset checks for
   unmerged commits before moving anything.

Pick names herdr accepts: `[a-z][a-z0-9_-]{0,31}`, unique among live agents. Beyond that
the choice is free (**ben, dana, finn, gus, iris, jo, kit, mo, nia, otis, vera, zoe**), and
there is no quoting hazard to design around, because nothing addresses an agent by
concatenating a session name with a colon. Size the roster to the box, not to the backlog:
four agents is a large round.

**Write the roster down.** A herdr agent name belongs to a live process: it is released
when the agent exits and re-attached at the next `agent start`. The durable slot is the
workspace, the worktree and the parking branch, so the round needs a file mapping
`name → kind → workspace → worktree → parking branch → account → ports`. Re-derive
workspace ids from `herdr workspace list` at the start of every round; ids are opaque and
are not reused after a close.

`kind` is in that table because herdr starts any agent it recognises. A round can mix
claude and codex workers, and the row is where the choice lives rather than in somebody's
memory.

## Vocabulary

| Term | Means |
|---|---|
| Round | One orchestrator and its workers, from the go signal to wind-down |
| Slot | A standing agent: name, workspace, worktree, parking branch, account, ports |
| Parking branch | `park/<name>`, where a slot's worktree sits between issues |
| Dispatch | The single signed line that hands a worker its issue |
| Escalation | A worker idling on a question only the maintainer can answer |
| The gate | The commands that must pass before something is called done |
| Merge gate | The orchestrator's own gate, run on the merged tree rather than the branch |
| Slate | The two to four issues a round takes, chosen for disjoint file footprints |

## The rules that survive every round

Six, and they are in [SKILL.md](../SKILL.md#the-rules-that-survive-every-round) rather
than here, because they are what the orchestrator acts on rather than what it reasons
about. Read them there before the first dispatch.

## When the model does not apply

Do not run a round for one issue, for a change whose shape is still being designed, or
across a set of issues that all edit the same module. Two agents on the same screen will
conflict; two agents each appending a hunk to a shared entry point usually merge fine. The
round is for implementation against settled decisions, which is why step 3 of the lifecycle
exists and why skipping it costs a whole PR rather than a message.
