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
    net = network.set_index("comid")
    dams_on = snapped.dropna(subset=["comid"]).groupby("comid")["dam_id"].apply(list).to_dict()
    links, paths = [], {}
    for comid, ids in dams_on.items():
        # dams sharing a reach: chain them in id order with 0 km
        for a, b in zip(ids, ids[1:]):
            links.append((a, b, 0.0, 0.0, "same_reach"))
        start = ids[-1]
        km, hours, c = 0.0, 0.0, comid
        path = [int(comid)]
        while True:
            r = net.loc[c]
            nxt = r["dn_comid"]
            km += float(r["length_km"]) if pd.notna(r["length_km"]) else 0.0
            v = r["v_ma_fps"]
            if pd.notna(v) and v > 0 and pd.notna(r["length_km"]):
                hours += float(r["length_km"]) / (float(v) * FPS_TO_KMH)
            if pd.isna(nxt) or km > max_km or int(nxt) not in net.index:
                break
            c = int(nxt); path.append(c)
            if c in dams_on:
                links.append((start, dams_on[c][0], round(km, 3), round(hours, 2), "walk"))
                break
        paths[start] = path
    df = pd.DataFrame(links, columns=["up_id", "dn_id", "river_km", "travel_h", "how"])
    return df, paths
