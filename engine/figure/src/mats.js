// The materials: skin that lets light in, hair that shines along the strand, wet eyes, and one cloth shader that is linen,
// wool, leather, wood, mail or steel by the slot each vertex names.
import * as THREE from 'three';
import {LAYERS} from './detail.js';
const LAMBERT = 'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );';
const chunk = THREE.ShaderChunk.lights_physical_pars_fragment;
const must = (s, a, b) => { if (!s.includes(a)) throw new Error('shader: ' + a.slice(0, 60)); return s.replace(a, b); };
const vary = sh => { // where on the thing we are, before the pose moved it
  sh.vertexShader = must(sh.vertexShader, '#include <common>', '#include <common>\nattribute float ao;varying float vAo;varying vec3 vRest;varying vec3 vRestN;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAo=ao;vRest=REST;vRestN=RESTN;');
};
const SHADOWS = (frag, expr) => frag.replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace(/directLight\.color \*= \( directLight\.visible && receiveShadow \) \? (getShadow\([^;]*\)) : 1\.0;/g, `directLight.color *= ( directLight.visible && receiveShadow ) ? ${expr} : vec3(1.);`));
export function skinMaterial(maps, detail, o = {}) {
  const m = new THREE.MeshPhysicalMaterial({map: maps.map || null, normalMap: maps.relief || null, normalScale: new THREE.Vector2(1, 1), roughness: 1, metalness: 0, ior: 1.42, sheen: .25, sheenRoughness: .5, sheenColor: new THREE.Color(.55, .38, .30), color: o.color || 0xffffff});
  const U = m.userData.u = {uDetail: {value: detail}, uFlush: {value: 0}, uSSS: {value: o.sss ?? 1}, uBib: {value: new THREE.Vector3(.020, 1.450, 1.395)}, uShave: {value: 0}, uBare: {value: null}, uRestScale: {value: 1}};
  m.defines = {...m.defines, REST: 'position', RESTN: 'normal'}; if (maps.relief) m.defines.RELIEF = 1; if (o.vao) m.defines.VAO = 1;
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, U); vary(sh);
    let f = sh.fragmentShader; f = must(f, '#include <common>', '#include <common>\nprecision highp sampler2DArray;uniform sampler2DArray uDetail;uniform float uFlush,uSSS;uniform vec3 uBib;uniform float uShave;uniform sampler2D uBare;varying float vAo;varying vec3 vRest,vRestN;vec3 gSoft;');
    f = must(f, '#include <lights_physical_pars_fragment>', must(chunk, LAMBERT, `
      vec3 L=directLight.direction;float s=dot(gSoft,L),d=dot(geometryNormal,L);
      vec3 wrap=vec3(.42,.16,.10)*uSSS;vec3 k=vec3(mix(s,d,.35),mix(s,d,.75),mix(s,d,.9));vec3 w=max(vec3(0.),(k+wrap)/((1.+wrap)*(1.+wrap)));
      reflectedLight.directDiffuse+=directLight.color*w*BRDF_Lambert(material.diffuseColor);
      float back=pow(max(0.,dot(geometryViewDir,-normalize(L+gSoft*.35))),4.)*.10*uSSS;reflectedLight.directDiffuse+=directLight.color*back*vec3(1.,.28,.14);`));
    f = must(f, '#include <roughnessmap_fragment>', `float roughnessFactor=roughness;\n#ifdef RELIEF\nroughnessFactor=texture2D(normalMap,vNormalMapUv).b;\n#else\nroughnessFactor=.56;\n#endif`);
    f = must(f, '#include <normal_fragment_maps>', `gSoft=normal;
      #ifdef RELIEF
      vec2 r2=texture2D(normalMap,vNormalMapUv).rg*2.-1.;normal=normalize(tbn*vec3(r2*normalScale,1.));
      #endif
      {vec3 a=abs(normalize(vRestN));a=pow(a,vec3(4.));a/=a.x+a.y+a.z;vec3 p=vRest*34.;vec3 q0=dFdx(vViewPosition),q1=dFdy(vViewPosition);vec3 g=vec3(0.);
       #define PL(uvv,wt) {vec2 st=uvv;vec2 s0=dFdx(st),s1=dFdy(st);vec3 c1=cross(q1,normal),c0=cross(normal,q0);vec3 T=c1*s0.x+c0*s1.x,B=c1*s0.y+c0*s1.y;float dt=max(dot(T,T),dot(B,B));float sc=dt==0.?0.:inversesqrt(dt);vec2 n2=textureGrad(uDetail,vec3(st,7.),s0,s1).rg*2.-1.;g+=wt*sc*(T*n2.x+B*n2.y);}
       PL(p.zy,a.x) PL(p.xz,a.y) PL(p.xy,a.z) float far=smoothstep(2.6,.7,length(vViewPosition));normal=normalize(normal-faceDirection*g*.60*far*-1.);}`);
    f = f.replace('#include <map_fragment>', '#include <map_fragment>\n#ifdef RELIEF\nif(vRest.y<1.384||vRest.y<uBib.y&&abs(vRest.x)>uBib.x+max(0.,vRest.y-uBib.z)*1.6)discard;\nif(uShave>.001)diffuseColor.rgb=mix(diffuseColor.rgb,diffuse*texture2D(uBare,vMapUv).rgb,uShave);\n#endif\ndiffuseColor.rgb*=mix(vec3(1.),vec3(1.12,.80,.76),uFlush*smoothstep(.0,1.,diffuseColor.r-diffuseColor.b));');
    f = f.replace('#include <aomap_fragment>', `
      #ifdef VAO
      float amb=vAo;
      #else
      float amb=1.;
      #endif
      reflectedLight.indirectDiffuse*=mix(vec3(amb),vec3(1.),vec3(.35,.08,.05)*(1.-amb));reflectedLight.indirectSpecular*=amb*amb;reflectedLight.directSpecular*=mix(.35,1.,amb);`);
    f = SHADOWS(f, 'pow(vec3($1),vec3(.80,1.,1.06))'); sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => 'skin' + JSON.stringify(m.defines); return m;
}
export function hairMaterial(tex, o = {}) {
  const m = new THREE.MeshPhysicalMaterial({side: THREE.DoubleSide, roughness: .45, alphaTest: .42, alphaToCoverage: true});
  const U = m.userData.u = {uTex: {value: tex}, uRoot: {value: new THREE.Color(o.root || '#0d0a08')}, uTip: {value: new THREE.Color(o.tip || '#2a1d15')}, uShine: {value: o.shine ?? 1}, uSolid: {value: o.solid ? 1 : 0}, uGrey: {value: o.grey || 0}, uShow: {value: 1}, uLit: {value: 0}};
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = must(sh.vertexShader, '#include <common>', '#include <common>\nattribute vec3 strand,tone;varying vec3 vT,vTone;varying vec2 vS;')
      .replace('#include <skinnormal_vertex>', '#include <skinnormal_vertex>\nvec3 oT=strand;\n#ifdef USE_SKINNING\noT=(skinMatrix*vec4(strand,0.)).xyz;\n#endif\nvT=normalize(normalMatrix*oT);vTone=tone;vS=uv;');
    sh.vertexShader = '#define USE_UV\n' + sh.vertexShader;
    let f = sh.fragmentShader; f = must(f, '#include <common>', '#include <common>\nuniform sampler2D uTex;uniform vec3 uRoot,uTip;uniform float uShine,uSolid,uGrey,uShow,uLit;varying vec3 vT,vTone;varying vec2 vS;float gStr;');
    f = must(f, '#include <map_fragment>', `vec4 tx=texture2D(uTex,vS);float al=uSolid>.5?1.:tx.a;gStr=uSolid>.5?.8:tx.r;float mip=max(0.,.5*log2(max(dot(dFdx(vS*vec2(1024.,512.)),dFdx(vS*vec2(1024.,512.))),dot(dFdy(vS*vec2(1024.,512.)),dFdy(vS*vec2(1024.,512.))))));al=clamp(al*(1.+mip*.30),0.,1.);
      vec3 hc=mix(uRoot,uTip,clamp(vTone.y*.75+.35*vTone.x*vTone.y,0.,1.))*(.62+.5*vTone.x+.25*vTone.z)*(.55+.65*gStr);hc=mix(hc,vec3(.42,.40,.38),step(1.-uGrey,vTone.x)*.7*step(.001,uGrey));diffuseColor.rgb=hc*(.40+.60*smoothstep(0.,.35,vTone.y));diffuseColor.a=al*step(fract(vTone.x*7.31+vTone.z*3.7),uShow*1.02)*(uShow>.01?1.:0.);diffuseColor.rgb+=vec3(.05,.03,.015)*uLit;`);
    f = must(f, '#include <lights_physical_pars_fragment>', must(chunk, LAMBERT, `
      vec3 L=directLight.direction,V=geometryViewDir,H=normalize(L+V);vec3 T=normalize(vT-geometryNormal*(gStr-.6)*.45);
      float nl=dot(geometryNormal,L);float df=saturate(nl*.72+.28);reflectedLight.directDiffuse+=directLight.color*df*BRDF_Lambert(material.diffuseColor);
      vec3 T1=normalize(T+geometryNormal*.10),T2=normalize(T-geometryNormal*.13);float a=dot(T1,H),b=dot(T2,H);float s1=pow(sqrt(max(0.,1.-a*a)),130.),s2=pow(sqrt(max(0.,1.-b*b)),24.);
      float vis=saturate(nl*1.4+.35)*(.25+.75*vTone.y)*uShine;reflectedLight.directSpecular+=directLight.color*vis*(s1*.055*(.4+gStr)+s2*.55*material.diffuseColor*(.4+gStr));
      float tr=pow(saturate(dot(V,-L)),6.)*vTone.y;reflectedLight.directDiffuse+=directLight.color*tr*material.diffuseColor*1.6;`).replace('reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );', ''));
    f = f.replace('#include <aomap_fragment>', 'reflectedLight.indirectSpecular*=.10+.25*vTone.y;reflectedLight.indirectDiffuse*=.35+.65*vTone.y;'); sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => 'hair'; return m;
}
export function eyeMaterial(o = {}) { // one ball: white, iris and pupil drawn by angle, the iris sunk behind a wet cornea
  const m = new THREE.MeshPhysicalMaterial({roughness: .34, clearcoat: 1, clearcoatRoughness: .02, ior: 1.38, specularIntensity: .5});
  const U = m.userData.u = {uPupil: {value: .34}, uA: {value: new THREE.Color(o.a || '#7f8a7a')}, uB: {value: new THREE.Color(o.b || '#4f5f58')}, uC: {value: new THREE.Color(o.c || '#86754f')}, uLid: {value: new THREE.Vector2(.55, -.62)}};
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = must(sh.vertexShader, '#include <common>', '#include <common>\nvarying vec3 vO,vE;').replace('#include <project_vertex>', '#include <project_vertex>\nvO=normalize(position);vE=(inverse(modelMatrix)*vec4(cameraPosition,1.)).xyz-position;');
    let f = sh.fragmentShader; f = must(f, '#include <common>', `#include <common>\nuniform float uPupil;uniform vec3 uA,uB,uC;uniform vec2 uLid;varying vec3 vO,vE;
      float eh(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float en(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(eh(i),eh(i+vec2(1,0)),f.x),mix(eh(i+vec2(0,1)),eh(i+1.),f.x),f.y);}`);
    f = must(f, '#include <map_fragment>', `vec3 o=normalize(vO),ev=normalize(vE);const float R=.50;/* iris: sine of its angle */
      vec3 rf=refract(-ev,o,1./1.36);float depth=max(0.,o.z-.862);vec3 hit=o+rf*(depth/max(.2,-rf.z));vec2 q=hit.xy/R;float r=length(q),an=atan(q.y,q.x);float fib=en(vec2(an*22.,r*3.))*.6+en(vec2(an*55.+7.,r*5.))*.4;
      vec3 ir=mix(uC,uA,smoothstep(.34,.62,r+(fib-.5)*.22));ir=mix(ir,uB,smoothstep(.62,.95,r));ir*=.50+.95*fib;ir*=1.-.72*smoothstep(.80,1.02,r);ir*=mix(.55,1.25,smoothstep(.7,-.8,q.y));ir=mix(ir,vec3(.004),smoothstep(uPupil+.035,uPupil-.02,r));
      float r0=length(o.xy)/R;vec3 wh=vec3(.66,.60,.55);float vein=smoothstep(.60,.72,en(o.xy*vec2(9.,26.)+en(o.xy*14.)*3.))*smoothstep(1.2,2.,r0);wh=mix(wh,vec3(.52,.20,.16),vein*.35);wh*=mix(1.,.62,smoothstep(1.2,2.,r0));wh=mix(wh,vec3(.55,.28,.24),smoothstep(1.55,2.,r0)*.6);
      vec3 col=mix(ir,wh,smoothstep(.96,1.06,r0));col*=mix(.28,1.,smoothstep(uLid.x+.02,uLid.x-.34,o.y))*mix(.6,1.,smoothstep(uLid.y-.05,uLid.y+.2,o.y));diffuseColor.rgb=col;`);
    sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => 'eye'; return m;
}
export const SLOTS = 12;
export function clothMaterial(detail, slots, o = {}) {
  // a slot: {tex, a, b (two colours the tone moves between), rough, metal, sheen, tile (metres a tile covers), bump, wear (colour), wearAmt}
  const m = new THREE.MeshPhysicalMaterial({side: o.side ?? THREE.DoubleSide, sheen: 1, sheenRoughness: .55, roughness: 1, metalness: 1, sheenColor: 0xffffff});
  const pad = (f, d) => Array.from({length: SLOTS}, (_, i) => slots[i] ? f(slots[i]) : d);
  const C = c => new THREE.Color(c), U = m.userData.u = {uDetail: {value: detail},
    uA: {value: pad(s => C(s.a), C(0))}, uB: {value: pad(s => C(s.b || s.a), C(0))}, uWear: {value: pad(s => C(s.wear || s.a), C(0))},
    uP: {value: pad(s => new THREE.Vector4(LAYERS.indexOf(s.tex || 'linen'), s.rough ?? .8, s.metal || 0, s.sheen || 0), new THREE.Vector4())},
    uQ: {value: pad(s => new THREE.Vector4(1 / (s.tile || .1), s.bump ?? 1, s.wearAmt ?? .5, s.cav ?? .6), new THREE.Vector4())}, uR: {value: pad(s => new THREE.Vector4(...(s.quilt || [0, 0, 0, 0])), new THREE.Vector4())}, uArmS: {value: new THREE.Vector3(.18, 1.44, -.02)}, uArmD: {value: new THREE.Vector3(.7, -.7, 0)}, uLit: {value: 0}, uShow: {value: 1}, uCut: {value: new THREE.Vector3(-9, 9, 9)}, uInset: {value: 0}};
  m.defines = {...m.defines, REST: o.rest || 'position', RESTN: o.restN || 'normal', SLOTS};
  if (o.fringe) m.defines.FRINGE = 1;
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, U); vary(sh);
    sh.vertexShader = sh.vertexShader.replace('attribute float ao;', `attribute float ao;attribute float mid;attribute vec3 tone;varying float vMid;varying vec3 vTone;${o.rest ? `attribute vec3 ${o.rest};` : ''}${o.restN ? `attribute vec3 ${o.restN};` : ''}`).replace('vAo=ao;', 'vAo=ao;vMid=mid;vTone=tone;').replace('#include <common>', '#include <common>\nuniform float uInset;').replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed-=objectNormal*uInset*(1.-smoothstep(1.395,1.425,REST.y)*(1.-smoothstep(.080,.105,abs(REST.x))))*(1.-.75*smoothstep(.19,.26,abs(REST.x)));');
    let f = sh.fragmentShader; f = must(f, '#include <common>', `#include <common>
      precision highp sampler2DArray;uniform vec4 uR[SLOTS];uniform vec3 uArmS,uArmD;uniform sampler2DArray uDetail;uniform vec3 uA[SLOTS],uB[SLOTS],uWear[SLOTS];uniform vec4 uP[SLOTS],uQ[SLOTS];uniform float uLit,uShow;uniform vec3 uCut;float gEdge;varying float vAo,vMid;varying vec3 vRest,vRestN,vTone;vec4 gD;vec4 gP,gQ;vec3 gG;float gCav;
      float ch(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);}float cn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(ch(i),ch(i+vec3(1,0,0)),f.x),mix(ch(i+vec3(0,1,0)),ch(i+vec3(1,1,0)),f.x),f.y),mix(mix(ch(i+vec3(0,0,1)),ch(i+vec3(1,0,1)),f.x),mix(ch(i+vec3(0,1,1)),ch(i+vec3(1,1,1)),f.x),f.y),f.z);}`);
    f = must(f, '#include <map_fragment>', `if(vRest.y<uCut.x||vRest.y>uCut.y||abs(vRest.x)>uCut.z)discard;gEdge=0.;if(uShow<1.){float dq=cn(vRest*46.)*.5+cn(vRest*11.)*.5,k=uShow*1.2-.1;if(dq>k)discard;gEdge=smoothstep(k-.10,k,dq);}int sl=int(vMid+.5);gP=uP[sl];gQ=uQ[sl];
      {vec3 a=abs(normalize(vRestN));a=pow(a,vec3(5.));a/=a.x+a.y+a.z;vec3 p=vRest*gQ.x;vec3 N0=normalize(vNormal);vec3 q0=dFdx(vViewPosition),q1=dFdy(vViewPosition);gG=vec3(0.);gD=vec4(0.);
       #define PL(uvv,wt) if(wt>.02){vec2 st=uvv;vec2 s0=dFdx(st),s1=dFdy(st);vec3 c1=cross(q1,N0),c0=cross(N0,q0);vec3 T=c1*s0.x+c0*s1.x,B=c1*s0.y+c0*s1.y;float dt=max(dot(T,T),dot(B,B));float sc=dt==0.?0.:inversesqrt(dt);vec4 t=textureGrad(uDetail,vec3(st,gP.x),s0,s1);gD+=wt*t;vec2 n2=t.rg*2.-1.;gG+=wt*sc*(T*n2.x+B*n2.y);}
       PL(p.zy,a.x) PL(p.xz,a.y) PL(p.xy,a.z)}
      float big=cn(vRest*7.)*.6+cn(vRest*19.)*.4;gCav=mix(1.,smoothstep(.0,.75,gD.b),gQ.w);
      vec3 base=mix(uA[sl],uB[sl],clamp(gD.a*.75+big*.6-.18,0.,1.));float wr=clamp((vTone.x-.5)*2.,0.,1.)*gQ.z*smoothstep(.25,.7,big*.5+gD.b*.5);base=mix(base,uWear[sl],wr);base*=mix(1.,.55,clamp((.5-vTone.x)*2.,0.,1.));base*=.55+.9*vTone.y;base*=mix(.45,1.,gCav);diffuseColor.rgb=base;
      vec4 R=uR[sl];if(R.x>3.5){/* stone laid: flags underfoot (4), courses up a wall (5) */
        vec2 g=R.x<4.5?vRest.xz*vec2(1.02,1.42)+vec2(.31,.2):vRest.xy*vec2(1.7,3.7);float ro=floor(g.y),of=ch(vec3(ro,3.,7.));g.x+=of*3.7;g.x*=.82+.36*of;vec2 ce=vec2(floor(g.x),ro),fr=fract(g),sc=R.x<4.5?vec2(1./1.02,1./1.42):vec2(1./1.7,1./3.7);
        float ra=ch(vec3(ce,1.)),wob=(cn(vRest*23.)-.5)*.020;vec2 e2=min(fr,1.-fr)*sc;float cr=min(e2.x,e2.y)+wob,soft=(e2.x*e2.y)/(e2.x+e2.y+1e-4);cr=mix(cr,soft+wob,.35);float gr=smoothstep(.004,.020,cr);
        float lump=cn(vRest*vec3(5.,5.,5.)+ce.xyx*7.)*.6+cn(vRest*17.+ce.yxy*3.)*.28+cn(vRest*61.)*.12;float hh=gr*R.z+lump*R.z*R.w+(ra-.5)*R.z*.35*gr;
        base*=mix(R.x<4.5?.34:.52,1.,gr)*(R.x<4.5?.66+.62*ra:.82+.34*ra)*(.60+.80*lump);base=mix(base,base*vec3(1.10,.99,.86),ch(vec3(ce,5.)));vec3 N0=normalize(vNormal),q0=dFdx(vViewPosition),q1=dFdy(vViewPosition);float hx=dFdx(hh),hy=dFdy(hh);vec3 r1=cross(q1,N0),r2=cross(N0,q0);float dt=dot(q0,r1);gG+=clamp((hx*r1+hy*r2)/(abs(dt)<1e-12?1e-12:dt),-1.1,1.1)/max(gQ.y,.01);gP.y=mix(gP.y,gP.y-.22*uLit*gr*smoothstep(.62,.40,lump),1.);diffuseColor.rgb=base;}
      else if(R.x>0.){float u,v;/* quilting: channels stitched down the body (1), along the arm (2); rivets in rows (3) */
        if(R.x!=2.){u=atan(vRest.x,vRest.z-R.w)*.15915494*R.y;v=vRest.y;}else{vec3 d=vRest-uArmS;d.x=abs(vRest.x)-uArmS.x;float al=dot(d,uArmD);vec3 r=d-uArmD*al,e1=normalize(cross(uArmD,vec3(0.,0.,1.))),e2=cross(uArmD,e1);vec3 an=vRestN;an.x*=sign(vRest.x);float p1=dot(r,e1),p2=dot(r,e2);bool fa=abs(dot(an,e1))<abs(dot(an,e2));u=(fa?p1:p2)*R.y*2.6+.25;v=al;}
        float hh,sh;vec3 N0=normalize(vNormal),q0=dFdx(vViewPosition),q1=dFdy(vViewPosition);
        if(R.x<2.5){float f=abs(fract(u)-.5)*2.;hh=R.z*(1.-pow(f,3.2));float w=fwidth(u)*2.;sh=smoothstep(1.,.70-w,f);base*=mix(.68,1.,sh);float st=smoothstep(.93-w,.97,f)*step(.38,fract(v/.0075));base=mix(base,uB[sl]*1.25,st*.34*(1.-smoothstep(.05,.3,w)));}
        else{vec2 g=vec2(u,v/.046);g.x+=.5*step(.5,fract(g.y*.5));vec2 c=(fract(g)-.5)*vec2(6.2831853*.17/R.y,.046);float r=length(c);hh=R.z*smoothstep(.0048,.0018,r);float pl=smoothstep(.45,.5,abs(fract(v/.046)-.5));hh-=.0012*pl;base*=1.-.35*pl;if(r<.0046){base=vec3(.30,.27,.22);gP.z=1.;gP.y=.4;}}
        float hx=dFdx(hh),hy=dFdy(hh);vec3 r1=cross(q1,N0),r2=cross(N0,q0);float dt=dot(q0,r1);gG+=clamp((hx*r1+hy*r2)/(abs(dt)<1e-12?1e-12:dt),-1.6,1.6)/max(gQ.y,.01);diffuseColor.rgb=base;}
      #ifdef FRINGE
      {float th=cn(vec3(vRest.x*420.,0.,vRest.z*420.));if(vTone.z>.004&&vTone.z*1.4>.25+th*1.3)discard;}
      #endif
      `);
    f = must(f, '#include <roughnessmap_fragment>', 'float roughnessFactor=clamp(gP.y+(gD.a-.5)*.25-wr*.12+(1.-gCav)*.15,.06,1.);');
    f = must(f, '#include <metalnessmap_fragment>', 'float metalnessFactor=gP.z*smoothstep(.05,.3,gCav);');
    f = must(f, '#include <normal_fragment_maps>', 'normal=normalize(normal+gG*gQ.y*faceDirection);');
    f = must(f, '#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.sheenColor=(diffuseColor.rgb*.8+.05)*gP.w;material.sheenRoughness=.5;');
    f = f.replace('#include <aomap_fragment>', 'float amb=vAo*mix(.5,1.,gCav)*(gl_FrontFacing?1.:.40);reflectedLight.indirectDiffuse*=amb;reflectedLight.indirectSpecular*=amb*mix(vAo,1.,gP.z*.4);reflectedLight.directDiffuse*=mix(.55,1.,vAo);reflectedLight.directSpecular*=mix(.4,1.,vAo);\n#ifdef USE_SHEEN\nsheenSpecularIndirect*=amb;\n#endif');
    f = f.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=(diffuseColor.rgb*.8+vec3(.05,.03,.012))*uLit+vec3(1.,.30,.05)*gEdge*2.4;');
    sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => 'cloth' + JSON.stringify(m.defines); return m;
}

export function mouthMaterial() { // teeth and gums, wet, dark at the back
  const m = new THREE.MeshPhysicalMaterial({roughness: .28, side: THREE.DoubleSide}); m.defines = {...m.defines, REST: 'position', RESTN: 'normal'};
  m.onBeforeCompile = sh => { vary(sh); sh.vertexShader = sh.vertexShader.replace('attribute float ao;', 'attribute float ao;attribute vec3 tone;varying vec3 vTone;').replace('vAo=ao;', 'vAo=ao;vTone=tone;');
    sh.fragmentShader = must(sh.fragmentShader, '#include <common>', '#include <common>\nvarying float vAo;varying vec3 vRest,vRestN,vTone;').replace('#include <map_fragment>', 'diffuseColor.rgb=mix(vec3(.46,.40,.31),vec3(.24,.07,.06),smoothstep(.3,.7,vTone.x))*vAo*vAo*vAo*.85;').replace('#include <aomap_fragment>', 'reflectedLight.indirectSpecular*=vAo*.5;reflectedLight.directSpecular*=vAo;'); };
  m.customProgramCacheKey = () => 'mouth'; return m;
}
