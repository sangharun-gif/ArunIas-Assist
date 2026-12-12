# Round log: ledgerloop, 2026-08-23

> Illustrative, not captured. The commands are the ones this skill actually runs, and every
> failure in it is one the reference files document. The repository, the issues and the
> people are invented, so the round reads end to end without exposing anyone's board.

Three slots, three issues, one escalation, one pane that lied, one stale branch.

## Setup

```sh
tmux list-sessions -F '#{session_name}'                    # ledgerloop
tmux list-clients  -F '#{client_tty} #{client_session}'    # the maintainer is on it
tmux display-message -p '#{session_name}'                  # so is this session
git remote get-url origin                                  # git@github.com:acme/ledgerloop.git
gh auth status                                             # authenticated as the work account
```

The session name came off the box rather than out of a note. A stale name shorter than the
live one resolves by prefix and works silently until the day it does not.

| name | window | worktree | account | web | api |
|---|---|---|---|---|---|
| ben | ledgerloop:ben | .claude/worktrees/ben | work | 5201 | 8801 |
| dana | ledgerloop:dana | .claude/worktrees/dana | work | 5202 | 8802 |
| nia | ledgerloop:nia | .claude/worktrees/nia | personal | 5203 | 8803 |

Accounts read off the processes, not off the meters. Two windows disagreeing about a
percentage is normally proof they are on different accounts, which is exactly the reading
that a stale parked pane fakes.

## Scouting

```sh
gh api --paginate 'repos/:owner/:repo/issues?state=open&per_page=100' \
  --jq '.[] | select(.pull_request == null) | "\(.number)\t[\([.labels[].name]|join(","))]\t\(.title)"'
gh api 'repos/:owner/:repo/issues?state=all&sort=created&direction=desc&per_page=10' \
  --jq '.[] | select(.pull_request == null) | "\(.number)\t\(.created_at)\t\(.state)"'
```

Nineteen open issues, and the recency probe returned a twentieth filed forty minutes
earlier that the paginated list had missed. The count agreed with the list, which proves
only that both read the same index.

## The slate

| Issue | Title | Footprint | Label |
|---|---|---|---|
| 218 | Retry webhook deliveries with backoff | `src/webhooks/*` | afk |
| 224 | Show invoice totals in the customer's currency | `src/invoices/*`, `src/i18n/*` | hitl |
| 231 | Drop the deprecated `legacy_id` field from the wire type | `src/wire/*`, fixtures | afk |

**Unsettled, surfaced before anything started:**

> 224 does not say whether the converted total replaces the original or sits beside it.
> Both are defensible and a user would notice. The issue thread has no answer.

The maintainer answered: show both, original first. Quoted verbatim into the dispatch.

## Fan-out

Reset first, and the status check goes before the checkout, because `checkout -B` keeps the
working tree and would carry an unfinished hunk into the next issue:

```sh
for name in ben dana nia; do
  tmux send-keys -t "${session}:${name}" '/clear'; sleep 1
  tmux send-keys -t "${session}:${name}" Enter        # then read the context meter back
  git -C .claude/worktrees/"$name" status --porcelain # all three silent
  git -C .claude/worktrees/"$name" fetch origin -q
  git -C .claude/worktrees/"$name" log --oneline origin/main..HEAD  # also silent
  git -C .claude/worktrees/"$name" checkout -B park/"$name" origin/main
done
```

`dana`'s clear did not take. The context meter was truncated off a narrow status line, so
there was nothing to verify against and no point squinting at the transcript: the window
was rebuilt instead, which starts at zero by construction. The worktree and the parking
branch survived it untouched, which is the whole reason they are kept separate from the
session.

Dispatch, one signed line each, Enter as its own keypress:

```sh
msg="You are the worker 'ben' in a parallel round. Read references/worker.md in full, then run: gh issue view 218 --comments. That issue is your task, and it is arguable: say so if it's wrong. Work on branch ben/218-webhook-backoff, never on your parking branch park/ben. Settled decisions: none. Your siblings hold 224 and 231, so stay inside your own files. Start now. --- ORCHESTRATOR (round 12) ---"
tmux send-keys -t "${session}:ben" "$msg"; sleep 1; tmux send-keys -t "${session}:ben" Enter
```

`dana`'s line carried the answered decision verbatim: *"Settled decisions: show both
totals, original first (maintainer, in this round's kickoff)."*

All three issues labelled in progress before the first worker branched. The label reserves
the issue; it does not prove pickup, which is why each worker reads it back and adds it if
missing as its second act.

## Monitoring, and the pane that lied

```sh
tmux capture-pane -pt "${session}:nia" | tail -20
```

`nia` looked busy for eleven minutes: text on screen, no prompt. It was dead. The session
had exhausted its retries on a transient server error and left the error frozen in the
pane, which is exactly what an activity watcher reads as ongoing work. A pane is up, down,
or waiting on a modal, and a fourth state besides: idle while showing an error is dead.
Rebuilt and re-dispatched, eleven minutes lost rather than the rest of the round.

`ben` and `dana` were genuinely working: the spinner's glyph and its live timer, not the
trailing ellipsis, which every truncated line in a narrow pane has.

## The escalation

`nia` found that `legacy_id` was still emitted by one internal consumer and asked whether
to drop it anyway or open a follow-up. A product call, so the orchestrator surfaced where
the answer was needed rather than restating the question, and the maintainer answered in
`nia`'s own pane. `nia` quoted the ruling in its PR body, naming the channel as a direct
answer rather than a relay.

Worth recording because it nearly went the other way: while `nia` idled, a line appeared on
its prompt naming one of its own two options, unsigned. Before anything was pasted over it:

```sh
tmux display-message -p -t "$session" '#{session_name} active=#{window_index}:#{window_name}'
```

The maintainer's client was sitting on that window. It was them typing, mid-sentence.
Pasting over it would have destroyed a real ruling with nobody in a position to notice.

## Merging

`ben` first, PR #244.

```sh
git fetch origin -q
git merge-base --is-ancestor origin/main origin/ben/218-webhook-backoff; rc=$?
case $rc in 0) echo FRESH;; 1) echo STALE;; *) echo "CHECK BROKE (rc=$rc)";; esac   # FRESH
gh pr merge 244 --squash
sha=$(gh pr view 244 --json mergeCommit -q .mergeCommit.oid)
git merge-base --is-ancestor "$sha" origin/main                                     # on main
pnpm build && pnpm typecheck                                                        # green
git worktree list | grep -E 'worktrees/.*\[main\]' || echo "none on main"
```

`dana` second, PR #246, and the freshness check said STALE: it had branched before #244
landed. The tracker still called it mergeable, because mergeable is textual. Bounced once
to `dana` with what had landed, re-synced, re-verified in its own worktree, merged.

`nia` third, PR #247. Build passed, one fixture failed: an untyped object literal used as
both input and expected output, disagreeing with itself by exactly the removed field.
Nothing imported it, so nothing had flagged it. Fixed forward on main and pushed
immediately, because the next merge would otherwise land on the pre-fix remote.

## Wind-down

```sh
pnpm test                                    # full unit suite, once, on the merged tree
pnpm test:e2e --workers=2                    # reduced worker count
```

One e2e spec red at full workers, green alone and green at two. Filed as a hardening
follow-up with both measurements rather than treated as a release blocker.

Then every slot cleared and re-parked, and the merged feature branches deleted by the
filter that cannot touch a parking branch:

```sh
git branch --merged main | grep '/' | grep -v 'park/' | xargs -r git branch -d
git push origin --delete ben/218-webhook-backoff dana/224-currency-totals nia/231-drop-legacy-id
```

Two open issues still wore the in-progress label, both parents of slices that had merged.
Cleared with a comment saying what landed and what remains, because the label was the only
record the work was underway.

## What the round cost

Three PRs, one escalation, one rebuilt window, one bounce, one fix-forward, one flaky spec
filed. The three things that would have cost more than a message each: the unsettled
currency decision, answered before `dana` wrote a line; the stale branch, which the tracker
called mergeable and the ancestry check called stale; and the dead pane, which looked
exactly like a worker hard at work.
