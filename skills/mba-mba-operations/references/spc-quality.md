# Statistical Process Control & Quality Management

## The principle
Variability is inherent in any process. Quality management is about **distinguishing signal from noise** — knowing when a process is operating normally (common-cause variability) vs out of control (special-cause).

Acting on common-cause variability as if it were special-cause = tampering = makes things worse. Missing real special-cause variability = letting defects propagate.

## Process Capability
Two concepts:
- **Process is in control** — variability is consistent with its statistical pattern
- **Process is capable** — its output meets specifications

A process can be in control (predictable) but incapable (predictable failures), or capable but out of control (sometimes good, sometimes bad).

> **Cpk = min[(USL − μ)/(3σ), (μ − LSL)/(3σ)]**

- USL / LSL = upper / lower spec limits
- μ = process mean, σ = process std dev
- Cpk ≥ 1.33 typically considered capable; Cpk ≥ 1.67 for stricter (food, pharma)
- Cpk < 1 = process can't reliably meet spec; redesign needed

## Control charts
Plot a process metric over time with center line and control limits (typically μ ± 3σ).

**In control:** points within limits, random pattern.

**Out of control signals (Western Electric rules):**
- Single point outside ±3σ
- 9 consecutive points on one side of mean (drift)
- 6 consecutive points trending in one direction
- 14 alternating up/down
- 2 of 3 outside ±2σ on the same side
- 4 of 5 outside ±1σ on the same side
- 15 within ±1σ (suspiciously low variability — measurement issue?)

When out of control: **investigate root cause** before adjusting.

## Six Sigma
Operating at six standard deviations from the mean to spec → 3.4 defects per million opportunities (DPMO). The discipline:

**DMAIC** for existing processes:
- **Define** — problem, customer, metric
- **Measure** — current state quantitatively
- **Analyze** — root causes
- **Improve** — design and implement
- **Control** — sustain via SPC

**DMADV** (or **DFSS**) for new designs:
- Define / Measure / Analyze / **Design** / **Verify**

## Root cause tools
- **5 Whys** — keep asking why until you reach a system cause, not a person to blame
- **Fishbone (Ishikawa)** — cause categories (people, process, materials, machines, methods, measurement, environment)
- **Pareto chart** — 80/20 — fix the few that cause the many
- **FMEA** — Failure Modes and Effects Analysis: list failure modes, score severity × occurrence × detection (RPN), prioritize by RPN

## PM / engineering analogue
SPC for software:
- Error rate, latency p95, deploy success rate, MTTR all have control limits
- Alerting that fires only on real signals (not common-cause noise)
- DMAIC works for performance regressions

## Quality cost model
- **Prevention** cost — design for quality, training, supplier development
- **Appraisal** cost — inspection, audits, testing
- **Internal failure** cost — scrap, rework
- **External failure** cost — returns, recalls, lost customers, brand damage

Investing earlier (prevention) is dramatically cheaper than catching defects later. The 1-10-100 rule: a $1 prevention investment saves $10 in appraisal or $100 in external failure.

For CPG, **external failure (recall) is existential** — invest disproportionately in prevention.

## Common errors
- Over-controlling — adjusting to every common-cause data point makes variance worse
- Under-controlling — letting drifts run until they become specification violations
- Confusing control with capability
- Treating quality as inspection ("100% inspection") instead of design + process control
- Punishing operators for variability instead of fixing the system
