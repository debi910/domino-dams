"""Write the national Domino graph (from pipeline/build_national.py) into a Relate store.

    python pipeline/build_store.py data/nid/nid_2026-12-08.csv.gz [store/domino.rl] [--reaches all|study]

Every snapped lower-48 NID dam, every dam-to-dam FLOWS_TO link, and (default) every NHDPlus reach on a
dam's downstream path (~564k Reach nodes, DOWNSTREAM, SITS_ON), so Cypher can re-derive and check every
link from the river network. The compacted store is ~65 MB. --reaches study keeps reach detail for
Michigan and South Carolina only.
"""
import sys, pathlib, json, hashlib, gzip, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "pipeline"))
import pandas as pd
from domino import store, screen, network
from build_all import events_and_failures, HAZ_RANK

STUDY = ["Michigan", "South Carolina"]
NAT = ROOT / "data/national"


def main(nid_path, store_path=ROOT / "store/domino.rl", reaches_mode="all", seed=7):
    dams = pd.read_parquet(NAT / "dams.parquet").dropna(subset=["dam_id"])  # one NID row has no NID ID
    links = pd.read_parquet(NAT / "links.parquet").dropna(subset=["up_id", "dn_id"])
    reaches = pd.read_parquet(NAT / "reaches.parquet")
    snapped = dams.dropna(subset=["comid"])[["dam_id", "comid", "snap_m", "snap_quality", "pos_frac"]].copy()
    snapped["comid"] = snapped.comid.astype("int64")
    if reaches_mode == "study":
        ids = set(dams.loc[dams.state.isin(STUDY), "dam_id"])
        net = reaches.set_index("comid")["dn_comid"].to_dict()
        keep = set()
        for c in snapped[snapped.dam_id.isin(ids)].comid:  # the downstream path of every study-state dam
            km, c = 0.0, int(c)
            while c is not None and c in net and c not in keep:
                keep.add(c)
                c = net[c]; c = int(c) if pd.notna(c) else None
        reaches = reaches[reaches.comid.isin(keep)]
        snapped = snapped[snapped.comid.isin(keep)]
    redges = reaches[reaches.dn_comid.isin(set(reaches.comid))][["comid", "dn_comid"]]
    dn = dams.rename(columns={"dam_id": "id"})
    dn["hazard_rank"] = dn["hazard"].map(HAZ_RANK)
    exp = NAT / "exposure.parquet"  # pipeline/exposure.py: Overture buildings within 300 m of the 10 km below each dam
    if exp.exists():
        e = pd.read_parquet(exp).rename(columns={"dam_id": "id", "buildings": "buildings_10km", "corridor_km": "exposure_corridor_km"})
        dn = dn.merge(e, on="id", how="left")
    ev, fi = events_and_failures()
    fi = fi[fi.dam_id.isin(dn.id)]
    links = links.drop(columns=["dn_state"]).rename(columns={"state": "up_state"})
    links["run_id"] = "build"
    run = {"id": "build", "nid_snapshot": pathlib.Path(nid_path).name,
           "nid_sha256": hashlib.sha256(gzip.open(nid_path).read()).hexdigest(),
           "river_network": "NHDPlus V2.1, all 21 lower-48 VPUs; reach detail: " + (", ".join(STUDY) if reaches_mode == "study" else "all"),
           "code_commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip() or None,
           "seed": seed, "atten_k_per_km": list(screen.ATTEN_K), "n_draws": screen.N_DRAWS,
           "max_link_km": network.MAX_KM, "scenario": "sunny-day (FEMA P-333)"}
    tmp = pathlib.Path(str(store_path) + ".build.rl")
    tmp.unlink(missing_ok=True)
    counts = store.write(tmp, reaches, redges, dn, snapped, links, ev, fi, run)
    # relate clone writes a compact copy (the bundle written by many batched transactions is ~3x larger)
    pathlib.Path(store_path).unlink(missing_ok=True)
    subprocess.run(["relate", "clone", str(tmp), str(store_path)], check=True, capture_output=True)
    tmp.unlink()
    print(json.dumps(counts))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    mode = "study" if "--reaches" in sys.argv and sys.argv[sys.argv.index("--reaches") + 1] == "study" else "all"
    args = [a for a in args if a not in ("all", "study")]
    main(args[0], *(args[1:2] or [ROOT / "store/domino.rl"]), reaches_mode=mode)
