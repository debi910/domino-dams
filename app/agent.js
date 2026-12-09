// "Who must be warned" agent. Three ways to run it, none of which needs a paid key from us:
//   1. Recorded runs: tool calls an AI made in a Claude Code session over the Domino MCP server, re-run live here.
//   2. Guided: the same tool steps written in code. No AI model at all.
//   3. Your own key: Anthropic, OpenAI, Gemini or any OpenAI-compatible endpoint (Ollama, LM Studio, ...).
// Every answer, from any of the three, goes through the Checker: code that re-runs the graph and verifies each claim.
// The tools run the same Cypher as queries/tools/*.cypher (tests/app/parity.mjs checks the copies match).
const D = window.domino;
const { esc, N } = D;
const $ = (id) => document.getElementById(id);

export const CYPHER = {
  find_dam: "MATCH (d:Dam) WHERE toLower(d.name) CONTAINS toLower($name) AND ($state IS NULL OR d.state = $state) RETURN d.id AS id, d.name AS name, d.state AS state, d.county AS county, d.hazard AS hazard, d.river AS river ORDER BY d.state, d.name LIMIT 25",
  what_if: `MATCH (s:Dam {id: $id})
OPTIONAL MATCH p = (s)-[:FLOWS_TO*1..10]->(d:Dam)
WHERE all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH s, d, p, reduce(k = 0.0, r IN relationships(p) | k + r.river_km) AS km
WHERE p IS NULL OR km <= 150
RETURN s.id AS start, s.name AS start_name, s.hazard AS start_hazard, s.eap AS start_eap, s.county AS start_county, s.state AS start_state,
       s.buildings_10km AS start_buildings_10km,
       d.id AS reached, d.name AS reached_name, d.state AS reached_state, d.county AS reached_county, d.hazard AS reached_hazard,
       d.eap AS reached_eap,
       d.buildings_10km AS reached_buildings_10km, km AS river_km,
       CASE WHEN p IS NULL THEN 0 ELSE length(p) END AS hops,
       [r IN relationships(p) | r.p_overwhelm] AS hop_p, [r IN relationships(p) | r.checks] AS hop_checks
ORDER BY river_km`,
  blind_spot: `MATCH p = (u:Dam {state: $state})-[:FLOWS_TO*1..10]->(d:Dam {hazard: 'High'})
WHERE u.hazard_rank IS NOT NULL AND d.hazard_rank > u.hazard_rank AND u.eap IN ['No', 'Not Required']
  AND all(r IN relationships(p) WHERE r.p_overwhelm >= $p AND r.placement >= 1 AND r.river_km >= 0.1)
WITH u, d, p, reduce(s = 0.0, r IN relationships(p) | s + r.river_km) AS km
WHERE km <= 150
WITH u, d, km, length(p) AS hops,
     CASE WHEN any(n IN tail(nodes(p)) WHERE n.embankment = 'no') THEN 'C'
          WHEN all(r IN relationships(p) WHERE r.checks = 'both' AND r.placement = 2) THEN 'A'
          WHEN none(r IN relationships(p) WHERE r.checks = 'volume_only') THEN 'B'
          ELSE 'C' END AS tier
ORDER BY tier ASC, km ASC
WITH u, collect({id: d.id, name: d.name, km: km, hops: hops, tier: tier, bld: d.buildings_10km, eap: d.eap})[0] AS w
RETURN u.id AS dam, u.name AS name, u.county AS county, u.hazard AS nid_hazard, u.eap AS eap,
       w.id AS reaches_high_dam, w.name AS reaches_name, w.eap AS reached_dam_eap, w.km AS river_km, w.hops AS hops,
       w.tier AS tier, w.bld AS buildings_below_reached_dam
ORDER BY tier, buildings_below_reached_dam DESC
LIMIT $limit`
};

const POSTAL = { AL: "Alabama", AK: "Alaska", AZ: "Arizona", AR: "Arkansas", CA: "California", CO: "Colorado", CT: "Connecticut", DE: "Delaware", FL: "Florida", GA: "Georgia", HI: "Hawaii", ID: "Idaho", IL: "Illinois", IN: "Indiana", IA: "Iowa", KS: "Kansas", KY: "Kentucky", LA: "Louisiana", ME: "Maine", MD: "Maryland", MA: "Massachusetts", MI: "Michigan", MN: "Minnesota", MS: "Mississippi", MO: "Missouri", MT: "Montana", NE: "Nebraska", NV: "Nevada", NH: "New Hampshire", NJ: "New Jersey", NM: "New Mexico", NY: "New York", NC: "North Carolina", ND: "North Dakota", OH: "Ohio", OK: "Oklahoma", OR: "Oregon", PA: "Pennsylvania", RI: "Rhode Island", SC: "South Carolina", SD: "South Dakota", TN: "Tennessee", TX: "Texas", UT: "Utah", VT: "Vermont", VA: "Virginia", WA: "Washington", WV: "West Virginia", WI: "Wisconsin", WY: "Wyoming", PR: "Puerto Rico", DC: "District of Columbia" };
const slugOf = (name) => N.overview.find((o) => o.state.toLowerCase() === String(name || "").toLowerCase())?.slug;
async function useState(name) {
  const slug = slugOf(name); if (!slug) throw new Error(`No state named "${name}" in the data. Use a full state name, e.g. New Jersey.`);
  await D.loadState(slug, { fitIt: false });
}
const stateOfId = (id) => POSTAL[String(id || "").trim().slice(0, 2).toUpperCase()];

// ---------- tools (shared by all three modes) ----------
const WRITES = /\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|LOAD|CALL)\b/i;
export const TOOLS = [
  { name: "find_dam", description: "Find NID dams by (part of) name in one US state. Returns NID ids, county and hazard class.",
    schema: { type: "object", properties: { name: { type: "string" }, state: { type: "string", description: "Full state name, e.g. Michigan" } }, required: ["name", "state"] },
    run: async (a) => { await useState(a.state); return D.q(CYPHER.find_dam, { name: a.name, state: a.state }); } },
  { name: "what_if", description: "If this dam failed on a sunny day: every dam downstream its failure could reach through a chain of screened links (150 km cap), with each dam's NID hazard class, Emergency Action Plan status (eap: Yes / No / Not Required), county, river km and buildings beside the 10 km of river below it.",
    schema: { type: "object", properties: { dam_id: { type: "string", description: "NID id, e.g. MA00786" }, p: { type: "number", description: "Minimum p_overwhelm per hop (default 0.5)" } }, required: ["dam_id"] },
    run: async (a) => { const st = stateOfId(a.dam_id); if (!st) throw new Error("Unknown NID id prefix: " + a.dam_id); await useState(st);
      const r = D.q(CYPHER.what_if, { id: String(a.dam_id).trim(), p: +(a.p ?? 0.5) }); if (!r.length) throw new Error(`No dam ${a.dam_id} in ${st}.`); return r; } },
  { name: "blind_spot", description: "Emergency-plan blind spot in one state: Low or Significant dams with no Emergency Action Plan in NID whose screened failure chain reaches a High-hazard dam. Strongest evidence tier first.",
    schema: { type: "object", properties: { state: { type: "string" }, limit: { type: "integer" }, p: { type: "number" } }, required: ["state"] },
    run: async (a) => { await useState(a.state); return D.q(CYPHER.blind_spot, { state: a.state, limit: +(a.limit ?? 25), p: +(a.p ?? 0.5) }); } },
  { name: "read_cypher", description: "Run a read-only Cypher query on one state's graph (labels Dam, Event; FLOWS_TO, FAILED_IN). $state is that state's name.",
    schema: { type: "object", properties: { state: { type: "string" }, statement: { type: "string" } }, required: ["state", "statement"] },
    run: async (a) => { if (WRITES.test(a.statement)) throw new Error("Read-only: use MATCH ... RETURN."); await useState(a.state); return D.q(a.statement, { state: a.state }); } }
];
const TOOL = Object.fromEntries(TOOLS.map((t) => [t.name, t]));
const CY = { find_dam: CYPHER.find_dam, what_if: CYPHER.what_if, blind_spot: CYPHER.blind_spot };

// ---------- the Checker: code, not a model ----------
export async function check(claims, text) {
  const out = []; const ok = (pass, what, detail = "") => out.push({ pass, what, detail });
  const textIds = [...new Set((text || "").match(/\b[A-Z]{2}\d{5}\b/g) || [])];
  if (!claims) {
    ok(false, "Structured claims", "The answer has no JSON claims block, so only the NID ids in the text were checked.");
  } else {
    let rows;
    try { rows = await TOOL.what_if.run({ dam_id: claims.start }); } catch (e) { ok(false, `Start dam ${claims.start} exists`, e.message); return out; }
    const s = rows[0]; ok(true, `Start dam ${s.start} exists`, `${s.start_name}, ${s.start_hazard}, ${s.start_county} County`);
    ok(claims.start_eap === s.start_eap, `Plan status of ${s.start_name}`, `claimed "${claims.start_eap}", NID says "${s.start_eap}"`);
    const hit = rows.filter((r) => r.reached); const by = Object.fromEntries(hit.map((r) => [String(r.reached).trim(), r]));
    for (const w of claims.warn || []) {
      const r = by[String(w.id).trim()];
      if (!r) { ok(false, `${w.id} is in the chain`, "what_if does not reach this dam"); continue; }
      const bad = [];
      if (w.hazard !== r.reached_hazard) bad.push(`hazard ${w.hazard} vs ${r.reached_hazard}`);
      if (w.eap !== r.reached_eap) bad.push(`plan ${w.eap} vs ${r.reached_eap}`);
      if (Math.abs(+w.km - r.river_km) > 0.06) bad.push(`km ${w.km} vs ${r.river_km.toFixed(2)}`);
      if (Math.abs(+w.buildings - r.reached_buildings_10km) > 0.5) bad.push(`buildings ${w.buildings} vs ${r.reached_buildings_10km}`);
      ok(!bad.length, `${r.reached_name} (${w.id})`, bad.length ? bad.join("; ") : `${r.reached_hazard}, plan ${r.reached_eap}, ${r.river_km.toFixed(1)} km, ${r.reached_buildings_10km} buildings: all match`);
    }
    const listed = new Set((claims.warn || []).map((w) => String(w.id).trim()));
    const missed = hit.filter((r) => !listed.has(String(r.reached).trim()));
    ok(!missed.length, "No dam in the chain left out", missed.length ? "left out: " + missed.map((r) => `${r.reached_name} (${r.reached})`).join(", ") : `${hit.length} of ${hit.length} listed`);
    const counties = new Set([s.start_county, ...hit.map((r) => r.reached_county)].filter(Boolean));
    const said = new Set(claims.counties || []);
    const lack = [...counties].filter((c) => !said.has(c)), extra = [...said].filter((c) => !counties.has(c));
    ok(!lack.length && !extra.length, "Counties to warn", lack.length || extra.length ? [lack.length && "missing " + lack.join(", "), extra.length && "not on the chain: " + extra.join(", ")].filter(Boolean).join("; ") : [...counties].join(", "));
    const first = s.start_eap === "Yes" ? s.start : (hit.find((r) => r.reached_eap === "Yes")?.reached ?? null);
    ok(String(claims.first_plan ?? null).trim() === String(first ?? null).trim(), "First plan on file in the chain", `claimed ${claims.first_plan ?? "none"}, graph says ${first ?? "none"}`);
  }
  if (textIds.length) {
    const found = D.q("MATCH (d:Dam) WHERE trim(d.id) IN $ids RETURN trim(d.id) AS id", { ids: textIds }).map((r) => r.id);
    const here = textIds.filter((i) => stateOfId(i) === D.state());
    const unknown = here.filter((i) => !found.includes(i));
    ok(!unknown.length, "Every NID id in the text exists", unknown.length ? "not found: " + unknown.join(", ") : `${here.length} id${here.length === 1 ? "" : "s"} found in the ${D.state()} graph${textIds.length > here.length ? ` (${textIds.length - here.length} in other states not checked here)` : ""}`);
  }
  return out;
}

// ---------- guided mode: fixed steps, written in code ----------
function brief(rows) {
  const s = rows[0], hit = rows.filter((r) => r.reached);
  const n = (x, d = 1) => Number(x).toLocaleString("en-US", { maximumFractionDigits: d });
  const counties = [...new Set([s.start_county, ...hit.map((r) => r.reached_county)].filter(Boolean))];
  const first = s.start_eap === "Yes" ? null : hit.find((r) => r.reached_eap === "Yes");
  const plan = { Yes: "plan on file", No: "no plan on file", "Not Required": "plan marked not required" };
  const text = !hit.length ? `The screen finds no dam below **${s.start_name}** (${s.start}) that its failure would overwhelm, so the warning list is the people along the river below it (${n(s.start_buildings_10km, 0)} buildings in its first 10 km) and ${s.start_county} County emergency management.`
    : `If **${s.start_name}** (${s.start}, ${s.start_hazard}, ${s.start_county} County) failed, the screen says ${hit.length} dam${hit.length > 1 ? "s" : ""} below could follow over ${n(hit.at(-1).river_km)} km of river:\n\n`
    + hit.map((r, i) => `${i + 1}. **${r.reached_name}** (${r.reached}), ${r.reached_hazard}, ${n(r.river_km)} km, ${plan[r.reached_eap] || "plan status not recorded"}, ${n(r.reached_buildings_10km, 0)} buildings.`).join("\n")
    + `\n\n**Who must be warned:** the owners of ${hit.length > 1 ? "these dams" : "that dam"}, emergency management in ${counties.join(" and ")} ${counties.length > 1 ? "counties" : "County"}, and people along the river below ${s.start_name} (${n(s.start_buildings_10km, 0)} buildings in its first 10 km).`
    + `\n\n**The plan gap:** NID lists ${plan[s.start_eap] || "no plan status"} for ${s.start_name}. ` + (s.start_eap === "Yes" ? "Its own plan is where the warning starts." : first ? `The first plan in the chain is ${first.reached_name}'s, ${n(first.river_km)} km down, written for that dam failing, not for a flood arriving from upstream.` : "No dam in the chain has a plan on file.")
    + " Building counts overlap along the same river, so they are not added up.";
  const claims = { start: s.start, start_eap: s.start_eap, warn: hit.map((r) => ({ id: r.reached, hazard: r.reached_hazard, eap: r.reached_eap, km: +r.river_km.toFixed(2), buildings: r.reached_buildings_10km })), counties, first_plan: s.start_eap === "Yes" ? s.start : first?.reached ?? null };
  return { text, claims };
}

// ---------- your own key ----------
const SYSTEM = `You are Domino's warning agent. You answer "who must be warned if this US dam fails?" using only the tools, which run Cypher on a Relate graph of the National Inventory of Dams (NID) in the user's browser.
Rules: get every fact from a tool; never invent dams, numbers or plan statuses. "Plan" means the NID Emergency Action Plan field (Yes / No / Not Required). FEMA P-2181 fact sheet 2.3 says High and Significant hazard dams should have an Emergency Action Plan. Buildings are Overture footprints within 300 m of the 10 km of river below each dam; they overlap along a river, so never add them up. A chain is a screening result, not a flood map.
Answer in short plain English: the chain (dam name, NID id, hazard, river km, plan status, buildings), who must be warned (owners of the dams in the chain, emergency management in each county on the chain, people below the starting dam), and the plan gap (the first dam in the chain with a plan on file).
End with a fenced json block, exactly: {"start": "<NID id>", "start_eap": "<Yes|No|Not Required>", "warn": [{"id": "...", "hazard": "...", "eap": "...", "km": 0.0, "buildings": 0}], "counties": ["..."], "first_plan": "<NID id or null>"}. "warn" must list every dam what_if returned, in order.`;
const PROVIDERS = {
  anthropic: { label: "Anthropic", base: "https://api.anthropic.com", model: "claude-opus-5-5" },
  openai: { label: "OpenAI", base: "https://api.openai.com/v1", model: "" },
  gemini: { label: "Google Gemini (OpenAI-compatible endpoint)", base: "https://generativelanguage.googleapis.com/v1beta/openai", model: "" },
  compat: { label: "Any OpenAI-compatible endpoint (Ollama, LM Studio, OpenRouter...)", base: "http://localhost:11434/v1", model: "" }
};
async function llmLoop({ provider, base, model, key, question }, onTool) {
  const tools = TOOLS.map((t) => ({ name: t.name, description: t.description, schema: t.schema }));
  const exec = async (name, args) => { const t0 = performance.now(); let rows, err;
    try { rows = await TOOL[name].run(args || {}); } catch (e) { err = e.message; }
    onTool({ tool: name, args, rows, err, ms: Math.round(performance.now() - t0) });
    return err ? JSON.stringify({ error: err }) : JSON.stringify({ rows: rows.slice(0, 40), row_count: rows.length }); };
  if (provider === "anthropic") {
    const messages = [{ role: "user", content: question }];
    for (let turn = 0; turn < 10; turn++) {
      const r = await fetch(base.replace(/\/$/, "") + "/v1/messages", { method: "POST",
        headers: { "content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01", "anthropic-dangerous-direct-browser-access": "true" },
        body: JSON.stringify({ model, max_tokens: 16000, system: SYSTEM, tools: tools.map((t) => ({ name: t.name, description: t.description, input_schema: t.schema })), messages }) });
      const j = await r.json(); if (!r.ok) throw new Error(j.error?.message || r.statusText);
      if (j.stop_reason === "refusal") throw new Error("The model declined this request.");
      messages.push({ role: "assistant", content: j.content });  // whole content, thinking blocks included
      const uses = j.content.filter((b) => b.type === "tool_use");
      if (j.stop_reason !== "tool_use" || !uses.length) return j.content.filter((b) => b.type === "text").map((b) => b.text).join("\n");
      const results = []; for (const u of uses) results.push({ type: "tool_result", tool_use_id: u.id, content: await exec(u.name, u.input) });
      messages.push({ role: "user", content: results });
    }
    throw new Error("Stopped after 10 rounds of tool calls.");
  }
  const messages = [{ role: "system", content: SYSTEM }, { role: "user", content: question }];
  for (let turn = 0; turn < 10; turn++) {
    const r = await fetch(base.replace(/\/$/, "") + "/chat/completions", { method: "POST",
      headers: { "content-type": "application/json", ...(key ? { authorization: "Bearer " + key } : {}) },
      body: JSON.stringify({ model, messages, tools: tools.map((t) => ({ type: "function", function: { name: t.name, description: t.description, parameters: t.schema } })) }) });
    const j = await r.json(); if (!r.ok) throw new Error(j.error?.message || (Array.isArray(j) ? j[0]?.error?.message : "") || r.statusText);
    const m = j.choices[0].message; messages.push(m);
    if (!m.tool_calls?.length) return m.content || "";
    for (const c of m.tool_calls) { let a = {}; try { a = JSON.parse(c.function.arguments || "{}"); } catch (e) { /* bad JSON: tool reports it */ }
      messages.push({ role: "tool", tool_call_id: c.id, content: await exec(c.function.name, a) }); }
  }
  throw new Error("Stopped after 10 rounds of tool calls.");
}
async function listModels(base, key) {
  const r = await fetch(base.replace(/\/$/, "") + "/models", { headers: key ? { authorization: "Bearer " + key } : {} });
  const j = await r.json(); return (j.data || j.models || []).map((m) => m.id || m.name).filter(Boolean);
}

// ---------- UI ----------
const md = (s) => s.split(/\n\n+/).map((blk) => { const lines = blk.split("\n");
  const inl = (t) => esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
  return lines.every((l) => /^\d+\.\s/.test(l)) ? `<ol>${lines.map((l) => `<li>${inl(l.replace(/^\d+\.\s/, ""))}</li>`).join("")}</ol>` : `<p>${inl(blk)}</p>`; }).join("");
const COLS = { find_dam: ["id", "name", "county", "hazard"], what_if: ["reached", "reached_name", "reached_hazard", "reached_eap", "reached_county", "river_km", "reached_buildings_10km"],
  blind_spot: ["dam", "name", "eap", "tier", "reaches_name", "river_km", "buildings_below_reached_dam"] };
function stepHtml(i, s) {
  const cols = COLS[s.tool]; const rows = (s.rows || []).filter((r) => s.tool !== "what_if" || r.reached);
  const cell = (v) => v == null ? "–" : typeof v === "number" ? v.toLocaleString("en-US", { maximumFractionDigits: 2 }) : esc(v);
  const head = s.tool === "what_if" && s.rows?.[0] ? `<div class="place">${esc(s.rows[0].start_name)} · ${esc(s.rows[0].start_hazard)} · plan: ${esc(s.rows[0].start_eap)} · ${esc(s.rows[0].start_county)} County</div>` : "";
  return `<div class="astep"><div class="kicker live">Step ${i + 1} · ${esc(s.tool)}(${esc(JSON.stringify(s.args))}) · re-run live in Relate WASM · ${s.ms} ms</div>
    ${s.say ? `<p class="say">${esc(s.say)}</p>` : ""}${s.err ? `<div class="missing">Error: ${esc(s.err)}</div>` : head + (rows.length ? `<table><thead><tr>${(cols || Object.keys(rows[0])).map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${rows.slice(0, 10).map((r) => `<tr>${(cols || Object.keys(r)).map((c) => `<td>${cell(r[c])}</td>`).join("")}</tr>`).join("")}</tbody></table>${rows.length > 10 ? `<div class="place">${rows.length - 10} more rows</div>` : ""}` : '<div class="place">No dam below passes the screen.</div>')}
    ${CY[s.tool] ? `<details><summary>Cypher</summary><pre>${esc(CY[s.tool])}</pre></details>` : s.args?.statement ? `<details><summary>Cypher</summary><pre>${esc(s.args.statement)}</pre></details>` : ""}</div>`;
}
function checksHtml(cs) {
  const pass = cs.filter((c) => c.pass).length;
  return `<div class="checker ${pass === cs.length ? "allok" : "bad"}"><div class="kicker">Checker · code re-ran the graph · ${pass} of ${cs.length} checks pass</div>
    <ul>${cs.map((c) => `<li class="${c.pass ? "ok" : "no"}"><span>${c.pass ? "✓" : "✗"}</span><b>${esc(c.what)}</b> ${esc(c.detail)}</li>`).join("")}</ul>
    <p class="place">The Checker verifies the structured claims (every dam, hazard, plan status, distance, building count, county and the first plan) and every NID id in the text. It does not grade the wording.</p></div>`;
}
const claimsOf = (text) => { const m = text.match(/```json\s*([\s\S]*?)```/); if (!m) return null; try { return JSON.parse(m[1]); } catch (e) { return null; } };

let RUNS = null, built = false;
function build() {
  const sec = document.createElement("section"); sec.className = "console box hidden agentpane"; sec.id = "agentpane";
  const bs = N.blind_spot.slice(0, 60);
  sec.innerHTML = `<h2>Who must be warned?</h2>
  <p class="place">Pick a dam; the agent walks its failure chain in the graph and says who must be warned, then a Checker written in code re-runs the graph and verifies every claim. Nothing here needs a key unless you choose <b>Your own key</b>.</p>
  <div class="ex" id="amodes"><button data-m="replay" class="on">Recorded AI runs</button><button data-m="guided">Guided (no AI)</button><button data-m="byo">Your own key</button></div>
  <div id="aform"></div><div class="out" id="aout"></div>`;
  document.body.append(sec);
  const style = document.createElement("style");
  style.textContent = `.agentpane .ex button.on { background: var(--ink); color: var(--card); border-color: var(--ink); }
  .agentpane #aform { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .agentpane #aform select, .agentpane #aform input, .agentpane #aform textarea { border: 1px solid var(--hair-2); background: var(--paper); border-radius: 8px; padding: 6px 9px; font: 13px Plex; color: var(--ink); }
  .agentpane #aform textarea { width: 100%; height: 54px; resize: vertical; }
  .agentpane .out { padding: 14px; } .agentpane .astep { border: 1px solid var(--hair); border-radius: 10px; padding: 10px 12px; margin-bottom: 10px; background: var(--card); }
  .agentpane .astep table td, .agentpane .astep table th { padding: 4px 8px; font-size: 12px; } .agentpane .say { margin: 4px 0 6px; color: var(--ink-2); }
  .agentpane .q { font: 400 19px/1.3 Fraunces; margin: 0 0 10px; } .agentpane .ans { border-left: 3px solid var(--high); padding: 2px 0 2px 14px; margin: 12px 0; }
  .agentpane .ans ol { padding-left: 20px; } .agentpane .checker { border-radius: 10px; padding: 10px 12px; margin: 10px 0; border: 1px solid #b9d7b4; background: #f1f8ef; }
  .agentpane .checker.bad { border-color: #efc0b0; background: #fdf1ec; } .agentpane .checker ul { list-style: none; padding: 0; margin: 6px 0; }
  .agentpane .checker li { margin: 3px 0; font-size: 13px; } .agentpane .checker li span { display: inline-block; width: 18px; font-weight: 700; }
  .agentpane .checker li.ok span { color: #2e7d32; } .agentpane .checker li.no span { color: var(--high); } .agentpane .by { font-size: 11.5px; color: var(--ink-3); }`;
  document.head.append(style);
  sec.querySelector("#amodes").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; sec.querySelectorAll("#amodes button").forEach((x) => x.classList.toggle("on", x === b)); form(b.dataset.m); };
  form("replay");

  function form(m) {
    const f = $("aform"); $("aout").innerHTML = "";
    if (m === "replay") {
      f.innerHTML = `<select id="arun">${RUNS.runs.map((r, i) => `<option value="${i}">${esc(r.question)}</option>`).join("")}</select><button class="btn" id="ago">Replay and check</button>`;
      $("ago").onclick = () => replay(RUNS.runs[+$("arun").value]);
    } else if (m === "guided") {
      f.innerHTML = `<select id="adam">${bs.map((r) => `<option value="${esc(r.dam)}">${esc(r.name)}, ${esc(r.state)} (${esc(r.eap === "No" ? "no plan" : "plan not required")})</option>`).join("")}</select>
        <span class="place">or any NID id</span><input id="aid" placeholder="e.g. SCD01717" size="11"><button class="btn" id="ago">Run</button>`;
      $("ago").onclick = () => guided(($("aid").value.trim() || $("adam").value).toUpperCase());
    } else {
      const saved = JSON.parse(localStorage.getItem("domino.llm") || "{}");
      f.innerHTML = `<select id="aprov">${Object.entries(PROVIDERS).map(([k, p]) => `<option value="${k}">${esc(p.label)}</option>`).join("")}</select>
        <input id="abase" size="34" title="Base URL"><input id="amodel" size="20" placeholder="model id" list="amodels"><datalist id="amodels"></datalist>
        <button class="btn ghost" id="alist" title="Ask the endpoint for its model list">Load models</button>
        <input id="akey" type="password" size="22" placeholder="API key (blank for Ollama)" autocomplete="off"><label class="place"><input type="checkbox" id="arem"> remember on this device</label>
        <textarea id="aq">If Brockton Reservoir Dam in Massachusetts failed, who must be warned?</textarea><button class="btn" id="ago">Ask</button>
        <p class="place" style="margin:0">Your key goes from this page straight to the provider you pick. It is never sent to us, and is kept in this browser only if you tick remember. For Ollama, start it with OLLAMA_ORIGINS set to this site's address.</p>`;
      const setP = (k) => { $("aprov").value = k; $("abase").value = saved.provider === k && saved.base ? saved.base : PROVIDERS[k].base; $("amodel").value = saved.provider === k && saved.model ? saved.model : PROVIDERS[k].model; $("alist").style.display = k === "anthropic" ? "none" : ""; };
      setP(saved.provider || "anthropic"); if (saved.key) { $("akey").value = saved.key; $("arem").checked = true; }
      $("aprov").onchange = () => setP($("aprov").value);
      $("alist").onclick = async () => { try { const ms = await listModels($("abase").value, $("akey").value); $("amodels").innerHTML = ms.map((m) => `<option value="${esc(m)}">`).join(""); if (!$("amodel").value && ms[0]) $("amodel").value = ms[0]; } catch (e) { $("aout").innerHTML = `<div class="msg">Could not list models: ${esc(e.message)}</div>`; } };
      $("ago").onclick = () => byo();
    }
  }

  async function replay(run) {
    const out = $("aout"); out.innerHTML = `<p class="q">${esc(run.question)}</p><p class="by">Recorded by ${esc(RUNS.recorded_by)}${esc(run.log)}. Each tool call below is re-run now in your browser, not played back.</p>`;
    let i = 0; for (const st of run.steps) { const t0 = performance.now(); let rows, err; try { rows = await TOOL[st.tool].run(st.args); } catch (e) { err = e.message; }
      out.insertAdjacentHTML("beforeend", stepHtml(i++, { ...st, rows, err, ms: Math.round(performance.now() - t0) })); }
    out.insertAdjacentHTML("beforeend", `<div class="ans"><div class="kicker">The agent's answer (recorded)</div>${md(run.answer)}</div>`);
    out.insertAdjacentHTML("beforeend", checksHtml(await check(run.claims, run.answer)));
  }
  async function guided(id) {
    const out = $("aout"); out.innerHTML = `<p class="q">If ${esc(id)} failed, who must be warned?</p><p class="by">Guided mode: fixed steps written in code. No AI model is involved.</p>`;
    const t0 = performance.now(); let rows; try { rows = await TOOL.what_if.run({ dam_id: id }); } catch (e) { out.insertAdjacentHTML("beforeend", stepHtml(0, { tool: "what_if", args: { dam_id: id }, err: e.message, ms: 0 })); return; }
    out.insertAdjacentHTML("beforeend", stepHtml(0, { tool: "what_if", args: { dam_id: id }, say: "Walk the screened failure chain below the dam.", rows, ms: Math.round(performance.now() - t0) }));
    const b = brief(rows); out.insertAdjacentHTML("beforeend", `<div class="ans"><div class="kicker">Warning brief</div>${md(b.text)}</div>` + checksHtml(await check(b.claims, b.text)));
  }
  async function byo() {
    const cfg = { provider: $("aprov").value, base: $("abase").value.trim(), model: $("amodel").value.trim(), key: $("akey").value.trim(), question: $("aq").value.trim() };
    const out = $("aout"); if (!cfg.model) { out.innerHTML = '<div class="msg">Type a model id, or press Load models.</div>'; return; }
    if ($("arem").checked) localStorage.setItem("domino.llm", JSON.stringify({ provider: cfg.provider, base: cfg.base, model: cfg.model, key: cfg.key })); else localStorage.removeItem("domino.llm");
    out.innerHTML = `<p class="q">${esc(cfg.question)}</p><p class="by">Live: ${esc(cfg.model)} via ${esc(PROVIDERS[cfg.provider].label)}. Tool calls run in your browser.</p><div class="msg" id="athink">Thinking…</div>`;
    let i = 0; const onTool = (s) => $("athink").insertAdjacentHTML("beforebegin", stepHtml(i++, s));
    try { const text = await llmLoop(cfg, onTool); $("athink").remove();
      out.insertAdjacentHTML("beforeend", `<div class="ans"><div class="kicker">The agent's answer</div>${md(text.replace(/```json[\s\S]*?```/, "").trim())}</div>` + checksHtml(await check(claimsOf(text), text)));
    } catch (e) { $("athink").textContent = "Error: " + e.message; }
  }
}

export async function open() {
  if (!RUNS) RUNS = await fetch("./data/agent_runs.json").then((r) => r.json());
  if (!built) { build(); built = true; }
  $("agentpane").classList.remove("hidden");
}
export function close() { $("agentpane")?.classList.add("hidden"); }
