---
name: mba-finance
version: 1.0.0
description: Apply MBA-grade financial analysis — TVM, NPV, DCF, multiples, CAPM/WACC, accounting ratios, real options, concentrated investing — to value businesses, evaluate investments, price products, and make capital allocation decisions. Use this skill when the user asks "is this worth it," "what should we pay," "what's this business worth," "build a financial model," "what's the ROI," "should we invest / acquire / fund," "how should I price," "should I take this offer," or any question involving valuation, capital allocation, investment analysis, or financial decision-making. Triggers also include early-stage venture finance questions (unit economics, investor decks, valuation), VC investment evaluation, personal financial decisions, and PM business case work.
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
# MBA Finance Frameworks

A decision finance toolkit distilled from MBA finance core, valuation, and concentrated investing courses.

## How to use this skill

Pick the right lens for the question:

| Question | Lens | Reference |
|---|---|---|
| Is this cash flow worth the upfront cost? | NPV / TVM | `references/tvm-npv.md` |
| What is this business worth? | DCF + Multiples | `references/dcf-multiples.md` |
| What discount rate should I use? | CAPM / WACC | `references/capm-wacc.md` |
| How healthy is this company? | Ratios / DuPont | `references/accounting-ratios.md` |
| How should we price? | Pricing economics | `references/pricing-economics.md` |
| Should I wait, or invest now? | Real options | `references/options.md` |
| How do I think about portfolio bets / concentration? | Concentrated investing | `references/concentrated-investing.md` |

## The one finance principle that beats all others

**Cash flows are valued by timing, magnitude, and risk.**
Anything you do in finance is moving along these three dimensions.
- Sooner cash > later cash (time value of money)
- More cash > less cash (magnitude)
- Certain cash > risky cash (risk-adjusted discounting)

If a decision doesn't change one of those three, it doesn't change value.

## Quick decision rules

1. **NPV > 0 → take the project** (assuming you've used the right discount rate and captured all relevant cash flows including opportunity cost). 
2. **IRR > hurdle rate → typically take it**, but watch for non-conventional cash flows (multiple IRRs) and mutually exclusive projects (NPV wins).
3. **Payback period** is a sanity check, not a decision rule. Useful for liquidity-constrained settings.
4. **Always check the assumptions before the math.** Most bad decisions come from the inputs, not the calc.

## Behavioral finance flags
Before any major decision, screen for:
- **Anchoring** — what number did you start from? Why?
- **Overconfidence** — interval too narrow? Have you stress-tested?
- **Loss aversion** — are you holding because selling is acknowledging a loss?
- **Confirmation bias** — what would change your mind?
- **Sunk cost** — past spending is irrelevant. Decide on go-forward cash flows.
- **Mental accounting** — money is fungible. Don't treat "bonus money" differently.

## PM business case structure
1. Problem & opportunity (market sizing — TAM/SAM/SOM)
2. Investment ask (people, infra, time)
3. Cash-flow projection (revenue uplift / cost saved / risk reduced)
4. NPV at company hurdle rate (or 10-15% default if unknown)
5. Sensitivity table (what assumptions break the case)
6. Strategic option value (what does this enable us to do later?) — see options.md

## Cross-skill calls
- For competitive context that drives the projections → **mba-strategy**
- For unit economics / startup metrics → **mba-startup-launch**
- For the operations cost lever → **mba-operations**
- For deal-making / negotiation tactics → **mba-negotiations**

## Output format

For valuation questions:
1. **Method chosen** + why (DCF, multiples, transaction comps, real options)
2. **Inputs** with sources / assumptions
3. **Output** — a range, not a point
4. **Sensitivity** — which inputs move it most
5. **Sanity check** with a second method
6. **Recommendation** — buy / pass / negotiate at $X

For investment / capital allocation:
1. NPV at appropriate rate
2. Strategic option value (qualitative or real-options framing)
3. Risk-adjusted return vs alternatives
4. Recommended decision + decision conditions ("change the answer if...")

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

