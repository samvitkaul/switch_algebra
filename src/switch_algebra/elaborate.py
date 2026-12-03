"""DSEL validation and lowering into the existing static or dynamic simulator."""

from __future__ import annotations

from collections.abc import Iterable
from typing import cast

from .dynamic import DynamicConfig, DynamicState, DynamicSwitchSimulator
from .fiber import FixedPriority, RoundRobin, SeededRandom
from .finite import FiniteIndexSpace, SparseRelation
from .ir import (
    Arb,
    CreditCheck,
    Delay,
    DselValidationError,
    DynamicVC,
    Egress,
    Feedback,
    Field,
    Fin,
    Ingress,
    Key,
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


def _random_seed(specs: Iterable[PolicySpec], seed: int | None, state: object | None) -> int | None:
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


def _elaborate_static(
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


def _elaborate_dynamic(
    expr: Feedback,
    *,
    seed: int | None = None,
    state: DynamicState | None = None,
) -> DynamicSwitchSimulator:
    if not isinstance(expr.body, Seq):
        raise DselValidationError("DSEL002", "root", "feedback body must be a normalized sequence")
    stages = expr.body.stages
    if len(stages) != 9:
        raise DselValidationError("DSEL002", "body", "expected the supported nine-stage dynamic grammar")
    ingress_node, arrival_delay, vc_node, reservation_delay, credit_check_node, sa_input, sa_output, departure_delay, egress_node = stages
    if not isinstance(ingress_node, Ingress):
        raise DselValidationError("DSEL002", "body[0]", "expected ingress")
    if not isinstance(arrival_delay, Delay) or arrival_delay.cycles != 1:
        raise DselValidationError("DSEL003", "body[1]", "arrival visibility must be delay(1)")
    if not isinstance(vc_node, DynamicVC):
        raise DselValidationError("DSEL004", "body[2]", "expected dynamic VC resolution")
    if not isinstance(reservation_delay, Delay) or reservation_delay.cycles < 1:
        raise DselValidationError("DSEL003", "body[3]", "reservation delay must be positive")
    if not isinstance(credit_check_node, CreditCheck):
        raise DselValidationError("DSEL002", "body[4]", "expected credit_check")
    _require_field(credit_check_node.destination, "d", "body[4].destination")
    _require_field(credit_check_node.vc, "w", "body[4].vc")
    if not isinstance(sa_input, Arb) or not isinstance(sa_output, Arb):
        raise DselValidationError("DSEL002", "body[5:7]", "expected exactly two SA arbitration stages")
    _require_field(sa_input.resource, "s", "body[5].resource")
    _require_field(sa_output.resource, "d", "body[6].resource")
    if not isinstance(departure_delay, Delay):
        raise DselValidationError("DSEL003", "body[7]", "expected final departure delay")
    if not isinstance(egress_node, Egress):
        raise DselValidationError("DSEL002", "body[8]", "expected egress")
    if not isinstance(vc_node.compatibility, Relation):
        raise DselValidationError("DSEL008", "body[2].compatibility", "product VC relations are deferred")
    allocator = vc_node.allocator
    if not isinstance(allocator, Seq) or len(allocator.stages) != 2:
        raise DselValidationError("DSEL002", "body[2].allocator", "dynamic VA must have two sep_if stages")
    va_input, va_output = allocator.stages
    if not isinstance(va_input, Arb) or not isinstance(va_output, Arb):
        raise DselValidationError("DSEL002", "body[2].allocator", "expected two VA arbitration stages")
    if not isinstance(va_input.resource, Key) or not isinstance(va_output.resource, Key):
        raise DselValidationError("DSEL007", "body[2].allocator", "dynamic VA keys must be symbolic keys")
    if tuple(field.name for field in va_input.resource.fields) != ("s", "d", "v"):
        raise DselValidationError("DSEL007", "body[2].allocator[0]", "expected key(s,d,v)")
    if tuple(field.name for field in va_output.resource.fields) != ("d", "w"):
        raise DselValidationError("DSEL007", "body[2].allocator[1]", "expected key(d,w)")

    connectivity = ingress_node.queue_space.connectivity
    if not isinstance(connectivity, Relation):
        raise DselValidationError("DSEL001", "connectivity", "product connectivity is not supported in D3")
    source_domain = _require_fin(connectivity.source, "connectivity.source")
    target_domain = _require_fin(connectivity.target, "connectivity.target")
    physical_domain = _require_fin(egress_node.physical_space, "egress")
    vc_domain = _require_fin(ingress_node.queue_space.vcs, "queues.vcs")
    if source_domain.elements != target_domain.elements or source_domain.elements != physical_domain.elements:
        raise DselValidationError("DSEL001", "domains", "source, destination, and egress domains must match")
    compatibility = vc_node.compatibility
    compatibility_source = _require_fin(compatibility.source, "body[2].compatibility.source")
    compatibility_target = _require_fin(compatibility.target, "body[2].compatibility.target")
    if compatibility_source.elements != vc_domain.elements or compatibility_target.elements != vc_domain.elements:
        raise DselValidationError("DSEL004", "body[2].compatibility", "VC relation domains must equal queue VCs")
    if departure_delay.cycles < 1 or expr.credit_spec.latency < departure_delay.cycles:
        raise DselValidationError("DSEL003", "feedback", "credit latency must be >= departure delay")

    order = tuple(
        (source, destination, vc)
        for source in source_domain.elements
        for destination in target_domain.elements
        for vc in vc_domain.elements
        if (source, destination) in connectivity.pairs
    )
    va_order = tuple(
        (queue, downstream_vc)
        for queue in order
        for downstream_vc in vc_domain.elements
        if (queue[2], downstream_vc) in compatibility.pairs
    )
    policies = (va_input.policy, va_output.policy, sa_input.policy, sa_output.policy)
    va_input_policy = _bind_policy(va_input.policy, va_order, "body[2].allocator[0].policy")
    va_output_policy = _bind_policy(va_output.policy, va_order, "body[2].allocator[1].policy")
    sa_input_policy = _bind_policy(sa_input.policy, order, "body[5].policy")
    sa_output_policy = _bind_policy(sa_output.policy, order, "body[6].policy")
    runtime_seed = _random_seed(policies, seed, state)
    backend_connectivity = SparseRelation(
        FiniteIndexSpace(source_domain.elements),
        FiniteIndexSpace(target_domain.elements),
        cast(Iterable[tuple[int, int]], connectivity.pairs),
    )
    backend_compatibility = SparseRelation(
        FiniteIndexSpace(vc_domain.elements),
        FiniteIndexSpace(vc_domain.elements),
        cast(Iterable[tuple[int, int]], compatibility.pairs),
    )
    switch = SwitchConfig(
        source_domain.elements,
        vc_domain.elements,
        backend_connectivity,
        ingress_node.depth,
        expr.credit_spec.depth,
        departure_delay.cycles,
        expr.credit_spec.latency,
    )
    return DynamicSwitchSimulator(
        DynamicConfig(switch, backend_compatibility, reservation_delay.cycles),
        va_input_policy=va_input_policy,
        va_output_policy=va_output_policy,
        sa_input_policy=sa_input_policy,
        sa_output_policy=sa_output_policy,
        seed=runtime_seed,
        state=state,
    )


def elaborate(
    expr: object,
    *,
    seed: int | None = None,
    state: SwitchState | DynamicState | None = None,
) -> SwitchSimulator | DynamicSwitchSimulator:
    if (isinstance(expr, Feedback) and isinstance(expr.body, Seq)
            and len(expr.body.stages) >= 3 and isinstance(expr.body.stages[2], DynamicVC)):
        if state is not None and not isinstance(state, DynamicState):
            raise DselValidationError("DSEL002", "state", "dynamic expression requires DynamicState")
        return _elaborate_dynamic(expr, seed=seed, state=state)
    if state is not None and not isinstance(state, SwitchState):
        raise DselValidationError("DSEL002", "state", "static expression requires SwitchState")
    return _elaborate_static(expr, seed=seed, state=state)


__all__ = ["elaborate"]
