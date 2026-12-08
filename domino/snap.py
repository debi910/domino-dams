"""Snap dams onto the NHDPlus river network, checking drainage area.

Nearest-line snapping puts many dams on the wrong line (a tributary, or the reach just below a confluence),
which silently breaks dam-to-dam paths. We instead score every flowline within SEARCH_M of the dam by
  |log(network drainage / NID drainage)| + distance / DIST_SCALE_M
and keep the best. The result records how the snap was made, so weak snaps stay visible:
  da_match     NID drainage area given and network drainage within a factor of DA_TOL
  da_mismatch  NID drainage area given but no candidate within DA_TOL (nearest used, flagged)
  nearest_only NID has no drainage area; nearest flowline used
  none         no flowline within SEARCH_M
"""
import numpy as np
import pandas as pd
import geopandas as gpd

SEARCH_M = 1500.0
DIST_SCALE_M = 1000.0
DA_TOL = 2.0
SQMI_TO_SQKM = 2.589988


def snap(dams: pd.DataFrame, flowlines: gpd.GeoDataFrame, network: pd.DataFrame) -> pd.DataFrame:
    """dams: columns dam_id, lat, lon, da_sqmi (nullable). Returns dam_id, comid, snap_m, snap_quality, net_da_sqkm."""
    fl = flowlines.to_crs(5070).merge(network[["comid", "totda_sqkm"]], on="comid", how="left")
    pts = gpd.GeoSeries(gpd.points_from_xy(dams["lon"], dams["lat"]), crs=4326).to_crs(5070)
    tree = fl.sindex
    out = []
    for i, (dam_id, da) in enumerate(zip(dams["dam_id"], dams["da_sqmi"])):
        p = pts.iloc[i]
        if p is None or p.is_empty or not np.isfinite(p.x):
            out.append((dam_id, pd.NA, np.nan, "none", np.nan, np.nan)); continue
        idx = tree.query(p.buffer(SEARCH_M), predicate="intersects")
        if len(idx) == 0:
            out.append((dam_id, pd.NA, np.nan, "none", np.nan, np.nan)); continue
        c = fl.iloc[idx]
        d = c.distance(p).to_numpy()
        net_da = c["totda_sqkm"].to_numpy(dtype=float)
        if pd.notna(da) and da > 0:
            ratio = np.abs(np.log(np.clip(net_da, 1e-6, None) / (da * SQMI_TO_SQKM)))
            score = ratio + d / DIST_SCALE_M
            j = int(np.nanargmin(score))
            quality = "da_match" if ratio[j] <= np.log(DA_TOL) else None
            if quality is None:
                j = int(np.argmin(d)); quality = "da_mismatch"
        else:
            j = int(np.argmin(d)); quality = "nearest_only"
        line = c.geometry.iloc[j]
        frac = float(line.project(p, normalized=True)) if line.length > 0 else 0.0  # NHDPlus lines run downstream
        out.append((dam_id, int(c["comid"].iloc[j]), float(d[j]), quality, float(net_da[j]), frac))
    res = pd.DataFrame(out, columns=["dam_id", "comid", "snap_m", "snap_quality", "net_da_sqkm", "pos_frac"])
    res["comid"] = res["comid"].astype("Int64")
    return res
