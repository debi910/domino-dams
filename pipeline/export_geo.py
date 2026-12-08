"""Geometry for the app's map: the real river course of every dam-to-dam link, and a national river backbone.

    python pipeline/export_geo.py <nhd_national_dir>

app/data/rivers_us.json          NHDPlus flowlines of stream order >= 7, simplified (~300 m), one feature per order
app/data/states/<slug>.paths.json  per state: [up_id, dn_id, encoded polyline] per FLOWS_TO link, following the NHDPlus reaches from the
                                   upstream dam to the dam below (partial first and last reach), simplified (~40 m); only links that pass the screen or carry a rating gap
"""
import sys, json, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
import pandas as pd, geopandas as gpd, shapely
from shapely.ops import substring, linemerge

VPUS = ["01", "02", "03N", "03S", "03W", "04", "05", "06", "07", "08", "09", "10L", "10U",
        "11", "12", "13", "14", "15", "16", "17", "18"]
NAT = ROOT / "data/national"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def rnd(coords, nd):
    return [[round(x, nd), round(y, nd)] for x, y in coords]


def encode(coords, nd=5):
    """Google polyline encoding (lat, lon order), precision 1e-nd; decoded in app/index.html."""
    out, py, px, f = [], 0, 0, 10 ** nd
    for x, y in coords:
        iy, ix = round(y * f), round(x * f)
        for v in (iy - py, ix - px):
            v = ~(v << 1) if v < 0 else v << 1
            while v >= 0x20:
                out.append(chr((0x20 | (v & 0x1f)) + 63)); v >>= 5
            out.append(chr(v + 63))
        py, px = iy, ix
    return "".join(out)


def single(g):
    if g.geom_type == "MultiLineString":
        g = linemerge(g)
    return g if g.geom_type == "LineString" else None


def main(net_dir):
    net_dir = pathlib.Path(net_dir)
    out = ROOT / "app/data"
    # national backbone
    feats = []
    parts = []
    for v in VPUS:
        n = pd.read_parquet(net_dir / f"{v}_network.parquet", columns=["comid", "stream_order", "gnis_name"])
        keep = n[n.stream_order >= 7]
        fl = gpd.read_parquet(net_dir / f"{v}_flowlines.parquet")
        fl = fl.merge(keep, on="comid")
        parts.append(fl)
    fl = pd.concat(parts, ignore_index=True)
    for o, g in fl.groupby("stream_order"):
        m = shapely.line_merge(shapely.union_all(g.geometry.simplify(0.003).to_numpy()))
        lines = list(m.geoms) if hasattr(m, "geoms") else [m]
        feats.append({"type": "Feature", "properties": {"o": int(o)},
                      "geometry": {"type": "MultiLineString", "coordinates": [rnd(l.coords, 3) for l in lines if l.length > 0]}})
    (out / "rivers_us.json").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
    print("rivers_us", sum(len(f["geometry"]["coordinates"]) for f in feats), "lines")

    # per-link river paths
    dams = pd.read_parquet(NAT / "dams.parquet", columns=["dam_id", "state", "comid", "pos_frac"]).dropna(subset=["dam_id"])
    links = pd.read_parquet(NAT / "links.parquet", columns=["up_id", "dn_id", "p_overwhelm", "gap"]).dropna(subset=["up_id", "dn_id"])
    links = links[(links.p_overwhelm >= 0.5) | links.gap.fillna(False)]  # the links a chain or a flag can draw
    reaches = pd.read_parquet(NAT / "reaches.parquet", columns=["comid", "dn_comid"])
    dn = {int(c): (int(d) if pd.notna(d) else None) for c, d in zip(reaches.comid, reaches.dn_comid)}
    pos = dams.set_index("dam_id")[["comid", "pos_frac"]].to_dict("index")
    plans = {}
    need = set()
    for u, d in zip(links.up_id, links.dn_id):
        a, b = pos.get(u), pos.get(d)
        if not a or not b or pd.isna(a["comid"]) or pd.isna(b["comid"]):
            continue
        ca, cb = int(a["comid"]), int(b["comid"])
        seq, c, ok = [], ca, False
        for _ in range(2000):
            seq.append(c)
            if c == cb:
                ok = True; break
            c = dn.get(c)
            if c is None:
                break
        if ok:
            plans[(u, d)] = (seq, float(a["pos_frac"] or 0), float(b["pos_frac"] or 0))
            need.update(seq)
    geoms = {}
    for v in VPUS:
        f = gpd.read_parquet(net_dir / f"{v}_flowlines.parquet")
        f = f[f.comid.isin(need)]
        geoms.update(zip(f.comid.astype(int), f.geometry))
    st = dams.set_index("dam_id")["state"].to_dict()
    by_state = {}
    for (u, d), (seq, fa, fb) in plans.items():
        segs = []
        for i, c in enumerate(seq):
            g = geoms.get(c)
            g = single(g) if g is not None else None
            if g is None:
                continue
            a = fa if i == 0 else 0.0
            b = fb if i == len(seq) - 1 else 1.0
            if len(seq) == 1:
                a, b = fa, fb
            if b <= a:
                continue
            s = substring(g, a, b, normalized=True) if (a, b) != (0.0, 1.0) else g
            if s.geom_type == "LineString":
                segs.extend(list(s.coords) if not segs else list(s.coords)[1:])
        if len(segs) < 2:
            continue
        line = shapely.LineString(segs).simplify(0.0004)
        f = [u, d, encode(line.coords)]
        for s in {st.get(u), st.get(d)} - {None}:
            by_state.setdefault(s, []).append(f)
    for s, fs in by_state.items():
        (out / "states" / f"{slug(s)}.paths.json").write_text(json.dumps(fs, separators=(",", ":")))
    print("paths", len(plans), "links,", len(by_state), "states")


if __name__ == "__main__":
    main(sys.argv[1])
