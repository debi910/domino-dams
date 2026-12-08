"""Minimal MCP stdio client for the Domino store: starts `relate serve --mcp stdio`, calls one tool,
prints the result, and appends the exchange to a JSONL transcript.

    python scripts/mcp_client.py get_schema
    python scripts/mcp_client.py read_cypher "MATCH (d:Dam) RETURN count(d) AS n"
    python scripts/mcp_client.py --log examples/agent_transcript.jsonl read_cypher "..."
"""
import json, pathlib, subprocess, sys, datetime

ROOT = pathlib.Path(__file__).resolve().parents[1]


def call(tool, args):
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "domino-client", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": args}},
    ]
    p = subprocess.run(["relate", "serve", "--database", str(ROOT / "store/domino.rl"), "--read-only",
                        "--max-traversal-depth", "500", "--mcp", "stdio"],
                       input="\n".join(json.dumps(m) for m in msgs) + "\n", capture_output=True, text=True, timeout=120)
    for line in p.stdout.splitlines():
        m = json.loads(line)
        if m.get("id") == 2:
            return m["result"]
    raise RuntimeError(p.stderr[-500:])


if __name__ == "__main__":
    a = sys.argv[1:]
    log = None
    if a[:1] == ["--log"]:
        log, a = a[1], a[2:]
    tool = a[0]
    args = {"statement": a[1]} if tool == "read_cypher" else {}
    res = call(tool, args)
    text = res["content"][0]["text"]
    print(text)
    if log:
        with open(log, "a") as f:
            f.write(json.dumps({"time": datetime.datetime.utcnow().isoformat() + "Z", "tool": tool, "arguments": args,
                                "result": json.loads(text) if text.startswith("{") else text}) + "\n")
