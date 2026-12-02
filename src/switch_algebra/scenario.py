"""Replayable external stimulus, scenario execution, and run statistics."""

import hashlib
import json
import random
from collections.abc import Iterable
from dataclasses import dataclass

from .simulator import CycleProposal, Flit, SwitchConfig, SwitchSimulator


@dataclass(frozen=True)
class Stimulus:
    """Immutable offered-flit trace, independent of simulator state."""

    offers: tuple[tuple[Flit, ...], ...]
    seed: int | None = None

    @classmethod
    def from_cycles(cls, cycles: Iterable[Iterable[Flit]], seed: int | None = None) -> "Stimulus":
        return cls(tuple(tuple(cycle) for cycle in cycles), seed)

    def for_cycle(self, cycle: int) -> tuple[Flit, ...]:
        return self.offers[cycle] if cycle < len(self.offers) else ()

    def to_json(self) -> str:
        payload = {
            "seed": self.seed,
            "offers": [
                [
                    {"id": flit.flit_id, "source": flit.source,
                     "destination": flit.destination, "vc": flit.vc}
                    for flit in cycle
                ]
                for cycle in self.offers
            ],
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_json(cls, payload: str) -> "Stimulus":
        data = json.loads(payload)
        return cls.from_cycles(
            ((Flit(item["id"], item["source"], item["destination"], item["vc"])
              for item in cycle) for cycle in data["offers"]),
            data.get("seed"),
        )

    @property
    def digest(self) -> str:
        return hashlib.sha256(self.to_json().encode("utf-8")).hexdigest()


def seeded_uniform_stimulus(
    config: SwitchConfig,
    cycles: int,
    injection_rate: float,
    seed: int,
    *,
    id_prefix: str = "flit",
) -> Stimulus:
    """Generate at most one independently injected flit per source per cycle."""
    if cycles < 0 or not 0.0 <= injection_rate <= 1.0:
        raise ValueError("cycles must be nonnegative and injection_rate in [0, 1]")
    rng = random.Random(seed)
    destinations = {
        source: tuple(d for s, d in config.connectivity.pairs if s == source)
        for source in config.ports
    }
    offers: list[tuple[Flit, ...]] = []
    for cycle in range(cycles):
        cycle_offers = []
        for source in config.ports:
            if rng.random() >= injection_rate:
                continue
            destination = rng.choice(destinations[source])
            vc = rng.choice(config.vcs)
            cycle_offers.append(Flit(f"{id_prefix}-{cycle}-{source}", source, destination, vc))
        offers.append(tuple(cycle_offers))
    return Stimulus(tuple(offers), seed)


@dataclass(frozen=True)
class Scenario:
    simulator: SwitchSimulator
    stimulus: Stimulus
    duration: int | None = None

    @property
    def cycles(self) -> int:
        return len(self.stimulus.offers) if self.duration is None else self.duration


@dataclass(frozen=True)
class RunResult:
    initial_simulator: SwitchSimulator
    final_simulator: SwitchSimulator
    traces: tuple[CycleProposal, ...]
    stimulus: Stimulus

    @property
    def offered_count(self) -> int:
        return sum(len(trace.offered) for trace in self.traces)

    @property
    def admitted_count(self) -> int:
        return sum(len(trace.admitted) for trace in self.traces)

    @property
    def blocked_count(self) -> int:
        return sum(len(trace.blocked) for trace in self.traces)

    @property
    def granted_count(self) -> int:
        return sum(len(trace.grants) for trace in self.traces)

    @property
    def delivered_count(self) -> int:
        return sum(len(trace.delivered) for trace in self.traces)

    @property
    def credit_stall_fraction(self) -> float:
        queued = sum(len(trace.queued_candidates) for trace in self.traces)
        stalled = sum(len(trace.queued_candidates - trace.candidates) for trace in self.traces)
        return 0.0 if queued == 0 else stalled / queued

    @property
    def throughput_per_cycle(self) -> float:
        return self.delivered_count / len(self.traces) if self.traces else 0.0

    def admission_to_delivery_latencies(self) -> tuple[int, ...]:
        admitted_at = {
            flit.flit_id: trace.base_state.cycle
            for trace in self.traces for flit in trace.admitted
        }
        return tuple(
            trace.base_state.cycle - admitted_at[flit.flit_id]
            for trace in self.traces for flit in trace.delivered
            if flit.flit_id in admitted_at
        )


def run_scenario(scenario: Scenario) -> RunResult:
    simulator = scenario.simulator
    traces = []
    for cycle in range(scenario.cycles):
        if simulator.state.cycle != scenario.simulator.state.cycle + cycle:
            raise ValueError("scenario simulator cycle changed during execution")
        simulator, trace = simulator.step(scenario.stimulus.for_cycle(cycle))
        traces.append(trace)
    return RunResult(scenario.simulator, simulator, tuple(traces), scenario.stimulus)


def replay(scenario: Scenario) -> RunResult:
    """Run the same initial state and exact external stimulus again."""
    return run_scenario(scenario)
