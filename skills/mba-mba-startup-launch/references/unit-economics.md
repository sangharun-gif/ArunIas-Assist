# Unit Economics — LTV, CAC, Payback, Contribution Margin

## The principle
A business model works only if **each unit of demand earns more than it costs to acquire and serve**. Get unit economics right at small scale; growth amplifies whatever the unit profile is — including losses.

## Definitions

### Customer Acquisition Cost (CAC)
> CAC = (sales + marketing spend in a period) / (new customers acquired in same period)

Include:
- All paid marketing (ads, sponsorships, agencies)
- Sales-team fully-loaded cost (salary + benefits + tools + T&E)
- Discounts/promos used to close deals
- Channel fees (broker margin, slotting amortized over expected customers)

Exclude:
- Brand / PR spend that doesn't tie to acquisition (track separately)
- Spend on existing customers (retention/expansion)

For B2B: also separate **CAC by channel** (founder-led, broker, paid ads, partner) — they have different efficiency and scalability.

### Lifetime Value (LTV)
> LTV = avg gross profit per customer per period × customer lifetime (in periods)

For SaaS: LTV = ARPU × gross margin / monthly churn rate

For CPG with repeat: LTV = avg order value × gross margin × purchase frequency × retention period

For B2B foodservice: LTV = avg case purchase × cases per period × retention years × gross margin

### LTV / CAC ratio
- **<1:** burning money on every customer
- **1-3:** marginal; tighter unit economics needed
- **3-5:** healthy default
- **>5:** likely under-investing in growth (could spend more on acquisition)

> **Target ≥ 3:1 LTV/CAC before scaling spend.**

### Payback period
> Payback = CAC / (gross profit per customer per period)

Time to recover CAC. Shorter payback = less working capital tied up + less risk if churn surprises you.
- **<6 months** = excellent
- **6-12 months** = good
- **12-18 months** = OK with strong gross margin and low churn
- **>18 months** = capital-intensive growth; needs cheap funding

### Contribution Margin
> CM = (price − variable cost) per unit
> CM% = CM / price

Variable cost includes: COGS, packaging, fulfillment, payment processing, returns, channel commissions, refunds, customer service variable cost.

### Gross Margin vs Contribution Margin
- Gross margin = revenue − COGS (often defined narrowly)
- Contribution margin = revenue − **all** variable costs (COGS + fulfillment + payment + returns)

CM is the right metric for unit economics; GM can mislead if fulfillment/returns are large.

## SaaS / PM unit economics
- **MRR / ARR** as the run-rate metric
- **Net revenue retention (NRR)** — most predictive of long-term value:
  - >100% NRR = expansion outweighs churn → growth without new customers
  - <100% NRR = leaky bucket; growth requires constant new acquisition
- **Magic number** = (current ARR − last ARR)/(prior period S&M spend) — measures efficiency of growth

## When unit economics aren't enough
Even good unit economics fail if:
- **Working capital required** to fund inventory / receivables exceeds equity
- **Fixed cost overhead** burns through cash before the unit volume catches up
- **TAM** doesn't support the volume you'd need to cover overhead
- **Competition** shifts unit economics in real time (CAC inflation as competitors enter)

So always check: unit economics → cash needs to scale → market size to absorb scale → competitive trajectory.

## Common errors
- Quoting CAC without including sales overhead / discounts / channel fees
- Quoting LTV using ARPU instead of gross margin (overstates by 2-5x in CPG)
- Cohort confusion — using current month's CAC against historical month's LTV
- Ignoring CAC inflation as channels saturate (paid ads especially)
- Hiding fixed cost in "indirect" — it still has to be paid
- Subscription LTV with infinite horizon — cap at 3-5 years for analysis
