"""D2 static DSEL validation and lowering into the existing simulator."""

from __future__ import annotations

from collections.abc import Iterable
from typing import cast

from .fiber import FixedPriority, RoundRobin, SeededRandom
from .finite import FiniteIndexSpace, SparseRelation
from .ir import (
    Arb,
    CreditCheck,
    Delay,
    DselValidationError,
    Egress,
    Feedback,
    Field,
    Fin,
    Ingress,
    PolicySpec,
    Relation,
    RelationProduct,
    Seq,
    StaticVC,
    normalize,
)
from .simulator import SwitchConfig, SwitchSimulator, SwitchState


def _require_fin(value: object, path: str) -> Fin:
    if not isinstance(value, Fin):
        raise DselValidationError("DSEL001", path, "initial backend requires an integer Fin domain")
    return value


def _require_field(value: object, expected: str, path: str) -> None:
    if not isinstance(value, Field) or value.name != expected:
        raise DselValidationError("DSEL007", path, f"expected field {expected!r}")


def _bind_policy(spec: PolicySpec, order: tuple[object, ...], path: str):
    if spec.order is not None and tuple(spec.order) != order:
        raise DselValidationError("DSEL005", path, "policy order must equal the backend request order")
    if spec.kind == "fixed_priority":
        return FixedPriority(order)
    if spec.kind == "round_robin":
        return RoundRobin(order)
    if spec.kind == "seeded_random":
        return SeededRandom(order)
    raise DselValidationError("DSEL005", path, "unknown policy descriptor", spec.kind)


def _random_seed(specs: Iterable[PolicySpec], seed: int | None, state: SwitchState | None) -> int | None:
    declared = {spec.seed for spec in specs if spec.kind == "seeded_random" and spec.seed is not None}
    if len(declared) > 1:
        raise DselValidationError("DSEL005", "policy", "random policy seeds must agree")
    if seed is not None:
        return seed
    if declared:
        return next(iter(declared))
    if any(spec.kind == "seeded_random" for spec in specs) and state is None:
        raise DselValidationError("DSEL005", "policy", "seed is required for seeded random elaboration")
    return None


def elaborate(
    expr: object,
    *,
    seed: int | None = None,
    state: SwitchState | None = None,
) -> SwitchSimulator:
    """Validate the supported static grammar and instantiate ``SwitchSimulator``."""
    if not isinstance(expr, Feedback):
        raise DselValidationError("DSEL002", "root", "static architecture must have one feedback wrapper")
    normalized = normalize(expr)
    if not isinstance(normalized, Feedback) or not isinstance(normalized.body, Seq):
        raise DselValidationError("DSEL002", "root", "feedback body must be a normalized sequence")
    stages = normalized.body.stages
    if len(stages) != 8:
        raise DselValidationError("DSEL002", "body", "expected the supported eight-stage static grammar")
    ingress_node, arrival_delay, vc_node, credit_check_node, input_arb, output_arb, departure_delay, egress_node = stages
    if not isinstance(ingress_node, Ingress):
        raise DselValidationError("DSEL002", "body[0]", "expected ingress")
    if not isinstance(arrival_delay, Delay) or arrival_delay.cycles != 1:
        raise DselValidationError("DSEL003", "body[1]", "arrival visibility must be delay(1)")
    if not isinstance(vc_node, StaticVC):
        raise DselValidationError("DSEL004", "body[2]", "D2 supports static identity VC only")
    if vc_node.mapping != "identity":
        if not isinstance(vc_node.mapping, tuple) or len(vc_node.mapping) != 2:
            raise DselValidationError("DSEL004", "body[2]", "only identity VC mapping is supported")
        source, target = vc_node.mapping
        if not isinstance(source, Field) or not isinstance(target, Field) or (source.name, target.name) != ("w", "v"):
            raise DselValidationError("DSEL004", "body[2]", "only mapping w=v is supported")
    if not isinstance(credit_check_node, CreditCheck):
        raise DselValidationError("DSEL002", "body[3]", "expected credit_check")
    _require_field(credit_check_node.destination, "d", "body[3].destination")
    _require_field(credit_check_node.vc, "w", "body[3].vc")
    if not isinstance(input_arb, Arb) or not isinstance(output_arb, Arb):
        raise DselValidationError("DSEL002", "body[4:6]", "expected exactly two SA arbitration stages")
    _require_field(input_arb.resource, "s", "body[4].resource")
    _require_field(output_arb.resource, "d", "body[5].resource")
    if not isinstance(departure_delay, Delay):
        raise DselValidationError("DSEL003", "body[6]", "expected final departure delay")
    if not isinstance(egress_node, Egress):
        raise DselValidationError("DSEL002", "body[7]", "expected egress")

    connectivity = ingress_node.queue_space.connectivity
    if isinstance(connectivity, RelationProduct):
        raise DselValidationError("DSEL001", "connectivity", "product connectivity is not supported in D2")
    if not isinstance(connectivity, Relation):
        raise DselValidationError("DSEL001", "connectivity", "expected a finite relation")
    source_domain = _require_fin(connectivity.source, "connectivity.source")
    target_domain = _require_fin(connectivity.target, "connectivity.target")
    physical_domain = _require_fin(egress_node.physical_space, "egress")
    vc_domain = _require_fin(ingress_node.queue_space.vcs, "queues.vcs")
    if source_domain.elements != target_domain.elements or source_domain.elements != physical_domain.elements:
        raise DselValidationError("DSEL001", "domains", "source, destination, and egress domains must match")
    if any(not isinstance(item, int) for item in source_domain.elements + vc_domain.elements):
        raise DselValidationError("DSEL001", "domains", "backend labels must be integers")
    if departure_delay.cycles < 1:
        raise DselValidationError("DSEL003", "body[6]", "departure delay must be positive")
    if normalized.credit_spec.latency < departure_delay.cycles:
        raise DselValidationError("DSEL003", "feedback", "credit latency must be >= departure delay")

    order = tuple(
        (source, destination, vc)
        for source in source_domain.elements
        for destination in target_domain.elements
        for vc in vc_domain.elements
        if (source, destination) in connectivity.pairs
    )
    input_policy = _bind_policy(input_arb.policy, order, "body[4].policy")
    output_policy = _bind_policy(output_arb.policy, order, "body[5].policy")
    runtime_seed = _random_seed((input_arb.policy, output_arb.policy), seed, state)
    backend_connectivity = SparseRelation(
        FiniteIndexSpace(source_domain.elements),
        FiniteIndexSpace(target_domain.elements),
        cast(Iterable[tuple[int, int]], connectivity.pairs),
    )
    config = SwitchConfig(
        source_domain.elements,
        vc_domain.elements,
        backend_connectivity,
        ingress_node.depth,
        normalized.credit_spec.depth,
        departure_delay.cycles,
        normalized.credit_spec.latency,
    )
    return SwitchSimulator(
        config,
        input_policy=input_policy,
        output_policy=output_policy,
        seed=runtime_seed,
        state=state,
    )


__all__ = ["elaborate"]
