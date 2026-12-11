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
# only what the page shows or queries (keeps the largest state file small enough to load fast)
DAM_FIELDS = ["id", "name", "state", "county", "river", "lat", "lon", "hazard", "hazard_rank", "condition",
              "release_af", "natural_lake_cap", "height_ft", "height_source", "embankment", "snap_quality", "snap_m",
              "buildings_10km", "eap"]
LINK_FIELDS = ["up_id", "dn_id", "river_km", "travel_h", "p_overwhelm", "checks", "placement",
               "peak_check", "qp_up_cms", "q_arrive_cms", "q_spill_dn_cms"]


EXACT = {"p_overwhelm", "river_km", "hazard_rank", "placement"}


def slim(d):
    out = {}
    for k, v in d.items():
        if v is None:
            continue
        if isinstance(v, float):
            if k in ("lat", "lon"):
                v = round(v, 5)
            elif k not in EXACT:  # rule inputs stay exact so the browser audit matches the store (608)
                v = round(v, 2)
        if isinstance(v, str):
            v = v.strip()
        out[k] = v
    return out


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def main(store=ROOT / "store/domino.rl", out=ROOT / "app/data"):
    db = relate.connect(str(store), read_only=True)
    proj = lambda v, f: "{" + ", ".join(f".{x}" for x in f) + "}"
    dams = [slim(r["d"]) for r in db.execute(f"MATCH (d:Dam) RETURN d {proj('d', DAM_FIELDS)} AS d")]
    links = [slim(r["f"]) for r in db.execute(f"MATCH (:Dam)-[f:FLOWS_TO]->(:Dam) RETURN f {proj('f', LINK_FIELDS)} AS f")]
    events = [r["e"] for r in db.execute("MATCH (e:Event) RETURN properties(e) AS e")]
    failed = [dict(r) for r in db.execute(
        "MATCH (d:Dam)-[x:FAILED_IN]->(e:Event) RETURN d.id AS dam_id, e.id AS event_id, x.source AS source")]
    overview = [dict(r) for r in db.execute((ROOT / "queries/tools/state_overview.cypher").read_text(), {"p": 0.5})]
    cons = (ROOT / "queries/consistency.cypher").read_text()
    under = [dict(r) for r in db.execute(cons, {"p": 0.5, "maxKm": 150})]
    blind = [dict(r) for r in db.execute((ROOT / "queries/blind_spot.cypher").read_text(), {"p": 0.5, "maxKm": 150})]
    red = [dict(r) for r in db.execute((ROOT / "queries/red_list.cypher").read_text(), {"p": 0.5, "maxKm": 150})]
    cant = [dict(r) for r in db.execute((ROOT / "queries/cant_say.cypher").read_text(), {"p": 0.5, "maxKm": 150})]
    run = [r["r"] for r in db.execute("MATCH (r:Run) RETURN properties(r) AS r")][0]
    db.close()
    dams = [d for d in dams if d.get("id")]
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
        ids = {d["id"] for d in dams if d.get("state") == st}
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
              "via_multi_hop_chain": sum(1 for u in under if u["hops"] > 1), "states": len(states),
              "tiers": {t: sum(1 for u in under if u["tier"] == t) for t in "ABC"},
              "states_with_flags": len({u["state"] for u in under}),
              "states_with_tier_a": len({u["state"] for u in under if u["tier"] == "A"}),
              "blind_spot": {"dams": len(blind), "not_required": sum(1 for b in blind if b["eap"] == "Not Required"),
                             "no_plan": sum(1 for b in blind if b["eap"] == "No"),
                             "states": len({b["state"] for b in blind}), "high_dams_reached": len({b["reaches_high_dam"] for b in blind}),
                             "buildings_below_reached": int(sum({b["reaches_high_dam"]: b["buildings_below_reached_dam"] or 0 for b in blind}.values())),
                             "tiers": {t: sum(1 for b in blind if b["tier"] == t) for t in "ABC"},
                             "red_list": {"dams": len(red), "states": len({r["state"] for r in red}),
                                          "high_dams_reached": len({r["reaches_high_dam"] for r in red}),
                                          "buildings_below_reached": int(sum({r["reaches_high_dam"]: r["buildings_below_reached_dam"] or 0 for r in red}.values())),
                                          "not_state_regulated": sum(1 for r in red if r["state_regulated"] == "No")},
                             "cant_say": {"dams": len(cant), "states": len({r["state"] for r in cant}),
                                          "high_dams_reached": len({r["reaches_high_dam"] for r in cant}),
                                          "buildings_below_reached": int(sum({r["reaches_high_dam"]: r["buildings_below_reached_dam"] or 0 for r in cant}.values()))}}}
    rn = ROOT / "eval/results/resnet.json"  # outside check, eval/PREREG_resnet.md
    if rn.exists():
        x = json.loads(rn.read_text())
        totals["resnet"] = {k: x[k] for k in ("comparable", "agree", "h1", "blind_chains_comparable", "blind_agree", "flag_chains_comparable", "flag_agree")}
    red_by = {r["dam"]: r for r in red}
    for b in blind:
        b["lat"], b["lon"] = by[b["dam"]]["lat"], by[b["dam"]]["lon"]
        b["condition"] = by[b["dam"]].get("condition"); b["red"] = b["dam"] in red_by
    import csv  # the audit result as a flat file for reviewers
    with open(ROOT / "eval/results/national_consistency.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=[k for k in under[0] if k not in ("lat", "lon")], extrasaction="ignore")
        w.writeheader(); [w.writerow({**u, "chain": json.dumps(u["chain"])}) for u in under]
    (out / "national.json").write_text(json.dumps({"totals": totals, "overview": overview, "under_rated": under, "blind_spot": blind, "run": run},
                                                  separators=(",", ":"), default=str))
    for f in [out / "dams_us.json"]:  # no longer used by the page
        f.unlink(missing_ok=True)
    old = out / "graph.json"
    if old.exists():
        old.unlink()
    print(totals)


if __name__ == "__main__":
    main()
