// A pose fills in only what differs from standing at ease. Hands are given by where the grip is (metres), which way the
// fingers run and which way the palm faces; feet by the ankle. x is his left, z is forward.
const HAND = {L: {to: [.268, .795, .055], pole: [.35, .1, -1], fingers: [.02, -1, .12], palm: [-1, -.08, -.18], grip: 'loose'}, R: {to: [-.268, .795, .055], pole: [-.35, .1, -1], fingers: [-.02, -1, .12], palm: [1, -.08, -.18], grip: 'loose'}};
const FOOT = {L: {to: [.135, .0735, -.01], pole: [.22, 0, 1], yaw: 14}, R: {to: [-.135, .0735, -.01], pole: [-.22, 0, 1], yaw: -14}};
export function fill(p = {}) {
  const h = s => ({...HAND[s], ...(p['hand' + s] || {})}), f = s => ({...FOOT[s], ...(p['foot' + s] || {})});
  return {root: [0, -.012, 0, 0, 0, 0, ...[]].map((d, i) => p.root && p.root[i] !== undefined ? p.root[i] : d), spine: p.spine || [1, 0, 0], neck: p.neck || [0, 0, 0], clavL: p.clavL || [-7, 1], clavR: p.clavR || [-7, 1], handL: h('L'), handR: h('R'), footL: f('L'), footR: f('R'), sway: p.sway ?? 1, scene: p.scene, held: p.held, ash: p.ash, rae: p.rae};
}
const mix = (a, b, t) => Array.isArray(a) ? a.map((v, i) => mix(v, (b || a)[i] ?? v, t)) : typeof a === 'number' ? a + ((b ?? a) - a) * t : t < .5 ? a : b;
export function blend(a, b, t) { // from one pose to the next
  const o = {}; for (const k of ['root', 'spine', 'neck', 'clavL', 'clavR']) o[k] = mix(a[k], b[k], t);
  for (const k of ['handL', 'handR']) { const A = a[k], B = b[k], same = A.in === B.in; o[k] = same ? {in: B.in, wrist: B.wrist, to: mix(A.to, B.to, t), pole: mix(A.pole, B.pole, t), fingers: mix(A.fingers, B.fingers, t), palm: mix(A.palm, B.palm, t), grip: grip(A.grip, B.grip, t), spread: mix(A.spread ?? 1, B.spread ?? 1, t)} : (t < .5 ? A : B); }
  for (const k of ['footL', 'footR']) { const A = a[k], B = b[k]; o[k] = {to: mix(A.to, B.to, t), pole: mix(A.pole, B.pole, t)}; for (const j of ['yaw', 'pitch', 'roll', 'toe']) o[k][j] = mix(A[j] || 0, B[j] || 0, t); }
  o.sway = mix(a.sway, b.sway, t); return o;
}
import {GRIPS} from './rig.js';
const G = g => typeof g === 'string' ? GRIPS[g] : g; const grip = (a, b, t) => mix(G(a), G(b), t);
