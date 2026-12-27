"""Cuevas de roca fracturada, con repisas, grietas y tragaluces. Mismo trazado (app/mundo/cuevas.json) que usa el juego para chocar: la pared nunca se mete más de un palmo en el hueco.
Color por vértice: R = sombra de contacto, G = qué tan adentro está, B = veta mineral. Uso: blender -b -P blender/cuevas_real.py -- cristales manaties luna"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from formas_v3 import *
from realista import fbm, celdas
VOX = {'cristales': (.40, 15000), 'manaties': (.38, 12000), 'luna': (.62, 17000)}
T = lambda x, y, z: (x, -z, y) # Godot -> Blender
def cueva(q):
    limpiar(); vox, tris = VOX[q['id']]; e = vox/.40
    B = [elip(T(*r[:3]), (r[3], r[5], r[4]), k=3.) for r in q['roca']]; H = [curva([T(*h[:3]), T(*h[3:6])], [h[6], h[7]], n=1, k=1.2, resta=True) for h in q['hueco']]; L = [curva([T(x, y, z), T(x+.35*12, y+12, z+.30*12)], [r, r*1.5], n=1, k=.5, resta=True) for x, y, z, r in q.get('luz', [])]
    for f in B: f.d = (lambda d: lambda P: d(P)-1.6*e*(fbm(P, .10/e, 3)-.5)*2)(f.d); f.lo[2] = -3.; f.lo[:2] -= 3; f.hi += 3
    for f in H: f.d = (lambda d: lambda P: d(P)-.30-.9*e*fbm(P+9, .22/e, 2))(f.d); f.lo -= 2.2; f.hi += 2.2
    V, Q = mallar(B+H+L, vox); N = normales(B+H, V, .25); hue = campo([F(f.d, f.lo, f.hi, k=1.2) for f in H], V); den = paso(1.6, -.4, hue); P = V+np.stack([fbm(V+k*31, .16/e, 3)-.5 for k in range(3)], 1)*3.2*e; D = np.zeros(len(V), np.float32)
    for f, k, a in ((.17/e, 1.25*e, .62), (.42/e, .55*e, .5), (1.05/e, .20*e, .55)): d1, d2, i = celdas(P*np.float32((1, 1, 1/a*.62)), f, .9); r = np.modf(np.abs(np.sin(np.asarray(i, np.float64)*12.9898+f*7)*43758.55))[0].astype(np.float32); D += k*((r-.5)*.95-.60*np.exp(-((d2-d1)/.10)**2))
    z = (V[:, 2]+.16*V[:, 0]+(fbm(V, .07/e, 3)-.5)*5*e)*(.62/e); fr = z-np.floor(z); piso_ = np.modf(np.abs(np.sin(np.floor(z)*78.2)*43758.5))[0]; D += np.where(fr < .80, .5, .5-(fr-.80)/.20*1.6)*(.5+.8*piso_)*.42*e; ver = 1-.75*np.abs(N[:, 2]); D *= .45+.55*ver # repisas en las paredes, techo más liso
    D = np.where(den > .5, np.minimum(D-.35*e, .10), D); V2 = V+N*D[:, None].astype(np.float32); o = objeto(q['id'], V2, Q); activar(o)
    me = o.data; me.calc_loop_triangles(); N2 = np.empty(len(V)*3, np.float32); me.vertices.foreach_get('normal', N2); N2 = N2.reshape(-1, 3); ao = np.ones(len(V), np.float32)
    for d in (.7*e, 1.8*e, 4.*e): ao -= np.clip(d-campo(B+H, V2+N2*d), 0, d)/d*.22
    grieta = np.clip((D+1.1*e)/(1.2*e), .35, 1); veta = np.clip(.5+.9*(piso_-.5)+.7*(fbm(V, .5/e, 3)-.5), 0, 1); C = np.stack([np.clip(ao*grieta, .10, 1), den, veta], 1).astype(np.float32)
    at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.concatenate([C, np.ones((len(C), 1), np.float32)], 1).ravel()); me.color_attributes.active_color = at
    for a in [a for a in me.color_attributes if a.name != at.name]: me.color_attributes.remove(a)
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, tris/(len(Q)*2)); bpy.ops.object.modifier_apply(modifier='d'); me.shade_smooth()
    m = bpy.data.materials.new('cueva'); m.use_nodes = True; me.materials.clear(); me.materials.append(m); nom = 'cueva_'+q['id']; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(SALIDA, nom+'.glb'), export_format='GLB', use_selection=True, export_yup=True, export_vertex_color='ACTIVE', export_all_vertex_colors=True); print('>>', nom, len(Q)*2, '->', len(me.polygons), [round(float(x), 1) for x in (*V2.min(0), *V2.max(0))], flush=True)
if __name__ == '__main__':
    pide = sys.argv[sys.argv.index('--')+1:]
    for q in json.load(open(os.path.join(AQUI, '..', 'app', 'mundo', 'cuevas.json'))):
        if q['id'] in pide: cueva(q)
