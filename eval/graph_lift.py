"""Does the river graph tell us anything that a map does not?

    python eval/graph_lift.py data/nid/nid_2026-12-08.csv.gz

Design (fixed before the first run; results in eval/results/graph_lift.json):
- Events: SC Oct 2015, Hurricane Matthew 2016, Hurricane Florence 2018 (documented failures, data/truth).
- Pairs: every failed dam u and every other South Carolina NID dam v within R km in a straight line
  (R = 25 km primary; 10 and 50 km as sensitivity). Label: v also failed in the same event.
- Relationship of v to u from the FLOWS_TO graph (any number of hops, up to 150 river km):
  downstream (water from u reaches v), upstream (water from v reaches u), or not connected.
- No-graph baseline: straight-line distance only. This already captures shared rainfall.
- Test 1 (rates): failure rate of v by relationship inside straight-line distance bands, a
  Mantel-Haenszel odds ratio (downstream vs not connected, upstream vs not connected) and a
  permutation p-value that shuffles the relationship label within distance bands (10,000 draws).
  If cascades matter, downstream should be enriched more than upstream: both share a catchment,
  only downstream receives the upstream dam's water.
- Test 2 (ranking): logistic regression, leave-one-event-out. Model A = log straight-line km.
  Model B = A + downstream + upstream. AUC on the held-out event. No tuning, no other features.
Caveat: co-failure in one storm is observational. A lift says connectivity carries information
beyond proximity; it does not prove that one dam broke another.
"""
import sys, pathlib, json
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "pipeline"))
import numpy as np, pandas as pd
from domino import nid as nid_mod
from build_all import events_and_failures

EVENTS = ["sc2015", "matthew2016", "florence2018"]
BANDS = [0, 2, 5, 10, 25, 50]
MAX_KM = 150.0


def haversine_km(lat1, lon1, lat2, lon2):
    p = np.pi / 180
    a = np.sin((lat2 - lat1) * p / 2) ** 2 + np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(a))


def reach_map(links):
    """For each dam, every dam downstream of it (any hops) with cumulative river km <= MAX_KM."""
    nxt = dict(zip(links.up_id, zip(links.dn_id, links.river_km)))
    out = {}
    for u in set(links.up_id):
        seen, km, c = {}, 0.0, u
        while c in nxt and c not in seen:
            d, k = nxt[c]; km += k
            if km > MAX_KM or d == u:
                break
            seen[d] = km; c = d
        out[u] = seen
    return out


def build_pairs(nid, fails, down, radius):
    rows = []
    lat, lon, ids = nid.lat.to_numpy(), nid.lon.to_numpy(), nid.dam_id.to_numpy()
    pos = {d: i for i, d in enumerate(ids)}
    for ev in EVENTS:
        F = fails[ev]
        for u in F:
            if u not in pos:
                continue
            i = pos[u]
            km = haversine_km(lat[i], lon[i], lat, lon)
            for j in np.where((km <= radius) & (ids != u))[0]:
                v = ids[j]
                rel = "downstream" if v in down.get(u, {}) else "upstream" if u in down.get(v, {}) else "none"
                rows.append((ev, u, v, float(km[j]), rel, v in F))
    p = pd.DataFrame(rows, columns=["event", "u", "v", "line_km", "rel", "y"])
    p["band"] = pd.cut(p.line_km, BANDS, include_lowest=True).astype(str)
    return p


def _mh(code, is_rel, y):
    """Mantel-Haenszel OR from stratum codes, a boolean exposure and boolean outcome."""
    k = code.max() + 1
    a = np.bincount(code, is_rel & y, k); b = np.bincount(code, is_rel & ~y, k)
    c = np.bincount(code, ~is_rel & y, k); d = np.bincount(code, ~is_rel & ~y, k); n = a + b + c + d
    n = np.where(n > 0, n, 1)
    num, den = (a * d / n).sum(), (b * c / n).sum()
    return num / den if den else float("inf")


def mh_or(p, rel):
    """Mantel-Haenszel odds ratio of failure, rel vs not connected, stratified by event x distance band."""
    q = p[p.rel.isin([rel, "none"])]
    code = q.groupby(["event", "band"]).ngroup().to_numpy()
    return _mh(code, (q.rel == rel).to_numpy(), q.y.to_numpy(bool))


def perm_p(p, rel, n=10_000, seed=7):
    q = p[p.rel.isin([rel, "none"])].reset_index(drop=True)
    code = q.groupby(["event", "band"]).ngroup().to_numpy(); y = q.y.to_numpy(bool)
    x = (q.rel == rel).to_numpy(); obs = _mh(code, x, y); rng = np.random.default_rng(seed)
    groups = [np.where(code == g)[0] for g in np.unique(code)]; ge = 0
    for _ in range(n):
        r = x.copy()
        for idx in groups:
            r[idx] = rng.permutation(r[idx])
        ge += _mh(code, r, y) >= obs
    return (ge + 1) / (n + 1)


def logit_fit(X, y, iters=50, l2=1e-3):
    X = np.c_[np.ones(len(X)), X]; w = np.zeros(X.shape[1])
    for _ in range(iters):
        pr = 1 / (1 + np.exp(-X @ w)); W = pr * (1 - pr)
        H = X.T @ (X * W[:, None]) + l2 * np.eye(len(w)); g = X.T @ (pr - y) + l2 * w
        w -= np.linalg.solve(H, g)
    return w


def auc(s, y):
    s, y = np.asarray(s, float), np.asarray(y, bool)
    r = pd.Series(s).rank().to_numpy(); n1, n0 = y.sum(), (~y).sum()
    return None if not n1 or not n0 else round(float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)), 3)


def feats(p, graph):
    f = [np.log(p.line_km.clip(lower=0.05))]
    if graph:
        f += [(p.rel == "downstream").astype(float), (p.rel == "upstream").astype(float)]
    return np.c_[tuple(f)]


def main(nid_path):
    nid = nid_mod.load(nid_path, states=["South Carolina"]).dropna(subset=["lat", "lon"])
    links = pd.read_parquet(ROOT / "data/national/links.parquet")
    down = reach_map(links)
    _, fi = events_and_failures()
    fails = {e: set(fi[fi.event_id == e].dam_id) & set(nid.dam_id) for e in EVENTS}
    out = {"design": __doc__.split("Caveat")[0].strip(), "failed_dams_in_nid": {e: len(f) for e, f in fails.items()}}
    for R in [25, 10, 50]:
        p = build_pairs(nid, fails, down, R)
        r = {"pairs": int(len(p)),
             "rates": {k: {"pairs": int(len(g)), "v_failed": int(g.y.sum()), "rate": round(float(g.y.mean()), 4)}
                       for k, g in p.groupby("rel")},
             "rates_by_band": {f"{b} | {k}": f"{int(g.y.sum())}/{len(g)}" for (b, k), g in p.groupby(["band", "rel"])}}
        for rel in ["downstream", "upstream"]:
            r[f"MH_odds_ratio_{rel}_vs_none"] = round(mh_or(p, rel), 2)
            r[f"perm_p_{rel}"] = round(perm_p(p, rel, n=10_000 if R == 25 else 2_000), 4)
        cv = {}
        for ev in EVENTS:
            tr, te = p[p.event != ev], p[p.event == ev]
            a = auc(feats(te, False)[:, 0] * -1, te.y)
            wb = logit_fit(feats(tr, True), tr.y.to_numpy(float))
            b = auc(np.c_[np.ones(len(te)), feats(te, True)] @ wb, te.y)
            cv[ev] = {"pairs": int(len(te)), "positives": int(te.y.sum()), "auc_no_graph": a, "auc_graph": b}
        r["leave_one_event_out"] = cv
        out[f"radius_{R}km"] = r
        if R == 25:
            p.to_csv(ROOT / "eval/results/graph_lift_pairs_25km.csv", index=False)
    (ROOT / "eval/results/graph_lift.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "design"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
