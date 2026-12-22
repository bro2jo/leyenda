// The parts: gzipped 'DFG1' files written by engine/figure/sculpt (a JSON header, then quantised arrays).
import * as THREE from 'three';
const KIND = {u1: Uint8Array, i1: Int8Array, u2: Uint16Array, i2: Int16Array, u4: Uint32Array, i4: Int32Array, f4: Float32Array};
const cache = new Map();
export function part(base, v, name) {
  if (!cache.has(name)) {
    cache.set(name, fetch(base + name + '.bin' + (v || '')).then(r => { if (!r.ok) throw new Error(name + ': ' + r.status); return r.arrayBuffer(); })
      .then(b => new Uint8Array(b)[0] === 0x1f ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b)
      .then(parse).catch(e => { cache.delete(name); throw e; }));
  }
  return cache.get(name);
}
function parse(buf) {
  const n = new DataView(buf).getUint32(4, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, n))), a = {};
  for (const k in h.arrays) { const [t, off, len] = h.arrays[k]; a[k] = new KIND[t](buf, 8 + n + off, len); }
  return {meta: h.meta, a};
}
export function positions(p) {
  const {lo, size, nv} = p.meta, q = p.a.p, out = new Float32Array(nv * 3);
  for (let i = 0; i < nv * 3; i++) out[i] = lo[i % 3] + q[i] / 65535 * size[i % 3];
  return out;
}
export function unoct(o, out = new Float32Array(o.length / 2 * 3)) {
  for (let i = 0, j = 0; i < o.length; i += 2, j += 3) {
    let x = o[i] / 127, y = o[i + 1] / 127, z = 1 - Math.abs(x) - Math.abs(y);
    if (z < 0) { const t = x; x = (1 - Math.abs(y)) * (t < 0 ? -1 : 1); y = (1 - Math.abs(t)) * (y < 0 ? -1 : 1); }
    const l = Math.hypot(x, y, z) || 1; out[j] = x / l; out[j + 1] = y / l; out[j + 2] = z / l;
  }
  return out;
}
export function geometry(p) {
  const g = new THREE.BufferGeometry(), a = p.a, A = (n, arr, k, norm) => g.setAttribute(n, new THREE.BufferAttribute(arr, k, norm));
  A('position', positions(p), 3); A('normal', unoct(a.n), 3);
  if (a.uv) A('uv', a.uv, 2, true);
  if (a.si) { A('skinIndex', a.si, 4); A('skinWeight', a.sw, 4, true); }
  if (a.ao) A('ao', a.ao, 1, true);
  if (a.col) A('tone', a.col, 3, true);
  if (a.mid) A('mid', new Float32Array(a.mid), 1);
  if (a.t) A('strand', unoct(a.t), 3);
  g.setIndex(new THREE.BufferAttribute(a.i, 1));
  return g;
}
