"""State outlines for the app: Census cartographic boundaries (2017, 1:10m) via the us-atlas
TopoJSON redistribution (ISC), decoded to GeoJSON with each state's app slug."""
import json, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
topo = json.load(open(ROOT / "data/boundaries/us-atlas-states-10m.json"))
sx, sy = topo["transform"]["scale"]; tx, ty = topo["transform"]["translate"]
arcs = []
for a in topo["arcs"]:
    x = y = 0; pts = []
    for dx, dy in a:
        x += dx; y += dy; pts.append([round(x * sx + tx, 4), round(y * sy + ty, 4)])
    arcs.append(pts)
def ring(ids):
    out = []
    for i in ids:
        pts = arcs[i] if i >= 0 else arcs[~i][::-1]
        out.extend(pts if not out else pts[1:])
    return out
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
feats = []
for g in topo["objects"]["states"]["geometries"]:
    polys = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"]
    feats.append({"type": "Feature", "properties": {"name": g["properties"]["name"], "slug": slug(g["properties"]["name"])},
                  "geometry": {"type": "MultiPolygon", "coordinates": [[ring(r) for r in p] for p in polys]}})
out = ROOT / "app/data/states_outline.json"
json.dump({"type": "FeatureCollection", "features": feats}, open(out, "w"), separators=(",", ":"))
print(len(feats), "states", out.stat().st_size // 1024, "KB")
