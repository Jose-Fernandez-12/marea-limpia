"""Construcciones de las islas y objetos grandes del puerto. Uso: RECURSOS=... blender -b -P blender/construcciones_real.py -- faro taller muelle isla_palma canasta jaula trampa_anillos mensaje"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *
from obra import _curva
from barcos_real import baranda
from realista import Tiras, tejido, ruido2, normal2
V3 = ((35, 14), (90, 6), (180, 14))
def _faro_pintura(s): # franjas rojas y blancas encaladas, con el rojo deslavado
    f = s.op('FRACT', s.op('DIVIDE', s.mas(s.z, .15), 4.1)); return s.mez(s.paso(.495, .505, f), (.36, .040, .028), (.66, .64, .58))
def faro():
    O = Obra('faro'); s = Nd('torre'); base = _faro_pintura(s); ye = s.foto('weathered_peeling_timber', .3); ru = s.ruido(1.1, 8, s.coord((1, 1, .35)), .65); c = s.mult(base, s.gris(s.mas(.66, s.por(ru, .62)))); d = s.paso(-.02, .03, s.op('SUBTRACT', .37, s.ruido(2.3, 9, None, .68))); pi = s.foto('castle_wall_slates', .35); c = s.mez(d, c, pi); esc = s.por(s.paso(.55, .76, s.ruido(1., 6, s.coord((3.4, 3.4, .30)), .6)), .55); c = s.mez(esc, c, s.mult(c, (.55, .46, .36))); torre = s.fin(c, .85, 0., s.mas(s.por(d, -.6), s.por(s.ruido(14., 5), .25)), .7, .03, .5)
    pie = piedra('piedra', 'seaworn_sandstone_brick', .35, (.85, .83, .78), .25); hie = metal('hierro', (.030, .036, .040), .28, .7); rojo = metal('rojo', (.33, .035, .025), .3, .7); vi = vidrio('vidrio', (.10, .13, .13)); ma = pintada('puerta', (.030, .12, .16), 'z', .45); luz = liso('lente', (.95, .82, .48), .2, 0, 0., .05); bl = pintada('marco', (.55, .54, .48), 'z', .4); ch = metal('chapa', None, oxido=.8)
    O.torno(pie, [(2.28, -.28), (2.30, .05), (2.26, .18), (1.92, .20), (1.90, .42), (1.86, .46), (1.74, .48)], seg=24, bis=.03); P = [(1.72, .44), (1.60, 1.3), (1.47, 3.0), (1.36, 5.0), (1.27, 7.0), (1.22, 8.6), (1.20, 9.05)]; O.torno(torre, P, seg=28)
    r_ = lambda z: float(np.interp(z, [p[1] for p in P], [p[0] for p in P]))
    O.torno(pie, [(1.22, 8.95), (1.34, 9.02), (1.40, 9.12), (1.58, 9.22), (1.60, 9.34), (.9, 9.35)], seg=28, bis=.02)
    for k in range(14): a = 2*math.pi*k/14; d = np.array([math.cos(a), math.sin(a), 0]); O.tubo(hie, [d*1.26+(0, 0, 8.72), d*1.62+(0, 0, 9.20)], .035, 5)
    R = [np.array([1.52*math.cos(a), 1.52*math.sin(a), 9.35]) for a in np.linspace(0, 2*math.pi, 20, endpoint=False)]
    for h_ in (.34, .66, .98): O.tubo(hie, [p+(0, 0, h_) for p in R], .022 if h_ < .9 else .030, 5, cerrado=True)
    for p in R[::1]: O.tubo(hie, [p, p+(0, 0, .98)], .020, 5)
    O.torno(rojo, [(.95, 9.34), (.95, 9.95), (.99, 9.97), (.99, 10.03)], seg=16, bis=.01); O.torno(vi, [(.88, 10.0), (.88, 11.35)], seg=16)
    for k in range(8): a = 2*math.pi*(k+.5)/8; O.tubo(hie, [(.90*math.cos(a), .90*math.sin(a), 10.0), (.90*math.cos(a), .90*math.sin(a), 11.4)], .030, 5)
    O.tubo(hie, [(.90*math.cos(a), .90*math.sin(a), 10.68) for a in np.linspace(0, 2*math.pi, 16, endpoint=False)], .022, 5, cerrado=True)
    O.torno(luz, [(.12, 10.15), (.40, 10.35), (.50, 10.68), (.40, 11.0), (.12, 11.2)], seg=12); O.torno(rojo, [(1.10, 11.32), (1.12, 11.40), (.98, 11.55), (.62, 11.95), (.24, 12.2), (.16, 12.25), (.16, 12.32), (.22, 12.42), (.16, 12.52), (.03, 12.55), (.015, 12.95), (.002, 12.97)], seg=16)
    # puerta con marco de piedra, escalones, farol y ventanas en espiral
    y = -r_(1.2); O.caja(pie, (0, y+.05, 1.32), (1.26, .50, 1.95), bis=.03); O.caja(pie, (0, y+.02, 2.38), (1.50, .62, .22), bis=.03); O.caja(ma, (0, y-.20, 1.26), (.84, .06, 1.72)); [O.caja(ch, (0, y-.24, z), (.80, .02, .06)) for z in (.75, 1.8)]; O.bola(ch, (.30, y-.27, 1.22), .04, 8)
    for k in range(3): O.caja(pie, (0, -1.98-.24*k+.0, .34-.15*k), (1.4+.12*k, .34, .16), bis=.02)
    O.tubo(hie, [(.82, y-.02, 2.1), (.82, y-.30, 2.2), (.82, y-.32, 2.05)], .018, 5); O.torno(luz, [(.03, 0), (.075, -.06), (.06, -.2), (.02, -.24)], (.82, y-.32, 2.06), 8)
    for z, a in ((3.4, -80), (4.9, -20), (6.3, 40), (7.6, -95), (3.6, 100), (5.4, 160)):
        a = math.radians(a); r = r_(z); n0 = len(O.p); O.caja(pie, (r, 0, z), (.16, .62, .92), bis=.02); O.caja(vi, (r+.065, 0, z+.02), (.05, .40, .66), bis=0); O.caja(bl, (r+.09, 0, z+.02), (.04, .035, .66)); O.caja(bl, (r+.09, 0, z+.10), (.04, .40, .035)); O.caja(pie, (r+.05, 0, z-.44), (.26, .74, .09), bis=.02); O.mueve(n0, Matrix.Rotation(a, 4, 'Z'))
    O.fin(6500, 2048, vistas=V3, tam=640, dist=1.6)
def taller():
    O = Obra('taller'); piso = madera('piso', 'y', (.28, .20, .125), (.10, .065, .040), .6, .8); ver = pintada('verde', (.045, .20, .185), 'z', .42, .6); ver2 = pintada('verde2', (.045, .20, .185), 'z', .55, .6); viga = madera('viga', 'z', (.26, .175, .10), (.085, .052, .030), .5, .7); vigx = madera('vigx', 'x', (.26, .175, .10), (.085, .052, .030), .4, .7); vigy = madera('vigy', 'y', (.26, .175, .10), (.085, .052, .030), .4, .7); ro = pintada('rojo', (.30, .050, .030), 'z', .4); te = lamina_acanalada('techo', (.33, .36, .36), .42, .9, 'y', .16); me = metal('metal', (.30, .32, .33), .3, .6); ox = metal('oxido', None, oxido=.9); am = metal('amarillo', (.55, .30, .02), .35, .7); cu = cuerda('cabo'); go = liso('goma', (.022, .022, .024), .85); az = liso('azul', (.03, .16, .30), .5); bl = pintada('letrero', (.62, .58, .48), 'x', .30); na = liso('naranja', (.62, .16, .03), .55); let = liso('letra', (.035, .10, .12), .6); vi = vidrio('vidrio'); luz = liso('foco', (.95, .85, .55), .3, 0, 0.); boy = [liso('boya'+str(i), c, .6) for i, c in enumerate(((.50, .06, .03), (.62, .58, .50), (.05, .20, .34), (.60, .33, .03)))]
    for x in (-2.2, 0, 2.2):
        for y in (-1.5, 1.45): O.caja(viga, (x, y, .02), (.20, .20, .42))
    for i in range(23): O.caja(piso, (-2.42+.22*i, 0, .24), (.205, 3.45+.05*((i*7) % 3), .055), (0, 0, .25*((i*5) % 3-1)))
    O.caja(vigx, (0, -1.72, .16), (4.9, .07, .16)); O.caja(viga, (0, -1.98, .09), (1.5, .34, .09))
    z0, z1 = .27, 2.55
    for i in range(20): x = -1.96+.206*i; O.caja(ver, (x, 1.22, (z0+z1+.62*(1-abs(x)/2.05))/2), (.197, .045, z1-z0+.62*(1-abs(x)/2.05)), (0, 0, .4*((i*3) % 3-1)))
    for sx in (-1, 1):
        for i in range(7): O.caja(ver2, (sx*2.03, 1.12-.205*i, (z0+z1)/2-.0), (.045, .197, z1-z0-.05*((i*5) % 2)))
        for y in (1.18, -.22): O.caja(viga, (sx*2.03, y, (z0+z1)/2), (.13, .13, z1-z0))
        O.caja(viga, (sx*2.18, -1.55, 1.42), (.14, .14, 2.4)); O.tabla(vigx, (sx*2.18, -1.55, 2.05), (sx*1.68, -1.55, 2.58), .08, .08); O.caja(vigy, (sx*2.12, -.15, 2.60), (.12, 3.4, .14))
    for y in (-1.55, -.2, 1.2): O.caja(vigx, (0, y, 2.64), (4.5, .12, .13)); O.tabla(vigx, (-2.42, y, 2.58), (0, y, 3.62), .09, .12); O.tabla(vigx, (2.42, y, 2.58), (0, y, 3.62), .09, .12); O.caja(viga, (0, y, 3.1), (.10, .10, .95))
    for sx in (-1, 1): # techo de lámina con hojas traslapadas y aleros desiguales
        for i in range(4): y = -1.75+.98*i; e = .10*((i*3+sx) % 3)-.06; O.malla(te, [[(sx*(0+t*(2.72+e)), y+q-.02*sx, 3.72-t*(2.72+e)*.43+.012*(i % 2)) for q in np.linspace(0, 1.02, 2)] for t in np.linspace(0, 1, 5)], gr=.025, suave=False)
    O.tubo(me, [(0, -1.8, 3.73), (0, 2.18, 3.73)], .06, 6)
    # mostrador, herramienta colgada y repisas
    O.caja(piso, (0, -.86, 1.12), (3.5, .62, .07), bis=.012); [O.caja(ro, (-1.6+.2*i, -.72, .69), (.19, .04, .82)) for i in range(17)]; [O.caja(viga, (x, -.86, .69), (.10, .50, .82)) for x in (-1.66, 1.66)]
    for z in (1.42, 1.98): O.caja(vigx, (0, 1.05, z), (3.6, .30, .045))
    az_ = np.random.default_rng(3)
    for z in (1.445, 2.005):
        for x in np.arange(-1.6, 1.7, .30):
            q = az_.integers(5); h_ = .16+.16*az_.random(); m = [me, am, az, ro, ox, boy[1]][az_.integers(6)]
            if q < 2: O.torno(m, [(.085, 0), (.09, .01), (.09, h_), (.05, h_+.03), (.04, h_+.05)], (x, 1.05, z), 9)
            elif q < 4: O.caja(m, (x, 1.05, z+h_/2), (.24, .22, h_), (0, 0, 20*az_.random()-10), .012)
            else: O.bola(m, (x, 1.05, z+.10), .10, 8)
    for i, x in enumerate(np.arange(-1.5, 1.6, .38)): # herramienta en la pared
        L = .42+.10*((i*7) % 3); O.caja(viga if i % 2 else go, (x, 1.17, .98), (.05, .04, L*.6), bis=.01); O.caja(me if i % 3 else ox, (x, 1.17, .98-L*.45), (.16 if i % 2 else .06, .035, .12), bis=.01)
    O.caja(am, (-1.15, -.86, 1.27), (.42, .26, .22), (0, 0, 14), .02); O.tubo(me, [(-1.28, -.83, 1.38), (-1.28, -.83, 1.46), (-1.02, -.89, 1.46), (-1.02, -.89, 1.38)], .014, 5); O.torno(me, [(.09, 0), (.10, .02), (.10, .16), (.085, .16)], (.95, -.80, 1.155), 10); [O.tubo(me if k % 2 else viga, [(.95, -.80, 1.2), (.95+.06*math.cos(k*2.1), -.80+.06*math.sin(k*2.1), 1.48+.04*(k % 3))], .013, 5) for k in range(5)]
    O.torno(ro, [(.055, 0), (.06, .01), (.06, .10), (.045, .10)], (.35, -.98, 1.155), 10); O.caja(ox, (1.38, -.90, 1.20), (.30, .20, .09), (0, 0, -20), .02); O.cil(ox, (1.38, -.98, 1.30), (1.38, -.62, 1.30), .055, seg=8)
    # letrero, farol, redes, boyas, salvavidas, cajas
    O.caja(bl, (0, -1.68, 2.62), (2.05, .05, .50), bis=.015); O.texto(let, 'TALLER DE INÉS', (0, -1.712, 2.64), .235, (90, 0, 0), .014); [O.tubo(cu, [(x, -1.66, 2.86), (x, -1.60, 3.12)], .012, 5) for x in (-.85, .85)]
    O.tubo(ox, [(1.45, -1.55, 2.56), (1.45, -1.55, 2.38)], .008, 4); O.torno(ox, [(.03, 0), (.09, -.04), (.10, -.06), (.02, -.05)], (1.45, -1.55, 2.38), 10); O.torno(luz, [(.05, -.05), (.065, -.13), (.05, -.20), (.01, -.22)], (1.45, -1.55, 2.38), 8)
    red = liso('red', (.10, .20, .17), .95)
    for i in range(9): O.tubo(red, [(-2.10, -1.42+.165*i, 2.52-.06*math.sin(i*1.1)), (-2.13, -1.40+.16*i+.03*math.sin(i), 1.85-.12*math.sin(i*.5)), (-2.15, -1.38+.15*i, 1.10+.22*math.cos(i*.8))], .010, 4, n=5)
    for j in range(7): O.tubo(red, [(-2.115-.02*math.sin(j), -1.42+.165*i, 2.45-.20*j-.10*math.sin(i*.39)) for i in range(0, 9, 2)], .010, 4)
    for k, (y, z) in enumerate(((-1.1, 2.0), (-.75, 1.75), (-.45, 2.05), (-.95, 1.4))): O.torno(boy[k % 4], [(.02, .16), (.075, .10), (.09, 0), (.075, -.10), (.02, -.16)], (-2.24, y, z), 10); O.tubo(cu, [(-2.24, y, z+.16), (-2.16, y, z+.45)], .009, 4)
    P = [np.array((2.10+.02, .45+.30*math.cos(a), 1.55+.30*math.sin(a))) for a in np.linspace(0, 2*math.pi, 20, endpoint=False)]; [O.tubo(na if (i//5) % 2 else boy[1], [P[(i+j) % 20] for j in range(6)], .068, 7) for i in range(0, 20, 5)]
    for c, m, g in (((2.62, .35, .33), (.72, .62, .60), 8), ((2.72, .30, .88), (.55, .50, .46), -14), ((2.58, -.55, .27), (.60, .55, .48), 22)): # cajas de listones
        n0 = len(O.p); [O.caja(piso, (0, s_*m[1]/2, -m[2]/2+m[2]*(j+.5)/4), (m[0], .025, m[2]/4-.02)) for s_ in (-1, 1) for j in range(4)]; [O.caja(piso, (s_*m[0]/2, 0, -m[2]/2+m[2]*(j+.5)/4), (.025, m[1], m[2]/4-.02)) for s_ in (-1, 1) for j in range(4)]; O.caja(piso, (0, 0, m[2]/2-.02), (m[0], m[1], .03)); O.mueve(n0, Matrix.Translation(c)@Matrix.Rotation(math.radians(g), 4, 'Z'))
    for k in range(4): O.tubo(cu, [((.28-.02*k)*math.cos(a)-2.05, (.28-.02*k)*math.sin(a)-1.42+.0, .30+.055*k) for a in np.linspace(0, 2*math.pi, 14, endpoint=False)], .034, 6, cerrado=True)
    O.torno(az, [(.27, 0), (.29, .02), (.29, .30), (.30, .32), (.29, .34), (.29, .82), (.27, .84), (.24, .82)], (2.55, 1.15, 0), 14); O.fin(10500, 2048, vistas=((25, 10), (90, 8), (160, 14)), tam=720, dist=1.2)
def muelle():
    O = Obra('muelle'); tab = madera('tabla', 'x', (.30, .235, .165), (.10, .070, .046), .75, .7); vi = madera('viga', 'y', (.22, .155, .10), (.075, .048, .030), .5, .7); s_ = dict(claro=(.21, .15, .098), oscuro=(.060, .038, .024)); pal = madera('pilote', 'z', gris=.45, mugre=.8, limo=0., capa=lambda s, c: s.mez(s.paso(-.15, -.55, s.mas(s.z, s.por(s.ruido(5.), .5))), c, s.mez(s.ruido(16., 6), (.030, .034, .015), (.17, .16, .095))), **s_); cu = cuerda('cabo'); go = liso('goma', (.022, .022, .024), .85); ox = metal('oxido', None, oxido=.95); az = metal('azul', (.030, .14, .27), .35, .7); let = liso('letra', (.70, .68, .60), .6); bl = pintada('letrero', (.10, .26, .24), 'x', .35); na = liso('naranja', (.62, .16, .03), .55); bn = liso('blanco', (.66, .65, .60), .6); per = liso('percebe', (.50, .48, .42), .9, 0, .9, .6, .8); lona = pintada('lona', (.55, .52, .44), 'x', .18); lona2 = liso('lona2', (.36, .055, .035), .9)
    W, Y0, Y1, Z = 1.62, -3.3, 3.2, .62; az_ = np.random.default_rng(8)
    for x in (-1.45, 1.45):
        for i, y in enumerate((-3.05, -1.05, 1.0, 2.98)): h_ = 1.55+.16*az_.random(); O.tubo(pal, [(x+.03*az_.normal(), y, -3.4), (x, y, -1), (x, y, h_)], [.155, .14, .125], 9); O.torno(ox, [(.135, 0), (.02, .06)], (x, y, h_), 9); [O.bola(per, (x+.14*math.cos(a), y+.14*math.sin(a), -.72+.4*az_.random()-.2), (.055, .055, .04), 6) for a in az_.uniform(0, 6.28, 5)]
        O.tabla(vi, (x, -3.25, Z-.16), (x, 3.15, Z-.16), .14, .20)
        for a, b in (((x, -3.0, -1.4), (x, -1.1, .35)), ((x, 1.05, -1.4), (x, 2.95, .35))): O.tabla(vi, a, b, .07, .15, (1, 0, 0))
        P = [(x, y, 1.40) for y in (-3.05, -1.05, 1.0, 2.98)] if x < 0 else [(x, y, 1.40) for y in (1.0, 2.98)]
        for a, b in zip(P[:-1], P[1:]): m = (np.array(a)+b)/2-(0, 0, .24); O.tubo(cu, [a, m, b], .030, 6, n=9)
    for y in (-3.05, -1.05, 1.0, 2.98): O.caja(vi, (0, y, Z-.30), (3.3, .13, .18))
    for i in range(27):
        y = Y0+.125+.243*i; O.caja(tab, (.02*az_.normal(), y, Z+.012*az_.random()), (2*W+.10*az_.normal(), .222, .055), (.6*az_.normal(), .3*az_.normal(), .7*az_.normal()), .008)
        for x in (-1.45, 1.45): O.torno(ox, [(.016, 0), (.012, .008)], (x, y, Z+.030), 5)
    # escalera al agua, defensas, cornamusas
    for d in (-.26, .26): O.tubo(ox, [(d, -3.42, 1.35), (d, -3.46, .8), (d, -3.46, -1.7)], .030, 6)
    for k in range(8): O.tubo(ox, [(-.26, -3.46, .45-.28*k), (.26, -3.46, .45-.28*k)], .022, 5)
    for x, y in ((-1.60, -2.1), (1.60, -2.1), (1.60, 0)):
        O.tubo(go, [(x+.03*np.sign(x), y+.25*math.cos(a), .25+.25*math.sin(a)) for a in np.linspace(0, 2*math.pi, 14, endpoint=False)], .09, 7, cerrado=True)
    for y in (-2.4, .1): O.caja(ox, (1.36, y, Z+.06), (.10, .16, .06)); O.tubo(ox, [(1.36, y-.17, Z+.12), (1.36, y+.17, Z+.12)], .025, 6)
    # contenedor de reciclaje, letrero, sombrilla de lona, aro
    O.caja(az, (.72, 1.65, Z+.42), (.95, .72, .78), bis=.025); O.caja(az, (.72, 1.65, Z+.84), (1.02, .80, .07), bis=.02); O.texto(let, 'RECICLA', (.72, 1.283, Z+.52), .19, (90, 0, 0), .008)
    for k in range(3): a0 = k*2*math.pi/3; O.malla(let, [[(.72+r*math.cos(a), 1.284, Z+.27+r*math.sin(a)) for r in (.075, .115)] for a in np.linspace(a0, a0+1.5, 5)], suave=False)
    O.caja(vi, (-1.30, 2.55, 1.55), (.08, .08, 1.9)); O.caja(vi, (-.10, 2.55, 1.55), (.08, .08, 1.9)); O.caja(bl, (-.70, 2.51, 2.12), (1.42, .05, .62), bis=.015); O.texto(let, 'CENTRO DE', (-.70, 2.478, 2.26), .165, (90, 0, 0), .008); O.texto(let, 'ACOPIO', (-.70, 2.478, 2.03), .20, (90, 0, 0), .008)
    O.tubo(vi, [(-.95, .35, Z), (-.93, .35, 3.05)], .035, 7); n = 8
    for k in range(n): a0, a1 = 2*math.pi*k/n, 2*math.pi*(k+1)/n; O.malla(lona if k % 2 else lona2, [[(-.93+r*math.cos(a)*(1-.05*math.sin((a-a0)/(a1-a0)*math.pi)), .35+r*math.sin(a)*(1-.05*math.sin((a-a0)/(a1-a0)*math.pi)), 3.10-r*r*.27-.03*math.sin((a-a0)/(a1-a0)*math.pi)) for a in np.linspace(a0, a1, 4)] for r in (.03, .5, 1.0, 1.32)], gr=.015)
    P = [np.array((-1.62, -1.05+.29*math.cos(a), 1.05+.29*math.sin(a))) for a in np.linspace(0, 2*math.pi, 20, endpoint=False)]; [O.tubo(na if (i//5) % 2 else bn, [P[(i+j) % 20] for j in range(6)], .065, 7) for i in range(0, 20, 5)]
    for k in range(3): O.tubo(cu, [((.24-.02*k)*math.cos(a)-1.0, (.24-.02*k)*math.sin(a)-2.4, Z+.06+.05*k) for a in np.linspace(0, 2*math.pi, 14, endpoint=False)], .032, 6, cerrado=True)
    O.caja(tab, (.95, -.65, Z+.22), (.62, .46, .40), (0, 0, 12), .02); O.fin(6500, 2048, vistas=((35, 14), (90, 6), (330, 16)), tam=640)
def _tex_palma(T=1024): # izquierda: fronda con foliolos; derecha: corteza con anillos
    y, x = np.mgrid[0:T, 0:T]/T; g, g2 = ruido2(T, 6, 3), ruido2(T, 34, 4); u, v = x/.72, y; d = np.abs(u-.5)*2; lar = np.sin(np.clip(v*1.05, 0, 1)*math.pi)**.55*(1-.35*v); fase = (v-d*.16)*38; q = np.abs((fase % 1)-.5)*2; id_ = np.floor(fase); corte = np.sin(id_*12.9)*.5+.5; m = np.clip((lar*(.80+.2*corte)-d)*T*.05+.5, 0, 1)*np.clip((.78-.50*(d/np.maximum(lar, .05))**2-q)*9, 0, 1); raq = np.clip((.030*(1.15-v)-np.abs(u-.5))*T*.5+.5, 0, 1); al = np.maximum(m, raq*(v < .985)); verde = np.float32((.060, .105, .018))+(np.float32((.185, .230, .050))-np.float32((.060, .105, .018)))*np.clip(.35+.3*corte+.25*g, 0, 1)[..., None]; seco = np.clip((v-.72)*2.5+(d-.6)*1.2+g*.5-.5, 0, 1)[..., None]; verde = verde*(1-seco*.8)+np.float32((.30, .215, .085))*seco*.8; verde *= (.58+.26*(1-q))[..., None]; verde = verde*(1-raq[..., None])+np.float32((.24, .21, .085))*raq[..., None]
    cu, cv = (x-.75)/.24, y; an = np.clip(np.abs(((cv*30+.10*ruido2(T, 9, 7)) % 1)-.5)*2*3.2, 0, 1); fib = ruido2(T, 60, 4)[(np.arange(T)//9)][:, np.arange(T)]; cor = (np.float32((.085, .066, .048))+(np.float32((.255, .210, .155))-np.float32((.085, .066, .048)))*np.clip(.30+.40*an+.16*fib+.10*g, 0, 1)[..., None]); der = (x > .735)[..., None]; col = np.where(der, cor, verde); alf = np.where(x > .735, 1., al); h_ = np.where(x > .735, an*.6+fib*.22, (1-q)*.6+raq); rug = np.where(x > .735, .9, .55)
    return T, col, alf, h_, rug
def isla_palma():
    from arrecife_real import curva_hoja
    R = Tiras(); az = np.random.default_rng(4); P = np.array([(0, 0, -.45), (.10, -.05, .5), (.30, -.18, 1.8), (.62, -.36, 3.3), (.92, -.46, 4.6), (1.05, -.48, 5.25)]); C = _curva(P, 18); r = np.interp(np.linspace(0, 1, 18), [0, .05, .16, .5, 1], [.36, .30, .20, .155, .125]); R.tubo(list(C), list(r), (.755, .985, 0, 1.0), 10); top = C[-1]
    for k in range(19):
        a = k*2.399+.2*az.normal(); f = k/19; el = 1.15-1.35*f; L = 2.35+.45*az.random()-(.5 if f > .85 else 0); Ch, X = curva_hoja(top+(0, 0, -.12*f), a, L, (el, el-1.45-.35*az.random()), 9, az.normal()*.35, .10, k); w = [.10, .30, .43, .48, .49, .46, .40, .28, .06]; C2 = [c for c in Ch]
        # la fronda va en V: dos mitades que caen del raquis
        for s_ in (1, -1):
            k0 = len(R.V)
            for i, c in enumerate(C2): up = np.array([0, 0, 1.]); x_ = X[i]*s_; e = c+x_*w[i]*.95-up*w[i]*.34; R.V += [c, e]; R.U += [(.36, i/8), (.36+s_*.36*w[i]/.49, i/8)]
            R.F += [(k0+2*i, k0+2*i+1, k0+2*i+3, k0+2*i+2) if s_ > 0 else (k0+2*i, k0+2*i+2, k0+2*i+3, k0+2*i+1) for i in range(8)]
    for k in range(5): a = k*1.3; c = top+np.array([.17*math.cos(a), .17*math.sin(a), -.20-.05*(k % 2)]); b = [c+np.array([0, 0, z]) for z in (.13, .09, 0, -.10, -.14)]; R.tubo(b, [.01, .09, .125, .09, .01], (.76, .98, .50, .52), 7)
    o = R.malla('isla_palma'); T, col, alf, h_, rug = _tex_palma(); tejido(o, _imagenes(T, col, alf, h_, rug)); exportar('isla_palma', o); retrato('isla_palma', V3, tam=520, asp=.9, carpeta=os.environ.get('FOTO'))
def _imagenes(T, col, alf, h_, rug): from realista import srgb; return {'color': srgb(np.clip(col, .003, 1)), 'normal': normal2(h_, 1.5), 'orm': np.stack([alf, rug, np.zeros((T, T))], 2)}
def canasta():
    O = Obra('canasta'); ac = metal('acero', (.55, .30, .02), .38, .8, limo=.25); ino = metal('galva', (.30, .32, .32), .3, .7, limo=.3); cu = cuerda('cabo', (.30, .27, .19)); red = liso('red', (.09, .16, .13), .95); boy = liso('boya', (.55, .10, .03), .5); R = lambda r, z, n: [(r*math.cos(a), r*math.sin(a), z) for a in np.linspace(0, 2*math.pi, n, endpoint=False)]
    O.tubo(ac, R(1.76, 0, 32), .070, 8, cerrado=True); O.tubo(ino, R(1.64, -.62, 28), .030, 6, cerrado=True); O.tubo(ac, R(1.36, -1.33, 24), .055, 8, cerrado=True)
    for k in range(16): a = 2*math.pi*k/16; d = np.array([math.cos(a), math.sin(a), 0]); O.tubo(ino, [d*1.76, d*1.64+(0, 0, -.62), d*1.36+(0, 0, -1.33)], .026, 6)
    for k in range(9): q = -1.2+.3*k; L = math.sqrt(max(0, 1.36**2-q*q)); O.tubo(ino, [(-L, q, -1.34), (L, q, -1.34)], .018, 5); O.tubo(ino, [(q, -L, -1.33), (q, L, -1.33)], .018, 5)
    for z, r in ((-.2, 1.725), (-.42, 1.68), (-.85, 1.555), (-1.08, 1.455)): O.tubo(red, R(r, z, 24), .010, 4, cerrado=True)
    for k in range(4): a = math.pi/4+k*math.pi/2; d = np.array([math.cos(a), math.sin(a), 0]); O.tubo(cu, [d*1.76+(0, 0, .05), d*.12+(0, 0, 3.45)], .024, 6); O.bola(boy, d*1.80+(0, 0, .10), .17, 12); O.tubo(ino, [d*1.76+(.05, 0, .02), d*1.72+(0, 0, .16), d*1.76+(-.05, 0, .02)], .016, 5)
    O.tubo(ino, [(.10*math.cos(a), 0, 3.52+.10*math.sin(a)) for a in np.linspace(0, 2*math.pi, 12, endpoint=False)], .024, 6, cerrado=True); O.fin(5200, 1024, vistas=V3, tam=440)
def jaula(): # trampa de cangrejo oxidada
    O = Obra('jaula'); hi = metal('hierro', None, oxido=1., limo=.45); re = liso('alambre', (.16, .10, .065), .85); boy = liso('boya', (.55, .12, .03), .55); ma = madera('base', 'x', (.20, .15, .10), (.07, .05, .032), .4, .8, .5); cu = cuerda('cabo', (.22, .22, .14)); X, Y, Z0, Z1 = .92, .68, .08, 1.32
    for z in (Z0, .70, Z1):
        for s_ in (-1, 1): O.tubo(hi, [(-X, s_*Y, z), (X, s_*Y, z)], .032, 7); O.tubo(hi, [(s_*X, -Y, z), (s_*X, Y, z)], .032, 7)
    for x in (-X, 0, X):
        for y in (-Y, Y): O.tubo(hi, [(x, y, 0), (x, y, Z1)], .034, 7)
    for i in range(13): x = -X+2*X*(i+.5)/13; [O.tubo(re, [(x, s_*Y, Z0), (x, s_*Y, Z1)], .011, 4) for s_ in (-1, 1)]; O.tubo(re, [(x, -Y, Z1), (x, Y, Z1)], .011, 4)
    for i in range(9): y = -Y+2*Y*(i+.5)/9; [O.tubo(re, [(s_*X, y, Z0), (s_*X, y, Z1)], .011, 4) for s_ in (-1, 1)]; O.tubo(re, [(-X, y, Z1), (X, y, Z1)], .011, 4)
    for z in np.linspace(.24, 1.18, 6): [O.tubo(re, [(-X, s_*Y, z), (X, s_*Y, z)], .011, 4) for s_ in (-1, 1)]; [O.tubo(re, [(s_*X, -Y, z), (s_*X, Y, z)], .011, 4) for s_ in (-1, 1)]
    for i in range(6): O.caja(ma, (0, -.58+.232*i, .035), (1.88, .19, .05), (0, 0, .6*(i % 3-1)))
    O.tubo(cu, [(-.7, 0, Z1), (-.25, .05, 1.52), (.0, .02, 1.60), (.25, -.05, 1.52), (.7, 0, Z1)], .028, 6, n=12); O.torno(boy, [(.02, .16), (.09, .11), (.115, 0), (.09, -.11), (.02, -.16)], (.10, .10, 1.52), 10, (.6, .3, .6)); O.fin(4600, 1024, vistas=V3, tam=440)
def trampa_anillos(): # maraña de sedal, plástico y anillos de latas
    O = Obra('trampa_anillos'); pl = liso('plastico', (.62, .66, .64), .35, 0, .5); se = liso('sedal', (.10, .30, .28), .5); na = liso('cuerda', (.62, .22, .05), .8); az = np.random.default_rng(6); R = np.array([.74, .58, .46])
    for k in range(12):
        n = az.normal(size=3); n /= np.linalg.norm(n); u = np.cross(n, (0, 0, 1)); u /= np.linalg.norm(u); w = np.cross(n, u); f = az.random()*6; O.tubo(pl if k < 3 else (na if k < 6 else se), [R*(u*math.cos(a)+w*math.sin(a))*(1+.10*math.sin(a*3+f)) for a in np.linspace(0, 2*math.pi, 22, endpoint=False)], .020 if k < 3 else (.018 if k < 6 else .011), 5, cerrado=True)
    for i in range(3): # portalatas
        for j in range(2): O.tubo(pl, [(.13*math.cos(a)+(i-1)*.27, -.60+.05*math.sin(a*2), .13*math.sin(a)+(j-.5)*.27) for a in np.linspace(0, 2*math.pi, 14, endpoint=False)], .017, 5, cerrado=True)
    O.fin(2600, 512, vistas=V3, tam=380)
def mensaje(): # botella con carta: vidrio verde opaco por dentro, papel, corcho y lacre
    O = Obra('mensaje'); vi = Nd('vidrio'); pap = vi.mez(vi.paso(-.17, -.15, vi.mas(vi.z, vi.por(vi.ruido(9.), .03))), (.055, .15, .10), (.58, .47, .28)); pap = vi.mez(vi.paso(.09, .11, vi.z), pap, (.06, .17, .11)); g = vi.fin(vi.mult(pap, (.80, .95, .82)), .08, 0., vi.ruido(20., 3), .05, .004, .3); co = madera('corcho', 'z', (.36, .23, .12), (.17, .10, .05), .1, .4); la = liso('lacre', (.32, .015, .012), .35); cu = cuerda('cabo', (.40, .31, .18)); per = liso('percebe', (.50, .48, .42), .9, 0, .8, .6, .8)
    O.torno(g, [(.002, -.28), (.05, -.30), (.105, -.315), (.115, -.29), (.115, .02), (.108, .07), (.080, .125), (.045, .165), (.036, .20), (.036, .27), (.044, .275), (.044, .30), (.036, .305)], seg=20); O.torno(co, [(.031, .29), (.034, .355), (.030, .36)], seg=10); O.torno(la, [(.046, .285), (.048, .31), (.036, .335)], seg=12)
    for z in (.185, .20, .215): O.tubo(cu, [(.043*math.cos(a), .043*math.sin(a), z) for a in np.linspace(0, 2*math.pi, 12, endpoint=False)], .008, 5, cerrado=True)
    for a, z in ((1., -.24), (1.3, -.21), (.8, -.27), (4., -.10)): O.bola(per, (.112*math.cos(a), .112*math.sin(a), z), (.020, .020, .016), 7)
    O.fin(1600, 512, jaula=.006, vistas=V3, tam=360, dist=.1)
if __name__ == '__main__': correr(globals())
