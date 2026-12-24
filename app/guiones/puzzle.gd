class_name Puzzle extends Control
# El recuerdo de un guardián por dentro: el mismo buzo en pixel art.
# Tres juegos: "barriles" (empujar), "corriente" (deslizarse) y "tubos" (girar piezas).
signal cambio_sala(i: int)
signal termino
const TX := 16
const DIB := ["................", ".........kkkk...", "........krwwrk..", "..kkkkk.krwkkkk.", ".kggggrkkrkcwck.", ".kggggrkykkcckk.", "..kkkkkkyyksskr.", "kkk.kyyyyyykk...", "kookyyyyyyyyyrk.", "koooyyyyykkkk...", "kooo.kyykyyk....", ".kkk..kk.kook...", ".........kook...", "..........kkk...", "................", "................"]
const PALS := { # cada guardián tiene su propio color
	"tortuga": ["#17606b", "#d9795a", "#ffc27a", "#8f4644", "#8fe3d0"], "caballito": ["#1f5f46", "#8a9a3c", "#e4e07a", "#4a5a2a", "#a8f0b0"], "pulpo": ["#3a2f66", "#a0568f", "#ffa8d0", "#5c2f63", "#c9b0ff"],
	"delfin": ["#1a5a8a", "#5a8fc4", "#d8f0ff", "#2c4f80", "#a8e0ff"], "cangrejo": ["#4a4038", "#b8763c", "#ffd08a", "#6a4228", "#ffe0b0"], "medusa": ["#123a6a", "#3a6fb0", "#8ff0ff", "#1c3f74", "#9fd8ff"],
	"ballena": ["#101f4a", "#4a55a0", "#c8c0ff", "#262c66", "#b0c8ff"], "arcade": ["#141018", "#2ad0a0", "#f0ff60", "#1c5a58", "#ff60c0"]}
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
	for con in [false, true]:
		for m in 16: tx["t%d%s" % [m, con]] = _hacer(func(x, y): return _tubo(x, y, m, con))
func _pintar(id: String) -> void:
	var c: Array = PALS.get(id, PALS.tortuga)
	PAL = {"fondo": Color(c[0]), "muro": Color(c[1]), "borde": Color(c[2]), "oscuro": Color(c[3]), "luz": Color(c[4])}
	for v in 4:
		tx["muro%d" % v] = _hacer(func(x, y): return PAL.oscuro if y == 15 or x == 15 or (y == 5 and x > v * 2 + 2 and x < v * 2 + 6) or (y == 10 and x > 9 - v and x < 12 - v) else PAL.muro)
		tx["roca%d" % v] = _hacer(func(x, y): return PAL.oscuro.lightened(.07) if y == 4 + v * 2 and x > v * 3 and x < v * 3 + 4 else PAL.oscuro)
	tx.pasto = _hacer(func(x, y): return PAL.borde if y >= 13 or (x % 4 == 1 and y >= 11 - (x * 7) % 3 + 1) else Color.TRANSPARENT)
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
		"tubos": n = Reglas.leer_tubos(s); n.muros = {}; cursor = Vector2i(0, n.e); est = {"g": n.g, "buzo": cursor, "objs": []}; agua = Reglas.con_agua(n, est.g)
	_ver(); cambio_sala.emit(sala); queue_redraw()
func _ver() -> void: vis = [Vector2(est.buzo)] + est.objs.map(func(o): return Vector2(o.p))
func quieto() -> bool:
	for i in vis.size():
		if vis[i].distance_to(Vector2(est.objs[i - 1].p if i else est.buzo)) > .02: return false
	return fin <= 0
func mueve(d: Vector2i) -> void:
	if not activo or not quieto(): return
	if d.x: mira = d.x
	if tipo == "tubos":
		var q := (cursor + d).clamp(Vector2i.ZERO, Vector2i(n.an - 1, n.al - 1))
		if q != cursor: cursor = q; est.buzo = q; son.toca("paso")
		return
	if tipo == "corriente":
		var s := Reglas.deslizar(n, est, d)
		if s.is_empty(): return
		hist.append(est); s.objs = []; est = s; son.toca("empuja"); return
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
		_ver()
func listo() -> bool:
	match tipo:
		"corriente": return est.juntas.size() == n.notas.size()
		"tubos": return Reglas.tubos_listos(n, est.g)
	return Reglas.resuelto(n, est)
func _chispas(p: Vector2, k := 16) -> void:
	for i in k: chis.append({"p": p * TX + Vector2(8, 8), "v": Vector2.from_angle(i * TAU / k) * (20 + (i * 17) % 40), "t": 1.0, "c": [Color("#ffd23e"), Color("#6dffb0"), Color("#ff7a62"), Color.WHITE][i % 4]})
func actualizar(dt: float) -> void:
	if not activo: return
	t += dt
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
func _draw() -> void:
	if n.is_empty(): return
	var r := get_window().size.y / size.y; var s := maxf(1.0, floorf(get_window().size.y / float(maxi(10, n.al) * TX))) / r
	var o := ((size / s - Vector2(n.an, n.al) * TX) * .5).floor()
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE * s); marco = [o, s]
	var gx := int(ceil(o.x / TX)); var gy := int(ceil(o.y / TX))
	for y in range(-gy, n.al + gy + 1):
		for x in range(-gx, n.an + gx + 1):
			var c := Vector2i(x, y); var p := o + Vector2(c) * TX; var v := absi(x * 7 + y * 5) % 4
			if x < 0 or y < 0 or x >= n.an or y >= n.al: draw_texture(tx["roca%d" % v], p)
			elif n.muros.has(c): draw_texture(tx["muro%d" % v], p)
			else:
				draw_rect(Rect2(p, Vector2.ONE * TX), PAL.fondo)
				if n.muros.has(c + Vector2i.DOWN): draw_texture(tx.pasto, p)
	for i in 26:
		var b := Vector2((i * 37) % (n.an * TX), n.al * TX - fmod(t * (6 + i % 5 * 3) + i * 29, n.al * TX)).floor()
		if not n.muros.has(Vector2i(b / TX)): draw_rect(Rect2(o + b, Vector2.ONE * (1 + i % 2)), Color(PAL.luz, .3))
	if tipo == "tubos": _dibuja_tubos(o)
	if tipo == "corriente":
		for p in n.notas: if not est.get("oidas", hist.back().get("oidas", []) if hist.size() else []).has(p): draw_texture(tx.nota, (o + Vector2(p) * TX + Vector2(0, sin(t * 3.0 + p.x) * 1.2)).round())
		for e in estela: draw_rect(Rect2(o + e[0] * TX + Vector2(6, 7), Vector2(4, 2)), Color(PAL.luz, e[1]))
	for m in n.get("metas", []): draw_texture(tx[("x" if m.t == "B" else "o") + str(est.objs.any(func(q): return q.p == m.p and q.t == m.t))], o + Vector2(m.p) * TX)
	for i in est.objs.size(): draw_texture(tx[est.objs[i].t + str(Reglas.en_meta(n, est.objs[i]))], (o + vis[i + 1] * TX).round())
	if tipo == "tubos": _dibuja_chispas(o); return
	var pb: Vector2 = (o + vis[0] * TX + Vector2(0, sin(t * 3) * .6)).round()
	draw_texture_rect(tx.buzo, Rect2(pb, Vector2(TX * mira, TX)), false)
	_dibuja_chispas(o)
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
