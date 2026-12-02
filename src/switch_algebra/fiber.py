"""Pure fiber operators and their commit-only arbitration state."""

import random
from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Generic, Protocol, TypeVar

from .finite import ResourceMap

E = TypeVar("E", bound=Hashable)
R = TypeVar("R", bound=Hashable)
R_contra = TypeVar("R_contra", bound=Hashable, contravariant=True)
S = TypeVar("S")


class Policy(Protocol[E, R_contra, S]):
    def select(self, resource: R_contra, candidates: frozenset[E], state: S) -> E: ...
    def commit(self, accepted: frozenset[E], state: S) -> S: ...


@dataclass(frozen=True)
class RoundRobinState(Generic[E, R]):
    next_by_resource: Mapping[R, E]


@dataclass(frozen=True)
class RandomState(Generic[R]):
    seed: int
    draws_by_resource: Mapping[R, int] = field(default_factory=dict)


class FixedPriority(Generic[E, R]):
    def __init__(self, order: Iterable[E]):
        self.order = tuple(order)
        if len(set(self.order)) != len(self.order):
            raise ValueError("priority order must be unique")
        self._rank = {item: i for i, item in enumerate(self.order)}

    def initial_state(self, resources: Iterable[R] = ()) -> None:
        del resources

    def select(self, resource: R, candidates: frozenset[E], state: None = None) -> E:
        del resource, state
        return min(candidates, key=lambda x: self._rank[x])

    def commit(self, accepted: frozenset[E], state: None = None) -> None:
        del accepted, state


class RoundRobin(Generic[E, R]):
    def __init__(self, order: Iterable[E]):
        self.order = tuple(order)
        if len(set(self.order)) != len(self.order):
            raise ValueError("round-robin order must be unique")
        self._rank = {item: i for i, item in enumerate(self.order)}

    def initial_state(self, resources: Iterable[R]) -> RoundRobinState[E, R]:
        if not self.order:
            raise ValueError("round-robin requires a nonempty order")
        return RoundRobinState({r: self.order[0] for r in resources})

    def select(self, resource: R, candidates: frozenset[E], state: RoundRobinState[E, R]) -> E:
        start = self._rank[state.next_by_resource[resource]]
        return min(candidates, key=lambda x: ((self._rank[x] - start) % len(self.order), self._rank[x]))

    def commit(self, accepted: frozenset[E], state: RoundRobinState[E, R]) -> RoundRobinState[E, R]:
        updated = dict(state.next_by_resource)
        for item in accepted:
            resource = self._resource_for_commit(item, state)
            index = self._rank[item]
            updated[resource] = self.order[(index + 1) % len(self.order)]
        return RoundRobinState(updated)

    def _resource_for_commit(self, item: E, state: RoundRobinState[E, R]) -> R:
        # FiberArbiter supplies the resource-aware commit path below.
        raise RuntimeError("use FiberArbiter.commit for round-robin state")


class SeededRandom(Generic[E, R]):
    def __init__(self, order: Iterable[E]):
        self.order = tuple(order)
        if len(set(self.order)) != len(self.order):
            raise ValueError("random policy order must be unique")
        self._rank = {item: i for i, item in enumerate(self.order)}

    def initial_state(self, seed: int, resources: Iterable[R] = ()) -> RandomState[R]:
        return RandomState(seed, {resource: 0 for resource in resources})

    def select(self, resource: R, candidates: frozenset[E], state: RandomState[R]) -> E:
        count = state.draws_by_resource.get(resource, 0)
        rng = random.Random(state.seed + count)
        ordered = sorted(candidates, key=lambda x: self._rank[x])
        return ordered[rng.randrange(len(ordered))]

    def commit(self, accepted: frozenset[E], state: RandomState[R]) -> RandomState[R]:
        raise RuntimeError("use FiberArbiter.commit for resource-aware state")


class FiberArbiter(Generic[E, R, S]):
    """Apply one policy independently to every nonempty resource fiber."""

    def __init__(self, resource_map: ResourceMap[E, R], policy: Policy[E, R, S]):
        self.resource_map = resource_map
        self.policy = policy
        policy_order = getattr(policy, "order", None)
        if policy_order is not None and set(policy_order) != set(resource_map.domain.elements):
            raise ValueError("policy order must contain exactly the resource-map domain")

    def initial_state(self, seed: int | None = None) -> S:
        resources = self.resource_map.resources
        if isinstance(self.policy, FixedPriority):
            return None  # type: ignore[return-value]
        if isinstance(self.policy, RoundRobin):
            return self.policy.initial_state(resources)  # type: ignore[return-value]
        if isinstance(self.policy, SeededRandom):
            if seed is None:
                raise ValueError("seed is required for seeded random arbitration")
            return self.policy.initial_state(seed, resources)  # type: ignore[return-value]
        raise TypeError("policy does not provide an initial state")

    def select(self, active: Iterable[E], state: S) -> frozenset[E]:
        selected = []
        for resource, candidates in self.resource_map.fibers(active).items():
            selected.append(self.policy.select(resource, candidates, state))
        return frozenset(selected)

    def commit(self, accepted: Iterable[E], state: S) -> S:
        accepted_set = frozenset(accepted)
        if not accepted_set <= set(self.resource_map.domain.elements):
            raise ValueError("accepted item is outside the resource-map domain")
        if len(accepted_set) != len({self.resource_map(item) for item in accepted_set}):
            raise ValueError("accepted set violates resource exclusivity")
        if isinstance(self.policy, RoundRobin):
            updated = dict(state.next_by_resource)  # type: ignore[union-attr]
            for item in accepted_set:
                resource = self.resource_map(item)
                index = self.policy._rank[item]
                updated[resource] = self.policy.order[(index + 1) % len(self.policy.order)]
            return RoundRobinState(updated)  # type: ignore[return-value]
        if isinstance(self.policy, SeededRandom):
            draws = dict(state.draws_by_resource)  # type: ignore[union-attr]
            for item in accepted_set:
                resource = self.resource_map(item)
                draws[resource] = draws.get(resource, 0) + 1
            return RandomState(state.seed, draws)  # type: ignore[return-value]
        return self.policy.commit(accepted_set, state)
