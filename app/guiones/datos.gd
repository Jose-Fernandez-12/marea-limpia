class_name Datos
# Todo lo que se ajusta para balancear el juego vive aquí.
const LADO := 280.0
const LIMITE := 122.0
const HOYA := Vector2(58, 60)
const ISLA := Vector2(-38, -28)
const PATO := Vector2(-74, 58)

const BASURA := {
	"botella": {"nombre": "Botella plástica", "valor": 3, "peso": 1, "frec": 6, "esc": 0.85, "superficie": true},
	"lata": {"nombre": "Lata aplastada", "valor": 4, "peso": 1, "frec": 6, "esc": 0.9},
	"bolsa": {"nombre": "Bolsa de plástico", "valor": 3, "peso": 1, "frec": 5, "esc": 0.95, "flota": true},
	"botella_vidrio": {"nombre": "Botella de vidrio", "valor": 5, "peso": 1, "frec": 4, "esc": 0.9},
	"anillos": {"nombre": "Anillos de plástico", "valor": 6, "peso": 1, "frec": 4, "esc": 0.95, "flota": true},
	"zapato": {"nombre": "Zapato hundido", "valor": 6, "peso": 1, "frec": 3, "esc": 0.95},
	"caja_unicel": {"nombre": "Caja de unicel", "valor": 7, "peso": 2, "frec": 4, "esc": 1.0, "superficie": true},
	"bidon": {"nombre": "Bidón químico", "valor": 9, "peso": 2, "frec": 3, "esc": 1.05},
	"llanta": {"nombre": "Llanta vieja", "valor": 11, "peso": 2, "frec": 3, "esc": 1.05},
	"red": {"nombre": "Red fantasma", "valor": 16, "peso": 3, "frec": 2, "esc": 1.15, "herramienta": "cuchillo"},
	"bateria": {"nombre": "Batería oxidada", "valor": 18, "peso": 3, "frec": 2, "esc": 1.0, "herramienta": "pinzas"},
	"barril_oxido": {"nombre": "Barril tóxico", "valor": 24, "peso": 4, "frec": 2, "esc": 1.15, "herramienta": "pinzas"},
}

const MEJORAS := {
	"traje": {"nombre": "Traje de presión", "valores": [24, 48, 60], "costos": [120, 260], "txt": "Baja hasta %s m"},
	"bolsa": {"nombre": "Bolsa", "valores": [14, 24, 38, 56], "costos": [40, 110, 220], "txt": "Carga %s espacios"},
	"aletas": {"nombre": "Aletas", "valores": [6.8, 8.8, 11.2, 13.5], "costos": [55, 130, 240], "txt": "Velocidad %s"},
	"guante": {"nombre": "Guante imán", "valores": [3.0, 4.4, 6.2, 8.2], "costos": [50, 120, 220], "txt": "Atrae basura a %s m"},
}

const HERRAMIENTAS := {
	"cuchillo": {"nombre": "Cuchillo corta-redes", "costo": 35, "txt": "Corta redes fantasma y libera animales atrapados"},
	"sonar": {"nombre": "Sonar marino", "costo": 55, "txt": "Pulso 3D que revela basura, animales y rescates en el mapa"},
	"pinzas": {"nombre": "Pinzas hidráulicas", "costo": 75, "txt": "Recoge barriles tóxicos, baterías y abre trampas pesadas"},
	"linterna": {"nombre": "Linterna abisal", "costo": 85, "txt": "Ilumina la hoya azul y facilita descubrir fauna profunda"},
	"aspiradora": {"nombre": "Red aspiradora", "costo": 95, "txt": "Duplica el alcance para barrer basura flotante y de superficie"},
}

const CRIATURAS := {
	"payaso": {"nombre": "Pez payaso", "premio": 20, "rango": 8.0, "zona": "bahia", "dato": "Vive entre los tentáculos de la anémona. Su capa de moco lo protege de las picaduras."},
	"tortuga": {"nombre": "Tortuga verde", "premio": 25, "rango": 11.0, "zona": "bahia", "dato": "Puede confundir una bolsa de plástico con una medusa y comérsela. Cada bolsa que recoges cuenta."},
	"cirujano": {"nombre": "Pez cirujano azul", "premio": 30, "rango": 9.5, "zona": "pradera", "dato": "Tiene una espina afilada a cada lado de la cola, como un bisturí. De ahí viene su nombre."},
	"mantarraya": {"nombre": "Mantarraya gigante", "premio": 35, "rango": 14.0, "zona": "pradera", "dato": "Planea bajo el mar como un ave y filtra plancton con la boca. Nunca deja de nadar."},
	"medusa": {"nombre": "Medusa bioluminiscente", "premio": 35, "rango": 10.5, "zona": "hoya", "dato": "En las aguas profundas brilla con luz propia para ahuyentar depredadores y atraer alimento."},
	"pulpo": {"nombre": "Pulpo de arrecife", "premio": 35, "rango": 9.0, "zona": "mural", "dato": "Tiene tres corazones y puede cambiar el color y la textura de su piel en un instante."},
	"caballito": {"nombre": "Caballito de mar", "premio": 30, "rango": 8.5, "zona": "isla", "dato": "Se sujeta a las algas con su cola prensil. En su especie, el papá carga los huevos en su bolsa."},
	"delfin": {"nombre": "Delfín nariz de botella", "premio": 40, "rango": 16.0, "zona": "bahia", "dato": "Respira aire en la superficie y usa ecos de sonido, igual que un sonar, para orientarse."},
	"ballena": {"nombre": "Ballena jorobada", "premio": 60, "rango": 24.0, "zona": "pato", "dato": "Sus cantos viajan kilómetros bajo el océano. Un mar sin basura protege sus largas migraciones."},
	"cangrejo": {"nombre": "Cangrejo de coral", "premio": 25, "rango": 8.0, "zona": "isla", "dato": "Camina de lado por la arena y limpia la playa comiendo restos orgánicos entre las rocas."},
	"gaviota": {"nombre": "Gaviota costera", "premio": 25, "rango": 20.0, "zona": "isla", "dato": "Planea sobre las olas buscando peces. La basura flotante en la superficie es su mayor peligro."},
}

const RESCATES := [
	{"id": "rescate_tortuga", "criatura": "tortuga", "nombre": "Tortuga joven", "trampa": "trampa_anillos", "pos2": Vector2(-15, 17), "dy": 2.2, "herramienta": "", "premio": 45, "desc": "Atrapada en anillos de plástico cerca del barco. Puedes liberarla con las manos."},
	{"id": "rescate_delfin", "criatura": "delfin", "nombre": "Delfín atrapado", "trampa": "trampa_red", "pos2": Vector2(22, 16), "dy": 0.0, "en_superficie": true, "herramienta": "cuchillo", "premio": 65, "desc": "Enredado en una red flotante en la superficie. Necesitas el cuchillo corta-redes."},
	{"id": "rescate_mantarraya", "criatura": "mantarraya", "nombre": "Mantarraya enredada", "trampa": "trampa_red", "pos2": Vector2(-46, 12), "dy": 3.5, "herramienta": "cuchillo", "premio": 75, "desc": "Sus alas quedaron sujetas por una red fantasma sobre la pradera oeste."},
	{"id": "rescate_pulpo", "criatura": "pulpo", "nombre": "Pulpo atrapado", "trampa": "trampa_anillos", "pos2": Vector2(44, -14), "dy": 1.3, "herramienta": "cuchillo", "premio": 70, "desc": "Atrapado entre anillos y cuerdas cerca del Jardín del Mural."},
	{"id": "rescate_caballito", "criatura": "caballito", "nombre": "Caballito atrapado", "trampa": "trampa_red", "pos2": Vector2(-24, -46), "dy": 1.8, "herramienta": "pinzas", "premio": 80, "desc": "Atrapado bajo una trampa pesada cerca de Isla Coralina. Requiere pinzas hidráulicas."},
	{"id": "rescate_medusa", "criatura": "tortuga", "nombre": "Tortuga abisal", "trampa": "trampa_red", "pos2": Vector2(54, 54), "dy": 3.0, "herramienta": "pinzas", "premio": 110, "desc": "Atrapada en una red lastrada dentro de la Hoya Azul. Requiere traje y pinzas."},
]

const ZONAS := [
	{"id": "bahia", "nombre": "Bahía del Barco", "c": Vector2(0, 10), "r": 32.0},
	{"id": "isla", "nombre": "Isla Coralina", "c": ISLA, "r": 28.0},
	{"id": "mural", "nombre": "Jardín del Mural", "c": Vector2(34, -32), "r": 34.0},
	{"id": "pradera", "nombre": "Pradera Oeste", "c": Vector2(-56, 16), "r": 36.0},
	{"id": "pato", "nombre": "Cabo del Pato", "c": PATO, "r": 32.0},
	{"id": "hoya", "nombre": "Hoya Azul", "c": HOYA, "r": 34.0},
]

const RETOS := [
	{"id": "limpia_20", "nombre": "Primera marea", "desc": "Recoge 20 piezas de basura", "meta": 20, "tipo": "basura", "premio": 35},
	{"id": "primer_rescate", "nombre": "Ángel del arrecife", "desc": "Libera a tu primer animal atrapado", "meta": 1, "tipo": "rescates", "premio": 40},
	{"id": "salir_mar", "nombre": "Tierra firme", "desc": "Sal del mar y pisa la Isla Coralina o el barco", "meta": 1, "tipo": "superficie", "premio": 30},
	{"id": "herramientas_3", "nombre": "Taller completo", "desc": "Compra 3 herramientas marinas", "meta": 3, "tipo": "herramientas", "premio": 55},
	{"id": "rescata_todos", "nombre": "Guardia oceánica", "desc": "Libera a los 6 animales atrapados", "meta": 6, "tipo": "rescates", "premio": 140},
	{"id": "fauna_8", "nombre": "Biólogo marino", "desc": "Descubre 8 especies distintas", "meta": 8, "tipo": "criaturas", "premio": 100},
]

const MURAL := {
	"nombre": "El mural del coral", "premio": 60, "pos": Vector2(34, -32), "giro": -0.82,
	"salas": [
		{"pista": "Los barriles se hunden. Empújalo hasta que caiga en su placa.", "f": ["#########", "#P......#", "#...B...#", "#..###..#", "#.......#", "#.......#", "##......#", "#.......#", "#.....x.#", "#########"]},
		{"pista": "Solo puedes empujar, no jalar. Si te atoras, deshaz.", "f": ["#########", "#......P#", "#...#...#", "#..B....#", "#..#....#", "#..#..###", "#.#...###", "#.#.##..#", "#.#.....#", "#...Bx.x#", "#########"]},
	],
}
