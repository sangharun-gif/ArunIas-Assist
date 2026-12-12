---
name: mba-negotiations
version: 1.0.0
description: Apply MBA-grade negotiation frameworks — BATNA / Reservation / Target Price, anchoring, WISE power dynamics (Galinsky), Bohns "More Influence Than You Think," dispute resolution, threats — to prepare for and execute high-stakes negotiations. Use this skill when the user asks "how do I negotiate this," "what should I ask for," "how do I respond to this offer," "how do I handle this conflict," "what's my BATNA," "should I anchor first," or any deal / negotiation / conflict / influence question. Triggers also include B2B deal negotiations (slotting fees, contracts, term sheets), salary / job-offer negotiation, and managing difficult stakeholder conversations.
sfia_categories:
  - development
sfia_levels:
  - 3
  - 4
acm_knowledge_areas:
  - SE
acm_bloom_level: apply
sre_practices:
  - automation
sources:
  - sfia8
  - acm-cs2023
  - google-sre
  - incident-io
---
# MBA Negotiations Frameworks

A negotiation toolkit distilled from MBA Negotiations and Influence courses (Galinsky, Bohns).

## How to use this skill

| Situation | Lens | Reference |
|---|---|---|
| Preparing for any negotiation | BATNA / RP / TP | `references/batna-rp-tp.md` |
| Should I anchor? Where? | Anchoring | `references/anchoring.md` |
| Power dynamics in the room | WISE + power (Galinsky) | `references/wise-power.md` |
| Asking for help / favors / yes | Bohns asks | `references/bohns-asks.md` |
| Resolving conflict / dispute | Dispute resolution | `references/dispute-resolution.md` |
| Threats / hardball / power moves | Threats / leverage | `references/threats.md` |

## The negotiation operating principle

Negotiation is a process for creating and dividing value. **Prepare for both — claiming and creating — every time.** Most weak negotiators only think about claiming (what do I want?), miss the creating moves (how can the deal be larger?), and end up with worse outcomes than the math allows.

## The pre-negotiation checklist

Before any meaningful negotiation, write down:

1. **Goal** — what's the actual business / personal outcome
2. **My BATNA** — what I do if no deal
3. **Reservation Price (RP)** — the worst deal I'd accept (= value of BATNA)
4. **Target Price (TP)** — what I'd be thrilled to get (anchor toward this)
5. **ZOPA** — Zone of Possible Agreement = overlap between my RP and their RP
6. **Their BATNA / RP** — best estimate, with reasoning
7. **Interests** — what's actually motivating each side (often different from positions)
8. **Issues** — list of things to negotiate (often more than just "price")
9. **Anchoring plan** — first offer, opening framing
10. **Trades** — what's cheap for me, valuable to them; what's cheap for them, valuable to me

If you can't fill in all 10, you're not prepared. Don't enter the room.

## Position vs interest
- **Position:** "I want $200k base salary"
- **Interest:** "I want financial security so I can take a riskier career bet"

Negotiating positions is zero-sum. Negotiating interests is creative — there are often multiple positions that satisfy the underlying interest.

Always ask: **why** does each side want what they're asking for? The answer changes the deal space.

## Create then claim
1. **Create** — expand the pie. Ask discovery questions. Find low-cost-to-them, high-value-to-you trades and vice versa.
2. **Claim** — divide the larger pie. This is where anchoring, concession patterns, and walk-away matter.

Claiming-only negotiators leave value on the table. Creating-only negotiators get exploited. Do both, in order.

## Personal negotiations
- **Salary / job offer** — base, bonus, equity, sign-on, start date, title, role scope, work location
- **Promotion / role change** — multi-issue, multi-stakeholder
- **Family / partner decisions** — high-relationship-stakes; principled negotiation matters

## Cross-skill calls
- For valuation / financial math behind the deal → **mba-finance**
- For the strategic context → **mba-strategy**
- For sales-side close mechanics → **mba-startup-launch / entrepreneurial-selling**
- For long-term relationship management → **mba-leadership**

## Output format

For negotiation prep:
1. **Goal**
2. **BATNA / RP / TP** (with the math)
3. **Counterparty BATNA / RP** (estimated)
4. **ZOPA**
5. **Issue list** with priorities and trade ideas
6. **Anchoring + opening move**
7. **Concession plan**
8. **Walk-away conditions**

## Feedback Loop — Memory & Personalization

**At the start of every invocation:** Read `references/user-context.md`. Apply any listed preferences, standing context, and "not to do" items silently — do not announce you are doing this.

**Auto-capture (no prompt needed):** If the user:
- Corrects a recommendation ("actually, we prefer X")
- Overrides a framework choice ("skip Five Forces, use CAGE instead")
- Says "that's not how we do it" or "remember that [fact]"
- Provides standing context that will recur (team size, stage, hurdle rate, etc.)

→ Immediately append to `references/user-context.md` using format:
`[YYYY-MM-DD] Category: what was learned`
Then confirm briefly: "Got it — saved to memory."

**Manual capture (ask once after substantive responses):** After any non-trivial analysis, end with:
> "Anything from this I should remember for next time?"
If yes → append. If no → move on, do not ask again that session.

**Token efficiency:** Load ONLY the one reference file relevant to the specific question. Do not pre-load all references. The framework map at the top of this SKILL.md tells you which file to read.

