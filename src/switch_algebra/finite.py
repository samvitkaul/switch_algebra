"""Finite index spaces and sparse relations used by the reference algebra."""

from collections.abc import Callable, Hashable, Iterable, Mapping
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T", bound=Hashable)
U = TypeVar("U", bound=Hashable)


@dataclass(frozen=True)
class FiniteIndexSpace(Generic[T]):
    """An explicitly ordered finite set. Order is part of the model."""

    elements: tuple[T, ...]

    def __init__(self, elements: Iterable[T] = ()) -> None:
        values = tuple(elements)
        if len(set(values)) != len(values):
            raise ValueError("finite index space elements must be unique")
        object.__setattr__(self, "elements", values)

    def __contains__(self, value: object) -> bool:
        return value in self.elements

    def __len__(self) -> int:
        return len(self.elements)


@dataclass(frozen=True)
class SparseRelation(Generic[T, U]):
    """A finite relation represented by validated ordered pairs."""

    source: FiniteIndexSpace[T]
    target: FiniteIndexSpace[U]
    pairs: frozenset[tuple[T, U]]

    def __init__(
        self, source: FiniteIndexSpace[T], target: FiniteIndexSpace[U],
        pairs: Iterable[tuple[T, U]] = (),
    ) -> None:
        normalized = frozenset(pairs)
        if any(a not in source or b not in target for a, b in normalized):
            raise ValueError("relation pair is outside its index spaces")
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "pairs", normalized)

    def image(self, values: Iterable[T]) -> frozenset[U]:
        values = frozenset(values)
        return frozenset(b for a, b in self.pairs if a in values)

    def preimage(self, values: Iterable[U]) -> frozenset[T]:
        values = frozenset(values)
        return frozenset(a for a, b in self.pairs if b in values)


class ResourceMap(Generic[T, U]):
    """A total map from a finite request space to finite resource labels."""

    def __init__(self, domain: FiniteIndexSpace[T], mapping: Mapping[T, U] | Callable[[T], U]):
        if callable(mapping):
            values = {item: mapping(item) for item in domain.elements}
        else:
            values = dict(mapping)
            if set(values) != set(domain.elements):
                raise ValueError("resource map must be total on its domain")
        if any(not isinstance(resource, Hashable) for resource in values.values()):
            raise TypeError("resource labels must be hashable")
        self.domain = domain
        self._values = values

    def __call__(self, item: T) -> U:
        if item not in self.domain:
            raise KeyError(item)
        return self._values[item]

    def __getitem__(self, item: T) -> U:
        return self(item)

    @property
    def resources(self) -> frozenset[U]:
        return frozenset(self._values.values())

    def fibers(self, active: Iterable[T]) -> dict[U, frozenset[T]]:
        active_set = frozenset(active)
        if not active_set <= set(self.domain.elements):
            raise ValueError("active set contains an item outside the map domain")
        result: dict[U, set[T]] = {}
        for item in self.domain.elements:
            if item in active_set:
                result.setdefault(self(item), set()).add(item)
        return {resource: frozenset(items) for resource, items in result.items()}
