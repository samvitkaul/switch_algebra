from itertools import combinations

from switch_algebra import (
    DynamicConfig,
    DynamicSwitchSimulator,
    FiniteIndexSpace,
    Flit,
    SparseRelation,
    SwitchConfig,
)
from switch_algebra.dynamic_oracle import direct_input_first_va


def dynamic_config():
    switch = SwitchConfig.square(2, vc_count=2, queue_capacity=3, credit_capacity=2)
    compatibility = SparseRelation(
        FiniteIndexSpace((0, 1)), FiniteIndexSpace((0, 1)), [(0, 0), (0, 1), (1, 1)]
    )
    return DynamicConfig(switch, compatibility, reservation_delay=1)


def test_dynamic_va_reservation_is_delayed_then_sa_uses_same_interface():
    simulator = DynamicSwitchSimulator(dynamic_config())
    flit = Flit("f", 0, 1, 0)
    simulator, t0 = simulator.step([flit])
    assert t0.va_grants == frozenset()
    simulator, t1 = simulator.step([])
    assert t1.va_grants == {((0, 1, 0), 0)}
    assert t1.grants == frozenset()
    simulator, t2 = simulator.step([])
    assert t2.grants == {(0, 1, 0)}


def test_dynamic_va_matches_direct_independent_oracle():
    config = dynamic_config()
    simulator = DynamicSwitchSimulator(config)
    requests = frozenset(config.va_keys())
    expected = direct_input_first_va(requests, config.va_keys(), config.va_keys())
    actual = simulator.va_output.select(
        simulator.va_input.select(requests, simulator.state.va_input_state),
        simulator.state.va_output_state,
    )
    assert actual == expected


def test_dynamic_va_exhaustive_small_masks_match_direct_oracle():
    config = dynamic_config()
    simulator = DynamicSwitchSimulator(config)
    keys = config.va_keys()
    for size in range(len(keys) + 1):
        for subset in combinations(keys, size):
            requests = frozenset(subset)
            actual = simulator.va_output.select(
                simulator.va_input.select(requests, simulator.state.va_input_state),
                simulator.state.va_output_state,
            )
            assert actual == direct_input_first_va(requests, keys, keys)


def test_incompatible_vc_cannot_reserve():
    config = dynamic_config()
    incompatible = DynamicConfig(
        config.switch,
        SparseRelation(FiniteIndexSpace((0, 1)), FiniteIndexSpace((0, 1)), [(0, 0), (0, 1)]),
    )
    simulator = DynamicSwitchSimulator(incompatible)
    flit = Flit("f", 0, 1, 1)
    simulator, _t0 = simulator.step([flit])
    simulator, t1 = simulator.step([])
    assert t1.va_requests == frozenset()
