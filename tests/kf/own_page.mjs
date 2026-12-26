// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// Your songs on the FM-1 (D20) from the installer's page, in Chromium (Playwright), with no FM-1: the page as
// web/make_site.py makes it, and behind its Web MIDI an FM-1 of the test's own whose song link is the firmware's own
// code (tests/kf/kl_serve.c: firmware/src/kf_lib.h as it is, the flash in memory). The page's buttons are pressed as
// a person would:
//   connect; .mid files picked (a tune, a long one for two slots, one with a built-in song's notes, one that is no MIDI
//   file); sent; a tune sent again replaces itself; BUSY in a song; the slots filled with Send all until one finds no
//   room; one removed
//   the list (D22): a song moved, dragged, taken out, put back, swapped for a file, all of them; as it came again; kept
//   when the FM-1 is switched off and on
//   the tabs: one page, each with its own address; My songs, Install and back with the FM-1 still connected
//   the files (D23): kept in the browser when the page is loaded again; Swap for one of them, dropped on a song, a card
//   dragged onto one
//   an install that stops, the FM-1 unplugged and back on a port the browser's old list lacks: Connect works, no reload
//   the safe start (remove them all); an older VaveHero (no answer, or an older link); another firmware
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
files['dropped-one.mid'] = tune('Dropped One', 21); files['dropped-two.mid'] = tune('Dropped Two', 22);
for (let k = 1; k <= 16; k++) files[`tune-${k}.mid`] = tune(`Tune ${k}`, k);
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
  // the ports there are now; an access keeps the ones there were when it was asked for (the worst a browser does)
  let ports, accesses = [];
  const plug = () => {
    const input = { id: 'in', name: 'FM-1', state: 'connected', connection: 'open', onmidimessage: null, open: async () => {} };
    const deliver = (bytes) => setTimeout(() => input.onmidimessage && input.onmidimessage({ data: Uint8Array.from(bytes) }), 3);
    const output = {
      id: 'out', name: 'FM-1', state: 'connected', connection: 'open', open: async () => {},
      send(data) {
        const a = Array.from(data), hex = a.map((x) => x.toString(16).padStart(2, '0')).join(' ');
        if (hex === 'f0 00 32 45 00 00 00 40 7f f7') {
          const d = new Array(34).fill(0); d[1] = 0x59; d[2] = 0x11;
          [...(window.FM1_ID || 'FM-1_950')].forEach((c, i) => { d[6 + i] = c.charCodeAt(0); });
          deliver([0xF0, ...pack7(d), 0xF7]);
        } else if (hex === 'f0 22 24 35 7f f7') window.fm1Unplug();       // an install: the cable comes out
        else if (a[1] === 0x7D) {
          window.fm1Frame(hex).then((l) => { if (l.length > 2) deliver(l.slice(2).split(' ').map((h) => parseInt(h, 16))); });
        }
      },
    };
    ports = [input, output];
  };
  window.fm1Unplug = () => { for (const p of ports) p.state = p.connection = 'disconnected'; for (const a of accesses) if (a.onstatechange) a.onstatechange({}); };
  window.fm1Plug = plug;
  plug();
  Object.defineProperty(Navigator.prototype, 'requestMIDIAccess', { configurable: true, value: async () => {
    const a = { inputs: new Map([['in', ports[0]]]), outputs: new Map([['out', ports[1]]]), onstatechange: null };
    accesses.push(a);
    return a;
  } });
});

const status = () => page.locator('#ownStatus').textContent();
const rows = (ul) => page.$$eval(`${ul} li`, (ls) => ls.map((l) => [...l.querySelectorAll('.n, .t, .m')].map((x) => x.textContent).filter(Boolean).join(' ')));
const slots = () => rows('#ownSlots');
const titles = async () => (await page.$$eval('#ownSlots li .t', (ls) => ls.map((l) => l.textContent))).join();
const free = () => page.locator('#ownFree').textContent();
const row = (title) => page.locator('#ownSlots li', { hasText: title });
const press = (title, name) => row(title).getByRole('button', { name }).click();
const saved = async (what) => { await until(async () => (await status()) === 'Saving…', `${what}: saving`, 2000); return until(async () => (await status()) === 'Saved on the FM-1.', what); };
const fm1List = async () => (await fm1Line('list')).replace(/^list ?/, '').split(' ').filter(Boolean).map(Number);   // (the songs' numbers, as SELECT goes)
const card = (title) => page.locator('.song').filter({ has: page.locator('.title, .file').getByText(title, { exact: true }) });
const cardMsg = (title) => card(title).locator('.msg').textContent();
const until = async (fn, what, ms = 15000) => {
  const end = Date.now() + ms;
  for (;;) { try { if (await fn()) return true; } catch (_) {} if (Date.now() > end) { console.log(`     (waited for ${what})`); return false; } await page.waitForTimeout(50); }
};
const shot = (name) => page.screenshot({ path: `${out}-${name}.png`, fullPage: false });
const send = async (title) => { await card(title).getByRole('button', { name: /^Send/ }).click(); await until(async () => !(await page.evaluate(() => document.querySelector('.song progress')))
  && !/Sending|Saving/.test(await cardMsg(title)), `${title} sent`); return cardMsg(title); };

const BUILT = SONG_FILES.map((f) => f.replace(/\.mid$/, '').replace(/-/g, ' ').toUpperCase()), N = BUILT.length;
const connect = async (what, want = 'Connected.', ms = 15000) => {
  await until(async () => !(await page.locator('#ownGo').isDisabled()), 'Connect on');
  await page.locator('#ownGo').click();
  return until(async () => (await status()) === want && !(await page.locator('#ownGo').isDisabled()), what, ms);
};
const tab = async (name) => { await page.locator('.bar nav a', { hasText: name }).click(); await page.waitForTimeout(50); };
const seen = () => page.$$eval('.tab', (ts) => ts.filter((t) => t.offsetParent).map((t) => t.id).join());
await page.goto(url);
check((await seen()) === 't-home' && (await page.title()) === 'VaveHero' && (await page.locator('.bar nav a').allTextContents()).join() === 'Home,Install,My songs,How to play', 'the tabs, Home open');
for (const [name, id] of [['Install', 't-install'], ['How to play', 't-play'], ['My songs', 't-own']]) {
  await tab(name);
  check((await seen()) === id && (await page.title()) === `${name} · VaveHero` && (await page.locator('.bar nav a[aria-current]').textContent()) === name, `the tab ${name}: that one alone`);
}
await page.goBack();
check(await until(async () => (await seen()) === 't-play', 'back'), 'Back: the tab before');
check((await page.locator('#t-play .sheet .card').count()) > 8 && await page.locator('#t-play svg').first().isVisible(), 'How to play: the cheat sheet, in the page');
for (const [hash, id, at] of [['install', 't-install'], ['songs', 't-own', '#songs'], ['video', 't-play', '#video'], ['nowhere', 't-home'], ['own', 't-own']]) {
  await page.goto('about:blank'); await page.goto(`${url}#${hash}`);
  check((await seen()) === id && (!at || await page.locator(at).evaluate((e) => { const r = e.getBoundingClientRect(); return r.top >= 60 && r.top < innerHeight; })), `a link to #${hash} opens ${id}`);
}
check(await until(async () => !(await page.locator('#ownGo').isDisabled()), 'Connect'), 'the page: Connect is there');
check(await connect('connected'), `connect: "${await status()}"`);
let s = await slots();
check((await titles()) === BUILT.join() && s[0] === '01 FIRST LIGHT EASY · built in' && s[N - 1] === `${N} YOZORA SPARK EXP · built in` &&
      /^18 of 18 slots free/.test(await free()) && await page.locator('#ownReset').isHidden() && await page.locator('#ownOffBox').isHidden(),
      `the whole list: the ${N} built-in songs in the FM-1's order, 18 slots free`);
await shot('list');

await page.locator('#ownFile').setInputFiles(['my-first-tune.mid', 'long-night-drive.mid', 'first-light.mid', 'notes.mid'].map(asFile));
await until(async () => (await page.locator('.song').count()) === 4, 'four cards');
check(/The same notes to play as the built-in FIRST LIGHT\./.test(await cardMsg('first-light.mid')), 'a built-in song\'s notes: the page says so');
check((await card('first-light.mid').getByRole('button', { name: /^Send/ }).count()) === 1, 'and it can be sent all the same');
await card('first-light.mid').getByRole('button', { name: /^Take/ }).click();
check((await page.locator('.song').count()) === 3, 'its card taken off the page');
check(/Could not read it: This is not a MIDI file/.test(await cardMsg('notes.mid')), 'no MIDI file: the import\'s own words');
check(/120 BPM · 0:2\d · 32 notes to play · 1\.2 KB, 1 slot/.test(await card('MY FIRST TUNE').locator('.facts2').textContent()), 'the tune: its facts');
await shot('picked');

let m = await send('MY FIRST TUNE');
check(m === `Saved: number ${N + 1} in the song list on the FM-1.`, `the tune sent: "${m}"`);
m = await send('LONG NIGHT DRIV');
check(new RegExp(`Saved: number ${N + 2}`).test(m), `the long one sent: "${m}"`);
s = await slots();
check(s.length === N + 2 && s[N] === `${N + 1} MY FIRST TUNE MED · yours, 1 slot` && s[N + 1] === `${N + 2} LONG NIGHT DRIV EXP · yours, 2 slots` &&
      /^15 of 18/.test(await free()) && await page.locator('#ownReset').isHidden(), `on the FM-1: ${JSON.stringify(s.slice(N))}`);
await shot('sent');

// ---- the list (D22)
const T = N, LONG = N + 1, B = [...Array(N).keys()], PIXEL = BUILT.indexOf('PIXEL PARADE'), COMET = BUILT.indexOf('COMET RALLY');   // the FM-1's numbers: the tune in slot 0, the long one in slot 1
const same = async (want, what) => { const l = await fm1List(); check(l.join() === want.join(), `${what} (${l.join(' ')})`); };
for (let k = 0; k < N; k++) await press('MY FIRST TUNE', /^Move MY FIRST TUNE up$/);
check(await saved('moved') && (await slots())[0].startsWith('01 MY FIRST TUNE'), 'the tune moved up to the top, press by press');
await same([T, ...B, LONG], 'the FM-1: the tune first');
check(await page.locator('#ownReset').isVisible(), 'the list is changed: the way back to the original is there');
await press('MY FIRST TUNE', /down$/); await saved('down');
await same([0, T, ...B.slice(1), LONG], 'one down');
await page.setViewportSize({ width: 860, height: 1500 });         // (the whole list in view: nothing scrolls under the drag)
await page.locator('#ownStatus').scrollIntoViewIfNeeded();
await row('LONG NIGHT DRIV').dragTo(row(BUILT[1])); await saved('dragged up');
await same([0, T, LONG, ...B.slice(1)], `the long one dragged up onto ${BUILT[1]}: before it`);
await row('FIRST LIGHT').dragTo(row('LONG NIGHT DRIV')); await saved('dragged down');
await same([T, LONG, ...B], 'FIRST LIGHT dragged down onto the long one: after it');
await page.setViewportSize({ width: 860, height: 1000 });
await press('PIXEL PARADE', /^Remove/); await press('FIRST LIGHT', /^Remove/); await saved('taken out');
check((await rows('#ownOff')).join() === 'FIRST LIGHT EASY · built in,PIXEL PARADE EASY · built in' && !/FIRST LIGHT|PIXEL/.test(await titles()), 'two built-in songs taken out: listed below, to put back');
await same([T, LONG, ...B.filter((k) => k !== 0 && k !== PIXEL)], 'the FM-1: without them');
await page.locator('#ownOff li', { hasText: 'PIXEL PARADE' }).getByRole('button', { name: /^Put/ }).click(); await saved('put back');
await same([T, LONG, ...B.filter((k) => k !== 0)], 'PIXEL PARADE put back: after BUBBLE HOP, where it was');
await shot('changed');

// Swap: a file takes a song's place: a built-in one is taken out, one of your own goes
const swap = async (title, file) => {
  const pickIt = page.waitForEvent('filechooser');
  await press(title, /^Swap/);
  if (await page.locator('#swapBox').isVisible()) await page.locator('#swapFile').click();   // (there are files here to choose: another one)
  await (await pickIt).setFiles(asFile(file));
  return until(async () => /in place of|Not saved|No room|number/.test(await card(file).locator('.msg').textContent()) && !(await page.locator('#ownGo').isDisabled()), `${title} swapped`);
};
await swap('COMET RALLY', 'tune-1.mid');
check(new RegExp(`^Saved: number ${String(COMET + 2).padStart(2, '0')} .*, in place of COMET RALLY\\.$`).test(await cardMsg('tune-1.mid')), `COMET RALLY swapped: "${await cardMsg('tune-1.mid')}"`);
await same([T, LONG, ...B.slice(1, COMET), N + 3, ...B.slice(COMET + 1)], 'the FM-1: TUNE 1 in its place');
await swap('MY FIRST TUNE', 'tune-2.mid');
check(/^Saved: number 01 .*, in place of MY FIRST TUNE\.$/.test(await cardMsg('tune-2.mid')), `your own swapped: "${await cardMsg('tune-2.mid')}"`);
await same([N, LONG, ...B.slice(1, COMET), N + 3, ...B.slice(COMET + 1)], 'the FM-1: TUNE 2 in its slot and its place');
check(/^14 of 18/.test(await free()), 'no slot lost by it');
m = await send('MY FIRST TUNE');
await same([N, LONG, ...B.slice(1, COMET), N + 3, ...B.slice(COMET + 1), N + 4], 'the tune sent again: a new song, last');

await fm1Line('busy 1');
await press('NEON CARRIER', /^Remove/);
check(await until(async () => /Not saved: the FM-1 is in a song/.test(await status()), 'busy') && /NEON CARRIER/.test(await titles()), 'in a song: the change is not saved, and the page shows the list as it is');
await fm1Line('busy 0');

for (const t of BUILT.filter((x) => x !== 'FIRST LIGHT' && x !== 'COMET RALLY')) await press(t, /^Remove/);
await saved('all out');
await same([N, LONG, N + 3, N + 4], 'every built-in song taken out: only yours on the FM-1');
check((await rows('#ownOff')).length === N, `the ${N} of them below, to put back`);
await shot('mine');
await fm1Line('safe 0');                         // (switched off and on)
check(await connect('refreshed'), 'switched off and on, Refresh');
check((await slots()).map((x) => x.slice(0, 2)).join() === '01,02,03,04' && /^TUNE 2,LONG NIGHT DRIV,TUNE 1,MY FIRST TUNE$/.test(await titles()), 'the same list after it');

await page.setViewportSize({ width: 390, height: 844 });           // a phone: no sideways scrolling
check(await page.evaluate(() => document.documentElement.scrollWidth <= 390), 'a phone\'s width: nothing wider than the screen');
await page.locator('#ownList').scrollIntoViewIfNeeded();
await shot('phone');
await page.setViewportSize({ width: 860, height: 1000 });

// ---- the slots: a song again in its own place, then filled
m = await send('MY FIRST TUNE');
check(/Saved: number 04/.test(m) && (await slots()).length === 4 && /^13 of 18/.test(await free()), 'the tune sent again: in its own place, nothing else moved');
await fm1Line('busy 1');
m = await send('MY FIRST TUNE');
check(/Not saved: the FM-1 is in a song/.test(m), `in a song: "${m}"`);
await fm1Line('busy 0');
await page.locator('#ownFile').setInputFiles([...Array(14).keys()].map((k) => asFile(`tune-${k + 3}.mid`)));
await until(async () => (await page.locator('#ownAll').textContent()) === 'Send all 14', 'Send all');
await page.locator('#ownAll').click();
check(await until(async () => /No room: remove one of your own/.test(await cardMsg('tune-16.mid')) && !(await page.locator('#ownGo').isDisabled()), 'full', 60000),
      `Send all: 13 more fill the FM-1, the last finds no room: "${await cardMsg('tune-16.mid')}"`);
check(/^0 of 18/.test(await free()) && (await slots()).length === 17, 'the slots full: 17 songs of your own, one of them in two slots');
await press('LONG NIGHT DRIV', /^Remove/);
check(await until(async () => /Removed LONG NIGHT DRIV/.test(await status()), 'removed'), `removed: "${await status()}"`);
check(/^2 of 18/.test(await free()), 'two slots free again');
m = await send('TUNE 16');
check(/Saved: number 17/.test(m), `TUNE 16 then: "${m}"`);
m = await send('LONG NIGHT DRIV');
check(/No room: this song needs two slots side by side/.test(m), `the long one, one slot free: "${m}"`);
await page.locator('#ownStatus').scrollIntoViewIfNeeded();
await shot('full');
await page.locator('#ownReset').click();
check(await until(async () => (await status()) === 'The original list is back.', 'reset') && (await titles()).startsWith(BUILT.join()) && (await slots()).length === N + 17 &&
      await page.locator('#ownReset').isHidden(), 'back to the original list: every built-in song in its place, yours after them');

// ---- Connect without loading the page again: after an install that stopped, and with the FM-1 on new ports
await tab('Install');
check((await page.locator('#chip').textContent()) === 'FM-1 connected', 'the Install tab: the FM-1 is still connected');
await page.locator('#ack').check();
await page.locator('#go').click();
check(await until(async () => /connection was lost/.test(await page.locator('#status').textContent()), 'the install stopped'), `an install, the cable pulled: "${await page.locator('#status').textContent()}"`);
await tab('My songs');
check(await until(async () => !(await page.locator('#ownGo').isDisabled()), 'Connect on again', 3000), 'Connect can be pressed again after it');
await page.evaluate(() => window.fm1Plug());
check(await connect('connected again') && (await slots()).length === N + 17, `plugged in again, Connect: "${await status()}"`);
await page.evaluate(() => window.fm1Unplug());
check(await until(async () => /was unplugged/.test(await status()), 'gone') && await page.locator('#ownList').isHidden(), `unplugged: "${await status()}"`);
await page.evaluate(() => window.fm1Plug());
check(await connect('connected once more'), `and back: "${await status()}"`);

// the safe start: the FM-1 crashed as it started, the songs are left alone; the page offers to remove them all
await press('CHROME HORIZON', /^Remove/); await saved('one out');
await fm1Line('safe 1');
await connect('safe', 'Connected, but the FM-1 started without your songs.');
check(await page.locator('#ownSafe').isVisible(), 'the safe start: the page says so');
check(await page.locator('#ownList').isHidden(), 'the safe start: no list, and the status says why');
await shot('safe');
await page.locator('#ownWipe').click();
check(await until(async () => /Your songs are removed/.test(await status()), 'wiped'), `remove them all: "${await status()}"`);
await fm1Line('safe 0');
await connect('refreshed');
check((await titles()) === BUILT.join() && /^18 of 18/.test(await free()), 'switched off and on: the built-in songs, as they came, and none of yours');

// ---- the files (D23): Swap offers the ones here; a file or a card dropped on a song takes its place; they are still
// here when the page is loaded again
await page.setViewportSize({ width: 1240, height: 1500 });
const where = async (title) => (await titles()).split(',').indexOf(title);
await press('GHOST PARTY', /^Swap/);
check(await page.locator('#swapBox').isVisible() && /^Swap GHOST PARTY for$/.test(await page.locator('#swapHead').textContent()), 'Swap: the files on the page to choose from');
await page.locator('#swapList button', { hasText: 'MY FIRST TUNE' }).click();
check(await until(async () => /in place of GHOST PARTY/.test(await status()), 'swapped for a card') && (await where('MY FIRST TUNE')) === BUILT.indexOf('GHOST PARTY') && await page.locator('#swapBox').isHidden(),
      `one of them chosen: "${await status()}"`);
await press('NEON CARRIER', /^Swap/); await page.locator('#swapNo').click();
check(await page.locator('#swapBox').isHidden() && (await where('NEON CARRIER')) > 0, 'Cancel: nothing changed');
const dropped = (name) => page.evaluateHandle(([n, b]) => { const d = new DataTransfer(); d.items.add(new File([Uint8Array.from(b)], n, { type: 'audio/midi' })); return d; }, [name, [...files[name]]]);
let dt = await dropped('dropped-one.mid');
await row('NEON CARRIER').dispatchEvent('dragover', { dataTransfer: dt });
check(await row('NEON CARRIER').evaluate((e) => e.classList.contains('onto')), 'a file over a song: the song lights up');
await row('NEON CARRIER').dispatchEvent('drop', { dataTransfer: dt });
check(await until(async () => /in place of NEON CARRIER/.test(await status()), 'dropped on a song') && (await where('DROPPED ONE')) === BUILT.indexOf('NEON CARRIER'), `dropped on it: "${await status()}"`);
const cards = await page.locator('.song').count();
dt = await dropped('dropped-two.mid');
await page.locator('#t-own h1').dispatchEvent('drop', { dataTransfer: dt });
check(await until(async () => (await page.locator('.song').count()) === cards + 1, 'dropped on the page') && (await where('DROPPED TWO')) < 0, 'dropped beside the list: added to the files, not sent');
await page.locator('.song', { hasText: 'DROPPED TWO' }).locator('.title').dragTo(row('TURBO NOIR'));
check(await until(async () => /in place of TURBO NOIR/.test(await status()), 'the card dragged') && (await where('DROPPED TWO')) === BUILT.indexOf('TURBO NOIR'), `its card dragged onto a song: "${await status()}"`);
await shot('wide');
const before = await titles(), all = await page.$$eval('.song .file', (l) => l.map((x) => x.textContent).sort().join());
await page.reload();
check(await until(async () => (await page.$$eval('.song .file', (l) => l.map((x) => x.textContent).sort().join())) === all, 'the files again') && (await seen()) === 't-own', 'the page loaded again: the same tab, and the files are still here');
check(await connect('connected') && (await titles()) === before && /^On the FM-1, number/.test(await cardMsg('DROPPED TWO')), `and each says where it is: "${await cardMsg('DROPPED TWO')}"`);
const [got] = await Promise.all([page.waitForEvent('download'), card('DROPPED TWO').getByRole('button', { name: /^Download/ }).click()]);
check(got.suggestedFilename() === 'dropped-two.mid' && Buffer.compare(readFileSync(await got.path()), Buffer.from(files['dropped-two.mid'])) === 0, 'a file downloaded: as it was picked');
await card('DROPPED TWO').getByRole('button', { name: /^Take/ }).click();
await page.reload();
check(await until(async () => (await page.locator('.song').count()) > 3, 'the files again') && (await page.locator('.song', { hasText: 'DROPPED TWO' }).count()) === 0, 'one taken off the page: not kept');
await page.setViewportSize({ width: 860, height: 1000 });

// an older VaveHero (no song link) and another firmware
await fm1Line('mute 1');
await page.reload();
await page.locator('#ownGo').click();
check(await until(async () => /too old for this page/.test(await status()), 'old', 12000), `an older VaveHero: "${await status()}"`);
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
  let links = 0;
  for (const t of ['Home', 'How to play', 'Install']) { await tab(t); links += await page.locator('a[href$="#own"]:visible').count(); }
  check(links === 0 && await page.locator('#go').isVisible(), 'a release without your songs (0.5): no tab for them, no link to them, Install as before');
  await page.goto(`http://127.0.0.1:${old.address().port}/#own`);
  check((await seen()) === 't-home', 'and a link to them opens Home');
  old.close();
}

await browser.close();
http.close();
fm1.stdin.end();
console.log(fails ? 'own_page: FAILED' : 'own_page: all passed');
process.exit(fails ? 1 : 0);
