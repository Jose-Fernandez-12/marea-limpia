class_name Puzzle extends Control
# El recuerdo de un guardián por dentro: el mismo buzo en pixel art.
# Cinco juegos: "barriles" (empujar), "corriente" (deslizarse), "tubos" (girar piezas), "espejos" (llevar la luz) y "arcade" (esquivar en tiempo real).
signal cambio_sala(i: int)
signal termino
signal perdio(puntos: int)
const TX := 16
const DIB := ["................", ".........kkkk...", "........krwwrk..", "..kkkkk.krwkkkk.", ".kggggrkkrkcwck.", ".kggggrkykkcckk.", "..kkkkkkyyksskr.", "kkk.kyyyyyykk...", "kookyyyyyyyyyrk.", "koooyyyyykkkk...", "kooo.kyykyyk....", ".kkk..kk.kook...", ".........kook...", "..........kkk...", "................", "................"]
const PALS := { # cada guardián tiene su propio color
	"tortuga": ["#17606b", "#d9795a", "#ffc27a", "#8f4644", "#8fe3d0"], "caballito": ["#1f5f46", "#8a9a3c", "#e4e07a", "#4a5a2a", "#a8f0b0"], "pulpo": ["#3a2f66", "#a0568f", "#ffa8d0", "#5c2f63", "#c9b0ff"],
	"delfin": ["#1a5a8a", "#5a8fc4", "#d8f0ff", "#2c4f80", "#a8e0ff"], "cangrejo": ["#4a4038", "#b8763c", "#ffd08a", "#6a4228", "#ffe0b0"], "medusa": ["#123a6a", "#3a6fb0", "#8ff0ff", "#1c3f74", "#9fd8ff"],
	"ballena": ["#101f4a", "#4a55a0", "#c8c0ff", "#262c66", "#b0c8ff"], "arcade": ["#141018", "#2ad0a0", "#f0ff60", "#1c5a58", "#ff60c0"], "altar": ["#1a1838", "#6a5a9a", "#ffe9a8", "#2e2a5a", "#fff2b0"]}
var PAL := {}
var son: Sonido
var n := {}
var est := {}
var hist: Array = []
var vis: Array = []
var sala := 0
var t := 0.0
var fin := 0.0
var mira := 1
var chis: Array = []
var tx := {}
var activo := false
var reto := {}
var tipo := "barriles"
var cursor := Vector2i.ZERO
var agua := {}
var marco := [Vector2.ZERO, 1.0] # esquina y escala con que se dibujó: para saber qué pieza se tocó
var estela: Array = []
var prendidos := 0 # cristales con luz
# Maquinita: movimiento libre, basura que suma y medusas o anzuelos que duelen
var libre := Vector2.ZERO; var rumbo := Vector2.ZERO; var cosas: Array = []; var vidas := 3; var puntos := 0; var sale := 0.0; var herido := 0.0; var avanza := 0.0; var meta := 25 # 0: sin fin, por el récord

func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var col := {"k": "#12222b", "r": "#ff5e3a", "w": "#f7fbf6", "g": "#eef4f0", "c": "#8fe9f2", "y": "#ffc21f", "s": "#f7b98c", "o": "#ff5e3a"}
	tx.buzo = _hacer(func(x, y): return Color(col[DIB[y][x]]) if DIB[y][x] != "." else Color.TRANSPARENT)
	for ok in [false, true]:
		tx["B" + str(ok)] = _hacer(func(x, y): return _barril(x, y, ok))
		tx["b" + str(ok)] = _hacer(func(x, y): return _boya(x, y, ok))
	for m in ["x", "o"]:
		for ok in [false, true]: tx[m + str(ok)] = _hacer(func(x, y): return _meta(x, y if m == "x" else 15 - y, ok, Color("#ff7a62") if m == "x" else Color("#ffd23e")))
	tx.nota = _hacer(_nota)
	for m in ["/", "\\"]:
		for ok in [false, true]: tx[m + str(ok)] = _hacer(func(x, y): return _espejo(x if m == "\\" else 15 - x, y, ok))
	for ok in [false, true]: tx["cristal" + str(ok)] = _hacer(func(x, y): return _cristal(x, y, ok))
	for k in ARCADE: tx[k] = _hacer(func(x, y): var c: String = ARCADE[k][y][x] if y < ARCADE[k].size() else "."; return Color(COL2[c]) if COL2.has(c) else Color.TRANSPARENT)
	for con in [false, true]:
		for m in 16: tx["t%d%s" % [m, con]] = _hacer(func(x, y): return _tubo(x, y, m, con))
func _pintar(id: String) -> void:
	var c: Array = PALS.get(id, PALS.tortuga)
	PAL = {"fondo": Color(c[0]), "muro": Color(c[1]), "borde": Color(c[2]), "oscuro": Color(c[3]), "luz": Color(c[4])}
	var M: Color = PAL.muro; var O: Color = PAL.oscuro; var B: Color = PAL.borde
	for v in 6: # sillares tallados: canto con luz, junta en sombra, desgaste y, a veces, un caracol o un ojo grabado
		tx["muro%d" % v] = _hacer(func(x, y):
			var h := _az(x, y, v); var cc := M.darkened(.05 + .11 * h).lerp(O, .10 if (x + y) % 5 == 0 else 0.0)
			if x == 0 or y == 0: return M.lerp(B, .55)
			if x == 15 or y == 15: return O.darkened(.35)
			if x == 1 or y == 1: return M.lerp(B, .24)
			if x == 14 or y == 14: return O
			if v == 1 and y == 7: return O.darkened(.2)
			if v == 1 and y == 8: return M.lerp(B, .3)
			if v == 2 and x in [5, 6, 7, 8, 9, 10] and y in [5, 10] or v == 2 and y in [6, 7, 8, 9] and x in [4, 11]: return O.darkened(.1)
			if v == 2 and x in [7, 8] and y in [7, 8]: return PAL.luz
			if v == 3 and absi(x - 4 - y / 2) <= 0 and y < 11: return O.darkened(.25)
			if v == 4: var d := Vector2(x - 7.5, y - 7.5); var e := fposmod(d.length() - d.angle() * .62, 3.9); if d.length() < 5.6: return O.darkened(.12) if e < 1.3 else M.lerp(B, .16)
			return cc)
	for v in 6: # roca viva alrededor de la sala
		tx["roca%d" % v] = _hacer(func(x, y):
			var h := _az(x, y, v + 9); var g := O.darkened(.42)
			if h > .93: return O.darkened(.18)
			if h < .06: return O.darkened(.58)
			if v == 1 and Vector2(x - 8, y - 8).length() < 4.4 and Vector2(x - 8, y - 6.4).length() > 3.2: return O.darkened(.22)
			if v == 3 and y == 9 + (x * 3) % 2 and x > 3 and x < 12: return O.darkened(.6)
			return g)
	var V := Color("#3fa565").lerp(PAL.borde, .22); var V2 := V.darkened(.28)
	var ALGA := [[[2, 8], [6, 5], [10, 9]], [[4, 6], [8, 3]], [[1, 4], [12, 7]]]
	for v in 3: tx["pasto%d" % v] = _hacer(func(x, y): # algas onduladas y coralitos sobre los sillares
		var yy: int = 15 - y
		for q in ALGA[v]:
			var xo: int = q[0] + int(round(sin(yy * .9 + q[0]) * 1.1))
			if yy < q[1] and x == xo: return V if yy > 1 else V2
			if yy < q[1] - 2 and x == xo + 1: return V2
		if v == 1 and Vector2(x - 12, y - 13).length() < 2.6: return Color("#ff7a62") if (x + y) % 2 else Color("#ffb49a")
		return Color.TRANSPARENT)
	tx.liquen = _hacer(func(x, y): return Color(PAL.borde, .9) if y < 2 + (x * 5) % 3 and y > 0 and (x * 3) % 7 < 4 else Color.TRANSPARENT)
	tx.pez = _hacer(func(x, y): return PAL.fondo.lerp(PAL.luz, .34) if (Vector2((x - 8) * .62, y - 8).length() < 2.7) or (x < 5 and absi(y - 8) <= 4 - x and x > 0) else Color.TRANSPARENT)
func _az(x: int, y: int, v: int) -> float: return fposmod(sin(x * 12.99 + y * 78.23 + v * 37.7) * 43758.55, 1.0)
var telon: ImageTexture
func _hacer_telon() -> void: # fondo de la sala: agua en bandas con tramado, columnas y arcos a lo lejos, luz que baja
	var w: int = n.an * TX; var h: int = n.al * TX; var im := Image.create_empty(w, h, false, Image.FORMAT_RGBA8); var F: Color = PAL.fondo; var arriba_ := tipo == "espejos"
	for y in h:
		for x in w:
			var c: Color
			if arriba_: # visto desde arriba: losas gastadas
				var lx := (x + (y / 24 % 2) * 12) % 24; var ly := y % 24; c = F.lightened(.035 * _az(x / 24, y / 24, sala)); if lx == 0 or ly == 0: c = F.darkened(.32)
				elif lx == 1 or ly == 1: c = F.lightened(.07)
				if _az(x, y, 3) > .975: c = F.darkened(.2)
			else:
				var u := float(y) / h * 6.0; var f := fmod(u, 1.0); var b := int(u) + (1 if f > .5 and (f > .8 or (x + y) % 2 == 0) else 0); c = F.lightened(.17 - .055 * b) if b < 3 else F.darkened(.07 * (b - 3))
				var col := (x + sala * 13) % 58; var ca := h * (.30 + .18 * _az((x + sala * 13) / 58, 1, sala)) # columnas lejanas
				if col < 9 and y > ca: c = c.lerp(PAL.muro, .17 if col in [2, 5] else .11)
				elif col < 11 and y > ca - 3 and y <= ca: c = c.lerp(PAL.muro, .20)
				if fposmod(x + y * .55 + sala * 21, 71.0) < 15.0 and y < h * .8 and (x + y) % 2: c = c.lerp(PAL.luz, .10 * (1.0 - float(y) / h))
			im.set_pixel(x, y, c)
	telon = ImageTexture.create_from_image(im)
func _nota(x: int, y: int) -> Color:
	var c := Color("#ffd23e"); var b := Color("#12222b")
	var dentro := func(a: int, e: int) -> bool: return Vector2(a - 5.5, (e - 11.5) * 1.25).length() < 3.2 or (a >= 8 and a <= 9 and e >= 2 and e <= 11) or (a >= 9 and a <= 12 and e >= 2 + (a - 9) / 2 and e <= 5 + (a - 9) / 2)
	if dentro.call(x, y): return Color("#fff3b0") if x == 4 and y == 10 else c
	for d in [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]: if dentro.call(x + d.x, y + d.y): return b
	return Color.TRANSPARENT
func _tubo(x: int, y: int, m: int, con: bool) -> Color:
	var a := func(g: int) -> bool: # ¿este pixel cae en el tubo de medio ancho g?
		var cx := x * 2 - 15; var cy := y * 2 - 15
		return (absi(cx) <= g and absi(cy) <= g) or (m & 1 and absi(cx) <= g and cy < 0) or (m & 2 and absi(cy) <= g and cx > 0) or (m & 4 and absi(cx) <= g and cy > 0) or (m & 8 and absi(cy) <= g and cx < 0)
	if a.call(3): return Color("#6df0ff") if con else Color("#3b2f2a")
	if a.call(7): return Color("#f2c46a") if (x + y) % 9 != 0 else Color("#fff0b8")
	if a.call(9): return Color("#12222b")
	return Color.TRANSPARENT
func _hacer(f: Callable) -> ImageTexture:
	var im := Image.create_empty(TX, TX, false, Image.FORMAT_RGBA8)
	for y in TX:
		for x in TX: im.set_pixel(x, y, f.call(x, y))
	return ImageTexture.create_from_image(im)
const COL2 := {"k": "#12222b", "p": "#ff60c0", "q": "#a83a8a", "w": "#f7fbf6", "v": "#3fbf6a", "V": "#1f7a45", "g": "#b8c4c8", "G": "#6f7f86", "r": "#ff5e3a", "R": "#a92f1c", "y": "#ffd23e", "a": "#5ad0ff", "A": "#2a78c0"}
const ARCADE := { # todo dibujado a mano, píxel por píxel
	"medusa": ["................", ".....kkkkkk.....", "...kkppppppkk...", "..kppwwpppppqk..", "..kpwwpppppqqk..", ".kppppppppppqqk.", ".kpkkppppkkpqqk.", ".kppppppppppqqk.", ".kqqpqqpqqpqqqk.", "..kkqkkqkkqkkk..", "...kp.kp.kp.k...", "...pk..p..pk....", "....p.pk..p.....", "...pk..p...p....", "....p......k....", "................"],
	"botella": ["................", "......kkkk......", "......krrk......", "......kkkk......", "......kvvk......", ".....kvwvVk.....", "....kvwvvvVk....", "....kvwvvvVk....", "....kwwwwwwk....", "....kwrrrrwk....", "....kwwwwwwk....", "....kvwvvvVk....", "....kvvvvvVk....", "....kVVVVVVk....", ".....kkkkkk.....", "................"],
	"lata": ["................", "................", "....kkkkkkkk....", "...kgwwwwwwgk...", "...kkkkkkkkkk...", "...krrrrrrrRk...", "...krwwrrrrRk...", "...kwwwwwwwwk...", "...kwwwwwwwwk...", "...krrrrwwrRk...", "...krrrrrrrRk...", "...kkkkkkkkkk...", "...kgGGGGGGGk...", "....kkkkkkkk....", "................", "................"],
	"bolsa": ["................", "....kk....kk....", "...kwk....kwk...", "...kwk....kwk...", "...kwwk..kwwk...", "...kwwwkkwwgk...", "..kwwwwwwwwwgk..", "..kwwaaaaawwgk..", "..kwwawwwawwgk..", "..kwwaaaaawwgk..", "..kwwwwwwwwwgk..", "..kwwwwwwwwggk..", "...kgwwwwwggk...", "....kkkkkkkk....", "................", "................"],
	"anzuelo": [".......k........", ".......k........", ".......k........", ".......k........", ".......k........", "......kgk.......", "......kgk.......", "......kgk.......", "......kgk.......", "......kgk.......", "..k...kgk.......", ".kgk..kgk.......", ".kgk..kgk.......", ".kggkkggk.......", "..kgggggk.......", "...kkkkk........"],
	"corazon": ["................", "..kkkk..kkkk....", ".krrrrkkrrrrk...", ".krwwrrrrrrRk...", ".krwrrrrrrrRk...", ".krrrrrrrrrRk...", "..krrrrrrrRk....", "...krrrrrRk.....", "....krrrRk......", ".....krRk.......", "......kk........", "................", "................", "................", "................", "................"],
	"perla": ["................", "................", "................", ".....kkkkkk.....", "....kyyyyyyk....", "...kywwyyyyyk...", "...kywyyyyyyk...", "...kyyyyyyyyk...", "...kyyyyyyyyk...", "...kyyyyyyyyk...", "....kyyyyyyk....", ".....kkkkkk.....", "................", "................", "................", "................"]}
func _espejo(x: int, y: int, ok: bool) -> Color: # bloque de piedra con un cristal en diagonal
	if x < 1 or x > 14 or y < 1 or y > 14: return Color.TRANSPARENT
	if x == 1 or x == 14 or y == 1 or y == 14: return Color("#12222b")
	var d := absi(x - y)
	if d <= 1: return Color("#fff6d0") if ok else (Color("#d8f6ff") if d == 0 else Color("#8fc8e0"))
	if d == 2: return Color("#ffd23e") if ok else Color("#3f6a86")
	return Color("#7d6ab0") if x + y < 14 else Color("#5a4a88") if x + y < 22 else Color("#40346a")
func _cristal(x: int, y: int, ok: bool) -> Color:
	var a := absi(x * 2 - 15); var h := (15 - y) if y > 9 else y + 5
	if y < 1 or y > 14 or a > mini(11, h): return Color.TRANSPARENT
	if a >= mini(11, h) - 1: return Color("#12222b")
	if ok: return Color("#ffffff") if (x + y) % 7 < 2 else Color("#fff08a") if x < 8 else Color("#ffc83e")
	return Color("#4a6a9a") if x < 8 else Color("#33497a")
func _barril(x: int, y: int, ok: bool) -> Color:
	if x < 2 or x > 13 or y < 1 or y > 14: return Color.TRANSPARENT
	if x == 2 or x == 13 or y == 1 or y == 14: return Color("#12222b")
	if (absi(x * 2 - 15) <= 1 and y > 5 and y < 10) or (absi(x * 2 - 15) <= 3 and (y == 7 or y == 8)): return Color("#bfffd0") if ok else Color("#ffd23e")
	if y == 4 or y == 11: return Color("#5b2024")
	return Color("#ff7a62") if x < 6 else Color("#8c2a2c") if x > 10 else Color("#d8443a")
func _boya(x: int, y: int, ok: bool) -> Color:
	var d := Vector2(x - 7.5, y - 7.5); var r := d.length()
	if r > 7: return Color.TRANSPARENT
	if r > 5.9: return Color("#12222b")
	if r < 2.5: return Color("#bfffd0") if ok else Color("#17606b")
	return Color("#ff8a3d") if int((d.angle() + PI) / (PI / 2)) % 2 else Color("#fff6e6")
func _meta(x: int, y: int, ok: bool, c: Color) -> Color:
	if y >= 13 and y <= 14 and x > 1 and x < 14: return Color("#6dffb0") if ok else c
	if y >= 12 and x > 0 and x < 15: return Color("#12222b")
	if not ok and ((y >= 3 and y < 7 and absi(x * 2 - 15) <= 1) or (y >= 7 and y < 10 and absi(x * 2 - 15) <= 2 * (9 - y) + 1)): return c
	return Color.TRANSPARENT

func abrir(d: Dictionary) -> void: reto = d; tipo = d.tipo; sala = 0; activo = true; _pintar(d.id); cargar()
func cargar() -> void:
	var s: Dictionary = reto.salas[sala]; hist = []; fin = 0; chis = []; estela = []; agua = {}
	match tipo:
		"barriles": n = Reglas.leer(s.f); est = {"buzo": n.buzo, "objs": n.objs}
		"corriente": n = Reglas.leer_corriente(s.f); est = {"buzo": n.buzo, "juntas": [], "objs": []}
		"espejos": n = Reglas.leer_espejos(s.f); est = {"buzo": n.buzo, "objs": n.objs}; prendidos = Reglas.encendidos(n, n.objs).size()
		"arcade": n = {"an": 14, "al": 10, "muros": {}}; est = {"buzo": Vector2i(3, 5), "objs": []}; libre = Vector2(3, 5); cosas = []; vidas = 3; puntos = 0; sale = 1.2; herido = 0.0; avanza = 0.0
		"tubos": n = Reglas.leer_tubos(s); n.muros = {}; cursor = Vector2i(0, n.e); est = {"g": n.g, "buzo": cursor, "objs": []}; agua = Reglas.con_agua(n, est.g)
	_hacer_telon(); _ver(); cambio_sala.emit(sala); queue_redraw()
func _ver() -> void: vis = [Vector2(est.buzo)] + est.objs.map(func(o): return Vector2(o.p))
func quieto() -> bool:
	for i in vis.size():
		if vis[i].distance_to(Vector2(est.objs[i - 1].p if i else est.buzo)) > .02: return false
	return fin <= 0
func mueve(d: Vector2i) -> void:
	if not activo or not quieto(): return
	if tipo == "arcade": return
	if d.x: mira = d.x
	if tipo == "tubos":
		var q := (cursor + d).clamp(Vector2i.ZERO, Vector2i(n.an - 1, n.al - 1))
		if q != cursor: cursor = q; est.buzo = q; son.toca("paso")
		return
	if tipo == "corriente":
		var s := Reglas.deslizar(n, est, d)
		if s.is_empty(): return
		hist.append(est); s.objs = []; est = s; son.toca("empuja"); return
	if tipo == "espejos":
		var e := Reglas.empujar(n, est, d)
		if e.is_empty(): return
		hist.append(est); est = e; son.toca("empuja" if e.empuje else "paso"); var k := Reglas.encendidos(n, est.objs)
		if k.size() > prendidos: son.nota(k.size() + 1); for c in k: _chispas(Vector2(c), 6)
		prendidos = k.size(); return
	var s := Reglas.mover(n, est, d)
	if s.is_empty(): return
	hist.append(est)
	var ya: int = est.objs.filter(func(o): return Reglas.en_meta(n, o)).size()
	est = s; son.toca("empuja" if s.empuje else "paso")
	if est.objs.filter(func(o): return Reglas.en_meta(n, o)).size() > ya: son.toca("placa")
func gira() -> void: # solo en las tuberías
	if tipo != "tubos" or not activo or fin > 0: return
	hist.append({"g": est.g.duplicate(), "buzo": cursor, "objs": []}); var i := cursor.y * int(n.an) + cursor.x; var antes := agua.size()
	est.g = est.g.duplicate(); est.g[i] = Reglas.girar(est.g[i]); agua = Reglas.con_agua(n, est.g); son.toca("placa" if agua.size() > antes else "paso")
func toca_en(p: Vector2) -> bool: # tocar una pieza la gira
	if tipo != "tubos" or not activo or fin > 0: return false
	var c := Vector2i((p / marco[1] - marco[0]).floor() / TX)
	if p.x / marco[1] < marco[0].x or p.y / marco[1] < marco[0].y or c.x >= n.an or c.y >= n.al: return false
	cursor = c; est.buzo = c; vis[0] = Vector2(c); gira(); return true
func deshacer() -> void:
	if hist.size() and fin <= 0:
		est = hist.pop_back(); son.toca("paso")
		if tipo == "tubos": cursor = est.buzo; agua = Reglas.con_agua(n, est.g)
		if tipo == "espejos": prendidos = Reglas.encendidos(n, est.objs).size()
		_ver()
func listo() -> bool:
	match tipo:
		"corriente": return est.juntas.size() == n.notas.size()
		"tubos": return Reglas.tubos_listos(n, est.g)
		"espejos": return prendidos == n.cristales.size()
	return Reglas.resuelto(n, est)
func _chispas(p: Vector2, k := 16) -> void:
	for i in k: chis.append({"p": p * TX + Vector2(8, 8), "v": Vector2.from_angle(i * TAU / k) * (20 + (i * 17) % 40), "t": 1.0, "c": [Color("#ffd23e"), Color("#6dffb0"), Color("#ff7a62"), Color.WHITE][i % 4]})
func actualizar(dt: float) -> void:
	if not activo: return
	t += dt
	if tipo == "arcade": _arcade(dt); queue_redraw(); return
	for i in vis.size():
		var o := Vector2(est.objs[i - 1].p if i else est.buzo); var q := dt * (13.0 if i else 17.0 if tipo != "barriles" else 9.5)
		if tipo == "corriente" and vis[0].distance_to(o) > .1: estela.append([vis[0], .35])
		if absf(o.x - vis[i].x) > .001: vis[i].x = move_toward(vis[i].x, o.x, q)
		else: vis[i].y = move_toward(vis[i].y, o.y, q)
	for e in estela: e[1] -= dt
	estela = estela.filter(func(e): return e[1] > 0)
	if tipo == "corriente": # la nota suena cuando el buzo pasa por ella, no al decidir el camino
		for i in n.notas.size():
			var p: Vector2i = n.notas[i]
			if est.juntas.has(p) and not est.get("oidas", []).has(p) and vis[0].distance_to(Vector2(p)) < .6:
				if not est.has("oidas"): est.oidas = hist.back().get("oidas", []).duplicate() if hist.size() else []
				if not est.oidas.has(p): est.oidas.append(p); son.nota(est.oidas.size() - 1); _chispas(Vector2(p), 8)
	for c in chis: c.p += c.v * dt; c.t -= dt
	chis = chis.filter(func(c): return c.t > 0)
	if fin <= 0 and quieto() and listo():
		fin = 1.3 if tipo != "tubos" else 1.8; son.toca("sala")
		for o in est.objs: _chispas(Vector2(o.p))
		if tipo == "tubos": _chispas(Vector2(n.an - 1, n.s), 28)
	elif fin > 0:
		fin -= dt
		if fin <= 0:
			sala += 1
			if sala < reto.salas.size(): cargar()
			else: activo = false; termino.emit(); return
	queue_redraw()
func _arcade(dt: float) -> void:
	for c in chis: c.p += c.v * dt; c.t -= dt
	chis = chis.filter(func(c): return c.t > 0)
	if fin > 0:
		fin -= dt
		if fin <= 0:
			activo = false
			if meta > 0 and puntos >= meta: termino.emit()
			else: perdio.emit(puntos)
		return
	var ritmo := 1.0 + minf(1.3, puntos * .022); avanza += dt * 3.4 * ritmo; herido = maxf(0.0, herido - dt); sale -= dt
	if rumbo.x: mira = 1 if rumbo.x > -.2 else -1
	libre = (libre + rumbo.limit_length(1.0) * 7.2 * dt).clamp(Vector2(.2, .6), Vector2(n.an - 1.4, n.al - 1.8))
	if sale <= 0.0:
		sale = randf_range(.42, .78) / ritmo; var q := randf(); var y := randf_range(.8, n.al - 2.2)
		var k: String = ["botella", "lata", "bolsa"][randi() % 3] if q < .56 else "medusa" if q < .82 else "anzuelo" if q < .93 else "perla"
		cosas.append({"k": k, "p": Vector2(n.an + .5, y if k != "anzuelo" else -1.0), "y": y, "f": randf() * TAU, "v": randf_range(2.8, 3.8) * ritmo * (.8 if k == "medusa" else 1.0)})
	for c in cosas:
		c.p.x -= c.v * dt
		if c.k == "medusa": c.p.y = c.y + sin(t * 2.2 + c.f) * 1.3
		elif c.k == "anzuelo": c.p.y = minf(c.p.y + dt * 3.0, c.y * .8)
		var malo: bool = c.k in ["medusa", "anzuelo"]
		if c.p.distance_to(libre) > (.62 if malo else .95): continue
		if not malo: c.p.x = -9.0; puntos += 5 if c.k == "perla" else 1; son.toca("moneda" if c.k == "perla" else "recoge", 1.0 + (puntos % 8) * .06); _chispas(libre, 6)
		elif herido <= 0.0:
			vidas -= 1; herido = 1.6; son.toca("lleno"); _chispas(libre, 14)
			if vidas <= 0: fin = 1.8
	cosas = cosas.filter(func(c): return c.p.x > -1.5)
	if meta > 0 and puntos >= meta: fin = 1.4; son.toca("sala"); _chispas(libre, 30)
func _dibuja_arcade(o: Vector2) -> void:
	var W: float = n.an * TX; var H: float = n.al * TX
	draw_rect(Rect2(o, Vector2(W, H)), PAL.fondo)
	for i in 34: # tres planos de burbujas y estrellas de plancton que pasan
		var pl := i % 3 + 1; var x := W - fmod(avanza * 5.0 * pl + i * 53.0, W); draw_rect(Rect2((o + Vector2(x, (i * 37) % int(H - 24) + 4)).floor(), Vector2.ONE * (1 if pl < 3 else 2)), Color(PAL.luz, .22 * pl))
	for i in range(-1, int(n.an) + 2): # fondo de la fosa, con su silueta
		var x := i * TX - fmod(avanza * TX, TX); var k := int(avanza) + i; var h := 7 + (k * 7) % 9; draw_rect(Rect2((o + Vector2(maxf(x, 0), H - h)).floor(), Vector2(minf(TX, W - x), h)), PAL.oscuro); draw_rect(Rect2((o + Vector2(maxf(x, 0), H - h)).floor(), Vector2(minf(TX, W - x), 2)), PAL.muro)
	for c in cosas:
		if c.p.x < -.2 or c.p.x > n.an - .9: continue
		if c.k == "anzuelo": draw_rect(Rect2((o + Vector2(c.p.x * TX + 7, 0)).floor(), Vector2(1, maxf(0, c.p.y * TX))), Color("#b8c4c8"))
		draw_texture(tx[c.k], (o + c.p * TX).round())
	if herido <= 0.0 or fmod(t, .2) < .12: draw_texture_rect(tx.buzo, Rect2((o + libre * TX).round(), Vector2(TX * mira, TX)), false)
	for i in vidas: draw_texture(tx.corazon, o + Vector2(3 + i * 14, 2))
	draw_rect(Rect2(o, Vector2(W, H)), PAL.borde, false, 1.0); _dibuja_chispas(o)
	if fmod(t, 4.0) < .06: draw_rect(Rect2(o, Vector2(W, H)), Color(1, 1, 1, .05)) # parpadeo del tubo viejo
func _draw() -> void:
	if n.is_empty(): return
	var r := get_window().size.y / size.y; var s := maxf(1.0, floorf(get_window().size.y / float(maxi(10, n.al) * TX))) / r
	var o := ((size / s - Vector2(n.an, n.al) * TX) * .5).floor()
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE * s); marco = [o, s]
	var gx := int(ceil(o.x / TX)); var gy := int(ceil(o.y / TX))
	draw_texture(telon, o)
	if not tipo in ["espejos", "arcade"]:
		for i in 5: # peces que cruzan al fondo
			var W: float = n.an * TX; var se := 1.0 if i % 2 else -1.0; var x := fposmod(t * (7.0 + i * 2.3) * se + i * 61.0, W + 40.0) - 20.0; var y: float = fmod(i * 47.0, n.al * TX * .7) + 14.0 + sin(t + i) * 3.0
			if x > 0 and x < W - TX: draw_texture_rect(tx.pez, Rect2((o + Vector2(x, y)).round(), Vector2(TX * se, TX)), false)
	for y in range(-gy, n.al + gy + 1):
		for x in range(-gx, n.an + gx + 1):
			var c := Vector2i(x, y); var p := o + Vector2(c) * TX; var v := absi(x * 7 + y * 5 + x * y) % 6
			if x < 0 or y < 0 or x >= n.an or y >= n.al: draw_texture(tx["roca%d" % v], p)
			elif n.muros.has(c):
				draw_texture(tx["muro%d" % v], p)
				if not n.muros.has(c + Vector2i.DOWN) and y < n.al - 1: draw_texture(tx.liquen, p + Vector2(0, TX - 1))
			else:
				if n.muros.has(c + Vector2i.UP): draw_rect(Rect2(p, Vector2(TX, 3)), Color(0, 0, 0, .28)) # sombra de contacto
				if n.muros.has(c + Vector2i.LEFT): draw_rect(Rect2(p, Vector2(2, TX)), Color(0, 0, 0, .18))
				if tipo != "espejos" and n.muros.has(c + Vector2i.DOWN) and v < 5 and not n.get("metas", []).any(func(m): return m.p == c): draw_texture(tx["pasto%d" % (v % 3)], p)
	if tipo == "arcade": _dibuja_arcade(o); return
	for i in 26:
		var b := Vector2((i * 37) % (n.an * TX), n.al * TX - fmod(t * (6 + i % 5 * 3) + i * 29, n.al * TX)).floor()
		if not n.muros.has(Vector2i(b / TX)): draw_rect(Rect2(o + b, Vector2.ONE * (1 + i % 2)), Color(PAL.luz, .3))
	if tipo == "tubos": _dibuja_tubos(o)
	if tipo == "corriente":
		for p in n.notas: if not est.get("oidas", hist.back().get("oidas", []) if hist.size() else []).has(p): draw_texture(tx.nota, (o + Vector2(p) * TX + Vector2(0, sin(t * 3.0 + p.x) * 1.2)).round())
		for e in estela: draw_rect(Rect2(o + e[0] * TX + Vector2(6, 7), Vector2(4, 2)), Color(PAL.luz, e[1]))
	if tipo == "espejos": _dibuja_rayo(o)
	for m in n.get("metas", []): draw_texture(tx[("x" if m.t == "B" else "o") + str(est.objs.any(func(q): return q.p == m.p and q.t == m.t))], o + Vector2(m.p) * TX)
	for i in est.objs.size(): draw_texture(tx[est.objs[i].t + str(Reglas.en_meta(n, est.objs[i]) if tipo != "espejos" else rayo_en.has(est.objs[i].p))], (o + vis[i + 1] * TX).round())
	if tipo == "tubos": _dibuja_chispas(o); return
	var pb: Vector2 = (o + vis[0] * TX + Vector2(0, sin(t * 3) * .6)).round()
	draw_texture_rect(tx.buzo, Rect2(pb, Vector2(TX * mira, TX)), false)
	_dibuja_chispas(o)
var rayo_en := {}
func _dibuja_rayo(o: Vector2) -> void:
	var c0 := Vector2.ONE * TX * .5; var q := quieto(); var r := Reglas.rayo(n, est.objs) if q else []; rayo_en = {}; var a: Vector2 = o + Vector2(n.faro) * TX + c0
	draw_rect(Rect2(o + Vector2(n.faro) * TX + Vector2(2, 2), Vector2(12, 12)), Color("#12222b")); draw_rect(Rect2(o + Vector2(n.faro) * TX + Vector2(4, 4), Vector2(8, 8)), Color("#ffd23e") if fmod(t, .6) < .4 else Color("#fff6d0"))
	for c in n.cristales: draw_texture(tx["cristal" + str(q and r.any(func(k): return k[0] == c))], o + Vector2(c) * TX)
	var ps := [a]
	for k in r:
		rayo_en[k[0]] = true; ps.append(o + Vector2(k[0]) * TX + c0)
	if r.size(): ps.append(ps[-1] + Vector2(r[-1][1]) * TX * .5)
	for i in ps.size() - 1:
		for g in [[5.0, .16], [2.6, .40], [1.0, 1.0]]: var l: Vector2 = ps[i].min(ps[i + 1]) - Vector2.ONE * g[0] * .5; draw_rect(Rect2(l, (ps[i] - ps[i + 1]).abs() + Vector2.ONE * g[0]), Color("#fff3a8") if g[1] == 1.0 else Color(1.0, .85, .35, g[1] * (.8 + .2 * sin(t * 9.0))))
	for i in 5: # chispas que corren por el rayo
		if ps.size() < 3: break
		var u := fmod(t * 5.0 + i * ps.size() / 5.0, ps.size() - 1.0); draw_rect(Rect2(ps[int(u)].lerp(ps[int(u) + 1], fmod(u, 1.0)).floor(), Vector2(2, 2)), Color.WHITE)
func _dibuja_chispas(o: Vector2) -> void:
	for c in chis: draw_rect(Rect2((o + c.p).floor(), Vector2(2, 2)), c.c)
func _dibuja_tubos(o: Vector2) -> void:
	for y in n.al:
		for x in n.an:
			var p := o + Vector2(x, y) * TX; var c := Vector2i(x, y)
			draw_rect(Rect2(p + Vector2(.5, .5), Vector2.ONE * (TX - 1)), Color(PAL.oscuro, .55)); draw_texture(tx["t%d%s" % [est.g[y * n.an + x], agua.has(c)]], p)
			if agua.has(c) and int(t * 6.0 - agua[c]) % 4 == 0: draw_rect(Rect2(p + Vector2(7, 7), Vector2(2, 2)), Color.WHITE)
	var a := o + Vector2(-1, n.e) * TX; var b := o + Vector2(n.an, n.s) * TX; var ok := listo()
	draw_texture(tx["t10true"], a); draw_texture(tx["t10" + str(ok)], b)
	for i in 3: # flechas: por dónde entra y por dónde sale
		var f := fmod(t * 1.5 + i / 3.0, 1.0); draw_rect(Rect2((a + Vector2(f * 14 - 14, 7)).floor(), Vector2(3, 2)), Color(PAL.luz, 1 - f)); draw_rect(Rect2((b + Vector2(16 + f * 14, 7)).floor(), Vector2(3, 2)), Color(PAL.luz if ok else Color("#ff7a62"), 1 - f))
	if fin <= 0: draw_rect(Rect2(o + vis[0] * TX, Vector2.ONE * TX), Color.WHITE if fmod(t, .8) < .55 else PAL.borde, false, 1.0)
