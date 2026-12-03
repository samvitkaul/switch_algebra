# Language surface

Proposed namespace `switch_algebra.dsel` avoids shadowing the existing exported executable `sep_if` and policies. Expressions are values, not simulator calls. `>>` is ordered stage composition; `*` is Cartesian product for domains or relations. Preserve Haskell-like brevity. `@` parallel and arbitrary feedback are future syntax, not executable v0.4 promises.

```python
from switch_algebra.dsel import *  # illustrative only; prefer explicit imports in production
P, V = Fin(16), Fin(8)
s, d, v, w = fields("s d v w")
X = complete(P)
Q = queues(X, V)

router = feedback(credits(depth=8, latency=4))(
      ingress(Q, depth=16)
    >> delay(1)                       # fixed admission visibility
    >> static_vc(w=v)
    >> credit_check(d, w)
    >> sep_if(s, d, RR())
    >> delay(1)                       # grant-to-departure
    >> egress(X)
)
sim = elaborate(router, seed=42)
```

Dynamic alternative:

```python
T = ordered(V)
va = sep_if(key(s, d, v), key(d, w), RR())
router = feedback(credits(depth=8, latency=4))(
      ingress(Q, depth=16)
    >> delay(1)
    >> dynamic_vc(T, allocator=va)
    >> delay(2)                       # reservation visibility
    >> credit_check(d, w)
    >> sep_if(s, d, RR())
    >> delay(1)
    >> egress(X)
)
```

Sparse product example: `V = Fin(2) * Fin(2) * Fin(4)` and `T = identity(M) * ordered(R) * complete(C)` with named factors M,R,C. Existing simulators require integer VCs, so product elements must be deterministically encoded to integers in declared order, with inverse labels available for reporting. No implicit tuple indexing into existing simulator. Defer product encoding if needed until after basic integer-space parity.

Policies `RR()`, `Priority()` and `Random()` are immutable descriptors. Default to `Priority()` where policy omitted to match Phase 1. `sep_if(a,b,p)` expands to `arbitrate(a,p) >> arbitrate(b,p)`; separate policies may be explicit. Do not conflate symbolic fields with runtime values. Unsupported stage orders, keys, delays or mappings raise clear validation errors; no silent approximation.
