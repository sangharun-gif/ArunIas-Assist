---
name: Procurement Strategy & Category Management
version: 1.0.0
description: USE THIS SKILL when the user asks about procurement, purchasing, sourcing, spend analysis, category management, supplier evaluation, supplier selection, Kraljic matrix, strategic sourcing, competitive bidding, RFP/RFQ, supplier scorecard, procurement savings, make-vs-buy, contract negotiation, vendor management, or supplier consolidation. Also trigger for "spend under management," "tail spend," "maverick spend," or any discussion of buying goods and services more effectively.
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
# Procurement Strategy & Category Management

## Required Inputs

| Input | Description | Required? |
|-------|-------------|-----------|
| Spend data | 12-24 months of AP/purchasing data by vendor, category, BU | Yes |
| Category scope | Which categories to analyze (direct, indirect, or both) | Yes |
| Current supplier base | Key suppliers, contract terms, performance data | Yes |
| Business context | Industry, company size, strategic priorities | Yes |
| Procurement organization | Team size, skills, reporting structure | Recommended |
| Existing contracts | Terms, expiration dates, volume commitments | Recommended |
| Market intelligence | Commodity indices, market trends, supplier landscape | Recommended |
| Stakeholder requirements | Internal customer needs, specifications, service levels | Recommended |

## Execution Steps

### Step 1: Spend Analysis and Cleansing

**Spend Data Processing:**
1. Extract AP data: vendor name, amount, date, GL code, cost center, PO/non-PO
2. Cleanse vendor names (normalize duplicates, subsidiaries, DBAs)
3. Classify into spend categories (use UNSPSC or internal taxonomy)
4. Flag data quality issues for remediation

**Spend Cube Dimensions:**
- **What:** Category / sub-category / item
- **Who:** Supplier / parent company
- **Where:** Business unit / location / cost center
- **How:** PO vs. non-PO (maverick spend), contract vs. spot

**Key Spend Metrics:**

| Metric | Value | Benchmark | Interpretation |
|--------|-------|-----------|---------------|
| Total addressable spend | $[X] | | Total spend that procurement can influence |
| Spend under management | [X]% | 70-85% | % covered by contracts/strategic sourcing |
| Maverick spend | [X]% | < 10% | % purchased outside approved channels |
| Tail spend (< $50K/vendor) | [X]% | 15-25% | Often 80% of vendors but < 20% of spend |
| Supplier concentration (top 10) | [X]% | | Risk indicator |
| Contract coverage | [X]% | > 80% | % of spend under negotiated contracts |
| Number of active suppliers | [X] | | Consolidation opportunity indicator |

### Step 2: Kraljic Matrix Classification

Classify each spend category on two dimensions:

**Supply Risk (Y-axis):**
- Number of qualified suppliers available
- Switching costs and barriers
- Supplier market concentration
- Technical complexity / specification uniqueness
- Regulatory / compliance requirements

**Profit Impact (X-axis):**
- Total annual spend in category
- Impact on product quality / differentiation
- Impact on business growth / operations
- Percentage of total cost structure

**Kraljic Matrix — Category Strategies:**

| Quadrant | Supply Risk | Profit Impact | Strategy | Tactics |
|----------|-----------|---------------|----------|---------|
| **Strategic** | High | High | Partnership & joint value creation | Long-term contracts; joint development; risk sharing; executive relationships; total value focus |
| **Leverage** | Low | High | Maximize commercial advantage | Competitive bidding; volume bundling; global sourcing; aggressive negotiation; multi-source |
| **Bottleneck** | High | Low | Secure supply & reduce risk | Secure safety stock; develop alternatives; long-term agreements; supplier development |
| **Routine** | Low | Low | Simplify & automate | P-cards; catalogs; e-procurement; consolidate suppliers; reduce transaction costs |

For each category, assign the quadrant and document the rationale.

### Step 3: Sourcing Strategy per Category

For each category (or top categories by spend), define:

**Sourcing Strategy Options:**

| Strategy | When to Use | Expected Savings | Effort |
|----------|------------|-----------------|--------|
| **Competitive bid (RFP/RFQ)** | Leverage categories; clear specifications; multiple suppliers | 5-15% | Medium |
| **Negotiation** | Strategic categories; limited alternatives; relationship-dependent | 3-8% | Medium-High |
| **Partnership / alliance** | Strategic categories; innovation-driven; high switching cost | 2-5% + innovation value | High |
| **Spot buy** | One-time needs; volatile commodity markets | Market-dependent | Low |
| **Consortium / GPO** | Routine categories; fragmented internal spend | 10-25% | Low-Medium |
| **Reverse auction** | Leverage categories; commodity items; many qualified suppliers | 10-20% | Medium |
| **Insource / make** | Bottleneck with no alternative; core competency | Variable | High |

**Category Strategy Card (complete for each major category):**

| Field | Detail |
|-------|--------|
| Category name | |
| Annual spend | |
| Kraljic quadrant | |
| Current # suppliers | |
| Target # suppliers | |
| Sourcing strategy | |
| Key negotiation levers | |
| Savings target ($) | |
| Savings target (%) | |
| Contract term (target) | |
| Timeline | |
| Category owner | |

### Step 4: Supplier Evaluation Scorecard

**Weighted Scoring Model:**

| Criteria | Weight (%) | Scoring Scale (1-5) | Score | Weighted Score |
|----------|-----------|---------------------|-------|---------------|
| **Price / TCO** | [20-30%] | 1=Highest cost, 5=Lowest TCO | | |
| **Quality** | [15-25%] | 1=Frequent defects, 5=Zero-defect track record | | |
| **Delivery reliability** | [10-20%] | 1=<80% OTD, 5=>98% OTD | | |
| **Technical capability** | [10-15%] | 1=Basic, 5=Industry-leading innovation | | |
| **Financial stability** | [5-10%] | 1=Distressed, 5=Investment grade | | |
| **Responsiveness** | [5-10%] | 1=Slow/unresponsive, 5=Proactive partner | | |
| **Risk profile** | [5-10%] | 1=Single facility/geography, 5=Diversified, BCP tested | | |
| **Sustainability / ESG** | [5-10%] | 1=No program, 5=Industry leader, certified | | |
| **Total** | **100%** | | | **[Sum]** |

**Score Interpretation:**
- 4.0-5.0: Preferred supplier — grow relationship
- 3.0-3.9: Approved supplier — maintain, develop where gaps exist
- 2.0-2.9: Conditional supplier — improvement plan required within 90 days
- 1.0-1.9: Exit — transition spend to alternative supplier

**Supplier Risk Assessment Flags:**
- Single-source dependency (no qualified alternative)
- Supplier revenue concentration (client > 30% of supplier revenue = dependency risk)
- Geographic risk (conflict zones, natural disaster exposure, trade policy volatility)
- Financial distress signals (payment term requests, leadership turnover, credit downgrades)
- Cybersecurity / data privacy posture (for IT and services suppliers)

### Step 5: Savings Identification and Quantification

Categorize savings into 5 levers:

| Savings Lever | Description | Typical Range | Sustainability |
|--------------|-------------|---------------|---------------|
| **Price reduction** | Lower unit price through negotiation, competition, or volume | 3-15% | Medium — erodes over time |
| **Demand reduction** | Reduce consumption or eliminate unnecessary purchases | 5-20% | High — if sustained by policy |
| **Specification change** | Modify specs to allow broader sourcing or lower-cost alternatives | 5-25% | High — locked into design |
| **Process improvement** | Reduce procurement process costs (automation, consolidation) | 10-30% of process cost | High — systemic |
| **Supply chain restructure** | Change delivery model, terms, inventory ownership | 3-10% | High — structural |

**Savings Tracking Framework:**

| # | Category | Lever | Initiative | Gross Savings ($) | Implementation Cost ($) | Net Savings ($) | Confidence (%) | Risk-Adjusted Savings ($) | Timeline | Owner |
|---|----------|-------|-----------|-------------------|------------------------|----------------|---------------|--------------------------|----------|-------|
| 1 | | | | | | | | | | |
| 2 | | | | | | | | | | |

**Confidence levels:**
- 90-100%: Contracted — signed agreement in place
- 70-89%: Negotiated — terms agreed, contract pending
- 40-69%: Identified — opportunity validated, sourcing in progress
- 10-39%: Pipeline — conceptual, requires further analysis

**Critical Distinction:**
- **Cost reduction:** Actual decrease in spend vs. prior period for same volume
- **Cost avoidance:** Prevented a price increase (real but harder to prove)
- **Cost deferral:** Delayed spending to a future period (not a true saving)

Report all three but keep them in separate lines. Never mix avoidance with reduction.

### Step 6: Category Management Plan

For each strategic and leverage category, build a 12-month plan:

| Month | Activity | Milestone |
|-------|----------|-----------|
| 1-2 | Spend analysis; market research; stakeholder interviews | Category profile complete |
| 2-3 | Supply market analysis; supplier shortlisting | Market assessment complete |
| 3-4 | Develop sourcing strategy; prepare RFP/RFQ | Strategy approved by steering committee |
| 4-6 | Execute sourcing event; evaluate responses | Shortlist finalized |
| 6-7 | Negotiate with finalists; conduct site visits if needed | Best-and-final offers received |
| 7-8 | Select supplier(s); finalize contracts | Contracts signed |
| 8-9 | Transition / onboard new suppliers | Go-live |
| 9-12 | Monitor performance; capture savings; adjust | Savings validated and reported |

### Step 7: Procurement Organization Assessment

Evaluate procurement capability:

| Capability | Current State | Target State | Gap |
|-----------|--------------|-------------|-----|
| Strategic vs. tactical time split | [X]% strategic | 60%+ strategic | |
| Category management coverage | [X] categories managed | All top-20 categories | |
| Spend visibility | [X]% classified | > 95% classified | |
| Contract management | [Manual/Basic/Advanced] | Automated CLM | |
| Supplier performance management | [Ad hoc/Structured] | Quarterly scorecards | |
| Market intelligence | [None/Basic/Advanced] | Continuous monitoring | |
| E-procurement / P2P automation | [X]% adoption | > 80% adoption | |
| Team skills | [Tactical buyers/Category managers] | Certified professionals | |

## Output Template

```markdown
# Procurement Strategy Assessment: [Company / Business Unit]

**Client:** [Name]
**Date:** [Date]
**Scope:** [Direct / Indirect / Full spend]
**Total Addressable Spend:** $[X]M

---

## 1. Executive Summary

[2-3 paragraphs: spend profile, key findings, total savings opportunity]

**Total Identified Savings:** $[X]M ([X]% of addressable spend)
**Risk-Adjusted Savings:** $[X]M
**Implementation Investment:** $[X]M
**Net Value (Year 1):** $[X]M

---

## 2. Spend Profile

### Spend by Category (Top 10)

| Rank | Category | Annual Spend ($M) | % of Total | # Suppliers | Kraljic Quadrant |
|------|----------|------------------|-----------|-------------|-----------------|
| 1 | | | | | |
| 2 | | | | | |
| ... | | | | | |
| | **Other** | | | | |
| | **Total** | **$[X]** | **100%** | **[X]** | |

### Spend Health Metrics

| Metric | Current | Target | Gap |
|--------|---------|--------|-----|
| Spend under management | [X]% | [X]% | |
| Maverick spend | [X]% | < 10% | |
| Contract coverage | [X]% | > 80% | |
| Tail spend | [X]% | < 20% | |
| Active suppliers | [X] | [X] | |

---

## 3. Kraljic Matrix Classification

### Strategic Categories (High Risk / High Impact)
| Category | Spend ($M) | Strategy | Key Actions |
|----------|-----------|----------|-------------|
| | | Partnership | |

### Leverage Categories (Low Risk / High Impact)
| Category | Spend ($M) | Strategy | Expected Savings |
|----------|-----------|----------|-----------------|
| | | Competitive bid | |

### Bottleneck Categories (High Risk / Low Impact)
| Category | Spend ($M) | Strategy | Risk Mitigation |
|----------|-----------|----------|----------------|
| | | Secure supply | |

### Routine Categories (Low Risk / Low Impact)
| Category | Spend ($M) | Strategy | Efficiency Gains |
|----------|-----------|----------|-----------------|
| | | Automate | |

---

## 4. Savings Opportunity

### By Lever

| Savings Lever | Gross Savings ($M) | Confidence-Weighted ($M) | % of Spend |
|--------------|-------------------|-------------------------|-----------|
| Price reduction | | | |
| Demand reduction | | | |
| Specification change | | | |
| Process improvement | | | |
| Supply chain restructure | | | |
| **Total** | **$[X]** | **$[X]** | **[X]%** |

### By Category (Top Opportunities)

| # | Category | Initiative | Savings ($M/yr) | Confidence | Timeline | Owner |
|---|----------|-----------|-----------------|------------|----------|-------|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

---

## 5. Supplier Assessment Summary

### Current Supplier Portfolio

| Metric | Value | Concern? |
|--------|-------|----------|
| Total active suppliers | [X] | |
| Top 10 suppliers (% of spend) | [X]% | |
| Single-sourced categories | [X] | |
| Suppliers in high-risk geographies | [X] | |
| Suppliers with declining financial health | [X] | |

### Top Supplier Scorecards

| Supplier | Spend ($M) | Quality | Delivery | Price | Risk | Overall (1-5) | Action |
|----------|-----------|---------|----------|-------|------|---------------|--------|
| [Supplier 1] | | | | | | | |
| [Supplier 2] | | | | | | | |

---

## 6. Category Management Plans

### [Category 1]: [Name]

| Element | Detail |
|---------|--------|
| Annual spend | $[X]M |
| Kraljic quadrant | [Strategic/Leverage/Bottleneck/Routine] |
| Sourcing strategy | |
| Target savings | $[X]M ([X]%) |
| Key actions | 1. [Action] 2. [Action] 3. [Action] |
| Timeline | [Start] — [End] |
| Owner | |

[Repeat for each priority category]

---

## 7. Supplier Risk Assessment

| Supplier / Category | Risk Factor | Severity | Likelihood | Mitigation |
|--------------------|------------|----------|-----------|------------|
| | Single source | H/M/L | H/M/L | |
| | Geographic concentration | | | |
| | Financial distress | | | |

---

## 8. Implementation Roadmap

### Phase 1: Quick Wins (0-3 Months)
| # | Initiative | Savings ($M) | Action |
|---|-----------|-------------|--------|
| 1 | | | |

### Phase 2: Strategic Sourcing (3-9 Months)
| # | Initiative | Savings ($M) | Action |
|---|-----------|-------------|--------|
| 1 | | | |

### Phase 3: Structural Improvements (9-18 Months)
| # | Initiative | Savings ($M) | Action |
|---|-----------|-------------|--------|
| 1 | | | |

---

## 9. Recommended Next Steps

1. [Immediate action with owner and deadline]
2. [Second action]
3. [Third action]
```

## Quality Checks

- [ ] Spend data is cleansed — vendor duplicates resolved, categories properly assigned
- [ ] Every category in the Kraljic matrix has a rationale for its placement, not just a label
- [ ] Savings are split clearly: cost reduction vs. cost avoidance vs. cost deferral — never mixed
- [ ] Savings have confidence weightings; risk-adjusted total is presented alongside gross
- [ ] Supplier scorecard weights sum to 100% and reflect the specific category context
- [ ] Single-source risks are explicitly identified with mitigation plans
- [ ] Category management plans have specific timelines, not generic "improve sourcing"
- [ ] Tail spend is addressed — either consolidation plan or explicit decision to deprioritize
- [ ] Implementation costs are included — savings are net, not gross only
- [ ] Savings timeline distinguishes between run-rate and in-year (partial year) impact
- [ ] Procurement organization capability gaps are identified with specific development actions
- [ ] No savings initiative lacks an owner and deadline
