# Decision log

Accepted requirements: Phase 1 implemented as baseline; DSEL next, Phase 2 after; NxN unicast, VOQs, static/dynamic VCs, non-speculative sep_if; cycle simulation, test harness, analytical performance only. Existing APIs remain usable. No proprietary material.

Proposed for review: symbolic AST rather than eager function composition; restricted grammar lowering into native simulators; explicit delay semantics; default fixed priority for parity; product VC encoding in canonical order; namespace separation; no arbitrary parallel or feedback semantics in first release. Do not promise general categorical functor laws beyond supported composition and normalization.

Open: exact constructor names and type annotations; whether separate standalone allocator elaboration is useful; where structural helpers belong; whether to expose normalized IR and encoding maps in a public result object; whether state injection should be part of first release; how to handle existing baseline defects and unify metrics without breaking API. Investigate reservation collision, packet JSON, random correlation, isolated sparse sources and stall accounting from baseline review. Do not treat these as tested bugs. No multicast design work beyond preserving extensibility. Future multicast may use fanout expansion and residual destination state, but no Phase 2 code now.
