# Phase 1B — dynamic VC reference path

Phase 1B adds `DynamicSwitchSimulator` while preserving the static simulator
and the same input-first SA interface. A queue head requests every compatible
downstream VC `(d, w)` that is not owned or pending reservation. Competitive VA
uses the same two fiber operators as SA: first one candidate per queue, then
one candidate per downstream VC. A reservation event becomes visible after
`reservation_delay`; the requesting queue cannot issue another VA request while
that event is pending.

Once visible, a reservation is required for SA eligibility. The reservation is
held for the packet and its downstream VC is owned by the packet after a
committed non-tail grant. Ownership and reservation are released on the
committed tail grant. Credits and departures use the static path's configured
logical delays. No speculative VA allocation or same-cycle VA-to-SA bypass is
performed.

The direct VA oracle independently implements the two fiber selections and is
compared against every request mask of a small dynamic instance. This is a
correctness oracle for the specified separable operator, not a maximum-matching
oracle.

Fairness reporting is deliberately bounded: `bounded_service_counts` reports
service counts and spread over an observed trace. It does not assert eventual
starvation freedom. The known separable counterexample remains possible when
input winners collide at an output, even if individual round-robin arbiters are
used. Static and dynamic runs can consume the same external offer sequence;
`run_dynamic_stimulus` exposes grant-rate results for matched comparisons.

Open limitations retained for review: reservation release is tail-grant based,
packet flits must remain in one static VOQ, and no confidence-interval or
warmup/drain policy is inferred by the library.
