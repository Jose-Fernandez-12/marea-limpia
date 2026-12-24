"""Personajes de la historia: Inés, Bruno, Lía y el capitán Barrales. Uso: blender -b -P gente.py -- ines bruno ..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from formas_v3 import *
S = lambda u, f=0.: math.sin((u+f)*2*math.pi)
def cara(piel, iris, ceja, boca='#8d3b34', enojo=0., mejilla='#ff8f73', chapas=.5):
    """Color del rostro: ojos grandes, cejas con intención, mejillas y sonrisa."""
    def f(P):
        x = np.abs(P[:, 0]); z = P[:, 2]; fr = paso(-.08, -.16, P[:, 1]); c = np.tile(lin(piel), (len(P), 1))
        c = mezcla(c, lin(mejilla), paso(.075, .02, np.hypot(x-.155, z-1.315))*chapas*fr)
        c = mezcla(c, lin('#ffffff'), paso(.064, .058, np.hypot((x-.1)*1.12, (z-1.415)*.86))*fr); a = np.hypot(x-.094, z-1.41); c = mezcla(c, lin(iris), paso(.046, .041, a)*fr); c = mezcla(c, lin('#120c0a'), paso(.029, .025, a)*fr)
        c = mezcla(c, lin('#ffffff'), paso(.016, .011, np.hypot(P[:, 0]-np.sign(P[:, 0])*.094+.014, z-1.428))*fr)
        c = mezcla(c, lin('#2a1712'), paso(.010, .005, np.abs(np.hypot((x-.1)*1.12, (z-1.415)*.86)-.063))*(z > 1.425)*fr)
        zc = 1.505-enojo*(.1-x)*.9-(x-.1)**2*1.6*(1-enojo); c = mezcla(c, lin(ceja), paso(.017, .011, np.abs(z-zc))*(x > .035)*(x < .165)*fr)
        zb = 1.262+(P[:, 0]**2)*(2.6 if enojo < .5 else -2.); c = mezcla(c, lin(boca), paso(.011, .006, np.abs(z-zb))*(x < .085)*fr); return c
    return f
def persona(nom, piel, torso, brazo, mano, pierna, bota, rostro, extra, falda=None, rug=.6, fijo=()):
    cab = dict(hueso='cabeza'); pe = dict(hueso='pecho'); to = dict(hueso='torso')
    fs = [elip((0, 0, .74), (.235, .185, .29), color=torso, k=.06, **to), elip((0, 0, .96), (.225, .17, .15), color=torso, k=.09, **pe), elip((0, .01, .52), (.205, .17, .14), color=falda or pierna, k=.05, **to),
          curva([(0, 0, 1.06), (0, 0, 1.2)], [.085, .08], color=piel, k=.03, **pe), elip((0, -.02, 1.4), (.285, .275, .3), color=rostro, k=.03, **cab), elip((0, -.3, 1.335), (.036, .04, .034), color=piel, k=.03, **cab)]
    L = [curva([(.2, 0, 1.0), (.34, 0, .88), (.42, -.01, .74)], [.085, .076, .066], color=brazo, k=.05, hueso='brazo.L'), curva([(.42, -.01, .74), (.47, -.045, .62), (.49, -.08, .53)], [.066, .062, .056], color=brazo, k=.03, hueso='mano.L'),
         elip((.503, -.095, .46), (.062, .056, .078), (18, 14, 0), color=mano, k=.02, hueso='mano.L'), elip((.455, -.145, .475), (.024, .046, .027), (30, 0, 30), color=mano, k=.022, hueso='mano.L'), elip((.28, .0, 1.385), (.035, .05, .062), color=piel, k=.02, **cab),
         curva([(.105, 0, .5), (.12, -.01, .33), (.125, 0, .2)], [.108, .09, .08], color=pierna, k=.05, hueso='muslo.L'), curva([(.125, 0, .2), (.13, .01, .08), (.13, 0, .03)], [.08, .078, .08], color=bota, k=.02, hueso='pierna.L'), elip((.135, -.06, -.02), (.092, .155, .075), color=bota, k=.03, hueso='pierna.L')]
    fs += L+[espejo(f) for f in L]+extra+[elip((0, -.17, 1.38), (.205, .2, .215), color=rostro, solo_color=True)]+list(fijo)
    hue = {'torso': ((0, 0, .5), (0, 0, .8), None), 'pecho': ((0, 0, .8), (0, 0, 1.1), 'torso'), 'cabeza': ((0, 0, 1.12), (0, 0, 1.6), 'pecho')}
    for s, x in (('.L', 1), ('.R', -1)): hue |= {'brazo'+s: ((x*.2, 0, 1.0), (x*.42, -.01, .74), 'pecho'), 'mano'+s: ((x*.42, -.01, .74), (x*.5, -.09, .46), 'brazo'+s), 'muslo'+s: ((x*.105, 0, .5), (x*.125, 0, .2), 'torso'), 'pierna'+s: ((x*.125, 0, .2), (x*.13, 0, -.05), 'muslo'+s)}
    def quieto(u): return {'torso': (0, 0, S(u)*1.5), 'pecho': (S(u)*1.6, 0, 0), 'cabeza': (S(u, .2)*2, 0, S(u*1, .1)*5), 'brazo.L': (S(u)*2, 0, 4), 'brazo.R': (S(u)*2, 0, -4), 'mano.L': (-14+S(u, .1)*3, 0, 0), 'mano.R': (-14+S(u, .3)*3, 0, 0)}
    def hablar(u): return {'torso': (0, 0, S(u)*3), 'pecho': (S(u*2)*2, 0, 0), 'cabeza': (S(u*2)*5, 0, S(u)*7), 'brazo.L': (-34+S(u*2)*12, 0, 6), 'brazo.R': (-22+S(u*2, .4)*14, 0, -6), 'mano.L': (-52+S(u*2, .2)*18, 0, 0), 'mano.R': (-40+S(u*2, .6)*18, 0, 0)}
    pieza(nom, fs, .0115, 5200, 1024, rug, True, .55, ((24, 6), (180, 8), (75, 4)), 1.15, 460, .05, hue, (('quieto', 72, quieto), ('hablar', 48, hablar)))
def rizo(pts, r, c, **o): return curva(pts, r, color=c, k=.03, hueso='cabeza', **o)
def ines():
    P0 = '#c98a62'; PE = '#f2efe9'; pelo = lambda P: mezcla(np.tile(lin(PE), (len(P), 1)), lin('#c9c6cf'), paso(.4, .9, np.abs(np.sin(P[:, 0]*46+P[:, 2]*14)))*.55)
    ves = lambda P: mezcla(mezcla(np.tile(lin('#e2553f'), (len(P), 1)), lin('#ffd9a0'), paso(.62, .75, np.sin(P[:, 0]*38)*np.sin((P[:, 1]+P[:, 2])*38))), lin('#1f8a86'), paso(-.02, -.06, P[:, 1])*paso(.17, .155, np.abs(P[:, 0]))*(P[:, 2] < 1.0))
    ex = [elip((0, .05, 1.47), (.3, .27, .27), color=pelo, k=.02, hueso='cabeza'), elip((0, .2, 1.72), (.13, .13, .12), color=pelo, k=.03, hueso='cabeza'), elip((.19, -.13, 1.6), (.1, .1, .06), (0, 30, 0), color=pelo, k=.03, hueso='cabeza'), elip((-.19, -.13, 1.6), (.1, .1, .06), (0, -30, 0), color=pelo, k=.03, hueso='cabeza'),
          *par(toro((.1, -.285, 1.412), .072, .011, g=(90, 0, 8), color='#3a2a55', k=.004, hueso='cabeza')), curva([(-.03, -.3, 1.42), (0, -.31, 1.43), (.03, -.3, 1.42)], .009, color='#3a2a55', k=.004, hueso='cabeza'),
          elip((.24, -.02, 1.63), (.06, .05, .06), color='#ff7fa8', k=.01, hueso='cabeza'), elip((.255, -.045, 1.635), (.024, .03, .024), color='#ffd23e', k=.004, hueso='cabeza'),
          caja((.09, -.18, .66), (.055, .03, .05), .02, color='#166a68', k=.01, hueso='torso'), curva([(.09, -.21, .68), (.09, -.22, .8)], .014, color='#e8c13a', k=.004, hueso='torso'), curva([(0, 0, .56), (0, 0, .36)], [.23, .27], color=ves, k=.05, hueso='torso')]
    persona('ines', P0, ves, '#e2553f', P0, '#5a3a55', '#3f5c8f', cara(P0, '#5a3820', '#d8d4da'), ex, ves)
def bruno():
    P0 = '#8a5a3c'; AM = '#f7b81d'; im = lambda P: mezcla(np.tile(lin(AM), (len(P), 1)), lin('#17465a'), paso(.013, .006, np.abs(P[:, 0]))*(P[:, 1] < 0)); ba = lambda P: mezcla(np.tile(lin('#cfd3d6'), (len(P), 1)), lin('#8f979e'), paso(.4, .9, np.abs(np.sin(P[:, 0]*52)))*.6)
    ex = [elip((0, -.17, 1.22), (.2, .14, .13), color=ba, k=.02, hueso='cabeza'), *par(elip((.07, -.285, 1.293), (.075, .035, .028), (0, 14, 0), color=ba, k=.015, hueso='cabeza')), elip((0, .02, 1.6), (.3, .29, .17), color=AM, k=.015, hueso='cabeza'), cil((0, .03, 1.555), .385, .022, .02, g=(-9, 0, 0), color='#e59f0c', k=.03, hueso='cabeza'),
          curva([(0, 0, .56), (0, 0, .3)], [.24, .275], color=im, k=.05, hueso='torso'), *[elip((.045, -.185, z), (.02, .014, .02), color='#17465a', k=.003, hueso='torso') for z in (.62, .76, .9)], toro((0, 0, 1.09), .12, .045, color='#e59f0c', k=.03, hueso='pecho')]
    persona('bruno', P0, im, im, P0, '#2d4f63', '#1c3340', cara(P0, '#3b2a18', '#cfd3d6', chapas=.25), ex, im)
def lia():
    P0 = '#dc9a6c'; N = '#15405c'; T = '#28c3bd'; tr = lambda P: mezcla(np.tile(lin(N), (len(P), 1)), lin(T), paso(.02, .0, np.abs(np.abs(P[:, 0])-.15-(P[:, 2]-.7)*.25)-.03)*(P[:, 2] > .5)); PE = lambda P: mezcla(np.tile(lin('#3a2018'), (len(P), 1)), lin('#7a4326'), paso(.5, .95, np.abs(np.sin(P[:, 0]*40+P[:, 2]*20)))*.6)
    ex = [elip((0, .05, 1.47), (.302, .275, .28), color=PE, k=.02, hueso='cabeza'), curva([(-.2, -.14, 1.62), (-.02, -.23, 1.655), (.2, -.12, 1.58)], [.06, .07, .05], color=PE, k=.03, hueso='cabeza'), *[elip((.17+.03*math.sin(i*2.6), .19-.02*i, 1.2-.085*i), (.066-.004*i, .06, .058), color=PE, k=.018, hueso='cabeza') for i in range(6)], toro((.2, .09, .75), .03, .016, color='#ff5e3a', k=.004, hueso='cabeza'),
          *par(elip((.3, .0, 1.4), (.045, .07, .08), color='#ff5e3a', k=.008, hueso='cabeza')), curva([(-.29, 0, 1.46), (0, .04, 1.775), (.29, 0, 1.46)], .022, color='#24303a', k=.006, hueso='cabeza'), curva([(.31, -.06, 1.35), (.22, -.27, 1.27), (.12, -.31, 1.255)], [.012, .011, .018], color='#24303a', k=.004, hueso='cabeza'),
          caja((0, -.165, .9), (.075, .025, .055), .015, color='#f3fbf6', k=.006, hueso='pecho'), toro((0, 0, .58), .205, .024, e=(1, .86, 1.2), color=T, k=.01, hueso='torso')]
    persona('lia', P0, tr, tr, P0, N, '#0f2c40', cara(P0, '#2d7a5b', '#3a2018'), ex)
def barrales():
    P0 = '#d79b78'; A = '#232d44'; ab = lambda P: mezcla(mezcla(np.tile(lin(A), (len(P), 1)), lin('#9c2f2a'), paso(.05, .04, np.abs(P[:, 0]))*(P[:, 1] < -.05)*(P[:, 2] > .72)), lin('#38456a'), paso(.02, .01, np.abs(np.abs(P[:, 0])-.075))*(P[:, 1] < 0)); ba = lambda P: mezcla(np.tile(lin('#2b2023'), (len(P), 1)), lin('#6a5a58'), paso(.55, .95, np.abs(np.sin(P[:, 0]*50)))*.55)
    ex = [elip((0, -.15, 1.2), (.225, .16, .14), color=ba, k=.02, hueso='cabeza'), *par(elip((.08, -.28, 1.295), (.08, .035, .026), (0, 22, 0), color=ba, k=.015, hueso='cabeza'), elip((.255, -.03, 1.36), (.045, .08, .12), color=ba, k=.02, hueso='cabeza'), elip((.21, 0, 1.04), (.11, .12, .06), color='#c9a24a', k=.02, hueso='pecho')), elip((0, .06, 1.5), (.296, .26, .2), color=ba, k=.01, hueso='cabeza'),
          cil((0, .0, 1.6), .3, .06, .03, g=(-4, 0, 0), color='#f1efe6', k=.01, hueso='cabeza'), cil((0, .01, 1.7), .345, .05, .045, g=(-8, 0, 0), color='#f1efe6', k=.03, hueso='cabeza'), caja((0, -.27, 1.56), (.2, .11, .016), .014, g=(-14, 0, 0), color='#141a2a', k=.012, hueso='cabeza'), toro((0, 0, 1.575), .296, .022, e=(1, .98, 1.3), color='#141a2a', k=.008, hueso='cabeza'), elip((0, -.3, 1.63), (.04, .02, .045), color='#e8c13a', k=.005, hueso='cabeza'),
          curva([(0, 0, .56), (0, .02, .24)], [.25, .29], color=ab, k=.05, hueso='torso'), *par(elip((.085, -.175, .8), (.018, .014, .018), color='#e8c13a', k=.003, hueso='torso'), elip((.085, -.18, .66), (.018, .014, .018), color='#e8c13a', k=.003, hueso='torso'))]
    persona('barrales', P0, ab, A, '#1b1b22', '#30343f', '#15161c', cara(P0, '#3f5a6b', '#2b2023', enojo=.55, chapas=.15), ex, ab)
if __name__ == '__main__': correr({'ines': ines, 'bruno': bruno, 'lia': lia, 'barrales': barrales})
