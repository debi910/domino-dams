"""Evaluation: Domino vs simple methods, on documented dam failures.

Run after data/nid/nid_<date>.csv.gz exists:  python eval/run_eval.py data/nid/nid_<date>.csv.gz

Splits (fixed before any scoring):
  tuning   : SC Oct 2015 flood (DHEC list), Tittabawassee May 2020 chain
  held-out : SC Hurricane Matthew Oct 2016 (DES list); scored once, with parameters frozen from tuning

Tasks
  1. Path accuracy on documented chains: are the known consecutive pairs linked in the graph?
     Domino (drainage-checked snapping) vs Y2 (nearest-line snapping, same network).
  2. Cascade discrimination: over links whose upstream dam failed in an event, does the screen's
     p_overwhelm rank downstream failures above downstream survivors? (AUC, with n reported)
     Domino vs Y2 (storage ratio up/down) vs Y1 (NID hazard of the downstream dam).
  3. Audit: links where the upstream dam is rated below the downstream dam and p_overwhelm >= 0.5.
Small samples are reported with their n; nothing is extrapolated.
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd, geopandas as gpd
from domino import nid as nid_mod, snap as snap_mod, network, screen

ROOT = pathlib.Path(__file__).resolve().parents[1]
REGIONS = {"Michigan": ["04"], "South Carolina": ["03N"]}


def auc(scores, labels):
    s = pd.Series(scores, dtype=float); y = pd.Series(labels, dtype=bool)
    m = s.notna(); s, y = s[m], y[m]
    pos, neg = s[y], s[~y]
    if len(pos) == 0 or len(neg) == 0:
        return np.nan, len(pos), len(neg)
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg)), len(pos), len(neg)


def region_links(dams, vpus, nearest=False, seed=7, k_range=screen.ATTEN_K):
    net = pd.concat([pd.read_parquet(ROOT / f"data/nhd/{v}_network.parquet") for v in vpus], ignore_index=True)
    fl = pd.concat([gpd.read_parquet(ROOT / f"data/nhd/{v}_flowlines.parquet") for v in vpus], ignore_index=True)
    d = dams.copy()
    if nearest:
        d["da_sqmi"] = None
    s = snap_mod.snap(d, fl, net)
    links, _ = network.dam_links(s, net)
    rng = np.random.default_rng(seed)
    by = dams.set_index("dam_id").to_dict("index")
    res = pd.DataFrame([screen.screen_link(by[u], by[v], km, rng, k_range)
                        for u, v, km in zip(links.up_id, links.dn_id, links.river_km)])
    links = pd.concat([links, res], axis=1)
    links["storage_ratio"] = [(by[u].get("storage_af") or np.nan) / (by[v].get("storage_af") or np.nan)
                              for u, v in zip(links.up_id, links.dn_id)]
    return s, links


def main(nid_path):
    nid = nid_mod.load(nid_path, states=list(REGIONS))
    results = {"nid_snapshot": pathlib.Path(nid_path).name}
    # implemented fully once the NID snapshot's columns are confirmed (see CHANGELOG)
    for region, vpus in REGIONS.items():
        dams = nid[nid.state.str.strip().str.title() == region]
        s, links = region_links(dams, vpus)
        s0, links0 = region_links(dams, vpus, nearest=True)
        results[region] = {"dams": int(len(dams)), "snap_quality": s.snap_quality.value_counts().to_dict(),
                           "links_domino": int(len(links)), "links_nearest": int(len(links0))}
        links.to_csv(ROOT / f"eval/results/links_{region.replace(' ', '_').lower()}.csv", index=False)
    (ROOT / "eval/results/summary.json").write_text(json.dumps(results, indent=1, default=str))
    print(json.dumps(results, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1])
