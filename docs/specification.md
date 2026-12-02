# Mathematical specification — working draft v0.2

## 1. Index spaces
Let P = {0,...,N-1}, V = {0,...,k-1}. Physical connectivity C ⊆ P×P. Queue indices U = {(s,d,v) : (s,d) ∈ C, v ∈ V}. Downstream VC indices W = P×V. Each q ∈ U has a FIFO Q[q]. Sparse VC compatibility T ⊆ V×V. Uniform VC counts and square physical ports are the initial restriction.

## 2. Fiber arbitration
For finite E and f:E→R, the fiber at r is f⁻¹(r). For active X⊆E, α_f(X)⊆X selects at most one member of every fiber, and exactly one if the fiber intersects X (work conservation). A policy consists of select(state, X) and commit(state, accepted). The order of a fiber and initial state are part of its policy. Selection is pure; update only on specified commit events.

For maps l:E→A and r:E→B, sep_if(l,r)(X) = α_r(α_l(X)). Since each stage only removes elements, both resource constraints hold for the final grant. It is not necessarily a maximal or maximum matching. For example X={(0,0),(0,1),(1,0)} with both inputs preferring output 0 produces only one grant although two are feasible.

## 3. VC resolution
Static policy uses w=φ(v), initially φ=id. T is the graph of φ. No competitive VA is needed for assignment: a nonempty queue is eligible if its downstream VC has a credit and packet ownership permits transfer. Single-flit packets simplify ownership; multi-flit packets sharing a VC need a separate locking rule to prevent illegal interleaving.

Dynamic policy uses E_VA={(s,d,v,w):(s,d,v)∈U,(v,w)∈T}. Left map l(s,d,v,w)=(s,d,v); right map r(s,d,v,w)=(d,w). Requesting heads with no reservation contend for unowned downstream VCs. sep_if selects new reservations; ownership is injective into W and held until the configured release event. Eligibility to allocate a VC and eligibility to transfer a flit are distinct predicates.

Both policies expose eligible candidates (q,w,flit_id) to SA, at most one per queue. Dynamic resolution requires a valid reservation and available credit; static resolution requires fixed mapping, credit and any ownership guard.

## 4. Switch allocation
On eligible candidates, l(q,w,flit_id)=s and r(q,w,flit_id)=d. SA=sep_if(l,r). Commit at most one flit per source and destination per cycle. The grant identifies the queue, downstream VC and specific flit; downstream resource consumption is atomic with grant acceptance. Credit and ownership checks must cover pending transfers, not just current visible counters.

## 5. State and transition
S=(Q,L,K,A,H): FIFO contents, packet reservations/ownership, downstream credits, arbiter states, pending pipeline and credit events. δθ(S,X)=(S',Y) with external arrivals/credit events X and observable departures/upstream credits Y. See cycle_semantics.md for proposed baseline. For each downstream VC, K'=K+returned−consumed, with 0≤K≤capacity. A consumed credit is reserved until returned; never count it twice.

## 6. Structural counts (dense connectivity and full VC relation)
N²k queues; Nk credit counters; dynamic VA has N²k input arbiters of radix k and Nk output arbiters of radix Nk. SA has N input arbiters of radix Nk, N output arbiters of radix N after input selection. These are logical contention counts, not hardware area estimates. Sparse relations reduce relevant fiber cardinalities.

## 7. Phase 2 boundary
Unicast d embeds into a destination set {d}. Multicast may require several output resources for one input read, so matching generalizes to resource incidence constraints A x ≤ b. Atomic multicast and fanout splitting have different commit/dequeue semantics. Defer the queue representation and allocation policy until phase 2.
