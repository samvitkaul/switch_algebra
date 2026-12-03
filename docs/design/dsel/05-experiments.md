# Experiments and analysis

Start by elaborating architecture terms and using existing APIs unchanged:

```python
sim = elaborate(router, seed=42)
stim = seeded_uniform_stimulus(sim.config, 1000, 0.8, seed=19)
result = run_scenario(Scenario(sim, stim))
assert_safe(result)
```

For dynamic use `seeded_uniform_stimulus(sim.config.switch, ...)` and `run_dynamic_stimulus(sim, stim.offers)`. These paths return different result types. Do not pretend the existing static Scenario accepts dynamic simulations. Later optional thin adapters may provide explicit common offered/admitted/blocked/granted/delivered metrics and replay; retain native traces. Preserve full packet metadata when adding serialization, with compatibility tests for old payloads. Record external stimulus, initial state, seeds and measurement window. Keep blocked offers distinct from delivered traffic; do not infer retry/drain policies.

The collision model E[G]=sum_d(1-product_s(1-p_sd)) assumes independent nominations. Existing SeededRandom does not guarantee this; test mathematical model against independent synthetic nominations, not arbitrary router traces. Credit bound min(1,B/L) applies per VC under stated assumptions. Distinguish grant and delivery rates; static RunResult uses delivered, dynamic uses granted. Existing credit_stall_fraction also reflects ownership eligibility. Do not relabel these silently. Report finite-window and warmup/drain assumptions.

Traffic mixtures, temporal epochs, property operators and richer sweeps are optional later DSEL work after architecture parity. Reuse existing scenario and analytical code rather than create parallel libraries. For sparse generators require defined behavior for isolated sources and canonical destination ordering before extending generator semantics.
