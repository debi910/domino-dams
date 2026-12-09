# Agent session: dam-safety questions over the Domino MCP tools

Re-recorded late on 2026-12-08 on the rebuilt national store (store/domino.rl, 91,455 NID dams per a `read_cypher` count), after the tributary-snapping fix, by a Claude agent (Claude Code subagent) whose only access was the `domino-tools` MCP server (scripts/domino_mcp.py) over stdio via scripts/mcp_call.py. Every call and its full result is in examples/agent_transcript.jsonl (18 calls, one of which failed on an argument name). The tools return the Cypher they ran, so the agent explains and the graph computes. All tools that screen chains apply the same rule, returned with every result as `rules`: every hop p_overwhelm >= 0.5, both dams placed confidently (placement >= 1), dams at least 100 m apart, total <= 150 river km; tier A = both checks on every hop + drainage-matched + no concrete/masonry dam below, B = no volume-only hop, C = the rest; buildings = Overture footprints within 300 m of the 10 km of river below a dam (a proxy, not an inundation map). The scenario recorded in the store's provenance is "sunny-day (FEMA P-333)" (code_commit b3c345c, NID snapshot nid_2026-12-08.csv.gz, NHDPlus V2.1, all 21 lower-48 VPUs).

## 1. Barr Lake Dam in Lexington County, South Carolina failed in October 2015. If it failed again on a sunny day, which dams could follow, and how does that compare with the 2015 failures on record?

**Tool calls:**
- `find_dam {"name": "Barr Lake", "state": "South Carolina"}` -> SCD01717 (full state names are used by the store)
- `what_if {"dam_id": "SCD01717"}`
- `explain_dam {"dam_id": "SCD01717"}`
- `read_cypher {"cypher": ...}` (failed: the argument is named `statement`, not `cypher`)
- `read_cypher` listing every dam downstream of SCD01717 (up to 10 hops, no screen applied) with hop p_overwhelm, placement and any `FAILED_IN` event
- `read_cypher` listing the Lexington County dams recorded as failed in "South Carolina flood, Oct 2015", with their next dam downstream
- `explain_dam` for SCD00959 (Gibson's Pond), SCD00958 (Lexington Old Mill Pond), SCD00957 (Wilbur and Marge Corley)
- `read_cypher` counting all dams recorded as failed in the Oct 2015 event

**Answer.** Barr Lake Dam (SCD01717, High hazard, condition Poor, Twelvemile Creek, 952 buildings in the proxy below it) is itself recorded as failed in "South Carolina flood, Oct 2015" (source: SC DHEC list of 36 failed dams). The sunny-day screen says three dams could follow, all down the same creek:

| Reached dam | Hazard | River km | Hops | Hop p_overwhelm | Hop checks | Buildings (10 km) | Failed Oct 2015? |
|---|---|---|---|---|---|---|---|
| Gibson's Pond Dam (SCD00959) | High | 2.068 | 1 | 0.99 | volume_only | 955 | Yes |
| Lexington Old Mill Pond Dam (SCD00958) | High | 3.862 | 2 | 0.99, 0.6875 | volume_only, volume_only | 849 | Yes |
| Wilbur and Marge Corley Dam (SCD00957) | Low | 14.061 | 3 | 0.99, 0.6875, 1.0 | volume_only x3 | 325 | No record |

Comparison with 2015: the store holds 30 dams recorded as failed in the Oct 2015 event, across 9 counties. Three are in Lexington County: Barr Lake, Gibson's Pond and Lexington Old Mill Pond, and they form one chain (Barr Lake -> Gibson's Pond 2.068 km -> Old Mill Pond 1.794 km). The first two dams the screen says could follow are exactly the two other Lexington failures. The third, Corley Dam, 10.199 km below Old Mill Pond (travel_h 8.71), has no failure on record.

Unscreened, the graph places 9 dams downstream of Barr Lake within 10 hops. Past Corley the screen stops: the Corley -> Upper Quail Hollow Dam (SCD02261, High) hop has p_overwhelm 0.9775 but placement 0, so it fails the placement rule. The remaining dams (Louise Sprott, Columbia Reservoir Dike, Carolina Eastman, Santee, Jp Gamble Pond) sit beyond placement-0 hops and/or hops with p_overwhelm 0.1, null or 0.0. None of the 6 dams below Corley has a failure on record.

**Caveats.**
- Every hop in all three chains is `volume_only`: the peak-flow check is `unknown` because `max_discharge_cfs` and `da_sqmi` are null for Barr Lake, Gibson's Pond, Old Mill Pond and Corley, and `q_arrive_cms` / `q_spill_dn_cms` are null on every link. By the rules all three chains are tier C, the weakest evidence tier.
- All four dams are placed at 1, not 2 (`snap_quality` = `nearest_only`; snap 11.3 m Barr Lake, 21.7 m Gibson's Pond, 20.2 m Old Mill Pond, 8.5 m Corley): snapped to the nearest river line, not drainage-matched. `primary_type` is null and `embankment` is `unknown` for all four.
- The volume checks rest on small NID storages: Barr Lake release_af 243 vs Gibson's Pond flood_room_af 112; Gibson's Pond release_af 128 vs Old Mill Pond flood_room_af 115; Old Mill Pond release_af 325 vs Corley flood_room_af 23. Barr Lake and Gibson's Pond show year_completed 1900 and heights of 11 ft and 6 ft.
- The 2015 failures happened in a rain flood, not a sunny-day failure, and the record does not say whether Barr Lake's failure caused the two downstream failures. The match is consistent with the screen, not a validation of it. Corley not failing in 2015 is not evidence against the screen either.
- The Upper Quail Hollow hop (to a High dam) is excluded only on placement; it is not shown to be safe.
- No rating gap for the first two (all High). Corley is rated Low, below the dams that would reach it.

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
- `worst_chains {"state": "Connecticut", "limit": 50}` (27 rows returned, so this is the full list)
- `explain_dam {"dam_id": "CT00301"}` and `explain_dam {"dam_id": "CT00040"}` (to see why two non-volume-only flags are tier C)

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

All ten tier A upstream dams are rated Significant with condition Satisfactory.

Tier B (11 dams), all `peak_only` hops:

| Dam (rating, condition) | Reaches (rating) | River km | Buildings below reached dam |
|---|---|---|---|
| Boggs Pond Dam CT01689 (Significant, Satisfactory) | West Lake Reservoir Dam CT00070 (High) | 2.948 | 3,052 |
| Bog Meadow Reservoir Dam CT00208 (Significant, Poor) | Fairview Reservoir Dam and Dikes CT00205 (High) | 0.899 | 1,271 |
| Tower Hill Lake Dam CT00429 (Low, Not Rated) | Messerschmidt Pond Dam CT00392 (High) | 3.03 | 996 |
| Dayville Dike CT00169 (Low, Satisfactory) | Five Mile CT00550 (Significant) | 8.264 | 831 |
| Lane Pond Dam CT00413 (Significant, Satisfactory) | Menunkatuck Reservoir Dam CT00408 (High) | 4.276 | 683 |
| Shaker Pond Dam CT00278 (Significant, Fair) | Freshwater Pond Dam CT00279 (High) | 8.499 | 532 |
| Crescent Lake Dam CT00277 (Significant, Satisfactory) | Freshwater Pond Dam CT00279 (High) | 9.569 | 532 |
| Corbin Wildlife Marsh Dam CT00651 (Low, Not Rated) | Crystal Pond Dam CT00468 (Significant) | 8.017 | 402 |
| Ivy Mountain Dam CT01696 (Low, Fair) | Bantam Pond Dam CT01665 (Significant) | 10.959 | 271 |
| Pine Meadows Park Pond Pond Dam CT00519 (Low, Not Rated) | Babcock Pond Dam #1 CT00348 (Significant) | 3.245 | 143 |
| Lake Nova CT00660 (Low, Not Rated) | Lake of Isles Dam CT00572 (Significant) | 0.991 | 125 |

Tier C (6 dams):

| Dam (rating, condition) | Reaches (rating) | River km | Hop checks | Buildings below reached dam |
|---|---|---|---|---|
| Saddle Pond Dam CT00052 (Significant, Satisfactory) | Mianus Filter Plant Dam CT00040 (High) | 10.919 | both | 1,754 |
| Moss Farm Aka Lake Percivel Dam CT00300 (Significant, Fair) | Broad Brook Reservoir Dam CT00301 (High) | 13.381 | peak_only | 1,434 |
| Powers Lake Dam CT00155 (Significant, Poor) | Pataguanset Lake Dam CT00159 (High) | 3.238 | volume_only | 1,292 |
| Shelton Reservoir #3 Dam CT00094 (Significant, Fair) | Shelton Reservoir #2 Dam CT00093 (High) | 1.625 | volume_only | 1,275 |
| Bear Hill Pond Dam CT00998 (Significant, Satisfactory) | Acme Pond Dam CT00172 (High) | 0.219 | volume_only | 926 |
| Paper Goods Pond Dam CT00253 (Significant, Poor) | Kensington Dam CT00250 (High) | 0.907 | volume_only | 863 |

Saddle Pond and Moss Farm are tier C because the dam below is not an embankment: Mianus Filter Plant Dam is `primary_type` Masonry and Broad Brook Reservoir Dam is Concrete (both `embankment` = no), so the overtopping logic is weaker evidence there.

**Caveats.**
- These are screens, not breach studies: p_overwhelm >= 0.5 on each hop, ordered by tier then by buildings below the reached dam (a footprint proxy within 300 m of 10 km of river, not an inundation map).
- Tier B flags rest on the peak-flow check alone; the four tier C `volume_only` flags (Powers Lake, Shelton #3, Bear Hill Pond, Paper Goods Pond) rest on storage arithmetic alone and are the weakest evidence here.
- Broad Brook Reservoir Dam's NID storage is inconsistent (max_storage_af 3,850 below normal_storage_af 3,870; flood_room_af null, note "max equals normal"), so even its peak-only flag sits on shaky inputs.
- Several tier B upstream dams are condition "Not Rated"; condition is reported, but the screen rules do not use it.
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

**Answer.** Cedar Lake Dam (CT00295, Significant, Satisfactory, Earth, 17 ft, built 1869, Mad River, New Haven County) sits 7.275 river km above Scoville Reservoir Dam (CT00294, High, Satisfactory, Earth, 32 ft, built 1917). The link has p_overwhelm 0.9925, placement 2, and both checks say `exceeds`:

- **Volume:** Cedar Lake's release_af is 1,200 (its normal storage). Scoville's flood_room_af is 500 (its max storage 1,800 minus normal storage 1,300). The release is more than twice the room Scoville has.
- **Peak flow:** the screened flood arrives at Scoville at q_arrive_cms 252.92, about 5.41 h after failure. Scoville's spillway capacity, q_spill_dn_cms 126.12 (its NID max discharge, 4,454 cfs), is about half of that.

Scoville in turn links to Lower Scoville Reservoir Dam (CT00293, High) 0.284 km below, with p_overwhelm 1.0, placement 2, both checks `exceeds` (q_arrive_cms 684.97 vs q_spill_dn_cms 71.36, travel 0.06 h). Scoville has 2,854 buildings in the 10 km proxy below it; Cedar Lake has 941. Cedar Lake has no dams upstream of it in the graph.

**Inputs used:** NID storage (Cedar Lake normal 1,200 / max 1,700 af; Scoville normal 1,300 / max 1,800 af), height (`height_source` = nid_height), max discharge (265 cfs Cedar Lake, 4,454 cfs Scoville), drainage area (0.91 sq mi Cedar Lake, 8.54 sq mi Scoville), dam type/embankment (Earth / yes for both), NHDPlus V2.1 river distance and travel time. Both dams are drainage-matched (`snap_quality` = `da_match`; snap distance 0.16 m Cedar Lake, 34.6 m Scoville).

**Caveats / what is missing.**
- No input field the tool returns is null for either dam, which is why this flag is tier A. flood_room_note is `ok` for both.
- The volume check assumes the full normal pool (1,200 af) is released and that Scoville's room is only the space between its normal and max storage. The tool result carries no breach hydrograph, breach width or timing, tailwater, gate operation, reservoir level at failure, or overtopping-resistance data.
- The arriving peak (252.92 cms) comes from a dam with a 0.91 sq mi drainage area and 265 cfs max discharge; how that breach peak was computed and attenuated over 7.275 km is not shown in the result, only its value.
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
- `read_cypher` counting, per state, distinct starting dams with a screened chain (1 to 10 hops, <= 150 km) to a higher-rated dam, how many of them have a one-hop chain, and how many have at least one chain meeting the tier A conditions

**Answer.** `state_overview` counts, per state of the upstream dam, `FLOWS_TO` links (one hop, dam to the next dam downstream): `links` is all such links, `rating_gaps` is links where the downstream dam is rated higher, and `screened_gaps` is rating gaps that also pass the screen (p_overwhelm >= 0.5, placement >= 1, >= 0.1 km apart). Multi-hop chains are not counted there, so the follow-up `read_cypher` counted distinct dams with any screened chain. Ranked by that count:

| State | Dams with any screened chain (1-10 hops) | of which with a tier-A-quality chain | Screened one-hop gaps | All rating gaps (unscreened) | Links |
|---|---|---|---|---|---|
| North Carolina | 67 | 10 | 60 | 954 | 3,491 |
| Massachusetts | 38 | 16 | 36 | 338 | 1,192 |
| New Hampshire | 38 | 5 | 33 | 203 | 641 |
| New Jersey | 37 | 4 | 31 | 179 | 698 |
| Colorado | 35 | 11 | 30 | 418 | 1,429 |
| New York | 34 | 5 | 30 | 530 | 1,461 |
| Maine | 29 | 0 | 26 | 138 | 497 |
| Connecticut | 27 | 10 | 27 | 265 | 1,117 |
| Michigan | 24 | 10 | 22 | 282 | 760 |
| Minnesota | 23 | 2 | 19 | 263 | 869 |
| South Carolina | 23 | 0 | 20 | 542 | 1,954 |
| Alabama | 17 | 0 | 15 | 779 | 1,859 |

North Carolina leads by a wide margin on raw count, but Massachusetts has the most dams with a tier-A-quality chain (16), followed by Colorado (11), then North Carolina, Connecticut and Michigan (10 each). Maine, South Carolina and Alabama have no tier-A-quality flag at all.

The per-state count of dams with a one-hop screened chain matched `screened_gaps` for every state, so each dam has at most one screened one-hop gap. `state_overview` lists 48 states; Kentucky, Nebraska and West Virginia have 0 screened gaps, and the chain count lists 45 states. The screen removes most raw rating gaps: Texas has 1,473 rating gaps but 11 screened one-hop gaps (13 dams with any chain), Kansas 1,214 but 2, Iowa 913 but 2.

**Caveats.**
- The main count mixes tiers A, B and C; most flags in most states are not tier A. The tier-A column is my `read_cypher` applying the tier A conditions from `rules` (every hop `both` checks and placement 2, no non-embankment dam below the start) to any of a dam's chains; it matches `worst_chains` for Connecticut (10) but was not cross-checked elsewhere.
- Counts are by the state of the upstream dam; a reached dam can be in another state.
- In the multi-hop count, only the start and the reached dam's ratings are compared; dams in between are not.
- The rating comparison uses `hazard_rank`; dams with no rank (for example Undetermined) are not counted as starts.
- Few screened flags is not the same as low risk: the results do not say whether Texas's or Kansas's rating gaps fail on p_overwhelm, on placement, or on missing inputs.

```cypher
MATCH (u:Dam)-[f:FLOWS_TO]->(d:Dam)
WITH u.state AS state, count(f) AS links,
     sum(CASE WHEN u.hazard_rank < d.hazard_rank THEN 1 ELSE 0 END) AS rating_gaps,
     sum(CASE WHEN u.hazard_rank < d.hazard_rank AND f.p_overwhelm >= $p AND f.placement >= 1 AND f.river_km >= 0.1 THEN 1 ELSE 0 END) AS screened_gaps
RETURN state, links, rating_gaps, screened_gaps ORDER BY screened_gaps DESC
```
(params: `p` = 0.5)

```cypher
MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(d:Dam)
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH u, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km WHERE km <= 150
WITH u.state AS state, u, min(length(p)) AS min_hops,
     collect(CASE WHEN all(r IN relationships(p) WHERE r.checks = "both" AND r.placement = 2)
                   AND none(n IN tail(nodes(p)) WHERE n.embankment = "no") THEN 1 ELSE 0 END) AS a_flags
RETURN state, count(u) AS dams_with_screened_chain, sum(CASE WHEN min_hops = 1 THEN 1 ELSE 0 END) AS with_one_hop_chain,
       sum(CASE WHEN 1 IN a_flags THEN 1 ELSE 0 END) AS with_tier_A_chain
ORDER BY dams_with_screened_chain DESC
```
(params: `p` = 0.5)
