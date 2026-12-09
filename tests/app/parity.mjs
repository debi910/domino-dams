// Browser/store parity: load every state file into Relate-WASM (the engine the page uses), run the page's audit
// Cypher, and check the counts match what queries/consistency.cypher found on the store (app/data/national.json).
//   node tests/app/parity.mjs
import fs from "node:fs";
import init, { RelateDb } from "../../app/vendor/relate.js";
const root = new URL("../../app/", import.meta.url);
await init({ module_or_path: fs.readFileSync(new URL("vendor/relate_bg.wasm", root)) });
const N = JSON.parse(fs.readFileSync(new URL("data/national.json", root)));
const html = fs.readFileSync(new URL("index.html", root), "utf8");
const AUDIT = html.match(/audit: `([\s\S]*?)`,/)[1];
const BLIND = html.match(/blind: `([\s\S]*?)`,/)[1];
const wantB = {}; for (const r of N.blind_spot) wantB[r.state] = (wantB[r.state] || 0) + 1;
let total = 0, bad = 0, btotal = 0;
// the agent's tool Cypher in app/agent.js must be the same text as queries/tools/*.cypher
const agentSrc = fs.readFileSync(new URL("agent.js", root), "utf8");
for (const t of ["what_if", "blind_spot"]) {
  const file = fs.readFileSync(new URL(`../queries/tools/${t}.cypher`, root), "utf8").split("\n").filter((l) => !l.trimStart().startsWith("//")).join("\n").trim();
  const app = agentSrc.match(new RegExp(`  ${t}: \`([\\s\\S]*?)\``))[1].trim();
  if (file !== app) { bad++; console.log(`AGENT CYPHER DRIFT ${t}: app/agent.js differs from queries/tools/${t}.cypher`); }
}
for (const o of N.overview) {
  const g = JSON.parse(fs.readFileSync(new URL(`data/states/${o.slug}.json`, root)));
  const db = new RelateDb();
  const q = (c, p) => { const r = JSON.parse(db.execute(c, p ? JSON.stringify(p) : null)); if (r.error) throw new Error(r.error); return r.rows; };
  try { q("CREATE INDEX dam_id IF NOT EXISTS FOR (d:Dam) ON (d.id)"); } catch (e) {}
  q("UNWIND $rows AS r CREATE (d:Dam) SET d = r", { rows: g.dams });
  q("UNWIND $rows AS r MATCH (a:Dam {id: r.up_id}), (b:Dam {id: r.dn_id}) CREATE (a)-[f:FLOWS_TO]->(b) SET f = r", { rows: g.links });
  const n = q(AUDIT, { state: g.state }).length; total += n;
  if (n !== o.under_rated_transitive) { bad++; console.log(`MISMATCH ${o.state}: browser ${n}, store ${o.under_rated_transitive}`); }
  const nb = q(BLIND, { state: g.state }).length; btotal += nb;
  if (nb !== (wantB[g.state] || 0)) { bad++; console.log(`BLIND MISMATCH ${o.state}: browser ${nb}, store ${wantB[g.state] || 0}`); }
  db.free?.();
}
console.log(`${N.overview.length} states, browser total ${total}, store total ${N.totals.under_rated_transitive}`);
console.log(`emergency-plan blind spot: browser total ${btotal}, store total ${N.totals.blind_spot.dams}`);
process.exit(bad || total !== N.totals.under_rated_transitive || btotal !== N.totals.blind_spot.dams ? 1 : 0);
