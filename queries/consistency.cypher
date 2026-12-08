// FEMA P-333 domino rule, applied transitively in Relate: a dam whose failure could set off a chain of
// failures that reaches a higher-rated dam should be rated at least as high as that dam.
// A chain counts only if every hop passes the sunny-day screen (p_overwhelm >= $p), both dams on every hop
// were placed confidently (placement >= 1), no hop is shorter than 100 m of river (closer dams are treated
// as dikes or saddle dams of one impoundment), and the whole chain is at most $maxKm of river.
// Evidence tier of a chain:
//   A  every hop ran and passed both checks (volume and breach peak), every dam drainage-matched (placement 2),
//      and no dam below is concrete or masonry
//   B  no hop rests on the volume check alone, and no dam below is concrete or masonry
//   C  some hop rests on volume alone (it ignores spillway outflow), or a dam below is concrete or masonry
//      (overtopping is not necessarily failure)
// Returns one row per under-rated dam: the highest hazard its chain reaches, the best-evidenced and then
// shortest such chain.
MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(d:Dam)
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= $maxKm
WITH u, d, km, length(p) AS hops, [n IN nodes(p) | n.id] AS chain,
     CASE WHEN any(n IN tail(nodes(p)) WHERE n.embankment = 'no') THEN 'C'
          WHEN all(r IN relationships(p) WHERE r.checks = 'both' AND r.placement = 2) THEN 'A'
          WHEN none(r IN relationships(p) WHERE r.checks = 'volume_only') THEN 'B'
          ELSE 'C' END AS tier
ORDER BY d.hazard_rank DESC, tier ASC, km ASC
WITH u, collect({to: d.id, hazard: d.hazard, km: km, hops: hops, chain: chain, tier: tier, bld: d.buildings_10km})[0] AS worst
RETURN u.state AS state, u.id AS dam, u.name AS name, u.hazard AS nid_hazard,
       worst.hazard AS chain_reaches, worst.to AS reaches_dam, worst.km AS river_km, worst.hops AS hops, worst.chain AS chain,
       worst.tier AS tier, u.buildings_10km AS buildings_below_dam, worst.bld AS buildings_below_reached_dam
ORDER BY state, river_km
