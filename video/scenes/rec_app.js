// CDP screencast of the real app; writes frames + timestamps + phase marks
const { chromium } = require("playwright"); const fs = require("fs");
(async () => {
  const out = process.argv[2]; fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 } });
  await ctx.route(/tile\.openstreetmap\.org/, (r) => r.abort());
  const p = await ctx.newPage();
  console.log("go"); await p.goto("http://localhost:8765/?lite"); await p.waitForTimeout(2500); console.log("loaded");
  await p.evaluate(() => localStorage.setItem("domino.seen", "1")); await p.reload(); await p.waitForTimeout(2500); await p.waitForFunction(() => document.getElementById("status").classList.contains("ready"), null, { timeout: 60000 });
  await p.waitForTimeout(4000);
  await p.addStyleTag({ content: `#cur{position:fixed;z-index:99999;width:26px;height:26px;margin:-4px 0 0 -4px;pointer-events:none;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M3 2l7 19 2.5-7.5L20 11z' fill='%231d1a16' stroke='white' stroke-width='1.5'/%3E%3C/svg%3E") no-repeat;transition:transform .12s}#cur.dn{transform:scale(.8)}` });
  await p.evaluate(() => { const c = document.createElement("div"); c.id = "cur"; document.body.append(c); c.style.left = "1100px"; c.style.top = "600px";
    
    addEventListener("mousedown", () => c.classList.add("dn"), true); addEventListener("mouseup", () => c.classList.remove("dn"), true); });
  await p.mouse.move(1100, 600);
  const cdp = await ctx.newCDPSession(p); const meta = []; let n = 0; const t0 = Date.now(); const marks = {};
  cdp.on("Page.screencastFrame", async (f) => { const name = `s${String(n++).padStart(5, "0")}.jpg`; fs.writeFileSync(`${out}/${name}`, Buffer.from(f.data, "base64")); meta.push([name, f.metadata.timestamp]); try { await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }); } catch {} });
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 88, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
  const mark = (k) => { marks[k] = Date.now() / 1000; console.log("mark", k, (Date.now() - t0) / 1000); };
  const moveTo = async (sel, ms = 900) => { await p.evaluate(([sel, ms]) => { const e = document.querySelector(sel); const r = e.getBoundingClientRect(); const c = document.getElementById("cur"); c.style.transition = `left ${ms}ms cubic-bezier(.4,0,.2,1), top ${ms}ms cubic-bezier(.4,0,.2,1), transform .12s`; c.style.left = (r.x + r.width / 2) + "px"; c.style.top = (r.y + r.height / 2) + "px"; }, [sel, ms]); await p.waitForTimeout(ms + 150); };
  const moveXY = async (x, y, ms = 900) => { await p.evaluate(([x, y, ms]) => { const c = document.getElementById("cur"); c.style.transition = `left ${ms}ms cubic-bezier(.4,0,.2,1), top ${ms}ms cubic-bezier(.4,0,.2,1)`; c.style.left = x + "px"; c.style.top = y + "px"; }, [x, y, ms]); await p.waitForTimeout(ms + 100); };
  const click = async (sel) => { await moveTo(sel); await p.evaluate((sel) => { const c = document.getElementById("cur"); c.classList.add("dn"); setTimeout(() => c.classList.remove("dn"), 140); document.querySelector(sel).click(); }, sel); };
  // 1. the blind spot (first screen), then its top case
  mark("A"); await p.waitForTimeout(1500);
  await moveTo(".blind .stats3", 1200); await p.waitForTimeout(2500);
  await click('[data-act="top"]'); await p.waitForTimeout(7000);
  await moveXY(1700, 520, 900); await p.waitForTimeout(2500);
  mark("B");
  // 2. the 2015 cascade
  await click('#seg [data-mode="flagged"]'); await p.waitForTimeout(600);
  await click('#home'); await p.waitForTimeout(1500);
  await click('[data-act="story"]'); await p.waitForTimeout(7000);
  mark("C");
  // 3. live Cypher
  await click('#seg [data-mode="cypher"]'); await p.waitForTimeout(1400);
  await click('#ex button:nth-of-type(5)'); await p.waitForTimeout(3000);
  await click('#ex button:nth-of-type(1)'); await p.waitForTimeout(3500);
  mark("D");
  // 4. the warning agent and its Checker
  await click('#seg [data-mode="agent"]'); await p.waitForTimeout(1200);
  await click('#ago'); await p.waitForSelector('.checker', { timeout: 60000 }); await p.waitForTimeout(1500);
  await p.evaluate(() => { const o = document.getElementById("aout"); o.scrollTo({ top: o.querySelector(".ans").offsetTop - 20, behavior: "smooth" }); }); await p.waitForTimeout(2500);
  await moveTo(".checker .kicker", 900);
  await p.evaluate(() => { const o = document.getElementById("aout"); o.scrollTo({ top: o.querySelector(".checker").offsetTop - 40, behavior: "smooth" }); }); await p.waitForTimeout(5000);
  mark("E"); await p.waitForTimeout(500);
  await cdp.send("Page.stopScreencast"); await p.waitForTimeout(300);
  fs.writeFileSync(`${out}/meta.json`, JSON.stringify({ frames: meta, marks }));
  console.log("frames", meta.length, "secs", (Date.now() - t0) / 1000); await b.close();
})();
