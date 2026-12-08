// One row per state: dams, dam-to-dam links, one-hop rating gaps, and gaps whose link passes the screen.
MATCH (u:Dam)-[f:FLOWS_TO]->(d:Dam)
WITH u.state AS state, count(f) AS links,
     sum(CASE WHEN u.hazard_rank < d.hazard_rank THEN 1 ELSE 0 END) AS rating_gaps,
     sum(CASE WHEN u.hazard_rank < d.hazard_rank AND f.p_overwhelm >= $p AND f.placement >= 1 AND f.river_km >= 0.1 THEN 1 ELSE 0 END) AS screened_gaps
RETURN state, links, rating_gaps, screened_gaps ORDER BY screened_gaps DESC
