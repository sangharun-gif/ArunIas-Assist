---
name: change-management
version: 1.0.0
description: USE THIS SKILL when the user asks about change readiness, stakeholder analysis, communication plans, change impact assessment, adoption planning, resistance management, ADKAR, Kotter, Prosci, change governance, change agent networks, transition management, or organizational change of any kind. Also trigger for "change fatigue," "adoption metrics," "sponsor alignment," "stakeholder mapping," "readiness assessment," or any request to plan, execute, or sustain organizational change in transformation, M&A integration, restructuring, or digital programs.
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
# Change Management

## Required Inputs

| Input | Description | Required? |
|-------|-------------|-----------|
| Change description | What is changing (process, technology, structure, culture) | Yes |
| Scope and scale | Number of people affected, geographies, business units | Yes |
| Business case | Why the change is happening, expected benefits | Yes |
| Timeline | Target go-live or implementation milestones | Yes |
| Sponsor identification | Executive sponsor and leadership coalition | Yes |
| Stakeholder list | Key groups and individuals affected by the change | Recommended |
| Organizational context | Recent changes, change fatigue level, culture traits | Recommended |
| Current state documentation | Processes, systems, org structure being changed | Recommended |

## Execution Steps

### 1. Change Impact Assessment

Assess every dimension of impact to understand the full scope of disruption.

**Impact Assessment Matrix:**

| Dimension | Current State | Future State | Magnitude (1-5) | Groups Affected | Risk Level |
|-----------|--------------|-------------|-----------------|----------------|------------|
| Processes | [Description] | [Description] | | [Groups] | H/M/L |
| Technology | [Description] | [Description] | | [Groups] | H/M/L |
| Organization structure | [Description] | [Description] | | [Groups] | H/M/L |
| Roles & responsibilities | [Description] | [Description] | | [Groups] | H/M/L |
| Skills & competencies | [Description] | [Description] | | [Groups] | H/M/L |
| Culture & behaviors | [Description] | [Description] | | [Groups] | H/M/L |
| Performance metrics | [Description] | [Description] | | [Groups] | H/M/L |
| Reporting relationships | [Description] | [Description] | | [Groups] | H/M/L |

**Change Complexity Score:**

| Factor | Weight | Score (1-5) | Weighted |
|--------|--------|-------------|----------|
| Number of people affected | 20% | | |
| Degree of behavior change required | 25% | | |
| Number of concurrent changes | 15% | | |
| Organizational change history (inverse) | 15% | | |
| Time pressure | 10% | | |
| Strength of sponsorship | 15% | | |
| **Total Complexity Score** | **100%** | | **X.X / 5.0** |

Interpretation: 1.0-2.0 = Low complexity (light-touch CM); 2.1-3.5 = Moderate (structured CM program); 3.6-5.0 = High (intensive CM with dedicated team).

### 2. Change Readiness Assessment

**Organizational Readiness:**

| Readiness Factor | Assessment (1-5) | Evidence | Risk if Low |
|-----------------|-------------------|----------|-------------|
| Shared vision for change | | | |
| Leadership alignment | | | |
| Change history (positive) | | | |
| Available resources for change | | | |
| Cultural openness to change | | | |
| Middle management capability | | | |
| Employee trust in leadership | | | |
| Communication effectiveness | | | |

**Individual Readiness (sample by stakeholder group):**

| Stakeholder Group | Awareness | Desire | Knowledge | Ability | Reinforcement | Lowest Score |
|-------------------|-----------|--------|-----------|---------|---------------|-------------|
| Senior leaders | X/5 | X/5 | X/5 | X/5 | X/5 | [Barrier point] |
| Middle managers | X/5 | X/5 | X/5 | X/5 | X/5 | [Barrier point] |
| Frontline staff | X/5 | X/5 | X/5 | X/5 | X/5 | [Barrier point] |
| Support functions | X/5 | X/5 | X/5 | X/5 | X/5 | [Barrier point] |

The lowest-scoring ADKAR element per group is the **barrier point** -- all interventions must target this first.

### 3. ADKAR Model Application Framework

For each stakeholder group, design interventions targeting their specific barrier point:

| ADKAR Element | Objective | Key Interventions | Responsible | Timing |
|---------------|-----------|-------------------|-------------|--------|
| **Awareness** | Understand why change is necessary | Executive town halls, case for change document, burning platform data, peer benchmarks | Sponsor + Comms | Pre-launch, Week 1-4 |
| **Desire** | Personal motivation to support and participate | WIIFM messaging, manager coaching conversations, early adopter testimonials, address concerns | Managers + HR | Week 2-8 |
| **Knowledge** | Know how to change (skills, processes, tools) | Training programs, job aids, simulations, sandbox environments, knowledge base | L&D + Project | Week 6-16 |
| **Ability** | Demonstrated capability in new state | Practice time, coaching, go-live support, help desk, peer buddies | L&D + Ops | Week 12-24 |
| **Reinforcement** | Sustain the change long-term | Recognition programs, performance metrics, compliance audits, success stories | Managers + HR | Week 16+ ongoing |

### 4. Stakeholder Analysis Matrix

**Stakeholder Mapping (Influence x Impact):**

```
HIGH INFLUENCE
    |
    |  KEEP SATISFIED          KEY PLAYERS
    |  (High influence,        (High influence,
    |   Low impact)             High impact)
    |  Strategy: Engage,       Strategy: Manage closely,
    |  address concerns,       co-create, frequent
    |  leverage as allies      1:1 engagement
    |
    |--------------------------------------------
    |
    |  MONITOR                 KEEP INFORMED
    |  (Low influence,         (Low influence,
    |   Low impact)             High impact)
    |  Strategy: General       Strategy: Targeted comms,
    |  communications,         empathy, support,
    |  keep aware              training priority
    |
    |                                    HIGH IMPACT
```

**Stakeholder Register:**

| Stakeholder / Group | Current Position | Desired Position | Influence (1-5) | Impact (1-5) | Quadrant | Engagement Strategy | Owner |
|---------------------|-----------------|-----------------|-----------------|-------------|----------|-------------------|-------|
| [Name/Group] | Resistant / Neutral / Supportive / Champion | [Target] | | | [Quadrant] | [Specific actions] | [Name] |

Position targets: Move Resistant to Neutral; Neutral to Supportive; Supportive to Champion. Never leave Key Players below Supportive.

### 5. Resistance Management Framework

**Sources of Resistance and Mitigation:**

| Source of Resistance | Root Cause | Signals | Mitigation Strategy | Escalation Trigger |
|---------------------|-----------|---------|--------------------|--------------------|
| Loss of control | Reduced autonomy or decision rights | Passive non-compliance, workarounds | Involve in design; give choices within parameters | Refusal to participate |
| Uncertainty | Unclear personal impact | Questions, rumors, anxiety | Transparent FAQ, personal impact statements | Attrition spike |
| Competence concerns | Fear of inability to perform | Resistance to training, self-deprecation | Safe practice environments, coaching, gradual rollout | Performance decline |
| Loss of status/identity | Role or title changes | Vocal opposition, alliance-building | Role clarity, career path visibility, transition support | Organized opposition |
| Past failures | Previous changes failed | Cynicism, "this too shall pass" | Acknowledge history, show what is different, quick wins | Disengagement |
| Increased workload | Change on top of BAU | Complaints about bandwidth | Resource augmentation, scope sequencing, BAU relief | Burnout indicators |
| Values conflict | Change contradicts beliefs | Moral objections, principled refusal | Dialogue, find alignment, address legitimate concerns | Exit discussions |

### 6. Communication Plan

**Communication Planning Matrix:**

| Audience | Key Message | Channel | Frequency | Sender | Timing | Feedback Mechanism |
|----------|------------|---------|-----------|--------|--------|-------------------|
| Executive team | Strategic rationale, progress, decisions needed | Leadership meetings, 1:1 briefings | Bi-weekly | CEO/Sponsor | Pre-launch + ongoing | Direct dialogue |
| Middle managers | What it means for their teams, how to lead through change | Manager forums, toolkit | Weekly during transition | Sponsor + CM Lead | 4 weeks before launch | Manager Q&A sessions |
| Frontline employees | What is changing, why, WIIFM, timeline, support available | Town halls, email, intranet | Monthly pre; weekly during | Direct manager + Sponsor | 2 weeks before launch | Pulse surveys, open forums |
| External stakeholders | What they need to know, impact on them | Formal communications | As needed | Relationship owner | Per stakeholder plan | Account manager feedback |

**Message Architecture:**

| Phase | Core Narrative | Proof Points | Call to Action |
|-------|---------------|-------------|----------------|
| **Awareness** (Why) | "We must change because..." | Market data, competitive threats, customer feedback | "Learn about the change" |
| **Understanding** (What) | "Here is what is changing..." | Process maps, before/after, impact statements | "Attend the briefing" |
| **Commitment** (How) | "Here is how we will get there..." | Timeline, resources, support, quick wins | "Participate in training" |
| **Action** (Do) | "It is time to adopt..." | Go-live plan, support contacts, FAQs | "Start using the new process/system" |
| **Reinforcement** (Sustain) | "We are succeeding because..." | Adoption metrics, success stories, benefits realized | "Share your experience" |

### 7. Training Needs Assessment and Delivery Plan

| Role / Group | Skills Required | Current Proficiency | Gap | Training Method | Duration | Timing |
|-------------|----------------|--------------------|----|----------------|----------|--------|
| [Group] | [Skill] | [1-5] | [1-5] | Classroom / E-learn / OJT / Coaching | [Hours] | [When] |

**Delivery Approach by Gap Severity:**
- Gap of 1: Job aids and reference materials
- Gap of 2: E-learning modules with assessment
- Gap of 3: Instructor-led training with practice
- Gap of 4-5: Intensive bootcamp + coaching + extended support

### 8. Change Agent / Champion Network

**Network Design:**

| Element | Specification |
|---------|--------------|
| Ratio | 1 champion per 25-50 impacted employees |
| Selection criteria | Respected by peers, positive attitude, influence, willing to invest time |
| Time commitment | 10-20% of working time during transition |
| Reporting | To Change Management Lead, dotted line to local manager |
| Responsibilities | Gather feedback, answer questions, model new behaviors, flag resistance, celebrate wins |
| Support provided | Monthly champion meetings, early access to information, training, direct line to CM team |
| Recognition | Visible executive acknowledgment, development opportunity, champion certification |

### 9. Adoption Metrics and Measurement Framework

| Metric Category | Metric | Measurement Method | Target | Frequency |
|----------------|--------|-------------------|--------|-----------|
| **Speed** | Time to initial adoption | System usage / process compliance tracking | 80% within [X] weeks | Weekly |
| **Utilization** | Active usage rate | System logs / observation | 90%+ by month 3 | Weekly |
| **Proficiency** | Error / rework rate | Quality metrics, help desk tickets | Below [X]% by month 2 | Bi-weekly |
| **Compliance** | Process adherence rate | Audit, spot checks, manager assessment | 95%+ by month 6 | Monthly |
| **Sentiment** | Employee confidence score | Pulse survey (1-5 scale) | 3.5+ average | Monthly |
| **Business impact** | Benefits realization | KPIs linked to business case | Per business case targets | Monthly |
| **Sustainability** | Regression rate | Re-audit at 3, 6, 12 months post go-live | < 5% regression | Quarterly |

### 10. Sustainability Plan

Embedding change into BAU requires hardwiring new behaviors:

| Mechanism | Action | Owner | Timing |
|-----------|--------|-------|--------|
| **Processes** | Update SOPs, playbooks, and process documentation to reflect new state | Process owners | Within 30 days of go-live |
| **Systems** | Remove old system access, enforce new workflows, automate compliance | IT + Operations | At go-live |
| **Performance** | Integrate new behaviors into performance reviews and KPIs | HR + Managers | Next performance cycle |
| **Incentives** | Align bonuses, recognition, and rewards to reinforce new behaviors | HR + Finance | Next compensation cycle |
| **Structure** | Update org charts, RACI, decision rights to reflect new design | HR + Leadership | Within 60 days |
| **Onboarding** | Update new hire orientation to teach the changed state as the norm | HR + L&D | Within 90 days |
| **Governance** | Transition from change governance to operational governance | CM Lead + Ops | 90 days post go-live |

### 11. Quick Wins Identification and Sequencing

**Quick Win Criteria (must meet ALL):**
- Visible improvement within 30-60 days
- Low cost and low risk to implement
- Directly connected to the broader change
- Builds credibility and momentum
- Affects a meaningful number of stakeholders

**Quick Win Sequencing:**

| # | Quick Win | Stakeholder Group Benefited | Effort | Visibility | Target Date | Status |
|---|----------|----------------------------|--------|------------|-------------|--------|
| 1 | [Highest visibility, lowest effort first] | | L/M | H | | |
| 2 | | | | | | |
| 3 | | | | | | |

### 12. Change Governance Structure

| Governance Body | Composition | Cadence | Purpose |
|----------------|-------------|---------|---------|
| **Executive Steering Committee** | Sponsor, C-suite, BU leads | Monthly | Strategic decisions, budget, escalations, sponsor alignment |
| **Change Management Working Group** | CM Lead, workstream leads, HR, Comms | Weekly | Execution coordination, issue resolution, progress tracking |
| **Champion Network** | Change champions across the organization | Bi-weekly | Ground-level feedback, adoption support, resistance identification |
| **Integration with PMO** | CM Lead embedded in PMO governance | Per PMO cadence | Ensure CM activities are integrated with project milestones |

## Output Template

```markdown
# Change Management Plan: [Initiative Name]

**Sponsor:** [Name, Title]
**Change Lead:** [Name]
**Date:** [Date]
**Scope:** [X] employees across [X] BUs / geographies
**Go-Live Target:** [Date]

---

## 1. Executive Summary

[2-3 paragraphs: what is changing, why, scope, approach, critical success factors]

**Change Complexity Score:** [X.X / 5.0] -- [Low / Moderate / High]
**Organizational Readiness Score:** [X.X / 5.0] -- [Ready / Conditionally ready / Not ready]
**Primary ADKAR Barrier Point:** [Element] for [stakeholder group]

---

## 2. Change Impact Assessment

[Impact assessment matrix populated per Step 1]

---

## 3. Stakeholder Analysis

### Stakeholder Map
[Influence x Impact grid with named stakeholders]

### Engagement Plan
| Stakeholder | Position | Target | Strategy | Owner |
|-------------|----------|--------|----------|-------|
| | | | | |

---

## 4. ADKAR Intervention Plan

| Group | Barrier Point | Intervention | Timeline | Owner | Success Metric |
|-------|-------------- |-------------|----------|-------|---------------|
| | | | | | |

---

## 5. Communication Plan

[Communication matrix populated per Step 6]

### Key Messages by Phase
[Message architecture per phase]

---

## 6. Training Plan

[Training needs matrix populated per Step 7]

**Total Training Investment:** [X] hours per employee, $[X] total budget

---

## 7. Resistance Management Plan

[Top 5 resistance risks with mitigation strategies]

---

## 8. Change Champion Network

**Network Size:** [X] champions covering [X] employees (1:[ratio])
[Champion deployment plan]

---

## 9. Quick Wins Roadmap

[Sequenced quick wins per Step 11]

---

## 10. Adoption Metrics Dashboard

| Metric | Baseline | Month 1 | Month 3 | Month 6 | Target |
|--------|----------|---------|---------|---------|--------|
| | | | | | |

---

## 11. Sustainability Plan

[Mechanisms to embed change into BAU per Step 10]

---

## 12. Governance Structure

[Governance bodies, cadence, escalation paths per Step 12]

---

## 13. Risk Register

| Risk | Likelihood | Impact | Mitigation | Owner | Status |
|------|-----------|--------|------------|-------|--------|
| | H/M/L | H/M/L | | | |

---

## 14. Recommended Next Steps

1. [Immediate action with owner and deadline]
2. [Second action]
3. [Third action]
```

## Quality Checks

- [ ] Change complexity score is calculated and drives the intensity of the CM approach -- not one-size-fits-all
- [ ] ADKAR barrier points are identified per stakeholder group with targeted interventions -- not generic
- [ ] Stakeholder map uses influence x impact axes with specific engagement strategies per quadrant
- [ ] Communication plan specifies audience, message, channel, timing, sender, and feedback mechanism -- no gaps
- [ ] Resistance sources are mapped to root causes with escalation triggers defined
- [ ] Training plan links skill gaps to delivery methods with proficiency targets
- [ ] Change champion network has defined ratio, selection criteria, and support structure
- [ ] Adoption metrics include speed, utilization, proficiency, compliance, sentiment, and business impact
- [ ] Sustainability plan addresses all hardwiring mechanisms (processes, systems, performance, incentives, onboarding)
- [ ] Quick wins are sequenced by visibility and effort, with clear connection to the broader change
- [ ] Governance structure separates strategic (steering) from operational (working group) from ground-level (champions)
- [ ] Plan integrates with PMO and project timeline -- CM milestones align to project milestones
- [ ] Business case benefits are linked to adoption metrics so ROI can be tracked through change
