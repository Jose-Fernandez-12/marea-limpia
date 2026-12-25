"""Barcos: el de Nilo (barco), los pesqueros de Barrales, el pecio Estrella del Sur y el naufragio La Esperanza (casco: dutch_ship_medium, Poly Haven CC0).
Uso: RECURSOS=... blender -b -P blender/barcos_real.py -- barco pesquero pecio naufragio"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *
class Casco:
    """Casco paramétrico: u de proa (0) a popa (1), v de la quilla (0) a la borda (1)."""
    def __init__(s, y0, y1, manga, quilla, borda, proa=.9, popa=.8, lanza=.8): s.__dict__.update(y0=y0, y1=y1, B=manga/2, q=quilla, b=borda, proa=proa, popa=popa, lanza=lanza)
    def borda(s, u): return s.b+s.proa*(1-u)**2.6*.62+.10*max(0, u-.6)
    def medio(s, u): return s.B*(1-(1-min(1, u/.52))**2.3)**.62*(1-(1-s.popa)*max(0, (u-.55)/.45)**1.8)
    def p(s, u, v, d=0.): zs = s.borda(u); zk = s.q+(.75*(1-u)**5+.18*max(0, u-.75))*abs(s.q); w = v**(1.15-.80*min(1, u/.45)**.8); y = s.y0+(s.y1-s.y0)*u-s.lanza*(1-u)**3*(v-.5); return (max(.0, s.medio(u)*w-d), y+d*(1-u)**4*2.2, zk+(zs-zk)*v)
    def v_de(s, u, z): zs = s.borda(u); zk = s.q+(.75*(1-u)**5+.18*max(0, u-.75))*abs(s.q); return (z-zk)/(zs-zk)
    def poner(s, O, mat, adentro, tapa, cub, nu=26, nv=12, regala=.09, mat_borda=None):
        U = np.linspace(0, 1, nu)**1.25; W = np.linspace(0, 1, nv)
        for sg in (1, -1): O.malla(mat, [[(sg*q[0], q[1], q[2]) for q in (s.p(u, v) for v in W)] for u in U])
        O.malla(mat, [[(x*s.p(1, v)[0], s.p(1, v)[1], s.p(1, v)[2]) for x in np.linspace(-1, 1, 7)] for v in W])
        z = cub
        for sg in (1, -1): O.malla(adentro, [[(sg*q[0], q[1], q[2]) for q in (s.p(u, s.v_de(u, z-.03)+(1-s.v_de(u, z-.03))*k, .07) for k in (0, .5, 1.))] for u in U[1:]])
        O.malla(adentro, [[(x*max(0, s.p(1, v)[0]-.07), s.y1-.07, s.p(1, v)[2]) for x in np.linspace(-1, 1, 3)] for v in (s.v_de(1, z-.03), 1.)])
        for sg in (1, -1): O.malla(tapa, [[(sg*(q[0]+a), q[1], q[2]+h_) for a, h_ in ((.025, -.02), (.025, .035), (-regala, .035), (-regala, -.02))] for q in (s.p(u, 1.) for u in U)], True)
        O.caja(tapa, (0, s.y1-.03, s.borda(1)+.01), (2*s.p(1, 1)[0], .12, .06))
    def cubierta(s, O, mat, z, y0=None, y1=None, n=22):
        U = [u for u in np.linspace(.03, .992, n)]; O.malla(mat, [[(x*max(.02, s.p(u, s.v_de(u, z))[0]-.05), s.p(u, s.v_de(u, z))[1], z) for x in (-1, 0, 1)] for u in U], suave=False)
def m_casco(nom, alto_, raya, bajo, gasto, oxido, limo=0., z=(0.03, .10, .62, .70), rug=.4, brillo=None):
    def fr(s): k = lambda a: s.paso(a-.004, a+.004, s.z); c = s.mez(k(z[0]), bajo, (.012, .012, .013)); c = s.mez(k(z[1]), c, alto_); r = s.por(k(z[2]), s.op('SUBTRACT', 1., k(z[3]))); return s.mez(r, c, raya)
    return metal(nom, alto_, gasto, oxido, rug, .5, limo, franjas=fr, f=3.2)
def m_cubierta(nom, limo=0., w=.115): # tablones calafateados
    def capa(s, c): r = s.op('ABSOLUTE', s.op('SUBTRACT', s.op('FRACT', s.op('DIVIDE', s.x, w)), .5)); j = s.paso(.455, .485, r); idx = s.op('FRACT', s.por(s.op('SINE', s.por(s.op('FLOOR', s.op('DIVIDE', s.x, w)), 12.98)), 437.5)); jt = s.paso(.988, .994, s.op('FRACT', s.mas(s.op('DIVIDE', s.y, 2.3), idx))); return s.mez(s.op('MAXIMUM', j, jt), s.mult(c, s.gris(s.mas(.72, s.por(idx, .5)))), (.020, .018, .016))
    return madera(nom, 'y', (.36, .255, .165), (.15, .098, .060), .55, .6, limo, capa)
def baranda(O, mat, pts, alto_, r=.018, postes=None, medio_=True):
    P = [np.array(p, float) for p in pts]; O.tubo(mat, [p+(0, 0, alto_) for p in P], r, 7)
    if medio_: O.tubo(mat, [p+(0, 0, alto_*.52) for p in P], r*.65, 6)
    for p in (P if postes is None else [P[i] for i in postes]): O.tubo(mat, [p, p+(0, 0, alto_)], r, 6)
def llanta_def(O, mat, cu, c, R=.24, r=.085, eje='x'): P = [np.array(c)+R*np.array((0, math.cos(a), math.sin(a)) if eje == 'x' else (math.cos(a), 0, math.sin(a))) for a in np.linspace(0, 2*math.pi, 14, endpoint=False)]; O.tubo(mat, P, r, 7, cerrado=True)
def cabina(O, x, y0, y1, z0, z1, par, marco, vid, inc=.16, puerta=True, frente=3, lados=2, zv=(.95, 1.62), rota=()):
    """Caseta con ventanas hundidas; el frente mira a la proa (-y)."""
    t = .05; za, zb = z0+zv[0], z0+zv[1]
    def pared(p0, p1, n, ab, nom):
        p0, p1 = np.array(p0, float), np.array(p1, float); d = p1-p0; L = np.linalg.norm(d); d /= L; nn = np.array([d[1], -d[0], 0]); w = (L-.16*(n+1))/max(1, n) if n else 0; cz = lambda a, b, zz0, zz1, m, off=0., gr=t, bis=.008: O._o(m, [p0+d*q+nn*(off+k*gr)+np.array([0, 0, z]) for q in (a, b) for k in (-.5, .5) for z in (zz0, zz1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], bis)
        if not n: cz(0, L, z0, z1, par); return
        cz(0, L, z0, za, par); cz(0, L, zb, z1, par)
        for i in range(n+1): a = i*(w+.16); cz(a, a+.16, za, zb, par)
        for i in range(n):
            a = .16+i*(w+.16)
            if (nom, i) not in rota: cz(a-.005, a+w+.005, za-.005, zb+.005, vid, -.004, .012, 0)
            for q in ((a-.03, a+w+.03, za-.035, za), (a-.03, a+w+.03, zb, zb+.035), (a-.03, a, za, zb), (a+w, a+w+.03, za, zb)): cz(*q, marco, .012, t+.012, .005)
    pared((-x, y0, 0), (x, y0, 0), frente, 0, 'f'); pared((x, y0, 0), (x, y1, 0), lados, 0, 'd'); pared((-x, y1, 0), (-x, y0, 0), lados, 0, 'i')
    if puerta: O.caja(par, (-x*.68, y1, (z0+z1)/2), (x*.64, t, z1-z0)); O.caja(par, (x*.68, y1, (z0+z1)/2), (x*.64, t, z1-z0)); O.caja(par, (0, y1, z1-.14), (x*.8, t, .28))
    else: O.caja(par, (0, y1, (z0+z1)/2), (2*x, t, z1-z0))
    for sx in (-1, 1):
        for y in (y0, y1): O.caja(marco, (sx*x, y, (z0+z1)/2), (.075, .075, z1-z0))
def barco():
    O = Obra('barco'); C = Casco(-4.55, 4.35, 3.62, -1.55, 1.05, .95, .84, .55); D = .79
    cas = m_casco('casco', (.52, .53, .50), (.018, .075, .17), (.17, .026, .018), .20, .55, z=(.02, .10, .66, .80)); bl = pintada('blanca', (.55, .55, .52), 'z', .22); blm = metal('blancam', (.56, .56, .53), .16, .45); cub = m_cubierta('cubierta'); mad = madera('barniz', 'y', (.30, .135, .050), (.105, .040, .016), .05, .5); az = pintada('azul', (.020, .085, .19), 'x', .25); vi = vidrio('vidrio'); ino = liso('inox', (.46, .47, .48), .32, .85, .5); go = liso('goma', (.022, .022, .023), .85, 0, .6); cu = cuerda('cuerda'); am = metal('amarillo', (.58, .33, .020), .3, .6); ox = metal('oxido', None, oxido=.9); ro = liso('rojo', (.42, .035, .02), .5); ve = liso('verde', (.02, .22, .06), .4); na = liso('naranja', (.62, .14, .02), .6); bn = liso('blanco', (.68, .68, .64), .55)
    C.poner(O, cas, bl, mad, D); C.cubierta(O, cub, D)
    for z in (.50,): # cintón
        for sg in (1, -1): O.tubo(go, [(sg*(C.p(u, C.v_de(u, z+.5*(1-u)**2.6))[0]+.02), C.p(u, C.v_de(u, z+.5*(1-u)**2.6))[1], z+.5*(1-u)**2.6) for u in np.linspace(0, 1, 22)], .05, 6)
    # quilla, timón y hélice
    O.caja(ox, (0, .9, -1.62), (.14, 5.6, .34)); O.caja(ox, (0, 4.42, -.95), (.07, .55, 1.25)); O.tubo(ino, [(0, 3.4, -1.22), (0, 4.02, -1.22)], .05, 8); O.torno(am, [(.03, -.12), (.085, -.06), (.085, .06), (.04, .10)], (0, 4.02, -1.22), 10, (0, 1, 0))
    for k in range(4): a = k*math.pi/2+.4; d = np.array([math.cos(a), 0, math.sin(a)]); w = np.array([-d[2], 0, d[0]]); O.malla(am, [[np.array([0, 4.02, -1.22])+d*r+w*(q*h_)+np.array([0, q*h_*.55, 0]) for q in (-1, 0, 1)] for r, h_ in ((.06, .06), (.18, .12), (.30, .13), (.38, .05))], gr=.012)
    # caseta
    x, y0, y1, z1 = 1.12, .62, 2.95, 2.86; cabina(O, x, y0, y1, D, z1, bl, mad, vi, lados=3); O.caja(bl, (0, (y0+y1)/2, z1+.045), (2*x+.42, y1-y0+.62, .09), bis=.03); O.caja(az, (0, y0-.235, z1+.02), (2*x+.44, .05, .16)); O.caja(az, (0, y1+.31, z1+.02), (2*x+.44, .05, .16)); [O.caja(az, (s_*(x+.215), (y0+y1)/2, z1+.02), (.05, y1-y0+.62, .16)) for s_ in (1, -1)]
    O.caja(mad, (.0, y1+.005, D+.88), (.70, .045, 1.76)); O.caja(vi, (0, y1+.034, D+1.32), (.42, .01, .46)); O.bola(ino, (.26, y1+.06, D+.86), .032, 8); O.caja(mad, (0, y1-.45, D+.02), (1.9, .7, .02))
    # techo: mástil, radar, luces, balsa salvavidas
    zt = z1+.09; O.tubo(blm, [(0, 1.75, zt), (0, 1.75, zt+1.15)], [.045, .032], 8); O.tubo(blm, [(-.42, 1.75, zt+.78), (.42, 1.75, zt+.78)], .022, 6); O.torno(bn, [(.03, 0), (.22, .02), (.235, .09), (.18, .15), (.02, .17)], (0, 1.45, zt+.34), 16); O.tubo(blm, [(0, 1.75, zt+.36), (0, 1.45, zt+.34)], .03, 6); O.tubo(ino, [(.40, 2.2, zt), (.44, 2.25, zt+1.65)], [.012, .004], 5); O.tubo(ino, [(-.55, 2.4, zt), (-.60, 2.45, zt+1.35)], [.012, .004], 5); O.torno(ro, [(.045, 0), (.05, .05), (.02, .09)], (0, 1.75, zt+1.15), 8); O.caja(ro, (-x-.10, .55, zt+.05), (.10, .16, .10)); O.caja(ve, (x+.10, .55, zt+.05), (.10, .16, .10))
    O.cil(bn, (-.75, 2.55, zt+.24), (.15, 2.55, zt+.24), .22, seg=14, bis=.03); [O.tubo(go, [(q, 2.55+.225*math.cos(a), zt+.24+.225*math.sin(a)) for a in np.linspace(0, 2*math.pi, 12, endpoint=False)], .012, 5, cerrado=True) for q in (-.55, -.05)]; [O.caja(blm, (q, 2.55, zt+.03), (.05, .42, .06)) for q in (-.6, 0)]; O.torno(ino, [(.05, 0), (.10, .03), (.105, .14), (.085, .16)], (.48, .60, zt+.10), 12, (0, -1, .15)); O.caja(blm, (.48, .66, zt+.04), (.06, .06, .10))
    # aros salvavidas y extintor
    for c, e in (((x+.045, 1.35, D+.55), 'x'),):
        P = [np.array(c)+np.array((0, .25*math.cos(a), .25*math.sin(a))) for a in np.linspace(0, 2*math.pi, 20, endpoint=False)]; [O.tubo(na if (i//5) % 2 else bn, [P[(i+j) % 20] for j in range(6)], .062, 7) for i in range(0, 20, 5)]
    # barandal de proa y de popa
    ins = lambda u, z=.03: (max(0, C.p(u, 1)[0]-.05), C.p(u, 1)[1], C.p(u, 1)[2]+z)
    U = np.linspace(.015, .42, 8); baranda(O, ino, [(-ins(u)[0], *ins(u)[1:]) for u in U[::-1]]+[ins(u) for u in U], .58, postes=[0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15])
    # escalera a estribor, por donde sube el buzo
    xe = C.p(.44, 1)[0]+.06; ye = C.p(.44, 1)[1]
    for d in (-.2, .2): O.tubo(ino, [(xe-.16, ye+d, 1.50), (xe+.02, ye+d, 1.52), (xe+.05, ye+d, 1.2), (xe+.05, ye+d, -1.05)], .020, 6, n=9)
    for k in range(7): O.caja(ino, (xe+.05, ye, .85-.31*k), (.055, .40, .025))
    # cubierta: cajas, cabos, cubo, compresor y tanques de buceo
    O.caja(am, (.72, -1.55, D+.26), (.78, .56, .52), bis=.03); O.caja(am, (.72, -1.55, D+.545), (.84, .62, .05), bis=.02)
    for k in range(3): O.torno(am if k != 1 else blm, [(.075, 0), (.088, .03), (.088, .50), (.05, .58), (.022, .60), (.022, .66)], (-1.02, .30-.21*k, D+.0), 12); O.torno(go, [(.095, 0), (.095, .07)], (-1.02, .30-.21*k, D), 12)
    O.caja(mad, (-1.02, .09, D+.36), (.22, .72, .05))
    for k in range(3): O.tubo(cu, [((.27-.055*k*.0-.05*(j % 2)*0)*math.cos(a)+-.55, (.27)*math.sin(a)-2.65, D+.035+.055*k) for j, a in enumerate(np.linspace(0, 2*math.pi, 18, endpoint=False))], .032, 6, cerrado=True); O.tubo(cu, [(.17*math.cos(a)-.55, .17*math.sin(a)-2.65, D+.035+.055*k) for a in np.linspace(0, 2*math.pi, 14, endpoint=False)], .032, 6, cerrado=True)
    O.caja(ox, (0, -3.15, D+.10), (.42, .42, .20), bis=.02); O.cil(ox, (-.30, -3.15, D+.34), (.30, -3.15, D+.34), .13, seg=12, bis=.01); [O.torno(ox, [(.19, 0), (.19, .03)], (q, -3.15, D+.34), 12, (1, 0, 0)) for q in (-.30, .27)]; O.tubo(cu, [(0, -3.28, D+.40), (0, -3.8, D+.62), (0, -4.62, D+.94)], .02, 5)
    # grúa de popa para la red de basura y llantas de defensa
    for s_ in (1, -1): O.tubo(am, [(s_*1.30, 3.72, D), (s_*1.18, 3.95, D+1.55), (s_*.95, 4.02, D+1.72)], .055, 8)
    O.tubo(am, [(-.95, 4.02, D+1.72), (.95, 4.02, D+1.72)], .055, 8); O.torno(ox, [(.03, -.05), (.10, -.04), (.07, 0), (.10, .04), (.03, .05)], (0, 4.02, D+1.55), 10, (1, 0, 0)); O.tubo(cu, [(0, 4.02, D+1.50), (0, 4.0, D+.35)], .016, 5); O.tubo(ox, [(0, 4.0, D+.35), (.07, 4.0, D+.27), (0, 4.0, D+.19), (-.06, 4.0, D+.26)], .016, 6, n=9)
    for u in (.34, .56, .74, .90):
        for s_ in (1, -1):
            if s_ > 0 and abs(u-.44) < .08: continue
            q = C.p(u, .82); llanta_def(O, go, cu, (s_*(q[0]+.10), q[1], q[2]-.22), .21, .078); O.tubo(cu, [(s_*(q[0]+.09), q[1], q[2]), (s_*(q[0]+.03), q[1], q[2]+.30)], .014, 5)
    O.texto(liso('letra', (.012, .035, .085), .5), 'LA ABUELA', (0, 4.385, .37), .27, (90, 0, 180), .012)
    O.fin(9000, 2048, tam=620)
def pesquero(): # arrastrero de acero de la flota de Barrales
    O = Obra('pesquero'); C = Casco(-6.1, 6.0, 3.95, -1.15, 1.35, 1.25, .88, .75); D = .85
    cas = m_casco('casco', (.018, .026, .040), (.42, .42, .39), (.15, .024, .016), .42, .95, z=(.05, .13, 1.12, 1.20), rug=.5); gr = metal('gris', (.13, .145, .15), .45, .9); bl = metal('blanco', (.50, .50, .46), .30, .95); cub = metal('cubierta', (.085, .105, .095), .5, .8, .7); ox = metal('oxido', None, oxido=1.); am = metal('amarillo', (.50, .27, .018), .5, .9); vi = vidrio('vidrio', (.010, .013, .015)); go = liso('goma', (.020, .020, .021), .85, 0, .6); cu = cuerda('cabo', (.20, .25, .20)); ro = liso('rojo', (.35, .03, .02), .5); na = liso('flotador', (.60, .15, .025), .6); red = liso('red', (.030, .115, .085), .95, 0, .5); luz = liso('luz', (.95, .90, .72), .3, 0, 0.); ne = liso('negro', (.015, .015, .016), .7)
    C.poner(O, cas, gr, ox, D, regala=.12); C.cubierta(O, cub, D)
    for k in range(9): # cuadernas marcadas en la chapa
        u = .16+.095*k
        for sg in (1, -1): O.tubo(cas, [(sg*(C.p(u, v)[0]+.004), C.p(u, v)[1], C.p(u, v)[2]) for v in np.linspace(.48, .98, 6)], .022, 4)
    O.caja(ox, (0, 1.4, -1.22), (.16, 7.4, .20)); O.caja(ox, (0, 6.05, -.62), (.08, .6, 1.1)); O.cil(ox, (0, 5.2, -.92), (0, 5.72, -.92), .07)
    for k in range(4): a = k*math.pi/2+.3; d = np.array([math.cos(a), 0, math.sin(a)]); w = np.array([-d[2], 0, d[0]]); O.malla(am, [[np.array([0, 5.70, -.92])+d*r+w*(q*h_)+np.array([0, q*h_*.55, 0]) for q in (-1, 0, 1)] for r, h_ in ((.07, .08), (.24, .17), (.40, .18), (.50, .07))], gr=.016)
    x, y0, y1, z1 = 1.25, 1.55, 4.2, 3.05; cabina(O, x, y0, y1, D, z1, bl, bl, vi, lados=2, frente=3, zv=(1.15, 1.80)); O.caja(bl, (0, (y0+y1)/2, z1+.05), (2*x+.5, y1-y0+.7, .10), bis=.02); O.caja(ox, (0, y1+.01, D+.9), (.75, .06, 1.8)); O.caja(bl, (0, 2.8, z1+.5), (1.5, 1.4, .85)); O.caja(vi, (0, 2.09, z1+.58), (1.2, .03, .34), bis=0); O.caja(bl, (0, 2.8, z1+.96), (1.8, 1.7, .07))
    O.torno(ro, [(.19, 0), (.19, .75), (.21, .76), (.21, .98), (.17, 1.0), (.16, .92)], (0, 4.0, z1+.1), 14); O.torno(ne, [(.195, .74), (.195, .98)], (0, 4.0, z1+.105), 14)
    zt = z1+1.0; O.tubo(gr, [(0, 3.1, zt), (0, 3.1, zt+1.6)], [.06, .035], 8); O.tubo(gr, [(-.6, 3.1, zt+.9), (.6, 3.1, zt+.9)], .025, 6); O.caja(bl, (0, 2.95, zt+.55), (.95, .10, .09)); O.torno(ro, [(.05, 0), (.05, .08), (.02, .11)], (0, 3.1, zt+1.6), 8)
    for q in (-.62, 0, .62): O.torno(ne, [(.05, 0), (.13, .04), (.14, .16), (.12, .16)], (q, 1.45, zt-.08), 12, (0, -1, -.25)); O.torno(luz, [(.12, .0), (.05, .02)], (q, 1.45-.155, zt-.118), 12, (0, -1, -.25))
    # palo con pluma y red colgada
    O.tubo(am, [(0, -.6, D), (0, -.6, D+4.4)], [.12, .08], 10); O.tubo(am, [(0, -.75, D+1.1), (0, -2.4, D+3.35), (0, -3.9, D+4.75)], [.08, .06], 8); O.tubo(cu, [(0, -.6, D+4.35), (0, -3.85, D+4.72)], .018, 5); O.tubo(cu, [(0, -.6, D+4.35), (0, 2.1, zt+.2)], .018, 5); O.tubo(cu, [(0, -3.88, D+4.7), (0, -3.86, D+3.1)], .018, 5)
    for sg in (1, -1): O.tubo(cu, [(0, -.6, D+4.3), (sg*1.75, .6, 1.4)], .016, 5)
    cc = np.array([0, -3.86, D+2.45]); az = np.random.default_rng(3); O.malla(red, [[cc+np.array([math.cos(a)*r*(1+.16*math.sin(a*5+z*6)), math.sin(a)*r*(1+.14*math.cos(a*4)), z]) for a in np.linspace(0, 2*math.pi, 18, endpoint=False)] for r, z in ((.04, .72), (.16, .55), (.40, .25), (.56, -.10), (.55, -.42), (.36, -.66), (.05, -.74))], True)
    for i in range(11): a = 2*math.pi*i/11; O.tubo(cu, [cc+np.array([math.cos(a+q*.6)*r*1.03, math.sin(a+q*.6)*r*1.03, z]) for q, (r, z) in enumerate(((.05, .72), (.40, .25), (.58, -.10), (.40, -.62)))], .011, 4)
    # tambor de red, reflector de proa, malacate, bidones
    O.cil(red, (-.95, 5.15, D+.62), (.95, 5.15, D+.62), .50, seg=18, bis=.05); [O.torno(ox, [(.66, 0), (.68, .05), (.66, .08)], (q, 5.15, D+.62), 18, (1, 0, 0)) for q in (-1.05, .97)]; [O.caja(gr, (q, 5.15, D+.35), (.10, .5, .7)) for q in (-1.15, 1.15)]
    for q in range(12): O.bola(na, (-.85+.16*q, 5.15-.36+.1*math.sin(q*2.), D+.62+.40+.05*math.cos(q*3)), .085, 8)
    O.tubo(gr, [(0, -5.05, D+.25), (0, -5.05, D+1.35)], .05, 7); O.torno(ne, [(.10, 0), (.28, .06), (.30, .34), (.27, .34)], (0, -4.98, D+1.50), 16, (0, -1, -.35)); O.torno(luz, [(.265, 0), (.10, .03)], (0, -4.98-.31, D+1.39), 16, (0, -1, -.35)); O.caja(ox, (0, -4.2, D+.15), (.7, .6, .3), bis=.03); O.cil(ox, (-.5, -4.2, D+.45), (.5, -4.2, D+.45), .18, seg=12)
    for c, r in (((-1.05, -1.9), .28), ((-1.12, -1.25), .28), ((.95, -2.5), .28)): O.torno(ro if c[0] < -1.1 else ox, [(r-.02, 0), (r, .02), (r, .28), (r+.015, .30), (r, .32), (r, .60), (r+.015, .62), (r, .64), (r, .86), (r-.02, .88), (r-.03, .86)], (*c, D), 14)
    for c in ((.95, -1.35, 0), (.92, -1.38, .36), (1.0, .35, 0)): O.caja(liso('caja_azul', (.03, .12, .24), .6), (c[0], c[1], D+.18+c[2]), (.62, .85, .33), (0, 0, c[1]*9), .02)
    for u in (.26, .42, .58, .74):
        for s_ in (1, -1): q = C.p(u, .84); llanta_def(O, go, cu, (s_*(q[0]+.12), q[1], q[2]-.25), .31, .11); O.tubo(cu, [(s_*(q[0]+.11), q[1], q[2]+.05), (s_*(q[0]+.02), q[1], q[2]+.42)], .016, 5)
    ins = lambda u: (max(0, C.p(u, 1)[0]-.06), C.p(u, 1)[1], C.p(u, 1)[2]+.03); U = np.linspace(.02, .24, 5); baranda(O, gr, [(-ins(u)[0], *ins(u)[1:]) for u in U[::-1]]+[ins(u) for u in U], .55, .022, postes=[0, 1, 2, 3, 6, 7, 8, 9])
    O.texto(liso('letra', (.45, .44, .40), .6), 'BARRALES', (0, 6.045, .62), .42, (90, 0, 180), .012); O.fin(10000, 2048, tam=620)
def _rompe(O, desde, f): # quita las caras cuyo centro cumple f(P)
    for o, _, _ in O.p[desde:]:
        b = bmesh.new(); b.from_mesh(o.data); C = np.array([p.calc_center_median() for p in b.faces]).reshape(-1, 3); k = f(C) if len(C) else []; bmesh.ops.delete(b, geom=[p for p, q in zip(list(b.faces), k) if q], context='FACES'); b.to_mesh(o.data); b.free()
def pecio(): # la Estrella del Sur: pesquero de madera hundido
    O = Obra('pecio'); C = Casco(-6.2, 6.1, 4.1, -.62, 1.75, 1.15, .86, .9); D = 1.05; az = np.random.default_rng(5); L = .55
    cas = pintada('casco', (.035, .15, .20), 'y', .60, .7, L); bl = pintada('blanca', (.40, .40, .36), 'z', .62, .7, L); ma = madera('madera', 'y', (.17, .125, .085), (.05, .034, .022), .3, .8, L); mz = madera('maderaz', 'z', (.17, .125, .085), (.05, .034, .022), .3, .8, L); cub = m_cubierta('cubierta', L); ox = metal('oxido', None, oxido=1., limo=.35); cu = cuerda('cabo', (.16, .15, .10)); vi = vidrio('vidrio'); ro = pintada('techo', (.24, .045, .025), 'y', .65, .7, L); co = [liso('coral1', (.42, .10, .075), .8, 0, .6), liso('coral2', (.50, .30, .10), .8, 0, .6), liso('coral3', (.30, .14, .30), .8, 0, .6)]; red = liso('red', (.045, .10, .075), .95)
    U = np.linspace(0, 1, 30)**1.15 # casco de tablas, con huecos
    for sg in (1, -1):
        for k in range(11):
            v0, v1 = .04+k*.0875, .04+(k+1)*.0875-.006; a = 0; q = 0
            for i in range(len(U)-1): O.malla(cas if k > 4 else ma, [[(sg*(p[0]+.012*((k*7+i) % 3)), p[1], p[2]) for p in (C.p(U[j], v0), C.p(U[j], v1))] for j in (i, i+1)], gr=.05, suave=False) if not (((.40 < U[i] < .52) and 2 < k < 7 and sg > 0) or az.random() < .035 or ((.62 < U[i] < .74) and 3 < k < 6 and sg < 0)) else None
    for u in np.linspace(.08, .97, 13): # costillas
        for sg in (1, -1): O.tubo(ma, [(sg*max(0, C.p(u, v)[0]-.07), C.p(u, v)[1], C.p(u, v)[2]) for v in np.linspace(.03, 1.03, 7)], .055, 5)
    O.malla(ma, [[(x*C.p(1, v)[0], C.p(1, v)[1], C.p(1, v)[2]) for x in np.linspace(-1, 1, 5)] for v in np.linspace(.05, 1, 6)], gr=.06); O.caja(ma, (0, .5, -.68), (.20, 10.4, .28)); C.cubierta(O, cub, D)
    for sg in (1, -1): O.tubo(ma, [(sg*(C.p(u, 1)[0]), C.p(u, 1)[1], C.p(u, 1)[2]+.03) for u in U if not (sg > 0 and .30 < u < .42)], .065, 5)
    n0 = len(O.p); x, y0, y1, z1 = 1.18, -1.15, 1.45, 3.15; cabina(O, x, y0, y1, D, z1, bl, mz, vi, lados=2, frente=3, zv=(1.05, 1.70), rota=(('f', 0), ('f', 2), ('d', 1), ('i', 0))); O.caja(ro, (0, .15, z1+.05), (2.8, 3.2, .10), (0, 5, 2)); O.mueve(n0, Matrix.Translation((0, 0, D))@Matrix.Rotation(math.radians(-4), 4, 'Y')@Matrix.Translation((0, 0, -D)))
    # timón al aire, detrás de la caseta (la bitácora está ahí)
    T = np.array([.27, 3.25, 2.26]); O.caja(mz, (T[0], T[1]-.18, D+.50), (.42, .32, 1.05)); O.caja(ma, (T[0], T[1]-.16, D+1.06), (.62, .46, .07), (12, 0, 0)); w0 = len(O.p); O.tubo(ma, [(.36*math.cos(a), 0, .36*math.sin(a)) for a in np.linspace(0, 2*math.pi, 20, endpoint=False)], .034, 6, cerrado=True)
    for k in range(8): a = k*math.pi/4; O.tubo(ma, [(.03*math.cos(a), 0, .03*math.sin(a)), (.52*math.cos(a), 0, .52*math.sin(a))], [.018, .026], 6)
    O.torno(ox, [(.07, -.05), (.08, 0), (.05, .05)], (0, 0, 0), 10, (0, 1, 0)); O.mueve(w0, Matrix.Translation(T+np.array([0, .08, -.10]))@Matrix.Rotation(math.radians(14), 4, 'X'))
    # palo partido, pluma caída, malacate, redes sobre la borda
    O.tubo(mz, [(0, -2.9, D), (.05, -2.95, D+2.9), (.12, -3.0, D+3.55)], [.13, .10, .05], 8); O.tubo(mz, [(.1, -2.9, D+3.2), (1.5, -4.4, D+1.6), (2.4, -5.3, .35)], [.09, .07, .05], 7); O.tubo(cu, [(.05, -2.95, D+2.9), (.6, -1.9, D+1.9), (.9, -1.2, z1+.1)], .018, 5, n=9); O.tubo(cu, [(.05, -2.95, D+2.9), (-1.2, -3.3, D+1.1), (-1.75, -3.6, 1.6)], .018, 5, n=9); O.tubo(ma, [(0, -6.2, 2.45), (0, -7.05, 3.0)], [.09, .05], 7)
    O.caja(ox, (-.2, -4.3, D+.18), (.8, .6, .36), (0, 0, 14), .03); O.cil(ox, (-.75, -4.35, D+.50), (.40, -4.15, D+.50), .17, seg=12); O.caja(ox, (0, 6.15, .10), (.08, .62, 1.35)); O.cil(ox, (0, 5.4, -.32), (0, 6.0, -.32), .06)
    for k in range(4): a = k*math.pi/2+.8; d = np.array([math.cos(a), 0, math.sin(a)]); w = np.array([-d[2], 0, d[0]]); O.malla(ox, [[np.array([0, 5.95, -.32])+d*r+w*(q*h_)+np.array([0, q*h_*.5, 0]) for q in (-1, 0, 1)] for r, h_ in ((.06, .07), (.20, .14), (.34, .14), (.42, .05))], gr=.014)
    for y in (4.2, -3.8): # red deshilachada colgando
        sg = 1 if y > 0 else -1; u = (y+6.2)/12.3; Q = lambda i, j: np.array([sg*(C.p(u, 1)[0]+.05+.10*math.sin(i*.9+j)*(j/5)), y+(i-4)*.27+.05*math.sin(j*2+i), C.p(u, 1)[2]+.10-j*.27-.05*math.sin(i*1.3)])
        for i in range(9): O.tubo(red, [Q(i, j) for j in range(6)], .013, 4)
        for j in range(6): O.tubo(red, [Q(i, j) for i in range(9)], .013, 4)
    pt = [(sg*(C.p(u, v)[0]+.02), C.p(u, v)[1], C.p(u, v)[2]) for sg, u, v in ((1, .22, .55), (1, .62, .7), (1, .80, .45), (-1, .18, .7), (-1, .45, .5), (-1, .82, .75), (1, .34, 1.02), (-1, .60, 1.02), (1, .92, 1.0))]+[(1.2, -1.1, z1+.15), (-1.1, 1.4, z1+.1), (.12, -2.98, D+3.4)]
    O.texto(liso('letra', (.40, .38, .33), .8), 'ESTRELLA DEL SUR', (0, 6.17, 1.32), .26, (90, 0, 180), .012); O.fin(11000, 2048, tam=620)
def naufragio(): # La Esperanza: velero de madera partido por la mitad de un costado
    O = Obra('naufragio'); M = Matrix.Translation((0, -.6, -2.05))@Matrix.Rotation(math.radians(-90), 4, 'Z')@Matrix.Scale(1.06, 4)
    def limo(o): # algas y arena sobre los materiales de la descarga
        for m in o.data.materials:
            if m.name.startswith('L_'): continue
            m.name = 'L_'+m.name; n, l = m.node_tree.nodes, m.node_tree.links; b = [x for x in n if x.type == 'BSDF_PRINCIPLED'][0]; c = b.inputs['Base Color'].links[0].from_socket; tc = n.new('ShaderNodeTexCoord'); g = n.new('ShaderNodeNewGeometry'); sx = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Normal'], sx.inputs[0]); ru = n.new('ShaderNodeTexNoise'); ru.inputs['Scale'].default_value = 1.1; ru.inputs['Detail'].default_value = 8; l.new(tc.outputs['Object'], ru.inputs['Vector']); a = n.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; l.new(sx.outputs[2], a.inputs[0]); a.inputs[1].default_value = .20; l.new(ru.outputs[0], a.inputs[2]); mr = n.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; l.new(a.outputs[0], mr.inputs[0]); mr.inputs[1].default_value = .46; mr.inputs[2].default_value = .68; mr.inputs[4].default_value = .72; r2 = n.new('ShaderNodeTexNoise'); r2.inputs['Scale'].default_value = 5.; r2.inputs['Detail'].default_value = 6; l.new(tc.outputs['Object'], r2.inputs['Vector']); cr = n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .35; cr.color_ramp.elements[0].color = (.045, .055, .022, 1); cr.color_ramp.elements[1].position = .68; cr.color_ramp.elements[1].color = (.21, .18, .10, 1); l.new(r2.outputs[0], cr.inputs[0]); mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(mr.outputs[0], mx.inputs[0]); l.new(c, mx.inputs[6]); l.new(cr.outputs[0], mx.inputs[7]); l.new(mx.outputs[2], b.inputs['Base Color'])
    casco = O.ph('dutch_ship_medium', M, ('hull',)); [limo(o) for o in casco]; Z = np.array([v.co for v in casco[0].data.vertices]); print('>> casco', Z.min(0).round(2), Z.max(0).round(2))
    def hueco(P): g = fbm(P.astype(np.float32), .9, 4)-.5; a = ((P[:, 1]+.2)/(2.7+1.6*g))**2+((P[:, 2]-.55)/(2.15+1.2*g))**2 < 1; b = ((P[:, 1]-6.6)/(1.3+1.2*g))**2+((P[:, 2]-.2)/(1.1+g))**2 < 1; return (a&(np.abs(P[:, 0]) > .55))|(b&(P[:, 0] > 0))|((np.abs(P[:, 1]+.2) < 2.3+1.4*g)&(P[:, 2] > 1.2)&(np.abs(P[:, 0]) < 2.))|((g > .17)&(P[:, 2] > 1.4))
    _rompe(O, 0, hueco); n0 = len(O.p); ap = O.ph('dutch_ship_medium', M, ('rigging',)); [limo(o) for o in ap]; _rompe(O, n0, lambda P: (P[:, 2] > 6.6+1.2*(fbm(P.astype(np.float32), 1.1, 3)-.5))|((np.abs(P[:, 0]) > .5)&(P[:, 2] > 2.8))|((np.abs(P[:, 1]+.2) < 1.8)&(P[:, 2] > 2.6)&(np.abs(P[:, 0]) > .3)))
    ma = madera('costilla', 'z', (.16, .115, .075), (.045, .030, .020), .25, .8, .6); mx = madera('viga', 'x', (.16, .115, .075), (.045, .030, .020), .25, .8, .6); my = madera('palo', 'y', (.17, .12, .08), (.05, .034, .022), .3, .8, .55); cu = cuerda('cabo', (.15, .14, .09)); vela = liso('vela', (.30, .28, .20), .95, 0, .6)
    for y in np.linspace(-2.6, 2.2, 9): # costillas a la vista en el boquete
        for sg in (1, -1): h_ = 1.0+1.2*abs(math.sin(y*3.1)); O.tubo(ma, [(sg*.25, y, -1.95), (sg*1.55, y, -1.55), (sg*2.25, y+.05, -.4), (sg*(2.40+.05*math.sin(y)), y+.08, h_)], [.11, .10, .09, .05], 6, n=9)
    for y in np.linspace(-9.5, 9.5, 6): O.caja(mx, (0, y, 1.0), (3.6, .22, .20))
    O.tubo(my, [(-.6, 1.4, 1.9), (-2.2, -2.2, .4), (-3.3, -5.4, -1.5)], [.20, .16, .10], 9); O.tubo(my, [(-3.6, -2.6, -1.2), (-1.2, -2.0, .75), (.9, -1.4, 1.9)], [.05, .09, .05], 7); az = np.random.default_rng(2) # palo caído
    O.malla(vela, [[(-3.55+.5*i+.10*math.sin(j*2.1), -2.7+.13*i-.12*j-.10*math.sin(i*1.4+j), -1.15+.42*i-.32*j+.10*math.sin(i*2.2+j*1.7)) for j in range(7)] for i in range(8)], gr=.02); _rompe(O, len(O.p)-1, lambda P: fbm(P.astype(np.float32), 2.6, 3) > .60)
    for a, b, c in (((.3, .5, 5.8), (-1.6, -.5, 2.8), (-2.6, -2.1, .2)), ((0, -6.6, 5.6), (1.0, -8, 3.6), (1.6, -9.2, 2.2)), ((0, 7.6, 6.), (-1.2, 8.3, 3.8), (-1.9, 9.1, 2.6))): O.tubo(cu, [a, b, c], .030, 5, n=10)
    for _ in range(16): y = az.uniform(-6, 5); sg = az.choice((-1, 1)); O.tabla(my if az.random() < .5 else mx, (sg*az.uniform(1.6, 3.2), y, -2.02+az.random()*.15), (sg*az.uniform(1.6, 3.3), y+az.uniform(-1.5, 1.5), -1.98), .24, .07)
    O.fin(15000, 2048, jaula=.03, dist=2., vistas=((35, 14), (90, 6), (215, 20)), tam=700)
def correr_barcos(): correr(dict(barco=barco, **{k: v for k, v in globals().items() if k in ('pesquero', 'pecio', 'naufragio')}))
if __name__ == '__main__': correr_barcos()
