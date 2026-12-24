// Reglas puras del puzzle 2D (sin dibujo), para poder probarlas con un solucionador.
// '#' muro  'P' buzo  'B' barril (se hunde)  'b' boya (flota)
// 'x' placa para barril  'o' campana para boya
export function leer(filas) {
  const n = { an: filas[0].length, al: filas.length, muros: new Set(), metas: [], objs: [], buzo: null };
  filas.forEach((f, y) => [...f].forEach((c, x) => {
    if (c === '#') n.muros.add(y * n.an + x);
    if (c === 'x') n.metas.push({ x, y, t: 'B' });
    if (c === 'o') n.metas.push({ x, y, t: 'b' });
    if (c === 'B' || c === 'b') n.objs.push({ x, y, t: c });
    if (c === 'P') n.buzo = { x, y };
  }));
  asentar(n, n.objs, n.buzo);
  return n;
}
const muro = (n, x, y) => x < 0 || y < 0 || x >= n.an || y >= n.al || n.muros.has(y * n.an + x);
const en = (objs, x, y) => objs.find(o => o.x === x && o.y === y);

export function asentar(n, objs, buzo) {
  for (let cambio = true, v = 0; cambio && v < 200; v++) {
    cambio = false;
    for (const o of objs) {
      const y = o.y + (o.t === 'B' ? 1 : -1);
      if (!muro(n, o.x, y) && !en(objs, o.x, y) && !(buzo.x === o.x && buzo.y === y)) { o.y = y; cambio = true; }
    }
  }
}
// Devuelve el estado nuevo, o null si el movimiento no es posible.
export function mover(n, est, dx, dy) {
  const x = est.buzo.x + dx, y = est.buzo.y + dy;
  if (muro(n, x, y)) return null;
  const objs = est.objs.map(o => ({ ...o })), o = en(objs, x, y);
  if (o) {
    if (dy || muro(n, x + dx, y) || en(objs, x + dx, y)) return null;
    o.x += dx;
  }
  const buzo = { x, y };
  asentar(n, objs, buzo);
  return { buzo, objs, empuje: !!o };
}
export const resuelto = (n, est) => n.metas.every(m => est.objs.some(o => o.t === m.t && o.x === m.x && o.y === m.y));
