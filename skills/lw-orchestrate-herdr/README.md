# orchestrate-herdr

## What this is

A round is one orchestrator plus a handful of workers, running at the same time on one
repository. Each worker takes a single issue in its own git worktree and its own
[herdr](https://herdr.dev) workspace, implements it, verifies it, opens a pull request and
stops. The orchestrator assigns the issues, relays product decisions, merges the PRs and
re-verifies on the main branch after every merge. Workers never merge.

That division is the whole design. Merge order, conflict resolution and post-merge
verification live in one place, so no worker has to reason about what its siblings are
doing, and one session is accountable for the state of the main branch. A worker is a
standing slot with a person's name (ben, dana, nia) and a worktree, a workspace and a
branch that outlive every issue it takes.

This is not a framework with a literature behind it. It is a runbook extracted from a
repository that ran these rounds for months, where every rule is an incident and most of
them were silent while they happened.

The model, the roles, the lifecycle and the vocabulary are in
[references/orchestrate-herdr.md](references/orchestrate-herdr.md).

## What it does

The skill turns "you are the orchestrator" into a full round: it scouts the issue tracker
through its API, proposes a slate of two to four issues with disjoint file footprints,
surfaces the product decisions nobody has settled, waits for a go, then wakes one agent per
issue, watches their states, merges each green PR with a re-verify on the main branch, and
winds the round down.

herdr is what makes the watching cheap. It recognises the agent in a pane and reports
whether it is working, ready or blocked, so the round asks where a multiplexer-based round
has to infer:

| tmux round | herdr round |
|---|---|
| `capture-pane` piped to `tail -20` plus a three-arm idle detector | `herdr agent list` returns every agent's state |
| Poll for a worker's question in the tail | `herdr agent wait --until blocked` |
| Send text, sleep, send Enter, clear the paste chip | `herdr agent prompt --wait`, one call |
| A dispatch swallowed by a modal, silently | `agent_blocked`, refused before any bytes are sent |
| `git worktree add` plus a window plus a launcher send | `herdr worktree create`, then `herdr agent start` |
| `/clear`, then squint at a truncated context meter | Rebuild the agent: `/exit`, `agent start`, about four seconds |

Six reference files carry the rest: the orchestrator's own procedure, the standing brief a
worker reads, the herdr mechanics (slots, accounts, what each agent state proves), the
GitHub and GitLab command tables, the provenance rules for approvals, the merge gate, and
load as a failure mode.

The guardrails that matter: verification runs on the merged tree rather than the branch,
because a green branch and a mergeable PR say nothing about their combination; every
message the orchestrator sends is signed, because a worker cannot otherwise tell a relay
from a direct answer; and unsettled product decisions are escalated rather than guessed.

## When to use it

Reach for it when several independent issues are ready at once, each with a file footprint
that barely overlaps the others, the work is mostly implementation against settled
decisions, and you are willing to answer questions for the length of the round.

Do not run a round for one issue, for a change whose shape is still being designed, or
across issues that all edit the same module.

Use [orchestrate-tmux](../orchestrate-tmux/) instead when your agents run in tmux. It is
the same round with the same contracts, spending its length on the parts herdr reports for
free. Requirements here are herdr, git worktrees, and either the GitHub or the GitLab CLI,
with the orchestrator itself running inside a herdr pane.

## How to get started

Say "you are the orchestrator" in a repository whose tracker has issues ready. You provide
the repository, the tracker CLI, the agent roster with each slot's kind and account, the
port pair each agent runs its end-to-end suite on, and the four commands that make up your
local gate. Everything else the skill asks for as it goes.

[references/example.md](references/example.md) shows one invocation and links a full worked
round. [SKILL.md](SKILL.md) is the skill itself.
