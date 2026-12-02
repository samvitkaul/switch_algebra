import pytest

from switch_algebra import FiniteIndexSpace, ResourceMap, SparseRelation


def test_spaces_and_sparse_relation_projection():
    p = FiniteIndexSpace(range(3))
    q = FiniteIndexSpace("ab")
    relation = SparseRelation(p, q, [(0, "a"), (2, "a"), (2, "b")])
    assert relation.image({0, 1}) == {"a"}
    assert relation.preimage({"b"}) == {2}


def test_invalid_finite_data_is_rejected():
    with pytest.raises(ValueError):
        FiniteIndexSpace([0, 0])
    with pytest.raises(ValueError):
        SparseRelation(FiniteIndexSpace([0]), FiniteIndexSpace([1]), [(2, 1)])


def test_resource_map_fibers_are_sparse():
    mapping = ResourceMap(FiniteIndexSpace(range(4)), {0: "x", 1: "x", 2: "y", 3: "z"})
    assert mapping.fibers({0, 2}) == {"x": {0}, "y": {2}}
