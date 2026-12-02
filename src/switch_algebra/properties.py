"""Safety properties for completed allocation runs."""

from .scenario import RunResult


def assert_safe(result: RunResult) -> None:
    """Raise AssertionError on a violated per-cycle allocation invariant."""
    config = result.initial_simulator.config
    seen_ids = set()
    for trace in result.traces:
        assert trace.grants <= trace.intermediate <= trace.candidates
        assert len({q[0] for q in trace.grants}) == len(trace.grants)
        assert len({q[1] for q in trace.grants}) == len(trace.grants)
        for flit in trace.offered:
            assert flit.flit_id not in seen_ids
            seen_ids.add(flit.flit_id)
        for queue in trace.grants:
            assert queue in config.queue_keys
        assert len(trace.ownership_acquired) <= len(trace.grants)
        assert len(trace.ownership_released) <= len(trace.grants)
    assert result.delivered_count <= result.admitted_count
