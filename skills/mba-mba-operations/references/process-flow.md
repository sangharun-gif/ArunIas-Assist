# Process Flow Analysis & Little's Law

## Process flow basics
A **process** is a sequence of resources doing work on a flow unit (a customer, an order, a batch).

For each step, measure:
- **Activity time** — how long the step takes per unit (also called processing time)
- **Capacity** — units/hour the step can produce = (units per cycle × resources) / activity time
- **Demand rate** — what's coming into the system

**Bottleneck** = step with the lowest capacity (relative to demand).
**Throughput** = min(demand rate, capacity of bottleneck).
**Utilization** = throughput / capacity at each step.

## Little's Law
> **I = R × T**

- I = Inventory (work-in-process)
- R = Throughput rate
- T = Flow time

Pick any two; calculate the third.

**Example:** A coffee shop sells 60 customers / hour (R). Average customer is in the system 5 minutes = 1/12 hour (T). Then I = 60 × (1/12) = 5 customers in the shop on average.

This holds for *any stable system*: hospitals, factories, software queues, cash flows in a business (Cash Conversion Cycle = Cash / Daily Revenue).

## Cycle time vs flow time vs takt time
- **Cycle time** of a step = time between successive units leaving that step
- **Flow time** = total time a unit spends in the entire process (from arrival to departure)
- **Takt time** = max time per unit allowed to meet demand = (available time) / (demand rate)

If cycle time of any step > takt time → can't meet demand without changes.

## Theory of Constraints (Goldratt)
Five focusing steps:
1. **Identify** the constraint (bottleneck).
2. **Exploit** it — get every drop of throughput from it (no idle time, no defective units processed there).
3. **Subordinate** everything else to it — non-bottlenecks must serve the bottleneck.
4. **Elevate** it — invest to add capacity at the bottleneck (more equipment, more shifts, faster process).
5. **Return to step 1** — once you fix the old bottleneck, a new one emerges.

## Push vs Pull
- **Push** — produce based on forecast, push downstream regardless of demand → builds inventory if forecast is off
- **Pull (Kanban)** — produce only when downstream signals need → less inventory but vulnerable to disruptions

Pull works when variability is low. High variability → mix of pull (within stable bounds) + buffers.

## PM application
Software pipeline:

| Step | Capacity |
|---|---|
| Spec authoring | bottleneck if PMs are 1 |
| Eng | varies |
| Code review | often bottleneck |
| QA | often bottleneck |
| Release | sometimes bottleneck |

Find your shipping bottleneck before adding more engineers. Hiring engineers when QA is the constraint = more code waiting, not more shipped.

## Common errors
- "Add capacity everywhere" — wastes money on non-bottlenecks
- Computing utilization without identifying the bottleneck first
- Forgetting that variability changes effective capacity (a 100-unit/hr station with high variability behaves like 80-unit/hr)
- Optimizing local efficiency at the cost of system throughput (batching cycles to keep a non-bottleneck busy creates WIP that the bottleneck can't process)
