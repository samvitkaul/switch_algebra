# Phase 1A milestone 4 — one-flit and multi-flit ownership

The static switch now accepts explicit multi-flit packet identity while
retaining one-flit packets as the default. A `Flit` with `tail=True` is a
complete one-flit packet unless a packet identity is supplied. A non-tail flit
must provide `packet_id`; its ownership key is `(source, packet_id)`.

Ownership policy: when a non-tail flit is granted on downstream VC `(d, v)`,
that VC is owned by its packet. Only the head of the owning packet remains an
eligible candidate. The ownership is released by a committed tail grant. A
packet on another input targeting the same downstream VC cannot interleave,
even when it is otherwise credit-eligible. FIFO order still governs multiple
flits in one VOQ. Ownership is committed only with a final grant and is not
reserved speculatively.

This policy is intentionally narrow: it assumes all flits of a packet use the
same static VOQ and downstream VC. It does not implement packet striping,
dynamic VC assignment, cancellation, multicast, or release on departure rather
than grant. Those alternatives require a separate protocol decision.

Directed tests cover ownership acquisition, non-interleaving, tail release,
and rejection of anonymous non-tail flits. The existing one-flit behavior is
unchanged because `tail=True` is the default.
