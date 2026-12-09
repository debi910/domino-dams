// What if dam $id fails (sunny day)? Every dam the failure could reach through a chain of links that each
// pass the screen (p_overwhelm >= $p) with both dams placed confidently (placement >= 1) and at least 100 m apart (the audit's rules), up to 150 river km, with the buildings beside the river below each.
MATCH (s:Dam {id: $id})
OPTIONAL MATCH p = (s)-[:FLOWS_TO*1..10]->(d:Dam)
WHERE all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH s, d, p, reduce(k = 0.0, r IN relationships(p) | k + r.river_km) AS km
WHERE p IS NULL OR km <= 150
RETURN s.id AS start, s.name AS start_name, s.hazard AS start_hazard, s.eap AS start_eap, s.county AS start_county, s.state AS start_state,
       s.buildings_10km AS start_buildings_10km,
       d.id AS reached, d.name AS reached_name, d.state AS reached_state, d.county AS reached_county, d.hazard AS reached_hazard,
       d.eap AS reached_eap,
       d.buildings_10km AS reached_buildings_10km, km AS river_km,
       CASE WHEN p IS NULL THEN 0 ELSE length(p) END AS hops,
       [r IN relationships(p) | r.p_overwhelm] AS hop_p, [r IN relationships(p) | r.checks] AS hop_checks
ORDER BY river_km
