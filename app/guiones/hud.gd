class_name Hud extends Control
# Interfaz de juego dibujada a mano: así cada dedo se atiende por separado.
const TINTA := Color("#0b3440"); const ESPUMA := Color("#f3fbf6"); const CORAL := Color("#ff5a45"); const SOL := Color("#ffd23e"); const MAR := Color("#0f7f92")
var j: Node
var letra: Font
var titulo: FontVariation
var pres := {}
var marcas: Array = []
var aviso := ""
var t_aviso := 0.0
var m := Rect2()
var guia := false
var t := 0.0
func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	letra = FontVariation.new(); letra.base_font = ThemeDB.fallback_font; letra.variation_embolden = .55
	titulo = FontVariation.new(); titulo.base_font = ThemeDB.fallback_font; titulo.variation_embolden = 1.25
func margenes() -> Rect2:
	var w := Vector2(get_window().size); var s := DisplayServer.get_display_safe_area(); var k := size.x / maxf(1, w.x)
	var a := Vector2(18, 14); var b := size - Vector2(18, 14)
	if OS.has_feature("mobile") and s.size.x > 0: a = a.max(Vector2(s.position) * k); b = b.min(Vector2(s.end) * k)
	return Rect2(a, b - a)
func avisar(x: String, seg := 2.6) -> void: aviso = x; t_aviso = seg
func botones() -> Array:
	m = margenes(); var d := m.end
	if j.modo == "puzzle": return [{"id": "salir", "r": Rect2(d.x - 190, m.position.y + 6, 180, 64), "x": "Salir"}, {"id": "deshacer", "r": Rect2(d.x - 190, d.y - 160, 180, 68), "x": "Deshacer"}, {"id": "reiniciar", "r": Rect2(d.x - 190, d.y - 78, 180, 68), "x": "Reiniciar"}]
	if j.modo != "juego": return []
	var b := [{"id": "sube", "c": d - Vector2(62, 176), "q": 48.0}, {"id": "baja", "c": d - Vector2(62, 62), "q": 48.0}, {"id": "bitacora", "c": Vector2(d.x - 34, m.position.y + 34), "q": 32.0}, {"id": "sonido", "c": Vector2(d.x - 110, m.position.y + 34), "q": 32.0}]
	if j.accion != "":
		var w := titulo.get_string_size(j.accion, 0, -1, 30).x + 60; b.append({"id": "accion", "r": Rect2(d.x - 140 - w, d.y - 98, w, 74), "x": j.accion, "f": true})
	return b
func boton_en(p: Vector2) -> String:
	for b in botones():
		if (b.has("c") and b.c.distance_to(p) < b.q + 12) or (b.has("r") and b.r.grow(10).has_point(p)): return b.id
	return ""
func _process(dt: float) -> void: t += dt; t_aviso -= dt; queue_redraw()
func _caja(r: Rect2, c: Color, q := 18) -> void:
	var s := StyleBoxFlat.new(); s.bg_color = c; s.set_corner_radius_all(q); s.corner_detail = 10; draw_style_box(s, r)
func _txt(p: Vector2, x: String, n: int, c := ESPUMA, f: Font = null, ancho := -1.0, al := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	f = f if f else letra
	if c == ESPUMA: draw_string_outline(f, p, x, al, ancho, n, 7, Color(TINTA, .55))
	draw_string(f, p, x, al, ancho, n, c)
func _draw() -> void:
	var bs := botones()
	if j.modo == "puzzle":
		var iz := m.position; var an := maxf(170.0, size.x * .5 - 340.0)
		draw_multiline_string(titulo, iz + Vector2(4, 40), Datos.MURAL.nombre, 0, an, 30, -1, ESPUMA)
		draw_multiline_string(letra, iz + Vector2(4, 128), "Sala %d de %d. %s" % [mini(j.puzzle.sala, 1) + 1, 2, Datos.MURAL.salas[mini(j.puzzle.sala, 1)].pista], 0, an, 23, -1, ESPUMA)
	if j.modo == "juego":
		var o := m.position + Vector2(8, 4); var e: Dictionary = j.est
		draw_circle(o + Vector2(20, 24), 19, Color("#c98a00"), true, -1, true); draw_circle(o + Vector2(20, 22), 18, SOL, true, -1, true); draw_circle(o + Vector2(20, 22), 11, Color("#ffe98a"), true, -1, true)
		var mon := str(int(e.monedas)); _txt(o + Vector2(48, 36), mon, 36, ESPUMA, titulo); var x := 70.0 + titulo.get_string_size(mon, 0, -1, 36).x
		var tope: float = j.val("bolsa"); _txt(o + Vector2(x, 20), "Bolsa %d/%d" % [e.carga, tope], 20); _caja(Rect2(o + Vector2(x, 28), Vector2(150, 12)), Color(TINTA, .5), 6)
		if e.carga > 0: _caja(Rect2(o + Vector2(x, 28), Vector2(maxf(12, 150 * e.carga / tope), 12)), CORAL if e.carga >= tope else SOL, 6)
		var h := roundi(-j.pos.y); _txt(o + Vector2(x + 172, 36), "%d m" % h, 24, Color("#ffb3a6") if h >= j.val("traje") - 1 else ESPUMA); _txt(o + Vector2(2, 78), j.meta_txt, 24)
		for q in marcas:
			draw_circle(q.p, 21, q.c, true, -1, true); _txt(q.p + Vector2(-20, 9), q.x, 25, Color.WHITE if q.c == CORAL else TINTA, titulo, 40, HORIZONTAL_ALIGNMENT_CENTER)
			if q.d != "": _txt(q.p + Vector2(-50, 42), q.d, 19, ESPUMA, letra, 100, HORIZONTAL_ALIGNMENT_CENTER)
		var c: Vector2 = j.pal_o if j.pal_id >= 0 else Vector2(m.position.x + 122, m.end.y - 122); var al := 1.0 if j.pal_id >= 0 else (.55 + .3 * sin(t * 4) if guia else .35)
		draw_circle(c, 78, Color(TINTA, .22 * al), true, -1, true); draw_arc(c, 78, 0, TAU, 48, Color(ESPUMA, .55 * al), 4, true); draw_circle(c + j.pal_v * 60, 34, Color(ESPUMA, .85 * al), true, -1, true)
	for b in bs:
		var on: bool = pres.has(b.id)
		if b.has("c"): draw_circle(b.c, b.q, Color(MAR if on else TINTA, .85 if on else .5), true, -1, true); _icono(b.id, b.c)
		else:
			var f: bool = b.has("f"); var r: Rect2 = b.r
			if on: r.position.y += 4
			else: _caja(Rect2(r.position + Vector2(0, 6), r.size), Color("#b9301f") if f else Color("#5b2c30"), 20 if f else 0)
			_caja(r, CORAL if f else ESPUMA, 20 if f else 0); _txt(r.position + Vector2(0, r.size.y * .5 + 10), b.x, 30 if f else 26, Color.WHITE if f else TINTA, titulo, r.size.x, HORIZONTAL_ALIGNMENT_CENTER)
	if t_aviso > 0 and j.modo != "titulo":
		var al := clampf(t_aviso * 4, 0, 1); var w := minf(size.x * .5, letra.get_string_size(aviso, 0, -1, 25).x + 8); var z := letra.get_multiline_string_size(aviso, 0, w, 25)
		var r := Rect2(Vector2(size.x * .5 - w * .5 - 24, 104), z + Vector2(48, 28)); _caja(r, Color(ESPUMA, .95 * al), 18); draw_multiline_string(letra, r.position + Vector2(24, 14 + letra.get_ascent(25)), aviso, HORIZONTAL_ALIGNMENT_CENTER, w, 25, -1, Color(TINTA, al))
func _icono(id: String, c: Vector2) -> void:
	var l := func(p: Array): draw_polyline(PackedVector2Array(p.map(func(q): return c + q)), ESPUMA, 6, true)
	match id:
		"sube": l.call([Vector2(-17, 8), Vector2(0, -9), Vector2(17, 8)])
		"baja": l.call([Vector2(-17, -8), Vector2(0, 9), Vector2(17, -8)])
		"bitacora": for s in [-1, 1]: draw_polyline(PackedVector2Array([c + Vector2(0, -9), c + Vector2(s * 15, -13), c + Vector2(s * 15, 9), c + Vector2(0, 13), c + Vector2(0, -9)]), ESPUMA, 3.5, true)
		"sonido":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-14, -5), c + Vector2(-7, -5), c + Vector2(1, -12), c + Vector2(1, 12), c + Vector2(-7, 5), c + Vector2(-14, 5)]), ESPUMA)
			if j.est.mudo: draw_line(c + Vector2(6, -6), c + Vector2(16, 6), ESPUMA, 3.5, true); draw_line(c + Vector2(16, -6), c + Vector2(6, 6), ESPUMA, 3.5, true)
			else: draw_arc(c, 9, -.8, .8, 10, ESPUMA, 3.5, true); draw_arc(c, 16, -.8, .8, 12, ESPUMA, 3.5, true)
