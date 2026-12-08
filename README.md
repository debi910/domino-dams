# Domino: dams rated as if they stood alone

**Live demo: https://celadon-crumble-6f96f3.netlify.app/**. Relate runs in your browser as WebAssembly. No login, no API key.

On 19 May 2020, Edenville Dam on Michigan's Tittabawassee River failed, and its flood "overtopped and destroyed the downstream Sanford Dam" ([ASCE Civil Engineering, May 2022](https://asce.org/publications-and-news/civil-engineering-source/civil-engineering-magazine/article/2022/05/michigan-dam-failures-were-foreseeable-and-preventable-report-finds)). Domino's river graph puts Sanford 18.0 km below Edenville.

Dams fail in chains. FEMA's federal guidelines (FEMA P-333) say a dam whose failure would contribute to the failure of a dam below it should be rated at least as high as that dam. FERC asks hydro licensees to consider "the domino effect" case by case ([FERC Engineering Guidelines Ch. 6, July 2015, §6-3.2.2](https://damtoolbox.org/images/c/ca/CH6.pdf)).

The U.S. National Inventory of Dams (NID), however, records each dam's hazard class as its regulator set it, and nothing in the inventory says which dams sit above which. **Domino builds that missing river graph in [Relate](https://github.com/relatedb/relate)** and asks, in Cypher:
- which dams sit above a dam rated higher than themselves, directly or through a chain of lower-rated dams;
- for every High-hazard dam, how much lower-rated water sits upstream.

A flag is a reason for an engineer to look. It is not a finding that a rating is wrong.

## What it finds (NID snapshot 2026-12-08, Michigan + South Carolina)

| | Michigan | South Carolina |
|---|---|---|
| Dams | 1,019 | 2,401 |
| Dam-to-dam river links | 796 | 2,122 |
| Upstream dam rated below the next dam down | 277 | 461 |
| …and the sunny-day screen says its breach could overwhelm it (≥ 50% of draws) | 40 | 104 |
| Chains of 2–6 lower-rated dams reaching a higher-rated dam (both states) | 57 within 10 km · 95 within 25 km · 143 within 50 km | |

Example: **Alverno Dam (MI00521)**, rated *Low*, sits 12.6 km of river above **Cheboygan Dam (MI00520)**, rated *High*. Its estimated breach peak (Froehlich 1995) arrives at about 750 m³/s, against a recorded spillway capacity of about 216 m³/s. Both are FERC-regulated hydro projects, so FERC's EAP process already covers them. The value of Domino is the inventory-wide view, including state-regulated chains like **Twelve Mile Creek, SC**. There, a 2000 state study predicted that Barr Lake failing would likely take down Gibson's Pond and Lexington Old Mill Pond, and all three failed in October 2015 ([HDR for SC DHEC, 2016](https://des.sc.gov/sites/des/files/docs/HomeAndEnvironment/Docs/DamUpdates/Twelve%20Mile%20Creek%20Site%20Visits%20Report%2020160401.pdf)).

## How we know the graph is right

| Check | Result |
|---|---|
| Documented dam chains linked correctly (Tittabawassee 2020, Twelve Mile Creek 2015, Rockyford 2015) | **6 / 6**. Nearest-river snapping on the same network gets 5 / 6 and misses Smallwood → Edenville. |
| Every computed link re-walked in Cypher along the reach graph (`queries/check_links.cypher`) | **2,650 / 2,650 consistent** |
| Links derived in Cypher alone, compared with the Python pipeline (`queries/derive_links.cypher`) | **2,629 / 2,650 agree**. All 21 differences are two dams at the identical point of a reach. |
| Unit tests + CI (checksum-verified Relate CLI, smoke test of the committed store) | 12 tests, CI green |

## What did not work (reported, not hidden)

We also tried to predict which downstream dams failed alongside a failed upstream dam in real storms. The breach screen does **not** beat plain river distance:

| Event | Failed downstream vs did not fail | Breach screen (AUC) | Distance alone | Storage ratio |
|---|---|---|---|---|
| SC flood, Oct 2015 (development) | 7 vs 23 | 0.33 (v2: 0.41) | **0.71** | 0.29 |
| Hurricanes Matthew 2016 + Florence 2018 (held-out, scored once) | 3 vs 21 | 0.52 (v2: 0.60) | **0.87** | 0.38 |

These samples are tiny, and dams near each other share rainfall, so co-failure in one storm partly measures shared rain. So Domino ranks by distance and released volume, and shows breach numbers only where the inventory supports them. In South Carolina, spillway capacity is recorded for about 3% of dams. Full output: [`eval/results/summary.json`](eval/results/summary.json).

## Relate: mode, and what it does here

**Single `.rl` file**, committed: `store/domino.rl` (3,420 dams, 21,801 river reaches, 4 failure events, 1 run-provenance node). One file is the whole audit: clone it and query it with no import step.

```
(:Dam)-[:FLOWS_TO {river_km, travel_h, vol_ratio, p_overwhelm, checks, placement}]->(:Dam)
(:Dam)-[:SITS_ON {snap_m, quality, pos}]->(:Reach)-[:DOWNSTREAM]->(:Reach)
(:Dam)-[:FAILED_IN {source, rating_at_event}]->(:Event)
(:Run {nid_sha256, code_commit, seed, atten_k_per_km, scenario})
```

- **Multi-hop Cypher is the product.** The chain audit, per-dam exposure and click-to-trace are variable-length path queries with `reduce()` over river distance (`queries/`). The graph checks above walk up to 500 reaches per link.
- **Browser (WASM):** `app/` loads the dam layer into Relate-WASM and runs the same Cypher in the page. Every card shows its query, and there is a Cypher console.
- **MCP:** `relate serve --database store/domino.rl --read-only --mcp stdio` (launcher: `scripts/mcp.sh`; `.mcp.json` included). Tools: `read_cypher`, `get_schema`. [`examples/agent_session.md`](examples/agent_session.md) shows a Claude agent answering four dam-safety questions through MCP only, with every tool call in [`agent_transcript.jsonl`](examples/agent_transcript.jsonl). Bring your own LLM key; none is in this repo.
- **CLI, 7-second check:** `bash scripts/smoke.sh`.

## How it works

1. **River network:** NHDPlus V2.1 flowlines with drainage area and mean-annual flow and velocity (EPA public bucket), VPU 04 (Michigan) and 03N (South Carolina).
2. **Dams:** NID snapshot (USACE, CC0) with these rules:
   - one node per NID ID (associated dikes and spillways folded in);
   - height filled per row (hydraulic, then NID, then dam height);
   - placeholder storages set missing.
3. **Placement with a drainage check:** each dam goes on the nearby flowline whose drainage best matches the NID drainage area, not simply the nearest line. Each link carries a placement confidence. Ties at one point are never ranked.
4. **Links:** walk downstream to the next dam (≤ 150 km). Dams on one reach are ordered by position along it.
5. **Sunny-day screen (FEMA P-333 normal-pool case):**
   - **Volume:** release at normal pool, with natural lakes capped at surface area × height, compared against the flood room below (max − normal). Rooms under 0.5 ft of depth, including max = normal, are treated as missing, not zero.
   - **Breach peak:** where the upstream dam is an embankment and the dam below has a spillway capacity on record, Froehlich (1995), reduced with distance, compared against that spillway.
   - Monte Carlo with per-link seeds.
6. **Relate store**, checks in Cypher, exports for the browser and MCP.

## Run it

```bash
bash scripts/smoke.sh                                   # needs only the relate CLI
pip install -r requirements.txt && python -m pytest -q tests
bash pipeline/fetch_nhd.sh raw/nhd                      # ~260 MB, EPA public bucket
python pipeline/nhd_network.py raw/nhd/x/NHDPlusGL/NHDPlus04 04 data/nhd
python pipeline/nhd_network.py raw/nhd/x/NHDPlusSA/NHDPlus03N 03N data/nhd
python pipeline/build_all.py data/nid/nid_2026-12-08.csv.gz   # writes store/domino.rl
python eval/run_eval.py data/nid/nid_2026-12-08.csv.gz
python pipeline/export_app.py && python -m http.server -d app 8000
```

## Data: real, proxy, assumed

| Item | Status | Source |
|---|---|---|
| Dam inventory | real, snapshot 2026-12-08 (sha256 in `data/nid/` and in the `:Run` node) | USACE National Inventory of Dams, CC0 |
| River network, flow, velocity | real | NHDPlus V2.1, EPA/USGS |
| Failure records | real, each row sourced | `data/truth/SOURCES.md` |
| Flood room below a dam | proxy: max − normal storage | NID |
| Breach peak | model estimate: Froehlich (1995); embankments only | NID height |
| Attenuation with distance | **assumption**: exp(−k·km), k uniform 0.005–0.05 per km, not fitted | Published alternatives (Washington Ecology TN1 curves, NRCS TR-66) need inputs we don't have at this scale |
| Screening spreads | **assumption**: storage ±25%, height ±10%. `p_overwhelm` is a screening score, not a calibrated probability. | |
| Mocked data | none | |

Known limits:
- The screen covers the sunny-day case only.
- South Carolina's NID rarely has drainage area or spillway capacity, so most SC placements are nearest-line (placement 1 or 0) and most SC checks are volume-only.
- SC state IDs are matched to NID by pattern (D1717 = SCD01717; 30/31 and 18/20 matched).
- Today's NID ratings differ from those at the time of past failures: several 2015 SC dams were re-rated High afterwards.

## AI tools used
Claude (Anthropic), via Claude Code, wrote most of the code and docs under Debi's direction. Three independent Claude reviewers (software engineer, dam-safety engineer, hackathon judge) critiqued the build. Their findings, such as a height-loader bug and flood-room artefacts, were fixed and are logged in the CHANGELOG. Every number comes from the committed code and data.

## License
Apache-2.0. Vendored: Relate-WASM (Apache-2.0), Leaflet (BSD-2-Clause). Map tiles © OpenStreetMap contributors.
