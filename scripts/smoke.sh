#!/usr/bin/env bash
# ~3-minute check (step 3 re-walks all 64k national links) of the committed Relate store with the relate CLI (no Python, no downloads).
#   bash scripts/smoke.sh
set -euo pipefail
cd "$(dirname "$0")/.."
S=store/domino.rl
run() { relate --read-only --max-traversal-depth 500 -d "$S" --param state=Michigan --param p=0.5 --param maxKm=150 --json "$1" | python3 -c "import json,sys; print(json.load(sys.stdin)['data'])"; }
echo "1. graph size";              run "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label"
echo "2. rating gaps (pairs)";     run "MATCH (u:Dam)-[:FLOWS_TO]->(d:Dam) WHERE u.hazard_rank < d.hazard_rank RETURN count(*) AS gaps"
echo "3. links re-walked in Cypher along DOWNSTREAM reaches"; run "$(grep -v '^//' queries/check_links.cypher)"
echo "4. links derived in Cypher alone vs Python (Michigan)";             run "$(grep -v '^//' queries/derive_links.cypher)"
echo "5. Tittabawassee chain";     run "MATCH p=(:Dam {id:'MI00547'})-[:FLOWS_TO*3]->(:Dam {id:'MI00550'}) RETURN [n IN nodes(p) | n.name] AS chain, reduce(s=0.0, r IN relationships(p) | s + r.river_km) AS km"
echo "6. MCP: tools/list + one read_cypher call"
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"smoke","version":"0"}}}' \
  '{"jsonrpc":"2.0","method":"notifications/initialized"}' '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"read_cypher","arguments":{"statement":"MATCH (d:Dam {hazard:\"High\"}) RETURN count(d) AS high_hazard_dams"}}}' \
  | timeout 20 relate serve --database "$S" --read-only --mcp stdio 2>/dev/null \
  | python3 -c "
import json,sys
for l in sys.stdin:
    m=json.loads(l)
    if m.get('id')==2: print('   tools:', [t['name'] for t in m['result']['tools']])
    if m.get('id')==3: print('   read_cypher ->', m['result']['content'][0]['text'][:120])"
