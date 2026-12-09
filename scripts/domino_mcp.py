"""Domino MCP server: fixed, read-only Cypher tools over the Relate store (stdio, JSON-RPC 2.0, no extra deps).

    python scripts/domino_mcp.py            # register in .mcp.json as "domino-tools"

Why a second server next to `relate serve --mcp`: an agent with only read_cypher writes its own Cypher and can
get a domino chain subtly wrong (forgetting the 150 km cap or the placement rule). These tools run the exact
queries in queries/tools/*.cypher, so every answer uses the same rules as the audit, and every result carries
the Cypher it ran and the build provenance. Code computes; the agent explains.
Tools: find_dam, what_if, worst_chains, blind_spot, red_list, explain_dam, state_overview, read_cypher (escape hatch, read-only).
"""
import json, pathlib, sys
import relate

ROOT = pathlib.Path(__file__).resolve().parents[1]
Q = {p.stem: "\n".join(l for l in p.read_text().splitlines() if not l.lstrip().startswith("//"))
     for p in (ROOT / "queries/tools").glob("*.cypher")}
Q["red_list"] = "\n".join(l for l in (ROOT / "queries/red_list.cypher").read_text().splitlines() if not l.lstrip().startswith("//"))
Q["find_dam"] = ("MATCH (d:Dam) WHERE toLower(d.name) CONTAINS toLower($name) AND ($state IS NULL OR d.state = $state) "
                 "RETURN d.id AS id, d.name AS name, d.state AS state, d.county AS county, d.hazard AS hazard, "
                 "d.river AS river ORDER BY d.state, d.name LIMIT 25")
P = {"type": "number", "description": "Minimum p_overwhelm for a hop to count (default 0.5)."}
TOOLS = [
    {"name": "find_dam", "description": "Find NID dams by (part of) name, optionally in one state. Returns NID ids.",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}, "state": {"type": "string", "description": "Full state name, e.g. Michigan"}}, "required": ["name"]}},
    {"name": "what_if", "description": "If this dam failed on a sunny day, which dams downstream could fail in a chain (each hop screened), how far, their NID hazard, and buildings beside the river below each.",
     "inputSchema": {"type": "object", "properties": {"dam_id": {"type": "string"}, "p": P}, "required": ["dam_id"]}},
    {"name": "worst_chains", "description": "Dams in a state rated below a dam their failure chain reaches (FEMA P-333 domino rule, transitive), strongest evidence tier first (A/B/C), then by buildings below the dam reached.",
     "inputSchema": {"type": "object", "properties": {"state": {"type": "string"}, "limit": {"type": "integer"}, "p": P}, "required": ["state"]}},
    {"name": "blind_spot", "description": "Emergency-plan blind spot in a state: Low or Significant dams with no Emergency Action Plan in NID ('No' or 'Not Required') whose screened failure chain reaches a High-hazard dam. FEMA P-2181 fact sheet 2.3 says High and Significant hazard dams should have an EAP.",
     "inputSchema": {"type": "object", "properties": {"state": {"type": "string"}, "limit": {"type": "integer"}, "p": P}, "required": ["state"]}},
    {"name": "red_list", "description": "National red list: dams with no Emergency Action Plan in NID, rated Poor or Unsatisfactory by their own inspectors (NID Condition Assessment), whose screened failure chain reaches a High-hazard dam. Includes whether the state regulates the dam (NID State Regulated Dam). Most buildings below the reached High-hazard dam first.",
     "inputSchema": {"type": "object", "properties": {"p": P}}},
    {"name": "explain_dam", "description": "The NID fields, screen results for each link in and out, documented failures and build provenance for one dam.",
     "inputSchema": {"type": "object", "properties": {"dam_id": {"type": "string"}}, "required": ["dam_id"]}},
    {"name": "state_overview", "description": "Per state: dam-to-dam links, one-hop rating gaps, and gaps whose link passes the screen with confident placement.",
     "inputSchema": {"type": "object", "properties": {"p": P}}},
    {"name": "read_cypher", "description": "Run any read-only Cypher statement on the Domino graph (labels Dam, Reach, Event, Run; FLOWS_TO, DOWNSTREAM, SITS_ON, FAILED_IN).",
     "inputSchema": {"type": "object", "properties": {"statement": {"type": "string"}, "params": {"type": "object"}}, "required": ["statement"]}},
]
_db = None


def db():
    global _db
    if _db is None:
        _db = relate.connect(str(ROOT / "store/domino.rl"), read_only=True)
    return _db


def run(name, args):
    p = float(args.get("p", 0.5))
    if name == "read_cypher":
        stmt, params = args["statement"], args.get("params") or {}
    else:
        stmt = Q[name]
        params = {"find_dam": {"name": args.get("name", ""), "state": args.get("state")},
                  "what_if": {"id": args.get("dam_id"), "p": p},
                  "worst_chains": {"state": args.get("state"), "limit": int(args.get("limit", 10)), "p": p},
                  "blind_spot": {"state": args.get("state"), "limit": int(args.get("limit", 25)), "p": p},
                  "red_list": {"p": p, "maxKm": 150},
                  "explain_dam": {"id": args.get("dam_id")},
                  "state_overview": {"p": p}}[name]
    rows = [dict(r) for r in db().execute(stmt, params).fetchall()]
    return {"rows": rows, "row_count": len(rows), "cypher": stmt, "params": params,
            "rules": "chains: every hop p_overwhelm >= p, both dams placed confidently (placement >= 1), dams at least 100 m apart, total <= 150 river km; tier A = both checks on every hop + drainage-matched + no concrete/masonry dam below, B = no volume-only hop, C = the rest; buildings = Overture footprints within 300 m of the 10 km of river below a dam (proxy, not an inundation map)"}


def handle(m):
    mid, method = m.get("id"), m.get("method")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": m["params"].get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {}}, "serverInfo": {"name": "domino-tools", "version": "1.0"}}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        try:
            out = run(m["params"]["name"], m["params"].get("arguments") or {})
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": json.dumps(out, default=str)}]}}
        except Exception as e:  # report, do not crash the session
            return {"jsonrpc": "2.0", "id": mid, "result": {"isError": True, "content": [{"type": "text", "text": str(e)}]}}
    if mid is not None:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"unknown method {method}"}}
    return None


def main():
    for line in sys.stdin:
        if line.strip():
            r = handle(json.loads(line))
            if r is not None:
                sys.stdout.write(json.dumps(r) + "\n"); sys.stdout.flush()


if __name__ == "__main__":
    main()
