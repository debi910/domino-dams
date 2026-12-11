#!/usr/bin/env bash
# ~1-minute check of the committed Relate store with the relate CLI (no Python packages, no downloads).
# Every step asserts its expected value and the script exits non-zero on any mismatch, so CI fails if the store drifts.
#   bash scripts/smoke.sh
set -euo pipefail
cd "$(dirname "$0")/.."
S=store/domino.rl
FAIL=0
# check "<label>" "<cypher>" "<python expression over rows that must be True>"
check() {
  local out
  out=$(relate --read-only --max-traversal-depth 500 --max-rows 0 -d "$S" --param state=Michigan --param p=0.5 --param maxKm=150 --json "$2")
  if printf '%s' "$out" | python3 -c "import json,sys; rows=json.load(sys.stdin)['data']; ok=bool($3); print(('PASS ' if ok else 'FAIL ')+sys.argv[1]+': '+str(rows if len(rows)<6 else str(len(rows))+' rows')[:200]); sys.exit(0 if ok else 1)" "$1"; then :; else FAIL=1; fi
}
check "graph size" "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label" \
  "{r['label']: r['n'] for r in rows} == {'Dam': 91455, 'Event': 4, 'Reach': 564147, 'Run': 1}"
check "dam-to-dam links" "MATCH (:Dam)-[f:FLOWS_TO]->(:Dam) RETURN count(f) AS n" "rows[0]['n'] == 69249"
check "one-hop rating gaps" "MATCH (u:Dam)-[:FLOWS_TO]->(d:Dam) WHERE u.hazard_rank < d.hazard_rank RETURN count(*) AS gaps" "rows[0]['gaps'] == 16840"
check "links re-walked in Cypher along DOWNSTREAM reaches" "$(grep -v '^//' queries/check_links.cypher)" \
  "rows[0]['links_checked'] == rows[0]['consistent'] == 59897"
check "links derived in Cypher alone vs Python (Michigan)" "$(grep -v '^//' queries/derive_links.cypher)" \
  "rows[0]['dams_with_a_dam_downstream'] == 727 and rows[0]['agree_with_python'] == 713"
check "Tittabawassee chain (2020 cascade)" "MATCH p=(:Dam {id:'MI00547'})-[:FLOWS_TO*3]->(:Dam {id:'MI00550'}) RETURN [n IN nodes(p) | n.name] AS chain" \
  "rows and rows[0]['chain'] == ['Secord Dam', 'Smallwood Dam', 'Edenville Dam', 'Sanford Dam']"
check "national audit (queries/consistency.cypher)" "$(grep -v '^//' queries/consistency.cypher)" \
  "len(rows) == 579 and sum(1 for r in rows if r['hops'] > 1) == 57 and sum(1 for r in rows if r['tier'] == 'A') == 104"
check "emergency-plan blind spot (queries/blind_spot.cypher)" "$(grep -v '^//' queries/blind_spot.cypher)" \
  "len(rows) == 192 and sum(1 for r in rows if r['eap'] == 'Not Required') == 113 and len({r['state'] for r in rows}) == 37 and len({r['reaches_high_dam'] for r in rows}) == 149"
check "red list: no plan + Poor/Unsatisfactory + reaches a High dam (queries/red_list.cypher)" "$(grep -v '^//' queries/red_list.cypher)" \
  "len(rows) == 27 and len({r['state'] for r in rows}) == 11 and rows[0]['dam'] == 'RI03204' and sum(r['state_regulated'] == 'No' for r in rows) == 7"
check "records can't say: untestable chains to a High dam (queries/cant_say.cypher)" "$(grep -v '^//' queries/cant_say.cypher)" \
  "len(rows) == 577 and len({r['state'] for r in rows}) == 35"
check "Twelve Mile Creek what-if (2015 cascade)" "$(grep -v '^//' queries/tools/what_if.cypher | sed 's/\$id/\"SCD01717\"/')" \
  "[r['reached_name'] for r in rows] == [\"Gibson's Pond Dam\", 'Lexington Old Mill Pond Dam', 'Wilbur and Marge Corley Dam']"
echo "MCP: tools/list + one read_cypher call"
MCP=$(printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"smoke","version":"0"}}}' \
  '{"jsonrpc":"2.0","method":"notifications/initialized"}' '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"read_cypher","arguments":{"statement":"MATCH (d:Dam {hazard:\"High\"}) RETURN count(d) AS high_hazard_dams"}}}' \
  | timeout 20 relate serve --database "$S" --read-only --mcp stdio 2>/dev/null || true)
if printf '%s' "$MCP" | python3 -c "
import json,sys
ok=False
for l in sys.stdin:
    m=json.loads(l)
    if m.get('id')==2: print('   tools:', [t['name'] for t in m['result']['tools']])
    if m.get('id')==3: t=m['result']['content'][0]['text']; ok='high_hazard_dams' in t; print('   read_cypher ->', t[:100])
print(('PASS' if ok else 'FAIL'), 'MCP server'); sys.exit(0 if ok else 1)"; then :; else FAIL=1; fi
[ "$FAIL" = 0 ] && echo "ALL CHECKS PASSED" || { echo "SMOKE TEST FAILED"; exit 1; }
