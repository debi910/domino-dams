# Results: agent benchmark (pre-registered in PREREG.md, commit 08550ca)

Run Dec 8 2026, 17:10-17:17 UTC. One run per condition, same model (Claude Opus 5.5 subagent). The answer key's sha256 matches the hash committed before the runs. Full scores: scores.json; answers and call logs: runs/.

| | A: Domino MCP over Relate | B: raw NID + NHDPlus + Python |
|---|---|---|
| Primary score (20 questions) | **100.0** | **88.3** |
| External truth Q01-Q05 (documented cascades) | 100 | 100 |
| Agent tool calls | 6 (33 MCP calls batched in 5 shell commands) | 17 (15 `run` commands, plus 1 direct Bash write: a rule break, inside its workspace) |
| Wall time | 6.2 min | 2.8 min |
| Tokens | 56k | 86k |

B lost points on Q11 (dams within 30 km downstream: 2 of 3) and Q18-Q19 (dam with most dams upstream in a county: wrong dam and count, because about 17% of SC and MI dams were not placed on a river by its snapping).

## Hypotheses
- **H1 (A at least 30 points above B): not supported.** The gap is 11.7 points.
- **H2 (A at least B on external truth): supported, as a tie** (both 100).
- **H3 (A fewer tool calls): supported** (6 vs 17), but A took longer and B used more tokens.

## What this means
A strong model with Python rebuilt a usable dam-to-river graph from the raw public files in under 3 minutes and matched Domino on every documented cascade. Domino's graph did not make the agent markedly more accurate on single-link questions. Where it differed was basin-wide questions (Q18, Q19), which depend on placing every dam; there the store-truth key is Domino's own snapping, which favours A by construction (stated in PREREG.md). We do not claim a measured accuracy win from the graph.
