# Phase 1A milestone 2 — static one-flit switch

This milestone adds a small reference switch around the finite allocation
algebra. It models one-flit packets only, with VOQs keyed by `(source,
destination, vc)`, static identity VC mapping, input-first separable switch
allocation, bounded downstream VC credits, and fixed logical delays.

## Cycle contract

`SwitchSimulator.evaluate` reads the current immutable `SwitchState` and
returns a `CycleProposal`. It does not mutate queues, credits, pending events,
or arbiter state. `commit` validates the proposal and returns a new simulator
state. `step` is only a convenience for evaluate followed by commit.

- An offer at cycle `t` is either admitted or explicitly blocked based on the
  start-of-cycle queue capacity. An admitted flit becomes visible in its VOQ at
  `t+1`; there is no same-cycle bypass.
- Credit returns scheduled for cycle `t` are applied before candidate
  evaluation. A credit consumed by a grant at `t` is not available again until
  its configured return event.
- A candidate is the head of a nonempty VOQ whose static downstream VC has a
  visible credit. Input arbitration selects at most one queue per source;
  output arbitration selects at most one of those per destination.
- A committed grant removes exactly the evaluated head flit, consumes one
  credit, schedules departure at `t+D`, and schedules the credit return at
  `t+L`. The implementation requires `L >= D >= 1`.
- Round-robin state is committed only with final grants. Intermediate input
  nominations do not advance a pointer.

Departure events retain flit identity and are reported when visible. Arrival,
credit-return, grant, block, and delivery data are retained in each cycle
proposal so a caller can build a deterministic trace without coupling traffic
generation to the simulator.

## Deliberate boundaries

The model does not implement dynamic VC resolution, packet ownership,
multi-flit packets, shared storage, multicast, traffic generators, or a
scenario/metrics harness. Those remain later roadmap milestones. Invalid
offers (unknown ports, forbidden sparse connectivity, unsupported VC, or more
than one offer per source in a cycle) are rejected as invalid input rather than
silently counted as blocked traffic.

The exact-trace tests cover one-flit visibility and departure, full-queue
blocking, incast, sparse connectivity, evaluate/commit purity, and delayed
credit reuse. The finite allocator's known limitation remains: input-first
separable allocation is safe and work-conserving within each fiber but is not a
maximum-cardinality matcher.
