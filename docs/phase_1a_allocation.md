# Phase 1A finite-set allocation implementation notes

This milestone implements only finite index spaces, sparse relations, fiber
arbitration, and input-first separable allocation. It intentionally has no
queues, credits, packets, ownership, arrivals, or simulator state.

`FiniteIndexSpace` stores an explicit tuple order. `SparseRelation` stores a
validated finite set of pairs and exposes image/preimage projections. A
`ResourceMap` is total on its declared domain and computes sparse active fibers.

`FiberArbiter.select` is pure and returns one member of every nonempty fiber.
`commit` returns a new state; it never mutates the supplied state. Fixed
priority is stateless. Round-robin advances only for accepted final winners.
Seeded random uses a per-resource draw counter and a deterministic local PRNG,
so repeated evaluation from one state is identical. The policy order is
explicit model data rather than Python set iteration order.

`sep_if` composes an input arbiter and an output arbiter. Intermediate input
nominations are not committed. As specified, the result is contractive and
resource-exclusive, but need not be maximum-cardinality or maximal. The test
case `{(0,0),(0,1),(1,0)}` demonstrates a feasible two-edge matching can be
reduced to one edge when both input winners nominate the same output.

Ambiguity resolved for this milestone: “equivariance under relabeling” means
transporting the finite-space order, policy order, resource labels, and
per-resource arbiter state together. Relabeling only request labels while
leaving a priority or random order fixed is a different policy and need not be
equivariant. No fairness or starvation-freedom claim is made for finite tests.
