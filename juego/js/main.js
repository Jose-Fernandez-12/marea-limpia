import * as T from 'three';
import { BIOMAS, BASURA, MEJORAS, CRIATURAS, MURALES, SECRETOS, PASAJE, LIMITE } from './datos.js';
import { buzo as crearBuzo, criaturas as modelos, uT } from './modelos.js';
import { crearMundo, altura, biomaEn } from './mundo.js';
import { crearPuzzle } from './puzzle.js';
import * as son from './sonido.js';

const $ = (i) => document.getElementById(i), B = document.body, lim = (v, a, b) => Math.min(b, Math.max(a, v));
const calma = matchMedia('(prefers-reduced-motion: reduce)').matches, CLAVE = 'marea-limpia-1';

// ---------- Partida ----------
const nueva = () => ({ v: 1, monedas: 0, carga: 0, valor: 0, basura: [], traje: 0, bolsa: 0, aletas: 0, guante: 0, criaturas: [], murales: [], secretos: [], perlas: [], pasaje: false, final: false, mudo: false, pos: null });
let est = nueva();
const cargarDatos = (d) => { if (d && d.v === 1) est = { ...nueva(), ...d }; };
try { cargarDatos(JSON.parse(localStorage.getItem(CLAVE))); } catch {}
let borrar = false;
const guardar = () => { if (borrar) return; if (modo !== 'titulo') est.pos = [jug.pos.x, jug.pos.y, jug.pos.z, cam.g]; try { localStorage.setItem(CLAVE, JSON.stringify(est)); } catch {} };
const val = (k) => MEJORAS[k].valores[est[k]];

// ---------- Escena ----------
const lienzo = $('mundo'), ren = new T.WebGLRenderer({ canvas: lienzo, antialias: true, powerPreference: 'high-performance' });
let prBase = Math.min(devicePixelRatio || 1, 1.75), pixelado = 0;
const esc = new T.Scene(), camara = new T.PerspectiveCamera(62, 1, .1, 420); esc.fog = new T.FogExp2('#1fa3b8', .018);
const cielo = new T.HemisphereLight('#d9fbff', '#6b7f6a', 2.1), sol = new T.DirectionalLight('#fff4d0', 1.7); sol.position.set(.4, 1, .25); esc.add(cielo, sol);
const lampara = new T.PointLight('#fff1cf', 0, 34, 1.6); esc.add(lampara);
const hor = { value: new T.Color() };
const domo = new T.Mesh(new T.SphereGeometry(300, 20, 12), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, depthTest: false, uniforms: { hor, luz: { value: 1 } }, vertexShader: 'varying vec3 d; void main(){ d=normalize(position); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'uniform vec3 hor; uniform float luz; varying vec3 d; void main(){ float a=normalize(d).y; vec3 c=mix(hor,hor*.45,smoothstep(0.,-.8,a)); c=mix(c,hor*1.25+vec3(.12,.3,.28)*luz,smoothstep(.04,1.,a)); gl_FragColor=vec4(c,1.); \n#include <colorspace_fragment>\n}' })); domo.renderOrder = -10; domo.frustumCulled = false; esc.add(domo);
const sup = new T.Mesh(new T.PlaneGeometry(500, 500).rotateX(Math.PI/2), new T.ShaderMaterial({ side: T.DoubleSide, transparent: true, depthWrite: false, uniforms: { uT, hor }, vertexShader: 'varying vec3 w; varying float q; void main(){ vec4 p=modelMatrix*vec4(position,1.); w=p.xyz; vec4 v=viewMatrix*p; q=length(v.xyz); gl_Position=projectionMatrix*v; }', fragmentShader: 'uniform float uT; uniform vec3 hor; varying vec3 w; varying float q; void main(){ vec2 p=w.xz*.32; float v=sin(p.x*1.1+uT*.9+sin(p.y*.9+uT*.7)*1.6)*sin(p.y*1.2-uT*.8+sin(p.x*.8-uT*.6)*1.7); float k=pow(1.-abs(v),5.); float f=exp(-q*q*.00016); gl_FragColor=vec4(mix(hor,mix(vec3(.12,.62,.68),vec3(.85,1.,.95),k),f),f); \n#include <colorspace_fragment>\n}' })); esc.add(sup);

// Rayos de sol y plancton
const rayos = new T.Group(); { const c = document.createElement('canvas'); c.width = 32; c.height = 64; const x = c.getContext('2d'); for (let i = 0; i < 32; i++) for (let j = 0; j < 64; j++) { x.fillStyle = `rgba(255,255,255,${Math.sin(i/31*Math.PI)**2*Math.sin((j/63)**.6*Math.PI)})`; x.fillRect(i, j, 1, 1); } const t = new T.CanvasTexture(c); for (let i = 0; i < 9; i++) { const m = new T.Mesh(new T.PlaneGeometry(4+i%3*2.5, 44), new T.MeshBasicMaterial({ map: t, color: '#d8fff0', transparent: true, opacity: .1, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide, fog: false })); m.userData = { a: i*2.4, d: 12+i%4*8 }; m.rotation.order = 'YXZ'; rayos.add(m); } esc.add(rayos); }
const NP = 260, pPos = new Float32Array(NP*3).map(() => (Math.random()-.5)*44), pGeo = new T.BufferGeometry(); pGeo.setAttribute('position', new T.BufferAttribute(pPos, 3)); const plancton = new T.Points(pGeo, new T.PointsMaterial({ color: '#e8fff4', size: .1, transparent: true, opacity: .55, depthWrite: false })); plancton.frustumCulled = false; esc.add(plancton);
const burb = Array.from({ length: 22 }, () => ({ v: 0, p: new T.Vector3(), s: .1 })), mBurb = new T.InstancedMesh(new T.IcosahedronGeometry(1, 1), new T.MeshBasicMaterial({ color: '#e4ffff', transparent: true, opacity: .5 }), 22); mBurb.frustumCulled = false; esc.add(mBurb);

const mundo = crearMundo(esc), buzo = crearBuzo(); buzo.rotation.order = 'YXZ'; esc.add(buzo);
const jug = { pos: new T.Vector3(0, altura(0, 9)+5, 9), vel: new T.Vector3(), giro: 0, inc: 0 }, cam = { g: 0, i: -.12, p: new T.Vector3(), d: 7.5, mira: 0 };
let modo = 'titulo', panel = false, listo = false, tiempo = 0;

// ---------- Pantalla ----------
function medir() { const w = innerWidth, h = innerHeight; camara.aspect = w/h; camara.fov = w < h ? 74 : 60; camara.updateProjectionMatrix(); ren.setPixelRatio(pixelado ? pixelado/h : prBase); ren.setSize(w, h, false); lienzo.classList.toggle('px', !!pixelado); puzzle.medir(); }
const pixelar = (alto) => { if (pixelado !== alto) { pixelado = alto; medir(); } };
const puzzle = crearPuzzle($('pixel'), son.toca);
addEventListener('resize', medir);

// Retratos para el álbum, hechos con los mismos modelos del juego
const fotos = {}; { ren.setPixelRatio(1); ren.setSize(240, 190, false); ren.setClearColor(0, 0); const e = new T.Scene(), c = new T.PerspectiveCamera(32, 240/190, .1, 300); e.add(new T.HemisphereLight('#ffffff', '#7fb0b0', 2.6)); const l = new T.DirectionalLight('#ffffff', 2); l.position.set(2,3,4); e.add(l);
  for (const k in modelos) { const m = modelos[k](); m.userData.anim(1.2); m.position.set(0,0,0); e.add(m); const b = new T.Box3().setFromObject(m), s = b.getBoundingSphere(new T.Sphere()); c.position.copy(s.center).add(new T.Vector3(.75, .32, .8).normalize().multiplyScalar(s.radius*3.1)); c.lookAt(s.center); ren.render(e, c); fotos[k] = lienzo.toDataURL(); e.remove(m); } }

// ---------- Avisos ----------
let tAviso, tFicha; const avisar = (t, ms = 2400) => { const a = $('aviso'); a.textContent = t; a.classList.toggle('bajo', $('ficha').classList.contains('si')); a.classList.add('si'); clearTimeout(tAviso); tAviso = setTimeout(() => a.classList.remove('si'), ms); };
function ficha(img, sub, tit, txt) { const f = $('ficha'); f.querySelector('img').src = img; f.querySelector('small').textContent = sub; f.querySelector('h2').textContent = tit; f.querySelector('p').textContent = txt; f.classList.add('si'); $('aviso').classList.add('bajo'); clearTimeout(tFicha); tFicha = setTimeout(() => f.classList.remove('si'), 7500); }
$('ficha').onclick = () => $('ficha').classList.remove('si');

// ---------- Limpieza y vida de cada zona ----------
const total = BIOMAS.map((_, i) => mundo.basura.filter(q => q.b === i).length);
const limpio = (i) => mundo.basura.reduce((s, q) => s + (q.b === i && !q.vivo), 0) / total[i];
function restaurar() { const s = new Set(est.basura); mundo.basura.forEach(q => { q.vivo = !s.has(q.id); q.oculto = false; q.yendo = 0; q.esc = 1; }); BIOMAS.forEach((_, i) => mundo.vida[i].value = metaVida(i)); if (est.pos) { jug.pos.set(...est.pos.slice(0,3)); cam.g = jug.giro = est.pos[3]; } mundo.aplicar(est); son.silencio(est.mudo); $('bSonido').classList.toggle('no', est.mudo); hud(); }
const metaVida = (i) => .12 + .88*Math.min(1, limpio(i)*1.15);

function hud() { $('monedas').textContent = est.monedas; $('cargaTxt').textContent = `Bolsa ${est.carga}/${val('bolsa')}`; $('cargaBarra').style.width = est.carga/val('bolsa')*100+'%'; document.querySelector('.carga').classList.toggle('llena', est.carga >= val('bolsa')); }
let faltaSitio = 0;
function recoger(dt) {
  const R = val('guante'), b = jug.pos;
  for (const q of mundo.basura) { if (!q.vivo) continue; const t = BASURA[q.tipo];
    if (q.yendo) { q.yendo += dt*3.2; const k = Math.min(1, q.yendo-1); q.vx = q.x+(b.x-q.x)*k*k; q.vy = q.y+(b.y-q.y)*k*k; q.vz = q.z+(b.z-q.z)*k*k; q.esc = 1-k*.7; if (k >= 1) { q.vivo = false; est.basura.push(q.id); son.toca('recoge'); hud(); const p = limpio(q.b); if (p === 1) { son.toca('mejora'); avisar(`${BIOMAS[q.b].nombre}: ¡100 % limpio!`, 4000); } else if (est.basura.length === 1) avisar('¡Bien! Cada pieza le devuelve color al arrecife'); guardar(); } continue; }
    const dx = q.x-b.x, dy = q.y-b.y, dz = q.z-b.z; if (dx*dx+dy*dy+dz*dz > R*R) continue;
    if (est.carga+t.peso > val('bolsa')) { if (tiempo > faltaSitio) { faltaSitio = tiempo+6; son.toca('lleno'); avisar(est.carga >= val('bolsa') ? 'Bolsa llena. Descárgala en el barco' : `${t.nombre} no cabe. Descarga en el barco`); } continue; }
    q.yendo = 1; est.carga += t.peso; est.valor += q.valor; hud(); }
}
function descargar() { if (!est.carga || Math.hypot(jug.pos.x, jug.pos.z) > 8 || jug.pos.y < -11) return; const v = est.valor; est.monedas += v; est.carga = est.valor = 0; son.toca('moneda'); avisar(`Descargaste la basura: +${v} monedas`); hud(); guardar(); }
// Cada nivel pide antes el traje de ese nivel: así nadie se queda sin monedas para avanzar.
const falta = (k) => k !== 'traje' && est[k] < MEJORAS[k].costos.length && est[k] > est.traje;
function comprar(k) { const c = MEJORAS[k].costos[est[k]]; if (c === undefined || est.monedas < c || falta(k)) return; est.monedas -= c; est[k]++; son.toca('mejora'); hud(); guardar(); abrir('Mejoras'); }

// ---------- Criaturas, secretos y murales ----------
const v3 = new T.Vector3(), dirCam = new T.Vector3();
function descubrir(dt) { camara.getWorldDirection(dirCam); for (const q of mundo.criaturas) { if (!q.m.visible || est.criaturas.includes(q.id)) continue; const d = q.pos.distanceTo(jug.pos); v3.copy(q.pos).sub(camara.position).normalize(); if (d < q.rango && v3.dot(dirCam) > .6) { if ((q.mira += dt) > .7) { est.criaturas.push(q.id); est.monedas += q.premio; son.toca(q.id === 'ballena' ? 'ballena' : 'descubre'); ficha(fotos[q.id], `Nueva criatura, +${q.premio} monedas`, q.nombre, q.dato); hud(); guardar(); } } else q.mira = 0; } }
let acc = null;
function buscarAccion() {
  let a = null; const p = jug.pos;
  if (modo === '3d') {
    if (Math.hypot(p.x, p.z) < 9 && p.y > -12) a = { t: 'Mejorar equipo', f: () => abrir('Mejoras') };
    for (const m of mundo.murales) if (m.pos.distanceTo(p) < 7) a = { t: est.murales.includes(m.id) ? 'Volver a jugar' : 'Entrar al mural', f: () => entrar(m) };
    for (const s of mundo.secretos) if (s.pos.distanceTo(p) < 7) a = { t: s.id === 'arcade' ? 'Presionar Start' : 'Saludar', f: () => secreto(s) };
  }
  if (a?.t !== acc?.t) { $('accion').hidden = !a; if (a) $('accion').textContent = a.t; } acc = a;
}
const actuar = () => acc && !panel && acc.f();
$('accion').onclick = actuar;
// Con un pulgar en la palanca el navegador no genera "click" para el segundo dedo.
$('accion').addEventListener('touchend', (e) => { e.preventDefault(); actuar(); }, { passive: false });
function secreto(s) { const n = !est.secretos.includes(s.id); if (n) { est.secretos.push(s.id); est.monedas += 40; hud(); guardar(); } if (s.id === 'arcade') { const r = lienzo.classList.toggle('retro'); son.toca('pixel'); pixelar(r ? 170 : 0); } else son.toca(s.id === 'pato' ? 'cuac' : 'descubre'); avisar(`${s.nombre}. ${s.txt}${n ? ' +40 monedas' : ''}`, 5000); }

// ---------- Cambio de 3D a pixel art ----------
const espera = (ms) => new Promise(r => setTimeout(r, ms)); let foco = null;
const base = () => lienzo.classList.contains('retro') ? 170 : 0;
async function entrar(m) {
  if (modo !== '3d') return; modo = 'transicion'; B.classList.add('paso'); soltar(); foco = m; $('aviso').classList.remove('si'); $('ficha').classList.remove('si'); son.toca('pixel');
  if (!calma) for (const h of [0, 0, 260, 170, 110, 70, 44, 26]) { if (h) pixelar(h); await espera(120); }
  $('velo').classList.add('si'); await espera(230); $('salaNombre').textContent = m.nombre; B.classList.add('dos'); modo = '2d';
  puzzle.abrir(m, (ok) => salir(m, ok), (i, n, p) => { $('salaPista').textContent = `Sala ${i+1} de ${n}. ${p}`; }); son.chip(true); $('velo').classList.remove('si');
}
async function salir(m, ok) {
  if (modo !== '2d') return; modo = 'transicion'; $('velo').classList.add('si'); await espera(230); puzzle.cerrar(); son.chip(false); B.classList.remove('dos'); $('velo').classList.remove('si');
  const nuevo = ok && !est.murales.includes(m.id); if (nuevo) { est.murales.push(m.id); est.monedas += m.premio; mundo.aplicar(est); }
  foco = null; cam.p.set(1e4, 0, 0); // la cámara vuelve detrás del buzo mientras todo está pixelado
  if (!calma) for (const h of [26, 44, 70, 110, 170, 260]) { pixelar(h); await espera(90); } pixelar(base()); modo = '3d'; B.classList.remove('paso');
  if (nuevo) { son.toca(m.id === 'abismo' ? 'ballena' : 'mejora'); avisar(`${m.final}. +${m.premio} monedas`, 5000); hud(); guardar(); }
}
let murSal = null; $('bSalir').onclick = () => { murSal = foco; if (murSal) salir(murSal, false); }; $('bDeshacer').onclick = () => puzzle.deshacer(); $('bReiniciar').onclick = () => puzzle.reiniciar();

// ---------- Objetivo ----------
function objetivo() {
  const M = (id) => { const m = mundo.murales.find(q => q.id === id); return { p: m.pos }; }, barco = { p: v0.set(0, -5, 0) }, basuraCerca = (tope) => { let d = 1e9, r = null; for (const q of mundo.basura) if (q.vivo && !q.yendo && -q.y < tope) { const e = Math.hypot(q.x-jug.pos.x, q.y-jug.pos.y, q.z-jug.pos.z); if (e < d) { d = e; r = q; } } return r && { p: v1.set(r.x, r.y, r.z) }; }, tope = val('traje');
  if (!est.basura.length) return { t: 'Acércate a la basura para recogerla', ...basuraCerca(tope) };
  if (est.carga >= val('bolsa')-1) return { t: 'Bolsa llena: llévala al barco', ...barco };
  const c = MEJORAS.traje.costos[est.traje]; if (c && est.monedas >= c) return { t: 'Ya te alcanza para el traje. Ve al barco', ...barco };
  if (c && est.monedas+est.valor >= c) return { t: 'Descarga en el barco y compra el traje', ...barco };
  if (!est.murales.includes('arrecife')) return { t: 'Encuentra el mural del coral', ...M('arrecife') };
  if (est.traje === 0) return { t: `Junta ${c} monedas para bajar más`, ...basuraCerca(tope) };
  if (!est.pasaje) return { t: 'Cruza los arcos del bosque de algas', p: v1.set(PASAJE.x+PASAJE.medio, altura(PASAJE.x+PASAJE.medio, PASAJE.z)+4, PASAJE.z) };
  if (!est.murales.includes('naufragio')) return { t: 'Explora la bahía del naufragio', ...M('naufragio') };
  if (est.traje === 1) return { t: `Junta ${c} monedas para llegar al abismo`, ...basuraCerca(tope) };
  if (!est.murales.includes('abismo')) return { t: 'Baja a la puerta del abismo', ...M('abismo') };
  if (!est.criaturas.includes('ballena')) return { t: 'Sigue el canto', p: mundo.criaturas.find(q => q.id === 'ballena').pos };
  const b = basuraCerca(tope); if (b) return { t: `Termina de limpiar: faltan ${mundo.basura.length-est.basura.length}`, ...b };
  return { t: 'El océano está limpio. Gracias, buzo' };
}
const v0 = new T.Vector3(), v1 = new T.Vector3(), marcas = {};
function marca(id, clase, txt, p, dist, desv = 0) { let m = marcas[id]; if (!m) { m = marcas[id] = document.createElement('div'); m.className = 'marca '+clase; m.innerHTML = '<span></span><em style="font-style:normal"></em>'; m.firstChild.textContent = txt; $('marcas').append(m); } if (!p) { m.style.display = 'none'; return; }
  v3.copy(p).project(camara); const W = innerWidth, H = innerHeight; let x = v3.x, y = v3.y; if (v3.z > 1) { x = -x; y = -y; const k = Math.max(Math.abs(x), Math.abs(y), .001); x /= k; y /= k; } const X = lim((x+1)/2*W, 34, W-34), Y = lim((1-y)/2*H + desv, 130, H-190 < 180 ? H-70 : H-190); m.style.display = ''; m.style.transform = `translate(${X|0}px,${Y|0}px) translate(-50%,-50%)`; m.pX = X; m.pY = Y; m.lastChild.textContent = dist ? Math.round(p.distanceTo(jug.pos))+' m' : ''; }
let tMeta = 0, obj = {};
function marcar(dt) { if ((tMeta -= dt) < 0) { tMeta = .4; obj = objetivo(); $('meta').textContent = modo === 'lateral' ? 'Vista lateral: junta las perlas' : obj.t; if (obj.p) obj.p = obj.p.clone(); }
  const lat = modo === 'lateral', esBarco = obj.p && obj.p.y === -5 && !obj.p.x; marca('meta', 'meta', esBarco ? 'B' : '!', !lat && obj.p && obj.p.distanceTo(jug.pos) > 5 ? obj.p : null, true); marca('barco', 'barco', 'B', !lat && !esBarco && Math.hypot(jug.pos.x, jug.pos.z) > 22 ? v0.set(0,-5,0) : null, true);
  const a = marcas.meta, b = marcas.barco; if (a && b && a.style.display !== 'none' && b.style.display !== 'none' && Math.abs(a.pX-b.pX) < 46 && Math.abs(a.pY-b.pY) < 52) b.style.transform = `translate(${b.pX|0}px,${(a.pY+56)|0}px) translate(-50%,-50%)`;
  let n = null, d = 34; if (!lat) for (const q of mundo.criaturas) if (q.m.visible && !est.criaturas.includes(q.id)) { const e = q.pos.distanceTo(jug.pos); if (e < d) { d = e; n = q.pos; } } marca('nueva', 'nueva', '?', n, false); }

// ---------- Paneles ----------
const dibujaMapa = (c) => { const N = 96, x = c.getContext('2d'); c.width = c.height = N; const k = (q) => (q/N*2-1)*265, inv = (v) => Math.round((v/265+1)/2*N), co = BIOMAS.map(b => new T.Color(b.mapa)), t = new T.Color(); for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const X = -k(i+.5), Z = -k(j+.5), h = altura(X, Z), r = Math.hypot(X, Z); if (r > 262) { x.fillStyle = '#d9c08a'; } else { t.copy(co[biomaEn(X, Z)]).multiplyScalar(.72+Math.round((h%7+7)%7/7)*.22); x.fillStyle = '#'+t.getHexString(); } x.fillRect(i, j, 1, 1); }
  const pt = (X, Z, f, s = 3) => { const a = inv(-X), b = inv(-Z); x.fillStyle = '#12222b'; x.fillRect(a-(s>>1)-1, b-(s>>1)-1, s+2, s+2); x.fillStyle = f; x.fillRect(a-(s>>1), b-(s>>1), s, s); }; pt(0, 0, '#ffffff', 5); mundo.murales.forEach(m => { if (est.murales.includes(m.id) || m.id === 'arrecife' || est.traje > 0) pt(m.x, m.z, est.murales.includes(m.id) ? '#6dffb0' : '#ffd23e'); }); mundo.secretos.forEach(s => est.secretos.includes(s.id) && pt(s.x, s.z, '#ff8fe0')); pt(jug.pos.x, jug.pos.z, '#ff5a45', 4); };
const vistas = {
  Mejoras: (c) => { c.innerHTML = `<p class="saldo">Tienes ${est.monedas} monedas</p>` + Object.entries(MEJORAS).map(([k, m]) => { const n = est[k], co = m.costos[n]; return `<div class="mejora"><div><h3>${m.nombre}</h3><p>${m.txt(m.valores[n])}${co ? `. Siguiente: ${m.valores[n+1]}` : ''}</p><div class="puntos">${m.valores.map((_, i) => `<i class="${i <= n ? 'on' : ''}"></i>`).join('')}</div></div><button class="compra" data-k="${k}" ${!co || est.monedas < co || falta(k) ? 'disabled' : ''}>${falta(k) ? 'Pide traje' : co || 'Al máximo'}</button></div>`; }).join(''); c.querySelectorAll('.compra').forEach(b => b.onclick = () => comprar(b.dataset.k)); },
  Criaturas: (c) => { c.innerHTML = `<div class="album">${CRIATURAS.map(q => { const s = est.criaturas.includes(q.id); return `<figure class="${s ? '' : 'no'}"><img src="${fotos[q.id]}" alt="">${s ? q.nombre : 'Sin descubrir'}<small>${s ? q.dato : BIOMAS.find(b => b.id === q.bioma).nombre}</small></figure>`; }).join('')}</div><h3 class="sub">Rarezas: ${est.secretos.length} de ${SECRETOS.length}</h3>${SECRETOS.map(s => `<p style="margin:4px 0">${est.secretos.includes(s.id) ? `${s.nombre}. ${s.txt}` : 'Algo raro te espera por ahí'}</p>`).join('')}`; },
  Mapa: (c) => { c.innerHTML = `<canvas id="mapa" aria-label="Mapa del océano"></canvas>${BIOMAS.map((b, i) => { const p = Math.floor(limpio(i)*100); return `<div class="zona"><span>${b.nombre}</span><div><i style="width:${p}%;background:${b.mapa}"></i></div><span>${p} %</span></div>`; }).join('')}<p style="margin:14px 0 0;font-size:14px">Tú: rojo. Barco: blanco. Murales: amarillo, o verde si ya los resolviste.</p><button class="compra" id="bBorrar" style="margin-top:14px;padding:0 18px;background:#0b344018;box-shadow:none;font-size:16px">Empezar de cero</button>`; dibujaMapa($('mapa')); $('bBorrar').onclick = (e) => { if (e.target.dataset.s) { borrar = true; try { localStorage.removeItem(CLAVE); } catch {} location.reload(); } else { e.target.dataset.s = 1; e.target.textContent = 'Toca otra vez para borrar tu partida'; } }; },
};
let enBarco = false;
function abrir(v) { if (modo !== '3d' && modo !== 'lateral') return; if (!panel) { enBarco = v === 'Mejoras'; soltar(); } panel = true; $('panel').hidden = false; $('pestanas').innerHTML = Object.keys(vistas).filter(k => k !== 'Mejoras' || enBarco).map(k => `<button class="${k === v ? 'on' : ''}">${k}</button>`).join(''); [...$('pestanas').children].forEach(b => b.onclick = () => abrir(b.textContent)); vistas[v]($('cuerpo')); }
const cerrar = () => { panel = false; $('panel').hidden = true; };
$('bCerrar').onclick = cerrar; $('panel').onclick = (e) => e.target === $('panel') && cerrar(); $('bBitacora').onclick = () => abrir('Criaturas');
$('bSonido').onclick = () => { est.mudo = !est.mudo; son.silencio(est.mudo); $('bSonido').classList.toggle('no', est.mudo); guardar(); };

// ---------- Controles ----------
const pal = { id: null, x: 0, y: 0, ox: 0, oy: 0 }, ver = { id: null, x: 0, y: 0 }, tec = {}, bot = { s: 0, b: 0 }, capa = $('toque'), pEl = $('palanca');
function soltar() { pal.id = ver.id = null; pal.x = pal.y = 0; bot.s = bot.b = 0; for (const k in tec) tec[k] = false; pEl.classList.remove('on'); document.querySelectorAll('#nado .on').forEach(b => b.classList.remove('on')); }
capa.addEventListener('pointerdown', (e) => { if (modo === 'titulo' || modo === 'transicion') return; try { capa.setPointerCapture(e.pointerId); } catch {}
  if (pal.id === null && (modo === '2d' || modo === 'lateral' || e.clientX < innerWidth*.5)) { pal.id = e.pointerId; pal.ox = e.clientX; pal.oy = e.clientY; pEl.classList.remove('guia'); if (modo !== '2d') { pEl.classList.add('on'); pEl.style.left = e.clientX+'px'; pEl.style.top = e.clientY+'px'; pEl.firstChild.style.transform = ''; } }
  else if (ver.id === null) { ver.id = e.pointerId; ver.x = e.clientX; ver.y = e.clientY; } });
capa.addEventListener('pointermove', (e) => { if (e.pointerId === pal.id) { let x = e.clientX-pal.ox, y = e.clientY-pal.oy; const d = Math.hypot(x, y), m = 52; if (d > m) { x *= m/d; y *= m/d; if (modo === '2d') { pal.ox = e.clientX-x; pal.oy = e.clientY-y; } } pal.x = x/m; pal.y = y/m; pEl.firstChild.style.transform = `translate(${x}px,${y}px)`; }
  else if (e.pointerId === ver.id) { const k = 3.4/Math.min(innerWidth, innerHeight); cam.g -= (e.clientX-ver.x)*k; cam.i = lim(cam.i-(e.clientY-ver.y)*k*.8, -1.25, 1.1); ver.x = e.clientX; ver.y = e.clientY; cam.mira = 1.5; } });
const fin = (e) => { if (e.pointerId === pal.id) { pal.id = null; pal.x = pal.y = 0; pEl.classList.remove('on'); } if (e.pointerId === ver.id) ver.id = null; };
['pointerup', 'pointercancel', 'lostpointercapture'].forEach(n => capa.addEventListener(n, fin));
[['bSube', 's'], ['bBaja', 'b']].forEach(([i, k]) => { const b = $(i), q = (v) => (e) => { e.preventDefault(); bot[k] = v; b.classList.toggle('on', !!v); }; b.addEventListener('pointerdown', q(1)); ['pointerup', 'pointercancel', 'pointerleave'].forEach(n => b.addEventListener(n, q(0))); });
addEventListener('contextmenu', (e) => e.preventDefault());
const mapaT = { ArrowUp: 'w', ArrowDown: 's', ArrowLeft: 'a', ArrowRight: 'd', ' ': 'sube', Shift: 'baja' };
addEventListener('keydown', (e) => { const k = mapaT[e.key] || e.key.toLowerCase(); if (e.key === 'Escape') { panel ? cerrar() : modo === '2d' && $('bSalir').click(); return; } if (e.target.closest?.('button') && (e.key === ' ' || e.key === 'Enter')) return; if (e.key.startsWith('Arrow') || e.key === ' ') e.preventDefault(); if (!e.repeat) { if (k === 'e' && acc && !panel) acc.f(); if (modo === '2d' && k === 'z') puzzle.deshacer(); if (modo === '2d' && k === 'r') puzzle.reiniciar(); } tec[k] = true; });
addEventListener('keyup', (e) => { tec[mapaT[e.key] || e.key.toLowerCase()] = false; }); addEventListener('blur', soltar);
document.addEventListener('visibilitychange', () => { son.pausar(document.hidden); if (document.hidden) { soltar(); if (modo !== 'titulo') guardar(); } }); addEventListener('pagehide', () => modo !== 'titulo' && guardar());

// ---------- Simulación ----------
const f = new T.Vector3(), quiere = new T.Vector3(), der = new T.Vector3(), objCam = new T.Vector3(); let tPres = 0, rep = 0, ultDir = '', difG = (a, b) => Math.atan2(Math.sin(a-b), Math.cos(a-b));
const ejes = () => ({ x: lim(pal.x+(tec.d?1:0)-(tec.a?1:0), -1, 1), y: lim(-pal.y+(tec.w?1:0)-(tec.s?1:0), -1, 1), v: bot.s-bot.b+(tec.sube?1:0)-(tec.baja?1:0) });
function mover2d(dt) { const e = ejes(); let d = ''; if (Math.max(Math.abs(e.x), Math.abs(e.y)) > .38) d = Math.abs(e.x) > Math.abs(e.y) ? (e.x > 0 ? 'd' : 'a') : (e.y > 0 ? 'w' : 's'); if (!d) { ultDir = ''; return; } if (d !== ultDir) { if (!puzzle.quieto) return; ultDir = d; rep = .24; } else if ((rep -= dt) > 0 || !puzzle.quieto) return; const [x, y] = { d: [1,0], a: [-1,0], w: [0,-1], s: [0,1] }[d]; puzzle.mueve(x, y); }
function nadar(dt) {
  const e = ejes(), p = jug.pos, vmax = val('aletas'); if (modo === 'lateral') quiere.set(e.x, lim(e.y+e.v, -1, 1), 0);
  else { cam.mira -= dt; if (cam.mira < 0 || Math.abs(e.x) > .3 && ver.id === null) cam.g -= e.x*1.15*dt; const c = Math.cos(cam.i); f.set(Math.sin(cam.g)*c, Math.sin(cam.i), Math.cos(cam.g)*c); der.set(-Math.cos(cam.g), 0, Math.sin(cam.g)); quiere.copy(f).multiplyScalar(e.y).addScaledVector(der, e.x*.85); quiere.y += e.v*.9; }
  if (quiere.lengthSq() > 1) quiere.normalize(); quiere.multiplyScalar(vmax); jug.vel.lerp(quiere, 1-Math.exp(-dt*3.4)); p.addScaledVector(jug.vel, dt);
  for (const q of mundo.choques) { const dx = p.x-q.x, dy = p.y-q.y, dz = p.z-q.z, R = q.r+.7, d2 = dx*dx+dy*dy+dz*dz; if (d2 < R*R && d2 > 0) { const d = Math.sqrt(d2), k = (R-d)/d; p.x += dx*k; p.y += dy*k; p.z += dz*k; } }
  const suelo = altura(p.x, p.z)+1.15, tope = -val('traje'); const r = Math.hypot(p.x, p.z); if (r > LIMITE-14) { const k = (r-(LIMITE-14))/r; p.x -= p.x*k; p.z -= p.z*k; if (tiempo > tPres) { tPres = tiempo+7; avisar('La corriente te devuelve al océano abierto'); } }
  if (p.y < suelo) { p.y = suelo; jug.vel.y = Math.max(0, jug.vel.y); } if (p.y < tope) { p.y += (tope-p.y)*Math.min(1, dt*6); if (tiempo > tPres && quiere.y < -.5) { tPres = tiempo+7; son.toca('lleno'); avisar(`Demasiada presión. Tu traje aguanta ${-tope} m`); } } if (p.y > -1.1) { p.y = -1.1; jug.vel.y = Math.min(0, jug.vel.y); }
  // Si el fondo queda más abajo que el límite del traje no pasa nada; si queda por encima manda el fondo.
  if (modo === '3d' && est.traje > 0 && Math.abs(Math.abs(p.x-PASAJE.x)-PASAJE.medio) < 1.6 && Math.abs(p.z-PASAJE.z) < 4.6 && p.y < altura(p.x, PASAJE.z)+10) { modo = 'lateral'; soltarVer(); son.toca('pixel'); pixelar(190); if (!est.pasaje) { est.pasaje = true; avisar('El mundo se aplanó. Junta las perlas', 3500); guardar(); } p.x += Math.sign(PASAJE.x-p.x)*3; tMeta = 0; }
  if (modo === 'lateral') { p.z += (PASAJE.z-p.z)*Math.min(1, dt*8); jug.vel.z = 0; const techo = altura(PASAJE.x, PASAJE.z)+18; if (p.y > techo) p.y = techo; for (const q of mundo.perlas) if (Math.hypot(q.x-p.x, q.y-p.y) < 1.5 && !est.perlas.includes(q.id)) { est.perlas.push(q.id); est.monedas += 2; son.toca('recoge'); hud(); if (est.perlas.length === mundo.perlas.length) { est.monedas += 60; hud(); son.toca('mejora'); avisar('¡Todas las perlas! +60 monedas', 3500); } }
    if (Math.abs(p.x-PASAJE.x) > PASAJE.medio+1.8) { const s = Math.sign(p.x-PASAJE.x); modo = '3d'; p.x += s*2; cam.g = s*Math.PI/2; cam.i = -.1; son.toca('pixel'); pixelar(base()); tMeta = 0; guardar(); } }
  const v = jug.vel.length(); if (v > .6) { jug.giro += difG(Math.atan2(jug.vel.x, jug.vel.z), jug.giro)*Math.min(1, dt*7); jug.inc += (Math.asin(lim(jug.vel.y/v, -1, 1))*.85-jug.inc)*Math.min(1, dt*5); } else jug.inc += (0-jug.inc)*Math.min(1, dt*2);
}
const soltarVer = () => { ver.id = null; };
function camaraSigue(dt) {
  const p = jug.pos; if (modo === 'titulo') { const a = tiempo*.05+.6; objCam.set(Math.sin(a)*15, altura(Math.sin(a)*15, Math.cos(a)*15)+4.5, Math.cos(a)*15); camara.position.copy(objCam); camara.lookAt(0, altura(0, 0)+5.5, 0); return; }
  if (modo === 'transicion' && foco) { objCam.copy(foco.grupo.position).addScaledVector(foco.frente, 5); objCam.y += 3.5; camara.position.lerp(objCam, 1-Math.exp(-dt*3.5)); camara.lookAt(foco.grupo.position.x, foco.grupo.position.y+3.5, foco.grupo.position.z); return; }
  if (modo === 'lateral') { objCam.set(p.x, Math.max(p.y+.6, altura(p.x, p.z+17)+2), p.z+(innerWidth < innerHeight ? 17 : 15)); camara.position.lerp(objCam, 1-Math.exp(-dt*6)); camara.lookAt(camara.position.x, camara.position.y-.4, p.z); cam.p.copy(camara.position); return; }
  const c = Math.cos(cam.i), d = cam.d; f.set(Math.sin(cam.g)*c, Math.sin(cam.i), Math.cos(cam.g)*c); objCam.copy(p).addScaledVector(f, -d); objCam.y += 1.7; objCam.y = lim(objCam.y, altura(objCam.x, objCam.z)+.9, -.5); if (cam.p.distanceTo(objCam) > 40) cam.p.copy(objCam); cam.p.lerp(objCam, 1-Math.exp(-dt*9)); camara.position.copy(cam.p); camara.lookAt(p.x+f.x*4, p.y+1+f.y*4, p.z+f.z*4);
}
const tonos = [[0,'#3fc6cf',.014],[-16,'#1fa5b8',.0165],[-32,'#128089',.02],[-46,'#0c5674',.021],[-82,'#122456',.021]].map(([y,c,d]) => [y,new T.Color(c),d]);
function ambiente(dt) {
  const y = camara.position.y; let i = 0; while (i < tonos.length-2 && y < tonos[i+1][0]) i++; const a = tonos[i], b = tonos[i+1], k = lim((a[0]-y)/(a[0]-b[0]), 0, 1); hor.value.lerpColors(a[1], b[1], k); esc.fog.color.copy(hor.value); esc.fog.density = a[2]+(b[2]-a[2])*k;
  const hondo = lim((-y-20)/58, 0, 1), claro = est.murales.includes('abismo') ? .5 : 0; cielo.intensity = 2.2-hondo*(1.5-claro); sol.intensity = 1.7*(1-hondo)**1.4; domo.material.uniforms.luz.value = 1-hondo; domo.position.copy(camara.position); sup.position.set(camara.position.x, 0, camara.position.z); sup.visible = y > -60;
  lampara.intensity = hondo*70; lampara.position.copy(buzo.position); lampara.position.x += Math.sin(jug.giro)*2; lampara.position.z += Math.cos(jug.giro)*2; lampara.position.y += 1.6;
  const op = .13*(1-lim(-y/46, 0, 1)); rayos.visible = op > .005 && modo !== 'lateral'; rayos.children.forEach((m, n) => { const { a, d } = m.userData; m.position.set(camara.position.x+Math.cos(a)*d, Math.min(-18, y-4), camara.position.z+Math.sin(a)*d); m.rotation.set(0, Math.atan2(camara.position.x-m.position.x, camara.position.z-m.position.z), .22); m.material.opacity = op*(.6+Math.sin(tiempo*.5+n*1.7)*.4); });
  const c = camara.position; for (let n = 0; n < NP; n++) { for (let e = 0; e < 3; e++) { const q = n*3+e, o = e === 0 ? c.x : e === 1 ? c.y : c.z; pPos[q] += (e === 1 ? .12 : .08)*dt; pPos[q] = ((pPos[q]-o+22)%44+44)%44-22+o; } } pGeo.attributes.position.needsUpdate = true;
  BIOMAS.forEach((_, n) => { const q = mundo.vida[n], m = modo === 'titulo' ? 1 : metaVida(n); q.value += (m-q.value)*Math.min(1, dt*1.2); });
}
const dm = new T.Object3D(); let tBurb = 0;
function burbujas(dt) { if ((tBurb -= dt) < 0 && modo !== 'titulo') { tBurb = .16+Math.random()*(Math.random() < .25 ? 1.4 : .2); const b = burb.find(q => q.v <= 0); if (b) { b.v = 2.4; b.s = .05+Math.random()*.1; b.p.copy(buzo.position); b.p.x += Math.sin(jug.giro)*1.3; b.p.z += Math.cos(jug.giro)*1.3; } } burb.forEach((b, i) => { if (b.v > 0) { b.v -= dt; b.p.y += dt*2.4; b.p.x += Math.sin(tiempo*5+i)*dt*.4; if (b.p.y > -.2) b.v = 0; } dm.position.copy(b.p); dm.scale.setScalar(b.v > 0 ? b.s*(1+(2.4-b.v)*.3) : 0); dm.updateMatrix(); mBurb.setMatrixAt(i, dm.matrix); }); mBurb.instanceMatrix.needsUpdate = true; }

function paso(dt) {
  tiempo += dt; uT.value = tiempo; if (modo === '2d') { if (!panel) { mover2d(dt); puzzle.actualizar(dt); } return false; }
  if (panel) return false;
  if (modo === '3d' || modo === 'lateral') { nadar(dt); recoger(dt); descargar(); if (modo === '3d') descubrir(dt); buscarAccion(); }
  buzo.visible = modo !== 'titulo'; buzo.position.copy(jug.pos); buzo.position.y += Math.sin(tiempo*1.5)*.09; buzo.rotation.set(-jug.inc, jug.giro, -lim(difG(Math.atan2(jug.vel.x, jug.vel.z), jug.giro), -.5, .5)*Math.min(1, jug.vel.length()/4)); buzo.userData.mover(tiempo, lim(jug.vel.length()/val('aletas'), 0, 1));
  camaraSigue(dt); camara.updateMatrixWorld(); ambiente(dt); burbujas(dt); mundo.actualizar(tiempo, dt, modo === 'titulo' ? camara.position : jug.pos, modo === 'titulo' ? { murales: ['arrecife'], perlas: [] } : est);
  if (modo === '3d' || modo === 'lateral') { marcar(dt); const h = Math.round(-jug.pos.y); $('fondo').textContent = `${h} m`; $('fondo').classList.toggle('tope', h >= val('traje')-2); }
  return true;
}
// Si el teléfono va lento, baja la resolución por pasos.
let lento = 0, cuadros = 0, ant = 0; const medida = { fps: 60 };
function ciclo(t) { requestAnimationFrame(ciclo); const real = (t-ant)/1000; ant = t; if (paso(lim(real || .016, .001, .05))) ren.render(esc, camara); if (real < .25) { lento += real; if (++cuadros === 90) { medida.fps = 90/lento; if (medida.fps < 42 && prBase > .8 && !pixelado) { prBase = Math.max(.8, prBase-.2); medir(); } cuadros = lento = 0; } } }

function empezar() { if (!listo) return; son.iniciar(); modo = '3d'; B.className = ''; cam.p.copy(camara.position); if (!est.basura.length) $('palanca').classList.add('guia'); hud(); buscarAccion(); }
$('bJugar').onclick = empezar;
function arrancar(d) { if (d?.est) cargarDatos(d.est); restaurar(); medir(); listo = true; const b = $('bJugar'); b.disabled = false; b.textContent = est.basura.length ? 'Continuar' : 'Al agua'; requestAnimationFrame(ciclo); if (d?.jugando) empezar(); }
window.claude?.hot?.snapshot(() => { if (modo !== 'titulo') est.pos = [jug.pos.x, jug.pos.y, jug.pos.z, cam.g]; return { est, jugando: modo !== 'titulo' }; });
window.claude?.hot?.ready ? window.claude.hot.ready(arrancar) : arrancar(window.claude?.hot?.data ?? {});
if (location.hash === '#prueba') window.prueba = { get est() { return est; }, get modo() { return modo; }, jug, cam, mundo, puzzle, paso, medida, hud, guardar, ren, ir(x, y, z, g = cam.g) { jug.pos.set(x, y, z); jug.vel.set(0,0,0); cam.g = jug.giro = g; }, avanza(s) { for (let i = 0; i < s*30; i++) paso(1/30); ren.render(esc, camara); } };
