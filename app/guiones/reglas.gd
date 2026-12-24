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
