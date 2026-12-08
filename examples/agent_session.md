# Agent session: dam-safety questions over Relate MCP

> Recorded on 2026-12-08 against the earlier two-state store (Michigan + South Carolina), through `relate serve --mcp` only. The national store answers the same queries; numbers differ where links changed. The fixed national tools are in `scripts/domino_mcp.py`.

Recorded 2026-12-08 (UTC): a Claude agent (Claude Code subagent) answering through Relate's MCP server only; every tool call is in agent_transcript.jsonl.

The agent first called `get_schema`, then looked up Sanford Dam's id and the hazard-label-to-`hazard_rank` mapping (Low=1, Significant=2, High=3, Undetermined=null). `FLOWS_TO.placement` is a placement-quality score; a value below 1 means the dam's position on the river is weakly established, so those links are flagged below.

## 1. Which dams drain into Sanford Dam in Michigan, and how far upstream are they along the river?

**Answer.** Sanford Dam (MI00550, High hazard; the river field says "Tittawabassee River") has 39 dams upstream in the graph, between 1 and 6 hops away. The nearest is Edenville Dam (High), 18.0 km upstream and the only dam directly upstream. It is followed by Beaverton (Significant, 35.7 km), Smallwood Dam (High, 40.0 km), Heil Dam (Low, 40.8 km), and Molasses River Flooding #5 and #3 (Low, 46.3 and 47.8 km). The farthest is Valdaloch Dam (Low, 98.6 km). Upstream High-hazard dams include Edenville, Smallwood, Secord (52.3 km), Chappel (61.7 km), Lake Lancer (69.4 km), Shamrock Lake (78.6 km), Lake 13 (91.2 km) and Surrey Lake (95.7 km).

**Caveat.** 15 of the 39 paths include at least one link with placement 0, so their river position is weak. Examples are Molasses River Flooding #2, Frayer, Lake Lancer, the Springwood dams and Priddy Lake. The Edenville to Sanford link and the main-stem chain all have placement 2.

```cypher
MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(s:Dam {id: 'MI00550'})
RETURN u.id AS id, u.name AS name, u.hazard AS hazard, length(p) AS hops,
       reduce(km = 0.0, r IN relationships(p) | km + r.river_km) AS river_km,
       reduce(m = 99, r IN relationships(p) | CASE WHEN r.placement < m THEN r.placement ELSE m END) AS min_placement
ORDER BY river_km
```

## 2. In South Carolina, which High-hazard dams have the most lower-rated dams upstream within 25 km of river? Top 5.

**Answer.** The top five are:

1. James Albergotti Dam (SCD04168): 22 lower-rated (Low or Significant) dams upstream within 25 river-km
2. Jody Milhouse Dam (SCD03710): 17
3. Smoak Pond Dam (SCD02435): 16
4. Etheredge Millpond Dam (SCD04179): 16
5. Columbia Reservoir Dike (SCD00023): 15

In total, 172 SC High-hazard dams have at least one lower-rated dam upstream within 25 km. The deepest qualifying path is 9 hops, so the 10-hop limit did not cut any paths.

**Caveat.** Placement is weak (below 1) on almost all of these upstream paths. It is weak on every path for Albergotti (22/22), Milhouse (17/17), Smoak Pond (16/16) and Columbia Reservoir Dike (15/15), and on 13 of 16 for Etheredge Millpond. These counts depend on uncertain river placement. Undetermined-hazard dams have no rank and are not counted.

```cypher
MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(h:Dam)
WHERE h.state = 'South Carolina' AND h.hazard = 'High'
  AND u.hazard_rank < h.hazard_rank
  AND reduce(km = 0.0, r IN relationships(p) | km + r.river_km) <= 25
WITH h, u, min(reduce(m = 99, r IN relationships(p) | CASE WHEN r.placement < m THEN r.placement ELSE m END)) AS minpl
WITH h, count(u) AS n_lower, sum(CASE WHEN minpl < 1 THEN 1 ELSE 0 END) AS n_weak_placement
RETURN h.id AS id, h.name AS name, n_lower, n_weak_placement
ORDER BY n_lower DESC, id LIMIT 5
```

## 3. Show me every chain where a Low-hazard dam reaches a High-hazard dam through only lower-rated dams in Michigan, within 30 km. How many, and the 3 shortest?

**Answer.** There are 119 such chains in Michigan within 30 river-km, up to 4 hops long. Every dam between the two ends is Low or Significant. The three shortest are all single hops:

1. Menominee (Low) to Lower Menominee River Dam (High): 0.059 km
2. James Bicknell III Dam (Low) to Shamrock Lake Dam (High): 1.068 km
3. Broucek Dam (Low) to Ford Manchester Dam (High): 1.398 km

**Caveat.** 39 of the 119 chains include a link with placement below 1. Among the three shortest, the Bicknell to Shamrock Lake link has placement 0 (weak). The Menominee pair is only 59 m apart, which may mean two records for structures at the same site rather than a real cascade.

```cypher
MATCH p = (l:Dam)-[:FLOWS_TO*1..15]->(h:Dam)
WHERE l.state = 'Michigan' AND h.state = 'Michigan'
  AND l.hazard = 'Low' AND h.hazard = 'High'
  AND all(n IN nodes(p)[1..-1] WHERE n.hazard_rank < 3)
WITH p, reduce(km = 0.0, r IN relationships(p) | km + r.river_km) AS km,
     reduce(m = 99, r IN relationships(p) | CASE WHEN r.placement < m THEN r.placement ELSE m END) AS minpl
WHERE km <= 30
RETURN [n IN nodes(p) | n.name + ' (' + n.hazard + ')'] AS chain, km, minpl
ORDER BY km LIMIT 3
```

(The count came from the same query, returning `count(*)`, `sum(CASE WHEN minpl < 1 THEN 1 ELSE 0 END)` and `max(length(p))` instead.)

## 4. Which dams that failed in the October 2015 South Carolina flood had another dam that failed in the same event directly upstream?

**Answer.** In event `sc2015` (South Carolina flood, Oct 2015, 30 failed dams in the graph), 6 failed dams had a failed dam directly upstream, across 7 links:

| Failed dam | Failed dam directly upstream | River distance | `p_overwhelm` |
|---|---|---|---|
| Rocky Ford Lake Dam | North Lake Dam | 0.46 km | 0.80 |
| Lexington Old Mill Pond Dam | Gibson's Pond Dam | 1.79 km | 0.69 |
| Gibson's Pond Dam | Barr Lake Dam | 2.07 km | 0.99 |
| Pinewood Lake Dam | Sunview Lake Dam | 2.70 km | 0.98 |
| Pinewood Lake Dam | Mirror Lake Dam | 3.26 km | 0.03 |
| Duffies Pond Dam | Clarkson Pond Dam | 4.96 km | 0.0 |
| Murray Pond Dam | Wilson Millpond Dam | 5.03 km | 0.0 |

Barr Lake, Gibson's Pond and Lexington Old Mill Pond form a three-dam failure cascade.

**Caveat.** All 7 links have `checks = volume_only` and placement 1, which is not below the weak threshold but is not the top score. Three pairs have `p_overwhelm` near 0: Mirror to Pinewood, Clarkson to Duffies, and Wilson to Murray Pond. In those three, the upstream release alone probably did not cause the downstream failure; rainfall on that dam is the likelier cause.

```cypher
MATCH (u:Dam)-[:FAILED_IN]->(e:Event {id: 'sc2015'})<-[:FAILED_IN]-(d:Dam),
      (u)-[f:FLOWS_TO]->(d)
RETURN d.name AS failed_dam, d.hazard AS dn_hazard, u.name AS upstream_failed_dam, u.hazard AS up_hazard,
       f.river_km AS river_km, f.travel_h AS travel_h, f.p_overwhelm AS p_overwhelm,
       f.checks AS checks, f.placement AS placement
ORDER BY river_km
```
