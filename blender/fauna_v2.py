"""Fauna marina, buzo mejorado y fauna de superficie v2 para Marea Limpia.
Frente = -Y en Blender (+Z en Godot), arriba = +Z en Blender (+Y en Godot).
Uso:
  blender -b -P blender/fauna_v2.py -- <nombre> [nombre2 ...]
  blender -b -P blender/fauna_v2.py -- all
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *


# ---------- Ayudantes SDF y utilidades ----------
def tubo_e(pts, rad, escala=(1.0, 1.0, 1.0), n=6, **o):
    """Tubo Catmull-Rom con seccion eliptica escalada por (sx, sy, sz) en el espacio local."""
    p = np.array(pts, np.float32)
    r = np.array(rad if hasattr(rad, '__len__') else [rad] * len(p), np.float32)
    Q = np.concatenate([p, r[:, None]], 1)
    E = np.concatenate([[2 * Q[0] - Q[1]], Q, [2 * Q[-1] - Q[-2]]])
    S = []
    for i in range(1, len(E) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, e = E[i - 1:i + 3]
            S.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
    S = np.array(S + [E[-2]], np.float32)
    S[:, 3] = np.maximum(S[:, 3], .002)
    sc = np.array(escala, np.float32)
    inv_sc = 1.0 / sc
    smin = float(sc.min())

    def d(P):
        m = np.full(len(P), 9.0, np.float32)
        for a, b in zip(S[:-1], S[1:]):
            v = b[:3] - a[:3]
            t = np.clip(((P - a[:3]) @ v) / (v @ v + 1e-9), 0.0, 1.0)
            q = (P - a[:3] - t[:, None] * v) * inv_sc
            m = np.minimum(m, (np.linalg.norm(q, axis=1) - (a[3] + (b[3] - a[3]) * t)) * smin)
        return m

    pad = S[:, 3:] * sc[None, :]
    return F(d, (S[:, :3] - pad).min(0), (S[:, :3] + pad).max(0), **o)


def ojo_esfera(c, r, iris='#1d5a68', pupila='#0e161d', esclerotica='#ffffff', brillo_off=(.0, -.26, .28)):
    """Color de ojo estilizado con esclerotica, iris con aro, pupila y doble brillo."""
    c = np.array(c, np.float32)
    bo = np.array(brillo_off, np.float32) * r

    def f(P):
        q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - np.array([abs(c[0]), c[1], c[2]], np.float32)
        d = np.hypot(q[:, 1], q[:, 2])
        col = np.tile(lin(esclerotica), (len(P), 1))
        col = mezcla(col, lin(iris), paso(r * .74, r * .64, d))
        col = mezcla(col, lin(pupila), paso(r * .50, r * .40, d))
        b1 = np.hypot(q[:, 1] - bo[1], q[:, 2] - bo[2])
        b2 = np.hypot(q[:, 1] + bo[1] * .55, q[:, 2] + bo[2] * .65)
        col = mezcla(col, lin('#ffffff'), paso(r * .25, r * .15, b1))
        col = mezcla(col, lin('#d8f8ff'), paso(r * .13, r * .07, b2))
        return col

    return f


def ojo_mamifero(c, r, iris='#256982', pupila='#0b131c'):
    """Ojo calido y brillante estilo Pixar (sin blanco excesivo alrededor, ideal para delfin/ballena/gaviota)."""
    c = np.array(c, np.float32)

    def f(P):
        q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - np.array([abs(c[0]), c[1], c[2]], np.float32)
        d = np.hypot(q[:, 1], q[:, 2])
        col = mezcla(np.tile(lin(pupila), (len(P), 1)), lin(iris), paso(r * .15, -r * .55, q[:, 2]) * .75)
        col = mezcla(col, lin('#ffffff'), paso(r * .38, r * .22, np.hypot(q[:, 1] + r * .28, q[:, 2] - r * .30)))
        col = mezcla(col, lin('#c4f4ff'), paso(r * .20, r * .10, np.hypot(q[:, 1] - r * .26, q[:, 2] + r * .28)))
        return col

    return f


def ojo_frontal(c, r, iris='#1d3540', pupila='#0a0e14'):
    """Ojo en pedunculo mirando hacia adelante (-Y), blanco detras y pupila nitida al frente."""
    c = np.array(c, np.float32)

    def f(P):
        q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - np.array([abs(c[0]), c[1], c[2]], np.float32)
        frente = paso(.004, -.010, q[:, 1])
        d = np.hypot(q[:, 0], q[:, 2])
        col = np.tile(lin('#ffffff'), (len(P), 1))
        col = mezcla(col, lin(iris), paso(r * .64, r * .52, d) * frente)
        col = mezcla(col, lin(pupila), paso(r * .48, r * .36, d) * frente)
        b1 = np.hypot(q[:, 0] - r * .18, q[:, 2] - r * .22)
        b2 = np.hypot(q[:, 0] + r * .18, q[:, 2] + r * .20)
        col = mezcla(col, lin('#ffffff'), paso(r * .24, r * .14, b1) * frente)
        col = mezcla(col, lin('#d6f8ff'), paso(r * .12, r * .06, b2) * frente)
        return col

    return f


def reportar(nom, obj, anims=()):
    """Imprime triangulos y tamano final en metros en ejes Godot (X, Y=Z_bl, Z=Y_bl)."""
    tris = len(obj.data.loop_triangles) or sum(len(p.vertices) - 2 for p in obj.data.polygons)
    P = np.array([obj.matrix_world @ Vector(v.co) for v in obj.data.vertices], np.float32)
    sz = P.max(0) - P.min(0)
    mn, mx = P.min(0), P.max(0)
    print(
        f"[METRIC] {nom}: tris={tris} "
        f"godot_size=({sz[0]:.2f}, {sz[2]:.2f}, {sz[1]:.2f})m "
        f"bl_z=[{mn[2]:.2f},{mx[2]:.2f}] anims={list(anims)}",
        flush=True,
    )


def escalar_rig(obj, factor):
    """Escala armature y malla limpiamente aplicando la escala para exportar con scale=(1,1,1)."""
    a = obj.parent
    if a and a.type == 'ARMATURE':
        a.scale = (factor, factor, factor)
        activar(a)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        activar(obj)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    else:
        obj.scale = (factor, factor, factor)
        activar(obj)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


# ==============================================================================
# 1. BUZO (upgraded: twin tanks, bright visor/mask, tool belt, knee pads, +caminar)
# ==============================================================================
def hacer_buzo():
    limpiar()
    AM, AM2 = '#ffc61e', '#ffad16'
    CO, CO2 = '#ff5733', '#ff8c66'
    TI, TI2 = '#123e4d', '#1f5e70'
    PI, BL, PL = '#f8bc90', '#f7fbf6', '#e6f1f2'
    ORO, TUR = '#ffd24c', '#33d2cc'

    def traje(P):
        c = mezcla(np.tile(lin(AM), (len(P), 1)), lin(AM2), paso(.95, .45, P[:, 2]) * .45)
        # Franja deportiva lateral coral en torso
        c = mezcla(c, lin(CO), paso(.018, .0, np.abs(np.abs(P[:, 0]) - .232) - .030) * (P[:, 2] > .52) * (P[:, 2] < 1.06))
        # Ribete blanco fino junto a la franja coral
        c = mezcla(c, lin(BL), paso(.010, .003, np.abs(np.abs(P[:, 0]) - .195)) * (P[:, 2] > .54) * (P[:, 2] < 1.04) * .85)
        # Cierre frontal y panel pecho oscuro
        c = mezcla(c, lin(TI), paso(.014, .004, np.abs(P[:, 0])) * (P[:, 1] < 0) * (P[:, 2] > .56))
        # Rodilleras reforzadas en las piernas
        rod = np.hypot(np.abs(P[:, 0]) - .142, (P[:, 2] - .215) * 1.15)
        c = mezcla(c, lin(TI2), paso(.068, .052, rod) * (P[:, 1] < .01))
        # Coderas sutiles
        cod = np.hypot(np.abs(P[:, 0]) - .42, (P[:, 2] - .74) * 1.2)
        c = mezcla(c, lin(TI2), paso(.055, .040, cod) * (P[:, 1] > -.01))
        return c

    def capucha(P):
        c = np.tile(lin(CO), (len(P), 1))
        c = mezcla(c, lin(BL), paso(.078, .062, np.abs(P[:, 0])))
        # Linea delgada teal en los bordes de la banda blanca
        c = mezcla(c, lin(TI), paso(.012, .004, np.abs(np.abs(P[:, 0]) - .078)))
        return c

    def aleta_col(P):
        c = np.tile(lin(CO), (len(P), 1))
        u = np.abs(((np.abs(P[:, 0]) - .20 + P[:, 1] * .16) * 13.0) % 1.0 - .5)
        c = mezcla(c, lin('#ff9e74'), paso(.34, .46, u) * paso(-.16, -.28, P[:, 1]) * .9)
        # Punta amarilla vibrante en las aletas
        c = mezcla(c, lin(AM), paso(-.44, -.51, P[:, 1]))
        return c

    def visor_ojos(P):
        x = np.abs(P[:, 0])
        z = P[:, 2]
        # Cristal turquesa mas luminoso con degradado celeste
        c = mezcla(np.tile(lin('#5be3ec'), (len(P), 1)), lin('#d6fffd'), paso(1.32, 1.50, z))
        # Esclerotica grande y expresiva
        c = mezcla(c, lin('#ffffff'), paso(.086, .076, np.hypot(x - .098, (z - 1.406) * .88)))
        # Iris calido avellana/ambar con pupila profunda
        a = np.hypot(x - .092, z - 1.402)
        c = mezcla(c, lin('#5c341d'), paso(.054, .046, a))
        c = mezcla(c, lin('#8c532c'), paso(.044, .036, a) * paso(1.42, 1.37, z) * .6)
        c = mezcla(c, lin('#160d0a'), paso(.032, .026, a))
        # Doble brillo en los ojos
        c = mezcla(c, lin('#ffffff'), paso(.019, .012, np.hypot(P[:, 0] - np.sign(P[:, 0]) * .092 - .017, z - 1.422)))
        c = mezcla(c, lin('#d6ffff'), paso(.011, .006, np.hypot(P[:, 0] - np.sign(P[:, 0]) * .092 + .018, z - 1.384)))
        # Cejas alegres sutiles
        ceja = np.hypot((x - .095) * .6, z - 1.486 + (x - .095) ** 2 * 1.4)
        c = mezcla(c, lin('#3b2014'), paso(.014, .008, ceja) * .8)
        # Doble reflejo diagonal brillante del vidrio del visor
        c = mezcla(c, lin('#ffffff'), paso(.018, .009, np.abs(P[:, 0] * .85 + z - 1.615)) * .68)
        c = mezcla(c, lin('#ffffff'), paso(.009, .004, np.abs(P[:, 0] * .85 + z - 1.572)) * .45)
        return c

    cab = dict(hueso='cabeza')
    pech = dict(hueso='pecho')
    tor = dict(hueso='torso')

    fs = [
        # Torso, pecho y cadera
        elip((0, 0, .74), (.235, .185, .29), color=traje, k=.06, **tor),
        elip((0, 0, .96), (.228, .172, .15), color=traje, k=.09, **pech),
        elip((0, .01, .52), (.202, .17, .14), color=traje, k=.08, **tor),
        # Cinturon utilitario con hebilla dorada, bolsas laterales y funda de herramientas
        toro((0, 0, .60), .208, .034, e=(1.0, .86, 1.35), color=TI, k=.014, **tor),
        caja((0, -.196, .60), (.054, .032, .046), .012, color=ORO, k=.008, **tor),
        # Bolsas/pesos en el cinturon (izq y der) + estuche coral de cuchillo en cadera der
        caja((.212, -.02, .60), (.038, .052, .048), .015, color=CO, k=.008, **tor),
        caja((-.212, -.02, .60), (.038, .052, .048), .015, color=TI2, k=.008, **tor),
        cil((-.218, -.03, .53), .024, .052, .010, g=(10, -8, 0), color=ORO, k=.008, **tor),
        # Cuello neopreno
        toro((0, 0, 1.095), .105, .046, color=TI, k=.028, **pech),
        # Cabeza con capucha y rostro
        elip((0, .01, 1.41), (.315, .30, .315), color=capucha, k=.04, **cab),
        elip((0, -.075, 1.385), (.255, .25, .255), color=PI, k=.012, **cab),
        elip((0, -.328, 1.26), (.045, .030, .028), color='#eb9972', k=.025, **cab),
        # Mascara y visor brillante
        caja((0, -.255, 1.41), (.262, .088, .138), .085, color=TI, k=.018, **cab),
        caja((0, -.336, 1.41), (.216, .052, .098), .058, color='#8fe9f2', k=.008, resta=True, **cab),
        caja((0, -.262, 1.41), (.220, .036, .102), .020, color=visor_ojos, k=.004, **cab),
        toro((0, .01, 1.42), .310, .025, g=(6, 0, 0), e=(1.0, 1.0, 1.5), color=TI, k=.01, **cab),
        # Regulador bucal con boton central coral + manguera de aire
        cil((0, -.352, 1.212), .064, .036, .02, g=(90, 0, 0), color=TI, k=.018, **cab),
        cil((0, -.388, 1.212), .038, .014, .008, g=(90, 0, 0), color=CO, k=.006, **cab),
        curva([(.06, -.35, 1.21), (.30, -.24, 1.13), (.30, .10, 1.07), (.12, .26, 1.07)], .022, color=TI, k=.014, **pech),
        # Esnorquel turquesa con boquilla superior coral y clip de mascara
        curva([(.33, -.12, 1.24), (.358, -.03, 1.45), (.348, .06, 1.72), (.31, .12, 1.80)], [.028] * 4, color=TUR, k=.01, **cab),
        cil((.315, .115, 1.80), .038, .032, .012, g=(-30, -15, 0), color=CO, k=.008, **cab),
        caja((.325, -.02, 1.43), (.032, .026, .024), .008, color=CO, k=.008, **cab),
        # TANQUES GEMELOS DE OXIGENO (twin tanks, con holgura limpia detras de la nuca!)
        caja((.095, .288, .81), (.090, .090, .265), .086, color=PL, k=.016, **pech),
        caja((-.095, .288, .81), (.090, .090, .265), .086, color=PL, k=.016, **pech),
        # Bandas sujetadoras coral en ambos tanques
        caja((0, .288, .94), (.192, .096, .022), .016, color=CO, k=.008, **pech),
        caja((0, .288, .69), (.192, .096, .022), .016, color=CO, k=.008, **pech),
        # Valvulas, puente colector superior y perillas doradas
        cil((.095, .288, 1.095), .033, .038, .012, color=TI, k=.012, **pech),
        cil((-.095, .288, 1.095), .033, .038, .012, color=TI, k=.012, **pech),
        curva([(-.095, .288, 1.115), (0, .288, 1.126), (.095, .288, 1.115)], .020, color=TI, k=.010, **pech),
        cil((.095, .288, 1.142), .042, .014, .010, color=ORO, k=.007, **pech),
        cil((-.095, .288, 1.142), .042, .014, .010, color=ORO, k=.007, **pech),
        # Reloj/computadora de buceo en la muneca izquierda
        caja((.488, -.068, .555), (.030, .036, .024), .010, g=(18, 22, 0), color=TUR, k=.006, hueso='mano.L'),
    ]

    L = [
        # Tirante de arnes + anillo D dorado en el pecho
        curva([(.142, .0, 1.10), (.158, -.112, .97), (.152, -.145, .76), (.146, -.152, .61)], [.034, .036, .036, .034], color=TI, k=.012, **pech),
        toro((.158, -.140, .93), .024, .009, g=(90, 0, 0), color=ORO, k=.006, **pech),
        # Brazo, antebrazo, puno y guante coral
        curva([(.20, 0, 1.00), (.34, 0, .88), (.42, -.01, .74)], [.088, .078, .068], color=traje, k=.058, hueso='brazo.L'),
        curva([(.42, -.01, .74), (.47, -.045, .62), (.49, -.08, .52)], [.068, .063, .058], color=traje, k=.030, hueso='mano.L'),
        toro((.482, -.068, .545), .056, .018, g=(18, 22, 0), color=TI, k=.010, hueso='mano.L'),
        elip((.503, -.095, .46), (.070, .060, .085), (18, 14, 0), color=CO, k=.020, hueso='mano.L'),
        elip((.450, -.150, .475), (.028, .055, .032), (30, 0, 30), color=CO, k=.024, hueso='mano.L'),
        # Pierna, pantorrilla, bota y aleta hidrodinamica
        curva([(.105, 0, .50), (.13, -.01, .33), (.14, 0, .22)], [.112, .096, .083], color=traje, k=.050, hueso='muslo.L'),
        curva([(.14, 0, .22), (.15, .01, .10), (.155, 0, 0)], [.083, .076, .070], color=traje, k=.030, hueso='pierna.L'),
        toro((.153, 0, .055), .070, .020, color=TI, k=.010, hueso='pierna.L'),
        elip((.16, -.045, -.045), (.085, .125, .072), color=TI, k=.034, hueso='pie.L'),
        caja((.20, -.30, -.075), (.106, .185, .026), .024, g=(0, 0, 9), color=aleta_col, k=.022, hueso='pie.L'),
        elip((.226, -.475, -.078), (.145, .112, .027), (0, 0, 9), color=aleta_col, k=.022, hueso='pie.L'),
    ]
    fs += L + [espejo(f) for f in L]

    # Repasos de tinta para bordes super nitidos
    rostro = elip((0, -.20, 1.31), (.225, .20, .20), color=PI, solo_color=True)
    marco = [f for f in fs if f.color == TI and f.hueso == 'cabeza']
    regul = [f for f in fs if f.hueso in ('cabeza', 'pecho') and f.color in (CO, TI) and f.lo[1] < -.30 and f.hi[2] < 1.33]
    cintos = [L[0], espejo(L[0]), fs[3], L[4], espejo(L[4]), fs[8]]
    fs += (
        [rostro]
        + [tinta(f, .009) for f in marco]
        + [caja((0, -.33, 1.41), (.216, .048, .099), .058, color=visor_ojos, solo_color=True)]
        + [tinta(f, .006) for f in regul]
        + [tinta(f, .007) for f in cintos]
        + [tinta(fs[4], .007), tinta(fs[5], .006), tinta(fs[6], .006)]
    )

    hue = {
        'torso': ((0, 0, .50), (0, 0, .80), None),
        'pecho': ((0, 0, .80), (0, 0, 1.10), 'torso'),
        'cabeza': ((0, 0, 1.12), (0, 0, 1.60), 'pecho'),
    }
    for s, x in (('.L', 1), ('.R', -1)):
        hue |= {
            'brazo' + s: ((x * .20, 0, 1.00), (x * .42, -.01, .74), 'pecho'),
            'mano' + s: ((x * .42, -.01, .74), (x * .50, -.09, .46), 'brazo' + s),
            'muslo' + s: ((x * .105, 0, .50), (x * .14, 0, .22), 'torso'),
            'pierna' + s: ((x * .14, 0, .22), (x * .155, 0, 0), 'muslo' + s),
            'pie' + s: ((x * .155, 0, 0), (x * .17, -.40, -.08), 'pierna' + s),
        }

    o = esculpir('buzo', fs, vox=.0115, tris=4300, tex=1024, huesos=hue, rug=.40)
    S = lambda u, f=0.0: math.sin((u + f) * 2.0 * math.pi)

    def patada(a, br):
        def p(u):
            d = {'torso': (0, S(u) * 4 * a, 0), 'pecho': (-4, -S(u) * 5 * a, 0), 'cabeza': (-34 * br - 4, S(u) * 2, 0)}
            for s, f, x in (('.L', 0.0, 1), ('.R', 0.5, -1)):
                d |= {
                    'muslo' + s: (S(u, f) * 26 * a + 4, 0, 0),
                    'pierna' + s: (max(-6, 16 + S(u, f - .2) * 20) * a, 0, 0),
                    'pie' + s: (58 * (.4 + .6 * br) + S(u, f - .32) * 20 * a, 0, 0),
                    'brazo' + s: (18 * br + S(u, f) * 7, 0, x * (34 - 46 * br + S(u, .25) * 6)),
                    'mano' + s: (-18 - S(u, f) * 8, 0, 0),
                }
            return d
        return p

    def caminar(u):
        # Caminata alegre y firme con aletas sobre la isla y la cubierta del barco
        bob = abs(S(u)) * .038
        d = {
            'torso': (-3 + S(u * 2) * 2, S(u) * 4.5, S(u) * 6.5, 0, 0, bob),
            'pecho': (-4, -S(u) * 3.5, -S(u) * 9.0),
            'cabeza': (6 + S(u * 2, .25) * 2.5, -S(u) * 1.5, S(u) * 2.5),
        }
        for s, f, x in (('.L', 0.0, 1), ('.R', 0.5, -1)):
            sw = S(u, f)  # negativo = pierna avanza hacia -Y
            lift = max(0.0, -S(u, f - .18))
            d |= {
                'muslo' + s: (sw * 28 - 4, 0, 0),
                'pierna' + s: (lift * 42 + max(0.0, sw) * 14, 0, 0),
                # Alza ligeramente la punta de la aleta durante el paso para no clavarse en la arena
                'pie' + s: (-lift * 16 + max(0.0, sw) * 10, 0, 0),
                'brazo' + s: (-sw * 24, 0, x * 2),
                'mano' + s: (-18 - max(0.0, sw) * 12, 0, 0),
            }
        return d

    animar('nadar', 30, patada(1.0, 1.0))
    animar('flotar', 72, patada(0.42, 0.25))
    animar('caminar', 32, caminar)
    exportar('buzo', anim=True)
    guardar('buzo')
    a = bpy.data.objects['Esqueleto']
    for t in a.animation_data.nla_tracks:
        t.mute = True
    foto('buzo', ((28, 8), (180, 10), (90, 4)), zoom=1.15, tam=560)
    # Vista extra caminando para verificar visualmente el ciclo caminar
    for t in a.animation_data.nla_tracks:
        t.mute = t.name != 'caminar'
    foto('buzo_caminar', ((55, 8), (115, 6)), zoom=1.1, tam=480, cuadro=8)
    for t in a.animation_data.nla_tracks:
        t.mute = False
    guardar('buzo')
    reportar('buzo', o, ('nadar', 'flotar', 'caminar'))


# ==============================================================================
# 2. TORTUGA (upgraded: deeper sunburst scutes, cute brow/eyes, scalloped fins, 3400 tris)
# ==============================================================================
def hacer_tortuga():
    limpiar()
    PIEL, PIEL2, PIEL3, VIENTRE = lin('#54bd8f'), lin('#26735d'), lin('#82d9ad'), lin('#f9e9bd')

    def piel(P):
        n = ruido(P + 3, 9.5) * .6 + ruido(P + 8, 19) * .4
        c = mezcla(np.tile(PIEL, (len(P), 1)), PIEL2, paso(.48, .57, n) * .88)
        c = mezcla(c, PIEL3, paso(.72, .85, ruido(P + 1, 14)) * .35)
        # Escamas oscuras a lo largo del borde delantero de las aletas
        borde = paso(-.55, -.82, P[:, 1]) * paso(.55, .95, np.abs(P[:, 0]))
        c = mezcla(c, PIEL2, borde * paso(.45, .62, ruido(P * 2.0, 14)) * .75)
        return mezcla(c, VIENTRE, paso(.03, -.10, P[:, 2] - .01) * .85)

    CEN = (
        [(0, y, 0) for y in (-.54, -.10, .35, .74)]
        + [(s * .46, y, 0) for s in (-1, 1) for y in (-.38, .08, .50)]
        + [(s * (.80 - abs(y) * .22), y, 0) for s in (-1, 1) for y in (-.64, -.24, .18, .58, .90)]
    )

    def caparazon(P):
        D = np.sort(np.stack([np.hypot((P[:, 0] - c[0]) * 1.06, P[:, 1] - c[1]) for c in CEN], 1), 1)
        b = D[:, 1] - D[:, 0]
        # Centro ambar calido irradiando hacia caoba rico con anillos de crecimiento
        c = mezcla(np.tile(lin('#91431e'), (len(P), 1)), lin('#ee9f3e'), paso(.34, .0, D[:, 0]) * .88)
        anillo = np.abs(np.sin(D[:, 0] * 28.0))
        c = mezcla(c, lin('#6b2d15'), paso(.75, .95, anillo) * .28)
        ray = ruido(P * np.array([1.2, 1.2, .2]), 26)
        c = mezcla(c, lin('#682e18'), paso(.56, .82, ray) * .32)
        # Surcos dorados luminosos entre escudos
        return mezcla(np.tile(lin('#ffe9aa'), (len(P), 1)), c, paso(.018, .055, b))

    def surcos(f):
        d0 = f.d
        def d(P):
            D = np.sort(np.stack([np.hypot((P[:, 0] - c[0]) * 1.06, P[:, 1] - c[1]) for c in CEN], 1), 1)
            return d0(P) - .022 * paso(.0, .10, D[:, 1] - D[:, 0]) * (P[:, 2] > .01)
        f.d = d
        return f

    def ojo(P):
        a = np.linalg.norm(P - np.array([.295, -1.59, .218]), axis=1)
        b = np.linalg.norm(P - np.array([.318, -1.55, .125]), axis=1)
        c = mezcla(np.tile(lin('#0d1720'), (len(P), 1)), lin('#2e858c'), paso(.22, .11, P[:, 2]) * .75)
        c = mezcla(c, lin('#ffffff'), paso(.056, .038, a))
        return mezcla(c, lin('#c6f8ff'), paso(.030, .016, b))

    L = [
        curva([(.52, -.62, -.02), (.98, -.82, -.03), (1.36, -.62, -.05), (1.62, -.20, -.08)], [.17, .20, .17, .05], color=piel, k=.12, hueso='aleta.L'),
        elip((1.12, -.60, -.04), (.42, .24, .052), (0, 4, 24), color=piel, k=.12, hueso='aleta.L'),
        elip((1.42, -.38, -.06), (.36, .15, .046), (0, 6, 52), color=piel, k=.10, hueso='punta.L'),
        elip((.60, .84, -.03), (.34, .17, .055), (0, 5, 42), color=piel, k=.12, hueso='pata.L'),
        # Ojo expresivo y ceja suave
        elip((.236, -1.50, .175), (.105, .118, .135), (0, 0, -24), color=ojo, k=.008, hueso='cabeza'),
        curva([(.16, -1.50, .295), (.24, -1.54, .285), (.28, -1.46, .255)], .028, color=piel, k=.035, hueso='cabeza'),
    ]
    fs = [
        surcos(elip((0, .08, .105), (.86, 1.04, .45), color=caparazon, k=.06, hueso='cuerpo')),
        elip((0, .08, -.02), (.78, .98, .27), color='#f8e8b8', k=.05, hueso='cuerpo'),
        toro((0, .08, .02), .845, .058, e=(1.0, 1.21, 1.0), color='#c96d32', k=.06, hueso='cuerpo'),
        curva([(0, -.75, 0), (0, -1.05, .04), (0, -1.30, .09)], [.25, .20, .20], color=piel, k=.10, hueso='cuello'),
        elip((0, -1.42, .13), (.315, .355, .285), color=piel, k=.09, hueso='cabeza'),
        elip((0, -1.68, .035), (.195, .175, .155), color=piel, k=.09, hueso='cabeza'),
        # Sonrisa alegre tallada
        curva([(-.20, -1.66, .02), (-.11, -1.81, -.035), (0, -1.86, -.03), (.11, -1.81, -.035), (.20, -1.66, .02)], .015, color='#235447', k=.02, hueso='cabeza', resta=True),
        curva([(0, .95, -.02), (0, 1.25, -.05)], [.10, .025], color=piel, k=.08, hueso='cuerpo'),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(L[4], .005), tinta(espejo(L[4]), .005)]

    hue = {
        'cuerpo': ((0, .50, 0), (0, -.40, 0), None),
        'cuello': ((0, -.75, 0), (0, -1.15, .05), 'cuerpo'),
        'cabeza': ((0, -1.15, .06), (0, -1.65, .10), 'cuello'),
    }
    for s, x in (('.L', 1), ('.R', -1)):
        hue |= {
            'aleta' + s: ((x * .55, -.62, -.02), (x * 1.20, -.72, -.04), 'cuerpo'),
            'punta' + s: ((x * 1.20, -.72, -.04), (x * 1.62, -.20, -.08), 'aleta' + s),
            'pata' + s: ((x * .42, .70, -.02), (x * .85, 1.05, -.04), 'cuerpo'),
        }

    o = esculpir('tortuga', fs, vox=.0165, tris=3400, tex=1024, huesos=hue, rug=.46)
    S = lambda u, f=0.0: math.sin((u + f) * 2.0 * math.pi)
    animar('nadar', 60, lambda u: {
        'aleta.L': (S(u) * 32, 0, S(u, .25) * 16),
        'aleta.R': (S(u) * 32, 0, -S(u, .25) * 16),
        'punta.L': (S(u, -.14) * 26, 0, 0),
        'punta.R': (S(u, -.14) * 26, 0, 0),
        'pata.L': (S(u, .4) * 14, 0, S(u, .1) * 10),
        'pata.R': (S(u, .4) * 14, 0, -S(u, .1) * 10),
        'cuello': (S(u, .1) * 5, 0, 0),
        'cabeza': (S(u, .3) * 4, 0, 0),
        'cuerpo': (S(u, .3) * 2.5, 0, 0, 0, 0, S(u, .5) * .05),
    })
    exportar('tortuga', anim=True)
    guardar('tortuga')
    foto('tortuga', cuadro=12, tam=520)
    reportar('tortuga', o, ('nadar',))


# ==============================================================================
# 3-5. PECES MEJORADOS: payaso, cirujano, dorado (siluetas y aletas distintivas!)
# ==============================================================================
def hacer_payaso():
    limpiar()

    def col_cuerpo(P):
        c = mezcla(np.tile(lin('#ff6a0d'), (len(P), 1)), lin('#ffa738'), paso(.15, -.38, P[:, 2]) * .75)
        # 3 bandas blancas clasicas con contorno negro nitido y curva central hacia adelante
        curva_mid = .085 * np.exp(-((P[:, 2] - .02) / .20) ** 2)
        bandas = [
            (-.27, .072, .035 * np.cos(P[:, 2] * 6.5)),
            (.11, .088, curva_mid),
            (.56, .048, .02 * np.cos(P[:, 2] * 7.0)),
        ]
        for y0, w, off in bandas:
            d = np.abs(P[:, 1] - y0 + off)
            c = mezcla(c, lin('#18151f'), paso(w + .034, w + .018, d))
            c = mezcla(c, lin('#ffffff'), paso(w + .005, w - .009, d))
        return c

    def col_aleta(P):
        # Naranja vivo con borde negro nitido en puntas
        r = np.maximum(np.abs(P[:, 2]) - .35, 0) + np.maximum(P[:, 1] - .88, 0) + np.maximum(np.abs(P[:, 0]) - .34, 0)
        c = mezcla(np.tile(lin('#ff7314'), (len(P), 1)), lin('#ffa93d'), paso(.1, -.2, P[:, 2]) * .4)
        return mezcla(c, lin('#16141d'), paso(.13, .19, r))

    fs = [
        # Cuerpo regordete expresivo
        elip((0, .02, 0), (.30, .60, .44), color=col_cuerpo, k=.05),
        elip((0, -.36, -.04), (.24, .30, .30), color=col_cuerpo, k=.10),
        curva([(0, .38, 0), (0, .74, 0)], [.21, .11], color=col_cuerpo, k=.08),
        # Cola redondeada en abanico (autentica de pez payaso!)
        elip((0, .94, .0), (.032, .22, .30), (0, 0, 0), color=col_aleta, k=.05),
        elip((0, .98, .15), (.028, .16, .14), (20, 0, 0), color=col_aleta, k=.04),
        elip((0, .98, -.15), (.028, .16, .14), (-20, 0, 0), color=col_aleta, k=.04),
        # Aleta dorsal doble lobulada
        elip((0, -.08, .44), (.028, .22, .16), (-10, 0, 0), color=col_aleta, k=.04),
        elip((0, .28, .40), (.026, .20, .14), (-22, 0, 0), color=col_aleta, k=.04),
        # Aleta anal y pelvicas
        elip((0, .30, -.41), (.026, .19, .12), (16, 0, 0), color=col_aleta, k=.04),
        # Sonrisa amigable
        curva([(-.09, -.60, -.09), (0, -.65, -.11), (.09, -.60, -.09)], .014, color='#5a2214', k=.012, resta=True),
    ]
    ojo = ojo_esfera((.20, -.38, .11), .125, iris='#2b1b16', pupila='#0c0e14')
    L = [
        elip((.34, -.04, -.10), (.21, .16, .026), (0, 36, 26), color=col_aleta, k=.035),
        elip((.12, -.05, -.42), (.07, .12, .022), (0, 58, 12), color=col_aleta, k=.03),
        elip((.20, -.38, .11), (.078, .122, .122), color=ojo, k=.010),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(L[2], .005), tinta(espejo(L[2]), .005)]

    o = esculpir('payaso', fs, vox=.0105, tris=1350, tex=512, rug=.36)
    exportar('payaso')
    guardar('payaso')
    foto('payaso', ((58, 10), (90, 0), (25, 15)), tam=420)
    reportar('payaso', o)


def hacer_cirujano():
    limpiar()

    def col_cuerpo(P):
        # Azul cobalto electrico con degradado celeste suave en panza
        c = mezcla(np.tile(lin('#1565f2'), (len(P), 1)), lin('#4bb8ff'), paso(.04, -.36, P[:, 2]) * .75)
        # Paleta negra clasica del cirujano real (curva organica limpia sin corte recto!)
        oval_ext = np.hypot((P[:, 1] - .10) * .72, (P[:, 2] - .13) * 1.05)
        oval_int = np.hypot((P[:, 1] - .14) * .86, (P[:, 2] - .06) * 1.18)
        paleta = paso(.29, .24, oval_ext) * paso(.115, .155, oval_int) * (P[:, 1] > -.34) * (P[:, 1] < .58)
        trazo_ojo = paso(.052, .028, np.abs(P[:, 2] - .18 + (P[:, 1] + .28) * .32)) * (P[:, 1] > -.36) * (P[:, 1] < -.04)
        c = mezcla(c, lin('#0d1633'), np.maximum(paleta, trazo_ojo))
        # Cuna amarilla brillante que entra hacia la cola
        cuna = paso(.46, .58, P[:, 1]) * paso(.24, .06, np.abs(P[:, 2]) - (P[:, 1] - .46) * .45)
        c = mezcla(c, lin('#ffda24'), cuna)
        return c

    def col_aleta_dorsal(P):
        c = mezcla(np.tile(lin('#1565f2'), (len(P), 1)), lin('#0d1633'), paso(.36, .48, np.abs(P[:, 2])))
        return mezcla(c, lin('#68ccff'), paso(.50, .56, np.abs(P[:, 2])) * .6)

    def col_cola(P):
        c = np.tile(lin('#ffda24'), (len(P), 1))
        # Borde oscuro fino arriba y abajo de la cola amarilla
        return mezcla(c, lin('#101c40'), paso(.28, .35, np.abs(P[:, 2])) * paso(.82, .94, P[:, 1]) * .75)

    fs = [
        # Silueta alta y esbelta de pez cirujano
        elip((0, 0, 0), (.195, .60, .44), color=col_cuerpo, k=.05),
        elip((0, -.36, -.03), (.15, .28, .28), color=col_cuerpo, k=.09),
        curva([(0, .38, 0), (0, .72, 0)], [.18, .085], color=col_cuerpo, k=.07),
        # Cola en media luna amarilla vibrante
        elip((0, .92, .20), (.026, .24, .14), (44, 0, 0), color=col_cola, k=.045),
        elip((0, .92, -.20), (.026, .24, .14), (-44, 0, 0), color=col_cola, k=.045),
        elip((0, .82, 0), (.028, .12, .14), (0, 0, 0), color=col_cola, k=.045),
        # Aletas dorsal y anal largas y continuas
        elip((0, .06, .44), (.024, .42, .14), (-8, 0, 0), color=col_aleta_dorsal, k=.04),
        elip((0, .14, -.41), (.024, .34, .12), (10, 0, 0), color=col_aleta_dorsal, k=.04),
        curva([(-.06, -.60, -.07), (0, -.64, -.09), (.06, -.60, -.07)], .012, color='#0d2248', k=.010, resta=True),
    ]
    ojo = ojo_esfera((.135, -.38, .12), .105, iris='#2b75c9', pupila='#0c101a')
    L = [
        elip((.22, -.02, -.12), (.19, .12, .022), (0, 34, 28), color='#ffda24', k=.035),
        elip((.135, -.38, .12), (.062, .105, .105), color=ojo, k=.010),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(L[1], .004), tinta(espejo(L[1]), .004)]

    o = esculpir('cirujano', fs, vox=.0105, tris=1100, tex=512, rug=.35)
    exportar('cirujano')
    guardar('cirujano')
    foto('cirujano', ((58, 10), (90, 0), (25, 15)), tam=420)
    reportar('cirujano', o)


def hacer_dorado():
    limpiar()

    def col_cuerpo(P):
        c = mezcla(np.tile(lin('#ffd524'), (len(P), 1)), lin('#fff6bc'), paso(-.02, -.34, P[:, 2]) * .85)
        # Franja ondulada dorada-coral iridiscente en el lomo y flanco
        c = mezcla(c, lin('#ff9422'), paso(.10, .01, np.abs(P[:, 2] - .11 + .035 * np.sin(P[:, 1] * 8.5))) * .85)
        c = mezcla(c, lin('#ff7228'), paso(.18, .32, P[:, 2]) * .55)
        # Sutiles destellos claros verticales en los costados
        ray = np.sin(P[:, 1] * 24.0)
        c = mezcla(c, lin('#fff2a6'), paso(.65, .95, ray) * (P[:, 1] > -.2) * (P[:, 1] < .35) * .28)
        return c

    def col_aleta(P):
        return mezcla(np.tile(lin('#ffae24'), (len(P), 1)), lin('#ff6b26'), paso(.18, .42, np.abs(P[:, 2]) + np.maximum(P[:, 1] - .7, 0)))

    fs = [
        elip((0, 0, 0), (.185, .64, .34), color=col_cuerpo, k=.05),
        elip((0, -.38, -.02), (.14, .28, .23), color=col_cuerpo, k=.09),
        curva([(0, .40, 0), (0, .74, 0)], [.16, .075], color=col_cuerpo, k=.07),
        # Cola golondrina ahorquillada elegante
        elip((0, .96, .20), (.024, .28, .11), (36, 0, 0), color=col_aleta, k=.04),
        elip((0, .96, -.20), (.024, .28, .11), (-36, 0, 0), color=col_aleta, k=.04),
        # Aleta dorsal gracil barrida hacia atras
        elip((0, .08, .36), (.024, .38, .13), (-16, 0, 0), color=col_aleta, k=.04),
        elip((0, .24, -.33), (.024, .22, .10), (16, 0, 0), color=col_aleta, k=.04),
        curva([(-.06, -.64, -.06), (0, -.68, -.08), (.06, -.64, -.06)], .012, color='#8c4610', k=.010, resta=True),
    ]
    ojo = ojo_esfera((.13, -.40, .085), .098, iris='#c96d10', pupila='#0e141a')
    L = [
        elip((.22, -.02, -.09), (.18, .11, .022), (0, 32, 26), color=col_aleta, k=.035),
        elip((.13, -.40, .085), (.060, .098, .098), color=ojo, k=.010),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(L[1], .004), tinta(espejo(L[1]), .004)]

    o = esculpir('dorado', fs, vox=.0105, tris=1050, tex=512, rug=.35)
    exportar('dorado')
    guardar('dorado')
    foto('dorado', ((58, 10), (90, 0), (25, 15)), tam=420)
    reportar('dorado', o)


# ==============================================================================
# 6. MANTARRAYA (NEW: ~2.6m wingspan, cephalic fins, spotted back, rigged 'nadar')
# ==============================================================================
def hacer_mantarraya():
    limpiar()
    DORSAL, DORSAL2 = lin('#183454'), lin('#285784')
    HOMBRO, PUNTO = lin('#9ce8f2'), lin('#6ad6eb')
    VIENTRE, BRANQ = lin('#f0f7f6'), lin('#9bb8c2')

    # Puntos luminosos en la espalda (simetricos para lucir organicos y elegantes)
    SPOTS = [
        (.32, -.12), (.56, -.02), (.78, .08), (.46, .22), (.70, .28),
        (.24, .34), (.94, .18), (.40, .44), (.16, .10), (.62, -.18),
    ]

    def col_manta(P):
        ax = np.abs(P[:, 0])
        y, z = P[:, 1], P[:, 2]
        # Separacion dorsal azul marino vs vientre perlado
        arriba = paso(-.025, .025, z)
        dors = mezcla(np.tile(DORSAL, (len(P), 1)), DORSAL2, paso(1.1, .15, ax) * .75)
        # Clasicas marcas en chevron/hombro color aguamarina claro cerca de la cabeza
        ch = np.hypot((ax - .28) * 1.4, (y + .34) * 1.15 - (ax - .28) * .45)
        dors = mezcla(dors, HOMBRO, paso(.19, .11, ch) * .78 * (y < -.08))
        # Puntos celestes brillantes sobre las alas
        for sx, sy in SPOTS:
            d = np.hypot(ax - sx, y - sy)
            dors = mezcla(dors, PUNTO, paso(.062, .032, d) * .85)
        # Borde trasero ligeramente mas oscuro en las puntas
        dors = mezcla(dors, lin('#0f233b'), paso(.95, 1.32, ax) * .55)

        # Vientre perlado con 5 pares de hendiduras branquiales sutiles y puntas suaves grisaceas
        ven = mezcla(np.tile(VIENTRE, (len(P), 1)), lin('#c9dce2'), paso(.92, 1.30, ax) * .55)
        for gy in (-.22, -.14, -.06, .02, .10):
            gd = np.hypot((ax - .18) * .45, (y - gy) * 3.8)
            ven = mezcla(ven, BRANQ, paso(.048, .024, gd) * .85)
        return mezcla(ven, dors, arriba)

    ojo = ojo_esfera((.33, -.52, .03), .055, iris='#2b8da3', pupila='#0a121a')

    # Cuerpo central fusiforme + cola latigo larga + pequena aleta dorsal
    fs = [
        elip((0, -.06, .01), (.38, .58, .155), color=col_manta, k=.12, hueso='cuerpo'),
        elip((0, -.42, .0), (.32, .22, .115), color=col_manta, k=.10, hueso='cuerpo'),
        # Boca ancha amigable frontal
        caja((0, -.64, -.01), (.20, .05, .032), .022, color='#3a5c72', k=.018, resta=True, hueso='cuerpo'),
        # Aleta dorsal pequena en la base de la cola
        elip((0, .56, .085), (.022, .09, .065), (-22, 0, 0), color=col_manta, k=.035, hueso='cola1'),
        # Cola latigo elegante hasta +1.62m
        curva([(0, .42, .0), (0, .82, -.01), (0, 1.12, -.015)], [.09, .038, .024], color=col_manta, k=.06, hueso='cola1'),
        curva([(0, 1.12, -.015), (0, 1.40, -.01), (0, 1.66, .0)], [.024, .015, .008], color=col_manta, k=.04, hueso='cola2'),
    ]

    # Ala izquierda (+X) en forma de diamante barrido hacia atras, segmentada en 3 huesos
    L = [
        # Raiz del ala (ala_in)
        elip((.48, -.04, .01), (.36, .42, .085), (0, 3, -18), color=col_manta, k=.12, hueso='ala_in.L'),
        tubo_e([(.26, -.36, .0), (.62, -.16, .01)], [.11, .09], (1.0, 1.0, .42), color=col_manta, k=.10, hueso='ala_in.L'),
        # Parte media del ala (ala_mid)
        elip((.86, .06, .015), (.34, .28, .055), (0, 4, -22), color=col_manta, k=.11, hueso='ala_mid.L'),
        tubo_e([(.60, -.17, .01), (1.02, .04, .02)], [.09, .065], (1.0, 1.0, .38), color=col_manta, k=.09, hueso='ala_mid.L'),
        # Punta estilizada del ala (ala_out) hasta x = 1.32m (~2.64m wingspan!)
        tubo_e([(1.00, .04, .02), (1.22, .16, .025), (1.33, .26, .02)], [.065, .042, .018], (1.0, 1.0, .36), color=col_manta, k=.07, hueso='ala_out.L'),
        elip((1.12, .14, .02), (.22, .13, .032), (0, 3, -24), color=col_manta, k=.08, hueso='ala_out.L'),
        # Aleta pelvica trasera junto a la base de la cola
        elip((.20, .50, -.01), (.11, .16, .026), (0, 0, -18), color=col_manta, k=.05, hueso='cuerpo'),
        # Aleta cefalica (cuerno frontal curvado caracteristico de la mantarraya!)
        tubo_e([(.24, -.48, .0), (.31, -.68, -.01), (.26, -.84, -.02)], [.065, .052, .025], (.55, 1.0, .85), color=col_manta, k=.045, hueso='cuerpo'),
        # Ojo expresivo en el costado de la aleta cefalica
        elip((.33, -.52, .03), (.042, .055, .052), color=ojo, k=.008, hueso='cuerpo'),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(L[8], .004), tinta(espejo(L[8]), .004)]

    hue = {
        'cuerpo': ((0, .30, 0), (0, -.40, 0), None),
        'cola1': ((0, .42, 0), (0, 1.08, -.01), 'cuerpo'),
        'cola2': ((0, 1.08, -.01), (0, 1.65, 0), 'cola1'),
    }
    for s, x in (('.L', 1), ('.R', -1)):
        hue |= {
            'ala_in' + s: ((x * .25, -.05, .01), (x * .66, .0, .01), 'cuerpo'),
            'ala_mid' + s: ((x * .66, .0, .01), (x * 1.02, .07, .02), 'ala_in' + s),
            'ala_out' + s: ((x * 1.02, .07, .02), (x * 1.33, .25, .02), 'ala_mid' + s),
        }

    o = esculpir('mantarraya', fs, vox=.018, tris=3200, tex=1024, huesos=hue, rug=.38)
    S = lambda u, f=0.0: math.sin((u + f) * 2.0 * math.pi)
    animar('nadar', 60, lambda u: {
        'cuerpo': (S(u, .25) * 4.5, 0, 0, 0, 0, S(u, .5) * .06),
        'ala_in.L': (S(u) * 20, 0, S(u, .25) * 5),
        'ala_in.R': (S(u) * 20, 0, -S(u, .25) * 5),
        'ala_mid.L': (S(u, -.16) * 24, 0, 0),
        'ala_mid.R': (S(u, -.16) * 24, 0, 0),
        'ala_out.L': (S(u, -.32) * 26, 0, 0),
        'ala_out.R': (S(u, -.32) * 26, 0, 0),
        'cola1': (S(u, -.2) * 8, 0, 0),
        'cola2': (S(u, -.4) * 14, 0, 0),
    })
    exportar('mantarraya', anim=True)
    guardar('mantarraya')
    foto('mantarraya', ((35, 28), (180, 22), (90, 8)), zoom=1.05, cuadro=10, tam=520)
    reportar('mantarraya', o, ('nadar',))


# ==============================================================================
# 7. MEDUSA (NEW: ~1.15m tall, translucent-feel cyan/magenta glowing bell + ribbons)
# ==============================================================================
def hacer_medusa():
    limpiar()

    def col_campana(P):
        r = np.hypot(P[:, 0], P[:, 1])
        ang = np.arctan2(P[:, 1], P[:, 0])
        z = P[:, 2]
        # Gradiente bioluminiscente cian-turquesa -> violeta -> magenta vibrante
        c = mezcla(np.tile(lin('#ff45b5'), (len(P), 1)), lin('#9c59ff'), paso(.16, .34, z))
        c = mezcla(c, lin('#34f0ff'), paso(.32, .52, z))
        # 8 venas luminosas radiales sobre la cupula
        venas = np.abs(np.cos(ang * 4.0))
        c = mezcla(c, lin('#ccfaff'), paso(.82, .98, venas) * paso(.15, .45, z) * .55)
        # Borde ondulado brillante neon-cian
        c = mezcla(c, lin('#68ffff'), paso(.22, .12, z) * paso(.24, .35, r) * .85)
        # Puntos bioluminiscentes en la corona
        pts = ruido(P * 1.4 + 2, 16)
        c = mezcla(c, lin('#ffffff'), paso(.76, .88, pts) * paso(.28, .50, z) * .7)
        return c

    def col_brazo(P):
        z = P[:, 2]
        c = mezcla(np.tile(lin('#ff3aa8'), (len(P), 1)), lin('#ff94d6'), paso(-.45, .15, z))
        return mezcla(c, lin('#4cf5ff'), paso(-.35, -.58, z) * .75)

    def col_tentaculo(P):
        z = P[:, 2]
        return mezcla(np.tile(lin('#3af5ff'), (len(P), 1)), lin('#d66bff'), paso(.12, -.55, z))

    fs = [
        # Cupula suave de la campana
        elip((0, 0, .28), (.35, .35, .28), color=col_campana, k=.05),
        # Vaciado inferior para que parezca una campana translucida real
        elip((0, 0, .14), (.27, .27, .20), color='#a04aff', k=.04, resta=True),
        # Nucleo luminoso interior
        elip((0, 0, .24), (.13, .13, .11), color='#ffe4ff', k=.04),
    ]
    # Borde festoneado (10 lobulos alrededor del margen de la campana)
    for i in range(10):
        a = i * 2.0 * math.pi / 10.0
        fs.append(elip((math.cos(a) * .32, math.sin(a) * .32, .155), (.085, .085, .045), color=col_campana, k=.045))

    # 4 brazos orales centrales en cintas onduladas ricas
    for i in range(4):
        a = i * math.pi * .5 + .35
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for j in range(6):
            u = j / 5.0
            rad_off = .08 + .05 * math.sin(u * 4.5 + i)
            twist = a + math.sin(u * 5.0 + i) * .45
            pts.append((math.cos(twist) * rad_off, math.sin(twist) * rad_off, .20 - u * .76))
        fs.append(tubo_e(pts, [.055, .048, .042, .036, .028, .016], (1.0, .55, 1.0), color=col_brazo, k=.03))

    # 6 tentaculos exteriores largos y fluidos
    for i in range(6):
        a = i * 2.0 * math.pi / 6.0 + .2
        pts = []
        for j in range(6):
            u = j / 5.0
            rr = .27 - u * .06 + .045 * math.sin(u * 4.2 + i * 1.4)
            ang = a + .22 * math.sin(u * 3.8 + i)
            pts.append((math.cos(ang) * rr, math.sin(ang) * rr, .15 - u * .74))
        fs.append(curva(pts, [.024, .020, .017, .015, .013, .010], color=col_tentaculo, k=.025))

    o = esculpir('medusa', fs, vox=.012, tris=2800, tex=512, rug=.28, ao=.38)
    exportar('medusa')
    guardar('medusa')
    foto('medusa', ((30, 10), (120, 14), (0, -25)), zoom=1.02, tam=480)
    reportar('medusa', o)


# ==============================================================================
# 8. PULPO (NEW: ~1.3m wide, expressive cute coral octopus, big eyes, curled arms)
# ==============================================================================
def hacer_pulpo():
    limpiar()
    CORAL, CORAL2, MELOC = lin('#ef4638'), lin('#ff7c47'), lin('#ffd5b3')
    MANCHA, VENT = lin('#ffab78'), lin('#fff0dc')

    def col_pulpo(P):
        z = P[:, 2]
        c = mezcla(np.tile(CORAL, (len(P), 1)), CORAL2, paso(.65, .15, z) * .75)
        # Vientre e interior de brazos melocoton claro
        c = mezcla(c, MELOC, paso(.12, -.02, z) * .78)
        # Puntos organicos suaves en la cabeza y parte superior de los tentaculos
        n = ruido(P * 1.2 + 4, 14)
        c = mezcla(c, MANCHA, paso(.66, .78, n) * paso(.14, .34, z) * .80)
        # Anillos suaves en la corona
        n2 = ruido(P * 1.5 - 2, 22)
        c = mezcla(c, lin('#c92a2a'), paso(.70, .82, n2) * paso(.35, .62, z) * .35)
        return c

    ojo = ojo_frontal((.135, -.22, .31), .084, iris='#e89a1c', pupila='#0f1218')

    fs = [
        # Manto/cabeza bulboso inclinado ligeramente hacia atras (+Y) con expresion tierna
        elip((0, .06, .48), (.26, .28, .25), (-18, 0, 0), color=col_pulpo, k=.09),
        elip((0, -.04, .28), (.23, .23, .17), color=col_pulpo, k=.09),
        elip((0, .0, .14), (.25, .25, .11), color=col_pulpo, k=.08),
        # Sonrisa simpatica debajo de los ojos
        curva([(-.08, -.255, .19), (0, -.275, .175), (.08, -.255, .19)], .012, color='#6b1c1c', k=.012, resta=True),
    ]
    # Ojos grandes expresivos + parpados graciosos (izq y der)
    L_ojos = [
        elip((.135, -.22, .31), (.072, .078, .086), (0, 0, -24), color=ojo, k=.010),
        curva([(.07, -.22, .395), (.14, -.24, .392), (.20, -.19, .365)], .025, color=col_pulpo, k=.028),
    ]
    fs += L_ojos + [espejo(f) for f in L_ojos]
    fs += [tinta(L_ojos[0], .005), tinta(espejo(L_ojos[0]), .005)]

    # 8 tentaculos rizados dinamicamente alrededor (los 2 frontales saludando un poco arriba!)
    angulos = [-24, 24, -68, 68, -114, 114, -158, 158]  # grados respecto a -Y (frente)
    for idx, deg in enumerate(angulos):
        a = math.radians(deg)
        sx, sy = math.sin(a), -math.cos(a)
        tx, ty = math.cos(a), math.sin(a)  # tangente lateral para el rizo
        lado = 1 if deg >= 0 else -1
        frente = abs(deg) < 40
        r_ext = .60 if frente else .64
        z_tip = .20 if frente else (.14 if abs(deg) < 90 else .11)
        pts = [
            (sx * .18, sy * .18, .12),
            (sx * .34 + tx * lado * .04, sy * .34 + ty * lado * .04, .03),
            (sx * .50 + tx * lado * .09, sy * .50 + ty * lado * .09, -.01),
            (sx * r_ext + tx * lado * .12, sy * r_ext + ty * lado * .12, .07),
            (sx * (r_ext - .06) + tx * lado * .16, sy * (r_ext - .06) + ty * lado * .16, z_tip),
        ]
        fs.append(curva(pts, [.088, .072, .056, .042, .024], color=col_pulpo, k=.045))
        # Ventosas visibles esculpidas a lo largo del borde interior/inferior del rizo
        for v_p, v_r in ((pts[1], .028), (pts[2], .025), (pts[3], .021)):
            fs.append(elip((v_p[0], v_p[1], v_p[2] - .036), (v_r, v_r, .016), color='#fff0dc', k=.012))

    o = esculpir('pulpo', fs, vox=.0135, tris=3400, tex=1024, rug=.42)
    exportar('pulpo')
    guardar('pulpo')
    foto('pulpo', ((25, 22), (180, 20), (85, 14)), zoom=1.05, tam=520)
    reportar('pulpo', o)


# ==============================================================================
# 9. ESTRELLA (NEW: ~0.72m wide vibrant tropical reef starfish with bumpy dots)
# ==============================================================================
def hacer_estrella():
    limpiar()

    def col_estrella(P):
        r = np.hypot(P[:, 0], P[:, 1])
        # Centro coral-naranja calido hacia puntas magenta-fucsia vibrantes
        c = mezcla(np.tile(lin('#ff5a26'), (len(P), 1)), lin('#ff2d88'), paso(.10, .34, r))
        # Parte inferior crema suave
        c = mezcla(c, lin('#ffdfb0'), paso(.045, .01, P[:, 2]) * .85)
        return c

    fs = [
        elip((0, 0, .075), (.135, .135, .078), color=col_estrella, k=.05),
    ]
    bultos = []
    for i in range(5):
        a = i * 2.0 * math.pi / 5.0 - math.pi * .5
        ca, sa = math.cos(a), math.sin(a)
        # Curvatura organica muy sutil para que no parezca rigida
        curve = .028 * (1 if i % 2 == 0 else -1)
        tx, ty = -sa, ca
        pts = [
            (ca * .06, sa * .06, .068),
            (ca * .16 + tx * curve * .5, sa * .16 + ty * curve * .5, .058),
            (ca * .27 + tx * curve, sa * .27 + ty * curve, .042),
            (ca * .355 + tx * curve * .8, sa * .355 + ty * curve * .8, .028),
        ]
        fs.append(tubo_e(pts, [.082, .062, .040, .018], (1.0, 1.0, .68), color=col_estrella, k=.045))
        # Hilera de tuberculitos/puntitos amarillos brillantes sobre cada brazo
        for j, (u, rad_b, z_b) in enumerate(((.11, .024, .118), (.19, .021, .102), (.26, .018, .084), (.32, .014, .062))):
            px = ca * u + tx * curve * (u / .35)
            py = sa * u + ty * curve * (u / .35)
            b = elip((px, py, z_b), (rad_b, rad_b, rad_b * .75), color='#ffe45e', k=.010)
            bultos.append(b)
    # Corona de 5 puntos en el centro
    bultos.append(elip((0, 0, .148), (.028, .028, .018), color='#fff28c', k=.012))
    fs += bultos + [tinta(b, .003) for b in bultos]

    o = esculpir('estrella', fs, vox=.0085, tris=1100, tex=512, rug=.52)
    exportar('estrella')
    guardar('estrella')
    foto('estrella', ((35, 52), (180, 48), (90, 22)), zoom=1.08, tam=440)
    reportar('estrella', o)


# ==============================================================================
# 10. CABALLITO (NEW: ~0.76m tall charming golden seahorse, crown, curled tail)
# ==============================================================================
def hacer_caballito():
    limpiar()

    def col_caballito(P):
        z, y = P[:, 2], P[:, 1]
        # Dorado luminoso en espalda -> naranja ambar -> crema suave en panza
        c = mezcla(np.tile(lin('#ffa61f'), (len(P), 1)), lin('#ffd847'), paso(.08, -.10, y) * .75)
        c = mezcla(c, lin('#ff771c'), paso(.04, .14, y) * .55)
        # Anillos oseos caracteristicos en cuerpo y cola
        anillo = np.abs(np.sin(z * 48.0 + y * 10.0))
        c = mezcla(c, lin('#cc5814'), paso(.80, .96, anillo) * paso(.22, .16, z) * .55)
        # Puntos suaves dorados en la cabeza
        c = mezcla(c, lin('#fff2a6'), paso(.68, .80, ruido(P * 2.0, 16)) * paso(.15, .32, z) * .55)
        return c

    def col_aleta(P):
        return mezcla(np.tile(lin('#ffe680'), (len(P), 1)), lin('#ff942e'), paso(.08, .20, P[:, 1]) * .6)

    ojo = ojo_esfera((.068, -.068, .255), .044, iris='#2b6d75', pupila='#0d1218')

    # Cuerpo principal en S desde cuello -> panza redondeada -> cola espiral enroscada hacia adelante!
    cuerpo_pts = [
        (0, -.01, .21),
        (0, .04, .13),
        (0, -.02, .03),
        (0, -.03, -.08),
        (0, .03, -.19),
        (0, .02, -.29),
        (0, -.05, -.35),
        (0, -.12, -.32),
        (0, -.10, -.25),
        (0, -.05, -.25),
    ]
    cuerpo_r = [.062, .058, .098, .085, .056, .038, .030, .024, .018, .014]

    fs = [
        tubo_e(cuerpo_pts, cuerpo_r, (.78, 1.0, 1.0), n=7, color=col_caballito, k=.032),
        # Cabeza erguida + hocico tubular trompeta mirando hacia -Y
        elip((0, -.025, .255), (.072, .088, .078), (10, 0, 0), color=col_caballito, k=.032),
        curva([(0, -.08, .235), (0, -.17, .225), (0, -.225, .220)], [.036, .024, .028], color=col_caballito, k=.022),
        # Corona real esculpida en la coronilla (3 puas graciosas)
        curva([(0, -.01, .315), (0, -.02, .375)], [.028, .012], color='#ff841a', k=.018),
        curva([(0, .025, .31), (0, .055, .365)], [.024, .010], color='#ff841a', k=.018),
        curva([(0, -.045, .31), (0, -.065, .358)], [.022, .010], color='#ff841a', k=.018),
        # Aleta dorsal en abanico luminoso en la espalda (+Y)
        elip((0, .125, -.02), (.014, .078, .088), (-10, 0, 0), color=col_aleta, k=.022),
        # Cresta suave de espinas en la nuca
        curva([(0, .055, .22), (0, .088, .14), (0, .075, .06)], [.016, .020, .014], color='#ff841a', k=.016),
    ]
    L = [
        # Ojo brillante y aletita pectoral en la mejilla
        elip((.068, -.068, .255), (.030, .042, .042), color=ojo, k=.006),
        elip((.075, .035, .175), (.038, .026, .014), (0, 22, 32), color=col_aleta, k=.015),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(L[0], .003), tinta(espejo(L[0]), .003)]

    o = esculpir('caballito', fs, vox=.0075, tris=1350, tex=512, rug=.42)
    exportar('caballito')
    guardar('caballito')
    foto('caballito', ((58, 10), (90, 4), (25, 12)), zoom=1.08, tam=440)
    reportar('caballito', o)


# ==============================================================================
# 11. DELFIN (NEW: ~2.4m long sleek friendly bottlenose dolphin, rigged 'nadar')
# ==============================================================================
def hacer_delfin():
    limpiar()
    AZUL, AZUL2 = lin('#3a7ec2'), lin('#6bb5e8')
    VIENTRE, OSC = lin('#f2f8fb'), lin('#265b94')

    def col_delfin(P):
        y, z = P[:, 1], P[:, 2]
        # Capa dorsal azul brillante con curva estilizada hacia el vientre blanco perlado
        linea = -.03 + .06 * np.sin(y * 1.4) + .06 * paso(.3, .95, y)
        c = mezcla(np.tile(VIENTRE, (len(P), 1)), AZUL2, paso(linea - .05, linea + .05, z))
        c = mezcla(c, AZUL, paso(.05, .22, z) * .85)
        # Puntas de aleta dorsal, pectorales y cola ligeramente mas profundas
        c = mezcla(c, OSC, paso(.24, .46, z) * .6)
        c = mezcla(c, OSC, paso(.92, 1.22, y) * .55)
        # Parche suave azul alrededor del ojo
        return c

    ojo = ojo_mamifero((.168, -.74, .038), .054, iris='#2b76a8', pupila='#09131e')

    fs = [
        # Cuerpo aerodinamico elegante (-1.18m nariz a +1.22m puntas de cola = 2.40m)
        elip((0, -.25, .02), (.25, .62, .245), color=col_delfin, k=.12, hueso='cuerpo'),
        # Melon frontal redondeado + pico/hocico amistoso de delfin nariz de botella!
        elip((0, -.72, .05), (.18, .26, .18), (6, 0, 0), color=col_delfin, k=.09, hueso='cabeza'),
        curva([(0, -.84, -.01), (0, -1.04, -.02), (0, -1.18, -.015)], [.115, .068, .042], color=col_delfin, k=.05, hueso='cabeza'),
        # Sonrisa feliz curvada hacia arriba
        curva([(-.12, -.85, -.01), (-.06, -1.04, -.042), (0, -1.16, -.035), (.06, -1.04, -.042), (.12, -.85, -.01)], .012, color='#2b4d6b', k=.012, resta=True, hueso='cabeza'),
        # Aleta dorsal falcada (curva elegante hacia atras)
        tubo_e([(0, -.05, .21), (0, .07, .38), (0, .24, .49)], [.14, .09, .032], (.22, 1.0, 1.0), color=col_delfin, k=.06, hueso='cuerpo'),
        # Pedunculo caudal ahusado (cola1 -> cola2)
        curva([(0, .25, .01), (0, .62, .0)], [.21, .13], color=col_delfin, k=.10, hueso='cola1'),
        curva([(0, .62, .0), (0, .96, -.01)], [.13, .065], color=col_delfin, k=.08, hueso='cola2'),
    ]

    L = [
        # Aletas pectorales barridas hacia atras
        tubo_e([(.20, -.34, -.10), (.38, -.16, -.19), (.48, .04, -.23)], [.105, .078, .032], (1.0, 1.0, .30), color=col_delfin, k=.055, hueso='aleta.L'),
        # Lobulo horizontal izquierdo de la cola (mas amplio con escotadura central elegante)
        tubo_e([(.04, .96, -.01), (.28, 1.10, -.01), (.48, 1.24, -.015)], [.105, .082, .030], (1.0, 1.0, .25), color=col_delfin, k=.055, hueso='fluke'),
        # Ojo expresivo amistoso estilo Pixar
        elip((.168, -.74, .038), (.038, .054, .054), color=ojo, k=.008, hueso='cabeza'),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(L[2], .004), tinta(espejo(L[2]), .004)]

    hue = {
        'cuerpo': ((0, .25, 0), (0, -.55, 0), None),
        'cabeza': ((0, -.55, 0), (0, -1.16, -.01), 'cuerpo'),
        'cola1': ((0, .25, 0), (0, .62, 0), 'cuerpo'),
        'cola2': ((0, .62, 0), (0, .96, -.01), 'cola1'),
        'fluke': ((0, .96, -.01), (0, 1.22, -.01), 'cola2'),
    }
    for s, x in (('.L', 1), ('.R', -1)):
        hue |= {'aleta' + s: ((x * .20, -.34, -.10), (x * .46, .02, -.22), 'cuerpo')}

    o = esculpir('delfin', fs, vox=.0165, tris=2800, tex=512, huesos=hue, rug=.32)
    S = lambda u, f=0.0: math.sin((u + f) * 2.0 * math.pi)
    animar('nadar', 44, lambda u: {
        'cuerpo': (S(u) * 5.0, 0, 0, 0, 0, S(u, .25) * .05),
        'cabeza': (-S(u, .1) * 5.5, 0, 0),
        'cola1': (S(u, -.15) * 14.0, 0, 0),
        'cola2': (S(u, -.30) * 18.0, 0, 0),
        'fluke': (S(u, -.45) * 22.0, 0, 0),
        'aleta.L': (S(u, .2) * 8.0, 0, 0),
        'aleta.R': (S(u, .2) * 8.0, 0, 0),
    })
    exportar('delfin', anim=True)
    guardar('delfin')
    foto('delfin', ((52, 12), (90, 4), (25, 16)), zoom=1.08, cuadro=8, tam=520)
    reportar('delfin', o, ('nadar',))


# ==============================================================================
# 12. BALLENA (NEW: ~9.0m exported gentle humpback/blue whale, pleated belly, rigged 'nadar')
# Sculpted cleanly at 3.0m for smooth SDF/weight blending, then applied scale x3.0 -> 9.0m!
# ==============================================================================
def hacer_ballena():
    limpiar()
    AZUL, AZUL2 = lin('#1a4a82'), lin('#2e72b5')
    MOTA, VIENTRE, PLIEGUE = lin('#6bbbe6'), lin('#e1f3f5'), lin('#8bb3c9')

    def col_ballena(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        # Separacion lomo azul profundo vs vientre plisado claro
        curva_b = -.06 + .05 * np.sin(y * 1.4) + .12 * paso(.25, .95, y)
        dors = mezcla(np.tile(AZUL, (len(P), 1)), AZUL2, paso(.38, -.05, z) * .7)
        # Moteado sutil luminoso de ballena azul/jorobada
        m = ruido(P * 1.6 + 3, 12)
        dors = mezcla(dors, MOTA, paso(.66, .80, m) * .45)
        # Pliegues ventrales caracteristicos en garganta y vientre
        ven = np.tile(VIENTRE, (len(P), 1))
        en_garganta = (y > -1.35) & (y < .22) & (z < curva_b + .03)
        pl = np.abs(np.sin(x * 46.0))
        ven = mezcla(ven, PLIEGUE, paso(.72, .94, pl) * en_garganta * .72)
        c = mezcla(ven, dors, paso(curva_b - .04, curva_b + .05, z))
        # Parte inferior clara de las grandes aletas pectorales
        en_aleta = (np.abs(x) > .48) & (z < -.05)
        c = mezcla(c, VIENTRE, en_aleta * paso(-.06, -.16, z) * .75)
        return c

    def pliegues_sdf(f):
        d0 = f.d
        def d(P):
            en_g = (P[:, 1] > -1.32) & (P[:, 1] < .20) & (P[:, 2] < -.06)
            return d0(P) + .010 * (np.cos(P[:, 0] * 46.0) * .5 + .5) * en_g
        f.d = d
        return f

    ojo = ojo_mamifero((.335, -.86, -.015), .058, iris='#2b76a0', pupila='#09121c')

    fs = [
        # Gran cuerpo redondeado majestuoso (en escala 1/3 -> 3.0m, luego x3 = 9.0m!)
        pliegues_sdf(elip((0, -.32, .01), (.42, .78, .36), color=col_ballena, k=.15, hueso='cuerpo')),
        # Cabeza ancha y gentil con mandibula redondeada
        pliegues_sdf(elip((0, -.92, .01), (.36, .52, .28), color=col_ballena, k=.14, hueso='cabeza')),
        # Sonrisa gentil larga de ballena
        curva([(-.33, -.82, -.02), (-.26, -1.18, -.03), (0, -1.42, -.02), (.26, -1.18, -.03), (.33, -.82, -.02)], .014, color='#143659', k=.016, resta=True, hueso='cabeza'),
        # Cresta / aleta dorsal pequena caracteristica de ballena jorobada
        elip((0, .42, .26), (.045, .17, .10), (-18, 0, 0), color=col_ballena, k=.06, hueso='cola1'),
        # Cola poderosa ahusada
        curva([(0, .28, .02), (0, .74, .0)], [.31, .18], color=col_ballena, k=.12, hueso='cola1'),
        curva([(0, .74, .0), (0, 1.18, -.01)], [.18, .095], color=col_ballena, k=.10, hueso='cola2'),
    ]
    # Tuberculos suaves tipicos de ballena jorobada en el hocico
    for ty in (-1.28, -1.14, -.98):
        fs.append(elip((0, ty, .21), (.035, .035, .022), color=col_ballena, k=.02, hueso='cabeza'))

    L = [
        # Largas y majestuosas aletas pectorales de jorobada
        tubo_e([(.34, -.46, -.12), (.68, -.28, -.20), (.98, -.02, -.24), (1.16, .18, -.22)], [.14, .115, .085, .038], (1.0, 1.0, .28), color=col_ballena, k=.08, hueso='aleta.L'),
        # Tuberculos en el borde anterior de la aleta pectoral
        elip((.64, -.36, -.18), (.038, .038, .022), color='#d8eef2', k=.02, hueso='aleta.L'),
        elip((.86, -.16, -.22), (.034, .034, .020), color='#d8eef2', k=.02, hueso='aleta.L'),
        # Gran cola en abanico horizontal majestuosa con escotadura central elegante
        tubo_e([(.06, 1.18, -.01), (.42, 1.33, -.01), (.78, 1.52, -.015)], [.155, .120, .042], (1.0, 1.0, .23), color=col_ballena, k=.07, hueso='fluke'),
        # Ojo dulce y expresivo cerca de la comisura
        elip((.335, -.86, -.015), (.042, .058, .058), color=ojo, k=.010, hueso='cabeza'),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(L[4], .004), tinta(espejo(L[4]), .004)]

    hue = {
        'cuerpo': ((0, .25, 0), (0, -.65, 0), None),
        'cabeza': ((0, -.65, 0), (0, -1.42, 0), 'cuerpo'),
        'cola1': ((0, .25, 0), (0, .74, 0), 'cuerpo'),
        'cola2': ((0, .74, 0), (0, 1.18, -.01), 'cola1'),
        'fluke': ((0, 1.18, -.01), (0, 1.50, -.01), 'cola2'),
    }
    for s, x in (('.L', 1), ('.R', -1)):
        hue |= {'aleta' + s: ((x * .34, -.46, -.12), (x * 1.12, .15, -.22), 'cuerpo')}

    o = esculpir('ballena', fs, vox=.022, tris=3400, tex=1024, huesos=hue, rug=.40)
    # Escalamos limpiamente x3.0 para obtener ~9.0m exactos de longitud con pesos suaves!
    escalar_rig(o, 3.0)

    S = lambda u, f=0.0: math.sin((u + f) * 2.0 * math.pi)
    animar('nadar', 80, lambda u: {
        'cuerpo': (S(u) * 3.0, 0, 0, 0, 0, S(u, .25) * .12),
        'cabeza': (-S(u, .1) * 3.5, 0, 0),
        'cola1': (S(u, -.16) * 10.0, 0, 0),
        'cola2': (S(u, -.32) * 14.0, 0, 0),
        'fluke': (S(u, -.48) * 18.0, 0, 0),
        'aleta.L': (S(u, .2) * 9.0, 0, 0),
        'aleta.R': (S(u, .2) * 9.0, 0, 0),
    })
    exportar('ballena', anim=True)
    guardar('ballena')
    foto('ballena', ((48, 16), (90, 6), (25, 22)), zoom=1.12, cuadro=12, tam=560)
    reportar('ballena', o, ('nadar',))


# ==============================================================================
# 13. CANGREJO (NEW: ~0.68m wide cute bright red-orange beach/reef crab)
# ==============================================================================
def hacer_cangrejo():
    limpiar()
    ROJO, NAR, CREMA = lin('#e83820'), lin('#ff7236'), lin('#ffe2a8')

    def col_caparazon(P):
        z = P[:, 2]
        c = mezcla(np.tile(ROJO, (len(P), 1)), NAR, paso(.20, .08, z) * .7)
        c = mezcla(c, CREMA, paso(.09, .04, z) * .85)
        # Puntos soleados en la parte superior del caparazon
        n = ruido(P * 2.5 + 3, 18)
        c = mezcla(c, lin('#ffaa4c'), paso(.68, .80, n) * paso(.12, .20, z) * .65)
        return c

    def col_pinza(P):
        # Rojo vivo con puntas de pinza color crema dorado
        return mezcla(np.tile(lin('#f24524'), (len(P), 1)), CREMA, paso(-.24, -.31, P[:, 1]) * .85)

    ojo = ojo_frontal((.078, -.145, .265), .046, iris='#1c343d', pupila='#0a0e14')

    fs = [
        # Caparazon ovalado gordito ligeramente elevado del suelo (patas tocan Z=0)
        elip((0, .02, .13), (.205, .155, .092), (-8, 0, 0), color=col_caparazon, k=.035),
        elip((0, -.04, .11), (.18, .12, .068), color=col_caparazon, k=.04),
        # Sonrisa simpatica en el frente
        curva([(-.06, -.155, .115), (0, -.168, .105), (.06, -.155, .115)], .008, color='#6b160d', k=.008, resta=True),
    ]
    L = [
        # Pedunculo ocular + ojo salton expresivo
        curva([(.065, -.12, .18), (.078, -.142, .245)], [.020, .018], color='#f04c2b', k=.018),
        elip((.078, -.145, .265), (.042, .042, .046), color=ojo, k=.006),
        # Brazo + GRAN PINZA levantada alegremente hacia adelante (-Y)
        curva([(.16, -.08, .12), (.25, -.16, .15), (.23, -.24, .19)], [.034, .036, .042], color='#f04c2b', k=.022),
        # Palma y dedos abiertos en V de la pinza
        elip((.21, -.265, .205), (.068, .072, .054), (10, -14, 24), color=col_pinza, k=.024),
        curva([(.23, -.28, .225), (.18, -.34, .245)], [.036, .016], color=col_pinza, k=.018),
        curva([(.20, -.28, .180), (.15, -.33, .170)], [.030, .014], color=col_pinza, k=.018),
        # Muesca V entre los dedos de la pinza para silueta inconfundible
        caja((.155, -.335, .210), (.04, .045, .018), .008, g=(0, 0, 28), color='#801a10', k=.008, resta=True),
        # 3 patas caminadoras articuladas tocando limpiamente Z = 0
        curva([(.17, -.03, .10), (.28, -.06, .12), (.33, -.08, .015)], [.024, .021, .013], color='#eb4223', k=.020),
        curva([(.18, .04, .10), (.30, .06, .12), (.34, .08, .015)], [.024, .021, .013], color='#eb4223', k=.020),
        curva([(.15, .11, .10), (.25, .17, .11), (.28, .21, .015)], [.022, .019, .012], color='#eb4223', k=.020),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(L[1], .004), tinta(espejo(L[1]), .004)]

    o = esculpir('cangrejo', fs, vox=.008, tris=1400, tex=512, rug=.40)
    exportar('cangrejo')
    guardar('cangrejo')
    foto('cangrejo', ((24, 28), (180, 22), (88, 18)), zoom=1.08, tam=460)
    reportar('cangrejo', o)


# ==============================================================================
# 14. GAVIOTA (NEW: ~1.04m wingspan crisp coastal seagull, rigged 'volar')
# ==============================================================================
def hacer_gaviota():
    limpiar()
    BLANCO = lin('#f8fbfc')
    GRIS, GRIS2 = lin('#8ca6ba'), lin('#6c889e')
    NEGRO = lin('#1a1f28')

    def col_ala(P):
        ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        # Parte superior gris perla costero, inferior blanco nieve
        arriba = paso(.015, .045, z)
        sup = mezcla(np.tile(GRIS, (len(P), 1)), GRIS2, paso(.12, .38, ax) * .45)
        # Puntas de ala negras clasicas con espejito blanco en la punta extrema!
        sup = mezcla(sup, NEGRO, paso(.34, .41, ax))
        espejo_bl = np.hypot(ax - .465, y - .07)
        sup = mezcla(sup, BLANCO, paso(.026, .014, espejo_bl))
        # Borde de salida blanco sutil en el ala
        sup = mezcla(sup, BLANCO, paso(.10, .15, y) * (ax < .35) * .85)
        inf = mezcla(np.tile(BLANCO, (len(P), 1)), NEGRO, paso(.38, .44, ax) * .85)
        return mezcla(inf, sup, arriba)

    def col_pico(P):
        # Pico amarillo brillante con el clasico punto rojo en la mandibula inferior!
        c = np.tile(lin('#ffbe1f'), (len(P), 1))
        punto = np.linalg.norm(P - np.array([0, -.32, .022]), axis=1)
        return mezcla(c, lin('#e63229'), paso(.022, .012, punto))

    ojo = ojo_mamifero((.046, -.205, .066), .028, iris='#2d4a5c', pupila='#080d14')

    fs = [
        # Cuerpo aerodinamico blanco nieve
        elip((0, .0, .01), (.092, .205, .082), (-4, 0, 0), color='#f8fbfc', k=.04, hueso='cuerpo'),
        # Cuello y cabeza redondeada simpatica
        curva([(0, -.12, .03), (0, -.18, .055)], [.062, .056], color='#f8fbfc', k=.035, hueso='cuerpo'),
        elip((0, -.20, .062), (.056, .066, .056), color='#f8fbfc', k=.03, hueso='cuerpo'),
        # Pico ganchudo amarillo con puntito rojo
        curva([(0, -.245, .055), (0, -.320, .046), (0, -.362, .033)], [.025, .016, .009], color=col_pico, k=.010, hueso='cuerpo'),
        # Cola en abanico blanca
        tubo_e([(0, .16, .015), (0, .28, .022), (0, .34, .026)], [.055, .072, .085], (1.35, 1.0, .18), color='#f8fbfc', k=.03, hueso='cola'),
    ]
    L = [
        # Ojo expresivo brillante
        elip((.046, -.205, .066), (.020, .027, .027), color=ojo, k=.005, hueso='cuerpo'),
        # Ala interna esbelta y elegante (forma en M suave de gaviota planeando)
        tubo_e([(.07, -.03, .03), (.18, -.05, .078), (.28, -.035, .098)], [.084, .078, .068], (1.0, 1.0, .18), color=col_ala, k=.035, hueso='ala_in.L'),
        elip((.18, .018, .060), (.115, .082, .016), (0, -10, -8), color=col_ala, k=.035, hueso='ala_in.L'),
        # Ala externa esbelta hasta x = 0.52m -> 1.04m wingspan
        tubo_e([(.27, -.035, .098), (.40, .025, .072), (.52, .105, .042)], [.068, .052, .022], (1.0, 1.0, .16), color=col_ala, k=.032, hueso='ala_out.L'),
        elip((.39, .048, .068), (.128, .056, .014), (0, 10, -22), color=col_ala, k=.032, hueso='ala_out.L'),
        # Patitas naranjas recogidas bajo la cola al volar
        curva([(.035, .08, -.055), (.038, .17, -.055)], [.012, .016], color='#ff8426', k=.012, hueso='cuerpo'),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(L[0], .003), tinta(espejo(L[0]), .003), tinta(fs[3], .004)]

    hue = {
        'cuerpo': ((0, .15, .01), (0, -.20, .05), None),
        'cola': ((0, .16, .015), (0, .34, .025), 'cuerpo'),
    }
    for s, x in (('.L', 1), ('.R', -1)):
        hue |= {
            'ala_in' + s: ((x * .07, -.02, .03), (x * .27, -.04, .11), 'cuerpo'),
            'ala_out' + s: ((x * .27, -.04, .11), (x * .52, .10, .045), 'ala_in' + s),
        }

    o = esculpir('gaviota', fs, vox=.0085, tris=1400, tex=512, huesos=hue, rug=.44)
    S = lambda u, f=0.0: math.sin((u + f) * 2.0 * math.pi)
    animar('volar', 48, lambda u: {
        'cuerpo': (S(u, .25) * 3.5, 0, 0, 0, 0, -S(u) * .025),
        'ala_in.L': (S(u) * 22, 0, S(u, .25) * 5),
        'ala_in.R': (S(u) * 22, 0, -S(u, .25) * 5),
        'ala_out.L': (S(u, -.18) * 22, 0, 0),
        'ala_out.R': (S(u, -.18) * 22, 0, 0),
        'cola': (S(u, .3) * 6, 0, 0),
    })
    exportar('gaviota', anim=True)
    guardar('gaviota')
    foto('gaviota', ((38, 22), (180, 18), (90, 8)), zoom=1.06, cuadro=0, tam=480)
    reportar('gaviota', o, ('volar',))


MODELOS = {
    'buzo': hacer_buzo,
    'tortuga': hacer_tortuga,
    'payaso': hacer_payaso,
    'cirujano': hacer_cirujano,
    'dorado': hacer_dorado,
    'mantarraya': hacer_mantarraya,
    'medusa': hacer_medusa,
    'pulpo': hacer_pulpo,
    'estrella': hacer_estrella,
    'caballito': hacer_caballito,
    'delfin': hacer_delfin,
    'ballena': hacer_ballena,
    'cangrejo': hacer_cangrejo,
    'gaviota': hacer_gaviota,
}

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
    lista = list(MODELOS.keys()) if 'all' in args else args
    for nom in lista:
        if nom not in MODELOS:
            print(f'Modelo desconocido: {nom}', file=sys.stderr)
            sys.exit(1)
        MODELOS[nom]()
