"""Modelos de superficie y trampas de rescate v2 para Marea Limpia:
  - barco (pesquero/investigacion rico por arriba y debajo del agua, cubierta plana en Y=+0.75m Godot)
  - isla_palma (palmera tropical estilizada con tronco anillado, cocos, frondas recortadas y rocas)
  - muelle (muelle de madera con pilotes, cuerdas, estacion de reciclaje, sombrilla y letrero)
  - trampa_red (enredo abierto de red fantasma ~1.8m con boyas naranjas para ver al animal atrapado)
  - trampa_anillos (trampa abierta de anillos plasticos + cintas ~1.2m alrededor del animal)

Frente = -Y en Blender (+Z en Godot), Arriba = +Z en Blender (+Y en Godot). Unidades en metros.
Uso:
  blender -b -P blender/superficie_v2.py -- barco
  blender -b -P blender/superficie_v2.py -- all
"""
import sys, os, math, time, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
from comun import limpiar, exportar, guardar, foto, lin, srgb
from basura_v2 import (
    _new_obj, _ensure_uv, _hex_rgb, _smoothstep, img_from_srgb,
    make_lathe, make_bevel_box, make_cyl, make_sphere, make_tube, make_torus,
    mat_stylized, mat_image_uv, finalizar_y_hornear
)


# ==============================================================================
# TEXTURAS GRAFICAS NITIDAS (MADERA, CASCO, RECYCLING, LETRERO, SOMBRILLA)
# ==============================================================================

def _tex_wood_planks(name='wood_planks', base='#c98447', dark='#9e602e', seam='#4a2c16',
                     n_planks=12, H=512, W=512):
    """Tablones de madera de teca calida con variacion por tabla, veta suave y calafateado nitido."""
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    c0, c1, cs = _hex_rgb(base), _hex_rgb(dark), _hex_rgb(seam)
    idx = np.floor(u * n_planks)
    # Tono ligeramente distinto por tabla
    rnd_p = 0.5 + 0.5 * np.sin(idx * 12.9898 + 1.7)
    img = c0 * (1.0 - 0.35 * rnd_p[..., None]) + c1 * (0.35 * rnd_p[..., None])
    # Veta longitudinal suave
    grain = 0.5 + 0.5 * np.sin(v * 34.0 + idx * 3.1 + 1.8 * np.sin(u * n_planks * 6.0))
    img = img * (0.91 + 0.14 * grain[..., None])
    # Juntas negras finas entre tablones
    frac = (u * n_planks) % 1.0
    seam_x = (frac < 0.055) | (frac > 0.945)
    # Cortes transversales escalonados por tabla
    v_off = (v + (idx * 0.37) % 1.0) % 0.5
    seam_y = v_off < 0.012
    seam_m = seam_x | seam_y
    img = np.where(seam_m[..., None], cs, img)
    return img_from_srgb(name, img)


def _tex_window_glass(name='win_glass'):
    """Cristal marino turquesa con reflejo diagonal de cielo soleado."""
    H, W = 256, 256
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    c_bot = _hex_rgb('#1d728a')
    c_top = _hex_rgb('#7cecf5')
    t = _smoothstep(0.05, 0.95, v)
    img = c_bot * (1 - t[..., None]) + c_top * t[..., None]
    # Dos reflejos diagonales nitidos estilo caricatura
    d1 = np.abs((u * 0.85 + v * 0.65) - 0.72)
    d2 = np.abs((u * 0.85 + v * 0.65) - 0.92)
    s1 = 1.0 - _smoothstep(0.05, 0.075, d1)
    s2 = 1.0 - _smoothstep(0.022, 0.036, d2)
    glint = np.clip(s1 * 0.65 + s2 * 0.55, 0, 1)
    img = img * (1 - glint[..., None]) + _hex_rgb('#f2ffff') * glint[..., None]
    return img_from_srgb(name, img)


def _tex_lifebuoy(name='buoy_ring'):
    """Salvavidas naranja brillante con 4 bandas blancas nitidas."""
    H, W = 128, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    img = np.broadcast_to(_hex_rgb('#ff5a26'), (H, W, 3)).copy()
    for uc in (0.125, 0.375, 0.625, 0.875):
        m = np.abs(u - uc) < 0.048
        img[:, m[0], :] = _hex_rgb('#fffaf0')
    return img_from_srgb(name, img)


def _tex_recycle_crate(name='rec_crate'):
    """Caja azul de reciclaje con icono limpio de 3 flechas blancas en triangulo."""
    H, W = 256, 256
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#1682d6'), (H, W, 3)).copy()
    # Borde superior e inferior turquesa mas oscuro
    frame = (u < 0.08) | (u > 0.92) | (v < 0.08) | (v > 0.92)
    img[frame] = _hex_rgb('#0d599e')
    # Circulo turquesa claro al centro con anillo blanco de reciclaje
    du, dv = u - 0.5, v - 0.5
    r = np.hypot(du, dv)
    img[r < 0.31] = _hex_rgb('#1fb8c9')
    ang = np.arctan2(dv, du)
    # 3 arcos blancos espaciados 120 deg (simbolo limpio de reciclaje!)
    ring = (r > 0.14) & (r < 0.22)
    gap = (np.abs(((ang + math.pi) % (2 * math.pi / 3.0)) - math.pi / 3.0) < 0.72)
    img[ring & gap] = _hex_rgb('#f7fffd')
    # 3 puntas de flecha en cada arco
    for k in range(3):
        a = k * 2 * math.pi / 3.0 + 0.42
        px, py = 0.18 * math.cos(a), 0.18 * math.sin(a)
        tip = np.hypot(du - px, dv - py) < 0.055
        img[tip] = _hex_rgb('#f7fffd')
    return img_from_srgb(name, img)


def _tex_pier_sign(name='pier_sign'):
    """Letrero alegre de madera/turquesa para la estacion de reciclaje y tienda del muelle."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#15a8b8'), (H, W, 3)).copy()
    # Marco amarillo soleado + borde madera
    b_out = (u < 0.04) | (u > 0.96) | (v < 0.08) | (v > 0.92)
    b_in = ((u >= 0.04) & (u < 0.08)) | ((u > 0.92) & (u <= 0.96)) | ((v >= 0.08) & (v < 0.15)) | ((v > 0.85) & (v <= 0.92))
    img[b_out] = _hex_rgb('#7a4822')
    img[b_in] = _hex_rgb('#ffd638')
    # Onda marina blanca en la parte inferior
    w = 0.27 + 0.045 * np.sin(u * 8.0 * math.pi)
    mw = (np.abs(v - w) < 0.032) & (u > 0.10) & (u < 0.90)
    img[mw] = _hex_rgb('#fffef5')
    # Icono circular coral a la izquierda (ancla/tienda) + barras estilizadas a la derecha
    du = (u - 0.25) * 2.0
    dv = v - 0.56
    r = np.hypot(du, dv)
    img[r < 0.21] = _hex_rgb('#ff663d')
    img[(r < 0.14) & (r > 0.085)] = _hex_rgb('#fffef5')
    # Barras limpias estilo rotulo ("MAREA / TIENDA")
    bar1 = (u > 0.42) & (u < 0.86) & (v > 0.60) & (v < 0.72)
    bar2 = (u > 0.42) & (u < 0.74) & (v > 0.43) & (v < 0.53)
    img[bar1] = _hex_rgb('#fffef5')
    img[bar2] = _hex_rgb('#ffe578')
    return img_from_srgb(name, img)


def _tex_hull_paint(name='hull_paint'):
    """Pintura lateral del casco del barco: rojo coral abajo, doble franja marino/amarillo, crema arriba."""
    H, W = 512, 512
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    # v=0 quilla (-1.30m) .. v=1 borda (+1.18m) -> linea de flotacion (Z=0) en v~0.52
    img = np.broadcast_to(_hex_rgb('#f8f2e1'), (H, W, 3)).copy()
    # Fondo rojo coral vivo bajo linea de flotacion
    m_red = v < 0.52
    img[m_red[:, 0], :] = _hex_rgb('#e84533')
    # Franja marina turquesa-azul nitida + raya dorada vibrante encima de flotacion
    m_navy = (v >= 0.52) & (v < 0.62)
    m_gold = (v >= 0.62) & (v < 0.68)
    m_teal = (v >= 0.92) & (v <= 1.0)
    img[m_navy[:, 0], :] = _hex_rgb('#145a82')
    img[m_gold[:, 0], :] = _hex_rgb('#ffd230')
    img[m_teal[:, 0], :] = _hex_rgb('#1aa8b8')
    return img_from_srgb(name, img)


# ==============================================================================
# 1. BARCO (Pesquero / Barco de investigacion marina — cubierta plana en Z=+0.75m!)
# ==============================================================================

def barco():
    """Barco de investigacion/pesca estilizado.
    - Frente = -Y (proa en Y=-4.5m -> Godot +Z=+4.5m), Popa en Y=+4.0m (Godot -Z).
    - Linea de flotacion en Z=0.0m (Godot Y=0.0m).
    - Cubierta plana de madera caminable en Z=+0.75m (Godot Y=+0.75m), ancho ~3.0m, largo ~7.0m.
    - Cabina desplazada hacia popa (Y=+0.65..+2.55m -> Godot Z=-2.55..-0.65m) para dejar amplia cubierta
      abierta en proa/centro (Godot Z=-0.5..+3.5m, donde sube el buzo en Z=+1.35m!).
    """
    mat_hull = mat_image_uv('b_hull', _tex_hull_paint(), top_lift=0.14, glossy_fake=0.22)
    mat_deck = mat_image_uv('b_deck', _tex_wood_planks('barco_deck', '#cf8c4e', '#a36430', '#4f2e16', 14),
                            top_lift=0.12)
    mat_cream = mat_stylized('b_cream', '#faf4e6', '#e0d6be', scale=5.0, var_amt=0.15, top_lift=0.16)
    mat_red = mat_stylized('b_red', '#eb4534', '#bd2b1e', scale=6.0, var_amt=0.18, top_lift=0.16)
    mat_wood = mat_stylized('b_wood', '#9c5a2c', '#6e3c1b', scale=9.0, var_amt=0.24, top_lift=0.14)
    mat_rail = mat_stylized('b_rail', '#edf4f7', '#b8c8d1', scale=10.0, var_amt=0.15,
                            top_lift=0.18, glossy_fake=0.40)
    mat_brass = mat_stylized('b_brass', '#f2bf38', '#bf8a1b', scale=10.0, var_amt=0.22,
                             top_lift=0.22, glossy_fake=0.55)
    mat_glass = mat_image_uv('b_glass', _tex_window_glass(), top_lift=0.12, glossy_fake=0.45)
    mat_buoy = mat_image_uv('b_buoy', _tex_lifebuoy(), top_lift=0.16)
    mat_yel = mat_stylized('b_yel', '#ffd42e', '#d9a416', scale=10.0, var_amt=0.18, top_lift=0.18)
    mat_teal = mat_stylized('b_teal', '#19b8b0', '#0f8280', scale=8.0, var_amt=0.18, top_lift=0.16)
    mat_dk = mat_stylized('b_dk', '#233240', '#141d26', scale=8.0, var_amt=0.16, top_lift=0.10)

    objs = []

    # ---- A. CASCO ESCULPIDO (Loft nautico desde proa afilada Y=-4.55 a popa Y=+4.05) ----
    # Estaciones: (y, half_beam_deck, half_beam_chine, z_keel, z_gunwale)
    stations = [
        (-4.55, 0.14, 0.08,  0.10, 1.32),   # Proa afilada elevada
        (-3.95, 0.78, 0.42, -0.58, 1.24),
        (-3.10, 1.36, 0.92, -0.96, 1.15),
        (-2.00, 1.68, 1.32, -1.16, 1.07),
        (-0.80, 1.80, 1.50, -1.24, 1.02),
        ( 0.50, 1.82, 1.54, -1.24, 1.00),
        ( 1.80, 1.74, 1.46, -1.14, 1.00),
        ( 3.00, 1.56, 1.28, -0.92, 1.01),
        ( 3.95, 1.34, 1.04, -0.62, 1.04),   # Espejo de popa ancho
    ]

    bm = bmesh.new()
    uv = _ensure_uv(bm)
    # 7 puntos transversales por estacion: quilla -> pantoque der -> flotacion der -> borda der -> (simetrico izq)
    # Orden: de estribor (+X) abajo arriba, luego espejo babor (-X)
    # Mas limpio: anillo cerrado desde borda izq -> quilla -> borda der (9 puntos) + puente interno a cubierta
    def station_pts(y, bd, bc, zk, zg):
        z_ch = zk + (0.05 - zk) * 0.45
        z_wl = 0.18
        pts = [
            (-bd * 0.96, y, zg),          # 0: borda babor ext
            (-bd * 1.02, y, 0.62),        # 1: amura babor
            (-bc * 1.02, y, z_wl),        # 2: flotacion babor
            (-bc * 0.78, y, z_ch),        # 3: pantoque babor
            (0.0,        y, zk),          # 4: quilla
            ( bc * 0.78, y, z_ch),        # 5: pantoque estribor
            ( bc * 1.02, y, z_wl),        # 6: flotacion estribor
            ( bd * 1.02, y, 0.62),        # 7: amura estribor
            ( bd * 0.96, y, zg),          # 8: borda estribor ext
        ]
        # Muro interior de borda (regala -> baja a cubierta Z=0.75!)
        pts_in = [
            ( bd * 0.86, y, zg),          # 9: tope borda estribor int
            ( bd * 0.84, y, 0.75),        # 10: pie cubierta estribor
            (-bd * 0.84, y, 0.75),        # 11: pie cubierta babor
            (-bd * 0.86, y, zg),          # 12: tope borda babor int
        ]
        return pts + pts_in

    rings = []
    for si, st in enumerate(stations):
        pts = station_pts(*st)
        ring = [bm.verts.new(p) for p in pts]
        rings.append((ring, si / (len(stations) - 1)))

    # Caras del casco y borda interior
    n_p = 13
    for si in range(len(rings) - 1):
        r0, u0 = rings[si]
        r1, u1 = rings[si + 1]
        for k in range(n_p):
            kn = (k + 1) % n_p
            if k == 10:
                continue  # el piso de cubierta lo ponemos como pieza dedicada de madera plana!
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            # UV vertical mapeado por Z real para que la pintura de flotacion sea 100% horizontal y nitida!
            for l in f.loops:
                vz = (l.vert.co.z + 1.30) / 2.52
                uu = (l.vert.co.y + 4.55) / 8.60
                l[uv].uv = (uu, max(0.0, min(1.0, vz)))

    # Cerrar proa (estacion 0)
    r0 = rings[0][0]
    c_bow = bm.verts.new((0.0, -4.64, 0.65))
    for k in range(8):
        f = bm.faces.new((r0[k + 1], r0[k], c_bow))
        for l in f.loops:
            l[uv].uv = (0.02, max(0.0, min(1.0, (l.vert.co.z + 1.30) / 2.52)))
    # Tapa triangular pequena en punta de proa
    f_bt = bm.faces.new((r0[0], r0[12], r0[9], r0[8]))
    for l in f_bt.loops:
        l[uv].uv = (0.02, 0.96)

    # Cerrar espejo de popa (ultima estacion) 100% hermetico!
    rn = rings[-1][0]
    c_st = bm.verts.new((0.0, 4.00, 0.42))
    for k in range(8):
        f = bm.faces.new((rn[k], rn[k + 1], c_st))
        for l in f.loops:
            l[uv].uv = (0.98, max(0.0, min(1.0, (l.vert.co.z + 1.30) / 2.52)))
    # Cerrar triangulo superior del espejo de popa (entre borda estribor rn[8], borda babor rn[0] y c_st!)
    f_st_top = bm.faces.new((rn[8], rn[0], c_st))
    # Tapa superior de la borda trasera + pared interior de popa hasta cubierta Z=0.75
    f_st_in = bm.faces.new((rn[8], rn[9], rn[12], rn[0]))
    f_st_w = bm.faces.new((rn[9], rn[10], rn[11], rn[12]))
    for ff in (f_st_top, f_st_in, f_st_w):
        for l in ff.loops:
            l[uv].uv = (0.98, max(0.0, min(1.0, (l.vert.co.z + 1.30) / 2.52)))

    objs.append(_new_obj('hull', bm, mat_hull, True))

    # ---- B. CUBIERTA PLANA DE MADERA EN Z = +0.75m ----
    # Sigue el contorno interior del casco exactamente en Z=0.75m!
    bm_d = bmesh.new()
    uv_d = _ensure_uv(bm_d)
    deck_l = [bm_d.verts.new((-st[1] * 0.87, st[0], 0.75)) for st in stations]
    deck_r = [bm_d.verts.new(( st[1] * 0.87, st[0], 0.75)) for st in stations]
    for i in range(len(stations) - 1):
        f = bm_d.faces.new((deck_l[i], deck_r[i], deck_r[i + 1], deck_l[i + 1]))
        for l in f.loops:
            l[uv_d].uv = (l.vert.co.x / 3.4 + 0.5, l.vert.co.y / 8.0 + 0.5)
    objs.append(_new_obj('deck', bm_d, mat_deck, False))

    # ---- C. CINTÓN DE MADERA (RUB RAIL) Y BORDA (incluye popa) ----
    gun_pts_r = [(st[1] * 0.99, st[0], st[4]) for st in stations]
    gun_pts_l = [(-st[1] * 0.99, st[0], st[4]) for st in stations]
    objs.append(make_tube('rub_r', gun_pts_r, rad=0.075, segs=6, subs=2, mat=mat_wood))
    objs.append(make_tube('rub_l', gun_pts_l, rad=0.075, segs=6, subs=2, mat=mat_wood))
    objs.append(make_tube('rub_st', [gun_pts_l[-1], (0.0, 3.98, 1.04), gun_pts_r[-1]],
                          rad=0.075, segs=6, subs=2, mat=mat_wood))

    # ---- D. BARANDAL METALICO CON POSTES (abierto en la escalera de buceo en estribor!) ----
    # Barandal de babor completo + proa hasta estribor antes de la escalera (Y=-4.45..-1.25)
    rail_l = [(-st[1] * 0.90, st[0], st[4] + 0.42) for st in stations[:8]]
    rail_bow_r = [(st[1] * 0.90, st[0], st[4] + 0.42) for st in stations[:4]]  # hasta Y=-2.0
    rail_aft_r = [(st[1] * 0.90, st[0], st[4] + 0.42) for st in stations[5:8]]  # desde Y=+0.5 a +3.0
    rail_bow = list(reversed(rail_l[:4])) + rail_bow_r
    objs.append(make_tube('rail_bow', rail_bow, rad=0.036, segs=6, subs=2, mat=mat_rail))
    objs.append(make_tube('rail_l_aft', rail_l[3:], rad=0.036, segs=6, subs=2, mat=mat_rail))
    objs.append(make_tube('rail_r_aft', rail_aft_r, rad=0.036, segs=6, subs=2, mat=mat_rail))
    # Postes verticales del barandal
    for si in (0, 2, 4, 6, 7):
        st = stations[si]
        objs.append(make_cyl(f'st_l_{si}', (-st[1] * 0.90, st[0], st[4] + 0.21), 0.028, 0.44, segs=6, mat=mat_rail))
    for si in (2, 3, 5, 7):
        st = stations[si]
        objs.append(make_cyl(f'st_r_{si}', (st[1] * 0.90, st[0], st[4] + 0.21), 0.028, 0.44, segs=6, mat=mat_rail))

    # ---- E. ESCALERA DE BUCEO EN ESTRIBOR (X=+1.82, Y=-0.75m, entra al agua hasta Z=-0.85m!) ----
    for dy in (-0.30, 0.30):
        ly = -0.75 + dy
        lpts = [(1.58, ly, 0.78), (1.64, ly, 1.38), (1.84, ly, 1.38), (1.88, ly, 0.60), (1.88, ly, -0.82)]
        objs.append(make_tube(f'lad_s_{dy}', lpts, rad=0.034, segs=6, subs=2, mat=mat_yel))
    for rz in (-0.65, -0.30, 0.05, 0.40, 0.76):
        objs.append(make_bevel_box(f'rung_{rz}', (1.88, -0.75, rz), (0.045, 0.30, 0.024),
                                   bevel=0.008, segs=1, mat=mat_rail))

    # ---- F. CABINA DE INVESTIGACION (Y=+0.75..+2.55m -> Godot Z=-2.55..-0.75m) ----
    # Deja una cubierta delantera amplisima (Y=-3.8..+0.65 -> Godot Z=-0.65..+3.8m) y pasillos laterales!
    cab = make_bevel_box('cabin', (0, 1.65, 1.58), (0.94, 0.90, 0.85), bevel=0.10, segs=2, mat=mat_cream)
    # Techo rojo coral sobresaliente con visera frontal
    roof = make_bevel_box('roof', (0, 1.56, 2.48), (1.12, 1.12, 0.10), bevel=0.055, segs=2, mat=mat_red)
    roof_trim = make_bevel_box('roof_t', (0, 1.56, 2.38), (1.04, 1.04, 0.032), bevel=0.015, segs=1, mat=mat_wood)
    objs += [cab, roof, roof_trim]

    # Parabrisas panoramico frontal (-Y, mirando a proa!) en 3 paneles enmarcados
    objs.append(make_bevel_box('ws_frame', (0, 0.75, 1.88), (0.78, 0.045, 0.34), bevel=0.02, segs=1, mat=mat_dk))
    for wx in (-0.48, 0.0, 0.48):
        objs.append(make_bevel_box(f'ws_{wx}', (wx, 0.725, 1.88), (0.20, 0.022, 0.27), bevel=0.008, segs=1, mat=mat_glass))

    # 2 ojos de buey (portholes) con marco de laton a CADA lado de la cabina
    for sx in (-1, 1):
        for py in (1.28, 2.02):
            objs.append(make_torus(f'ph_r_{sx}_{py}', (sx * 0.95, py, 1.86), 0.21, 0.042,
                                   maj_segs=14, min_segs=6, rot_deg=(0, 90, 0), mat=mat_brass))
            objs.append(make_cyl(f'ph_g_{sx}_{py}', (sx * 0.945, py, 1.86), 0.195, 0.03,
                                 segs=12, rot_deg=(0, 90, 0), mat=mat_glass))

    # Puerta de madera trasera (+Y) con ventanita y manija dorada
    objs.append(make_bevel_box('door', (0, 2.55, 1.48), (0.36, 0.032, 0.66), bevel=0.014, segs=1, mat=mat_wood))
    objs.append(make_bevel_box('door_w', (0, 2.57, 1.82), (0.20, 0.020, 0.22), bevel=0.008, segs=1, mat=mat_glass))
    objs.append(make_sphere('knob', (0.24, 2.60, 1.42), 0.042, 6, 5, mat=mat_brass))

    # Salvavidas naranja y blanco montado en costado babor de la cabina (y otro en frente de cabina)
    objs.append(make_torus('lifebuoy_l', (-0.99, 1.65, 1.24), 0.30, 0.088,
                           maj_segs=16, min_segs=7, rot_deg=(0, 90, 0), mat=mat_buoy))
    objs.append(make_torus('lifebuoy_f', (0.0, 0.72, 1.18), 0.27, 0.078,
                           maj_segs=16, min_segs=7, rot_deg=(90, 0, 0), mat=mat_buoy))

    # ---- G. MASTIL, RADAR, ANTENA, FARO Y BANDERIN EN EL TECHO ----
    objs.append(make_cyl('mast', (0, 1.72, 3.35), 0.052, 1.72, segs=8, mat=mat_rail, r_top=0.036))
    objs.append(make_tube('mast_br', [(0, 1.72, 3.65), (0, 2.30, 2.52)], rad=0.032, segs=6, subs=1, mat=mat_rail))
    objs.append(make_cyl('xbar', (0, 1.72, 3.62), 0.032, 1.15, segs=6, rot_deg=(0, 90, 0), mat=mat_rail))
    # Domo/barra de radar marina + baliza amarilla en punta
    objs.append(make_bevel_box('radar', (0, 1.66, 3.30), (0.44, 0.09, 0.07), bevel=0.03, segs=1, mat=mat_cream))
    objs.append(make_sphere('beacon', (0, 1.72, 4.24), 0.095, 8, 6, mat=mat_yel))
    # Antena fina de radio inclinada
    objs.append(make_tube('antenna', [(0.45, 2.15, 2.52), (0.58, 2.48, 3.95)],
                          rad=[0.022, 0.008], segs=5, subs=1, mat=mat_dk))
    # Banderin turquesa ondeante con grosor real (visible por ambos lados sin caras duplicadas)
    bm_f = bmesh.new()
    uv_f = _ensure_uv(bm_f)
    pts_p = [(0.0, 1.76, 4.10), (0.0, 1.76, 3.80), (0.06, 2.18, 3.92), (0.0, 2.55, 3.97)]
    fv_a = [bm_f.verts.new((p[0] - 0.014, p[1], p[2])) for p in pts_p]
    fv_b = [bm_f.verts.new((p[0] + 0.014, p[1], p[2])) for p in pts_p]
    for ff in [
        bm_f.faces.new((fv_a[0], fv_a[1], fv_a[2])),
        bm_f.faces.new((fv_a[0], fv_a[2], fv_a[3])),
        bm_f.faces.new((fv_b[2], fv_b[1], fv_b[0])),
        bm_f.faces.new((fv_b[3], fv_b[2], fv_b[0])),
        bm_f.faces.new((fv_a[0], fv_b[0], fv_b[1], fv_a[1])),
    ]:
        for l in ff.loops:
            l[uv_f].uv = (0.5, 0.5)
    objs.append(_new_obj('pennant', bm_f, mat_teal, False))

    # ---- H. DETALLES EN CUBIERTA (caja de equipo, cornamusas de amarre, ancla en proa) ----
    objs.append(make_bevel_box('crate', (-1.02, -0.35, 0.96), (0.34, 0.44, 0.22), bevel=0.03, segs=1, mat=mat_yel))
    objs.append(make_bevel_box('crate_lid', (-1.02, -0.35, 1.19), (0.36, 0.46, 0.035), bevel=0.015, segs=1, mat=mat_teal))
    for cx, cy, cz in [(-1.38, -2.85, 1.16), (1.38, -2.85, 1.16), (-1.40, 3.25, 1.05), (1.40, 3.25, 1.05)]:
        objs.append(make_bevel_box(f'cl_{cx}_{cy}', (cx, cy, cz), (0.05, 0.16, 0.045), bevel=0.015, segs=1, mat=mat_dk))

    # ---- I. BAJO EL AGUA (Quilla roja, timon, eje y helice de bronce de 3 palas!) ----
    objs.append(make_bevel_box('keel', (0, 0.10, -1.32), (0.11, 2.85, 0.24), bevel=0.05, segs=1, mat=mat_red))
    objs.append(make_bevel_box('rudder', (0, 4.10, -0.96), (0.075, 0.34, 0.56), bevel=0.03, segs=1, mat=mat_wood))
    objs.append(make_cyl('shaft', (0, 3.35, -1.24), 0.068, 0.72, segs=8, rot_deg=(90, 0, 0), mat=mat_dk))
    objs.append(make_sphere('prop_hub', (0, 3.72, -1.24), (0.12, 0.15, 0.12), 8, 6, mat=mat_brass))
    for k in range(3):
        a = k * 2.0 * math.pi / 3.0 + 0.3
        bx, bz = 0.34 * math.cos(a), -1.24 + 0.34 * math.sin(a)
        objs.append(make_sphere(f'blade_{k}', (bx, 3.74, bz), (0.28, 0.045, 0.13), 8, 5,
                                (24, -math.degrees(a), 0), mat=mat_brass))

    finalizar_y_hornear(
        'barco', objs, tex=1024, rug=0.46, ao=0.50, ao_dist=1.10, max_tris=4800,
        vistas=((42, 22), (-132, 18), (36, -24)), zoom=1.12, tam=420, centrar=False
    )


# ==============================================================================
# 2. ISLA_PALMA (Palmera tropical frondosa + tronco anillado + cocos + rocas)
# ==============================================================================

def isla_palma():
    """Palmera tropical con afloramiento rocoso en origen (0,0,0), tronco curvo de anillos,
    cocos y 9 frondas esculpidas con foliolos recortados. Altura ~5.8m, copa ~4.9m."""
    mat_rock = mat_stylized('p_rock', '#a89682', '#78685c', scale=3.2, var_amt=0.35,
                            top_lift=0.18, grime_hex='#6c9c5e', grime_scale=2.8, grime_thr=0.66)
    mat_bark = mat_stylized('p_bark', '#b87644', '#7a4a27', scale=6.5, var_amt=0.34, top_lift=0.16)
    mat_ring = mat_stylized('p_ring', '#d49a63', '#8c562c', scale=8.0, var_amt=0.28, top_lift=0.18)
    mat_coco = mat_stylized('p_coco', '#6b4223', '#422612', scale=10.0, var_amt=0.25, top_lift=0.16)
    mat_leaf = mat_stylized('p_leaf', '#3fb848', '#1d7d3a', scale=3.0, var_amt=0.30,
                            top_lift=0.24, grime_hex='#a8e852', grime_scale=2.2, grime_thr=0.58)
    mat_stem = mat_stylized('p_stem', '#8cc940', '#4f8f2c', scale=6.0, var_amt=0.22, top_lift=0.18)

    objs = []

    # ---- A. AFLORAMIENTO ROCOSO COSTERO EN LA BASE (Z=-0.38..+0.68m) ----
    rocks = [
        ((0.0, 0.0, 0.06), (0.95, 0.85, 0.50), (8, -6, 15)),
        ((-0.72, -0.45, 0.02), (0.62, 0.54, 0.42), (-12, 14, 42)),
        ((0.68, -0.52, -0.02), (0.58, 0.48, 0.36), (10, 18, -30)),
        ((0.35, 0.68, -0.05), (0.66, 0.56, 0.40), (-8, -15, 70)),
        ((-0.55, 0.58, -0.08), (0.45, 0.40, 0.30), (14, -10, 110)),
    ]
    for idx, (pos, rad, rot) in enumerate(rocks):
        def rock_def(x, y, z, s=idx):
            w = 1.0 + 0.14 * math.sin(x * 4.5 + s * 2.1) * math.cos(y * 4.2 - s) + 0.08 * math.sin(z * 5.0 + s)
            return x * w, y * w, z * (0.95 + 0.1 * math.cos(x * 3.0 + y * 3.0))
        objs.append(make_sphere(f'rk_{idx}', pos, rad, 10, 7, rot, mat_rock, deform=rock_def))

    # ---- B. TRONCO CURVO CON 13 ANILLOS ESCULPIDOS ----
    def trunk_pt(t):
        # Curva elegante en arco tropical: base (0,0,0.18) -> copa (0.85, -0.40, 5.25)
        x = 0.85 * math.sin(t * math.pi * 0.62) + 0.18 * (t ** 2)
        y = -0.42 * (t ** 1.35)
        z = 0.18 + 5.10 * t
        return Vector((x, y, z))

    n_seg = 13
    for i in range(n_seg):
        t0 = i / n_seg
        t1 = (i + 1.08) / n_seg
        p0 = trunk_pt(t0)
        p1 = trunk_pt(min(1.0, t1))
        mid = (p0 + p1) * 0.5
        d = (p1 - p0)
        h = d.length * 1.12
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        rot_d = [math.degrees(a) for a in q.to_euler('XYZ')]
        r_bot = 0.36 * (1.0 - 0.52 * t0) + (0.06 if i == 0 else 0.0)
        r_top = 0.39 * (1.0 - 0.52 * t0)  # ligero abocinamiento de anillo de palma!
        objs.append(make_cyl(f'tr_{i}', mid, r_bot, h, segs=9, bevel=0.025,
                             rot_deg=rot_d, mat=mat_bark if i % 2 == 0 else mat_ring, r_top=r_top))

    crown = trunk_pt(1.0)
    # Cogollo verde superior
    objs.append(make_sphere('crown_c', crown + Vector((0, 0, 0.12)), (0.28, 0.28, 0.22), 8, 6, mat=mat_stem))

    # ---- C. 5 COCOS AGRUPADOS DEBAJO DE LA COPA ----
    for i in range(5):
        a = i * 2.0 * math.pi / 5.0 + 0.35
        cp = crown + Vector((0.28 * math.cos(a), 0.28 * math.sin(a), -0.14 - 0.06 * (i % 2)))
        objs.append(make_sphere(f'coco_{i}', cp, (0.17, 0.15, 0.20), 8, 6,
                                (15 * math.sin(a), -15 * math.cos(a), 0), mat_coco))

    # ---- D. 11 FRONDAS TROPICALES FRONDOSAS CON FOLIOLOS SUAVES RECORTADOS ----
    def make_frond(idx, az_deg, pitch_deg, length, width, droop):
        bm = bmesh.new()
        uv = _ensure_uv(bm)
        n_steps = 15
        spine_top, spine_bot, left_edge, right_edge = [], [], [], []
        for k in range(n_steps):
            t = k / (n_steps - 1)
            py = t * length
            pz = math.sin(t * math.pi * 0.74) * (0.60 + pitch_deg * 0.016) - (t ** 2.15) * droop
            env = math.sin(max(0.05, t) * math.pi * 0.94) ** 0.72
            notch = 1.0 if (k % 2 == 1 or k == 0 or k == n_steps - 1) else 0.66
            w = width * env * notch
            v_drop = -0.17 * w - 0.06 * t
            spine_top.append(bm.verts.new((0.0, py, pz + 0.038 * (1.0 - 0.6 * t))))
            spine_bot.append(bm.verts.new((0.0, py, pz - 0.028 * (1.0 - 0.6 * t))))
            left_edge.append(bm.verts.new((-w, py - 0.03 * (1 - notch), pz + v_drop)))
            right_edge.append(bm.verts.new((w, py - 0.03 * (1 - notch), pz + v_drop)))

        for k in range(n_steps - 1):
            t0, t1 = k / (n_steps - 1), (k + 1) / (n_steps - 1)
            f_lt = bm.faces.new((spine_top[k], left_edge[k], left_edge[k + 1], spine_top[k + 1]))
            f_rt = bm.faces.new((spine_top[k], spine_top[k + 1], right_edge[k + 1], right_edge[k]))
            f_lb = bm.faces.new((spine_bot[k], spine_bot[k + 1], left_edge[k + 1], left_edge[k]))
            f_rb = bm.faces.new((spine_bot[k], right_edge[k], right_edge[k + 1], spine_bot[k + 1]))
            for ff in (f_lt, f_rt, f_lb, f_rb):
                for l in ff.loops:
                    l[uv].uv = (0.5, (t0 + t1) * 0.5)

        Rm = Euler((0.0, 0.0, math.radians(az_deg)), 'XYZ').to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation(crown + Vector((0, 0, 0.16))) @ Rm, verts=bm.verts)
        return _new_obj(f'frond_{idx}', bm, mat_leaf, True)

    # 6 frondas bajas amplias y arqueadas + 5 frondas superiores alegres (copa exuberante!)
    for i in range(6):
        objs.append(make_frond(i, i * 60.0 + 10.0, 12.0, 2.70, 0.62, 1.30))
    for i in range(5):
        objs.append(make_frond(6 + i, i * 72.0 + 38.0, 38.0, 2.15, 0.50, 0.55))

    # Matitas costeras verdes brotando entre las rocas de la base
    for i, (tx, ty, az) in enumerate([(-0.55, -0.35, 30), (0.52, -0.30, -45), (0.10, 0.62, 120)]):
        for j in range(3):
            a = math.radians(az + j * 45)
            objs.append(make_tube(f'tuft_{i}_{j}', [
                (tx, ty, 0.22), (tx + 0.14 * math.cos(a), ty + 0.14 * math.sin(a), 0.52),
                (tx + 0.30 * math.cos(a), ty + 0.30 * math.sin(a), 0.66)
            ], rad=[0.045, 0.032, 0.008], segs=5, subs=1, mat=mat_leaf, flat=(1.5, 0.4)))

    finalizar_y_hornear(
        'isla_palma', objs, tex=1024, rug=0.62, ao=0.46, ao_dist=1.35, max_tris=4600,
        vistas=((35, 16), (140, 14), (250, 34)), zoom=1.08, tam=400, centrar=False
    )


# ==============================================================================
# 3. MUELLE (Muelle de madera en borde de isla + reciclaje + sombrilla + letrero)
# ==============================================================================

def muelle():
    """Muelle/estacion costera para Isla Coralina.
    - -Y en Blender (+Z en Godot) = extremo mar adentro (hacia el barco).
    - +Y en Blender (-Z en Godot) = rampa de entrada hacia la playa de la isla.
    - Z=0.0 = linea de flotacion; cubierta plana de madera en Z=+0.62m; pilotes bajan hasta Z=-3.5m!
    """
    mat_deck = mat_image_uv('m_deck', _tex_wood_planks('muelle_deck', '#c9884e', '#9c6233', '#4d2f18', 16),
                            top_lift=0.14)
    mat_post = mat_stylized('m_post', '#8c572f', '#57351d', scale=5.5, var_amt=0.30,
                            top_lift=0.14, grime_hex='#446e48', grime_scale=4.0, grime_thr=0.62)
    mat_rope = mat_stylized('m_rope', '#e3c888', '#a88c52', scale=12.0, var_amt=0.25, top_lift=0.16)
    mat_crate = mat_image_uv('m_crate', _tex_recycle_crate(), top_lift=0.14)
    mat_sign = mat_image_uv('m_sign', _tex_pier_sign(), top_lift=0.14)
    mat_u_red = mat_stylized('u_red', '#ff543d', '#cc3022', scale=8.0, var_amt=0.16, top_lift=0.18)
    mat_u_crm = mat_stylized('u_crm', '#fff7e0', '#e3d5b3', scale=8.0, var_amt=0.14, top_lift=0.16)
    mat_buoy = mat_image_uv('m_buoy', _tex_lifebuoy(), top_lift=0.16)
    mat_pet = mat_stylized('m_pet', '#8ef0f7', '#42c4de', scale=10.0, var_amt=0.2, top_lift=0.2)
    mat_yel = mat_stylized('m_yel', '#ffd636', '#d4a117', scale=10.0, var_amt=0.18, top_lift=0.18)

    objs = []

    # ---- A. CUBIERTA PRINCIPAL DE TABLAS (Z=+0.62m, ancho 3.4m, largo 6.0m: Y=-3.2..+2.8) ----
    objs.append(make_bevel_box('deck_main', (0, -0.20, 0.54), (1.70, 3.00, 0.085),
                               bevel=0.022, segs=1, mat=mat_deck))
    # Vigas longitudinales debajo de la cubierta
    for sx in (-1.45, 0.0, 1.45):
        objs.append(make_bevel_box(f'beam_{sx}', (sx, -0.20, 0.34), (0.14, 2.95, 0.13),
                                   bevel=0.02, segs=1, mat=mat_post))
    # Rampa suave de madera hacia la playa (+Y: +2.8..+4.25m, bajando de Z=0.58 a Z=-0.10m)
    objs.append(make_bevel_box('ramp', (0, 3.46, 0.25), (1.58, 0.78, 0.075),
                               bevel=0.02, segs=1, rot_deg=(-24, 0, 0), mat=mat_deck))

    # ---- B. 8 PILOTES DE MADERA PROFUNDOS (Z=-3.4m..+1.38m) + TRAVESANOS + CUERDAS ----
    post_ys = [-3.05, -1.15, 0.75, 2.65]
    for sx in (-1, 1):
        px = sx * 1.56
        for idx, py in enumerate(post_ys):
            top_z = 1.44 if idx in (0, 3) else 1.32
            h = top_z + 3.40
            mid_z = (top_z - 3.40) * 0.5
            objs.append(make_cyl(f'post_{sx}_{idx}', (px, py, mid_z), 0.16, h,
                                 segs=10, bevel=0.028, mat=mat_post, r_top=0.145))
            # Collarin de cuerda enrollada en el bolardo
            objs.append(make_torus(f'wrap_{sx}_{idx}', (px, py, top_z - 0.16), 0.162, 0.036,
                                   maj_segs=12, min_segs=5, mat=mat_rope))
        # Cuerdas gruesas colgando con catenaria entre los postes laterales
        for i in range(len(post_ys) - 1):
            y0, y1 = post_ys[i], post_ys[i + 1]
            ym = (y0 + y1) * 0.5
            objs.append(make_tube(f'rope_{sx}_{i}', [
                (px, y0, 1.22), (px, (y0 + ym) * 0.5, 1.02), (px, ym, 0.94),
                (px, (ym + y1) * 0.5, 1.02), (px, y1, 1.22)
            ], rad=0.042, segs=6, subs=2, mat=mat_rope))

    # Crucetas sumergidas entre pilotes para que se vea solido desde abajo del agua
    for py in (-3.05, -1.15, 0.75):
        objs.append(make_bevel_box(f'xbr_{py}', (0, py, -0.95), (1.56, 0.10, 0.11),
                                   bevel=0.015, segs=1, mat=mat_post))

    # ---- C. ESTACION / CAJA DE RECICLAJE AZUL CON BOTELLAS/LATAS DENTRO ----
    objs.append(make_bevel_box('rec_bin', (1.02, -0.85, 1.08), (0.48, 0.52, 0.45),
                               bevel=0.035, segs=2, mat=mat_crate))
    # Borde superior del contenedor + 4 piezas reciclables asomando alegremente
    objs.append(make_bevel_box('rec_rim', (1.02, -0.85, 1.54), (0.51, 0.55, 0.045),
                               bevel=0.018, segs=1, mat=mat_u_crm))
    objs.append(make_cyl('mini_b1', (0.86, -0.72, 1.66), 0.075, 0.30, segs=8, bevel=0.015,
                         rot_deg=(15, -18, 0), mat=mat_pet))
    objs.append(make_cyl('mini_b2', (1.16, -0.95, 1.64), 0.082, 0.24, segs=8, bevel=0.015,
                         rot_deg=(-12, 14, 0), mat=mat_yel))
    objs.append(make_cyl('mini_b3', (0.98, -1.04, 1.62), 0.070, 0.28, segs=8, bevel=0.015,
                         rot_deg=(10, 12, 0), mat=mat_u_red))

    # ---- D. SOMBRILLA PLAYERA TROPICAL A RAYAS CORAL Y CREMA (X=-1.02, Y=+0.55) ----
    ux, uy = -0.98, 0.55
    objs.append(make_cyl('umb_base', (ux, uy, 0.72), 0.24, 0.18, segs=10, bevel=0.02, mat=mat_post))
    objs.append(make_cyl('umb_pole', (ux, uy, 1.88), 0.055, 2.40, segs=8, rot_deg=(4, -6, 0), mat=mat_post))
    # Copa de 8 gajos alternados coral/crema con borde festoneado
    apex = Vector((ux - 0.12, uy - 0.08, 3.12))
    r_umb = 1.28
    z_rim = 2.60
    n_gores = 8
    for g in range(n_gores):
        a0 = g * 2.0 * math.pi / n_gores
        a1 = (g + 1) * 2.0 * math.pi / n_gores
        am = (a0 + a1) * 0.5
        bm_u = bmesh.new()
        uv_u = _ensure_uv(bm_u)
        # Grosor real de lona estilizada (0.048m) para 0 ruido AO en el borde!
        th = Vector((0, 0, -0.048))
        pts_u = [
            apex,
            apex + Vector((r_umb * 0.55 * math.cos(a0), r_umb * 0.55 * math.sin(a0), -0.16)),
            apex + Vector((r_umb * 0.55 * math.cos(a1), r_umb * 0.55 * math.sin(a1), -0.16)),
            Vector((apex.x + r_umb * math.cos(a0), apex.y + r_umb * math.sin(a0), z_rim)),
            Vector((apex.x + r_umb * 1.03 * math.cos(am), apex.y + r_umb * 1.03 * math.sin(am), z_rim - 0.08)),
            Vector((apex.x + r_umb * math.cos(a1), apex.y + r_umb * math.sin(a1), z_rim)),
        ]
        pts_u += [pts_u[3] - Vector((0, 0, 0.16)), pts_u[4] - Vector((0, 0, 0.18)), pts_u[5] - Vector((0, 0, 0.16))]
        vt = [bm_u.verts.new(p) for p in pts_u]
        vb = [bm_u.verts.new(p + th) for p in pts_u]
        idx_faces = [(0, 1, 2), (1, 3, 4, 2), (2, 4, 5), (3, 6, 7, 4), (4, 7, 8, 5)]
        for fl in idx_faces:
            f = bm_u.faces.new(tuple(vt[k] for k in fl))
            fb = bm_u.faces.new(tuple(vb[k] for k in reversed(fl)))
            for ff in (f, fb):
                for l in ff.loops:
                    l[uv_u].uv = (0.5, 0.5)
        # Cerrar borde inferior de la faldita
        for a_i, b_i in ((6, 7), (7, 8)):
            fc = bm_u.faces.new((vt[a_i], vb[a_i], vb[b_i], vt[b_i]))
            for l in fc.loops:
                l[uv_u].uv = (0.5, 0.5)
        objs.append(_new_obj(f'gore_{g}', bm_u, mat_u_red if g % 2 == 0 else mat_u_crm, True))
    objs.append(make_sphere('umb_fin', apex + Vector((0, 0, 0.08)), 0.085, 8, 6, mat=mat_yel))

    # ---- E. LETRERO DE TIENDA / ESTACION EN LA ENTRADA DEL MUELLE + SALVAVIDAS ----
    ang_s = math.radians(-16)
    for dy in (-0.48, 0.48):
        px = 1.26 - dy * math.sin(ang_s)
        py = 1.65 + dy * math.cos(ang_s)
        objs.append(make_cyl(f'sp_{dy}', (px, py, 1.48), 0.068, 1.82, segs=8, bevel=0.015, mat=mat_post))
    objs.append(make_bevel_box('signboard', (1.26, 1.65, 2.08), (0.072, 0.72, 0.38),
                               bevel=0.025, segs=1, rot_deg=(0, 0, -16), mat=mat_sign))
    # Salvavidas naranja colgado en el poste de proa izquierdo
    objs.append(make_torus('pier_buoy', (-1.75, -3.05, 1.02), 0.28, 0.082,
                           maj_segs=14, min_segs=6, rot_deg=(0, 90, 0), mat=mat_buoy))

    finalizar_y_hornear(
        'muelle', objs, tex=1024, rug=0.65, ao=0.48, ao_dist=1.20, max_tris=4600,
        vistas=((42, 22), (-130, 18), (35, -18)), zoom=1.10, tam=420, centrar=False
    )


# ==============================================================================
# 4. TRAMPA_RED (Enredo abierto ~1.8m con boyas naranjas -> animal 100% visible!)
# ==============================================================================

def trampa_red():
    """Trampa de rescate de red fantasma (~1.85m diametro, centro 100% hueco r>0.74m
    con ventanas abiertas amplias para que el animal atrapado se vea clarisimo adentro!)."""
    mat_net = mat_stylized('tr_net', '#42f29b', '#1fa673', scale=7.0, var_amt=0.28,
                           top_lift=0.22, grime_hex='#b8ff4d', grime_scale=4.5, grime_thr=0.64)
    mat_rope = mat_stylized('tr_rope', '#ebd083', '#a68846', scale=10.0, var_amt=0.24, top_lift=0.18)
    mat_buoy = mat_stylized('tr_buoy', '#ff571a', '#cc3008', scale=9.0, var_amt=0.20,
                            top_lift=0.22, glossy_fake=0.30)

    objs = []
    RX, RY, RZ = 0.88, 0.92, 0.68

    def shell_pt(theta, phi, jitter=0.0):
        # Superficie ovoide ligeramente irregular y organica
        r_mod = 1.0 + 0.07 * math.sin(theta * 3.0 + phi * 2.0) + jitter
        x = RX * r_mod * math.cos(phi) * math.cos(theta)
        y = RY * r_mod * math.cos(phi) * math.sin(theta)
        z = RZ * r_mod * math.sin(phi)
        return Vector((x, y, z))

    # 6 cuerdas espirales diagonales enredadas rodeando el volumen abierto
    for i in range(6):
        a0 = i * math.pi / 3.0
        pts = []
        for k in range(13):
            t = k / 12.0
            phi = -1.12 + t * 2.24
            th = a0 + t * 2.35 + 0.18 * math.sin(t * 7.0 + i)
            pts.append(shell_pt(th, phi, 0.02 * math.sin(k + i)))
        objs.append(make_tube(f'sp_{i}', pts, rad=0.030, segs=5, subs=2, mat=mat_net))

    # 4 aros oblicuos ondulados cruzando las espirales (crean grandes rombos abiertos!)
    tilts = [(-0.45, 0.35), (0.05, -0.25), (0.48, 0.28), (-0.15, 0.58)]
    knot_pts = []
    for j, (phi_base, amp) in enumerate(tilts):
        pts = []
        for k in range(14):
            th = k * 2.0 * math.pi / 14.0
            phi = max(-1.18, min(1.18, phi_base + amp * math.sin(th * 2.0 + j * 1.3)))
            pt = shell_pt(th, phi, 0.03)
            pts.append(pt)
            if k % 4 == j % 2:
                knot_pts.append(pt)
        objs.append(make_tube(f'hoop_{j}', pts, rad=0.032 if j == 1 else 0.025,
                              segs=5, subs=2, closed=True, mat=mat_rope if j == 1 else mat_net))

    # Nudos pegados exactamente sobre los aros (0 esferas flotando!)
    for idx, kp in enumerate(knot_pts[:12]):
        objs.append(make_sphere(f'kn_{idx}', kp, 0.046, 6, 4, mat=mat_rope))

    # 4 cabos sueltos ondeantes hacia afuera (enfasis de enredo!)
    for idx, (th, phi) in enumerate([(0.4, 0.2), (2.1, -0.35), (3.8, 0.3), (5.3, -0.25)]):
        p0 = shell_pt(th, phi, 0.02)
        d = p0.normalized()
        p1 = p0 + d * 0.18 + Vector((0, 0, -0.06))
        p2 = p0 + d * 0.34 + Vector((0.06 * math.cos(idx), 0.06 * math.sin(idx), -0.16))
        objs.append(make_tube(f'tail_{idx}', [p0, p1, p2], rad=[0.026, 0.018, 0.008], segs=5, subs=2, mat=mat_net))

    # 6 boyas de corcho naranja intenso distribuidas alrededor (hiper-visibles desde 40m!)
    buoy_angs = [(0.15, 0.42), (1.30, -0.28), (2.45, 0.38), (3.55, -0.32), (4.65, 0.30), (5.65, -0.20)]
    for idx, (th, phi) in enumerate(buoy_angs):
        p = shell_pt(th, phi, 0.06)
        objs.append(make_cyl(f'bf_{idx}', p, 0.095, 0.24, segs=10, bevel=0.038,
                             rot_deg=(90 + 25 * math.sin(idx), 0, math.degrees(th) + 90), mat=mat_buoy))

    finalizar_y_hornear(
        'trampa_red', objs, tex=512, rug=0.52, ao=0.42, ao_dist=0.45, max_tris=2150,
        vistas=((35, 18), (140, 26), (250, 52)), zoom=1.08, tam=380, centrar=True
    )


# ==============================================================================
# 5. TRAMPA_ANILLOS (Enredo abierto ~1.25m de anillos six-pack + cintas de colores!)
# ==============================================================================

def trampa_anillos():
    """Trampa de rescate de anillos plasticos y cintas (~1.25m ancho, centro hueco r>0.46m
    para que tortugas/animales atrapados se vean clarisimo rodeados de anillos de plastico!)."""
    mat_pl = mat_stylized('ta_pl', '#f0ffff', '#52efff', scale=6.0, var_amt=0.35,
                          top_lift=0.22, glossy_fake=0.72)
    mat_pink = mat_stylized('ta_pink', '#ff4788', '#cc2260', scale=8.0, var_amt=0.22,
                            top_lift=0.20, glossy_fake=0.42)
    mat_yel = mat_stylized('ta_yel', '#ffd629', '#d49d12', scale=8.0, var_amt=0.22,
                           top_lift=0.20, glossy_fake=0.38)

    objs = []

    def add_wrapped_sixpack_band(tag, tilt_deg, z_off, radius, n_loops=5, mat=mat_pl):
        """Banda de anillos tipo six-pack enrollada en lazo abierto alrededor del centro!"""
        Rm = Euler([math.radians(a) for a in tilt_deg], 'XYZ').to_matrix()
        # Dos bordes ondulados del collar plastico formando una cadena de aros abiertos
        pts_top, pts_bot = [], []
        segs = n_loops * 4
        for k in range(segs):
            a = k * 2.0 * math.pi / segs
            # Aros que se tocan entre si alrededor de la circunferencia
            wave = 0.095 * math.sin(a * n_loops)
            r_l = radius + 0.03 * math.cos(a * 2.0)
            p_t = Rm @ Vector((r_l * math.cos(a), r_l * math.sin(a), z_off + 0.115 + wave * 0.55))
            p_b = Rm @ Vector((r_l * math.cos(a), r_l * math.sin(a), z_off - 0.115 - wave * 0.55))
            pts_top.append(p_t)
            pts_bot.append(p_b)
        objs.append(make_tube(f'{tag}_t', pts_top, rad=0.025, segs=6, subs=2, closed=True,
                              mat=mat, flat=(1.35, 0.45)))
        objs.append(make_tube(f'{tag}_b', pts_bot, rad=0.025, segs=6, subs=2, closed=True,
                              mat=mat, flat=(1.35, 0.45)))
        # Puentes verticales entre los aros (forman los inconfundibles huecos circulares de six-pack!)
        for i in range(n_loops):
            a = (i + 0.75) * 2.0 * math.pi / n_loops
            p0 = Rm @ Vector((radius * math.cos(a), radius * math.sin(a), z_off - 0.08))
            p1 = Rm @ Vector((radius * math.cos(a), radius * math.sin(a), z_off + 0.08))
            objs.append(make_tube(f'{tag}_br_{i}', [p0, p1], rad=0.024, segs=5, subs=1,
                                  mat=mat, flat=(1.3, 0.5)))

    # 2 bandas cruzadas de anillos plasticos translucidos blanco-cian abrazando el centro hueco
    add_wrapped_sixpack_band('band1', (24, -18, 10), 0.02, 0.55, n_loops=5, mat=mat_pl)
    add_wrapped_sixpack_band('band2', (-32, 26, 45), -0.02, 0.53, n_loops=5, mat=mat_pl)

    # 2 anillos sueltos de six-pack enganchados saliendo hacia los costados (silueta inconfundible!)
    for idx, (pos, rot_d) in enumerate([
        ((0.60, -0.22, 0.14), (65, 20, -25)),
        ((-0.58, 0.25, -0.10), (-58, -18, 35)),
    ]):
        objs.append(make_torus(f'loose_r_{idx}', pos, 0.175, 0.024, maj_segs=14, min_segs=6,
                               rot_deg=rot_d, scale=(1.0, 1.0, 0.55), mat=mat_pl))

    # 2 cintas plasticas brillantes (rosa-coral y amarillo) enredadas con cabos sueltos
    strap1 = []
    for k in range(14):
        a = k * 2.0 * math.pi / 14.0
        r = 0.57 + 0.05 * math.sin(a * 3.0)
        strap1.append(Vector((r * math.cos(a), r * math.sin(a), 0.34 * math.sin(a + 0.6))))
    objs.append(make_tube('strap_p', strap1, rad=0.024, segs=6, subs=2, closed=True,
                          mat=mat_pink, flat=(1.4, 0.45)))

    strap2 = []
    for k in range(14):
        a = k * 2.0 * math.pi / 14.0
        r = 0.54 + 0.06 * math.cos(a * 2.0)
        strap2.append(Vector((r * math.cos(a), 0.32 * math.cos(a - 0.5), r * math.sin(a) * 0.72)))
    objs.append(make_tube('strap_y', strap2, rad=0.022, segs=6, subs=2, closed=True,
                          mat=mat_yel, flat=(1.35, 0.45)))

    # Lazo suelto colgante rosa para acentuar el enredo
    objs.append(make_tube('snare_tail', [
        (0.50, 0.26, -0.12), (0.68, 0.36, -0.22), (0.76, 0.22, -0.34), (0.62, 0.12, -0.30)
    ], rad=0.020, segs=5, subs=2, mat=mat_pink, flat=(1.3, 0.45)))

    finalizar_y_hornear(
        'trampa_anillos', objs, tex=512, rug=0.24, ao=0.38, ao_dist=0.35, max_tris=2050,
        vistas=((35, 20), (145, 25), (245, 55)), zoom=1.08, tam=380, centrar=True
    )


MODELOS = {
    'barco': barco,
    'isla_palma': isla_palma,
    'muelle': muelle,
    'trampa_red': trampa_red,
    'trampa_anillos': trampa_anillos,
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
