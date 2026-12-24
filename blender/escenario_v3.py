"""Construcciones, basura grande y cuevas. Uso: blender -b -P escenario_v3.py -- faro taller ... | cuevas"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from formas_v3 import *
MAD, MAD2, PI, RO, BL, TU, AM, OSC = '#b87a45', '#7d4e2b', '#a79a90', '#e2503a', '#f5f1e6', '#2bb8b2', '#ffc93c', '#1d3a48'
def tablas(a=MAD, b=MAD2, eje=2, f=5.):
    def g(P):
        u = P[:, eje]*f; c = mezcla(np.tile(lin(a), (len(P), 1)), lin(b), paso(.42, .5, np.abs(u % 1-.5))*.85); return c*(.86+.28*_h1(np.floor(u)))[:, None]*(.93+.14*ruido(P*np.array([4, 4, 1.5], np.float32), 4))[:, None]
    return g
def _h1(n): q = np.sin(n*91.7)*43758.5; return q-np.floor(q)
def e(nom, fs, vox, tris, tex=1024, **o): pieza(nom, fs, vox, tris, tex, o.pop('rug', .7), vistas=o.pop('vistas', ((35, 14), (150, 10))), tam=380, **o)
def tz(z0, z1, r0, r1, **o): return curva([(0, 0, z0), (0, 0, (z0+z1)/2), (0, 0, z1)], [r0, (r0+r1)/2, r1], n=3, **o)
def faro():
    fr = lambda P: mezcla(np.tile(lin(BL), (len(P), 1)), lin(RO), paso(-.04, .04, np.sin((P[:, 2]-1.2)*1.72+.4)))
    fs = [cil((0, 0, .35), 2.3, .6, .15, color=lambda P: mezcla(np.tile(lin('#9d9088'), (len(P), 1)), lin('#c9bbaa'), ruido(P, 3)), k=.1), tz(1.2, 8.6, 1.45, .95, color=fr, k=.1), cil((0, 0, 9.5), 1.65, .13, .06, color=OSC, k=.05), *[cil((1.5*math.cos(a), 1.5*math.sin(a), 9.95), .05, .42, .03, color=OSC, k=.02) for a in np.linspace(0, 6.283, 12, endpoint=False)], toro((0, 0, 10.35), 1.5, .055, color=OSC, k=.02),
          cil((0, 0, 10.4), .82, .85, .1, color=lambda P: mezcla(np.tile(lin('#ffe88a'), (len(P), 1)), lin('#fffbe0'), paso(.3, .5, np.abs(P[:, 0]))), k=.02), *[cil((.84*math.cos(a), .84*math.sin(a), 10.4), .06, .85, .03, color=OSC, k=.02) for a in np.linspace(0, 6.283, 8, endpoint=False)], curva([(0, 0, 11.2), (0, 0, 11.6), (0, 0, 12.3)], [1.0, .75, .12], n=3, color=RO, k=.04), elip((0, 0, 12.5), .16, color=AM, k=.03),
          caja((0, -1.5, 1.75), (.5, .25, .95), .12, color=tablas(TU, '#16807d', 0, 4), k=.03), toro((0, -1.62, 2.55), .5, .1, g=(90, 0, 0), color=BL, k=.05), elip((.3, -1.78, 1.7), .07, color=AM, k=.01), *[caja((0, -1.32+.13*i, 4.3+2.*i), (.27, .2, .36), .1, color='#3a6f86', k=.03) for i in range(2)], *[toro((0, -1.45+.13*i, 4.3+2.*i), .33, .06, g=(90, 0, 0), color=BL, k=.02) for i in range(2)]]
    e('faro', fs, .06, 5200, zoom=1.1)
def taller():
    paja = lambda P: mezcla(np.tile(lin('#e0b35a'), (len(P), 1)), lin('#b27f34'), paso(.4, .9, np.abs(np.sin(P[:, 1]*17+3*ruido(P, 4))))*.8)
    letr = lambda P: mezcla(np.tile(lin(BL), (len(P), 1)), lin(RO), np.maximum(paso(.05, .03, np.abs(np.hypot(P[:, 0], P[:, 2]-3.02)-.17)), paso(.055, .04, np.abs(P[:, 0]))*(np.abs(P[:, 2]-3.02) < .3)))
    te = lambda s: placa([(-2.6, .0), (0, 1.35), (2.6, 0), (2.4, -.2), (0, 1.05), (-2.4, -.2)], (0, s, 2.75), (1, 0, 0), (0, 0, 1), .2, 1, color=paja, k=.05)
    fs = [caja((0, 0, .15), (2.4, 1.7, .15), .08, color=tablas(eje=0, f=2.2), k=.03), caja((0, 1.2, 1.4), (2.0, .12, 1.3), .06, color=tablas('#3fae9f', '#247a72', 0, 2.5), k=.03), *par(caja((1.95, .55, 1.4), (.1, .75, 1.3), .05, color=tablas('#3fae9f', '#247a72', 1, 2.5), k=.03), cil((2.1, -1.35, 1.5), .12, 1.4, .05, color=MAD2, k=.03)),
          caja((0, -.85, 1.05), (1.75, .38, .09), .05, color=tablas('#d89a5a', MAD2, 1, 4), k=.02), caja((0, -.8, .6), (1.6, .3, .45), .05, color=tablas(RO, '#a93424', 0, 3), k=.02), *[placa([(-2.65, .0), (0, 1.35), (2.65, 0), (2.45, -.22), (0, 1.02), (-2.45, -.22)], (0, y, 2.75), (1, 0, 0), (0, 0, 1), .5, 1, borde=1., color=paja, k=.12) for y in (-1.1, -.2, .7, 1.35)],
          caja((0, -1.72, 3.02), (.62, .06, .42), .05, color=letr, k=.01), *[curva([(x, 1.05, 2.0), (x, 1.02, 1.55)], .05, color=c, k=.02) for x, c in ((-1.3, AM), (-.9, RO), (-.5, '#d6e2e6'), (.5, AM), (.95, TU))], *[elip((x, 1.02, 1.48), (.13, .06, .16), color=c, k=.02) for x, c in ((-1.3, '#8796a0'), (-.5, '#8796a0'), (.95, '#8796a0'))],
          caja((-1.1, -.85, 1.27), (.24, .2, .14), .04, color=RO, k=.01), toro((-1.1, -.85, 1.42), .1, .03, g=(90, 0, 0), color=OSC, k=.01), cil((.3, -.9, 1.25), .1, .14, .04, color=TU, k=.01), elip((1.1, -.8, 1.24), (.26, .16, .12), color='#9fb0b8', k=.03), caja((2.55, .3, .4), (.42, .42, .4), .05, color=tablas(eje=2, f=4), k=.02), toro((2.7, -.75, .28), .3, .12, color=BL, k=.02)]
    e('taller', fs, .042, 6500, zoom=1.15)
def casco(L, W, H, col, **o): return cuerpo([-L, -L*.72, -L*.3, L*.3, L*.8, L], [.12*W, .62*W, .98*W, W, .88*W, .74*W], [H*1.35, H*1.12, H*.95, H*.88, H*.92, H*.95], [H*.2, -H*.45, -H*.85, -H*.9, -H*.7, -H*.4], p=2.3, color=col, **o)
def recorta(f, h): f.d = (lambda a, b: lambda P: np.maximum(a(P), b(P)-.06))(f.d, h.d)
def pesquero():
    ca = lambda P: mezcla(mezcla(np.tile(lin('#2c3448'), (len(P), 1)), lin('#8c2b26'), paso(.06, -.06, P[:, 2]+.1)), lin('#b0632c'), paso(.62, .8, ruido(P*np.array([1, 1, .35], np.float32), 2.6))*.8); cab = lambda P: mezcla(mezcla(np.tile(lin('#cfc9ba'), (len(P), 1)), lin('#8e5a35'), paso(.6, .8, ruido(P*np.array([1, 1, .3], np.float32), 3))*.7), lin('#122230'), paso(.05, .0, np.abs(P[:, 2]-3.15)-.3)*(np.abs(np.sin(P[:, 0]*3.2)) > .22)*(P[:, 1] < 2.2))
    fs = [casco(6.2, 1.9, 1.35, ca, k=.05), casco(5.8, 1.62, 1.2, '#8b7a64', k=.05)]; fs[1].resta = True; fs[1].d = (lambda d: lambda P: np.maximum(d(P), .75-P[:, 2]))(fs[1].d)
    fs += [caja((0, .1, .68), (1.65, 5.2, .1), .05, color=tablas('#8d7358', '#4f3b2c', 0, 2.6), k=.04), caja((0, 2.6, 2.1), (1.15, 1.35, 1.5), .15, color=cab, k=.04), caja((0, 2.6, 3.72), (1.35, 1.6, .12), .06, color='#8c2b26', k=.03), cil((.55, 3.4, 4.3), .22, .6, .05, color=OSC, k=.03), cil((.55, 3.4, 4.65), .25, .12, .04, color=RO, k=.02), cil((0, -.6, 3.2), .11, 2.6, .05, color='#6b5a48', k=.03), curva([(0, -.6, 2.2), (0, -2.8, 4.6), (0, -4.4, 4.9)], [.09, .08, .06], color='#c58a2a', k=.04), curva([(0, -.6, 5.7), (0, -4.4, 4.95)], .025, color=OSC, k=.01), curva([(0, -4.4, 4.9), (0, -4.45, 3.2)], .03, color=OSC, k=.01),
           elip((0, -4.45, 2.95), (.55, .5, .5), color=lambda P: mezcla(np.tile(lin('#4c7a62'), (len(P), 1)), lin('#20362f'), paso(.3, .6, np.sin(P[:, 0]*22)*np.sin(P[:, 2]*22))), k=.05), elip((-.5, -2.2, 1.05), (.8, .95, .4), color=lambda P: mezcla(np.tile(lin('#4c7a62'), (len(P), 1)), lin('#20362f'), paso(.3, .6, np.sin(P[:, 0]*18)*np.sin(P[:, 1]*18))), k=.08), *[cil((1.0, -1.2-.75*i, 1.1), .3, .4, .06, color=c, k=.02) for i, c in enumerate((RO, '#c58a2a', '#3f5b70'))], cil((0, -4.9, 1.9), .3, .2, .06, g=(70, 0, 0), color=OSC, k=.03), elip((0, -5.12, 1.98), (.22, .1, .22), color='#fff6c4', k=.01), *[toro((1.93*s, y, .55), .24, .09, g=(0, 90, 0), color='#191c22', k=.02) for s in (1, -1) for y in (-2, 0, 2)], cil((0, 6.0, -.55), .5, .06, .03, g=(90, 0, 0), color='#c58a2a', k=.02)]
    recorta(fs[2], fs[0])
    e('pesquero', fs, .062, 6500, zoom=1.15)
def naufragio():
    mo = lambda P: mezcla(mezcla(mezcla(np.tile(lin('#6d4d3a'), (len(P), 1)), lin('#3c2a24'), paso(.4, .5, np.abs((P[:, 2]*2.2) % 1-.5))*.8), lin('#5f8f5a'), paso(.5, .8, ruido(P, .9))*.7), lin('#d98a5a'), paso(.72, .8, ruido(P+7, 1.7))*.6)
    fs = [casco(11, 3.4, 2.9, mo, k=.1), casco(10.4, 2.95, 2.6, '#33241f', k=.1)]; fs[1].resta = True
    fs += [caja((0, .5, 2.9), (3.2, 8.4, .16), .08, color=tablas('#7a5a42', '#35251d', 0, 1.4), k=.08), *[elip(c, r, color='#2a1c18', k=.15, resta=True) for c, r in (((3.2, -1.2, .4), (2.1, 1.9, 1.7)), ((-3.2, 4.6, .2), (1.8, 2.1, 1.5)), ((.4, -3.2, 3.1), (1.5, 1.7, 1.2)), ((-.6, 3.0, 3.0), (1.3, 1.4, 1.1)))], *[toro((0, y, .6), 2.75, .14, g=(90, 0, 0), e=(1, 1, .9), color='#4a342a', k=.06) for y in (-5.2, -2.6, 0, 2.6, 5.2)],
           caja((0, 7.6, 4.2), (2.3, 1.9, 1.35), .15, color=mo, k=.08), caja((0, 7.4, 4.3), (1.9, 1.5, 1.0), .1, color='#241814', k=.05, resta=True), *[caja((x, 5.6, 4.35), (.42, .5, .5), .1, color='#241814', k=.03, resta=True) for x in (-1.1, 0, 1.1)], caja((0, 7.6, 5.65), (2.6, 2.2, .14), .08, color='#54392d', k=.05), curva([(0, -2.0, 2.8), (.6, -2.6, 6.0), (1.6, -3.0, 8.4)], [.3, .25, .16], color='#54392d', k=.08), curva([(-1.4, -2.2, 6.3), (.7, -2.6, 6.4), (2.9, -3.0, 6.0)], .12, color='#54392d', k=.05), curva([(0, -10.2, 3.6), (0, -13.2, 5.0)], [.24, .12], color='#54392d', k=.08), curva([(0, 4.8, 2.8), (-.9, 4.7, 5.0)], [.26, .2], color='#54392d', k=.06),
           placa([(-1.3, 0), (1.5, .2), (1.2, -1.9), (.5, -1.3), (-.1, -2.3), (-.8, -1.4), (-1.4, -1.8)], (.8, -2.66, 6.2), (1, 0, 0), (0, 0, 1), .09, 2, color='#a99c86', k=.03)]
    recorta(fs[2], fs[0])
    e('naufragio', fs, .13, 9000, 1024, zoom=1.15)
PIE = lambda a='#8e8a80', b='#c4bca9', m='#6f9a72': (lambda P: mezcla(mezcla(np.tile(lin(a), (len(P), 1)), lin(b), ruido(P, 2.2)), lin(m), paso(.6, .78, ruido(P+3, 3.4))*.6))
def pedestal():
    gr = lambda P: mezcla(PIE()(P), lin('#e9c86a'), paso(.05, .02, np.abs(P[:, 2]-.86-.1*np.sin(np.arctan2(P[:, 1], P[:, 0])*12)))*(np.hypot(P[:, 0], P[:, 1]) > 1.5))
    fs = [cil((0, 0, .12), 2.9, .2, .1, color=PIE(), k=.05), cil((0, 0, .42), 2.3, .2, .1, color=PIE(), k=.05), cil((0, 0, .88), 1.75, .36, .08, color=gr, k=.05), cil((0, 0, 1.28), 1.95, .1, .06, color=PIE('#a49d8e'), k=.04), *[caja((2.55*math.cos(a), 2.55*math.sin(a), .55+.45*(i % 3)), (.26, .26, .55+.42*(i % 3)), .08, (0, 6*(i % 2), math.degrees(a)), color=PIE(), k=.05) for i, a in enumerate(np.linspace(.5, 5.8, 5))]]
    for f in fs: f.d = (lambda d: lambda P: d(P)-.03*(ruido(P, 3)-.5))(f.d)
    e('pedestal', fs, .045, 2600, 512)
def columna():
    co = PIE(); fs = [caja((0, 0, .15), (.75, .75, .22), .08, color=co, k=.05), cil((0, 0, 1.9), .5, 1.7, .08, color=co, k=.05), *[toro((0, 0, z), .5, .1, color=co, k=.05) for z in (.5, 3.2)], caja((0, 0, 3.55), (.72, .72, .2), .08, (4, 6, 8), color=co, k=.05), elip((.35, -.3, 3.9), (.7, .6, .5), color=co, k=.1, resta=True)]
    for a in np.linspace(0, 6.283, 10, endpoint=False): fs.append(curva([(.55*math.cos(a), .55*math.sin(a), .7), (.55*math.cos(a), .55*math.sin(a), 3.0)], .07, color='#6f6a60', k=.06, resta=True))
    e('columna', fs, .045, 1100, 512)
def arco():
    co = PIE(); fs = []
    for i, a in enumerate(np.linspace(0, math.pi, 11)): x, z = 3.0*math.cos(a), 3.1+2.3*math.sin(a); fs.append(caja((x, 0, z), (.52, .62, .5), .1, (0, -math.degrees(a)+4*(i % 2), 3*(i % 3-1)), color=co, k=.05))
    fs += [caja((s*3.0, 0, z), (.58+.06*(k % 2), .66, .5), .1, (0, 0, 4*(k-1)*s), color=co, k=.05) for s in (1, -1) for k, z in enumerate((.35, 1.3, 2.25))]+[elip((0, -.62, 5.45), (.42, .14, .42), color='#e9c86a', k=.03)]
    for f in fs: f.d = (lambda d: lambda P: d(P)-.05*(ruido(P, 2.6)-.5))(f.d)
    e('arco', fs, .06, 2600, 512)
def chatarra(r, n, X, Y, Z, esc=1., pared=False):
    """Un cúmulo de desechos reconocibles: llantas, botellas, bolsas, bidones, cajas y redes."""
    fs = []; CB = ['#cfeef0', '#8fd6c8', '#ffb347', '#e8573f', '#5fa8d8', '#e9e4d4', '#7ec46a']
    for i in range(n):
        x = r.uniform(-1, 1)*X; y = r.uniform(-1, 1)*Y*(1-.35*abs(x)/X); t = max(0., 1-(x/X)**2*(.25 if pared else 1)-(y/Y)**2*(.6 if pared else 1)); z = Z*t**.5*r.uniform(.03 if pared else .4, 1.02); y = (1 if i % 2 else -1)*Y*r.uniform(.55, 1.)*max(.25, 1-(z/Z)**2)**.5 if pared else y; g = (r.uniform(-80, 80), r.uniform(-60, 60), r.uniform(0, 180)); k = i % 8; c = CB[r.randint(len(CB))]; s = esc*r.uniform(.8, 1.25); o = dict(k=.03*esc); p = (x, y, z)
        if k == 0: fs.append(toro(p, .36*s, .15*s, g, color='#22262c', **o))
        elif k in (1, 5): M = rot(g)@np.array([0, 0, 1.]); fs.append(curva([np.array(p)-M*.36*s, np.array(p)+M*.1*s, np.array(p)+M*.24*s, np.array(p)+M*.42*s], [.15*s, .15*s, .09*s, .055*s], n=2, color=c, **o))
        elif k == 2: fs.append(elip(p, (.42*s, .34*s, .26*s), g, color=lambda P, c=r.choice(['#f2f0ea', '#20242c', '#bfe3e6']): mezcla(np.tile(lin(c), (len(P), 1)), lin('#9aa7a8'), paso(.4, .9, np.abs(np.sin(P[:, 0]*13+P[:, 2]*17+4*ruido(P, 3))))*.45), **o))
        elif k == 3: fs.append(cil(p, .29*s, .42*s, .05*s, g, color=lambda P, c=r.choice(['#c4482f', '#2f6fa3', '#d69a2c']): mezcla(np.tile(lin(c), (len(P), 1)), lin('#7a4527'), paso(.55, .75, ruido(P, 5))*.8), **o))
        elif k == 4: fs.append(caja(p, (.36*s, .28*s, .22*s), .04*s, g, color=r.choice(['#ece7da', '#b98a55', '#d65f4a', '#4f9ac0']), **o))
        elif k == 6: fs.append(cil(p, .12*s, .19*s, .02*s, g, color=r.choice(['#d8e2e6', '#e8573f', '#ffc93c']), **o))
        else: q = [np.array(p)+r.uniform(-.55, .55, 3)*s for _ in range(4)]; fs.append(curva(q, .035*s, n=4, color=r.choice(['#3fae8a', '#e8a33c', '#38546a']), **o))
    return fs
LOD = lambda P: mezcla(np.tile(lin('#5d5340'), (len(P), 1)), lin('#39382c'), ruido(P, 2.5))
def muro_basura(): r = np.random.RandomState(11); e('muro_basura', [elip((0, 0, 1.2), (3.5, .9, 2.4), color=LOD, k=.2), elip((-2, .1, .3), (2.2, 1.1, 1.5), color=LOD, k=.2), elip((2.1, 0, .4), (2.1, 1.1, 1.6), color=LOD, k=.2)]+chatarra(r, 120, 3.7, 1.35, 3.9, 1.2, True), .048, 6000)
def monton(): r = np.random.RandomState(5); e('monton', [elip((0, 0, .0), (1.6, 1.5, .85), color=LOD, k=.2)]+chatarra(r, 44, 1.75, 1.6, 1.35), .034, 2600, 512)
def balsa(): r = np.random.RandomState(23); e('balsa', [elip((0, 0, -.05), (2.0, 1.7, .1), color='#7d8a6a', k=.1)]+chatarra(r, 46, 2.3, 2.0, .3), .038, 2200, 512)
def desechos():
    r = np.random.RandomState(8); fs = []
    for i in range(9):
        a = i*2.4; q = .16*i**.75+.05; p = (math.cos(a)*q, math.sin(a)*q, .05+.05*r.rand()); g = (r.uniform(-90, 90), r.uniform(-40, 40), r.uniform(0, 180)); c = ['#f2f0ea', '#e8573f', '#5fc0d8', '#ffc93c', '#20242c', '#8fd6a0'][i % 6]
        fs.append([lambda: cil(p, .075, .022, .008, g, color=c, k=.004), lambda: curva([np.array(p)-.13, p, np.array(p)+(.12, -.1, .1)], .016, n=2, color=c, k=.004), lambda: caja(p, (.1, .07, .012), .008, g, color=c, k=.004), lambda: elip(p, (.11, .09, .05), g, color=c, k=.004)][i % 4]())
    e('desechos', fs, .012, 330, 256)
def kelp():
    r = np.random.RandomState(3); fs = [curva([(0, 0, -.1), (.12, .05, 2.4), (-.1, .06, 5.0), (.1, -.04, 7.6), (0, 0, 9.6)], [.085, .075, .065, .05, .03], n=5, color='#7a7a26', k=.03)]; co = grad('#55702a', '#c9c04a', .4, 9.6)
    for i in range(26):
        z = .7+i*.345; a = i*2.4; l = 1.75*(1-.45*i/26); c = (math.cos(a)*.08, math.sin(a)*.08, z); fs += [placa([(0, .0), (.35*l, .15), (l, .06), (.62*l, -.1), (.2*l, -.08)], c, (math.cos(a), math.sin(a), .4), (0, 0, 1), .034, 2, borde=.8, color=co, k=.03), elip((c[0]*1.5, c[1]*1.5, z), (.085, .085, .11), color='#b5a83c', k=.03)]
    e('kelp', fs, .042, 1500, 512, zoom=1.2)
def boya():
    fr = lambda P: mezcla(np.tile(lin(RO), (len(P), 1)), lin(BL), paso(-.05, .05, np.sin(P[:, 2]*7+1)))
    e('boya', [elip((0, 0, .1), (.95, .95, .5), color=fr, k=.05), tz(.4, 1.9, .5, .2, color=fr, k=.08), cil((0, 0, 2.25), .22, .2, .06, color=AM, k=.03), elip((0, 0, 2.5), .2, color='#fff3b0', k=.02), *[curva([(.75*math.cos(a), .75*math.sin(a), -.2), (.95*math.cos(a), .95*math.sin(a), -3.2)], .035, color=OSC, k=.02) for a in (0, 1.571, 3.142, 4.712)], toro((0, 0, -3.2), 1.0, .1, color=AM, k=.03), *[toro((0, 0, -3.55-.35*i), .95-.12*i, .035, color='#3fae8a', k=.02) for i in range(3)], *[curva([(math.cos(a), math.sin(a), -3.2), (.66*math.cos(a), .66*math.sin(a), -4.3)], .035, color='#3fae8a', k=.02) for a in np.linspace(0, 6.283, 10, endpoint=False)], cil((0, 0, -4.3), .68, .05, .02, color='#2c7f66', k=.02)], .04, 2600, 512)
def jaula():
    fs = [caja((0, 0, z), (.95, .7, .05), .03, color='#7d6a55', k=.02) for z in (.05, 1.25)]+[cil((x, y, .65), .035, .62, .02, color='#93a0a3', k=.02) for x in np.linspace(-.88, .88, 7) for y in (-.64, .64)]+[cil((x, y, .65), .035, .62, .02, color='#93a0a3', k=.02) for x in (-.88, .88) for y in np.linspace(-.4, .4, 4)]+[toro((0, 0, 1.45), .2, .05, g=(90, 0, 0), color=RO, k=.02)]
    e('jaula', fs, .03, 1700, 512)
def arcade():
    pan = lambda P: mezcla(mezcla(np.tile(lin('#0d2630'), (len(P), 1)), lin('#6dffb0'), ((np.floor(P[:, 0]*14) % 3 == 0) & (np.floor(P[:, 2]*14) % 4 == 1)).astype(np.float32)), lin('#ff7a62'), paso(.07, .05, np.hypot(P[:, 0]-.1, P[:, 2]-1.42)))
    lado = placa([(-.45, 0), (.5, 0), (.5, 1.95), (-.32, 1.95), (-.5, 1.72), (-.2, 1.6), (-.12, 1.15), (-.52, .98), (-.45, .8)], (0, 0, 0), (0, 1, 0), (0, 0, 1), .48, 1, borde=1., color=lambda P: mezcla(np.tile(lin('#5a3fc0'), (len(P), 1)), lin('#ff5fa2'), paso(.05, .0, np.abs(np.sin(P[:, 2]*4+P[:, 1]*5))-.12)), k=.02)
    e('arcade', [lado, caja((0, -.17, 1.4), (.38, .06, .24), .02, (-8, 0, 0), color=pan, k=.004), caja((0, -.36, 1.83), (.4, .06, .09), .02, (-25, 0, 0), color='#ffe88a', k=.004), curva([(-.2, -.34, 1.06), (-.2, -.36, 1.2)], .02, color=OSC, k=.004), elip((-.2, -.36, 1.22), .045, color=RO, k=.004), *[elip((.08+.12*i, -.36, 1.09), (.04, .04, .025), color=c, k=.004) for i, c in enumerate((AM, TU))], caja((0, -.46, .5), (.14, .02, .17), .01, color=OSC, k=.004)], .02, 1200, 512, vistas=((20, 8), (150, 10)))
def cuevas():
    """Roca hueca con el mismo trazado que usa el juego para chocar. Color por vértice, sin textura propia."""
    for q in json.load(open(os.path.join(AQUI, '..', 'app', 'mundo', 'cuevas.json'))):
        limpiar(); T = lambda x, y, z: (x, -z, y) # Godot -> Blender
        B = [elip(T(*r[:3]), (r[3], r[5], r[4]), k=3.) for r in q['roca']]; H = [curva([T(*h[:3]), T(*h[3:6])], [h[6], h[7]], n=1, k=1.2, resta=True) for h in q['hueco']]
        for f in B: f.d = (lambda d: lambda P: d(P)-1.3*(ruido(P, .16)-.5)-.8*(ruido(P, .45)-.5))(f.d)
        for f in H: f.d = (lambda d: lambda P: d(P)-.15-.75*ruido(P+9, .5))(f.d); f.lo -= 1; f.hi += 1
        for f in B: f.lo[2] = -3.; f.lo[:2] -= 1; f.hi += 1
        fs = B+H; V, Q = mallar(fs, q['vox']); N = normales(fs, V, .15); ao = np.ones(len(V), np.float32)
        for d in (.8, 2., 4.): ao -= np.clip(d-campo(fs, V+N*d), 0, d)/d*.24
        hue = campo([F(f.d, f.lo, f.hi, k=1.2) for f in H], V); den = paso(1.2, -.2, hue); C = np.stack([np.clip(ao, .12, 1), den, ruido(V, .3)], 1)
        o = objeto(q['id'], V, Q, C.astype(np.float32)); activar(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, q['tris']/(len(Q)*2)); bpy.ops.object.modifier_apply(modifier='d')
        m = bpy.data.materials.new('cueva'); m.use_nodes = True; o.data.materials.append(m); nom = 'cueva_'+q['id']; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(SALIDA, nom+'.glb'), export_format='GLB', use_selection=True, export_yup=True, export_vertex_color='ACTIVE', export_all_vertex_colors=True)
        print('>>', nom, len(Q)*2, '->', q['tris'], [round(float(x), 1) for x in (*V.min(0), *V.max(0))], flush=True); guardar(nom)
if __name__ == '__main__': correr(dict(faro=faro, taller=taller, pesquero=pesquero, naufragio=naufragio, pedestal=pedestal, columna=columna, arco=arco, muro_basura=muro_basura, monton=monton, balsa=balsa, desechos=desechos, kelp=kelp, boya=boya, jaula=jaula, arcade=arcade, cuevas=cuevas))
