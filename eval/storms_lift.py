"""Multi-storm replication of the graph-lift test. Rules: eval/PREREG_storms.md (committed 7f88632 before any list was read).

    /tmp/venv/bin/python eval/storms_lift.py
Reuses eval/graph_lift.py unchanged (pairs, bands, Mantel-Haenszel, permutation). Writes eval/results/storms_lift.json.
"""
import sys, pathlib, json
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "eval")); sys.path.insert(0, str(ROOT / "pipeline"))
import numpy as np, pandas as pd
import graph_lift as gl
from domino import nid as nid_mod

STATES = {"matthew2016_nc": ["North Carolina"], "nj2004_burlington": ["New Jersey"], "pa_md2006": ["Pennsylvania", "Maryland"],
          "nj2011_irene": ["New Jersey"], "wi2018_june": ["Wisconsin"], "wi2018_august": ["Wisconsin"]}
MIN_MATCHED = 5


def pairs_for(nid, ev, failed, down, radius):
    sub = nid[nid.state.isin(STATES[ev])].dropna(subset=["lat", "lon"])
    lat, lon, ids = sub.lat.to_numpy(), sub.lon.to_numpy(), sub.dam_id.to_numpy()
    pos = {d: i for i, d in enumerate(ids)}; rows = []
    for u in failed:
        if u not in pos:
            continue
        i = pos[u]; km = gl.haversine_km(lat[i], lon[i], lat, lon)
        for j in np.where((km <= radius) & (ids != u))[0]:
            v = ids[j]
            rel = "downstream" if v in down.get(u, {}) else "upstream" if u in down.get(v, {}) else "none"
            rows.append((ev, u, v, float(km[j]), rel, v in failed))
    return rows


def frame(rows):
    p = pd.DataFrame(rows, columns=["event", "u", "v", "line_km", "rel", "y"])
    p["band"] = pd.cut(p.line_km, gl.BANDS, include_lowest=True).astype(str)
    return p


def dn_vs_up(p, n=10_000, seed=7):
    q = p[p.rel.isin(["downstream", "upstream"])].reset_index(drop=True)
    if q.empty or q.rel.nunique() < 2:
        return None, None
    code = q.groupby(["event", "band"]).ngroup().to_numpy(); y = q.y.to_numpy(bool); x = (q.rel == "downstream").to_numpy()
    obs = gl._mh(code, x, y); rng = np.random.default_rng(seed); ge = 0
    groups = [np.where(code == g)[0] for g in np.unique(code)]
    for _ in range(n):
        r = x.copy()
        for idx in groups:
            r[idx] = rng.permutation(r[idx])
        ge += gl._mh(code, r, y) >= obs
    return round(float(obs), 2), round((ge + 1) / (n + 1), 4)


def summarise(p, n):
    out = {"pairs": int(len(p)), "rates": {k: f"{int(g.y.sum())}/{len(g)}" for k, g in p.groupby("rel")}}
    for rel in ["downstream", "upstream"]:
        out[f"MH_OR_{rel}_vs_none"] = round(float(gl.mh_or(p, rel)), 2) if (p.rel == rel).any() else None
        out[f"perm_p_{rel}"] = round(float(gl.perm_p(p, rel, n=n)), 4) if (p.rel == rel).any() else None
    out["MH_OR_downstream_vs_upstream"], out["perm_p_dn_vs_up"] = dn_vs_up(p, n=n)
    return out


def main():
    nid = nid_mod.load(ROOT / "data/nid/nid_2026-12-08.csv.gz")
    down = gl.reach_map(pd.read_parquet(ROOT / "data/national/links.parquet"))
    m = pd.read_csv(ROOT / "data/truth/storms/matched.csv")
    counts = m.groupby("event").apply(lambda g: {"listed": len(g), "matched": int((g.status == "matched").sum())}).to_dict()
    included = [e for e, c in counts.items() if c["matched"] >= MIN_MATCHED]
    fails = {e: set(m[(m.event == e) & (m.status == "matched")].dam_id) for e in included}
    res = {"prereg": "eval/PREREG_storms.md (commit 7f88632)", "events": counts, "included": included}
    for R in [25, 10, 50]:
        P = frame(sum([pairs_for(nid, e, fails[e], down, R) for e in included], []))
        n = 10_000 if R == 25 else 2_000
        r = {"pooled": summarise(P, n), "per_event": {e: {"MH_OR_downstream_vs_none": (round(float(gl.mh_or(g, "downstream")), 2) if (g.rel == "downstream").any() else None),
                                                          "rates": {k: f"{int(h.y.sum())}/{len(h)}" for k, h in g.groupby("rel")}}
                                                      for e, g in P.groupby("event")}}
        res[f"radius_{R}km"] = r
        if R == 25:
            P.to_csv(ROOT / "eval/results/storms_lift_pairs_25km.csv", index=False)
    # verdicts, as written in the pre-registration (25 km, pooled over included events)
    pr = res["radius_25km"]["pooled"]; pe = res["radius_25km"]["per_event"]
    elig = [e for e in included if counts[e]["matched"] >= 5]
    rep = [e for e in elig if (pe.get(e, {}).get("MH_OR_downstream_vs_none") or 0) > 1]
    res["verdict"] = {
        "H1_downstream_OR_ge_2_and_p_lt_0.05": bool((pr["MH_OR_downstream_vs_none"] or 0) >= 2 and (pr["perm_p_downstream"] or 1) < 0.05),
        "H2_downstream_vs_upstream_OR_gt_1_and_p_lt_0.05": bool((pr["MH_OR_downstream_vs_upstream"] or 0) > 1 and (pr["perm_p_dn_vs_up"] or 1) < 0.05),
        "H3_replicates_in_two_thirds": f"{len(rep)}/{len(elig)}", "H3_pass": bool(elig) and len(rep) * 3 >= 2 * len(elig)}
    (ROOT / "eval/results/storms_lift.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
