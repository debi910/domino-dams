# Domino: which dams sit above a dam rated higher than themselves?

On 19 May 2020, Edenville Dam on Michigan's Tittabawassee River failed. Its flood went 18 km downstream and overtopped and destroyed Sanford Dam ([ASCE Civil Engineering, May 2022](https://asce.org/publications-and-news/civil-engineering-source/civil-engineering-magazine/article/2022/05/michigan-dam-failures-were-foreseeable-and-preventable-report-finds)). Dams fail in chains. The U.S. National Inventory of Dams (NID), however, rates each dam's hazard **on its own**. FEMA's federal guidelines (FEMA P-333) say a dam whose failure would contribute to the failure of a dam below it should be rated at least as high as that dam.

**Live demo: https://celadon-crumble-6f96f3.netlify.app/** (runs Relate as WebAssembly in your browser; no login).

**Domino** builds the river network between dams as a graph in [Relate](https://github.com/relatedb/relate). It finds which dams really sit in series, then lists every upstream dam that is rated *below* the dam it drains into, ranked by how close the two are and how much water the upstream dam would release.

## Ours vs simple methods (real data, committed results)

| Task | Domino | Simple method | Data |
|---|---|---|---|
| Link documented dam chains correctly (Tittabawassee 2020, Twelve Mile Creek 2015, Rockyford 2015) | **6 / 6** | 5 / 6 with nearest-river snapping (misses Smallwood → Edenville) | NID 2026-12-08 + NHDPlus V2.1 |
| Edenville → Sanford, 2020 (both failed) | breach overwhelms Sanford in 100% of draws | n/a | Michigan NID has height + spillway |
| Smallwood → Edenville, 2020 (Edenville failed by liquefaction, not overtopping) | 0%: Smallwood's volume fits in Edenville's flood room | n/a | same |
| Rank downstream co-failures, SC 2015 flood (dev; 7 failed vs 23 held) | breach screen AUC 0.31; v2 0.41 | **river distance 0.71**; storage ratio 0.29 | SC DHEC failed-dam list |
| Same, held-out Matthew 2016 + Florence 2018 (3 vs 21) | breach screen 0.46; v2 0.56 | **river distance 0.87**; storage ratio 0.38 | SC DES/DHEC lists |

**What this means, plainly:** the graph part works. The breach-physics screen does **not** beat plain river distance in South Carolina, where the NID records dam height for about 4% of dams and spillway capacity for about 3%. So Domino ranks rating gaps by distance and released volume, and shows a breach-peak estimate only where the inventory has the inputs (most of Michigan). The samples are small, and every number above comes with its n. Full output: [`eval/results/summary.json`](eval/results/summary.json).

## The audit (NID snapshot 2026-12-08)

| State | Dam-to-dam links | Upstream rated below downstream | …and the volume or breach check says it could overwhelm it |
|---|---|---|---|
| Michigan | 796 | 277 | 54 (31 with full breach physics) |
| South Carolina | 2,122 | 461 | 208 (volume only) |

Example: **Alverno Dam (MI00521)**, rated *Low*, sits 12.6 km above **Cheboygan Dam (MI00520)**, rated *High*. Its estimated breach peak (Froehlich 1995) arrives at about 900 m³/s against a recorded spillway capacity of about 216 m³/s. A flag is a reason for an engineer to look. It is not a finding that a rating is wrong: both dams are FERC-regulated hydro projects, and FERC's guidelines already ask that "the need to consider the domino effect should be made on a case-by-case basis" in emergency-action-plan inundation studies ([FERC Engineering Guidelines Ch. 6, July 2015, §6-3.2.2](https://damtoolbox.org/images/c/ca/CH6.pdf)). Domino's value is the inventory-wide view, including state-regulated chains like Twelve Mile Creek.

## How it works

1. **River network**: NHDPlus V2.1 flowlines with drainage area and mean-annual flow and velocity (EPA public bucket) for Michigan (VPU 04) and South Carolina (VPU 03N). `pipeline/fetch_nhd.sh`, `pipeline/nhd_network.py`.
2. **Dams**: NID snapshot (USACE, CC0), one node per NID ID (associated dikes and spillways folded in, placeholder storages under 10 acre-ft set missing). `pipeline/fetch_nid.py`, `domino/nid.py`.
3. **Snapping with a drainage check**: each dam goes on the nearby flowline whose upstream drainage best matches the NID's drainage area, not simply the nearest line. Snap quality is stored on every dam. `domino/snap.py`.
4. **Dam-to-dam links**: walk downstream up to 150 km to the next dam; dams on one reach are ordered by position along it. `domino/network.py`.
5. **Screen**: volume check (release vs flood room left below = max − normal storage) and, where height and spillway exist, a breach peak by Froehlich (1995), attenuated with distance, against the spillway below. Monte Carlo over storage, height and attenuation. Missing inputs stay missing. `domino/screen.py`.
6. **Relate store**: `store/domino.rl`. The audit, the chains and the independent distance re-check are Cypher.

## Relate mode, and why

A **single `.rl` file** (`store/domino.rl`), committed. One file is the whole audit: judges can clone and query it with no import step, and the same graph is exported to the browser.

- **CLI**: `relate --read-only -d store/domino.rl "MATCH p=(u:Dam)-[:FLOWS_TO*2..6]->(d:Dam) WHERE NOT ()-[:FLOWS_TO]->(u) RETURN [n IN nodes(p) | n.name] LIMIT 10"`
- **MCP** (for Claude, Cursor or any MCP host; `.mcp.json` included): `relate serve --database store/domino.rl --read-only --mcp stdio`. Tools: `read_cypher`, `get_schema`. Bring your own LLM key; none are in this repo.
- **Browser**: `app/` loads the graph into Relate compiled to WebAssembly and runs the same Cypher in the page.

Graph model:
```
(:Dam)-[:FLOWS_TO {river_km, travel_h, vol_ratio, p_overwhelm, checks}]->(:Dam)
(:Dam)-[:SITS_ON {snap_m, quality}]->(:Reach)-[:DOWNSTREAM]->(:Reach)
(:Dam)-[:FAILED_IN {source, rating_at_event}]->(:Event)
```
Independent check in Cypher, Barr Lake → Old Mill Pond along the reaches: `MATCH (:Dam {id:'SCD01717'})-[:SITS_ON]->(a), (:Dam {id:'SCD00958'})-[:SITS_ON]->(b) MATCH p=(a)-[:DOWNSTREAM*1..300]->(b) RETURN reduce(s=0.0, r IN nodes(p)[0..-1] | s + r.km)`.

## Run it

```bash
pip install -r requirements.txt
bash pipeline/fetch_nhd.sh raw/nhd            # ~260 MB from EPA's public bucket
python pipeline/nhd_network.py raw/nhd/x/NHDPlusGL/NHDPlus04 04 data/nhd
python pipeline/nhd_network.py raw/nhd/x/NHDPlusSA/NHDPlus03N 03N data/nhd
python pipeline/build_all.py data/nid/nid_2026-12-08.csv.gz   # writes store/domino.rl
python eval/run_eval.py data/nid/nid_2026-12-08.csv.gz        # writes eval/results/
python pipeline/export_app.py && python -m http.server -d app 8000
```
The NID snapshot is committed. To take a fresh one, run `python pipeline/fetch_nid.py` (some cloud networks block the NID site).

## Data: real vs proxy vs mocked

| Item | Status | Source |
|---|---|---|
| Dam inventory | real, snapshot 2026-12-08 (sha256 in `data/nid/`) | USACE National Inventory of Dams, CC0 |
| River network, flow, velocity | real | NHDPlus V2.1, EPA/USGS |
| Failure records | real, each row sourced | `data/truth/SOURCES.md` |
| Flood room below a dam | proxy: max − normal storage | NID |
| Breach peak | model estimate: Froehlich (1995) | needs NID height (often missing) |
| Peak attenuation with distance | **assumption**: exp(−k·km), k uniform 0.005–0.05 per km, not fitted | no citable closed-form found; see CHANGELOG |
| Mocked data | none | |

Known limits: co-failure in one storm is not proof of a cascade; SC state IDs were matched to NID by pattern (D1717 = SCD01717, 30/31 and 18/20 matched); 46 Michigan and 53 South Carolina dams found no flowline within 1.5 km; ratings in today's NID differ from those at the time of past failures (several 2015 SC dams were re-rated High afterwards).

## AI tools used
Claude (Anthropic) via Claude Code wrote most of the code and docs under Debi's direction. Every number comes from the committed code and data.

## License
Apache-2.0. Vendored: Relate-WASM (Apache-2.0), Leaflet (BSD-2-Clause).
