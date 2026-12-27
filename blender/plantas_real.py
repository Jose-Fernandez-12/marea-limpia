"""Vegetación de las islas: pasto, helecho, arbusto y platanillo, con hojas recortadas en la textura. Uso: blender -b -P blender/plantas_real.py -- pasto_isla helecho arbusto platanillo"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *
from realista import Tiras, tejido, exportar, retrato
from arrecife_real import tex_hojas, curva_hoja
from construcciones_real import _tex_palma, _imagenes
def _listo(n, R, im): o = tejido(R.malla(n), im); exportar(n, o); retrato(n, ((35, 14), (90, 6), (180, 14)), tam=380, asp=.75, carpeta=os.environ.get('FOTO')); print('>>', n, sum(len(p.vertices)-2 for p in o.data.polygons), 'triángulos')
def pasto_isla():
    az = np.random.default_rng(3); R = Tiras()
    for k in range(46): a = az.random()*6.28; r = .62*math.sqrt(az.random()); L = .42+.42*az.random(); C, X = curva_hoja((math.cos(a)*r, math.sin(a)*r, -.05), az.random()*6.28, L, (1.45, .35+.7*az.random()), 5, az.normal()*.5); w = .020+.012*az.random(); R.hoja(C, X, [w, w*1.1, w*.95, w*.6, w*.12], (.12, .62, .15, .95))
    _listo('pasto_isla', R, tex_hojas(256, (.042, .068, .012), (.175, .185, .052), 0., .4, 5))
def helecho():
    az = np.random.default_rng(5); R = Tiras()
    for k in range(13): a = k*2.4+.2*az.normal(); el = 1.20-.5*(k/13); L = .95+.35*az.random(); C, X = curva_hoja((.05*math.cos(a), .05*math.sin(a), -.03), a, L, (el, el-1.55), 7, az.normal()*.3); R.hoja(C, X, [.05, .20, .24, .23, .19, .12, .02], (0, .72, 0, 1))
    T, col, alf, h_, rug = _tex_palma(512); col = np.where(alf[..., None] > .2, col*np.float32((.62, .98, .75)), col); _listo('helecho', R, _imagenes(T, col, alf, h_, rug))
def arbusto():
    az = np.random.default_rng(8); R = Tiras()
    for k in range(9): a = k*2.4; d = np.array([math.cos(a)*.55, math.sin(a)*.55, .9]); R.tubo([np.zeros(3)-(0, 0, .1), d*.45, d*(.8+.3*az.random())], [.030, .020, .008], (.79, .99, 0, 3), 4)
    for k in range(120): u = az.normal(size=3); u /= np.linalg.norm(u); u[2] = abs(u[2]); p = u*np.array([.85, .85, .95])*(.55+.5*az.random()**.5)+(0, 0, .18); a = math.atan2(u[1], u[0])+az.normal()*.6; C, X = curva_hoja(p, a, .24+.14*az.random(), (.6*u[2]+.5, -.4), 3, az.normal()*.8); R.hoja(C, X, [.035, .080, .012], (0, .75, 0, 1))
    _listo('arbusto', R, tex_hojas(256, (.026, .052, .010), (.095, .140, .034), .05, .8, 9))
def platanillo():
    az = np.random.default_rng(2); R = Tiras()
    for k in range(11): a = k*2.4+.2*az.normal(); f = k/11; b = (.07*math.cos(a), .07*math.sin(a), -.08); el = 1.40-.35*f; h_ = .55+.6*(1-f); q = np.array([math.cos(a)*.10, math.sin(a)*.10, 1.])*h_; R.tubo([np.array(b), np.array(b)+q*.5, np.array(b)+q], [.030, .022, .014], (.79, .99, 0, 2), 5); C, X = curva_hoja(np.array(b)+q, a, 1.15+.45*az.random(), (el, el-1.7), 8, az.normal()*.35, .08, k); R.hoja(C, X, [.03, .16, .22, .24, .23, .18, .11, .01], (0, .75, 0, 1))
    _listo('platanillo', R, tex_hojas(512, (.030, .066, .011), (.115, .175, .036), .10, 1.2, 4))
if __name__ == '__main__': correr(globals())
