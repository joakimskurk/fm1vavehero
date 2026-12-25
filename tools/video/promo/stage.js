// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// The stage: a neon night (sky, sun, mountains), a mirror floor with a grid, the giant highway with its notes, light on every hit.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
export const LANE = ['#2ee6c8', '#3fc1ff', '#5b9bff', '#8b7dff', '#b86cff', '#ff5fc8', '#ff7a59', '#ffb43d'].map((c) => new THREE.Color(c));
const N = `float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);} float n1(float x){float i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(h(vec2(i,1.)),h(vec2(i+1.,1.)),f);}`;
export function makeStage(scene) {
  const U = { sky: { value: 1 }, hue: { value: 0 }, sun: { value: 1 }, t: { value: 0 }, scroll: { value: 0 }, kick: { value: 0 }, road: { value: 0 }, roadT: { value: 0 }, solo: { value: 0 } };
  const hue = `vec3 hs(vec3 c,float a){const vec3 k=vec3(.57735);float s=sin(a),o=cos(a);return c*o+cross(k,c)*s+k*dot(k,c)*(1.-o);}`;
  const sky = new THREE.Mesh(new THREE.SphereGeometry(400, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: U,
    vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 d;uniform float sky,hue,sun,t,kick,solo;${N}${hue}
    void main(){vec3 v=normalize(d);float e=v.y,a=atan(v.x,-v.z);
      vec3 c=mix(vec3(.21,.018,.17),vec3(.026,.006,.075),smoothstep(0.,.32,e)); c=mix(c,vec3(.012,.004,.035),smoothstep(.25,.9,e)); c+=vec3(.8,.12,.42)*.26*exp(-abs(e)*18.);
      vec2 g=vec2(a*90.,e*90.),i=floor(g);float s=step(.985,h(i))*smoothstep(.10,.0,length(fract(g)-.5)-.04)*smoothstep(.05,.3,e);c+=s*(.6+.4*sin(t*3.+h(i+3.)*40.))*vec3(.9,.95,1.2);
      vec2 q=vec2(a,e-.125);float r=length(q),R=.205;if(sun>.0){float y=(q.y+R)/(2.*R),b=step(.5,fract(y*9.-.0*t))+step(.62,y);float m=smoothstep(R,R-.003,r)*clamp(b+smoothstep(.0,.62,y)*.0,0.,1.);
        vec3 sc=mix(vec3(1.15,.05,.42),vec3(1.5,.62,.09),smoothstep(.1,.95,y));c=mix(c,sc*(1.+.25*kick),m*sun);c+=vec3(1.2,.25,.7)*exp(-max(r-R,0.)*10.)*.17*sun*(1.+.6*kick);}
      float wr=smoothstep(2.5,3.1,abs(a));float mt=.012+.085*mix(n1(a*7.+3.),.5,wr)*smoothstep(.10,.5,abs(a))+.03*mix(n1(a*23.+90.),.5,wr);if(e<mt){vec3 mc=mix(vec3(.10,.02,.2),vec3(.02,.005,.05),clamp((mt-e)*18.,0.,1.));c=mc;}c+=vec3(.12,.62,.85)*smoothstep(.0022,.0,abs(e-mt))*.8;
      c=mix(c,(.5+.5*cos(6.283*(vec3(.0,.33,.67)+a*.31831+e*1.2+t*.35)))*vec3(.62,.14,.62)*(.2+.8*exp(-abs(e-.15)*3.)),solo*.7);
      gl_FragColor=vec4(hs(c,hue)*sky,1.);}` }));
  scene.add(sky);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(800, 800).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, uniforms: U,
    vertexShader: 'varying vec3 w;void main(){w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}',
    fragmentShader: `varying vec3 w;uniform float sky,hue,scroll,kick,sun,solo;${hue}
    float ln(float x,float k){float f=abs(fract(x-.5)-.5),d=max(fwidth(x),1e-5)*k;return 1.-smoothstep(d*.4,d*1.4,f);}
    void main(){vec2 p=vec2(w.x,w.z-scroll)/4.;float D=length(w-cameraPosition);float f=exp(-D*.013);float g=max(ln(p.x,1.3),ln(p.y,1.3))*f;
      float gl=(exp(-abs(fract(p.x-.5)-.5)*14.)+exp(-abs(fract(p.y-.5)-.5)*14.))*f*.16;
      vec3 c=mix(vec3(.10,.010,.10),vec3(.006,.002,.018),f);c+=vec3(1.0,.09,.68)*(g*(.55+.8*kick)+gl*.7);
      float st=exp(-abs(w.x)*.10)*smoothstep(10.,-160.,w.z)*sun;c+=vec3(1.,.2,.28)*st*(.22+.3*sin(w.z*.9-scroll)*.5);
      gl_FragColor=vec4(hs(c,hue)*sky,mix(.86,1.,clamp(D/160.,0.,1.)));}` }));
  floor.position.y = -.82; floor.renderOrder = 1; scene.add(floor);
  // the highway: from the horizon onto the FM-1's eight keys
  const HZ = 3.35, LW = 1.019, V = 20, hy = (d) => 1.32 + 1.55 * (1 - Math.exp(-d / 3.2));
  const rg = new THREE.PlaneGeometry(8 * LW, 110, 1, 140); rg.rotateX(-Math.PI / 2); { const p = rg.attributes.position; for (let i = 0; i < p.count; i++) { const d = 55 + -p.getZ(i); p.setZ(i, HZ - d); p.setY(i, hy(d)); } }
  const road = new THREE.Mesh(rg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { ...U, L: { value: LANE } },
    vertexShader: 'varying vec3 w;varying vec2 u;void main(){u=uv;w=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 w;varying vec2 u;uniform float road,roadT,kick;uniform vec3 L[8];
    void main(){float x=u.x*8.;int i=int(clamp(floor(x),0.,7.));vec3 c=L[i];float d=${HZ.toFixed(2)}-w.z;float e=abs(fract(x-.5)-.5),fw=max(fwidth(x),1e-5);
      float ln=1.-smoothstep(fw*.6,fw*1.8,e),ed=exp(-max(min(x,8.-x),0.)*7.);float bt=(d-roadT*${V.toFixed(1)}*-1.)/(${V.toFixed(1)}*.4);float fb=max(fwidth(bt),1e-5);float b=1.-smoothstep(fb*.8,fb*2.,abs(fract(bt-.5)-.5));
      float fade=smoothstep(105.,30.,d)*smoothstep(-.1,1.2,d);vec3 o=c*c*.10+c*c*ln*.8+vec3(1.5,.16,1.0)*ed*(.8+kick)+vec3(.7,.2,1.)*b*.4;
      o=clamp(o,0.,3.);gl_FragColor=vec4(o,clamp(.72+ln*.2+ed*.4+b*.2,0.,.97)*fade*road);}` }));
  road.renderOrder = 3; scene.add(road);
  const add = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide };
  const ng = new RoundedBoxGeometry(.84, .18, .48, 4, .085), wg = new RoundedBoxGeometry(.5, .05, .16, 3, .024), tg = new THREE.BoxGeometry(.3, .05, 1); tg.translate(0, 0, -.5);
  const notes = [...Array(48)].map(() => { const g = new THREE.Group(), a = new THREE.Mesh(ng, new THREE.MeshBasicMaterial()), b = new THREE.Mesh(wg, new THREE.MeshBasicMaterial({ color: new THREE.Color(1.5, 1.5, 1.5) })), c = new THREE.Mesh(tg, new THREE.MeshBasicMaterial({ transparent: true, opacity: .75 })); b.position.y = .1; g.add(a, b, c); g.renderOrder = 4; [a, b, c].forEach((m) => { m.renderOrder = 4; }); g.visible = false; scene.add(g); return { g, a, c }; });
  const beamM = () => new THREE.ShaderMaterial({ ...add, uniforms: { c: { value: new THREE.Color() }, k: { value: 0 } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 u;uniform vec3 c;uniform float k;void main(){float x=abs(u.x-.5)*2.;float a=(exp(-x*5.)+.5*exp(-x*22.))*(1.-smoothstep(.85,1.,x))*pow(clamp(1.-u.y,0.,1.),1.6);gl_FragColor=vec4(c*a*k,1.);}' });
  const ringM = () => new THREE.ShaderMaterial({ ...add, uniforms: { c: { value: new THREE.Color() }, k: { value: 0 }, r: { value: 0 } }, vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 u;uniform vec3 c;uniform float k,r;void main(){float d=length(u);gl_FragColor=vec4(c*(exp(-abs(d-r)*26.)+.5*exp(-d*5.))*k*(1.-smoothstep(.8,1.,d)),1.);}' });
  const dc = document.createElement('canvas'); dc.width = dc.height = 64; { const x = dc.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#fff'); g.addColorStop(.35, 'rgba(255,255,255,.75)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); } const dot = new THREE.CanvasTexture(dc);
  const hits = [...Array(16)].map(() => { const g = new THREE.Group(), b = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 7).translate(0, 3.5, 0), beamM()), r = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 4.6).rotateX(-Math.PI / 2), ringM()); r.position.y = .08;
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3 * 16), 3)); const s = new THREE.Points(pg, new THREE.PointsMaterial({ ...add, size: .2, map: dot })); s.frustumCulled = false; g.add(b, r, s); [b, r, s].forEach((m) => { m.renderOrder = 6; }); g.visible = false; scene.add(g); return { g, b, r, s }; });
  const rnd = (n) => { const x = Math.sin(n * 91.7) * 43758.5; return x - Math.floor(x); };
  // list: {on, off, x, c, z} in film seconds
  function play(list, t, cam, { roadOn = 0, fx = 1 } = {}) {
    U.road.value = roadOn; U.roadT.value = t; road.visible = roadOn > 0; let i = 0, j = 0;
    for (const o of list) {
      const dt = o.on - t;
      if (roadOn > 0 && o.lane >= 0 && (dt > -.02 ? dt < 4.5 : o.off > t) && i < notes.length) {
        const n = notes[i++], d = Math.max(0, dt * V); n.g.visible = true; n.g.position.set(o.x, hy(d) + .1, HZ - d); n.a.visible = dt > -.02; n.g.children[1].visible = n.a.visible;
        n.a.material.color.copy(o.c).multiplyScalar(1.7); const len = (o.off - Math.max(t, o.on)) * V; n.c.visible = o.off - o.on > .36 && len > .1; n.c.material.color.copy(o.c).multiplyScalar(1.1); n.c.scale.z = Math.max(.01, len);
      }
      const a = t - o.on;
      if (fx && a >= 0 && a < .75 && j < hits.length) {
        const q = hits[j++], held = t < o.off, k = Math.max(Math.exp(-a * 6.5), held ? .42 : 0) * fx; q.g.visible = true; q.g.position.set(o.x, 1.2, o.z); q.b.rotation.y = Math.atan2(cam.position.x - o.x, cam.position.z - o.z);
        q.b.material.uniforms.c.value.copy(o.c); q.b.material.uniforms.k.value = 2.1 * k; q.b.scale.set(1, .55 + .6 * Math.min(1, a * 6), 1); q.r.material.uniforms.c.value.copy(o.c); q.r.material.uniforms.k.value = 2.2 * Math.exp(-a * 7) * fx; q.r.material.uniforms.r.value = .12 + a * 1.35;
        q.s.material.color.copy(o.c).lerp(new THREE.Color(1, 1, 1), .4).multiplyScalar(2.4 * Math.exp(-a * 4)); const p = q.s.geometry.attributes.position;
        for (let m = 0; m < 16; m++) { const s = o.on * 13 + m, an = rnd(s) * 6.283, v = 1.2 + 3.2 * rnd(s + 7); p.setXYZ(m, Math.cos(an) * v * a, .1 + (3 + 5 * rnd(s + 3)) * a - 9 * a * a, Math.sin(an) * v * a); } p.needsUpdate = true;
      }
    }
    for (; i < notes.length; i++) notes[i].g.visible = false; for (; j < hits.length; j++) hits[j].g.visible = false;
  }
  return { U, sky, floor, road, play };
}
export function makeEnv(r) {                         // the light the FM-1 mirrors: soft boxes over a dark room
  const s = new THREE.Scene(), box = (c, k, x, y, z, w, h) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  s.background = new THREE.Color('#1a0a2c'); box('#ffffff', 3, -3, 9, 2, 7, 4); box('#ff3fb8', 7, 9, 3, 1, 3, 9); box('#3fd0ff', 7, -10, 2.5, 0, 3, 9); box('#ff7a3d', 6, 0, 2, -11, 12, 3); box('#a080ff', 1.2, 0, 3, 11, 14, 3);
  const p = new THREE.PMREMGenerator(r), t = p.fromScene(s, .03).texture; return t;
}
