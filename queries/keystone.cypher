// Keystone dams: whose single failure could set off the longest screened chain (same chain rules as the audit:
// every hop p_overwhelm >= $p, both dams placed confidently, >= 100 m apart, <= 150 river km in total).
// Ranked by High-hazard dams reached, then dams reached. Idea after Khakzad & Reniers (2015), graph metrics for
// domino effects (Reliability Engineering & System Safety 143:63). Buildings: each reached dam's 10 km corridor;
// corridors along one river overlap, so the max is shown, not a sum.
MATCH (s:Dam)-[f0:FLOWS_TO]->()
WHERE f0.p_overwhelm >= $p AND f0.placement >= 1 AND f0.river_km >= 0.1
MATCH p = (s)-[:FLOWS_TO*1..10]->(d:Dam)
WHERE all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH s, d, reduce(k = 0.0, r IN relationships(p) | k + r.river_km) AS km
WHERE km <= 150
WITH s, count(d) AS dams_reached, sum(CASE WHEN d.hazard = 'High' THEN 1 ELSE 0 END) AS high_reached,
     max(d.buildings_10km) AS max_buildings_below_reached, max(km) AS chain_km
WHERE high_reached >= 1
RETURN s.id AS dam, s.name AS name, s.state AS state, s.hazard AS nid_hazard, s.eap AS eap,
       dams_reached, high_reached, chain_km, max_buildings_below_reached
ORDER BY high_reached DESC, dams_reached DESC, max_buildings_below_reached DESC
LIMIT $limit
