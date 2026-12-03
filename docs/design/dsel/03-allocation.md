# Allocation algebra and existing kernel

A resource map f:E→R partitions E into fibers. For active X⊆E, selection α_f(X) chooses at most one element per fiber, exactly one if nonempty under work-conserving policy. sep_if = α_right ∘ α_left. Contractivity implies final grants are a subset of nominations and satisfy both exclusivity constraints; maximality is not guaranteed.

Existing static and dynamic SA use QueueKey=(s,d,v), resource maps q[0], q[1]. Dynamic VA uses VAKey=(QueueKey,w), maps x[0], (x[0][1],x[1]). Translate symbolic key(s,d,v), key(d,w) accordingly. The SA request payload in the backend remains a queue key; resolved w is obtained from static identity or reservations, not a fourth key coordinate.

Existing policies rank full request keys, including output-side SA ranking over queue keys rather than only source ports. Preserve this behavior for parity. A source-based contender ordering would be a new policy, not an invisible refinement. Bind RR/priority/random descriptors to config.queue_keys or config.va_keys() in exact order. Use independent state slots per stage occurrence; commit only accepted final grants, never intermediate nominations. SeededRandom requires explicit seed and retains existing draw semantics. Do not change seed splitting for parity.

The existing allocation helper exposes requests/intermediate/grants and deliberately does not commit. Existing simulators directly call FiberArbiter.select; do not rewrite them just to use the helper. Test symbolic standalone sep_if lowering against the existing helper if added; architecture lowering only recognizes the supported pair of resource maps.
