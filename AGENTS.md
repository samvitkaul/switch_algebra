# Instructions for coding agents

Read docs/scope.md, docs/specification.md, docs/cycle_semantics.md and docs/verification.md before implementation. Follow ROADMAP.md. Treat the specification as a reviewable contract; document ambiguities rather than silently choosing protocol semantics.

- Start with a pure, small Python reference implementation, finite sets and projection maps. Do not introduce a general categorical framework or DSL compiler.
- Implement safety checks and tests alongside each primitive. Use pytest and Hypothesis; exhaustively enumerate small finite cases. Keep random seeds and canonical ordering explicit.
- Preserve evaluate/commit semantics. No mutation during evaluation; every effect must follow a committed event. Specify visibility of credits, grants, arrivals and releases.
- Keep traffic generation separate from the simulator; preserve replayable external stimulus and initial state. Never silently drop offered traffic: distinguish offered, admitted, blocked and delivered.
- Keep analytical assumptions explicit; compare only matched scenarios. Do not claim that independent random arbitration models characterize round robin.
- Keep static and dynamic VC resolution behind a common interface. Do not silently allow interleaving of packets on a shared downstream VC.
- No speculative allocation, multicast implementation (until phase 2), RTL, synthesis, physical timing or area modeling. Logical cycle delays are required.
- No proprietary examples, data, source code or architecture information; this repository is public.
- Preserve exploratory notes, counterexamples and limitations. Add tests for every bug fix. Do not claim tests passed unless actually executed.
- Prefer straightforward implementations before optimization. Later optimized backends must agree with reference traces under identical semantics.

## Development environment and checks

- Use the micromamba environment defined by `requirements.yaml`:
  `micromamba create -f requirements.yaml` and `micromamba activate sadev`.
- Run the test suite with `make test`. The Makefile invokes tools through
  `micromamba run -n sadev`, so activation is optional when using the targets.
- Run the full quality checks with `make check`: Ruff, Pyright, and a coverage
  run of the pytest suite followed by a coverage report.
- When development dependencies change, update `requirements.yaml` and keep
  the Makefile commands runnable in the `sadev` environment.
