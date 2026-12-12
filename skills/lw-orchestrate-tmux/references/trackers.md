# Trackers

The round talks to an issue tracker four times: scouting the board, marking an issue
taken, reading it inside a worker, and merging the change the worker opened. Everything
else in this skill is git and a multiplexer.

This file is the adapter. Pick the tracker once, at kickoff, bind a handful of shell
variables, and every other reference file's commands follow from them.

**What is load-bearing here and what is not.** The `gh` column is incident-derived like
the rest of the skill: each line is there because a round paid for it. The `glab` column
is derived from `glab` 1.114's own documented behaviour, checked against the CLI, and
**has not yet been paid for in a real round.** Treat its traps as predictions. If one of
them bites, it graduates: rewrite the entry as what happened.

## Pick the tracker once

```sh
git remote get-url origin        # gitlab.* or a self-hosted host means glab
gh auth status                   # authenticated, and against which host
glab auth status
```

The remote host decides it; the auth check decides whether the round can start at all.
A self-hosted GitLab is still `glab`, against its own hostname. Do this before the
slate, not before the first merge: an unauthenticated CLI fails at scout time as a
confusing empty board rather than as a login error.

Bind the four commands the other files reference, then use the variables:

```sh
# GitHub
tracker=gh   proposal=PR
issue_view() { gh issue view "$1" --comments; }
list_open()  { gh pr list --state open; }

# GitLab
tracker=glab proposal=MR
issue_view() { glab issue view "$1" --comments; }
list_open()  { glab mr list; }
```

`proposal` is worth binding because it appears in prose the worker writes: a **pull
request** on GitHub is a **merge request** on GitLab, and the two CLIs disagree about
the noun in every command name. This skill says "PR" throughout for readability; read
it as "whatever your tracker calls a change proposal."

## The operations

| Operation | `gh` | `glab` |
|---|---|---|
| Scout, paginated | `gh api --paginate 'repos/:owner/:repo/issues?state=open&per_page=100' --jq '…'` | `glab api --paginate 'projects/:fullpath/issues?state=opened&per_page=100' \| jq -r '…'` |
| Recency probe | `gh api 'repos/:owner/:repo/issues?state=all&sort=created&direction=desc&per_page=10' --jq '…'` | `glab api 'projects/:fullpath/issues?order_by=created_at&sort=desc&per_page=10' \| jq -r '…'` |
| Read an issue and its thread | `gh issue view <N> --comments` | `glab issue view <N> --comments` |
| Add a label | `gh issue edit <N> --add-label in-progress` | `glab issue update <N> --label in-progress` |
| Remove a label | `gh issue edit <N> --remove-label in-progress` | `glab issue update <N> --unlabel in-progress` |
| Comment | `gh issue comment <N> --body "…"` | `glab issue note <N> -m "…"` |
| Label API fallback | `gh api -X POST repos/:owner/:repo/issues/<N>/labels -f 'labels[]=<label>'` | `glab api -X PUT projects/:fullpath/issues/<N> -f add_labels=<label>` |
| Verify labels authoritatively | `gh api repos/:owner/:repo/issues/<N>/labels` | `glab api projects/:fullpath/issues/<N> \| jq -r '.labels[]'` |
| List open proposals | `gh pr list --state open` | `glab mr list` |
| Merge one | `gh pr merge <N> --squash` | `glab mr merge <N> -y --auto-merge=false` |
| Its merge commit | `gh pr view <N> --json mergeCommit -q .mergeCommit.oid` | `glab api projects/:fullpath/merge_requests/<N> \| jq -r '.merge_commit_sha // .squash_commit_sha'` |
| Its head branch | `gh pr view <N> --json headRefName -q .headRefName` | `glab api projects/:fullpath/merge_requests/<N> \| jq -r .source_branch` |
| Edit a body, from a file | `gh api -X PATCH repos/:owner/:repo/pulls/<N> -F body=@<file>` | `glab api -X PUT projects/:fullpath/merge_requests/<N> -F description=@<file>` |

Both CLIs expand placeholders from the checkout: `:owner`/`:repo` for `gh`,
`:fullpath` (also `:namespace`, `:repo`, `:group`, `:branch`) for `glab`. Neither needs
the project spelled out, and spelling it out is how a command ends up pointed at last
round's repository.

Editing a body **from a file** in both columns is not decoration: inline markdown loses
quotes and backticks to the shell, and the damage is invisible until someone reads the
rendered body.

## GitLab: the parts that are not a rename

Five differences change what a command *does*, not just how it is spelled.

**`glab mr merge` sets auto-merge by default.** From its own help: *"When a pipeline is
running, auto-merge is enabled by default. Pass `--auto-merge=false` to merge
immediately."* So on any project with CI, the bare command returns success, prints
something reassuring, and **has not merged anything**. The merge fires later, if the
pipeline goes green, with nobody watching.

This defeats the merge gate at its foundation. [The gate](merge-gate.md) is built on
one sequence: merge, pull, re-verify on the merged tree. With auto-merge on, the
re-verify runs against a main branch that has not received the change, reports green
for the code that was already there, and the orchestrator moves to the next PR believing
a merge landed and was checked. Neither half is true. Worse, the ancestry check that
exists to catch exactly this (`git merge-base --is-ancestor <sha> origin/main`) has no
sha to check yet, so the safety net reads as a tooling error rather than a caught bug.

Always `--auto-merge=false`, and keep the ancestry check afterwards: it is the only
thing that distinguishes "merged" from "scheduled."

**`glab api` has no `--jq`.** `gh api --jq '…'` filters in-process; the `glab` equivalent
does not exist, and a command that carries `--jq` fails outright rather than ignoring
it. Pipe to `jq` instead. `--paginate` emits one JSON array across all pages by default,
so an ordinary `jq -r '.[] | …'` works; `--output ndjson` gives one object per line when
the result set is large enough that holding it whole is a problem.

**Use `.iid`, never `.id`.** GitLab issues and merge requests carry two numbers: `.iid`
is the per-project one everybody says out loud and types into a URL, and `.id` is
globally unique across the instance. They are both integers, both present in the same
payload, and `.id` is the first one an eye lands on. A scout that reports `.id` hands
the round a slate of numbers that address other projects' issues, and every command
built on them either fails with a 404 or, on a large instance, quietly operates on
somebody else's board. Nothing about the output looks wrong.

**`state=opened`, and `glab mr list` has no `--state`.** The REST parameter is `opened`,
not `open`. An unrecognised value is not an error, it is ignored, so `state=open`
returns closed issues alongside open ones and the slate silently includes finished work.
On the CLI side, `glab mr list` shows open merge requests by default and takes
`--merged`, `--closed` or `--all` instead of a state flag.

**The `pull_request` filter is GitHub-only.** GitHub's issues endpoint returns pull
requests mixed in with issues, which is why the scout command filters
`select(.pull_request == null)` and why the open-issue count is an upper bound rather
than an equality. GitLab keeps them in separate endpoints: drop the filter, and the
count cross-check becomes exact.

One more, aimed at the worker rather than the orchestrator: **`glab mr merge` with no
argument merges the merge request for the current branch.** A worker sitting in its own
worktree with its own MR open is one absent-minded keystroke from breaking the rule the
whole round is built on. The `gh` equivalent behaves the same way; it is worth naming
here because `glab mr merge` reads like a listing command until you have run it once.

## What stays true on both

The scout's staleness discipline in [orchestrator.md](orchestrator.md#scout-the-board)
was written against a specific GitHub failure: a cached list index that lags issue
creation by minutes, with the open-issue count deriving from the same cache, so the two
agree while both are wrong. That exact mechanism is a GitHub one, and the GitLab REST
API is not known to share it.

Keep the discipline anyway. The rule it produced does not depend on the mechanism: **a
list that agrees with its own count is not evidence**, because a cross-check against a
second view of the same data proves only that the data is self-consistent. The
creation-sorted probe is the one that reads a different freshness domain, and it costs
one extra call on either tracker.

Closing keywords work the same way on both, and so does the trap: the tracker scans a
proposal's body for a keyword followed by the issue number and acts on the textual
match, with no idea whether a nearby negation reverses the sentence a human reads. The
full rule, including the shapes that have fired accidentally, is in
[worker.md](worker.md#when-green-commit-open-a-pr-and-stop).
