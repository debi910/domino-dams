#!/usr/bin/env bash
# MCP launcher that works from any working directory (Claude Desktop, Cursor, ...):
#   "command": "bash", "args": ["/ABSOLUTE/PATH/TO/domino-dams/scripts/mcp.sh"]
cd "$(dirname "$0")/.." && exec relate serve --database store/domino.rl --read-only --max-traversal-depth 500 --mcp stdio
