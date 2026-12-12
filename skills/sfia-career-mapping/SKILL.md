---
name: sfia-career-mapping
description: "Map SFIA 8 skills to career pathways across IT disciplines. Use when planning skill development, role transitions, or team capability matrices. Covers 7 responsibility levels across 6 categories: Strategy & Architecture, Development, Testing, Operations, Security, and People."
version: 1.0.0
sfia_categories:
  - management
  - learning
  - strategy
  - development
  - testing
  - operations
  - security
sfia_levels:
  - 1
  - 2
  - 3
  - 4
  - 5
  - 6
  - 7
acm_knowledge_areas:
  - SP
  - SE
  - CS
  - IS
  - IAS
  - DS
  - AL
  - PL
  - SDF
acm_bloom_level: evaluate
sre_practices:
  - capacity-planning
  - postmortem-culture
  - toil-reduction
sources:
  - sfia8
  - acm-cs2023
  - google-sre
---

# SFIA Career Mapping

Bridge skill connecting **SFIA 8 Framework** to concrete IT career pathways. Enables individuals and managers to plan skill development, identify gaps, and design role transition roadmaps.

## The Problem

SFIA defines 100+ skills across 7 levels and 6 categories — but practitioners struggle to translate abstract skill definitions into:
- Which specific technologies to learn
- What portfolio projects demonstrate competency
- How to move from current role to target role
- What interview questions prove each level

## What This Skill Provides

### 1. Category → Career Track Mapping

| SFIA Category | Core Skills | Entry Roles (L1-L2) | Mid Roles (L3-L4) | Senior Roles (L5-L6) | Principal (L7) |
|---------------|-------------|---------------------|-------------------|----------------------|----------------|
| **Strategy & Architecture** | Enterprise Architecture, Solution Architecture, Innovation | Junior Architect, Business Analyst | Solution Architect, Technical Lead | Enterprise Architect, CTO Office | Chief Architect, VP Engineering |
| **Development** | Programming, Dev Practices, Code Review | Junior Dev, QA Engineer | Senior Dev, Tech Lead | Staff Engineer, Architect | Principal Engineer, Fellow |
| **Testing** | Test Design, Automation, Quality | QA Engineer, SDET | Test Architect, QA Lead | Quality Director | VP Quality |
| **Operations** | Incident Mgmt, Monitoring, Release | NOC, SysAdmin, DevOps | SRE, Platform Engineer | Platform Lead, Release Manager | VP Platform, SRE Director |
| **Security** | AppSec, NetSec, SecOps, GRC | Security Analyst | Security Engineer, Pentester | Security Architect, CISO Deputy | CISO, Security Fellow |
| **People** | Leadership, Coaching, Hiring | Team Lead, Mentor | Engineering Manager | Director, VP Engineering | CTO, CPO |

### 2. Level Descriptors with Concrete Evidence

**Level 1 (Follow):** Assists with defined tasks, learns basics
- *Evidence:* Completed tutorials, contributed to docs, fixed typos

**Level 2 (Assist):** Performs routine tasks under supervision
- *Evidence:* Merged PRs, wrote unit tests, debugged simple issues

**Level 3 (Apply):** Works independently on defined problems
- *Evidence:* Owned features, designed APIs, wrote integration tests

**Level 4 (Enable):** Designs solutions, guides others
- *Evidence:* Led projects, mentored juniors, defined patterns

**Level 5 (Ensure, Advise):** Sets direction for domain, influences org
- *Evidence:* Architected systems, drove standards, managed risk

**Level 6 (Initiate, Influence):** Shapes org strategy, cross-functional
- *Evidence:* Led transformations, defined platforms, hired leads

**Level 7 (Set Strategy, Inspire, Mobilise):** Enterprise scope
- *Evidence:* Set tech vision, reported to board, built culture

### 3. Skill Gap Analysis Template

```
Current Role: _______________  Target Role: _______________
Current Level: ___  Target Level: ___  Gap: ___ levels

Skill                          | Current | Target | Action
-------------------------------|---------|--------|--------
[SFIA Skill Code]              |    L3   |   L5   | Lead migration project
[SFIA Skill Code]              |    L2   |   L4   | Mentor 2 juniors + write RFC
```

### 4. Learning Path Generator

Input: Current skills (SFIA codes + levels) + Target role
Output: Prioritized 6-month learning plan with:
- Courses/certs (mapped to SFIA)
- Portfolio projects (one per target skill)
- Stretch assignments at work
- Interview prep questions per skill

## Usage

**For individuals:** "Map my current SFIA profile to Staff Engineer"
**For managers:** "Build capability matrix for 10-person platform team"
**For hiring:** "Define SFIA requirements for Security Architect role"

## Integration

Composes with:
- `acm-curriculum-navigator` → ACM knowledge areas to courses
- `sre-incident-runbook` → SRE practices to incident skills
- All skills tagged with `sfia_categories` and `sfia_levels`

## Sources

- SFIA 8 Framework (SFIA Foundation)
- ACM CS2023 Curriculum Guidelines
- Google SRE Workbook (Career Ladder chapter)
- Incident.io Career Framework