// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// Your own songs (D20) in the whole app on the host (tests/host.c), the way the page does it:
//   1. a .mid made here (a little tune of its own: melody, bass, drums), through the reference's import and packed
//      (tools/vhsong_lib.mjs), and the extreme song tests/kf/kf_lib_test.c writes (every limit, two slots)
//   2. sent over the link as SysEx frames: HELLO, BEGIN, DATA ..., COMMIT; the song list with them (screens); the
//      tune played on AUTO to its results; the extreme one played a while; a song sent while one plays (BUSY);
//      the tune deleted; the safe start (VH_SAFE=1: the last start crashed) shows none and says so;
//      the list changed (D22): the tune first, then alone, no song at all, the list as it came
//   3. every answer checked
//   node tests/kf/own_app.mjs HOST_BINARY OUT_PREFIX EXTREME.vhs
import { writeFileSync, readFileSync, existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { songTables, packSong, checkSong, crc32, linkFrame, linkParse, parseHello, parseSongs, parseList,
         listBytes, LINK, LIST_RESET, VHS, span } from '../../tools/vhsong_lib.mjs';
import { R, ROOT, SONG_FILES } from '../../tools/ref_import.mjs';
import { tune as makeTune } from './smf.mjs';

const [bin, out, extremePath] = process.argv.slice(2);
let fails = 0;
const check = (ok, what) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}`); if (!ok) fails++; };

// ---- a .mid of the test's own (tests/kf/smf.mjs: melody, bass, drums)
const mid = makeTune('My First Tune');
writeFileSync(`${out}-tune.mid`, mid);
const { song } = R.importSong(R.parseMidi(mid), 'my-first-tune.mid');
const tune = packSong(songTables(song, R.buildChart(song).notes));
const extreme = new Uint8Array(readFileSync(extremePath));
check(checkSong(tune) === 0 && song.title === 'MY FIRST TUNE', `the tune through the import: "${song.title}", ${tune.length} B, ${song.events.length} band notes, checks`);
check(checkSong(extreme) === 0 && span(extreme.length) === 2, `the extreme song: ${extreme.length} B, two slots, checks`);

// ---- the script
const lines = [];
let seq = 0;
const want = [];                                 // what each frame's answer must be
const frame = (t, cmd, bytes, status, note) => { lines.push(`${t} sysex ${linkFrame(cmd, seq & 0xFF, bytes).map(x => x.toString(16).padStart(2, '0')).join(' ')}`); want.push({ cmd, seq: seq & 0xFF, status, note }); seq++; };
function sendSong(t, slot, data, status = 0) {
  const c = crc32(data);
  frame(t, LINK.BEGIN, [slot, data.length & 255, data.length >> 8, c & 255, (c >>> 8) & 255, (c >>> 16) & 255, c >>> 24], status === 1 ? 1 : 0, `BEGIN slot ${slot}`);
  if (status === 1) return t + 5;
  for (let o = 0; o < data.length; o += VHS.chunk) frame(t += 2, LINK.DATA, [o & 255, o >> 8, ...data.slice(o, o + VHS.chunk)], 0, `DATA ${o}`);
  frame(t += 2, LINK.COMMIT, [], status, `COMMIT slot ${slot}`);
  return t + 5;
}
const L = (t, s) => lines.push(`${t} ${s}`);
L(300, 'btn 12');                                // splash -> the songs
const NSONG = SONG_FILES.length;
const slotsAt = (t, note) => frame(t, LINK.SONGS, [NSONG], 0, `SONGS, the first eight slots: ${note}`);
frame(800, LINK.HELLO, [], 0, 'HELLO');
slotsAt(810, 'empty');
let t = sendSong(1000, 0, tune);
t = sendSong(t + 100, 1, extreme);
slotsAt(t + 50, 'two songs');
L(2500, `enc 0 ${NSONG}`); L(2700, 'shot');      // SELECT to the tune (the first after the built-in songs)
L(2900, 'enc 0 1'); L(3100, 'shot');             // the extreme one (its title cut to fit)
L(3300, 'enc 0 -1'); L(3400, 'btn 11'); L(3500, 'btn 12');   // the tune, AUTO, PLAY
L(9000, 'shot');
sendSong(9500, 3, tune, 1);                      // in a song: BUSY
L(27000, 'shot');                                // its results
L(27500, 'btn 8'); L(27700, 'enc 0 1'); L(27900, 'btn 12');  // the songs, the extreme one, PLAY (AUTO still on)
L(32000, 'shot'); L(37000, 'shot');
L(37500, 'btn 8');
frame(38000, LINK.DELETE, [0], 0, 'DELETE the tune');
slotsAt(38100, 'the extreme one left');
L(38500, 'shot');
L(39000, 'end');
writeFileSync(`${out}-script.txt`, lines.join('\n') + '\n');

const run = (env) => execFileSync(bin, [out, `${out}-script.txt`], { env: { ...process.env, ...env }, maxBuffer: 1 << 28 }).toString();
const log = run({});
const answersOf = (o) => o.split('\n').filter(l => l.includes('SysEx out')).map(l => linkParse(l.split('SysEx out')[1].trim().split(' ').map(h => parseInt(h, 16))));
const answers = answersOf(log);
check(answers.length === want.length, `an answer to each frame (${answers.length} of ${want.length})`);
let bad = 0;
want.forEach((w, i) => {
  const a = answers[i];
  if (!a || a.cmd !== w.cmd || a.seq !== w.seq || a.status !== w.status) { if (bad++ < 5) console.log(`     ${w.note}: wanted ${w.status}, got ${a ? a.status : 'nothing'}`); }
});
check(!bad, 'each answer as it should be: saved, BUSY in a song, deleted');
const hello = parseHello(answers.find(a => a && a.cmd === LINK.HELLO).bytes);
check(hello.version === 2 && hello.nslot === 18 && hello.nbuiltin === NSONG && !hello.safe && !hello.own, `HELLO: version 2, ${hello.nslot} slots, ${NSONG} built-in songs`);
const slots = answers.filter(a => a && a.cmd === LINK.SONGS).map(a => parseSongs(a.bytes).songs);
check(slots.length === 3 && slots[0].every(s => !s.used) && slots[1][0].used === 1 && slots[1][0].title === 'MY FIRST TUNE' &&
      slots[1][1].used === 1 && slots[1][2].used === 2 && slots[2][0].used === 0 && slots[2][1].used === 1,
      'SONGS: empty, then the tune in slot 0 and the extreme one in 1 and 2, then the tune gone');
check(/slot 0 saved \(\d+ B, 1 slot\)/.test(log) && /slot 1 saved \(\d+ B, 2 slots\)/.test(log) && /slot 0 cleared/.test(log), 'the flash: saved in one slot, in two, the first cleared');
for (const ms of [2700, 3100, 9000, 27000, 32000, 37000, 38500]) check(existsSync(`${out}-${ms}.ppm`), `the screen at ${ms} ms`);

// the safe start: the songs stay where they are, but are neither read nor listed; HELLO says so
writeFileSync(`${out}-safe-script.txt`, [...lines.filter(l => / sysex /.test(l) && +l.split(' ')[0] < 2500),
  `2600 sysex ${linkFrame(LINK.HELLO, 99, []).map(x => x.toString(16)).join(' ')}`,
  `2650 sysex ${linkFrame(LINK.SONGS, 100, [NSONG]).map(x => x.toString(16)).join(' ')}`, '2700 end'].join('\n') + '\n');
const safe = execFileSync(bin, [`${out}-safe`, `${out}-safe-script.txt`], { env: { ...process.env, VH_SAFE: '1' }, maxBuffer: 1 << 28 }).toString();
const sa = answersOf(safe), at99 = sa.find(a => a && a.seq === 99), at100 = sa.find(a => a && a.seq === 100);
check(sa.some(a => a && a.cmd === LINK.BEGIN && a.status === 9) && at99 && parseHello(at99.bytes).safe && at100 && parseSongs(at100.bytes).songs.every(s => !s.used),
      'the safe start (VH_SAFE=1): nothing saved (SAFE), no songs read, HELLO says so');

// the list changed (D22): LIST's answers give the order, the screens show it
const builtin = SONG_FILES.map(f => ({ hash: R.importSong(R.parseMidi(new Uint8Array(readFileSync(`${ROOT}/songs/${f}`))), f).song.hash, own: false, off: false }));
const mine = { hash: song.hash, own: true, off: false }, taken = builtin.map(k => ({ ...k, off: true }));
lines.length = want.length = 0;
const list = (t, keys, note) => { frame(t, LINK.LIST, Array.isArray(keys) ? listBytes(keys) : [keys], 0, note); frame(t + 20, LINK.LIST, [], 0, `${note}: read`); };
L(300, 'btn 12');
sendSong(500, 0, tune);
frame(700, LINK.LIST, [], 0, 'as it came: read');
L(800, `enc 0 ${NSONG}`); L(1000, 'shot');       // SELECT to the tune, last
list(1100, [mine, ...builtin], 'the tune first');
L(1400, 'shot');                                 // (SELECT went with it: row 1)
list(1500, [mine, ...taken], 'the tune alone');
L(1800, 'shot'); L(1900, 'btn 11'); L(2000, 'btn 12');       // AUTO, PLAY: the tune, number 01
L(6000, 'shot'); L(6100, 'btn 8');
frame(6300, LINK.DELETE, [0], 0, 'DELETE the tune');         // no song left: MIDI MODE is the only row, and PLAY goes there
L(6500, 'shot'); L(6600, 'enc 0 3'); L(6700, 'enc 0 -5'); L(6800, 'btn 12'); L(7100, 'shot'); L(7200, 'btn 8');
list(7500, LIST_RESET, 'as it came again');
L(7800, 'shot'); L(7900, 'end');
writeFileSync(`${out}-list-script.txt`, lines.join('\n') + '\n');
const la = answersOf(execFileSync(bin, [`${out}-list`, `${out}-list-script.txt`], { maxBuffer: 1 << 28 }).toString());
check(la.length === want.length && la.every((a, i) => a && a.cmd === want[i].cmd && a.status === 0), `the list: an OK to each frame (${la.length} of ${want.length})`);
const got = la.filter(a => a && a.cmd === LINK.LIST && a.bytes.length).map(a => JSON.stringify(parseList(a.bytes)));
[[...builtin, mine], [mine, ...builtin], [mine, ...taken], builtin].forEach((w, i) =>
  check(got[i] === JSON.stringify(w), ['as it came: the built-in songs, then the tune', 'the tune first', 'the tune alone, every built-in song taken out', 'the tune deleted, the list as it came again'][i]));
for (const ms of [1000, 1400, 1800, 6000, 6500, 7100, 7800]) check(existsSync(`${out}-list-${ms}.ppm`), `the list: the screen at ${ms} ms`);
console.log(fails ? 'own_app: FAILED' : 'own_app: all passed');
process.exit(fails ? 1 : 0);
