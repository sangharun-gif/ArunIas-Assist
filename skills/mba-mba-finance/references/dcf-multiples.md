# DCF & Multiples Valuation

## DCF (Discounted Cash Flow)
Value = present value of expected future free cash flows discounted at the appropriate cost of capital.

### Free Cash Flow to the Firm (FCFF / unlevered FCF)
> FCFF = EBIT × (1 − tax) + D&A − CapEx − ΔNWC

Discount at **WACC** to get **Enterprise Value**.

### Free Cash Flow to Equity (FCFE)
> FCFE = Net Income + D&A − CapEx − ΔNWC + Net Borrowing

Discount at **cost of equity** to get **Equity Value**.

### Two-stage DCF (most common in practice)
1. **Explicit forecast** for 5–10 years of FCFF
2. **Terminal value** beyond the horizon, computed as either:
   - Perpetuity: TV = FCFF_(n+1) / (WACC − g)
   - Exit multiple: TV = EBITDA_n × multiple
3. Discount each year + TV back to today

> Enterprise Value = Σ FCFF_t/(1+WACC)^t + TV/(1+WACC)^n
> Equity Value = EV − Debt + Cash

### Per-share value
> Share price = Equity Value / shares outstanding (incl. dilution from options/RSUs)

## Where DCFs go wrong
- **Terminal value dominates** — often >70% of total. The exit assumption is doing all the work.
- **Growth ≥ WACC** in perpetuity — mathematically impossible long-term.
- **Working-capital growth not modeled** — fast-growth firms tie up capital.
- **CapEx underestimated** — must equal at least D&A long-term, often more.
- **WACC mispriced** — see capm-wacc.md.

## Multiples valuation

### Common multiples
- **EV/Revenue** — for growth, unprofitable, comparable revenue scale (SaaS, CPG growth-stage)
- **EV/EBITDA** — for profitable, asset-light, capital-intensive comparison
- **EV/EBIT** — same, but accounts for capex difference via D&A
- **P/E** — equity-only, simple, distorted by leverage / one-time items
- **PEG** — P/E divided by growth rate, tries to normalize for growth
- **EV/Subscriber, EV/MRR, EV/GMV** — sector specific (telecom, SaaS, marketplaces)

### How to use multiples
1. **Pick comparables** — same industry, similar size, similar growth, similar margin profile, similar capital structure
2. **Choose the multiple** that's most stable for the comp set
3. **Apply** to your firm's metric, with a discount/premium for differences:
   - Higher growth → premium
   - Higher margins → premium
   - More risk / smaller / private → discount (typically 20-30% private-company / illiquidity discount)

### Triangulate
Always run **multiple methods** and look at the range:
- DCF base case
- DCF downside / upside
- Comparable trading multiples
- Comparable transaction multiples (precedent M&A)
- LBO-style return analysis (for PE target)

If methods disagree wildly, your assumptions are wrong somewhere — investigate, don't average.

## VC-style valuation
- **Pre-money valuation** = post-money − new money raised
- **Effective ownership** post-round = $ invested / post-money
- **Dilution** for existing holders = new money / (existing equity value + new money)
- Term-sheet line items that affect economic value: liquidation preference, participation, anti-dilution (broad-based weighted average vs full ratchet), pro-rata, ESOP top-up

## Personal — comparing job offers / equity grants
Treat equity offer = (option pool % × company outcome distribution × probability) discounted by liquidity / vesting. Worth running a 3-scenario DCF on the offer (down / base / up) before celebrating headline numbers.

## Common errors
- Treating valuation as a number rather than a range
- Single-method valuation (only DCF or only multiples)
- Picking comps that flatter
- Ignoring capital structure differences when comparing
- Not stress-testing terminal value
