import pytest

from switch_algebra import (
    FiniteIndexSpace,
    FixedPriority,
    Flit,
    RoundRobin,
    SeededRandom,
    SparseRelation,
    SwitchConfig,
    SwitchSimulator,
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
    egress,
    elaborate,
    feedback,
    fields,
    ingress,
    queues,
    relation,
    sep_if,
    static_vc,
)


def architecture(connectivity=None, policy=None, *, depth=2, latency=3, departure=2):
    ports, vcs = Fin(2, "P"), Fin(1, "V")
    relation = connectivity or complete(ports)
    s, d, v, w = fields("s d v w")
    body = (
        ingress(queues(relation, vcs), depth)
        >> delay(1)
        >> static_vc(w=v)
        >> credit_check(d, w)
        >> sep_if(s, d, policy or Priority())
        >> delay(departure)
        >> egress(ports)
    )
    return feedback(credits(depth=depth, latency=latency))(body)


def direct_simulator(policy, *, seed=None):
    config = SwitchConfig.square(2, queue_capacity=2, credit_capacity=2,
                                departure_delay=2, credit_delay=3)
    return SwitchSimulator(
        config,
        input_policy=policy(config.queue_keys),
        output_policy=policy(config.queue_keys),
        seed=seed,
    )


@pytest.mark.parametrize(
    ("descriptor", "native", "seed"),
    [
        (Priority(), FixedPriority, None),
        (RR(), RoundRobin, None),
        (Random(17), SeededRandom, None),
    ],
)
def test_static_elaboration_matches_direct_backend(descriptor, native, seed):
    elaborated = elaborate(architecture(policy=descriptor), seed=seed)
    direct = direct_simulator(native, seed=17 if native is SeededRandom else seed)
    offers = [
        [Flit("a", 0, 1, 0), Flit("b", 1, 0, 0)],
        [],
        [Flit("c", 0, 0, 0)],
        [],
        [],
        [],
    ]
    for cycle_offers in offers:
        elaborated, left = elaborated.step(cycle_offers)
        direct, right = direct.step(cycle_offers)
        assert left == right
        assert elaborated.state == direct.state
    assert elaborated.config == direct.config


def test_sparse_static_elaboration_preserves_queue_order_and_connectivity():
    ports = Fin(2)
    sparse = SparseRelation(FiniteIndexSpace((0, 1)), FiniteIndexSpace((0, 1)), [(0, 1), (1, 1)])
    sim = elaborate(architecture(connectivity=relation(ports, ports, sparse.pairs)))
    assert sim.config.queue_keys == ((0, 1, 0), (1, 1, 0))


def test_independent_elaborations_do_not_share_runtime_state():
    first = elaborate(architecture(policy=RR()))
    second = elaborate(architecture(policy=RR()))
    first, _ = first.step([Flit("f", 0, 1, 0)])
    assert first.state != second.state
    assert second.state.cycle == 0


def test_static_validation_rejects_dynamic_vc_and_illegal_delay_order():
    ports, vcs = Fin(2), Fin(1)
    s, d, _v, w = fields("s d v w")
    bad_dynamic = feedback(credits(1, 1))(
        ingress(queues(complete(ports), vcs), 1)
        >> delay(1)
        >> StaticVC("not-identity")
        >> credit_check(d, w)
        >> sep_if(s, d)
        >> delay(1)
        >> egress(ports)
    )
    with pytest.raises(DselValidationError, match="DSEL004"):
        elaborate(bad_dynamic)
    bad_delay = feedback(credits(1, 2))(
        ingress(queues(complete(ports), vcs), 1)
        >> delay(2)
        >> static_vc()
        >> credit_check(d, w)
        >> sep_if(s, d)
        >> delay(1)
        >> egress(ports)
    )
    with pytest.raises(DselValidationError, match="DSEL003"):
        elaborate(bad_delay)
