from switch_algebra import (
    CreditReturnEvent,
    FiniteIndexSpace,
    Flit,
    SparseRelation,
    SwitchConfig,
    SwitchSimulator,
)


def run(simulator, offers):
    traces = []
    for offered in offers:
        simulator, trace = simulator.step(offered)
        traces.append(trace)
    return simulator, traces


def test_one_flit_exact_visibility_and_departure_trace():
    config = SwitchConfig.square(1, queue_capacity=1, credit_capacity=1,
                                departure_delay=2, credit_delay=3)
    flit = Flit("f0", 0, 0, 0)
    simulator = SwitchSimulator(config)
    simulator, t0 = simulator.step([flit])
    assert (t0.admitted, t0.candidates, t0.grants) == ((flit,), frozenset(), frozenset())
    simulator, t1 = simulator.step([])
    assert t1.candidates == {(0, 0, 0)}
    assert t1.grants == {(0, 0, 0)}
    assert simulator.state.credits[(0, 0)] == 0
    simulator, t2 = simulator.step([])
    assert t2.delivered == ()
    simulator, t3 = simulator.step([])
    assert t3.delivered == (flit,)
    simulator, t4 = simulator.step([])
    assert t4.visible_credit_returns == (CreditReturnEvent(4, (0, 0)),)
    assert simulator.state.credits[(0, 0)] == 1


def test_full_queue_blocks_without_same_cycle_bypass():
    config = SwitchConfig.square(1, queue_capacity=1, credit_capacity=1)
    first = Flit("first", 0, 0, 0)
    second = Flit("second", 0, 0, 0)
    simulator = SwitchSimulator(config)
    simulator, _ = simulator.step([first])
    simulator, trace = simulator.step([second])
    assert trace.blocked == (second,)
    assert trace.admitted == ()


def test_incast_has_at_most_one_grant_and_forbidden_sparse_queue_is_rejected():
    ports = (0, 1)
    connectivity = SparseRelation(FiniteIndexSpace(ports), FiniteIndexSpace(ports), [(0, 1), (1, 1)])
    config = SwitchConfig(ports, (0,), connectivity, queue_capacity=1, credit_capacity=2)
    simulator = SwitchSimulator(config)
    a = Flit("a", 0, 1, 0)
    b = Flit("b", 1, 1, 0)
    simulator, _ = simulator.step([a, b])
    simulator, trace = simulator.step([])
    assert trace.grants in ({(0, 1, 0)}, {(1, 1, 0)})
    try:
        simulator.step([Flit("illegal", 0, 0, 0)])
    except ValueError:
        pass
    else:
        raise AssertionError("forbidden sparse request was accepted")


def test_evaluate_is_pure_and_commit_is_required_for_visibility():
    config = SwitchConfig.square(1)
    flit = Flit("f", 0, 0, 0)
    simulator = SwitchSimulator(config)
    proposal = simulator.evaluate([flit])
    assert simulator.state.cycle == 0
    assert simulator.evaluate([]).candidates == frozenset()
    committed = simulator.commit(proposal)
    assert committed.state.cycle == 1
    assert committed.evaluate([]).candidates == {(0, 0, 0)}


def test_credit_return_is_not_visible_before_configured_delay():
    config = SwitchConfig.square(1, queue_capacity=2, credit_capacity=1,
                                departure_delay=1, credit_delay=3)
    first = Flit("first", 0, 0, 0)
    second = Flit("second", 0, 0, 0)
    _simulator, traces = run(SwitchSimulator(config), [[first], [], [second], [], [], []])
    assert traces[1].grants == {(0, 0, 0)}
    assert traces[2].candidates == frozenset()
    assert traces[3].candidates == frozenset()
    assert traces[4].grants == {(0, 0, 0)}
