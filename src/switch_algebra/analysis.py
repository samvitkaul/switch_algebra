"""Small analytical bounds kept separate from simulation and traffic generation."""

import math
from collections.abc import Iterable
from dataclasses import dataclass


def independent_collision_expected_grants(groups: Iterable[Iterable[float]]) -> float:
    """Expected active resources when independent nominators target each resource.

    Each probability in a group is the probability that one source nominates
    that resource; the result is the sum of ``1 - product(1-p)`` over resources.
    """
    return sum(1.0 - math.prod(1.0 - p for p in group) for group in groups)


def independent_collision_expected_from_groups(groups: Iterable[Iterable[float]]) -> float:
    return independent_collision_expected_grants(groups)


def credit_rate_bound(credit_capacity: int, credit_return_delay: int) -> float:
    if credit_capacity < 0 or credit_return_delay < 1:
        raise ValueError("credit capacity must be nonnegative and delay positive")
    return min(1.0, credit_capacity / credit_return_delay)


@dataclass(frozen=True)
class Comparison:
    observed: float
    expected: float

    @property
    def difference(self) -> float:
        return self.observed - self.expected


def compare_random_selection(observed_grants: int, cycles: int, expected_per_cycle: float) -> Comparison:
    if cycles < 1 or expected_per_cycle < 0:
        raise ValueError("cycles must be positive and expected rate nonnegative")
    return Comparison(observed_grants / cycles, expected_per_cycle)


def compare_credit_rate(observed_grants: int, cycles: int, credit_capacity: int,
                        credit_return_delay: int) -> Comparison:
    if cycles < 1:
        raise ValueError("cycles must be positive")
    return Comparison(observed_grants / cycles,
                      credit_rate_bound(credit_capacity, credit_return_delay))
