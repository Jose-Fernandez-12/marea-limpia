import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
D = os.path.join(AQUI, '..', 'app', 'texturas'); os.makedirs(D, exist_ok=True); q = sys.argv[sys.argv.index('--')+1]; ic = q == 'icono'; bpy.ops.wm.open_mainfile(filepath=os.path.join(AQUI, ('buzo' if ic else q)+'.blend')); s = bpy.context.scene
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]; P = np.array([o.matrix_world@Vector(c) for c in o.bound_box]); c = Vector((P.min(0)+P.max(0))/2); R = float(np.linalg.norm(P.max(0)-P.min(0))/2)
for a in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
    for t in a.animation_data.nla_tracks: t.mute = True
if ic: c = Vector((.01, 0, 1.37)); R = .5
for r, e in (((48, 8, 28), 3.6), ((60, 0, 200), 2.2)): d = bpy.data.lights.new('l', 'SUN'); d.energy = e; d.angle = .3; l = bpy.data.objects.new('l', d); l.rotation_euler = [math.radians(x) for x in r]; s.collection.objects.link(l)
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; b = [x for x in w.node_tree.nodes if x.type == 'BACKGROUND'][0]; b.inputs[0].default_value = (.55, .85, .9, 1); b.inputs[1].default_value = .8
az, el = ((22, 5) if ic else (52, 16)); a, e = math.radians(az), math.radians(el); v = Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e))); cd = bpy.data.cameras.new('c'); cd.lens = 60; k = bpy.data.objects.new('c', cd); s.collection.objects.link(k); s.camera = k; k.location = c+v*R*3.35; k.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()
s.render.resolution_x, s.render.resolution_y = (432, 432) if ic else (320, 240); s.render.film_transparent = True; s.cycles.samples = 64; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.render.filepath = os.path.join(D, ('icono_frente' if ic else 'foto_'+q)+'.png'); bpy.ops.render.render(write_still=True); print('>> retrato:', q)
