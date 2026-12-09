// Render the Devpost gallery images (3:2) from gallery.html: node docs/gallery/render.js <out_dir>
const { chromium } = require("playwright"); const path = require("path");
(async () => {
  const out = process.argv[2] || path.join(__dirname, "out");
  require("fs").mkdirSync(out, { recursive: true });
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1500, height: 1000 }, deviceScaleFactor: 2 });
  await p.goto("file://" + path.join(__dirname, "gallery.html")); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  const names = { g1: "1-cover-emergency-plan-blind-spot", g2: "2-twelve-mile-creek-cascade", g3: "3-live-state-audit", g4: "4-how-it-works", g5: "5-findings-and-limits", g6: "6-warning-agent-and-checker", g7: "7-cypher-console" };
  for (const [id, n] of Object.entries(names)) await p.locator("#" + id).screenshot({ path: path.join(out, `domino-${n}.jpg`), type: "jpeg", quality: 90 });
  await b.close();
})();
