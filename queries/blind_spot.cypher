// Emergency-plan blind spot. FEMA: "Each high hazard potential or significant hazard potential dam should have
// an EAP" (FEMA P-2181, fact sheet 2.3 "Dams and Reservoirs", March 2022, citing FEMA P-64;
// https://www.fema.gov/sites/default/files/documents/fema_p-2181-fact-sheet-2-3-dams-and-reservoirs.pdf). NID field EAP: Y / N / NR = "Not Required by
// submitting agency" (NID data dictionary). Low-hazard dams are commonly not required to have one.
// Returns every dam with NO emergency action plan on file (eap 'No' or 'Not Required') whose failure chain,
// under the same screen as queries/consistency.cypher, reaches a High-hazard dam: the dam that would start
// the chain has no plan to warn anyone, although its chain ends at a dam rated for loss of life.
MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(d:Dam {hazard: 'High'})
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank AND u.eap IN ['No', 'Not Required']
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= $maxKm
WITH u, d, km, length(p) AS hops, [n IN nodes(p) | n.id] AS chain,
     CASE WHEN any(n IN tail(nodes(p)) WHERE n.embankment = 'no') THEN 'C'
          WHEN all(r IN relationships(p) WHERE r.checks = 'both' AND r.placement = 2) THEN 'A'
          WHEN none(r IN relationships(p) WHERE r.checks = 'volume_only') THEN 'B'
          ELSE 'C' END AS tier
ORDER BY tier ASC, km ASC
WITH u, collect({to: d.id, name: d.name, km: km, hops: hops, chain: chain, tier: tier, bld: d.buildings_10km, eap: d.eap})[0] AS w
RETURN u.state AS state, u.id AS dam, u.name AS name, u.hazard AS nid_hazard, u.eap AS eap,
       w.to AS reaches_high_dam, w.name AS reaches_name, w.eap AS reached_dam_eap, w.km AS river_km, w.hops AS hops,
       w.chain AS chain, w.tier AS tier, w.bld AS buildings_below_reached_dam
ORDER BY tier, buildings_below_reached_dam DESC
