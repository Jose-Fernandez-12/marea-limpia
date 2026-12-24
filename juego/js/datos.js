// Todo lo que se ajusta para balancear el juego vive aquí.
export const BIOMAS = [
  { id: 'arrecife', nombre: 'Arrecife de coral', x: 0, z: 0, fondo: -17, n: 46, mult: 1, arena: '#ecd39a', roca: '#b98a6e', mapa: '#f2b26b' },
  { id: 'algas', nombre: 'Bosque de algas', x: -135, z: -70, fondo: -32, n: 46, mult: 1.5, arena: '#a9b06a', roca: '#5f7350', mapa: '#5ea55a' },
  { id: 'naufragio', nombre: 'Bahía del naufragio', x: 140, z: -60, fondo: -42, n: 46, mult: 2, arena: '#8fa6a0', roca: '#56686f', mapa: '#4d8fa8' },
  { id: 'abismo', nombre: 'Abismo dormido', x: 15, z: 170, fondo: -80, n: 36, mult: 3, arena: '#5a5f8c', roca: '#3d3a66', mapa: '#4a4590' },
];
export const BASURA = [
  { id: 'botella', nombre: 'Botella', valor: 3, peso: 1, frec: 5 },
  { id: 'lata', nombre: 'Lata', valor: 4, peso: 1, frec: 5 },
  { id: 'bolsa', nombre: 'Bolsa de plástico', valor: 3, peso: 1, frec: 4, flota: true },
  { id: 'bidon', nombre: 'Bidón', valor: 8, peso: 2, frec: 2 },
  { id: 'llanta', nombre: 'Llanta', valor: 10, peso: 2, frec: 2 },
  { id: 'red', nombre: 'Red fantasma', valor: 15, peso: 3, frec: 1 },
];
export const MEJORAS = {
  traje: { nombre: 'Traje de presión', valores: [27, 52, 96], costos: [120, 420], txt: v => `Baja hasta ${v} m` },
  bolsa: { nombre: 'Bolsa', valores: [12, 20, 30, 44], costos: [50, 150, 320], txt: v => `Carga ${v} espacios` },
  aletas: { nombre: 'Aletas', valores: [8, 10.5, 13.5], costos: [80, 240], txt: v => `Velocidad ${v}` },
  guante: { nombre: 'Guante imán', valores: [3, 4.8, 7], costos: [70, 200], txt: v => `Atrae basura a ${v} m` },
};
export const CRIATURAS = [
  { id: 'payaso', nombre: 'Pez payaso', bioma: 'arrecife', premio: 20, rango: 9, dato: 'Vive entre los tentáculos de la anémona. Su capa de moco lo protege de las picaduras.' },
  { id: 'tortuga', nombre: 'Tortuga verde', bioma: 'arrecife', premio: 25, rango: 12, dato: 'Puede confundir una bolsa de plástico con una medusa y comérsela. Cada bolsa que recoges cuenta.' },
  { id: 'caballito', nombre: 'Caballito de mar', bioma: 'algas', premio: 35, rango: 9, dato: 'Es el macho quien lleva los huevos, en una bolsa del vientre, hasta que nacen las crías.' },
  { id: 'manta', nombre: 'Mantarraya gigante', bioma: 'algas', premio: 40, rango: 15, dato: 'Sus aletas pueden medir 7 metros de punta a punta, y se alimenta de plancton.' },
  { id: 'pulpo', nombre: 'Pulpo', bioma: 'naufragio', premio: 50, rango: 10, dato: 'Tiene tres corazones y la sangre azul.' },
  { id: 'medusa', nombre: 'Medusa', bioma: 'abismo', premio: 60, rango: 12, dato: 'No tiene cerebro ni corazón, y sus antepasados ya nadaban hace más de 500 millones de años.' },
  { id: 'rape', nombre: 'Rape abisal', bioma: 'abismo', premio: 80, rango: 12, dato: 'La luz de su señuelo la producen bacterias que viven dentro de él.' },
  { id: 'ballena', nombre: 'Ballena azul', bioma: 'abismo', premio: 200, rango: 42, dato: 'Es el animal más grande que se conoce, y come algunos de los más pequeños: el kril.' },
];
export const MURALES = [
  { id: 'arrecife', nombre: 'El mural del coral', premio: 60, x: 40, z: -34, giro: -0.85, pal: { fondo: '#17606b', muro: '#c96f52', borde: '#f7b267', luz: '#8fe3d0', oscuro: '#8c4540' },
    salas: [
      { pista: 'Los barriles se hunden. Empuja hasta que caigan en su placa.', f: ['#########','#P......#','#...B...#','#..###..#','#.......#','#.......#','##......#','#.......#','#.....x.#','#########'] },
      { pista: 'Los objetos no se pueden jalar, solo empujar. Si te atoras, deshaz.', f: ['#########','#......P#','#...#...#','#..B....#','#..#....#','#..#..###','#.#...###','#.#.##..#','#.#.....#','#...Bx.x#','#########'] },
    ], final: 'Los cardúmenes volvieron al arrecife' },
  { id: 'naufragio', nombre: 'La bitácora hundida', premio: 120, x: 118, z: -34, giro: 2.4, pal: { fondo: '#123f55', muro: '#7d5a45', borde: '#c89b6a', luz: '#f2e2b0', oscuro: '#4d352f' },
    salas: [
      { pista: 'Las boyas flotan. Llévalas hasta su campana, arriba.', f: ['#########','#.....o.#','#....##.#','#.....o.#','#..#P..##','#.####.##','##...b.##','#......##','#..##...#','#..b....#','#########'] },
      { pista: 'Lo pesado baja, lo ligero sube.', f: ['#########','#.....o.#','#.#.....#','#.#.B...#','#.#.###.#','#.#..#..#','#...###.#','#.....b.#','#.##..###','#..P.x..#','#########'] },
    ], final: 'El faro del naufragio volvió a encenderse' },
  { id: 'abismo', nombre: 'La puerta de la ballena', premio: 250, x: 15, z: 186, giro: Math.PI, pal: { fondo: '#1c1846', muro: '#4b4391', borde: '#7be0d6', luz: '#d6fff4', oscuro: '#2c2763' },
    salas: [
      { pista: 'Dos barriles y una boya.', f: ['#########','#.b....o#','#.......#','#.......#','#.B.P...#','#.#...###','#.#.....#','#...#...#','#.......#','#.B..x.x#','#########'] },
      { pista: 'El último sello. Tú también puedes sostener un barril.', f: ['#########','#o.bo...#','###.P####','#.....b.#','#...B...#','#...#...#','#.....###','#....####','#..####.#','#..B..xx#','#########'] },
    ], final: 'Algo enorme despertó en el abismo' },
];
export const SECRETOS = [
  { id: 'pato', nombre: 'Su Majestad el Pato', x: -198, z: -128, txt: 'Cayó de un barco de juguetes y fundó su propio reino.' },
  { id: 'arcade', nombre: 'Maquinita hundida', x: 166, z: -78, txt: 'Todavía tiene un crédito. Tócala otra vez para cambiar de época.' },
  { id: 'cabeza', nombre: 'Turista de piedra', x: 72, z: 78, txt: 'Lleva siglos de vacaciones y no suelta el esnórquel.' },
];
// Pasaje lateral: aquí la cámara pasa a vista de lado y el mundo se pixela.
export const PASAJE = { x: -135, z: -84, medio: 30 };
export const LIMITE = 252;
