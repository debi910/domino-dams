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
