"""5 herramientas modernas de buceo en 3D (v3) para Marea Limpia.
Empunadura centrada en (0, 0, 0). Extremo de accion hacia +Z en Blender (+Y en Godot),
listo para acoplarse directo a BoneAttachment3D("mano.R") con position=(0, 0.065, 0), rotation=(0, 0, 0).

Uso:
  blender -b --factory-startup -P blender/herramientas_v3.py -- all
  blender -b --factory-startup -P blender/herramientas_v3.py -- tool_cuchillo ...
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *


def tubo_e(pts, rad, escala=(1.0, 1.0, 1.0), n=6, **o):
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


def reportar_tool(nom, obj):
    tris = len(obj.data.loop_triangles) or sum(len(p.vertices) - 2 for p in obj.data.polygons)
    P = np.array([obj.matrix_world @ Vector(v.co) for v in obj.data.vertices], np.float32)
    sz = P.max(0) - P.min(0)
    mn, mx = P.min(0), P.max(0)
    print(
        f"[METRIC] {nom}: tris={tris} "
        f"godot_size=({sz[0]:.2f}W, {sz[2]:.2f}H_alongY, {sz[1]:.2f}D)m "
        f"godot_y=[{mn[2]:.2f},{mx[2]:.2f}]",
        flush=True,
    )


NEGRO, GRIS, AZUL, CIAN = '#181e27', '#2e3846', '#1486e8', '#34e4ff'
ACERO, ACERO2, AMAR = '#cbd7e3', '#8c9dad', '#ffb81c'


# ==============================================================================
# 1. tool_cuchillo (~0.34m, ~750 tris)
# ==============================================================================
def hacer_cuchillo():
    limpiar()

    def col_mango(P):
        c = np.tile(lin(NEGRO), (len(P), 1))
        anillos = np.abs(np.sin(P[:, 2] * 95.0))
        c = mezcla(c, lin(AZUL), paso(.72, .92, anillos) * (P[:, 2] > -.055) * (P[:, 2] < .048) * .85)
        return c

    def col_hoja(P):
        # Titanio pulido con bisel brillante en el filo (-Y) y lomo mas oscuro (+Y)
        c = mezcla(np.tile(lin(ACERO), (len(P), 1)), lin(ACERO2), paso(-.008, .022, P[:, 1]) * .7)
        c = mezcla(c, lin('#f0f7ff'), paso(-.012, -.026, P[:, 1]) * .85)
        # Surco tactico azul cerca de la guarda
        c = mezcla(c, lin(AZUL), paso(.006, .002, np.abs(P[:, 1] - .004)) * (P[:, 2] > .085) * (P[:, 2] < .175) * .65)
        return c

    fs = [
        # Mango ergonomico centrado en Z=0
        caja((0, 0, -.005), (.017, .023, .068), .014, color=col_mango, k=.008),
        # Pomo metalico con anilla de seguridad
        cil((0, 0, -.074), .016, .012, .006, color=ACERO2, k=.006),
        toro((0, 0, -.088), .014, .0045, g=(0, 90, 0), color=AZUL, k=.004),
        # Guarda protectora tactica negro/azul
        caja((0, -.005, .065), (.018, .042, .010), .007, color=AZUL, k=.006),
        # Hoja tactica de titanio (~0.19m desde guarda hasta punta en Z=+0.255)
        tubo_e([(0, .0, .072), (0, -.002, .155), (0, .004, .220), (0, .012, .258)], [.025, .027, .021, .005], (.26, 1.0, 1.0), color=col_hoja, k=.008),
        # Muesca corta-redes (line cutter) en el lomo trasero de la hoja
        cil((0, .022, .120), .010, .018, .003, g=(0, 90, 0), color=GRIS, k=.004, resta=True),
        # Aserrado sutil en el borde trasero
        cil((0, .025, .155), .006, .018, .002, g=(0, 90, 0), color=GRIS, k=.003, resta=True),
        cil((0, .025, .175), .006, .018, .002, g=(0, 90, 0), color=GRIS, k=.003, resta=True),
    ]
    fs += [tinta(fs[3], .003)]
    o = esculpir('tool_cuchillo', fs, vox=.0045, tris=780, tex=512, rug=.30)
    exportar('tool_cuchillo')
    guardar('tool_cuchillo')
    foto('tool_cuchillo', ((62, 14), (115, 16)), zoom=1.05, tam=420)
    reportar_tool('tool_cuchillo', o)


# ==============================================================================
# 2. tool_pinzas (~0.52m, ~1100 tris)
# ==============================================================================
def hacer_pinzas():
    limpiar()

    def col_cuerpo(P):
        c = np.tile(lin(NEGRO), (len(P), 1))
        c = mezcla(c, lin(AZUL), paso(.014, .004, np.abs(P[:, 0])) * (P[:, 2] > .08) * (P[:, 2] < .26) * .9)
        c = mezcla(c, lin(CIAN), paso(.006, .002, np.abs(P[:, 2] - .21)) * .9)
        return c

    def col_garra(P):
        # Mandibulas hidraulicas amarillo industrial con dientes internos de acero oscuro
        c = mezcla(np.tile(lin(AMAR), (len(P), 1)), lin('#ff8c1a'), paso(.30, .43, P[:, 2]) * .4)
        return mezcla(c, lin(GRIS), paso(.026, .014, np.abs(P[:, 0])) * (P[:, 2] > .33) * .85)

    fs = [
        # Empunadura ergonomica centrada en (0, 0, 0) + protector de gatillo
        cil((0, 0, -.005), .022, .072, .012, color=NEGRO, k=.008),
        toro((0, -.026, .012), .024, .006, g=(0, 90, 0), color=AZUL, k=.006),
        # Chasis hidraulico reforzado negro y cobalto
        caja((0, 0, .155), (.042, .036, .105), .016, color=col_cuerpo, k=.010),
        # Pistones metalicos laterales
        cil((.036, 0, .235), .013, .062, .005, color=ACERO, k=.006),
        cil((-.036, 0, .235), .013, .062, .005, color=ACERO, k=.006),
        # Articulacion central de las pinzas
        cil((0, 0, .275), .044, .024, .010, g=(90, 0, 0), color=GRIS, k=.008),
        cil((0, 0, .275), .018, .030, .006, g=(90, 0, 0), color=CIAN, k=.005),
    ]
    # Dos potentes mandibulas hidraulicas abiertas en pinza (izq y der)
    L = [
        tubo_e([(.024, 0, .285), (.082, 0, .350), (.072, 0, .410), (.030, 0, .445)], [.024, .022, .018, .012], (1.0, .65, 1.0), color=col_garra, k=.009),
        # Dientes internos de agarre
        caja((.046, 0, .378), (.014, .012, .009), .003, color=GRIS, k=.004),
        caja((.040, 0, .410), (.014, .012, .009), .003, color=GRIS, k=.004),
    ]
    fs += L + [espejo(f) for f in L]
    fs += [tinta(fs[6], .003)]

    o = esculpir('tool_pinzas', fs, vox=.006, tris=1100, tex=512, rug=.34)
    exportar('tool_pinzas')
    guardar('tool_pinzas')
    foto('tool_pinzas', ((38, 18), (90, 12)), zoom=1.08, tam=440)
    reportar_tool('tool_pinzas', o)


# ==============================================================================
# 3. tool_sonar (~0.30m, ~850 tris)
# ==============================================================================
def hacer_sonar():
    limpiar()

    def col_plato(P):
        r = np.hypot(P[:, 0], P[:, 1])
        z = P[:, 2]
        frente = paso(.145, .170, z)
        # Cara delantera: anillos acusticos cian luminosos sobre fondo azul oscuro
        anillos = np.abs(np.sin(r * 78.0))
        cara = mezcla(np.tile(lin('#0d2638'), (len(P), 1)), lin(CIAN), paso(.52, .85, anillos) * .92)
        cara = mezcla(cara, lin('#d8ffff'), paso(.030, .010, r))
        # Carcasa trasera negro mate con franja azul cobalto
        atras = mezcla(np.tile(lin(NEGRO), (len(P), 1)), lin(AZUL), paso(.072, .088, r) * .85)
        return mezcla(atras, cara, frente)

    fs = [
        # Empunadura tactica centrada en (0, 0, 0)
        cil((0, 0, -.005), .021, .068, .011, color=NEGRO, k=.008),
        toro((0, 0, .048), .023, .006, color=AZUL, k=.005),
        # Modulo emisor compacto con pantalla LED superior
        caja((0, 0, .098), (.034, .036, .042), .014, color=NEGRO, k=.008),
        caja((0, -.035, .100), (.020, .006, .022), .004, color=CIAN, k=.004),
        # Plato parabolico transductor orientado hacia +Z (adelante en Godot +Y)
        elip((0, 0, .160), (.092, .092, .038), color=col_plato, k=.008),
        elip((0, 0, .198), (.076, .076, .032), color=CIAN, k=.006, resta=True),
        toro((0, 0, .176), .088, .011, color=AZUL, k=.006),
        # Nucleo emisor acustico central luminoso
        curva([(0, 0, .155), (0, 0, .225)], [.020, .012], color=CIAN, k=.006),
        elip((0, 0, .230), (.016, .016, .016), color='#e8ffff', k=.005),
    ]
    fs += [tinta(fs[3], .003), tinta(fs[8], .003)]

    o = esculpir('tool_sonar', fs, vox=.0045, tris=850, tex=512, rug=.30)
    exportar('tool_sonar')
    guardar('tool_sonar')
    foto('tool_sonar', ((42, 26), (130, 18)), zoom=1.08, tam=420)
    reportar_tool('tool_sonar', o)


# ==============================================================================
# 4. tool_linterna (~0.28m, ~800 tris)
# ==============================================================================
def hacer_linterna():
    limpiar()

    def col_cuerpo(P):
        z = P[:, 2]
        c = np.tile(lin(NEGRO), (len(P), 1))
        # Aletas de refrigeracion y anillo anodizado azul electrico
        c = mezcla(c, lin(AZUL), paso(.009, .003, np.abs(z - .085)) * .95)
        c = mezcla(c, lin(GRIS), paso(.006, .002, np.abs(np.sin(z * 110.0))) * (z > -.055) * (z < .055) * .6)
        return c

    def col_lente(P):
        r = np.hypot(P[:, 0], P[:, 1])
        c = mezcla(np.tile(lin('#f5ffff'), (len(P), 1)), lin('#6ef5ff'), paso(.015, .042, r) * .85)
        return c

    fs = [
        # Barril anodizado centrado en (0, 0, 0)
        cil((0, 0, .005), .023, .088, .010, color=col_cuerpo, k=.008),
        # Tapa trasera con anilla
        cil((0, 0, -.080), .021, .012, .006, color=AZUL, k=.005),
        # Interruptor tactil iluminado en el costado
        caja((0, -.024, .062), (.010, .008, .014), .004, color=CIAN, k=.004),
        # Cabezal LED plano y tactico con aletas de refrigeracion y lente frontal super luminoso!
        cil((0, 0, .148), .045, .048, .008, color=NEGRO, k=.008),
        curva([(0, 0, .078), (0, 0, .112)], [.023, .038], color=NEGRO, k=.008),
        toro((0, 0, .122), .045, .006, color=AZUL, k=.004),
        toro((0, 0, .146), .047, .006, color=GRIS, k=.004),
        toro((0, 0, .172), .047, .007, color=AZUL, k=.004),
        # Bisel abierto plano en Z = 0.196 + reflector hundido + lente LED brillante
        cil((0, 0, .204), .037, .018, .003, color=CIAN, k=.003, resta=True),
        cil((0, 0, .184), .037, .007, .003, color=col_lente, k=.003),
    ]
    fs += [tinta(fs[2], .003), tinta(fs[9], .004)]

    o = esculpir('tool_linterna', fs, vox=.0042, tris=800, tex=512, rug=.28)
    exportar('tool_linterna')
    guardar('tool_linterna')
    foto('tool_linterna', ((45, 34), (125, 22)), zoom=1.08, tam=420)
    reportar_tool('tool_linterna', o)


# ==============================================================================
# 5. tool_aspiradora (~0.62m, ~1200 tris)
# ==============================================================================
def hacer_aspiradora():
    limpiar()

    def col_pod(P):
        z = P[:, 2]
        c = np.tile(lin(NEGRO), (len(P), 1))
        c = mezcla(c, lin(AZUL), paso(.018, .005, np.abs(np.abs(P[:, 0]) - .038)) * (z > .02) * (z < .18) * .9)
        c = mezcla(c, lin(CIAN), paso(.008, .002, np.abs(z - .14)) * .85)
        return c

    def col_boquilla(P):
        z = P[:, 2]
        c = mezcla(np.tile(lin(AZUL), (len(P), 1)), lin(CIAN), paso(.40, .52, z) * .9)
        # Borde interior luminoso de succion
        return mezcla(c, lin('#d6ffff'), paso(.49, .53, z) * .75)

    fs = [
        # Mango ergonomico centrado en (0, 0, 0)
        cil((0, 0, -.008), .022, .076, .012, color=NEGRO, k=.008),
        # Cuerpo de turbina hidro-compacta con toberas laterales
        elip((0, -.005, .115), (.054, .052, .092), color=col_pod, k=.012),
        toro((0, -.005, .100), .054, .009, color=CIAN, k=.005),
        # Tubo de succion aerodinamico
        cil((0, -.005, .285), .028, .125, .008, color=ACERO2, k=.010),
        toro((0, -.005, .240), .031, .006, color=AZUL, k=.004),
        toro((0, -.005, .335), .031, .006, color=AZUL, k=.004),
        # Boquilla ancha acampanada tipo skimmer marino con boca frontal plana y hueca!
        tubo_e([(0, -.005, .360), (0, -.005, .435), (0, -.005, .498)], [.034, .076, .112], (1.0, .42, 1.0), color=col_boquilla, k=.010),
        # Corte limpio superior plano en Z = 0.502 para eliminar la cupula redondeada del tubo
        caja((0, -.005, .585), (.16, .09, .083), .004, color=CIAN, k=.004, resta=True),
        # Boca interior hueca profunda de succion en el extremo frontal
        caja((0, -.005, .498), (.092, .026, .034), .010, color='#071d2c', k=.005, resta=True),
        # Labio protector cian luminoso rodeando la boca abierta del skimmer
        toro((0, -.005, .500), .104, .011, e=(1.0, .42, 1.0), color=CIAN, k=.005),
    ]
    fs += [tinta(fs[2], .003), tinta(fs[9], .004)]

    o = esculpir('tool_aspiradora', fs, vox=.0060, tris=1200, tex=512, rug=.30)
    exportar('tool_aspiradora')
    guardar('tool_aspiradora')
    foto('tool_aspiradora', ((40, 32), (120, 26)), zoom=1.08, tam=440)
    reportar_tool('tool_aspiradora', o)


TOOLS = {
    'tool_cuchillo': hacer_cuchillo,
    'tool_pinzas': hacer_pinzas,
    'tool_sonar': hacer_sonar,
    'tool_linterna': hacer_linterna,
    'tool_aspiradora': hacer_aspiradora,
}

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
    lista = list(TOOLS.keys()) if 'all' in args else args
    for nom in lista:
        if nom not in TOOLS:
            print(f'Herramienta desconocida: {nom}', file=sys.stderr)
            sys.exit(1)
        TOOLS[nom]()
