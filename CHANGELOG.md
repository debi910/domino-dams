# Changelog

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
