---
name: mba-marketing
version: 1.0.0
description: Apply MBA-grade marketing frameworks — STP (Segmentation, Targeting, Positioning), 4Cs / 4Ps, GIS (Goal-Insight-Strategy by Jaworski), Brand Type Matrix, Market-Driven strategy — to define audiences, position offers, design marketing mix, build brand, and run campaigns. Use this skill when the user asks "who's our target customer," "how do we position this," "what should our messaging be," "how do we build the brand," "how do we plan this campaign," "what's our 4Ps," or any marketing strategy or brand-building question. Triggers also include marketing strategy questions for a specific business, evaluating a marketing plan, choosing channels, or defining brand identity.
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
# MBA Marketing Frameworks

Marketing strategy distilled from MBA marketing core, brand strategy, and market-driven courses.

## How to use this skill

| Question | Lens | Reference |
|---|---|---|
| Who is our customer and how should we target? | STP | `references/stp.md` |
| What's our marketing mix? | 4Cs / 4Ps | `references/4cs-4ps.md` |
| How do we set marketing strategy? | GIS (Jaworski) | `references/gis-jaworski.md` |
| What kind of brand are we building? | Brand Type Matrix | `references/brand-type.md` |
| Are we truly market-driven? | Market-Driven Strategy | `references/market-driven.md` |

## The marketing operating principle

Marketing's job is to **profitably connect a defined customer's job-to-be-done with a differentiated offer**. Three things have to be true:

1. **You know who** (segment + targeting)
2. **You know what they want** (insight + JTBD)
3. **You can deliver and capture value** (positioning + 4Ps + economics)

Most marketing fails because (1) is too broad, (2) is assumed without research, or (3) the product doesn't actually deliver what the message promises.

## The 4-step marketing strategy sequence

1. **Goal** — what business outcome are we driving? (Revenue, share, retention, brand metric)
2. **Insight** — what customer truth are we leveraging? (Job, pain, gain, behavior)
3. **Strategy** — STP + positioning + brand role
4. **Tactics** — 4Ps execution

Don't jump to tactics before settling 1-3.

## Brand role
Brand isn't a logo; it's **the meaning a customer assigns to the offer that makes them choose / pay / refer**. Brand-building investments should:
- Create distinctiveness (memorable, ownable assets)
- Build associations (category, founder-led, quality tier)
- Reduce perceived risk (real product, real story, real proof)
- Support pricing (justify premium)

## Cross-skill calls
- For where in the strategy stack marketing sits → **mba-strategy**
- For unit-economics of channels and pricing → **mba-finance** + **mba-startup-launch / unit-economics**
- For sales motion that follows marketing → **mba-startup-launch / entrepreneurial-selling**

## Output format

For marketing questions:
1. **Goal** — what's the business outcome?
2. **Insight** — what customer truth are we using?
3. **Strategy** — STP + positioning + brand role
4. **Tactics** — 4Ps with specifics
5. **Metrics** — leading + lagging KPIs to measure success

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

