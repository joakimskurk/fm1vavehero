// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// node render.cjs OUTDIR W H FPS PORT LIST     LIST: "all:K/N" (each Nth frame from K) or seconds "0.3,1.2,.."
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const [OUT, W, H, FPS, PORT, LIST] = process.argv.slice(2), T = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', png: 'image/png', otf: 'font/otf', json: 'application/json', txt: 'text/plain' };
fs.mkdirSync(OUT, { recursive: true });
http.createServer((q, a) => { const f = path.join(__dirname, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { a.writeHead(e ? 404 : 200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream' }); a.end(d); }); }).listen(+PORT, async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: +W, height: +H } });
  p.on('console', (m) => { if (!/GPU stall|GL Driver/.test(m.text())) console.log('page:', m.text().slice(0, 600)); }); p.on('pageerror', (e) => { console.log('ERR', e.message); process.exit(1); });
  await p.goto(`http://localhost:${PORT}/film.html?w=${W}&h=${H}&fps=${FPS}`); await p.waitForFunction(() => window.ready, null, { timeout: 90000 });
  const n = await p.evaluate(() => window.total); let L; if (LIST.startsWith('all:')) { const [k, m] = LIST.slice(4).split('/').map(Number); L = [...Array(n).keys()].filter((i) => i % m === k); } else if (LIST.startsWith('from:')) { const [a, b, k, m] = LIST.slice(5).split('/').map(Number); L = []; for (let i = a; i < b; i++) if (i % m === k) L.push(i); } else L = LIST.split(',').map((s) => Math.round(+s * FPS));
  const t0 = Date.now(); let c = 0; for (const i of L) { const f = path.join(OUT, String(i).padStart(5, '0') + '.jpg'); if (LIST.startsWith('all:') && fs.existsSync(f)) continue; const u = await p.evaluate((i) => window.frame(i), i); fs.writeFileSync(f + '.tmp', Buffer.from(u.split(',')[1], 'base64')); fs.renameSync(f + '.tmp', f); c++; }
  console.log(`${c} frames, ${((Date.now() - t0) / Math.max(1, c)).toFixed(0)} ms each`); await b.close(); process.exit(0);
});
