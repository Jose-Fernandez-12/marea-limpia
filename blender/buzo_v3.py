"""Buzos modernos atleticos v3 (Hombre y Mujer) para Marea Limpia.
Traje de neopreno negro mate (#151a22) con paneles azul cobalto (#1486e8) y acentos cian (#28d2ff),
tanque de buceo realista de aluminio con bota negra, valvula DIN/K, 1ra etapa, dos mangueras (regulador + SPG),
chaleco BCD con hebillas/bolsillos/D-rings, mascara frameless, aletas split-blade,
esqueleto articulado exacto y 9 animaciones NLA realistas (incluyendo 5 animaciones de herramientas!).

Frente = -Y en Blender (+Z en Godot). Pies apoyados en Z = 0.0 (Y = 0.0 en Godot).
Lado izquierdo = +X (.L), lado derecho = -X (.R, mano.R sujeta herramientas).

Uso:
  blender -b --factory-startup -P blender/buzo_v3.py -- all
  blender -b --factory-startup -P blender/buzo_v3.py -- hombre mujer
  blender -b --factory-startup -P blender/buzo_v3.py -- --sheet <ruta_salida.png>
"""
import sys, os, math, shutil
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


def fijar_pesos_rigidos(obj, mujer=False, z_cab=1.67, w_hom=0.23, z_hom=1.44):
    """Limpia y refina los pesos de piel:
    1) Tanque SCUBA + valvula 100% rigidos en 'pecho' (cero deformacion elastica).
    2) Coleta femenina suave cabeza -> coleta sin pegarse al tanque.
    3) Brazos separados limpiamente del torso/bolsillos para cero estiramientos al levantar herramientas.
    4) Tobillo/aleta suave sin pellizcos en el talon."""
    vgs = {g.name: g for g in obj.vertex_groups}
    all_names = list(vgs.keys())
    brazo_l = {'hombro.L', 'antebrazo.L', 'mano.L'}
    brazo_r = {'hombro.R', 'antebrazo.R', 'mano.R'}
    torso_set = {'pelvis', 'pecho', 'cabeza'}

    def set_w(vi, mapa):
        tot = sum(mapa.values())
        if tot <= 1e-6:
            return
        for gn in all_names:
            vgs[gn].remove([vi])
        for gn, val in mapa.items():
            if val / tot > 0.005 and gn in vgs:
                vgs[gn].add([vi], val / tot, 'REPLACE')

    for v in obj.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        # 1) Tanque SCUBA + bota + valvula + 1ra etapa 100% rigidos en 'pecho'
        if y > 0.145 and 0.78 < z < (1.59 if not mujer else 1.54) and abs(x) < 0.150:
            set_w(v.index, {'pecho': 1.0})
            continue
        # 2) Coleta femenina limpia cabeza -> coleta
        if mujer and 'coleta' in vgs and y > 0.095 and z > (z_cab - 0.10):
            t = max(0.0, min(1.0, (y - 0.105) / 0.085))
            set_w(v.index, {'cabeza': 1.0 - t, 'coleta': t})
            continue
        # Leer pesos actuales del vertice
        cur = {}
        for g in v.groups:
            cur[obj.vertex_groups[g.group].name] = g.weight
        # 3) Aislamiento limpio brazo inferior vs torso/mangueras/bolsillos (hombro conserva mezcla suave!):
        # Vertices claramente en el brazo debajo de la axila (cero jalon desde bolsillos de cintura/SPG)
        if abs(x) > (w_hom + 0.030) and z > 0.62 and z < (z_hom - 0.11):
            keep = brazo_l if x > 0 else brazo_r
            sub = {k: val for k, val in cur.items() if k in keep}
            if sub:
                set_w(v.index, sub)
        # Vertices claramente dentro del torso/mangueras/bolsillos (no deben ser jalados por el brazo!)
        elif abs(x) < (w_hom - 0.024) and z > 0.72 and z < (z_hom + 0.14):
            sub = {k: val for k, val in cur.items() if k in torso_set}
            if sub:
                set_w(v.index, sub)


def construir_buzo(genero='hombre'):
    limpiar()
    mujer = (genero == 'mujer')
    nom = 'buzo_mujer' if mujer else 'buzo_hombre'

    # Paleta moderna: neopreno negro mate, azul cobalto electrico, acentos cian y aluminio cepillado
    NEO = '#151a22'       # Neopreno negro mate profundo
    NEO2 = '#1e2632'      # Neopreno gris carbon (BCD / refuerzos)
    PAD = '#2c3645'       # Rodilleras / coderas texturizadas
    AZUL = '#1486e8'      # Paneles ergonomicos azul cobalto electrico
    CIAN = '#28d2ff'      # Costuras / ribetes brillantes cian
    TANQ = '#b8c6d4'      # Cilindro SCUBA aluminio acero-azul
    TANQ2 = '#8fa3b8'     # Sombra metalica / hombro del cilindro
    METAL = '#d8e3ec'     # Valvula DIN/K, hebillas y D-rings
    LATON = '#d6b663'     # Rosca/detalle de valvula realista
    PIEL = '#e4a980' if not mujer else '#ebb38c'
    PELO = '#1c1816' if not mujer else '#281a14'

    # Escalado vertical sutil: hombre ~1.82m, mujer ~1.76m (pies exactos en Z = 0.00!)
    sZ = 0.968 if mujer else 1.0
    Z = lambda val: val * sZ

    z_tob = Z(0.095)
    z_rod = Z(0.505)
    z_cad = Z(0.935)
    z_cin = Z(1.055)
    z_pec = Z(1.310)
    z_hom = Z(1.445)
    z_cue = Z(1.505)
    z_cab = Z(1.665)
    z_ojo = Z(1.678)
    z_boc = Z(1.588)

    # Anchos atleticos diferenciados Hombre vs Mujer
    w_hom = 0.195 if mujer else 0.238
    w_pec = 0.172 if mujer else 0.210
    w_cin = 0.128 if mujer else 0.164
    w_cad = 0.178 if mujer else 0.172
    x_mus = 0.108 if mujer else 0.106
    x_rod = 0.096 if mujer else 0.102
    x_tob = 0.094 if mujer else 0.100
    r_bra = 0.046 if mujer else 0.058
    r_ant = 0.038 if mujer else 0.046

    # Posiciones de cadena de brazo en A-pose abierto (~28°) para piel limpia sin pinchazos en axila!
    p_hom = (w_hom, 0.005, z_hom)
    p_cod = (w_hom + (0.125 if mujer else 0.138), 0.012, Z(1.185))
    p_mun = (w_hom + (0.205 if mujer else 0.222), -0.038, Z(0.955))
    p_man = (w_hom + (0.232 if mujer else 0.252), -0.075, Z(0.842))

    # ---------- Funciones de color procedurales nitidas ----------
    def col_traje(P):
        ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        c = np.tile(lin(NEO), (len(P), 1))
        # Paneles ergonomicos azul cobalto en hombros y pecho superior (en V atletica)
        v_pecho = paso(Z(1.24), Z(1.31), z) * paso(Z(1.51), Z(1.45), z) * paso(0.04, 0.10, ax + (z - Z(1.30)) * 0.65)
        c = mezcla(c, lin(AZUL), v_pecho * 0.95)
        # Costura brillante cian bordeando el panel azul del pecho
        borde_v = paso(0.012, 0.004, np.abs((ax + (z - Z(1.30)) * 0.65) - 0.095)) * (z > Z(1.23)) * (z < Z(1.48))
        c = mezcla(c, lin(CIAN), borde_v * 0.95)
        # Paneles laterales azul cobalto en costados del torso (realza silueta atletica!)
        costado = paso(w_cin - 0.035, w_cin - 0.010, ax) * (z > Z(1.03)) * (z < Z(1.34)) * (np.abs(y) < 0.075)
        c = mezcla(c, lin(AZUL), costado * 0.95)
        # Paneles ergonomicos azul cobalto en la cara externa de los muslos
        mus_ext = paso(x_mus + 0.032, x_mus + 0.056, ax) * (z > Z(0.56)) * (z < Z(0.92)) * (np.abs(y) < 0.058)
        c = mezcla(c, lin(AZUL), mus_ext * 0.95)
        # Linea cian vertical fina en muslos y pantorrillas
        lin_pierna = paso(0.010, 0.003, np.abs(y + 0.015)) * (ax > x_rod + 0.032) * (z > Z(0.16)) * (z < Z(0.90))
        c = mezcla(c, lin(CIAN), lin_pierna * 0.85)
        # Cierre metalico frontal central
        cierre = paso(0.008, 0.002, ax) * (y < -0.05) * (z > Z(1.02)) * (z < Z(1.48))
        c = mezcla(c, lin(METAL), cierre * 0.75)
        # Rodilleras grises texturizadas
        rod = np.hypot((ax - x_rod) * 1.1, (z - z_rod) * 1.15)
        c = mezcla(c, lin(PAD), paso(0.062, 0.048, rod) * (y < 0.0))
        c = mezcla(c, lin(CIAN), paso(0.008, 0.002, np.abs(rod - 0.056)) * (y < -0.02) * 0.7)
        return c

    def col_brazo(P):
        ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        c = np.tile(lin(NEO), (len(P), 1))
        # Panel azul cobalto externo a lo largo del hombro y brazo
        linea_bra = w_hom + np.maximum(0.0, Z(1.445) - z) * 0.44
        ext = paso(0.008, 0.032, ax - linea_bra)
        c = mezcla(c, lin(AZUL), ext * (z > Z(0.96)) * (z < Z(1.46)) * 0.92)
        # Ribete cian en muneca
        c = mezcla(c, lin(CIAN), paso(0.012, 0.004, np.abs(z - (p_mun[2] + 0.025))) * 0.92)
        # Codera gris texturizada
        cod = np.hypot(ax - p_cod[0], z - p_cod[2])
        c = mezcla(c, lin(PAD), paso(0.048, 0.035, cod) * (y > 0.01))
        return c

    def col_aleta(P):
        ax, y = np.abs(P[:, 0]), P[:, 1]
        c = np.tile(lin(NEO), (len(P), 1))
        # Rieles laterales electric-blue y centro cian de aleta moderna split-blade
        rel_x = np.abs(ax - x_tob - 0.014)
        c = mezcla(c, lin(AZUL), paso(0.042, 0.056, rel_x) * (y < -0.14) * 0.95)
        c = mezcla(c, lin(CIAN), paso(0.010, 0.004, np.abs(rel_x - 0.046)) * (y < -0.18) * 0.90)
        c = mezcla(c, lin(AZUL), paso(-0.43, -0.49, y) * 0.75)
        return c

    def col_tanque(P):
        z = P[:, 2]
        # Cilindro aluminio cepillado azulado-acero con sombra metalica sutil y cuello gris oscuro
        brushed = 0.5 + 0.5 * np.sin(z * 140.0)
        c = mezcla(np.tile(lin(TANQ), (len(P), 1)), lin('#d8e6f2'), brushed * 0.18)
        c = mezcla(c, lin(TANQ2), paso(Z(1.37), Z(1.45), z) * 0.75)
        # Etiqueta tecnica azul/cian limpia en el costado superior del tanque
        c = mezcla(c, lin(AZUL), paso(0.016, 0.008, np.abs(z - Z(1.34))) * 0.92)
        c = mezcla(c, lin(CIAN), paso(0.005, 0.002, np.abs(z - Z(1.32))) * 0.90)
        return c

    def col_visor(P):
        ax, z = np.abs(P[:, 0]), P[:, 2]
        # Cristal azul-cristal moderno con reflejo sutil y ojos humanos expresivos nitidos!
        c = mezcla(np.tile(lin('#4cc8e0'), (len(P), 1)), lin('#c8f7ff'), paso(z_ojo - 0.042, z_ojo + 0.042, z) * 0.85)
        # Piel sutil detras del cristal alrededor de los ojos
        c = c * 0.64 + lin(PIEL) * 0.36
        # Ojos humanos estilizados (expresivos y legibles en camara 3ra persona!)
        ex = 0.040
        ey = z_ojo
        # Esclerotica almendrada
        escl = np.hypot((ax - ex) * 0.90, (z - ey) * 1.32)
        c = mezcla(c, lin('#ffffff'), paso(0.028, 0.022, escl))
        # Iris natural (azul-oceano en hombre, esmeralda-aguamarina en mujer)
        iris_col = '#247a78' if mujer else '#22629c'
        ir = np.hypot(ax - ex, z - ey)
        c = mezcla(c, lin(iris_col), paso(0.0185, 0.0145, ir))
        c = mezcla(c, lin('#0c1016'), paso(0.0105, 0.0080, ir))
        # Brillo cristalino
        b1 = np.hypot(P[:, 0] - np.sign(P[:, 0]) * ex - 0.0065, z - (ey + 0.0065))
        c = mezcla(c, lin('#ffffff'), paso(0.0065, 0.0038, b1))
        # Linea de pestanas superiores (mas definida y elegante en mujer)
        pest_gros = 0.0052 if mujer else 0.0035
        pest = np.hypot((ax - ex) * 0.65, z - (ey + 0.016) + (ax - ex) ** 2 * 5.5)
        c = mezcla(c, lin('#181312'), paso(pest_gros, pest_gros * 0.5, pest) * 0.92)
        # Cejas expresivas
        ceja_y = ey + (0.030 if mujer else 0.028)
        ceja = np.hypot((ax - ex) * 0.42, z - ceja_y + (ax - ex) ** 2 * 4.0)
        c = mezcla(c, lin(PELO), paso(0.0060, 0.0030, ceja) * 0.90)
        # Brillo diagonal moderno del cristal del visor
        ref1 = np.abs(P[:, 0] * 0.9 + (z - z_ojo) - 0.032)
        ref2 = np.abs(P[:, 0] * 0.9 + (z - z_ojo) + 0.022)
        c = mezcla(c, lin('#e8ffff'), paso(0.010, 0.004, ref1) * 0.52)
        c = mezcla(c, lin('#ffffff'), paso(0.005, 0.002, ref2) * 0.30)
        return c

    def col_spg(P):
        # Manometro SPG en la cadera izquierda con esfera blanca/cian luminosa
        d = np.hypot(P[:, 0] - 0.175, P[:, 2] - Z(1.06))
        c = np.tile(lin(NEO2), (len(P), 1))
        return mezcla(c, lin('#e6fbff'), paso(0.024, 0.017, d) * (P[:, 1] < -0.11))

    pel = dict(hueso='pelvis')
    pec = dict(hueso='pecho')
    cab = dict(hueso='cabeza')

    # ---------- Geometria del cuerpo ----------
    fs = [
        # Pelvis y cintura atletica
        elip((0, 0.0, Z(0.955)), (w_cad, 0.114 if mujer else 0.118, Z(0.110)), color=col_traje, k=.045, **pel),
        elip((0, 0.0, Z(1.075)), (w_cin, 0.098 if mujer else 0.108, Z(0.105)), color=col_traje, k=.055, **pel),
        # Pecho y espalda superior
        elip((0, 0.005, Z(1.275)), (w_pec, 0.116 if mujer else 0.128, Z(0.165)), color=col_traje, k=.055, **pec),
        elip((0, 0.005, Z(1.405)), (w_hom * 0.94, 0.096 if mujer else 0.112, Z(0.088)), color=col_traje, k=.052, **pec),
    ]
    if mujer:
        # Silueta femenina atletica natural en el pecho
        fs += [
            elip((0.068, -0.078, Z(1.295)), (0.064, 0.068, 0.064), color=col_traje, k=.042, **pec),
            elip((-0.068, -0.078, Z(1.295)), (0.064, 0.068, 0.064), color=col_traje, k=.042, **pec),
        ]
    else:
        # Pectorales atleticos sutiles en hombre
        fs += [
            elip((0.082, -0.068, Z(1.330)), (0.082, 0.066, 0.070), color=col_traje, k=.045, **pec),
            elip((-0.082, -0.068, Z(1.330)), (0.082, 0.066, 0.070), color=col_traje, k=.045, **pec),
        ]

    # ---------- Cuello, cabeza, cabello, mascara frameless y regulador ----------
    f_mascara = caja((0, -0.106, z_ojo), (0.095, 0.038, 0.052), 0.026, color=NEO, k=.010, **cab)
    f_nariz_m = elip((0, -0.128, z_ojo - 0.032), (0.019, 0.028, 0.024), (16, 0, 0), color=NEO, k=.008, **cab)
    f_correa = toro((0, 0.008, z_ojo + 0.002), 0.106 if mujer else 0.112, 0.013, g=(4, 0, 0), e=(0.94, 1.08, 1.4), color=NEO, k=.008, **cab)
    f_reg1 = cil((0, -0.142, z_boc), 0.038, 0.020, 0.010, g=(90, 0, 0), color=NEO2, k=.010, **cab)
    f_reg2 = cil((0, -0.160, z_boc), 0.023, 0.008, 0.005, g=(90, 0, 0), color=AZUL, k=.004, **cab)
    f_reg3 = cil((0, -0.166, z_boc), 0.012, 0.005, 0.003, g=(90, 0, 0), color=CIAN, k=.003, **cab)
    fs += [
        # Cuello atletico y cuello alto del traje de neopreno
        cil((0, 0.005, Z(1.500)), 0.058 if mujer else 0.068, Z(0.055), 0.018, color=NEO, k=.028, **pec),
        toro((0, 0.005, Z(1.488)), 0.062 if mujer else 0.072, 0.015, color=AZUL, k=.012, **pec),
        cil((0, 0.002, Z(1.545)), 0.048 if mujer else 0.058, Z(0.048), 0.015, color=PIEL, k=.022, **cab),
        # Cráneo y rostro heroicos estilizados (~25cm de alto, super legibles!)
        elip((0, 0.004, z_cab + 0.014), (0.098 if mujer else 0.104, 0.114, 0.125), color=PIEL, k=.022, **cab),
        elip((0, -0.024, z_cab - 0.044), (0.070 if mujer else 0.080, 0.082, 0.074), color=PIEL, k=.032, **cab),
        # Orejas sutiles
        elip((0.095 if mujer else 0.101, 0.010, z_cab - 0.010), (0.017, 0.024, 0.030), color=PIEL, k=.010, **cab),
        elip((-(0.095 if mujer else 0.101), 0.010, z_cab - 0.010), (0.017, 0.024, 0.030), color=PIEL, k=.010, **cab),
        # Mascara moderna frameless de bajo volumen + bolsillo nasal + cristal tintado
        f_mascara,
        caja((0, -0.142, z_ojo), (0.080, 0.024, 0.039), 0.018, color=CIAN, k=.005, resta=True, **cab),
        caja((0, -0.112, z_ojo), (0.082, 0.018, 0.041), 0.010, color=col_visor, k=.003, **cab),
        f_nariz_m,
        f_correa,
        # Regulador bucal (2da etapa) moderno con boton de purga azul/cian
        f_reg1, f_reg2, f_reg3,
    ]

    # Cabello distinto Hombre vs Mujer!
    if not mujer:
        # Cabello masculino moderno corto y estilizado (volumen superior barrido hacia atras + sienes limpias)
        fs += [
            elip((0, 0.014, z_cab + 0.054), (0.104, 0.118, 0.096), (-8, 0, 0), color=PELO, k=.018, **cab),
            elip((0, -0.026, z_cab + 0.102), (0.080, 0.068, 0.046), (16, 0, 0), color=PELO, k=.020, **cab),
            elip((0, 0.074, z_cab + 0.008), (0.088, 0.056, 0.074), color=PELO, k=.018, **cab),
        ]
    else:
        # Cabello femenino recogido hacia atras + coleta estilizada fluida con hueso 'coleta' (libre de la valvula!)
        fs += [
            elip((0, 0.014, z_cab + 0.048), (0.102, 0.116, 0.098), (-6, 0, 0), color=PELO, k=.016, **cab),
            elip((0, 0.070, z_cab + 0.004), (0.086, 0.060, 0.078), color=PELO, k=.018, **cab),
            # Liga cian-azul que sujeta la coleta
            toro((0, 0.122, z_cab + 0.016), 0.035, 0.012, g=(82, 0, 0), color=CIAN, k=.006, **cab),
            # Coleta dinamica fluida hacia atras-arriba y cayendo suave libre de la valvula!
            curva([
                (0, 0.126, z_cab + 0.016),
                (0, 0.205, z_cab + 0.028),
                (0, 0.285, z_cab - 0.020),
                (0, 0.330, z_cab - 0.105),
            ], [0.036, 0.050, 0.040, 0.016], color=PELO, k=.018, hueso='coleta'),
        ]

    # ---------- Chaleco BCD realista + Tanque SCUBA de aluminio + Valvula + 2 Mangueras (TODO en 'pecho') ----------
    y_tq = 0.236
    z_tq_c = Z(1.165)
    z_val = Z(1.480)
    fs += [
        # Chaleco BCD (placa dorsal + almohadilla + cinturon abdominal con hebilla + bolsillos de lastre)
        caja((0, 0.118, Z(1.22)), (w_pec * 0.80, 0.042, Z(0.185)), 0.026, color=NEO2, k=.018, **pec),
        toro((0, 0.0, Z(1.035)), w_cin + 0.024, 0.028, e=(1.0, 0.72, 1.55), color=NEO2, k=.012, **pel),
        caja((0, -(0.112 if mujer else 0.122), Z(1.035)), (0.042, 0.020, 0.034), 0.008, color=METAL, k=.006, **pel),
        caja((0, -(0.122 if mujer else 0.132), Z(1.035)), (0.016, 0.012, 0.022), 0.004, color=AZUL, k=.004, **pel),
        # Bolsillos laterales integrados de lastre en la cintura
        caja((w_cin + 0.026, -0.010, Z(1.025)), (0.030, 0.056, 0.048), 0.014, color=NEO2, k=.008, **pel),
        caja((-(w_cin + 0.026), -0.010, Z(1.025)), (0.030, 0.056, 0.048), 0.014, color=NEO2, k=.008, **pel),
        # Correa pectoral con hebilla de liberacion rapida
        caja((0, -(0.115 if mujer else 0.128), Z(1.335)), (w_pec * 0.68, 0.014, 0.016), 0.006, color=NEO2, k=.006, **pec),
        caja((0, -(0.125 if mujer else 0.138), Z(1.335)), (0.026, 0.012, 0.020), 0.005, color=AZUL, k=.004, **pec),

        # TANQUE SCUBA REALISTA (cilindro aluminio AL80, bota negra inferior, 2 bandas BCD, valvula DIN/K + 1ra etapa)
        cil((0, y_tq, z_tq_c), 0.090, Z(0.245), 0.042, color=col_tanque, k=.012, **pec),
        # Bota protectora de caucho negro mate en la base del tanque
        cil((0, y_tq, Z(0.925)), 0.094, Z(0.055), 0.014, color=NEO, k=.008, **pec),
        # Dos bandas sujetadoras del BCD alrededor del cilindro
        toro((0, y_tq, Z(1.075)), 0.092, 0.013, color=NEO, k=.006, **pec),
        toro((0, y_tq, Z(1.275)), 0.092, 0.013, color=NEO, k=.006, **pec),
        toro((0, y_tq, Z(1.275)), 0.096, 0.005, color=AZUL, k=.004, **pec),
        # Cuello de laton/cromo + cuerpo de valvula DIN/K
        cil((0, y_tq, Z(1.430)), 0.030, Z(0.030), 0.008, color=LATON, k=.008, **pec),
        cil((0, y_tq, z_val), 0.024, Z(0.034), 0.007, color=METAL, k=.006, **pec),
        # Volante negro de valvula K hacia la derecha (-X)
        cil((-0.044, y_tq, z_val + 0.006), 0.020, 0.018, 0.006, g=(0, 90, 0), color=NEO, k=.005, **pec),
        # Bloque regulador de primera etapa conectado a la valvula
        caja((0, y_tq - 0.022, z_val + 0.006), (0.040, 0.026, 0.022), 0.008, color=METAL, k=.005, **pec),

        # MANGUERA 1 (Derecha, -X): 1ra etapa -> interior del hombro derecho -> regulador bucal (lejos de hombro.R!)
        curva([
            (-0.032, y_tq - 0.020, z_val + 0.006),
            (-(w_hom * 0.56), 0.135, Z(1.488)),
            (-(w_hom * 0.58), -0.025, Z(1.460)),
            (-0.102, -0.125, Z(1.528)),
            (-0.035, -0.145, z_boc),
        ], [0.0115] * 5, color=NEO, k=.008, **pec),

        # MANGUERA 2 (Izquierda, +X): 1ra etapa -> interior hombro izquierdo -> consola SPG en cadera izquierda
        curva([
            (0.032, y_tq - 0.020, z_val + 0.006),
            (w_hom * 0.56, 0.128, Z(1.478)),
            (w_hom * 0.58, -0.055, Z(1.415)),
            (w_pec * 0.80, -0.122, Z(1.230)),
            (0.175, -0.118, Z(1.075)),
        ], [0.0110] * 5, color=NEO, k=.008, **pec),
        # Consola de manometro sumergible (SPG) con caratula luminosa
        caja((0.175, -0.115, Z(1.060)), (0.028, 0.018, 0.044), 0.010, g=(0, 0, -18), color=col_spg, k=.006, **pel),

        # Computadora de buceo en la muneca izquierda (+X)
        caja((p_mun[0] + 0.006, p_mun[1] - 0.016, p_mun[2] + 0.022), (0.022, 0.026, 0.022), 0.007, g=(10, 12, 0), color=NEO2, k=.005, hueso='antebrazo.L'),
        caja((p_mun[0] + 0.014, p_mun[1] - 0.028, p_mun[2] + 0.022), (0.015, 0.010, 0.015), 0.004, g=(10, 12, 0), color=CIAN, k=.003, hueso='antebrazo.L'),
    ]

    # ---------- Lado izquierdo (+X, espejado automaticamente a -X .R) ----------
    L = [
        # Tirante acolchado del chaleco BCD sobre el hombro + anillo D metalico en el pecho
        curva([
            (w_pec * 0.62, 0.105, Z(1.42)),
            (w_pec * 0.68, 0.005, Z(1.465)),
            (w_pec * 0.68, -0.112 if not mujer else -0.124, Z(1.34)),
            (w_cin * 0.78, -0.114, Z(1.08)),
        ], [0.022, 0.024, 0.024, 0.022], color=NEO2, k=.009, **pec),
        toro((w_pec * 0.68, -0.128 if not mujer else -0.138, Z(1.37)), 0.017, 0.005, g=(90, 0, 0), color=METAL, k=.004, **pec),

        # Brazo superior (hombro -> codo)
        curva([p_hom, ((p_hom[0] + p_cod[0]) * .5, 0.012, (p_hom[2] + p_cod[2]) * .5), p_cod], [r_bra * 1.12, r_bra, r_bra * 0.88], color=col_brazo, k=.036, hueso='hombro.L'),
        # Antebrazo (codo -> muneca)
        curva([p_cod, ((p_cod[0] + p_mun[0]) * .5, -0.012, (p_cod[2] + p_mun[2]) * .5), p_mun], [r_bra * 0.86, r_ant * 1.04, r_ant * 0.84], color=col_brazo, k=.024, hueso='antebrazo.L'),
        # Guante de neopreno negro/azul con postura semi-curvada lista para sujetar herramientas
        elip((p_man[0], p_man[1] + 0.012, p_man[2] + 0.052), (0.036 if mujer else 0.042, 0.044 if mujer else 0.050, 0.058 if mujer else 0.064), (16, 8, 0), color=NEO, k=.016, hueso='mano.L'),
        elip((p_man[0] - 0.028, p_man[1] - 0.018, p_man[2] + 0.058), (0.016, 0.032, 0.018), (24, 0, 26), color=AZUL, k=.012, hueso='mano.L'),

        # Muslo atletico fuerte (cadera -> rodilla)
        curva([
            (x_mus, 0.002, z_cad),
            ((x_mus + x_rod) * .5 + (0.012 if mujer else 0.006), -0.006, (z_cad + z_rod) * .5),
            (x_rod, 0.0, z_rod),
        ], [0.100 if mujer else 0.105, 0.086 if mujer else 0.092, 0.068 if mujer else 0.074], color=col_traje, k=.038, hueso='muslo.L'),

        # Pantorrilla esculpida (rodilla -> tobillo)
        curva([
            (x_rod, 0.0, z_rod),
            (x_rod, 0.018, Z(0.355)),
            (x_tob, 0.004, z_tob),
        ], [0.066 if mujer else 0.072, 0.065 if mujer else 0.070, 0.049 if mujer else 0.052], color=col_traje, k=.025, hueso='pantorrilla.L'),

        # Escarpin/bota de neopreno apoyado limpio en Z = 0.00
        caja((x_tob, -0.052, 0.044), (0.050, 0.105, 0.044), 0.028, color=NEO, k=.018, hueso='aleta.L'),
        toro((x_tob, 0.002, z_tob + 0.010), 0.048, 0.011, color=AZUL, k=.008, hueso='pantorrilla.L'),

        # Aleta moderna larga tipo split-blade (base en Z = 0.004, hasta y = -0.50)
        caja((x_tob + 0.014, -0.310, 0.018), (0.082, 0.205, 0.014), 0.012, g=(0, 0, 4), color=col_aleta, k=.016, hueso='aleta.L'),
        # Canal central split-blade (hendidura caracteristica de aleta moderna!)
        caja((x_tob + 0.018, -0.455, 0.018), (0.016, 0.115, 0.030), 0.006, g=(0, 0, 4), color=NEO, k=.005, resta=True, hueso='aleta.L'),
    ]
    fs += L + [espejo(f) for f in L]

    # Repasos de tinta para nitidez en rostro, mascara, visor, regulador y detalles azules/cian
    fs += [
        elip((0, -0.070, z_cab - 0.010), (0.090, 0.086, 0.098), color=PIEL, solo_color=True),
        tinta(f_mascara, .006),
        tinta(f_nariz_m, .004),
        tinta(f_correa, .005),
        caja((0, -0.135, z_ojo), (0.081, 0.025, 0.040), 0.016, color=col_visor, solo_color=True),
        tinta(f_reg1, .004),
        tinta(f_reg2, .004),
        tinta(f_reg3, .003),
    ]

    # ---------- Esqueleto articulado con nombres EXACTOS del contrato ----------
    hue = {
        'pelvis': ((0, 0, Z(0.88)), (0, 0, Z(1.07)), None),
        'pecho': ((0, 0, Z(1.07)), (0, 0, Z(1.48)), 'pelvis'),
        'cabeza': ((0, 0, Z(1.50)), (0, 0, Z(1.79)), 'pecho'),
    }
    if mujer:
        hue['coleta'] = ((0, 0.122, z_cab + 0.016), (0, 0.315, z_cab - 0.095), 'cabeza')

    for s, sg in (('.L', 1.0), ('.R', -1.0)):
        hue |= {
            'hombro' + s: ((sg * p_hom[0], p_hom[1], p_hom[2]), (sg * p_cod[0], p_cod[1], p_cod[2]), 'pecho'),
            'antebrazo' + s: ((sg * p_cod[0], p_cod[1], p_cod[2]), (sg * p_mun[0], p_mun[1], p_mun[2]), 'hombro' + s),
            'mano' + s: ((sg * p_mun[0], p_mun[1], p_mun[2]), (sg * p_man[0], p_man[1], p_man[2]), 'antebrazo' + s),
            'muslo' + s: ((sg * x_mus, 0.0, z_cad), (sg * x_rod, 0.0, z_rod), 'pelvis'),
            'pantorrilla' + s: ((sg * x_rod, 0.0, z_rod), (sg * x_tob, -0.012, 0.058), 'muslo' + s),
            'aleta' + s: ((sg * x_tob, -0.012, 0.058), (sg * (x_tob + 0.014), -0.44, 0.018), 'pantorrilla' + s),
        }

    o = esculpir(nom, fs, vox=.0115, tris=4800, tex=1024, huesos=hue, rug=.40)
    fijar_pesos_rigidos(o, mujer=mujer, z_cab=z_cab, w_hom=w_hom, z_hom=z_hom)

    # ---------- 9 Animaciones NLA realistas de buceo y herramientas ----------
    S = lambda u, f=0.0: math.sin((u + f) * 2.0 * math.pi)
    C = lambda u, f=0.0: math.cos((u + f) * 2.0 * math.pi)

    def con_coleta(d, rx=0.0, rz=0.0):
        if mujer:
            d['coleta'] = (rx, 0.0, rz)
        return d

    # 1. flotar (48 frames): flotabilidad neutra realista, rodillas relajadas, suave aleteo lento
    def anim_flotar(u):
        d = {
            'pelvis': (4.0 + S(u) * 2.0, S(u, .25) * 2.0, 0.0, 0.0, S(u, .1) * 0.035, 0.0),
            'pecho': (3.0 - S(u) * 2.5, -S(u, .25) * 2.5, 0.0),
            'cabeza': (-12.0 + S(u, .3) * 2.5, S(u, .15) * 3.0, 0.0),
        }
        for s, f, sg in (('.L', 0.0, 1.0), ('.R', 0.5, -1.0)):
            d |= {
                'muslo' + s: (-10.0 + S(u, f) * 10.0, 0.0, -sg * 2.5),
                'pantorrilla' + s: (22.0 + S(u, f - .16) * 12.0, 0.0, 0.0),
                'aleta' + s: (26.0 + S(u, f - .32) * 12.0, 0.0, 0.0),
                'hombro' + s: (-14.0 + S(u, f) * 6.0, 0.0, sg * (6.0 - S(u, .25) * 4.0)),
                'antebrazo' + s: (-24.0 - S(u, f - .2) * 7.0, 0.0, sg * 6.0),
                'mano' + s: (-6.0 + S(u, f) * 6.0, 0.0, 0.0),
            }
        return con_coleta(d, S(u, -.2) * 12.0, S(u, .1) * 8.0)

    # 2. nadar (40 frames): patada flutter realista con desfase muslo -> pantorrilla (-60°) -> aleta (-120°),
    # piernas limpias paralelas y brazos hidrodinamicos recogidos cerca de los costados!
    def anim_nadar(u):
        d = {
            'pelvis': (S(u) * 3.5, S(u, .25) * 4.0, S(u) * 2.5, 0.0, S(u, .5) * 0.025, 0.0),
            'pecho': (-4.0 - S(u) * 2.5, -S(u, .25) * 4.5, -S(u) * 2.0),
            'cabeza': (-42.0 + S(u, .2) * 3.0, S(u, .25) * 2.5, 0.0),
        }
        for s, f, sg in (('.L', 0.0, 1.0), ('.R', 0.5, -1.0)):
            # Desfase hidrodinamico real: 0 -> -1/6 (-60°) -> -2/6 (-120°), piernas siempre paralelas!
            d |= {
                'muslo' + s: (4.0 + S(u, f) * 18.0, 0.0, 0.0),
                'pantorrilla' + s: (max(2.0, 12.0 + S(u, f - 0.167) * 14.0), 0.0, 0.0),
                'aleta' + s: (30.0 + S(u, f - 0.333) * 14.0, 0.0, 0.0),
                # Brazos hidrodinamicos recogidos suavemente junto al torso (compensa A-pose abierto)
                'hombro' + s: (14.0 + S(u, f) * 4.0, 0.0, sg * (18.0 + S(u, .25) * 2.5)),
                'antebrazo' + s: (-20.0 + S(u, f - .2) * 5.0, 0.0, sg * 8.0),
                'mano' + s: (6.0, 0.0, 0.0),
            }
        return con_coleta(d, 22.0 + S(u, -.25) * 14.0, S(u) * 10.0)

    # 3. caminar (36 frames): caminata humana natural apoyada en Z=0 sobre cubierta/playa
    def anim_caminar(u):
        bob = abs(S(u)) * 0.030
        d = {
            'pelvis': (2.0 + S(u * 2) * 1.5, S(u) * 6.0, S(u) * 3.0, 0.0, bob, 0.0),
            'pecho': (3.0, -S(u) * 8.0, -S(u) * 2.5),
            'cabeza': (-2.0 + S(u * 2, .25) * 1.5, S(u) * 2.5, 0.0),
        }
        for s, f, sg in (('.L', 0.0, 1.0), ('.R', 0.5, -1.0)):
            sw = S(u, f)
            lift = max(0.0, -S(u, f - .18))
            d |= {
                'muslo' + s: (sw * 24.0 - 2.0, 0.0, -sg * 1.5),
                'pantorrilla' + s: (lift * 38.0 + max(0.0, sw) * 10.0, 0.0, 0.0),
                'aleta' + s: (-lift * 16.0 + max(0.0, sw) * 6.0, 0.0, 0.0),
                'hombro' + s: (-sw * 22.0, 0.0, sg * 18.0),
                'antebrazo' + s: (-18.0 - max(0.0, sw) * 16.0, 0.0, sg * 4.0),
                'mano' + s: (-4.0, 0.0, 0.0),
            }
        return con_coleta(d, -8.0 + S(u * 2) * 8.0, S(u) * 12.0)

    # 4. superficie (40 frames): flotando vertical en la superficie con cabeza alta y brazada suave
    def anim_superficie(u):
        d = {
            'pelvis': (-4.0 + S(u) * 3.0, S(u, .25) * 3.0, 0.0, 0.0, S(u) * 0.055, 0.0),
            'pecho': (4.0, -S(u, .25) * 3.0, 0.0),
            'cabeza': (-10.0 + S(u, .25) * 3.0, 0.0, 0.0),
        }
        for s, f, sg in (('.L', 0.0, 1.0), ('.R', 0.5, -1.0)):
            d |= {
                'muslo' + s: (-16.0 + S(u, f) * 16.0, 0.0, -sg * 3.5),
                'pantorrilla' + s: (34.0 + S(u, f - .2) * 16.0, 0.0, 0.0),
                'aleta' + s: (28.0 + S(u, f - .35) * 14.0, 0.0, 0.0),
                'hombro' + s: (-28.0 + S(u) * 16.0, 0.0, -sg * (12.0 + C(u) * 14.0)),
                'antebrazo' + s: (-38.0 - C(u) * 14.0, 0.0, sg * 12.0),
                'mano' + s: (-10.0 + S(u) * 10.0, 0.0, 0.0),
            }
        return con_coleta(d, -6.0 + S(u, -.2) * 10.0, S(u) * 8.0)

    # Base de piernas suavemente pateando para animaciones de herramientas bajo el agua
    def piernas_herr(u, amp=0.55):
        p = {}
        for s, f, sg in (('.L', 0.0, 1.0), ('.R', 0.5, -1.0)):
            p |= {
                'muslo' + s: (-6.0 + S(u, f) * 14.0 * amp, 0.0, -sg * 2.5),
                'pantorrilla' + s: (16.0 + S(u, f - .18) * 12.0 * amp, 0.0, 0.0),
                'aleta' + s: (32.0 + S(u, f - .34) * 12.0 * amp, 0.0, 0.0),
            }
        return p

    # 5. usar_cuchillo (28 frames): dos tajos diagonales energicos y precisos con mano.R
    def anim_cuchillo(u):
        corte = math.sin(u * 4.0 * math.pi)
        avance = math.cos(u * 4.0 * math.pi)
        d = {
            'pelvis': (4.0, -corte * 6.0, 0.0, 0.0, S(u) * 0.02, 0.0),
            'pecho': (6.0, 10.0 + corte * 14.0, -corte * 4.0),
            'cabeza': (-18.0, -8.0 - corte * 6.0, 0.0),
            'hombro.L': (-22.0, 0.0, -8.0 + corte * 6.0),
            'antebrazo.L': (-34.0, 0.0, 12.0),
            'mano.L': (-8.0, 0.0, 0.0),
            'hombro.R': (-78.0 - avance * 16.0, -corte * 16.0, -22.0 + corte * 24.0),
            'antebrazo.R': (-24.0 + avance * 14.0, 0.0, -10.0 - corte * 14.0),
            'mano.R': (-10.0 + corte * 16.0, 10.0, -corte * 10.0),
        }
        d |= piernas_herr(u, 0.5)
        return con_coleta(d, S(u * 2) * 14.0, -corte * 16.0)

    # 6. usar_pinzas (32 frames): alcance firme hacia adelante y palanca/tiron fuerte con pinzas hidraulicas
    def anim_pinzas(u):
        tiron = S(u)
        d = {
            'pelvis': (6.0 - tiron * 4.0, 6.0, 0.0, 0.0, S(u, .25) * 0.025, 0.0),
            'pecho': (12.0 - tiron * 8.0, 12.0 - tiron * 6.0, 0.0),
            'cabeza': (-22.0 + tiron * 5.0, -10.0, 0.0),
            'hombro.L': (-56.0 - tiron * 12.0, 0.0, 22.0),
            'antebrazo.L': (-34.0 + tiron * 12.0, 0.0, 14.0),
            'mano.L': (-10.0, 0.0, 0.0),
            'hombro.R': (-82.0 - tiron * 14.0, 0.0, -22.0),
            'antebrazo.R': (-14.0 + tiron * 12.0, 0.0, -6.0),
            'mano.R': (-6.0 - tiron * 12.0, 0.0, 0.0),
        }
        d |= piernas_herr(u, 0.65)
        return con_coleta(d, 8.0 - tiron * 12.0, S(u) * 8.0)

    # 7. usar_sonar (30 frames): alza brazo derecho firme al frente para emitir pulso direccional de sonar
    def anim_sonar(u):
        pulso = max(0.0, S(u))
        d = {
            'pelvis': (3.0, 4.0, 0.0, 0.0, S(u, .25) * 0.02, 0.0),
            'pecho': (4.0, 8.0, 0.0),
            'cabeza': (-16.0, -6.0, 0.0),
            'hombro.L': (-20.0, 0.0, 6.0),
            'antebrazo.L': (-30.0, 0.0, 10.0),
            'mano.L': (-6.0, 0.0, 0.0),
            'hombro.R': (-92.0 - pulso * 6.0, 0.0, -18.0),
            'antebrazo.R': (-10.0 + pulso * 4.0, 0.0, -4.0),
            'mano.R': (-4.0, 0.0, 0.0),
        }
        d |= piernas_herr(u, 0.45)
        return con_coleta(d, S(u) * 8.0, S(u, .25) * 6.0)

    # 8. usar_aspiradora (36 frames): sostiene la lanza skimmer adelante y barre suavemente de lado a lado (-30..+30°)
    def anim_aspiradora(u):
        barrido = S(u)
        d = {
            'pelvis': (5.0, barrido * 5.0, 0.0, 0.0, S(u * 2) * 0.02, 0.0),
            'pecho': (8.0, barrido * 12.0, -barrido * 3.0),
            'cabeza': (-18.0, -barrido * 6.0, 0.0),
            'hombro.L': (-24.0, 0.0, -4.0 - barrido * 8.0),
            'antebrazo.L': (-32.0, 0.0, 12.0),
            'mano.L': (-6.0, 0.0, 0.0),
            'hombro.R': (-82.0, barrido * 10.0, -18.0 + barrido * 28.0),
            'antebrazo.R': (-14.0, 0.0, barrido * 10.0),
            'mano.R': (-6.0, 0.0, barrido * 8.0),
        }
        d |= piernas_herr(u, 0.55)
        return con_coleta(d, 6.0 + S(u * 2) * 6.0, -barrido * 14.0)

    # 9. usar_linterna (36 frames): ilumina al frente con pulso sereno y exploracion suave
    def anim_linterna(u):
        escaneo = S(u)
        d = {
            'pelvis': (4.0, escaneo * 3.0, 0.0, 0.0, S(u, .25) * 0.025, 0.0),
            'pecho': (5.0, escaneo * 5.0, 0.0),
            'cabeza': (-22.0 + S(u, .3) * 3.0, escaneo * 6.0, 0.0),
            'hombro.L': (-18.0 + S(u) * 5.0, 0.0, 6.0),
            'antebrazo.L': (-28.0, 0.0, 12.0),
            'mano.L': (-6.0, 0.0, 0.0),
            'hombro.R': (-86.0 + S(u, .25) * 4.0, 0.0, -18.0 + escaneo * 12.0),
            'antebrazo.R': (-12.0, 0.0, -4.0),
            'mano.R': (-4.0, 0.0, escaneo * 5.0),
        }
        d |= piernas_herr(u, 0.55)
        return con_coleta(d, 10.0 + S(u) * 8.0, -escaneo * 8.0)

    anims = [
        ('flotar', 48, anim_flotar),
        ('nadar', 40, anim_nadar),
        ('caminar', 36, anim_caminar),
        ('superficie', 40, anim_superficie),
        ('usar_cuchillo', 28, anim_cuchillo),
        ('usar_pinzas', 32, anim_pinzas),
        ('usar_sonar', 30, anim_sonar),
        ('usar_aspiradora', 36, anim_aspiradora),
        ('usar_linterna', 36, anim_linterna),
    ]
    for an_nom, nf, fn in anims:
        animar(an_nom, nf, fn)

    exportar(nom, anim=True)
    if not mujer:
        # Copia de respaldo compatible en app/modelos/buzo.glb identica a buzo_hombre.glb
        shutil.copyfile(os.path.join(SALIDA, 'buzo_hombre.glb'), os.path.join(SALIDA, 'buzo.glb'))
        print('>> glb buzo (copia compatible de buzo_hombre)', flush=True)

    # Render limpio en pose heroica de pie (reset explicito de huesos tras mutear NLA!)
    a = bpy.data.objects['Esqueleto']
    for t in a.animation_data.nla_tracks:
        t.mute = True
    for p in a.pose.bones:
        p.rotation_euler = (0.0, 0.0, 0.0)
        p.location = (0.0, 0.0, 0.0)
    # Suave relajacion de brazos hacia los costados para el retrato heroico de pie
    a.pose.bones['hombro.L'].rotation_euler = (0.0, 0.0, math.radians(16))
    a.pose.bones['hombro.R'].rotation_euler = (0.0, 0.0, math.radians(-16))
    a.pose.bones['antebrazo.L'].rotation_euler = (math.radians(-12), 0.0, math.radians(6))
    a.pose.bones['antebrazo.R'].rotation_euler = (math.radians(-12), 0.0, math.radians(-6))
    bpy.context.view_layer.update()
    foto(nom, ((28, 8), (180, 10), (90, 5)), zoom=1.15, tam=560)

    # Render de verificacion de accion CON herramienta real tool_cuchillo acoplada a mano.R!
    if not mujer:
        for p in a.pose.bones:
            p.rotation_euler = (0.0, 0.0, 0.0)
            p.location = (0.0, 0.0, 0.0)
        for t in a.animation_data.nla_tracks:
            t.mute = (t.name != 'usar_cuchillo')
        bpy.context.scene.frame_set(6)
        bpy.context.view_layer.update()
        # Acoplar temporalmente tool_cuchillo.glb a mano.R (identico a BoneAttachment3D en Godot!)
        cuch_path = os.path.join(SALIDA, 'tool_cuchillo.glb')
        imp_objs = []
        if os.path.exists(cuch_path):
            antes = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=cuch_path)
            imp_objs = [ob for ob in bpy.data.objects if ob not in antes]
            # En Blender bone space: bone +Y apunta de head->tail.
            # En glTF export_yup=True: Blender +Z (hoja del cuchillo) -> Godot +Y!
            # Al re-importar glTF a Blender, la hoja vuelve a estar en +Z del mesh,
            # asi que rotamos +90° en X (en Blender) para alinear +Z del cuchillo con +Y del hueso!
            # (En Godot, el glTF ya tiene la hoja en +Y, coincidiendo 1:1 con bone +Y con rotation=ZERO!)
            pb = a.pose.bones['mano.R']
            m_bone = a.matrix_world @ pb.matrix
            m_grip = m_bone @ Matrix.Translation((0.0, 0.065, 0.0)) @ Matrix.Rotation(math.radians(-90), 4, 'X')
            for ob in imp_objs:
                if ob.parent is None:
                    ob.matrix_world = m_grip
        foto('buzo_v3_cuchillo', ((42, 10), (110, 8)), zoom=1.08, tam=440, cuadro=6)
        for ob in imp_objs:
            bpy.data.objects.remove(ob, do_unlink=True)
        for t in a.animation_data.nla_tracks:
            t.mute = (t.name != 'nadar')
        bpy.context.scene.frame_set(10)
        bpy.context.view_layer.update()
        foto('buzo_v3_nadar', ((65, 10), (145, 16)), zoom=1.08, tam=440, cuadro=10)

    for p in a.pose.bones:
        p.rotation_euler = (0.0, 0.0, 0.0)
        p.location = (0.0, 0.0, 0.0)
    for t in a.animation_data.nla_tracks:
        t.mute = False
    guardar(nom)

    # Reporte de metricas exactas
    tris = len(o.data.loop_triangles) or sum(len(p.vertices) - 2 for p in o.data.polygons)
    P = np.array([o.matrix_world @ Vector(v.co) for v in o.data.vertices], np.float32)
    sz = P.max(0) - P.min(0)
    mn, mx = P.min(0), P.max(0)
    b_mano = a.data.bones['mano.R']
    print(
        f"[METRIC] {nom}: tris={tris} "
        f"godot_size=({sz[0]:.2f}W, {sz[2]:.2f}H, {sz[1]:.2f}L)m "
        f"godot_y=[{mn[2]:.3f},{mx[2]:.3f}] "
        f"mano.R_len={b_mano.length:.3f}m anims={[x[0] for x in anims]}",
        flush=True,
    )


def hacer_hoja_v3(ruta_salida):
    """Arma hoja de contacto con buzo_hombre (frente/espalda/lado), buzo_mujer (frente/espalda/lado) y las 5 herramientas."""
    def cargar_paneles(nom, k=3):
        p = os.path.join(FOTOS, nom + '.png')
        img = bpy.data.images.load(p, check_existing=False)
        w, h = img.size
        arr = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
        bpy.data.images.remove(img)
        pw = w // k
        return [arr[:, i * pw:(i + 1) * pw] for i in range(k)]

    tam = 380
    def res(a):
        iy = np.linspace(0, a.shape[0] - 1, tam).astype(int)
        ix = np.linspace(0, a.shape[1] - 1, tam).astype(int)
        return a[iy][:, ix]

    h_pan = [res(x) for x in cargar_paneles('buzo_hombre', 3)]
    m_pan = [res(x) for x in cargar_paneles('buzo_mujer', 3)]
    # Acciones de prueba para completar fila 1 y 2 (4 columnas x 3 filas = 12 cuadros, o 5 columnas x 3 filas)
    act_c = res(cargar_paneles('buzo_v3_cuchillo', 2)[0])
    act_n = res(cargar_paneles('buzo_v3_nadar', 2)[0])
    tools = [
        res(cargar_paneles(t, 2)[0])
        for t in ('tool_cuchillo', 'tool_pinzas', 'tool_sonar', 'tool_linterna', 'tool_aspiradora')
    ]
    bg = h_pan[0][0, 0].copy()
    vacio = np.ones((tam, tam, 4), np.float32) * bg
    # 3 filas x 5 columnas:
    # Fila 1: buzo_hombre frente, espalda, lado + accion cuchillo + accion nadar
    # Fila 2: buzo_mujer frente, espalda, lado + (herramientas destacadas / vacio -> mejor poner 5 tools en fila 3!)
    # Mejor: 2 filas de 4 + 1 fila de 5? Uniforme 5 cols x 3 filas!
    # Fila 1 (5): hombre frente, hombre espalda, hombre lado, accion cuchillo, accion nadar
    # Fila 2 (5): mujer frente, mujer espalda, mujer lado, tool_cuchillo, tool_pinzas
    # Fila 3 (5): tool_sonar, tool_linterna, tool_aspiradora, hombre frente zoom?, mujer frente zoom?
    # Mas claro y simetrico (5 cols x 3 filas):
    # Fila 1: hombre frente, hombre espalda, hombre lado, mujer frente, mujer espalda
    # Fila 2: mujer lado, accion cuchillo, accion nadar, tool_cuchillo, tool_pinzas
    # Fila 3: tool_sonar, tool_linterna, tool_aspiradora (centradas) -> o 3 filas exactas:
    # Fila 1: hombre (frente, espalda, lado), accion cuchillo, accion nadar
    # Fila 2: mujer (frente, espalda, lado), hombre espalda2?, no!
    # Hagamos 3 filas x 5 columnas super limpias:
    # Fila 1: buzo_hombre [frente, espalda, lado], buzo_v3_cuchillo, buzo_v3_nadar
    # Fila 2: buzo_mujer  [frente, espalda, lado], tool_cuchillo (vista 2?), no: mejor 5 herramientas en fila 3 y mujer + vistas en fila 2!
    c_pan2 = res(cargar_paneles('buzo_v3_cuchillo', 2)[1])
    n_pan2 = res(cargar_paneles('buzo_v3_nadar', 2)[1])
    fila1 = [h_pan[0], h_pan[1], h_pan[2], act_c, act_n]
    fila2 = [m_pan[0], m_pan[1], m_pan[2], c_pan2, n_pan2]
    fila3 = tools
    T = np.concatenate([
        np.concatenate(fila3, 1),
        np.concatenate(fila2, 1),
        np.concatenate(fila1, 1),
    ], 0)
    os.makedirs(os.path.dirname(os.path.abspath(ruta_salida)), exist_ok=True)
    out = bpy.data.images.new('buzo_tools_v3', T.shape[1], T.shape[0])
    out.pixels.foreach_set(T.ravel())
    out.filepath_raw = ruta_salida
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)
    print(f'>> hoja v3: {ruta_salida} ({T.shape[1]}x{T.shape[0]})', flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
    if args and args[0] == '--sheet':
        sal = args[1] if len(args) > 1 else os.path.join(FOTOS, 'buzo_tools_v3.png')
        hacer_hoja_v3(sal)
    else:
        lista = ['hombre', 'mujer'] if 'all' in args else args
        for g in lista:
            if g not in ('hombre', 'mujer'):
                print(f'Genero desconocido: {g}', file=sys.stderr)
                sys.exit(1)
            construir_buzo(g)
