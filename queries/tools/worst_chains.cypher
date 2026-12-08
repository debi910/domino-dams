// Dams in $state rated below a dam their failure chain reaches (FEMA P-333 domino rule, transitive), with the
// same rules and evidence tiers as queries/consistency.cypher, strongest evidence first, then by buildings
// beside the river below the dam the chain reaches.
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
