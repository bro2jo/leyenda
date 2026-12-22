// The body as bones. Every bone rests unrotated in model space, so a pose is written in plain metres and directions:
// where the pelvis is, how the back bends, where each hand and foot goes and what it faces. Two-bone reaches do the rest.
import * as THREE from 'three';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), D = Math.PI / 180;
const eul = (p, y, r) => Q().setFromEuler(new THREE.Euler(p * D, y * D, r * D, 'YXZ'));
const _m = new THREE.Matrix4(), _a = V(), _b = V(), _c = V();
function frame(u, n) { // a rotation whose x runs along u, with n as near z as it can be
  const x = _a.copy(u).normalize().clone(), z = _b.copy(n).addScaledVector(x, -x.dot(n)).normalize().clone(), y = V().crossVectors(z, x); return Q().setFromRotationMatrix(_m.makeBasis(x, y, z));
}
const between = (fa, fb) => fb.clone().multiply(fa.clone().invert()); // rest frame -> posed frame
export const GRIPS = { // curl of index, middle, ring, little: [knuckle, middle, end]; then the thumb [out, across, bend]
  loose: [[14, 22, 12], [20, 28, 14], [26, 32, 16], [30, 34, 18], [0, 8, 12]],
  open: [[2, 4, 3], [2, 5, 3], [4, 6, 4], [6, 8, 5], [-6, 0, 4]],
  fist: [[78, 96, 58], [82, 98, 58], [84, 98, 58], [84, 96, 56], [6, 46, 44]],
  rod: [[52, 72, 42], [58, 74, 44], [62, 76, 46], [66, 78, 48], [2, 40, 30]],
  hilt: [[56, 78, 44], [62, 80, 46], [66, 82, 48], [70, 84, 50], [2, 42, 34]],
  cup: [[30, 44, 24], [34, 46, 26], [38, 48, 28], [44, 50, 30], [2, 34, 16]],
  rest: [[10, 14, 8], [12, 16, 9], [14, 18, 10], [18, 20, 11], [2, 10, 10]],
  grasp: [[38, 40, 20], [42, 42, 22], [44, 44, 22], [46, 44, 22], [0, 26, 18]],
  bowl: [[16, 20, 10], [14, 20, 10], [16, 22, 12], [22, 26, 14], [-4, 14, 10]],
};
const FACE = {}; // the expressions, as amounts of each shape
Object.assign(FACE, {
  calm: {'eye-left-slit': .22, 'eye-right-slit': .22, 'eyebrows-left-down': .22, 'eyebrows-right-down': .22, 'mouth-compression': .10},
  laughing: {'mouth-corner-puller': .80, 'mouth-open': .30, 'mouth-parling': .55, 'mouth-upward-retraction': .35, 'eye-left-slit': .62, 'eye-right-slit': .62, 'nose-left-elevation': .30, 'nose-right-elevation': .30, 'eyebrows-left-extern-up': .25, 'eyebrows-right-extern-up': .25},
  wry: {'mouth-corner-puller': .42, 'mouth-compression': .15, 'eyebrows-left-extern-up': .45, 'eyebrows-right-down': .22, 'eye-left-slit': .22, 'eye-right-slit': .38, L_mouth: .9, R_mouth: .12},
  weary: {'eye-left-slit': .52, 'eye-right-slit': .52, 'eyebrows-left-inner-up': .42, 'eyebrows-right-inner-up': .42, 'mouth-depression': .12},
  patient: {'eye-left-slit': .22, 'eye-right-slit': .22, 'mouth-corner-puller': .14, 'eyebrows-left-inner-up': .08, 'eyebrows-right-inner-up': .08},
  reading: {'eye-left-slit': .58, 'eye-right-slit': .50, 'eyebrows-left-down': .50, 'eyebrows-right-down': .30, 'mouth-compression': .20},
  'word-left-out': {'eye-left-slit': .25, 'eye-right-slit': .18, 'eyebrows-left-extern-up': .20, 'eyebrows-right-down': .10, 'mouth-compression': .28},
  'slept-on-it': {'eye-left-opened-up': .18, 'eye-right-opened-up': .18, 'mouth-corner-puller': .24, 'mouth-compression': .10},
  grim: {'eyebrows-left-down': .85, 'eyebrows-right-down': .85, 'eye-left-slit': .40, 'eye-right-slit': .40, 'mouth-compression': .60, 'mouth-depression': .28},
  'war-cry': {'mouth-open': .95, 'mouth-parling': .75, 'mouth-upward-retraction': .60, 'mouth-retraction': .35, 'eyebrows-left-down': 1, 'eyebrows-right-down': 1, 'nose-left-elevation': .8, 'nose-right-elevation': .8, 'eye-left-slit': .25, 'eye-right-slit': .25, 'neck-platysma': .8},
  unbowed: {'eyebrows-left-down': .28, 'eyebrows-right-down': .28, 'eye-left-slit': .14, 'eye-right-slit': .14, 'mouth-corner-puller': .14, 'mouth-compression': .28},
  'on-her': {'eye-left-slit': .30, 'eye-right-slit': .30, 'mouth-corner-puller': .40, 'eyebrows-left-inner-up': .28, 'eyebrows-right-inner-up': .28},
});
export {FACE};
export class Rig {
  constructor(def) {
    this.names = def.map(b => b[0]); this.idx = Object.fromEntries(this.names.map((n, i) => [n, i])); this.parent = def.map(b => b[1]); this.head = def.map(b => V(...b[2])); this.tail = def.map(b => V(...b[3])); this.n = def.length;
    this.q = def.map(() => Q()); this.p = this.head.map(h => h.clone()); this.scale = def.map(() => [1, 1]); this.mats = new Float32Array(1024 * 4); this.m = def.map(() => new THREE.Matrix4()); this.widen = 0; this.breath = 0;
    this.bones = this.names.map(() => new THREE.Bone()); this.skel = new THREE.Skeleton(this.bones, this.bones.map(() => new THREE.Matrix4())); this.skel.update = () => { if (this.skel.boneTexture === null) this.skel.computeBoneTexture(); };
    const h = this.h = n => this.head[this.idx[n]]; this.side = {};
    for (const s of ['L', 'R']) {
      const S = h('upperarm01.' + s), E = h('lowerarm01.' + s), W = h('wrist.' + s), K = h('finger3-1.' + s), I = h('finger2-1.' + s), T = h('finger5-1.' + s), out = s === 'L' ? 1 : -1;
      const u1 = V().subVectors(E, S), u2 = V().subVectors(W, E), n = V().crossVectors(u1, u2), fd = V().subVectors(K, W).normalize(), palm = V().crossVectors(V().subVectors(I, T), fd).multiplyScalar(-out).normalize();
      const HP = h('upperleg01.' + s), KN = h('lowerleg01.' + s), A = h('foot.' + s), t1 = V().subVectors(KN, HP), t2 = V().subVectors(A, KN), kx = V(1, 0, 0);
      this.side[s] = {S, E, W, l1: u1.length(), l2: u2.length(), f1: frame(u1, n), f2: frame(u2, n), fh: frame(fd, palm), fd, palm, HP, KN, A, k1: t1.length(), k2: t2.length(), g1: frame(t1, kx), g2: frame(t2, kx), knuckle: V().addVectors(K, h('finger4-1.' + s)).multiplyScalar(.5)};
      this.side[s].grip = V().copy(this.side[s].knuckle).lerp(W, .16).addScaledVector(palm, .034); // where a held thing sits
      this.side[s].hinge = {}; for (let f = 2; f <= 5; f++) this.side[s].hinge[f] = V().crossVectors(fd, palm).normalize().multiplyScalar(1);
    }
    this.pelvis = h('root').clone(); this.hipMid = V().addVectors(this.side.L.HP, this.side.R.HP).multiplyScalar(.5);
  }
  set(n, q) { this.q[this.idx[n]].copy(q); }
  fk(i, r) { // place bone i from its parent, turned by r on top of the parent's turn
    const p = this.parent[i]; this.q[i].copy(this.q[p]).multiply(r); this.p[i].copy(this.head[i]).sub(this.head[p]); this.p[i].applyQuaternion(this.q[p]).add(this.p[p]);
  }
  follow(i) { const p = this.parent[i]; this.q[i].copy(this.q[p]); this.p[i].copy(this.head[i]).sub(this.head[p]).applyQuaternion(this.q[p]).add(this.p[p]); }
  pose(P, world) { // P: a pose in numbers (poses.js); world: the turn and place of the whole man
    const I = this.idx, W = world || {q: Q(), p: V()}, r = P.root, wq = W.q, toW = v => v.clone().applyQuaternion(wq).add(W.p), dirW = v => v.clone().applyQuaternion(wq);
    this.q[0].copy(wq).multiply(eul(r[4], r[3], r[5])); // the pelvis turns about the hips' middle
    const piv = toW(V(this.hipMid.x + r[0], this.hipMid.y + r[1], this.hipMid.z + r[2])); this.p[0].copy(this.head[0]).sub(this.hipMid).applyQuaternion(this.q[0]).add(piv);
    const br = this.breath, S = P.spine, share = [.12, .18, .22, .26, .22]; ['spine05', 'spine04', 'spine03', 'spine02', 'spine01'].forEach((n, k) => this.fk(I[n], eul(S[0] * share[k] - (k === 3 ? br * 1.1 : 0), S[1] * share[k], S[2] * share[k])));
    const N = P.neck, ns = [.18, .20, .22, .40]; ['neck01', 'neck02', 'neck03', 'head'].forEach((n, k) => this.fk(I[n], eul((N[0] + (P.look ? P.look[0] : 0)) * ns[k] + (k === 0 ? br * .7 : 0), (N[1] + (P.look ? P.look[1] : 0)) * ns[k], N[2] * ns[k])));
    for (const s of ['L', 'R']) { const o = s === 'L' ? 1 : -1, c = P['clav' + s]; this.fk(I['clavicle.' + s], eul(0, -o * c[1], o * (c[0] + br * 1.4))); if (this.widen) this.p[I['clavicle.' + s]].add(V(o * this.widen, 0, 0).applyQuaternion(this.q[I.spine01])); this.fk(I['shoulder01.' + s], eul(0, -o * c[1] * .3, o * c[0] * .4)); }
    const order = P.handL.in === 'hand.R' ? ['R', 'L'] : ['L', 'R'];
    for (const s of order) this.arm(s, P['hand' + s], toW, dirW, P);
    for (const s of ['L', 'R']) this.leg(s, P['foot' + s], toW, dirW, wq);
    this.fill();
  }
  arm(s, H, toW, dirW) {
    const I = this.idx, d = this.side[s], o = s === 'L' ? 1 : -1, sh = I['shoulder01.' + s], ua = I['upperarm01.' + s]; this.follow(ua); const S = this.p[ua], ch = this.q[I.spine01];
    let T, pole, fing, palm; const at = V(...H.to), pl = V(...H.pole), fd = V(...H.fingers).normalize(), pm = V(...H.palm).normalize();
    if (H.in === 'chest') { const c0 = this.head[I.spine01], cp = this.p[I.spine01]; T = at.applyQuaternion(ch).add(cp); pole = pl.applyQuaternion(ch); fing = fd.applyQuaternion(ch); palm = pm.applyQuaternion(ch); }
    else if (H.in === 'hand.R') { const q = this.q[I['wrist.R']], g = this.grip('R'); T = at.applyQuaternion(this.gripQ).add(g); fing = fd.applyQuaternion(this.gripQ); palm = pm.applyQuaternion(this.gripQ); pole = dirW(pl); }
    else { T = toW(at); pole = dirW(pl); fing = dirW(fd); palm = dirW(pm); }
    const hq = between(d.fh, frame(fing, palm)); // the hand first: the wrist is wherever puts the grip on the point asked for
    const w = H.wrist ? T.clone() : T.clone().sub(V().subVectors(d.grip, d.W).applyQuaternion(hq));
    const L = V().subVectors(w, S), len = Math.min(L.length(), (d.l1 + d.l2) * .9985); L.normalize(); const x = (d.l1 * d.l1 - d.l2 * d.l2 + len * len) / (2 * len), y = Math.sqrt(Math.max(0, d.l1 * d.l1 - x * x));
    const pp = pole.clone().addScaledVector(L, -pole.dot(L)).normalize(), E = S.clone().addScaledVector(L, x).addScaledVector(pp, y), W = S.clone().addScaledVector(L, len);
    const u1 = V().subVectors(E, S), u2 = V().subVectors(W, E), n = V().crossVectors(u1, u2); if (n.lengthSq() < 1e-8) n.crossVectors(u1, pp).negate(); n.normalize();
    const q1 = between(d.f1, frame(u1, n)), q2 = between(d.f2, frame(u2, n)); // the upper arm's twist grows down its length; the shoulder keeps the torso's
    const r0 = V().subVectors(d.E, d.S).applyQuaternion(this.q[ua]).normalize(), sw = Q().setFromUnitVectors(r0, u1.clone().normalize()).multiply(this.q[ua]);
    this.q[ua].copy(sw).slerp(q1, .45); const u2i = I['upperarm02.' + s]; this.follow(u2i); this.q[u2i].copy(q1); const la = I['lowerarm01.' + s]; this.q[la].copy(q2); this.p[la].copy(E);
    const ax = u2.clone().normalize(), rel = hq.clone().multiply(q2.clone().invert()); // the hand's turn, its twist part spread along the forearm
    const pr = V(rel.x, rel.y, rel.z).dot(ax); const tw = new THREE.Quaternion(ax.x * pr, ax.y * pr, ax.z * pr, rel.w); if (tw.lengthSq() < 1e-6) tw.set(0, 0, 0, 1); tw.normalize(); const id = Q();
    this.q[la].copy(id.clone().slerp(tw, .28)).multiply(q2); const l2 = I['lowerarm02.' + s]; this.p[l2].copy(this.head[l2]).sub(this.head[la]).applyQuaternion(q2).add(E); this.q[l2].copy(id.clone().slerp(tw, .74)).multiply(q2);
    const wi = I['wrist.' + s]; this.p[wi].copy(W); this.q[wi].copy(hq); if (s === 'R') this.gripQ = hq.clone();
    const G = typeof H.grip === 'string' ? GRIPS[H.grip] : H.grip || GRIPS.loose, side = d.palm;
    for (let f = 2; f <= 5; f++) { const c = G[f - 2]; for (let k = 1; k <= 3; k++) { const i = I[`finger${f}-${k}.${s}`], a = this.fingerAxis(s, f); this.fk(i, Q().setFromAxisAngle(a, c[k - 1] * D)); if (k === 1) this.q[i].multiply(Q().setFromAxisAngle(side, -this.splay(s, f) * (c[0] > 40 ? .95 : .62) * (H.spread ?? 1))); } }
    const t = G[4], T1 = this.thumb(s); this.fk(I[`finger1-1.${s}`], Q().setFromAxisAngle(T1.out, t[0] * D).multiply(Q().setFromAxisAngle(T1.across, t[1] * D))); this.fk(I[`finger1-2.${s}`], Q().setFromAxisAngle(T1.bend, t[2] * .7 * D)); this.fk(I[`finger1-3.${s}`], Q().setFromAxisAngle(T1.bend, t[2] * D));
  }
  fingerAxis(s, f) { const k = s + f; this._fa ||= {}; if (!this._fa[k]) { const a = this.h(`finger${f}-1.${s}`), b = this.tail[this.idx[`finger${f}-3.${s}`]]; this._fa[k] = V().crossVectors(V().subVectors(b, a).normalize(), this.side[s].palm).normalize(); } return this._fa[k]; }
  splay(s, f) { const k = s + f; this._sp ||= {}; if (this._sp[k] === undefined) { const u = n => V().subVectors(this.h(`finger${n}-2.${s}`), this.h(`finger${n}-1.${s}`)).normalize(), a = u(3).lerp(u(4), .4).normalize(), b = u(f), p = this.side[s].palm; a.addScaledVector(p, -a.dot(p)).normalize(); b.addScaledVector(p, -b.dot(p)).normalize(); this._sp[k] = Math.atan2(V().crossVectors(a, b).dot(p), a.dot(b)); } return this._sp[k]; }
  thumb(s) { this._t ||= {}; if (!this._t[s]) { const d = this.side[s], a = this.h('finger1-1.' + s), b = this.tail[this.idx['finger1-3.' + s]], u = V().subVectors(b, a).normalize(), to = V().subVectors(d.knuckle, b).addScaledVector(d.palm, .055).normalize(), across = V().crossVectors(u, to).normalize(); this._t[s] = {across, bend: across.clone().lerp(V().crossVectors(u, d.fd).normalize().multiplyScalar(V().crossVectors(u, d.fd).dot(across) < 0 ? -1 : 1), .4).normalize(), out: d.fd.clone()}; } return this._t[s]; }
  leg(s, F, toW, dirW, wq) {
    const I = this.idx, d = this.side[s], t1 = I['upperleg01.' + s], o = s === 'L' ? 1 : -1; this.fk(t1, Q()); const H = this.p[t1], A = toW(V(...F.to)), pole = dirW(V(...F.pole));
    const L = V().subVectors(A, H), len = Math.min(L.length(), (d.k1 + d.k2) * .9992); L.normalize(); const x = (d.k1 * d.k1 - d.k2 * d.k2 + len * len) / (2 * len), y = Math.sqrt(Math.max(0, d.k1 * d.k1 - x * x)), pp = pole.clone().addScaledVector(L, -pole.dot(L)).normalize();
    const K = H.clone().addScaledVector(L, x).addScaledVector(pp, y), An = H.clone().addScaledVector(L, len), n = V().crossVectors(L, pp).negate().normalize(); // the knee's hinge: to his left
    const u1 = V().subVectors(K, H), u2 = V().subVectors(An, K), q1 = between(d.g1, frame(u1, n)), q2 = between(d.g2, frame(u2, n));
    const sw = Q().setFromUnitVectors(V().subVectors(d.KN, d.HP).applyQuaternion(this.q[0]).normalize(), u1.clone().normalize()).multiply(this.q[0]); this.q[t1].copy(sw).slerp(q1, .5);
    const t2 = I['upperleg02.' + s]; this.follow(t2); this.p[t2].copy(this.head[t2]).sub(d.HP).applyQuaternion(q1).add(H); this.q[t2].copy(q1); const k1 = I['lowerleg01.' + s]; this.p[k1].copy(K); this.q[k1].copy(q2); const k2 = I['lowerleg02.' + s]; this.follow(k2);
    const f = I['foot.' + s]; this.p[f].copy(An); this.q[f].copy(wq).multiply(eul(F.pitch || 0, (F.yaw || 0) - o * 9, F.roll || 0)); this.fk(I['toe.' + s], eul(F.toe || 0, 0, 0)); this.q[k2].copy(q2);
  }
  grip(s) { const d = this.side[s], i = this.idx['wrist.' + s]; return V().subVectors(d.grip, d.W).applyQuaternion(this.q[i]).add(this.p[i]); }
  fill() { // the matrices the shaders and the cloth read; a build thickens a bone about its own length
    const e = this.mats, S = new THREE.Matrix4(); this.skel.boneMatrices ||= new Float32Array(this.n * 16);
    for (let i = 0; i < this.n; i++) {
      const [sx, sl] = this.scale[i], m = this.m[i].makeRotationFromQuaternion(this.q[i]);
      if (sx !== 1 || sl !== 1) { const a = _c.subVectors(this.tail[i], this.head[i]).normalize(), k = sl - sx; S.set(sx + k * a.x * a.x, k * a.x * a.y, k * a.x * a.z, 0, k * a.x * a.y, sx + k * a.y * a.y, k * a.y * a.z, 0, k * a.x * a.z, k * a.y * a.z, sx + k * a.z * a.z, 0, 0, 0, 0, 1); m.multiply(S); }
      const h = this.head[i], E = m.elements, p = this.p[i]; E[12] = p.x - (E[0] * h.x + E[4] * h.y + E[8] * h.z); E[13] = p.y - (E[1] * h.x + E[5] * h.y + E[9] * h.z); E[14] = p.z - (E[2] * h.x + E[6] * h.y + E[10] * h.z);
      m.toArray(this.skel.boneMatrices, i * 16);
    }
    if (this.skel.boneTexture) this.skel.boneTexture.needsUpdate = true;
  }
  skin(rest, si, sw, out, n) { // the same skinning on the CPU, for what the cloth is pinned to
    const B = this.skel.boneMatrices;
    for (let i = 0, a = 0, b = 0; i < n; i++, a += 3, b += 4) { const x = rest[a], y = rest[a + 1], z = rest[a + 2]; let X = 0, Y = 0, Z = 0; for (let k = 0; k < 4; k++) { const w = sw[b + k] / 255; if (!w) continue; const m = si[b + k] * 16; X += w * (B[m] * x + B[m + 4] * y + B[m + 8] * z + B[m + 12]); Y += w * (B[m + 1] * x + B[m + 5] * y + B[m + 9] * z + B[m + 13]); Z += w * (B[m + 2] * x + B[m + 6] * y + B[m + 10] * z + B[m + 14]); } out[a] = X; out[a + 1] = Y; out[a + 2] = Z; }
  }
}
export function skinned(geo, mat, rig) { const m = new THREE.SkinnedMesh(geo, mat); m.bindMode = 'detached'; m.bind(rig.skel, new THREE.Matrix4()); m.frustumCulled = false; m.castShadow = m.receiveShadow = true; return m; }
