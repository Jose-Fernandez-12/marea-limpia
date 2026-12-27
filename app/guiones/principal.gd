extends Node3D
var ARCHIVO := "user://partida.json"
const MAPA_N := 224
const MAPA_R := 276.0
var est := {}
var modo := "carga" # carga, titulo, juego, paso, puzzle, panel, charla, rescate
var estado_mov := "agua" # agua, superficie, tierra, barco
var auto := false # recorrido de prueba
var mundo := Mundo.new()
var son := Sonido.new()
var puzzle := Puzzle.new()
var hud := Hud.new()
var camara := Camera3D.new()
var sol := DirectionalLight3D.new()
var amb := Environment.new()
var buzo: Node3D
var desafios: Desafios
var mats_buzo: Array = []
var cuerpo := Node3D.new()
var anim: AnimationPlayer
var mano: BoneAttachment3D
var herr := {} # herramientas 3D colgadas de la mano derecha del buzo
var genero_buzo := "" # hombre o mujer: qué modelo está montado
var _roll := 0.0
var burbujas_corte := CPUParticles3D.new()
var burbujas := CPUParticles3D.new()
var chapoteo_part := CPUParticles3D.new()
var polvo := CPUParticles3D.new()
var sombra := MeshInstance3D.new()
var pixel := ColorRect.new()
var velo := ColorRect.new()
var capa: CanvasLayer
var panel: Control
var portada: Control
var ficha: PanelContainer
var cuadro: Control # diálogo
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
var accion_f := Callable()
var meta_txt := ""
var meta_p = null
var t_meta := 0.0
var t_pres := 0.0
var t_sonar := 0.0
var t_paso := 0.0
var t_vuelven := 0.0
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
var lugar := {} # guardián o maquinita donde se juega el reto
var cerca_p = null # basura más cercana
var ruta_fija = null # {"p": Vector3, "nombre": String, "tipo": String}
var raton := -1 # dedo que Godot ya convierte en clic
var segundos := {}
var cuadros := 0
var t_cuadros := -4.0
var pestana := ""
var tienda := ""
var uso := {} # herramienta en acción: {"h", "t", "dur", "p", "fin", "anim"}
var en_mano := ""
var t_mano := 0.0
var volando: Array = [] # basura que viene hacia el buzo
var zona_limpio := {}
var alerta := 0.0
var turbio := 0.0
var oscuro := 0.0
var zona_act := ""
var lineas: Array = []
var i_linea := 0
var t_linea := 0.0
var fin_charla := Callable()
var escena := 0.0 # segundos que la cámara sigue a Luna al final
var _en_sup_son := false
var _pos_ant := Vector3(0, -10, 13)
var _mapa_h := PackedFloat32Array()

# ---------- Partida ----------
const LISTAS := ["basura", "montones", "muros", "monumentos", "tallados", "flota", "sabotajes", "boyas", "mensajes", "hablado", "criaturas", "rescates", "herramientas", "retos", "pos", "zonas_ocultas", "historias", "islas", "cofres", "desafios"]
func nueva() -> Dictionary:
	var e := {"v": 4, "monedas": 0, "carga": 0, "valor": 0, "traje": 0, "bolsa": 0, "aletas": 0, "guante": 0, "descargas": 0, "paso": 0, "salio_mar": false, "prologo": false, "final": false, "bitacora": false, "arcade": false, "pato": false, "mudo": false, "genero": "hombre", "ocultas": {}, "carreras": {}, "record": 0}
	for k in LISTAS: e[k] = []
	return e
func val(k: String) -> float:
	var vs: Array = Datos.MEJORAS[k].valores
	return vs[clampi(int(est[k]), 0, vs.size() - 1)]
func cargar() -> void:
	est = nueva()
	if FileAccess.file_exists(ARCHIVO):
		var d = JSON.parse_string(FileAccess.get_file_as_string(ARCHIVO))
		if d is Dictionary:
			if d.get("v") == 4.0: est.merge(d, true)
			elif d.get("v") in [1.0, 2.0, 3.0]: _migrar(d) # la 3 es de feat/buzo-historia: mismo mapa chico que la 2
	for k in ["v", "monedas", "carga", "valor", "traje", "bolsa", "aletas", "guante", "descargas", "paso", "record"]: est[k] = int(est[k])
	for k in LISTAS: if not (est[k] is Array): est[k] = []
	est.basura = est.basura.map(func(x): return int(x)); est.mensajes = est.mensajes.map(func(x): return int(x))
	est.paso = clampi(est.paso, 0, Datos.HISTORIA.size())
	est.genero = "mujer" if str(est.get("genero", "hombre")) == "mujer" else "hombre"
	if not (est.ocultas is Dictionary): est.ocultas = {}
	if not (est.carreras is Dictionary): est.carreras = {}
	for k in est.carreras.keys(): if not (est.carreras[k] is Dictionary) or Datos.de(Datos.CARRERAS, k).is_empty(): est.carreras.erase(k)
	for k in est.ocultas.keys(): # misiones de las zonas ocultas: solo las que existen, con sus tipos
		var o = est.ocultas[k]
		if Datos.de(Datos.OCULTAS, k).is_empty() or not (o is Dictionary): est.ocultas.erase(k); continue
		est.ocultas[k] = {"paso": clampi(int(o.get("paso", 1)), 1, 3), "bitacora": bool(o.get("bitacora", false)), "eco": bool(o.get("eco", false))}
func _migrar(d: Dictionary) -> void: # el mapa creció: se conserva todo lo ganado, la basura vuelve a contar
	for k in ["monedas", "traje", "bolsa", "aletas", "guante"]: est[k] = int(d.get(k, 0))
	est.monedas += int(d.get("valor", 0))
	for k in ["pato", "mudo", "salio_mar"]: est[k] = bool(d.get(k, false))
	est.genero = "mujer" if str(d.get("genero", "hombre")) == "mujer" else "hombre" # la v3 ya dejaba elegir buzo
	est.criaturas = d.get("criaturas", []).filter(func(x): return Datos.CRIATURAS.has(x))
	est.herramientas = d.get("herramientas", []).filter(func(x): return Datos.HERRAMIENTAS.has(x))
	est.rescates = d.get("rescates", []).map(func(x): return "rescate_abisal" if x == "rescate_medusa" else x).filter(func(x): return not Datos.de(Datos.RESCATES, x).is_empty())
	est.retos = d.get("retos", []).filter(func(x): return not Datos.de(Datos.RETOS, x).is_empty())
	if d.get("mural", false): est.monumentos = ["tortuga"]; est.tallados = ["tortuga"]
func guardar() -> void:
	if modo in ["carga", "titulo"]: return
	est.pos = [pos.x, pos.y, pos.z, cam_g]
	_escribir()
func _escribir() -> void:
	var f := FileAccess.open(ARCHIVO, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(est))

# ---------- Montaje ----------
const CONSEJOS := ["Donde limpias, el color vuelve y los animales regresan.", "Tu barco descarga la basura. Las herramientas las hace Inés, en la isla.", "Si no ves a dónde ir, sigue la marca amarilla.", "Las boyas rojas también reciben basura, y sirven para viajar.", "Las redes fantasma siguen pescando años después de perderse.", "Una botella de plástico tarda unos 450 años en deshacerse."]
func _ready() -> void:
	auto = "--auto" in OS.get_cmdline_user_args()
	for a in OS.get_cmdline_user_args(): if a.begins_with("--partida="): ARCHIVO = "user://" + a.get_slice("=", 1)
	set_process(false)
	capa = CanvasLayer.new(); add_child(capa)
	var carga := _pantalla_carga() # lo primero que se ve; el mundo se arma detrás
	for i in 2: await get_tree().process_frame
	cargar(); add_child(son); add_child(mundo); mundo.visible = false
	mundo.avance.connect(func(p: float, x: String): carga.barra.value = p * 80.0; carga.txt.text = x)
	await mundo.construir()
	amb.background_mode = Environment.BG_COLOR; amb.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; amb.ambient_light_color = Color("#a9e4e6"); amb.ambient_light_energy = .75
	amb.tonemap_mode = Environment.TONE_MAPPER_AGX; amb.tonemap_exposure = 1.25; amb.adjustment_enabled = true; amb.adjustment_contrast = 1.08; amb.adjustment_saturation = 1.12; amb.fog_enabled = true; amb.fog_density = .017; amb.fog_sky_affect = 0
	var we := WorldEnvironment.new(); we.environment = amb; add_child(we)
	sol.rotation = Vector3(-1.05, 2.7, 0); sol.light_color = Color("#fff2d2"); sol.light_energy = 1.15; add_child(sol)
	camara.fov = 62; camara.near = .15; camara.far = 280; add_child(camara)
	add_child(cuerpo); _montar_buzo(est.genero)
	burbujas.amount = 14; burbujas.lifetime = 2.2; burbujas.local_coords = false; burbujas.randomness = 1.0; burbujas.direction = Vector3.UP; burbujas.spread = 14; burbujas.gravity = Vector3(0, 1.4, 0); burbujas.initial_velocity_min = .6; burbujas.initial_velocity_max = 1.3; burbujas.scale_amount_min = .4; burbujas.scale_amount_max = 1.3
	var em := SphereMesh.new(); em.radius = .055; em.height = .11; em.radial_segments = 18; em.rings = 10; em.material = mundo.mat_agua(6); burbujas.mesh = em; add_child(burbujas)
	chapoteo_part.amount = 18; chapoteo_part.lifetime = .65; chapoteo_part.one_shot = true; chapoteo_part.explosiveness = .88; chapoteo_part.emitting = false; chapoteo_part.local_coords = false
	chapoteo_part.direction = Vector3.UP; chapoteo_part.spread = 56; chapoteo_part.gravity = Vector3(0, -11.0, 0); chapoteo_part.initial_velocity_min = 2.2; chapoteo_part.initial_velocity_max = 5.0; chapoteo_part.scale_amount_min = .5; chapoteo_part.scale_amount_max = 1.35
	var spm := SphereMesh.new(); spm.radius = .065; spm.height = .13; spm.radial_segments = 10; spm.rings = 6
	var sp_mat := ShaderMaterial.new(); sp_mat.shader = load("res://shaders/cuerpo.gdshader")
	sp_mat.set_shader_parameter("albedo", mundo._blanca()); sp_mat.set_shader_parameter("caustica", mundo.caustica); sp_mat.set_shader_parameter("vida", mundo.tex_vida)
	sp_mat.set_shader_parameter("usa_vida", 0.0); sp_mat.set_shader_parameter("brillo", .55); sp_mat.set_shader_parameter("rugoso", .15)
	spm.material = sp_mat; chapoteo_part.mesh = spm; add_child(chapoteo_part)
	burbujas_corte.amount = 16; burbujas_corte.lifetime = 1.4; burbujas_corte.one_shot = true; burbujas_corte.explosiveness = .8; burbujas_corte.emitting = false; burbujas_corte.local_coords = false; burbujas_corte.direction = Vector3.UP; burbujas_corte.spread = 60; burbujas_corte.gravity = Vector3(0, 2.2, 0); burbujas_corte.initial_velocity_min = .5; burbujas_corte.initial_velocity_max = 1.6; burbujas_corte.scale_amount_min = .3; burbujas_corte.scale_amount_max = .9; burbujas_corte.mesh = em; add_child(burbujas_corte)
	var qs := PlaneMesh.new(); qs.size = Vector2(2.4, 2.4); qs.material = mundo.mat_agua(5); sombra.mesh = qs; add_child(sombra)
	polvo.amount = 22; polvo.lifetime = .9; polvo.one_shot = true; polvo.explosiveness = .7; polvo.emitting = false; polvo.local_coords = false; polvo.direction = Vector3.UP; polvo.spread = 80; polvo.gravity = Vector3(0, -.8, 0); polvo.initial_velocity_min = .8; polvo.initial_velocity_max = 2.4; polvo.scale_amount_min = .5; polvo.scale_amount_max = 1.6; polvo.damping_min = 1.0; polvo.damping_max = 2.0
	var pom := SphereMesh.new(); pom.radius = .06; pom.height = .12; pom.radial_segments = 8; pom.rings = 5
	var po_mat := sp_mat.duplicate(); var pi := Image.create_empty(4, 4, false, Image.FORMAT_RGBA8); pi.fill(Color("#5b5230")); po_mat.set_shader_parameter("albedo", ImageTexture.create_from_image(pi)); po_mat.set_shader_parameter("brillo", .1); pom.material = po_mat; polvo.mesh = pom; add_child(polvo)
	pixel.material = ShaderMaterial.new(); pixel.material.shader = load("res://shaders/pixelar.gdshader"); pixel.material.set_shader_parameter("alto", 1080.0); pixel.visible = false
	velo.color = Color("#0b3440", 0)
	for c in [pixel, puzzle, hud, velo]: c.set_anchors_preset(Control.PRESET_FULL_RECT); c.mouse_filter = Control.MOUSE_FILTER_IGNORE; capa.add_child(c)
	puzzle.son = son; puzzle.visible = false; puzzle.termino.connect(func(): _salir_reto(true)); puzzle.perdio.connect(_perdio_maquinita); hud.j = self
	desafios = Desafios.new(); add_child(desafios); desafios.montar(self)
	if OS.has_feature("mobile"): Engine.max_fps = 60 # en pantallas de 120 Hz, más cuadros solo calientan el teléfono
	if OS.has_feature("mobile"): get_viewport().scaling_3d_scale = clampf(900.0 / maxf(1.0, get_window().size.y), .6, 1.0) # los letreros siguen en resolución completa
	_restaurar(); _portada(); _hacer_ficha(); son.mudo(est.mudo)
	capa.move_child(carga.raiz, -1)
	await _preparar(carga)
	if auto and ResourceLoader.exists("res://pruebas/auto.gd"): add_child(load("res://pruebas/auto.gd").new())
	print("MAREA lista, basura guardada: ", est.basura.size(), " ms ", Time.get_ticks_msec())

func _pantalla_carga() -> Dictionary:
	var fondo := ColorRect.new(); fondo.color = Color("#0c4a5e"); fondo.set_anchors_preset(Control.PRESET_FULL_RECT); capa.add_child(fondo)
	var im := TextureRect.new(); im.texture = load("res://texturas/portada.jpg"); im.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; im.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED; im.set_anchors_preset(Control.PRESET_FULL_RECT); im.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS; fondo.add_child(im)
	var v := VBoxContainer.new(); v.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE); v.offset_left = 72; v.offset_right = -72; v.offset_top = -132; v.offset_bottom = -34; v.add_theme_constant_override("separation", 8); fondo.add_child(v)
	var txt := _label("Entrando al agua", 24, Hud.ESPUMA, true); v.add_child(txt)
	var b := ProgressBar.new(); b.show_percentage = false; b.custom_minimum_size.y = 18; b.add_theme_stylebox_override("background", _estilo(Color(Hud.TINTA, .6), 9, 0)); b.add_theme_stylebox_override("fill", _estilo(Hud.SOL, 9, 0)); v.add_child(b)
	var c := _label(CONSEJOS[randi() % CONSEJOS.size()], 22, Hud.ESPUMA); v.add_child(c)
	for l in [txt, c]: l.add_theme_constant_override("outline_size", 8); l.add_theme_color_override("font_outline_color", Color(Hud.TINTA, .7))
	var t := _label("Marea Limpia", 92, Hud.ESPUMA, true); t.position = Vector2(68, 44); t.size = Vector2(900, 130); t.add_theme_color_override("font_shadow_color", Color(Hud.TINTA, .55)); t.add_theme_constant_override("shadow_offset_y", 6); t.add_theme_constant_override("shadow_offset_x", 0); fondo.add_child(t)
	return {"raiz": fondo, "barra": b, "txt": txt}
# El buzo moderno (traje negro con azul): se arma de nuevo al cambiar entre hombre y mujer.
func _montar_buzo(g: String) -> void:
	var gen := "mujer" if g == "mujer" else "hombre"
	if gen == genero_buzo and buzo != null: return
	if buzo != null: cuerpo.remove_child(buzo); buzo.queue_free()
	buzo = mundo.personaje("buzo_" + gen); cuerpo.add_child(buzo); genero_buzo = gen
	anim = buzo.find_children("*", "AnimationPlayer", true, false)[0]; anim.play("flotar")
	for c in ["recoger", "golpe", "saltar", "aterrizar"]: if anim.has_animation(c): anim.get_animation(c).loop_mode = Animation.LOOP_NONE
	mats_buzo.clear(); aletas_buzo = null
	for m in buzo.find_children("aletas*", "MeshInstance3D", true, false): aletas_buzo = m
	vivo = CuerpoVivo.new(); buzo.find_children("*", "Skeleton3D", true, false)[0].add_child(vivo)
	for m in buzo.find_children("*", "MeshInstance3D", true, false): mats_buzo.append(m.material_override); if not mundo.luces_cueva.is_empty(): m.material_override.set_shader_parameter("luces", mundo.luces_cueva[0]); m.material_override.set_shader_parameter("luces_c", mundo.luces_cueva[1])
	mano = BoneAttachment3D.new(); mano.name = "ManoHerramienta"; mano.bone_name = "mano.R"; buzo.find_children("*", "Skeleton3D", true, false)[0].add_child(mano)
	herr.clear()
	for k in Datos.HERRAMIENTAS: # cada herramienta cuelga de la mano, como se animó en Blender
		var d: Dictionary = Datos.HERRAMIENTAS[k]; var sost := Node3D.new(); sost.name = "Herr_" + k; sost.transform = Transform3D(MANO, Vector3(0, .075, 0)); sost.visible = false; mano.add_child(sost)
		var m := MeshInstance3D.new(); m.mesh = mundo.malla(d.modelo)[0]; m.material_override = mundo.variante(d.modelo, {"usa_vida": 0.0, "brillo": .45 if k in ["linterna", "sonar"] else .16}); m.extra_cull_margin = 1.5; sost.add_child(m)
		if k == "cepillo": m.scale = Vector3.ONE * .8; m.rotation.x = -.35
		elif k == "cuchillo": m.scale = Vector3.ONE * 1.3 # la hoja delgada casi no se lee en un teléfono
		herr[k] = sost
func cambiar_genero(g: String) -> void:
	est.genero = "mujer" if g == "mujer" else "hombre"; _montar_buzo(est.genero); son.toca("herramienta")
	if modo in ["carga", "titulo"]: _escribir() # en la portada guardar() no escribe
	else: guardar()
	if portada != null and is_instance_valid(portada): _pinta_genero(portada)
	if modo == "panel" and pestana == "Equipo": abrir("Equipo")
func _boca_buzo() -> Vector3: return Vector3(0, 1.63 if genero_buzo == "mujer" else 1.645, .20)
const MANO := Basis(Vector3(-1, 0, 0), Vector3(0, 0, 1), Vector3(0, 1, 0)) # el frente de la herramienta sigue los dedos; su lomo, el pulgar
const CLIP_RESPALDO := {"tallar": "cepillar", "cortar": "usar_cuchillo", "jalar": "usar_pinzas", "apuntar": "usar_sonar"}
var vivo: CuerpoVivo; var aletas_buzo: MeshInstance3D; var gesto := ""; var t_gesto := 0.0; var _k_lento := 0.0; var _giro_ant := 0.0
# Movimiento corto que se encima al nado: recoger una pieza, festejar, un golpe.
func gesticula(nom: String, dur: float) -> void:
	if uso.is_empty() and anim != null and anim.has_animation(nom): gesto = nom; t_gesto = dur; anim.stop(true) if anim.current_animation == nom else null
func _cuerpo_vivo(dt: float) -> void:
	if vivo == null: return
	var vg := angle_difference(_giro_ant, giro) / maxf(dt, .001); _giro_ant = giro; var agua := estado_mov in ["agua", "superficie"]
	vivo.arriba = (Basis(Vector3.RIGHT, buzo.rotation.x - inc)).inverse() * Vector3.UP
	vivo.arco = lerpf(vivo.arco, clampf(vg * (.16 if agua else .065), -.55 if agua else -.22, .55 if agua else .22) if (agua or vel.length() > .5) else 0.0, minf(1, dt * 5))
	var m := Vector2(clampf(angle_difference(giro, cam_g) * .5, -.7, .7) if modo == "juego" and vel.length() < 2.0 else clampf(vg * .14, -.5, .5), 0.0)
	vivo.mira = vivo.mira.lerp(m, minf(1, dt * 4)); if aletas_buzo != null: aletas_buzo.visible = agua or modo == "titulo"
func _clip(nom: String, mezcla := .3, vel_a := 1.0) -> void:
	if anim == null: return
	var c: String = nom if anim.has_animation(nom) else CLIP_RESPALDO.get(nom, "flotar")
	if not anim.has_animation(c): c = "flotar"
	if anim.current_animation != c: anim.play(c, mezcla)
	anim.speed_scale = vel_a

# Dibuja una muestra diminuta de cada efecto detrás de la pantalla de carga: así luego no hay tirones.
func _preparar(carga: Dictionary) -> void:
	carga.txt.text = "Llenando el tanque de aire"
	var muestras := {}; var todos: Array = mundo.find_children("*", "GeometryInstance3D", true, false) + buzo.find_children("*", "MeshInstance3D", true, false) + [sombra, burbujas]
	for n in todos:
		var m: Material = n.material_override
		if m == null and "mesh" in n and n.mesh != null: m = n.mesh.surface_get_material(0)
		if m == null or not (m is ShaderMaterial) or m.shader == null: continue
		var k: String = m.shader.resource_path + n.get_class()
		if not muestras.has(k): muestras[k] = n
	cuerpo.visible = false; sombra.visible = false; burbujas.visible = false; chapoteo_part.visible = false; polvo.visible = false; portada.visible = false; hud.visible = false
	camara.position = Vector3(0, -8, 0); var hechas := 0
	for i in 2: await RenderingServer.frame_post_draw
	for k in muestras:
		var c: GeometryInstance3D = muestras[k].duplicate(0); c.visible = true; c.visibility_range_end = 0; c.position = Vector3(0, 0, -2); c.rotation = Vector3.ZERO; c.scale = Vector3.ONE * .004; c.extra_cull_margin = 100
		camara.add_child(c) # primero al árbol: una partícula fuera de él no puede emitir
		if c is CPUParticles3D: c.emitting = true; c.preprocess = 1.0
		await RenderingServer.frame_post_draw; c.queue_free(); hechas += 1; carga.barra.value = 80.0 + 20.0 * hechas / muestras.size()
	mundo.visible = true; cuerpo.visible = true; burbujas.visible = true; chapoteo_part.visible = true; polvo.visible = true; portada.visible = true; hud.visible = true; modo = "titulo"; set_process(true)
	for i in 3: await RenderingServer.frame_post_draw
	var t := create_tween(); t.tween_property(carga.raiz, "modulate:a", 0.0, .45); t.tween_callback(carga.raiz.queue_free)

func _restaurar() -> void:
	zona_limpio.clear()
	for q in mundo.basura: q.vivo = not est.basura.has(q.id); q.nodo.visible = q.vivo; if not q.vivo: _cuenta_zona(q.zona)
	for q in mundo.montones: q.vivo = not est.montones.has(q.id); q.n.visible = q.vivo; if not q.vivo: _cuenta_zona(q.zona)
	for q in mundo.muros: q.vivo = not est.muros.has(q.id); q.n.visible = q.vivo
	for q in mundo.monumentos: mundo.pinta_guardian(q, 2 if est.monumentos.has(q.id) else 1 if est.tallados.has(q.id) else 0)
	for q in mundo.flota:
		if est.flota.has(q.id): mundo.echa_barco(q, true)
		else: for k in q.pts: if est.sabotajes.has(q.id + ":" + k): q.pts[k].hecho = true; q.pts[k].m.visible = false
	for q in mundo.mensajes: q.n.visible = not est.mensajes.has(q.i)
	for d in Datos.OCULTAS: mundo.iluminar_oculta(d.id, est.historias.has(d.id))
	for q in mundo.cofres: _tapa_cofre(q, est.cofres.has(q.id))
	mundo.enciende_altar(est.desafios.has("altar"))
	mundo.restaurar_rescates(est.rescates); _mostrar_rescates_ocultos(); _lucero_en_casa(); mundo.canto = _canto(); mundo.calcular_vida(true); mundo.poblar(_cumple); _gente_visible()
	if est.pos.size() == 4: pos = Vector3(est.pos[0], est.pos[1], est.pos[2]); cam_g = est.pos[3]; giro = cam_g
	_sincronizar_estado_mov(true); _pos_ant = pos
func _canto() -> float: return .05 * est.monumentos.size() + (.25 if est.final else 0.0) # cada nota aclara todo el mar
func _cuenta_zona(z: String) -> void: zona_limpio[z] = zona_limpio.get(z, 0) + 1

func _notification(q: int) -> void:
	if q == NOTIFICATION_APPLICATION_PAUSED or q == NOTIFICATION_WM_CLOSE_REQUEST:
		if not auto: _soltar()
		guardar()
	elif q == NOTIFICATION_APPLICATION_FOCUS_OUT:
		if not auto: _soltar()
	elif q == NOTIFICATION_WM_GO_BACK_REQUEST:
		if Time.get_ticks_msec() - t_atras < 300: return # Android manda el aviso dos veces
		t_atras = Time.get_ticks_msec()
		match modo:
			"panel": cerrar()
			"puzzle": _salir_reto(false)
			"juego": if uso.is_empty(): abrir("Historia")
			"charla": _sig_linea()
			"titulo": get_tree().quit()

# ---------- Dedos ----------
func _soltar() -> void: segundos.clear(); dedos.clear(); hud.pres.clear(); pal_id = -1; ver_id = -1; pal_v = Vector2.ZERO
func _input(e: InputEvent) -> void:
	if e is InputEventScreenTouch: _segundo_dedo(e)
	if modo == "charla" and ((e is InputEventScreenTouch and e.pressed) or (e is InputEventKey and e.pressed and not e.echo and e.keycode in [KEY_E, KEY_SPACE, KEY_ENTER])): _sig_linea(); return
	if modo == "rescate" and salvado.t > 2.2 and ((e is InputEventScreenTouch and e.pressed) or (e is InputEventKey and e.pressed and not e.echo)): _fin_rescate(); return
	if modo != "juego" and modo != "puzzle": return
	if modo == "puzzle" and e is InputEventScreenTouch and e.pressed and puzzle.toca_en(e.position): return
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
			KEY_E: _pulsa("girar" if modo == "puzzle" else "accion")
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
var escala_ini := 0.0; var fps_piso := 0.0; var calidad_fija := false
func _ajusta(fps: float, esc: float) -> float: # devuelve la escala que sigue
	if calidad_fija: return esc
	if fps_piso > 0.0: # ya se probó de vuelta la nitidez inicial en el mismo sitio: se queda la que convenga
		calidad_fija = true; return .5 if fps < fps_piso - 2.0 else esc
	if fps >= 54.0: return esc
	if escala_ini == 0.0: escala_ini = esc
	if esc > .52: return maxf(.5, esc - .11)
	if escala_ini > .52: fps_piso = fps; return escala_ini # en el mínimo y sigue lento: quizá lo lento es otra cosa
	return esc
func _calidad(d: float) -> void:
	if modo != "juego": t_cuadros = -1.0; return
	t_cuadros += d; cuadros += 1
	if t_cuadros < 0: cuadros = 0
	elif t_cuadros > 2.5:
		var fps := cuadros / t_cuadros; var v := get_viewport(); t_cuadros = 0; cuadros = 0
		if auto: return
		var esc := _ajusta(fps, v.scaling_3d_scale)
		if is_equal_approx(esc, v.scaling_3d_scale): return
		v.scaling_3d_scale = esc
		print("MAREA fps ", int(fps), " escala ", snappedf(v.scaling_3d_scale, .01))

func _pulsa(b: String) -> void:
	match b:
		"accion": if modo == "juego" and uso.is_empty() and accion_f.is_valid(): accion_f.call()
		"bitacora": if uso.is_empty(): abrir("Historia")
		"mapa": if modo == "juego" and uso.is_empty(): abrir("Mapa")
		"sonar": if modo == "juego": activar_sonar()
		"sonido": est.mudo = not est.mudo; son.mudo(est.mudo); guardar()
		"salir": _salir_reto(false)
		"girar": if modo == "puzzle": puzzle.gira()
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
	if modo == "juego":
		if escena > 0.0: # la cámara sigue a Luna; cualquier dedo la suelta
			escena -= dt; var lu: Vector3 = mundo.criaturas.filter(func(c): return c.id == "ballena")[0].n.global_position - pos; cam_g = lerp_angle(cam_g, atan2(lu.x, lu.z), minf(1, dt * 3)); cam_i = lerpf(cam_i, .2, minf(1, dt * 2)); giro = cam_g
			if pal_id >= 0 or ver_id >= 0: escena = 0.0
		if uso.is_empty(): _nadar(dt); _acciones()
		else: _usando(dt)
		desafios.actualizar(dt); _recoger(dt); _descargar(); _descubrir(dt); _vigilancia(dt)
	elif modo == "charla": vel = vel.lerp(Vector3.ZERO, minf(1, dt * 5)); _charlando(dt)
	elif modo == "rescate": _rescatando(dt)
	if modo == "paso" and entra: # el buzo nada hacia adentro del recuerdo
		var o: Vector3 = lugar.p; pos = pos.lerp(o, 1 - exp(-dt * 3.2)); var v := o - pos; giro = lerp_angle(giro, atan2(v.x, v.z), minf(1, dt * 8)); cuerpo.scale = Vector3.ONE * clampf(pos.distance_to(o) / 2.4, .04, 1)
	sombra.visible = modo != "titulo" and oscuro < .5
	_postura(dt); _en_la_mano(dt); _camara(dt); _ambiente(dt); mundo.actualizar(dt, camara.position)
	if modo == "juego": _objetivo(dt)
	elif modo == "titulo": # el buzo saluda en la portada
		var b := camara.global_basis; cuerpo.position = camara.position + b * Vector3(2.55, -.55 + sin(tiempo * 1.2) * .12, -5.2); var c := camara.position - cuerpo.position
		cuerpo.rotation = Vector3(0, atan2(c.x, c.z) - .5 + sin(tiempo * .6) * .12, sin(tiempo * .9) * .06); burbujas.position = cuerpo.global_transform * (buzo.transform * _boca_buzo()); pixel.visible = tiempo < .3

func _mover2d(dt: float) -> void:
	var e := ejes(); var q := Vector2i.ZERO
	puzzle.rumbo = Vector2(e.x, -e.z - e.y)
	if puzzle.tipo == "arcade": return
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
	for h in mundo.choques_cerca(pos):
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
		_tope("La corriente te devuelve. Más allá es mar abierto")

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
	for h in mundo.choques_cerca(pos):
		var v: Vector3 = pos - h[0]; var r: float = h[1] + .65
		if v.length_squared() < r * r: pos = h[0] + v.normalized() * r
	for m in mundo.muros: # las barreras cierran la boca de las cuevas
		if m.vivo and pos.distance_squared_to(m.p) < m.r * m.r: pos = m.p + (pos - m.p).normalized() * m.r
	pos = mundo.saca_de_roca(pos, .95)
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
	var ola := sin(tiempo * 2.1 + pos.x * .25 + pos.z * .2) * .045
	pos.y = lerpf(pos.y, clampf(ola + .02, -.10, .14), minf(1, dt * 6.5))
	_choques_horizontales(); _limitar_mundo()
	var su_raw := mundo.altura(pos.x, pos.z)
	if su_raw > -.15:
		estado_mov = "tierra"; pos.y = maxf(pos.y, su_raw + .05); vel_y_tierra = 0.0; en_suelo = true
		_chapoteo(pos); _marcar_salio_mar(); return
	if e.y < -.2 or (e.z > .35 and cam_i < -.45):
		estado_mov = "agua"; pos.y = -.56; vel.y = -vmax * .72
		_chapoteo(pos)

# En tierra se camina; con la palanca a fondo un momento, se trota. Las velocidades son las de los clips (blender/caminata.py): así los pies no patinan.
const V_ANDAR := 1.8; const V_TROTE := 4.4
var trote := 0.0; var t_andar := 0.0; var t_aterriza := 0.0
func _paso_tierra(dt: float, e: Vector3, trota := true) -> float:
	var f := Vector2(e.x * .85, e.z).length(); t_andar = t_andar + dt if f > .8 and trota else 0.0
	trote = move_toward(trote, 1.0 if t_andar > .9 else 0.0, dt * (1.6 if t_andar > .9 else 3.0)); return lerpf(V_ANDAR * 1.15, V_TROTE, smoothstep(0.0, 1.0, trote))
func _mov_tierra(dt: float, e: Vector3, vmax: float) -> void:
	var f2 := Vector3(sin(cam_g), 0, cos(cam_g)); var der := Vector3(-cos(cam_g), 0, sin(cam_g))
	var v_cam := _paso_tierra(dt, e)
	var q := (f2 * e.z + der * e.x * .85).limit_length(1) * v_cam
	vel = vel.lerp(q, 1 - exp(-dt * 9.5)); pos.x += vel.x * dt; pos.z += vel.z * dt
	vel_y_tierra -= 18.0 * dt
	if en_suelo and e.y > .3:
		vel_y_tierra = 7.2; en_suelo = false; t_aterriza = 0.0; son.toca("paso")
		if anim != null and anim.current_animation == "saltar": anim.stop(true)
	pos.y += vel_y_tierra * dt
	_choques_horizontales(); _limitar_mundo()
	var su_raw := mundo.altura(pos.x, pos.z); var su_y := su_raw + .05
	if pos.y <= su_y:
		if not en_suelo and vel_y_tierra < -2.6:
			t_aterriza = clampf(-vel_y_tierra / 26.0, .14, .28); son.toca("paso")
			if anim != null and anim.current_animation == "aterrizar": anim.stop(true)
		pos.y = su_y; vel_y_tierra = 0.0; en_suelo = true
	else: en_suelo = false
	if en_suelo and Vector2(vel.x, vel.z).length() > .6:
		t_paso -= dt
		if t_paso <= 0.0: t_paso = lerpf(.44 * V_ANDAR / maxf(1.0, Vector2(vel.x, vel.z).length()), .30, trote); son.toca("paso")
	else: t_paso = .12
	if su_raw < -.55 and pos.y < .22:
		estado_mov = "superficie"; pos.y = .02; vel_y_tierra = 0.0; en_suelo = false
		_chapoteo(pos)

func _mov_barco(dt: float, e: Vector3, vmax: float) -> void:
	if e.y < -.3: bajar_al_agua(); return
	var f2 := Vector3(sin(cam_g), 0, cos(cam_g)); var der := Vector3(-cos(cam_g), 0, sin(cam_g))
	var v_cam := _paso_tierra(dt, e, false)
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
		vel_y_tierra = 7.0; en_suelo = false; t_aterriza = 0.0; son.toca("paso")
		if anim != null and anim.current_animation == "saltar": anim.stop(true)
	pos.y += vel_y_tierra * dt
	var cubierta := mundo.barco_cubierta_y()
	if mundo.sobre_barco(pos):
		if en_suelo and vel_y_tierra <= 0.0:
			pos.y = cubierta; vel_y_tierra = 0.0
		elif pos.y <= cubierta:
			if not en_suelo and vel_y_tierra < -2.6:
				t_aterriza = clampf(-vel_y_tierra / 26.0, .14, .28); son.toca("paso")
				if anim != null and anim.current_animation == "aterrizar": anim.stop(true)
			pos.y = cubierta; vel_y_tierra = 0.0; en_suelo = true
		else: en_suelo = false
		if en_suelo and Vector2(vel.x, vel.z).length() > .6:
			t_paso -= dt
			if t_paso <= 0.0: t_paso = lerpf(.44 * V_ANDAR / maxf(1.0, Vector2(vel.x, vel.z).length()), .30, trote); son.toca("paso")
	else:
		en_suelo = false
		if pos.y <= .05:
			var zambulle := vel_y_tierra < -5.5
			estado_mov = "agua" if zambulle else "superficie"
			pos.y = -.55 if zambulle else .02
			vel.y = vel_y_tierra * .4 if zambulle else 0.0
			vel_y_tierra = 0.0
			_chapoteo(pos)

func _al_paso(nom: String, ritmo: float) -> void: # al cambiar entre caminar y trotar sigue la misma pierna
	var antes := anim.current_animation; var u := anim.current_animation_position / anim.current_animation_length if antes in ["caminar", "correr"] else 0.0
	_clip(nom, .28, clampf(ritmo, .45, 1.7))
	if antes != nom and antes in ["caminar", "correr"]: anim.seek(u * anim.current_animation_length)
func _tope(x: String) -> void:
	if tiempo > t_pres: t_pres = tiempo + 6; hud.avisar(x, 3.2)

func _postura(dt: float) -> void:
	_cuerpo_vivo(dt); t_gesto = maxf(0.0, t_gesto - dt)
	if not uso.is_empty() or (modo == "charla" and estado_mov in ["agua", "superficie"]):
		var ob: Vector3 = uso.p - pos if not uso.is_empty() else Vector3(sin(giro), 0, cos(giro))
		if Vector2(ob.x, ob.z).length() > .3: giro = lerp_angle(giro, atan2(ob.x, ob.z), minf(1, dt * 8))
		var pie := estado_mov in ["tierra", "barco"]; var sup := estado_mov == "superficie"
		inc = lerpf(inc, 0.0 if pie or sup else clampf(ob.normalized().y, -.7, .7) * .6, minf(1, dt * 5)); buzo.rotation.x = lerp_angle(buzo.rotation.x, 0.0 if pie else (.14 if sup else .25), minf(1, dt * 6)); _roll = lerpf(_roll, 0.0, minf(1, dt * 6))
		buzo.position = Vector3.ZERO if pie else Basis(Vector3.RIGHT, buzo.rotation.x) * Vector3(0, -1.46 if sup else -.92, 0)
		cuerpo.position = pos + (Vector3.ZERO if pie else Vector3(0, sin(tiempo * 1.5) * (.03 if sup else .06), 0)); cuerpo.rotation = Vector3(-inc, giro, 0)
		if not uso.is_empty(): _clip(uso.anim, .15, 1.0)
		else: _clip("superficie" if sup else "flotar", .2, .8)
		burbujas.position = cuerpo.global_transform * (buzo.transform * _boca_buzo()); return
	# Movimientos del buzo moderno: se inclina hacia donde nada, rola en las curvas y patalea según la velocidad.
	var en_pie := estado_mov in ["tierra", "barco"]
	var v := (Vector2(vel.x, vel.z).length() if en_pie else vel.length()) if modo == "juego" else 0.0
	var k := clampf(v / val("aletas"), 0.0, 1.0)
	if en_pie:
		t_aterriza = maxf(0.0, t_aterriza - dt)
		if v > .35: giro = lerp_angle(giro, atan2(vel.x, vel.z), minf(1, dt * (10 if en_suelo else 6)))
		inc = lerpf(inc, 0.0, minf(1, dt * 10))
		var bank := clampf(angle_difference(giro, atan2(vel.x, vel.z)), -.24, .24) * -clampf(v / V_TROTE, 0.0, 1.0) if v > .6 and en_suelo else 0.0
		_roll = lerpf(_roll, bank, minf(1, dt * 8))
		buzo.rotation.x = lerp_angle(buzo.rotation.x, 0.0 if en_suelo else clampf(-vel_y_tierra * .010, -.06, .08), minf(1, dt * 10))
		buzo.position = buzo.position.lerp(Vector3.ZERO, minf(1, dt * 10)) # los pies del modelo están en su origen
		cuerpo.position = pos; cuerpo.rotation = Vector3(0.0, giro, _roll)
		if not en_suelo:
			if vel_y_tierra > -1.0 and anim.has_animation("saltar"): _clip("saltar", .08, 1.0)
			else: _clip("caer", .22, 1.0)
		elif t_aterriza > 0.0 and anim.has_animation("aterrizar") and (v < 2.2 or t_aterriza > .14): _clip("aterrizar", .07, 1.35 if v >= 2.2 else 1.05)
		elif v > (2.7 if anim.current_animation == "correr" else 3.0): _al_paso("correr", v / V_TROTE)
		elif v > .25: _al_paso("caminar", v / V_ANDAR)
		else: _clip("quieto", .32)
	elif estado_mov == "superficie":
		if v > .45: giro = lerp_angle(giro, atan2(vel.x, vel.z), minf(1, dt * 7))
		inc = lerpf(inc, 0.0, minf(1, dt * 6))
		_roll = lerpf(_roll, clampf(angle_difference(giro, atan2(vel.x, vel.z)), -.38, .38) * -k if v > .45 else 0.0, minf(1, dt * 6))
		var ac := smoothstep(.15, .38, k); var nad_sup := ac > .5
		buzo.rotation.x = lerp_angle(buzo.rotation.x, 1.25 if nad_sup else lerpf(.12, .26, ac * 2.0), minf(1, dt * 6.5))
		var t_p := smoothstep(.2, 1.25, buzo.rotation.x)
		var obj_pos := Basis(Vector3.RIGHT, buzo.rotation.x) * Vector3(0, lerpf(-1.46, -1.28, t_p), 0) + Vector3(0, lerpf(0.0, -.10, t_p), 0)
		buzo.position = buzo.position.lerp(obj_pos, minf(1, dt * 9))
		cuerpo.position = pos + Vector3(0, sin(tiempo * 1.9) * lerpf(.025, .012, t_p), 0)
		cuerpo.rotation = Vector3(0.0, giro, _roll)
		if nad_sup: _clip("crol", .4, .78 + k * .44)
		else: _clip("superficie", .35, .9 + k * .35)
	else:
		if v > .45:
			giro = lerp_angle(giro, atan2(vel.x, vel.z), minf(1, dt * 6.5)); inc = lerpf(inc, asin(clampf(vel.y / v, -1, 1)) * .82, minf(1, dt * 5.2))
			_roll = lerpf(_roll, clampf(angle_difference(giro, atan2(vel.x, vel.z)), -.55, .55) * -k, minf(1, dt * 6.0))
		else: inc = lerpf(inc, 0.0, minf(1, dt * 2.6)); _roll = lerpf(_roll, 0.0, minf(1, dt * 3.5))
		var en_uso := t_mano > 0.0 and en_mano != ""
		var ac := smoothstep(.08, .58, k); buzo.rotation.x = lerp_angle(buzo.rotation.x, lerpf(.35, .82 if en_uso else 1.35, ac), minf(1, dt * 5.2)); buzo.position = Basis(Vector3.RIGHT, buzo.rotation.x) * Vector3(0, -.92, 0)
		cuerpo.position = pos + Vector3(0, sin(tiempo * 1.45) * .075, 0); cuerpo.rotation = Vector3(-inc, giro, _roll)
		if en_uso and k < .75: _clip(Datos.HERRAMIENTAS[en_mano].anim, .3, .95)
		elif _linterna_en_mano() and k < .35: _clip("usar_linterna", .3, .85)
		elif t_gesto > 0.0 and k < .7: _clip(gesto, .16, 1.25 if gesto == "recoger" else 1.0)
		elif k - _k_lento > .16: _clip("nadar_rapido", .3, 1.15) # arranque: patadas fuertes
		elif k > .62: _clip("nadar", .45, .55 + k * .55)
		elif k > .14: _clip("rana", .5, .8 + k * .5)
		else: _clip("flotar", .5, .9)
		_k_lento = lerpf(_k_lento, k, minf(1, dt * .9))
	burbujas.position = cuerpo.global_transform * (buzo.transform * _boca_buzo())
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
		var o: Vector3 = lugar.p + lugar.frente * 6.0 + Vector3(0, .9, 0); camara.position = camara.position.lerp(o, 1 - exp(-dt * 3.6)); camara.look_at(lugar.p); return
	if modo == "rescate":
		var an: Vector3 = mundo.pos_animal(salvado.r); cam_p = cam_p.lerp(salvado.cam, 1 - exp(-dt * 3.0)); salvado.mira = salvado.mira.lerp(an.lerp(pos, .28), 1 - exp(-dt * 4.0)); camara.position = cam_p; camara.look_at(salvado.mira); return
	if modo == "charla":
		var quien: String = lineas[i_linea][0] if i_linea < lineas.size() else ""; var obj := pos + Vector3(0, .9, 0); var fr := Vector3(sin(giro), 0, cos(giro))
		if mundo.gente.has(quien) and mundo.gente[quien].n.visible and mundo.pos_gente(quien).distance_to(pos) < 14.0: obj = mundo.pos_gente(quien) + Vector3(0, 1.25, 0); fr = mundo.gente[quien].n.global_basis.z
		var c := obj + fr * 3.1 + fr.cross(Vector3.UP) * 1.1 + Vector3(0, .35, 0); c.y = maxf(c.y, mundo.altura(c.x, c.z) + .6)
		cam_p = cam_p.lerp(c, 1 - exp(-dt * 5)); camara.position = cam_p; camara.look_at(obj + Vector3(0, -.32, 0)); return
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
		for h in mundo.choques_cerca(piv):
			var v: Vector3 = piv - h[0]; var b := v.dot(rayo); var c: float = v.length_squared() - h[1] * h[1]
			if c > 0 and b < 0 and b * b > c: libre = minf(libre, -b - sqrt(b * b - c) - .15)
		if not mundo.cueva_de(piv).is_empty(): # dentro de una cueva la cámara tampoco atraviesa la roca
			for i in range(1, 13):
				if mundo.en_roca(piv + rayo * (largo * i / 12.0), .45): libre = minf(libre, largo * (i - 1) / 12.0); break
			q = piv + rayo * clampf(libre, 1.3, largo)
		else: q = piv + rayo * clampf(libre, 2.4, largo)
	var piso := mundo.altura(q.x, q.z) + .68
	if en_pie: q.y = clampf(q.y, maxf(piso, .55), 24.0)
	elif estado_mov == "superficie": q.y = clampf(q.y, maxf(piso, .45), 14.0)
	else:
		var techo := 10.0 if pos.y >= -1.8 else -.35
		q.y = clampf(q.y, piso, techo)
	if cam_p.distance_to(q) > 30: cam_p = q
	cam_p = cam_p.lerp(q, 1 - exp(-dt * 9)); camara.position = cam_p; camara.look_at(pos + f * 4 + Vector3(0, alt_ojo, 0))

const TONOS := [[0.0, "#6cb9c4", .017], [-14.0, "#3f93ad", .020], [-26.0, "#24688f", .022], [-44.0, "#143f63", .025], [-78.0, "#081d36", .030]] # azules de foto submarina, no de caricatura
const TONO_CUEVA := {"cristales": "#14344f", "manaties": "#1c4238", "luna": "#1b2350"}
var tono_cueva := Color("#1b2c66")
const TURBIOS := ["#a3a176", "#83865a", "#525b40", "#263024"] # agua sucia, de arriba hacia abajo
func _niebla(c: Color, d: float) -> void: var l := c.srgb_to_linear(); RenderingServer.global_shader_parameter_set("niebla", Vector4(l.r, l.g, l.b, d))
func _ambiente(dt: float) -> void:
	var cp := camara.position; var y := cp.y
	var sucio := 1.0 - smoothstep(.12, .85, mundo.vida_en(cp.x, cp.z)); turbio = lerpf(turbio, sucio, minf(1, dt * 1.4)) if tiempo > .3 else sucio
	var cv := mundo.dentro_de_cueva(pos) if modo != "titulo" else 0.0; var qc := mundo.cueva_de(pos); if not qc.is_empty(): tono_cueva = Color(TONO_CUEVA[qc.id])
	oscuro = lerpf(oscuro, cv, minf(1, dt * 2.2))
	for m in mats_buzo: m.set_shader_parameter("interior", oscuro * .7)
	var en_sup_audio := (y >= 0.0 or estado_mov in ["tierra", "barco"]) and modo != "titulo"
	if en_sup_audio != _en_sup_son: _en_sup_son = en_sup_audio; son.superficie(en_sup_audio)
	if y >= 0.0:
		var cielo := Color("#8fc3dd").lerp(Color("#a3a994"), turbio * .55)
		amb.background_color = cielo; amb.fog_light_color = Color("#b4d3e2").lerp(Color("#b0b3a0"), turbio * .55); amb.fog_density = .0022 + turbio * .002
		amb.ambient_light_color = Color("#cfe2f2"); amb.ambient_light_energy = .55; sol.light_color = Color("#fff0d6"); sol.light_energy = 2.1
		RenderingServer.global_shader_parameter_set("foco", Vector4(pos.x, pos.y + 1.4, pos.z, 0.0))
		_niebla(amb.fog_light_color, amb.fog_density); var l := cielo.srgb_to_linear() * 1.15; RenderingServer.global_shader_parameter_set("horizonte", Vector4(l.r, l.g, l.b, 1.0)); return
	var i := 0
	while i < TONOS.size() - 2 and y < TONOS[i + 1][0]: i += 1
	var k := clampf((TONOS[i][0] - y) / (TONOS[i][0] - TONOS[i + 1][0]), 0, 1); var c := Color(TONOS[i][1]).lerp(Color(TONOS[i + 1][1]), k)
	var ks := clampf(-y / 16.0, 0.0, 2.99); var s := Color(TURBIOS[int(ks)]).lerp(Color(TURBIOS[int(ks) + 1]), ks - int(ks))
	c = c.lerp(s, turbio * .86).lerp(tono_cueva, oscuro * .92)
	amb.fog_light_color = c; amb.background_color = c; amb.fog_density = lerpf(TONOS[i][2], TONOS[i + 1][2], k) * (1.0 + turbio * .75 * smoothstep(-60.0, -18.0, y)) * (1.0 - oscuro * .55)
	amb.ambient_light_color = Color("#a9e4e6").lerp(Color("#c9cf9a"), turbio * .7).lerp(tono_cueva.lightened(.62), oscuro); sol.light_color = Color("#fff2d2")
	var hb := clampf((-y - 16) / 26.0, 0, 1)
	amb.ambient_light_energy = (.34 - hb * .10 + turbio * .06) * (1.0 - oscuro * .45); sol.light_energy = (1.75 - hb * 1.25) * (1.0 - turbio * .22) * (1.0 - oscuro * .97)
	var tiene: bool = est.herramientas.has("linterna"); var ld := 2.8 if tiene else 2.0
	var lp := pos + Vector3(sin(giro) * ld, 1.4, cos(giro) * ld)
	if herr.has("linterna") and herr.linterna.visible: lp = _punta("linterna") + Vector3(sin(giro) * 2.2, .12, cos(giro) * 2.2) # la luz sale de la linterna
	var f_luz := maxf(clampf((-y - 11.0) / 18.0, 0.0, 1.0) * 1.75, oscuro * 2.0) if tiene else maxf(hb * .8, oscuro * .55)
	RenderingServer.global_shader_parameter_set("foco", Vector4(lp.x, lp.y, lp.z, f_luz if modo != "titulo" else 0.0))
	_niebla(c, amb.fog_density); var l := c.srgb_to_linear() * 1.06; RenderingServer.global_shader_parameter_set("horizonte", Vector4(l.r, l.g, l.b, (1 - hb) * (1.0 - turbio * .6) * (1.0 - oscuro)))

# ---------- Herramientas: se sacan, se usan y se ve el esfuerzo ----------
func usar(h: String, p: Vector3, dur: float, fin: Callable, an := "") -> void:
	_soltar(); vel = Vector3.ZERO; accion = ""; accion_f = Callable()
	uso = {"h": h, "t": 0.0, "dur": dur, "p": p, "fin": fin, "anim": an if an != "" else Datos.HERRAMIENTAS[h].anim if h != "" else "usar_pinzas", "golpe": .15}
	if h != "": en_mano = h; t_mano = dur + .35
func _usando(dt: float) -> void:
	var u := uso; u.t += dt; u.golpe -= dt; accion = ""; accion_f = Callable()
	if u.golpe <= 0.0:
		u.golpe = .42; _polvo(u.p + (pos - u.p).normalized() * .7, 10)
		if u.h in ["cuchillo", "pinzas", "aspiradora"] and estado_mov == "agua": _burbujas_en(_punta(u.h)) # cada corte suelta burbujas
		if u.h == "aspiradora": u.golpe = .95; son.toca("aspiradora", randf_range(.92, 1.08))
		else: son.toca({"cuchillo": "corte", "cepillo": "empuja", "pinzas": "herramienta"}.get(u.h, "empuja"), randf_range(.85, 1.2))
	if u.t >= u.dur: uso = {}; u.fin.call()
func _burbujas_en(p: Vector3) -> void: burbujas_corte.position = p; burbujas_corte.restart(); burbujas_corte.emitting = true
func _polvo(p: Vector3, n := 22) -> void: polvo.amount = n; polvo.position = p; polvo.restart(); polvo.emitting = true
func _linterna_en_mano() -> bool: return est.herramientas.has("linterna") and modo in ["juego", "charla"] and estado_mov == "agua" and (pos.y < -30.0 or oscuro > .4)
func _en_la_mano(dt: float) -> void:
	t_mano = maxf(0.0, t_mano - dt); var k := en_mano if t_mano > 0.0 else ""
	if k == "" and _linterna_en_mano(): k = "linterna"
	for q in herr: herr[q].visible = q == k and modo != "titulo"
	if k == "": return
	var tallando: bool = not uso.is_empty() and k == "cepillo" # el cepillo va y viene sobre la piedra
	herr[k].rotation = Vector3(sin(tiempo * 14.0) * .35 if tallando else 0.0, 0, 0)
func _punta(k: String) -> Vector3: # dónde salen las burbujas y la luz de cada herramienta
	if herr.has(k): return herr[k].global_transform * Vector3(0, {"aspiradora": .5, "pinzas": .44, "cuchillo": .24, "sonar": .25, "linterna": .2}.get(k, .2), 0)
	return pos
func _falta(h: String) -> bool: return h != "" and not est.herramientas.has(h)
func _donde(h: String) -> String: return "Consigue %s: %s" % [Datos.HERRAMIENTAS[h].nombre.to_lower(), Datos.TIENDAS[Datos.HERRAMIENTAS[h].donde].nombre]

# ---------- Basura ----------
func limpio() -> float: return (est.basura.size() + est.montones.size()) / float(maxi(1, mundo.basura.size() + mundo.montones.size()))
func _recoger(dt: float) -> void:
	var centro := pos + (Vector3(0, .85, 0) if estado_mov in ["tierra", "barco"] else Vector3.ZERO)
	for q in volando.duplicate():
		q.va += dt * (1.7 if q.lento else 2.8); var k := minf(1.0, q.va); q.nodo.position = q.p.lerp(centro, k * k); q.nodo.scale = Vector3.ONE * q.esc * (1 - k * .75); q.nodo.rotate_y(dt * 9)
		if k < 1.0: continue
		volando.erase(q); q.vivo = false; q.nodo.visible = false; son.toca("recoge", randf_range(.92, 1.12)); mundo.limpiar(q); _cuenta_zona(q.zona); _zona_lista(q.zona); _verificar_retos(); guardar()
		if est.basura.size() == 1: hud.avisar("¡Bien! Donde limpias, el color vuelve", 3.5)
		elif limpio() >= 1.0: son.toca("mejora"); hud.avisar("¡El mar está 100 % limpio! No queda ni una tapita.", 8)
	var r := val("guante")
	for q in mundo.basura_cerca(centro, r):
		if q.va > 0 or q.p.distance_squared_to(centro) > r * r: continue
		var d: Dictionary = Datos.BASURA[q.tipo]; var req: String = d.get("herramienta", "")
		if _falta(req):
			if tiempo > t_pres: son.toca("lleno")
			_tope("%s no se puede mover a mano. %s" % [q.get("nombre", d.nombre), _donde(req)]); continue
		if est.carga + d.peso > val("bolsa"):
			if tiempo > t_pres: son.toca("lleno")
			_tope("Bolsa llena. Descarga en el barco, un muelle o una boya"); continue
		q.va = .001; q.lento = req != ""; volando.append(q); est.basura.append(q.id); est.carga += d.peso; est.valor += q.valor
		if t_gesto <= 0.0 and estado_mov == "agua" and vel.length() < 4.5: gesticula("recoger", 1.1)
		if req != "": en_mano = req; t_mano = 1.0; son.toca("corte" if req == "cuchillo" else "herramienta"); _polvo(q.p, 14); _burbujas_en(q.p)

func en_barco() -> bool: return (Vector2(pos.x, pos.z).length() < 7.5 and pos.y > -11.5) or estado_mov == "barco"
func estacion() -> Dictionary:
	for q in mundo.estaciones:
		if (q.id == "barco" and en_barco()) or (q.id != "barco" and pos.distance_to(q.p) < 8.5): return q
	return {}
func _descargar() -> void:
	var q := estacion()
	if q.is_empty(): return
	if q.id.begins_with("boya") and not est.boyas.has(q.id):
		est.boyas.append(q.id); son.toca("mejora"); hud.avisar("%s: aquí puedes descargar, y viajar desde el mapa" % q.nombre, 4.5); _verificar_retos(); guardar()
	if est.carga == 0 or not volando.is_empty(): return
	est.monedas += est.valor; est.descargas += 1; gesticula("celebrar", 1.6); hud.avisar("Descargaste la basura: +%d monedas" % est.valor); est.carga = 0; est.valor = 0; son.toca("moneda"); guardar()
func _remover(m: Dictionary) -> void:
	var asp: bool = est.herramientas.has("aspiradora")
	usar("aspiradora" if asp else "", m.p, 1.5 if asp else 1.15, func():
		m.golpes += 3 if asp else 1; _polvo(m.p)
		if m.golpes < 3: m.n.scale = Vector3.ONE * m.esc * (1.0 - .24 * m.golpes); return
		m.vivo = false; m.n.visible = false; est.montones.append(m.id); est.monedas += m.valor; son.toca("mejora"); son.toca("moneda"); hud.avisar("Sacaste %s: +%d monedas" % [m.get("nombre", "un montón de basura"), m.valor], 2.6)
		mundo.limpiar(m); _cuenta_zona(m.zona); _zona_lista(m.zona); _verificar_retos(); guardar())
func _romper(m: Dictionary) -> void:
	if _falta(m.d.herramienta): son.toca("lleno"); hud.avisar(_donde(m.d.herramienta), 4); return
	usar(m.d.herramienta, m.p, 1.3, func():
		m.golpes += 1; _polvo(m.p); m.n.scale = m.esc * (1.0 - .2 * m.golpes)
		if m.golpes < 3: hud.avisar("¡Sigue! Ya se está aflojando", 1.8); return
		m.vivo = false; m.n.visible = false; est.muros.append(m.id); est.monedas += m.d.premio; son.toca("rescate"); hud.avisar("%s +%d monedas" % [m.d.txt, m.d.premio], 5); _avisar_vuelta(); guardar())

# ---------- Tiendas: Inés en Isla Coralina, Bruno en el faro ----------
func en_tienda(k: String) -> bool: return pos.distance_to(mundo.pos_gente(Datos.TIENDAS[k].quien)) < 7.0
func falta(k: String) -> bool: return k != "traje" and est[k] < Datos.MEJORAS[k].costos.size() and est[k] > est.traje + 1
func comprar(k: String) -> void:
	var c: Array = Datos.MEJORAS[k].costos
	if est[k] >= c.size() or est.monedas < c[est[k]] or falta(k) or not en_tienda(Datos.MEJORAS[k].donde): return
	est.monedas -= c[est[k]]; est[k] += 1; son.toca("mejora"); guardar(); abrir("Tienda")
func comprar_herramienta(k: String) -> void:
	if not Datos.HERRAMIENTAS.has(k) or est.herramientas.has(k) or not en_tienda(Datos.HERRAMIENTAS[k].donde) or est.monedas < int(Datos.HERRAMIENTAS[k].costo): return
	est.monedas -= int(Datos.HERRAMIENTAS[k].costo); est.herramientas.append(k); en_mano = k; t_mano = 2.0; son.toca("herramienta"); _verificar_retos(); guardar(); abrir("Tienda")

func activar_sonar() -> void:
	if not est.herramientas.has("sonar") or not uso.is_empty(): return
	usar("sonar", pos + Vector3(sin(cam_g), 0, cos(cam_g)) * 3.0, .7, func():
		t_sonar = 14.0; mundo.activar_sonar(_punta("sonar")); son.toca("sonar"); hud.avisar("Sonar activo: basura, fauna, SOS y ecos escondidos", 2.4); _eco_santuario())

func _rescate_pos(r: Dictionary) -> Vector3: return r.nodo.global_position
func _liberar_rescate(r: Dictionary) -> void:
	if r.libre: return
	var req: String = r.datos.herramienta
	if _falta(req): son.toca("lleno"); hud.avisar(_donde(req), 4.2); return
	usar(req, _rescate_pos(r), 2.0, func(): _liberar_ya(r))
func _liberar_ya(r: Dictionary) -> void:
	son.toca("rescate"); mundo.liberar_rescate(r, false, pos + Vector3(0, .9 if estado_mov in ["tierra", "barco"] else 0.0, 0)); _polvo(_rescate_pos(r)); var rd: Dictionary = r.datos
	if not est.rescates.has(r.id): est.rescates.append(r.id); est.monedas += int(rd.premio)
	if rd.criatura != "ballena" and not est.criaturas.has(rd.criatura): est.criaturas.append(rd.criatura)
	if ruta_fija != null and ruta_fija.tipo == "rescate": ruta_fija = null
	hud.avisar("¡Rescataste a %s! +%d monedas" % [rd.nombre, rd.premio], 4.6); _verificar_retos(); guardar()
	_escena_rescate(r)

# ---------- El momento del rescate: la cámara se aparta para ver al animal salir de la red y despedirse ----------
var salvado := {}
func _escena_rescate(r: Dictionary) -> void:
	_soltar(); vel = Vector3.ZERO; accion = ""; ficha.visible = false; cam_p = camara.position; modo = "rescate"
	salvado = {"r": r, "t": 0.0, "cam": _camara_rescate(r), "mira": pos + Vector3(sin(cam_g) * 4.0, .8, cos(cam_g) * 4.0)}
func _camara_rescate(r: Dictionary) -> Vector3: # el lugar desde donde mejor se ven los dos, sin roca ni columnas de por medio
	var a: Vector3 = r.p0; var m := a.lerp(pos, .36); var lado := Vector2(a.x - pos.x, a.z - pos.z).normalized(); var gr: float = r.paseo.largo; var mejor := camara.position; var pm := -1e9
	for D in [2.5 + gr * .95, 2.1 + gr * .75, 1.8 + gr * .6]:
		for k in 16:
			var d := Vector2.from_angle(k * TAU / 16); for y in ([-.9, -.6] if r.en_superficie else [.5, 1.3, 2.4]):
				var c := m + Vector3(d.x * D, y, d.y * D)
				c.y = minf(c.y, -.6) # en la superficie se mira desde abajo del agua: ahí está el animal
				if c.y < mundo.altura(c.x, c.z) + .7 or mundo.en_roca(c, .6): continue
				var p: float = D * .5 + 2.0 * (1.0 - absf(d.dot(lado))) + (.4 if y < 2.0 else 0.0) - c.distance_to(camara.position) * .06
				for o in [a, pos, a + Vector3(0, .8, 0)]: p -= 4.0 * _tapado(c, o)
				if p > pm: pm = p; mejor = c
	return mejor
func _tapado(a: Vector3, b: Vector3) -> float: # 1 si algo macizo queda entre los dos puntos
	var hs: Array = mundo.choques_cerca(a) + mundo.choques_cerca(b)
	for i in range(0, 10):
		var p := a.lerp(b, i / 10.0); if p.y < mundo.altura(p.x, p.z) + .1 or mundo.en_roca(p, .25): return 1.0
		for h in hs: if p.distance_to(h[0]) < h[1] * .95: return 1.0
	return 0.0
func _rescatando(dt: float) -> void:
	salvado.t += dt; vel = vel.lerp(Vector3.ZERO, minf(1, dt * 5)); var a: Vector3 = mundo.pos_animal(salvado.r) - pos
	if Vector2(a.x, a.z).length() > .3: giro = lerp_angle(giro, atan2(a.x, a.z), minf(1, dt * 5))
	if salvado.t > 3.0 and not salvado.has("fiesta"): salvado.fiesta = true; gesticula("celebrar", 1.8)
	if salvado.t > 6.4: _fin_rescate()
func _fin_rescate() -> void: # el jugador retoma el control mirando hacia el animal
	if modo != "rescate": return
	var a: Vector3 = mundo.pos_animal(salvado.r) - pos; if Vector2(a.x, a.z).length() > .3: cam_g = atan2(a.x, a.z); giro = cam_g; cam_i = clampf(atan2(a.y, Vector2(a.x, a.z).length()), -.35, .35)
	modo = "juego"; cam_p = camara.position; salvado = {}; _soltar()

func progreso_reto(r: Dictionary) -> int:
	match r.tipo:
		"superficie": return 1 if est.salio_mar else 0
		"guinos": return int(est.pato) + int(est.arcade)
		"carreras": return desafios.medallas()
		"oros": return Datos.CARRERAS.filter(func(d): return desafios.mejor(d.id) == 3).size()
		"campanas", "altar": return int(est.desafios.has(r.tipo))
		"record": return est.record
	return est[r.tipo].size()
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
	var lint: bool = est.herramientas.has("linterna")
	for q in mundo.criaturas:
		if not q.aqui or est.criaturas.has(q.id): continue
		var p := mundo.pos_criatura(q); var d: Dictionary = Datos.CRIATURAS[q.id]; var rango: float = d.rango * (1.6 if lint and (p.y < -14.0 or oscuro > .4) else 1.0)
		if p.distance_to(pos) < rango and (p - camara.position).normalized().dot(-camara.global_basis.z) > .6:
			q.mira += dt
			if q.mira > .7:
				est.criaturas.append(q.id); est.monedas += int(d.premio); son.toca("descubre"); _mostrar_ficha(q.id, d); _verificar_retos(); guardar()
		else: q.mira = 0
	# Animales que vuelven y nombre de la zona al entrar
	t_vuelven -= dt
	if t_vuelven > 0.0: return
	t_vuelven = 1.0; _avisar_vuelta(); _pisar_isla()
	var z := mundo.zona_en(pos.x, pos.z)
	if not z.is_empty() and z.id != zona_act and (not z.has("oculta") or est.zonas_ocultas.has(z.oculta)) and Vector2(pos.x, pos.z).distance_to(z.c) < z.r: 
		zona_act = z.id; var pc := _pct(z.id); var fa := _que_falta(_pendientes(z.id)) if pc >= 80 else ""; hud.rotular(z.nombre, "%d %% limpio%s" % [pc, "" if fa == "" else ": " + fa])
func _pisar_isla() -> void: # la primera vez que pones un pie en cada isla queda en el mapa
	if estado_mov != "tierra": return
	for q in Datos.ISLAS:
		if est.islas.has(q.id) or Vector2(pos.x, pos.z).distance_to(q.p) > q.r * 1.1: continue
		est.islas.append(q.id); son.toca("descubre"); hud.avisar("%s  (%d de %d islas)" % [q.get("txt", "Pisaste " + q.nombre), est.islas.size(), Datos.ISLAS.size()], 4.5); _verificar_retos(); guardar()
func _tapa_cofre(q: Dictionary, abierto: bool) -> void: q.n.material_override.set_shader_parameter("brillo", 0.0 if abierto else .22)
func _abrir_cofre(q: Dictionary) -> void:
	usar("", q.p, 1.2, func():
		if est.cofres.has(q.id): return
		est.cofres.append(q.id); est.monedas += int(q.d.premio); _tapa_cofre(q, true); son.toca("mejora"); son.toca("moneda"); gesticula("celebrar", 1.8); hud.avisar("%s  +%d monedas  (%d de %d cofres)" % [q.d.txt, q.d.premio, est.cofres.size(), Datos.COFRES.size()], 7); _verificar_retos(); guardar())
# Lo que falta para el 100 %: basura suelta y también montones, autos hundidos y camas.
func _pendientes(z := "") -> Array:
	var f := func(q): return q.vivo and (z == "" or q.zona == z)
	return mundo.basura.filter(func(q): return q.va == 0 and f.call(q)) + mundo.montones.filter(f)
func _traba(q: Dictionary) -> String: # por qué todavía no se puede sacar; vacío si ya se puede
	if q.get("cueva", "") != "" and not est.muros.has(q.cueva): return "tras una barrera"
	if q.has("tipo") and _falta(Datos.BASURA[q.tipo].get("herramienta", "")): return "pide " + Datos.HERRAMIENTAS[Datos.BASURA[q.tipo].herramienta].nombre.to_lower()
	return "más hondo que tu traje" if -q.p.y > val("traje") + 1.0 else ""
func _el_mas_cercano(l: Array): # primero lo que ya se puede sacar
	var m = null; var d := 1e18
	for q in l:
		var e: float = q.p.distance_squared_to(pos) + (1e9 if _traba(q) != "" else 0.0)
		if e < d: d = e; m = q
	return m
func _nombre_de(q: Dictionary) -> String: var t := _traba(q); return q.nombre.substr(0, 1).to_lower() + q.nombre.substr(1) + (" (%s)" % t if t != "" else "")
func _que_falta(l: Array) -> String:
	if l.is_empty(): return ""
	if l.size() > 3: var m: int = l.filter(func(q): return not q.has("tipo")).size(); return "faltan %d%s" % [l.size(), "" if m == 0 else ", %d de ellos grandes" % m if m > 1 else ", uno de ellos grande"]
	return ("falta " if l.size() == 1 else "faltan ") + " y ".join(l.map(_nombre_de)) if l.size() < 3 else "faltan %s, %s y %s" % l.map(_nombre_de)
func _zona_lista(z: String) -> void: # aviso al dejar una zona al 100 %
	if not _pendientes(z).is_empty(): return
	var d: Dictionary = Datos.de(Datos.ZONAS, z); son.toca("mejora"); hud.rotular(d.nombre, "¡100 % limpio!", 4.5)
func _pct(z: String) -> int:
	for q in mundo.progreso_zonas(): if q.id == z: return q.pct
	return 0
func _cumple(si: Array) -> bool:
	match si[0]:
		"monumento": return est.monumentos.has(si[1])
		"muro": return est.muros.has(si[1])
		"flota": return est.flota.size() >= int(si[1])
	var tot := 0
	for q in Datos.ZONAS: if q.id == si[0]: tot = q.basura[0] + q.basura[1] + q.basura[2] + q.montones + q.get("extra", 0)
	return zona_limpio.get(si[0], 0) * 100.0 >= tot * float(si[1])
func _avisar_vuelta() -> void:
	var v := mundo.poblar(_cumple).filter(func(x): return not est.criaturas.has(x))
	if not v.is_empty(): son.toca("descubre", .8); hud.avisar("El agua está más limpia. Volvió: " + ", ".join(v.map(func(x): return Datos.CRIATURAS[x].nombre)), 4.5)

# ---------- Acciones ----------
func _acc(x: String, f: Callable) -> void: accion = x; accion_f = f
func _acciones() -> void:
	accion = ""; accion_f = Callable(); var pa := paso()
	for k in mundo.gente:
		if not mundo.gente[k].n.visible or mundo.pos_gente(k).distance_to(pos) > (2.8 if k == "lia" else 4.2) or not estado_mov in ["tierra", "barco"]: continue
		var nom: String = Datos.GENTE[k].nombre.get_slice(" ", 0)
		if pa.get("t") == "habla" and pa.quien == k: _acc("Hablar con " + nom, func(): est.hablado.append(pa.id); _historia()); return
		for z in Datos.TIENDAS:
			if Datos.TIENDAS[z].quien == k: _acc(Datos.TIENDAS[z].nombre, func(): tienda = z; abrir("Tienda")); return
		_acc("Saludar a " + nom, func(): charla([[k, _saludo(k)]])); return
	if desafios.accion() or _acciones_ocultas(): return
	if mundo.altar.p.distance_to(pos) < 5.6: _acc("Mirar en el altar" if not est.desafios.has("altar") else "Volver a jugar", func(): _entrar_reto(mundo.altar)); return
	for r in mundo.rescates:
		if not r.libre and rescate_visible(r) and _rescate_pos(r).distance_to(pos) < 5.4: _acc("Liberar a " + r.datos.nombre.get_slice(",", 0) if not _falta(r.datos.herramienta) else "Falta: " + Datos.HERRAMIENTAS[r.datos.herramienta].nombre, _liberar_rescate.bind(r)); return
	for m in mundo.muros:
		if m.vivo and m.p.distance_to(pos) < m.r + 2.4: _acc("Romper la barrera" if not _falta(m.d.herramienta) else "Falta: " + Datos.HERRAMIENTAS[m.d.herramienta].nombre, _romper.bind(m)); return
	for m in mundo.monumentos:
		if m.p.distance_to(pos) < (8.0 if m.id == "ballena" else 6.0): _acc(["Limpiar guardián" if not _falta("cepillo") else "Falta: Cepillo de coral", "Entrar al recuerdo", "Volver a jugar"][m.estado], _guardian.bind(m)); return
	for q in mundo.flota:
		if q.fuera: continue
		for k in q.pts:
			if not q.pts[k].hecho and q.pts[k].p.distance_to(pos) < 3.8: _acc(Datos.SABOTAJES[k].nombre, _sabotear.bind(q, k)); return
	for m in mundo.montones:
		if m.vivo and m.p.distance_to(pos) < 2.6 + m.esc: _acc(("Aspirar " if est.herramientas.has("aspiradora") else "Remover ") + m.nombre.get_slice(" ", 1), _remover.bind(m)); return
	for q in mundo.cofres:
		if not est.cofres.has(q.id) and q.p.distance_to(pos) < 3.2: _acc("Abrir el cofre", _abrir_cofre.bind(q)); return
	for m in mundo.mensajes:
		if m.n.visible and m.p.distance_to(pos) < 3.4: _acc("Leer mensaje", _leer.bind(m)); return
	if not est.bitacora and mundo.bitacora.p.distance_to(pos) < 5.0: _acc("Tomar la bitácora", _tomar_bitacora)
	elif pos.distance_to(mundo.pato_pos) < 5.5: _acc("Saludar", _saludar)
	elif pos.distance_to(mundo.arcade_pos) < 4.0: _acc("Echar una moneda", _maquinita)
	elif estado_mov == "superficie" and Vector2(pos.x, pos.z).length() < 7.2: _acc("Subir al barco", subir_al_barco)
func _saludo(k: String) -> String:
	if k == "lia":
		if est.final: return "Tengo horas de grabación de Luna y Lucero cantando juntos. Este archipiélago volvió a tener voz."
		if est.paso > idx("m_medusa"): return "La séptima nota sigue latiendo en el fondo de la fosa. Cuando bajes, estaré escuchando cada segundo en la radio."
		if est.flota.size() >= 3: return "Ya anoté %d especies de vuelta y el agua se aclara cada tarde. Voy a necesitar otro cuaderno." % est.criaturas.size()
		return "Tres barcos, tres reflectores. Espera a que el haz pase de largo y actúa rápido bajo el casco."
	if est.final: return "¿La oyes? Tomás decía que Luna cantaba para que ningún marino se perdiera. Hoy me devolvió el camino a casa."
	if est.paso > idx("fosa"): return "La caverna ya está abierta. Bajaría contigo si pudiera… saca a esa cría de ahí, Nilo."
	return "Hoy saqué once redes viejas del banco. Me quedan treinta años de deuda con este mar, pero ya empecé a pagarla."
func _leer(m: Dictionary) -> void:
	est.mensajes.append(m.i); m.n.visible = false; est.monedas += 15; son.toca("descubre"); hud.avisar("%s  (%d de %d)" % [Datos.MENSAJES[m.i].txt, est.mensajes.size(), Datos.MENSAJES.size()], 9); _verificar_retos(); guardar()
func _tomar_bitacora() -> void:
	var i := idx("bitacora")
	if est.paso < i: hud.avisar("Hay algo aquí, tapado por la basura. Limpia el naufragio primero." if est.paso > idx("pinzas") else "Un barco hundido. Alguien de la isla sabrá su historia.", 4); return
	usar("", mundo.bitacora.p, 1.4, func(): est.bitacora = true; mundo.bitacora.n.visible = false; guardar(); _historia())
func _saludar() -> void:
	son.toca("cuac"); hud.avisar("Su Majestad el Pato. Cayó de un barco de juguetes y fundó su reino." + ("" if est.pato else " +40 monedas"), 5)
	if not est.pato: est.pato = true; est.monedas += 40; _verificar_retos(); guardar()
func _maquinita() -> void:
	if est.monedas < 1: son.toca("lleno"); hud.avisar("Pide una moneda, y no traes ninguna", 3); return
	est.monedas -= 1; puzzle.meta = 0 if est.arcade else 25; var f := Basis(Vector3.UP, -.8).z; _entrar_reto({"p": mundo.arcade_pos, "frente": f, "d": Datos.MAQUINITA, "id": "arcade"})

# ---------- Pesca ilegal: cortar, abrir, trabar y que no te vean ----------
func _sabotear(q: Dictionary, k: String) -> void:
	if est.paso < idx("flota"): hud.avisar("Son barcos de pesca ilegal. Solo contra tres no vas a poder: busca ayuda.", 4.5); return
	var d: Dictionary = Datos.SABOTAJES[k]
	if _falta(d.herramienta): son.toca("lleno"); hud.avisar(_donde(d.herramienta), 4); return
	usar(d.herramienta, q.pts[k].p, 1.9, func():
		q.pts[k].hecho = true; q.pts[k].m.visible = false; est.sabotajes.append(q.id + ":" + k); son.toca("rescate"); _polvo(q.pts[k].p)
		var n: int = q.pts.values().filter(func(o): return o.hecho).size()
		if n < 3: hud.avisar("%s: %d de 3 sabotajes" % [q.d.nombre, n], 3); guardar(); return
		mundo.echa_barco(q); est.flota.append(q.id); est.monedas += 50; son.toca("mejora"); hud.avisar("¡%s no puede pescar más! +50 monedas" % q.d.nombre, 4.5); _verificar_retos(); _avisar_vuelta(); guardar())
func _vigilancia(dt: float) -> void:
	if est.paso < idx("flota") or est.flota.size() >= 3: alerta = 0.0; return
	alerta = clampf(alerta + (mundo.visto_por_flota(pos) * 1.25 if modo == "juego" else 0.0) * dt - .3 * dt, 0.0, 1.0)
	if alerta >= 1.0:
		alerta = 0.0; uso = {}; gesticula("golpe", 1.4); son.toca("lleno"); hud.avisar("¡Te vieron! La corriente de las hélices te arrastró lejos. Espera a que pase el reflector.", 5)
		_viajar_a(Datos.de(mundo.estaciones, "boya_banco").llegada)

# ---------- Misiones secundarias: las zonas ocultas, contadas dentro de la historia de Nilo ----------
func _oculta(id: String) -> Dictionary: return est.ocultas.get(id, {"paso": 0, "bitacora": false, "eco": false})
func _cap_actual() -> int: return paso().cap if not paso().is_empty() else Datos.CAPITULOS.size()
func rescate_visible(r: Dictionary) -> bool: return not r.datos.has("oculta") or int(_oculta(r.datos.oculta).paso) >= 2 # no se adelanta el secreto
func _dentro_oculta(d: Dictionary) -> bool:
	if d.has("cueva"): var q := mundo.cueva_de(pos); return not q.is_empty() and q.id == d.cueva and mundo.dentro_de_cueva(pos) > .5 and Vector2(pos.x, pos.z).distance_to(q.c2) < 26.0
	return Vector2(pos.x, pos.z).distance_to(d.p) < 18.0 and absf(pos.y - mundo.altura(pos.x, pos.z)) < 16.0
func _lineas_de(l: Array) -> Array: # Bruno y Barrales solo hablan si ya los conoces
	return l.filter(func(x): return x[0] != "barrales" or est.paso > idx("barrales1")).filter(func(x): return x[0] != "bruno" or est.paso > idx("bruno1"))
func _revisar_ocultas() -> void:
	if modo != "juego" or not uso.is_empty(): return
	for d in Datos.OCULTAS:
		var st := _oculta(d.id); var n := int(st.paso)
		if n == 0:
			if not _dentro_oculta(d): continue
			if _cap_actual() < d.cap: _tope("Aquí hay algo escondido. Vuelve cuando la historia avance."); continue # no se adelanta a su capítulo
			est.zonas_ocultas.append(d.id); est.ocultas[d.id] = {"paso": 1, "bitacora": false, "eco": false}; est.monedas += int(d.premio[0])
			son.toca("secreto"); hud.rotular(d.nombre, "Zona oculta descubierta  +%d monedas" % d.premio[0], 4.5); _verificar_retos(); guardar(); charla(_lineas_de(d.pasos[0].dialogo)); return
		var pb: Vector2i = mundo.progreso_oculta(d.id)
		if n == 1 and pb.x >= pb.y and (not d.get("bitacora", false) or st.bitacora):
			st.paso = 2; _mostrar_rescates_ocultos(); son.toca("historia"); hud.rotular(d.titulo, d.pasos[1].t, 4.0); guardar(); charla(_lineas_de(d.pasos[1].dialogo)); return
		if n == 2 and ((d.has("rescate") and est.rescates.has(d.rescate)) or (d.get("eco", false) and st.eco)):
			st.paso = 3; est.historias.append(d.id); est.monedas += int(d.premio[1]); mundo.iluminar_oculta(d.id, true); son.toca("historia"); son.toca("mejora")
			if ruta_fija != null and ruta_fija.tipo == "oculta": ruta_fija = null
			hud.rotular(d.titulo, "Misión secundaria completada  +%d monedas" % d.premio[1], 5.0); _verificar_retos(); guardar(); charla(_lineas_de(d.pasos[2].dialogo)); return
func _lucero_en_casa() -> void: # al final de la historia Lucero ya nada con su madre en la bahía
	for r in mundo.rescates: if r.id == "rescate_lucero": r.nodo.visible = not est.final
func _mostrar_rescates_ocultos() -> void: # el animal atrapado aparece cuando su misión llega a él
	for r in mundo.rescates: if r.datos.has("oculta"): r.nodo.visible = r.libre or rescate_visible(r)
func _leer_bitacora_capitan(d: Dictionary) -> void:
	usar("", mundo.ocultas[d.id].p_int, 1.2, func():
		est.ocultas[d.id].bitacora = true; son.toca("historia"); guardar(); charla(_lineas_de(d.leer), _revisar_ocultas))
func _despertar_perla(d: Dictionary) -> void:
	if _falta("sonar"): son.toca("lleno"); hud.avisar(_donde("sonar"), 4.2); return
	activar_sonar()
func _eco_santuario() -> void: # el pulso del sonar despierta la perla del altar
	for d in Datos.OCULTAS:
		if d.get("eco", false) and int(_oculta(d.id).paso) == 2 and pos.distance_to(mundo.ocultas[d.id].p_int) < 16.5: est.ocultas[d.id].eco = true; _revisar_ocultas()
func _acciones_ocultas() -> bool:
	for d in Datos.OCULTAS:
		var st := _oculta(d.id); var o: Dictionary = mundo.ocultas[d.id]
		if d.get("bitacora", false) and int(st.paso) >= 1 and not st.bitacora and o.p_int.distance_to(pos) < 6.0: _acc("Leer la bitácora del capitán", _leer_bitacora_capitan.bind(d)); return true
		if d.get("eco", false) and int(st.paso) == 2 and o.p_int.distance_to(pos) < 9.0: _acc("Despertar la perla" if not _falta("sonar") else "Falta: Sonar marino", _despertar_perla.bind(d)); return true
	return false
func _meta_oculta(d: Dictionary): # hacia dónde apunta la estrella cian de una misión secundaria
	var st := _oculta(d.id); var o: Dictionary = mundo.ocultas[d.id]
	if int(st.paso) == 1:
		if d.get("bitacora", false) and not st.bitacora: return o.p_int
		var m = null; var dm := 1e9
		for b in o.basura_ids: var q: Dictionary = mundo.por_id[b]; if q.vivo and q.va == 0 and q.p.distance_to(pos) < dm: dm = q.p.distance_to(pos); m = q.p
		return m
	if int(st.paso) == 2:
		if d.has("rescate"): for r in mundo.rescates: if r.id == d.rescate: return _rescate_pos(r)
		return o.p_int
	return null
func _txt_oculta(d: Dictionary) -> String:
	var st := _oculta(d.id); var pb: Vector2i = mundo.progreso_oculta(d.id)
	if int(st.paso) == 1: return "%s: %d/%d" % [d.pasos[0].meta, pb.x, pb.y] + ("  •  Bitácora: %s" % ("leída ✓" if st.bitacora else "pendiente") if d.get("bitacora", false) else "")
	if int(st.paso) == 2: return d.pasos[1].meta
	return "Completada ✓"

# ---------- Historia: un solo paso a la vez, y lo que ya hiciste cuenta ----------
func idx(id: String) -> int:
	for i in Datos.HISTORIA.size(): if Datos.HISTORIA[i].id == id: return i
	return -1
func paso() -> Dictionary: return Datos.HISTORIA[est.paso] if est.paso < Datos.HISTORIA.size() else {}
func cumplido(q: Dictionary) -> bool:
	match q.t:
		"basura": return est.basura.size() >= q.n
		"descarga": return est.descargas >= q.n
		"habla": return est.hablado.has(q.id)
		"rescate": return est.rescates.has(q.que)
		"monumento": return est.monumentos.has(q.que)
		"herramienta": return est.herramientas.has(q.que)
		"muro": return est.muros.has(q.que)
		"flota": return est.flota.size() >= q.n
		"zona": return zona_limpio.get(q.que, 0) >= q.n
		"objeto": return bool(est[q.que])
		"mejora": return est[q.que] >= q.n
	return false
func _historia() -> void:
	if modo != "juego" or not uso.is_empty() or paso().is_empty() or not cumplido(paso()): return
	var q := paso(); est.paso += 1; var cap_antes: int = q.cap; var sig := paso()
	if q.has("da"):
		if q.da.has("herramienta") and not est.herramientas.has(q.da.herramienta): est.herramientas.append(q.da.herramienta); en_mano = q.da.herramienta; t_mano = 3.0
		if q.da.has("mejora"): est[q.da.mejora[0]] = maxi(est[q.da.mejora[0]], q.da.mejora[1])
		son.toca("herramienta")
	_gente_visible(); _verificar_retos(); guardar(); t_meta = 0.0
	var luego := func():
		if sig.is_empty(): _final()
		elif sig.cap != cap_antes: _capitulo(sig.cap)
	if q.has("dialogo"): charla(q.dialogo, luego)
	else: luego.call()
func _capitulo(c: int) -> void: son.toca("mejora"); hud.rotular(Datos.CAPITULOS[c], "Capítulo %d" % (c + 1), 5.0)
func _final() -> void:
	est.final = true; _lucero_en_casa(); est.monedas += 200; ruta_fija = null; mundo.canto = _canto(); mundo.calcular_vida(true); mundo.poblar(_cumple); guardar()
	await _viajar_a(Vector3(4, -12.5, 12)); escena = 11.0; son.toca("sala"); hud.rotular("El mar canta otra vez", "Fin de la historia", 9.0) # Luna y Lucero dan la vuelta a la bahía
	for i in 8: son.nota(i, .34 * i + .3)
	await _espera(9.5); hud.avisar(Datos.EPILOGO, 11)
func _gente_visible() -> void:
	mundo.gente.lia.n.visible = est.paso >= idx("lia1"); mundo.gente.barrales.n.visible = est.paso >= idx("barrales1"); mundo.bitacora.n.visible = not est.bitacora and est.paso >= idx("bitacora")

func charla(l: Array, al_final := Callable()) -> void:
	_soltar(); lineas = l; i_linea = -1; fin_charla = al_final; modo = "charla"; ficha.visible = false; accion = ""; cam_p = camara.position; hud.t_aviso = 0
	cuadro = PanelContainer.new(); cuadro.add_theme_stylebox_override("panel", _estilo(Hud.ESPUMA, 26, 20)); cuadro.mouse_filter = Control.MOUSE_FILTER_IGNORE; capa.add_child(cuadro); capa.move_child(cuadro, velo.get_index())
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 22); h.mouse_filter = Control.MOUSE_FILTER_IGNORE; cuadro.add_child(h); h.add_child(_foto("", 176, 148))
	var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.mouse_filter = Control.MOUSE_FILTER_IGNORE; h.add_child(v)
	v.add_child(_label("", 28, Hud.TINTA, true)); var x := _label("", 25); x.custom_minimum_size.y = 104; x.size_flags_vertical = Control.SIZE_EXPAND_FILL; v.add_child(x)
	var w := minf(1000, hud.size.x - 60); cuadro.custom_minimum_size = Vector2(w, 188); cuadro.position = Vector2((hud.size.x - w) * .5, hud.size.y - 212); _sig_linea()
func _sig_linea() -> void:
	var x: Label = cuadro.get_child(0).get_child(1).get_child(1)
	if i_linea >= 0 and x.visible_ratio < 1.0: x.visible_ratio = 1.0; return # primer toque: completa el texto
	i_linea += 1
	if i_linea >= lineas.size():
		cuadro.queue_free(); cuadro = null; modo = "juego"; mundo.habla(""); lineas = []
		if fin_charla.is_valid(): var f := fin_charla; fin_charla = Callable(); f.call()
		return
	var g: Dictionary = Datos.GENTE[lineas[i_linea][0]].duplicate(); var h := cuadro.get_child(0); var n: Label = h.get_child(1).get_child(0)
	if lineas[i_linea][0] == "nilo": g.foto = "buzo_" + est.genero # el retrato es el del buzo que elegiste
	n.text = g.nombre; n.add_theme_color_override("font_color", Color(g.color)); x.text = _con_genero(lineas[i_linea][1]); x.visible_ratio = 0.0; t_linea = 0.0; h.get_child(0).visible = g.foto != ""
	if g.foto != "": h.get_child(0).get_child(0).texture = load("res://texturas/foto_%s.png" % g.foto)
	mundo.habla(lineas[i_linea][0]); son.toca("paso")
func _con_genero(x: String) -> String: return x.replace("¡Un buzo!", "¡Una buzo!") if est.genero == "mujer" else x
func _charlando(dt: float) -> void:
	t_linea += dt; var x: Label = cuadro.get_child(0).get_child(1).get_child(1); x.visible_ratio = minf(1.0, maxf(x.visible_ratio, t_linea * 46.0 / maxf(1.0, x.text.length())))

# ---------- Guardianes: tallar la mugre y entrar a su recuerdo en pixel art ----------
func _guardian(m: Dictionary) -> void:
	if m.estado > 0: _entrar_reto(m); return
	if _falta("cepillo"): son.toca("lleno"); hud.avisar("Está cubierto de mugre. Inés, en Isla Coralina, tiene con qué limpiarlo.", 4.5); return
	mundo.pinta_guardian(m, 0); var t := create_tween().set_parallel(true)
	t.tween_method(func(v): for k in m.mats: k.set_shader_parameter("mugre", v), 1.0, 0.0, 3.0)
	for i in m.costra.size(): t.tween_callback(func(): m.costra[i].visible = false; _polvo(m.costra[i].global_position, 12)).set_delay(.35 + i * .36)
	usar("cepillo", m.p, 3.1, func():
		mundo.pinta_guardian(m, 1); est.tallados.append(m.id); est.monedas += 15; son.toca("sala"); guardar(); _entrar_reto(m))
func _espera(s: float): return get_tree().create_timer(s).timeout
func _pix(a: float) -> void: pixel.visible = a > 0; pixel.material.set_shader_parameter("alto", a)
func _entrar_reto(m: Dictionary) -> void:
	if modo != "juego": return
	lugar = m; modo = "paso"; entra = true; _soltar(); accion = ""; hud.t_aviso = 0; ficha.visible = false; son.toca("pixel"); await _espera(.25)
	for a in [240, 150, 96, 60, 38, 24]: _pix(a); await _espera(.13)
	await create_tween().tween_property(velo, "color:a", 1.0, .18).finished
	puzzle.visible = true; puzzle.abrir(m.d); modo = "puzzle"; ult = Vector2i.ZERO; son.pixel(true); create_tween().tween_property(velo, "color:a", 0.0, .25)
func _perdio_maquinita(n: int) -> void:
	var nuevo: bool = n > est.record; est.record = maxi(est.record, n); _salir_reto(false); await _espera(1.3)
	hud.avisar(("¡Nuevo récord: %d puntos!" if nuevo else "%d puntos. Tu récord es " + str(est.record)) % n, 4); _verificar_retos(); guardar()
func _salir_reto(ok: bool) -> void:
	if modo != "puzzle": return
	modo = "paso"; _soltar(); await create_tween().tween_property(velo, "color:a", 1.0, .18).finished
	entra = false; cuerpo.scale = Vector3.ONE; pos = mundo.saca_de_roca(lugar.p + lugar.frente * 5.0, .95); pos.y = maxf(pos.y, mundo.altura(pos.x, pos.z) + 1.2); vel = Vector3.ZERO; estado_mov = "agua"; _pos_ant = pos; var v: Vector3 = lugar.p - pos; giro = atan2(v.x, v.z); cam_g = giro
	puzzle.visible = false; puzzle.activo = false; son.pixel(false); create_tween().tween_property(velo, "color:a", 0.0, .2)
	for a in [24, 38, 60, 96, 150, 240]: _pix(a); await _espera(.1)
	_pix(0); modo = "juego"; cam_p = camara.position
	if ok: _ganar_reto()
func _ganar_reto() -> void:
	gesticula.call_deferred("celebrar", 2.4)
	if lugar.id == "arcade":
		est.record = maxi(est.record, puzzle.puntos)
		if not est.arcade: est.arcade = true; est.monedas += Datos.MAQUINITA.premio; son.toca("mejora"); hud.avisar("¡Ganaste en MAREA 1987! Ahora juega sin fin, por el récord. +%d monedas" % Datos.MAQUINITA.premio, 5); _verificar_retos(); guardar()
		return
	if lugar.id == "altar":
		mundo.enciende_altar(true)
		if not est.desafios.has("altar"): est.desafios.append("altar"); est.monedas += Datos.ALTAR.premio; son.toca("rescate"); hud.avisar("%s. +%d monedas" % [Datos.ALTAR.txt, Datos.ALTAR.premio], 5.5); _verificar_retos(); guardar()
		return
	if est.monumentos.has(lugar.id): return
	est.monumentos.append(lugar.id); est.monedas += lugar.d.premio; mundo.pinta_guardian(lugar, 2); var n: int = est.monumentos.size()
	for i in n: son.nota(i, .24 * i)
	mundo.canto = _canto(); mundo.calcular_vida(); mundo.poblar(_cumple); _verificar_retos(); guardar()
	charla([["guardian", lugar.d.recuerdo]], func(): hud.avisar("%s. Nota %s: %d de 7. +%d monedas" % [lugar.d.vuelve, lugar.d.nota, n, lugar.d.premio], 5.5); _historia())

# ---------- Viajes ----------
func _viajar_a(p: Vector3) -> void:
	if modo == "panel": cerrar()
	modo = "paso"; entra = false; lugar = {"p": pos, "frente": Vector3(-sin(cam_g), 0, -cos(cam_g))}; _soltar(); son.toca("chapoteo")
	await create_tween().tween_property(velo, "color:a", 1.0, .3).finished
	pos = p; pos.y = maxf(pos.y, mundo.altura(p.x, p.z) + 1.0); vel = Vector3.ZERO; _pos_ant = pos; _sincronizar_estado_mov(true); cam_p = Vector3(999, 0, 0); modo = "juego"
	create_tween().tween_property(velo, "color:a", 0.0, .35); guardar()

# ---------- Objetivo, rutas y marcas ----------
func _cerca():
	var d := 1e9; var r = null
	for radio in [16.0, 48.0, 600.0]:
		for q in mundo.basura_cerca(pos, radio) if radio < 100.0 else mundo.basura.filter(func(o): return o.vivo):
			if q.va > 0 or -q.p.y > val("traje") + 1 or _falta(Datos.BASURA[q.tipo].get("herramienta", "")) or (q.cueva != "" and not est.muros.has(q.cueva)): continue
			var e: float = q.p.distance_squared_to(pos)
			if e < d: d = e; r = q.p
		if r != null: return r
	return r
func _rescate_mas_cercano():
	var d := 1e9; var res = null
	for r in mundo.rescates:
		if r.libre or not rescate_visible(r) or r.id == "rescate_lucero" and est.muros.size() < 3: continue
		var e := _rescate_pos(r).distance_to(pos)
		if e < d: d = e; res = r
	return res
func _tienda_p(k: String) -> Vector3: return mundo.pos_gente(Datos.TIENDAS[k].quien) + Vector3(0, 1, 0)
func _donde_paso(q: Dictionary): # hacia dónde apunta la marca del objetivo actual
	match q.t:
		"basura": return cerca_p
		"descarga": return Vector3(0, -5, 0) if est.carga > 0 else cerca_p
		"habla": return mundo.pos_gente(q.quien) + Vector3(0, 1.2, 0)
		"rescate": for r in mundo.rescates: if r.id == q.que: return _rescate_pos(r)
		"monumento": return Datos.de(mundo.monumentos, q.que).p
		"herramienta": var h: Dictionary = Datos.HERRAMIENTAS[q.que]; return _tienda_p(h.donde) if est.monedas >= h.costo else (_estacion_cercana() if est.monedas + est.valor >= h.costo else cerca_p)
		"mejora": var c: int = Datos.MEJORAS[q.que].costos[mini(est[q.que], 2)]; return _tienda_p(Datos.MEJORAS[q.que].donde) if est.monedas >= c else (_estacion_cercana() if est.monedas + est.valor >= c else cerca_p)
		"muro": return Datos.de(mundo.muros, q.que).p
		"objeto": return mundo.bitacora.p
		"flota":
			var m = null; var d := 1e9
			for b in mundo.flota: if not b.fuera: for k in b.pts.values(): if not k.hecho and k.p.distance_to(pos) < d: d = k.p.distance_to(pos); m = k.p
			return m
		"zona":
			var m = null; var d := 1e9
			for b in mundo.basura + mundo.montones: if b.vivo and b.zona == q.que and b.p.distance_to(pos) < d and -b.p.y < val("traje") + 1 and (b.get("cueva", "") == "" or est.muros.has(b.cueva)) and not (b.has("tipo") and _falta(Datos.BASURA[b.tipo].get("herramienta", ""))): d = b.p.distance_to(pos); m = b.p
			return m
	return null
func _estacion_cercana() -> Vector3:
	var m := Vector3(0, -5, 0); var d := pos.distance_to(m)
	for q in mundo.estaciones: if (not q.id.begins_with("boya") or est.boyas.has(q.id)) and q.p.distance_to(pos) < d: d = q.p.distance_to(pos); m = q.p
	return m
func _txt_paso(q: Dictionary) -> String:
	match q.t:
		"basura": return "%s: %d/%d" % [q.txt, mini(est.basura.size(), q.n), q.n]
		"zona": return "%s: %d/%d" % [q.txt, zona_limpio.get(q.que, 0), q.n]
		"flota": return "%s: %d/%d" % [q.txt, est.flota.size(), q.n]
		"herramienta": var c: int = Datos.HERRAMIENTAS[q.que].costo; return q.txt if est.monedas >= c else "%s. Llevas %d de %d monedas" % [q.txt, est.monedas + est.valor, c]
		"mejora": var c: int = Datos.MEJORAS[q.que].costos[mini(est[q.que], 2)]; return q.txt if est.monedas >= c else "%s. Llevas %d de %d monedas" % [q.txt, est.monedas + est.valor, c]
	return q.txt
func _objetivo(dt: float) -> void:
	t_meta -= dt
	if ruta_fija != null and not ruta_fija.has("zona") and ruta_fija.p.distance_to(pos) < 6.5: hud.avisar("Llegaste a: %s" % ruta_fija.nombre, 2.4); ruta_fija = null
	if t_meta < 0:
		t_meta = .35; _historia()
		if modo != "juego": return
		_revisar_ocultas()
		if modo != "juego": return
		cerca_p = _cerca(); var q := paso()
		if ruta_fija != null and ruta_fija.has("zona"): # la guía salta sola de una pieza a la siguiente hasta terminar la zona
			var l := _pendientes(ruta_fija.zona); var m = _el_mas_cercano(l)
			if m == null: hud.avisar("%s quedó al 100 %%" % ruta_fija.nombre, 4); ruta_fija = null
			else: ruta_fija.p = m.p; ruta_fija.txt = "%s: %s" % [ruta_fija.nombre, "falta" if l.size() == 1 else "faltan %d. Sigue" % l.size()] + " " + _nombre_de(m)
		if ruta_fija != null and ruta_fija.has("zona"): meta_txt = ruta_fija.txt; meta_p = ruta_fija.p
		elif ruta_fija != null: meta_txt = "Rumbo a: %s" % ruta_fija.nombre; meta_p = ruta_fija.p
		elif est.carga >= val("bolsa") - 1 and q.get("t") in [null, "basura", "zona", "herramienta", "mejora", "descarga"]: meta_txt = "Bolsa llena: descárgala"; meta_p = _estacion_cercana()
		elif not q.is_empty(): meta_txt = _txt_paso(q); meta_p = _donde_paso(q)
		elif limpio() < 1.0:
			var m = _el_mas_cercano(_pendientes()); meta_txt = "Termina de limpiar el mar: %d %%" % int(limpio() * 100); meta_p = null
			if m != null: meta_txt += ". Cerca: " + _nombre_de(m); meta_p = m.p
		else: meta_txt = "Mar limpio. ¡Gracias!"; meta_p = null
	hud.marcas = []
	if desafios.ocupado():
		meta_txt = "%s: aro %d de %d" % [desafios.act.d.nombre, desafios.i_aro, desafios.act.pts.size() - 1]; _marca(desafios.act.pts[desafios.i_aro], "O", Hud.SOL, true); return
	for q in desafios.carreras: if q.pts[0].distance_to(pos) < (70.0 if t_sonar > 0.0 else 34.0): _marca(q.pts[0], "O", Desafios.COLOR[desafios.mejor(q.id)], true)
	var barco := Vector3(0, -5, 0); var es_barco: bool = meta_p != null and meta_p == barco
	if meta_p != null and meta_p.distance_to(pos) > 4: _marca(meta_p, "B" if es_barco else "★" if ruta_fija != null else "!", Hud.SOL, true)
	var est_p := _estacion_cercana()
	if est.carga > val("bolsa") * .6 and est_p != meta_p: _marca(est_p, "B", Hud.ESPUMA, true)
	var sos := []
	for r in mundo.rescates: if not r.libre and rescate_visible(r) and (t_sonar > 0.0 or _rescate_pos(r).distance_to(pos) < 60.0): sos.append([_rescate_pos(r).distance_to(pos), _rescate_pos(r)])
	sos.sort_custom(func(a, b): return a[0] < b[0])
	for i in mini(sos.size(), 4 if t_sonar > 0.0 else 2): if meta_p == null or sos[i][1].distance_to(meta_p) > 2.0: _marca(sos[i][1] + Vector3(0, .9, 0), "SOS", Hud.CORAL, true, true)
	for d in Datos.OCULTAS: # misión secundaria en curso y cerca: estrella cian
		if int(_oculta(d.id).paso) in [1, 2] and mundo.ocultas[d.id].p.distance_to(pos) < 70.0:
			var mo = _meta_oculta(d)
			if mo != null and mo.distance_to(pos) > 3.0 and (meta_p == null or mo.distance_to(meta_p) > 2.0): _marca(mo, "★", Hud.CIAN, true)
	if est.paso == idx("flota"):
		for b in mundo.flota: if not b.fuera: for k in b.pts.values(): if not k.hecho and k.p.distance_to(pos) < 45.0 and k.p != meta_p: _marca(k.p, "X", Hud.CORAL, true)
	if t_sonar > 0.0:
		var pings: Array = mundo.basura_cerca(pos, 48.0).filter(func(q): return q.va == 0 and q.p.distance_to(pos) > 4.0) + mundo.montones.filter(func(q): return q.vivo and q.p.distance_to(pos) > 4.0 and q.p.distance_to(pos) < 60.0); pings.sort_custom(func(a, b): return a.p.distance_squared_to(pos) < b.p.distance_squared_to(pos))
		for i in mini(4, pings.size()): _marca(pings[i].p, "•", Hud.CIAN, true, false, true)
	var vistos := 0; var alcance := 62.0 if t_sonar > 0.0 else 30.0
	for q in mundo.criaturas:
		if vistos >= (3 if t_sonar > 0.0 else 1): break
		if q.aqui and not est.criaturas.has(q.id) and mundo.pos_criatura(q).distance_to(pos) < alcance: _marca(mundo.pos_criatura(q), "?", Hud.CIAN if t_sonar > 0.0 else Hud.CORAL, false, false, t_sonar > 0.0); vistos += 1

func _ajustar_zona_marca(s: Vector2, z: Vector2) -> Vector2:
	s = s.clamp(Vector2(60, 140), z - Vector2(170, 90))
	if s.x > z.x - 232.0 and s.y < 294.0:
		if (s.x - (z.x - 232.0)) <= (294.0 - s.y): s.x = z.x - 232.0
		else: s.y = 294.0
	if s.x < hud.m.position.x + 575.0: s.y = maxf(s.y, hud.m.position.y + 165.0) # debajo de los dos renglones del objetivo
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

func _portada() -> void:
	portada = Control.new(); portada.set_anchors_preset(Control.PRESET_FULL_RECT); portada.mouse_filter = Control.MOUSE_FILTER_IGNORE; capa.add_child(portada)
	var v := VBoxContainer.new(); v.position = Vector2(84, 84); v.custom_minimum_size = Vector2(620, 0); v.add_theme_constant_override("separation", 14); portada.add_child(v)
	var l := _label("Marea\nLimpia", 124, Hud.ESPUMA, true); l.add_theme_constant_override("line_spacing", -34); l.add_theme_color_override("font_shadow_color", Color(Hud.TINTA, .4)); l.add_theme_constant_override("shadow_offset_y", 7); l.add_theme_constant_override("shadow_offset_x", 0); v.add_child(l)
	var s := _label("El mar de Isla Coralina dejó de cantar.\nAverigua por qué.", 28, Hud.ESPUMA); s.add_theme_constant_override("outline_size", 7); s.add_theme_color_override("font_outline_color", Color(Hud.TINTA, .45)); v.add_child(s)
	var e := Control.new(); e.custom_minimum_size.y = 16; v.add_child(e)
	var b := _boton("Continuar" if est.basura.size() or est.paso else "Al agua", Hud.CORAL, Color("#b9301f"), Color.WHITE, 42); b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN; b.custom_minimum_size = Vector2(290, 96); b.pressed.connect(empezar)
	var fila := HBoxContainer.new(); fila.add_theme_constant_override("separation", 26); v.add_child(fila); fila.add_child(b) # el botón y, al lado, qué buzo
	_fila_genero(fila, 22, ESPUMA_PORTADA)

# Elegir buzo: en la portada y en la pestaña Equipo. Se guarda en la partida.
const ESPUMA_PORTADA := Color("#f3fbf6")
func _fila_genero(v: Container, n: int, col: Color) -> void:
	var row := HBoxContainer.new(); row.name = "fila_genero"; row.add_theme_constant_override("separation", 10); v.add_child(row)
	var l := _label("Tu buzo:", n + 2, col, true); l.autowrap_mode = TextServer.AUTOWRAP_OFF; l.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN; l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	if col == ESPUMA_PORTADA: l.add_theme_constant_override("outline_size", 6); l.add_theme_color_override("font_outline_color", Color(Hud.TINTA, .55))
	row.add_child(l)
	for g in ["hombre", "mujer"]:
		var b := _boton(g.capitalize(), Color("#1486e8"), Color("#0c559a"), Color.WHITE, n); b.name = "gen_" + g; b.custom_minimum_size = Vector2(136, 54); b.size_flags_vertical = Control.SIZE_SHRINK_CENTER; b.pressed.connect(cambiar_genero.bind(g)); row.add_child(b)
	_pinta_genero(v)
func _pinta_genero(raiz: Node) -> void:
	for g in ["hombre", "mujer"]:
		var b: Button = raiz.find_child("gen_" + g, true, false)
		if b == null: continue
		var on: bool = est.genero == g; var c := Color("#1486e8") if on else Color(Hud.TINTA, .5)
		for k in ["normal", "hover"]: b.add_theme_stylebox_override(k, _estilo(c, 18, 12, Color("#0c559a") if on else Color.TRANSPARENT))
		b.text = ("✓ " if on else "") + g.capitalize()

func empezar() -> void:
	if modo != "titulo" or not is_processing(): return
	portada.queue_free(); portada = null; pixel.visible = false; modo = "juego"; cam_p = Vector3(999, 0, 0); hud.guia = est.basura.is_empty(); _soltar()
	cam_p = camara.position
	var empieza := func(): hud.rotular(Datos.CAPITULOS[0], "Capítulo 1", 4.5); if hud.guia: hud.avisar("Pulgar izquierdo: nadar. Pulgar derecho: mirar.", 6)
	if est.prologo: hud.rotular(Datos.CAPITULOS[paso().cap] if not paso().is_empty() else "Mar libre", "Capítulo %d" % (paso().cap + 1) if not paso().is_empty() else "Isla Coralina")
	else: est.prologo = true; charla(Datos.PROLOGO, empieza)

func _hacer_ficha() -> void:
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
	var tabs := ["Tienda" if p == "Tienda" or (tienda != "" and en_tienda(tienda)) else "Equipo", "Historia", "Retos", "Criaturas", "Mapa"]
	for k in tabs:
		var on: bool = k == p
		var b := _boton(k, Hud.MAR if on else Color(Hud.TINTA, .08), Color.TRANSPARENT, Color.WHITE if on else Hud.TINTA, 23)
		b.custom_minimum_size.y = 54; b.pressed.connect(abrir.bind(k)); h.add_child(b)
	var e := Control.new(); e.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(e)
	var x := _boton("Cerrar", Color(Hud.TINTA, .08), Color.TRANSPARENT, Hud.TINTA, 22); x.custom_minimum_size.y = 54; x.pressed.connect(cerrar); h.add_child(x)
	var s := ScrollContainer.new(); s.size_flags_vertical = Control.SIZE_EXPAND_FILL; s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; v.add_child(s)
	var q := VBoxContainer.new(); q.size_flags_horizontal = Control.SIZE_EXPAND_FILL; q.add_theme_constant_override("separation", 14); s.add_child(q)
	call("_ver_" + p.to_lower(), q)

func _tarjeta(q: Container, bien := false) -> HBoxContainer:
	var card := PanelContainer.new(); card.add_theme_stylebox_override("panel", _estilo(Color("#daf4e7") if bien else Color("#e7f5f1"), 18, 14)); card.size_flags_horizontal = Control.SIZE_EXPAND_FILL; q.add_child(card)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 16); card.add_child(h); return h
func _dos(h: Container, a: String, b: String) -> VBoxContainer:
	var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 3); h.add_child(v); v.add_child(_label(a, 26, Hud.TINTA, true)); v.add_child(_label(b, 20)); return v
func _precio(h: Container, nom: String, x: String, listo: bool, inhabil: bool, f: Callable) -> void:
	var b := _boton(x, Color("#2a9d6f") if listo else Hud.SOL, Color.TRANSPARENT if listo else Color("#c98a00"), Color.WHITE if listo else Hud.TINTA, 23 if listo else 27)
	b.custom_minimum_size = Vector2(178, 66); b.disabled = listo or inhabil; b.name = nom
	if listo: b.add_theme_color_override("font_disabled_color", Color.WHITE); b.add_theme_stylebox_override("disabled", _estilo(Color("#2a9d6f"), 16, 10))
	b.pressed.connect(f); h.add_child(b)
func _frase_tienda(t: String) -> String:
	if t == "isla":
		if est.final: return "«Julián desayunó hoy en el taller por primera vez en treinta años. Todo empezó con tu barco en la bahía.»"
		if est.paso > idx("ines2"): return "«Le leí la bitácora de Tomás a Julián. A veces la verdad tarda años en salir a flote, pero siempre llega.»"
		if est.paso > idx("flota"): return "«Si encuentras algo de La Esperanza allá abajo, tráemelo. Necesito cerrar esa noche de una vez.»"
		return "«Lo que el mar trae roto, aquí sale arreglado. Todo lo hice pensando en devolverle el aire al arrecife.»"
	if est.final: return "«Anoche apagué el reflector un minuto solo para ver el agua brillar con el canto de Luna. Ya puedo descansar.»"
	if est.traje >= 3: return "«Ese traje aguanta el abismo entero. Yo no pude bajar por el último náufrago; confío en ti para traer a Lucero.»"
	if est.muros.has("muro_cristales"): return "«Desde la torre se ve resplandecer la gruta como en los viejos tiempos. Qué falta le hacía esto a la costa.»"
	return "«Equipo de rescate. Usado en mil tormentas, pero nunca me dejó abajo.»"
func _ver_tienda(q: VBoxContainer) -> void:
	if tienda == "": tienda = "isla"
	var d: Dictionary = Datos.TIENDAS[tienda]; var cab := HBoxContainer.new(); cab.add_theme_constant_override("separation", 18); q.add_child(cab); cab.add_child(_foto(Datos.GENTE[d.quien].foto, 130, 100))
	_dos(cab, "%s  •  Tienes %d monedas" % [d.nombre, est.monedas], _frase_tienda(tienda))
	for k in Datos.HERRAMIENTAS:
		var h: Dictionary = Datos.HERRAMIENTAS[k]
		if h.donde != tienda or (k == "cepillo" and not est.herramientas.has(k)): continue
		var tiene: bool = est.herramientas.has(k); var c := _tarjeta(q, tiene); _dos(c, h.nombre, h.txt); _precio(c, "compra_h_" + k, "Tuya ✓" if tiene else str(h.costo), tiene, est.monedas < int(h.costo), comprar_herramienta.bind(k))
	for k in Datos.MEJORAS:
		var m: Dictionary = Datos.MEJORAS[k]; var n: int = est[k]; var tope: bool = n >= m.costos.size()
		if m.donde != tienda: continue
		var c := _tarjeta(q, tope); _dos(c, m.nombre, m.txt % m.valores[n] + ("" if tope else ". Siguiente: %s" % m.valores[n + 1])); _precio(c, "compra_" + k, "Al máximo" if tope else "Pide traje" if falta(k) else str(m.costos[n]), tope, falta(k) or (not tope and est.monedas < m.costos[n]), comprar.bind(k))
func _ver_equipo(q: VBoxContainer) -> void:
	q.add_child(_label("%d monedas. Inés vende herramientas y bolsas; Bruno, trajes, aletas, guantes y luz." % est.monedas, 22, Hud.MAR, true))
	var cg := PanelContainer.new(); cg.add_theme_stylebox_override("panel", _estilo(Color("#e1f1f7"), 18, 12)); q.add_child(cg); _fila_genero(cg, 20, Hud.TINTA)
	for k in Datos.HERRAMIENTAS:
		var h: Dictionary = Datos.HERRAMIENTAS[k]; var tiene: bool = est.herramientas.has(k); var c := _tarjeta(q, tiene); _dos(c, h.nombre, h.txt)
		var l := _label("Tuya ✓" if tiene else Datos.TIENDAS[h.donde].nombre, 20, Color("#1f7a55") if tiene else Hud.MAR, true); l.custom_minimum_size.x = 190; l.size_flags_horizontal = Control.SIZE_SHRINK_END; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; c.add_child(l)
	for k in Datos.MEJORAS:
		var m: Dictionary = Datos.MEJORAS[k]; var c := _tarjeta(q, est[k] >= m.costos.size()); _dos(c, m.nombre, m.txt % m.valores[est[k]])
		var l := _label("Nivel %d de %d" % [est[k] + 1, m.valores.size()], 20, Hud.MAR, true); l.custom_minimum_size.x = 190; l.size_flags_horizontal = Control.SIZE_SHRINK_END; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; c.add_child(l)
func _ver_historia(q: VBoxContainer) -> void:
	var cap: int = paso().cap if not paso().is_empty() else Datos.CAPITULOS.size()
	q.add_child(_label("Notas de la canción: %d de 7" % est.monumentos.size(), 23, Hud.MAR, true))
	for i in Datos.CAPITULOS.size():
		var c := _tarjeta(q, i < cap)
		if i > cap: _dos(c, "Capítulo %d" % (i + 1), "Aún no lo sabes."); continue
		var v := _dos(c, "Capítulo %d. %s" % [i + 1, Datos.CAPITULOS[i]], Datos.RESUMEN_CAP[i] if i < cap else "")
		if i == cap:
			v.get_child(1).queue_free()
			for k in Datos.HISTORIA.size():
				var p: Dictionary = Datos.HISTORIA[k]
				if p.cap == i and k <= est.paso: v.add_child(_label(("✓  " if k < est.paso else "→  ") + p.txt, 20, Color("#1f7a55") if k < est.paso else Hud.TINTA, k == est.paso))
		for d in Datos.OCULTAS: if d.cap == i: _mision_secundaria(v, d)
	for m in Datos.MONUMENTOS: if est.monumentos.has(m.id): var c := _tarjeta(q, true); _dos(c, "%s, nota %s" % [m.nombre, m.nota], m.recuerdo)
	if not est.mensajes.is_empty():
		q.add_child(_label("Mensajes en botella: %d de %d" % [est.mensajes.size(), Datos.MENSAJES.size()], 23, Hud.MAR, true))
		for i in est.mensajes: q.add_child(_label(Datos.MENSAJES[i].txt, 19))

func _mision_secundaria(v: VBoxContainer, d: Dictionary) -> void: # dentro del capítulo donde aparece
	var st := _oculta(d.id); var n := int(st.paso)
	var c := PanelContainer.new(); c.name = "mision_" + d.id; c.add_theme_stylebox_override("panel", _estilo(Color("#d4f1ea") if n >= 3 else Color("#e2eff8") if n > 0 else Color("#eef3f2"), 14, 12)); v.add_child(c)
	var w := VBoxContainer.new(); w.add_theme_constant_override("separation", 4); c.add_child(w)
	var cab := HBoxContainer.new(); cab.add_theme_constant_override("separation", 10); w.add_child(cab)
	cab.add_child(_label("★ Misión secundaria: " + (("%s — %s" % [d.nombre, d.titulo]) if n > 0 else d.titulo), 21, Color("#0c559a"), true))
	var et := _label("Completada ✓" if n >= 3 else "Cap. %d/3" % n if n > 0 else "Sin descubrir", 18, Color("#1f7a55") if n >= 3 else Hud.MAR, true); et.autowrap_mode = TextServer.AUTOWRAP_OFF; et.size_flags_horizontal = Control.SIZE_SHRINK_END; cab.add_child(et)
	if n == 0:
		w.add_child(_label("Rumor: " + d.pista, 19, Color(Hud.TINTA, .85)))
		w.add_child(_label("Con el sonar, las zonas ocultas aparecen como un anillo en el mapa.", 17, Color(Hud.TINTA, .6))); return
	for k in mini(n, 3): w.add_child(_label(("✓  " if k < n - 1 or n >= 3 else "→  ") + d.pasos[k].t, 19, Color("#1f7a55") if k < n - 1 or n >= 3 else Hud.TINTA, k == n - 1 and n < 3))
	if n < 3:
		var pie := HBoxContainer.new(); pie.add_theme_constant_override("separation", 12); w.add_child(pie)
		pie.add_child(_label(_txt_oculta(d), 18, Color("#b9301f"), true))
		var b := _boton("Seguir", Hud.CORAL, Color("#b9301f"), Color.WHITE, 18); b.name = "ruta_" + d.id; b.custom_minimum_size = Vector2(130, 46); b.size_flags_horizontal = Control.SIZE_SHRINK_END
		var dest = _meta_oculta(d); if dest == null: dest = mundo.ocultas[d.id].p_int
		b.pressed.connect(_fijar_ruta.bind(dest, d.nombre, "oculta")); pie.add_child(b)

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

func _pista(d: Dictionary) -> String:
	if not d.has("si") or _cumple(d.si): return "Ya está ahí: acércate para descubrirla."
	match d.si[0]:
		"monumento": return "Volverá cuando despiertes a cierto guardián."
		"muro": return "Está encerrada tras una barrera de basura."
		"flota": return "No volverá mientras siga la flota."
	return "Volverá cuando limpies el %d %% de la zona." % d.si[1]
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
			v.add_child(_label("%s. %s" % [zona_txt, _pista(d)], 17, Color(Hud.TINTA, .8)))
			f.get_child(0).self_modulate = Color(0, .1, .15, .28)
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

func _mapa_rombo(im: Image, c: Vector2i, r: int, col: Color, borde := Color.TRANSPARENT) -> void:
	for dy in range(-r - 1, r + 2):
		for dx in range(-r - 1, r + 2):
			var m := absi(dx) + absi(dy)
			if m <= r: _mapa_mezcla(im, c.x + dx, c.y + dy, col)
			elif borde.a > 0 and m <= r + 1: _mapa_mezcla(im, c.x + dx, c.y + dy, borde)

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
	var p0 := Vector2(c) + f * 8.0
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
			_mapa_h[y * MAPA_N + x] = mundo.altura(p.x, p.y) if p.length() <= Datos.LIMITE + 2.0 else -999.0

func _fijar_ruta(p: Vector3, nombre: String, tipo: String, zona := "") -> void:
	ruta_fija = {"p": p, "nombre": nombre, "tipo": tipo}
	if zona != "": ruta_fija.zona = zona; ruta_fija.txt = nombre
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
				c = Color(g * 1.02, g, g * .62).lerp(c, .3 + .7 * mundo.vida[w.y * Mundo.MAPA + w.x])
			im.set_pixel(x, y, c)
	# Focos de basura restante (más brillantes y exactos con Sonar)
	var col_bas := Color("#66f6ff") if tiene_sonar else Color("#ffae33", .9)
	var secretas := Datos.ZONAS.filter(func(z): return z.has("oculta") and not est.zonas_ocultas.has(z.oculta)).map(func(z): return z.id)
	for bq in mundo.basura:
		if not bq.vivo or bq.zona in secretas: continue
		var bp := _mapa_px(Vector2(bq.p.x, bq.p.z))
		_mapa_mezcla(im, bp.x, bp.y, col_bas)
	# Línea de ruta activa
	var px_jug := _mapa_px(Vector2(pos.x, pos.z))
	if ruta_fija != null:
		var px_r := _mapa_px(Vector2(ruta_fija.p.x, ruta_fija.p.z))
		_mapa_linea(im, px_jug, px_r, Color("#ffe159"))
		_mapa_anillo(im, px_r, 6, Color("#ffe159"))
	for d in Datos.ZONAS: if not d.id in secretas: _mapa_anillo(im, _mapa_px(d.c), int(d.r / MAPA_R * MAPA_N * .5), Color(1, 1, 1, .16))
	_mapa_disco(im, _mapa_px(Vector2.ZERO), 3, Color.WHITE, Hud.TINTA)
	for b in mundo.boyas: if est.boyas.has(b.id): _mapa_disco(im, _mapa_px(b.d.p), 2, Color("#ff7a62"), Color.WHITE)
	for m in mundo.monumentos: if est.monumentos.has(m.id) or paso().get("que", "") == m.id: _mapa_disco(im, _mapa_px(m.d.p), 3, Color("#6dffb0") if est.monumentos.has(m.id) else Hud.SOL, Hud.TINTA)
	for m in mundo.muros: if m.vivo and (paso().get("que", "") == m.id): _mapa_disco(im, _mapa_px(Vector2(m.p.x, m.p.z)), 3, Hud.SOL, Hud.TINTA)
	if est.pato: _mapa_disco(im, _mapa_px(Datos.PATO), 2, Color("#ff8fe0"), Hud.TINTA)
	for d in Datos.OCULTAS: # rombo cian (en curso) u oro (completada); con sonar, un anillo donde hay algo escondido
		var zp := _mapa_px(d.p); var n := int(_oculta(d.id).paso)
		if n > 0: _mapa_anillo(im, zp, 6, Hud.SOL if n >= 3 else Hud.CIAN); _mapa_rombo(im, zp, 4, Hud.SOL if n >= 3 else Hud.CIAN, Hud.TINTA)
		elif tiene_sonar and _cap_actual() >= d.cap: _mapa_anillo(im, zp, 6, Color("#66f6ff", .8)); _mapa_disco(im, zp, 1, Color("#66f6ff", .9))
	for r in mundo.rescates: if not r.libre and rescate_visible(r) and (tiene_sonar or r.id == paso().get("que", "")): _mapa_disco(im, _mapa_px(Vector2(r.p.x, r.p.z)), 2, Hud.CORAL, Color.WHITE)
	if meta_p != null and ruta_fija == null: _mapa_anillo(im, _mapa_px(Vector2(meta_p.x, meta_p.z)), 6, Color("#ffe159"))
	# Flecha direccional del jugador
	_mapa_flecha_jugador(im, px_jug, cam_g)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 22); q.add_child(h)
	var map_wrap := PanelContainer.new(); map_wrap.add_theme_stylebox_override("panel", _estilo(Hud.TINTA, 22, 8)); map_wrap.size_flags_vertical = Control.SIZE_SHRINK_BEGIN; h.add_child(map_wrap)
	var t := TextureRect.new(); t.texture = ImageTexture.create_from_image(im); t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR; t.custom_minimum_size = Vector2(500, 500); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; map_wrap.add_child(t)
	var v := VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 9); h.add_child(v)
	v.add_child(_label("Mar %d %% limpio" % int(limpio() * 100), 28, Hud.TINTA, true))
	var aqui := estacion(); v.add_child(_label("Viajar" if not aqui.is_empty() else "Para viajar, acércate al barco, a un muelle o a una boya", 19, Hud.MAR, true))
	var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 8); g.add_theme_constant_override("v_separation", 7); v.add_child(g)
	for e in mundo.estaciones:
		if (e.id.begins_with("boya") and not est.boyas.has(e.id)) or (e.id == "palmar" and not est.islas.has(e.id)) or (e.id in ["isla", "faro"] and not est.salio_mar and e.id == "faro"): continue
		var b := _boton(e.nombre, Hud.MAR, Color("#0b5e6d"), Color.WHITE, 17); b.custom_minimum_size = Vector2(0, 42); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; b.disabled = aqui.is_empty() or aqui.id == e.id or (e.id == "faro" and est.paso <= idx("bruno1")); b.name = "viaje_" + e.id; b.pressed.connect(func(): _viajar_a(e.llegada)); g.add_child(b)
	v.add_child(_label("Zonas: toca una y te guío a lo que falta", 19, Hud.MAR, true)); var zg := GridContainer.new(); zg.columns = 2; zg.add_theme_constant_override("h_separation", 8); zg.add_theme_constant_override("v_separation", 5); v.add_child(zg)
	for z in mundo.progreso_zonas():
		if z.id in secretas: continue
		var b := _boton("%s  %d %%%s" % [z.nombre, z.pct, "" if z.pct >= 100 or z.pct < 60 else "  (%d)" % (z.total - z.limpio)], Color("#bfe9d3") if z.pct >= 100 else Color("#dcefeb"), Color.TRANSPARENT, Hud.TINTA, 16); b.alignment = HORIZONTAL_ALIGNMENT_LEFT; b.custom_minimum_size = Vector2(0, 38); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(func(): _fijar_ruta(mundo.suelo(z.c.x, z.c.y, 4.0), z.nombre, "zona", "" if z.pct >= 100 else z.id)); b.name = "zona_" + z.id; zg.add_child(b)
	var fila := HBoxContainer.new(); fila.add_theme_constant_override("separation", 8); v.add_child(fila)
	if ruta_fija != null: var b_off := _boton("Quitar ruta", Hud.SOL, Color("#c98a00"), Hud.TINTA, 18); b_off.pressed.connect(func(): ruta_fija = null; abrir("Mapa")); fila.add_child(b_off)
	var b := _boton("Empezar de cero", Color(Hud.TINTA, .08), Color.TRANSPARENT, Hud.TINTA, 18); b.name = "borrar"; fila.add_child(b)
	b.pressed.connect(func():
		if b.has_meta("ya"): est = nueva(); _escribir(); modo = "carga"; get_tree().reload_current_scene()
		else: b.set_meta("ya", true); b.text = "Toca otra vez para borrar")
