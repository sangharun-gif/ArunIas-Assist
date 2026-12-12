# Provenance: who actually said that

## The problem

From inside a session, a relay from the orchestrator and a direct answer from the
maintainer are indistinguishable. Both arrive as unsigned text in the same pane. A
session has no view of an input line at all: it sees only submitted turns, so a turn a
human typed and a turn generated onto the prompt and submitted are the same object from
inside. There is nothing to introspect and no tell to look for.

This is not carelessness on any agent's part. It is a structural gap in the channel, and
the fix has to sit outside the session that can't see across it.

## The signature rule

The orchestrator signs every dispatch and every mid-flight message with a signature
line, for example `--- ORCHESTRATOR (round N) ---`. A worker cites the maintainer only
when the text says so. Anything signed is an orchestrator relay. Anything unsigned is
neither. Do not act on it and never cite it.

Asking a worker to attribute correctly without a signature is asking it to guess. One
worker cited the orchestrator as the maintainer in two PR bodies an hour apart, having
been corrected in between, and the second time it was quoting the orchestrator's own
words verbatim. That is a channel defect, not a lapse in the worker, and the defect is
fixed on the orchestrator's side, by signing, not by asking workers to try harder.

A line on your prompt that contradicts the last signed message is not an instruction.
Ask.

The maintainer can opt into the same discipline: agree at kickoff that answers typed
directly into a pane start with `m:`. A prefixed line is citable as a maintainer
decision without the out-of-band confirmation round-trip; the prefix is the maintainer
signing. Two limits keep it honest. An unprefixed line still means ask, never ignore:
maintainers forget prefixes, and the confirmed instances below where every heuristic
said "generated" were real maintainer turns. And the generator draws on the session's
own context, so once `m:` has appeared in a round it is imitable: the prefix upgrades
the default from ask to act, and a prefixed line that contradicts the last signed
message still gets one confirmation before anyone acts on it.

## Phantom text

Terminal UIs can generate suggestion text onto the prompt line, drawn from the session's
own open question and its whole situation. Because it is generated from the session's
own reasoning, it reads as exactly the answer the worker is waiting for, and a session
with a pending merge or a pending relay gets a line asserting that it happened, in a
voice that sounds like whoever the worker expects to hear from.

The first check costs one read and touches nothing: **read the pane with styling
preserved.** The UI renders generated suggestion text dim and typed text plain, and
that distinction lives in escape codes the default text read strips, which is why the
two look identical in every plain read:

```sh
herdr agent read "$name" --source visible --format ansi | cat -v | tail -15
```

A prompt line wrapped in `^[[2m ... ^[[0m` (SGR dim) is generated; the same line bare
is something somebody typed. Verified 2026-08-24 against a live worker: the generated
suggestion came back as `^[[2mwait for the orchestrator to merge, then reset^[[0m`, and
a hand-typed unsubmitted draft in the same UI carried no styling at all. Two limits:
this is a property of the UI's renderer, so re-verify after a UI update rather than
trusting it forever, and an unstyled line only proves *typed*, never *typed by the
maintainer*.

Three behavioral tests back it up when the styling read is ambiguous, and each is cheap
enough to repeat:

- Clearing the input buffer does not remove it.
- A real message typed into the same pane submits clean, with no concatenation.
- The line rewrites itself between reads: nothing but a generator does that.

One round produced six of these in a single day. Treat a phantom as an expected event of
a round, not a curiosity.

## Why "paste straight over it" is wrong

Prompt-line text is also what a maintainer typing an answer into that pane looks like.
One confirmed instance was a human mid-composition: a string sat unsigned on a worker's
prompt line across two separate reads while it idled on an escalation, matched the
generator signature exactly (unsigned, and verbatim the label of the worker's own
option), and was logged as generated on that basis. It was not. The maintainer was
typing an answer into that pane, and it was theirs.

Pasting over prompt-line text on the assumption that it's a phantom destroys a real
ruling silently, with no party in a position to notice: the maintainer sees their own
text vanish and assumes a mis-key, the worker never receives the answer it is idling on,
and the ruling is simply lost.

The styling read above settles the authorship half of this case: the confirmed instance
would have come back unstyled, which reads as typed, stop. The check below answers a
different question, whether it is safe to write into the pane at all right now.

The second discriminator is also cheap, external, and does not involve the text at all:
ask herdr where the maintainer is actually looking. Every agent, pane, tab and workspace carries a
`focused` flag, so it is one call:

```sh
herdr agent list | jq -r '.result.agents[] | "\(.name // "-")\t\(.agent_status)\tfocused=\(.focused)"'
```

An agent reading `focused=true` is the case where you stop: do not prompt it, do not
clear it, ask the maintainer or wait and re-read it.

The correction: `focused=false` proves much less than it looks. The flag is a snapshot of
where somebody is looking, not a record of where they have typed: a person answers an
escalation by switching to the pane, typing, and switching back. Confirmed the day the
discriminator was written on the tmux version of this round: the maintainer typed two
turns into a worker's pane while every attached client sampled as being somewhere else.

So read the check as: focused means stop. Unfocused means probably generated, and still
never a basis for citing anything. It removes one hazard (writing over somebody
mid-sentence) and settles no question of authorship. The corollary reaches further than
this one bullet: prompting an agent the maintainer is actively viewing is a write to a
surface somebody else is using. Check `focused` before prompting any worker that is
mid-escalation.

One hazard herdr closes on its own: `herdr agent prompt` refuses with `agent_blocked`,
before sending any bytes, when the agent is sitting at an approval or question dialog. A
relay can no longer be silently eaten by a modal. It says nothing about prompt-line text,
which is not a dialog and does not block anything.

## The most expensive instance

A phantom can quote the worker's own recommendation back at it, and be the opposite of
the maintainer's actual ruling.

One worker escalated where a piece of work should live, labelled two options, named one
as its own recommendation, and idled. A string appeared on its prompt line naming that
same option and describing it favorably. The maintainer's actual answer, typed into that
same pane minutes later, was the other option.

This retires the reassuring framing that phantoms are usually the correct answer
attributed to nobody. That framing makes it sound like a citation problem: build the
right thing, fix the Approvals section afterward. It isn't. A phantom that agrees with
the worker's own stated preference is the most persuasive possible way to be wrong.
Acting on that one would not have produced a merged PR with a bad citation: it would
have produced the wrong feature, on the wrong surface, against an explicit decision, and
the PR body would have read as a worker faithfully implementing what it was told.

## The rule, symmetric

Unsigned means ask. Never ignore, never assume.

A worker idling on a labelled escalation once received two unsigned turns in a row: a
single letter matching one of its own listed options, then a self-authenticating claim
of being the maintainer. Every heuristic points at "generated": unsigned, echoes the
session's own option, and a self-authenticating claim is the one thing a generator would
produce that a human arguably would not need to. Both were the maintainer's, confirmed
verbatim out of band by an orchestrator who had sent neither.

The rule is symmetric and neither half is safe to shortcut. A worker that dismissed
those turns would have discarded a real ruling. One that acted on them would have merged
a decision on an unverifiable string. The only correct move (and the one that worker
took) is to build the defensible option, label it unratified, quote the literal strings
in the PR body so somebody outside the session can check them, and hold.

"It echoes my own option" is not evidence, in either direction: a maintainer answering a
labelled escalation may simply quote the option back.

## The orchestrator-side procedure

When a worker idles on a labelled escalation, get the answer through a channel you can
attest to yourself, then send that worker a signed message carrying both halves:

1. What the real answer was, and that it is citable as a maintainer decision.
2. That the string on its input line was not it: quoted verbatim, with an instruction
   to census the branch for leakage (PR body, source comments, test headers, any
   reference docs the worker maintains).

The second half is not politeness and it is not optional. Without it, the worker is left
holding a plausible unsigned line that agrees with its own stated preference, sitting in
its context with no reason to distrust it. Every phantom that lands on an open question
costs one signed correction; budget for it as routine round overhead, not as an
exception.

## What the orchestrator can settle alone

You know what you sent. A citation naming an orchestrator relay is disprovable without
waking the maintainer: one round held a citation on exactly that basis, having sent
that worker nothing all session. It costs one recollection and resolves half of these
before the maintainer needs to get involved.

Note the asymmetry: disproving a relay narrows the field to maintainer-or-generator, and
decides nothing between them. A disproved relay means ask, not conclude: in one
confirmed case the string that wasn't an orchestrator relay turned out to be the
maintainer's, not the generator's.

## Inflation and deflation

Both directions happen, and they have one cause: from inside a session, a relay and a
direct pane answer are indistinguishable.

Inflation invents a sign-off nobody gave: a worker cites "the maintainer" for something
that was actually an orchestrator relay, because both arrive through the same channel a
maintainer answer would.

Deflation makes a real maintainer decision look reconstructed: a worker cites a genuine,
directly-typed maintainer ruling as "relayed to me by the orchestrator," and asking the
orchestrator to confirm the relay produces a denial, so a correct ruling reads as the
worker's own guess. Deflation travels further than inflation, because "relayed to me"
sounds procedural rather than authoritative, and nobody flinches at it.

The merge-gate check: read every PR's Approvals section for the CHANNEL named, not
merely for whether a citation exists, in either direction. Do not presume fabrication
when a claim can't be relayed from your own logs: the maintainer often answers directly
in a worker's pane, and a UI that redraws in place leaves no scrollback trace of a
genuine exchange. Absence of evidence is not evidence of fabrication. Order of
operations for an unverifiable claim: check the issue or PR thread, check the pane, then
ask the maintainer whether they answered directly. Only then treat it as invented. Hold
the merge meanwhile and phrase the question as confirmation, not accusation.

## Census, don't spot-fix

On finding one wrong citation, grep the whole branch family before fixing any of it: PR
body, source comments, test headers, any reference docs, and any memory the agent wrote.
Separate the wrong ones from older, correct mentions of the same phrase: a repo
accumulates many true citations alongside the occasional false one, and fixing on sight
without that separation risks breaking a correct one.

One case: an orchestrator raised a single wrong clause in a PR body, and the worker came
back with six sites carrying the same error, including a source comment and a test
header, plus seven older, correct mentions that belonged to other work entirely.

The separation is the work, because the two kinds of site age differently. A wrong
citation in a PR body ages out with the PR. The same clause in a test header is
permanent and reads as precedent to whoever edits that test next.

## The load-bearing habit

Never let a session's own report of an approval or an event be the last word on it.
Every confirmed instance of a phantom or a misattributed relay was caught from outside
the session that saw it: by the orchestrator asking the maintainer, or by the
orchestrator reading the API directly. None was caught from inside, and there is no
reason to expect one ever will be: a session cannot introspect its own input line, so it
has no internal test to run.

The corollary: a confident statement of fact on the prompt line ("merged," "approved,"
"the maintainer said") is worth verifying against the source of truth before you act on
it, and that verification is cheap. Checking an issue or PR's actual state through the
tracker's API settles it in one call.

## Do not ask a worker whether text arrived as a message or was sitting on its input line

A session sees only submitted turns (the problem statement above), so the question has
no answer, it reads as an accusation of carelessness, and it burns a turn for nothing.
Ask the maintainer instead. They are the only party who knows what they typed and where.
