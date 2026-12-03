import json

import pytest

from switch_algebra.dsel import (
    RR,
    Delay,
    DselValidationError,
    Fin,
    Priority,
    Random,
    Seq,
    complete,
    describe,
    dynamic_vc,
    fields,
    key,
    normalize,
    relation,
    sep_if,
    static_vc,
)


def test_seq_is_immutable_and_associatively_normalized():
    expr = Delay(1) >> (Delay(2) >> Delay(3))
    assert isinstance(expr, Seq)
    assert expr.stages == (Delay(1), Delay(2), Delay(3))
    assert normalize(expr) == expr
    with pytest.raises(AttributeError):
        expr.stages += (Delay(4),)


def test_domains_and_relations_have_deterministic_product_order():
    first = Fin(2, "first")
    second = Fin(2, "second")
    product = first * second
    assert product.elements == ((0, 0), (0, 1), (1, 0), (1, 1))
    relation_product = relation(first, first, [(0, 0), (1, 1)]) * relation(second, second, [(0, 1)])
    assert relation_product.pairs == (((0, 0), (0, 1)), ((1, 0), (1, 1)))
    assert len(complete(first).pairs) == 4


def test_policy_descriptors_are_data_not_runtime_arbiters():
    assert RR().kind == "round_robin"
    assert Priority(("a", "b")).order == ("a", "b")
    assert Random(42).seed == 42
    with pytest.raises(DselValidationError, match="DSEL005"):
        Priority(("a", "a"))


def test_structural_constructors_preserve_symbolic_keys():
    s, d, v, w = fields("s d v w")
    allocator = sep_if(key(s, d, v), key(d, w), RR())
    assert allocator.stages[0].resource.fields == (s, d, v)
    assert allocator.stages[1].resource.fields == (d, w)
    assert static_vc(w=v).mapping == (w, v)
    assert dynamic_vc(relation(Fin(2), Fin(2), [(0, 0)]), allocator).allocator == allocator


def test_describe_is_structural_and_json_serializable():
    s, d = fields("s d")
    description = describe(Delay(1) >> sep_if(s, d, RR()))
    assert description["type"] == "Seq"
    assert [stage["type"] for stage in description["stages"]] == ["Delay", "Arb", "Arb"]
    json.dumps(description)


def test_invalid_fields_and_delays_are_rejected_at_construction():
    with pytest.raises(DselValidationError, match="DSEL007"):
        fields("s bad-name")
    with pytest.raises(DselValidationError, match="DSEL003"):
        Delay(0)
    with pytest.raises(DselValidationError, match="DSEL004"):
        static_vc(w=Fin(1))
