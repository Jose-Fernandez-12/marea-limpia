"""Animales realistas: proporciones y colores tomados de la anatomía de cada especie.
Uso: blender -b -P blender/fauna_real.py -- especie...   (AFINA=2 para pruebas rápidas)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from realista import *
RGB = lambda r, g, b: np.array([r, g, b], np.float32)
def M4(p=(0, 0, 0), r=(0, 0, 0), e=1.): return np.array(Matrix.Translation(p)@Euler([math.radians(a) for a in r], 'XYZ').to_matrix().to_4x4()@Matrix.Diagonal((*(e if hasattr(e, '__len__') else (e,)*3), 1)))
def mz(a, b, t): return a+(b-a)*np.clip(t, 0, 1)[:, None]
def ojo(q, id='ojo', iris=RGB(.10, .055, .025), pupila=.5, brillo=.04):
    m = q.es(id); return m
def surco(P, pts, ancho):
    """Distancia a una línea quebrada (boca, branquias): 1 en el centro, 0 lejos. Simétrica en x."""
    Q = P*np.array([1, 1, 1], np.float32); Q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1); d = np.full(len(P), 9., np.float32)
    for a, b in zip(pts[:-1], pts[1:]): a, b = np.array(a, np.float32), np.array(b, np.float32); v = b-a; t = np.clip(((Q-a)@v)/(v@v+1e-12), 0, 1); d = np.minimum(d, np.linalg.norm(Q-a-t[:, None]*v, axis=1))
    return np.exp(-(d/ancho)**2)
def rasgunos(P, n, L, semilla, caja_):
    """Cicatrices finas y claras, como las de los delfines adultos."""
    r = np.random.default_rng(semilla); m = np.zeros(len(P), np.float32); lo, hi = np.array(caja_[0]), np.array(caja_[1])
    for _ in range(n): c = lo+(hi-lo)*r.random(3); d = r.normal(size=3)*np.array([.25, 1, .5]); d /= np.linalg.norm(d); l = L*(.4+r.random()); v = P-c; t = np.clip(v@d, -l, l); m = np.maximum(m, np.exp(-(np.linalg.norm(v-t[:, None]*d+np.sin(t*9/l)[:, None]*.004, axis=1)/.0045)**2)*(.3+.7*r.random()))
    return m

# ---------- Delfín nariz de botella ----------
def delfin():
    L = 2.52; y0 = -1.2
    est = [(0, -.012, .010, .008, .008), (.012, -.010, .020, .014, .013), (.045, -.006, .026, .018, .019), (.075, -.002, .034, .022, .029), (.092, .000, .044, .044, .036), (.115, .002, .056, .062, .046), (.15, .002, .070, .074, .060), (.2, .0, .083, .083, .075), (.28, 0, .094, .091, .090), (.36, 0, .097, .094, .097), (.46, 0, .090, .093, .094), (.56, .003, .074, .087, .082), (.66, .008, .054, .074, .064), (.75, .013, .036, .058, .047), (.83, .016, .022, .042, .034), (.9, .017, .014, .030, .025), (.955, .016, .010, .019, .017), (1., .015, .005, .007, .007)]
    c = tronco('cuerpo', est, L, y0, seg=96)
    pec = aleta('aleta', [(0, 0), (.10, .035), (.22, .115), (.33, .235), (.385, .335)], [(0, .175), (.09, .180), (.20, .225), (.31, .310), (.392, .350)], (.15, .13), M4((.155, y0+.245*L, -.115), (0, 38, -8)))
    dor = aleta('dorsal', [(0, 0), (.09, .06), (.18, .15), (.235, .265)], [(0, .36), (.07, .315), (.15, .295), (.225, .315)], (.10, .10), M4((0, y0+.455*L, .205), (0, -90, 0)))
    flu = aleta('cola', [(-.02, 0), (.09, .035), (.2, .10), (.285, .20), (.325, .29)], [(-.02, .20), (.05, .235), (.15, .235), (.26, .262), (.33, .305)], (.13, .10), M4((0, y0+.925*L, .040), (0, 0, 0)))
    ey = bola('ojo', (.122, y0+.133*L, .012), .0155); P = [c, pec, pec.espejo(), dor, flu, flu.espejo(), ey, ey.espejo()]
    def pinta(q):
        P, N = q.P, q.N; t = (P[:, 1]-y0)/L; f = fbm(P, 5, 4); f2 = fbm(P, 30, 3); z = P[:, 2]/L; lomo, costado, panza = RGB(.050, .062, .076), RGB(.150, .172, .190), RGB(.62, .585, .56)
        k = z+.018*np.sin(t*9+.6)+.03*(f-.5); ini = pch(t, [0, .08, .16, .3, .5, .7, .9, 1], [.004, .012, .018, .004, .002, .012, .012, .02]); c = mz(costado, lomo, paso(ini+.004, ini+.062, k)); c = mz(c, np.tile(panza, (len(P), 1)), 1-paso(-.062, -.030, k+.012*np.sin(t*14)))
        fr = paso(.09, .13, t)*(1-paso(.2, .27, t)); c = mz(c, c*1.22, fr*paso(.0, .03, z)*(1-paso(.045, .07, z))*.6)
        ext = q.es('aleta')+q.es('dorsal')+q.es('cola'); c = mz(c, np.tile(lomo*1.05, (len(P), 1)), ext*.92); c = c*(.86+.28*f)[:, None]*(.95+.1*f2)[:, None]
        boca = surco(P, [(0, y0+.002, -.034), (.052, y0+.045*L, -.030), (.080, y0+.085*L, -.020), (.112, y0+.112*L, -.006)], .0042); c *= (1-.75*boca)[:, None]; pliegue = surco(P, [(0, y0+.082*L, .062), (.05, y0+.083*L, .045), (.086, y0+.089*L, .008)], .010)
        cic = rasgunos(P, 26, .10, 4, ((-.24, -.7, -.05), (.24, .9, .25))); c = mz(c, np.tile(RGB(.36, .38, .40), (len(P), 1)), cic*.45); esp = np.linalg.norm(P-np.array([0, y0+.155*L, .185]), axis=1); respi = np.exp(-((esp-.016)/.005)**2); c *= (1-.6*respi)[:, None]
        e = q.es('ojo'); an = surco(P, [(.122, y0+.133*L, .012)]*2, .032)*~e; c = c*(1-.55*an)[:, None]; c[e] = RGB(.012, .009, .008); h = -.006*boca-.004*pliegue-.004*respi+.0012*(f2-.5)+.0012*cic-.003*an
        return c, np.where(e, .04, .30+.12*f2+.2*cic), 0, h
    return P, .0072, pinta, 3600, 1024
# ---------- Tortuga verde ----------
def tortuga():
    # caparazón: gota aplanada, borde fino y domo suave
    n, m = 90, 150; V = []; A = []; B = []; th = np.linspace(-math.pi, math.pi, m, endpoint=False)
    def borde(t): x = np.sin(t); y = -np.cos(t); an = .505*np.abs(np.sin(t))**.92*(1-.10*np.cos(t)*0)*(1+.05*np.cos(t)); lar = np.where(y < 0, .60, .70); return np.sign(x)*an*(1-.16*np.clip(y, 0, 1)**2), y*lar*(1+.03*np.cos(2*t))
    bx, by = borde(th)
    for s in (1, -1):
        for i in range(n):
            u = (i/(n-1)) if s > 0 else 1-(i+1)/n; r = u**.8; z = (.225*(1-r**2.4)**.72+.012) if s > 0 else -(.115*(1-r**3.2)**.6+.004); V.append(np.stack([bx*r, by*r+.02*(1-r), np.full(m, z)+(.02*np.cos(th)*r**3 if s > 0 else 0)], 1)); A.append(np.full(m, r*s)); B.append(th/math.pi)
    F = [f[::-1] for f in _rej(2*n, m)]; cap = Parte('caparazon', np.concatenate(V), F, np.concatenate(A), np.concatenate(B)); cap.F = cap.F if np.sum(cap.V[:m*n, 2]) and _v(cap) > 0 else [f[::-1] for f in cap.F]
    y0 = -1.085; cab = tronco('cabeza', [(0, -.018, .016, .018, .014), (.05, -.012, .040, .040, .030), (.13, -.002, .062, .062, .046), (.25, .006, .080, .076, .058), (.38, .004, .088, .080, .064), (.52, -.004, .080, .070, .062), (.68, -.012, .072, .060, .060), (1., -.02, .085, .060, .062)], 1., y0+0, z0=.045)
    cab.V[:, 1] = y0+(cab.V[:, 1]-y0)*.62
    del_ = aleta('delantera', [(0, 0), (.14, -.085), (.32, -.115), (.52, -.045), (.70, .10), (.835, .275), (.875, .345)], [(0, .20), (.13, .175), (.28, .125), (.45, .150), (.62, .235), (.77, .335), (.88, .372)], (.21, .16), M4((.335, -.475, .015), (0, 7, 6)), comba=lambda u, c: np.full(len(c), -.09*u*u))
    tra = aleta('trasera', [(0, 0), (.12, -.035), (.24, -.02), (.33, .05), (.36, .12)], [(0, .15), (.10, .185), (.20, .23), (.29, .235), (.36, .17)], (.2, .16), M4((.255, .50, -.01), (0, 10, 52)))
    col = tubo('cola', [(0, .60, -.01), (0, .74, -.025), (0, .84, -.04)], [.05, .03, .006]); ey = bola('ojo', (.073, y0+.155, .062), .0165); P = [cap, cab, del_, del_.espejo(), tra, tra.espejo(), col, ey, ey.espejo()]
    VE = [(0, -.455, .16), (0, -.235, .22), (0, .02, .235), (0, .27, .20), (0, .495, .12)]; CO = [(.225, -.345, .14), (.262, -.115, .17), (.245, .135, .16), (.185, .365, .12)]
    def pinta(q):
        P, N = q.P, q.N; f = fbm(P, 7, 4); f2 = fbm(P, 38, 3); n = len(P); C = VE+CO+[(-a, b, c) for a, b, c in CO]; Q = P.copy(); d1, d2, k = centros(Q*np.array([1, 1, .5]), np.array(C)*np.array([1, 1, .5])); jx = P+.012*(fbm(P, 11, 2)-.5)[:, None]
        ang = q.b*math.pi; r = np.abs(q.a); marg = q.es('caparazon')&(q.a > .865); arr = q.es('caparazon')&(q.a > 0); aba = q.es('caparazon')&~arr; na = 24; am = (q.b*.5+.5)*na; fm = np.abs((am % 1)-.5)*2
        C = np.array(C); v = P-C[k]; a2 = np.arctan2(v[:, 0], v[:, 1]+.05); rayo = np.abs(np.sin(a2*7+k*1.7+2.2*fbm(P, 6, 2)))**1.5; dd = np.linalg.norm(v, axis=1); oliva, pardo, miel = RGB(.050, .046, .018), RGB(.030, .020, .009), RGB(.200, .128, .040)
        cs = mz(np.tile(pardo, (n, 1)), np.tile(miel, (n, 1)), rayo*paso(.015, .10, dd)*(.35+.85*f)); cs = mz(cs, np.tile(oliva, (n, 1)), .40*f+.10); junta = np.where(marg, np.exp(-((1-fm)/.10)**2), np.exp(-((d2-d1)/.0125)**2)); junta = np.maximum(junta, np.exp(-((r-.865)/.012)**2)*arr); cs *= (1-.62*junta)[:, None]
        alga = paso(.55, .75, fbm(P, 9, 4))*paso(.35, .9, N[:, 2]); cs = mz(cs, np.tile(RGB(.070, .085, .030), (n, 1)), alga*.35); anillo = np.sin(dd*230)*np.exp(-dd*6)
        pl = mz(np.tile(RGB(.60, .50, .28), (n, 1)), np.tile(RGB(.42, .32, .16), (n, 1)), f)*(1-.25*np.exp(-(np.abs(P[:, 0])/.006)**2)-.2*np.exp(-(np.abs(((P[:, 1]+.6)*5.2) % 1-.5)/.03)**2))[:, None]
        # piel: placas oscuras con borde crema; grandes en la cabeza y el borde de las aletas
        cz = q.es('cabeza'); da, db, ic = celdas(P, 1/.040); g1, g2, ig = celdas(P, 1/.021); big = np.where(cz, 1-paso(.30, .55, q.a), np.where(q.es('delantera')|q.es('trasera'), 1-paso(.10, .42, q.b), .2)); es = np.where(big > .5, db-da, g2-g1); idc = np.where(big > .5, ic, ig); bor = 1-paso(.05, .24, es); plac = mz(np.tile(RGB(.060, .042, .022), (n, 1)), np.tile(RGB(.115, .080, .040), (n, 1)), idc); piel = mz(plac, np.tile(RGB(.46, .40, .25), (n, 1)), bor*.92)
        piel = mz(piel, np.tile(RGB(.62, .55, .38), (n, 1)), paso(.25, .75, -N[:, 2])*.8); piel *= (.82+.36*f)[:, None]; pico = cz*(1-paso(.055, .10, q.a)); piel = mz(piel, np.tile(RGB(.23, .17, .085), (n, 1)), pico*.9); boca = surco(P, [(0, y0+.001, .018), (.045, y0+.045, .016), (.080, y0+.125, .022)], .0045)*cz; piel *= (1-.7*boca)[:, None]
        c = np.where(arr[:, None], cs, np.where(aba[:, None], pl, piel)); c = c*(.93+.14*f2)[:, None]; e = q.es('ojo'); an = surco(P, [(.073, y0+.155, .062)]*2, .028)*~e; c *= (1-.5*an)[:, None]; c[e] = RGB(.010, .008, .006)
        h = np.where(arr, -.0085*junta+.0009*anillo+.002*(f-.5), np.where(aba, -.002*np.exp(-(np.abs(P[:, 0])/.006)**2), np.where(big > .5, .0042, .0022)*paso(.0, .28, es)-.006*boca))*(~e); return c, np.where(e, .04, np.where(arr, .34+.25*f2+.3*alga, .52+.12*f2)), 0, h+.0006*(f2-.5)*(~e)
    return P, .0062, pinta, 5200, 1024
def _rej(n, m): from realista import _rejilla; return _rejilla(n, m, True)
def _v(p): from realista import _vol; return _vol(p)
# ---------- Peces: cuerpo comprimido + aletas con radios ----------
def pez(est, L, y0, aletas, ojo_, color, esc=(46, 30), vox=.0040, tris=1700, tex=1024, brillo=.30, boca=None, escama=.0022, z0=0.):
    c = tronco('cuerpo', est, L, y0, n=200, seg=90, z0=z0); P = [c]+[p for a in aletas for p in ([a, a.espejo()] if a.id.startswith('par') else [a])]; ey = bola('ojo', ojo_[0], (ojo_[1]*.62, ojo_[1], ojo_[1])); P += [ey, ey.espejo()]; ro = [abs(ojo_[0][1]), ojo_[1]]
    def pinta(q):
        X, N = q.P, q.N; n = len(X); t = (X[:, 1]-y0)/L; q.t = t; q.f = fbm(X, 8, 4); q.f2 = fbm(X, 45, 3); cu = q.es('cuerpo'); al = ~cu&~q.es('ojo'); hs, ide = escamas(t, q.b, *esc); cara = paso(.16, .24, t); q.ide = ide; c, met = color(q); c = np.array(c, np.float32); c[cu] *= (1+(.34*(hs-.55)+.22*(ide-.5))*cara)[cu][:, None]
        ray = np.abs(np.sin(q.a*math.pi*np.array([RAYOS.get(i, 16) for i in q.ids])[q.i.astype(int)])); rr = paso(.0, .55, ray); c[al] *= (.62+.45*rr)[al][:, None]; e = q.es('ojo'); v = X-np.array(ojo_[0])*np.stack([np.sign(X[:, 0]), np.ones(n), np.ones(n)], 1); de = np.hypot(v[:, 1], v[:, 2])/ojo_[1]; ce = mz(np.tile(np.float32(ojo_[2]), (n, 1)), np.tile(RGB(.004, .004, .005), (n, 1)), 1-paso(.50, .58, de)); ce *= (1-.7*paso(.82, 1., de))[:, None]; c = np.where(e[:, None], ce, c)
        h = np.where(cu, escama*hs*cara, 0)+np.where(al, .0030*(rr-.5)*(1-paso(.8, 1, q.b)*.3), 0); bo = surco(X, boca, .006) if boca else np.zeros(n); ab_ = np.abs(q.b); op = np.exp(-((t-.215-.050*np.exp(-((ab_-.55)/.20)**2))/.0042)**2)*cu*paso(.20, .32, ab_)*(1-paso(.78, .90, ab_)); c *= (1-.7*bo-.28*op)[:, None]; h = h-.007*bo-.0045*op; return c, np.where(e, .04, np.where(al, .42, brillo+.12*q.f2)), 0, h*(~e)
    return P, vox, pinta, tris, tex
RAYOS = {'dorsal': 15, 'anal': 11, 'cola': 13, 'par_pec': 12, 'par_vent': 7}
def payaso():
    L = 1.02; y0 = -.50; est = [(0, .0, .012, .020, .020), (.02, .0, .035, .045, .040), (.07, .006, .066, .088, .078), (.15, .010, .092, .140, .125), (.26, .010, .104, .178, .165), (.38, .008, .102, .190, .182), (.5, .006, .088, .176, .172), (.62, .004, .066, .142, .140), (.74, .002, .044, .098, .098), (.84, 0, .029, .070, .070), (.92, 0, .021, .068, .068), (.97, 0, .012, .070, .070), (1., 0, .005, .066, .066)]
    on = lambda A, k=2.: lambda u, v: np.stack(np.broadcast_arrays(A*np.sin(v*3+u*7*k)*v**1.5, 0*u*v, 0*u*v), -1); E = lambda t, z: (0, y0+t*L, z)
    dor = lamina('dorsal', [E(.20, .165), E(.34, .185), E(.5, .17), (0, y0+.66*L, .125), E(.80, .072)], [E(.235, .235), E(.36, .272), E(.49, .232), E(.66, .275), E(.79, .262), E(.875, .165)][:], .012, onda=on(.012)); ana = lamina('anal', [E(.56, -.15), E(.68, -.115), E(.80, -.07)], [E(.60, -.235), E(.73, -.275), E(.82, -.225), E(.865, -.145)], .012, onda=on(.012))
    co = lamina('cola', [E(.955, .066), E(.965, .02), E(.965, -.02), E(.955, -.066)], [E(1.10, .165), E(1.205, .115), E(1.225, 0), E(1.205, -.115), E(1.10, -.165)], .012, n=70, onda=on(.014, 1)); pe = lamina('par_pec', [(.098, y0+.285*L, .012), (.100, y0+.300*L, -.035), (.094, y0+.300*L, -.075)], [(.185, y0+.38*L, .070), (.245, y0+.455*L, .015), (.250, y0+.465*L, -.060), (.200, y0+.43*L, -.125), (.145, y0+.37*L, -.135)], .012)
    ve = lamina('par_vent', [(.030, y0+.295*L, -.165), (.036, y0+.35*L, -.175)], [(.075, y0+.37*L, -.275), (.085, y0+.45*L, -.285), (.070, y0+.50*L, -.245)], .012, n=40)
    def color(q):
        t, X, n = q.t, q.P, len(q.P); nar = mz(np.tile(RGB(.80, .150, .008), (n, 1)), np.tile(RGB(.90, .27, .02), (n, 1)), paso(.12, -.16, X[:, 2])*.8+.3*(q.f-.5)); nar = mz(nar, nar*RGB(.72, .55, .5), paso(.1, .2, X[:, 2])); bl = RGB(.80, .82, .80); ng = RGB(.010, .009, .010); z = X[:, 2]/.19; w = .006*(q.f-.5)*2; m = np.zeros(n); r = np.zeros(n)
        for ce, an, cv in ((.225, .036, .030*(1-z**2)-.03), (.485, .046, -.055*np.exp(-(z*2.0)**2)), (.845, .026, 0*z)): d = np.abs(t-ce-cv+w)-an*(1+.12*z); m = np.maximum(m, 1-paso(-.003, .003, d)); r = np.maximum(r, 1-paso(.010, .017, d))
        c = mz(nar, np.tile(ng, (n, 1)), r); c = mz(c, np.tile(bl, (n, 1)), m); fin = ~q.es('cuerpo')&~q.es('ojo'); bo = paso(.80, .88, q.b)*fin; c = mz(c, np.tile(ng, (n, 1)), bo); return c, 0
    return pez(est, L, y0, [dor, ana, co, pe, ve], ((.074, y0+.105*L, .045), .034, (.55, .20, .03)), color, (44, 26), boca=[(0, y0+.004, -.006), (.036, y0+.028, -.014), (.056, y0+.052, -.028)], escama=.0016)

def correr_real(tabla):
    for e in sys.argv[sys.argv.index('--')+1:]:
        limpiar(); t = time.time(); P, vox, pinta, tris, tex, *k = tabla[e](); k = k[0] if k else {}; h = alto(e, P, vox, pinta, **k.get('alto', {})); o = ligero(e, [h], tris); hornear(o, [h], tex, jaula=vox*4); quitar(h); an = bool(k.get('anima'))
        if an: k['anima'](o)
        if not os.environ.get('PRUEBA'): exportar(e, *([x for x in bpy.data.objects if x.type in ('MESH', 'ARMATURE')] if an else [o]), anim=an, jpg=True)
        retrato(e, vistas=k.get('vistas', ((35, 12), (90, 4), (200, 25))), carpeta=os.environ.get('FOTO')); print(f'>> {e} listo en {time.time()-t:.0f} s', flush=True)
if __name__ == '__main__': correr_real(dict(delfin=delfin, tortuga=tortuga, payaso=payaso))
