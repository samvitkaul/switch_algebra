import pytest

from switch_algebra import (
    DynamicConfig,
    DynamicSwitchSimulator,
    FiniteIndexSpace,
    FixedPriority,
    Flit,
    RoundRobin,
    SeededRandom,
    SparseRelation,
    SwitchConfig,
)
from switch_algebra.dsel import (
    RR,
    DselValidationError,
    Fin,
    Priority,
    Random,
    StaticVC,
    complete,
    credit_check,
    credits,
    delay,
    dynamic_vc,
    egress,
    elaborate,
    feedback,
    fields,
    ingress,
    key,
    queues,
    relation,
    sep_if,
)


def architecture(policy=None, *, compatibility=None, reservation=2):
    ports, vcs = Fin(2, "P"), Fin(2, "V")
    transition = compatibility or relation(vcs, vcs, [(0, 0), (0, 1), (1, 1)])
    s, d, v, w = fields("s d v w")
    va = sep_if(key(s, d, v), key(d, w), policy or Priority())
    body = (
        ingress(queues(complete(ports), vcs), 2)
        >> delay(1)
        >> dynamic_vc(transition, allocator=va)
        >> delay(reservation)
        >> credit_check(d, w)
        >> sep_if(s, d, policy or Priority())
        >> delay(2)
        >> egress(ports)
    )
    return feedback(credits(depth=2, latency=3))(body)


def direct_dynamic(policy, *, seed=None):
    switch = SwitchConfig.square(2, vc_count=2, queue_capacity=2, credit_capacity=2,
                                departure_delay=2, credit_delay=3)
    compatibility = SparseRelation(
        FiniteIndexSpace((0, 1)), FiniteIndexSpace((0, 1)), [(0, 0), (0, 1), (1, 1)]
    )
    config = DynamicConfig(switch, compatibility, reservation_delay=2)
    return DynamicSwitchSimulator(
        config,
        va_input_policy=policy(config.va_keys()),
        va_output_policy=policy(config.va_keys()),
        sa_input_policy=policy(switch.queue_keys),
        sa_output_policy=policy(switch.queue_keys),
        seed=seed,
    )


@pytest.mark.parametrize(
    ("descriptor", "seed"),
    [(Priority(), None), (RR(), None), (Random(23), None)],
)
def test_dynamic_elaboration_matches_native_trace_and_state(descriptor, seed):
    elaborated = elaborate(architecture(policy=descriptor), seed=seed)
    native = direct_dynamic(SeededRandom if descriptor.kind == "seeded_random" else (
        RoundRobin if descriptor.kind == "round_robin" else FixedPriority
    ), seed=23 if descriptor.kind == "seeded_random" else seed)
    offers = [
        [Flit("a", 0, 1, 0), Flit("b", 1, 0, 1)],
        [],
        [Flit("c", 0, 0, 1)],
        [],
        [],
        [],
        [],
    ]
    for cycle_offers in offers:
        elaborated, left = elaborated.step(cycle_offers)
        native, right = native.step(cycle_offers)
        assert left == right
        assert elaborated.state == native.state


def test_dynamic_elaboration_preserves_sparse_compatibility_and_delay():
    sim = elaborate(architecture(reservation=3))
    assert sim.config.reservation_delay == 3
    assert sim.config.compatibility.pairs == frozenset({(0, 0), (0, 1), (1, 1)})


def test_dynamic_validation_rejects_static_vc_and_product_transition():
    ports, vcs = Fin(2), Fin(1)
    s, d, _v, w = fields("s d v w")
    static_body = (
        ingress(queues(complete(ports), vcs), 1)
        >> delay(1)
        >> StaticVC()
        >> delay(1)
        >> credit_check(d, w)
        >> sep_if(s, d)
        >> delay(1)
        >> egress(ports)
    )
    with pytest.raises(DselValidationError, match="DSEL002"):
        elaborate(feedback(credits(1, 1))(static_body))


def test_visible_reservation_occupies_va_resource_under_credit_starvation():
    switch = SwitchConfig.square(2, credit_capacity=1)
    compatibility = SparseRelation(FiniteIndexSpace((0,)), FiniteIndexSpace((0,)), [(0, 0)])
    simulator = DynamicSwitchSimulator(DynamicConfig(switch, compatibility))
    queue_a, queue_b = (0, 1, 0), (1, 1, 0)
    packet_b = (1, "B")
    state = simulator.state
    state = state.__class__(
        state.cycle,
        {**state.queues, queue_a: (Flit("a", 0, 1, 0),), queue_b: (Flit("b", 1, 1, 0, packet_id="B"),)},
        {**state.credits, (1, 0): 0},
        {**state.reservations, queue_b: ((1, 0), packet_b)},
        state.ownership,
        state.va_input_state,
        state.va_output_state,
        state.sa_input_state,
        state.sa_output_state,
        state.arrivals,
        state.departures,
        state.credit_returns,
        state.reservation_events,
    )
    simulator = DynamicSwitchSimulator(simulator.config, state=state)
    proposal = simulator.evaluate()
    assert all(request[0] != queue_a for request in proposal.va_requests)
