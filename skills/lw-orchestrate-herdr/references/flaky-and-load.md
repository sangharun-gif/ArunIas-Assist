# Load, flakes and vacuous tests

## Load is a first-class failure mode

Seven workers sharing an eight-core box put the load average past 60, and at that load
every CPU-bound test with a fixed time budget starts failing on time rather than on
truth. A frame rate sampled in a fixed window, an end-to-end test with a hard timeout, a
determinism check that repeats a costly operation inside a wall-clock budget: all three
read as regressions and are load. One determinism test that repeated its costly operation
twice inside a four-minute budget timed out at a load average near 63 and passed 21 of 21
runs in 114 seconds at a load average near 39. Same code, same assertions.

**Every one of those reds costs a re-measurement to prove it was load and not a bug.**
That is the real price, and it is why a worker running the full suite makes the round
slower and less trustworthy at the same time: thoroughness on one pane taxes every other
pane's evidence.

- **Workers run targeted tests only.** If you think your change needs broader coverage,
  name the files and why, and let whoever owns the batch gate decide whether to run it.
- **Never believe a red taken at high load.** Re-run the failing file alone, record the
  load average on both runs, and quote both. A red with no load figure beside it is
  evidence in neither direction.
- **A timeout is not a failure of the thing it is testing.** A message like "test timed
  out" says the assertion never ran. Read the failure before forming a theory about the
  code.
- **Never "fix" one of these by raising the budget.** A bigger fixed number fails at some
  higher load and only makes the genuine regression slower to report. The bar is
  **passes at load**: reproduce the red under comparable load, then show the fix green
  under it.

The companion rule for end-to-end tests: shorten a slow one by cutting its work, not by
raising its timeout. One self-play test sat at 84 seconds against a 90-second budget
because it drove roughly fifty turns of awaited animation over a remote-control round
trip apiece; moving the tick in-page and shortening the scripted sequence took it to 36
seconds under the same load: same assertions, same outcome, 2.5x the headroom. **A test
marked slow that still sits within seconds of its own ceiling has not been fixed.**

## Manufacture the load, don't borrow it

Don't measure a fix against whatever load the round happens to be under: pin the run to
one core and put spinners on that same core. That gives you a quotable multiplier that
reproduces on an idle box months later, and it leaves the other cores free for whatever
else is running. Ambient round load makes a before/after pair unfalsifiable, because the
two arms were never actually under the same conditions: a sibling's build can finish
between them.

One measured pair: a write-path test that failed three times out of three at a 30-second
ceiling under two cores pinned with two spinners passed three out of three in 14 to 18
seconds after the fix, under the identical pin.

This does not reproduce every kind of flake. Contention pinned to one core slows both of
two racing processes together and preserves their relative ordering, so it cannot
reproduce a race *between* two processes (a browser process filling in state and a
renderer reading it, for instance). For that, inject a fixed delay into one side to turn
the race into a deterministic reproduction you can test a fix against.

## Vacuous assertions

These are what make a suite comfortingly green while the thing it names is broken: the
assertion passes, but not because the claim is true: it passes because nothing capable
of falsifying it ever ran.

### A wait a starved page satisfies vacuously

An absence check on an overlay a not-yet-booted page has not created yet passes on
nothing at all, and a "this field is defined" check is true of leftover state left over
from a previous screen too. Gate on the barrier the app actually publishes at the end of
boot, and only then on the state the assertion needs, not on a field that is merely
present. **When a wait passes instantly on a blank page, it is not a wait.**

### The mirror image: a non-retrying read racing a route handler

A network interception captures into a closure, and a bare read of that closure right
after a click reads it whenever the test driver happens to get there. The two are not
ordered by anything: the interception is produced by the browser process, the state the
preceding UI assertion waited on is answered by the renderer, so which lands first is a
scheduling accident. An intervening UI assertion is not a barrier and is often the trap
itself: a "check your email" message can be painted in the same tick as a fire-and-forget
request, so it is on screen before the request has even left the page, and proves nothing
about what that request contained. Read every such capture through a polling assertion:
it waits on the state the check needs, cannot pass vacuously because only the real
captured value satisfies it, costs nothing when the value is already there, and still
fails with a diff rather than a hang. The tell that you're looking at this and not an
app bug: the received value is the closure's pristine initial state, which reads as a
far more alarming bug than it is. Confirm which side is racing before hardening anything,
then use a fixed injected delay (not core contention, which preserves ordering) to turn
the race into something you can reproduce on demand.

### A retrying matcher cannot assert the absence of something transient

It outwaits the transient and goes green. The retry window on a "this is hidden" style
check can be several times the runner's own default and wider than it looks, and every
transient the app produces may be shorter than it: a toast, a tooltip, a bubble, a hint,
all timed to disappear well inside that window. The fix has two halves and needs both: an
**instantaneous** read, sampled inside the transient's own lifetime, plus a positive
**arrival** proof before it. Otherwise a broken feature that never showed the transient
at all satisfies the same "it's gone" check. Whenever the assertion's shape is "this never
showed up," check the matcher's retry window against the thing's lifetime; if the window
is longer, the test cannot fail.

What decides defectiveness is **whether the state the matcher reads flips back** when the
transient self-hides, and that is narrower than it looks. A visibility-style matcher
reads visibility, which a self-hiding element restores, so it's defective. A
text-content-style matcher on the very same element can be fine, if hiding only toggles a
class and leaves the text in the DOM. That distinction was measured, not reasoned: sites
converted on the assumption they were the same bug turned out not to be, and the
conversion churned five correct assertions before being reverted. Check what the matcher
actually reads before treating a site as defective.

The mirror case (asserting a transient *does* go away) is a positive wait and wants the
opposite bound: the generous retry, because it can only pass when the thing has actually
happened.

### Deriving the transient list from a grep for timers is a starting set, not a census

A surface can self-hide with no timer anywhere, by being replaced on a state edge instead:
cleared when a later event arrives and overwritten by the next thing to paint. No grep
for delayed removal finds that. Answer the question from the surface's own controller
(what hides it, and on what edge) whenever the grep comes back empty.

### Two absence modes that involve no time at all

Every entry above and below this one is about timing: a retry window, a starved page, a
race. These two are decided before the clock matters, so no timing fix and no timing grep
reaches them.

**(a) The selector names something the app cannot produce.** An element gets renamed or
removed by an unrelated change, and a negative assertion built on its old id goes
permanently green the day that happens: the id it names is gone, so a count of zero is
guaranteed by construction. Only the *negative* form rots this way; a positive assertion
naming a dead id fails loudly in the change that removed the element, so it never
survives. This is cheap to catch mechanically: a check that every id named in a negative
absence assertion is an id the app actually still writes. When you find one, the id
usually means the surface **moved**, not that the underlying claim died. Assert the same
claim against what the surface is now, rather than deleting it. Where the feature really
is gone, delete the assertion and say so. Either way, check what the new matcher actually
reads: an obvious-looking replacement can be vacuous by construction too, for instance
where the surface it targets is a control that only ever holds zero or one item to begin
with, so a "never a second one" count could never have been anything else.

**(b) The absence is guaranteed by a second, independent guard.** No grep finds this one,
and it has no census. A test asserts that an unprivileged view shows no privileged text,
but if that text is gated behind a server-side check as well as the client-side one under
test, then a fully broken client guard still gets rejected server-side and never renders
the text, so the assertion passes on a broken app for a reason that has nothing to do
with its subject. The test: **ask what else would have to break for this to appear.** If
the answer names a guard other than the one under test, the assertion is measuring that
other guard. The fix is to pick a subject the layer under test paints unilaterally,
without waiting on the other guard's answer.

### A numeric threshold over text

An empty string converts to zero, not to not-a-number, so a threshold wait built on a
number parsed from a text readout is satisfied by the blank state before the thing being
waited for has even started, and every comparison after it silently runs against zero
instead of against a real value. **Assert the readout's shape before comparing it as a
number.** A formatted value can be just as silently wrong the other way: it parses to
not-a-number, which answers false to every comparison and reads as a hang rather than a
type error.

### Hardening a vacuous wait with a tighter-looking predicate over the same state usually buys another vacuous wait

A predicate built from "the state's own shape" instead of one field can still be
character-for-character the state a page that never reached the awaited condition is
already sitting on. The escape is a signal the wrong state **cannot produce** (a URL, a
hook, a server-issued id), not a cleverer predicate over state you were already unsure
of. Prefer a barrier from a different layer.

### Waiting on a rendering of a number costs whatever the render interval is; wait on the number

A test proved a timer was live by watching an on-screen clock count down over several
real seconds of paints, each of which could slip under load, so it read as a load flake.
The clock underneath is continuous even though its on-screen rendering updates once a
second; reading the underlying quantity directly turns a multi-second wait into a single
fast poll, and it is a *stronger* claim, because a stale display can't fake it. Reach
through a periodic readout to the quantity it renders, and keep the readout itself as the
subject only where what the user visually sees is the actual claim being tested. Watch
the units when you do this: a bound derived from the *rounded* readout can already be
true of the very state it's meant to watch change, which is vacuous all over again: take
the bound from the same fine-grained source the assertion reads.

### When a spec simulates an environment change, prove the environment actually changed before asserting the consequence

Browser offline emulation refuses new connections but leaves an already-established
socket connection open. A "disconnect and reconnect" test built on that emulation was
actually testing a pause, not a disconnect: deleting the simulated drop entirely left the
test passing, because nothing after it depended on a real disconnection having happened.
Sever the connection for real instead of toggling network conditions around it, and take
your barrier from the connection's own lifecycle events rather than from state that looks
the same whether or not anything actually happened.

### A test that proves its subject sideways reports the wrong bug

A test proved two sessions were paired with each other by relaying an action from one and
polling the other for its effect. When a session paired with the *wrong* partner instead,
that failed as a timeout on a board that was never going to change, read as a load
flake, not as a pairing bug. Asserting the shared identifier directly settles it in
milliseconds and names the real fault. **When a spec's subject has a direct handle,
assert the handle**: a round trip standing in for an identity check fails as timing, not
as the thing it's actually about.

### On a slow page, the click count is the budget

A single simulated click is really several hops: resolving the target, waiting for it to
be visible and stable, scrolling it into view, synthesizing the input events, settling any
navigation the click triggers, and every one of those hops waits on the page's own main
thread, which on a busy page is exactly what's starved. Isolated, each hop might cost
fractions of a second; under real contention, measured hops of six to nine seconds *each*
are not unusual, spread evenly across all of them. That shape is worth recognizing on
sight: a click that's slow because the *page* is slow inflates every click uniformly, so a
sequence of several clicks in one test has no slack to give. The lever is the number of
driver-level clicks: drive a multi-step sequence directly inside the page in one hop
instead, and leave the real, one-hop-at-a-time tapping to whichever test actually owns
that interaction. Forcing a click past its stability check is not the fix: it skips one
hop and leaves the other four in place.

## Shared servers and ports

A dev-server port a test runner is configured to silently reuse is a worse hazard than
one that clashes outright, because reuse fails silently: the suite ends up testing
*another* worktree's code and reports failures that look exactly like real bugs in your
own branch. **Every agent (orchestrator included) runs on its own port pair.** Treat a
wall of connection-refused errors as infrastructure until proven otherwise; it looks
catastrophic and usually means nothing at all.

Two timing lessons on top of that. Killing the shared ports immediately before a run still
loses the race if a sibling process can rebind them in the gap, or if the test runner's
own "reuse an existing server" check adopts a server that's mid-shutdown. And killing them
at the *top* of a long gate does nothing whatsoever, because the build and unit-test
phases in between hand a sibling several minutes to take the ports back and release them
again before the end-to-end run ever starts.

Separately: a long-lived, in-memory server accumulates state across runs (a leftover
record, a state flag flipped by an earlier test and never reset) and starts failing
specs for reasons that are not code at all. **Before believing any end-to-end failure,
confirm which server actually answered the request.**

## A per-address rate limiter is a suite-length fuse, and it burns from the tail back

The whole suite typically arrives from one network address, so any rate limit's
per-address arm is a budget the *entire run* cumulatively spends, not a per-test one, and
the late failures land in whichever test happened to be making a call when the budget ran
out. A late-run, spec-agnostic rate-limit error that vanishes when that one spec is run
alone is a limiter, not a flake, and the spec it landed in is a bystander: don't debug
it.

Find the actual route before theorizing: log the limiter's rejections server-side, in one
place, rather than instrumenting the test. Then prove which arm of the limiter tripped by
hitting the route with a fresh account against the still-warm server: a brand-new
account's very first call answering with a rate-limit rejection can only be the
per-address arm, never a per-account one.

Keep the correction in view too: a rate-limiter storm can be a **symptom** of other
failures rather than their cause. Count how many test files can even reach the limited
route; if most of them can't, the real problem is upstream, because a retry after any
unrelated failure re-runs that spec's calls against a budget that's shared across the
whole run, so a single failure from any cause gets amplified into a limiter storm. Never
filter the rate-limit status out of a collected list of errors just because you've
identified it: that hides the next distinct problem sitting behind it.

The lasting fix belongs in one table, one row per route, naming which arm of its limit is
safe to lift under test, never hand-copied at each call site, which is how a lifted limit
silently goes missing from a newly added route. Lift the address arm only, leaving the
per-account arm live, so the route keeps a real guard against abuse.

## Measuring anything in a parallel round is confounded

Three separate ways, all measured, none hypothetical.

- **The shared base branch is a moving ref.** It typically lives in one shared underlying
  git directory across every worktree, so a sibling's fetch can advance it *underneath* a
  running before/after comparison. Build the base at an **immutable commit**, never at the
  branch name.
- **A build that stamps its own commit hash into its output** makes two arms built at
  different commits differ by a few bytes for no reason connected to the change you're
  actually measuring. Hold the commit constant and swap only the source tree between arms.
- **The same diff reprices against a different base.** A delta measured twice an hour
  apart, against bases that drifted in between, can report two different numbers for the
  identical change, so always **quote the base alongside the delta**, and distrust any
  delta that's smaller than the jitter it's quoted against.

Two denomination traps sit on top of these. Measure with the exact settings the assertion
itself uses: a different compression level, or a bundler's own summary output, each
reports a different number, and neither is what the pinned value is actually denominated
in. And restoring a working tree to its last commit is **not** the same as restoring your
actual working state: commit before swapping arms for an A/B, and after restoring an arm,
rebuild and confirm the output reproduces the same hash as before, rather than trusting
that the restore worked.
