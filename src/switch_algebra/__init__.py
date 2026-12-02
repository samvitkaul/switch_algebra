"""Small, pure reference algebra for finite switch allocation."""

from .allocation import AllocationResult, input_first_separable_allocation, sep_if
from .fiber import (
    FiberArbiter,
    FixedPriority,
    RandomState,
    RoundRobin,
    RoundRobinState,
    SeededRandom,
)
from .finite import FiniteIndexSpace, ResourceMap, SparseRelation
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
    "CreditReturnEvent",
    "CycleProposal",
    "DepartureEvent",
    "FiberArbiter",
    "FiniteIndexSpace",
    "FixedPriority",
    "Flit",
    "RandomState",
    "ResourceMap",
    "RoundRobin",
    "RoundRobinState",
    "SeededRandom",
    "SparseRelation",
    "SwitchConfig",
    "SwitchSimulator",
    "SwitchState",
    "input_first_separable_allocation",
    "sep_if",
]
