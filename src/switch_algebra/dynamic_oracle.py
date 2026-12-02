"""Straightforward differential oracle for dynamic VA."""

from collections.abc import Iterable

from .dynamic import VAKey


def direct_input_first_va(
    requests: Iterable[VAKey],
    input_order: Iterable[VAKey],
    output_order: Iterable[VAKey],
) -> frozenset[VAKey]:
    """Direct reference implementation of competitive input-first VA."""
    requests = frozenset(requests)
    input_rank = {key: index for index, key in enumerate(input_order)}
    output_rank = {key: index for index, key in enumerate(output_order)}
    by_queue: dict[tuple[int, int, int], list[VAKey]] = {}
    for key in requests:
        by_queue.setdefault(key[0], []).append(key)
    nominated = {
        min(keys, key=lambda key: input_rank[key])
        for keys in by_queue.values()
    }
    by_resource: dict[tuple[int, int], list[VAKey]] = {}
    for key in nominated:
        by_resource.setdefault((key[0][1], key[1]), []).append(key)
    return frozenset(
        min(keys, key=lambda key: output_rank[key])
        for keys in by_resource.values()
    )
