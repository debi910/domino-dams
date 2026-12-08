"""Recompute the answer key for the SAME 20 questions on the current store (after the Dec 8 tributary fix).
External-truth answers (Q01-Q05) do not depend on the store and are copied."""
import json, re, subprocess, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]; H = pathlib.Path(__file__).parent
def cy(q, **p):
    a = ["relate", "-d", str(ROOT / "store/domino.rl"), "--read-only", "--json", "--max-traversal-depth", "500", "--max-rows", "0"]
    for k, v in p.items(): a += ["--param", f"{k}={json.dumps(v)}"]
    return json.loads(subprocess.check_output(a + [q]))["data"]
Q = json.load(open(H / "questions.json")); K = {k["id"]: k for k in json.load(open(H / "answer_key.json"))}
out = []
for q in Q:
    k = dict(K[q["id"]]); ids = re.findall(r"\(([A-Z]{2}[A-Z0-9]*\d{3,})\)", q["question"])
    if q["scope"] == "store":
        t = k["kind"]
        if t == "next_id_km":
            r = cy("MATCH (u:Dam {id: $id})-[f:FLOWS_TO]->(d:Dam) RETURN d.id AS id, f.river_km AS km", id=ids[0])
            k["answer"] = r[0] if r else None
        elif t == "id_set" and "downstream" in q["question"]:
            k["answer"] = sorted(cy("MATCH p = (u:Dam {id: $id})-[:FLOWS_TO*1..60]->(d:Dam) WITH d, reduce(s = 0.0, x IN relationships(p) | s + x.river_km) AS km WHERE km <= 30 RETURN collect(DISTINCT d.id) AS ids", id=ids[0])[0]["ids"])
        elif t == "id_set":
            k["answer"] = sorted(cy("MATCH p = (u:Dam)-[:FLOWS_TO*1..60]->(d:Dam {id: $id}) WITH u, reduce(s = 0.0, x IN relationships(p) | s + x.river_km) AS km WHERE km <= 20 AND u.hazard IN ['Low','Significant'] RETURN collect(DISTINCT u.id) AS ids", id=ids[0])[0]["ids"])
        elif t in ("count", "pair_set"):
            failed = [l.split(",")[0] for l in (ROOT / "data/truth/sc2015_failed_regulated.csv").read_text().splitlines()[1:]]
            fid = ["SCD" + f[1:].zfill(5) for f in failed]
            pairs = cy("MATCH (u:Dam)-[:FLOWS_TO]->(d:Dam) WHERE u.id IN $ids AND d.id IN $ids RETURN u.id AS u, d.id AS d ORDER BY u, d", ids=fid)
            k["answer"] = len(pairs) if t == "count" else [f"{p['u']}->{p['d']}" for p in pairs]
        elif t == "argmax_count":
            m = re.search(r"in (\w+) County, ([A-Za-z ]+?), which", q["question"])
            r = cy("MATCH (d:Dam {state: $st, county: $c, hazard: 'High'}) OPTIONAL MATCH (u:Dam)-[:FLOWS_TO*1..60]->(d) WITH d, count(DISTINCT u) AS n RETURN d.id AS id, n ORDER BY n DESC, id LIMIT 2", st=m.group(2), c=m.group(1))
            k["answer"] = {"id": r[0]["id"], "count": r[0]["n"], "runner_up": r[1]["n"] if len(r) > 1 else None}
        elif t == "count_tol":
            k["answer"] = cy("MATCH (u:Dam {state: 'Michigan', hazard: 'Low'})-[:FLOWS_TO]->(d:Dam {hazard: 'High'}) RETURN count(DISTINCT u) AS n")[0]["n"]
    out.append(k)
json.dump(out, open(H / "answer_key_rebuilt.json", "w"), indent=1, sort_keys=True)
for a, b in zip(K.values(), out):
    if a["answer"] != b["answer"]: print(a["id"], a["answer"], "->", b["answer"])
