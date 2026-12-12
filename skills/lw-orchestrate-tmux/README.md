# orchestrate-tmux

## What this is

A round is one orchestrator plus a handful of workers, running at the same time on one
repository. Each worker takes a single issue in its own git worktree and its own tmux
window, implements it, verifies it, opens a pull request and stops. The orchestrator
assigns the issues, relays product decisions, merges the PRs and re-verifies on the main
branch after every merge. Workers never merge.

That division is the whole design. Merge order, conflict resolution and post-merge
verification live in one place, so no worker has to reason about what its siblings are
doing, and one session is accountable for the state of the main branch. A worker is a
standing slot with a person's name (Ben, Dana, Nia) and a worktree, a window and a branch
that outlive every issue it takes.

This is not a framework with a literature behind it. It was extracted from the runbook of
a repository that had been running these rounds for months. Every rule in it is an
incident: the project's own details are stripped, the mechanisms and the measurements are
not. Most of them are silent while they happen, which is why they are written down.

Named `agent-swarm` until 0.2.0, when the herdr version arrived and the pair was renamed
after the terminal each one drives.

The model, the roles, the lifecycle and the vocabulary are in
[references/orchestrate-tmux.md](references/orchestrate-tmux.md).

## What it does

The skill turns "you are the orchestrator" into a full round: it scouts the issue tracker
through its API, proposes a slate of two to four issues with disjoint file footprints,
surfaces the product decisions nobody has settled, waits for a go, then wakes one agent per
issue, watches their panes, merges each green PR with a re-verify on the main branch, and
winds the round down.

A good share of it exists to reconstruct facts tmux does not keep. Whether an agent is
working, whether it is waiting on a question, whether a keystroke landed: none of those are
reported, so the skill infers them, and each inference has a failure mode that has actually
fired. The spinner's verb is randomized, so an idle detector matches its glyph and its
timer instead. A long dispatch collapses into a paste chip the trailing Enter does not
submit, so the dispatch is one line pointing at a brief. A window target written
`"$session:eve"` resolves somewhere nobody typed, so every target is braced and the roster
is chosen away from the letters that bite.

Seven reference files carry the rest: the orchestrator's own procedure, the standing brief
a worker reads, session mechanics (provisioning, resets, quotas, panes that lie), the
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

Use [orchestrate-herdr](../orchestrate-herdr/) instead if your agents run in
[herdr](https://herdr.dev), which reports whether an agent is working, ready or blocked and
turns most of the inference above into a field. The role split, the escalation contract,
the provenance discipline and the merge gate are identical in both. Requirements here are
tmux, git worktrees, and either the GitHub or the GitLab CLI, with the orchestrator itself
running inside the tmux session the maintainer is attached to.

## How to get started

Say "you are the orchestrator" in a repository whose tracker has issues ready. You provide
the tmux session name (read off the box rather than a document, since it drifts), the
launcher command, the agent roster, the port pair each agent runs its end-to-end suite on,
and the four commands that make up your local gate. Everything else the skill asks for as
it goes.

[references/example.md](references/example.md) shows one invocation and links a full worked
round. [SKILL.md](SKILL.md) is the skill itself.
