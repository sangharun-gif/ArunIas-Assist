# Platforms vs Pipelines

## Core distinction
- **Pipeline** business: linear value chain — design → produce → sell. Example: a knife company.
- **Platform** business: orchestrates value-creating interactions between two or more sides. The platform doesn't make the product; it makes the *exchange* possible. Examples: App Store, Airbnb, eBay, YouTube.

A platform's competitive strategy is fundamentally different from a pipeline's because **value is created by participants, not the platform itself**.

## Why platforms beat pipelines
1. **Asset-light scaling** — no inventory, no manufacturing
2. **Network effects** at the cross-side
3. **Better matching** — platform learns which producer serves which consumer best
4. **Complementor innovation** — third parties build features faster than any one firm could

## When NOT to platform
- **Production economics dominate value** (cost-of-goods is most of the price; customers want a polished, integrated product). Apple iPhone is a managed pipeline, not an open platform.
- **Quality must be tightly controlled** (medical, financial)
- **No real cross-side value** — if Side B doesn't actually need Side A, it's just two pipelines

## Platform design choices
1. **Open vs closed** — who can join each side, on what terms?
2. **Pricing structure** — which side subsidizes which? (Often: subsidize the side with the more elastic demand and the more network value, charge the side that gets more value or has less elastic demand. Free for buyers, fee for sellers in marketplaces.)
3. **Governance** — rules, ratings, dispute resolution, content moderation
4. **Curation** — algorithmic match-making, search ranking, featured placements

## The chicken-and-egg
Platforms must solve the cold-start (see network-effects.md). Common moves:
- **Single-side subsidy** (Uber paid drivers)
- **Marquee user** (PayPal paying eBay sellers)
- **Pre-launch hustle** (Airbnb manually photographing first hosts)
- **Seed with data** (Yelp imported reviews)

## Pipeline-to-platform transformations
A successful pipeline can platform-ize by opening complementary sides:
- Amazon (retailer) → Marketplace (third-party sellers)
- Apple (computer maker) → App Store
- Salesforce (CRM) → AppExchange

Risks: cannibalizing your pipeline; losing customer relationship to complementors; opening the door to disintermediation.

## PM platform-thinking
For SaaS platforms ask:
- Who are the sides? (Buyer, builder, integrator, end-user)
- What's the unit of exchange?
- Which side is the bottleneck?
- What's the pricing logic per side?
- What's the governance model?
- How do we prevent multi-homing / disintermediation?

## Common failure modes
1. **Built a product, called it a platform** — no third-party value creation = pipeline.
2. **Open too early** — quality collapses, brand suffers.
3. **Open too late** — competitors with platforms outpace you on innovation.
4. **Wrong subsidy side** — running negative unit economics on the wrong side.
5. **Disintermediation** — users transact off-platform once they've matched.
