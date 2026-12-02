from switch_algebra import (
    Scenario,
    Stimulus,
    SwitchConfig,
    SwitchSimulator,
    assert_safe,
    compare_credit_rate,
    compare_random_selection,
    credit_rate_bound,
    independent_collision_expected_from_groups,
    replay,
    run_scenario,
    seeded_uniform_stimulus,
)


def test_seeded_stimulus_and_json_replay_are_deterministic():
    config = SwitchConfig.square(2, queue_capacity=2, credit_capacity=2)
    first = seeded_uniform_stimulus(config, 8, 0.7, seed=19)
    second = seeded_uniform_stimulus(config, 8, 0.7, seed=19)
    assert first == second
    assert Stimulus.from_json(first.to_json()) == first
    assert first.digest == second.digest


def test_scenario_replay_preserves_trace_and_initial_state():
    config = SwitchConfig.square(2, queue_capacity=2, credit_capacity=2)
    stimulus = seeded_uniform_stimulus(config, 12, 0.5, seed=3)
    scenario = Scenario(SwitchSimulator(config), stimulus)
    first = run_scenario(scenario)
    second = replay(scenario)
    assert first.traces == second.traces
    assert first.final_simulator.state == second.final_simulator.state
    assert_safe(first)


def test_run_statistics_distinguish_offered_blocked_and_delivered():
    config = SwitchConfig.square(1, queue_capacity=1, credit_capacity=1)
    from switch_algebra import Flit
    flit_a = Flit("a", 0, 0, 0)
    flit_b = Flit("b", 0, 0, 0)
    result = run_scenario(Scenario(
        SwitchSimulator(config), Stimulus.from_cycles([[flit_a], [flit_b], [], []])
    ))
    assert result.offered_count == 2
    assert result.admitted_count == 1
    assert result.blocked_count == 1
    assert result.granted_count == 1
    assert result.delivered_count == 1
    assert result.admission_to_delivery_latencies() == (2,)


def test_analytical_helpers_are_explicit_bounds_not_simulator_predictions():
    assert independent_collision_expected_from_groups(((0.5, 0.5), (0.25,))) == 1.0
    assert credit_rate_bound(2, 3) == 2 / 3
    assert compare_random_selection(8, 4, 2.0).difference == 0.0
    assert compare_credit_rate(2, 3, 1, 2).expected == 0.5
