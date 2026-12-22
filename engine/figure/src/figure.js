// The figure: a man, what he wears, how he stands and what he is looking at. The page tells it which pieces are chosen;
// it fetches their parts, puts them on, moves him from one pose to the next, and lets the cloth and the light do the rest.
import * as THREE from 'three';
import {part, geometry} from './load.js';
import {detailArray, strandTexture} from './detail.js';
import {skinMaterial, hairMaterial, eyeMaterial, clothMaterial, mouthMaterial} from './mats.js';
import {Rig, skinned, FACE} from './rig.js';
import {Stage} from './stage.js';
import {fill, blend} from './poses.js';
import {Cloth, Body} from './cloth.js';
import {scenery} from './props.js';
import {SLOTS_OF, WEAR, HAIR, BUILDS} from './pieces.js';
const V3 = THREE.Vector3, D = Math.PI / 180, ease = t => t * t * (3 - 2 * t), clamp = (v, a, b) => Math.min(b, Math.max(a, v)), damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
export const VIEWS = { // where the lens looks: height, how much of him it takes in (metres), and which way he should face
  whole: {y: .93, span: 2.12}, face: {y: 1.705, span: .44, bone: 'head', dy: .045}, chest: {y: 1.30, span: .92, bone: 'spine02'}, hands: {y: .90, span: .80, bone: 'root', dy: -.04}, boots: {y: .26, span: .86}};
const CATS = {head: 'expression', hair: 'hair', beard: 'beard', hands: 'pose'};
export class Person { // a head, hands, eyes and hair on a rig of their own
  constructor(fig, who) { this.fig = fig; this.who = who; this.group = new THREE.Group(); this.face = {}; this.want = {}; this.gaze = [0, 0]; this.look = [0, 0]; this.blink = 0; this.nextBlink = 1.5; this.t = Math.random() * 20; this.meshes = new Map(); this.dirty = 1; }
  async load(tex) {
    const f = this.fig, h = await part(f.base, f.o.v, this.who + '-head'); this.h = h; this.rig = new Rig(h.meta.rig); const g = this.geo = geometry(h); g.setAttribute('ao', new THREE.BufferAttribute(new Uint8Array(h.meta.nv).fill(255), 1, true)); this.p0 = g.attributes.position.array.slice(); this.n0 = g.attributes.normal.array.slice(); g.attributes.position.setUsage(THREE.DynamicDrawUsage);
    const [map, relief] = await Promise.all([f.tex(this.who + '-skin.webp', 1), f.tex(this.who + '-relief.webp')]); this.skin = skinMaterial({map, relief}, f.detail); this.head = skinned(g, this.skin, this.rig); this.head.userData.cat = 'expression'; this.group.add(this.head);
    this.eyes = ['L', 'R'].map(s => { const e = new THREE.Mesh(f.eyeGeo, this.eyeMat ||= eyeMaterial(this.who === 'rae' ? {a: '#7d8b72', b: '#53614d', c: '#8a7748'} : {})); e.scale.setScalar(h.meta.er); e.userData.c = new V3(...h.meta.eyes[s]); e.userData.cat = 'expression'; this.group.add(e); return e; });
    const te = await part(f.base, f.o.v, this.who + '-teeth').catch(() => null); if (te) { this.tg = geometry(te); this.tp = te; this.t0 = this.tg.attributes.position.array.slice(); this.teeth = skinned(this.tg, mouthMaterial(), this.rig); this.teeth.castShadow = false; this.teeth.userData.cat = 'expression'; this.group.add(this.teeth); }
    this.n = {}; for (const u in h.meta.shapes) this.n[u] = h.meta.shapes[u];
  }
  express(id) { this.want = FACE[id] || FACE.calm; }
  deform(dt, now) { // the face moves towards what is wanted; the head's mesh is only rewritten when something changed
    this.t += dt; let ch = 0; const E = this.face, W = this.want, k = now ? 1 : 1 - Math.exp(-7 * dt);
    if ((this.nextBlink -= dt) < 0) { this.blink = 1; this.nextBlink = 2.2 + Math.random() * 3.8; if (Math.random() < .16) this.nextBlink = .28; } const bl = this.blink > 0 ? Math.sin(Math.PI * clamp(1 - this.blink, 0, 1)) : 0; if (this.blink > 0) this.blink -= dt * 6.2;
    for (const u in this.n) { const w = W[u] || 0, e = E[u] || 0; if (Math.abs(w - e) > .002) { E[u] = e + (w - e) * k; ch = 1; } }
    const up = clamp(-this.look[0] * .012, -.25, .22); if (Math.abs(bl - (this.bl || 0)) > .01 || Math.abs(up - (this.up || 0)) > .012) ch = 1; if (!ch && !this.dirty) return; this.bl = bl; this.up = up; this.dirty = 0;
    const P = this.geo.attributes.position.array, a = this.h.a; P.set(this.p0); let turn = 0;
    const L = W.L_mouth ?? 1, R = W.R_mouth ?? 1;
    for (const u in this.n) { let v = E[u] || 0; if (u === 'eye-left-closure' || u === 'eye-right-closure') v = Math.max(v, bl * .96, -up * 1.1 + v, .09 - Math.max(0, up)); /* a lid at rest covers the top of the iris */ if (u.endsWith('opened-up')) v += Math.max(0, up); if (v < .002) continue; const I = a['m_' + u + '_i'], Q = a['m_' + u + '_d'], s = this.n[u] * v, one = (L !== 1 || R !== 1) && u === 'mouth-corner-puller'; turn += v;
      for (let i = 0, j = 0; i < I.length; i++, j += 3) { const p = I[i] * 3; let k = s; if (one) { const x = clamp(this.p0[p] / .03 + .5, 0, 1); k *= R + (L - R) * x; } P[p] += Q[j] * k; P[p + 1] += Q[j + 1] * k; P[p + 2] += Q[j + 2] * k; } }
    this.geo.attributes.position.needsUpdate = true; this.normals();
    if (this.tp) { const v = E['mouth-open'] || 0, T = this.tg.attributes.position.array, I = this.tp.a['m_mouth-open_i'], Q = this.tp.a['m_mouth-open_d'], s = this.tp.meta.shapes['mouth-open'] * v; T.set(this.t0); for (let i = 0; i < I.length; i++) for (let c = 0; c < 3; c++) T[I[i] * 3 + c] += Q[i * 3 + c] * s; this.tg.attributes.position.needsUpdate = true; this.teeth.visible = v > .03 || (E['mouth-parling'] || 0) > .1; }
  }
  normals() { // how the moved skin turns: the change in each face's normal, added to the fine normals it was made with
    const P = this.geo.attributes.position.array, N = this.geo.attributes.normal.array, I = this.h.a.i, n = P.length; const acc = this._a ||= new Float32Array(n); if (!this._b) { this._b = new Float32Array(n); this.face3(this.p0, I, this._b); this.weld(); } acc.fill(0); this.face3(P, I, acc); this.sew(acc);
    for (let j = 0; j < n; j += 3) { const a = this._b, x = this.n0[j] + acc[j] - a[j], y = this.n0[j + 1] + acc[j + 1] - a[j + 1], z = this.n0[j + 2] + acc[j + 2] - a[j + 2], l = Math.hypot(x, y, z) || 1; N[j] = x / l; N[j + 1] = y / l; N[j + 2] = z / l; } this.geo.attributes.normal.needsUpdate = true;
  }
  face3(P, I, out) { for (let e = 0; e < I.length; e += 3) { const a = I[e] * 3, b = I[e + 1] * 3, c = I[e + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], X = uy * vz - uz * vy, Y = uz * vx - ux * vz, Z = ux * vy - uy * vx; for (const k of [a, b, c]) { out[k] += X; out[k + 1] += Y; out[k + 2] += Z; } } }
  weld() { const m = new Map(), P = this.p0; this._s = []; for (let i = 0; i < P.length; i += 3) { const k = Math.round(P[i] * 5e4) + ',' + Math.round(P[i + 1] * 5e4) + ',' + Math.round(P[i + 2] * 5e4), q = m.get(k); if (q === undefined) m.set(k, i); else this._s.push(q, i); } this.sew(this._b); }
  sew(a) { const S = this._s; for (let k = 0; k < S.length; k += 2) { const p = S[k], q = S[k + 1]; for (let c = 0; c < 3; c++) { const s = a[p + c] + a[q + c]; a[p + c] = a[q + c] = s; } } for (let j = 0; j < a.length; j += 3) { const l = Math.hypot(a[j], a[j + 1], a[j + 2]) || 1; a[j] /= l; a[j + 1] /= l; a[j + 2] /= l; } }
  place() { // the eyes ride the head, and look where he looks
    const i = this.rig.idx.head, m = this.rig.m[i], q = this.rig.q[i]; for (const e of this.eyes) { e.position.copy(e.userData.c).applyMatrix4(m); e.quaternion.copy(q).multiply(_q.setFromEuler(_e.set(clamp(this.gaze[0], -22, 24) * D, clamp(this.gaze[1], -34, 34) * D, 0, 'YXZ'))); }
  }
}
const _q = new THREE.Quaternion(), _e = new THREE.Euler();
export class Figure {
  constructor(canvas, base, o = {}) {
    this.canvas = canvas; this.base = base; this.o = o; this.on = {}; this.st = new Stage(canvas, {keep: o.keep, lite: o.lite}); this.detail = detailArray(this.st.r); this.eyeGeo = new THREE.SphereGeometry(1, 40, 28); this.strand = strandTexture(); this.texs = {}; this.worn = new Map(); this.state = {}; this.poses = o.poses || {};
    this.yaw = 0; this.yawT = 0; this.pitch = 0; this.pitchT = 0; this.view = {...VIEWS.whole, x: 0, zoom: .93}; this.viewT = {...this.view}; this.viewId = 'whole'; this.pan = [0, 0]; this.point = null; this.wind = 0; this.windT = .5; this.t = 0; this.still = !!o.still; this.P = fill(); this.A = this.P; this.B = this.P; this.k = 1; this.fades = []; this.pickMat = null; this.dpr = o.dpr || Math.min(window.devicePixelRatio || 1, o.lite ? 1.6 : 2); this.slow = 0; this.run = false; this.scene = this.st.scene;
  }
  tex(n, colour) { return this.texs[n] ||= new THREE.TextureLoader().loadAsync(this.base + n + (this.o.v || '')).then(t => { t.flipY = false; t.anisotropy = this.o.lite ? 4 : 8; if (colour) t.colorSpace = THREE.SRGBColorSpace; return t; }); }
  async load() {
    this.man = new Person(this, 'darrow'); await this.man.load(); this.rig = this.man.rig; this.scene.add(this.man.group); this.body = new Body(this.rig); const stone = clothMaterial(this.detail, [{tex: 'stone', a: '#3a3631', b: '#6a635a', rough: .74, tile: .55, bump: .9, cav: .5, quilt: [4, 0, .007, .55]}, {tex: 'stone', a: '#2c2825', b: '#4c463f', rough: .9, tile: .6, bump: 1, cav: .5, quilt: [5, 0, .011, 1.1]}]); stone.userData.u.uLit.value = 0; this.st.room(stone);
    const limbs = await this.tex('darrow-limbs.webp', 1); this.limbSkin = skinMaterial({map: limbs}, this.detail, {vao: 1, color: new THREE.Color(.98, 1.20, 1.40)}); this.pose(this.P, 0); this.frame();
  }
  pose(P, t) { this.rig.pose(P, {q: this.wq || new THREE.Quaternion(), p: new V3()}); }
  material(name) {
    const m = clothMaterial(this.detail, SLOTS_OF[name] || SLOTS_OF.shirt, {fringe: SLOTS_OF[name]?.fringe}), a = this.rig.side.L; m.userData.u.uArmS.value.copy(a.S); m.userData.u.uArmD.value.copy(a.W).sub(a.S).normalize(); return m;
  }
  async make(name, cat) { // one part, ready to go on
    const p = await part(this.base, this.o.v, name.split('~')[0]); let mesh, cloth;
    if (p.a.t && name.startsWith('cloak-')) mesh = skinned(geometry(p), hairMaterial(this.strand, HAIR.fur), this.rig);
    else if (name.startsWith('hair-') || name.startsWith('beard-') || name.startsWith('brows')) mesh = skinned(geometry(p), hairMaterial(this.strand, {...HAIR.dark, ...(name.startsWith('brows') ? HAIR.brows : {})}), this.rig);
    else if (/^darrow-(hands|feet)/.test(name)) mesh = skinned(geometry(p), this.limbSkin, this.rig);
    else if (p.a.pin) { const m = clothMaterial(this.detail, SLOTS_OF[name], {rest: 'restp', restN: 'restn', fringe: SLOTS_OF[name].fringe}); cloth = new Cloth(p, m, this.rig, this.body, {...(name.endsWith('-skirt') || /-skirt-/.test(name) ? {thick: .012, wind: .5} : {}), ...SLOTS_OF[name].cloth}); cloth.reset(); cloth.draw(); mesh = cloth.mesh; }
    else mesh = skinned(geometry(p), this.material(name), this.rig);
    mesh.userData.cat = cat; mesh.userData.name = name; return {name, cat, mesh, cloth, u: mesh.material.userData.u};
  }
  wanted(s) { // the parts a choice of pieces comes to: name -> category, with cuts and insets
    const L = new Map(), put = (n, c) => L.set(n, c), w = WEAR.clothing[s.clothing] || WEAR.clothing.linen, boots = s.feet !== 'barefoot', tall = boots && s.feet !== 'shoes'; put('darrow-hands', 'pose'); put('brows', 'expression'); put('hair-' + (s.hair || 'tousled'), 'hair'); if (s.beard === 'short' || s.beard === 'full') put('beard-' + s.beard, 'beard');
    put(tall ? 'trousers-tucked' : 'trousers', 'clothing'); for (const n of w.parts) put(n, 'clothing'); if (boots) for (const n of [].concat(WEAR.feet[s.feet] || WEAR.feet.worn)) put(n, 'feet'); else put('darrow-feet', 'feet');
    for (const c of ['cloak', 'hand', 'extra', 'side']) { const e = WEAR[c]?.[s[c]]; if (e) for (const n of e.parts) put(n, c); } return {L, w};
  }
  async wear(s, now) {
    const old = this.state; this.state = {...s}; const {L, w} = this.wanted(s), my = this.job = (this.job || 0) + 1; this.emit('busy', true);
    let made; try { made = await Promise.all([...L].filter(([n]) => !this.worn.has(n)).map(([n, c]) => this.make(n, c))); } finally { if (my === this.job) this.emit('busy', false); } if (my !== this.job) return;
    for (const [n, x] of this.worn) if (!L.has(n)) { this.worn.delete(n); this.fade(x, 0, now); } for (const x of made) { this.worn.set(x.name, x); this.scene.add(x.mesh); this.fade(x, 1, now); }
    this.man.skin.userData.u.uBib.value.y = w.bib || 1.450;
    for (const [n, x] of this.worn) { if (!x.u) continue; if (x.u.uInset) x.u.uInset.value = w.inset?.[n] || 0; if (x.u.uCut) x.u.uCut.value.set(...(w.cut?.[n] || (n === 'shirt' && w.parts.includes('belt') ? [1.050, 9, 9] : n === 'trousers-tucked' ? [.332, 1.078, 9] : n === 'trousers' ? [-9, 1.078, 9] : [-9, 9, 9]))); }
    this.thick = (w.thick || .016); this.man.express(s.expression); this.builds(s.build, now); const U = this.man.skin.userData.u; this.shaveT = s.beard === 'shaven' ? 1 : 0; if (this.shaveT && !U.uBare.value) U.uBare.value = await this.tex('darrow-shaven.webp', 1); if (now) U.uShave.value = this.shaveT;
    if (old.pose !== s.pose || old.hand !== s.hand || now) this.stance(s, now); if (now) this.settle(1.2); this.wake();
  }
  builds(id, now) { const b = BUILDS[id] || BUILDS.mending; this.bT = b; if (now || !this.bN) this.bN = JSON.parse(JSON.stringify(b)); }
  shape(dt) { const n = this.bN, t = this.bT, k = 1 - Math.exp(-5 * dt), R = this.rig; if (!n) return; n.widen += (t.widen - n.widen) * k; R.widen = n.widen; for (const g in t.s) { n.s[g] = n.s[g] || [1, 1]; for (let i = 0; i < 2; i++) n.s[g][i] += (t.s[g][i] - n.s[g][i]) * k; } if (!this.groups) { this.groups = {}; R.names.forEach((nm, i) => { const g = /upperarm/.test(nm) ? 'arm' : /lowerarm/.test(nm) ? 'fore' : /clavicle|shoulder/.test(nm) ? 'cap' : /spine0[123]/.test(nm) ? 'chest' : /spine0[45]|root/.test(nm) ? 'waist' : /neck/.test(nm) ? 'neck' : /upperleg/.test(nm) ? 'thigh' : /lowerleg/.test(nm) ? 'calf' : null; if (g) this.groups[i] = g; }); } for (const i in this.groups) R.scale[i] = n.s[this.groups[i]] || [1, 1]; }
  fade(x, to, now) { if (now || !x.u?.uShow) { if (x.u?.uShow) x.u.uShow.value = 1; if (!to) this.drop(x); return; } x.u.uShow.value = to ? 0 : 1; this.fades = this.fades.filter(f => f.x !== x); this.fades.push({x, to}); }
  drop(x) { this.scene.remove(x.mesh); if (x.mesh.material !== this.limbSkin) x.mesh.material.dispose(); x.mesh.geometry.dispose(); }
  stance(s, now) { // the pose he holds, and what a thing in his hand does to it
    const p = {...(this.poses[s.pose] || this.poses.square || {})}; const held = WEAR.hand?.[s.hand]?.pose; this.A = this.k < 1 ? blend(this.A, this.B, ease(this.k)) : this.B; this.B = fill({...p, ...(held && !p.hands ? held : {})}); this.k = now ? 1 : 0; if (now) this.A = this.B; this.yawT = Math.round(this.yaw / 360) * 360 + (p.turn || 0); if (now) this.yaw = this.yawT;
    if ((p.scene || '') !== (this.sceneId || '')) { this.sceneId = p.scene || ''; if (this.set) { this.scene.remove(this.set); this.set.traverse(o => o.geometry?.dispose()); } this.set = p.scene ? scenery(p.scene, this.detail) : null; if (this.set) this.scene.add(this.set); this.body.boxes = []; }
  }
  look(id) { const v = VIEWS[id]; if (!v) return; this.viewId = id; this.viewT = {...v, zoom: 1}; this.pan = [0, 0]; this.pitchT = 0; this.wake(); this.emit('view', id); }
  mood(id) { this.st.mood(id); this.emit('mood', id); this.wake(); }
  zoom(f) { this.viewT.zoom = clamp(this.viewT.zoom * f, .75, 6.5 * this.viewT.span / 2.12 + 1.2); this.wake(); }
  settle(sec) { const C = this.cloths(); if (!C.length) return; for (const c of C) c.reset(); for (const c of C) { this.body.update(c.o.thick ?? this.thick + .014); for (let t = 0; t < sec; t += 1 / 60) c.step(1 / 60, 6, 0); } }
  cloths() { return [...this.worn.values()].filter(x => x.cloth).map(x => x.cloth); }
  frame() { // the lens
    const st = this.st, v = this.view, c = st.cam, a = c.aspect, tan = Math.tan(c.fov * D / 2), wide = Math.min(1, a / (v.span > 1.5 ? .52 : .8)), d = v.span / 2 / tan / wide / v.zoom; const y = v.y + (v.oy || 0), p = this.pitch * D; c.position.set((v.x || 0) + this.pan[0] * 0, y + Math.sin(p) * d, Math.cos(p) * d); c.lookAt(v.x || 0, y, 0); c.updateMatrixWorld(); this.dist = st.dist = d; const near = clamp(1 - (d - .9) / 3, 0, 1); st.focus = [.16 + .30 * (1 - near), 1.5 + .8 * near, -.10 * near]; st.fit?.(y, d);
  }
  tick(now) {
    if (!this.run) return; requestAnimationFrame(t => this.tick(t)); const dt = Math.min(.05, Math.max(.001, (now - (this.last || now - 16)) / 1000)); this.last = now; if (document.hidden || this.off) return; this.update(dt); this.st.render(dt); this.budget(dt);
  }
  budget(dt) { this.slow = this.slow * .95 + dt * .05; this.fr = (this.fr || 0) + 1; if (this.fr % 90 === 0 && this.slow > .030 && this.dpr > .85 && !this.o.keep) { this.dpr = Math.max(.8, this.dpr * .82); this.size(); } }
  size() { const r = this.canvas.parentElement.getBoundingClientRect(); if (r.width && r.height) { this.st.size(r.width, r.height, this.dpr); this.frame(); } }
  update(dt) {
    this.t += dt; const m = this.man, R = this.rig, calm = this.still ? 0 : 1;
    this.vy = (this.vy || 0) * Math.exp(-3.2 * dt); if (!this.drag) this.yawT += this.vy * dt; const y0 = this.yaw; this.yaw = damp(this.yaw, this.yawT, 11, dt); this.pitch = damp(this.pitch, this.pitchT, 8, dt); this.spin = (this.yaw - y0) / dt;
    if (this.k < 1) this.k = Math.min(1, this.k + dt / .95); const P = this.P = this.k < 1 ? blend(this.A, this.B, ease(this.k)) : {...this.B, root: [...this.B.root], spine: [...this.B.spine]};
    const sw = P.sway * calm; R.breath = Math.sin(this.t * 1.35) * .5 * calm; P.root[0] += Math.sin(this.t * .43) * .006 * sw; P.root[2] += Math.sin(this.t * .31 + 1) * .003 * sw; P.spine[2] += Math.sin(this.t * .43 + .4) * .5 * sw;
    // what he looks at: the pointer when there is one, the lens when there is not, and only as far as a neck goes
    const wy = this.yaw - Math.round(this.yaw / 360) * 360, face = (this.B.gaze !== undefined ? this.B.gaze : 1); let ty = -wy, tp = 0; if (this.point) { ty += this.point[0] * 26; tp = -this.point[1] * 16; } const by = P.root[3] + P.spine[1] + P.neck[1], bp = P.root[4] + P.spine[0] + P.neck[0]; ty -= by; tp -= bp * .5; const seen = Math.abs(ty) < 100 ? face : 0, sac = this.sac ||= [0, 0, 0]; if ((sac[2] -= dt) < 0) { sac[0] = (Math.random() - .5) * 3 * calm; sac[1] = (Math.random() - .5) * 5 * calm; sac[2] = .5 + Math.random() * 1.8; }
    m.look[0] = damp(m.look[0], clamp(tp * .55, -16, 18) * seen, 4.5, dt); m.look[1] = damp(m.look[1], clamp(ty * .62, -44, 44) * seen, 4.5, dt); P.look = m.look; m.gaze[0] = damp(m.gaze[0], clamp(tp - m.look[0], -16, 18) * seen + sac[0], 16, dt); m.gaze[1] = damp(m.gaze[1], clamp(ty - m.look[1], -28, 28) * seen + sac[1], 16, dt);
    if (this.shaveT !== undefined) { const u = m.skin.userData.u.uShave; u.value = damp(u.value, this.shaveT, 5, dt); }
    this.shape(dt); this.wq = (this.wq || new THREE.Quaternion()).setFromAxisAngle(UP, this.yaw * D); this.pose(P); if (this.set) { this.set.quaternion.copy(this.wq); this.body.boxes = this.set.userData.boxes; this.body.turn = this.yaw * D; } m.deform(dt); m.place(); this.props?.(dt, P);
    const C = this.cloths(); if (C.length) { this.wind = damp(this.wind, this.windT * calm, 1.2, dt); const sub = this.o.lite ? 6 : 8, n = dt > .024 ? 2 : 1; for (const c of C) { if (this.still && c.calm > 90) { c.targets(); continue; } c.calm++; this.body.update(c.o.thick ?? this.thick + .014); for (let i = 0; i < n; i++) c.step(dt / n, sub, this.wind); c.draw(); } }
    for (const f of this.fades) { const u = f.x.u.uShow; u.value = clamp(u.value + (f.to ? 1 : -1) * dt / .75, 0, 1); f.done = u.value === f.to; if (f.done && !f.to) this.drop(f.x); } this.fades = this.fades.filter(f => !f.done);
    const v = this.view, w = this.viewT, k = 5.5; let wy2 = w.y; if (w.bone) wy2 = R.p[R.idx[w.bone]].y + (w.dy ?? 0) + (w.bone === 'spine02' ? .06 : 0); else if (this.viewId === 'whole') { const top = Math.max(1.05, R.p[R.idx.head].y + .235 + (this.B.root[1] < -.2 ? .03 : 0)); w.span = top * 1.115; wy2 = top * .488; } v.y = damp(v.y, wy2 + this.pan[1], k, dt); v.x = damp(v.x, (w.bone ? R.p[R.idx[w.bone]].x : 0) + this.pan[0], k, dt); v.span = damp(v.span, w.span, k, dt); v.zoom = damp(v.zoom, w.zoom, 9, dt); this.frame(); this.st.follow?.(this, dt);
  }
  pick(x, y, get) { // what is under this point: the parts drawn as flat colours into a single pixel
    const st = this.st, r = st.r; if (!this.pickMat) { this.pickMat = new THREE.ShaderMaterial({side: THREE.DoubleSide, uniforms: {id: {value: 0}}, vertexShader: '#include <common>\n#include <skinning_pars_vertex>\nvoid main(){\n#include <skinbase_vertex>\n#include <begin_vertex>\n#include <skinning_vertex>\n#include <project_vertex>\n}', fragmentShader: 'uniform float id;void main(){gl_FragColor=vec4(id/255.,0.,0.,1.);}'}); this.pickRT = new THREE.WebGLRenderTarget(1, 1); }
    const list = []; const hide = []; this.scene.traverse(o => { if (!o.isMesh) return; const c = o.userData.cat; if (!c || !o.visible) { if (o.visible) { hide.push(o); o.visible = false; } return; } list.push(o); o.onBeforeRender = () => { this.pickMat.uniforms.id.value = list.indexOf(o) + 1; this.pickMat.uniformsNeedUpdate = true; }; });
    const c = st.cam, W = st.W, H = st.H; c.setViewOffset(W, H, x * W, y * H, 1, 1); const bg = this.scene.background; this.scene.background = null; this.scene.overrideMaterial = this.pickMat; const sh = r.shadowMap.autoUpdate; r.shadowMap.autoUpdate = false; const cc = r.getClearColor(new THREE.Color()), ca = r.getClearAlpha(); r.setClearColor(0, 0); r.setRenderTarget(this.pickRT); r.clear(); r.render(this.scene, c); const b = new Uint8Array(4); r.readRenderTargetPixels(this.pickRT, 0, 0, 1, 1, b); r.setRenderTarget(null); r.setClearColor(cc, ca); r.shadowMap.autoUpdate = sh; this.scene.overrideMaterial = null; this.scene.background = bg; c.clearViewOffset(); for (const o of hide) o.visible = true; for (const o of list) o.onBeforeRender = NOP; const o = list[b[0] - 1]; return o ? o.userData.cat : null;
  }
  lit(cat) { if (cat === this.litCat) return; this.litCat = cat; for (const x of this.worn.values()) if (x.u?.uLit) x.u.uLit.value = x.cat === cat ? .55 : 0; }
  hook() { // the hand on the glass: drag to turn him, pinch or wheel to come closer, tap to choose
    const c = this.canvas, P = new Map(); let d0 = 0, moved = 0, t0 = 0, last = 0; const at = e => { const r = c.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height, r]; };
    c.addEventListener('pointerdown', e => { P.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; t0 = e.timeStamp; this.drag = P.size === 1; this.vy = 0; if (P.size === 2) { const [a, b] = [...P.values()]; d0 = Math.hypot(a[0] - b[0], a[1] - b[1]); c.setPointerCapture?.(e.pointerId); } });
    window.addEventListener('pointermove', e => { const [x, y, r] = at(e); if (e.pointerType === 'mouse' || P.has(e.pointerId)) this.point = [clamp(x * 2 - 1, -1.6, 1.6), clamp(1 - y * 2 - (this.viewId === 'face' ? 0 : .62), -1.4, 1.4)]; const p = P.get(e.pointerId); if (!p) { if (e.pointerType === 'mouse' && e.target === c && e.timeStamp - last > 90) { last = e.timeStamp; const k = this.pick(x, y); this.lit(k); c.style.cursor = k ? 'pointer' : 'grab'; this.emit('over', k, e); } return; }
      const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; moved += Math.abs(dx) + Math.abs(dy); if (P.size === 1) { const s = 190 / r.width; this.yawT += dx * s; const n = dx * s / Math.max(.008, (e.timeStamp - (this.pt || 0)) / 1000); this.vy = (this.vy || 0) * .6 + clamp(n, -420, 420) * .4; this.pt = e.timeStamp; if (e.pointerType === 'mouse' || this.viewT.zoom > 1.05 || this.viewId !== 'whole') { if (this.viewId === 'whole' && this.viewT.zoom <= 1.05) this.pitchT = clamp(this.pitchT + dy * .12, -6, 24); else this.pan[1] = clamp(this.pan[1] + dy / r.height * this.view.span / this.view.zoom, -.8, .8); } }
      else if (P.size === 2) { const [a, b] = [...P.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (d0) this.zoom(d / d0); d0 = d; } this.wake(); }, {passive: true});
    const up = e => { if (!P.delete(e.pointerId)) return; if (P.size === 0) { this.drag = false; if (e.timeStamp - (this.pt || 0) > 80) this.vy = 0; if (e.type === 'pointerup' && moved < 8 && e.timeStamp - t0 < 450) { const [x, y] = at(e), k = this.pick(x, y); if (k) this.emit('pick', k); } if (e.pointerType !== 'mouse') this.point = null; } d0 = 0; }; window.addEventListener('pointerup', up); window.addEventListener('pointercancel', up);
    c.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse') { this.lit(null); this.emit('over', null, e); } }); document.addEventListener('mouseleave', () => { this.point = null; });
    c.addEventListener('keydown', e => { const k = {ArrowLeft: [-24, 0], ArrowRight: [24, 0], '+': [0, 1.2], '=': [0, 1.2], '-': [0, 1 / 1.2]}[e.key]; if (!k) return; e.preventDefault(); this.yawT += k[0]; if (k[1]) this.zoom(k[1]); });
    c.addEventListener('wheel', e => { if (!e.ctrlKey && !this.o.wheel && this.viewT.zoom <= 1.01 && e.deltaY > 0) return; e.preventDefault(); this.zoom(Math.exp(-e.deltaY * (e.ctrlKey ? .012 : .0016))); }, {passive: false});
  }
  start() { if (this.run) return; this.run = true; this.last = 0; requestAnimationFrame(t => this.tick(t)); }
  stop() { this.run = false; }
  wake() {}
  emit(k, ...a) { this.on[k]?.(...a); }
  close() { return this.viewId !== 'whole' || this.viewT.zoom > 1.05; }
  async shot(w = 1200, h = 1800) { const st = this.st, W = st.W, H = st.H, a = this.canvas.parentElement.getBoundingClientRect(); st.size(w, h, 1); this.frame(); st.render(0); const b = await new Promise(r => this.canvas.toBlob(r, 'image/png')); st.size(a.width, a.height, this.dpr); this.frame(); st.render(0); return b; }
}
const UP = new V3(0, 1, 0), NOP = () => {};
