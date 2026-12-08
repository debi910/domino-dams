MATCH p = (u:Dam)-[:FLOWS_TO*2..6]->(d:Dam)
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank IS NOT NULL AND u.hazard_rank < d.hazard_rank
  AND all(r IN relationships(p) WHERE r.placement >= 1)
  AND all(n IN nodes(p)[1..-1] WHERE n.hazard_rank IS NOT NULL AND n.hazard_rank < d.hazard_rank)
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= $maxKm
RETURN u.id AS uid, d.id AS did, [n IN nodes(p) | n.id] AS ids, [n IN nodes(p) | n.name] AS names,
       [n IN nodes(p) | n.hazard] AS hz, u.release_af AS rel, km, length(p) AS hops
ORDER BY d.hazard_rank DESC, km ASC
