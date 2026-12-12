---
name: PESTLE Analysis
version: 1.0.0
description: USE THIS SKILL when the user asks to analyze the macro environment, assess external factors, evaluate political/economic/social/technological/legal/ environmental risks, conduct a PESTLE or PEST analysis, assess regulatory risk, map macro trends, or evaluate country/market risk for business planning. Trigger terms: "PESTLE", "PEST", "macro environment", "external factors", "political risk", "regulatory risk", "economic environment", "social trends", "technological trends", "legal risk", "environmental factors", "country risk", "macro analysis", "external analysis", "market environment".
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
# PESTLE Analysis

Applied PESTLE analysis linking Political, Economic, Social, Technological, Legal, and Environmental factors to concrete business impact with timelines, trend velocity, and strategic implications.

---

## Required Inputs

| Input | Description | Required? |
|---|---|---|
| Business / company | What company or business is being analyzed | Yes |
| Industry / sector | The industry context | Yes |
| Geographic scope | Countries or regions of operation | Yes |
| Strategic question | What decision this analysis informs | Recommended |
| Time horizon | Analysis period (typically 3-5 years) | Yes |
| Value chain position | Where the business sits in its value chain | Recommended |
| Key markets | Primary revenue markets and growth markets | Recommended |
| Revenue breakdown by geography | % of revenue by region | If available |

---

## Execution Steps

### Step 1: Scope the Analysis

PESTLE is only useful when applied to a specific business context. Before analyzing any factors:

1. **Define the business scope**: What products, services, and operations are being assessed?
2. **Define the geographic scope**: Which jurisdictions matter? (HQ jurisdiction, key revenue markets, supply chain locations, expansion targets)
3. **Define the time horizon**: Near-term (0-2 years), medium-term (2-5 years), or long-term (5+ years)?
4. **Identify the decision context**: Is this for market entry, strategic planning, risk assessment, or investment evaluation?

### Step 2: Political Factors

Analyze government and political forces that affect the business:

| Factor | Current State | Trend Direction | Velocity | Business Impact | Time Horizon |
|---|---|---|---|---|---|
| Government stability | [Stable/Unstable/Transitioning] | [Improving/Stable/Deteriorating] | [Slow/Moderate/Fast] | [Specific impact on business] | [Near/Med/Long] |
| Tax policy | [Current regime] | [Direction] | [Velocity] | [Impact on margins, structure] | [Horizon] |
| Trade policy / tariffs | [Current state] | [Direction] | [Velocity] | [Impact on costs, supply chain] | [Horizon] |
| Government spending / subsidies | [Relevant programs] | [Direction] | [Velocity] | [Impact on demand, funding] | [Horizon] |
| Geopolitical tensions | [Relevant tensions] | [Direction] | [Velocity] | [Impact on operations, risk] | [Horizon] |
| Political party / ideology shifts | [Current landscape] | [Direction] | [Velocity] | [Impact on regulation, policy] | [Horizon] |
| Corruption / transparency | [Current level] | [Direction] | [Velocity] | [Impact on market entry, costs] | [Horizon] |

**Jurisdiction-specific analysis** (complete for each key geography):

| Jurisdiction | Key Political Factor | Impact on Business | Risk Level (1-5) | Mitigation |
|---|---|---|---|---|
| [Country 1] | [Factor] | [Specific impact] | [X] | [Action] |
| [Country 2] | [Factor] | [Specific impact] | [X] | [Action] |

### Step 3: Economic Factors

Analyze economic conditions and trends:

| Factor | Current State | Trend Direction | Velocity | Business Impact | Time Horizon |
|---|---|---|---|---|---|
| GDP growth rate | [X]% | [Direction] | [Velocity] | [Impact on demand] | [Horizon] |
| Inflation rate | [X]% | [Direction] | [Velocity] | [Impact on costs, pricing power] | [Horizon] |
| Interest rates | [X]% | [Direction] | [Velocity] | [Impact on financing, customer spending] | [Horizon] |
| Exchange rates | [Current rates] | [Direction] | [Velocity] | [Impact on revenue, costs] | [Horizon] |
| Unemployment rate | [X]% | [Direction] | [Velocity] | [Impact on labor costs, demand] | [Horizon] |
| Consumer confidence | [Level] | [Direction] | [Velocity] | [Impact on spending patterns] | [Horizon] |
| Disposable income trends | [Level] | [Direction] | [Velocity] | [Impact on pricing, market size] | [Horizon] |
| Industry-specific economic factors | [Factor] | [Direction] | [Velocity] | [Impact] | [Horizon] |

**Economic scenario implications**:

| Economic Scenario | Probability | Impact on Revenue | Impact on Costs | Net Impact |
|---|---|---|---|---|
| Recession | [X]% | [X]% decline | [Change] | [Net] |
| Stagnation | [X]% | [X]% change | [Change] | [Net] |
| Moderate growth | [X]% | [X]% growth | [Change] | [Net] |
| Strong growth | [X]% | [X]% growth | [Change] | [Net] |

### Step 4: Social Factors

Analyze social, cultural, and demographic trends:

| Factor | Current State | Trend Direction | Velocity | Business Impact | Time Horizon |
|---|---|---|---|---|---|
| Demographics (age distribution) | [Current profile] | [Direction] | [Velocity] | [Impact on target market size] | [Horizon] |
| Population growth / migration | [Current trends] | [Direction] | [Velocity] | [Impact on labor, market] | [Horizon] |
| Lifestyle / values shifts | [Key shifts] | [Direction] | [Velocity] | [Impact on demand, preferences] | [Horizon] |
| Education / skill levels | [Current state] | [Direction] | [Velocity] | [Impact on talent, market] | [Horizon] |
| Health consciousness | [Trend] | [Direction] | [Velocity] | [Impact on product demand] | [Horizon] |
| Remote work / urbanization | [Current patterns] | [Direction] | [Velocity] | [Impact on distribution, demand] | [Horizon] |
| Cultural attitudes toward [industry] | [Sentiment] | [Direction] | [Velocity] | [Impact on brand, acceptance] | [Horizon] |
| Social media / public discourse | [Key themes] | [Direction] | [Velocity] | [Impact on reputation, marketing] | [Horizon] |

### Step 5: Technological Factors

Analyze technology trends and disruption:

| Factor | Current State | Trend Direction | Velocity | Business Impact | Time Horizon |
|---|---|---|---|---|---|
| Core technology evolution | [Current tech] | [Direction] | [Velocity] | [Impact on product, operations] | [Horizon] |
| AI / automation | [Adoption level] | [Direction] | [Fast] | [Impact on costs, capabilities] | [Horizon] |
| Digital infrastructure | [Current state] | [Direction] | [Velocity] | [Impact on delivery, reach] | [Horizon] |
| Cybersecurity landscape | [Threat level] | [Direction] | [Velocity] | [Impact on risk, investment] | [Horizon] |
| R&D investment trends | [Industry spending] | [Direction] | [Velocity] | [Impact on competitiveness] | [Horizon] |
| Technology adoption rates | [Customer tech maturity] | [Direction] | [Velocity] | [Impact on product design] | [Horizon] |
| Disruptive technology threats | [Key threats] | [Direction] | [Velocity] | [Impact on business model] | [Horizon] |
| Platform / ecosystem shifts | [Key platforms] | [Direction] | [Velocity] | [Impact on distribution] | [Horizon] |

**Technology disruption assessment**:

| Disruptive Technology | Probability of Impact (1-5) | Severity of Impact (1-5) | Combined Score | Response Strategy |
|---|---|---|---|---|
| [Tech 1] | [X] | [X] | [X] | [Adopt/Monitor/Defend/Ignore] |
| [Tech 2] | [X] | [X] | [X] | [Strategy] |
| [Tech 3] | [X] | [X] | [X] | [Strategy] |

### Step 6: Legal Factors

Analyze legal and regulatory landscape:

| Factor | Current State | Trend Direction | Velocity | Business Impact | Time Horizon |
|---|---|---|---|---|---|
| Industry-specific regulation | [Current regulations] | [Direction] | [Velocity] | [Compliance cost, constraints] | [Horizon] |
| Data privacy / protection | [e.g., GDPR, CCPA] | [Direction] | [Fast] | [Impact on data practices, costs] | [Horizon] |
| Employment law | [Key regulations] | [Direction] | [Velocity] | [Impact on labor costs, structure] | [Horizon] |
| Intellectual property | [IP landscape] | [Direction] | [Velocity] | [Impact on protection, risk] | [Horizon] |
| Antitrust / competition law | [Current enforcement] | [Direction] | [Velocity] | [Impact on M&A, market power] | [Horizon] |
| Consumer protection | [Key regulations] | [Direction] | [Velocity] | [Impact on product, marketing] | [Horizon] |
| Pending legislation | [Key bills/proposals] | [Direction] | [Velocity] | [Potential future impact] | [Horizon] |
| Litigation risk | [Current exposure] | [Direction] | [Velocity] | [Financial and operational risk] | [Horizon] |

**Regulatory compliance cost estimate**:

| Regulation | Compliance Cost (One-time) | Ongoing Annual Cost | Risk of Non-Compliance |
|---|---|---|---|
| [Regulation 1] | $[X] | $[X]/year | [Financial penalty, license loss, etc.] |
| [Regulation 2] | $[X] | $[X]/year | [Risk] |

### Step 7: Environmental Factors

Analyze environmental and sustainability forces:

| Factor | Current State | Trend Direction | Velocity | Business Impact | Time Horizon |
|---|---|---|---|---|---|
| Climate regulation / carbon policy | [Current policy] | [Direction] | [Velocity] | [Impact on costs, compliance] | [Horizon] |
| Sustainability expectations | [Stakeholder expectations] | [Direction] | [Fast] | [Impact on brand, procurement] | [Horizon] |
| Resource scarcity | [Key resources at risk] | [Direction] | [Velocity] | [Impact on supply chain, costs] | [Horizon] |
| Energy costs / transition | [Current energy mix] | [Direction] | [Velocity] | [Impact on operations] | [Horizon] |
| Waste / circular economy | [Current regulations] | [Direction] | [Velocity] | [Impact on product design] | [Horizon] |
| ESG reporting requirements | [Current mandates] | [Direction] | [Velocity] | [Compliance cost, investor relations] | [Horizon] |
| Physical climate risks | [Exposure level] | [Direction] | [Velocity] | [Impact on assets, operations] | [Horizon] |

### Step 8: Trend Velocity Assessment

Rank all factors by speed of change and impact:

**Velocity categories**:
- **Accelerating**: Changing faster than expected; requires immediate attention
- **Steady**: Changing at predictable pace; plan accordingly
- **Emerging**: Just beginning; monitor and prepare
- **Decelerating**: Slowing down; may be over-weighted in current strategy

| Factor | PESTLE Category | Velocity | Impact (1-5) | Urgency | Action Required |
|---|---|---|---|---|---|
| [Highest priority factor] | [P/E/S/T/L/E] | [Accelerating] | [5] | Immediate | [Specific action] |
| [Second priority] | [Category] | [Velocity] | [4-5] | Near-term | [Action] |
| [Third priority] | [Category] | [Velocity] | [4-5] | Medium-term | [Action] |
| [Fourth priority] | [Category] | [Velocity] | [3-4] | [Urgency] | [Action] |
| [Fifth priority] | [Category] | [Velocity] | [3-4] | [Urgency] | [Action] |

### Step 9: Strategic Implications Matrix

Synthesize all factors into actionable strategic implications:

| PESTLE Factor | Opportunity or Threat? | Impact (1-5) | Probability (1-5) | Risk Score (I×P) | Strategic Implication | Recommended Action |
|---|---|---|---|---|---|---|
| [Factor 1] | [Opportunity] | [X] | [X] | [X] | [What it means for the business] | [What to do] |
| [Factor 2] | [Threat] | [X] | [X] | [X] | [Implication] | [Action] |
| [Factor 3] | [Both] | [X] | [X] | [X] | [Implication] | [Action] |

---

## Output Template

### PESTLE Analysis: [Company/Business] — [Geography]

**Date**: [Date] | **Prepared for**: [Client/Project] | **Time Horizon**: [X] years

#### 1. Analysis Scope

- **Business**: [Company and its operations]
- **Industry**: [Sector]
- **Geographies**: [Key jurisdictions]
- **Decision context**: [What decision this informs]

#### 2. Factor Summary Dashboard

| Category | # of Factors Analyzed | Key Themes | Overall Direction | Top Risk Score |
|---|---|---|---|---|
| **Political** | [N] | [1-2 word theme] | [Favorable/Neutral/Unfavorable] | [X]/25 |
| **Economic** | [N] | [Theme] | [Direction] | [X]/25 |
| **Social** | [N] | [Theme] | [Direction] | [X]/25 |
| **Technological** | [N] | [Theme] | [Direction] | [X]/25 |
| **Legal** | [N] | [Theme] | [Direction] | [X]/25 |
| **Environmental** | [N] | [Theme] | [Direction] | [X]/25 |

#### 3. Detailed Factor Analysis

*(Include factor tables from Steps 2-7 for each PESTLE dimension)*

#### 4. Trend Velocity Ranking

*(Include trend velocity table from Step 8 — top 10 factors ranked by urgency)*

#### 5. Strategic Implications Matrix

*(Include implications matrix from Step 9)*

#### 6. Heat Map: Impact vs. Probability

```
High Impact  │  MONITOR          │  ACT NOW
(4-5)        │  [Factors]        │  [Factors]
             │                   │
─────────────┼───────────────────┼──────────────
Low Impact   │  ACCEPT           │  WATCH
(1-3)        │  [Factors]        │  [Factors]
             │                   │
             │  Low Probability  │  High Probability
             │     (1-3)         │     (4-5)
```

#### 7. Top 5 Actions

| Priority | Factor | Action | Owner | Timeline | Investment Required |
|---|---|---|---|---|---|
| 1 | [Factor] | [Specific action] | [Role/Team] | [Date] | $[X] |
| 2 | [Factor] | [Action] | [Owner] | [Date] | $[X] |
| 3 | [Factor] | [Action] | [Owner] | [Date] | $[X] |
| 4 | [Factor] | [Action] | [Owner] | [Date] | $[X] |
| 5 | [Factor] | [Action] | [Owner] | [Date] | $[X] |

#### 8. Monitoring Dashboard

| Factor to Monitor | Current Value | Threshold (Act) | Monitoring Source | Review Cadence |
|---|---|---|---|---|
| [Factor 1] | [Value] | [Trigger level] | [Data source] | [Weekly/Monthly/Quarterly] |
| [Factor 2] | [Value] | [Trigger level] | [Source] | [Cadence] |
| [Factor 3] | [Value] | [Trigger level] | [Source] | [Cadence] |

---

## Quality Checks

- [ ] Every factor links to a SPECIFIC business impact (revenue, cost, risk, opportunity), not generic industry observations
- [ ] Each factor includes trend direction, velocity, and time horizon — not just current state
- [ ] Jurisdiction-specific analysis is provided for each key geography (not one-size-fits-all)
- [ ] Trend velocity assessment distinguishes between accelerating, steady, emerging, and decelerating forces
- [ ] Strategic implications matrix scores both impact AND probability, not just one
- [ ] At least 5 factors per PESTLE category are analyzed (30+ total factors)
- [ ] Actions are specific and assignable (not "monitor the situation")
- [ ] Monitoring dashboard includes specific thresholds that trigger action, not just "watch"
- [ ] Legal factors cite specific regulations, not generic "regulatory risk"
- [ ] Economic factors include quantified impact on revenue and costs, not just directional arrows
- [ ] Analysis distinguishes between factors the business can influence and those it cannot
- [ ] Opportunities are identified alongside threats (PESTLE is not just a risk exercise)
- [ ] Cross-factor interactions are considered (e.g., technology trends accelerating regulatory response)
