# DSEL design v0.4 — Phase 1 integration

Status: proposal for review, not implemented. Supersedes v0.3. Repository baseline: [main](https://github.com/samvitkaul/switch_algebra/tree/main), inspected December 3, 2026. Phase 1A and 1B source and tests exist. Test execution was not performed during this review. The DSEL is the next milestone; Phase 2 multicast follows its acceptance.

**Preserve the algebraic language; reuse the execution engine.** Construct immutable architecture terms, validate and elaborate the supported subset into existing simulator configurations and policies. Do not build a second simulator or a generic compiler. Existing APIs remain supported.

Read in order: 00-baseline, 01-language, 02-ir, 03-allocation, 04-cycle-semantics, 05-experiments, 06-verification, 07-plan, 08-decisions, CODEX. All code examples are proposed interfaces unless explicitly marked existing.

Scope remains square unicast switches, Q[s,d,v], static identity or dynamic sparse VCs, non-speculative sep_if, logical cycle timing, scenario replay, property checks and analytical performance. No RTL, area, synthesis, physical timing or multicast implementation.
