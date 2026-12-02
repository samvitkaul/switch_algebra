"""Bounded fairness observations; these are diagnostics, not liveness proofs."""

from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class BoundedFairness:
    service_counts: Mapping[Hashable, int]
    observed_span: int

    @property
    def max_minus_min(self) -> int:
        if not self.service_counts:
            return 0
        values = self.service_counts.values()
        return max(values) - min(values)


def bounded_service_counts(
    grants_by_cycle: Iterable[Iterable[Hashable]],
    subjects: Iterable[Hashable],
) -> BoundedFairness:
    counts = {subject: 0 for subject in subjects}
    cycles = 0
    for grants in grants_by_cycle:
        cycles += 1
        for subject in grants:
            if subject in counts:
                counts[subject] += 1
    return BoundedFairness(counts, cycles)
