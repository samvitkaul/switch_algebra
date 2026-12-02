# Verification and experiment harness

Scenario = (architecture, initial state, external stimulus or seeded generator, duration, properties, metrics). Separate warmup, measurement and drain intervals. Save trace/replay inputs on failure; seed alone may not suffice across implementation changes.

## Safety checks on every committed transition
- Final grants are a subset of requests; at most one transfer per source and destination per cycle.
- Legal physical connectivity and VC compatibility; valid ownership and no illegal packet interleaving.
- Queue/credit bounds; credit consumption only on accepted transfer; no duplicate return events.
- Flit identity conservation: admitted = queued + in-flight + delivered (counting unique IDs, with initial state accounted for). No duplication, loss or intra-packet reordering.
- Credit conservation: available + outstanding credits = configured capacity per downstream VC under the baseline ledger.
- Deterministic replay under identical state, stimulus, policy and seed.

## Directed cases
| Case | Expected result under stated conditions |
|---|---|
| N=1, adequate credits | One flit/cycle after fill under saturation |
| Permutation traffic | N grants/cycle with all corresponding queues eligible |
| Incast | At most one grant/cycle to the contested output |
| Exhausted credits | No grant for that VC until return visible |
| One isolated saturated VC | Long-run rate min(1,B/L) under ideal baseline fixed return model |
| Sparse connectivity | Forbidden queues cannot generate transfers |
| Independent random selection | Mean grant count matches collision formula within sampling error |
| Two-stage collision example | Feasible but suboptimal grant set |
| Drain | All admitted flits delivered if progress assumptions hold |

## Property-based and exhaustive tests
Enumerate small request masks and arbiter states; compare sep_if against an independent direct implementation, not against an optimal matcher for equality. Hypothesis generates valid configurations, masks and event streams; shrink failures and save counterexamples. Check metamorphic port relabeling with transported priority orders/state and random streams, sparse vs dense masked representation, and independent subgraph decomposition with independent policies.

Liveness is conditional: do not assert starvation freedom merely because each arbiter is round robin. Search adversarial contention and report bounded-run counterexamples; finite testing is not a proof of eventual progress. Use maximum matching as a quality oracle on small instances, not a correctness oracle for sep_if.

## Metrics
Offered/admitted/delivered rates, throughput per port, latency from admission to departure (separately source waiting), quantiles and sample counts, occupancy, allocator efficiency relative to eligible maximum matching, credit stall fraction, fairness per queue/class. Define denominators and treatment of undelivered packets. Use repeated seeds and uncertainty estimates.
