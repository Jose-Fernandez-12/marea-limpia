"""Roca natural: el arco de la cueva, los farallones de las islas nuevas, basalto, estalactitas y cristales. Uso: RECURSOS=... blender -b -P blender/rocas_real.py -- arco_cueva arco_marino farallon_a farallon_b basalto estalactitas columna_cueva cristales choza"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *
def roca(nom, foto='cliff_side', f=.10, tinte=(1, 1, 1), limo=.35, foto2=None, algas=None, musgo=(.070, .080, .028), guano=0.): # algas = (z0, z1): debajo de z0 todo verde; guano = blanco arriba
    s = Nd(nom); c = s.foto(foto, f); c = s.mez(s.paso(.40, .62, s.ruido(.22, 5)), c, s.foto(foto2, f*.9)) if foto2 else c; l = s.lum(c); c = s.mult(c, tinte); c = s.mult(c, s.gris(s.mas(.66, s.por(s.ruido(.35, 7), .68)))); est = s.ruido(1., 6, s.coord((.12, .12, 1.7)), .6, .4); c = s.mult(c, s.gris(s.mas(.70, s.por(est, .60)))); k = s.por(s.paso(.46, .66, s.mas(s.ruido(.75, 8, None, .62), s.por(s.nz, .16))), limo); c = s.mez(k, c, s.mez(s.ruido(3.), musgo, tuple(v*2.2 for v in musgo)))
    if guano: c = s.mez(s.por(s.paso(.78, .98, s.mas(s.por(s.nz, .55), s.por(s.ruido(.8, 7), .8))), guano), c, (.66, .64, .56))
    if algas: q = s.paso(algas[1], algas[0], s.mas(s.z, s.por(s.op('SUBTRACT', s.ruido(.9, 6), .5), 1.6))); c = s.mez(s.por(q, .85), c, s.mez(s.ruido(4., 7), (.022, .026, .012), (.115, .110, .050))); b = s.por(s.paso(algas[1]+.1, algas[1]+.6, s.z), s.paso(algas[1]+2.0, algas[1]+.8, s.mas(s.z, s.ruido(1.5, 5)))); c = s.mez(s.por(b, .5), c, (.40, .38, .33))
    return s.fin(c, .88, 0., s.mas(l, s.por(s.ruido(2.4, 9, None, .62), .6)), .9, .16, .7)
def cristal(nom, a=(.05, .30, .42), b=(.55, .90, .95)):
    s = Nd(nom); f = s.nodo('ShaderNodeLayerWeight', {0: .35}).outputs[1]; v = s.ruido(1., 5, s.coord((7, 7, 1.2)), .6); c = s.mez(s.paso(.25, .8, s.mas(s.por(v, .8), s.por(s.rnd, .35))), a, b); return s.fin(c, .12, 0., s.ruido(1., 4, s.coord((16, 16, 1.))), .25, .02, .25, (.05, .08, .09))
def _punta(O, m, c, d, L, r, az): # prisma hexagonal con punta
    d = np.array(d, float); d /= np.linalg.norm(d); u = np.cross(d, (0, 0, 1) if abs(d[2]) < .95 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); a0 = az.random()*2; k = [(1+.16*az.normal()) for _ in range(6)]; A = [a0+i*math.pi/3 for i in range(6)]; q = lambda z, e: [np.array(c)+d*(z+(.10*r*az.normal() if e < 1 and e > .5 else 0))+(u*math.cos(a)+w*math.sin(a))*r*e*k[i] for i, a in enumerate(A)]; V = q(-.3*L*0-.15, .82)+q(L*.78, 1.)+q(L, .10); O._o(m, V, [tuple(range(6))[::-1]]+[(i+6*j, (i+1) % 6+6*j, (i+1) % 6+6*j+6, i+6*j+6) for j in range(2) for i in range(6)]+[tuple(range(12, 18))], r*.05, False, 1)
def _racimo(O, m, c, n, L, r, az, eje=(0, 0, 1), abre=.8):
    for i in range(n): d = np.array(eje, float)+az.normal(size=3)*abre*(.35 if i == 0 else 1.)*.55; k = 1. if i == 0 else .35+.5*az.random(); _punta(O, m, np.array(c)+az.normal(size=3)*r*(0 if i == 0 else 1.1)*np.array([1, 1, .2]), d, L*k, r*(.5+.5*k), az)
def cristales(): O = Obra('cristales'); az = np.random.default_rng(5); m = cristal('cristal'); _racimo(O, m, (0, 0, 0), 13, 1.9, .24, az); O.fin(420, 512, ao=.3, tam=380, vistas=((35, 14), (90, 6), (200, 25)))
def arco_cueva():
    az = np.random.default_rng(7); B_ = []
    for a in np.linspace(-.12, math.pi+.12, 13): r = 6.25; B_.append(((r*math.cos(a), .5*math.sin(a*3), 5.6*math.sin(a)*1.12+.6), (2.15+.5*az.random(), 3.6+.9*az.normal(), 1.9+.4*az.random()), 20*az.normal()))
    B_ += [((-6.9, -2.2, .3), (2.2, 2.4, 2.4), 0), ((7.0, 1.8, .6), (2.0, 2.8, 2.9), 0), ((6.4, -3.0, -.3), (1.9, 1.7, 1.5), 30), ((-6.4, 3.0, -.2), (1.8, 2.0, 1.7), 10), ((1.8, .6, 8.0), (3.2, 2.9, 1.7), 20)]
    Q = [((0, y, 1.6), (3.9, 2.4, 4.0), 0) for y in np.linspace(-7, 7, 9)]
    def ex(O): c = cristal('cristal'); [_racimo(O, c, p, n, L, .22, az, e, .7) for p, n, L, e in (((-5.0, -4.0, 2.3), 6, 1.7, (.2, -.8, .7)), ((5.3, -3.6, 3.4), 6, 1.5, (-.3, -.8, .6)), ((1.2, -2.0, 9.3), 8, 2.0, (0, -.1, 1)), ((-6.6, -3.6, .6), 5, 1.3, (-.2, -.7, .8)), ((4.4, 3.6, 2.4), 5, 1.4, (-.2, .8, .6)), ((-4.6, 3.3, 4.0), 5, 1.3, (.3, .8, .4)))]
    natural('arco_cueva', B_, roca('roca', 'cliff_side', .13, (.72, .76, .80), .45, 'dark_rock'), 6500, 2048, .13, (.75, 3.4), Q, ex, base=-1.7, tam=560)
def arco_marino(): # Los Colmillos: puerta de roca que se cruza en barco o nadando
    az = np.random.default_rng(3); B_ = [((-12.5, 0, z), (4.6-.05*z, 5.6-.08*z, 7.5), 10*az.normal()) for z in np.linspace(-10, 15, 7)]+[((12.2, .5, z), (5.4-.10*z, 6.4-.12*z, 7.), 10*az.normal()) for z in np.linspace(-10, 13, 6)]+[((x, .4*math.sin(x), 13.4+5.0*math.cos(x/9.5)), (4.6, 4.9+.5*az.normal(), 3.0+1.6*abs(x)/11), 10*az.normal()) for x in np.linspace(-11, 11, 8)]+[((-13, 1, 21), (3.2, 3.6, 3.4), 0), ((-15.6, -3, -6), (4.5, 5, 5), 0), ((16, 3.5, -7), (4.8, 4.4, 4.4), 0)]
    natural('arco_marino', B_, roca('roca', 'cliff_side', .055, (.95, .92, .86), .30, 'coral_fort_wall_01', (-.2, .9), guano=.45), 7000, 2048, .34, (1.9, 7.), (), None, base=-13, tam=600, capas=.34)
def _farallon(nom, sem, h_, r, lados, t=4200):
    def f():
        az = np.random.default_rng(sem); B_ = []; x = y = 0.
        for z in np.linspace(-11, h_, 10): k = 1-.42*max(0, z)/h_-(.35 if z > h_*.9 else 0)+(.30 if z < -5 else 0); B_.append(((x, y, z), (r*k, r*k*.80, 6.5), 40*az.random())); x += .5*az.normal(); y += .5*az.normal()
        B_ += [((q*math.cos(a)*r, q*math.sin(a)*r, z), (r*e, r*e*.85, zz), 0) for a, q, z, e, zz in lados]; natural(nom, B_, roca('roca', 'cliff_side', .055, (.95, .92, .86), .30, 'coral_fort_wall_01', (-.2, .9), guano=.55), t, 2048, .28, (1.6, 6.), (), None, base=-12, tam=520, capas=.36)
    return f
farallon_a, farallon_b = _farallon('farallon_a', 5, 21, 5.4, ((.6, 1.0, -4, .62, 6), (3.6, .9, 3, .50, 8))), _farallon('farallon_b', 8, 11.5, 6.4, ((2.2, 1.0, -3, .6, 6), (5.0, 1.1, -6, .7, 5)), 3600)
def basalto(): # columnas hexagonales de lava
    O = Obra('basalto'); s = Nd('basalto'); l = s.lum(s.foto('dark_rock', .22)); c = s.mez(s.paso(.02, .30, l), (.020, .021, .024), (.125, .120, .115)); c = s.mult(c, s.gris(s.mas(.60, s.por(s.rnd, .7)))); k = s.por(s.paso(.50, .68, s.mas(s.ruido(1.2, 8), s.por(s.nz, .20))), .45); c = s.mez(k, c, s.mez(s.ruido(5.), (.05, .058, .022), (.20, .185, .075))); jun = s.paso(.90, .98, s.op('ABSOLUTE', s.op('SINE', s.mas(s.por(s.z, 2.2), s.por(s.rnd, 9.))))); m = s.fin(s.mult(c, s.gris(s.mas(1., s.por(jun, -.45)))), .82, 0., s.mas(l, s.por(jun, -.7)), .8, .05, .7); az = np.random.default_rng(4); d = .92
    for i in range(-5, 6):
        for j in range(-4, 5):
            x, y = d*(i+.5*(j % 2)), d*.866*j; q = (x/5.0)**2+(y/3.6)**2+.10*az.normal()
            if q > 1: continue
            h_ = 4.9*(1-q)**.6*(.80+.4*az.random())+.4; O._o(m, [(x+.545*math.cos(a), y+.545*math.sin(a), z+(.10*math.cos(a+i) if z > 0 else 0)) for z in (-2.2, h_) for a in [math.pi/6+k*math.pi/3 for k in range(6)]], [tuple(range(6))[::-1], tuple(range(6, 12))]+[(k, (k+1) % 6, (k+1) % 6+6, k+6) for k in range(6)], .05, False, 1)
    O.fin(2600, 1024, erosion=(.07, .5, 2), jaula=.06, tam=460, dist=1.6)
def _gotas(nom, ab, sem): # ab = -1 cuelga, 1 crece, 0 columna completa
    def f():
        az = np.random.default_rng(sem); m = Nd('calcita'); g = m.ruido(1., 7, m.coord((1.5, 1.5, .62)), .62); c = m.mez(m.paso(.3, .75, g), (.20, .15, .10), (.60, .52, .40)); an = m.op('SINE', m.mas(m.por(m.z, 7.), m.por(m.ruido(.9, 5), 16.))); c = m.mult(c, m.gris(m.mas(.93, m.por(an, .055)))); k = m.por(m.paso(.52, .7, m.ruido(1.1, 7)), .4); c = m.mez(k, c, (.06, .075, .05)); mt = m.fin(c, .38, 0., m.mas(m.por(an, .4), m.por(m.ruido(6., 6), .5)), .6, .05, .7); O = Obra(nom); n = 1 if ab == 0 else 17
        for i in range(n):
            if ab == 0: P = [(1.15+.25*az.random(), -.5), (.80, .5), (.58, 1.5), (.46, 2.8), (.44, 3.9), (.55, 5.2), (.80, 6.4), (1.25, 7.4), (1.6, 7.9)]; c_ = (0, 0)
            else: a = az.random()*6.28; R = 1.9*math.sqrt(az.random()); c_ = (R*math.cos(a), R*math.sin(a)); L = (2.9 if i < 3 else 1.6)*(1-.35*R/1.9)*(.45+.75*az.random()); r = .13+.10*L; P = [(r*(1.7-1.7*t**.55)+.012, ab*(-.35+t*(L+.35))) for t in (0, .08, .2, .4, .62, .82, 1.)]
            sg = 24 if ab == 0 else 12; O.malla(mt, [[(c_[0]+r*(1+.13*math.sin(b*5+i+z*.9)+.07*math.sin(b*9+z*2))*math.cos(b)+.05*z*math.sin(i), c_[1]+r*(1+.13*math.sin(b*5+i+z*.9))*math.sin(b), z) for b in np.linspace(0, 2*math.pi, sg, endpoint=False)] for r, z in (P if P[-1][1] > P[0][1] else P[::-1])], True, True)
        O.fin(1700 if ab else 1500, 1024, erosion=(.10, .45, 2), jaula=.05, tam=420, dist=1.)
    return f
estalactitas, estalagmitas, columna_cueva = _gotas('estalactitas', -1, 3), _gotas('estalagmitas', 1, 5), _gotas('columna_cueva', 0, 2)
def choza(): # palapa sobre pilotes para el atolón
    O = Obra('choza'); pal = madera('palo', 'z', (.25, .175, .11), (.08, .05, .03), .5, .8); px = madera('px', 'x', (.27, .19, .12), (.09, .06, .035), .6, .8); py = madera('py', 'y', (.27, .19, .12), (.09, .06, .035), .6, .8); pa = paja('palma'); cu = cuerda('cabo'); am = liso('hamaca', (.55, .12, .05), .9, 0, .4); az = np.random.default_rng(3)
    for x in (-1.9, 1.9):
        for y in (-1.6, 1.6): O.tubo(pal, [(x*1.02, y*1.02, -1.6), (x, y, 1), (x*.99, y*.99, 3.1)], [.13, .11, .09], 8)
    for i in range(21): O.caja(py, (-2.15+.215*i, 0, .72+.01*az.random()), (.195, 3.9+.12*az.normal(), .05), (0, 0, .5*az.normal()))
    for y in (-1.6, 1.6): O.tubo(px, [(-2.4, y, .60), (2.4, y, .60)], .08, 7); O.tubo(px, [(-2.3, y, 3.05), (2.3, y, 3.05)], .08, 7)
    for x in (-1.9, 1.9): O.tubo(py, [(x, -2.1, 3.12), (x, 2.1, 3.12)], .07, 7)
    for k, (h0, r0, h1, r1) in enumerate(((2.75, 2.95, 3.55, 2.05), (3.25, 2.35, 4.15, 1.30), (3.85, 1.65, 4.95, .12))): # tres faldones de palma
        n = 40; O.malla(pa, [[((r0+(r1-r0)*t+(.10*az.random() if t == 0 else 0))*np.sign(math.cos(a))*abs(math.cos(a))**.7*1.12, (r0+(r1-r0)*t)*np.sign(math.sin(a))*abs(math.sin(a))**.7, h0+(h1-h0)*t-(.16*az.random() if t == 0 else 0)) for a in np.linspace(0, 2*math.pi, n, endpoint=False)] for t in (0, .5, 1.)], True, gr=.07)
    O.malla(am, [[(-1.8+3.6*t, -.2+q*(.45*math.sin(t*math.pi)+.03), 2.2-1.05*math.sin(t*math.pi)+.16*abs(q)) for q in (-1, -.5, 0, .5, 1)] for t in np.linspace(0, 1, 10)], gr=.02); [O.tubo(cu, [(s_*1.8, -.2, 2.2), (s_*1.9, -.9, 2.7)], .018, 5) for s_ in (-1, 1)]
    for k in range(5): O.tubo(px, [(-.45, -2.15-.05*k, .55-.36*k), (.45, -2.15-.05*k, .55-.36*k)], .035, 6)
    for s_ in (-1, 1): O.tubo(pal, [(s_*.45, -2.1, .9), (s_*.45, -2.4, -1.3)], .045, 6)
    O.fin(5200, 2048, tam=520)
if __name__ == '__main__': correr(globals())
