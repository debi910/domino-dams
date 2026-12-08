"""Count buildings along the river below every linked dam (exposure proxy), from Overture Maps open data.

    python pipeline/exposure.py <nhd_national_dir> [overture_release]

For each snapped dam that has a dam-to-dam link, the corridor is the NHDPlus river line from the dam
downstream for CORRIDOR_KM, buffered BUFFER_M on each side (EPSG:5070). Buildings are Overture Maps
`buildings/building` footprints (release given below; ODbL / CDLA-permissive per source), counted by
the centre of their bounding box. Only the bbox columns are read, directly from the public S3 bucket,
and only row groups whose bounding boxes touch a corridor.

This is a proxy, not an inundation map: it ignores valley shape, floodplain width and elevation.
It answers "how many buildings sit right beside the river below this dam", nothing more.
Output: data/national/exposure.parquet (dam_id, buildings, corridor_km).
"""
import sys, os, pathlib, json, time
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[1]
import numpy as np, pandas as pd, geopandas as gpd, shapely
from shapely.ops import substring, linemerge
import pyarrow.parquet as pq, pyarrow.fs as pfs
from pyproj import Transformer

CORRIDOR_KM = 10.0
BUFFER_M = 300.0
RELEASE = "2026-11-18.0"
VPUS = ["01", "02", "03N", "03S", "03W", "04", "05", "06", "07", "08", "09", "10L", "10U",
        "11", "12", "13", "14", "15", "16", "17", "18"]
CONUS = (-125.0, 24.0, -66.5, 49.5)
NAT = ROOT / "data/national"


def corridors(net_dir):
    dams = pd.read_parquet(NAT / "dams.parquet")
    links = pd.read_parquet(NAT / "links.parquet", columns=["up_id", "dn_id"])
    reaches = pd.read_parquet(NAT / "reaches.parquet", columns=["comid", "dn_comid", "length_km"])
    ids = set(links.up_id) | set(links.dn_id)
    d = dams[dams.dam_id.isin(ids) & dams.comid.notna()][["dam_id", "comid", "pos_frac"]]
    dn = dict(zip(reaches.comid.astype(int), reaches.dn_comid))
    L = dict(zip(reaches.comid.astype(int), reaches.length_km.fillna(0)))
    plan = []
    for dam_id, c, f in zip(d.dam_id, d.comid.astype(int), d.pos_frac.fillna(0)):
        seq, km = [(c, f, 1.0)], (1 - f) * L.get(c, 0)
        cur = c
        while km < CORRIDOR_KM:
            nxt = dn.get(cur)
            if nxt is None or pd.isna(nxt) or int(nxt) not in L:
                break
            cur = int(nxt); Lc = L[cur]
            end = min(1.0, (CORRIDOR_KM - km) / Lc) if Lc > 0 else 1.0
            seq.append((cur, 0.0, end)); km += Lc * end
        plan.append((dam_id, seq, min(km, CORRIDOR_KM)))
    need = {c for _, seq, _ in plan for c, _, _ in seq}
    geoms = {}
    for v in VPUS:
        fl = gpd.read_parquet(pathlib.Path(net_dir) / f"{v}_flowlines.parquet")
        fl = fl[fl.comid.isin(need)].to_crs(5070)
        geoms.update(zip(fl.comid.astype(int), fl.geometry))
    rows = []
    for dam_id, seq, km in plan:
        parts = []
        for c, a, b in seq:
            g = geoms.get(c)
            if g is None or g.is_empty:
                continue
            if g.geom_type == "MultiLineString":
                g = linemerge(g)
                if g.geom_type != "LineString":
                    parts.append(g); continue
            parts.append(substring(g, a, b, normalized=True) if (a, b) != (0.0, 1.0) else g)
        if parts:
            rows.append((dam_id, shapely.union_all(parts).buffer(BUFFER_M), km))
    return gpd.GeoDataFrame(rows, columns=["dam_id", "geometry", "corridor_km"], crs=5070)


def main(net_dir, release=RELEASE):
    t0 = time.time()
    cor = corridors(net_dir)
    print(len(cor), "corridors", f"{time.time() - t0:.0f}s", flush=True)
    tree = shapely.STRtree(cor.geometry.to_numpy())
    env = cor.to_crs(4326).geometry.bounds  # for row-group selection
    env_tree = shapely.STRtree(shapely.box(env.minx, env.miny, env.maxx, env.maxy))
    fs = pfs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=os.environ.get("HTTPS_PROXY"))
    base = f"overturemaps-us-west-2/release/{release}/theme=buildings/type=building/"
    files = sorted(f.path for f in fs.get_file_info(pfs.FileSelector(base)) if f.path.endswith(".parquet"))

    def groups(path):
        md = pq.ParquetFile(path, filesystem=fs).metadata
        names = [md.row_group(0).column(i).path_in_schema for i in range(md.num_columns)]
        ix = {n: names.index(f"bbox.{n}") for n in ["xmin", "xmax", "ymin", "ymax"]}
        out = []
        for g in range(md.num_row_groups):
            r = md.row_group(g); st = {n: r.column(i).statistics for n, i in ix.items()}
            if any(s is None or not s.has_min_max for s in st.values()):
                out.append((path, g)); continue
            b = shapely.box(st["xmin"].min, st["ymin"].min, st["xmax"].max, st["ymax"].max)
            if b.intersects(shapely.box(*CONUS)) and len(env_tree.query(b)):
                out.append((path, g))
        return out

    with ThreadPoolExecutor(16) as ex:
        todo = [x for gs in ex.map(groups, files) for x in gs]
    print(len(todo), "row groups touch a corridor", f"{time.time() - t0:.0f}s", flush=True)
    to5070 = Transformer.from_crs(4326, 5070, always_xy=True)
    counts = np.zeros(len(cor), dtype=np.int64); seen = 0

    def read(job):
        path, g = job
        t = pq.ParquetFile(path, filesystem=fs).read_row_group(g, columns=["bbox"]).column("bbox").combine_chunks()
        x = (t.field("xmin").to_numpy() + t.field("xmax").to_numpy()) / 2
        y = (t.field("ymin").to_numpy() + t.field("ymax").to_numpy()) / 2
        return x, y

    with ThreadPoolExecutor(16) as ex:
        for k, (x, y) in enumerate(ex.map(read, todo)):
            m = (x > CONUS[0]) & (x < CONUS[2]) & (y > CONUS[1]) & (y < CONUS[3])
            if not m.any():
                continue
            px, py = to5070.transform(x[m], y[m])
            hit = tree.query(shapely.points(px, py), predicate="intersects")[1]
            counts += np.bincount(hit, minlength=len(cor)); seen += int(m.sum())
            if k % 500 == 0:
                print(k, "/", len(todo), seen, "buildings in CONUS row groups", f"{time.time() - t0:.0f}s", flush=True)
    out = pd.DataFrame({"dam_id": cor.dam_id, "buildings": counts, "corridor_km": cor.corridor_km.round(2)})
    out.to_parquet(NAT / "exposure.parquet", index=False)
    meta = {"source": f"Overture Maps buildings, release {release}, s3://overturemaps-us-west-2",
            "corridor_km": CORRIDOR_KM, "buffer_m": BUFFER_M, "corridors": int(len(cor)),
            "row_groups_read": len(todo), "buildings_scanned": seen, "seconds": round(time.time() - t0)}
    (NAT / "exposure_meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))


if __name__ == "__main__":
    main(*sys.argv[1:])
