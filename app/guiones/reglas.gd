class_name Reglas
# Reglas puras del puzzle 2D. '#' muro, 'P' buzo, 'B' barril (se hunde), 'b' boya (flota), 'x'/'o' sus metas.
static func leer(filas: Array) -> Dictionary:
	var n := {"an": filas[0].length(), "al": filas.size(), "muros": {}, "metas": [], "objs": [], "buzo": Vector2i.ZERO}
	for y in filas.size():
		for x in filas[y].length():
			var p := Vector2i(x, y)
			match filas[y][x]:
				"#": n.muros[p] = true
				"x": n.metas.append({"p": p, "t": "B"})
				"o": n.metas.append({"p": p, "t": "b"})
				"B", "b": n.objs.append({"p": p, "t": filas[y][x]})
				"P": n.buzo = p
	asentar(n, n.objs, n.buzo)
	return n
static func muro(n: Dictionary, p: Vector2i) -> bool:
	return p.x < 0 or p.y < 0 or p.x >= n.an or p.y >= n.al or n.muros.has(p)
static func en(objs: Array, p: Vector2i) -> int:
	for i in objs.size():
		if objs[i].p == p: return i
	return -1
static func asentar(n: Dictionary, objs: Array, buzo: Vector2i) -> void:
	for _v in 200:
		var cambio := false
		for o in objs:
			var q: Vector2i = o.p + Vector2i(0, 1 if o.t == "B" else -1)
			if not muro(n, q) and en(objs, q) < 0 and q != buzo:
				o.p = q
				cambio = true
		if not cambio: return
static func mover(n: Dictionary, est: Dictionary, d: Vector2i) -> Dictionary:
	var q: Vector2i = est.buzo + d
	if muro(n, q): return {}
	var objs: Array = est.objs.duplicate(true)
	var i := en(objs, q)
	if i >= 0:
		if d.y != 0 or muro(n, q + d) or en(objs, q + d) >= 0: return {}
		objs[i].p = q + d
	asentar(n, objs, q)
	return {"buzo": q, "objs": objs, "empuje": i >= 0}
static func en_meta(n: Dictionary, o: Dictionary) -> bool:
	return n.metas.any(func(m): return m.p == o.p and m.t == o.t)
static func resuelto(n: Dictionary, est: Dictionary) -> bool:
	return n.metas.all(func(m): return est.objs.any(func(o): return o.p == m.p and o.t == m.t))

# ---------- Corriente: te deslizas hasta topar; '*' son notas ----------
static func leer_corriente(filas: Array) -> Dictionary:
	var n := {"an": filas[0].length(), "al": filas.size(), "muros": {}, "notas": [], "buzo": Vector2i.ZERO}
	for y in filas.size():
		for x in filas[y].length():
			var p := Vector2i(x, y)
			match filas[y][x]:
				"#": n.muros[p] = true
				"*": n.notas.append(p)
				"P": n.buzo = p
	return n
static func deslizar(n: Dictionary, est: Dictionary, d: Vector2i) -> Dictionary: # {} si no se mueve
	var p: Vector2i = est.buzo; var j: Array = est.juntas.duplicate()
	while not muro(n, p + d):
		p += d
		if n.notas.has(p) and not j.has(p): j.append(p)
	return {} if p == est.buzo else {"buzo": p, "juntas": j}

# ---------- Tuberías: bits 1 arriba, 2 derecha, 4 abajo, 8 izquierda ----------
const LADOS := [[Vector2i(0, -1), 1, 4], [Vector2i(1, 0), 2, 8], [Vector2i(0, 1), 4, 1], [Vector2i(-1, 0), 8, 2]]
static func leer_tubos(s: Dictionary) -> Dictionary:
	var g := []
	for c in s.ini: g.append(c.hex_to_int())
	return {"an": s.an, "al": s.al, "e": s.e, "s": s.s, "g": g, "sol": s.sol}
static func girar(m: int) -> int: return ((m << 1) | (m >> 3)) & 15
static func con_agua(n: Dictionary, g: Array) -> Dictionary: # casillas a las que llega el agua, con su distancia
	var v := {}; var ini := Vector2i(0, n.e)
	if not (g[n.e * n.an] & 8): return v
	v[ini] = 0; var cola := [ini]
	while cola.size():
		var p: Vector2i = cola.pop_front(); var m: int = g[p.y * n.an + p.x]
		for l in LADOS:
			var q: Vector2i = p + l[0]
			if m & l[1] and q.x >= 0 and q.y >= 0 and q.x < n.an and q.y < n.al and not v.has(q) and g[q.y * n.an + q.x] & l[2]: v[q] = v[p] + 1; cola.append(q)
	return v
static func tubos_listos(n: Dictionary, g: Array) -> bool:
	return con_agua(n, g).has(Vector2i(n.an - 1, n.s)) and g[n.s * n.an + n.an - 1] & 2 != 0

# ---------- Espejos: se empujan (visto desde arriba, nada cae) hasta que el rayo toque todos los cristales ----------
static func leer_espejos(filas: Array) -> Dictionary:
	var n := {"an": filas[0].length(), "al": filas.size(), "muros": {}, "cristales": [], "objs": [], "buzo": Vector2i.ZERO, "faro": Vector2i.ZERO, "dir": Vector2i.RIGHT}
	for y in filas.size():
		for x in filas[y].length():
			var p := Vector2i(x, y); var c: String = filas[y][x]
			match c:
				"#": n.muros[p] = true
				"*": n.cristales.append(p)
				"/", "\\": n.objs.append({"p": p, "t": c})
				"P": n.buzo = p
				">", "<", "^", "v": n.faro = p; n.muros[p] = true; n.dir = {">": Vector2i.RIGHT, "<": Vector2i.LEFT, "^": Vector2i.UP, "v": Vector2i.DOWN}[c]
	return n
static func rayo(n: Dictionary, objs: Array) -> Array: # camino de la luz: [casilla, dirección de salida]
	var r := []; var p: Vector2i = n.faro; var d: Vector2i = n.dir
	for _i in 200:
		p += d
		if muro(n, p): break
		var i := en(objs, p)
		if i >= 0: d = Vector2i(-d.y, -d.x) if objs[i].t == "/" else Vector2i(d.y, d.x)
		r.append([p, d])
	return r
static func empujar(n: Dictionary, est: Dictionary, d: Vector2i) -> Dictionary:
	var q: Vector2i = est.buzo + d
	if muro(n, q) or n.cristales.has(q): return {}
	var objs: Array = est.objs.duplicate(true); var i := en(objs, q)
	if i >= 0:
		if muro(n, q + d) or n.cristales.has(q + d) or en(objs, q + d) >= 0: return {}
		objs[i].p = q + d
	return {"buzo": q, "objs": objs, "empuje": i >= 0}
static func encendidos(n: Dictionary, objs: Array) -> Array:
	var luz := rayo(n, objs).map(func(q): return q[0]); return n.cristales.filter(func(c): return luz.has(c))
