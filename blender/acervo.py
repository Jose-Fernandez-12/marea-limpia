"""Objetos escaneados de Poly Haven (CC0) preparados para el teléfono: se reducen, se envejecen bajo el mar
(algas, limo, percebes, color comido por el sol) y se hornean en una sola malla con un solo material.
Uso: RECURSOS=carpeta blender -b -P blender/acervo.py -- nombre...   (ver blender/RECURSOS.md)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from realista import *
from realista import _nodos, _verts
from mathutils.bvhtree import BVHTree
REC = os.environ.get('RECURSOS', '')
# nombre: recurso, piezas (None = todas), triángulos, textura, tamaño mayor en metros, giro, algas, percebes, desteñido
A = dict
OBJ = {
 'llanta': A(ph='old_tyre', t=1300, x=512, m=.98, g=(90, 0, 0), alga=.75, perc=26),
 'barril_oxido': A(ph='Barrel_01', t=1300, x=1024, m=1.12, alga=.45, perc=20), 'barril_azul': A(ph='Barrel_02', t=1200, x=512, m=1.10, alga=.40, perc=14), 'barril_marino': A(ph='barrel_03', t=1100, x=512, m=1.12, alga=.65, perc=30),
 'bidon': A(ph='plastic_jerrycan', t=1400, x=512, m=.62, alga=.35, perc=8), 'bidon_metal': A(ph='metal_jerrycan', t=1500, x=512, m=.72, alga=.40, perc=10), 'galon': A(ph='plastic_bottle_gallon', t=1200, x=512, m=.52, alga=.22, perc=4), 'garrafa': A(ph='multi_cleaner_5_litre', t=1300, x=512, m=.56, alga=.25, perc=5), 'lata_aceite': A(ph='oil_tin', t=900, x=512, m=.46, alga=.45, perc=6),
 'limpiador': A(ph='multi_cleaner_bottle', p='multi_cleaner_bottle', exacto=1, t=900, x=512, m=.48, alga=.18, perc=3), 'cloro': A(ph='bleach_bottle', t=900, x=512, m=.52, alga=.18, perc=3), 'aerosol': A(ph='spray_paint_bottles', p='dirty', t=700, x=512, m=.42, alga=.15, perc=2), 'lata': A(ph='can_rusted', t=900, x=512, m=.36, alga=.25, perc=5), 'conserva': A(ph='russian_food_cans_01', p='can_', t=700, x=512, m=.34, junto=1, alga=.25, perc=3),
 'caja_rejas': A(ph='plastic_crate_02', t=1900, x=512, m=.78, alga=.35, perc=10), 'caja_leche': A(ph='plastic_crate_01', t=2200, x=512, m=.70, alga=.40, perc=10), 'caja_carton': A(ph='cardboard_box_01', t=700, x=512, m=.74, alga=.30, perc=0),
 'silla_playa': A(ph='plastic_monobloc_chair_01', t=1500, x=512, m=1.0, alga=.55, perc=0), 'tanque_gas': A(ph='propane_tank', t=1500, x=512, m=.86, alga=.45, perc=16), 'bota': A(ph='rubber_boots', p='rubber_boots_dirty_l', t=900, x=512, m=.56, alga=.45, perc=4), 'pato_hule': A(ph='rubber_duck_toy', t=800, x=512, m=.40, alga=.12, perc=0), 'rin': A(ph='rusted_wheel_rim_01', t=1500, x=512, m=.72, g=(90, 0, 0), alga=.35, perc=8), 'bolsa_negra': A(ph='trashbag', t=1100, x=512, m=.82, alga=.22, perc=0), 'chaleco': A(ph='life_jacket', t=1500, x=512, m=.92, alga=.25, perc=0), 'salvavidas': A(ph='lifebuoy', t=1700, x=512, m=.86, g=(90, 0, 0), alga=.30, perc=6), 'bote_basura': A(ph='metal_trash_can', p='metal_trash_can_rust', t=1700, x=512, m=1.05, alga=.40, perc=10),
 'cama': A(ph='old_bed_frame', t=4200, x=1024, m=2.1, alga=.55, perc=24), 'auto_hundido': A(ph='covered_car', t=4200, x=1024, m=4.4, alga=.8, perc=60), 'boya': A(ph='lateral_sea_marker', t=2600, x=1024, m=7.0, alga=.25, perc=30, bajo=-1.9), 'boya_negra': A(ph='ocean_buoy', t=2600, x=1024, m=3.4, alga=.35, perc=24), 'tronco': A(ph='dead_tree_trunk_02', t=1500, x=1024, m=4.0, alga=.45, perc=10),
 'canon': A(ph='cannon_01', no='Icosphere|ball', t=3200, x=1024, m=2.3, alga=.75, perc=40), 'cofre': A(ph='treasure_chest', t=2600, x=1024, m=1.1, alga=.45, perc=16), 'caracol': A(ph='lambis_shell', t=900, x=512, m=.42, alga=.1, perc=0), 'brujula': A(ph='seadogs_compass', t=1500, x=512, m=.4, alga=.1, perc=0),
 'roca_a': A(ph='rock_moss_set_01', p='rock04', t=750, x=1024, m=2.0, alga=.55, perc=0, roca=1), 'roca_b': A(ph='rock_moss_set_01', p='rock01', t=750, x=1024, m=2.4, alga=.55, perc=0, roca=1), 'roca_c': A(ph='rock_moss_set_01', p='rock05', t=750, x=1024, m=2.3, alga=.6, perc=0, roca=1), 'roca_grande': A(ph='namaqualand_boulder_02', t=1700, x=1024, m=5.0, alga=.45, perc=0, roca=1), 'risco': A(ph='rock_face_01', t=2600, x=1024, m=7.0, alga=.45, perc=0, roca=1), 'risco_b': A(ph='namaqualand_cliff_01', t=2600, x=1024, m=9.0, alga=.45, perc=0, roca=1)}
def traer(d):
    c = os.path.join(REC, d['ph']); f = [os.path.join(c, x) for x in os.listdir(c) if x.endswith('.gltf')][0]; bpy.ops.import_scene.gltf(filepath=f); bpy.context.view_layer.update(); import re; ms = [o for o in bpy.data.objects if o.type == 'MESH']
    if d.get('p'): ms_ = [o for o in ms if (o.name == d['p'] if d.get('exacto') else d['p'] in o.name)]
    else: ms_ = [o for o in ms if not (d.get('no') and re.search(d['no'], o.name))]
    for o in [o for o in bpy.data.objects if o not in ms_]:
        if o.type == 'MESH': bpy.data.objects.remove(o)
    if d.get('junto'): # piezas sueltas: una junto a la otra
        x = 0
        for o in ms_: q = np.array([o.matrix_world@Vector(c) for c in o.bound_box]); o.matrix_world = Matrix.Translation((x-q[:, 0].min(), -q[:, 1].mean(), -q[:, 2].min()))@o.matrix_world; x += q[:, 0].max()-q[:, 0].min()+.002
        bpy.context.view_layer.update()
    for o in ms_: w = o.matrix_world.copy(); o.parent = None; o.matrix_world = w
    activar(*ms_); bpy.ops.object.make_single_user(object=True, obdata=True)
    for o in ms_:
        if o.data.shape_keys: o.shape_key_clear()
    if len(ms_) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); o.data.transform(Euler([math.radians(a) for a in d.get('g', (0, 0, 0))]).to_matrix().to_4x4()); o.data.update(); V = _verts(o); lo, hi = V.min(0), V.max(0); c = (lo+hi)/2; k = d['m']/float((hi-lo).max())
    if d.get('roca'): c[2] = lo[2]+(hi[2]-lo[2])*.18
    o.data.transform(Matrix.Scale(k, 4)@Matrix.Translation(-Vector(c.tolist()))); o.data.update()
    for q in [x for x in bpy.data.objects if x != o]: bpy.data.objects.remove(q)
    return o
def envejecer(o, alga, dest=.03, limo=.35, roca=False):
    """Mezcla en cada material: limo claro arriba, algas en manchas y color apagado."""
    T = float(max(o.dimensions))
    for m in {m for m in o.data.materials if m}:
        n, l = m.node_tree.nodes, m.node_tree.links; b = [x for x in n if x.type == 'BSDF_PRINCIPLED'][0]; i = b.inputs['Base Color']; de = i.links[0].from_socket if i.links else None
        def nd(t, **k): x = n.new(t); [setattr(x, a, v) for a, v in k.items()]; return x
        ge, tc = nd('ShaderNodeNewGeometry'), nd('ShaderNodeTexCoord'); sx = nd('ShaderNodeSeparateXYZ'); l.new(ge.outputs['Normal'], sx.inputs[0])
        def ruido(e, det=6): x = nd('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = e/T; x.inputs['Detail'].default_value = det; x.inputs['Roughness'].default_value = .62; l.new(tc.outputs['Object'], x.inputs['Vector']); return x.outputs[0]
        def mat_(op, a, c, cl=False): x = nd('ShaderNodeMath', operation=op, use_clamp=cl); [l.new(v, x.inputs[k]) if hasattr(v, 'links') else setattr(x.inputs[k], 'default_value', v) for k, v in enumerate((a, c))]; return x.outputs[0]
        def rampa(v, a, c): x = nd('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); l.new(v, x.inputs[0]); x.inputs[1].default_value = a; x.inputs[2].default_value = c; return x.outputs[0]
        def mez(f, a, c, t='MIX'):
            x = nd('ShaderNodeMix', data_type='RGBA', blend_type=t); l.new(f, x.inputs[0]) if hasattr(f, 'links') else setattr(x.inputs[0], 'default_value', f)
            for k, v in ((6, a), (7, c)): l.new(v, x.inputs[k]) if hasattr(v, 'links') else setattr(x.inputs[k], 'default_value', (*v, 1))
            return x.outputs[2]
        base = de if de else tuple(i.default_value)[:3]; hs = nd('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1-dest*2; hs.inputs['Value'].default_value = 1.; (l.new(base, hs.inputs['Color']) if hasattr(base, 'links') else setattr(hs.inputs['Color'], 'default_value', (*base, 1))); c = hs.outputs[0]
        arr = rampa(sx.outputs[2], -.35, .85); u = mat_('ADD', mat_('MULTIPLY', arr, .42), ruido(5.5)); fa = rampa(u, 1.02-alga*.62, 1.24-alga*.55); va = mez(rampa(ruido(17), .35, .68), (.030, .038, .012), (.115, .095, .038)); va = mez(rampa(ruido(3.2), .50, .66), va, (.10, .035, .040) if roca else (.075, .055, .022)); c = mez(mat_('MULTIPLY', fa, .88), c, va)
        fl = mat_('MULTIPLY', rampa(mat_('ADD', mat_('MULTIPLY', rampa(sx.outputs[2], .35, .98), .55), mat_('MULTIPLY', ruido(9), .8)), .62, 1.05), limo); c = mez(fl, c, (.30, .27, .20)); l.new(c, i)
        r = b.inputs['Roughness']; rb = r.links[0].from_socket if r.links else r.default_value; x = nd('ShaderNodeMix'); l.new(mat_('ADD', fa, fl, True), x.inputs[0]); (l.new(rb, x.inputs[2]) if hasattr(rb, 'links') else setattr(x.inputs[2], 'default_value', rb)); x.inputs[3].default_value = .86; l.new(x.outputs[0], r); me = b.inputs['Metallic']
        if me.links or me.default_value > 0: v = me.links[0].from_socket if me.links else me.default_value; l.new(mat_('MULTIPLY', v, mat_('SUBTRACT', 1., mat_('ADD', fa, fl, True))), me)
def percebes(o, n, r0=.017, semilla=3):
    """Colonias de percebes: conos con boca, pegados a la superficie."""
    if not n: return None
    az = np.random.default_rng(semilla); me = o.data; me.calc_loop_triangles(); V = _verts(o); F = np.array([t.vertices for t in me.loop_triangles]); N = np.array([t.normal for t in me.loop_triangles]); a = np.linalg.norm(np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]), axis=1); p = a/a.sum(); cen = V[F].mean(1); col = az.choice(len(F), max(2, n//7), p=p); w = np.min([np.linalg.norm(cen-cen[k], axis=1) for k in col], 0); q = p*np.exp(-(w/(float(max(o.dimensions))*.085))**2); q /= q.sum(); P = []
    for k in az.choice(len(F), n, p=q):
        u, v = az.random(2); u, v = (1-u, 1-v) if u+v > 1 else (u, v); c = V[F[k, 0]]*(1-u-v)+V[F[k, 1]]*u+V[F[k, 2]]*v; r = r0*(.45+az.random()*.9)*(1+.25*float(max(o.dimensions))); P.append(torno('percebe', [(0, -r*.3), (r, -r*.2), (r*.92, r*.15), (r*.52, r*.85), (r*.40, r*.80), (r*.30, r*.35), (0, r*.30)], c, N[k]+az.normal(size=3)*.12, 14, 2))
    def pinta(q): b = paso(.55, .95, q.a); g = fbm(q.P, 60, 3); c = np.tile(np.float32([.42, .38, .31]), (len(q.P), 1))*(.65+.6*g)[:, None]*(1-.8*b)[:, None]; return c, .85, 0, .0015*np.sin(q.b*math.pi*14)*(1-b)
    return alto('percebes', P, .004, pinta, une=False)
def hacer(nom):
    d = OBJ[nom]; limpiar(); t0 = time.time(); o = traer(d); o.name = nom+'_alto'; per = percebes(o, d['perc']); envejecer(o, d['alga'], limo=.5 if d.get('roca') else .35, roca=bool(d.get('roca'))); n = sum(len(p.vertices)-2 for p in o.data.polygons)
    if n > 200000: q = o.modifiers.new('r', 'DECIMATE'); q.ratio = 200000/n; activar(o); bpy.ops.object.modifier_apply(modifier='r')
    l = ligero(nom, [o], d['t'], 66); T = float(max(l.dimensions)); altos = [o]+([per] if per else []); hornear(l, altos, d['x'], jaula=max(.012, T*.014)*(2.2 if d.get('roca') else 1), ao=.6, orm=d['x']//2, muestras=32); quitar(*altos)
    if d.get('bajo') is not None: l.data.transform(Matrix.Translation((0, 0, -_verts(l)[:, 2].min()+d['bajo'])))
    if not os.environ.get('PRUEBA'): exportar(nom, l, jpg=True)
    if os.environ.get('FOTO'): retrato(nom, ((35, 18),), tam=300, asp=1., carpeta=os.environ['FOTO'])
    print(f'>> {nom} listo {time.time()-t0:.0f} s', flush=True)
if __name__ == '__main__':
    for n in sys.argv[sys.argv.index('--')+1:]: hacer(n)
