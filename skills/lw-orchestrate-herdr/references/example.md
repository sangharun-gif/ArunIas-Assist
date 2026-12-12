# Example: orchestrate-herdr

**You invoke it with:**
> "You are the orchestrator"

**It needs from you:**
- REPOSITORY (required): the main checkout, open in a herdr pane. "`~/code/ledgerloop`, a
  billing service. Origin is GitHub, `gh` is authenticated."
- ROSTER (required): "Three slots: `ben` and `dana` on the work account, `nia` on the
  personal one. All claude. Ports 5201/8801, 5202/8802, 5203/8803."
- GATE (required): "`pnpm build`, `pnpm typecheck`, `pnpm test <paths>`, `pnpm test:e2e
  --grep <flow>`. Full e2e only at wind-down."
- DECISIONS (optional, and asked for rather than assumed): the answers to whatever the
  slate turns out to leave unsettled. "Show both formats, do not pick between them."

**You get back:** a run of the round rather than a document. The slate and its open
questions come back first and wait for your go. Then one worker per issue, each on
`<agent>/<issue>-<slug>`, each opening a PR; a signed relay whenever you answer a question;
one merge at a time, each followed by a build and typecheck on the merged main branch; and
a wind-down that runs the full suite at reduced worker count, re-parks every slot and
deletes the merged feature branches.

You are asked for exactly two things during it: the go signal on the slate, and an answer
whenever a worker idles on a product decision. The orchestrator points at the worker rather
than restating its question, because an answer typed into the worker's own pane is the one
that reaches the session that needs it.

**See a full worked example:**
[orchestrate-herdr-ledgerloop-2026-08-23.md](orchestrate-herdr-ledgerloop-2026-08-23.md),
one round of three issues, including the escalation and the merge that went stale.
