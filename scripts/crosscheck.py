"""Plain-Python cross-check of the headline Cypher results (no variable-length Cypher).

Reads only nodes and single links from store/domino.rl, then walks the chains in Python with the same
rules as queries/consistency.cypher, queries/blind_spot.cypher and queries/red_list.cypher:
every hop p_overwhelm >= 0.5, placement >= 1, river_km >= 0.1; at most 10 hops and 150 river km.
Prints the three counts; exits non-zero if they differ from the Cypher results.
    python scripts/crosscheck.py
"""
import sys, relate

db = relate.connect("store/domino.rl", read_only=True)
dam = {r["id"]: r for r in db.execute(
    "MATCH (d:Dam) RETURN d.id AS id, d.hazard AS hazard, d.hazard_rank AS rank, d.eap AS eap, d.condition AS cond")}
nxt = {}
for r in db.execute("MATCH (u:Dam)-[f:FLOWS_TO]->(d:Dam) WHERE f.p_overwhelm >= 0.5 AND f.placement >= 1 "
                    "AND f.river_km >= 0.1 RETURN u.id AS u, d.id AS d, f.river_km AS km"):
    nxt.setdefault(r["u"], []).append((r["d"], r["km"]))

def reached(u):  # every dam reachable from u in <= 10 screened hops and <= 150 km
    out, stack = set(), [(u, 0, 0.0, {u})]
    while stack:
        a, hops, km, seen = stack.pop()
        for b, k in nxt.get(a, []):
            if hops < 10 and km + k <= 150 and b not in seen:
                out.add(b); stack.append((b, hops + 1, km + k, seen | {b}))
    return out

flags = blind = red = 0
for u, x in dam.items():
    if x["rank"] is None or u not in nxt:
        continue
    r = reached(u)
    if any(dam[d]["rank"] is not None and dam[d]["rank"] > x["rank"] for d in r):
        flags += 1
    if x["eap"] in ("No", "Not Required") and any(dam[d]["hazard"] == "High" and dam[d]["rank"] > x["rank"] for d in r):
        blind += 1
        red += x["cond"] in ("Poor", "Unsatisfactory")
print(f"flags {flags} (Cypher 579) · blind spot {blind} (Cypher 192) · red list {red} (Cypher 27)")
sys.exit(0 if (flags, blind, red) == (579, 192, 27) else 1)
