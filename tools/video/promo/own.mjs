// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// The list on the FM-1 before and after six songs of the player's own, sent over the link as the page sends them
import { writeFileSync, readFileSync } from 'node:fs';
const R = '../../';                                // (it runs in build/promo)
const { makeSong, linkFrame, linkParse, LINK, crc32, listBytes } = (await import('./vhsong_web.mjs')).VHSONG;
const { tune } = await import(R + 'tests/kf/smf.mjs');
const names = ['DEMO FINAL V7', 'BEDROOM HIT', 'LATE NIGHT JAM', "MY BAND'S SONG", 'WEIRD IDEA 3', 'YOUR SONG'];
const L = ['300 btn 12']; let seq = 1; const keys = [];
const f = (t, cmd, b) => L.push(`${t} sysex ${linkFrame(cmd, seq++ & 255, b).map((x) => x.toString(16)).join(' ')}`);
let t = 3000;                                      // 0.3-3 s: the list as it came; then a song every 400 ms, first on the list
names.forEach((n, i) => {
  const s = makeSong(tune(n, i), n + '.mid'), d = s.data, c = crc32(d); if (s.check) throw n + ' ' + s.check;
  f(t, LINK.BEGIN, [i, d.length & 255, d.length >> 8, c & 255, c >>> 8 & 255, c >>> 16 & 255, c >>> 24]); let u = t + 10;
  for (let o = 0; o < d.length; o += 384) { f(u, LINK.DATA, [o & 255, o >> 8, ...d.subarray(o, o + 384)]); u += 10; }
  f(u, LINK.COMMIT, []); keys.unshift({ hash: s.hash, own: true, off: false });
  f(u + 20, LINK.LIST, listBytes(keys)); L.push(`${u + 40} enc 0 -30`); t += 400;
});
for (let k = 0; k < 6; k++) L.push(`${t + 600 + k * 200} enc 0 1`);
L.push(`${t + 3000} end`); L.sort((a, b) => parseInt(a) - parseInt(b));
writeFileSync('takes/own.txt', L.join('\n') + '\n');
