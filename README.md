# Domino: a hazard-consistency audit for dams in series

> Work in progress for the Relate by Neo4j hackathon. Numbers below are filled in only from runs committed in this repo.

The U.S. National Inventory of Dams rates every dam's hazard **on its own**. FEMA's federal guidelines (FEMA P-333) say a dam whose failure would contribute to the failure of a dam downstream should be rated at least as high as that downstream dam. Domino builds the river network between dams as a graph in [Relate](https://github.com/relatedb/relate) and flags upstream dams whose estimated breach flood could overwhelm a higher-rated dam below, but whose own rating says otherwise.

## Status
- [x] River network (NHDPlus V2.1, Michigan + South Carolina)
- [x] Ground truth from public dam-failure records
- [ ] NID snapshot + drainage-checked snapping
- [ ] Breach screen (Froehlich peak + attenuation vs downstream spillway)
- [ ] Evaluation vs baselines
- [ ] Relate store, MCP server, web UI

## Relate mode
To be stated once the store is committed (planned: single `.rl` file, for one-file reproducibility and browser loading via WASM).

## Data: real vs proxy vs mocked
| Item | Status | Source |
|---|---|---|
| River network | real | NHDPlus V2.1 (EPA/USGS), `pipeline/fetch_nhd.sh` |
| Dam inventory | real (pending snapshot) | USACE NID, CC0 |
| Failure ground truth | real | see `data/truth/SOURCES.md` |

## AI tools used
Claude (Anthropic) via Claude Code helped write code and docs. All numbers come from the committed code and data.
