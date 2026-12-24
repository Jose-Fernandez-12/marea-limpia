class_name Mundo extends Node3D
# El arrecife: relieve, jardines de coral, basura, criaturas y construcciones.
const MAPA := 48
var ruido := FastNoiseLite.new()
var azar := RandomNumberGenerator.new()
var tex_vida: ImageTexture
var vida := PackedFloat32Array()
var meta_vida := PackedFloat32Array()
var peso_total := PackedFloat32Array()
var peso_limpio := PackedFloat32Array()
var animando := 0.0
var basura: Array = []
var criaturas: Array = []
var choques: Array = [] # [centro, radio]
var cardumen: Array = []
var caustica: Texture2D
var mural: Node3D
var mural_pos: Vector3
var mural_frente: Vector3
var barco: Node3D
var pato_pos: Vector3
var domo: MeshInstance3D
var superficie: MeshInstance3D
var rayos: Array = []
var t := 0.0
var _mallas := {}

func altura(x: float, z: float) -> float:
	var r := sqrt(x * x + z * z)
	var h := -15.5 + ruido.get_noise_2d(x, z) * 5.5 + ruido.get_noise_2d(x * 3.7 + 90, z * 3.7) * 1.1
	h -= 26.0 * smoothstep(32.0, 11.0, Vector2(x, z).distance_to(Datos.HOYA))
	return h + 12.5 * smoothstep(86.0, 120.0, r)
func normal(x: float, z: float) -> Vector3:
	return Vector3(altura(x - .6, z) - altura(x + .6, z), 1.2, altura(x, z - .6) - altura(x, z + .6)).normalized()
func suelo(x: float, z: float, dy := 0.0) -> Vector3: return Vector3(x, altura(x, z) + dy, z)

func _init() -> void:
	ruido.seed = 7
	ruido.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	ruido.frequency = 0.017
	ruido.fractal_octaves = 2
	azar.seed = 2024

# ---------- Modelos de Blender ----------
func malla(n: String) -> Array: # [malla, material con agua]
	if not _mallas.has(n):
		var e: Node = load("res://modelos/%s.glb" % n).instantiate()
		var m: MeshInstance3D = e.find_children("*", "MeshInstance3D", true, false)[0]
		_mallas[n] = [m.mesh, material(m)]
		e.free()
	return _mallas[n]
func material(m: MeshInstance3D, relieve := false) -> ShaderMaterial:
	var o: BaseMaterial3D = m.mesh.surface_get_material(0)
	var s := ShaderMaterial.new()
	s.shader = load("res://shaders/cuerpo_relieve.gdshader" if relieve else "res://shaders/cuerpo.gdshader")
	s.set_shader_parameter("albedo", o.albedo_texture)
	s.set_shader_parameter("caustica", caustica)
	s.set_shader_parameter("vida", tex_vida)
	s.set_shader_parameter("rugoso", o.roughness)
	if relieve: s.set_shader_parameter("relieve", o.normal_texture)
	return s
func variante(n: String, p: Dictionary) -> ShaderMaterial:
	var s: ShaderMaterial = malla(n)[1].duplicate()
	for k in p: s.set_shader_parameter(k, p[k])
	return s
func pieza(n: String, pos: Vector3, giro := 0.0, esc := 1.0, mat: Material = null) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = malla(n)[0]
	m.material_override = mat if mat else malla(n)[1]
	m.position = pos
	m.rotation.y = giro
	m.scale = Vector3.ONE * esc
	add_child(m)
	return m
func personaje(n: String) -> Node3D: # con esqueleto y animaciones
	var e: Node3D = load("res://modelos/%s.glb" % n).instantiate()
	for m in e.find_children("*", "MeshInstance3D", true, false):
		var s := material(m, true)
		s.set_shader_parameter("usa_vida", 0.0)
		m.material_override = s
		m.extra_cull_margin = 2.0
	var a: AnimationPlayer = e.find_children("*", "AnimationPlayer", true, false)[0]
	for k in a.get_animation_list(): a.get_animation(k).loop_mode = Animation.LOOP_LINEAR
	return e
func grupo(n: String, tr: Array, mat: Material = null, lejos := 80.0) -> void:
	if tr.is_empty(): return
	var c := Vector3.ZERO
	for q in tr: c += q.origin
	c /= tr.size()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = malla(n)[0]
	mm.instance_count = tr.size()
	for i in tr.size(): mm.set_instance_transform(i, Transform3D(tr[i].basis, tr[i].origin - c))
	var m := MultiMeshInstance3D.new()
	m.multimesh = mm
	m.material_override = mat if mat else malla(n)[1]
	m.position = c
	m.visibility_range_end = lejos if lejos > 0 else 0.0
	m.extra_cull_margin = 3.0
	add_child(m)

func construir() -> void:
	caustica = load("res://texturas/caustica.png")
	vida.resize(MAPA * MAPA); meta_vida.resize(MAPA * MAPA); peso_total.resize(MAPA * MAPA); peso_limpio.resize(MAPA * MAPA)
	tex_vida = ImageTexture.create_from_image(Image.create_empty(MAPA, MAPA, false, Image.FORMAT_L8))
	_relieve(); _agua(); _construcciones(); _jardines(); _basura(); _criaturas()

func _relieve() -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/arena.gdshader")
	for k in {"arena": 1, "caustica": 1}: mat.set_shader_parameter(k, load("res://texturas/%s.png" % k))
	mat.set_shader_parameter("relieve", load("res://texturas/arena_normal.png"))
	mat.set_shader_parameter("vida", tex_vida)
	var paso := 1.625
	var n := 32
	for cj in 5:
		for ci in 5:
			var v := PackedVector3Array(); var no := PackedVector3Array(); var ix := PackedInt32Array()
			for j in n + 1:
				for i in n + 1:
					var x := -130.0 + (ci * n + i) * paso; var z := -130.0 + (cj * n + j) * paso
					v.append(suelo(x, z)); no.append(normal(x, z))
			for j in n:
				for i in n:
					var a := j * (n + 1) + i; var b := a + n + 1
					ix.append_array([a, a + 1, b, a + 1, b + 1, b])
			var ar := []; ar.resize(Mesh.ARRAY_MAX)
			ar[Mesh.ARRAY_VERTEX] = v; ar[Mesh.ARRAY_NORMAL] = no; ar[Mesh.ARRAY_INDEX] = ix
			var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar)
			var o := MeshInstance3D.new(); o.mesh = m; o.material_override = mat; add_child(o)

func mat_agua(tipo: int, p := {}) -> ShaderMaterial:
	var s := ShaderMaterial.new(); s.shader = load("res://shaders/agua.gdshader"); s.set_shader_parameter("tipo", tipo); s.set_shader_parameter("caustica", caustica)
	for k in p: s.set_shader_parameter(k, p[k])
	return s
func _agua() -> void:
	domo = MeshInstance3D.new()
	var e := SphereMesh.new(); e.radius = 200; e.height = 400; e.radial_segments = 24; e.rings = 16
	domo.mesh = e; domo.material_override = mat_agua(0); domo.material_override.render_priority = -100; domo.extra_cull_margin = 1000; add_child(domo)
	superficie = MeshInstance3D.new()
	var p := PlaneMesh.new(); p.size = Vector2(320, 320)
	superficie.mesh = p; superficie.material_override = mat_agua(1); superficie.material_override.render_priority = -50; add_child(superficie)
	for i in 8:
		var q := QuadMesh.new(); q.size = Vector2(3.5 + i % 3 * 2.5, 40)
		var m := MeshInstance3D.new(); m.mesh = q; m.material_override = mat_agua(2, {"fase": i * 1.7}); m.set_meta("a", i * 2.4); m.set_meta("d", 11.0 + i % 4 * 7.0); add_child(m); rayos.append(m)
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
	var qp := QuadMesh.new(); qp.size = Vector2(.075, .075); mm.mesh = qp; mm.instance_count = 170
	for i in 170: mm.set_instance_transform(i, Transform3D(Basis(), Vector3(azar.randf(), azar.randf(), azar.randf()) * 34.0))
	var pl := MultiMeshInstance3D.new(); pl.multimesh = mm; pl.material_override = mat_agua(3); pl.custom_aabb = AABB(Vector3.ONE * -500, Vector3.ONE * 1000); add_child(pl)

func _construcciones() -> void:
	var limpio := {"usa_vida": 0.0}
	barco = Node3D.new(); add_child(barco)
	var b := pieza("barco", Vector3(0, .35, 0), 0, 1.25, variante("barco", limpio)); b.reparent(barco)
	choques.append([Vector3(0, -6.2, 0), 2.8])
	var c := pieza("canasta", Vector3(0, -5.6, 0), 0, 1.0, variante("canasta", limpio)); c.reparent(barco)
	var mp: Vector2 = Datos.MURAL.pos
	mural = Node3D.new(); mural.position = suelo(mp.x, mp.y, .1); mural.rotation.y = Datos.MURAL.giro; add_child(mural)
	var f := pieza("marco", Vector3.ZERO, 0, 1.0, variante("marco", limpio)); f.reparent(mural, false)
	var im := Image.create_empty(14, 15, false, Image.FORMAT_RGBA8)
	var dib := ["bbbbbbbbbbbbbb", "bbbwbbbbbbwbbb", "bbbbbbbbbbbbbb", "bbbbboooobbbbb", "bbboowwooowbbo", "bboowwwooowboo", "bokoowwooowooo", "boooowwooowooo", "bboowwwooowboo", "bbboowwooowbbo", "bbbbboooobbbbb", "bgbbbbbbbbbrbb", "bgbgbbbrbbrrrb", "ggbgbbrrrbbrbb", "yyyyyyyyyyyyyy"]
	var col := {"b": Color("#17606b"), "w": Color("#f4fffb"), "o": Color("#ff7a1f"), "k": Color("#101a20"), "g": Color("#59d99a"), "r": Color("#ff5f7d"), "y": Color("#ffd98a")}
	for y in 15:
		for x in 14: im.set_pixel(x, y, col[dib[y][x]])
	var q := QuadMesh.new(); q.size = Vector2(4.75, 5.1)
	var cu := MeshInstance3D.new(); cu.mesh = q; cu.material_override = mat_agua(4, {"dibujo": ImageTexture.create_from_image(im)}); cu.position = Vector3(0, 3.35, .02); mural.add_child(cu)
	mural_frente = Vector3(sin(Datos.MURAL.giro), 0, cos(Datos.MURAL.giro))
	mural_pos = mural.position + mural_frente * 2.6 + Vector3(0, 3.2, 0)
	for k in [-2.4, 0, 2.4]: choques.append([mural.position + mural.basis.x * k + Vector3(0, 3, 0) - mural_frente * 1.3, 2.0])
	var pp := suelo(Datos.PATO.x, Datos.PATO.y, -.25)
	pieza("pato", pp, 2.3, 1.0, variante("pato", limpio)); pato_pos = pp + Vector3(0, 2.4, 0); choques.append([pp + Vector3(0, 2, 0), 2.2])

func _libre(x: float, z: float, m := 0.0) -> bool:
	return Vector2(x, z).distance_to(Datos.MURAL.pos) > 8.0 + m and Vector2(x, z).distance_to(Datos.PATO) > 5.0 + m and Vector2(x, z).length() > 6.0 + m
func _tr(x: float, z: float, a: float, b: float, hunde := .12, inclina := .16) -> Transform3D:
	var e := azar.randf_range(a, b); var n := normal(x, z).lerp(Vector3.UP, .6).normalized()
	var ba := Basis(Quaternion(Vector3.UP, n)) * Basis.from_euler(Vector3(azar.randf_range(-inclina, inclina), azar.randf() * TAU, azar.randf_range(-inclina, inclina)))
	return Transform3D(ba.scaled(Vector3.ONE * e), suelo(x, z, -hunde * e))
func _jardines() -> void:
	var sp := variante("pasto", {"vaiven": .16}); var sk := variante("alga", {"vaiven": .07})
	var tonos := {}
	for k in ["coral_rama", "coral_cerebro", "coral_abanico", "coral_tubos", "anemona"]:
		tonos[k] = []; var vv: float = {"coral_abanico": .03, "anemona": .07}.get(k, 0.0)
		for h in [0.0, .55, -.6, 1.3]: tonos[k].append(variante(k, {"vaiven": vv, "tono": h}))
		tonos[k].append(variante(k, {"vaiven": vv, "tono": -1.5, "brillo": .75, "usa_vida": .35})) # los de la hoya brillan
	var h0: Vector2 = Datos.HOYA
	var c: Array = [Vector2(9, -14), Vector2(-14, 12), Vector2(14, 27), Vector2(-9, -19), h0 + Vector2(-9, 6), h0 + Vector2(9, 5), h0 + Vector2(1, -10)]
	for i in 1400:
		if c.size() >= 36: break
		var r := sqrt(azar.randf()) * 94.0; var a := azar.randf() * TAU; var q := Vector2(cos(a), sin(a)) * r
		if _libre(q.x, q.y, 5.0) and c.all(func(o): return o.distance_to(q) > 12.5): c.append(q)
	for g in c:
		var hondo: bool = altura(g.x, g.y) < -24.0
		var l := {"roca_a": [], "roca_b": [], "coral_rama": [], "coral_cerebro": [], "coral_abanico": [], "coral_tubos": [], "anemona": [], "pasto": [], "alga": []}
		for i in azar.randi_range(2, 4):
			var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * azar.randf() * 3.4; var e := azar.randf_range(1.5, 3.6)
			if not _libre(p.x, p.y): continue
			l["roca_a" if i % 2 else "roca_b"].append(_tr(p.x, p.y, e, e, .22)); choques.append([suelo(p.x, p.y, e * .15), e * .82])
		var tipos: Array = ["coral_rama", "coral_cerebro", "coral_abanico", "coral_tubos", "coral_rama", "coral_abanico"]; tipos.shuffle()
		for i in azar.randi_range(11, 17):
			var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (1.6 + azar.randf() * 5.2)
			if _libre(p.x, p.y): l[tipos[i % 4]].append(_tr(p.x, p.y, .75, 1.9))
		if azar.randf() < .55: l.anemona.append(_tr(g.x + 4.5, g.y + 1, .8, 1.3))
		for i in 14:
			var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (2.5 + azar.randf() * 7.0)
			if _libre(p.x, p.y): l.pasto.append(_tr(p.x, p.y, .7, 1.6))
		if hondo or azar.randf() < .4:
			for i in 9:
				var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (3.0 + azar.randf() * 5.0)
				if _libre(p.x, p.y): l.alga.append(_tr(p.x, p.y, 1.0, 1.9, .05, .05))
		for k in l:
			var mat = sp if k == "pasto" else sk if k == "alga" else tonos[k][4 if hondo else azar.randi() % 4] if tonos.has(k) else null
			grupo(k, l[k], mat, 60.0 if k == "pasto" else 88.0)
	# Piezas sueltas para que la arena no se sienta vacía.
	var suelto := {}
	for i in 420:
		var a := azar.randf() * TAU; var r := 9.0 + sqrt(azar.randf()) * 86.0; var x := cos(a) * r; var z := sin(a) * r
		if not _libre(x, z, 1.0): continue
		var k: String = ["pasto", "pasto", "pasto", "roca_a", "coral_rama", "roca_b", "coral_cerebro", "coral_tubos"][i % 8]; var cl := "%s|%d" % [k, int(a / TAU * 7.0)]
		if not suelto.has(cl): suelto[cl] = []
		suelto[cl].append(_tr(x, z, .35, .8) if k.begins_with("roca") else _tr(x, z, .6, 1.3))
	for cl in suelto:
		var k: String = cl.split("|")[0]; grupo(k, suelto[cl], sp if k == "pasto" else tonos[k][int(cl.split("|")[1]) % 4] if tonos.has(k) else null, 0.0)

# ---------- Basura y "vida" del arrecife ----------
func _basura() -> void:
	var tipos: Array = []; for k in Datos.BASURA: for i in Datos.BASURA[k].frec: tipos.append(k)
	var ini := [[.6, 20.0, "bolsa", -10.3], [-.8, 25.5, "bolsa", -11.2], [1.6, 31.0, "lata"], [-2.0, 37.0, "botella"]]
	var mats := {}
	for k in Datos.BASURA: mats[k] = variante(k, {"usa_vida": 0.0, "brillo": .16, "flota": .12})
	while basura.size() < 80:
		var i := basura.size(); var tipo: String = tipos[azar.randi() % tipos.size()]; var x: float; var z: float
		if i < 4: x = ini[i][0]; z = ini[i][1]; tipo = ini[i][2]
		else:
			var q: Vector2 = Datos.HOYA + Vector2.from_angle(azar.randf() * TAU) * sqrt(azar.randf()) * 15.0 if i >= 60 else Vector2.from_angle(azar.randf() * TAU) * (9.0 + sqrt(azar.randf()) * 82.0)
			x = q.x; z = q.y
			if i < 60 and q.distance_to(Datos.HOYA) < 34.0: continue
			if not _libre(x, z, -3.0) or choques.any(func(h): return Vector2(x - h[0].x, z - h[0].z).length() < h[1] + .9): continue
		var d: Dictionary = Datos.BASURA[tipo]
		var p := suelo(x, z, azar.randf_range(1.6, 5.0) if d.has("flota") else .55)
		if i < 2: p.y = ini[i][3]
		var m := pieza(tipo, p, azar.randf() * TAU, d.esc, mats[tipo])
		if not d.has("flota"): m.rotation.x = azar.randf_range(.2, 1.1); m.rotation.z = azar.randf_range(-.4, .4)
		m.visibility_range_end = 75.0
		basura.append({"id": i, "tipo": tipo, "p": p, "nodo": m, "vivo": true, "va": 0.0, "valor": d.valor * (3 if i >= 60 else 1), "esc": d.esc})
	for q in basura: _pesa(q, func(j, w): peso_total[j] += w)
func _pesa(q: Dictionary, f: Callable) -> void:
	var c := Vector2(q.p.x, q.p.z) / Datos.LADO * MAPA + Vector2.ONE * (MAPA * .5 - .5)
	for y in range(maxi(0, int(c.y) - 9), mini(MAPA, int(c.y) + 10)):
		for x in range(maxi(0, int(c.x) - 9), mini(MAPA, int(c.x) + 10)): f.call(y * MAPA + x, exp(-c.distance_squared_to(Vector2(x, y)) / 11.0))
func calcular_vida(ya := false) -> void:
	peso_limpio.fill(0.0)
	for q in basura:
		if not q.vivo: _pesa(q, func(j, w): peso_limpio[j] += w)
	_meta(ya)
func limpiar(q: Dictionary) -> void: # solo suma lo nuevo: cuesta igual al principio que al final
	_pesa(q, func(j, w): peso_limpio[j] += w)
	_meta(false)
func _meta(ya: bool) -> void:
	for i in vida.size(): meta_vida[i] = .1 + .9 * minf(1.0, peso_limpio[i] / (peso_total[i] + .0004) * 1.08)
	animando = 2.2
	if ya: vida = meta_vida.duplicate(); _subir()
func _subir() -> void:
	var b := PackedByteArray(); b.resize(vida.size())
	for i in vida.size(): b[i] = int(clampf(vida[i], 0, 1) * 255)
	tex_vida.update(Image.create_from_data(MAPA, MAPA, false, Image.FORMAT_L8, b))

# ---------- Criaturas ----------
func _criaturas() -> void:
	var tt := personaje("tortuga"); add_child(tt); tt.find_children("*", "AnimationPlayer", true, false)[0].play("nadar", -1, .8)
	criaturas.append({"id": "tortuga", "n": tt, "c": Vector3(-6, -8.5, -8), "R": 23.0, "v": .11, "mira": 0.0})
	var a := suelo(10, -19, -.1); pieza("anemona", a, 0, 1.9, variante("anemona", {"vaiven": .05}))
	var mp := variante("payaso", {"usa_vida": 0.0, "nado": .09})
	for i in 3: criaturas.append({"id": "payaso", "n": pieza("payaso", a, 0, .95 if i == 0 else .62, mp), "c": a + Vector3(0, 2.35 + i * .35, 0), "R": .5 + i * .75, "v": .8 - i * .15, "mira": 0.0, "f": i * 2.1})
	var mc := variante("cirujano", {"usa_vida": 0.0, "nado": .09}); var md := variante("dorado", {"usa_vida": 0.0, "nado": .09})
	for i in 9:
		var p: Vector2 = [Vector2(-22, 20), Vector2(24, 18), Vector2(-14, -34), Vector2(46, -8), Vector2(-50, -20), Vector2(56, 58), Vector2(20, -44), Vector2(6, 34), Vector2(-40, 42)][i]
		var azul: bool = i % 3 == 0
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = malla("cirujano" if azul else "dorado")[0]; mm.instance_count = 11 if azul else 16
		var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.material_override = mc if azul else md; o.custom_aabb = AABB(Vector3.ONE * -22, Vector3.ONE * 44); o.visibility_range_end = 95; add_child(o)
		o.position = Vector3(p.x, altura(p.x, p.y) + 5.5, p.y); cardumen.append({"n": o, "extra": i >= 6, "azul": azul, "centro": o.position})
		if azul and i < 6: criaturas.append({"id": "cirujano", "n": null, "card": cardumen[-1], "p": o.position, "mira": 0.0})
func pos_criatura(q: Dictionary) -> Vector3: return q.card.centro if q.has("card") else q.n.global_position

func actualizar(dt: float, cam: Vector3, extra: bool) -> void:
	t += dt
	barco.position.y = sin(t * .8) * .16; barco.rotation.z = sin(t * .7) * .035; barco.rotation.x = sin(t * .55) * .02
	domo.position = cam; superficie.position = Vector3(cam.x, 0, cam.z)
	for m in rayos:
		var a: float = m.get_meta("a"); var d: float = m.get_meta("d"); m.position = Vector3(cam.x + cos(a) * d, minf(-17, cam.y - 5), cam.z + sin(a) * d); m.rotation = Vector3(0, atan2(cam.x - m.position.x, cam.z - m.position.z), .24)
		m.material_override.set_shader_parameter("fuerza", .17 * clampf(1.0 + cam.y / 38.0, 0, 1))
	for q in criaturas:
		if q.has("card"): continue
		var a: float = t * q.v + q.get("f", 0.0); var p: Vector3 = q.c + Vector3(cos(a) * q.R, sin(t * .5 + a) * (1.2 if q.id == "tortuga" else .25), sin(a) * q.R)
		if q.id == "tortuga": p.y = maxf(p.y, altura(p.x, p.z) + 2.6)
		q.n.position = p; q.n.rotation = Vector3(sin(t * .5 + a) * -.08, atan2(-sin(a), cos(a)), -.12 if q.id == "tortuga" else 0.0)
	for i in cardumen.size():
		var q: Dictionary = cardumen[i]; q.n.visible = extra or not q.extra
		if not q.n.visible or q.n.position.distance_squared_to(cam) > 9500: continue
		var a := t * .17 + i * 2.0; var c := Vector3(cos(a) * 9.0, sin(t * .3 + i) * .8, sin(a) * 9.0); q.centro = q.n.position + c; var gi := atan2(-sin(a), cos(a))
		for k in q.n.multimesh.instance_count:
			var u := fmod(k * .618, 1.0) - .5; var v := fmod(k * .381 + .2, 1.0) - .5; var w := fmod(k * .755 + .4, 1.0) - .5; var s := .42 + fmod(k * .29, .22)
			q.n.multimesh.set_instance_transform(k, Transform3D(Basis(Vector3.UP, gi + sin(t * .7 + k) * .14).scaled(Vector3.ONE * s), c + Vector3(u * 5.5 + sin(t + k) * .3, v * 3.2 + sin(t * .8 + k * 2.0) * .3, w * 5.5)))
	if animando > 0:
		animando -= dt
		for i in vida.size(): vida[i] += (meta_vida[i] - vida[i]) * minf(1, dt * 2.4)
		_subir()
