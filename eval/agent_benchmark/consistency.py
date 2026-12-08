"""python consistency.py A_run1.json A_run2.json ... -- B_run1.json ...  -> share of questions on which all runs agree"""
import json, sys, re
def norm(a):
    if isinstance(a, dict): return tuple(sorted((k, round(float(v) * 2) / 2 if k == "km" else (str(v).upper() if isinstance(v, str) else v)) for k, v in a.items()))
    if isinstance(a, list): return tuple(sorted(re.sub(r"\s*(->|→)\s*", "->", str(x).strip().upper()) for x in a))
    if isinstance(a, str): return a.strip().upper()
    return a
def cons(files):
    runs = [json.load(open(f)) for f in files]; qs = [f"Q{i:02d}" for i in range(1, 21)]
    agree = [q for q in qs if len({json.dumps(norm(r.get(q)), default=str) for r in runs}) == 1]
    return {"runs": len(runs), "agree": len(agree), "share": round(len(agree) / 20, 3), "disagree_on": [q for q in qs if q not in agree]}
i = sys.argv.index("--"); print(json.dumps({"A_domino": cons(sys.argv[1:i]), "B_raw": cons(sys.argv[i + 1:])}, indent=1))
