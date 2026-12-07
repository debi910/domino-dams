"""Export the Relate store to app/data/graph.json for the browser app.

The browser loads this into Relate-WASM (in-memory) and runs the same Cypher there, so the web
app and the MCP server answer from the same graph. Reaches are exported only for paths between
dams in a FLOWS_TO link, to keep the page light.
"""
import json, pathlib, sys
import relate

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main(store=ROOT / "store/domino.rl", out=ROOT / "app/data/graph.json"):
    db = relate.connect(str(store), read_only=True)
    dams = [r["d"] for r in db.execute("MATCH (d:Dam) RETURN properties(d) AS d")]
    links = [r["f"] for r in db.execute("MATCH (:Dam)-[f:FLOWS_TO]->(:Dam) RETURN properties(f) AS f")]
    events = [r["e"] for r in db.execute("MATCH (e:Event) RETURN properties(e) AS e")]
    failed = [dict(r) for r in db.execute(
        "MATCH (d:Dam)-[x:FAILED_IN]->(e:Event) RETURN d.id AS dam_id, e.id AS event_id, x.source AS source")]
    db.close()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"dams": dams, "links": links, "events": events, "failed_in": failed},
                              separators=(",", ":"), default=str))
    print(out, len(dams), "dams", len(links), "links")


if __name__ == "__main__":
    main(*map(pathlib.Path, sys.argv[1:3])) if len(sys.argv) > 2 else main()
