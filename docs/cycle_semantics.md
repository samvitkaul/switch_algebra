# Cycle semantics — proposed baseline for review

Use integer cycle t and immutable start-of-cycle state. Evaluation computes a proposed delta; commit applies it atomically. No dependency on Python function-call order. The reference baseline intentionally fixes a small set of conventions before offering alternatives.

## Phase 1A baseline
- Arrivals offered in cycle t are admitted only if start-of-cycle queue capacity permits and become visible at t+1. At most one offered flit per input per cycle in baseline traffic; blocked offers remain with the source or are recorded explicitly as rejected by the test environment.
- Credits scheduled for visibility at t are applied to the start-of-cycle view before request evaluation. A credit consumed at t cannot be used again until t+L, with L≥1. Maintain an event ledger to distinguish reserved credits, downstream occupancy and return events as the model evolves.
- Static resolution and both SA arbitration stages are evaluated from the same snapshot. Both stages are combinational in the initial cycle model. No additional stage delay until a pipeline variant is specified.
- On committed SA grant, dequeue the exact selected head flit, decrement its downstream credit, update arbitration state and enqueue a departure event at t+D (D≥1). The baseline downstream sink returns credits exactly L cycles after grant, requiring L≥D; physical sink latency and return path can later be modeled explicitly. Pending departure events retain flit identity.
- Round-robin pointers at both stages advance on final committed grants, not intermediate nominations. This is a proposed policy, not a fairness guarantee. Fixed-priority and seeded random alternatives are required for comparison.
- Each input queue admits and removes only the events permitted by its capacity and the port bandwidth contract. No same-cycle full-queue bypass in baseline.

## Dynamic VA and deeper pipelines
New reservations become visible no earlier than the next cycle by default. When adding delays, specify exact visibility, resource reservation at grant time, event cancellation rules (none in non-speculative phase 1), and prevention of repeated scheduling of an in-flight head. Release semantics (tail departure versus tail credit) are explicit protocol choices requiring review. Multi-flit static VC sharing needs a packet ownership contract before implementation.

## Trace fields
Cycle, offered/admitted/blocked arrivals, queue occupancy, VA candidates/grants, SA candidates/intermediate winners/final grants, arbiter state, credit consumption/returns, ownership acquisition/release, flit IDs, departure events. Preserve deterministic canonical ordering. Record architecture, seed, initial state and simulator version.
