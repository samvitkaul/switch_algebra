# Existing Phase 1 implementation

Source paths below are relative to `src/switch_algebra/`. Review source and existing tests before changing interfaces.

| Module | Existing interface | DSEL role |
|---|---|---|
| finite.py | FiniteIndexSpace, SparseRelation, ResourceMap | Reuse ordered domains, relation validation and fiber grouping |
| fiber.py | FiberArbiter, FixedPriority, RoundRobin, SeededRandom | Bind policy descriptors to actual ordered request domain |
| allocation.py | input_first_separable_allocation, sep_if, AllocationResult | Reuse pure selection; retain commit semantics |
| simulator.py | SwitchConfig, SwitchSimulator, SwitchState, CycleProposal, Flit | Static lowering target |
| dynamic.py | DynamicConfig, DynamicSwitchSimulator, DynamicState, DynamicCycleProposal, run_dynamic_stimulus | Dynamic lowering target |
| scenario.py | Stimulus, Scenario, RunResult, run_scenario, replay, seeded_uniform_stimulus | Existing static experiment interface |
| analysis.py | credit_rate_bound, independent_collision_expected_from_groups, comparison helpers | Reuse analytical models |
| properties.py | assert_safe | Existing static trace checker, not full verification |
| fairness.py / dynamic_oracle.py | bounded_service_counts / direct_input_first_va | Existing bounded fairness and VA oracle |

`SwitchConfig` accepts ordered integer port and VC tuples, sparse connectivity, queue_capacity, credit_capacity, departure_delay and credit_delay. `DynamicConfig` wraps it with compatibility and reservation_delay. `SwitchSimulator` accepts input_policy, output_policy, seed and state; dynamic accepts separate VA and SA input/output policies, seed and state. Defaults are fixed priority. All four dynamic arbiter banks have distinct state slots.

Existing `tests/test_simulator.py`, `test_dynamic.py`, `test_ownership.py`, `test_scenario.py`, `test_finite.py`, `test_fiber.py`, `test_allocation.py`, `test_fairness.py` are regression anchors. `notebooks/switch_algebra_engineer_walkthrough.ipynb` is an example to extend, not replace. AGENTS.md requires micromamba sadev, make test and make check, plus explicit ordering and commit semantics.

Observed gaps to track separately: dynamic VA excludes pending reservation resources and owned VCs, but does not explicitly exclude all visible reservations whose head has not yet committed a non-tail SA grant. Investigate potential duplicate reservation under credit starvation with a directed test. Stimulus JSON currently drops packet_id and tail; static credit_stall_fraction includes ownership stalls; dynamic throughput counts grants whereas static counts deliveries. SeededRandom uses seed + per-resource draw count, so independent source choices cannot be assumed. Sparse uniform generator can encounter an empty destination set and derives order from relation pairs. These are source-review findings, not confirmed failing tests. Do not silently fix in DSEL lowering; isolate regression fixes with review.
