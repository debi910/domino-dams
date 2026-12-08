"""Build the full Domino graph (Michigan + South Carolina) into store/domino.rl and export the app data.

    python pipeline/build_all.py data/nid/nid_2026-12-08.csv.gz
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np, pandas as pd, geopandas as gpd
from domino import nid as nid_mod, snap as snap_mod, network, screen, store

REGIONS = {"Michigan": ["04"], "South Carolina": ["03N"]}
HAZ_RANK = {"Low": 1, "Significant": 2, "High": 3}
SC_TRUTH = "https://scstatehouse.gov/CommitteeInfo/SenateSpecialCommitteeRegardingFloodReliefEffortsInSC/October282015Meeting/DHEC%20-%20List%20of%2036%20Failed%20Dams.pdf"
MATTHEW = "https://des.sc.gov/community/disaster-preparedness-relief/hurricanes-floods/sc-flood-information/hurricane-matthew-related-updates-breached-dams"
FLORENCE = "https://scdhec.gov/hurricane-florence-breached-dams"
MIDLAND = "https://asce.org/publications-and-news/civil-engineering-source/civil-engineering-magazine/article/2022/05/michigan-dam-failures-were-foreseeable-and-preventable-report-finds"


def sc_nid_id(state_id):
    """SC DHEC ids are written D1717 in state lists and SCD01717 in the NID."""
    return "SCD0" + state_id[1:] if isinstance(state_id, str) and state_id.startswith("D") else None


def events_and_failures():
    ev = pd.DataFrame([
        {"id": "sc2015", "name": "South Carolina flood, Oct 2015", "date": "2015-10-04", "split": "tuning"},
        {"id": "matthew2016", "name": "Hurricane Matthew, SC, Oct 2016", "date": "2016-10-08", "split": "held-out"},
        {"id": "florence2018", "name": "Hurricane Florence, SC, Sep 2018", "date": "2018-09-16", "split": "held-out"},
        {"id": "midland2020", "name": "Midland dam failures, May 2020", "date": "2020-05-19", "split": "tuning"},
    ])
    t15 = pd.read_csv(ROOT / "data/truth/sc2015_failed_regulated.csv")
    t16 = pd.read_csv(ROOT / "data/truth/sc2016_matthew_breached_regulated.csv")
    rows = [{"dam_id": sc_nid_id(s), "event_id": "sc2015", "source": SC_TRUTH, "rating_at_event": h}
            for s, h in zip(t15.state_id, t15.sc_hazard)]
    rows += [{"dam_id": sc_nid_id(s), "event_id": "matthew2016", "source": MATTHEW, "rating_at_event": h}
             for s, h in zip(t16.state_id, t16.sc_hazard)]
    t18 = pd.read_csv(ROOT / "data/truth/sc2018_florence_breached_regulated.csv")
    rows += [{"dam_id": sc_nid_id(s), "event_id": "florence2018", "source": FLORENCE, "rating_at_event": h}
             for s, h in zip(t18.state_id, t18.sc_hazard)]
    rows += [{"dam_id": i, "event_id": "midland2020", "source": MIDLAND, "rating_at_event": None}
             for i in ["MI00549", "MI00550"]]
    fi = pd.DataFrame(rows).dropna(subset=["dam_id"])
    return ev, fi


def main(nid_path, store_path=ROOT / "store/domino.rl", seed=7):
    nid = nid_mod.load(nid_path, states=list(REGIONS))
    nid.loc[nid.storage_placeholder.fillna(False), "storage_af"] = np.nan  # placeholders stay missing
    nid["snapshot"] = pathlib.Path(nid_path).name
    all_s, all_links, all_reach, all_redge = [], [], [], []
    for region, vpus in REGIONS.items():
        dams = nid[nid.state.str.strip() == region].copy()
        net = pd.concat([pd.read_parquet(ROOT / f"data/nhd/{v}_network.parquet") for v in vpus], ignore_index=True)
        fl = pd.concat([gpd.read_parquet(ROOT / f"data/nhd/{v}_flowlines.parquet") for v in vpus], ignore_index=True)
        s = snap_mod.snap(dams, fl, net)
        links, paths = network.dam_links(s, net)
        by = dams.set_index("dam_id").to_dict("index")
        res = pd.DataFrame([screen.screen_link(by[u], by[d], km, screen.link_rng(u, d, seed))
                            for u, d, km in zip(links.up_id, links.dn_id, links.river_km)])
        links = pd.concat([links.reset_index(drop=True), res], axis=1)
        links["vol_ratio"] = links.release_m3 / links.surcharge_dn_m3.where(links.surcharge_dn_m3 > 0)
        pk = links.peak_check.isin(["exceeds", "within"]); vo = links.vol_check.ne("unknown")
        links["checks"] = np.select([pk & vo, pk, vo], ["both", "peak_only", "volume_only"], "none")
        # placement confidence of a link: how both dams were snapped (drainage-checked > nearest; close > far)
        sq = s.set_index("dam_id")
        def conf(i):
            q, m = sq.at[i, "snap_quality"], sq.at[i, "snap_m"]
            return 2 if q == "da_match" else (1 if q == "nearest_only" and m <= 150 else 0)
        links["placement"] = [min(conf(u), conf(d)) for u, d in zip(links.up_id, links.dn_id)]
        # two dams at the same point of a reach cannot be ordered: keep the link, mark it, never rank it
        links.loc[links.river_km < 0.01, "placement"] = -1
        keep = sorted({c for p in paths.values() for c in p})
        reach = net[net.comid.isin(keep)]
        all_s.append(s); all_links.append(links); all_reach.append(reach)
        all_redge.append(reach[reach.dn_comid.isin(keep)][["comid", "dn_comid"]])
        print(region, len(dams), "dams;", s.snap_quality.value_counts().to_dict(), ";", len(links), "links")
    s = pd.concat(all_s, ignore_index=True); links = pd.concat(all_links, ignore_index=True)
    dn = nid.rename(columns={"dam_id": "id"}).merge(
        s.rename(columns={"dam_id": "id"})[["id", "snap_quality", "snap_m", "net_da_sqkm"]], on="id", how="left")
    dn["hazard_rank"] = dn["hazard"].map(HAZ_RANK)
    dn = dn.drop(columns=["storage_placeholder"])
    ev, fi = events_and_failures()
    fi = fi[fi.dam_id.isin(dn.id)]
    import subprocess, hashlib, gzip
    run = {"id": "build", "nid_snapshot": pathlib.Path(nid_path).name,
           "nid_sha256": hashlib.sha256(gzip.open(nid_path).read()).hexdigest(),
           "river_network": "NHDPlus V2.1, VPU " + ", ".join(v for vs in REGIONS.values() for v in vs),
           "code_commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip() or None,
           "seed": seed, "atten_k_per_km": list(screen.ATTEN_K), "n_draws": screen.N_DRAWS,
           "max_link_km": network.MAX_KM, "scenario": "sunny-day (FEMA P-333)"}
    links["run_id"] = "build"
    counts = store.write(store_path, pd.concat(all_reach), pd.concat(all_redge), dn,
                         s.dropna(subset=["comid"]), links, ev, fi, run)
    links.to_csv(ROOT / "eval/results/links_all.csv", index=False)
    print(counts)


if __name__ == "__main__":
    main(sys.argv[1])
