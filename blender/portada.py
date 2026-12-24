"""Ilustracion ancha de la pantalla de carga: app/texturas/portada.jpg (2720x1224), con Nilo de buzo moderno (los retratos foto_buzo_hombre/mujer los hace app/pruebas/auto.gd, sección retratos).
Uso: blender -b --factory-startup -P blender/portada.py -- [ancho muestras]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
import random
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
MOD = os.path.join(AQUI, '..', 'app', 'modelos'); TEX = os.path.join(AQUI, '..', 'app', 'texturas')
random.seed(12); limpiar(); s = bpy.context.scene
def poner(nom, p, giro=0, e=1., inc=(0, 0), clip=None, cuadro=8):
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(MOD, nom+'.glb')); n = [o for o in bpy.data.objects if o not in antes]
    r = bpy.data.objects.new('r_'+nom, None); s.collection.objects.link(r)
    for o in n:
        if o.parent is None: o.parent = r
        if o.type == 'ARMATURE' and o.animation_data:
            for t in o.animation_data.nla_tracks: t.mute = t.name != clip
            o.animation_data.action = None
    r.location = p; r.scale = (e,)*3; r.rotation_euler = (math.radians(inc[0]), math.radians(inc[1]), math.radians(giro)); return r
def suelo(x, y): return .35*math.sin(x*.5+1)+.3*math.cos(y*.42)+.018*max(0, abs(x)-6)**2
# Fondo de arena
n = 120; V = [(x, y, suelo(x, y)) for y in np.linspace(-9, 60, n) for x in np.linspace(-46, 46, n)]
me = bpy.data.meshes.new('a'); me.from_pydata(V, [], [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j in range(n-1) for i in range(n-1)])
for p in me.polygons: p.use_smooth = True
a = bpy.data.objects.new('arena', me); s.collection.objects.link(a); m = bpy.data.materials.new('arena'); m.use_nodes = True
b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.72, .55, .33, 1); b.inputs['Roughness'].default_value = .95
r = m.node_tree.nodes.new('ShaderNodeTexNoise'); r.inputs['Scale'].default_value = 3; bu = m.node_tree.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .35; m.node_tree.links.new(r.outputs[0], bu.inputs['Height']); m.node_tree.links.new(bu.outputs[0], b.inputs['Normal']); me.materials.append(m)
S = lambda x, y, d=0: (x, y, suelo(x, y)+d)
# Nilo al centro, con un guardian detras; a la izquierda lo sucio, a la derecha lo que ya revivio
poner('buzo_hombre', (.1, -1.2, 1.75), -28, 1.25, (52, 0), 'nadar', 10)  # v0.4: el buzo moderno
poner('pedestal', S(3.6, 9), 0, 1.25); poner('tortuga', (3.6, 9, suelo(3.6, 9)+2.6), 15, 2.0)
poner('ballena', (-3.2, 33, 9.4), 62, 1.7, (-6, 0))
poner('tortuga', (6.6, 3.4, 4.5), -48, 1.15, (12, -14))
for x, y, z, g in ((3.0, .2, 1.4, -60), (3.7, .7, 1.9, -70), (2.9, 1.4, 2.4, -55)): poner('payaso', (x, y, z), g, 1.0)
for x, y, z in ((4.8, 5, 6.0), (5.6, 5.6, 5.5), (6.4, 5.2, 6.3), (7.2, 6, 5.8), (5.2, 6.5, 6.9), (8.1, 5.5, 6.6)): poner('cirujano', (x, y, z), -62, .95)
for i in range(26):
    x = random.uniform(2.4, 11); y = random.uniform(1.5, 12); poner(random.choice(['coral_rama', 'coral_abanico', 'coral_tubos', 'coral_cerebro', 'coral_rama', 'anemona']), S(x, y, -.05), random.uniform(0, 360), random.uniform(1., 2.1))
for i in range(16): x = random.uniform(-12, 12); y = random.uniform(6, 22); poner(random.choice(['roca_a', 'roca_b']), S(x, y, -.3), random.uniform(0, 360), random.uniform(1.4, 3.4))
for i in range(10): poner('kelp', S(random.uniform(7, 16), random.uniform(9, 20)), random.uniform(0, 360), random.uniform(.9, 1.4))
for i in range(22): poner('pasto', S(random.uniform(-9, 9), random.uniform(-1, 9)), random.uniform(0, 360), random.uniform(1, 1.8))
poner('monton', S(-6.8, 8.5), 30, 1.9); poner('monton', S(-11.5, 13), 130, 2.6); poner('muro_basura', S(-7.5, 17), 20, 1.3)
B = ['bolsa', 'botella', 'lata', 'llanta', 'anillos', 'bidon', 'red', 'zapato', 'botella', 'botella_vidrio']
for i in range(26):
    x = random.uniform(-10, -1.9); y = random.uniform(-1, 9); alto = random.choice([.25, .3, random.uniform(1.2, 5.5)]); poner(random.choice(B), S(x, y, alto), random.uniform(0, 360), random.uniform(1.4, 2.1), (random.uniform(-40, 40), random.uniform(-40, 40)))
# Camara, luz y agua
cd = bpy.data.cameras.new('c'); cd.lens = 34; k = bpy.data.objects.new('c', cd); s.collection.objects.link(k); s.camera = k; k.location = (0, -8.4, 2.5); k.rotation_euler = (math.radians(92.5), 0, 0)
def luz(tipo, e, col, rot=(0, 0, 0), loc=(0, 0, 0), t=.2):
    d = bpy.data.lights.new('l', tipo); d.energy = e; d.color = col; l = bpy.data.objects.new('l', d); l.rotation_euler = [math.radians(x) for x in rot]; l.location = loc; s.collection.objects.link(l)
    if tipo == 'SUN': d.angle = t
    else: d.size = 6
luz('SUN', 3.6, (1, .95, .82), (34, 12, 28)); luz('SUN', 1.5, (.5, .9, 1), (60, 0, 205)); luz('AREA', 260, (1, .96, .9), (62, 0, 0), (-1, -8, 7))
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.05, .42, .5, 1); bg.inputs[1].default_value = .75
s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = int(args[1]) if len(args) > 1 else 24; s.cycles.use_denoising = True; s.view_settings.view_transform = 'Standard'
an = int(args[0]) if args else 1360; s.render.resolution_x = an; s.render.resolution_y = int(an*.45); s.render.film_transparent = False
# La distancia se tiñe de agua: mas turbia a la izquierda, mas clara a la derecha
vl = s.view_layers[0]; vl.use_pass_z = True; s.frame_set(10); s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER' if False else 'PNG'
import tempfile
tmp = tempfile.mkdtemp(); mats = [m for m in bpy.data.materials if m.use_nodes]
for m in mats:   # la niebla va dentro de cada material: igual que en el juego
    N, L = m.node_tree.nodes, m.node_tree.links; out = next((x for x in N if x.type == 'OUTPUT_MATERIAL'), None)
    if not out or not out.inputs[0].links: continue
    src = out.inputs[0].links[0].from_socket; cam = N.new('ShaderNodeCameraData'); mp = N.new('ShaderNodeMapRange'); mp.inputs[1].default_value = 9; mp.inputs[2].default_value = 40; mp.interpolation_type = 'SMOOTHERSTEP'; mp.inputs[4].default_value = .93
    g = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], sep.inputs[0]); mx = N.new('ShaderNodeMapRange'); mx.inputs[1].default_value = -9; mx.inputs[2].default_value = 5; L.new(sep.outputs[0], mx.inputs[0])
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; L.new(mx.outputs[0], col.inputs[0]); col.inputs[6].default_value = (.10, .22, .13, 1); col.inputs[7].default_value = (.03, .42, .56, 1)
    em = N.new('ShaderNodeEmission'); L.new(col.outputs[2], em.inputs[0]); mix = N.new('ShaderNodeMixShader'); L.new(cam.outputs['View Distance'], mp.inputs[0]); L.new(mp.outputs[0], mix.inputs[0]); L.new(src, mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])
# Fondo: un telon con degradado, claro arriba donde esta la superficie
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 58, 12), rotation=(math.radians(90), 0, 0)); t = bpy.context.object; t.scale = (150, 60, 1)
m = bpy.data.materials.new('telon'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); g = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], sep.inputs[0])
def rampa(sal, a, b): q = N.new('ShaderNodeMapRange'); q.inputs[1].default_value = a; q.inputs[2].default_value = b; q.interpolation_type = 'SMOOTHSTEP'; L.new(sal, q.inputs[0]); return q.outputs[0]
def mez(f, a, b):
    q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; L.new(f, q.inputs[0])
    for i, c in ((6, a), (7, b)):
        if isinstance(c, tuple): q.inputs[i].default_value = c
        else: L.new(c, q.inputs[i])
    return q.outputs[2]
x = rampa(sep.outputs[0], -34, 22); z = rampa(sep.outputs[2], -2, 30)
L.new(mez(z, mez(x, (.10, .22, .13, 1), (.03, .42, .56, 1)), mez(x, (.32, .52, .30, 1), (.30, .88, .90, 1))), em.inputs[0]); L.new(em.outputs[0], o.inputs[0]); t.data.materials.append(m)
s.render.filepath = os.path.join(tmp, 'p.png'); bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(s.render.filepath); W, H = im.size; A = np.array(im.pixels[:], np.float32).reshape(H, W, 4)[:, :, :3]
# Rayos de sol y viñeta suave
Y, X = np.mgrid[0:H, 0:W]; u = X/W; v = Y/H; ang = (u-.62+(1-v)*.22)*18; ray = np.clip(np.sin(ang*2.1)*.5+np.sin(ang*5.3+1)*.3, 0, 1)*np.clip(v*1.25-.25, 0, 1)**1.4*np.clip(1-abs(u-.55)*1.5, 0, 1)
A = A+(np.array([.75, 1, .9])-A)*(ray*.38)[..., None]; A *= (1-.42*np.clip(np.hypot((u-.5)*1.05, v-.55)-.32, 0, 1))[..., None]
q = bpy.data.images.new('q', W, H); q.pixels.foreach_set(np.dstack([np.clip(A, 0, 1), np.ones((H, W), np.float32)]).astype(np.float32).ravel()); q.filepath_raw = os.path.join(TEX, 'portada.jpg'); q.file_format = 'JPEG'; s.render.image_settings.quality = 92; q.save(quality=92)
print('>> portada:', W, H, flush=True)
