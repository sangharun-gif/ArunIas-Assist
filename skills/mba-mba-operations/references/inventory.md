# Inventory Management — EOQ, Safety Stock, Newsvendor

## Why hold inventory
Three reasons:
1. **Cycle inventory** — order in batches because ordering has a cost (EOQ)
2. **Safety inventory** — buffer against demand/supply variability (Safety Stock)
3. **Pipeline inventory** — material in transit (lead time tied up)

Each has its own formula and each is bad if oversized.

## EOQ — Economic Order Quantity
Trade-off between **ordering cost** (per order) and **holding cost** (per unit per period).

> **EOQ = √(2DS/H)**

- D = annual demand
- S = ordering cost per order
- H = holding cost per unit per year (typically 20-30% of unit cost)

Larger orders → fewer order cycles (lower ordering cost) but more average inventory (higher holding cost).

EOQ minimizes total cost. **Often modified** for:
- Quantity discounts (compute total cost at each break point)
- Storage / capital constraints
- Lead time changes

## Safety Stock
Buffer to protect against demand and lead-time variability. For a target service level (probability of not stocking out):

> **Safety Stock = z × σ_LTD**

- z = safety factor from normal distribution (1.65 for 95%, 1.96 for 97.5%, 2.33 for 99%)
- σ_LTD = standard deviation of demand during lead time

If demand is daily with σ_d and lead time is L days (constant):
> σ_LTD = σ_d × √L

If lead time is also variable:
> σ_LTD = √(L × σ_d² + d² × σ_L²)

**Service level vs cost trade-off:** moving from 95% to 99% service costs disproportionately more inventory. Set service levels by SKU profitability and substitutability.

## Reorder Point
> **Reorder Point = (Avg demand × Lead Time) + Safety Stock**

When inventory hits ROP, place an order of size EOQ.

## Newsvendor (single-period inventory)
For perishable products with one selling window (newspapers, fashion, fresh food, event tickets, or a limited-run promo):

> **Optimal stock level Q*: P(D ≤ Q*) = (Cu)/(Cu + Co)**

- Cu = underage cost (lost margin per unit short) = price − cost
- Co = overage cost (cost per unit unsold) = cost − salvage

If Cu/(Cu+Co) is high (margin-rich, low salvage loss) → stock more.
If Cu/(Cu+Co) is low (low margin, high salvage loss) → stock less.

**Critical fractile** drives the decision: stock to the demand level where probability of selling all is just below this ratio.

## ABC analysis
Classify SKUs by revenue contribution:
- **A items** (top 10-20%, ~80% of revenue) → tight forecast, high service level, frequent review
- **B items** (next 30%, ~15% of revenue) → moderate
- **C items** (long tail, ~5% of revenue) → simple ROP, lower service, periodic review

Don't manage every SKU equally; the C tail eats time without proportional impact.

## PM / supply-chain analogues
- **API rate limits / quotas** = inventory of compute capacity
- **Cache size** = inventory trade-off between storage cost and miss penalty
- **Pre-warmed worker pools** = safety capacity for traffic spikes

## Bullwhip Effect
Small demand changes at the customer end amplify upstream — retailer +10% → distributor +20% → manufacturer +40% → supplier +80%. Causes:
- Order batching
- Price promotions creating forward-buying
- Information lag between echelons
- Local optimization

Mitigations: shared point-of-sale data, EDLP pricing, smaller more frequent orders, vendor-managed inventory.

## Common errors
- Setting service levels uniformly across SKUs (use ABC tiering)
- Ignoring lead-time variability (often bigger driver than demand variability)
- Treating EOQ as static — re-run when demand or costs change materially
- Not accounting for storage / cash constraints (EOQ may be infeasible)
- Ignoring obsolescence in slow-moving SKUs (effective holding cost is much higher)
