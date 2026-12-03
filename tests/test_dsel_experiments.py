from switch_algebra import (
    DynamicConfig,
    DynamicSwitchSimulator,
    FiniteIndexSpace,
    Flit,
    SparseRelation,
    SwitchConfig,
)
from switch_algebra.dsel import replay_matched, run_matched, summarize
from switch_algebra.scenario import Stimulus
from switch_algebra.simulator import SwitchSimulator


def simulators():
    switch = SwitchConfig.square(
        2,
        vc_count=1,
        queue_capacity=2,
        credit_capacity=2,
        departure_delay=1,
        credit_delay=2,
    )
    compatibility = SparseRelation(
        FiniteIndexSpace((0,)), FiniteIndexSpace((0,)), [(0, 0)]
    )
    return SwitchSimulator(switch), DynamicSwitchSimulator(
        DynamicConfig(switch, compatibility)
    )


def test_matched_run_and_replay_preserve_native_results():
    static, dynamic = simulators()
    stimulus = Stimulus.from_cycles(
        [[Flit("a", 0, 1, 0)], [], [Flit("b", 1, 0, 0)], []], seed=17
    )
    matched = run_matched(static, dynamic, stimulus)
    replayed = replay_matched(matched)

    assert replayed.stimulus == stimulus
    assert replayed.static.traces == matched.static.traces
    assert replayed.dynamic.traces == matched.dynamic.traces


def test_summary_keeps_grants_and_deliveries_distinct():
    static, dynamic = simulators()
    stimulus = Stimulus.from_cycles([[Flit("a", 0, 1, 0)], [], []])
    matched = run_matched(static, dynamic, stimulus)

    static_metrics = summarize(matched.static)
    dynamic_metrics = summarize(matched.dynamic)
    assert static_metrics.horizon == dynamic_metrics.horizon == 3
    assert static_metrics.offered_count == dynamic_metrics.offered_count == 1
    assert static_metrics.grant_count == dynamic_metrics.grant_count
    assert static_metrics.delivery_count <= static_metrics.grant_count
    assert dynamic_metrics.delivery_count <= dynamic_metrics.grant_count
    assert static_metrics.grant_rate == static_metrics.grant_count / 3
    assert dynamic_metrics.delivery_rate == dynamic_metrics.delivery_count / 3
