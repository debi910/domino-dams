// Dams in $state rated below a dam their failure chain reaches (FEMA P-333 domino rule, transitive),
// ranked by buildings beside the river below the dam the chain reaches.
MATCH p = (u:Dam {state: $state})-[:FLOWS_TO*1..10]->(d:Dam)
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1)
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= 150
WITH u, d, km, length(p) AS hops, [n IN nodes(p) | n.id] AS chain
ORDER BY d.hazard_rank DESC, km ASC
WITH u, collect({to: d.id, name: d.name, hazard: d.hazard, km: km, hops: hops, chain: chain, bld: d.buildings_10km})[0] AS w
RETURN u.id AS dam, u.name AS name, u.hazard AS nid_hazard, u.condition AS condition, u.buildings_10km AS buildings_below_dam,
       w.to AS reaches_dam, w.name AS reaches_name, w.hazard AS reaches_hazard, w.km AS river_km, w.hops AS hops,
       w.chain AS chain, w.bld AS buildings_below_reached_dam
ORDER BY buildings_below_reached_dam DESC
LIMIT $limit
