from switch_algebra import (
    FiberArbiter,
    FiniteIndexSpace,
    FixedPriority,
    ResourceMap,
    sep_if,
)


def test_input_first_composition_and_two_stage_counterexample():
    requests = {(0, 0), (0, 1), (1, 0)}
    order = ((0, 0), (0, 1), (1, 0))
    inputs = FiberArbiter(ResourceMap(FiniteIndexSpace(order), lambda x: x[0]), FixedPriority(order))
    outputs = FiberArbiter(ResourceMap(FiniteIndexSpace(order), lambda x: x[1]), FixedPriority(order))
    result = sep_if(requests, inputs, outputs, None, None)
    assert result.intermediate == {(0, 0), (1, 0)}
    assert result.grants == {(0, 0)}
    assert result.grants <= result.intermediate <= result.requests


def test_final_grants_obey_both_resource_constraints():
    requests = {(0, 0), (0, 1), (1, 0), (1, 1)}
    order = tuple(sorted(requests))
    left = FiberArbiter(ResourceMap(FiniteIndexSpace(order), lambda x: x[0]), FixedPriority(order))
    right = FiberArbiter(ResourceMap(FiniteIndexSpace(order), lambda x: x[1]), FixedPriority(order))
    result = sep_if(requests, left, right, None, None)
    assert len({x[0] for x in result.grants}) == len(result.grants)
    assert len({x[1] for x in result.grants}) == len(result.grants)
