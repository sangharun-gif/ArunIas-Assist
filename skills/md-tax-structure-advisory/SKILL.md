---
name: tax-structure-advisory
version: 1.0.0
description: Tax-efficient entity structuring and holding company design for domestic and international operations. USE THIS SKILL when the user asks about entity structure optimization, holding company location, tax-efficient corporate structures, corporate restructuring, international tax planning, dividend repatriation, withholding tax minimization, M&A tax structuring, group financing, tax attribute preservation, permanent establishment risk, or effective tax rate modeling. Covers C-corp, S-corp, LLC, LP, branch, subsidiary, and holding company structures across jurisdictions.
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
# Tax Structure Advisory

## Required Inputs

- **Entity/Group Description**: Current corporate structure, entity types, and jurisdictions of incorporation and operation.
- **Business Objectives**: Expansion, restructuring, IPO readiness, M&A, or operational efficiency.
- **Revenue Geography**: Where revenue is generated and where customers are located.
- **Key Functions & Assets**: Where management, IP, employees, and tangible assets reside.
- **Target Jurisdictions**: Countries or states under consideration for new entities or migrations.
- **Transaction Context** (if applicable): Nature of deal (M&A, joint venture, spin-off, carve-out).
- **Existing Tax Attributes**: NOLs, tax credits, basis positions, and intercompany balances.
- **Ownership Profile**: Individual, corporate, PE fund, or public shareholders — and their tax residency.

## Execution Steps

### 1. Current Structure Assessment

Map the existing group structure and identify pain points:

| Dimension | Current State | Issue Identified |
|---|---|---|
| Entity types | [C-corp, LLC, etc.] | [Mismatch with objectives?] |
| Jurisdictions | [List] | [High-rate jurisdictions without offsetting benefits?] |
| Intercompany flows | [Dividends, royalties, services, interest] | [Withholding tax leakage?] |
| Functional substance | [Where are people, decisions, assets?] | [Substance gaps?] |
| Tax attributes | [NOLs, credits, basis] | [At risk of expiration or forfeiture?] |
| Effective tax rate | [Current blended ETR] | [Above benchmark for industry?] |

### 2. Entity Structure Options Analysis

Evaluate entity type alternatives against the business objectives:

| Entity Type | Tax Treatment | Liability Protection | Flexibility | Best Suited For |
|---|---|---|---|---|
| C-Corporation | Entity-level tax (21% US federal); dividends taxed again to shareholders | Full | IPO-ready; unlimited shareholders | Operating companies, PE-backed, public companies |
| S-Corporation | Pass-through; single level of tax; limited to US shareholders | Full | Max 100 shareholders; one class of stock | Domestic owner-managed businesses |
| LLC (partnership-taxed) | Pass-through; allocations flexibility; self-employment tax issues | Full | Highly flexible operating agreement | JVs, real estate, multi-owner businesses |
| Limited Partnership | Pass-through; limited partners have no SE tax; GP has unlimited liability | Limited partners only | GP/LP structure | Investment funds, family holding structures |
| Branch / PE | Taxed as extension of foreign parent; no withholding on profit remittance | None (parent liable) | Simple but PE risk | Market entry, construction projects, temporary operations |
| Subsidiary | Separate legal entity; local tax on profits; withholding on distributions | Full | Independent operations | Permanent market presence, regulatory requirements |
| Holding Company | Participation exemption on dividends/gains; treaty access; IP/financing hub | Full | Central cash management | Group structuring, dividend routing, IP holding |

### 3. Jurisdiction Comparison Framework

Compare candidate jurisdictions for holding or operating entities:

| Factor | Jurisdiction A | Jurisdiction B | Jurisdiction C | Jurisdiction D |
|---|---|---|---|---|
| Corporate income tax rate | ___% | ___% | ___% | ___% |
| Participation exemption | Yes/No (conditions) | | | |
| Treaty network breadth | ___ treaties | | | |
| Withholding tax: dividends | ___% (treaty rate) | | | |
| Withholding tax: interest | ___% | | | |
| Withholding tax: royalties | ___% | | | |
| CFC rules applicable? | Yes/No (scope) | | | |
| Substance requirements | [Description] | | | |
| Anti-avoidance (GAAR) | [Scope] | | | |
| IP box / patent box | Yes/No (rate) | | | |
| Group relief / consolidation | Yes/No | | | |
| Capital gains tax on share sales | ___% | | | |
| Thin capitalization rules | [D:E ratio or EBITDA %] | | | |
| Exit tax on migration | Yes/No | | | |
| Time to incorporate | ___ weeks | | | |
| Ongoing compliance cost | $___K/year | | | |

**Key holding company jurisdictions** to evaluate (when applicable):
- **Netherlands**: Participation exemption, wide treaty network, innovation box (9%), fiscal unity.
- **Luxembourg**: Participation exemption, IP regime, SOPARFI structure, wide treaty network.
- **Ireland**: 12.5% rate, IP regime (6.25%), EU membership, knowledge development box.
- **Singapore**: Territorial system, 17% rate, extensive ASEAN treaties, no capital gains tax.
- **UAE**: 0% corporate tax (qualified free zone entities), no withholding taxes, limited treaty network expanding.
- **Switzerland**: Cantonal rates vary (12-14% effective), IP box, principal company regimes.
- **Hong Kong**: Territorial (8.25%/16.5%), no withholding on dividends, no CFC rules.
- **UK**: 25% rate but no withholding on dividends, wide treaty network, patent box (10%).

### 4. Operating Structure Design

Define the functional role of each entity in the group:

| Entity Role | Function | Key Tax Consideration |
|---|---|---|
| **IP Holding Company** | Owns and licenses IP to operating entities | Royalty withholding rates; IP box eligibility; DEMPE substance |
| **Financing Company** | Provides intercompany loans; manages group treasury | Thin cap rules; interest deduction limits; arm's length interest rates |
| **Management / Principal Company** | Employs key decision-makers; bears entrepreneurial risk | Must have genuine substance; risk of PE for other entities |
| **Operating Entities** | Conduct local business operations | Local tax compliance; TP on intercompany charges |
| **Regional Holding Company** | Holds shares in operating subs in a region; dividend conduit | Participation exemption; treaty access for withholding reduction |

For each entity, document the **substance requirements**: number of qualified employees, local board members, local decision-making, physical office, and operating expenditure.

### 5. Dividend Repatriation Planning

Design the cash repatriation path from operating entities to the ultimate parent:

| Flow | From | To | Gross Amount | WHT Rate | Treaty Applied | Net After WHT | Participation Exemption? |
|---|---|---|---|---|---|---|---|
| Operating dividend | OpCo [Country] | HoldCo [Country] | $___M | ___% | [Treaty] | $___M | Yes/No |
| Intermediate dividend | HoldCo [Country] | Parent [Country] | $___M | ___% | [Treaty] | $___M | Yes/No |
| Total repatriation cost | | | | | | | ___% leakage |

**Treaty shopping analysis**: Verify each entity in the dividend chain satisfies:
- Limitation on Benefits (LOB) provisions in US treaties
- EU Parent-Subsidiary Directive conditions (for EU entities)
- Principal Purpose Test (PPT) under MLI Article 7
- Local beneficial ownership requirements

### 6. Effective Tax Rate (ETR) Modeling

Calculate the blended group ETR under each structural scenario:

```
ETR = Total Group Tax / Total Group Pre-Tax Income

Where Total Group Tax =
  Sum for each entity of:
    (Local taxable income x Local statutory rate)
  + Withholding taxes on intercompany flows
  - Foreign tax credits utilized
  - Tax incentives / holidays applied
  + CFC inclusions at parent level (if any)
```

| Scenario | Structure Description | Estimated Group ETR | Annual Tax Savings vs. Current | NPV of Savings (10-year) |
|---|---|---|---|---|
| Current | [As-is structure] | ___% | Baseline | Baseline |
| Option A | [Description] | ___% | $___M | $___M |
| Option B | [Description] | ___% | $___M | $___M |
| Option C | [Description] | ___% | $___M | $___M |

### 7. Anti-Avoidance Risk Assessment

Evaluate each structural recommendation against anti-avoidance frameworks:

| Risk Category | Description | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| **BEPS alignment** | Does the structure align with OECD BEPS Actions 2-6? | Low/Med/High | [Tax adjustment + penalties] | [Ensure substance matches profit allocation] |
| **GAAR exposure** | Could any jurisdiction invoke General Anti-Avoidance Rules? | Low/Med/High | [Structure unwound; tax reassessed] | [Demonstrate commercial rationale beyond tax] |
| **Substance over form** | Would any entity be treated as lacking economic substance? | Low/Med/High | [Look-through; benefits denied] | [Maintain minimum substance in each entity] |
| **Economic substance laws** | Do entities meet local economic substance requirements (Cayman, BVI, Channel Islands, UAE)? | Low/Med/High | [Penalties, strike-off] | [Substance plan per entity] |
| **CFC rules** | Will parent jurisdiction tax passive income of low-tax subsidiaries? | Low/Med/High | [Current inclusion at parent rate] | [Active business exemption; high-tax exclusion] |
| **Permanent establishment** | Could activities in a jurisdiction create an unintended PE? | Low/Med/High | [Unexpected local tax filing + liability] | [Limit authority of local agents; avoid fixed place of business] |
| **Transfer pricing challenge** | Are intercompany transactions priced at arm's length? | Low/Med/High | [Adjustment + double taxation] | [Robust TP documentation; benchmark studies] |

### 8. Permanent Establishment Risk Analysis

For each jurisdiction where the group has activities but no registered entity:

| Factor | Jurisdiction A | Jurisdiction B |
|---|---|---|
| Fixed place of business? | Yes/No — describe | |
| Employees or dependent agents? | ___ people; authority to conclude contracts? | |
| Duration of activities | ___ months | |
| Digital PE risk (under local rules) | Yes/No | |
| Construction PE threshold | ___ months (treaty) | |
| Services PE threshold | ___ days in any 12-month period | |
| **PE risk level** | Low/Med/High | |
| **Recommended action** | [Register / Limit activities / Monitor] | |

### 9. Tax-Efficient M&A Structuring

| Deal Structure | Tax Implications | Best Suited For |
|---|---|---|
| **Asset purchase** | Buyer gets basis step-up; seller faces double tax (entity + shareholder) if C-corp | Buyer-favorable; cherry-pick assets; step-up benefit outweighs premium |
| **Stock purchase** | No basis step-up (unless 338(h)(10) election); seller gets capital gains treatment | Seller-favorable; simpler; contracts/licenses transfer automatically |
| **338(h)(10) election** | Treated as asset purchase for tax, stock purchase for legal; buyer gets step-up | Compromise when buying S-corp or consolidated subsidiary |
| **Tax-free reorganization (A/B/C/D)** | Deferral of gain for both parties; continuity of interest and business enterprise required | Strategic mergers where both parties want deferral |
| **Section 351 contribution** | Tax-free contribution of assets to controlled corporation | New entity formation; restructuring |
| **Spin-off (Section 355)** | Tax-free distribution of subsidiary stock to parent shareholders | Divestiture; unlocking value; regulatory requirements |
| **Cross-border merger** | Inversion rules (Section 7874); check-the-box planning; withholding on deemed distributions | International combinations |

For each transaction, evaluate:
- Step-up benefit (NPV of additional depreciation/amortization deductions)
- Transaction tax cost (gain recognized, transfer taxes, stamp duties)
- Net benefit = Step-up benefit minus Transaction tax cost

### 10. Group Financing Structure

Design intercompany financing to optimize interest deductions:

| Parameter | Rule / Benchmark | Application |
|---|---|---|
| Thin capitalization ratio | Varies by jurisdiction (e.g., 1.5:1 to 3:1 D:E) | Ensure intercompany debt does not exceed safe harbor |
| EBITDA limitation | 30% of EBITDA (ATAD / Section 163(j)) | Calculate maximum deductible interest per entity |
| Arm's length interest rate | Based on credit rating of borrower, not group | Benchmark using loan comparables or bond yields |
| Guarantee fees | 0.5%-2.0% of guaranteed amount (typical range) | Charge if parent guarantees subsidiary debt |
| Cash pooling | Notional or physical; arm's length deposit/borrow rates | Centralize treasury; reduce external borrowing |

**Interest deduction capacity analysis**:

| Entity | EBITDA ($M) | 30% Limit ($M) | Current Interest ($M) | Excess / Headroom ($M) | Action |
|---|---|---|---|---|---|
| Entity A | | | | | |
| Entity B | | | | | |
| Entity C | | | | | |

### 11. Tax Attribute Preservation

Assess the impact of restructuring on existing tax attributes:

| Attribute | Current Value | At-Risk Event | Preservation Strategy |
|---|---|---|---|
| Net Operating Losses (NOLs) | $___M | Ownership change (Section 382 limitation) | Monitor ownership shifts; 382 limitation = FMV x long-term AFR |
| Foreign tax credits | $___M | Basket changes; expiration | Accelerate utilization before restructuring |
| R&D credits | $___M | Change in business; ownership change | Maintain qualified research activities |
| Basis step-up | $___M | Entity conversion; liquidation | Plan timing of conversions to maximize benefit |
| Capital loss carryforwards | $___M | Expiration (5 years for corporations) | Generate capital gains to absorb |

**Section 382 limitation calculation**:
```
Annual limitation = FMV of loss corporation x Long-term tax-exempt AFR
Example: $100M FMV x 4.5% AFR = $4.5M annual NOL usage limit
```

### 12. Implementation Roadmap

| Phase | Timeline | Actions | Key Risks | Dependencies |
|---|---|---|---|---|
| **1. Design** | Weeks 1-4 | Finalize target structure; obtain tax opinions; draft intercompany agreements | Advisor alignment | Board approval |
| **2. Entity Formation** | Weeks 5-8 | Incorporate new entities; obtain tax IDs; open bank accounts; appoint directors | Incorporation delays | Local counsel in each jurisdiction |
| **3. Asset/IP Migration** | Weeks 9-16 | Transfer assets at arm's length value; execute IP assignments; file transfer pricing documentation | Exit taxes; valuation disputes | Valuation reports; TP benchmarking |
| **4. Operational Transition** | Weeks 13-20 | Migrate employees; update contracts; redirect revenue flows; implement new intercompany agreements | Business disruption; customer confusion | HR, legal, commercial teams |
| **5. Compliance Setup** | Weeks 17-24 | Register for local taxes; set up payroll; implement TP monitoring; file initial returns | Filing deadlines | Local accountants |
| **6. Post-Implementation Review** | Months 6-12 | Audit intercompany flows; verify substance; confirm ETR savings; adjust as needed | Regulatory changes | Internal tax team |

**Migration tax considerations**:
- Exit taxes on asset transfers (unrealized gain taxed at departure)
- Transfer pricing on IP and goodwill migration
- Stamp duties and transfer taxes on real property
- Employee tax and social security implications
- Withholding on deemed distributions during restructuring
- Anti-abuse rules on post-restructuring transactions (e.g., 2-year holding periods)

## Output Template

```markdown
## Tax Structure Advisory: [Client / Group Name]

**Date**: [Date] | **Prepared by**: Tax Advisory Practice
**Objective**: [Restructuring objective]

> This analysis provides a strategic framework for tax planning. It does not
> constitute tax advice or a legal opinion. Implementation requires review by
> qualified tax counsel in each relevant jurisdiction. Tax laws change
> frequently; all analysis is based on current rules as of the date provided.

---

### 1. Current Structure Summary

[Narrative description of existing structure with entity chart]

**Current blended ETR**: ___% | **Industry benchmark ETR**: ___%
**Identified issues**: [Bullet list of structural inefficiencies]

### 2. Recommended Structure

[Narrative description of proposed structure with entity chart]

**Entity roster**:
| Entity | Type | Jurisdiction | Role | Substance |
|---|---|---|---|---|
| [Name] | [Type] | [Country] | [Function] | [Employees, office, decisions] |

### 3. Jurisdiction Comparison

| Factor | [Jurisdiction A] | [Jurisdiction B] | [Jurisdiction C] |
|---|---|---|---|
| Corporate tax rate | | | |
| WHT on dividends | | | |
| Treaty network | | | |
| Substance requirements | | | |
| CFC exposure | | | |

### 4. Cash Repatriation Design

[Dividend flow diagram with withholding rates at each step]

**Total repatriation cost**: ___% of gross profit

### 5. ETR Impact Analysis

| Scenario | ETR | Annual Savings | 10-Year NPV |
|---|---|---|---|
| Current structure | ___% | Baseline | Baseline |
| Recommended structure | ___% | $___M | $___M |
| Alternative structure | ___% | $___M | $___M |

### 6. Anti-Avoidance Risk Assessment

| Risk | Level | Mitigation |
|---|---|---|
| BEPS alignment | [Low/Med/High] | [Action] |
| GAAR exposure | [Low/Med/High] | [Action] |
| Substance risk | [Low/Med/High] | [Action] |
| CFC inclusion | [Low/Med/High] | [Action] |
| PE risk | [Low/Med/High] | [Action] |
| TP challenge | [Low/Med/High] | [Action] |

### 7. M&A / Transaction Structuring (if applicable)

[Asset vs. stock comparison; step-up benefit analysis; recommended structure]

### 8. Group Financing Design

[Intercompany debt structure; interest deduction capacity; thin cap compliance]

### 9. Tax Attribute Preservation

[NOL, credit, and basis analysis with preservation strategies]

### 10. Implementation Roadmap

| Phase | Timeline | Key Actions | Owner |
|---|---|---|---|
| Design | Weeks 1-4 | [Actions] | [Tax / Legal] |
| Formation | Weeks 5-8 | [Actions] | [Legal / Local counsel] |
| Migration | Weeks 9-16 | [Actions] | [Tax / Finance] |
| Operations | Weeks 13-20 | [Actions] | [Operations / HR] |
| Compliance | Weeks 17-24 | [Actions] | [Tax / Accounting] |

### 11. Key Risks and Caveats

- [Risk 1 and recommended monitoring approach]
- [Risk 2 and recommended monitoring approach]
- [Regulatory changes to watch]

### Cross-References
- `transfer-pricing` skill for intercompany pricing of restructured flows
- `ip-strategy` skill for IP migration and licensing design
- `tax-incentive-analysis` skill for incentive eligibility in new jurisdictions
- `valuation` skill for arm's length valuation of transferred assets
- `financial-modeling` skill for ETR projection models
```

## Quality Checks

- [ ] All tax advisory is clearly labeled as an analytical framework, not legal advice; disclaimer is included.
- [ ] At least three candidate jurisdictions compared in the jurisdiction framework with all listed factors populated.
- [ ] Entity structure options table includes entity type, tax treatment, liability, flexibility, and suitability.
- [ ] Dividend repatriation chain is mapped with withholding rates at every step and treaty basis cited.
- [ ] Treaty shopping analysis addresses LOB, PPT, and beneficial ownership for each conduit entity.
- [ ] ETR model shows current versus proposed structure with annual dollar savings and NPV.
- [ ] Anti-avoidance risk assessment covers all seven risk categories (BEPS, GAAR, substance, economic substance, CFC, PE, TP).
- [ ] Permanent establishment risk analysis completed for every jurisdiction with activities but no registered entity.
- [ ] M&A structuring section (if applicable) includes asset vs. stock comparison with step-up NPV calculation.
- [ ] Group financing design respects thin capitalization and EBITDA-based interest limitation rules.
- [ ] Tax attribute preservation analysis addresses Section 382 limitations for NOLs.
- [ ] Implementation roadmap includes timeline, actions, risks, and dependencies for each phase.
- [ ] Substance requirements are documented for every entity in the proposed structure.
- [ ] Cross-references to related skills (transfer-pricing, ip-strategy, tax-incentive-analysis, valuation) are included.
