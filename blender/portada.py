"""Pantalla de carga (app/texturas/portada.jpg, 2720x1224) y frente del icono (app/icono_frente.png), con los modelos del juego.
Uso: blender -b --factory-startup -P blender/portada.py -- [portada|icono] [ancho] [muestras]"""
import bpy, sys, os, math, random, tempfile, numpy as np
from mathutils import Vector
AQUI = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(AQUI, '..', 'app'); MOD = os.path.join(APP, 'modelos'); TEX = os.path.join(APP, 'texturas')
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; ICONO = bool(args) and args[0] == 'icono'
an = int(args[1]) if len(args) > 1 else (432 if ICONO else 2720); mu = int(args[2]) if len(args) > 2 else (96 if ICONO else 160)
HOJAS = {'coral_abanico', 'pasto', 'kelp', 'alga', 'red', 'trampa_red'}
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; random.seed(5); cache = {}; hojas = set()
def poner(nom, p, giro=0, e=1., inc=(0, 0), clip=None, matiz=None):
    if nom in cache and clip is None: # copia ligera
        r = bpy.data.objects.new('r_'+nom, None); s.collection.objects.link(r)
        for o in cache[nom]:
            c = o.copy(); s.collection.objects.link(c); c.parent = r if o.parent and o.parent.name.startswith('r_') else o.parent
    else:
        antes = set(bpy.data.objects); ma = set(bpy.data.materials); bpy.ops.import_scene.gltf(filepath=os.path.join(MOD, nom+'.glb')); n = [o for o in bpy.data.objects if o not in antes]
        for o in [o for o in n if o.name.startswith('Icosphere')]: n.remove(o); bpy.data.objects.remove(o)
        if nom in HOJAS: hojas.update(m.name for m in bpy.data.materials if m not in ma)
        r = bpy.data.objects.new('r_'+nom, None); s.collection.objects.link(r)
        for o in n:
            if o.parent is None: o.parent = r
            if o.type == 'ARMATURE' and o.animation_data:
                for t in o.animation_data.nla_tracks: t.mute = t.name != clip
                o.animation_data.action = None
        if clip is None: cache[nom] = [o for o in n if o.type == 'MESH']
    if matiz is not None:
        for o in [o for o in bpy.data.objects if o.parent == r and o.type == 'MESH']:
            o.data = o.data.copy()
            for i, m in enumerate(o.data.materials):
                m2 = m.copy(); o.data.materials[i] = m2; b = next(x for x in m2.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); lk = b.inputs['Base Color'].links
                if m.name in hojas: hojas.add(m2.name)
                if lk: h = m2.node_tree.nodes.new('ShaderNodeHueSaturation'); h.inputs['Hue'].default_value = .5+matiz; h.inputs['Saturation'].default_value = 1.15; m2.node_tree.links.new(lk[0].from_socket, h.inputs['Color']); m2.node_tree.links.new(h.outputs[0], b.inputs['Base Color'])
    r.location = p; r.scale = (e,)*3 if not isinstance(e, tuple) else e; r.rotation_euler = (math.radians(inc[0]), math.radians(inc[1]), math.radians(giro)); return r
def luz(tipo, e, col, rot=(0, 0, 0), loc=(0, 0, 0), t=.05, tam=6):
    d = bpy.data.lights.new('l', tipo); d.energy = e; d.color = col; l = bpy.data.objects.new('l', d); l.rotation_euler = [math.radians(x) for x in rot]; l.location = loc; s.collection.objects.link(l)
    if tipo == 'SUN': d.angle = t
    else: d.size = tam
    return l
def suelo(x, y): return .35*math.sin(x*.5+1)+.3*math.cos(y*.42)+.014*max(0, abs(x)-6)**2-.012*max(0, y-10)
S = lambda x, y, d=0: (x, y, suelo(x, y)+d)
def imagen(nom): return bpy.data.images.load(os.path.join(TEX, nom), check_existing=True)
R = random.uniform
if ICONO:
    GI, IX, IY = [float(q) for q in os.environ.get('POSE', '26 6 -26').split()]; poner('tortuga', (0, 0, -.03), GI, 1.12, (IX, IY))
else:
    n = 260; V = [(x, y, suelo(x, y)+.03*math.sin(x*5+y*3)*math.sin(y*4)) for y in np.linspace(-9, 70, n) for x in np.linspace(-52, 52, n)]
    me = bpy.data.meshes.new('a'); me.from_pydata(V, [], [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j in range(n-1) for i in range(n-1)]); [setattr(p, 'use_smooth', True) for p in me.polygons]
    a = bpy.data.objects.new('arena', me); s.collection.objects.link(a); m = bpy.data.materials.new('arena'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .95
    g = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeVectorMath'); mp.operation = 'SCALE'; mp.inputs[3].default_value = .28; L.new(g.outputs['Position'], mp.inputs[0])
    t = N.new('ShaderNodeTexImage'); t.image = imagen('arena.png'); L.new(mp.outputs[0], t.inputs[0]); ti = N.new('ShaderNodeMix'); ti.data_type = 'RGBA'; ti.blend_type = 'MULTIPLY'; ti.inputs[0].default_value = 1; ti.inputs[7].default_value = (.60, .86, .98, 1); L.new(t.outputs[0], ti.inputs[6]); L.new(ti.outputs[2], b.inputs['Base Color'])
    t2 = N.new('ShaderNodeTexImage'); t2.image = imagen('arena_normal.png'); t2.image.colorspace_settings.name = 'Non-Color'; L.new(mp.outputs[0], t2.inputs[0]); bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .6; bu.inputs['Distance'].default_value = .08; L.new(t2.outputs[0], bu.inputs['Height']); L.new(bu.outputs[0], b.inputs['Normal']); me.materials.append(m)
    # El buzo y la tortuga al centro
    poner('buzo_mujer', (.55, -2.6, 1.55), -34, 1.12, (58, 0), 'nadar'); poner('tortuga', (4.1, .2, 3.35), -52, 1.25, (10, -20))
    # Ruinas y un gigante a lo lejos
    poner('tholos', S(10.5, 19, -.2), 0, 1.25); poner('columna', S(4.6, 12.5, -.1), 20, 1.1); poner('columna', S(15.5, 11, -.1), 60, .8); poner('ballena', (-1.5, 30, 10.5), 62, 1.5, (-7, 0))
    # A la derecha, el arrecife que ya revivió
    for x, y, e, k in ((5.6, 2.6, 1.5, 'roca_c'), (8.6, 5.2, 1.9, 'roca_a'), (3.4, 7.5, 1.2, 'roca_b'), (12, 8, 2.3, 'roca_c')): poner(k, S(x, y, -.35), R(0, 360), e)
    for i in range(44): x = R(2.6, 12.5); y = R(.4, 12); poner(random.choice(['coral_rama', 'coral_abanico', 'coral_cerebro', 'coral_mesa', 'coral_abanico', 'anemona', 'coral_rama'] + (['coral_tubos', 'esponja_barril'] if y > 5 else [])), S(x, y, -.05), R(0, 360), R(.7, 1.35), matiz=random.choice([0, .06, -.06, .12, -.14]))
    for i in range(22): x = R(1.6, 11); y = R(0, 12); poner(random.choice(['pasto', 'alga']), S(x, y), R(0, 360), R(.8, 1.5))
    for i in range(10): poner('kelp', S(R(11, 19), R(9, 22)), R(0, 360), R(.9, 1.4))
    for x, y, z, g in ((2.5, -1.7, 1.0, -60), (3.05, -1.2, 1.35, -70), (2.8, -.6, .8, -50)): poner('payaso', (x, y, z), g, .9)
    for i in range(26): a = i*.7; poner('cirujano' if i % 3 else 'dorado', (6.4+1.9*math.cos(a)+R(-.6, .6), 6.6+1.4*math.sin(a)+R(-1, 1), 5.0+R(-1.1, 1.1)), -62+R(-12, 12), R(.8, 1.1))
    # A la izquierda, lo que falta por limpiar: en el fondo, a media agua y flotando
    poner('monton', S(-6.4, 7.2, -.1), 30, 1.5); poner('monton', S(-10.8, 12), 130, 2.2); poner('desechos', S(-3.9, 4.6), 80, 1.3); poner('muro_basura', S(-8.5, 17, -.4), 24, 1.2)
    for k, x, y, z, e, r in (('llanta', -3.3, .6, .1, 1.2, (62, 8)), ('barril_oxido', -5.2, 2.6, .35, 1.1, (84, 12)), ('barril_azul', -7.0, 3.6, .3, 1.1, (0, 6)), ('bidon', -2.2, -1.1, .12, 1.1, (80, 0)), ('garrafa', -4.4, -.9, .1, 1.1, (78, 20)), ('lata', -1.5, -2.6, .05, 1.3, (88, 10)), ('auto_hundido', -14, 9.5, -.2, 1.2, (0, 6)), ('chancla', -2.9, -2.4, .05, 1.2, (4, 0)), ('zapato', -3.6, 1.8, .1, 1.2, (10, 10))): poner(k, S(x, y, z), R(0, 360), e, r)
    for i in range(34):
        x = R(-11, -1.6); y = R(-2.4, 9); poner(random.choice(['bolsa', 'botella', 'lata', 'anillos', 'bolsa_negra', 'vaso_cafe', 'botella_vidrio', 'vaso_cafe', 'mascarilla', 'cloro', 'tubo_pvc']), S(x, y, .06 if i % 3 else R(.8, 2.8)), R(0, 360), R(1.0, 1.6), (R(-70, 70), R(-70, 70)))
    poner('red', S(-4.6, 5.6, 1.1), 20, 1.5); [poner('roca_b', S(R(-14, 0), R(10, 24), -.3), R(0, 360), R(1.4, 3)) for _ in range(8)]
    for x, y, z in ((-1.9, .8, 3.0), (-3.4, 3.2, 3.6), (-5.4, 6.5, 4.0)): poner('bolsa', (x, y, z), 180+R(-25, 25), 1.5, (R(165, 195), R(-14, 14)))
# Cámara y luz
cd = bpy.data.cameras.new('c'); k = bpy.data.objects.new('c', cd); s.collection.objects.link(k); s.camera = k
if ICONO: cd.type = 'ORTHO'; cd.ortho_scale = 1.95; k.location = (0, -6, .3); k.rotation_euler = (math.radians(87), 0, 0)
else: cd.lens = 31; k.location = (0, -8.6, 2.2); k.rotation_euler = (math.radians(94), 0, 0); cd.dof.use_dof = True; cd.dof.focus_distance = 6.6; cd.dof.aperture_fstop = 1.6
if ICONO: luz('SUN', 4.2, (1, .97, .9), (28, 10, 30)); luz('AREA', 420, (.75, .95, 1), (75, 0, -12), (-1.5, -5, 1.5)); luz('SUN', 1.8, (.3, .8, 1), (-70, 0, 20))
else: luz('SUN', 4.3, (.80, .97, 1), (24, 14, 28)); luz('SUN', .9, (.4, .85, 1), (62, 0, 200)); luz('AREA', 210, (.82, .95, 1), (66, 0, 0), (0, -9, 6))
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.10, .42, .56, 1); bg.inputs[1].default_value = 1.0 if ICONO else .62
# Cada material: recorte de hojas, cáusticas del juego y el agua que tiñe la distancia (turbia a la izquierda, clara a la derecha)
for m in [m for m in bpy.data.materials if m.use_nodes]:
    N, L = m.node_tree.nodes, m.node_tree.links; out = next((x for x in N if x.type == 'OUTPUT_MATERIAL'), None); b = next((x for x in N if x.type == 'BSDF_PRINCIPLED'), None)
    if not out or not b or not out.inputs[0].links: continue
    if m.name in hojas:
        sc = next((x for x in N if x.type == 'SEPARATE_COLOR'), None)
        if sc: th = N.new('ShaderNodeMath'); th.operation = 'GREATER_THAN'; th.inputs[1].default_value = .42; L.new(sc.outputs[0], th.inputs[0]); L.new(th.outputs[0], b.inputs['Alpha'])
    if ICONO: continue
    g = N.new('ShaderNodeNewGeometry'); sn = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], sn.inputs[0]); mp = N.new('ShaderNodeVectorMath'); mp.operation = 'SCALE'; mp.inputs[3].default_value = .19; L.new(g.outputs['Position'], mp.inputs[0])
    ct = N.new('ShaderNodeTexImage'); ct.image = imagen('caustica.png'); L.new(mp.outputs[0], ct.inputs[0]); mu_ = N.new('ShaderNodeMath'); mu_.operation = 'MULTIPLY'; mu_.use_clamp = True; L.new(sn.outputs[2], mu_.inputs[0]); L.new(ct.outputs[0], mu_.inputs[1])
    ec = N.new('ShaderNodeEmission'); lk = b.inputs['Base Color'].links
    if lk: L.new(lk[0].from_socket, ec.inputs[0])
    else: ec.inputs[0].default_value = b.inputs['Base Color'].default_value
    fu = N.new('ShaderNodeMath'); fu.operation = 'MULTIPLY'; fu.inputs[1].default_value = 1.35; L.new(mu_.outputs[0], fu.inputs[0])
    if m.name in hojas and b.inputs['Alpha'].links: f2 = N.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; L.new(fu.outputs[0], f2.inputs[0]); L.new(b.inputs['Alpha'].links[0].from_socket, f2.inputs[1]); fu = f2
    L.new(fu.outputs[0], ec.inputs[1]); ad = N.new('ShaderNodeAddShader'); L.new(out.inputs[0].links[0].from_socket, ad.inputs[0]); L.new(ec.outputs[0], ad.inputs[1])
    cam = N.new('ShaderNodeCameraData'); ex = N.new('ShaderNodeMath'); ex.operation = 'MULTIPLY_ADD'; ex.inputs[1].default_value = -.052; ex.inputs[2].default_value = .30; L.new(cam.outputs['View Distance'], ex.inputs[0]); e2 = N.new('ShaderNodeMath'); e2.operation = 'EXPONENT'; L.new(ex.outputs[0], e2.inputs[0]); e3 = N.new('ShaderNodeMath'); e3.operation = 'SUBTRACT'; e3.use_clamp = True; e3.inputs[0].default_value = 1; L.new(e2.outputs[0], e3.inputs[1])
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], sp.inputs[0]); mx = N.new('ShaderNodeMapRange'); mx.interpolation_type = 'SMOOTHSTEP'; mx.inputs[1].default_value = -13; mx.inputs[2].default_value = 5; L.new(sp.outputs[0], mx.inputs[0])
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; L.new(mx.outputs[0], col.inputs[0]); col.inputs[6].default_value = (.045, .125, .105, 1); col.inputs[7].default_value = (.012, .185, .30, 1); em = N.new('ShaderNodeEmission'); L.new(col.outputs[2], em.inputs[0])
    mix = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent'); 
    if m.name in hojas and b.inputs['Alpha'].links: hm = N.new('ShaderNodeMixShader'); L.new(b.inputs['Alpha'].links[0].from_socket, hm.inputs[0]); L.new(tr.outputs[0], hm.inputs[1]); L.new(em.outputs[0], hm.inputs[2]); em = hm
    L.new(e3.outputs[0], mix.inputs[0]); L.new(ad.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])
if not ICONO: # telón: la superficie brilla arriba
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 66, 14), rotation=(math.radians(90), 0, 0)); t = bpy.context.object; t.scale = (190, 80, 1)
    m = bpy.data.materials.new('telon'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); g = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], sep.inputs[0])
    def rampa(sal, a, b): q = N.new('ShaderNodeMapRange'); q.inputs[1].default_value = a; q.inputs[2].default_value = b; q.interpolation_type = 'SMOOTHSTEP'; L.new(sal, q.inputs[0]); return q.outputs[0]
    def mez(f, a, b):
        q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; L.new(f, q.inputs[0])
        for i, c in ((6, a), (7, b)):
            if isinstance(c, tuple): q.inputs[i].default_value = c
            else: L.new(c, q.inputs[i])
        return q.outputs[2]
    x = rampa(sep.outputs[0], -40, 18); z = rampa(sep.outputs[2], 0, 40); L.new(mez(z, mez(x, (.045, .125, .105, 1), (.012, .185, .30, 1)), mez(x, (.16, .36, .30, 1), (.10, .58, .76, 1))), em.inputs[0]); L.new(em.outputs[0], o.inputs[0]); t.data.materials.append(m)
s.render.engine = 'CYCLES'; c = s.cycles; c.samples = mu; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5; c.transparent_max_bounces = 24
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices(); [setattr(d, 'use', d.type == 'METAL') for d in pr.devices]; c.device = 'GPU'
except Exception as e: print('CPU', e)
s.view_settings.view_transform = 'Standard'; s.render.resolution_x = an; s.render.resolution_y = an if ICONO else int(an*.45); s.render.film_transparent = ICONO; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.frame_set(9)
sal = os.path.join(tempfile.mkdtemp(), 'p.png'); s.render.filepath = (os.environ.get('SALIDA') or os.path.join(APP, 'icono_frente.png')) if ICONO else sal; bpy.ops.render.render(write_still=True)
if not ICONO: # rayos de sol, partículas y viñeta suave
    im = bpy.data.images.load(sal); W, H = im.size; A = np.array(im.pixels[:], np.float32).reshape(H, W, 4)[:, :, :3]; Y, X = np.mgrid[0:H, 0:W]; u = X/W; v = Y/H
    q = (u-.60)/(1.35-v*.55); ra = np.clip(.5+.5*np.sin(q*34)*np.sin(q*13+1.2)+.25*np.sin(q*71+.6), 0, 1)**2.2*np.clip(v*1.5-.32, 0, 1)**1.3*np.clip(1-abs(q)*2.1, 0, 1); A = A+(np.array([.72, .97, 1])-A)*(ra*.40)[..., None]
    rg = np.random.default_rng(4)
    for i in range(420): cx, cy, r_ = rg.random()*W, rg.random()*H, (.4+2.2*rg.random()**4)*W/2720*2.0; x0, x1, y0, y1 = int(max(0, cx-4*r_)), int(min(W, cx+4*r_+1)), int(max(0, cy-4*r_)), int(min(H, cy+4*r_+1)); d = np.hypot(X[y0:y1, x0:x1]-cx, Y[y0:y1, x0:x1]-cy)/r_; A[y0:y1, x0:x1] += (np.exp(-d*d)*.32*rg.random())[..., None]*np.array([.8, 1, .95])
    A *= np.array([.88, 1., 1.05]); A = np.clip(A, 0, 1); A = A*(.86+.22*A) # un poco más de contraste
    A *= (1-.55*np.clip(np.hypot((u-.52)*1.05, v-.55)-.34, 0, 1))[..., None]
    q = bpy.data.images.new('q', W, H); q.pixels.foreach_set(np.dstack([np.clip(A, 0, 1), np.ones((H, W), np.float32)]).astype(np.float32).ravel()); q.filepath_raw = os.environ.get('SALIDA') or os.path.join(TEX, 'portada.jpg'); q.file_format = 'JPEG'; q.save(quality=91)
print('>> listo', 'icono' if ICONO else 'portada', flush=True)
