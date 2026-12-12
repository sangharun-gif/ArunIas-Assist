---
name: financial-reporting-advisory
version: 1.0.0
description: Financial reporting framework advisory and technical accounting guidance. USE THIS SKILL when the user asks about GAAP, IFRS, reporting framework selection, financial statement presentation, accounting standards, technical accounting memos, non-GAAP measures, segment reporting, complex accounting topics (revenue recognition, leases, financial instruments, business combinations), new standards adoption, MD&A guidance, going concern assessment, or earnings quality analysis. Provides objective framework comparisons and actionable implementation guidance.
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
# Financial Reporting Advisory

## Required Inputs

- **Organization**: Company name, industry, size, and public/private status
- **Current Framework**: US GAAP, IFRS, local GAAP, or none (first-time adoption)
- **Reporting Objective**: Annual report, IPO filing, regulatory submission, investor reporting, internal management
- **Jurisdictions**: Primary listing jurisdiction and operational jurisdictions
- **Complex Areas** (optional): Specific accounting topics requiring advisory
- **Stakeholders**: Investors, regulators, lenders, board (influences disclosure depth)
- **Timeline**: Reporting deadline or adoption target date

## Execution Steps

### 1. GAAP vs. IFRS Comparison Framework

**Key Differences by Accounting Area:**

| Area | US GAAP | IFRS | Impact Assessment |
|------|---------|------|-------------------|
| **Revenue Recognition** | ASC 606 (converged) | IFRS 15 (converged) | Substantially aligned; differences in licensing, principal/agent indicators |
| **Leases** | ASC 842: Finance + operating leases (dual model on income statement) | IFRS 16: Single model (all leases on balance sheet; finance-like treatment) | IFRS typically shows higher EBITDA; US GAAP retains operating lease expense |
| **Inventory** | Lower of cost or NRV; LIFO permitted | Lower of cost or NRV; LIFO prohibited; reversal of write-downs permitted | LIFO users face significant GAAP-to-IFRS transition impact |
| **Development Costs** | Expensed as incurred (ASC 730); exceptions for software (ASC 985/350) | Capitalize if 6 criteria met (IAS 38) | IFRS may capitalize more; impacts R&D-heavy companies |
| **Impairment - Long-lived** | Two-step: recoverability test then fair value (ASC 360) | One-step: recoverable amount (higher of fair value less costs and value in use) (IAS 36) | IFRS may recognize impairments earlier; IFRS permits reversal, US GAAP does not |
| **Impairment - Goodwill** | Quantitative test at reporting unit level (ASC 350); no reversal | Quantitative test at CGU level (IAS 36); no reversal | Different unit of account may yield different results |
| **Financial Instruments** | ASC 320/326 (CECL for credit losses) | IFRS 9 (ECL model: 3-stage approach) | Different credit loss timing; classification categories differ |
| **Business Combinations** | ASC 805: Acquisition method; contingent consideration at fair value | IFRS 3: Acquisition method (converged); option for NCI at fair value or proportionate share | NCI measurement option in IFRS; bargain purchase treatment differs |
| **Consolidation** | Variable interest entity (VIE) model + voting interest model | Single control model (IFRS 10) | Different conclusions possible for structured entities |
| **Presentation** | Prescriptive formats; classified balance sheet required | Flexible presentation; minimum line items required; function or nature for expenses | Greater IFRS flexibility; less comparability across peers |
| **Segment Reporting** | ASC 280 (management approach) | IFRS 8 (management approach; converged) | Substantially aligned |
| **Subsequent Events** | ASC 855: Type I (recognized) and Type II (disclosed) | IAS 10: Adjusting and non-adjusting events | Substantially aligned |
| **Share-Based Payment** | ASC 718: Fair value at grant date; forfeitures estimated or actual | IFRS 2: Fair value at grant date; forfeitures estimated (required) | Minor differences in modification accounting and cash-settled awards |

### 2. Framework Selection Decision Criteria

| Criterion | Weight | US GAAP Favored When | IFRS Favored When |
|-----------|--------|---------------------|-------------------|
| Listing Jurisdiction | 25% | US listing (SEC registrant); no IFRS option for domestic filers | Non-US listing; EU mandate; dual listing where IFRS accepted |
| Investor Base | 20% | Primarily US institutional investors | Global or European investor base; sovereign wealth funds |
| Peer Comparison | 15% | Industry peers predominantly report under US GAAP | Industry peers predominantly report under IFRS |
| Operational Complexity | 15% | Benefit from prescriptive guidance (reduces judgment) | Benefit from principles-based flexibility |
| Regulatory Requirements | 15% | US regulatory filings required (SEC, banking regulators) | EU CSRD, local jurisdiction mandates IFRS |
| Cost of Adoption | 10% | Already reporting under US GAAP; conversion cost unjustified | Greenfield or already IFRS-aligned; lower transition cost |

**Decision Output**: Framework recommendation with scoring rationale and transition cost estimate.

### 3. Financial Statement Presentation Guidance

**Income Statement (Statement of Comprehensive Income):**

| Line Item | US GAAP Guidance | IFRS Guidance | Best Practice |
|-----------|-----------------|---------------|---------------|
| Revenue | Gross vs. net (ASC 606 principal/agent) | Same analysis (IFRS 15) | Document principal/agent conclusion per revenue stream |
| Cost of Revenue | No mandatory definition | No mandatory definition | Align with industry practice; disclose composition |
| Operating Expenses | Classify by function | Classify by function OR nature | By function for external; supplement with nature disclosure |
| Other Income/Expense | Non-operating items separated | Flexible placement | Clearly separate from core operations |
| Discontinued Operations | ASC 205-20 (component of entity) | IFRS 5 (major line of business or geographical area) | Conservative application; assess materiality |
| OCI | Recycling for most items | Recycling varies by standard | Clearly present reclassification adjustments |
| EPS | Required for public entities | Required for public entities | Basic and diluted; disclose share count reconciliation |

**Balance Sheet (Statement of Financial Position):**

| Classification | US GAAP | IFRS | Advisory Note |
|---------------|---------|------|---------------|
| Current/Non-current | Required classification | Required (with liquidity order alternative) | Use current/non-current unless financial institution |
| Deferred Tax | Always non-current (ASC 740) | Always non-current (IAS 12) | Aligned post-ASU 2015-17 |
| Debt Classification | Based on contractual maturity and refinancing (ASC 470) | Based on right to defer settlement (IAS 1); covenant compliance at reporting date | IFRS more restrictive on current classification when covenants breached |

**Cash Flow Statement:**

| Element | US GAAP | IFRS | Advisory Note |
|---------|---------|------|---------------|
| Method | Direct or indirect (indirect dominant) | Direct or indirect (IAS 7 encourages direct) | Indirect method predominates in practice |
| Interest Paid | Operating (required) | Operating or financing (policy choice) | Document policy choice; be consistent |
| Interest Received | Operating (required) | Operating or investing (policy choice) | Document policy choice; be consistent |
| Dividends Paid | Financing (required) | Operating or financing (policy choice) | Financing is most common IFRS practice |
| Taxes Paid | Operating (required) | Operating (unless specifically identified with investing/financing) | Substantially aligned |

### 4. Complex Accounting Topic Advisory

For each complex topic, apply the technical accounting memo framework:

**Revenue Recognition (ASC 606 / IFRS 15) - Key Judgment Areas:**

| Judgment Area | Considerations | Documentation Required |
|---------------|---------------|----------------------|
| Contract identification | Multiple contracts; contract modifications; combination criteria | Analysis of arrangement terms; modification accounting memo |
| Performance obligations | Distinct goods/services; series guidance; material rights; warranties | Distinct analysis per deliverable; SSP determination |
| Variable consideration | Constraint assessment; most-likely-amount vs. expected-value | Historical data analysis; constraint documentation |
| Over-time recognition | Control transfer criteria; measure of progress (input vs. output) | Method selection rationale with quantitative support |

**Leases (ASC 842 / IFRS 16) - Key Judgment Areas:**

| Judgment Area | Considerations | Documentation Required |
|---------------|---------------|----------------------|
| Lease identification | Whether contract contains a lease; embedded leases | Contract-by-contract analysis |
| Classification (US GAAP) | Finance vs. operating (5 criteria) | Classification analysis per lease |
| Discount rate | IBR determination when implicit rate unavailable | IBR methodology memo; portfolio approach justification |
| Lease term | Reasonably certain to exercise options | Option analysis per lease or portfolio |

**Financial Instruments (ASC 320/326/815 / IFRS 9) - Key Judgment Areas:**

| Judgment Area | Considerations | Documentation Required |
|---------------|---------------|----------------------|
| Classification | FVTPL, FVOCI, amortized cost (IFRS 9); HTM, AFS, trading (US GAAP) | Business model assessment; SPPI test (IFRS) |
| Credit losses | CECL (US GAAP): lifetime expected losses at inception; ECL (IFRS 9): 3-stage model | Methodology memo; model documentation; assumptions |
| Hedge accounting | Designation; effectiveness testing; documentation requirements | Hedge documentation at inception; ongoing effectiveness |

**Business Combinations (ASC 805 / IFRS 3):**

| Judgment Area | Considerations | Documentation Required |
|---------------|---------------|----------------------|
| Acquisition date | When control obtained | Control analysis memo |
| Purchase price allocation | Fair value of identifiable assets and liabilities | Valuation reports; intangible asset identification |
| Contingent consideration | Fair value at acquisition; subsequent remeasurement | Valuation model; remeasurement policy |
| Goodwill | Residual (US GAAP: reporting unit; IFRS: CGU) | Allocation to reporting units / CGUs |

### 5. Technical Accounting Memo Framework

Every complex accounting conclusion must be documented:

**Memo Structure:**
1. **Executive Summary**: Issue, conclusion, and financial statement impact (1 paragraph)
2. **Background**: Transaction or arrangement facts; parties; terms; timing
3. **Issue(s)**: Specific accounting question(s) to be resolved
4. **Applicable Guidance**: Authoritative literature citations (ASC/IFRS paragraph level)
5. **Analysis**: Application of guidance to facts; analogy if no direct guidance; consideration of alternatives
6. **Conclusion**: Selected accounting treatment with rationale
7. **Journal Entries**: Illustrative entries with amounts
8. **Disclosure**: Required disclosures resulting from the conclusion
9. **Ongoing Considerations**: Future period impacts; triggers for reassessment

### 6. New Standards Adoption Planning

**Adoption Assessment Framework:**

| Phase | Activities | Timeline |
|-------|-----------|----------|
| **Awareness** | Identify new standard; determine effective date; assess relevance | Upon issuance (typically 12-36 months before effective) |
| **Assessment** | Quantify financial statement impact; identify system/process changes; evaluate transition method | 12-24 months before effective date |
| **Design** | Design new processes, controls, and systems; prepare accounting policies; train staff | 6-18 months before effective date |
| **Implementation** | Implement system changes; run parallel periods; prepare transition entries; update disclosures | 3-12 months before effective date |
| **Post-adoption** | Monitor application; address emerging issues; refine estimates | First 1-2 reporting periods after adoption |

**Transition Method Comparison:**

| Method | Description | When Available | Impact |
|--------|-------------|---------------|--------|
| Full Retrospective | Restate all prior periods as if standard always applied | Most standards offer this option | Most comparable; most complex; may require restatement of 2+ years |
| Modified Retrospective | Cumulative catch-up adjustment at adoption date; prior periods not restated | Most common transition approach | Simpler; less comparability in year of adoption |
| Prospective | Apply only to new transactions after effective date | Limited standards (e.g., certain ASC 326 provisions) | Simplest; least disruptive; temporary dual-basis reporting |

### 7. MD&A / Operating and Financial Review Guidance

**Required Components (SEC Regulation S-K Item 303):**

| Component | Content Requirements | Quality Indicators |
|-----------|---------------------|-------------------|
| Results of Operations | Period-over-period comparison; revenue and expense drivers; unusual items | Quantified explanations (not just directional); multi-factor attribution |
| Liquidity and Capital Resources | Cash flow analysis; debt obligations; capital expenditure plans; off-balance-sheet | Forward-looking cash needs with specificity; covenant compliance |
| Critical Accounting Estimates | Estimates requiring significant judgment; sensitivity analysis | Range of outcomes disclosed; assumption sensitivity quantified |
| Known Trends and Uncertainties | Factors reasonably likely to affect future results | Balanced discussion of positive and negative trends |

### 8. Non-GAAP Measures Framework

| Requirement | SEC Guidance (Regulation G / Item 10(e)) | Best Practice |
|-------------|----------------------------------------|---------------|
| **Reconciliation** | Quantitative reconciliation to nearest GAAP measure | Present reconciliation in a clear table; start from GAAP |
| **Prominence** | GAAP measure must be presented with equal or greater prominence | Lead with GAAP; present non-GAAP as supplemental |
| **Labeling** | Cannot use titles that are confusingly similar to GAAP terms | Clearly label as "Adjusted" or "Non-GAAP" |
| **Consistency** | Adjustments should be applied consistently period to period | Document policy for what qualifies as an adjustment |
| **Prohibited Adjustments** | Cannot exclude normal, recurring charges; cannot adjust revenue measures | Review all adjustments against SEC comment letter trends |
| **Per-Share** | Non-GAAP per-share measures may be presented (not on income statement face) | Present in supplemental tables, not in financial statements |

### 9. Segment Reporting Advisory (ASC 280 / IFRS 8)

**Segment Identification Process:**

| Step | Requirement | Key Judgment |
|------|-------------|-------------|
| 1. Identify CODM | Chief operating decision maker (person or group) | Function, not title; who allocates resources and assesses performance? |
| 2. Identify Operating Segments | Components with revenue/expense, discrete financial info, regularly reviewed by CODM | Review CODM reporting package; internal organization structure |
| 3. Apply Quantitative Thresholds | 10% of combined revenue, profit/loss, or assets | Test each threshold; consider absolute and relative materiality |
| 4. Evaluate Aggregation Criteria | Similar economic characteristics AND similar in all 5 qualitative criteria | Document similarity analysis; quantitative support for "similar margins" |
| 5. Test 75% Revenue Threshold | Reportable segments must represent at least 75% of consolidated revenue | Combine immaterial segments into "All Other" if needed |

### 10. Related Party Transaction Disclosures

**Disclosure Requirements (ASC 850 / IAS 24):**

| Element | Requirement | Common Pitfalls |
|---------|-------------|----------------|
| Nature of relationship | Describe the relationship between parties | Incomplete identification of related parties |
| Transaction description | Nature and amount of transactions | Omitting non-cash or below-market-rate transactions |
| Amounts due to/from | Balances outstanding and terms | Missing disclosure of intercompany receivables/payables |
| Guarantees | Nature and amount of guarantees given or received | Failure to disclose parent company guarantees of subsidiary debt |
| Key management compensation | Aggregate compensation by category (IFRS); named executive officer detail (SEC) | Incomplete capture of all compensation elements |

### 11. Going Concern Assessment Framework

**Assessment Process (ASC 205-40 / IAS 1):**

| Step | Action | Documentation |
|------|--------|--------------|
| 1. Evaluate conditions | Identify conditions/events that raise substantial doubt | Recurring losses, negative cash flow, debt defaults, litigation, loss of key customer |
| 2. Assess magnitude | Determine if conditions raise substantial doubt about ability to continue as going concern within 12 months (US GAAP) or foreseeable future (IFRS) | Quantitative analysis; cash flow projections; debt maturity schedule |
| 3. Evaluate management plans | Assess whether management plans are both feasible and likely to be effectively implemented | Specificity; committed financing; asset sale likelihood; cost reduction feasibility |
| 4. Determine disclosure | If substantial doubt exists (even if alleviated by plans): disclose | Draft disclosures per ASC 205-40 or IAS 1; distinguish alleviated vs. unalleviated |

**Going Concern Indicator Checklist:**
- Net loss exceeding [X]% of equity for [N] consecutive periods
- Net operating cash outflow for [N] consecutive periods
- Working capital deficiency exceeding [X]%
- Debt maturing within 12 months without committed refinancing
- Breach of debt covenants (actual or projected)
- Loss of major customer representing >[X]% of revenue
- Adverse regulatory action or litigation with material exposure
- Inability to obtain necessary financing for planned operations

### 12. Financial Reporting Quality Assessment

**Earnings Quality Indicators:**

| Indicator | High Quality Signal | Low Quality Signal | Analytical Procedure |
|-----------|--------------------|--------------------|---------------------|
| Cash conversion | Operating cash flow closely tracks net income | Persistent divergence (earnings without cash) | Compare OCF/NI ratio over 3-5 years; industry benchmark |
| Accrual quality | Accruals reverse predictably; low discretionary accruals | Large, unpredictable accruals; frequent estimate revisions | Compute total accruals / total assets; modified Jones model |
| Revenue quality | Organic growth; consistent recognition timing | Channel stuffing; bill-and-hold; side agreements | DSO trends; quarterly revenue patterns; receivable growth vs. revenue growth |
| Expense timing | Consistent capitalization/expensing policies | Aggressive capitalization; deferred costs growing faster than revenue | CapEx/revenue ratio trend; deferred cost analysis |
| Reserve adequacy | Reserves based on documented methodology; consistent assumptions | Reserve releases driving earnings; methodology changes at convenient times | Reserve-to-exposure ratio trends; release pattern analysis |
| Restatement history | No restatements | Prior restatements or material adjustments | Review 8-K/6-K filings; SEC comment letter history |

## Output Template

```markdown
# Financial Reporting Advisory: [Organization Name]

**Prepared**: [Date]
**Current Framework**: [US GAAP / IFRS / Local GAAP / None]
**Recommended Framework**: [US GAAP / IFRS] (if applicable)
**Reporting Objective**: [Annual Report / IPO / Regulatory / Other]

> **Advisory Disclaimer**: This analysis provides advisory guidance on audit
> readiness and controls design. It does not constitute an audit opinion or
> assurance engagement. Statutory audit opinions must be obtained from an
> independent auditor.

---

## 1. Framework Selection Analysis

| Criterion | Weight | US GAAP Score | IFRS Score | Rationale |
|-----------|--------|--------------|------------|-----------|
| Listing Jurisdiction | 25% | X/5 | X/5 | [Rationale] |
| Investor Base | 20% | X/5 | X/5 | [Rationale] |
| Peer Comparison | 15% | X/5 | X/5 | [Rationale] |
| Operational Complexity | 15% | X/5 | X/5 | [Rationale] |
| Regulatory Requirements | 15% | X/5 | X/5 | [Rationale] |
| Cost of Adoption | 10% | X/5 | X/5 | [Rationale] |
| **Weighted Total** | | **X.X** | **X.X** | |

**Recommendation**: [Framework] because [primary rationale].

---

## 2. Key GAAP vs. IFRS Impact Analysis (Entity-Specific)

| Accounting Area | US GAAP Treatment | IFRS Treatment | Estimated Financial Statement Impact | Recommendation |
|----------------|-------------------|---------------|-------------------------------------|----------------|
| [Area] | [Treatment] | [Treatment] | [$ Impact or directional] | [Advisory recommendation] |

---

## 3. Financial Statement Presentation Plan

### Income Statement
| Line Item | Classification | Source | Presentation Notes |
|-----------|---------------|--------|-------------------|
| [Item] | [Classification] | [Account/Process] | [Notes] |

### Balance Sheet
| Section | Line Items | Classification Notes |
|---------|-----------|---------------------|
| Current Assets | [Items] | [Notes] |
| Non-current Assets | [Items] | [Notes] |
| Current Liabilities | [Items] | [Notes] |
| Non-current Liabilities | [Items] | [Notes] |
| Equity | [Items] | [Notes] |

### Cash Flow Statement
| Classification | Policy Elections | Rationale |
|---------------|-----------------|-----------|
| [Item] | [Operating/Investing/Financing] | [Rationale] |

---

## 4. Complex Accounting Topics

### Technical Accounting Memo: [Topic]

**Issue**: [Specific accounting question]
**Applicable Guidance**: [ASC/IFRS reference]
**Analysis**: [Application of guidance to entity-specific facts]
**Conclusion**: [Selected treatment with rationale]
**Journal Entry**: [Illustrative entry]
**Disclosure Impact**: [Required disclosures]

*(Repeat for each complex topic)*

---

## 5. New Standards Adoption Tracker

| Standard | Effective Date | Transition Method | Impact Assessment | Status | Owner |
|----------|---------------|-------------------|-------------------|--------|-------|
| [Standard] | [Date] | Full/Modified/Prospective | High/Med/Low | [Phase] | [Role] |

---

## 6. Non-GAAP Measures (if applicable)

| Non-GAAP Measure | Definition | Adjustments | GAAP Reconciliation |
|-----------------|------------|-------------|---------------------|
| [Measure] | [Definition] | [Adjustments] | [GAAP measure] +/- [Adjustments] = [Non-GAAP] |

---

## 7. Segment Reporting Analysis

| Operating Segment | Revenue | Profit/Loss | Assets | Meets 10% Threshold? | Reportable? |
|------------------|---------|-------------|--------|---------------------|-------------|
| [Segment] | $[Amt] ([%]) | $[Amt] ([%]) | $[Amt] ([%]) | Yes / No | Yes / No |

**75% Revenue Test**: Reportable segments represent [X]% of consolidated revenue. [Meets / Does not meet threshold.]

---

## 8. Going Concern Assessment

| Indicator | Present? | Quantitative Impact | Mitigating Factor |
|-----------|----------|--------------------|--------------------|
| [Indicator] | Yes / No | [Amount/Metric] | [Management plan] |

**Conclusion**: [No substantial doubt / Substantial doubt alleviated by management plans / Substantial doubt exists]
**Disclosure Required**: [Yes / No] - [Draft disclosure language]

---

## 9. Earnings Quality Assessment

| Indicator | Current Period | Prior Period | Trend | Assessment |
|-----------|---------------|-------------|-------|------------|
| OCF / Net Income | X.Xx | X.Xx | [Direction] | [High/Med/Low quality] |
| Total Accruals / Assets | X.X% | X.X% | [Direction] | [High/Med/Low quality] |
| DSO Trend | XX days | XX days | [Direction] | [High/Med/Low quality] |
| Revenue Growth vs. Receivable Growth | X% vs. X% | X% vs. X% | [Direction] | [High/Med/Low quality] |

**Overall Reporting Quality**: [Strong / Adequate / Concerns Identified]

---

*This advisory compares reporting frameworks objectively. Framework selection, accounting policy elections, and disclosure decisions are management responsibilities. This analysis does not constitute an audit opinion on the financial statements.*

*Engagement sequences: IPO Track (audit readiness -> internal controls -> financial reporting -> ESG) | ESG Program (materiality assessment -> framework selection -> metric design -> reporting).*
```

## Quality Checks

- [ ] GAAP vs. IFRS comparison is objective and covers all material accounting areas
- [ ] Framework selection criteria are weighted and scored with entity-specific rationale
- [ ] Financial statement presentation addresses all primary statements and policy elections
- [ ] Complex accounting topics use the structured technical memo framework
- [ ] New standards adoption tracker includes impact assessment and transition method
- [ ] Non-GAAP measures comply with SEC Regulation G / Item 10(e) requirements
- [ ] Segment reporting analysis applies the management approach with quantitative thresholds
- [ ] Related party disclosure requirements are addressed
- [ ] Going concern assessment follows ASC 205-40 / IAS 1 structured approach
- [ ] Earnings quality assessment uses quantitative indicators with trend analysis
- [ ] Advisory disclaimer is prominently displayed in the output
- [ ] Deliverable distinguishes advisory recommendations from audit requirements
