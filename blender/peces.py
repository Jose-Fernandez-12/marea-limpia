import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
def ojo_en(c, r, lado=.6):
    c = np.array(c); 
    def f(P): q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1)-c; d = np.hypot(q[:, 1], q[:, 2]); k = mezcla(np.tile(lin('#ffffff'), (len(P), 1)), lin('#101a20'), paso(r*.74, r*.62, d)); return mezcla(k, lin('#ffffff'), paso(r*.26, r*.16, np.hypot(q[:, 1]+r*.24, q[:, 2]-r*.28)))
    return f
def pez(nom, cuerpo, aletas, r=(.3, .62, .44), cola=1., tris=1800):
    limpiar(); a, b, c = r
    fs = [elip((0, 0, 0), r, color=cuerpo, k=.05), elip((0, -b*.55, -c*.08), (a*.8, b*.45, c*.66), color=cuerpo, k=.1), curva([(0, b*.6, 0), (0, b*1.12, 0)], [c*.42, c*.2], color=cuerpo, k=.08),
          elip((0, b*1.42, c*.42*cola), (.035, .27, .15*cola), (42, 0, 0), color=aletas, k=.05), elip((0, b*1.42, -c*.42*cola), (.035, .27, .15*cola), (-42, 0, 0), color=aletas, k=.05), elip((0, b*.02, c*1.0), (.03, b*.55, .14), (-6, 0, 0), color=aletas, k=.05), elip((0, b*.38, -c*.92), (.03, .17, .12), (14, 0, 0), color=aletas, k=.05),
          curva([(-a*.3, -b*.97, -c*.2), (0, -b*1.04, -c*.26), (a*.3, -b*.97, -c*.2)], .014, color='#5a2418', k=.012, resta=True)]
    L = [elip((a*1.12, -.02, -c*.22), (.2, .13, .025), (0, 34, 30), color=aletas, k=.04), elip((a*.66, -b*.56, c*.22), (.075, .12, .12), color=ojo_en((0, -b*.6, c*.22), .12), k=.012)]
    fs += L+[espejo(f) for f in L]; o = esculpir(nom, fs, vox=.0105, tris=tris, tex=512, rug=.4); exportar(nom); guardar(nom); foto(nom, ((58, 10), (90, 0), (25, 15)), tam=420)
def payaso(P):
    c = np.tile(lin('#ff7414'), (len(P), 1)); c = mezcla(c, lin('#ffa53b'), paso(.0, -.4, P[:, 2])*.7)
    for y, w in ((-.24, .075), (.12, .085), (.56, .05)): d = np.abs(P[:, 1]-y-.05*np.cos(P[:, 2]*7)); c = mezcla(c, lin('#1d1a22'), paso(w+.032, w+.018, d)); c = mezcla(c, lin('#ffffff'), paso(w+.006, w-.008, d))
    return c
def borde_payaso(P): r = np.maximum(np.abs(P[:, 2])-.36, 0)+np.maximum(P[:, 1]-.86, 0)+np.maximum(np.abs(P[:, 0])-.38, 0); return mezcla(np.tile(lin('#ff7414'), (len(P), 1)), lin('#1d1a22'), paso(.17, .21, r))
def cirujano(P): c = mezcla(np.tile(lin('#1f6cf0'), (len(P), 1)), lin('#5db8ff'), paso(.05, -.35, P[:, 2])); d = np.abs(np.hypot((P[:, 1]-.12)*.75, P[:, 2]-.13)-.2); return mezcla(c, lin('#10204e'), paso(.075, .05, d)*(P[:, 1] > -.35))
def dorado(P): c = mezcla(np.tile(lin('#ffd42e'), (len(P), 1)), lin('#fff3b0'), paso(-.02, -.4, P[:, 2])); return mezcla(c, lin('#ff9d2e'), paso(.1, .02, np.abs(P[:, 2]-.12+.03*np.sin(P[:, 1]*9)))*.8)
q = sys.argv[sys.argv.index('--')+1]
if q == 'payaso': pez('payaso', payaso, borde_payaso)
if q == 'cirujano': pez('cirujano', cirujano, '#ffd42e', (.2, .6, .42), 1.1, 700)
if q == 'dorado': pez('dorado', dorado, '#ffab2e', (.19, .64, .33), 1.0, 700)
