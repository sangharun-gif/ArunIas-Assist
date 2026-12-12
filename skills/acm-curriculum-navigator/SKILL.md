---
name: acm-curriculum-navigator
description: "Navigate ACM CS2023 knowledge areas to learning resources, certifications, and portfolio projects. Use when designing curricula, planning self-study, or mapping course requirements to industry skills. Covers 18 knowledge areas with Bloom's taxonomy levels."
version: 1.0.0
sfia_categories:
  - learning
  - development
  - strategy
  - data
sfia_levels:
  - 2
  - 3
  - 4
  - 5
acm_knowledge_areas:
  - AL
  - AR
  - CN
  - CS
  - CY
  - DS
  - GV
  - HCI
  - IAS
  - IM
  - IS
  - NC
  - OS
  - PBD
  - PD
  - PL
  - SDF
  - SE
  - SF
  - SP
acm_bloom_level: analyze
sre_practices:
  - toil-reduction
  - automation
  - monitoring
sources:
  - acm-cs2023
  - sfia8
  - google-sre
---

# ACM Curriculum Navigator

Bridge skill connecting **ACM CS2023 Knowledge Areas** to concrete learning resources, industry certifications, and portfolio projects. Enables curriculum designers, self-learners, and hiring managers to translate academic requirements into job-ready skills.

## The Problem

ACM CS2023 defines 18 knowledge areas with 100+ topics — but students and practitioners struggle with:
- Which MOOCs/certs actually cover each topic
- What portfolio project proves competency in each area
- How to sequence learning (prerequisites → advanced)
- How to map course syllabi to interview requirements

## What This Skill Provides

### 1. Knowledge Area → Resources Mapping

| KA Code | Knowledge Area | Core Topics | Top Certifications | Portfolio Projects | Prereq KAs |
|---------|----------------|-------------|-------------------|-------------------|------------|
| **AL** | Algorithms & Complexity | Sorting, graphs, DP, NP-completeness | LeetCode, CP certs | Implement 10 algos + visualizer | SDF, DS |
| **AR** | Architecture & Organization | ISA, pipelining, cache, parallel | CompArch certs | Simulate 5-stage pipeline | SF, SDF |
| **CN** | Computational Science | Numerical methods, simulation | HPC certs | Physics engine / ML optimizer | AL, DS |
| **CS** | Cross-Cutting Concepts | Ethics, security, professionalism | (ISC)² CISSP | Ethics case study + policy doc | SP, CY |
| **CY** | Cybersecurity | Crypto, netsec, appsec, forensics | Security+, CEH, OSCP | CTF writeups + vuln report | NC, OS, PL |
| **DS** | Data Science | Stats, ML, viz, big data | AWS ML, GCP Data, TF | End-to-end ML pipeline + dashboard | AL, PL, IM |
| **GV** | Graphics & Visualization | Rendering, animation, VR/AR | Unity/Unreal certs | Real-time renderer / game demo | AL, AR, PL |
| **HCI** | Human-Computer Interaction | UX research, usability, accessibility | NN/g UX, CPUX | Full design system + user study | SP, GV, PL |
| **IAS** | Information Assurance & Security | Risk, policy, compliance | CISM, CRISC | Security audit + remediation plan | CY, SP, IM |
| **IM** | Information Management | DB design, SQL, NoSQL, warehousing | MongoDB, AWS DB, Snowflake | Data pipeline + warehouse | DS, PL, OS |
| **IS** | Intelligent Systems | Search, reasoning, ML, NLP, vision | TF, PyTorch, HF certs | Fine-tuned model + eval suite | AL, DS, PL |
| **NC** | Networking & Communication | TCP/IP, routing, wireless, 5G | CCNA, CCNP, CWNA | Network simulator / config lab | OS, AR, SF |
| **OS** | Operating Systems | Processes, scheduling, memory, FS | Linux+ , RHCE | Kernel module / container runtime | AR, SF, PL |
| **PBD** | Platform-Based Development | Mobile, web, cloud, embedded | AWS/Azure/GCP certs | Full-stack deployed app | PL, SDF, SE |
| **PD** | Parallel & Distributed Computing | Concurrency, MPI, MapReduce, actors | Cloud certs | Distributed task queue / consensus | OS, AL, AR |
| **PL** | Programming Languages | Paradigms, types, compilation, runtime | Language-specific | Compiler / interpreter / DSL | SDF, AL, SE |
| **SDF** | Software Dev Fundamentals | Git, testing, CI/CD, design patterns | GitHub, GitLab, Agile | Collaborative project with CI | (foundational) |
| **SE** | Software Engineering | Requirements, architecture, testing, DevOps | AWS DevOps, CKAD | Microservices system + docs | SDF, PL, SP |
| **SF** | Systems Fundamentals | Virtualization, containers, clouds | Docker, K8s, Terraform | IaC repo + GitOps pipeline | OS, AR, NC |
| **SP** | Social Issues & Professional Practice | Ethics, IP, privacy, sustainability | (ISC)², IAPP | Policy brief + compliance check | CS, CY, IAS |

### 2. Bloom's Taxonomy → Assessment Types

| Bloom Level | Cognitive Process | Assessment Format | Portfolio Evidence |
|-------------|-------------------|-------------------|-------------------|
| **Remember** | Recall facts | MCQ, flashcards | Anki deck / cheat sheet |
| **Understand** | Explain concepts | Short answer, diagram | Blog post / tutorial |
| **Apply** | Use in new context | Coding exercise, lab | Working implementation |
| **Analyze** | Break down, compare | Case study, design review | Architecture decision record |
| **Evaluate** | Judge, critique | Code review, trade-off doc | RFC / design doc |
| **Create** | Synthesize, invent | Capstone project, research | Novel system / open-source lib |

### 3. Curriculum Designer Tools

**Semester Planner:** Input target roles + available weeks → outputs course sequence with KA coverage %
**Gap Analyzer:** Input transcript + target role → missing KAs + recommended electives
**Project Generator:** Input KA + Bloom level → project spec with rubric + starter code

### 4. Self-Learner Path Builder

```
Goal: "Become ML Engineer in 6 months"
1. Audit current KA coverage (from past courses/projects)
2. Identify gaps: IS (ML/DL), DS (stats), AL (optimization)
3. Generate weekly plan:
   Week 1-2: AL → Graph algos + optimization (Apply)
   Week 3-4: DS → Stats + viz + SQL (Apply/Analyze)
   Week 5-8: IS → ML fundamentals + 3 projects (Create)
   Week 9-12: IS → DL + NLP/CV specialization (Create)
   Week 13-16: SE/DE → MLOps + deployment (Create)
   Week 17-24: Capstone + interview prep
4. Track: weekly Bloom level progression
```

## Usage

**For curriculum committees:** "Map CS2023 to our 4-year program"
**For bootcamps:** "Design 16-week full-stack curriculum with KA coverage"
**For self-learners:** "I know Python — what's my optimal path to ML Engineer?"
**For hiring:** "Define KA requirements for Senior Backend Engineer"

## Integration

Composes with:
- `sfia-career-mapping` → SFIA skills to ACM KAs (bidirectional)
- `sre-incident-runbook` → SRE practices to OS/NC/SF KAs
- All skills tagged with `acm_knowledge_areas` and `acm_bloom_level`

## Sources

- ACM CS2023 Computer Science Curricula
- SFIA 8 Framework (skill level mapping)
- Google SRE Workbook (production systems topics)
- Bloom's Taxonomy (assessment design)