import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
import random
cual = sys.argv[sys.argv.index('--')+1]; limpiar(); rnd = random.Random(sum(map(ord, cual)))
def grad(a, b, z0, z1, moteado=None):
    def f(P):
        c = mezcla(np.tile(lin(a), (len(P), 1)), lin(b), paso(z0, z1, P[:, 2]+.08*(ruido(P, 6)-.5)))
        return mezcla(c, lin(moteado), paso(.66, .74, ruido(P, 26))*.7) if moteado else c
    return f
def fin(fs, vox, tris, tex=512, rug=.7, ao=.7, zoom=1., v=((30, 18), (120, 8))): esculpir(cual, fs, vox=vox, tris=tris, tex=tex, rug=rug, ao=ao, normal=False); exportar(cual); guardar(cual); foto(cual, v, zoom=zoom, tam=360)

def rama():
    fs = []; col = grad('#c93a63', '#ff9e8a', .1, 1.35)
    def crece(p, d, r, l, n):
        q = p+d*l; m = (p+q)/2+np.array([rnd.uniform(-.05, .05) for _ in range(3)]); fs.append(curva([p, m, q], [r, r*.88, r*.76], n=4, color=col, k=.07))
        if n == 0: fs.append(elip(q, r*1.12, color=lambda P: np.tile(lin('#ffe9d2'), (len(P), 1)), k=.05)); return
        g = rnd.uniform(0, 6.28)
        for i in range(3 if n == 2 else 2): a = g+i*6.283/(3 if n == 2 else 2); e = d+np.array([math.cos(a), math.sin(a), .3])*rnd.uniform(.5, .75); crece(q, e/np.linalg.norm(e), r*.76, l*rnd.uniform(.72, .9), n-1)
    [crece(np.array([math.cos(a)*.08, math.sin(a)*.08, -.1]), np.array([math.cos(a)*.55, math.sin(a)*.55, 1.])/1.14, .115, .42, 2) for a in (.4, 2.5, 4.6)]; fs.append(elip((0, 0, -.04), (.32, .3, .13), color='#b0345a', k=.12)); fin(fs, .02, 1900)
def cerebro():
    f = elip((0, 0, .18), (.78, .7, .56), color='#ffffff', k=.1); d0 = f.d
    def g(P): q = P*11+2.2*np.stack([ruido(P, 3), ruido(P+5, 3), ruido(P+9, 3)], 1); return np.abs(np.sin(q[:, 0])*np.cos(q[:, 1])+np.sin(q[:, 1])*np.cos(q[:, 2])+np.sin(q[:, 2])*np.cos(q[:, 0]))
    f.d = lambda P: d0(P)-.035*paso(.1, .8, g(P)); f.color = lambda P: mezcla(np.tile(lin('#8a3b8f'), (len(P), 1)), lin('#ffa6d9'), paso(.12, .6, g(P))); fin([f], .017, 1300)
def abanico():
    fs = []; col = grad('#7a2fd0', '#e08bff', .1, 1.5)
    def crece(p, a, r, l, n):
        q = p+np.array([math.sin(a), 0, math.cos(a)])*l; fs.append(curva([p, (p+q)/2+np.array([0, rnd.uniform(-.03, .03), 0]), q], [r, r*.9, r*.8], n=3, color=col, k=.035))
        if n:
            for s in (-1, 0, 1) if n > 2 else (-1, 1): crece(q, a+s*rnd.uniform(.32, .5), r*.82, l*.84, n-1)
    crece(np.array([0, 0, -.1]), 0, .085, .4, 4); fs.append(elip((0, 0, -.02), (.22, .16, .1), color='#5a249c', k=.08)); fin(fs, .019, 2000)
def tubos():
    fs = []
    for x, y, h, r in ((0, 0, 1.25, .2), (.38, .08, .9, .17), (-.3, .2, 1.0, .165), (.06, -.34, .68, .155), (-.32, -.2, .5, .13), (.33, -.32, .42, .11)):
        a, b = x*1.25, y*1.25; fs.append(curva([(x*.6, y*.6, -.1), (x, y, h*.5), (a, b, h)], [r*.8, r*.95, r*1.12], n=5, color=grad('#e08a12', '#ffe25e', .05, 1.1, '#fff3a8'), k=.07)); fs.append(toro((a, b, h+r*.55), r*.72, r*.34, color='#fff0a0', k=.04)); fs.append(curva([(a, b, h+.5), (x, y, h*.35)], [r*.66, r*.42], n=3, k=.03, resta=True)); fs.append(F(fs[-1].d, fs[-1].lo, fs[-1].hi, '#8a4308', solo_color=True))
    fin(fs, .019, 1700)
def anemona():
    fs = [curva([(0, 0, -.1), (0, 0, .28)], [.42, .5], color=grad('#7d2a78', '#c0509a', 0, .4), k=.08), elip((0, 0, .5), (.5, .5, .12), color='#ffb3a0', k=.08)]
    for i in range(34): r = math.sqrt((i+.5)/34)*.5; a = i*2.4; c, s = math.cos(a), math.sin(a); t = .34+.12*rnd.random(); o = rnd.uniform(.25, .5); fs += [curva([(c*r, s*r, .45), (c*(r+o*r*.8), s*(r+o*r*.8), .5+t*.6), (c*(r*1.7+.02), s*(r*1.7+.02), .5+t)], [.06, .05, .042], n=3, color=grad('#ff8f86', '#ffe0b8', .5, .95), k=.03), elip((c*(r*1.7+.02), s*(r*1.7+.02), .52+t), .062, color='#ff5fae', k=.015)]
    fin(fs, .017, 2600)
def roca(n):
    fs = []
    for i in range(6 if n else 5): a = i*1.3+n; r = (.0 if i == 0 else .5); fs.append(elip((math.cos(a)*r*1.1, math.sin(a)*r, .12+.16*(i % 3)*(1.6 if n else 1)), (.62-.05*i, .5-.03*i, (.62 if n else .42)-.04*i), (rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(0, 180)), color='#ffffff', k=.16))
    def col(P):
        N = normales(base, P, .02); c = mezcla(np.tile(lin('#8d7468'), (len(P), 1)), lin('#c9a88c'), ruido(P, 3)); c = mezcla(c, lin('#6d5a5c'), paso(.55, .75, ruido(P+4, 8))*.6); c = mezcla(c, lin('#74a86a'), paso(.35, .85, N[:, 2]+.5*(ruido(P, 5)-.5))*.75); return mezcla(c, lin('#ff9fa8'), paso(.74, .79, ruido(P+20, 7))*.8)
    base = list(fs)
    for f in fs: d0 = f.d; f.d = (lambda d0: lambda P: d0(P)-.05*(ruido(P, 4)-.5)-.02*(ruido(P, 11)-.5))(d0); f.color = col
    fin(fs, .024, 900)
def pasto():
    fs = []
    for i in range(9): a = i*2.4; r = .05+.03*i; h = .7+.5*rnd.random(); b = rnd.uniform(.12, .35); c, s = math.cos(a), math.sin(a); fs.append(curva([(c*r, s*r, -.08), (c*(r+b*.3), s*(r+b*.3), h*.55), (c*(r+b), s*(r+b), h)], [.045, .04, .008], n=4, color=grad('#1f7a55', '#b6f06a', 0, 1.1), k=.02))
    fin(fs, .014, 700, 256)
def alga():
    fs = [curva([(0, 0, -.1), (.08, .03, 1), (-.05, 0, 2), (.05, .04, 3.2)], [.05, .045, .04, .02], n=5, color='#4f7a2c', k=.03)]
    for i in range(15): z = .35+i*.195; a = i*2.4; c, s = math.cos(a), math.sin(a); l = .5*(1-.35*i/15); fs += [elip((c*l*.75, s*l*.75, z+.14), (l*.62, .1, .025), (0, -24, math.degrees(a)), color=grad('#5a8a2a', '#d2dc58', .2, 3.2), k=.04), elip((c*.09, s*.09, z), .055, color='#e0c24a', k=.03)]
    fin(fs, .024, 1100, 512, zoom=1.2)
# ---- Basura ----
def botella():
    A = '#a5e9ee'; an = lambda P: mezcla(np.tile(lin(A), (len(P), 1)), lin('#e6ffff'), paso(.25, .45, np.abs((P[:, 2]*7) % 1-.5)))
    fin([curva([(0, 0, -.42), (0, 0, .12), (0, 0, .32), (0, 0, .46)], [.19, .2, .12, .075], n=4, color=an, k=.03), cil((0, 0, -.56), .19, .06, .03, color=A, k=.05), cil((0, 0, -.1), .212, .13, .015, color=lambda P: mezcla(np.tile(lin('#ffffff'), (len(P), 1)), lin('#2f8df0'), paso(.03, .02, np.abs(P[:, 2]+.1+.05*np.sin(np.arctan2(P[:, 1], P[:, 0])*3)))), k=.01), cil((0, 0, .53), .095, .055, .015, color='#ff4b4b', k=.01)], .012, 700, 256, .25, .4)
def lata():
    eti = lambda P: mezcla(mezcla(np.tile(lin('#19b8a6'), (len(P), 1)), lin('#ffd93b'), paso(.0, .02, P[:, 2]+.1)), lin('#ff6a3d'), paso(.115, .1, np.hypot(np.arctan2(P[:, 1], P[:, 0])*.24+.36, P[:, 2]-.06)))
    f = cil((0, 0, 0), .24, .36, .03, color=eti, k=.02); d0 = f.d; f.d = lambda P: d0(P)+.05*np.exp(-(((P[:, 0]-.24)/.12)**2+(P[:, 1]/.16)**2+((P[:, 2]-.05)/.12)**2)); fin([f, toro((0, 0, .36), .205, .022, color='#dfe8ea', k=.015), toro((0, 0, -.36), .205, .022, color='#dfe8ea', k=.015), cil((0, 0, .35), .19, .012, .006, color='#c5d0d4', k=.01), elip((.05, 0, .37), (.075, .04, .014), color='#f4f8f8', k=.005)], .012, 700, 256, .3, .5)
def bolsa():
    f = elip((0, 0, -.05), (.42, .3, .46), color=grad('#cfe6f2', '#ffffff', -.4, .3), k=.1); d0 = f.d; f.d = lambda P: d0(P)-.05*(ruido(P, 6)-.5)-.035*np.sin(np.arctan2(P[:, 1], P[:, 0])*7+P[:, 2]*4)*paso(-.4, .4, P[:, 2]); L = [toro((.2, 0, .5), .15, .038, g=(90, 0, 0), e=(1, 1.35, 1), color='#ff7d9c', k=.05)]; fin([f, elip((0, 0, .33), (.3, .16, .12), color='#ffffff', k=.1)]+L+[espejo(x) for x in L], .014, 900, 256, .5)
def llanta():
    f = toro((0, 0, 0), .56, .23, color='#ffffff', k=.02); d0 = f.d
    def h(P): a = np.arctan2(P[:, 1], P[:, 0]); r = np.hypot(P[:, 0], P[:, 1]); return paso(.55, .72, r)*paso(.15, .5, np.abs(np.sin(a*13+np.sign(P[:, 2])*.7)))
    f.d = lambda P: d0(P)-.03*h(P); f.color = lambda P: mezcla(mezcla(np.tile(lin('#23262e'), (len(P), 1)), lin('#4a505c'), h(P)*.8), lin('#7fae72'), paso(.66, .76, ruido(P, 5))*.7); fin([f, toro((0, 0, 0), .345, .035, e=(1, 1, 2.2), color='#aeb9bf', k=.03)], .017, 900, 256, .8, v=((30, 45), (120, 10)))
def bidon(): fin([caja((0, 0, 0), (.36, .22, .42), .1, color='#2f7df2', k=.02), caja((0, -.2, -.02), (.24, .045, .26), .04, color=lambda P: mezcla(np.tile(lin('#ffd93b'), (len(P), 1)), lin('#1b2a4a'), paso(.012, .0, np.abs(np.abs(P[:, 0])*1.5+P[:, 2]-.1)-.04)*(P[:, 2] > -.16)), k=.01), curva([(-.2, 0, .4), (-.18, 0, .56), (.02, 0, .56), (.06, 0, .4)], .05, color='#2f7df2', k=.05), cil((.23, 0, .47), .085, .07, .02, color='#ff5a45', k=.02)], .016, 800, 256, .4)
def red():
    fs = []; h = lambda x, y: .16*math.sin(x*3+1)+.12*math.cos(y*3.4); c = '#35c989'
    for i in range(-3, 4): u = i*.27; fs += [curva([(u, y, h(u, y)) for y in (-.95, -.5, 0, .5, .95)], .034, n=3, color=c, k=.03), curva([(x, u, h(x, u)) for x in (-.95, -.5, 0, .5, .95)], .034, n=3, color=c, k=.03)]
    fs += [elip((x, y, h(x, y)+.03), (.14, .14, .11), color='#ff7a35', k=.02) for x, y in ((.92, .81), (-.92, .81), (.92, -.81), (-.92, -.81), (0, .92))]; fin(fs, .018, 1700, 256, .7)
# ---- Construcciones ----
def barco():
    MA, RO, CR = '#b9713c', '#f04e3a', '#fff6e2'; pts = [(0, 4.4, .1), (0, 2.4, -.15), (0, 0, -.25), (0, -2.6, -.1), (0, -4.6, .45)]; c = curva(pts, [1.25, 1.7, 1.85, 1.45, .3], n=6, color=lambda P: mezcla(np.tile(lin(RO), (len(P), 1)), lin(CR), paso(-.05, .02, P[:, 2]-.02*P[:, 1]**2*.5)), k=.1); tapa = caja((0, 0, 2.2), (3, 6, 1.6), .1, k=.05, resta=True)
    fin([c, tapa, caja((0, 0, .55), (1.55, 3.6, .1), .08, color=MA, k=.05), curva([(1.72, 3.6, .62), (1.9, 0, .6), (1.4, -3, .72), (.1, -4.75, .95), (-1.4, -3, .72), (-1.9, 0, .6), (-1.72, 3.6, .62)], .13, n=5, color=CR, k=.05), caja((0, .9, 1.45), (1.0, 1.25, .85), .22, color=CR, k=.04), caja((0, .9, 2.4), (1.25, 1.55, .14), .12, color=RO, k=.03), cil((0, -.36, 1.6), .32, .06, .03, g=(90, 0, 0), color='#7fdfe6', k=.01), curva([(0, 4.6, -.2), (0, 4.75, -1.9)], [.12, .1], color=MA, k=.05), elip((0, 4.95, -1.75), (.62, .06, .16), (0, 35, 0), color='#ffd23e', k=.06), elip((0, 4.95, -1.75), (.16, .06, .62), (0, 35, 0), color='#ffd23e', k=.06), curva([(0, 3.6, -1.75), (0, 0, -2.15), (0, -3.6, -1.3)], .1, color='#c93a2c', k=.12)], .055, 4200, 1024, .5, v=((30, -18), (120, 14)))
def canasta():
    fs = [toro((0, 0, 0), 1.7, .13, color='#ffc928', k=.04), toro((0, 0, -1.3), 1.15, .1, color='#ffc928', k=.04), cil((0, 0, -1.36), 1.12, .05, .04, color='#d9a566', k=.05)]
    for i in range(12): a = i*math.pi/6; c, s = math.cos(a), math.sin(a); fs.append(curva([(c*1.7, s*1.7, 0), (c*1.52, s*1.52, -.7), (c*1.15, s*1.15, -1.3)], .055, n=4, color='#f3dfb4', k=.05))
    for i in range(4): a = i*math.pi/2+.4; fs.append(curva([(math.cos(a)*1.7, math.sin(a)*1.7, 0), (math.cos(a)*.5, math.sin(a)*.5, 3.6)], .045, n=2, color='#f3dfb4', k=.03)); fs.append(elip((math.cos(a)*1.72, math.sin(a)*1.72, .04), .2, color='#ff5e3a', k=.03))
    fin(fs, .04, 3600, 512, .6, v=((30, 20), (30, -25)))
def marco():
    def pie(P): c = mezcla(np.tile(lin('#8fa39b'), (len(P), 1)), lin('#c2cfc2'), ruido(P, 1.6)); c = mezcla(c, lin('#5f7a74'), paso(.5, .75, ruido(P+7, 4))*.55); return mezcla(c, lin('#6fbf7c'), paso(.6, .68, ruido(P+2, 2.2)+.12*paso(2, 6.5, P[:, 2])-.06)*.85)
    fs = [caja((0, 0, .1), (3.4, 1.0, .5), .2, color=pie, k=.06), caja((0, .35, 3.4), (2.6, .28, 3.0), .1, color=pie, k=.06)]
    for s in (-1, 1): fs += [caja((s*2.95+.05*math.sin(j*5), 0, 1.1+j*1.12), (.56, .66, .54), .17, g=(0, 0, 4*math.sin(j*9+s)), color=pie, k=.035) for j in range(5)]
    fs += [caja((x, 0, 6.75), (.86, .76, .5), .2, g=(0, 3*math.sin(x*4), 0), color=pie, k=.035) for x in (-2.6, -.87, .87, 2.6)]; fs += [elip((0, -.1, 7.6), (.62, .4, .62), color='#8fe3d0', k=.05), toro((0, -.1, 7.6), .66, .16, g=(90, 0, 0), color=pie, k=.05)]
    for s in (-1, 1): fs += [curva([(s*3.1, -.3, .3), (s*3.55, -.75, 1.2), (s*3.0, -.8, 2.3), (s*3.4, -.72, 3.4)], [.13, .12, .1, .05], color='#4aa86a', k=.04), elip((s*3.0, -.85, 2.3), (.24, .12, .24), color='#ff8fa3', k=.03), elip((s*3.4, -.72, 3.45), (.2, .12, .2), color='#ffd23e', k=.03)]
    fin(fs, .055, 4200, 1024, .8)
def pato():
    A = '#ffcf1f'; ojo = lambda P: mezcla(np.tile(lin('#12181c'), (len(P), 1)), lin('#ffffff'), paso(.09, .06, np.linalg.norm(np.abs(P)*np.array([1, 0, 1])+np.array([0, 1, 0])*P-np.array([.62, -1.62, 3.62]), axis=1)))
    fs = [elip((0, .1, 1.1), (1.35, 1.75, 1.15), color=A, k=.3), elip((0, 1.6, 1.8), (.55, .8, .45), (38, 0, 0), color=A, k=.5), elip((0, -.75, 3.1), (1.02, 1.0, .98), color=A, k=.35), elip((0, -1.75, 2.95), (.5, .5, .15), (6, 0, 0), color='#ff7a1f', k=.06), elip((0, -1.68, 2.74), (.4, .4, .1), (-10, 0, 0), color='#f0600f', k=.04), toro((0, -.62, 4.0), .52, .14, color='#ffe28a', k=.03)]+[elip((math.cos(i*1.257)*.56, -.62+math.sin(i*1.257)*.56, 4.3), (.13, .13, .3), color='#ffe28a', k=.06) for i in range(5)]+[elip((math.cos(i*1.257)*.58, -.62+math.sin(i*1.257)*.58, 4.62), .1, color='#ff4f7a', k=.02) for i in range(5)]
    for x in (-1, 1): fs += [elip((x*.56, -1.5, 3.45), (.2, .16, .24), color=ojo, k=.02), elip((x*1.28, .3, 1.35), (.28, .95, .6), (18, 0, x*-8), color='#ffbb0a', k=.12)]
    fin(fs, .05, 3200, 512, .3)
{'coral_rama': rama, 'coral_cerebro': cerebro, 'coral_abanico': abanico, 'coral_tubos': tubos, 'roca_a': lambda: roca(0), 'roca_b': lambda: roca(1)}.get(cual, globals().get(cual))()
