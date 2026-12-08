"""Export the Relate store for the browser app.

    python pipeline/export_app.py

app/data/national.json   per-state overview + every under-rated dam found by queries/consistency.cypher
app/data/states/<slug>.json   one state's dams (plus the out-of-state dams its links touch), their links,
                              events and documented failures; the page loads one state into Relate-WASM and
                              runs the same Cypher there as the MCP tools run on the store.
"""
import json, pathlib, re
import relate

ROOT = pathlib.Path(__file__).resolve().parents[1]
DAM_FIELDS = ["id", "name", "state", "county", "river", "lat", "lon", "hazard", "hazard_rank", "condition",
              "storage_af", "normal_storage_af", "max_storage_af", "release_af", "natural_lake_cap", "flood_room_af",
              "flood_room_note", "height_ft", "height_source", "embankment", "primary_type", "max_discharge_cfs",
              "snap_quality", "snap_m", "buildings_10km", "year_completed", "eap"]
LINK_FIELDS = ["up_id", "dn_id", "river_km", "travel_h", "how", "p_overwhelm", "p_volume_v2", "checks", "placement",
               "vol_check", "peak_check", "vol_ratio", "qp_up_cms", "q_arrive_cms", "q_spill_dn_cms"]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def main(store=ROOT / "store/domino.rl", out=ROOT / "app/data"):
    db = relate.connect(str(store), read_only=True)
    proj = lambda v, f: "{" + ", ".join(f".{x}" for x in f) + "}"
    dams = [r["d"] for r in db.execute(f"MATCH (d:Dam) RETURN d {proj('d', DAM_FIELDS)} AS d")]
    links = [r["f"] for r in db.execute(f"MATCH (:Dam)-[f:FLOWS_TO]->(:Dam) RETURN f {proj('f', LINK_FIELDS)} AS f")]
    events = [r["e"] for r in db.execute("MATCH (e:Event) RETURN properties(e) AS e")]
    failed = [dict(r) for r in db.execute(
        "MATCH (d:Dam)-[x:FAILED_IN]->(e:Event) RETURN d.id AS dam_id, e.id AS event_id, x.source AS source")]
    overview = [dict(r) for r in db.execute((ROOT / "queries/tools/state_overview.cypher").read_text(), {"p": 0.5})]
    cons = (ROOT / "queries/consistency.cypher").read_text()
    under = [dict(r) for r in db.execute(cons, {"p": 0.5, "maxKm": 150})]
    run = [r["r"] for r in db.execute("MATCH (r:Run) RETURN properties(r) AS r")][0]
    db.close()
    by = {d["id"]: d for d in dams}
    for u in under:
        u["lat"], u["lon"] = by[u["dam"]]["lat"], by[u["dam"]]["lon"]
    per = {}
    for u in under:
        per.setdefault(u["state"], 0); per[u["state"]] += 1
    for o in overview:
        o["under_rated_transitive"] = per.get(o["state"], 0); o["slug"] = slug(o["state"] or "")
    (out / "states").mkdir(parents=True, exist_ok=True)
    states = sorted({d["state"] for d in dams if d.get("state")})
    for st in states:
        ids = {d["id"] for d in dams if d["state"] == st}
        ls = [l for l in links if l["up_id"] in ids or l["dn_id"] in ids]
        # follow chains across the border: add links of out-of-state dams reached within 10 hops
        frontier = {l["dn_id"] for l in ls} - ids
        nxt = {}
        for l in links:
            nxt.setdefault(l["up_id"], []).append(l)
        seen = set(ids)
        for _ in range(10):
            new = set()
            for i in frontier - seen:
                seen.add(i)
                for l in nxt.get(i, []):
                    ls.append(l); new.add(l["dn_id"])
            frontier = new
            if not frontier:
                break
        keep = ids | {l["up_id"] for l in ls} | {l["dn_id"] for l in ls}
        fi = [f for f in failed if f["dam_id"] in keep]
        (out / "states" / f"{slug(st)}.json").write_text(json.dumps(
            {"state": st, "dams": [by[i] for i in keep if i in by], "links": list({(l["up_id"], l["dn_id"]): l for l in ls}.values()),
             "events": events, "failed_in": fi}, separators=(",", ":"), default=str))
    totals = {"dams": len(dams), "links": len(links), "under_rated_transitive": len(under),
              "via_multi_hop_chain": sum(1 for u in under if u["hops"] > 1), "states": len(states)}
    (out / "national.json").write_text(json.dumps({"totals": totals, "overview": overview, "under_rated": under, "run": run},
                                                  separators=(",", ":"), default=str))
    hz = {"High": 3, "Significant": 2, "Low": 1}
    (out / "dams_us.json").write_text(json.dumps([[round(d["lon"], 3), round(d["lat"], 3), hz.get(d["hazard"], 0)]
                                                  for d in dams if d.get("lat") is not None], separators=(",", ":")))
    old = out / "graph.json"
    if old.exists():
        old.unlink()
    print(totals)


if __name__ == "__main__":
    main()
