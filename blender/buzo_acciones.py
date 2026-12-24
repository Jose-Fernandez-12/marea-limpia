"""Agrega al buzo las animaciones de trabajo (tallar, cortar, jalar, apuntar, celebrar) sin volver a hornear."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
bpy.ops.wm.open_mainfile(filepath=os.path.join(AQUI, 'buzo.blend')); a = bpy.data.objects['Esqueleto']; S = lambda u, f=0.: math.sin((u+f)*2*math.pi)
for t in [t for t in a.animation_data.nla_tracks if t.name not in ('nadar', 'flotar', 'caminar')]: a.animation_data.nla_tracks.remove(t)
def pies(u, k=.45):
    d = {}
    for s, f in (('.L', 0), ('.R', .5)): d |= {'muslo'+s: (S(u, f)*16*k+6, 0, 0), 'pierna'+s: (14+S(u, f-.2)*12*k, 0, 0), 'pie'+s: (34+S(u, f-.3)*16*k, 0, 0)}
    return d
def tallar(u): w = S(u*3); return pies(u)|{'torso': (0, 0, w*5), 'pecho': (-8, 0, w*8), 'cabeza': (-6, 0, -w*5), 'brazo.R': (-62+w*16, 0, 10+w*16), 'mano.R': (-34-w*18, 0, 0), 'brazo.L': (-48-w*6, 0, 4), 'mano.L': (-46, 0, 0)}
def cortar(u): w = S(u*4); return pies(u)|{'torso': (0, 0, 6), 'pecho': (-6, 0, w*4), 'cabeza': (4, 0, -4), 'brazo.R': (-52+w*20, 0, 20), 'mano.R': (-58-w*26, 0, 0), 'brazo.L': (-60, 0, -12), 'mano.L': (-50+w*4, 0, 0)}
def jalar(u): w = max(0, S(u*2)); return pies(u, .9)|{'torso': (w*10, 0, 0), 'pecho': (w*12, 0, 0), 'cabeza': (-4-w*8, 0, 0), 'brazo.R': (-72+w*26, 0, -6), 'mano.R': (-20-w*52, 0, 0), 'brazo.L': (-72+w*26, 0, 6), 'mano.L': (-20-w*52, 0, 0)}
def apuntar(u): return pies(u)|{'torso': (0, 0, S(u)*2), 'pecho': (S(u)*2, 0, 0), 'cabeza': (-4, 0, S(u)*3), 'brazo.R': (-88+S(u)*3, 0, -8), 'mano.R': (-4, 0, 0), 'brazo.L': (-26+S(u, .3)*4, 0, 10), 'mano.L': (-30, 0, 0)}
def celebrar(u): w = abs(S(u)); return pies(u, 1)|{'torso': (0, 0, S(u)*8), 'pecho': (6, 0, -S(u)*6), 'cabeza': (8, 0, S(u*2)*6), 'brazo.R': (0, -108-w*18, 0), 'mano.R': (0, -14-w*16, 0), 'brazo.L': (0, 108+w*18, 0), 'mano.L': (0, 14+w*16, 0)}
for n, k, f in (('tallar', 48, tallar), ('cortar', 48, cortar), ('jalar', 48, jalar), ('apuntar', 60, apuntar), ('celebrar', 40, celebrar)): animar(n, k, f)
exportar('buzo', anim=True); guardar('buzo')
for n, k in (('tallar', 4), ('cortar', 3), ('jalar', 6), ('apuntar', 4), ('celebrar', 10)):
    for t in a.animation_data.nla_tracks: t.mute = t.name != n
    foto('buzo_'+n, ((45, 8), (100, 6)), zoom=1.1, tam=300, cuadro=k)
