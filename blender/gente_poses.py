"""Animaciones de personas: movimiento calculado con la anatomía (cadera -> rodilla -> tobillo -> aleta, con su retraso).
Ejes del cuerpo: x = izquierda, -y = frente, z = arriba. Ángulos en grados; brazos por cinemática inversa."""
import bpy, math, numpy as np
from mathutils import Matrix, Vector, Euler, Quaternion
def S(u, f=0.): return math.sin(2*math.pi*(u+f))
def C(u, f=0.): return math.cos(2*math.pi*(u+f))
def suave(a, b, x): x = min(1, max(0, (x-a)/(b-a))); return x*x*(3-2*x)
def curva(u, *kv):
    """Interpolación cíclica suave entre claves (u, valor o tupla)."""
    kv = sorted(kv); n = len(kv); k = max([i for i in range(n) if kv[i][0] <= u], default=n-1); a, b = kv[k], kv[(k+1) % n]; ub = b[0]+(1 if k == n-1 else 0); ua = a[0]-(1 if u < a[0] else 0); ub = ub-(1 if u < a[0] else 0); t = suave(ua, ub, u) if ub > ua else 0
    return a[1]+(b[1]-a[1])*t if not hasattr(a[1], '__len__') else tuple(x+(y-x)*t for x, y in zip(a[1], b[1]))
LADOS = (('L', 1, 0.), ('R', -1, .5))
class Pose:
    def __init__(s, a): s.a = a; s.o = {}; s.B = [b for b in a.data.bones]; s.M = {b.name: b.matrix_local.to_3x3() for b in s.B}; s.h = {b.name: b.head_local.copy() for b in s.B}; s.y = {b.name: (b.tail_local-b.head_local).normalized() for b in s.B}; s.pa = {b.name: b.parent.name if b.parent else None for b in s.B}; s.alc = (s.h['antebrazo.R']-s.h['hombro.R']).length+(s.h['mano.R']-s.h['antebrazo.R']).length
    def r(s, h, x=0, y=0, z=0): s.o[h] = ('r', x, y, z)
    def t(s, h, x=0, y=0, z=0): s.o[h+'#'] = Vector((x, y, z))
    def d(s, h, v, giro=0): s.o[h] = ('d', Vector(v).normalized(), giro)
    def ik(s, l, T, polo, giro=0): s.o['ik'+l] = (Vector(T)*s.alc, Vector(polo), giro)
    def m(s, l, dedos, pulgar): s.o['mano.'+l] = ('m', Vector(dedos).normalized(), Vector(pulgar))
    def resuelve(s):
        A, P, Q, T = {None: Matrix.Identity(3)}, {}, {}, {}
        def orden(b): return [b]+[x for c in b.children for x in orden(c)]
        for b in [x for r in s.B if r.parent is None for x in orden(r)]:
            n = b.name; p = s.pa[n]; Ap = A[p]; P[n] = (P[p]+Ap@(s.h[n]-s.h[p]) if p else s.h[n].copy()); t = s.o.get(n+'#')
            if t is not None: P[n] += Ap@t; T[n] = t
            o = s.o.get(n); l = n[-1]
            if n[:-2] in ('hombro', 'antebrazo') and 'ik'+l in s.o:
                v, polo, giro = s.o['ik'+l]
                if n[:-2] == 'hombro':
                    l1, l2 = (s.h['antebrazo.'+l]-s.h[n]).length, (s.h['mano.'+l]-s.h['antebrazo.'+l]).length; D = min(v.length, (l1+l2)*.995); e = v.normalized(); c = (l1*l1+D*D-l2*l2)/(2*l1*D); c = max(-1, min(1, c)); q = (polo-e*polo.dot(e)).normalized(); s.codo = e*l1*c+q*l1*math.sqrt(1-c*c); s.fin = e*D; o = ('d', s.codo.normalized(), giro)
                else: o = ('d', (s.fin-s.codo).normalized(), giro)
            if o is None: Ab = Ap.copy()
            elif o[0] == 'r': Ab = Ap@Euler([math.radians(x) for x in o[1:]], 'XYZ').to_matrix()
            elif o[0] == 'd': v = Ap@s.y[n]; Ab = v.rotation_difference(o[1]).to_matrix()@Ap; Ab = (Matrix.Rotation(math.radians(o[2]), 3, o[1])@Ab) if o[2] else Ab
            else: # mano: dedos y pulgar absolutos
                y = o[1]; z = (o[2]-y*o[2].dot(y)).normalized(); x = y.cross(z); Ab = Matrix((x, y, z)).transposed()@s.M[n].inverted()
            A[n] = Ab; M = s.M[n]; Q[n] = (M.inverted()@Ap.inverted()@Ab@M).to_quaternion()
        return Q, {k: s.M[k].inverted()@v for k, v in T.items()}
def clip(a, nom, n, f, paso_=2):
    a.animation_data_create(); ac = bpy.data.actions.new(nom); a.animation_data.action = ac; antes = {}
    for b in a.pose.bones: b.rotation_mode = 'QUATERNION'
    for k in range(0, n+1, paso_):
        p = Pose(a); f(p, k/n); Q, T = p.resuelve()
        for h, q in Q.items():
            if h in antes and antes[h].dot(q) < 0: q.negate()
            antes[h] = q.copy(); b = a.pose.bones[h]; b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=k)
        for h, v in T.items(): b = a.pose.bones[h]; b.location = v; b.keyframe_insert('location', frame=k)
    t = a.animation_data.nla_tracks.new(); t.name = nom; t.strips.new(nom, 0, ac); a.animation_data.action = None
    for b in a.pose.bones: b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)

# ---------- Bajo el agua ----------
def patada(p, u, amp=16, flex=16, base=2, abre=2.5, pie=38):
    """Patada de aleteo: la fuerza nace en la cadera y llega tarde a la rodilla, al tobillo y a la aleta."""
    for l, sg, f in LADOS: w = u+f; p.r('muslo.'+l, base+amp*S(w), 0, 0); p.r('pantorrilla.'+l, max(3, flex+flex*.95*S(w, -.20)), 0, 0); p.r('pie.'+l, pie+13*S(w, -.30), 0, sg*4); p.r('aleta1.'+l, 17*S(w, -.42)*amp/16); p.r('aleta2.'+l, 26*S(w, -.52)*amp/16); p.o['muslo.'+l] = ('r', base+amp*S(w), -sg*abre, 0)
def brazos_atras(p, u, k=1.):
    for l, sg, f in LADOS: b = S(u, .2+f*.3)*k; p.d('hombro.'+l, (sg*(.30+.03*b), .20+.06*b, -.93)); p.d('antebrazo.'+l, (sg*(.02+.05*b), -.16+.06*b, -.98)); p.m(l, (sg*-.02, -.10+.10*S(u, f), -1), (0, -1, -.1))
def nadar(p, u): # dos patadas completas por ciclo; el tronco rola una vez
    w = u*2; p.r('pelvis', 3*S(w*1, .1), 3.5*S(w), 5*S(u)); p.t('pelvis', 0, .012*S(w*2 % 1), 0); p.r('espalda1', -3, -2*S(w), -1.5*S(u)); p.r('espalda2', -4-1.5*S(w, .1), -2.5*S(w, .05), -2*S(u)); p.r('pecho', -5-1.5*S(w, .2), -3*S(w, .08), -3*S(u, -.05)); p.r('cuello', -20, 0, 2*S(u, .2)); p.r('cabeza', -28+2*S(w, .3), 2*S(u, .3), 5*S(u, .25)); patada(p, w, 17, 17, 4); brazos_atras(p, u)
def nadar_rapido(p, u): # patada amplia y cuerpo que ondula, brazos pegados
    w = u*2; o = S(w*1); p.r('pelvis', 4*S(w, .12), 6*S(w), 7*S(u)); p.t('pelvis', 0, .020*S(w), 0); p.r('espalda1', -3+2*S(w, .02), -4*S(w), -2*S(u)); p.r('espalda2', -4+2*S(w, -.05), -4*S(w, .05), -2*S(u)); p.r('pecho', -5+2.5*S(w, -.12), -4*S(w, .08), -4*S(u)); p.r('cuello', -22, 0, 0); p.r('cabeza', -30-3*S(w, -.12), 0, 4*S(u, .25)); patada(p, w, 26, 21, 5, 1.5, 42)
    for l, sg, f in LADOS: p.d('hombro.'+l, (sg*.20, .16+.05*S(w, f), -.95)); p.d('antebrazo.'+l, (sg*-.04, -.10, -.99)); p.m(l, (0, -.05, -1), (sg*-.6, -.8, 0))
def rana(p, u): # patada de rana: recoge, abre, empuja y se desliza
    rec = curva(u, (0, 0), (.30, 1), (.42, 1), (.58, 0), (.95, 0)); abre = curva(u, (0, .05), (.30, .35), (.44, 1.), (.58, .05), (.95, .05)); emp = curva(u, (0, 0), (.42, 0), (.55, 1), (.75, .3)); p.r('pelvis', -4*rec+2*emp); p.t('pelvis', 0, 0, .05*emp-.03*rec); p.r('espalda1', -3+2*rec); p.r('espalda2', -4-1.5*emp); p.r('pecho', -6-2*emp); p.r('cuello', -20); p.r('cabeza', -28-3*emp+2*rec, 0, 5*S(u, .1))
    for l, sg, f in LADOS: p.r('muslo.'+l, 6-34*rec, -sg*(4+24*abre), sg*14*abre); p.r('pantorrilla.'+l, 8+82*rec, 0, 0); p.r('pie.'+l, 40-48*rec+8*emp, 0, sg*(6+34*abre*rec)); p.r('aleta1.'+l, 12*emp-10*rec*abre); p.r('aleta2.'+l, 20*emp-12*rec*abre)
    for l, sg, f in LADOS: k = .5+.5*S(u, .2); p.ik(l, (sg*-.30, -.52-.03*k, -.52+.04*k), (sg*.8, .3, -.8)); p.m(l, (sg*-.85, -.45, .1), (0, -.5, .85))
def piernas_quietas(p, u, k=1.):
    for l, sg, f in LADOS: w = u+f; p.r('muslo.'+l, -14+9*k*S(w), -sg*5, sg*4); p.r('pantorrilla.'+l, 34+12*k*S(w, -.2), 0, 0); p.r('pie.'+l, 24+10*k*S(w, -.3), 0, sg*6); p.r('aleta1.'+l, 10*k*S(w, -.4)); p.r('aleta2.'+l, 17*k*S(w, -.5))
def flotar(p, u): # respira: al inhalar sube un poco; las manos reman suave
    b = S(u); p.r('pelvis', 5+1.5*b, 1.5*S(u, .3), 2*S(u, .1)); p.t('pelvis', .010*S(u, .4), 0, .028*S(u, -.18)); p.r('espalda1', -1); p.r('espalda2', -2-1.2*b); p.r('pecho', -3-2.4*b, 0, -2*S(u, .1)); p.r('cuello', -8+1*b, 0, 5*S(u, .35)); p.r('cabeza', -10+1.5*S(u, .3), 1.5*S(u, .2), 9*S(u, .35)); piernas_quietas(p, u, 1.)
    for l, sg, f in LADOS: w = u*2+f*.2; p.r('clavicula.'+l, 0, sg*-2*b, 0); p.ik(l, (sg*(.52+.10*S(w)), -.42+.07*C(w), -.42+.05*S(w*2 % 1)), (sg*.7, .8, -.5)); p.m(l, (sg*(.10+.35*S(w)), -.95, -.18+.2*C(w)), (sg*-.85, -.1, .45+.35*S(w)))
def superficie(p, u): # erguido, pedaleo suave y manos remando a flor de agua
    b = S(u); p.r('pelvis', -3+2*b, 2*S(u, .25), 0); p.t('pelvis', 0, 0, .035*S(u*2 % 1)); p.r('espalda2', -2); p.r('pecho', -2-2*b, 0, 3*S(u, .1)); p.r('cuello', -4, 0, 4*S(u, .3)); p.r('cabeza', -8+2*S(u, .3), 0, 8*S(u, .3))
    for l, sg, f in LADOS: w = u*2+f; p.r('muslo.'+l, -22+17*S(w), -sg*6, sg*4); p.r('pantorrilla.'+l, 36+22*S(w, -.22), 0, 0); p.r('pie.'+l, 26+12*S(w, -.3)); p.r('aleta1.'+l, 14*S(w, -.4)); p.r('aleta2.'+l, 22*S(w, -.5)); v = u*2+f*.1; p.ik(l, (sg*(.60+.16*S(v)), -.50+.12*C(v), -.12+.05*C(v*2 % 1)), (sg*.6, .7, -.7)); p.m(l, (sg*(.35+.5*S(v)), -.9, 0), (sg*-.8, -.1, .5*S(v)+.2))
def crol(p, u): # nado de superficie: brazada alternada, rolido del tronco y patada de seis tiempos
    rol = 26*S(u, .02); p.r('pelvis', 0, 0, rol*.55); p.r('espalda1', -2, 0, rol*.15); p.r('espalda2', -3, 0, rol*.15); p.r('pecho', -5, 0, rol*.25); res = curva(u, (0, 0), (.62, 0), (.74, 1), (.84, 1), (.95, 0)); p.r('cuello', -14, 0, -rol*.5-22*res); p.r('cabeza', -16+4*res, 0, -rol*.45-34*res); patada(p, u*3, 12, 11, 4)
    for l, sg, f in LADOS:
        w = (u+f) % 1; x, y, z, cx, cy = curva(w, (0, (.22, -.12, .97, .9, -.3)), (.12, (.24, -.28, .90, .9, -.5)), (.26, (.16, -.70, .35, 1., .1)), (.40, (.04, -.62, -.25, 1., .5)), (.54, (.26, -.10, -.88, .9, .6)), (.66, (.52, .30, -.55, .5, 1.)), (.80, (.58, .26, .30, .7, 1.)), (.91, (.40, .06, .82, .9, .5))); p.r('clavicula.'+l, 0, -sg*16*max(0, C(w)), 0); p.ik(l, (sg*x, y, z), (sg*cx, cy, .1)); rem = suave(.14, .26, w)*(1-suave(.5, .6, w)); p.m(l, (sg*(.05-.2*rem), -.35-.35*rem, .9-1.9*rem) if w < .55 else (sg*.1, -.55, -.75+1.6*suave(.66, .92, w)), (sg*-.95, -.2, .1))
# ---------- Herramientas ----------
def cuerpo_uso(p, u, lado=8, inc=8, amp=.8): p.r('pelvis', 6+1.5*S(u), 0, lado*.4); p.t('pelvis', 0, 0, .018*S(u, -.2)); p.r('espalda1', 2, 0, lado*.2); p.r('espalda2', inc*.4, 0, lado*.4); p.r('pecho', inc*.6, 0, lado*.6); p.r('cuello', -10, 0, -lado*.5); p.r('cabeza', -14, 0, -lado*.6); piernas_quietas(p, u, amp)
def usar_cuchillo(p, u): # aserrar: el tronco acompaña cada tirón; la otra mano sujeta la red
    k = C(u*3 % 1); cuerpo_uso(p, u, 10+7*k, 12); p.r('cabeza', -6+2*k, 0, -8); p.r('clavicula.R', 0, 0, 5*k); p.ik('R', (.10+.10*k, -.60-.17*k, -.14-.05*k), (-.9, .6, -.7)); p.m('R', (.35+.1*k, -.93, .05), (.75, .25, .62)); p.ik('L', (-.10+.02*S(u*3 % 1), -.72+.03*k, -.02), (.9, .4, -.8)); p.m('L', (-.35, -.9, .25), (-.5, 0, .85))
def cepillar(p, u): # círculos con presión; la izquierda se apoya en la piedra
    a, b = C(u*2 % 1), S(u*2 % 1); cuerpo_uso(p, u, 8+5*a, 10); p.r('cabeza', -8+2*b, 0, -6+3*a); p.r('clavicula.R', 0, 4*b, 4*a); p.ik('R', (.12+.20*a, -.78-.03*b, .08+.20*b), (-1, .3, -.6)); p.m('R', (.05+.15*a, -.95, .25+.15*b), (.9, .1, .3)); p.ik('L', (.20, -.86, .22+.01*b), (1, .3, -.5)); p.m('L', (0, -.55, .85), (-.95, 0, .2))
def usar_pinzas(p, u): # dos manos: aprieta, y jala con todo el cuerpo
    t = curva(u, (0, 0), (.22, .1), (.50, 1), (.62, .9), (.85, 0)); tm = .012*S(u*9 % 1)*t; p.r('pelvis', 10-16*t, 0, 4); p.t('pelvis', 0, .07*t, -.02*t); p.r('espalda1', 6-6*t); p.r('espalda2', 8-9*t); p.r('pecho', 8-10*t, 0, 6); p.r('cuello', -10+4*t); p.r('cabeza', -14+8*t, 0, -5)
    for l, sg, f in LADOS: p.r('muslo.'+l, -26-26*t+4*S(u, f), -sg*(9+4*t), sg*8); p.r('pantorrilla.'+l, 46+18*t); p.r('pie.'+l, 14-10*t, 0, sg*6); p.r('aleta1.'+l, 6*S(u, f)-6*t); p.r('aleta2.'+l, 9*S(u, f+.2)-8*t)
    y = -.80+.32*t+tm; p.ik('R', (.22, y+.08, -.12+.05*t), (-.9, .5, -.8)); p.m('R', (.12, -.97, .1), (.35, .1, .92)); p.ik('L', (-.16, y-.10, -.08+.05*t), (.9, .4, -.9)); p.m('L', (-.45, -.75, .45), (-.35, .2, .9))
def usar_sonar(p, u): # apunta, sostiene y barre despacio
    k = S(u); g = max(0, S(u*2 % 1))**2; cuerpo_uso(p, u, 5+9*k, 3); p.r('cabeza', -14, 0, -6+4*k); p.ik('R', (.22-.16*k, -.90+.035*g, .12), (-.7, .3, -1)); p.m('R', (.05-.18*k, -.98, .10+.05*g), (.12, .1, .95)); p.ik('L', (-.32-.16*k, -.70+.03*g, .02), (.8, .4, -.9)); p.m('L', (-.75, -.6, .1), (-.2, .2, .95))
def usar_aspiradora(p, u): # barrido ancho con las dos manos
    k = S(u); cuerpo_uso(p, u, 4+16*k, 10, 1.); p.r('cabeza', -6, 0, 3+8*k); p.ik('R', (.18-.18*k, -.66, -.38+.05*C(u*2 % 1)), (-.9, .5, -.7)); p.m('R', (.05-.35*k, -.93, -.30), (.2, -.2, .95)); p.ik('L', (-.24-.16*k, -.80, -.22), (.9, .4, -.8)); p.m('L', (-.55, -.7, -.2), (-.2, -.2, .95))
def usar_linterna(p, u): # la luz explora; el otro brazo equilibra
    k = S(u); cuerpo_uso(p, u, 4+10*k, 2); p.r('cabeza', -14+4*S(u*2 % 1), 0, 2+10*k); p.ik('R', (.10-.14*k, -.80, .06+.05*S(u*2 % 1)), (-.8, .3, -1)); p.m('R', (.04-.25*k, -.97, .05+.10*S(u*2 % 1)), (.15, .05, .97)); p.ik('L', (.44+.05*S(u, .2), -.42, -.46), (.7, .8, -.5)); p.m('L', (.1, -.95, -.2), (-.85, -.1, .4))
def recoger(p, u): # estira el brazo, toma la pieza y la guarda en la bolsa de la cadera
    v = curva(u, (0, 0), (.30, 1), (.42, 1), (.72, -.6), (.9, -.2)); a = max(0, v); b = max(0, -v); p.r('pelvis', 5+10*a, 0, 10*a-6*b); p.r('espalda1', 6*a, 0, 4*a); p.r('espalda2', 10*a, 0, 8*a-4*b); p.r('pecho', 8*a, 0, 12*a-8*b); p.r('cuello', -10, 0, -8*a-8*b); p.r('cabeza', -12+14*b, 0, -10*a-14*b); piernas_quietas(p, u, 1.5)
    T = curva(u, (0, (-.48, -.45, -.45)), (.30, (.10, -.95, -.12)), (.42, (.10, -.88, -.12)), (.70, (-.18, -.12, -.72)), (.86, (-.40, -.32, -.60))); p.ik('R', T, (-.9, .5, -.6)); p.m('R', (.05, -.95+.5*b, -.3-.6*b), (.75, -.1, .6)); p.ik('L', (.50, -.36+.1*a, -.44+.10*a), (.7, .8, -.5)); p.m('L', (.2, -.95, -.1), (-.85, -.1, .4))
def celebrar(p, u): # puños arriba y vuelta de cadera
    b = abs(S(u)); p.r('pelvis', -4, 5*S(u), 8*S(u)); p.t('pelvis', 0, 0, .10*b); p.r('espalda2', -4); p.r('pecho', -8-4*b, -5*S(u), -6*S(u)); p.r('cuello', -8); p.r('cabeza', -14-6*b, 6*S(u), 0); piernas_quietas(p, u*2 % 1, 1.6)
    for l, sg, f in LADOS: p.r('clavicula.'+l, 0, -sg*14, 0); p.ik(l, (sg*(.40+.08*b), -.18, .62+.24*b), (sg*1, -.2, .1)); p.m(l, (sg*-.1, -.1, 1), (sg*-.9, .1, 0))
def golpe(p, u): # susto: se encoge y agita los brazos
    k = math.sin(math.pi*min(1, u*1.25))**1.5; t = S(u*4 % 1)*k; p.r('pelvis', 5-22*k, 0, 10*t); p.t('pelvis', 0, .10*k, 0); p.r('espalda2', 12*k); p.r('pecho', 12*k, 0, -10*t); p.r('cabeza', -10-10*k, 0, 14*t)
    for l, sg, f in LADOS: p.r('muslo.'+l, -14-34*k+8*t*sg, -sg*(5+8*k), 0); p.r('pantorrilla.'+l, 34+34*k); p.r('pie.'+l, 24-10*k); p.r('aleta1.'+l, 12*t*sg); p.r('aleta2.'+l, 18*t*sg); p.ik(l, (sg*(.50+.10*t), -.45-.10*k, -.40+.60*k+.1*t*sg), (sg*.9, .6, -.4)); p.m(l, (sg*.1, -.7, -.3+1.2*k), (sg*-.9, 0, .3))
# ---------- En tierra ----------
def quieto(p, u, abre=.20):
    b = S(u*2 % 1); p.r('pelvis', 0, 1.2*S(u), 1.5*S(u, .1)); p.t('pelvis', .012*S(u), 0, -.003+.002*b); p.r('espalda2', 1-.8*b, -1*S(u), 0); p.r('pecho', 1-1.4*b, -.8*S(u), -1*S(u)); p.r('cuello', 1, 0, 3*S(u, .3)); p.r('cabeza', -1+1*b, 1*S(u), 8*S(u, .3))
    for l, sg, f in LADOS: p.r('muslo.'+l, -.5, -1.2*S(u), sg*3); p.r('pantorrilla.'+l, 2); p.r('pie.'+l, -1.5); p.r('clavicula.'+l, 0, sg*-1*b, 0); p.d('hombro.'+l, (sg*(abre+.01*b), .04+.02*S(u, f), -.97)); p.d('antebrazo.'+l, (sg*(abre*.4), -.26+.02*S(u, f), -.96)); p.m(l, (sg*.02, -.22, -.97), (sg*-.35, -.93, .1))
def paso_(p, u, z, r, inc, braz, codo): # zancada: apoyo de talón, carga, despegue y balanceo
    cad = 1-abs(S(u)); p.r('pelvis', inc*.4, 3*S(u), 7*S(u, .25)*r); p.t('pelvis', .018*S(u), 0, z*(cad-1)); p.r('espalda1', inc*.2, -1.5*S(u), -3*S(u, .25)*r); p.r('espalda2', inc*.2, -1.5*S(u), -5*S(u, .25)*r); p.r('pecho', inc*.2, 0, -6*S(u, .25)*r); p.r('cuello', -inc*.3, 0, 3*S(u, .25)); p.r('cabeza', -inc*.4+1.5*S(u*2 % 1), 0, 4*S(u, .25))
    for l, sg, f in LADOS:
        w = (u+f) % 1; mu, pa, pi, pu = r_(w, p.cic); p.r('muslo.'+l, mu, 0, sg*2); p.r('pantorrilla.'+l, pa); p.r('pie.'+l, pi, 0, sg*3); p.r('punta.'+l, pu); h = -mu*braz; p.d('hombro.'+l, (sg*.20, math.sin(math.radians(-h+4)), -math.cos(math.radians(-h+4)))); q = -h+4-codo-max(0, h)*.5; p.d('antebrazo.'+l, (sg*.05, math.sin(math.radians(q)), -math.cos(math.radians(q)))); p.m(l, (0, math.sin(math.radians(q-6)), -math.cos(math.radians(q-6))), (sg*-.35, -.9*abs(math.cos(math.radians(q)))-.1, -.6*math.sin(math.radians(q))))
def r_(w, cic): return curva(w, *cic)
ANDAR = [(0, (-25, 4, -2, 0)), (.10, (-20, 14, 9, 0)), (.30, (-2, 5, -5, 0)), (.48, (16, 6, -10, -12)), (.60, (8, 38, 18, -26)), (.74, (-17, 62, 6, 0)), (.90, (-28, 18, -3, 0))]
CORRER = [(0, (-34, 22, -4, 0)), (.12, (-22, 38, -14, 0)), (.32, (14, 20, 8, -20)), (.42, (22, 24, 26, -26)), (.60, (0, 82, 22, 0)), (.78, (-38, 92, 4, 0)), (.92, (-46, 42, -4, 0))]
def caminar(p, u): p.cic = ANDAR; paso_(p, u, .030, 1., 3, .75, 14)
def correr(p, u): p.cic = CORRER; paso_(p, u, .055, 1.3, 12, 1.0, 78)
def caer(p, u): # salto al agua con paso de gigante: una mano sujeta el visor
    k = S(u); p.r('pelvis', 4); p.r('pecho', 4); p.r('cabeza', 4); p.r('muslo.L', -38+3*k, -4, 0); p.r('pantorrilla.L', 28); p.r('pie.L', 10); p.r('muslo.R', 18-3*k, 4, 0); p.r('pantorrilla.R', 26); p.r('pie.R', 18); p.ik('R', (.34, -.42, .30), (-1, .2, -.6)); p.m('R', (.6, .1, .8), (.4, -.2, .4)); p.ik('L', (.72, -.18, .30+.08*k), (.5, .8, -.4)); p.m('L', (.8, -.4, .3), (-.2, -.7, .5))
def hablar(p, u): # gestos con las manos que siguen el ritmo de la voz
    quieto(p, u); g = curva(u, (0, .2), (.12, 1), (.30, .7), (.42, 1), (.60, .15), (.85, .1)); g2 = curva(u, (0, .1), (.40, .1), (.55, 1), (.70, .8), (.85, .15)); b = S(u*4 % 1); p.r('cabeza', -2+4*b*max(g, g2), 3*S(u), 7*S(u, .2)); p.r('pecho', 1, 0, 5*(g-g2))
    p.ik('R', (-.30+.34*g*.6, -.10-.42*g, -.93+.48*g+.05*b*g), (-.8, .7, -.6)); p.m('R', (.15*g, -.25-.75*g, -.95+1.05*g), (.5+.3*g, -.8+.8*g, .5*g)); p.ik('L', (.30-.30*g2*.6, -.10-.42*g2, -.93+.50*g2+.05*b*g2), (.8, .7, -.6)); p.m('L', (-.1*g2, -.25-.75*g2, -.95+1.1*g2), (-.5-.5*g2, -.8+.9*g2, .3*g2))
def saludar(p, u): quieto(p, u); k = S(u*3 % 1); p.r('cabeza', -4, 6, 0); p.r('clavicula.R', 0, 10, 0); p.ik('R', (-.42+.06*k, -.30, .48), (-.9, .2, -.6)); p.m('R', (.22*k-.1, -.15, 1), (.95, .1, 0))
AGUA = [('flotar', 96, flotar), ('nadar', 64, nadar), ('nadar_rapido', 44, nadar_rapido), ('rana', 72, rana), ('superficie', 72, superficie), ('crol', 52, crol), ('usar_cuchillo', 54, usar_cuchillo), ('cepillar', 48, cepillar), ('usar_pinzas', 60, usar_pinzas), ('usar_sonar', 72, usar_sonar), ('usar_aspiradora', 64, usar_aspiradora), ('usar_linterna', 88, usar_linterna), ('recoger', 24, recoger), ('celebrar', 40, celebrar), ('golpe', 24, golpe), ('caminar', 28, caminar), ('correr', 18, correr), ('quieto', 120, quieto), ('caer', 24, caer)]
TIERRA = [('quieto', 120, quieto), ('hablar', 108, hablar), ('saludar', 48, saludar)]
def poner(nom, a):
    for n, k, f in (AGUA if nom.startswith('buzo') else TIERRA): clip(a, n, k, f)
    print('>> clips', nom, len(a.animation_data.nla_tracks), flush=True)
def ver(a, nom, clips, cuadros, carpeta, objs, vista=(60, 8), inc=0, tam=230):
    """Tira de cuadros de cada animación para revisarla de un vistazo."""
    import realista as R, os; s = bpy.context.scene; [setattr(t, 'mute', True) for t in a.animation_data.nla_tracks]; filas = []
    s.render.engine = 'BLENDER_WORKBENCH'; s.display.shading.light = 'STUDIO'; s.display.shading.color_type = 'TEXTURE'; s.display.shading.show_cavity = True; s.display.shading.show_shadows = False; s.world = s.world or bpy.data.worlds.new('w'); s.world.color = (.25, .45, .5)
    cd = bpy.data.cameras.new('_c'); cd.type = 'ORTHO'; cd.ortho_scale = 2.7; cam = bpy.data.objects.new('_c', cd); s.collection.objects.link(cam); s.camera = cam; s.render.resolution_x = s.render.resolution_y = tam; s.view_settings.view_transform = 'Standard'; tmp = os.path.join(carpeta, f'_p{os.getpid()}.png')
    for c in clips:
        t = a.animation_data.nla_tracks[c]; t.mute = False; n = int(t.strips[0].frame_end); i_ = math.radians(INC.get(c, 0)); a.rotation_euler = (i_, 0, 0); ctr = Vector((0, 0, .92)); a.location = ctr-a.rotation_euler.to_matrix()@ctr; px = []
        for k in range(cuadros):
            s.frame_set(int(n*k/cuadros)); az, el = math.radians(vista[0]), math.radians(vista[1]); v = Vector((math.sin(az)*math.cos(el), -math.cos(az)*math.cos(el), math.sin(el))); cam.location = ctr+v*6; cam.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler(); s.render.filepath = tmp; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(tmp, check_existing=False); px.append(np.array(i.pixels[:], np.float32).reshape(tam, tam, 4)); bpy.data.images.remove(i)
        filas.append(np.concatenate(px, 1)); t.mute = True
    T = np.concatenate(filas[::-1], 0); i = bpy.data.images.new('tira', T.shape[1], T.shape[0]); i.pixels.foreach_set(T.ravel()); i.filepath_raw = os.path.join(carpeta, nom+'.png'); i.file_format = 'PNG'; i.save(); os.remove(tmp); [setattr(t, 'mute', False) for t in a.animation_data.nla_tracks]; a.rotation_euler = (0, 0, 0); a.location = (0, 0, 0); s.frame_set(0)
    for o in [o for o in bpy.data.objects if o.name in ('_sol', '_c')]: bpy.data.objects.remove(o)
INC = {'nadar': 77, 'nadar_rapido': 77, 'rana': 77, 'flotar': 20, 'crol': 72, 'usar_cuchillo': 25, 'cepillar': 25, 'usar_pinzas': 25, 'usar_sonar': 25, 'usar_aspiradora': 25, 'usar_linterna': 25, 'recoger': 30, 'golpe': 25}
if __name__ == '__main__': # blender -b modelo.blend -P gente_poses.py -- carpeta clip clip...  (vuelve a crear los clips y saca la tira)
    import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); ar = sys.argv[sys.argv.index('--')+1:]; a = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    while a.animation_data and a.animation_data.nla_tracks: a.animation_data.nla_tracks.remove(a.animation_data.nla_tracks[0])
    T = dict((n, (k, f)) for n, k, f in AGUA+TIERRA)
    for c in ar[2:]: clip(a, c, *T[c])
    ver(a, ar[1], ar[2:], 8, ar[0], None)
