extends Node
# Recorrido automático integral: godot --path app -- --auto <carpeta>
var j; var D := ""; var fallos := 0

func foto(n: String) -> void:
	await RenderingServer.frame_post_draw
	var im := get_viewport().get_texture().get_image()
	im.save_png(D + "/" + n + ".png")

func ver(x: String, ok: bool, ex = "") -> void:
	print("PRUEBA ", "ok   " if ok else "FALLO ", x, " ", ex)
	fallos += 0 if ok else 1

func seg(s: float): return get_tree().create_timer(s).timeout

func ir(p: Vector3, g := 0.0, i := -.1) -> void:
	j.pos = p; j.vel = Vector3.ZERO; j.vel_y_tierra = 0.0
	j.cam_g = g; j.giro = g; j.cam_i = i; j.cam_p = Vector3(999, 0, 0)
	j._sincronizar_estado_mov(true); j._pos_ant = j.pos

func limpiar_ui() -> void:
	j.hud.t_aviso = 0
	j.ficha.visible = false

func dedo(n: int, p: Vector2, ab := true) -> void:
	var e := InputEventScreenTouch.new(); e.index = n; e.position = p; e.pressed = ab
	get_viewport().push_input(e, true)

func arrastra(n: int, p: Vector2, r: Vector2) -> void:
	var e := InputEventScreenDrag.new(); e.index = n; e.position = p; e.relative = r
	get_viewport().push_input(e, true)

func buscar_rescate(rid: String) -> Dictionary:
	for r in j.mundo.rescates:
		if r.id == rid: return r
	return {}

func apuntar_a(obj: Vector3, desde: Vector3) -> Array:
	var d := obj - desde
	var dh := maxf(0.01, Vector2(d.x, d.z).length())
	return [atan2(d.x, d.z), clampf(atan2(d.y, dh), -1.05, 0.92)]

func recolectar_hasta(meta_monedas: int, meta_basura := 0, solo_sin_herr := true, max_viajes := 16) -> int:
	var viajes := 0
	while (j.est.monedas < meta_monedas or j.est.basura.size() < meta_basura) and viajes < max_viajes:
		var tomo := false
		for q in j.mundo.basura:
			if j.est.carga >= j.val("bolsa") - 2: break
			if not q.vivo or q.va > 0: continue
			if solo_sin_herr and Datos.BASURA[q.tipo].get("herramienta", "") != "": continue
			if -q.p.y >= j.val("traje") - 1.5: continue
			if q.get("en_tierra", false): continue
			ir(q.p + Vector3(0, .55, 0)); await seg(.42); tomo = true
		ir(Vector3(0, -6, 3)); await seg(.15); viajes += 1
		if not tomo: break
	return viajes

func _ready() -> void:
	j = get_parent(); D = OS.get_cmdline_user_args()[1]
	j.est = j.nueva(); j._restaurar(); ir(Vector3(0, -10, 13), 0.0, -.1)

	# 1. Portada e inicio
	await seg(1.0); await foto("1_portada")
	j.empezar(); await seg(1.2); await foto("2_inicio")

	# 2. Verificación de mundo expandido: ~200+ basura en 12 tipos, alcance y 6 zonas
	var tipos_presentes := {}
	var lejos := []
	var sup_n := 0; var tierra_n := 0; var hoya_n := 0
	for q in j.mundo.basura:
		tipos_presentes[q.tipo] = tipos_presentes.get(q.tipo, 0) + 1
		var d: Dictionary = Datos.BASURA[q.tipo]
		var ay: float = j.mundo.altura(q.p.x, q.p.z)
		if q.get("en_superficie", false):
			sup_n += 1
			if q.p.y < -0.4 or q.p.y > 0.3 or ay > -0.5: lejos.append(["sup", q.id])
		elif q.get("en_tierra", false):
			tierra_n += 1
			if ay <= 0.0 or absf(q.p.y - ay) > 0.65: lejos.append(["tierra", q.id])
		elif d.has("flota"):
			if q.p.y < -46.0 or q.p.y > 0.0: lejos.append(["flota", q.id])
		else:
			if q.p.distance_to(Vector3(q.p.x, maxf(ay + .95, -46.0), q.p.z)) > 2.7: lejos.append(["suelo", q.id])
		if q.get("hoya", false): hoya_n += 1
	ver("basura expandida (>=200 piezas)", j.mundo.basura.size() >= 200, [j.mundo.basura.size(), "sup", sup_n, "tierra", tierra_n, "hoya", hoya_n])
	ver("los 12 tipos de basura presentes", tipos_presentes.size() == 12, [tipos_presentes.size(), tipos_presentes.keys()])
	ver("toda la basura es alcanzable", lejos.is_empty(), lejos)
	var zonas_ini: Array = j.mundo.progreso_zonas()
	var suma_zonas := 0
	for z in zonas_ini: suma_zonas += int(z.total)
	ver("progreso_zonas cubre 6 zonas y toda la basura", zonas_ini.size() == 6 and suma_zonas == j.mundo.basura.size(), [zonas_ini.size(), suma_zonas])

	# 3. Regresión: nadando de frente recoge las primeras
	dedo(0, Vector2(200, 500)); arrastra(0, Vector2(200, 420), Vector2(0, -80)); await seg(4.5); dedo(0, Vector2.ZERO, false)
	ver("nadando de frente recoge las primeras", j.est.basura.size() >= 3, j.est.basura); await foto("2b_primeras")

	# 4. Regresión audio: bucles exactos (mar, música, superficie/oleaje)
	ir(Vector3(0, -10, 13)); await seg(.3)
	for par in [[j.son.mar, "mar"], [j.son.musica, "música"], [j.son.oleaje, "oleaje"]]:
		var s: AudioStreamWAV = par[0].stream
		ver("el sonido se repite completo: " + par[1], absf(s.loop_end - s.get_length() * s.mix_rate) < 2, [s.loop_end, s.get_length()])
	j.son.musica.play(); await seg(3.4)
	ver("la música da la vuelta y sigue", j.son.musica.playing and j.son.musica.get_playback_position() < 2.64, j.son.musica.get_playback_position())
	j.son.musica.stop()

	# 5. Regresión multitouch: dos dedos nadar y mirar + botón acción + cerrar con 2o dedo
	var a: Vector3 = j.pos; var g: float = j.cam_g; var h: Vector2 = j.hud.size
	dedo(0, Vector2(200, 500)); arrastra(0, Vector2(200, 430), Vector2(0, -70))
	dedo(1, Vector2(h.x * .7, 300)); arrastra(1, Vector2(h.x * .7 - 60, 300), Vector2(-60, 0)); await seg(1.0)
	ver("dos dedos: nadar y mirar", j.pos.distance_to(a) > 2 and absf(j.cam_g - g) > .2, [snappedf(j.pos.distance_to(a), .1), snappedf(j.cam_g - g, .01)])
	await foto("3_nadando")
	dedo(1, Vector2.ZERO, false); await seg(.1)
	ir(Vector3(0, -8, 4)); await seg(.4); await foto("3b_canasta")
	ir(Vector3(3, -6, 3.5)); await seg(.15)
	var b_acc: Dictionary = j.hud.botones().filter(func(q): return q.id == "accion")[0]
	dedo(2, b_acc.r.get_center()); await get_tree().process_frame
	ver("botón de acción con la palanca sujeta", j.modo == "panel", j.modo); await seg(.3); await foto("4_mejoras")
	j.cerrar(); dedo(0, Vector2.ZERO, false); dedo(2, Vector2.ZERO, false)
	j.abrir("Criaturas"); await seg(.2); dedo(0, Vector2(300, 690))
	var cb: Button = j.panel.find_children("*", "Button", true, false).filter(func(q): return q.text == "Cerrar")[0]
	dedo(1, cb.get_global_rect().get_center()); await get_tree().process_frame
	dedo(1, cb.get_global_rect().get_center(), false); await get_tree().process_frame
	ver("cerrar ventana con el segundo dedo", j.modo == "juego", j.modo); j.cerrar(); dedo(0, Vector2(300, 690), false)

	# 6. Salir del mar #1: subir a la superficie (cielo brillante, mar desde arriba, barco e isla)
	ir(Vector3(16.0, -2.0, 6.0), -2.02, 0.05)
	j.hud.pres["sube"] = true; await seg(1.2); j.hud.pres.clear(); await seg(.5)
	ver("sale a la superficie sobre el agua", j.estado_mov == "superficie" and j.pos.y >= -0.25 and j.camara.position.y >= 0.0, [j.estado_mov, snappedf(j.pos.y, .02), snappedf(j.camara.position.y, .02)])
	ver("ambiente y audio cambian a superficie", j._en_sup_son and j.amb.fog_density < 0.005, [j._en_sup_son, j.amb.fog_density])
	j.cam_g = -2.02; j.cam_i = 0.04; limpiar_ui(); await seg(.45)
	await foto("s_superficie")

	# 7. Salir del mar #2: subir a la cubierta del barco
	ir(Vector3(3.8, 0.04, 1.4), -1.5, 0.0); await seg(.35)
	ver("acción Subir al barco en superficie", j.accion == "Subir al barco", j.accion)
	j._pulsa("accion"); await seg(.45)
	ver("sube a la cubierta del barco", j.estado_mov == "barco" and absf(j.pos.y - j.mundo.barco_cubierta_y()) < 0.25 and j.est.salio_mar, [j.estado_mov, snappedf(j.pos.y, .02), snappedf(j.mundo.barco_cubierta_y(), .02), j.est.salio_mar])
	ver("reto salir_mar completado", j.est.retos.has("salir_mar"), j.est.retos)
	j.pos = Vector3(0.25, j.mundo.barco_cubierta_y(), 2.05); j._pos_ant = j.pos
	j.cam_g = PI - 0.28; j.giro = 0.4; j.cam_i = -0.06; j.cam_p = Vector3(999, 0, 0); limpiar_ui(); await seg(.55)
	await foto("s_barco_cubierta")
	j.bajar_al_agua(); await seg(.35)
	ver("vuelve al agua desde el barco", j.estado_mov == "superficie", j.estado_mov)

	# 8. Salir del mar #3: caminar y saltar en Isla Coralina + recoger basura de playa + muelle
	var ip_ini := Vector3(Datos.ISLA.x - 1.2, j.mundo.altura(Datos.ISLA.x - 1.2, Datos.ISLA.y + 4.8) + 0.08, Datos.ISLA.y + 4.8)
	var dir_isl := (Vector2(j.mundo.isla_muelle_pos.x, j.mundo.isla_muelle_pos.z) - Vector2(ip_ini.x, ip_ini.z)).normalized()
	var g_isl := atan2(dir_isl.x, dir_isl.y)
	ir(ip_ini, g_isl, -0.04); await seg(.35)
	ver("camina en tierra firme sobre Isla Coralina", j.estado_mov == "tierra" and j.mundo.es_tierra(j.pos.x, j.pos.z), [j.estado_mov, snappedf(j.pos.y, .02)])
	dedo(0, Vector2(200, 500)); arrastra(0, Vector2(200, 430), Vector2(0, -70)); await seg(.55); dedo(0, Vector2.ZERO, false); await seg(.25)
	var anim_cam_ok: bool = j.anim.has_animation("caminar")
	ver("buzo tiene animación caminar", anim_cam_ok, j.anim.get_animation_list())
	# Encuadrar limpio: playa dorada, buzo en pie, palmeras, cangrejo y muelle con sombrilla al fondo
	var p_foto_isl := Vector3(Datos.ISLA.x - 4.8, j.mundo.altura(Datos.ISLA.x - 4.8, Datos.ISLA.y - 6.6) + 0.06, Datos.ISLA.y - 6.6)
	var ang_isl := apuntar_a(j.mundo.isla_muelle_pos + Vector3(0, 1.0, 0), p_foto_isl)
	ir(p_foto_isl, ang_isl[0], -0.04); await seg(.35); limpiar_ui(); await seg(.15); await foto("s_isla")
	# Salto en tierra
	var y_suelo: float = j.pos.y
	j.hud.pres["sube"] = true; await seg(.18); j.hud.pres.clear()
	ver("salta en Isla Coralina", j.pos.y > y_suelo + 0.35, [snappedf(y_suelo, .02), snappedf(j.pos.y, .02)])
	await seg(.75)
	# Basura de playa y estación del muelle
	var b_playa: Array = j.mundo.basura.filter(func(q): return q.get("en_tierra", false) and q.vivo)
	if not b_playa.is_empty():
		var bp0: Dictionary = b_playa[0]
		ir(bp0.p + Vector3(0.4, 0.2, 0.4), g_isl, -0.05); await seg(.55)
		ver("recoge basura en la playa", not bp0.vivo or bp0.va > 0, [bp0.id, bp0.tipo])
	ir(j.mundo.isla_muelle_pos + Vector3(0, 0.3, 0), g_isl, -0.05); await seg(.35)
	ver("muelle de la isla funciona como estación", j.en_muelle() and j.en_estacion(), [j.en_muelle(), j.accion])

	# 9. Recolectar >= 120 monedas Y >= 20 piezas (reto limpia_20) + vida incremental vs recalculada
	var viajes := await recolectar_hasta(135, 20, true, 16)
	ver("junta 120 monedas", j.est.monedas >= 120, ["viajes", viajes, "monedas", j.est.monedas])
	ver("reto limpia_20 completado", j.est.retos.has("limpia_20"), [j.est.basura.size(), j.est.retos])
	await seg(.5)
	var inc: PackedFloat32Array = j.mundo.meta_vida.duplicate()
	j.mundo.calcular_vida()
	var dif := 0.0; var medio := 0
	for i in inc.size():
		dif = maxf(dif, absf(inc[i] - j.mundo.meta_vida[i]))
		medio += int(inc[i] > .15 and inc[i] < .95)
	ver("el color sumado de a poco coincide con el recalculado", dif < .001 and medio > 50, [dif, "celdas a medias", medio])

	# 10. Rescate #1: tortuga atrapada (a mano) -> s_rescate_antes.png + verificación tool-gating en delfín
	var rt := buscar_rescate("rescate_tortuga")
	var rt_pos: Vector3 = j._rescate_pos(rt)
	var pos_rt := rt_pos + Vector3(3.6, 0.2, 3.0)
	var cam_rt := apuntar_a(rt_pos + Vector3(-0.7, 0.2, 0.0), pos_rt)
	ir(pos_rt, cam_rt[0], cam_rt[1]); await seg(.45); limpiar_ui(); await seg(.15)
	ver("tortuga atrapada visible con trampa y SOS", (not rt.libre) and rt.trampa.visible and rt.sos.visible and j.accion == "Liberar Tortuga joven", [rt.libre, rt.trampa.visible, rt.sos.visible, j.accion])
	await foto("s_rescate_antes")
	var mon_ant: int = j.est.monedas
	j._pulsa("accion"); await seg(.5)
	ver("libera tortuga sin herramienta y recibe premio", rt.libre and (not rt.trampa.visible) and (not rt.sos.visible) and j.est.rescates.has("rescate_tortuga") and j.est.monedas > mon_ant, [rt.libre, j.est.rescates, j.est.monedas - mon_ant])
	ver("reto primer_rescate completado", j.est.retos.has("primer_rescate"), j.est.retos)

	# Verificar que rescate_delfin pide cuchillo antes de comprarlo
	var rd := buscar_rescate("rescate_delfin")
	var rd_pos: Vector3 = j._rescate_pos(rd)
	ir(rd_pos + Vector3(-3.2, 0.4, -2.5), 0.8, -0.1); await seg(.35)
	ver("delfín atrapado bloqueado sin cuchillo", j.accion == "Falta: Cuchillo corta-redes", j.accion)
	j._pulsa("accion"); await seg(.25)
	ver("no libera delfín sin cuchillo", not rd.libre, rd.libre)

	# 11. Comprar traje + abrir tienda de Herramientas + comprar cuchillo y sonar -> s_herramientas.png
	ir(Vector3(0, -6, 3)); await seg(.25)
	var m0: int = j.est.monedas
	j.abrir("Mejoras"); await seg(.15)
	var bt: Button = j.panel.find_child("compra_traje", true, false); bt.pressed.emit(); await seg(.15)
	ver("compra el traje", j.est.traje == 1 and m0 - j.est.monedas == 120, [j.est.traje, m0 - j.est.monedas])
	j.cerrar()
	if j.est.monedas < 95: await recolectar_hasta(100, 0, true, 8)
	ir(Vector3(0, -6, 3)); await seg(.2)
	j.abrir("Herramientas"); await seg(.2)
	for hk in ["cuchillo", "sonar"]:
		var bh: Button = j.panel.find_child("compra_h_" + hk, true, false)
		if bh and not bh.disabled: bh.pressed.emit(); await seg(.18)
	ver("compra cuchillo y sonar en Herramientas", j.est.herramientas.has("cuchillo") and j.est.herramientas.has("sonar"), j.est.herramientas)
	await seg(.2); await foto("s_herramientas")
	j.cerrar()

	# 12. Rescate #2 con cuchillo: liberar delfín atrapado en superficie -> s_rescate_despues.png (y mantarraya!)
	rd_pos = j._rescate_pos(rd)
	var cam_rd := apuntar_a(rd_pos, rd_pos + Vector3(-3.8, 0.55, -3.2))
	ir(rd_pos + Vector3(-3.8, 0.55, -3.2), cam_rd[0], cam_rd[1]); await seg(.35)
	ver("acción liberar delfín con cuchillo", j.accion == "Liberar Delfín atrapado", j.accion)
	j._pulsa("accion"); await seg(.75)
	ver("libera delfín atrapado con cuchillo", rd.libre and not rd.trampa.visible and j.est.rescates.has("rescate_delfin"), [rd.libre, j.est.rescates])
	j.ficha.visible = false; await foto("s_rescate_despues")

	var rm := buscar_rescate("rescate_mantarraya")
	ir(j._rescate_pos(rm) + Vector3(3.2, 0.6, 2.8)); await seg(.35)
	j._pulsa("accion"); await seg(.35)
	ver("libera mantarraya con cuchillo", rm.libre and j.est.rescates.has("rescate_mantarraya"), j.est.rescates)

	# 13. Activar Sonar 3D -> s_sonar.png
	ir(Vector3(-22, -7.5, 10), -2.2, -0.06); limpiar_ui(); await seg(.35)
	var b_son: Array = j.hud.botones().filter(func(q): return q.id == "sonar")
	ver("botón Sonar visible en HUD", not b_son.is_empty(), b_son.size())
	j._pulsa("sonar"); await seg(.48); j.ficha.visible = false
	ver("sonar activo con pulso 3D", j.t_sonar > 10.0 and j.mundo.sonar_nodo.visible, [snappedf(j.t_sonar, .1), j.mundo.sonar_nodo.visible])
	await foto("s_sonar")

	# 14. Comprar resto de herramientas (pinzas, linterna, aspiradora) + probar rescate con pinzas
	if j.est.monedas < 260: await recolectar_hasta(265, 0, false, 10)
	ir(Vector3(0, -6, 3)); await seg(.2)
	j.abrir("Herramientas"); await seg(.15)
	for hk in ["pinzas", "linterna", "aspiradora"]:
		var bh: Button = j.panel.find_child("compra_h_" + hk, true, false)
		if bh and not bh.disabled: bh.pressed.emit(); await seg(.15)
	j.cerrar()
	ver("compra las 5 herramientas", j.est.herramientas.size() == 5, j.est.herramientas)
	ver("reto herramientas_3 completado", j.est.retos.has("herramientas_3"), j.est.retos)
	var rcab := buscar_rescate("rescate_caballito")
	ir(j._rescate_pos(rcab) + Vector3(2.8, 0.5, 2.8)); await seg(.35)
	j._pulsa("accion"); await seg(.35)
	ver("libera caballito con pinzas", rcab.libre and j.est.rescates.has("rescate_caballito"), j.est.rescates)

	# 15. Regresión Hoya Azul (con linterna abisal!) -> 5_hoya.png
	ir(Vector3(58, -24, 60), 0.0, -0.15); j.hud.pres["baja"] = true; await seg(3.0); j.hud.pres.clear()
	ver("baja a la hoya", j.pos.y < -30, snappedf(j.pos.y, .1)); limpiar_ui(); await seg(.15); await foto("5_hoya")

	# 16. Descubrir las 11 especies (bucle por tiempo real, independiente de FPS!) + ficha no se estira
	var alto := 0.0
	for cid in Datos.CRIATURAS.keys():
		if j.est.criaturas.has(cid): continue
		var candidatos: Array = j.mundo.criaturas.filter(func(c): return c.id == cid)
		if candidatos.is_empty(): continue
		var q: Dictionary = candidatos[0]
		var rng: float = float(Datos.CRIATURAS[cid].rango)
		var off := Vector3(-2.6, 0.6, -4.0)
		if cid == "ballena": off = Vector3(-7.0, 1.5, -8.5)
		elif cid == "gaviota": off = Vector3(0.0, -6.5, 5.0)
		elif cid == "cangrejo": off = Vector3(1.8, 1.2, 1.8)
		elif cid == "delfin": off = Vector3(-4.0, 0.4, -4.5)
		elif cid == "mantarraya": off = Vector3(-3.8, 0.8, -5.0)
		var t0 := Time.get_ticks_msec()
		while Time.get_ticks_msec() - t0 < 1500:
			var p: Vector3 = j.mundo.pos_criatura(q)
			var dest := p + off
			if cid == "gaviota": dest = Vector3(p.x + 3.0, maxf(0.1, j.mundo.altura(p.x + 3.0, p.z + 3.0) + 0.1), p.z + 3.0)
			elif cid == "cangrejo": dest = Vector3(p.x + 2.2, maxf(0.1, j.mundo.altura(p.x + 2.2, p.z + 2.2) + 0.1), p.z + 2.2)
			else: dest.y = maxf(dest.y, j.mundo.altura(dest.x, dest.z) + 1.1)
			if dest.distance_to(p) > rng * 0.8:
				dest = p + (dest - p).normalized() * (rng * 0.65)
			var ang := apuntar_a(p, dest)
			j.pos = dest; j.vel = Vector3.ZERO; j.cam_g = ang[0]; j.giro = ang[0]; j.cam_i = ang[1]
			j._sincronizar_estado_mov(true); j._pos_ant = j.pos
			await get_tree().process_frame
			if j.est.criaturas.has(cid): break
		await seg(.35)
		if j.ficha.visible: alto = maxf(alto, j.ficha.size.y)
	ver("la ficha de criatura no se estira", alto > 100 and alto < 260, alto)
	ver("descubre todas las 11 especies", j.est.criaturas.size() == 11, [j.est.criaturas.size(), j.est.criaturas])
	ver("reto fauna_8 completado", j.est.retos.has("fauna_8"), j.est.retos)

	# Capturas de fauna (clásica + nuevas: mantarraya y ballena)
	var fot := 6
	for k in ["tortuga", "payaso", "cirujano"]:
		var q: Dictionary = j.mundo.criaturas.filter(func(c): return c.id == k)[0]
		limpiar_ui()
		for i in 30:
			var p: Vector3 = j.mundo.pos_criatura(q)
			var dest := p + Vector3(-1.8, .4, -3.8)
			var ang := apuntar_a(p, dest)
			j.pos = dest; j.vel = Vector3.ZERO; j.cam_g = ang[0]; j.giro = ang[0]; j.cam_i = ang[1]
			await get_tree().process_frame
		await foto("%d_%s" % [fot, k]); fot += 1
	for nf in [["mantarraya", Vector3(-4.2, 1.0, -5.0)], ["ballena", Vector3(-9.5, 2.2, -10.5)]]:
		var q: Dictionary = j.mundo.criaturas.filter(func(c): return c.id == nf[0])[0]
		limpiar_ui()
		for i in 30:
			var p: Vector3 = j.mundo.pos_criatura(q)
			var dest: Vector3 = p + nf[1]
			var ang := apuntar_a(p, dest)
			j.pos = dest; j.vel = Vector3.ZERO; j.cam_g = ang[0]; j.giro = ang[0]; j.cam_i = ang[1]
			await get_tree().process_frame
		await foto("s_fauna_" + nf[0])

	# 17. Pestañas Criaturas (grid 3 cols), Retos y Mapa v2 interactivo (con SOS + focos de basura activos!)
	j.abrir("Criaturas"); await seg(.25)
	var grids: Array = j.panel.find_children("*", "GridContainer", true, false)
	var tex_ok := 0
	for tr in j.panel.find_children("*", "TextureRect", true, false):
		if tr.texture != null: tex_ok += 1
	ver("Criaturas usa grid de 3 columnas con 11 retratos", (not grids.is_empty()) and grids[0].columns == 3 and tex_ok == 11, [grids.size(), grids[0].columns if not grids.is_empty() else 0, tex_ok])
	await foto("s_criaturas_grid")

	j.abrir("Retos"); await seg(.25)
	ver("pestaña Retos muestra retos completados", j.est.retos.size() >= 5, j.est.retos)
	await foto("s_retos")

	j.abrir("Mapa"); await seg(.3)
	await foto("s_mapa_v2")
	var b_wp: Array = j.panel.find_children("*", "Button", true, false).filter(func(q): return q.text == "Ir a la Isla")
	ver("Mapa tiene botón de ruta interactiva", not b_wp.is_empty(), b_wp.size())
	if not b_wp.is_empty(): b_wp[0].pressed.emit(); await seg(.2)
	ver("ruta interactiva activa ruta_fija y cierra panel", j.ruta_fija != null and j.ruta_fija.nombre == "Isla Coralina" and j.modo == "juego", [j.ruta_fija, j.modo])
	j.ruta_fija = null

	# 18. Regresión Mural y Puzzle 2D
	ir(j.mundo.mural_pos + j.mundo.mural_frente * 2.4, atan2(-j.mundo.mural_frente.x, -j.mundo.mural_frente.z), 0); limpiar_ui(); await seg(.5)
	await foto("9_mural"); ver("acción del mural", j.accion == "Entrar al mural", j.accion)
	j._pulsa("accion"); await seg(.75); await foto("10_transicion")
	while j.modo != "puzzle": await seg(.05)
	await seg(.4); dedo(0, Vector2(500, 400)); arrastra(0, Vector2(560, 400), Vector2(60, 0)); await seg(.1); dedo(0, Vector2.ZERO, false); await seg(.3)
	ver("deslizar en el puzzle", j.puzzle.est.buzo.x == 2, j.puzzle.est.buzo); await foto("11_puzzle"); j.puzzle.cargar()
	for s in ["DDSDD", "AASSASSSASSSDDDAAAAAWWWWDWWDDDSSSAWWWAAASSSSSSDDD"]:
		for c in s:
			while not j.puzzle.quieto(): await get_tree().process_frame
			j.puzzle.mueve({"D": Vector2i.RIGHT, "A": Vector2i.LEFT, "W": Vector2i.UP, "S": Vector2i.DOWN}[c])
		await seg(1.7)
	while j.modo != "juego": await seg(.05)
	ver("mural resuelto", j.est.mural)

	# 19. Regresión Pato
	ir(j.mundo.pato_pos + Vector3(3.5, .3, 4), atan2(-3.5, -4), -.05); limpiar_ui(); await seg(.5)
	await foto("12_pato"); j._pulsa("accion"); ver("pato", j.est.pato)

	# 20. Guardado y carga completa (v2 + migración v1)
	j.guardar()
	var snap_b: int = j.est.basura.size()
	var snap_h: Array = j.est.herramientas.duplicate()
	var snap_r: Array = j.est.rescates.duplicate()
	var snap_rt: Array = j.est.retos.duplicate()
	var snap_c: Array = j.est.criaturas.duplicate()
	j.est = {}; j.cargar()
	ver("guardado v2 completo",
		j.est.v == 2 and j.est.basura.size() == snap_b and j.est.herramientas == snap_h and j.est.rescates == snap_r and j.est.retos == snap_rt and j.est.criaturas == snap_c and j.est.salio_mar and j.est.mural and j.est.pato and j.est.traje == 1,
		[j.est.v, j.est.basura.size(), j.est.herramientas.size(), j.est.rescates.size(), j.est.retos.size(), j.est.criaturas.size(), j.est.salio_mar])
	var fv1 := FileAccess.open(j.ARCHIVO, FileAccess.WRITE)
	fv1.store_string(JSON.stringify({"v": 1, "monedas": 77, "basura": [0, 1, 2], "traje": 1, "mural": true}))
	fv1.close()
	j.cargar()
	ver("migración guardado v1 a v2", j.est.v == 2 and j.est.monedas == 77 and j.est.basura.size() == 3 and j.est.herramientas is Array and j.est.rescates is Array and j.est.retos is Array and j.est.salio_mar == false, [j.est.v, j.est.monedas])

	# 21. Arrecife 100% vivo + pruebas de calidad baja y modo pixel
	for q in j.mundo.basura:
		q.vivo = false; q.nodo.visible = false
		if not j.est.basura.has(q.id): j.est.basura.append(q.id)
	j.mundo.calcular_vida(); limpiar_ui()
	ir(Vector3(4, -11.5, -4), 2.6, -.12); await seg(2.4); await foto("13_arrecife_vivo")
	j.get_viewport().scaling_3d_scale = .56; ir(Vector3(4, -11.5, -4), 2.6, -.12); await seg(.6); await foto("16_baja_calidad")
	j._pix(60); await seg(.1); await foto("17_baja_calidad_pixel"); j._pix(0); j.get_viewport().scaling_3d_scale = 1.0

	# 22. Métricas de rendimiento y limpieza
	var fps := Engine.get_frames_per_second()
	var tri := Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
	var dib := Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
	print("PRUEBA fps Mac ", fps, " tri ", tri, " dibujos ", dib)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(j.ARCHIVO))
	print("PRUEBA FIN fallos=", fallos)
	get_tree().quit(fallos)
