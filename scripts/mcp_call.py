"""Minimal stdio MCP client for the Domino tools server: one tool call per invocation, prints the JSON result.

    python scripts/mcp_call.py tools/list
    python scripts/mcp_call.py what_if '{"dam_id": "SCD01717"}'
"""
import json, os, pathlib, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
name, args = sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "mcp_call", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"} if name == "tools/list" else
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": name, "arguments": args}}]
out = subprocess.run([sys.executable, str(ROOT / "scripts/domino_mcp.py")], input="\n".join(json.dumps(m) for m in msgs) + "\n",
                     capture_output=True, text=True, cwd=ROOT).stdout
for line in out.splitlines():
    m = json.loads(line)
    if m.get("id") == 2:
        r = m.get("result", m.get("error"))
        if os.environ.get("MCP_LOG"):  # append every call and its full result, for recorded agent sessions
            with open(os.environ["MCP_LOG"], "a") as fh:
                fh.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tool": name, "arguments": args, "result": r}, default=str) + "\n")
        print(json.dumps([t["name"] for t in r["tools"]] if name == "tools/list" else r, indent=1, default=str)[:20000])
