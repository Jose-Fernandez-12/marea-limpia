extends Node3D
const ARCHIVO := "user://partida.json"
var est := {}
var modo := "titulo" # titulo, juego, paso, puzzle, panel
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
var sombra := MeshInstance3D.new()
var pixel := ColorRect.new()
var velo := ColorRect.new()
var panel: Control
var portada: Control
var ficha: PanelContainer
var pos := Vector3(0, -10, 13)
var vel := Vector3.ZERO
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
var raton := -1 # dedo que Godot ya convierte en clic
var segundos := {}
var cuadros := 0
var t_cuadros := -4.0
var pestana := ""

func nueva() -> Dictionary: return {"v": 1, "monedas": 0, "carga": 0, "valor": 0, "basura": [], "traje": 0, "bolsa": 0, "aletas": 0, "guante": 0, "criaturas": [], "mural": false, "pato": false, "mudo": false, "pos": []}
func val(k: String) -> float: return Datos.MEJORAS[k].valores[int(est[k])]
func cargar() -> void:
	est = nueva()
	if FileAccess.file_exists(ARCHIVO):
		var d = JSON.parse_string(FileAccess.get_file_as_string(ARCHIVO))
		if d is Dictionary and d.get("v") == 1.0: est.merge(d, true)
	for k in ["monedas", "carga", "valor", "traje", "bolsa", "aletas", "guante"]: est[k] = int(est[k])
	est.basura = est.basura.map(func(x): return int(x))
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
	camara.fov = 62; camara.near = .15; camara.far = 260; add_child(camara)
	buzo = mundo.personaje("buzo"); add_child(cuerpo); cuerpo.add_child(buzo); anim = buzo.find_children("*", "AnimationPlayer", true, false)[0]; anim.play("flotar")
	burbujas.amount = 14; burbujas.lifetime = 2.2; burbujas.local_coords = false; burbujas.randomness = 1.0; burbujas.direction = Vector3.UP; burbujas.spread = 14; burbujas.gravity = Vector3(0, 1.4, 0); burbujas.initial_velocity_min = .6; burbujas.initial_velocity_max = 1.3; burbujas.scale_amount_min = .4; burbujas.scale_amount_max = 1.3
	var em := SphereMesh.new(); em.radius = .055; em.height = .11; em.radial_segments = 18; em.rings = 10; em.material = mundo.mat_agua(6); burbujas.mesh = em; add_child(burbujas)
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
		if m == null: m = n.mesh.surface_get_material(0)
		var k: String = m.shader.resource_path + n.get_class()
		if not muestras.has(k): muestras[k] = n
	mundo.visible = false; cuerpo.visible = false; sombra.visible = false; burbujas.visible = false; portada.visible = false; hud.visible = false
	camara.position = Vector3(0, -8, 0); b.max_value = muestras.size() + 1
	for i in 2: await RenderingServer.frame_post_draw
	for k in muestras:
		var c: GeometryInstance3D = muestras[k].duplicate(0); c.visible = true; c.visibility_range_end = 0; c.position = Vector3(0, 0, -2); c.rotation = Vector3.ZERO; c.scale = Vector3.ONE * .004; c.extra_cull_margin = 100
		if c is CPUParticles3D: c.emitting = true; c.preprocess = 1.0
		camara.add_child(c); await RenderingServer.frame_post_draw; c.queue_free(); b.value += 1
	mundo.visible = true; cuerpo.visible = true; burbujas.visible = true; portada.visible = true; hud.visible = true; set_process(true)
	for i in 2: await RenderingServer.frame_post_draw
	var t := create_tween(); t.tween_property(fondo, "modulate:a", 0.0, .35); t.tween_callback(fondo.queue_free)
func _restaurar() -> void:
	for q in mundo.basura: q.vivo = not est.basura.has(q.id); q.nodo.visible = q.vivo
	mundo.calcular_vida(true)
	if est.pos.size() == 4: pos = Vector3(est.pos[0], est.pos[1], est.pos[2]); cam_g = est.pos[3]; giro = cam_g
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
			if accion == "Mejorar equipo": abrir("Mejoras")
			elif accion == "Saludar": _saludar()
			elif accion != "": _entrar_mural()
		"bitacora": abrir("Criaturas")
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
func _nadar(dt: float) -> void:
	var e := ejes(); var vmax := val("aletas"); mira -= dt
	if ver_id < 0: cam_g -= e.x * 1.15 * dt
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
	var r2 := Vector2(pos.x, pos.z)
	if r2.length() > Datos.LIMITE: r2 = r2.limit_length(Datos.LIMITE); pos.x = r2.x; pos.z = r2.y; _tope("La corriente te devuelve. Más allá habrá nuevas zonas")
	var su := mundo.altura(pos.x, pos.z) + .95; var hondo := -val("traje")
	if pos.y < hondo:
		pos.y = lerpf(pos.y, hondo, minf(1, dt * 6))
		if q.y < -.8: son.toca("lleno") if tiempo > t_pres else null; _tope("Demasiada presión. Tu traje aguanta %d m" % val("traje"))
	pos.y = clampf(pos.y, su, maxf(su, -1.0))
func _tope(x: String) -> void: if tiempo > t_pres: t_pres = tiempo + 6; hud.avisar(x, 3.2)
func _postura(dt: float) -> void:
	var v := vel.length() if modo == "juego" else 0.0; var k := clampf(v / val("aletas"), 0, 1)
	if v > .5: giro = lerp_angle(giro, atan2(vel.x, vel.z), minf(1, dt * 6)); inc = lerpf(inc, asin(clampf(vel.y / v, -1, 1)) * .85, minf(1, dt * 5))
	else: inc = lerpf(inc, 0, minf(1, dt * 2))
	var ac := smoothstep(.08, .55, k); buzo.rotation.x = lerp_angle(buzo.rotation.x, lerpf(.42, 1.42, ac), minf(1, dt * 5)); buzo.position = Basis(Vector3.RIGHT, buzo.rotation.x) * Vector3(0, -.82, 0)
	cuerpo.position = pos + Vector3(0, sin(tiempo * 1.5) * .08, 0); cuerpo.rotation = Vector3(-inc, giro, clampf(angle_difference(giro, atan2(vel.x, vel.z)), -.5, .5) * -k)
	var a := "nadar" if k > .22 else "flotar"
	if anim.current_animation != a: anim.play(a, .45)
	anim.speed_scale = .6 + k * .75 if a == "nadar" else .8
	burbujas.position = cuerpo.global_transform * (buzo.transform * Vector3(0, 1.3, .4)); var n := mundo.normal(pos.x, pos.z)
	var alto := pos.y - mundo.altura(pos.x, pos.z); sombra.transform = Transform3D(Basis(Quaternion(Vector3.UP, n)).scaled(Vector3.ONE * (1 + alto * .12)), mundo.suelo(pos.x, pos.z, .12)); sombra.mesh.material.set_shader_parameter("fuerza", .42 * clampf(1 - alto / 11.0, 0, 1))
func _camara(dt: float) -> void:
	if modo == "titulo":
		var a := tiempo * .04 + 2.5; camara.position = Vector3(sin(a) * 13, maxf(-11.5, mundo.altura(sin(a) * 13, cos(a) * 13) + 2.5), cos(a) * 13); camara.look_at(Vector3(0, -10.5, 0)); return
	if modo == "paso":
		var o := mundo.mural.position + mundo.mural_frente * 4.4 + Vector3(0, 3.4, 0); camara.position = camara.position.lerp(o, 1 - exp(-dt * 3.6)); camara.look_at(mundo.mural.position + Vector3(0, 3.35, 0)); return
	var f := Vector3(sin(cam_g) * cos(cam_i), sin(cam_i), cos(cam_g) * cos(cam_i)); var q := pos - f * 5.8 + Vector3(0, 1.75, 0)
	# Si algo se atraviesa entre la cámara y el buzo, la cámara se acerca.
	var rayo := q - pos; var largo := rayo.length(); rayo /= largo; var libre := largo
	for h in mundo.choques:
		var v: Vector3 = pos - h[0]; var b := v.dot(rayo); var c: float = v.length_squared() - h[1] * h[1]
		if c > 0 and b < 0 and b * b > c: libre = minf(libre, -b - sqrt(b * b - c) - .15)
	q = pos + rayo * clampf(libre, 2.4, largo)
	q.y = clampf(q.y, mundo.altura(q.x, q.z) + .7, -.45)
	if cam_p.distance_to(q) > 30: cam_p = q
	cam_p = cam_p.lerp(q, 1 - exp(-dt * 9)); camara.position = cam_p; camara.look_at(pos + f * 4 + Vector3(0, 1.25, 0))
const TONOS := [[0.0, "#35c3cd", .015], [-14.0, "#1d9fb4", .0185], [-26.0, "#1482a8", .021], [-44.0, "#11589a", .022]]
func _ambiente() -> void:
	var y := camara.position.y; var i := 0
	while i < TONOS.size() - 2 and y < TONOS[i + 1][0]: i += 1
	var k := clampf((TONOS[i][0] - y) / (TONOS[i][0] - TONOS[i + 1][0]), 0, 1); var c := Color(TONOS[i][1]).lerp(Color(TONOS[i + 1][1]), k)
	amb.fog_light_color = c; amb.background_color = c; amb.fog_density = lerpf(TONOS[i][2], TONOS[i + 1][2], k); var h := clampf((-y - 16) / 26.0, 0, 1)
	amb.ambient_light_energy = .74 - h * .14; sol.light_energy = 1.0 - h * .65; var lp := pos + Vector3(sin(giro) * 2, 1.4, cos(giro) * 2); RenderingServer.global_shader_parameter_set("foco", Vector4(lp.x, lp.y, lp.z, h * .8 if modo != "titulo" else 0.0))
	var l := c.srgb_to_linear() * 1.55; RenderingServer.global_shader_parameter_set("horizonte", Vector4(l.r, l.g, l.b, 1 - h))

# ---------- Basura y economía ----------
func limpio() -> float: return est.basura.size() / float(mundo.basura.size())
func _recoger(dt: float) -> void:
	var r := val("guante")
	for q in mundo.basura:
		if not q.vivo: continue
		if q.va > 0:
			q.va += dt * 2.8; var k := minf(1, q.va); q.nodo.position = q.p.lerp(pos, k * k); q.nodo.scale = Vector3.ONE * q.esc * (1 - k * .75); q.nodo.rotate_y(dt * 9)
			if k >= 1:
				q.vivo = false; q.nodo.visible = false; son.toca("recoge"); mundo.limpiar(q); guardar()
				if est.basura.size() == 1: hud.avisar("¡Bien! Donde limpias, el color vuelve", 3.5)
				elif not mundo.basura.any(func(o): return o.vivo): son.toca("mejora"); hud.avisar("¡El arrecife está 100 % limpio!", 6)
			continue
		if q.p.distance_squared_to(pos) > r * r: continue
		var d: Dictionary = Datos.BASURA[q.tipo]
		if est.carga + d.peso > val("bolsa"):
			if tiempo > t_pres: son.toca("lleno")
			_tope("Bolsa llena. Descárgala en el barco" if est.carga >= val("bolsa") else "%s no cabe. Descarga en el barco" % d.nombre); continue
		q.va = .001; est.basura.append(q.id); est.carga += d.peso; est.valor += q.valor
func en_barco() -> bool: return Vector2(pos.x, pos.z).length() < 7.5 and pos.y > -11.5
func _descargar() -> void:
	if est.carga == 0 or not en_barco(): return
	est.monedas += est.valor; hud.avisar("Descargaste la basura: +%d monedas" % est.valor); est.carga = 0; est.valor = 0; son.toca("moneda"); guardar()
func falta(k: String) -> bool: return k != "traje" and est[k] < Datos.MEJORAS[k].costos.size() and est[k] > est.traje
func comprar(k: String) -> void:
	var c: Array = Datos.MEJORAS[k].costos
	if est[k] >= c.size() or est.monedas < c[est[k]] or falta(k): return
	est.monedas -= c[est[k]]; est[k] += 1; son.toca("mejora"); guardar(); abrir("Mejoras")
func _descubrir(dt: float) -> void:
	for q in mundo.criaturas:
		if est.criaturas.has(q.id): continue
		var p := mundo.pos_criatura(q); var d: Dictionary = Datos.CRIATURAS[q.id]
		if p.distance_to(pos) < d.rango and (p - camara.position).normalized().dot(-camara.global_basis.z) > .6:
			q.mira += dt
			if q.mira > .7: est.criaturas.append(q.id); est.monedas += d.premio; son.toca("descubre"); _mostrar_ficha(q.id, d); guardar()
		else: q.mira = 0
func _acciones() -> void:
	accion = "Mejorar equipo" if en_barco() else ""
	if pos.distance_to(mundo.mural_pos) < 5.5: accion = "Volver a jugar" if est.mural else "Entrar al mural"
	elif pos.distance_to(mundo.pato_pos) < 5.5: accion = "Saludar"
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
	entra = false; cuerpo.scale = Vector3.ONE; pos = mundo.mural_pos + mundo.mural_frente * 1.5; vel = Vector3.ZERO
	puzzle.visible = false; puzzle.activo = false; son.pixel(false); create_tween().tween_property(velo, "color:a", 0.0, .2)
	for a in [24, 38, 60, 96, 150, 240]: _pix(a); await _espera(.1)
	_pix(0); modo = "juego"; cam_p = camara.position
	if ok and not est.mural: est.mural = true; est.monedas += Datos.MURAL.premio; son.toca("mejora"); hud.avisar("Los cardúmenes volvieron al arrecife. +%d monedas" % Datos.MURAL.premio, 5); guardar()

# ---------- Objetivo y marcas ----------
func _cerca():
	var d := 1e9; var r = null
	for q in mundo.basura:
		if q.vivo and q.va == 0 and -q.p.y < val("traje") + 1:
			var e: float = q.p.distance_to(pos)
			if e < d: d = e; r = q.p
	return r
func _objetivo(dt: float) -> void:
	t_meta -= dt; var barco := Vector3(0, -5, 0)
	if t_meta < 0:
		t_meta = .3; cerca_p = _cerca(); meta_p = cerca_p; var c: Array = Datos.MEJORAS.traje.costos
		if est.basura.is_empty(): meta_txt = "Acércate a la basura para recogerla"
		elif est.carga >= val("bolsa") - 1: meta_txt = "Bolsa llena: llévala al barco"; meta_p = barco
		elif est.traje == 0 and est.monedas >= c[0]: meta_txt = "Ya te alcanza para el traje. Ve al barco"; meta_p = barco
		elif est.traje == 0 and est.monedas + est.valor >= c[0]: meta_txt = "Descarga y compra el traje"; meta_p = barco
		elif not est.mural: meta_txt = "Encuentra el mural del coral"; meta_p = mundo.mural_pos
		elif est.traje == 0: meta_txt = "Junta %d monedas para el traje" % c[0]
		elif not mundo.basura.any(func(q): return q.id >= 60 and not q.vivo): meta_txt = "Baja a la hoya azul"; meta_p = Vector3(Datos.HOYA.x, -32, Datos.HOYA.y)
		elif meta_p: meta_txt = "Termina de limpiar: faltan %d" % (mundo.basura.size() - est.basura.size())
		else: meta_txt = "Arrecife limpio. ¡Gracias!" if est.carga == 0 else "Lleva la última carga al barco"; meta_p = null if est.carga == 0 else barco
	hud.marcas = []; var es_barco: bool = meta_p == barco
	if meta_p and meta_p.distance_to(pos) > 4: _marca(meta_p, "B" if es_barco else "!", Hud.SOL, true)
	if not es_barco and Vector2(pos.x, pos.z).length() > 18: _marca(barco, "B", Hud.ESPUMA, true)
	var m = null; var d := 28.0
	for q in mundo.criaturas:
		if not est.criaturas.has(q.id):
			var e := mundo.pos_criatura(q).distance_to(pos)
			if e < d: d = e; m = mundo.pos_criatura(q)
	if m: _marca(m, "?", Hud.CORAL, false)
func _marca(p: Vector3, x: String, c: Color, dist: bool) -> void:
	var s := camara.unproject_position(p); var z := hud.size
	if camara.is_position_behind(p): s = z * .5 - (s - z * .5); s = z * .5 + (s - z * .5).normalized() * z.x
	s = s.clamp(Vector2(60, 140), z - Vector2(170, 90))
	if s.x < 240 and s.y > z.y - 250: s.y = z.y - 250
	if accion != "" and s.x > z.x - 560 and s.y > z.y - 190: s.y = z.y - 190
	for q in hud.marcas: if absf(q.p.x - s.x) < 50 and absf(q.p.y - s.y) < 62: s.y = q.p.y + 66 if q.p.y < z.y - 200 else q.p.y - 66
	hud.marcas.append({"p": s, "x": x, "c": c, "d": "%d m" % p.distance_to(pos) if dist else ""})

# ---------- Ventanas ----------
func _estilo(c: Color, r := 22, mg := 16, som := Color.TRANSPARENT) -> StyleBoxFlat:
	var s := StyleBoxFlat.new(); s.bg_color = c; s.set_corner_radius_all(r); s.corner_detail = 10; s.set_content_margin_all(mg)
	if som.a > 0: s.border_color = som; s.border_width_bottom = 6
	return s
func _boton(x: String, c: Color, som: Color, col: Color, n := 28) -> Button:
	var b := Button.new(); b.text = x; b.focus_mode = Control.FOCUS_NONE; b.add_theme_font_override("font", hud.titulo); b.add_theme_font_size_override("font_size", n)
	for k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]: b.add_theme_color_override(k, col)
	b.add_theme_color_override("font_disabled_color", Color(Hud.TINTA, .6)); b.add_theme_stylebox_override("disabled", _estilo(Color(Hud.TINTA, .1), 18, 14))
	for k in ["normal", "hover"]: b.add_theme_stylebox_override(k, _estilo(c, 18, 14, som))
	b.add_theme_stylebox_override("pressed", _estilo(c.darkened(.12), 18, 14)); return b
func _label(x: String, n: int, c := Hud.TINTA, tit := false) -> Label:
	var l := Label.new(); l.text = x; l.add_theme_font_override("font", hud.titulo if tit else hud.letra); l.add_theme_font_size_override("font_size", n); l.add_theme_color_override("font_color", c); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; return l
func _portada(capa: CanvasLayer) -> void:
	portada = Control.new(); portada.set_anchors_preset(Control.PRESET_FULL_RECT); portada.mouse_filter = Control.MOUSE_FILTER_IGNORE; capa.add_child(portada)
	var v := VBoxContainer.new(); v.position = Vector2(84, 84); v.custom_minimum_size = Vector2(620, 0); v.add_theme_constant_override("separation", 14); portada.add_child(v)
	var l := _label("Marea\nLimpia", 124, Hud.ESPUMA, true); l.add_theme_constant_override("line_spacing", -34); l.add_theme_color_override("font_shadow_color", Color(Hud.TINTA, .4)); l.add_theme_constant_override("shadow_offset_y", 7); l.add_theme_constant_override("shadow_offset_x", 0); v.add_child(l)
	var s := _label("Limpia el arrecife, devuélvele el color\ny descubre lo que esconde.", 28, Hud.ESPUMA); s.add_theme_constant_override("outline_size", 7); s.add_theme_color_override("font_outline_color", Color(Hud.TINTA, .45)); v.add_child(s)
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
	if id != "": t.texture = load("res://texturas/foto_%s.png" % id)
	return p
func _mostrar_ficha(id: String, d: Dictionary) -> void:
	var h := ficha.get_child(0); h.get_child(0).get_child(0).texture = load("res://texturas/foto_%s.png" % id); var v := h.get_child(1)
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
	var c := PanelContainer.new(); c.add_theme_stylebox_override("panel", _estilo(Hud.ESPUMA, 30, 24)); var z := Vector2(minf(980, hud.size.x - 60), hud.size.y - 56); c.custom_minimum_size = z; c.position = (hud.size - z) * .5; panel.add_child(c)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 14); c.add_child(v)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10); v.add_child(h)
	for k in (["Mejoras"] if en_barco() else []) + ["Criaturas", "Mapa"]:
		var on: bool = k == p; var b := _boton(k, Hud.MAR if on else Color(Hud.TINTA, .08), Color.TRANSPARENT, Color.WHITE if on else Hud.TINTA, 27); b.custom_minimum_size.y = 62; b.pressed.connect(abrir.bind(k)); h.add_child(b)
	var e := Control.new(); e.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(e); var x := _boton("Cerrar", Color(Hud.TINTA, .08), Color.TRANSPARENT, Hud.TINTA, 25); x.custom_minimum_size.y = 62; x.pressed.connect(cerrar); h.add_child(x)
	var s := ScrollContainer.new(); s.size_flags_vertical = Control.SIZE_EXPAND_FILL; s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; v.add_child(s); var q := VBoxContainer.new(); q.size_flags_horizontal = Control.SIZE_EXPAND_FILL; q.add_theme_constant_override("separation", 16); s.add_child(q)
	call("_ver_" + p.to_lower(), q)
func _ver_mejoras(q: VBoxContainer) -> void:
	q.add_child(_label("Tienes %d monedas" % est.monedas, 25))
	for k in Datos.MEJORAS:
		var m: Dictionary = Datos.MEJORAS[k]; var n: int = est[k]; var tope: bool = n >= m.costos.size(); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 18); q.add_child(h)
		var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 2); h.add_child(v); v.add_child(_label(m.nombre, 29, Hud.TINTA, true)); v.add_child(_label(m.txt % m.valores[n] + ("" if tope else ". Siguiente: %s" % m.valores[n + 1]), 22))
		var b := _boton("Al máximo" if tope else "Pide traje" if falta(k) else str(m.costos[n]), Hud.SOL, Color("#c98a00"), Hud.TINTA, 29); b.custom_minimum_size = Vector2(190, 78); b.disabled = tope or falta(k) or est.monedas < m.costos[n]; b.pressed.connect(comprar.bind(k)); b.name = "compra_" + k; h.add_child(b)
func _ver_criaturas(q: VBoxContainer) -> void:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 16); q.add_child(h)
	for k in Datos.CRIATURAS:
		var d: Dictionary = Datos.CRIATURAS[k]; var si: bool = est.criaturas.has(k); var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 6); h.add_child(v)
		var f := _foto(k, 200, 170); v.add_child(f); v.add_child(_label(d.nombre if si else "Sin descubrir", 26, Hud.TINTA, true)); v.add_child(_label(d.dato if si else "Nada por el arrecife y acércate a verla.", 20))
		if not si: f.get_child(0).modulate = Color(0, .1, .15, .28)
	q.add_child(_label("Rareza: Su Majestad el Pato, con corona y todo." if est.pato else "Rareza: dicen que alguien muy amarillo vive al borde del arrecife.", 22))
func _ver_mapa(q: VBoxContainer) -> void:
	var N := 104; var im := Image.create_empty(N, N, false, Image.FORMAT_RGBA8)
	for y in N:
		for x in N:
			var p := Vector2(1 - (x + .5) / N * 2, 1 - (y + .5) / N * 2) * 122.0
			if p.length() > 120: continue
			var a := mundo.altura(p.x, p.y); var c := Color("#f1cf8b") if a > -12 else Color("#7fd6c4").lerp(Color("#123a72"), clampf((-a - 12) / 28.0, 0, 1)); var w := Vector2i(((p / Datos.LADO + Vector2.ONE * .5) * Mundo.MAPA).clampf(0, Mundo.MAPA - 1)); var g := c.get_luminance() * .7
			im.set_pixel(x, y, Color(g, g, g * .95).lerp(c, mundo.vida[w.y * Mundo.MAPA + w.x]))
	var pt := func(p: Vector2, c: Color, r: int): var o := Vector2i(((Vector2.ONE - p / 122.0) * .5 * N)); im.fill_rect(Rect2i(o - Vector2i(r + 1, r + 1), Vector2i.ONE * (r * 2 + 3)), Hud.TINTA); im.fill_rect(Rect2i(o - Vector2i(r, r), Vector2i.ONE * (r * 2 + 1)), c)
	pt.call(Vector2.ZERO, Color.WHITE, 2); pt.call(Datos.MURAL.pos, Color("#6dffb0") if est.mural else Hud.SOL, 1)
	if est.pato: pt.call(Datos.PATO, Color("#ff8fe0"), 1)
	pt.call(Vector2(pos.x, pos.z), Hud.CORAL, 1)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 26); q.add_child(h); var t := TextureRect.new(); t.texture = ImageTexture.create_from_image(im); t.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; t.custom_minimum_size = Vector2(500, 500); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; h.add_child(t)
	var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 14); h.add_child(v); v.add_child(_label("Arrecife %d %% limpio" % int(limpio() * 100), 32, Hud.TINTA, true)); v.add_child(_label("Donde ya limpiaste, el mapa recupera su color.\n\nTú: rojo\nBarco: blanco\nMural: amarillo, o verde si ya lo resolviste", 22))
	var b := _boton("Empezar de cero", Color(Hud.TINTA, .08), Color.TRANSPARENT, Hud.TINTA, 22); b.name = "borrar"; b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN; v.add_child(b)
	b.pressed.connect(func():
		if b.has_meta("ya"): est = nueva(); FileAccess.open(ARCHIVO, FileAccess.WRITE).store_string(JSON.stringify(est)); get_tree().reload_current_scene()
		else: b.set_meta("ya", true); b.text = "Toca otra vez para borrar")
