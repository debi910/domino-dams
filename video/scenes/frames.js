// node frames.js <page> <outdir> <fps> <dur> [times...]  (times given -> stills only)
const { chromium } = require("playwright");
(async () => {
  const [page, out, fps, dur, ...times] = process.argv.slice(2);
  require("fs").mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on("console", (m) => m.type() === "error" && console.log("ERR", m.text().slice(0, 200)));
  p.on("pageerror", (e) => console.log("PAGEERR", e.message));
  await p.goto("http://localhost:8766/" + page); await p.waitForFunction(() => window.ready, null, { timeout: 120000 });
  await p.evaluate(() => document.fonts.ready);
  const list = times.length ? times.map(Number) : [...Array(Math.round(+fps * +dur)).keys()].map((i) => i / +fps);
  const t0 = Date.now();
  for (let i = 0; i < list.length; i++) {
    await p.evaluate((t) => window.renderAt(t), list[i]);
    await p.screenshot({ path: `${out}/f${String(i).padStart(5, "0")}.jpg`, type: "jpeg", quality: 92 });
    if (i % 60 === 0) console.log(i, ((Date.now() - t0) / (i + 1)).toFixed(0) + " ms/frame");
  }
  await b.close();
})();
