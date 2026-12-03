# Decision log

Accepted requirements: Phase 1 implemented as baseline; DSEL next, Phase 2 after; NxN unicast, VOQs, static/dynamic VCs, non-speculative sep_if; cycle simulation, test harness, analytical performance only. Existing APIs remain usable. No proprietary material.

Proposed for review: symbolic AST rather than eager function composition; restricted grammar lowering into native simulators; explicit delay semantics; default fixed priority for parity; product VC encoding in canonical order; namespace separation; no arbitrary parallel or feedback semantics in first release. Do not promise general categorical functor laws beyond supported composition and normalization.

Open: exact constructor names and type annotations; whether separate standalone allocator elaboration is useful; where structural helpers belong; whether to expose normalized IR and encoding maps in a public result object; whether state injection should be part of first release; how to handle existing baseline defects and unify metrics without breaking API. Investigate reservation collision, packet JSON, random correlation, isolated sparse sources and stall accounting from baseline review. Do not treat these as tested bugs. No multicast design work beyond preserving extensibility. Future multicast may use fanout expansion and residual destination state, but no Phase 2 code now.

D3 implementation decisions: dynamic lowering accepts one sparse `Relation` over
integer VC domains and the nine-stage grammar in the implementation plan. It
binds the two VA and two SA policy occurrences independently to the existing
`DynamicSwitchSimulator`; no second transition engine or dynamic trace type is
introduced. Product relations remain rejected with `DSEL008` until their
canonical factor encoding is specified. A visible reservation occupies its
`(destination, vc)` resource even when credit starvation prevents a committed
SA grant. This was confirmed by the directed regression test: otherwise a
second queue can nominate and reserve the same resource while the first
reservation is still live. The fix is isolated to the native dynamic
evaluation view and preserves evaluate/commit separation.

D5 acceptance-layer decision: the notebook feedback is addressed with a thin
`switch_algebra.dsel` experiment surface (`run_matched`, `replay_matched`, and
`summarize`). It retains the native `RunResult` and `DynamicRunResult` objects
and exposes `grant_count`/`grant_rate` separately from
`delivery_count`/`delivery_rate`. The helper reports finite-window counts only;
it does not add warmup, drain, retry, packet, or metric-normalization policy.
No property combinator or general comparison framework was added because the
existing invariant and analysis APIs are sufficient for this milestone.
