class_name Datos
# Todo lo que se ajusta para balancear el juego vive aquí.
const LADO := 260.0
const LIMITE := 110.0
const HOYA := Vector2(58, 60)
const BASURA := {
	"botella": {"nombre": "Botella", "valor": 3, "peso": 1, "frec": 5, "esc": 0.75},
	"lata": {"nombre": "Lata", "valor": 4, "peso": 1, "frec": 5, "esc": 0.85},
	"bolsa": {"nombre": "Bolsa de plástico", "valor": 3, "peso": 1, "frec": 4, "esc": 0.9, "flota": true},
	"bidon": {"nombre": "Bidón", "valor": 8, "peso": 2, "frec": 2, "esc": 1.05},
	"llanta": {"nombre": "Llanta", "valor": 10, "peso": 2, "frec": 2, "esc": 1.0},
	"red": {"nombre": "Red fantasma", "valor": 15, "peso": 3, "frec": 1, "esc": 1.1},
}
const MEJORAS := {
	"traje": {"nombre": "Traje de presión", "valores": [24, 46], "costos": [120], "txt": "Baja hasta %s m"},
	"bolsa": {"nombre": "Bolsa", "valores": [12, 20, 32], "costos": [40, 110], "txt": "Carga %s espacios"},
	"aletas": {"nombre": "Aletas", "valores": [6.5, 8.5, 11.0], "costos": [60, 140], "txt": "Velocidad %s"},
	"guante": {"nombre": "Guante imán", "valores": [2.8, 4.2, 6.0], "costos": [50, 120], "txt": "Atrae basura a %s m"},
}
const CRIATURAS := {
	"payaso": {"nombre": "Pez payaso", "premio": 20, "rango": 8.0, "dato": "Vive entre los tentáculos de la anémona. Su capa de moco lo protege de las picaduras."},
	"tortuga": {"nombre": "Tortuga verde", "premio": 25, "rango": 11.0, "dato": "Puede confundir una bolsa de plástico con una medusa y comérsela. Cada bolsa que recoges cuenta."},
	"cirujano": {"nombre": "Pez cirujano azul", "premio": 30, "rango": 9.0, "dato": "Tiene una espina afilada a cada lado de la cola, como un bisturí. De ahí viene su nombre."},
}
const MURAL := {
	"nombre": "El mural del coral", "premio": 60, "pos": Vector2(34, -32), "giro": -0.82,
	"salas": [
		{"pista": "Los barriles se hunden. Empújalo hasta que caiga en su placa.", "f": ["#########", "#P......#", "#...B...#", "#..###..#", "#.......#", "#.......#", "##......#", "#.......#", "#.....x.#", "#########"]},
		{"pista": "Solo puedes empujar, no jalar. Si te atoras, deshaz.", "f": ["#########", "#......P#", "#...#...#", "#..B....#", "#..#....#", "#..#..###", "#.#...###", "#.#.##..#", "#.#.....#", "#...Bx.x#", "#########"]},
	],
}
const PATO := Vector2(-74, 58)
