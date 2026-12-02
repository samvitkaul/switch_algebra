# Scope — draft v0.2

## Included
- Square N×N switches, unit-speed inputs and outputs initially, sparse physical connectivity.
- Logical FIFO per (source, destination, ingress VC): Q[s][d][v]. Independent logical queue capacities; shared storage is deferred.
- Non-speculative input-first separable allocation; static and dynamic VC assignment.
- Credit-controlled transfer, packet ownership where required, logical pipeline and credit return delays.
- Cycle-accurate reference simulator; deterministic, scenario-driven testbench; property checks and replay; analytical throughput, latency and utilization models for stated traffic assumptions.
- Multicast in phase 2 only.

## Excluded
RTL, gate counts, synthesis, physical timing, area, power, speculative allocation, asymmetric switches, full network simulation and arbitrary hardware-description frameworks.

## Review decisions
Proposed defaults (not user-mandated): Python, one flit per source ingress and per destination egress per cycle, one crossbar lane per port, one-flit packets first, static identity VC mapping, fixed deterministic downstream credit return model. Multi-flit ownership and release semantics must be settled before implementation. Logical queue storage is not a claim about physical buffer organization.
