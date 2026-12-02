# Mathematical notes and open questions

A map f:E→R partitions a finite request space into contention fibers. For active X, a work-conserving arbiter selects the image of a section of X→f(X). No symmetry-preserving deterministic section exists in general; priority order/state is extra structure. For fixed state, work-conserving selection is contractive and idempotent; distinct fiber operators generally do not commute. Relabeling is equivariant only when all relevant policy structure is transported.

Direct and inverse image on powersets satisfy f_! ⊣ f*. Sum along fibers counts resource usage; OR reduction marks active fibers; inverse image broadcasts eligibility. This supplies a small common structural vocabulary without a categorical compiler.

Sparse VC classes can be factored as V=M×R×C_v, with compatibility T=I_M⊗Z_R⊗J_Cv over the Boolean semiring (identity message class, ordered resource class, interchangeable VC). This is an illustrative public-literature-style factorization; not needed for static identity mapping. Disjoint message-class VA components can factor if their arbitration states are independent, but SA still shares physical ports.

Repeated residual sep_if can extend a matching to maximality under work-conserving selection on a fixed snapshot, not necessarily maximum cardinality. This is exploratory, not a phase 1 requirement.

Open questions: global fairness of final-grant-only pointer updates; static multi-flit ownership policy; effects of burst and correlated nominations on collision model; separating arbitration and credit bottlenecks; multicast atomic versus residual fanout semantics. Record failed hypotheses and counterexamples here as work progresses.

Reference: Becker and Dally (2009), https://doi.org/10.1145/1654059.1654112. The proposed algebra and VOQ architecture are independent adaptations, not claims of reproducing the paper's exact implementation.
