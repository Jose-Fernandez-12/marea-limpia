"""Arrecife realista: corales con sus pólipos, esponjas, abanicos, anémonas, pastos y algas, copiados de especies del Caribe y el Pacífico mexicano.
Uso: blender -b -P blender/arrecife_real.py -- nombre..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from realista import *
RGB = lambda r, g, b: np.array([r, g, b], np.float32)
def mz(a, b, t): return a+(b-a)*np.clip(t, 0, 1)[:, None]
def ll(q, c): return np.tile(np.float32(c), (len(q.P), 1))
def limpio(q, c, r, base=.25): # sedimento y alga en la base muerta del coral
    g = fbm(q.P, 6, 4); z = q.P[:, 2]; k = 1-paso(0, base, z+.25*(g-.5)); c = mz(c, mz(ll(q, (.10, .085, .045)), ll(q, (.05, .060, .022)), fbm(q.P, 14, 3)), k*.9); return c*(.86+.28*g)[:, None], np.full(len(q.P), r)+.15*k
def coral_rama(): # cuerno de ciervo (Acropora cervicornis)
    az = np.random.default_rng(11); P = []
    def crece(p, d, r, n, g):
        pts = [p]; q = p.copy()
        for i in range(n): d = d+az.normal(size=3)*.13+np.array([0, 0, .07]); d /= np.linalg.norm(d); q = q+d*r*2.6; pts.append(q)
        P.append(tubo('punta' if g == 0 else 'rama', pts, list(np.linspace(r, r*(.52 if g == 0 else .70), len(pts))), n=8*len(pts), seg=14))
        if g > 0:
            for k in range(az.integers(2, 4)): a = az.random()*2*math.pi; x = np.cross(d, [0, 0, 1.]); x /= np.linalg.norm(x)+1e-6; y = np.cross(d, x); nd = d*.55+(x*math.cos(a)+y*math.sin(a))*.85+np.array([0, 0, .25]); crece(pts[-1-(k % 2)], nd/np.linalg.norm(nd), r*.80, az.integers(3, 5), g-1)
    for k in range(15): R = .30*math.sqrt((k+.5)/15); a = k*2.39996; t = .15+1.0*(R/.30); d = np.array([math.cos(a)*t, math.sin(a)*t, 1.]); crece(np.array([math.cos(a)*R, math.sin(a)*R, -.14]), d/np.linalg.norm(d), .046, 4 if k < 8 else 3, 1)
    P.append(bola('rama', (0, 0, -.10), (.36, .34, .12), 40))
    def pinta(q): d1, d2, i = celdas(q.P, 30, .8); po = np.exp(-(d1/.20)**2); an = np.exp(-((d1-.27)/.08)**2); t = q.es('punta')*paso(.55, 1., q.a); c = mz(ll(q, (.29, .155, .060)), ll(q, (.44, .27, .125)), .5*i+.5*fbm(q.P, 5, 3)); c = mz(c, ll(q, (.62, .56, .42)), an*.35); c *= (1-.45*po)[:, None]; c = mz(c, ll(q, (.72, .66, .60)), t*.9); c, r = limpio(q, c, .72, .12); return c, r, 0, .0075*an-.0045*po
    return P, .0115, pinta, 2600, 1024, dict(suave=2)
def coral_cerebro(): # Diploria: valles y crestas en laberinto
    b = bola('c', (0, 0, .0), (.80, .74, .74), 200); b.V[:, 2] = np.where(b.V[:, 2] < 0, b.V[:, 2]*.55, b.V[:, 2]); b.V *= (1+.10*(fbm(b.V, 1.6, 3)-.5))[:, None]
    def pinta(q): w = q.P+.05*np.stack([fbm(q.P+k, 5, 3)-.5 for k in (0, 9, 17)], 1); f = fbm(w, 3.1, 2); f = (f-f.mean())/f.std(); s = np.sin(f*15.5); cr = paso(-.35, .75, s); su = np.exp(-((s-.98)/.10)**2); pe = np.abs(np.sin(np.arctan2(q.P[:, 1], q.P[:, 0])*110+q.P[:, 2]*150)); c = mz(ll(q, (.055, .105, .030)), ll(q, (.34, .235, .085)), cr); c *= (1-.35*su)[:, None]*(.88+.24*pe)[:, None]; c, r = limpio(q, c, .66, -.18); return c, r, 0, .036*cr-.010*su+.0020*pe
    return [b], .0105, pinta, 1500, 1024, dict(suave=1)
def coral_tubos(): # esponja tubular
    az = np.random.default_rng(5); P = []; T_ = []
    for k in range(9): a = k*2.4; R = .06+.034*k; h = .62+.75*az.random()*(1-k/14); p0 = np.array([math.cos(a)*R, math.sin(a)*R, -.18]); d = np.array([math.cos(a)*.16, math.sin(a)*.16, 0]); r = .085+.035*az.random(); tp = p0+d*1.9+np.array([0, 0, .2+h]); P.append(tubo('t', [p0, p0+d*.5+[0, 0, .2], p0+d*1.2+[0, 0, .2+h*.55], tp], [r*.70, r*.86, r, r*1.10], n=90, seg=40)); T_.append((tp, r*1.10))
    P.append(bola('t', (0, 0, -.16), (.30, .28, .10), 40))
    def pinta(q):
        g = fbm(q.P, 13, 4); d1, d2, i = celdas(q.P, 24, 1.); c = mz(ll(q, (.42, .22, .035)), ll(q, (.62, .42, .12)), g); po = np.exp(-(d1/.22)**2); c *= (1-.55*po)[:, None]; h = .010*(g-.5)-.010*po+.006*np.sin(q.P[:, 2]*60+g*5); 
        for tp, r in T_: d = np.linalg.norm(q.P[:, :2]-tp[:2], axis=1); z = tp[2]-q.P[:, 2]; m = (d < r*1.15)&(z < r*.5)&(z > -r); k = np.exp(-(d/(r*.66))**6)*m; h = np.where(m, h*(1-k)-k*r*2.1, h); c = np.where((k > .25)[:, None], c*(1-.90*k)[:, None], c); c = mz(c, ll(q, (.74, .56, .22)), m*np.exp(-((d-r*.86)/(r*.16))**2)*.6)
        c, r_ = limpio(q, c, .86, .04); return c, r_, 0, h
    return P, .0125, pinta, 2000, 1024, dict(suave=2)
def esponja_barril():
    b = torno('b', [(0, -.10), (.20, -.10), (.30, .0), (.42, .22), (.50, .55), (.50, .85), (.42, 1.08), (.36, 1.13), (.30, 1.08), (.26, .90), (.20, .55), (0, .45)], seg=200, sub=20); a = np.arctan2(b.V[:, 1], b.V[:, 0]); R = np.hypot(b.V[:, 0], b.V[:, 1]); w = 1+(.050*np.sin(a*17+3*fbm(b.V, 2, 2))+.05*np.sin(a*5+1))*paso(.18, .4, R); b.V[:, :2] *= w[:, None]
    def pinta(q): g = fbm(q.P, 9, 5); s = np.abs(fbm(q.P*np.array([1, 1, .35]), 9, 4)-.5)*2; c = mz(ll(q, (.14, .050, .036)), ll(q, (.34, .17, .13)), .35*g+.65*paso(0, .5, s)); d = np.hypot(q.P[:, 0], q.P[:, 1]); de = (d < .33)&(q.P[:, 2] > .4)&(q.N[:, 2]*0+np.sum(q.N[:, :2]*q.P[:, :2], 1) < 0); c[de] *= .30; c, r = limpio(q, c, .92, .10); return c, r, 0, .040*(paso(0, .42, s)-.6)+.012*(g-.5)
    return [b], .0135, pinta, 1500, 1024, dict(une=False)
def coral_mesa(): # Acropora de mesa
    az = np.random.default_rng(2); P = [tubo('pie', [(.1, 0, -.25), (.04, .02, .05), (0, 0, .30), (0, 0, .42)], [.20, .13, .16, .34], n=60, seg=40)]; d = torno('mesa', [(0, .36), (.45, .40), (.80, .47), (.93, .53), (.90, .57), (.5, .50), (0, .47)], seg=160, sub=16); a = np.arctan2(d.V[:, 1], d.V[:, 0]); d.V[:, :2] *= (1+.10*np.sin(a*3+1)+.07*np.sin(a*7)+.03*np.sin(a*13))[:, None]; d.V[:, 2] += .05*np.sin(d.V[:, 0]*3+1); P.append(d)
    def pinta(q): d1, d2, i = celdas(q.P*np.array([1, 1, .35]), 19, .85); ar = paso(.2, .7, q.N[:, 2])*q.es('mesa'); ra = np.exp(-(d1/.30)**2)*ar; e = fbm(q.P, 3, 3); R = np.hypot(q.P[:, 0], q.P[:, 1]); c = mz(ll(q, (.095, .070, .040)), ll(q, (.33, .23, .125)), .25+.75*ra); c = mz(c, ll(q, (.56, .46, .36)), ra*paso(.5, .9, i)*.6+paso(.80, .98, R)*.55); c, r = limpio(q, c, .74, .10); return c, r, 0, .050*ra*(.6+.7*i)+.010*(e-.5)-.012*(1-ar)*np.abs(np.sin(np.arctan2(q.P[:, 1], q.P[:, 0])*40))*q.es('mesa')
    return P, .0130, pinta, 1900, 1024, dict(suave=2)
def anemona():
    az = np.random.default_rng(8); P = [torno('pie', [(0, -.35), (.34, -.35), (.36, -.2), (.33, .0), (.42, .16), (.46, .22), (.34, .20), (0, .12)], seg=70, sub=6)]
    for k in range(76): R = .43*math.sqrt((k+.5)/76); a = k*2.39996; b = np.array([math.cos(a)*R, math.sin(a)*R, .16+.04*(R/.43)]); d = np.array([math.cos(a)*R*1.6, math.sin(a)*R*1.6, 1-.8*R]); d /= np.linalg.norm(d); L = .44+.22*az.random(); w = az.normal(size=3)*.07; fl = np.array([.10, .05, 0]); P.append(tubo('ten', [b, b+d*L*.4+w, b+d*L*.78-w*.6+fl*.5, b+d*L+fl+np.array([0, 0, .03])], [.030, .026, .022, .029], n=26, seg=10))
    def pinta(q): t = q.es('ten'); g = fbm(q.P, 22, 3); c = mz(ll(q, (.150, .105, .045)), ll(q, (.36, .30, .15)), q.a); c = mz(c, ll(q, (.42, .12, .30)), paso(.86, .95, q.a)); c = np.where(t[:, None], c, mz(ll(q, (.20, .075, .045)), ll(q, (.38, .20, .12)), np.abs(np.sin(q.b*2*math.pi*24)))); c *= (.8+.4*g)[:, None]; return c, np.where(t, .34, .6), 0, np.where(t, .002*np.sin(q.a*60), .012*np.abs(np.sin(q.b*2*math.pi*24)))
    return P, .009, pinta, 3000, 1024, dict(une=False)
def estrella():
    P = []
    for k in range(5): a = k*2*math.pi/5; d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); P.append(tubo('b', [d*0+[0, 0, .03], d*.12+[0, 0, .032], d*.24+s*.012*(k % 2)+[0, 0, .026], d*.35+s*.03*((k % 3)-1)+[0, 0, .018]], [.088, .066, .043, .014], plano=(1., .62), n=70, seg=30))
    def pinta(q): d1, d2, i = celdas(q.P, 62, .6); po = np.exp(-(d1/.33)**2)*paso(-.1, .4, q.N[:, 2]); R = np.hypot(q.P[:, 0], q.P[:, 1]); an = np.arctan2(q.P[:, 1], q.P[:, 0]); e = np.abs(np.angle(np.exp(1j*5*an)))/5*R; g = fbm(q.P, 14, 4); c = mz(ll(q, (.36, .055, .016)), ll(q, (.52, .15, .03)), g); c = mz(c, ll(q, (.66, .44, .22)), po*.75); c = mz(c, ll(q, (.60, .30, .10)), np.exp(-(e/.006)**2)*.5); c = mz(c, ll(q, (.60, .48, .33)), 1-paso(-.5, -.1, q.N[:, 2])); return c, .66, 0, .0068*po+.004*np.exp(-(e/.008)**2)
    return P, .0050, pinta, 900, 512, dict(suave=2)
def erizo():
    az = np.random.default_rng(3); P = [bola('c', (0, 0, .09), (.115, .115, .085), 40)]
    for k in range(96): z = 1-1.45*(k+.5)/96; a = k*2.39996; r = math.sqrt(max(0, 1-z*z)); d = np.array([r*math.cos(a), r*math.sin(a), z])+az.normal(size=3)*.06; d /= np.linalg.norm(d); L = .20+.12*az.random(); P.append(tubo('p', [d*.09+[0, 0, .09], d*(.09+L*.5)+[0, 0, .09], d*(.09+L)+[0, 0, .09]], [.0075, .0052, .0012], n=5, seg=5))
    def pinta(q): p = q.es('p'); c = np.where(p[:, None], mz(ll(q, (.012, .010, .016)), ll(q, (.055, .030, .070)), .5+.5*np.sin(q.a*34)), ll(q, (.016, .012, .018))); return c, np.where(p, .32, .7), 0, 0
    return P, .005, pinta, 1500, 512, dict(une=False)
def coral_luz(): # coral de la fosa: pólipos que brillan
    az = np.random.default_rng(21); P = [bola('b', (.1, 0, -.02), (.50, .46, .10), 40)]
    for k in range(30): R = .46*math.sqrt((k+.5)/30); a = k*2.39996; b = np.array([.1+math.cos(a)*R, math.sin(a)*R, .02]); h = .28+.55*az.random()*(1-R); d = np.array([math.cos(a)*R*.5, math.sin(a)*R*.5, 1]); d /= np.linalg.norm(d); P += [tubo('t', [b, b+d*h*.6, b+d*h], [.040, .026, .030], n=16, seg=12), bola('l', tuple(b+d*(h+.028)), (.050, .050, .040), 18)]
    def pinta(q): l = q.es('l'); g = fbm(q.P, 20, 3); c = mz(ll(q, (.05, .055, .075)), ll(q, (.15, .13, .17)), g); c[l] = mz(ll(q, (.10, .52, .56)), ll(q, (.55, .85, .80)), paso(.3, 1, q.a*0+q.N[:, 2]))[l]; an = np.abs(np.sin(q.b*2*math.pi*8)); return c, np.where(l, .18, .6), 0, l*.004*an
    return P, .010, pinta, 1500, 512, dict(une=False)
def cristal(): # selenita: prismas que nacen de la misma roca
    az = np.random.default_rng(9); P = []
    for k in range(11): a = k*2.4; t = (.12+.085*k)*(.5 if k < 3 else 1); d = np.array([math.cos(a)*t, math.sin(a)*t, 1]); d /= np.linalg.norm(d); L = (1.75-.10*k)*(.75+.4*az.random()); r = .155-.008*k; c = torno('p', [(0, -.3), (r, -.3), (r*1.02, L*.80), (r*.40, L*.95), (0, L)], (math.cos(a)*.10*(k > 0)+d[0]*.1, math.sin(a)*.10*(k > 0), 0), tuple(d), 6, 14); P.append(c)
    P.append(bola('roca', (0, 0, -.12), (.62, .55, .20), 50))
    def pinta(q): p = q.es('p'); g = fbm(q.P*np.array([1, 1, .22]), 9, 4); v = np.exp(-(np.abs(fbm(q.P, 4, 3)-.5)/.018)**2); c = mz(ll(q, (.36, .44, .47)), ll(q, (.70, .76, .76)), g); c = mz(c, ll(q, (.88, .92, .92)), v*.7); f = fbm(q.P, 7, 4); c = np.where(p[:, None], c, mz(ll(q, (.055, .050, .045)), ll(q, (.15, .13, .11)), f)); return c, np.where(p, .10+.22*v, .85), 0, np.where(p, .0030*(g-.5), .06*(f-.5))
    return P, .016, pinta, 900, 512, dict(une=False)
def estalactita():
    az = np.random.default_rng(6); P = []
    for k, (x, y, L, r) in enumerate([(0, 0, 2.4, .30), (.34, .12, 1.5, .19), (-.30, .22, 1.15, .17), (.10, -.36, 1.7, .20), (-.36, -.22, .8, .14), (.44, -.28, .6, .11)]): P.append(tubo('e', [(x, y, .5), (x*1.0, y, .1), (x*1.02+.02, y, -L*.4), (x*1.0, y+.02, -L*.8), (x, y, -L)], [r*1.6, r*1.15, r*.62, r*.27, r*.05], n=130, seg=36))
    P.append(bola('e', (0, 0, .42), (.70, .62, .22), 40))
    def pinta(q): an = fbm(q.P*np.array([1, 1, 3.2]), 5, 3); f = fbm(q.P*np.array([2.2, 2.2, .3]), 6, 4); s = np.sin(q.P[:, 2]*34+an*9); c = mz(ll(q, (.16, .115, .075)), ll(q, (.44, .37, .28)), .5*f+.5*an); c = mz(c, ll(q, (.62, .57, .48)), paso(.4, 1., s)*.35); return c, .34+.3*f, 0, .016*s*.5+.045*(f-.5)
    return P, .017, pinta, 900, 512, dict(suave=2)
# ---------- Hojas recortadas ----------
def coral_abanico(): # gorgonia: ramas que crecen buscando espacio
    T = 1024; az = np.random.default_rng(4); n = 5200; at = az.random((n, 2)); c = np.array([.5, .52]); at = at[(((at-c)/np.array([.47, .46]))**2).sum(1)+.10*np.sin(np.arctan2(at[:, 1]-c[1], at[:, 0]-c[0])*7) < .98]; N = [np.array([.5, .0])]; par = [-1]; di, dk, ps = .030, .0105, .0068; from mathutils.kdtree import KDTree
    for it in range(210):
        kd = KDTree(len(N)); [kd.insert((*p, 0), i) for i, p in enumerate(N)]; kd.balance(); ac = {}; viv = np.ones(len(at), bool)
        for k, a in enumerate(at):
            _, i, d = kd.find((*a, 0)); 
            if d < dk: viv[k] = False
            elif d < .20 if it < 60 else d < .06: v = a-N[i]; ac.setdefault(i, []).append(v/(d+1e-9))
        at = at[viv]
        if not ac: break
        for i, v in ac.items(): d = np.sum(v, 0)+az.normal(size=2)*.25; d /= np.linalg.norm(d)+1e-9; N.append(N[i]+d*ps); par.append(i)
        if len(at) == 0 or len(N) > 16000: break
    N = np.array(N); ho = np.zeros(len(N)); hij = np.bincount([p for p in par if p >= 0], minlength=len(N)); ho[hij == 0] = 1
    for i in range(len(N)-1, 0, -1): ho[par[i]] += ho[i]
    gr = .0019*np.clip(ho, 1, None)**.36; gr = np.clip(gr, .0021, .022); M = np.zeros((T, T), np.float32); H = np.zeros((T, T), np.float32)
    for i in range(1, len(N)):
        a, b, r = N[i], N[par[i]], gr[i]; lo = np.floor((np.minimum(a, b)-r*1.6)*T).astype(int); hi = np.ceil((np.maximum(a, b)+r*1.6)*T).astype(int)+1; lo = np.clip(lo, 0, T-1); hi = np.clip(hi, 1, T); y, x = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]; p = np.stack([(x+.5)/T, (y+.5)/T], 2); v = b-a; t = np.clip(((p-a)@v)/(v@v+1e-12), 0, 1); d = np.linalg.norm(p-a-t[..., None]*v, axis=2)/r; s = np.s_[lo[1]:hi[1], lo[0]:hi[0]]; M[s] = np.maximum(M[s], np.clip(1.6-d, 0, 1)); H[s] = np.maximum(H[s], np.sqrt(np.clip(1-d*d, 0, 1))*r)
    g, g2 = ruido2(T, 4, 1), ruido2(T, 90, 2); c = np.float32([.36, .075, .185])*(1+.22*g+.16*g2)[..., None]; c = c*(1-.5*np.clip(H/.012, 0, 1))[..., None]+np.float32([.12, .045, .05])*(.5*np.clip(H/.012, 0, 1))[..., None]; im = {'color': srgb(np.clip(c, .004, 1)), 'normal': normal2(H*T+.35*g2, .9), 'orm': np.stack([M, np.full((T, T), .78), np.zeros((T, T))], 2)}; R = Tiras()
    for k, (W, Hh, y0, a) in enumerate([(.82, 1.52, 0, 0), (.50, .92, .13, .55)]):
        m = 9; k0 = len(R.V)
        for i in range(m):
            for j in range(m): u, v = j/(m-1), i/(m-1); x = (u-.5)*2*W; y = y0+.16*math.cos(u*3.1)*v+.10*math.sin(u*5+v*3+k)*v; R.V.append(np.array([x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a), -.14+v*Hh])); R.U.append((u, v))
        R.F += [(k0+i*m+j, k0+i*m+j+1, k0+(i+1)*m+j+1, k0+(i+1)*m+j) for i in range(m-1) for j in range(m-1)]
    print('>> abanico', len(N), 'nodos'); return tejido(R.malla('coral_abanico'), im)
def tex_hojas(T, col, claro, borde=0., nervio=0., sem=1, tallo=(.10, .085, .035)): # izquierda: hoja; derecha: tallo
    y, x = np.mgrid[0:T, 0:T]/T; u, v = x/.75, y; g, g2, g3 = ruido2(T, 5, sem), ruido2(T, 40, sem+1), ruido2(T, 16, sem+2); an = np.where(v < .12, .25+.75*np.sqrt(np.clip(v/.12, 0, 1)), 1)*np.sqrt(np.clip((1-v)/.30, 0, 1)*np.clip(2-(1-v)/.30, 0, 1)*(v > .70)+(v <= .70)); d = np.abs(u-.5)*2; di = borde*(np.abs(((v*22) % 1)-.5)*2); m = np.clip((an*(.93-di)-d)*T*.09+.5, 0, 1); ven = np.sin((u-.5)*70+g3*.5)*.5+.5; c = np.float32(col)+(np.float32(claro)-np.float32(col))*np.clip(.35+.22*g+.25*ven+.35*v, 0, 1)[..., None]; ma = np.clip((g2*.5+g*.5-.65)*1.5, 0, 1); c = c*(1-.6*ma)[..., None]+np.float32([.36, .31, .20])*(.6*ma)[..., None]; c = c*(1-.35*np.exp(-(d/.05)**2)*(nervio > 0))[..., None]; h = .5*ven+nervio*np.exp(-(d/.07)**2)+.5*g3*.4+g2*.12; ta = x > .77; c = np.where(ta[..., None], np.float32(tallo)*(1+.25*g2+.2*g)[..., None], c); m = np.where(ta, 1., np.where(x > .75, 0, m)); return {'color': srgb(np.clip(c, .003, 1)), 'normal': normal2(h, 1.4), 'orm': np.stack([m, np.full((T, T), .46), np.zeros((T, T))], 2)}
def curva_hoja(p, a, L, cae, n, giro=0., ond=0., s=0.): # hoja que sale de p con rumbo a y se dobla
    C, X = [], []; q = np.array(p, float); el = cae[0]
    for i in range(n): t = i/(n-1); C.append(q.copy()); e = cae[0]+(cae[1]-cae[0])*t; d = np.array([math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e)]); x = np.array([-math.sin(a), math.cos(a), 0]); up = np.cross(d, x); tw = giro*t+ond*math.sin(t*9+s); X.append(x*math.cos(tw)+up*math.sin(tw)); q = q+d*L/(n-1)
    return C, X
def pasto(): # Thalassia: cintas con epífitas
    az = np.random.default_rng(3); R = Tiras()
    for k in range(30): a = az.random()*2*math.pi; r = .36*math.sqrt(az.random()); L = .75+.55*az.random(); C, X = curva_hoja((math.cos(a)*r, math.sin(a)*r, -.08), az.random()*2*math.pi, L, (1.45, .75+.5*az.random()), 6, az.normal()*.8); R.hoja(C, X, [.030*(1-.35*(i/5)**3) for i in range(6)], (0, .75, .12, 1))
    return tejido(R.malla('pasto'), tex_hojas(512, (.030, .070, .012), (.115, .175, .040), sem=2))
def kelp(): # kelp gigante: tallo, flotadores y láminas onduladas
    az = np.random.default_rng(7); R = Tiras()
    for f in range(3):
        a0 = f*2.1; ts = np.linspace(0, 1, 16); C = [np.array([math.cos(a0)*(.10+.45*t)+.22*math.sin(t*5+f*2), math.sin(a0)*(.10+.45*t)+.20*math.sin(t*4+f), -.15+t*(9.3-f*1.5)]) for t in ts]; R.tubo(C, [.045-.018*t for t in ts], (.79, .99, 0, 8), 5); n = 17-f*3
        for k in range(n):
            t = (k+1.2)/(n+.4); i = min(int(t*15), 14); q = C[i]+(C[i+1]-C[i])*(t*15-i); a = k*2.4+f; d = np.array([math.cos(a), math.sin(a), .35]); L = .85+.75*az.random()+.4*(1-t); R.tubo([q, q+d*.06, q+d*.13, q+d*.19, q+d*.23], [.012, .030, .048, .030, .012], (.79, .99, 0, .3), 5); Ch, X = curva_hoja(q+d*.22, a, L, (.55, -.45+.5*az.random()), 6, az.normal()*.7, .38, k); R.hoja(Ch, X, [.045, .13, .165, .16, .12, .03], (0, .75, 0, 1))
    return tejido(R.malla('kelp'), tex_hojas(512, (.075, .060, .010), (.235, .175, .035), .10, .3, 5))
def alga(): # sargazo de fondo
    az = np.random.default_rng(9); R = Tiras()
    for f in range(4):
        a0 = f*1.6; ts = np.linspace(0, 1, 8); C = [np.array([math.cos(a0)*(.06+.36*t*t)+.05*math.sin(t*7+f), math.sin(a0)*(.06+.36*t*t), -.12+t*(3.0-f*.42)]) for t in ts]; R.tubo(C, [.020-.010*t for t in ts], (.79, .99, 0, 4), 4); n = 24-f*3
        for k in range(n): t = (k+1)/(n+.3); i = min(int(t*7), 6); q = C[i]+(C[i+1]-C[i])*(t*7-i); a = k*2.4+f; Ch, X = curva_hoja(q, a, .34+.22*az.random(), (.7, .05+.6*az.random()), 4, az.normal()*.5, .3, k); R.hoja(Ch, X, [.018, .062, .060, .010], (0, .75, 0, 1))
    return tejido(R.malla('alga'), tex_hojas(512, (.090, .062, .012), (.250, .175, .040), .16, .4, 8))
HOJAS = ('coral_abanico', 'pasto', 'kelp', 'alga')
if __name__ == '__main__':
    for n in sys.argv[sys.argv.index('--')+1:]:
        limpiar(); t0 = time.time(); r = globals()[n]()
        if n in HOJAS: o = r
        else: P, vox, pinta, tris, tex, k = r; h = alto(n, P, vox, pinta, **k); o = ligero(n, [h], tris, 66); hornear(o, [h], tex, jaula=vox*3.2, ao=.7, muestras=32); quitar(h)
        if not os.environ.get('PRUEBA'): exportar(n, o, jpg=True)
        if os.environ.get('FOTO') and n not in HOJAS: retrato(n, ((35, 18),), tam=300, asp=1., carpeta=os.environ['FOTO'])
        print(f'>> {n} listo {time.time()-t0:.0f} s, {sum(len(p.vertices)-2 for p in o.data.polygons)} triángulos', flush=True)
