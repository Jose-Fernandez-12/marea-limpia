"""Genera los efectos de sonido del juego (sin samples externos)."""
import wave, struct, math, random, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'sonidos'); os.makedirs(D, exist_ok=True); F = 22050
def onda(t, x): return {'sine': math.sin(x), 'square': .6 if math.sin(x) > 0 else -.6, 'triangle': 2/math.pi*math.asin(math.sin(x)), 'saw': (x/math.pi) % 2-1}[t]
def hacer(n, notas):
    L = max(t+d for _, t, d, *_ in notas)+.03; b = [0.]*int(L*F)
    for f, t, d, tipo, v, *fin in notas:
        x = 0
        for i in range(int(d*F)): u = i/(d*F); x += 2*math.pi*(f*((fin[0]/f)**u if fin else 1))/F; b[int(t*F)+i] += onda(tipo, x)*v*min(1, i/180)*math.exp(-4.2*u)
    guardar(n, b)
def guardar(n, b):
    with wave.open(os.path.join(D, n+'.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(F); w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, s))*32000)) for s in b))
arp = lambda fs, p, d, t, v: [(f, i*p, d, t, v) for i, f in enumerate(fs)]
hacer('recoge', [(520, 0, .13, 'sine', .5, 940), (1180, .07, .18, 'sine', .3)]); hacer('moneda', arp([880, 1175, 1568, 1760], .06, .25, 'triangle', .4)); hacer('mejora', arp([392, 523, 659, 784, 1046], .08, .5, 'triangle', .35)); hacer('descubre', arp([523, 659, 784, 1046, 1318], .11, .9, 'sine', .3)); hacer('lleno', [(220, 0, .16, 'triangle', .4), (175, .14, .26, 'triangle', .4)])
hacer('paso', [(180, 0, .06, 'square', .16)]); hacer('empuja', [(95, 0, .14, 'square', .3, 60)]); hacer('placa', [(660, 0, .1, 'square', .2), (990, .08, .2, 'square', .2)]); hacer('sala', arp([523, 659, 784, 1046, 784, 1046], .09, .2, 'square', .2)); hacer('pixel', [(900-i*110, i*.07, .09, 'square', .16) for i in range(7)]); hacer('cuac', [(480, 0, .18, 'saw', .3, 250), (440, .2, .22, 'saw', .3, 220)])
m = [0, 7, 12, 7, 3, 10, 15, 10, -4, 3, 8, 3, -2, 5, 10, 5]; N = [(220*2**(q/12), i*.165, .15, 'square', .1) for i, q in enumerate(m)]+[(55*2**(m[i]/12), i*.165, .6, 'triangle', .35) for i in range(0, 16, 4)]; b = [0.]*int(16*.165*F)
for f, t, d, tipo, v in N:
    for i in range(int(d*F)): b[(int(t*F)+i) % len(b)] += onda(tipo, 2*math.pi*f*i/F)*v*min(1, i/180)*math.exp(-4*i/(d*F))
guardar('musica_pixel', b)
random.seed(3); v = u = 0; b = []
for i in range(6*F): v = (v+.02*random.uniform(-1, 1))/1.02; u += (v-u)*.11; b.append(u*5.5)
k = F; c = [b[i]*(i/k)+b[len(b)-k+i]*(1-i/k) if i < k else b[i] for i in range(len(b)-k)]; guardar('mar', c)

# ---------- Nuevos efectos: superficie, rescate, herramientas y sonar ----------
# 1. Chapoteo brillante al salir del mar o zambullirse
random.seed(17)
L = int(.58 * F); b = [0.] * L
lp = hp = prev = 0.0; ph = 0.0
for i in range(L):
    t = i / F; u = t / .58
    # Cuerpo grave de zambullida
    f_body = 210.0 * ((82.0 / 210.0) ** min(1.0, t / .18))
    ph += 2.0 * math.pi * f_body / F
    body = math.sin(ph) * .36 * min(1.0, i / 120.0) * math.exp(-t * 16.0)
    # Rociado espumoso con filtro pasa-banda descendente
    r = random.uniform(-1.0, 1.0)
    alpha_lp = max(.08, .52 * math.exp(-t * 4.5))
    lp += (r - lp) * alpha_lp
    hp = .82 * (hp + lp - prev); prev = lp
    spray = hp * .78 * min(1.0, i / 280.0) * math.exp(-t * 6.8)
    b[i] = body + spray
# Gotitas cristalinas dispersas
for f0, f1, ts, dur, vol in [(780, 1320, .05, .07, .14), (960, 1680, .10, .065, .13), (640, 1120, .15, .075, .11), (1140, 1920, .21, .06, .10), (880, 1480, .28, .07, .08), (1260, 2050, .35, .055, .06)]:
    ph = 0.0
    for i in range(int(dur * F)):
        idx = int(ts * F) + i
        if idx >= L: break
        u = i / (dur * F)
        ph += 2.0 * math.pi * (f0 * ((f1 / f0) ** u)) / F
        b[idx] += math.sin(ph) * vol * min(1.0, i / 70.0) * math.exp(-5.0 * u)
guardar('chapoteo', b)

# 2. Corte seco de red o plástico con chasquido metálico
random.seed(23)
L = int(.25 * F); b = [0.] * L
prev = hp = 0.0; p1 = p2 = p3 = 0.0
for i in range(L):
    t = i / F
    r = random.uniform(-1.0, 1.0)
    hp = .72 * (hp + r - prev); prev = r
    # Tijeretazo metálico inicial + rasgado breve de cuerda
    snip = hp * .52 * min(1.0, i / 35.0) * math.exp(-t * 36.0)
    rip = hp * .30 * math.exp(-((t - .065) / .028) ** 2)
    p1 += 2.0 * math.pi * (2950.0 + 900.0 * math.exp(-t * 45.0)) / F
    p2 += 2.0 * math.pi * (4350.0 - 1100.0 * min(1.0, t / .06)) / F
    p3 += 2.0 * math.pi * (540.0 * ((210.0 / 540.0) ** min(1.0, max(0.0, t - .035) / .09))) / F
    metal = (math.sin(p1) * .22 + math.sin(p2) * .14) * min(1.0, i / 25.0) * math.exp(-t * 42.0)
    twang = onda('triangle', p3) * .26 * (1.0 if t >= .035 else 0.0) * math.exp(-max(0.0, t - .035) * 28.0)
    b[i] = snip + rip + metal + twang
guardar('corte', b)

# 3. Fanfarria cálida y alegre de rescate animal
L = int(1.42 * F); b = [0.] * L
acorde = [(523.25, 0.0, .65, .28), (659.25, .085, .68, .28), (783.99, .17, .72, .30), (987.77, .255, .76, .26), (1046.50, .34, .88, .32), (1318.51, .43, .92, .26)]
for f, ts, dur, vol in acorde:
    for i in range(int(dur * F)):
        idx = int(ts * F) + i
        if idx >= L: break
        u = i / (dur * F); t = i / F; env = min(1.0, i / 140.0) * math.exp(-3.4 * u)
        b[idx] += (math.sin(2*math.pi*f*t) * .72 + onda('triangle', 2*math.pi*f*2*t) * .20 * math.exp(-2.5*u) + math.sin(2*math.pi*f*3*t) * .08 * math.exp(-5.0*u)) * vol * env
# Colchón armónico cálido (C4 + G4)
for f, vol in [(261.63, .16), (392.00, .13)]:
    for i in range(int(1.25 * F)):
        t = i / F; u = t / 1.25
        b[i] += math.sin(2*math.pi*f*t) * vol * min(1.0, t / .12) * math.exp(-2.6 * u)
pk = max(abs(x) for x in b) or 1.0
if pk > .92: b = [x * (.92 / pk) for x in b]
guardar('rescate', b)

# 4. Ping melódico de sonar submarino con ecos suaves
L = int(1.50 * F); b = [0.] * L
for ts, vol, dur, det in [(0.0, .54, .82, 0.0), (.38, .22, .68, -3.5), (.76, .09, .58, 2.5)]:
    ph = 0.0
    for i in range(int(dur * F)):
        idx = int(ts * F) + i
        if idx >= L: break
        t = i / F; u = t / dur
        f = (1320.0 + det) * (0.985 + 0.015 * min(1.0, t / .012))
        ph += 2.0 * math.pi * f / F
        env = min(1.0, i / 110.0) * math.exp(-4.6 * u)
        b[idx] += (math.sin(ph) + .12 * math.sin(ph * 2.0) * math.exp(-9.0 * u)) * vol * env
guardar('sonar', b)

# 5. Desbloqueo de herramienta: clic mecánico + campanilla brillante
random.seed(31)
L = int(.72 * F); b = [0.] * L
p_cl = 0.0
for i in range(int(.12 * F)):
    t = i / F
    p_cl += 2.0 * math.pi * (260.0 * ((130.0 / 260.0) ** (t / .12))) / F
    c1 = onda('triangle', p_cl) * .30 * min(1.0, i / 30.0) * math.exp(-t * 48.0)
    c2 = math.sin(2*math.pi*1650.0*t) * .22 * math.exp(-((t - .055) / .012) ** 2)
    b[i] += c1 + c2
for f, ts, dur, vol in [(783.99, .09, .30, .28), (1046.50, .17, .34, .30), (1174.66, .24, .36, .26), (1567.98, .31, .40, .32)]:
    for i in range(int(dur * F)):
        idx = int(ts * F) + i
        if idx >= L: break
        t = i / F; u = t / dur; env = min(1.0, i / 90.0) * math.exp(-4.4 * u)
        b[idx] += (onda('triangle', 2*math.pi*f*t) * .65 + math.sin(2*math.pi*f*t) * .35) * vol * env
guardar('herramienta', b)

# 6. Ambiente de superficie en bucle perfecto (6.0 s): oleaje suave + brisa costera
random.seed(11)
N_LOOP = 6 * F; K_FADE = F; N_RAW = N_LOOP + K_FADE
raw = [0.] * N_RAW
lp1 = lp2 = bp_lp = bp_hp = prev_r = 0.0
for i in range(N_RAW):
    t = i / F
    r = random.uniform(-1.0, 1.0)
    # Oleaje grave-medio (2 ciclos exactos en 6 s -> 3.0 s por ola)
    ola_env = 0.42 + 0.58 * (0.5 - 0.5 * math.cos(2.0 * math.pi * 2.0 * t / 6.0))
    espuma_env = (0.5 - 0.5 * math.cos(2.0 * math.pi * 2.0 * (t - .35) / 6.0)) ** 2.4
    # Filtro grave para cuerpo del mar
    lp1 += (r - lp1) * .055
    lp2 += (lp1 - lp2) * .045
    # Filtro medio-agudo para espuma suave y brisa marina
    bp_lp += (r - bp_lp) * .24
    bp_hp = .86 * (bp_hp + bp_lp - prev_r); prev_r = bp_lp
    brisa_env = 0.14 + 0.09 * math.sin(2.0 * math.pi * t / 6.0)
    raw[i] = lp2 * 2.8 * ola_env + bp_hp * (.22 * espuma_env + brisa_env)
# Fundido cruzado de potencia constante para bucle sin chasquidos
sup = [0.] * N_LOOP
for i in range(N_LOOP):
    if i < K_FADE:
        u = i / K_FADE
        sup[i] = raw[i] * math.sin(u * math.pi * .5) + raw[N_LOOP + i] * math.cos(u * math.pi * .5)
    else:
        sup[i] = raw[i]
pk = max(abs(x) for x in sup) or 1.0
sup = [x * (.42 / pk) for x in sup]
guardar('superficie', sup)

# ---------- Fase 2: zonas ocultas, historia y red aspiradora ----------
# 7. Secreto: acorde submarino profundo místico + arpegio cristalino con eco
random.seed(41)
L = int(1.90 * F); b = [0.] * L
# Colchón místico Dmaj7 con leve vibrato subacuático
for f, vol, atk in [(146.83, .22, .16), (220.00, .18, .18), (369.99, .15, .20), (554.37, .12, .22)]:
    ph = 0.0
    for i in range(int(1.82 * F)):
        t = i / F; u = t / 1.82
        fv = f * (1.0 + 0.0035 * math.sin(2.0 * math.pi * 3.1 * t))
        ph += 2.0 * math.pi * fv / F
        env = min(1.0, t / atk) * math.exp(-2.1 * u) * (1.0 - max(0.0, (u - .85) / .15))
        b[i] += (math.sin(ph) * .82 + onda('triangle', ph * 2.0) * .18 * math.exp(-3.0 * u)) * vol * env
# Brisa cristalina breve de entrada
lp_s = 0.0
for i in range(int(.55 * F)):
    t = i / F; r = random.uniform(-1.0, 1.0)
    lp_s += (r - lp_s) * .14
    b[i] += lp_s * .18 * math.sin(math.pi * t / .55)
# Arpegio cristalino ascendente + eco suave de gruta
arpegio_sec = [(587.33, .10, .75, .22), (739.99, .20, .78, .22), (880.00, .30, .82, .23), (1108.73, .40, .86, .21), (1318.51, .50, .92, .19), (1479.98, .60, 1.02, .18)]
for f, ts, dur, vol in arpegio_sec:
    for rep_dt, rep_g in [(0.0, 1.0), (.26, .28)]:
        for i in range(int(dur * F)):
            idx = int((ts + rep_dt) * F) + i
            if idx >= L: break
            t = i / F; u = t / dur
            env = min(1.0, i / 110.0) * math.exp(-3.8 * u)
            sig = math.sin(2*math.pi*f*t) * .76 + math.sin(2*math.pi*f*2*t) * .17 * math.exp(-4.5*u) + math.sin(2*math.pi*f*3*t) * .07 * math.exp(-7.0*u)
            b[idx] += sig * vol * rep_g * env
pk = max(abs(x) for x in b) or 1.0
if pk > .82: b = [x * (.82 / pk) for x in b]
guardar('secreto', b)

# 8. Historia: cadencia cálida e inspiradora de bitácora/capítulo
L = int(1.50 * F); b = [0.] * L
# Arpegio cálido de base (G3 - D4 - B4)
for f, ts, vol in [(196.00, 0.0, .18), (293.66, .04, .16), (493.88, .08, .14)]:
    dur = 1.32
    for i in range(int(dur * F)):
        idx = int(ts * F) + i
        if idx >= L: break
        t = i / F; u = t / dur
        env = min(1.0, i / 220.0) * math.exp(-2.6 * u)
        b[idx] += (math.sin(2*math.pi*f*t) * .78 + onda('triangle', 2*math.pi*f*t) * .22) * vol * env
# Frase melódica cálida (D5 -> E5 -> F#5 -> G5 + brillo G6 -> B5)
frase_hist = [(587.33, .06, .48, .26), (659.25, .21, .48, .26), (739.99, .36, .52, .27), (783.99, .52, .90, .32), (1567.98, .54, .65, .11), (987.77, .68, .78, .24)]
for f, ts, dur, vol in frase_hist:
    for i in range(int(dur * F)):
        idx = int(ts * F) + i
        if idx >= L: break
        t = i / F; u = t / dur
        env = min(1.0, i / 130.0) * math.exp(-3.5 * u)
        sig = math.sin(2*math.pi*f*t) * .74 + onda('triangle', 2*math.pi*f*2*t) * .20 * math.exp(-3.2*u) + math.sin(2*math.pi*f*3*t) * .06 * math.exp(-6.0*u)
        b[idx] += sig * vol * env
pk = max(abs(x) for x in b) or 1.0
if pk > .82: b = [x * (.82 / pk) for x in b]
guardar('historia', b)

# 9. Aspiradora: impulso suave de hidroturbina submarina con flujo de agua
random.seed(53)
L = int(.80 * F); b = [0.] * L
ph_t = 0.0; lp_w = hp_w = prev_w = 0.0
for i in range(L):
    t = i / F; u = t / .80
    # Envolvente suave de succión (sube a 0.25s y cae suavemente)
    surge = math.sin(math.pi * (u ** .78))
    f_turb = 165.0 + 185.0 * surge
    ph_t += 2.0 * math.pi * f_turb / F
    turb = (math.sin(ph_t) * .68 + math.sin(ph_t * 2.0) * .24 + math.sin(ph_t * 3.0) * .08) * .30 * surge
    # Flujo hidrodinámico filtrado pasa-banda que sube con la turbina
    r = random.uniform(-1.0, 1.0)
    a_lp = .08 + .22 * surge
    lp_w += (r - lp_w) * a_lp
    hp_w = .84 * (hp_w + lp_w - prev_w); prev_w = lp_w
    flujo = hp_w * .72 * (surge ** 1.15)
    b[i] = turb + flujo
# Burbujitas suaves succionadas en la boquilla
for f0, f1, ts, dur, vol in [(520, 940, .14, .065, .09), (660, 1180, .23, .06, .085), (580, 1020, .34, .065, .075), (720, 1280, .44, .055, .06)]:
    ph = 0.0
    for i in range(int(dur * F)):
        idx = int(ts * F) + i
        if idx >= L: break
        u = i / (dur * F)
        ph += 2.0 * math.pi * (f0 * ((f1 / f0) ** u)) / F
        b[idx] += math.sin(ph) * vol * min(1.0, i / 70.0) * math.exp(-5.0 * u)
pk = max(abs(x) for x in b) or 1.0
b = [x * (.56 / pk) for x in b]
guardar('aspiradora', b)
