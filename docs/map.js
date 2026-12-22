/* THE UNKNEELING — the live map. The country engine/atlas.py sculpted, drawn in WebGL: the land with its own light and
   shadow, moving water that freezes, every tree of the Thornwild, houses with lamps in them, cloud under the House, and
   the road so far, which can be walked again from Harrow Ford with the year turning as it goes.

   Built on the page's still map (an <svg> over a photograph of this very view): it takes over only once its first frame is
   ready, and never without WebGL 2, so a reader without it keeps the still and its links. No library.

   What it reads: #map-data (build_site.py → map_data): the places, the road's legs with their Books' colours, the seasons
   along them, the points of interest (each named only once the eye is near), the atlas and the files' addresses. x is
   east, y is up, z is south, in the map's own units. The country is cut into tiles: only the ones in sight are drawn, and
   the far ones with simpler trees.

   Its parts, in order: small tools · the files · the shaders · the meshes · the light of each hour · the camera · the names
   and the card · the road · the hands on it · the frame. */
(function(){
"use strict";
const view = document.querySelector(".map-view"), blob = document.getElementById("map-data");
if (!view || !blob || !window.WebGL2RenderingContext || !window.DecompressionStream || !window.IntersectionObserver) { return; }
const D = JSON.parse(blob.textContent), A = D.atlas, still = view.querySelector("svg.map");
const calm = () => !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
if (navigator.connection && navigator.connection.saveData) { return; }

/* ------------------------------------------------------------ small tools */
const {sin, cos, tan, min, max, abs, hypot, floor, exp, PI} = Math;
const clamp = (v, a, b) => min(b, max(a, v)), mix = (a, b, t) => a + (b - a) * t, ease = t => t * t * (3 - 2 * t);
const mix3 = (a, b, t) => a.map((v, i) => mix(v, b[i], t));
const norm = v => { const l = hypot(...v) || 1; return v.map(c => c / l); };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const dice = seed => () => (seed = (seed * 48271) % 2147483647) / 2147483647;
const hex = h => [1, 3, 5].map(i => Math.pow(parseInt(h.slice(i, i + 2), 16) / 255, 2.2));
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) { n.className = cls; } if (text) { n.textContent = text; } return n; };
const mul = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) { for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) { s += a[k * 4 + r] * b[c * 4 + k]; } o[c * 4 + r] = s; } } return o; };
const [X0, Z0, X1, Z1] = A.extent, SX = X1 - X0, SZ = Z1 - Z0, TW = SX * 2, TH = SZ * 2;  /* the working pictures: two dots to a unit */

/* ------------------------------------------------------------ the files */
const get = (url, as) => fetch(url).then(r => { if (!r.ok) { throw new Error(url); } return as === "bin" ? r.body : r.blob(); });
const picture = url => get(url).then(b => createImageBitmap(b, {premultiplyAlpha: "none", colorSpaceConversion: "none"}).catch(() => createImageBitmap(b)));
async function country(url){
  const buf = new Uint8Array(await new Response((await get(url, "bin")).pipeThrough(new DecompressionStream("deflate"))).arrayBuffer());
  const dv = new DataView(buf.buffer), w = dv.getUint16(4, true), h = dv.getUint16(6, true), n = dv.getUint16(8, true);
  const lo = dv.getFloat32(10, true), hi = dv.getFloat32(14, true), N = w * h, at = 18;
  const high = new Float32Array(N);
  for (let y = 0, i = 0; y < h; y++) {
    let v = 0;
    for (let x = 0; x < w; x++, i++) {
      const q = buf[at + i] | (buf[at + N + i] << 8);
      v = (v + ((q >>> 1) ^ -(q & 1))) & 65535;
      high[i] = lo + (hi - lo) * v / 65535;
    }
  }
  const t = at + 2 * N, trees = [];
  for (let i = 0; i < n; i++) {
    trees.push({x: X0 + SX * (buf[t + i] | buf[t + n + i] << 8) / 65535, z: Z0 + SZ * (buf[t + 2 * n + i] | buf[t + 3 * n + i] << 8) / 65535,
      kind: buf[t + 4 * n + i], size: buf[t + 5 * n + i] / 128, turn: buf[t + 6 * n + i] / 255 * 2 * PI});
  }
  return {w, h, high, trees};
}

/* ------------------------------------------------------------ the shaders */
const COMMON = `#version 300 es
precision highp float; precision highp sampler2D;
uniform mat4 uVP; uniform vec3 uEye, uSun, uSunC, uSky, uGnd, uFog; uniform float uTime, uCold, uLamp, uExp, uMist;
uniform sampler2D uHigh, uGrain, uShade, uNoise, uGlow; uniform vec4 uExt; uniform float uGrainK;
vec2 toUV(vec2 p){ return (p - uExt.xy) / (uExt.zw - uExt.xy); }
float grain(vec2 uv){ float g = (texture(uGrain, uv).g * 255. - 128.) / 127.; return sign(g) * g * g * uGrainK; }
float tall(vec2 uv){ vec2 t = texture(uHigh, uv).rg; return t.r + t.g; }  /* a round part and what is left of it: a half float alone would show its steps on the snow */
float high(vec2 uv){ return tall(uv) + grain(uv); }
/* the noise at a scale, read twice, turned, so that its repeat never shows */
vec4 nz(vec2 p, float s){ return texture(uNoise, p * s) * .56 + texture(uNoise, mat2(.8, .6, -.6, .8) * p * s * .618 + .37) * .44; }
vec3 lin(vec3 c){ return c * c * (c * .305306 + .682171) + c * .012522878; }
/* the edge of what is drawn: the country goes into mist on every side */
float edge(vec2 p){
  vec2 a = min(p - uExt.xy, uExt.zw - p);
  float n = texture(uNoise, p * .0043 + uTime * .0006).r + .5 * texture(uNoise, p * .013 - uTime * .0009).g;
  return smoothstep(6., 58., min(a.x, a.y) + (n - .75) * 46.);
}
float cloudShade(vec2 p){ float n = texture(uNoise, p * .0021 + uTime * vec2(.0011, .0005)).r * .65 + texture(uNoise, p * .0063 + uTime * vec2(.0016, .0003)).g * .35; return smoothstep(.60, .44, n); }
vec3 mistOn(vec3 c, vec3 p){
  float far = length(p - uEye), n = texture(uNoise, p.xz * .006 + uTime * vec2(.0009, .0004)).r * .6 + texture(uNoise, p.xz * .017 - uTime * .0007).g * .4;
  float low = exp(-max(p.y - 1., 0.) * .34) * smoothstep(.38, .78, n) * uMist;
  vec3 lit = uFog + uSunC * .055;
  c = mix(c, lit, clamp(low, 0., .8));
  return mix(c, lit, .16 * smoothstep(380., 900., far));
}
vec3 finish(vec3 c){
  c *= uExp;
  c = (c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14);
  c = pow(clamp(c, 0., 1.), vec3(1. / 2.2));
  float g = dot(c, vec3(.3, .59, .11));
  return mix(vec3(g), c, 1.08);
}
/* how the snow lies: h the height, up the slope's normal, n a noise. In summer the summits only; the line comes down with the cold */
float snowAt(float h, float up, float n){
  float line = mix(40., -9., smoothstep(0., .82, uCold));
  float s = smoothstep(line - 3., line + 9., h + (n - .5) * 15.);
  return s * smoothstep(mix(.52, .30, smoothstep(18., 44., h)), mix(.76, .58, smoothstep(18., 44., h)), up + (n - .5) * .26);
}
`;
const S = {
  /* a whole-texture pass */
  pass: `#version 300 es
in vec2 aPos; out vec2 uv; void main(){ uv = aPos * .5 + .5; gl_Position = vec4(aPos, 0., 1.); }`,
  /* the lie of the land at the grain's fineness, once: its normal, and how it stands to what is round it */
  normal: COMMON + `in vec2 uv; out vec4 o;
void main(){
  vec2 e = 1. / vec2(textureSize(uGrain, 0)), w = (uExt.zw - uExt.xy) * e;
  float l = high(uv - vec2(e.x, 0.)), r = high(uv + vec2(e.x, 0.)), u = high(uv - vec2(0., e.y)), d = high(uv + vec2(0., e.y)), c = high(uv);
  /* level ground is read over a wider step, so the grain's own rounding never shows as cloth on the snow */
  vec2 q = e * 3., sl = vec2(l - r, u - d) / (2. * w), wideOne = vec2(high(uv - vec2(q.x, 0.)) - high(uv + vec2(q.x, 0.)), high(uv - vec2(0., q.y)) - high(uv + vec2(0., q.y))) / (6. * w)
    + vec2(high(uv + vec2(-q.x, q.y)) - high(uv + q), high(uv + vec2(q.x, -q.y)) - high(uv + q)) / (6. * w) + vec2(high(uv - q) - high(uv + vec2(q.x, -q.y)), high(uv - q) - high(uv + vec2(-q.x, q.y))) / (6. * w);
  wideOne /= 3.; sl = mix(wideOne, sl, smoothstep(.16, .5, length(wideOne)));
  vec3 n = normalize(vec3(sl.x, 1., sl.y));
  float hollow = 0.;
  for (int i = 0; i < 12; i++) { float a = float(i) * .5236, k = i % 2 == 0 ? 1.3 : 4.2; hollow += clamp((high(uv + vec2(cos(a), sin(a)) * k / (uExt.zw - uExt.xy)) - c) / k, -.6, 1.2); }
  o = vec4(sign(n.xz) * sqrt(abs(n.xz)) * .5 + .5, clamp(1. - hollow / 12. * .95, 0., 1.), 1.);
}`,
  /* the sun's sight of every place: r the ground, under the trees; g the height of a treetop or a roof */
  shade: COMMON + `in vec2 uv; out vec4 o; uniform sampler2D uTrees;
void main(){
  vec2 p = mix(uExt.xy, uExt.zw, uv), s = -normalize(uSun.xz) * -1.; float rise = uSun.y / length(uSun.xz), h = high(uv);
  float a = 1., b = 1., n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
  for (int i = 0; i < 72; i++) {
    float t = pow((float(i) + .35 + n * .8) / 72., 1.75) * 150. + .3;
    vec2 q = toUV(p + s * t); if (q.x < 0. || q.y < 0. || q.x > 1. || q.y > 1.) { break; }
    float g = high(q), y = h + t * rise, c = texture(uTrees, q).r * 2.6;
    a = min(a, .5 + (y - g - c * smoothstep(0., 2.5, t)) * 9. / (t + 3.));
    b = min(b, .5 + (y + 2.4 - g) * 9. / (t + 3.));
    if (a < 0. && b < 0.) { break; }
  }
  o = vec4(smoothstep(0., 1., a), smoothstep(0., 1., b), 0., 1.);
}`,
  groundV: COMMON + `in vec3 aPos; out vec3 p; void main(){ p = aPos; gl_Position = uVP * vec4(p, 1.); }`,
  groundF: COMMON + `in vec3 p; out vec4 o; uniform sampler2D uGround, uNormal, uTrees; uniform float uClose;
void main(){
  vec2 uv = toUV(p.xz); float e = edge(p.xz);
  if (e < .004) { discard; }
  vec4 nt = texture(uNormal, uv); vec2 nn = nt.xy * 2. - 1.; vec3 N = vec3(nn.x * abs(nn.x), 0., nn.y * abs(nn.y)); N.y = sqrt(max(.02, 1. - dot(N.xz, N.xz))); N = normalize(N);
  float near = smoothstep(260., 60., length(p - uEye));
  vec4 n1 = nz(p.xz, .017), n2 = nz(p.xz, .083), n3 = nz(p.xz, .41); float close = smoothstep(150., 40., length(p - uEye)); vec4 n4 = vec4(.5); if (uClose > .5) { n4 = nz(p.xz + (n2.rb + n3.br * .3) * 5., .77); }  /* only when the eye is near enough to see it; bent by the coarser noise, so its small tile never lines up */
  vec3 c = lin(texture(uGround, uv).rgb);
  c *= 1. + (n3.g - .5) * .55 * near + (n2.g - .5) * .22 + (n4.g - .5) * .5 * close;
  N = normalize(N + vec3(n3.r - .5, 0., n3.b - .5) * .30 * near + vec3(n4.r - .5, 0., n4.b - .5) * .28 * close + vec3(n2.b - .5, 0., n2.r - .5) * .14);
  vec4 on = texture(uTrees, uv); float wood = on.r, worn = on.g, green = clamp((c.g - max(c.r * .82, c.b)) * 9., 0., 1.);
  /* the year: the green goes to straw, then the snow comes down, thin on the ploughland and the moor, blown off the steep rock */
  float steep = smoothstep(.86, .56, N.y);
  if (steep > .01) {
    vec2 face = vec2((p.x - p.z) * .6 + n2.r * 1.5, p.y * 1.5); vec4 r1 = nz(face, .16), r2 = vec4(.5); if (uClose > .5) { r2 = nz(face, .62); }
    c *= 1. + steep * ((r1.g - .5) * .9 + (r2.g - .5) * .8 * near + .16 * sin(p.y * 3.1 + r1.r * 9.));
    N = normalize(N + steep * (vec3(r1.r - .5, r1.b - .5, r1.b - .5) * .7 + vec3(r2.r - .5, r2.b - .5, r2.g - .5) * .6 * near));
  }
  float g = dot(c, vec3(.3, .59, .11));
  c = mix(c, g * vec3(1.10, .98, .78) * .86, smoothstep(.1, .55, uCold) * .88 * green);
  float n = n1.r * .55 + n2.r * .3 + n3.g * .15, snow = snowAt(p.y, N.y, n);
  float thin = smoothstep(.06, .21, g) * .66 + .34, low = smoothstep(16., 5., p.y);
  snow *= mix(1., clamp(thin * (.46 + 1.1 * smoothstep(.38, .60, n)), 0., 1.) * .93, low) * (1. - .62 * wood);
  snow *= 1. - .80 * worn * (.72 + .56 * n3.g);
  snow *= smoothstep(-.05, .25, p.y);
  vec3 white = vec3(.64, .69, .78) * (.84 + .32 * n2.g) * mix(1., .86 + .28 * smoothstep(.04, .16, g), low);
  c = mix(c, white, snow);
  c *= mix(1., .42, clamp(wood * 1.1, 0., 1.) * (1. - .35 * snow));
  float sh = texture(uShade, uv).r * mix(1., .52, cloudShade(p.xz)), l = max(dot(N, uSun), 0.);
  l = mix(l, l * .8 + .16, snow * .6);
  vec3 sky = mix(uGnd, uSky, N.y * .5 + .5) * mix(nt.z * nt.z, 1., .18);
  vec3 col = c * (uSunC * l * sh + sky);
  vec3 V = normalize(uEye - p), H = normalize(V + uSun);
  col += uSunC * sh * snow * (pow(max(dot(N, H), 0.), 36.) * .10 + step(.985, n3.b) * pow(max(dot(N, H), 0.), 8.) * .5 * near);
  col += c * texture(uGlow, uv).rgb * 2.3 * uLamp * (.4 + .6 * N.y) * nt.z;
  col = mistOn(col, p);
  o = vec4(finish(mix(uFog, col, e)), 1.);
}`,
  /* water: aFlow is the way it runs, aAt.x how far down its course, aAt.y its kind (0 the sea, 1 a river, 2 standing water) */
  waterV: COMMON + `in vec3 aPos; in vec2 aFlow, aAt; out vec3 p; out vec2 flow, at; void main(){ p = aPos; flow = aFlow; at = aAt; gl_Position = uVP * vec4(p, 1.); }`,
  waterF: COMMON + `in vec3 p; in vec2 flow, at; out vec4 o;
void main(){
  vec2 uv = toUV(p.xz); float e = edge(p.xz), deep = p.y - high(uv);
  if (deep < 0. || e < .004) { discard; }
  bool sea = at.y < .5; float t = uTime;
  vec2 f = sea ? vec2(.55, .25) : flow * 1.5, q = p.xz;
  /* two phases of the same drift, so moving water never smears */
  float a = fract(t * .16), b = fract(t * .16 + .5), w = abs(a - .5) * 2., sc = sea ? .045 : .27, calm = mix(.3, 1., smoothstep(620., 120., length(p - uEye)));  /* far water lies flatter: its glints run together */
  vec4 r1 = texture(uNoise, q * sc - f * a * .3), r2 = texture(uNoise, q * sc + .37 - f * b * .3), rr = mix(r1, r2, w);
  vec4 big = texture(uNoise, q * .012 + vec2(t * .004, t * .0017));
  vec3 N = normalize(vec3((rr.r - .5) * (sea ? .50 : .22) * calm + (sea ? (big.r - .5) * .35 : 0.), 1., (rr.b - .5) * (sea ? .50 : .22) * calm + (sea ? (big.b - .5) * .35 : 0.)));
  vec3 V = normalize(uEye - p), H = normalize(V + uSun);
  float sh = texture(uShade, uv).r * mix(1., sea ? .86 : .55, cloudShade(q)), fr = .03 + .97 * pow(1. - max(dot(N, V), 0.), 5.);
  vec3 body = sea ? mix(vec3(.022, .074, .092), vec3(.006, .020, .042), smoothstep(.1, 2.4, deep)) : mix(vec3(.050, .080, .078), vec3(.012, .030, .044), smoothstep(.1, 1., deep));
  vec3 col = body * (uSunC * .35 * mix(.6, 1., sh) + uSky * 2.) * 1.5 + uSky * (fr * 1.3 + .04);
  col += uSunC * sh * pow(max(dot(N, H), 0.), sea ? 110. : 70.) * (sea ? .38 : .30);
  /* the swell breaking along the coast, white water in the narrows */
  float foam = 0.;
  if (sea) { float s = sin(deep * 7.5 + t * .9 + big.g * 9.); foam = smoothstep(.62, 1., s * .5 + .5 + (rr.g - .5) * .5) * smoothstep(1.15, .1, deep) * .75 + smoothstep(.13, .02, deep) * .6; }
  else if (at.y < 1.5) { foam = smoothstep(.62, .92, rr.g) * .10 + smoothstep(.09, .01, deep) * .20; }
  col = mix(col, vec3(.72, .78, .82) * (uSunC * sh * .75 + uSky), clamp(foam, 0., 1.));
  float alpha = sea ? 1. - exp(-deep * 2.6) : 1. - exp(-deep * 7.);
  alpha = max(alpha, foam);
  /* the ice: bank to bank in deep winter, old snow on it, dark where the wind has swept it */
  float ice = sea ? 0. : smoothstep(.66, .92, uCold + (texture(uNoise, q * .05).r - .5) * .16);
  if (ice > 0.) {
    vec4 k = nz(q, .075), k2 = nz(q, .29);
    float crack = smoothstep(.012, .0, abs(k.g - .5)) + .5 * smoothstep(.010, .0, abs(k2.r - .5)), drift = smoothstep(.53, .68, k.r * .7 + k2.g * .3);
    vec3 ic = mix(vec3(.040, .105, .165), vec3(.12, .22, .30), k2.b * .6 + k.b * .4) + crack * .20;
    ic = mix(ic, vec3(.62, .69, .78), drift * .6);
    vec3 il = ic * (uSunC * max(uSun.y, 0.) * sh + uSky) + uSky * .10 + uSunC * sh * pow(max(dot(normalize(N + vec3(0., 2.5, 0.)), H), 0.), 60.) * .5 * (1. - drift);
    col = mix(col, il, ice); alpha = mix(alpha, smoothstep(-.02, .06, deep), ice);
  }
  col += texture(uGlow, uv).rgb * uLamp * .55;
  col = mistOn(col, p);
  o = vec4(finish(mix(uFog, col, e)), alpha * smoothstep(.0, .3, e));
}`,
  /* trees: one mesh a kind, an instance a tree. iAt: where; iHow: size, turn, a die */
  treeV: COMMON + `in vec3 aPos, aNor; in vec3 iAt, iHow; uniform float uKind, uBare; out vec3 p, nor; out float up, die, sh;
void main(){
  float c = cos(iHow.y), s = sin(iHow.y); mat3 R = mat3(c, 0., -s, 0., 1., 0., s, 0., c);
  float leaf = uKind > .5 && uKind < 1.5 ? smoothstep(.60, .46, uCold + (iHow.z - .5) * .1) : 1.; if (uBare > .5) { leaf = smoothstep(.46, .60, uCold + (iHow.z - .5) * .1); }
  vec3 q = leaf * R * (aPos * vec3(1., uKind > 3.5 && uKind < 4.5 ? 1. : .86 + iHow.z * .34, 1.)) * iHow.x; nor = R * aNor; up = aPos.y; die = iHow.z;
  if (uKind < 3.5 || uKind > 4.5) q.xz += vec2(sin(uTime * 1.1 + iAt.x * .35 + iAt.z * .2), cos(uTime * .9 + iAt.x * .2)) * .022 * aPos.y * aPos.y * iHow.x;
  p = iAt + q; sh = texture(uShade, toUV(iAt.xz)).g; gl_Position = uVP * vec4(p, 1.);
}`,
  treeF: COMMON + `in vec3 p, nor; in float up, die, sh; out vec4 o; uniform float uKind;
void main(){
  float e = edge(p.xz); if (e < .02) { discard; }
  vec3 N = normalize(nor); vec4 n = texture(uNoise, p.xz * .19 + p.y * .13);
  vec3 c = uKind < .5 ? mix(vec3(.007, .012, .011), vec3(.020, .031, .022), die) : uKind < 1.5 ? mix(vec3(.048, .070, .022), vec3(.088, .092, .032), die) : uKind < 2.5 ? vec3(.030, .033, .018) : uKind < 3.5 ? vec3(.055, .046, .040)
    : uKind < 4.5 ? mix(vec3(.085, .082, .078), vec3(.17, .16, .15), n.b) : mix(vec3(.13, .10, .050), vec3(.24, .19, .10), clamp(up * .6, 0., 1.));
  if (uKind > .5 && uKind < 2.5) { c = mix(c, mix(vec3(.17, .085, .025), vec3(.12, .10, .03), die), smoothstep(.12, .3, uCold) * smoothstep(.62, .42, uCold)); c = mix(c, vec3(.050, .040, .034), smoothstep(.42, .62, uCold)); }
  c *= .72 + .56 * n.g;
  float snow = smoothstep(.40, .85, uCold + (n.r - .5) * .3 + p.y * .012) * smoothstep(.40, .92, N.y + (n.g - .5) * .7 + (die - .5) * .5) * (uKind > 4.5 ? .75 * smoothstep(.7, 1.5, up) : uKind > 3.5 ? .85 : uKind > 2.5 ? .3 : uKind < .5 ? .34 : uKind < 1.5 ? .42 : .30);
  c = mix(c, vec3(.70, .76, .85), snow);
  float dark = uKind > 3.5 ? 1. : mix(.38, 1., smoothstep(-.1, 1.5, up)), l = max(dot(N, uSun) * .72 + .28, 0.);
  vec3 col = c * (uSunC * (uKind < .5 ? .55 : .9) * l * sh * mix(1., .55, cloudShade(p.xz)) * dark + mix(uGnd, uSky, N.y * .5 + .5) * dark * 1.1);
  col += (c + .02) * texture(uGlow, toUV(p.xz)).rgb * 2.6 * uLamp * dark;
  col = mistOn(col, p);
  o = vec4(finish(mix(uFog, col, e)), 1.);
}`,
  /* what people built. aCol.a: a lit window */
  hallV: COMMON + `in vec3 aPos, aNor; in vec4 aCol; out vec3 p, nor; out vec4 col; void main(){ p = aPos; nor = aNor; col = aCol; gl_Position = uVP * vec4(p, 1.); }`,
  hallF: COMMON + `in vec3 p, nor; in vec4 col; out vec4 o;
void main(){
  vec3 N = normalize(nor); vec2 uv = toUV(p.xz); vec4 n = texture(uNoise, vec2(p.x + p.z, p.y + p.z * .3) * .4);
  vec3 c = col.rgb * (.82 + .36 * n.g);
  float snow = smoothstep(.34, .72, uCold + p.y * .012) * smoothstep(.35, .7, N.y + (n.r - .5) * .35) * step(col.a, .2);
  c = mix(c, vec3(.74, .79, .87), snow * .94);
  float sh = texture(uShade, uv).g, foot = smoothstep(-.1, 1.1, p.y - high(uv)) * .45 + .55;
  vec3 r = c * (uSunC * max(dot(N, uSun), 0.) * sh + mix(uGnd, uSky, N.y * .5 + .5) * foot * 1.15);
  r += c * texture(uGlow, uv).rgb * 1.6 * uLamp;
  r += step(.5, col.a) * vec3(2.3, 1.02, .30) * (.16 + 1.5 * uLamp) * (.9 + .1 * sin(uTime * 3. + p.x * 9.));
  o = vec4(finish(mistOn(r, p)), 1.);
}`,
  /* the road so far: a ribbon the same width on the screen however near. aAt: how far along all the legs (0 to 1), units along, side */
  roadV: COMMON + `in vec3 aPos, aNext, aAt; in vec4 aTint; uniform vec2 uPx; uniform float uWide; out vec3 at; out vec4 tint; out float e;
void main(){
  vec4 a = uVP * vec4(aPos, 1.), b = uVP * vec4(aNext, 1.); vec2 d = normalize((b.xy / b.w - a.xy / a.w) * uPx + 1e-6);
  a.xy += vec2(-d.y, d.x) * aAt.z * uWide * mix(.72, 1., aTint.a) / uPx * 2. * a.w; a.z -= .0009 * a.w; at = aAt; tint = aTint; e = edge(aPos.xz); gl_Position = a;
}`,
  roadF: COMMON + `in vec3 at; in vec4 tint; in float e; out vec4 o; uniform float uSeen, uDim, uGone, uDash;
void main(){
  if (at.x > uGone) { discard; }
  float s = abs(at.z), body = smoothstep(.62, .42, s), halo = pow(1. - s, 2.);
  float d = abs(fract(at.y / uDash - uTime * .35 * tint.a) - .5) * 2., dash = smoothstep(.30, .38, d);
  float on = step(at.x, uSeen), a = body * dash * mix(.62, 1., tint.a);
  vec3 c = mix(vec3(.02), tint.rgb * (1. + .8 * tint.a * smoothstep(.02, .0, abs(at.x - uSeen))), max(a, .0001) / max(a, halo * .55 + .0001));
  c = pow(clamp(c * 1.25, 0., 1.), vec3(1. / 2.2));
  float A = max(a, halo * .5) * mix(.16, 1., on) * uDim * e;
  o = vec4(c, A);
}`,
  /* lamps, smoke and cloud: soft discs that face the eye. iAt: where and how wide; iHow: colour, and what it is (0 light, 1 smoke) */
  puffV: COMMON + `in vec2 aPos; in vec4 iAt, iHow; uniform vec3 uRight, uUp; out vec2 q; out vec4 how; out vec3 p;
void main(){
  vec4 a = iAt; float grow = 1., fade = 1.;
  if (iHow.a > .5) { float t = fract(uTime * .045 + iHow.g); a.xyz += vec3(t * 5. + sin(t * 7. + iHow.g * 20.) * .4, t * 7., -t * 1.6); grow = .35 + t * 1.9; fade = smoothstep(0., .12, t) * (1. - t); }
  q = aPos; how = vec4(iHow.rgb, iHow.a > .5 ? fade : -1.); p = a.xyz + (uRight * aPos.x + uUp * aPos.y) * a.w * grow; gl_Position = uVP * vec4(p, 1.); gl_Position.z -= (iHow.a > .5 ? .0006 : .004) * gl_Position.w;
}`,
  puffF: COMMON + `in vec2 q; in vec4 how; in vec3 p; out vec4 o;
void main(){
  float r = length(q); if (r > 1.) { discard; }
  if (how.a < 0.) { float g = pow(1. - r, 2.6) + .7 * pow(1. - r, 14.); o = vec4(how.rgb * g * uLamp * (.93 + .07 * sin(uTime * 5. + how.r * 40. + p.x)), 0.); return; }
  float n = texture(uNoise, q * .16 + how.g).r, a = smoothstep(1., .1, r + (n - .5) * 1.1) * how.a * .34;
  vec3 c = finish(vec3(.55) * (uSunC * .45 + uSky * 1.2)); o = vec4(c * a, a);
}`,
  /* the cloud the House stands over: thin sheets, torn by noise, that thicken away from the rock */
  cloudV: COMMON + `in vec3 aPos; out vec3 p; void main(){ p = aPos; gl_Position = uVP * vec4(p, 1.); }`,
  cloudF: COMMON + `in vec3 p; out vec4 o; uniform float uThick;
void main(){
  vec2 q = p.xz; float t = uTime;
  float n = texture(uNoise, q * .0052 + vec2(t * .0016, p.y * .02)).r * .46 + texture(uNoise, mat2(.8, .6, -.6, .8) * q * .013 + vec2(t * .0024, -p.y * .03)).g * .27 + texture(uNoise, mat2(.6, .8, -.8, .6) * q * .037 + vec2(t * .004, p.y * .06)).r * .17 + texture(uNoise, q * .11 + vec2(t * .006, p.y * .1)).b * .10;
  float where = smoothstep(108., 82., q.y + (n - .5) * 40.) * smoothstep(50., 110., q.x) * smoothstep(262., 205., q.x) * smoothstep(-38., -10., q.y) * edge(q);
  float gap = p.y - tall(toUV(q)), open = smoothstep(13., 30., length((q - vec2(173., 92.)) * vec2(1., .62)));
  float a = smoothstep(.47, .66, n) * where * smoothstep(0., 5.5, gap) * uThick * mix(.12, 1., open);
  if (a < .01) { discard; }
  float lift = smoothstep(.45, .75, n);
  vec3 c = vec3(.80, .84, .90) * (uSunC * (.30 + .5 * lift) + uSky * 1.05);
  o = vec4(finish(c), 1.) * a;
}`,
  flakeV: COMMON + `in vec3 aPos; uniform vec3 uAt; uniform float uSpan, uDot; out float f;
void main(){
  vec3 q = aPos * uSpan; q.y -= uTime * (1.7 + aPos.x * 1.2) * uSpan * .02; q.x += uTime * uSpan * .012 + sin(uTime * .7 + aPos.z * 40.) * uSpan * .006;
  q = mod(q - uAt, uSpan) - uSpan * .5 + uAt; gl_Position = uVP * vec4(q, 1.);
  vec3 d = abs(q - uAt) / (uSpan * .5); f = (1. - smoothstep(.7, 1., max(d.x, max(d.y, d.z)))) * edge(q.xz); gl_PointSize = uDot * (.6 + aPos.y);
}`,
  flakeF: COMMON + `in float f; out vec4 o; void main(){ float r = length(gl_PointCoord - .5) * 2.; float a = smoothstep(1., .2, r) * f * .55 * smoothstep(.45, .85, uCold); o = vec4(finish(uSunC * .5 + uSky * 1.6 + .05) * a, a); }`
};

/* ------------------------------------------------------------ the frame's furniture (the parts the reader touches) */
const canvas = el("canvas", "map-gl"), stage = el("div", "map-stage"), names = el("div", "map-names");
const gl = canvas.getContext("webgl2", {antialias: true, alpha: false, powerPreference: "high-performance", preserveDrawingBuffer: false});
if (!gl) { return; }
let land = null, ready = false, lost = false;

function program(vs, fs, attribs){
  const p = gl.createProgram();
  [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(([t, src]) => { const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { throw new Error("map shader: " + gl.getShaderInfoLog(s)); } gl.attachShader(p, s); });
  attribs.forEach((a, i) => gl.bindAttribLocation(p, i, a));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { throw new Error("map program: " + gl.getProgramInfoLog(p)); }
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const nm = gl.getActiveUniform(p, i).name; u[nm] = gl.getUniformLocation(p, nm); }
  return {p, u};
}
/* a vertex array: parts is [attribute index, size, stride, offset, buffer, divisor], in floats */
function mesh(parts, index){
  const v = gl.createVertexArray(); gl.bindVertexArray(v);
  parts.forEach(([i, size, stride, off, buf, div]) => { gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, size, gl.FLOAT, false, stride * 4, off * 4); if (div) { gl.vertexAttribDivisor(i, div); } });
  if (index) { const b = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, b); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, index, gl.STATIC_DRAW); }
  gl.bindVertexArray(null);
  return v;
}
const buffer = a => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, a instanceof Float32Array ? a : new Float32Array(a), gl.STATIC_DRAW); return b; };
function texture(opt){
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  if (opt.img) { gl.texImage2D(gl.TEXTURE_2D, 0, opt.fmt || gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, opt.img); }
  else { gl.texImage2D(gl.TEXTURE_2D, 0, opt.fmt, opt.w, opt.h, 0, opt.ch, opt.type, opt.data || null); }
  const wrap = opt.tile ? gl.REPEAT : gl.CLAMP_TO_EDGE;
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, opt.mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
  if (opt.mip && !opt.later) { gl.generateMipmap(gl.TEXTURE_2D); }
  const an = opt.mip && gl.getExtension("EXT_texture_filter_anisotropic");
  if (an) { gl.texParameterf(gl.TEXTURE_2D, an.TEXTURE_MAX_ANISOTROPY_EXT, min(8, gl.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT))); }
  return t;
}
/* the height of the ground anywhere, as the GPU reads it (without the grain) */
function ground(x, z){
  const {w, h, high} = land, u = clamp((x - X0) / SX * w - .5, 0, w - 1.001), v = clamp((z - Z0) / SZ * h - .5, 0, h - 1.001), i = floor(u), j = floor(v), a = u - i, b = v - j, k = j * w + i;
  return mix(mix(high[k], high[k + 1], a), mix(high[k + w], high[k + w + 1], a), b);
}

/* ------------------------------------------------------------ the meshes */
/* a noise that repeats: four of them, one a channel, summed from tiled value noise */
function noiseTexture(){
  const N = 256, out = new Uint8Array(N * N * 4);
  for (let c = 0; c < 4; c++) {
    const f = new Float32Array(N * N); let lo = 9, hi = -9;
    for (let o = 0, cells = 4, amp = 1; o < 6; o++, cells *= 2, amp *= .55) {
      const r = dice(91 + c * 977 + o * 131), gx = new Float32Array(cells * cells), gy = new Float32Array(cells * cells); for (let i = 0; i < 9; i++) { r(); }
      gx.forEach((_, i) => { const a = r() * 2 * PI; gx[i] = cos(a); gy[i] = sin(a); });
      for (let y = 0, i = 0; y < N; y++) { for (let x = 0; x < N; x++, i++) {
        const u = (x + .5) / N * cells, v = (y + .5) / N * cells, a = floor(u), b = floor(v), p = u - a, q = v - b, s = p * p * p * (p * (p * 6 - 15) + 10), t = q * q * q * (q * (q * 6 - 15) + 10), a1 = (a + 1) % cells, b1 = (b + 1) % cells;
        const g = (i, j, dx, dy) => { const k = j * cells + i; return gx[k] * dx + gy[k] * dy; };
        f[i] += amp * mix(mix(g(a, b, p, q), g(a1, b, p - 1, q), s), mix(g(a, b1, p, q - 1), g(a1, b1, p - 1, q - 1), s), t);
      } }
    }
    f.forEach(v => { lo = min(lo, v); hi = max(hi, v); });
    f.forEach((v, i) => { out[i * 4 + c] = clamp((v - lo) / (hi - lo), 0, 1) * 255; });
  }
  return texture({fmt: gl.RGBA8, w: N, h: N, ch: gl.RGBA, type: gl.UNSIGNED_BYTE, data: out, tile: true, mip: true});
}
/* the country in tiles, 10 by 8: only those in the frame are drawn, and the far ones with simpler trees */
const TX = 10, TZ = 8, tiles = Array.from({length: TX * TZ}, (_, i) => ({x0: X0 + SX * (i % TX) / TX, x1: X0 + SX * (i % TX + 1) / TX, z0: Z0 + SZ * floor(i / TX) / TZ, z1: Z0 + SZ * (floor(i / TX) + 1) / TZ, top: 0, seen: true, far: true}));
const tileAt = (x, z) => clamp(floor((z - Z0) / SZ * TZ), 0, TZ - 1) * TX + clamp(floor((x - X0) / SX * TX), 0, TX - 1);
function groundMesh(nx, nz){
  const v = new Float32Array((nx + 1) * (nz + 1) * 3), ix = new Uint32Array(nx * nz * 6), parts = []; let o = 0, k = 0;
  for (let j = 0; j <= nz; j++) { for (let i = 0; i <= nx; i++) { const x = X0 + SX * i / nx, z = Z0 + SZ * j / nz; v[o++] = x; v[o++] = ground(x, z); v[o++] = z; } }
  tiles.forEach((t, n) => { const first = k, a = n % TX, b = floor(n / TX);
    for (let j = nz * b / TZ; j < nz * (b + 1) / TZ; j++) { for (let i = nx * a / TX; i < nx * (a + 1) / TX; i++) { const p = j * (nx + 1) + i, q = p + nx + 1; ix[k++] = p; ix[k++] = q; ix[k++] = p + 1; ix[k++] = p + 1; ix[k++] = q; ix[k++] = q + 1; } }
    parts.push([first * 4, k - first]);
    for (let z = t.z0; z <= t.z1; z += 2.5) { for (let x = t.x0; x <= t.x1; x += 2.5) { t.top = max(t.top, ground(x, z)); } } });
  return {v: mesh([[0, 3, 3, 0, buffer(v)]], ix), parts};
}
function sight(){  /* which tiles stand in the frame, and which are far */
  tiles.forEach(t => {
    const out = [0, 0, 0, 0, 0]; for (let i = 0; i < 8; i++) { const x = i & 1 ? t.x1 : t.x0, y = i & 2 ? t.top + 5 : -7, z = i & 4 ? t.z1 : t.z0, w = vp[3] * x + vp[7] * y + vp[11] * z + vp[15], a = vp[0] * x + vp[4] * y + vp[8] * z + vp[12], b = vp[1] * x + vp[5] * y + vp[9] * z + vp[13];
      if (a < -w) { out[0]++; } if (a > w) { out[1]++; } if (b < -w) { out[2]++; } if (b > w) { out[3]++; } if (w < 0) { out[4]++; } }
    t.seen = !out.includes(8); t.far = hypot(clamp(eye[0], t.x0, t.x1) - eye[0], eye[1] - 4, clamp(eye[2], t.z0, t.z1) - eye[2]) > 300; });
}
function waterMesh(){
  const v = [], ix = [], put = (x, y, z, fx, fz, s, k) => { v.push(x, y, z, fx, fz, s, k); return v.length / 7 - 1; };
  const a = put(X0, 0, Z0, 0, 0, 0, 0), b = put(60, 0, Z0, 0, 0, 0, 0), c = put(X0, 0, Z1, 0, 0, 0, 0), d = put(60, 0, Z1, 0, 0, 0, 0);
  ix.push(a, c, b, b, c, d);
  A.waters.forEach(w => { const o = put(w.at[0], w.l, w.at[1], 0, 0, 0, 2); let last = null;
    for (let i = 0; i <= 40; i++) { const t = i / 40 * 2 * PI, k = put(w.at[0] + cos(t) * w.r[0], w.l, w.at[1] + sin(t) * w.r[1], .04, .02, 0, 2); if (last !== null) { ix.push(o, k, last); } last = k; } });
  A.rivers.forEach(r => { let s = 0, last = null;
    r.p.forEach((p, i) => { const q = r.p[min(i + 1, r.p.length - 1)], o = r.p[max(i - 1, 0)], dx = q[0] - o[0], dz = q[1] - o[1], l = hypot(dx, dz) || 1, w = r.w[i] * 1.32 + .12;
      if (i) { s += hypot(p[0] - o[0], p[1] - o[1]); }
      const L = put(p[0] - dz / l * w, r.l[i], p[1] + dx / l * w, dx / l, dz / l, s, 1), R = put(p[0] + dz / l * w, r.l[i], p[1] - dx / l * w, dx / l, dz / l, s, 1);
      if (last) { ix.push(last[0], L, last[1], last[1], L, R); } last = [L, R]; }); });
  const buf = buffer(v);
  return {v: mesh([[0, 3, 7, 0, buf], [1, 2, 7, 3, buf], [2, 2, 7, 5, buf]], new Uint32Array(ix)), n: ix.length};
}
/* what stands on water stands on its level */
function level(x, z){
  let y = ground(x, z);
  A.rivers.forEach(r => { for (let i = 0; i < r.p.length; i++) { if (hypot(r.p[i][0] - x, r.p[i][1] - z) < r.w[i] + .6) { y = max(y, r.l[i]); } } });
  A.waters.forEach(w => { if (hypot((x - w.at[0]) / w.r[0], (z - w.at[1]) / w.r[1]) < 1) { y = max(y, w.l); } });
  return max(y, 0);
}
/* solids: [position, normal, colour, lit] to a vertex */
function solids(){
  const v = [], face = (pts, c, lit) => { const n = norm(cross(pts[1].map((a, i) => a - pts[0][i]), pts[2].map((a, i) => a - pts[0][i])));
    for (let i = 1; i < pts.length - 1; i++) { [pts[0], pts[i], pts[i + 1]].forEach(p => v.push(...p, ...n, ...c, lit || 0)); } };
  /* f: feet at (x, y, z), turned by a */
  const at = (x, y, z, a) => (px, py, pz) => [x + px * cos(a) + pz * sin(a), y + py, z - px * sin(a) + pz * cos(a)];
  const box = (f, x, y, z, w, h, d, c, top, lit) => { const a = w / 2, b = d / 2, t = top === undefined ? 1 : top, P = (sx, sy, sz) => f(x + sx * a * (sy ? t : 1), y + sy * h, z + sz * b * (sy ? t : 1));
    face([P(-1, 0, 1), P(1, 0, 1), P(1, 1, 1), P(-1, 1, 1)], c, lit); face([P(1, 0, -1), P(-1, 0, -1), P(-1, 1, -1), P(1, 1, -1)], c, lit);
    face([P(1, 0, 1), P(1, 0, -1), P(1, 1, -1), P(1, 1, 1)], c, lit); face([P(-1, 0, -1), P(-1, 0, 1), P(-1, 1, 1), P(-1, 1, -1)], c, lit); if (t > .02) { face([P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), P(-1, 1, -1)], c, lit); } };
  const roof = (f, x, y, z, w, h, d, c, wall) => { const a = w / 2, b = d / 2, o = .12 * min(w, d);
    face([f(x - a - o, y, z + b + o), f(x + a + o, y, z + b + o), f(x + a + o, y + h, z), f(x - a - o, y + h, z)], c); face([f(x + a + o, y, z - b - o), f(x - a - o, y, z - b - o), f(x - a - o, y + h, z), f(x + a + o, y + h, z)], c);
    face([f(x + a, y, z + b), f(x + a, y, z - b), f(x + a, y + h * .96, z)], wall); face([f(x - a, y, z - b), f(x - a, y, z + b), f(x - a, y + h * .96, z)], wall); };
  const pane = (f, x, y, z, w, h, side) => { const e = side > 0 ? 1 : -1; face(e > 0 ? [f(x - w / 2, y, z), f(x + w / 2, y, z), f(x + w / 2, y + h, z), f(x - w / 2, y + h, z)] : [f(x + w / 2, y, z), f(x - w / 2, y, z), f(x - w / 2, y + h, z), f(x + w / 2, y + h, z)], [.5, .28, .1], 1); };
  return {v, at, box, roof, pane};
}
const STONE = [.24, .235, .23], PALE = [.34, .33, .31], WHITE = [.52, .50, .45], SLATE = [.085, .095, .115], THATCH = [.235, .175, .095], TIMBER = [.13, .092, .062], LOG = [.095, .066, .045], DAUB = [.40, .36, .29], CHAR = [.030, .027, .026], TILE = [.24, .105, .066],
  BLACK = [.022, .024, .032], IRON = [.045, .045, .05], WATER = [.004, .009, .014], BARE = .4;  /* BARE: a colour the snow does not lie on */
/* the shortest way from a point to a line of points: [how far, along x, along z] */
function nearLine(p, x, z){ let best = [1e9, 1, 0]; for (let i = 0; i < p.length - 1; i++) { const a = p[i], dx = p[i + 1][0] - a[0], dz = p[i + 1][1] - a[1], l = dx * dx + dz * dz || 1, t = clamp(((x - a[0]) * dx + (z - a[1]) * dz) / l, 0, 1), d = hypot(x - a[0] - t * dx, z - a[1] - t * dz); if (d < best[0]) { best = [d, dx / Math.sqrt(l), dz / Math.sqrt(l)]; } } return best; }
function buildings(lamps, smokes){
  const s = solids(), {at, box, roof, pane} = s, tops = {};
  const wet = (x, z) => A.waters.some(w => hypot((x - w.at[0]) / w.r[0], (z - w.at[1]) / w.r[1]) < 1.02 && ground(x, z) < w.l + .12) || ground(x, z) < level(x, z) - .02;
  const free = (x, z, w) => A.ways.every(y => nearLine(y.p, x, z)[0] > y.w + w);
  const lamp = (x, y, z, r, k) => lamps.push([x, y, z, r, k]);
  /* a house, its long side along its own x. o: wall, top, stone, height, lit panes in front and behind, chimney */
  const house = (x, z, a, w, d, o) => { const y = ground(x, z) - .14, f = at(x, y, z, a), h = o.h || .62, rh = o.rh || d * .74;
    box(f, 0, 0, 0, w, h, d, o.wall || DAUB); roof(f, 0, h, 0, w, rh, d, o.top || THATCH, o.gable || o.wall || TIMBER);
    if (o.stack !== 0) { box(f, w * .3, h + rh * .3, 0, .15, rh * .95, .15, STONE); if (o.smoke) { smokes.push(f(w * .3, h + rh * 1.3, 0)); } }
    const n = o.lit === undefined ? 2 : o.lit, front = o.front === undefined ? 1 : o.front; for (let i = 0; i < n; i++) { pane(f, (i - (n - 1) / 2) * w / (n + .2), h * .3, front * (d / 2 + .02), .19, .24, front); }
    if (o.door) { lamp(...f(w * .1, h * .8, front * (d / 2 + .3)), o.door, 1); } return f; };
  /* a bell-house: steps to its door, a bell in its gable, as in every village of the Lowmarch */
  const bellHouse = (x, z, a, k) => { const y = ground(x, z) - .12, f = at(x, y, z, a); box(f, 0, 0, 0, 1.5 * k, 1.15 * k, 1.05 * k, STONE); roof(f, 0, 1.15 * k, 0, 1.5 * k, .95 * k, 1.05 * k, SLATE, STONE);
    [0, 1, 2].forEach(i => box(f, 0, 0, (.66 + i * .13) * k, .62 * k, (.30 - i * .1) * k, .14 * k, PALE)); box(f, 0, .1, .54 * k, .3 * k, .55 * k, .05, TIMBER);
    [-.2, .2].forEach(q => box(f, q * k, 1.9 * k, 0, .09 * k, .8 * k, .3 * k, STONE)); box(f, 0, 2.15 * k, 0, .2 * k, .28 * k, .2 * k, IRON, .5); roof(f, 0, 2.68 * k, 0, .62 * k, .34 * k, .46 * k, SLATE, STONE); lamp(...f(0, .8, .95 * k), 2.2, .7); return 3 * k; };
  const bellPost = (x, z) => { const f = at(x, ground(x, z) - .1, z, .4); box(f, 0, 0, 0, .1, 1.3, .1, TIMBER); box(f, 0, 1.02, .13, .14, .16, .14, IRON, .6); roof(f, 0, 1.28, .06, .5, .22, .42, THATCH, TIMBER); };
  const well = (x, z) => { const f = at(x, ground(x, z) - .1, z, .3); box(f, 0, 0, 0, .42, .32, .42, STONE); box(f, 0, .33, 0, .28, .02, .28, WATER); [-.2, .2].forEach(q => box(f, q, .3, 0, .05, .5, .05, TIMBER)); roof(f, 0, .78, 0, .56, .24, .46, THATCH, TIMBER); };
  const post = (x, z, h, lit, r) => { const y = level(x, z), f = at(x, y - .15, z, .3); box(f, 0, 0, 0, .075, h, .075, TIMBER); box(f, 0, h, 0, .17, .2, .17, lit ? [.5, .28, .1] : IRON, .8); if (lit) { lamp(x, y + h - .05, z, r || 1.8, lit); } };
  /* sharpened trunks, side by side */
  const stakes = (p, gap, h, col, skip) => { let left = 0; for (let i = 0; i < p.length - 1; i++) { const [a, b] = [p[i], p[i + 1]], l = hypot(b[0] - a[0], b[1] - a[1]), t = Math.atan2(-(b[1] - a[1]), b[0] - a[0]); let q = left; for (; q < l; q += gap) { const x = mix(a[0], b[0], q / l), z = mix(a[1], b[1], q / l); if (skip && skip(x, z)) { continue; } const u = (sin(x * 91 + z * 57) + 1) / 2, f = at(x, level(x, z) - .25, z, t + u); box(f, 0, 0, 0, gap * .86, h * (.88 + u * .2), gap * .7, col); box(f, 0, h * (.88 + u * .2), 0, gap * .86, .22, gap * .7, [.2, .15, .1], .05); } left = q - l; } };
  const round = (x, z, rx, rz, n, from) => Array.from({length: n + 1}, (_, i) => { const a = (from || 0) + i / n * 2 * PI; return [x + cos(a) * rx, z + sin(a) * rz]; });
  /* houses round a green: gap is how far apart, keep a test each must pass */
  const scatter = (r, x, z, r0, r1, n, gap, taken, keep, put) => { for (let i = 0, c = 0; i < 600 && c < n; i++) { const a = r() * 2 * PI, q = r0 + (r1 - r0) * Math.sqrt(r()), px = x + cos(a) * q, pz = z + sin(a) * q * .86; if (taken.every(t => hypot(t[0] - px, t[1] - pz) > (t[2] || gap)) && !wet(px, pz) && !wet(px + .9, pz) && !wet(px - .9, pz) && keep(px, pz)) { taken.push([px, pz]); put(px, pz, Math.atan2(-(x - px), -(z - pz)) + PI + (r() - .5) * .5, c++); } } };
  const cottage = r => (x, z, a, i) => house(x, z, a, 1.15 + r() * .55, .82 + r() * .14, {wall: r() < .3 ? STONE : DAUB, top: r() < .72 ? THATCH : SLATE, gable: TIMBER, lit: r() < .75 ? 1 + (r() < .5) : 0, smoke: i % 3 === 0, h: .56 + r() * .1});
  const KINDS = {
    house(p){ /* the great house on its shoulder of rock: the gate and its wall over the Steps; a flagged court with a well; the infirmary hall long across it, nine lamps on the court side; the cloister and its dead fountain; the chapel; the bell tower; under the cloister the kennels, and the forge's red eye */
      if (p.id !== "saint-ysoldes") { /* the winch-house: a grey block at the foot of the stair, its thread of smoke, a byre, the cage's rope gone */
        const f = house(p.x + 2.1, p.y - .4, -.1, 2.1, 1.35, {wall: STONE, top: SLATE, h: 1.0, lit: 1, smoke: 1, door: 2.6}); house(p.x + 4.2, p.y + .7, .25, 1.5, .9, {wall: TIMBER, lit: 0, stack: 0}); box(f, -1.5, 0, -.2, .55, .16, .55, TIMBER); YARDS.push([p.x + 2, p.y + .6, 1.6, .7]); return 2.4; }
      const y = ground(p.x, p.y) - .3, f = at(p.x, y, p.y, 0), turn = (x, z) => (px, py, pz) => f(x + pz, py, z - px);  /* a block set north and south */
      box(f, 3.3, 0, -.9, 1.75, 1.95, 7.0, PALE); roof(turn(3.3, -.9), 0, 1.95, 0, 7.0, 1.35, 1.75, SLATE, PALE); for (let i = 0; i < 9; i++) { const g = turn(2.41, -3.9 + i * .74); pane(g, 0, .55, -.02, .24, .62, -1); }
      box(f, 3.4, 0, 3.4, 1.9, 1.25, 1.5, STONE); roof(f, 3.4, 1.25, 3.4, 1.9, .8, 1.5, SLATE, STONE); box(f, 4.0, 1.4, 3.4, .3, 1.35, .3, STONE); smokes.push(f(4.0, 2.8, 3.4)); pane(f, 3.0, .4, 4.17, .3, .4, 1);
      /* the cloister, arcaded on three sides */
      box(f, -.2, 0, -5.0, 4.6, 1.0, .8, STONE); roof(f, -.2, 1.0, -5.0, 4.6, .5, .8, SLATE, STONE); [-2.1, 1.7].forEach(x => { box(f, x, 0, -3.4, .8, 1.0, 2.6, STONE); roof(turn(x, -3.4), 0, 1.0, 0, 2.6, .5, .8, SLATE, STONE); }); for (let i = 0; i < 6; i++) { box(f, -1.45 + i * .5, 0, -4.52, .09, .8, .09, PALE); } box(f, -.2, 0, -3.3, .6, .26, .6, PALE); box(f, -.2, .26, -3.3, .16, .4, .16, PALE);
      /* the chapel, the tower of Old Mercy */
      box(f, -4.1, 0, -.6, 1.35, 1.7, 3.0, PALE); roof(turn(-4.1, -.6), 0, 1.7, 0, 3.0, 1.35, 1.35, SLATE, PALE); pane(f, -4.1, .5, .92, .34, .8, 1);
      box(f, -3.9, 0, -3.6, 1.35, 5.6, 1.35, PALE, .93); [-.45, .45].forEach(a => [-.45, .45].forEach(b => box(f, -3.9 + a, 5.6, -3.6 + b, .2, 1.0, .2, PALE))); box(f, -3.9, 5.72, -3.6, .5, .6, .5, [.16, .12, .06], .5); box(f, -3.9, 6.6, -3.6, 1.5, 2.1, 1.5, SLATE, .02); lamp(...f(-3.9, 6.0, -3.6), 2.0, .8);
      /* the gate wall and its gatehouse, the well in the court */
      box(f, .6, 0, 5.2, 6.2, .85, .3, STONE); box(f, -5.0, 0, 3.0, .3, .85, 4.2, STONE); box(f, -3.4, 0, 5.1, 1.7, 1.75, 1.15, PALE); box(f, -3.4, 1.75, 5.1, 1.85, 1.0, 1.3, SLATE, .02); box(f, -3.4, .02, 5.69, .6, .95, .06, TIMBER); pane(f, -3.4, 1.25, 5.70, .24, .28, 1); lamp(...f(-3.4, 1.2, 6.3), 2.4, .9); box(f, -.4, 0, 1.6, .5, .34, .5, STONE); box(f, -.4, .35, 1.6, .34, .02, .34, WATER);
      /* the kennels down their ramp, the forge, the drum at the cliff's head with its rope cut */
      box(f, 6.0, -.7, -4.6, .9, 1.2, 2.7, TIMBER); roof(turn(6.0, -4.6), 0, .5, 0, 2.7, .4, .9, THATCH, TIMBER); box(f, 6.0, -.7, -2.2, 1.0, 1.35, 1.0, STONE); pane(f, 6.0, -.1, -1.68, .26, .3, 1); lamp(...f(6.0, .3, -1.3), 1.4, .7); box(f, 5.3, 0, 5.4, .8, .7, .6, TIMBER); box(f, 5.3, .45, 6.0, .1, .1, 1.1, TIMBER);
      lamp(...f(1.7, 1.0, -.9), 3.6, .95); YARDS.push([p.x - .6, p.y + 1.6, 2.6, .8]);
      /* the Steps, cut in the rock */
      A.steps.forEach((a, i) => { const b = A.steps[i + 1]; if (!b) { return; } const l = hypot(b[0] - a[0], b[1] - a[1]), t = Math.atan2(-(b[1] - a[1]), b[0] - a[0]); for (let q = 0; q < l; q += .42) { const x = mix(a[0], b[0], q / l), z = mix(a[1], b[1], q / l), g = at(x, ground(x, z) - .1, z, t); box(g, 0, 0, 0, .2, .26, .66, WHITE); } });
      return 9.4; },
    village(p){ /* Coldmere: the bell-house with its back to the tarn, the green, the cottages */
      const r = dice(977), x = p.x, z = p.y, top = bellHouse(x + 2.0, z - .6, -PI / 2, 1.15); YARDS.push([x - .4, z - .4, 1.7, .55]);
      scatter(r, x, z, 2.3, 6.0, 15, 1.7, [[x + 2, z - .6, 2.1], [170.6, 135, 2.5], [x - .3, z, 1.9]], (a, b) => free(a, b, .85), cottage(r)); lamp(x, ground(x, z) + 1, z, 5.0, 1.0); return top + .8; },
    city(p){ /* white stone on a white rock, and the Spire standing up black out of the middle of it, like a nail driven into a loaf */
      const r = dice(4242), R = 8.3, y = ground(p.x, p.y) - .1, n = 14, w = round(p.x, p.y, R, R * .85, n, .22);
      for (let i = 0; i < n; i++) { const [a, b] = [w[i], w[i + 1]], l = hypot(b[0] - a[0], b[1] - a[1]), t = Math.atan2(-(b[1] - a[1]), b[0] - a[0]), g = min(ground(a[0], a[1]), ground(b[0], b[1])) - .5; box(at((a[0] + b[0]) / 2, g, (a[1] + b[1]) / 2, t), 0, 0, 0, l, 1.7, .36, WHITE); const f = at(a[0], g, a[1], t); box(f, 0, 0, 0, .8, 2.3, .8, WHITE); box(f, 0, 2.3, 0, .92, .7, .92, SLATE, .02); }
      const taken = [[p.x, p.y, 2.5]]; for (let i = 0, c = 0; i < 1500 && c < 86; i++) { const a = r() * 2 * PI, q = Math.sqrt(r()) * (R - 1.15), x = p.x + cos(a) * q, z = p.y + sin(a) * q * .85; if (taken.every(t => hypot(t[0] - x, t[1] - z) > (t[2] || .98)) && free(x, z, .1)) { taken.push([x, z]); const k = .62 + r() * .22, h = k * (.8 + r() * .8), f = at(x, ground(x, z) - .1, z, r() * PI);
        box(f, 0, 0, 0, k * 1.25, h, k * .82, r() < .75 ? WHITE : PALE); roof(f, 0, h, 0, k * 1.25, k * .55, k * .82, r() < .3 ? TILE : SLATE, WHITE); if (r() < .6) { pane(f, 0, h * .4, k * .41 + .02, .17, .2, 1); } if (r() < .5) { pane(f, .2, h * .4, -k * .41 - .02, .17, .2, -1); } if (c % 9 === 4) { box(f, 0, h, 0, .36, 1.5, .36, WHITE); box(f, 0, h + 1.5, 0, .44, .5, .44, SLATE, .02); } c++; } }
      const f = at(p.x, y, p.y, .4); box(f, 0, 0, 0, 2.9, 1.1, 2.9, WHITE); box(f, 0, 1.1, 0, 1.75, 5.4, 1.75, BLACK, .78, BARE); box(f, 0, 6.5, 0, 1.37, 9.6, 1.37, BLACK, .02); [[1, 1], [1, -1], [-1, 1], [-1, -1]].forEach(([a, b]) => { box(f, a * .98, 1.1, b * .98, .3, 3.4, .3, BLACK, .02); }); [-1, 1].forEach(e => pane(f, 0, 4.4, e * .70, .10, 1.2, e)); lamp(p.x, y + 1.4, p.y, 7.4, 1.05); lamp(...f(0, 5.0, .8), 1.4, .7); smokes.push([p.x - 3, y + 1.8, p.y + 2], [p.x + 3.4, y + 1.8, p.y - 1.5]); return 16.5; },
    mill(p){ /* burned: a black shell in its own ash, its wheel down to the spokes; the granary across the yard still whole */
      const y = ground(p.x, p.y) - .15, f = at(p.x, y, p.y, .12), q = (x, z, w, d, h) => box(f, x, 0, z, w, h, d, CHAR, 1); q(0, .95, 2.2, .18, 1.9); q(0, -.95, 2.2, .18, 1.3); q(1.05, 0, .18, 1.9, 2.3); q(-1.05, 0, .18, 1.9, 1.5); [-.6, 0, .6].forEach(x => box(f, x, 1.2, 0, .1, .1, 2.0, CHAR));
      const g = at(p.x - 1.75, level(p.x - 2, p.y) + .75, p.y + .2, .12); for (let i = 0; i < 8; i++) { const a = i / 8 * PI * 2; box((x, h, z) => g(x, h * cos(a) - z * sin(a), h * sin(a) + z * cos(a)), 0, 0, 0, .1, 1.15, .07, CHAR); } box((x, h, z) => g(x, h, z), .6, -.06, 0, 1.3, .12, .12, CHAR);
      house(p.x + 3.0, p.y + 1.1, -.25, 2.1, 1.15, {wall: STONE, top: THATCH, h: .95, lit: 0, stack: 0}); YARDS.push([p.x + 1.2, p.y + .4, 1.8, .85], [p.x, p.y, 1.5, 1]); return 2.9; },
    landing(p){ const w = level(p.x - 2, p.y), f = at(p.x - 2.4, w + .14, p.y - 1.5, 0); box(f, 0, 0, 0, .8, .12, 3.2, TIMBER); [-1.3, 0, 1.4].forEach(z => [-.35, .35].forEach(x => box(f, x, -.8, z, .1, 1.15, .1, TIMBER)));
      const b = at(p.x - 4.4, w - .02, p.y + .1, 1.5); box(b, 0, 0, 0, .95, .32, 2.9, [.10, .07, .045]); box(b, 0, .3, -.4, .6, .3, 1.1, [.30, .27, .21]); house(p.x - 4.6, p.y - 4.2, .2, 1.7, 1.0, {smoke: 1, lit: 2, door: 2.4}); house(p.x + 2.6, p.y - 4.0, -.3, 1.9, 1.1, {wall: TIMBER, lit: 0, stack: 0}); YARDS.push([p.x - 2.4, p.y - 3.6, 1.6, .7]); return 1.6; },
    ford(p){ /* the standing stones on the far bank */
      const r = dice(77); for (let i = 0; i < 9; i++) { const a = i / 9 * PI * 2, x = p.x + 7.4 + cos(a) * 1.9, z = p.y - 1 + sin(a) * 2.3, f = at(x, ground(x, z) - .2, z, r() * 3); box(f, 0, 0, 0, .42, 1.1 + r() * 1.0, .26, [.20, .20, .205], .7); } return 1.6; },
    marsh(){ return .8; },
    bell(){ return 7.4; }, spot(){ return 1.0; },
    inn(p){ const cold = p.id === "the-inn", a = cold ? PI / 2 : .1, f = house(p.x, p.y, a, 2.5, 1.15, {wall: cold ? DAUB : STONE, top: cold ? THATCH : SLATE, h: .85, lit: 0, smoke: 1}); /* its door gives out a long bar of yellow */
      pane(f, .1, .08, .6, .34, .62, 1); [-.85, -.4, .75].forEach(x => pane(f, x, .32, .6, .22, .26, 1)); lamp(...f(.1, .6, 1.0), cold ? 3.4 : 2.6, 1.25); [[-1.4, -1.5], [1.4, -1.5]].forEach(q => box(f, q[0], 0, q[1], .12, .4, 1.7, STONE)); box(f, 0, 0, -2.3, 2.9, .4, .12, STONE); if (cold) { box(f, .4, 0, -1.5, .4, .3, .4, STONE); } else { box(f, .4, .1, -1.6, .8, .2, .26, STONE); } YARDS.push([p.x, p.y, 1.8, .6]); return 1.9; },
    watermill(p){ const f = house(p.x - 1.35, p.y, PI / 2, 1.5, 1.05, {wall: STONE, top: THATCH, h: .95, lit: 1, smoke: 1, door: 1.8}), g = at(p.x - .55, level(p.x, p.y) + .45, p.y, PI / 2); for (let i = 0; i < 8; i++) { const a = i / 8 * PI * 2; box((x, h, z) => g(x, h * cos(a) - z * sin(a), h * sin(a) + z * cos(a)), 0, 0, 0, .3, .68, .06, TIMBER); } YARDS.push([p.x - 1.4, p.y, 1.3, .6]); return 2.0; },
    fold(p){ house(p.x - .7, p.y - .1, .15, 1.0, .72, {wall: STONE, top: STONE, h: .5, lit: 0, stack: 0}); const w = round(p.x + .9, p.y, 1.1, .85, 11, .5); w.slice(1, 11).forEach((a, i) => { const b = w[i + 2]; if (b) { box(at((a[0] + b[0]) / 2, ground(a[0], a[1]) - .1, (a[1] + b[1]) / 2, Math.atan2(-(b[1] - a[1]), b[0] - a[0])), 0, 0, 0, hypot(b[0] - a[0], b[1] - a[1]) + .05, .42, .16, STONE); } }); return 1.1; },
    hamlet(p){ const r = dice(61), taken = [[p.x, p.y, 1.1]]; well(p.x, p.y); bellPost(p.x - .5, p.y + 1.9); scatter(r, p.x + .6, p.y, 1.5, 3.4, 7, 1.45, taken, (a, b) => free(a, b, .7), cottage(r)); YARDS.push([p.x, p.y, 1.2, .55]); return 1.5; },
    town(p){ const r = dice(1511), x = p.x, z = p.y, t = bellHouse(x + .6, z - 2.7, 0, 1.2); scatter(r, x, z, 2.3, 5.2, 20, 1.45, [[x + .6, z - 2.7, 2], [x, z, 1.9]], (a, b) => free(a, b, .75), cottage(r)); YARDS.push([x, z, 1.8, .5]); lamp(x, ground(x, z) + 1, z, 3.6, .8); return t; },
    gibbet(p){ const f = at(p.x + 1.4, ground(p.x + 1.4, p.y) - .1, p.y, .5); box(f, 0, 0, 0, .11, 1.9, .11, TIMBER); box(f, .38, 1.8, 0, .85, .09, .09, TIMBER); box(f, .7, 1.25, 0, .02, .55, .02, IRON); return 1.9; },
    stone(p){ const f = at(p.x + .9, ground(p.x + .9, p.y - .8) - .1, p.y - .8, .35); box(f, 0, 0, 0, .74, 1.0, .3, BLACK, .92); [-.42, .42].forEach(x => box(f, x, 0, 0, .08, 1.12, .36, IRON)); box(f, 0, 1.02, 0, .92, .09, .36, IRON); return 1.1; },
    slab(p){ const f = at(p.x - .5, level(p.x, p.y) + .02, p.y, .8); box(f, 0, 0, 0, 1.6, .12, .34, STONE); return .6; },
    bridge(p){ const w = A.ways.map(y => nearLine(y.p, p.x, p.y)).sort((a, b) => a[0] - b[0])[0]; span(p.x, p.y, Math.atan2(-w[2], w[1]), 3.4, 1); return .8; },
    weir(p){ const l = level(p.x, p.y - .6), f = at(p.x, l - .5, p.y, 0); for (let i = -5; i <= 5; i++) { box(f, i * .36, 0, sin(i) * .03, .33, .56 + (i === 0 ? .12 : 0), .4, i ? [.27, .28, .30] : PALE, 1); } box(f, 0, -.35, .42, 3.7, .75, .4, [.62, .68, .74], .9); return .8; },
    ring(p){ /* black stones out on the ice: some taller than a man on a horse, some leaning, two against each other, one down */
      const r = dice(313), y = level(p.x, p.y); for (let i = 0; i < 12; i++) { const a = i / 12 * PI * 2, x = p.x + cos(a) * 2.5, z = p.y + sin(a) * 2.1, k = r(), g = at(x, y - .3, z, a + r()), lean = i % 4 === 1 ? .42 : i === 6 ? 1.35 : (r() - .5) * .16; box((px, h, pz) => g(px, h * cos(lean) - pz * sin(lean), h * sin(lean) + pz * cos(lean)), 0, 0, 0, .42, .9 + k * 1.35, .28, [.035, .035, .04], .66); } return 1.8; },
    lamp(p){ post(p.x, p.y, 1.1, 0); box(at(p.x, ground(p.x, p.y), p.y, 0), 0, .72, .07, .07, .1, .02, BLACK); return 1.3; },
    lampline(p){ const w = A.rivers.map(q => nearLine(q.p, p.x, p.y)).sort((a, b) => a[0] - b[0])[0]; for (let i = -3; i <= 3; i++) { post(p.x - w[2] * i * .52, p.y + w[1] * i * .52, .8, .75, 1.3); } return 1.2; },
    burned(p){ for (let i = 0; i < 11; i++) { const a = i / 11 * PI * 2, x = p.x + cos(a) * 1.25, z = p.y + sin(a) * 1.05; box(at(x, ground(x, z) - .1, z, a), 0, 0, 0, .09, .55 + (i % 3) * .12, .09, CHAR, .4); } YARDS.push([p.x, p.y, 1.1, 1]); return .9; },
    holdfast(p){ /* a wall of whole trunks set upright and sharpened; houses of logs close together, a lamp beside every door and a bigger one at the gate; one long low hall */
      const k = p.small ? .72 : 1, r = dice(p.id.length * 37 + 11), rx = 4.1 * k, rz = 3.5 * k, valley = A.ways.map(y => nearLine(y.p, p.x, p.y)).sort((a, b) => a[0] - b[0])[0], ga = p.small ? PI : PI - .28, gate = [p.x + cos(ga) * rx, p.y + sin(ga) * rz];
      stakes(round(p.x, p.y, rx, rz, 40), .26, 1.25, LOG, (x, z) => hypot(x - gate[0], z - gate[1]) < .62 * (valley ? 1 : 1)); post(gate[0] - .5, gate[1] + .75, 1.5, 1.35, 3.4 * k);
      const hall = house(p.x + .5 * k, p.y - .4 * k, .12, 3.9 * k, 1.35 * k, {wall: LOG, top: THATCH, h: .62, rh: .85, lit: 0, stack: 0}); pane(hall, -.9 * k, .06, .70 * k, .34, .46, 1); smokes.push(hall(0, 1.5, 0)); lamp(...hall(-1.2 * k, .55, 1.0 * k), 2.4 * k, 1);
      scatter(r, p.x, p.y, 1.2 * k, 3.35 * k, p.small ? 7 : 15, 1.22, [[p.x + .5 * k, p.y - .4 * k, 1.75 * k], [p.x - .9 * k, p.y - .4 * k, 1.35 * k], [p.x + 1.9 * k, p.y - .4 * k, 1.35 * k], [p.x - 1.2 * k, p.y + 1.1 * k, 1.1]], () => true, (x, z, a, i) => { const f = house(x, z, a, .98 + r() * .25, .72, {wall: LOG, top: THATCH, h: .42, lit: 1, stack: 0}); lamp(...f(.42, .42, .52), .85, .8); if (i % 2 === 0) { smokes.push(f(0, 1.05, 0)); } });
      YARDS.push([p.x - 1.0 * k, p.y + .9 * k, 1.7 * k, .8]); return 2.0; },
    stakes(p){ /* the second wall, across the valley's throat, its gate one cart wide, the great fire laid inside it */
      const n = nearLine(A.ways.map(y => [y, nearLine(y.p, p.x, p.y)[0]]).sort((a, b) => a[1] - b[1])[0][0].p, p.x, p.y), q = d => [p.x - n[2] * d, p.y + n[1] * d]; stakes([q(-3.4), q(3.4)], .24, .95, LOG, (x, z) => hypot(x - p.x, z - p.y) < .5); [-.75, .75].forEach(d => post(...q(d), 1.2, 1, 2.0)); [-2.6, 2.6].forEach(d => post(...q(d), 1.2, .7, 1.4));
      const f = at(p.x + 1.5, ground(p.x + 1.5, p.y) - .1, p.y - .5, Math.atan2(-n[2], n[1]) + PI / 2); for (let i = 0; i < 7; i++) { box(f, (i - 3) * .24, 0, 0, .2, .5 - abs(i - 3) * .05, .5, TIMBER, .5); } return 1.4; },
    riverline(p){ /* along the east bank, a lamp to every ten paces, and past the north bend the lamps cold */
      const w = A.rivers[0], bank = []; w.p.forEach((a, i) => { if (a[1] < 79 || a[1] > 116 || a[0] < 340) { return; } const b = w.p[i + 1], l = hypot(b[0] - a[0], b[1] - a[1]) || 1; bank.push([a[0] + (b[1] - a[1]) / l * (w.w[i] + 1.0), a[1] - (b[0] - a[0]) / l * (w.w[i] + 1.0)]); });
      const land = (x, z) => abs(z - 98.9) < .55; stakes(bank, .27, .8, LOG, land); let left = 0; for (let i = 0; i < bank.length - 1; i++) { const [a, b] = [bank[i], bank[i + 1]], l = hypot(b[0] - a[0], b[1] - a[1]); let q = left; for (; q < l; q += 1.55) { const x = mix(a[0], b[0], q / l) + .3, z = mix(a[1], b[1], q / l); if (!land(x, z)) { post(x, z, 1.15, z > 87 ? .85 : 0, 1.5); } } left = q - l; }
      /* the lead of open water at the landing, along the foot of the bank (Ch 10) */
      for (let z = 95.6; z < 102.4; z += .3) { const k = bank.findIndex(b => b[1] > z), b = bank[k], a = bank[k - 1]; if (!a) { continue; } const x = mix(a[0], b[0], (z - a[1]) / (b[1] - a[1])) - 1.35, half = .55 * Math.sqrt(1 - Math.pow((z - 99) / 3.5, 2)); box(at(x + sin(z * 3.1) * .06, level(x - .5, z) + .07, z, 0), 0, 0, 0, half * 2, .02, .32, WATER, 1, BARE); }
      return 1.4; },
    faces(){ /* by day they stand: grey, among the trunks of the far bank, a long way back, their faces to the river */
      const r = dice(4177); for (let i = 0; i < 34; i++) { const z = 88 + r() * 26, x = 357.6 - r() * 5.5 + (z > 92 && z < 108 ? .6 : 0), y = ground(x, z), f = at(x, y - .06, z, -PI / 2 + (r() - .5) * .3), g = [.115, .120, .125]; if (y < level(x, z)) { continue; } box(f, 0, 0, 0, .19, .56, .12, g, .85); box(f, 0, .56, 0, .11, .13, .11, g, .8); } return 1.0; }
  };
  /* a bridge of stone, or (wood) one span of old timber */
  const span = (x, z, a, l, wood) => { const y = level(x, z) + (wood ? .55 : .42), f = at(x, y, z, a); if (wood) { box(f, 0, 0, 0, l, .1, .82, TIMBER); [-.4, .4].forEach(q => { box(f, 0, .28, q, l, .05, .05, TIMBER); for (let i = -3; i <= 3; i++) { box(f, i * l / 6.6, .08, q, .05, .24, .05, TIMBER); } box(f, 0, -.22, q * .8, l * .96, .2, .1, TIMBER); }); return; }
    box(f, 0, 0, 0, l, .16, 1.25, PALE); [-.58, .58].forEach(q => box(f, 0, .16, q, l, .22, .12, STONE)); const n = max(1, Math.round(l / 2.2)); for (let i = 0; i < n; i++) { box(f, n > 1 ? (i / (n - 1) - .5) * l * .7 : 0, -1.3, 0, .42, 1.32, 1.15, STONE); } };
  D.places.forEach(p => { if (KINDS[p.kind] && (p.draw !== 0 || p.kind === "house")) { tops[p.id] = KINDS[p.kind](p); } });
  (D.sights || []).forEach(p => { if (KINDS[p.kind]) { tops[p.id] = KINDS[p.kind](p); } });
  if ((D.sights || []).length) { KINDS.faces(); }
  /* where a road meets a river, a bridge, unless the story has its own way over there */
  const own = (D.sights || []).filter(q => ["bridge", "slab", "weir", "riverline", "stakes"].includes(q.kind));
  A.ways.forEach(y => A.rivers.forEach(r => { for (let i = 0; i < y.p.length - 1; i++) { for (let j = 0; j < r.p.length - 1; j++) { const [a, b, c, d] = [y.p[i], y.p[i + 1], r.p[j], r.p[j + 1]], ux = b[0] - a[0], uz = b[1] - a[1], vx = d[0] - c[0], vz = d[1] - c[1], k = ux * vz - uz * vx; if (abs(k) < 1e-6) { continue; }
    const t = ((c[0] - a[0]) * vz - (c[1] - a[1]) * vx) / k, w = ((c[0] - a[0]) * uz - (c[1] - a[1]) * ux) / k; if (t < 0 || t >= 1 || w < 0 || w >= 1) { continue; } const x = a[0] + ux * t, z = a[1] + uz * t; if (own.some(q => hypot(q.x - x, q.y - z) < 6)) { continue; } span(x, z, Math.atan2(-uz, ux), r.w[j] * 2 / max(.5, abs(k) / (hypot(ux, uz) * hypot(vx, vz))) + 1.8, r.w[j] < .8); } } }));
  /* the Lowmarch's villages and the river's farms */
  A.villages.forEach(([x, z], i) => { const r = dice(301 + i * 97), a = r() * 6; bellHouse(x + cos(a) * 1.9, z + sin(a) * 1.7, -a - PI / 2, .85); scatter(r, x, z, 1.6, 3.6, 7 + floor(r() * 5), 1.5, [[x + cos(a) * 1.9, z + sin(a) * 1.7, 1.6], [x, z, 1.3]], (p, q) => free(p, q, .75), cottage(r)); YARDS.push([x, z, 1.2, .5]); lamp(x, ground(x, z) + .8, z, 2.6, .6); });
  A.farms.forEach(([x, z], i) => { const r = dice(41 + i * 53), a = r() * PI; house(x, z, a, 1.7, .95, {wall: r() < .5 ? STONE : DAUB, lit: i % 3 === 1 ? 1 : 0, smoke: i % 3 === 1}); house(x + cos(a + 1.2) * 1.7, z + sin(a + 1.2) * 1.5, a + 1.4, 1.5, .9, {wall: TIMBER, lit: 0, stack: 0}); });
  /* Edgemoor: a holding on the horse hills, its paddock, the greys it breeds */
  const e = D.places.find(p => p.id === "edgemoor"); if (e) { const x = e.x - 2, z = e.y + 6, rail = round(x + 4.4, z + .6, 2.3, 1.7, 14); house(x, z, .2, 2.0, 1.0, {wall: STONE, top: SLATE, lit: 2, smoke: 1, door: 2.0}); house(x + .6, z - 2.0, .1, 2.6, 1.0, {wall: STONE, top: THATCH, lit: 0, stack: 0}); house(x - 5, z + 9, -.4, 1.6, .9, {wall: STONE, lit: 1, smoke: 1}); well(x - 1.6, z + 1.2);
    for (let i = 0; i < 14; i++) { const [a, b] = [rail[i], rail[i + 1]], f = at((a[0] + b[0]) / 2, ground((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) - .05, (a[1] + b[1]) / 2, Math.atan2(-(b[1] - a[1]), b[0] - a[0])), l = hypot(b[0] - a[0], b[1] - a[1]); box(f, -l / 2, 0, 0, .06, .42, .06, TIMBER); [.18, .34].forEach(h => box(f, 0, h, 0, l, .04, .04, TIMBER)); }
    const r = dice(9), horse = (hx, hz, a) => { const f = at(hx, ground(hx, hz) - .02, hz, a), g = [.30, .30, .31]; box(f, 0, .24, 0, .46, .2, .16, g, 1, BARE); [[-.18, -.05], [-.18, .05], [.18, -.05], [.18, .05]].forEach(q => box(f, q[0], 0, q[1], .05, .26, .05, g)); box(f, .27, .38, 0, .1, .24, .09, g); box(f, .35, .54, 0, .2, .09, .08, g); }; for (let i = 0; i < 5; i++) { horse(x + 3.2 + r() * 2.6, z - .3 + r() * 1.9, r() * 6); } }
  const buf = buffer(s.v);
  return {v: mesh([[0, 3, 10, 0, buf], [1, 3, 10, 3, buf], [2, 4, 10, 6, buf]]), n: s.v.length / 10, tops};
}
function treeMeshes(){
  const cone = (v, y, h, r, n, lean) => { for (let i = 0; i < n; i++) { const a = i / n * 2 * PI, b = (i + 1) / n * 2 * PI, m = (a + b) / 2, up = r / h * .9; const N = q => norm([cos(q), up, sin(q)]);
    v.push(cos(a) * r, y, sin(a) * r, ...N(a), lean, y + h, 0, ...N(m), cos(b) * r, y, sin(b) * r, ...N(b)); } };
  const pine = []; cone(pine, .22, 1.35, .82, 7, 0); cone(pine, .95, 1.2, .62, 6, .02); cone(pine, 1.65, 1.15, .42, 6, 0);
  const lump = (v, x, y, z, r, seed) => { const d = dice(seed), t = (1 + Math.sqrt(5)) / 2, P = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]].map(p => { const n = norm(p), k = r * (.84 + d() * .32); return {n, p: [x + n[0] * k, y + n[1] * k * .86, z + n[2] * k]}; });
    [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]].forEach(f => f.forEach(i => v.push(...P[i].p, ...P[i].n))); };
  const oak = []; lump(oak, 0, 1.05, 0, .82, 5); lump(oak, .42, .82, .3, .52, 9);
  /* a length of hedge, thick at the foot, ragged on top; lengths run into one another */
  const bush = [], hd = dice(17), ring = [-.95, -.35, .3, .95].map((x, i) => [0, 1, 2, 3, 4].map(k => { const a = PI * k / 4, w = (i % 3 ? 1 : .8) * (.86 + hd() * .3); return [x, sin(a) * 1.02 * w, cos(a) * .48 * w]; }));
  for (let i = 0; i < 3; i++) { for (let k = 0; k < 4; k++) { const a = ring[i][k], b = ring[i + 1][k], c = ring[i][k + 1], d = ring[i + 1][k + 1], N = p => norm([0, p[1] + .1, p[2] * 1.6]); [a, b, c, c, b, d].forEach(p => bush.push(...p, ...N(p))); } }
  /* a bare tree: a trunk and its boughs, each two thin blades crossed */
  const dead = [], bough = (x0, y0, z0, x1, y1, z1, w) => { const d = norm([x1 - x0, y1 - y0, z1 - z0]), u = norm(cross(d, abs(d[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), v = cross(d, u); [u, v].forEach((q, i) => { const n = i ? u : v; [[x0 - q[0] * w, y0 - q[1] * w, z0 - q[2] * w], [x0 + q[0] * w, y0 + q[1] * w, z0 + q[2] * w], [x1, y1, z1]].forEach(p => dead.push(...p, n[0], abs(n[1]) + .3, n[2])); }); };
  bough(0, 0, 0, 0, 2.2, 0, .11); for (let i = 0, r = dice(29); i < 13; i++) { const a = i * 2.4 + r(), y = .65 + i * .105, l = (1.05 - abs(i - 5) * .06) * (.8 + r() * .4), x = cos(a) * l, z = sin(a) * l, h = y + l * (.55 + r() * .4); bough(0, y, 0, x, h, z, .045); bough(x * .5, mix(y, h, .5), z * .5, x * .5 + cos(a + .9) * l * .42, h + .12, z * .5 + sin(a + .9) * l * .42, .028); bough(x * .55, mix(y, h, .55), z * .55, x * .6 + cos(a - 1) * l * .36, h + .22, z * .6 + sin(a - 1) * l * .36, .026); }
  const wall = [], slab = (x0, x1, h, d) => { const P = (x, y, z) => [x, y, z], f = (a, b, c, e, n) => [a, b, c, a, c, e].forEach(p => wall.push(...p, ...n)), t = d * .7;
    f(P(x0, 0, d), P(x1, 0, d), P(x1, h, t), P(x0, h, t), [0, .3, 1]); f(P(x1, 0, -d), P(x0, 0, -d), P(x0, h, -t), P(x1, h, -t), [0, .3, -1]); f(P(x0, h, t), P(x1, h, t), P(x1, h, -t), P(x0, h, -t), [0, 1, 0]);
    f(P(x1, 0, d), P(x1, 0, -d), P(x1, h, -t), P(x1, h, t), [1, 0, 0]); f(P(x0, 0, -d), P(x0, 0, d), P(x0, h, t), P(x0, h, -t), [-1, 0, 0]); };
  slab(-.5, -.12, .33, .10); slab(-.12, .22, .38, .11); slab(.22, .5, .31, .10);
  const reeds = [], blade = (a, l, h, b) => { const x = cos(a) * l, z = sin(a) * l, dx = -sin(b) * .035, dz = cos(b) * .035, n = [cos(b), .5, sin(b)]; [[x - dx, 0, z - dz], [x + dx, 0, z + dz], [x * 1.5, h, z * 1.5]].forEach(p => reeds.push(...p, ...n)); };
  for (let i = 0, r = dice(61); i < 16; i++) { blade(r() * 6.28, r() * .55, .8 + r() * .8, r() * 6.28); }
  /* the same from far off: a few faces each */
  const pine2 = []; cone(pine2, .3, 2.4, .70, 5, 0);
  const oak2 = [], bush2 = [], dead2 = [], reeds2 = reeds.slice(0, 5 * 18), O = [[1, 0, 0], [0, 0, 1], [-1, 0, 0], [0, 0, -1]]; O.forEach((a, i) => { const b = O[(i + 1) % 4]; [[0, 1, 0], [0, -1, 0]].forEach(c => [a, c, b].forEach(q => oak2.push(q[0] * .95 + .1, 1.02 + q[1] * .85, q[2] * .95 + .08, ...q))); });
  [[-1, 1], [1, -1]].forEach(([a, b]) => [[-.95, 0, .42 * a], [.95, 0, .42 * a], [-.95, 1, 0], [-.95, 1, 0], [.95, 0, .42 * a], [.95, 1, 0]].forEach(p => bush2.push(...p, 0, .8, a)));
  for (let i = 0; i < 6; i++) { const a = i * 2.4, w = [cos(a + 1.57) * .10, sin(a + 1.57) * .10]; [[-w[0], i ? .7 : 0, -w[1]], [w[0], i ? .7 : 0, w[1]], [cos(a) * (i ? .8 : .1), 2 - (i % 3) * .2, sin(a) * (i ? .8 : .1)]].forEach(p => dead2.push(...p, w[1] * 9, .4, -w[0] * 9)); }
  return [[pine, pine2], [oak, oak2], [bush, bush2], [dead, dead2], [wall, wall], [reeds, reeds2]];
}
/* the forest, on the ground, clear of the places and of the road he took through it */
function forest(){
  const open = D.places.filter(p => p.draw !== 0 && p.marker).map(p => [p.x, p.y, 3.2]), r = dice(8), kinds = [[], [], [], [], [], []], thin = new Float32Array(TW * TH), worn = new Float32Array(TW * TH);
  D.legs.forEach(l => l.p.forEach(q => open.push([q[0], q[1], 1.1])));
  land.trees.forEach(t => {
    if (t.kind < 4 && open.some(o => abs(o[0] - t.x) < o[2] && abs(o[1] - t.z) < o[2])) { return; }
    kinds[t.kind].push(t.x, ground(t.x, t.z) - (t.kind < 4 ? .12 : .05), t.z, t.size, t.turn, r());
    if (t.kind > 3) { return; }
    const i = floor((t.x - X0) * 2), j = floor((t.z - Z0) * 2), R = t.kind === 2 ? 1 : 2, k = [1, .55, .34, .20][t.kind] * min(1, t.size);
    for (let b = -R; b <= R; b++) { for (let a = -R; a <= R; a++) { const q = (j + b) * TW + i + a; if (thin[q] !== undefined) { thin[q] = max(thin[q], k * max(0, 1 - hypot(a, b) / (R + .9))); } } }
  });
  /* where feet and wheels keep the snow down */
  const tread = (x, z, w, k) => { const R = Math.ceil((w + .6) * 2), u = (x - X0) * 2 - .5, v = (z - Z0) * 2 - .5, i = Math.round(u), j = Math.round(v);
    for (let b = -R; b <= R; b++) { for (let a = -R; a <= R; a++) { const q = (j + b) * TW + i + a, d = hypot(i + a - u, j + b - v) / 2, g = k * clamp((w + .45 - d) / .7, 0, 1); if (g > worn[q]) { worn[q] = g; } } } };
  A.ways.forEach(y => { for (let i = 0; i < y.p.length - 1; i++) { const [a, b] = [y.p[i], y.p[i + 1]], n = max(1, Math.ceil(hypot(b[0] - a[0], b[1] - a[1]) * 3)); for (let k = 0; k <= n; k++) { tread(mix(a[0], b[0], k / n), mix(a[1], b[1], k / n), y.w, y.k); } } });
  YARDS.forEach(y => tread(y[0], y[1], y[2], y[3]));
  const out = new Uint8Array(TW * TH * 4); thin.forEach((v, i) => { out[i * 4] = min(1, v) * 255; out[i * 4 + 1] = min(1, worn[i]) * 255; });
  return {kinds, cover: out};
}
/* the yards where the snow is trodden: [x, z, how wide, how much]; buildings() adds to them */
const YARDS = [];

/* ------------------------------------------------------------ the light of each hour */
/* az: where the light comes from (degrees from north, eastward), el: how high; the colours are linear light */
const HOURS = {
  dawn:  {name: "Dawn",  az: 78,  el: 14, sun: [2.70, 1.46, .86], sky: [.17, .23, .40], gnd: [.13, .10, .10], fog: [.150, .140, .185], lamp: .50, exp: 1.08, mist: 1.0},
  day:   {name: "Day",   az: 292, el: 42, sun: [2.25, 2.08, 1.80], sky: [.30, .37, .48], gnd: [.15, .14, .12], fog: [.175, .205, .245], lamp: .08, exp: .98, mist: .30},
  dusk:  {name: "Dusk",  az: 280, el: 12, sun: [3.05, 1.62, .74], sky: [.098, .200, .400], gnd: [.060, .058, .090], fog: [.020, .027, .050], lamp: 1.2, exp: .80, mist: .42},
  night: {name: "Night", az: 318, el: 38, sun: [.34, .46, .74], sky: [.040, .058, .112], gnd: [.016, .020, .034], fog: [.0062, .0088, .0165], lamp: 1.45, exp: 1.42, mist: .60}
};
let hour = "dusk", light = null, from = null, turned = 1, cold = 1, coldTo = 1, shadeKey = "";
function lightNow(){  /* between two hours the sun goes the short way round, never through the ground */
  if (turned >= 1) { return HOURS[hour]; }
  const a = from, b = HOURS[hour], t = ease(turned), turn = ((b.az - a.az + 540) % 360) - 180, o = {az: a.az + turn * t, el: mix(a.el, b.el, t)};
  ["sun", "sky", "gnd", "fog"].forEach(k => { o[k] = mix3(a[k], b[k], t); }); ["lamp", "exp", "mist"].forEach(k => { o[k] = mix(a[k], b[k], t); });
  return o;
}
const sunDir = l => { const a = l.az * PI / 180, e = l.el * PI / 180; return [sin(a) * cos(e), sin(e), -cos(a) * cos(e)]; };

/* ------------------------------------------------------------ the scene */
let P = {}, T = {}, M = {}, FB = null, roadLen = 0;
function makeScene(files){
  const [data, groundPic, grainPic] = files;
  land = data;
  const quad = ["aPos"];
  P = {normal: program(S.pass, S.normal, quad), shade: program(S.pass, S.shade, quad), ground: program(S.groundV, S.groundF, quad), water: program(S.waterV, S.waterF, ["aPos", "aFlow", "aAt"]),
    tree: program(S.treeV, S.treeF, ["aPos", "aNor", "iAt", "iHow"]), hall: program(S.hallV, S.hallF, ["aPos", "aNor", "aCol"]), road: program(S.roadV, S.roadF, ["aPos", "aNext", "aAt", "aTint"]),
    puff: program(S.puffV, S.puffF, ["aPos", "iAt", "iHow"]), cloud: program(S.cloudV, S.cloudF, quad), flake: program(S.flakeV, S.flakeF, quad)};
  const parts = new Float32Array(land.high.length * 2); land.high.forEach((h, i) => { parts[i * 2] = Math.round(h * 16) / 16; parts[i * 2 + 1] = h - parts[i * 2]; });
  T.high = texture({fmt: gl.RG16F, w: land.w, h: land.h, ch: gl.RG, type: gl.FLOAT, data: parts});
  T.ground = texture({img: groundPic, mip: true}); T.grain = texture({img: grainPic}); T.noise = noiseTexture();
  const big = grainPic.width; T.normal = texture({fmt: gl.RGBA8, w: big, h: grainPic.height, ch: gl.RGBA, type: gl.UNSIGNED_BYTE, mip: true, later: true}); T.normalSize = [big, grainPic.height];
  T.shade = texture({fmt: gl.RGBA8, w: TW, h: TH, ch: gl.RGBA, type: gl.UNSIGNED_BYTE});
  M.quad = mesh([[0, 2, 2, 0, buffer([-1, -1, 1, -1, -1, 1, 1, 1])]]);
  const small = min(screen.width, screen.height) < 500;
  M.ground = small ? groundMesh(480, 360) : groundMesh(640, 480); M.water = waterMesh();
  const lamps = [], smokes = [];
  M.hall = buildings(lamps, smokes);
  const here = D.here; if (here) { lamps.push([here.x, ground(here.x, here.y) + 1.2, here.y, 5.2, 1.5]); }
  const wood = forest(); T.trees = texture({fmt: gl.RGBA8, w: TW, h: TH, ch: gl.RGBA, type: gl.UNSIGNED_BYTE, data: wood.cover});
  /* every tile's stand of each kind, near and far; a broad tree also stands bare, for the cold */
  const shapes = treeMeshes().map(q => q.map(v => ({n: v.length / 6, b: buffer(v)}))), lots = tiles.map(() => [[], [], [], [], [], []]);
  wood.kinds.forEach((k, i) => { for (let q = 0; q < k.length; q += 6) { lots[tileAt(k[q], k[q + 2])][i].push(k[q], k[q + 1], k[q + 2], k[q + 3], k[q + 4], k[q + 5]); } });
  M.trees = [[0], [1], [1, 1], [2], [3], [4], [5]].map(([kind, bare]) => ({kind, bare, lots: lots.map((l, t) => { if (!l[kind].length) { return null; } const at = l[kind].b || (l[kind].b = buffer(l[kind]));
    return {t: tiles[t], count: l[kind].length / 6, v: shapes[bare ? 3 : kind].map(q => ({n: q.n, v: mesh([[0, 3, 6, 0, q.b], [1, 3, 6, 3, q.b], [2, 3, 6, 0, at, 1], [3, 3, 6, 3, at, 1]])}))}; }).filter(Boolean)}));
  /* the lamps' light on the ground, painted once */
  const gw = SX, gh = SZ, glow = new Uint8Array(gw * gh * 4);
  lamps.forEach(([x, , z, r, k]) => { const R = r * 2.1, i0 = floor((x - X0) * 1), j0 = floor((z - Z0) * 1);
    for (let j = floor(-R); j <= R; j++) { for (let i = floor(-R); i <= R; i++) { const q = ((j0 + j) * gw + i0 + i) * 4, d = hypot(i, j) / R; if (d < 1 && glow[q] !== undefined) { const v = k * Math.pow(1 - d, 2.2) * 120; glow[q] = min(255, glow[q] + v); glow[q + 1] = min(255, glow[q + 1] + v * .46); glow[q + 2] = min(255, glow[q + 2] + v * .15); } } } });
  T.glow = texture({fmt: gl.RGBA8, w: gw, h: gh, ch: gl.RGBA, type: gl.UNSIGNED_BYTE, data: glow});
  const disc = buffer([-1, -1, 1, -1, -1, 1, 1, 1]), inst = (rows) => { const b = buffer(rows.flat()); return {n: rows.length, v: mesh([[0, 2, 2, 0, disc], [1, 4, 8, 0, b, 1], [2, 4, 8, 4, b, 1]])}; };
  M.lamps = inst(lamps.map(([x, y, z, r, k]) => [x, y, z, r * .78, 1.0 * k * .55, .47 * k * .55, .15 * k * .55, 0]));
  M.smoke = inst(smokes.flatMap((p, i) => [0, 1, 2, 3, 4, 5].map(j => [p[0], p[1], p[2], 1.25, 1, (j / 6 + i * .13) % 1, 1, 1])));
  const sheet = y => [30, y, -40, 275, y, -40, 30, y, 122, 275, y, 122]; M.cloud = [12.6, 13.9, 15.2, 16.5].map(y => mesh([[0, 3, 3, 0, buffer(sheet(y))]]));
  const r = dice(23); M.flake = {n: 1400, v: mesh([[0, 3, 3, 0, buffer(Float32Array.from({length: 4200}, () => r()))]])};
  layRoad();
  FB = gl.createFramebuffer();
  pass(P.normal, T.normal, ...T.normalSize); gl.bindTexture(gl.TEXTURE_2D, T.normal); gl.generateMipmap(gl.TEXTURE_2D);
}
const UNITS = {uHigh: "high", uGrain: "grain", uShade: "shade", uNoise: "noise", uGlow: "glow", uGround: "ground", uNormal: "normal", uTrees: "trees"};
let W = {};  /* this frame's uniforms */
function use(prog, extra){
  gl.useProgram(prog.p); const all = Object.assign({}, W, extra); let unit = 0;
  Object.keys(prog.u).forEach(k => { const u = prog.u[k];
    if (UNITS[k]) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, all["no" + k] ? null : T[UNITS[k]]); gl.uniform1i(u, unit++); return; }
    const v = all[k]; if (v === undefined) { return; }
    if (typeof v === "number") { gl.uniform1f(u, v); } else if (v.length === 16) { gl.uniformMatrix4fv(u, false, v); } else if (v.length === 4) { gl.uniform4fv(u, v); } else if (v.length === 3) { gl.uniform3fv(u, v); } else { gl.uniform2fv(u, v); } });
}
function pass(prog, target, w, h){
  gl.bindFramebuffer(gl.FRAMEBUFFER, FB); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, target, 0); gl.viewport(0, 0, w, h);
  gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); use(prog, {uExt: A.extent, uGrainK: A.grain, ["no" + (target === T.shade ? "uShade" : "uNormal")]: 1});
  gl.bindVertexArray(M.quad); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
}

/* ------------------------------------------------------------ the camera */
const HOME = Object.assign({}, A.camera, {at: A.camera.at.slice()});
const cam = {x: HOME.at[0], z: HOME.at[1], d: HOME.dist, pitch: HOME.pitch, yaw: 0}, aim = Object.assign({}, cam);
let wide = 1, tall = 1, big = false, eye = [0, 0, 0], right = [1, 0, 0], upv = [0, 1, 0], fwd = [0, 0, -1], vp = null, sway = 0, lookY = 3;
const aspect = () => wide / tall;
/* the still map shows the middle of a 4:3 picture: wider than that, the same width of country; narrower, the same height */
const half = () => { const t = tan(HOME.fov * PI / 360); return aspect() >= 4 / 3 ? t * (4 / 3) / aspect() : t; };
function look(){
  const p = cam.pitch * PI / 180, y = (cam.yaw + sway) * PI / 180, h = half(), n = max(1.2, cam.d * .06), f = cam.d * 2 + 900;
  lookY = clamp(mix(3, ground(cam.x, cam.z), clamp((420 - cam.d) / 260, 0, 1)), 0, 40);
  const at = [cam.x, lookY, cam.z]; eye = [at[0] + cam.d * sin(y) * cos(p), at[1] + cam.d * sin(p), at[2] + cam.d * cos(y) * cos(p)];
  const floorY = ground(eye[0], eye[2]) + 6; if (eye[1] < floorY) { eye[1] = floorY; }
  fwd = norm([at[0] - eye[0], at[1] - eye[1], at[2] - eye[2]]); right = norm(cross(fwd, [0, 1, 0])); upv = cross(right, fwd);
  const V = new Float32Array([right[0], upv[0], -fwd[0], 0, right[1], upv[1], -fwd[1], 0, right[2], upv[2], -fwd[2], 0, -dot(right, eye), -dot(upv, eye), dot(fwd, eye), 1]);
  const Q = new Float32Array([1 / (h * aspect()), 0, 0, 0, 0, 1 / h, 0, 0, 0, 0, -(f + n) / (f - n), -1, 0, 0, -2 * f * n / (f - n), 0]);
  vp = mul(Q, V);
}
/* a point of the country on the frame, in CSS pixels; w is how far off it is (negative behind the eye) */
function onScreen(x, y, z){
  const m = vp, w = m[3] * x + m[7] * y + m[11] * z + m[15];
  return {x: ((m[0] * x + m[4] * y + m[8] * z + m[12]) / w * .5 + .5) * wide, y: (.5 - (m[1] * x + m[5] * y + m[9] * z + m[13]) / w * .5) * tall, w};
}
function ray(px, py){ const h = half(), a = (px / wide * 2 - 1) * h * aspect(), b = (1 - py / tall * 2) * h; return norm([0, 1, 2].map(i => fwd[i] + right[i] * a + upv[i] * b)); }
const onPlane = (px, py, y) => { const r = ray(px, py), t = (y - eye[1]) / min(-.02, r[1]); return [eye[0] + r[0] * t, eye[2] + r[2] * t]; };
function onGround(px, py){ const r = ray(px, py); let t = max(0, (72 - eye[1]) / min(-.02, r[1])); for (let i = 0; i < 400; i++) { const x = eye[0] + r[0] * t, y = eye[1] + r[1] * t, z = eye[2] + r[2] * t, g = max(0, ground(x, z)); if (y <= g + .1) { return [x, g, z]; } t += max(.25, (y - g) * .45); } return null; }
const CLOSE = 30;  /* the nearest the eye comes */
const far = () => { const a = aspect(); return big && a < 1 ? HOME.dist * clamp(1.05 / a, 1, 1.75) : HOME.dist * 1.04; };
function tame(c){
  c.d = clamp(c.d, CLOSE, far()); c.pitch = clamp(c.pitch, 24, 86);
  const k = clamp(1 - c.d / HOME.dist, 0, 1), mx = mix(30, 225, k), up = mix(20, 128, k), dn = mix(26, 168, k);
  c.x = clamp(c.x, HOME.at[0] - mx, HOME.at[0] + mx); c.z = clamp(c.z, HOME.at[1] - up, HOME.at[1] + dn);
}
let flight = null;
function fly(to, secs){
  tame(to); to.yaw = cam.yaw + (((to.yaw - cam.yaw) % 360 + 540) % 360) - 180;
  if (calm()) { Object.assign(cam, to); Object.assign(aim, to); flight = null; wake(); return; }
  const a = Object.assign({}, cam), go = hypot(to.x - a.x, to.z - a.z); flight = {a, b: Object.assign({}, a, to), t: 0, secs: secs || clamp(.9 + go / 220 + abs(Math.log(to.d / a.d)) * .45, .9, 2.6), hop: clamp(go / 260, 0, .55)}; wake();
}
const homeView = () => { const a = aspect(); return big && a < 1 ? {x: 243, z: 132, d: HOME.dist * clamp(1.05 / a, 1, 1.75), pitch: 60, yaw: 0} : {x: HOME.at[0], z: HOME.at[1], d: HOME.dist, pitch: HOME.pitch, yaw: 0}; };

/* ------------------------------------------------------------ the names and the card */
const byId = {}, tags = [];
/* near: how close the eye must be before a name is worth saying. A place is always worth it; a point of interest
   (places.json → sights) and the places inside others come up as the reader comes down to them */
const NEAR = 250;
const RANK = {house: 5, village: 5, city: 6, ford: 5, landing: 4, mill: 4, marsh: 4, region: 3, forest: 3.5, mountains: 3.6, river: 3, road: 1, stair: 1.5};
function makeNames(){
  D.places.concat((D.sights || []).map(p => Object.assign(p, {sight: 1, marker: 1, on: 1}))).forEach(p => { byId[p.id] = p;
    if (p.draw === 0) { p.near = p.near || 190; }
    const b = el(p.on ? "button" : "span", "mk " + (p.marker ? "pt" : p.style) + (p.sight ? " sight" : "") + (p.big ? " big" : "") + (p.been ? " been" : "") + (p.on ? "" : " faint"));
    if (p.on) { b.type = "button"; b.setAttribute("aria-haspopup", "dialog"); b.addEventListener("click", e => { if (moved) { return; } e.stopPropagation(); open(p); }); }
    b.appendChild(el("b", "", p.label || p.name)); names.appendChild(b);
    /* a name stands clear above what it names; only the tallest are met partway up */
    const top = M.hall.tops[p.id] || 1.2; tags.push({p, b, y: p.marker ? (top > 6 ? top * .62 : top) + .5 : 1.5, near: p.near || (p.sight ? NEAR : 1e9), rank: p.sight ? 1 + (p.near ? .5 : 0) : p.draw === 0 ? 2.2 : (RANK[p.kind] || 2) + (p.been ? .5 : 0), w: 0, h: 0, on: null});
  });
  if (D.here) { const b = el("button", "mk me"); b.type = "button"; b.setAttribute("aria-haspopup", "dialog"); b.setAttribute("aria-label", "Darrow, " + D.here.where);
    if (D.here.face) { const i = el("img"); i.src = D.here.face; i.alt = ""; i.draggable = false; b.appendChild(i); } b.appendChild(el("b", "", "Darrow"));
    b.addEventListener("click", e => { if (moved) { return; } e.stopPropagation(); open({id: "", me: 1, name: "Darrow", sub: D.here.where, desc: D.here.now, x: D.here.x, y: D.here.y, on: 1, img: D.here.img, links: D.here.links}); });
    names.appendChild(b); tags.push({p: {id: "", x: D.here.x, y: D.here.y, marker: 1}, b, y: .6, near: 1e9, rank: 99, me: 1, w: 0, h: 0, on: null}); }
}
/* the distance the story gives: a day by ox-cart, or two, or half of one, whichever fits the corner of the frame */
const rule = el("div", "map-scale"), ruleB = el("b"), RULES = [[1, "a day by ox-cart"], [2, "two days by ox-cart"], [.5, "half a day by ox-cart"], [.25, "a few hours by ox-cart"]]; let ruled = "";
function setRule(){
  const px = tall / 2 / (cam.d * half()) * A.day, k = RULES.find(q => q[0] * px > 50 && q[0] * px < min(210, wide * .46)), say = k ? k[1] + "|" + Math.round(k[0] * px) : "";
  if (say === ruled) { return; } ruled = say; rule.classList.toggle("out", !k); if (k) { rule.style.width = Math.round(k[0] * px) + "px"; ruleB.textContent = k[1]; }
}
const measure = () => tags.forEach(t => { t.w = t.b.offsetWidth; t.h = t.b.offsetHeight; });
function hidden(x, y, z){ for (let i = 1; i < 22; i++) { const k = i / 22 * min(1, 90 / hypot(eye[0] - x, eye[2] - z)), a = x + (eye[0] - x) * k, b = z + (eye[2] - z) * k; if (ground(a, b) > y + (eye[1] - y) * k + .8) { return true; } } return false; }
function setNames(){
  const taken = [], order = tags.slice().sort((a, b) => (b.p === shown) - (a.p === shown) || b.rank - a.rank);
  order.forEach(t => { let {x, y} = t.p; if (t.me && road.t < 1) { const q = spot(road.t); x = q[0]; y = q[2]; }
    const g = level(x, y) + t.y, s = onScreen(x, g, y), w = t.w, h = t.h, X = t.me ? s.x - 21 : t.p.marker || s.x < 0 || s.x > wide ? s.x - w / 2 : clamp(s.x - w / 2, 8, wide - w - 8), Y = t.me ? s.y - 50 : t.p.marker ? s.y - h : s.y - h / 2;
    let ok = (cam.d < t.near || t.p === shown) && s.w > 0 && s.x > -40 && s.x < wide + 40 && s.y > -10 && s.y < tall + 40;
    if (ok && !t.me && !calmScene && hidden(x, g, y)) { ok = false; }
    if (ok && !t.me && (X < 2 || X + w > wide - 2 || Y < 2 || Y + h > tall - 2)) { ok = false; }
    const box = [X - 3, Y + 2, X + (t.me ? 42 : w) + 3, Y + (t.p.marker && !t.me ? h - 8 : h) - 1];
    if (ok && taken.some(o => box[0] < o[2] && box[2] > o[0] && box[1] < o[3] && box[3] > o[1])) { ok = false; }
    if (t.me) { t.b.classList.toggle("left", s.x + 104 > wide); }
    if (ok) { taken.push(box); t.b.style.transform = "translate(" + X.toFixed(1) + "px," + Y.toFixed(1) + "px)"; }
    if (ok !== t.on) { t.on = ok; t.b.classList.toggle("out", !ok); }
  });
}
let shown = null, calmScene = false;
const card = el("div", "map-card"); card.hidden = true; card.setAttribute("role", "dialog"); card.setAttribute("aria-label", "A place on the map");
function open(p, quiet){
  if (!big && wide < 520) { grow(true); }  /* a small frame has no room for a card */
  halt(); shown = p; card.textContent = ""; card.hidden = false; card.scrollTop = 0;
  const x = el("button", "map-x"); x.type = "button"; x.setAttribute("aria-label", "Close"); x.textContent = "×"; x.addEventListener("click", () => { shut(); stage.focus({preventScroll: true}); });
  if (p.img) { const i = el("img", "map-pic"); i.src = p.img; i.alt = p.alt || ""; i.loading = "lazy"; if (p.focus) { i.style.objectPosition = p.focus; } card.appendChild(i); }
  card.appendChild(x);
  const b = el("div", "map-say"); b.appendChild(el("p", "lbl", p.me ? "Where he is" : p.sight ? "On the way" : p.id === (D.here || {}).place ? "He is here" : p.been ? "He has been here" : "Not yet reached"));
  b.appendChild(el("h3", "", p.name)); if (p.sub) { b.appendChild(el("p", "m", p.sub)); } if (p.desc) { b.appendChild(el("p", "", p.desc)); }
  const l = el("p", "map-links"); (p.links || []).forEach(k => { const a = el("a", "", k.t); a.href = k.href; l.appendChild(a); }); if (l.childNodes.length) { b.appendChild(l); }
  card.appendChild(b); tags.forEach(t => t.b.classList.toggle("sel", t.p === p));
  const near = p.sight ? (p.kind === "riverline" ? 95 : 66) : p.draw === 0 && p.kind !== "tower" ? 70 : p.marker || p.me ? ({city: 105, tower: 105, house: 96, mill: 76, landing: 82, ford: 88}[p.kind] || 90) : p.kind === "mountains" ? 420 : 300, side = card.offsetWidth < wide * .6;
  /* the place comes to the open part of the frame: beside the card on a wide one, above it on a phone */
  const d = clamp(near * (aspect() < 1 ? 1.25 : 1), CLOSE, far()), k = d * half();
  fly({x: p.x - (side ? k * aspect() * .30 : 0), z: p.y + (side ? 0 : k * .42), d, pitch: p.kind === "house" ? 34 : p.marker || p.me ? 40 : 50, yaw: p.marker ? clamp((p.x - 220) * -.10, -16, 16) : 0});
  if (!quiet) { x.focus({preventScroll: true}); }
}
function shut(){ if (!shown) { return; } shown = null; card.hidden = true; tags.forEach(t => t.b.classList.remove("sel")); wake(); }

/* ------------------------------------------------------------ the road */
/* road.t: how much of it is walked, 0 at its first step and 1 where he is now */
const road = {t: 1, play: false, pts: [], stops: [], legs: []};
function curve(p, step){  /* through every point, evenly spaced */
  const out = []; for (let i = 0; i < p.length - 1; i++) { const a = p[max(i - 1, 0)], b = p[i], c = p[i + 1], d = p[min(i + 2, p.length - 1)], n = max(1, Math.ceil(hypot(c[0] - b[0], c[1] - b[1]) / step));
    for (let k = 0; k < n; k++) { const t = k / n, f = j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t); out.push([f(0), f(1)]); } }
  out.push(p[p.length - 1].slice(0, 2)); return out;
}
function layRoad(){
  const v = []; let s = 0; road.pts = []; road.stops = []; road.legs = [];
  D.legs.forEach((l, li) => { const c = curve(l.p, .8), start = s; let last = null;
    c.forEach((q, i) => { if (i) { s += hypot(q[0] - c[i - 1][0], q[1] - c[i - 1][1]); } road.pts.push([q[0], level(q[0], q[1]) + .42, q[1], s, li]); });
    l.stops.forEach(st => { let best = 1e9, at = 0; road.pts.forEach(q => { if (q[4] === li) { const d = hypot(q[0] - byX(st)[0], q[2] - byX(st)[1]); if (d < best - .01) { best = d; at = q[3]; } } }); road.stops.push({id: st, s: at, leg: li}); });
    road.legs.push({a: start, b: s, leg: l}); last = l; });
  roadLen = s || 1;
  D.legs.forEach((l, li) => { const p = road.pts.filter(q => q[4] === li), c = hex(l.tint), now = li === D.legs.length - 1 ? 1 : 0;
    for (let i = 0; i < p.length - 1; i++) { const a = p[i], b = p[i + 1], n = p[min(i + 2, p.length - 1)], e = i + 2 < p.length ? n : [2 * b[0] - a[0], b[1], 2 * b[2] - a[2]];
      const V = (q, nx, side) => v.push(q[0], q[1], q[2], nx[0], nx[1], nx[2], q[3] / roadLen, q[3], side, ...c, now); V(a, b, -1); V(a, b, 1); V(b, e, -1); V(b, e, -1); V(a, b, 1); V(b, e, 1); } });
  const buf = buffer(v); M.road = {n: v.length / 13, v: mesh([[0, 3, 13, 0, buf], [1, 3, 13, 3, buf], [2, 3, 13, 6, buf], [3, 4, 13, 9, buf]])};
}
const byX = id => { const p = D.places.find(q => q.id === id); return [p.x, p.y]; };
function spot(t){ const s = clamp(t, 0, 1) * roadLen, p = road.pts; let i = 0, j = p.length - 1; while (j - i > 1) { const m = (i + j) >> 1; if (p[m][3] <= s) { i = m; } else { j = m; } }
  const k = clamp((s - p[i][3]) / (p[j][3] - p[i][3] || 1), 0, 1); return [mix(p[i][0], p[j][0], k), mix(p[i][1], p[j][1], k), mix(p[i][2], p[j][2], k), p[i][4]]; }
/* the year along the road: [leg, how far along it, the cold, its word] */
function season(t){ const s = t * roadLen, m = D.seasons.map(q => { const l = road.legs[min(q[0], road.legs.length) - 1]; return [mix(l.a, l.b, q[1]), q[2], q[3]]; }); let i = 0; while (i < m.length - 1 && m[i + 1][0] <= s + 1e-6) { i++; }
  const a = m[i], b = m[min(i + 1, m.length - 1)], k = b[0] > a[0] ? clamp((s - a[0]) / (b[0] - a[0]), 0, 1) : 0; return {cold: mix(a[1], b[1], k), word: a[2]}; }
const bar = el("div", "map-bar"), playB = el("button", "map-play"), slide = el("input"), told = el("p", "map-told"), track = el("div", "map-track");
function makeRoad(){
  playB.type = "button"; slide.type = "range"; slide.min = 0; slide.max = 1000; slide.value = 1000; slide.setAttribute("aria-label", "The road so far"); told.setAttribute("aria-live", "off");
  road.legs.forEach(l => { const i = el("i"); i.style.left = l.a / roadLen * 100 + "%"; i.style.width = (l.b - l.a) / roadLen * 100 + "%"; i.style.background = l.leg.tint; track.appendChild(i); });
  road.stops.forEach(s => { const i = el("u"); i.style.left = s.s / roadLen * 100 + "%"; track.appendChild(i); });
  const row = el("div", "map-line"); track.appendChild(slide); row.append(playB, track); bar.append(row, told);
  playB.addEventListener("click", () => { if (road.play) { halt(); } else { walk(); } });
  slide.addEventListener("input", () => { halt(); shut(); road.t = slide.value / 1000; follow(false); tell(); wake(); });
  tell();
}
function tell(){
  const s = road.t * roadLen, l = road.legs.find(q => s <= q.b + .001) || road.legs[road.legs.length - 1], near = road.stops.filter(q => q.s <= s + 3 && s - q.s < 1e9).pop(), y = season(road.t), p = near && D.places.find(q => q.id === near.id);
  const away = near ? s - near.s : 0, done = road.t >= .9995, where = done && D.here ? D.here.place_name : p ? (away < 9 ? p.label : "Past " + p.label.replace(/^The /, "the ")) : "";
  told.textContent = ""; const b = el("b", "", l.leg.name); b.style.color = l.leg.tint; told.append(b, el("span", "", where), el("i", "", y.word));
  coldTo = y.cold; slide.value = Math.round(road.t * 1000); slide.setAttribute("aria-valuetext", [l.leg.name, where, y.word].join(", "));
  track.style.setProperty("--t", road.t * 100 + "%"); playB.innerHTML = road.play ? '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 2.5h3v11H4zM9 2.5h3v11H9z"/></svg>' : '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 2l10 6-10 6z"/></svg>';
  playB.setAttribute("aria-label", road.play ? "Stop" : "Walk the road so far"); playB.title = road.play ? "Stop" : "Walk the road so far";
}
function follow(now){  /* the eye goes with him, a little ahead of where he is bound */
  const q = spot(road.t), n = spot(min(1, road.t + .03)), turn = clamp((n[0] - q[0]) * 1.3, -26, 26);
  aim.x = q[0] * .7 + n[0] * .3; aim.z = q[2] * .7 + n[2] * .3 + 3; aim.d = (aspect() < 1 ? 235 : 190); aim.pitch = 44; aim.yaw = turn; flight = null; tame(aim); if (now || calm()) { Object.assign(cam, aim); }
}
function walk(){ shut(); if (road.t > .995) { road.t = 0; } road.play = true; chasing = true; idle = 0; tell(); wake(); }
function halt(){ if (road.play) { road.play = false; tell(); } }

/* ------------------------------------------------------------ the hands on it */
const ctl = el("div", "map-ctl"), hoursBox = el("div", "map-hours"), rose = el("button", "map-rose");
const ICON = {dawn: '<path d="M2 12h12M4.6 12a3.4 3.4 0 0 1 6.8 0M8 3v3M3.2 6.2l1.6 1.6M12.8 6.2l-1.6 1.6"/>', day: '<circle cx="8" cy="8" r="3"/><path d="M8 1.6v1.8M8 12.6v1.8M1.6 8h1.8M12.6 8h1.8M3.5 3.5l1.2 1.2M11.3 11.3l1.2 1.2M12.5 3.5l-1.2 1.2M4.7 11.3l-1.2 1.2"/>', dusk: '<path d="M2 11h12M5 13.6h6M4.6 11a3.4 3.4 0 0 1 6.8 0M8 2.4v3.4M6.4 4.4L8 6l1.6-1.6"/>', night: '<path d="M13 9.8A5.6 5.6 0 0 1 6.2 3 5.6 5.6 0 1 0 13 9.8z"/>',
  grow: '<path d="M1.8 5.8v-4h4M10.2 1.8h4v4M14.2 10.2v4h-4M5.8 14.2h-4v-4"/>', shrink: '<path d="M5.8 1.8v4h-4M14.2 5.8h-4v-4M10.2 14.2v-4h4M1.8 10.2h4v4"/>', nearer: '<path d="M8 3v10M3 8h10"/>', farther: '<path d="M3 8h10"/>'};
const icon = k => '<svg viewBox="0 0 16 16" aria-hidden="true">' + ICON[k] + "</svg>";
let growB = null;
function makeControls(){
  const add = (k, label, fn) => { const b = el("button"); b.type = "button"; b.innerHTML = icon(k); b.title = label; b.setAttribute("aria-label", label); b.addEventListener("click", fn); ctl.appendChild(b); return b; };
  growB = add("grow", "Open the map to the whole screen", () => grow(!big));
  add("nearer", "Closer", () => { halt(); fly(Object.assign({}, cam, {d: cam.d / 1.6})); }); add("farther", "Farther", () => { halt(); fly(Object.assign({}, cam, {d: cam.d * 1.6})); });
  hoursBox.setAttribute("role", "group"); hoursBox.setAttribute("aria-label", "The hour");
  Object.keys(HOURS).forEach(h => { const b = el("button"); b.type = "button"; b.innerHTML = icon(h); b.title = HOURS[h].name; b.setAttribute("aria-label", HOURS[h].name); b.setAttribute("aria-pressed", h === hour); b.addEventListener("click", () => setHour(h)); hoursBox.appendChild(b); });
  rose.type = "button"; rose.title = "The whole country, north up"; rose.setAttribute("aria-label", "The whole country, north up");
  rose.innerHTML = '<svg viewBox="-20 -20 40 40" aria-hidden="true"><circle r="13"/><path class="d" d="M0 -13L3 0 0 13 -3 0zM-13 0L0 3 13 0 0 -3z"/><path class="l" d="M0 -13L3 0H0zM13 0L0 3V0zM0 13L-3 0H0zM-13 0L0 -3V0z"/><path class="n" d="M0 -18.5L2.6 -13.5H-2.6z"/></svg>';
  rose.addEventListener("click", () => { halt(); shut(); fly(homeView()); });
}
function setHour(h){ if (h === hour) { return; } from = lightNow(); hour = h; turned = calm() ? 1 : 0; [...hoursBox.children].forEach((b, i) => b.setAttribute("aria-pressed", Object.keys(HOURS)[i] === h)); wake(); }
function grow(on){
  if (on === big) { return; } big = on; view.classList.toggle("whole", on); document.documentElement.classList.toggle("map-open", on);
  growB.innerHTML = icon(on ? "shrink" : "grow"); const l = on ? "Close the map" : "Open the map to the whole screen"; growB.title = l; growB.setAttribute("aria-label", l);
  if (on) { view.setAttribute("role", "dialog"); view.setAttribute("aria-modal", "true"); view.setAttribute("aria-label", "The map"); try { history.pushState({map: 1}, ""); } catch (e) { /* no history to keep */ } }
  else { ["role", "aria-modal", "aria-label"].forEach(a => view.removeAttribute(a)); shut(); if (history.state && history.state.map) { history.back(); } }
  size(); if (!shown) { Object.assign(cam, homeView()); Object.assign(aim, cam); flight = null; } wake();
}
const held = new Map(); let grab = null, moved = false, slip = [0, 0], chasing = false, lastTap = 0;
const pt = e => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
const loose = () => big || cam.d < HOME.dist * .86;  /* close up, or on the whole screen, one finger moves the map; else it scrolls the page */
function regrab(){
  const h = [...held.values()]; slip = [0, 0]; if (!h.length) { grab = null; return; }
  const a = h[0].at, b = h[1] && h[1].at, m = b ? [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] : a, g = onGround(m[0], m[1]);
  grab = {m, y: g ? g[1] : 2, d: cam.d, yaw: cam.yaw, pitch: cam.pitch, span: b ? hypot(a[0] - b[0], a[1] - b[1]) : 0, ang: b ? Math.atan2(b[1] - a[1], b[0] - a[0]) : 0}; look(); grab.at = onPlane(m[0], m[1], grab.y);
}
function pull(m){  /* the ground taken hold of stays under the finger */
  look(); const p = onPlane(m[0], m[1], grab.y), dx = grab.at[0] - p[0], dz = grab.at[1] - p[1]; if (hypot(dx, dz) < 260) { cam.x += dx; cam.z += dz; } tame(cam); return [dx, dz];
}
function hands(){
  stage.addEventListener("pointerdown", e => {
    if (e.target.closest(".map-ctl,.map-hours,.map-rose,.map-card")) { return; }
    if (!held.size) { moved = false; } if (e.pointerType === "mouse" && e.button === 1) { return; }
    held.set(e.pointerId, {at: pt(e), from: pt(e), turn: e.button === 2 || e.shiftKey || e.ctrlKey, touch: e.pointerType !== "mouse"}); flight = null; chasing = false; regrab(); wake();
  });
  window.addEventListener("pointermove", e => {
    const q = held.get(e.pointerId); if (!q || !grab) { return; } const was = q.at; q.at = pt(e);
    if (!moved) { if (held.size < 2 && hypot(q.at[0] - q.from[0], q.at[1] - q.from[1]) < 6) { return; } moved = true; halt(); view.classList.add("dragging"); }
    const h = [...held.values()];
    if (h.length > 1) {
      const a = h[0].at, b = h[1].at, m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], span = hypot(a[0] - b[0], a[1] - b[1]), ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
      cam.d = grab.d * grab.span / max(20, span); let da = (ang - grab.ang) * 180 / PI; da = ((da + 540) % 360) - 180; const rise = h.every(k => abs(k.at[1] - k.from[1]) > 14 && Math.sign(k.at[1] - k.from[1]) === Math.sign(h[0].at[1] - h[0].from[1])) && abs(span / grab.span - 1) < .14 && abs(da) < 9;
      if (rise) { cam.pitch = grab.pitch + (m[1] - grab.m[1]) * .16; } else if (abs(da) > 6 || grab.turning) { grab.turning = true; cam.yaw = grab.yaw + da; } tame(cam); pull(m);
    } else if (q.turn || (q.touch && !loose())) { cam.yaw += (q.at[0] - was[0]) * .28 * (q.touch && !loose() ? -.5 : -1); if (q.turn) { cam.pitch += (q.at[1] - was[1]) * .22; } tame(cam); }
    else { slip = pull(q.at); }
    Object.assign(aim, cam); idle = 0; wake();
  });
  const lift = e => { if (!held.delete(e.pointerId)) { return; } const s = slip; if (!held.size) { view.classList.remove("dragging"); }
    if (!held.size && !moved && e.type === "pointerup" && !e.target.closest("button")) { const now = performance.now(), p = pt(e); if (now - lastTap < 320) { const g = onGround(p[0], p[1]); if (g) { fly({x: mix(cam.x, g[0], .75), z: mix(cam.z, g[2], .75), d: cam.d / 1.9, pitch: cam.pitch, yaw: cam.yaw}); } lastTap = 0; } else { lastTap = now; if (shown) { shut(); } } }
    regrab(); if (!held.size && e.type === "pointerup" && !calm()) { slip = s; } wake(); };
  window.addEventListener("pointerup", lift); window.addEventListener("pointercancel", lift);
  stage.addEventListener("contextmenu", e => e.preventDefault());
  stage.addEventListener("wheel", e => { if (e.target.closest(".map-card")) { return; } if (!big && !e.ctrlKey && !e.metaKey) { return; } e.preventDefault(); halt(); flight = null; chasing = false; const p = pt(e), g = onGround(p[0], p[1]), d0 = cam.d; cam.d *= exp(clamp(e.deltaY, -160, 160) * (e.ctrlKey ? .009 : .0016)); tame(cam);
    if (g) { const k = 1 - cam.d / d0; cam.x += (g[0] - cam.x) * k; cam.z += (g[2] - cam.z) * k; tame(cam); } Object.assign(aim, cam); idle = 0; wake(); }, {passive: false});
  stage.addEventListener("keydown", e => { if (e.target !== stage) { return; } const s = cam.d * .09, a = cam.yaw * PI / 180, go = (x, z) => fly(Object.assign({}, cam, {x: cam.x + x * cos(a) + z * sin(a), z: cam.z - x * sin(a) + z * cos(a)}), .28);
    const k = {ArrowLeft: () => go(-s, 0), ArrowRight: () => go(s, 0), ArrowUp: () => go(0, -s), ArrowDown: () => go(0, s), "+": () => fly(Object.assign({}, cam, {d: cam.d / 1.3}), .28), "=": () => fly(Object.assign({}, cam, {d: cam.d / 1.3}), .28), "-": () => fly(Object.assign({}, cam, {d: cam.d * 1.3}), .28),
      q: () => fly(Object.assign({}, cam, {yaw: cam.yaw - 20}), .3), e: () => fly(Object.assign({}, cam, {yaw: cam.yaw + 20}), .3), Home: () => fly(homeView())}[e.key]; if (k) { e.preventDefault(); halt(); k(); } });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && (shown || big)) { if (shown) { shut(); } else { grow(false); growB.focus({preventScroll: true}); } }
    if (e.key === "Tab" && big) { const f = [...view.querySelectorAll("button,a[href],input,[tabindex='0']")].filter(n => n.offsetParent && !n.classList.contains("out")), i = f.indexOf(document.activeElement); if (e.shiftKey ? i <= 0 : i === f.length - 1) { e.preventDefault(); f[e.shiftKey ? f.length - 1 : 0].focus(); } } });
  window.addEventListener("popstate", () => { if (big) { grow(false); } });
  /* the places under the map fly there; a second look (the card's link) goes to the Codex */
  document.querySelectorAll("a[data-place]").forEach(a => a.addEventListener("click", e => { const p = byId[a.getAttribute("data-place")]; if (!p || e.ctrlKey || e.metaKey || e.shiftKey) { return; } e.preventDefault(); view.scrollIntoView({block: "nearest", behavior: calm() ? "auto" : "smooth"}); open(p); }));
  /* the still's own anchors (#map-<id>) are for a page without the live map: left in place, the browser would scroll to them after us */
  document.querySelectorAll('[id^="map-"]:not(#map-data)').forEach(e => { const d = e.closest("details"); if (d && location.hash === "#" + e.id) { d.open = false; } e.removeAttribute("id"); });
  const asked = () => { const m = /^#map-(.+)$/.exec(location.hash), p = m && byId[decodeURIComponent(m[1])]; if (p) { if (view.contains(document.activeElement)) { document.activeElement.blur(); } view.scrollIntoView({block: "center"}); open(p, true); } };
  window.addEventListener("hashchange", asked); asked();
}

/* ------------------------------------------------------------ the frame */
let dpr = 1, clock = 0, before = 0, running = 0, idle = 0, seen = true, slow = [], needs = false, shotAt = null;
function size(){
  const r = stage.getBoundingClientRect(); wide = max(1, r.width); tall = max(1, r.height);
  const w = Math.round(wide * dpr), h = Math.round(tall * dpr); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; } measure();
}
function draw(){
  const l = lightNow(), sun = sunDir(l), key = [l.az.toFixed(1), l.el.toFixed(1)].join();
  look();
  const open = l.exp * (1 - .24 * cold * clamp((l.sun[2] - .9) / .9, 0, 1));  /* the eye narrows on snow in full daylight */
  W = {uVP: vp, uEye: eye, uSun: sun, uSunC: l.sun, uSky: l.sky, uGnd: l.gnd, uFog: l.fog, uTime: clock, uCold: cold, uLamp: l.lamp, uExp: open, uMist: l.mist * mix(.65, 1, cold), uExt: A.extent, uGrainK: A.grain};
  if (key !== shadeKey) { shadeKey = key; pass(P.shade, T.shade, TW, TH); }
  gl.viewport(0, 0, canvas.width, canvas.height);
  const bg = l.fog.map(v => { let c = v * open; c = c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14); return Math.pow(clamp(c, 0, 1), 1 / 2.2); }), g = bg[0] * .3 + bg[1] * .59 + bg[2] * .11;
  gl.clearColor(...bg.map(c => mix(g, c, 1.08)), 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND);
  sight(); gl.enable(gl.CULL_FACE); use(P.ground, {uClose: cam.d < 230 ? 1 : 0}); gl.bindVertexArray(M.ground.v); M.ground.parts.forEach((q, i) => { if (tiles[i].seen) { gl.drawElements(gl.TRIANGLES, q[1], gl.UNSIGNED_INT, q[0]); } }); gl.disable(gl.CULL_FACE);
  use(P.hall); gl.bindVertexArray(M.hall.v); gl.drawArrays(gl.TRIANGLES, 0, M.hall.n);
  M.trees.forEach(k => { if ((k.bare && cold < .4) || (k.kind === 1 && !k.bare && cold > .66)) { return; } use(P.tree, {uKind: k.bare ? 3 : k.kind, uBare: k.bare ? 1 : 0});
    k.lots.forEach(l => { if (l.t.seen) { const m = l.v[l.t.far ? 1 : 0]; gl.bindVertexArray(m.v); gl.drawArraysInstanced(gl.TRIANGLES, 0, m.n, l.count); } }); });
  gl.enable(gl.BLEND); gl.depthMask(false);
  gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); use(P.water); gl.bindVertexArray(M.water.v); gl.drawElements(gl.TRIANGLES, M.water.n, gl.UNSIGNED_INT, 0);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); use(P.cloud, {uThick: mix(.30, .62, cold) * smoothD(110, 300)}); M.cloud.forEach(v => { gl.bindVertexArray(v); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); });
  const face = {uRight: right, uUp: upv}; use(P.puff, face); gl.bindVertexArray(M.smoke.v); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, M.smoke.n);
  if (M.road.n && !shotAt) {  /* twice: faint through the trees and the hills, then bright where it can be seen */
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); const o = {uPx: [wide, tall], uWide: clamp(3.1 * Math.pow(HOME.dist / cam.d, .32), 3, 5.4), uDash: clamp(cam.d / 95, 1.5, 6.4), uSeen: road.t, uGone: 1};
    gl.disable(gl.DEPTH_TEST); use(P.road, Object.assign({uDim: .42}, o)); gl.bindVertexArray(M.road.v); gl.drawArrays(gl.TRIANGLES, 0, M.road.n);
    gl.enable(gl.DEPTH_TEST); use(P.road, Object.assign({uDim: 1}, o)); gl.drawArrays(gl.TRIANGLES, 0, M.road.n); }
  gl.blendFunc(gl.ONE, gl.ONE); use(P.puff, face); gl.bindVertexArray(M.lamps.v); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, M.lamps.n);
  if (cold > .45 && !shotAt && !calm()) { gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); use(P.flake, {uAt: [cam.x, lookY + cam.d * .22, cam.z], uSpan: cam.d * .62, uDot: dpr * 1.7}); gl.bindVertexArray(M.flake.v); gl.drawArrays(gl.POINTS, 0, M.flake.n); }
  gl.depthMask(true); gl.bindVertexArray(null);
}
const smoothD = (a, b) => mix(.45, 1, ease(clamp((cam.d - a) / (b - a), 0, 1)));
function step(now){
  running = 0; if (lost || !ready) { return; } const dt = min(.05, (now - before) / 1000 || .016), fresh = now - before < 400; before = now;
  const still_ = calm(); if (!still_) { clock += dt; } idle += dt;
  if (turned < 1) { turned = min(1, turned + dt / 1.5); }
  if (road.play) { road.t = min(1, road.t + dt / clamp(roadLen / 21, 14, 48)); follow(false); if (road.t >= 1) { road.play = false; chasing = true; } tell(); idle = 0; }
  cold += (coldTo - cold) * (still_ ? 1 : 1 - exp(-dt * 2.6)); if (abs(cold - coldTo) < .002) { cold = coldTo; }
  if (flight) { flight.t = min(1, flight.t + dt / flight.secs); const f = flight, k = f.t < .5 ? 4 * f.t ** 3 : 1 - (-2 * f.t + 2) ** 3 / 2; ["x", "z", "pitch", "yaw"].forEach(c => { cam[c] = mix(f.a[c], f.b[c], k); }); cam.d = f.a.d * Math.pow(f.b.d / f.a.d, k) * (1 + f.hop * sin(PI * k)); Object.assign(aim, f.b); if (f.t >= 1) { flight = null; } idle = 0; }
  else if (road.play || chasing) { const k = 1 - exp(-dt * 1.9); ["x", "z", "d", "pitch", "yaw"].forEach(c => { cam[c] += (aim[c] - cam[c]) * k; }); if (!road.play && abs(aim.d - cam.d) < .4 && hypot(aim.x - cam.x, aim.z - cam.z) < .3) { chasing = false; } }
  else if (!held.size && hypot(...slip) > .02) { cam.x += slip[0]; cam.z += slip[1]; slip = slip.map(v => v * exp(-dt * 6)); tame(cam); }
  sway = still_ || big ? sway * .96 : sin(clock * .11) * 2.6 * ease(clamp(idle / 9, 0, 1)) * (held.size ? 0 : 1);
  draw(); setNames(); setRule(); rose.firstChild.style.transform = "rotate(" + (cam.yaw + sway).toFixed(1) + "deg)"; view.classList.toggle("close", loose());
  /* a phone that cannot keep up gets a softer picture, not a slower one */
  if (fresh) { slow.push(dt); if (slow.length > 40) { const m = slow.sort((a, b) => a - b)[20]; slow = []; if (m > .030 && dpr > .9) { dpr = max(.85, dpr * .8); size(); } } }
  const busy = flight || road.play || chasing || held.size || turned < 1 || abs(cold - coldTo) > .002 || hypot(...slip) > .02;
  if (busy || (!still_ && seen && idle < 75)) { running = requestAnimationFrame(step); }  /* left alone a while, it rests */
}
function wake(){ needs = true; if (!busyIdle()) { idle = 0; } if (!running && ready && !lost) { before = performance.now() - 16; running = requestAnimationFrame(step); } }
const busyIdle = () => idle < 75;

async function begin(){
  const files = await Promise.all([country(D.files.land), picture(D.files.ground), picture(D.files.grain)]);
  makeScene(files); stage.tabIndex = 0; stage.setAttribute("role", "group"); stage.setAttribute("aria-label", "The map. Arrow keys move it, plus and minus come closer and go farther, Q and E turn it.");
  dpr = min(2, window.devicePixelRatio || 1); rule.setAttribute("aria-hidden", "true"); rule.append(ruleB); stage.append(canvas, names, rule, hoursBox, rose, ctl, card);
  makeNames(); if (D.legs.length) { makeRoad(); view.append(stage, bar); } else { view.append(stage); } makeControls(); cold = coldTo; size();
  ready = true; draw(); setNames(); setRule(); hands();
  requestAnimationFrame(() => { view.classList.add("live"); if (still) { still.setAttribute("aria-hidden", "true"); still.setAttribute("inert", ""); } view.querySelectorAll(":scope > .map-ctl").forEach(n => { n.hidden = true; }); wake(); });
  if (document.fonts && document.fonts.ready) { document.fonts.ready.then(() => { measure(); wake(); }); }
  new ResizeObserver(() => { size(); wake(); }).observe(stage);
  new IntersectionObserver(es => { seen = es[es.length - 1].isIntersecting; if (seen) { idle = 0; wake(); } }, {threshold: .05}).observe(stage);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) { wake(); } }); window.addEventListener("scroll", () => { if (idle > 5) { idle = 5; } wake(); }, {passive: true});
  canvas.addEventListener("webglcontextlost", e => { e.preventDefault(); lost = true; view.classList.remove("live"); if (big) { grow(false); } if (still) { still.removeAttribute("aria-hidden"); still.removeAttribute("inert"); } view.querySelectorAll(":scope > .map-ctl").forEach(n => { n.hidden = false; }); });
}
/* for the photograph (engine/site/still.js) and the checks: the scene without names, road or snowfall, at a size */
view.unkneeling = {cam, aim, road, tags, open: id => open(byId[id]), hour: setHour, grow, get ready(){ return ready; }, walk, fly, tell,
  still(w, h, o){ shotAt = 1; const keep = [wide, tall, canvas.width, canvas.height]; Object.assign(cam, homeView(), (o || {}).cam); if (o && o.hour) { hour = o.hour; turned = 1; } if (o && o.cold !== undefined) { cold = coldTo = o.cold; } sway = 0; clock = 40; canvas.width = w; canvas.height = h; wide = w; tall = h; draw(); const u = canvas.toDataURL((o || {}).type || "image/png"); [wide, tall, canvas.width, canvas.height] = keep; shotAt = null; return u; }};
const start = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { start.disconnect(); begin().catch(err => { if (window.console) { console.warn("the live map stays still:", err); } }); } }, {rootMargin: "700px"});
start.observe(view);
})();
