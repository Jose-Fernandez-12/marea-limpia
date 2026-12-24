// El océano: relieve, biomas, plantas, basura, criaturas y construcciones.
import * as T from 'three';
import { BIOMAS, BASURA, CRIATURAS, MURALES, SECRETOS, PASAJE } from './datos.js';
import * as M from './modelos.js';
const { caja, cil, bola, cono, dona, unir, material, geoDeco } = M;

export function azar(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const hs = (x, y) => { const n = Math.sin(x*127.1 + y*311.7) * 43758.5453; return n - Math.floor(n); };
function ruido(x, y) { const i = Math.floor(x), j = Math.floor(y), s = q => q*q*(3-2*q), u = s(x-i), v = s(y-j); return (hs(i,j)*(1-u)+hs(i+1,j)*u)*(1-v) + (hs(i,j+1)*(1-u)+hs(i+1,j+1)*u)*v; }
function pesos(x, z) { let t = 0; const w = BIOMAS.map(b => { const d = Math.hypot(x-b.x, z-b.z)/45, q = 1/(1+d*d*d*d); t += q; return q; }); return w.map(q => q/t); }
export function altura(x, z) {
  const w = pesos(x, z); let h = 0; BIOMAS.forEach((b, i) => h += b.fondo*w[i]);
  h += (ruido(x*.045+9, z*.045+4)-.5)*6 + (ruido(x*.14, z*.14)-.5)*2;
  const r = Math.hypot(x, z); return h + Math.max(0, r-238)*.75;
}
export function biomaEn(x, z) { const w = pesos(x, z); return w.indexOf(Math.max(...w)); }

export function crearMundo(esc) {
  const r = azar(2024), vida = BIOMAS.map(() => ({ value: .12 })), choques = [], o = new T.Object3D();
  const libres = [...MURALES.map(m => [m.x, m.z, 9]), ...SECRETOS.map(s => [s.x, s.z, 7]), [145,-72,20]];
  const enPasaje = (x, z) => Math.abs(x-PASAJE.x) < PASAJE.medio+8 && z > PASAJE.z-4 && z < PASAJE.z+22;
  const ocupado = (x, z) => enPasaje(x, z) || libres.some(([a,b,d]) => Math.hypot(x-a, z-b) < d);

  // Relieve
  const g = new T.PlaneGeometry(640, 640, 150, 150).rotateX(-Math.PI/2), p = g.attributes.position, col = new Float32Array(p.count*3), ar = BIOMAS.map(b => new T.Color(b.arena)), ro = BIOMAS.map(b => new T.Color(b.roca)), c = new T.Color(), c2 = new T.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i), h = altura(x, z), w = pesos(x, z); p.setY(i, h); c.setRGB(0,0,0); c2.setRGB(0,0,0);
    w.forEach((q, k) => { c.r += ar[k].r*q; c.g += ar[k].g*q; c.b += ar[k].b*q; c2.r += ro[k].r*q; c2.g += ro[k].g*q; c2.b += ro[k].b*q; });
    const pen = Math.hypot(altura(x+2,z)-h, altura(x,z+2)-h)/2; c.lerp(c2, Math.min(1, Math.max(0, pen*2.2-.5) + ruido(x*.09, z*.09)*.35)); col.set([c.r,c.g,c.b], i*3);
  }
  g.setAttribute('color', new T.BufferAttribute(col, 3)); esc.add(new T.Mesh(g, material()));

  // Siembra una geometría repetida en un bioma. Se corta en grupos para que lo lejano no se dibuje.
  function sembrar(geo, b, n, { radio = 74, esc: [a, z] = [.8,1.8], vaiven = 0, choca = 0, hunde = .1, mat, racimo = 0 } = {}) {
    const B = BIOMAS[b], pts = [], ma = mat || material({ vida: vida[b], vaiven }); let cx = B.x, cz = B.z;
    for (let i = 0, k = 0; pts.length < n && k < n*12; k++) {
      let x, zz; if (racimo && i++ % racimo) { x = cx+(r()-.5)*11; zz = cz+(r()-.5)*11; } else { const q = Math.sqrt(r())*radio, t = r()*6.283; x = cx = B.x+Math.cos(t)*q; zz = cz = B.z+Math.sin(t)*q; }
      if (ocupado(x, zz) || (b === 0 && Math.hypot(x, zz-14) < 5)) continue; pts.push([x, zz, a+r()*(z-a)]);
    }
    const cu = {}; pts.forEach(q => (cu[(q[0]>B.x)+'|'+(q[1]>B.z)] ||= []).push(q));
    for (const l of Object.values(cu)) { const m = new T.InstancedMesh(geo, ma, l.length); l.forEach(([x, zz, s], i) => { const y = altura(x, zz); o.position.set(x, y-hunde*s, zz); o.rotation.set((r()-.5)*.2, r()*6.28, (r()-.5)*.2); o.scale.setScalar(s); o.updateMatrix(); m.setMatrixAt(i, o.matrix); if (choca && s*choca > 1.2) choques.push({ x, y: y+s*.3, z: zz, r: s*choca }); }); m.computeBoundingSphere(); m.boundingSphere.radius += 6; esc.add(m); }
  }
  const G = geoDeco;
  sembrar(G.roca('#c0927a'), 0, 60, { esc: [.7,3.4], choca: 1.1, hunde: .4 });
  sembrar(G.coralRama('#ff5f6d'), 0, 90, { esc: [.9,2.2], racimo: 6 }); sembrar(G.coralRama('#ffa92e'), 0, 80, { esc: [.8,2], racimo: 6 }); sembrar(G.coralRama('#b86bff'), 0, 60, { esc: [.8,2.1], racimo: 5 });
  sembrar(G.coralCerebro('#ff9ec0','#e0588c'), 0, 60, { esc: [.6,1.9], racimo: 4 }); sembrar(G.coralAbanico('#e84a9c'), 0, 60, { esc: [1,2.4], vaiven: .03, racimo: 4 }); sembrar(G.esponja('#ffd23e','#c47a12'), 0, 60, { esc: [.8,2.2], racimo: 4 });
  sembrar(G.anemona(), 0, 26, { esc: [.7,1.4], vaiven: .06 }); sembrar(G.pasto('#4ec98a'), 0, 130, { esc: [.7,1.5], vaiven: .12, racimo: 8 });
  sembrar(G.alga('#5f9e3a','#a9c94a'), 1, 260, { esc: [.9,2], vaiven: .055, radio: 78, racimo: 7 }); sembrar(G.pasto('#7fbf4a'), 1, 200, { esc: [.8,2], vaiven: .12, racimo: 9 }); sembrar(G.roca('#65795a'), 1, 46, { esc: [.8,4], choca: 1.1, hunde: .4 }); sembrar(G.esponja('#ff8b4a','#8f3c14'), 1, 34, { esc: [.8,1.8] });
  sembrar(G.roca('#5d7178'), 2, 70, { esc: [.8,4.4], choca: 1.1, hunde: .4 }); sembrar(G.coralAbanico('#4fd0c0'), 2, 60, { esc: [1,2.6], vaiven: .03, racimo: 5 }); sembrar(G.esponja('#7fb8ff','#2d4f9c'), 2, 50, { esc: [.9,2.4], racimo: 4 }); sembrar(G.pasto('#3d9a8f'), 2, 120, { esc: [.7,1.8], vaiven: .12, racimo: 8 }); sembrar(G.coralRama('#ff7f6b'), 2, 40, { racimo: 5 });
  const luz = material({ vida: vida[3], caustica: 0, emissive: '#2a6f86', emissiveIntensity: .9 });
  sembrar(G.roca('#474478'), 3, 70, { esc: [1,5], choca: 1.1, hunde: .4 }); sembrar(G.hongo(), 3, 130, { esc: [.8,2.6], racimo: 6, mat: luz }); sembrar(G.tubo(), 3, 80, { esc: [.8,2], racimo: 6 });

  const piedra = (l, mat = material()) => new T.Mesh(unir(l), mat);
  const poner = (m, x, z, dy = 0) => { m.position.set(x, altura(x, z)+dy, z); esc.add(m); return m; };

  // Barco del equipo
  const barco = M.barco(); esc.add(barco);

  // Naufragio, partido en dos
  const casco = (n, s) => { const l = []; for (let i = 0; i < n; i++) { const w = Math.min(1, .35+i*.17)*4.4, z = s*i*1.7;
      for (let k = -4; k <= 4; k++) { if (hs(i*3+s, k*7) < .16) continue; const a = k/4*1.35; l.push([caja(1.62,.2,1.66), (i+k)%2 ? '#6d4a36' : '#82593f', [Math.sin(a)*w, 4.6-Math.cos(a)*4.6, z], [0,0,a]]); }
      if (i%2) l.push([dona(w*.96,.16,4,10,Math.PI), '#4a3024', [0,4.6,z], [0,0,Math.PI]]); }
    l.push([caja(5.4,.2,n*1.2), '#94694a', [0,3.4,s*n*.95]]); return l; };
  const madera = material({ side: T.DoubleSide }), w1 = piedra(casco(9, 1), madera); poner(w1, 142, -80, -.6); w1.rotation.set(-.12,.55,.35);
  const w2 = piedra([...casco(7, -1), [cil(.22,.34,15,7), '#5a3c2b', [0,9,-5], [.25,0,.1]], [cil(.1,.1,6,5), '#5a3c2b', [0,13,-5.6], [0,0,1.5]]], madera); poner(w2, 156, -62, -.8); w2.rotation.set(.1,.2,-.45);
  choques.push({ x: 145, y: altura(145,-75)+1, z: -75, r: 4 }, { x: 155, y: altura(155,-68)+1, z: -68, r: 4 });
  const faro = new T.Group(); faro.add(piedra([[cil(1.6,2.3,9,8), '#d9d3c4', [0,4.5,0]], [cil(1.95,2.05,1.8,8), '#e0503f', [0,3,0]], [cil(1.7,1.8,1.6,8), '#e0503f', [0,7,0]], [cil(2.1,2.1,.3,8), '#3b3f45', [0,9.1,0]], [cono(1.7,1.4,8), '#e0503f', [0,12,0]]]));
  const foco = new T.Mesh(cil(1.1,1.1,2,8), new T.MeshBasicMaterial({ color: '#39464c' })); foco.position.y = 10.3; const hazF = new T.Mesh(new T.ConeGeometry(4,34,10,1,true).translate(0,-17,0).rotateX(-Math.PI/2), new T.MeshBasicMaterial({ color: '#fff0b0', transparent: true, opacity: .16, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide })); hazF.position.y = 10.3; hazF.visible = false; faro.add(foco, hazF); poner(faro, 122, -84, -.5); choques.push({ x: 122, y: altura(122,-84)+4, z: -84, r: 3 });

  // Templo del abismo
  const te = [], yT = altura(15, 186); for (let i = 0; i < 12; i++) { const a = i/12*6.283+.26, x = Math.cos(a)*13, z = Math.sin(a)*13; if (z < -10) continue; const h = 7+(i*7%4)*1.6; te.push([cil(.9,1.05,h,8), '#6a66a8', [x,h/2-1,z]], [caja(2.5,.6,2.5), '#8783c9', [x,h-.8,z]], [caja(2.5,.8,2.5), '#57538f', [x,-.4,z]]); choques.push({ x: 15+x, y: yT+2, z: 186+z, r: 1.5 }); }
  const templo = piedra(te); templo.position.set(15, yT, 186); esc.add(templo);
  const rayo = new T.Mesh(cil(3, 7, 62, 16).translate(0,31,0), new T.MeshBasicMaterial({ color: '#7df7e4', transparent: true, opacity: .16, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide, fog: false })); rayo.position.copy(templo.position); rayo.visible = false; esc.add(rayo);

  // Murales pixel art
  const dib = { arrecife: ['....rr......','...rrrr..w..','..r.rr.r.w..','.w..rr..ww..','ww.yyyy.w...','.wyykyyyy...','..yyyyyy.y..','.g..yy..gg..','gg.g...g.g..','.ggg..gg.g..','bbbbbbbbbbbb'], naufragio: ['.....k......','.....kww....','.....kwww...','.....kwwww..','.....kwwwww.','.....k......','rrrrrrrrrrr.','.rryrryrryr.','..rrrrrrrr..','bb.bb.bb.bb.','.bb.bb.bb.bb'], abismo: ['..........w.','.......w..ww','..wwww..w.w.','.wwwwwwwwww.','wwkwwwwwwww.','wwwwwwwwww..','.gggwwwww...','..ggggg.....','............','.y..y..y..y.','yyyyyyyyyyyy'] };
  const murales = MURALES.map((m) => { const q = new T.Group(), pp = m.pal; q.add(piedra([[caja(6.4,.9,2), '#7c857e', [0,0,0]], [caja(.9,6.6,1.3), '#8f9a92', [-2.9,3.4,0]], [caja(.9,6.6,1.3), '#8f9a92', [2.9,3.4,0]], [caja(7.2,1,1.6), '#a3ada4', [0,6.9,0]], [caja(5,5.8,.5), '#5d6661', [0,3.4,-.2]], [caja(1,1,1), pp.borde, [-3.1,7.9,0]], [caja(1,1,1), pp.borde, [3.1,7.9,0]], [caja(1,1,1), pp.luz, [0,7.9,0]]]));
    const t = M.pantalla(dib[m.id], { r: '#ff6a5e', w: '#e9fbff', y: '#ffd23e', g: '#59d99a', b: '#3aa6d8', k: '#12222b' }, pp.oscuro), mt = new T.MeshBasicMaterial({ map: t }), s = new T.Mesh(new T.PlaneGeometry(4.9,4.9), mt); s.position.set(0,3.5,.12); q.add(s);
    q.rotation.y = m.giro; poner(q, m.x, m.z, .1); const f = new T.Vector3(Math.sin(m.giro),0,Math.cos(m.giro)); choques.push({ x: m.x-f.x*1.2, y: q.position.y+3, z: m.z-f.z*1.2, r: 2.6 });
    return { ...m, grupo: q, mat: mt, frente: f, pos: q.position.clone().add(new T.Vector3(f.x*3, 3.4, f.z*3)) }; });

  // Secretos
  const giro = { pato: .8, arcade: -2.4, cabeza: 3.6 }, secretos = SECRETOS.map(s => { const m = M.secretos[s.id](); const q = new T.Group(); q.add(m); q.rotation.y = giro[s.id]; poner(q, s.x, s.z, -.3); choques.push({ x: s.x, y: q.position.y+2, z: s.z, r: s.id === 'arcade' ? 1.3 : 2.4 }); return { ...s, grupo: q, pos: q.position.clone().add(new T.Vector3(0,2.5,0)) }; });

  // Pasaje de vista lateral, con perlas en forma de marcianito
  const arco = (x) => { const l = [], cs = ['#ff5a45','#ffd23e','#3fd0c0','#f4f1e4']; let k = 0; for (let y = 0; y < 9; y++) for (const z of [-5,5]) l.push([caja(1.1,1.1,1.1), cs[k++%4], [0,y*1.1+.3,z]]); for (let z = -4; z <= 4; z++) l.push([caja(1.1,1.1,1.1), cs[k++%4], [0,9.9,z*1.12]]); return poner(piedra(l), x, PASAJE.z); };
  arco(PASAJE.x-PASAJE.medio); arco(PASAJE.x+PASAJE.medio);
  const perlas = [], inv = ['..x.....x..','...x...x...','..xxxxxxx..','.xx.xxx.xx.','xxxxxxxxxxx','x.xxxxxxx.x','x.x.....x.x','...xx.xx...']; let yp = -99; for (let x = -8; x <= 8; x++) yp = Math.max(yp, altura(PASAJE.x+x, PASAJE.z));
  inv.forEach((f, j) => [...f].forEach((q, i) => { if (q === 'x') perlas.push({ id: perlas.length, x: PASAJE.x+(i-5)*1.25, y: yp+2.4+(7-j)*1.25, z: PASAJE.z }); }));
  const mPer = new T.InstancedMesh(bola(.36,1), new T.MeshBasicMaterial({ color: '#fff3d6' }), perlas.length); mPer.frustumCulled = false; esc.add(mPer);

  // Basura
  const basura = [], bolsaTipos = BASURA.flatMap((t, i) => Array(t.frec).fill(i));
  BIOMAS.forEach((b, bi) => { for (let i = 0, k = 0; i < b.n && k < 999; k++) { let x, z, tipo = bolsaTipos[r()*bolsaTipos.length|0]; if (bi === 0 && i < 4) { [x, z] = [[1.5,17],[-1.5,21],[3,25],[-2,30]][i]; tipo = [0,1,2,0][i]; } else { const q = 8+Math.sqrt(r())*56, a = r()*6.283; x = b.x+Math.cos(a)*q; z = b.z+Math.sin(a)*q; if (libres.some(([u,v,d]) => Math.hypot(x-u,z-v) < d*.6)) continue; if (choques.some(h => Math.hypot(x-h.x,z-h.z) < h.r+.8) || biomaEn(x,z) !== bi) continue; }
      const d = BASURA[tipo], y = altura(x, z) + (d.flota ? 2+r()*4 : .7); basura.push({ id: basura.length, tipo, b: bi, x, y, z, g: r()*6.28, valor: Math.round(d.valor*b.mult), vivo: true, lote: 0 }); i++; } });
  const matB = material({ caustica: .6, emissive: '#ffffff', emissiveIntensity: .1 }), lotes = BASURA.map((t, i) => { const l = basura.filter(q => q.tipo === i), m = new T.InstancedMesh(M.geoBasura[t.id](), matB, l.length); l.forEach((q, k) => q.lote = k); m.frustumCulled = false; esc.add(m); return m; });

  // Criaturas y sus recorridos
  const an = MURALES[0], ruta = { payaso: [14,-20,0,0,1.9], tortuga: [-6,-6,24,.13,7], caballito: [-120,-104,2.5,.1,3.2], manta: [-135,-60,34,.1,14], pulpo: [131,-66,.01,0,.2], medusa: [-14,150,9,.06,9], rape: [44,176,11,.16,4], ballena: [15,165,46,.075,27] };
  const cr = CRIATURAS.map(d => { const m = M.criaturas[d.id](), [x,z,R,v,dy] = ruta[d.id]; const y = altura(x, z)+dy; m.visible = d.id !== 'ballena'; esc.add(m); return { ...d, m, x, y, z, R, v, pos: m.position, mira: 0 }; });
  { const a = new T.Mesh(G.anemona(), material({ vida: vida[0] })); a.scale.setScalar(1.5); a.position.set(14, altura(14,-20)-.1, -20); esc.add(a); }

  // Cardúmenes
  const nPez = 16, card = [[0,-12,'#ffd23e'],[-30,25,'#4bc7ff'],[34,20,'#ff7f9f'],[20,-45,'#ffd23e',1],[-20,-40,'#ff9a3d',1],[45,-5,'#9dff9a',1],[-120,-50,'#c9f24f'],[-160,-90,'#f7f7e0'],[125,-45,'#9fd8ff'],[160,-90,'#f2f7ff'],[0,185,'#79ffe1'],[40,150,'#c9a2ff']].map(([x,z,c,extra]) => ({ x, z, c: new T.Color(c), extra, y: altura(x,z)+6 }));
  const mPez = new T.InstancedMesh(G.pez(), material({ caustica: .4 }), nPez*card.length); mPez.frustumCulled = false; card.forEach((q, i) => { for (let k = 0; k < nPez; k++) mPez.setColorAt(i*nPez+k, q.c); }); esc.add(mPez);
  const ocul = new T.Matrix4().makeScale(0,0,0), d = new T.Object3D(); d.rotation.order = 'YXZ';

  let vuelta = 0;
  function actualizar(t, dt, jug, est) {
    barco.position.y = Math.sin(t*.8)*.15; barco.rotation.z = Math.sin(t*.7)*.03; hazF.rotation.y = t*.5;
    murales.forEach(m => { const v = est.murales.includes(m.id) ? 1 : .8+Math.sin(t*2.5)*.2; m.mat.color.setScalar(v); });
    // Solo se anima lo cercano; el resto se refresca por turnos.
    if (rayo.visible) rayo.material.opacity = .15*Math.max(0, Math.min(1, (125-Math.hypot(jug.x-15, jug.z-186))/70));
    vuelta++; for (const q of basura) { if (q.vivo && Math.abs(q.x-jug.x)+Math.abs(q.z-jug.z) > 50 && (q.id+vuelta)%40) continue; if (!q.vivo) { if (!q.oculto) { lotes[q.tipo].setMatrixAt(q.lote, ocul); lotes[q.tipo].instanceMatrix.needsUpdate = true; q.oculto = true; } continue; }
      const fl = BASURA[q.tipo].flota; d.position.set(q.vx ?? q.x, (q.vy ?? q.y)+Math.sin(t*1.2+q.g)*(fl?.35:.1), q.vz ?? q.z); d.rotation.set(fl ? .2 : .5, q.g+t*.35, fl ? 0 : .5); d.scale.setScalar((q.esc ?? 1)*1.15); d.updateMatrix(); lotes[q.tipo].setMatrixAt(q.lote, d.matrix); lotes[q.tipo].instanceMatrix.needsUpdate = true; }
    for (const q of cr) { if (!q.m.visible) continue; if (q.R > 1) { const a = t*q.v; q.pos.set(q.x+Math.cos(a)*q.R, q.y+Math.sin(t*.4)*1.2, q.z+Math.sin(a)*q.R); const suelo = altura(q.pos.x, q.pos.z)+(q.id === 'ballena' ? 7 : 2); if (q.pos.y < suelo) q.pos.y = suelo; q.m.rotation.y = Math.atan2(-Math.sin(a), Math.cos(a)); } else { q.pos.set(q.x, q.y, q.z); if (q.id === 'pulpo') q.m.rotation.y = Math.atan2(jug.x-q.x, jug.z-q.z); } q.m.userData.anim(t); }
    card.forEach((q, i) => { const ver = !q.extra || est.murales.includes('arrecife'), a = t*.16+i*2, cx = q.x+Math.cos(a)*13, cz = q.z+Math.sin(a)*13, lejos = Math.hypot(cx-jug.x, cz-jug.z) > 95; if (lejos && q.dorm) return; q.dorm = lejos;
      for (let k = 0; k < nPez; k++) { if (!ver || lejos) { mPez.setMatrixAt(i*nPez+k, ocul); continue; } const u = hs(k,i), v = hs(i+3,k+7); d.position.set(cx+(u-.5)*6+Math.sin(t*1.1+k)*.4, q.y+(v-.5)*4+Math.sin(t*.9+k*2)*.4, cz+(hs(k+5,i)-.5)*6); d.rotation.set(0, Math.atan2(-Math.sin(a), Math.cos(a))+Math.sin(t*6+k*2)*.16, 0); d.scale.setScalar(.8+u*.6); d.updateMatrix(); mPez.setMatrixAt(i*nPez+k, d.matrix); } }); mPez.instanceMatrix.needsUpdate = true;
    if (Math.hypot(jug.x-PASAJE.x, jug.z-PASAJE.z) < 90) { perlas.forEach((q, i) => { if (est.perlas.includes(q.id)) mPer.setMatrixAt(i, ocul); else { d.position.set(q.x, q.y+Math.sin(t*2+q.x)*.12, q.z); d.rotation.set(0,0,0); d.scale.setScalar(1); d.updateMatrix(); mPer.setMatrixAt(i, d.matrix); } }); mPer.instanceMatrix.needsUpdate = true; }
  }
  function aplicar(est) { // efectos permanentes de los puzzles
    if (est.murales.includes('naufragio')) { hazF.visible = true; foco.material.color.set('#fff3b8'); }
    if (est.murales.includes('abismo')) { rayo.visible = true; cr.find(q => q.id === 'ballena').m.visible = true; }
  }
  return { vida, choques, barco, murales, secretos, perlas, basura, criaturas: cr, actualizar, aplicar };
}
