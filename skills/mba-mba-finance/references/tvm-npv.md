# Time Value of Money & Net Present Value

## Core principle
A dollar today is worth more than a dollar tomorrow because:
1. You could invest it (opportunity cost)
2. Inflation erodes purchasing power
3. Future cash is uncertain (risk premium)

## Formulas

**Present Value of a single cash flow:**
> PV = CF / (1 + r)^t

**Present Value of an annuity** (CF every year for n years):
> PV = CF × [1 − (1 + r)^(−n)] / r

**Present Value of a perpetuity:**
> PV = CF / r

**Growing perpetuity:**
> PV = CF₁ / (r − g)  (requires r > g)

**Future Value:**
> FV = PV × (1 + r)^t

## NPV — the master decision rule

> **NPV = Σ [CF_t / (1 + r)^t] for t = 0 to T**

- Include initial investment as CF₀ (negative)
- Include all incremental cash flows (revenue, cost, taxes, working capital, capex, terminal value)
- Use the **right discount rate** (cost of capital appropriate to the risk of the cash flows)

**Decision rule: NPV > 0 → take the project.**

## What's a cash flow (and what isn't)

Include:
- **Incremental** cash inflow / outflow (vs status quo)
- **Opportunity cost** — using a building you could rent counts
- **Side effects** — cannibalization of your other product
- **Working capital** — increase in AR/inventory is a cash outflow when project starts; recovery at end
- **Tax effects** — including depreciation tax shield
- **Terminal value** — perpetuity or sale value at horizon

Exclude:
- **Sunk costs** — already spent, irrelevant
- **Allocated overhead** that wouldn't change — use only incremental overhead
- **Financing cash flows** — they're embedded in the discount rate

## IRR vs NPV
**IRR** = the rate that makes NPV = 0.
- Take projects where IRR > cost of capital → equivalent to NPV > 0 for conventional cash flows
- IRR fails when:
  - Non-conventional cash flows (sign changes more than once → multiple IRRs)
  - Comparing mutually exclusive projects of different scale (use NPV)
  - Comparing projects of different duration

**Use NPV for the decision; IRR for communication.**

## Worked example template
| Year | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Revenue |  | R₁ | R₂ | R₃ | R₄ | R₅ |
| − COGS |  |  |  |  |  |  |
| − OpEx |  |  |  |  |  |  |
| EBITDA |  |  |  |  |  |  |
| − D&A |  |  |  |  |  |  |
| EBIT |  |  |  |  |  |  |
| − Tax |  |  |  |  |  |  |
| NOPAT |  |  |  |  |  |  |
| + D&A |  |  |  |  |  |  |
| − ΔNWC |  |  |  |  |  |  |
| − CapEx | (CAPEX₀) |  |  |  |  |  |
| FCF | CF₀ | CF₁ | CF₂ | CF₃ | CF₄ | CF₅ |
| PV @ r |  |  |  |  |  |  |
| **NPV = sum of PVs** |

## Personal finance — should I take this MBA / job change / move?
Same machinery: project incremental lifetime cash flows of choice A vs choice B, discount, compare. But also include:
- Optionality (does choice A open more future paths?)
- Risk (variance, not just expected value)
- Non-monetary utility — but be honest about it; don't sneak in numbers

## Common errors
- Using the wrong discount rate (your hurdle, not theirs)
- Forgetting working-capital tie-up
- Forgetting taxes
- Forgetting terminal value
- Treating real and nominal inconsistently
- Overconfident growth assumptions that imply the project is bigger than the market
