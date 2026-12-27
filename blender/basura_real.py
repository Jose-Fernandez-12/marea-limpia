"""Basura marina modelada a mano con materiales reales: plástico, vidrio, unicel, hule, óxido, algas y percebes.
Uso: blender -b -P blender/basura_real.py -- nombre..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from realista import *
from realista import _nodos
RGB = lambda r, g, b: np.array([r, g, b], np.float32)
def mz(a, b, t): return a+(b-a)*np.clip(t, 0, 1)[:, None]
def llena(q, c): return np.tile(np.float32(c), (len(q.P), 1))
def vieja(q, c, r, m=0., alga=.3, limo=.3, e=6.):
    """Limo claro arriba, algas en manchas, y todo más áspero donde se pegaron."""
    P = q.P*e; f = fbm(P, 1.1, 4); g = fbm(P, 5, 3); n = len(P); r, m = (np.broadcast_to(np.float32(x), (n,)).copy() for x in (r, m)); fa = paso(.98-alga*.55, 1.16-alga*.5, f+.38*paso(-.3, .9, q.N[:, 2])+.18*(g-.5)); c = mz(c, mz(np.tile(RGB(.030, .040, .012), (n, 1)), np.tile(RGB(.12, .10, .04), (n, 1)), g), fa*.85); fl = limo*paso(.2, .95, q.N[:, 2])*paso(.35, .65, fbm(P+7, 2.2, 3)); c = mz(c, np.tile(RGB(.32, .29, .22), (n, 1)), fl*.8); s = np.clip(fa+fl, 0, 1); return c*(.9+.2*g)[:, None], r+(.85-r)*s, m*(1-s)
FU = {'A': '0E11111F111111', 'G': '0E11101713110F', 'R': '1E11111E141211', 'C': '0E11101010110E', 'I': '0E04040404040E', 'S': '0F10100E01011E', 'M': '111B1515111111', 'E': '1F10101E10101F', 'P': '1E11111E101010', 'O': '0E11111111110E', 'L': '1010101010101F', 'U': '1111111111110E', 'N': '11191513111111', 'Z': '1F01020408101F', 'T': '1F040404040404', 'V': '11111111110A04', ' ': '00000000000000', '!': '04040404040004'}
def letra(txt, u, v): # máscara de texto: u, v en 0..1 dentro del rótulo
    n = len(txt)*6-1; x = np.clip((u*n).astype(int), 0, n-1); y = np.clip(((1-v)*7).astype(int), 0, 6); T = np.zeros((7, n), bool)
    for i, ch in enumerate(txt):
        for k in range(7): b = int(FU[ch][k*2:k*2+2], 16); T[k, i*6:i*6+5] = [(b >> (4-j)) & 1 for j in range(5)]
    return T[y, x]&(u > 0)&(u < 1)&(v > 0)&(v < 1)
def abolla(P, n, f, s, e=1.): # golpes suaves: mueve los puntos hacia adentro del eje z
    r = np.random.default_rng(s); lo, hi = P.min(0), P.max(0); Q = P.copy()
    for _ in range(n): a = r.random()*2*math.pi; z = lo[2]+(hi[2]-lo[2])*(.2+.6*r.random()); R = (hi[0]-lo[0])/2; c = np.array([math.cos(a)*R, math.sin(a)*R, z]); d = np.linalg.norm((P-c)/np.array([1, 1, 1.5]), axis=1); w = np.exp(-(d/(R*.75*e))**2)*f*R; Q[:, :2] -= P[:, :2]/(np.linalg.norm(P[:, :2], axis=1)[:, None]+1e-6)*w[:, None]
    return Q
def perc(P_, n, r=.012, s=1): # percebes sobre puntos de otra pieza
    from mathutils import Vector as Ve; az = np.random.default_rng(s); N = P_.V-P_.V.mean(0); k0 = az.integers(len(P_.V)); w = np.linalg.norm(P_.V-P_.V[k0], axis=1); q = np.exp(-(w/(w.max()*.35))**2); out = []
    for k in az.choice(len(P_.V), n, p=q/q.sum()): q_ = r*(.5+az.random()*.8); out.append(torno('percebe', [(0, -q_*.4), (q_, -q_*.2), (q_*.9, q_*.2), (q_*.5, q_*.9), (q_*.34, q_*.8), (0, q_*.3)], P_.V[k], N[k]/np.linalg.norm(N[k]), 12, 2))
    return out
def pone_perc(q, c, r): e = q.es('percebe'); c[e] = (RGB(.42, .38, .31)*(1-.75*paso(.55, .95, q.a))[:, None])[e]; return c, np.where(e, .85, r)

def met(e, L): return [(t[0], *(x/L for x in t[1:5]), *t[5:]) for t in e] # estaciones en metros -> fracciones del largo
def botella():
    pf = [(0, .012), (.020, .004), (.031, .000), (.0345, .010), (.0350, .030)]+[(.0350-.0026*(.5+.5*math.cos(k*math.pi)), .036+k*.0055) for k in range(0, 9)]+[(.0352, .092), (.0346, .096), (.0346, .148), (.0352, .152)]+[(.0350-.0022*(k % 2), .156+k*.005) for k in range(5)]+[(.0345, .186), (.0300, .204), (.0200, .222), (.0135, .230), (.0130, .236), (.0165, .238), (.0165, .241), (.0130, .243), (.0130, .246), (0, .246)]
    b = torno('pet', pf, seg=72, sub=4); b.V = abolla(b.V, 5, .55, 3); et = torno('etiqueta', [(.0352, .094), (.0358, .095), (.0358, .149), (.0352, .150)], seg=260, sub=40); et.V = abolla(np.concatenate([et.V, b.V[-1:]]), 5, .55, 3)[:-1]; t = torno('tapa', [(0, .243), (.0168, .243), (.0170, .245), (.0170, .257), (.0155, .2595), (0, .2595)], seg=60); 
    def pinta(q):
        c = llena(q, (.50, .60, .60)); g = fbm(q.P, 90, 3); c *= (.82+.36*g)[:, None]; e = q.es('etiqueta'); v = (q.P[:, 2]-.094)/.056; u = (q.b*3) % 1; ce = np.where((v+.12*np.sin(q.b*2*math.pi*3) > .5)[:, None], RGB(.02, .16, .42), RGB(.62, .70, .72)); ce = np.where(letra('AGUA', (u-.12)/.55, (v-.55)/.30)[:, None], RGB(.80, .84, .84), ce); ce = np.where(((v < .08)|(v > .92))[:, None], RGB(.03, .30, .50), ce); rot = paso(.68, .72, fbm(q.P, 55, 4)); ce = mz(ce, llena(q, (.55, .60, .58)), rot); c = np.where(e[:, None], ce, c); ta = q.es('tapa'); c[ta] = RGB(.02, .18, .46); r = np.where(e, .42, np.where(ta, .38, .13)); c, r, m = vieja(q, c, r, 0, .22, .25, 22); h = np.where(ta, .0006*np.sign(np.sin(q.b*math.pi*2*36))*(np.abs(q.N[:, 2]) < .5), .0012*(fbm(q.P*np.array([1, 1, .3]), 60, 3)-.5)); return c, r, m, h
    return [b, et, t], .0016, pinta, 900, 512, .62, dict(une=False)
def botella_vidrio():
    pf = [(0, .008), (.022, .002), (.030, 0), (.0315, .006), (.0315, .118), (.030, .134), (.022, .156), (.0145, .178), (.0128, .205), (.0128, .222), (.0148, .223), (.0148, .229), (.0128, .231), (.0128, .236), (.0095, .237), (.0085, .215), (0, .21)]; b = torno('vidrio', pf, seg=72, sub=5); et = torno('etiqueta', [(.0315, .036), (.0321, .0365), (.0321, .098), (.0315, .0985)], seg=260, sub=44); pr = perc(b, 9, .005)
    def pinta(q):
        g = fbm(q.P, 60, 4); c = llena(q, (.080, .034, .008))*(.7+.7*g)[:, None]; e = q.es('etiqueta'); v = (q.P[:, 2]-.036)/.062; u = (q.b*2) % 1; ce = llena(q, (.62, .55, .38)); d = np.hypot((u-.5)*2.2, (v-.55)*1.5); ce = np.where(((d < .62)&(d > .54))[:, None], RGB(.35, .06, .03), ce); ce = np.where(letra('SOL', (u-.32)/.36, (v-.40)/.32)[:, None], RGB(.42, .07, .03), ce); rot = paso(.62, .66, fbm(q.P, 42, 4)); ce = mz(ce, c, rot); c = np.where(e[:, None], ce, c); r = np.where(e&(rot < .5), .7, .09); c, r, m = vieja(q, c, r, 0, .40, .35, 20); c, r = pone_perc(q, c, r); return c, r, 0, np.where(e, .0006*(1-rot)+.0002*(g-.5), .0003*(g-.5))
    return [b, et]+pr, .0016, pinta, 800, 512, .60, dict(une=False)
def bolsa(): # bolsa de asas inflada por la corriente
    n, m = 110, 150; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m, endpoint=False), indexing='ij'); t = v*2*math.pi; ab = np.sin(np.clip(u*1.12, 0, 1)*math.pi*.5)**.55; rx, ry = .205*ab*(1-.16*u**3), .105*ab*(1-.35*u**2.5); x = np.sign(np.cos(t))*np.abs(np.cos(t))**.8*rx; y = np.sign(np.sin(t))*np.abs(np.sin(t))**.8*ry; z = u*.40+.030*np.sin(t*2+1)*u; V = np.stack([x, y, z], 2).reshape(-1, 3); w = fbm(V*np.array([1, 1, .35]), 16, 4); s = np.abs(fbm(V*np.array([1, 1, .22]), 24, 4)-.5)*2; d = V.copy(); d[:, 2] = 0; d /= np.linalg.norm(d, axis=1)[:, None]+1e-6; V = V+d*((w-.5)*.13+(.5-s)*.045)[:, None]*np.clip(u.reshape(-1)*3, 0, 1)[:, None]; c = Parte('bolsa', V, _rej(n, m), u.ravel(), v.ravel())
    asas = [tubo('asa', [(sx*.115, sy*.062, .34), (sx*.112, sy*.055, .45), (sx*.108, sy*.030, .55), (sx*.112, 0, .592)], [.040, .034, .024, .020], plano=(1., .16), n=60, seg=40) for sx in (1, -1) for sy in (1, -1)]
    def pinta(q):
        n = len(q.P); c = llena(q, (.66, .69, .68)); ar = np.abs(fbm(q.P*np.array([1, 1, .4]), 34, 4)-.5)*2; c *= (.72+.45*paso(0, .35, ar))[:, None]; fr = (np.abs(q.N[:, 1]) > .25)&q.es('bolsa'); X = np.where(q.N[:, 1] < 0, q.P[:, 0], -q.P[:, 0]); 
        for k in range(3): c = np.where((fr&letra('GRACIAS', (X+.13)/.26, (q.P[:, 2]-.10-k*.062)/.046))[:, None], RGB(.55, .035, .03)*(.7+.5*ar)[:, None], c)
        c, r, m = vieja(q, c, .30, 0, .18, .22, 5); return c, r, 0, .0085*(paso(0, .22, ar)-.7)
    return [c]+asas, .0050, pinta, 1300, 512, .95, dict(suave=1)
def _rej(n, m): from realista import _rejilla; return _rejilla(n, m, True)+[tuple(range(m))[::-1], tuple(range((n-1)*m, n*m))]
def anillos():
    P = [aro('aro', (x*.092-.092, y*.092-.046, .007*math.sin(x*2+y)), .043, .0044, (.10*math.sin(x+y*2), .12*math.cos(x*2), 1), 24) for x in range(3) for y in range(2)]; P += [bloque('puente', (x*.092-.046, y*.092-.046, .004*math.sin(x*3)), (.007, .012, .0022), seg=8) for x in range(2) for y in range(2)]+[bloque('puente', (x*.092-.092, 0, .004*math.cos(x*3)), (.012, .007, .0022), seg=8) for x in range(3)]
    for p in P: X = p.V; X[:, 2] += .035*np.sin(X[:, 0]*13+.4)+.028*np.cos(X[:, 1]*17+X[:, 0]*6)
    def pinta(q): g = fbm(q.P, 40, 4); c = llena(q, (.52, .56, .55))*(.75+.5*g)[:, None]; c, r, m = vieja(q, c, .32, 0, .30, .3, 16); return c, r, 0, .0006*(g-.5)
    return P, .0016, pinta, 4000, 256, .66, dict(une=False)
def zapato(): # tenis de lona
    L = .29; su = tronco('suela', met([(0, .012, .028, .012, .012), (.06, .010, .042, .014, .010), (.2, .009, .050, .014, .009), (.36, .010, .047, .014, .010), (.55, .013, .037, .015, .011), (.75, .014, .036, .015, .013), (.92, .014, .037, .015, .014), (1, .014, .026, .013, .012)], L), L, 0, seg=70); pf = [(.015, .034, .020, .014, .016), (.08, .037, .036, .026, .020), (.2, .041, .044, .036, .026), (.34, .048, .043, .046, .032), (.46, .058, .038, .054, .040), (.60, .066, .034, .052, .046), (.78, .070, .034, .046, .050), (.92, .070, .034, .044, .050), (.985, .066, .024, .034, .044)]; ca = tronco('lona', met(pf, L), L, 0, seg=90, n=180)
    ho = (ca.V[:, 1] > L*.50)&(ca.V[:, 2] > .102); ca.V[ho, 2] = .102; hu = [aro('ribete', (0, L*.735, .1035), .031, .0042, (0, -.10, 1), 60, (1, 2.05))]; pu = bola('goma', (0, .030, .032), (.044, .040, .023), 60); ag = []; 
    for i in range(5): y = .105+i*.021; z = .083+i*.0062; ag += [tubo('agujeta', [(-.020, y, z-.004), (-.010, y+.004, z+.006), (.010, y+.010, z+.007), (.020, y+.016, z)], .0028, n=26), tubo('agujeta', [(.020, y, z-.004), (.010, y+.004, z+.006), (-.010, y+.010, z+.008), (-.020, y+.016, z)], .0028, n=26)]
    ag += [tubo('agujeta', [(.012, .20, .110), (.045, .185, .122), (.058, .165, .100), (.052, .13, .055), (.066, .10, .02)], .0026, n=60), tubo('agujeta', [(-.012, .20, .110), (-.050, .20, .118), (-.056, .17, .085), (-.060, .16, .04)], .0026, n=50)]
    def pinta(q):
        X = q.P; g = fbm(X, 30, 4); c = llena(q, (.34, .035, .030)); c *= (.65+.7*g)[:, None]; te = np.sin(X[:, 1]*2600)*np.sin((X[:, 0]+X[:, 2])*2600); go = q.es('suela')|q.es('goma')|q.es('ribete'); c[go] = (RGB(.56, .53, .45)*(.75+.5*g)[:, None])[go]; li = q.es('suela')&(np.abs(X[:, 2]-.020) < .0022); c[li] = RGB(.30, .03, .03); a = q.es('agujeta'); c[a] = (RGB(.60, .57, .50)*(.7+.6*g)[:, None])[a]; lo = q.es('lona'); de = lo&(X[:, 2] < .102)&(X[:, 1] > L*.55)&(np.abs(X[:, 0]) < .024)&(q.N[:, 2] > .3); c[de] *= .25; cs = lo*np.exp(-((np.abs(X[:, 0])-.021-.02*np.clip((X[:, 1]-.10)/.1, 0, 1))/.0016)**2)*(X[:, 2] > .07); r = np.where(go, .55, .85); c, r, m = vieja(q, c, r, 0, .42, .4, 18); return c, r, 0, lo*.0003*te-.0010*cs+.0010*(g-.5)
    return [su, ca, pu]+hu+ag, .0026, pinta, 1300, 512, .56, dict(suave=1)
def caja_unicel():
    b = [bloque('unicel', (0, 0, -.075), (.145, .10, .016)), bloque('unicel', (.133, 0, .005), (.014, .10, .09)), bloque('unicel', (-.133, 0, .005), (.014, .10, .09)), bloque('unicel', (0, .088, .005), (.145, .014, .09)), bloque('unicel', (0, -.088, .005), (.145, .014, .09)), bloque('unicel', (.045, .02, .108), (.150, .104, .014), (5, 13, 16))]
    for p in b: X = p.V; k = fbm(X, 13, 4); c = np.array([.145, -.10, .09]); d = np.linalg.norm(X-c, axis=1); X -= (X-c)/(d[:, None]+1e-6)*-(np.clip(.075-d, 0, 1)*(.6+k))[:, None]*np.array([-1, 1, -1])*.9
    def pinta(q): d1, d2, i = celdas(q.P, 230); g = fbm(q.P, 12, 4); c = llena(q, (.72, .72, .68))*(.80+.16*i+.16*g)[:, None]; m_ = paso(.55, .75, g); c = mz(c, llena(q, (.36, .32, .18)), m_*.55); c, r, m = vieja(q, c, .75, 0, .34, .25, 10); return c, r, 0, .0016*np.clip(.5-d1, 0, 1)-.006*paso(.62, .78, fbm(q.P, 34, 3))
    return b, .0034, pinta, 1000, 512, .92, dict(suave=0)
def bateria():
    b = [bloque('caja', (0, 0, 0), (.120, .085, .080), p=14, seg=230), bloque('tapa', (0, 0, .087), (.123, .088, .012), p=14)]+[torno('tapon', [(0, 0), (.0115, 0), (.0115, .008), (.009, .010), (0, .010)], (-.075+i*.030, .010, .098)) for i in range(6)]+[torno('plomo', [(0, 0), (.013, 0), (.0105, .022), (0, .022)], (s*.088, -.052, .097)) for s in (1, -1)]+[tubo('manija', [(-.095, -.01, .100), (-.085, -.015, .150), (0, -.02, .165), (.085, -.015, .150), (.095, -.01, .100)], .006, plano=(1, .6))]
    def pinta(q):
        X = q.P; g = fbm(X, 18, 5); g2 = fbm(X, 70, 3); c = llena(q, (.016, .017, .018))*(.7+.8*g)[:, None]; t = q.es('tapa'); c[t] = (RGB(.020, .028, .050)*(.7+.7*g)[:, None])[t]; r = np.full(len(X), .46); m = np.zeros(len(X)); et = q.es('caja')&(q.N[:, 1] < -.7)&(np.abs(X[:, 0]) < .095)&(np.abs(X[:, 2]) < .052); ce = np.where((X[:, 2] > .012)[:, None], RGB(.50, .035, .02), RGB(.62, .60, .52)); ce = np.where(letra('POTENZA', (X[:, 0]+.075)/.15, (X[:, 2]-.019)/.024)[:, None], RGB(.72, .70, .62), ce); ro = paso(.52, .56, g); c = np.where(et[:, None], mz(ce, c, ro), c); tp = q.es('tapon'); c[tp] = RGB(.35, .10, .02); p = q.es('plomo'); c[p] = RGB(.30, .30, .29); r[p] = .5; m[p] = .8; co = np.exp(-(np.min([np.linalg.norm(X-np.array([s*.088, -.052, .108]), axis=1) for s in (1, -1)], 0)/.030)**2)*paso(.35, .6, g2); c = mz(c, llena(q, (.28, .48, .42)), co); r = np.where(co > .3, .95, r); es = (np.linalg.norm(X-np.array([.0, .09, -.06]), axis=1) < .11)*paso(.42, .55, g); c = mz(c, llena(q, (.16, .055, .018)), es*.7); c, r, m = vieja(q, c, r, m, .34, .4, 14); return c, r, m, .0035*co*g2+.0008*(g-.5)
    return b, .0030, pinta, 1100, 512, .80, dict(une=False)
def vaso_cafe():
    v = torno('papel', [(0, .002), (.027, 0), (.028, .002), (.0400, .108), (.0415, .110), (.0415, .112), (0, .112)], seg=80); f = torno('faja', [(.0318, .034), (.0332, .0345), (.0388, .0835), (.0375, .084)], seg=280, sub=40); t = torno('tapa', [(.0425, .107), (.0440, .108), (.0440, .113), (.0415, .115), (.0400, .123), (.037, .125), (.034, .1205), (0, .1205)], seg=80); po = tubo('popote', [(.012, .004, .115), (.016, .006, .160), (.021, .008, .195), (.040, .016, .215)], .0032)
    for p in (v, f, t): p.V = abolla(p.V, 3, .35, 8, 1.2)
    def pinta(q):
        X = q.P; g = fbm(X, 40, 4); c = llena(q, (.62, .60, .54))*(.8+.35*g)[:, None]; e = q.es('faja'); c[e] = (RGB(.24, .13, .055)*(.75+.5*g)[:, None])[e]; u = (q.b*2) % 1; v = (X[:, 2]-.036)/.046; d = np.hypot((u-.5)*3.6, (v-.5)*1.7); c = np.where((e&(d < .55)&(d > .44))[:, None], RGB(.03, .10, .06), c); c = np.where((e&letra('CAFE'.replace('F', 'P'), (u-.40)/.20, (v-.40)/.2))[:, None], RGB(.03, .10, .06), c); t = q.es('tapa'); c[t] = (RGB(.020, .019, .018)*(.7+.7*g)[:, None])[t]; p = q.es('popote'); c[p] = np.where((np.sin(q.a*70+q.b*6.28) > 0)[:, None], RGB(.55, .04, .03), RGB(.65, .64, .60))[p]; r = np.where(t|p, .32, .72); c, r, m = vieja(q, c, r, 0, .28, .3, 26); return c, r, 0, e*.0007*np.sin(q.b*2*math.pi*64)+.0006*(g-.5)
    return [v, f, t, po], .0019, pinta, 800, 512, .46, dict(une=False)
def mascarilla():
    n, m = 60, 60; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing='ij'); pl = .0045*(((v*3.2) % 1)-.5)*(1-.6*np.abs(u)**4); x, z = u*.088*(1-.05*v*v), v*.046; y = -.030*(1-u*u)*(1-.55*v*v)+pl+.012*np.sin(u*3+v*2); A_ = np.stack([x, y, z], 2).reshape(-1, 3); th = .0016; V = np.concatenate([A_, A_+np.array([0, th, 0])]); F = [(i*m+j, i*m+j+1, (i+1)*m+j+1, (i+1)*m+j) for i in range(n-1) for j in range(m-1)]; F += [tuple(n*m+k for k in f[::-1]) for f in F]; bo = [i*m for i in range(n)]+[(n-1)*m+j for j in range(m)]+[i*m+m-1 for i in range(n-1, -1, -1)]+[j for j in range(m-1, -1, -1)]; F += [(bo[k], bo[(k+1) % len(bo)], n*m+bo[(k+1) % len(bo)], n*m+bo[k]) for k in range(len(bo)) if bo[k] != bo[(k+1) % len(bo)]]; t = Parte('tela', V, F, np.tile((u.ravel()+1)/2, 2), np.tile((v.ravel()+1)/2, 2)); el = [tubo('liga', [(s*.084, .004, .040), (s*.120, .030, .060), (s*.150, .055, .015), (s*.135, .045, -.045), (s*.084, .004, -.040)], .0019, n=60) for s in (1, -1)]
    def pinta(q): g = fbm(q.P, 45, 4); c = llena(q, (.16, .36, .47))*(.75+.5*g)[:, None]; bo = (np.abs(q.b-.5) > .455)|(np.abs(q.a-.5) > .47); k = q.es('tela'); c[k&bo] *= .82; l = q.es('liga'); c[l] = RGB(.62, .62, .58); c, r, m = vieja(q, c, .88, 0, .30, .3, 24); te = np.sin(q.P[:, 0]*3300)*np.sin(q.P[:, 2]*3300); return c, r, 0, k*(.0002*te-.0006*(np.abs(np.abs(q.b-.5)-.44) < .008))+.0006*(g-.5)
    return [t]+el, .0019, pinta, 800, 512, .66, dict(une=False)
def chancla():
    L = .27; cnt = [(0, .036), (.04, .042), (.10, .044), (.18, .039), (.45, .031), (.70, .034), (.88, .035), (.97, .026), (1, .012)]; s = tronco('suela', met([(max(t, .001), 0, w, .0085, .0085, 5.) for t, w in cnt], L), L, -L/2, n=120, seg=90); s.V[:, 0] += .010*np.sin((s.V[:, 1]/L+.5)*3.0); s.V[:, 2] += .010*np.clip((s.V[:, 1]/L-.1)*1.5, 0, 1)**2+.012*np.clip(-(s.V[:, 1]/L+.32)*3, 0, 1)**2; ti = [tubo('tira', [(.004, -.075, .004), (.004, -.070, .020), (.016*k, -.045, .042), (.034*k, -.005, .038), (.041*k, .030, .006)], [.0045, .0055, .0085, .0095, .0075], plano=(.42, 1.), n=70) for k in (1, -1)]; 
    def pinta(q):
        X = q.P; g = fbm(X, 26, 4); c = llena(q, (.035, .20, .27)); la = q.es('suela'); ar = la&(q.N[:, 2] > .5); c = np.where((la&(X[:, 2]-.010*np.clip((X[:, 1]/L-.1)*1.5, 0, 1)**2 < -.001))[:, None], RGB(.55, .52, .44), c); c *= (.7+.6*g)[:, None]; hu = ar*np.exp(-(np.hypot((X[:, 0]-.004)/.024, (X[:, 1]-.085)/.030))**4)+ar*np.exp(-(np.hypot((X[:, 0]-.004)/.030, (X[:, 1]+.075)/.034))**4); c *= (1-.55*hu)[:, None]; t = q.es('tira'); c[t] = (RGB(.50, .045, .03)*(.75+.5*g)[:, None])[t]; tx = np.maximum(np.sin(X[:, 0]*900), np.sin(X[:, 1]*900)); c, r, m = vieja(q, c, .66, 0, .32, .35, 18); return c, r, 0, ar*(.0005*tx-.0022*hu)+.0008*(g-.5)
    return [s]+ti, .0024, pinta, 800, 512, .56, dict(une=False)
def celular_roto():
    b = [bloque('marco', (0, 0, 0), (.0365, .0044, .076), p=9, seg=70), bloque('vidrio', (0, -.0032, 0), (.0342, .0016, .0735), p=12, seg=420), bloque('camara', (-.020, .0050, .056), (.011, .0018, .013), p=6)]+[torno('lente', [(0, 0), (.0042, 0), (.0042, .0012), (.0030, .0012), (.0030, .0004), (0, .0004)], (-.024+.008*(i % 2), .0066, .050+.011*(i//2)), (0, 1, 0), 20, 2) for i in range(3)]
    def pinta(q):
        X = q.P; g = fbm(X, 40, 4); c = llena(q, (.030, .032, .036)); e = q.es('vidrio'); r = np.full(len(X), .34); m = np.where(q.es('marco')&(np.abs(q.N[:, 1]) < .5), .85, 0); c = np.where((m > .5)[:, None], RGB(.42, .42, .44), c); Y = X-np.array([.012, 0, .028]); an = np.arctan2(Y[:, 2], Y[:, 0]); ra = np.hypot(Y[:, 0], Y[:, 2]); az = np.random.default_rng(5); gr = np.zeros(len(X)); i = fbm(X, 60, 2)
        for a in np.sort(az.random(17))*2*math.pi: w = a+.35*(fbm(X*np.array([1, 0, 1])+a, 42, 3)-.5); di = np.abs(np.angle(np.exp(1j*(an-w))))*ra; gr = np.maximum(gr, np.exp(-(di/.00042)**2)*(ra < .02+.12*az.random()))
        for R_ in (.006, .013, .024, .040): gr = np.maximum(gr, np.exp(-((ra*(1+.16*np.sin(an*7+R_*900))-R_)/.00040)**2)*(fbm(X+R_, 50, 2) > .48))
        gr = np.maximum(gr, 1-paso(.002, .005, ra)); br = mz(llena(q, (.010, .012, .016)), llena(q, (.05, .10, .13)), paso(.4, .8, g)); c = np.where(e[:, None], mz(br*(.8+.6*i)[:, None], llena(q, (.55, .60, .62)), gr*.8), c); r = np.where(e, .06+.4*gr, r); l = q.es('lente'); c[l] = RGB(.01, .01, .015); r[l] = .08; c, r, m = vieja(q, c, r, m, .30, .35, 30); return c, r, m, np.where(e, -.0005*gr+.0004*(i-.5), 0)
    return b, .0013, pinta, 500, 512, .42, dict(une=False)
def boya_rota():
    b = bola('plastico', (0, 0, 0), .15, 90); o = [aro('plastico', (0, 0, s*.158), .030, .013, (0, 1, 0), 36) for s in (1, -1)]; ec = aro('plastico', (0, 0, 0), .149, .006, (0, 0, 1), 90); cu = [tubo('cuerda', [(0, -.02, .175), (.05, -.04, .20), (.10, -.10, .14), (.13, -.13, .02), (.17, -.12, -.10), (.14, -.05, -.21), (.20, .03, -.24)], .0085, n=160), aro('cuerda', (0, 0, .172), .026, .0085, (.3, .2, 1), 40)]; pr = perc(b, 16, .013, 5)
    def pinta(q):
        X = q.P; g = fbm(X, 12, 5); g2 = fbm(X, 60, 3); c = llena(q, (.55, .115, .012)); c = mz(c, llena(q, (.62, .36, .20)), paso(.45, .75, g+.3*q.N[:, 2])*.7); k = q.es('cuerda'); to = np.sin(q.a*420+q.b*2*math.pi*3); c[k] = (RGB(.10, .22, .20)*(.6+.35*to+.4*g2)[:, None])[k]; d = np.linalg.norm((X-np.array([-.07, -.125, .04]))/np.array([1, 1, 1.4]), axis=1)+.035*(fbm(X, 30, 3)-.5); hu = (1-paso(.040, .046, d))*q.es('plastico'); c *= (1-.93*hu)[:, None]; r = np.where(k, .9, .42+.3*g); c, r, m = vieja(q, c, r, 0, .42, .3, 9); c, r = pone_perc(q, c, r); ra = rasg(X, 16, 7); return c*(1-.35*ra)[:, None], r, 0, k*.0022*to-.030*hu-.0012*ra+.0012*(g2-.5)
    return [b, ec]+o+cu+pr, .0040, pinta, 1300, 512, .78, dict(une=False)
def rasg(P, n, s): # raspones
    r = np.random.default_rng(s); m = np.zeros(len(P), np.float32); lo, hi = P.min(0), P.max(0); T = float((hi-lo).max())
    for _ in range(n): c = lo+(hi-lo)*r.random(3); d = r.normal(size=3); d /= np.linalg.norm(d); v = P-c; t = np.clip(v@d, -T*.2, T*.2); m = np.maximum(m, np.exp(-(np.linalg.norm(v-t[:, None]*d, axis=1)/(T*.006))**2))
    return m
def tubo_pvc():
    def cano(c, L, R=.033, eje=(0, 0, 1)): return torno('pvc', [(R*.86, 0), (R, 0), (R, L), (R*.86, L), (R*.86, L*.55), (R*.86, 0)], c, eje, 48, 10)
    t = [cano((0, 0, -.18), .30), torno('cople', [(.034, 0), (.042, .003), (.042, .055), (.034, .058)], (0, 0, .085))]; cod = tubo('pvc', [(0, 0, .11), (0, 0, .155), (.018, 0, .185), (.055, 0, .200), (.10, 0, .200)], .036, n=60); br = torno('cople', [(.030, 0), (.042, .002), (.042, .05), (.030, .052)], (.085, 0, .200), (1, 0, 0)); fi = cano((.10, 0, .200), .16, .033, (1, 0, 0)); pr = perc(t[0], 14, .010, 4)
    def pinta(q):
        X = q.P; g = fbm(X, 16, 4); c = llena(q, (.58, .57, .52))*(.75+.45*g)[:, None]; b = q.es('cople'); c[b] = (RGB(.50, .49, .45)*(.7+.5*g)[:, None])[b]; hu = (np.hypot(X[:, 0], X[:, 1]) < .029)&(X[:, 2] < 0)|(np.hypot(X[:, 1], X[:, 2]-.2) < .029)&(X[:, 0] > .15); c[hu] *= .12; c = mz(c, llena(q, (.30, .16, .05)), paso(.55, .75, fbm(X*np.array([1, 1, .3]), 20, 4))*.6); c, r, m = vieja(q, c, .42, 0, .45, .35, 12); c, r = pone_perc(q, c, r); ra = rasg(X, 14, 2); return c, r, 0, -.0010*ra+.0006*(g-.5)
    return t+[cod, br, fi]+pr, .0032, pinta, 1100, 512, .88, dict(une=False)
def oxido(q, e=8., base=(.10, .040, .016), claro=(.34, .125, .032)): # escamas de óxido
    f = fbm(q.P, e, 5); g = fbm(q.P, e*5, 4); d1, d2, i = celdas(q.P+.03*fbm(q.P, e*2, 2)[:, None], e*2.4); c = mz(llena(q, base), llena(q, claro), paso(.38, .72, f*.6+g*.4)); c = mz(c, llena(q, (.030, .022, .018)), paso(.60, .75, g)*.7); return c, .80+.15*g, .18*(1-paso(.4, .6, f)), (.5*paso(0, .25, d2-d1)+.8*g+.7*f+.35*i)
def ancla_oxidada():
    R = .030; ca = tubo('fierro', [(0, 0, -.50), (0, 0, -.1), (0, 0, .40)], [.040, .032, .026], n=120); br = tubo('fierro', [(-.40, 0, -.22), (-.33, 0, -.38), (-.18, 0, -.49), (0, 0, -.535), (.18, 0, -.49), (.33, 0, -.38), (.40, 0, -.22)], [.018, .030, .038, .046, .038, .030, .018], n=140); ce = tubo('fierro', [(0, -.32, .30), (0, 0, .30), (0, .32, .30)], [.020, .026, .020], n=80); bo = [bola('fierro', (0, s*.33, .30), .034) for s in (1, -1)]; ar = aro('fierro', (0, 0, .455), .070, .016, (0, 1, 0), 60); un = []
    for s in (1, -1): V_ = lamina('fierro', [(s*.265, -.085, -.33), (s*.33, -.070, -.24), (s*.40, 0, -.13)], [(s*.265, .085, -.33), (s*.33, .070, -.24), (s*.405, .004, -.13)], .020, n=40, m=30); un.append(V_)
    cd = []; p = np.array([0., -.02, .53])
    for i in range(6): cd.append(aro('fierro', tuple(p), .034, .011, (1, 0, 0) if i % 2 else (0, 1, 0), 30, (1, 1.45) if i % 2 else (1.45, 1))); p = p+np.array([.030*(i > 1)+.012*i, -.012*i, .066-.022*i])
    P = [ca, br, ce, ar]+bo+un+cd; pr = perc(br, 22, .018, 3)+perc(ca, 14, .016, 6)
    def pinta(q): c, r, m, h = oxido(q); c, r, m = vieja(q, c, r, m, .42, .35, 4.5); c, r = pone_perc(q, c, r); return c, r, m, .0055*(h-1.1)*(~q.es('percebe'))
    return P+pr, .0062, pinta, 1700, 512, 1.25, dict(suave=1)
def desechos(): # tapitas, popotes, cubiertos y pedacitos de unicel: la sopa de plástico
    r = np.random.default_rng(4); P = []; col = [(.55, .05, .03), (.03, .20, .50), (.62, .60, .55), (.62, .42, .04), (.05, .35, .20)]
    def tir(p, i): a = i*2.4; R = .10+.80*math.sqrt(i/27); return np.array(p.V)*1.7@rot((r.random()*60-30, r.random()*60-30, r.random()*360)).T+np.array([math.cos(a)*R, math.sin(a)*R*.85, (r.random()-.5)*.34])
    k = 0
    for i in range(6): t = torno(f'c{i % 5}', [(0, 0), (.019, 0), (.019, .014), (.016, .016), (0, .016)], seg=14, sub=1); t.V = tir(t, k).astype(np.float32); k += 1; P.append(t)
    for i in range(4): t = tubo(f'c{(i*2) % 5}', [(0, -.09, 0), (0, .03, 0), (.012, .075, .010)], .0042, seg=8, n=12); t.V = tir(t, k).astype(np.float32); k += 1; P.append(t)
    for i in range(4): t = bola('c2', (0, 0, 0), (.022+.02*r.random(), .018, .016), 12); t.V = (t.V*(.8+.5*fbm(t.V, 60, 2))[:, None]); t.V = tir(t, k).astype(np.float32); k += 1; P.append(t)
    for i in range(2): t = tubo('c2', [(0, -.06, 0), (0, 0, 0), (.002, .045, .002), (.004, .075, .006)], [.004, .004, .011, .006], plano=(1., .35), seg=8, n=14); t.V = tir(t, k).astype(np.float32); k += 1; P.append(t)
    for i in range(11): t = lamina('c2' if i % 3 else 'c1', [(-.03-.03*r.random(), -.05, .012*r.random()), (-.05, 0, -.02*r.random()), (-.02-.03*r.random(), .06, .02)], [(.03, -.06*r.random()-.01, 0), (.05*r.random()+.02, .01, .025), (.035, .05, -.01)], .003, n=9, m=8); t.V = tir(t, k).astype(np.float32); k += 1; P.append(t)
    def pinta(q):
        c = llena(q, (.6, .6, .55))
        for i, x in enumerate(col): c[q.es(f'c{i}')] = x
        c, r, m = vieja(q, c, .45, 0, .30, .2, 14); return c, r, 0, 0
    return P, .0024, pinta, 1000, 256, 2.0, dict(une=False)
def malla_red(id, n, m, fx): # tela de red: la textura trae los hilos y el recorte (canal R del ORM)
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing='ij'); return u, v, fx(u, v)
def hacer_red(nom, forma, tris_extra):
    """Red fantasma: tela arrugada con hilos recortados + cuerda, corchos y plomos."""
    limpiar(); import bmesh; T = 512; R = 9 # rombos por textura
    y, x = np.mgrid[0:T, 0:T]/T; a, b = (x+y)*R, (x-y)*R; da, db = np.abs((a+.5) % 1-.5), np.abs((b+.5) % 1-.5); az = np.random.default_rng(3); hi = np.minimum(da, db); nu = np.hypot(da, db); gro = .085; masc = np.maximum(1-paso(gro*.7, gro*1.15, hi), 1-paso(.13, .19, nu)); alt = np.maximum(np.sqrt(np.clip(1-(hi/gro)**2, 0, 1)), 1.3*np.sqrt(np.clip(1-(nu/.17)**2, 0, 1))); tor = np.where(da < db, np.sin(b*2*math.pi*5), np.sin(a*2*math.pi*5)); f = np.fft.fftfreq(T)*T; RR = np.hypot(*np.meshgrid(f, f)); ru = lambda k: (lambda q: q/q.std())(np.fft.ifft2(np.fft.fft2(az.normal(size=(T, T)))*np.exp(-((RR-k)/(k*.5))**2)).real); g, g2 = ru(3)*.5, ru(30)*.5
    c = (np.float32([.050, .165, .120])[None, None]*(.85+.25*tor+.25*g2)[..., None]); al = np.clip(g*.9+.15, 0, 1)[..., None]; c = c*(1-al*.75)+np.float32([.085, .075, .030])*al*.75; h = alt+.15*tor; dx, dy = np.roll(h, -1, 1)-np.roll(h, 1, 1), np.roll(h, -1, 0)-np.roll(h, 1, 0); N = np.stack([-dx*1.6, -dy*1.6, np.ones((T, T))], 2); N /= np.linalg.norm(N, axis=2, keepdims=True); im = {'color': srgb(np.clip(c, 0, 1)), 'normal': N*.5+.5, 'orm': np.stack([masc, np.full((T, T), .82), np.zeros((T, T))], 2)}
    V, F, UV = forma(); me = bpy.data.meshes.new(nom); me.from_pydata(V.tolist(), [], F); uv = me.uv_layers.new(name='UVMap'); [setattr(uv.data[l.index], 'uv', UV[l.vertex_index]) for l in me.loops]; o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); me.shade_smooth(); return tejido(o, im)
def red_monton(R=1.05, alto_=.42, n=26, m=34, s=2):
    def f():
        u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m, endpoint=False), indexing='ij'); t = v*2*math.pi; bo = 1+.16*np.sin(t*3+1)+.10*np.sin(t*5+2); r = u*R*bo; x, y = r*np.cos(t), r*np.sin(t); P = np.stack([x.ravel(), y.ravel(), np.zeros(n*m)], 1); z = alto_*(1-u.ravel()**1.6)*(.45+1.1*fbm(P+s, 2.2, 3))+.10*np.sin(t.ravel()*7+u.ravel()*9)*u.ravel()*(1-u.ravel()*.5)+.12*(fbm(P+s, 6, 2)-.5); P[:, 2] = z; F = [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(n-1) for j in range(m)]; return P, F, np.stack([P[:, 0]*1.35+P[:, 2]*.8, P[:, 1]*1.35+P[:, 2]*.6], 1)
    return f
def red_campana(R=1.0): # red tendida sobre un animal atrapado: cae por los lados
    def f():
        n, m = 26, 36; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m, endpoint=False), indexing='ij'); t = v*2*math.pi; r = np.sin(np.clip(u*1.25, 0, 1)*math.pi/2)*R*(1+.10*np.sin(t*5+u*3)*u); z = .62*np.cos(np.clip(u*1.05, 0, 1)*math.pi/2)**.8-.62*np.clip(u-.62, 0, 1)*2.2+.06*np.sin(t*4+u*8); x, y = r*np.cos(t), r*np.sin(t); P = np.stack([x.ravel(), y.ravel(), z.ravel()], 1); F = [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(n-1) for j in range(m)]; L_ = u.ravel()*R*1.5; return P, F, np.stack([L_*np.cos(t.ravel())*1.3, L_*np.sin(t.ravel())*1.3], 1)
    return f
REDES = {'red': red_monton(), 'trampa_red': red_campana()}
TODO = ['botella', 'botella_vidrio', 'bolsa', 'anillos', 'zapato', 'caja_unicel', 'bateria', 'vaso_cafe', 'mascarilla', 'chancla', 'celular_roto', 'boya_rota', 'red', 'trampa_red', 'tubo_pvc', 'ancla_oxidada', 'desechos']
if __name__ == '__main__':
    from realista import _verts
    for n in sys.argv[sys.argv.index('--')+1:]:
        if n in REDES:
            t0 = time.time(); o = hacer_red(n, REDES[n], 0)
            if not os.environ.get('PRUEBA'): exportar(n, o, jpg=True)
            print(f'>> {n} listo {time.time()-t0:.0f} s', flush=True); continue
        limpiar(); t0 = time.time(); P, vox, pinta, tris, tex, m, k = globals()[n](); h = alto(n, P, vox, pinta, **k); V = _verts(h); lo, hi = V.min(0), V.max(0); e = m/float((hi-lo).max()); h.data.transform(Matrix.Scale(e, 4)@Matrix.Translation(-Vector(((lo+hi)/2).tolist()))); h.data.update(); o = ligero(n, [h], tris, 66); hornear(o, [h], tex, jaula=max(.006, m*.012), ao=.55, muestras=32); quitar(h)
        if not os.environ.get('PRUEBA'): exportar(n, o, jpg=True)
        if os.environ.get('FOTO'): retrato(n, ((35, 18),), tam=300, asp=1., carpeta=os.environ['FOTO'])
        print(f'>> {n} listo {time.time()-t0:.0f} s', flush=True)
