---
name: franchise-feasibility
version: 1.0.0
description: Generic franchise feasibility model comparison engine. Evaluates franchise vs. license vs. dealer vs. white-label vs. direct models for any business type. Parameterized by {business_model}, {revenue_model}, and {product_type}. Use when assessing whether a business should franchise, comparing distribution models, or building a franchise business case for SaaS, retail, service, or hybrid businesses.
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
# Franchise Feasibility

## Core Variables

This skill is parameterized. Identify these before execution:

| Variable | Examples | Impact on Analysis |
|---|---|---|
| `{business_model}` | SaaS, physical retail, service, hybrid | Determines replicability tests and control requirements |
| `{product_type}` | software, food, education, healthcare, fitness | Determines sector-specific viability factors |
| `{revenue_model}` | subscription, transaction, licensing, retail | Determines economic modeling approach |
| `{territory_scope}` | local, national, international | Determines regulatory and structural complexity |

## Required Inputs

- **Business**: Description, current operations, revenue model, unit economics.
- **Current Distribution**: How the product/service is delivered today.
- **Market Position**: Current footprint, revenue, growth rate.
- **Expansion Ambition**: Geographic/segment targets and timeline.

## Execution Steps

### 1. Distribution Model Comparison

Evaluate models side-by-side, weighted by `{business_model}`:

| Dimension | Direct / Company-Owned | Franchise | License | White-Label | Dealer / Reseller |
|---|---|---|---|---|---|
| Brand control | Full | High (standards) | Medium (guidelines) | Low (their brand) | Medium |
| Revenue model | 100% retained | Royalty (% or flat) | License fee | Fee + rev share | Margin/commission |
| Capital to scale | High | Low (franchisees invest) | Low | Low | Low |
| Quality control | Direct | Standardized playbook | Contractual | Limited | Contractual |
| Speed to new markets | Slow | Medium | Medium-Fast | Fast | Fast |
| Customer relationship | Company owns | Franchisee owns locally | Licensee owns | Partner owns | Shared |
| Regulatory navigation | Must learn each market | Franchisees know local | Licensee handles | Partner handles | Partner handles |
| Exit / termination risk | Low (own employees) | Medium (franchise law) | Low-Medium | Low | Low |

**Business-model-specific weighting:**

- **SaaS**: Weight brand control lower (product is the brand), weight data control and
  platform architecture higher.
- **Physical retail**: Weight location control, supply chain, and physical standards higher.
- **Service**: Weight talent quality, service delivery consistency, and training higher.
- **Hybrid**: Apply weights from both applicable models.

### 2. Franchise Viability Tests

Four universal tests, with `{business_model}`-specific criteria:

**Replicability Test**
- Can the core value delivery be standardized into teachable processes?
- Can a non-founder operator achieve 80%+ of founder-led quality?
- Has the model been proven in at least 2-3 company-owned units/instances?
- SaaS: Can sales, implementation, and L1 support be playbooked?
- Retail: Can food/product quality be maintained through SOPs?
- Service: Can service delivery be consistent across operators?

**Economics Test**
- Does the unit P&L support both franchisee profit AND franchisor royalty?
- Franchisee cash-on-cash return > 20% by Year 3?
- Franchisee breakeven within 12-18 months?
- Franchisor reaches system-level profitability within 3-5 years?
- SaaS: Does per-territory MRR/ARR sustain after royalty?
- Retail: Does ticket average × traffic support rent + COGS + royalty?
- Service: Do billable hours support staff costs + royalty?

**Value-Add Test**
- Does local franchise presence genuinely improve outcomes vs. centralized delivery?
- Do customers in the `{product_type}` sector prefer local relationships?
- Does the sector's buying process favor local operators?
- Is there a defensible local knowledge advantage (regulations, relationships, culture)?

**Control Test**
- Can the franchisor enforce quality standards at scale?
- Can brand integrity be maintained across independent operators?
- Are termination and non-compete provisions enforceable in target jurisdictions?
- SaaS: Can platform access and data be controlled technically?
- Retail: Can supply chain and ingredient/product sourcing be controlled?
- Service: Can service protocols and outcomes be audited?

### 3. Sector-Specific Franchise Considerations

Address factors unique to `{product_type}`:

| Factor | SaaS / Software | Physical Retail | Professional Service | Healthcare | Education |
|---|---|---|---|---|---|
| Primary asset | Platform IP | Brand + location | Methodology + talent | Protocols + licenses | Curriculum + certification |
| Key risk | Platform dependency | Real estate + food safety | Talent retention | Regulatory + liability | Accreditation + outcomes |
| Franchisee profile | Sales/tech operator | Owner-operator | Licensed professional | Clinician or investor | Educator or investor |
| Regulatory intensity | Data privacy | Health/safety, labor | Professional licensing | Heavy (FDA, CMS, state) | Accreditation bodies |
| Unit economics driver | CAC + churn | Traffic + ticket avg | Utilization rate | Patient volume | Enrollment |
| Typical royalty range | 5-15% of revenue | 4-8% of gross sales | 6-10% of revenue | 5-8% of revenue | 6-12% of revenue |

### 4. Recommendation Framework

Score each model (1-5) with weights adjusted for `{business_model}`:

| Criteria | Default Weight | Score: Direct | Score: Franchise | Score: License | Score: White-Label | Score: Dealer |
|---|---|---|---|---|---|---|
| Speed to scale target | 20% | | | | | |
| Revenue retention | 15% | | | | | |
| Quality consistency | 15% | | | | | |
| Capital efficiency | 15% | | | | | |
| Brand integrity | 10% | | | | | |
| Regulatory navigation | 10% | | | | | |
| Partner/franchisee economics | 10% | | | | | |
| Control & enforceability | 5% | | | | | |
| **Weighted Total** | **100%** | | | | | |

## Output Template

```markdown
## Franchise Feasibility: [Business Name]

### Engagement Parameters
| Variable | Value |
|---|---|
| Business Model | {business_model} |
| Product Type | {product_type} |
| Revenue Model | {revenue_model} |
| Territory Scope | {territory_scope} |

### Executive Summary
[1-paragraph recommendation with confidence level]

### Model Comparison
[Completed comparison table with rationale per cell]

### Viability Test Results
| Test | Pass/Fail | Evidence | Risk if Fail |
|---|---|---|---|
| Replicability | | | |
| Economics | | | |
| Value-Add | | | |
| Control | | | |

### Recommended Model: [Model]
[Rationale, key assumptions, implementation timeline]

### Key Risks
[Top 3-5 risks with mitigation strategies]

### Next Steps
[Phased action plan: 30/60/90 days]
```

## Quality Checks

- All 4 viability tests explicitly assessed with evidence.
- Sector-specific factors addressed (not generic analysis).
- Financial projections use `{revenue_model}`-appropriate metrics.
- Recommendation is singular with stated confidence level.
- Comparison considers at least 3 distribution models.
