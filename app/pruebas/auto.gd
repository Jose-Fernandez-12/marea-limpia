extends Node
# Recorrido automático por secciones: godot --path app -- --auto <carpeta> --partida=x.json --seccion=vistas
var j; var D := ""; var fallos := 0; var sec := "vistas"
func foto(n: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(D + "/" + n + ".png")
func ver(x: String, ok: bool, ex = "") -> void:
	print("PRUEBA ", "ok   " if ok else "FALLO ", x, " ", ex); fallos += 0 if ok else 1
func seg(s: float): return get_tree().create_timer(s).timeout
func juego(s: float) -> void: # segundos de juego, no de reloj: no depende de qué tan ocupada esté la Mac
	var f: float = j.tiempo + s; while j.tiempo < f: await get_tree().process_frame
func ir(p: Vector3, g := 0.0, i := -.1) -> void:
	j.pos = p; j.vel = Vector3.ZERO; j.vel_y_tierra = 0.0; j.cam_g = g; j.giro = g; j.cam_i = i; j.cam_p = Vector3(999, 0, 0); j._sincronizar_estado_mov(true); j._pos_ant = j.pos
func limpiar_ui() -> void: j.hud.t_aviso = 0; j.hud.rotulo[2] = 0; j.ficha.visible = false
func dedo(n: int, p: Vector2, ab := true) -> void:
	var e := InputEventScreenTouch.new(); e.index = n; e.position = p; e.pressed = ab; get_viewport().push_input(e, true)
func arrastra(n: int, p: Vector2, r: Vector2) -> void:
	var e := InputEventScreenDrag.new(); e.index = n; e.position = p; e.relative = r; get_viewport().push_input(e, true)
func apuntar(obj: Vector3, desde: Vector3) -> Array:
	var d := obj - desde; return [atan2(d.x, d.z), clampf(atan2(d.y, maxf(.01, Vector2(d.x, d.z).length())), -1.05, .92)]
func mirar(obj: Vector3, off: Vector3) -> void:
	var p := obj + off; p.y = maxf(p.y, j.mundo.altura(p.x, p.z) + 1.2); var a := apuntar(obj, p); ir(p, a[0], a[1])
func saltar_charla() -> void:
	while j.modo == "charla": j._sig_linea(); await get_tree().process_frame
func entrar() -> void: # a jugar, sin prólogo
	j.est.prologo = true; j.empezar(); await seg(.4); await saltar_charla(); limpiar_ui()
func pulsa_ui(nom: String) -> bool:
	var b = j.panel.find_child(nom, true, false) if j.panel else null
	if b == null or b.disabled: return false
	b.pressed.emit(); return true
func _ready() -> void:
	j = get_parent(); D = OS.get_cmdline_user_args()[1]
	for a in OS.get_cmdline_user_args(): if a.begins_with("--seccion="): sec = a.get_slice("=", 1)
	j.est = j.nueva(); j._restaurar(); ir(Vector3(0, -10, 13)); await seg(.8)
	await call("s_" + sec)
	if not has_meta("conserva"): DirAccess.remove_absolute(ProjectSettings.globalize_path(j.ARCHIVO))
	print("PRUEBA FIN ", sec, " fallos=", fallos); get_tree().quit(fallos)

func _vista(n: String, obj: Vector3, off: Vector3, ui := false) -> void:
	mirar(obj, off); limpiar_ui(); await seg(.5); limpiar_ui(); if not ui: j.hud.visible = false
	j.set_process(true); await seg(.1); await foto(n); j.hud.visible = true
func _sin_buzo(n: String, obj: Vector3, off: Vector3) -> void: # cámara libre
	ir(obj + off); await seg(.25); j.set_process(false); j.hud.visible = false; j.cuerpo.visible = false; j.camara.position = obj + off; j.camara.look_at(obj); await seg(.1); await foto(n); j.hud.visible = true; j.cuerpo.visible = true; j.set_process(true)
func s_vistas() -> void:
	await foto("v00_portada"); await entrar(); ir(Vector3(0, -10, 13)); await seg(.5); await foto("v01_inicio")
	var w: Mundo = j.mundo
	for z in Datos.ZONAS:
		var c := w.suelo(z.c.x, z.c.y, 3.0) if not z.id in ["isla", "faro"] else Vector3(z.c.x, 3.0, z.c.y); await _vista("v1_" + z.id, c, Vector3(9, 5, 13) if not z.id in ["isla", "faro"] else Vector3(-17, .5, 20))
	for m in w.monumentos: await _sin_buzo("v2_" + m.id, m.p, m.frente * 7.5 + Vector3(0, .8, 0))
	for q in w.cuevas: var b := w.boca_de(q.id); await _sin_buzo("v3_boca_" + q.id, b[0] + Vector3(0, 2.5, 0), -b[1] * (24.0 if q.id == "luna" else 15.0) + Vector3(0, 4, 0)); await _sin_buzo("v3_dentro_" + q.id, q.o + Vector3(0, 2.5, 0), -b[1] * 9.0 + Vector3(0, 1.0, 0))
	for k in w.gente: w.gente[k].n.visible = true; await _vista("v4_" + k, w.pos_gente(k) + Vector3(0, 1.2, 0), w.gente[k].n.global_basis.z * 3.6)
	for q in w.flota: await _vista("v5_" + q.id, Vector3(q.d.p.x, -3, q.d.p.y), Vector3(-12, -5, 14))
	await _vista("v6_boya", w.boyas[0].p, Vector3(5, -1, 6)); await _vista("v6_pato", w.pato_pos, Vector3(5, 1, 6)); await _vista("v6_arcade", w.arcade_pos, Basis(Vector3.UP, -.8).z * 5.0)

func s_ui() -> void: # diálogos, tiendas, herramientas en la mano, retos y paneles
	j.est.prologo = false; j.empezar(); await seg(1.6); await foto("u01_prologo"); await saltar_charla(); await seg(1.2); await foto("u02_capitulo"); limpiar_ui()
	var w: Mundo = j.mundo; j.est.monedas = 900; var g: Node3D = w.gente.ines.n
	ir(g.position + g.basis.z * 2.6, g.rotation.y + PI, -.1); await seg(.4); await foto("u03_tienda_boton"); j._pulsa("accion"); await seg(.3); await foto("u04_tienda"); ver("Inés abre su tienda", j.modo == "panel" and j.pestana == "Tienda", j.pestana)
	j.cerrar(); j.charla([["ines", Datos.HISTORIA[2].dialogo[0][1] if Datos.HISTORIA[2].has("dialogo") else "Hola, Nilo."]]); await seg(1.4); await foto("u05_ines"); await saltar_charla()
	for k in Datos.HERRAMIENTAS: j.est.herramientas.append(k)
	for k in ["cepillo", "cuchillo", "pinzas", "aspiradora", "sonar", "linterna"]:
		mirar(w.suelo(6, 14, 1.5), Vector3(0, 1, -4)); limpiar_ui(); j.usar(k, j.pos + Vector3(sin(j.giro), -.2, cos(j.giro)) * 1.6, 1.4, func(): pass, Datos.HERRAMIENTAS[k].anim); await seg(.55); j.hud.visible = false; j.set_process(false)
		var f := Vector3(sin(j.giro), 0, cos(j.giro)); j.camara.position = j.pos + f * 2.6 + f.cross(Vector3.UP) * -2.0 + Vector3(0, .5, 0); j.camara.look_at(j.pos + f * .3); await foto("u06_" + k); j.set_process(true); j.hud.visible = true; await seg(1.2)
	for p in ["Equipo", "Historia", "Retos", "Criaturas", "Mapa"]: j.abrir(p); await seg(.25); await foto("u07_" + p); j.cerrar()
	for id in ["tortuga", "caballito", "pulpo", "arcade"]:
		var m: Dictionary = {"p": w.arcade_pos, "frente": Basis(Vector3.UP, -.8).z, "d": Datos.MAQUINITA, "id": "arcade"} if id == "arcade" else Datos.de(w.monumentos, id)
		ir(m.p + m.frente * 5.0, atan2(-m.frente.x, -m.frente.z)); await seg(.2); j._entrar_reto(m); while j.modo != "puzzle": await seg(.05)
		await seg(.6); await foto("u08_" + id); j._pulsa("salir"); while j.modo != "juego": await seg(.05)
func ocultas_hechas(paso := 3) -> void: # las zonas ocultas ya recorridas: sus diálogos no interrumpen otras pruebas
	for d in Datos.OCULTAS:
		j.est.ocultas[d.id] = {"paso": paso, "bitacora": true, "eco": paso >= 3}
		if not j.est.zonas_ocultas.has(d.id): j.est.zonas_ocultas.append(d.id)
		if paso >= 3 and not j.est.historias.has(d.id): j.est.historias.append(d.id)
func s_limpio() -> void: # el mar ya recuperado
	await entrar(); ocultas_hechas(); for q in j.mundo.basura: j.est.basura.append(q.id)
	for q in j.mundo.montones: j.est.montones.append(q.id)
	for q in Datos.MONUMENTOS: j.est.monumentos.append(q.id); j.est.tallados.append(q.id)
	for q in Datos.FLOTA: j.est.flota.append(q.id)
	for q in Datos.MUROS: j.est.muros.append(q.id)
	j._restaurar(); var w: Mundo = j.mundo; await seg(.3)
	for z in ["bahia", "jardin", "pradera", "bosque", "hoya", "fosa", "naufragio", "banco"]: var d: Dictionary = Datos.de(Datos.ZONAS, z); await _vista("l1_" + z, w.suelo(d.c.x, d.c.y, 3.0), Vector3(9, 5, 13))
	await _sin_buzo("l2_guardian", w.monumentos[0].p, w.monumentos[0].frente * 7.5 + Vector3(0, .8, 0))
	for id in ["ballena", "delfin", "tortuga", "manati", "martillo", "calamar", "loro", "leon", "morena", "langosta", "rape", "nautilo"]:
		var q: Dictionary = w.criaturas.filter(func(c): return c.id == id)[0]; ir(q.c + Vector3(0, 3, 0)); await seg(.3); var p: Vector3 = w.pos_criatura(q); var t: float = 1.3 * q.n.scale.x * (3.2 if id == "ballena" else 1.0); await _sin_buzo("l3_" + id, p, q.n.global_basis.z.normalized() * t * 2.2 + q.n.global_basis.x.normalized() * t * 2.2 + Vector3(0, t * .7, 0))

# ---------- Historia completa, desde cero y solo con lo que se gana jugando ----------
func acc(espera := "") -> void: # pulsa el botón de acción y deja que termine el uso de la herramienta
	for i in 40:
		if j.modo == "juego" and j.accion != "" and (espera == "" or j.accion.begins_with(espera)): break
		await get_tree().process_frame
	j._pulsa("accion"); await get_tree().process_frame
	while not j.uso.is_empty(): await get_tree().process_frame
	await saltar_charla()
func juntar(monedas: int, piezas := 0, zona := "", cuantas := 0) -> bool:
	var ini := Time.get_ticks_msec()
	while Time.get_ticks_msec() - ini < 60000:
		if j.est.monedas >= monedas and j.est.basura.size() >= piezas and (zona == "" or j.zona_limpio.get(zona, 0) >= cuantas): return true
		if (monedas > 0 and j.est.monedas + j.est.valor >= monedas and piezas == 0) or j.est.carga >= j.val("bolsa") - 2:
			ir(Vector3(0, -6, 3)); await espera_a(func(): return j.est.carga == 0 and j.volando.is_empty(), 3.0); await saltar_charla(); continue
		var m = null; var d := 1e9
		for q in j.mundo.basura:
			if q.va > 0 or not q.vivo or (zona != "" and q.zona != zona) or q.en_tierra or (q.cueva != "" and not j.est.muros.has(q.cueva)) or -q.p.y > j.val("traje") - 1.0 or j._falta(Datos.BASURA[q.tipo].get("herramienta", "")): continue
			var e: float = q.p.distance_squared_to(j.pos); if e < d: d = e; m = q
		if m == null: return false
		ir(m.p + Vector3(0, .5, 0)); await espera_a(func(): return m.va > 0, 1.0); await saltar_charla()
	return false
func espera_a(f: Callable, seg_max: float) -> bool:
	var t0 := Time.get_ticks_msec()
	while not f.call():
		if Time.get_ticks_msec() - t0 > seg_max * 1000: return false
		await get_tree().process_frame
	return true
func hondo_ok(p: Vector3) -> bool: return -p.y <= j.val("traje") + 1.0
func resuelve() -> bool: # juega el reto con sus propias reglas
	while j.modo != "puzzle": await get_tree().process_frame
	var z: Puzzle = j.puzzle
	while j.modo == "puzzle":
		while not z.quieto() and j.modo == "puzzle": await get_tree().process_frame
		if j.modo != "puzzle" or not z.activo: break
		if z.listo(): await get_tree().process_frame; continue
		if z.tipo == "tubos":
			for i in z.n.g.size(): while z.est.g[i] != z.n.sol[i].hex_to_int(): z.cursor = Vector2i(i % int(z.n.an), i / int(z.n.an)); z.gira(); if z.listo(): break
			if not z.listo(): return false
			continue
		var plan := _buscar(z)
		if plan.is_empty(): return false
		for d in plan:
			while not z.quieto(): await get_tree().process_frame
			z.mueve(d)
	while j.modo == "paso": await get_tree().process_frame
	await saltar_charla(); return true
func _buscar(z: Puzzle) -> Array:
	var cola := [[z.est, []]]; var vis := {}
	while cola.size():
		var q: Array = cola.pop_front()
		for d in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var s: Dictionary = Reglas.deslizar(z.n, q[0], d) if z.tipo == "corriente" else Reglas.mover(z.n, q[0], d)
			if s.is_empty(): continue
			var k := str(s.buzo) + (str(s.juntas) if s.has("juntas") else str(s.objs)); if vis.has(k): continue
			vis[k] = 1
			if (s.juntas.size() == z.n.notas.size()) if z.tipo == "corriente" else Reglas.resuelto(z.n, s): return q[1] + [d]
			cola.append([s, q[1] + [d]])
	return []
func hablar_con(k: String) -> void:
	var g: Node3D = j.mundo.gente[k].n; ir(g.global_position + (g.global_basis.z * 1.8 if k != "lia" else Vector3(.9, 0, 1.2)) + Vector3(0, .1, 0)); await seg(.15); await acc("Hablar")
func s_historia() -> void:
	Engine.time_scale = 3.0; j.est.prologo = true; j.empezar(); await saltar_charla(); var w: Mundo = j.mundo; var t0 := Time.get_ticks_msec(); var veces := {}; var caps := [0]
	while not j.paso().is_empty() and Time.get_ticks_msec() - t0 < 240000:
		var q: Dictionary = j.paso(); var id: String = q.id; veces[id] = veces.get(id, 0) + 1
		if veces[id] > 6: ver("paso " + id, false, "atorado: " + j.meta_txt); break
		if veces[id] == 1:
			await seg(.8) # deja ver el objetivo y a dónde apunta la marca
			ver("marca de " + id, j.idx(id) != j.est.paso or j.meta_p != null, j.meta_txt)
			if j.meta_p != null and not hondo_ok(j.meta_p): ver("la marca de %s está al alcance del traje" % id, false, [j.meta_p, j.val("traje")])
		match q.t:
			"basura": await juntar(0, q.n)
			"descarga": ir(Vector3(0, -6, 3)); await seg(1.0)
			"habla": await hablar_con(q.quien)
			"rescate":
				var r: Dictionary = {}
				for o in w.rescates: if o.id == q.que: r = o
				ver("%s al alcance" % q.que, hondo_ok(j._rescate_pos(r)), j._rescate_pos(r)); ir(j._rescate_pos(r) + Vector3(2.0, .5, 2.0)); await seg(.2); await acc("Liberar")
			"monumento":
				var m: Dictionary = Datos.de(w.monumentos, q.que); ver("guardián %s al alcance" % q.que, hondo_ok(m.p), m.p); ir(w.saca_de_roca(m.p + m.frente * 4.0, .95)); await seg(.2); await acc("" )
				ver("reto de %s se resuelve" % q.que, await resuelve())
			"herramienta": var h: Dictionary = Datos.HERRAMIENTAS[q.que]; ver("monedas para %s" % q.que, await juntar(h.costo), j.est.monedas); await _comprar(h.donde, "compra_h_" + q.que)
			"mejora": var c: int = Datos.MEJORAS[q.que].costos[j.est[q.que]]; ver("monedas para %s" % q.que, await juntar(c), j.est.monedas); await _comprar(Datos.MEJORAS[q.que].donde, "compra_" + q.que)
			"muro":
				var m: Dictionary = Datos.de(w.muros, q.que); var b := w.boca_de(m.d.cueva); ver("%s al alcance" % q.que, hondo_ok(m.p), m.p)
				while m.vivo: ir(m.p - b[1] * (m.r + 1.2)); await seg(.15); await acc("Romper"); if j._falta(m.d.herramienta): break
			"flota":
				for b in w.flota:
					for k in b.pts.values():
						if k.hecho: continue
						for intento in 6:
							if k.hecho: break
							await espera_a(func(): return Vector2(k.p.x, k.p.z).distance_to(b.lp) > 7.0, 6.0); ir(k.p + Vector3(.8, -.4, .8)); await seg(.1); await acc(Datos.SABOTAJES[k.id].nombre)
			"zona": ver("limpia la zona " + q.que, await juntar(0, 0, q.que, q.n), j.zona_limpio.get(q.que, 0))
			"objeto": ir(w.bitacora.p + Vector3(2.0, 1.2, 2.0)); await seg(.2); await acc("Tomar")
		await seg(.9); await saltar_charla(); await seg(.2); await saltar_charla()
		if j.idx(id) != j.est.paso: print("PASO ", id, " ", (Time.get_ticks_msec() - t0) / 1000, " s, monedas ", j.est.monedas, " piezas ", j.est.basura.size())
	Engine.time_scale = 1.0
	ver("la historia termina desde una partida nueva", j.est.final and j.est.monumentos.size() == 7 and j.est.flota.size() == 3 and j.est.muros.size() == 3, [j.est.paso, Datos.HISTORIA.size()]); limpiar_ui()
	ver("Luna vuelve a la bahía", w.criaturas.filter(func(c): return c.id == "ballena" and c.aqui).size() == 2)
	await espera_a(func(): return j.modo == "juego", 4.0); await seg(4.0); ver("el final se ve en la bahía", Vector2(j.pos.x, j.pos.z).length() < 25.0, j.pos); await foto("w_final"); await seg(8.0); await foto("w_epilogo"); var e: Dictionary = j.est.duplicate(true); j.modo = "juego"; j.guardar(); j.cargar(); ver("guardar y cargar conserva todo", j.est.final and j.est.basura.size() == e.basura.size() and j.est.herramientas == e.herramientas and j.est.paso == e.paso and j.est.retos == e.retos, j.est.retos)
func _comprar(donde: String, boton: String) -> void:
	var g: Node3D = j.mundo.gente[Datos.TIENDAS[donde].quien].n; ir(g.position + g.basis.z * 1.8 + Vector3(0, .1, 0)); await seg(.2); await acc(Datos.TIENDAS[donde].nombre); await get_tree().process_frame; pulsa_ui(boton); await get_tree().process_frame; j.cerrar()

func s_mecanica() -> void:
	var w: Mundo = j.mundo; await entrar(); ir(Vector3(0, -10, 13))
	# Mundo: que todo esté al alcance y en su lugar
	var tipos := {}; var mal := []; var ids := {}
	for q in w.basura:
		tipos[q.tipo] = 1; ids[q.id] = 1; var ay := w.altura(q.p.x, q.p.z)
		if -q.p.y > 86 or q.p.y < ay - .1 or w.en_roca(q.p, .2) or Vector2(q.p.x, q.p.z).length() > Datos.LIMITE: mal.append([q.id, q.p])
	ver("basura abundante y con id único", w.basura.size() > 550 and ids.size() == w.basura.size(), [w.basura.size(), w.montones.size()]); ver("los %d tipos de basura aparecen" % Datos.BASURA.size(), tipos.size() == Datos.BASURA.size() and Datos.BASURA.size() == 20, tipos.size()); ver("toda la basura está al alcance", mal.is_empty(), mal.slice(0, 6))
	var pz := w.progreso_zonas(); ver("cada zona tiene su basura completa", pz.all(func(z): var d: Dictionary = Datos.de(Datos.ZONAS, z.id); return z.total == d.basura[0] + d.basura[1] + d.basura[2] + d.montones + d.get("extra", 0)), pz.map(func(z): return z.total))
	for m in w.monumentos: var p: Vector3 = m.p + m.frente * 4.0; ver("se puede llegar al guardián " + m.id, w.saca_de_roca(p, .95).distance_to(p) < .6 and p.y > w.altura(p.x, p.z), p)
	for m in w.mensajes: ver("mensaje %d a la vista" % m.i, not w.en_roca(m.p, .6) and m.p.length() < Datos.LIMITE, m.p) if w.en_roca(m.p, .6) else null
	# Nadar con el dedo
	dedo(0, Vector2(200, 500)); arrastra(0, Vector2(200, 420), Vector2(0, -80)); await juego(4.5); dedo(0, Vector2.ZERO, false); ver("nadando de frente recoge las primeras", j.est.basura.size() >= 3, j.est.basura)
	ir(Vector3(0, -10, 13)); await seg(.2); var a: Vector3 = j.pos; var g: float = j.cam_g; var h: Vector2 = j.hud.size
	dedo(0, Vector2(200, 500)); arrastra(0, Vector2(200, 430), Vector2(0, -70)); dedo(1, Vector2(h.x * .7, 300)); arrastra(1, Vector2(h.x * .7 - 60, 300), Vector2(-60, 0)); await juego(1.0)
	ver("dos dedos: nadar y mirar", j.pos.distance_to(a) > 2 and absf(j.cam_g - g) > .2, [j.pos.distance_to(a), j.cam_g - g]); dedo(0, Vector2.ZERO, false); dedo(1, Vector2.ZERO, false)
	# El barco descarga pero no vende
	ir(Vector3(0, -6, 3)); await seg(.8); await saltar_charla(); ver("el barco descarga", j.est.carga == 0 and j.est.descargas >= 1, j.est.carga); ver("en el barco no hay tienda", not j.accion.contains("Taller") and not j.accion.contains("Equipo"), j.accion); j.est.monedas = 999; j.comprar("traje"); j.comprar_herramienta("sonar"); ver("lejos de la isla no se puede comprar", j.est.traje == 0 and j.est.herramientas.is_empty(), j.est.herramientas); j.est.monedas = 0
	# Superficie, barco, tierra
	j.est.paso = j.idx("coco") # un paso sin diálogo, para que la historia no interrumpa
	ir(Vector3(16, -2, 6), -2.0, .05); j.hud.pres["sube"] = true; await seg(1.2); j.hud.pres.clear(); await seg(.3); ver("sale a la superficie", j.estado_mov == "superficie", j.estado_mov)
	ir(Vector3(3.8, .04, 1.4), -1.5, 0); await seg(.35); ver("puede subir al barco", j.accion == "Subir al barco", j.accion); j._pulsa("accion"); await seg(.4); ver("está en cubierta", j.estado_mov == "barco" and j.est.retos.has("salir_mar"), j.estado_mov); j.bajar_al_agua(); await seg(.3)
	for isla in [Datos.ISLA, Datos.FARO]: # llega nadando a la playa y camina hasta la tienda
		var d: Vector2 = (Vector2.ZERO - isla).normalized().rotated(.7); var p: Vector2 = isla + d * 27.0; ir(Vector3(p.x, 0, p.y), atan2(-d.x, -d.y), 0); await seg(.2); dedo(0, Vector2(200, 500)); arrastra(0, Vector2(200, 420), Vector2(0, -80)); await juego(3.2); dedo(0, Vector2.ZERO, false); ver("sale caminando a la isla", j.estado_mov == "tierra", [j.estado_mov, j.pos])
	# Barreras: cierran de verdad, y abren
	j.est.traje = 3; j.est.aletas = 1; j.est.herramientas = ["cuchillo", "pinzas"]; ocultas_hechas(1) # la Cueva de Cristal ya descubierta: su diálogo no frena la prueba
	for m in w.muros:
		var b := w.boca_de(m.d.cueva); var fuera: Vector3 = m.p - b[1] * (m.r + 5.0); var cv: Vector3 = Datos.de(w.cuevas, m.d.cueva).o
		for abierto in [false, true]:
			if abierto: ir(m.p - b[1] * (m.r + 1.2)); await seg(.15); for i in 3: await acc("Romper")
			ir(fuera, atan2(b[1].x, b[1].z), 0); await seg(.1); dedo(0, Vector2(200, 500)); arrastra(0, Vector2(200, 400), Vector2(0, -100)); await juego(2.6); dedo(0, Vector2.ZERO, false)
			var dentro: float = (j.pos - m.p).dot(b[1]); ver("%s %s" % [m.id, "abierta deja pasar" if abierto else "cerrada no deja pasar"], (dentro > 2.0) == abierto and not w.en_roca(j.pos, .3), [dentro, m.vivo])
			if abierto: await foto("m_" + m.id)
	# Reflectores: te ven y te sacan, pero lo hecho se conserva
	j.est.paso = j.idx("flota"); var q: Dictionary = w.flota[0]; ir(Vector3(q.pts.red.p.x + .8, q.pts.red.p.y - .3, q.pts.red.p.z + .8)); await espera_a(func(): return Vector2(q.pts.red.p.x, q.pts.red.p.z).distance_to(q.lp) > 7, 8.0); ir(q.pts.red.p + Vector3(.8, -.3, .8)); await seg(.1); await acc("Cortar"); ver("corta la red del barco", q.pts.red.hecho and j.est.sabotajes.size() == 1, j.est.sabotajes)
	var t0 := Time.get_ticks_msec(); var visto := false
	while Time.get_ticks_msec() - t0 < 5000 and not visto:
		j.pos = Vector3(q.lp.x, -12, q.lp.y)
		if j.alerta > .5 and not has_meta("f"): set_meta("f", 1); await foto("m_alerta")
		else: await get_tree().process_frame
		visto = j.modo == "paso"
	await espera_a(func(): return j.modo == "juego", 3.0); ver("el reflector te descubre y te aleja", visto and Vector2(j.pos.x, j.pos.z).distance_to(q.d.p) > 20 and j.est.sabotajes.size() == 1, [visto, j.pos])
	# Viajes, montones, mensajes, guiños, sonar
	ir(w.boyas[0].p + Vector3(2, -1, 2)); await seg(.4); ver("descubre la boya", j.est.boyas.has("boya_bosque"), j.est.boyas); j.abrir("Mapa"); await seg(.1); ver("viaja desde la boya al barco", pulsa_ui("viaje_barco")); await seg(.9); ver("llegó", Vector2(j.pos.x, j.pos.z).length() < 9, j.pos)
	var mo: Dictionary = w.montones[0]; ir(mo.p + Vector3(1.6, .8, 1.2)); await seg(.2); for i in 3: await acc("Remover")
	ver("deshace un montón en tres golpes", not mo.vivo and j.est.montones.size() == 1, mo.golpes); ir(w.mensajes[0].p + Vector3(1.5, .5, 1)); await seg(.2); await acc("Leer"); ver("lee un mensaje", j.est.mensajes == [0], j.est.mensajes); ir(w.pato_pos + Vector3(3.5, .3, 3)); await seg(.2); await acc("Saludar"); ver("saluda al pato", j.est.pato)
	j.est.monedas = maxi(j.est.monedas, 5); ir(w.arcade_pos + Basis(Vector3.UP, -.8).z * 2.6); await seg(.2); await acc("Echar"); ver("gana en la maquinita", await resuelve() and j.est.arcade, j.est.arcade)
	# La vida sumada de a poco es igual a la recalculada
	var inc: PackedFloat32Array = w.peso_limpio.duplicate(); w.calcular_vida(); var dif := 0.0; for i in inc.size(): dif = maxf(dif, absf(inc[i] - w.peso_limpio[i]))
	ver("el color sumado coincide con el recalculado", dif < .001, dif); var vm := Array(w.meta_vida).max() as float; ver("limpiar da color", vm > .3, vm)
	# Botón atrás de Android y partidas viejas
	j._notification(NOTIFICATION_WM_GO_BACK_REQUEST); ver("atrás abre la bitácora", j.modo == "panel"); await seg(.4); j._notification(NOTIFICATION_WM_GO_BACK_REQUEST); ver("atrás la cierra", j.modo == "juego", j.modo)
	for v in [{"v": 1, "monedas": 77, "basura": [0, 1, 2], "traje": 1, "mural": true}, {"v": 2, "monedas": 50, "valor": 7, "basura": [1, 2], "traje": 2, "bolsa": 1, "herramientas": ["cuchillo", "sonar"], "rescates": ["rescate_tortuga", "rescate_medusa"], "criaturas": ["payaso", "tortuga"], "retos": ["limpia_20", "inventado"], "mural": true, "pato": true, "salio_mar": true, "pos": [90, -10, 80, 0]}, {"v": 3, "monedas": 40, "basura": [3, 4], "traje": 1, "herramientas": ["cuchillo"], "rescates": ["rescate_guardian", "rescate_delfin"], "criaturas": ["payaso"], "retos": [], "zonas_ocultas": ["cueva_cristal"], "historia": {"cueva_cristal": {"paso": 2, "bitacora": true, "eco": false}}, "genero": "mujer", "herramienta_activa": "cuchillo", "salio_mar": true, "mural": false, "pos": [-78, -9, -66, 0]}]:
		var f := FileAccess.open(j.ARCHIVO, FileAccess.WRITE); f.store_string(JSON.stringify(v)); f.close(); j.cargar(); ver("migra una partida v%d" % v.v, j.est.v == 4 and j.est.monedas == v.monedas + v.get("valor", 0) and j.est.traje == v.traje and j.est.monumentos == (["tortuga"] if v.mural else []) and j.est.basura.is_empty() and j.est.herramientas == v.get("herramientas", []) and j.est.genero == v.get("genero", "hombre"), [j.est.genero, j.est.monedas, j.est.rescates, j.est.retos, j.est.herramientas]); j._restaurar()
	for s in Datos.MONUMENTOS + [Datos.MAQUINITA]: for k in s.salas.size(): ver("sala %s %d con pista" % [s.id, k], s.salas[k].pista != "") if s.salas[k].pista == "" else null
func s_criaturas() -> void: # las 23 especies vuelven, se pueden ver y se descubren
	await entrar(); ocultas_hechas(); var w: Mundo = j.mundo
	for q in w.basura: j.est.basura.append(q.id)
	for q in w.montones: j.est.montones.append(q.id)
	for q in Datos.MONUMENTOS: j.est.monumentos.append(q.id)
	for q in Datos.FLOTA: j.est.flota.append(q.id)
	for q in Datos.MUROS: j.est.muros.append(q.id)
	j.est.traje = 3; j.est.paso = Datos.HISTORIA.size(); j._restaurar(); await seg(.3)
	for id in Datos.CRIATURAS:
		var q: Dictionary = w.criaturas.filter(func(c): return c.id == id)[0]; var rng: float = Datos.CRIATURAS[id].rango; var t0 := Time.get_ticks_msec(); var foto_ya := false
		while Time.get_ticks_msec() - t0 < 1800 and not j.est.criaturas.has(id):
			var p: Vector3 = w.pos_criatura(q); var lado: Vector3 = (q.n.global_basis.z.normalized() * .8 + q.n.global_basis.x.normalized()) if q.n else Vector3(1, 0, 1); var o := p + lado.normalized() * rng * .55 + Vector3(0, 1.0, 0)
			o.y = maxf(o.y, w.altura(o.x, o.z) + 1.2) if id != "gaviota" and id != "cangrejo" else maxf(.1, w.altura(o.x, o.z) + .1); var an := apuntar(p, o); j.pos = o; j.vel = Vector3.ZERO; j.cam_g = an[0]; j.giro = an[0]; j.cam_i = an[1]; j._sincronizar_estado_mov(true); j._pos_ant = o; await get_tree().process_frame
		ver("descubre " + id, j.est.criaturas.has(id), w.pos_criatura(q)); if j.ficha.visible: ver("ficha de %s sin estirarse" % id, j.ficha.size.y > 100 and j.ficha.size.y < 280, j.ficha.size.y) if j.ficha.size.y >= 280 else null
		var p2: Vector3 = w.pos_criatura(q); var n: Vector3 = Vector3(1, .4, 1); var t: float = 3.0
		if q.n: var aa: AABB = q.n.get_aabb() if q.n is MeshInstance3D else AABB(Vector3.ONE * -.8, Vector3.ONE * 1.6); t = maxf(1.6, aa.size.length() * q.n.scale.x * .95); n = q.n.global_basis.z.normalized() + q.n.global_basis.x.normalized() * .8 + Vector3(0, .35, 0)
		limpiar_ui(); await _sin_buzo("c_" + id, p2, n.normalized() * t); limpiar_ui()
	ver("23 especies", j.est.criaturas.size() == 23, j.est.criaturas.size())
func s_fps() -> void: # rendimiento: sin tope de cuadros, en los lugares más cargados
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); await entrar(); j.est.monedas = 0
	for z in ["bahia", "jardin", "bosque", "banco", "fosa", "isla"]:
		var d: Dictionary = Datos.de(Datos.ZONAS, z); mirar(j.mundo.suelo(d.c.x, d.c.y, 3.0) if z != "isla" else Vector3(d.c.x, 3, d.c.y), Vector3(9, 5, 13) if z != "isla" else Vector3(-17, .5, 20)); await seg(.6); var f0 := Engine.get_frames_drawn(); var t0 := Time.get_ticks_usec(); await seg(2.0)
		print("PRUEBA fps ", z, " ", roundi((Engine.get_frames_drawn() - f0) * 1e6 / (Time.get_ticks_usec() - t0)), " tri ", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), " dibujos ", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), " proceso ms ", snappedf(Performance.get_monitor(Performance.TIME_PROCESS) * 1000, .1))

func s_mirada() -> void: # fotos rápidas de lo último que cambió
	await entrar(); var w: Mundo = j.mundo
	for id in ["tortuga", "cangrejo", "delfin"]: var m: Dictionary = Datos.de(w.monumentos, id); await _sin_buzo("x_" + id, m.p, m.frente * 7.5 + Vector3(0, .8, 0))
	ir(Vector3(0, -8, 6)); j.abrir("Mapa"); await seg(.3); await foto("x_mapa"); j.cerrar()
	var ar := {"p": w.arcade_pos, "frente": Basis(Vector3.UP, -.8).z, "d": Datos.MAQUINITA, "id": "arcade"}; ir(ar.p + ar.frente * 4.0); await seg(.2); j._entrar_reto(ar); while j.modo != "puzzle": await seg(.05)
	await seg(.6); await foto("x_arcade"); j._pulsa("salir"); while j.modo != "juego": await seg(.05)
	var c: Dictionary = j._pantalla_carga(); c.barra.value = 62; await seg(.3); await foto("x_carga")
func s_perfil() -> void: # cuánto tarda cada parte del código por cuadro, en milisegundos
	await entrar(); var w: Mundo = j.mundo
	for z in ["jardin", "banco", "isla"]:
		var d: Dictionary = Datos.de(Datos.ZONAS, z); mirar(w.suelo(d.c.x, d.c.y, 3.0) if z != "isla" else Vector3(d.c.x, 3, d.c.y), Vector3(9, 5, 13) if z != "isla" else Vector3(-17, .5, 20)); await seg(.5); var r := {}
		for p in [["mundo", func(): w.actualizar(.016, j.camara.position)], ["cerca", func(): j._cerca()], ["acciones", func(): j._acciones()], ["recoger", func(): j._recoger(.001)], ["descubrir", func(): j._descubrir(.0001)], ["objetivo", func(): j.t_meta = 1.0; j._objetivo(.0)], ["objetivo_lleno", func(): j.t_meta = -1.0; j._objetivo(.0)], ["nadar", func(): j._nadar(.0001)], ["camara", func(): j._camara(.0001)], ["ambiente", func(): j._ambiente(.001)], ["botones", func(): j.hud.botones()], ["postura", func(): j._postura(.0001)]]:
			var t0 := Time.get_ticks_usec(); for i in 60: p[1].call()
			r[p[0]] = snappedf((Time.get_ticks_usec() - t0) / 60000.0, .001)
		print("PRUEBA perfil ", z, " ", r)

# ---------- v0.4: buzo moderno, herramientas, basura nueva y zonas ocultas ----------
func s_retratos() -> void: # retratos de Nilo para los diálogos, con el buzo moderno (fondo transparente)
	for g in ["hombre", "mujer"]:
		var sv := SubViewport.new(); sv.size = Vector2i(640, 480); sv.transparent_bg = true; sv.own_world_3d = true; sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(sv)
		var b: Node3D = j.mundo.personaje("buzo_" + g); b.position = Vector3(0, 40, 0); sv.add_child(b); b.find_children("*", "AnimationPlayer", true, false)[0].play("flotar")
		var l := DirectionalLight3D.new(); l.rotation = Vector3(-.5, .6, 0); l.light_energy = .75; sv.add_child(l)
		var e := WorldEnvironment.new(); e.environment = Environment.new(); e.environment.background_mode = Environment.BG_CLEAR_COLOR; e.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.environment.ambient_light_color = Color("#dff6ff"); e.environment.ambient_light_energy = .45; sv.add_child(e)
		var c := Camera3D.new(); c.fov = 30; sv.add_child(c); var cab := Vector3(0, 40 + (1.5 if g == "mujer" else 1.56), 0); c.position = cab + Vector3(.5, .1, 1.4); c.look_at(cab + Vector3(0, -.02, 0)); c.current = true
		for i in 8: await RenderingServer.frame_post_draw
		var im := sv.get_texture().get_image(); im.resize(320, 240, Image.INTERPOLATE_LANCZOS)
		var ruta := ProjectSettings.globalize_path("res://texturas/foto_buzo_%s.png" % g); im.save_png(ruta); ver("retrato " + g, FileAccess.file_exists(ruta)); im.save_png(D + "/retrato_%s.png" % g); sv.queue_free()
func _retrato_buzo(n: String, de_lado := false) -> void: # cámara cerca del buzo, sin HUD
	j.hud.visible = false; j.set_process(false); var f := Vector3(sin(j.giro), 0, cos(j.giro)); var lado := f.cross(Vector3.UP)
	var alto := 1.0 if j.estado_mov in ["tierra", "barco"] else .1
	j.camara.position = j.pos + f * (1.2 if de_lado else 3.0) + lado * (-3.0 if de_lado else -1.6) + Vector3(0, alto + .35, 0); j.camara.look_at(j.pos + Vector3(0, alto, 0) + f * .2)
	await foto(n); j.set_process(true); j.hud.visible = true
func _foto_mano(n: String) -> void: # acercamiento a la herramienta en la mano, de lado
	j.hud.visible = false; j.set_process(false); var f := Vector3(sin(j.giro), 0, cos(j.giro)); var hp: Vector3 = j.mano.global_position
	j.camara.position = hp - f.cross(Vector3.UP) * 1.15 + f * .75 + Vector3(0, .3, 0); j.camara.look_at(hp + f * .2); await foto(n); j.set_process(true); j.hud.visible = true
func s_integracion() -> void:
	var w: Mundo = j.mundo
	# Portada: elegir buzo antes de entrar (se guarda aunque no haya partida empezada)
	await seg(.3); var bm = j.portada.find_child("gen_mujer", true, false); ver("la portada ofrece elegir buzo", bm != null and j.portada.find_child("gen_hombre", true, false) != null)
	bm.pressed.emit(); await seg(.5); await foto("i00_portada_mujer")
	var d = JSON.parse_string(FileAccess.get_file_as_string(j.ARCHIVO)); ver("la elección se guarda desde la portada", d is Dictionary and d.get("genero") == "mujer", d.get("genero") if d is Dictionary else d)
	ver("el modelo es la buzo mujer", j.genero_buzo == "mujer" and j.buzo.find_children("*", "Skeleton3D", true, false)[0].find_bone("coleta") >= 0)
	await entrar(); j.est.monedas = 500
	# En el juego, desde la pestaña Equipo
	j.abrir("Equipo"); await seg(.3); await foto("i01_equipo_genero"); ver("Equipo deja elegir buzo", pulsa_ui("gen_hombre")); await seg(.3); j.cerrar()
	ver("cambia a buzo hombre", j.genero_buzo == "hombre" and j.est.genero == "hombre" and j.buzo.find_children("*", "Skeleton3D", true, false)[0].find_bone("coleta") < 0)
	j.guardar(); j.cargar(); ver("guardar y cargar conserva el buzo", j.est.genero == "hombre")
	ver("la mano tiene las 6 herramientas", j.mano != null and is_instance_valid(j.mano) and j.herr.size() == 6 and j.herr.values().all(func(h): return h.get_parent() == j.mano))
	for g in ["hombre", "mujer"]:
		j.cambiar_genero(g); await seg(.2)
		ir(Vector3(4, -9, 18), 2.4, -.05); j.vel = Vector3(sin(2.4), 0, cos(2.4)) * 6.0; await seg(.6); limpiar_ui(); await _retrato_buzo("i02_buzo_%s_nadando" % g)
		ir(Vector3(4, -9, 18), 2.4, -.05); await seg(1.0); limpiar_ui(); await _retrato_buzo("i03_buzo_%s_flotando" % g, true)
		j.subir_al_barco(); j.giro = 0.0; j.cam_g = 0.0; await seg(.8); limpiar_ui(); await _retrato_buzo("i04_buzo_%s_barco" % g); j.bajar_al_agua(); await seg(.3)
		ver("burbujas salen de la boquilla (%s)" % g, j.burbujas.position.distance_to(j.cuerpo.global_transform * (j.buzo.transform * j._boca_buzo())) < .01)
	# Cada herramienta: su clip del buzo moderno y el modelo 3D en la mano
	j.cambiar_genero("hombre")
	for k in Datos.HERRAMIENTAS: if not j.est.herramientas.has(k): j.est.herramientas.append(k)
	for k in ["cuchillo", "pinzas", "aspiradora", "sonar", "linterna", "cepillo"]:
		ir(Vector3(6, -11, 20), 2.0, -.05); limpiar_ui(); j.usar(k, j.pos + Vector3(sin(2.0), -.3, cos(2.0)) * 1.6, 1.6, func(): pass); await seg(.6)
		ver("usa %s con su animación" % k, j.anim.current_animation == Datos.HERRAMIENTAS[k].anim, j.anim.current_animation)
		ver("%s se ve en la mano" % k, j.herr[k].visible and j.herr[k].is_visible_in_tree() and j.herr[k].global_position.distance_to(j.mano.global_position) < .2)
		await _foto_mano("i05_herramienta_" + k); while not j.uso.is_empty(): await get_tree().process_frame
		await seg(.5)
	await _zonas_ocultas()
func espera_charla(f: Callable, seg_max: float) -> bool: # espera, pasando los diálogos de la historia principal que salgan
	var t0 := Time.get_ticks_msec()
	while not f.call():
		if Time.get_ticks_msec() - t0 > seg_max * 1000: return false
		if j.modo == "charla" and not f.call(): j._sig_linea()
		await get_tree().process_frame
	return true
func _cap_inicio(c: int) -> int:
	for i in Datos.HISTORIA.size(): if Datos.HISTORIA[i].cap == c: return i
	return Datos.HISTORIA.size()
func _foto_zona(n: String, o: Dictionary) -> void:
	var d: Dictionary = o.d; var f := Vector3(sin(d.giro), 0, cos(d.giro)); var obj: Vector3 = o.p + Vector3(0, 3.0, 0)
	var off := (f * 13.0 + f.cross(Vector3.UP) * 7.0 + Vector3(0, 4.5, 0)) if not d.has("cueva") else Vector3(-17, 4, 6)
	await _sin_buzo(n, obj, off)
func _zonas_ocultas() -> void: # se llega a cada una, se descubre y su misión se completa
	var w: Mundo = j.mundo; j.est.traje = 2; j.est.aletas = 2; j.est.bolsa = 3; j.est.monedas = 50
	for m in Datos.MUROS: if not j.est.muros.has(m.id): j.est.muros.append(m.id)
	j._restaurar(); await seg(.2)
	for d in Datos.OCULTAS:
		var o: Dictionary = w.ocultas[d.id]; j.est.paso = _cap_inicio(d.cap) - 1; limpiar_ui() # aún no llega su capítulo
		await _foto_zona("i10_zona_%s_antes" % d.id, o)
		var ent: Vector3 = w.saca_de_roca(w.suelo(101, 17.5, 2.0), .95) if d.has("cueva") else o.p_int + Vector3(sin(d.giro), 0, cos(d.giro)) * 9.0
		ent.y = maxf(ent.y, w.altura(ent.x, ent.z) + 1.5)
		ver("%s: se llega sin chocar con roca y al alcance del traje" % d.id, not w.en_roca(ent, .4) and -w.altura(ent.x, ent.z) <= Datos.MEJORAS.traje.valores[0], [ent, w.altura(ent.x, ent.z)])
		var rr = w.rescates.filter(func(r): return r.id == d.rescate)[0] if d.has("rescate") else null
		ver("%s: su rescate no se ve antes de tiempo" % d.id, rr == null or (not j.rescate_visible(rr) and not rr.nodo.visible))
		if d.cap > 0: # antes de su capítulo no se descubre, aunque llegues nadando
			ir(ent, d.giro + PI); await seg(1.5); await saltar_charla()
			ver("%s: no se adelanta a su capítulo" % d.id, not j.est.zonas_ocultas.has(d.id), [j.est.paso, j.paso().get("id")]); j.est.paso = _cap_inicio(d.cap); limpiar_ui()
		ir(ent, d.giro + PI); var ok := await espera_charla(func(): return j.est.zonas_ocultas.has(d.id), 6.0); await seg(1.0); if j.modo == "charla": await foto("i11_descubre_" + d.id)
		await saltar_charla(); ver("descubre " + d.id, ok and int(j._oculta(d.id).paso) >= 1, j._oculta(d.id))
		if d.id == "pecio_sur": # misión en curso dentro de su capítulo, con su progreso y el botón Seguir
			limpiar_ui(); j.abrir("Historia"); await seg(.3); var mc = j.panel.find_child("mision_" + d.id, true, false); ver("la misión en curso tiene botón Seguir", mc != null and j.panel.find_child("ruta_" + d.id, true, false) != null)
			if mc: j.panel.find_children("*", "ScrollContainer", true, false)[0].ensure_control_visible(mc)
			await seg(.2); await foto("i13_historia_mision_en_curso"); j.cerrar()
		for bid in o.basura_ids:
			var q: Dictionary = w.por_id[bid]; j.est.carga = 0
			if not q.vivo: continue
			ir(q.p + Vector3(0, .6, 0)); await espera_a(func(): return not q.vivo, 4.0); await saltar_charla()
		ver("%s: limpia sus 6 residuos" % d.id, w.progreso_oculta(d.id) == Vector2i(6, 6), w.progreso_oculta(d.id))
		if d.get("bitacora", false): ir(o.p_int + Vector3(1.2, .2, 1.2)); await seg(.3); await acc("Leer"); await saltar_charla(); ver("lee la bitácora del capitán", j._oculta(d.id).bitacora)
		await espera_a(func(): return int(j._oculta(d.id).paso) >= 2, 3.0); await saltar_charla(); ver("%s: pasa al capítulo 2" % d.id, int(j._oculta(d.id).paso) == 2, j._oculta(d.id))
		if d.has("rescate"):
			var r: Dictionary = w.rescates.filter(func(x): return x.id == d.rescate)[0]; ver("%s: ahora sí aparece su rescate" % d.id, j.rescate_visible(r) and r.nodo.visible)
			ir(w.saca_de_roca(j._rescate_pos(r) + Vector3(1.8, .4, 1.8), .95)); await seg(.3); await acc("Liberar")
		else: ir(o.p_int + Vector3(sin(d.giro), 0, cos(d.giro)) * 4.0 + Vector3(0, .5, 0), d.giro + PI); await seg(.3); await acc("Despertar")
		await espera_a(func(): return int(j._oculta(d.id).paso) >= 3, 4.0); await seg(.6); await saltar_charla()
		ver("%s: misión completada y zona encendida" % d.id, j.est.historias.has(d.id) and o.luz, j._oculta(d.id)); limpiar_ui(); await seg(.4)
		await _foto_zona("i12_zona_%s_completada" % d.id, o)
		if d.has("cueva"): await _sin_buzo("i12_cueva_cristal_interior", w.suelo(116, 13, 2.2), Vector3(-9, 1.2, 4.5))
	ver("retos de las zonas ocultas", j.est.retos.has("zona_oculta_1") and j.est.retos.has("historias_3"), j.est.retos)
	# Historia (una sola pestaña) y mapa con las zonas
	j.est.paso = _cap_inicio(5); ir(Vector3(0, -8, 6)); limpiar_ui(); j.abrir("Historia"); await seg(.3)
	ver("la pestaña Historia muestra las 3 misiones", Datos.OCULTAS.all(func(d): return j.panel.find_child("mision_" + d.id, true, false) != null))
	var sc: ScrollContainer = j.panel.find_children("*", "ScrollContainer", true, false)[0]; sc.ensure_control_visible(j.panel.find_child("mision_cueva_cristal", true, false)); await seg(.2); await foto("i13_historia_misiones"); j.cerrar()
	j.abrir("Mapa"); await seg(.3); await foto("i14_mapa_zonas"); j.cerrar()
	# Basura nueva en el fondo
	var nuevas := ["vaso_cafe", "mascarilla", "chancla", "celular_roto", "boya_rota", "tubo_pvc", "silla_playa", "ancla_oxidada"]; var vistas := {}
	for q in w.basura: if q.tipo in nuevas and q.vivo and not q.en_superficie and not q.en_tierra and q.cueva == "": vistas[q.tipo] = vistas.get(q.tipo, 0) + 1
	ver("los 8 tipos nuevos están en el fondo", vistas.size() == 8, vistas)
	var mejor = null; var cuenta := 0
	for q in w.basura:
		if not (q.tipo in nuevas) or not q.vivo or q.en_superficie or q.en_tierra or q.cueva != "": continue
		var n := w.basura_cerca(q.p, 7.0).filter(func(b): return b.tipo in nuevas).size(); if n > cuenta: cuenta = n; mejor = q
	if mejor != null: await _sin_buzo("i15_basura_nueva", mejor.p, Vector3(4.5, 2.6, 4.5))
	for t in nuevas: # un acercamiento a cada tipo nuevo, en el fondo del mar
		var q = null
		for b in w.basura: if b.tipo == t and b.vivo and not b.en_superficie and not b.en_tierra and b.cueva == "" and b.p.y < -6.0: q = b; break
		if q != null: await _sin_buzo("i16_basura_" + t, q.p + Vector3(0, .3, 0), Vector3(1.7, 1.1, 1.7) * (1.4 if t in ["silla_playa", "ancla_oxidada", "tubo_pvc"] else 1.0))
