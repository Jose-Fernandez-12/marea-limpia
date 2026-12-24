import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
limpiar()
PIEL, PIEL2, VIENTRE = lin('#5fb58a'), lin('#2f7d68'), lin('#f6e3b0')
def piel(P): # manchas grandes sobre la piel, como un mosaico
    n = ruido(P+3, 9)*.6+ruido(P+8, 17)*.4; c = mezcla(np.tile(PIEL, (len(P), 1)), PIEL2, paso(.5, .58, n)*.85); return mezcla(c, VIENTRE, paso(.02, -.1, P[:, 2]-.02)*.8)
CEN = [(0, y, 0) for y in (-.52, -.08, .36, .74)]+[(s*.46, y, 0) for s in (-1, 1) for y in (-.36, .1, .52)]+[(s*(.80-abs(y)*.22), y, 0) for s in (-1, 1) for y in (-.62, -.22, .2, .6, .92)]
def caparazon(P): # escudos con borde claro y centro cálido
    D = np.sort(np.stack([np.hypot((P[:, 0]-c[0])*1.05, P[:, 1]-c[1]) for c in CEN], 1), 1); b = D[:, 1]-D[:, 0]; c = mezcla(np.tile(lin('#a8562b'), (len(P), 1)), lin('#e29a4a'), paso(.32, .0, D[:, 0])*.8); ray = ruido(P*np.array([1, 1, .2]), 24); c = mezcla(c, lin('#7a3b22'), paso(.55, .8, ray)*.35); return mezcla(np.tile(lin('#ffdf9a'), (len(P), 1)), c, paso(.02, .06, b))
def surcos(f): # los escudos también se notan en la forma
    d0 = f.d
    def d(P): D = np.sort(np.stack([np.hypot((P[:, 0]-c[0])*1.05, P[:, 1]-c[1]) for c in CEN], 1), 1); return d0(P)-.016*paso(.0, .11, D[:, 1]-D[:, 0])*(P[:, 2] > .02)
    f.d = d; return f
def ojo(P): # iris oscuro con dos brillos
    q = P*np.array([np.sign(1), 1, 1]); a = np.linalg.norm(q-np.array([.29, -1.585, .215]), axis=1); b = np.linalg.norm(q-np.array([.315, -1.55, .12]), axis=1); c = mezcla(np.tile(lin('#0e1a22'), (len(P), 1)), lin('#2c6f78'), paso(.2, .1, P[:, 2]+.0)*.6); c = mezcla(c, lin('#ffffff'), paso(.052, .036, a)); return mezcla(c, lin('#bfeef2'), paso(.028, .016, b))
L = [ # lado izquierdo (x>0)
    curva([(.52, -.62, -.02), (.98, -.82, -.03), (1.36, -.62, -.05), (1.62, -.2, -.08)], [.17, .2, .17, .05], color=piel, k=.12, hueso='aleta.L'),
    elip((1.12, -.6, -.04), (.42, .24, .05), (0, 4, 24), color=piel, k=.12, hueso='aleta.L'), elip((1.42, -.38, -.06), (.36, .15, .045), (0, 6, 52), color=piel, k=.1, hueso='punta.L'),
    elip((.6, .84, -.03), (.34, .17, .055), (0, 5, 42), color=piel, k=.12, hueso='pata.L'),
    elip((.232, -1.5, .17), (.1, .115, .13), (0, 0, -24), color=ojo, k=.01, hueso='cabeza'),
]
fs = [surcos(elip((0, .08, .1), (.86, 1.04, .44), color=caparazon, k=.06, hueso='cuerpo')), elip((0, .08, -.02), (.78, .98, .27), color='#f6e3b0', k=.05, hueso='cuerpo'), toro((0, .08, .02), .84, .055, e=(1, 1.21, 1), color='#c9743a', k=.06, hueso='cuerpo'),
      curva([(0, -.75, 0), (0, -1.05, .04), (0, -1.3, .09)], [.25, .2, .2], color=piel, k=.1, hueso='cuello'), elip((0, -1.42, .13), (.31, .35, .28), color=piel, k=.09, hueso='cabeza'), elip((0, -1.68, .03), (.19, .17, .15), color=piel, k=.09, hueso='cabeza'),
      curva([(-.2, -1.66, .02), (-.11, -1.81, -.035), (0, -1.86, -.03), (.11, -1.81, -.035), (.2, -1.66, .02)], .015, color='#2a5f50', k=.02, hueso='cabeza', resta=True), curva([(0, .95, -.02), (0, 1.24, -.05)], [.1, .02], color=piel, k=.08, hueso='cuerpo')]
fs += L+[espejo(f) for f in L]; fs += [tinta(L[4], .004), tinta(espejo(L[4]), .004)]
hue = {'cuerpo': ((0, .5, 0), (0, -.4, 0), None), 'cuello': ((0, -.75, 0), (0, -1.15, .05), 'cuerpo'), 'cabeza': ((0, -1.15, .06), (0, -1.65, .1), 'cuello')}
for s, x in (('.L', 1), ('.R', -1)): hue |= {'aleta'+s: ((x*.55, -.62, -.02), (x*1.2, -.72, -.04), 'cuerpo'), 'punta'+s: ((x*1.2, -.72, -.04), (x*1.62, -.2, -.08), 'aleta'+s), 'pata'+s: ((x*.42, .7, -.02), (x*.85, 1.05, -.04), 'cuerpo')}
o = esculpir('tortuga', fs, vox=.016, tris=7000, huesos=hue, rug=.5)
S = lambda u, f=0: math.sin((u+f)*2*math.pi)
animar('nadar', 60, lambda u: {'aleta.L': (S(u)*32, 0, S(u, .25)*16), 'aleta.R': (S(u)*32, 0, -S(u, .25)*16), 'punta.L': (S(u, -.14)*26, 0, 0), 'punta.R': (S(u, -.14)*26, 0, 0), 'pata.L': (S(u, .4)*14, 0, S(u, .1)*10), 'pata.R': (S(u, .4)*14, 0, -S(u, .1)*10), 'cuello': (S(u, .1)*5, 0, 0), 'cabeza': (S(u, .3)*4, 0, 0), 'cuerpo': (S(u, .3)*2.5, 0, 0, 0, 0, S(u, .5)*.05)})
exportar('tortuga', anim=True); guardar('tortuga'); foto('tortuga', cuadro=12)
