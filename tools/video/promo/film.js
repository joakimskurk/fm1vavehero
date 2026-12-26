// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// VaveHero's promo, cut to COMET RALLY (150 BPM: a beat is 0.4 s, a bar 1.6 s). window.frame(n) draws frame n.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { makeDevice, COLORS, keyX, keyZ, LAYOUT, WHITE } from './device.js';
import { makeStage, makeEnv, LANE } from './stage.js';
const Q = new URLSearchParams(location.search), W = +(Q.get('w') || 1920), H = +(Q.get('h') || 1080), FPS = +(Q.get('fps') || 30), TALL = H > W;
const BAR = 1.6, BEAT = .4, END = 47.2;
export const EDIT = [[0, 0, 4], [4, 4, 3], [7, 11, 1], [8, 12, 12], [20, 24, 9]];   // film bar, song bar, bars
const src = (t) => { const b = t / BAR; for (const [f, s, n] of EDIT) if (b < f + n) return (s + b - f) * BAR; return t; };
const SONGS = [['first', 'FIRST LIGHT', 'EASY', 96], ['victory', 'VICTORY LAP', 'EASY', 96], ['bubble', 'BUBBLE HOP', 'EASY', 132], ['pixel', 'PIXEL PARADE', 'EASY', 108], ['chrome', 'CHROME HORIZON', 'MED', 104], ['mango', 'MANGO MOON', 'MED', 104], ['comet', 'COMET RALLY', 'MED', 150], ['neon', 'NEON CARRIER', 'MED', 112], ['ghost', 'GHOST PARTY', 'MED', 124], ['turbo', 'TURBO NOIR', 'HARD', 112], ['engine', 'ENGINE TOUR', 'HARD', 120], ['disco', 'DISCO VOLTAGE', 'HARD', 123], ['kirameki', 'KIRAMEKI RUSH', 'EXP', 174], ['yozora', 'YOZORA SPARK', 'EXP', 180]];
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, u) => a + (b - a) * u, out = (u) => 1 - (1 - clamp(u)) ** 3, io = (u) => { u = clamp(u); return u * u * (3 - 2 * u); }, inn = (u) => clamp(u) ** 3;
await Promise.all([...[500, 700, 900].map((w) => document.fonts.load(w + ' 20px InterD')), document.fonts.load('italic 900 20px InterD'), document.fonts.load('800 20px Oxanium')]);

// ---- the takes
const logs = {}, info = await (await fetch('takes/comet/info.json')).json();
for (const [n] of [...SONGS, ['own']]) logs[n] = (await (await fetch(`takes/${n}/f-log.txt`)).text()).trim().split('\n').map((l) => l.split(' ').map(Number));
const fpsOf = (n) => n === 'comet' ? 60 : 30, busy = {};
for (const [n] of SONGS) { let best = 0, at = 0; const L = logs[n], w = fpsOf(n) * .8 | 0; const c = L.map((r, i) => i && (r[1] & ~L[i - 1][1]) ? 1 : 0); let s = 0; for (let i = 0; i < L.length; i++) { s += c[i] - (c[i - w] || 0); if (s > best && i < L.length * .85) { best = s; at = i; } } busy[n] = Math.max(0, at - w) / fpsOf(n); }   // its busiest moment
busy.comet = info.beat0_ms / 1000 + 16.3 * BAR;
const film = [];                                   // every key of the COMET RALLY take, in film seconds
{ const b0 = info.beat0_ms / 1000, open = {}, ev = []; let prev = 0;
  for (const l of (await (await fetch('takes/comet.txt')).text()).trim().split('\n')) { const [t, w, v] = l.split(' '); if (w !== 'keys') continue; const m = parseInt(v), s = t / 1000 - b0; for (let k = 0; k < 27; k++) { const a = prev >> k & 1, b = m >> k & 1; if (b && !a) open[k] = s; if (a && !b) ev.push([open[k], s, k]); } prev = m; }
  for (const [on, off, k] of ev) for (const [f, s, n] of EDIT) if (on >= s * BAR - .03 && on < (s + n) * BAR - .03) { const lane = LAYOUT.indexOf(k), at = f * BAR + on - s * BAR; film.push({ on: at, off: Math.min(at + off - on, (f + n) * BAR), lane: (f >= 16 && f < 20) || (on >= 80 * BEAT && on < 96 * BEAT - .03) ? -1 : lane, key: k, x: keyX(k), z: keyZ(k), c: LANE[lane >= 0 ? lane : (WHITE.indexOf(k) + 4) % 8] }); }
  film.sort((a, b) => a.on - b.on); }

// ---- the scene
const R = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); R.setPixelRatio(1); R.setSize(W, H, false); document.body.append(R.domElement);
R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap;
const S = new THREE.Scene(), cam = new THREE.PerspectiveCamera(32, W / H, .1, 900); S.environment = makeEnv(R);
const sc = document.createElement('canvas'); sc.width = sc.height = 240; const sx = sc.getContext('2d'), st = new THREE.CanvasTexture(sc); st.colorSpace = THREE.SRGBColorSpace; st.magFilter = THREE.NearestFilter; st.minFilter = THREE.LinearMipmapLinearFilter; st.anisotropy = 8;
const C = { ...COLORS.pink }, dev = makeDevice(C, st), mir = makeDevice(C, st), rig = new THREE.Group(); mir.g.scale.y = -1; mir.g.position.y = -1.64; rig.add(dev.g, mir.g); S.add(rig);
dev.g.traverse((o) => { if (o.isMesh && !o.material.transparent && !o.material.isMeshBasicMaterial) { o.castShadow = true; o.receiveShadow = true; } });
const stage = makeStage(S), U = stage.U, key = new THREE.DirectionalLight('#fff0fa', 1.5), pA = new THREE.PointLight('#ff4fd8', 0, 60, 1.6), pB = new THREE.PointLight('#5fe3ff', 0, 60, 1.6);
key.position.set(-7, 14, 7); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -11, right: 11, top: 9, bottom: -9, near: 2, far: 40 }); key.shadow.bias = -.0006; key.shadow.normalBias = .02; key.shadow.radius = 3; S.add(key, pA, pB);
const logo = await createImageBitmap(await (await fetch('vavehero-logo.png')).blob());
// type that stands in the world, behind the FM-1
const wc = document.createElement('canvas'); wc.width = 2560; wc.height = 900; const wx = wc.getContext('2d'), wt = new THREE.CanvasTexture(wc); wt.colorSpace = THREE.SRGBColorSpace; wt.anisotropy = 8;
const wall = new THREE.Mesh(new THREE.PlaneGeometry(2560, 900), new THREE.MeshBasicMaterial({ map: wt, transparent: true, depthWrite: false })); wall.renderOrder = 2; S.add(wall);
const wall2 = new THREE.Mesh(wall.geometry, new THREE.MeshBasicMaterial({ map: wt, transparent: true, depthWrite: false, opacity: .28 })); S.add(wall2); let wkey = '';
// the MIDI files
const names = ['DEMO FINAL V7', 'BEDROOM HIT', 'LATE NIGHT JAM', "MY BAND'S SONG", 'WEIRD IDEA 3', 'YOUR SONG'];
const cards = names.map((n, i) => { const c = document.createElement('canvas'); c.width = 512; c.height = 640; const x = c.getContext('2d'), col = '#' + LANE[i + 1].getHexString(); x.fillStyle = '#fff'; x.beginPath(); x.moveTo(30, 20); x.lineTo(370, 20); x.lineTo(482, 132); x.lineTo(482, 620); x.lineTo(30, 620); x.fill(); x.fillStyle = col; x.beginPath(); x.moveTo(370, 20); x.lineTo(482, 132); x.lineTo(370, 132); x.fill(); x.fillRect(30, 440, 452, 180); x.textAlign = 'center'; x.fillStyle = '#12051f'; x.font = '900 92px InterD'; x.fillText('.MID', 256, 560); x.font = '900 46px InterD'; const w = n.split(' '), k = Math.ceil(w.length / 2); x.fillText(w.slice(0, k).join(' '), 256, 250); x.fillText(w.slice(k).join(' '), 256, 310);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const m = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 3), new THREE.MeshBasicMaterial({ map: t, transparent: true, side: THREE.DoubleSide })); m.renderOrder = 7; m.visible = false; S.add(m); return m; });

// ---- after the scene: glow, the type, the grade
const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 }), comp = new EffectComposer(R, rt); comp.addPass(new RenderPass(S, cam));
const bloom = new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), .3, .5, 1.05); comp.addPass(bloom);
const tc = document.createElement('canvas'); tc.width = W; tc.height = H; const T = tc.getContext('2d'), tt = new THREE.CanvasTexture(tc); tt.colorSpace = THREE.NoColorSpace; tt.minFilter = THREE.LinearFilter; tt.generateMipmaps = false;
const grade = new ShaderPass({ uniforms: { tDiffuse: { value: null }, ty: { value: tt }, fl: { value: 0 }, fc: { value: new THREE.Color(1, 1, 1) }, dim: { value: 1 }, ca: { value: 0 }, n: { value: 0 }, vg: { value: 1 }, asp: { value: W / H } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
  fragmentShader: `varying vec2 u;uniform sampler2D tDiffuse,ty;uniform float fl,dim,ca,n,vg,asp;uniform vec3 fc;
  vec3 aces(vec3 x){x=max(vec3(0.),mix(vec3(dot(x,vec3(.2126,.7152,.0722))),x,1.18));x*=.78;return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}vec3 srgb(vec3 c){return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));}
  void main(){vec2 d=(u-.5)*ca;vec3 c=vec3(texture2D(tDiffuse,u-d).r,texture2D(tDiffuse,u).g,texture2D(tDiffuse,u+d).b)*dim;vec2 q=(u-.5)*vec2(min(asp,1.4),min(1./asp,1.4));c*=1.-vg*smoothstep(.25,1.,length(q)*1.15)*.75;c=srgb(aces(c));
    vec4 a=texture2D(ty,u);vec4 l=texture2D(ty,u-d*1.5),r=texture2D(ty,u+d*1.5);c=c*(1.-a.a)+vec3(l.r*l.a,a.g*a.a,r.b*r.a);c=mix(c,fc,fl);
    float g=fract(sin(dot(gl_FragCoord.xy+n*17.3,vec2(12.9898,78.233)))*43758.5453)-.5;gl_FragColor=vec4(c+g*.022,1.);}` }); comp.addPass(grade); grade.uniforms.ty.value = tt;

// ---- type
const PINK = '#ff4fd8', CYAN = '#5fe3ff', AMBER = '#ffb347', INK = '#12051f', M = TALL ? W / 1180 : Math.min(W, H * 1.78) / 1920;
function fit(x, s, size, max, it = 'italic ') { x.font = `${it}900 ${size}px InterD`; const w = x.measureText(s).width; if (w > max) { size *= max / w; x.font = `${it}900 ${size}px InterD`; } return size; }
// one line of big type: it lands (scale and a slant) at age a; echo: outlines trailing behind it
function big(s, cx, cy, size, a, { fill = '#fff', glow = PINK, echo = 0, max = W * .9, alpha = 1, from = 1.5 } = {}) {
  if (a < 0) return; const k = 1 + (from - 1) * (1 - out(a / .16)); T.save(); T.translate(cx, cy); T.scale(k, k); T.globalAlpha = alpha * clamp(a / .05); T.textAlign = 'center'; T.textBaseline = 'middle'; T.letterSpacing = `${-size * .02}px`; T.wordSpacing = `${size * .08}px`; size = fit(T, s, size, max);
  for (let i = echo; i > 0; i--) { T.globalAlpha = alpha * .5 * (1 - i / (echo + 1)) * clamp((a - .05) / .1); T.strokeStyle = glow; T.lineWidth = Math.max(1.5, size * .012); const o = i * size * .2 * out((a - .04) / .35); T.strokeText(s, 0, o); T.strokeText(s, 0, -o); }
  T.globalAlpha = alpha * clamp(a / .05); T.shadowColor = glow; T.shadowBlur = size * .22; T.fillStyle = fill; T.fillText(s, 0, 0); T.shadowBlur = size * .05; T.fillText(s, 0, 0); T.restore();
}
function tag(s, cx, cy, size, a, { bg = AMBER, fg = INK } = {}) { if (a < 0) return; T.save(); T.font = `italic 900 ${size}px InterD`; T.textAlign = 'center'; T.textBaseline = 'middle'; const w = T.measureText(s).width + size * 1.1, k = out(a / .16); T.translate(cx, cy); T.transform(1, 0, -.18, 1, 0, 0); T.fillStyle = bg; T.fillRect(-w / 2 * k, -size * .75, w * k, size * 1.5); T.restore(); T.save(); T.globalAlpha = clamp((a - .06) / .08); T.font = `italic 900 ${size}px InterD`; T.textAlign = 'center'; T.textBaseline = 'middle'; T.fillStyle = fg; T.fillText(s, cx, cy + size * .04); T.restore(); }
function small(s, cx, cy, size, a, { fill = '#fff', w = 700, sp = 0, alpha = 1 } = {}) { if (a < 0) return; T.save(); T.globalAlpha = alpha * out(a / .3); T.font = `${w} ${size}px InterD`; T.letterSpacing = sp + 'px'; T.textAlign = 'center'; T.textBaseline = 'middle'; const m = T.measureText(s).width; if (m > W * .92) T.font = `${w} ${size * W * .92 / m}px InterD`; T.shadowColor = 'rgba(10,0,20,.9)'; T.shadowBlur = size * .5; T.fillStyle = fill; T.fillText(s, cx, cy); T.restore(); }
function band(cy, h, col, a) { const k = out(a / .14); T.save(); T.transform(1, 0, -.18, 1, cy * .18, 0); T.fillStyle = col; T.fillRect(-W * .3, cy - h / 2, W * 1.6 * k, h); T.restore(); }
function setWall(k, draw, x, y, z, w, a = 1, cx = null) { wall.visible = wall2.visible = a > 0; if (!wall.visible) return; if (k !== wkey) { wkey = k; wx.clearRect(0, 0, 2560, 900); wx.save(); draw(wx); wx.restore(); wt.needsUpdate = true; } const s = w / 2560; wall.scale.set(s, s, 1); wall.position.set(x, y, z); wall2.scale.set(s, -s, 1); wall2.position.set(x, -1.64 - y, z); wall.rotation.y = wall2.rotation.y = cx === null ? 0 : cx; wall.material.opacity = a; wall.material.color.setScalar(1.0); }
const wallText = (s, fill, glow) => (x) => { x.textAlign = 'center'; x.textBaseline = 'middle'; const z = fit(x, s, 640, 2440); x.shadowColor = glow; x.shadowBlur = 60; x.fillStyle = fill; x.fillText(s, 1280, 460); x.lineWidth = z * .012; x.shadowBlur = 0; };

// ---- the shots
const st8 = {}; let shotT = 0;
function look(a, b, u, ta = [0, 1, 0], tb = ta, { fov = 32, roll = 0, k = 0, sh = 0 } = {}, t = 0) {
  const q = ta.map((v, i) => mix(v, tb[i], u)), p = a.map((v, i) => q[i] + (mix(v, b[i], u) - q[i]) * (TALL ? st8.back : 1)); if (sh) { p[0] += Math.sin(t * 61) * sh; p[1] += Math.sin(t * 73 + 1) * sh; }
  cam.position.set(...p); cam.up.set(Math.sin(roll), Math.cos(roll), 0); cam.lookAt(...q); let f = fov - k;
  if (TALL) f = Math.min(78, 2 * Math.atan(Math.tan(f * Math.PI / 360) * (st8.tall || 1.55)) * 180 / Math.PI); cam.fov = f; cam.updateProjectionMatrix();
}
const SCR = [-2.215, 1.07, -2.435];
async function put(n, sec) { const L = logs[n], i = clamp(Math.round(sec * fpsOf(n)), 0, L.length - 1); st8.log = L[i]; const b = await createImageBitmap(await (await fetch(`takes/${n}/${String(i).padStart(5, '0')}.png`)).blob()); sx.drawImage(b, 0, 0); b.close(); st.needsUpdate = true; }

window.frame = async (n) => {
  const t = n / FPS + 1e-4, bar = t / BAR, beat = t / BEAT, bf = beat % 1, band_in = bar >= 2 && bar < 28, kick = band_in ? Math.exp(-bf * 5) : 0, F = Math.floor(bar), fu = bar - F;
  T.clearRect(0, 0, W, H); T.globalAlpha = 1; const cx = W / 2, cy = H / 2; let flash = 0, fcol = '#ffffff', roadOn = 0, fx = 1, env = .62, led = null, wallA = 0, play = film, caK = 0, spin = 0, scroll = t * 14;
  U.t.value = t; U.sky.value = 1; U.hue.value = 0; U.sun.value = 1; U.solo.value = 0; U.kick.value = kick; grade.uniforms.dim.value = 1; key.intensity = 2.1; key.color.set('#fff0fa'); pA.intensity = 20 * (.6 + kick); pB.intensity = 20 * (.6 + kick); pA.color.set(PINK); pB.color.set(CYAN); pA.position.set(9, 4, -4); pB.position.set(-10, 4, -3); bloom.strength = .3; cards.forEach((c) => { c.visible = false; }); st8.log = null; screenGain(1.0);
  st8.tall = 1.55; st8.back = 1; const next = (tall, back) => { st8.tall = tall; st8.back = back; };
  let which = 'comet', sec = info.beat0_ms / 1000 + src(t);

  if (bar < 2) {                                   // the start lights: three beeps in the dark, and a high one
    const at = [0, .8, 1.6, 2.4], i = at.findLastIndex((x) => t >= x), a = t - at[i], f = i < 3 ? Math.exp(-a * 3.2) : .35 + .65 * inn(a / .8), red = i < 3 ? '#ff2447' : CYAN, roll = i === 3 && a > 0 ? (Math.floor(t / .1) % 2 ? .75 : 1) : 1;
    U.sky.value = i < 3 ? 0 : .35 * inn(a / .8); env = .012 + .05 * f; key.intensity = 0; pA.color.set(red); pB.color.set(red); pA.intensity = 60 * f * roll; pB.intensity = 26 * f * roll; fx = 0; which = 'comet'; sec = .2; screenGain(i < 2 ? 0 : 1.2 * (i === 2 ? .3 + f : 1));
    if (i === 0) { pA.position.set(-6, 5, 6); pB.position.set(2, 2, 7); look([-7.6, 2.5, 7.0], [-7.0, 2.3, 6.6], a / .8, [-2.4, .9, 2.6], undefined, { fov: 30 }); led = (k) => WHITE.indexOf(k) <= 5 ? f : 0; }
    if (i === 1) { pA.position.set(8, 5, -6); pB.position.set(3, 3, -5); look([8.8, 3.1, .9], [8.2, 3.0, .6], a / .8, [3.4, 1.1, -2.6], undefined, { fov: 30 }); led = () => 0; }
    if (i === 2) { pA.position.set(0, 5, -1); pB.position.set(-6, 3, -5); look([-.9, 4.6, 1.9], [-1.2, 4.2, 1.3], a / .8, SCR, undefined, { fov: 34, roll: -.1 }); led = () => 0; }
    if (i === 3) { pA.position.set(0, 7, 4); pB.position.set(0, 4, -9); look([0, 7.5, 15.5], [0, 5.6, 12.2], inn(a / .8), [0, .8, 0], undefined, { fov: 36, sh: .05 * a }, t); led = (k) => Math.abs(keyX(k)) < 9 * a / .7 ? 1 : 0; flash = inn((a - .66) / .14); }
    grade.uniforms.vg.value = 1.25; caK = .004 * f; const s = ['YOUR SYNTH', 'JUST BECAME', 'AN', 'ARCADE'][i];
    big(s, i === 2 && !TALL ? W * .8 : cx, i === 3 ? cy * .52 : i === 2 && !TALL ? H * .5 : H * (TALL ? .5 : .8), (i === 3 ? 330 : 210) * M * (1 + a * .06), a, { glow: red, echo: i === 3 ? 4 : 0, alpha: i < 3 ? clamp(1.25 - a) : 1 });
  } else if (bar < 4) {                            // the name
    const a = t - 2 * BAR, u = a / (2 * BAR); flash = Math.exp(-a * 5) * .95; next(2.1, 1.35); look([-11, 3.6, 15.5], [-3.5, 5.2, 19.5], out(u * 1.05), [0, 3.3, 0], [0, 3.9, 0], { fov: 34, k: 1.3 * kick });
    wallA = 1; setWall('logo', (x) => { const w = 2400, h = w * logo.height / logo.width; x.shadowColor = PINK; x.shadowBlur = 70; x.drawImage(logo, 80, 450 - h / 2, w, h); }, 0, 7.6 + .25 * Math.sin(t * 2), -7, TALL ? 21 : 25, 1); sec = .1 + a * .05; led = (k) => Math.exp(-((beat * 2 + WHITE.indexOf(k) * .5) % 8) * .8); fx = 0;
    if (a > 1.55) small('A RHYTHM GAME FOR THE FM-1', cx, H * .9, 46 * M, a - 1.6, { sp: 10 * M, w: 900 });
  } else if (bar < 8) {                            // see it, hit it, hold it, feel it
    roadOn = 1; const u = fu; flash = Math.exp(-fu * BAR * 9) * .35; fcol = PINK;
    if (F === 4) look([0, 7.6, 14.6], [0, 5.7, 12.6], io(u), [0, 1.6, -7], undefined, { k: kick }); if (F === 5) U.hue.value = -.8; if (F === 5) look([-9.6, 2.9, 8.8], [-7.2, 2.4, 8.4], u, [.2, 1.5, 1.6], undefined, { fov: 30, k: kick, roll: .05 });
    if (F === 6) { look([3.2, 15.5, 5.2], [-1.2, 12.5, 4.6], io(u), [0, 1, .6], [0, 1, 1.2], { fov: 36, k: kick, roll: -.22 * (1 - u) }); roadOn = .55; } if (F === 7) { look([1.5, 7.5, -52], [0, 5.4, -10.5], u * u, [0, 2.2, 6], [0, .9, 3], { fov: 52 - 14 * u }); U.sun.value = 0; }
    const s = ['SEE IT', 'HIT IT', 'HOLD IT', 'FEEL IT'][F - 4], a = fu * BAR; big(s, F === 5 && !TALL ? W * .7 : cx, F === 6 ? H * .86 : F === 4 ? H * .2 : H * .22, 230 * M, a, { echo: 2, glow: [PINK, CYAN, AMBER, PINK][F - 4], max: W * (F === 5 && !TALL ? .5 : .9) });
  } else if (bar < 12) {                           // fourteen songs, one a beat
    const i = Math.floor(beat) - 32, a = bf * BEAT; if (i < 14) {
      const [n0, title, lv, bpm] = SONGS[i], col = '#' + LANE[i % 8].getHexString(); which = n0; sec = busy[n0] + a; play = []; U.hue.value = [0, -.8, -1.5, .4, -2.1, -.4, -1.15, .2][i % 8]; flash = Math.exp(-a * 16) * .5; fcol = col; const v = TALL && i % 5 === 3 ? 2 : i % 5, z = a / BEAT;
      if (v === 0) look([-4.6, 5.0, 2.6], [-4.2, 4.6, 2.0], z, [-1.9, 1, -2.0], undefined, { fov: 36, roll: -.08 }); if (v === 1) look([6.0, 6.0, 8.6], [5.2, 5.8, 8.2], z, [-.6, 1, .1], undefined, { fov: 32, roll: .1 }); if (v === 2) look([-2.2, 8.6, -.4], [-2.2, 7.8, -.6], z, [-2.2, 1, -2.0], undefined, { fov: 36, roll: .16 - .08 * z }); if (v === 3) look([-8.4, 3.0, 7.4], [-7.4, 2.9, 7.4], z, [-.6, 1, .4], undefined, { fov: 32 }); if (v === 4) look([1.6, 4.0, 3.4], [1.0, 3.8, 3.0], z, [-2.0, 1.1, -1.9], undefined, { fov: 38, roll: -.12 });
      const y = H * (TALL ? .8 : .8); band(y, 210 * M, col, a); big(title, cx, y + 6 * M, 176 * M, a, { fill: INK, glow: 'rgba(0,0,0,0)', from: 1.25 }); tag(`${lv} · ${bpm} BPM`, TALL ? cx : W * .84, y - 150 * M, 40 * M, a + .05, { bg: INK, fg: '#fff' }); tag(String(i + 1).padStart(2, '0'), TALL ? W * .16 : W * .1, y - 150 * M, 56 * M, a + .05, { bg: INK, fg: col });
    } else { const a2 = t - (32 + 14) * BEAT; which = 'yozora'; sec = busy.yozora + a2; play = []; flash = Math.exp(-a2 * 9) * .8; look([0, 9.5, 16], [0, 8.6, 14.5], out(a2 / .8), [0, 2.4, 0], undefined, { fov: 34, k: 2 * kick }); led = () => 1; big('14 SONGS', cx, H * .25, 330 * M, a2, { echo: 4, glow: CYAN }); }
  } else if (bar < 14) {                           // or your own
    const a = t - 12 * BAR, u = a / (2 * BAR); which = 'own'; sec = 2.62 + a; play = []; flash = Math.exp(-a * 9) * .6; fcol = PINK; look([2.0, 6.0, 3.8], [.2, 4.7, 1.6], io(u), TALL ? [-1.6, 1.2, -2.1] : [-.6, 1.2, -2.1], TALL ? [-1.9, 1.1, -2.2] : [-.45, 1.1, -2.2], { fov: 38, k: kick * .8, roll: .05 }); U.hue.value = -.9;
    cards.forEach((c, i) => { const hit = (i + 1) * BEAT, q = 1 - (hit - a) / .75; if (q < 0 || q >= 1) return; const e = q * q; c.visible = true; const s = i % 2 ? 1 : -1, [px, py, pz] = TALL ? [SCR[0] + s * 4.6, 2.6, 1.6] : i % 2 ? [SCR[0] - 2.2, 6.6, -10] : [SCR[0] - 5.5, 5.2, 1.2]; c.position.set(mix(px, SCR[0], e), mix(py, 1.3, e) + (TALL ? 1.6 : 0) * Math.sin(Math.PI * e), mix(pz, SCR[2], e)); const z = mix(1, .3, e * e); c.scale.set(z, z, z); c.rotation.set(-.5 - e * 1.0, s * .8 * (1 - e), s * .5 * (1 - e) + q * .6); c.material.opacity = clamp(q * 6); });
    if (a > .4) flash = Math.max(flash, 0); const b2 = beat % 1; screenGain(1.15 + (a > .4 && a < 2.9 ? .9 * Math.exp(-b2 * 6) : 0)); const y = TALL ? H * .2 : H * .42, x = TALL ? cx : W * .775; big('OR PLAY', x, y - 90 * M, 150 * M, a, { max: W * (TALL ? .8 : .36), glow: PINK }); big('YOUR OWN', x, y + 70 * M, 190 * M, a - .8, { max: W * (TALL ? .86 : .4), glow: CYAN, echo: 2 }); tag('ANY MIDI FILE', x, y + 230 * M, 48 * M, a - 1.6);
  } else if (bar < 16) {                           // easy to expert
    const i = Math.min(4, Math.floor(beat) - 56), a = i < 4 ? bf * BEAT : t - 60 * BEAT; play = []; which = ['first', 'neon', 'disco', 'yozora', 'yozora'][i]; sec = busy[which] + (i === 4 ? .4 + a : a); const col = ['#2ee6c8', '#5b9bff', '#ff5fc8', '#ffb43d', '#ff4fd8'][i]; flash = Math.exp(-a * 14) * .5; fcol = col;
    if (i < 4) { look([-7 + i * 4.4, 3.8 - i * .3, 8.4 - i * .4], [-6.5 + i * 4.4, 3.7 - i * .3, 8.0 - i * .4], a / BEAT, [-1 + i * .7, 1, 1.0], undefined, { fov: 34, roll: (i - 1.5) * .06 }); U.hue.value = [-2.0, -1.3, -.6, .3][i]; big(['EASY', 'MEDIUM', 'HARD', 'EXPERT'][i], cx, H * .24, (190 + i * 45) * M, a, { glow: col, echo: i }); }
    else { look([-5.6, 2.3, 7.0], [5.2, 2.6, 7.2], io(a / BAR), [-1.4, 1.1, 2.6], [1.2, 1.1, 2.6], { fov: 36, k: kick, sh: .012 }, t); big('HOW FAST', cx, H * .18, 210 * M, a, { glow: PINK }); big('ARE YOU?', cx, H * .18 + 200 * M, 210 * M, a - .4, { glow: PINK, echo: 2 }); }
  } else if (bar < 20) {                           // the solo
    const a = t - 16 * BAR, u = a / (4 * BAR); U.hue.value = -a * 1.0; U.solo.value = clamp(a / .2) * clamp((4 * BAR - a) / .15); flash = Math.exp(-a * 6) * .9; next(1.9, 1.15); const an = -.9 + u * 5.0, r = 16.5 - 3 * Math.sin(u * Math.PI); look([Math.sin(an) * r, 6.2 + 2.2 * Math.sin(u * 6.28), Math.cos(an) * r], [0, 0, 0], 0, [0, 1.9, 0], undefined, { fov: 34, k: 1.6 * kick }); led = (k) => .45 + .55 * Math.max(0, Math.sin(keyX(k) * .8 - t * 9)); bloom.strength = .38; pA.intensity = 38; pB.color.set('#ffc4e4'); pB.intensity = 150 * io((a - .8) / 1.2); pB.position.set(Math.sin(an) * 17, 5.5, Math.cos(an) * 17);
    const i = Math.min(2, [0, 1.98, 3].findLastIndex((x) => a / BAR >= x)); const s = ['FREE SOLO', 'NO RULES', 'JUST PLAY'][i], at = [0, 2, 3][i] * BAR; big(s, cx, H * .2, 270 * M, a - at, { echo: 5, glow: [CYAN, PINK, AMBER][i] });
  } else if (bar < 22) {                           // the last chorus
    roadOn = 1; const a = t - 20 * BAR; flash = Math.exp(-(a % BAR) * 9) * (F === 20 ? .8 : .3); if (F === 20) look([-3.4, 4.9, 12.2], [2.6, 4.3, 11.4], io(fu), [0, 1.7, -4], undefined, { fov: 38, k: 1.8 * kick, roll: .07 - .14 * fu }); else U.hue.value = -.8; if (F === 21) look([10.4, 3.4, 7.2], [6.6, 2.6, 8.8], fu, [-.4, 1.6, 1.2], undefined, { fov: 32, k: 1.4 * kick, roll: -.06 });
    const hit = film.filter((o) => o.on <= t && o.on > t - .5 && o.lane >= 0).pop(); if (hit) big('PERFECT', TALL ? cx : F === 20 ? W * .5 : W * .3, H * .2, 230 * M, t - hit.on, { glow: '#' + hit.c.getHexString(), fill: '#fff', from: 1.22, max: W * (F === 20 || TALL ? .8 : .5) });
  } else if (bar < 24) {                           // full combo, the S
    const a = (bar - F) * BAR; play = []; flash = Math.exp(-a * 9) * .7; fcol = F === 22 ? PINK : '#ffffff'; which = 'comet'; if (F === 22) { sec = 56.45 + a * .3; look([-6.0, 4.6, 2.8], [-3.4, 4.6, 1.2], io(fu), [-1.9, 1.1, -2.2], undefined, { fov: 36, k: kick, roll: -.1 + .12 * fu }); led = (k) => ((Math.floor(t * 15) + k) % 3 ? 0 : 1); big('FULL COMBO', cx, H * .84, 230 * M, a, { glow: AMBER, echo: 2 }); }
    else { sec = 59.5; look([1.6, 7.0, 4.4], [-1.5, 3.6, .1], inn(fu), [-1.7, 1.1, -2], [-2.35, 1.07, -2.75], { fov: 38, roll: .1 * (1 - fu), k: kick }); led = () => 1; flash = Math.max(flash, inn((a - 1.45) / .15)); if (a < 1.5) big('100 %', TALL ? cx : W * .74, H * (TALL ? .24 : .74), 300 * M, a - .02, { glow: CYAN, max: W * .5, alpha: clamp((1.5 - a) / .15) }); }
  } else {                                         // the end
    const a = t - 24 * BAR, u = a / 6; flash = Math.exp(-a * 3.6); sec = .15; next(2.1, 1.4); for (const [i, x] of [28, 28.125, 28.25].entries()) if (bar >= x) flash = Math.max(flash, (i === 2 ? .55 : .3) * Math.exp(-(bar - x) * BAR * 7)); look([5, 10.8, 22.5], [0, 9.9, 20.7], out(u), [0, 1.95, 0], undefined, { fov: 33, k: .5 * kick }); led = (k) => .12 + .5 * Math.max(0, Math.sin(keyX(k) * .55 - t * 3.2)) ** 3; scroll = 24 * BAR * 14 + a * 5; key.intensity = 2;
    wallA = 1; setWall('logo', (x) => { const w = 2400, h = w * logo.height / logo.width; x.shadowColor = PINK; x.shadowBlur = 70; x.drawImage(logo, 80, 450 - h / 2, w, h); }, 0, TALL ? 10.8 : 5.6, -7, TALL ? 22 : 16.5, 1);
    const y = TALL ? H * .8 : H * .86; T.save(); const g = T.createLinearGradient(0, y - 190 * M, 0, y); g.addColorStop(0, 'rgba(10,2,22,0)'); g.addColorStop(.7, 'rgba(10,2,22,.86)'); g.addColorStop(1, 'rgba(10,2,22,.95)'); T.globalAlpha = clamp((a - .5) / .4); T.fillStyle = g; T.fillRect(0, y - 190 * M, W, H); T.restore();
    small(TALL ? 'FREE · OPEN SOURCE' : 'FREE · OPEN SOURCE · PLAY IT ON YOUR FM-1', cx, y - 58 * M, 44 * M, a - .8, { w: 900, sp: 5 * M, fill: CYAN }); small('joakimskurk.github.io/fm1vavehero', cx, y + 24 * M, 76 * M, a - 1.2, { w: 900 }); small('Install from your browser, or from The Firmware Hub. Not an official M-VAVE product.', cx, y + 112 * M, 27 * M, a - 1.7, { w: 500, alpha: .85 }); grade.uniforms.dim.value = 1; flash = Math.max(flash, 0);
    const fo = clamp((t - (END - .5)) / .45); if (fo > 0) { flash = fo; fcol = '#000000'; }
  }
  U.scroll.value = scroll; await put(which, sec); if (!wallA) wall.visible = wall2.visible = false;
  // the keys, as the take pressed them; their LEDs as the firmware lit them (or the light show)
  const on = new Set(); if (play.length) for (const o of play) if (t >= o.on && t < o.off) on.add(o.key); if (!play.length && st8.log && which !== 'own') for (let k = 0; k < 27; k++) if (st8.log[1] >> k & 1) on.add(k);
  for (const d of [dev, mir]) d.keys.forEach((k, i) => { const dn = on.has(i), l = led ? led(i) : (st8.log[2] >> i & 1 ? 1 : 0); k.o.position.y = k.y - (dn ? .1 : 0); k.s.emissiveIntensity = bar < 2 ? 2.6 * l : 2.6 * Math.max(l, dn ? 1 : 0); k.m.emissive.copy(dn ? LANE[(WHITE.indexOf(i) + 4 + 8) % 8] : k.base).multiplyScalar(dn ? .85 : 0); });
  if (!play.length && which !== 'own' && bar >= 8 && bar < 24) { const L = logs[which], f = fpsOf(which), i0 = Math.round(sec * f); play = []; for (let k = 0; k < 27; k++) if (L[i0]?.[1] >> k & 1) { let j = i0; while (j > 0 && L[j - 1][1] >> k & 1) j--; play.push({ on: t - (i0 - j) / f, off: t + .1, lane: -1, key: k, x: keyX(k), z: keyZ(k), c: LANE[(WHITE.indexOf(k) + 4) % 8] }); } }
  stage.play(play, t, cam, { roadOn, fx }); S.environmentIntensity = env; grade.uniforms.fl.value = clamp(flash); grade.uniforms.fc.value.set(fcol).convertLinearToSRGB(); grade.uniforms.ca.value = .0016 + caK + .006 * Math.min(1, flash) + .0018 * kick; grade.uniforms.n.value = n % 97; if (bar >= 2) grade.uniforms.vg.value = 1; tt.needsUpdate = true;
  comp.render(); return R.domElement.toDataURL('image/jpeg', .95);
};
function screenGain(g) { dev.screen.material.color.setScalar(g); mir.screen.material.color.setScalar(g * .8); }
window.total = Math.round(END * FPS); window.ready = 1;
