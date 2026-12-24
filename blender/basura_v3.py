"""Modelos de basura v3 (8 piezas nuevas) para Marea Limpia (Fase 2).
Reutiliza el pipeline limpio de basura_v2.py (bmesh + texturas graficas nitidas + Cycles EMIT/AO -> 1 malla, 1 material -> .glb).
Frente = -Y en Blender (+Z en Godot), Arriba = +Z en Blender (+Y en Godot). Unidades en metros.
Uso:
  blender -b -P blender/basura_v3.py -- vaso_cafe
  blender -b -P blender/basura_v3.py -- all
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
# 1. VASO_CAFE (Vaso de cafe para llevar aplastado + tapa domo + manga kraft)
# ==============================================================================

def _tex_vaso_cup():
    """Vaso blanco crema con mancha de cafe escurriendo desde la tapa."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#f7f2e8'), (H, W, 3)).copy()
    # Mancha organica de cafe escurriendo desde la boquilla (u~0.24)
    drip_h = (0.86 - 0.50 * np.exp(-(((u - 0.24) / 0.045) ** 2))
              - 0.34 * np.exp(-(((u - 0.29) / 0.025) ** 2))
              - 0.26 * np.exp(-(((u - 0.18) / 0.028) ** 2)))
    stain = _smoothstep(drip_h - 0.02, drip_h + 0.02, v) * _smoothstep(0.0, 0.12, 0.16 - np.abs(u - 0.24))
    m = np.clip(stain, 0.0, 1.0)
    img = img * (1 - m[..., None]) + _hex_rgb('#6e3f1f') * m[..., None]
    # Borde fino marron cerca de la boca
    rim = _smoothstep(0.92, 0.96, v)
    img = img * (1 - rim[..., None] * 0.45) + _hex_rgb('#8c552b') * (rim[..., None] * 0.45)
    return img_from_srgb('tex_vaso_cup', img)


def _tex_kraft_sleeve():
    """Manga de carton kraft acanalado con emblema circular verde-cafe."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    # Acanalado vertical kraft
    rib = 0.5 + 0.5 * np.sin(u * 68.0 * math.pi)
    c0, c1 = _hex_rgb('#c9955d'), _hex_rgb('#a6733f')
    img = np.broadcast_to(c0 * (1 - 0.28 * rib[..., None]) + c1 * (0.28 * rib[..., None]), (H, W, 3)).copy()
    # Bordes oscuros arriba y abajo
    b = (v < 0.07) | (v > 0.93)
    img[b[:, 0], :] = _hex_rgb('#7d5127')
    # Emblema verde cafe en frente (u=0.25) y atras (u=0.75)
    for uc in (0.25, 0.75):
        du = (u - uc) * 2.3
        dv = v - 0.50
        r = np.hypot(du, dv)
        img[r < 0.30] = _hex_rgb('#1d6e52')
        img[(r < 0.26) & (r > 0.22)] = _hex_rgb('#f7f0dc')
        # Grano de cafe / vapor estilizado al centro
        bean = (np.hypot(du * 1.45, dv) < 0.13)
        slit = (np.abs(du - 0.02 * np.sin(dv * 20.0)) < 0.018) & bean
        img[bean] = _hex_rgb('#4a2812')
        img[slit] = _hex_rgb('#f7f0dc')
    return img_from_srgb('tex_kraft', img)


def vaso_cafe():
    """1. Vaso de cafe aplastado (~0.62m alto) con manga kraft, salpicadura y tapa blanca domo."""
    mat_cup = mat_image_uv('vc_cup', _tex_vaso_cup(), top_lift=0.14)
    mat_slv = mat_image_uv('vc_slv', _tex_kraft_sleeve(), top_lift=0.12)
    mat_lid = mat_stylized('vc_lid', '#f8fbff', '#d4e2eb', scale=10.0, var_amt=0.18,
                           top_lift=0.18, glossy_fake=0.45)
    mat_hole = mat_stylized('vc_hole', '#2b180c', '#140b05', scale=10.0, var_amt=0.1, top_lift=0.05)

    def crush_cup(x, y, z, a, t):
        # Aplastamiento diagonal suave en el cuerpo medio-bajo
        dent = math.exp(-(((z + 0.04) / 0.18) ** 2))
        s = 1.0 - 0.24 * dent * (0.5 + 0.5 * math.cos(a * 2.0 - 0.7))
        push = math.exp(-(((z + 0.02) / 0.14) ** 2 + ((a - 0.8) / 0.75) ** 2))
        return x * s - 0.032 * push * math.cos(a), y * s - 0.032 * push * math.sin(a), z

    # Cuerpo conico del vaso (~0.52m altura de papel)
    prof = [
        (0.115, -0.28), (0.122, -0.265), (0.132, -0.24),
        (0.146, -0.14), (0.156, -0.05), (0.167, 0.04), (0.178, 0.12),
        (0.194, 0.21), (0.184, 0.215)
    ]
    cup = make_lathe('cup', prof, segs=26, mat=mat_cup, deform=crush_cup, uv_v_mode='z')

    # Manga kraft abrazando la zona media (mismos anillos z + 1.095 offset -> 0 clipping!)
    slv_prof = [(0.146, -0.14), (0.156, -0.05), (0.167, 0.04), (0.178, 0.12)]
    def crush_slv(x, y, z, a, t):
        x, y, z = crush_cup(x, y, z, a, t)
        return x * 1.095, y * 1.095, z
    sleeve = make_lathe('sleeve', slv_prof, segs=26, mat=mat_slv, cap_bot=False, cap_top=False,
                        deform=crush_slv, uv_v_mode='z')

    # Tapa blanca de domo ligeramente ladeada con borde enrollado y boquilla elevada para beber
    lid_prof = [
        (0.195, 0.20), (0.214, 0.212), (0.214, 0.242), (0.200, 0.252),
        (0.192, 0.268), (0.175, 0.305), (0.152, 0.315), (0.132, 0.292)
    ]
    lid = make_lathe('lid', lid_prof, segs=26, mat=mat_lid, cap_bot=True, cap_top=True)
    lid.rotation_euler = Euler((math.radians(4.5), math.radians(-3.5), 0), 'XYZ')
    # Abertura de sorbo en el borde frontal de la tapa + pequeno orificio de aire
    sip = make_bevel_box('sip', (0, -0.145, 0.312), (0.042, 0.022, 0.010), bevel=0.006, segs=1,
                         rot_deg=(6, -3, 0), mat=mat_hole)
    vent = make_cyl('vent', (0, 0.06, 0.298), 0.014, 0.015, segs=8, mat=mat_hole)

    finalizar_y_hornear('vaso_cafe', [cup, sleeve, lid, sip, vent],
                        tex=512, rug=0.52, ao=0.48, ao_dist=0.22, max_tris=1450)


# ==============================================================================
# 2. MASCARILLA (Mascarilla quirurgica azul claro plisada con elasticos blancos)
# ==============================================================================

def _tex_mascarilla():
    """Tela quirurgica azul cielo con marco blanco cosido, alambre nasal y sombras de pliegues."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#7bd2f5'), (H, W, 3)).copy()
    # Sutil textura de tela no tejida
    dot = 0.5 + 0.5 * np.sin(u * 140.0) * np.sin(v * 70.0)
    img = img * (0.95 + 0.06 * dot[..., None])
    # 3 pliegues horizontales con linea de sombra suave
    for pv in (0.28, 0.50, 0.72):
        pl = 1.0 - _smoothstep(0.015, 0.045, np.abs(v - pv))
        img = img * (1 - 0.24 * pl[..., None]) + _hex_rgb('#469ec7') * (0.24 * pl[..., None])
    # Bordes blancos termosellados en los 4 lados
    edge = (u < 0.055) | (u > 0.945) | (v < 0.085) | (v > 0.915)
    img[edge] = _hex_rgb('#f2faff')
    # Puente nasal blanco/gris arriba al centro
    nose = (v > 0.85) & (v < 0.91) & (np.abs(u - 0.5) < 0.18)
    img[nose] = _hex_rgb('#dce9f0')
    return img_from_srgb('tex_mask', img)


def mascarilla():
    """2. Mascarilla quirurgica azul claro flotante con 3 pliegues esculpidos y elasticos blancos (~0.80m ancho)."""
    mat_front = mat_image_uv('mk_f', _tex_mascarilla(), top_lift=0.18)
    mat_back = mat_stylized('mk_b', '#eef8fc', '#c7e3f0', scale=12.0, var_amt=0.18, top_lift=0.14)
    mat_el = mat_stylized('mk_el', '#ffffff', '#dce8f0', scale=12.0, var_amt=0.14, top_lift=0.18)

    # Hoja curva con 3 pliegues horizontales reales y grosor solido (cara azul frente, blanca atras)
    bm = bmesh.new()
    uv = _ensure_uv(bm)
    nx, nz = 14, 14
    W_m, H_m = 0.48, 0.30

    def mask_pt(iu, iv, thick_off=0.0):
        u = iu / (nx - 1)  # 0..1
        v = iv / (nz - 1)  # 0..1
        x = (u - 0.5) * W_m
        z = (v - 0.5) * H_m
        # Curvatura organica ondulante a la deriva + ligera copa central
        billow = 0.065 * math.sin(u * math.pi) * (0.65 + 0.35 * math.sin(v * math.pi))
        wave = 0.042 * math.sin(u * 4.5 + v * 1.8) + 0.022 * math.cos(v * 3.2 - 0.6)
        # 3 pliegues horizontales tipo acordeon en el centro
        pleat = 0.018 * math.sin(v * 6.0 * math.pi) * math.sin(u * math.pi)
        # Ligero estrechamiento en esquinas
        y = -(billow + wave + pleat) + thick_off
        z += 0.025 * math.sin(u * math.pi * 2.0) * (v - 0.5)
        return Vector((x, y, z))

    gf = [[bm.verts.new(mask_pt(i, j, -0.010)) for i in range(nx)] for j in range(nz)]
    gb = [[bm.verts.new(mask_pt(i, j,  0.010)) for i in range(nx)] for j in range(nz)]

    for j in range(nz - 1):
        for i in range(nx - 1):
            u0, u1 = i / (nx - 1), (i + 1) / (nx - 1)
            v0, v1 = j / (nz - 1), (j + 1) / (nz - 1)
            ff = bm.faces.new((gf[j][i], gf[j][i + 1], gf[j + 1][i + 1], gf[j + 1][i]))
            ff.material_index = 0
            for l, uvv in zip(ff.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                l[uv].uv = uvv
            fb = bm.faces.new((gb[j][i + 1], gb[j][i], gb[j + 1][i], gb[j + 1][i + 1]))
            fb.material_index = 1
            for l, uvv in zip(fb.loops, [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]):
                l[uv].uv = uvv

    # Cerrar los 4 bordes del contorno
    for i in range(nx - 1):
        for a, b in [((gf[0][i], gb[0][i], gb[0][i + 1], gf[0][i + 1]), 1),
                     ((gf[-1][i + 1], gb[-1][i + 1], gb[-1][i], gf[-1][i]), 1)]:
            fc = bm.faces.new(a); fc.material_index = b
            for l in fc.loops: l[uv].uv = (0.5, 0.02)
    for j in range(nz - 1):
        for a in [(gf[j + 1][0], gb[j + 1][0], gb[j][0], gf[j][0]),
                  (gf[j][-1], gb[j][-1], gb[j + 1][-1], gf[j + 1][-1])]:
            fc = bm.faces.new(a); fc.material_index = 1
            for l in fc.loops: l[uv].uv = (0.02, 0.5)

    sheet = _new_obj('mask_body', bm, None, True)
    sheet.data.materials.append(mat_front)
    sheet.data.materials.append(mat_back)

    # Dos cordones elasticos blancos curvos flotando desde las 4 esquinas!
    p_lt = mask_pt(0, nz - 1, 0.0)
    p_lb = mask_pt(0, 0, 0.0)
    loop_l = make_tube('loop_l', [
        p_lt, p_lt + Vector((-0.11, 0.04, 0.05)),
        (p_lt + p_lb) * 0.5 + Vector((-0.18, 0.08, 0.01)),
        p_lb + Vector((-0.12, 0.05, -0.05)), p_lb
    ], rad=0.012, segs=6, subs=3, mat=mat_el)

    p_rt = mask_pt(nx - 1, nz - 1, 0.0)
    p_rb = mask_pt(nx - 1, 0, 0.0)
    loop_r = make_tube('loop_r', [
        p_rt, p_rt + Vector((0.12, -0.03, 0.06)),
        (p_rt + p_rb) * 0.5 + Vector((0.19, 0.05, -0.02)),
        p_rb + Vector((0.11, 0.07, -0.05)), p_rb
    ], rad=0.012, segs=6, subs=3, mat=mat_el)

    finalizar_y_hornear('mascarilla', [sheet, loop_l, loop_r],
                        tex=512, rug=0.58, ao=0.40, ao_dist=0.22, max_tris=1400,
                        vistas=((30, 14), (150, 16), (240, 28)))


# ==============================================================================
# 3. CHANCLA (Chancla playera tropical turquesa/coral con correa en Y)
# ==============================================================================

def _tex_chancla_top():
    """Plantilla playera vibrante: turquesa con rayas tropicales coral, amarillo y blanco."""
    H, W = 512, 256
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#1ac9c0'), (H, W, 3)).copy()
    # Bandas diagonales tropicales alegres
    s = (v * 3.8 + u * 0.55) % 1.0
    m_y = (s > 0.16) & (s < 0.30)
    m_c = (s > 0.30) & (s < 0.44)
    m_w = (s > 0.44) & (s < 0.50)
    img[m_y] = _hex_rgb('#ffd638')
    img[m_c] = _hex_rgb('#ff5f4d')
    img[m_w] = _hex_rgb('#fffaf0')
    # Sutil textura antideslizante de rombos
    grip = 0.5 + 0.5 * np.sin((u + v) * 90.0) * np.sin((u - v) * 90.0)
    img = img * (0.93 + 0.09 * grip[..., None])
    return img_from_srgb('tex_chancla', img)


def chancla():
    """3. Chancla playera tropical (~0.88m largo) con plantilla estampada, suela y correa Y coral."""
    mat_top = mat_image_uv('ch_top', _tex_chancla_top(), top_lift=0.16)
    mat_side = mat_stylized('ch_side', '#fff6e0', '#d9ceb2', scale=10.0, var_amt=0.18, top_lift=0.14)
    mat_bot = mat_stylized('ch_bot', '#138c8a', '#0c5c5e', scale=12.0, var_amt=0.22, top_lift=0.10)
    mat_strap = mat_stylized('ch_str', '#ff543d', '#c92e1e', scale=9.0, var_amt=0.18,
                             top_lift=0.20, glossy_fake=0.35)
    mat_pin = mat_stylized('ch_pin', '#ffd93b', '#cca016', scale=12.0, var_amt=0.15, top_lift=0.18)

    def sandal_outline(a):
        """Forma anatomica estilizada de chancla (-Y = punta, +Y = talon)."""
        ca, sa = math.cos(a), math.sin(a)
        y = 0.43 * sa
        t = (y + 0.43) / 0.86  # 0=punta, 1=talon
        # Mas ancha en dedos (t~0.25), talon bien redondeado (sin pico en t=1)
        rx = 0.195 * (0.94 + 0.18 * math.sin(t * math.pi) - 0.14 * (t ** 1.3))
        x_curve = 0.025 * math.sin(t * math.pi) - 0.012 * (1 - t)
        x = rx * ca + x_curve
        # Leve curvatura hacia arriba en punta y talon
        rock = 0.030 * max(0.0, (-0.20 - y) / 0.23) ** 1.5 + 0.012 * max(0.0, (y - 0.25) / 0.18) ** 1.5
        return x, y, rock

    # Suela esculpida con 3 capas de color (piso turquesa, banda media crema, plantilla estampada)
    bm = bmesh.new()
    uv = _ensure_uv(bm)
    segs = 32
    layers = [
        (0.95, -0.052, 2),
        (1.01, -0.036, 2),
        (1.02, -0.010, 1),
        (1.00,  0.022, 1),
        (0.94,  0.034, 0),
    ]
    rings = []
    for sc, zb, mi in layers:
        ring = []
        for s in range(segs):
            a = s * 2.0 * math.pi / segs
            fx, fy, rock = sandal_outline(a)
            ring.append(bm.verts.new((fx * sc, fy * sc, zb + rock)))
        rings.append((ring, mi))

    for li in range(len(rings) - 1):
        r0, m0 = rings[li]
        r1, m1 = rings[li + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = m0
            for l in f.loops:
                l[uv].uv = (l.vert.co.x / 0.44 + 0.5, l.vert.co.y / 0.90 + 0.5)

    # Tapa superior (plantilla tropical estampada!) y tapa inferior (suela antideslizante)
    r_top = rings[-1][0]
    c_top = bm.verts.new((0.01, 0.0, 0.032))
    for s in range(segs):
        sn = (s + 1) % segs
        f = bm.faces.new((r_top[s], r_top[sn], c_top))
        f.material_index = 0
        for l in f.loops:
            l[uv].uv = (l.vert.co.x / 0.42 + 0.5, l.vert.co.y / 0.88 + 0.5)

    r_bot = rings[0][0]
    c_bot = bm.verts.new((0.01, 0.0, -0.054))
    for s in range(segs):
        sn = (s + 1) % segs
        f = bm.faces.new((r_bot[sn], r_bot[s], c_bot))
        f.material_index = 2
        for l in f.loops:
            l[uv].uv = (0.5, 0.5)

    sole = _new_obj('sandal_sole', bm, None, True)
    sole.data.materials.append(mat_top)
    sole.data.materials.append(mat_side)
    sole.data.materials.append(mat_bot)

    # Correa clasica en Y (poste entre dedos + dos tirantes arqueados hacia costados!)
    post = make_cyl('toe_post', (-0.032, -0.22, 0.075), 0.022, 0.11, segs=8, bevel=0.006, mat=mat_strap)
    str_l = make_tube('strap_l', [
        (-0.032, -0.22, 0.125), (-0.115, -0.14, 0.165), (-0.175, -0.02, 0.145), (-0.185, 0.11, 0.025)
    ], rad=[0.028, 0.032, 0.032, 0.026], segs=7, subs=3, mat=mat_strap, flat=(1.35, 0.48))
    str_r = make_tube('strap_r', [
        (-0.032, -0.22, 0.125), (0.065, -0.15, 0.168), (0.148, -0.03, 0.148), (0.182, 0.10, 0.025)
    ], rad=[0.028, 0.032, 0.032, 0.026], segs=7, subs=3, mat=mat_strap, flat=(1.35, 0.48))
    # Adorno circular amarillo (flor/pin) en la union Y de la correa
    pin = make_cyl('pin', (-0.032, -0.215, 0.138), 0.044, 0.026, segs=12, bevel=0.008,
                   rot_deg=(12, 0, 0), mat=mat_pin)

    # Costillas de traccion sutiles en la suela inferior
    treads = []
    for ry in (-0.28, -0.14, 0.0, 0.14, 0.28):
        treads.append(make_bevel_box(f'td_{ry}', (0.01, ry, -0.056), (0.12, 0.022, 0.010),
                                     bevel=0.004, segs=1, mat=mat_bot))

    finalizar_y_hornear('chancla', [sole, post, str_l, str_r, pin] + treads,
                        tex=512, rug=0.58, ao=0.46, ao_dist=0.22, max_tris=1550,
                        vistas=((35, 34), (145, 22), (240, 48)))


# ==============================================================================
# 4. CELULAR_ROTO (Smartphone hundido con pantalla estrellada, 3 camaras y percebes)
# ==============================================================================

def _tex_phone_screen():
    """Pantalla de smartphone hundido: vidrio azul-petroleo oscuro con telarana de grietas luminosas."""
    H, W = 512, 256
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]

    # Bisel negro del borde + pantalla cristal azul oscuro con tenue degradado
    img = np.broadcast_to(_hex_rgb('#102636'), (H, W, 3)).copy()
    grad = _smoothstep(0.05, 0.95, v * 0.7 + u * 0.3)
    img = img * (1 - 0.45 * grad[..., None]) + _hex_rgb('#1d5e7a') * (0.45 * grad[..., None])
    # Reflejo diagonal sutil de vidrio
    gl = 1.0 - _smoothstep(0.06, 0.14, np.abs((u * 0.7 + v * 0.5) - 0.55))
    img = img * (1 - 0.25 * gl[..., None]) + _hex_rgb('#68c8e8') * (0.25 * gl[..., None])

    # Bateria baja roja parpadeante en esquina superior + isla dinamica negra
    island = (np.abs(u - 0.5) < 0.13) & (v > 0.90) & (v < 0.945)
    img[island] = _hex_rgb('#090d12')
    bat = (u > 0.74) & (u < 0.87) & (v > 0.905) & (v < 0.94)
    img[bat] = _hex_rgb('#ff3b3b')
    # Barra home inferior
    home = (np.abs(u - 0.5) < 0.18) & (v > 0.04) & (v < 0.055)
    img[home] = _hex_rgb('#9be4f5')

    # Telarana nitida de grietas irradiando desde impacto en (0.64, 0.62)
    du = (u - 0.64)
    dv = (v - 0.62) * 1.95
    r = np.hypot(du, dv)
    ang = np.arctan2(dv, du)
    crack = np.zeros((H, W), np.float32)
    # 11 rayos principales con quiebre ligero
    ray_angs = [-2.9, -2.35, -1.75, -1.2, -0.55, 0.08, 0.62, 1.15, 1.72, 2.25, 2.75]
    for idx, ra in enumerate(ray_angs):
        # Distancia angular con zigzag suave
        jitter = 0.09 * np.sin(r * 18.0 + idx * 2.1)
        da = np.abs(((ang - ra + jitter + math.pi) % (2 * math.pi)) - math.pi)
        w_line = 0.011 / np.maximum(r, 0.07)
        ray = (1.0 - _smoothstep(w_line * 0.5, w_line * 1.15, da)) * (r < (0.85 if idx % 2 == 0 else 0.52))
        crack = np.maximum(crack, ray)
    # 3 anillos concentricos de fractura alrededor del impacto
    for rr in (0.10, 0.22, 0.36):
        ring = 1.0 - _smoothstep(0.008, 0.016, np.abs(r - rr + 0.015 * np.sin(ang * 5.0)))
        crack = np.maximum(crack, ring * (r < 0.42))
    # Punto blanco estrellado del impacto
    crack = np.maximum(crack, 1.0 - _smoothstep(0.03, 0.06, r))

    img = img * (1 - crack[..., None] * 0.92) + _hex_rgb('#d8faff') * (crack[..., None] * 0.92)

    # Marco negro fino exterior
    bezel = (u < 0.05) | (u > 0.95) | (v < 0.03) | (v > 0.97)
    img[bezel] = _hex_rgb('#0d1218')
    return img_from_srgb('tex_phone', img)


def celular_roto():
    """4. Smartphone hundido (~0.66m largo) con pantalla estrellada, marco metalico, triple camara y 2 percebes."""
    mat_body = mat_stylized('ph_body', '#4b5a6b', '#2c3642', scale=10.0, var_amt=0.22,
                            top_lift=0.20, glossy_fake=0.45)
    mat_back = mat_stylized('ph_back', '#2c6f91', '#1a4561', scale=8.0, var_amt=0.20,
                            top_lift=0.18, grime_hex='#4f7c54', grime_scale=5.0, grime_thr=0.72,
                            glossy_fake=0.40)
    mat_scr = mat_image_uv('ph_scr', _tex_phone_screen(), top_lift=0.10, glossy_fake=0.45)
    mat_cam = mat_stylized('ph_cam', '#181e26', '#0c1015', scale=12.0, var_amt=0.12, top_lift=0.16)
    mat_lens = mat_stylized('ph_lens', '#3cccf0', '#13405c', scale=12.0, var_amt=0.25,
                            top_lift=0.24, glossy_fake=0.75)
    mat_ring = mat_stylized('ph_ring', '#c4d2db', '#8899a6', scale=12.0, var_amt=0.18, top_lift=0.22)
    mat_barn = mat_stylized('ph_b', '#f2ead9', '#c7baa0', scale=14.0, var_amt=0.25, top_lift=0.18)
    mat_bh = mat_stylized('ph_bh', '#2b2624', '#161312', scale=10.0, var_amt=0.1, top_lift=0.05)

    objs = []
    # Chasis metalico delgado con esquinas muy redondeadas (~0.33m ancho x 0.65m largo x 0.052m grueso)
    objs.append(make_bevel_box('frame', (0, 0, 0), (0.168, 0.328, 0.028), bevel=0.024, segs=2, mat=mat_body))
    # Panel trasero azul acero mate
    objs.append(make_bevel_box('back', (0, 0, -0.025), (0.156, 0.314, 0.008), bevel=0.006, segs=1, mat=mat_back))
    # Pantalla frontal (+Z mirando arriba!) con grietas nitidas
    bm_s = bmesh.new()
    uv_s = _ensure_uv(bm_s)
    v0 = bm_s.verts.new((-0.154, -0.310, 0.030))
    v1 = bm_s.verts.new(( 0.154, -0.310, 0.030))
    v2 = bm_s.verts.new(( 0.154,  0.310, 0.030))
    v3 = bm_s.verts.new((-0.154,  0.310, 0.030))
    f = bm_s.faces.new((v0, v1, v2, v3))
    # v=1 en la parte superior (+Y) -> (-Y apunta abajo de la pantalla)
    for l, uvv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        l[uv_s].uv = uvv
    objs.append(_new_obj('screen', bm_s, mat_scr, False))

    # Botones laterales (encendido y volumen)
    objs.append(make_bevel_box('btn_p', (0.172, 0.06, 0.0), (0.009, 0.044, 0.010), bevel=0.004, segs=1, mat=mat_ring))
    objs.append(make_bevel_box('btn_v1', (-0.172, 0.11, 0.0), (0.009, 0.034, 0.010), bevel=0.004, segs=1, mat=mat_ring))
    objs.append(make_bevel_box('btn_v2', (-0.172, 0.03, 0.0), (0.009, 0.034, 0.010), bevel=0.004, segs=1, mat=mat_ring))

    # Modulo de triple camara trasera (-Z, esquina superior!)
    objs.append(make_bevel_box('cam_isl', (-0.062, 0.195, -0.036), (0.078, 0.088, 0.016),
                               bevel=0.012, segs=1, mat=mat_cam))
    for idx, (cx, cy) in enumerate([(-0.095, 0.232), (-0.095, 0.158), (-0.028, 0.195)]):
        objs.append(make_cyl(f'cr_{idx}', (cx, cy, -0.048), 0.028, 0.016, segs=12, bevel=0.004, mat=mat_ring))
        objs.append(make_cyl(f'cl_{idx}', (cx, cy, -0.055), 0.020, 0.008, segs=10, mat=mat_lens))
    # Flash LED
    objs.append(make_cyl('flash', (-0.028, 0.246, -0.046), 0.013, 0.008, segs=8, mat=mat_barn))

    # 2 percebes pequenos pegados en esquina inferior de la pantalla y costado
    objs += make_barnacles('ph_barn', [
        ((-0.115, -0.235, 0.026), (-0.1, -0.1, 1.0), 0.042),
        ((-0.072, -0.265, 0.026), (0.05, -0.1, 1.0), 0.032),
        ((0.120, -0.180, -0.028), (0.1, -0.1, -1.0), 0.038),
    ], mat_barn, mat_bh)

    # Ligero angulo para lucir pantalla y modulo de camaras
    for o in objs:
        o.rotation_euler = Euler((math.radians(24), math.radians(-14), math.radians(10)), 'XYZ')

    finalizar_y_hornear('celular_roto', objs, tex=512, rug=0.22, ao=0.45, ao_dist=0.18,
                        max_tris=1450, vistas=((35, 32), (180, 26), (225, -24)))


# ==============================================================================
# 5. BOYA_ROTA (Boya pesquera roja/blanca agrietada con argolla oxidada y cuerda amarilla)
# ==============================================================================

def _tex_boya():
    """Boya rayada rojo-blanco desgastada con grieta oscura irregular y salitre."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    # Rojo coral arriba y abajo, banda blanca gruesa al centro (v en 0.36..0.64)
    img = np.broadcast_to(_hex_rgb('#eb3f2f'), (H, W, 3)).copy()
    mid = (v > 0.36) & (v < 0.64)
    img[mid[:, 0], :] = _hex_rgb('#faf4e6')
    # Franja azul fina en los bordes de la banda blanca
    trim = ((np.abs(v - 0.36) < 0.022) | (np.abs(v - 0.64) < 0.022))
    img[trim[:, 0], :] = _hex_rgb('#1d4b73')
    # Grieta oscura zigzagueante en el frente (u~0.25)
    c_u = 0.25 + 0.028 * np.sin(v * 24.0) + 0.015 * np.cos(v * 41.0)
    crack = (np.abs(u - c_u) < 0.016) & (v > 0.24) & (v < 0.78)
    branch = (np.abs((u - 0.25) - (v - 0.50) * 0.45) < 0.010) & (v > 0.48) & (v < 0.66)
    img[crack | branch] = _hex_rgb('#1a1618')
    return img_from_srgb('tex_boya', img)


def boya_rota():
    """5. Boya pesquera roja/blanca agrietada (~0.98m alto) con argollas oxidadas y cuerda amarilla enredada."""
    mat_buoy = mat_image_uv('by_body', _tex_boya(), top_lift=0.18,
                            grime_hex='#557852', grime_scale=5.0, grime_thr=0.68, glossy_fake=0.28)
    mat_rust = mat_stylized('by_rust', '#8f4120', '#4f2212', scale=12.0, var_amt=0.35, top_lift=0.16)
    mat_rope = mat_stylized('by_rope', '#ffd42e', '#cc9614', scale=14.0, var_amt=0.25, top_lift=0.18)

    # Perfil ovoide de boya pesquera clasica con hombros y hendidura de grieta/golpe en un costado
    prof = [
        (0.05, -0.34), (0.14, -0.32), (0.24, -0.24), (0.31, -0.12),
        (0.335, 0.0), (0.31, 0.13), (0.24, 0.24), (0.13, 0.32), (0.06, 0.35)
    ]
    def dent_buoy(x, y, z, a, t):
        # Hundimiento justo a lo largo de la grieta en -Y (a ~ -pi/2)
        da = math.atan2(math.sin(a + math.pi / 2), math.cos(a + math.pi / 2))
        crack_d = math.exp(-((da / 0.28) ** 2 + (z / 0.22) ** 2))
        s = 1.0 - 0.18 * crack_d
        return x * s, y * s, z

    body = make_lathe('buoy_body', prof, segs=22, mat=mat_buoy, deform=dent_buoy, uv_v_mode='z')
    # Cuellos metalicos oxidados + argollas arriba y abajo
    neck_t = make_cyl('nt', (0, 0, 0.36), 0.072, 0.06, segs=12, bevel=0.01, mat=mat_rust)
    ring_t = make_torus('rt', (0, 0, 0.44), 0.078, 0.022, maj_segs=14, min_segs=6, rot_deg=(90, 0, 0), mat=mat_rust)
    neck_b = make_cyl('nb', (0, 0, -0.35), 0.068, 0.06, segs=12, bevel=0.01, mat=mat_rust)
    ring_b = make_torus('rb', (0, 0, -0.43), 0.072, 0.020, maj_segs=14, min_segs=6, rot_deg=(90, 0, 35), mat=mat_rust)

    # Cuerda amarilla enredada dando vueltas alrededor de la boya y colgando suelta
    rope_pts = []
    for k in range(18):
        t = k / 17.0
        a = -0.5 + t * 3.4 * math.pi
        z = -0.38 + t * 0.80
        rr = 0.355 * math.sqrt(max(0.05, 1.0 - (z / 0.41) ** 2)) + 0.032
        rope_pts.append((rr * math.cos(a), rr * math.sin(a), z))
    rope_wrap = make_tube('rope_w', rope_pts, rad=0.024, segs=6, subs=2, mat=mat_rope)
    rope_tail = make_tube('rope_t', [
        (0.06, 0.0, -0.44), (0.18, -0.14, -0.48), (0.32, -0.06, -0.36), (0.39, 0.10, -0.44)
    ], rad=[0.024, 0.022, 0.018, 0.012], segs=6, subs=2, mat=mat_rope)

    finalizar_y_hornear('boya_rota', [body, neck_t, ring_t, neck_b, ring_b, rope_wrap, rope_tail],
                        tex=512, rug=0.52, ao=0.50, ao_dist=0.30, max_tris=1550)


# ==============================================================================
# 6. TUBO_PVC (Codo de tuberia PVC roto y hueco con algas y percebes)
# ==============================================================================

def tubo_pvc():
    """6. Codo de tubo industrial PVC blanco-gris roto (~1.05m ancho) con interior hueco, algas y percebes."""
    mat_pvc = mat_stylized('pvc_out', '#e6edf0', '#b8c6cc', scale=6.0, var_amt=0.24,
                           top_lift=0.18, grime_hex='#4f8750', grime_scale=4.2, grime_thr=0.58)
    mat_in = mat_stylized('pvc_in', '#303b42', '#1a2228', scale=8.0, var_amt=0.22,
                          top_lift=0.08, grime_hex='#3b5e3c', grime_scale=5.0, grime_thr=0.60)
    mat_col = mat_stylized('pvc_col', '#d3dfe3', '#9eb0b8', scale=7.0, var_amt=0.22,
                           top_lift=0.18, grime_hex='#548c52', grime_scale=4.5, grime_thr=0.62)
    mat_barn = mat_stylized('pvc_b', '#f2ead9', '#c7baa0', scale=14.0, var_amt=0.25, top_lift=0.18)
    mat_bh = mat_stylized('pvc_bh', '#2b2624', '#161312', scale=10.0, var_amt=0.1, top_lift=0.05)

    # Codo de 90 grados hueco (doble pared real: exterior r=0.165, interior r=0.130!) con boca rota irregular
    bm = bmesh.new()
    uv = _ensure_uv(bm)
    n_arc = 14
    segs = 16
    R_bend = 0.42
    r_out, r_in = 0.165, 0.128

    # Centro del arco en (-0.20, 0, -0.20): angulo th de -0.22 (brazo derecho +X) a pi/2 + 0.28 (brazo superior +Z)
    ext_rings, int_rings = [], []
    for ai in range(n_arc):
        t = ai / (n_arc - 1)
        th = -0.18 + t * (math.pi * 0.5 + 0.42)
        # Centro en arco (con segmentos rectos cortos en extremos)
        if th < 0.0:
            c = Vector((R_bend, 0.0, th * R_bend))
            tang = Vector((0.0, 0.0, 1.0))
            rad_v = Vector((1.0, 0.0, 0.0))
        elif th > math.pi * 0.5:
            ext = (th - math.pi * 0.5) * R_bend
            c = Vector((-ext, 0.0, R_bend))
            tang = Vector((-1.0, 0.0, 0.0))
            rad_v = Vector((0.0, 0.0, 1.0))
        else:
            c = Vector((R_bend * math.cos(th), 0.0, R_bend * math.sin(th)))
            tang = Vector((-math.sin(th), 0.0, math.cos(th)))
            rad_v = Vector((math.cos(th), 0.0, math.sin(th)))
        bin_v = Vector((0.0, 1.0, 0.0))

        er, ir = [], []
        for s in range(segs):
            a = s * 2.0 * math.pi / segs
            # Extremo final (ai == n_arc - 1) tiene borde roto/astillado en zigzag!
            jag = 0.0
            if ai == n_arc - 1:
                jag = 0.075 * math.sin(a * 3.0 + 0.5) + 0.045 * math.cos(a * 5.0)
            elif ai == n_arc - 2:
                jag = 0.030 * math.sin(a * 3.0 + 0.5)
            d_n = rad_v * math.cos(a) + bin_v * math.sin(a)
            er.append(bm.verts.new(c + tang * jag + d_n * r_out))
            ir.append(bm.verts.new(c + tang * jag + d_n * r_in))
        ext_rings.append(er)
        int_rings.append(ir)

    # Caras exteriores e interiores
    for ai in range(n_arc - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            fe = bm.faces.new((ext_rings[ai][s], ext_rings[ai][sn], ext_rings[ai + 1][sn], ext_rings[ai + 1][s]))
            fe.material_index = 0
            fi = bm.faces.new((int_rings[ai][sn], int_rings[ai][s], int_rings[ai + 1][s], int_rings[ai + 1][sn]))
            fi.material_index = 1
            for ff in (fe, fi):
                for l in ff.loops: l[uv].uv = (s / segs, ai / n_arc)

    # Cerrar espesor de pared en ambas bocas
    for s in range(segs):
        sn = (s + 1) % segs
        f0 = bm.faces.new((ext_rings[0][sn], ext_rings[0][s], int_rings[0][s], int_rings[0][sn]))
        f0.material_index = 0
        f1 = bm.faces.new((ext_rings[-1][s], ext_rings[-1][sn], int_rings[-1][sn], int_rings[-1][s]))
        f1.material_index = 0
        for ff in (f0, f1):
            for l in ff.loops: l[uv].uv = (0.5, 0.5)

    pipe = _new_obj('pvc_elbow', bm, None, True)
    pipe.data.materials.append(mat_pvc)
    pipe.data.materials.append(mat_in)

    # Collarin acampanado moldeado en el extremo sano (inferior derecho) + brida/anillo central
    c_end = make_torus('col_end', (R_bend, 0.0, -0.055), 0.172, 0.030, maj_segs=18, min_segs=6,
                       scale=(1.0, 1.0, 1.8), mat=mat_col)
    c_mid = make_torus('col_mid', (R_bend * 0.707, 0.0, R_bend * 0.707), 0.172, 0.024, maj_segs=16, min_segs=6,
                       rot_deg=(0, -45, 0), scale=(1.0, 1.0, 1.4), mat=mat_col)

    # Percebes agrupados en el lomo exterior del codo
    barns = make_barnacles('pvc_bn', [
        ((0.44, -0.11, 0.24), (0.75, -0.55, 0.35), 0.058),
        ((0.40, -0.14, 0.30), (0.60, -0.65, 0.45), 0.046),
        ((0.48, -0.06, 0.18), (0.90, -0.35, 0.25), 0.042),
        ((0.12, 0.14, 0.54), (0.20, 0.65, 0.72), 0.052),
        ((0.05, 0.12, 0.56), (0.10, 0.55, 0.82), 0.040),
    ], mat_barn, mat_bh)

    finalizar_y_hornear('tubo_pvc', [pipe, c_end, c_mid] + barns,
                        tex=512, rug=0.55, ao=0.52, ao_dist=0.30, max_tris=1650)


# ==============================================================================
# 7. SILLA_PLAYA (Silla playera plegable rota a rayas turquesa/blanco con aluminio torcido)
# ==============================================================================

def _tex_beach_canvas():
    """Lona playera a rayas turquesa, blanco crema y acento coral."""
    H, W = 256, 256
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    s = (u * 5.0) % 1.0
    img = np.broadcast_to(_hex_rgb('#fff8ea'), (H, W, 3)).copy()
    m_t = s < 0.48
    m_c = (s >= 0.48) & (s < 0.55)
    img[:, m_t[0], :] = _hex_rgb('#17bfb8')
    img[:, m_c[0], :] = _hex_rgb('#ff6647')
    # Textura de tejido de lona
    wv = 0.5 + 0.5 * np.sin(u * 120.0) * np.sin(v * 120.0)
    img = img * (0.94 + 0.08 * wv[..., None])
    return img_from_srgb('tex_canvas', img)


def silla_playa():
    """7. Silla playera plegable doblada/rota (~1.35m) con patas de aluminio torcidas, brazos de madera y lona rayada."""
    mat_alu = mat_stylized('ch_alu', '#d5e0e6', '#8d9da8', scale=10.0, var_amt=0.22,
                           top_lift=0.20, grime_hex='#8a4f28', grime_scale=5.0, grime_thr=0.70,
                           glossy_fake=0.45)
    mat_can = mat_image_uv('ch_can', _tex_beach_canvas(), top_lift=0.16,
                           grime_hex='#557852', grime_scale=4.5, grime_thr=0.72)
    mat_arm = mat_stylized('ch_arm', '#c48345', '#875325', scale=9.0, var_amt=0.24, top_lift=0.16)
    mat_cap = mat_stylized('ch_cap', '#1c2633', '#0e151c', scale=10.0, var_amt=0.12, top_lift=0.10)

    objs = []
    # Marco principal de respaldo + asiento en U (un lado doblado/torcido!)
    # Respaldo inclinado atras (+Y, +Z), asiento adelante (-Y)
    back_frame = make_tube('fr_back', [
        (-0.42, -0.34, -0.06), (-0.42, 0.16, -0.02), (-0.42, 0.24, 0.04),
        (-0.40, 0.44, 0.58), (-0.34, 0.48, 0.64),
        (0.32, 0.50, 0.60), (0.44, 0.42, 0.50),  # esquina derecha doblada hacia abajo!
        (0.42, 0.24, 0.04), (0.42, 0.16, -0.02), (0.42, -0.34, -0.06)
    ], rad=0.024, segs=6, subs=2, mat=mat_alu)
    front_bar = make_tube('fr_front', [
        (-0.42, -0.34, -0.06), (0.0, -0.36, -0.07), (0.42, -0.34, -0.06)
    ], rad=0.024, segs=6, subs=2, mat=mat_alu)

    # Patas plegables en U (pata trasera doblada hacia afuera para aspecto claramente roto!)
    leg_f = make_tube('leg_f', [
        (-0.41, -0.22, -0.05), (-0.44, -0.26, -0.42), (-0.36, -0.28, -0.48),
        (0.36, -0.28, -0.48), (0.44, -0.26, -0.42), (0.41, -0.22, -0.05)
    ], rad=0.022, segs=6, subs=2, mat=mat_alu)
    leg_b = make_tube('leg_b', [
        (-0.41, 0.18, -0.01), (-0.45, 0.34, -0.40), (-0.36, 0.38, -0.47),
        (0.28, 0.36, -0.44), (0.58, 0.44, -0.24), (0.42, 0.18, -0.01)  # pata der rota/doblada!
    ], rad=0.022, segs=6, subs=2, mat=mat_alu)

    # Brazos de madera + soportes (uno ligeramente chueco)
    arm_l = make_bevel_box('arm_l', (-0.44, 0.04, 0.24), (0.048, 0.34, 0.024),
                           bevel=0.012, segs=1, rot_deg=(4, 0, 0), mat=mat_arm)
    arm_r = make_bevel_box('arm_r', (0.45, 0.05, 0.20), (0.048, 0.33, 0.024),
                           bevel=0.012, segs=1, rot_deg=(-8, 12, -5), mat=mat_arm)
    sup_l = make_cyl('sup_l', (-0.43, -0.20, 0.10), 0.018, 0.30, segs=6, mat=mat_alu)
    sup_r = make_cyl('sup_r', (0.43, -0.18, 0.08), 0.018, 0.28, segs=6, rot_deg=(0, 12, 0), mat=mat_alu)

    # Lona de asiento + respaldo esculpida (con ligero hundimiento/pliegue y grosor solido)
    bm = bmesh.new()
    uv = _ensure_uv(bm)
    nu, nv = 9, 10
    # Perfil longitudinal v=0 (borde frente asiento) -> v=0.45 (pliegue asiento/respaldo) -> v=1 (tope respaldo)
    def canvas_pt(iu, iv, th=0.0):
        u = iu / (nu - 1)
        v = iv / (nv - 1)
        x = (u - 0.5) * 0.78
        if v <= 0.48:
            t = v / 0.48
            y = -0.34 + t * 0.54
            z = -0.05 + 0.03 * t - 0.055 * math.sin(u * math.pi) * math.sin(t * math.pi)
        else:
            t = (v - 0.48) / 0.52
            y = 0.20 + t * 0.26
            z = -0.02 + t * 0.62 - 0.04 * (u ** 2) * t  # esquina derecha caida!
            y += 0.04 * math.sin(u * math.pi) * math.sin(t * math.pi)
        # Normal aproximada para grosor
        n = Vector((0, -0.35, 0.92)) if v <= 0.48 else Vector((0, -0.90, 0.42))
        return Vector((x, y, z)) + n * th

    gt = [[bm.verts.new(canvas_pt(i, j, 0.012)) for i in range(nu)] for j in range(nv)]
    gb = [[bm.verts.new(canvas_pt(i, j, -0.012)) for i in range(nu)] for j in range(nv)]
    for j in range(nv - 1):
        for i in range(nu - 1):
            u0, u1 = i / (nu - 1), (i + 1) / (nu - 1)
            v0, v1 = j / (nv - 1), (j + 1) / (nv - 1)
            ft = bm.faces.new((gt[j][i], gt[j][i + 1], gt[j + 1][i + 1], gt[j + 1][i]))
            fb = bm.faces.new((gb[j][i + 1], gb[j][i], gb[j + 1][i], gb[j + 1][i + 1]))
            for ff in (ft, fb):
                for l, uvv in zip(ff.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    l[uv].uv = uvv
    # Bordes laterales
    for i in range(nu - 1):
        for fl in [(gt[0][i], gb[0][i], gb[0][i + 1], gt[0][i + 1]),
                   (gt[-1][i + 1], gb[-1][i + 1], gb[-1][i], gt[-1][i])]:
            fc = bm.faces.new(fl)
            for l in fc.loops: l[uv].uv = (i / nu, 0.5)
    canvas = _new_obj('canvas', bm, mat_can, True)

    # Topes de goma negros en las patas
    caps = [
        make_cyl(f'cp_{k}', p, 0.028, 0.055, segs=6, rot_deg=(0, 90, 0), mat=mat_cap)
        for k, p in enumerate([(-0.34, -0.28, -0.48), (0.34, -0.28, -0.48), (-0.34, 0.38, -0.47)])
    ]

    objs += [back_frame, front_bar, leg_f, leg_b, arm_l, arm_r, sup_l, sup_r, canvas] + caps
    finalizar_y_hornear('silla_playa', objs, tex=512, rug=0.62, ao=0.50, ao_dist=0.35,
                        max_tris=1700, vistas=((35, 22), (145, 18), (245, 30)))


# ==============================================================================
# 8. ANCLA_OXIDADA (Ancla pesada oxidada con cadena y percebes)
# ==============================================================================

def ancla_oxidada():
    """8. Ancla maritima pesada oxidada (~1.45m alto) con cepo, unas, grillete, percebes y cadena."""
    mat_iron = mat_stylized('an_iron', '#4b4648', '#2a2629', scale=7.0, var_amt=0.28,
                            top_lift=0.16, grime_hex='#a3431c', grime_scale=4.5, grime_thr=0.50)
    mat_rust = mat_stylized('an_rust', '#963e1b', '#572210', scale=9.0, var_amt=0.32,
                            top_lift=0.16, grime_hex='#4f7c50', grime_scale=5.0, grime_thr=0.68)
    mat_barn = mat_stylized('an_b', '#f2ead9', '#c7baa0', scale=14.0, var_amt=0.25, top_lift=0.18)
    mat_bh = mat_stylized('an_bh', '#2b2624', '#161312', scale=10.0, var_amt=0.1, top_lift=0.05)

    objs = []
    # Caña central gruesa con ligera conicidad (z: -0.58 a +0.46)
    objs.append(make_cyl('shank', (0, 0, -0.05), 0.088, 1.02, segs=10, bevel=0.018, mat=mat_iron, r_top=0.068))
    # Corona redondeada en la base de la caña
    objs.append(make_sphere('crown', (0, 0, -0.56), (0.125, 0.11, 0.105), 10, 7, mat=mat_rust))

    # Cepo transversal superior (barra horizontal en X con bolas en los extremos)
    objs.append(make_cyl('stock', (0, 0, 0.30), 0.048, 0.78, segs=8, bevel=0.010,
                         rot_deg=(0, 90, 0), mat=mat_rust))
    for sx in (-1, 1):
        objs.append(make_sphere(f'sb_{sx}', (sx * 0.40, 0, 0.30), 0.072, 8, 6, mat=mat_iron))

    # Brazos curvos gemelos (el derecho ligeramente torcido/roto en la punta para storytelling!)
    arm_l = make_tube('arm_l', [
        (0.0, 0.0, -0.54), (-0.22, 0.0, -0.50), (-0.42, 0.0, -0.34), (-0.52, 0.0, -0.10)
    ], rad=[0.082, 0.074, 0.064, 0.046], segs=7, subs=2, mat=mat_iron)
    arm_r = make_tube('arm_r', [
        (0.0, 0.0, -0.54), (0.22, 0.0, -0.50), (0.41, 0.04, -0.33), (0.48, 0.07, -0.14)
    ], rad=[0.082, 0.074, 0.064, 0.048], segs=7, subs=2, mat=mat_iron)
    objs += [arm_l, arm_r]

    # Uñas triangulares clasicas (flukes) en las puntas de los brazos
    def make_fluke(name, pos, rot_d, sc=1.0):
        bm = bmesh.new()
        uv = _ensure_uv(bm)
        # Punta de flecha robusta 3D
        vt = [
            bm.verts.new((0.0, 0.0, 0.16 * sc)),           # 0 punta
            bm.verts.new((-0.12 * sc, -0.06 * sc, -0.08 * sc)),  # 1
            bm.verts.new(( 0.12 * sc, -0.06 * sc, -0.08 * sc)),  # 2
            bm.verts.new(( 0.12 * sc,  0.06 * sc, -0.08 * sc)),  # 3
            bm.verts.new((-0.12 * sc,  0.06 * sc, -0.08 * sc)),  # 4
            bm.verts.new((0.0, 0.0, -0.03 * sc)),          # 5 base centro
        ]
        for fl in [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (1, 4, 3, 2)]:
            f = bm.faces.new(tuple(vt[k] for k in fl))
            for l in f.loops: l[uv].uv = (0.5, 0.5)
        Rm = Euler([math.radians(a) for a in rot_d], 'XYZ').to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation(pos) @ Rm, verts=bm.verts)
        return _new_obj(name, bm, mat_rust, False)

    objs.append(make_fluke('fluke_l', (-0.54, 0.0, -0.06), (0, -24, 0), 1.15))
    objs.append(make_fluke('fluke_r', (0.49, 0.08, -0.11), (8, 32, 12), 0.90))  # uña der astillada/mas corta!

    # Argolla / grillete superior + 5 eslabones de cadena oxidada colgando
    objs.append(make_torus('shackle', (0, 0, 0.55), 0.125, 0.034, maj_segs=14, min_segs=6,
                           rot_deg=(90, 0, 0), mat=mat_rust))
    chain_specs = [
        ((0.08, -0.06, 0.68), (25, 18, 10)),
        ((0.20, -0.12, 0.62), (95, -20, 40)),
        ((0.32, -0.15, 0.50), (20, 35, -15)),
        ((0.40, -0.10, 0.36), (100, 15, 65)),
        ((0.44, -0.02, 0.22), (18, 12, 20)),
    ]
    for idx, (pos, rot_d) in enumerate(chain_specs):
        objs.append(make_torus(f'ch_{idx}', pos, 0.072, 0.022, maj_segs=12, min_segs=5,
                               rot_deg=rot_d, scale=(1.35, 0.85, 1.0),
                               mat=mat_iron if idx % 2 == 0 else mat_rust))

    # Percebes incrustados en la corona y brazo izquierdo
    objs += make_barnacles('an_bn', [
        ((-0.18, -0.06, -0.49), (-0.3, -0.9, -0.2), 0.056),
        ((-0.26, -0.05, -0.45), (-0.4, -0.85, -0.1), 0.044),
        ((0.06, -0.07, -0.16), (0.3, -0.9, 0.1), 0.050),
        ((0.02, -0.07, -0.08), (0.1, -0.95, 0.1), 0.038),
    ], mat_barn, mat_bh)

    finalizar_y_hornear('ancla_oxidada', objs, tex=512, rug=0.72, ao=0.55, ao_dist=0.35,
                        max_tris=1700, vistas=((30, 14), (150, 12), (245, 24)))


MODELOS = {
    'vaso_cafe': vaso_cafe,
    'mascarilla': mascarilla,
    'chancla': chancla,
    'celular_roto': celular_roto,
    'boya_rota': boya_rota,
    'tubo_pvc': tubo_pvc,
    'silla_playa': silla_playa,
    'ancla_oxidada': ancla_oxidada,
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
