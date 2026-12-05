// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// Little .mid files of the tests' own (tests/kf/own_app.mjs, tests/kf/own_page.mjs): format 1, 96 ticks a beat.
// tune(): a tune of eight bars (melody on channel 1, bass on 2, drums on 10), its melody turned by `turn` notes so each
// one is a song of its own; long(): one past a slot's 16 KB, so it takes two.

export function smf(tracks) {
  const vlq = n => { const b = [n & 0x7F]; while ((n >>= 7)) b.unshift(0x80 | (n & 0x7F)); return b; };
  const chunk = (id, data) => [...Buffer.from(id), data.length >>> 24, (data.length >> 16) & 255, (data.length >> 8) & 255, data.length & 255, ...data];
  const trk = evs => { const d = []; let t = 0; for (const e of evs.sort((a, b) => a.t - b.t || a.o - b.o)) { d.push(...vlq(e.t - t), ...e.b); t = e.t; } d.push(0, 0xFF, 0x2F, 0); return chunk('MTrk', d); };
  return Uint8Array.from([...chunk('MThd', [0, 1, 0, tracks.length, 0, 96]), ...tracks.flatMap(trk)]);
}
export const note = (ch, t, len, p, v = 100) => [{ t, o: 1, b: [0x90 | ch, p, v] }, { t: t + len, o: 0, b: [0x80 | ch, p, 0] }];
const head = (name, bpm) => { const us = Math.round(6e7 / bpm); return [{ t: 0, o: 0, b: [0xFF, 0x03, name.length, ...Buffer.from(name)] },
  { t: 0, o: 0, b: [0xFF, 0x51, 3, us >> 16, (us >> 8) & 255, us & 255] }]; };
const MEL = [60, 62, 64, 67, 65, 64, 62, 60, 64, 65, 67, 72, 71, 69, 67, 65, 64, 62, 64, 65, 67, 69, 67, 64, 62, 64, 60, 62, 64, 62, 60, 60];

export function tune(name = 'My First Tune', turn = 0) {
  const m = MEL.map((_, i) => MEL[(i + turn) % MEL.length]);
  const mel = m.flatMap((p, i) => note(0, 384 + i * 96, i % 8 === 7 ? 180 : 90, p));
  const bass = Array.from({ length: 16 }, (_, i) => note(1, 384 + i * 192, 180, [36, 41, 43, 36][Math.floor(i / 4) % 4])).flat();
  const drums = Array.from({ length: 64 }, (_, i) => [...note(9, 384 + i * 48, 20, 42, 80), ...(i % 4 === 0 ? note(9, 384 + i * 48, 20, 36) : []),
    ...(i % 4 === 2 ? note(9, 384 + i * 48, 20, 38) : [])]).flat();
  return smf([head(name, 120), mel, bass, drums]);
}

export function long(name = 'Long Night Drive') {
  const N = 880;                                   // melody notes, two a beat
  const mel = Array.from({ length: N }, (_, i) => note(0, 384 + i * 48, 40, MEL[(i * 7) % MEL.length])).flat();
  const bass = Array.from({ length: N / 2 }, (_, i) => note(1, 384 + i * 96, 80, [36, 41, 43, 36][Math.floor(i / 8) % 4])).flat();
  const drums = Array.from({ length: N }, (_, i) => note(9, 384 + i * 48, 20, i % 4 === 0 ? 36 : 42, 90)).flat();
  return smf([head(name, 150), mel, bass, drums]);
}
