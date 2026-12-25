"""Taller de modelado: formas fusionadas (campos de distancia) -> malla suave -> textura pintada -> .glb
Frente del modelo = -Y en Blender (queda +Z en Godot). Unidades en metros."""
import bpy, numpy as np, math, os, sys, time
from mathutils import Euler, Matrix, Vector
AQUI = os.path.dirname(os.path.abspath(__file__)); SALIDA = os.path.join(AQUI, '..', 'app', 'modelos'); FOTOS = os.path.join(AQUI, 'vistas')
os.makedirs(SALIDA, exist_ok=True); os.makedirs(FOTOS, exist_ok=True)

def lin(h):
    c = np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], np.float32)/255
    return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4).astype(np.float32)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055)
def rot(r): return np.array(Euler([math.radians(a) for a in r], 'XYZ').to_matrix(), np.float32)
def mezcla(a, b, t): return a+(b-a)*t[:, None]
def paso(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def _h(i, j, k): n = np.sin(i*127.1+j*311.7+k*74.7)*43758.5453; return n-np.floor(n)
def ruido(P, f=1.):
    q = P*f; i = np.floor(q); u = q-i; u = u*u*(3-2*u); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r+_h(i[:, 0]+a, i[:, 1]+b, i[:, 2]+c)*np.abs(1-a-u[:, 0])*np.abs(1-b-u[:, 1])*np.abs(1-c-u[:, 2])
    return r

# ---------- Formas ----------
class F:
    """Una forma: distancia, caja que ocupa, color (hex o función de los puntos), fusión k y hueso."""
    def __init__(s, d, lo, hi, color='#ffffff', k=.05, hueso=None, resta=False, solo_color=False): s.d, s.lo, s.hi, s.color, s.k, s.hueso, s.resta, s.solo = d, np.array(lo, np.float32), np.array(hi, np.float32), color, k, hueso, resta, solo_color
def elip(c, r, g=(0, 0, 0), **o):
    c = np.array(c, np.float32); r = np.array(r if hasattr(r, '__len__') else (r,)*3, np.float32); M = rot(g)
    def d(P): q = (P-c)@M; a = np.linalg.norm(q/r, axis=1); b = np.linalg.norm(q/(r*r), axis=1)+1e-9; return np.where(a < 1e-4, -r.min(), a*(a-1)/b)
    e = np.sqrt(((M*r)**2).sum(1)); return F(d, c-e, c+e, **o)
def caja(c, m, r=.03, g=(0, 0, 0), **o):
    c = np.array(c, np.float32); m = np.array(m, np.float32); M = rot(g)
    def d(P): q = np.abs((P-c)@M)-(m-r); return np.linalg.norm(np.maximum(q, 0), axis=1)+np.minimum(q.max(1), 0)-r
    e = (np.abs(M)*m).sum(1); return F(d, c-e, c+e, **o)
def cil(c, R, h, r=.02, g=(0, 0, 0), **o):
    c = np.array(c, np.float32); M = rot(g)
    def d(P): q = (P-c)@M; a = np.hypot(q[:, 0], q[:, 1])-(R-r); b = np.abs(q[:, 2])-(h-r); return np.hypot(np.maximum(a, 0), np.maximum(b, 0))+np.minimum(np.maximum(a, b), 0)-r
    e = (np.abs(M)*np.array([R, R, h])).sum(1); return F(d, c-e, c+e, **o)
def toro(c, R, r, g=(0, 0, 0), e=(1, 1, 1), **o):
    c = np.array(c, np.float32); M = rot(g); e = np.array(e, np.float32)
    def d(P): q = ((P-c)@M)/e; return np.hypot(np.hypot(q[:, 0], q[:, 1])-R, q[:, 2])-r
    b = (np.abs(M)*np.array([(R+r)*e[0], (R+r)*e[1], r*e[2]])).sum(1); return F(d, c-b, c+b, **o)
def curva(pts, rad, n=6, aplana=None, **o):
    """Tubo suave que pasa por los puntos, con radio variable."""
    p = np.array(pts, np.float32); r = np.array(rad if hasattr(rad, '__len__') else [rad]*len(p), np.float32); Q = np.concatenate([p, r[:, None]], 1); E = np.concatenate([[2*Q[0]-Q[1]], Q, [2*Q[-1]-Q[-2]]]); S = []
    for i in range(1, len(E)-2):
        for t in np.linspace(0, 1, n, endpoint=False): a, b, c, e = E[i-1:i+3]; S.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-e)*t*t+(3*b-a-3*c+e)*t**3))
    S = np.array(S+[E[-2]], np.float32); S[:, 3] = np.maximum(S[:, 3], .002)
    def d(P):
        m = np.full(len(P), 9., np.float32)
        for a, b in zip(S[:-1], S[1:]):
            v = b[:3]-a[:3]; t = np.clip(((P-a[:3])@v)/(v@v+1e-9), 0, 1); m = np.minimum(m, np.linalg.norm(P-a[:3]-t[:, None]*v, axis=1)-(a[3]+(b[3]-a[3])*t))
        return m
    return F(d, (S[:, :3]-S[:, 3:]).min(0), (S[:, :3]+S[:, 3:]).max(0), **o)
def espejo(f):
    """Copia una forma al otro lado (x -> -x) y cambia el hueso .L por .R"""
    s = np.array([-1, 1, 1], np.float32); c = f.color
    return F(lambda P: f.d(P*s), [-f.hi[0], f.lo[1], f.lo[2]], [-f.lo[0], f.hi[1], f.hi[2]], (lambda P: c(P*s)) if callable(c) else c, f.k, f.hueso.replace('.L', '.R') if f.hueso else None, f.resta, f.solo)
def tinta(f, extra=.007, color=None):
    """Repasa el color de una forma ya puesta, para que el borde quede limpio."""
    return F(lambda P: f.d(P)-extra, f.lo, f.hi, color or f.color, solo_color=True)
def _une(a, b, k): h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k*.25
def campo(fs, P):
    r = np.full(len(P), 9., np.float32)
    for f in fs:
        if f.solo: continue
        d = f.d(P); r = -_une(-r, d, max(f.k, 1e-3)) if f.resta else _une(r, d, max(f.k, 1e-3))
    return r

# ---------- Malla ----------
def mallar(fs, vox):
    so = [f for f in fs if not f.solo and not f.resta]; lo = np.min([f.lo for f in so], 0)-vox*4; hi = np.max([f.hi for f in so], 0)+vox*4; n = np.ceil((hi-lo)/vox).astype(int)+1
    G = np.full(n, 1., np.float32); ej = [lo[i]+np.arange(n[i], dtype=np.float32)*vox for i in range(3)]
    for f in fs:
        if f.solo: continue
        m = f.k+vox*3; a = np.clip(np.floor((f.lo-m-lo)/vox).astype(int), 0, n); b = np.clip(np.ceil((f.hi+m-lo)/vox).astype(int)+1, 0, n)
        if (b <= a).any(): continue
        X = np.stack(np.meshgrid(*[ej[i][a[i]:b[i]] for i in range(3)], indexing='ij'), -1); d = f.d(X.reshape(-1, 3)).reshape(X.shape[:3]); s = tuple(slice(a[i], b[i]) for i in range(3)); k = max(f.k, 1e-3)
        G[s] = -_une(-G[s], d, k) if f.resta else _une(G[s], d, k)
    D = G < 0; cu = sum(D[i:n[0]-1+i, j:n[1]-1+j, k:n[2]-1+k].astype(np.int8) for i in (0, 1) for j in (0, 1) for k in (0, 1)); C = np.argwhere((cu > 0) & (cu < 8)); idx = np.full(cu.shape, -1, np.int64); idx[tuple(C.T)] = np.arange(len(C)); su = np.zeros((len(C), 3)); ct = np.zeros(len(C))
    co = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for a in co:
        for e in range(3):
            if a[e]: continue
            b = list(a); b[e] = 1; u = G[tuple((C+a).T)]; v = G[tuple((C+b).T)]; m = (u < 0) != (v < 0); t = np.where(m, u/(u-v+1e-12), 0); q = np.tile(np.array(a, float), (len(C), 1)); q[:, e] = t; su[m] += q[m]; ct += m
    V = (lo+(C+su/ct[:, None])*vox).astype(np.float32); caras = []
    for e in range(3):
        o1, o2 = (e+1) % 3, (e+2) % 3; s0 = [slice(None)]*3; s1 = [slice(None)]*3; s0[e] = slice(0, -1); s1[e] = slice(1, None); A = D[tuple(s0)]; B = D[tuple(s1)]; I = np.argwhere(A != B); I = I[(I[:, o1] > 0) & (I[:, o2] > 0) & (I[:, o1] < n[o1]-1) & (I[:, o2] < n[o2]-1)]; q = []
        for x, y in ((1, 1), (0, 1), (0, 0), (1, 0)): J = I.copy(); J[:, o1] -= x; J[:, o2] -= y; q.append(idx[tuple(J.T)])
        q = np.stack(q, 1); f = A[tuple(I.T)]; q[~f] = q[~f][:, ::-1]; caras.append(q)
    for _ in range(3): V -= normales(fs, V, vox*.5)*np.clip(campo(fs, V), -vox*.5, vox*.5)[:, None]
    return V, np.concatenate(caras)
def normales(fs, V, e=.004):
    g = np.stack([campo(fs, V+np.eye(3, dtype=np.float32)[i]*e)-campo(fs, V-np.eye(3, dtype=np.float32)[i]*e) for i in range(3)], 1); return g/(np.linalg.norm(g, axis=1, keepdims=True)+1e-9)
def pesos(fs, V, tau, por): # reparto suave entre formas, para color o huesos
    D = np.stack([f.d(V) for f in fs], 1); W = np.exp(-np.clip((D-D.min(1, keepdims=True))/tau, 0, 40)); return W/W.sum(1, keepdims=True)
def pintar(fs, V, vox, manchas=.07):
    so = [f for f in fs if not f.resta and not f.solo]; W = pesos(so, V, vox*.45, None); C = np.zeros((len(V), 3), np.float32)
    for i, f in enumerate(so): C += W[:, i:i+1]*(f.color(V) if callable(f.color) else lin(f.color))
    for f in fs:
        if f.solo: C = mezcla(C, f.color(V) if callable(f.color) else np.tile(lin(f.color), (len(V), 1)), 1-paso(-vox*.6, vox*.6, f.d(V)))
    N = normales(fs, V); C *= (1+manchas*(ruido(V, 7)+.5*ruido(V, 19)-.75))[:, None]; C *= (.9+.16*paso(-.8, .9, N[:, 2]))[:, None]; return np.clip(C, 0, 1)

# ---------- Blender ----------
def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 24; s.cycles.device = 'CPU'; s.view_settings.view_transform = 'Standard'
def objeto(nom, V, Q, col=None):
    m = bpy.data.meshes.new(nom); m.from_pydata(V.tolist(), [], Q.tolist()); m.update(); o = bpy.data.objects.new(nom, m); bpy.context.collection.objects.link(o); m.shade_smooth()
    if col is not None: a = m.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([col, np.ones((len(col), 1), np.float32)], 1).ravel())
    return o
def activar(*os_):
    bpy.ops.object.select_all(action='DESELECT')
    for o in os_: o.select_set(True)
    bpy.context.view_layer.objects.active = os_[-1]
def _nodos(nom): m = bpy.data.materials.new(nom); m.use_nodes = True; return m, m.node_tree.nodes, m.node_tree.links
def esculpir(nom, fs, vox=.014, tris=6000, tex=1024, huesos=None, rug=.55, ao=.55, manchas=.07, normal=True):
    """Todo el proceso para una pieza. Devuelve el objeto ligero ya texturizado."""
    t0 = time.time(); V, Q = mallar(fs, vox); alto = objeto(nom+'_alto', V, Q, pintar(fs, V, vox, manchas))
    bajo = alto.copy(); bajo.data = alto.data.copy(); bajo.name = nom; bajo.data.name = nom; bpy.context.collection.objects.link(bajo); bajo.data.color_attributes.remove(bajo.data.color_attributes[0]); activar(bajo)
    d = bajo.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, tris/(len(Q)*2)); bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.006); bpy.ops.object.mode_set(mode='OBJECT'); bajo.data.shade_smooth()
    m, n, l = _nodos('hi'); n.clear(); a = n.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; e = n.new('ShaderNodeEmission'); s = n.new('ShaderNodeOutputMaterial'); l.new(a.outputs[0], e.inputs[0]); l.new(e.outputs[0], s.inputs[0]); alto.data.materials.clear(); alto.data.materials.append(m)
    mat, n, l = _nodos(nom); b = n['Principled BSDF'] if 'Principled BSDF' in n else [x for x in n if x.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Roughness'].default_value = rug; it = n.new('ShaderNodeTexImage'); bajo.data.materials.clear(); bajo.data.materials.append(mat); img = {}
    r = bpy.context.scene.render.bake; r.use_selected_to_active = True; r.cage_extrusion = vox*3; r.max_ray_distance = vox*8; r.margin = 8
    for tipo in ['EMIT', 'AO']+(['NORMAL'] if normal else []):
        i = bpy.data.images.new(f'{nom}_{tipo}', tex, tex, float_buffer=True, is_data=tipo == 'NORMAL'); i.colorspace_settings.name = 'Non-Color' if tipo != 'EMIT' else i.colorspace_settings.name; it.image = i; n.active = it; activar(alto, bajo); bpy.context.scene.cycles.samples = {'EMIT': 4, 'AO': 40, 'NORMAL': 4}[tipo]; bpy.ops.object.bake(type=tipo); img[tipo] = np.array(i.pixels[:], np.float32).reshape(-1, 4)
    c = img['EMIT'][:, :3].copy(); o = img['AO'][:, :1].copy(); hueco = (c.sum(1) < 1e-3).reshape(tex, tex); C = c.reshape(tex, tex, 3); O = o.reshape(tex, tex, 1)
    for _ in range(14): # rellena los puntos que el horneado no alcanzó
        if not hueco.any(): break
        su = np.zeros_like(C); so_ = np.zeros_like(O); ct = np.zeros((tex, tex, 1), np.float32)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): v = np.roll(~hueco, (dx, dy), (0, 1))[..., None]; su += np.roll(C, (dx, dy), (0, 1))*v; so_ += np.roll(O, (dx, dy), (0, 1))*v; ct += v
        m = hueco & (ct[..., 0] > 0); C[m] = (su/np.maximum(ct, 1))[m]; O[m] = (so_/np.maximum(ct, 1))[m]; hueco &= ~m
    c = C.reshape(-1, 3); o = O.reshape(-1, 1); o = np.clip(o, 0, 1); tinte = c**1.35*np.array([.62, .6, .78], np.float32); c = c*(1-ao*(1-o))+tinte*ao*(1-o)*.6
    def guarda(suf, px, cs): i = bpy.data.images.new(nom+suf, tex, tex, is_data=cs == 'Non-Color'); i.colorspace_settings.name = cs; i.pixels.foreach_set(np.concatenate([px, np.ones((len(px), 1), np.float32)], 1).astype(np.float32).ravel()); i.pack(); return i
    it.image = guarda('_color', srgb(c), 'sRGB'); l.new(it.outputs[0], b.inputs['Base Color'])
    if normal: j = n.new('ShaderNodeTexImage'); j.image = guarda('_normal', img['NORMAL'][:, :3], 'Non-Color'); nm = n.new('ShaderNodeNormalMap'); l.new(j.outputs[0], nm.inputs['Color']); l.new(nm.outputs[0], b.inputs['Normal'])
    bpy.data.objects.remove(alto)
    if huesos: esqueleto(bajo, fs, huesos)
    print(f'>> {nom}: {len(Q)*2} -> {len(bajo.data.loop_triangles) or sum(len(p.vertices)-2 for p in bajo.data.polygons)} triángulos, {time.time()-t0:.0f} s', flush=True); return bajo
def esqueleto(o, fs, huesos, tau=.05):
    """huesos: {nombre: (cabeza, cola, padre)}"""
    ar = bpy.data.armatures.new('Esqueleto'); a = bpy.data.objects.new('Esqueleto', ar); bpy.context.collection.objects.link(a); activar(a); bpy.ops.object.mode_set(mode='EDIT')
    for h, (c, k, p) in huesos.items(): b = ar.edit_bones.new(h); b.head, b.tail = c, k; b.parent = ar.edit_bones.get(p) if p else None; b.roll = 0
    bpy.ops.object.mode_set(mode='OBJECT'); so = [f for f in fs if f.hueso and not f.resta and not f.solo]; V = np.array([v.co for v in o.data.vertices], np.float32); W = pesos(so, V, tau, None)
    for h in huesos:
        w = sum((W[:, i] for i, f in enumerate(so) if f.hueso == h), np.zeros(len(V))); g = o.vertex_groups.new(name=h)
        for i in np.nonzero(w > .02)[0]: g.add([int(i)], float(w[i]), 'REPLACE')
    o.parent = a; m = o.modifiers.new('Esqueleto', 'ARMATURE'); m.object = a
def animar(nom, n, poses):
    """poses(u) -> {hueso: (rx,ry,rz en grados)} o con ('loc',x,y,z). u va de 0 a 1 y el ciclo cierra solo."""
    a = bpy.data.objects['Esqueleto']; a.animation_data_create(); ac = bpy.data.actions.new(nom); a.animation_data.action = ac
    for f in range(0, n+1, 2):
        for h, r in poses(f/n).items():
            p = a.pose.bones[h]; p.rotation_mode = 'XYZ'; p.rotation_euler = [math.radians(x) for x in r[:3]]; p.keyframe_insert('rotation_euler', frame=f)
            if len(r) > 3: p.location = r[3:]; p.keyframe_insert('location', frame=f)
    t = a.animation_data.nla_tracks.new(); t.name = nom; t.strips.new(nom, 0, ac); a.animation_data.action = None
    for p in a.pose.bones: p.rotation_euler = (0, 0, 0); p.location = (0, 0, 0)
def exportar(nom, *os_, anim=False, jpg=False):
    bpy.ops.object.select_all(action='DESELECT'); os_ = os_ or [o for o in bpy.data.objects if o.type in ('MESH', 'ARMATURE')]
    for o in os_: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(SALIDA, nom+'.glb'), export_format='GLB', use_selection=True, export_animations=anim, export_yup=True, export_image_format='JPEG' if jpg else 'AUTO', **({'export_jpeg_quality': 93} if jpg else {}), **({'export_animation_mode': 'NLA_TRACKS'} if anim else {})); print('>> glb', nom, os.path.getsize(os.path.join(SALIDA, nom+'.glb'))//1024, 'KB', flush=True)
def guardar(nom): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, nom+'.blend'), compress=True)
def foto(nom, vistas=((35, 14), (180, 12), (90, 6)), zoom=1., tam=560, cuadro=None):
    """Renderiza varias vistas en una sola imagen."""
    s = bpy.context.scene; os_ = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('_')]; P = np.array([o.matrix_world@Vector(c) for o in os_ for c in o.bound_box]); c = (P.min(0)+P.max(0))/2; R = np.linalg.norm(P.max(0)-P.min(0))/2
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; bg = [x for x in w.node_tree.nodes if x.type == 'BACKGROUND']; bg = bg[0] if bg else w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (.17, .5, .58, 1); bg.inputs[1].default_value = .9
    for nm, r, e, a in (('sol', (45, 10, 30), 3.4, .25), ('contra', (60, 0, 200), 1.8, .4)): d = bpy.data.lights.new('_'+nm, 'SUN'); d.energy = e; d.angle = a; q = bpy.data.objects.new('_'+nm, d); q.rotation_euler = [math.radians(x) for x in r]; s.collection.objects.link(q)
    cd = bpy.data.cameras.new('_c'); cd.lens = 60; cam = bpy.data.objects.new('_c', cd); s.collection.objects.link(cam); s.camera = cam; s.render.resolution_x = s.render.resolution_y = tam; s.cycles.samples = 40; s.cycles.use_denoising = False; px = []
    if cuadro is not None: s.frame_set(cuadro)
    for az, el in vistas:
        a, e = math.radians(az), math.radians(el); v = Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e))); cam.location = Vector(c)+v*R*3.5/zoom; cam.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler(); s.render.filepath = os.path.join(FOTOS, f'_t{os.getpid()}.png'); bpy.ops.render.render(write_still=True); i = bpy.data.images.load(s.render.filepath, check_existing=False); px.append(np.array(i.pixels[:], np.float32).reshape(tam, tam, 4)); bpy.data.images.remove(i)
    T = np.concatenate(px, 1); i = bpy.data.images.new('hoja', T.shape[1], tam); i.pixels.foreach_set(T.ravel()); i.filepath_raw = os.path.join(FOTOS, nom+'.png'); i.file_format = 'PNG'; i.save(); os.remove(os.path.join(FOTOS, f'_t{os.getpid()}.png'))
    for o in [o for o in bpy.data.objects if o.name.startswith('_')]: bpy.data.objects.remove(o)
    print('>> foto', nom, flush=True)
