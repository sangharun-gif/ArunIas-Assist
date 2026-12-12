---
name: sre-incident-runbook
description: "Execute Google SRE incident response practices: severity classification, runbook execution, postmortem culture, and blameless retrospectives. Use during live incidents, for runbook authoring, or post-incident learning. Covers 12 core SRE practices with severity matrix."
version: 1.0.0
sfia_categories:
  - operations
  - security
  - management
  - testing
sfia_levels:
  - 3
  - 4
  - 5
  - 6
acm_knowledge_areas:
  - OS
  - NC
  - SF
  - CY
  - SP
  - SE
  - IM
  - IS
acm_bloom_level: apply
sre_practices:
  - slo-sli
  - error-budgets
  - toil-reduction
  - monitoring
  - alerting
  - incident-response
  - postmortem-culture
  - capacity-planning
  - release-engineering
  - simplicity
  - automation
  - reliability
sources:
  - google-sre
  - sfia8
  - acm-cs2023
  - incident-io
---

# SRE Incident Runbook

Bridge skill operationalizing **Google SRE Practices** for incident response. Provides severity classification, runbook templates, communication protocols, and blameless postmortem framework. Used during live incidents, for runbook authoring, and post-incident learning.

## The Problem

Teams adopt "SRE" as a title but lack:
- Standardized severity levels with clear escalation paths
- Executable runbooks (not documentation)
- Blameless postmortem process that produces action items
- Error budget awareness in release decisions
- SLO/SLI definitions tied to user impact

## What This Skill Provides

### 1. Severity Classification Matrix

| Severity | User Impact | Response Time | Escalation | Comms Channel | Examples |
|----------|-------------|---------------|------------|---------------|----------|
| **SEV-0** | Total outage / data loss | Immediate | VP/CTO + all hands | War room (voice) + status page | DB down, region down, security breach |
| **SEV-1** | Major feature broken, >50% users | 15 min | IC Lead + Manager | War room + stakeholder updates | Payments down, auth broken, API 5xx |
| **SEV-2** | Degraded performance, <50% users | 1 hour | On-call + Team | Slack #incidents + ticket | Latency spike, partial feature fail |
| **SEV-3** | Minor issue, workaround exists | 4 hours | On-call | Slack #incidents | Bug in admin panel, non-critical job |

**Decision Rule:** If unsure, classify higher. Downgrade after investigation.

### 2. Incident Command System (ICS) Roles

| Role | Responsibilities | Authority |
|------|------------------|-----------|
| **Incident Commander (IC)** | Owns incident, makes decisions, coordinates | Can halt deployments, page anyone |
| **Communications Lead** | Status page, stakeholder updates, customer comms | Speaks for org externally |
| **Operations Lead** | Executes runbooks, mitigations, rollback | Runs commands in prod |
| **Investigation Lead** | Root cause analysis, logs, metrics | Queries any system |
| **Scribe** | Timeline, decisions, action items | Documents everything |

**Rotation:** IC = primary on-call. Others = volunteers or assigned by IC.

### 3. Runbook Template (Executable, Not Documentation)

```markdown
# Runbook: [Service] - [Failure Mode]
## Severity: SEV-[0-3] | Owner: [Team] | Last Tested: [Date]

### Prerequisites
- Access: [required roles/keys]
- Tools: [kubectl, gcloud, sql, etc.]
- Dependencies: [upstream services]

### Detection
- Alert: [alert name + link]
- SLI: [metric + threshold]
- Dashboard: [link]

### Mitigation Steps (ordered by speed/risk)
1. **Fastest/R safest**: [command] — [expected result] — [rollback if fails]
2. **Next**: [command] — [expected result]
3. **Last resort**: [command] — [requires IC approval]

### Verification
- [ ] SLI recovered: [metric + target]
- [ ] User-facing: [test URL + expected]
- [ ] Downstream: [dependent services checked]

### Escalation
- If not resolved in [X min]: Page [role/person]
- If data loss suspected: Immediate SEV-0 + Legal

### Post-Incident
- Postmortem due: [48 hours]
- Action items: [link to tracker]
```

### 4. Communication Protocol

**Internal (Slack #incidents):**
```
🚨 INCIDENT [SEV-X] - [Service] - [One-line summary]
IC: @person | Comms: @person | Ops: @person | Invest: @person
Started: [timestamp] | Status: Investigating/Mitigating/Monitoring/Resolved
Next update: [timestamp + 15/30/60 min]
```

**External (Status Page):**
- SEV-0/1: Update within 15 min, then every 30 min
- SEV-2: Update within 1 hour, then hourly
- Template: "We're investigating [issue]. Impact: [users/features]. ETA: [time]. Next update: [time]."

**Stakeholder Updates (Email/Slack):**
- SEV-0/1: Every 30 min to leadership
- Include: impact, mitigation status, ETA, decisions needed

### 5. Blameless Postmortem Process

**Timeline (48 hours):**
1. **0-1h:** Scribe exports timeline from Slack + monitoring
2. **1-4h:** IC drafts narrative (what happened, not who)
3. **4-24h:** All responders add context + "what I was thinking"
4. **24-48h:** Review meeting (30 min) → action items

**Postmortem Template:**
```markdown
# Postmortem: [INC-YYYYMMDD-XXX] - [Service] [SEV-X]

## Summary
- **Duration:** [Xh Ym] | **Impact:** [users/requests/revenue]
- **Root Cause:** [one sentence, technical]
- **Trigger:** [deploy/config change/traffic spike/dependency]

## Timeline (UTC)
[HH:MM] Event | [HH:MM] Detection | [HH:MM] IC assigned | [HH:MM] Mitigation | [HH:MM] Resolved

## Contributing Factors (systemic, not human)
- [ ] Insufficient monitoring/alerting
- [ ] Missing runbook / outdated runbook
- [ ] Single point of failure
- [ ] Inadequate capacity / no autoscaling
- [ ] Deployment process gap
- [ ] Dependency failure without fallback
- [ ] Knowledge silo / bus factor
- [ ] Technical debt known but unprioritized

## Action Items (SMART: Specific, Measurable, Assignable, Relevant, Time-bound)
| # | Action | Owner | Due | Priority | Link |
|---|--------|-------|-----|----------|------|
| 1 | Add alert on [metric] | @team | 1 week | P0 | [ticket] |
| 2 | Write runbook for [scenario] | @person | 2 weeks | P1 | [doc] |
| 3 | Refactor [component] for resilience | @team | 1 month | P2 | [RFC] |

## What Went Well
- [Detection worked | Runbook existed | Team collaborated | Rollback fast]

## Lessons Learned
- [Systemic insight applicable to other services]
```

### 6. Error Budget Integration

| SLO Target | Error Budget (Monthly) | Burn Rate Alert | Release Gate |
|------------|------------------------|-----------------|--------------|
| 99.9% | 43 min | 2% budget/hr → page | Block if <10% remaining |
| 99.95% | 21 min | 5% budget/hr → page | Block if <20% remaining |
| 99.99% | 4 min | 10% budget/hr → page | Block if <50% remaining |

**Release Decision:**
```
if (error_budget_remaining < threshold) {
  block_release("Error budget exhausted. Pay down with reliability work first.");
} else if (error_budget_remaining < 2*threshold) {
  warn_release("Budget low. Require IC approval for non-hotfix releases.");
} else {
  allow_release();
}
```

### 7. On-Call Handoff Checklist

- [ ] Active incidents + status + IC
- [ ] Upcoming deployments + risk
- [ ] Known alerts firing + context
- [ ] Capacity concerns (disk, CPU, quota)
- [ ] Recent changes (last 24h)
- [ ] Team availability (who's reachable)

## Usage

**During incident:** "Run SEV-1 protocol for payments API"
**Authoring runbooks:** "Create runbook for DB connection pool exhaustion"
**Post-incident:** "Facilitate blameless postmortem for INC-20240115-001"
**Planning:** "Calculate error budget for Q1 releases"

## Integration

Composes with:
- `sfia-career-mapping` → SRE practices to SFIA Operations/Security skills
- `acm-curriculum-navigator` → SRE topics to OS/NC/SF/CY KAs
- All skills tagged with `sre_practices`

## Sources

- Google SRE Workbook (Chapters: Incident Response, Postmortems, Error Budgets)
- Google SRE Practices (12 practices)
- SFIA 8 (Operations, Security, Management categories)
- ACM CS2023 (OS, NC, SF, CY, SE KAs)
- Incident.io Incident Management Guide
- PagerDuty Incident Response Documentation