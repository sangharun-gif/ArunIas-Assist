# Round log: ledgerloop, 2026-08-23

> Illustrative, not captured. The herdr commands and their responses are real command
> shapes, run against a live server while this skill was written. The repository, the
> issues and the people are invented, so the round reads end to end without exposing
> anyone's board.

Three slots, three issues, one escalation, one stale branch, one wind-down.

## Setup

```sh
test "${HERDR_ENV:-}" = 1 && echo inside          # inside
git remote get-url origin                          # git@github.com:acme/ledgerloop.git
gh auth status                                     # authenticated as the work account
```

Roster, re-derived rather than trusted from last round's notes:

```sh
herdr workspace list | jq -r '.result.workspaces[] | .workspace_id+" "+(.label//"-")'
# w4 ledgerloop
# w7 ben
# w8 dana
# w9 nia
```

| name | kind | workspace | worktree | account | web | api |
|---|---|---|---|---|---|---|
| ben | claude | w7 | ~/.herdr/worktrees/ledgerloop/ben | work | 5201 | 8801 |
| dana | claude | w8 | ~/.herdr/worktrees/ledgerloop/dana | work | 5202 | 8802 |
| nia | claude | w9 | ~/.herdr/worktrees/ledgerloop/nia | personal | 5203 | 8803 |

`nia` is on the second account because the work account sat at 71% of its weekly window
and the personal one at 12%. Level, not alternate.

## Scouting

```sh
gh api --paginate 'repos/:owner/:repo/issues?state=open&per_page=100' \
  --jq '.[] | select(.pull_request == null) | "\(.number)\t[\([.labels[].name]|join(","))]\t\(.title)"'
```

Nineteen open issues. The repo's own count agreed, which proves only that the list and the
count read the same index, so the recency probe ran too:

```sh
gh api 'repos/:owner/:repo/issues?state=all&sort=created&direction=desc&per_page=10' \
  --jq '.[] | select(.pull_request == null) | "\(.number)\t\(.created_at)\t\(.state)"'
```

It returned #241, filed forty minutes earlier and missing from the paginated list. Not on
this slate, but on the board now rather than discovered by a worker mentioning it.

## The slate

| Issue | Title | Footprint | Label |
|---|---|---|---|
| 218 | Retry webhook deliveries with backoff | `src/webhooks/*` | afk |
| 224 | Show invoice totals in the customer's currency | `src/invoices/*`, `src/i18n/*` | hitl |
| 231 | Drop the deprecated `legacy_id` field from the wire type | `src/wire/*`, fixtures | afk |

Disjoint enough. 231 touches fixtures that 218 reads but does not write.

**Unsettled, surfaced before anything started:**

> 224 does not say whether the converted total replaces the original or sits beside it.
> Both are defensible and a user would notice. The issue thread has no answer.

The maintainer answered: show both, original first. Quoted verbatim into the dispatch.

## Fan-out

Each slot reset first. The status check goes before the checkout, because `checkout -B`
keeps the working tree and would carry an unfinished hunk into the next issue:

```sh
for name in ben dana nia; do
  wt=~/.herdr/worktrees/ledgerloop/$name
  git -C "$wt" status --porcelain          # all three silent
  git -C "$wt" fetch origin -q
  git -C "$wt" log --oneline origin/main..HEAD   # also silent
  git -C "$wt" checkout -B "park/$name" origin/main
  herdr agent prompt "$name" "/exit"
  herdr agent start "$name" --kind claude --pane "$pane" -- --dangerously-skip-permissions
done
```

`nia`'s pane carries `--env CLAUDE_CONFIG_DIR=~/.claude-personal`, set when the pane was
created. `agent start` runs the binary from the pane's environment and never sees a shell
alias, so an account chosen any other way is an account not chosen.

Dispatch, one signed line each:

```sh
herdr agent prompt ben "You are the worker 'ben' in a parallel round. Read references/worker.md in full, then run: gh issue view 218 --comments. That issue is your task, and it is arguable: say so if it's wrong. Work on branch ben/218-webhook-backoff, never on your parking branch park/ben. Settled decisions: none. Your siblings hold 224 and 231, so stay inside your own files. Start now. --- ORCHESTRATOR (round 12) ---" --wait --timeout 60000
```

`dana`'s line carried the answered decision verbatim: *"Settled decisions: show both
totals, original first (maintainer, in this round's kickoff)."*

`nia`'s first prompt came back `agent_prompt_stalled`. Reading the agent showed the text
sitting unsent on the input line, so: `herdr agent send-keys nia ctrl+u`, prompt again,
delivered. Not a retry on faith; a read, then a retry.

All three issues labelled in progress before the first worker branched.

## Monitoring

One call, every few minutes:

```sh
herdr agent list | jq -r '.result.agents[] | select(.name != null)
  | "\(.name)\t\(.agent_status)\tfocused=\(.focused)\t\(.cwd)"'
# ben     working  focused=false  /home/vo/.herdr/worktrees/ledgerloop/ben
# dana    working  focused=false  /home/vo/.herdr/worktrees/ledgerloop/dana
# nia     done     focused=false  /home/vo/.herdr/worktrees/ledgerloop/nia
```

`done` and `idle` read the same: ready. `nia` was ready twenty minutes in with no PR, which
is either finished setup chatter or a question. It was a question.

## The escalation

`nia` had found that `legacy_id` was still emitted by one internal consumer and asked
whether to drop it anyway or open a follow-up. That is a product call, so:

```sh
herdr notification show "nia is blocked" --body "issue 231: legacy_id still has one consumer" --sound request
```

The maintainer answered in `nia`'s own pane. The orchestrator did not restate the question
and did not answer it: restating loses the agent's framing and splits the answer from the
session that needs it. `nia` quoted the ruling in its PR body, naming the channel as a
direct answer rather than a relay.

Worth recording because it nearly went the other way: while `nia` idled, a line appeared on
its prompt naming one of its own two options, unsigned. `herdr agent list` showed
`focused=true` on `nia`, so nothing was pasted over it. It was the maintainer typing.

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
landed. Bounced once to `dana` with what had landed, re-synced, re-verified in its own
worktree, merged. Build and typecheck again on the merged tree, which is where the
combination of two honestly-green branches is first visible.

`nia` third, PR #247. The build passed and one fixture failed: an untyped object literal
used as both input and expected output, disagreeing with itself by exactly the removed
field. Nothing imported it, so nothing had flagged it. Fixed forward on main and pushed
immediately, because the next merge would otherwise land on the pre-fix remote.

## Wind-down

```sh
pnpm test                                    # full unit suite, once, on the merged tree
pnpm test:e2e --workers=2                    # reduced worker count
```

One e2e spec red at full workers, green alone and green at two. Filed as a hardening
follow-up rather than treated as a release blocker, with the two measurements in the issue.

Then every slot re-parked and rebuilt, merged feature branches deleted by the filter
that cannot touch a parking branch:

```sh
git branch --merged main | grep '/' | grep -v 'park/' | xargs -r git branch -d
git push origin --delete ben/218-webhook-backoff dana/224-currency-totals nia/231-drop-legacy-id
```

Two open issues still wore the in-progress label. Both were parents of slices that had
merged, so the label was cleared with a comment saying what landed and what remains,
because the label was the only record the work was underway.

## What the round cost

Three PRs, one escalation, one bounce, one fix-forward, one flaky spec filed. The two
things that would have cost a PR each, had the model been skipped: the unsettled currency
decision, which was answered before `dana` wrote a line, and the stale branch, which the
tracker called mergeable and the ancestry check called stale.
