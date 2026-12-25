// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// The FM-1 in 3D, built from its measures (1 unit = 100 px of a 1794 x 1068 top view, some 1 cm). x right, y up, z to the player.
import * as THREE from 'three';
export const WHITE = [0, 2, 4, 6, 7, 9, 11, 12, 14, 16, 18, 19, 21, 23, 24, 26], BLACK = [1, 3, 5, 8, 10, 13, 15, 17, 20, 22, 25];
const X = (px) => (px - 921) / 100, Z = (py) => (py - 560) / 100;
const WX = [...Array(16)].map((_, i) => X(157 + i * 101.9)), BX = [208, 310, 412, 616, 717, 920, 1022, 1124, 1327, 1429, 1632].map(X);
export const keyX = (k) => { const w = WHITE.indexOf(k); return w >= 0 ? WX[w] : BX[BLACK.indexOf(k)]; };
export const LAYOUT = [7, 9, 11, 12, 14, 16, 18, 19];
export const KEY_TOP = 1.12, KEY_Z = Z(919);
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
export const COLORS = {
  pink: { shell: '#ff7fbd', panel: '#f25fa8', key: '#ffd3e8', btn: '#ffd3e8', knob: '#fff0f7', ink: '#ffffff', keyInk: '#c2347c', slit: '#ffffff' },
  black: { shell: '#2b2c30', panel: '#1b1b1e', key: '#17171a', btn: '#17171a', knob: '#1d1d20', ink: '#e8e8ee', keyInk: '#e8e8ee', slit: '#f4f4fa' },
};
export function makeDevice(C, screenTex) {
  const g = new THREE.Group(), keys = [], btns = {}, P = (c, o) => new THREE.MeshPhysicalMaterial({ color: c, roughness: .42, metalness: 0, clearcoat: .55, clearcoatRoughness: .3, ...o });
  const add = (geo, m, x, y, z, parent = g) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); parent.add(o); return o; };
  const mShell = P(C.shell), mPanel = P(C.panel, { roughness: .55, clearcoat: .2 }), mKey = P(C.key, { roughness: .5, clearcoat: .25 }), mBtn = P(C.btn, { roughness: .5, clearcoat: .25 }), mKnob = P(C.knob, { roughness: .35 });
  add(slab(17.94, 10.68, 1.55, 1.1, .16, 24), mShell, 0, 1, 0);
  add(slab(17.5, 10.24, .3, .95, .1, 16), P('#1a1420', { roughness: .8, clearcoat: 0 }), 0, -.5, 0);
  add(slab(16.74, 3.9, .1, .7, .03, 16), mPanel, 0, 1.03, Z(831));
  add(slab(7.23, 2.51, .1, .32, .03), mPanel, X(1341), 1.03, Z(445.5));
  add(slab(2.84, .88, .1, .22, .03), mPanel, X(264), 1.03, Z(526));
  const keyG = slab(.84, 1.6, .34, .42, .07), slitM = () => new THREE.MeshStandardMaterial({ color: C.slit, emissive: '#ffffff', emissiveIntensity: .12, roughness: .4 });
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
  const kb = new THREE.CylinderGeometry(.4, .43, .75, 40), kt = new THREE.CylinderGeometry(.33, .4, .06, 40), kr = new THREE.TorusGeometry(.45, .035, 8, 40).rotateX(Math.PI / 2), mark = new THREE.BoxGeometry(.06, .02, .2), knobs = [];
  for (const [x, y] of [[168, 192], [360, 192], [168, 380], [360, 380], [1036, 192], [1238, 192], [1440, 192], [1645, 192]]) {
    const o = new THREE.Group(); add(kb, mKnob, 0, .37, 0, o); add(kt, mKnob, 0, .77, 0, o); add(mark, new THREE.MeshBasicMaterial({ color: C.keyInk }), 0, .8, -.2, o);
    o.position.set(X(x), 1, Z(y)); g.add(o); add(kr, mPanel, X(x), 1.01, Z(y)); knobs.push(o);
  }
  add(slab(4.28, 4.25, .1, .7, .03, 16), P('#050308', { roughness: .5, clearcoat: .12, clearcoatRoughness: .3, envMapIntensity: .12 }), X(698), 1.06, Z(314.5));
  const screen = add(new THREE.PlaneGeometry(3.07, 3.07).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: screenTex, toneMapped: false }), X(699.5), 1.068, Z(316.5));
  // the names on the shell and the keys
  const label = (draw, y) => {
    const c = document.createElement('canvas'); c.width = 3684; c.height = 2240; const x = c.getContext('2d'); x.scale(2, 2); x.textAlign = 'center'; x.textBaseline = 'middle'; draw(x);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const m = add(new THREE.PlaneGeometry(18.42, 11.2).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }), 0, y, 0); m.renderOrder = 2;
  };
  label((x) => {
    x.fillStyle = C.ink; x.font = '500 21px InterD'; x.letterSpacing = '1px';
    for (const [n, a, b] of [['MASTER', 175, 109], ['SELECT', 365, 109], ['PRESETS', 175, 298], ['ALGORITHM', 365, 298], ['KNOB1', 1036, 109], ['KNOB2', 1238, 109], ['KNOB3', 1440, 109], ['KNOB4', 1640, 109]]) x.fillText(n, a, b);
    x.font = '900 44px InterD'; x.letterSpacing = '2px'; x.fillText('M-VAVE', 701, 580);
  }, 1.012);
  label((x) => {
    x.fillStyle = C.keyInk; x.font = '900 23px InterD';
    N.forEach((r, j) => r.forEach((n, i) => { const y = j ? 503 : 390; if (n === 'PLAY') { x.fillText('PLAY', bx[i], y - 15); x.fillText('STOP', bx[i], y + 15); x.fillRect(bx[i] - 30, y - 1, 60, 2); } else x.fillText(n, bx[i], y); }));
    x.fillText('OCT−', 196, 527); x.fillText('OCT+', 334, 527);
  }, 1.168);
  label((x) => { x.fillStyle = C.keyInk; x.font = '700 19px InterD'; ['OP1', 'OP2', 'OP3', 'OP4', 'OP5', 'OP6', 'PIT', 'GLO', 'MONO', 'POLY'].forEach((n, i) => x.fillText(n, 921 + BX[i] * 100, 778)); }, KEY_TOP + .068);
  return { g, keys, btns, knobs, screen, mShell };
}
