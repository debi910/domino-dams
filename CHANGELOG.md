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
