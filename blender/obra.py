"""Taller de construcciones: piezas duras (cajas, tubos, cascos) con materiales calculados (madera, pintura gastada, óxido, piedra) que se hornean a una sola textura.
Las texturas de piedra, óxido y yeso son de Poly Haven (CC0); ver blender/RECURSOS.md. RECURSOS = carpeta con las descargas."""
import sys, os, math, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix, Euler
from realista import activar, limpiar, hornear, quitar, retrato, exportar, desplegar, fbm, celdas
PH = os.environ.get('RECURSOS', '')
def _curva(P, n): # Catmull-Rom que pasa por los puntos
    Q = np.concatenate([[2*P[0]-P[1]], P, [2*P[-1]-P[-2]]]); r = []
    for t in np.linspace(0, len(P)-1, n): i = min(int(t), len(P)-2); f = t-i; a, b, c, d = Q[i:i+4]; r.append(.5*((2*b)+(-a+c)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f**3))
    return np.array(r)
class Nd:
    """Material por nodos con atajos cortos."""
    def __init__(s, nom):
        s.m = bpy.data.materials.new(nom); s.m.use_nodes = True; s.n, s.l = s.m.node_tree.nodes, s.m.node_tree.links; s.n.clear(); s.b = s.n.new('ShaderNodeBsdfPrincipled'); o = s.n.new('ShaderNodeOutputMaterial'); s.l.new(s.b.outputs[0], o.inputs[0]); s.co = s.n.new('ShaderNodeTexCoord').outputs['Object']; s.geo = s.n.new('ShaderNodeNewGeometry'); s.rnd = s.geo.outputs['Random Per Island']; s.N = s.geo.outputs['Normal']; x = s.nodo('ShaderNodeSeparateXYZ', {0: s.co}); s.x, s.y, s.z = x.outputs; s.nz = s.nodo('ShaderNodeSeparateXYZ', {0: s.N}).outputs[2]
    def nodo(s, tipo, ent={}, **p):
        n = s.n.new(tipo)
        for k, v in p.items(): setattr(n, k, v)
        for k, v in ent.items(): s.pon(n.inputs[k], v)
        return n
    def pon(s, i, v):
        if isinstance(v, bpy.types.NodeSocket): s.l.new(v, i)
        else: i.default_value = (*v, 1.) if hasattr(v, '__len__') and len(v) == 3 and i.type == 'RGBA' else v
    def op(s, o, a, b=0., c=0.): return s.nodo('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=o).outputs[0]
    def mas(s, a, b): return s.op('ADD', a, b)
    def por(s, a, b): return s.op('MULTIPLY', a, b)
    def paso(s, a, b, x): return s.nodo('ShaderNodeMapRange', {0: x, 1: a, 2: b, 3: 0., 4: 1.}, interpolation_type='SMOOTHSTEP').outputs[0]
    def mez(s, f, a, b): n = s.nodo('ShaderNodeMix', data_type='RGBA'); s.pon(n.inputs[0], f); s.pon(n.inputs[6], a); s.pon(n.inputs[7], b); return n.outputs[2]
    def mult(s, a, b, f=1.): n = s.nodo('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); s.pon(n.inputs[0], f); s.pon(n.inputs[6], a); s.pon(n.inputs[7], b); return n.outputs[2]
    def gris(s, v): return s.nodo('ShaderNodeCombineColor', {0: v, 1: v, 2: v}).outputs[0]
    def coord(s, e=(1, 1, 1), azar=0.): # coordenadas estiradas; azar corre cada tabla para que no se repita
        c = s.co
        if azar: d = s.por(s.rnd, azar); c = s.nodo('ShaderNodeVectorMath', {0: c, 1: s.nodo('ShaderNodeCombineXYZ', {0: d, 1: d, 2: d}).outputs[0]}, operation='ADD').outputs[0]
        return s.nodo('ShaderNodeVectorMath', {0: c, 1: e}, operation='MULTIPLY').outputs[0]
    def ruido(s, f, d=6, c=None, r=.55, tor=0.): return s.nodo('ShaderNodeTexNoise', {'Vector': c or s.co, 'Scale': f, 'Detail': d, 'Roughness': r, 'Distortion': tor}).outputs[0]
    def celdas(s, f, c=None, que='F1'): return s.nodo('ShaderNodeTexVoronoi', {'Vector': c or s.co, 'Scale': f}, feature=que).outputs[0]
    def foto(s, nom, f=1., canal='diff', c=None):
        import glob; r = glob.glob(f'{PH}/{nom}/textures/*{canal}*.jpg') or glob.glob(f'{PH}/{nom.split(":")[0]}/textures/*{nom.split(":")[-1]}_{canal}*.jpg'); im = bpy.data.images.load(r[0], check_existing=True); im.colorspace_settings.name = 'sRGB' if canal == 'diff' else 'Non-Color'; return s.nodo('ShaderNodeTexImage', {0: s.nodo('ShaderNodeVectorMath', {0: c or s.co, 1: (f, f, f)}, operation='MULTIPLY').outputs[0]}, image=im, projection='BOX', projection_blend=.25).outputs[0]
    def lum(s, c): return s.nodo('ShaderNodeRGBToBW', {0: c}).outputs[0]
    def filo(s, r=.02): return s.paso(.02, .22, s.op('SUBTRACT', 1., s.nodo('ShaderNodeVectorMath', {0: s.nodo('ShaderNodeBevel', {'Radius': r}, samples=4).outputs[0], 1: s.N}, operation='DOT_PRODUCT').outputs[1])) # 1 en los cantos
    def rincon(s, d=.25): return s.op('SUBTRACT', 1., s.nodo('ShaderNodeAmbientOcclusion', {'Distance': d}, samples=8).outputs[1])
    def fin(s, color, rug, met=0., h=None, fuerza=1., dist=.01, mugre=.6, sucio=(.085, .072, .055)):
        k = s.por(s.paso(.18, .75, s.mas(s.rincon(), s.por(s.ruido(3.), .35))), mugre); color = s.mez(k, color, sucio); s.pon(s.b.inputs['Base Color'], color); s.pon(s.b.inputs['Roughness'], rug); s.pon(s.b.inputs['Metallic'], met)
        if h is not None: s.l.new(s.nodo('ShaderNodeBump', {'Height': h, 'Strength': fuerza, 'Distance': dist}).outputs[0], s.b.inputs['Normal'])
        return s.m
# ---------------------------------------------------------------- materiales
def madera(nom, eje='y', claro=(.30, .205, .125), oscuro=(.085, .052, .030), gris=.35, mugre=.7, limo=0., capa=None):
    """Tablas con veta a lo largo del eje; gris = cuánto la decoloró el sol; limo = algas (para lo hundido)."""
    s = Nd(nom); e = {'x': (1.1, 26, 26), 'y': (26, 1.1, 26), 'z': (26, 26, 1.1)}[eje]; g = s.ruido(1., 8, s.coord(e, 37.), .62, .5); g2 = s.ruido(1., 3, s.coord(tuple(v*.28 for v in e), 11.)); c = s.mez(s.paso(.32, .70, g), oscuro, claro); c = s.mez(s.por(s.paso(.25, .75, s.mas(s.por(s.rnd, .6), s.por(g2, .4))), gris+.35), c, s.mez(g, (.17, .155, .14), (.42, .40, .36))); c = s.mult(c, s.gris(s.mas(.62, s.por(s.rnd, .62)))); gr = s.paso(.60, .52, s.ruido(1., 2, s.coord(tuple(v*1.6 for v in e), 5.), .5)); h = s.mas(s.por(g, .7), s.por(gr, .3))
    if capa: c = capa(s, c)
    if limo: k = s.por(s.paso(.42, .62, s.mas(s.ruido(2.2, 7), s.por(s.nz, .16))), limo); c = s.mez(k, c, s.mez(s.ruido(9.), (.045, .052, .022), (.15, .145, .062))); h = s.mas(h, s.por(k, .5))
    return s.fin(c, s.mas(.62, s.por(g, .25)), 0., h, .55, .012, mugre)
def _desgaste(s, cuanto, filo=.5, f=5.): return s.paso(-.02, .02, s.op('SUBTRACT', s.mas(cuanto*.62+.16, s.por(s.filo(.022), filo*.45)), s.ruido(f, 9, None, .68)))
def pintada(nom, color, eje='y', gasto=.35, mugre=.6, limo=0., rug=.5): # madera con pintura descascarada
    def capa(s, c): d = _desgaste(s, gasto); t = s.mult(color if not isinstance(color, tuple) else s.mez(0., color, color), s.gris(s.mas(.74, s.por(s.mas(s.ruido(2.), s.por(s.rnd, .5)), .36)))); s.des = d; return s.mez(d, t, c)
    return madera(nom, eje, mugre=mugre, limo=limo, capa=capa)
def metal(nom, color=None, gasto=.3, oxido=.6, rug=.42, mugre=.55, limo=0., brillo=0., franjas=None, f=4.):
    """Lámina pintada con óxido que asoma en los cantos y escurre hacia abajo. color None = metal desnudo oxidado."""
    s = Nd(nom); ox = s.mult(s.foto('rusty_metal_02', .55), (.62, .42, .34)); ox = s.mez(s.ruido(13., 8), s.mult(ox, (.45, .32, .28)), ox); ox = s.mez(s.paso(.35, .65, s.lum(ox)), ox, s.mez(s.ruido(6.), (.115, .040, .016), (.26, .105, .035)))
    if color is None: c = s.mez(s.paso(.55-.5*oxido, .75-.5*oxido, s.ruido(f, 9, None, .66)), (.36, .36, .35), ox); d = s.paso(.55-.5*oxido, .75-.5*oxido, s.ruido(f, 9, None, .66)); met = s.op('SUBTRACT', 1., d)
    else:
        base = franjas(s) if franjas else s.mez(0., color, color); base = s.mult(base, s.gris(s.mas(.80, s.por(s.ruido(1.6, 5), .36)))); d = _desgaste(s, gasto*.8, .55, f); esc = s.por(s.paso(.56, .74, s.ruido(1., 6, s.coord((5.5, 5.5, .55)), .6)), oxido*.75); c = s.mez(esc, base, s.mult(base, (.72, .42, .22))); c = s.mez(d, c, ox); met = s.por(d, .15)
    if limo: k = s.por(s.paso(.42, .64, s.mas(s.ruido(1.9, 7), s.por(s.nz, .18))), limo); c = s.mez(k, c, s.mez(s.ruido(9.), (.040, .048, .022), (.16, .15, .075)))
    h = s.mas(s.por(d, -.5), s.por(s.ruido(30., 4), .12)); return s.fin(c, s.mas(rug, s.por(d, .38)), s.por(met, 1.-brillo*0), h, .5, .008, mugre)
def piedra(nom, foto='castle_wall_slates', f=.35, tinte=(1, 1, 1), limo=.3, mugre=.6, rel=1., musgo=(.075, .085, .030), foto2=None, talla=None, sal=.30):
    """talla(s) -> altura 0..1 de un relieve labrado; se oscurece por dentro."""
    s = Nd(nom); c = s.foto(foto, f); c = s.mez(s.paso(.42, .62, s.ruido(.9, 5)), c, s.foto(foto2, f*.8)) if foto2 else c; h = s.lum(c); c = s.mult(c, tinte); c = s.mult(c, s.gris(s.mas(.72, s.por(s.ruido(1.3, 6), .56)))); k = s.por(s.paso(.45, .65, s.mas(s.ruido(1.6, 8, None, .62), s.por(s.nz, .15))), limo); c = s.mez(k, c, s.mez(s.ruido(7.), musgo, tuple(v*2.1 for v in musgo))); sa = s.paso(.62, .74, s.ruido(4.2, 8, None, .7)); c = s.mez(s.por(sa, sal), c, (.62, .60, .54)); hh = s.mas(s.por(h, .55 if talla else 1.), s.por(s.ruido(9., 8), .35))
    if talla: t = talla(s); c = s.mult(c, s.gris(s.mas(.42, s.por(t, .58)))); hh = s.mas(hh, s.por(t, 1.5))
    return s.fin(c, .86, 0., hh, .8*rel, .035, mugre)
def cantera(nom, limo=.3, talla=None, claro=(.60, .56, .46), oscuro=(.25, .22, .165), mugre=.65, sal=.25): # caliza pareja para lo labrado
    s = Nd(nom); l = s.lum(s.foto('cliff_side', .28)); c = s.mez(s.paso(.12, .60, l), oscuro, claro); c = s.mult(c, s.gris(s.mas(.74, s.por(s.ruido(1.1, 7), .52)))); po = s.paso(.60, .68, s.ruido(17., 5)); esc = s.paso(.52, .74, s.ruido(1., 6, s.coord((4, 4, .5)), .6)); c = s.mult(c, (.62, .56, .46), s.por(esc, .8)); k = s.por(s.paso(.47, .66, s.mas(s.ruido(1.7, 8, None, .62), s.por(s.nz, .17))), limo); c = s.mez(k, c, s.mez(s.ruido(7.), (.070, .080, .030), (.18, .185, .075))); c = s.mez(s.por(s.paso(.62, .72, s.ruido(4.6, 8, None, .7)), sal), c, (.66, .63, .56)); h = s.mas(s.por(l, .5), s.mas(s.por(po, -.35), s.por(s.ruido(9., 7), .3)))
    if talla: t = talla(s); c = s.mult(c, s.gris(s.mas(.44, s.por(t, .56)))); h = s.mas(h, s.por(t, 1.6))
    return s.fin(c, .86, 0., h, .75, .03, mugre)
def bronce(nom, viejo=.6, limo=.3): # bronce con pátina verde que escurre
    s = Nd(nom); p = s.paso(.62-.5*viejo, .80-.4*viejo, s.mas(s.por(s.ruido(3.2, 9, None, .65), .75), s.por(s.ruido(1., 5, s.coord((5, 5, .6))), .25))); m = s.mez(s.ruido(5.), (.21, .115, .045), (.42, .26, .10)); c = s.mez(p, m, s.mez(s.ruido(8., 7), (.055, .17, .135), (.22, .40, .32))); k = s.por(s.paso(.48, .66, s.mas(s.ruido(1.9, 7), s.por(s.nz, .18))), limo); c = s.mez(k, c, (.10, .10, .045)); return s.fin(c, s.mas(.34, s.por(p, .45)), s.por(s.op('SUBTRACT', 1., p), .9), s.mas(s.por(p, .5), s.por(s.ruido(20., 5), .3)), .5, .01, .55)
def onda(s, z0, z1, r=1., n=16, ang=None): # greca de olas alrededor del eje z, entre z0 y z1
    a = s.op('ARCTAN2', s.y, s.x); v = s.op('DIVIDE', s.op('SUBTRACT', s.z, z0), z1-z0); t = s.op('FRACT', s.por(a, n/(2*math.pi))); cx, cy = s.op('SUBTRACT', t, .5), s.op('SUBTRACT', v, .5); d = s.op('SQRT', s.mas(s.por(cx, cx), s.por(cy, cy))); th = s.op('ARCTAN2', cy, cx); esp = s.op('SINE', s.mas(s.por(d, 34.), th)); g = s.por(s.paso(-.35, .35, esp), s.paso(.50, .44, d)); marco = s.op('MAXIMUM', s.paso(.86, .92, v), s.paso(.14, .08, v)); dentro = s.por(s.paso(-.02, .0, v), s.paso(1.02, 1., v)); return s.op('MAXIMUM', s.op('MAXIMUM', g, marco), s.op('SUBTRACT', 1., dentro))
def liso(nom, color, rug=.5, met=0., mugre=.4, var=.25, rel=.1): s = Nd(nom); return s.fin(s.mult(s.mez(0., color, color), s.gris(s.mas(1.-var*.5, s.por(s.op('SUBTRACT', s.ruido(5., 6), .0), var)))), s.mas(rug-.05, s.por(s.ruido(9.), .1)), met, s.ruido(40., 5), rel, .004, mugre)
def cuerda(nom, color=(.42, .34, .22)): s = Nd(nom); w = s.nodo('ShaderNodeTexWave', {'Vector': s.co, 'Scale': 26., 'Distortion': .6}, bands_direction='DIAGONAL').outputs[0]; w = s.nodo('ShaderNodeRGBToBW', {0: w}).outputs[0]; return s.fin(s.mult(s.mez(0., color, color), s.gris(s.mas(.55, s.por(w, .6)))), .9, 0., w, .7, .008, .5)
def vidrio(nom, color=(.018, .030, .036)): s = Nd(nom); return s.fin(s.mez(s.paso(.45, .8, s.ruido(2.4, 6)), color, tuple(v*2.6+.02 for v in color)), .10, 0., None, mugre=.35)
def lamina_acanalada(nom, color, gasto=.4, oxido=.8, eje='x', paso_=.11): # techo de lámina
    s = Nd(nom); w = s.op('SINE', s.por({'x': s.x, 'y': s.y}[eje], 2*math.pi/paso_)); w = s.mas(.5, s.por(w, .5)); ox = s.mez(s.ruido(9., 8), (.085, .030, .014), (.30, .12, .040)); d = s.paso(-.03, .03, s.op('SUBTRACT', gasto*.6+.2, s.ruido(3., 9, s.coord((1.6, .6, 1.) if eje == 'x' else (.6, 1.6, 1.)), .7))); c = s.mez(d, s.mult(s.mez(0., color, color), s.gris(s.mas(.7, s.por(s.ruido(2.), .5)))), ox); c = s.mult(c, s.gris(s.mas(.72, s.por(w, .36)))); return s.fin(c, s.mas(.42, s.por(d, .4)), 0., w, 1., .035, .5)
def paja(nom): s = Nd(nom); an = s.op('ARCTAN2', s.y, s.x); g = s.ruido(1., 6, s.nodo('ShaderNodeCombineXYZ', {0: s.por(an, 46.), 1: s.por(s.z, 2.2), 2: 0.}).outputs[0], .62, .5); return s.fin(s.mez(g, (.16, .115, .055), (.52, .42, .24)), .95, 0., g, 1., .03, .8)
# ---------------------------------------------------------------- piezas
class Obra:
    def __init__(s, nom): s.nom = nom; s.p = []
    def _o(s, mat, V, F, bis=0., suave=False, seg=2):
        me = bpy.data.meshes.new('p'); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F]); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); me.materials.append(mat); o = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(o)
        if suave: me.shade_smooth()
        s.p.append((o, bis, seg)); return o
    def caja(s, mat, c, m, g=(0, 0, 0), bis=.008):
        R = np.array(Euler([math.radians(a) for a in g], 'XYZ').to_matrix()); h = np.array(m)/2; V = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])*h@R.T+np.array(c); return s._o(mat, V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], min(bis, min(m)*.3))
    def tabla(s, mat, a, b, an, gr, arriba=(0, 0, 1), bis=.006): # tabla de a hacia b
        a, b = np.array(a, float), np.array(b, float); d = b-a; L = np.linalg.norm(d); d /= L; u = np.array(arriba, float); u -= d*(u@d); u /= np.linalg.norm(u); w = np.cross(u, d); V = [a+d*L*i+w*an*.5*j+u*gr*.5*k for i in (0, 1) for j in (-1, 1) for k in (-1, 1)]; return s._o(mat, V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], min(bis, gr*.3))
    def tubo(s, mat, pts, r, seg=7, n=None, cerrado=False, tapas=True):
        P = np.array(pts, float)
        if n: P = _curva(P, n)
        k = len(P); r = np.broadcast_to(np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r)), (k,)); T = (np.roll(P, -1, 0)-np.roll(P, 1, 0)) if cerrado else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]+1e-9; u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0)); V = []
        for i in range(k): u = u-T[i]*(u@T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u); V += [P[i]+r[i]*(math.cos(a)*u+math.sin(a)*w) for a in np.linspace(0, 2*math.pi, seg, endpoint=False)]
        F = [(i*seg+j, i*seg+(j+1) % seg, ((i+1) % k)*seg+(j+1) % seg, ((i+1) % k)*seg+j) for i in range(k if cerrado else k-1) for j in range(seg)]
        if tapas and not cerrado: F += [tuple(range(seg))[::-1], tuple(range((k-1)*seg, k*seg))]
        return s._o(mat, V, F, 0., True)
    def cil(s, mat, a, b, r, r2=None, seg=12, bis=.0): return s._cono(mat, [(np.array(a, float), r), (np.array(b, float), r if r2 is None else r2)], seg, bis)
    def _cono(s, mat, an, seg, bis):
        d = an[-1][0]-an[0][0]; d = d/np.linalg.norm(d); u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); V = [c+r*(math.cos(a)*u+math.sin(a)*w) for c, r in an for a in np.linspace(0, 2*math.pi, seg, endpoint=False)]; k = len(an); return s._o(mat, V, [(i*seg+j, i*seg+(j+1) % seg, (i+1)*seg+(j+1) % seg, (i+1)*seg+j) for i in range(k-1) for j in range(seg)]+[tuple(range(seg))[::-1], tuple(range((k-1)*seg, k*seg))], bis, True)
    def torno(s, mat, perfil, c=(0, 0, 0), seg=20, eje=(0, 0, 1), bis=0.): e = Vector(eje).normalized(); return s._cono(mat, [(np.array(c, float)+np.array(e)*z, max(r, .0005)) for r, z in perfil], seg, bis)
    def malla(s, mat, S, cierra=False, tapas=False, gr=0., bis=0., suave=True): # rejilla de secciones S[i][j]; gr = grosor hacia adentro
        S = np.array(S, float); n, m, _ = S.shape; V = S.reshape(-1, 3); q = lambda i, j: i*m+j % m; F = [(q(i, j), q(i, j+1), q(i+1, j+1), q(i+1, j)) for i in range(n-1) for j in range(m if cierra else m-1)]
        if tapas: F += [tuple(range(m))[::-1], tuple(range((n-1)*m, n*m))]
        o = s._o(mat, V, F, bis, suave)
        if gr: activar(o); d = o.modifiers.new('g', 'SOLIDIFY'); d.thickness = gr; d.offset = -1; bpy.ops.object.modifier_apply(modifier='g')
        return o
    def texto(s, mat, txt, c, alto, g=(90, 0, 0), gr=.012):
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.size = alto; cu.extrude = gr/2; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2; o = bpy.data.objects.new('p', cu); bpy.context.collection.objects.link(o); o.location = c; o.rotation_euler = [math.radians(a) for a in g]; activar(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); o.data.materials.clear(); o.data.materials.append(mat); s.p.append((o, 0., 1)); return o
    def bola(s, mat, c, r, seg=16): r = np.broadcast_to(np.array(r, float), (3,)); n = seg//2+1; return s.malla(mat, [[(c[0]+r[0]*math.sin(b)*math.cos(a), c[1]+r[1]*math.sin(b)*math.sin(a), c[2]+r[2]*math.cos(b)) for a in np.linspace(0, 2*math.pi, seg, endpoint=False)] for b in np.linspace(.001, math.pi-.001, n)], True)
    def ph(s, nom, M=None, solo=None, quita=None, mat=None): # modelo de Poly Haven dentro de la obra; quita(P) borra puntos
        antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{PH}/{nom}/{nom}.gltf'); r = []
        for o in [o for o in bpy.data.objects if o not in antes]:
            if o.type != 'MESH' or (solo and not any(k in o.name for k in solo)): bpy.data.objects.remove(o); continue
            o.parent = None; activar(o); o.shape_key_clear() if o.data.shape_keys else None; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            if quita: P = np.array([v.co for v in o.data.vertices]); k = quita(P); b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v in b.verts if k[v.index]], context='VERTS'); b.to_mesh(o.data); b.free()
            if M is not None: o.data.transform(M)
            if mat: o.data.materials.clear(); o.data.materials.append(mat)
            s.p.append((o, 0., 1)); r.append(o)
        return r
    def mueve(s, desde, M): [o.data.transform(M) for o, _, _ in s.p[desde:]]
    def fin(s, tris, tex=2048, jaula=.02, ao=.55, angulo=58, margen=.0025, dist=1.2, vistas=((35, 14), (90, 6), (180, 14)), erosion=None, tam=520):
        """Une todo, hornea y exporta."""
        for o in bpy.data.objects: o.select_set(False)
        baj = []
        for o, bis, seg in s.p:
            c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c); baj.append(c)
            if bis: d = o.modifiers.new('b', 'BEVEL'); d.width = bis; d.segments = seg; d.limit_method = 'ANGLE'; d.angle_limit = math.radians(38); d.harden_normals = False
        activar(*[o for o, _, _ in s.p]); bpy.ops.object.convert(target='MESH'); bpy.ops.object.join(); h = bpy.context.view_layer.objects.active; h.name = s.nom+'_alto'; h.data.shade_smooth(); h.data.set_sharp_from_angle(angle=math.radians(42))
        if erosion: # golpes y desgaste de verdad en los cantos: (fuerza, tamaño, subdivisiones)
            for o in baj: bpy.data.objects.remove(o)
            m = h.modifiers.new('s', 'SUBSURF'); m.subdivision_type = 'SIMPLE'; m.levels = erosion[2]; h.data.validate(); w = h.modifiers.new('w', 'WELD'); w.merge_threshold = .0005
            for k, (f, e) in enumerate(((erosion[0], erosion[1]), (erosion[0]*.35, erosion[1]*.28))): x = bpy.data.textures.new('d', 'CLOUDS'); x.noise_scale = e; x.noise_depth = 4; m = h.modifiers.new('d', 'DISPLACE'); m.texture = x; m.strength = f; m.mid_level = .5; m.texture_coords = 'GLOBAL'
            activar(h); bpy.ops.object.convert(target='MESH'); h = bpy.context.view_layer.objects.active; h.data.shade_smooth(); h.data.set_sharp_from_angle(angle=math.radians(50)); c = h.copy(); c.data = h.data.copy(); bpy.context.collection.objects.link(c); baj = [c]
        activar(*baj); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = s.nom; o.data.materials.clear()
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        t = sum(len(p.vertices)-2 for p in o.data.polygons)
        if t > tris: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = tris/t; d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
        o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(42)); desplegar(o, angulo, margen); hornear(o, [h], tex, jaula=jaula, ao=ao, orm=tex//2, muestras=24, dist=dist); quitar(h); s.o = o
        if not os.environ.get('PRUEBA'): exportar(s.nom, o, jpg=True)
        retrato(s.nom, vistas, tam=tam, asp=.75, carpeta=os.environ.get('FOTO')); return o
def natural(nom, bolas, mat, tris=4000, tex=2048, vox=.18, amp=(.9, 1.6), quita=(), extra=None, vistas=((35, 14), (90, 6), (180, 14)), tam=520, ao=.55, jaula=None, capas=None, base=None, bloque=1.):
    """Roca de verdad: une masas, las rompe en lajas y grietas y hornea. bolas = [(centro, radios, giro z)]; quita = huecos; extra(O) agrega piezas."""
    def masa(l):
        r = []
        for q in l: bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=q[0], rotation=(0, 0, math.radians(q[2] if len(q) > 2 else 0))); o = bpy.context.object; o.scale = q[1] if hasattr(q[1], '__len__') else (q[1],)*3; r.append(o)
        activar(*r); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join() if len(r) > 1 else None; o = bpy.context.view_layer.objects.active; m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = vox*1.6; bpy.ops.object.modifier_apply(modifier='r'); return o
    h = masa(bolas)
    if quita: q = masa(quita); activar(h); m = h.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = q; m.solver = 'EXACT'; bpy.ops.object.modifier_apply(modifier='b'); quitar(q)
    activar(h); m = h.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = vox; bpy.ops.object.modifier_apply(modifier='r'); P = np.empty(len(h.data.vertices)*3, np.float32); h.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3); N = np.empty(len(P)*3, np.float32); h.data.vertices.foreach_get('normal', N); N = N.reshape(-1, 3); a, e = amp; w = P+a*.8*np.stack([fbm(P+k, .55/e, 3)-.5 for k in (0, 7, 19)], 1); d_ = np.zeros(len(P), np.float32)
    for f, k, q in ((.62/e, 1., .62), (1.5/e, .42, .5), (3.6/e, .16, .5)): # bloques fracturados: cada celda sale o se mete, con grieta en la junta
        d1, d2, i = celdas(w*np.array([1, 1, q], np.float32), f, .9); r = np.modf(np.abs(np.sin(np.asarray(i, np.float64)*12.9898+f*7)*43758.55))[0].astype(np.float32); d_ += bloque*k*((r-.5)*.95-.55*np.exp(-((d2-d1)/.10)**2))
    g = fbm(w, .5/e, 5)-.5; z = (w[:, 2]+.12*w[:, 0]+(fbm(P, .30/e, 3)-.5)*e*1.5)*(1.35/e if capas is None else capas); fr = z-np.floor(z); es = np.where(fr < .82, .5, .5-(fr-.82)/.18*1.5)*(.6+.8*np.modf(np.abs(np.sin(np.floor(z)*78.2)*437.5))[0]); pared = np.clip(1.15-np.abs(N[:, 2]), 0, 1); P2 = P+N*((d_*.95+g*2.0+(es-.2)*.34*pared*np.clip((fbm(P+31, .42/e, 3)-.36)*4, .05, 1))*a)[:, None]; h.data.vertices.foreach_set('co', P2.astype(np.float32).ravel()); h.data.update()
    if base is not None: b = bmesh.new(); b.from_mesh(h.data); bmesh.ops.bisect_plane(b, geom=b.verts[:]+b.edges[:]+b.faces[:], plane_co=(0, 0, base), plane_no=(0, 0, -1), clear_outer=True); b.to_mesh(h.data); b.free()
    h.data.materials.clear(); h.data.materials.append(mat); h.data.shade_smooth(); O = Obra(nom); O.p.append((h, 0., 1)); extra(O) if extra else None; O.fin(tris, tex, jaula=jaula or max(.06, a*.16), ao=ao, vistas=vistas, tam=tam, dist=max(1.2, e*1.6), angulo=66); return O.o
def correr(tabla):
    for e in sys.argv[sys.argv.index('--')+1:]: limpiar(); t = time.time(); tabla[e](); print(f'>> {e} listo en {time.time()-t:.0f} s', flush=True)
