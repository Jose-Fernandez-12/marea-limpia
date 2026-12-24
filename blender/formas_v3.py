"""Formas extra para los modelos de la historia: cuerpos por perfil, aletas de contorno nítido y ojos."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
from fauna_v2 import ojo_esfera, ojo_mamifero, ojo_frontal, tubo_e

def suave(xs, x0, ys):
    """Interpolación suave y sin rebotes (cúbica monótona sencilla)."""
    x0 = np.array(x0, np.float32); ys = np.array(ys, np.float32); i = np.clip(np.searchsorted(x0, xs)-1, 0, len(x0)-2); h = np.diff(x0); s = np.diff(ys)/h
    m = np.concatenate([[s[0]], np.where(s[:-1]*s[1:] > 0, 2*s[:-1]*s[1:]/(s[:-1]+s[1:]+1e-9), 0), [s[-1]]]); t = np.clip((xs-x0[i])/h[i], 0, 1); a, b = ys[i], ys[i+1]
    return a*(1+2*t)*(1-t)**2+m[i]*h[i]*t*(1-t)**2+b*t*t*(3-2*t)+m[i+1]*h[i]*t*t*(t-1)
def cuerpo(ys, ancho, arriba, abajo, p=2., **o):
    """Cuerpo a lo largo de Y: medio ancho, altura del lomo y del vientre en cada punto."""
    ys = np.array(ys, np.float32); A = np.array(ancho, np.float32); T = np.array(arriba, np.float32); B = np.array(abajo, np.float32)
    def d(P):
        y = np.clip(P[:, 1], ys[0], ys[-1]); w = np.maximum(suave(y, ys, A), .004); t = suave(y, ys, T); b = suave(y, ys, B); m = (t+b)/2; h = np.maximum((t-b)/2, .004)
        q = (np.abs(P[:, 0]/w)**p+np.abs((P[:, 2]-m)/h)**p)**(1/p); r = (q-1)*np.minimum(w, h)*np.where(q > 1, 1., .9); e = np.maximum(np.maximum(ys[0]-P[:, 1], P[:, 1]-ys[-1]), 0)
        return np.where(e > 0, np.hypot(np.maximum(r, 0), e), r)*.82
    return F(d, [-A.max(), ys[0], B.min()], [A.max(), ys[-1], T.max()], **o)
def _curvado(p, n):
    p = np.array(p, np.float32); S = []
    for i in range(len(p)):
        a, b, c, e = p[i-1], p[i], p[(i+1) % len(p)], p[(i+2) % len(p)]
        for t in np.linspace(0, 1, n, endpoint=False): S.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-e)*t*t+(3*b-a-3*c+e)*t**3))
    return np.array(S, np.float32)
def placa(pts, c, u, v, g=.02, n=4, curva_=0., borde=.4, **o):
    """Aleta: contorno 2D (en los ejes u, v desde c), con grosor g que adelgaza hacia el filo y combado curva_."""
    S = _curvado(pts, n) if n > 1 else np.array(pts, np.float32); c = np.array(c, np.float32); u = np.array(u, np.float32); u /= np.linalg.norm(u); v = np.array(v, np.float32); v -= u*(u@v); v /= np.linalg.norm(v); w = np.cross(u, v); tam = np.abs(S).max()
    def d(P):
        q = P-c; a, b = q@u, q@v; h = q@w-curva_*(a*a+b*b)/tam; m = np.full(len(P), 1e9, np.float32); s = np.ones(len(P), np.float32); E = np.roll(S, 1, 0)
        for (ax, ay), (bx, by) in zip(E, S):
            ex, ey = bx-ax, by-ay; px, py = a-ax, b-ay; t = np.clip((px*ex+py*ey)/(ex*ex+ey*ey+1e-12), 0, 1); m = np.minimum(m, (px-ex*t)**2+(py-ey*t)**2)
            cr = ((ay > b) != (by > b)) & (a < (bx-ax)*(b-ay)/(by-ay+1e-12)+ax); s = np.where(cr, -s, s)
        dp = np.sqrt(m)*s; ge = g*(borde+(1-borde)*np.clip(-dp/(tam*.35), 0, 1)); z = np.abs(h)-ge
        return np.hypot(np.maximum(dp, 0), np.maximum(z, 0))+np.minimum(np.maximum(dp, z), 0)
    Q = c+S[:, :1]*u+S[:, 1:]*v; e = g+abs(curva_)*tam; return F(d, Q.min(0)-e, Q.max(0)+e, **o)
def liso(h): return lambda P: np.tile(lin(h), (len(P), 1))
def grad(a, b, z0, z1, eje=2, mot=None, f=20):
    def g(P):
        c = mezcla(np.tile(lin(a), (len(P), 1)), lin(b), paso(z0, z1, P[:, eje]+.04*(ruido(P, 6)-.5)))
        return mezcla(c, lin(mot), paso(.62, .74, ruido(P, f))*.75) if mot else c
    return g
def rayos(base, claro, c, n=26, filo=None, r=1.):
    """Color de aleta: varillas que salen de la base c, con filo de otro color."""
    c = np.array(c, np.float32)
    def f(P):
        q = P-c; a = np.arctan2(q[:, 2], np.hypot(q[:, 0], q[:, 1])*np.sign(q[:, 1]+1e-6)); R = np.linalg.norm(q, axis=1); k = mezcla(np.tile(lin(base), (len(P), 1)), lin(claro), paso(.55, .95, np.abs(np.sin(a*n)))*.7*paso(0, r*.35, R))
        return mezcla(k, lin(filo), paso(r*.8, r*.95, R)) if filo else k
    return f
def ojos(c, r, iris, giro=0, tam=1., mam=False):
    """Par de ojos con párpado marcado y brillo."""
    e = elip(c, (r*.62, r, r), color=(ojo_mamifero if mam else ojo_esfera)(c, r, iris=iris), k=.006); return [e, espejo(e), tinta(e, .004), tinta(espejo(e), .004)]
def par(*fs): return [g for f in fs for g in (f, espejo(f))]
def pieza(nom, fs, vox, tris, tex=512, rug=.6, normal=False, ao=.6, vistas=((38, 14), (150, 10), (90, 5)), zoom=1.05, tam=420, manchas=.07, huesos=None, anims=(), cuadro=None):
    limpiar(); o = esculpir(nom, fs, vox=vox, tris=tris, tex=tex, rug=rug, ao=ao, manchas=manchas, normal=normal, huesos=huesos)
    for a in anims: animar(*a)
    exportar(nom, anim=bool(anims)); guardar(nom); foto(nom, vistas, zoom=zoom, tam=tam, cuadro=cuadro); return o
def correr(M):
    a = sys.argv[sys.argv.index('--')+1:]; a = list(M) if a == ['all'] else a
    for k in a: M[k]()
