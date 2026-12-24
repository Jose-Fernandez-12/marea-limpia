import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
limpiar()
# De pie: z arriba, mira a -Y. En Godot se recuesta para nadar.
AM, CO, TI, PI, BL = '#ffc21f', '#ff5e3a', '#123c4a', '#f7b98c', '#f7fbf6'
def traje(P): # amarillo con franja lateral coral y cierre
    c = np.tile(lin(AM), (len(P), 1)); c = mezcla(c, lin(CO), paso(.018, .0, np.abs(np.abs(P[:, 0])-.235)-.028)*(P[:, 2] > .5)*(P[:, 2] < 1.06)); return mezcla(c, lin(TI), paso(.012, .004, np.abs(P[:, 0]))*(P[:, 1] < 0)*(P[:, 2] > .55))
def capucha(P): # coral con franja blanca de atleta
    c = np.tile(lin(CO), (len(P), 1)); return mezcla(c, lin(BL), paso(.075, .06, np.abs(P[:, 0])))
def aleta(P): c = np.tile(lin(CO), (len(P), 1)); u = np.abs(((np.abs(P[:, 0])-.2+P[:, 1]*.16)*13) % 1-.5); return mezcla(c, lin('#ffa27a'), paso(.36, .46, u)*paso(-.18, -.3, P[:, 1])*.9)
def ojos(P): # cristal turquesa con ojos grandes detrás
    x = np.abs(P[:, 0]); z = P[:, 2]; c = mezcla(np.tile(lin('#7fdfe6'), (len(P), 1)), lin('#c9f8f4'), paso(1.33, 1.50, z)); c = mezcla(c, lin('#ffffff'), paso(.082, .074, np.hypot(x-.1, (z-1.405)*.88))); a = np.hypot(x-.092, z-1.40); c = mezcla(c, lin('#5a3320'), paso(.05, .044, a)); c = mezcla(c, lin('#1c0f0b'), paso(.03, .025, a)); c = mezcla(c, lin('#ffffff'), paso(.018, .012, np.hypot(P[:, 0]-np.sign(P[:, 0])*.092-.016, z-1.42)))
    return mezcla(c, lin('#ffffff'), paso(.014, .008, np.abs(P[:, 0]*.8+z-1.62))*.55)
cab = dict(hueso='cabeza')
fs = [elip((0, 0, .74), (.235, .185, .29), color=traje, k=.06, hueso='torso'), elip((0, 0, .96), (.225, .17, .15), color=traje, k=.09, hueso='pecho'), elip((0, .01, .52), (.2, .17, .14), color=traje, k=.08, hueso='torso'),
      toro((0, 0, .6), .205, .03, e=(1, .86, 1.3), color=TI, k=.015, hueso='torso'), caja((0, -.19, .6), (.05, .03, .042), .012, color='#ffe9a8', k=.008, hueso='torso'),
      toro((0, 0, 1.09), .1, .045, color=TI, k=.03, hueso='pecho'),
      elip((0, .01, 1.41), (.315, .3, .315), color=capucha, k=.04, **cab), elip((0, -.075, 1.385), (.255, .25, .255), color=PI, k=.012, **cab), elip((0, -.33, 1.255), (.045, .03, .03), color='#e8936b', k=.03, **cab),
      # visor
      caja((0, -.255, 1.41), (.255, .085, .135), .085, color=TI, k=.02, **cab), caja((0, -.335, 1.41), (.21, .05, .095), .06, color='#8fe9f2', k=.01, resta=True, **cab), caja((0, -.262, 1.41), (.215, .035, .1), .02, color=ojos, k=.004, **cab),
      toro((0, .01, 1.42), .308, .024, g=(6, 0, 0), e=(1, 1, 1.5), color=TI, k=.01, **cab),
      # regulador y esnórquel
      cil((0, -.35, 1.215), .062, .035, .02, g=(90, 0, 0), color=TI, k=.02, **cab), cil((0, -.385, 1.215), .036, .012, .008, g=(90, 0, 0), color=CO, k=.006, **cab), curva([(.06, -.35, 1.21), (.3, -.24, 1.13), (.3, .1, 1.07), (.1, .27, 1.05)], .022, color=TI, k=.015, hueso='pecho'),
      curva([(.33, -.12, 1.24), (.355, -.03, 1.45), (.345, .06, 1.72), (.31, .12, 1.80)], [.028]*4, color='#36c6c0', k=.01, **cab), cil((.315, .115, 1.80), .036, .03, .012, g=(-30, -15, 0), color=CO, k=.008, **cab),
      # tanque
      caja((0, .275, .84), (.135, .13, .29), .125, color='#eef4f0', k=.02, hueso='pecho'), toro((0, .275, .98), .134, .016, color=CO, k=.008, hueso='pecho'), toro((0, .275, .70), .134, .016, color=CO, k=.008, hueso='pecho'), cil((0, .275, 1.16), .045, .05, .015, color=TI, k=.015, hueso='pecho'), cil((0, .275, 1.2), .07, .018, .014, color=CO, k=.008, hueso='pecho')]
L = [curva([(.14, .0, 1.1), (.155, -.112, .97), (.15, -.142, .76), (.145, -.15, .61)], [.034, .036, .036, .034], color=TI, k=.012, hueso='pecho'),
     curva([(.2, 0, 1.0), (.34, 0, .88), (.42, -.01, .74)], [.088, .078, .068], color=AM, k=.06, hueso='brazo.L'), curva([(.42, -.01, .74), (.47, -.045, .62), (.49, -.08, .52)], [.068, .063, .058], color=AM, k=.03, hueso='mano.L'),
     toro((.482, -.068, .545), .056, .018, g=(18, 22, 0), color=TI, k=.01, hueso='mano.L'), elip((.503, -.095, .46), (.07, .06, .085), (18, 14, 0), color=CO, k=.02, hueso='mano.L'), elip((.45, -.15, .475), (.028, .055, .032), (30, 0, 30), color=CO, k=.025, hueso='mano.L'),
     curva([(.105, 0, .5), (.13, -.01, .33), (.14, .0, .22)], [.112, .096, .083], color=AM, k=.05, hueso='muslo.L'), curva([(.14, 0, .22), (.15, .01, .1), (.155, .0, .0)], [.083, .076, .07], color=AM, k=.03, hueso='pierna.L'),
     toro((.153, .0, .055), .07, .02, color=TI, k=.01, hueso='pierna.L'), elip((.16, -.045, -.045), (.085, .125, .072), color=TI, k=.035, hueso='pie.L'),
     caja((.2, -.3, -.075), (.105, .18, .026), .024, g=(0, 0, 9), color=aleta, k=.022, hueso='pie.L'), elip((.226, -.47, -.078), (.142, .11, .027), (0, 0, 9), color=aleta, k=.022, hueso='pie.L')]
fs += L+[espejo(f) for f in L]
rostro = elip((0, -.2, 1.31), (.225, .2, .2), color=PI, solo_color=True); marco = [f for f in fs if f.color == TI and f.hueso == 'cabeza']; regul = [f for f in fs if f.hueso in ('cabeza', 'pecho') and f.color in (CO, TI) and f.lo[1] < -.3 and f.hi[2] < 1.33]
cintos = [L[0], espejo(L[0]), fs[3], L[3], espejo(L[3]), fs[5]]
fs += [rostro]+[tinta(f, .009) for f in marco]+[caja((0, -.33, 1.41), (.212, .045, .097), .06, color=ojos, solo_color=True)]+[tinta(f, .006) for f in regul]+[tinta(f, .007) for f in cintos]+[tinta(fs[4], .006)]
hue = {'torso': ((0, 0, .5), (0, 0, .8), None), 'pecho': ((0, 0, .8), (0, 0, 1.1), 'torso'), 'cabeza': ((0, 0, 1.12), (0, 0, 1.6), 'pecho')}
for s, x in (('.L', 1), ('.R', -1)): hue |= {'brazo'+s: ((x*.2, 0, 1.0), (x*.42, -.01, .74), 'pecho'), 'mano'+s: ((x*.42, -.01, .74), (x*.5, -.09, .46), 'brazo'+s), 'muslo'+s: ((x*.105, 0, .5), (x*.14, 0, .22), 'torso'), 'pierna'+s: ((x*.14, 0, .22), (x*.155, 0, 0), 'muslo'+s), 'pie'+s: ((x*.155, 0, 0), (x*.17, -.4, -.08), 'pierna'+s)}
o = esculpir('buzo', fs, vox=.0105, tris=10000, huesos=hue, rug=.42)
S = lambda u, f=0: math.sin((u+f)*2*math.pi)
def patada(a, br):
    def p(u):
        d = {'torso': (0, S(u)*4*a, 0), 'pecho': (-4, -S(u)*5*a, 0), 'cabeza': (-34*br-4, S(u)*2, 0)}
        for s, f, x in (('.L', 0, 1), ('.R', .5, -1)): d |= {'muslo'+s: (S(u, f)*26*a+4, 0, 0), 'pierna'+s: (max(-6, 16+S(u, f-.2)*20)*a, 0, 0), 'pie'+s: (58*(.4+.6*br)+S(u, f-.32)*20*a, 0, 0), 'brazo'+s: (18*br+S(u, f)*7, 0, x*(34-46*br+S(u, .25)*6)), 'mano'+s: (-18-S(u, f)*8, 0, 0)}
        return d
    return p
animar('nadar', 30, patada(1, 1)); animar('flotar', 72, patada(.42, .25))
exportar('buzo', anim=True); guardar('buzo'); foto('buzo', ((28, 8), (180, 10), (90, 4)), zoom=1.15, tam=620)
a = bpy.data.objects['Esqueleto']
for t in a.animation_data.nla_tracks: t.mute = t.name != 'nadar'
foto('buzo_nadar', ((60, 10), (150, 20)), zoom=1.1, cuadro=8)
