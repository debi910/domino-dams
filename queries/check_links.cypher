// Independent check, in Relate: re-walk every computed FLOWS_TO link along the DOWNSTREAM reach graph
// and compare the reach-length sum with the link's river_km. The sum counts whole reaches, so it may exceed
// river_km by at most the two end reaches (the dams sit part-way along them).
MATCH (u:Dam)-[f:FLOWS_TO]->(d:Dam)
WHERE f.how = 'walk'
MATCH (u)-[:SITS_ON]->(a:Reach), (d)-[:SITS_ON]->(b:Reach)
MATCH p = shortestPath((a)-[:DOWNSTREAM*1..500]->(b))
WITH f, a, b, reduce(s = 0.0, r IN nodes(p) | s + coalesce(r.km, 0.0)) AS reach_sum
RETURN count(*) AS links_checked,
       sum(CASE WHEN f.river_km <= reach_sum + 0.001 AND f.river_km >= reach_sum - a.km - b.km - 0.001 THEN 1 ELSE 0 END) AS consistent
