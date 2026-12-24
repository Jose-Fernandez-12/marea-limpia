// Los murales: el mismo buzo, pero en pixel art 2D.
import { leer, mover, resuelto } from './reglas.js';
const TX = 16;
const BUZO = ['................','................','.........kkkk...','..kkkkk.kyyyyk..','.kwwwwokkyccck..','.kwwwwokyyccck..','..kkkkkkyyssk...','kk.kyyyyyykkk...','kokyyyyyyyyyyk..','kookyyyyyykkk...','kook.kyykyyk....','.kk...kk.kook...','.........kook...','..........kk....','................','................'];
const COL = { k: '#12222b', y: '#ffc928', o: '#ff6a3d', w: '#e9f4f1', c: '#8ff0ff', s: '#f0b48c' };
export function crearPuzzle(lienzo, son) {
  const x = lienzo.getContext('2d'); let m = null, sala = 0, n, est, hist, vis, t = 0, fin = 0, alFin, alSala, mira = 1, sacude = 0, esc = 3, chis = [];
  function medir() { const W = innerWidth, H = innerHeight, al = n ? n.al : 11; esc = Math.max(1, Math.floor(Math.min(W/(9*TX+6), (H-(H < 480 ? 74 : 190))/(al*TX))*2)/2); lienzo.width = Math.ceil(W/esc); lienzo.height = Math.ceil(H/esc); lienzo.style.width = lienzo.width*esc+'px'; lienzo.style.height = lienzo.height*esc+'px'; x.imageSmoothingEnabled = false; }
  function cargar() { n = leer(m.salas[sala].f); est = { buzo: n.buzo, objs: n.objs }; hist = []; vis = null; fin = 0; medir(); ver(true); alSala(sala, m.salas.length, m.salas[sala].pista); }
  function ver(ya) { const q = [est.buzo, ...est.objs]; if (!vis || ya) vis = q.map(o => ({ x: o.x, y: o.y })); }
  const quieto = () => vis.every((v, i) => { const o = i ? est.objs[i-1] : est.buzo; return Math.abs(v.x-o.x)+Math.abs(v.y-o.y) < .02; });
  function mueve(dx, dy) { if (!m || fin || !quieto()) return false; if (dx) mira = dx; const s = mover(n, est, dx, dy); if (!s) { sacude = .12; return false; } hist.push(est); est = s; son(s.empuje ? 'empuja' : 'paso'); for (const o of est.objs) if (n.metas.some(q => q.t === o.t && q.x === o.x && q.y === o.y) && !hist.at(-1).objs.some(p => p.x === o.x && p.y === o.y && p.t === o.t)) son('placa'); return true; }
  function dib(f, X, Y, inv) { f.forEach((l, j) => [...l].forEach((c, i) => { if (c !== '.') { x.fillStyle = COL[c]; x.fillRect(X+(inv ? 15-i : i), Y+j, 1, 1); } })); }
  const R = (c, a, b, w, h) => { x.fillStyle = c; x.fillRect(a|0, b|0, w, h); };
  function barril(X, Y, ok) { R('#12222b',X+2,Y+1,12,14); R('#d8443a',X+3,Y+2,10,12); R('#ff7a62',X+4,Y+2,2,12); R('#8c2a2c',X+11,Y+2,2,12); R('#5b2024',X+2,Y+5,12,1); R('#5b2024',X+2,Y+10,12,1); R(ok?'#bfffd0':'#ffd23e',X+7,Y+6,2,4); R(ok?'#bfffd0':'#ffd23e',X+6,Y+7,4,2); }
  function boya(X, Y, ok) { for (let j = 0; j < 14; j++) for (let i = 0; i < 14; i++) { const d = Math.hypot(i-6.5, j-6.5); if (d < 7) R(d > 5.9 ? '#12222b' : d < 2.4 ? (ok ? '#bfffd0' : '#17606b') : (Math.floor((Math.atan2(j-6.5,i-6.5)+Math.PI)/(Math.PI/2))%2 ? '#ff8a3d' : '#fff6e6'), X+1+i, Y+1+j, 1, 1); } }
  function dibujar() {
    const p = m.pal, W = lienzo.width, H = lienzo.height, ox = Math.floor((W-n.an*TX)/2), alto = H*esc < 480, oy = Math.floor((H-n.al*TX)/2) + (alto ? Math.floor(14/esc) : 0) + (sacude > 0 ? 0 : 0);
    R(p.oscuro, 0, 0, W, H); const rx = ox%TX-TX, ry = oy%TX-TX;
    for (let Y = ry; Y < H; Y += TX) for (let X = rx; X < W; X += TX) { const gx = Math.round((X-ox)/TX), gy = Math.round((Y-oy)/TX), den = gx >= 0 && gy >= 0 && gx < n.an && gy < n.al;
      if (den && !n.muros.has(gy*n.an+gx)) { R(p.fondo, X, Y, TX, TX); continue; }
      const borde = den; R(borde ? p.muro : p.oscuro, X, Y, TX, TX); if (borde) { R(p.oscuro, X, Y+15, TX, 1); R(p.oscuro, X+((gx*7+gy*5)%11)+2, Y+5, 3, 1); R(p.oscuro, X+((gx*3+gy*11)%9)+3, Y+10, 2, 1); R(p.oscuro, X+15, Y, 1, TX); if (gy > 0 && !n.muros.has((gy-1)*n.an+gx)) { R(p.borde, X, Y, TX, 3); for (let i = 1; i < 15; i += 4) R(p.borde, X+i, Y-1-((i+gx)%3), 1, 3); } } else { x.globalAlpha = .25; R(p.muro, X+((gx*gx+gy*3)%12+12)%12, Y+4, 3, 1); x.globalAlpha = 1; } }
    x.save(); x.beginPath(); x.rect(ox, oy, n.an*TX, n.al*TX); x.clip(); x.globalAlpha = .18; for (let i = 0; i < 26; i++) { const X = ox+(i*37)%(n.an*TX), Y = oy+n.al*TX-((t*(6+i%5*3)+i*29)%(n.al*TX)); const gx = Math.floor((X-ox)/TX), gy = Math.floor((Y-oy)/TX); if (!n.muros.has(gy*n.an+gx)) R(p.luz, X, Y, 1+i%2, 1+i%2); } x.globalAlpha = 1;
    for (const q of n.metas) { const X = ox+q.x*TX, Y = oy+q.y*TX, ok = est.objs.some(o => o.t === q.t && o.x === q.x && o.y === q.y), bl = Math.floor(t*2)%2; if (q.t === 'B') { R('#12222b', X+1, Y+12, 14, 4); R(ok ? '#6dffb0' : '#ff7a62', X+2, Y+13, 12, 2); if (!ok) { const z = Y+3+bl; R('#ff7a62', X+7, z, 2, 4); R('#ff7a62', X+5, z+3, 6, 1); R('#ff7a62', X+6, z+4, 4, 1); R('#ff7a62', X+7, z+5, 2, 1); } } else { R('#12222b', X+1, Y, 14, 4); R(ok ? '#6dffb0' : '#ffd23e', X+2, Y+1, 12, 2); if (!ok) { const z = Y+7-bl; R('#ffd23e', X+7, z, 2, 1); R('#ffd23e', X+6, z+1, 4, 1); R('#ffd23e', X+5, z+2, 6, 1); R('#ffd23e', X+7, z+3, 2, 4); } } }
    est.objs.forEach((o, i) => { const v = vis[i+1], ok = n.metas.some(q => q.t === o.t && q.x === o.x && q.y === o.y); (o.t === 'B' ? barril : boya)(Math.round(ox+v.x*TX), Math.round(oy+v.y*TX)+(o.t === 'b' && quieto() ? 0 : 0), ok); });
    dib(BUZO, Math.round(ox+vis[0].x*TX), Math.round(oy+vis[0].y*TX+(quieto() ? Math.round(Math.sin(t*3)*.6) : 0)), mira < 0);
    for (const c of chis) R(c.c, ox+c.x, oy+c.y, 2, 2); x.restore();
  }
  function actualizar(dt) { if (!m) return; t += dt; sacude -= dt; vis.forEach((v, i) => { const o = i ? est.objs[i-1] : est.buzo, q = dt*(i ? 13 : 9.5); if (Math.abs(o.x-v.x) > .001) v.x += Math.sign(o.x-v.x)*Math.min(q, Math.abs(o.x-v.x)); else v.y += Math.sign(o.y-v.y)*Math.min(q, Math.abs(o.y-v.y)); });
    chis = chis.filter(c => (c.v -= dt) > 0); chis.forEach(c => { c.x += c.dx*dt; c.y += c.dy*dt; });
    if (!fin && quieto() && resuelto(n, est)) { fin = 1.3; son('sala'); for (const o of est.objs) for (let i = 0; i < 14; i++) chis.push({ x: o.x*TX+8, y: o.y*TX+8, dx: Math.cos(i)*40*Math.random(), dy: Math.sin(i)*40*Math.random()-10, v: 1, c: ['#ffd23e','#6dffb0','#ff7a62','#ffffff'][i%4] }); }
    dibujar(); if (fin && (fin -= dt) <= 0) { sala++; if (sala < m.salas.length) cargar(); else { const f = alFin; f(true); } } }
  return { abrir(mu, cbFin, cbSala) { m = mu; sala = 0; alFin = cbFin; alSala = cbSala; cargar(); dibujar(); }, cerrar() { m = null; }, mueve, actualizar, medir() { if (m) { medir(); dibujar(); } }, deshacer() { if (m && hist.length && !fin) { est = hist.pop(); ver(true); son('paso'); } }, reiniciar() { if (m && !fin) cargar(); }, get activo() { return !!m; }, get quieto() { return m && quieto() && !fin; } };
}
