# Domino: dams rated as if they stood alone

**Live demo: https://celadon-crumble-6f96f3.netlify.app/**. Relate runs in your browser as WebAssembly. No login, no API key.

On 19 May 2020, Edenville Dam on Michigan's Tittabawassee River failed, and its flood "overtopped and destroyed the downstream Sanford Dam" ([ASCE Civil Engineering, May 2022](https://asce.org/publications-and-news/civil-engineering-source/civil-engineering-magazine/article/2022/05/michigan-dam-failures-were-foreseeable-and-preventable-report-finds)). Domino's river graph puts Sanford 18.0 km below Edenville.

Dams fail in chains. FEMA's federal guidelines (FEMA P-333) say a dam whose failure would contribute to the failure of a dam below it should be rated at least as high as that dam. FERC asks hydro licensees to consider "the domino effect" case by case ([FERC Engineering Guidelines Ch. 6, July 2015, §6-3.2.2](https://damtoolbox.org/images/c/ca/CH6.pdf)).

The U.S. National Inventory of Dams (NID), however, records each dam's hazard class as its regulator set it, and nothing in the inventory says which dams sit above which. **Domino builds that missing river graph for the whole lower 48 in [Relate](https://github.com/relatedb/relate)**: every NID dam placed on the national NHDPlus river network, every dam linked to the next dam downstream, and the buildings beside the river below each one. Then it asks, in Cypher, **which dams are rated below a dam that their failure could take down, directly or through a chain of dams.**

A flag is a reason for an engineer to look. It is not a finding that a rating is wrong.

## What it finds (NID snapshot 2026-12-08, lower 48)

| | |
|---|---|
| NID dams placed on the river network | **91,455** with an NID id, plus one id-less record kept in the store (272 outside the lower 48 and 160 without coordinates left out; 2,980 had no river line within 1.5 km) |
| NHDPlus V2.1 river reaches in the graph (all 21 regions, joined across regions) | **564,458** on dam paths, out of 2.69 million |
| Dam-to-dam river links (next dam downstream, ≤ 150 km) | **74,285**, of which 3,675 cross a state line |
| Links where the upstream dam is rated below the next dam down | 16,371 |
| …and the sunny-day screen says its breach could overwhelm that dam (≥ 50% of draws) | 1,989 |
| **Dams rated below a dam their failure chain reaches** (every hop screened, both dams placed confidently, ≤ 150 km; `queries/consistency.cypher`) | **622**, in 45 states; **62 of them only through a chain of 2–4 dams**, which a pairwise check cannot see |
| Buildings beside the river (300 m, 10 km) below the dams those chains reach | 202,618, counting each of the 455 reached dams once; 67 of those dams have 1,000+ buildings below them |

Results by state: [`eval/results/national_summary.json`](eval/results/national_summary.json). Every flagged dam with its chain: [`eval/results/national_consistency.csv`](eval/results/national_consistency.csv).

Examples (from the store; open the app or ask the MCP tools):
- **Wedge Pond Dam (MA01125)**, rated *Low*, sits 0.9 km of river above **Mill Pond Falls Dam (MA03560)**, rated *High*, in Winchester, Massachusetts. 3,679 buildings sit within 300 m of the 10 km of river below Mill Pond Falls.
- **Alverno Dam (MI00521)**, rated *Low*, sits 12.6 km above **Cheboygan Dam (MI00520)**, rated *High*. Its estimated breach peak (Froehlich 1995) arrives at about 750 m³/s, against a recorded spillway capacity of about 216 m³/s. Both are FERC-regulated hydro projects, so FERC's EAP process already covers them. The inventory-wide view adds state-regulated chains like **Twelve Mile Creek, SC**. A 2000 state study predicted that Barr Lake failing would likely take down Gibson's Pond and Lexington Old Mill Pond, and all three failed in October 2015 ([HDR for SC DHEC, 2016](https://des.sc.gov/sites/des/files/docs/HomeAndEnvironment/Docs/DamUpdates/Twelve%20Mile%20Creek%20Site%20Visits%20Report%2020160401.pdf)).

## Does the river graph matter? (pre-registered test)

Dams near each other share rainfall, so a map alone predicts some co-failure. The question is whether being **on the same river** adds anything beyond being **close on a map**.

[`eval/graph_lift.py`](eval/graph_lift.py) tests this; its design was fixed in the docstring before the first run. It takes every dam that failed in the SC Oct 2015 flood, Hurricane Matthew 2016 or Hurricane Florence 2018. For each, it looks at every other SC dam within 25 km in a straight line and asks whether that dam also failed.

| Relationship to the failed dam (straight-line distance held equal) | Pairs | Also failed | Mantel-Haenszel odds ratio vs not connected | Permutation p |
|---|---|---|---|---|
| **Downstream on the river graph** | 37 | 10 (27%) | **3.8** | **0.003** |
| Upstream on the river graph | 44 | 10 (23%) | 2.6 | 0.02 |
| Not connected | 4,577 | 264 (5.8%) | 1 | |

The result holds at 10 km (OR 4.6, p = 0.0015) and at 50 km (OR 3.0, p = 0.0095).

Honest limits:
- There are only 10 co-failed connected pairs.
- A logistic model with the graph features does not raise AUC over straight-line distance across *all* pairs, because connected pairs are only 2% of them.
- In an after-the-fact check, the 37 nearest straight-line pairs contain 12 co-failures, against 10 for the graph's 37.

So the graph does not predict co-failure better than a map. What it does show is that river connectivity carries real signal at equal distance. It is also the only way to answer the rating question at all, because a map cannot say which dam is *below* which.

Full output: [`eval/results/graph_lift.json`](eval/results/graph_lift.json).

## How we know the graph is right

| Check | Result |
|---|---|
| Documented dam chains linked correctly (Tittabawassee 2020, Twelve Mile Creek 2015, Rockyford 2015) | **6 / 6**. Nearest-river snapping on the same network gets 5 / 6 and misses Smallwood → Edenville. |
| Every national river-walk link re-walked in Cypher along the reach graph (`queries/check_links.cypher`, shortestPath over up to 500 `DOWNSTREAM` hops) | **64,241 / 64,241 consistent** |
| Links derived in Cypher alone vs the Python pipeline, Michigan (`queries/derive_links.cypher`) | **749 / 762 agree**. The other 13 sit at the 150 km cap (Cypher counts whole reaches) or are two dams at the same point of a reach. |
| Unit tests + CI (checksum-verified Relate CLI, smoke test of the committed store) | CI green |

## What did not work (reported, not hidden)

The numbers in this section come from the South Carolina events.

We also tried to predict which downstream dams failed alongside a failed upstream dam in real storms. The breach screen does **not** beat plain river distance:

| Event | Failed downstream vs did not fail | Breach screen (AUC) | Distance alone | Storage ratio |
|---|---|---|---|---|
| SC flood, Oct 2015 (development) | 7 vs 23 | 0.33 (v2: 0.41) | **0.71** | 0.29 |
| Hurricanes Matthew 2016 + Florence 2018 (held-out, scored once) | 3 vs 21 | 0.52 (v2: 0.60) | **0.87** | 0.38 |

These samples are tiny, and dams near each other share rainfall, so co-failure in one storm partly measures shared rain. So Domino ranks by distance and released volume, and shows breach numbers only where the inventory supports them. In South Carolina, spillway capacity is recorded for about 3% of dams. Full output: [`eval/results/summary.json`](eval/results/summary.json).

## Relate: mode, and what it does here

**Single `.rl` file**, committed: `store/domino.rl`. It is 65 MB and holds 91,456 dam nodes (91,455 with an NID id), 564,458 river reaches, 74,285 dam links, 4 failure events and 1 run-provenance node. One file is the whole national audit: clone it and query it, with no import step. The bundle is written with batched `UNWIND` and compacted with `relate clone` (190 MB → 65 MB).

```
(:Dam {hazard, release_af, height_ft, buildings_10km, ...})-[:FLOWS_TO {river_km, travel_h, p_overwhelm, checks, placement}]->(:Dam)
(:Dam)-[:SITS_ON {snap_m, quality, pos}]->(:Reach {comid, km, da_sqkm, q_ma_cfs})-[:DOWNSTREAM]->(:Reach)
(:Dam)-[:FAILED_IN {source, rating_at_event}]->(:Event)
(:Run {nid_sha256, code_commit, seed, atten_k_per_km, scenario})
```

**The audit is a Cypher query.** The FEMA P-333 rule, applied transitively, is a variable-length `FLOWS_TO*1..10` match. It uses `all()` over every hop's screen result and `reduce()` over river distance (`queries/consistency.cypher`, about 30 s on the national store). The graph checks walk up to 500 `DOWNSTREAM` reaches per link.

**Agent tools (MCP).** `.mcp.json` registers two servers:
- `domino` is `relate serve --read-only --mcp stdio`. It offers `read_cypher` and `get_schema` on the national store.
- `domino-tools` is `scripts/domino_mcp.py`. Its fixed, read-only tools run the exact queries in `queries/tools/`:
  - `find_dam`
  - `what_if`: which dams could follow this one, with the buildings below each
  - `worst_chains`: a state's under-rated dams, most buildings first
  - `explain_dam`: every NID field and screen number behind a flag, plus build provenance
  - `state_overview`
  - `read_cypher`

  Each answer returns the Cypher it ran, its parameters and the rules, so an agent cannot quietly drop the 150 km cap or the placement rule.

[`examples/agent_session.md`](examples/agent_session.md) shows a Claude agent answering dam-safety questions through MCP only. Bring your own LLM key; none is in this repo.

**Browser (WASM).** `app/` opens with a three-step guided introduction (every dam rated alone → the Twelve Mile Creek 2015 cascade on its real river course → the 622 national flags as 3D columns), on a MapLibre 3D terrain map with the NHDPlus river network drawn from our own data. It then shows the national list of 622 flagged dams, read from the store. When you pick a state, the page loads that state's dams and links into Relate-WASM. That includes the out-of-state dams its chains reach. The page then runs the same Cypher as the MCP tools. Click any dam for a "what if it failed?" card. Every card shows its query.

**CLI check.** `bash scripts/smoke.sh` takes 1–2 minutes and asserts every headline number: graph size, 74,285 links, 16,371 rating gaps, all 64,241 re-walked links consistent, the Tittabawassee and Twelve Mile Creek chains, and the 622 audit result. It exits non-zero on any mismatch, and CI runs it on every push. `node tests/app/parity.mjs` loads all 48 state files into Relate-WASM and checks that the browser audit gives the same 622.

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
node tests/app/parity.mjs                               # browser audit == store audit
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
| Mocked data | none | |

Known limits:
- The screen covers the sunny-day case only.
- Alaska, Hawaii and the territories are not covered (NHDPlus V2.1 lower 48 only).
- South Carolina's NID rarely has drainage area or spillway capacity, so most SC placements are nearest-line (placement 1 or 0) and most SC checks are volume-only.
- SC state IDs are matched to NID by pattern (D1717 = SCD01717; 30/31 and 18/20 matched).
- Today's NID ratings differ from those at the time of past failures: several 2015 SC dams were re-rated High afterwards.

## AI tools used
Claude (Anthropic), via Claude Code, wrote most of the code and docs under Debi's direction. Three independent Claude reviewers (software engineer, dam-safety engineer, hackathon judge) critiqued the build. Their findings, such as a height-loader bug and flood-room artefacts, were fixed and are logged in the CHANGELOG. Every number comes from the committed code and data.

## License
Apache-2.0. Vendored: Relate-WASM (Apache-2.0), MapLibre GL JS (BSD-3-Clause), Fraunces and IBM Plex fonts (SIL OFL 1.1). Terrain: Mapzen/AWS Terrain Tiles. Map tiles © OpenStreetMap contributors. State outlines: US Census Bureau via us-atlas (ISC). Building footprints © Overture Maps Foundation and contributors.
