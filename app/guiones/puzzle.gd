class_name Puzzle extends Control
# El mural por dentro: el mismo buzo en pixel art.
signal cambio_sala(i: int)
signal termino
const TX := 16
const DIB := ["................", ".........kkkk...", "........krwwrk..", "..kkkkk.krwkkkk.", ".kggggrkkrkcwck.", ".kggggrkykkcckk.", "..kkkkkkyyksskr.", "kkk.kyyyyyykk...", "kookyyyyyyyyyrk.", "koooyyyyykkkk...", "kooo.kyykyyk....", ".kkk..kk.kook...", ".........kook...", "..........kkk...", "................", "................"]
const PAL := {"fondo": Color("#17606b"), "muro": Color("#d9795a"), "borde": Color("#ffc27a"), "oscuro": Color("#8f4644"), "luz": Color("#8fe3d0")}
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

func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var col := {"k": "#12222b", "r": "#ff5e3a", "w": "#f7fbf6", "g": "#eef4f0", "c": "#8fe9f2", "y": "#ffc21f", "s": "#f7b98c", "o": "#ff5e3a"}
	tx.buzo = _hacer(func(x, y): return Color(col[DIB[y][x]]) if DIB[y][x] != "." else Color.TRANSPARENT)
	for ok in [false, true]:
		tx["B" + str(ok)] = _hacer(func(x, y): return _barril(x, y, ok))
		tx["b" + str(ok)] = _hacer(func(x, y): return _boya(x, y, ok))
	for v in 4:
		tx["muro%d" % v] = _hacer(func(x, y): return PAL.oscuro if y == 15 or x == 15 or (y == 5 and x > v * 2 + 2 and x < v * 2 + 6) or (y == 10 and x > 9 - v and x < 12 - v) else PAL.muro)
		tx["roca%d" % v] = _hacer(func(x, y): return PAL.oscuro.lightened(.07) if y == 4 + v * 2 and x > v * 3 and x < v * 3 + 4 else PAL.oscuro)
	tx.pasto = _hacer(func(x, y): return PAL.borde if y >= 13 or (x % 4 == 1 and y >= 11 - (x * 7) % 3 + 1) else Color.TRANSPARENT)
	for m in ["x", "o"]:
		for ok in [false, true]: tx[m + str(ok)] = _hacer(func(x, y): return _meta(x, y if m == "x" else 15 - y, ok, Color("#ff7a62") if m == "x" else Color("#ffd23e")))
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

func abrir() -> void: sala = 0; activo = true; cargar()
func cargar() -> void:
	n = Reglas.leer(Datos.MURAL.salas[sala].f); est = {"buzo": n.buzo, "objs": n.objs}; hist = []; fin = 0; chis = []
	_ver(); cambio_sala.emit(sala); queue_redraw()
func _ver() -> void: vis = [Vector2(est.buzo)] + est.objs.map(func(o): return Vector2(o.p))
func quieto() -> bool:
	for i in vis.size():
		if vis[i].distance_to(Vector2(est.objs[i - 1].p if i else est.buzo)) > .02: return false
	return fin <= 0
func mueve(d: Vector2i) -> void:
	if not activo or not quieto(): return
	if d.x: mira = d.x
	var s := Reglas.mover(n, est, d)
	if s.is_empty(): return
	hist.append(est)
	var ya: int = est.objs.filter(func(o): return Reglas.en_meta(n, o)).size()
	est = s; son.toca("empuja" if s.empuje else "paso")
	if est.objs.filter(func(o): return Reglas.en_meta(n, o)).size() > ya: son.toca("placa")
func deshacer() -> void:
	if hist.size() and fin <= 0: est = hist.pop_back(); _ver(); son.toca("paso")
func actualizar(dt: float) -> void:
	if not activo: return
	t += dt
	for i in vis.size():
		var o := Vector2(est.objs[i - 1].p if i else est.buzo); var q := dt * (13.0 if i else 9.5)
		if absf(o.x - vis[i].x) > .001: vis[i].x = move_toward(vis[i].x, o.x, q)
		else: vis[i].y = move_toward(vis[i].y, o.y, q)
	for c in chis: c.p += c.v * dt; c.t -= dt
	chis = chis.filter(func(c): return c.t > 0)
	if fin <= 0 and quieto() and Reglas.resuelto(n, est):
		fin = 1.3; son.toca("sala")
		for o in est.objs: for i in 16: chis.append({"p": Vector2(o.p) * TX + Vector2(8, 8), "v": Vector2.from_angle(i * .4) * (20 + (i * 17) % 40), "t": 1.0, "c": [Color("#ffd23e"), Color("#6dffb0"), Color("#ff7a62"), Color.WHITE][i % 4]})
	elif fin > 0:
		fin -= dt
		if fin <= 0:
			sala += 1
			if sala < Datos.MURAL.salas.size(): cargar()
			else: activo = false; termino.emit(); return
	queue_redraw()
func _draw() -> void:
	if n.is_empty(): return
	var r := get_window().size.y / size.y; var s := maxf(1.0, floorf(get_window().size.y / float(maxi(10, n.al) * TX))) / r
	var o := ((size / s - Vector2(n.an, n.al) * TX) * .5).floor()
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE * s)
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
	for m in n.metas: draw_texture(tx[("x" if m.t == "B" else "o") + str(est.objs.any(func(q): return q.p == m.p and q.t == m.t))], o + Vector2(m.p) * TX)
	for i in est.objs.size(): draw_texture(tx[est.objs[i].t + str(Reglas.en_meta(n, est.objs[i]))], (o + vis[i + 1] * TX).round())
	var pb: Vector2 = (o + vis[0] * TX + Vector2(0, sin(t * 3) * .6)).round()
	draw_texture_rect(tx.buzo, Rect2(pb, Vector2(TX * mira, TX)), false)
	for c in chis: draw_rect(Rect2((o + c.p).floor(), Vector2(2, 2)), c.c)
