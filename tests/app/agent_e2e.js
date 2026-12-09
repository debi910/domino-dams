// End-to-end test of the in-app agent (no real API key, no paid API):
//   python3 -m http.server 8765 --directory app &   python3 tests/app/mock_llm.py &   node tests/app/agent_e2e.js
const { chromium } = require('playwright');
const fails = []; const expect = (cond, what) => { if (!cond) fails.push(what); };
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.addInitScript(() => localStorage.setItem('domino.seen','1'));
  await p.goto('http://localhost:8765/?lite'); await p.waitForSelector('.blind');
  await p.click('#seg [data-mode="agent"]'); await p.waitForSelector('#agentpane:not(.hidden)');
  const summary = async () => (await p.$$eval('.checker .kicker', els => els.map(e => e.textContent))).join(' | ');
  for (let i = 0; i < 3; i++) {
    await p.selectOption('#arun', String(i)); await p.click('#ago'); await p.waitForSelector('.checker', { timeout: 60000 });
    const sm = await summary(); expect(/(\d+) of \1 checks pass/.test(sm), 'replay ' + i); console.log('replay', i, sm, (await p.$$eval('.checker li.no', e => e.map(x => x.textContent))).join(' / '));
    
  }
  await p.click('#amodes [data-m="guided"]'); await p.fill('#aid', 'SCD01717'); await p.click('#ago'); await p.waitForSelector('.checker', { timeout: 60000 });
  { const sm = await summary(); expect(/(\d+) of \1 checks/.test(sm), 'guided SC'); console.log('guided SC', sm); } 
  await p.fill('#aid', ''); await p.click('#ago'); await p.waitForSelector('.checker'); console.log('guided default', await summary());
  await p.click('#amodes [data-m="byo"]');
  await p.fill('#abase', 'http://127.0.0.1:8799'); await p.fill('#akey', 'test'); await p.click('#ago'); await p.waitForSelector('.checker', { timeout: 60000 });
  { const sm = await summary(); expect(/(\d+) of \1 checks/.test(sm), 'anthropic'); console.log('anthropic mock', sm); }
  await p.selectOption('#aprov', 'compat'); await p.fill('#abase', 'http://127.0.0.1:8799/v1'); await p.click('#alist'); await p.waitForTimeout(500);
  console.log('model after list:', await p.inputValue('#amodel'));
  await p.click('#ago'); await p.waitForSelector('.checker', { timeout: 60000 });
  { const bad = await p.$$eval('.checker li.no', e => e.map(x => x.textContent)); expect(bad.length === 1 && /3400 vs 3482/.test(bad[0]), 'checker catches planted error'); }
  console.log('openai mock', await summary(), (await p.$$eval('.checker li.no', e => e.map(x => x.textContent))).join(' / '));
  console.log('errors:', errs.join(' ; ') || 'none');
  expect(!errs.length, 'no page errors');
  await b.close();
  console.log(fails.length ? 'FAILED: ' + fails.join(', ') : 'ALL AGENT CHECKS PASSED'); process.exit(fails.length ? 1 : 0);
})();
