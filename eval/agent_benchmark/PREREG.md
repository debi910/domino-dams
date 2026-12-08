# Pre-registration: does the Domino graph help an AI agent answer dam-cascade questions?

Written and committed **before either agent ran** (Dec 8 2026, ~11 PM IST). Nothing below changes after the runs; any deviation is reported in RESULTS.md.

## Question
Given the same model, the same 20 questions and the same budget, does an agent with Domino's MCP tools over the Relate graph answer more accurately than an agent with the raw public inputs (NID + NHDPlus files) and Python?

## Conditions
- **A, Domino:** `/tmp/bench/mcp/mcp <tool> '<json>'` only (Domino MCP server: find_dam, what_if, worst_chains, explain_dam, state_overview, read_cypher over store/domino.rl). Every call is logged.
- **B, raw files:** `/tmp/bench/raw/run '<shell command>'` only, in a workspace holding the NID snapshot (nid_2026-12-08.csv.gz), NHDPlus V2.1 network + flowlines for VPU 03N (South Carolina) and 04 (Great Lakes, Michigan), the sourced truth CSVs, and Python with pandas, pyarrow, shapely, numpy, scipy (no Relate, no Domino code). Every call is logged.
- Same model (Claude Opus 5.5, run as a Claude Code subagent), same prompt template, one run each, budget 80 tool calls and 45 minutes. Agents are told not to read anything outside their workspace (instruction, not a sandbox; logs are checked afterwards).

## Questions
`questions.json` (20), built by `make_questions.py` with seed 2026:
- Q01-Q05 **external truth**: next dam / dam order in three documented cascades (Tittabawassee 2020, Twelve Mile Creek 2015, Gills Creek 2015), from data/truth/known_chains.csv and its sources.
- Q06-Q20 **store truth**: sampled next-dam links, dams within 30 river km downstream, lower-rated dams within 20 km upstream of a High-hazard dam, failed-2015 dam pairs, most-upstream-dams High-hazard dam in a county, a Michigan count. Answers come from the Relate store.

Answer key sha256: `17b12010ae1c680ac45c1848666f40d2c64a7bb411dfb6955d0d66ec33e1623d` (key kept outside the repo until both runs finish, then committed as answer_key.json).

## Scoring (score.py)
Per question 0 to 1: next_id / ordered_ids / count exact; next_id_or_name: right ID or a name containing the documented dam; next_id_km: ID right = 0.5, plus 0.5 if km within 25%; id_set / pair_set: Jaccard (1 if both empty); argmax_count: ID 0.5 + count within 10% 0.5; count_tol: within 10% = 1, within 25% = 0.5.

**Primary metric:** mean score x 100 over all 20. **Secondary:** mean over Q01-Q05 (external truth only), tool calls, wall time.

## Hypotheses (set in advance)
- **H1:** A scores at least 30 points higher than B on the primary metric.
- **H2:** A scores at least as high as B on the external-truth questions Q01-Q05.
- **H3:** A uses fewer tool calls than B.

## Known bias, stated now
Store-truth answers are Domino's own river snapping, so they favour A by construction wherever B snaps dams differently. That is why Q01-Q05 (external truth) are reported separately, and why H2 exists. One run per condition, so no variance estimate.
