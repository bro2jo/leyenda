// Cloth that hangs, swings and settles: a grid of points held at its pinned edge by the body, falling by small steps
// (extended position-based dynamics), kept off him by a few simple shapes that ride his bones.
import * as THREE from 'three';
import {positions} from './load.js';
const TORSO = [ // measured off him: bone, height from and to (rest pose), then half width and half depth at each end, and how far forward the middle lies
  ['root', .87, 1.04, .165, .115, .150, .108, .017, .030], ['spine04', 1.04, 1.18, .150, .108, .140, .098, .030, .040], ['spine02', 1.18, 1.32, .140, .098, .172, .116, .040, .034], ['spine01', 1.32, 1.46, .172, .116, .168, .085, .034, .007], ['spine01', 1.46, 1.53, .168, .085, .080, .066, .007, .020], ['neck01', 1.52, 1.62, .066, .066, .060, .062, .020, .030]];
export class Body { // what cloth may not pass through
  constructor(rig) { this.rig = rig; this.ell = TORSO.map(t => ({b: rig.idx[t[0]], y0: t[1], y1: t[2], a: t.slice(3)})); this.cap = []; this.boxes = []; this.t = 0; this.arms = 0;
    for (const s of ['L', 'R']) for (const [a, b, r0, r1, k] of [['upperarm01', 'lowerarm01', .064, .048, 'arm'], ['lowerarm01', 'wrist', .046, .034, 'arm'], ['wrist', 'finger3-3', .052, .040, 'hand'], ['upperleg01', 'lowerleg01', .106, .072, 'leg'], ['lowerleg01', 'foot', .080, .050, 'leg'], ['foot', 'toe', .050, .040, 'foot'], ['clavicle', 'upperarm01', .056, .072, 'arm']]) this.cap.push({a: rig.idx[a + '.' + s], b: rig.idx[b + '.' + s], r0, r1, k});
    const at = b => rig.idx[b]; this.cap.push({a: at('upperleg01.L'), b: at('lowerleg01.L'), a2: at('upperleg01.R'), b2: at('lowerleg01.R'), r0: .100, r1: .070, k: 'between'}); // a skirt hangs across the legs, not into the gap
    this.H = new Float32Array(this.cap.length * 8); this.E = this.ell.map(() => new Float32Array(16)); }
  update(thick) {
    const R = this.rig, H = this.H; this.cap.forEach((c, i) => { if (c.k === 'between') { const p = R.p[c.a], q = R.p[c.b], u = R.p[c.a2], w = R.p[c.b2], gap = Math.hypot(q.x - w.x, q.y - w.y, q.z - w.z), k = Math.max(0, Math.min(1, (.46 - gap) / .14)), t = Math.min(thick + .018, .030), x = (p.x + u.x) / 2, y = (p.y + u.y) / 2, z = (p.z + u.z) / 2; H.set([x, y, z, (q.x + w.x) / 2 - x, (q.y + w.y) / 2 - y, (q.z + w.z) / 2 - z, (c.r0 + t) * k, (c.r1 + t) * k], i * 8); return; } const p = R.p[c.a], q = R.p[c.b], t = c.k === 'hand' ? .004 : c.k === 'foot' ? .012 : c.k === 'leg' ? Math.min(thick + .018, .030) : thick; H.set([p.x, p.y, p.z, q.x - p.x, q.y - p.y, q.z - p.z, c.r0 * R.scale[c.a][0] + t, c.r1 * R.scale[c.a][0] + t], i * 8); });
    this.ell.forEach((e, i) => { const m = R.skel.boneMatrices.subarray(e.b * 16, e.b * 16 + 16); this.E[i].set(m); }); this.thick = thick;
  }
}
export class Cloth {
  constructor(part, mat, rig, body, o = {}) {
    const a = part.a, m = part.meta, n = this.n = m.nv; this.rig = rig; this.body = body; this.o = {drag: .9, bend: .25, wind: 1, gravity: 9.8, ...o};
    this.rest = positions(part); this.si = a.si; this.sw = a.sw; this.pin = a.pin; [this.nr, this.nt, this.closed] = m.grid; this.x = new Float32Array(n * 3); this.px = new Float32Array(n * 3); this.v = new Float32Array(n * 3); this.tg = new Float32Array(n * 3); this.tp = new Float32Array(n * 3); this.w = new Float32Array(n);
    for (let i = 0; i < n; i++) this.w[i] = a.pin[i] > 250 ? 0 : 1; this.links(a);
    // what is drawn is a finer grid: every other point lies on a smooth curve between the ones that are simulated
    const fr = this.fr = this.nr * 2 - 1, ft = this.ft = this.closed ? this.nt * 2 : this.nt * 2 - 1, fn = fr * ft; this.fx = new Float32Array(fn * 3); this.nx = new Float32Array(fn * 3); const rx = new Float32Array(fn * 3); this.finer(this.rest, rx, 3);
    const lift = (src, k) => { const f = new Float32Array(n * k); for (let i = 0; i < n * k; i++) f[i] = src[i]; const o = new Float32Array(fn * k); this.finer(f, o, k); const u = new Uint8Array(fn * k); for (let i = 0; i < fn * k; i++) u[i] = Math.max(0, Math.min(255, o[i] + .5)); return u; };
    const I = [], out = this.flip(a.i), T = this.closed ? ft : ft - 1; for (let r = 0; r < fr - 1; r++) for (let c = 0; c < T; c++) { const p = r * ft + c, q = r * ft + (c + 1) % ft, u = p + ft, w = q + ft; if (out) I.push(p, q, w, p, w, u); else I.push(p, w, q, p, u, w); } this.idx = fn > 65535 ? new Uint32Array(I) : new Uint16Array(I);
    const g = this.geo = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(this.fx, 3).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('normal', new THREE.BufferAttribute(this.nx, 3).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('restp', new THREE.BufferAttribute(rx, 3));
    const g0 = new THREE.BufferGeometry(); g0.setAttribute('position', new THREE.BufferAttribute(rx, 3)); g0.setIndex(new THREE.BufferAttribute(this.idx, 1)); g0.computeVertexNormals(); g.setAttribute('restn', g0.getAttribute('normal'));
    g.setAttribute('ao', new THREE.BufferAttribute(new Uint8Array(fn).fill(255), 1, true)); g.setAttribute('tone', new THREE.BufferAttribute(lift(a.col, 3), 3, true)); g.setAttribute('mid', new THREE.BufferAttribute(new Float32Array(fn).fill(a.mid[0]), 1)); g.setIndex(new THREE.BufferAttribute(this.idx, 1));
    this.mesh = new THREE.Mesh(g, mat); this.mesh.frustumCulled = false; this.mesh.castShadow = this.mesh.receiveShadow = true; this.t = Math.random() * 9; this.calm = 0;
  }
  flip(i) { const nt = this.nt; const a = i[0], b = i[1], c = i[2], R = k => Math.floor(k / nt), C = k => k % nt; const s = (C(b) - C(a)) * (R(c) - R(a)) - (C(c) - C(a)) * (R(b) - R(a)); return s > 0; } // which way round the maker wound it
  finer(s, o, k) {
    const {nr, nt, closed, fr, ft} = this, W = c => closed ? (c + nt) % nt : c < 0 ? 0 : c >= nt ? nt - 1 : c;
    for (let r = 0; r < nr; r++) for (let c = 0; c < nt; c++) { const q = (r * 2 * ft + c * 2) * k, a = (r * nt + c) * k; for (let i = 0; i < k; i++) o[q + i] = s[a + i]; if (closed || c < nt - 1) { const m = (r * nt + W(c - 1)) * k, n = (r * nt + W(c + 1)) * k, p = (r * nt + W(c + 2)) * k; for (let i = 0; i < k; i++) o[q + k + i] = (9 * (s[a + i] + s[n + i]) - s[m + i] - s[p + i]) * .0625; } }
    for (let r = 1; r < fr; r += 2) { const a = (r - 1) * ft * k, b = (r + 1) * ft * k, m = Math.max(0, r - 3) * ft * k, p = Math.min(fr - 1, r + 3) * ft * k, q = r * ft * k; for (let i = 0; i < ft * k; i++) o[q + i] = (9 * (o[a + i] + o[b + i]) - o[m + i] - o[p + i]) * .0625; }
  }
  links(a) { // threads: along the rows, down the columns, across the squares, and every second one for stiffness
    const {nr, nt, closed} = this, I = [], L = [], K = [], id = (r, c) => r * nt + (closed ? (c + nt) % nt : c), lh = a.lh, lv = a.lv, H = (r, c) => lh[id(r, c)] * 1e-5, Vv = (r, c) => lv[id(r, c)] * 1e-5, add = (i, j, l, k) => { I.push(i, j); L.push(l); K.push(k); };
    for (let r = 0; r < nr; r++) for (let c = 0; c < nt; c++) {
      const h = closed || c < nt - 1, v = r < nr - 1; if (v) add(id(r, c), id(r + 1, c), Vv(r, c), 1); if (h) add(id(r, c), id(r, c + 1), H(r, c), .95);
      if (h && v) { const d = Math.hypot((H(r, c) + H(r + 1, c)) / 2, (Vv(r, c) + Vv(r, c + 1)) / 2); add(id(r, c), id(r + 1, c + 1), d, .28); add(id(r, c + 1), id(r + 1, c), d, .28); }
      if (r < nr - 2) add(id(r, c), id(r + 2, c), Vv(r, c) + Vv(r + 1, c), this.o.bend); if (closed || c < nt - 2) add(id(r, c), id(r, c + 2), (H(r, c) + H(r, c + 1)) * .985, this.o.bend);
    }
    this.I = new Uint16Array(I); this.L = new Float32Array(L); this.K = new Float32Array(K);
    this.root = new Int32Array(this.n).fill(-1); this.reach = new Float32Array(this.n); for (let c = 0; c < nt; c++) { let top = -1, d = 0; for (let r = 0; r < nr; r++) { const i = id(r, c); if (!this.w[i]) { top = i; d = 0; } else if (top >= 0) { this.root[i] = top; this.reach[i] = d * 1.015; } if (r < nr - 1) d += Vv(r, c); } }
  }
  targets() { this.tp.set(this.tg); this.rig.skin(this.rest, this.si, this.sw, this.tg, this.n); }
  reset() { this.rig.skin(this.rest, this.si, this.sw, this.tg, this.n); this.tp.set(this.tg); this.x.set(this.tg); this.px.set(this.tg); this.v.fill(0); }
  step(dt, sub, wind) {
    const {x, px, v, w, n, tg, tp, I, L, K, root, reach, rest} = this, o = this.o, h = dt / sub, B = this.body, g = -o.gravity * h; this.targets(); this.t += dt; const damp = Math.pow(o.drag, h * 60 / 1), nl = L.length;
    for (let s = 1; s <= sub; s++) {
      const k = s / sub;
      for (let i = 0, j = 0; i < n; i++, j += 3) {
        if (!w[i]) { x[j] = tp[j] + (tg[j] - tp[j]) * k; x[j + 1] = tp[j + 1] + (tg[j + 1] - tp[j + 1]) * k; x[j + 2] = tp[j + 2] + (tg[j + 2] - tp[j + 2]) * k; continue; }
        const f = wind ? wind * o.wind * h * (1 + Math.sin(this.t * 1.7 + rest[j] * 5 + rest[j + 1] * 3) * .8 + Math.sin(this.t * 4.1 + rest[j] * 11) * .4) : 0;
        v[j] = v[j] * damp + f * .8; v[j + 1] = v[j + 1] * damp + g; v[j + 2] = v[j + 2] * damp - f * .45; px[j] = x[j]; px[j + 1] = x[j + 1]; px[j + 2] = x[j + 2]; x[j] += v[j] * h; x[j + 1] += v[j + 1] * h; x[j + 2] += v[j + 2] * h;
      }
      for (let e = 0, c = 0; e < nl; e++, c += 2) {
        const a = I[c], b = I[c + 1], wa = w[a], wb = w[b], W = wa + wb; if (!W) continue; const p = a * 3, q = b * 3, dx = x[q] - x[p], dy = x[q + 1] - x[p + 1], dz = x[q + 2] - x[p + 2], d = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-6; let kk = K[e]; if (kk < .9 && kk === o.bend && d > L[e]) continue; const t = (d - L[e]) / d / W * kk, A = t * wa, C = t * wb; x[p] += dx * A; x[p + 1] += dy * A; x[p + 2] += dz * A; x[q] -= dx * C; x[q + 1] -= dy * C; x[q + 2] -= dz * C;
      }
      for (let i = 0; i < n; i++) { const r = root[i]; if (r < 0) continue; const p = i * 3, q = r * 3, dx = x[p] - x[q], dy = x[p + 1] - x[q + 1], dz = x[p + 2] - x[q + 2], d2 = dx * dx + dy * dy + dz * dz, R = reach[i]; if (d2 > R * R) { const t = R / Math.sqrt(d2); x[p] = x[q] + dx * t; x[p + 1] = x[q + 1] + dy * t; x[p + 2] = x[q + 2] + dz * t; } }
      if (s % 2 === 0 || sub < 4) this.collide(); const ih = 1 / h; for (let j = 0; j < n * 3; j++) v[j] = (x[j] - px[j]) * ih;
    }
  }
  collide() {
    const {x, px, w, n} = this, B = this.body, H = B.H, nc = H.length / 8, E = B.E, th = B.thick, skip = this.o.skip || 0, cs = Math.cos(B.turn || 0), sn = Math.sin(B.turn || 0);
    for (let i = 0, j = 0; i < n; i++, j += 3) {
      if (!w[i]) continue; let X = x[j], Y = x[j + 1], Z = x[j + 2], hit = 0;
      for (let k = 0; k < E.length; k++) { const m = E[k], e = B.ell[k], dx = X - m[12], dy = Y - m[13], dz = Z - m[14], ly = m[4] * dx + m[5] * dy + m[6] * dz; if (ly < e.y0 || ly > e.y1) continue; const lx = m[0] * dx + m[1] * dy + m[2] * dz, lz = m[8] * dx + m[9] * dy + m[10] * dz - (e.a[4] + (e.a[5] - e.a[4]) * (ly - e.y0) / (e.y1 - e.y0)), t = (ly - e.y0) / (e.y1 - e.y0), rx = e.a[0] + (e.a[2] - e.a[0]) * t + th, rz = e.a[1] + (e.a[3] - e.a[1]) * t + th, d = Math.sqrt(lx * lx / (rx * rx) + lz * lz / (rz * rz)); if (d >= 1 || d < 1e-4) continue; const f = 1 / d - 1, qx = lx * f, qz = lz * f; X += m[0] * qx + m[8] * qz; Y += m[1] * qx + m[9] * qz; Z += m[2] * qx + m[10] * qz; hit = 1; }
      for (let k = 0, c = 0; k < nc; k++, c += 8) { if (skip && skip(B.cap[k].k)) continue; const ax = H[c], ay = H[c + 1], az = H[c + 2], bx = H[c + 3], by = H[c + 4], bz = H[c + 5], dx = X - ax, dy = Y - ay, dz = Z - az; let t = (dx * bx + dy * by + dz * bz) / (bx * bx + by * by + bz * bz); t = t < 0 ? 0 : t > 1 ? 1 : t; const ex = dx - bx * t, ey = dy - by * t, ez = dz - bz * t, r = H[c + 6] + (H[c + 7] - H[c + 6]) * t, d2 = ex * ex + ey * ey + ez * ez; if (d2 >= r * r || d2 < 1e-9) continue; const f = r / Math.sqrt(d2) - 1; X += ex * f; Y += ey * f; Z += ez * f; hit = 1; }
      for (const b of B.boxes) { const X0 = X, Z0 = Z; X = X0 * cs - Z0 * sn; Z = X0 * sn + Z0 * cs; if (X > b[0] && X < b[3] && Y > b[1] && Y < b[4] && Z > b[2] && Z < b[5]) { const d = [X - b[0], b[3] - X, b[4] - Y, Z - b[2], b[5] - Z], m = Math.min(...d), k = d.indexOf(m); if (k === 0) X = b[0]; else if (k === 1) X = b[3]; else if (k === 2) Y = b[4]; else if (k === 3) Z = b[2]; else Z = b[5]; hit = 1; const X1 = X, Z1 = Z; X = X1 * cs + Z1 * sn; Z = -X1 * sn + Z1 * cs; } else { X = X0; Z = Z0; } }
      if (Y < .006) { Y = .006; hit = 1; }
      if (hit) { const f = .35; px[j] += (X - px[j]) * f; px[j + 1] += (Y - px[j + 1]) * f; px[j + 2] += (Z - px[j + 2]) * f; x[j] = X; x[j + 1] = Y; x[j + 2] = Z; }
    }
  }
  draw() { // fresh normals, then to the card
    this.finer(this.x, this.fx, 3); const x = this.fx, {nx, idx} = this, n = this.fr * this.ft; nx.fill(0); for (let e = 0; e < idx.length; e += 3) { const a = idx[e] * 3, b = idx[e + 1] * 3, c = idx[e + 2] * 3, ux = x[b] - x[a], uy = x[b + 1] - x[a + 1], uz = x[b + 2] - x[a + 2], vx = x[c] - x[a], vy = x[c + 1] - x[a + 1], vz = x[c + 2] - x[a + 2], X = uy * vz - uz * vy, Y = uz * vx - ux * vz, Z = ux * vy - uy * vx; nx[a] += X; nx[a + 1] += Y; nx[a + 2] += Z; nx[b] += X; nx[b + 1] += Y; nx[b + 2] += Z; nx[c] += X; nx[c + 1] += Y; nx[c + 2] += Z; }
    for (let j = 0; j < n * 3; j += 3) { const l = Math.hypot(nx[j], nx[j + 1], nx[j + 2]) || 1; nx[j] /= l; nx[j + 1] /= l; nx[j + 2] /= l; }
    this.geo.attributes.position.needsUpdate = true; this.geo.attributes.normal.needsUpdate = true;
  }
}
