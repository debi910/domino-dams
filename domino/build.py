"""End-to-end build for one region: snap dams, link them, run the screen, write the Relate store."""
import numpy as np
import pandas as pd
import geopandas as gpd
from . import snap as snap_mod, network, screen, store

HAZ_RANK = {"Low": 1, "Significant": 2, "High": 3}


def build(dams: pd.DataFrame, vpus, data_dir, store_path, seed=7, k_range=screen.ATTEN_K, events=None, failed_in=None):
    nets = [pd.read_parquet(f"{data_dir}/nhd/{v}_network.parquet") for v in vpus]
    fls = [gpd.read_parquet(f"{data_dir}/nhd/{v}_flowlines.parquet") for v in vpus]
    net = pd.concat(nets, ignore_index=True)
    fl = pd.concat(fls, ignore_index=True)
    s = snap_mod.snap(dams, fl, net)
    links, paths = network.dam_links(s, net)
    rng = np.random.default_rng(seed)
    by_id = dams.set_index("dam_id").to_dict("index")
    res = [screen.screen_link(by_id[u], by_id[d], km, rng, k_range) for u, d, km in
           zip(links.up_id, links.dn_id, links.river_km)]
    links = pd.concat([links, pd.DataFrame(res)], axis=1)
    keep = sorted({c for p in paths.values() for c in p})
    reaches = net[net.comid.isin(keep)]
    redges = reaches[reaches.dn_comid.isin(keep)][["comid", "dn_comid"]]
    dnodes = dams.rename(columns={"dam_id": "id"}).merge(
        s.rename(columns={"dam_id": "id"})[["id", "snap_quality", "snap_m"]], on="id", how="left")
    dnodes["hazard_rank"] = dnodes.get("hazard", pd.Series(dtype=object)).map(HAZ_RANK)
    counts = store.write(store_path, reaches, redges, dnodes, s.dropna(subset=["comid"]), links, events, failed_in)
    return s, links, counts
