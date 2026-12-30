class_name Datos
# Todo lo que se ajusta para balancear el juego vive aquí: mapa, tiendas, especies e historia.
const LADO := 576.0
const LIMITE := 270.0 # hasta dónde se puede nadar; los aros y todo lo demás quedan adentro
const BORDE := 255.0 # hasta dónde se reparte la basura: no cambiar, mueve las piezas de las partidas guardadas
const HOYA := Vector2(58, 60)
const ISLA := Vector2(-38, -28)
const FARO := Vector2(128, -88)
const ISLAS := [ # el archipiélago; las dos primeras tienen gente y tienda. alto: metros sobre el mar
	{"id": "isla", "nombre": "Isla Coralina", "p": ISLA, "tipo": "loma", "r": 24.0, "alto": 5.05, "letra": "I", "color": "#5ed47b"},
	{"id": "faro", "nombre": "Isla del Faro", "p": FARO, "tipo": "loma", "r": 24.0, "alto": 6.4, "letra": "F", "color": "#ffb3a6"},
	{"id": "ceniza", "nombre": "Isla Ceniza", "p": Vector2(-176, 36), "tipo": "volcan", "r": 40.0, "alto": 21.0, "letra": "C", "color": "#b9a79a", "txt": "Un volcán dormido, de arena negra"},
	{"id": "medialuna", "nombre": "Atolón Media Luna", "p": Vector2(-14, 110), "tipo": "atolon", "r": 30.0, "alto": 1.9, "letra": "M", "color": "#8be8dc", "txt": "Un anillo de coral con su laguna"},
	{"id": "palmar", "nombre": "Isla Palmar", "p": Vector2(208, 14), "tipo": "selva", "r": 42.0, "alto": 11.0, "letra": "P", "color": "#3fae4e", "txt": "Selva, dos cerros y un templete antiguo"},
	{"id": "colmillos", "nombre": "Los Colmillos", "p": Vector2(152, -168), "tipo": "farallones", "r": 34.0, "alto": 2.2, "letra": "L", "color": "#d9c39a", "txt": "Torres de roca y una puerta de piedra"},
]
const PATO := Vector2(-74, 58)
const ARCADE := Vector2(-96, 146)

const BASURA := {
	"botella": {"nombre": "Botella plástica", "valor": 3, "peso": 1, "frec": 6, "esc": 0.85, "superficie": true},
	"lata": {"nombre": "Lata aplastada", "valor": 4, "peso": 1, "frec": 6, "esc": 0.9},
	"bolsa": {"nombre": "Bolsa de plástico", "valor": 3, "peso": 1, "frec": 6, "esc": 0.95, "flota": true},
	"botella_vidrio": {"nombre": "Botella de vidrio", "valor": 5, "peso": 1, "frec": 4, "esc": 0.9},
	"anillos": {"nombre": "Anillos de plástico", "valor": 6, "peso": 1, "frec": 4, "esc": 0.95, "flota": true},
	"zapato": {"nombre": "Zapato hundido", "valor": 6, "peso": 1, "frec": 3, "esc": 0.95},
	"caja_unicel": {"nombre": "Caja de unicel", "valor": 7, "peso": 2, "frec": 3, "esc": 1.0, "superficie": true},
	"bidon": {"nombre": "Bidón químico", "valor": 9, "peso": 2, "frec": 3, "esc": 1.05},
	"llanta": {"nombre": "Llanta vieja", "valor": 11, "peso": 2, "frec": 3, "esc": 1.05},
	"red": {"nombre": "Red fantasma", "valor": 16, "peso": 3, "frec": 2, "esc": 1.15, "herramienta": "cuchillo"},
	"bateria": {"nombre": "Batería oxidada", "valor": 18, "peso": 3, "frec": 1, "esc": 1.0, "herramienta": "pinzas"},
	"barril_oxido": {"nombre": "Barril tóxico", "valor": 24, "peso": 4, "frec": 1, "esc": 1.15, "herramienta": "pinzas"},
	# Los 8 de la v0.4 (modelos de blender/basura_v3.py)
	"vaso_cafe": {"nombre": "Vaso de café", "valor": 4, "peso": 1, "frec": 3, "esc": 0.9, "superficie": true},
	"mascarilla": {"nombre": "Mascarilla", "valor": 5, "peso": 1, "frec": 3, "esc": 0.95, "flota": true},
	"chancla": {"nombre": "Chancla perdida", "valor": 5, "peso": 1, "frec": 3, "esc": 0.95, "superficie": true},
	"celular_roto": {"nombre": "Celular hundido", "valor": 14, "peso": 1, "frec": 2, "esc": 0.85},
	"boya_rota": {"nombre": "Boya rota", "valor": 8, "peso": 2, "frec": 2, "esc": 0.95, "superficie": true},
	"tubo_pvc": {"nombre": "Tubo de PVC", "valor": 9, "peso": 2, "frec": 2, "esc": 1.0},
	"silla_playa": {"nombre": "Silla de playa", "valor": 17, "peso": 3, "frec": 1, "esc": 1.0, "herramienta": "pinzas"},
	"ancla_oxidada": {"nombre": "Ancla oxidada", "valor": 26, "peso": 4, "frec": 1, "esc": 1.05, "herramienta": "pinzas"},
}
# Cada tipo sale con varios modelos distintos: [modelo, tamaño, nombre propio si no es el del tipo]. El tipo decide valor y herramienta.
const VARIANTES := {
	"botella": [["botella", 1.15], ["botella", 1.0], ["garrafa", 1.1, "Galón de agua"], ["limpiador", 1.1, "Bote de cloro"], ["cloro", 1.05, "Limpiador de baño"]],
	"lata": [["lata", 1.05], ["conserva", 1.6, "Latas de conserva"], ["aerosol", 1.1, "Lata de aerosol"], ["lata_aceite", 1.1, "Lata de aceite"]],
	"bolsa": [["bolsa", 1.0], ["bolsa", .8], ["bolsa_negra", 1.05, "Bolsa de basura"]],
	"botella_vidrio": [["botella_vidrio", 1.1], ["botella_vidrio", 1.25]],
	"zapato": [["zapato", 1.1], ["bota", 1.15, "Bota de hule"]],
	"caja_unicel": [["caja_unicel", 1.0], ["caja_carton", 1.1, "Caja de cartón"], ["caja_leche", 1.05, "Caja de reparto"], ["caja_rejas", 1.0, "Caja de rejas"]],
	"bidon": [["bidon", 1.1], ["galon", 1.35, "Galón de químico"], ["bidon_metal", 1.1, "Lata de solvente"]],
	"llanta": [["llanta", 1.1], ["llanta", 1.3], ["rin", 1.15, "Rin oxidado"]],
	"barril_oxido": [["barril_oxido", 1.1], ["barril_azul", 1.15, "Tambo químico"], ["barril_marino", 1.1, "Barril de aceite"], ["tanque_gas", 1.2, "Tanque de gas"]],
	"chancla": [["chancla", 1.15], ["pato_hule", 1.1, "Patito de hule"], ["chancla", 1.3]],
	"boya_rota": [["boya_rota", 1.0], ["salvavidas", 1.1, "Salvavidas perdido"], ["chaleco", 1.0, "Chaleco perdido"]],
	"silla_playa": [["silla_playa", 1.1], ["bote_basura", 1.0, "Bote de basura"]],
}
const HOJAS := ["coral_abanico", "pasto", "kelp", "alga", "red", "trampa_red", "ines", "bruno", "lia", "barrales", "isla_palma", "pasto_isla", "helecho", "arbusto", "platanillo"] # mallas con el dibujo recortado en la textura
const SUPERFICIE := ["botella", "caja_unicel", "bolsa", "anillos", "botella", "vaso_cafe", "chancla", "boya_rota", "mascarilla"]
const PLAYA := ["botella", "lata", "zapato", "anillos", "caja_unicel", "botella_vidrio", "chancla", "vaso_cafe", "mascarilla", "boya_rota", "celular_roto"]

# Equipo del buzo: "donde" dice qué isla lo vende. En el barco no se vende nada.
const MEJORAS := {
	"traje": {"nombre": "Traje de presión", "valores": [24, 45, 62, 85], "costos": [120, 260, 420], "txt": "Baja hasta %s m", "donde": "faro"},
	"aletas": {"nombre": "Aletas", "valores": [7.4, 9.4, 11.6, 13.8], "costos": [70, 170, 320], "txt": "Velocidad %s", "donde": "faro"},
	"guante": {"nombre": "Guante imán", "valores": [3.0, 4.4, 6.2, 8.2], "costos": [70, 160, 300], "txt": "Atrae basura a %s m", "donde": "faro"},
	"bolsa": {"nombre": "Bolsa", "valores": [16, 28, 44, 64], "costos": [50, 140, 280], "txt": "Carga %s espacios", "donde": "isla"},
}
# modelo: herramienta 3D que el buzo lleva en la mano derecha; anim: cómo la usa (clips del buzo moderno).
const HERRAMIENTAS := {
	"cepillo": {"nombre": "Cepillo de coral", "costo": 0, "txt": "Talla la mugre de los guardianes de piedra. Inés lo regala.", "donde": "isla", "modelo": "cepillo", "anim": "cepillar"},
	"cuchillo": {"nombre": "Cuchillo corta-redes", "costo": 60, "txt": "Corta redes fantasma, libera animales y sabotea aparejos.", "donde": "isla", "modelo": "tool_cuchillo", "anim": "usar_cuchillo"},
	"sonar": {"nombre": "Sonar marino", "costo": 85, "txt": "Un pulso que revela basura, animales, rescates y lugares escondidos.", "donde": "isla", "modelo": "tool_sonar", "anim": "usar_sonar"},
	"pinzas": {"nombre": "Pinzas hidráulicas", "costo": 170, "txt": "Levanta barriles, anclas y baterías, y abre trampas pesadas.", "donde": "isla", "modelo": "tool_pinzas", "anim": "usar_pinzas"},
	"aspiradora": {"nombre": "Aspiradora marina", "costo": 240, "txt": "Limpia un montón de basura de una sola pasada.", "donde": "isla", "modelo": "tool_aspiradora", "anim": "usar_aspiradora"},
	"linterna": {"nombre": "Linterna abisal", "costo": 90, "txt": "Alumbra cuevas y fosas, y ayuda a ver fauna profunda.", "donde": "faro", "modelo": "tool_linterna", "anim": "usar_linterna"},
}
const TIENDAS := {"isla": {"nombre": "Taller de Inés", "quien": "ines"}, "faro": {"nombre": "Equipo de Bruno", "quien": "bruno"}}

# basura: [sueltas, a flote, en la playa]. mugre: color del agua cuando la zona está sucia.
const ZONAS := [
	{"id": "bahia", "nombre": "Bahía del Barco", "c": Vector2(0, 8), "r": 34.0, "basura": [46, 14, 0], "montones": 3, "valor": 1},
	{"id": "isla", "nombre": "Isla Coralina", "c": ISLA, "r": 26.0, "basura": [18, 12, 12], "montones": 2, "valor": 1},
	{"id": "jardin", "nombre": "Jardín de Coral", "c": Vector2(36, -34), "r": 32.0, "basura": [50, 8, 0], "montones": 4, "valor": 1},
	{"id": "pradera", "nombre": "Pradera del Este", "c": Vector2(-64, 18), "r": 32.0, "basura": [46, 8, 0], "montones": 3, "valor": 1},
	{"id": "pato", "nombre": "Cabo del Pato", "c": PATO, "r": 24.0, "basura": [26, 4, 0], "montones": 2, "valor": 1},
	{"id": "hoya", "nombre": "Hoya Azul", "c": HOYA, "r": 26.0, "basura": [40, 0, 0], "montones": 3, "valor": 2},
	{"id": "faro", "nombre": "Isla del Faro", "c": FARO, "r": 30.0, "basura": [28, 12, 10], "montones": 2, "valor": 1},
	{"id": "bosque", "nombre": "Bosque de Algas", "c": Vector2(-138, -70), "r": 42.0, "basura": [58, 8, 0], "montones": 4, "valor": 1},
	{"id": "banco", "nombre": "Banco Pesquero", "c": Vector2(38, -160), "r": 42.0, "basura": [56, 16, 0], "montones": 4, "valor": 1},
	{"id": "grutas", "nombre": "Las Grutas", "c": Vector2(98, 12), "r": 32.0, "basura": [40, 4, 0], "montones": 3, "valor": 1, "extra": 6},
	{"id": "naufragio", "nombre": "El Naufragio", "c": Vector2(-128, 118), "r": 38.0, "basura": [58, 4, 0], "montones": 4, "valor": 2},
	{"id": "fosa", "nombre": "Fosa del Silencio", "c": Vector2(138, 138), "r": 48.0, "basura": [56, 0, 0], "montones": 4, "valor": 3},
	# v0.4: zonas ocultas. Van al final para no mover los id de la basura guardada. extra: los 6 residuos de su historia.
	{"id": "pecio_sur", "nombre": "Pecio «Estrella del Sur»", "c": Vector2(-85, -175), "r": 24.0, "basura": [16, 0, 0], "montones": 1, "valor": 2, "extra": 6, "oculta": "pecio_sur"},
	{"id": "santuario", "nombre": "Santuario de la Marea", "c": Vector2(5, 178), "r": 24.0, "basura": [16, 0, 0], "montones": 1, "valor": 2, "extra": 6, "oculta": "santuario"},
	# v0.5: el archipiélago
	{"id": "ceniza", "nombre": "Isla Ceniza", "c": Vector2(-176, 36), "r": 42.0, "basura": [26, 10, 16], "montones": 2, "valor": 2},
	{"id": "medialuna", "nombre": "Atolón Media Luna", "c": Vector2(-14, 110), "r": 34.0, "basura": [24, 10, 12], "montones": 1, "valor": 1},
	{"id": "palmar", "nombre": "Isla Palmar", "c": Vector2(208, 14), "r": 42.0, "basura": [26, 12, 16], "montones": 2, "valor": 2},
	{"id": "colmillos", "nombre": "Los Colmillos", "c": Vector2(152, -168), "r": 38.0, "basura": [28, 12, 6], "montones": 2, "valor": 2},
]
# Boyas con canasta: descargan y sirven para viajar.
const BOYAS := [
	{"id": "boya_bosque", "nombre": "Boya del Bosque", "p": Vector2(-112, -46)},
	{"id": "boya_banco", "nombre": "Boya del Banco", "p": Vector2(24, -118)},
	{"id": "boya_grutas", "nombre": "Boya de las Grutas", "p": Vector2(76, 26)},
	{"id": "boya_naufragio", "nombre": "Boya del Naufragio", "p": Vector2(-104, 98)},
	{"id": "boya_fosa", "nombre": "Boya de la Fosa", "p": Vector2(112, 104)},
]
# Barreras de basura: tapan cada cueva hasta que las quitas.
const MUROS := [
	{"id": "muro_manaties", "nombre": "Barrera de basura", "cueva": "manaties", "herramienta": "cuchillo", "premio": 25, "txt": "¡Los manatíes salen a nadar por el bosque!"},
	{"id": "muro_cristales", "nombre": "Barrera de basura", "cueva": "cristales", "herramienta": "cuchillo", "premio": 30, "txt": "La gruta está abierta. Se ve un brillo al fondo."},
	{"id": "muro_luna", "nombre": "Barrera de la fosa", "cueva": "luna", "herramienta": "pinzas", "premio": 50, "txt": "La caverna respira. Algo canta bajito ahí dentro."},
]

# si: qué tiene que pasar para que la especie vuelva. [zona, % limpio], ["monumento", id], ["muro", id], ["flota", 3]
const CRIATURAS := {
	"payaso": {"nombre": "Pez payaso", "premio": 20, "rango": 8.0, "zona": "bahia", "dato": "Vive entre los tentáculos de la anémona. Su capa de moco lo protege de las picaduras."},
	"dorado": {"nombre": "Pez dorado de arrecife", "premio": 15, "rango": 10.0, "zona": "bahia", "dato": "Nada en cardumen: muchos ojos juntos ven antes el peligro."},
	"tortuga": {"nombre": "Tortuga verde", "premio": 25, "rango": 12.0, "zona": "bahia", "si": ["monumento", "tortuga"], "dato": "Puede confundir una bolsa de plástico con una medusa y comérsela. Cada bolsa que recoges cuenta."},
	"cangrejo": {"nombre": "Cangrejo de coral", "premio": 25, "rango": 8.0, "zona": "isla", "dato": "Camina de lado y limpia la playa comiendo restos entre las rocas."},
	"gaviota": {"nombre": "Gaviota costera", "premio": 25, "rango": 20.0, "zona": "isla", "dato": "Planea sobre las olas buscando peces. La basura flotante es su mayor peligro."},
	"cirujano": {"nombre": "Pez cirujano azul", "premio": 30, "rango": 10.0, "zona": "jardin", "si": ["jardin", 15], "dato": "Tiene una espina afilada a cada lado de la cola, como un bisturí."},
	"loro": {"nombre": "Pez loro", "premio": 30, "rango": 9.5, "zona": "jardin", "si": ["jardin", 35], "dato": "Muerde coral muerto y lo convierte en arena blanca. Muchas playas salieron de su pico."},
	"leon": {"nombre": "Pez león", "premio": 35, "rango": 9.0, "zona": "jardin", "si": ["jardin", 60], "dato": "Sus espinas tienen veneno. Hermoso de lejos, y así conviene verlo."},
	"mantarraya": {"nombre": "Mantarraya gigante", "premio": 35, "rango": 15.0, "zona": "pradera", "dato": "Planea como un ave y filtra plancton con la boca. Nunca deja de nadar."},
	"globo": {"nombre": "Pez globo", "premio": 30, "rango": 8.5, "zona": "pradera", "si": ["pradera", 20], "dato": "Si se asusta, traga agua hasta ponerse redondo. Pocos quieren morder una pelota con espinas."},
	"caballito": {"nombre": "Caballito de mar", "premio": 30, "rango": 8.5, "zona": "bosque", "si": ["bosque", 12], "dato": "Se sujeta con la cola. En su especie, el papá carga los huevos en su bolsa."},
	"manati": {"nombre": "Manatí", "premio": 45, "rango": 13.0, "zona": "bosque", "si": ["muro", "muro_manaties"], "dato": "Come pasto marino casi ocho horas al día. Es pariente lejano del elefante."},
	"foca": {"nombre": "Foca moteada", "premio": 40, "rango": 12.0, "zona": "faro", "si": ["faro", 20], "dato": "Sus bigotes sienten el rastro que un pez dejó en el agua hace medio minuto."},
	"pulpo": {"nombre": "Pulpo de arrecife", "premio": 35, "rango": 9.0, "zona": "grutas", "dato": "Tiene tres corazones y cambia de color y textura en un instante."},
	"morena": {"nombre": "Morena verde", "premio": 40, "rango": 9.0, "zona": "grutas", "si": ["grutas", 20], "dato": "Abre y cierra la boca para respirar, no para amenazar. Tiene una segunda mandíbula en la garganta."},
	"delfin": {"nombre": "Delfín nariz de botella", "premio": 40, "rango": 17.0, "zona": "banco", "si": ["monumento", "delfin"], "dato": "Usa ecos de sonido para orientarse y se llama por su nombre con un silbido propio."},
	"martillo": {"nombre": "Tiburón martillo", "premio": 50, "rango": 16.0, "zona": "banco", "si": ["flota", 3], "dato": "Su cabeza siente la electricidad de un pez enterrado. No le interesas tú: le interesan las rayas."},
	"medusa": {"nombre": "Medusa bioluminiscente", "premio": 35, "rango": 11.0, "zona": "hoya", "dato": "Brilla con luz propia. No tiene cerebro ni corazón, y lleva 500 millones de años aquí."},
	"nautilo": {"nombre": "Nautilo", "premio": 50, "rango": 9.0, "zona": "hoya", "si": ["hoya", 25], "dato": "Sube y baja llenando de gas las cámaras de su concha, como un submarino."},
	"langosta": {"nombre": "Langosta espinosa", "premio": 35, "rango": 8.0, "zona": "naufragio", "si": ["naufragio", 15], "dato": "Migra caminando en fila india, una tocando la cola de la otra."},
	"rape": {"nombre": "Rape abisal", "premio": 60, "rango": 10.0, "zona": "fosa", "dato": "La luz de su antena son bacterias que viven con él. Es su caña de pescar."},
	"calamar": {"nombre": "Calamar gigante", "premio": 70, "rango": 18.0, "zona": "fosa", "si": ["fosa", 20], "dato": "Tiene los ojos más grandes del reino animal: del tamaño de un balón."},
	"ballena": {"nombre": "Luna, la ballena jorobada", "premio": 150, "rango": 34.0, "zona": "bahia", "si": ["monumento", "ballena"], "dato": "Su canto viaja kilómetros. Es el que tu abuela oía desde la playa."},
}

const RESCATES := [
	{"id": "rescate_tortuga", "criatura": "tortuga", "nombre": "Coco, la tortuga joven", "trampa": "trampa_anillos", "pos2": Vector2(-15, 19), "dy": 2.2, "herramienta": "", "premio": 20, "desc": "Atrapada en anillos de plástico cerca del barco. Se puede liberar con las manos."},
	{"id": "rescate_mantarraya", "criatura": "mantarraya", "nombre": "Sombra, la mantarraya", "trampa": "trampa_red", "pos2": Vector2(-56, 10), "dy": 3.5, "herramienta": "cuchillo", "premio": 30, "desc": "Una red fantasma le sujeta las alas sobre la pradera."},
	{"id": "rescate_foca", "criatura": "foca", "nombre": "Bruma, la foca", "trampa": "trampa_red", "pos2": Vector2(104, -72), "dy": 0.0, "en_superficie": true, "herramienta": "cuchillo", "premio": 35, "desc": "Flota enredada cerca del faro. Bruno la oye llorar de noche."},
	{"id": "rescate_pulpo", "criatura": "pulpo", "nombre": "Ocho, el pulpo", "trampa": "trampa_anillos", "pos2": Vector2(110, 13), "dy": 1.5, "herramienta": "", "premio": 30, "desc": "Quedó encerrado en la Gruta de los Cristales con un montón de anillos."},
	{"id": "rescate_delfin", "criatura": "delfin", "nombre": "Chispa, el delfín", "trampa": "trampa_red", "pos2": Vector2(60, -140), "dy": 0.0, "en_superficie": true, "herramienta": "cuchillo", "premio": 40, "desc": "La flota de Barrales lo dejó enredado en la superficie."},
	{"id": "rescate_caballito", "criatura": "caballito", "nombre": "Rizo, el caballito", "trampa": "trampa_red", "pos2": Vector2(-22, -56), "dy": 1.8, "herramienta": "pinzas", "premio": 45, "desc": "Bajo una trampa pesada, al sur de Isla Coralina. Pide pinzas."},
	{"id": "rescate_abisal", "criatura": "tortuga", "nombre": "Abuela, la tortuga vieja", "trampa": "trampa_red", "pos2": Vector2(54, 54), "dy": 3.0, "herramienta": "pinzas", "premio": 60, "desc": "En el fondo de la Hoya Azul, sujeta por una red con plomos."},
	{"id": "rescate_guardian", "criatura": "tortuga", "nombre": "Tortuga Guardiana", "trampa": "trampa_red", "pos2": Vector2(124.5, 31), "dy": 1.5, "herramienta": "cuchillo", "premio": 60, "oculta": "cueva_cristal", "desc": "Enredada al fondo de la Cueva de Cristal, en el túnel que sale de la gruta."},
	{"id": "rescate_pecio", "criatura": "mantarraya", "nombre": "Vela, la mantarraya del pecio", "trampa": "trampa_red", "pos2": Vector2(-79, -168), "dy": 2.6, "herramienta": "cuchillo", "premio": 70, "oculta": "pecio_sur", "desc": "Las redes de la Estrella del Sur la sujetan junto a la popa."},
	{"id": "rescate_lucero", "criatura": "ballena", "nombre": "Lucero, la cría de Luna", "trampa": "trampa_red", "pos2": Vector2(168, 168), "dy": 6.5, "herramienta": "cuchillo", "premio": 100, "desc": "La cría de Luna, atrapada en la caverna más honda. Por eso su madre dejó de cantar."},
]

const FLOTA := [
	{"id": "gaviota_negra", "nombre": "La Gaviota Negra", "p": Vector2(20, -148), "giro": 0.6},
	{"id": "la_deuda", "nombre": "La Deuda", "p": Vector2(56, -166), "giro": 2.4},
	{"id": "el_codicioso", "nombre": "El Codicioso", "p": Vector2(26, -182), "giro": -1.7},
]
const SABOTAJES := {
	"red": {"nombre": "Cortar la red", "herramienta": "cuchillo", "off": Vector3(0, -5.2, 5.4)},
	"jaula": {"nombre": "Abrir la jaula", "herramienta": "", "off": Vector3(3.6, 0, -1.0)},
	"helice": {"nombre": "Trabar la hélice", "herramienta": "", "off": Vector3(0, -1.6, -7.2)},
}

# ---------- Los siete guardianes ----------
# tipo: barriles (empujar), corriente (deslizarse y juntar notas) o tubos (girar tuberías).
const MONUMENTOS := [
	{"id": "tortuga", "nombre": "Guardián Tortuga", "nota": "do", "p": Vector2(38, -36), "giro": -0.82, "modelo": "tortuga", "premio": 30, "tipo": "barriles",
	"recuerdo": "Hace siglos, los primeros isleños tallaron siete guardianes en coral vivo. No pedían pesca abundante: prometían devolverle al mar lo que le tomaran. Cada piedra guarda una nota del canto de Luna.",
	"vuelve": "Las tortugas volvieron a la bahía",
	"salas": [
		{"pista": "Los barriles se hunden. Empújalo hasta que caiga en su placa.", "f": ["#########", "#P......#", "#...B...#", "#..###..#", "#.......#", "#.......#", "##......#", "#.......#", "#.....x.#", "#########"]},
		{"pista": "Solo puedes empujar, no jalar. Si te atoras, deshaz.", "f": ["#########", "#......P#", "#...#...#", "#..B....#", "#..#....#", "#..#..###", "#.#...###", "#.#.##..#", "#.#.....#", "#...Bx.x#", "#########"]}]},
	{"id": "caballito", "nombre": "Guardián Caballito", "nota": "re", "p": Vector2(-140, -84), "giro": 0.9, "modelo": "caballito", "premio": 35, "tipo": "corriente",
	"recuerdo": "Cada invierno, Luna cruzaba entre los bosques de algas cantando despacio. Su voz despertaba la luz azul del agua, y en las islas nadie soltaba redes hasta que ella seguía hacia el sur.",
	"vuelve": "Los caballitos volvieron a sujetarse de las algas",
	"salas": [
		{"pista": "La corriente te arrastra hasta topar con algo. Junta todas las notas.", "f": ["#########", "#.#..*..#", "###.##.##", "#.......#", "#......*#", "#.......#", "#....#P.#", "#########"]},
		{"pista": "Piensa dónde te vas a detener antes de moverte.", "f": ["##########", "#.#.....##", "##.......#", "#........#", "#*##...*.#", "#.###..#.#", "#*.......#", "#..##P...#", "##########"]}]},
	{"id": "pulpo", "nombre": "Guardián Pulpo", "nota": "mi", "p": Vector2(119, 12), "giro": -1.75, "modelo": "pulpo", "premio": 45, "tipo": "tubos",
	"recuerdo": "Cuando levantaron la fábrica río arriba, los más viejos protestaron. Les respondieron que el océano era infinito y que todo se disolvía. Primero se apagaron los cristales; luego callaron los peces.",
	"vuelve": "La gruta volvió a brillar",
	"salas": [
		{"pista": "Gira las tuberías para que el agua limpia cruce de lado a lado.", "an": 5, "al": 4, "e": 2, "s": 1, "ini": "e7a673b6a3a35955ca56", "sol": "7753737356ac53553aa9"},
		{"pista": "El agua entra por la izquierda y sale por la derecha.", "an": 6, "al": 5, "e": 1, "s": 2, "ini": "a55acc36c6a6a96c9335663bb6ccd3", "sol": "555533c336ac5333c33ac697733973"}]},
	{"id": "delfin", "nombre": "Guardián Delfín", "nota": "fa", "p": Vector2(46, -152), "giro": 2.6, "modelo": "delfin", "premio": 55, "tipo": "barriles",
	"recuerdo": "Después vinieron barcos sin luces con redes de kilómetros. Los delfines silbaban toda la noche buscando a los suyos, pero en tierra cerraron las ventanas para no oírlos.",
	"vuelve": "Una manada de delfines juega alrededor de tu barco",
	"salas": [
		{"pista": "Las boyas flotan. Llévalas hasta su campana, arriba.", "f": ["#########", "#.....o.#", "#....##.#", "#.....o.#", "#..#P..##", "#.####.##", "##...b.##", "#......##", "#..##...#", "#..b....#", "#########"]},
		{"pista": "Lo pesado baja, lo ligero sube.", "f": ["#########", "#.....o.#", "#.#.....#", "#.#.B...#", "#.#.###.#", "#.#..#..#", "#...###.#", "#.....b.#", "#.##..###", "#..P.x..#", "#########"]}]},
	{"id": "cangrejo", "nombre": "Guardián Cangrejo", "nota": "sol", "p": Vector2(-112, 126), "giro": -2.2, "modelo": "cangrejo", "premio": 65, "tipo": "corriente",
	"recuerdo": "La noche en que se partió La Esperanza, Luna empujó la balsa de ocho marineros hasta la orilla. El noveno se lanzó de vuelta al casco hundido para salvar la verdad escrita en su cuaderno.",
	"vuelve": "Las langostas hicieron su casa en el naufragio",
	"salas": [
		{"pista": "Tres notas. Usa las paredes a tu favor.", "f": ["###########", "#.##.#....#", "#.........#", "##........#", "#.*.#*...##", "#.###.##..#", "#.##..##.P#", "#...*###..#", "###########"]},
		{"pista": "La bodega del barco, inundada. Cuatro notas.", "f": ["############", "####.##...##", "#.P..#...#.#", "#.....#..#.#", "###.#...#..#", "#.....#....#", "#........*.#", "##*....*..##", "#..*##.#...#", "############"]}]},
	{"id": "medusa", "nombre": "Guardián Medusa", "nota": "la", "p": Vector2(64, 66), "giro": -2.4, "modelo": "medusa", "premio": 75, "tipo": "espejos",
	"recuerdo": "Aquel mismo invierno nació Lucero, la cría de Luna. Una red a la deriva los separó sobre la fosa y cerró la caverna tras él. Desde esa noche, la madre no volvió a cantar… pero nunca dejó de esperar.",
	"vuelve": "La Hoya Azul se llenó de luces",
	"salas": [
		{"pista": "Empuja los espejos: la luz tiene que tocar los dos cristales.", "f": ["#########", ">......##", "#..*.*..#", "#..#\\.\\.#", "##......#", "#.......#", "#..P...##", "#########"]},
		{"pista": "El rayo dobla en cada espejo. Mira de qué lado está inclinado.", "f": ["#########", "#...#...#", "#..*.#..#", "#..*.\\..#", "##\\..#..#", "#....#..#", "#...P...#", "#######^#"]}]},
	{"id": "ballena", "nombre": "Guardiana Ballena", "nota": "si", "p": Vector2(154, 167), "giro": -2.5, "modelo": "ballena", "premio": 150, "tipo": "barriles",
	"recuerdo": "La séptima nota nunca estuvo dormida en la piedra: era la respuesta de un hijo llamando a su madre a través del abismo.",
	"vuelve": "Luna volvió",
	"salas": [
		{"pista": "Dos barriles y una boya.", "f": ["#########", "#.b....o#", "#.......#", "#.......#", "#.B.P...#", "#.#...###", "#.#.....#", "#...#...#", "#.......#", "#.B..x.x#", "#########"]},
		{"pista": "El último sello. Tú también puedes sostener un barril.", "f": ["#########", "#o.bo...#", "###.P####", "#.....b.#", "#...B...#", "#...#...#", "#.....###", "#....####", "#..####.#", "#..B..xx#", "#########"]}]},
]
const MAQUINITA := {"id": "arcade", "nombre": "MAREA 1987", "tipo": "arcade", "premio": 60, "salas": [
	{"pista": "Junta basura y perlas. Esquiva medusas y anzuelos."}]}

# ---------- Historia ----------
const GENTE := {
	"nilo": {"nombre": "Nilo", "foto": "buzo", "color": "#1486e8"},
	"ines": {"nombre": "Inés", "foto": "ines", "color": "#c2452f"},
	"bruno": {"nombre": "Bruno", "foto": "bruno", "color": "#1f6fa8"},
	"lia": {"nombre": "Lía", "foto": "lia", "color": "#1c8a63"},
	"barrales": {"nombre": "Julián Barrales", "foto": "barrales", "color": "#5a4a78"},
	"guardian": {"nombre": "Memoria del guardián", "foto": "", "color": "#4c7a72"},
	"abuela": {"nombre": "Grabación de la abuela", "foto": "", "color": "#7a5a3a"},
}
const CAPITULOS := ["El mar en silencio", "Los encerrados", "El farero", "La flota de Barrales", "Lo que esconde el naufragio", "La canción de Luna"]
const RESUMEN_CAP := [
	"Con la grabadora de tu abuela llegaste a Isla Coralina. Inés te confió el cepillo de su hijo Tomás y, al despertar al Guardián Tortuga, volvió a sonar la primera nota.",
	"Con el cuchillo de Inés liberaste a Sombra, abriste la cueva donde una familia de manatíes llevaba años encerrada y despertaste la segunda nota entre las algas.",
	"Bruno, el farero que salvó a ocho náufragos la noche de La Esperanza, te confió su traje. Juntos devolvieron la luz a la Gruta de los Cristales y despertaron la tercera nota.",
	"Con la bióloga Lía detuviste a la flota nocturna de Julián Barrales, rescataste a Chispa y devolviste la cuarta nota al Banco Pesquero.",
	"En el casco de La Esperanza hallaste la bitácora de Tomás: no lo mató el mar, sino una red fantasma. Inés decidió leerle la verdad a Julián tras treinta años de silencio.",
	"Julián eligió enmendar sus errores, Bruno reforzó tu traje hasta el abismo y en la Fosa del Silencio liberaste a Lucero. Al completarse las siete notas, Luna regresó cantando a la bahía.",
]
const PROLOGO := [
	["abuela", "Cuando era niña, en Isla Coralina el mar cantaba. Cada invierno llegaba una ballena llamada Luna y el agua entera se encendía de azul."],
	["abuela", "Grabé su canto en esta cinta hasta que un año ya no regresó. Si algún día vas a esas aguas, lleva la grabadora… quiero saber si todavía se acuerda de nosotros."],
	["nilo", "Abuela, ya llegué a la bahía. Traje la grabadora, el barco y el equipo de buceo."],
	["nilo", "Pero aquí abajo no hay canto ni luz azul. Solo silencio, agua turbia y montañas de basura."],
	["nilo", "Si el mar se apagó porque lo dejamos ahogarse, entonces voy a limpiarlo pieza por pieza hasta que vuelva a sonar."],
]
# Cada paso es objetivo, requisito y premio a la vez. Se cumplen por estado, así que nunca se atoran:
# lo que ya hiciste antes cuenta. dialogo: se oye al cumplirlo. da: lo que recibes.
const HISTORIA := [
	{"id": "primeras", "cap": 0, "t": "basura", "n": 6, "txt": "Recoge 6 piezas de basura en la bahía"},
	{"id": "descarga", "cap": 0, "t": "descarga", "n": 1, "txt": "Descarga la basura en tu barco", "dialogo": [
		["nilo", "Solo seis piezas y ya entra un poco más de sol al arrecife. No estaba muerto: estaba tapado."],
		["nilo", "En la isla cercana sale humo de una chimenea y se ven redes colgadas. Iré a preguntar por Luna."]]},
	{"id": "ines1", "cap": 0, "t": "habla", "quien": "ines", "txt": "Nada a Isla Coralina y habla con Inés", "da": {"herramienta": "cepillo"}, "dialogo": [
		["ines", "¡Un buzo! Hacía años que nadie echaba el ancla aquí. Soy Inés; reparo lo que la marea devuelve, aunque últimamente solo trae plásticos y hierro roto."],
		["nilo", "Vengo por una promesa a mi abuela. Busco a Luna, la ballena que iluminaba esta bahía."],
		["ines", "Luna... nadie oye su canto desde hace treinta años, desde la tormenta que nos partió la isla en dos. Muchos creen que se fue para siempre."],
		["ines", "Pero los viejos tallaron siete guardianes bajo el agua; cada uno guarda una nota de su melodía. Hoy la mugre ni deja verles el rostro."],
		["ines", "Toma este cepillo de coral. Era de mi hijo menor, Tomás; él limpiaba el arrecife después de cada temporal. Si traes monedas de lo que recicles, te fabrico mejores herramientas."]]},
	{"id": "coco", "cap": 0, "t": "rescate", "que": "rescate_tortuga", "txt": "Hay una tortuga atrapada cerca del barco. ¡Libérala!", "dialogo": [
		["nilo", "Ya estás libre, pequeña. Esos anillos casi no te dejaban subir a respirar."],
		["nilo", "No solo estamos juntando basura… aquí abajo hay vidas esperando a que alguien corte lo que dejamos caer."]]},
	{"id": "z_jardin", "cap": 0, "t": "zona", "que": "jardin", "n": 12, "txt": "Limpia el Jardín de Coral", "dialogo": [
		["nilo", "Al apartar las bolsas apareció una escultura tallada en coral vivo. Es una tortuga de piedra, y en su caparazón hay surcos como si resonara con el agua."]]},
	{"id": "m_tortuga", "cap": 0, "t": "monumento", "que": "tortuga", "txt": "Limpia al Guardián Tortuga en el Jardín de Coral", "dialogo": [
		["nilo", "Abuela, ¿oíste eso? Al caer la costra, la piedra vibró entera… fue una sola nota, grave y tibia, y las tortugas volvieron al jardín."],
		["abuela", "«En la cinta se oye bajito, Nilo… pero el mar nunca olvida su música. Solo necesita espacio para volver a respirar.»"]]},
	{"id": "cuchillo", "cap": 1, "t": "herramienta", "que": "cuchillo", "txt": "Consigue el cuchillo en el taller de Inés", "dialogo": [
		["ines", "Lo forjé con una pala de hélice vieja. Tomás siempre decía que una red perdida sigue pescando años después de que el barco se olvida de ella."],
		["ines", "Cuídate en la Pradera del Este y el Bosque de Algas: las corrientes arrastran allá todo lo que tiran mar adentro."]]},
	{"id": "z_pradera", "cap": 1, "t": "zona", "que": "pradera", "n": 12, "txt": "Limpia la Pradera del Este", "dialogo": [
		["nilo", "Entre el pasto marino hay una sombra enorme debatiéndose contra una red fantasma. Todavía tiene fuerzas."]]},
	{"id": "sombra", "cap": 1, "t": "rescate", "que": "rescate_mantarraya", "txt": "Corta la red que atrapa a la mantarraya de la pradera", "dialogo": [
		["nilo", "Voló como si el agua fuera cielo… y antes de alejarse dio media vuelta hacia el Bosque de Algas. Creo que quiere mostrarme algo."]]},
	{"id": "manaties", "cap": 1, "t": "muro", "que": "muro_manaties", "txt": "Rompe la barrera de basura del Bosque de Algas", "dialogo": [
		["nilo", "Estaban aquí dentro… toda una familia de manatíes. Se refugiaron de las redes y la basura terminó sellándoles la salida."],
		["nilo", "Miran la luz como si llevaran años sin verla. ¿Cuántos rincones más estarán encerrados bajo este silencio?"]]},
	{"id": "m_caballito", "cap": 1, "t": "monumento", "que": "caballito", "txt": "Limpia al Guardián Caballito en el Bosque de Algas", "dialogo": [
		["nilo", "Dos notas ya. Cuando suenan juntas se contestan una a la otra, como si la bahía entera estuviera afinando."],
		["abuela", "«Recuerdo que el farero encendía su lámpara cuando Luna pasaba. Decía que no guiaba a los barcos, sino a las ballenas.»"]]},
	{"id": "bruno1", "cap": 2, "t": "habla", "quien": "bruno", "txt": "Una luz se enciende al suroeste. Ve a la Isla del Faro", "da": {"mejora": ["traje", 1]}, "dialogo": [
		["bruno", "Alto ahí. Si vienes de esos pesqueros nocturnos, da media vuelta ahora mismo."],
		["nilo", "No vengo a pescar. Estoy limpiando el arrecife y despertando a los guardianes de piedra."],
		["bruno", "...Así que eres tú. Anoche vi brillar un cardumen bajo el acantilado por primera vez en veinte años. Soy Bruno, el farero."],
		["bruno", "Antes fui buzo de rescate. La noche en que se hundió La Esperanza saqué a ocho hombres del agua, pero no llegué a tiempo por el noveno. Desde entonces me quedé mirando desde arriba."],
		["bruno", "Toma mi traje de inmersión: aguanta hasta 45 metros. Al norte hay una gruta de cristales que alumbraba toda la costa hasta que la taparon de basura. Ojalá tú llegues donde yo no pude."]]},
	{"id": "z_faro", "cap": 2, "t": "zona", "que": "faro", "n": 12, "txt": "Limpia las aguas del faro", "dialogo": [
		["bruno", "Esta mañana el haz del faro tocó la arena del fondo. Hacía décadas que no veía mi propia ancla, ni a las focas descansar en las rocas."]]},
	{"id": "linterna", "cap": 2, "t": "herramienta", "que": "linterna", "txt": "Consigue la linterna con Bruno, en el faro", "dialogo": [
		["bruno", "La sellé yo mismo para inmersiones nocturnas. En la gruta no te fies solo de las paredes: sigue el reflejo de los cristales y recuerda siempre por dónde entraste."]]},
	{"id": "gruta", "cap": 2, "t": "muro", "que": "muro_cristales", "txt": "Abre la Gruta de los Cristales", "dialogo": [
		["nilo", "La barrera cedió… y en cuanto entró agua limpia, los cristales del techo comenzaron a encenderse uno por uno."]]},
	{"id": "ocho", "cap": 2, "t": "rescate", "que": "rescate_pulpo", "txt": "Hay alguien atrapado dentro de la gruta", "dialogo": [
		["nilo", "Listo, Ocho. Me miró directo a los ojos y cambió al mismo azul de los cristales antes de desaparecer entre las columnas."]]},
	{"id": "m_pulpo", "cap": 2, "t": "monumento", "que": "pulpo", "txt": "Limpia al Guardián Pulpo al fondo de la gruta", "dialogo": [
		["bruno", "¡Aquí el faro! Desde la linterna se ve la gruta resplandecer bajo el mar… pero también veo algo malo: tres barcos con las luces apagadas echando redes al sur."],
		["bruno", "Y no estás solo: hay una muchacha con equipo de grabación esperándote en tu barco. Dice que es bióloga marina."]]},
	{"id": "lia1", "cap": 3, "t": "habla", "quien": "lia", "txt": "Sube a tu barco y habla con Lía", "dialogo": [
		["lia", "Hola, soy Lía. Llevo dos años cartografiando el sonido de este archipiélago… y siguiendo a esos tres barcos piratas."],
		["lia", "Pescan de noche con redes de arrastre prohibidas. Su capitán es Julián Barrales: lo denuncié siete veces, pero siempre corta motores y huye antes de que llegue la patrulla."],
		["nilo", "Si no pueden arrancar ni recoger sus redes, esta vez no escaparán."],
		["lia", "Justo lo que pensaba. Corta sus redes, abre sus jaulas y traba las hélices bajo el agua; yo mantengo a la patrulla en la radio. Solo evita sus reflectores."]]},
	{"id": "flota", "cap": 3, "t": "flota", "n": 3, "txt": "Sabotea los tres barcos del Banco Pesquero", "dialogo": [
		["barrales", "¡¿Quién anda ahí abajo?! ¡Esas redes me costaron años de deuda! ¡Sal a dar la cara!"],
		["nilo", "Dejaste a un delfín ahogándose en una de tus redes. ¿También le vas a pasar la factura a él?"],
		["barrales", "No me hables del mar como si fuera inocente. El mar se tragó a mi hermano menor hace treinta años… y yo le cobro cada noche desde entonces."],
		["lia", "¡Se acabó, Barrales! La patrulla ya rodea el banco. Sus barcos van remolcados… ¡lo lograste, Nilo!"]]},
	{"id": "chispa", "cap": 3, "t": "rescate", "que": "rescate_delfin", "txt": "Libera al delfín que dejó la flota", "dialogo": [
		["lia", "¡Estoy grabando sus silbidos con el hidrófono! No solo te está agradeciendo: está repitiendo una frecuencia que viene desde el sur profundo."]]},
	{"id": "m_delfin", "cap": 3, "t": "monumento", "que": "delfin", "txt": "Limpia al Guardián Delfín en el Banco Pesquero", "dialogo": [
		["lia", "Cuatro notas limpias en el espectrograma… Nilo, esto no es una canción cualquiera. Es un llamado de ida y vuelta: una madre preguntando dónde está su cría."]]},
	{"id": "pinzas", "cap": 4, "t": "herramienta", "que": "pinzas", "txt": "Consigue las pinzas en el taller de Inés", "dialogo": [
		["ines", "¿Dijiste Julián Barrales?… Es mi hijo mayor. No me dirige la palabra desde la noche en que enterramos un ataúd vacío."],
		["ines", "Tomás y Julián crecieron aprendiendo a hacer nudos juntos. Cuando La Esperanza se hundió, Julián juró que el mar nos había traicionado y se marchó lleno de rabia."],
		["ines", "Lleva estas pinzas al naufragio. Si la bitácora de Tomás sigue bajo ese casco, quizá por fin sepamos qué ocurrió realmente aquella noche."]]},
	{"id": "pecio", "cap": 4, "t": "zona", "que": "naufragio", "n": 14, "txt": "Limpia el naufragio para poder entrar", "dialogo": [
		["nilo", "Ya despejé la popa de La Esperanza… y no fue una roca lo que la detuvo. Hay una red de cable viejo enrollada alrededor de toda la hélice."]]},
	{"id": "bitacora", "cap": 4, "t": "objeto", "que": "bitacora", "txt": "Encuentra la bitácora de La Esperanza", "dialogo": [
		["nilo", "La funda de cuero la protegió del agua… es la letra de Tomás: «Tormenta cerrada. El timón no responde: una red a la deriva trabó la hélice y partió el casco.»"],
		["nilo", "«Algo enorme empujó nuestra balsa hacia la playa entre las olas. Era Luna. Los ocho compañeros ya tocaron arena.»"],
		["nilo", "«Vuelvo por este cuaderno para que mamá y Julián sepan que el mar no me mató… nos salvó. Fue la basura que tiramos al agua. —Tomás»"]]},
	{"id": "ines2", "cap": 4, "t": "habla", "quien": "ines", "txt": "Llévale la bitácora a Inés", "dialogo": [
		["ines", "...Luna los empujó a la orilla. Y lo que detuvo a mi hijo fue una red abandonada."],
		["ines", "Treinta años cargando odio contra el agua… Julián se volvió exactamente aquello que le arrebató a su hermano. No voy a esperar un día más: iré al puerto y se la leeré yo misma."],
		["ines", "Gracias, Nilo. A Tomás le habría brillado la cara al verte devolverle la vida a esta bahía."]]},
	{"id": "m_cangrejo", "cap": 4, "t": "monumento", "que": "cangrejo", "txt": "Limpia al Guardián Cangrejo junto al naufragio", "dialogo": [
		["nilo", "Cinco notas. Por primera vez el naufragio no parece una tumba: las langostas y los corales lo están convirtiendo en casa."],
		["abuela", "«Aquella noche de tormenta todos vimos el lomo azul de Luna entre la espuma… y al amanecer, solo quedó el silencio.»"]]},
	{"id": "barrales1", "cap": 5, "t": "habla", "quien": "barrales", "txt": "Alguien te espera en el muelle del faro", "da": {"mejora": ["traje", 2]}, "dialogo": [
		["barrales", "Tranquilo, no vengo a discutir. Mi madre me leyó cada página de la bitácora de Tomás… y me entregó lo que me tocaba oír hace treinta años."],
		["barrales", "Treinta años sembrando redes por despecho, y fue una red lo que mató a mi hermano mientras Luna salvaba a su tripulación. Destruí lo único que él amaba."],
		["nilo", "El pasado no se borra, Julián, pero todavía estamos a tiempo de salvar lo que queda ahí abajo."],
		["barrales", "Hay algo que nunca confesé por vergüenza: desde hace meses capto un canto quebrado en mi radio, desde el fondo de la Fosa del Silencio. Es una cría de ballena encerrada tras mis propias redes."],
		["barrales", "Toma mi traje de profundidad: aguanta 62 metros. Bruno sabe reforzarlo hasta el abismo. Desde hoy yo saco redes del mar… nunca más vuelvo a echarlas."]]},
	{"id": "z_hoya", "cap": 5, "t": "zona", "que": "hoya", "n": 14, "txt": "Limpia la Hoya Azul", "dialogo": [
		["lia", "¡Nilo, mira las paredes de la hoya! Al quitar el lodo, toda la columna de agua empezó a encenderse de bioluminiscencia."]]},
	{"id": "m_medusa", "cap": 5, "t": "monumento", "que": "medusa", "txt": "Limpia al Guardián Medusa en la Hoya Azul", "dialogo": [
		["lia", "Seis notas completas… ¡espera! Algo acaba de responder desde los 80 metros, en la Fosa del Silencio. Es una voz joven, cortita, intentando completar la séptima nota."]]},
	{"id": "traje3", "cap": 5, "t": "mejora", "que": "traje", "n": 3, "txt": "Refuerza el traje con Bruno para bajar a 85 m", "dialogo": [
		["bruno", "Doble sello de titanio y válvulas revisadas una por una. Aguanta 85 metros sin pestañear."],
		["bruno", "Hace treinta años no pude sacar al último náufrago de las profundidades. Hoy te toca a ti traer de vuelta a esa cría, Nilo. Mantendré la luz del faro fija hacia la fosa."]]},
	{"id": "fosa", "cap": 5, "t": "muro", "que": "muro_luna", "txt": "Abre la Caverna de Luna, en la Fosa del Silencio", "dialogo": [
		["nilo", "La compuerta de basura cedió… el agua entera vibra en el pecho. Ahí adentro alguien está cantando bajito en la oscuridad."]]},
	{"id": "lucero", "cap": 5, "t": "rescate", "que": "rescate_lucero", "txt": "Libera a Lucero", "dialogo": [
		["nilo", "Tranquilo, Lucero… ya corto el último cable. Respira hondo. Tu mamá nunca se fue: lleva años esperándote afuera."]]},
	{"id": "m_ballena", "cap": 5, "t": "monumento", "que": "ballena", "txt": "Limpia a la última guardiana", "dialogo": [
		["nilo", "Las siete notas… Lucero está subiendo hacia la superficie cantándolas todas seguidas."],
		["lia", "¡Nilo, sube ahora mismo! ¡Todos los hidrófonos se saturaron! Una sombra gigante acaba de cruzar la entrada de la bahía… ¡y el mar brilla de azul!"],
		["bruno", "Treinta años esperando desde esta torre… ahí está. ¡Volvió a casa!"],
		["ines", "Es Luna, Julián… ven, mira cómo abraza a su cría. Tomás lo sabía."],
		["barrales", "...Había olvidado que el mar podía sonar así. Perdón, hermano."],
		["nilo", "Abuela, puse a grabar desde la primera nota. Escucha."],
		["abuela", "El mar canta otra vez."]]},
]
# ---------- Misiones secundarias: las tres zonas ocultas ----------
# Se cuentan dentro de la historia de Nilo (cap: el capítulo en que aparecen) y nunca la detienen.
# pasos: [descubrir y limpiar, segundo objetivo, completada]. Cada paso trae lo que dice Nilo (o quien sea).
# basura: residuos de la historia, en coordenadas del modelo (o del mundo si "mundo": true).
const OCULTAS := [
	{"id": "cueva_cristal", "nombre": "La Cueva de Cristal", "titulo": "El Eco del Guardián", "cap": 2, "zona": "grutas", "cueva": "cristales",
	"modelo": "arco_cueva", "p": Vector2(82, 15), "giro": 1.5708, "int": Vector3(0, 2.6, 0), "choques": [[-5.8, 2.6, 0, 2.0], [5.8, 2.6, 0, 2.0]], "brillo": .28,
	"mundo": true, "basura": [["bidon", Vector2(96, 16)], ["tubo_pvc", Vector2(101, 17.5)], ["mascarilla", Vector2(108, 18)], ["bolsa", Vector2(116, 13)], ["botella_vidrio", Vector2(120.4, 20.8)], ["vaso_cafe", Vector2(124.5, 27)]],
	"rescate": "rescate_guardian", "premio": [60, 150],
	"pista": "Bruno dice que, detrás de la barrera de la gruta, los cristales guiaban a las tortugas.",
	"pasos": [
		{"t": "Cap. 1. El resplandor oculto", "meta": "Limpia los 6 residuos que apagan la Cueva de Cristal", "dialogo": [["nilo", "Detrás de la barrera la gruta se abre en una galería entera de cuarzo azul. Bruno contaba que este resplandor guiaba a las tortugas viejas cada migración."], ["nilo", "Los bidones y las bolsas ahogaron la corriente que alimentaba estos cristales. Si los saco, volverán a encenderse."]]},
		{"t": "Cap. 2. Aguas despejadas", "meta": "Libera a la Tortuga Guardiana con el cuchillo", "dialogo": [["nilo", "¡Los cristales volvieron a pulsar como estrellas bajo el agua! Y allá al fondo oigo golpes contra la piedra… una tortuga enorme quedó atrapada esperando que la ruta reabriera."]]},
		{"t": "Cap. 3. El retorno del Guardián", "meta": "", "dialogo": [["nilo", "La Tortuga Guardiana rodea los cristales y sale despacio hacia mar abierto. Otra ruta antigua vuelve a despertar."], ["bruno", "¡Aquí el faro! La cueva brilla tanto que se refleja en la superficie. Así la recordaba cuando Tomás y yo buceábamos de muchachos."]]}]},
	{"id": "pecio_sur", "nombre": "Pecio «Estrella del Sur»", "titulo": "La Última Bitácora", "cap": 4, "zona": "pecio_sur",
	"modelo": "pecio", "p": Vector2(-85, -175), "giro": 1.85, "int": Vector3(.27, 2.26, -3.25), "choques": [[.4, 2.0, 1.8, 1.9], [.5, 2.0, 4.4, 1.7]], "brillo": .12, "usa_vida": .15,
	"basura": [["boya_rota", Vector3(-4.5, 0, 1.8)], ["llanta", Vector3(-4.8, 0, -3.2)], ["tubo_pvc", Vector3(5.0, 0, 1.5)], ["red", Vector3(4.8, 0, -3.8)], ["silla_playa", Vector3(.8, 0, 8.2)], ["ancla_oxidada", Vector3(-1.5, 0, -8.5)]],
	"rescate": "rescate_pecio", "premio": [70, 160], "bitacora": true,
	"pista": "Lía vio en sus cartas un pesquero hundido al este del Banco Pesquero, lejos de todo.",
	"pasos": [
		{"t": "Cap. 1. Un casco olvidado", "meta": "Lee la bitácora en el timón y saca los 6 restos pesados del pecio", "dialogo": [["nilo", "Un pesquero partido sobre la arena. En la popa todavía se lee «Estrella del Sur», y sus viejas redes siguen cazando solas en la penumbra."]]},
		{"t": "Cap. 2. La promesa del capitán", "meta": "Libera a la mantarraya del pecio con el cuchillo", "dialogo": [["nilo", "El casco está despejado, pero junto a la popa una mantarraya lucha contra las últimas cuerdas de arrastre."]]},
		{"t": "Cap. 3. Redención en el arrecife", "meta": "", "dialogo": [["nilo", "Sin sus redes, la Estrella del Sur dejó de ser una trampa: los peces ya entran por las escotillas como si fuera un arrecife nuevo."], ["barrales", "Fue mi primer barco, antes de que la rabia me cegara. Prometí volver a cortar esas redes y nunca tuve el valor. Gracias por cumplir la promesa que yo rompí."]]}],
	"leer": [["nilo", "«Tormenta del 14 de octubre. El timón cedió frente a los bajos y las redes se soltaron sobre el coral.»"], ["nilo", "«Si alguien encuentra la Estrella del Sur antes que yo, que corte nuestras redes para que el mar no pague por nuestra imprudencia. —Capitán J. Barrales»"], ["nilo", "¿Capitán J. Barrales?… Antes de perder a Tomás, Julián todavía cuidaba estas aguas."]]},
	{"id": "santuario", "nombre": "Santuario de la Marea", "titulo": "La Promesa de la Marea", "cap": 1, "zona": "santuario",
	"modelo": "ruinas_arco", "p": Vector2(5, 178), "giro": -3.113, "int": Vector3(0, 2.55, 0), "choques": [[-3.1, 3.0, -3.8, .8], [3.1, 3.0, -3.8, .8], [4.6, 3.0, -1.0, .8]], "brillo": .22,
	"basura": [["barril_oxido", Vector3(0, 0, 7.6)], ["bateria", Vector3(-3.6, 0, 6.8)], ["ancla_oxidada", Vector3(3.6, 0, 6.8)], ["celular_roto", Vector3(-7.6, 0, 1.8)], ["botella_vidrio", Vector3(7.6, 0, 1.8)], ["mascarilla", Vector3(0, 0, -7.8)]],
	"premio": [80, 180], "eco": true,
	"pista": "Inés cuenta que al norte, mar adentro, la isla le hizo una promesa al mar sobre piedras talladas.",
	"pasos": [
		{"t": "Cap. 1. Piedras de otra era", "meta": "Limpia los 6 residuos que cubren el Santuario", "dialogo": [["nilo", "Columnas talladas en la misma piedra de los siete guardianes… aquí nació la promesa entre la isla y las ballenas."], ["nilo", "Los barriles y anclas cubrieron por completo el altar de la perla. Hay que devolverle el aliento."]]},
		{"t": "Cap. 2. Despertar el eco", "meta": "Usa el sonar frente al altar del Santuario", "dialogo": [["nilo", "El altar brilla limpio, pero la perla sigue dormida. Los grabados muestran anillos de sonido: espera un pulso que la despierte."]]},
		{"t": "Cap. 3. El canto del abismo", "meta": "", "dialogo": [["nilo", "La perla se encendió de turquesa y el pulso viajó leguas mar adentro… y desde muy lejos, algo grave y antiguo respondió."], ["nilo", "Abuela, esa era la promesa tallada en la piedra: cuando escuchamos al mar, el mar vuelve a hablarnos."]]}]},
]

const EPILOGO := "Luna y Lucero nadan juntos en la bahía bajo la luz del faro. El archipiélago vuelve a respirar, y el mar sigue siendo tuyo para cuidarlo hasta el último rincón."

const MENSAJES := [
	{"p": Vector2(12, 34), "txt": "«Si encuentras esta botella, recíclala por mí. Tiré demasiadas creyendo que el mar se las tragaba sin sentirlo. Perdón. —Un viajero»"},
	{"p": Vector2(-60, 40), "txt": "«Querido mar: hoy Tomás me enseñó a flotar mirando al cielo. Dijo que si confías en el agua, el agua te sostiene. —Julián, 9 años»"},
	{"p": Vector2(-160, -96), "txt": "«Los manatíes salen de la cueva cuando toco la armónica en el muelle. Si alguien pregunta, yo no sé nada. —Bruno»"},
	{"p": Vector2(146, -64), "txt": "«Día 212 en la torre. Conté 212 bolsas a la deriva y ningún barco. Esta noche dejo la luz encendida igual, por si Tomás o Luna buscan la orilla. —Bruno»"},
	{"p": Vector2(74, -182), "txt": "«Lista de la flota: redes, hielo, café. Dos veces intenté bajar a la fosa por ese canto en el radio y dos veces di media vuelta. —J. B.»"},
	{"p": Vector2(-148, 140), "txt": "«Diario de La Esperanza: el cocinero jura que vio un pato gigante con corona vigilando el cabo. Suspendan el ron… aunque yo también lo vi. —Contramaestre»"},
	{"p": Vector2(84, 40), "txt": "«Cuaderno acústico #14: los cristales de la gruta amplifican los 52 Hz como una caja de resonancia. Los antiguos sabían exactamente dónde tallar. —Lía»"},
	{"p": Vector2(104, 160), "txt": "«Expedición Fosa, 1994: aquí abajo el eco tarda cuatro segundos en volver. Anoche volvió en dos, y tenía melodía. Nadie quiso volver a bajar.»"},
]

const CARRERAS := [ # aros: [x, z, metros sobre el fondo] o profundidad fija si es negativa. El primero es la salida
	{"id": "arrecife", "nombre": "Vuelta al arrecife", "hondo": 20, "aros": [[8, -14, 5.0], [16, -22, 4.0], [27, -26, 5.0], [30, -40, 4.0], [43, -49, 5.5], [57, -44, 4.5], [61, -30, 5.0], [48, -19, 4.5], [34, -14, 6.0], [20, -10, 5.0]]},
	{"id": "atolon", "nombre": "Laguna y arrecife", "hondo": 20, "aros": [[16, 78, 5.0], [8, 84, -4.0], [-14, 76, -4.5], [-40, 84, -5.0], [-52, 104, -6.0], [-50, 126, -5.0], [-34, 144, -5.0], [-10, 150, -6.0], [16, 140, -5.0], [26, 118, -5.0], [24, 96, -5.0]]},
	{"id": "colmillos", "nombre": "Entre los Colmillos", "hondo": 20, "aros": [[110, -160, -6.0], [122, -166, -5.0], [134, -170, -5.0], [145, -180, -5.0], [152, -168, -4.5], [159, -156, -5.0], [169, -146, -6.0], [187, -146, -6.0], [193, -161, -6.0], [184, -176, -6.0], [180, -193, -6.0], [165, -203, -6.0], [148, -199, -5.0]]},
	{"id": "abismo", "nombre": "Descenso a la Hoya Azul", "hondo": 45, "aros": [[40, 44, 5.0], [50, 52, -14.0], [62, 54, -19.0], [65, 63, -24.0], [58, 69, -29.0], [50, 62, -34.0], [57, 54, -30.0], [64, 60, -23.0], [57, 66, -16.0], [48, 58, -9.0], [40, 46, -7.0]]},
]
const CAMPANARIO := {"p": Vector2(-96, -8), "giro": 1.2, "esc": 1.5, "premio": 140, "melodias": [[0, 2, 4], [4, 2, 3, 0], [0, 1, 4, 2, 3], [2, 4, 3, 1, 0, 2]],
	"txt": "Las cinco campanas tocan la canción que Luna cantaba al llegar."}
const ALTAR := {"id": "altar", "nombre": "Altar de los Espejos", "p": Vector2(186, -52), "giro": -1.9, "tipo": "espejos", "premio": 160, "txt": "La luz del altar vuelve a tocar el agua", "salas": [
		{"pista": "La lámpara del altar todavía alumbra. Lleva su luz a los tres cristales.", "f": ["##########", "#.....*..#", "#../..*..#", "#..P.....<", "##...../.#", "#.\\.*....#", "#........#", "##########"]},
		{"pista": "Un espejo pegado a la pared ya no se puede jalar. Piensa antes de empujar.", "f": ["#v#######", "#..*....#", "#..P...*#", "#...\\..*#", "#.#.....#", "#..\\....#", "##......#", "#########"]},
		{"pista": "Tres cristales, dos espejos.", "f": ["#########", "#....#..#", ">.P.....#", "#...*..##", "#../..\\.#", "#.**....#", "#..#..#.#", "#########"]},
		{"pista": "El último sello del altar.", "f": ["#######v#", "#..#....#", "#...*...#", "#.......#", "#./..#.P#", "#..#..\\.#", "###...*.#", "#########"]}]}
const ESTATUAS := [ # el pueblo antiguo esculpió a los animales que cuidaba: [modelo, x, z, giro, escala]
	["estatua_tiburon", 14, -136, 2.4, 1.3], ["estatua_tiburon", 62, -176, -.8, 1.1], ["estatua_ballena", -150, -44, 1.0, 1.0], ["busto", 100, 108, -2.2, 1.3], ["estatua_raya", -44, 44, 1.6, 1.1], ["busto", -88, 96, .6, 1.1], ["estatua_raya", 172, -44, -1.4, 1.0], ["estatua_raya", 198, -58, -2.4, 1.0]]
const COFRES := [ # escondidos en las islas y cuevas: premian explorar. alto: metros sobre el suelo
	{"id": "crater", "p": Vector2(-176, 36), "giro": .6, "premio": 120, "txt": "En el fondo del cráter: «Quien sube hasta aquí ve todo el mar de una mirada.»"},
	{"id": "templete", "p": Vector2(203.5, 21), "giro": 2.4, "premio": 120, "txt": "Los mapas del templete marcan seis islas. Alguien las cuidó a todas."},
	{"id": "laguna", "p": Vector2(-15, 111), "giro": 1.2, "premio": 90, "txt": "En la laguna: conchas, una brújula y monedas de otro siglo."},
	{"id": "colmillo", "p": Vector2(147, -163), "giro": -.8, "premio": 90, "txt": "Bajo la puerta de piedra: el botín de un pirata muy desordenado."},
	{"id": "capitan", "p": Vector2(-119, 131), "giro": 2.0, "premio": 100, "txt": "El cofre del capitán de La Esperanza. Adentro, su catalejo y su paga."},
	{"id": "gruta", "p": Vector2(127, 44), "giro": 3.1, "premio": 110, "txt": "Al fondo de la gruta, entre cristales: ofrendas para los guardianes."},
]
const RETOS := [
	{"id": "limpia_20", "nombre": "Primera marea", "desc": "Recoge 20 piezas de basura", "meta": 20, "tipo": "basura", "premio": 35},
	{"id": "limpia_150", "nombre": "Marea alta", "desc": "Recoge 150 piezas de basura", "meta": 150, "tipo": "basura", "premio": 120},
	{"id": "limpia_400", "nombre": "Mar abierto", "desc": "Recoge 400 piezas de basura", "meta": 400, "tipo": "basura", "premio": 300},
	{"id": "montones_5", "nombre": "Manos a la obra", "desc": "Deshaz 5 montones de basura", "meta": 5, "tipo": "montones", "premio": 60},
	{"id": "montones_20", "nombre": "Mudanza submarina", "desc": "Deshaz 20 montones de basura", "meta": 20, "tipo": "montones", "premio": 180},
	{"id": "primer_rescate", "nombre": "Ángel del arrecife", "desc": "Libera a tu primer animal atrapado", "meta": 1, "tipo": "rescates", "premio": 40},
	{"id": "rescata_todos", "nombre": "Guardia oceánica", "desc": "Libera a los 10 animales atrapados", "meta": 10, "tipo": "rescates", "premio": 200},
	{"id": "salir_mar", "nombre": "Tierra firme", "desc": "Sal del mar y pisa una isla o el barco", "meta": 1, "tipo": "superficie", "premio": 30},
	{"id": "guardianes_3", "nombre": "Tres notas", "desc": "Despierta a 3 guardianes de piedra", "meta": 3, "tipo": "monumentos", "premio": 90},
	{"id": "guardianes_7", "nombre": "La canción completa", "desc": "Despierta a los 7 guardianes", "meta": 7, "tipo": "monumentos", "premio": 300},
	{"id": "herramientas_6", "nombre": "Taller completo", "desc": "Consigue las 6 herramientas", "meta": 6, "tipo": "herramientas", "premio": 100},
	{"id": "fauna_8", "nombre": "Cuaderno de campo", "desc": "Descubre 8 especies distintas", "meta": 8, "tipo": "criaturas", "premio": 100},
	{"id": "fauna_todas", "nombre": "Biología marina", "desc": "Descubre las 23 especies", "meta": 23, "tipo": "criaturas", "premio": 400},
	{"id": "flota", "nombre": "Pesca cero", "desc": "Sabotea los 3 barcos de la flota", "meta": 3, "tipo": "flota", "premio": 120},
	{"id": "boyas_5", "nombre": "Red de boyas", "desc": "Encuentra las 5 boyas de descarga", "meta": 5, "tipo": "boyas", "premio": 90},
	{"id": "mensajes_8", "nombre": "Cartero del mar", "desc": "Lee los 8 mensajes en botella", "meta": 8, "tipo": "mensajes", "premio": 150},
	{"id": "guinos", "nombre": "¿Eso era un pato?", "desc": "Encuentra 2 cosas que no deberían estar aquí", "meta": 2, "tipo": "guinos", "premio": 80},
	{"id": "zona_oculta_1", "nombre": "Explorador secreto", "desc": "Descubre tu primera zona oculta", "meta": 1, "tipo": "zonas_ocultas", "premio": 50},
	{"id": "aros_1", "nombre": "Buzo veloz", "desc": "Gana una medalla en una carrera de aros", "meta": 1, "tipo": "carreras", "premio": 40},
	{"id": "aros_4", "nombre": "Señor de los aros", "desc": "Consigue medalla en las 4 carreras de aros", "meta": 4, "tipo": "carreras", "premio": 160},
	{"id": "oros_4", "nombre": "Todo en oro", "desc": "Consigue oro en las 4 carreras", "meta": 4, "tipo": "oros", "premio": 260},
	{"id": "campanas_1", "nombre": "Campanero", "desc": "Repite la melodía completa en el campanario hundido", "meta": 1, "tipo": "campanas", "premio": 60},
	{"id": "espejos_1", "nombre": "Portador de luz", "desc": "Resuelve el Altar de los Espejos", "meta": 1, "tipo": "altar", "premio": 60},
	{"id": "marea_1987", "nombre": "Récord mundial", "desc": "Junta 60 puntos seguidos en MAREA 1987", "meta": 60, "tipo": "record", "premio": 120},
	{"id": "islas_3", "nombre": "Isleño", "desc": "Pisa 3 islas del archipiélago", "meta": 3, "tipo": "islas", "premio": 60},
	{"id": "islas_6", "nombre": "Archipiélago", "desc": "Pisa las 6 islas del mapa", "meta": 6, "tipo": "islas", "premio": 180},
	{"id": "cofres_6", "nombre": "Cazatesoros", "desc": "Abre los 6 cofres escondidos", "meta": 6, "tipo": "cofres", "premio": 200},
	{"id": "historias_3", "nombre": "Guardián de las leyendas", "desc": "Completa las 3 misiones de las zonas ocultas", "meta": 3, "tipo": "historias", "premio": 180},
]
static func de(lista: Array, id: String) -> Dictionary:
	for q in lista:
		if q.id == id: return q
	return {}
static func cuevas() -> Array: return load("res://mundo/cuevas.json").data
