---
name: territory-planning
version: 1.0.0
description: GIS-informed franchise territory planning parameterized by {product_type}, {business_model}, and {territory_scope}. Designs franchise territories using demand signal proxies appropriate to any sector: business density and firmographics for SaaS, foot traffic and household income for retail, patient population for healthcare, school density for education, population demographics for fitness, and customer density for service businesses. Use when designing franchise territories, mapping market density, analyzing territory viability, planning franchise expansion sequencing, calculating minimum viable territories, assessing cannibalization risk, or building territory scorecards for any product type or business model.
sfia_categories:
  - strategy
  - management
  - governance
sfia_levels:
  - 5
  - 6
acm_knowledge_areas:
  - SP
  - SE
  - CS
acm_bloom_level: evaluate
sre_practices:
  - capacity-planning
  - error-budgets
  - postmortem-culture
sources:
  - sfia8
  - acm-cs2023
  - google-sre
  - incident-io
---
# Territory Planning for Franchise Networks

## Core Variables

Identify these before execution:

| Variable | Examples | Impact on Analysis |
|---|---|---|
| `{product_type}` | software, food, education, healthcare, fitness, home services | Determines demand signal layers and data sources |
| `{business_model}` | SaaS, physical_retail, service, hybrid | Determines territory unit selection and scoring weights |
| `{territory_scope}` | local, national, international | Determines geographic units and regulatory complexity |

## Required Inputs

- **Product**: Target customer segments and value proposition.
- **Geography**: Target countries/regions for territory mapping.
- **Minimum Viable Territory**: Revenue threshold a territory must support.
- **Current Footprint**: Existing customers or company-owned territories (if any).
- **Business Model**: How the product/service is delivered (determines territory unit).
- **Revenue Model**: Pricing structure and average revenue per customer/unit.

## Execution Steps

### 1. Market Data Assembly

Gather data per geographic unit (ZIP code, county, metro area, or equivalent).
Select demand signal layers based on `{product_type}`:

**Universal Layers (all product types)**

| Data Layer | US Source | International Source | Purpose |
|---|---|---|---|
| Population density | Census Bureau (ACS) | National census data | Base demand proxy |
| Household income | Census Bureau (ACS) | National statistics | Purchasing power |
| Business establishment count | Census County Business Patterns | National business registries | Commercial density |
| Competitor presence | CRM data, market intelligence | Local market research | Whitespace identification |
| Growth trajectory | Census, BLS, permit data | National statistics | Market direction |

**Product-Type-Specific Demand Signal Layers**

| Product Type | Key Demand Signals | Primary Data Sources | Scoring Weight Emphasis |
|---|---|---|---|
| **SaaS / Software** | Target-industry business density, firmographic match (employee count, revenue band, SIC/NAICS codes), technology adoption indicators, IT spending per employee | Census Business Patterns, D&B, industry associations, technology surveys | Industry concentration, tech readiness |
| **Restaurant / Retail** | Population density, foot traffic patterns, household income, daytime population, drive-time accessibility, commercial real estate availability | Census, Placer.ai / SafeGraph, CoStar, state liquor/health dept | Traffic, income, site availability |
| **Healthcare** | Patient population by condition prevalence, insurance coverage rates, provider-to-population ratio, aging demographics, referral network density | CMS, state health dept, Census, CDC BRFSS, insurance carrier data | Patient volume, payer mix |
| **Education** | School count by segment (K-12, higher ed, private, charter), student enrollment, per-pupil expenditure, technology adoption, district boundaries | NCES, state DOE, E-Rate data, UNESCO (intl) | School density, spending |
| **Fitness / Wellness** | Population 18-54 density, disposable income, gym/studio penetration rate, health-consciousness indices, commute patterns | Census, IHRSA, BLS Consumer Expenditure, health surveys | Demographics, penetration |
| **Home / Professional Services** | Owner-occupied housing density, home age/value, household income, seasonal weather patterns, local licensing requirements | Census, Zillow/Redfin data, state licensing boards, weather data | Housing stock, income |

### 2. Territory Design Methodology

**Step A: Define the Territory Unit**

Select the base geographic unit based on `{business_model}`:

| Unit | Pros | Cons | Best For |
|---|---|---|---|
| ZIP code / postal code | Granular, data-rich, familiar | May be too small as standalone | Dense urban; combine 5-15 per territory |
| County / parish | Consistent size, census-aligned | May not align with buying patterns | Retail, service, healthcare in suburban/rural |
| Metropolitan Statistical Area (MSA) | Matches economic reality | Too large for single franchisee | SaaS, large-market franchises |
| Custom polygon (drive-time radius) | Optimized for customer accessibility | Complex to define and communicate | Service businesses with travel component |
| Administrative boundary (district, municipality) | Aligns with local procurement/regulation | Varies in size and data availability | Education, healthcare, government-facing |
| State / province | Simple, clear boundaries | Too large (needs subdivision) | Master franchise or area development |

**Business-model selection guidance:**
- **SaaS**: MSA or state (sales territory, less geography-dependent).
- **Physical retail**: ZIP clusters or county (site-specific, traffic-dependent).
- **Service**: Drive-time radius or county (operator must physically reach customers).
- **Hybrid**: Layer the relevant models above.

**Step B: Territory Scoring Model**

Score each potential territory on weighted criteria. Adjust weights by `{product_type}`:

| Criterion | Default Weight | Scoring Method | Adjust For |
|---|---|---|---|
| Target customer density | 25% | Count of addressable customers in territory | All types: primary demand signal |
| Purchasing power / willingness to pay | 15% | Income, spending, or budget proxy above/below median | Retail: increase; SaaS: decrease |
| Market readiness / adoption indicators | 10% | Composite readiness score (tech adoption, behavior) | SaaS: increase; retail: decrease |
| Competitive saturation | 15% | Inverse of competitor penetration | All types: maintain |
| Growth trajectory | 10% | 5-year CAGR of key demand signals | All types: maintain |
| Accessibility / coverage feasibility | 10% | Drive-time analysis or digital reachability | Service: increase; SaaS: decrease |
| Regulatory / licensing favorability | 5% | Ease of entry, licensing requirements | Healthcare: increase significantly |
| Strategic clustering value | 10% | Adjacency to existing territories, network effects | All types: increases over time |

**Step C: Minimum Viable Territory (MVT) Calculation**

Work backward from franchisee economics using generic terms:

```
Required Franchisee Revenue (Year 3)
÷ Average Revenue Per Customer/Unit
= Required Active Customers at Year 3

Required Active Customers
÷ Target Penetration Rate (Year 3)
= Minimum Addressable Customers in Territory

Minimum Addressable Customers
+ Buffer (20-30%) for churn and conversion variability
= Minimum Viable Territory (in customer/unit count)
```

Translate to geographic terms:

| Business Model | MVT Expressed As | Example |
|---|---|---|
| SaaS | # target businesses in territory | 500 mid-market companies |
| Retail | Population within drive-time radius | 50,000 households in 10-min drive |
| Service | # target properties/clients in territory | 8,000 owner-occupied homes |
| Healthcare | Patient population by condition | 25,000 adults 50+ with condition |
| Education | # target institutions in territory | 200 K-12 schools |
| Fitness | Population 18-54 within drive radius | 30,000 adults in 15-min drive |

**Step D: Territory Boundary Drawing**

Rules for drawing boundaries:

1. **Complete coverage**: Every addressable customer belongs to exactly one
   territory. No gaps, no overlaps.
2. **Decision-unit integrity**: Never split a natural buying unit across
   territories (e.g., school district for education, hospital system for
   healthcare, corporate HQ for SaaS enterprise sales).
3. **Geographic contiguity**: Territories must be physically contiguous (no
   islands or exclaves).
4. **Accessibility constraint**: No customer in the territory should exceed
   the maximum practical reach from the franchisee's base. Typical maximums:
   - Physical retail/fitness: 15-20 minute drive time
   - Service businesses: 45-60 minute drive time
   - SaaS/remote: metro area or state boundary
5. **Balanced potential**: Territories should have comparable revenue potential
   (within 20% of median), not equal geographic size.
6. **Clear boundaries**: Prefer administrative borders, highways, rivers, and
   other easily communicated landmarks for clarity and enforceability.

### 3. Cannibalization and Adjacency Analysis

Assess territory interactions based on `{product_type}`:

- **Cannibalization risk**: If territories share a metropolitan area or
  overlapping customer draw, model the risk that franchisees compete for the
  same customers. Mitigation: use hard boundaries (administrative borders,
  highways) with defined no-solicit buffer zones.
- **Network effects**: Adjacent territories with high adoption may create
  cross-territory value (referral networks, shared brand awareness, regional
  purchasing leverage). Map potential cluster territories.
- **Cross-boundary customers**: Some customer relationships naturally cross
  geographic boundaries (multi-location businesses for SaaS, hospital systems
  for healthcare, athletic conferences for education, commuter patterns for
  retail). Define lead routing and revenue-sharing rules for cross-territory
  activity.

### 4. Expansion Sequencing Strategy

Prioritize territory rollout in four phases:

**Phase 1 — Proof of Concept (6-12 months)**
- 3-5 territories in markets with highest score AND closest to franchisor HQ.
- Criteria: high target customer density, strong purchasing power, low
  competition, franchisor can provide hands-on support.
- Purpose: validate unit economics, refine playbooks, build case studies.

**Phase 2 — Regional Clusters (12-24 months)**
- 10-20 territories expanding outward from Phase 1 successes.
- Build regional density for brand recognition and shared marketing.
- Introduce first multi-unit operators (franchisees taking 2-3 territories).
- Criteria: contiguous to Phase 1, strong territory scores, available franchisees.

**Phase 3 — National Coverage (24-48 months)**
- Fill remaining high-scoring territories across the country.
- Area development agreements for multi-territory commitments.
- Begin secondary markets (lower density, but viable with proven model).
- Criteria: MVT threshold met, regulatory clearance, operational playbook proven.

**Phase 4 — International Expansion (36+ months)**
- Master franchise agreements for priority countries.
- Country selection framework: market size x regulatory friendliness x IP
  protection x cultural fit.
- Adapt territory design to local market structure, data availability, and
  administrative boundaries.

### 5. Territory Protection and Rights

Define the franchise agreement's territorial provisions:

| Provision | Recommended Position | Rationale |
|---|---|---|
| Exclusive territory | Yes — defined boundaries | Franchisee must invest locally; needs protection |
| Protected against company-owned | Yes — no franchisor direct sales in territory | Builds franchisee confidence |
| Performance requirements | Minimum customers acquired/revenue per year | Prevents territory squatting |
| Right of first refusal | Adjacent territories | Rewards successful franchisees |
| Digital / inbound leads | Leads within territory routed to franchisee | Customers searching online reach local operator |
| National / enterprise accounts | Franchisor-handled, franchisee compensated for territory | Large accounts may span multiple territories |
| Territory modification | Only with consent or for cause (underperformance) | Stability for franchisee investment |
| Channel conflict resolution | Defined escalation and arbitration process | Handles cross-boundary disputes |

## Output Template

```markdown
## Territory Plan: [Business Name] Franchise

### Engagement Parameters
| Variable | Value |
|---|---|
| Product Type | {product_type} |
| Business Model | {business_model} |
| Territory Scope | {territory_scope} |

### Market Overview
[Total addressable customers by segment, geographic distribution,
key demand signals used]

### Territory Design
- Territory unit: [ZIP cluster / County / MSA / Custom / etc.]
- Minimum viable territory: [X customers / X population / X businesses]
- Total territories identified: [N]
- Phase 1 territories: [List with scores]

### Territory Map
[Description of territory boundaries — reference GIS output if available]

### Territory Scorecard
| Territory ID | Region | Target Customers | Demand Score | Competition | Overall Score | Phase | Status |
|---|---|---|---|---|---|---|---|
| T001 | [Region] | X | X/100 | Low/Med/High | X/100 | 1 | Available |

### Expansion Sequence
[Phase 1-4 timeline with territory count targets and criteria per phase]

### Territory Economics
[MVT calculation with sensitivity analysis showing impact of
penetration rate and revenue-per-customer assumptions]

### Cannibalization Assessment
[Adjacent territory interaction analysis, cross-boundary rules]

### Protection Framework
[Territory rights, performance requirements, dispute resolution summary]
```

## Quality Checks

- Territory design uses data-driven scoring with demand signals appropriate to `{product_type}`.
- Every territory meets the Minimum Viable Territory threshold.
- No natural buying/decision unit is split across territories.
- Cannibalization analysis completed for adjacent and urban territories.
- Expansion sequencing is phased with clear, measurable criteria per phase.
- Territory protection provisions are specific and enforceable.
- Cross-boundary customer rules are defined for the relevant `{product_type}`.
- MVT calculation uses generic formula (revenue / revenue-per-customer / penetration + buffer).
- International expansion addresses local market structure and data source differences.
- Scoring weights are adjusted for the specific `{product_type}` and `{business_model}`.
