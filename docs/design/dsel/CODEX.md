# Codex planning handoff

Read AGENTS.md, ROADMAP.md, existing docs and all files in this folder. Inspect current checkout, including actual implementations and tests, and record git revision. Run baseline make test and make check in sadev where available; report failures or environment blockers. Treat Phase 1A/B as existing, not tasks to reimplement.

Produce docs/design/dsel/IMPLEMENTATION_PLAN.md only. Map proposed DSEL syntax to concrete existing APIs and exact cycle semantics. Identify unsupported constructs and show how diagnostics reject them. Specify files, minimal interfaces, test cases, migration/non-regression strategy and milestone gates. Review source findings in 00-baseline, reproduce or refute with proposed tests, separate fixes from feature work. Do not modify code or existing specifications during this planning task. If instructions conflict (AGENTS.md discourages DSL compiler), flag proposed minimal wording update for approval rather than bypassing instructions.

Prioritize compact Haskell-like architecture expressions and backend trace parity. No second simulator, generic compiler, speculative allocation, RTL or multicast. Phase 2 begins only after DSEL acceptance and separate design review. Stop after producing plan for user review.
