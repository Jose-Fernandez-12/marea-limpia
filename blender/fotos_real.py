"""Retratos de criaturas y personajes (app/texturas/foto_*.png, 320x240, fondo transparente) a partir de los modelos del juego.
Uso: blender -b -P blender/fotos_real.py -- [nombre...]   (sin nombres: todos)"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
from realista import _gpu, limpiar
AQUI = os.path.dirname(os.path.abspath(__file__)); MOD = os.path.join(AQUI, '..', 'app', 'modelos'); TEX = os.environ.get('FOTO') or os.path.join(AQUI, '..', 'app', 'texturas')
# nombre: (azimut, elevación, acercamiento, clip, cuadro)
V = dict(dorado=(58, 8, 1.), cirujano=(58, 8, 1.), loro=(58, 8, 1.), payaso=(52, 8, 1.), globo=(35, 8, 1.), leon=(52, 10, 1.), morena=(40, 10, 1.25), martillo=(48, 14, 1.12), rape=(38, 6, 1.), caballito=(68, 4, 1.), delfin=(52, 10, 1.1), ballena=(48, 8, 1.15), manati=(45, 10, 1.08), foca=(42, 10, 1.1), gaviota=(32, 22, 1.1), calamar=(55, 18, 1.1), nautilo=(55, 8, 1.), langosta=(40, 26, 1.05), cangrejo=(24, 22, 1.05), tortuga=(40, 26, 1.1), pulpo=(28, 16, 1., 'nadar', 10), mantarraya=(38, 30, 1.12, 'nadar', 22), medusa=(30, 4, 1., 'nadar', 20))
G = dict(ines=('hablar', 26, 24), bruno=('quieto', 10, 24), lia=('quieto', 20, -24), barrales=('quieto', 30, 26), buzo_hombre=('flotar', 10, 24), buzo_mujer=('flotar', 10, 24))
RECORTE = ('ines', 'bruno', 'lia', 'barrales')
def recorte(o): # el canal rojo del ORM recorta el pelo
    for m in o.data.materials:
        n, l = m.node_tree.nodes, m.node_tree.links; b = [x for x in n if x.type == 'BSDF_PRINCIPLED'][0]; k = [x for x in n if x.type == 'TEX_IMAGE' and any(q.to_node.type == 'SEPARATE_COLOR' for q in x.outputs[0].links)]
        if k: s = n.new('ShaderNodeSeparateColor'); l.new(k[0].outputs[0], s.inputs[0]); t = n.new('ShaderNodeMath'); t.operation = 'GREATER_THAN'; t.inputs[1].default_value = .45; l.new(s.outputs[0], t.inputs[0]); l.new(t.outputs[0], b.inputs['Alpha'])
def foto(nom):
    limpiar(); _gpu(); s = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=os.path.join(MOD, nom+'.glb')); ms = [o for o in s.objects if o.type == 'MESH']; ar = [o for o in s.objects if o.type == 'ARMATURE']; per = nom in G; az, el, zo, clip, cu = (G[nom][2], 3, 1., G[nom][0], G[nom][1]) if per else (*V[nom], None, 0)[:5]
    for o in list(ms):
        if o.name.startswith('Icosphere'): ms.remove(o); bpy.data.objects.remove(o)
    if ar and clip:
        for a in bpy.data.actions:
            if a.name.split('_Esq')[0].split('.')[0] == clip or a.name.startswith(clip+'_') and a.name.count('_') == clip.count('_')+1: ar[0].animation_data_create(); [t.__setattr__('mute', True) for t in ar[0].animation_data.nla_tracks]; ar[0].animation_data.action = a; ar[0].animation_data.action_slot = a.slots[0] if a.slots else None; break
    s.frame_set(cu); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in ms:
        if nom in RECORTE: recorte(o)
        e = o.evaluated_get(dg); m = e.to_mesh(); q = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get('co', q); M = np.array(e.matrix_world); P.append(q.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]); e.to_mesh_clear()
    P = np.concatenate(P); w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; bg = [x for x in w.node_tree.nodes if x.type == 'BACKGROUND'][0]; bg.inputs[0].default_value = (.30, .52, .60, 1); bg.inputs[1].default_value = .85
    a, e = math.radians(az), math.radians(el); v = Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e))); rot = (-v).to_track_quat('-Z', 'Y'); R = np.array(rot.to_matrix()); q = P@R
    if per: b = ar[0].pose.bones['cabeza']; h = ar[0].matrix_world@b.head; foco = np.array(h)+np.array([0, -.02, .055 if nom in ('bruno', 'barrales') else .035]); alto = .47
    else:
        c = (q.min(0)+q.max(0))/2; foco = R@c; t = q.max(0)-q.min(0); alto = max(t[1], t[0]*.75)*1.05
    for nm, r, en, an in (('sol', (38, 10, 30+az*.4), 3.6, .12), ('relleno', (60, 0, -50+az*.4), .9, .8), ('contra', (62, 0, 190+az), 2.4, .3)): d = bpy.data.lights.new('_'+nm, 'SUN'); d.energy = en; d.angle = an; l = bpy.data.objects.new('_'+nm, d); l.rotation_euler = [math.radians(x) for x in r]; s.collection.objects.link(l)
    cd = bpy.data.cameras.new('_c'); cd.lens = 85; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_end = 500; cam = bpy.data.objects.new('_c', cd); s.collection.objects.link(cam); s.camera = cam; prof = (q[:, 2].max()-q[:, 2].min())/2 if not per else .1; D = alto*85/24+prof; cam.location = Vector(foco)+v*D; cam.rotation_euler = rot.to_euler(); r = s.render; r.film_transparent = True; r.resolution_x, r.resolution_y, r.resolution_percentage = 640, 480, 100; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; s.cycles.samples = 48; s.cycles.use_denoising = True; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; tmp = os.path.join(TEX, f'_f{os.getpid()}.png'); r.filepath = tmp; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(tmp); i.scale(320, 240); i.filepath_raw = os.path.join(TEX, f'foto_{nom}.png'); i.file_format = 'PNG'; i.save(); os.remove(tmp); print('>> foto', nom, flush=True)
if __name__ == '__main__':
    q = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for n in q or [*V, *G]: foto(n)
