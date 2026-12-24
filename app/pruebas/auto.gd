extends Node
# Recorrido automático: godot --path app -- --auto <carpeta>
var j; var D := ""; var fallos := 0
func foto(n: String) -> void:
	await RenderingServer.frame_post_draw
	var im := get_viewport().get_texture().get_image(); im.save_png(D + "/" + n + ".png")
func ver(x: String, ok: bool, ex = "") -> void: print("PRUEBA ", "ok   " if ok else "FALLO ", x, " ", ex); fallos += 0 if ok else 1
func seg(s: float): return get_tree().create_timer(s).timeout
func ir(p: Vector3, g := 0.0, i := -.08) -> void: j.pos = p; j.vel = Vector3.ZERO; j.cam_g = g; j.giro = g; j.cam_i = i; j.cam_p = Vector3(999, 0, 0)
func dedo(n: int, p: Vector2, ab := true) -> void: var e := InputEventScreenTouch.new(); e.index = n; e.position = p; e.pressed = ab; get_viewport().push_input(e, true)
func arrastra(n: int, p: Vector2, r: Vector2) -> void: var e := InputEventScreenDrag.new(); e.index = n; e.position = p; e.relative = r; get_viewport().push_input(e, true)
func _ready() -> void:
	j = get_parent(); D = OS.get_cmdline_user_args()[1]; j.est = j.nueva(); j._restaurar(); j.pos = Vector3(0, -10, 13); j.cam_g = 0
	await seg(1.0); await foto("1_portada"); j.empezar(); await seg(1.2); await foto("2_inicio")
	dedo(0, Vector2(200, 500)); arrastra(0, Vector2(200, 420), Vector2(0, -80)); await seg(4.5); dedo(0, Vector2.ZERO, false); ver("nadando de frente recoge las primeras", j.est.basura.size() >= 3, j.est.basura); await foto("2b_primeras")
	ir(Vector3(0, -10, 13)); await seg(.3)
	for par in [[j.son.mar, "mar"], [j.son.musica, "música"]]: var s: AudioStreamWAV = par[0].stream; ver("el sonido se repite completo: " + par[1], absf(s.loop_end - s.get_length() * s.mix_rate) < 2, [s.loop_end, s.get_length()])
	j.son.musica.play(); await seg(3.4); ver("la música da la vuelta y sigue", j.son.musica.playing and j.son.musica.get_playback_position() < 2.64, j.son.musica.get_playback_position()); j.son.musica.stop()
	var a: Vector3 = j.pos; var g: float = j.cam_g; var h: Vector2 = j.hud.size
	dedo(0, Vector2(200, 500)); arrastra(0, Vector2(200, 430), Vector2(0, -70)); dedo(1, Vector2(h.x * .7, 300)); arrastra(1, Vector2(h.x * .7 - 60, 300), Vector2(-60, 0)); await seg(1.0)
	ver("dos dedos: nadar y mirar", j.pos.distance_to(a) > 2 and absf(j.cam_g - g) > .2, [snappedf(j.pos.distance_to(a), .1), snappedf(j.cam_g - g, .01)]); await foto("3_nadando")
	dedo(1, Vector2.ZERO, false); await seg(.1)
	ir(Vector3(0, -8, 4)); await seg(.4); await foto("3b_canasta"); ir(Vector3(3, -6, 3.5)); await seg(.15); var b: Dictionary = j.hud.botones().filter(func(q): return q.id == "accion")[0]; dedo(2, b.r.get_center()); await get_tree().process_frame
	ver("botón de acción con la palanca sujeta", j.modo == "panel"); await seg(.3); await foto("4_mejoras"); j.cerrar(); dedo(0, Vector2.ZERO, false); dedo(2, Vector2.ZERO, false)
	var lejos := []
	for q in j.mundo.basura: if q.p.distance_to(Vector3(q.p.x, maxf(j.mundo.altura(q.p.x, q.p.z) + .95, -46.0), q.p.z)) > 2.7 and not Datos.BASURA[q.tipo].has("flota"): lejos.append(q.id)
	ver("toda la basura es alcanzable", lejos.is_empty(), lejos)
	j.abrir("Criaturas"); await seg(.2); dedo(0, Vector2(300, 690)); var cb: Button = j.panel.find_children("*", "Button", true, false).filter(func(q): return q.text == "Cerrar")[0]
	dedo(1, cb.get_global_rect().get_center()); await get_tree().process_frame; dedo(1, cb.get_global_rect().get_center(), false); await get_tree().process_frame; ver("cerrar ventana con el segundo dedo", j.modo == "juego", j.modo); j.cerrar(); dedo(0, Vector2(300, 690), false)
	var viajes := 0
	while j.est.monedas < 120 and viajes < 12:
		for q in j.mundo.basura:
			if j.est.carga >= j.val("bolsa") - 2: break
			if q.vivo and q.id < 60: ir(q.p + Vector3(0, .8, 0)); await seg(.42)
		ir(Vector3(0, -6, 3)); await seg(.12); viajes += 1
	ver("junta 120 monedas", j.est.monedas >= 120, ["viajes", viajes, "monedas", j.est.monedas])
	await seg(.5); var inc: PackedFloat32Array = j.mundo.meta_vida.duplicate(); j.mundo.calcular_vida(); var dif := 0.0; var medio := 0
	for i in inc.size(): dif = maxf(dif, absf(inc[i] - j.mundo.meta_vida[i])); medio += int(inc[i] > .15 and inc[i] < .95)
	ver("el color sumado de a poco coincide con el recalculado", dif < .001 and medio > 50, [dif, "celdas a medias", medio])
	var m0: int = j.est.monedas; j.abrir("Mejoras"); await seg(.1); var bt: Button = j.panel.find_child("compra_traje", true, false); bt.pressed.emit(); await seg(.1)
	ver("compra el traje", j.est.traje == 1 and m0 - j.est.monedas == 120); j.cerrar()
	ir(Vector3(58, -24, 60)); j.hud.pres["baja"] = true; await seg(3.0); j.hud.pres.clear(); ver("baja a la hoya", j.pos.y < -30, snappedf(j.pos.y, .1)); await foto("5_hoya")
	var alto := 0.0
	for q in j.mundo.criaturas:
		if j.est.criaturas.has(q.id): continue
		for k in 60:
			var p: Vector3 = j.mundo.pos_criatura(q); j.pos = p + Vector3(-2.5, 1, -4.5); j.vel = Vector3.ZERO; j.cam_g = .5; j.cam_i = -.12; await get_tree().process_frame
		await seg(.9); alto = maxf(alto, j.ficha.size.y)
	ver("la ficha de criatura no se estira", alto > 100 and alto < 260, alto)
	var fot := 6
	for k in ["tortuga", "payaso", "cirujano"]:
		var q: Dictionary = j.mundo.criaturas.filter(func(c): return c.id == k)[0]; j.ficha.visible = k == "tortuga"
		for i in 45: var p: Vector3 = j.mundo.pos_criatura(q); j.pos = p + Vector3(-1.6, .4, -3.6); j.vel = Vector3.ZERO; j.cam_g = .45; j.cam_i = -.1; await get_tree().process_frame
		await foto("%d_%s" % [fot, k]); fot += 1
	ver("criaturas", j.est.criaturas.size() == 3, j.est.criaturas)
	ir(j.mundo.mural_pos + j.mundo.mural_frente * 2.4, atan2(-j.mundo.mural_frente.x, -j.mundo.mural_frente.z), 0); await seg(.5); await foto("9_mural"); ver("acción del mural", j.accion == "Entrar al mural", j.accion)
	j._pulsa("accion"); await seg(.75); await foto("10_transicion"); while j.modo != "puzzle": await seg(.05)
	await seg(.4); dedo(0, Vector2(500, 400)); arrastra(0, Vector2(560, 400), Vector2(60, 0)); await seg(.1); dedo(0, Vector2.ZERO, false); await seg(.3); ver("deslizar en el puzzle", j.puzzle.est.buzo.x == 2, j.puzzle.est.buzo); await foto("11_puzzle"); j.puzzle.cargar()
	for s in ["DDSDD", "AASSASSSASSSDDDAAAAAWWWWDWWDDDSSSAWWWAAASSSSSSDDD"]:
		for c in s:
			while not j.puzzle.quieto(): await get_tree().process_frame
			j.puzzle.mueve({"D": Vector2i.RIGHT, "A": Vector2i.LEFT, "W": Vector2i.UP, "S": Vector2i.DOWN}[c])
		await seg(1.7)
	while j.modo != "juego": await seg(.05)
	ver("mural resuelto", j.est.mural)
	ir(j.mundo.pato_pos + Vector3(3.5, .3, 4), atan2(-3.5, -4), -.05); await seg(.5); await foto("12_pato"); j._pulsa("accion"); ver("pato", j.est.pato)
	for q in j.mundo.basura: q.vivo = false; q.nodo.visible = false; if not j.est.basura.has(q.id): j.est.basura.append(q.id)
	j.mundo.calcular_vida(); j.hud.t_aviso = 0; ir(Vector3(4, -11.5, -4), 2.6, -.12); await seg(2.6); await foto("13_arrecife_vivo"); j.abrir("Mapa"); await seg(.3); await foto("14_mapa"); j.abrir("Criaturas"); await seg(.2); await foto("15_criaturas"); j.cerrar()
	j.get_viewport().scaling_3d_scale = .56; ir(Vector3(4, -11.5, -4), 2.6, -.12); await seg(.6); await foto("16_baja_calidad"); j._pix(60); await seg(.1); await foto("17_baja_calidad_pixel"); j._pix(0); j.get_viewport().scaling_3d_scale = 1.0
	j.guardar(); var n: int = j.est.basura.size(); j.est = {}; j.cargar(); ver("guardado", j.est.basura.size() == n and j.est.mural and j.est.traje == 1)
	var fps := Engine.get_frames_per_second(); print("PRUEBA fps Mac ", fps, " tri ", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), " dibujos ", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(j.ARCHIVO)); print("PRUEBA FIN fallos=", fallos); get_tree().quit(fallos)
