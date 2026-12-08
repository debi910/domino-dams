# Agent session: dam-safety questions over the Domino MCP tools

Recorded on 2026-12-08 against the national store (store/domino.rl, 91,455 NID dams) by a Claude agent (Claude Code subagent) whose only access was the `domino-tools` MCP server (scripts/domino_mcp.py) over stdio via scripts/mcp_call.py. Every call and its full result is in examples/agent_transcript.jsonl. The tools return the Cypher they ran, so the agent explains and the graph computes. All tools that screen chains apply the same rule, returned with every result as `rules`: every hop p_overwhelm >= 0.5, both dams placed confidently (placement >= 1), dams at least 100 m apart, total <= 150 river km; tier A = both checks on every hop + drainage-matched + no concrete/masonry dam below, B = no volume-only hop, C = the rest; buildings = Overture footprints within 300 m of the 10 km of river below a dam (a proxy, not an inundation map). The scenario recorded in the store's provenance is "sunny-day (FEMA P-333)".

## 1. Barr Lake Dam in Lexington County, South Carolina failed in October 2015. If it failed again on a sunny day, which dams could follow, and how does that compare with the 2015 failures on record?

**Tool calls:**
- `find_dam {"name": "Barr Lake", "state": "SC"}` (0 rows: the store uses full state names)
- `find_dam {"name": "Barr"}` (showed the state format)
- `find_dam {"name": "Barr Lake", "state": "South Carolina"}` -> SCD01717
- `what_if {"dam_id": "SCD01717"}`
- `explain_dam {"dam_id": "SCD01717"}`
- `read_cypher` listing every dam downstream of SCD01717 (up to 10 hops, no screen applied) with any `FAILED_IN` event

**Answer.** Barr Lake Dam (SCD01717, High hazard, condition Poor, Twelvemile Creek) is itself recorded as failed in "South Carolina flood, Oct 2015" (source: SC DHEC list of 36 failed dams). The sunny-day screen says two dams could follow:

| Reached dam | Hazard | River km | Hops | Hop p_overwhelm | Hop checks | Buildings (10 km) |
|---|---|---|---|---|---|---|
| Gibson's Pond Dam (SCD00959) | High | 2.068 | 1 | 0.99 | volume_only | 955 |
| Lexington Old Mill Pond Dam (SCD00958) | High | 3.862 | 2 | 0.99, 0.6875 | volume_only, volume_only | 849 |

Both of these are also recorded as failed in the October 2015 flood. Of the 10 dams the graph places downstream of Barr Lake (within 10 hops, unscreened), only these two carry a 2015 failure record, and they are exactly the two the screen passes. The other eight (for example Mallard Lakes Dam 2, Upper Golden Hills Dam, Columbia Reservoir Dike) do not pass the screen and have no failure on record. Barr Lake has 952 buildings in the proxy below it.

**Caveats.**
- Both hops are `volume_only`: the peak-flow check is `unknown` because Barr Lake's `max_discharge_cfs`, `da_sqmi` and the arriving/downstream-spillway flows (`q_arrive_cms`, `q_spill_dn_cms`) are null. By the rules, volume-only hops put this chain in tier C, the weakest evidence tier.
- Barr Lake's placement is 1, not 2 (`snap_quality` = `nearest_only`, 11.3 m): snapped to the nearest river line, not drainage-matched. `primary_type` is null and `embankment` is `unknown`.
- The volume check rests on release_af 243 (normal storage) against the dam below; height is 11 ft, year_completed 1900.
- The 2015 failures happened in a rain flood, not a sunny-day failure, and the record does not say whether Barr Lake's failure caused the two downstream failures. The match is consistent with the screen, not a validation of it.
- None of these is a rating gap: all three dams are rated High.

```cypher
MATCH (s:Dam {id: $id})
OPTIONAL MATCH p = (s)-[:FLOWS_TO*1..10]->(d:Dam)
WHERE all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH s, d, p, reduce(k = 0.0, r IN relationships(p) | k + r.river_km) AS km
WHERE p IS NULL OR km <= 150
RETURN s.id AS start, s.name AS start_name, s.hazard AS start_hazard, s.buildings_10km AS start_buildings_10km,
       d.id AS reached, d.name AS reached_name, d.state AS reached_state, d.hazard AS reached_hazard,
       d.buildings_10km AS reached_buildings_10km, km AS river_km,
       CASE WHEN p IS NULL THEN 0 ELSE length(p) END AS hops,
       [r IN relationships(p) | r.p_overwhelm] AS hop_p, [r IN relationships(p) | r.checks] AS hop_checks
ORDER BY river_km
```
(params: `id` = SCD01717, `p` = 0.5)

## 2. In Connecticut, which dams are rated lower than a dam their failure could take down? Give me the strongest-evidence ones first.

**Tool calls:**
- `worst_chains {"state": "Connecticut", "limit": 10}`
- `worst_chains {"state": "Connecticut", "limit": 30}` (to get the full list and tier counts)

**Answer.** 27 Connecticut dams have a screened chain to a higher-rated dam: 10 in tier A, 11 in tier B, 6 in tier C. All 27 are one-hop chains. The ten tier A flags (both checks pass, drainage-matched, no concrete/masonry dam below), ordered by buildings below the reached dam:

| Dam (rating) | Reaches (rating) | River km | Buildings below reached dam |
|---|---|---|---|
| Cedar Lake Dam CT00295 (Significant) | Scoville Reservoir Dam CT00294 (High) | 7.275 | 2,854 |
| Maltby Lake West Dam #3 CT00113 (Significant) | Maltby No. 1 Dam CT00111 (High) | 0.377 | 1,921 |
| Maltby #2 Dam CT00112 (Significant) | Maltby No. 1 Dam CT00111 (High) | 0.465 | 1,921 |
| Towantic Pond Dam CT00326 (Significant) | Thurston Pond Dam CT00129 (High) | 5.444 | 1,389 |
| Hopeville Pond Dam CT00438 (Significant) | Ashland Pond Dam CT00437 (High) | 3.444 | 690 |
| Wood Creek Pond Dam CT00446 (Significant) | Wood Creek Flood Control Dam Site #9 CT00486 (High) | 2.793 | 523 |
| Ashford Lake Dam CT00462 (Significant) | Goss Brook Dam CT00465 (High) | 3.536 | 323 |
| Ledyard Reservoir Dam CT00233 (Significant) | Poquonnock Reservoir Dam CT00231 (High) | 6.396 | 237 |
| Riga Lake Dam CT00594 (Significant) | South Pond Dam CT00592 (High) | 1.984 | 233 |
| Stone Hill Reservoir Dam CT00436 (Significant) | Packers Pond Dam CT00578 (High) | 8.325 | 153 |

All ten upstream dams are rated Significant with condition Satisfactory. Tier B (11 dams) are all `peak_only` hops, led by Boggs Pond Dam CT01689 -> West Lake Reservoir Dam CT00070 (3,052 buildings) and Bog Meadow Reservoir Dam CT00208 -> Fairview Reservoir Dam and Dikes CT00205 (1,271); six tier B dams are rated Low (Tower Hill Lake, Dayville Dike, Corbin Wildlife Marsh, Ivy Mountain, Pine Meadows Park Pond, Lake Nova). Tier C (6 dams) includes four `volume_only` hops, one `peak_only`, and Saddle Pond Dam CT00052 -> Mianus Filter Plant Dam CT00040, which passes both checks but is tier C because a concrete/masonry dam is in the chain below.

**Caveats.**
- These are screens, not breach studies: p_overwhelm >= 0.5 on each hop, ordered by tier then by buildings below the reached dam (a footprint proxy within 300 m of 10 km of river, not an inundation map).
- Tier B and C flags rest on one check only; tier C volume-only hops are the weakest evidence.
- For each upstream dam the tool reports only its worst reached dam (highest rating, then best tier, then shortest distance).

```cypher
MATCH p = (u:Dam {state: $state})-[:FLOWS_TO*1..10]->(d:Dam)
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= 150
WITH u, d, km, length(p) AS hops, [n IN nodes(p) | n.id] AS chain,
     [r IN relationships(p) | r.checks] AS hop_checks,
     CASE WHEN any(n IN tail(nodes(p)) WHERE n.embankment = 'no') THEN 'C'
          WHEN all(r IN relationships(p) WHERE r.checks = 'both' AND r.placement = 2) THEN 'A'
          WHEN none(r IN relationships(p) WHERE r.checks = 'volume_only') THEN 'B'
          ELSE 'C' END AS tier
ORDER BY d.hazard_rank DESC, tier ASC, km ASC
WITH u, collect({to: d.id, name: d.name, hazard: d.hazard, km: km, hops: hops, chain: chain, tier: tier, checks: hop_checks, bld: d.buildings_10km})[0] AS w
RETURN u.id AS dam, u.name AS name, u.hazard AS nid_hazard, u.condition AS condition, u.buildings_10km AS buildings_below_dam,
       w.to AS reaches_dam, w.name AS reaches_name, w.hazard AS reaches_hazard, w.km AS river_km, w.hops AS hops,
       w.chain AS chain, w.tier AS tier, w.checks AS hop_checks, w.bld AS buildings_below_reached_dam
ORDER BY tier, buildings_below_reached_dam DESC
LIMIT $limit
```
(params: `state` = Connecticut, `p` = 0.5)

## 3. For the top Connecticut flag, explain why the screen says it could overwhelm the dam below. What inputs is that based on, and what is missing?

**Tool calls:**
- `explain_dam {"dam_id": "CT00295"}` (Cedar Lake Dam)
- `explain_dam {"dam_id": "CT00294"}` (Scoville Reservoir Dam)

**Answer.** Cedar Lake Dam (CT00295, Significant, Satisfactory, earth, 17 ft, built 1869, Mad River, New Haven County) sits 7.275 river km above Scoville Reservoir Dam (CT00294, High, Satisfactory, earth, 32 ft, built 1917). The link has p_overwhelm 0.9925, placement 2, and both checks say `exceeds`:

- **Volume:** Cedar Lake's release_af is 1,200 (its normal storage). Scoville's flood_room_af is 500 (its max storage 1,800 minus normal storage 1,300). The release is more than twice the room Scoville has.
- **Peak flow:** the screened flood arrives at Scoville at q_arrive_cms 252.9, about 5.41 h after failure. Scoville's spillway capacity, q_spill_dn_cms 126.1 (its NID max discharge, 4,454 cfs), is about half of that.

Scoville in turn links to Lower Scoville Reservoir Dam (CT00293, High) 0.284 km below, with p_overwhelm 1.0 and both checks `exceeds`. Scoville has 2,854 buildings in the 10 km proxy below it; Cedar Lake has 941.

**Inputs used:** NID storage (normal and max), height (`height_source` = nid_height), max discharge, drainage area (0.91 sq mi for Cedar Lake, 8.54 for Scoville), dam type/embankment, NHDPlus V2.1 river distance and travel time. Both dams are drainage-matched (`snap_quality` = `da_match`; snap distance 0.16 m for Cedar Lake, 34.6 m for Scoville).

**Caveats / what is missing.**
- No input field is null for either dam, which is why this flag is tier A. flood_room_note is `ok` for both.
- The numbers imply the full normal pool is released and that Scoville's room is only the space between normal and max storage. The tool result carries no breach hydrograph, tailwater, gate operation or overtopping-resistance data.
- Spillway capacity is the NID max discharge as reported; it has not been checked against a design study.
- Buildings are a footprint proxy, not an inundation map or population at risk.
- The store records no documented failure for either dam.

```cypher
MATCH (d:Dam {id: $id})
OPTIONAL MATCH (d)-[o:FLOWS_TO]->(dn:Dam)
OPTIONAL MATCH (up:Dam)-[i:FLOWS_TO]->(d)
OPTIONAL MATCH (d)-[f:FAILED_IN]->(e:Event)
OPTIONAL MATCH (run:Run)
RETURN d {.id, .name, .state, .county, .river, .hazard, .condition, .storage_af, .normal_storage_af, .max_storage_af,
          .height_ft, .height_source, .primary_type, .embankment, .release_af, .flood_room_af, .flood_room_note,
          .max_discharge_cfs, .da_sqmi, .snap_quality, .snap_m, .buildings_10km, .year_completed, .eap} AS dam,
       collect(DISTINCT CASE WHEN dn IS NULL THEN NULL ELSE {to: dn.id, to_name: dn.name, to_hazard: dn.hazard, river_km: o.river_km,
               travel_h: o.travel_h, p_overwhelm: o.p_overwhelm, vol_check: o.vol_check, peak_check: o.peak_check,
               q_arrive_cms: o.q_arrive_cms, q_spill_dn_cms: o.q_spill_dn_cms, placement: o.placement} END) AS downstream_links,
       collect(DISTINCT CASE WHEN up IS NULL THEN NULL ELSE {from: up.id, from_name: up.name, from_hazard: up.hazard,
               river_km: i.river_km, p_overwhelm: i.p_overwhelm} END) AS upstream_links,
       collect(DISTINCT CASE WHEN e IS NULL THEN NULL ELSE {event: e.name, source: f.source} END) AS documented_failures,
       run {.nid_snapshot, .nid_sha256, .river_network, .code_commit, .seed, .scenario} AS provenance
```
(params: `id` = CT00295)

## 4. Nationally, which states have the most dams whose screened failure chain reaches a higher-rated dam?

**Tool calls:**
- `state_overview {}`
- `read_cypher` counting, per state, distinct starting dams with a screened chain (1 to 10 hops) to a higher-rated dam

**Answer.** `state_overview` counts, per state of the upstream dam, `FLOWS_TO` links (one hop, dam to the next dam downstream): `links` is all such links, `rating_gaps` is links where the downstream dam is rated higher, and `screened_gaps` is rating gaps that also pass the screen (p_overwhelm >= 0.5, placement >= 1, >= 0.1 km apart). Multi-hop chains are not counted there, so a follow-up `read_cypher` counted distinct dams with any screened chain.

| State | Screened one-hop gaps | Dams with any screened chain (1-10 hops) | All rating gaps (unscreened) | Links |
|---|---|---|---|---|
| North Carolina | 60 | 67 | 955 | 3,490 |
| Massachusetts | 37 | 39 | 340 | 1,193 |
| Alabama | 36 | 39 | 677 | 1,915 |
| New Hampshire | 32 | 37 | 203 | 643 |
| New Jersey | 31 | 37 | 179 | 698 |
| Colorado | 30 | 35 | 419 | 1,429 |
| New York | 30 | 33 | 542 | 1,575 |
| Connecticut | 27 | 27 | 266 | 1,117 |
| Maine | 26 | 29 | 138 | 497 |
| South Carolina | 23 | 29 | 514 | 2,216 |
| Michigan | 23 | 25 | 281 | 803 |
| Minnesota | 19 | 23 | 258 | 869 |

The one-hop count in the `read_cypher` result matched `screened_gaps` for every state shown, so each dam has at most one screened one-hop gap. 48 states appear; Kentucky, Nebraska and West Virginia have 0 screened gaps. The screen removes most raw rating gaps: Texas has 1,456 rating gaps but 11 screened, Kansas 1,213 but 2.

**Caveats.**
- These counts are screened candidates of all tiers (A, B and C) mixed together; they are not tier A counts.
- Counts are by the state of the upstream dam; a reached dam can be in another state.
- In the multi-hop count, only the start and the reached dam's ratings are compared; dams in between are not.
- The rating comparison uses `hazard_rank`; dams with no rank (for example Undetermined) are not counted as starts.

```cypher
MATCH (u:Dam)-[f:FLOWS_TO]->(d:Dam)
WITH u.state AS state, count(f) AS links,
     sum(CASE WHEN u.hazard_rank < d.hazard_rank THEN 1 ELSE 0 END) AS rating_gaps,
     sum(CASE WHEN u.hazard_rank < d.hazard_rank AND f.p_overwhelm >= $p AND f.placement >= 1 AND f.river_km >= 0.1 THEN 1 ELSE 0 END) AS screened_gaps
RETURN state, links, rating_gaps, screened_gaps ORDER BY screened_gaps DESC
```
(params: `p` = 0.5)
