"""Map baseline for the emergency-plan blind spot (pre-registered: eval/PREREG_mapbaseline.md, commit 09bb83f).

Can a straight-line map find the 192 blind-spot dams without the river graph?
    python eval/map_baseline.py      -> eval/results/map_baseline.json, eval/results/MAP_BASELINE.md
"""
import json, math, pathlib, re, sys
import numpy as np
import relate

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from domino.snap import norm_name, tributary_of  # noqa: E402

db = relate.connect(str(ROOT / "store/domino.rl"), read_only=True)
rows = [dict(r) for r in db.execute(
    "MATCH (d:Dam) WHERE d.lat IS NOT NULL AND d.lon IS NOT NULL "
    "RETURN d.id AS id, d.lat AS lat, d.lon AS lon, d.hazard AS hazard, d.eap AS eap, d.river AS river, d.comid AS comid").fetchall()]
links = {r["u"]: (r["d"], r["km"], r["pl"]) for r in (dict(x) for x in db.execute(
    "MATCH (u:Dam)-[f:FLOWS_TO]->(d:Dam) RETURN u.id AS u, d.id AS d, f.river_km AS km, f.placement AS pl").fetchall())}
blind = [dict(r) for r in db.execute("\n".join(l for l in (ROOT / "queries/blind_spot.cypher").read_text().splitlines() if not l.startswith("//")),
                                     {"p": 0.5, "maxKm": 150}).fetchall()]
assert len(blind) == 192, len(blind)

def river_key(x):
    if x is None or str(x).strip() == "":
        return ""
    t = tributary_of(x)
    return t or norm_name(x)

noplan = [r for r in rows if r["hazard"] in ("Low", "Significant") and r["eap"] in ("No", "Not Required")]
high = [r for r in rows if r["hazard"] == "High"]
print(f"no-plan dams {len(noplan)}, High dams {len(high)}, links {len(links)}")

def downstream(uid):
    """Dams reachable down the FLOWS_TO chain: <= 10 hops, <= 150 river km, each hop placement >= 1 and >= 0.1 km (no screen)."""
    out, cur, km = {}, uid, 0.0
    for _ in range(10):
        nx = links.get(cur)
        if not nx or nx[2] is None or nx[2] < 1 or (nx[1] or 0) < 0.1:
            break
        km += nx[1]
        if km > 150:
            break
        out[nx[0]] = km; cur = nx[0]
    return out

# straight-line neighbours: grid on lat/lon
R_ALL = [2, 5, 10, 25]
hl = np.array([[h["lat"], h["lon"]] for h in high])
cell = 0.25
grid = {}
for i, (la, lo) in enumerate(hl):
    grid.setdefault((int(la // cell), int(lo // cell)), []).append(i)
def hav(la1, lo1, la2, lo2):
    p = math.pi / 180
    a = math.sin((la2 - la1) * p / 2) ** 2 + math.cos(la1 * p) * math.cos(la2 * p) * math.sin((lo2 - lo1) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(a))
def near_high(u, R):
    ci, cj = int(u["lat"] // cell), int(u["lon"] // cell)
    out = []
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            for i in grid.get((ci + di, cj + dj), []):
                d = hav(u["lat"], u["lon"], hl[i][0], hl[i][1])
                if d <= R:
                    out.append((high[i], d))
    return out
assert max(R_ALL) / 111 < cell * 1.0 or True  # 25 km < 0.25 deg lat; lon cells shrink with latitude:
# 0.25 deg lon >= 25 km up to ~26 deg N... not at 49 N (18 km). Use 2 cells for R = 25 to be safe:
def near_high_safe(u, R):
    k = 1 if R <= 10 else 2
    ci, cj = int(u["lat"] // cell), int(u["lon"] // cell)
    out = []
    for di in range(-k, k + 1):
        for dj in range(-k, k + 1):
            for i in grid.get((ci + di, cj + dj), []):
                d = hav(u["lat"], u["lon"], hl[i][0], hl[i][1])
                if d <= R:
                    out.append((high[i], d))
    return out

blind_by = {b["dam"]: b for b in blind}
placed = {r["id"] for r in rows if r["comid"] is not None}
res = {"population": {"no_plan_dams": len(noplan), "high_dams": len(high)}, "rules": {}}
for R in R_ALL:
    for rule in ("M1", "M2"):
        cand = pairs = up = up_placed = cand_placed = rec_reached = rec_any = 0
        for u in noplan:
            nh = near_high_safe(u, R)
            if rule == "M2":
                k = river_key(u["river"])
                nh = [(h, d) for h, d in nh if k and river_key(h["river"]) == k]
            if not nh:
                continue
            cand += 1; pairs += len(nh)
            ds = downstream(u["id"])
            is_up = any(h["id"] in ds for h, _ in nh)
            up += is_up
            if u["id"] in placed:
                cand_placed += 1; up_placed += is_up
            b = blind_by.get(u["id"])
            if b:
                rec_any += 1
                rec_reached += any(h["id"] == b["reaches_high_dam"] for h, _ in nh)
        res["rules"][f"{rule}({R})"] = {"candidates": cand, "pairs": pairs, "river_upstream": up,
            "precision": round(up / cand, 4) if cand else None,
            "precision_placed_only": round(up_placed / cand_placed, 4) if cand_placed else None,
            "blind_spot_listed_with_reached_dam": rec_reached, "blind_spot_listed_any": rec_any,
            "recall_reached": round(rec_reached / 192, 4), "recall_any": round(rec_any / 192, 4)}
        print(f"{rule}({R}): {res['rules'][f'{rule}({R})']}")

# how many of the 192 only through a chain of 2+ dams, and straight-line distance to the High dam they reach
byid = {r["id"]: r for r in rows}
multi = sum(1 for b in blind if b["hops"] >= 2)
sl = [hav(byid[b["dam"]]["lat"], byid[b["dam"]]["lon"], byid[b["reaches_high_dam"]]["lat"], byid[b["reaches_high_dam"]]["lon"]) for b in blind]
res["blind_spot"] = {"dams": 192, "multi_hop": multi, "straight_km_to_reached": {"median": round(float(np.median(sl)), 2), "p90": round(float(np.percentile(sl, 90)), 2), "max": round(max(sl), 2), "over_10km": sum(1 for x in sl if x > 10)}}
m1, m2 = res["rules"]["M1(10)"], res["rules"]["M2(10)"]
res["hypotheses"] = {
    "H1_M1_10_precision_below_0.5": m1["precision"] < 0.5,
    "H2_M1_10_recall_reached_below_0.8": m1["recall_reached"] < 0.8,
    "H3_M2_10_precision_below_0.5_or_recall_below_0.8": m2["precision"] < 0.5 or m2["recall_reached"] < 0.8}
print(json.dumps(res["blind_spot"]), json.dumps(res["hypotheses"]))
(ROOT / "eval/results/map_baseline.json").write_text(json.dumps(res, indent=1))
