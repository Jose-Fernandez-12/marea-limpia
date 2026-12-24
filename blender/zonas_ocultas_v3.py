"""Landmarks de Zonas Ocultas v3 (3 escenarios monumentales) para Marea Limpia (Fase 2):
  1. arco_cueva  — La Cueva de Cristal (~12m W x 8.5m H x 9m D, tunel libre ~6.4m x 5.0m + cristales cian)
  2. pecio       — El Pecio del «Estrella del Sur» (~13m L x 4.6m W x 6.5m H, casco roto, cabina, mastil roto, timon + bitacora)
  3. ruinas_arco — El Santuario Hundido (~11.5m W x 8.2m H x 9.5m D, columnas en herradura, dintel con relieve de ballena, altar + perla iridiscente)

Frente = -Y en Blender (+Z en Godot), Arriba = +Z en Blender (+Y en Godot).
Base enterrada hasta Z=-0.85m para asentar sin flotar en fondos marinos inclinados.
Uso:
  blender -b -P blender/zonas_ocultas_v3.py -- arco_cueva
  blender -b -P blender/zonas_ocultas_v3.py -- all
"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
from comun import limpiar, lin, srgb
from basura_v2 import (
    _new_obj, _ensure_uv, _hex_rgb, _smoothstep, img_from_srgb,
    make_lathe, make_bevel_box, make_cyl, make_sphere, make_tube, make_torus,
    make_barnacles, mat_stylized, mat_image_uv, finalizar_y_hornear
)


# ==============================================================================
# UTILIDADES ARQUITECTONICAS Y ORGANICAS PARA LANDMARKS
# ==============================================================================

def make_crystal_prism(name, base_pos, direction, length, radius, mat):
    """Cristal hexagonal facetado con punta piramidal nitida (flat-shaded para brillo gema!)."""
    bm = bmesh.new()
    uv = _ensure_uv(bm)
    segs = 6
    d = Vector(direction).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d)

    r_bot = [bm.verts.new((radius * 0.92 * math.cos(i * math.pi / 3),
                           radius * 0.92 * math.sin(i * math.pi / 3), -radius * 0.45)) for i in range(segs)]
    r_mid = [bm.verts.new((radius * (1.02 + 0.08 * (i % 2)) * math.cos(i * math.pi / 3),
                           radius * (1.02 + 0.08 * (i % 2)) * math.sin(i * math.pi / 3), length * 0.72)) for i in range(segs)]
    tip = bm.verts.new((0.0, 0.0, length))
    c_bot = bm.verts.new((0.0, 0.0, -radius * 0.45))

    for i in range(segs):
        in_ = (i + 1) % segs
        f_side = bm.faces.new((r_bot[i], r_bot[in_], r_mid[in_], r_mid[i]))
        for l, v_ in zip(f_side.loops, [0.05, 0.05, 0.72, 0.72]):
            l[uv].uv = ((i + 0.5) / segs, v_)
        f_tip = bm.faces.new((r_mid[i], r_mid[in_], tip))
        for l, v_ in zip(f_tip.loops, [0.72, 0.72, 1.0]):
            l[uv].uv = ((i + 0.5) / segs, v_)
        f_b = bm.faces.new((r_bot[in_], r_bot[i], c_bot))
        for l in f_b.loops:
            l[uv].uv = (0.5, 0.0)

    bmesh.ops.transform(bm, matrix=Matrix.Translation(base_pos) @ q.to_matrix().to_4x4(), verts=bm.verts)
    return _new_obj(name, bm, mat, smooth=False)


def make_rock_blob(name, center, radii, rot_deg=(0, 0, 0), seed=0, u_segs=10, v_segs=7, mat=None, crag=0.16):
    """Bloque de roca submarina esculpida con facetas suaves organicas."""
    def rdef(x, y, z):
        nx = x / max(radii[0], 1e-4)
        ny = y / max(radii[1], 1e-4)
        nz = z / max(radii[2], 1e-4)
        n = (math.sin(nx * 3.1 + seed * 1.7) * math.cos(ny * 2.9 - seed * 1.1)
             + 0.55 * math.cos(nz * 3.7 + nx * 2.3 + seed)
             + 0.35 * math.sin(ny * 5.2 - nz * 4.1 - seed * 2.0))
        s = 1.0 + crag * n
        return x * s, y * s, z * (0.96 + crag * 0.55 * n)
    return make_sphere(name, center, radii, u_segs, v_segs, rot_deg, mat, deform=rdef)


def _tex_crystal_glow():
    """Gradiente luminoso de cristal aguamarina: base turquesa profundo -> cuerpo cian vivo -> punta blanca brillante."""
    H, W = 256, 256
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    c0 = _hex_rgb('#0b94b8')
    c1 = _hex_rgb('#2ef2ff')
    c2 = _hex_rgb('#e3ffff')
    t1 = _smoothstep(0.05, 0.62, v)
    t2 = _smoothstep(0.62, 0.98, v)
    img = c0 * (1 - t1[..., None]) + c1 * t1[..., None]
    img = img * (1 - t2[..., None]) + c2 * t2[..., None]
    # Facetas verticales con ligero brillo cristalino alternado
    fac = 0.5 + 0.5 * np.sin(u * 6.0 * math.pi)
    img = np.clip(img * (0.88 + 0.20 * fac[..., None]), 0.0, 1.0)
    return img_from_srgb('tex_crys', img)


def make_coral_cluster(prefix, base_pos, mat_coral, mat_tip=None, scale=1.0, seed=0):
    """Racimo estilizado de coral ramificado / tubos de arrecife (nada de bolas lisas!)."""
    objs = []
    bp = Vector(base_pos)
    n_branches = 4
    for i in range(n_branches):
        a = seed * 1.7 + i * (2.0 * math.pi / n_branches)
        tilt = 0.35 + 0.18 * (i % 2)
        h = (0.55 + 0.25 * ((i + seed) % 3) * 0.5) * scale
        r0 = 0.12 * scale
        r1 = 0.08 * scale
        d = Vector((math.cos(a) * tilt, math.sin(a) * tilt, 1.0)).normalized()
        p1 = bp + d * (h * 0.55)
        p2 = bp + d * h + Vector((math.cos(a + 0.4) * 0.12 * scale, math.sin(a + 0.4) * 0.12 * scale, 0.05 * scale))
        objs.append(make_tube(f'{prefix}_b{i}', [bp, p1, p2], rad=[r0, r0 * 0.85, r1],
                              segs=6, subs=2, mat=mat_coral))
        if mat_tip is not None:
            objs.append(make_sphere(f'{prefix}_t{i}', p2, r1 * 1.15, 6, 4, mat=mat_tip))
    return objs


def make_crag_rock(name, center, radii, rot_deg=(0, 0, 0), seed=0, u_segs=8, v_segs=6, mat=None, crag=0.28):
    """Bloque de roca acantilada con planos estilizados (silueta natural de caverna, nada de salchichas!)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    rx, ry, rz = radii
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # Ruido multi-frecuencia para planos de roca natural
        n = (math.sin(nx * 3.4 + seed * 1.9) * math.cos(ny * 3.1 - seed * 1.3)
             + 0.55 * math.cos(nz * 4.2 + nx * 2.7 + seed)
             + 0.30 * math.sin(ny * 5.8 - nz * 4.5 + seed * 2.4))
        # Aplanar ligeramente la cima/estratos para aspecto de roca sedimentaria marina
        strata = 0.08 * math.sin(nz * 7.5 + seed)
        s = 1.0 + crag * n + strata
        v.co = Vector((nx * rx * s, ny * ry * s, nz * rz * (0.94 + crag * 0.65 * n)))
    uv = _ensure_uv(bm)
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x / max(rx * 2, 1e-4) + 0.5, l.vert.co.z / max(rz * 2, 1e-4) + 0.5)
    Rm = Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ Rm, verts=bm.verts)
    return _new_obj(name, bm, mat, smooth=False)


# ==============================================================================
# 1. ARCO_CUEVA (La Cueva de Cristal — ~12.5m W x 8.8m H x 9.5m D, gruta escarpada!)
# ==============================================================================

def arco_cueva():
    """Gruta/arco submarino de roca natural escarpada (construido con grandes bloques estratificados,
    cero tubos lisos!) con gran tunel abierto (~6.4m W x 5.0m H, centro Godot (0, 2.6, 0))
    y dramaticos racimos de cristales aguamarina brillantes."""
    mat_rock = mat_stylized('cv_rk', '#4a626b', '#263640', scale=0.42, var_amt=0.38,
                            top_lift=0.22, grime_hex='#3b8563', grime_scale=0.36, grime_thr=0.54)
    mat_dark_rk = mat_stylized('cv_dk', '#324a57', '#1a2b36', scale=0.50, var_amt=0.35,
                               top_lift=0.16, grime_hex='#27bad1', grime_scale=0.38, grime_thr=0.62)
    mat_crys = mat_image_uv('cv_cr', _tex_crystal_glow(), top_lift=0.14, glossy_fake=0.68)
    mat_coral = mat_stylized('cv_co', '#ff6e82', '#c9385a', scale=2.0, var_amt=0.25, top_lift=0.18)
    mat_ctip = mat_stylized('cv_ct', '#ffd6c2', '#ff9ea8', scale=3.0, var_amt=0.20, top_lift=0.20)

    objs = []

    # ---- A. ACANTILADO Y BOVEDA NATURAL DE ROCA ESCARPADA (32 bloques rocosos estratificados!) ----
    # Garantiza tunel central libre: |X| < 3.25m, Z en 0.0..5.05m a lo largo de Y en -4.5..+4.5m!
    crags = [
        # Pilar / acantilado IZQUIERDO (-X: -4.2 .. -6.2, enterrado a Z=-1.0m)
        ((-5.2, -3.5,  0.2), (1.85, 1.95, 1.75), (8, -12, 18), 1, mat_rock),
        ((-5.5, -0.7,  0.5), (2.05, 2.35, 2.15), (-6, 10, 42), 2, mat_rock),
        ((-5.2,  2.5,  0.3), (1.90, 2.10, 1.85), (10, -8, 75), 3, mat_rock),
        ((-4.5, -4.3, -0.2), (1.55, 1.35, 1.15), (-12, 6, 110), 4, mat_dark_rk),
        ((-4.4,  4.2, -0.2), (1.50, 1.35, 1.15), (6, 14, 15), 5, mat_dark_rk),
        # Muro medio-alto IZQUIERDO (se inclina hacia adentro formando la pared de la gruta)
        ((-4.9, -2.8,  2.9), (1.55, 2.15, 1.95), (4, 18, 22), 6, mat_rock),
        ((-5.0,  0.2,  3.2), (1.70, 2.45, 2.15), (-8, 22, -14), 7, mat_dark_rk),
        ((-4.8,  3.0,  2.8), (1.55, 1.95, 1.85), (6, 16, 35), 8, mat_rock),
        # Hombro superior IZQUIERDO
        ((-3.8, -2.2,  5.3), (1.85, 2.25, 1.55), (10, 32, 12), 9, mat_rock),
        ((-3.9,  1.2,  5.5), (1.95, 2.55, 1.65), (-6, 28, -18), 10, mat_dark_rk),

        # Pilar / acantilado DERECHO (+X: +4.2 .. +6.2, enterrado a Z=-1.0m)
        (( 5.2, -3.4,  0.2), (1.85, 1.95, 1.75), (-8, 12, -25), 11, mat_rock),
        (( 5.6,  0.2,  0.6), (2.10, 2.45, 2.20), (6, -10, 30), 12, mat_rock),
        (( 5.1,  3.2,  0.2), (1.85, 1.95, 1.75), (-10, 8, 60), 13, mat_rock),
        (( 4.4, -4.2, -0.2), (1.50, 1.30, 1.10), (12, -6, 85), 14, mat_dark_rk),
        (( 4.4,  4.2, -0.2), (1.50, 1.30, 1.10), (-6, -14, 140), 15, mat_dark_rk),
        # Muro medio-alto DERECHO
        (( 4.9, -2.5,  2.8), (1.60, 2.15, 1.90), (-6, -18, -20), 16, mat_rock),
        (( 5.0,  0.6,  3.1), (1.70, 2.50, 2.10), (8, -22, 16), 17, mat_dark_rk),
        (( 4.8,  3.1,  2.7), (1.55, 1.90, 1.80), (-4, -16, -30), 18, mat_rock),
        # Hombro superior DERECHO
        (( 3.8, -1.8,  5.2), (1.90, 2.35, 1.55), (-8, -30, -10), 19, mat_rock),
        (( 3.9,  1.6,  5.4), (1.95, 2.50, 1.65), (6, -28, 20), 20, mat_dark_rk),

        # PUENTE / BOVEDA DE ROCA SUPERIOR (Z = 6.2 .. 8.5m, dejando libre Z < 5.15m!)
        ((-1.7, -2.7,  6.5), (2.15, 2.05, 1.35), (8, 14, 10), 21, mat_rock),
        (( 1.6, -2.5,  6.4), (2.15, 2.05, 1.30), (-6, -12, -15), 22, mat_rock),
        (( 0.0, -0.4,  7.0), (2.85, 2.85, 1.45), (5, 4, 22), 23, mat_dark_rk),
        ((-1.8,  1.8,  6.6), (2.15, 2.25, 1.35), (-8, 12, -18), 24, mat_rock),
        (( 1.7,  2.1,  6.5), (2.10, 2.25, 1.30), (6, -14, 26), 25, mat_rock),
        (( 0.0,  3.1,  6.3), (2.35, 1.65, 1.25), (-5, 6, 8), 26, mat_dark_rk),
        # Cresta natural asimetrica arriba del acantilado
        ((-1.2, -0.8,  7.9), (1.85, 1.95, 0.95), (12, -10, 32), 27, mat_rock),
        (( 1.4,  0.5,  7.7), (1.65, 1.75, 0.85), (-8, 14, -22), 28, mat_rock),
    ]
    for idx, (pos, rad, rot, sd, mt) in enumerate(crags):
        objs.append(make_crag_rock(f'crg_{idx}', pos, rad, rot, seed=sd, mat=mt, crag=0.22))

    # ---- B. ESTALACTITAS ESCARPADAS EN LA BOVEDA SUPERIOR (manteniendo Z > 5.0m libre!) ----
    stals = [
        ((-1.6, -2.9, 6.0), 0.38, 1.15), (( 1.8, -2.7, 5.9), 0.34, 1.05),
        ((-2.2,  0.1, 6.2), 0.40, 1.20), (( 0.3, -0.6, 6.4), 0.36, 1.15),
        (( 2.1,  0.8, 6.1), 0.36, 1.10), ((-1.3,  2.8, 5.9), 0.34, 1.00),
    ]
    for idx, (pos, r, h) in enumerate(stals):
        objs.append(make_cyl(f'st_{idx}', (pos[0], pos[1], pos[2] - h * 0.45), 0.05, h,
                             segs=5, mat=mat_dark_rk, r_top=r))

    # ---- C. 9 GRANDES RACIMOS DE CRISTALES AGUAMARINA BRILLANTES (30 prismas hexagonales!) ----
    clusters = [
        # Enormes cristales brillando dentro de las paredes de la gruta!
        ((-3.55, -2.1, 1.5), [(0.68, -0.15, 0.72, 2.55, 0.42), (0.82, 0.25, 0.45, 1.85, 0.32), (0.45, -0.40, 0.80, 1.55, 0.26), (0.88, -0.05, 0.22, 1.25, 0.22)]),
        (( 3.55, -1.7, 1.7), [(-0.68, -0.12, 0.72, 2.65, 0.44), (-0.82, 0.28, 0.42, 1.90, 0.32), (-0.42, -0.38, 0.82, 1.55, 0.26), (-0.88, 0.05, 0.20, 1.25, 0.22)]),
        ((-3.50,  1.6, 1.9), [(0.72, 0.18, 0.66, 2.35, 0.38), (0.84, -0.22, 0.38, 1.70, 0.28), (0.45, 0.35, 0.82, 1.35, 0.24)]),
        (( 3.50,  1.8, 1.6), [(-0.72, 0.20, 0.66, 2.40, 0.38), (-0.82, -0.25, 0.40, 1.65, 0.28), (-0.45, 0.32, 0.84, 1.35, 0.24)]),
        # Portales monumentales de entrada (-Y frontal y +Y trasero)
        ((-4.20, -4.3, 0.6), [(0.22, -0.52, 0.82, 2.45, 0.42), (0.52, -0.35, 0.76, 1.75, 0.30), (-0.20, -0.62, 0.75, 1.45, 0.26)]),
        (( 4.15, -4.2, 0.6), [(-0.22, -0.52, 0.82, 2.50, 0.42), (-0.54, -0.32, 0.76, 1.80, 0.30), (0.18, -0.60, 0.76, 1.45, 0.26)]),
        ((-3.95,  4.1, 0.7), [(0.25, 0.55, 0.80, 2.00, 0.34), (-0.18, 0.62, 0.76, 1.40, 0.24)]),
        (( 3.95,  4.0, 0.7), [(-0.25, 0.55, 0.80, 2.05, 0.34), (0.18, 0.62, 0.76, 1.40, 0.24)]),
        # Corona majestuosa de cristales sobre la cumbre del arco (faro visible desde lejos!)
        ((-0.4, -0.4, 8.1), [(0.05, -0.15, 0.98, 2.55, 0.46), (-0.42, -0.18, 0.88, 1.95, 0.35), (0.45, 0.16, 0.86, 1.85, 0.34), (0.0, 0.42, 0.88, 1.50, 0.28), (-0.25, 0.35, 0.90, 1.35, 0.24)]),
    ]
    for ci, (base, shards) in enumerate(clusters):
        for si, (dx, dy, dz, ln, rr) in enumerate(shards):
            off = Vector((dx, dy, dz)).normalized() * 0.10 * si
            objs.append(make_crystal_prism(f'cr_{ci}_{si}', Vector(base) + off,
                                           (dx, dy, dz), ln, rr, mat_crys))

    # Corales ramificados vivos al pie de los portales
    for idx, pos in enumerate([(-3.9, -2.6, 0.15), (3.8, -2.4, 0.15), (-3.8, 2.6, 0.15), (3.9, 2.4, 0.15)]):
        objs += make_coral_cluster(f'co_{idx}', pos, mat_coral, mat_ctip, scale=1.15, seed=idx + 1)

    finalizar_y_hornear(
        'arco_cueva', objs, tex=1024, rug=0.56, ao=0.54, ao_dist=2.4, max_tris=5200,
        vistas=((28, 14), (152, 16), (0, 6)), zoom=1.10, tam=420, centrar=False
    )
    print('>> [LANDMARK] arco_cueva swim-through center (Godot): (0.00, 2.60, 0.00), clear ~6.4m W x 5.0m H along Z', flush=True)


# ==============================================================================
# 2. PECIO (El Pecio del «Estrella del Sur» — ~13m L x 4.6m W x 6.5m H)
# ==============================================================================

def _tex_wreck_hull():
    """Pintura vieja descascarada de barco hundido: teal deslavado arriba, franja blanca, oxido oscuro abajo."""
    H, W = 512, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    # Tablones horizontales del casco
    plank = 0.5 + 0.5 * np.sin(v * 26.0 * math.pi)
    img = np.broadcast_to(_hex_rgb('#2b6f78'), (H, W, 3)).copy()
    # Fondo oxidado-rojizo bajo linea de flotacion
    m_bot = v < 0.48
    img[m_bot[:, 0], :] = _hex_rgb('#7a3222')
    # Franja crema envejecida deslavada
    m_str = (v >= 0.48) & (v < 0.57)
    img[m_str[:, 0], :] = _hex_rgb('#cfc3a6')
    # Borda madera oscura arriba
    m_top = v > 0.88
    img[m_top[:, 0], :] = _hex_rgb('#4f3828')
    img = img * (0.88 + 0.16 * plank[..., None])
    # Vetas de oxido escurriendo verticalmente
    drip = _smoothstep(0.45, 0.85, np.sin(u * 29.0) * np.cos(u * 13.0 + v * 5.0)) * 0.55
    img = img * (1 - drip[..., None]) + _hex_rgb('#8c3c1b') * drip[..., None]
    return img_from_srgb('tex_wreck_hull', img)


def _tex_wreck_deck():
    """Tablones de madera vieja gris-marron empapada con juntas oscuras."""
    H, W = 512, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    n_p = 14
    idx = np.floor(u * n_p)
    rnd = 0.5 + 0.5 * np.sin(idx * 17.3 + 0.9)
    c0, c1 = _hex_rgb('#7a624a'), _hex_rgb('#524032')
    img = c0 * (1 - 0.35 * rnd[..., None]) + c1 * (0.35 * rnd[..., None])
    frac = (u * n_p) % 1.0
    seam = (frac < 0.06) | (frac > 0.94)
    img = np.where(seam[..., None], _hex_rgb('#261d17'), img)
    return img_from_srgb('tex_wreck_deck', img)


def _tex_logbook():
    """Bitacora abierta del capitan: paginas pergamino con rosa de los vientos y lineas escritas."""
    H, W = 256, 256
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#efe0ba'), (H, W, 3)).copy()
    # Lomo central oscuro
    spine = np.abs(u - 0.5) < 0.035
    img[:, spine[0], :] = _hex_rgb('#5c3c22')
    # Lineas de escritura en pagina izquierda
    for lv in np.linspace(0.22, 0.82, 7):
        ln = (np.abs(v - lv) < 0.015) & (u > 0.09) & (u < 0.43)
        img[ln] = _hex_rgb('#3b2c20')
    # Rosa de los vientos / mapa en pagina derecha
    du = (u - 0.74) * 2.0
    dv = (v - 0.52) * 2.0
    r = np.hypot(du, dv)
    img[(r > 0.24) & (r < 0.28)] = _hex_rgb('#8c3322')
    cross = ((np.abs(du) < 0.035) | (np.abs(dv) < 0.035)) & (r < 0.30)
    img[cross] = _hex_rgb('#1d4b59')
    return img_from_srgb('tex_logbook', img)


def pecio():
    """El Pecio del «Estrella del Sur» (~13m largo, inclinado 13 deg a estribor, enterrado en arena).
    Con casco agrietado/costillas visibles, cabina vacia, mastil partido, timon de madera y bitacora abierta!"""
    mat_hull = mat_image_uv('wr_hull', _tex_wreck_hull(), top_lift=0.14,
                            grime_hex='#446e4c', grime_scale=0.65, grime_thr=0.58)
    mat_deck = mat_image_uv('wr_deck', _tex_wreck_deck(), top_lift=0.14,
                            grime_hex='#3d6948', grime_scale=0.70, grime_thr=0.60)
    mat_wood = mat_stylized('wr_wood', '#6e4e35', '#3d2a1c', scale=2.0, var_amt=0.30,
                            top_lift=0.14, grime_hex='#466e4a', grime_scale=0.8, grime_thr=0.62)
    mat_cab = mat_stylized('wr_cab', '#b8b09c', '#7d7564', scale=1.5, var_amt=0.28,
                           top_lift=0.15, grime_hex='#8a3e1c', grime_scale=0.9, grime_thr=0.60)
    mat_roof = mat_stylized('wr_roof', '#993d28', '#5c2216', scale=1.8, var_amt=0.30,
                            top_lift=0.14, grime_hex='#4a704c', grime_scale=0.8, grime_thr=0.62)
    mat_dark = mat_stylized('wr_dark', '#141d24', '#090e12', scale=4.0, var_amt=0.12, top_lift=0.04)
    mat_rust = mat_stylized('wr_rust', '#8f3e1b', '#4d200e', scale=2.8, var_amt=0.35, top_lift=0.14)
    mat_brass = mat_stylized('wr_br', '#c99c38', '#7d5b1a', scale=4.0, var_amt=0.28, top_lift=0.18)
    mat_book = mat_image_uv('wr_book', _tex_logbook(), top_lift=0.16)
    mat_coral = mat_stylized('wr_co', '#f07265', '#c23e4a', scale=2.0, var_amt=0.25, top_lift=0.18)
    mat_barn = mat_stylized('wr_bn', '#e6dec8', '#b5aa91', scale=4.0, var_amt=0.25, top_lift=0.16)
    mat_bh = mat_stylized('wr_bh', '#292422', '#141110', scale=4.0, var_amt=0.1, top_lift=0.05)

    objs = []

    # ---- A. CASCO PESQUERO (~12.4m largo: proa Y=-6.2 a popa Y=+6.2, manga 4.4m) ----
    # Construimos en coords locales de barco con quilla en Z=0.0 y cubierta en Z=2.05m
    stations = [
        (-6.20, 0.16, 0.10, 0.95, 2.95),  # Proa alta dramatica
        (-5.20, 1.05, 0.62, 0.25, 2.75),
        (-3.60, 1.85, 1.35, 0.00, 2.55),
        (-1.60, 2.15, 1.75, 0.00, 2.42),
        ( 0.60, 2.18, 1.80, 0.00, 2.38),
        ( 2.80, 2.02, 1.65, 0.15, 2.40),
        ( 4.80, 1.76, 1.38, 0.45, 2.48),
        ( 6.00, 1.50, 1.15, 0.72, 2.55),  # Espejo de popa
    ]

    bm = bmesh.new()
    uv = _ensure_uv(bm)

    def st_pts(y, bd, bc, zk, zg):
        z_ch = zk + (1.25 - zk) * 0.42
        z_wl = 1.30
        return [
            (-bd * 0.96, y, zg), (-bd * 1.02, y, 1.85), (-bc * 1.02, y, z_wl), (-bc * 0.78, y, z_ch),
            (0.0, y, zk),
            (bc * 0.78, y, z_ch), (bc * 1.02, y, z_wl), (bd * 1.02, y, 1.85), (bd * 0.96, y, zg),
            (bd * 0.86, y, zg), (bd * 0.84, y, 2.02), (-bd * 0.84, y, 2.02), (-bd * 0.86, y, zg),
        ]

    rings = [[bm.verts.new(p) for p in st_pts(*st)] for st in stations]
    for si in range(len(rings) - 1):
        r0, r1 = rings[si], rings[si + 1]
        for k in range(13):
            kn = (k + 1) % 13
            if k == 10:
                continue
            # BRECHA dramatica en babor medio (estaciones 2..4, tablas superiores k=0,1,11,12) -> se ven las costillas!
            if si in (2, 3) and k in (0, 12):
                continue
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            for l in f.loops:
                l[uv].uv = ((l.vert.co.y + 6.2) / 12.4, max(0.0, min(1.0, l.vert.co.z / 3.0)))

    # Cerrar proa y espejo de popa 100% hermeticos
    r0 = rings[0]
    cb = bm.verts.new((0, -6.32, 1.85))
    for k in range(8):
        f = bm.faces.new((r0[k + 1], r0[k], cb))
        for l in f.loops: l[uv].uv = (0.02, max(0.0, min(1.0, l.vert.co.z / 3.0)))
    f_bt = bm.faces.new((r0[0], r0[12], r0[9], r0[8]))
    for l in f_bt.loops: l[uv].uv = (0.02, 0.95)

    rn = rings[-1]
    cs = bm.verts.new((0, 6.08, 1.65))
    for k in range(8):
        f = bm.faces.new((rn[k], rn[k + 1], cs))
        for l in f.loops: l[uv].uv = (0.98, max(0.0, min(1.0, l.vert.co.z / 3.0)))
    for fl in [(rn[8], rn[0], cs), (rn[8], rn[9], rn[12], rn[0]), (rn[9], rn[10], rn[11], rn[12])]:
        f = bm.faces.new(fl)
        for l in f.loops: l[uv].uv = (0.98, max(0.0, min(1.0, l.vert.co.z / 3.0)))

    objs.append(_new_obj('wr_hull_m', bm, mat_hull, True))

    # Cubierta de madera envejecida en Z = 2.02m
    bm_d = bmesh.new()
    uv_d = _ensure_uv(bm_d)
    dl = [bm_d.verts.new((-st[1] * 0.87, st[0], 2.02)) for st in stations]
    dr = [bm_d.verts.new(( st[1] * 0.87, st[0], 2.02)) for st in stations]
    for i in range(len(stations) - 1):
        f = bm_d.faces.new((dl[i], dr[i], dr[i + 1], dl[i + 1]))
        for l in f.loops: l[uv_d].uv = (l.vert.co.x / 4.2 + 0.5, l.vert.co.y / 12.0 + 0.5)
    objs.append(_new_obj('wr_deck_m', bm_d, mat_deck, False))

    # Costillas de madera expuestas en la brecha de babor (-X, Y=-3.2..+0.2) + tablas partidas!
    for ry in (-3.0, -2.1, -1.2, -0.3, 0.5):
        objs.append(make_tube(f'rib_{ry}', [
            (-1.65, ry, 1.45), (-2.05, ry, 1.95), (-1.92, ry, 2.52)
        ], rad=0.075, segs=6, subs=1, mat=mat_wood))
    # Cinton de madera roto
    objs.append(make_tube('rub_r', [(st[1] * 0.99, st[0], st[4]) for st in stations], rad=0.09, segs=6, subs=2, mat=mat_wood))
    objs.append(make_tube('rub_la', [(-st[1] * 0.99, st[0], st[4]) for st in stations[:3]], rad=0.09, segs=6, subs=1, mat=mat_wood))
    objs.append(make_tube('rub_lb', [(-st[1] * 0.99, st[0], st[4]) for st in stations[4:]], rad=0.09, segs=6, subs=1, mat=mat_wood))

    # ---- B. TIMONERA / CABINA ENVEJECIDA CON OJOS DE BUEY VACIOS (Y=-1.8..+1.1m) ----
    objs.append(make_bevel_box('cab', (0, -0.35, 3.05), (1.18, 1.42, 1.05), bevel=0.10, segs=2, mat=mat_cab))
    # Techo oxidado ligeramente ladeado
    objs.append(make_bevel_box('roof', (0.04, -0.42, 4.18), (1.38, 1.65, 0.12),
                               bevel=0.05, segs=1, rot_deg=(2, 3, 0), mat=mat_roof))
    # Parabrisas oscuros vacios + tablones clavados rotos
    objs.append(make_bevel_box('ws_f', (0, -1.78, 3.38), (0.95, 0.06, 0.38), bevel=0.02, segs=1, mat=mat_wood))
    for wx in (-0.56, 0.0, 0.56):
        objs.append(make_bevel_box(f'ws_{wx}', (wx, -1.81, 3.38), (0.22, 0.04, 0.28), bevel=0.008, segs=1, mat=mat_dark))
    # 2 ojos de buey oscuros vacios con marco oxidado en cada lado
    for sx in (-1, 1):
        for py in (-0.95, 0.25):
            objs.append(make_torus(f'ph_{sx}_{py}', (sx * 1.19, py, 3.35), 0.24, 0.048,
                                   maj_segs=12, min_segs=5, rot_deg=(0, 90, 0), mat=mat_rust))
            objs.append(make_cyl(f'phh_{sx}_{py}', (sx * 1.18, py, 3.35), 0.21, 0.04,
                                 segs=10, rot_deg=(0, 90, 0), mat=mat_dark))
    # Puerta trasera entreabierta/caida
    objs.append(make_bevel_box('door_hole', (0, 1.07, 2.86), (0.44, 0.05, 0.78), bevel=0.01, segs=1, mat=mat_dark))
    objs.append(make_bevel_box('door_leaf', (0.46, 1.32, 2.84), (0.42, 0.04, 0.76),
                               bevel=0.015, segs=1, rot_deg=(0, 4, -52), mat=mat_wood))

    # ---- C. MASTIL PARTIDO CON VERGA INCLINADA Y JARCIAS ENREDADAS ----
    objs.append(make_cyl('mast_lo', (0, -2.65, 3.95), 0.14, 3.90, segs=8, bevel=0.02, mat=mat_wood, r_top=0.11))
    # Punta superior quebrada cayendo en angulo hacia babor-popa
    objs.append(make_cyl('mast_brk', (-0.75, -1.95, 5.55), 0.10, 2.60, segs=8, bevel=0.015,
                         rot_deg=(28, -42, 12), mat=mat_wood, r_top=0.065))
    objs.append(make_cyl('xbar', (-0.42, -2.25, 5.15), 0.065, 2.25, segs=6,
                         rot_deg=(12, 68, -18), mat=mat_wood))
    # Cables / jarcias colgando
    objs.append(make_tube('rig1', [(0, -2.65, 5.65), (-0.9, -4.1, 4.0), (-0.3, -5.6, 2.85)], rad=0.032, segs=5, subs=2, mat=mat_rust))
    objs.append(make_tube('rig2', [(-1.2, -1.5, 5.9), (0.4, 0.3, 4.45), (1.5, 2.6, 2.45)], rad=0.032, segs=5, subs=2, mat=mat_rust))

    # ---- D. AREA HEROICA DE POPA: TIMON DE MADERA + ATRIL CON BITACORA ABIERTA DEL CAPITAN! ----
    # En cubierta trasera abierta (Y = +2.8..+4.2m, Z = 2.02m) -> claramente visible y accesible!
    helm_local = Vector((0.0, 3.20, 2.85))
    objs.append(make_bevel_box('helm_ped', (0.0, 3.35, 2.52), (0.34, 0.28, 0.50), bevel=0.04, segs=1, mat=mat_wood))
    # Timon clasico de barco (aro + 8 rayos + manijas)
    objs.append(make_torus('wheel_r', (0.0, 3.04, 3.05), 0.44, 0.045, maj_segs=16, min_segs=6,
                           rot_deg=(90, 0, 0), mat=mat_wood))
    objs.append(make_cyl('wheel_h', (0.0, 3.08, 3.05), 0.10, 0.16, segs=8, rot_deg=(90, 0, 0), mat=mat_brass))
    for k in range(8):
        a = k * math.pi / 4.0
        objs.append(make_cyl(f'wsp_{k}', (0.28 * math.cos(a), 3.04, 3.05 + 0.28 * math.sin(a)),
                             0.025, 0.56, segs=5, rot_deg=(0, 90 - math.degrees(a), 0), mat=mat_wood))

    # Atril / Cofre de la Bitacora del Capitan justo junto al timon!
    objs.append(make_bevel_box('chest', (-0.82, 2.95, 2.38), (0.38, 0.30, 0.36), bevel=0.03, segs=1,
                               rot_deg=(0, 0, 18), mat=mat_wood))
    objs.append(make_bevel_box('book_cov', (-0.82, 2.95, 2.78), (0.34, 0.24, 0.03), bevel=0.01, segs=1,
                               rot_deg=(-14, 0, 18), mat=mat_rust))
    # Paginas abiertas iluminadas de la bitacora
    bm_b = bmesh.new()
    uv_b = _ensure_uv(bm_b)
    bv = [bm_b.verts.new(p) for p in [(-0.30, -0.20, 0.035), (0.30, -0.20, 0.035),
                                       (0.30, 0.20, 0.035), (-0.30, 0.20, 0.035)]]
    fb = bm_b.faces.new(tuple(bv))
    for l, uvv in zip(fb.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        l[uv_b].uv = uvv
    Rm_b = Euler((math.radians(-14), 0, math.radians(18)), 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm_b, matrix=Matrix.Translation((-0.82, 2.95, 2.78)) @ Rm_b, verts=bm_b.verts)
    objs.append(_new_obj('logbook_pg', bm_b, mat_book, False))

    # ---- E. QUILLA, TIMON DE POPA, HELICE, CORALES Y PERCEBES ----
    objs.append(make_bevel_box('keel', (0, 0.0, -0.05), (0.16, 4.8, 0.26), bevel=0.05, segs=1, mat=mat_rust))
    objs.append(make_bevel_box('rudder', (0, 6.18, 0.85), (0.10, 0.42, 0.72), bevel=0.03, segs=1, mat=mat_wood))
    objs.append(make_sphere('prop_h', (0, 5.72, 0.60), 0.16, 8, 6, mat=mat_brass))
    for k in range(3):
        a = k * 2.0 * math.pi / 3.0
        objs.append(make_sphere(f'pbl_{k}', (0.36 * math.cos(a), 5.74, 0.60 + 0.36 * math.sin(a)),
                                (0.30, 0.05, 0.14), 6, 4, (20, -math.degrees(a), 0), mat=mat_brass))
    # Cabrestante / molinete oxidado en cubierta de proa + tablones astillados en la brecha
    objs.append(make_cyl('winch', (0.0, -4.15, 2.38), 0.28, 0.92, segs=10, bevel=0.03,
                         rot_deg=(0, 90, 0), mat=mat_rust))
    for sx in (-0.52, 0.52):
        objs.append(make_bevel_box(f'wsup_{sx}', (sx, -4.15, 2.28), (0.09, 0.26, 0.28),
                                   bevel=0.02, segs=1, mat=mat_rust))
    # Corales ramificados reales colonizando la proa, techo y popa + percebes
    mat_ctip = mat_stylized('wr_ct', '#ffd9bf', '#ff9ca6', scale=3.0, var_amt=0.20, top_lift=0.20)
    for idx, (pos, sc) in enumerate([
        ((1.55, -3.2, 2.15), 1.05),
        ((-1.15, -4.4, 2.35), 0.95),
        ((0.75, -0.8, 4.25), 0.85),
        ((1.45, 4.1, 2.20), 0.95),
    ]):
        objs += make_coral_cluster(f'wco_{idx}', pos, mat_coral, mat_ctip, scale=sc, seed=30 + idx)
    objs += make_barnacles('wr_bn', [
        ((1.95, -2.0, 1.45), (0.95, -0.2, 0.2), 0.20),
        ((2.05, -1.5, 1.30), (0.95, -0.1, 0.1), 0.16),
        ((1.88, -2.5, 1.60), (0.92, -0.25, 0.25), 0.15),
        ((-1.75, 2.8, 1.55), (-0.95, 0.1, 0.2), 0.19),
        ((-1.68, 3.2, 1.42), (-0.92, 0.15, 0.15), 0.15),
    ], mat_barn, mat_bh)

    # ---- F. INCLINAR TODO EL PECIO DE FORMA NATURAL Y ASENTARLO EN EL FONDO (Z_min ~ -0.75m!) ----
    # Inclinacion dramatica: 13 deg roll a estribor (rot Y), -4 deg proa hundida (rot X), bajado -0.45m en Z
    tilt_M = Matrix.Translation((0.0, 0.0, -0.48)) @ Euler((math.radians(-4.0), math.radians(13.0), 0.0), 'XYZ').to_matrix().to_4x4()
    for o in objs:
        o.matrix_world = tilt_M @ o.matrix_world

    # Calcular posicion exacta del punto de interaccion Timon/Bitacora en coordenadas Godot!
    helm_b = tilt_M @ Vector((-0.35, 3.05, 2.95))
    helm_godot = (helm_b.x, helm_b.z, -helm_b.y)

    finalizar_y_hornear(
        'pecio', objs, tex=1024, rug=0.72, ao=0.55, ao_dist=1.8, max_tris=5400,
        vistas=((38, 18), (-138, 18), (125, 24)), zoom=1.12, tam=420, centrar=False
    )
    print(f'>> [LANDMARK] pecio helm/logbook point (Godot): ({helm_godot[0]:.2f}, {helm_godot[1]:.2f}, {helm_godot[2]:.2f})', flush=True)


# ==============================================================================
# 3. RUINAS_ARCO (El Santuario Hundido — ~11.5m W x 8.2m H x 9.5m D)
# ==============================================================================

def _tex_frieze_whale():
    """Relieve tallado antiguo en piedra: ballena majestuosa y ondas concentricas de sonar/marea."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    stone = _hex_rgb('#9aa69e')
    carve_dk = _hex_rgb('#4d5c58')
    carve_lt = _hex_rgb('#c9d4c7')
    glow_t = _hex_rgb('#5ad6cf')
    img = np.broadcast_to(stone, (H, W, 3)).copy()

    # Marco tallado perimetral
    border = (v < 0.10) | (v > 0.90) | (u < 0.03) | (u > 0.97)
    in_b = (v < 0.14) | (v > 0.86) | (u < 0.05) | (u > 0.95)
    img[in_b] = carve_dk
    img[border] = carve_lt

    # Ondas concentricas de marea/sonar irradiando a ambos lados (u=0.18 y u=0.82)
    for uc in (0.16, 0.84):
        du = (u - uc) * 2.0
        dv = v - 0.50
        r = np.hypot(du, dv)
        for rr in (0.12, 0.21, 0.30):
            ring = np.abs(r - rr) < 0.018
            img[ring & (v > 0.15) & (v < 0.85)] = glow_t

    # Silueta tallada de ballena al centro (u en 0.34..0.66)
    du = (u - 0.48) * 2.2
    dv = v - 0.50
    # Cuerpo ovalado de la ballena + aleta caudal a la derecha
    body = ((du / 0.30) ** 2 + ((dv - 0.03 * np.sin(du * 4.0)) / 0.18) ** 2) < 1.0
    tail_st = (du > 0.22) & (du < 0.42) & (np.abs(dv - 0.04) < (0.10 * (1.0 - (du - 0.22) / 0.26)))
    fluke_u = np.hypot((du - 0.44) * 1.4, dv - 0.14) < 0.10
    fluke_d = np.hypot((du - 0.44) * 1.4, dv + 0.04) < 0.09
    whale = body | tail_st | fluke_u | fluke_d
    # Borde tallado oscuro + relieve claro
    img[whale] = carve_lt
    eye = np.hypot((u - 0.39) * 2.2, v - 0.52) < 0.024
    img[eye] = glow_t
    # Onda marina debajo de la ballena
    wave = (np.abs(v - (0.24 + 0.035 * np.sin(u * 16.0 * math.pi))) < 0.018) & (u > 0.26) & (u < 0.74)
    img[wave] = carve_dk
    return img_from_srgb('tex_frieze', img)


def _tex_pearl_iridescent():
    """Perla gigante iridiscente: turquesa nacarado, destello rosa-lavanda y corona dorada luminosa."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    c_bot = _hex_rgb('#3ce6e0')
    c_mid = _hex_rgb('#d8faff')
    c_irid = _hex_rgb('#f7b8f0')
    c_gold = _hex_rgb('#fff6cf')
    t = _smoothstep(0.05, 0.95, v)
    img = c_bot * (1 - t[..., None]) + c_mid * t[..., None]
    # Banda opalescente diagonal rosa-dorada
    sw = 0.5 + 0.5 * np.sin(u * 4.0 * math.pi + v * 5.0)
    img = img * (1 - 0.32 * sw[..., None]) + c_irid * (0.32 * sw[..., None])
    # Brillo cenital dorado-blanco intenso
    hi = _smoothstep(0.65, 0.98, v)
    img = img * (1 - 0.55 * hi[..., None]) + c_gold * (0.55 * hi[..., None])
    return img_from_srgb('tex_pearl', img)


def _tex_altar_rings():
    """Caras talladas del altar con anillos concentricos de eco/sonar turquesa."""
    H, W = 256, 256
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#8e9e96'), (H, W, 3)).copy()
    r = np.hypot(u - 0.5, v - 0.5)
    for rr in (0.12, 0.24, 0.36):
        ring = np.abs(r - rr) < 0.025
        img[ring] = _hex_rgb('#4ee8de')
    frame = (u < 0.07) | (u > 0.93) | (v < 0.07) | (v > 0.93)
    img[frame] = _hex_rgb('#5d6e67')
    return img_from_srgb('tex_altar', img)


def ruinas_arco():
    """El Santuario Hundido (~11.5m W x 8.2m H x 9.5m D).
    Plaza escalonada en piedra coralina + 6 columnas estriadas en herradura + dintel monumental con relieve
    de ballena + altar central tallado sosteniendo una perla iridiscente gigante en Godot (0, 2.55, 0)!"""
    mat_stone = mat_stylized('ru_st', '#99a89d', '#6b7a73', scale=0.60, var_amt=0.32,
                             top_lift=0.18, grime_hex='#498c5f', grime_scale=0.55, grime_thr=0.54)
    mat_moss = mat_stylized('ru_ms', '#6f857b', '#4d6159', scale=0.80, var_amt=0.30,
                            top_lift=0.16, grime_hex='#3f8756', grime_scale=0.65, grime_thr=0.48)
    mat_frieze = mat_image_uv('ru_fr', _tex_frieze_whale(), top_lift=0.14,
                              grime_hex='#468058', grime_scale=0.8, grime_thr=0.70)
    mat_altar = mat_image_uv('ru_al', _tex_altar_rings(), top_lift=0.14)
    mat_pearl = mat_image_uv('ru_pl', _tex_pearl_iridescent(), top_lift=0.22, glossy_fake=0.82)
    mat_coral = mat_stylized('ru_co', '#ff8c73', '#d94c66', scale=2.0, var_amt=0.25, top_lift=0.18)

    objs = []

    # ---- A. PLAZA CIRCULAR ESCALONADA (enterrada hasta Z=-0.90m, piso superior en Z=+0.55m) ----
    objs.append(make_cyl('plinth_lo', (0, 0, -0.35), 5.60, 1.12, segs=12, bevel=0.09, mat=mat_moss, r_top=5.35))
    objs.append(make_cyl('plinth_hi', (0, 0,  0.35), 4.75, 0.42, segs=12, bevel=0.06, mat=mat_stone, r_top=4.62))

    # ---- B. 6 COLUMNAS ESTRIADAS EN HERRADURA (abierto al frente -Y -> Godot +Z!) ----
    def add_pillar(tag, x, y, height, broken=False, tilt=(0, 0, 0)):
        """Columna antigua con basa cuadrada, fuste acanalado y capitel (o tope quebrado)."""
        # Basa en Z=0.55
        objs.append(make_bevel_box(f'{tag}_b1', (x, y, 0.72), (0.64, 0.64, 0.18), bevel=0.04, segs=1, mat=mat_moss))
        objs.append(make_cyl(f'{tag}_b2', (x, y, 0.96), 0.56, 0.18, segs=12, bevel=0.03, mat=mat_stone))
        # Fuste acanalado (lathe con 12 estrias!)
        h_sh = height - 0.55 - (0.35 if not broken else 0.0)
        z0 = 1.02
        prof = [(0.46, z0), (0.44, z0 + h_sh * 0.5), (0.41, z0 + h_sh)]
        def flute(px, py, pz, a, t):
            fl = 1.0 + 0.055 * math.cos(a * 10.0)
            # Si esta quebrada, corte diagonal irregular arriba!
            if broken and t > 0.75:
                pz += 0.36 * math.cos(a + 0.6) * ((t - 0.75) / 0.25)
            return px * fl + x, py * fl + y, pz
        sh = make_lathe(f'{tag}_sh', prof, segs=16, mat=mat_stone, deform=flute)
        objs.append(sh)
        if not broken:
            zt = z0 + h_sh
            objs.append(make_cyl(f'{tag}_c1', (x, y, zt + 0.12), 0.44, 0.20, segs=12, bevel=0.03,
                                 mat=mat_stone, r_top=0.60))
            objs.append(make_bevel_box(f'{tag}_c2', (x, y, zt + 0.32), (0.66, 0.66, 0.14),
                                       bevel=0.035, segs=1, mat=mat_moss))

    # 2 Columnas traseras monumentales que sostienen el arco-dintel (Y=+3.45m -> fondo del santuario!)
    add_pillar('col_bl', -2.45,  3.45, 6.20, broken=False)
    add_pillar('col_br',  2.45,  3.45, 6.20, broken=False)
    # 2 Columnas laterales intermedias (izquierda intacta alta, derecha quebrada!)
    add_pillar('col_ml', -4.15,  0.55, 5.10, broken=False)
    add_pillar('col_mr',  4.15,  0.55, 3.85, broken=True)
    # 2 Columnas centinelas frontales enmarcando la entrada abierta (-Y -> Godot +Z!)
    add_pillar('col_fl', -3.65, -2.55, 3.25, broken=True)
    add_pillar('col_fr',  3.65, -2.55, 2.55, broken=True)

    # Tambor de columna caido descansando en el borde derecho de la plaza (detalle narrativo!)
    objs.append(make_cyl('fallen_col', (3.15, -0.75, 0.92), 0.42, 1.45, segs=12, bevel=0.04,
                         rot_deg=(78, 12, 34), mat=mat_moss))

    # ---- C. DINTEL MONUMENTAL Y FRISO TALLADO DE BALLENA + FRONTÓN PARTIDO ----
    # Viga arquitrabe reposando sobre col_bl y col_br (Z=6.45..7.55)
    objs.append(make_bevel_box('lintel', (0, 3.45, 6.95), (3.45, 0.68, 0.56), bevel=0.06, segs=1, mat=mat_stone))
    # Placa frontal del friso mirando hacia el frente (-Y -> Godot +Z!) con relieve nitido de ballena y ondas
    bm_f = bmesh.new()
    uv_f = _ensure_uv(bm_f)
    fv = [bm_f.verts.new(p) for p in [(-3.05, 2.75, 6.48), (3.05, 2.75, 6.48),
                                       (3.05, 2.75, 7.42), (-3.05, 2.75, 7.42)]]
    ff = bm_f.faces.new((fv[0], fv[3], fv[2], fv[1]))
    for l, uvv in zip(ff.loops, [(0, 0), (0, 1), (1, 1), (1, 0)]):
        l[uv_f].uv = uvv
    objs.append(_new_obj('frieze_panel', bm_f, mat_frieze, False))
    # Cornisa y fronton antiguo parcialmente derrumbado en la cima (Z=7.55..8.25)
    objs.append(make_bevel_box('cornice', (0, 3.45, 7.62), (3.72, 0.84, 0.14), bevel=0.04, segs=1, mat=mat_moss))
    objs.append(make_bevel_box('ped_l', (-1.55, 3.45, 7.98), (1.45, 0.58, 0.24),
                               bevel=0.05, segs=1, rot_deg=(0, -14, 0), mat=mat_stone))
    objs.append(make_bevel_box('ped_r', ( 1.45, 3.45, 7.94), (1.20, 0.58, 0.22),
                               bevel=0.05, segs=1, rot_deg=(0, 16, 0), mat=mat_stone))
    # Viga lateral parcial conectando col_bl -> col_ml
    objs.append(make_bevel_box('side_beam', (-3.30, 2.00, 5.45), (0.50, 1.85, 0.36),
                               bevel=0.05, segs=1, rot_deg=(-8, 0, -28), mat=mat_moss))

    # ---- D. ALTAR CENTRAL TALLADO + PERLA GIGANTE IRIDISCENTE EN (0, 0, 2.55) -> Godot (0, 2.55, 0)! ----
    objs.append(make_cyl('alt_base', (0, 0, 0.74), 1.32, 0.38, segs=8, bevel=0.04, mat=mat_moss))
    objs.append(make_bevel_box('alt_body', (0, 0, 1.36), (0.72, 0.72, 0.46), bevel=0.05, segs=1, mat=mat_altar))
    objs.append(make_cyl('alt_top', (0, 0, 1.92), 0.96, 0.22, segs=8, bevel=0.04, mat=mat_stone))
    # 4 petalos de piedra esculpida abrazando la perla luminosa
    for k in range(4):
        a = k * math.pi / 2.0 + math.pi / 4.0
        objs.append(make_tube(f'crad_{k}', [
            (0.45 * math.cos(a), 0.45 * math.sin(a), 1.98),
            (0.68 * math.cos(a), 0.68 * math.sin(a), 2.30),
            (0.62 * math.cos(a), 0.62 * math.sin(a), 2.66),
        ], rad=[0.11, 0.09, 0.05], segs=6, subs=2, mat=mat_stone))

    # Perla gigante iridiscente luminosa!
    objs.append(make_sphere('pearl_orb', (0, 0, 2.55), 0.62, 16, 12, mat=mat_pearl))

    # Corales ramificados vivos y piedras musgosas en bases de columnas
    mat_rtip = mat_stylized('ru_ct', '#ffe2c7', '#ffa69e', scale=3.0, var_amt=0.20, top_lift=0.20)
    for idx, pos in enumerate([(-4.5, -1.8, 0.45), (4.4, -1.6, 0.45), (-3.1, 4.0, 0.45), (3.2, 3.9, 0.45)]):
        objs += make_coral_cluster(f'rco_{idx}', pos, mat_coral, mat_rtip, scale=1.05, seed=40 + idx)
    for idx, (pos, rad) in enumerate([((-4.9, 1.8, 0.05), (0.75, 0.65, 0.50)), ((4.8, 1.9, 0.05), (0.70, 0.60, 0.48))]):
        objs.append(make_crag_rock(f'rrk_{idx}', pos, rad, seed=50 + idx, mat=mat_moss, crag=0.22))

    finalizar_y_hornear(
        'ruinas_arco', objs, tex=1024, rug=0.64, ao=0.52, ao_dist=2.0, max_tris=5300,
        vistas=((28, 18), (-145, 20), (0, 12)), zoom=1.12, tam=420, centrar=False
    )
    print('>> [LANDMARK] ruinas_arco central altar top (Godot): (0.00, 2.03, 0.00), pearl orb center (Godot): (0.00, 2.55, 0.00)', flush=True)


MODELOS = {
    'arco_cueva': arco_cueva,
    'pecio': pecio,
    'ruinas_arco': ruinas_arco,
}


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
    targets = list(MODELOS.keys()) if (not args or args[0] == 'all') else args
    for name in targets:
        if name not in MODELOS:
            print(f'Modelo desconocido: {name}', file=sys.stderr)
            sys.exit(1)
        limpiar()
        MODELOS[name]()
