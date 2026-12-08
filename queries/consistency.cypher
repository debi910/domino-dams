// FEMA P-333 domino rule, applied transitively in Relate: a dam whose failure could set off a chain of
// failures that reaches a higher-rated dam should be rated at least as high as that dam.
// A chain counts only if every hop passes the sunny-day screen (p_overwhelm >= $p), both dams on every hop
// were placed confidently (placement >= 1), and the whole chain is at most $maxKm of river.
// Returns one row per under-rated dam: the highest hazard its chain reaches, and the shortest such chain.
MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(d:Dam)
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1)
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= $maxKm
WITH u, d, km, length(p) AS hops, [n IN nodes(p) | n.id] AS chain
ORDER BY d.hazard_rank DESC, km ASC
WITH u, collect({to: d.id, hazard: d.hazard, km: km, hops: hops, chain: chain, bld: d.buildings_10km})[0] AS worst
RETURN u.state AS state, u.id AS dam, u.name AS name, u.hazard AS nid_hazard,
       worst.hazard AS chain_reaches, worst.to AS reaches_dam, worst.km AS river_km, worst.hops AS hops, worst.chain AS chain,
       u.buildings_10km AS buildings_below_dam, worst.bld AS buildings_below_reached_dam
ORDER BY state, river_km
