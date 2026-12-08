"""Snap every lower-48 NID dam onto the national NHDPlus V2.1 network and screen every dam-to-dam link.

    python pipeline/fetch_nhd_all.sh raw/nhdall                       # ~3 GB from the EPA public bucket
    for each VPU: python pipeline/nhd_network.py <dir> <vpu> data/nhd_national
    python pipeline/build_national.py data/nid/nid_2026-12-08.csv.gz data/nhd_national

Writes data/national/{dams,links,reaches,reach_edges}.parquet and eval/results/national_summary.json.
Same rules as the two-state build (domino/*.py): drainage-checked snapping, position-ordered same-reach
links, 150 km cap, sunny-day screen with a per-link seed. Cross-region rivers (for example Ohio -> Mississippi)
are joined by recomputing the downstream line from NHDPlus hydrosequence numbers over all regions at once.
"""
import sys, pathlib, json, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np, pandas as pd, geopandas as gpd
from domino import nid as nid_mod, snap as snap_mod, network, screen

VPUS = ["01", "02", "03N", "03S", "03W", "04", "05", "06", "07", "08", "09", "10L", "10U",
        "11", "12", "13", "14", "15", "16", "17", "18"]
NOT_L48 = {"Alaska", "Hawaii", "Puerto Rico", "Guam", "Virgin Islands", "American Samoa",
           "Northern Mariana Islands"}
QRANK = {"da_match": 0, "nearest_only": 1, "da_mismatch": 2, "none": 3}
HAZ_RANK = {"Low": 1, "Significant": 2, "High": 3}


def national_network(net_dir):
    net = pd.concat([pd.read_parquet(pathlib.Path(net_dir) / f"{v}_network.parquet") for v in VPUS], ignore_index=True)
    dup = int(net.hydroseq.duplicated().sum())
    hs = net.drop_duplicates("hydroseq").set_index("hydroseq")["comid"]
    before = int(net.dn_comid.isna().sum())
    net["dn_comid"] = net["dn_hydroseq"].map(hs).astype("Int64")
    net = net.drop_duplicates("comid")
    return net, {"flowlines": int(len(net)), "duplicate_hydroseq": dup,
                 "outlets_within_region": before, "outlets_national": int(net.dn_comid.isna().sum())}


def snap_all(dams, net, net_dir):
    out = []
    for v in VPUS:
        t = time.time()
        fl = gpd.read_parquet(pathlib.Path(net_dir) / f"{v}_flowlines.parquet")
        x0, y0, x1, y1 = fl.total_bounds
        pad = 0.02
        sub = dams[(dams.lon.between(x0 - pad, x1 + pad)) & (dams.lat.between(y0 - pad, y1 + pad))]
        if len(sub):
            s = snap_mod.snap(sub, fl, net[net.vpu == v])
            s["vpu"] = v
            out.append(s)
        print(v, len(sub), "candidate dams", f"{time.time() - t:.0f}s", flush=True)
    s = pd.concat(out, ignore_index=True)
    s["qrank"] = s.snap_quality.map(QRANK)
    s = s.sort_values(["dam_id", "qrank", "snap_m"]).drop_duplicates("dam_id").drop(columns="qrank")
    return s


def score_links(links, dams, s, seed=7):
    by = dams.set_index("dam_id").to_dict("index")
    res = pd.DataFrame([screen.screen_link(by[u], by[d], km, screen.link_rng(u, d, seed))
                        for u, d, km in zip(links.up_id, links.dn_id, links.river_km)])
    links = pd.concat([links.reset_index(drop=True), res], axis=1)
    links["vol_ratio"] = links.release_m3 / links.surcharge_dn_m3.where(links.surcharge_dn_m3 > 0)
    pk = links.peak_check.isin(["exceeds", "within"]); vo = links.vol_check.ne("unknown")
    links["checks"] = np.select([pk & vo, pk, vo], ["both", "peak_only", "volume_only"], "none")
    sq = s.set_index("dam_id")
    conf = np.where(sq.snap_quality == "da_match", 2, np.where((sq.snap_quality == "nearest_only") & (sq.snap_m <= 150), 1, 0))
    conf = pd.Series(conf, index=sq.index)
    links["placement"] = np.minimum(links.up_id.map(conf), links.dn_id.map(conf))
    links.loc[links.river_km < 0.01, "placement"] = -1
    haz = dams.set_index("dam_id")["hazard"].map(HAZ_RANK)
    links["gap"] = links.up_id.map(haz) < links.dn_id.map(haz)
    links["state"] = links.up_id.map(dams.set_index("dam_id")["state"])
    links["dn_state"] = links.dn_id.map(dams.set_index("dam_id")["state"])
    return links


def main(nid_path, net_dir, out_dir=ROOT / "data/national", seed=7):
    out_dir = pathlib.Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    nid = nid_mod.load(nid_path)
    nid.loc[nid.storage_placeholder.fillna(False), "storage_af"] = np.nan
    n_all = len(nid)
    st = nid.state.str.strip()
    excluded = {"outside_lower_48": int(st.isin(NOT_L48).sum()), "no_coordinates": int(nid.lat.isna().sum()), "no_nid_id": int(nid.dam_id.isna().sum())}
    dams = nid[~st.isin(NOT_L48) & nid.lat.notna() & nid.lon.notna() & nid.dam_id.notna()].copy()
    dams["state"] = dams.state.str.strip()
    net, net_info = national_network(net_dir)
    print(net_info, flush=True)
    s = snap_all(dams, net, net_dir)
    links, paths = network.dam_links(s, net)
    print(len(links), "links", flush=True)
    links = score_links(links, dams, s, seed)
    keep = sorted({c for p in paths.values() for c in p})
    reaches = net[net.comid.isin(keep)]
    redges = reaches[reaches.dn_comid.isin(keep)][["comid", "dn_comid"]]
    dams.merge(s, on="dam_id", how="left").drop(columns=["storage_placeholder"]).to_parquet(out_dir / "dams.parquet", index=False)
    links.to_parquet(out_dir / "links.parquet", index=False)
    reaches.to_parquet(out_dir / "reaches.parquet", index=False)
    redges.to_parquet(out_dir / "reach_edges.parquet", index=False)
    q = s.snap_quality.value_counts().to_dict()
    flagged = links.gap & (links.p_overwhelm >= 0.5)
    confident = flagged & (links.placement >= 1)
    per_state = {}
    for stt, g in links.groupby("state"):
        f = flagged[g.index]
        per_state[stt] = {"links": int(len(g)), "rating_gaps": int(g.gap.sum()), "flagged": int(f.sum()),
                          "flagged_both_checks": int((f & g.checks.eq("both")).sum()),
                          "flagged_confident_placement": int(confident[g.index].sum())}
    summary = {"nid_rows": n_all, "excluded": excluded, "dams_lower48": int(len(dams)), "network": net_info,
               "snap_quality": {k: int(v) for k, v in q.items()}, "links": int(len(links)),
               "links_cross_state": int((links.state != links.dn_state).sum()),
               "rating_gaps": int(links.gap.sum()), "flagged": int(flagged.sum()),
               "flagged_both_checks": int((flagged & links.checks.eq("both")).sum()),
               "flagged_confident_placement": int(confident.sum()),
               "reaches_on_paths": int(len(reaches)), "per_state": per_state}
    (ROOT / "eval/results/national_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != "per_state"}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
