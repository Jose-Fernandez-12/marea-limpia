class_name Mundo extends Node3D
# El océano: relieve, islas, cuevas, jardines, basura, guardianes, gente, flota, rescates y criaturas.
signal avance(parte: float, texto: String)
const MAPA := 96          # celdas del mapa de "vida" (6 m cada una)
const N := 289            # alturas guardadas: una cada 2 m
const CELDA := 16.0       # rejilla para buscar basura y choques cerca
const ALTURAS := "res://mundo/alturas.res"
var ruido := FastNoiseLite.new()
var azar := RandomNumberGenerator.new()
var h := PackedFloat32Array()
var tex_vida: ImageTexture
var _tex_blanca: ImageTexture
var vida := PackedFloat32Array()
var meta_vida := PackedFloat32Array()
var peso_total := PackedFloat32Array()
var peso_limpio := PackedFloat32Array()
var global_limpio := 0.0
var canto := 0.0 # cuánto aclaran el agua los guardianes despiertos
var _turno := 0
var animando := 0.0
var _sucio := Rect2i()
var _bytes := PackedByteArray()
var cuevas: Array = []
var basura: Array = []
var por_id := {}
var rej_basura := {}
var rej_choques := {}
var montones: Array = []
var muros: Array = []
var monumentos: Array = []
var gente := {}
var boyas: Array = []
var flota: Array = []
var mensajes: Array = []
var criaturas: Array = []
var rescates: Array = []
var ocultas := {} # zonas ocultas: id -> {d, nodo, malla, p, p_int, halo, part, peces, basura_ids, luz}
var mats_cueva := {} # cristales de cada cueva: se encienden más al completar la Cueva de Cristal
var choques: Array = [] # [centro, radio]
var cardumen: Array = []
var estaciones: Array = [] # {id, nombre, p, llegada}
var bitacora := {}
var arcade_pos := Vector3.ZERO
var caustica: Texture2D
var barco: Node3D
var muelles := {}
var isla_muelle_pos: Vector3
var faro_muelle_pos: Vector3
var pato_pos: Vector3
var domo: MeshInstance3D
var superficie: MeshInstance3D
var plancton: MultiMeshInstance3D
var rayos: Array = []
var haz_faro: MeshInstance3D
var sonar_nodo: MeshInstance3D
var sonar_t := -1.0
var sonar_origen := Vector3.ZERO
var barco_cubierta_off := 0.79
var barco_cubierta_x := 1.55
var barco_cubierta_z := 3.75
var t := 0.0
var _mallas := {}

func _init() -> void:
	ruido.seed = 7
	ruido.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	ruido.frequency = 0.017
	ruido.fractal_octaves = 2
	azar.seed = 2024
	cuevas = Datos.cuevas()
	for q in cuevas:
		q.c2 = Vector2(q.c[0], q.c[1]); q.o = Vector3(q.c[0], q.piso, q.c[1]); q.radio = 0.0
		for r in q.roca: q.radio = maxf(q.radio, Vector2(r[0], r[2]).length() + maxf(r[3], r[5]))

# ---------- Relieve ----------
func _isla_en(hh: float, x: float, z: float, c: Vector2, alto: float) -> float:
	var di := Vector2(x, z).distance_to(c)
	if di > 36.0: return hh
	var ang := atan2(z - c.y, x - c.x)
	var d_org := di + sin(ang * 2.0 - 0.8) * 1.2 + cos(ang * 3.0 + 0.5) * 0.8
	return lerpf(hh, -2.2 + alto * smoothstep(23.5, 0.0, d_org) + ruido.get_noise_2d(x * 2.2, z * 2.2) * 0.18, smoothstep(34.0, 15.5, d_org))
func altura_exacta(x: float, z: float) -> float:
	var p := Vector2(x, z)
	var r1 := ruido.get_noise_2d(x, z); var r2 := ruido.get_noise_2d(x * 3.7 + 90.0, z * 3.7)
	var hh := -15.5 + r1 * 5.5 + r2 * 1.1 - 3.5 * smoothstep(110.0, 200.0, p.length())
	hh -= 25.5 * smoothstep(32.0, 11.0, p.distance_to(Datos.HOYA))
	for q in [[Vector2(-138, -70), -18.5, 22.0, 46.0, 1.4], [Vector2(-128, 118), -29.0, 24.0, 48.0, 1.6], [Vector2(38, -160), -20.0, 24.0, 50.0, 1.8], [Vector2(150, 150), -77.0, 26.0, 78.0, 2.2]]:
		hh = lerpf(hh, q[1] + (r1 + r2) * q[4], smoothstep(q[3], q[2], p.distance_to(q[0])))
	for q in cuevas: # el piso de una cueva es casi plano
		hh = lerpf(hh, q.piso + r2 * .22, smoothstep(q.radio * 1.35, q.radio * .92, p.distance_to(q.c2)))
	hh += 14.0 * smoothstep(236.0, 288.0, p.length())
	hh = _isla_en(hh, x, z, Datos.ISLA, 5.05)
	return _isla_en(hh, x, z, Datos.FARO, 6.4)
func _alturas() -> void:
	if ResourceLoader.exists(ALTURAS):
		var im: Image = load(ALTURAS)
		if im.get_width() == N: h = im.get_data().to_float32_array(); return
	calcular_alturas()
func calcular_alturas() -> void:
	h.resize(N * N)
	for j in N:
		for i in N: h[j * N + i] = altura_exacta(i * 2.0 - Datos.LADO * .5, j * 2.0 - Datos.LADO * .5)
func altura(x: float, z: float) -> float: # mismo triángulo que se dibuja: los pies no flotan
	var u := clampf(x * .5 + (N - 1) * .5, 0.0, N - 1.001); var w := clampf(z * .5 + (N - 1) * .5, 0.0, N - 1.001)
	var i := int(u); var j := int(w); u -= i; w -= j; var k := j * N + i
	var b := h[k + 1]; var c := h[k + N]
	if u + w <= 1.0: var a := h[k]; return a + (b - a) * u + (c - a) * w
	var d := h[k + N + 1]; return d + (c - d) * (1.0 - u) + (b - d) * (1.0 - w)
func normal(x: float, z: float) -> Vector3:
	return Vector3(altura(x - 1.0, z) - altura(x + 1.0, z), 2.0, altura(x, z - 1.0) - altura(x, z + 1.0)).normalized()
func suelo(x: float, z: float, dy := 0.0) -> Vector3: return Vector3(x, altura(x, z) + dy, z)
func es_tierra(x: float, z: float) -> bool: return altura(x, z) > 0.05
func barco_cubierta_y() -> float: return (barco.position.y if barco else 0.0) + barco_cubierta_off
func sobre_barco(p: Vector3) -> bool: return absf(p.x) < barco_cubierta_x and absf(p.z) < barco_cubierta_z

# ---------- Cuevas: el mismo trazado que esculpió Blender decide por dónde se pasa ----------
func _hueco(q: Dictionary, p: Vector3) -> float: # distancia a la pared: negativa adentro
	var m := 1e9
	for k in q.hueco:
		var a := Vector3(k[0], k[1], k[2]); var v := Vector3(k[3], k[4], k[5]) - a
		var u := clampf((p - a).dot(v) / v.length_squared(), 0.0, 1.0)
		m = minf(m, p.distance_to(a + v * u) - lerpf(k[6], k[7], u))
	return m
func _roca(q: Dictionary, p: Vector3) -> float:
	var m := 1e9
	for r in q.roca:
		var e := Vector3(r[3], r[4], r[5]); var d := p - Vector3(r[0], r[1], r[2])
		var k0 := (d / e).length(); var k1 := (d / (e * e)).length()
		m = minf(m, k0 * (k0 - 1.0) / maxf(k1, .0001))
	return m
func _grad(f: Callable, q: Dictionary, p: Vector3) -> Vector3:
	var e := .12
	return Vector3(f.call(q, p + Vector3(e, 0, 0)) - f.call(q, p - Vector3(e, 0, 0)), f.call(q, p + Vector3(0, e, 0)) - f.call(q, p - Vector3(0, e, 0)), f.call(q, p + Vector3(0, 0, e)) - f.call(q, p - Vector3(0, 0, e))).normalized()
func cueva_de(p: Vector3) -> Dictionary:
	for q in cuevas:
		if Vector2(p.x, p.z).distance_to(q.c2) < q.radio + 8.0: return q
	return {}
func en_roca(p: Vector3, r: float) -> bool:
	var q := cueva_de(p)
	return not q.is_empty() and _hueco(q, p - q.o) > -r and _roca(q, p - q.o) < r
func saca_de_roca(p: Vector3, r: float) -> Vector3:
	var q := cueva_de(p)
	if q.is_empty(): return p
	for _i in 3:
		var l: Vector3 = p - q.o; var ph := _hueco(q, l) + r; var pr := r - _roca(q, l)
		if ph <= 0.0 or pr <= 0.0: break
		if ph < pr: p -= _grad(_hueco, q, l) * ph
		else: p += _grad(_roca, q, l) * pr
	return p
func dentro_de_cueva(p: Vector3) -> float: # 0 afuera, 1 adentro
	var q := cueva_de(p)
	if q.is_empty(): return 0.0
	var l: Vector3 = p - q.o
	return smoothstep(.5, 3.5, -_roca(q, l)) * smoothstep(1.0, -1.0, _hueco(q, l))
func boca_de(id: String) -> Array: # [punto, dirección hacia adentro]
	var q: Dictionary = Datos.de(cuevas, id); var k: Array = q.hueco[0]
	return [q.o + Vector3(q.boca[0], 0, q.boca[1]), Vector3(k[3] - k[0], 0, k[5] - k[2]).normalized()]

# ---------- Rejillas ----------
func _celda(x: float, z: float) -> Vector2i: return Vector2i(floori(x / CELDA), floori(z / CELDA))
func chocar(c: Vector3, r: float) -> void:
	var q := [c, r]; choques.append(q); var m := r + 8.0
	for i in range(_celda(c.x - m, 0).x, _celda(c.x + m, 0).x + 1):
		for j in range(_celda(0, c.z - m).y, _celda(0, c.z + m).y + 1):
			var k := Vector2i(i, j)
			if not rej_choques.has(k): rej_choques[k] = []
			rej_choques[k].append(q)
func choques_cerca(p: Vector3) -> Array: return rej_choques.get(_celda(p.x, p.z), [])
func basura_cerca(p: Vector3, r: float) -> Array:
	var res := []; var a := _celda(p.x - r, p.z - r); var b := _celda(p.x + r, p.z + r)
	for i in range(a.x, b.x + 1):
		for j in range(a.y, b.y + 1):
			for q in rej_basura.get(Vector2i(i, j), []):
				if q.vivo: res.append(q)
	return res
func zona_en(x: float, z: float) -> Dictionary:
	var mejor := {}; var dm := 1.25
	for q in Datos.ZONAS:
		var d: float = Vector2(x, z).distance_to(q.c) / q.r
		if d < dm: dm = d; mejor = q
	return mejor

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
func caja_de(n: String) -> AABB: return malla(n)[0].get_aabb()
func grupo(n: String, tr: Array, mat: Material = null, lejos := 80.0) -> MultiMeshInstance3D:
	if tr.is_empty(): return null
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
	m.visibility_range_end = lejos
	m.extra_cull_margin = 3.0
	add_child(m)
	return m

# Se arma por partes para que la pantalla de carga avance y nunca se congele.
func construir() -> void:
	caustica = load("res://texturas/caustica.png")
	vida.resize(MAPA * MAPA); meta_vida.resize(MAPA * MAPA); peso_total.resize(MAPA * MAPA); peso_limpio.resize(MAPA * MAPA); _bytes.resize(MAPA * MAPA)
	tex_vida = ImageTexture.create_from_image(Image.create_empty(MAPA, MAPA, false, Image.FORMAT_L8))
	_alturas()
	await _parte(.04, "Midiendo el fondo del mar")
	await _relieve()
	_agua(); _construcciones()
	await _parte(.34, "Amarrando el barco")
	_guardianes(); _cuevas_deco(); _ocultas()
	await _parte(.44, "Despertando a los guardianes")
	await _jardines()
	_basura()
	await _parte(.78, "Contando la basura, que es mucha")
	_micro(); _personas(); _pescadores(); _hallazgos()
	await _parte(.86, "Llamando a la gente de la isla")
	_criaturas(); _rescates()
	await _parte(.94, "Buscando a los animales")
func _parte(p: float, x: String) -> void:
	avance.emit(p, x)
	await get_tree().process_frame

func _mat_arena(cueva := 0.0, tinte := Color.WHITE) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/arena.gdshader")
	for k in ["arena", "caustica"]: mat.set_shader_parameter(k, load("res://texturas/%s.png" % k))
	mat.set_shader_parameter("relieve", load("res://texturas/arena_normal.png"))
	mat.set_shader_parameter("vida", tex_vida); mat.set_shader_parameter("lado", Datos.LADO)
	mat.set_shader_parameter("cueva", cueva); mat.set_shader_parameter("tinte", tinte)
	mat.set_shader_parameter("cuevas", cuevas.map(func(q): return Vector4(q.c[0], q.c[1], q.radio * .8, q.piso)))
	return mat
func _relieve() -> void:
	var mat := _mat_arena(); var n := 32; var nc := (N - 1) / n; var ini := -Datos.LADO * .5
	for cj in nc:
		for ci in nc:
			var v := PackedVector3Array(); var no := PackedVector3Array(); var ix := PackedInt32Array()
			v.resize((n + 1) * (n + 1)); no.resize((n + 1) * (n + 1)); var w := 0
			for j in n + 1:
				var gj := cj * n + j; var ja := maxi(gj - 1, 0) * N; var jb := mini(gj + 1, N - 1) * N
				for i in n + 1:
					var gi := ci * n + i; var y := h[gj * N + gi]
					v[w] = Vector3(ini + gi * 2.0, y, ini + gj * 2.0)
					no[w] = Vector3(h[gj * N + maxi(gi - 1, 0)] - h[gj * N + mini(gi + 1, N - 1)], 4.0, h[ja + gi] - h[jb + gi]).normalized(); w += 1
			for j in n:
				for i in n:
					var a := j * (n + 1) + i; var b := a + n + 1
					ix.append_array([a, a + 1, b, a + 1, b + 1, b])
			var ar := []; ar.resize(Mesh.ARRAY_MAX)
			ar[Mesh.ARRAY_VERTEX] = v; ar[Mesh.ARRAY_NORMAL] = no; ar[Mesh.ARRAY_INDEX] = ix
			var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar)
			var o := MeshInstance3D.new(); o.mesh = m; o.material_override = mat; o.visibility_range_end = 215.0; add_child(o)
		await _parte(.04 + .26 * (cj + 1.0) / nc, "Midiendo el fondo del mar")
	for q in cuevas:
		var o := pieza("cueva_" + q.id, q.o, 0, 1.0, _mat_arena(1.0, {"cristales": Color("#9fb4d6"), "manaties": Color("#b9b58e"), "luna": Color("#8a90c4")}[q.id]))
		o.visibility_range_end = 150.0

func mat_agua(tipo: int, p := {}) -> ShaderMaterial:
	var s := ShaderMaterial.new(); s.shader = load("res://shaders/agua.gdshader"); s.set_shader_parameter("tipo", tipo); s.set_shader_parameter("caustica", caustica)
	s.set_shader_parameter("vida", tex_vida); s.set_shader_parameter("lado", Datos.LADO)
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

func _muelle(isla: Vector2, k: String) -> Vector3:
	var dir := (Vector2.ZERO - isla).normalized(); var mp := isla + dir * 14.5
	var n := Node3D.new(); n.position = Vector3(mp.x, 0, mp.y); n.rotation.y = atan2(dir.x, dir.y); add_child(n)
	pieza("muelle", Vector3.ZERO, 0, 1.0, variante("muelle", {"usa_vida": 0.0})).reparent(n, false); muelles[k] = n
	return Vector3(mp.x, .65, mp.y)
func _construcciones() -> void:
	var limpio := {"usa_vida": 0.0}
	barco = Node3D.new(); add_child(barco)
	pieza("barco", Vector3.ZERO, 0, 1.0, variante("barco", limpio)).reparent(barco)
	chocar(Vector3(0, -6.2, 0), 2.8)
	pieza("canasta", Vector3(0, -5.6, 0), 0, 1.0, variante("canasta", limpio)).reparent(barco)
	isla_muelle_pos = _muelle(Datos.ISLA, "isla"); faro_muelle_pos = _muelle(Datos.FARO, "faro")
	var palma := variante("isla_palma", {"usa_vida": 0.0, "vaiven": .025})
	for pa in [[Datos.ISLA + Vector2(-7.2, -1.5), .4, 1.05], [Datos.ISLA + Vector2(3.4, -6.2), 2.5, .92], [Datos.ISLA + Vector2(-5.4, 6.2), 4.3, .85], [Datos.FARO + Vector2(6.8, 3.5), 1.2, .9], [Datos.FARO + Vector2(2.5, 8.2), 3.0, 1.0]]:
		var sp := suelo(pa[0].x, pa[0].y, -.05); pieza("isla_palma", sp, pa[1], pa[2], palma); chocar(sp + Vector3(0, 1.1, 0), .62)
	for ri in [[Datos.ISLA, -8.8, -5.2, 1.4, "roca_a"], [Datos.ISLA, 6.5, -8.4, 1.3, "roca_b"], [Datos.ISLA, -9.5, 4.8, 1.5, "roca_b"], [Datos.FARO, 8.8, -4.6, 1.8, "roca_a"], [Datos.FARO, -3.0, -10.4, 1.5, "roca_b"], [Datos.FARO, 11.0, 1.5, 1.4, "roca_b"]]:
		pieza(ri[4], suelo(ri[0].x + ri[1], ri[0].y + ri[2], -.35), azar.randf() * TAU, ri[3], variante(ri[4], limpio))
	# Taller de Inés y faro de Bruno
	var tp := suelo(Datos.ISLA.x - .8, Datos.ISLA.y - 1.4, -.12); var tg := atan2(-Datos.ISLA.x, -Datos.ISLA.y)
	pieza("taller", tp, tg, 1.05, variante("taller", limpio))
	for k in [-1.7, 0.0, 1.7]: chocar(tp + Basis(Vector3.UP, tg) * Vector3(k, .9, -.5), 1.25)
	var fp := suelo(Datos.FARO.x + 1.0, Datos.FARO.y - 1.0, -.25)
	pieza("faro", fp, atan2(-Datos.FARO.x, -Datos.FARO.y), 1.15, variante("faro", limpio)); chocar(fp + Vector3(0, 1.2, 0), 2.4)
	haz_faro = MeshInstance3D.new(); var hc := CylinderMesh.new(); hc.top_radius = .35; hc.bottom_radius = 5.0; hc.height = 46.0; hc.radial_segments = 24; hc.cap_top = false; hc.cap_bottom = false
	haz_faro.mesh = hc; haz_faro.material_override = mat_agua(8, {"fuerza": .22}); haz_faro.position = fp + Vector3(0, 12.0, 0); haz_faro.extra_cull_margin = 60; add_child(haz_faro)
	# El naufragio, las ruinas y las boyas
	var np := suelo(-128, 118, 1.0); var nb := Basis(Vector3.UP, .7) * Basis(Vector3.FORWARD, .2) * Basis(Vector3.RIGHT, -.06)
	var nau := pieza("naufragio", np, 0, 1.0, variante("naufragio", {"usa_vida": .5})); nau.basis = nb; nau.visibility_range_end = 130.0
	for k in [[-8.4, 1.0, 2.3], [-5.0, .2, 2.6], [5.6, .4, 2.6], [8.6, 2.6, 2.7]]: chocar(np + nb * Vector3(0, k[1], k[0]), k[2])
	bitacora = {"p": np + nb * Vector3(.2, .2, .4)}
	var ruina := {"usa_vida": .7}
	for k in [["arco", 28, -24, .5, 1.1], ["columna", 45, -29, .2, 1.0], ["columna", 30, -44, 1.4, .8], ["arco", -128, -78, 1.9, 1.2], ["columna", -148, -76, .4, 1.0], ["columna", -132, -92, 2.2, .9], ["arco", 36, -148, .2, 1.2], ["columna", 54, -158, 1.1, 1.0], ["arco", -104, 116, 2.5, 1.1], ["columna", 55, 72, .7, .9], ["columna", 71, 60, 2.0, .9], ["arco", 126, 128, -.8, 1.5], ["columna", 116, 134, .3, 1.3], ["columna", 134, 118, 1.8, 1.2]]:
		var q := pieza(k[0], suelo(k[1], k[2], -.3), k[3], k[4], variante(k[0], ruina)); q.visibility_range_end = 95.0
		if k[0] == "columna": chocar(q.position + Vector3(0, 1.7, 0), .7 * k[4]); chocar(q.position + Vector3(0, 3.0, 0), .7 * k[4])
		else: for s in [-3.0, 3.0]: chocar(q.position + q.basis * Vector3(s, 1.4, 0), .9)
	var mb := variante("boya", {"usa_vida": 0.0, "brillo": .18})
	for d in Datos.BOYAS:
		var n := pieza("boya", Vector3(d.p.x, 0, d.p.y), 0, 1.0, mb); n.visibility_range_end = 170.0
		boyas.append({"id": d.id, "d": d, "n": n, "p": Vector3(d.p.x, -2.4, d.p.y)})
	estaciones = [{"id": "barco", "nombre": "Tu barco", "p": Vector3(0, -3, 0), "llegada": Vector3(0, -3.5, 7)}, {"id": "isla", "nombre": "Isla Coralina", "p": isla_muelle_pos, "llegada": _frente_muelle(Datos.ISLA)}, {"id": "faro", "nombre": "Isla del Faro", "p": faro_muelle_pos, "llegada": _frente_muelle(Datos.FARO)}]
	for b in boyas: estaciones.append({"id": b.id, "nombre": b.d.nombre, "p": b.p, "llegada": b.p + Vector3(3.2, -1.5, 3.2)})
	var pp := suelo(Datos.PATO.x, Datos.PATO.y, -.25)
	pieza("pato", pp, 2.3, 1.0, variante("pato", limpio)); pato_pos = pp + Vector3(0, 2.4, 0); chocar(pp + Vector3(0, 2, 0), 2.2)
	var ap := suelo(Datos.ARCADE.x, Datos.ARCADE.y, -.1)
	pieza("arcade", ap, -.8, 1.3, variante("arcade", {"usa_vida": 0.0, "brillo": .3})); arcade_pos = ap + Vector3(0, 1.4, 0); chocar(ap + Vector3(0, 1.2, 0), .9)
func _frente_muelle(isla: Vector2) -> Vector3:
	var q := isla + (Vector2.ZERO - isla).normalized() * 26.0
	return Vector3(q.x, -.1, q.y)

# ---------- Guardianes de piedra ----------
func _guardianes() -> void:
	for d in Datos.MONUMENTOS:
		var raiz := Node3D.new(); raiz.position = suelo(d.p.x, d.p.y, -.12); raiz.rotation.y = d.giro; add_child(raiz)
		var esc_p := 1.35 if d.id == "ballena" else 1.0
		var ped := pieza("pedestal", Vector3.ZERO, 0, esc_p, variante("pedestal", {"usa_vida": 0.0, "interior": 1.0 if d.id in ["pulpo", "ballena"] else 0.0, "mugre": 1.0})); ped.reparent(raiz, false)
		var cj := caja_de(d.modelo); var esc: float = {"ballena": 6.2, "delfin": 4.2, "caballito": 3.4}.get(d.id, 3.6) / maxf(cj.size.x, maxf(cj.size.y, cj.size.z))
		var mat := variante(d.modelo, {"usa_vida": 0.0, "piedra": 1.0, "mugre": 1.0, "largo": maxf(1.0, cj.size.z * .5)})
		var est := pieza(d.modelo, Vector3(0, 1.36 * esc_p - cj.position.y * esc + .02, 0), 0, esc, mat)
		est.reparent(raiz, false)
		var alza: float = {"tortuga": -.8, "cangrejo": -.55, "delfin": -.42, "ballena": -.2}.get(d.id, 0.0) # se yergue para que se le vea la cara
		est.rotation.x = alza; est.position.y += cj.size.z * .5 * esc * sin(-alza) + (.35 if alza != 0.0 else 0.0)
		var alto := 1.36 * esc_p + cj.size.y * esc + cj.size.z * esc * sin(-alza)
		var costra := []
		for i in 7:
			var k: String = ["llanta", "bolsa", "anillos", "red", "botella", "bidon", "bolsa"][i]; var a := i * .9 + .3
			var o := pieza(k, Vector3(cos(a) * 1.35 * esc_p, 1.25 * esc_p + (i % 3) * alto * .22, sin(a) * 1.15 * esc_p), a * 3.0, 1.35, variante(k, {"usa_vida": 0.0})); o.rotation.x = a; o.reparent(raiz, false); costra.append(o)
		var aro := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2.ONE * 7.4 * esc_p; aro.mesh = pm
		aro.material_override = mat_agua(7, {"fase": 0.0, "fuerza": .5}); aro.position.y = .55; aro.visible = false; aro.visibility_range_end = 70.0; raiz.add_child(aro)
		var c := raiz.position + Vector3(0, alto * .5, 0)
		chocar(raiz.position + Vector3(0, .4, 0), 2.3 * esc_p); chocar(c + Vector3(0, .7, 0), 1.5 * esc_p)
		monumentos.append({"id": d.id, "d": d, "nodo": raiz, "estatua": est, "ped": ped, "mat": mat, "costra": costra, "aro": aro, "p": raiz.position + Vector3(0, 2.4, 0), "frente": raiz.basis.z, "alto": alto, "estado": 0})
func pinta_guardian(m: Dictionary, estado: int, ya := true) -> void: # 0 sucio, 1 tallado, 2 despierto
	m.estado = estado
	for o in m.costra: o.visible = estado == 0
	m.aro.visible = estado == 2; m.mat.set_shader_parameter("brillo", .55 if estado == 2 else 0.0)
	if ya: m.mat.set_shader_parameter("mugre", 1.0 if estado == 0 else 0.0); m.ped.material_override.set_shader_parameter("mugre", 1.0 if estado == 0 else 0.0)
	m.mat.set_shader_parameter("piedra", .72 if estado == 2 else 1.0)
func _cuevas_deco() -> void:
	for q in cuevas:
		var cr := []; var es := []; var co := []; azar.seed = hash(q.id)
		var rmax: float = q.radio; var max_cr: int = {"cristales": 26, "manaties": 14, "luna": 44}[q.id]; var max_co := 34 if q.id == "luna" else 14; var tope: float = 14.0 if q.id == "luna" else 7.0
		for i in 900:
			if cr.size() >= max_cr and es.size() >= 14 and co.size() >= max_co: break
			var l := Vector3(azar.randf_range(-1, 1) * rmax, 0, azar.randf_range(-1, 1) * rmax); var hh := _hueco(q, l + Vector3(0, .8, 0))
			if hh > -.5 or _roca(q, l) > -2.0: continue
			var libre := true
			for d in Datos.MONUMENTOS: libre = libre and d.p.distance_to(q.c2 + Vector2(l.x, l.z)) > 5.6
			if libre and hh > -2.6:
				var p := suelo(q.c[0] + l.x, q.c[1] + l.z); var b := Basis.from_euler(Vector3(azar.randf_range(-.3, .3), azar.randf() * TAU, azar.randf_range(-.3, .3))).scaled(Vector3.ONE * azar.randf_range(.8, 1.7) * (1.8 if q.id == "luna" else 1.0))
				if i % 3 == 0 and cr.size() < max_cr: cr.append(Transform3D(b, p - Vector3(0, .15, 0)))
				elif co.size() < max_co: co.append(Transform3D(b, p))
			if es.size() < 14: # colgadas del techo
				var y := 1.0
				while y < tope * 1.7 and _hueco(q, l + Vector3(0, y, 0)) < -.2: y += .4
				if y > 5.0: es.append(Transform3D(Basis(Vector3.UP, azar.randf() * TAU).scaled(Vector3.ONE * azar.randf_range(.8, 1.5)), q.o + l + Vector3(0, y + .35, 0)))
		var tono: float = {"cristales": 0.0, "manaties": -.9, "luna": .5}[q.id]
		mats_cueva[q.id] = variante("cristal", {"usa_vida": 0.0, "brillo": 1.0, "tono": tono, "interior": .4}); grupo("cristal", cr, mats_cueva[q.id], 70.0)
		grupo("coral_luz", co, variante("coral_luz", {"usa_vida": 0.0, "brillo": .85, "tono": tono, "interior": .5}), 70.0)
		grupo("estalactita", es, variante("estalactita", {"usa_vida": 0.0, "interior": 1.0}), 70.0)
	for d in Datos.MUROS:
		var b := boca_de(d.cueva); var luna: bool = d.cueva == "luna"
		var n := pieza("muro_basura", b[0] + Vector3(0, -.5, 0), atan2(b[1].x, b[1].z), 1.0, variante("muro_basura", {"usa_vida": 0.0, "brillo": .06})); n.scale = Vector3(1.9, 2.5, 1.5) if luna else Vector3(1.25, 1.55, 1.15); n.visibility_range_end = 90.0
		muros.append({"id": d.id, "d": d, "n": n, "p": b[0] + Vector3(0, 3.4 if luna else 2.4, 0), "vivo": true, "golpes": 0, "r": 6.4 if luna else 4.4, "esc": n.scale})

# ---------- Zonas ocultas (v0.4): arco de la Cueva de Cristal, pecio Estrella del Sur y Santuario ----------
func _ocultas() -> void:
	var em := SphereMesh.new(); em.radius = .09; em.height = .18; em.radial_segments = 10; em.rings = 6
	var mp := mat_agua(7, {"fase": 0.0, "fuerza": .92}); mp.render_priority = 6; em.material = mp
	var mat_peces := variante("dorado", {"usa_vida": 0.0, "nado": .09, "brillo": .65, "tono": -.45})
	for d in Datos.OCULTAS:
		var raiz := Node3D.new(); raiz.name = "Oculta_" + d.id; raiz.position = suelo(d.p.x, d.p.y, -.05); raiz.rotation.y = d.giro; add_child(raiz)
		var mm := pieza(d.modelo, Vector3.ZERO, 0.0, 1.0, variante(d.modelo, {"usa_vida": d.get("usa_vida", 0.0), "brillo": d.brillo})); mm.reparent(raiz, false); mm.visibility_range_end = 150.0
		for c in d.choques: chocar(raiz.transform * Vector3(c[0], c[1], c[2]), c[3]) # deja libres el túnel, el timón y el altar
		var p_int: Vector3 = raiz.transform * (d.int as Vector3)
		var fx := Node3D.new(); fx.position = p_int; add_child(fx)
		var halo := MeshInstance3D.new(); var hs := SphereMesh.new(); hs.radius = 1.45; hs.height = 2.9; hs.radial_segments = 16; hs.rings = 10
		var mh := mat_agua(7, {"fase": 0.0, "fuerza": .42}); mh.render_priority = 7; halo.mesh = hs; halo.material_override = mh; halo.visibility_range_end = 110.0
		var aro := MeshInstance3D.new(); var pa := PlaneMesh.new(); pa.size = Vector2(5, 5); aro.mesh = pa; aro.material_override = mh; aro.visibility_range_end = 110.0; halo.add_child(aro); fx.add_child(halo)
		var part := CPUParticles3D.new(); part.amount = 22; part.lifetime = 3.2; part.local_coords = false; part.randomness = .85; part.direction = Vector3.UP; part.spread = 48.0; part.gravity = Vector3(0, .9, 0)
		part.initial_velocity_min = .8; part.initial_velocity_max = 1.9; part.scale_amount_min = .6; part.scale_amount_max = 1.6; part.mesh = em; part.emitting = false; part.visible = false; part.visibility_range_end = 110.0; fx.add_child(part)
		var mmp := MultiMesh.new(); mmp.transform_format = MultiMesh.TRANSFORM_3D; mmp.mesh = malla("dorado")[0]; mmp.instance_count = 16
		var peces := MultiMeshInstance3D.new(); peces.multimesh = mmp; peces.material_override = mat_peces; peces.custom_aabb = AABB(Vector3.ONE * -16, Vector3.ONE * 32); peces.visibility_range_end = 105.0; peces.visible = false; fx.add_child(peces)
		ocultas[d.id] = {"id": d.id, "d": d, "nodo": raiz, "malla": mm, "p": raiz.position, "p_int": p_int, "halo": halo, "part": part, "peces": peces, "basura_ids": [], "luz": false}
func _basura_oculta(mats: Dictionary) -> void: # los 6 residuos de cada historia, puestos a mano
	for d in Datos.OCULTAS:
		var o: Dictionary = ocultas[d.id]; var zo: Dictionary = Datos.de(Datos.ZONAS, d.zona); var id: int = Datos.ZONAS.find(zo) * 1000 + 900
		for k in d.basura.size():
			var tipo: String = d.basura[k][0]; var w: Vector3
			if d.get("mundo", false): w = Vector3(d.basura[k][1].x, 0, d.basura[k][1].y)
			else: w = o.nodo.transform * (d.basura[k][1] as Vector3)
			var p := suelo(w.x, w.z, 1.85 if Datos.BASURA[tipo].has("flota") else .55)
			_agregar_basura(id + k, tipo, p, zo, mats[tipo], ""); basura[-1].oculta = d.id; o.basura_ids.append(id + k)
func progreso_oculta(id: String) -> Vector2i:
	var o: Dictionary = ocultas[id]; var n := 0
	for b in o.basura_ids: if not por_id[b].vivo: n += 1
	return Vector2i(n, o.basura_ids.size())
func iluminar_oculta(id: String, si: bool) -> void: # al completar su historia la zona se enciende
	var o: Dictionary = ocultas[id]; o.luz = si; o.part.visible = si; o.part.emitting = si; o.peces.visible = si
	o.malla.material_override.set_shader_parameter("brillo", maxf(.85, o.d.brillo + .45) if si else o.d.brillo)
	if o.d.has("cueva") and mats_cueva.has(o.d.cueva): mats_cueva[o.d.cueva].set_shader_parameter("brillo", 1.7 if si else 1.0)

# ---------- Jardines ----------
func _libre(x: float, z: float, m := 0.0) -> bool:
	var p := Vector2(x, z)
	if p.distance_to(Datos.PATO) <= 5.0 + m or p.distance_to(Datos.ISLA) <= 16.5 + m or p.distance_to(Datos.FARO) <= 16.5 + m or p.length() <= 6.5 + m or p.distance_to(Datos.ARCADE) <= 2.6 + m: return false
	if absf(x) < 5.0 and z > 6.0 and z < 40.0: return false # pasillo de salida
	for d in Datos.MONUMENTOS:
		if p.distance_to(d.p) <= 6.5 + m: return false
	for r in Datos.RESCATES:
		if not r.get("en_superficie", false) and p.distance_to(r.pos2) <= 4.5 + maxf(m, 0.0): return false
	for q in cuevas:
		if p.distance_to(q.c2) < q.radio + 9.0 and (_roca(q, Vector3(x - q.c[0], 1.0, z - q.c[1])) < 1.5 + m or _hueco(q, Vector3(x - q.c[0], 1.5, z - q.c[1])) < 1.0 + m): return false
	for d in Datos.OCULTAS:
		if p.distance_to(d.p) <= (9.0 if d.has("cueva") else 11.0) + m: return false
	var nx := p - Vector2(-128, 118)
	return nx.length() > 13.0 + m or absf(nx.rotated(.7).x) > 4.5 + m
func _tr(x: float, z: float, a: float, b: float, hunde := .12, inclina := .16) -> Transform3D:
	var e := azar.randf_range(a, b); var n := normal(x, z).lerp(Vector3.UP, .6).normalized()
	var ba := Basis(Quaternion(Vector3.UP, n)) * Basis.from_euler(Vector3(azar.randf_range(-inclina, inclina), azar.randf() * TAU, azar.randf_range(-inclina, inclina)))
	return Transform3D(ba.scaled(Vector3.ONE * e), suelo(x, z, -hunde * e))
func _jardines() -> void:
	azar.seed = 515
	var sp := variante("pasto", {"vaiven": .16}); var sk := variante("alga", {"vaiven": .07}); var ske := variante("kelp", {"vaiven": .035, "usa_vida": .6})
	var tonos := {}
	for k in ["coral_rama", "coral_cerebro", "coral_abanico", "coral_tubos", "anemona"]:
		tonos[k] = []; var vv: float = {"coral_abanico": .03, "anemona": .07}.get(k, 0.0)
		for v in [0.0, .55, -.6, 1.3]: tonos[k].append(variante(k, {"vaiven": vv, "tono": v}))
		tonos[k].append(variante(k, {"vaiven": vv, "tono": -1.5, "brillo": .75, "usa_vida": .35})) # lo profundo brilla
	var c: Array = [Vector2(17, -21), Vector2(-14, 12), Vector2(14, 27), Vector2(-11, -22), Vector2(49, 66), Vector2(67, 52), Vector2(54, 47)]
	var cuantos := {"bahia": 9, "jardin": 17, "pradera": 10, "pato": 5, "hoya": 5, "faro": 6, "bosque": 14, "banco": 9, "grutas": 9, "naufragio": 9, "fosa": 13, "pecio_sur": 5, "santuario": 5}
	for zo in Datos.ZONAS:
		var ya := 0
		for i in 240:
			if ya >= cuantos.get(zo.id, 0): break
			var q: Vector2 = zo.c + Vector2.from_angle(azar.randf() * TAU) * sqrt(azar.randf()) * zo.r * 1.12
			if _libre(q.x, q.y, 3.5) and altura(q.x, q.y) < -5.0 and c.all(func(o): return o.distance_to(q) > 8.5): c.append(q); ya += 1
	for i in 1500: # y también entre una zona y otra
		if c.size() >= 160: break
		var q := Vector2.from_angle(azar.randf() * TAU) * sqrt(azar.randf()) * 246.0
		if _libre(q.x, q.y, 4.0) and altura(q.x, q.y) < -5.0 and c.all(func(o): return o.distance_to(q) > 21.0): c.append(q)
	var estrellas := [[], [], []]; var ig := 0
	for g in c:
		ig += 1
		if ig % 20 == 0: await _parte(.44 + .30 * ig / c.size(), "Sembrando corales y algas")
		var fondo := altura(g.x, g.y); var hondo := fondo < -26.0; var zid: String = zona_en(g.x, g.y).get("id", ""); var bosque := zid == "bosque"; var pradera := zid == "pradera" or zid == "pato"
		var l := {"roca_a": [], "roca_b": [], "coral_rama": [], "coral_cerebro": [], "coral_abanico": [], "coral_tubos": [], "anemona": [], "pasto": [], "alga": [], "kelp": [], "coral_luz": []}
		for i in azar.randi_range(2, 4):
			var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * azar.randf() * 3.4; var e := azar.randf_range(1.5, 3.6) * (1.35 if fondo < -50.0 else 1.0)
			if not _libre(p.x, p.y, e * .6): continue
			l["roca_a" if i % 2 else "roca_b"].append(_tr(p.x, p.y, e, e, .22)); chocar(suelo(p.x, p.y, e * .15), e * .82)
		var tipos: Array = ["coral_rama", "coral_cerebro", "coral_abanico", "coral_tubos", "coral_rama", "coral_abanico"]; tipos.shuffle()
		for i in azar.randi_range(3, 6) if bosque or pradera else azar.randi_range(11, 17):
			var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (1.6 + azar.randf() * 5.2)
			if _libre(p.x, p.y): l["coral_luz" if fondo < -50.0 and i % 2 else tipos[i % 4]].append(_tr(p.x, p.y, .75, 1.9))
		if azar.randf() < .5 and not hondo and _libre(g.x + 4.5, g.y + 1.0): l.anemona.append(_tr(g.x + 4.5, g.y + 1.0, .8, 1.3))
		for i in 26 if pradera else 5 if hondo else 13:
			var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (2.0 + azar.randf() * (9.0 if pradera else 6.5))
			if _libre(p.x, p.y): l.pasto.append(_tr(p.x, p.y, .7, 1.6))
		if bosque:
			for i in 11:
				var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (1.5 + azar.randf() * 7.0)
				if _libre(p.x, p.y): l.kelp.append(_tr(p.x, p.y, 1.0, 1.65, .02, .04))
		elif hondo or azar.randf() < .4:
			for i in 9:
				var p: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (3.0 + azar.randf() * 5.0)
				if _libre(p.x, p.y): l.alga.append(_tr(p.x, p.y, 1.0, 1.9, .05, .05))
		if not hondo and azar.randf() < .7:
			var ep: Vector2 = g + Vector2.from_angle(azar.randf() * TAU) * (2.0 + azar.randf() * 4.5)
			if _libre(ep.x, ep.y): estrellas[azar.randi() % 3].append(_tr(ep.x, ep.y, .8, 1.3, -.02, .05))
		for k in l:
			var mat = sp if k == "pasto" else sk if k == "alga" else ske if k == "kelp" else tonos[k][4 if hondo else azar.randi() % 4] if tonos.has(k) else null
			if k == "coral_luz" and not l[k].is_empty(): mat = variante(k, {"usa_vida": .3, "brillo": .8, "tono": azar.randf_range(-.8, .8)})
			grupo(k, l[k], mat, 42.0 if k in ["pasto", "alga"] else 82.0 if k.begins_with("roca") or k == "kelp" else 62.0)
	for isla in [Datos.ISLA, Datos.FARO]:
		for i in 12:
			var ep: Vector2 = isla + Vector2.from_angle(azar.randf() * TAU) * azar.randf_range(14.5, 22.0)
			if altura(ep.x, ep.y) < -.5: estrellas[i % 3].append(_tr(ep.x, ep.y, .85, 1.35, -.02, .05))
	for i in 3:
		var por := {}
		for q in estrellas[i]:
			var k := _celda(q.origin.x * .2, q.origin.z * .2)
			if not por.has(k): por[k] = []
			por[k].append(q)
		var me := variante("estrella", {"tono": [0.0, .7, -.55][i], "usa_vida": .45})
		for k in por: grupo("estrella", por[k], me, 60.0)
	# Piezas sueltas para que la arena no se sienta vacía, agrupadas por celdas para poder ocultarlas de lejos.
	var suelto := {}
	for i in 1500:
		var q := Vector2.from_angle(azar.randf() * TAU) * (9.0 + sqrt(azar.randf()) * 240.0)
		if not _libre(q.x, q.y, 1.0) or altura(q.x, q.y) > -2.0: continue
		var k: String = ["pasto", "pasto", "pasto", "roca_a", "coral_rama", "roca_b", "coral_cerebro", "coral_tubos"][i % 8]; var cl := "%s|%d|%d" % [k, floori(q.x / 58.0), floori(q.y / 58.0)]
		if not suelto.has(cl): suelto[cl] = []
		suelto[cl].append(_tr(q.x, q.y, .35, .8) if k.begins_with("roca") else _tr(q.x, q.y, .6, 1.3))
	for cl in suelto:
		var k: String = cl.split("|")[0]; grupo(k, suelto[cl], sp if k == "pasto" else tonos[k][absi(int(cl.split("|")[1]) + int(cl.split("|")[2])) % 4] if tonos.has(k) else null, 40.0 if k == "pasto" else 74.0 if k.begins_with("roca") else 56.0)

# ---------- Basura ----------
func _choca_suelo(p: Vector3) -> bool:
	for q in choques_cerca(p):
		if p.distance_to(q[0]) < q[1] + .7: return true
	return en_roca(p, 1.2)
func _agregar_basura(id: int, tipo: String, p: Vector3, zo: Dictionary, mat: Material, donde: String) -> void:
	var d: Dictionary = Datos.BASURA[tipo]; var m := pieza(tipo, p, azar.randf() * TAU, d.esc, mat)
	if donde == "sup": m.rotation.x = azar.randf_range(-.12, .12); m.rotation.z = azar.randf_range(-.12, .12)
	elif donde == "playa": m.rotation.x = azar.randf_range(-.18, .22); m.rotation.z = azar.randf_range(-.22, .22)
	elif not d.has("flota"): m.rotation.x = azar.randf_range(.2, 1.05); m.rotation.z = azar.randf_range(-.4, .4)
	m.visibility_range_end = 50.0
	var q := {"id": id, "tipo": tipo, "p": p, "nodo": m, "vivo": true, "va": 0.0, "valor": d.valor * int(zo.valor), "esc": d.esc, "en_superficie": donde == "sup", "en_tierra": donde == "playa", "zona": zo.id, "peso": 1.0, "cueva": ""}
	var cu := cueva_de(p)
	if not cu.is_empty() and _hueco(cu, p - cu.o) < 0.0 and _roca(cu, p - cu.o) < 0.0: q.cueva = "muro_" + cu.id # tras la barrera
	basura.append(q); por_id[id] = q; var c := _celda(p.x, p.z)
	if not rej_basura.has(c): rej_basura[c] = []
	rej_basura[c].append(q)
func _basura() -> void:
	var mats := {}; var fijo := {}
	for k in Datos.BASURA:
		mats[k] = variante(k, {"usa_vida": 0.0, "brillo": .16, "flota": .14 if Datos.BASURA[k].has("superficie") or Datos.BASURA[k].has("flota") else .06})
		fijo[k] = variante(k, {"usa_vida": 0.0, "brillo": .16})
	var facil := []; var todo := []
	for k in Datos.BASURA:
		for _j in Datos.BASURA[k].frec: todo.append(k); if not Datos.BASURA[k].has("herramienta"): facil.append(k)
	var iz := 0
	for zo in Datos.ZONAS:
		azar.seed = 9100 + iz; var id := iz * 1000; iz += 1
		if zo.id == "bahia": # las primeras van justo al frente
			for it in [[.6, 20.0, "bolsa", -10.3], [-.8, 25.5, "bolsa", -11.2], [1.2, 31.0, "lata", -12.6], [-1.4, 37.0, "botella", -13.8]]:
				var p := suelo(it[0], it[1], .55)
				if it[3] != null: p.y = maxf(p.y, it[3])
				_agregar_basura(id, it[2], p, zo, mats[it[2]], ""); id += 1
		var tipos: Array = facil if zo.id in ["bahia", "isla"] else todo
		for parte in [["", zo.basura[0]], ["sup", zo.basura[1]], ["playa", zo.basura[2]]]:
			var donde: String = parte[0]; var falta: int = parte[1] - (id % 1000 if donde == "" else 0); var manchas := []
			for k in maxi(1, ceili(falta / (9.0 if donde == "" else 7.0))): manchas.append(zo.c + Vector2.from_angle(azar.randf() * TAU) * sqrt(azar.randf_range(.02, 1.0)) * zo.r * .95)
			for i in falta * 60:
				if falta <= 0: break
				var q: Vector2 = manchas[i % manchas.size()] + Vector2(azar.randfn(0, 1), azar.randfn(0, 1)) * (4.6 if donde == "" else 3.6)
				if donde == "playa": q = zo.c + Vector2.from_angle(azar.randf() * TAU) * azar.randf_range(7.0, 12.5)
				var ay := altura(q.x, q.y); var tipo: String = tipos[azar.randi() % tipos.size()]; var d: Dictionary = Datos.BASURA[tipo]; var p := suelo(q.x, q.y, .5)
				if q.length() > Datos.LIMITE - 6.0: continue
				if donde == "sup":
					if ay > -1.0 or q.length() < 6.5: continue
					tipo = Datos.SUPERFICIE[azar.randi() % Datos.SUPERFICIE.size()]; p = Vector3(q.x, azar.randf_range(-.18, .04), q.y)
				elif donde == "playa":
					if ay < .22 or _choca_suelo(suelo(q.x, q.y, .6)) or Vector2(q.x - isla_muelle_pos.x, q.y - isla_muelle_pos.z).length() < 4.0 or Vector2(q.x - faro_muelle_pos.x, q.y - faro_muelle_pos.z).length() < 4.0: continue
					tipo = Datos.PLAYA[azar.randi() % Datos.PLAYA.size()]; p.y = ay + .24
				else:
					if ay > -1.5: continue
					if d.has("flota"): p.y = minf(ay + azar.randf_range(1.2, 4.6), -1.5)
					if _choca_suelo(p): continue
				_agregar_basura(id, tipo, p, zo, fijo[tipo] if donde == "playa" else mats[tipo], donde); id += 1; falta -= 1
		var mm := variante("monton", {"usa_vida": 0.0, "brillo": .05}); var hechos := 0
		for i in 300:
			if hechos >= zo.montones: break
			var q: Vector2 = zo.c + Vector2.from_angle(azar.randf() * TAU) * sqrt(azar.randf()) * zo.r * .9; var p := suelo(q.x, q.y, -.1)
			if p.y > -2.5 or not _libre(q.x, q.y, -1.0) or _choca_suelo(p + Vector3(0, .8, 0)) or montones.any(func(o): return o.p.distance_to(p) < 9.0): continue
			var e := azar.randf_range(1.0, 1.55); var n := pieza("monton", p, azar.randf() * TAU, e, mm); n.visibility_range_end = 66.0
			montones.append({"id": "%s_%d" % [zo.id, hechos], "p": p + Vector3(0, .7 * e, 0), "n": n, "vivo": true, "golpes": 0, "esc": e, "zona": zo.id, "valor": 14 * int(zo.valor), "peso": 5.0}); hechos += 1
	_basura_oculta(mats)
	for q in basura + montones: _pesa(q, func(j, w): peso_total[j] += w)
func _micro() -> void: # tapitas, popotes y manchas flotantes: se encogen solas donde el mar ya está limpio
	azar.seed = 77; var md := variante("desechos", {"usa_vida": 0.0, "encoge": 1.0, "flota": .05}); var mb := variante("balsa", {"usa_vida": 0.0, "encoge": 1.0, "flota": .08}); var por := {}
	for zo in Datos.ZONAS:
		for i in 95:
			var q: Vector2 = zo.c + Vector2.from_angle(azar.randf() * TAU) * sqrt(azar.randf()) * zo.r * 1.1; var ay := altura(q.x, q.y)
			if ay > -.6: continue
			var alto := azar.randf_range(.02, .1) if i % 3 else azar.randf_range(1.0, minf(9.0, -ay - .5))
			if en_roca(Vector3(q.x, ay + alto + .5, q.y), .6): continue
			var k := _celda(q.x * .55, q.y * .55)
			if not por.has(k): por[k] = []
			por[k].append(Transform3D(Basis.from_euler(Vector3(0, azar.randf() * TAU, 0) if i % 3 else Vector3(azar.randf(), azar.randf(), azar.randf()) * TAU).scaled(Vector3.ONE * azar.randf_range(1.0, 2.1)), Vector3(q.x, ay + alto, q.y)))
		if zo.basura[1] > 0:
			for i in 2:
				var q: Vector2 = zo.c + Vector2.from_angle(azar.randf() * TAU) * azar.randf_range(.35, .9) * zo.r
				if altura(q.x, q.y) < -1.2 and q.length() > 13.0: pieza("balsa", Vector3(q.x, -.12, q.y), azar.randf() * TAU, azar.randf_range(1.0, 1.7), mb).visibility_range_end = 100.0
	for k in por: grupo("desechos", por[k], md, 34.0)

# ---------- "Vida": el color vuelve donde limpias ----------
func _pesa(q: Dictionary, f: Callable) -> void:
	var c := Vector2(q.p.x, q.p.z) / Datos.LADO * MAPA + Vector2.ONE * (MAPA * .5 - .5)
	for y in range(maxi(0, int(c.y) - 8), mini(MAPA, int(c.y) + 9)):
		for x in range(maxi(0, int(c.x) - 8), mini(MAPA, int(c.x) + 9)): f.call(y * MAPA + x, q.peso * exp(-c.distance_squared_to(Vector2(x, y)) / 9.0))
func calcular_vida(ya := false) -> void:
	peso_limpio.fill(0.0); var n := 0
	for q in basura + montones:
		if not q.vivo: _pesa(q, func(j, w): peso_limpio[j] += w); n += 1
	global_limpio = float(n) / maxf(1.0, basura.size() + montones.size())
	_meta(Rect2i(0, 0, MAPA, MAPA), ya)
func limpiar(q: Dictionary) -> void: # solo recalcula las celdas de alrededor: cuesta igual al principio que al final
	_pesa(q, func(j, w): peso_limpio[j] += w)
	var c := Vector2i(Vector2(q.p.x, q.p.z) / Datos.LADO * MAPA + Vector2.ONE * (MAPA * .5 - .5))
	_meta(Rect2i(c - Vector2i(8, 8), Vector2i(17, 17)).intersection(Rect2i(0, 0, MAPA, MAPA)), false)
func _meta(r: Rect2i, ya: bool) -> void:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var i := y * MAPA + x; meta_vida[i] = lerpf(maxf(.06, canto), 1.0, minf(1.0, (peso_limpio[i] + .35 * global_limpio) / (peso_total[i] + .35) * 1.12))
	_sucio = r if _sucio.size == Vector2i.ZERO else _sucio.merge(r); animando = 2.2
	if ya: vida = meta_vida.duplicate(); _subir(); animando = 0.0
func _subir() -> void:
	for y in range(_sucio.position.y, _sucio.end.y):
		for x in range(_sucio.position.x, _sucio.end.x): _bytes[y * MAPA + x] = int(clampf(vida[y * MAPA + x], 0, 1) * 255)
	tex_vida.update(Image.create_from_data(MAPA, MAPA, false, Image.FORMAT_L8, _bytes))
func vida_en(x: float, z: float) -> float:
	var u := clampf((x / Datos.LADO + .5) * MAPA - .5, 0.0, MAPA - 1.001); var w := clampf((z / Datos.LADO + .5) * MAPA - .5, 0.0, MAPA - 1.001); var i := int(u); var j := int(w); u -= i; w -= j; var k := j * MAPA + i
	return lerpf(lerpf(vida[k], vida[k + 1], u), lerpf(vida[k + MAPA], vida[k + MAPA + 1], u), w)
func progreso_zonas() -> Array:
	var cont := {}
	for z in Datos.ZONAS: cont[z.id] = [0, 0]
	for q in basura + montones:
		cont[q.zona][0] += 1
		if not q.vivo: cont[q.zona][1] += 1
	return Datos.ZONAS.map(func(z): return {"id": z.id, "nombre": z.nombre, "c": z.c, "total": cont[z.id][0], "limpio": cont[z.id][1], "pct": int(floor(100.0 * cont[z.id][1] / maxf(1.0, cont[z.id][0])))})

# ---------- Gente, flota y hallazgos ----------
func _personas() -> void:
	var tg := atan2(-Datos.ISLA.x, -Datos.ISLA.y); var b := Basis(Vector3.UP, tg)
	var lugares := {"ines": [Datos.ISLA + Vector2(-.8, -1.4) + _v2(b * Vector3(2.7, 0, 3.0)), tg, 1.0], "bruno": [Datos.FARO + Vector2(-3.4, 2.4), atan2(-Datos.FARO.x, -Datos.FARO.y), 1.0], "barrales": [Datos.FARO + Vector2(-9.0, 5.0), atan2(-Datos.FARO.x, -Datos.FARO.y) + .3, 1.0]}
	for k in lugares:
		var n := personaje(k); n.position = suelo(lugares[k][0].x, lugares[k][0].y); n.rotation.y = lugares[k][1]; add_child(n); gente[k] = {"id": k, "n": n, "anim": n.find_children("*", "AnimationPlayer", true, false)[0], "giro": n.rotation.y}
	var li := personaje("lia"); li.position = Vector3(-.85, barco_cubierta_off, .3); li.rotation.y = .5; barco.add_child(li); gente["lia"] = {"id": "lia", "n": li, "anim": li.find_children("*", "AnimationPlayer", true, false)[0], "giro": .5}
	for k in gente: _animar_si(gente[k].n, "quieto")
func _v2(v: Vector3) -> Vector2: return Vector2(v.x, v.z)
func pos_gente(k: String) -> Vector3: return gente[k].n.global_position
func habla(k: String) -> void: # solo quien tiene la palabra mueve las manos
	for g in gente:
		var a: AnimationPlayer = gente[g].anim; var q := "hablar" if g == k else "quieto"
		if a.has_animation(q) and a.current_animation != q: a.play(q, .25)
func _pescadores() -> void:
	for d in Datos.FLOTA:
		var n := Node3D.new(); n.position = Vector3(d.p.x, 0, d.p.y); n.rotation.y = d.giro; add_child(n)
		pieza("pesquero", Vector3.ZERO, 0, 1.0, variante("pesquero", {"usa_vida": 0.0})).reparent(n, false)
		var pts := {}
		for k in Datos.SABOTAJES:
			var o: Vector3 = Datos.SABOTAJES[k].off; var p: Vector3 = n.transform * o; var m: Node3D
			if k == "jaula": p = suelo(p.x, p.z, .05); m = pieza("jaula", p, d.giro, 1.4, variante("jaula", {"usa_vida": 0.0, "brillo": .12})); var pz := pieza("dorado", Vector3(0, .55, 0), .7, .5, variante("dorado", {"usa_vida": 0.0, "nado": .12})); pz.reparent(m, false); p.y += 1.0
			elif k == "red": m = pieza("trampa_red", p, 0, 2.3, variante("trampa_red", {"usa_vida": 0.0, "brillo": .15}))
			else: m = Node3D.new(); m.position = p; add_child(m)
			pts[k] = {"id": k, "p": p, "m": m, "hecho": false}
		var luz := MeshInstance3D.new(); var c := CylinderMesh.new(); c.top_radius = .5; c.bottom_radius = 4.6; c.height = 20.0; c.radial_segments = 28; c.cap_top = false; c.cap_bottom = false
		luz.mesh = c; luz.material_override = mat_agua(8, {"fuerza": .55}); luz.visibility_range_end = 110.0; luz.extra_cull_margin = 8.0; add_child(luz)
		flota.append({"id": d.id, "d": d, "n": n, "pts": pts, "luz": luz, "lp": Vector2.ZERO, "fuera": false, "t_ir": -1.0, "f": flota.size() * 2.1})
func echa_barco(q: Dictionary, ya := false) -> void:
	q.fuera = true; q.luz.visible = false; q.t_ir = 0.0
	for k in q.pts: q.pts[k].hecho = true; q.pts[k].m.visible = false
	if ya: q.n.visible = false; q.t_ir = 99.0
func visto_por_flota(p: Vector3) -> float: # 0 a salvo, 1 en pleno reflector
	var m := 0.0
	for q in flota:
		if q.fuera or p.y > -.2 : continue
		var r := lerpf(.6, 4.6, clampf(-p.y / 20.0, 0, 1)) + .3; m = maxf(m, 1.0 - smoothstep(r * .75, r, Vector2(p.x, p.z).distance_to(q.lp)))
	return m
func _hallazgos() -> void:
	var m := variante("mensaje", {"usa_vida": 0.0, "brillo": .55, "flota": .1})
	for i in Datos.MENSAJES.size():
		var p: Vector2 = Datos.MENSAJES[i].p; var q := suelo(p.x, p.y, .9); var n := pieza("mensaje", q, i * 1.3, 1.5, m); n.rotation.z = .5; n.visibility_range_end = 60.0; mensajes.append({"i": i, "p": q, "n": n})
	var o := pieza("mensaje", bitacora.p, .4, 1.9, variante("mensaje", {"usa_vida": 0.0, "brillo": .9, "tono": .4})); o.visibility_range_end = 60.0; bitacora.n = o

# ---------- Criaturas ----------
const NADO := { # cómo se mueve cada especie, sin esqueleto: lo hace el shader
	"payaso": {"nado": .09}, "dorado": {"nado": .09}, "cirujano": {"nado": .07}, "loro": {"nado": .08}, "globo": {"nado": .05, "ritmo": 11.0}, "leon": {"nado": .05, "ritmo": 3.5},
	"morena": {"nado": .17, "ritmo": 3.2, "largo": 1.0}, "martillo": {"nado": .2, "ritmo": 3.4, "largo": 1.5}, "delfin": {"ondula": .16, "ritmo": 5.0, "largo": 1.3}, "ballena": {"ondula": .55, "ritmo": 1.3, "largo": 4.6, "aletea": .25},
	"manati": {"ondula": .12, "ritmo": 2.4, "largo": 1.2}, "foca": {"nado": .1, "ritmo": 4.5}, "gaviota": {"aletea": .3, "ritmo": 5.0, "largo": .7}, "tortuga": {"aletea": .34, "ritmo": 2.4, "largo": .95},
	"rape": {"nado": .06, "ritmo": 3.0}, "calamar": {"ondula": .1, "ritmo": 2.2, "largo": 1.4}, "nautilo": {"flota": .1}, "langosta": {}, "cangrejo": {}, "caballito": {"flota": .08}}
func animal(id: String, extra := {}) -> Node3D:
	if NADO.has(id): var m := {"usa_vida": 0.0}; m.merge(NADO[id]); m.merge(extra, true); var o := pieza(id, Vector3.ZERO, 0, 1.0, variante(id, m)); o.extra_cull_margin = 3.0; return o
	var n := personaje(id, extra); add_child(n); _animar_si(n, "nadar", .7); return n
func _bicho(id: String, modo: String, c: Vector3, R: float, v: float, f := 0.0, esc := 1.0, o := {}) -> void:
	var n := animal(id, o.get("mat", {})); n.scale = Vector3.ONE * esc; n.position = c
	var q := {"id": id, "modo": modo, "n": n, "c": c, "R": R, "v": v, "f": f, "esc": esc, "ay": o.get("ay", .5), "vy": o.get("vy", .5), "min_h": o.get("min_h", 1.4), "bank": o.get("bank", 0.0), "mira": 0.0, "si": Datos.CRIATURAS[id].get("si", []), "aqui": true}
	if o.has("si"): q.si = o.si
	criaturas.append(q)
func _sobre(x: float, z: float, dy: float) -> Vector3: return suelo(x, z, dy)
func _criaturas() -> void:
	azar.seed = 31
	for td in [[Vector3(-2, -8.5, -6), 21.0, .11, 0.0], [Vector3(36, -9.0, -26), 17.5, .10, 2.2], [Vector3(-10, -8, 24), 12.0, .12, 4.0]]: _bicho("tortuga", "orbita", td[0], td[1], td[2], td[3], 1.25, {"ay": 1.2, "min_h": 2.6, "bank": -.12})
	for ap in [Vector2(10, -19), Vector2(-18, 8), Vector2(22, -40), Vector2(-52, 30)]:
		var a := suelo(ap.x, ap.y, -.1); pieza("anemona", a, azar.randf() * TAU, 1.85, variante("anemona", {"vaiven": .05})).visibility_range_end = 80.0
		for i in 3: _bicho("payaso", "orbita", a + Vector3(0, 2.35 + i * .35, 0), .75 + i * .75, .8 - i * .15, i * 2.1, .8 if i == 0 else .55, {"ay": .25, "vy": .8, "min_h": 1.2})
	for q in [[30, -30, 7.0, 3.2], [44, -42, 6.0, 2.4], [24, -48, 8.0, 3.0], [52, -28, 6.5, 2.6]]: _bicho("loro", "orbita", _sobre(q[0], q[1], q[3]), q[2], .24, q[0], 1.15)
	for q in [[40, -47, 3.0], [27, -33, 2.6]]: _bicho("leon", "orbita", _sobre(q[0], q[1], 2.4), q[2], .16, q[0], 1.2, {"ay": .3})
	for q in [[-66, 26, 4.0], [-54, 6, 3.4], [-78, 10, 4.2]]: _bicho("globo", "orbita", _sobre(q[0], q[1], 2.6), q[2], .2, q[0], .95)
	for q in [[Vector3(-60, -9.0, 14), 18.5, .09, 0.0], [Vector3(-70, -9.5, 44), 17.0, .10, 3.1], [Vector3(20, -10, -130), 22.0, .08, 1.0]]: _bicho("mantarraya", "orbita", q[0], q[1], q[2], q[3], 1.0, {"ay": 1.4, "vy": .45, "min_h": 3.2, "bank": -.22})
	for q in [[-128, -64], [-146, -88], [-150, -60], [-124, -84]]: _bicho("caballito", "caballito", _sobre(q[0], q[1], 1.9), 2.0, .35, q[1], 1.35)
	for i in 4: _bicho("manati", "orbita", Vector3(-142, -12.5 - i % 2 * 1.5, -62), 11.0 + i * 4.5, .07, i * 1.4, 1.75 if i < 3 else 1.0, {"ay": .8, "vy": .3, "min_h": 2.2})
	for i in 3: _bicho("foca", "orbita", Vector3(Datos.FARO.x, -3.6 - i, Datos.FARO.y), 25.0 + i * 2.5, .16 - i * .02, i * 2.0, 1.4, {"ay": 1.6, "vy": .9, "min_h": 1.6, "bank": -.2})
	for q in [[116, 18, 2.4], [70, 4, 4.0]]: _bicho("pulpo", "pulpo", _sobre(q[0], q[1], 1.4), q[2], .22, q[0])
	for q in [[92, -6, 3.5], [88, 28, 4.0], [104, 38, 3.4]]: _bicho("morena", "orbita", _sobre(q[0], q[1], 1.6), q[2], .2, q[0], 1.3, {"ay": .35})
	for i in 4: _bicho("delfin", "delfin", Vector3(-4, -.6, 10), 19.0 + i * 2.0, .22, i * .45, 1.15)
	for i in 3: _bicho("martillo", "orbita", Vector3(38, -11.0 - i * 2.0, -160), 16.0 + i * 5.0, .13 - i * .02, i * 2.2, 1.7, {"ay": 1.0, "min_h": 3.0, "bank": -.12})
	for i in 5: _bicho("medusa", "medusa", Vector3(Datos.HOYA.x + cos(i * 1.3) * 7.0, -24.0 - i * 3.0, Datos.HOYA.y + sin(i * 1.3) * 7.0), 3.0, .16, i * 1.4, 1.0 + i % 2 * .15, {"mat": {"brillo": .95, "flota": .06, "tono": [0.0, .85, -.7, .2, -.5][i]}})
	for i in 4: _bicho("medusa", "medusa", Vector3(136 + i * 9, -48.0 - i * 5.0, 132 + (i % 2) * 14), 4.0, .12, i * 1.9, 1.5, {"mat": {"brillo": 1.0, "flota": .06, "tono": .5 * i}})
	for i in 3: _bicho("nautilo", "orbita", Vector3(Datos.HOYA.x - 3 + i * 4, -30.0 - i * 2.5, Datos.HOYA.y + 6 - i * 5), 4.0, .14, i * 2.0, 1.25, {"ay": 1.2, "vy": .35, "mat": {"brillo": .15}})
	for q in [[-120, 110, 2.6], [-138, 124, 3.0], [-112, 118, 2.2], [-140, 106, 2.6]]: _bicho("langosta", "piso", Vector3(q[0], 0, q[1]), q[2], .35, q[0], 1.35)
	for q in [[136, 126, 5.0], [118, 142, 4.0]]: _bicho("rape", "orbita", _sobre(q[0], q[1], 3.4), q[2], .12, q[0], 1.6, {"ay": .6, "mat": {"brillo": .35}})
	for i in 2: _bicho("calamar", "orbita", Vector3(136, -52.0 - i * 9.0, 136), 20.0 + i * 6.0, .1, i * 3.0, 3.2, {"ay": 2.0, "vy": .3, "min_h": 5.0, "mat": {"brillo": .2}})
	for isla in [Datos.ISLA, Datos.FARO]:
		for i in 3: _bicho("cangrejo", "cangrejo", Vector3(isla.x, 0, isla.y), 8.6 + i * 1.1, .42, .3 + i * 2.1, 1.0)
		for i in 3: _bicho("gaviota", "gaviota", Vector3(isla.x, 9.5 + i * 2.2, isla.y), 14.0 + i * 4.0, .27 - i * .03, i * 2.4, 1.35)
	_bicho("cangrejo", "cangrejo", Vector3(-11, 0, 8), 2.4, .35, 1.2, 1.0)
	for i in 2: _bicho("gaviota", "gaviota", Vector3(0, 7.5 + i * 2.4, 0), 12.5 + i * 4.0, .28, i * 3.0, 1.35)
	_bicho("ballena", "orbita", Vector3(6, -8.5, 14), 34.0, .055, 0.0, 1.35, {"ay": 2.0, "vy": .22, "min_h": 4.5, "bank": -.06})
	_bicho("ballena", "orbita", Vector3(6, -6.5, 14), 27.5, .055, -.12, .42, {"ay": 1.8, "vy": .3, "min_h": 3.0, "bank": -.06})
	# Cardúmenes: [especie, x, z, si]
	for q in [["cirujano", 30, -26, ["jardin", 15]], ["dorado", 24, 18, []], ["dorado", -8, -16, []], ["loro", 46, -36, ["jardin", 35]], ["dorado", -70, 26, ["pradera", 12]], ["cirujano", -56, 18, ["pradera", 40]], ["dorado", 12, 30, ["bahia", 25]], ["cirujano", 20, -44, ["jardin", 45]], ["dorado", -40, 40, []], ["dorado", -132, -66, ["bosque", 15]], ["cirujano", -146, -82, ["bosque", 45]], ["dorado", 40, -164, ["flota", 1]], ["cirujano", 56, -150, ["flota", 3]], ["dorado", 88, 14, ["grutas", 15]], ["cirujano", 80, 0, ["grutas", 45]], ["dorado", -124, 112, ["naufragio", 20]], ["loro", -110, 126, ["naufragio", 50]], ["dorado", 112, -100, ["faro", 15]], ["dorado", -72, 62, ["pato", 20]]]:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = malla(q[0])[0]; mm.instance_count = 16
		var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.material_override = variante(q[0], {"usa_vida": 0.0, "nado": .09}); o.custom_aabb = AABB(Vector3.ONE * -24, Vector3.ONE * 48); o.visibility_range_end = 85; add_child(o)
		o.position = Vector3(q[1], minf(-2.8, altura(q[1], q[2]) + 5.5), q[2]); var k := {"n": o, "centro": o.position, "si": q[3], "aqui": true}; cardumen.append(k)
		criaturas.append({"id": q[0], "n": null, "card": k, "mira": 0.0, "si": q[3], "aqui": true})
# cumple: función que dice si un requisito ya se dio. Devuelve las especies que acaban de volver.
func poblar(cumple: Callable) -> Array:
	var nuevas := []
	for q in criaturas + cardumen:
		var ok: bool = q.si.is_empty() or cumple.call(q.si)
		if ok and not q.aqui and q.has("id") and not nuevas.has(q.id): nuevas.append(q.id)
		q.aqui = ok
		if q.get("n") != null: q.n.visible = ok
	return nuevas
func pos_criatura(q: Dictionary) -> Vector3: return q.card.centro if q.has("card") else q.n.global_position

# ---------- Rescates ----------
func _rescates() -> void:
	var esc_res := {"rescate_tortuga": [.75, 1.55], "rescate_foca": [1.2, 1.2], "rescate_mantarraya": [.82, 1.35], "rescate_pulpo": [1.05, 1.35], "rescate_delfin": [1.0, 1.28], "rescate_caballito": [1.55, .95], "rescate_abisal": [1.15, 1.6], "rescate_lucero": [.42, 2.6]}
	var em_bur := SphereMesh.new(); em_bur.radius = 0.07; em_bur.height = 0.14; em_bur.radial_segments = 10; em_bur.rings = 6; em_bur.material = mat_agua(6)
	for i in Datos.RESCATES.size():
		var d: Dictionary = Datos.RESCATES[i]
		var p2: Vector2 = d.pos2
		var en_sup: bool = d.get("en_superficie", false)
		var p := Vector3(p2.x, -0.5, p2.y) if en_sup else suelo(p2.x, p2.y, d.dy)
		var raiz := Node3D.new(); raiz.position = p; add_child(raiz)
		var escs: Array = esc_res.get(d.id, [1.0, 1.25])
		var ani := animal(d.criatura, {"brillo": 0.15})
		ani.scale = Vector3.ONE * escs[0]
		ani.reparent(raiz, false)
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
	if ya and r.id == "rescate_lucero": r.nodo.visible = false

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

# ---------- Sonar y estadísticas por zona ----------
func activar_sonar(origen: Vector3) -> void:
	sonar_origen = origen
	sonar_t = 0.0
	sonar_nodo.position = origen
	sonar_nodo.scale = Vector3.ONE * 1.5
	sonar_nodo.material_override.set_shader_parameter("fuerza", 0.9)
	sonar_nodo.visible = true

# ---------- Actualización por cuadro ----------
func actualizar(dt: float, cam: Vector3) -> void:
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
	haz_faro.rotation = Vector3(PI * .5 - .06, t * .5, 0); haz_faro.position = Vector3(Datos.FARO.x + 1.0, haz_faro.position.y, Datos.FARO.y - 1.0) + Vector3(-sin(t * .5), 0, -cos(t * .5)) * 23.5
	haz_faro.visible = cam.distance_squared_to(haz_faro.position) < 40000.0
	for b in boyas: b.n.position.y = sin(t * .9 + b.p.x) * .14; b.n.rotation.z = sin(t * .7 + b.p.z) * .06
	for q in flota:
		if q.fuera:
			if q.t_ir < 14.0: q.t_ir += dt; q.n.position += Vector3(q.d.p.x, 0, q.d.p.y - 40.0).normalized() * dt * 7.0; q.n.visible = q.t_ir < 14.0
			continue
		q.n.position.y = sin(t * .8 + q.f) * .14; q.n.rotation.z = sin(t * .6 + q.f) * .035
		var a: float = t * .42 + q.f; q.lp = q.d.p + Vector2(cos(a), sin(a * 1.31)) * 8.5; var arriba := Vector3(q.d.p.x, 1.0, q.d.p.y); var eje := (arriba - Vector3(q.lp.x, -19.0, q.lp.y)).normalized()
		q.luz.basis = Basis(Quaternion(Vector3.UP, eje)); q.luz.position = arriba - eje * 10.0
	for m in mensajes: if m.n.visible: m.n.rotation.y += dt * .5
	bitacora.n.rotation.y += dt * .8
	# Criaturas
	for q in criaturas:
		if q.has("card") or not q.aqui: continue
		q.n.visible = q.c.distance_to(cam) < 95.0 + q.R # lejos no se ven: tampoco cuestan
		if not q.n.visible: continue
		var modo_c: String = q.get("modo", "orbita")
		match modo_c:
			"orbita":
				var a: float = t * q.v + q.f
				var p: Vector3 = q.c + Vector3(cos(a) * q.R, sin(t * q.vy + a) * q.ay, sin(a) * q.R)
				var lo: float = altura(p.x, p.z) + q.min_h
				p.y = maxf(lo, minf(p.y, -1.2))
				q.n.position = p
				q.n.rotation = Vector3(cos(t * q.vy + a) * -.08, atan2(-sin(a), cos(a)), q.bank)
				q.n.position = saca_de_roca(q.n.position, 1.0) if q.id != "pulpo" else q.n.position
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
				var ang: float = q.f + sin(ph) * .4
				var x: float = q.c.x + cos(ang) * q.R; var z: float = q.c.z + sin(ang) * q.R
				var nrm := normal(x, z)
				var base := Basis(Quaternion(Vector3.UP, nrm)) * Basis(Vector3.UP, ang + PI * 0.5) * Basis(Vector3.FORWARD, sin(t * 9.0 + q.f) * 0.07)
				q.n.transform = Transform3D(base.scaled(Vector3.ONE * 1.05), suelo(x, z, 0.01))
			"piso":
				var a: float = t * q.v + q.f; var x: float = q.c.x + cos(a) * q.R; var z: float = q.c.z + sin(a) * q.R
				q.n.transform = Transform3D((Basis(Quaternion(Vector3.UP, normal(x, z))) * Basis(Vector3.UP, atan2(-sin(a), cos(a)) + sin(t * 7.0) * .05)).scaled(Vector3.ONE * q.esc), suelo(x, z, .02))
			"gaviota":
				var a: float = t * q.v + q.f
				var x: float = q.c.x + cos(a) * q.R; var z: float = q.c.z + sin(a) * q.R
				var y: float = q.c.y + sin(t * 0.65 + q.f) * 1.1
				q.n.position = Vector3(x, y, z)
				q.n.rotation = Vector3(cos(t * 0.65 + q.f) * -0.06, atan2(-sin(a), cos(a)), -0.22 + sin(t * 2.8 + q.f) * 0.05)
	# Cardúmenes
	for i in cardumen.size():
		var q: Dictionary = cardumen[i]
		if not q.aqui or q.n.position.distance_squared_to(cam) > 8000: continue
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
	# Zonas ocultas: el halo late y, al completar su historia, un cardumen gira alrededor
	for id in ocultas:
		var o: Dictionary = ocultas[id]
		if o.p_int.distance_squared_to(cam) > 14000.0: continue
		var pul := .5 + .5 * sin(t * 2.1 + o.p.x * .05)
		o.halo.scale = Vector3.ONE * ((1.35 + pul * .28) if o.luz else (.85 + pul * .2)); o.halo.material_override.set_shader_parameter("fuerza", (.72 + pul * .24) if o.luz else (.28 + pul * .22))
		if o.luz:
			var mm: MultiMesh = o.peces.multimesh
			for k in mm.instance_count:
				var a := t * .65 + k * TAU / mm.instance_count; var rad := 4.0 + fmod(k * 1.37, 2.8)
				mm.set_instance_transform(k, Transform3D(Basis(Vector3.UP, atan2(-sin(a), cos(a))).scaled(Vector3.ONE * .52), Vector3(cos(a) * rad, 1.2 + sin(t * 1.4 + k) * 1.1, sin(a) * rad)))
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
	# Vida del arrecife: solo se mueve el rectángulo que cambió
	if animando > 0:
		animando -= dt; var salto := 4 if _sucio.get_area() > 2500 else 1; _turno += 1 # el mapa entero se anima cada cuatro cuadros
		if _turno % salto and animando > 0: return
		var kv := minf(1, dt * 2.4 * salto)
		for y in range(_sucio.position.y, _sucio.end.y):
			for x in range(_sucio.position.x, _sucio.end.x): var i := y * MAPA + x; vida[i] += (meta_vida[i] - vida[i]) * kv
		_subir()
		if animando <= 0: _sucio = Rect2i()
