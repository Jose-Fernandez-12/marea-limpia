"""Retratos de estudio para la bitacora de criaturas de Marea Limpia (v2).
Genera app/texturas/foto_<id>.png (320x240 RGBA transparente, igual que retratos.py)
para las 11 criaturas descubribles y opcionalmente arma la hoja de contacto fauna_sheet.png.

Uso:
  blender -b --factory-startup -P blender/retratos_v2.py -- all
  blender -b --factory-startup -P blender/retratos_v2.py -- payaso tortuga ...
  blender -b --factory-startup -P blender/retratos_v2.py -- --sheet <ruta_salida.png>
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *

TEXTURAS = os.path.join(AQUI, '..', 'app', 'texturas')
os.makedirs(TEXTURAS, exist_ok=True)

# (azimut_deg, elevacion_deg, zoom, cuadro_pose_o_None, pista_anim_o_None)
CRIATURAS_11 = {n: (az, el, z*(.95 if n in ('ines','bruno','lia','barrales') else .82 if n not in ('morena','martillo','calamar') else .74), None, None) for n, az, el, z in (
    ('payaso', 58, 8, 1.2), ('cirujano', 60, 8, 1.2), ('dorado', 58, 8, 1.2), ('loro', 58, 8, 1.2), ('globo', 38, 10, 1.15), ('leon', 55, 12, 1.2), ('morena', 58, 12, 1.25), ('martillo', 48, 14, 1.25),
    ('delfin', 52, 12, 1.25), ('ballena', 50, 12, 1.25), ('manati', 50, 10, 1.25), ('foca', 48, 10, 1.25), ('gaviota', 38, 26, 1.2), ('caballito', 58, 8, .9), ('tortuga', 40, 24, 1.2), ('cangrejo', 24, 26, 1.2),
    ('rape', 40, 8, 1.15), ('calamar', 58, 14, 1.25), ('nautilo', 58, 8, 1.15), ('langosta', 38, 28, 1.2), ('ines', 25, 6, .95), ('bruno', 25, 6, .95), ('lia', 25, 6, .95), ('barrales', 25, 6, .95))}
CRIATURAS_11['buzo'] = (28, 6, 1.0, 6, 'flotar')
CRIATURAS_11 |= {'mantarraya': (36, 30, 1.08, 10, 'nadar'), 'medusa': (32, 10, .76, None, None), 'pulpo': (24, 22, 1.04, None, None)}

TODOS_14 = [
    'buzo', 'tortuga', 'payaso', 'cirujano', 'dorado',
    'mantarraya', 'medusa', 'pulpo', 'estrella', 'caballito',
    'delfin', 'ballena', 'cangrejo', 'gaviota',
]


def render_retrato(nom):
    az, el, zoom, cuadro, pista = CRIATURAS_11[nom]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(AQUI, nom + '.blend'))
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.view_settings.view_transform = 'Standard'

    # Configurar pose animada si aplica o pose de reposo limpia
    for a in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
        if a.animation_data:
            for t in a.animation_data.nla_tracks:
                t.mute = (pista is None) or (t.name != pista)
    if cuadro is not None:
        s.frame_set(cuadro)
    deps = bpy.context.evaluated_depsgraph_get()

    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('_')]
    pts = []
    for o in meshes:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        for v in me.vertices:
            pts.append(ev.matrix_world @ v.co)
        ev.to_mesh_clear()
    P = np.array([[p.x, p.y, p.z] for p in pts], np.float32)
    c = Vector((P.min(0) + P.max(0)) / 2.0)
    R = float(np.linalg.norm(P.max(0) - P.min(0)) / 2.0)
    if nom in ('buzo', 'ines', 'bruno', 'lia', 'barrales'):  # gente: busto, para los dialogos
        alto = P[:, 2].max() - P[:, 2].min(); c.z = P[:, 2].max() - alto * .25; Q = P[P[:, 2] > P[:, 2].max() - alto * .3]; c.x = float(Q[:, 0].mean()); c.y = float(Q[:, 1].mean()); R = alto * .3; zoom = 1.0

    # Limpiar luces/camaras previas si hubiera
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'):
            bpy.data.objects.remove(o)

    # Iluminacion de estudio balanceada (evita sobreexposicion en blancos y tonos claros)
    for r, e, col in (
        ((46, 10, 28), 2.75, (1.0, .98, .93)),
        ((58, 0, 200), 1.65, (.84, .95, 1.0)),
        ((25, 0, -110), 0.75, (.92, .97, 1.0)),
    ):
        d = bpy.data.lights.new('l', 'SUN')
        d.energy = e
        d.angle = .32
        d.color = col
        l = bpy.data.objects.new('l', d)
        l.rotation_euler = [math.radians(x) for x in r]
        s.collection.objects.link(l)

    w = bpy.data.worlds.new('w')
    s.world = w
    w.use_nodes = True
    b = [x for x in w.node_tree.nodes if x.type == 'BACKGROUND'][0]
    b.inputs[0].default_value = (.56, .86, .92, 1.0)
    b.inputs[1].default_value = .85

    a_rad, e_rad = math.radians(az), math.radians(el)
    v = Vector((math.sin(a_rad) * math.cos(e_rad), -math.cos(a_rad) * math.cos(e_rad), math.sin(e_rad)))
    cd = bpy.data.cameras.new('c')
    cd.lens = 60
    k = bpy.data.objects.new('c', cd)
    s.collection.objects.link(k)
    s.camera = k
    k.location = c + v * R * 3.25 / zoom
    k.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()

    s.render.resolution_x = 320
    s.render.resolution_y = 240
    s.render.film_transparent = True
    s.cycles.samples = 40
    s.cycles.use_denoising = False
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    out = os.path.join(TEXTURAS, f'foto_{nom}.png')
    s.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f'>> retrato: {nom} -> {out} ({os.path.getsize(out) // 1024} KB)', flush=True)


def hacer_hoja(ruta_salida, nombres=None, cols=5, tam=360):
    """Arma una hoja de contacto cuadrada limpia con el primer encuadre de cada vista."""
    nombres = nombres or TODOS_14
    cuadros = []
    for nom in nombres:
        p = os.path.join(FOTOS, nom + '.png')
        img = bpy.data.images.load(p, check_existing=False)
        w, h = img.size
        arr = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[:, :h]
        bpy.data.images.remove(img)
        iy = np.linspace(0, h - 1, tam).astype(int)
        ix = np.linspace(0, arr.shape[1] - 1, tam).astype(int)
        cuadros.append(arr[iy][:, ix])
    bg = cuadros[0][0, 0].copy()
    while len(cuadros) % cols:
        cuadros.append(np.ones((tam, tam, 4), np.float32) * bg)
    # Separador fino de 4px entre cuadros para lectura limpia
    filas = []
    for i in range(0, len(cuadros), cols):
        filas.append(np.concatenate(cuadros[i:i + cols], 1))
    T = np.concatenate(filas[::-1], 0)
    os.makedirs(os.path.dirname(os.path.abspath(ruta_salida)), exist_ok=True)
    out = bpy.data.images.new('fauna_sheet', T.shape[1], T.shape[0])
    out.pixels.foreach_set(T.ravel())
    out.filepath_raw = ruta_salida
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)
    print(f'>> hoja: {ruta_salida} ({T.shape[1]}x{T.shape[0]})', flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
    if args and args[0] == '--sheet':
        sal = args[1] if len(args) > 1 else os.path.join(FOTOS, 'fauna_sheet.png')
        hacer_hoja(sal, args[2:] or TODOS_14)
    else:
        lista = list(CRIATURAS_11.keys()) if 'all' in args else args
        for nom in lista:
            if nom not in CRIATURAS_11:
                print(f'Retrato desconocido: {nom}', file=sys.stderr)
                sys.exit(1)
            render_retrato(nom)
