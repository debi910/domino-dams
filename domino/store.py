"""Write the Domino graph into a Relate store (single .rl file).

Graph:
  (:Reach {comid, km, da_sqkm, q_ma_cfs, river})-[:DOWNSTREAM]->(:Reach)   river network, only reaches on a dam's downstream path
  (:Dam {...NID fields..., snap_quality})-[:SITS_ON {snap_m}]->(:Reach)
  (:Dam)-[:FLOWS_TO {river_km, travel_h, p_overwhelm, ...}]->(:Dam)          computed dam-to-dam links + screen result
  (:Dam)-[:FAILED_IN {source}]->(:Event {id, name, date})                    documented failures (ground truth)
Every write is batched with UNWIND and parameters.
"""
import math
import relate

BATCH = 5000


def _clean(v):
    if v is None:
        return None
    try:
        if isinstance(v, float) and math.isnan(v):
            return None
    except TypeError:
        pass
    if hasattr(v, "item"):
        v = v.item()
    return v


def _rows(df):
    return [{k: _clean(v) for k, v in r.items()} for r in df.to_dict("records")]


def _batched(db, query, rows):
    for i in range(0, len(rows), BATCH):
        db.execute(query, {"rows": rows[i:i + BATCH]})


def write(path, reaches, reach_edges, dams, sits_on, flows_to, events=None, failed_in=None, run=None):
    db = relate.connect(str(path))
    db.execute("MATCH (n) DETACH DELETE n")
    for stmt in ["CREATE INDEX reach_comid IF NOT EXISTS FOR (r:Reach) ON (r.comid)",
                 "CREATE INDEX dam_id IF NOT EXISTS FOR (d:Dam) ON (d.id)",
                 "CREATE INDEX event_id IF NOT EXISTS FOR (e:Event) ON (e.id)"]:
        try:
            db.execute(stmt)
        except relate.Error as e:  # index syntax support varies; the graph is still correct without it
            print("index skipped:", e)
    _batched(db, "UNWIND $rows AS r CREATE (:Reach {comid: r.comid, km: r.length_km, da_sqkm: r.totda_sqkm, "
                 "q_ma_cfs: r.q_ma_cfs, river: r.gnis_name})", _rows(reaches))
    _batched(db, "UNWIND $rows AS r MATCH (a:Reach {comid: r.comid}), (b:Reach {comid: r.dn_comid}) "
                 "CREATE (a)-[:DOWNSTREAM]->(b)", _rows(reach_edges))
    _batched(db, "UNWIND $rows AS r CREATE (d:Dam) SET d = r", _rows(dams))
    _batched(db, "UNWIND $rows AS r MATCH (d:Dam {id: r.dam_id}), (x:Reach {comid: r.comid}) "
                 "CREATE (d)-[:SITS_ON {snap_m: r.snap_m, quality: r.snap_quality, pos: r.pos_frac}]->(x)", _rows(sits_on))
    _batched(db, "UNWIND $rows AS r MATCH (a:Dam {id: r.up_id}), (b:Dam {id: r.dn_id}) "
                 "CREATE (a)-[f:FLOWS_TO]->(b) SET f = r", _rows(flows_to))
    if events is not None:
        _batched(db, "UNWIND $rows AS r CREATE (e:Event) SET e = r", _rows(events))
        _batched(db, "UNWIND $rows AS r MATCH (d:Dam {id: r.dam_id}), (e:Event {id: r.event_id}) "
                     "CREATE (d)-[:FAILED_IN {source: r.source, rating_at_event: r.rating_at_event}]->(e)", _rows(failed_in))
    if run is not None:  # provenance: what produced this graph
        db.execute("CREATE (r:Run) SET r = $run", {"run": {k: _clean(v) for k, v in run.items()}})
    counts = db.execute("MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label").fetchall()
    db.close()
    return [dict(r) for r in counts]
