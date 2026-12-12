---
name: ai-strategy
version: 1.0.0
description: AI and machine learning strategy starting from business problems, not technology. USE THIS SKILL when the user asks about AI readiness assessments, AI use case prioritization, ML ops maturity, generative AI strategy, responsible AI frameworks, AI ROI methodology, build vs buy for AI solutions, or creating an AI implementation roadmap. Includes use case identification with ROI ranking, talent strategy, and governance frameworks for both traditional ML and generative AI.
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
# AI Strategy

## Required Inputs

- **Organization**: Company name, industry, and size.
- **Strategic Objectives**: Business problems to solve (not technology to deploy).
- **Current State**: Existing AI/ML capabilities, data infrastructure, and team.
- **Ambition Level**: Follower (adopt proven), fast follower (adopt early), or leader (build novel).
- **Budget Range**: Annual investment capacity for AI initiatives.
- **Constraints**: Regulatory requirements, data sensitivity, risk appetite.

## Execution Steps

### 1. AI Readiness Assessment

Assess readiness across five dimensions. Each dimension must reach minimum thresholds before AI investments scale.

**Dimension 1: Data Readiness (Weight: 30%)**

| Sub-Dimension | Level 1: Ad Hoc | Level 3: Defined | Level 5: Optimizing | Score |
|---|---|---|---|---|
| Data availability | Siloed, incomplete, manual collection | Integrated data warehouse, key domains covered | Real-time data products, self-serve access | |
| Data quality | Unknown quality, no monitoring | Quality rules for critical datasets, DQ dashboards | Automated quality enforcement, SLA-based targets | |
| Data labeling capability | No labeled data | Ad hoc labeling for specific projects | Labeling infrastructure, active learning pipelines | |
| Feature engineering | Manual, per-project | Shared feature libraries for some domains | Enterprise feature store, automated feature generation | |
| Data governance | No governance | Policies for sensitive data, access controls | Automated governance, lineage, consent management | |
| **Pillar Average** | | | | **/5.0** |

**Dimension 2: Infrastructure Readiness (Weight: 20%)**

| Sub-Dimension | Level 1: Ad Hoc | Level 3: Defined | Level 5: Optimizing | Score |
|---|---|---|---|---|
| Compute resources | Local machines only | Cloud GPU/TPU access, some ML infrastructure | Auto-scaling ML platform, cost-optimized compute | |
| ML platform | No platform | Experiment tracking, basic model serving | Full MLOps platform (training, registry, serving, monitoring) | |
| Development environment | Inconsistent local setups | Shared notebooks, version-controlled code | Reproducible environments, CI/CD for ML | |
| Data pipeline maturity | Manual data movement | Scheduled ETL, some streaming | Real-time feature pipelines, streaming ML | |
| **Pillar Average** | | | | **/5.0** |

**Dimension 3: Talent Readiness (Weight: 20%)**

| Sub-Dimension | Level 1: Ad Hoc | Level 3: Defined | Level 5: Optimizing | Score |
|---|---|---|---|---|
| AI/ML specialists | None | Small team (2-5), generalists | Specialized roles (ML eng, research, MLOps, AI PM) | |
| Data science skills | No data scientists | Junior/mid DS team, Kaggle-level | Senior DS + ML engineers, published research | |
| AI literacy (business) | No understanding of AI capabilities | Awareness training completed | Business teams ideate AI use cases independently | |
| Leadership AI fluency | AI is a buzzword | Leaders understand AI potential and limitations | AI integrated into strategic planning process | |
| **Pillar Average** | | | | **/5.0** |

**Dimension 4: Culture Readiness (Weight: 15%)**

| Sub-Dimension | Level 1: Ad Hoc | Level 3: Defined | Level 5: Optimizing | Score |
|---|---|---|---|---|
| Experimentation tolerance | Failure is punished | Pilot programs encouraged | Systematic experimentation, fail-fast culture | |
| Data-driven decision-making | Gut-feel dominant | Data consulted for major decisions | Data required for all decisions, AI augments judgment | |
| Change management | Resistance to automation | Structured change programs | Continuous adaptation, AI-augmented workforce embraced | |
| Cross-functional collaboration | Siloed teams | Some collaboration between data and business | Integrated squads, embedded AI in business processes | |
| **Pillar Average** | | | | **/5.0** |

**Dimension 5: Governance Readiness (Weight: 15%)**

| Sub-Dimension | Level 1: Ad Hoc | Level 3: Defined | Level 5: Optimizing | Score |
|---|---|---|---|---|
| AI ethics framework | None | Basic principles documented | Operationalized ethics review board, bias testing | |
| Model risk management | No oversight | Review for high-risk models | Automated model validation, drift detection, audit trail | |
| Regulatory compliance | Unaware of AI regulations | Monitoring AI regulatory landscape | Proactive compliance, regulatory engagement | |
| IP and data rights | Not considered | Basic assessment per project | Systematic IP strategy for AI assets | |
| **Pillar Average** | | | | **/5.0** |

**Overall AI Readiness Score:**

```
AI Readiness = (Data x 0.30) + (Infrastructure x 0.20) + (Talent x 0.20) +
               (Culture x 0.15) + (Governance x 0.15)
```

**Readiness Thresholds for Investment Scaling:**
- Score < 2.0: Focus on data and infrastructure foundations before AI projects
- Score 2.0-3.0: Pursue targeted pilots with strong data support
- Score 3.0-4.0: Scale proven use cases, build MLOps capability
- Score > 4.0: Pursue transformational AI, invest in cutting-edge capabilities

### 2. Use Case Identification and Prioritization

**Use Case Discovery Process:**

Start with business problems, not technology. For each business function, identify pain points and map potential AI solutions.

| Business Function | Pain Points | Potential AI Use Cases | AI Technique Category |
|---|---|---|---|
| Sales | Lead quality, forecasting accuracy | Lead scoring, forecast automation | Predictive ML |
| Marketing | Personalization, attribution | Content generation, customer segmentation | GenAI + Clustering |
| Operations | Manual processes, quality defects | Process automation, anomaly detection | Computer vision, NLP |
| Finance | Manual reconciliation, fraud | Fraud detection, automated close | Classification, NLP |
| HR | Recruiting efficiency, retention | Resume screening, attrition prediction | NLP, Predictive ML |
| Customer Service | Response time, resolution rate | Chatbot, case routing, sentiment analysis | NLP, GenAI |
| Product | Feature prioritization, UX | Recommendation engine, A/B optimization | Collaborative filtering |
| Supply Chain | Demand forecasting, inventory | Demand prediction, route optimization | Time series, optimization |

**Use Case Prioritization Matrix:**

Score each use case on two axes (1-5 each):

**Business Impact Score** =
  (Revenue Uplift x 0.30) + (Cost Reduction x 0.25) + (Risk Reduction x 0.20) +
  (Experience Improvement x 0.15) + (Strategic Alignment x 0.10)

**Feasibility Score** =
  (Data Readiness x 0.30) + (Technical Complexity Inverse x 0.25) +
  (Organizational Readiness x 0.20) + (Time to Value Inverse x 0.15) +
  (Regulatory Risk Inverse x 0.10)

**Priority Score** = Business Impact x Feasibility

| Use Case | Impact Score | Feasibility Score | Priority Score | Quadrant |
|---|---|---|---|---|
| | | | | Quick Win / Strategic / Moonshot / Deprioritize |

**Quadrant Classification:**
- **Quick Wins** (High Feasibility, Moderate Impact): Implement first for momentum and learning
- **Strategic Bets** (High Impact, High Feasibility): Core transformation initiatives
- **Moonshots** (High Impact, Low Feasibility): Invest in enablers, revisit in 12-18 months
- **Deprioritize** (Low Impact, Low Feasibility): Do not pursue

### 3. AI Use Case ROI Methodology

**ROI Calculation Framework:**

For each prioritized use case, quantify value using this structure:

| Value Driver | Measurement | Year 1 | Year 2 | Year 3 | Confidence |
|---|---|---|---|---|---|
| **Revenue uplift** | Incremental revenue from AI-driven actions | | | | H/M/L |
| **Cost savings** | FTE reduction, process efficiency, error reduction | | | | H/M/L |
| **Risk reduction** | Avoided losses, compliance cost avoidance | | | | H/M/L |
| **Experience improvement** | Customer satisfaction, NPS, retention improvement | | | | H/M/L |
| **Gross Benefit** | Sum of above | | | | |

| Cost Category | Year 1 | Year 2 | Year 3 | Notes |
|---|---|---|---|---|
| Data preparation and labeling | | | | Often 40-60% of total project cost |
| Model development (internal or vendor) | | | | |
| Infrastructure and compute | | | | |
| Integration and deployment | | | | |
| Ongoing monitoring and maintenance | | | | 15-25% of development cost annually |
| Change management and training | | | | |
| **Total Cost** | | | | |

```
Net Value = Gross Benefit - Total Cost
ROI = Net Value / Total Cost x 100%
Payback Period = Total Investment / Annual Net Value
```

### 4. Build vs. Buy vs. Partner Decision Framework

| Factor | Weight | Build | Buy (Vendor) | Partner | Score |
|---|---|---|---|---|---|
| Competitive differentiation | 20% | High: unique IP | Low: same tool as competitors | Medium: shared learning | |
| Time to value | 15% | 6-18 months | 1-3 months | 3-6 months | |
| Total cost (3 year) | 15% | High upfront, lower ongoing | Predictable, potentially high | Moderate | |
| Data privacy control | 15% | Full control | Vendor access required | Shared with partner | |
| Customization depth | 10% | Unlimited | Vendor roadmap dependent | Negotiable | |
| Talent requirement | 10% | Significant | Low | Moderate | |
| Maintenance burden | 10% | Full ownership | Vendor managed | Shared | |
| Vendor/partner risk | 5% | None | Lock-in, viability | Dependency, IP sharing | |
| **Weighted Total** | **100%** | | | | |

**Decision Rule:**
- Build when: AI is core differentiator, data is highly sensitive, unique problem space
- Buy when: Commodity AI capability, speed is critical, proven vendor solutions exist
- Partner when: Need domain expertise you lack, risk sharing preferred, co-development opportunity

### 5. Responsible AI Framework

**Six Pillars of Responsible AI:**

| Pillar | Principle | Implementation Requirements | Assessment Criteria |
|---|---|---|---|
| **Fairness** | AI systems do not discriminate against protected groups | Bias testing across demographic groups, disparate impact analysis | Statistical parity, equalized odds metrics |
| **Transparency** | Decisions are explainable to affected parties | Explainability methods (SHAP, LIME), model cards, decision audit trail | Stakeholders can understand why a decision was made |
| **Accountability** | Clear ownership for AI outcomes | Model owners assigned, escalation paths, human-in-the-loop for high-stakes | Every model has a named accountable person |
| **Privacy** | Personal data is protected throughout the AI lifecycle | Differential privacy, federated learning, data minimization, consent | Compliance with GDPR/CCPA, no unintended data exposure |
| **Safety** | AI systems perform reliably and fail gracefully | Testing for edge cases, adversarial robustness, kill switches | Defined failure modes, rollback capability |
| **Sustainability** | Environmental and social impact considered | Carbon footprint tracking, model efficiency optimization | Compute efficiency metrics, environmental reporting |

**AI Risk Classification:**

| Risk Level | Criteria | Governance Requirement |
|---|---|---|
| **Critical** | Affects life, liberty, financial stability, or legal rights | Ethics board review, external audit, human-in-the-loop mandatory |
| **High** | Significant financial or reputational impact | Senior review, bias testing, explainability required |
| **Medium** | Moderate business impact, limited individual effect | Standard review, monitoring, documentation |
| **Low** | Internal optimization, no direct individual impact | Self-service deployment with standard guardrails |

### 6. MLOps Maturity Model

| Capability | Level 1: Manual | Level 2: Automated | Level 3: CI/CD for ML | Level 4: Full MLOps | Current |
|---|---|---|---|---|---|
| Experiment tracking | Spreadsheets, notebooks | MLflow/W&B, manual logging | Automated experiment logging | Automated hyperparameter optimization | |
| Model versioning | File system, no versioning | Model registry (manual) | Automated versioning, lineage | Reproducible training pipelines | |
| Model deployment | Manual script execution | Containerized serving | CI/CD pipeline for models | Canary/shadow deployment, A/B testing | |
| Model monitoring | No monitoring | Basic accuracy tracking | Drift detection, performance alerts | Automated retraining triggers | |
| Feature management | Per-project features | Shared feature libraries | Central feature store | Real-time feature serving, lineage | |
| Data validation | No validation | Schema checks | Statistical data validation | Automated data quality gates | |
| Governance | No governance | Manual approval process | Automated model validation | Full audit trail, bias monitoring | |

### 7. Generative AI Strategy

**GenAI Use Case Categories:**

| Category | Examples | Risk Level | Data Requirement | Value Driver |
|---|---|---|---|---|
| **Content creation** | Marketing copy, reports, documentation | Medium | Training examples, brand guidelines | Productivity |
| **Code assistance** | Code generation, review, documentation | Medium | Codebase access, coding standards | Developer productivity |
| **Customer interaction** | Chatbots, email drafting, FAQ answers | High | Knowledge base, conversation logs | Customer experience |
| **Knowledge management** | Search, summarization, Q&A over docs | Medium | Document corpus, access controls | Decision speed |
| **Data analysis** | Natural language to SQL, insight generation | Medium | Database access, business context | Analyst productivity |
| **Process automation** | Document processing, classification, extraction | Medium | Labeled examples, process documentation | Operational efficiency |

**GenAI Risk Assessment:**

| Risk Category | Description | Mitigation |
|---|---|---|
| **Hallucination** | Model generates plausible but incorrect information | RAG architecture, source citations, human review for high-stakes |
| **Data leakage** | Sensitive data exposed through prompts or fine-tuning | Data classification, DLP, private deployments |
| **IP and copyright** | Generated content may infringe or be unprotectable | Clear policies on AI-generated content, legal review |
| **Bias amplification** | Models reproduce and amplify training data biases | Bias testing, diverse evaluation, guardrails |
| **Vendor dependency** | Over-reliance on single model provider | Multi-model strategy, abstraction layer |
| **Cost overrun** | Token costs scale unpredictably with adoption | Usage monitoring, cost allocation, caching strategies |

**GenAI Deployment Decision Tree:**
1. Is the use case customer-facing? If yes, require human-in-the-loop review
2. Does the use case involve regulated data? If yes, require private deployment (no third-party API)
3. Is factual accuracy critical? If yes, implement RAG with source verification
4. Is the use case high-volume? If yes, evaluate cost at scale before deployment
5. Could errors cause financial or reputational harm? If yes, implement guardrails and monitoring

### 8. AI Talent Strategy

**Talent Model Decision:**

| Approach | When to Use | Pros | Cons | Cost Profile |
|---|---|---|---|---|
| **Hire** | AI is long-term strategic capability | IP retention, deep integration | Competitive market, slow to build | High fixed cost |
| **Train** | Existing technical talent, specific domain needs | Cultural fit, domain knowledge | Time to proficiency, retention risk | Moderate |
| **Outsource** | Non-core AI, capacity overflow | Speed, flexibility | IP risk, integration friction | Variable |
| **Partner** | Novel capability, co-development opportunity | Shared risk, faster learning | Dependency, shared IP | Moderate-High |

**Core AI Team Roles (by maturity level):**

| Role | Responsibility | Hire at Level |
|---|---|---|
| AI/ML Product Manager | Use case prioritization, business requirements, ROI tracking | Level 2+ |
| Data Scientist | Model development, experimentation, analysis | Level 2+ |
| ML Engineer | Model productionization, pipeline development, MLOps | Level 3+ |
| AI/ML Architect | System design, platform strategy, technology selection | Level 3+ |
| AI Ethics/Governance Lead | Responsible AI framework, bias testing, compliance | Level 3+ |
| Research Scientist | Novel approaches, state-of-the-art advancement | Level 4+ |
| AI Product Designer | Human-AI interaction design, UX for AI products | Level 4+ |

### 9. AI Governance Framework

**Model Risk Management Process:**

```
Ideation → Data Assessment → Development → Validation → Deployment → Monitoring → Retirement
    |            |                |              |             |            |            |
 Business    Privacy &       Experiment     Bias &       Staged      Drift &      Archival &
 case review compliance     tracking &     accuracy     rollout     performance  documentation
             check          documentation  validation               monitoring
```

**Model Governance Requirements by Risk Level:**

| Governance Element | Low Risk | Medium Risk | High Risk | Critical Risk |
|---|---|---|---|---|
| Business case review | Self-serve | Manager approval | VP approval | Ethics board |
| Data privacy review | Checklist | Privacy team review | DPO sign-off | Legal review |
| Bias testing | Optional | Required (2 metrics) | Required (5+ metrics) | External audit |
| Explainability | Optional | Feature importance | Full explainability | Regulatory-grade |
| Human-in-the-loop | Not required | Sampling review | All high-confidence | All decisions |
| Monitoring | Basic metrics | Performance + drift | + Fairness metrics | + Real-time alerts |
| Review cadence | Annual | Quarterly | Monthly | Continuous |

### 10. Implementation Roadmap

**Three-Horizon Framework:**

| Horizon | Timeline | Focus | Example Initiatives |
|---|---|---|---|
| **H1: Quick Wins** | 0-6 months | Prove value, build capability | 2-3 pilot use cases, GenAI tools for productivity, data readiness |
| **H2: Scale** | 6-18 months | Industrialize, build platform | MLOps platform, 5-10 production models, AI governance |
| **H3: Transform** | 18-36 months | Differentiate, innovate | AI-native products, autonomous processes, industry-leading capability |

## Output Template

```markdown
# AI Strategy: [Organization Name]

**Prepared for**: [Stakeholder] | **Date**: [Date] | **Horizon**: [X]-Year Strategy

## Executive Summary

**AI Readiness Score**: [X.X] / 5.0
**Recommended Ambition Level**: [Follower / Fast Follower / Leader]

[3-5 sentence synthesis: business problems AI will solve, readiness gaps to close,
expected value from AI investments, and key risks to manage.]

### Readiness Snapshot
| Dimension | Current Score | Target (Year 1) | Target (Year 3) |
|---|---|---|---|
| Data Readiness | X.X | X.X | X.X |
| Infrastructure | X.X | X.X | X.X |
| Talent | X.X | X.X | X.X |
| Culture | X.X | X.X | X.X |
| Governance | X.X | X.X | X.X |
| **Overall** | **X.X** | **X.X** | **X.X** |

### Estimated Annual AI Investment: $[X]M - $[Y]M
### Projected 3-Year Value: $[X]M - $[Y]M (ROI: [X]%-[Y]%)

## 1. Prioritized Use Cases

### Quick Wins (0-6 months)
| Use Case | Business Impact | Feasibility | ROI | Investment |
|---|---|---|---|---|
| [Use Case 1] | [X]/5 | [X]/5 | [X]% | $[X] |

### Strategic Bets (6-18 months)
| Use Case | Business Impact | Feasibility | ROI | Investment |
|---|---|---|---|---|
| [Use Case 1] | [X]/5 | [X]/5 | [X]% | $[X] |

### Transformational Initiatives (18-36 months)
| Use Case | Business Impact | Feasibility | ROI | Investment |
|---|---|---|---|---|
| [Use Case 1] | [X]/5 | [X]/5 | [X]% | $[X] |

## 2. Build vs. Buy Decisions
[Per-use-case build/buy/partner recommendation with scoring]

## 3. Generative AI Strategy
**GenAI Readiness**: [Not Ready / Pilot Ready / Scale Ready]
[Use case mapping, risk assessment, deployment approach]

## 4. Responsible AI Framework
[Governance model, risk classification, implementation plan]

## 5. MLOps Roadmap
**Current MLOps Maturity**: Level [1-4]
[Platform strategy, capability build plan]

## 6. Talent Strategy
**Current AI Team Size**: [X] | **Target (Year 3)**: [X]
[Hiring plan, training program, partner strategy]

## 7. AI Governance
[Model risk management process, approval workflows, monitoring]

## Implementation Roadmap

### Phase 1: Foundation & Quick Wins (Months 1-6)
- [Initiative with owner, cost, success metric, dependency]

### Phase 2: Scale & Industrialize (Months 7-18)
- [Initiative with owner, cost, success metric, dependency]

### Phase 3: Transform & Differentiate (Months 19-36)
- [Initiative with owner, cost, success metric, dependency]

## Investment Summary

| Category | Year 1 | Year 2 | Year 3 | Total |
|---|---|---|---|---|
| Platform & Infrastructure | | | | |
| Talent (hire + train) | | | | |
| Vendor / Partner | | | | |
| Data Preparation | | | | |
| Governance & Compliance | | | | |
| **Total** | | | | |

## Risk Register
| Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|
| [Risk] | H/M/L | H/M/L | [Action] | [Role] |

## Success Metrics
| Metric | Baseline | Year 1 Target | Year 3 Target |
|---|---|---|---|
| AI readiness score | X.X | X.X | X.X |
| Models in production | X | X | X |
| AI-driven revenue/savings | $0 | $XM | $XM |
| Use case ROI (avg) | N/A | X% | X% |
| Employee AI adoption | X% | X% | X% |
```

## Quality Checks

- [ ] Strategy starts with business problems, not technology solutions.
- [ ] AI readiness assessed across all five dimensions with sub-dimension scoring.
- [ ] Use cases prioritized using Business Impact x Feasibility matrix with ROI estimates.
- [ ] ROI methodology applied to each prioritized use case with confidence levels.
- [ ] Build vs. buy vs. partner decision made per use case with scoring rationale.
- [ ] Responsible AI framework covers fairness, transparency, accountability, privacy, safety.
- [ ] GenAI strategy includes risk assessment and deployment decision criteria.
- [ ] MLOps maturity assessed and target state defined.
- [ ] Talent strategy addresses hire, train, outsource, and partner options.
- [ ] AI governance framework defines risk classification and approval workflows.
- [ ] Implementation roadmap uses three horizons with quick wins in first 6 months.
- [ ] Investment estimate provided as a range with year-by-year breakdown.
- [ ] All projections carry confidence levels (High/Medium/Low).
- [ ] Technology maturity model (1-5) applied consistently.
