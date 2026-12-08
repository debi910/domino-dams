// Derive dam-to-dam links in Relate alone and cross-check the Python-computed FLOWS_TO links.
// For each dam that is the last one on its reach, walk the DOWNSTREAM reach graph to the first reach that
// holds a dam, and take that reach's most upstream dam (smallest position along the reach).
// Run per state ($state) to keep the paths collected per dam small.
MATCH (u:Dam {state: $state})-[su:SITS_ON]->(a:Reach)
WHERE NOT EXISTS { MATCH (a)<-[s2:SITS_ON]-(:Dam) WHERE s2.pos > su.pos }
MATCH p = (a)-[:DOWNSTREAM*1..300]->(b:Reach)<-[sd:SITS_ON]-(d:Dam)
WITH u, b, d, sd, length(p) AS hops, reduce(s = 0.0, r IN nodes(p)[1..-1] | s + coalesce(r.km, 0.0)) AS mid_km
WHERE mid_km <= 150  // same 150 km cap as the Python walk (whole intermediate reaches)
ORDER BY hops, sd.pos
WITH u, collect(d)[0] AS first_dn
OPTIONAL MATCH (u)-[f:FLOWS_TO {how: 'walk'}]->(first_dn)
RETURN count(*) AS dams_with_a_dam_downstream, count(f) AS agree_with_python
