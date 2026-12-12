---
name: mba-operations
version: 1.0.0
description: Apply MBA-grade operations frameworks — Little's Law, bottleneck analysis, EOQ / safety stock, newsvendor, queueing, SPC, Lean/TPS, ops strategy — to design processes, optimize throughput, manage inventory, control quality, and align operations with business model. Use this skill when the user asks "where's the bottleneck," "how do we scale this process," "how much inventory should we hold," "what's our throughput," "is this process efficient," "should we batch or flow," "how do we reduce variability," "how do we cut lead time," or any process / supply chain / capacity / quality question. Triggers also include CPG co-pack and supply chain decisions, foodservice fulfillment design, and PM operational scaling questions.
sfia_categories:
  - development
sfia_levels:
  - 3
  - 4
acm_knowledge_areas:
  - SE
acm_bloom_level: apply
sre_practices:
  - automation
sources:
  - sfia8
  - acm-cs2023
  - google-sre
  - incident-io
---
# MBA Operations Frameworks

Operations is the discipline of turning inputs into outputs reliably, cheaply, and at the right speed and quality. This skill is an operations toolkit distilled from MBA operations and operations strategy courses.

## How to use this skill

Match the question to the lens:

| Question | Lens | Reference |
|---|---|---|
| What's our throughput / where's the bottleneck? | Process Flow + Little's Law | `references/process-flow.md` |
| How long will customers wait? | Queueing | `references/queueing.md` |
| How much inventory? When to reorder? | EOQ + Safety Stock + Newsvendor | `references/inventory.md` |
| How do we cut waste / lead time? | Lean / TPS | `references/lean-tps.md` |
| Does our ops match our strategy? | Ops Strategy (Hayes-Wheelwright) | `references/ops-strategy.md` |
| How do we reduce defects / variability? | SPC / Quality | `references/spc-quality.md` |

## The two laws to memorize

### Little's Law
> **Inventory = Throughput × Flow Time**
or  **Flow Time = Inventory / Throughput**

Holds for any stable process at steady state. Lets you compute the third quantity from any two.

### Theory of Constraints
> **The throughput of the whole system is limited by the slowest step (bottleneck).**

Improving non-bottlenecks doesn't help; you must elevate the bottleneck. Then the next step becomes the bottleneck. Repeat.

## Choose your operating model first
Hayes-Wheelwright product-process matrix:
- **Job shop** — high variety, low volume (custom)
- **Batch** — moderate variety, moderate volume
- **Assembly line** — low variety, high volume
- **Continuous flow** — single product, very high volume

Pick the operating model that fits your product mix; don't try to run all four with one process. A young CPG brand is often **batch** (multiple SKUs at modest volume per run); high-velocity SKUs may justify dedicated assembly-line runs.

## Variability is the enemy
The three sources of variability that destroy operations:
1. **Demand variability** — orders fluctuate
2. **Process variability** — cycle times fluctuate
3. **Supply variability** — input arrival fluctuates

The only ways to absorb variability:
- **Inventory** (capital cost + storage)
- **Capacity** (idle resources cost)
- **Time** (queueing → customer wait)

You always pay one of those three. The operations choice is **which** you'll pay, not whether.

## PM application
Most software "ops" questions are queueing:
- **Latency vs throughput** trade-offs
- **Capacity planning** (autoscaling, buffer)
- **Backpressure** when downstream is slower than upstream
- **Batch vs streaming** processing

Same laws apply: throughput limited by bottleneck; queues form when utilization → 100%; variability requires buffers (inventory, capacity, or time).

## Cross-skill calls
- For ops-driven cost advantage as strategy → **mba-strategy**
- For unit-economics framing of ops → **mba-finance**
- For execution / startup ops scaling → **mba-startup-launch**

## Output format

For ops questions:
1. **Map the process** — boxes (steps), arrows (flow), capacities, cycle times
2. **Compute** — utilization, throughput, flow time, WIP via Little's Law
3. **Identify bottleneck**
4. **Recommend** — elevate the bottleneck (capacity, faster process, batch vs flow change), reduce variability, or change demand pattern
5. **Predict** — what becomes the next bottleneck after the fix?

## Feedback Loop — Memory & Personalization

**At the start of every invocation:** Read `references/user-context.md`. Apply any listed preferences, standing context, and "not to do" items silently — do not announce you are doing this.

**Auto-capture (no prompt needed):** If the user:
- Corrects a recommendation ("actually, we prefer X")
- Overrides a framework choice ("skip Five Forces, use CAGE instead")
- Says "that's not how we do it" or "remember that [fact]"
- Provides standing context that will recur (team size, stage, hurdle rate, etc.)

→ Immediately append to `references/user-context.md` using format:
`[YYYY-MM-DD] Category: what was learned`
Then confirm briefly: "Got it — saved to memory."

**Manual capture (ask once after substantive responses):** After any non-trivial analysis, end with:
> "Anything from this I should remember for next time?"
If yes → append. If no → move on, do not ask again that session.

**Token efficiency:** Load ONLY the one reference file relevant to the specific question. Do not pre-load all references. The framework map at the top of this SKILL.md tells you which file to read.

