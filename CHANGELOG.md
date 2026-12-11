# Changelog

## 2026-12-11 (night, IST): ranges, SQL check, "records can't say", frozen lists
- eval/intervals.py: 95% ranges for ResNet agreement (Wilson), the real-failure odds ratio (Robins-Breslow-Greenland, plus a bootstrap over failed dams) and the map baseline.
- eval/sql_crosscheck.py: the audit as one DuckDB WITH RECURSIVE query; identical 579 / 192 / 27 dams and 673 pairs as the Cypher; in CI.
- queries/cant_say.cypher: 577 no-plan dams upstream of a High-hazard dam whose chain NID lacks the data to screen; listed, not flagged; in smoke.sh and the app.
- eval/frozen/: the red list, blind spot and can't-say lists frozen with a sha256, with a script to check them against any later NID release.

## 2026-12-09 (late night, IST): judge-facing README
- README now opens with a one-minute summary, a "For judges" block (one relate command that prints 579 and 192, with expected output), and "How it uses Relate" (mode, why, schema, the blind-spot Cypher inline). Checks against outside sources (ResNet, real failures) now come before the map comparison.
- scripts/crosscheck.py: re-walks every chain in plain Python from single links and gets the same 579 / 192 / 27 as the Cypher; runs in CI.

## 2026-12-10 (early, IST): red list + outside confirmation
- queries/red_list.cypher: 27 of the 192 blind-spot dams are also rated Poor or Unsatisfactory by their own inspectors (NID Condition Assessment); 11 states, 23 High-hazard dams reached, 10,600 buildings; 7 not regulated by their state. Asserted in scripts/smoke.sh; new MCP tool red_list; "Show the red list" toggle and a condition badge in the app.
- Pre-registered comparison with ResNet (Hurst, Foster & Eckland, Scientific Data 2025), an independent dam network built with different code (eval/PREREG_resnet.md before running; eval/resnet_compare.py; eval/results/RESNET.md): 91.6% of 25,989 comparable links, 87.5% of comparable blind-spot chains (119/136) and 92.6% of flag chains (387/418) agree. All three bars (85%) pass.

## 2026-12-09 (late night, IST): "who must be warned" agent in the app
- New Agent tab (app/agent.js). Three modes, none needs a paid key from us: recorded AI runs (Claude Opus 5.5 in Claude Code over the Domino MCP server; raw logs in examples/warning_runs/) whose every tool call is re-run live in Relate-WASM; Guided (fixed steps in code, no AI); and Your own key (Anthropic, OpenAI, Gemini, or any OpenAI-compatible endpoint such as Ollama), with the key kept in the browser.
- Checker: code re-runs what_if and verifies every claimed dam, hazard, plan status, km, building count, county list, the first plan in the chain, completeness, and every NID id in the text.
- MCP: new blind_spot tool; what_if now returns plan status and county (queries/tools/).
- Tests: tests/app/parity.mjs checks the app's agent Cypher equals queries/tools; tests/app/agent_e2e.js (with tests/app/mock_llm.py) runs all modes and proves the Checker catches a planted wrong number.

## 2026-12-09 (night, IST): blind-spot view in the app
- App opens on a new "No plan" view: 192 dams that could topple a High-hazard dam and have no Emergency Action Plan on file in NID, with totals, FEMA source line, tier filter and a top-case button (Brockton Reservoir Dam -> Waldo Lake Dam).
- In a state, the same blind-spot Cypher runs live in Relate-WASM; tests/app/parity.mjs now checks browser 192 == store 192 as well as 579 == 579.
- Dam card shows the plan status and a blind-spot note when it applies; intro has a fourth step on the blind spot.

## 2026-12-08 (IST)
- Repo scaffold: pipeline/, data/, store/, eval/, app/. Apache-2.0 license (same as Relate).
- `pipeline/fetch_nhd.sh` + `pipeline/nhd_network.py`: NHDPlus V2.1 river network for VPU 04 (Michigan, 107,692 flowlines) and VPU 03N (South Carolina, 136,181 flowlines) from the EPA public bucket, with EROM mean-annual flow and velocity per reach.
- Sanity check (approximate coordinates, not NID): walking downstream on the network from Secord Dam reaches Smallwood (12.7 km), Edenville (34.7 km) and Sanford (52.7 km), the 2020 Tittabawassee chain.
- `pipeline/fetch_nid.py`: dated National Inventory of Dams snapshot (to run where NID is reachable).
- `domino/` package: drainage-checked snapping (`snap.py`), dam-to-dam links along the network (`network.py`), the breach screen with Froehlich (1995) peak and Monte Carlo uncertainty (`screen.py`), Relate store writer (`store.py`), NID loader (`nid.py`).
- `eval/sc2015_series.py`: of 32 regulated dams that failed in the Oct 2015 SC flood (DHEC list), 18 sit in a series link with another failed dam (10 links within 150 km); in 4 links the upstream dam is rated below the downstream one. Co-failure is not proof of cascade.
- Relate check: Cypher walk over `DOWNSTREAM` reaches gives Barr Lake to Old Mill Pond = 4.156 km, matching the computed links (1.979 + 2.177 km).
- Ground truth in `data/truth/` from SC DHEC/DES lists (2015 flood, Hurricane Matthew 2016 held-out) and documented chains (Tittabawassee 2020, Twelve Mile Creek 2015, Rockyford 2015), every row sourced.
- Relate CLI v1.5.0 (official release binary, sha256 fc4eec69…dd1c matches the relatedb Homebrew formula): `relate serve --read-only --mcp stdio` serves the store to MCP hosts; tools exposed are `read_cypher` (param `statement`) and `get_schema`. `.mcp.json` added.
- `app/`: browser app that loads the graph into Relate-WASM (in-memory) and runs the audit in Cypher in the page: audit list, map, per-pair card showing every input (missing shows as missing), documented failures with sources, and a Cypher console. Leaflet and Relate-WASM vendored (Apache-2.0 / BSD-2). Tested headless on the SC 2015 failed-dam graph; real NID data still pending.
- `pipeline/export_app.py`: exports the Relate store to `app/data/graph.json`.

## 2026-12-08 afternoon (IST)
- NID snapshot 2026-12-08 (92,670 dams; sha256 39e62c11…1e1b) added from Debi's laptop; NID loader keeps one row per NID ID (associated dikes/spillways dropped, 82 duplicate rows in MI+SC), placeholder storages (<10 af) set missing.
- SC DHEC ids map to NID as D1717 -> SCD01717 (30/31 of 2015 failures, 18/20 of Matthew matched).
- Screen: volume check now runs without dam height (South Carolina's NID rows have height for ~4% and spillway capacity for ~3%); peak check only where height and spillway exist.
- Full build: store/domino.rl (3,420 dams, 21,792 reaches, 2,919 dam-to-dam links). App data exported.
- Eval (eval/results/summary.json): path accuracy on documented chains 6/6 (nearest-line snapping 5/6, misses Smallwood -> Edenville). Cascade discrimination on SC 2015: Domino AUC 0.31 (n = 7 vs 23), storage ratio 0.29, shorter distance 0.67: the screen does NOT discriminate there; the volume-only check saturates. Matthew 2016 held-out has 1 positive link, too few to score.
- Screen v2 pre-registered (commit before scoring): released volume attenuated with river distance. Hurricane Florence 2018 (SC DHEC, 11 breached regulated dams) added as a second held-out event.
- Eval after v2 (summary.json). SC 2015 dev: v1 0.33, v2 0.46, storage ratio 0.29, distance 0.67 (n = 7 vs 23). Held-out Matthew + Florence: v1 0.50, v2 0.60, storage ratio 0.41, distance 0.92 (n = 3 vs 21). With South Carolina's sparse inventory, river distance alone beats the physics screen; the samples are small.
- Bug fix: dams on the same reach were chained in id order; they are now ordered by position along the flowline (NHDPlus lines run downstream) and distances count only the travelled part of each reach. Undetermined hazards no longer count as rating gaps. Eval re-run after the fix (not a tuning change): SC 2015 v1 0.31, v2 0.41, distance 0.71; held-out v1 0.46, v2 0.56, distance 0.87.
- Reframe (Debi's decision): audit ranked by river distance, then released volume vs flood room below; breach physics shown only where height + spillway exist. App and README rewritten; README has the results table and the real/proxy/assumption table.
- Links carry a placement confidence (2 = both dams drainage-checked, 1 = nearest line within 150 m, 0 = weaker): 416 / 944 / 1,558 links. The app lists rating gaps the screen flags first, then by placement confidence, then by river distance, so snapping artefacts don't top the list.
- Live demo deployed on Netlify (static app/ folder): https://celadon-crumble-6f96f3.netlify.app/ — checked: 3,420 dams, 2,918 links load, 738 audit rows, map tiles load.
- Map tiles switched from CARTO (now asks for an API key off localhost) to OpenStreetMap standard tiles.

## 2026-12-08 evening (IST): fixes from independent review
- BUG: height loader took the first matching column name, so South Carolina showed height for ~4% of dams. Height is now filled row by row (hydraulic, then NID, then dam height) with `height_source`; coverage is ~100% in both states. The README's "4%" claim was wrong. Spillway capacity really is missing for ~3% of SC dams, so the spillway check still rarely runs there.
- Screen is now explicitly the FEMA P-333 sunny-day case: release = normal storage (natural lakes capped at surface area x height); flood room below = max - normal, treated as MISSING when max == normal or under 0.5 ft of depth (was treated as zero = always overwhelmed; affected Sanford and Cheboygan).
- Froehlich peak only for embankment dams upstream (`not_applicable` for gravity/concrete/arch etc.); dam type is unknown for most SC dams and then the check still runs.
- Attenuation k documented consistently as an assumption, not fitted (screen.py said "tuned"). Per-link random seeds (hash of dam ids), so results don't depend on link order.
- Links between two dams at the same point of a reach (< 10 m) get placement -1 and are never ranked.
- Removed unused `domino/build.py`.
- Re-run: SC 2015 dev v1 0.33 / v2 0.41 / distance 0.71; held-out v1 0.52 / v2 0.60 / distance 0.87. Flagged gaps: MI 40 (23 with both checks), SC 104.
- Relate does the graph checks: `queries/check_links.cypher` re-walks all 2,650 walked links along the DOWNSTREAM reach graph (2,650 consistent, ~0.2 s); `queries/derive_links.cypher` derives the links in Cypher alone and agrees with Python on 2,629 of 2,650; all 21 differences are two dams at the identical point of a reach (ties). SITS_ON now carries the dam's position along its reach.
- Screen `checks` now says which checks ran: both / peak_only / volume_only / none (peak `not_applicable` no longer counts as a check).
- App: four views. Pairs (next dam below), Chains (2-6 links of lower-rated dams reaching a higher-rated dam within N km; 143 at 50 km that the pair view can't see), Exposure (per High dam: lower-rated dams upstream within N km; 182 High dams), Cypher console. Click any dam on the map to trace its chain up and down (FLOWS_TO*1..8). Every card shows its Cypher. Queries live in `queries/`.
- `scripts/smoke.sh`: 7-second check of the committed store with the CLI and MCP. `scripts/mcp.sh` launcher, `.mcp.json` uses it.
- `examples/agent_session.md` + `agent_transcript.jsonl`: a Claude agent answering four dam-safety questions through Relate's MCP server only (10 tool calls, none errored), via `scripts/mcp_client.py`.
- Tests: 12 pytest unit tests (network walk/ordering/cap, screen determinism and missing-input handling, NID loader height fill, dedupe and flood-room artefacts). CI (GitHub Actions): checksum-verified Relate CLI, unit tests, smoke test of the committed store.
- Provenance: a `(:Run)` node in the store records NID snapshot + sha256, river network, code commit, seed, attenuation range, draws, link cap and scenario.
- README rewritten after review: removed the wrong '4% heights' claim and the 'NID rates each dam on its own' overclaim; 18 km labelled as Domino's own figure; graph checks, chain/exposure counts, MCP agent session; physics AUCs moved to a 'What did not work' section.

## 2026-12-08 night (IST): national graph, measured graph lift, exposure, agent tools
- Compared against recent Neo4j hackathon winners (Aura Agent, Hack the Video Agent Context Graph, HackwithBay 3.0) and the Gemini API competition: winners proved the graph changes the answer, worked at real scale, tied results to people, and gave agents fixed graph tools with provenance.
- `eval/graph_lift.py` (design fixed before the first run): at equal straight-line distance, dams downstream on the river graph of a failed dam also failed far more often (SC 2015/2016/2018: 10/37 vs 264/4,577; Mantel-Haenszel OR 3.8, permutation p = 0.003; upstream OR 2.6, p = 0.02). It does not beat a map at ranking co-failures overall (reported).
- National build: NHDPlus V2.1 for all 21 lower-48 regions (2.69 million flowlines; regions joined by hydrosequence), every NID dam snapped (91,456), 74,285 dam links (3,675 cross a state line), all screened. `domino/network.py` walk rewritten with dict lookups (same results, tests unchanged).
- `pipeline/exposure.py`: Overture Maps buildings (release 2026-11-18.0) within 300 m of the 10 km of river below each of 78,089 linked dams; 130.6 million buildings scanned from public S3 by reading only bbox columns of 6,692 row groups.
- National Relate store (65 MB after `relate clone` compaction): 91,456 dams, 564,458 reaches. `check_links.cypher`: 64,241 / 64,241 links consistent. `derive_links.cypher` now runs per state with the 150 km cap (Michigan 749 / 762).
- `queries/consistency.cypher`: FEMA P-333 domino rule applied transitively: 622 dams in 45 states rated below a dam their failure chain reaches; 62 only through chains of 2-4 dams.
- `scripts/domino_mcp.py` + `queries/tools/`: fixed read-only MCP tools (find_dam, what_if, worst_chains, explain_dam, state_overview, read_cypher), each returning its Cypher, parameters and rules. Registered in `.mcp.json` as `domino-tools`.
- App: national overview of the 622 flagged dams; per-state graphs (48 files) loaded into Relate-WASM on demand, including out-of-state dams that chains reach; "what if it failed?" card on any dam with buildings below each dam in the chain.
- Tests: 16 (MCP tool rules, cross-region join).

## 2026-12-08 late night (IST): app redesign
- New app UI (Debi's request: professional, animated, not generic): MapLibre GL 3D terrain (Mapzen/AWS terrarium tiles) with hillshade, NHDPlus river backbone (stream order >= 7) drawn from our own data, OSM streets only as a faint grey layer when zoomed in.
- Every screened or rating-gap link carries its real river course (`pipeline/export_geo.py`, 40,841 links, polyline-encoded, 18 MB); the selected chain glows with water animated flowing downstream.
- Flagged dams rise as 3D columns nationally (height = buildings below the dam the chain reaches) and stand as small domino tiles up close.
- Guided first visit in three steps (skippable, replayable with "?"); calm layout of one list and one detail drawer; the what-if drawer shows the chain as falling dominoes, with details behind disclosures.
- Motion follows Emil Kowalski's design-engineering rules (custom ease-out curves, under 300 ms for UI, scale 0.97 on press, staggered list entry, drawer easing) and Rauno Freiberg's interface guidelines (tabular numbers, focus rings, keyboard list navigation, hover only on hover devices); `prefers-reduced-motion` turns animation off.
- Fonts (Fraunces, IBM Plex Sans/Mono) and MapLibre are vendored; no CDN.

## 2026-12-08 late night (IST): fast, light app
- First paint now needs only `national.json` (185 KB) and MapLibre. Relate-WASM (7 MB) loads in the background and a status pill says when it is ready. Before, the page waited for WASM, a 1.5 MB national dam file, a 1.2 MB river file and 3D terrain tiles.
- Headless Chromium on localhost: list visible in 0.3-0.5 s, Relate ready in 0.5-0.7 s; Texas (largest state) built into Relate and audited in about 3 s.
- Per-state files slimmed (`export_app.py`: only the fields the app uses, rounded floats, nulls dropped): Texas 3.8 MB raw / 508 KB gzipped. River courses for a state load after its list, never blocking it.
- Light paper theme; flat map (no terrain, hillshade, 3D columns or flow animation); flagged dams are circles sized by buildings below. The intro is three static cards with no camera flights. The list shows 150 rows at a time.
- Every live result shows where it ran and how long it took: the national list says "from the national store" (precomputed by `queries/consistency.cypher` at build time), state lists, the what-if card and the console say "live Cypher in your browser" with milliseconds.
- `?state=<slug>&dam=<NID id>` opens a dam directly (for the video).
- Depth and motion are back, added after the first view (about 1 s): light hillshaded 3D terrain, flagged dams rising as columns, big rivers fading in, the camera tilting, water flowing down the selected chain, the dominoes tipping in the card and the intro, and staggered list entry. Phones, reduced-motion and `?lite` skip the terrain. The list never waits for any of it.
- Cypher tab: five one-click example queries, and every result says it was computed just now by Relate WASM over the chosen state, with row count and milliseconds. No artificial delay: results are fast because the state graph is in memory.
- Choosing a state draws its outline (Census 2017 cartographic boundaries via us-atlas, `pipeline/export_states.py`), dims the rest of the country, fades neighbouring states' dams, and fits the map to the outline. National 3D columns give way to circles inside the state. All state borders show faintly at national zoom.
- Animated logo: the three tiles topple in turn and stand back up every 7 s (faster on hover; off with reduced motion). Legend moved to the top right so the free-hosting badge at the bottom right cannot cover it.

## 2026-12-08 evening (IST): fixes from the second independent review
- Browser/store parity: the export rounded `p_overwhelm` to 2 decimals, which pushed one Wyoming link (0.4975) over the 0.5 screen, so the 48 state views summed to 623 against the store's 622. Rule inputs now stay exact; `tests/app/parity.mjs` runs the page's audit in Relate-WASM over every state file and must give 622 (in CI).
- Buildings: the README total counted a reached dam once per flagged dam (261,569). Counted once per reached dam it is 202,618 across 455 dams. The what-if card no longer adds overlapping 10 km corridors.
- `what_if` (MCP tool and the app card) now applies the audit's placement rule (`placement >= 1`). Barr Lake's chain is now exactly the documented 2015 cascade: Gibson's Pond, then Lexington Old Mill Pond.
- `scripts/smoke.sh` asserts every headline number and exits non-zero on a mismatch (it only printed them before).
- App: the state audit runs once and search filters the cached rows (typing in Texas froze for 3–4 s); the Cypher console is read-only and shows results as a table.
- Dam count stated consistently: 91,455 with an NID id (the store also keeps one id-less record). Stale ordering docstring in `domino/network.py` fixed; README gives the relate CLI install line.

## 2026-12-08 night (IST): evidence tiers, cascade-first screen, re-recorded agent
- Audit rule tightened: dams under 100 m of river apart are treated as dikes or saddle dams of one impoundment. 608 flags (was 622), 61 through multi-dam chains.
- Evidence tiers in `queries/consistency.cypher`, `worst_chains` and the app: A = both checks ran and passed on every hop, every dam drainage-matched, no concrete or masonry dam below (103 in 23 states); B = no hop rests on the volume check alone (180); C = a volume-only hop or a concrete/masonry dam below (325). Lists sort by tier, then buildings below the reached dam.
- README: claims softened where the screen has no demonstrated skill; tier counts; building total 199,823 over 442 reached dams counted once; "How we check the graph" says what the link re-walk does and does not prove; the v2 volume attenuation is labelled as having no physical basis. New example: Cedar Lake Dam → Scoville Reservoir Dam (CT, tier A).
- App first screen: a "Start here" card for the 2015 Twelve Mile Creek cascade; the intro ends on it. Tier filter chips; state lists show the audit Cypher they just ran with its time; console results as a table, read-only, with "This state's audit" as an example.
- `examples/agent_session.md` re-recorded on the national store by a Claude agent limited to the `domino-tools` MCP server (`scripts/mcp_call.py`, every call in `examples/agent_transcript.jsonl`).

## 2026-12-08 (night IST) - demo video
- 1:52 demo video: 3D Twelve Mile Creek cascade, 3D national graph (91,455 dams, 74,285 links, 608 flags), real app recording (cascade + Cypher console), recorded MCP agent answer, what did not work, end card. Natural voice from Kokoro (am_michael) run locally. Sources in `video/`; captions `video/domino-demo.en.srt`.

## 2026-12-08 (late night IST) - agent benchmark, tributary snapping fix, rebuild
- Agent benchmark (eval/agent_benchmark/, pre-registered): Domino MCP agent 100 vs raw-files agent 88.3 (pre-set 30-point gap not met); 4 runs each: Domino agents agree on 20/20 answers, raw-file agents on 17/20 (pre-set 20-point gap not met, 15).
- Bug found by the benchmark agents: 5,993 dams the NID lists on a tributary ("Tr-X") were snapped onto river X itself. `domino/snap.py` now excludes flowlines named X for such dams (spelling-tolerant; tests/test_snap_tributary.py); 6,442 dams re-placed, 1,135 left unplaced.
- Rebuilt national graph, exposure, store, app data, evaluation: 69,249 links (was 74,285), 16,840 rating gaps (16,371), 579 flags (608; 57 multi-hop, was 61), tiers A 104 / B 170 / C 305 (103 / 180 / 325), buildings 198,608 over 433 reached dams. Graph-lift OR 3.6, p = 0.006 (3.8, 0.003). Held-out storms re-scored: breach 0.37 vs distance 0.82 (0.52 vs 0.87). Twelve Mile Creek what-if now also reaches Wilbur and Marge Corley Dam (Low), which held in 2015.
- Late 2026-12-08: video re-rendered after the snapping fix (nation scene 69,249 links / 579 flags / tiers 104-170-305; agent scene adds Corley Dam; close scene held-out AUC 0.37 vs 0.82, marked as re-scored). App footage re-recorded on the rebuilt data. Gallery images re-rendered with the same numbers and fresh app screenshots.
- 2026-12-09 night: multi-storm replication of the graph-lift test, pre-registered (eval/PREREG_storms.md, 7f88632) before any list was read: did not pass (eval/results/STORMS.md). New finding, the emergency-plan blind spot (queries/blind_spot.cypher, asserted in smoke.sh): 192 of the 328 flagged dams whose chain reaches a High-hazard dam have no Emergency Action Plan on file in NID (113 marked Not Required), 37 states, 149 High-hazard dams reached, 60,153 buildings below them. FEMA P-2181 fact sheet 2.3: each high or significant hazard dam should have an EAP.
