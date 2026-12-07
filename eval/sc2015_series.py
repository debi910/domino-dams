"""How many of the regulated dams that failed in the Oct 2015 South Carolina flood sit in series with another failed dam?

Uses only the DHEC failed-dam list (coordinates, SC hazard class) and the NHDPlus network; no NID needed.
Co-failure in one storm does not prove a cascade: this counts series pairs, it does not assign cause.
SC classes: C1 = High, C2 = Significant, C3 = Low.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pandas as pd, geopandas as gpd
from domino.snap import snap
from domino.network import dam_links

ROOT = pathlib.Path(__file__).resolve().parents[1]
RANK = {"C1": 3, "C2": 2, "C3": 1}

t = pd.read_csv(ROOT / "data/truth/sc2015_failed_regulated.csv")
t["dam_id"] = t["state_id"].fillna("SEMMES_FED")
t["da_sqmi"] = None
net = pd.read_parquet(ROOT / "data/nhd/03N_network.parquet")
fl = gpd.read_parquet(ROOT / "data/nhd/03N_flowlines.parquet")
s = snap(t, fl, net)
links, _ = dam_links(s, net)
h = dict(zip(t.dam_id, t.sc_hazard)); nm = dict(zip(t.dam_id, t.name))
links["up_name"] = links.up_id.map(nm); links["dn_name"] = links.dn_id.map(nm)
links["up_class"] = links.up_id.map(h); links["dn_class"] = links.dn_id.map(h)
links["up_rated_below_dn"] = links.up_class.map(RANK) < links.dn_class.map(RANK)
in_series = set(links.up_id) | set(links.dn_id)
out = ROOT / "eval/results/sc2015_failed_series_pairs.csv"
links.to_csv(out, index=False)
print(f"failed regulated dams: {len(t)}; snapped: {s.comid.notna().sum()} (median offset {s.snap_m.median():.0f} m)")
print(f"failed-to-failed series links within 150 km: {len(links)}; dams in such a link: {len(in_series)}")
print(f"links where the upstream dam is rated below the downstream dam: {int(links.up_rated_below_dn.sum())}")
print(links[["up_name", "up_class", "dn_name", "dn_class", "river_km"]].to_string(index=False))
