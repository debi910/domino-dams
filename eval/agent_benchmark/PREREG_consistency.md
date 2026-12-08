# Pre-registration 2: do agents give the same answers every time?

Written and committed **before** the extra runs (Dec 8 2026, ~11:15 PM IST). This idea came **after** seeing run 1 (RESULTS.md): the raw-file agent built its own dam-to-river matching with choices of its own (search radius, name rules), so its answers may change from run to run, while agents reading one shared graph should not. Declared here as a second, separate test.

## Design
- Same 20 questions, same prompts, same scoring (score.py), same model. Three more runs per condition in fresh workspaces (/tmp/bench/{mcp,raw}{2,3,4}), so each condition has 4 runs including run 1.
- **Consistency** = share of the 20 questions on which all 4 runs of a condition give the same answer after normalisation (IDs upper-case, sets unordered, km rounded to 0.5 km, counts exact).
- Also reported: accuracy of each run against the sealed key (mean and min), tool calls, wall time.

## Hypotheses (set in advance)
- **C1:** Domino agents agree on at least 90% of questions across 4 runs.
- **C2:** raw-file agents agree on at least 20 percentage points fewer questions than Domino agents.
- **C3:** the lowest-scoring Domino run scores higher than the lowest-scoring raw-file run.
