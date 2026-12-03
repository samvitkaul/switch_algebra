"""Immutable intermediate representation for the restricted DSEL front end.

This module describes architectures; it does not execute them or know about
simulator state. Lowering is deliberately deferred to a later milestone.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import product as cartesian_product
from typing import Any


class DselValidationError(ValueError):
    """A stable, user-facing validation error for DSEL construction."""

    def __init__(self, code: str, path: str, message: str, details: Any = None):
        self.code = code
        self.path = path
        self.details = details
        suffix = f" ({details})" if details is not None else ""
        super().__init__(f"{code} at {path}: {message}{suffix}")


@dataclass(frozen=True, order=True)
class Field:
    name: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", self.name):
            raise DselValidationError("DSEL007", "field", "invalid field name", self.name)


def fields(spec: str) -> tuple[Field, ...]:
    names = tuple(spec.split())
    if not names:
        raise DselValidationError("DSEL007", "fields", "at least one field is required")
    return tuple(Field(name) for name in names)


@dataclass(frozen=True)
class Key:
    fields: tuple[Field, ...]

    def __init__(self, *fields_: Field):
        if not fields_:
            raise DselValidationError("DSEL007", "key", "a key needs at least one field")
        if any(not isinstance(field, Field) for field in fields_):
            raise DselValidationError("DSEL007", "key", "keys contain only Field values")
        object.__setattr__(self, "fields", tuple(fields_))


def key(*fields_: Field) -> Key:
    return Key(*fields_)


@dataclass(frozen=True)
class Fin:
    size: int
    label: str | None = None

    def __post_init__(self) -> None:
        if self.size < 0:
            raise DselValidationError("DSEL001", "Fin", "size must be nonnegative")

    @property
    def elements(self) -> tuple[int, ...]:
        return tuple(range(self.size))

    def __mul__(self, other: Domain) -> ProductDomain:
        return ProductDomain((self, other))


@dataclass(frozen=True)
class ProductDomain:
    factors: tuple[Domain, ...]

    def __post_init__(self) -> None:
        if not self.factors:
            raise DselValidationError("DSEL008", "product", "a product needs a factor")

    @property
    def elements(self) -> tuple[tuple[object, ...], ...]:
        return tuple(cartesian_product(*(factor.elements for factor in self.factors)))

    def __mul__(self, other: Domain) -> ProductDomain:
        return ProductDomain(self.factors + (other,))


Domain = Fin | ProductDomain


@dataclass(frozen=True)
class Relation:
    source: Domain
    target: Domain
    pairs: tuple[tuple[object, object], ...]

    def __init__(self, source: Domain, target: Domain, pairs: Iterable[tuple[object, object]]):
        normalized = tuple(pairs)
        if len(set(normalized)) != len(normalized):
            raise DselValidationError("DSEL008", "relation", "relation pairs must be unique")
        if any(a not in source.elements or b not in target.elements for a, b in normalized):
            raise DselValidationError("DSEL004", "relation", "pair is outside its domains")
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "pairs", normalized)

    def __mul__(self, other: Relation) -> RelationProduct:
        return RelationProduct((self, other))


@dataclass(frozen=True)
class RelationProduct:
    factors: tuple[Relation, ...]

    def __post_init__(self) -> None:
        if not self.factors:
            raise DselValidationError("DSEL008", "relation product", "a product needs a factor")

    @property
    def pairs(self) -> tuple[tuple[tuple[object, ...], tuple[object, ...]], ...]:
        pair_sets = (relation.pairs for relation in self.factors)
        return tuple(
            (tuple(source for source, _ in combination), tuple(target for _, target in combination))
            for combination in cartesian_product(*pair_sets)
        )

    def __mul__(self, other: Relation) -> RelationProduct:
        return RelationProduct(self.factors + (other,))


def relation(source: Domain, target: Domain, pairs: Iterable[tuple[object, object]]) -> Relation:
    return Relation(source, target, pairs)


def complete(domain: Domain) -> Relation:
    return Relation(domain, domain, ((a, b) for a in domain.elements for b in domain.elements))


@dataclass(frozen=True)
class QueueSpace:
    connectivity: Relation | RelationProduct
    vcs: Domain


def queues(connectivity: Relation | RelationProduct, vcs: Domain) -> QueueSpace:
    return QueueSpace(connectivity, vcs)


@dataclass(frozen=True)
class PolicySpec:
    kind: str
    order: tuple[object, ...] | None = None
    seed: int | None = None


def RR() -> PolicySpec:
    return PolicySpec("round_robin")


def Priority(order: Iterable[object] | None = None) -> PolicySpec:
    values = None if order is None else tuple(order)
    if values is not None and len(set(values)) != len(values):
        raise DselValidationError("DSEL005", "Priority", "priority order must be unique")
    return PolicySpec("fixed_priority", values)


def Random(seed: int | None = None) -> PolicySpec:
    return PolicySpec("seeded_random", seed=seed)


@dataclass(frozen=True)
class Expr:
    def __rshift__(self, other: Expr) -> Expr:
        return Seq((self, other))


@dataclass(frozen=True)
class Seq(Expr):
    stages: tuple[Expr, ...]

    def __init__(self, stages: Iterable[Expr]):
        flattened: list[Expr] = []
        for stage in stages:
            if isinstance(stage, Seq):
                flattened.extend(stage.stages)
            elif isinstance(stage, Expr):
                flattened.append(stage)
            else:
                raise DselValidationError("DSEL002", "sequence", "all stages must be DSEL expressions")
        object.__setattr__(self, "stages", tuple(flattened))


@dataclass(frozen=True)
class Ingress(Expr):
    queue_space: QueueSpace
    depth: int


@dataclass(frozen=True)
class Delay(Expr):
    cycles: int
    role: str | None = None

    def __post_init__(self) -> None:
        if self.cycles < 1:
            raise DselValidationError("DSEL003", "delay", "delay must be positive")


@dataclass(frozen=True)
class StaticVC(Expr):
    mapping: str | tuple[Field, Field] = "identity"


@dataclass(frozen=True)
class DynamicVC(Expr):
    compatibility: Relation | RelationProduct
    allocator: Expr | None = None


@dataclass(frozen=True)
class CreditCheck(Expr):
    destination: Field
    vc: Field


@dataclass(frozen=True)
class Arb(Expr):
    resource: Field | Key
    policy: PolicySpec


@dataclass(frozen=True)
class Egress(Expr):
    physical_space: Domain


@dataclass(frozen=True)
class CreditSpec:
    depth: int
    latency: int

    def __post_init__(self) -> None:
        if self.depth < 1 or self.latency < 1:
            raise DselValidationError("DSEL003", "credits", "depth and latency must be positive")


@dataclass(frozen=True)
class Feedback(Expr):
    credit_spec: CreditSpec
    body: Expr


def ingress(queue_space: QueueSpace, depth: int) -> Ingress:
    if depth < 1:
        raise DselValidationError("DSEL001", "ingress", "depth must be positive")
    return Ingress(queue_space, depth)


def delay(cycles: int, role: str | None = None) -> Delay:
    return Delay(cycles, role)


def static_vc(mapping: str = "identity", **named: Field) -> StaticVC:
    mapping_value: str | tuple[Field, Field] = mapping
    if named:
        if set(named) != {"w"} or not isinstance(named["w"], Field) or named["w"].name != "v":
            raise DselValidationError("DSEL004", "static_vc", "only identity mapping w=v is supported")
        mapping_value = (Field("w"), named["w"])
    if mapping_value != "identity" and not isinstance(mapping_value, tuple):
        raise DselValidationError("DSEL004", "static_vc", "mapping must be identity")
    return StaticVC(mapping_value)


def dynamic_vc(compatibility: Relation | RelationProduct, allocator: Expr | None = None) -> DynamicVC:
    return DynamicVC(compatibility, allocator)


def credit_check(destination: Field, vc: Field) -> CreditCheck:
    return CreditCheck(destination, vc)


def arbitrate(resource: Field | Key, policy: PolicySpec | None = None) -> Arb:
    return Arb(resource, policy or Priority())


def sep_if(left: Field | Key, right: Field | Key, policy: PolicySpec | None = None) -> Seq:
    selected = policy or Priority()
    return Seq((Arb(left, selected), Arb(right, selected)))


def egress(physical_space: Domain) -> Egress:
    return Egress(physical_space)


def credits(depth: int, latency: int) -> CreditSpec:
    return CreditSpec(depth, latency)


def feedback(credit_spec: CreditSpec):
    def wrap(body: Expr) -> Feedback:
        return Feedback(credit_spec, body)
    return wrap


def normalize(expr: Expr) -> Expr:
    if isinstance(expr, Seq):
        return Seq(normalize(stage) for stage in expr.stages)
    if isinstance(expr, Feedback):
        return Feedback(expr.credit_spec, normalize(expr.body))
    return expr


def _describe_value(value: object) -> object:
    if isinstance(value, Field):
        return {"field": value.name}
    if isinstance(value, Key):
        return {"key": [field.name for field in value.fields]}
    if isinstance(value, Fin):
        return {"fin": value.size, "label": value.label}
    if isinstance(value, ProductDomain):
        return {"product": [_describe_value(factor) for factor in value.factors]}
    if isinstance(value, QueueSpace):
        return {"queues": [_describe_value(value.connectivity), _describe_value(value.vcs)]}
    if isinstance(value, Relation):
        return {"relation": [_describe_value(value.source), _describe_value(value.target), list(value.pairs)]}
    if isinstance(value, RelationProduct):
        return {"relation_product": [_describe_value(factor) for factor in value.factors]}
    if isinstance(value, PolicySpec):
        return {"policy": value.kind, "order": value.order, "seed": value.seed}
    if isinstance(value, CreditSpec):
        return {"credits": value.depth, "latency": value.latency}
    if isinstance(value, tuple):
        return [_describe_value(item) for item in value]
    if isinstance(value, Expr):
        data: dict[str, object] = {"type": type(value).__name__}
        for name, item in value.__dict__.items():
            data[name] = _describe_value(item)
        return data
    return value


def describe(expr: Expr) -> object:
    return _describe_value(normalize(expr))


__all__ = [
    "RR",
    "Arb",
    "CreditCheck",
    "CreditSpec",
    "Delay",
    "Domain",
    "DselValidationError",
    "DynamicVC",
    "Egress",
    "Expr",
    "Feedback",
    "Field",
    "Fin",
    "Ingress",
    "Key",
    "PolicySpec",
    "Priority",
    "ProductDomain",
    "QueueSpace",
    "Random",
    "Relation",
    "RelationProduct",
    "Seq",
    "StaticVC",
    "arbitrate",
    "complete",
    "credit_check",
    "credits",
    "delay",
    "describe",
    "dynamic_vc",
    "egress",
    "feedback",
    "fields",
    "ingress",
    "key",
    "normalize",
    "queues",
    "relation",
    "sep_if",
    "static_vc",
]
