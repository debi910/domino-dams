// Red list: the most urgent slice of the emergency-plan blind spot (queries/blind_spot.cypher).
// A dam is on it when all three hold, each from the dam's own NID record or the river graph:
//   1. no emergency action plan on file (NID "EAP Prepared" = No or Not Required),
//   2. its own inspector rated it Poor or Unsatisfactory (NID "Condition Assessment"),
//   3. its failure chain reaches a High-hazard dam (same screen as queries/consistency.cypher).
// Also returns whether the state regulates the dam at all (NID "State Regulated Dam").
MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(d:Dam {hazard: 'High'})
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank AND u.eap IN ['No', 'Not Required']
  AND u.condition IN ['Poor', 'Unsatisfactory']
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= $maxKm
WITH u, d, km, length(p) AS hops, [n IN nodes(p) | n.name] AS chain
ORDER BY km ASC
WITH u, collect({to: d.id, name: d.name, km: km, hops: hops, chain: chain, bld: d.buildings_10km, eap: d.eap})[0] AS w
RETURN u.state AS state, u.id AS dam, u.name AS name, u.hazard AS nid_hazard, u.condition AS condition, u.eap AS eap,
       u.regulated_state AS state_regulated, w.to AS reaches_high_dam, w.name AS reaches_name, w.eap AS reached_dam_eap,
       w.km AS river_km, w.hops AS hops, w.chain AS chain, w.bld AS buildings_below_reached_dam
ORDER BY buildings_below_reached_dam DESC
