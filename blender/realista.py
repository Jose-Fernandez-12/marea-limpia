"""Taller realista: piezas anatómicas en alta resolución -> una sola malla -> detalle por punto (escamas, poros, surcos)
-> modelo ligero con color, relieve y ORM (oclusión, rugosidad, metal) horneados.
Frente = -Y en Blender (+Z en Godot). Unidades en metros."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
from comun import _nodos
AFINA = float(os.environ.get('AFINA', 1)) # >1 = pruebas rápidas, menos finas

# ---------- Ruido ----------
def fbm(P, f=1., o=4, g=.5):
    r = 0; a = 1; s = 0
    for i in range(o): r = r+a*ruido(P+i*17.3, f*2**i); s += a; a *= g
    return r/s
def celdas(P, f=1., azar=.9, met=2):
    """Worley: distancia al centro más cercano, al segundo, y un número por celda."""
    q = P*f; i = np.floor(q); n = len(P); d1 = np.full(n, 9., np.float32); d2 = d1.copy(); idc = np.zeros(n, np.float32)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                j = i+np.array([a, b, c]); h = np.stack([_hs(j, k) for k in (0, 1, 2)], 1)*azar+(1-azar)*.5; v = j+h-q; d = np.sqrt((v*v).sum(1)); m = d < d1
                d2 = np.where(m, d1, np.minimum(d2, d)); idc = np.where(m, h[:, 0]*.61+h[:, 1]*.39, idc); d1 = np.where(m, d, d1)
    return d1, d2, idc
def _hs(j, k): n = np.sin(j[:, 0]*(127.1+k*31.7)+j[:, 1]*(311.7-k*57.3)+j[:, 2]*(74.7+k*19.1))*43758.5453; return n-np.floor(n)
def centros(P, C):
    """Celdas con centros puestos a mano (escudos de tortuga). Devuelve d1, d2 e índice."""
    C = np.array(C, np.float32); d1 = np.full(len(P), 9e9, np.float32); d2 = d1.copy(); k = np.zeros(len(P), int)
    for i, c in enumerate(C): d = np.linalg.norm(P-c, axis=1); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); k = np.where(m, i, k); d1 = np.where(m, d, d1)
    return d1, d2, k
def escamas(a, b, na, nb):
    """Escamas en tejas sobre las coordenadas del cuerpo. Devuelve altura 0..1 y número por escama."""
    x = a*na; y = b*nb; best = np.zeros(len(a)); idc = np.zeros(len(a))
    for fila in (1, 0): # la fila de adelante tapa a la de atrás
        i = np.floor(x)+fila-0; cy = y+.5*(i % 2); j = np.floor(cy); u = (x-i)+1.; v = (cy-j-.5)*2; r = np.sqrt((u*.78)**2+v*v*.9); m = r < 1.; h = np.where(m, (1-r*r*.55)*(.55+.45*u), 0); s = m & (h > best) if fila else m & (best <= 0); best = np.where(s, h, best); g = np.sin(i*12.9898+j*78.233)*43758.5453; idc = np.where(s, g-np.floor(g), idc)
    return best, idc
def pch(x, X, Y):
    """Interpola con curva suave que no se pasa de los puntos."""
    X = np.array(X, float); Y = np.array(Y, float); h = np.diff(X); d = np.diff(Y)/h; m = np.zeros(len(X)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(X)-1): m[i] = 0 if d[i-1]*d[i] <= 0 else 3*(h[i-1]+h[i])/((2*h[i]+h[i-1])/d[i-1]+(h[i]+2*h[i-1])/d[i])
    x = np.clip(x, X[0], X[-1]); i = np.clip(np.searchsorted(X, x)-1, 0, len(h)-1); t = (x-X[i])/h[i]
    return (2*t**3-3*t*t+1)*Y[i]+(t**3-2*t*t+t)*h[i]*m[i]+(-2*t**3+3*t*t)*Y[i+1]+(t**3-t*t)*h[i]*m[i+1]

# ---------- Piezas: (V, F, a, b) ----------
class Parte:
    def __init__(s, id, V, F, a, b): s.id, s.V, s.F, s.a, s.b = id, np.asarray(V, np.float32), F, np.asarray(a, np.float32), np.asarray(b, np.float32)
    def mover(s, M): M = np.array(M); s.V = (s.V@M[:3, :3].T+M[:3, 3]).astype(np.float32); s.F = [f[::-1] for f in s.F] if np.linalg.det(M[:3, :3]) < 0 else s.F; return s
    def doblar(s, f): s.V = np.asarray(f(s.V), np.float32); return s
    def espejo(s, id=None): return Parte(id or s.id, s.V*np.array([-1, 1, 1], np.float32), [f[::-1] for f in s.F], s.a, s.b)
def _rejilla(n, m, cierra): # n anillos de m puntos
    F = []; mm = m if cierra else m-1
    for i in range(n-1):
        for j in range(mm): k = (j+1) % m; F.append((i*m+j, i*m+k, (i+1)*m+k, (i+1)*m+j))
    return F
def tronco(id, est, L=1., y0=0., n=180, seg=72, z0=0.):
    """Cuerpo por secciones: (t, z centro, medio ancho, alto arriba, alto abajo[, exponente]) en fracciones de L, de la nariz (t=0) a la cola."""
    E = np.array([list(e)+[2.]*(6-len(e)) for e in est], float); t = E[0, 0]+(E[-1, 0]-E[0, 0])*(.5-.5*np.cos(np.linspace(0, math.pi, n)))*.35+(E[-1, 0]-E[0, 0])*np.linspace(0, 1, n)*.65
    zc, w, hu, hd, p = [pch(t, E[:, 0], E[:, i]) for i in range(1, 6)]; th = np.linspace(-math.pi, math.pi, seg, endpoint=False); s, c = np.sin(th), np.cos(th); V = []; A = []; B = []
    for i in range(n):
        x = w[i]*np.sign(s)*np.abs(s)**(2/p[i]); z = zc[i]+np.where(c > 0, hu[i], hd[i])*np.sign(c)*np.abs(c)**(2/p[i]); V.append(np.stack([x*L, np.full(seg, y0+t[i]*L), z*L+z0], 1)); A.append(np.full(seg, t[i])); B.append(th/math.pi)
    F = _rejilla(n, seg, True); F.append(tuple(range(seg))[::-1]); F.append(tuple(range((n-1)*seg, n*seg))); F = [f[::-1] for f in F]; return Parte(id, np.concatenate(V), F, np.concatenate(A), np.concatenate(B))
def aleta(id, le, te, gr, M=None, n=70, seg=26, comba=None, gmin=.0):
    """Aleta con perfil de ala. le/te: borde de ataque y de salida como (envergadura, cuerda[, altura]). gr: grosor (fracción de cuerda) en raíz y punta."""
    f = lambda q: np.array([list(k)+[0.]*(3-len(k)) for k in q], float); le, te = f(le), f(te); u = np.linspace(0, 1, n)**.9; ul, ut = [np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]) for q in (le, te)]; ul /= ul[-1]; ut /= ut[-1]
    A = np.stack([pch(u, ul, le[:, i]) for i in range(3)], 1); B = np.stack([pch(u, ut, te[:, i]) for i in range(3)], 1); c = (.5-.5*np.cos(np.linspace(0, math.pi, seg))); perf = 5*(.2969*np.sqrt(c)-.126*c-.3516*c**2+.2843*c**3-.1036*c**4); V = []; a = []; b = []
    for i in range(n):
        ch = B[i]-A[i]; lc = np.linalg.norm(ch); g = max(lc*(gr[0]+(gr[1]-gr[0])*u[i]), gmin)*perf*(1-.75*max(0, (u[i]-.93)/.07)); L = A[i]+ch*c[:, None]
        if comba: L = L+np.array([0, 0, 1.])*comba(u[i], c)[:, None] if callable(comba) else L
        V += [L+np.stack([0*g, 0*g, g], 1), (L-np.stack([0*g, 0*g, g], 1))[1:-1][::-1]]; a += [u[i]]*(2*seg-2); b += list(c)+list(c[1:-1][::-1])
    m = 2*seg-2; F = _rejilla(n, m, True); F.append(tuple(range(m))[::-1]); F.append(tuple(range((n-1)*m, n*m))); r = Parte(id, np.concatenate(V), F, a, b); vol = _vol(r)
    if vol < 0: r.F = [q[::-1] for q in r.F]
    return r.mover(M) if M is not None else r
def _vol(p): s = 0; V = p.V; return float(sum(np.dot(V[f[0]], np.cross(V[f[1]], V[f[2]])) for f in p.F[::7]))
def lamina(id, base, punta, gros, n=60, m=16, onda=None):
    """Aleta de pez: superficie delgada entre la curva de la base y la de las puntas. a = a lo largo, b = de la base a la punta."""
    base, punta = np.array(base, float), np.array(punta, float); u = np.linspace(0, 1, n); f = lambda q: np.stack([pch(u, np.linspace(0, 1, len(q)), q[:, i]) for i in range(3)], 1); A, B = f(base), f(punta); v = np.linspace(0, 1, m); G = A[:, None]+(B-A)[:, None]*v[None, :, None]
    if onda: G = G+onda(u[:, None], v[None, :])
    du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2, keepdims=True)+1e-9; g = (gros*(1-.55*v))[None, :, None]/2; V = np.concatenate([(G+N*g).reshape(-1, 3), (G-N*g).reshape(-1, 3)]); k = n*m; F = []
    for i in range(n-1):
        for j in range(m-1): q = (i*m+j, i*m+j+1, (i+1)*m+j+1, (i+1)*m+j); F.append(q[::-1]); F.append(tuple(x+k for x in q))
    bo = [i*m for i in range(n)]+[(n-1)*m+j for j in range(1, m)]+[i*m+m-1 for i in range(n-2, -1, -1)]+[j for j in range(m-2, 0, -1)]
    for i in range(len(bo)): x, y = bo[i], bo[(i+1) % len(bo)]; F.append((x, y, y+k, x+k))
    a = np.repeat(u, m); b = np.tile(v, n); r = Parte(id, V, F, np.concatenate([a, a]), np.concatenate([b, b]))
    if _vol(r) < 0: r.F = [q[::-1] for q in r.F]
    return r
def bola(id, c, r, seg=40):
    r = np.array(r if hasattr(r, '__len__') else (r,)*3, float); th = np.linspace(0, math.pi, seg//2+1)[1:-1]; ph = np.linspace(0, 2*math.pi, seg, endpoint=False); V = [np.stack([np.sin(t)*np.cos(ph), np.sin(t)*np.sin(ph), np.full(seg, np.cos(t))], 1) for t in th]; n = len(th); F = [f[::-1] for f in _rejilla(n, seg, True)]
    V = np.concatenate(V+[[[0, 0, 1]], [[0, 0, -1]]]); F += [(n*seg, j, (j+1) % seg) for j in range(seg)]+[(n*seg+1, (n-1)*seg+(j+1) % seg, (n-1)*seg+j) for j in range(seg)]; return Parte(id, V*r+np.array(c), F, V[:, 2]*.5+.5, np.zeros(len(V)))
def tubo(id, pts, rad, n=90, seg=20, plano=None):
    """Tubo que pasa por los puntos; rad por punto. plano=(ancho, alto) lo aplasta."""
    p = np.array(pts, float); r = np.array(rad if hasattr(rad, '__len__') else [rad]*len(p), float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s /= s[-1]; u = np.linspace(0, 1, n); C = np.stack([_cr(u, s, p[:, i]) for i in range(3)], 1); R = np.maximum(pch(u, s, r), 1e-4); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)+1e-12
    x = np.cross(T[0], [0, 0, 1.]); x = x if np.linalg.norm(x) > .1 else np.cross(T[0], [1., 0, 0]); x /= np.linalg.norm(x); th = np.linspace(0, 2*math.pi, seg, endpoint=False); V = []
    for i in range(n): x = x-T[i]*(x@T[i]); x /= np.linalg.norm(x); y = np.cross(T[i], x); k = plano or (1, 1); V.append(C[i]+R[i]*(np.cos(th)[:, None]*x*k[0]+np.sin(th)[:, None]*y*k[1]))
    F = _rejilla(n, seg, True); F.append(tuple(range(seg))[::-1]); F.append(tuple(range((n-1)*seg, n*seg))); r = Parte(id, np.concatenate(V), F, np.repeat(u, seg), np.tile(th/(2*math.pi), n))
    if _vol(r) < 0: r.F = [q[::-1] for q in r.F]
    return r
def _cr(u, s, y): # Catmull-Rom
    m = np.gradient(y, s) if len(y) > 2 else np.full(len(y), (y[-1]-y[0])/(s[-1]-s[0])); i = np.clip(np.searchsorted(s, u)-1, 0, len(s)-2); h = s[i+1]-s[i]; t = (u-s[i])/h; return (2*t**3-3*t*t+1)*y[i]+(t**3-2*t*t+t)*h*m[i]+(-2*t**3+3*t*t)*y[i+1]+(t**3-t*t)*h*m[i+1]

# ---------- Unir, detallar, hornear ----------
class Puntos: # lo que recibe la función que pinta
    pass
def alto(nom, partes, vox, pinta, suave=3, une=True):
    """Une las piezas en una malla continua y llama pinta(q) -> color, rugosidad, metal, altura."""
    for p in partes: # toda pieza cerrada mira hacia afuera
        if _vol(p) < 0: p.F = [f[::-1] for f in p.F]
    vox *= AFINA; ids = sorted({p.id for p in partes}); n0 = 0; V = []; F = []; I = []; A = []; B = []
    for p in partes: V.append(p.V); F += [tuple(int(i)+n0 for i in f) for f in p.F]; I.append(np.full(len(p.V), ids.index(p.id), np.float32)); A.append(p.a); B.append(p.b); n0 += len(p.V)
    V = np.concatenate(V); I = np.concatenate(I); A = np.concatenate(A); B = np.concatenate(B); o = objeto(nom+'_alto', V, _Lista(F)); activar(o)
    from mathutils.kdtree import KDTree
    if une:
        o.data.remesh_voxel_size = vox; o.data.use_remesh_fix_poles = False; o.data.use_remesh_preserve_volume = True; bpy.ops.object.voxel_remesh()
        if suave: m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = max(1, int(suave/AFINA)); bpy.ops.object.modifier_apply(modifier='s')
        kd = KDTree(len(V)); [kd.insert(v, i) for i, v in enumerate(V)]; kd.balance(); P = _verts(o); k = np.array([kd.find(v)[1] for v in P]); I, A, B = I[k], A[k], B[k]
    q = Puntos(); q.P = _verts(o); q.N = _norm(o); q.ids = ids; q.i = I; q.a = A; q.b = B; q.es = lambda x: (I == ids.index(x)) if x in ids else np.zeros(len(I), bool); c, ru, me, h = pinta(q); n = len(q.P); u = lambda x: np.broadcast_to(np.asarray(x, np.float32), (n,)).astype(np.float32)
    o.data.vertices.foreach_set('co', (q.P+q.N*u(h)[:, None]).astype(np.float32).ravel()); o.data.update(); o.data.shade_smooth()
    for nm, d in (('Col', np.concatenate([np.clip(c, 0, 1), np.ones((n, 1))], 1)), ('Orm', np.stack([np.ones(n), np.clip(u(ru), .03, 1), np.clip(u(me), 0, 1), np.ones(n)], 1))): a = o.data.color_attributes.new(nm, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', d.astype(np.float32).ravel())
    m, nd, l = _nodos(nom+'_alto'); nd.clear(); b = nd.new('ShaderNodeBsdfPrincipled'); s = nd.new('ShaderNodeOutputMaterial'); l.new(b.outputs[0], s.inputs[0]); a = nd.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; l.new(a.outputs[0], b.inputs['Base Color']); a = nd.new('ShaderNodeVertexColor'); a.layer_name = 'Orm'; sp = nd.new('ShaderNodeSeparateColor'); l.new(a.outputs[0], sp.inputs[0]); l.new(sp.outputs[1], b.inputs['Roughness']); l.new(sp.outputs[2], b.inputs['Metallic']); o.data.materials.clear(); o.data.materials.append(m); return o
class _Lista(list):
    def tolist(s): return s
def _verts(o): v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def _norm(o): v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertex_normals.foreach_get('vector', v); return v.reshape(-1, 3)
def _gpu():
    s = bpy.context.scene; s.render.engine = 'CYCLES'
    try: p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', d.type != 'CPU') for d in p.devices]; s.cycles.device = 'GPU'
    except Exception as e: s.cycles.device = 'CPU'
def _emite(m, canal):
    """Cambia un material por una luz con el valor de ese canal, para hornearlo tal cual."""
    n, l = m.node_tree.nodes, m.node_tree.links; b = [x for x in n if x.type == 'BSDF_PRINCIPLED'][0]; sal = [x for x in n if x.type == 'OUTPUT_MATERIAL' and x.is_active_output] or [x for x in n if x.type == 'OUTPUT_MATERIAL']; e = n.get('_emi') or n.new('ShaderNodeEmission'); e.name = '_emi'
    for k in list(e.inputs[0].links): l.remove(k)
    if canal == 'color':
        i = b.inputs['Base Color']
        if i.links: l.new(i.links[0].from_socket, e.inputs[0])
        else: e.inputs[0].default_value = i.default_value
    else:
        c = n.get('_com') or n.new('ShaderNodeCombineColor'); c.name = '_com'; c.inputs[0].default_value = 1.
        for k, nm in ((1, 'Roughness'), (2, 'Metallic')):
            i = b.inputs[nm]; [l.remove(x) for x in list(c.inputs[k].links)]
            if i.links: l.new(i.links[0].from_socket, c.inputs[k])
            else: c.inputs[k].default_value = i.default_value
        l.new(c.outputs[0], e.inputs[0])
    l.new(e.outputs[0], sal[0].inputs[0]); return b, sal[0]
def ligero(nom, altos, tris, angulo=60, margen=.005):
    """Copia ligera de las piezas altas, con su despliegue de textura."""
    cs = []
    for h in altos: c = h.copy(); c.data = h.data.copy(); bpy.context.collection.objects.link(c); cs.append(c)
    activar(*cs)
    if len(cs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = nom; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    while o.data.color_attributes: o.data.color_attributes.remove(o.data.color_attributes[0])
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.materials.clear(); t = sum(len(p.vertices)-2 for p in o.data.polygons); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, tris/t); d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d'); desplegar(o, angulo, margen); return o
def desplegar(o, angulo=60, margen=.005): activar(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(angulo), island_margin=margen, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT'); o.data.shade_smooth()
def hornear(o, altos, tex=1024, jaula=.02, ao=.6, orm=None, muestras=48, dist=None):
    """Pasa color, relieve y ORM de las piezas altas a la ligera."""
    t0 = time.time(); _gpu(); nom = o.name; s = bpy.context.scene; s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = dist or float(max(o.dimensions))*.25; r = s.render.bake; r.use_selected_to_active = True; r.cage_extrusion = jaula; r.max_ray_distance = jaula*2.5; r.margin = 6; r.margin_type = 'EXTEND'; orm = orm or tex//2
    mat, n, l = _nodos(nom); b = [x for x in n if x.type == 'BSDF_PRINCIPLED'][0]; it = n.new('ShaderNodeTexImage'); o.data.materials.clear(); o.data.materials.append(mat); px = {}; mats = {m for h in altos for m in h.data.materials if m}
    for canal, tipo, tm, sm in (('normal', 'NORMAL', tex, 4), ('ao', 'AO', orm, muestras), ('color', 'EMIT', tex, 4), ('orm', 'EMIT', orm, 4)):
        gu = [(m, *_emite(m, canal)) for m in mats] if tipo == 'EMIT' else []; i = bpy.data.images.new(f'{nom}_{canal}_t', tm, tm, float_buffer=True, is_data=True); i.colorspace_settings.name = 'Non-Color'; it.image = i; n.active = it; activar(*altos, o); s.cycles.samples = sm; bpy.ops.object.bake(type=tipo); px[canal] = np.array(i.pixels[:], np.float32).reshape(tm, tm, 4); bpy.data.images.remove(i)
        for m, bs, sal in gu: m.node_tree.links.new(bs.outputs[0], sal.inputs[0])
    A = px['ao'][..., :1]; k = tex//orm; Ag = np.repeat(np.repeat(A, k, 0), k, 1); C = px['color'][..., :3]*(1-ao*(1-np.clip(Ag, 0, 1))); O = np.concatenate([np.clip(A, 0, 1), px['orm'][..., 1:3]], 2)
    def guarda(suf, p, cs): t = p.shape[0]; i = bpy.data.images.new(nom+suf, t, t, is_data=cs == 'Non-Color'); i.colorspace_settings.name = cs; i.pixels.foreach_set(np.concatenate([p, np.ones((t, t, 1), np.float32)], 2).astype(np.float32).ravel()); i.pack(); return i
    it.image = guarda('_color', srgb(C), 'sRGB'); l.new(it.outputs[0], b.inputs['Base Color']); j = n.new('ShaderNodeTexImage'); j.image = guarda('_normal', px['normal'][..., :3], 'Non-Color'); nm = n.new('ShaderNodeNormalMap'); l.new(j.outputs[0], nm.inputs['Color']); l.new(nm.outputs[0], b.inputs['Normal'])
    j = n.new('ShaderNodeTexImage'); j.image = guarda('_orm', O, 'Non-Color'); sp = n.new('ShaderNodeSeparateColor'); l.new(j.outputs[0], sp.inputs[0]); l.new(sp.outputs[1], b.inputs['Roughness']); l.new(sp.outputs[2], b.inputs['Metallic'])
    print(f'>> {nom}: {sum(len(h.data.polygons) for h in altos)} -> {sum(len(p.vertices)-2 for p in o.data.polygons)} triángulos, horneado {time.time()-t0:.0f} s', flush=True)
def quitar(*os_):
    for o in os_: bpy.data.objects.remove(o)
def retrato(nom, vistas=((35, 12), (90, 4), (200, 25)), zoom=1., tam=640, carpeta=None, fondo=(.10, .28, .36), objs=None, asp=.66, foco=None):
    """Foto de estudio con Cycles, para juzgar el modelo ligero."""
    _gpu(); s = bpy.context.scene; os_ = objs or [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('_')]; P = np.array([o.matrix_world@Vector(c) for o in os_ for c in o.bound_box]); c = (P.min(0)+P.max(0))/2; R = np.linalg.norm(P.max(0)-P.min(0))/2
    if foco: c, R = np.array(foco[0]), foco[1]
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; bg = [x for x in w.node_tree.nodes if x.type == 'BACKGROUND'][0]; bg.inputs[0].default_value = (*fondo, 1); bg.inputs[1].default_value = 1.6
    for nm, r, e, a in (('sol', (32, 14, 30), 4.2, .12), ('contra', (70, 0, 205), 1.2, .6)): d = bpy.data.lights.new('_'+nm, 'SUN'); d.energy = e; d.angle = a; q = bpy.data.objects.new('_'+nm, d); q.rotation_euler = [math.radians(x) for x in r]; s.collection.objects.link(q)
    cd = bpy.data.cameras.new('_c'); cd.lens = 70; cam = bpy.data.objects.new('_c', cd); s.collection.objects.link(cam); s.camera = cam; s.render.resolution_x = tam; s.render.resolution_y = int(tam*asp); s.cycles.samples = 40; s.cycles.use_denoising = True; s.view_settings.view_transform = 'AgX'; px = []; tmp = os.path.join(carpeta or FOTOS, f'_t{os.getpid()}.png')
    for az, el in vistas:
        a, e = math.radians(az), math.radians(el); v = Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e))); cam.location = Vector(c)+v*R*3.9/zoom; cam.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler(); s.render.filepath = tmp; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(tmp, check_existing=False); px.append(np.array(i.pixels[:], np.float32).reshape(i.size[1], i.size[0], 4)); bpy.data.images.remove(i)
    T = np.concatenate(px, 1); i = bpy.data.images.new('hoja', T.shape[1], T.shape[0]); i.pixels.foreach_set(T.ravel()); i.filepath_raw = os.path.join(carpeta or FOTOS, nom+'.png'); i.file_format = 'PNG'; i.save(); os.remove(tmp)
    for o in [o for o in bpy.data.objects if o.name.startswith('_')]: bpy.data.objects.remove(o)
    print('>> retrato', nom, flush=True)

# ---------- Piezas duras (equipo, herramientas, construcciones) ----------
def torno(id, perfil, c=(0, 0, 0), eje=(0, 0, 1), seg=48, sub=6):
    """Pieza torneada: perfil = [(radio, altura), ...] alrededor de un eje."""
    p = np.array(perfil, float); q = [p[0]]
    for a, b in zip(p[:-1], p[1:]): q += [a+(b-a)*k/sub for k in range(1, sub+1)]
    q = np.array(q); th = np.linspace(0, 2*math.pi, seg, endpoint=False); V = np.concatenate([np.stack([max(r, 1e-4)*np.cos(th), max(r, 1e-4)*np.sin(th), np.full(seg, h)], 1) for r, h in q]); n = len(q); F = _rejilla(n, seg, True)+[tuple(range(seg))[::-1], tuple(range((n-1)*seg, n*seg))]; R = Vector((0, 0, 1)).rotation_difference(Vector(eje)).to_matrix(); r = Parte(id, V@np.array(R).T+np.array(c), F, np.repeat(np.linspace(0, 1, n), seg), np.tile(th/(2*math.pi), n))
    if _vol(r) < 0: r.F = [f[::-1] for f in r.F]
    return r
def bloque(id, c, m, g=(0, 0, 0), p=7., seg=44):
    """Caja de cantos suaves (superelipsoide): c centro, m medias medidas, g giro."""
    b = bola(id, (0, 0, 0), 1., seg); V = b.V; k = (np.abs(V)**p).sum(1)**(1/p); b.V = ((V/k[:, None]*np.array(m))@rot(g).T+np.array(c)).astype(np.float32); return b
def aro(id, c, R, r, eje=(0, 0, 1), seg=48, e=(1, 1)):
    th = np.linspace(0, 2*math.pi, seg, endpoint=False); ph = np.linspace(0, 2*math.pi, 14, endpoint=False); V = np.concatenate([np.stack([(R*e[0]+r*np.cos(ph))*math.cos(t), (R*e[1]+r*np.cos(ph))*math.sin(t), r*np.sin(ph)], 1) for t in th]); m = 14; F = [(i*m+j, ((i+1) % seg)*m+j, ((i+1) % seg)*m+(j+1) % m, i*m+(j+1) % m) for i in range(seg) for j in range(m)]; M = np.array(Vector((0, 0, 1)).rotation_difference(Vector(eje)).to_matrix()); r_ = Parte(id, V@M.T+np.array(c), F, np.repeat(th/(2*math.pi), m), np.tile(ph/(2*math.pi), seg))
    if _vol(r_) < 0: r_.F = [f[::-1] for f in r_.F]
    return r_
def ligeros(nom, grupos, angulo=60, margen=.004, densidad=None):
    """Como ligero(), pero cada pieza alta trae su propio presupuesto de triángulos: [(objeto, triángulos), ...]. Marca de qué pieza salió cada vértice."""
    os_ = []
    for h, t in grupos:
        h.vertex_groups.clear(); g = h.vertex_groups.new(name='pz_'+h.name); g.add(list(range(len(h.data.vertices))), 1., 'REPLACE'); os_.append(ligero(nom+'_'+h.name, [h], t, angulo, margen))
    activar(*os_); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = nom; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
    if densidad: # más textura para la cara
        bpy.ops.object.mode_set(mode='OBJECT'); uv = o.data.uv_layers.active.data; gi = {g.index: g.name[3:] for g in o.vertex_groups}; vp = [gi[max(v.groups, key=lambda k: k.weight).group] for v in o.data.vertices]
        for l in o.data.loops: k = densidad.get(vp[l.vertex_index], 1.); uv[l.index].uv *= k
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(margin=margen, rotate=True, scale=True); bpy.ops.object.mode_set(mode='OBJECT'); o.data.shade_smooth(); return o
def piezas_de(o): # nombre de la pieza alta de donde salió cada vértice
    gi = {g.index: g.name[3:] for g in o.vertex_groups}; return np.array([gi[max(v.groups, key=lambda k: k.weight).group] for v in o.data.vertices])
def pesar(o, W): # W: {hueso: arreglo de pesos}
    o.vertex_groups.clear(); H = list(W); M = np.stack([W[h] for h in H], 1); k = np.argsort(-M, 1)[:, :4]; T = np.zeros_like(M); np.put_along_axis(T, k, np.take_along_axis(M, k, 1), 1); T /= T.sum(1, keepdims=True)+1e-9
    for j, h in enumerate(H):
        g = o.vertex_groups.new(name=h)
        for i in np.nonzero(T[:, j] > .01)[0]: g.add([int(i)], float(T[i, j]), 'REPLACE')
def animar2(a, nom, n, poses, paso_=2):
    """poses(u) -> {hueso: (rx, ry, rz)} en ejes del cuerpo (x = derecha-izquierda, y = atrás, z = arriba); con 6 valores, los últimos 3 son desplazamiento."""
    a.animation_data_create(); ac = bpy.data.actions.new(nom); a.animation_data.action = ac; antes = {}
    for f in range(0, n+1, paso_):
        for h, r in poses(f/n).items():
            p = a.pose.bones.get(h)
            if p is None: continue
            M = p.bone.matrix_local.to_3x3(); q = (M.inverted()@Euler([math.radians(x) for x in r[:3]], 'XYZ').to_matrix()@M).to_quaternion(); p.rotation_mode = 'QUATERNION'
            if h in antes and antes[h].dot(q) < 0: q.negate()
            antes[h] = q.copy(); p.rotation_quaternion = q; p.keyframe_insert('rotation_quaternion', frame=f)
            if len(r) > 3: p.location = M.inverted()@Vector(r[3:]); p.keyframe_insert('location', frame=f)
    t = a.animation_data.nla_tracks.new(); t.name = nom; t.strips.new(nom, 0, ac); a.animation_data.action = None
    for p in a.pose.bones: p.rotation_quaternion = (1, 0, 0, 0); p.location = (0, 0, 0)

# ---------- Hojas, redes y abanicos: mallas ligeras con el dibujo y el recorte en la textura ----------
def tejido(o, im):
    """im = {color (lineal o sRGB ya convertido), normal, orm} en numpy; el canal R del ORM es el recorte."""
    nom = o.name; T = im['color'].shape[0]; m, nd, l = _nodos(nom); m.use_backface_culling = False; b = [x for x in nd if x.type == 'BSDF_PRINCIPLED'][0]; o.data.materials.clear(); o.data.materials.append(m)
    def t(s, p): i = bpy.data.images.new(nom+'_'+s, T, T, is_data=s != 'color'); i.colorspace_settings.name = 'sRGB' if s == 'color' else 'Non-Color'; i.pixels.foreach_set(np.concatenate([np.clip(p, 0, 1), np.ones((T, T, 1))], 2).astype(np.float32).ravel()); i.pack(); k = nd.new('ShaderNodeTexImage'); k.image = i; return k.outputs[0]
    l.new(t('color', im['color']), b.inputs['Base Color']); q = nd.new('ShaderNodeNormalMap'); l.new(t('normal', im['normal']), q.inputs['Color']); l.new(q.outputs[0], b.inputs['Normal']); s = nd.new('ShaderNodeSeparateColor'); l.new(t('orm', im['orm']), s.inputs[0]); l.new(s.outputs[1], b.inputs['Roughness']); l.new(s.outputs[2], b.inputs['Metallic']); return o
def ruido2(T, k, s): # ruido plano que se repite sin costura
    r = np.random.default_rng(s); f = np.fft.fftfreq(T)*T; R = np.hypot(*np.meshgrid(f, f)); a = np.fft.ifft2(np.fft.fft2(r.normal(size=(T, T)))*np.exp(-((R-k)/(k*.5))**2)).real; return a/a.std()
def normal2(h, f): dx, dy = np.roll(h, -1, 1)-np.roll(h, 1, 1), np.roll(h, -1, 0)-np.roll(h, 1, 0); n = np.stack([-dx*f, -dy*f, np.ones_like(h)], 2); return n/np.linalg.norm(n, axis=2, keepdims=True)*.5+.5
def malla_uv(nom, V, F, UV):
    me = bpy.data.meshes.new(nom); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); u = me.uv_layers.new(name='UVMap'); [setattr(u.data[l.index], 'uv', tuple(map(float, UV[l.vertex_index]))) for l in me.loops]; o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); me.shade_smooth(); return o
class Tiras: # junta tiras de hoja (y tubos) en una sola malla con su pedazo de textura
    def __init__(s): s.V, s.F, s.U = [], [], []
    def hoja(s, C, X, W, uv, n=None): # C centros, X dirección del ancho, W medio ancho, uv = (u0, u1, v0, v1)
        k0 = len(s.V); n = len(C)
        for i in range(n): t = i/(n-1); s.V += [C[i]-X[i]*W[i], C[i]+X[i]*W[i]]; v = uv[2]+(uv[3]-uv[2])*t; s.U += [(uv[0], v), (uv[1], v)]
        s.F += [(k0+2*i, k0+2*i+1, k0+2*i+3, k0+2*i+2) for i in range(n-1)]
    def tubo(s, C, R, uv, seg=6):
        k0 = len(s.V); n = len(C); T = np.gradient(np.array(C), axis=0); T /= np.linalg.norm(T, axis=1)[:, None]+1e-9
        for i in range(n):
            x = np.cross(T[i], [0, 1., .01]); x /= np.linalg.norm(x); y = np.cross(T[i], x)
            for j in range(seg+1): a = 2*math.pi*j/seg; s.V.append(C[i]+(x*math.cos(a)+y*math.sin(a))*R[i]); s.U.append((uv[0]+(uv[1]-uv[0])*j/seg, uv[2]+(uv[3]-uv[2])*i/(n-1)))
        s.F += [(k0+i*(seg+1)+j, k0+i*(seg+1)+j+1, k0+(i+1)*(seg+1)+j+1, k0+(i+1)*(seg+1)+j) for i in range(n-1) for j in range(seg)]
    def malla(s, nom): return malla_uv(nom, s.V, s.F, s.U)
