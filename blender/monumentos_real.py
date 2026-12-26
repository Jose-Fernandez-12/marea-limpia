"""Monumentos, retos y rarezas del fondo. Uso: RECURSOS=... blender -b -P blender/monumentos_real.py -- arco columna pedestal ruinas_arco tholos menhires costillas campanas aro altar_luz pato arcade estatua_ballena estatua_tiburon estatua_raya busto"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *
CORAL = lambda: [liso('coral1', (.42, .10, .075), .8, 0, .6), liso('coral2', (.50, .30, .10), .8, 0, .6), liso('coral3', (.30, .14, .30), .8, 0, .6)]
CAL = dict(foto='coral_stone_wall', f=.30, tinte=(1.05, 1., .90))
def fuste(s, n=14): # estrías de columna
    a = s.op('ARCTAN2', s.y, s.x); return s.paso(-.75, .2, s.op('COSINE', s.por(a, float(n))))
def _columna(O, mat, cap, c=(0, 0), r=.5, z0=0., alto=3.0, corte=None, giro=(0, 0, 0), base=True): # basa, fuste con éntasis y capitel; corte = altura donde se rompió
    n0 = len(O.p); x = 0; H = alto if corte is None else corte
    if base: O.caja(cap, (0, 0, .11), (r*2.9, r*2.9, .24), (0, 0, 3), .035); O.torno(cap, [(r*1.36, .22), (r*1.42, .30), (r*1.36, .38), (r*1.14, .41), (r*1.12, .47), (r*1.22, .52), (r*1.18, .58), (r*1.02, .62)], seg=20)
    P = [(r*(1.0-.17*(z/alto)**1.6), .60+z) for z in np.linspace(0, H, 6)]; O.torno(mat, P if corte is None else P+[(r*.55, .60+H+.14), (r*.1, .60+H-.02)], seg=28)
    if corte is None: z = .60+alto; O.torno(cap, [(r*.84, z-.02), (r*.98, z+.05), (r*.92, z+.10), (r*1.10, z+.18), (r*1.32, z+.30), (r*1.36, z+.36)], seg=20); O.caja(cap, (0, 0, z+.46), (r*2.95, r*2.95, .22), (0, 0, -2), .03)
    O.mueve(n0, Matrix.Translation((*c, z0))@Euler([math.radians(a) for a in giro]).to_matrix().to_4x4())
def columna():
    O = Obra('columna'); m = cantera('fuste', .45, fuste); c = cantera('capitel', .45); _columna(O, m, c, r=.50, alto=2.72); O.fin(2400, 1024, erosion=(.055, .5, 2), jaula=.04, tam=440)
def arco():
    O = Obra('arco'); m = piedra('dovela', limo=.40, **CAL); t = cantera('friso', .35, lambda s: s.op('MAXIMUM', s.paso(-.3, .3, s.op('SINE', s.mas(s.por(s.x, 15.), s.por(s.op('SINE', s.por(s.z, 17.)), 1.2)))), s.paso(.30, .26, s.op('ABSOLUTE', s.y)))); az = np.random.default_rng(3); R0, R1, zc = 2.45, 3.35, 2.75
    for sx in (-1, 1):
        O.caja(m, (sx*2.92, 0, .05), (1.45, 1.42, .42), (0, 0, 2*sx), .05); z = .26
        for k in range(4): h_ = .64+.06*az.normal(); O.caja(t if k == 2 else m, (sx*2.90+.02*az.normal(), .02*az.normal(), z+h_/2), (1.02+.05*az.normal(), 1.06, h_-.02), (0, 0, 2*az.normal()), .045); z += h_
        O.caja(m, (sx*2.90, 0, z+.07), (1.26, 1.26, .17), (0, 0, 0), .035)
    zc = z+.15; n = 11
    for k in range(n):
        a0, a1 = math.pi*k/n+.008, math.pi*(k+1)/n-.008; g = .12 if k == n//2 else 0; w = .50+.03*az.normal()+(.06 if g else 0); V = [(r*math.cos(a), y, zc+r*math.sin(a)) for a in (a0, a1) for r in (R0-g*.6, R1+g+.04*az.normal()) for y in (-w, w)]
        if k == 8: V = [(p[0]-.10, p[1]+.06, p[2]-.12) for p in V]
        O._o(t if g else m, V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], .045)
    O.torno(bronce('sol', .7), [(.34, 0), (.36, .05), (.30, .10), (.12, .12)], (0, -.55, zc+R0+.52), 14, (0, -1, 0)); O.fin(3600, 1024, erosion=(.09, .7, 3), jaula=.05, tam=440)
def pedestal():
    O = Obra('pedestal'); m = piedra('losa', limo=.40, **CAL); t = cantera('greca', .22, lambda s: onda(s, .60, 1.20, n=18)); az = np.random.default_rng(5); f = cantera('fuste', .45, fuste)
    for r, z0, z1, n in ((2.88, -.12, .26, 15), (2.34, .24, .56, 12)): # gradas de sillares
        O.torno(m, [(r-.35, z0), (r-.35, z1-.02)], seg=24)
        for k in range(n):
            a0, a1 = 2*math.pi*k/n+.006, 2*math.pi*(k+1)/n-.006
            if r > 2.5 and k == 11: continue
            R = r+.05*az.normal()*.6; z = z1+.02*az.normal(); V = [(q*math.cos(a), q*math.sin(a), h_) for a in (a0, (a0+a1)/2, a1) for q in (r-.62, R/math.cos((a1-a0)/4)) for h_ in (z0, z)]; O._o(m, V, [(0, 2, 3, 1), (8, 9, 11, 10), (0, 1, 5, 4), (4, 5, 9, 8), (2, 6, 7, 3), (6, 10, 11, 7), (1, 3, 7, 5), (5, 7, 11, 9), (0, 4, 6, 2), (4, 8, 10, 6)], .035)
    O.torno(t, [(1.78, .54), (1.78, 1.22)], seg=40); O.torno(m, [(1.70, 1.18), (1.96, 1.22), (2.0, 1.28), (1.98, 1.35), (1.92, 1.36), (.02, 1.36)], seg=32)
    for a, h_ in ((38, 1.5), (142, .55), (218, .95), (322, .35)): a = math.radians(a); _columna(O, f, m, (2.42*math.cos(a), 2.42*math.sin(a)), .20, .24, 1.9, h_, (3*az.normal(), 3*az.normal(), 0))
    O.caja(m, (1.9, -2.5, .12), (.7, .45, .38), (8, 14, 30), .04); O.fin(4200, 1024, erosion=(.055, .5, 2), jaula=.04, tam=440)
def ruinas_arco(): # el Santuario: explanada, peristilo roto, frontón con ballena y altar de la perla
    O = Obra('ruinas_arco'); m = piedra('losa', limo=.38, **CAL); f = cantera('fuste', .42, fuste); gr = cantera('greca', .2, lambda s: onda(s, .74, 1.42, n=10)); az = np.random.default_rng(9); fr = cantera('friso', .25, lambda s: s.op('MAXIMUM', s.paso(-.2, .35, s.op('SINE', s.mas(s.por(s.x, 9.), s.por(s.op('SINE', s.por(s.z, 14.)), 1.5)))), s.paso(6.72, 6.76, s.z)))
    O.torno(m, [(5.3, -.9), (5.45, -.1), (5.1, .02)], seg=32)
    for r, z0, z1, n in ((5.52, -.75, .12, 20), (5.24, 0, .42, 18), (3.92, .1, .70, 14)):
        O.torno(m, [(r-.3, z0), (r-.3, z1-.03), (.1, z1-.03)], seg=28)
        for k in range(n):
            if az.random() < .07 and r > 4: continue
            a0, a1 = 2*math.pi*k/n+.004, 2*math.pi*(k+1)/n-.004; R = r+.06*az.normal(); z = z1+.025*az.normal(); V = [(q*math.cos(a), q*math.sin(a), h_) for a in (a0, (a0+a1)/2, a1) for q in (r-.95, R) for h_ in (z0, z)]; O._o(m, V, [(0, 2, 3, 1), (8, 9, 11, 10), (0, 1, 5, 4), (4, 5, 9, 8), (2, 6, 7, 3), (6, 10, 11, 7), (1, 3, 7, 5), (5, 7, 11, 9), (0, 4, 6, 2), (4, 8, 10, 6)], .04)
    C = lambda x, y, **k: _columna(O, f, m, (x, y), .44, .42 if math.hypot(x, y) > 3.9 else .7, 4.7, **k)
    C(-3.1, 3.8); C(3.1, 3.8); C(-4.7, .6, corte=2.2, giro=(3, -4, 0)); C(4.6, 1.0); C(-3.9, -2.6, corte=.9); C(3.9, -2.7, corte=3.1, giro=(-3, 3, 0)); C(-1.05, 4.6, corte=3.6); C(4.55, -1.0, corte=.45)
    z = 6.18; O.caja(fr, (0, 3.8, z+.36), (7.6, .95, .74), (0, .8, 0), .05); O.caja(m, (0, 3.8, z+.80), (8.0, 1.15, .16), (0, .8, 0), .04); O.caja(m, (4.55, 2.5, z+.30), (.85, 3.4, .55), (4, 0, 9), .05) # dintel y arquitrabe lateral
    for s_ in (-1, 1): O.tabla(m, (s_*3.95, 3.8, z+.92), (s_*(.45 if s_ < 0 else 1.3), 3.8, z+2.0-(.0 if s_ < 0 else .28)), 1.05, .26, bis=.05)
    O._o(m, [(x, y, zz) for y in (3.45, 4.1) for x, zz in ((-3.3, z+.88), (2.4, z+.88), (1.0, z+1.5), (0, z+1.75), (-.5, z+1.72))], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 5, 6, 1), (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0)], .03)
    b = bronce('bronce', .75); B_ = [(-1.75, 0), (-1.2, .20), (-.3, .30), (.5, .20), (1.15, .02), (1.6, .26), (1.95, .34), (1.7, .06), (1.95, -.18), (1.55, -.10), (1.1, -.10), (.4, -.14), (-.4, -.20), (-1.3, -.17)]; k = len(B_); n0 = len(O.p); O._o(b, [(x*1.0, y, w*1.15) for y in (0, .10) for x, w in B_], [tuple(range(k)), tuple(range(k, 2*k))[::-1]]+[(i, (i+1) % k, (i+1) % k+k, i+k) for i in range(k)], .04); O.mueve(n0, Matrix.Translation((-.35, 3.33, z+1.20)))
    O.torno(m, [(1.22, .66), (1.25, .74), (1.12, .78)], seg=20, bis=.03); O.torno(gr, [(.86, .74), (.80, 1.08), (.86, 1.44)], seg=28); O.torno(m, [(.84, 1.42), (1.05, 1.50), (1.08, 1.60), (1.02, 1.66), (.62, 1.70), (.50, 1.86), (.30, 1.98)], seg=24)
    pe = Nd('perla'); O.bola(pe.fin(pe.mez(pe.paso(-.4, .9, pe.nz), (.42, .50, .50), (.86, .88, .84)), .12, .15, None, mugre=.05), (0, 0, 2.52), .56, 24)
    for k in range(4): a = k*math.pi/2+.78; O.tubo(b, [(.55*math.cos(a), .55*math.sin(a), 1.68), (.70*math.cos(a), .70*math.sin(a), 2.05), (.56*math.cos(a), .56*math.sin(a), 2.42)], [.09, .06, .03], 7, n=7)
    for p, g in (((-2.6, -3.9, .60), (90, 6, 40)), ((-4.0, 2.7, .72), (90, 0, 100))): O.cil(f, np.array(p)-np.array([math.cos(math.radians(g[2])), math.sin(math.radians(g[2])), .03])*.75, np.array(p)+np.array([math.cos(math.radians(g[2])), math.sin(math.radians(g[2])), .03])*.75, .43, .40, seg=20)
    O.fin(10500, 2048, erosion=(.10, .8, 2), jaula=.06, tam=640, dist=2., vistas=((35, 14), (90, 8), (0, 18)))
def tholos(): # templete redondo con la cúpula rota
    O = Obra('tholos'); m = piedra('losa', limo=.38, **CAL); f = cantera('fuste', .42, fuste); gr = cantera('greca', .2, lambda s: onda(s, 5.0, 5.7, n=26)); az = np.random.default_rng(4); R = 4.2; C = [(k, 2*math.pi*(k+.5)/8) for k in range(8)]
    for k, a in C: _columna(O, f, m, (R*math.cos(a), R*math.sin(a)), .36, -.15, 3.75, None if k not in (5, 6) else (1.6 if k == 5 else .5), (0, 0, math.degrees(a)))
    for k in range(8):
        if k in (4, 5, 6): continue
        a0, a1 = 2*math.pi*(k+.5)/8, 2*math.pi*(k+1.5)/8; n = 4
        for r0, r1, z0, z1, mt in ((R-.36, R+.36, 4.96, 5.72, gr), (R-.44, R+.56, 5.72, 5.92, m)):
            V = [(r*math.cos(a), r*math.sin(a), z) for a in np.linspace(a0, a1, n) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))]; O._o(mt, V, [(0, 1, 2, 3), tuple((n-1)*4+i for i in (3, 2, 1, 0))]+[(i*4+j, (i+1)*4+j, (i+1)*4+(j+1) % 4, i*4+(j+1) % 4) for i in range(n-1) for j in range(4)], .04)
    for k in range(7): # gajos de cúpula que quedaron en pie
        a = 2*math.pi*(k+.5)/12-.35; h_ = (1.0, 1.25, 1.3, 1.05, .85, .5, .25)[k]; O.malla(m, [[((R+.15)*math.cos(b)*math.cos(a+q), (R+.15)*math.cos(b)*math.sin(a+q), 5.9+(R-.9)*math.sin(b)) for q in np.linspace(-.255, .255, 4)] for b in np.linspace(0, h_, 6)], gr=.24, bis=.03)
    O.caja(m, (-2.6, -4.0, .15), (1.7, .7, .7), (12, 20, 50), .05); O.caja(gr, (-4.9, -2.2, .2), (1.4, .75, .7), (-10, 8, 100), .05); O.fin(9000, 2048, erosion=(.09, .8, 2), jaula=.06, tam=560, dist=2.)
def _espiral(s): # espirales y puntos labrados, como los petroglifos
    u, v = s.op('SUBTRACT', s.op('FRACT', s.mas(s.por(s.mas(s.x, s.por(s.y, .9)), .62), .5)), .5), s.op('SUBTRACT', s.op('FRACT', s.por(s.z, .70)), .5); d = s.op('SQRT', s.mas(s.por(u, u), s.por(v, v))); t = s.op('ARCTAN2', v, u); return s.op('MAXIMUM', s.paso(-.55, .1, s.op('SINE', s.mas(s.por(d, 62.), t))), s.paso(.40, .43, d))
def menhires(): # círculo de piedras labradas que envuelve al guardián por detrás
    O = Obra('menhires'); t = cantera('labrada', .34, _espiral, (.50, .44, .34), (.20, .17, .125)); az = np.random.default_rng(12); m = piedra('losa', limo=.4, **CAL)
    for k, a in enumerate(np.linspace(18, 162, 7)): # detrás (+y)
        a = math.radians(a); h_ = (2.7, 3.7, 5.0, 3.6, 5.05, 3.5, 2.9)[k]; w = .95+.12*az.normal(); c = np.array([4.5*math.cos(a), 4.5*math.sin(a), 0]); d = np.array([-math.sin(a), math.cos(a), 0]); n = np.array([math.cos(a), math.sin(a), 0]); L = []
        for z, q, g in ((-.8, 1.0, .34), (.5, 1.04, .36), (h_*.55, .96, .33), (h_*.86, .80, .27), (h_*.97, .52, .20), (h_, .22, .10)): L.append([c+np.array([0, 0, z])+n*.10*z*(.5 if k % 2 else -.35)+d*(w*q*math.cos(b)*.62)+n*(g*np.sign(math.sin(b))*abs(math.sin(b))**.45) for b in np.linspace(0, 2*math.pi, 12, endpoint=False)])
        O.malla(t, L, True, True, suave=True)
        if k in (2, 4): O.caja(m, c*.72+np.array([0, 0, .08]), (.9, .6, .34), (6, 4, 40*k), .05)
    O.caja(t, (0, 4.12, 5.26), (5.0, .80, .56), (0, .8, 0), .06); O.fin(5200, 2048, erosion=(.14, .9, 2), jaula=.07, tam=560, dist=2.)
def costillas(): # un paseo de costillas y vértebras de ballena
    O = Obra('costillas'); s = Nd('hueso'); g = s.ruido(1.4, 8, None, .62); c = s.mez(s.paso(.35, .7, g), (.40, .36, .27), (.66, .62, .52)); po = s.paso(.55, .62, s.ruido(24., 4)); k = s.por(s.paso(.50, .66, s.mas(s.ruido(1.5, 7), s.por(s.nz, .15))), .75); c = s.mez(k, c, s.mez(s.ruido(8.), (.055, .062, .025), (.19, .17, .085))); h = s.fin(c, .82, 0., s.mas(s.por(po, -.5), s.por(s.ruido(1., 6, s.coord((9, 9, 1.4))), .5)), .7, .03, .7); az = np.random.default_rng(6)
    for i in range(7):
        y = -6.4+2.15*i; R = 3.1+1.9*math.sin((i+.7)/7.2*math.pi)
        for sg in (-1, 1):
            if (i, sg) in ((1, 1), (5, -1)): fin = .45
            else: fin = 1.
            A = [(sg*(R*(1.02*math.sin(b)+.12)), y+.55*math.sin(b*1.3)*.8, -.7+(R*1.32+.7)*(1-math.cos(b))/2*1.0) for b in np.linspace(.05, math.pi*(.18+.80*fin), 9)]; O.tubo(h, A[:: 1], [.10, .19, .24, .25, .24, .22, .20, .17, .13] if fin == 1 else [.10, .19, .24, .23, .20, .16, .12, .10, .06], 9, n=20)
    for i in range(15): # espinazo sobre la punta de las costillas
        y = -7.4+1.06*i; u = max(0., min(7.2, (y+6.4)/2.15+.7)); z = (3.1+1.9*math.sin(u/7.2*math.pi))*1.32+.18-.25*max(0, abs(y)-6)**1.3
        if i in (4, 11): y, z, x = y, .15, 1.9*(1 if i == 4 else -1.2)
        else: x = .05*az.normal()
        n0 = len(O.p); O.torno(h, [(.10, -.47), (.38, -.46), (.30, -.14), (.30, .14), (.38, .46), (.10, .47)], (0, 0, 0), 12, (0, 1, 0)); O.caja(h, (0, .06, .52), (.13, .40, .72), (14, 0, 0), .05); [O.caja(h, (q*.60, 0, .04), (.76, .32, .13), (0, q*8, 0), .05) for q in (-1, 1)]; O.mueve(n0, Matrix.Translation((x, y, z))@Matrix.Rotation(math.radians(3*az.normal() if z > 1 else 70), 4, 'Y'))
    O.fin(7000, 2048, erosion=(.07, .6, 1), jaula=.06, tam=560, dist=2.)
def _campana(O, mat, c, r, badajo): # perfil de campana colgada; c = argolla
    h_ = r*1.95; P = [(r*1.02, -h_), (r*1.0, -h_+.05*r), (r*.84, -h_+.42*r), (r*.68, -h_*.52), (r*.60, -h_*.24), (r*.50, -h_*.10), (r*.26, -h_*.03), (r*.06, 0)]; O.torno(mat, P, c, 24); O.torno(mat, [(r*.93, -h_+.01), (r*.74, -h_+.42*r), (r*.5, -h_*.3), (r*.05, -h_*.2)], c, 16); O.torno(mat, [(r*1.05, -h_+.02), (r*1.09, -h_+.06), (r*1.04, -h_+.10)], c, 24); O.torno(mat, [(r*.70, -h_*.50), (r*.735, -h_*.47), (r*.69, -h_*.44)], c, 24); O.tubo(mat, [np.array(c)+(0, 0, -h_*.2), np.array(c)+(0, 0, -h_*1.04)], [.018, .03], 6); O.bola(badajo, np.array(c)+(0, 0, -h_*1.05), r*.17, 10); O.tubo(mat, [np.array(c)+(-r*.2, 0, -.02), np.array(c)+(-r*.15, 0, r*.28), np.array(c)+(r*.15, 0, r*.28), np.array(c)+(r*.2, 0, -.02)], r*.07, 6, n=9)
def campana(): # una sola campana: el reto cuelga cinco de distinto tamaño y las mueve
    O = Obra('campana'); _campana(O, bronce('bronce', .42, .2), (0, 0, -.28), .62, metal('hierro', None, oxido=1.)); O.fin(1100, 1024, tam=400, jaula=.02)
def campanas(): # el pórtico del que cuelgan
    O = Obra('campanas'); m = piedra('losa', limo=.40, **CAL); f = cantera('fuste', .42, fuste); v = madera('viga', 'x', (.21, .15, .095), (.062, .040, .025), .3, .8, .5); hi = metal('hierro', None, oxido=1., limo=.3); az = np.random.default_rng(8)
    for x in (-5.0, 5.0): _columna(O, f, m, (x, 0), .46, -.25, 4.1); O.caja(m, (x, 0, 5.05), (1.15, 1.05, .40), (0, 0, 4), .05)
    O.caja(v, (0, 0, 5.42), (11.6, .46, .50), bis=.05); O.caja(v, (0, 0, 5.80), (8.6, .30, .26), bis=.04)
    for x in (-5, 5): O.tabla(v, (x-.0, 0, 4.2), (x-1.3*np.sign(x), 0, 5.22), .24, .24)
    for x in (-3.4, -1.7, 0, 1.7, 3.4): O.torno(hi, [(.10, 0), (.10, .05)], (x, 0, 5.12), 8); O.tubo(hi, [(x+.12*math.cos(a), 0, 5.02+.12*math.sin(a)) for a in np.linspace(0, 2*math.pi, 10, endpoint=False)], .028, 6, cerrado=True); O.caja(hi, (x, 0, 5.42), (.12, .50, .54), bis=.01)
    for k in range(9): O.caja(m, (-4.4+1.1*k, .05*az.normal(), -.02), (1.04, 2.3+.2*az.normal(), .26), (0, 0, 2*az.normal()), .04)
    O.fin(4200, 1024, erosion=(.05, .6, 1), jaula=.05, tam=560, dist=1.6)
def aro(): # portal de carrera: aro de red de acuicultura con flotadores
    O = Obra('aro'); ac = metal('acero', (.62, .30, .02), .22, .7, limo=.15); fl = liso('flotador', (.66, .13, .03), .5); bl = liso('blanco', (.66, .65, .60), .55); cu = cuerda('cabo', (.30, .27, .19)); R = 2.35; P = lambda r, n: [(r*math.cos(a), 0, r*math.sin(a)) for a in np.linspace(0, 2*math.pi, n, endpoint=False)]
    O.tubo(ac, P(R, 40), .085, 9, cerrado=True)
    for k in range(12): a = 2*math.pi*k/12; d = np.array([math.cos(a), 0, math.sin(a)]); t = np.array([-math.sin(a), 0, math.cos(a)]); O.torno(fl if k % 2 else bl, [(.03, -.30), (.13, -.24), (.17, -.10), (.17, .10), (.13, .24), (.03, .30)], d*(R+.02), 12, t)
    for k in range(12): a = 2*math.pi*(k+.5)/12; O.tubo(cu, [np.array([math.cos(a), 0, math.sin(a)])*R+.105*(np.array([math.cos(a), 0, math.sin(a)])*math.cos(b)+np.array([0, 1, 0])*math.sin(b)) for b in np.linspace(0, 2*math.pi, 8, endpoint=False)], .022, 5, cerrado=True)
    O.fin(2600, 1024, jaula=.015, tam=400)
def altar_luz(): # disco de espejos sobre una esfera armilar: el reto de los espejos
    O = Obra('altar_luz'); m = piedra('losa', limo=.36, **CAL); g = cantera('greca', .2, lambda s: onda(s, .55, 1.15, n=14)); b = bronce('bronce', .45, .2); es = liso('espejo', (.70, .76, .78), .06, .9, .15, .1, 0.); az = np.random.default_rng(3); o = bronce('oro', .12, .1)
    O.torno(m, [(2.5, -.3), (2.5, .22), (2.42, .26), (2.0, .27), (2.0, .52), (1.92, .56)], seg=30, bis=.03); O.torno(g, [(1.45, .52), (1.45, 1.18)], seg=36); O.torno(m, [(1.40, 1.14), (1.62, 1.20), (1.64, 1.30), (1.56, 1.36), (.05, 1.36)], seg=30)
    c = np.array([0, 0, 3.05]); E = lambda R, u, w: [c+R*(np.array(u)*math.cos(a)+np.array(w)*math.sin(a)) for a in np.linspace(0, 2*math.pi, 36, endpoint=False)]; O.tubo(b, [(0, 0, 1.3), (0, 0, 1.62)], [.34, .16], 12)
    for R, u, w, r in ((1.42, (1, 0, 0), (0, 0, 1), .060), (1.32, (1, 0, 0), (0, .92, .39), .050), (1.22, (.35, .94, 0), (0, 0, 1), .045), (1.36, (0, 1, 0), (.42, 0, .91), .045)): O.tubo(b, E(R, u, w), r, 7, cerrado=True)
    O.bola(o, c, .34, 20); O.tubo(b, [c-(.62, 0, 1.55), c+(.62, 0, 1.55)], .035, 7)
    for k in range(6): a = 2*math.pi*(k+.5)/6; d = np.array([math.cos(a), math.sin(a), 0]); p = d*2.12+np.array([0, 0, .27]); O.tubo(b, [p, p+(0, 0, 1.05)], [.09, .05], 8); n = -d*.9+np.array([0, 0, .42]); n /= np.linalg.norm(n); O.torno(b, [(.43, -.06), (.47, 0), (.43, .05)], p+(0, 0, 1.45), 22, n); O.torno(es, [(.40, .03), (.40, .055)], p+(0, 0, 1.45), 22, n)
    O.fin(5600, 2048, jaula=.03, tam=520)
def _ph(nom, ph, mat, tris, M, extra=None, tex=1024, **k): O = Obra(nom); O.ph(ph, M, mat=mat); extra(O) if extra else None; O.fin(tris, tex, **k)
def _estatua(nom, ph, largo, z): # bronce de Poly Haven sobre su peana de piedra
    def f():
        O = Obra(nom); b = bronce('bronce', .55, .35); r = O.ph(ph, mat=b); P = np.concatenate([np.array([v.co for v in o.data.vertices]) for o in r]); a, c = P.min(0), P.max(0); k = largo/float((c-a).max()); M = Matrix.Scale(k, 4)@Matrix.Translation(-Vector(((a+c)/2)*[1, 1, 0]+a*[0, 0, 1])); O.mueve(0, Matrix.Translation((0, 0, z))@M); print('>> estatua', nom, ((c-a)*k).round(2)); m = piedra('peana', limo=.3, **CAL); q = (c-a)*k; O.caja(m, (0, 0, .08), (q[0]*.62+1.1, q[1]*.62+1.1, .56), bis=.05); O.caja(m, (0, 0, z*.5+.16), (q[0]*.42+.55, q[1]*.42+.55, z-.30), bis=.04); O.caja(m, (0, 0, z-.02), (q[0]*.42+.80, q[1]*.42+.80, .20), bis=.04); O.fin(5200, 1024, jaula=.02, tam=460)
    return f
estatua_ballena, estatua_tiburon, estatua_raya = _estatua('estatua_ballena', 'bronze_whale_statue', 4.6, 1.5), _estatua('estatua_tiburon', 'bronze_shark_statue', 3.6, 1.3), _estatua('estatua_raya', 'bronze_ray_statue', 3.4, 1.3)
def busto(): # coloso caído: cabeza de mármol medio enterrada
    ma = cantera('marmol', .42, None, (.74, .72, .66), (.40, .37, .31)); O = Obra('busto'); r = O.ph('marble_bust_01', mat=ma); P = np.concatenate([np.array([v.co for v in o.data.vertices]) for o in r]); a, c = P.min(0), P.max(0); k = 5.6/float((c-a)[2]); O.mueve(0, Matrix.Translation((0, 0, -.9))@Matrix.Rotation(math.radians(-24), 4, 'Y')@Matrix.Rotation(math.radians(12), 4, 'X')@Matrix.Scale(k, 4)@Matrix.Translation(-Vector(((a+c)/2)*[1, 1, 0]+a*[0, 0, 1]))); O.fin(5200, 2048, erosion=(.06, .6, 0), jaula=.05, tam=460)
def pato(): # el patito perdido de un cargamento, ahora gigante y con corona
    s = Nd('hule'); c = s.mez(s.ruido(1.2, 5), (.62, .37, .010), (.80, .54, .030)); c = s.mez(s.paso(.50, .56, s.ruido(5., 9, None, .7)), c, s.mult(c, (.80, .74, .62))); al = s.por(s.paso(.40, .60, s.mas(s.ruido(1.1, 8, None, .62), s.por(s.z, -.10))), .85); c = s.mez(al, c, s.mez(s.ruido(7.), (.050, .058, .020), (.17, .16, .070))); hu = s.fin(c, s.mas(.30, s.por(al, .5)), 0., s.ruido(3., 6), .25, .03, .5); O = Obra('pato'); r = O.ph('rubber_duck_toy', mat=hu); P = np.concatenate([np.array([v.co for v in o.data.vertices]) for o in r]); a, b = P.min(0), P.max(0); k = 4.0/float((b-a)[2]); O.mueve(0, Matrix.Translation((0, .1, -.05))@Matrix.Scale(k, 4)@Matrix.Translation(-Vector(((a+b)/2)*[1, 1, 0]+a*[0, 0, 1])))
    bvh = __import__('mathutils').bvhtree.BVHTree.FromPolygons([tuple(v.co) for v in r[0].data.vertices], [tuple(p.vertices) for p in r[0].data.polygons])
    for sx in (-1, 1): q, n, _, _ = bvh.ray_cast(Vector((sx*3, -1.15, 3.35)), Vector((-sx, .10, 0))); O.bola(liso('ojo', (.010, .010, .012), .08, 0, 0), q, (.10, .17, .20), 14); O.bola(liso('brillo', (.9, .9, .88), .2, 0, 0), q+Vector((sx*.075, -.05, .07)), .045, 8)
    o_ = bronce('oro', .18, .1); z = 3.86; O.torno(o_, [(.46, z), (.50, z+.03), (.50, z+.16), (.46, z+.19)], (0, -.55, 0), 18); [O._cono(o_, [(np.array([.48*math.cos(a), -.55+.48*math.sin(a), z+.16]), .10), (np.array([.55*math.cos(a), -.55+.55*math.sin(a), z+.52]), .02)], 6, 0) for a in np.linspace(0, 2*math.pi, 8, endpoint=False)]; [O.bola(liso('gema', (.45, .02, .05), .15, 0, 0), (.505*math.cos(a), -.55+.505*math.sin(a), z+.10), .05, 8) for a in np.linspace(.2, 6.4, 6, endpoint=False)]; O.fin(3600, 1024, jaula=.03, tam=460)
def arcade(): # la maquinita: mueble gastado, vinil despegado, cinescopio y monedero oxidado
    O = Obra('arcade'); s = Nd('mueble'); base = s.mez(s.paso(.02, .03, s.op('ABSOLUTE', s.op('SUBTRACT', s.op('FRACT', s.por(s.mas(s.z, s.por(s.y, .8)), 1.6)), .5))), (.55, .13, .28), (.035, .030, .16)); ola = s.paso(.03, .0, s.op('SUBTRACT', s.z, s.mas(.55, s.por(s.op('SINE', s.por(s.y, 11.)), .06)))); base = s.mez(ola, base, (.02, .20, .26)); mu = madera('aglomerado', 'z', (.33, .24, .15), (.14, .09, .05), .1, .6); d = _des(s); c = s.mez(d, base, s.mez(s.ruido(20.), (.13, .085, .05), (.32, .23, .14))); c = s.mez(s.por(s.paso(.50, .66, s.ruido(2.6, 7)), .5), c, (.07, .075, .035)); lat = s.fin(c, .45, 0., s.por(d, -1.), .4, .006, .6); ne = liso('negro', (.018, .018, .020), .5); me = metal('moneda', None, oxido=.85); ro = liso('rojo', (.45, .025, .02), .25); am = liso('amarillo', (.62, .38, .03), .25); az_ = liso('azul', (.03, .14, .42), .25); t = Nd('tubo'); px = t.op('FLOOR', t.por(t.x, 26.)); pz = t.op('FLOOR', t.por(t.z, 26.)); e = t.paso(.60, .62, t.op('FRACT', t.por(t.op('SINE', t.mas(t.por(px, 12.98), t.por(pz, 78.2))), 4375.5))); sc = t.mas(.75, t.por(t.op('SINE', t.por(t.z, 620.)), .25)); pan = t.fin(t.mult(t.mez(t.paso(1.35, 1.12, t.z), t.mez(e, (.004, .03, .06), (.03, .32, .36)), (.40, .30, .05)), t.gris(sc)), .08, 0, None, mugre=.2); mq = Nd('marquesina'); marq = mq.fin(mq.mez(mq.paso(1.72, 1.86, mq.z), (.70, .30, .04), (.62, .06, .16)), .25, 0, None, mugre=.2)
    L = [(-.42, 0), (-.42, .72), (-.50, .92), (-.46, 1.0), (-.18, 1.10), (-.08, 1.52), (-.30, 1.62), (-.32, 1.92), (.42, 1.92), (.42, 0)]; k = len(L)
    for sx in (-1, 1): O._o(lat, [(sx*x, y, z) for x in (.44, .475) for y, z in L], [tuple(range(k)), tuple(range(k, 2*k))[::-1]]+[(i, (i+1) % k, (i+1) % k+k, i+k) for i in range(k)], .006)
    P = lambda i, j, m, d_=.02: O._o(m, [(x, y+d_, z) for x in (-.44, .44) for y, z in (L[i], L[j])]+[(x, y+d_+.02, z+.001) for x in (-.44, .44) for y, z in (L[i], L[j])], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6)], 0)
    P(0, 1, lat); P(1, 2, ne); P(3, 4, ne); P(4, 5, ne); P(5, 6, ne); P(6, 7, marq); O.caja(ne, (0, .06, 1.90), (.88, .72, .03)); O.caja(mu, (0, .41, .96), (.88, .02, 1.88)); O.caja(ne, (0, -.48, .96), (.88, .05, .09), bis=.01)
    n0 = len(O.p); O.malla(pan, [[(x, .045*(x/.36)**2+.035*(z/.25)**2-.05, z) for x in np.linspace(-.33, .33, 7)] for z in np.linspace(-.20, .20, 5)]); O.mueve(n0, Matrix.Translation((0, -.115, 1.31))@Matrix.Rotation(math.radians(-13), 4, 'X'))
    O.texto(liso('letra', (.85, .82, .70), .4), 'MAREA', (0, -.335, 1.775), .19, (90+4, 0, 0), .008); O.tubo(ne, [(-.22, -.32, 1.05), (-.22, -.34, 1.16)], .012, 6); O.bola(ro, (-.22, -.342, 1.18), .034, 12); [O.torno(m, [(.026, 0), (.026, .02), (.018, .026)], (x, -.32+.02*(i % 2), 1.052), 12, (0, -.3, .95)) for i, (x, m) in enumerate(((.02, ro), (.11, am), (.20, az_), (.29, ro)))]; O.caja(me, (0, -.41, .40), (.34, .02, .40), bis=.006); [O.caja(ne, (x, -.424, .47), (.012, .01, .055), bis=0) for x in (-.07, .07)]; O.torno(me, [(.018, 0), (.018, .012)], (0, -.42, .36), 10, (0, -1, 0)); O.fin(2400, 1024, jaula=.012, tam=400, dist=.4)
from obra import _desgaste
def _des(s): return _desgaste(s, .24, .6, 7.)
if __name__ == '__main__': correr(globals())
