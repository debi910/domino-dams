"""95% intervals for the headline evaluation numbers. No new data: reads the committed result files.
    python eval/intervals.py   -> eval/results/intervals.json
- Proportions (ResNet agreement, map precision and recall): Wilson score interval.
- Real-failure odds ratio (eval/graph_lift.py, 25 km pairs): Mantel-Haenszel OR over event x distance-band strata (as eval/graph_lift.py) with the
  Robins-Breslow-Greenland interval, and a cluster bootstrap that resamples failed dams (pairs that share a
  failed dam are not independent), 10,000 draws, seed 7.
"""
import json, math, random
import pandas as pd

Z = 1.959964
def wilson(k, n):
    p = k / n; d = 1 + Z * Z / n; c = p + Z * Z / (2 * n); h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    return [round(k / n, 4), round((c - h) / d, 4), round((c + h) / d, 4)]

def mh(df, grp):
    R = S = P_R = PS_QR = Q_S = 0.0
    for _, b in df[df.rel.isin([grp, "none"])].groupby(["event", "band"]):
        a = ((b.rel == grp) & b.y).sum(); bb = ((b.rel == grp) & ~b.y).sum()
        c = ((b.rel == "none") & b.y).sum(); d = ((b.rel == "none") & ~b.y).sum(); n = a + bb + c + d
        if n == 0: continue
        r, s = a * d / n, bb * c / n; p, q = (a + d) / n, (bb + c) / n
        R += r; S += s; P_R += p * r; PS_QR += p * s + q * r; Q_S += q * s
    if R == 0 or S == 0: return None, None
    orr = R / S
    se = math.sqrt(P_R / (2 * R * R) + PS_QR / (2 * R * S) + Q_S / (2 * S * S))
    return orr, [orr * math.exp(-Z * se), orr * math.exp(Z * se)]

pairs = pd.read_csv("eval/results/graph_lift_pairs_25km.csv")
pairs["y"] = pairs.y.astype(str).str.lower().eq("true")
out = {"real_failures_25km": {}}
for g in ("downstream", "upstream"):
    orr, ci = mh(pairs, g)
    rng = random.Random(7); groups = {k: v for k, v in pairs.groupby(["event", "u"])}; keys = list(groups); bs = []
    for _ in range(10000):
        smp = pd.concat([groups[keys[rng.randrange(len(keys))]] for _ in keys])
        o, _ = mh(smp, g)
        if o is not None: bs.append(o)
    bs.sort()
    out["real_failures_25km"][g + "_vs_not_connected"] = {
        "mh_odds_ratio": round(orr, 2), "rbg_95": [round(x, 2) for x in ci],
        "cluster_bootstrap_95": [round(bs[int(.025 * len(bs))], 2), round(bs[int(.975 * len(bs)) - 1], 2)],
        "bootstrap_draws_defined": len(bs), "share_of_draws_above_1": round(sum(b > 1 for b in bs) / len(bs), 4)}

r = json.load(open("eval/results/resnet.json"))
out["resnet_agreement"] = {"links": wilson(r["agree"], r["comparable"]), "blind_spot_chains": wilson(r["blind_agree"], r["blind_chains_comparable"]),
                           "flag_chains": wilson(r["flag_agree"], r["flag_chains_comparable"])}
m = json.load(open("eval/results/map_baseline.json"))["rules"]
out["map_baseline"] = {k: {"precision": wilson(v["river_upstream"], v["candidates"]), "recall_of_192": wilson(v["blind_spot_listed_with_reached_dam"], 192)}
                       for k, v in m.items() if k in ("M1(10)", "M2(10)", "M1(25)")}
out["format"] = "proportions: [estimate, low, high]"
json.dump(out, open("eval/results/intervals.json", "w"), indent=1)
print(json.dumps(out, indent=1))
