# DSEL implementation plan

Status: proposed for review. This document plans the DSEL integration only; it
does not implement the language, change existing specifications, or begin
multicast work.

## 1. Baseline and constraints

The reviewed checkout is revision `2e761e805b86904f60143a885c636912cbc6ec1a38f9704af508e743f2272f10`.
Phase 1A and 1B are treated as existing execution backends and regression
anchors, not as reimplementation tasks.

Baseline commands were run in `sadev`:

- `make test`: **26 passed**.
- `make check`: **fails at Ruff** on import ordering in notebook cell 2 and
  cell 9. Pyright was not reached by the Makefile after Ruff failed. These are
  notebook quality fixes, not DSEL findings, and should be resolved before the
  DSEL acceptance gate.

The current working tree was clean before this planning document was added.
The actual repository `AGENTS.md` still contains the wording that discourages a
DSL compiler. The DSEL proposal is intentionally a restricted immutable front
end that lowers directly into existing simulators, but that wording should be
updated only after reviewer approval; this plan does not modify it.

Non-negotiable boundaries:

- preserve `evaluate`/`commit` and all existing event visibility semantics;
- do not introduce a second simulator, generic compiler, speculative
  allocation, RTL, or multicast;
- keep `sep_if`, policy constructors, simulator constructors, scenario APIs,
  and native traces usable unchanged;
- reject unsupported syntax and mappings rather than approximate them; and
- begin Phase 2 multicast only after DSEL acceptance and a separate design
  review.

## 2. Existing APIs to reuse

The front end should bind to these concrete interfaces rather than duplicate
their logic:

| DSEL concern | Existing implementation to reuse | Required parity detail |
|---|---|---|
| Ordered finite domains | `FiniteIndexSpace`, `SparseRelation`, `ResourceMap` | Preserve declared tuple order; relation pairs remain validated and sparse. |
| Policy execution | `FiberArbiter`, `FixedPriority`, `RoundRobin`, `SeededRandom` | Bind policy order to exact `queue_keys` or `va_keys()`; retain seed and per-resource draw semantics. |
| Allocation | `input_first_separable_allocation`, `sep_if` | Symbolic `sep_if(a,b,p)` is only a structural lowering to two existing fiber operators. |
| Static backend | `SwitchConfig`, `SwitchSimulator`, `SwitchState`, `CycleProposal`, `Flit` | Lower identity VC to the existing integer VC representation and preserve event ordering. |
| Dynamic backend | `DynamicConfig`, `DynamicSwitchSimulator`, `DynamicState`, `DynamicCycleProposal` | Lower sparse compatibility and reservation delay without introducing another transition engine. |
| External stimulus | `Stimulus`, `Scenario`, `run_scenario`, `replay`, `seeded_uniform_stimulus` | Static native API remains unchanged; dynamic continues to use `run_dynamic_stimulus` until an explicit adapter is reviewed. |
| Analysis and diagnostics | `analysis.py`, `properties.py`, `fairness.py`, `dynamic_oracle.py` | Reuse formulas and native trace types; do not relabel grants as deliveries or claim random-model equivalence to RR. |

The DSEL package should be namespace-separated as `switch_algebra.dsel`; it
must not shadow the existing top-level `sep_if` or policy exports.

## 3. Proposed small front end

Use frozen dataclasses and explicit constructors. Do not use a parser,
metaclasses, arbitrary executable lambdas, or a general categorical/DSL
compiler.

### 3.1 IR nodes and descriptors

Proposed files:

- `src/switch_algebra/ir.py`: immutable nodes, fields, domains, policy and
  credit descriptors;
- `src/switch_algebra/dsel.py`: user-facing constructors and `>>`/`*`
  composition; and
- `src/switch_algebra/elaborate.py`: normalization, validation, lowering,
  structural description, and diagnostics.

The minimal nodes are:

```text
Seq(stages)
Ingress(queue_space, depth)
Delay(cycles, role=None)
StaticVC(mapping="identity")
DynamicVC(compatibility, allocator)
CreditCheck(destination_field, vc_field)
Arb(left_key, right_key, policy)
Egress(physical_space)
Feedback(credit_spec, body)
```

Supporting values are `Field`, `Key`, `Fin(n)`, ordered sparse relations,
`CreditSpec(depth, latency)`, and immutable `PolicySpec` descriptors for
`RR()`, `Priority(order=None)`, and `Random(seed=None)`. `fields("s d v w")`
may be a convenience constructor, but fields remain symbolic values and are
never confused with runtime port or VC labels.

`Seq` normalization flattens nested sequences while preserving occurrence
order. It must not deduplicate equal-looking stateful nodes: two arbiter
occurrences receive independent state slots. `*` is limited to declared finite
domain/relation products and is not a general expression operator.

### 3.2 User-facing surface

The supported static shape is:

```python
P, V = Fin(16), Fin(8)
s, d, v, w = fields("s d v w")
Q = queues(complete(P), V)

router = feedback(credits(depth=8, latency=4))(
    ingress(Q, depth=16)
    >> delay(1)
    >> static_vc(w=v)
    >> credit_check(d, w)
    >> sep_if(s, d, RR())
    >> delay(1)
    >> egress(P)
)
sim = elaborate(router, seed=42)
```

The dynamic shape is:

```python
T = relation(V, V, [(0, 0), (0, 1), (1, 1)])
va = sep_if(key(s, d, v), key(d, w), RR())

router = feedback(credits(depth=8, latency=4))(
    ingress(Q, depth=16)
    >> delay(1)
    >> dynamic_vc(T, allocator=va)
    >> delay(2)
    >> credit_check(d, w)
    >> sep_if(s, d, RR())
    >> delay(1)
    >> egress(P)
)
```

`elaborate(expr, *, seed=None, state=None)` returns the existing static or
dynamic simulator. `describe(expr)` returns a pure normalized structural
summary, including resolved integer encodings and policy bindings. Whether
`describe` returns a dedicated frozen object or a stable mapping is an API
choice for review; it must not expose mutable runtime state.

## 4. Normalization, validation, and exact lowering

Elaboration has four explicit stages:

1. normalize `Seq`, products, and convenience constructors;
2. validate the restricted grammar, dimensions, orders, and stage placement;
3. extract a backend-neutral configuration and immutable policy descriptors;
4. instantiate exactly one existing backend with those extracted values.

The accepted grammar is intentionally narrow:

```text
Feedback(CreditSpec,
  Ingress(depth)
  >> Delay(1)
  >> (StaticVC(identity) | DynamicVC(T, va))
  >> [Delay(reservation_delay) for dynamic only]
  >> CreditCheck(d, w)
  >> Arb(s, d, policy)
  >> Arb(s, d, policy)
  >> Delay(departure_delay)
  >> Egress)
```

The two `Arb` nodes represent input and output SA stages. The symbolic
`sep_if` constructor expands to them in occurrence order. For dynamic VA,
the allocator keys must lower to `(QueueKey, w)` with resource maps
`x[0]` and `(x[0][1], x[1])`, matching `DynamicSwitchSimulator`.

Lowering rules:

- `Fin(n)` becomes the ordered integer tuple `range(n)` for the initial
  backend. Product elements are encoded deterministically in declared nested
  order; the encoding and inverse labels are returned by `describe`.
- `complete(P)` becomes the existing dense `SparseRelation`; sparse relations
  are passed through after validation.
- `queues(C, V)` becomes the backend’s ordered `queue_keys`; no implicit tuple
  indexing or unordered-set ordering is allowed.
- `static_vc(w=v)` is the only static mapping in v0.4 and lowers to the
  existing identity behavior.
- `dynamic_vc(T, allocator=va)` lowers to `DynamicConfig(switch,
  compatibility, reservation_delay)`.
- `Feedback(credits(depth=B, latency=L))` supplies `credit_capacity=B` and
  `credit_delay=L`; require `L >= departure_delay >= 1`.
- The mandatory ingress `Delay(1)` maps to existing admission visibility and
  does not create a generic delay queue.
- The dynamic reservation delay maps to `DynamicConfig.reservation_delay`.
- The final delay maps to `SwitchConfig.departure_delay`; no extra delay is
  inserted after departure or around credit return.
- Policy descriptors bind to exact backend domains. Separate stage occurrences
  receive separate state slots. `Random(seed=None)` is invalid for elaboration;
  `elaborate(..., seed=...)` supplies the deterministic seed without changing
  existing `SeededRandom` splitting.

Reject, rather than approximate:

- delay between credit check and either SA stage;
- arbitrary delay placement, missing mandatory arrival delay, or reservation
  delay less than one;
- a third allocator iteration, arbitrary feedback, `@` parallelism, or
  feedback nested inside another feedback;
- non-square or non-integer backend domains in the initial release;
- static VC mappings other than identity;
- keys that do not match `(s,d,v)` for SA or the specified dynamic VA keys;
- product relations without deterministic factor order/encoding;
- a policy order that omits, duplicates, or silently reorders request keys; and
- incompatible physical and queue/egress connectivity.

Proposed diagnostic type: `DselValidationError(code, path, message,
details=None)`. Stable codes make notebooks and tests reviewable:

| Code | Example rejection |
|---|---|
| `DSEL001` | non-square or mismatched physical domains |
| `DSEL002` | unsupported stage order or missing required stage |
| `DSEL003` | illegal delay placement or `L < D` |
| `DSEL004` | unsupported static mapping or dynamic compatibility shape |
| `DSEL005` | policy/order/seed mismatch |
| `DSEL006` | multiple feedback wrappers or arbitrary feedback |
| `DSEL007` | invalid symbolic key/field use |
| `DSEL008` | nondeterministic product or relation encoding |

Diagnostics should include the normalized stage path, for example
`body[4].delay`, so a user can correct a compact architecture expression
without reading elaborator internals.

## 5. Baseline findings: fixes versus DSEL feature work

These findings are kept separate from lowering. A DSEL parity test may expose a
baseline defect, but parity alone is not correctness.

| Finding | Classification | Reproduction/proposed test | Planned disposition |
|---|---|---|---|
| `make check` stops on Ruff import ordering in notebook cells 2 and 9 | quality regression | Run `make check` at D0; run Ruff on notebook cells after formatting | Small pre-DSEL notebook-only fix; no semantic change. |
| Dynamic VA excludes pending resources and owned VCs, but not every visible reservation owned by another queue | suspected correctness gap | Two queues request the same `(d,w)`; first reservation becomes visible while credit is unavailable; assert the second queue cannot reserve that resource | Add a directed regression test first; fix reservation-resource occupancy in the dynamic backend only after review. DSEL must preserve the reviewed result. |
| `Stimulus.to_json()` serializes id/source/destination/vc but drops `packet_id` and `tail` | confirmed metadata loss in current source | Round-trip a non-tail multi-flit packet and compare full `Flit` equality | Separate replay regression fix; preserve compatibility for old payloads with defaults. Do not hide it in DSEL. |
| `seeded_uniform_stimulus` calls `choice` on an empty destination tuple for an isolated sparse source | source-review defect | Sparse config with one source and no legal destination, injected at rate 1 | Decide and document behavior; preferred fix is explicit no-offer or validation error, not arbitrary destination invention. |
| Static `credit_stall_fraction` includes ownership stalls; dynamic result exposes grant rate while static result exposes delivery rate | metric-definition mismatch | Matched static/dynamic run reports native denominators side by side | Add explicit metric names/adapters only after review; do not relabel native fields. |
| Seeded random uses `seed + per-resource draw count` | semantic limitation, not bug | Compare against independent nomination model only with a separately generated nomination process | Preserve for parity; document that it does not characterize RR or independent source choices. |
| `Scenario` is statically typed for static results; dynamic uses `run_dynamic_stimulus` | interface split | Elaborate one static and one dynamic expression from the same stimulus and compare native traces/results | Keep native APIs; add only a thin explicitly named comparison adapter if DSEL examples need it. |

## 6. Test and migration strategy

New files:

- `tests/test_dsel_ir.py`: frozen-node immutability, `Seq` associativity
  normalization, occurrence preservation, fields/keys, product encoding, and
  `describe` stability;
- `tests/test_dsel_validation.py`: every `DSEL00x` diagnostic, invalid stage
  order, delay placement, mappings, dimensions, products, and policies;
- `tests/test_dsel_static.py`: direct-constructor versus elaborated simulator
  parity for fixed priority, RR, and seeded random; dense and sparse
  connectivity; no-credit, incast, tail, and replay traces;
- `tests/test_dsel_dynamic.py`: exact VA/SA request and grant parity,
  reservation delay, ownership, sparse compatibility, credit starvation,
  multi-flit packets, and direct VA oracle parity;
- `tests/test_dsel_examples.py`: execute the static/dynamic examples and
  notebook-facing `describe`/metric snippets without requiring a second
  simulator.

For each parity case compare by equality, not object identity:

- extracted config and ordered domains;
- policy kind, exact order, seed, and independent state slots;
- CycleProposal/DynamicCycleProposal requests, nominations, grants, arrivals,
  blocks, deliveries, credits, events, reservations, and ownership;
- final state, including all pending events and arbiter state; and
- full packet metadata once the replay regression fix is accepted.

Keep the current tests as regression anchors. Existing top-level imports and
constructors remain valid. DSEL tests add coverage; they do not rewrite native
tests around the symbolic layer. Each milestone should be a small commit with
tests and a reviewable `describe` output.

## 7. Milestones and gates

### D0 — baseline and scope approval

Record the revision and test/check results above. Resolve the notebook Ruff
failure separately. Obtain explicit approval for minimal AGENTS wording that
permits a restricted DSEL front end while retaining the no-general-compiler
boundary. Gate: clean `make test` and `make check`, accepted baseline issue list.

### D1 — immutable IR and normalization

Add `ir.py`/`dsel.py` constructors, fields, domains, products, policies, `Seq`
normalization, `describe`, and validation errors. No simulator changes. Gate:
AST immutability, stable normalization, deterministic encoding, and all invalid
grammar tests.

### D2 — static lowering

Add `elaborate.py` static extraction and bind to `SwitchSimulator`. Compare
direct and elaborated traces for all existing static policies and directed
cycle cases. Gate: exact static parity, no native API changes, independent
elaborations do not share policy state.

### D3 — dynamic lowering

Lower compatibility relations, dynamic VA keys, reservation delay, and four
independent dynamic policy states to `DynamicSwitchSimulator`. Run the
reservation-collision regression before declaring parity. Gate: exact dynamic
parity, direct VA oracle unchanged, explicit accepted limitation list.

### D4 — examples and feedback surface

Update the existing engineer walkthrough to construct at least one static and
one dynamic architecture expression, display `describe`, and run matched
stimulus through the existing native scenario paths. Preserve native traces
and metric denominators. Gate: examples execute in `sadev`, replay is
reproducible, and reviewers can identify unsupported syntax from diagnostics.

### D5 — optional thin adapters and acceptance

Only if justified by D4 feedback, add common metric/comparison adapters or
property combinators. Resolve reviewed baseline fixes separately from DSEL
commits. Gate: full test/check, parity for the accepted grammar, documented
limitations, clean examples, and reviewer sign-off.

## 8. Phase 2 boundary

No multicast code belongs in this plan. After DSEL acceptance, perform a
separate design review for destination-set representation, replication
bandwidth, atomic versus fanout-split transfer, per-destination credits, and
residual destination state. Only then extend the language or resource algebra
for multicast.
