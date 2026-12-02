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

__all__ = [
    "AllocationResult",
    "FiberArbiter",
    "FiniteIndexSpace",
    "FixedPriority",
    "RandomState",
    "ResourceMap",
    "RoundRobin",
    "RoundRobinState",
    "SeededRandom",
    "SparseRelation",
    "input_first_separable_allocation",
    "sep_if",
]
