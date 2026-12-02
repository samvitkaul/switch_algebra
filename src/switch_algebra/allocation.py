"""Input-first separable allocation."""

from collections.abc import Hashable, Iterable
from dataclasses import dataclass
from typing import Generic, TypeVar

from .fiber import FiberArbiter

E = TypeVar("E", bound=Hashable)
I = TypeVar("I", bound=Hashable)
O = TypeVar("O", bound=Hashable)
S = TypeVar("S")


@dataclass(frozen=True)
class AllocationResult(Generic[E]):
    requests: frozenset[E]
    intermediate: frozenset[E]
    grants: frozenset[E]


def input_first_separable_allocation(
    requests: Iterable[E],
    input_arbiter: FiberArbiter[E, I, S], output_arbiter: FiberArbiter[E, O, S],
    input_state: S, output_state: S,
) -> AllocationResult[E]:
    """Select inputs first, then arbitrate the nominated requests by output.

    States are deliberately not updated here. Callers commit final grants to each
    arbiter after accepting the result; intermediate nominations are not commits.
    """
    requested = frozenset(requests)
    nominated = input_arbiter.select(requested, input_state)
    grants = output_arbiter.select(nominated, output_state)
    return AllocationResult(requested, nominated, grants)


sep_if = input_first_separable_allocation
