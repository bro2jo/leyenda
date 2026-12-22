// Cloth, leather, wood, steel and stone: a height field each, painted once on the GPU into one texture array and turned
// into normals (rg), hollows (b) and tone (a). Nothing is downloaded for them.
import * as THREE from 'three';
export const LAYERS = ['linen', 'wool', 'leather', 'wood', 'mail', 'steel', 'stone', 'skin', 'fur', 'straw'];
const NOISE = `
float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p,float per){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);vec2 a=mod(i,per),b=mod(i+1.,per);
  return mix(mix(h1(a),h1(vec2(b.x,a.y)),f.x),mix(h1(vec2(a.x,b.y)),h1(b),f.x),f.y);}
float fb(vec2 u,float per){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*vn(u*per,per);per*=2.;a*=.5;}return s;}
vec3 vor(vec2 u,float per){vec2 p=u*per,i=floor(p),f=p-i;float d1=9.,d2=9.;float id=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){
  vec2 g=vec2(x,y),c=mod(i+g,per);vec2 o=vec2(h1(c),h1(c+17.3));float d=length(g+o-f);if(d<d1){d2=d1;d1=d;id=h1(c+3.1);}else if(d<d2)d2=d;}return vec3(d1,d2,id);}`;
const HEIGHT = `
vec2 H(int L,vec2 u){ // height 0..1, tone 0..1 (.5 = plain)
  if(L==0){ // linen: a plain weave, slubby, no two threads the same
    vec2 w=u+vec2(fb(u.yx,8.),fb(u,8.))*.006;float n=64.;vec2 p=w*n;vec2 c=floor(p);float chk=mod(c.x+c.y,2.);vec2 f=fract(p)-.5;
    float tx=.75+.5*vn(vec2(w.y*8.,c.x),64.),ty=.75+.5*vn(vec2(w.x*8.,c.y+9.),64.);
    float warp=sqrt(max(0.,1.-pow(abs(f.x)*2./tx,2.)))*(chk>.5?1.:.45+.3*abs(f.y));float weft=sqrt(max(0.,1.-pow(abs(f.y)*2./ty,2.)))*(chk<.5?1.:.45+.3*abs(f.x));
    float slub=smoothstep(.62,.9,vn(vec2(w.x*6.,c.y),64.))*.3+smoothstep(.62,.9,vn(vec2(c.x,w.y*6.),64.))*.3;
    return vec2(max(warp,weft)*.8+slub*.35,.5+.28*(vn(vec2(c.x,3.),64.)-.5)+.28*(vn(vec2(5.,c.y),64.)-.5)+.25*(fb(u,4.)-.5));}
  if(L==1){ // wool: a twill, fulled till it is half felt, with hairs standing off it
    float n=40.;vec2 p=u*n+(vec2(fb(u,10.),fb(u+.3,10.))-.5)*1.1;float d=p.x+p.y;float tw=.5+.5*sin(d*6.2831);float br=.5+.5*sin((p.x-p.y)*6.2831*1.);float hair=fb(u+fb(u,16.)*.05,48.);
    return vec2(tw*.36+br*.12+hair*.62,.5+.55*(fb(u,6.)-.5)+.35*(hair-.5));}
  if(L==2){ // leather: a cell grain, creased where it has been bent, scuffed on top
    vec3 v=vor(u+fb(u,8.)*.02,34.),w=vor(u,11.);float g=smoothstep(.0,.28,v.y-v.x);float cr=smoothstep(.0,.05,w.y-w.x);float sc=smoothstep(.60,.80,fb(u*vec2(1.,1.),5.));
    return vec2(g*.55+cr*.18+fb(u,24.)*.28,.5+.5*(fb(u,3.)-.5)+sc*.22-.12*(1.-g));}
  if(L==3){ // wood: long grain, pores, a knot or two
    float w=fb(vec2(u.x,u.y*.25),4.);float r=u.x*22.+w*5.;float ring=abs(fract(r)-.5)*2.;float pore=vn(vec2(u.x*180.,u.y*7.),180.);
    return vec2(ring*.4+pore*.4+fb(vec2(u.x*1.,u.y),16.)*.2,.5+.6*(ring-.5)*.6+.35*(w-.5));}
  if(L==4){ // mail: rings through rings, each riveted
    vec2 p=u*vec2(12.,16.);float row=mod(floor(p.y),2.);float best=0.,tone=.5;for(int k=-1;k<=1;k++)for(int j=-1;j<=1;j++){vec2 c=vec2(floor(p.x+.5*mod(floor(p.y)+float(k),2.))+float(j),floor(p.y)+float(k));
      vec2 o=vec2(c.x+.5-.5*mod(c.y,2.),c.y+.5);vec2 q=(p-o)*vec2(1.,.80);float r=length(q);float t=1.-abs(r-.53)/.155;float side=q.x*(mod(c.y,2.)<.5?1.:-1.);float z=sqrt(max(0.,1.-(1.-clamp(t,0.,1.))*(1.-clamp(t,0.,1.))))*(.72+.28*side*1.6);float rv=smoothstep(.13,.05,length(q-vec2(0.,.53)))*.25;
      if(t>0.&&z+rv>best){best=z+rv;tone=.42+.25*h1(mod(c,vec2(12.,16.)));}}
    return vec2(best,best<=0.?.02:tone);}
  if(L==5){ // steel: hammered flat and polished, scratched since
    float hm=fb(u,7.);float s=0.;for(int i=0;i<7;i++){float a=h1(vec2(float(i),2.))*6.28;vec2 d=vec2(cos(a),sin(a));float k=dot(u,d.yx*vec2(1.,-1.))*0.;vec2 q=u+vec2(h1(vec2(float(i),4.)),h1(vec2(float(i),7.)));q=fract(q)-.5;float ln=abs(dot(q,vec2(-d.y,d.x)));float al=dot(q,d);s=max(s,smoothstep(.0022,.0,ln)*smoothstep(.36,.1,abs(al)));}
    return vec2(hm*.8-s*.12+vn(u*160.,160.)*.04,.5+.5*(fb(u,5.)-.5)+s*.2);}
  if(L==6){ // stone: worn flat, pitted, a vein here and there (its joints are laid in the shader, slab by slab)
    float pit=smoothstep(.62,.80,fb(u,22.)),ve=1.-smoothstep(.0,.030,abs(fb(u+.3,4.)-.5));return vec2(.62+.22*(fb(u,14.)-.5)+.14*(fb(u,60.)-.5)-pit*.30-ve*.05,.5+.45*(fb(u,9.)-.5)+.22*(fb(u,34.)-.5)-.16*pit+.05*ve);}
  if(L==7){ // skin: pores and the fine net between them
    vec3 v=vor(u,46.);vec3 w=vor(u+.4,88.);return vec2(smoothstep(0.,.35,v.y-v.x)*.55+smoothstep(0.,.3,w.y-w.x)*.3-smoothstep(.22,.05,v.x)*.25,.5+.3*(fb(u,10.)-.5));}
  if(L==8){ // fur and thatch: clumps, combed one way
    vec2 q=u+vec2(fb(u,6.),0.)*.05;float a=vn(vec2(q.x*90.,q.y*9.),90.),b=vn(vec2(q.x*180.,q.y*14.),180.);return vec2(a*.6+b*.4,.5+.6*(a-.5)+.3*(fb(u,5.)-.5));}
  float s=0.,to=.5;for(int i=0;i<26;i++){float k=float(i);float a=h1(vec2(k,1.))*3.14;vec2 o=vec2(h1(vec2(k,2.)),h1(vec2(k,3.)));vec2 q=fract(u-o)-.5;vec2 d=vec2(cos(a),sin(a));float w=abs(dot(q,vec2(-d.y,d.x)));float z=smoothstep(.013,.0,w)*step(abs(dot(q,d)),.42)*(.4+.6*h1(vec2(k,5.)));if(z>s){s=z;to=.3+.5*h1(vec2(k,6.));}}return vec2(s,s<.05?.1:to);
}`;
export function detailArray(renderer, size = 512) {
  const n = LAYERS.length, opt = {type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false};
  const rt = new THREE.WebGLArrayRenderTarget(size, size, n, {depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping});
  rt.texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), tri = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), sc = new THREE.Scene(); sc.add(tri);
  const vs = 'out vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
  // the height each texel stands above the next, as a share of the tile: how deep the thing really is
  const deep = [.0085, .010, .009, .006, .042, .0035, .016, .006, .02, .03];
  const m = new THREE.ShaderMaterial({glslVersion: THREE.GLSL3, vertexShader: vs, uniforms: {L: {value: 0}, S: {value: size}, D: {value: 0}},
    fragmentShader: `precision highp float;precision highp int;in vec2 u;out vec4 o;uniform int L;uniform float S,D;${NOISE}${HEIGHT}
    void main(){float e=1./S;vec2 c=H(L,u);float r=H(L,fract(u+vec2(e,0.))).x,t=H(L,fract(u+vec2(0.,e))).x,l=H(L,fract(u-vec2(e,0.))).x,b=H(L,fract(u-vec2(0.,e))).x;
    vec3 n=normalize(vec3((l-r)*D*S*.5,(b-t)*D*S*.5,1.));o=vec4(n.xy*.5+.5,clamp(c.x,0.,1.),clamp(c.y,0.,1.));}`});
  tri.material = m; const keep = renderer.getRenderTarget();
  for (let i = 0; i < n; i++) { m.uniforms.L.value = i; m.uniforms.D.value = deep[i]; rt.texture.generateMipmaps = i === n - 1; renderer.setRenderTarget(rt, i); renderer.render(sc, cam); }
  renderer.setRenderTarget(keep); m.dispose(); tri.geometry.dispose();
  return rt.texture;
}
export function strandTexture(kind = 'hair') { // eight locks side by side: a dozen hairs each, thinning to the tip
  const W = 1024, H = 512, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d'); g.clearRect(0, 0, W, H); let s = 7; const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let k = 0; k < 8; k++) { const x0 = k * 128 + 7, n = 20 + (k % 3) * 5;
    for (let i = 0; i < n; i++) { const a = x0 + 114 * (i + .5) / n + (R() - .5) * 5, pinch = .35 + .45 * R(), b = x0 + 57 + (a - x0 - 57) * pinch + (R() - .5) * 26, end = H * (.58 + .42 * R()), w = 1.5 + 2.6 * R(), l = Math.round(130 + 125 * R()), mid = (R() - .5) * 16;
      g.fillStyle = `rgba(${l},${l},${l},1)`; g.beginPath(); const N = 16; for (let q = 0; q <= N; q++) { const t = q / N, y = t * end, x = a + (b - a) * t * t + mid * Math.sin(3.14 * t), ww = w * (1 - t * t * .85); q ? g.lineTo(x - ww, y) : g.moveTo(x - ww, y); }
      for (let q = N; q >= 0; q--) { const t = q / N, y = t * end, x = a + (b - a) * t * t + mid * Math.sin(3.14 * t), ww = w * (1 - t * t * .85); g.lineTo(x + ww, y); } g.fill(); } }
  const t = new THREE.CanvasTexture(c); t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; t.colorSpace = THREE.NoColorSpace; return t;
}
