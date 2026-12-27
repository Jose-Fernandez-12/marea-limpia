class_name Desafios extends Node3D
# Retos dentro del mar en 3D: carreras de aros contra reloj y el campanario que canta la melodía de Luna.
const MEDALLA := ["", "bronce", "plata", "oro"]
const COLOR := [Color.WHITE, Color("#d08a4e"), Color("#cfd8dc"), Color("#ffd23e")]
const PAGO := [0, 30, 70, 130]
var j: Node
var mundo: Mundo
# --- carrera ---
var carreras: Array = [] # {id, d, pts, giros, n, mat, largo, t}
var act := {} # carrera en curso
var i_aro := 0
var reloj := 0.0
var ida := 0.0 # cuenta regresiva
var nodo_a: Node3D; var nodo_b: Node3D
var mat_a: ShaderMaterial; var mat_b: ShaderMaterial
var antes := Vector3.ZERO
# --- campanario ---
var campanas: Array = [] # {n, p, golpe, mat}
var centro := Vector3.ZERO
var ronda := -1 # -1 en reposo
var canta: Array = [] # lo que falta por sonar: [nota, segundos]
var toca_ya := 0 # cuántas lleva bien el jugador
var espera := 0.0
var tocando := -1

func montar(p: Node) -> void:
	j = p; mundo = j.mundo
	for d in Datos.CARRERAS:
		var pts := []; var largo := 0.0
		for q in d.aros: var y: float = maxf(mundo.altura(q[0], q[1]) + 3.4, minf(-3.0, mundo.altura(q[0], q[1]) + q[2])) if q[2] > 0.0 else q[2]; pts.append(Vector3(q[0], y, q[1]))
		for i in pts.size() - 1: largo += pts[i].distance_to(pts[i + 1])
		var n := mundo.pieza("aro", pts[0], 0.0, 1.0, mundo.variante("aro", {"usa_vida": 0.0, "brillo": .55})); n.basis = _hacia(pts, 0); n.visibility_range_end = 130.0
		carreras.append({"id": d.id, "d": d, "pts": pts, "n": n, "largo": largo, "t": [0.0, largo / 3.9, largo / 5.3, largo / 6.7]}) # bronce, plata, oro
	mat_a = mundo.variante("aro", {"usa_vida": 0.0, "brillo": 1.6}); mat_b = mundo.variante("aro", {"usa_vida": 0.0, "brillo": .6, "matiz": Color("#8fe8f0")})
	nodo_a = mundo.pieza("aro", Vector3.ZERO, 0, 1.0, mat_a); nodo_b = mundo.pieza("aro", Vector3.ZERO, 0, 1.0, mat_b); nodo_a.visible = false; nodo_b.visible = false
	var c: Dictionary = Datos.CAMPANARIO; var e: float = c.esc; centro = mundo.suelo(c.p.x, c.p.y, -.2)
	var marco := mundo.pieza("campanas", centro, c.giro, e, mundo.variante("campanas", {"usa_vida": .25})); marco.visibility_range_end = 140.0
	for x in [-5.0, 5.0]: for y in [1.0, 3.0, 5.0]: mundo.chocar(marco.transform * Vector3(x, y, 0), .55 * e)
	for i in 5:
		var m := mundo.variante("campana", {"usa_vida": 0.0, "brillo": .05}); var n := mundo.pieza("campana", marco.transform * Vector3(-3.4 + 1.7 * i, 5.02, 0), c.giro, e * (1.12 - .11 * i), m); n.visibility_range_end = 120.0
		campanas.append({"n": n, "mat": m, "p": n.position - Vector3(0, 1.0 * e, 0), "golpe": 0.0, "dentro": false, "b": n.basis})
func _hacia(pts: Array, i: int) -> Basis:
	var d: Vector3 = (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized(); return Basis.looking_at(d if absf(d.y) < .97 else Vector3(d.x + .3, d.y, d.z).normalized(), Vector3.UP)
func ocupado() -> bool: return not act.is_empty()
func mejor(id: String) -> int: return int(j.est.carreras.get(id, {"m": 0}).m)
func medallas() -> int: return Datos.CARRERAS.filter(func(d): return mejor(d.id) > 0).size()

func accion() -> bool: # ¿hay algo que hacer aquí? pone el botón
	if ocupado(): j._acc("Dejar la carrera", func(): _termina(false)); return true
	for q in carreras:
		if q.pts[0].distance_to(j.pos) < 5.0: j._acc("Correr: " + q.d.nombre, empezar.bind(q)); return true
	if ronda < 0 and Vector2(centro.x, centro.z).distance_to(Vector2(j.pos.x, j.pos.z)) < 11.0 and j.pos.y < 0.0: j._acc("Escuchar las campanas", cantar.bind(0)); return true
	if ronda >= 0 and canta.is_empty() and Vector2(centro.x, centro.z).distance_to(Vector2(j.pos.x, j.pos.z)) < 14.0: j._acc("Repetir la melodía", func(): _repite()); return true
	return false

# ---------- Carrera ----------
func empezar(q: Dictionary) -> void:
	if q.d.hondo > j.val("traje"): j.son.toca("lleno"); j.hud.avisar("Esta ruta baja a %d m: necesitas un mejor traje de presión." % q.d.hondo, 4); return
	act = q; i_aro = 1; reloj = 0.0; ida = 3.0; antes = j.pos; q.n.visible = false; j.pos = q.pts[0]; j.vel = Vector3.ZERO; j._pos_ant = j.pos; antes = j.pos
	var v: Vector3 = q.pts[1] - q.pts[0]; j.cam_g = atan2(v.x, v.z); j.giro = j.cam_g; _pone_aros(); j.son.toca("placa")
	j.hud.rotular("3", "%s: cruza los %d aros" % [q.d.nombre, q.pts.size() - 1], 1.0)
func _pone_aros() -> void:
	var p: Array = act.pts; nodo_a.visible = i_aro < p.size(); nodo_b.visible = i_aro + 1 < p.size()
	if nodo_a.visible: nodo_a.transform = Transform3D(_hacia(p, i_aro), p[i_aro])
	if nodo_b.visible: nodo_b.transform = Transform3D(_hacia(p, i_aro + 1).scaled(Vector3.ONE * .8), p[i_aro + 1])
func _termina(gana: bool) -> void:
	var q := act; act = {}; q.n.visible = true; nodo_a.visible = false; nodo_b.visible = false
	if not gana: j.hud.avisar("Dejaste la carrera. El aro de salida te espera.", 3); return
	var m := 1
	for k in [2, 3]: if reloj <= q.t[k]: m = k
	var ant: Dictionary = j.est.carreras.get(q.id, {"m": 0, "t": 0.0}); var pago: int = PAGO[m] - PAGO[int(ant.m)] if m > int(ant.m) else 0
	j.est.carreras[q.id] = {"m": maxi(m, int(ant.m)), "t": minf(reloj, float(ant.t)) if float(ant.t) > 0.0 else reloj}; j.est.monedas += pago
	j.son.toca("rescate"); j.gesticula("celebrar", 2.2); j.hud.rotular("Medalla de " + MEDALLA[m], "%s: %.1f s%s" % [q.d.nombre, reloj, "" if m == 3 else "  (%s: %.0f s)" % [MEDALLA[m + 1], q.t[m + 1]]], 4.0)
	if pago > 0: j.hud.avisar("+%d monedas" % pago, 4)
	j._verificar_retos(); j.guardar()
func _corre(dt: float) -> void:
	if ida > 0.0:
		var a := ceili(ida); ida -= dt; j.pos = act.pts[0]; j.vel = Vector3.ZERO; antes = j.pos
		if ceili(ida) != a: j.son.toca("paso" if ida > 0.0 else "sala"); j.hud.rotular(str(ceili(ida)) if ida > 0.0 else "¡Ya!", "", 1.0)
		return
	reloj += dt; var p: Vector3 = act.pts[i_aro]; var b := nodo_a.basis
	# cruza el aro si el tramo de este cuadro corta su plano por dentro
	var a0 := (antes - p).dot(b.z); var a1: float = (j.pos - p).dot(b.z)
	if (signf(a0) != signf(a1) and _dentro(p, b, a0, a1)) or j.pos.distance_to(p) < .9:
		j.son.nota(mini(i_aro - 1, 7)); j._burbujas_en(p); i_aro += 1
		if i_aro >= act.pts.size(): _termina(true); return
		_pone_aros()
	antes = j.pos
	if j.pos.distance_to(act.pts[i_aro]) > 85.0 or reloj > act.t[1] * 2.6: _termina(false)
func _dentro(p: Vector3, b: Basis, a0: float, a1: float) -> bool:
	var x := antes.lerp(j.pos, absf(a0) / maxf(.0001, absf(a0) + absf(a1))) - p; return Vector2(x.dot(b.x), x.dot(b.y)).length() < 2.5

# ---------- Campanario ----------
func cantar(r: int) -> void: ronda = r; toca_ya = 0; espera = .7; canta = Datos.CAMPANARIO.melodias[r].duplicate(); j.hud.avisar("Escucha y mira cuál se mueve. Luego tócalas en el mismo orden, nadando contra ellas.", 4.5)
func _repite() -> void: toca_ya = 0; espera = .4; canta = Datos.CAMPANARIO.melodias[ronda].duplicate()
func _suena(i: int, fuerza := 1.0) -> void: campanas[i].golpe = fuerza; j.son.nota(i); j._burbujas_en(campanas[i].p)
func _campanas(dt: float) -> void:
	var cerca: bool = centro.distance_to(j.pos) < 60.0
	if not cerca:
		if ronda >= 0: ronda = -1; canta = []
		return
	for i in 5: # se mecen y brillan al sonar
		var c: Dictionary = campanas[i]; c.golpe = maxf(0.0, c.golpe - dt * .55); var g: float = c.golpe
		c.n.basis = c.b * Basis(Vector3.RIGHT, sin(j.tiempo * 6.0 + i) * .42 * g + sin(j.tiempo * .9 + i) * .02); c.mat.set_shader_parameter("brillo", .05 + 1.5 * g * g)
	if not canta.is_empty():
		espera -= dt
		if espera <= 0.0: _suena(canta.pop_front()); espera = .78
		return
	for i in 5:
		var c: Dictionary = campanas[i]; var d: float = c.p.distance_to(j.pos); var r := 1.55
		if d > r + .35: c.dentro = false
		elif d < r and not c.dentro:
			c.dentro = true; _suena(i)
			if ronda >= 0: _toca(i)
func _toca(i: int) -> void:
	var m: Array = Datos.CAMPANARIO.melodias[ronda]
	if m[toca_ya] != i:
		j.son.toca("lleno"); j.hud.avisar("Esa no era. Escúchala otra vez.", 2.6); toca_ya = 0; espera = 1.6; canta = m.duplicate(); return
	toca_ya += 1
	if toca_ya < m.size(): return
	ronda += 1; toca_ya = 0
	if ronda < Datos.CAMPANARIO.melodias.size(): j.son.toca("sala"); j.hud.avisar("¡Bien! Ahora una más larga (%d de %d)" % [ronda + 1, Datos.CAMPANARIO.melodias.size()], 3); espera = 1.9; canta = Datos.CAMPANARIO.melodias[ronda].duplicate(); return
	ronda = -1; j.gesticula("celebrar", 2.4)
	if j.est.desafios.has("campanas"): j.son.toca("sala"); j.hud.avisar("El campanario vuelve a cantar completo.", 4); return
	j.est.desafios.append("campanas"); j.est.monedas += int(Datos.CAMPANARIO.premio); j.son.toca("rescate"); j.hud.avisar("%s +%d monedas" % [Datos.CAMPANARIO.txt, Datos.CAMPANARIO.premio], 7); j._verificar_retos(); j.guardar()

func actualizar(dt: float) -> void:
	if ocupado(): _corre(dt); mat_a.set_shader_parameter("brillo", 1.3 + .5 * sin(j.tiempo * 6.0))
	_campanas(dt)
