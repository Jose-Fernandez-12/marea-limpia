// Modelos low poly hechos con código. Todos miran hacia +Z.
import * as T from 'three';
export const uT = { value: 0 };
const V = (a) => new T.Vector3(...a);

// Une piezas en una sola geometría con color por vértice (una sola llamada de dibujo).
export function unir(piezas) {
  const pos = [], nor = [], col = [], m = new T.Matrix4(), c = new T.Color();
  for (const [geo, color, p = [0,0,0], r = [0,0,0], s = [1,1,1]] of piezas) {
    const g = (geo.index ? geo.toNonIndexed() : geo.clone());
    m.compose(V(p), new T.Quaternion().setFromEuler(new T.Euler(...r)), typeof s === 'number' ? new T.Vector3(s,s,s) : V(s));
    g.applyMatrix4(m); c.set(color);
    pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array);
    for (let i = 0; i < g.attributes.position.count; i++) col.push(c.r, c.g, c.b);
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new T.Float32BufferAttribute(nor, 3));
  g.setAttribute('color', new T.Float32BufferAttribute(col, 3));
  return g;
}
export const caja = (x, y, z) => new T.BoxGeometry(x, y, z);
export const cil = (a, b, h, n = 8) => new T.CylinderGeometry(a, b, h, n);
export const bola = (r, d = 1) => new T.IcosahedronGeometry(r, d);
export const cono = (r, h, n = 6) => new T.ConeGeometry(r, h, n);
export const dona = (R, r, a = 6, b = 12, arco) => new T.TorusGeometry(R, r, a, b, arco);

// Material del mundo: cáusticas de luz, vaivén de plantas y "vida" (gris -> color al limpiar).
export function material({ vida = null, vaiven = 0, caustica = 1, ...op } = {}) {
  const mat = new T.MeshLambertMaterial({ vertexColors: true, flatShading: true, ...op });
  const uVida = vida || { value: 1 }, uVaiven = { value: vaiven }, uC = { value: caustica };
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uT, uVida, uVaiven, uC });
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float uT; uniform float uVaiven; varying vec3 vWp;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        #ifdef USE_INSTANCING
          float fase = instanceMatrix[3].x*.31 + instanceMatrix[3].z*.23;
          float al = max(position.y,0.);
          transformed.x += sin(uT*1.1+fase+al*.35)*al*uVaiven;
          transformed.z += cos(uT*.8+fase+al*.28)*al*uVaiven*.7;
        #endif`)
      .replace('#include <project_vertex>', `#include <project_vertex>
        vec4 wpp = vec4(transformed,1.);
        #ifdef USE_INSTANCING
          wpp = instanceMatrix*wpp;
        #endif
        vWp = (modelMatrix*wpp).xyz;`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uT; uniform float uVida; uniform float uC; varying vec3 vWp;')
      .replace('#include <color_fragment>', `#include <color_fragment>
        float gr = dot(diffuseColor.rgb, vec3(.3,.59,.11));
        diffuseColor.rgb = mix(vec3(gr)*vec3(.62,.63,.56)+.03, diffuseColor.rgb, uVida);`)
      .replace('#include <opaque_fragment>', `
        vec2 cp = vWp.xz*.55 + vWp.y*.12;
        float cv = sin(cp.x*1.1+uT*.9+sin(cp.y*.9+uT*.7)*1.6)*sin(cp.y*1.2-uT*.8+sin(cp.x*.8-uT*.6)*1.7);
        outgoingLight += diffuseColor.rgb*vec3(.9,1.,.85)*pow(1.-abs(cv),9.)*.85*exp(min(vWp.y,0.)*.045)*uC;
        #include <opaque_fragment>`);
  };
  return mat;
}
const matC = material({ caustica: .5 });
const malla = (piezas, mat = matC) => new T.Mesh(unir(piezas), mat);
const brillo = (color, op = {}) => new T.MeshBasicMaterial({ color, ...op });

export function buzo() {
  const g = new T.Group(), A = '#ffc928', B = '#ff6a3d', N = '#12343b', H = Math.PI / 2;
  g.add(malla([
    [bola(.42, 1), A, [0,0,.12], [0,0,0], [1,.86,1.35]], [bola(.36, 1), A, [0,-.02,-.42], [0,0,0], [.95,.8,1.1]],
    [caja(.74,.1,.16), N, [0,-.02,-.3]], [caja(.12,.12,.7), B, [0,-.36,.1]],
    [cil(.17,.17,.85,8), '#e9f4f1', [-.19,.42,0], [H,0,0]], [cil(.17,.17,.85,8), '#e9f4f1', [.19,.42,0], [H,0,0]],
    [cil(.18,.18,.12,8), B, [-.19,.42,.1], [H,0,0]], [cil(.18,.18,.12,8), B, [.19,.42,.1], [H,0,0]],
    [cil(.07,.07,.16,6), N, [-.19,.42,.5], [H,0,0]], [cil(.07,.07,.16,6), N, [.19,.42,.5], [H,0,0]],
    [bola(.4, 1), B, [0,.12,.86]], [bola(.33, 1), '#f0b48c', [0,.08,1.0]],
    [caja(.6,.3,.2), N, [0,.16,1.24]], [caja(.48,.2,.06), '#8ff0ff', [0,.16,1.35]],
    [cil(.09,.12,.14,6), N, [0,-.1,1.32], [H,0,0]], [dona(.3,.035,4,10,Math.PI), N, [.12,.12,.75], [0,1.3,0]],
    [cil(.09,.09,.16,6), '#fff6c9', [.3,.36,1.0], [H,0,0]],
  ]));
  const brazo = (x) => { const b = new T.Group(); b.position.set(x*.4, -.05, .45); b.add(malla([[cil(.12,.1,.6,6), A, [x*.12,-.02,.22], [H*.8,0,x*.35]], [bola(.13,0), B, [x*.24,.04,.52]]])); g.add(b); return b; };
  const pierna = (x) => { const p = new T.Group(); p.position.set(x*.2, -.04, -.7);
    p.add(malla([[cil(.15,.11,.75,6), A, [0,0,-.32], [H,0,0]]]));
    const f = new T.Group(); f.position.z = -.7; f.add(malla([[caja(.32,.06,.62), B, [0,0,-.3]], [caja(.44,.04,.3), B, [0,0,-.62]], [caja(.2,.12,.16), N, [0,0,0]]])); p.add(f); g.add(p); return { p, f }; };
  const br = [brazo(-1), brazo(1)], pi = [pierna(-1), pierna(1)];
  g.userData.mover = (t, v) => {
    const k = 5 + v * 7, a = .12 + v * .42;
    pi.forEach((q, i) => { const s = Math.sin(t*k + i*Math.PI); q.p.rotation.x = s*a; q.f.rotation.x = Math.sin(t*k + i*Math.PI - 1)*a*1.2; });
    br.forEach((b, i) => { b.rotation.y = (i ? 1 : -1) * (.5 - v*.35) + Math.sin(t*1.6+i)*.1; b.rotation.x = .25 + v*.5; });
  };
  return g;
}

export function barco() {
  const g = new T.Group(), H = '#f4f1e4', R = '#ff5a45', M = '#a8663c';
  const s = new T.BufferGeometry(), v = [], sec = [[-6,1.9,1.9],[-3,2.4,2.2],[1,2.4,2.2],[4,1.7,2.1],[6.6,.12,1.2]];
  const q = (a,b,c,d) => v.push(...a,...b,...c,...a,...c,...d);
  for (let i = 0; i < 4; i++) for (const l of [-1, 1]) {
    const [z,w,h] = sec[i], [z2,w2,h2] = sec[i+1], a = [l*w,1.2,z], b = [l*w2,1.2+i*.12,z2], c = [0,-h2,z2], d = [0,-h,z];
    const e = [l*w*.8,-h*.45,z], f = [l*w2*.8,-h2*.45,z2];
    l > 0 ? (q(a,b,f,e), q(e,f,c,d)) : (q(b,a,e,f), q(f,e,d,c));
  }
  s.setAttribute('position', new T.Float32BufferAttribute(v, 3)); s.computeVertexNormals();
  g.add(malla([[s, R], [caja(3.8,3,.15), R, [0,-.2,-6]], [caja(4.2,.2,9), M, [0,1.1,-1.5]], [caja(2.6,2.2,3), H, [0,2.3,-1.5]], [caja(3,.25,3.5), R, [0,3.5,-1.5]],
    [cil(.12,.12,2.4,6), M, [0,-2.6,-5.6]], [cono(.8,.3,4), '#cfd8d2', [0,-2.3,-6.4], [Math.PI/2,0,0]]]));
  // Canasta de descarga
  const cu = [[cil(.05,.05,5,5), '#f4f1e4', [-1.6,-3,0]], [cil(.05,.05,5,5), '#f4f1e4', [1.6,-3,0]], [dona(1.9,.13,6,16), '#ffc928', [0,-5.4,0], [Math.PI/2,0,0]]];
  for (let i = 0; i < 10; i++) { const a = i/10*Math.PI*2; cu.push([cil(.04,.04,1.6,4), '#e8dcc0', [Math.cos(a)*1.55,-6.1,Math.sin(a)*1.55], [Math.sin(a)*.45,0,-Math.cos(a)*.45]]); }
  cu.push([dona(1.15,.09,5,14), '#ffc928', [0,-6.8,0], [Math.PI/2,0,0]], [cil(1.15,1.15,.06,12), '#c9b88f', [0,-6.85,0]]);
  g.add(malla(cu));
  const haz = new T.Mesh(cil(1.7, 3.4, 12, 14).translate(0,-12.5,0), brillo('#ffe89a', { transparent: true, opacity: .06, depthWrite: false, blending: T.AdditiveBlending }));
  g.add(haz); return g;
}

export const geoBasura = {
  botella: () => unir([[cil(.26,.26,.8,8), '#9fe8f2'], [cil(.1,.25,.26,8), '#9fe8f2', [0,.52,0]], [cil(.12,.12,.13,8), '#ff4f4f', [0,.7,0]], [cil(.275,.275,.3,8), '#ffffff', [0,.02,0]]]),
  lata: () => unir([[cil(.27,.27,.66,10), '#f2453d'], [cil(.2,.27,.08,10), '#e4ecec', [0,.37,0]], [cil(.27,.2,.08,10), '#e4ecec', [0,-.37,0]], [cil(.28,.28,.16,10), '#ffffff', [0,.03,0]]]),
  bolsa: () => unir([[bola(.5,1), '#fbfbff', [0,0,0], [.4,.3,0], [.85,1,.6]], [dona(.2,.05,4,8), '#ff8fa8', [-.18,.55,0]], [dona(.2,.05,4,8), '#ff8fa8', [.18,.55,0]]]),
  bidon: () => unir([[caja(.95,1.1,.6), '#3f8cff'], [caja(.5,.14,.2), '#2b63c9', [-.1,.66,0]], [cil(.13,.13,.24,8), '#ffdf3d', [.32,.66,0]], [caja(.7,.5,.64), '#ffdf3d', [0,-.05,0]]]),
  llanta: () => unir([[dona(.68,.27,6,14), '#2c2f38'], [dona(.46,.07,5,14), '#cfd6da']]),
  red: () => { const p = [], c = '#39d08a'; for (let i = -3; i <= 3; i++) p.push([cil(.045,.045,2.4,4), c, [i*.34,Math.abs(i)*.08,0], [Math.PI/2,0,i*.05]], [cil(.045,.045,2.3,4), c, [0,.12+Math.cos(i)*.08,i*.36], [0,0,Math.PI/2]]);
    p.push([bola(.2,0), '#ff7a3d', [1.1,.3,1]], [bola(.2,0), '#ff7a3d', [-1.1,.3,-1]], [bola(.2,0), '#ff7a3d', [1.1,.3,-1]]); return unir(p); },
};

export const geoDeco = {
  roca: (c) => unir([[bola(1,1), c, [0,.3,0], [.3,.5,0], [1.2,.8,1]], [bola(.6,0), c, [.9,.1,.4]]]),
  coralRama: (c) => { const p = [[cil(.12,.2,.9,5), c, [0,.4,0]]]; for (let i = 0; i < 6; i++) { const a = i*1.05, h = .7+(i%3)*.25; p.push([cil(.05,.12,1.1,5), c, [Math.cos(a)*.35,h+.35,Math.sin(a)*.35], [Math.sin(a)*.6,0,-Math.cos(a)*.6]], [bola(.1,0), '#fff1e0', [Math.cos(a)*.66,h+.8,Math.sin(a)*.66]]); } return unir(p); },
  coralCerebro: (c, d) => unir([[bola(.9,1), c, [0,.35,0], [0,0,0], [1,.75,1]], [dona(.6,.07,4,12), d, [0,.75,0], [Math.PI/2,0,0]], [dona(.3,.06,4,9), d, [0,.98,0], [Math.PI/2,0,0]]]),
  coralAbanico: (c) => { const p = [[cil(.08,.14,.6,5), c, [0,.25,0]]]; for (let i = -4; i <= 4; i++) p.push([caja(.09,1.5-Math.abs(i)*.1,.07), c, [i*.2,1.1-Math.abs(i)*.05,0], [0,0,-i*.2]]); p.push([dona(.75,.05,4,12,Math.PI), c, [0,.75,0]], [dona(.45,.05,4,12,Math.PI), c, [0,.65,0]]); return unir(p); },
  esponja: (c, d) => unir([[cil(.28,.2,1.3,7), c, [0,.6,0]], [cil(.2,.2,.03,7), d, [0,1.26,0]], [cil(.22,.16,.9,7), c, [.45,.4,.1]], [cil(.15,.15,.03,7), d, [.45,.86,.1]], [cil(.2,.15,.7,7), c, [-.2,.3,.42]], [cil(.13,.13,.03,7), d, [-.2,.66,.42]]]),
  anemona: () => { const p = [[cil(.6,.45,.5,9), '#d9558f', [0,.2,0]]]; for (let i = 0; i < 22; i++) { const a = i*2.4, r = Math.sqrt(i/22)*.6; p.push([cil(.05,.08,.7,4), '#ffb3cf', [Math.cos(a)*r,.7,Math.sin(a)*r], [Math.sin(a)*r*.8,0,-Math.cos(a)*r*.8]], [bola(.08,0), '#fff3f7', [Math.cos(a)*r*1.35,1.06,Math.sin(a)*r*1.35]]); } return unir(p); },
  alga: (c, d) => { const p = []; for (let y = 0; y < 9; y++) p.push([caja(.16,1.5,.1), c, [0,y*1.4+.7,0], [0,y*.5,0]]); for (let i = 0; i < 16; i++) { const a = i*2.2; p.push([caja(1.25,.05,.36), i%3?c:d, [Math.cos(a)*.6,.8+i*.75,Math.sin(a)*.6], [0,-a,.45]]); } return unir(p); },
  pasto: (c) => { const p = []; for (let i = 0; i < 7; i++) { const a = i*2.4; p.push([cono(.1,1.2+(i%3)*.4,3), c, [Math.cos(a)*.25,.6,Math.sin(a)*.25], [Math.sin(a)*.2,0,-Math.cos(a)*.2]]); } return unir(p); },
  tubo: () => { const p = []; for (let i = 0; i < 6; i++) { const a = i*1.9, h = 1+(i%3)*.7; p.push([cil(.13,.17,h,6), '#d8d2e8', [Math.cos(a)*.4,h/2,Math.sin(a)*.4]], [bola(.2,0), '#ff5673', [Math.cos(a)*.4,h+.1,Math.sin(a)*.4], [0,0,0], [1,1.4,1]]); } return unir(p); },
  hongo: () => unir([[cil(.08,.14,1.4,5), '#6d79c9', [0,.7,0]], [bola(.5,1), '#5ff2dc', [0,1.4,0], [0,0,0], [1,.5,1]], [cil(.05,.09,.8,5), '#6d79c9', [.5,.4,.2]], [bola(.3,1), '#b48cff', [.5,.8,.2], [0,0,0], [1,.5,1]]]),
  pez: () => unir([[bola(.4,1), '#ffffff', [0,0,0], [0,0,0], [.4,.75,1.2]], [cono(.32,.45,4), '#ffffff', [0,0,-.6], [Math.PI/2,.78,0], [1,1,.25]]]),
};
const ojo = (x, y, z, r = .1) => [[bola(r,1), '#ffffff', [x,y,z]], [bola(r*.62,1), '#0c1b22', [x*1.12,y,z+r*.55]]];

export const criaturas = {
  payaso() {
    const g = new T.Group(), O = '#ff7a1f', W = '#ffffff', peces = [];
    for (let i = 0; i < 4; i++) {
      const p = new T.Group(); p.add(malla([[bola(.5,2), O, [0,0,0], [0,0,0], [.5,.78,1.25]], [cil(.36,.38,.14,10), W, [0,0,.3], [Math.PI/2,0,0], [.62,1,.98]], [cil(.4,.4,.12,10), W, [0,0,-.12], [Math.PI/2,0,0], [.62,1,1]],
        [cono(.22,.4,4), O, [0,.42,-.05], [-.5,0,0], [.3,1,1.4]], [cono(.16,.35,4), O, [.28,-.1,.1], [0,0,-1.9], [1,1,.4]], [cono(.16,.35,4), O, [-.28,-.1,.1], [0,0,1.9], [1,1,.4]], ...ojo(.2,.12,.46,.09), ...ojo(-.2,.12,.46,.09)]));
      const c = new T.Group(); c.position.z = -.58; c.add(malla([[cono(.3,.45,4), O, [0,0,-.15], [Math.PI/2,0,0], [.25,1,1]]])); p.add(c); p.scale.setScalar(i ? .75 : 1.1); g.add(p); peces.push([p, c]);
    }
    g.userData.anim = (t) => peces.forEach(([p, c], i) => { const a = t*.7 + i*1.7; p.position.set(i?Math.cos(a)*1.3:0, i?Math.sin(a*1.6)*.5+(i-2)*.3:.2, i?Math.sin(a)*1.1:0); p.rotation.y = i ? -a : Math.sin(t)*.3; c.rotation.y = Math.sin(t*9+i)*.5; });
    return g;
  },
  tortuga() {
    const g = new T.Group(), V1 = '#6fae5c', V2 = '#3f6b3a', C = '#8a5a34'; const cap = [[bola(1,2), C, [0,.1,0], [0,0,0], [1,.5,1.25]], [bola(.95,1), '#f1dfa4', [0,-.04,0], [0,0,0], [1,.4,1.22]]];
    for (let i = 0; i < 6; i++) { const a = i*Math.PI/3; cap.push([cil(.26,.3,.1,6), '#c28a4a', [Math.cos(a)*.52,.5,Math.sin(a)*.66], [Math.sin(a)*.5,0,-Math.cos(a)*.5]]); } cap.push([cil(.3,.34,.1,6), '#c28a4a', [0,.62,0]]);
    g.add(malla([...cap, [bola(.34,1), V1, [0,.12,1.5], [0,0,0], [.85,.85,1.1]], [cil(.2,.26,.5,6), V1, [0,.06,1.15], [1.4,0,0]], ...ojo(.24,.22,1.66,.08), ...ojo(-.24,.22,1.66,.08), [cono(.1,.3,4), V2, [0,0,-1.35], [-1.6,0,0]]]));
    const al = [[-1,.7,1.5],[1,.7,1.5],[-1,-.8,.8],[1,-.8,.8]].map(([l,z,s]) => { const a = new T.Group(); a.position.set(l*.8,0,z); a.add(malla([[bola(.5,1), V1, [l*.55*s,0,-.2*s], [0,l*.5,0], [1.1*s,.12,.42*s]]])); g.add(a); return [a,l,z]; });
    g.userData.anim = (t) => al.forEach(([a,l,z]) => { a.rotation.z = l*Math.sin(t*1.7+(z<0?1.5:0))*(z>0?.6:.25); a.rotation.y = l*Math.cos(t*1.7)*.2; });
    g.scale.setScalar(1.15); return g;
  },
  caballito() {
    const g = new T.Group(), A = '#ffb52e', B = '#ff7f50', p = [];
    for (let i = 0; i < 26; i++) { const u = i/25; let x = 0, y, z, r; if (u < .6) { y = 1.1-u*2.6; z = Math.sin(u*5.2)*.28; r = .17+Math.sin(u/.6*Math.PI)*.2; } else { const a = (u-.6)/.4*5; const R = .36*(1-(u-.6)*1.6); y = -.62-Math.sin(a)*R*1.1; z = -.16+R-Math.cos(a)*R+.12; r = .15*(1.25-u); }
      p.push([bola(r,1), i%2?A:B, [x,y,z]]); }
    p.push([bola(.27,1), A, [0,1.35,.1]], [cil(.06,.1,.5,6), A, [0,1.26,.48], [1.75,0,0]], [cono(.1,.3,4), B, [0,1.66,0]], [cono(.08,.24,4), B, [0,1.56,-.18], [-.6,0,0]], ...ojo(.2,1.42,.2,.08), ...ojo(-.2,1.42,.2,.08));
    g.add(malla(p)); const al = new T.Group(); al.position.set(0,.4,-.16); al.add(malla([[cono(.34,.5,5), '#fff0c0', [0,0,-.22], [Math.PI/2,0,0], [.15,1,1]]])); g.add(al);
    g.userData.anim = (t) => { al.rotation.y = Math.sin(t*18)*.5; g.rotation.z = Math.sin(t*1.2)*.08; }; g.scale.setScalar(1.2); return g;
  },
  manta() {
    const g = new T.Group(), D = '#27405e', L = '#eaf3f5'; g.add(malla([[bola(1,1), D, [0,.08,0], [0,0,0], [1,.34,1.5]], [bola(.95,1), L, [0,-.06,0], [0,0,0], [.95,.3,1.4]], [cil(.03,.07,3.4,5), D, [0,0,-2.9], [Math.PI/2,0,0]], [caja(.16,.1,.8), D, [.5,-.05,1.6], [0,-.15,0]], [caja(.16,.1,.8), D, [-.5,-.05,1.6], [0,.15,0]], ...ojo(.78,.08,1.05,.09), ...ojo(-.78,.08,1.05,.09)]));
    const ala = (l) => { const f = (a, y) => { const G = new T.BufferGeometry(), v = a.map(([x,z]) => [l*x,y,z]), t = []; for (let i = 1; i < v.length-1; i++) (l > 0 !== y > 0 ? [v[0],v[i],v[i+1]] : [v[0],v[i+1],v[i]]).forEach(q => t.push(...q)); G.setAttribute('position', new T.Float32BufferAttribute(t,3)); G.computeVertexNormals(); return G; };
      const i1 = [[0,1.1],[1.7,.55],[1.7,-.5],[0,-1.1]], i2 = [[0,.55],[1.9,-.55],[0,-.5]], a = new T.Group(), b = new T.Group(); a.position.x = l*.6; b.position.x = l*1.7;
      a.add(malla([[f(i1,.07), D], [f(i1,-.07), L]], matDoble)); b.add(malla([[f(i2,.05), D], [f(i2,-.05), L]], matDoble)); a.add(b); g.add(a); return [a,b,l]; };
    const al = [ala(1), ala(-1)]; g.userData.anim = (t) => al.forEach(([a,b,l]) => { a.rotation.z = l*Math.sin(t*1.3)*.42; b.rotation.z = l*Math.sin(t*1.3-.9)*.55; }); g.scale.setScalar(1.35); return g;
  },
  pulpo() {
    const g = new T.Group(), A = '#e2503f', B = '#ffb08f'; g.add(malla([[bola(.8,2), A, [0,1.15,-.25], [-.4,0,0], [1,1.25,1]], [bola(.55,1), A, [0,.5,.1]], ...ojo(.36,.78,.48,.17), ...ojo(-.36,.78,.48,.17), [bola(.12,0), B, [.4,1.6,0]], [bola(.09,0), B, [-.3,1.8,.1]], [bola(.1,0), B, [.05,1.95,-.1]]]));
    const br = []; for (let i = 0; i < 8; i++) { const r = new T.Group(); r.rotation.y = i*Math.PI/4+.4; let pa = r; const h = []; for (let j = 0; j < 4; j++) { const s = new T.Group(); s.position.set(0, j?0:.35, j?.55:.25); const w = .2-j*.045; s.add(malla([[cil(w*.75,w,.62,6), A, [0,0,.28], [Math.PI/2,0,0]], [bola(w*.5,0), B, [0,-w*.8,.2]], [bola(w*.5,0), B, [0,-w*.7,.42]]])); pa.add(s); pa = s; h.push(s); } g.add(r); br.push(h); }
    g.userData.anim = (t) => br.forEach((h,i) => h.forEach((s,j) => { s.rotation.x = (j===0?.35:j===3?-.7:-.12)+Math.sin(t*1.5+i*1.3-j*.8)*.22; s.rotation.y = Math.sin(t*.9+i*2-j)*.18; })); g.scale.setScalar(1.3); return g;
  },
  medusa() {
    const g = new T.Group(), c = new T.Mesh(new T.SphereGeometry(1,12,6,0,Math.PI*2,0,Math.PI*.52), brillo('#ff8fe0', { transparent: true, opacity: .55, side: T.DoubleSide, depthWrite: false })), n = new T.Mesh(bola(.45,1), brillo('#fff0b8')); n.position.y = .4; g.add(c, n);
    const te = []; for (let i = 0; i < 9; i++) { const a = i/9*Math.PI*2, q = new T.Mesh(cil(.05,.015,2.6+(i%3)*.8,4).translate(0,-1.4,0), brillo(i%2?'#ffc4f1':'#9df5ff')); q.position.set(Math.cos(a)*.62,.05,Math.sin(a)*.62); g.add(q); te.push(q); }
    g.userData.anim = (t) => { const s = Math.sin(t*2); c.scale.set(1+s*.12,1-s*.16,1+s*.12); te.forEach((q,i) => { q.rotation.x = Math.sin(t*1.2+i)*.2; q.rotation.z = Math.cos(t*1.1+i*1.4)*.2; }); }; g.scale.setScalar(1.3); return g;
  },
  rape() {
    const g = new T.Group(), A = '#5b3f58', d = []; for (let i = 0; i < 9; i++) { const a = -1.1+i*.275; d.push([cono(.07,.38,4), '#fffbe3', [Math.sin(a)*.72,-.12,Math.cos(a)*.95+.12], [Math.PI,0,0]], [cono(.07,.42,4), '#fffbe3', [Math.sin(a)*.76,-.42,Math.cos(a)*1.02+.16]]); }
    g.add(malla([[bola(1,2), A, [0,.15,-.1], [0,0,0], [.9,.85,1.1]], [bola(.85,1), '#2a1626', [0,-.22,.35], [0,0,0], [.9,.45,.8]], [bola(.9,1), A, [0,-.55,.2], [.12,0,0], [.95,.35,1.15]], ...ojo(.55,.5,.72,.15), ...ojo(-.55,.5,.72,.15), ...d,
      [cono(.35,.9,4), A, [0,.95,-.5], [-.7,0,0], [.2,1,1]], [cono(.3,.7,4), A, [.95,0,-.3], [0,0,-1.9], [1,1,.3]], [cono(.3,.7,4), A, [-.95,0,-.3], [0,0,1.9], [1,1,.3]], [cil(.04,.06,1.1,5), A, [0,1.35,.6], [.5,0,0]], [cil(.03,.04,.7,5), A, [0,1.75,1.15], [1.5,0,0]]]));
    const c = new T.Group(); c.position.z = -1.1; c.add(malla([[cono(.6,.9,4), A, [0,0,-.25], [Math.PI/2,0,0], [.2,1,1]]])); g.add(c);
    const l = new T.Mesh(bola(.2,1), brillo('#d8fff0')), h = new T.Mesh(bola(.55,1), brillo('#6dffd0', { transparent: true, opacity: .25, depthWrite: false, blending: T.AdditiveBlending })); l.position.set(0,1.72,1.55); h.position.copy(l.position); g.add(l,h);
    g.userData.anim = (t) => { c.rotation.y = Math.sin(t*3)*.4; h.scale.setScalar(1+Math.sin(t*4)*.25); }; g.scale.setScalar(1.35); return g;
  },
  ballena() {
    const g = new T.Group(), A = '#3f6f96', B = '#b9d3dd', pf = [[0,.05],[.6,.75],[2,1.6],[5,2.4],[9,2.6],[13,2.1],[17,1.2],[20,.6],[22,.35]], cu = (e, c, y) => [new T.LatheGeometry(pf.map(([z,r]) => new T.Vector2(r*e,z)), 14), c, [0,y,11], [-Math.PI/2,0,0], [1,1,.86]];
    const p = [cu(1,A,0), cu(.97,B,-.28)]; for (let i = -3; i <= 3; i++) p.push([caja(.1,.12,8), '#8fb2c2', [i*.42,-2.35+Math.abs(i)*.12,4.4]]);
    p.push([cono(.5,1.2,4), A, [0,2,-5], [-.7,0,0], [.3,1,1]], [caja(.12,.12,5), '#23435c', [2.0,-.35,7.3], [0,-.24,0]], [caja(.12,.12,5), '#23435c', [-2.0,-.35,7.3], [0,.24,0]], ...ojo(2.24,.05,4.9,.22), ...ojo(-2.24,.05,4.9,.22)); g.add(malla(p));
    const al = [-1,1].map(l => { const a = new T.Group(); a.position.set(l*2,-1.1,3.2); a.add(malla([[bola(1,1), A, [l*1.7,-.1,-.9], [0,l*.6,0], [2.3,.16,.7]]])); g.add(a); return [a,l]; }), co = new T.Group(); co.position.z = -11; co.add(malla([[bola(1,1), A, [1.6,0,-.8], [0,.5,0], [2,.16,.8]], [bola(1,1), A, [-1.6,0,-.8], [0,-.5,0], [2,.16,.8]]])); g.add(co);
    g.userData.anim = (t) => { co.rotation.x = Math.sin(t*.9)*.35; al.forEach(([a,l]) => a.rotation.z = l*Math.sin(t*.7)*.25); }; g.scale.setScalar(1.3); return g;
  },
};
const matDoble = material({ caustica: .5, side: T.DoubleSide });

export const secretos = {
  pato: () => { const g = malla([[bola(2,2), '#ffd62e', [0,1.6,0], [0,0,0], [1,.8,1.25]], [cono(.9,1.6,6), '#ffd62e', [0,2.3,-2.2], [-1,0,0]], [bola(1.25,2), '#ffd62e', [0,3.9,1]], [bola(.5,1), '#ff7a1f', [0,3.7,2.2], [0,0,0], [1.1,.4,1.2]], ...ojo(.62,4.3,1.9,.24), ...ojo(-.62,4.3,1.9,.24), [bola(.9,1), '#f5bf14', [1.7,1.8,-.1], [0,0,.2], [.4,.6,1.2]], [bola(.9,1), '#f5bf14', [-1.7,1.8,-.1], [0,0,-.2], [.4,.6,1.2]],
    [cil(.85,.75,.45,10), '#ff5a8a', [0,5.15,.9]], ...[0,1,2,3,4].map(i => [cono(.24,.7,4), '#ff5a8a', [Math.cos(i*1.257)*.68,5.65,.9+Math.sin(i*1.257)*.68]])]); return g; },
  arcade: () => { const g = new T.Group(); g.add(malla([[caja(2,4.2,1.7), '#d8344f', [0,2.1,0]], [caja(2.15,.7,1.2), '#ffd23e', [0,4,.45]], [caja(1.6,1.3,.2), '#101820', [0,2.95,.85], [-.15,0,0]], [caja(2,.25,1), '#22303a', [0,1.95,1.1], [.15,0,0]], [cil(.06,.06,.4,6), '#e8e8e8', [-.5,2.2,1.2]], [bola(.16,1), '#ff4444', [-.5,2.45,1.2]], [cil(.1,.1,.1,8), '#4be08a', [.3,2.12,1.2]], [cil(.1,.1,.1,8), '#4bb8ff', [.62,2.12,1.2]], [caja(.5,.5,.1), '#22303a', [0,.9,.87]]]));
    const s = pantalla(['..x.....x..','...x...x...','..xxxxxxx..','.xx.xxx.xx.','xxxxxxxxxxx','x.xxxxxxx.x','x.x.....x.x','...xx.xx...'], '#8bff9e', '#0c2a1c'); const m = new T.Mesh(new T.PlaneGeometry(1.4,1.05), new T.MeshBasicMaterial({ map: s })); m.position.set(0,2.97,.97); m.rotation.x = -.15; g.add(m); g.rotation.z = .12; return g; },
  cabeza: () => { const P = '#8d938c', Q = '#737a74'; return malla([[caja(3,5,2.6), P, [0,2.4,0]], [caja(3.2,.8,2.9), P, [0,4.3,.2]], [caja(.9,2,1), P, [0,3,1.6], [-.15,0,0]], [caja(1.7,.35,.5), Q, [0,1.6,1.4]], [caja(2.6,1,.6), P, [0,.7,1.3]], [caja(.4,2.2,.8), Q, [1.65,3.1,0]], [caja(.4,2.2,.8), Q, [-1.65,3.1,0]], [caja(2.9,1,.5), '#ff5a8a', [0,3.75,1.75]], [caja(1.05,.7,.2), '#8ff0ff', [.68,3.75,2]], [caja(1.05,.7,.2), '#8ff0ff', [-.68,3.75,2]], [cil(.17,.17,3.6,7), '#ffd23e', [1.95,4.2,1.2]], [cil(.18,.18,.5,7), '#ff5a45', [1.95,6,1.2]], [cil(.15,.15,1.7,6), '#ffd23e', [1.2,2.1,1.6], [0,0,1]]]); },
};
// Textura pixelada a partir de un dibujo hecho con letras.
export function pantalla(f, a, b) {
  const c = document.createElement('canvas'), w = f[0].length + 2, h = f.length + 2; c.width = w; c.height = h; const x = c.getContext('2d');
  x.fillStyle = b; x.fillRect(0,0,w,h); f.forEach((l,j) => [...l].forEach((q,i) => { if (q !== '.') { x.fillStyle = typeof a === 'string' ? a : a[q]; x.fillRect(i+1,j+1,1,1); } }));
  const t = new T.CanvasTexture(c); t.magFilter = t.minFilter = T.NearestFilter; t.generateMipmaps = false; t.colorSpace = T.SRGBColorSpace; return t;
}
