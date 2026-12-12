# Lean / Toyota Production System

## The thesis
Operational excellence comes from **eliminating waste**, building in **quality at the source**, and **respecting people who do the work**. Lean is more philosophy than checklist.

## Seven (or eight) wastes — TIMWOODS
- **T**ransport — unnecessary movement of material
- **I**nventory — material waiting (capital, space, obsolescence risk)
- **M**otion — unnecessary movement of people
- **W**aiting — idle time at any step
- **O**ver-production — making more than needed
- **O**ver-processing — more steps / quality than required
- **D**efects — rework / scrap
- **S**kills — under-utilized human capability (the 8th, added later)

Walk a process and tag every minute against these. Often >90% is non-value-add.

## Two pillars of TPS
1. **Just-in-Time (JIT)** — produce only what's needed, when needed, in the quantity needed. Pulls from downstream demand using kanban signals.
2. **Jidoka** (autonomation) — automate intelligently, including the ability to stop on detection of a defect. "Stop the line." Quality at source, not inspection at end.

Plus: **Standardized work**, **Continuous improvement (Kaizen)**, **Heijunka (production leveling)**, and **Genchi Genbutsu (go-and-see)**.

## 5S workplace organization
1. **Sort** — keep what's needed, remove the rest
2. **Set in order** — a place for everything
3. **Shine** — clean and inspect
4. **Standardize** — make the routines visual and consistent
5. **Sustain** — discipline to keep it going

## Value Stream Mapping (VSM)
Map the entire flow of material + information from customer order to delivery. Mark:
- Process times (value-add)
- Wait/queue times (non-value-add)
- Inventory levels at each step
- Information flows

VSM exposes the gap between **lead time** and **value-add time**. Often the ratio is >50:1 — the bulk of time is waiting, not working.

Then design a future state with reduced waiting, smaller batches, leveled production, pull signals.

## Kanban
Visual signal (card, electronic flag) that authorizes the upstream step to make more. Limits work-in-process. Forces problems to surface (when something stops, the whole flow stops; you have to fix it).

## Single-Minute Exchange of Die (SMED)
Reduce changeover time between products from hours to minutes. Enables small batches and broader product mix without inventory penalty.

For a CPG brand using a co-packer: changeover between SKUs at co-pack costs runtime. SMED-style discipline (pre-stage materials, parallel changeover steps, standardized cleaning) extends co-pack effective capacity.

## Six Sigma overlap
Lean focuses on flow & waste; Six Sigma focuses on variability & defects. Combined as **Lean Six Sigma**:
- DMAIC (Define / Measure / Analyze / Improve / Control) for problem-solving
- Statistical tools (control charts, process capability) for variability
- Lean tools (VSM, kanban, 5S) for flow

## Lean for software / PM
- **Limit WIP** (kanban boards) — fewer concurrent threads → faster shipping
- **Eliminate handoff waste** — silos between PM/eng/QA/release create wait
- **Stop the line on bugs** — fix before adding new features
- **Pull from demand** (customer signal) rather than push from roadmap commitments
- **Standardize then improve** — repeating processes get documented and continuously refined

## Common errors
- Treating Lean as a project ("we did Lean") instead of a culture
- 5S without root-cause work — clean shop, same problems
- Tools without philosophy — kanban boards but everyone overloads them
- Cost-cutting in the name of Lean — Lean is about throughput and quality, not headcount
- Not engaging the people who do the work (Lean fails when imposed top-down)
