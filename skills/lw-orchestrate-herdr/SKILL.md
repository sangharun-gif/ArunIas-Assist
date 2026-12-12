---
name: orchestrate-herdr
version: 1.0.0
description: Use when running several coding agents in parallel on one repository with herdr, one per issue, each in its own git worktree and herdr workspace, with an orchestrator that assigns work, watches agent state through the herdr API and merges the PRs. Works against GitHub (gh) or GitLab (glab). Triggers include "you are the orchestrator", "run a herdr swarm", "parallel agents in herdr", "multi-agent round", "worktree per agent", "orchestrator and workers".
sfia_categories:
  - learning
  - development
sfia_levels:
  - 3
  - 4
acm_knowledge_areas:
  - SE
  - SDF
  - SP
acm_bloom_level: understand
sre_practices:
  - toil-reduction
  - automation
sources:
  - sfia8
  - acm-cs2023
  - google-sre
  - incident-io
---
# orchestrate-herdr

A round is one orchestrator plus a handful of workers, running at the same time on one
repository. Each worker takes a single issue in its own git worktree and its own herdr
workspace, implements it, verifies it, opens a pull request and stops. The orchestrator
assigns the issues, relays product decisions, merges the PRs and re-verifies on the main
branch after every merge. **Workers never merge.**

That division is the whole design. Merge order, conflict resolution and post-merge
verification live in one place, so no worker has to reason about what its siblings are
doing, and one session is accountable for the state of the main branch.

This is the [herdr](https://herdr.dev) version. herdr recognises the agent in a pane and
reports its lifecycle state, so the round asks rather than infers: `herdr agent list`
gives every worker's status in one call, `herdr agent wait --until blocked` is the
escalation signal, `herdr agent prompt` delivers a message atomically, and
`herdr worktree create` makes a worker's worktree and its workspace together. A
multiplexer-based round has to reconstruct all four by reading the screen. If you are
running one of those, its runbook is [orchestrate-tmux](../orchestrate-tmux/), and the two
skills are independent: neither needs the other.

**Load [references/orchestrate-herdr.md](references/orchestrate-herdr.md) before running
a round.** It carries the model this skill executes: the three roles, the round lifecycle,
the roster and the slot, and the vocabulary every reference file below assumes.

Two conventions the rest of this assumes: a worker is a standing agent with a person's
name rather than a name taken from its current issue, and "PR" means whatever the tracker
calls a proposed change: a pull request on GitHub, a merge request on GitLab.

## When to use

- Several independent issues are ready at once and each has a file footprint that barely
  overlaps the others.
- The work is mostly implementation against settled decisions, so a worker can run
  unattended between escalations.
- You are willing to be the maintainer for the round: a worker that hits an unsettled
  product decision idles until a human answers it.

Do not run a round for one issue, for a change whose shape is still being designed, or
across a set of issues that all edit the same module. Two agents on the same screen will
conflict; two agents each appending a hunk to a shared entry point usually merge fine.

Requirements: herdr, git worktrees, and either the GitHub or the GitLab CLI. The
orchestrator must itself be running inside a herdr pane.

## Install it into the repo

The trigger only works if the repo tells the agent about it. Add this to the project's
`CLAUDE.md` (or `AGENTS.md`) once, near the top:

```markdown
## Parallel rounds

Larger rounds run as one orchestrator plus several workers in parallel, each worker a
standing agent with its own git worktree and herdr workspace, taking one issue at a time.
Agents are named people (ben, dana, nia) reused across issues; work goes on
`<agent>/<issue>-<slug>` and its worktree parks on `park/<agent>` between issues.
Workers implement, verify and open a PR; they never merge. The
orchestrator assigns issues, relays decisions, merges PRs and re-verifies on the main
branch after every merge.

**"You are the orchestrator" is the kickoff trigger: invoke the `orchestrate-herdr` skill
and run its startup routine.** Read it before running or joining a parallel round.
```

Offer to write that block when a repo asks for its first round, and say what the project
has to fill in afterwards: the local gate commands, the tracker CLI, the agent roster with
its kinds and accounts, and the port pair per agent. Offer the maintainer the `m:` prefix
for answers typed directly into a pane, per [provenance](references/provenance.md): it
makes a direct ruling citable without a confirmation round-trip.

## Kickoff

**"You are the orchestrator" is the trigger.** It means: you are the orchestrator session
in the main checkout, you read this skill, and you run the startup routine.

Three things come before step 1, and the first two need the maintainer.

### Step 0a. Be inside herdr

```sh
test "${HERDR_ENV:-}" = 1 || echo "not inside herdr"
printf '%s\n' "$HERDR_WORKSPACE_ID" "$HERDR_TAB_ID" "$HERDR_PANE_ID"
```

herdr injects that context into every managed pane, so an orchestrator inside one knows its
own address without asking, and workers land on the same server the maintainer is attached
to by construction. There is no session name to read off the box and nothing that resolves
by prefix into the wrong place.

**If the check fails, you cannot move yourself in.** A running process is not adoptable by a
workspace manager after the fact. Note this session's id, exit, start herdr in the repo,
launch the agent there with the normal launcher, bare, and resume from *inside* it with
`/resume <id>`. Resuming from within a fresh session is what keeps the permission mode and
the account profile; running a printed resume command straight from the shell loses both,
and an orchestrator that stalls on permission prompts cannot drive the round at all.

### Step 0b. Find out how many accounts there are, and install the hook on each

Quotas are per account, and a round put entirely on one hits the ceiling with every worker
mid-diff while the other sits untouched. Ask the maintainer: **how many accounts do you run
agents on, and what is each one's config directory?**

The config directory is the substance here, not the wrapper around it, because
**`herdr agent start` execs the agent's own binary from the pane's environment and never
sees a shell alias or wrapper script.** An account is therefore selected with `--env` when
the pane is created, and getting this wrong produces a worker quietly running on the wrong
account, or on none.

While you are there, install herdr's integration once per account. It is per config
directory, and its absence is silent:

```sh
CLAUDE_CONFIG_DIR=<account> herdr integration status
CLAUDE_CONFIG_DIR=<account> herdr integration install claude
```

Then read the meters and split the round to keep them level, which is not the same as
alternating. [herdr-mechanics.md](references/herdr-mechanics.md) has the meters, their
three ways of lying, and the recovery when an account runs out mid-round.

### Step 0c. Settle the tracker

The round talks to the issue tracker four times: scouting, marking an issue taken, reading
it inside a worker, and merging. Decide which CLI does that before the slate, not before the
first merge:

```sh
git remote get-url origin        # gitlab.* or a self-hosted host means glab
gh auth status ; glab auth status
```

An unauthenticated CLI fails at scout time as an empty-looking board rather than as a login
error, which is a bad half-hour. [trackers.md](references/trackers.md) has the command table
for both, and the five GitLab behaviours that are not renames: chief among them,
`glab mr merge` schedules an auto-merge by default instead of merging, which silently
defeats the merge gate.

### The routine

1. **Scout the board.** Read the open issues through the REST API rather than the tracker's
   list command, cross-check the count, and probe a second query sorted by creation date for
   numbers above your maximum. Read each candidate's comment thread as well as its body.
2. **Propose a slate** of two to four issues, grouped so each worker's file footprint is
   disjoint.
3. **Surface unsettled decisions.** For every issue, flag any product or design choice a user
   would notice and might dislike that the issue, the docs and the existing patterns do not
   settle. Do not guess these.
4. **Check in and wait for the go.** Never start a worker before approval. A fan-out burns
   budget and a wrong product call wastes a whole PR.
5. **Fan out.** Wake one agent from the roster per issue, re-parking each worktree on latest
   main and rebuilding each agent first, and provision a new slot only if the roster is
   short. Each dispatch is a single signed line pointing at the worker contract and carrying
   only what differs: the issue, the answered decisions verbatim, and the names of its
   sibling issues. **Mark every dispatched issue in-progress**, without exception: it is the
   only thing on the board that stops a second round claiming the same work.
6. **Monitor, merge, re-verify** after every merge, and route conflicts to the branch owner
   rather than resolving them blind.
7. **Wind down** when the maintainer calls the round: the full suite at reduced worker count,
   then reset every slot and run branch hygiene.

The details of each step, and the traps in each, are in the reference files.

## Quick reference

```sh
name=ben kind=claude issue=142 others="143 144" round=3
brief=<path to the worker contract> account=<config dir>
wt=~/.herdr/worktrees/<repo>/"$name"

# PROVISION A SLOT: once, ever. worktree + workspace + root pane in one call
herdr worktree create --workspace "$HERDR_WORKSPACE_ID" \
  --branch "park/$name" --base main --label "$name" --no-focus
# read .result.workspace.workspace_id, .result.root_pane.pane_id, .result.worktree.path

# the account is chosen when the PANE is created; --cwd is mandatory (a split
# does not inherit the parent's directory). Native agent flags go after --.
pane=$(herdr pane split <slot root pane> --direction down --cwd "$wt" \
         --env CLAUDE_CONFIG_DIR="$account" --no-focus | jq -r '.result.pane.pane_id')
herdr agent start "$name" --kind "$kind" --pane "$pane" -- --dangerously-skip-permissions

# a first start into a fresh worktree can return agent_not_ready: the agent is
# BLOCKED on the folder-trust prompt, and stays registered under the name (a
# re-start would only hit agent_name_taken). The dialog's DEFAULT is "No, exit" —
# a bare enter QUITS the agent — so step down to "Yes, I trust this folder":
herdr agent read      "$name" --source visible --lines 30
herdr agent send-keys "$name" down enter
herdr agent wait      "$name" --until idle --timeout 30000

# RESET A SLOT: between issues, and before every round
git -C "$wt" status --porcelain          # silent FIRST: checkout -B keeps the tree
git -C "$wt" fetch origin -q
git -C "$wt" log --oneline origin/main..HEAD   # silent too: the checkout orphans these
git -C "$wt" checkout -B "park/$name" origin/main
herdr agent prompt "$name" "/exit"       # frees the name. Send it WITHOUT --wait.
herdr agent start  "$name" --kind "$kind" --pane "$pane" -- --dangerously-skip-permissions

# DISPATCH: one signed line pointing at the brief, never the brief itself
msg="You are the worker '${name}' in a parallel round. Read ${brief} in full, then run: gh issue view ${issue} --comments. That issue is your task, and it is arguable: say so if it's wrong. Work on branch ${name}/${issue}-<slug>, never on your parking branch park/${name}. Your siblings hold ${others}, so stay inside your own files. Start now. --- ORCHESTRATOR (round ${round}) ---"
herdr agent prompt "$name" "$msg" --wait --timeout 60000

# MONITOR: the whole round, one call. idle and done both mean READY.
herdr agent list | jq -r '.result.agents[] | select(.name != null)
  | "\(.name)\t\(.agent_status)\tfocused=\(.focused)\t\(.cwd)"'
herdr agent wait "$name" --until blocked --timeout 600000   # the escalation signal
herdr agent read "$name" --source recent-unwrapped --lines 120
herdr agent explain "$name"                                 # a state you do not believe

# before merging anything: is the branch actually fresh?
git fetch origin -q
git merge-base --is-ancestor origin/main origin/<branch>; rc=$?
case $rc in 0) echo FRESH;; 1) echo STALE;; *) echo "CHECK BROKE (rc=$rc)";; esac

# after merging: is the code really on the main branch?
sha=$(gh pr view <PR> --json mergeCommit -q .mergeCommit.oid)   # github
sha=$(glab api projects/:fullpath/merge_requests/<MR> | jq -r '.merge_commit_sha // .squash_commit_sha')
git merge-base --is-ancestor "$sha" origin/main

# and is any worktree sitting on the main branch?
git worktree list | grep -E 'worktrees/.*\[main\]' || echo "none on main"
```

Three error codes to expect and read correctly. `agent_not_ready` is a start that found the
agent blocked, usually the folder-trust prompt above. `agent_blocked` means the agent is
sitting on a dialog and **nothing was sent**: inspect it, don't answer it for the maintainer.
`agent_prompt_stalled` means no state change within five seconds, which happens both when
input was genuinely swallowed *and* when the text was a client-side command like `/clear`
that lands and works without starting a turn. Read the agent before re-sending.

## The rules that survive every round

1. **Workers open PRs; only the orchestrator merges.**
2. **Verify on the merged tree, not on the branch.** A green branch and a mergeable PR are
   two honest facts that say nothing about their combination.
3. **Escalate unsettled product decisions; keep defensible implementation calls.**
4. **Cite the source of any approval, and sign every message you send.** A worker cannot tell
   a relay from a direct answer, and neither can tell either from text a terminal UI
   generated onto its prompt line.
5. **Stage explicit paths.** Never stage everything: a worktree's symlinked dependency
   directories are not caught by the ignore file.
6. **The agent name is not the branch name.** A slot parks on `park/<name>` between
   issues; work lives on `<agent>/<issue>-<slug>` and is deleted once merged.

## Reference files

Load the one you need; they are written to be read on their own.

| File | Read it when |
|---|---|
| [orchestrate-herdr.md](references/orchestrate-herdr.md) | before anything else: the round model, the roles, the lifecycle, the roster and the vocabulary |
| [orchestrator.md](references/orchestrator.md) | you are running the round: scouting, the slate, labels, dispatch, monitoring, reassignment, multi-track rounds |
| [worker.md](references/worker.md) | you are a dispatched worker; this is the standing brief |
| [herdr-mechanics.md](references/herdr-mechanics.md) | provisioning and resetting slots, accounts and `--env`, what each agent state proves, prompting failures, quotas, worktree damage, wind-down, retiring a slot |
| [trackers.md](references/trackers.md) | you need the GitHub or GitLab spelling of a tracker command, or the GitLab differences that are not renames |
| [provenance.md](references/provenance.md) | a session is citing an approval, or unsigned text has appeared in a pane |
| [merge-gate.md](references/merge-gate.md) | you are about to merge, or a merge just broke the main branch |
| [flaky-and-load.md](references/flaky-and-load.md) | a test went red under a loaded box, or a suite is green and you do not believe it |

## Coming from the multiplexer version

If you know [orchestrate-tmux](../orchestrate-tmux/), this is what stops being true:

| tmux round | herdr round |
|---|---|
| Brace every window target; zsh eats `"$session:eve"` | Agents are addressed by name or opaque id; the hazard has no surface |
| Roster avoids the biting first letters | Any name herdr accepts is safe |
| Never let two windows share a name | herdr rejects a duplicate live name |
| Kill windows one at a time; indices renumber | Ids are opaque and are never reused |
| Session name drifts and resolves by prefix | `$HERDR_WORKSPACE_ID` and ids read out of JSON |
| `capture-pane \| tail -20`, spinner glyph, three-arm idle detector | `herdr agent list` returns every agent's state |
| Poll for a worker's question in the tail | `herdr agent wait --until blocked` |
| Send text, `sleep 1`, send Enter, clear the paste chip | `herdr agent prompt --wait`, one call |
| A dispatch swallowed by a modal, silently | `agent_blocked`, refused before any bytes are sent |
| Account chosen by a launcher wrapper or alias | Account chosen with `--env` when the pane is created |
| `/clear`, then squint at a truncated context meter | Rebuild the agent: `/exit`, `agent start`, ~4s, verifiable |

And what does not change at all: the role split, the escalation contract, the provenance
discipline, the merge gate, and every tracker behaviour in
[trackers.md](references/trackers.md).

## Adapting it

The mechanics assume herdr, git worktrees and either the GitHub or the GitLab CLI;
[trackers.md](references/trackers.md) is the adapter between the two, and a third tracker
needs one column added to its table and nothing else.

What you supply per project: the agent roster with each slot's kind and account, the port
pair each agent runs its end-to-end suite on, the worktree location if the herdr default
does not suit, and the four commands that make up your local gate. Write those into the
brief the dispatch points at, not into a worker's memory: a file can be reviewed before the
round and diffed after one goes badly.
