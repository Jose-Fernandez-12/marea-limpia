class_name Mundo extends Node3D
# El arrecife: relieve, isla tropical, jardines de coral, basura, rescates, criaturas y construcciones.
const MAPA := 48
var ruido := FastNoiseLite.new()
var azar := RandomNumberGenerator.new()
var tex_vida: ImageTexture
var _tex_blanca: ImageTexture
var vida := PackedFloat32Array()
var meta_vida := PackedFloat32Array()
var peso_total := PackedFloat32Array()
var peso_limpio := PackedFloat32Array()
var animando := 0.0
var basura: Array = []
var criaturas: Array = []
var rescates: Array = []
var choques: Array = [] # [centro, radio]
var cardumen: Array = []
var caustica: Texture2D
var mural: Node3D
var mural_pos: Vector3
var mural_frente: Vector3
var barco: Node3D
var muelle: Node3D
var isla_muelle_pos: Vector3
var pato_pos: Vector3
var domo: MeshInstance3D
var superficie: MeshInstance3D
var plancton: MultiMeshInstance3D
var rayos: Array = []
var sonar_nodo: MeshInstance3D
var sonar_t := -1.0
var sonar_origen := Vector3.ZERO
var barco_cubierta_off := 0.79
var barco_cubierta_x := 1.55
var barco_cubierta_z := 3.75
var t := 0.0
var _mallas := {}

func altura(x: float, z: float) -> float:
	var p := Vector2(x, z)
	var r := p.length()
	var h := -15.5 + ruido.get_noise_2d(x, z) * 5.5 + ruido.get_noise_2d(x * 3.7 + 90.0, z * 3.7) * 1.1
	h -= 25.5 * smoothstep(32.0, 11.0, p.distance_to(Datos.HOYA))
	h += 9.5 * smoothstep(96.0, 136.0, r)
	var di := p.distance_to(Datos.ISLA)
	if di < 36.0:
		var ang := atan2(z - Datos.ISLA.y, x - Datos.ISLA.x)
		var d_org := di + sin(ang * 2.0 - 0.8) * 1.2 + cos(ang * 3.0 + 0.5) * 0.8
		var hi := -2.2 + 5.05 * smoothstep(23.5, 0.0, d_org) + ruido.get_noise_2d(x * 2.2, z * 2.2) * 0.18
		h = lerpf(h, hi, smoothstep(34.0, 15.5, d_org))
	return h
func normal(x: float, z: float) -> Vector3:
	return Vector3(altura(x - .6, z) - altura(x + .6, z), 1.2, altura(x, z - .6) - altura(x, z + .6)).normalized()
func suelo(x: float, z: float, dy := 0.0) -> Vector3: return Vector3(x, altura(x, z) + dy, z)
func es_tierra(x: float, z: float) -> bool: return altura(x, z) > 0.05
func barco_cubierta_y() -> float: return (barco.position.y if barco else 0.0) + barco_cubierta_off
func sobre_barco(p: Vector3) -> bool: return absf(p.x) < barco_cubierta_x and absf(p.z) < barco_cubierta_z

func _init() -> void:
	ruido.seed = 7
	ruido.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	ruido.frequency = 0.017
	ruido.fractal_octaves = 2
	azar.seed = 2024

# ---------- Modelos de Blender ----------
func _blanca() -> ImageTexture:
	if _tex_blanca == null:
		var im := Image.create_empty(4, 4, false, Image.FORMAT_RGBA8)
		im.fill(Color.WHITE)
		_tex_blanca = ImageTexture.create_from_image(im)
	return _tex_blanca
func _existe_glb(n: String) -> bool:
	return ResourceLoader.exists("res://modelos/%s.glb" % n)
func malla(n: String) -> Array: # [malla, material con agua]
	if not _mallas.has(n):
		var ruta := "res://modelos/%s.glb" % n
		if ResourceLoader.exists(ruta):
			var e: Node = load(ruta).instantiate()
			var ms := e.find_children("*", "MeshInstance3D", true, false)
			if not ms.is_empty():
				var m: MeshInstance3D = ms[0]
				_mallas[n] = [m.mesh, material(m, true)]
				e.free()
				return _mallas[n]
			e.free()
		push_warning("Modelo faltante, usando respaldo: " + n)
		var sm := SphereMesh.new(); sm.radius = 0.5; sm.height = 1.0; sm.radial_segments = 12; sm.rings = 8
		var sh := ShaderMaterial.new(); sh.shader = load("res://shaders/cuerpo.gdshader")
		sh.set_shader_parameter("albedo", _blanca()); sh.set_shader_parameter("caustica", caustica); sh.set_shader_parameter("vida", tex_vida); sh.set_shader_parameter("rugoso", 0.6)
		_mallas[n] = [sm, sh]
	return _mallas[n]
func material(m: MeshInstance3D, relieve := false) -> ShaderMaterial:
	var o: BaseMaterial3D = m.mesh.surface_get_material(0) if m.mesh and m.mesh.get_surface_count() > 0 else null
	var con_n: bool = relieve and o != null and o.normal_texture != null
	var s := ShaderMaterial.new()
	s.shader = load("res://shaders/cuerpo_relieve.gdshader" if con_n else "res://shaders/cuerpo.gdshader")
	s.set_shader_parameter("albedo", o.albedo_texture if o and o.albedo_texture else _blanca())
	s.set_shader_parameter("caustica", caustica)
	s.set_shader_parameter("vida", tex_vida)
	s.set_shader_parameter("rugoso", o.roughness if o else 0.6)
	if con_n: s.set_shader_parameter("relieve", o.normal_texture)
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
func personaje(n: String, params := {}) -> Node3D: # con esqueleto y animaciones (o malla estática)
	var ruta := "res://modelos/%s.glb" % n
	if not ResourceLoader.exists(ruta):
		var r := Node3D.new()
		var pm := pieza(n, Vector3.ZERO, 0.0, 1.0, variante(n, params))
		pm.reparent(r, false)
		return r
	var e: Node3D = load(ruta).instantiate()
	for m in e.find_children("*", "MeshInstance3D", true, false):
		var s := material(m, true)
		s.set_shader_parameter("usa_vida", 0.0)
		for k in params: s.set_shader_parameter(k, params[k])
		m.material_override = s
		m.extra_cull_margin = 2.5
	var aps := e.find_children("*", "AnimationPlayer", true, false)
	if not aps.is_empty():
		var a: AnimationPlayer = aps[0]
		for k in a.get_animation_list(): a.get_animation(k).loop_mode = Animation.LOOP_LINEAR
	return e
func _animar_si(e: Node3D, anim_nom: String, vel := 1.0) -> bool:
	var aps := e.find_children("*", "AnimationPlayer", true, false)
	if aps.is_empty(): return false
	var a: AnimationPlayer = aps[0]
	if a.has_animation(anim_nom):
		a.play(anim_nom, -1, vel)
		return true
	var lista := a.get_animation_list()
	if not lista.is_empty():
		a.play(lista[0], -1, vel)
		return true
	return false
func _set_shader_en(e: Node3D, k: String, v) -> void:
	for m in e.find_children("*", "MeshInstance3D", true, false):
		if m.material_override is ShaderMaterial:
			m.material_override.set_shader_parameter(k, v)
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
	_relieve(); _agua(); _construcciones(); _jardines(); _basura(); _criaturas(); _rescates()

func _relieve() -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/arena.gdshader")
	for k in {"arena": 1, "caustica": 1}: mat.set_shader_parameter(k, load("res://texturas/%s.png" % k))
	mat.set_shader_parameter("relieve", load("res://texturas/arena_normal.png"))
	mat.set_shader_parameter("vida", tex_vida)
	var n := 32
	var paso := Datos.LADO / (5.0 * n)
	var ini := -Datos.LADO * 0.5
	for cj in 5:
		for ci in 5:
			var v := PackedVector3Array(); var no := PackedVector3Array(); var ix := PackedInt32Array()
			for j in n + 1:
				for i in n + 1:
					var x := ini + (ci * n + i) * paso; var z := ini + (cj * n + j) * paso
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
	var e := SphereMesh.new(); e.radius = 220; e.height = 440; e.radial_segments = 24; e.rings = 16
	domo.mesh = e; domo.material_override = mat_agua(0); domo.material_override.render_priority = -100; domo.extra_cull_margin = 1000; add_child(domo)
	superficie = MeshInstance3D.new()
	var p := PlaneMesh.new(); p.size = Vector2(360, 360); p.subdivide_width = 48; p.subdivide_depth = 48
	superficie.mesh = p; superficie.material_override = mat_agua(1); superficie.material_override.render_priority = -50; add_child(superficie)
	for i in 8:
		var q := QuadMesh.new(); q.size = Vector2(3.5 + i % 3 * 2.5, 40)
		var m := MeshInstance3D.new(); m.mesh = q; m.material_override = mat_agua(2, {"fase": i * 1.7}); m.set_meta("a", i * 2.4); m.set_meta("d", 11.0 + i % 4 * 7.0); add_child(m); rayos.append(m)
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
	var qp := QuadMesh.new(); qp.size = Vector2(.075, .075); mm.mesh = qp; mm.instance_count = 170
	for i in 170: mm.set_instance_transform(i, Transform3D(Basis(), Vector3(azar.randf(), azar.randf(), azar.randf()) * 34.0))
	plancton = MultiMeshInstance3D.new(); plancton.multimesh = mm; plancton.material_override = mat_agua(3); plancton.custom_aabb = AABB(Vector3.ONE * -500, Vector3.ONE * 1000); add_child(plancton)
	sonar_nodo = MeshInstance3D.new()
	var es := SphereMesh.new(); es.radius = 1.0; es.height = 2.0; es.radial_segments = 28; es.rings = 16
	var mat_son := mat_agua(7, {"fase": 0.0, "fuerza": 0.9}); mat_son.render_priority = 10
	sonar_nodo.mesh = es; sonar_nodo.material_override = mat_son; sonar_nodo.visible = false; sonar_nodo.extra_cull_margin = 100.0; add_child(sonar_nodo)
	var son_aro := MeshInstance3D.new()
	var pa := PlaneMesh.new(); pa.size = Vector2(2.1, 2.1)
	son_aro.mesh = pa; son_aro.material_override = mat_son; son_aro.extra_cull_margin = 100.0; sonar_nodo.add_child(son_aro)

func _construcciones() -> void:
	var limpio := {"usa_vida": 0.0}
	barco = Node3D.new(); add_child(barco)
	var b := pieza("barco", Vector3.ZERO, 0, 1.0, variante("barco", limpio)); b.reparent(barco)
	choques.append([Vector3(0, -6.2, 0), 2.8])
	var c := pieza("canasta", Vector3(0, -5.6, 0), 0, 1.0, variante("canasta", limpio)); c.reparent(barco)
	# Isla Coralina: palmeras, muelle de reciclaje y rocas costeras.
	var palma_mat := variante("isla_palma", {"usa_vida": 0.0, "vaiven": 0.025})
	for pa in [[Vector2(-3.2, -2.5), 0.4, 1.05], [Vector2(2.8, -4.2), 2.5, 0.92], [Vector2(-5.4, 3.2), 4.3, 0.85]]:
		var qp: Vector2 = Datos.ISLA + pa[0]
		var sp := suelo(qp.x, qp.y, -0.05)
		pieza("isla_palma", sp, pa[1], pa[2], palma_mat)
		choques.append([sp + Vector3(0, 1.1, 0), 0.62])
	var dir_barco := (Vector2.ZERO - Datos.ISLA).normalized()
	var mp2 := Datos.ISLA + dir_barco * 14.5
	muelle = Node3D.new()
	muelle.position = Vector3(mp2.x, 0.0, mp2.y)
	muelle.rotation.y = atan2(dir_barco.x, dir_barco.y)
	add_child(muelle)
	var mu := pieza("muelle", Vector3.ZERO, 0.0, 1.0, variante("muelle", limpio))
	mu.reparent(muelle, false)
	isla_muelle_pos = Vector3(mp2.x, 0.65, mp2.y)
	for ri in [[Vector2(-8.8, -5.2), 1.4, "roca_a"], [Vector2(6.5, -8.4), 1.3, "roca_b"], [Vector2(-9.5, 4.8), 1.5, "roca_b"], [Vector2(-2.0, -9.8), 1.2, "roca_a"]]:
		var rp: Vector2 = Datos.ISLA + ri[0]
		pieza(ri[2], suelo(rp.x, rp.y, -0.35), azar.randf() * TAU, ri[1], variante(ri[2], limpio))
	# Mural del coral
	var mp: Vector2 = Datos.MURAL.pos
	mural = Node3D.new(); mural.position = suelo(mp.x, mp.y, .1); mural.rotation.y = Datos.MURAL.giro; add_child(mural)
	var f := pieza("marco", Vector3.ZERO, 0, 1.0, variante("marco", limpio)); f.reparent(mural, false)
	var im := Image.create_empty(14, 15, false, Image.FORMAT_RGBA8)
	var dib := ["bbbbbbbbbbbbbb", "bbbwbbbbbbwbbb", "bbbbbbbbbbbbbb", "bbbbboooobbbbb", "bbboowwooowbbo", "bboowwwooowboo", "bokoowwooowooo", "boooowwooowooo", "bboowwwooowboo", "bbboowwooowbbo", "bbbbboooobbbbb", "bgbbbbbbbbbrbb", "bgbgbbbrbbrrrb", "ggbgbbrrrbbrbb", "yyyyyyyyyyyyyy"]
	var col := {"b": Color("#17606b"), "w": Color("#f4fffb"), "o": Color("#ff7a1f"), "k": Color("#101a20"), "g": Color("#59d99a"), "r": Color("#ff5f7d"), "y": Color("#ffd98a")}
	for y in 15:
		for x in 14: im.set_pixel(x, y, col[dib[y][x]])
	var q := QuadMesh.new(); q.size = Vector2(4.75, 5.1)
	var cu := MeshInstance3D.new(); cu.mesh = q; cu.material_override = mat_agua(4, {"dibujo": ImageTexture.create_from_image(im)}); cu.material_override.render_priority = -60; cu.position = Vector3(0, 3.35, .02); mural.add_child(cu)
	mural_frente = Vector3(sin(Datos.MURAL.giro), 0, cos(Datos.MURAL.giro))
	mural_pos = mural.position + mural_frente * 2.6 + Vector3(0, 3.2, 0)
	for k in [-2.4, 0, 2.4]: choques.append([mural.position + mural.basis.x * k + Vector3(0, 3, 0) - mural_frente * 1.3, 2.0])
	# Su Majestad el Pato
	var pp := suelo(Datos.PATO.x, Datos.PATO.y, -.25)
	pieza("pato", pp, 2.3, 1.0, variante("pato", limpio)); pato_pos = pp + Vector3(0, 2.4, 0); choques.append([pp + Vector3(0, 2, 0), 2.2])

func _libre(x: float, z: float, m := 0.0) -> bool:
	var p := Vector2(x, z)
	if p.distance_to(Datos.MURAL.pos) <= 8.0 + m or p.distance_to(Datos.PATO) <= 5.0 + m or p.distance_to(Datos.ISLA) <= 16.5 + m or p.length() <= 6.5 + m:
		return false
	for r in Datos.RESCATES:
		if not r.get("en_superficie", false) and p.distance_to(r.pos2) <= 4.5 + maxf(m, 0.0):
			return false
	return true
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
	var c: Array = [Vector2(17, -21), Vector2(-14, 12), Vector2(14, 27), Vector2(-11, -22), h0 + Vector2(-9, 6), h0 + Vector2(9, 5), h0 + Vector2(1, -10)]
	for i in 1500:
		if c.size() >= 38: break
		var r := sqrt(azar.randf()) * 102.0; var a := azar.randf() * TAU; var q := Vector2(cos(a), sin(a)) * r
		if _libre(q.x, q.y, 5.0) and q.distance_to(Vector2(7.8, -10.4)) > 9.0 and c.all(func(o): return o.distance_to(q) > 12.5): c.append(q)
	var estrellas := [[], [], []]
	for g in c:
		var hondo: bool = altura(g.x, g.y) < -24.0
		var l := {"roca_a": [], "roca_b": [], "coral_rama": [], "coral_cerebro": [], "coral_abanico": [], "coral_tubos": [], "anemona": [], "pasto": [], "alga": []}
		for i in azar.randi_range(2, 4):
			var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * azar.randf() * 3.4; var e := azar.randf_range(1.5, 3.6)
			if not _libre(p.x, p.y) or p.distance_to(Vector2(7.8, -10.4)) < 6.5: continue
			l["roca_a" if i % 2 else "roca_b"].append(_tr(p.x, p.y, e, e, .22)); choques.append([suelo(p.x, p.y, e * .15), e * .82])
		var tipos: Array = ["coral_rama", "coral_cerebro", "coral_abanico", "coral_tubos", "coral_rama", "coral_abanico"]; tipos.shuffle()
		for i in azar.randi_range(11, 17):
			var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (1.6 + azar.randf() * 5.2)
			if _libre(p.x, p.y): l[tipos[i % 4]].append(_tr(p.x, p.y, .75, 1.9))
		if azar.randf() < .55:
			var ap: Vector2 = g + Vector2(4.5, 1.0)
			if _libre(ap.x, ap.y): l.anemona.append(_tr(ap.x, ap.y, .8, 1.3))
		for i in 14:
			var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (2.5 + azar.randf() * 7.0)
			if _libre(p.x, p.y): l.pasto.append(_tr(p.x, p.y, .7, 1.6))
		if hondo or azar.randf() < .4:
			for i in 9:
				var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (3.0 + azar.randf() * 5.0)
				if _libre(p.x, p.y): l.alga.append(_tr(p.x, p.y, 1.0, 1.9, .05, .05))
		if not hondo and azar.randf() < .75:
			for i in azar.randi_range(1, 2):
				var ep: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (2.0 + azar.randf() * 4.5)
				if _libre(ep.x, ep.y): estrellas[azar.randi() % 3].append(_tr(ep.x, ep.y, .8, 1.3, -.02, .05))
		for k in l:
			var mat = sp if k == "pasto" else sk if k == "alga" else tonos[k][4 if hondo else azar.randi() % 4] if tonos.has(k) else null
			grupo(k, l[k], mat, 60.0 if k == "pasto" else 88.0)
	# Estrellas de mar también en la laguna somera alrededor de Isla Coralina.
	for i in 14:
		var a := azar.randf() * TAU; var r := azar.randf_range(14.5, 22.0)
		var ep := Datos.ISLA + Vector2(cos(a), sin(a)) * r
		if altura(ep.x, ep.y) < -0.5:
			estrellas[i % 3].append(_tr(ep.x, ep.y, .85, 1.35, -.02, .05))
	var est_tonos := [0.0, 0.7, -0.55]
	for i in 3:
		grupo("estrella", estrellas[i], variante("estrella", {"tono": est_tonos[i], "usa_vida": 0.45}), 70.0)
	# Piezas sueltas para que la arena no se sienta vacía.
	var suelto := {}
	for i in 440:
		var a := azar.randf() * TAU; var r := 9.0 + sqrt(azar.randf()) * 94.0; var x := cos(a) * r; var z := sin(a) * r
		if not _libre(x, z, 1.0) or Vector2(x, z).distance_to(Vector2(7.8, -10.4)) < 5.5: continue
		var k: String = ["pasto", "pasto", "pasto", "roca_a", "coral_rama", "roca_b", "coral_cerebro", "coral_tubos"][i % 8]; var cl := "%s|%d" % [k, int(a / TAU * 7.0)]
		if not suelto.has(cl): suelto[cl] = []
		suelto[cl].append(_tr(x, z, .35, .8) if k.begins_with("roca") else _tr(x, z, .6, 1.3))
	for cl in suelto:
		var k: String = cl.split("|")[0]; grupo(k, suelto[cl], sp if k == "pasto" else tonos[k][int(cl.split("|")[1]) % 4] if tonos.has(k) else null, 0.0)

# ---------- Basura y "vida" del arrecife (~220 piezas en 12 tipos) ----------
func _zona_de(x: float, z: float, hoya: bool, en_tierra: bool) -> String:
	if hoya: return "hoya"
	if en_tierra: return "isla"
	var p := Vector2(x, z); var mejor := "bahia"; var dmin := 1e9
	for z_d in Datos.ZONAS:
		var d: float = p.distance_to(z_d.c) / maxf(z_d.r, 1.0)
		if d < dmin: dmin = d; mejor = z_d.id
	return mejor
func _en_corredor_ini(q: Vector2) -> bool:
	return absf(q.x) < 9.0 and q.y > 7.0 and q.y < 41.0
func _choca_suelo(x: float, z: float) -> bool:
	var p := Vector2(x, z)
	for h in choques:
		if Vector2(x - h[0].x, z - h[0].z).length() < h[1] + 0.9: return true
	return p.distance_to(Datos.MURAL.pos) < 5.5 or p.distance_to(Datos.PATO) < 3.8 or p.length() < 6.0
func _agregar_basura(tipo: String, p: Vector3, mats: Dictionary, mats_fijo: Dictionary, hoya: bool, en_sup: bool, en_tierra: bool) -> void:
	var d: Dictionary = Datos.BASURA[tipo]
	var i := basura.size()
	var mat: Material = mats_fijo[tipo] if en_tierra else mats[tipo]
	var m := pieza(tipo, p, azar.randf() * TAU, d.esc, mat)
	if not en_sup and not d.has("flota"):
		if en_tierra: m.rotation.x = azar.randf_range(-.18, .22); m.rotation.z = azar.randf_range(-.22, .22)
		else: m.rotation.x = azar.randf_range(.2, 1.05); m.rotation.z = azar.randf_range(-.4, .4)
	elif en_sup:
		m.rotation.x = azar.randf_range(-.12, .12); m.rotation.z = azar.randf_range(-.12, .12)
	m.visibility_range_end = 78.0
	basura.append({
		"id": i, "tipo": tipo, "p": p, "nodo": m, "vivo": true, "va": 0.0,
		"valor": d.valor * (3 if hoya else 1), "esc": d.esc,
		"hoya": hoya, "en_superficie": en_sup, "en_tierra": en_tierra,
		"zona": _zona_de(p.x, p.z, hoya, en_tierra),
	})
func _basura() -> void:
	var mats := {}; var mats_fijo := {}
	for k in Datos.BASURA:
		var fl := 0.14 if Datos.BASURA[k].has("superficie") or Datos.BASURA[k].has("flota") else 0.08
		mats[k] = variante(k, {"usa_vida": 0.0, "brillo": .16, "flota": fl})
		mats_fijo[k] = variante(k, {"usa_vida": 0.0, "brillo": .16, "flota": 0.0})
	# 1. Primeras 4 piezas justo frente al inicio (tutorial y prueba inicial).
	var ini := [[.6, 20.0, "bolsa", -10.3], [-.8, 25.5, "bolsa", -11.2], [1.6, 31.0, "lata", null], [-2.0, 37.0, "botella", null]]
	for it in ini:
		var x: float = it[0]; var z: float = it[1]; var tipo: String = it[2]
		var p := suelo(x, z, .55)
		if it[3] != null: p.y = it[3]
		_agregar_basura(tipo, p, mats, mats_fijo, false, false, false)
	# 2. Basura somera inicial sin herramienta (ids 4..69, 66 piezas) para progresión fluida.
	var tipos_ini: Array = []
	for k in Datos.BASURA:
		if Datos.BASURA[k].get("herramienta", "") == "":
			for _j in Datos.BASURA[k].frec: tipos_ini.append(k)
	var intentos := 0
	while basura.size() < 70 and intentos < 4000:
		intentos += 1
		var cerca_barco := basura.size() < 22
		var q := Vector2.from_angle(azar.randf() * TAU) * (azar.randf_range(9.5, 34.0) if cerca_barco else (10.0 + sqrt(azar.randf()) * 94.0))
		if q.distance_to(Datos.HOYA) < 31.0 or _en_corredor_ini(q): continue
		var ay := altura(q.x, q.y)
		if ay > -1.3 or ay < -23.0 or _choca_suelo(q.x, q.y): continue
		var tipo: String = tipos_ini[azar.randi() % tipos_ini.size()]
		var d: Dictionary = Datos.BASURA[tipo]
		var p := suelo(q.x, q.y, azar.randf_range(1.6, 4.8) if d.has("flota") else .5)
		if d.has("flota"): p.y = minf(p.y, -1.4)
		_agregar_basura(tipo, p, mats, mats_fijo, false, false, false)
	# 3. Manchas de basura flotante en la superficie (~40 piezas, ids 70..109).
	var manchas := [
		[Vector2(14, 14), 12.0, 9],
		[Vector2(-18, -10), 13.0, 9],
		[Datos.ISLA + Vector2(18, 13), 11.0, 8],
		[Vector2(30, -18), 14.0, 7],
		[Vector2(-48, 22), 15.0, 7],
	]
	var tipos_sup := ["botella", "botella", "caja_unicel", "caja_unicel", "bolsa", "anillos"]
	for ma in manchas:
		var c0: Vector2 = ma[0]; var rad: float = ma[1]; var meta: int = ma[2]; var puestos := 0; var t_i := 0
		while puestos < meta and t_i < 200:
			t_i += 1
			var q := c0 + Vector2.from_angle(azar.randf() * TAU) * sqrt(azar.randf()) * rad
			if q.length() > Datos.LIMITE - 8.0 or q.length() < 6.5 or _en_corredor_ini(q): continue
			if altura(q.x, q.y) > -1.0: continue
			var tipo: String = tipos_sup[azar.randi() % tipos_sup.size()]
			var p := Vector3(q.x, azar.randf_range(-0.18, 0.04), q.y)
			_agregar_basura(tipo, p, mats, mats_fijo, false, true, false)
			puestos += 1
	# 4. Basura en la playa arenosa de Isla Coralina (8 piezas, ids 110..117).
	var tipos_playa := ["botella", "lata", "zapato", "anillos", "caja_unicel", "bolsa", "botella_vidrio", "lata"]
	var playa_n := 0; intentos = 0
	while playa_n < 8 and intentos < 300:
		intentos += 1
		var q := Datos.ISLA + Vector2.from_angle(azar.randf() * TAU) * azar.randf_range(5.2, 11.5)
		if altura(q.x, q.y) < 0.22: continue
		if Vector2(q.x - isla_muelle_pos.x, q.y - isla_muelle_pos.z).length() < 5.0: continue
		if _choca_suelo(q.x, q.y): continue
		var tipo: String = tipos_playa[playa_n % tipos_playa.size()]
		_agregar_basura(tipo, suelo(q.x, q.y, 0.24), mats, mats_fijo, false, false, true)
		playa_n += 1
	# 5. Arrecife contaminado con los 12 tipos, incluidas redes, baterías y barriles tóxicos (~62 piezas, ids 118..179).
	var tipos_req := []
	for _j in 12: tipos_req.append("red")
	for _j in 9: tipos_req.append("bateria")
	for _j in 8: tipos_req.append("barril_oxido")
	var tipos_todos := []
	for k in Datos.BASURA:
		for _j in Datos.BASURA[k].frec: tipos_todos.append(k)
	var req_i := 0; intentos = 0
	while basura.size() < 180 and intentos < 5000:
		intentos += 1
		var q := Vector2.from_angle(azar.randf() * TAU) * (12.0 + sqrt(azar.randf()) * 98.0)
		if q.distance_to(Datos.HOYA) < 28.0 or _en_corredor_ini(q): continue
		var ay := altura(q.x, q.y)
		if ay > -1.3 or ay < -23.0 or _choca_suelo(q.x, q.y): continue
		var tipo: String
		if req_i < tipos_req.size(): tipo = tipos_req[req_i]; req_i += 1
		else: tipo = tipos_todos[azar.randi() % tipos_todos.size()]
		var d: Dictionary = Datos.BASURA[tipo]
		var p := suelo(q.x, q.y, azar.randf_range(1.6, 4.8) if d.has("flota") else .5)
		if d.has("flota"): p.y = minf(p.y, -1.5)
		_agregar_basura(tipo, p, mats, mats_fijo, false, false, false)
	# 6. Hoya Azul: 40 piezas profundas con valor x3 (ids 180..219).
	var tipos_hoya := ["bidon", "llanta", "red", "red", "bateria", "bateria", "barril_oxido", "barril_oxido", "botella_vidrio", "zapato", "bolsa", "anillos", "lata"]
	intentos = 0
	while basura.size() < 220 and intentos < 3000:
		intentos += 1
		var q := Datos.HOYA + Vector2.from_angle(azar.randf() * TAU) * sqrt(azar.randf()) * 18.0
		var ay := altura(q.x, q.y)
		if ay < -45.2 or ay > -21.0 or _choca_suelo(q.x, q.y): continue
		var tipo: String = tipos_hoya[azar.randi() % tipos_hoya.size()]
		var d: Dictionary = Datos.BASURA[tipo]
		var p := suelo(q.x, q.y, azar.randf_range(1.8, 5.0) if d.has("flota") else .5)
		_agregar_basura(tipo, p, mats, mats_fijo, true, false, false)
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

# ---------- Criaturas (11 especies descubribles + cardúmenes dorados) ----------
func _criaturas() -> void:
	# 1. Tortugas verdes
	for td in [[Vector3(-2, -8.5, -6), 21.0, .11, 0.0], [Vector3(36, -10.0, -24), 17.5, .10, 2.2]]:
		var tt := personaje("tortuga"); add_child(tt)
		if not _animar_si(tt, "nadar", .8): _set_shader_en(tt, "nado", .07)
		criaturas.append({"id": "tortuga", "modo": "orbita", "n": tt, "c": td[0], "R": td[1], "v": td[2], "f": td[3], "ay": 1.2, "vy": .5, "min_h": 2.6, "bank": -.12, "mira": 0.0})
	# 2. Peces payaso con anémonas
	var mp := variante("payaso", {"usa_vida": 0.0, "nado": .09})
	for ap in [Vector2(10, -19), Vector2(-18, -18)]:
		var a := suelo(ap.x, ap.y, -.1)
		pieza("anemona", a, azar.randf() * TAU, 1.85, variante("anemona", {"vaiven": .05}))
		for i in 3:
			criaturas.append({"id": "payaso", "modo": "orbita", "n": pieza("payaso", a, 0, .95 if i == 0 else .62, mp), "c": a + Vector3(0, 2.35 + i * .35, 0), "R": .55 + i * .75, "v": .8 - i * .15, "f": i * 2.1, "ay": .25, "vy": .8, "min_h": 1.2, "bank": 0.0, "mira": 0.0})
	# 3. Cardúmenes de pez cirujano azul y peces dorados
	var mc := variante("cirujano", {"usa_vida": 0.0, "nado": .09}); var md := variante("dorado", {"usa_vida": 0.0, "nado": .09})
	var pos_card := [
		Vector2(-22, 20), Vector2(24, 18), Vector2(-6, -38), Vector2(46, -8),
		Vector2(-68, -24), Vector2(56, 58), Vector2(-56, 18), Vector2(-12, 2),
		Vector2(20, -44), Vector2(6, 34), Vector2(-40, 42), Vector2(-68, 48),
	]
	for i in pos_card.size():
		var p: Vector2 = pos_card[i]
		var azul: bool = i % 3 == 0
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = malla("cirujano" if azul else "dorado")[0]; mm.instance_count = 14 if azul else 18
		var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.material_override = mc if azul else md; o.custom_aabb = AABB(Vector3.ONE * -24, Vector3.ONE * 48); o.visibility_range_end = 98; add_child(o)
		o.position = Vector3(p.x, minf(-2.8, altura(p.x, p.y) + 5.5), p.y); cardumen.append({"n": o, "extra": i >= 8, "azul": azul, "centro": o.position})
		if azul and i < 8: criaturas.append({"id": "cirujano", "n": null, "card": cardumen[-1], "p": o.position, "mira": 0.0})
	# 4. Mantarrayas planeando sobre el arrecife
	for md_i in [[Vector3(-48, -9.0, 14), 18.5, .09, 0.0], [Vector3(22, -9.5, -14), 17.0, .10, 3.1]]:
		var mr := personaje("mantarraya"); add_child(mr)
		if not _animar_si(mr, "nadar", .65): _set_shader_en(mr, "nado", .06)
		criaturas.append({"id": "mantarraya", "modo": "orbita", "n": mr, "c": md_i[0], "R": md_i[1], "v": md_i[2], "f": md_i[3], "ay": 1.4, "vy": .45, "min_h": 3.2, "bank": -.22, "mira": 0.0})
	# 5. Medusas bioluminiscentes (Hoya Azul y arrecife medio)
	var med_pts := [
		[Vector3(Datos.HOYA.x - 5, -28.0, Datos.HOYA.y + 4), 3.0, 0.0, 1.15],
		[Vector3(Datos.HOYA.x + 6, -33.0, Datos.HOYA.y - 4), 2.6, 0.85, 1.05],
		[Vector3(Datos.HOYA.x - 1, -24.0, Datos.HOYA.y - 7), 3.2, -0.7, 1.0],
		[Vector3(24, -10.0, 34), 2.8, 0.2, 0.95],
		[Vector3(-34, -10.5, 44), 3.0, -0.5, 0.95],
	]
	for i in med_pts.size():
		var mp_i: Array = med_pts[i]
		var me := pieza("medusa", mp_i[0], azar.randf() * TAU, mp_i[3], variante("medusa", {"usa_vida": 0.0, "brillo": 0.95, "flota": 0.06, "tono": mp_i[2]}))
		me.visibility_range_end = 90.0
		criaturas.append({"id": "medusa", "modo": "medusa", "n": me, "c": mp_i[0], "R": mp_i[1], "v": .16, "f": i * 1.4, "esc": mp_i[3], "mira": 0.0})
	# 6. Pulpos de arrecife
	for pd in [[Vector2(28, -26), 4.2, 0.0], [Vector2(-56, -8), 4.2, 2.6]]:
		var pc := suelo(pd[0].x, pd[0].y, 1.4)
		var pu := personaje("pulpo", {"nado": 0.04}); pu.position = pc; add_child(pu)
		_animar_si(pu, "nadar", .7)
		criaturas.append({"id": "pulpo", "modo": "pulpo", "n": pu, "c": pc, "R": pd[1], "v": .22, "f": pd[2], "mira": 0.0})
	# 7. Caballitos de mar entre las praderas y la isla
	for cd in [[Vector2(-20, -40), 0.0], [Vector2(-54, -14), 2.0], [Vector2(-12, 14), 4.1]]:
		var cc := suelo(cd[0].x, cd[0].y, 1.9)
		var cb := pieza("caballito", cc, azar.randf() * TAU, 1.35, variante("caballito", {"usa_vida": 0.0, "flota": 0.08}))
		cb.visibility_range_end = 75.0
		criaturas.append({"id": "caballito", "modo": "caballito", "n": cb, "c": cc, "R": 2.0, "v": .35, "f": cd[1], "mira": 0.0})
	# 8. Manada de delfines saltando en la superficie
	for i in 3:
		var df := personaje("delfin"); add_child(df)
		if not _animar_si(df, "nadar", 1.0): _set_shader_en(df, "nado", .08)
		criaturas.append({"id": "delfin", "modo": "delfin", "n": df, "c": Vector3(-6, -0.6, 12), "R": 19.0 + i * 2.0, "v": .22, "f": i * .45, "mira": 0.0})
	# 9. Ballena jorobada en el océano exterior
	var ba := personaje("ballena"); ba.scale = Vector3.ONE * 1.1; add_child(ba)
	if not _animar_si(ba, "nadar", .45): _set_shader_en(ba, "nado", .04)
	criaturas.append({"id": "ballena", "modo": "orbita", "n": ba, "c": Vector3(-18, -13.0, 46), "R": 42.0, "v": .045, "f": 1.1, "ay": 2.2, "vy": .22, "min_h": 5.5, "bank": -.06, "mira": 0.0})
	# 10. Cangrejos en la playa de Isla Coralina y arena somera
	var cang_cfg := [
		[Datos.ISLA, 8.2, 0.3, 0.45, 0.35],
		[Datos.ISLA, 9.6, 2.3, 0.38, 0.4],
		[Datos.ISLA, 10.6, 4.4, 0.42, 0.32],
		[Vector2(-11, 8), 2.4, 1.2, 0.35, 0.55],
	]
	for cf in cang_cfg:
		var cr := pieza("cangrejo", Vector3.ZERO, 0.0, 1.05, variante("cangrejo", {"usa_vida": 0.0}))
		cr.visibility_range_end = 70.0
		criaturas.append({"id": "cangrejo", "modo": "cangrejo", "n": cr, "c2": cf[0], "R": cf[1], "f": cf[2], "v": cf[3], "arco": cf[4], "mira": 0.0})
	# 11. Gaviotas planeando en el cielo sobre el barco y la isla
	var gav_cfg := [
		[Vector3(Datos.ISLA.x, 8.2, Datos.ISLA.y), 14.5, .28, 0.0],
		[Vector3(Datos.ISLA.x, 10.4, Datos.ISLA.y), 18.0, .24, 3.1],
		[Vector3(0, 7.2, 0), 12.5, .30, 1.2],
		[Vector3(0, 9.5, 0), 16.0, .25, 4.4],
		[Vector3(-18, 10.8, -12), 23.0, .21, 2.2],
	]
	for gf in gav_cfg:
		var gv := personaje("gaviota"); gv.position = gf[0]; gv.scale = Vector3.ONE * 1.15; add_child(gv)
		if not _animar_si(gv, "volar", 0.85 + azar.randf() * 0.3): _set_shader_en(gv, "nado", 0.03)
		criaturas.append({"id": "gaviota", "modo": "gaviota", "n": gv, "c": gf[0], "R": gf[1], "v": gf[2], "f": gf[3], "mira": 0.0})

func pos_criatura(q: Dictionary) -> Vector3: return q.card.centro if q.has("card") else q.n.global_position

# ---------- Rescates de animales atrapados ----------
func _rescates() -> void:
	var esc_res := {
		"rescate_tortuga": [0.55, 1.55],
		"rescate_delfin": [0.92, 1.28],
		"rescate_mantarraya": [0.82, 1.35],
		"rescate_pulpo": [1.05, 1.35],
		"rescate_caballito": [1.55, 0.95],
		"rescate_medusa": [0.68, 1.42],
	}
	var em_bur := SphereMesh.new(); em_bur.radius = 0.07; em_bur.height = 0.14; em_bur.radial_segments = 10; em_bur.rings = 6; em_bur.material = mat_agua(6)
	for i in Datos.RESCATES.size():
		var d: Dictionary = Datos.RESCATES[i]
		var p2: Vector2 = d.pos2
		var en_sup: bool = d.get("en_superficie", false)
		var p := Vector3(p2.x, -0.5, p2.y) if en_sup else suelo(p2.x, p2.y, d.dy)
		var raiz := Node3D.new(); raiz.position = p; add_child(raiz)
		var escs: Array = esc_res.get(d.id, [1.0, 1.25])
		var ani := personaje(d.criatura, {"brillo": 0.15})
		ani.scale = Vector3.ONE * escs[0]
		raiz.add_child(ani)
		if not _animar_si(ani, "nadar", 1.35): _set_shader_en(ani, "nado", .10)
		var tr_m := pieza(d.trampa, Vector3.ZERO, i * 1.1, escs[1], variante(d.trampa, {"usa_vida": 0.0, "brillo": 0.28}))
		tr_m.reparent(raiz, false)
		var sos := MeshInstance3D.new()
		var es := SphereMesh.new(); es.radius = 1.85; es.height = 3.7; es.radial_segments = 18; es.rings = 12
		var mat_sos := mat_agua(7, {"fase": 1.0, "fuerza": 0.88}); mat_sos.render_priority = 8
		sos.mesh = es; sos.material_override = mat_sos; sos.visibility_range_end = 115.0
		var sos_aro := MeshInstance3D.new()
		var pa := PlaneMesh.new(); pa.size = Vector2(5.4, 5.4)
		sos_aro.mesh = pa; sos_aro.material_override = mat_sos; sos_aro.visibility_range_end = 115.0
		sos.add_child(sos_aro)
		raiz.add_child(sos)
		var bur := CPUParticles3D.new()
		bur.amount = 10; bur.lifetime = 2.6; bur.local_coords = false; bur.randomness = 0.8
		bur.direction = Vector3.UP; bur.spread = 22.0; bur.gravity = Vector3(0, 1.6, 0)
		bur.initial_velocity_min = 0.5; bur.initial_velocity_max = 1.2
		bur.scale_amount_min = 0.5; bur.scale_amount_max = 1.4
		bur.mesh = em_bur; bur.visibility_range_end = 85.0
		raiz.add_child(bur)
		rescates.append({
			"id": d.id, "datos": d, "p": p, "p0": p, "nodo": raiz,
			"animal": ani, "trampa": tr_m, "sos": sos, "burbujas": bur,
			"libre": false, "t_libre": 0.0, "en_superficie": en_sup, "f": i * 1.37,
		})

func liberar_rescate(r: Dictionary, ya := false) -> void:
	r.libre = true
	r.t_libre = 6.0 if ya else 0.001
	r.trampa.visible = false
	r.sos.visible = false
	r.burbujas.emitting = false
	r.burbujas.visible = false
	_animar_si(r.animal, "nadar", 1.0)

func restaurar_rescates(ids: Array) -> void:
	for r in rescates:
		if ids.has(r.id):
			liberar_rescate(r, true)
		else:
			r.libre = false
			r.t_libre = 0.0
			r.p = r.p0
			r.nodo.position = r.p0
			r.animal.position = Vector3.ZERO
			r.animal.rotation = Vector3.ZERO
			r.trampa.visible = true
			r.sos.visible = true
			r.burbujas.visible = true
			r.burbujas.emitting = true
			_animar_si(r.animal, "nadar", 1.35)

# ---------- Sonar y estadísticas por zona ----------
func activar_sonar(origen: Vector3) -> void:
	sonar_origen = origen
	sonar_t = 0.0
	sonar_nodo.position = origen
	sonar_nodo.scale = Vector3.ONE * 1.5
	sonar_nodo.material_override.set_shader_parameter("fuerza", 0.9)
	sonar_nodo.visible = true

func progreso_zonas() -> Array:
	var cont := {}
	for z in Datos.ZONAS: cont[z.id] = [0, 0]
	for q in basura:
		var zid: String = q.get("zona", "bahia")
		if cont.has(zid):
			cont[zid][0] += 1
			if not q.vivo: cont[zid][1] += 1
	var res := []
	for z in Datos.ZONAS:
		var tot: int = cont[z.id][0]
		var lim: int = cont[z.id][1]
		res.append({"id": z.id, "nombre": z.nombre, "total": tot, "limpio": lim, "pct": int(round(100.0 * lim / maxf(1.0, float(tot))))})
	return res

# ---------- Actualización por cuadro ----------
func actualizar(dt: float, cam: Vector3, extra: bool) -> void:
	t += dt
	barco.position.y = sin(t * .8) * .16; barco.rotation.z = sin(t * .7) * .035; barco.rotation.x = sin(t * .55) * .02
	domo.position = cam; superficie.position = Vector3(cam.x, 0, cam.z)
	var bajo_agua := cam.y < 0.2
	plancton.visible = bajo_agua
	var fade_ray := clampf((0.2 - cam.y) / 0.8, 0.0, 1.0)
	for m in rayos:
		m.visible = bajo_agua
		if not bajo_agua: continue
		var a: float = m.get_meta("a"); var d: float = m.get_meta("d"); m.position = Vector3(cam.x + cos(a) * d, minf(-17, cam.y - 5), cam.z + sin(a) * d); m.rotation = Vector3(0, atan2(cam.x - m.position.x, cam.z - m.position.z), .24)
		m.material_override.set_shader_parameter("fuerza", .17 * clampf(1.0 + cam.y / 38.0, 0, 1) * fade_ray)
	# Criaturas
	for q in criaturas:
		if q.has("card"): continue
		var modo_c: String = q.get("modo", "orbita")
		match modo_c:
			"orbita":
				var a: float = t * q.v + q.f
				var p: Vector3 = q.c + Vector3(cos(a) * q.R, sin(t * q.vy + a) * q.ay, sin(a) * q.R)
				var lo: float = altura(p.x, p.z) + q.min_h
				p.y = maxf(lo, minf(p.y, -1.2))
				q.n.position = p
				q.n.rotation = Vector3(cos(t * q.vy + a) * -.08, atan2(-sin(a), cos(a)), q.bank)
			"delfin":
				var a: float = t * q.v + q.f
				var x: float = q.c.x + cos(a) * q.R; var z: float = q.c.z + sin(a) * q.R
				var ph: float = t * 0.85 + q.f * 1.7
				var s := sin(ph)
				var y := -1.35 + 3.05 * maxf(0.0, s) - 0.55 * maxf(0.0, -s)
				y = maxf(y, altura(x, z) + 1.8)
				var vy := cos(ph) * (2.6 if s > 0.0 else 0.47)
				var vh: float = maxf(q.R * q.v, 1.5)
				q.n.position = Vector3(x, y, z)
				q.n.rotation = Vector3(-clampf(atan2(vy, vh), -0.62, 0.62), atan2(-sin(a), cos(a)), -0.1)
			"medusa":
				var a: float = t * q.v + q.f
				var p: Vector3 = q.c + Vector3(cos(a) * q.R, sin(t * 1.5 + q.f) * 0.85, sin(a) * q.R)
				p.y = maxf(altura(p.x, p.z) + 1.6, minf(p.y, -2.0))
				q.n.position = p; q.n.rotation.y = a * 0.5
				var pul := sin(t * 2.4 + q.f)
				q.n.scale = Vector3(1.0 + pul * 0.1, 1.0 - pul * 0.12, 1.0 + pul * 0.1) * q.esc
			"pulpo":
				var a: float = t * q.v + q.f
				var x: float = q.c.x + cos(a) * q.R; var z: float = q.c.z + sin(a) * q.R
				var y := altura(x, z) + 1.2 + sin(t * 1.4 + q.f) * 0.35
				q.n.position = Vector3(x, minf(y, -1.2), z)
				q.n.rotation = Vector3(sin(t * 1.2 + q.f) * 0.1, atan2(-sin(a), cos(a)), cos(t * 1.1 + q.f) * 0.08)
			"caballito":
				var a: float = t * q.v + q.f
				var x: float = q.c.x + sin(a) * q.R; var z: float = q.c.z + sin(a * 2.0) * q.R * 0.5
				var y := maxf(altura(x, z) + 1.4, q.c.y) + sin(t * 1.8 + q.f) * 0.35
				q.n.position = Vector3(x, minf(y, -1.0), z)
				q.n.rotation = Vector3(0.08, atan2(cos(a), cos(a * 2.0)), sin(t * 1.5 + q.f) * 0.08)
			"cangrejo":
				var ph: float = t * q.v + q.f
				var ang: float = q.f + sin(ph) * q.arco
				var x: float = q.c2.x + cos(ang) * q.R; var z: float = q.c2.y + sin(ang) * q.R
				var nrm := normal(x, z)
				var base := Basis(Quaternion(Vector3.UP, nrm)) * Basis(Vector3.UP, ang + PI * 0.5) * Basis(Vector3.FORWARD, sin(t * 9.0 + q.f) * 0.07)
				q.n.transform = Transform3D(base.scaled(Vector3.ONE * 1.05), suelo(x, z, 0.01))
			"gaviota":
				var a: float = t * q.v + q.f
				var x: float = q.c.x + cos(a) * q.R; var z: float = q.c.z + sin(a) * q.R
				var y: float = q.c.y + sin(t * 0.65 + q.f) * 1.1
				q.n.position = Vector3(x, y, z)
				q.n.rotation = Vector3(cos(t * 0.65 + q.f) * -0.06, atan2(-sin(a), cos(a)), -0.22 + sin(t * 2.8 + q.f) * 0.05)
	# Cardúmenes
	for i in cardumen.size():
		var q: Dictionary = cardumen[i]; q.n.visible = extra or not q.extra
		if not q.n.visible or q.n.position.distance_squared_to(cam) > 9800: continue
		var a := t * .17 + i * 2.0; var c := Vector3(cos(a) * 9.0, sin(t * .3 + i) * .8, sin(a) * 9.0); q.centro = q.n.position + c; var gi := atan2(-sin(a), cos(a))
		for k in q.n.multimesh.instance_count:
			var u := fmod(k * .618, 1.0) - .5; var v := fmod(k * .381 + .2, 1.0) - .5; var w := fmod(k * .755 + .4, 1.0) - .5; var s := .42 + fmod(k * .29, .22)
			q.n.multimesh.set_instance_transform(k, Transform3D(Basis(Vector3.UP, gi + sin(t * .7 + k) * .14).scaled(Vector3.ONE * s), c + Vector3(u * 5.5 + sin(t + k) * .3, v * 3.2 + sin(t * .8 + k * 2.0) * .3, w * 5.5)))
	# Animales atrapados / liberados
	for r in rescates:
		if not r.libre:
			if r.en_superficie:
				r.p.y = -0.5 + sin(t * 1.4 + r.f) * 0.16
				r.nodo.position.y = r.p.y
			var wob := sin(t * 4.4 + r.f)
			r.animal.rotation = Vector3(wob * 0.16, sin(t * 2.7 + r.f) * 0.35, cos(t * 5.1 + r.f) * 0.18)
			r.animal.position.y = sin(t * 3.2 + r.f) * 0.1
			var p_sos := 0.5 + 0.5 * sin(t * 3.8 + r.f)
			r.sos.scale = Vector3.ONE * (0.92 + p_sos * 0.36)
			r.sos.material_override.set_shader_parameter("fuerza", 0.55 + p_sos * 0.4)
		else:
			r.t_libre += dt
			var rad := minf(7.5, r.t_libre * 2.4)
			var ang: float = r.t_libre * 0.55 + r.f
			var off := Vector3(cos(ang) * rad, minf(2.2, r.t_libre * 0.6) + sin(t * 1.5 + r.f) * 0.4, sin(ang) * rad)
			if r.en_superficie: off.y = -0.2 + maxf(0.0, sin(t * 1.6 + r.f)) * 1.3
			r.animal.position = off
			r.animal.rotation = Vector3(-0.08, atan2(-sin(ang), cos(ang)), -0.1)
	# Pulso del sonar
	if sonar_t >= 0.0:
		sonar_t += dt
		var u := sonar_t / 2.2
		if u >= 1.0:
			sonar_t = -1.0
			sonar_nodo.visible = false
		else:
			var rad := lerpf(1.5, 65.0, 1.0 - pow(1.0 - u, 2.0))
			sonar_nodo.scale = Vector3.ONE * rad
			sonar_nodo.material_override.set_shader_parameter("fuerza", (1.0 - u) * 0.9)
	# Vida del arrecife
	if animando > 0:
		animando -= dt
		for i in vida.size(): vida[i] += (meta_vida[i] - vida[i]) * minf(1, dt * 2.4)
		_subir()
