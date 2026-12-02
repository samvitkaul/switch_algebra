"""Reference one-flit static-VC switch model for Phase 1A.

The simulator deliberately separates evaluation from commitment.  ``evaluate``
reads one immutable state snapshot and returns a proposal; ``commit`` returns a
new simulator with the proposal applied.  No queue, credit, or arbiter state is
changed during evaluation.
"""

from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from .fiber import FiberArbiter, FixedPriority, Policy
from .finite import FiniteIndexSpace, ResourceMap, SparseRelation

QueueKey = tuple[int, int, int]
VCKey = tuple[int, int]


@dataclass(frozen=True, order=True)
class Flit:
    """A one-flit packet with a stable identity."""

    flit_id: Hashable
    source: int
    destination: int
    vc: int
    packet_id: Hashable | None = None
    tail: bool = True

    @property
    def queue_key(self) -> QueueKey:
        return (self.source, self.destination, self.vc)

    @property
    def downstream_vc(self) -> VCKey:
        return (self.destination, self.vc)

    @property
    def packet_key(self) -> tuple[int, Hashable]:
        return (self.source, self.packet_id if self.packet_id is not None else self.flit_id)


@dataclass(frozen=True, order=True)
class ArrivalEvent:
    visible_at: int
    flit: Flit


@dataclass(frozen=True, order=True)
class DepartureEvent:
    visible_at: int
    flit: Flit


@dataclass(frozen=True, order=True)
class CreditReturnEvent:
    visible_at: int
    downstream_vc: VCKey


@dataclass(frozen=True)
class SwitchConfig:
    ports: tuple[int, ...]
    vcs: tuple[int, ...]
    connectivity: SparseRelation[int, int]
    queue_capacity: int
    credit_capacity: int
    departure_delay: int = 1
    credit_delay: int = 1

    @classmethod
    def square(
        cls,
        port_count: int,
        vc_count: int = 1,
        *,
        queue_capacity: int = 1,
        credit_capacity: int = 1,
        departure_delay: int = 1,
        credit_delay: int = 1,
    ) -> "SwitchConfig":
        ports = tuple(range(port_count))
        return cls(
            ports,
            tuple(range(vc_count)),
            SparseRelation(FiniteIndexSpace(ports), FiniteIndexSpace(ports),
                           ((s, d) for s in ports for d in ports)),
            queue_capacity,
            credit_capacity,
            departure_delay,
            credit_delay,
        )

    def __post_init__(self) -> None:
        if not self.ports or len(set(self.ports)) != len(self.ports):
            raise ValueError("ports must be a nonempty ordered set")
        if not self.vcs or len(set(self.vcs)) != len(self.vcs):
            raise ValueError("vcs must be a nonempty ordered set")
        if self.queue_capacity < 1 or self.credit_capacity < 1:
            raise ValueError("queue and credit capacities must be positive")
        if self.departure_delay < 1 or self.credit_delay < self.departure_delay:
            raise ValueError("require departure_delay >= 1 and credit_delay >= departure_delay")
        if tuple(self.connectivity.source.elements) != self.ports:
            raise ValueError("connectivity source must equal ports")
        if tuple(self.connectivity.target.elements) != self.ports:
            raise ValueError("connectivity target must equal ports")

    @property
    def queue_keys(self) -> tuple[QueueKey, ...]:
        connected = set(self.connectivity.pairs)
        return tuple((s, d, v) for s in self.ports for d in self.ports
                     for v in self.vcs if (s, d) in connected)


@dataclass(frozen=True)
class SwitchState:
    cycle: int
    queues: Mapping[QueueKey, tuple[Flit, ...]]
    credits: Mapping[VCKey, int]
    input_arbiter_state: Any
    output_arbiter_state: Any
    arrivals: tuple[ArrivalEvent, ...] = ()
    departures: tuple[DepartureEvent, ...] = ()
    credit_returns: tuple[CreditReturnEvent, ...] = ()
    ownership: Mapping[VCKey, tuple[int, Hashable] | None] = None  # type: ignore[assignment]


@dataclass(frozen=True)
class CycleProposal:
    """Pure evaluation output and the complete observable cycle trace."""

    base_state: SwitchState
    offered: tuple[Flit, ...]
    admitted: tuple[Flit, ...]
    blocked: tuple[Flit, ...]
    visible_credit_returns: tuple[CreditReturnEvent, ...]
    delivered: tuple[Flit, ...]
    ownership_acquired: tuple[tuple[VCKey, tuple[int, Hashable]], ...]
    ownership_released: tuple[tuple[VCKey, tuple[int, Hashable]], ...]
    queued_candidates: frozenset[QueueKey]
    candidates: frozenset[QueueKey]
    intermediate: frozenset[QueueKey]
    grants: frozenset[QueueKey]


class SwitchSimulator:
    """Pure-state reference model for static identity VC, unicast traffic."""

    def __init__(
        self,
        config: SwitchConfig,
        *,
        input_policy: Policy | None = None,
        output_policy: Policy | None = None,
        seed: int | None = None,
        state: SwitchState | None = None,
    ) -> None:
        self.config = config
        order = config.queue_keys
        input_policy = input_policy or FixedPriority(order)
        output_policy = output_policy or FixedPriority(order)
        domain = FiniteIndexSpace(order)
        self.input_arbiter = FiberArbiter(ResourceMap(domain, lambda q: q[0]), input_policy)
        self.output_arbiter = FiberArbiter(ResourceMap(domain, lambda q: q[1]), output_policy)
        if state is None:
            queues = {q: () for q in order}
            credits = {(d, v): config.credit_capacity for d in config.ports for v in config.vcs}
            state = SwitchState(
                0, queues, credits,
                self.input_arbiter.initial_state(seed),
                self.output_arbiter.initial_state(seed),
                ownership={(d, v): None for d in config.ports for v in config.vcs},
            )
        self.state = state

    def evaluate(self, offered: Iterable[Flit] = ()) -> CycleProposal:
        state = self.state
        offered_tuple = tuple(offered)
        self._validate_offers(offered_tuple)
        queues = {q: tuple(items) for q, items in state.queues.items()}
        credits = dict(state.credits)
        visible_arrivals = tuple(e for e in state.arrivals if e.visible_at <= state.cycle)
        for event in visible_arrivals:
            queues[event.flit.queue_key] = queues[event.flit.queue_key] + (event.flit,)
        visible_returns = tuple(e for e in state.credit_returns if e.visible_at <= state.cycle)
        for event in visible_returns:
            credits[event.downstream_vc] += 1
        delivered = tuple(e.flit for e in state.departures if e.visible_at <= state.cycle)

        admitted, blocked = [], []
        for flit in offered_tuple:
            if len(queues[flit.queue_key]) < self.config.queue_capacity:
                admitted.append(flit)
            else:
                blocked.append(flit)

        queued_candidates = frozenset(q for q, items in queues.items() if items)
        candidates = frozenset(
            q for q, items in queues.items()
            if items and credits[(q[1], q[2])] > 0
            and (state.ownership[(q[1], q[2])] is None
                 or state.ownership[(q[1], q[2])] == items[0].packet_key)
        )
        intermediate = self.input_arbiter.select(candidates, state.input_arbiter_state)
        grants = self.output_arbiter.select(intermediate, state.output_arbiter_state)
        return CycleProposal(
            base_state=state,
            offered=offered_tuple,
            admitted=tuple(admitted),
            blocked=tuple(blocked),
            visible_credit_returns=visible_returns,
            delivered=delivered,
            ownership_acquired=tuple(
                (q[1:3], queues[q][0].packet_key)
                for q in sorted(grants) if not queues[q][0].tail
            ),
            ownership_released=tuple(
                (q[1:3], queues[q][0].packet_key)
                for q in sorted(grants)
                if queues[q][0].tail and state.ownership[(q[1], q[2])] is not None
            ),
            queued_candidates=queued_candidates,
            candidates=candidates,
            intermediate=intermediate,
            grants=grants,
        )

    def commit(self, proposal: CycleProposal) -> "SwitchSimulator":
        if proposal.base_state != self.state:
            raise ValueError("proposal was not evaluated from this simulator state")
        state = self.state
        queues = {q: tuple(items) for q, items in state.queues.items()}
        visible_arrivals = [e for e in state.arrivals if e.visible_at <= state.cycle]
        for event in visible_arrivals:
            queues[event.flit.queue_key] = queues[event.flit.queue_key] + (event.flit,)
        arrivals = [e for e in state.arrivals if e.visible_at > state.cycle]
        departures = [e for e in state.departures if e.visible_at > state.cycle]
        credit_returns = [e for e in state.credit_returns if e.visible_at > state.cycle]
        effective_credits = dict(state.credits)
        ownership = dict(state.ownership)
        for event in proposal.visible_credit_returns:
            effective_credits[event.downstream_vc] += 1

        for flit in proposal.grants:
            queue = flit
            head = queues[queue][0]
            if head != self._head_for(queue, proposal):
                raise ValueError("grant is not the evaluated queue head")
            queues[queue] = queues[queue][1:]
            downstream_vc = (queue[1], queue[2])
            if effective_credits[downstream_vc] <= 0:
                raise ValueError("grant consumes unavailable credit")
            effective_credits[downstream_vc] -= 1
            if head.tail:
                ownership[downstream_vc] = None
            else:
                ownership[downstream_vc] = head.packet_key
            credit_returns.append(CreditReturnEvent(
                state.cycle + self.config.credit_delay, downstream_vc,
            ))
            departures.append(DepartureEvent(
                state.cycle + self.config.departure_delay, head,
            ))

        for flit in proposal.admitted:
            arrivals.append(ArrivalEvent(state.cycle + 1, flit))

        credits = effective_credits
        next_state = SwitchState(
            state.cycle + 1,
            queues,
            credits,
            self.input_arbiter.commit(proposal.grants, state.input_arbiter_state),
            self.output_arbiter.commit(proposal.grants, state.output_arbiter_state),
            tuple(sorted(arrivals)), tuple(sorted(departures)), tuple(sorted(credit_returns)),
            ownership,
        )
        return SwitchSimulator(
            self.config,
            input_policy=self.input_arbiter.policy,
            output_policy=self.output_arbiter.policy,
            state=next_state,
        )

    def step(self, offered: Iterable[Flit] = ()) -> tuple["SwitchSimulator", CycleProposal]:
        proposal = self.evaluate(offered)
        return self.commit(proposal), proposal

    def _head_for(self, queue: QueueKey, proposal: CycleProposal) -> Flit:
        # The evaluated candidate identifies a queue; the queue's start-of-cycle
        # head is the only flit that can be committed in this model.
        state = proposal.base_state
        visible = [e.flit for e in state.arrivals if e.visible_at <= state.cycle and e.flit.queue_key == queue]
        current = state.queues[queue] + tuple(visible)
        return current[0]

    def _validate_offers(self, offered: tuple[Flit, ...]) -> None:
        seen_sources: set[int] = set()
        known_ports = set(self.config.ports)
        known_vcs = set(self.config.vcs)
        connected = self.config.connectivity.pairs
        for flit in offered:
            if flit.source in seen_sources:
                raise ValueError("at most one offered flit per source per cycle")
            seen_sources.add(flit.source)
            if flit.source not in known_ports or flit.destination not in known_ports:
                raise ValueError("flit endpoint is outside the port space")
            if flit.vc not in known_vcs or (flit.source, flit.destination) not in connected:
                raise ValueError("flit is not legal under the static connectivity/VC map")
            if not flit.tail and flit.packet_id is None:
                raise ValueError("non-tail flits require an explicit packet_id")
