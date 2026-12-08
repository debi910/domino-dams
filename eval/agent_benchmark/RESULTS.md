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

# Test 2: consistency across runs (PREREG_consistency.md, commit 42463ac)

Three more runs per condition, Dec 8 17:18-17:26 UTC (consistency.json, scores.json).

| | A: Domino (4 runs) | B: raw files (4 runs) |
|---|---|---|
| Questions on which all 4 runs agree | **20 / 20** | **17 / 20** (differ on Q18, Q19, Q20) |
| Score per run | 100, 100, 100, 100 | 88.3, 88.3, 85.8, 83.3 |
| External truth Q01-Q05 | 100 in every run | 100 in every run |
| Agent tool calls per run | 6, 6, 9, 12 | 17, 27, 14, 25 |

Raw-file answers to the basin-wide questions moved from run to run: Q18 upstream count 194 / 261 / 189 / 195, Q19 29 / 37 / 25 / 31, Q20 148 / 168 / 137 / 203. Each agent made its own snapping choices (radius 1 to 1.5 km, name and tributary rules, two of them hand-moved Edenville Dam).

- **C1 (Domino agents agree on at least 90%): supported** (100%).
- **C2 (raw-file agents agree on at least 20 points fewer): not supported.** The gap is 15 points.
- **C3 (worst Domino run beats worst raw run): supported** (100 vs 83.3), with the key bias stated in PREREG.md.

## Graph errors the agents found
Two of the four Domino agents flagged that the graph's answers to Q18 and Q19 look like placement errors: Bush Gardens Dam (SCD05059, river "Tr-Saluda River") was attached to the Saluda main stem 1 km away by nearest-line snapping, and Tertiary Pond Dam (MI02676, a Dow brine pond) sits on the Tittabawassee main stem. All four raw-file agents instead answered Saluda Dam and Sanford Dam, which are probably right. So on Q18-Q19 the answer key (Domino's graph) is likely wrong, and Domino's agents were consistently wrong with it. A check of the whole store finds 5,993 dams whose NID river is a tributary ("Tr-X") but which are snapped onto river X itself; 29 of the 608 flags have one in their chain.

# After the fix: re-keying the same 20 questions on the rebuilt store

After the tributary-snapping fix (domino/snap.py) and the national rebuild, `rekey.py` recomputed the answer key for the same 20 questions (`answer_key_rebuilt.json`). Four answers change: Q11 (MI00801 drops out), Q18 (now Upper Quail Hollow Dam SCD02261, 272 upstream), Q19 (now Sanford Dam MI00550, 36 upstream, which is what all four raw-file agents answered), Q20 (159). The runs above were not repeated; scored against the new key, the old-graph Domino answers get 90.8 and the raw-file runs 92.5, 97.5, 90.0 and 87.5.

So, plainly: the raw-file agents' independent snapping caught a class of error in Domino's graph that Domino's own agents could only suspect, and after the fix their basin-wide answers sit closer to the graph than before. Q18's new answer is itself a nearest-line snap (a "Tr-Senn Branch" dam placed on the Saluda 905 m away), so basin-wide counts remain the least certain part of the graph.
