# CAPM & WACC — Cost of Capital

## CAPM — Cost of equity
> Cost of equity (Re) = Rf + β × (Rm − Rf)

- **Rf** — risk-free rate (10-yr Treasury for long-duration cash flows; 1-yr for short)
- **Rm − Rf** — equity risk premium (historically ~5-7%; consensus 5-6% in 2025)
- **β (beta)** — sensitivity of the stock's return to the market
  - β = 1 → moves with market
  - β > 1 → amplified market exposure (cyclicals, tech)
  - β < 1 → defensive (utilities, staples)

For private companies, find a comparable public **pure-play** beta, **un-lever** it (remove the comp's leverage), then **re-lever** it at your target capital structure:
> β_unlevered = β_levered / [1 + (1 − tax) × D/E]
> β_relevered = β_unlevered × [1 + (1 − tax) × D/E_target]

## Cost of debt
> Cost of debt (Rd) = current yield to maturity on company's bonds (or comparable rated bonds)

Adjust for tax shield: **Rd × (1 − tax)** is the after-tax cost of debt (since interest is tax-deductible).

## WACC — Weighted Average Cost of Capital
> WACC = (E/V) × Re + (D/V) × Rd × (1 − tax)

Where E = market value of equity, D = market value of debt, V = E + D.

## Use the right rate for the right cash flow
- **FCFF** → discount at **WACC** (firm-level)
- **FCFE** → discount at **cost of equity** (equity-level)
- **Project-level cash flows** → use the cost of capital appropriate to **the risk of that project**, not the firm's blended WACC. A safer project deserves a lower rate; a riskier one needs a higher rate.
- **Real cash flows** → discount at real rate; **nominal cash flows** → discount at nominal rate. Don't mix.

## Quick WACC ranges (rule-of-thumb 2025)
| Type | WACC ballpark |
|---|---|
| Mature, stable, low-leverage firm | 7–10% |
| Standard public corporate | 8–11% |
| Higher-risk public equity (tech, biotech) | 10–14% |
| Private mid-market | 12–18% |
| Early-stage venture | 25–60%+ (different math; see VC method) |

## VC method (instead of WACC for early-stage)
Discount expected exit value at a high required return (often 30–60%+ for seed, 25–40% for Series A, 20–30% for late stage).
> Pre-money = Exit Value / (1 + IRR)^n − new money

Captures fund-return targets, not firm-level WACC.

## Common errors
- Using book-value weights instead of market-value weights
- Stale beta (use current, after de-levering / re-levering)
- Not adjusting for company size (small-cap premium 1-3%)
- Adding country risk on top inappropriately for emerging markets
- Using WACC for projects that have a different risk profile than the firm

## When to deviate from WACC
- **Risky new products / R&D** — use higher
- **Cost-saving / replacement projects** — closer to debt rate (low risk)
- **Different country / currency** — adjust for country risk premium
- **Real options-rich projects** — see options.md (real options can dominate the analysis)

## Personal application — discount rate for life choices
For personal NPV-style decisions (job, MBA, move), use:
- 3-5% for very stable cash flows (treasury-like jobs / annuities)
- 7-10% for typical career income
- 15%+ if illiquid / risky / high concentration
The output is a *valuation range*, not a precise answer — sensitivity matters more than precision.
