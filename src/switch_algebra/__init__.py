"""Small, pure reference algebra for finite switch allocation."""

from .allocation import AllocationResult, input_first_separable_allocation, sep_if
from .analysis import (
    Comparison,
    compare_credit_rate,
    compare_random_selection,
    credit_rate_bound,
    independent_collision_expected_from_groups,
)
from .dynamic import (
    DynamicConfig,
    DynamicCycleProposal,
    DynamicRunResult,
    DynamicState,
    DynamicSwitchSimulator,
    run_dynamic_stimulus,
)
from .fairness import BoundedFairness, bounded_service_counts
from .fiber import (
    FiberArbiter,
    FixedPriority,
    RandomState,
    RoundRobin,
    RoundRobinState,
    SeededRandom,
)
from .finite import FiniteIndexSpace, ResourceMap, SparseRelation
from .properties import assert_safe
from .scenario import (
    RunResult,
    Scenario,
    Stimulus,
    replay,
    run_scenario,
    seeded_uniform_stimulus,
)
from .simulator import (
    ArrivalEvent,
    CreditReturnEvent,
    CycleProposal,
    DepartureEvent,
    Flit,
    SwitchConfig,
    SwitchSimulator,
    SwitchState,
)

__all__ = [
    "AllocationResult",
    "ArrivalEvent",
    "BoundedFairness",
    "Comparison",
    "CreditReturnEvent",
    "CycleProposal",
    "DepartureEvent",
    "DynamicConfig",
    "DynamicCycleProposal",
    "DynamicRunResult",
    "DynamicState",
    "DynamicSwitchSimulator",
    "FiberArbiter",
    "FiniteIndexSpace",
    "FixedPriority",
    "Flit",
    "RandomState",
    "ResourceMap",
    "RoundRobin",
    "RoundRobinState",
    "RunResult",
    "Scenario",
    "SeededRandom",
    "SparseRelation",
    "Stimulus",
    "SwitchConfig",
    "SwitchSimulator",
    "SwitchState",
    "assert_safe",
    "bounded_service_counts",
    "compare_credit_rate",
    "compare_random_selection",
    "credit_rate_bound",
    "independent_collision_expected_from_groups",
    "input_first_separable_allocation",
    "replay",
    "run_dynamic_stimulus",
    "run_scenario",
    "seeded_uniform_stimulus",
    "sep_if",
]
