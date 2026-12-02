# Analytical performance models

Let λ[s,d,v] be offered flits per cycle. A rate tensor does not specify burstiness, correlations, packet sizes or arbitration choice probabilities. Traffic generators must explicitly model those separately.

## Ideal crossbar region
For sustainable admitted traffic in a unit-speed switch, row and column sums of B[s,d]=Σ_v λ[s,d,v] must not exceed one. With ideal scheduling, B is a convex combination of partial permutation matrices (doubly substochastic form of Birkhoff–von Neumann). This is a capacity region, not a guarantee that sep_if stabilizes every admissible traffic matrix. Credit and reservation restrictions can tighten it.

## Independent selection collision model
Assume each source independently nominates at most one destination, with probabilities p[s,d] (row sum ≤1), and output arbitration is work conserving. E[G]=Σ_d (1−Π_s(1−p[s,d])). Under saturation and uniform independent nominations, E[G]=N(1−(1−1/N)^N), normalized limit 1−1/e. Not a universal throughput limit or round-robin prediction. Measure actual nomination probabilities and correlations when comparing to other policies.

## Credit bound
A single downstream VC with B credits and fixed consume-to-reuse interval L has sustained rate ≤min(1,B/L). Equality requires continuously eligible traffic and no other contention. Multiple VCs can share an output bandwidth cap; sum of their rates cannot exceed one.

## Queueing and latency
Little's law E[Q]=λ_admitted E[W] applies to stable stationary queues with consistent population and boundary definitions. Do not apply directly to unstable or transient workloads. Delay depends on burstiness, packet sizes, scheduling correlations and credits. Report warmup, observation interval, censoring and confidence intervals. Distinguish analytical bounds, exact results under assumptions, and empirical approximations.

## Traffic library
Uniform, permutation, hotspot, transpose (when index dimensions permit), incast, clustered and bursty. Provide composition of distributions and temporal processes; specify per-source injection capacity and whether load is measured in packets or flits. Same mean rate does not imply same latency.
