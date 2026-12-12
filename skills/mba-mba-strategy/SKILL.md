---
name: mba-strategy
version: 1.0.0
description: Apply MBA-grade strategy frameworks — Five Forces, Added Value/HIAF, Network Effects, Platforms vs Pipelines, Differentiation, Judo/Sumo, CAGE, S-curves, Rogers Diffusion — to evaluate competitive position, market entry, technology bets, and growth choices. Use this skill when the user asks "should we enter this market," "is this a defensible business," "what's our moat," "how do we compete with X," "is this a platform play," "what's our differentiation," "where should we expand," "is this winner-take-all," or any time strategic positioning, industry analysis, or competitive advantage is the question. Also triggers on strategy questions for your own venture, PM strategy decisions, and investment / VC market structure questions.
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
# MBA Strategy Frameworks

This skill is a strategy operating system distilled from MBA strategy core, tech strategy, and platform competition courses. Use it when the question is fundamentally about **where to play and how to win**.

## How to use this skill

1. **Diagnose the question type** — pick the lens that fits:
   - "Is this industry attractive?" → Five Forces (`references/five-forces.md`)
   - "Do we have / can we build a moat?" → Added Value + HIAF (`references/added-value-hiaf.md`)
   - "Is this a platform / does it have network effects?" → Network Effects + Platforms (`references/network-effects.md`, `references/platforms.md`)
   - "How should we differentiate?" → Differentiation (`references/differentiation.md`)
   - "We're the small / large player — how do we play?" → Judo/Sumo (`references/judo-sumo.md`)
   - "Should we enter this country / market?" → CAGE Distance (`references/cage.md`)
   - "Will this technology / product diffuse?" → Rogers + S-curve (`references/rogers-diffusion.md`)
   - "Should we make / buy / partner?" → Profit Function + Make-vs-buy (`references/profit-function.md`)
2. **Pull the relevant reference file** — each contains the framework, decision criteria, and worked examples.
3. **Apply, don't just describe.** Output should be a recommendation with the framework's evidence behind it, not a textbook recap.

## Core mental model — the strategy stack

Strategy lives at three layers:

- **Corporate strategy:** what businesses to be in (synergy, capital allocation, M&A)
- **Business-unit strategy:** how to win in a given market (positioning, differentiation, cost)
- **Functional strategy:** how to execute (ops, marketing, finance, talent)

A great answer connects all three. A weak answer stops at one layer.

## The Five Forces gut check (fast version)

Before any deep dive, ask:

1. **Rivalry** — many similar competitors? high fixed cost? slow growth? → margins compressed
2. **New entrants** — low capital, no IP, no network effects? → margins eroded
3. **Suppliers** — concentrated? differentiated input? → margins extracted
4. **Buyers** — concentrated? price-sensitive? → margins extracted
5. **Substitutes** — alternative ways to get the job done? → demand capped

If 4 of 5 are bad, the industry will not earn its cost of capital structurally. Don't enter unless you have a structural moat that breaks one of the forces.

## When forces are unfavorable, look for value capture via:

- **Network effects** (direct, indirect, data, social)
- **Switching costs** (data lock-in, contracts, learning curve)
- **Scale economies** (cost or learning)
- **Brand / trust** (especially in low-info purchases)
- **Regulatory / IP**
- **Locked-up scarce resource** (location, talent, supplier)

This is the HIAF test (`references/added-value-hiaf.md`): Heterogeneity (you're different), Inimitability (hard to copy), Appropriability (you keep the value), Foresight (you saw it first).

## PM application notes

For product strategy, the most-used lenses are:
- **Differentiation** — what is the unique pain we solve, for whom, vs whom?
- **Network effects** — does adding a user make the product more valuable to other users?
- **Switching cost** — what makes our user not leave?
- **Platform vs pipeline** — are we better as a one-sided product or a multi-sided platform?

## Cross-skill calls

- For execution / unit economics / GTM → call **mba-startup-launch**
- For pricing / valuation of a strategic move → call **mba-finance**
- For stakeholder buy-in on a strategy → call **mba-negotiations** + **mba-leadership**
- For deep cross-domain decisions → call **mba-deep-research**

## Output format

When asked a strategy question, structure the answer as:

1. **Question framed** — what is actually being decided?
2. **Framework chosen + why**
3. **Analysis** — apply the framework with the user's specifics
4. **Recommendation** — explicit go / no-go / modify
5. **Watch-outs** — what would change the answer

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

