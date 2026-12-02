# Roadmap

## Phase 1A — static VC, unicast
1. Finite spaces, sparse relations, fiber selection, fixed-priority, round-robin and seeded random policies. Exhaustive small allocation tests.
2. One-flit packets, static identity VC mapping, queues Q[s][d][v], sep_if SA, credit counters and fixed logical delays. Directed tests for exact cycle traces.
3. Scenario harness, seeded traffic, replay, properties and performance statistics. Compare analytical random-selection and credit bounds against simulations.
4. Multi-flit packets with explicit ownership and release semantics; no interleaving unless protocol explicitly permits. Review ownership policy before coding.

Exit criteria: safety tests, deterministic replay, exact directed traces, matched analytical experiments, documented limitations.

## Phase 1B — dynamic VC, unicast
Sparse VC transitions, competitive sep_if VA, packet-level reservations, configurable logical pipeline delays, fairness/counterexample analysis and static-versus-dynamic comparisons. Retain the same SA interface. Differential tests against a straightforward independent oracle.

## Phase 2 — multicast
Review destination-set representation, replication bandwidth, atomic versus fanout-split transfers, per-destination credits and residual destination state. Generalize resource incidence constraints and conservation tests. No implementation until phase 1 acceptance and a separate specification review.
