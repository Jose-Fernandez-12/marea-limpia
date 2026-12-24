"""Herramientas de mano y piezas pequeñas. El mango queda en el origen y la punta mira a -Y. Uso: blender -b -P utileria.py -- cuchillo ..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from formas_v3 import *
TI, CO, AM, TU, BL, AC = '#123e4d', '#ff5733', '#ffc61e', '#33d2cc', '#f7fbf6', '#c9d6dc'
def h(nom, fs, tris=700, vox=.006, tex=256, **o): pieza(nom, fs, vox, tris, tex, o.pop('rug', .4), vistas=((50, 25), (120, 15)), tam=300, **o)
def cuchillo():
    hoja = lambda P: mezcla(np.tile(lin(AC), (len(P), 1)), lin('#ffffff'), paso(-.012, -.03, P[:, 2]))
    h('cuchillo', [cil((0, .02, 0), .032, .1, .02, g=(90, 0, 0), color=CO, k=.01), *[toro((0, y, 0), .03, .009, g=(90, 0, 0), color=TI, k=.004) for y in (-.03, .02, .07)], cil((0, -.09, 0), .055, .012, .008, g=(90, 0, 0), color=AM, k=.005), placa([(-.1, .035), (-.34, .04), (-.44, .0), (-.36, -.045), (-.1, -.04)], (0, 0, 0), (0, 1, 0), (0, 0, 1), .014, 3, color=hoja, k=.004), elip((0, .13, 0), (.036, .024, .036), color=AM, k=.008)])
def cepillo():
    cer = lambda P: mezcla(np.tile(lin(BL), (len(P), 1)), lin(TU), paso(.2, .6, np.sin(P[:, 0]*150)*np.sin(P[:, 1]*150)))
    h('cepillo', [curva([(0, .16, .05), (0, .0, .03), (0, -.14, .02)], [.026, .03, .028], color=AM, k=.02), caja((0, -.26, .02), (.075, .15, .028), .025, color=CO, k=.02), caja((0, -.26, -.045), (.066, .14, .04), .012, color=cer, k=.004), toro((0, .17, .055), .026, .008, g=(0, 90, 0), color=TI, k=.004)])
def pinzas():
    h('pinzas', [cil((0, .03, 0), .05, .15, .03, g=(90, 0, 0), color=TI, k=.01), caja((0, .1, .07), (.028, .09, .024), .015, color=CO, k=.01), cil((0, -.14, 0), .07, .05, .02, g=(90, 0, 0), color=AM, k=.01), *par(curva([(.04, -.17, 0), (.13, -.27, 0), (.1, -.4, 0), (.035, -.47, 0)], [.03, .03, .026, .02], color=AC, k=.012), cil((.13, -.27, 0), .035, .035, .01, color=CO, k=.004)), curva([(0, .17, 0), (.03, .22, -.05), (0, .28, -.1)], .016, color=TU, k=.01)], 900)
def aspiradora():
    ra = lambda P: mezcla(np.tile(lin(TU), (len(P), 1)), lin(BL), paso(.3, .5, np.abs(((P[:, 1]*16) % 1)-.5)))
    h('aspiradora', [elip((0, .1, 0), (.12, .19, .13), color=CO, k=.02), cil((0, .13, 0), .127, .03, .015, g=(90, 0, 0), color=BL, k=.004), curva([(0, -.02, 0), (0, -.2, 0)], [.07, .062], color=ra, k=.01), curva([(0, -.2, 0), (0, -.34, 0), (0, -.44, 0)], [.06, .1, .16], color=AM, k=.02), elip((0, -.5, 0), (.135, .12, .135), color='#0d2c38', k=.004, resta=True), caja((0, .1, .16), (.025, .09, .02), .015, color=TI, k=.02), *par(caja((.0+.12, .2, 0), (.012, .06, .08), .01, color=TI, k=.01))], 1100, .008)
def linterna():
    h('linterna', [cil((0, .03, 0), .042, .14, .02, g=(90, 0, 0), color=AM, k=.01), *[toro((0, y, 0), .042, .008, g=(90, 0, 0), color=TI, k=.004) for y in (.0, .05, .1)], curva([(0, -.1, 0), (0, -.2, 0)], [.05, .088], color=CO, k=.01), cil((0, -.225, 0), .09, .022, .012, g=(90, 0, 0), color=TI, k=.006), cil((0, -.245, 0), .072, .012, .006, g=(90, 0, 0), color='#fff6c4', k=.002), elip((0, .02, .045), (.015, .025, .012), color=CO, k=.003)])
def sonar_mano():
    pan = lambda P: mezcla(mezcla(np.tile(lin('#0b3a46'), (len(P), 1)), lin('#49f2ff'), paso(.007, .003, np.abs((np.hypot(P[:, 0], P[:, 2]-.05) % .035)-.017))), lin('#d6fff0'), paso(.012, .007, np.hypot(P[:, 0]-.03, P[:, 2]-.075)))
    h('sonar_mano', [caja((0, 0, .05), (.115, .04, .11), .03, color=AM, k=.01), cil((0, .04, .05), .085, .012, .006, g=(90, 0, 0), color=pan, k=.003), toro((0, .045, .05), .087, .012, g=(90, 0, 0), color=TI, k=.004), caja((0, 0, -.1), (.03, .03, .08), .02, color=TI, k=.012), elip((0, -.06, .05), (.07, .06, .07), color=TU, k=.01), curva([(.08, 0, .14), (.1, 0, .22)], .01, color=TI, k=.004), elip((.1, 0, .23), .018, color=CO, k=.003)])
def mensaje():
    v = lambda P: mezcla(np.tile(lin('#8fe0c4'), (len(P), 1)), lin('#e8fff4'), paso(.3, .5, np.abs(P[:, 0]*9)))
    h('mensaje', [curva([(0, 0, -.2), (0, 0, .06), (0, 0, .15), (0, 0, .28)], [.115, .115, .06, .045], color=v, k=.02), cil((0, 0, .32), .038, .04, .012, color='#b98149', k=.004), cil((0, 0, -.06), .1, .09, .02, color='#fff0c9', k=.002, solo_color=True), curva([(-.05, -.115, -.05), (.05, -.115, -.03)], .012, color='#c2412f', k=.002)], 700, .008)
def ancla():
    ox = grad('#5c4a48', '#a8673f', 0, 2.4, mot='#d08a4a', f=9)
    h('ancla', [curva([(0, 0, .1), (0, 0, 2.1)], [.13, .1], color=ox, k=.06), toro((0, 0, 2.3), .2, .06, g=(90, 0, 0), color=ox, k=.04), curva([(-.6, 0, 1.85), (.6, 0, 1.85)], .08, color=ox, k=.05), curva([(-.95, 0, .75), (-.65, 0, .2), (0, 0, .02), (.65, 0, .2), (.95, 0, .75)], [.05, .11, .15, .11, .05], color=ox, k=.05), *par(placa([(-.22, -.05), (.0, .28), (.2, -.08), (0, -.02)], (.93, 0, .72), (1, 0, 0), (0, 0, 1), .06, 3, color=ox, k=.05))], 1300, .035, 512)
def cristal():
    fs = []; c = lambda P: mezcla(mezcla(np.tile(lin('#3b2fb8'), (len(P), 1)), lin('#4fe3ff'), paso(.1, 1.1, P[:, 2])), lin('#ffffff'), paso(1.0, 1.6, P[:, 2]))
    for i, (x, y, a, b, l, r) in enumerate(((0, 0, 4, 6, 1.5, .2), (.3, .1, 6, 30, 1.0, .15), (-.28, .12, -8, -28, 1.1, .16), (.05, -.3, 30, 4, .85, .13), (-.1, .32, -32, -4, .75, .12), (.38, -.22, 24, 38, .6, .1))):
        M = rot((a, b, i*17)); e = M@np.array([0, 0, 1.]); fs.append(caja(np.array([x, y, 0])+e*l*.42, (r*.75, r*.75, l*.5), .02, (a, b, i*17), color=c, k=.02)); fs.append(elip(np.array([x, y, 0])+e*l*.9, (r*.6, r*.6, l*.22), (a, b, i*17), color=c, k=.02))
    h('cristal', fs+[elip((0, 0, -.05), (.55, .5, .16), color='#4a4468', k=.08)], 700, .025, rug=.15)
def estalactita():
    fs = []; r = np.random.RandomState(4)
    for i in range(7): a = i*2.4; q = .16*i**.8; l = r.uniform(.9, 2.6)*(1-.07*i); x, y = math.cos(a)*q, math.sin(a)*q; fs.append(curva([(x, y, .2), (x, y, -l*.4), (x+.03, y, -l)], [.3-.02*i, .16, .02], color=grad('#d8c3a4', '#7d6a72', -2.4, .2, mot='#9c8a86', f=6), k=.12))
    h('estalactita', fs, 600, .035, rug=.6)
def coral_luz():
    fs = []; r = np.random.RandomState(9)
    for i in range(9): a = i*2.4; q = .09*i**.9; l = r.uniform(.5, 1.25); x, y = math.cos(a)*q, math.sin(a)*q; fs += [curva([(x*.4, y*.4, -.05), (x, y, l*.5), (x*1.3, y*1.3, l)], [.05, .035, .03], color=grad('#1b3f7a', '#3ce0d0', 0, 1.1), k=.03), elip((x*1.3, y*1.3, l), .085, color='#c8fff0', k=.02)]
    h('coral_luz', fs, 900, .018)
if __name__ == '__main__': correr(dict(cuchillo=cuchillo, cepillo=cepillo, pinzas=pinzas, aspiradora=aspiradora, linterna=linterna, sonar_mano=sonar_mano, mensaje=mensaje, ancla=ancla, cristal=cristal, estalactita=estalactita, coral_luz=coral_luz))
