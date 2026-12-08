MATCH p = (u:Dam)-[:FLOWS_TO*1..6]->(d:Dam)
WHERE d.hazard = 'High' AND u.hazard_rank IS NOT NULL AND u.hazard_rank < 3
  AND all(r IN relationships(p) WHERE r.placement >= 1)
WITH d, u, [n IN nodes(p) | n.id] AS pid, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= $maxKm
WITH d, u, min(km) AS km, collect(pid) AS pids
WITH d, count(u) AS n_up, sum(u.release_af) AS rel, collect(u.id) AS ups, min(km) AS nearest, collect(pids) AS paths
RETURN d.id AS did, d.name AS dname, d.state AS st, n_up, rel, nearest, ups, paths
ORDER BY n_up DESC, rel DESC
