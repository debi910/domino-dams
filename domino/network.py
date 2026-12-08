"""Turn the reach-level river network into dam-to-dam links.

For every snapped dam we walk downstream along the NHDPlus main path (dn_comid) up to MAX_KM and
record each dam met on the way. Consecutive dams become FLOWS_TO links carrying the river distance,
the drainage area at both ends, mean-annual flow at the downstream dam and travel time at
mean-annual velocity (EROM). Several dams on one reach are ordered by drainage area, then id.
"""
import pandas as pd

MAX_KM = 150.0
FPS_TO_KMH = 0.0003048 * 3600


def dam_links(snapped: pd.DataFrame, network: pd.DataFrame, max_km: float = MAX_KM):
    """Dams on one reach are ordered by their position along it (pos_frac; NHDPlus lines are digitized
    in the direction of flow), and distances count only the part of each reach actually travelled."""
    net = network.set_index("comid")
    sn = snapped.dropna(subset=["comid"]).sort_values(["comid", "pos_frac"])
    dams_on = {c: list(zip(g.dam_id, g.pos_frac)) for c, g in sn.groupby("comid")}
    links, paths = [], {}
    for comid, ids in dams_on.items():
        L = float(net.loc[comid, "length_km"]) if comid in net.index and pd.notna(net.loc[comid, "length_km"]) else 0.0
        v0 = net.loc[comid, "v_ma_fps"] if comid in net.index else None
        for (a, fa), (b, fb) in zip(ids, ids[1:]):
            km = (fb - fa) * L
            h = km / (float(v0) * FPS_TO_KMH) if pd.notna(v0) and v0 and v0 > 0 else 0.0
            links.append((a, b, round(km, 3), round(h, 2), "same_reach"))
        start, f_last = ids[-1]
        km = (1 - f_last) * L
        hours = km / (float(v0) * FPS_TO_KMH) if pd.notna(v0) and v0 and v0 > 0 else 0.0
        c = comid; path = [int(comid)]
        while True:
            nxt = net.loc[c, "dn_comid"]
            if pd.isna(nxt) or km > max_km or int(nxt) not in net.index:
                break
            c = int(nxt); path.append(c)
            r = net.loc[c]
            Lc = float(r["length_km"]) if pd.notna(r["length_km"]) else 0.0
            v = r["v_ma_fps"]
            if c in dams_on:
                part = dams_on[c][0][1] * Lc
                km += part
                if pd.notna(v) and v > 0:
                    hours += part / (float(v) * FPS_TO_KMH)
                if km <= max_km:
                    links.append((start, dams_on[c][0][0], round(km, 3), round(hours, 2), "walk"))
                break
            km += Lc
            if pd.notna(v) and v > 0:
                hours += Lc / (float(v) * FPS_TO_KMH)
        paths[start] = path
    df = pd.DataFrame(links, columns=["up_id", "dn_id", "river_km", "travel_h", "how"])
    return df, paths
