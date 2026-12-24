// Resuelve niveles y busca salas nuevas: node herramientas/niveles.mjs [buscar]
import { leer, mover, resuelto } from '../juego/js/reglas.js';
const D = [[1,0],[-1,0],[0,1],[0,-1]];
const k = e => e.buzo.x + ',' + e.buzo.y + '|' + e.objs.map(o => o.t + o.x + ',' + o.y).sort().join(';');
export function resolver(filas, tope = 60000) {
  const n = leer(filas), ini = { buzo: n.buzo, objs: n.objs, p: 0, d: 0 };
  if (resuelto(n, ini)) return null;
  const vis = new Set([k(ini)]); let cola = [ini];
  while (cola.length && vis.size < tope) {
    const sig = [];
    for (const e of cola) for (const [dx, dy] of D) {
      const s = mover(n, e, dx, dy); if (!s) continue;
      const c = k(s); if (vis.has(c)) continue; vis.add(c);
      s.d = e.d + 1; s.p = e.p + (s.empuje ? 1 : 0); s.ruta = (e.ruta || '') + 'DAWS'[[0,1,3,2][D.findIndex(q => q[0] === dx && q[1] === dy)]];
      if (resuelto(n, s)) return s;
      sig.push(s);
    }
    cola = sig;
  }
  return null;
}
if (process.argv[2] === 'buscar') {
  let sem = 7; const r = () => { sem |= 0; sem = sem + 0x6D2B79F5 | 0; let t = Math.imul(sem ^ sem >>> 15, 1 | sem); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const W = 9, H = 11;
  for (const [nB, nb, min, max, seg] of [[2,0,4,7,12],[0,2,4,8,12],[1,1,5,9,15],[2,1,8,13,30],[2,2,11,18,45]]) {
    const fin = Date.now() + seg * 1000; let mejor = null, tot = 0;
    while (Date.now() < fin) {
      const g = Array.from({ length: H }, (_, y) => Array.from({ length: W }, (_, x) => (x === 0 || y === 0 || x === W-1 || y === H-1) ? '#' : '.'));
      for (let i = 0, m = 5 + r()*4; i < m; i++) { const L = 1 + r()*4|0, x = 1 + r()*(W-2)|0, y = 2 + r()*(H-4)|0, v = r() < .25;
        for (let j = 0; j < L; j++) { const X = v ? x : x+j, Y = v ? y+j : y; if (X < W-1 && Y < H-1) g[Y][X] = '#'; } }
      const lib = (f) => { const c = []; for (let y = 1; y < H-1; y++) for (let x = 1; x < W-1; x++) if (g[y][x] === '.' && f(x, y)) c.push([x, y]); return c; };
      const pon = (ch, f) => { const c = lib(f); if (!c.length) return false; const [x, y] = c[r()*c.length|0]; g[y][x] = ch; return true; };
      let ok = true;
      for (let i = 0; i < nB; i++) ok &&= pon('x', (x, y) => g[y+1][x] === '#') && pon('B', (x, y) => g[y+1][x] === '#');
      for (let i = 0; i < nb; i++) ok &&= pon('o', (x, y) => g[y-1][x] === '#') && pon('b', (x, y) => g[y-1][x] === '#');
      ok &&= pon('P', () => true); if (!ok) continue; tot++;
      const f = g.map(q => q.join('')), s = resolver(f, 40000);
      if (!s || s.p < min || s.p > max) continue;
      const nota = s.p * 3 + s.d * .5 - f.join('').split('#').length * .15;
      if (!mejor || nota > mejor.nota) mejor = { nota, f, s };
    }
    console.log(`\n${nB}B ${nb}b · probados ${tot}`); if (mejor) console.log(mejor.f.join('\n'), `\nempujes ${mejor.s.p} pasos ${mejor.s.d} ${mejor.s.ruta}`);
  }
}
