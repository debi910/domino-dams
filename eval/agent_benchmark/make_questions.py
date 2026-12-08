"""Builds the 20 benchmark questions and the answer key (seed 2026).
Questions + scoring are committed before any agent runs; the key is written outside the repo and only its sha256 is committed.
Store-derived answers come from Relate (store/domino.rl); external answers from data/truth/known_chains.csv (sourced)."""
import json, random, subprocess, hashlib, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
def cy(q, **p):
    args = ["relate", "-d", str(ROOT / "store/domino.rl"), "--read-only", "--json", "--max-traversal-depth", "500", "--max-rows", "0"]
    for k, v in p.items(): args += ["--param", f"{k}={json.dumps(v)}"]
    return json.loads(subprocess.check_output(args + [q]))["data"]
rng = random.Random(2026)
Q, K = [], []
def add(text, kind, answer, scope):
    i = f"Q{len(Q) + 1:02d}"; Q.append({"id": i, "scope": scope, "kind": kind, "question": text}); K.append({"id": i, "kind": kind, "answer": answer})
# --- external truth (documented cascades; data/truth/known_chains.csv) ---
add("Which NID dam is the next dam downstream of Edenville Dam (MI00549) on the Tittabawassee River? Give its NID ID.", "next_id", "MI00550", "external")
add("List, in downstream order, the NID dams on the Tittabawassee River from Secord Dam (MI00547) to Sanford Dam (MI00550) inclusive. Give NID IDs.", "ordered_ids", ["MI00547", "MI00548", "MI00549", "MI00550"], "external")
add("Which NID dam is the next dam downstream of Barr Lake Dam (SCD01717) on Twelvemile Creek, SC? Give its NID ID.", "next_id", "SCD00959", "external")
add("Which NID dam is the next dam downstream of Gibson's Pond Dam (SCD00959)? Give its NID ID.", "next_id", "SCD00958", "external")
add("Which NID dam is the next dam downstream of Rocky Ford Lake Dam (SCD00028) in the Gills Creek watershed, SC? Give its NID ID.", "next_id_or_name", {"name_contains": "Forest Lake"}, "external")
# --- store truth: sampled from SC and MI dams with a confidently placed link (placement = 2) ---
base = cy("MATCH (u:Dam)-[f:FLOWS_TO]->(d:Dam) WHERE u.state IN ['South Carolina','Michigan'] AND f.placement = 2 AND f.river_km >= 0.1 RETURN u.id AS u, u.name AS un, d.id AS d, f.river_km AS km ORDER BY u.id")
pick = rng.sample(base, 4)
for r in pick:
    add(f"Which NID dam is the next dam downstream of {r['un']} ({r['u']}), and how many river kilometres apart are they? Give its NID ID and the distance.", "next_id_km", {"id": r["d"], "km": r["km"]}, "store")
pick = rng.sample(base, 3)
for r in pick:
    n = cy("MATCH p = (u:Dam {id: $id})-[:FLOWS_TO*1..60]->(d:Dam) WITH d, reduce(s = 0.0, x IN relationships(p) | s + x.river_km) AS km WHERE km <= 30 RETURN collect(DISTINCT d.id) AS ids", id=r["u"])[0]["ids"]
    add(f"Which NID dams lie downstream of {r['un']} ({r['u']}) within 30 river kilometres along the river? Give NID IDs.", "id_set", sorted(n), "store")
high = cy("MATCH (u:Dam)-[f:FLOWS_TO]->(d:Dam) WHERE d.state IN ['South Carolina','Michigan'] AND d.hazard = 'High' AND u.hazard IN ['Low','Significant'] AND f.placement = 2 RETURN DISTINCT d.id AS d, d.name AS dn ORDER BY d.id")
for r in rng.sample(high, 3):
    n = cy("MATCH p = (u:Dam)-[:FLOWS_TO*1..60]->(d:Dam {id: $id}) WITH u, reduce(s = 0.0, x IN relationships(p) | s + x.river_km) AS km WHERE km <= 20 AND u.hazard IN ['Low','Significant'] RETURN collect(DISTINCT u.id) AS ids", id=r["d"])[0]["ids"]
    add(f"{r['dn']} ({r['d']}) is rated High hazard. Which NID dams rated Low or Significant hazard lie upstream of it within 20 river kilometres? Give NID IDs.", "id_set", sorted(n), "store")
failed = [l.split(",")[0] for l in (ROOT / "data/truth/sc2015_failed_regulated.csv").read_text().splitlines()[1:]]
fid = ["SCD" + f[1:].zfill(5) for f in failed]
pairs = cy("MATCH (u:Dam)-[:FLOWS_TO]->(d:Dam) WHERE u.id IN $ids AND d.id IN $ids RETURN u.id AS u, d.id AS d ORDER BY u, d", ids=fid)
add("data/truth/sc2015_failed_regulated.csv lists regulated dams that failed in the October 2015 South Carolina flood (state IDs like D1717 = NID SCD01717). How many ordered pairs (A, B) are there where both failed and B is the next NID dam downstream of A?", "count", len(pairs), "store")
add("Using the same list, give those pairs as 'upstream NID ID -> downstream NID ID'.", "pair_set", [f"{p['u']}->{p['d']}" for p in pairs], "store")
for county, st in [("Lexington", "South Carolina"), ("Midland", "Michigan")]:
    r = cy("MATCH (d:Dam {state: $st, county: $c, hazard: 'High'}) OPTIONAL MATCH (u:Dam)-[:FLOWS_TO*1..60]->(d) WITH d, count(DISTINCT u) AS n RETURN d.id AS id, d.name AS name, n ORDER BY n DESC, id LIMIT 3", st=st, c=county)
    add(f"Among High-hazard NID dams in {county} County, {st}, which one has the most NID dams upstream of it on the river network (any distance), and how many? Give its NID ID and the count.", "argmax_count", {"id": r[0]["id"], "count": r[0]["n"], "runner_up": r[1]["n"] if len(r) > 1 else None}, "store")
n = cy("MATCH (u:Dam {state: 'Michigan', hazard: 'Low'})-[:FLOWS_TO]->(d:Dam {hazard: 'High'}) RETURN count(DISTINCT u) AS n")[0]["n"]
add("How many Low-hazard NID dams in Michigan have a High-hazard NID dam as the next dam downstream of them on the river?", "count_tol", n, "store")
assert len(Q) == 20, len(Q)
out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/bench_secret")
(ROOT / "eval/agent_benchmark/questions.json").write_text(json.dumps(Q, indent=1))
key = json.dumps(K, indent=1, sort_keys=True); (out / "answer_key.json").write_text(key)
(ROOT / "eval/agent_benchmark/answer_key.sha256").write_text(hashlib.sha256(key.encode()).hexdigest() + "  answer_key.json\n")
print(json.dumps(K, indent=0)[:3000])
