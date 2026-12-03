"""Phase 1B dynamic-VC reference path.

Dynamic VA is competitive: a queue head requests every compatible downstream
VC that is currently unowned. VA is evaluated before SA from one snapshot;
new reservations become visible only after ``reservation_delay`` cycles.
"""

from collections.abc import Hashable, Iterable
from dataclasses import dataclass
from typing import Any

from .fiber import FiberArbiter, FixedPriority, Policy
from .finite import FiniteIndexSpace, ResourceMap, SparseRelation
from .simulator import (
    ArrivalEvent,
    CreditReturnEvent,
    DepartureEvent,
    Flit,
    QueueKey,
    SwitchConfig,
)

VCKey = tuple[int, int]
VAKey = tuple[QueueKey, int]
PacketKey = tuple[int, Hashable]
Reservation = tuple[VCKey, PacketKey]


@dataclass(frozen=True, order=True)
class ReservationEvent:
    visible_at: int
    queue: QueueKey
    downstream_vc: VCKey
    packet: PacketKey


@dataclass(frozen=True)
class DynamicConfig:
    switch: SwitchConfig
    compatibility: SparseRelation[int, int]
    reservation_delay: int = 1

    def __post_init__(self) -> None:
        if self.reservation_delay < 1:
            raise ValueError("reservation_delay must be at least one cycle")
        if tuple(self.compatibility.source.elements) != self.switch.vcs:
            raise ValueError("compatibility source must equal input VCs")
        if tuple(self.compatibility.target.elements) != self.switch.vcs:
            raise ValueError("compatibility target must equal downstream VCs")

    def va_keys(self) -> tuple[VAKey, ...]:
        compatible = set(self.compatibility.pairs)
        return tuple(
            (queue, w) for queue in self.switch.queue_keys
            for w in self.switch.vcs if (queue[2], w) in compatible
        )


@dataclass(frozen=True)
class DynamicState:
    cycle: int
    queues: dict[QueueKey, tuple[Flit, ...]]
    credits: dict[VCKey, int]
    reservations: dict[QueueKey, Reservation | None]
    ownership: dict[VCKey, PacketKey | None]
    va_input_state: Any
    va_output_state: Any
    sa_input_state: Any
    sa_output_state: Any
    arrivals: tuple[ArrivalEvent, ...] = ()
    departures: tuple[DepartureEvent, ...] = ()
    credit_returns: tuple[CreditReturnEvent, ...] = ()
    reservation_events: tuple[ReservationEvent, ...] = ()


@dataclass(frozen=True)
class DynamicCycleProposal:
    base_state: DynamicState
    offered: tuple[Flit, ...]
    admitted: tuple[Flit, ...]
    blocked: tuple[Flit, ...]
    delivered: tuple[Flit, ...]
    va_requests: frozenset[VAKey]
    va_intermediate: frozenset[VAKey]
    va_grants: frozenset[VAKey]
    sa_candidates: frozenset[QueueKey]
    sa_intermediate: frozenset[QueueKey]
    grants: frozenset[QueueKey]


@dataclass(frozen=True)
class DynamicRunResult:
    initial_simulator: "DynamicSwitchSimulator"
    final_simulator: "DynamicSwitchSimulator"
    traces: tuple[DynamicCycleProposal, ...]

    @property
    def granted_count(self) -> int:
        return sum(len(trace.grants) for trace in self.traces)

    @property
    def throughput_per_cycle(self) -> float:
        return self.granted_count / len(self.traces) if self.traces else 0.0


class DynamicSwitchSimulator:
    def __init__(
        self,
        config: DynamicConfig,
        *,
        va_input_policy: Policy | None = None,
        va_output_policy: Policy | None = None,
        sa_input_policy: Policy | None = None,
        sa_output_policy: Policy | None = None,
        seed: int | None = None,
        state: DynamicState | None = None,
    ) -> None:
        self.config = config
        switch = config.switch
        va_order = config.va_keys()
        queue_order = switch.queue_keys
        va_input_policy = va_input_policy or FixedPriority(va_order)
        va_output_policy = va_output_policy or FixedPriority(va_order)
        sa_input_policy = sa_input_policy or FixedPriority(queue_order)
        sa_output_policy = sa_output_policy or FixedPriority(queue_order)
        va_domain = FiniteIndexSpace(va_order)
        queue_domain = FiniteIndexSpace(queue_order)
        self.va_input = FiberArbiter(ResourceMap(va_domain, lambda x: x[0]), va_input_policy)
        self.va_output = FiberArbiter(ResourceMap(va_domain, lambda x: (x[0][1], x[1])), va_output_policy)
        self.sa_input = FiberArbiter(ResourceMap(queue_domain, lambda x: x[0]), sa_input_policy)
        self.sa_output = FiberArbiter(ResourceMap(queue_domain, lambda x: x[1]), sa_output_policy)
        if state is None:
            state = DynamicState(
                cycle=0,
                queues={queue: () for queue in queue_order},
                credits={(d, v): switch.credit_capacity for d in switch.ports for v in switch.vcs},
                reservations={queue: None for queue in queue_order},
                ownership={(d, v): None for d in switch.ports for v in switch.vcs},
                va_input_state=self.va_input.initial_state(seed),
                va_output_state=self.va_output.initial_state(seed),
                sa_input_state=self.sa_input.initial_state(seed),
                sa_output_state=self.sa_output.initial_state(seed),
            )
        self.state = state

    def evaluate(self, offered: Iterable[Flit] = ()) -> DynamicCycleProposal:
        state = self.state
        offered = tuple(offered)
        self._validate_offers(offered)
        queues = {queue: tuple(items) for queue, items in state.queues.items()}
        for event in state.arrivals:
            if event.visible_at <= state.cycle:
                queues[event.flit.queue_key] += (event.flit,)
        credits = dict(state.credits)
        for event in state.credit_returns:
            if event.visible_at <= state.cycle:
                credits[event.downstream_vc] += 1
        reservations = dict(state.reservations)
        for event in state.reservation_events:
            if event.visible_at <= state.cycle:
                reservations[event.queue] = (event.downstream_vc, event.packet)
        pending_resources = {
            event.downstream_vc for event in state.reservation_events
            if event.visible_at > state.cycle
        }
        pending_queues = {
            event.queue for event in state.reservation_events
            if event.visible_at > state.cycle
        }
        reserved_resources = {
            reservation[0] for reservation in reservations.values()
            if reservation is not None
        }
        admitted, blocked = [], []
        for flit in offered:
            if len(queues[flit.queue_key]) < self.config.switch.queue_capacity:
                admitted.append(flit)
            else:
                blocked.append(flit)
        compatible = set(self.config.compatibility.pairs)
        va_requests = frozenset(
            (queue, w)
            for queue, items in queues.items()
            if items and reservations[queue] is None and queue not in pending_queues
            for w in self.config.switch.vcs
            if (queue[2], w) in compatible
            and (queue[1], w) not in pending_resources
            and (queue[1], w) not in reserved_resources
            and state.ownership[(queue[1], w)] is None
        )
        va_intermediate = self.va_input.select(va_requests, state.va_input_state)
        va_grants = self.va_output.select(va_intermediate, state.va_output_state)
        sa_candidate_set = set()
        for queue, items in queues.items():
            reservation = reservations[queue]
            if not items or reservation is None:
                continue
            downstream_vc, packet = reservation
            if packet == items[0].packet_key and credits[downstream_vc] > 0 and (
                state.ownership[downstream_vc] is None
                or state.ownership[downstream_vc] == items[0].packet_key
            ):
                sa_candidate_set.add(queue)
        sa_candidates = frozenset(sa_candidate_set)
        sa_intermediate = self.sa_input.select(sa_candidates, state.sa_input_state)
        grants = self.sa_output.select(sa_intermediate, state.sa_output_state)
        return DynamicCycleProposal(
            state, offered, tuple(admitted), tuple(blocked),
            tuple(e.flit for e in state.departures if e.visible_at <= state.cycle),
            va_requests, va_intermediate, va_grants,
            sa_candidates, sa_intermediate, grants,
        )

    def commit(self, proposal: DynamicCycleProposal) -> "DynamicSwitchSimulator":
        if proposal.base_state != self.state:
            raise ValueError("proposal was not evaluated from this simulator state")
        state = self.state
        queues = {queue: tuple(items) for queue, items in state.queues.items()}
        for event in state.arrivals:
            if event.visible_at <= state.cycle:
                queues[event.flit.queue_key] += (event.flit,)
        queues_events = [e for e in state.arrivals if e.visible_at > state.cycle]
        departures = [e for e in state.departures if e.visible_at > state.cycle]
        credit_returns = [e for e in state.credit_returns if e.visible_at > state.cycle]
        reservations = dict(state.reservations)
        reservation_events = [e for e in state.reservation_events if e.visible_at > state.cycle]
        for event in state.reservation_events:
            if event.visible_at <= state.cycle:
                reservations[event.queue] = (event.downstream_vc, event.packet)
        credits = dict(state.credits)
        for event in proposal.base_state.credit_returns:
            if event.visible_at <= state.cycle:
                credits[event.downstream_vc] += 1
        ownership = dict(state.ownership)
        for queue, downstream_vc in proposal.va_grants:
            head = queues[queue][0]
            downstream_vc_key = (queue[1], downstream_vc)
            reservation_events.append(ReservationEvent(
                state.cycle + self.config.reservation_delay,
                queue, downstream_vc_key, head.packet_key,
            ))
        for queue in proposal.grants:
            head = queues[queue][0]
            reservation = reservations[queue]
            assert reservation is not None
            downstream_vc, packet = reservation
            if packet != head.packet_key:
                raise ValueError("reservation does not match the queue head packet")
            queues[queue] = queues[queue][1:]
            credits[downstream_vc] -= 1
            departures.append(DepartureEvent(state.cycle + self.config.switch.departure_delay, head))
            credit_returns.append(CreditReturnEvent(state.cycle + self.config.switch.credit_delay, downstream_vc))
            if head.tail:
                reservations[queue] = None
                ownership[downstream_vc] = None
            else:
                ownership[downstream_vc] = packet
        for flit in proposal.admitted:
            queues_events.append(ArrivalEvent(state.cycle + 1, flit))
        next_state = DynamicState(
            state.cycle + 1, queues, credits, reservations, ownership,
            self.va_input.commit(proposal.va_grants, state.va_input_state),
            self.va_output.commit(proposal.va_grants, state.va_output_state),
            self.sa_input.commit(proposal.grants, state.sa_input_state),
            self.sa_output.commit(proposal.grants, state.sa_output_state),
            tuple(sorted(queues_events)), tuple(sorted(departures)),
            tuple(sorted(credit_returns)), tuple(sorted(reservation_events)),
        )
        return DynamicSwitchSimulator(
            self.config,
            va_input_policy=self.va_input.policy,
            va_output_policy=self.va_output.policy,
            sa_input_policy=self.sa_input.policy,
            sa_output_policy=self.sa_output.policy,
            state=next_state,
        )

    def step(self, offered: Iterable[Flit] = ()) -> tuple["DynamicSwitchSimulator", DynamicCycleProposal]:
        proposal = self.evaluate(offered)
        return self.commit(proposal), proposal

    def _validate_offers(self, offered: tuple[Flit, ...]) -> None:
        seen_sources: set[int] = set()
        ports = set(self.config.switch.ports)
        connected = self.config.switch.connectivity.pairs
        for flit in offered:
            if flit.source in seen_sources:
                raise ValueError("at most one offered flit per source per cycle")
            seen_sources.add(flit.source)
            if flit.source not in ports or flit.destination not in ports:
                raise ValueError("flit endpoint is outside the port space")
            if flit.vc not in self.config.switch.vcs or (flit.source, flit.destination) not in connected:
                raise ValueError("flit is not legal under the static physical connectivity")
            if not flit.tail and flit.packet_id is None:
                raise ValueError("non-tail flits require an explicit packet_id")


def run_dynamic_stimulus(
    simulator: DynamicSwitchSimulator, offers: Iterable[Iterable[Flit]]
) -> DynamicRunResult:
    initial = simulator
    traces = []
    for cycle_offers in offers:
        simulator, trace = simulator.step(cycle_offers)
        traces.append(trace)
    return DynamicRunResult(initial, simulator, tuple(traces))
