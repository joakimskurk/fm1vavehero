// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// A song as the firmware plays it, from what the reference's import makes of a .mid (R: its parseMidi, importSong and
// buildChart). One place for both kinds of song:
//   tools/mid2vavehero.mjs   the built-in songs, as C tables (firmware/gen/kf_songs.h)
//   web/vhsong.js            your own songs (D20), packed as VHS1 for the FM-1's slots (firmware/src/kf_lib.h)
// checkSong is kf_lib.h's kl_check, in JavaScript: the page says what is wrong before it sends anything. The FM-1
// checks again on its own; the two agree (tests/kf/kf_lib_test.c checks songs packed here).
// Time is in 1/96 beat (T96). Nothing here needs node: the page runs it as it is.

export const PARTS = ['PLAY', 'BASS', 'PAD', 'ARP', 'LEAD', 'KEYS', 'DRUMS'];
export const PART_COUNT = [5, 4, 4, 4, 4, 4, 4];         // (firmware/gen/kf_tables.h KF_PART_COUNT; the drums: KF_NKIT)
export const VHS = { magic: 0x31534856, head: 64, max: 32752, slot: 16384, slotHead: 12, chunk: 512,
                     maxChart: 1024, maxOct: 48, maxPhrase: 64, maxSolo: 16 };
export const CHECK_TEXT = ['', 'its size', 'its header', 'its title', 'its tempo', 'its length', 'its key, octave or level',
  'too many notes, octave shifts, phrases or solos', 'a note of the play track', 'a note of the band', 'an octave shift',
  'an OP phrase', 'a FREE SOLO', 'its identity'];

const T96 = (b, what) => {
  const v = Math.round(b * 96);
  if (v < 0 || v > 65535) throw new Error(`${what}: ${b} beats is past what a song can hold (682 beats)`);
  return v;
};

// the tables: the chart (the play track as written), the band (its notes, then each part's keyswitches, a keyswitch
// before the notes on its beat; channel 1's keyswitches pick the player's voice), the octave shifts, phrases, solos
export function songTables(song, chart, what = song.title) {
  const S = song;
  if (!(S.level >= 0 && S.level <= 3)) throw new Error(`${what}: level ${S.level}`);
  const rows = chart.map(n => {
    if (n.lane < 0 || n.lane > 7) throw new Error(`${what}: lane ${n.lane}`);
    return [T96(n.t, what), T96(n.len, what), n.pitch, n.lane, n.oct, (n.hold ? 1 : 0) | ((n.ph + 1) << 1)];
  });
  const band = S.events.map(e => ({ t: e.beat, ks: e.ks != null, row: e.ks != null
    ? [T96(e.beat, what), 0, PARTS.indexOf(e.part), 0, 0, e.ks + 1]
    : [T96(e.beat, what), T96(e.len, what), PARTS.indexOf(e.part), e.pitch, e.vel, 0] }));
  const pks = (S.patchLog || []).filter(e => e.part === 'PLAY').map(e => ({ t: e.beat, ks: true, row: [T96(e.beat, what), 0, 0, 0, 0, e.ks + 1] }));
  const all = [...band, ...pks].sort((x, y) => x.t - y.t || (y.ks - x.ks)).map(a => a.row);
  return {
    title: S.title, bpm_x100: Math.round(S.bpm * 100), fpt: Math.round(44100 * 60 / S.bpm / 96 * 65536),
    end: S.end, transpose: S.transpose, oct0: S.oct0, level: S.level, hash: S.hash,
    chart: rows, band: all,
    octs: S.octs.map(o => [T96(o.t, what), o.dir]),
    phrases: S.phrases.map(p => [T96(p.a, what), T96(p.b, what)]),
    solos: S.solos.map(r => [T96(r.a, what), T96(r.b, what)]),
  };
}

// the title the FM-1 can show: A-Z 0-9 and signs (' '..'_'), 16 at most, not empty
export function fm1Title(s) {
  const t = String(s || '').toUpperCase().replace(/[^\x20-\x5F]/g, '').replace(/\s+/g, ' ').trim().slice(0, 16).trim();
  return t || 'MY SONG';
}

// VHS1 (kf_lib.h): a 64-byte header, then the arrays in the firmware's own layout, little-endian
export function packSong(t) {
  const n = VHS.head + 8 * (t.chart.length + t.band.length) + 4 * (t.octs.length + t.phrases.length + t.solos.length);
  if (n > 0xFFFF) throw new Error(`the song is ${n} bytes: more than a song can be`);
  const b = new Uint8Array(n), v = new DataView(b.buffer), title = fm1Title(t.title);
  v.setUint32(0, VHS.magic, true); b[4] = 1; b[5] = VHS.head; v.setUint16(6, n, true);
  for (let i = 0; i < title.length; i++) b[8 + i] = title.charCodeAt(i);
  v.setUint32(24, t.bpm_x100, true); v.setUint32(28, t.fpt, true); v.setUint16(32, t.end, true);
  v.setInt8(34, t.transpose); v.setInt8(35, t.oct0); b[36] = t.level;
  b[37] = t.octs.length; b[38] = t.phrases.length; b[39] = t.solos.length;
  v.setUint16(40, t.hash, true); v.setUint16(42, t.chart.length, true); v.setUint16(44, t.band.length, true);
  let o = VHS.head;
  for (const r of t.chart) { v.setUint16(o, r[0], true); v.setUint16(o + 2, r[1], true); b[o + 4] = r[2]; b[o + 5] = r[3]; v.setInt8(o + 6, r[4]); b[o + 7] = r[5]; o += 8; }
  for (const r of t.band) { v.setUint16(o, r[0], true); v.setUint16(o + 2, r[1], true); b[o + 4] = r[2]; b[o + 5] = r[3]; b[o + 6] = r[4]; b[o + 7] = r[5]; o += 8; }
  for (const r of t.octs) { v.setUint16(o, r[0], true); v.setInt8(o + 2, r[1]); o += 4; }
  for (const r of [...t.phrases, ...t.solos]) { v.setUint16(o, r[0], true); v.setUint16(o + 2, r[1], true); o += 4; }
  return b;
}

// kf_lib.h's kl_check: 0 if the FM-1 can play it, else what is wrong first (CHECK_TEXT)
export function checkSong(b) {
  const n = b.length, v = new DataView(b.buffer, b.byteOffset, b.byteLength), u16 = o => v.getUint16(o, true), i8 = o => v.getInt8(o);
  if (n < VHS.head || n > VHS.max || n % 4) return 1;
  if (v.getUint32(0, true) !== VHS.magic || b[4] !== 1 || b[5] !== VHS.head || u16(6) !== n) return 2;
  for (let i = 46; i < VHS.head; i++) if (b[i]) return 2;
  if (b[8] < 0x21 || b[8] > 0x5F) return 3;
  for (let i = 8, z = false; i < 24; i++) { if (!b[i]) z = true; else if (z || b[i] < 0x20 || b[i] > 0x5F) return 3; }
  const bpm = v.getUint32(24, true), fpt = v.getUint32(28, true);
  if (bpm < 3000 || bpm > 30000) return 4;
  const want = Math.floor(2756250 / bpm) * 65536 + Math.floor((2756250 % bpm) * 65536 / bpm), tol = Math.floor(want / 1000) + 1;
  if (fpt + tol < want || fpt > want + tol) return 4;
  const end = u16(32);
  if (end < 1 || end > 680) return 5;
  if (i8(34) < -24 || i8(34) > 24 || i8(35) < -1 || i8(35) > 2 || b[36] > 3) return 6;
  const no = b[37], np = b[38], ns = b[39], nc = u16(42), nb = u16(44);
  if (nc < 1 || nc > VHS.maxChart || no > VHS.maxOct || np > VHS.maxPhrase || ns > VHS.maxSolo) return 7;
  if (VHS.head + 8 * (nc + nb) + 4 * (no + np + ns) !== n) return 1;
  if (u16(40) > 0x3FFF) return 13;
  let p = VHS.head, last = 0;
  for (let i = 0; i < nc; i++, p += 8) {
    const t = u16(p), len = u16(p + 2), oc = i8(p + 6) + 2;
    if (t < last || t + len > 65535 || t >= end * 96 || b[p + 4] > 127 || b[p + 5] > 7 || oc < 0 || oc > 5 || (b[p + 7] >> 1) > np) return 8;
    last = t;
  }
  last = 0;
  for (let i = 0; i < nb; i++, p += 8) {
    const t = u16(p), len = u16(p + 2), part = b[p + 4], ks = b[p + 7];
    if (t < last || t + len > 65535 || part >= 7) return 9;
    if (ks) { if (ks - 1 >= PART_COUNT[part] || len || b[p + 5] || b[p + 6]) return 9; }
    else if (b[p + 5] > 127 || b[p + 6] > 127) return 9;
    last = t;
  }
  let o = i8(35); last = 0;
  for (let i = 0; i < no; i++, p += 4) {
    const t = u16(p), d = i8(p + 2);
    if (t < last || t > end * 96 || (d !== 1 && d !== -1) || b[p + 3]) return 10;
    o += d;
    if (o < -1 || o > 2) return 10;
    last = t;
  }
  for (let i = 0; i < np; i++, p += 4) if (u16(p) > u16(p + 2)) return 11;
  for (let i = 0; i < ns; i++, p += 4) if (u16(p) >= u16(p + 2)) return 12;
  return 0;
}

// the slots a song of n bytes takes (kf_lib.h KL_SPAN)
export const span = n => Math.floor((n + VHS.slotHead + VHS.slot - 1) / VHS.slot);

// CRC-32 (IEEE), as kf_lib.h's kl_crc32
export function crc32(b) {
  let c = 0xFFFFFFFF;
  for (const x of b) { c ^= x; for (let k = 0; k < 8; k++) c = c & 1 ? (c >>> 1) ^ 0xEDB88320 : c >>> 1; }
  return (c ^ 0xFFFFFFFF) >>> 0;
}

// the link (kf_lib.h): a frame F0 7D 56 48 cmd <body packed 7-bit, LSB first> F7; the body: seq, bytes, ~sum
export const LINK = { HELLO: 1, BEGIN: 2, DATA: 3, COMMIT: 4, DELETE: 5, SONGS: 6, LIST: 7 };
export const LINK_VERSION = 2, LIST_RESET = 255;                   // (kf_lib.h KL_VERSION; LIST: as it came)
export const STATUS_TEXT = ['OK', 'the FM-1 is in a song: go back to the song list', 'it did not understand',
  'the song is too big', 'out of order', 'the song arrived damaged', 'the FM-1 found something wrong in the song',
  'the flash would not keep it', 'no room there without deleting another song',
  'the FM-1 started without your songs after a crash: delete them, then switch it off and on'];
function vhPack7(data) {
  const out = []; let acc = 0, nb = 0;
  for (const x of data) { acc |= x << nb; nb += 8; while (nb >= 7) { out.push(acc & 0x7F); acc >>>= 7; nb -= 7; } }
  if (nb) out.push(acc & 0x7F);
  return out;
}
function vhUnpack7(s) {
  const out = []; let acc = 0, nb = 0;
  for (const x of s) { acc |= (x & 0x7F) << nb; nb += 7; while (nb >= 8) { out.push(acc & 0xFF); acc >>>= 8; nb -= 8; } }
  return out;
}
export function linkFrame(cmd, seq, bytes = []) {
  const body = [seq & 0xFF, ...bytes];
  body.push(~body.reduce((a, x) => a + x, 0) & 0xFF);
  return [0xF0, 0x7D, 0x56, 0x48, cmd, ...vhPack7(body), 0xF7];
}
// an answer (F0 .. F7): { cmd, seq, status, bytes } or null if it is not one
export function linkParse(f) {
  if (f.length < 7 || f[0] !== 0xF0 || f[1] !== 0x7D || f[2] !== 0x56 || f[3] !== 0x48 || !(f[4] & 0x40) || f[f.length - 1] !== 0xF7) return null;
  const d = vhUnpack7(f.slice(5, -1));
  if (d.length < 3 || (~d.slice(0, -1).reduce((a, x) => a + x, 0) & 0xFF) !== d[d.length - 1]) return null;
  return { cmd: f[4] & 0x3F, seq: d[0], status: d[1], bytes: d.slice(2, -1) };
}
// HELLO's answer: what the FM-1 is (own: the list is the player's own, not as it came)
export function parseHello(x) {
  return { version: x[0], nslot: x[1], max: x[2] | x[3] << 8, chunk: x[4] | x[5] << 8, slot: x[6] | x[7] << 8,
           safe: !!(x[8] & 1), own: !!(x[8] & 2), nbuiltin: x[9] };
}
// a SONGS answer: how many there are, from which, and up to eight of them
export function parseSongs(x) {
  const r = { total: x[0], from: x[1], songs: [] };
  for (let o = 2; o + 22 <= x.length; o += 22) {
    r.songs.push({ used: x[o], hash: x[o + 1] | x[o + 2] << 8, level: x[o + 3], len: x[o + 4] | x[o + 5] << 8,
                   title: String.fromCharCode(...x.slice(o + 6, o + 22)).replace(/\0.*$/s, '') });
  }
  return r;
}
// a LIST answer: every song's key, in the list's order (own: not a built-in one; off: not shown); and the bytes that
// ask for a list like it
export function parseList(x) {
  const r = [];
  for (let i = 0; i < x[0]; i++) r.push({ hash: (x[1 + 2 * i] | x[2 + 2 * i] << 8) & 0x3FFF, own: !!(x[2 + 2 * i] & 0x40), off: !!(x[2 + 2 * i] & 0x80) });
  return r;
}
export const listBytes = (keys) => [keys.length, ...keys.flatMap(k => { const v = k.hash | (k.own ? 0x4000 : 0) | (k.off ? 0x8000 : 0); return [v & 255, v >> 8]; })];
