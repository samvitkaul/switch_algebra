"""Small, explicit experiment helpers for the restricted DSEL.

These helpers compose the existing static and dynamic runners. They do not
introduce a common simulator or reinterpret native trace fields.
"""

from __future__ import annotations

from dataclasses import dataclass

from .dynamic import DynamicRunResult, DynamicSwitchSimulator, run_dynamic_stimulus
from .scenario import RunResult, Scenario, Stimulus, run_scenario
from .simulator import SwitchSimulator


@dataclass(frozen=True)
class RunMetrics:
    """Explicit finite-window counts shared by static and dynamic reports."""

    horizon: int
    offered_count: int
    admitted_count: int
    blocked_count: int
    grant_count: int
    delivery_count: int

    @property
    def grant_rate(self) -> float:
        """Committed grants per simulated cycle."""
        return self.grant_count / self.horizon if self.horizon else 0.0

    @property
    def delivery_rate(self) -> float:
        """Delivered flits per simulated cycle."""
        return self.delivery_count / self.horizon if self.horizon else 0.0


@dataclass(frozen=True)
class MatchedRun:
    """Static and dynamic native results driven by one immutable offer trace."""

    stimulus: Stimulus
    static: RunResult
    dynamic: DynamicRunResult


def summarize(result: RunResult | DynamicRunResult) -> RunMetrics:
    """Extract explicit counts without relabeling grants as deliveries."""
    if isinstance(result, RunResult):
        return RunMetrics(
            horizon=len(result.traces),
            offered_count=result.offered_count,
            admitted_count=result.admitted_count,
            blocked_count=result.blocked_count,
            grant_count=result.granted_count,
            delivery_count=result.delivered_count,
        )
    return RunMetrics(
        horizon=len(result.traces),
        offered_count=sum(len(trace.offered) for trace in result.traces),
        admitted_count=sum(len(trace.admitted) for trace in result.traces),
        blocked_count=sum(len(trace.blocked) for trace in result.traces),
        grant_count=result.granted_count,
        delivery_count=sum(len(trace.delivered) for trace in result.traces),
    )


def run_matched(
    static: SwitchSimulator,
    dynamic: DynamicSwitchSimulator,
    stimulus: Stimulus,
) -> MatchedRun:
    """Run both native backends against exactly the same offered flits."""
    static_result = run_scenario(Scenario(static, stimulus))
    dynamic_result = run_dynamic_stimulus(dynamic, stimulus.offers)
    return MatchedRun(stimulus, static_result, dynamic_result)


def replay_matched(run: MatchedRun) -> MatchedRun:
    """Replay a matched run from both recorded initial simulator states."""
    return run_matched(
        run.static.initial_simulator,
        run.dynamic.initial_simulator,
        run.stimulus,
    )


__all__ = ["MatchedRun", "RunMetrics", "replay_matched", "run_matched", "summarize"]
