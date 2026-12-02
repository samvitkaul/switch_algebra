# Phase 1A milestone 3 — scenarios, replay, and measurements

`Stimulus` is an immutable sequence of offered flits and is independent of the
simulator. `seeded_uniform_stimulus` is one deterministic generator: it limits
each source to one offer per cycle, uses an explicit seed, and chooses only
legal destinations and configured VCs. The generated stimulus can be serialized
to canonical JSON and identified by a SHA-256 digest.

`Scenario` combines an initial `SwitchSimulator`, external `Stimulus`, and a
duration. `run_scenario` returns all cycle proposals plus the final immutable
simulator. Running the same scenario again is the replay operation; it does not
reuse or mutate the first run's state. This preserves both the initial state
and exact external stimulus as the replay inputs.

Run statistics distinguish offered, admitted, blocked, granted, and delivered
flits. Admission-to-delivery latency is measured only for delivered flits that
were admitted during the recorded interval. Credit stall fraction counts
queued candidates rejected solely because their visible downstream VC credit
was exhausted; it is not a queueing or fairness metric.

The analytical helpers expose two limited comparisons: the independent
nomination collision formula and the single-VC credit upper bound
`min(1, B/L)`. `Comparison` reports observed rate, expected/bounded rate, and
difference. These are not claims that independent random nominations model
round robin or that a finite transient run must attain a bound. Experiments
must state warmup, drain, offered-load process, seed, and matched architecture.

The scenario layer does not add traffic to the simulator, infer missing
arrivals, or silently retry blocked offers. Multi-flit ownership, dynamic VC
allocation, and confidence intervals remain future work.
