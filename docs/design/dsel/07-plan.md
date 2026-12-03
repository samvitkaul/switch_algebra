# Implementation plan framework — DSEL milestone between Phase 1 and Phase 2

Codex should produce IMPLEMENTATION_PLAN.md after inspecting current checkout, not implement from this draft directly.

| Milestone | Work | Gate |
|---|---|---|
| D0 | Baseline inventory, run existing checks, document any defects and resolve AGENTS.md scope wording with reviewer | Baseline report |
| D1 | New dsel.py / ir.py, immutable nodes, field keys, structural constructors, normalization | AST and grammar tests |
| D2 | New elaborator (module name reviewable), static config extraction and policy binding | Exact static trace parity |
| D3 | Dynamic VC lowering, relation encoding, reservation delay | Exact dynamic trace parity, existing oracle unchanged |
| D4 | Examples and walkthrough integration; reuse native scenario, properties, analysis | Reproducible examples and metric definitions |
| D5 | Optional small experiment adapters / property combinators if justified; reviewed regression fixes separately | Full quality checks and review |
| Phase 2 | Multicast separate design | Only after DSEL acceptance |

Suggested files: src/switch_algebra/dsel.py, ir.py, elaborate.py; tests/test_dsel_ir.py, test_dsel_static.py, test_dsel_dynamic.py; examples/static_vc.py, dynamic_vc.py. Existing modules are dependencies, not replacement targets. Avoid broad refactors. Keep public package sep_if and policy constructors unchanged. No new dependency required for core language. Existing micromamba requirements.yaml and Makefile remain authoritative. Each milestone small commit, tests and review. Update ROADMAP and AGENTS only after plan approval, since current AGENTS explicitly discourages a DSL compiler: this is a small front end, not a general compiler.
