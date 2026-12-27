class_name Hud extends Control
# Interfaz de juego dibujada a mano: así cada dedo se atiende por separado.
const TINTA := Color("#0b3440"); const ESPUMA := Color("#f3fbf6"); const CORAL := Color("#ff5a45"); const SOL := Color("#ffd23e"); const MAR := Color("#0f7f92"); const CIAN := Color("#49f2ff")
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
var rotulo := ["", "", 0.0, 1.0] # título grande: texto, renglón chico, tiempo, duración
func rotular(x: String, chico := "", seg := 3.6) -> void: rotulo = [x, chico, seg, seg]
func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	letra = FontVariation.new(); letra.base_font = ThemeDB.fallback_font; letra.variation_embolden = .55
	titulo = FontVariation.new(); titulo.base_font = ThemeDB.fallback_font; titulo.variation_embolden = 1.25
func margenes() -> Rect2:
	var w := Vector2(get_window().size); var s := DisplayServer.get_display_safe_area(); var k := size.x / maxf(1, w.x)
	var a := Vector2(18, 14); var b := size - Vector2(18, 14)
	if OS.has_feature("mobile") and s.size.x > 0: a = a.max(Vector2(s.position) * k); b = b.min(Vector2(s.end) * k)
	return Rect2(a, b - a)
func avisar(x: String, seg := 2.6) -> void: aviso = x; t_aviso = seg
func _radio_minimapa() -> float: return 54.0 if size.y < 640.0 else 62.0
func _centro_minimapa() -> Vector2:
	var r := _radio_minimapa()
	return Vector2(m.end.x - r - 12.0, m.position.y + 84.0 + r + 12.0)
func botones() -> Array:
	m = margenes(); var d := m.end
	if j.modo == "puzzle": return [{"id": "salir", "r": Rect2(d.x - 190, m.position.y + 6, 180, 64), "x": "Salir"}, {"id": "deshacer", "r": Rect2(d.x - 190, d.y - 160, 180, 68), "x": "Deshacer"}, {"id": "reiniciar", "r": Rect2(d.x - 190, d.y - 78, 180, 68), "x": "Reiniciar"}].slice(0, 1 if j.puzzle.tipo == "arcade" else 3) + ([{"id": "girar", "r": Rect2(d.x - 190, d.y - 262, 180, 84), "x": "Girar", "f": true}] if j.puzzle.tipo == "tubos" else [])
	if j.modo != "juego": return []
	var b := [
		{"id": "sube", "c": d - Vector2(62, 176), "q": 48.0},
		{"id": "baja", "c": d - Vector2(62, 62), "q": 48.0},
		{"id": "bitacora", "c": Vector2(d.x - 34, m.position.y + 34), "q": 32.0},
		{"id": "sonido", "c": Vector2(d.x - 110, m.position.y + 34), "q": 32.0},
		{"id": "mapa", "c": _centro_minimapa(), "q": _radio_minimapa(), "mini": true},
	]
	if j.est.get("herramientas", []).has("sonar"):
		b.append({"id": "sonar", "c": Vector2(d.x - 62, d.y - 284), "q": 38.0})
	if j.accion != "":
		var w := titulo.get_string_size(j.accion, 0, -1, 30).x + 60
		b.append({"id": "accion", "r": Rect2(d.x - 140 - w, d.y - 98, w, 74), "x": j.accion, "f": true})
	return b
func boton_en(p: Vector2) -> String:
	for b in botones():
		if (b.has("c") and b.c.distance_to(p) < b.q + (4.0 if b.has("mini") else 12.0)) or (b.has("r") and b.r.grow(10).has_point(p)): return b.id
	return ""
func _process(dt: float) -> void: t += dt; t_aviso -= dt; rotulo[2] -= dt; queue_redraw()
# Un círculo es una sola textura teñida: draw_circle crea un polígono nuevo por cuadro y en el teléfono eso cuesta más que todo el mar.
static var _tex_disco: ImageTexture
static func _hacer_disco() -> ImageTexture:
	var n := 128; var im := Image.create(n, n, false, Image.FORMAT_RGBA8)
	for y in n: for x in n: im.set_pixel(x, y, Color(1, 1, 1, clampf(n * .5 - 1.0 - Vector2(x + .5 - n * .5, y + .5 - n * .5).length(), 0, 1)))
	im.generate_mipmaps(); return ImageTexture.create_from_image(im)
func _disco(p: Vector2, r: float, c: Color, _lleno := true, _ancho := -1.0, _suave := true) -> void:
	if _tex_disco == null: _tex_disco = _hacer_disco()
	var q := r * 64.0 / 62.5; draw_texture_rect(_tex_disco, Rect2(p - Vector2(q, q), Vector2(q, q) * 2), false, c)
func _caja(r: Rect2, c: Color, q := 18) -> void:
	var s := StyleBoxFlat.new(); s.bg_color = c; s.set_corner_radius_all(q); s.corner_detail = 10; draw_style_box(s, r)
func _txt(p: Vector2, x: String, n: int, c := ESPUMA, f: Font = null, ancho := -1.0, al := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	f = f if f else letra
	if c != TINTA and c != Color.WHITE:
		draw_string_outline(f, p, x, al, ancho, n, 7, Color(TINTA, .62))
	draw_string(f, p, x, al, ancho, n, c)

func _txtc(y: float, x: String, n: int, c: Color, f: Font, al: float) -> void:
	draw_string_outline(f, Vector2(0, y), x, HORIZONTAL_ALIGNMENT_CENTER, size.x, n, 11, Color(TINTA, .6 * al)); draw_string(f, Vector2(0, y), x, HORIZONTAL_ALIGNMENT_CENTER, size.x, n, c)

func _estado_profundidad() -> Array:
	var em: String = j.estado_mov
	if em == "barco": return ["En barco", Color("#ffe98a")]
	if em == "tierra": return ["En tierra", Color("#b8f5c8")]
	if j.pos.y >= -.35 or em == "superficie": return ["Superficie", Color("#b5f2ff")]
	var h := maxi(1, roundi(-j.pos.y))
	return ["%d m" % h, Color("#ffb3a6") if h >= j.val("traje") - 1 else ESPUMA]

func _draw() -> void:
	var bs := botones()
	if j.modo == "puzzle":
		var iz := m.position; var an := maxf(170.0, (j.puzzle.marco[0].x - 16.0) * j.puzzle.marco[1] - iz.x - 16.0)
		var z: Dictionary = j.puzzle.reto; var k := mini(j.puzzle.sala, z.salas.size() - 1)
		draw_multiline_string(titulo, iz + Vector2(4, 40), z.nombre, 0, an, 30, -1, ESPUMA)
		draw_multiline_string(letra, iz + Vector2(4, 128), ("Sala %d de %d. " % [k + 1, z.salas.size()] if z.salas.size() > 1 else "") + z.salas[k].pista, 0, an, 23, -1, ESPUMA)
		if j.puzzle.tipo == "espejos": draw_multiline_string(titulo, iz + Vector2(4, 330), "Cristales %d/%d" % [j.puzzle.prendidos, j.puzzle.n.cristales.size()], 0, an, 26, -1, SOL)
		if j.puzzle.tipo == "arcade": draw_multiline_string(titulo, iz + Vector2(4, 330), ("Puntos %d/%d" % [j.puzzle.puntos, j.puzzle.meta] if j.puzzle.meta > 0 else "Puntos %d\nRécord %d" % [j.puzzle.puntos, maxi(j.est.record, j.puzzle.puntos)]), 0, an, 26, -1, SOL)
		if j.puzzle.tipo == "corriente": draw_multiline_string(titulo, iz + Vector2(4, 330), "Notas %d/%d" % [j.puzzle.est.juntas.size(), j.puzzle.n.notas.size()], 0, an, 26, -1, SOL)
	if j.modo == "juego":
		var o := m.position + Vector2(8, 4); var e: Dictionary = j.est
		_disco(o + Vector2(20, 24), 19, Color("#c98a00"), true, -1, true); _disco(o + Vector2(20, 22), 18, SOL, true, -1, true); _disco(o + Vector2(20, 22), 11, Color("#ffe98a"), true, -1, true)
		var mon := str(int(e.monedas)); _txt(o + Vector2(48, 36), mon, 36, ESPUMA, titulo); var x := 70.0 + titulo.get_string_size(mon, 0, -1, 36).x
		var tope: float = j.val("bolsa"); _txt(o + Vector2(x, 20), "Bolsa %d/%d" % [e.carga, tope], 20); _caja(Rect2(o + Vector2(x, 28), Vector2(150, 12)), Color(TINTA, .5), 6)
		if e.carga > 0: _caja(Rect2(o + Vector2(x, 28), Vector2(maxf(12, 150 * e.carga / tope), 12)), CORAL if e.carga >= tope else SOL, 6)
		var prof := _estado_profundidad()
		_txt(o + Vector2(x + 172, 36), prof[0], 24, prof[1], titulo if j.pos.y >= -.35 else letra)
		draw_multiline_string_outline(letra, o + Vector2(2, 78), j.meta_txt, 0, 520, 24, 2, 7, Color(TINTA, .62)); draw_multiline_string(letra, o + Vector2(2, 78), j.meta_txt, 0, 520, 24, 2, ESPUMA)
		if j.desafios.ocupado(): # cronómetro de la carrera, con la medalla que llevas
			var ca := Vector2(size.x * .5, 62); var r: float = j.desafios.reloj; var q: Dictionary = j.desafios.act; var me := 3 if r <= q.t[3] else 2 if r <= q.t[2] else 1; var falta: float = clampf(1.0 - r / q.t[me], 0, 1)
			_caja(Rect2(ca - Vector2(118, 40), Vector2(236, 80)), Color(TINTA, .62), 24); _txt(ca + Vector2(-104, 14), "%.1f" % r, 42, ESPUMA, titulo, 130, HORIZONTAL_ALIGNMENT_CENTER)
			_disco(ca + Vector2(72, 0), 25, Desafios.COLOR[me], true, -1, true); draw_arc(ca + Vector2(72, 0), 30, -PI * .5, -PI * .5 + TAU * falta, 40, ESPUMA, 5, true); _txt(ca + Vector2(47, 9), "%d/%d" % [j.desafios.i_aro - 1, q.pts.size() - 1], 21, TINTA, titulo, 50, HORIZONTAL_ALIGNMENT_CENTER)
		if j.alerta > .02: # te están viendo
			var ca := Vector2(size.x * .5, 58); draw_arc(ca, 34, 0, TAU, 40, Color(TINTA, .6), 10, true); draw_arc(ca, 34, -PI * .5, -PI * .5 + TAU * j.alerta, 40, CORAL, 9, true); _disco(ca, 13, CORAL.lerp(Color.WHITE, .4 + .4 * sin(t * 12)), true, -1, true); draw_rect(Rect2(Vector2.ZERO, size), Color(CORAL, .28 * j.alerta))
		if not j.uso.is_empty():
			var cu := size * Vector2(.5, .74); var fr: float = clampf(j.uso.t / j.uso.dur, 0, 1); _disco(cu, 38, Color(TINTA, .5), true, -1, true); draw_arc(cu, 38, -PI * .5, -PI * .5 + TAU * fr, 40, SOL, 9, true)
		for q in marcas:
			if q.get("sos", false):
				var pulso := .5 + .5 * sin(t * 6.5)
				draw_arc(q.p, 24.0 + pulso * 9.0, 0, TAU, 32, Color(SOL, .75 - pulso * .45), 3.2, true)
				_disco(q.p, 24, Color.WHITE, true, -1, true)
				_disco(q.p, 21.5, CORAL, true, -1, true)
				_txt(q.p + Vector2(-22, 6), "SOS", 17, Color.WHITE, titulo, 44, HORIZONTAL_ALIGNMENT_CENTER)
				if q.d != "": _txt(q.p + Vector2(-50, 44), q.d, 19, ESPUMA, letra, 100, HORIZONTAL_ALIGNMENT_CENTER)
			elif q.get("sonar", false):
				_disco(q.p, 16, Color(TINTA, .65), true, -1, true)
				draw_arc(q.p, 17, 0, TAU, 24, CIAN, 2.8, true)
				_txt(q.p + Vector2(-16, 7), q.x, 20, CIAN, titulo, 32, HORIZONTAL_ALIGNMENT_CENTER)
				if q.d != "": _txt(q.p + Vector2(-46, 36), q.d, 17, ESPUMA, letra, 92, HORIZONTAL_ALIGNMENT_CENTER)
			else:
				_disco(q.p, 21, q.c, true, -1, true); _txt(q.p + Vector2(-20, 9), q.x, 25, Color.WHITE if q.c == CORAL else TINTA, titulo, 40, HORIZONTAL_ALIGNMENT_CENTER)
				if q.d != "": _txt(q.p + Vector2(-50, 42), q.d, 19, ESPUMA, letra, 100, HORIZONTAL_ALIGNMENT_CENTER)
		var c: Vector2 = j.pal_o if j.pal_id >= 0 else Vector2(m.position.x + 122, m.end.y - 122); var al := 1.0 if j.pal_id >= 0 else (.55 + .3 * sin(t * 4) if guia else .35)
		_disco(c, 78, Color(TINTA, .22 * al), true, -1, true); draw_arc(c, 78, 0, TAU, 48, Color(ESPUMA, .55 * al), 4, true); _disco(c + j.pal_v * 60, 34, Color(ESPUMA, .85 * al), true, -1, true)
	for b in bs:
		var on: bool = pres.has(b.id)
		if b.has("mini"):
			_dibujar_minimapa(b.c, b.q, on)
		elif b.has("c"):
			var activo_sonar: bool = b.id == "sonar" and j.t_sonar > 0.0
			_disco(b.c, b.q, Color(MAR if (on or activo_sonar) else TINTA, .88 if (on or activo_sonar) else .52), true, -1, true)
			if activo_sonar:
				var frac := clampf(j.t_sonar / 14.0, 0.0, 1.0)
				draw_arc(b.c, b.q + 3.0, -PI * .5, -PI * .5 + TAU * frac, 32, CIAN, 4.0, true)
			_icono(b.id, b.c)
		else:
			var f: bool = b.has("f"); var r: Rect2 = b.r
			if on: r.position.y += 4
			else: _caja(Rect2(r.position + Vector2(0, 6), r.size), Color("#b9301f") if f else Color("#5b2c30"), 20 if f else 0)
			_caja(r, CORAL if f else ESPUMA, 20 if f else 0); _txt(r.position + Vector2(0, r.size.y * .5 + 10), b.x, 30 if f else 26, Color.WHITE if f else TINTA, titulo, r.size.x, HORIZONTAL_ALIGNMENT_CENTER)
	if rotulo[2] > 0 and j.modo in ["juego", "charla"]:
		var ar := clampf(minf(rotulo[2] * 1.6, (rotulo[3] - rotulo[2]) * 2.5), 0, 1); var cy := size.y * .32
		_txtc(cy, rotulo[1], 25, Color(SOL, ar), letra, ar); _txtc(cy + 52, rotulo[0], 50, Color(ESPUMA, ar), titulo, ar)
	if t_aviso > 0 and j.modo != "titulo" and (j.ficha == null or not j.ficha.visible):
		var al := clampf(t_aviso * 4, 0, 1); var w := minf(size.x * .5, letra.get_string_size(aviso, 0, -1, 25).x + 8); var z := letra.get_multiline_string_size(aviso, 0, w, 25)
		var r := Rect2(Vector2(size.x * .5 - w * .5 - 24, 116), z + Vector2(48, 28)); _caja(r, Color(ESPUMA, .95 * al), 18); draw_multiline_string(letra, r.position + Vector2(24, 14 + letra.get_ascent(25)), aviso, HORIZONTAL_ALIGNMENT_CENTER, w, 25, -1, Color(TINTA, al))

func _dibujar_minimapa(c: Vector2, R: float, on: bool) -> void:
	var sonar_on: bool = j.t_sonar > 0.0
	var rango := 82.0 if sonar_on else 52.0
	var esc := (R - 5.0) / rango
	var p_jug := Vector2(j.pos.x, j.pos.z)
	var a_mini := func(w2: Vector2) -> Vector2:
		var d := Vector2(-(w2.x - p_jug.x), -(w2.y - p_jug.y)) * esc
		return c + d
	# Fondo radar oceánico
	_disco(c, R + 2.5, Color(TINTA, .75), true, -1, true)
	_disco(c, R, Color("#114b5e", .88) if not on else Color("#186a82", .92), true, -1, true)
	draw_arc(c, R * .52, 0, TAU, 32, Color(ESPUMA, .16), 1.4, true)
	# Terreno clave: Isla Coralina y Hoya Azul (sin salir del marco circular)
	for o in Datos.ISLAS:
		var pi: Vector2 = a_mini.call(o.p)
		var ri := clampf((14.0 if o.tipo == "loma" else o.r * .52) * esc, 6.0, 30.0)
		if pi.distance_to(c) + ri < R - 1.5:
			_disco(pi, ri, Color("#e8cf86", .85), true, -1, true)
			_disco(pi, ri * .6, Color("#6b625d" if o.tipo == "volcan" else "#57c9c0" if o.tipo == "atolon" else "#4cb664", .9), true, -1, true)
	var ph: Vector2 = a_mini.call(Datos.HOYA)
	var rh := clampf(16.0 * esc, 7.0, 19.0)
	if ph.distance_to(c) + rh < R - 1.5:
		_disco(ph, rh, Color("#0c285e", .72), true, -1, true)
		draw_arc(ph, rh, 0, TAU, 24, Color("#56b8ff", .5), 1.5, true)
	# Barrido animado del sonar
	if sonar_on:
		var rr := fmod(t * .9, 1.0) * (R - 3.0)
		draw_arc(c, rr, 0, TAU, 32, Color(CIAN, (1.0 - rr / R) * .85), 2.2, true)
	# Puntos de basura cercanos
	var r_bas := rango - 2.0
	var col_bas := Color(CIAN, .92) if sonar_on else Color("#ffba42", .78)
	for q in j.mundo.basura_cerca(j.pos, r_bas):
		var d2 := Vector2(-(q.p.x - p_jug.x), -(q.p.z - p_jug.y))
		if d2.length_squared() > r_bas * r_bas: continue
		_disco(c + d2 * esc, 2.3 if sonar_on else 1.8, col_bas, true, -1, true)
	for q in j.mundo.montones: # montones, autos y camas: cuadritos coral
		if not q.vivo: continue
		var d3 := Vector2(-(q.p.x - p_jug.x), -(q.p.z - p_jug.y))
		if d3.length_squared() < r_bas * r_bas: draw_rect(Rect2(c + d3 * esc - Vector2(3, 3), Vector2(6, 6)), TINTA); draw_rect(Rect2(c + d3 * esc - Vector2(2.2, 2.2), Vector2(4.4, 4.4)), CORAL)
	# Línea de ruta o meta activa
	var wp = j.ruta_fija.p if j.ruta_fija != null else j.meta_p
	if wp != null:
		var dw := Vector2(-(wp.x - p_jug.x), -(wp.z - p_jug.y)) * esc
		var dest := c + dw.limit_length(R - 6.0)
		draw_line(c, dest, Color(SOL, .78), 2.0, true)
		_disco(dest, 3.6, SOL, true, -1, true)
	# Hitos (Barco, Isla, Mural) sujetos al borde del radar
	var hito := func(w2: Vector2, txt: String, col: Color, txt_col: Color):
		var d := Vector2(-(w2.x - p_jug.x), -(w2.y - p_jug.y)) * esc
		var pt := c + d.limit_length(R - 8.0)
		_disco(pt, 7.2, TINTA, true, -1, true)
		_disco(pt, 6.0, col, true, -1, true)
		draw_string(titulo, pt + Vector2(-6, 4.5), txt, HORIZONTAL_ALIGNMENT_CENTER, 12, 11, txt_col)
	hito.call(Vector2.ZERO, "B", Color.WHITE, TINTA)
	for o in Datos.ISLAS: # las nuevas solo se marcan de cerca o si ya las pisaste
		if o.tipo == "loma" or j.est.islas.has(o.id) or p_jug.distance_to(o.p) < 95.0: hito.call(o.p, o.letra, Color(o.color), TINTA)
	# Zonas ocultas: rombo con su letra si ya la descubriste; "?" cian mientras el sonar suena
	for d in Datos.OCULTAS:
		var pt: Vector2 = c + (Vector2(-(d.p.x - p_jug.x), -(d.p.y - p_jug.y)) * esc).limit_length(R - 8.0); var n := int(j._oculta(d.id).paso)
		if n > 0:
			var col := SOL if n >= 3 else CIAN; var rr := 7.5
			draw_colored_polygon(PackedVector2Array([pt + Vector2(0, -rr - 1.5), pt + Vector2(rr + 1.5, 0), pt + Vector2(0, rr + 1.5), pt + Vector2(-rr - 1.5, 0)]), TINTA)
			draw_colored_polygon(PackedVector2Array([pt + Vector2(0, -rr), pt + Vector2(rr, 0), pt + Vector2(0, rr), pt + Vector2(-rr, 0)]), col)
			draw_string(titulo, pt + Vector2(-6, 4.5), {"cueva_cristal": "C", "pecio_sur": "P", "santuario": "S"}.get(d.id, "?"), HORIZONTAL_ALIGNMENT_CENTER, 12, 11, TINTA)
		elif sonar_on and j._cap_actual() >= d.cap:
			_disco(pt, 5.6, Color(TINTA, .8), true, -1, true); draw_arc(pt, 6.2, 0, TAU, 16, CIAN, 1.6, true)
			draw_string(titulo, pt + Vector2(-5, 4), "?", HORIZONTAL_ALIGNMENT_CENTER, 10, 10, CIAN)
	# Puntos SOS pulsantes para animales atrapados
	var pulso := .5 + .5 * sin(t * 7.0)
	for r in j.mundo.rescates:
		if r.get("libre", false) or not j.rescate_visible(r): continue
		var rp: Vector3 = j._rescate_pos(r)
		if not sonar_on and rp.distance_to(j.pos) > 60.0: continue
		var dr := Vector2(-(rp.x - p_jug.x), -(rp.z - p_jug.y)) * esc
		var pt := c + dr.limit_length(R - 7.0)
		draw_arc(pt, 4.5 + pulso * 3.5, 0, TAU, 16, Color(SOL, .9 - pulso * .4), 1.8, true)
		_disco(pt, 3.8, CORAL, true, -1, true)
	# Flecha del jugador en el centro
	var f := Vector2(-sin(j.cam_g), -cos(j.cam_g)).normalized()
	var s := Vector2(-f.y, f.x)
	var tri := PackedVector2Array([c + f * 9.5, c - f * 5.5 + s * 6.0, c - f * 3.0, c - f * 5.5 - s * 6.0])
	draw_colored_polygon(tri, Color.WHITE)
	var tri_in := PackedVector2Array([c + f * 7.0, c - f * 4.0 + s * 4.2, c - f * 2.2, c - f * 4.0 - s * 4.2])
	draw_colored_polygon(tri_in, CORAL)
	# Marco exterior y etiqueta sutil
	draw_arc(c, R, 0, TAU, 48, CIAN if sonar_on else Color(ESPUMA, .78), 2.8, true)
	_txt(c + Vector2(-28, R + 15), "MAPA", 13, ESPUMA, titulo, 56, HORIZONTAL_ALIGNMENT_CENTER)

func _icono(id: String, c: Vector2) -> void:
	var l := func(p: Array): draw_polyline(PackedVector2Array(p.map(func(q): return c + q)), ESPUMA, 6, true)
	match id:
		"sube": l.call([Vector2(-17, 8), Vector2(0, -9), Vector2(17, 8)])
		"baja": l.call([Vector2(-17, -8), Vector2(0, 9), Vector2(17, -8)])
		"bitacora": for s in [-1, 1]: draw_polyline(PackedVector2Array([c + Vector2(0, -9), c + Vector2(s * 15, -13), c + Vector2(s * 15, 9), c + Vector2(0, 13), c + Vector2(0, -9)]), ESPUMA, 3.5, true)
		"sonar":
			_disco(c, 4.5, CIAN if j.t_sonar > 0.0 else ESPUMA, true, -1, true)
			draw_arc(c, 12.0, 0, TAU, 24, CIAN if j.t_sonar > 0.0 else ESPUMA, 3.0, true)
			draw_arc(c, 21.0, -1.1, 1.1, 16, CIAN if j.t_sonar > 0.0 else ESPUMA, 3.0, true)
			draw_arc(c, 21.0, PI - 1.1, PI + 1.1, 16, CIAN if j.t_sonar > 0.0 else ESPUMA, 3.0, true)
		"sonido":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-14, -5), c + Vector2(-7, -5), c + Vector2(1, -12), c + Vector2(1, 12), c + Vector2(-7, 5), c + Vector2(-14, 5)]), ESPUMA)
			if j.est.mudo: draw_line(c + Vector2(6, -6), c + Vector2(16, 6), ESPUMA, 3.5, true); draw_line(c + Vector2(16, -6), c + Vector2(6, 6), ESPUMA, 3.5, true)
			else: draw_arc(c, 9, -.8, .8, 10, ESPUMA, 3.5, true); draw_arc(c, 16, -.8, .8, 12, ESPUMA, 3.5, true)
