// "The records can't say": no-plan Low/Significant dams that sit upstream of a High-hazard dam, where the breach
// screen could not run on at least one link because NID lacks the data (no usable storage, flood room or spillway
// record; FLOWS_TO.checks = 'none'), and every other link on the chain passes the screen. Same placement, distance
// and hop rules as queries/blind_spot.cypher. These are not flags: the inventory has too little data to test them.
// Dams already in the 192-dam blind spot are left out.
MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(d:Dam {hazard: 'High'})
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank AND u.eap IN ['No', 'Not Required']
  AND all(r IN relationships(p) WHERE (r.p_overwhelm >= $p OR r.checks = 'none') AND r.placement >= 1 AND r.river_km >= 0.1)
  AND any(r IN relationships(p) WHERE r.checks = 'none')
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= $maxKm
  AND NOT EXISTS {
    MATCH q = (u)-[:FLOWS_TO*1..10]->(h:Dam {hazard: 'High'})
    WHERE all(r IN relationships(q) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
      AND reduce(s = 0.0, r IN relationships(q) | s + r.river_km) <= $maxKm }
WITH u, collect({to: d.id, name: d.name, km: km, bld: d.buildings_10km})[0] AS w
RETURN u.state AS state, u.id AS dam, u.name AS name, u.hazard AS nid_hazard, u.eap AS eap,
       w.to AS reaches_high_dam, w.name AS reaches_name, w.km AS river_km, w.bld AS buildings_below_reached_dam
ORDER BY buildings_below_reached_dam DESC
