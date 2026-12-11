"""The same audit in plain recursive SQL (DuckDB), next to the Relate Cypher.
    pip install duckdb && python eval/sql_crosscheck.py   -> eval/results/sql_crosscheck.json
Reads dams and single FLOWS_TO links from store/domino.rl, loads them into DuckDB tables, and walks the chains
with a WITH RECURSIVE query: same rules as queries/consistency.cypher and queries/blind_spot.cypher
(every hop p_overwhelm >= 0.5, placement >= 1, river_km >= 0.1; <= 10 hops; <= 150 river km; no dam twice).
Compares the counts and the exact dam lists with the Cypher results, and times both.
"""
import json, time, duckdb, relate

STORE = "store/domino.rl"
CYPHER = """MATCH p = (u:Dam)-[:FLOWS_TO*1..10]->(d:Dam)
WHERE d.hazard_rank > u.hazard_rank
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= 0.5 AND r.placement >= 1 AND r.river_km >= 0.1)
  AND reduce(km = 0.0, r IN relationships(p) | km + r.river_km) <= 150
RETURN DISTINCT u.id AS u, d.id AS d"""
SQL = """WITH RECURSIVE walk(u, d, hops, km, seen) AS (
  SELECT up, dn, 1, km, [up, dn] FROM link
  UNION ALL
  SELECT w.u, l.dn, w.hops + 1, w.km + l.km, list_append(w.seen, l.dn)
  FROM walk w JOIN link l ON l.up = w.d
  WHERE w.hops < 10 AND w.km + l.km <= 150 AND NOT list_contains(w.seen, l.dn))
SELECT DISTINCT w.u, w.d FROM walk w
JOIN dam a ON a.id = w.u JOIN dam b ON b.id = w.d
WHERE b.rank > a.rank"""

db = relate.connect(STORE, read_only=True)
dams = [dict(r) for r in db.execute("MATCH (d:Dam) RETURN d.id AS id, d.hazard AS hazard, d.hazard_rank AS rank, d.eap AS eap, d.condition AS cond")]
links = [dict(r) for r in db.execute("MATCH (u:Dam)-[f:FLOWS_TO]->(d:Dam) WHERE f.p_overwhelm >= 0.5 AND f.placement >= 1 "
                                     "AND f.river_km >= 0.1 RETURN u.id AS up, d.id AS dn, f.river_km AS km")]
t = time.time(); cy = {(r["u"], r["d"]) for r in db.execute(CYPHER)}; t_cy = time.time() - t

con = duckdb.connect()
con.execute("CREATE TABLE dam(id VARCHAR, hazard VARCHAR, rank DOUBLE, eap VARCHAR, cond VARCHAR)")
con.executemany("INSERT INTO dam VALUES (?,?,?,?,?)", [(d["id"], d["hazard"], d["rank"], d["eap"], d["cond"]) for d in dams])
con.execute("CREATE TABLE link(up VARCHAR, dn VARCHAR, km DOUBLE)")
con.executemany("INSERT INTO link VALUES (?,?,?)", [(l["up"], l["dn"], l["km"]) for l in links])
t = time.time(); sq = set(map(tuple, con.execute(SQL).fetchall())); t_sql = time.time() - t

D = {d["id"]: d for d in dams}
def summary(pairs):
    flags = {u for u, _ in pairs}
    blind = {u for u, d in pairs if D[d]["hazard"] == "High" and D[u]["eap"] in ("No", "Not Required")}
    red = {u for u in blind if D[u]["cond"] in ("Poor", "Unsatisfactory")}
    return flags, blind, red
fc, bc, rc = summary(cy); fs, bs, rs = summary(sq)
out = {"cypher": {"flags": len(fc), "blind_spot": len(bc), "red_list": len(rc), "pairs": len(cy), "seconds": round(t_cy, 1),
                  "query_lines": len(CYPHER.splitlines())},
       "sql_duckdb": {"flags": len(fs), "blind_spot": len(bs), "red_list": len(rs), "pairs": len(sq), "seconds": round(t_sql, 1),
                      "query_lines": len(SQL.splitlines()), "duckdb": duckdb.__version__},
       "identical_dam_lists": fc == fs and bc == bs and rc == rs, "identical_pairs": cy == sq}
json.dump(out, open("eval/results/sql_crosscheck.json", "w"), indent=1)
print(json.dumps(out, indent=1))
