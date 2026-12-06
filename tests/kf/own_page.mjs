// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// Your songs on the FM-1 (D20) from the installer's page, in Chromium (Playwright), with no FM-1: the page as
// web/make_site.py makes it, and behind its Web MIDI an FM-1 of the test's own whose song link is the firmware's own
// code (tests/kf/kl_serve.c: firmware/src/kf_lib.h as it is, the flash in memory). The page's buttons are pressed as
// a person would:
//   connect; .mid files picked (a tune, a long one for two slots, a built-in song, one that is no MIDI file); sent; a
//   tune sent again replaces itself; BUSY in a song; the slots filled until a long one finds no room; one removed;
//   the safe start (remove them all); an older VaveHero (no answer); another firmware
//   and a site made for a release without them (OLD_SITE_DIR, e.g. 0.5): no song library shown, nothing broken
//   node tests/kf/own_page.mjs SITE_DIR KL_SERVE OUT_PREFIX [OLD_SITE_DIR]
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join, extname } from 'node:path';
import { tune, long } from './smf.mjs';
import { ROOT, SONG_FILES } from '../../tools/ref_import.mjs';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const [site, serveBin, out, oldSite] = process.argv.slice(2);
let fails = 0;
const check = (ok, what) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}`); if (!ok) fails++; };

// ---- the FM-1's end: kl_serve, a line in and a line out
const fm1 = spawn(serveBin, [], { stdio: ['pipe', 'pipe', 'inherit'] });
let buf = '', waiting = [];
fm1.stdout.on('data', (d) => { buf += d; let i; while ((i = buf.indexOf('\n')) >= 0) { const l = buf.slice(0, i); buf = buf.slice(i + 1); waiting.shift()(l); } });
const fm1Line = (l) => new Promise((r) => { waiting.push(r); fm1.stdin.write(l + '\n'); });

// ---- the site, served
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png', '.gif': 'image/gif', '.jpg': 'image/jpeg', '.mp4': 'video/mp4' };
const serve = (dir) => createServer((q, a) => {
  const p = join(dir, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html'));
  if (!p.startsWith(dir) || !existsSync(p)) { a.writeHead(404); a.end(); return; }
  a.writeHead(200, { 'content-type': TYPES[extname(p)] || 'application/octet-stream' }); a.end(readFileSync(p));
});
const http = serve(site);
await new Promise((r) => http.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${http.address().port}/`;

// ---- the files a person would pick
const files = {
  'my-first-tune.mid': tune('My First Tune'),
  'long-night-drive.mid': long('Long Night Drive'),
  'first-light.mid': readFileSync(join(ROOT, 'songs', SONG_FILES[0])),     // (FIRST LIGHT, a built-in song)
  'notes.mid': Buffer.from('these are not the notes you are looking for'),
};
for (let k = 1; k <= 6; k++) files[`tune-${k}.mid`] = tune(`Tune ${k}`, k);
const asFile = (name) => ({ name, mimeType: 'audio/midi', buffer: Buffer.from(files[name]) });

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 860, height: 1000 } });
page.on('pageerror', (e) => { console.log('page error:', e.message); fails++; });
page.on('dialog', (d) => d.accept());
await page.exposeFunction('fm1Frame', (hex) => fm1Line(hex));
await page.addInitScript(() => {
  // a Web MIDI with one FM-1 on it: the update protocol's handshake answered with window.FM1_ID, VaveHero's frames
  // passed to kl_serve
  const pack7 = (d) => { const o = []; let acc = 0, nb = 0; for (const b of d) { acc |= b << nb; nb += 8; while (nb >= 7) { o.push(acc & 0x7F); acc >>>= 7; nb -= 7; } } if (nb) o.push(acc & 0x7F); return o; };
  const input = { id: 'in', name: 'FM-1', state: 'connected', connection: 'open', onmidimessage: null, open: async () => {} };
  const deliver = (bytes) => setTimeout(() => input.onmidimessage && input.onmidimessage({ data: Uint8Array.from(bytes) }), 3);
  const output = {
    id: 'out', name: 'FM-1', state: 'connected', connection: 'open', open: async () => {},
    send(data) {
      const a = Array.from(data), hex = a.map((x) => x.toString(16).padStart(2, '0')).join(' ');
      window.FM1_SENT = (window.FM1_SENT || 0) + 1;
      if (hex === 'f0 00 32 45 00 00 00 40 7f f7') {
        const d = new Array(34).fill(0); d[1] = 0x59; d[2] = 0x11;
        [...(window.FM1_ID || 'FM-1_950')].forEach((c, i) => { d[6 + i] = c.charCodeAt(0); });
        deliver([0xF0, ...pack7(d), 0xF7]);
      } else if (a[1] === 0x7D) {
        window.fm1Frame(hex).then((l) => { if (l.length > 2) deliver(l.slice(2).split(' ').map((h) => parseInt(h, 16))); });
      }
    },
  };
  const access = { inputs: new Map([['in', input]]), outputs: new Map([['out', output]]), onstatechange: null };
  Object.defineProperty(Navigator.prototype, 'requestMIDIAccess', { configurable: true, value: async () => access });
});

const status = () => page.locator('#ownStatus').textContent();
const slots = () => page.$$eval('#ownSlots li', (ls) => ls.map((l) => l.innerText.replace(/\s+/g, ' ').trim()));
const card = (title) => page.locator('.song', { hasText: title });
const cardMsg = (title) => card(title).locator('.msg').textContent();
const until = async (fn, what, ms = 15000) => {
  const end = Date.now() + ms;
  for (;;) { try { if (await fn()) return true; } catch (_) {} if (Date.now() > end) { console.log(`     (waited for ${what})`); return false; } await page.waitForTimeout(50); }
};
const shot = (name) => page.screenshot({ path: `${out}-${name}.png`, fullPage: false });
const send = async (title) => { await card(title).getByRole('button', { name: /^Send/ }).click(); await until(async () => !(await page.evaluate(() => document.querySelector('.song progress')))
  && !/Sending|Saving/.test(await cardMsg(title)), `${title} sent`); return cardMsg(title); };

await page.goto(url);
await page.locator('#own').scrollIntoViewIfNeeded();
check(await until(async () => !(await page.locator('#ownGo').isDisabled()), 'Connect'), 'the page: Connect is there');
await page.locator('#ownGo').click();
check(await until(async () => (await status()) === 'Connected.', 'connected'), `connect: "${await status()}"`);
check((await slots()).join() === 'None yet: pick a MIDI file below.' && /8 of 8 slots free/.test(await page.locator('#ownFree').textContent()),
      'the FM-1: none of your songs yet, 8 slots free');

await page.locator('#ownFile').setInputFiles(['my-first-tune.mid', 'long-night-drive.mid', 'first-light.mid', 'notes.mid'].map(asFile));
await until(async () => (await page.locator('.song').count()) === 4, 'four cards');
check(/It is one of the built-in songs/.test(await cardMsg('first-light.mid')), 'a built-in song: the page says so, no Send');
check((await card('first-light.mid').getByRole('button', { name: /^Send/ }).count()) === 0, 'a built-in song: nothing to send');
check(/Could not read it: This is not a MIDI file/.test(await cardMsg('notes.mid')), 'no MIDI file: the import\'s own words');
check(/120 BPM · 0:2\d · 32 notes to play · 1\.2 KB, 1 slot/.test(await card('MY FIRST TUNE').locator('.facts2').textContent()), 'the tune: its facts');
await shot('picked');

let m = await send('MY FIRST TUNE');
check(/Saved: number 09/.test(m), `the tune sent: "${m}"`);
m = await send('LONG NIGHT DRIV');
check(/Saved: number 10/.test(m), `the long one sent: "${m}"`);
let s = await slots();
check(s.length === 2 && /^09 MY FIRST TUNE MED · 1 slot/.test(s[0]) && /^10 LONG NIGHT DRIV EXP · 2 slots/.test(s[1]) &&
      /5 of 8 slots free/.test(await page.locator('#ownFree').textContent()), `on the FM-1: ${JSON.stringify(s)}`);
await shot('sent');
await page.setViewportSize({ width: 390, height: 844 });           // a phone: no sideways scrolling
check(await page.evaluate(() => document.documentElement.scrollWidth <= 390), 'a phone\'s width: nothing wider than the screen');
await page.locator('#ownList').scrollIntoViewIfNeeded();
await shot('phone');
await page.setViewportSize({ width: 860, height: 1000 });

m = await send('MY FIRST TUNE');
s = await slots();
check(/Saved: number 09/.test(m) && s.length === 2 && /5 of 8/.test(await page.locator('#ownFree').textContent()), 'the tune sent again: in its own place, nothing else moved');

await fm1Line('busy 1');
m = await send('MY FIRST TUNE');
check(/Not saved: the FM-1 is in a song/.test(m), `in a song: "${m}"`);
await fm1Line('busy 0');

await page.locator('#ownFile').setInputFiles([1, 2, 3, 4, 5, 6].map((k) => asFile(`tune-${k}.mid`)));
for (let k = 1; k <= 5; k++) { m = await send(`TUNE ${k}`); check(/Saved: number/.test(m), `TUNE ${k}: "${m}"`); }
check(/0 of 8 slots free/.test(await page.locator('#ownFree').textContent()), 'the slots full');
m = await send('TUNE 6');
check(/No room: remove a song first/.test(m), `one more: "${m}"`);
await page.locator('#ownSlots li', { hasText: 'LONG NIGHT DRIV' }).getByRole('button', { name: 'Remove' }).click();
check(await until(async () => /Removed LONG NIGHT DRIV/.test(await status()), 'removed'), `removed: "${await status()}"`);
check(/2 of 8 slots free/.test(await page.locator('#ownFree').textContent()), 'two slots free again');
m = await send('TUNE 6');
check(/Saved: number/.test(m), `TUNE 6 then: "${m}"`);
m = await send('LONG NIGHT DRIV');
check(/No room: this song needs two slots side by side/.test(m), `the long one, one slot free: "${m}"`);
await page.locator('#ownStatus').scrollIntoViewIfNeeded();
await shot('full');

// the safe start: the FM-1 crashed as it started, the songs are left alone; the page offers to remove them all
await fm1Line('safe 1');
await page.locator('#ownGo').click();
check(await until(async () => await page.locator('#ownSafe').isVisible(), 'safe'), 'the safe start: the page says so');
check(await page.locator('#ownList').isHidden() && /without your songs/.test(await status()), 'the safe start: no list, and the status says why');
await shot('safe');
await page.locator('#ownWipe').click();
check(await until(async () => /Your songs are removed/.test(await status()), 'wiped'), `remove them all: "${await status()}"`);
await fm1Line('safe 0');
await page.locator('#ownGo').click();
await until(async () => (await status()) === 'Connected.' && (await slots()).length === 1, 'refreshed');
check((await slots()).join() === 'None yet: pick a MIDI file below.' && /8 of 8/.test(await page.locator('#ownFree').textContent()),
      'switched off and on: none left');

// an older VaveHero (no song link) and another firmware
await fm1Line('mute 1');
await page.reload();
await page.locator('#ownGo').click();
check(await until(async () => /cannot take songs yet/.test(await status()), 'old', 12000), `an older VaveHero: "${await status()}"`);
await fm1Line('mute 0');
await page.evaluate(() => { window.FM1_ID = 'FM-1_956'; });   // a release of VaveHero, not the page's own build
await page.locator('#ownGo').click();
check(await until(async () => (await status()) === 'Connected.', 'release'), `a VaveHero release (FM-1_956): "${await status()}"`);
await page.reload();
await page.evaluate(() => { window.FM1_ID = 'FM-1_101'; });
await page.locator('#ownGo').click();
check(await until(async () => /another firmware/.test(await status()), 'other'), `another firmware: "${await status()}"`);

// a site for a release without your songs: the page shows none of it, and installs as before
if (oldSite) {
  const old = serve(oldSite);
  await new Promise((r) => old.listen(0, '127.0.0.1', r));
  await page.goto(`http://127.0.0.1:${old.address().port}/`);
  await page.waitForTimeout(500);
  check(await page.locator('#ownSection').isHidden() && await page.locator('#ownLink').isHidden() &&
        await page.locator('#go').isVisible() && !(await page.locator('a[href="#own"]').isVisible()),
        'a release without your songs (0.5): no song library, no link to it, Install as before');
  old.close();
}

await browser.close();
http.close();
fm1.stdin.end();
console.log(fails ? 'own_page: FAILED' : 'own_page: all passed');
process.exit(fails ? 1 : 0);
