"""Montones, balsas flotantes y muros de basura: las piezas reales caen con física y se hornean en una sola malla.
Uso: blender -b -P blender/montones_real.py -- monton balsa muro_basura"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from realista import *
from realista import _verts
from acervo import envejecer
MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'modelos'); BASE = {}
def cargar(n):
    if n not in BASE:
        an = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(MOD, n+'.glb')); nu = [o for o in bpy.data.objects if o not in an]; o = [x for x in nu if x.type == 'MESH'][0]; w = o.matrix_world.copy(); o.parent = None; o.data.transform(w); o.matrix_world = Matrix.Identity(4); o.name = 'base_'+n; o.hide_render = True; [bpy.data.objects.remove(x) for x in nu if x != o]; V = _verts(o); o.data.transform(Matrix.Translation(-Vector(((V.min(0)+V.max(0))/2).tolist()))); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); BASE[n] = o; bpy.context.collection.objects.unlink(o)
    return BASE[n]
def copia(n, p, g, e): b = cargar(n); o = bpy.data.objects.new(f'p_{n}', b.data); bpy.context.collection.objects.link(o); o.location = p; o.rotation_euler = g; o.scale = (e, e, e); return o
def cuerpo(o, tipo='ACTIVE', forma='CONVEX_HULL', masa=1.): activar(o); bpy.ops.rigidbody.object_add(type=tipo); r = o.rigid_body; r.collision_shape = forma; r.mass = masa; r.friction = .85; r.restitution = .02; r.use_margin = True; r.collision_margin = .004; r.linear_damping = .25; r.angular_damping = .5
def pared(c, m): bpy.ops.mesh.primitive_cube_add(size=2, location=c, scale=m); o = bpy.context.object; o.name = '_pared'; cuerpo(o, 'PASSIVE', 'BOX'); return o
def caer(lista, semilla, sitio, paredes, cuadros=150, base=None, cabe=None):
    """lista = [(modelo, escala)]; sitio(k, azar) -> posición de salida. Devuelve las piezas ya quietas."""
    az = np.random.default_rng(semilla); s = bpy.context.scene; bpy.ops.rigidbody.world_add(); s.rigidbody_world.time_scale = 1.6; s.rigidbody_world.substeps_per_frame = 8; s.frame_end = 400; s.rigidbody_world.point_cache.frame_end = 400
    for c, m, *g in paredes: w = pared(c, m); w.rotation_euler = (0, 0, g[0] if g else 0)
    if base: cuerpo(base, 'PASSIVE', 'MESH')
    P = []
    for k, (n, e) in enumerate(lista): o = copia(n, sitio(k, az), az.random(3)*6.28, e*(.92+.16*az.random())); bpy.context.view_layer.update(); cuerpo(o, masa=max(.2, float(np.prod(np.maximum(o.dimensions, .05)))*40)); P.append(o)
    for f in range(1, cuadros+1): s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); M = [o.evaluated_get(dg).matrix_world.copy() for o in P]
    for o in [x for x in bpy.data.objects if x.name.startswith('_pared')]: bpy.data.objects.remove(o)
    bpy.ops.rigidbody.world_remove()
    for o, m in zip(P, M): o.matrix_world = m
    fuera = [o for o in P if cabe and not cabe(*o.matrix_world.translation)]
    for o in fuera: bpy.data.objects.remove(o)
    print(f'>> {len(fuera)} piezas se salieron y se quitan'); bpy.context.view_layer.update(); return [o for o in P if o not in fuera]
def juntar(nom, P, extra, tris, tex, orm, peso=lambda o: 1., muestras=12, jaula=.03):
    g = []; T = 0; A_ = [max(.04, float(sum(sorted(o.dimensions)[1:])))*peso(o) for o in P]; S_ = sum(A_)
    for o in P: o.data = o.data.copy(); o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    for o, a in zip(P, A_): g.append((o, int(max(60, min(tris*a/S_, sum(len(p.vertices)-2 for p in o.data.polygons)*.95)))))
    l = ligeros(nom, [(o, t) for o, t in g]+extra, angulo=66, margen=.002); hornear(l, P+[e for e, _ in extra], tex, jaula=jaula, ao=.75, orm=orm, muestras=muestras, dist=.7); return l
def limo_base(r, h, s=3): # lodo que se junta debajo
    b = bola('lodo', (0, 0, -.05), (r, r*.92, h), 110); b.V *= (1+.35*(fbm(b.V+s, 1.4, 4)-.5))[:, None]; b.V[:, 2] = np.where(b.V[:, 2] < 0, b.V[:, 2]*1.6, b.V[:, 2])
    def pinta(q): g = fbm(q.P, 6, 5); c = np.tile(np.float32([.115, .098, .066]), (len(q.P), 1)); c = c*(.55+.9*g)[:, None]; return c, .93, 0, .05*(g-.5)
    return alto('lodo', [b], .03, pinta, suave=1)
def monton():
    L = [('barril_oxido', 1.15), ('llanta', 1.25), ('llanta', 1.1), ('caja_rejas', 1.2), ('silla_playa', 1.1), ('bidon', 1.3), ('barril_marino', 1.05), ('bolsa_negra', 1.3), ('bolsa_negra', 1.15), ('caja_unicel', 1.1), ('galon', 1.4), ('bolsa', 1.15), ('garrafa', 1.3), ('botella', 1.3), ('botella', 1.2), ('limpiador', 1.3), ('caja_leche', 1.1), ('boya_rota', 1.), ('bota', 1.2), ('lata_aceite', 1.3), ('botella_vidrio', 1.3), ('botella', 1.35), ('tubo_pvc', 1.3), ('bateria', 1.), ('bolsa', 1.), ('aerosol', 1.4), ('lata', 1.4), ('chancla', 1.4), ('vaso_cafe', 1.4), ('cloro', 1.3), ('bidon_metal', 1.2), ('zapato', 1.3), ('botella', 1.3), ('lata', 1.5), ('bolsa_negra', 1.1), ('pato_hule', 1.2)]
    e = limo_base(1.45, .80); R = 1.95; muros = [((math.cos(a)*(R+.5), math.sin(a)*(R+.5), 4), (.5, 1.1, 5), a) for a in np.linspace(0, 2*math.pi, 10, endpoint=False)]
    P = caer(L, 5, lambda k, a: (a.normal()*.55, a.normal()*.50, 1.3+k*.38), [((0, 0, -.5), (6, 6, .5))]+muros, base=e, cabe=lambda x, y, z: math.hypot(x, y) < 2.1 and z > -.1); l = juntar('monton', P, [(e, 320)], 6400, 2048, 1024); return l, 2
def balsa():
    L = [('caja_unicel', 1.25), ('bolsa', 1.3), ('bolsa_negra', 1.2), ('garrafa', 1.4), ('galon', 1.5), ('boya_rota', 1.), ('salvavidas', 1.05), ('caja_rejas', 1.1), ('chaleco', 1.05), ('barril_azul', 1.05), ('bidon', 1.3)]+[('botella', 1.4), ('vaso_cafe', 1.4), ('limpiador', 1.4), ('chancla', 1.5), ('botella', 1.3), ('cloro', 1.4), ('caja_carton', 1.), ('bolsa', 1.1), ('botella', 1.45), ('pato_hule', 1.2), ('caja_leche', 1.)]*2
    P = caer(L, 8, lambda k, a: ((a.random()-.5)*3.2, (a.random()-.5)*2.4, .5+k*.33), [((0, 0, -.5), (9, 9, .5)), ((3.7, 0, 5), (1., 9, 12)), ((-3.7, 0, 5), (1., 9, 12)), ((0, 3.1, 5), (9, 1., 12)), ((0, -3.1, 5), (9, 1., 12))], cabe=lambda x, y, z: abs(x) < 2.9 and abs(y) < 2.3 and z > -.1); az = np.random.default_rng(1)
    for o in P: # cada cosa flota según lo que pesa
        V = np.array([o.matrix_world@Vector(c) for c in o.bound_box]); z = (V[:, 2].min()+V[:, 2].max())/2; alto_ = V[:, 2].max()-V[:, 2].min(); o.matrix_world = Matrix.Translation((0, 0, -z*.80-alto_*(.10+.22*az.random())))@o.matrix_world
    bpy.context.view_layer.update(); l = juntar('balsa', P, [], 5200, 2048, 1024); return l, None
def muro_basura():
    G = [('barril_oxido', 1.5), ('llanta', 1.7), ('caja_rejas', 1.6), ('barril_marino', 1.5), ('llanta', 1.6), ('bote_basura', 1.4), ('barril_azul', 1.5), ('silla_playa', 1.5), ('tronco', .95), ('caja_leche', 1.6), ('bolsa_negra', 1.9), ('tanque_gas', 1.6), ('rin', 1.7), ('bidon', 1.9), ('ancla_oxidada', 1.5)]; C = [('bolsa_negra', 1.6), ('bidon_metal', 1.6), ('caja_unicel', 1.5), ('garrafa', 1.8), ('tubo_pvc', 1.7), ('boya_rota', 1.4), ('bolsa', 1.6), ('galon', 1.8)]
    b = bola('lodo', (0, .1, 1.5), (3.8, .42, 2.0), 130); b.V *= (1+.18*(fbm(b.V, .9, 4)-.5))[:, None]
    def pinta(q): g = fbm(q.P, 4, 5); return np.tile(np.float32([.075, .066, .045]), (len(q.P), 1))*(.5+1.0*g)[:, None], .95, 0, .09*(g-.5)
    e = alto('lodo', [b], .05, pinta, suave=1); L = [x for k in range(4) for x in G+C]; P = caer(L, 12, lambda k, a: ((a.random()-.5)*7.0, (1 if k % 2 else -1)*(.75+.5*a.random()), .9+(k//5)*1.0), [((0, 0, -.5), (8, 6, .5)), ((0, 2.85, 9), (8, 1., 12)), ((0, -2.85, 9), (8, 1., 12)), ((5.2, 0, 9), (1., 6, 12)), ((-5.2, 0, 9), (1., 6, 12))], cuadros=170, base=e, cabe=lambda x, y, z: abs(x) < 4.2 and abs(y) < 2. and -.1 < z < 4.6)
    l = juntar('muro_basura', P, [(e, 500)], 11000, 2048, 1024, jaula=.045); return l, None
if __name__ == '__main__':
    for n in sys.argv[sys.argv.index('--')+1:]:
        limpiar(); BASE.clear(); t0 = time.time(); o, _ = globals()[n](); [bpy.data.objects.remove(x) for x in list(bpy.data.objects) if x != o]; V = _verts(o); print('>> caja', n, np.round(V.min(0), 2), np.round(V.max(0), 2)); o.data.transform(Matrix.Translation((-float(V[:, 0].min()+V[:, 0].max())/2, -float(V[:, 1].min()+V[:, 1].max())/2, 0)))
        if not os.environ.get('PRUEBA'): exportar(n, o, jpg=True)
        if os.environ.get('FOTO'): retrato(n, ((35, 18), (200, 35)), tam=620, asp=.8, carpeta=os.environ['FOTO'])
        print(f'>> {n} listo {time.time()-t0:.0f} s', flush=True)
