extends Node3D
const ARCHIVO := "user://partida.json"
const MAPA_N := 224
const MAPA_R := 130.0
var est := {}
var modo := "titulo" # titulo, juego, paso, puzzle, panel
var estado_mov := "agua" # agua, superficie, tierra, barco
var mundo := Mundo.new()
var son := Sonido.new()
var puzzle := Puzzle.new()
var hud := Hud.new()
var camara := Camera3D.new()
var sol := DirectionalLight3D.new()
var amb := Environment.new()
var buzo: Node3D
var cuerpo := Node3D.new()
var anim: AnimationPlayer
var burbujas := CPUParticles3D.new()
var chapoteo_part := CPUParticles3D.new()
var sombra := MeshInstance3D.new()
var pixel := ColorRect.new()
var velo := ColorRect.new()
var panel: Control
var portada: Control
var ficha: PanelContainer
var pos := Vector3(0, -10, 13)
var vel := Vector3.ZERO
var vel_y_tierra := 0.0
var en_suelo := false
var giro := 0.0
var inc := 0.0
var cam_g := 0.0
var cam_i := -.1
var cam_p := Vector3.ZERO
var mira := 0.0
var tiempo := 0.0
var accion := ""
var meta_txt := ""
var meta_p = null
var t_meta := 0.0
var t_pres := 0.0
var t_sonar := 0.0
var t_paso := 0.0
var pal_id := -1
var pal_o := Vector2.ZERO
var pal_v := Vector2.ZERO
var ver_id := -1
var dedos := {}
var rep := 0.0
var ult := Vector2i.ZERO
var t_atras := -1000
var t_ficha: Tween
var entra := false
var cerca_p = null # basura más cercana
var rescate_cerca = null # rescate más cercano al alcance
var ruta_fija = null # {"p": Vector3, "nombre": String, "tipo": String}
var raton := -1 # dedo que Godot ya convierte en clic
var segundos := {}
var cuadros := 0
var t_cuadros := -4.0
var pestana := ""
var _en_sup_son := false
var _pos_ant := Vector3(0, -10, 13)
var _mapa_h := PackedFloat32Array()

func nueva() -> Dictionary:
	return {
		"v": 2, "monedas": 0, "carga": 0, "valor": 0, "basura": [],
		"traje": 0, "bolsa": 0, "aletas": 0, "guante": 0,
		"criaturas": [], "rescates": [], "herramientas": [], "retos": [],
		"salio_mar": false, "mural": false, "pato": false, "mudo": false, "pos": []
	}
func val(k: String) -> float:
	var vs: Array = Datos.MEJORAS[k].valores
	return vs[clampi(int(est[k]), 0, vs.size() - 1)]
func cargar() -> void:
	est = nueva()
	if FileAccess.file_exists(ARCHIVO):
		var d = JSON.parse_string(FileAccess.get_file_as_string(ARCHIVO))
		if d is Dictionary and (d.get("v") == 1.0 or d.get("v") == 2.0):
			est.merge(d, true)
			est.v = 2
	for k in ["monedas", "carga", "valor", "traje", "bolsa", "aletas", "guante"]: est[k] = int(est[k])
	est.basura = est.basura.map(func(x): return int(x))
	for k in ["criaturas", "rescates", "herramientas", "retos"]:
		if not (est[k] is Array): est[k] = []
	est.salio_mar = bool(est.get("salio_mar", false))
func guardar() -> void:
	if modo != "titulo": est.pos = [pos.x, pos.y, pos.z, cam_g]
	var f := FileAccess.open(ARCHIVO, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(est))

# ---------- Montaje ----------
func _ready() -> void:
	set_process(false); cargar(); add_child(son); add_child(mundo); mundo.construir()
	amb.background_mode = Environment.BG_COLOR; amb.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; amb.ambient_light_color = Color("#a9e4e6"); amb.ambient_light_energy = .75
	amb.fog_enabled = true; amb.fog_density = .017; amb.fog_sky_affect = 0
	var we := WorldEnvironment.new(); we.environment = amb; add_child(we)
	sol.rotation = Vector3(-1.05, 2.7, 0); sol.light_color = Color("#fff2d2"); sol.light_energy = 1.15; add_child(sol)
	camara.fov = 62; camara.near = .15; camara.far = 280; add_child(camara)
	buzo = mundo.personaje("buzo"); add_child(cuerpo); cuerpo.add_child(buzo); anim = buzo.find_children("*", "AnimationPlayer", true, false)[0]; anim.play("flotar")
	burbujas.amount = 14; burbujas.lifetime = 2.2; burbujas.local_coords = false; burbujas.randomness = 1.0; burbujas.direction = Vector3.UP; burbujas.spread = 14; burbujas.gravity = Vector3(0, 1.4, 0); burbujas.initial_velocity_min = .6; burbujas.initial_velocity_max = 1.3; burbujas.scale_amount_min = .4; burbujas.scale_amount_max = 1.3
	var em := SphereMesh.new(); em.radius = .055; em.height = .11; em.radial_segments = 18; em.rings = 10; em.material = mundo.mat_agua(6); burbujas.mesh = em; add_child(burbujas)
	chapoteo_part.amount = 18; chapoteo_part.lifetime = .65; chapoteo_part.one_shot = true; chapoteo_part.explosiveness = .88; chapoteo_part.emitting = false; chapoteo_part.local_coords = false
	chapoteo_part.direction = Vector3.UP; chapoteo_part.spread = 56; chapoteo_part.gravity = Vector3(0, -11.0, 0); chapoteo_part.initial_velocity_min = 2.2; chapoteo_part.initial_velocity_max = 5.0; chapoteo_part.scale_amount_min = .5; chapoteo_part.scale_amount_max = 1.35
	var spm := SphereMesh.new(); spm.radius = .065; spm.height = .13; spm.radial_segments = 10; spm.rings = 6
	var sp_mat := ShaderMaterial.new(); sp_mat.shader = load("res://shaders/cuerpo.gdshader")
	sp_mat.set_shader_parameter("albedo", mundo._blanca()); sp_mat.set_shader_parameter("caustica", mundo.caustica); sp_mat.set_shader_parameter("vida", mundo.tex_vida)
	sp_mat.set_shader_parameter("usa_vida", 0.0); sp_mat.set_shader_parameter("brillo", .55); sp_mat.set_shader_parameter("rugoso", .15)
	spm.material = sp_mat; chapoteo_part.mesh = spm; add_child(chapoteo_part)
	var qs := PlaneMesh.new(); qs.size = Vector2(2.4, 2.4); qs.material = mundo.mat_agua(5); sombra.mesh = qs; add_child(sombra)
	var capa := CanvasLayer.new(); add_child(capa)
	pixel.material = ShaderMaterial.new(); pixel.material.shader = load("res://shaders/pixelar.gdshader"); pixel.material.set_shader_parameter("alto", 1080.0)
	velo.color = Color("#0b3440", 0)
	for c in [pixel, puzzle, hud, velo]: c.set_anchors_preset(Control.PRESET_FULL_RECT); c.mouse_filter = Control.MOUSE_FILTER_IGNORE; capa.add_child(c)
	puzzle.son = son; puzzle.visible = false; puzzle.termino.connect(func(): _salir_mural(true)); hud.j = self
	_restaurar(); _portada(capa); _hacer_ficha(capa); son.mudo(est.mudo)
	await _preparar(capa)
	if "--auto" in OS.get_cmdline_user_args() and ResourceLoader.exists("res://pruebas/auto.gd"): add_child(load("res://pruebas/auto.gd").new())
	print("MAREA lista, basura guardada: ", est.basura.size(), " ms ", Time.get_ticks_msec())

# Dibuja una muestra diminuta de cada efecto detrás de la pantalla de carga: así avanza la barra y luego no hay tirones.
func _preparar(capa: CanvasLayer) -> void:
	var fondo := ColorRect.new(); fondo.color = Color(.09, .55, .63); fondo.set_anchors_preset(Control.PRESET_FULL_RECT); capa.add_child(fondo)
	var im := TextureRect.new(); im.texture = load("res://icono_frente.png"); im.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; im.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; im.set_anchors_preset(Control.PRESET_FULL_RECT); fondo.add_child(im)
	var b := ProgressBar.new(); b.show_percentage = false; b.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM); b.offset_left = -190; b.offset_right = 190; b.offset_top = -58; b.offset_bottom = -36
	b.add_theme_stylebox_override("background", _estilo(Color(Hud.TINTA, .55), 11, 0)); b.add_theme_stylebox_override("fill", _estilo(Hud.SOL, 11, 0)); fondo.add_child(b)
	var muestras := {}; var todos: Array = mundo.find_children("*", "GeometryInstance3D", true, false) + buzo.find_children("*", "MeshInstance3D", true, false) + [sombra, burbujas]
	for n in todos:
		var m: Material = n.material_override
		if m == null and "mesh" in n and n.mesh != null: m = n.mesh.surface_get_material(0)
		if m == null or not (m is ShaderMaterial) or m.shader == null: continue
		var k: String = m.shader.resource_path + n.get_class()
		if not muestras.has(k): muestras[k] = n
	mundo.visible = false; cuerpo.visible = false; sombra.visible = false; burbujas.visible = false; chapoteo_part.visible = false; portada.visible = false; hud.visible = false
	camara.position = Vector3(0, -8, 0); b.max_value = muestras.size() + 1
	for i in 2: await RenderingServer.frame_post_draw
	for k in muestras:
		var c: GeometryInstance3D = muestras[k].duplicate(0); c.visible = true; c.visibility_range_end = 0; c.position = Vector3(0, 0, -2); c.rotation = Vector3.ZERO; c.scale = Vector3.ONE * .004; c.extra_cull_margin = 100
		if c is CPUParticles3D: c.emitting = true; c.preprocess = 1.0
		camara.add_child(c); await RenderingServer.frame_post_draw; c.queue_free(); b.value += 1
	mundo.visible = true; cuerpo.visible = true; burbujas.visible = true; chapoteo_part.visible = true; portada.visible = true; hud.visible = true; set_process(true)
	for i in 2: await RenderingServer.frame_post_draw
	var t := create_tween(); t.tween_property(fondo, "modulate:a", 0.0, .35); t.tween_callback(fondo.queue_free)

func _restaurar() -> void:
	for q in mundo.basura: q.vivo = not est.basura.has(q.id); q.nodo.visible = q.vivo
	if mundo.has_method("restaurar_rescates"): mundo.restaurar_rescates(est.rescates)
	mundo.calcular_vida(true)
	if est.pos.size() == 4: pos = Vector3(est.pos[0], est.pos[1], est.pos[2]); cam_g = est.pos[3]; giro = cam_g
	_sincronizar_estado_mov(true)
	_pos_ant = pos

func _notification(q: int) -> void:
	if q == NOTIFICATION_APPLICATION_PAUSED or q == NOTIFICATION_WM_CLOSE_REQUEST: _soltar(); guardar()
	elif q == NOTIFICATION_APPLICATION_FOCUS_OUT: _soltar()
	elif q == NOTIFICATION_WM_GO_BACK_REQUEST:
		if Time.get_ticks_msec() - t_atras < 300: return # Android manda el aviso dos veces
		t_atras = Time.get_ticks_msec()
		match modo:
			"panel": cerrar()
			"puzzle": _salir_mural(false)
			"juego": abrir("Criaturas")
			"titulo": get_tree().quit()

# ---------- Dedos ----------
func _soltar() -> void: segundos.clear(); dedos.clear(); hud.pres.clear(); pal_id = -1; ver_id = -1; pal_v = Vector2.ZERO
func _input(e: InputEvent) -> void:
	if e is InputEventScreenTouch: _segundo_dedo(e)
	if modo != "juego" and modo != "puzzle": return
	if e is InputEventScreenTouch:
		if e.pressed:
			var b := hud.boton_en(e.position)
			if b != "": dedos[e.index] = b; hud.pres[b] = true; _pulsa(b)
			elif pal_id < 0 and (modo == "puzzle" or e.position.x < hud.size.x * .45): pal_id = e.index; pal_o = e.position; pal_v = Vector2.ZERO; hud.guia = false
			elif ver_id < 0: ver_id = e.index
		else:
			if dedos.has(e.index): hud.pres.erase(dedos[e.index]); dedos.erase(e.index)
			if e.index == pal_id: pal_id = -1; pal_v = Vector2.ZERO
			if e.index == ver_id: ver_id = -1
	elif e is InputEventScreenDrag:
		if e.index == pal_id:
			pal_v = ((e.position - pal_o) / 72.0).limit_length(1)
			if modo == "puzzle" and e.position.distance_to(pal_o) > 72: pal_o = e.position - pal_v * 72
		elif e.index == ver_id: cam_g -= e.relative.x * .0052; cam_i = clampf(cam_i - e.relative.y * .0042, -1.2, 1.0); mira = 1.5
	elif e is InputEventKey and e.pressed and not e.echo:
		match e.keycode:
			KEY_E: _pulsa("accion")
			KEY_Q: _pulsa("sonar")
			KEY_M: _pulsa("mapa")
			KEY_Z: _pulsa("deshacer")
			KEY_R: _pulsa("reiniciar")

# Los botones de las ventanas solo oyen al primer dedo; si otro sigue apoyado, este toque cuenta igual.
func _segundo_dedo(e: InputEventScreenTouch) -> void:
	if e.pressed:
		if raton < 0: raton = e.index
		elif modo == "panel": segundos[e.index] = true
	elif e.index == raton: raton = -1
	elif segundos.erase(e.index) and modo == "panel":
		for b in panel.find_children("*", "Button", true, false):
			if not b.disabled and b.get_global_rect().has_point(e.position): b.pressed.emit(); return

# Si el teléfono va justo, baja la resolución del 3D antes que la fluidez.
func _calidad(d: float) -> void:
	t_cuadros += d; cuadros += 1
	if t_cuadros < 0: cuadros = 0
	elif t_cuadros > 2.5:
		var fps := cuadros / t_cuadros; var v := get_viewport(); t_cuadros = 0; cuadros = 0
		if fps < 45 and v.scaling_3d_scale > .56: v.scaling_3d_scale -= .11; print("MAREA fps ", int(fps), " escala ", snappedf(v.scaling_3d_scale, .01))

func _pulsa(b: String) -> void:
	match b:
		"accion":
			if rescate_cerca != null and (accion.begins_with("Liberar ") or accion.begins_with("Falta:")): _liberar_rescate(rescate_cerca)
			elif accion == "Subir al barco": subir_al_barco()
			elif accion == "Mejorar equipo": abrir("Mejoras")
			elif accion == "Tienda del muelle": abrir("Herramientas")
			elif accion == "Saludar": _saludar()
			elif accion == "Entrar al mural" or accion == "Volver a jugar": _entrar_mural()
		"bitacora": abrir("Criaturas")
		"mapa": if modo == "juego": abrir("Mapa")
		"sonar": if modo == "juego": activar_sonar()
		"sonido": est.mudo = not est.mudo; son.mudo(est.mudo); guardar()
		"salir": _salir_mural(false)
		"deshacer": if modo == "puzzle": puzzle.deshacer()
		"reiniciar": if modo == "puzzle" and puzzle.fin <= 0: puzzle.cargar()

func ejes() -> Vector3:
	var k := func(a, b): return float(Input.is_key_pressed(a)) - float(Input.is_key_pressed(b))
	return Vector3(clampf(pal_v.x + k.call(KEY_D, KEY_A) + k.call(KEY_RIGHT, KEY_LEFT), -1, 1), float(hud.pres.has("sube")) - float(hud.pres.has("baja")) + k.call(KEY_SPACE, KEY_SHIFT), clampf(-pal_v.y + k.call(KEY_W, KEY_S) + k.call(KEY_UP, KEY_DOWN), -1, 1))

# ---------- Bucle ----------
func _process(d: float) -> void:
	var dt := minf(d, .05); tiempo += dt; _calidad(d)
	if t_sonar > 0.0: t_sonar = maxf(0.0, t_sonar - dt)
	if modo == "puzzle": _mover2d(dt); puzzle.actualizar(dt); return
	if modo == "panel": return
	if modo == "juego": _nadar(dt); _recoger(dt); _descargar(); _descubrir(dt); _acciones()
	if modo == "paso" and entra: # el buzo nada hacia adentro del mural
		var o := mundo.mural.position + Vector3(0, 3.3, 0); pos = pos.lerp(o, 1 - exp(-dt * 3.2)); giro = lerp_angle(giro, atan2(-mundo.mural_frente.x, -mundo.mural_frente.z), minf(1, dt * 8)); cuerpo.scale = Vector3.ONE * clampf(pos.distance_to(o) / 2.4, .04, 1)
	sombra.visible = modo != "titulo"
	_postura(dt); _camara(dt); _ambiente(); mundo.actualizar(dt, camara.position, est.mural)
	if modo == "juego": _objetivo(dt)
	elif modo == "titulo": # el buzo saluda en la portada
		var b := camara.global_basis; cuerpo.position = camara.position + b * Vector3(2.55, -.55 + sin(tiempo * 1.2) * .12, -5.2); var c := camara.position - cuerpo.position
		cuerpo.rotation = Vector3(0, atan2(c.x, c.z) - .5 + sin(tiempo * .6) * .12, sin(tiempo * .9) * .06); burbujas.position = cuerpo.global_transform * (buzo.transform * Vector3(0, 1.3, .4)); pixel.visible = tiempo < .3

func _mover2d(dt: float) -> void:
	var e := ejes(); var q := Vector2i.ZERO
	if maxf(absf(e.x), absf(e.z)) > .38: q = Vector2i(signi(int(signf(e.x))), 0) if absf(e.x) > absf(e.z) else Vector2i(0, -int(signf(e.z)))
	if q == Vector2i.ZERO: ult = q; return
	if not puzzle.quieto(): return
	if q != ult: ult = q; rep = .24; puzzle.mueve(q)
	else:
		rep -= dt
		if rep <= 0: puzzle.mueve(q)

# ---------- Movimiento: agua, superficie, tierra y cubierta del barco ----------
func _chapoteo(p: Vector3) -> void:
	chapoteo_part.position = Vector3(p.x, maxf(.04, p.y), p.z)
	chapoteo_part.restart(); chapoteo_part.emitting = true
	son.toca("chapoteo")

func _marcar_salio_mar() -> void:
	if not est.salio_mar:
		est.salio_mar = true
		_verificar_retos()
		guardar()

func _sincronizar_estado_mov(forzar := false) -> void:
	if not forzar and pos.distance_squared_to(_pos_ant) <= 9.0: return
	vel_y_tierra = 0.0
	var su := mundo.altura(pos.x, pos.z)
	if mundo.sobre_barco(pos) and pos.y >= mundo.barco_cubierta_y() - .55:
		estado_mov = "barco"; pos.y = maxf(pos.y, mundo.barco_cubierta_y()); en_suelo = true
	elif su > -.15 and pos.y >= su - .5:
		estado_mov = "tierra"; pos.y = maxf(pos.y, su + .05); en_suelo = true
	elif pos.y >= -.45:
		estado_mov = "superficie"; en_suelo = false
	else:
		estado_mov = "agua"; en_suelo = false

func subir_al_barco() -> void:
	var cy := mundo.barco_cubierta_y()
	pos = Vector3(0.0, cy, 1.35)
	vel = Vector3.ZERO; vel_y_tierra = 0.0; en_suelo = true; estado_mov = "barco"; _pos_ant = pos
	_chapoteo(Vector3(0.0, .05, 1.8))
	_marcar_salio_mar()
	hud.avisar("En el barco. Salta o pulsa bajar para volver al agua", 3.0)

func bajar_al_agua() -> void:
	var lado := 2.85 if pos.x >= 0.0 else -2.85
	pos = Vector3(lado, .04, clampf(pos.z, -1.6, 2.2))
	vel = Vector3(signf(lado) * 2.2, -.4, 0.0); vel_y_tierra = 0.0; en_suelo = false; estado_mov = "superficie"; _pos_ant = pos
	_chapoteo(pos)

func _choques_horizontales() -> void:
	for h in mundo.choques:
		var v: Vector3 = pos - h[0]; var r: float = h[1] + .65
		if v.length_squared() < r * r:
			var v2 := Vector2(v.x, v.z)
			if v2.length_squared() < .001: v2 = Vector2.RIGHT
			var n2 := v2.normalized()
			pos.x = h[0].x + n2.x * r; pos.z = h[0].z + n2.y * r

func _limitar_mundo() -> void:
	var r2 := Vector2(pos.x, pos.z)
	if r2.length() > Datos.LIMITE:
		r2 = r2.limit_length(Datos.LIMITE); pos.x = r2.x; pos.z = r2.y
		_tope("La corriente te devuelve. Más allá habrá nuevas zonas")

func _nadar(dt: float) -> void:
	_sincronizar_estado_mov(false)
	var e := ejes(); var vmax := val("aletas"); mira -= dt
	if ver_id < 0: cam_g -= e.x * (1.35 if estado_mov in ["tierra", "barco"] else 1.15) * dt
	match estado_mov:
		"agua": _mov_agua(dt, e, vmax)
		"superficie": _mov_superficie(dt, e, vmax)
		"tierra": _mov_tierra(dt, e, vmax)
		"barco": _mov_barco(dt, e, vmax)
	if estado_mov in ["tierra", "barco"] and not est.salio_mar: _marcar_salio_mar()
	_pos_ant = pos

func _mov_agua(dt: float, e: Vector3, vmax: float) -> void:
	var f := Vector3(sin(cam_g) * cos(cam_i), sin(cam_i), cos(cam_g) * cos(cam_i)); var der := Vector3(-cos(cam_g), 0, sin(cam_g))
	var q := (f * e.z + der * e.x * .85 + Vector3.UP * e.y * .9).limit_length(1) * vmax
	# Ayuda: al nadar hacia una basura cercana, el buzo se inclina solo hacia ella.
	if cerca_p and e.z > .3 and e.y == 0 and est.carga < val("bolsa") and absf(cam_i) < .45:
		var c: Vector3 = cerca_p - pos; var h := Vector2(c.x, c.z)
		if c.length() < 10 and h.normalized().dot(Vector2(f.x, f.z).normalized()) > .5: q.y += clampf(c.y / maxf(h.length(), 1.5), -1, 1) * vmax * .8 * e.z
	vel = vel.lerp(q, 1 - exp(-dt * 3.2)); pos += vel * dt
	for h in mundo.choques:
		var v: Vector3 = pos - h[0]; var r: float = h[1] + .65
		if v.length_squared() < r * r: pos = h[0] + v.normalized() * r
	_limitar_mundo()
	var su_raw := mundo.altura(pos.x, pos.z)
	var su := su_raw + .95; var hondo := -val("traje")
	if pos.y < hondo:
		pos.y = lerpf(pos.y, hondo, minf(1, dt * 6))
		if q.y < -.8:
			if tiempo > t_pres: son.toca("lleno")
			_tope("Demasiada presión. Tu traje aguanta %d m" % val("traje"))
	if pos.y < su: pos.y = su
	# Salir del agua: hacia la superficie o directamente a la playa de la isla.
	if pos.y >= -.45:
		if su_raw > -.15:
			estado_mov = "tierra"; pos.y = maxf(pos.y, su_raw + .05); vel_y_tierra = 0.0; en_suelo = true
			_chapoteo(pos); _marcar_salio_mar()
		else:
			estado_mov = "superficie"; pos.y = .04; vel.y = 0.0
			_chapoteo(pos)

func _mov_superficie(dt: float, e: Vector3, vmax: float) -> void:
	if pos.y < -.65: estado_mov = "agua"; return
	var f2 := Vector3(sin(cam_g), 0, cos(cam_g)); var der := Vector3(-cos(cam_g), 0, sin(cam_g))
	var q := (f2 * e.z + der * e.x * .85).limit_length(1) * vmax * .92
	vel = vel.lerp(q, 1 - exp(-dt * 4.2)); pos.x += vel.x * dt; pos.z += vel.z * dt
	var ola := sin(tiempo * 2.1 + pos.x * .25 + pos.z * .2) * .07
	pos.y = lerpf(pos.y, clampf(ola + .03, -.15, .25), minf(1, dt * 6.5))
	_choques_horizontales(); _limitar_mundo()
	var su_raw := mundo.altura(pos.x, pos.z)
	if su_raw > -.15:
		estado_mov = "tierra"; pos.y = maxf(pos.y, su_raw + .05); vel_y_tierra = 0.0; en_suelo = true
		_chapoteo(pos); _marcar_salio_mar(); return
	if e.y < -.2 or (e.z > .35 and cam_i < -.45):
		estado_mov = "agua"; pos.y = -.56; vel.y = -vmax * .72
		_chapoteo(pos)

func _mov_tierra(dt: float, e: Vector3, vmax: float) -> void:
	var f2 := Vector3(sin(cam_g), 0, cos(cam_g)); var der := Vector3(-cos(cam_g), 0, sin(cam_g))
	var v_cam := clampf(vmax * .72, 4.8, 7.6)
	var q := (f2 * e.z + der * e.x * .85).limit_length(1) * v_cam
	vel = vel.lerp(q, 1 - exp(-dt * 9.5)); pos.x += vel.x * dt; pos.z += vel.z * dt
	vel_y_tierra -= 18.0 * dt
	if en_suelo and e.y > .3:
		vel_y_tierra = 7.2; en_suelo = false; son.toca("paso")
	pos.y += vel_y_tierra * dt
	_choques_horizontales(); _limitar_mundo()
	var su_raw := mundo.altura(pos.x, pos.z); var su_y := su_raw + .05
	if pos.y <= su_y:
		pos.y = su_y; vel_y_tierra = 0.0; en_suelo = true
	else: en_suelo = false
	if en_suelo and Vector2(vel.x, vel.z).length() > 1.3:
		t_paso -= dt
		if t_paso <= 0.0: t_paso = .38; son.toca("paso")
	else: t_paso = .12
	if su_raw < -.55 and pos.y < .22:
		estado_mov = "superficie"; pos.y = .02; vel_y_tierra = 0.0; en_suelo = false
		_chapoteo(pos)

func _mov_barco(dt: float, e: Vector3, vmax: float) -> void:
	if e.y < -.3: bajar_al_agua(); return
	var f2 := Vector3(sin(cam_g), 0, cos(cam_g)); var der := Vector3(-cos(cam_g), 0, sin(cam_g))
	var v_cam := clampf(vmax * .62, 4.2, 6.2)
	var q := (f2 * e.z + der * e.x * .85).limit_length(1) * v_cam
	vel = vel.lerp(q, 1 - exp(-dt * 10.0)); pos.x += vel.x * dt; pos.z += vel.z * dt
	# Evitar atravesar la cabina trasera del barco (X[-0.94..0.94], Z[-2.55..-0.75])
	if pos.y < mundo.barco_cubierta_y() + 2.0 and absf(pos.x) < 1.12 and pos.z < -.52 and pos.z > -2.78:
		var dx := 1.12 - absf(pos.x); var dz1 := -.52 - pos.z; var dz2 := pos.z - (-2.78)
		if dz1 <= dx and dz1 <= dz2: pos.z = -.52
		elif dz2 <= dx: pos.z = -2.78
		else: pos.x = 1.12 * (1.0 if pos.x >= 0.0 else -1.0)
	vel_y_tierra -= 18.0 * dt
	if en_suelo and e.y > .3:
		vel_y_tierra = 7.0; en_suelo = false; son.toca("paso")
	pos.y += vel_y_tierra * dt
	var cubierta := mundo.barco_cubierta_y()
	if mundo.sobre_barco(pos):
		if en_suelo and vel_y_tierra <= 0.0:
			pos.y = cubierta; vel_y_tierra = 0.0
		elif pos.y <= cubierta:
			pos.y = cubierta; vel_y_tierra = 0.0; en_suelo = true
		else: en_suelo = false
		if en_suelo and Vector2(vel.x, vel.z).length() > 1.2:
			t_paso -= dt
			if t_paso <= 0.0: t_paso = .38; son.toca("paso")
	else:
		en_suelo = false
		if pos.y <= .05:
			var zambulle := vel_y_tierra < -5.5
			estado_mov = "agua" if zambulle else "superficie"
			pos.y = -.55 if zambulle else .02
			vel.y = vel_y_tierra * .4 if zambulle else 0.0
			vel_y_tierra = 0.0
			_chapoteo(pos)

func _tope(x: String) -> void:
	if tiempo > t_pres: t_pres = tiempo + 6; hud.avisar(x, 3.2)

func _postura(dt: float) -> void:
	var en_pie := estado_mov in ["tierra", "barco"]
	var v := (Vector2(vel.x, vel.z).length() if en_pie else vel.length()) if modo == "juego" else 0.0
	var k := clampf(v / val("aletas"), 0.0, 1.0)
	if en_pie:
		if v > .35: giro = lerp_angle(giro, atan2(vel.x, vel.z), minf(1, dt * 10))
		inc = lerpf(inc, 0.0, minf(1, dt * 10))
		buzo.rotation.x = lerp_angle(buzo.rotation.x, 0.0, minf(1, dt * 10))
		buzo.position = buzo.position.lerp(Vector3(0, .08, 0), minf(1, dt * 10))
		cuerpo.position = pos; cuerpo.rotation = Vector3(0.0, giro, 0.0)
		var tiene_cam := anim.has_animation("caminar")
		var a := ("caminar" if tiene_cam else "nadar") if v > .45 else "flotar"
		if anim.current_animation != a: anim.play(a, .25)
		anim.speed_scale = clampf(.75 + v * .16, .75, 1.85) if v > .45 else .35
	elif estado_mov == "superficie":
		if v > .45: giro = lerp_angle(giro, atan2(vel.x, vel.z), minf(1, dt * 7))
		inc = lerpf(inc, 0.0, minf(1, dt * 6))
		var ac := smoothstep(.1, .6, k)
		buzo.rotation.x = lerp_angle(buzo.rotation.x, lerpf(.16, 1.12, ac), minf(1, dt * 6))
		var off_sup := Basis(Vector3.RIGHT, buzo.rotation.x) * Vector3(0, lerpf(-1.08, -.86, ac), 0)
		buzo.position = buzo.position.lerp(off_sup, minf(1, dt * 8))
		cuerpo.position = pos + Vector3(0, sin(tiempo * 2.0) * .05, 0)
		cuerpo.rotation = Vector3(0.0, giro, clampf(angle_difference(giro, atan2(vel.x, vel.z)), -.4, .4) * -k)
		var a := "nadar" if k > .2 else "flotar"
		if anim.current_animation != a: anim.play(a, .4)
		anim.speed_scale = .65 + k * .75 if a == "nadar" else .75
	else:
		if v > .5: giro = lerp_angle(giro, atan2(vel.x, vel.z), minf(1, dt * 6)); inc = lerpf(inc, asin(clampf(vel.y / v, -1, 1)) * .85, minf(1, dt * 5))
		else: inc = lerpf(inc, 0, minf(1, dt * 2))
		var ac := smoothstep(.08, .55, k); buzo.rotation.x = lerp_angle(buzo.rotation.x, lerpf(.42, 1.42, ac), minf(1, dt * 5)); buzo.position = Basis(Vector3.RIGHT, buzo.rotation.x) * Vector3(0, -.82, 0)
		cuerpo.position = pos + Vector3(0, sin(tiempo * 1.5) * .08, 0); cuerpo.rotation = Vector3(-inc, giro, clampf(angle_difference(giro, atan2(vel.x, vel.z)), -.5, .5) * -k)
		var a := "nadar" if k > .22 else "flotar"
		if anim.current_animation != a: anim.play(a, .45)
		anim.speed_scale = .6 + k * .75 if a == "nadar" else .8
	burbujas.position = cuerpo.global_transform * (buzo.transform * Vector3(0, 1.3, .4))
	var en_agua_cabeza := modo == "titulo" or (estado_mov == "agua" and burbujas.position.y < -.15)
	burbujas.emitting = en_agua_cabeza
	burbujas.visible = en_agua_cabeza or modo == "titulo"
	if estado_mov == "barco":
		var cy := mundo.barco_cubierta_y()
		var alto_b := maxf(0.0, pos.y - cy)
		sombra.transform = Transform3D(Basis().scaled(Vector3.ONE * (.85 + alto_b * .12)), Vector3(pos.x, cy + .04, pos.z))
		sombra.mesh.material.set_shader_parameter("fuerza", .34 * clampf(1.0 - alto_b / 4.5, 0, 1))
	else:
		var n := mundo.normal(pos.x, pos.z)
		var alto := maxf(0.0, pos.y - mundo.altura(pos.x, pos.z))
		sombra.transform = Transform3D(Basis(Quaternion(Vector3.UP, n)).scaled(Vector3.ONE * (1 + alto * .12)), mundo.suelo(pos.x, pos.z, .12))
		sombra.mesh.material.set_shader_parameter("fuerza", .42 * clampf(1 - alto / 11.0, 0, 1))

func _camara(dt: float) -> void:
	if modo == "titulo":
		var a := tiempo * .04 + 2.5; camara.position = Vector3(sin(a) * 13, maxf(-11.5, mundo.altura(sin(a) * 13, cos(a) * 13) + 2.5), cos(a) * 13); camara.look_at(Vector3(0, -10.5, 0)); return
	if modo == "paso":
		var o := mundo.mural.position + mundo.mural_frente * 4.4 + Vector3(0, 3.4, 0); camara.position = camara.position.lerp(o, 1 - exp(-dt * 3.6)); camara.look_at(mundo.mural.position + Vector3(0, 3.35, 0)); return
	var f := Vector3(sin(cam_g) * cos(cam_i), sin(cam_i), cos(cam_g) * cos(cam_i))
	var en_pie := estado_mov in ["tierra", "barco"]
	var dist := 5.6 if en_pie else 5.8
	var alt_cam := 2.25 if en_pie else (1.95 if estado_mov == "superficie" else 1.75)
	var alt_ojo := 1.55 if en_pie else (1.1 if estado_mov == "superficie" else 1.25)
	var q := pos - f * dist + Vector3(0, alt_cam, 0)
	# Si algo se atraviesa entre la cámara y el buzo, la cámara se acerca.
	var piv := pos + Vector3(0, 1.0 if en_pie else 0.0, 0)
	var rayo := q - piv; var largo := rayo.length()
	if largo > .01:
		rayo /= largo; var libre := largo
		for h in mundo.choques:
			var v: Vector3 = piv - h[0]; var b := v.dot(rayo); var c: float = v.length_squared() - h[1] * h[1]
			if c > 0 and b < 0 and b * b > c: libre = minf(libre, -b - sqrt(b * b - c) - .15)
		q = piv + rayo * clampf(libre, 2.4, largo)
	var piso := mundo.altura(q.x, q.z) + .68
	if en_pie: q.y = clampf(q.y, maxf(piso, .55), 24.0)
	elif estado_mov == "superficie": q.y = clampf(q.y, maxf(piso, .45), 14.0)
	else:
		var techo := 10.0 if pos.y >= -1.8 else -.35
		q.y = clampf(q.y, piso, techo)
	if cam_p.distance_to(q) > 30: cam_p = q
	cam_p = cam_p.lerp(q, 1 - exp(-dt * 9)); camara.position = cam_p; camara.look_at(pos + f * 4 + Vector3(0, alt_ojo, 0))

const TONOS := [[0.0, "#35c3cd", .015], [-14.0, "#1d9fb4", .0185], [-26.0, "#1482a8", .021], [-44.0, "#11589a", .022]]
func _ambiente() -> void:
	var y := camara.position.y
	var en_sup_audio := (y >= 0.0 or estado_mov in ["tierra", "barco"]) and modo != "titulo"
	if en_sup_audio != _en_sup_son:
		_en_sup_son = en_sup_audio
		if son.has_method("superficie"): son.superficie(en_sup_audio)
	if y >= 0.0:
		var cielo := Color("#67d6f5")
		amb.background_color = cielo
		amb.fog_light_color = Color("#9ee5f7")
		amb.fog_density = .0022
		amb.ambient_light_color = Color("#dff6ff")
		amb.ambient_light_energy = .92
		sol.light_color = Color("#fff5dc")
		sol.light_energy = 1.45
		RenderingServer.global_shader_parameter_set("foco", Vector4(pos.x, pos.y + 1.4, pos.z, 0.0))
		var l := cielo.srgb_to_linear() * 1.15
		RenderingServer.global_shader_parameter_set("horizonte", Vector4(l.r, l.g, l.b, 1.0))
		return
	var i := 0
	while i < TONOS.size() - 2 and y < TONOS[i + 1][0]: i += 1
	var k := clampf((TONOS[i][0] - y) / (TONOS[i][0] - TONOS[i + 1][0]), 0, 1); var c := Color(TONOS[i][1]).lerp(Color(TONOS[i + 1][1]), k)
	amb.fog_light_color = c; amb.background_color = c; amb.fog_density = lerpf(TONOS[i][2], TONOS[i + 1][2], k)
	amb.ambient_light_color = Color("#a9e4e6"); sol.light_color = Color("#fff2d2")
	var h := clampf((-y - 16) / 26.0, 0, 1)
	amb.ambient_light_energy = .74 - h * .14; sol.light_energy = 1.0 - h * .65
	var tiene_lint: bool = est.herramientas.has("linterna")
	var lp := pos + Vector3(sin(giro) * (2.8 if tiene_lint else 2.0), 1.4, cos(giro) * (2.8 if tiene_lint else 2.0))
	var f_luz := (clampf((-y - 11.0) / 18.0, 0.0, 1.0) * 1.75 if tiene_lint else h * .8) if modo != "titulo" else 0.0
	RenderingServer.global_shader_parameter_set("foco", Vector4(lp.x, lp.y, lp.z, f_luz))
	var l := c.srgb_to_linear() * 1.55; RenderingServer.global_shader_parameter_set("horizonte", Vector4(l.r, l.g, l.b, 1 - h))

# ---------- Basura, herramientas, rescates y economía ----------
func limpio() -> float: return est.basura.size() / float(maxi(1, mundo.basura.size()))
func _recoger(dt: float) -> void:
	var r_base := val("guante")
	var tiene_asp: bool = est.herramientas.has("aspiradora")
	var centro := pos + (Vector3(0, .85, 0) if estado_mov in ["tierra", "barco"] else Vector3.ZERO)
	for q in mundo.basura:
		if not q.vivo: continue
		var d: Dictionary = Datos.BASURA[q.tipo]
		var es_flot: bool = d.get("flota", false) or d.get("superficie", false)
		if q.va > 0:
			q.va += dt * (3.8 if (tiene_asp and es_flot) else 2.8)
			var k := minf(1.0, q.va); q.nodo.position = q.p.lerp(centro, k * k); q.nodo.scale = Vector3.ONE * q.esc * (1 - k * .75); q.nodo.rotate_y(dt * 9)
			if k >= 1.0:
				q.vivo = false; q.nodo.visible = false; son.toca("recoge"); mundo.limpiar(q); _verificar_retos(); guardar()
				if est.basura.size() == 1: hud.avisar("¡Bien! Donde limpias, el color vuelve", 3.5)
				elif not mundo.basura.any(func(o): return o.vivo): son.toca("mejora"); hud.avisar("¡El arrecife está 100 % limpio!", 6)
			continue
		var r := r_base * (2.0 if (tiene_asp and es_flot) else 1.0)
		if q.p.distance_squared_to(centro) > r * r: continue
		var req: String = d.get("herramienta", "")
		if req != "" and not est.herramientas.has(req):
			if tiempo > t_pres: son.toca("lleno")
			_tope("Necesitas %s para recoger %s" % [Datos.HERRAMIENTAS[req].nombre, d.nombre])
			continue
		if est.carga + d.peso > val("bolsa"):
			if tiempo > t_pres: son.toca("lleno")
			_tope("Bolsa llena. Descárgala en el barco o muelle" if est.carga >= val("bolsa") else "%s no cabe. Descarga en el barco o muelle" % d.nombre); continue
		q.va = .001; est.basura.append(q.id); est.carga += d.peso; est.valor += q.valor

func en_barco() -> bool: return (Vector2(pos.x, pos.z).length() < 7.5 and pos.y > -11.5) or estado_mov == "barco"
func en_muelle() -> bool: return mundo.isla_muelle_pos != Vector3.ZERO and pos.distance_to(mundo.isla_muelle_pos) < 8.5
func en_estacion() -> bool: return en_barco() or en_muelle()

func _descargar() -> void:
	if est.carga == 0 or not en_estacion(): return
	est.monedas += est.valor; hud.avisar("Descargaste la basura: +%d monedas" % est.valor); est.carga = 0; est.valor = 0; son.toca("moneda"); guardar()

func falta(k: String) -> bool: return k != "traje" and est[k] < Datos.MEJORAS[k].costos.size() and est[k] > est.traje
func comprar(k: String) -> void:
	var c: Array = Datos.MEJORAS[k].costos
	if est[k] >= c.size() or est.monedas < c[est[k]] or falta(k): return
	est.monedas -= c[est[k]]; est[k] += 1; son.toca("mejora"); guardar(); abrir("Mejoras")

func comprar_herramienta(k: String) -> void:
	if not Datos.HERRAMIENTAS.has(k) or est.herramientas.has(k) or not en_estacion(): return
	var h: Dictionary = Datos.HERRAMIENTAS[k]
	if est.monedas < int(h.costo): return
	est.monedas -= int(h.costo); est.herramientas.append(k)
	son.toca("herramienta")
	_verificar_retos(); guardar(); abrir("Herramientas")

func activar_sonar() -> void:
	if not est.herramientas.has("sonar"): return
	t_sonar = 14.0
	if mundo.has_method("activar_sonar"): mundo.activar_sonar(pos)
	son.toca("sonar")
	hud.avisar("Sonar activo: basura, fauna y SOS revelados", 2.4)

func _rescate_datos(r: Dictionary) -> Dictionary: return r.datos if r.has("datos") else r
func _rescate_pos(r: Dictionary) -> Vector3:
	if r.has("nodo") and r.nodo is Node3D: return r.nodo.global_position
	if r.has("n") and r.n is Node3D: return r.n.global_position
	return r.get("p", r.get("pos", Vector3.ZERO))

func _liberar_rescate(r: Dictionary) -> void:
	if r.get("libre", false): return
	var rd := _rescate_datos(r)
	var req: String = rd.get("herramienta", "")
	if req != "" and not est.herramientas.has(req):
		son.toca("lleno")
		var h: Dictionary = Datos.HERRAMIENTAS[req]
		hud.avisar("Compra %s en el barco o muelle (%d monedas)" % [h.nombre, h.costo], 4.2)
		return
	if req != "": son.toca("corte")
	son.toca("rescate")
	mundo.liberar_rescate(r)
	var rid: String = r.get("id", rd.get("id", ""))
	var premio: int = int(rd.get("premio", 50))
	if not est.rescates.has(rid):
		est.rescates.append(rid); est.monedas += premio
	var cid: String = rd.get("criatura", "")
	if Datos.CRIATURAS.has(cid) and not est.criaturas.has(cid):
		est.criaturas.append(cid)
	if ruta_fija != null and ruta_fija.get("tipo", "") == "rescate": ruta_fija = null
	hud.avisar("¡Rescataste a %s! +%d monedas" % [rd.nombre, premio], 4.6)
	_verificar_retos(); guardar()

func progreso_reto(r: Dictionary) -> int:
	match r.tipo:
		"basura": return est.basura.size()
		"rescates": return est.rescates.size()
		"superficie": return 1 if est.salio_mar else 0
		"herramientas": return est.herramientas.size()
		"criaturas": return est.criaturas.size()
	return 0

func _verificar_retos() -> void:
	var gano := false
	for r in Datos.RETOS:
		if est.retos.has(r.id): continue
		if progreso_reto(r) >= int(r.meta):
			est.retos.append(r.id)
			est.monedas += int(r.premio)
			son.toca("mejora")
			hud.avisar("¡Reto completado: %s! +%d monedas" % [r.nombre, r.premio], 4.2)
			gano = true
	if gano: guardar()

func _descubrir(dt: float) -> void:
	var tiene_lint: bool = est.herramientas.has("linterna")
	for q in mundo.criaturas:
		if est.criaturas.has(q.id) or not Datos.CRIATURAS.has(q.id): continue
		var p := mundo.pos_criatura(q); var d: Dictionary = Datos.CRIATURAS[q.id]
		var rango: float = float(d.rango) * (1.6 if (tiene_lint and (p.y < -14.0 or pos.y < -14.0)) else 1.0)
		if p.distance_to(pos) < rango and (p - camara.position).normalized().dot(-camara.global_basis.z) > .6:
			q.mira += dt
			if q.mira > .7:
				est.criaturas.append(q.id); est.monedas += int(d.premio); son.toca("descubre")
				_mostrar_ficha(q.id, d); _verificar_retos(); guardar()
		else: q.mira = 0

func _acciones() -> void:
	accion = ""; rescate_cerca = null
	var d_res := 6.8
	for r in mundo.rescates:
		if r.get("libre", false): continue
		var d := _rescate_pos(r).distance_to(pos)
		if d < d_res: d_res = d; rescate_cerca = r
	if rescate_cerca != null:
		var rd := _rescate_datos(rescate_cerca)
		var req: String = rd.get("herramienta", "")
		if req == "" or est.herramientas.has(req): accion = "Liberar " + rd.nombre
		else: accion = "Falta: " + Datos.HERRAMIENTAS[req].nombre
		return
	if pos.distance_to(mundo.mural_pos) < 5.5: accion = "Volver a jugar" if est.mural else "Entrar al mural"
	elif pos.distance_to(mundo.pato_pos) < 5.5: accion = "Saludar"
	elif estado_mov == "superficie" and Vector2(pos.x, pos.z).length() < 7.2: accion = "Subir al barco"
	elif en_barco(): accion = "Mejorar equipo"
	elif en_muelle(): accion = "Tienda del muelle"

func _saludar() -> void:
	son.toca("cuac"); hud.avisar("Su Majestad el Pato. Cayó de un barco de juguetes y fundó su reino." + ("" if est.pato else " +40 monedas"), 5)
	if not est.pato: est.pato = true; est.monedas += 40; guardar()

# ---------- Mural: de 3D a pixel art ----------
func _espera(s: float): return get_tree().create_timer(s).timeout
func _pix(a: float) -> void: pixel.visible = a > 0; pixel.material.set_shader_parameter("alto", a)
func _entrar_mural() -> void:
	if modo != "juego": return
	modo = "paso"; entra = true; _soltar(); accion = ""; hud.t_aviso = 0; ficha.visible = false; son.toca("pixel"); await _espera(.25)
	for a in [240, 150, 96, 60, 38, 24]: _pix(a); await _espera(.13)
	await create_tween().tween_property(velo, "color:a", 1.0, .18).finished
	puzzle.visible = true; puzzle.abrir(); modo = "puzzle"; ult = Vector2i.ZERO; son.pixel(true); create_tween().tween_property(velo, "color:a", 0.0, .25)
func _salir_mural(ok: bool) -> void:
	if modo != "puzzle": return
	modo = "paso"; _soltar(); await create_tween().tween_property(velo, "color:a", 1.0, .18).finished
	entra = false; cuerpo.scale = Vector3.ONE; pos = mundo.mural_pos + mundo.mural_frente * 1.5; vel = Vector3.ZERO; estado_mov = "agua"; _pos_ant = pos
	puzzle.visible = false; puzzle.activo = false; son.pixel(false); create_tween().tween_property(velo, "color:a", 0.0, .2)
	for a in [24, 38, 60, 96, 150, 240]: _pix(a); await _espera(.1)
	_pix(0); modo = "juego"; cam_p = camara.position
	if ok and not est.mural: est.mural = true; est.monedas += Datos.MURAL.premio; son.toca("mejora"); hud.avisar("Los cardúmenes volvieron al arrecife. +%d monedas" % Datos.MURAL.premio, 5); guardar()

# ---------- Objetivo, rutas y marcas ----------
func _cerca():
	var d := 1e9; var r = null
	for q in mundo.basura:
		if not (q.vivo and q.va == 0 and -q.p.y < val("traje") + 1): continue
		var req: String = Datos.BASURA[q.tipo].get("herramienta", "")
		if req != "" and not est.herramientas.has(req): continue
		var e: float = q.p.distance_to(pos)
		if e < d: d = e; r = q.p
	return r

func _rescate_mas_cercano():
	var d := 1e9; var res = null
	for r in mundo.rescates:
		if r.get("libre", false): continue
		var e := _rescate_pos(r).distance_to(pos)
		if e < d: d = e; res = r
	return res

func _objetivo(dt: float) -> void:
	t_meta -= dt; var barco := Vector3(0, -5, 0)
	var destino_desc := mundo.isla_muelle_pos if (mundo.isla_muelle_pos != Vector3.ZERO and pos.distance_to(mundo.isla_muelle_pos) < pos.distance_to(barco)) else barco
	if ruta_fija != null and ruta_fija.p.distance_to(pos) < 6.5:
		hud.avisar("Llegaste a: %s" % ruta_fija.nombre, 2.4)
		ruta_fija = null
	if t_meta < 0:
		t_meta = .3; cerca_p = _cerca(); meta_p = cerca_p; var c: Array = Datos.MEJORAS.traje.costos
		if ruta_fija != null:
			meta_txt = "Rumbo a: %s" % ruta_fija.nombre; meta_p = ruta_fija.p
		elif est.basura.is_empty(): meta_txt = "Acércate a la basura para recogerla"
		elif est.carga >= val("bolsa") - 1: meta_txt = "Bolsa llena: llévala al barco o muelle"; meta_p = destino_desc
		elif est.rescates.is_empty() and not mundo.rescates.is_empty():
			var r0 = _rescate_mas_cercano()
			meta_txt = "¡SOS! Un animal atrapado necesita ayuda"
			meta_p = _rescate_pos(r0) if r0 else cerca_p
		elif est.traje == 0 and est.monedas >= c[0]: meta_txt = "Ya te alcanza para el traje. Ve al barco"; meta_p = destino_desc
		elif est.traje == 0 and est.monedas + est.valor >= c[0]: meta_txt = "Descarga y compra el traje"; meta_p = destino_desc
		elif not est.mural: meta_txt = "Encuentra el mural del coral"; meta_p = mundo.mural_pos
		elif est.traje == 0: meta_txt = "Junta %d monedas para el traje" % c[0]
		elif not est.salio_mar: meta_txt = "Sube a la superficie y visita la Isla Coralina"; meta_p = Vector3(Datos.ISLA.x, 1.5, Datos.ISLA.y)
		elif not mundo.basura.any(func(q): return q.get("hoya", false) and not q.vivo): meta_txt = "Baja a la hoya azul"; meta_p = Vector3(Datos.HOYA.x, -32, Datos.HOYA.y)
		elif meta_p: meta_txt = "Termina de limpiar: faltan %d" % (mundo.basura.size() - est.basura.size())
		else: meta_txt = "Arrecife limpio. ¡Gracias!" if est.carga == 0 else "Lleva la última carga al barco"; meta_p = null if est.carga == 0 else destino_desc
	hud.marcas = []; var es_barco: bool = meta_p == barco
	var es_rescate_meta: bool = (ruta_fija != null and ruta_fija.get("tipo", "") == "rescate") or (ruta_fija == null and meta_txt.begins_with("¡SOS!"))
	if meta_p and meta_p.distance_to(pos) > 4 and not es_rescate_meta:
		var ic := "B" if es_barco else ("★" if ruta_fija != null else "!")
		_marca(meta_p, ic, Hud.SOL, true)
	if not es_barco and Vector2(pos.x, pos.z).length() > 18: _marca(barco, "B", Hud.ESPUMA, true)
	# Balizas SOS: con sonar muestra los 6; sin sonar, como máximo los 2 más cercanos (siempre el 1.º y el 2.º si < 55m).
	var sos_lista := []
	for r in mundo.rescates:
		if r.get("libre", false): continue
		var rp := _rescate_pos(r)
		sos_lista.append([rp.distance_to(pos), rp])
	sos_lista.sort_custom(func(a, b): return a[0] < b[0])
	var max_sos := sos_lista.size() if t_sonar > 0.0 else mini(2, sos_lista.size())
	for i in max_sos:
		if t_sonar > 0.0 or i == 0 or sos_lista[i][0] < 55.0:
			_marca(sos_lista[i][1] + Vector3(0, .9, 0), "SOS", Hud.CORAL, true, true, false)
	# Pings de sonar: basura cercana y fauna sin descubrir.
	if t_sonar > 0.0:
		var b_pings := []
		for q in mundo.basura:
			if q.vivo and q.va == 0:
				var db: float = q.p.distance_to(pos)
				if db < 48.0 and db > 4.0: b_pings.append([db, q.p])
		b_pings.sort_custom(func(a, b): return a[0] < b[0])
		for i in mini(4, b_pings.size()): _marca(b_pings[i][1], "•", Color("#49f2ff"), true, false, true)
		var c_vistos := 0
		for q in mundo.criaturas:
			if c_vistos >= 3: break
			if not est.criaturas.has(q.id):
				var cp := mundo.pos_criatura(q)
				if cp.distance_to(pos) < 62.0: _marca(cp, "?", Color("#49f2ff"), true, false, true); c_vistos += 1
	else:
		var m = null; var d := 32.0
		for q in mundo.criaturas:
			if not est.criaturas.has(q.id):
				var e := mundo.pos_criatura(q).distance_to(pos)
				if e < d: d = e; m = mundo.pos_criatura(q)
		if m: _marca(m, "?", Hud.CORAL, false)

func _ajustar_zona_marca(s: Vector2, z: Vector2) -> Vector2:
	s = s.clamp(Vector2(60, 140), z - Vector2(170, 90))
	if s.x > z.x - 232.0 and s.y < 294.0:
		if (s.x - (z.x - 232.0)) <= (294.0 - s.y): s.x = z.x - 232.0
		else: s.y = 294.0
	if s.x < 245.0 and s.y > z.y - 255.0: s.y = z.y - 255.0
	if accion != "" and s.x > z.x - 560.0 and s.y > z.y - 195.0: s.y = z.y - 195.0
	return s

func _marca_libre(s: Vector2) -> bool:
	for q in hud.marcas:
		if absf(q.p.x - s.x) < 64.0 and absf(q.p.y - s.y) < 76.0: return false
	return true

func _marca(p: Vector3, x: String, c: Color, dist: bool, sos := false, sonar := false) -> void:
	var s := camara.unproject_position(p); var z := hud.size
	if camara.is_position_behind(p): s = z * .5 - (s - z * .5); s = z * .5 + (s - z * .5).normalized() * z.x
	s = _ajustar_zona_marca(s, z)
	if not _marca_libre(s):
		var buscado := false
		for anillo in range(1, 5):
			var dy := 78.0 * anillo; var dx := 68.0 * anillo
			var cands := [
				Vector2(s.x, s.y + dy), Vector2(s.x, s.y - dy),
				Vector2(s.x - dx, s.y), Vector2(s.x + dx, s.y),
				Vector2(s.x - dx, s.y + 78.0), Vector2(s.x - dx, s.y - 78.0),
				Vector2(s.x + dx, s.y + 78.0), Vector2(s.x + dx, s.y - 78.0),
			]
			for c0 in cands:
				var cand := _ajustar_zona_marca(c0, z)
				if _marca_libre(cand):
					s = cand; buscado = true; break
			if buscado: break
	hud.marcas.append({"p": s, "x": x, "c": c, "d": "%d m" % p.distance_to(pos) if dist else "", "sos": sos, "sonar": sonar})

# ---------- Ventanas ----------
func _estilo(c: Color, r := 22, mg := 16, som := Color.TRANSPARENT) -> StyleBoxFlat:
	var s := StyleBoxFlat.new(); s.bg_color = c; s.set_corner_radius_all(r); s.corner_detail = 10; s.set_content_margin_all(mg)
	if som.a > 0: s.border_color = som; s.border_width_bottom = 6
	return s
func _boton(x: String, c: Color, som: Color, col: Color, n := 28) -> Button:
	var b := Button.new(); b.text = x; b.focus_mode = Control.FOCUS_NONE; b.add_theme_font_override("font", hud.titulo); b.add_theme_font_size_override("font_size", n)
	for k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]: b.add_theme_color_override(k, col)
	b.add_theme_color_override("font_disabled_color", Color(Hud.TINTA, .6)); b.add_theme_stylebox_override("disabled", _estilo(Color(Hud.TINTA, .1), 18, 12))
	for k in ["normal", "hover"]: b.add_theme_stylebox_override(k, _estilo(c, 18, 12, som))
	b.add_theme_stylebox_override("pressed", _estilo(c.darkened(.12), 18, 12)); return b
func _label(x: String, n: int, c := Hud.TINTA, tit := false) -> Label:
	var l := Label.new(); l.text = x; l.add_theme_font_override("font", hud.titulo if tit else hud.letra); l.add_theme_font_size_override("font_size", n); l.add_theme_color_override("font_color", c); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; return l
func _barra(val_n: float, max_n: float, col: Color, alto := 14) -> ProgressBar:
	var pb := ProgressBar.new(); pb.show_percentage = false; pb.max_value = maxf(1.0, max_n); pb.value = clampf(val_n, 0.0, pb.max_value)
	pb.custom_minimum_size = Vector2(0, alto); pb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pb.add_theme_stylebox_override("background", _estilo(Color(Hud.TINTA, .14), int(alto * .5), 0))
	pb.add_theme_stylebox_override("fill", _estilo(col, int(alto * .5), 0))
	return pb

func _portada(capa: CanvasLayer) -> void:
	portada = Control.new(); portada.set_anchors_preset(Control.PRESET_FULL_RECT); portada.mouse_filter = Control.MOUSE_FILTER_IGNORE; capa.add_child(portada)
	var v := VBoxContainer.new(); v.position = Vector2(84, 84); v.custom_minimum_size = Vector2(620, 0); v.add_theme_constant_override("separation", 14); portada.add_child(v)
	var l := _label("Marea\nLimpia", 124, Hud.ESPUMA, true); l.add_theme_constant_override("line_spacing", -34); l.add_theme_color_override("font_shadow_color", Color(Hud.TINTA, .4)); l.add_theme_constant_override("shadow_offset_y", 7); l.add_theme_constant_override("shadow_offset_x", 0); v.add_child(l)
	var s := _label("Limpia el arrecife, rescata su fauna\ny explora desde la isla hasta el abismo.", 28, Hud.ESPUMA); s.add_theme_constant_override("outline_size", 7); s.add_theme_color_override("font_outline_color", Color(Hud.TINTA, .45)); v.add_child(s)
	var e := Control.new(); e.custom_minimum_size.y = 16; v.add_child(e)
	var b := _boton("Continuar" if est.basura.size() else "Al agua", Hud.CORAL, Color("#b9301f"), Color.WHITE, 42); b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN; b.custom_minimum_size = Vector2(290, 96); b.pressed.connect(empezar); v.add_child(b)

func empezar() -> void:
	if modo != "titulo" or not is_processing(): return
	portada.queue_free(); pixel.visible = false; modo = "juego"; cam_p = Vector3(999, 0, 0); hud.guia = est.basura.is_empty(); _soltar()
	if hud.guia: hud.avisar("Pulgar izquierdo: nadar. Pulgar derecho: mirar.", 6)

func _hacer_ficha(capa: CanvasLayer) -> void:
	ficha = PanelContainer.new(); ficha.add_theme_stylebox_override("panel", _estilo(Hud.ESPUMA, 24, 16)); ficha.mouse_filter = Control.MOUSE_FILTER_IGNORE; ficha.visible = false; ficha.custom_minimum_size = Vector2(620, 0); capa.add_child(ficha)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 18); h.mouse_filter = Control.MOUSE_FILTER_IGNORE; ficha.add_child(h)
	h.add_child(_foto("", 170, 130)); var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.mouse_filter = Control.MOUSE_FILTER_IGNORE; h.add_child(v)
	v.add_child(_label("", 20, Color("#c23321"))); v.add_child(_label("", 32, Hud.TINTA, true)); v.add_child(_label("", 21))
	for l in v.get_children(): l.custom_minimum_size.x = 384

func _foto(id: String, w: int, h: int) -> PanelContainer:
	var p := PanelContainer.new(); p.add_theme_stylebox_override("panel", _estilo(Color("#bfe9e6"), 18, 8)); p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var t := TextureRect.new(); t.custom_minimum_size = Vector2(w, h); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; t.mouse_filter = Control.MOUSE_FILTER_IGNORE; p.add_child(t)
	if id != "":
		var ruta := "res://texturas/foto_%s.png" % id
		if ResourceLoader.exists(ruta): t.texture = load(ruta)
	return p

func _mostrar_ficha(id: String, d: Dictionary) -> void:
	var h := ficha.get_child(0)
	var ruta := "res://texturas/foto_%s.png" % id
	if ResourceLoader.exists(ruta): h.get_child(0).get_child(0).texture = load(ruta)
	var v := h.get_child(1)
	v.get_child(0).text = "Nueva criatura, +%d monedas" % d.premio; v.get_child(1).text = d.nombre; v.get_child(2).text = d.dato; hud.t_aviso = 0
	ficha.modulate.a = 0; ficha.visible = true
	for i in 2: await get_tree().process_frame; ficha.reset_size() # el texto necesita un cuadro para saber cuántas líneas ocupa
	ficha.position = Vector2((hud.size.x - ficha.size.x) * .5, 100)
	if t_ficha: t_ficha.kill()
	var t := create_tween(); t_ficha = t; t.tween_property(ficha, "modulate:a", 1.0, .25); t.tween_interval(6.5); t.tween_property(ficha, "modulate:a", 0.0, .3); t.tween_callback(func(): ficha.visible = false)

func cerrar() -> void:
	if panel: panel.queue_free(); panel = null
	if modo == "panel": modo = "juego"

func abrir(p: String) -> void:
	if modo != "juego" and modo != "panel": return
	cerrar(); _soltar(); modo = "panel"; pestana = p; ficha.visible = false
	panel = ColorRect.new(); panel.color = Color(Hud.TINTA, .6); panel.set_anchors_preset(Control.PRESET_FULL_RECT); hud.get_parent().add_child(panel)
	var c := PanelContainer.new(); c.add_theme_stylebox_override("panel", _estilo(Hud.ESPUMA, 28, 22)); var z := Vector2(minf(1080, hud.size.x - 48), hud.size.y - 44); c.custom_minimum_size = z; c.position = (hud.size - z) * .5; panel.add_child(c)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 12); c.add_child(v)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 8); v.add_child(h)
	var tabs := (["Herramientas", "Mejoras"] if en_estacion() else ["Herramientas"]) + ["Retos", "Criaturas", "Mapa"]
	for k in tabs:
		var on: bool = k == p
		var b := _boton(k, Hud.MAR if on else Color(Hud.TINTA, .08), Color.TRANSPARENT, Color.WHITE if on else Hud.TINTA, 23)
		b.custom_minimum_size.y = 54; b.pressed.connect(abrir.bind(k)); h.add_child(b)
	var e := Control.new(); e.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(e)
	var x := _boton("Cerrar", Color(Hud.TINTA, .08), Color.TRANSPARENT, Hud.TINTA, 22); x.custom_minimum_size.y = 54; x.pressed.connect(cerrar); h.add_child(x)
	var s := ScrollContainer.new(); s.size_flags_vertical = Control.SIZE_EXPAND_FILL; s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; v.add_child(s)
	var q := VBoxContainer.new(); q.size_flags_horizontal = Control.SIZE_EXPAND_FILL; q.add_theme_constant_override("separation", 14); s.add_child(q)
	call("_ver_" + p.to_lower(), q)

func _ver_mejoras(q: VBoxContainer) -> void:
	q.add_child(_label("Tienes %d monedas" % est.monedas, 24, Hud.MAR, true))
	for k in Datos.MEJORAS:
		var m: Dictionary = Datos.MEJORAS[k]; var n: int = est[k]; var tope: bool = n >= m.costos.size()
		var card := PanelContainer.new(); card.add_theme_stylebox_override("panel", _estilo(Color("#e7f5f1"), 18, 14)); q.add_child(card)
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 18); card.add_child(h)
		var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 2); h.add_child(v)
		v.add_child(_label(m.nombre, 27, Hud.TINTA, true))
		v.add_child(_label(m.txt % m.valores[n] + ("" if tope else ". Siguiente: %s" % m.valores[n + 1]), 21))
		var b := _boton("Al máximo" if tope else "Pide traje" if falta(k) else str(m.costos[n]), Hud.SOL, Color("#c98a00"), Hud.TINTA, 27)
		b.custom_minimum_size = Vector2(180, 70); b.disabled = tope or falta(k) or est.monedas < m.costos[n]; b.pressed.connect(comprar.bind(k)); b.name = "compra_" + k; h.add_child(b)

func _ver_herramientas(q: VBoxContainer) -> void:
	var est_ok := en_estacion()
	var cab := HBoxContainer.new(); q.add_child(cab)
	cab.add_child(_label("Tienes %d monedas  •  %d/%d herramientas" % [est.monedas, est.herramientas.size(), Datos.HERRAMIENTAS.size()], 23, Hud.MAR, true))
	if not est_ok:
		q.add_child(_label("Acércate al barco o al muelle de la Isla Coralina para comprar herramientas.", 20, Color("#b9301f"), true))
	for k in Datos.HERRAMIENTAS:
		var h_dat: Dictionary = Datos.HERRAMIENTAS[k]; var tiene: bool = est.herramientas.has(k)
		var card := PanelContainer.new(); card.add_theme_stylebox_override("panel", _estilo(Color("#daf4e7") if tiene else Color("#e7f5f1"), 18, 14)); q.add_child(card)
		var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 16); card.add_child(row)
		var col := VBoxContainer.new(); col.size_flags_horizontal = Control.SIZE_EXPAND_FILL; col.add_theme_constant_override("separation", 3); row.add_child(col)
		col.add_child(_label(h_dat.nombre, 26, Hud.TINTA, true))
		var extra := " (Pulsa el botón Sonar o tecla Q)" if (k == "sonar" and tiene) else ""
		col.add_child(_label(h_dat.txt + extra, 20))
		if tiene:
			var eq := _boton("Equipada ✓", Color("#2a9d6f"), Color.TRANSPARENT, Color.WHITE, 22)
			eq.custom_minimum_size = Vector2(176, 64); eq.disabled = true
			eq.add_theme_color_override("font_disabled_color", Color.WHITE)
			eq.add_theme_stylebox_override("disabled", _estilo(Color("#2a9d6f"), 16, 10))
			eq.name = "compra_h_" + k; row.add_child(eq)
		else:
			var b := _boton(str(h_dat.costo), Hud.SOL, Color("#c98a00"), Hud.TINTA, 26)
			b.custom_minimum_size = Vector2(176, 64)
			b.disabled = (not est_ok) or est.monedas < int(h_dat.costo)
			b.pressed.connect(comprar_herramienta.bind(k)); b.name = "compra_h_" + k; row.add_child(b)

func _ver_retos(q: VBoxContainer) -> void:
	q.add_child(_label("Retos completados: %d / %d  •  Rescates: %d / %d" % [est.retos.size(), Datos.RETOS.size(), est.rescates.size(), Datos.RESCATES.size()], 23, Hud.MAR, true))
	for r in Datos.RETOS:
		var listo: bool = est.retos.has(r.id)
		var prog := mini(progreso_reto(r), int(r.meta))
		var card := PanelContainer.new(); card.add_theme_stylebox_override("panel", _estilo(Color("#daf4e7") if listo else Color("#e9f5f2"), 18, 14)); q.add_child(card)
		var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 16); card.add_child(row)
		var col := VBoxContainer.new(); col.size_flags_horizontal = Control.SIZE_EXPAND_FILL; col.add_theme_constant_override("separation", 6); row.add_child(col)
		col.add_child(_label(r.nombre, 25, Hud.TINTA, true))
		col.add_child(_label(r.desc, 19))
		var pr := HBoxContainer.new(); pr.add_theme_constant_override("separation", 10); col.add_child(pr)
		pr.add_child(_barra(prog, int(r.meta), Color("#2a9d6f") if listo else Hud.MAR, 12))
		var pl := _label("%d/%d" % [prog, int(r.meta)], 18, Hud.TINTA, true); pl.size_flags_horizontal = Control.SIZE_SHRINK_END; pl.custom_minimum_size.x = 64; pr.add_child(pl)
		var badge := PanelContainer.new(); badge.add_theme_stylebox_override("panel", _estilo(Color("#2a9d6f") if listo else Hud.SOL, 14, 10))
		badge.custom_minimum_size = Vector2(150, 52); badge.size_flags_vertical = Control.SIZE_SHRINK_CENTER; row.add_child(badge)
		var bl := _label("¡Listo! ✓" if listo else "+%d" % int(r.premio), 22, Color.WHITE if listo else Hud.TINTA, true)
		bl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; badge.add_child(bl)

func _nombre_zona(zid: String) -> String:
	for z in Datos.ZONAS:
		if z.id == zid: return z.nombre
	return "Arrecife"

func _ver_criaturas(q: VBoxContainer) -> void:
	q.add_child(_label("Descubiertas: %d / %d especies" % [est.criaturas.size(), Datos.CRIATURAS.size()], 23, Hud.MAR, true))
	var grid := GridContainer.new(); grid.columns = 3; grid.add_theme_constant_override("h_separation", 14); grid.add_theme_constant_override("v_separation", 14)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL; q.add_child(grid)
	for k in Datos.CRIATURAS:
		var d: Dictionary = Datos.CRIATURAS[k]; var si: bool = est.criaturas.has(k)
		var card := PanelContainer.new(); card.add_theme_stylebox_override("panel", _estilo(Color("#e4f5ef") if si else Color("#ddeae8"), 18, 12))
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL; grid.add_child(card)
		var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 6); card.add_child(v)
		var f := _foto(k, 160, 124); v.add_child(f)
		v.add_child(_label(d.nombre if si else "Sin descubrir", 22, Hud.TINTA, true))
		var zona_txt := _nombre_zona(d.get("zona", ""))
		if si: v.add_child(_label(d.dato, 17))
		else:
			v.add_child(_label("Zona: %s. Acércate para descubrirla." % zona_txt, 17, Color(Hud.TINTA, .72)))
			f.get_child(0).modulate = Color(0, .1, .15, .28)
	var pato_card := PanelContainer.new(); pato_card.add_theme_stylebox_override("panel", _estilo(Color("#fff3d1") if est.pato else Color("#e5efed"), 16, 12)); q.add_child(pato_card)
	pato_card.add_child(_label("Rareza: Su Majestad el Pato, con corona y todo." if est.pato else "Rareza: dicen que alguien muy amarillo vive al borde del arrecife.", 20, Hud.TINTA, est.pato))

# ---------- Mapa batimétrico e interactivo ----------
func _mapa_px(p2: Vector2) -> Vector2i:
	return Vector2i(((Vector2.ONE - p2 / MAPA_R) * .5 * MAPA_N).clamp(Vector2.ZERO, Vector2(MAPA_N - 1, MAPA_N - 1)))

func _mapa_mezcla(im: Image, px: int, py: int, col: Color) -> void:
	if px < 0 or py < 0 or px >= MAPA_N or py >= MAPA_N: return
	if col.a >= .999: im.set_pixel(px, py, col)
	else:
		var base := im.get_pixel(px, py)
		im.set_pixel(px, py, base.lerp(Color(col.r, col.g, col.b, 1.0), col.a) if base.a > .01 else col)

func _mapa_disco(im: Image, c: Vector2i, r: int, col: Color, borde := Color.TRANSPARENT) -> void:
	var rb := r + (1 if borde.a > 0 else 0)
	for dy in range(-rb, rb + 1):
		for dx in range(-rb, rb + 1):
			var d2 := dx * dx + dy * dy
			var px := c.x + dx; var py := c.y + dy
			if d2 <= r * r: _mapa_mezcla(im, px, py, col)
			elif borde.a > 0 and d2 <= rb * rb: _mapa_mezcla(im, px, py, borde)

func _mapa_anillo(im: Image, c: Vector2i, r: int, col: Color) -> void:
	for dy in range(-r - 1, r + 2):
		for dx in range(-r - 1, r + 2):
			var d := sqrt(float(dx * dx + dy * dy))
			if absf(d - r) <= .9: _mapa_mezcla(im, c.x + dx, c.y + dy, col)

func _mapa_linea(im: Image, a: Vector2i, b: Vector2i, col: Color) -> void:
	var pasos := maxi(1, int(Vector2(a).distance_to(Vector2(b))))
	for i in range(0, pasos + 1, 2):
		var p := Vector2i(Vector2(a).lerp(Vector2(b), float(i) / pasos))
		_mapa_mezcla(im, p.x, p.y, col)

func _mapa_flecha_jugador(im: Image, c: Vector2i, ang: float) -> void:
	var f := Vector2(-sin(ang), -cos(ang)).normalized()
	var s := Vector2(-f.y, f.x)
	var p0 := Vector2(c) + f * 7.5
	var p1 := Vector2(c) - f * 4.5 + s * 5.0
	var p2 := Vector2(c) - f * 4.5 - s * 5.0
	var lo := Vector2i(int(minf(p0.x, minf(p1.x, p2.x))) - 1, int(minf(p0.y, minf(p1.y, p2.y))) - 1)
	var hi := Vector2i(int(maxf(p0.x, maxf(p1.x, p2.x))) + 1, int(maxf(p0.y, maxf(p1.y, p2.y))) + 1)
	var cross2 := func(u: Vector2, v: Vector2, w: Vector2) -> float: return (v.x - u.x) * (w.y - u.y) - (v.y - u.y) * (w.x - u.x)
	for py in range(maxi(0, lo.y), mini(MAPA_N, hi.y + 1)):
		for px in range(maxi(0, lo.x), mini(MAPA_N, hi.x + 1)):
			var pt := Vector2(px, py)
			var c1: float = cross2.call(p0, p1, pt); var c2: float = cross2.call(p1, p2, pt); var c3: float = cross2.call(p2, p0, pt)
			if (c1 >= -10 and c2 >= -10 and c3 >= -10) or (c1 <= 10 and c2 <= 10 and c3 <= 10):
				var dentro := (c1 >= 0 and c2 >= 0 and c3 >= 0) or (c1 <= 0 and c2 <= 0 and c3 <= 0)
				im.set_pixel(px, py, Hud.CORAL if dentro else Color.WHITE)

func _asegurar_cache_mapa() -> void:
	if _mapa_h.size() == MAPA_N * MAPA_N: return
	_mapa_h.resize(MAPA_N * MAPA_N)
	for y in MAPA_N:
		for x in MAPA_N:
			var p := Vector2(1.0 - (x + .5) / MAPA_N * 2.0, 1.0 - (y + .5) / MAPA_N * 2.0) * MAPA_R
			_mapa_h[y * MAPA_N + x] = mundo.altura(p.x, p.y) if p.length() <= 126.0 else -999.0

func _fijar_ruta(p: Vector3, nombre: String, tipo: String) -> void:
	ruta_fija = {"p": p, "nombre": nombre, "tipo": tipo}
	t_meta = 0.0
	cerrar()
	hud.avisar("Guía activada: %s" % nombre, 2.8)

func _ver_mapa(q: VBoxContainer) -> void:
	_asegurar_cache_mapa()
	var im := Image.create_empty(MAPA_N, MAPA_N, false, Image.FORMAT_RGBA8)
	var tiene_sonar: bool = est.herramientas.has("sonar")
	for y in MAPA_N:
		for x in MAPA_N:
			var a := _mapa_h[y * MAPA_N + x]
			if a < -500.0: continue
			var p := Vector2(1.0 - (x + .5) / MAPA_N * 2.0, 1.0 - (y + .5) / MAPA_N * 2.0) * MAPA_R
			var c: Color
			if a > .02:
				c = Color("#f4da95").lerp(Color("#4cb664"), clampf((a - .45) / 1.4, 0.0, 1.0))
				if a < .24: c = c.lerp(Color("#fffdf2"), .45)
			else:
				c = Color("#e8d396").lerp(Color("#6fd8ca"), clampf(-a / 11.0, 0.0, 1.0)) if a > -11.0 else Color("#6fd8ca").lerp(Color("#123972"), clampf((-a - 11.0) / 30.0, 0.0, 1.0))
				if absf(fmod(a, 8.0)) < .32: c = c.darkened(.1)
				var w := Vector2i(((p / Datos.LADO + Vector2.ONE * .5) * Mundo.MAPA).clampf(0, Mundo.MAPA - 1))
				var g := c.get_luminance() * .72
				c = Color(g, g, g * .95).lerp(c, mundo.vida[w.y * Mundo.MAPA + w.x])
			im.set_pixel(x, y, c)
	# Aro de la Hoya Azul
	_mapa_anillo(im, _mapa_px(Datos.HOYA), 16, Color("#56b8ff", .75))
	# Focos de basura restante (más brillantes y exactos con Sonar)
	var col_bas := Color("#66f6ff") if tiene_sonar else Color("#ffae33", .9)
	for bq in mundo.basura:
		if not bq.vivo: continue
		var bp := _mapa_px(Vector2(bq.p.x, bq.p.z))
		if tiene_sonar: _mapa_disco(im, bp, 1, col_bas)
		else: _mapa_mezcla(im, bp.x, bp.y, col_bas)
	# Línea de ruta activa
	var px_jug := _mapa_px(Vector2(pos.x, pos.z))
	if ruta_fija != null:
		var px_r := _mapa_px(Vector2(ruta_fija.p.x, ruta_fija.p.z))
		_mapa_linea(im, px_jug, px_r, Color("#ffe159"))
		_mapa_anillo(im, px_r, 6, Color("#ffe159"))
	# Hitos principales: barco, muelle de la isla, mural, pato
	_mapa_disco(im, _mapa_px(Vector2.ZERO), 4, Color.WHITE, Hud.TINTA)
	if mundo.isla_muelle_pos != Vector3.ZERO: _mapa_disco(im, _mapa_px(Vector2(mundo.isla_muelle_pos.x, mundo.isla_muelle_pos.z)), 3, Color("#d4924c"), Hud.TINTA)
	_mapa_disco(im, _mapa_px(Datos.MURAL.pos), 3, Color("#6dffb0") if est.mural else Hud.SOL, Hud.TINTA)
	if est.pato: _mapa_disco(im, _mapa_px(Datos.PATO), 3, Color("#ff8fe0"), Hud.TINTA)
	# Balizas SOS de animales atrapados
	for r in mundo.rescates:
		if r.get("libre", false): continue
		var rp := _mapa_pos_rescate_2d(r)
		_mapa_anillo(im, _mapa_px(rp), 6, Hud.SOL)
		_mapa_disco(im, _mapa_px(rp), 3, Hud.CORAL, Color.WHITE)
	# Flecha direccional del jugador
	_mapa_flecha_jugador(im, px_jug, cam_g)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 22); q.add_child(h)
	var map_wrap := PanelContainer.new(); map_wrap.add_theme_stylebox_override("panel", _estilo(Hud.TINTA, 22, 8)); map_wrap.size_flags_vertical = Control.SIZE_SHRINK_BEGIN; h.add_child(map_wrap)
	var t := TextureRect.new(); t.texture = ImageTexture.create_from_image(im); t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR; t.custom_minimum_size = Vector2(440, 440); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; map_wrap.add_child(t)
	var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 10); h.add_child(v)
	v.add_child(_label("Arrecife %d %% limpio" % int(limpio() * 100), 28, Hud.TINTA, true))
	v.add_child(_label("Rescates: %d/%d  •  Fauna: %d/%d  •  Herramientas: %d/%d" % [est.rescates.size(), Datos.RESCATES.size(), est.criaturas.size(), Datos.CRIATURAS.size(), est.herramientas.size(), Datos.HERRAMIENTAS.size()], 18, Hud.MAR, true))
	# Progreso por zonas
	if mundo.has_method("progreso_zonas"):
		var zbox := PanelContainer.new(); zbox.add_theme_stylebox_override("panel", _estilo(Color("#e6f4f0"), 14, 10)); v.add_child(zbox)
		var zv := VBoxContainer.new(); zv.add_theme_constant_override("separation", 5); zbox.add_child(zv)
		for zinfo in mundo.progreso_zonas():
			var zr := HBoxContainer.new(); zr.add_theme_constant_override("separation", 8); zv.add_child(zr)
			var zn := _label(zinfo.nombre, 16, Hud.TINTA, true); zn.custom_minimum_size.x = 148; zn.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN; zr.add_child(zn)
			var pct := int(zinfo.pct)
			zr.add_child(_barra(pct, 100.0, Color("#2a9d6f") if pct >= 100 else Hud.MAR, 10))
			var zp := _label("%d%%" % pct, 15, Hud.TINTA, true); zp.custom_minimum_size.x = 46; zp.size_flags_horizontal = Control.SIZE_SHRINK_END; zp.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; zr.add_child(zp)
	# Botones de ruta interactivos
	var rg := GridContainer.new(); rg.columns = 2; rg.add_theme_constant_override("h_separation", 8); rg.add_theme_constant_override("v_separation", 8); v.add_child(rg)
	var r_sig = _rescate_mas_cercano()
	var b_res := _boton("Seguir rescate", Hud.CORAL, Color("#b9301f"), Color.WHITE, 18); b_res.disabled = r_sig == null; b_res.custom_minimum_size.y = 44
	if r_sig != null: b_res.pressed.connect(_fijar_ruta.bind(_rescate_pos(r_sig), _rescate_datos(r_sig).nombre, "rescate"))
	rg.add_child(b_res)
	var p_isla := mundo.isla_muelle_pos if mundo.isla_muelle_pos != Vector3.ZERO else Vector3(Datos.ISLA.x, 1.5, Datos.ISLA.y)
	var b_isla := _boton("Ir a la Isla", Color("#3ea86b"), Color("#29784a"), Color.WHITE, 18); b_isla.custom_minimum_size.y = 44; b_isla.pressed.connect(_fijar_ruta.bind(p_isla, "Isla Coralina", "isla")); rg.add_child(b_isla)
	var b_barco := _boton("Ir al Barco", Hud.MAR, Color("#0b5e6d"), Color.WHITE, 18); b_barco.custom_minimum_size.y = 44; b_barco.pressed.connect(_fijar_ruta.bind(Vector3(0, 0, 0), "Barco", "barco")); rg.add_child(b_barco)
	var b_hoya := _boton("Ir a Hoya Azul", Color("#1e5aa8"), Color("#123972"), Color.WHITE, 18); b_hoya.custom_minimum_size.y = 44; b_hoya.pressed.connect(_fijar_ruta.bind(Vector3(Datos.HOYA.x, -30, Datos.HOYA.y), "Hoya Azul", "hoya")); rg.add_child(b_hoya)
	var bc = _cerca()
	var b_bas := _boton("Basura cercana", Hud.SOL, Color("#c98a00"), Hud.TINTA, 18); b_bas.disabled = bc == null; b_bas.custom_minimum_size.y = 44
	if bc != null: b_bas.pressed.connect(_fijar_ruta.bind(bc, "Basura cercana", "basura"))
	rg.add_child(b_bas)
	if ruta_fija != null:
		var b_off := _boton("Quitar ruta", Color(Hud.TINTA, .12), Color.TRANSPARENT, Hud.TINTA, 18); b_off.custom_minimum_size.y = 44
		b_off.pressed.connect(func(): ruta_fija = null; abrir("Mapa")); rg.add_child(b_off)
	v.add_child(_label("Flecha coral: tú • Blanco: barco • Verde: isla • Rojo/oro: SOS • %s: basura" % ("Cian (sonar)" if tiene_sonar else "Ámbar"), 16, Color(Hud.TINTA, .82)))
	var b := _boton("Empezar de cero", Color(Hud.TINTA, .08), Color.TRANSPARENT, Hud.TINTA, 19); b.name = "borrar"; b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN; v.add_child(b)
	b.pressed.connect(func():
		if b.has_meta("ya"): est = nueva(); FileAccess.open(ARCHIVO, FileAccess.WRITE).store_string(JSON.stringify(est)); get_tree().reload_current_scene()
		else: b.set_meta("ya", true); b.text = "Toca otra vez para borrar")

func _mapa_pos_rescate_2d(r: Dictionary) -> Vector2:
	var p := _rescate_pos(r)
	return Vector2(p.x, p.z)
