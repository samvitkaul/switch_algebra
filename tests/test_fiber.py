from itertools import combinations

from hypothesis import given
from hypothesis import strategies as st

from switch_algebra import (
    FiberArbiter,
    FiniteIndexSpace,
    FixedPriority,
    RandomState,
    ResourceMap,
    RoundRobin,
    RoundRobinState,
    SeededRandom,
)


def subsets(values):
    values = tuple(values)
    return [frozenset(c) for n in range(len(values) + 1) for c in combinations(values, n)]


def test_fixed_priority_is_work_conserving_and_contractive_exhaustively():
    domain = FiniteIndexSpace(range(4))
    arbiter = FiberArbiter(ResourceMap(domain, {0: 0, 1: 0, 2: 1, 3: 1}), FixedPriority(range(4)))
    for active in subsets(domain.elements):
        selected = arbiter.select(active, None)
        assert selected <= active
        assert len(selected) == len(arbiter.resource_map.fibers(active))
        assert len({arbiter.resource_map(x) for x in selected}) == len(selected)


def test_round_robin_only_advances_on_commit():
    domain = FiniteIndexSpace(range(3))
    arbiter = FiberArbiter(ResourceMap(domain, {0: "r", 1: "r", 2: "r"}), RoundRobin(range(3)))
    state = arbiter.initial_state()
    assert arbiter.select({0, 1, 2}, state) == {0}
    assert arbiter.select({0, 1, 2}, state) == {0}
    next_state = arbiter.commit({0}, state)
    assert arbiter.select({0, 1, 2}, next_state) == {1}
    assert state == RoundRobinState({"r": 0})


def test_seeded_random_replays_without_mutating_state():
    domain = FiniteIndexSpace(range(5))
    arbiter = FiberArbiter(ResourceMap(domain, {x: "r" for x in domain.elements}), SeededRandom(range(5)))
    state = arbiter.initial_state(seed=17)
    first = arbiter.select(set(domain.elements), state)
    assert arbiter.select(set(domain.elements), state) == first
    assert arbiter.commit(first, state) == RandomState(17, {"r": 1})


def test_consistent_relabeling_preserves_fixed_priority_allocation():
    original = (0, 1, 2, 3)
    relabel = {0: "a", 1: "b", 2: "c", 3: "d"}
    left = {x: x // 2 for x in original}
    mapped_order = tuple(relabel[x] for x in original)
    mapped = {relabel[x]: left[x] for x in original}
    first = FiberArbiter(ResourceMap(FiniteIndexSpace(original), left), FixedPriority(original))
    second = FiberArbiter(ResourceMap(FiniteIndexSpace(mapped_order), mapped), FixedPriority(mapped_order))
    for active in subsets(original):
        assert {relabel[x] for x in first.select(active, None)} == second.select(
            {relabel[x] for x in active}, None
        )


@given(st.integers(min_value=0, max_value=5), st.integers(min_value=0, max_value=5))
def test_hypothesis_contractivity_and_exclusivity(nfibers, width):
    # The dimensions are deliberately small; this property covers empty and
    # repeated fibers without relying on an optimal matching oracle.
    n = min(nfibers * width, 8)
    domain = FiniteIndexSpace(range(n))
    mapping = {x: (x % max(nfibers, 1)) for x in domain.elements}
    arbiter = FiberArbiter(ResourceMap(domain, mapping), FixedPriority(domain.elements))
    active = {x for x in domain.elements if (x * 7 + width) % 3 != 0}
    selected = arbiter.select(active, None)
    assert selected <= active
    assert len(selected) == len(arbiter.resource_map.fibers(active))
    assert len({mapping[x] for x in selected}) == len(selected)
