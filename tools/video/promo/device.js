// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// The FM-1 in 3D, built from its measures (1 unit = 100 px of a 1794 x 1068 top view, some 1 cm). x right, y up, z to the player.
import * as THREE from 'three';
export const WHITE = [0, 2, 4, 6, 7, 9, 11, 12, 14, 16, 18, 19, 21, 23, 24, 26], BLACK = [1, 3, 5, 8, 10, 13, 15, 17, 20, 22, 25];
const X = (px) => (px - 921) / 100, Z = (py) => (py - 560) / 100;
const WX = [...Array(16)].map((_, i) => X(157 + i * 101.9)), BX = [208, 310, 412, 616, 717, 920, 1022, 1124, 1327, 1429, 1632].map(X);
export const keyX = (k) => { const w = WHITE.indexOf(k); return w >= 0 ? WX[w] : BX[BLACK.indexOf(k)]; };
export const LAYOUT = [7, 9, 11, 12, 14, 16, 18, 19];
export const KEY_TOP = 1.12, keyZ = (k) => Z(WHITE.includes(k) ? 919 : 745);
function rrect(w, h, r) {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0); s.lineTo(x + w, y + h - r);
  s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2); s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI);
  s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5); return s;
}
function slab(w, d, h, r, bevel, seg = 10) {        // a rounded plate, its top at y = 0
  const g = new THREE.ExtrudeGeometry(rrect(w - 2 * bevel, d - 2 * bevel, Math.max(.01, r - bevel)), { depth: h - 2 * bevel, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 4, curveSegments: seg });
  g.rotateX(-Math.PI / 2); g.translate(0, -h + bevel, 0); return g;
}
export const COLORS = {                              // measured from pictures of the two
  pink: { shell: '#e89ad3', panel: '#a96fc3', key: '#ae77c6', btn: '#ae77c6', knob: '#131114', ink: '#ffffff', keyInk: '#24122e', slit: '#2c282d' },
  black: { shell: '#2b2c30', panel: '#1b1b1e', key: '#17171a', btn: '#17171a', knob: '#131114', ink: '#e8e8ee', keyInk: '#e8e8ee', slit: '#f4f4fa', brand: 'M-VAVE' },
};
const PIX = { A: 'eBBfBBB', B: 'uBBuBBu', C: 'eBAAABe', E: 'fAAuAAf', G: 'eBAnBBe', H: 'BBBfBBB', I: 'eDDDDDe', K: 'BCEAECB', L: 'AAAAAAf', M: 'BmFFBBB', N: 'BpFFTBB', O: 'eBBBBBe', P: 'uBBuAAA', R: 'uBBuECB', S: 'eBAeGBe', T: 'fDDDDDD', 1: 'DdDDDDe', 2: 'eBGHDJf', 3: 'eBGvGBe', 4: 'HddCfHH' };   // the shell's 5 x 7 letters, a row a sign
const ROW = { A: 16, B: 17, C: 18, D: 4, E: 20, F: 21, G: 1, H: 2, J: 8, T: 19, d: 12, e: 14, f: 31, m: 27, n: 23, p: 25, u: 30, v: 6 };
function pixels(x, text, cx, cy) { const w = 2.75, h = 3; [...text].forEach((c, i) => [...PIX[c]].forEach((r, j) => { for (let k = 0; k < 5; k++) if (ROW[r] >> (4 - k) & 1) x.fillRect(cx - text.length * 3 * w + (i * 6 + k + .5) * w, cy + (j - 3.5) * h, w + .15, h + .15); })); }
export function makeDevice(C, screenTex) {
  const g = new THREE.Group(), keys = [], btns = {}, P = (c, o) => new THREE.MeshPhysicalMaterial({ color: c, roughness: .42, metalness: 0, clearcoat: .55, clearcoatRoughness: .3, ...o });
  const add = (geo, m, x, y, z, parent = g) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); parent.add(o); return o; };
  const mShell = P(C.shell), mPanel = P(C.panel, { roughness: .55, clearcoat: .2 }), mKey = P(C.key, { roughness: .5, clearcoat: .25 }), mBtn = P(C.btn, { roughness: .5, clearcoat: .25 }), mKnob = P(C.knob, { roughness: .35 });
  add(slab(17.94, 10.68, 1.55, 1.1, .16, 24), mShell, 0, 1, 0);
  add(slab(17.5, 10.24, .3, .95, .1, 16), P('#1a1420', { roughness: .8, clearcoat: 0 }), 0, -.5, 0);
  const seam = P('#0c070e', { roughness: .9, clearcoat: 0 }), panel = (w, d, r, x, z) => { add(slab(w + .07, d + .07, .1, r + .03, .01, 16), seam, x, 1.012, z); add(slab(w, d, .1, r, .03, 16), mPanel, x, 1.03, z); };
  panel(16.5, 3.88, .7, X(922), Z(831)); for (const [hx, hy] of [[520, 832], [822, 832], [1224, 832], [1525, 832], [1339, 446]]) add(new THREE.CircleGeometry(.055, 20).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#050206' }), X(hx), 1.034, Z(hy));
  panel(7.1, 2.46, .32, X(1340), Z(445.5)); panel(2.74, .85, .2, X(271), Z(526));
  const keyG = slab(.84, 1.6, .34, .42, .07), slitM = () => new THREE.MeshStandardMaterial({ color: C.slit, emissive: '#ffffff', emissiveIntensity: 0, roughness: .75, envMapIntensity: .3 });
  const slitL = slab(.085, .94, .05, .04, .012, 4), slitS = slab(.085, .5, .05, .04, .012, 4);
  for (let k = 0; k < 27; k++) {
    const w = WHITE.indexOf(k), b = BLACK.indexOf(k), o = new THREE.Group(), m = mKey.clone(), s = slitM();
    add(keyG, m, 0, 0, 0, o); add(w >= 0 || b === 10 ? slitL : slitS, s, 0, .015, w >= 0 || b === 10 ? 0 : -.18, o);
    o.position.set(keyX(k), KEY_TOP + .06, w >= 0 ? Z(919) : Z(745)); g.add(o);
    keys.push({ o, m, s, base: m.color.clone(), down: 0, y: o.position.y });
  }
  const bG = slab(.94, .9, .3, .18, .05), oG = slab(1.05, .62, .3, .16, .05);
  const bx = [1060, 1172, 1285, 1397, 1510, 1622], N = [['FX', 'SEL', 'ENV', 'LFO', 'EDIT', 'GLO'], ['HOME', 'SAVE', 'ARP', 'SEQ', 'PLAY', 'REC']];
  N.forEach((r, j) => r.forEach((n, i) => { btns[n] = { o: add(bG, mBtn.clone(), X(bx[i]), 1.16, Z(j ? 503 : 390)), y: 1.16 }; }));
  btns['OCT-'] = { o: add(oG, mBtn.clone(), X(196), 1.16, Z(527)), y: 1.16 }; btns['OCT+'] = { o: add(oG, mBtn.clone(), X(334), 1.16, Z(527)), y: 1.16 };
  const gear = new THREE.Shape(); for (let i = 0; i < 144; i++) { const a = i / 72 * Math.PI, r = .375 + .028 * Math.cos(a * 24); gear[i ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r); }
  const kb = new THREE.ExtrudeGeometry(gear, { depth: .7, bevelEnabled: false }).rotateX(-Math.PI / 2), kt = new THREE.CylinderGeometry(.31, .365, .07, 40), kr = new THREE.CylinderGeometry(.42, .45, .09, 40), mark = new THREE.BoxGeometry(.075, .02, .2), knobs = [];
  for (const [x, y] of [[168, 192], [360, 192], [168, 380], [360, 380], [1036, 192], [1238, 192], [1440, 192], [1645, 192]]) {
    const o = new THREE.Group(); add(kb, mKnob, 0, .06, 0, o); add(kt, mKnob, 0, .79, 0, o); add(kr, mKnob, 0, .045, 0, o); if (!knobs.length) add(mark, new THREE.MeshBasicMaterial({ color: '#ffffff' }), 0, .82, -.19, o);
    o.position.set(X(x), 1, Z(y)); g.add(o); knobs.push(o);
  }
  add(slab(4.28, 4.25, .1, .7, .03, 16), P('#050308', { roughness: .5, clearcoat: 0, specularIntensity: .25, envMapIntensity: .12 }), X(698), 1.06, Z(314.5));
  const screen = add(new THREE.PlaneGeometry(3.07, 3.07).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: screenTex, toneMapped: false }), X(699.5), 1.068, Z(316.5));
  // the names on the shell and the keys
  const label = (draw, y) => {
    const c = document.createElement('canvas'); c.width = 3684; c.height = 2240; const x = c.getContext('2d'); x.scale(2, 2); x.textAlign = 'center'; x.textBaseline = 'middle'; draw(x);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const m = add(new THREE.PlaneGeometry(18.42, 11.2).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }), 0, y, 0); m.renderOrder = 2;
  };
  label((x) => {
    x.fillStyle = C.ink;
    for (const [n, a, b] of [['MASTER', 177, 113], ['SELECT', 367, 113], ['PRESETS', 177, 298], ['ALGORITHM', 367, 298], ['KNOB1', 1034, 113], ['KNOB2', 1237, 113], ['KNOB3', 1438, 113], ['KNOB4', 1637, 113]]) pixels(x, n, a, b);
    if (C.brand) { x.font = '900 44px InterD'; x.letterSpacing = '2px'; x.fillText(C.brand, 701, 580); }
  }, 1.012);
  label((x) => {
    x.fillStyle = C.keyInk; x.font = '800 26px Oxanium';
    N.forEach((r, j) => r.forEach((n, i) => { const y = j ? 503 : 390; if (n === 'PLAY') { x.fillText('PLAY', bx[i], y - 15); x.fillText('STOP', bx[i], y + 15); x.fillRect(bx[i] - 30, y - 1, 60, 2); } else x.fillText(n, bx[i], y); }));
    x.fillText('OCT−', 196, 527); x.fillText('OCT+', 334, 527);
  }, 1.168);
  label((x) => { x.fillStyle = C.keyInk; x.font = '500 20px InterD'; ['OP1', 'OP2', 'OP3', 'OP4', 'OP5', 'OP6', 'PIT', 'GLO', 'MONO', 'POLY'].forEach((n, i) => x.fillText(n, 921 + BX[i] * 100, 778)); }, KEY_TOP + .068);
  return { g, keys, btns, knobs, screen, mShell };
}
