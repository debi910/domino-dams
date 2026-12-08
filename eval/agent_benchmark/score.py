"""Score an agent's answers: python score.py answer_key.json answers_A.json [answers_B.json ...]
answers file: {"Q01": <answer>, ...} where an answer is an ID string, a list, a number, or {"id":..,"km":..} / {"id":..,"count":..}."""
import json, sys, gzip, csv, re
key = {k["id"]: k for k in json.load(open(sys.argv[1]))}
def ids(x):
    if x is None: return set()
    if isinstance(x, str): x = re.split(r"[,\s]+", x)
    return {str(i).strip().upper() for i in x if str(i).strip() and str(i).strip().lower() not in ("none", "[]")}
def num(x):
    try: return float(re.sub(r"[^0-9.\-]", "", str(x)))
    except ValueError: return None
def within(a, b, tol): return a is not None and (abs(a - b) <= tol * max(abs(b), 1e-9) if b else a == 0)
def jac(a, b): return 1.0 if not a and not b else len(a & b) / len(a | b)
def score(k, a):
    t, ans = k["kind"], k["answer"]
    if a is None: return 0.0
    if t == "next_id": return float(str(a.get("id") if isinstance(a, dict) else a).strip().upper() == ans)
    if t == "ordered_ids": return float([str(i).strip().upper() for i in a] == ans)
    if t == "next_id_or_name":
        s = json.dumps(a).lower(); return float(ans["name_contains"].lower() in s or "scd04434" in s)
    if t == "next_id_km":
        if not isinstance(a, dict): return 0.0
        ok = str(a.get("id", "")).strip().upper() == ans["id"]; return 0.5 * ok + 0.5 * (ok and within(num(a.get("km")), ans["km"], 0.25))
    if t in ("id_set", "pair_set"):
        norm = (lambda s: {re.sub(r"\s*(->|→)\s*", "->", i.strip().upper()) for i in s}) if t == "pair_set" else ids
        return jac(norm(a if isinstance(a, list) else [a]) if t == "pair_set" else ids(a), set(ans) if t == "pair_set" else set(ans))
    if t == "count": return float(num(a) == ans)
    if t == "argmax_count":
        if not isinstance(a, dict): return 0.0
        return 0.5 * (str(a.get("id", "")).strip().upper() == ans["id"]) + 0.5 * within(num(a.get("count")), ans["count"], 0.10)
    if t == "count_tol": v = num(a); return 1.0 if within(v, ans, 0.10) else 0.5 if within(v, ans, 0.25) else 0.0
    raise ValueError(t)
out = {}
for f in sys.argv[2:]:
    A = json.load(open(f)); s = {q: score(k, A.get(q)) for q, k in key.items()}
    ext = [s[q] for q in key if int(q[1:]) <= 5]
    out[f] = {"primary": round(100 * sum(s.values()) / len(s), 1), "external_Q01_Q05": round(100 * sum(ext) / len(ext), 1), "per_question": s}
print(json.dumps(out, indent=1))
