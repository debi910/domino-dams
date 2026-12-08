"""Evaluation: Domino vs simple methods, on documented dam failures.

    python eval/run_eval.py data/nid/nid_2026-12-08.csv.gz

Fixed before scoring: event splits (SC 2015 = development; Hurricanes Matthew 2016 + Florence 2018 = held-out),
the screen's parameters (domino/screen.py; nothing is fitted), and the metrics below.
Caveat: dams near each other share rainfall, so co-failure in one storm partly measures shared rain.

1. Path accuracy on documented chains: are the documented consecutive pairs linked in the graph?
   Domino (drainage-checked snapping) vs Y2-path (nearest-line snapping on the same network).
2. Cascade discrimination: over links whose upstream dam failed in an event, does the score rank the links
   whose downstream dam also failed above those whose downstream dam held? AUC with n.
   Domino p_overwhelm vs Y2 (upstream/downstream storage ratio) vs Y0 (shorter river distance).
   Both dams failing in one storm is the observable proxy for a cascade; it is not proof of one.
3. Audit counts per state.
"""
import sys, pathlib, json
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "pipeline"))
import numpy as np, pandas as pd, geopandas as gpd
from domino import nid as nid_mod, snap as snap_mod, network
from build_all import REGIONS, events_and_failures

CHAINS = [("MI00547", "MI00548"), ("MI00548", "MI00549"), ("MI00549", "MI00550"),
          ("SCD01717", "SCD00959"), ("SCD00959", "SCD00958"), ("SCD00029", "SCD00028")]


def auc(scores, labels):
    s = pd.Series(scores, dtype=float).reset_index(drop=True); y = pd.Series(labels, dtype=bool).reset_index(drop=True)
    m = s.notna(); s, y = s[m], y[m]
    pos, neg = s[y].to_numpy(), s[~y].to_numpy()
    if len(pos) == 0 or len(neg) == 0:
        return {"auc": None, "n_pos": int(len(pos)), "n_neg": int(len(neg))}
    wins = sum((p > neg).sum() + 0.5 * (p == neg).sum() for p in pos)
    return {"auc": round(float(wins / (len(pos) * len(neg))), 3), "n_pos": int(len(pos)), "n_neg": int(len(neg))}


def nearest_links(nid):
    out = []
    for region, vpus in REGIONS.items():
        dams = nid[nid.state.str.strip() == region].copy(); dams["da_sqmi"] = None
        net = pd.concat([pd.read_parquet(ROOT / f"data/nhd/{v}_network.parquet") for v in vpus], ignore_index=True)
        fl = pd.concat([gpd.read_parquet(ROOT / f"data/nhd/{v}_flowlines.parquet") for v in vpus], ignore_index=True)
        out.append(network.dam_links(snap_mod.snap(dams, fl, net), net)[0])
    return pd.concat(out, ignore_index=True)


def main(nid_path):
    nid = nid_mod.load(nid_path, states=list(REGIONS))
    links = pd.read_csv(ROOT / "eval/results/links_all.csv")
    st = nid.set_index("dam_id")["storage_af"]
    links["storage_ratio"] = links.up_id.map(st) / links.dn_id.map(st)
    links["neg_km"] = -links.river_km
    pairs = set(zip(links.up_id, links.dn_id))
    near = nearest_links(nid); near_pairs = set(zip(near.up_id, near.dn_id))
    res = {"nid_snapshot": pathlib.Path(nid_path).name,
           "path_accuracy": {"domino": f"{sum(p in pairs for p in CHAINS)}/{len(CHAINS)}",
                             "nearest_snapping": f"{sum(p in near_pairs for p in CHAINS)}/{len(CHAINS)}",
                             "missed_by_nearest": [f"{a}->{b}" for a, b in CHAINS if (a, b) not in near_pairs]}}
    _, fi = events_and_failures()
    for ev in ["sc2015", "matthew2016", "florence2018", "heldout_combined"]:
        ids = ["matthew2016", "florence2018"] if ev == "heldout_combined" else [ev]
        failed_by = {e: set(fi[fi.event_id == e].dam_id) for e in ids}
        failed = set().union(*failed_by.values())
        sub = pd.concat([links[links.up_id.isin(f)].assign(event=e, dn_failed=links.dn_id.isin(f)) for e, f in failed_by.items()])
        y = sub.dn_failed
        res[ev] = {"links_with_failed_upstream": int(len(sub)), "downstream_also_failed": int(y.sum()),
                   "domino_p_overwhelm": auc(sub.p_overwhelm, y), "domino_v2_volume_attenuated": auc(sub.p_volume_v2, y), "Y2_storage_ratio": auc(sub.storage_ratio, y),
                   "Y0_shorter_distance": auc(sub.neg_km, y)}
        sub.to_csv(ROOT / f"eval/results/{ev}_links.csv", index=False)
    haz = nid.set_index("dam_id")["hazard"].map({"Low": 1, "Significant": 2, "High": 3})
    links["gap"] = links.up_id.map(haz) < links.dn_id.map(haz)
    links["state"] = links.up_id.map(nid.set_index("dam_id")["state"])
    both = links.vol_check.ne("unknown") & links.peak_check.isin(["exceeds", "within"])
    res["audit"] = {s: {"links": int(len(g)), "rating_gaps": int(g.gap.sum()),
                        "gaps_p>=0.5": int((g.gap & (g.p_overwhelm >= 0.5)).sum()),
                        "gaps_p>=0.5_both_checks": int((g.gap & (g.p_overwhelm >= 0.5) & both[g.index]).sum()),
                        "gaps_p>=0.5_volume_only": int((g.gap & (g.p_overwhelm >= 0.5) & ~both[g.index]).sum())}
                    for s, g in links.groupby("state")}
    (ROOT / "eval/results/summary.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
