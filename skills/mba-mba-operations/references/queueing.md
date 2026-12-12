# Queueing — Why Lines Form

## The fundamental result
For any single-server queue with random arrivals and service, **average wait time grows non-linearly with utilization**. Specifically:

> Average wait ≈ (CV²_a + CV²_s)/2 × ρ/(1-ρ) × service time

Where:
- CV_a = coefficient of variation of inter-arrival time
- CV_s = coefficient of variation of service time
- ρ = utilization = arrival rate / capacity

The key insight: as ρ → 1, wait → ∞. **Running at 95% utilization is dramatically worse than 80%.**

## Three levers to reduce waits
1. **Reduce variability** (CV_a or CV_s) — appointment systems, standardized work, batched arrivals
2. **Reduce utilization** — add capacity, level demand
3. **Pool resources** — multiple servers sharing one queue beats parallel queues (Bank vs grocery checkout)

## Pooling intuition
Why does pooling help? When you have separate queues, one queue can be empty while another is overloaded. A single shared queue averages out variability. Mathematically, the effective CV drops with √(number of pooled servers).

## Psychological factors (Larson)
Even when wait is unavoidable, perceived wait is what matters:
- Occupied time feels shorter than unoccupied
- Pre-process waits feel longer than in-process
- Anxiety makes waits feel longer
- Uncertain waits feel longer than known
- Unexplained waits feel longer than explained
- Unfair waits feel longer than fair
- Solo waits feel longer than group

This is why grocery stores have express lanes, why airports show wait-time signs, why doctors' offices give estimates.

## PM / engineering ops applications
- **API rate limiting** — shapes arrival variability
- **Load balancers** — pool servers, dramatically reducing tail latency
- **Backpressure** — if downstream queue is full, fail fast or buffer at source
- **Autoscaling** — capacity adjusts to arrival rate
- **Retry storms** — well-meaning retries amplify variability and crash systems; use jittered exponential backoff

## Sizing rules of thumb
- For human-served queues with variability: **target 70-85% utilization**, not 95%+. The last 10-15% of utilization costs you 2-3x in wait.
- For batched / async tasks where wait doesn't matter: **target high utilization** (95%+), buffer in the queue
- For time-sensitive / customer-facing tasks: **add a buffer server** (or 2 for redundancy)

## Erlang C (call-center sizing)
Number of agents needed grows non-linearly with target service level. Tools (Erlang calculator) compute exact agent count for "answer 80% of calls in 20 seconds" given arrival rate and average call duration.

## Common errors
- Assuming linear scaling of wait with load
- Adding capacity instead of reducing variability (often cheaper to smooth demand)
- Designing for average load instead of peaks
- Not separating quick tasks from slow tasks (priority queues / express lanes)
- Pooling things that shouldn't be pooled (different skill requirements, different SLAs)
