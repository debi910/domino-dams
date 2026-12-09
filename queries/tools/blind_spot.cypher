// Emergency-plan blind spot in one state: Low or Significant dams with no Emergency Action Plan in NID (EAP 'No' or
// 'Not Required') whose screened failure chain reaches a High-hazard dam (same chain rules as the audit). FEMA P-2181
// fact sheet 2.3: High and Significant hazard dams should have an EAP. National version: queries/blind_spot.cypher.
MATCH p = (u:Dam {state: $state})-[:FLOWS_TO*1..10]->(d:Dam {hazard: 'High'})
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank AND u.eap IN ['No', 'Not Required']
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= 150
WITH u, d, km, length(p) AS hops,
     CASE WHEN any(n IN tail(nodes(p)) WHERE n.embankment = 'no') THEN 'C'
          WHEN all(r IN relationships(p) WHERE r.checks = 'both' AND r.placement = 2) THEN 'A'
          WHEN none(r IN relationships(p) WHERE r.checks = 'volume_only') THEN 'B'
          ELSE 'C' END AS tier
ORDER BY tier ASC, km ASC
WITH u, collect({id: d.id, name: d.name, km: km, hops: hops, tier: tier, bld: d.buildings_10km, eap: d.eap})[0] AS w
RETURN u.id AS dam, u.name AS name, u.county AS county, u.hazard AS nid_hazard, u.eap AS eap,
       w.id AS reaches_high_dam, w.name AS reaches_name, w.eap AS reached_dam_eap, w.km AS river_km, w.hops AS hops,
       w.tier AS tier, w.bld AS buildings_below_reached_dam
ORDER BY tier, buildings_below_reached_dam DESC
LIMIT $limit
