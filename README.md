# Domino: dams rated as if they stood alone

**Live demo: https://silver-mooncake-4ade16.netlify.app/** (Relate runs in your browser as WebAssembly; no login, no API key)
<!-- VIDEO LINK: add the YouTube/Vimeo URL here at submission -->

On 19 May 2020, Edenville Dam on Michigan's Tittabawassee River failed, and its flood "overtopped and destroyed the downstream Sanford Dam" ([ASCE Civil Engineering, May 2022](https://asce.org/publications-and-news/civil-engineering-source/civil-engineering-magazine/article/2022/05/michigan-dam-failures-were-foreseeable-and-preventable-report-finds)). Domino's river graph puts Sanford 18.0 km below Edenville.

Dams fail in chains. FEMA's federal guidelines (FEMA P-333) say a dam whose failure would contribute to the failure of a dam below it should be rated at least as high as that dam. FERC asks hydro licensees to consider "the domino effect" case by case ([FERC Engineering Guidelines Ch. 6, July 2015, §6-3.2.2](https://damtoolbox.org/images/c/ca/CH6.pdf)).

The U.S. National Inventory of Dams (NID), however, records each dam's hazard class as its regulator set it, and nothing in the inventory says which dams sit above which. **Domino builds that missing river graph for the whole lower 48 in [Relate](https://github.com/relatedb/relate)**: every NID dam placed on the national NHDPlus river network, every dam linked to the next dam downstream, and the buildings beside the river below each one. Then it asks, in Cypher, **which dams are rated below a dam that their failure could take down, directly or through a chain of dams.**

A flag is a reason for an engineer to look. It is not a finding that a rating is wrong.

**In one minute**
- **192 dams in 37 states could topple a High-hazard dam and have no Emergency Action Plan on file.** Their own rating says they need none, so if one fails, no plan starts the warning for the 60,153 buildings below the High-hazard dams they reach.
- **The red list: 27 of them are also rated Poor or Unsatisfactory** by their own inspectors; 7 are not regulated by their state.
- **Checked against outside sources** (pre-registered, 95% ranges): 91.6% (91.3–91.9%) of 25,989 river links agree with ResNet, an independent peer-reviewed US dam network (*Scientific Data* 2025), and in real floods, dams just downstream of a failed dam failed 3.6 times as often (1.4–9.0) as equally close dams off its river (p = 0.006).
- **Same answer three ways:** Relate Cypher, plain recursive SQL (DuckDB) and a plain-Python walk return the identical 579 / 192 / 27 dams, checked in CI.
- **Honest about the gaps:** for 577 more no-plan dams above a High-hazard dam, the records can't say: NID lacks the storage figures to test the chain. Domino neither flags nor clears them, and lists them. All three lists are [frozen with a hash](eval/frozen/README.md) so anyone can check them against the next NID release.
- **A map cannot find them** (pre-registered): "High-hazard dam within 10 km" flags 28,909 dams, only 5.4% of them really upstream, and still misses a quarter.
- **One Relate file does it all**: the audit is Cypher on `store/domino.rl`, the same file answers AI agents over MCP and runs in your browser as WebAssembly, and an agent's warning list is checked by code against the graph.

## For judges: check the headline in one command

With the [Relate CLI v1.5.0](https://github.com/relatedb/relate/releases/tag/v1.5.0) and this repo, one query on the committed store (about 20 s):

```bash
relate --read-only -d store/domino.rl "MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(d:Dam)
WHERE d.hazard_rank > u.hazard_rank
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= 0.5 AND r.placement >= 1 AND r.river_km >= 0.1)
  AND reduce(km = 0.0, r IN relationships(p) | km + r.river_km) <= 150
RETURN count(DISTINCT u) AS rated_below_a_dam_they_could_topple,
       count(DISTINCT CASE WHEN d.hazard = 'High' AND u.eap IN ['No', 'Not Required'] THEN u END) AS no_plan_above_a_high_hazard_dam"
```

Expected output:

```
rows[1]{rated_below_a_dam_they_could_topple,no_plan_above_a_high_hazard_dam}:
  579,192
```

Two more checks, each about a minute:
- `pip install duckdb && python eval/sql_crosscheck.py` loads the same dams and links into DuckDB and walks them with one `WITH RECURSIVE` query. Expected: the same 579 / 192 / 27 dams and the same 673 dam pairs as the Cypher (`"identical_pairs": true`).
- `python scripts/crosscheck.py` reads only dams and single links from the store and walks every chain in plain Python, with no variable-length Cypher. Expected: `flags 579 (Cypher 579) · blind spot 192 (Cypher 192) · red list 27 (Cypher 27)`.
- `bash scripts/smoke.sh` asserts every headline number with the CLI alone and ends with `ALL CHECKS PASSED`. CI runs it on every push.

## How it uses Relate

**Mode: single `.rl` file.** **Why:** the whole national audit has to travel as one reproducible artifact that a judge, an AI agent and a browser can all open with no import step and no server. The same file answers the CLI, the MCP server (`relate serve`) and, cut into per-state pieces, Relate-WASM in the page.

`store/domino.rl` is committed. It is 65 MB and holds 91,455 dam nodes, 564,147 river reaches, 69,249 dam links, 4 failure events and 1 run-provenance node. The bundle is written with batched `UNWIND` and compacted with `relate clone` (190 MB → 65 MB).

```
(:Dam {hazard, release_af, height_ft, buildings_10km, ...})-[:FLOWS_TO {river_km, travel_h, p_overwhelm, checks, placement}]->(:Dam)
(:Dam)-[:SITS_ON {snap_m, quality, pos}]->(:Reach {comid, km, da_sqkm, q_ma_cfs})-[:DOWNSTREAM]->(:Reach)
(:Dam)-[:FAILED_IN {source, rating_at_event}]->(:Event)
(:Run {nid_sha256, code_commit, seed, atten_k_per_km, scenario})
```

**The audit is a Cypher query.** The FEMA P-333 rule, applied transitively, is a variable-length `FLOWS_TO*1..10` match. It uses `all()` over every hop's screen result and `reduce()` over river distance (`queries/consistency.cypher`, about 30 s on the national store). The graph checks walk up to 500 `DOWNSTREAM` reaches per link.

The core of the blind-spot rule. It returns 221 dam-to-High-dam pairs from 192 dams; `queries/blind_spot.cypher` adds the evidence tier and keeps one target per dam.

```cypher
MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(d:Dam {hazard: 'High'})
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank
  AND u.eap IN ['No', 'Not Required']                          // no Emergency Action Plan on file
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= $p      // every hop passes the breach screen
          AND r.placement >= 1 AND r.river_km >= 0.1)          // both dams placed confidently, not one impoundment
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= $maxKm
RETURN u.id, u.name, d.id, d.name, km, length(p) AS hops, d.buildings_10km
```

## The blind spot: no one is set to warn the people below

An Emergency Action Plan (EAP) is the document that says who the dam owner calls, and who gets evacuated, when a dam starts to fail. FEMA's guidance says "Each high hazard potential or significant hazard potential dam should have an EAP" ([FEMA P-2181, fact sheet 2.3 "Dams and Reservoirs", March 2022](https://www.fema.gov/sites/default/files/documents/fema_p-2181-fact-sheet-2-3-dams-and-reservoirs.pdf), citing FEMA P-64). A Low-hazard dam needs none, because its own failure is rated harmless. NID records each dam's plan as Yes, No, or NR, "Not Required by submitting agency" (NID data dictionary).

So a Low-hazard dam that can take down a High-hazard dam below it is a dam whose failure starts a disaster that no plan covers. The plan of the High-hazard dam is written for that dam failing, not for a flood wave arriving from upstream. Finding these dams needs the river graph: the plan field is on one dam, the danger is on another, and the link between them is a chain of river reaches.

| From the national store (`queries/blind_spot.cypher`, asserted in `scripts/smoke.sh`) | |
|---|---|
| **Dams that could topple a High-hazard dam and have no EAP on file in NID** | **192**, in 37 states (113 marked "Not Required", 79 "No"; 155 rated Low, 37 Significant) |
| …by strength of evidence | tier A 33 · B 70 · C 89 (same tiers as the audit below) |
| High-hazard dams they reach | 149, with 60,153 buildings beside the 10 km of river below them |
| …of which the High-hazard dam itself has no plan on file either | 29 of the 149 (23 "No", 6 "Not Required"), reached by 31 of the 192 |

Examples: **Brockton Reservoir Dam (MA00786)**, Significant, no EAP, 1.4 km above **Waldo Lake Dam (MA00426)**, High, 3,482 buildings below (tier A). **New Camp Site Dam (NJ00412)**, Low, plan "Not Required", 1.9 km above **Clementon Lake Dam (NJ00410)**, High, 2,263 buildings (tier A). **Braemar Lake Dam (MI00694)**, Low, plan "Not Required", reaches **Linden Mill Dam (MI00062)**, High, through Holly and Fenton dams over 24.3 km: three failures away, so no single-dam rating sees it.

**The red list (`queries/red_list.cypher`): 27 of the 192 are also rated Poor or Unsatisfactory by their own inspectors.** No plan, a known-weak dam, and a High-hazard dam below it: 27 dams in 11 states, reaching 23 High-hazard dams with 10,600 buildings below them; 7 of the 27 are not regulated by their state at all (NID "State Regulated Dam" = No). Worst by buildings at risk: **Indian Lake (RI03204)**, Poor, no plan, not state-regulated, 3.3 km above **Peace Dale Pond**, High, 1,588 buildings. **Snyder Dam (NC04570)**, Poor, no plan, 0.4 km above **Holding Lake Dam**, High, 1,046 buildings.

**Independently confirmed:** an outside, peer-reviewed dam network built with different code ([ResNet, Hurst et al., *Scientific Data* 2025](https://www.nature.com/articles/s41597-025-06315-8)) agrees with **119 of the 136** blind-spot chains it can check (87.5%), and with 91.6% of all 25,989 Domino links it covers (pre-registered, [`eval/results/RESNET.md`](eval/results/RESNET.md)). ResNet links dams; it does not look at hazard ratings or emergency plans. Domino is what reads the two together.

**Where the records can't say (`queries/cant_say.cypher`): 577 more dams.** They have no plan on file and sit upstream of a High-hazard dam (242 of them, 130,010 buildings below), but at least one link in the chain could not be screened because NID lacks the figures it needs, mostly the dam below's maximum storage or the dam above's storage. Domino does not flag them and does not clear them: it lists them ([`eval/results/cant_say.csv`](eval/results/cant_say.csv)) as the data a state would need to fill in first.

**Frozen for checking later:** the 27, the other 165 and the 577 are fixed in [`eval/frozen/`](eval/frozen/README.md) with a sha256 before judging; `eval/frozen/check_against_nid.py` reports, on any later NID release, how many gained a plan or changed rating.

"No plan on file" is what NID records. Plans can exist that a state did not report, and this is not a legal finding. Full list: [`eval/results/blind_spot.csv`](eval/results/blind_spot.csv).

## Is it right? Checks against outside sources

| Check | Result |
|---|---|
| **Against an independent peer-reviewed network** ([ResNet, Hurst et al., *Scientific Data* 2025](https://www.nature.com/articles/s41597-025-06315-8), [data CC BY 4.0](https://doi.org/10.5281/zenodo.15644268)); pre-registered in [`eval/PREREG_resnet.md`](eval/PREREG_resnet.md) | **91.6%** (95% range 91.3–91.9%) of 25,989 comparable links agree; 87.5% (80.9–92.1%) of blind-spot chains; 92.6% (89.7–94.7%) of the 418 flag chains it can check. All three bars (85%) pass ([`eval/results/RESNET.md`](eval/results/RESNET.md)) |
| Documented dam chains linked correctly (Tittabawassee 2020, Twelve Mile Creek 2015, Rockyford 2015) | **6 / 6**. Nearest-river snapping on the same network gets 5 / 6 and misses Smallwood → Edenville. |
| Every national river-walk link that has a reach path in the store re-walked in Cypher along the reach graph (`queries/check_links.cypher`, shortestPath over up to 500 `DOWNSTREAM` hops). This checks the pipeline against the graph, not against real rivers; the ResNet comparison and the documented chains are the checks against an outside source. | **59,897 / 59,897 consistent** (of 59,899 links found by walking between reaches, 2 have no stored path; the other 9,350 links join two dams on the same reach) |
| Links derived in Cypher alone vs the Python pipeline, Michigan (`queries/derive_links.cypher`) | **713 / 727 agree**. The other 14 sit at the 150 km cap (Cypher counts whole reaches) or are two dams at the same point of a reach. |
| Plain-Python re-walk of every chain from single links (`scripts/crosscheck.py`) | **579 / 192 / 27**, identical to the Cypher results |
| Plain recursive SQL in DuckDB (`eval/sql_crosscheck.py`, one `WITH RECURSIVE` query) | **579 / 192 / 27**, and the identical 673 dam pairs |
| Unit tests + CI (checksum-verified Relate CLI, smoke test of the committed store) | CI green |

### Real failures: do dams on the same river fail together? (pre-registered)

Dams near each other share rainfall, so a map alone predicts some co-failure. The question is whether being **on the same river** adds anything beyond being **close on a map**.

[`eval/graph_lift.py`](eval/graph_lift.py) tests this; its design was fixed in the docstring before the first run. It takes every dam that failed in the SC Oct 2015 flood, Hurricane Matthew 2016 or Hurricane Florence 2018. For each, it looks at every other SC dam within 25 km in a straight line and asks whether that dam also failed.

| Relationship to the failed dam (straight-line distance held equal) | Pairs | Also failed | Mantel-Haenszel odds ratio vs not connected | Permutation p |
|---|---|---|---|---|
| **Downstream on the river graph** | 36 | 10 (28%) | **3.6** (95% range 1.4–9.0) | **0.006** |
| Upstream on the river graph | 42 | 10 (24%) | 2.8 (1.2–6.5) | 0.014 |
| Not connected | 4,580 | 264 (5.8%) | 1 | |

The result holds at 10 km (OR 4.0, p = 0.005) and at 50 km (OR 3.1, p = 0.011). Pairs that share a failed dam are not independent, so we also resampled whole failed dams (10,000 draws): the downstream odds ratio stays above 1 in 98% of draws, 95% range 1.1–8.6 ([`eval/intervals.py`](eval/intervals.py), [`eval/results/intervals.json`](eval/results/intervals.json)).

River connectivity carries real signal at equal distance, and a map cannot say which dam is *below* which.

Full output: [`eval/results/graph_lift.json`](eval/results/graph_lift.json).

## Is a graph needed, or would a map do? (pre-registered)

Without a river graph, the obvious way to look for these dams is a map: list every no-plan dam with a High-hazard dam nearby. We fixed the rules and pass criteria in [`eval/PREREG_mapbaseline.md`](eval/PREREG_mapbaseline.md) before computing anything, then ran [`eval/map_baseline.py`](eval/map_baseline.py) over all 64,682 no-plan dams and 16,283 High-hazard dams.

| Rule | Dams flagged | Actually upstream of that High dam on the river | Finds the 192 |
|---|---|---|---|
| Map: a High-hazard dam within 10 km | 28,909 | **5.4%** (5.1–5.6%) | 75% (68–81%) |
| Map + same river name, 10 km | 7,421 | 8.4% (7.8–9.0%) | 36% (29–43%) |
| Map: within 25 km | 51,213 | 6.1% (5.9–6.3%) | 94% (89–96%) |
| **Domino river graph** | **192** | reference | **192** |

A map sends a reviewer to 28,909 dams, 19 of every 20 of which cannot send water to the High-hazard dam beside them, and it still misses a quarter of the real cases. 48 of the 192 are more than 10 km in a straight line from the dam they reach (up to 63 km), and 23 reach it only through a chain of dams. All three pre-registered hypotheses pass ([`eval/results/MAP_BASELINE.md`](eval/results/MAP_BASELINE.md)). The graph's 192 are the reference here, so this table measures what a map misses and how much noise it adds; the graph itself is checked against outside sources in the section above.

## Who must be warned? (the agent)

The app's **Agent** tab answers "if this dam failed, who must be warned?" and then proves its answer:

- **Recorded AI runs (no key):** Claude Opus 5.5 in a Claude Code session answered three questions using the Domino MCP tools; the raw tool logs are in [`examples/warning_runs/`](examples/warning_runs/). The page re-runs every tool call live in Relate-WASM, not as a playback.
- **Guided (no AI):** the same steps written in code, for any dam you pick.
- **Your own key:** Anthropic, OpenAI, Google Gemini, or any OpenAI-compatible endpoint (Ollama, LM Studio, OpenRouter). The key goes from your browser straight to that provider; nothing in this repo or the hosting needs a key.
- **The Checker** is code, not a model. It re-runs the graph and checks every dam the answer names, its hazard class, plan status, river km and building count, the counties to warn, the first plan in the chain, that no dam in the chain was left out, and that every NID id in the text exists. `tests/app/agent_e2e.js` plants a wrong building count in a fake model's answer and the Checker catches it.

To use the tools from your own AI client, register `scripts/domino_mcp.py` (stdio) with it. The repo's `.mcp.json` already does this for Claude Code. Formats for other clients, using an absolute path to the clone (check your client's docs if its format has changed):

| Client | Where | Entry |
|---|---|---|
| Claude Desktop | `claude_desktop_config.json` | `"mcpServers": {"domino-tools": {"command": "python3", "args": ["/path/domino-dams/scripts/domino_mcp.py"]}}` |
| Cursor | `.cursor/mcp.json` | same `mcpServers` entry |
| Gemini CLI | `~/.gemini/settings.json` | same `mcpServers` entry |
| VS Code (Copilot agent mode) | `.vscode/mcp.json` | `"servers": {"domino-tools": {"type": "stdio", "command": "python3", "args": ["/path/domino-dams/scripts/domino_mcp.py"]}}` |
| OpenAI Codex CLI | `~/.codex/config.toml` | `[mcp_servers.domino-tools]` with `command = "python3"` and `args = ["/path/domino-dams/scripts/domino_mcp.py"]` |

The server needs `pip install -r requirements.txt` (the `relate` Python package) and reads `store/domino.rl`.

## What it finds (NID snapshot 2026-12-08, lower 48)

| | |
|---|---|
| NID dams placed on the river network | **86,426** of 91,455 lower-48 NID dams (272 outside the lower 48, 160 without coordinates and 1 without an NID id left out; 5,029 left unplaced: no river line within 1.5 km, or a tributary dam whose only nearby line is the main river it is a tributary of) |
| NHDPlus V2.1 river reaches in the graph (all 21 regions, joined across regions) | **564,147** on dam paths, out of 2.69 million |
| Dam-to-dam river links (next dam downstream, ≤ 150 km) | **69,249**, of which 3,863 cross a state line |
| Links where the upstream dam is rated below the next dam down | 16,840 |
| …and the sunny-day screen flags it (≥ 50% of draws; a screen for review, not a prediction) | 1,835 |
| **Dams rated below a dam their failure chain reaches** (every hop screened, both dams placed confidently, dams under 100 m apart treated as one impoundment, ≤ 150 km; `queries/consistency.cypher`) | **579**, in 45 states; **57 of them only through a chain of 2–4 dams**, which a pairwise check cannot see |
| …by strength of evidence (tier of the chain) | **A: 104** in 23 states (both checks ran and passed on every hop, every dam drainage-matched, no concrete or masonry dam below) · **B: 170** (no hop rests on volume alone) · **C: 305** (a hop rests on the volume check alone, which ignores spillway outflow, or a dam below is concrete or masonry, where overtopping need not mean failure) |
| Buildings beside the river (300 m, 10 km) below the dams those chains reach | 198,608, counting each of the 433 reached dams once (49,270 below the 97 dams that tier-A chains reach); 66 of the reached dams have 1,000+ buildings below them |

Results by state: [`eval/results/national_summary.json`](eval/results/national_summary.json). Every flagged dam with its chain: [`eval/results/national_consistency.csv`](eval/results/national_consistency.csv).

Examples (from the store; open the app or ask the MCP tools):
- **Cedar Lake Dam (CT00295)**, rated *Significant*, sits 7.3 km of river above **Scoville Reservoir Dam (CT00294)**, rated *High*, in New Haven County, Connecticut (tier A). It holds about 1,200 acre-feet at normal pool; its estimated breach peak (Froehlich 1995) of about 309 m³/s arrives at about 253 m³/s, against a recorded spillway capacity of about 126 m³/s below. 2,854 buildings sit within 300 m of the 10 km of river below Scoville.
- **Alverno Dam (MI00521)**, rated *Low*, sits 12.6 km above **Cheboygan Dam (MI00520)**, rated *High* (tier B). Its estimated breach peak (Froehlich 1995) arrives at about 750 m³/s, against a recorded spillway capacity of about 216 m³/s. Both are FERC-regulated hydro projects, so FERC's EAP process already covers them. The inventory-wide view adds state-regulated chains like **Twelve Mile Creek, SC**. A 2000 state study predicted that Barr Lake failing would likely take down Gibson's Pond and Lexington Old Mill Pond, and all three failed in October 2015 ([HDR for SC DHEC, 2016](https://des.sc.gov/sites/des/files/docs/HomeAndEnvironment/Docs/DamUpdates/Twelve%20Mile%20Creek%20Site%20Visits%20Report%2020160401.pdf)). Domino's graph links Barr Lake → Gibson's Pond → Lexington Old Mill Pond, and its sunny-day screen also reaches a fourth dam, Wilbur and Marge Corley Dam (rated Low), 10.2 km further down, which did not fail in that rain flood.

## Does the graph help an AI agent? (pre-registered tests)

Same model (Claude Opus 5.5), same 20 questions, same budget. Agent A had only Domino's MCP tools over the Relate store; agent B had the raw public inputs (the NID snapshot, NHDPlus files for South Carolina and Michigan) and Python. Questions, scoring, hypotheses and a hash of the sealed answer key were committed before any run ([`eval/agent_benchmark/`](eval/agent_benchmark/)).

| | A: Domino MCP | B: raw files + Python |
|---|---|---|
| 5 questions on documented cascades (external truth) | 100 in all 4 runs | 100 in all 4 runs |
| Questions on which 4 independent runs agree | **20 / 20** | **17 / 20** |
| Agent tool calls per run | 6-12 | 14-27 |

- A's runs agreed on every answer; B's basin-wide answers moved between runs (one upstream count came back 194, 261, 189, 195), because each run invented its own snapping rules.
- **The benchmark found a real bug, now fixed.** Two of A's runs flagged that the graph's answers to two questions looked like placement errors: dams the NID lists on a *tributary* ("Tr-Saluda River") had been snapped onto the main river itself. 5,993 dams had this pattern. `domino/snap.py` now keeps tributary dams off the river they name (spelling-tolerant, unit-tested), and every number in this README is from the rebuilt store (before: 74,285 links, 608 flags). The original answer key is kept as it was.

The graph makes agents give the same, checkable answer every time, from a graph anyone can query and correct.

## Relate in detail: MCP, browser, CLI

**Agent tools (MCP).** `.mcp.json` registers two servers (other clients: see *Who must be warned?*):
- `domino` is `relate serve --read-only --mcp stdio`. It offers `read_cypher` and `get_schema` on the national store.
- `domino-tools` is `scripts/domino_mcp.py`. Its fixed, read-only tools run the exact queries in `queries/tools/`:
  - `find_dam`
  - `what_if`: which dams could follow this one, with the buildings below each
  - `worst_chains`: a state's under-rated dams, most buildings first
  - `blind_spot`: a state's dams with no EAP on file whose chain reaches a High-hazard dam
  - `red_list`: the national red list, no EAP on file, rated Poor or Unsatisfactory, chain reaches a High-hazard dam
  - `explain_dam`: every NID field and screen number behind a flag, plus build provenance
  - `state_overview`
  - `read_cypher`

  Each answer returns the Cypher it ran, its parameters and the rules, so an agent cannot quietly drop the 150 km cap or the placement rule.

[`examples/agent_session.md`](examples/agent_session.md) shows a Claude agent answering four dam-safety questions against the national store with only the `domino-tools` MCP server; every call and its full result is in [`examples/agent_transcript.jsonl`](examples/agent_transcript.jsonl). It recovered the 2015 Twelve Mile Creek cascade from `what_if` and flagged its own evidence as weak (tier C, volume-only). Bring your own LLM key; none is in this repo.

**Browser (WASM).** `app/` opens on the 192-dam blind spot (with a "Show the red list" button for the 27), then the national list of 579 flags (precomputed on the store by `queries/consistency.cypher`, sorted by evidence tier) in under a second, then loads Relate-WASM in the background and adds 3D terrain, columns and the NHDPlus rivers. A four-card introduction covers the documented Twelve Mile Creek 2015 cascade and ends on the blind spot. The Agent tab runs the warning agent and its Checker. Pick a state and the page loads its dams and links (plus the out-of-state dams its chains reach) into Relate-WASM, draws the state's Census outline, and runs the same audit Cypher live, showing the query and its time in milliseconds. Click any dam for a "what if it failed?" card, which runs the `what_if` Cypher live. The Cypher console is read-only and comes with example queries.

**CLI check.** `bash scripts/smoke.sh` takes 1–2 minutes and asserts every headline number: graph size, 69,249 links, 16,840 rating gaps, all 59,897 re-walked links consistent, the Tittabawassee and Twelve Mile Creek chains, the 579 audit result (104 tier A), the 192-dam blind spot and the 27-dam red list. It exits non-zero on any mismatch, and CI runs it on every push. `node tests/app/parity.mjs` loads all 48 state files into Relate-WASM and checks that the browser audit gives the same 579.

## How it works

1. **River network:** NHDPlus V2.1 for all 21 lower-48 regions (EPA public bucket, about 3 GB). That is 2.69 million flowlines with drainage area and mean-annual flow and velocity. The regions are joined into one network through NHDPlus hydrosequence numbers (Ohio → Mississippi and so on).
2. **Dams:** NID snapshot (USACE, CC0) with these rules:
   - one node per NID ID (associated dikes and spillways folded in);
   - height filled per row (hydraulic, then NID, then dam height);
   - placeholder storages set missing.
3. **Placement with a drainage check:** each dam goes on the flowline within 1.5 km whose drainage best matches the NID drainage area, not simply the nearest line. Nationally:
   - 32,468 dams are drainage-matched;
   - 33,577 are nearest-only, because NID has no drainage area for them;
   - 22,429 are mismatched and flagged.

   Each link carries a placement confidence. Ties at one point are never ranked.
4. **Links:** walk downstream to the next dam (≤ 150 km). Dams on one reach are ordered by position along it.
5. **Sunny-day screen (FEMA P-333 normal-pool case):**
   - **Volume:** release at normal pool, with natural lakes capped at surface area × height, compared against the flood room below (max − normal). Rooms under 0.5 ft of depth, including max = normal, are treated as missing, not zero.
   - **Breach peak:** where the upstream dam is an embankment and the dam below has a spillway capacity on record, Froehlich (1995), reduced with distance, compared against that spillway.
   - Monte Carlo with per-link seeds.
6. **Exposure proxy:** for each of 78,089 linked dams, take the 10 km of river below it, buffered 300 m on each side, and count the Overture Maps building footprints inside (release 2026-11-18.0). Only the bounding-box columns are read, from the 6,692 Parquet row groups that touch a corridor, straight from Overture's public S3 bucket. That scans 130.6 million buildings in about 13 minutes.
7. **Relate store**, the transitive audit and the checks in Cypher, and exports for the browser and MCP.

## Run it

```bash
# relate CLI v1.5.0 (release binary; CI checks its sha256):
#   curl -sSfL -o relate https://github.com/relatedb/relate/releases/download/v1.5.0/relate-linux-amd64 && chmod +x relate
bash scripts/smoke.sh                                   # needs only the relate CLI
node tests/app/parity.mjs                               # browser audit == store audit (579 and 192)
python3 -m http.server 8765 -d app & python3 tests/app/mock_llm.py & node tests/app/agent_e2e.js   # agent + Checker, no real key
pip install -r requirements.txt && python -m pytest -q tests
bash pipeline/fetch_nhd_all.sh raw/nhdall               # ~3 GB, EPA public bucket
for v in 01 02 03N 03S 03W 04 05 06 07 08 09 10L 10U 11 12 13 14 15 16 17 18; do
  python pipeline/nhd_network.py raw/nhdall/x/$v/*/NHDPlus$v $v data/nhd_national; done
python pipeline/build_national.py data/nid/nid_2026-12-08.csv.gz data/nhd_national
python pipeline/exposure.py data/nhd_national           # Overture buildings, public S3, ~13 min
python pipeline/build_store.py data/nid/nid_2026-12-08.csv.gz   # writes store/domino.rl
python eval/run_eval.py data/nid/nid_2026-12-08.csv.gz && python eval/graph_lift.py data/nid/nid_2026-12-08.csv.gz
python pipeline/export_app.py && python -m http.server -d app 8000
```

Map baseline: `python eval/map_baseline.py`. 95% ranges: `python eval/intervals.py`. SQL cross-check: `python eval/sql_crosscheck.py`. ResNet comparison: see [`eval/results/RESNET.md`](eval/results/RESNET.md) (downloads the public ResNet.csv, 16 MB).

## Data: real, proxy, assumed

| Item | Status | Source |
|---|---|---|
| Dam inventory | real, snapshot 2026-12-08 (sha256 in `data/nid/` and in the `:Run` node) | USACE National Inventory of Dams, CC0 |
| River network, flow, velocity | real | NHDPlus V2.1, EPA/USGS |
| Failure records | real, each row sourced | `data/truth/SOURCES.md` |
| Flood room below a dam | proxy: max − normal storage | NID |
| Buildings below a dam | proxy: footprints within 300 m of the 10 km of river below; not an inundation map, ignores valley shape and elevation | Overture Maps 2026-11-18.0 (ODbL/CDLA per source) |
| State outlines in the app | real: Census Bureau cartographic boundaries 2017, 1:10m | us-atlas 3.0.1 TopoJSON redistribution (ISC), `pipeline/export_states.py` |
| Breach peak | model estimate: Froehlich (1995); embankments only | NID height |
| Attenuation with distance | **assumption**: exp(−k·km), k uniform 0.005–0.05 per km, not fitted | Published alternatives (Washington Ecology TN1 curves, NRCS TR-66) need inputs we don't have at this scale |
| Screening spreads | **assumption**: storage ±25%, height ±10%. `p_overwhelm` is a screening score, not a calibrated probability. | |
| Emergency Action Plan, condition, state regulation | real, as reported to NID (EAP Prepared, Condition Assessment, State Regulated Dam) | NID; a plan or inspection a state did not report is not seen |
| Outside check of the links | real, independent | ResNet (Hurst, Foster & Eckland, *Scientific Data* 2025), CC BY 4.0, not redistributed here |
| Mocked data | none | |

Known limits:
- The screen covers the sunny-day case only.
- Alaska, Hawaii and the territories are not covered (NHDPlus V2.1 lower 48 only).
- South Carolina's NID rarely has drainage area or spillway capacity, so most SC placements are nearest-line (placement 1 or 0) and most SC checks are volume-only.
- SC state IDs are matched to NID by pattern (D1717 = SCD01717; 30/31 and 18/20 matched).
- The red list only sees dams that have a condition rating in NID; many small dams are "Not Rated".
- Today's NID ratings differ from those at the time of past failures: several 2015 SC dams were re-rated High afterwards.

## AI tools used
Claude (Anthropic), via Claude Code, wrote most of the code and docs under Debi's direction. The recorded agent runs in the app were made by Claude Opus 5.5 in Claude Code calling the Domino MCP server; no paid API is called by the app or the repo. Three independent Claude reviewers (software engineer, dam-safety engineer, hackathon judge) critiqued the build. Their findings, such as a height-loader bug and flood-room artefacts, were fixed and are logged in the CHANGELOG. Every number comes from the committed code and data.

## License
Apache-2.0. Vendored: Relate-WASM (Apache-2.0), MapLibre GL JS (BSD-3-Clause), Fraunces and IBM Plex fonts (SIL OFL 1.1). Terrain: Mapzen/AWS Terrain Tiles. Map tiles © OpenStreetMap contributors. State outlines: US Census Bureau via us-atlas (ISC). Building footprints © Overture Maps Foundation and contributors.
