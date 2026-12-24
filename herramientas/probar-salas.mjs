// Comprueba que todas las salas del juego tienen solución.
import { MURALES } from '../juego/js/datos.js';
import { resolver } from './niveles.mjs';
const sal = {}; let mal = 0;
for (const m of MURALES) sal[m.id] = m.salas.map((s, i) => { const r = resolver(s.f, 200000); if (!r) { mal++; console.log('SIN SOLUCIÓN', m.id, i); return null; } console.log(m.id, i+1, 'empujes', r.p, 'pasos', r.d); return r.ruta; });
console.log(JSON.stringify(sal)); process.exit(mal ? 1 : 0);
