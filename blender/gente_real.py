"""Personas realistas: cuerpo de MPFB/MakeHuman (CC0) + traje, equipo y ropa propios.
Necesita la extensión MPFB y su paquete de recursos (ver blender/RECURSOS.md).
Uso: blender -b -P blender/gente_real.py -- buzo_hombre buzo_mujer ines bruno lia barrales"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from realista import *
import addon_utils
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
RGB = lambda r, g, b: np.array([r, g, b], np.float32)
def mz(a, b, t): return a+(b-a)*np.clip(t, 0, 1)[:, None]
HUESOS = {'pelvis': 'pelvis', 'spine_01': 'espalda1', 'spine_02': 'espalda2', 'spine_03': 'pecho', 'neck_01': 'cuello', 'head': 'cabeza', **{f'{a}_{l}': f'{b}.{l.upper()}' for l in 'lr' for a, b in (('clavicle', 'clavicula'), ('upperarm', 'hombro'), ('lowerarm', 'antebrazo'), ('hand', 'mano'), ('thigh', 'muslo'), ('calf', 'pantorrilla'), ('foot', 'pie'), ('ball', 'punta'))}}
PULGAR = {}
def humano(nom, ph, piel, cejas='eyebrow001', pelo=None, ropa=(), ojos='brown', curva=38, targets=()):
    addon_utils.enable('bl_ext.user_default.mpfb'); from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
    i = H._create_default_human_info_dict(); i['name'] = nom; i['phenotype'].update(ph); i['rig'] = 'game_engine'; i['eyes'] = 'high-poly.mhclo'; i['eyebrows'] = cejas+'.mhclo'; i['eyelashes'] = 'eyelashes01.mhclo'; i['hair'] = pelo+'.mhclo' if pelo else ''; i['skin_mhmat'] = piel+'.mhmat'; i['skin_material_type'] = 'MAKESKIN'; i['clothes'] = [r+'.mhclo' for r in ropa]; i['targets'] = list(targets)
    s = H.get_default_deserialization_settings(); b = H.deserialize_from_dict(i, s); ar = b.parent; bpy.context.view_layer.update()
    # dedos a medio cerrar
    pb = ar.pose.bones; rest = {x.name: (np.array(x.bone.head_local), np.array(x.bone.tail_local)) for x in pb}
    for l in 'lr':
        ac = Vector(rest[f'index_01_{l}'][0]-rest[f'pinky_01_{l}'][0]).normalized(); d = Vector(rest[f'middle_01_{l}'][0]-rest[f'hand_{l}'][0]).normalized(); PULGAR[l.upper()] = ac.copy(); pal = ac.cross(d); pal = pal if pal.dot(Vector((-1 if l == 'l' else 1, 0, -.6))) > 0 else -pal; eje = d.cross(pal)
        for f, k in (('index', .8), ('middle', 1.), ('ring', 1.08), ('pinky', 1.15), ('thumb', .35)):
            for j, w in ((1, .75), (2, 1.1), (3, .8)): p = pb[f'{f}_0{j}_{l}']; M = p.bone.matrix_local.to_3x3(); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (M.inverted()@Matrix.Rotation(math.radians(curva*k*w), 3, eje)@M).to_quaternion()
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); piezas = {}
    for o in [x for x in bpy.data.objects if x.type == 'MESH' and x.parent == ar or x == b]:
        for m in o.modifiers:
            if m.type == 'SUBSURF': m.levels = 1
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); k = 'cuerpo' if o == b else o.name.split('.', 1)[1]; n = bpy.data.objects.new(k, me); n.matrix_world = o.matrix_world; bpy.context.collection.objects.link(n)
        for g in o.vertex_groups: n.vertex_groups.new(name=g.name)
        me.shade_smooth(); piezas[k] = n
    # pesos del cuerpo por hueso (los dedos se suman a la mano)
    c = piezas['cuerpo']; V = _v(c); nh = [x.name for x in ar.data.bones]; gi = {g.index: g.name for g in c.vertex_groups}; W = {h: np.zeros(len(V), np.float32) for h in HUESOS.values()}
    for v in c.data.vertices:
        for g in v.groups:
            nm = gi.get(g.group)
            if nm in nh: h = HUESOS.get(nm) or (('mano.'+nm[-1].upper()) if nm[-2:] in ('_l', '_r') else 'pelvis'); W[h][v.index] += g.weight
    J = {HUESOS[k]: v for k, v in rest.items() if k in HUESOS}
    for o in [x for x in bpy.data.objects if x.parent == ar]+[ar]: bpy.data.objects.remove(o)
    return piezas, V, W, J
def _v(o): v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def esqueleto2(J, extra=()):
    """Esqueleto común de todas las personas: mismos nombres, así las animaciones sirven para todos."""
    ar = bpy.data.armatures.new('Esqueleto'); a = bpy.data.objects.new('Esqueleto', ar); bpy.context.collection.objects.link(a); activar(a); bpy.ops.object.mode_set(mode='EDIT'); padre = {'espalda1': 'pelvis', 'espalda2': 'espalda1', 'pecho': 'espalda2', 'cuello': 'pecho', 'cabeza': 'cuello', **{f'{x}.{l}': y+('' if y == 'pecho' or y == 'pelvis' else '.'+l) for l in 'LR' for x, y in (('clavicula', 'pecho'), ('hombro', 'clavicula'), ('antebrazo', 'hombro'), ('mano', 'antebrazo'), ('muslo', 'pelvis'), ('pantorrilla', 'muslo'), ('pie', 'pantorrilla'), ('punta', 'pie'))}}
    for h, (c, t) in list(J.items())+[(h, (c, t)) for h, c, t, _ in extra]:
        b = ar.edit_bones.new(h); b.head, b.tail = c, t
        if (b.tail-b.head).length < .01: b.tail = b.head+Vector((0, 0, .05))
        b.roll = 0
        if h.startswith('mano.'): b.align_roll(PULGAR[h[-1]])
    for h, p in {**padre, **{e[0]: e[3] for e in extra}}.items():
        if h in ar.edit_bones: ar.edit_bones[h].parent = ar.edit_bones.get(p)
    bpy.ops.object.mode_set(mode='OBJECT'); return a
def cercanos(V, W, P, k=3):
    kd = KDTree(len(V)); [kd.insert(v, i) for i, v in enumerate(V)]; kd.balance(); I = np.array([[x[1] for x in kd.find_n(p, k)] for p in P]); return {h: w[I].mean(1) for h, w in W.items()}
def eje(P, a, b): # posición a lo largo de un hueso (0..1) y distancia a él
    a, b = np.array(a, np.float32), np.array(b, np.float32); v = b-a; t = ((P-a)@v)/(v@v); return t, np.linalg.norm(P-a-t[:, None]*v, axis=1)
def suaviza(o, w, n):
    """Alisa la malla con intensidad por punto (borra detalles del cuerpo bajo el traje)."""
    E = np.empty(len(o.data.edges)*2, np.int64); o.data.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); V = _v(o).astype(np.float64); g = np.bincount(E.ravel(), minlength=len(V)).astype(float); w = w[:, None]
    for _ in range(n): S = np.stack([np.bincount(E[:, 0], V[E[:, 1], i], len(V))+np.bincount(E[:, 1], V[E[:, 0], i], len(V)) for i in range(3)], 1); V += w*(S/g[:, None]-V)
    o.data.vertices.foreach_set('co', V.astype(np.float32).ravel()); o.data.update()
def material_puntos(o, c, ru, me):
    n = len(o.data.vertices); u = lambda x: np.broadcast_to(np.asarray(x, np.float32), (n,)); [o.data.color_attributes.remove(a) for a in list(o.data.color_attributes)]
    for nm, d in (('Col', np.concatenate([np.clip(c, 0, 1), np.ones((n, 1))], 1)), ('Orm', np.stack([np.ones(n), np.clip(u(ru), .03, 1), np.clip(u(me), 0, 1), np.ones(n)], 1))): a = o.data.color_attributes.new(nm, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', d.astype(np.float32).ravel())
    m, nd, l = _nodos(o.name+'_alto'); nd.clear(); b = nd.new('ShaderNodeBsdfPrincipled'); s = nd.new('ShaderNodeOutputMaterial'); l.new(b.outputs[0], s.inputs[0]); a = nd.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; l.new(a.outputs[0], b.inputs['Base Color']); a = nd.new('ShaderNodeVertexColor'); a.layer_name = 'Orm'; sp = nd.new('ShaderNodeSeparateColor'); l.new(a.outputs[0], sp.inputs[0]); l.new(sp.outputs[1], b.inputs['Roughness']); l.new(sp.outputs[2], b.inputs['Metallic']); o.data.materials.clear(); o.data.materials.append(m)
def recorta(o, f): # deja solo las caras cuyos puntos cumplen f(P)
    import bmesh; k = f(_v(o)); b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v in b.verts if not k[v.index]], context='VERTS'); b.to_mesh(o.data); b.free()
def ojos_solidos(o): # el ojo de MakeHuman trae una córnea transparente: se quita para hornear el iris
    import bmesh; im = [n.image for m in o.data.materials if m for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image][0]; w, h = im.size; A = np.array(im.pixels[:], np.float32).reshape(h, w, -1)[..., 3]; b = bmesh.new(); b.from_mesh(o.data); uv = b.loops.layers.uv.active; mal = []
    for f in b.faces: c = sum((l[uv].uv for l in f.loops), Vector((0, 0)))/len(f.loops); mal += [f]*int(A[int(c.y % 1*h) % h, int(c.x % 1*w) % w] < .5)
    bmesh.ops.delete(b, geom=mal, context='FACES'); b.to_mesh(o.data); b.free(); print('>> ojos', len(mal), 'caras transparentes fuera')

BUZOS = {'hombre': dict(ph=dict(gender=1., age=.52, muscle=.70, weight=.46, height=.58, proportions=.75, race=dict(asian=.25, caucasian=.45, african=.30)), piel='young_caucasian_male2', cejas='eyebrow001', cara=(.064, .088), acento=RGB(.012, .085, .26), gris=RGB(.045, .050, .055), tanque=RGB(.72, .44, .02)),
         'mujer': dict(ph=dict(gender=0., age=.50, muscle=.62, weight=.44, height=.66, proportions=.75, race=dict(asian=.25, caucasian=.45, african=.30)), piel='young_caucasian_female2', cejas='eyebrow003', cara=(.059, .082), acento=RGB(.26, .022, .055), gris=RGB(.050, .050, .055), tanque=RGB(.72, .44, .02))}
def buzo(gen):
    D = BUZOS[gen]; nom = 'buzo_'+gen; pz, V, W, J = humano(gen, D['ph'], D['piel'], D['cejas']); cu = pz['cuerpo']; cab = J['cabeza'][0]; alt = V[:, 2].max(); bv = BVHTree.FromPolygons(V.tolist(), [tuple(p.vertices) for p in cu.data.polygons]); ojos_solidos(pz['high-poly']); zoj = _v(pz['high-poly'])[:, 2].mean(); yoj = _v(pz['high-poly'])[:, 1].min(); fr = lambda x, z: (bv.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))[0] or Vector((x, yoj+.02, z)))[1]
    # ---- cara visible dentro de la capucha
    OX, OZ = D['cara']; cara_c = np.array([0, zoj-.030], np.float32); dentro = lambda P, k=1.: ((P[:, 0]/(OX*k))**2+((P[:, 2]-cara_c[1])/(OZ*k))**2 < 1) & (P[:, 1] < cab[1]-.012)
    cara = cu.copy(); cara.data = cu.data.copy(); bpy.context.collection.objects.link(cara); cara.name = 'cara'; recorta(cara, lambda P: dentro(P, 1.12))
    # ---- traje: cuerpo engrosado y alisado, con todas las capas como relieve
    t = cu.copy(); t.data = cu.data.copy(); bpy.context.collection.objects.link(t); t.name = 'traje'; t.data.materials.clear(); activar(t); t.vertex_groups.clear(); t.data.remesh_voxel_size = .0046*AFINA; t.data.use_remesh_preserve_volume = True; bpy.ops.object.voxel_remesh(); P = _v(t); wh = paso(cab[2]-.02, cab[2]+.05, P[:, 2]); zc = (J['muslo.L'][0][2]+J['pelvis'][0][2])/2; tor = (np.abs(P[:, 0]) < .2)*paso(zc-.16, zc-.06, P[:, 2]); suaviza(t, np.clip(.22+.6*wh+.5*tor, 0, .9), int(60/AFINA**2)); P = _v(t); N = np.empty(len(P)*3, np.float32); t.data.vertex_normals.foreach_get('vector', N); N = N.reshape(-1, 3); n = len(P); X = np.abs(P[:, 0])
    f, f2 = fbm(P, 9, 4), fbm(P, 60, 3); zp, zu = J['pelvis'][0][2], J['clavicula.L'][0][2]; tz = (P[:, 2]-zp)/(zu-zp); cy = (J['espalda2'][0][1]); phi = np.degrees(np.arctan2(X, -(P[:, 1]-cy))); PW = cercanos(V, W, P, 1); brazo = sum(PW[h] for h in PW if h[:-2] in ('hombro', 'antebrazo', 'mano')); pier = sum(PW[h] for h in PW if h[:-2] in ('muslo', 'pantorrilla', 'pie', 'punta')); cabz = PW['cabeza']+PW['cuello']; torso = 1-np.clip(brazo+cabz, 0, 1); lado = np.where(P[:, 0] > 0, 'L', 'R'); neg = RGB(.0125, .0135, .015); c = np.tile(neg, (n, 1)); ru = np.full(n, .62, np.float32); h = np.full(n, .0035, np.float32); met = np.zeros(n, np.float32); cost = np.zeros(n, np.float32)
    def panel(d, col, a=None): # d<0 adentro; costura en el borde
        nonlocal c, cost; m = 1-paso(-.0012, .0012, d); c = mz(c, np.tile(col, (n, 1)), m*(1 if a is None else a)); cost = np.maximum(cost, np.exp(-(d/.0022)**2)*(1 if a is None else a))
    for l in 'LR':
        s = (P[:, 0] > 0) == (l == 'L'); th, _ = eje(P, *[J['hombro.'+l][0], J['antebrazo.'+l][0]]); ta, _ = eje(P, J['antebrazo.'+l][0], J['mano.'+l][0]); br = (PW['hombro.'+l]+PW['antebrazo.'+l]+PW['mano.'+l] > .5)
        # brazo: banda de color por fuera, del hombro al codo, y anillo en el antebrazo
        d_ = J['antebrazo.'+l][0]-J['hombro.'+l][0]; d_ = d_/np.linalg.norm(d_); fuera = np.array([1 if l == 'L' else -1, 0, .75]); fuera = fuera-d_*(fuera@d_); fuera /= np.linalg.norm(fuera); nn = N@fuera; panel(np.where(br, np.maximum(np.maximum(.06-th, th-1.02)*.28, (.45-nn)*.05), 9), D['acento']); panel(np.where(br, np.maximum(.52-ta, ta-.60)*.24, 9), D['gris'])
        gu = br*paso(.86, .88, ta); c = mz(c, np.tile(RGB(.020, .021, .023), (n, 1)), gu); h += .0022*gu+.0025*np.exp(-((ta-.885)/.02)**2)*br; ru = np.where(gu > .5, .78, ru); pun = (br*(ta > 1.05)); h += .0012*pun*np.sin(P[:, 2]*900)*0
        tm, _ = eje(P, J['muslo.'+l][0], J['pantorrilla.'+l][0]); tp, _ = eje(P, J['pantorrilla.'+l][0], J['pie.'+l][0]); pi_ = (PW['muslo.'+l]+PW['pantorrilla.'+l]+PW['pie.'+l]+PW['punta.'+l] > .5); ext = N[:, 0]*(1 if l == 'L' else -1); panel(np.where(pi_, np.maximum(np.maximum(.10-tm, tp-.70)*.4, (.62-ext)*.07), 9), D['acento']); 
        rz = np.where(pi_, np.sqrt(((X-abs(J['pantorrilla.'+l][0][0]))/.052)**2+((P[:, 2]-J['pantorrilla.'+l][0][2]-.005)/.085)**2)-1, 9); rod = (rz < 0)*(N[:, 1] < -.1); hexa, _, _ = celdas(P*np.array([1, .2, 1]), 85, .25); c = mz(c, np.tile(RGB(.030, .031, .033), (n, 1)), rod); h += rod*(.0026+.0012*paso(.25, .5, .5-hexa)); ru = np.where(rod, .80, ru)
        bo = pi_*paso(.80, .82, tp); h += .0040*bo; c = mz(c, np.tile(RGB(.016, .016, .017), (n, 1)), bo); ru = np.where(bo > .5, .72, ru)
    panel(np.where((torso > .5)&(pier < .5)&(phi > 78)&(phi < 112), np.maximum(np.abs(phi-95)-13, (tz-.92)*60)*.0032, 9), D['acento'])
    # capucha: borde de la cara
    rc = np.sqrt((P[:, 0]/OX)**2+((P[:, 2]-cara_c[1])/OZ)**2); ca = cabz*(P[:, 1] < cab[1]); h += ca*(np.where(rc < .97, -.012, 0)+.0022*np.exp(-((rc-1.05)/.05)**2))
    # chaleco compensador
    ax = np.where(torso > .35, 1, 0); esp = (phi > 97)&(tz > .10)&(tz < .90); lob = (phi > 14+10*np.clip(tz-.3, 0, 1))&(phi <= 97)&(tz > .06)&(tz < .60-.10*np.cos(np.radians(phi))); ti = (np.abs(X-.098+.02*np.clip(tz-.7, 0, .3)) < .030)&(tz >= .5); dv = np.zeros(n); chal = ((esp|lob|ti)&(ax > 0)).astype(np.float32)
    E = np.empty(len(t.data.edges)*2, np.int64); t.data.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); gr = np.bincount(E.ravel(), minlength=n); 
    def difunde(m, k):
        for _ in range(k): m = .5*m+.5*(np.bincount(E[:, 0], m[E[:, 1]], n)+np.bincount(E[:, 1], m[E[:, 0]], n))/gr
        return m
    ch = difunde(chal, int(3/AFINA)); inf = difunde(chal, int(26/AFINA**2)); m = paso(.35, .65, ch); inflado = np.clip((inf-.5)*2, 0, 1); h += m*(.010+.016*np.sqrt(inflado)); tela = RGB(.026, .028, .031); c = mz(c, np.tile(tela, (n, 1))*(1+.5*((np.sin(P[:, 2]*1500)*np.sin((P[:, 0]+P[:, 1])*1500)) > 0))[:, None], m); ru = np.where(m > .5, .80, ru); rib = np.exp(-((ch-.60)/.10)**2)*(m > .3); c = mz(c, np.tile(D['acento']*.8, (n, 1)), rib*.85); h += .0015*rib
    # bolsillos, cinchas y hebilla
    bz = lambda z0, z1, p0, p1: np.maximum(np.maximum(z0-tz, tz-z1)*(zu-zp), np.maximum(p0-phi, phi-p1)*.0028); bol = bz(.12, .34, 34, 78); mb = (1-paso(-.004, .002, bol))*m; h += .010*mb; c = mz(c, np.tile(RGB(.034, .036, .040), (n, 1)), mb*.8); cost = np.maximum(cost, np.exp(-((bol+.007)/.0016)**2)*m*.8); sol = np.exp(-((tz-.305)/.006)**2)*mb; h -= .002*sol
    cin = np.maximum(np.abs(tz-.17)-.034, (phi > 130)*9.)*(torso > .5); mc = (1-paso(-.002, .002, np.where(torso > .5, np.abs(tz-.17)-.038, 9)))*(phi < 125); h += .0045*mc; c = mz(c, np.tile(RGB(.011, .011, .012), (n, 1))*(1+.8*(np.sin(P[:, 2]*2400) > 0))[:, None], mc); cp = np.where((torso > .5)&(phi < 48), np.abs(tz-.66)-.014, 9); mp = 1-paso(-.002, .002, cp); h += .005*mp; c = mz(c, np.tile(RGB(.011, .011, .012), (n, 1)), mp)
    # neopreno: grano, costuras cosidas, arrugas en las articulaciones y sal
    arr = np.zeros(n)
    for l in 'LR':
        for a_, b_, q in (('hombro.', 'antebrazo.', 1.), ('muslo.', 'pantorrilla.', 1.)): u, _ = eje(P, J[a_+l][0], J[b_+l][0]); br = PW[a_+l]+PW[b_+l] > .5; arr += br*np.exp(-((u-q)/.20)**2)*np.sin(P@((J[b_+l][0]-J[a_+l][0])/np.linalg.norm(J[b_+l][0]-J[a_+l][0])).astype(np.float32)*330+4*f)
    h += -.0011*cost+.0016*arr*(1-m)+.0005*(f2-.5)+.0014*(f-.5)*(1-m); c = mz(c, c*.35, cost*.8); c *= (.80+.42*f)[:, None]*(.90+.2*f2)[:, None]; c = mz(c, np.tile(RGB(.16, .16, .155), (n, 1)), paso(.60, .82, fbm(P, 14, 4))*.10); ru = ru+.10*(f2-.5)
    t.data.vertices.foreach_set('co', (P+N*h[:, None]).astype(np.float32).ravel()); t.data.update(); t.data.shade_smooth(); material_puntos(t, c, ru, met); traje = t; TV = _v(t); esp_y = TV[(np.abs(TV[:, 0]) < .05)&(np.abs(TV[:, 2]-(zp+.55*(zu-zp))) < .12)][:, 1].max()
    # ---- visor
    zv = zoj+.001; K = 64; th = np.linspace(0, 2*math.pi, K, endpoint=False); sx, sz = np.sign(np.cos(th))*np.abs(np.cos(th))**.62*.071, np.sign(np.sin(th))*np.abs(np.sin(th))**.72; sz = np.where(sz > 0, sz*.034, sz*.036); nar = np.exp(-(sx/.018)**2)*(sz < 0)*.020; yf = min(fr(x*.9, zv+(z-na)*.9) for x, z, na in zip(sx, sz, nar) if abs(x) > .022 or z > 0)-.010; anillos = []; 
    for k_, (e, dy) in enumerate(((1.04, None), (1.10, .35), (1.12, .8), (1.10, 1.), (1.02, 1.08), (.93, 1.05), (.90, .9), (.90, .3), (.93, None))):
        r = [(x*e, (fr(x*e, zv+(z-na)*e)+.004) if dy is None else (fr(x*e, zv+(z-na)*e)*(1-dy)+(yf-.010+.55*abs(x)**1.5)*dy), zv+(z-na)*e) for x, z, na in zip(sx, sz, nar)]; anillos.append(r)
    MV = np.array(anillos, np.float32); a9 = len(anillos); mas = Parte('visor', MV.reshape(-1, 3), [(i*K+j, i*K+(j+1) % K, (i+1)*K+(j+1) % K, (i+1)*K+j) for i in range(a9-1) for j in range(K)]+[((a9-1)*K+j, (a9-1)*K+(j+1) % K, (j+1) % K, j) for j in range(K)], np.repeat(np.linspace(0, 1, a9), K), np.tile(th/(2*math.pi), a9)); 
    if _vol(mas) < 0: mas.F = [q[::-1] for q in mas.F]
    puente = bloque('marco', (0, yf-.010, zv+.037), (.012, .004, .0045)); ytip = min(fr(0, z) for z in np.linspace(zv-.055, zv-.02, 12)); nariz = bola('visor', (0, ytip+.010, zv-.040), (.0195, .024, .021)); T_ = np.linspace(0, 2*math.pi, 40, endpoint=False); ribete = tubo('correa', [(OX*1.0*math.cos(q), fr(OX*1.0*math.cos(q), cara_c[1]+OZ*1.0*math.sin(q))-.0015, cara_c[1]+OZ*1.0*math.sin(q)) for q in list(T_)+[T_[0]]], .0036, n=160); cz = V[(V[:, 2] > cab[2]+.03)]; correa = []
    for l in (1, -1):
        for a_ in np.linspace(78, 180, 12): an = math.radians(a_); d = Vector((l*math.sin(an), -math.cos(an), 0)); o_ = Vector((0, cab[1]+.0, zv+.012*(a_-78)/102)); p = bv.ray_cast(o_+d*.4, -d)[0]; p = p or o_+d*.09; correa.append((l, a_, tuple(p+d*.010)))
    co = [[(c_[2]) for c_ in correa if c_[0] == l] for l in (1, -1)]; co = [tubo('correa', [(l*.079, yf+.012, zv)]+q, .0125, plano=(.28, 1.), n=70) for l, q in zip((1, -1), co)]; heb = [bloque('marco', (l*.079, yf+.010, zv), (.006, .012, .011)) for l in (1, -1)]
    # ---- regulador, mangueras, tanque
    zb = zoj-.068; yb = fr(0, zb)-.030; reg = [torno('reg', [(0, -.016), (.028, -.016), (.034, -.010), (.034, .004), (.030, .011), (.012, .013), (0, .013)], (0, yb-.008, zb), (0, -1, 0)), torno('regm', [(0, 0), (.020, 0), (.022, .002), (.019, .004), (0, .004)], (0, yb-.022, zb), (0, -1, 0)), bloque('reg', (0, yb+.004, zb-.024), (.036, .014, .010)), bloque('reg', (0, yb+.022, zb), (.019, .016, .010))]
    ty = esp_y+.092+.014; tz0 = zp+.02; R = .088; H = .60; tan = torno('tanque', [(0, 0), (R*.86, 0), (R, .018), (R, H-.075), (R*.95, H-.045), (R*.72, H-.014), (R*.34, H+.004), (.024, H+.010), (0, H+.010)], (0, ty, tz0), seg=72); bota = torno('bota', [(R*.6, -.008), (R*.93, -.008), (R+.006, .004), (R+.006, .055), (R+.001, .058)], (0, ty, tz0), seg=72); val = [torno('metal', [(0, 0), (.019, 0), (.019, .028), (.014, .034), (.014, .062), (0, .062)], (0, ty, tz0+H+.008)), torno('metal', [(0, -.045), (.009, -.045), (.009, .045), (0, .045)], (0, ty, tz0+H+.050), (1, 0, 0)), torno('goma', [(0, 0), (.019, 0), (.021, .006), (.021, .018), (.017, .024), (0, .024)], (.045, ty, tz0+H+.050), (1, 0, 0)), torno('metal', [(0, -.026), (.017, -.026), (.021, -.020), (.021, .020), (.017, .028), (0, .028)], (0, ty-.040, tz0+H+.052), (0, 1, 0)), aro('metal', (0, ty-.012, tz0+H+.052), .024, .005, (1, 0, 0))]
    bandas = [torno('cincha', [(R+.001, -.022), (R+.005, -.020), (R+.005, .020), (R+.001, .022)], (0, ty, tz0+z), seg=72) for z in (.17, .37)]+[bloque('placa', (0, ty-R-.004, tz0+.27), (.075, .012, .17))]
    hb = J['clavicula.L'][0]; zs = zu+.075; ini = np.array([0, ty-.045, tz0+H+.050]); hr = J['hombro.R'][0]; hl = J['hombro.L'][0]; mang = [tubo('manguera', [ini+[-.02, 0, 0], ini+[-.085, -.03, .035], (hr[0]*.78, hr[1]-.02, zs+.050), (hr[0]*.72, hr[1]-.14, zs+.005), (-.095, yb+.02, zb-.030), (-.034, yb-.006, zb-.004)], .0062, n=120), tubo('manguera', [ini+[.02, 0, 0], ini+[.08, -.02, .02], (hl[0]*.62, hl[1]+.02, zs+.030), (hl[0]*.62, hl[1]-.115, zs-.055), (hl[0]*.55, hl[1]-.150, zs-.20)], .0095, n=120), tubo('octopus', [ini+[-.02, 0, -.014], (-.13, ty-.05, zu-.03), (-.185, cy+.02, zp+.32), (-.160, cy-.12, zp+.20)], .0062, n=120), tubo('manguera', [ini+[.02, 0, -.014], (.13, ty-.05, zu-.03), (.185, cy+.03, zp+.28), (.175, cy-.06, zp+.10), (.165, cy-.105, zp+.03)], .0055, n=120)]
    xoc = [torno('octo', [(0, -.012), (.026, -.012), (.030, -.006), (.030, .006), (.022, .012), (0, .012)], (-.150, cy-.150, zp+.195), (-.3, -1, 0)), bloque('consola', (.163, cy-.122, zp-.015), (.024, .012, .045), (10, 0, 8)), torno('esfera', [(0, 0), (.018, 0), (.018, .003), (0, .003)], (.163, cy-.134, zp+.003), (0, -1, .15)), bloque('inflador', (hl[0]*.55, hl[1]-.156, zs-.235), (.013, .012, .042)), torno('boton', [(0, 0), (.007, 0), (.007, .004), (0, .004)], (hl[0]*.55, hl[1]-.170, zs-.225), (0, -1, 0))]
    hz = [bloque('hebilla', (0, fy, zp+q*(zu-zp)), m_) for q, m_, fy in [(.17, (.034, .007, .021), TV[(np.abs(TV[:, 0]) < .02)&(np.abs(TV[:, 2]-(zp+.17*(zu-zp))) < .02)][:, 1].min()-.001), (.66, (.022, .006, .013), TV[(np.abs(TV[:, 0]) < .02)&(np.abs(TV[:, 2]-(zp+.66*(zu-zp))) < .02)][:, 1].min()-.001)]]
    mu = J['mano.L'][0]; an = J['antebrazo.L'][0]; dd = (mu-an)/np.linalg.norm(mu-an); pc = an+(mu-an)*.80; sa = np.cross(dd, [0, 1, 0]); sa /= np.linalg.norm(sa); sa = sa if sa[2] > 0 else -sa; comp = [torno('pantalla', [(0, 0), (.021, 0), (.021, .002), (0, .002)], pc+sa*.0455, sa), torno('reloj', [(0, -.010), (.026, -.010), (.027, .0), (.025, .008), (.021, .010), (0, .009)], pc+sa*.036, sa)]
    ca_, ru_ = {}, {}; MATS = {'visor': (RGB(.010, .010, .011), .34, 0), 'marco': (D['acento']*.9, .28, 0), 'correa': (RGB(.012, .012, .013), .55, 0), 'reg': (RGB(.014, .014, .015), .36, 0), 'regm': (RGB(.55, .56, .57), .26, 1), 'tanque': (D['tanque'], .30, 0), 'bota': (RGB(.012, .012, .013), .75, 0), 'metal': (RGB(.60, .60, .60), .24, 1), 'goma': (RGB(.02, .02, .021), .7, 0), 'cincha': (RGB(.013, .013, .014), .8, 0), 'placa': (RGB(.020, .020, .022), .6, 0), 'manguera': (RGB(.013, .013, .014), .46, 0), 'octopus': (RGB(.62, .50, .02), .45, 0), 'octo': (RGB(.62, .50, .02), .40, 0), 'consola': (RGB(.014, .014, .015), .5, 0), 'esfera': (RGB(.55, .56, .53), .12, 0), 'inflador': (RGB(.018, .018, .02), .45, 0), 'boton': (RGB(.40, .03, .02), .4, 0), 'hebilla': (RGB(.022, .022, .024), .35, 0), 'pantalla': (RGB(.05, .11, .10), .08, 0), 'reloj': (RGB(.016, .016, .017), .4, 0)}
    def pinta(q):
        n = len(q.P); c = np.zeros((n, 3), np.float32); r = np.zeros(n, np.float32); m = np.zeros(n, np.float32); g = fbm(q.P, 26, 4); g2 = fbm(q.P, 120, 2); h = np.zeros(n, np.float32)
        for k in q.ids: e = q.es(k); c[e], r[e], m[e] = MATS[k]
        ta = q.es('tanque'); z = (q.P[:, 2]-tz0)/H; ray = paso(.60, .72, fbm(q.P*np.array([1, 1, .35]), 34, 4)); c = mz(c, np.tile(RGB(.42, .42, .41), (n, 1)), ta*ray*paso(.45, .75, g)*.9); m = np.where(ta, ray*paso(.45, .75, g)*.8, m); fr_ = ta*np.exp(-((z-.80)/.012)**2)*0; et = ta&(np.abs(z-.50) < .055)&(np.abs(q.P[:, 0]) < .062)&(q.P[:, 1] > ty); c = np.where(et[:, None], RGB(.70, .70, .68)*(1-.85*((np.sin(z*330) > .35)&(np.abs(q.P[:, 0]) < .048)))[:, None], c); ma = q.es('manguera')|q.es('octopus'); h += ma*.0004*np.sin(q.a*900); re = q.es('reg'); c *= (.80+.4*g)[:, None]; r = r+.16*(g-.5)+.1*(g2-.5); h += .0002*(g2-.5); return c, r, m, h
    equipo = alto('equipo', [mas, nariz, puente, ribete, *co, *heb, *reg, tan, bota, *val, *bandas, *mang, *xoc, *hz, *comp], .0032, pinta, suave=1, une=False)
    oj = pz['high-poly']; ce = pz[D['cejas']]; altos = [traje, cara, oj, equipo]
    # ---- aletas (malla aparte: en tierra se quitan)
    def al(l):
        a, b = J['pie.'+l][0], J['punta.'+l][0]; s = 1 if l == 'L' else -1; TT = _v(traje); pie = TT[((TT[:, 0] > 0) == (l == 'L'))&(TT[:, 2] < .11)]; x0 = (pie[:, 0].min()+pie[:, 0].max())/2; yp = pie[:, 1].min(); yt = pie[:, 1].max(); z = .045; w = (pie[:, 0].max()-pie[:, 0].min())/2
        bol = tronco('bolsa', [(0, 0, w*.72, .020, .022), (.12, .004, w*1.02, .034, .030), (.45, .018, w*1.08, .062, .046), (.75, .030, w*1.02, .082, .050), (.93, .030, w*.90, .070, .046), (1, .030, w*.7, .050, .038)], 1., 0, z0=z); bol.V[:, 1] = yp-.03+bol.V[:, 1]*(yt-yp)*.86; bol.V[:, 0] += x0
        cor = [(-w*.98, 0), (-w*1.22, -.10), (-w*1.52, -.26), (-w*1.66, -.40), (-w*1.60, -.455)]; hoja = lamina('hoja', [(x0+x, yp+.05+y, z-.004) for x, y in cor], [(x0-x, yp+.05+y, z-.004) for x, y in cor], .009, n=110, m=70); V_ = hoja.V; k = (V_[:, 0]-x0)/(w*1.6); V_[:, 1] += -.045*(1-k*k)*np.clip((yp+.05-V_[:, 1])/.45, 0, 1)**3; V_[:, 2] -= .055*np.clip((yp-V_[:, 1])/.42, 0, 1)**1.5
        cost_ = [tubo('nervio', [(x0+e*w*.96, yp+.09, z+.002), (x0+e*w*1.22, yp-.05, z-.004), (x0+e*w*1.52, yp-.21, z-.022), (x0+e*w*1.64, yp-.36, z-.050)], [.014, .012, .010, .006], plano=(.62, 1.15)) for e in (1, -1)]+[tubo('nervio', [(x0+e*w*.32, yp+.03, z+.010), (x0+e*w*.42, yp-.12, z-.006), (x0+e*w*.50, yp-.26, z-.028)], [.008, .006, .003]) for e in (1, -1)]; cr = tubo('correa', [(x0-w*1.02, yt-.075, z+.028), (x0-w*.8, yt+.004, z+.045), (x0, yt+.022, z+.050), (x0+w*.8, yt+.004, z+.045), (x0+w*1.02, yt-.075, z+.028)], .011, plano=(.35, 1.)); return [bol, hoja, *cost_, cr], (x0, yp, z)
    pL, oL = al('L'); pR, oR = al('R')
    def pinta_al(q):
        n = len(q.P); g = fbm(q.P, 22, 4); c = np.tile(RGB(.014, .014, .015), (n, 1)); ho = q.es('hoja'); c[ho] = D['acento']*1.25; ner = q.es('nervio'); c[ner] = RGB(.018, .018, .020); can = np.abs(np.sin(q.b*math.pi*9))**8*ho; c *= (.75+.5*g)[:, None]; ray = paso(.62, .74, fbm(q.P*np.array([1, .3, 1]), 40, 4)); c = mz(c, np.tile(RGB(.10, .11, .12), (n, 1)), ray*.25); return c, .42+.2*(g-.5)+.15*ray, 0, -.0012*can+.0003*(g-.5)
    aL = alto('aletas', pL+pR, .0036, pinta_al, suave=2)
    # ---- ligeros + horneado
    o = ligeros(nom, [(traje, 5200), (cara, 700), (oj, 240), (equipo, 4300)], densidad={'cara': 2.0, 'high-poly': 1.6}); PZ = piezas_de(o); hornear(o, altos, 2048 if AFINA <= 1 else 1024, jaula=.012, ao=.55, dist=.10); af = ligero('aletas_'+gen, [aL], 1300); hornear(af, [aL], 512, jaula=.012)
    # ---- huesos y pesos
    ex = []
    for l, oo in (('L', oL), ('R', oR)): ex += [('aleta1.'+l, (oo[0], oo[1]+.02, oo[2]), (oo[0], oo[1]-.17, oo[2]-.01), 'pie.'+l), ('aleta2.'+l, (oo[0], oo[1]-.17, oo[2]-.01), (oo[0], oo[1]-.42, oo[2]-.05), 'aleta1.'+l)]
    a = esqueleto2(J, ex); P = _v(o); WW = cercanos(V, W, P); eq = PZ == 'equipo_alto'; cer = {k: v for k, v in WW.items()}; Q = _v(equipo); 
    kd = KDTree(len(Q)); ids = []; ce_ = np.zeros(len(Q), np.float32)
    zona = np.where((P[:, 2] > zs-.0)&(P[:, 1] < ty-.10), 1., 0.); cabw = np.clip((P[:, 2]-(zb-.075))/.05, 0, 1)*np.clip((ty-.135-P[:, 1])/.06, 0, 1); mun = np.linalg.norm(P-pc, axis=1) < .07
    for h in cer:
        e = np.zeros(len(P), np.float32)
        if h == 'cabeza': e = cabw
        elif h == 'pecho': e = (1-cabw)*np.clip((P[:, 2]-(zp+.10))/.14, 0, 1)
        elif h == 'pelvis': e = (1-cabw)*(1-np.clip((P[:, 2]-(zp+.10))/.14, 0, 1))
        tq = eq&(P[:, 1] > esp_y-.012); e = np.where(tq, float(h == 'pecho'), e); e = np.where(mun, float(h == 'antebrazo.L'), e); cer[h] = np.where(eq, e, cer[h])
    ri = (PZ == 'high-poly')|(PZ == 'cara')
    for h in cer: cer[h] = np.where(ri, float(h == 'cabeza')*(1-.0), cer[h])
    pesar(o, cer); P = _v(af); WA = {}
    for l, oo in (('L', oL), ('R', oR)): s = (P[:, 0] > 0) == (l == 'L'); y = oo[1]-P[:, 1]; k1 = paso(-.03, .05, y); k2 = paso(.12, .24, y); WA |= {'pie.'+l: s*(1-k1), 'aleta1.'+l: s*k1*(1-k2), 'aleta2.'+l: s*k2}
    pesar(af, WA)
    for m_ in (o, af): m_.parent = a; md = m_.modifiers.new('Esqueleto', 'ARMATURE'); md.object = a
    quitar(*[x for x in bpy.data.objects if x.type == 'MESH' and x not in (o, af)]); print('>> boca', nom, [round(float(v), 3) for v in (0, zb, -yb)], 'alto', round(float(alt), 3), 'mano', J['mano.R'][0].round(3)); return o, af, a, J
from realista import _nodos, _vol
# ---------------------------------------------------------------- gente de tierra: cabeza, ropa y pelo en un solo atlas (el canal rojo del ORM recorta pelo, cejas y barba)
def _imgs(o):
    r = {}
    for m in o.data.materials:
        for n in (m.node_tree.nodes if m else ()):
            if n.type == 'TEX_IMAGE' and n.image: k = 'normal' if 'normal' in n.image.filepath.lower() else ('ao' if '_ao' in n.image.filepath.lower() else 'color'); r.setdefault(k, n.image)
    return r
def _px(im, T, caja=(0, 1, 0, 1)): # recorte de una imagen a T x T (promedio de 4 muestras)
    w, h = im.size; A = np.empty(w*h*4, np.float32); im.pixels.foreach_get(A); A = A.reshape(h, w, 4); S = 0
    for d in (.25, .75):
        for e in (.25, .75): x = ((caja[0]+(np.arange(T)+d)/T*(caja[1]-caja[0]))*w).astype(int) % w; y = ((caja[2]+(np.arange(T)+e)/T*(caja[3]-caja[2]))*h).astype(int) % h; S = S+A[np.ix_(y, x)]
    return S/4
def _blur(a, k): return sum(np.roll(np.roll(a, i, 0), j, 1) for i in range(-k, k+1, max(1, k//2)) for j in range(-k, k+1, max(1, k//2)))/(len(range(-k, k+1, max(1, k//2)))**2)
def _uv(o): u = np.empty(len(o.data.loops)*2, np.float32); o.data.uv_layers.active.data.foreach_get('uv', u); return u.reshape(-1, 2)
def _reduce(o, t): n = sum(len(p.vertices)-2 for p in o.data.polygons); activar(o); o.modifiers.clear(); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, t/n); d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
def _grupos(o): # pesos propios de la prenda, con los nombres de huesos del juego
    gi = {g.index: g.name for g in o.vertex_groups}; W = {h: np.zeros(len(o.data.vertices), np.float32) for h in HUESOS.values()}
    for v in o.data.vertices:
        for g in v.groups:
            nm = gi.get(g.group, ''); h = HUESOS.get(nm) or (('mano.'+nm[-1].upper()) if nm[-2:] in ('_l', '_r') and nm.split('_')[0] in ('index', 'middle', 'ring', 'pinky', 'thumb') else None)
            if h: W[h][v.index] += g.weight
    return W
def tinte(c, f): # f(tono, saturación, valor, c) -> color nuevo (sRGB 0..1)
    M, m = c.max(2), c.min(2); d = M-m+1e-6; r, g, b = c[..., 0], c[..., 1], c[..., 2]; H = np.where(M == r, ((g-b)/d) % 6, np.where(M == g, (b-r)/d+2, (r-g)/d+4))/6; return np.clip(f(H, d/(M+1e-6), M, c), 0, 1)
def _mk(m, A, B): return A*(1-m[..., None])+B*m[..., None]
def _rgb(*x): return np.array(x, np.float32)
azul = lambda H, S_: paso(.50, .54, H)*(1-paso(.70, .74, H))*paso(.18, .32, S_)
rojo = lambda H, S_: np.maximum(1-paso(.10, .14, H), paso(.88, .92, H))*paso(.2, .35, S_)
mate = lambda V, c: np.clip(V*1.0, 0, 1)[..., None]*c
def _maxi(a, k):
    for e in (0, 1):
        for _ in range(k): a = np.maximum(a, np.maximum(np.roll(a, 1, e), np.roll(a, -1, e)))
    return a
def playera(col): # la playera blanca cambia de color y pierde el logotipo; el pantalón queda igual
    def f(H, S_, V, c): bl = ((S_ < .13)&(V > .50)&~((H > .52)&(H < .70)&(S_ > .055))).astype(np.float32); m = paso(.55, .75, _blur(_blur(bl, 16), 16)); m = np.maximum(m, 0); g = _maxi(m, 10); g = paso(.4, .6, _blur(g, 4)); v = _blur(_maxi(V*bl, 9), 4); v = np.where(v < .4, V, v); return _mk(g, c, mate(np.clip(v*(.9+.1*V), 0, 1), _rgb(*col)))
    return f
RAZA = lambda a, c, f: dict(asian=a, caucasian=c, african=f)
GENTE = {
 'ines': dict(ph=dict(gender=.05, age=.86, muscle=.45, weight=.62, height=.40, proportions=.55, race=RAZA(.15, .70, .15)), piel='old_caucasian_female', cejas='eyebrow006', pelo='braid01', ropa=('male_worksuit01', 'shoes02'), ojos='brown', cano=(.60, .58, .56), tez=(.95, .83, .74), traje=lambda H, S_, V, c: _mk(azul(H, S_), _mk(1-paso(.1, .3, S_), c, mate(V, _rgb(.60, .15, .10))), mate(V**.9, _rgb(.36, .43, .54)))),
 'bruno': dict(ph=dict(gender=1., age=.88, muscle=.68, weight=.62, height=.66, proportions=.6, race=RAZA(.0, .05, .95)), piel='old_african_male', cejas='eyebrow008', pelo=None, ropa=('male_casualsuit05', 'shoes03'), ojos='brown', cano=(.62, .62, .60), gorro='lana', barba=(.56, .55, .53), traje=lambda H, S_, V, c: _mk((V < .45)*(1-rojo(H, S_)), c, mate(V*1.9, _rgb(.20, .29, .42)))),
 'lia': dict(ph=dict(gender=.0, age=.48, muscle=.55, weight=.46, height=.58, proportions=.75, race=RAZA(.55, .35, .10)), piel='young_asian_female', cejas='eyebrow003', pelo='ponytail01', ropa=('male_casualsuit06', 'shoes05'), ojos='brown', cano=(.26, .17, .12), tez=(.93, .80, .70), traje=playera((.16, .47, .45))),
 'barrales': dict(ph=dict(gender=1., age=.68, muscle=.62, weight=.72, height=.62, proportions=.45, race=RAZA(.1, .8, .1)), piel='middleage_caucasian_male', cejas='eyebrow001', pelo='short01', ropa=('male_elegantsuit01', 'shoes04'), ojos='green', cano=(.30, .28, .26), tez=(.93, .81, .72), gorro='capitan', barba=(.42, .37, .33), traje=lambda H, S_, V, c: _mk((V < .5)*1., c, mate(V*1.25, _rgb(.70, .78, 1.)))),
}
def persona(nom):
    D = GENTE[nom]; pz, V, W, J = humano(nom, D['ph'], D['piel'], D['cejas'], D['pelo'], D['ropa'], D['ojos'], curva=26); T = 2048; At = {'color': np.zeros((T, T, 3), np.float32), 'normal': np.tile(np.float32([.5, .5, 1]), (T, T, 1)), 'orm': np.tile(np.float32([1, .7, 0]), (T, T, 1))}; lista = []; cu = pz['cuerpo']; ojos_solidos(pz['high-poly'])
    cab = J['cabeza'][0]; hv = V[(W['cabeza'] > .6)]; top = hv[:, 2].max(); az = np.random.default_rng(3)
    def poner(o, caja, tris, W_, orm, tex, bb=None, color=None, normal=None, recorte=False):
        """Reduce la pieza, lleva su textura a la caja (x, y, lado) del atlas y guarda sus pesos."""
        x, y, L = caja; u = _uv(o); bb = bb or (0, 1, 0, 1); q = _imgs(o); C = _px(q['color'], L, bb) if tex is None else tex; c = C[..., :3]
        if color: c = color(c)
        N = normal if normal is not None else (_px(q['normal'], L, bb)[..., :3] if 'normal' in q else normal2(_blur(c.mean(2), 1), 2.2)); At['color'][y:y+L, x:x+L] = c; At['normal'][y:y+L, x:x+L] = N; At['orm'][y:y+L, x:x+L] = np.stack([C[..., 3] if recorte else np.ones((L, L)), np.full((L, L), orm) if np.isscalar(orm) else orm, np.zeros((L, L))], 2)
        if 'ao' in q: At['color'][y:y+L, x:x+L] *= (.45+.55*_px(q['ao'], L, bb)[..., :1])
        u = np.stack([(u[:, 0]-bb[0])/(bb[1]-bb[0]), (u[:, 1]-bb[2])/(bb[3]-bb[2])], 1); u = np.clip(u, .001, .999); o.data.uv_layers.active.data.foreach_set('uv', ((np.array([x, y])+u*L)/T).astype(np.float32).ravel()); lista.append(o)
        while len(o.data.uv_layers) > 1: o.data.uv_layers.remove([l for l in o.data.uv_layers if l != o.data.uv_layers.active][0])
        o.data.uv_layers[0].name = 'UVMap'; pesar(o, W_) if W_ else None; _reduce(o, tris)
    solo = lambda o, h='cabeza': {h: np.ones(len(o.data.vertices), np.float32)}
    # cabeza y manos
    import bmesh
    def parte(nombre, f): o = cu.copy(); o.data = cu.data.copy(); bpy.context.collection.objects.link(o); o.name = nombre; w = _grupos(cu); k = f(w); b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[x for x in b.faces if not any(k[v.index] for v in x.verts)], context='FACES'); b.to_mesh(o.data); b.free(); return o
    ca = parte('cabeza_', lambda w: w['cabeza']+w['cuello'] > .35); re_ = parte('cuerpo_', lambda w: w['cabeza']+w['cuello'] <= .35+1e-6); u = _uv(ca); bb = (u[:, 0].min(), u[:, 0].max(), u[:, 1].min(), u[:, 1].max()); sk = lambda c: c*np.float32(D.get('tez', (1, 1, 1)))*(.92+.16*_blur(az.random(c.shape[:2]), 1))[..., None]; rug = .46+.10*_blur(az.random((1024, 1024)), 2)
    if D.get('barba'): barba_base = ca.copy(); barba_base.data = ca.data.copy(); bpy.context.collection.objects.link(barba_base)
    poner(ca, (0, 0, 1024), 3300, _grupos(ca), rug, None, bb, sk); poner(re_, (1536, 512, 512), 1500, _grupos(re_), .52, None, None, sk) if len(re_.data.polygons) else None
    ro, za = [pz[k] for k in D['ropa']]; poner(ro, (1024, 1024, 1024), 3600, _grupos(ro), .82, None, None, lambda c: tinte(c, D['traje'])); poner(za, (1024, 512, 512), 520, _grupos(za), .6, None)
    oj = pz['high-poly']; poner(oj, (1024, 256, 256), 420, solo(oj), .06, None); gris = lambda c: (lambda l: np.clip((.42+.58*np.clip(l/max(.04, float(np.quantile(l[l > .03], .75) if (l > .03).any() else 1)), 0, 1.25))*np.float32(D['cano']), 0, 1))(c.mean(2, keepdims=True))
    for i, k in enumerate([k for k in pz if 'eyebrow' in k or 'eyelash' in k]): poner(pz[k], (1280+256*0, 256*(1-i), 256), 200, solo(pz[k]), .6, None, None, (lambda c: np.clip(c.mean(2, keepdims=True)*0+np.float32(D['cano'])*.55, 0, 1)) if 'eyebrow' in k else (lambda c: c*.2), recorte=True)
    if D['pelo']: pe = pz[D['pelo']]; poner(pe, (0, 1024, 1024), 2400, (lambda g: {'cabeza': g+1e-3, 'pecho': 1-g})(paso(cab[2]-.10, cab[2]-.01, _v(pe)[:, 2])), .50, None, None, gris, recorte=True)
    if D.get('barba'): # tres capas de pelo corto sobre la mandíbula
        P = _v(barba_base); yf = hv[:, 1].min(); ejes = zoj = _v(oj)[:, 2].mean(); bz = zoj-.071; X = np.abs(P[:, 0]); lab = np.hypot(P[:, 0]/.026, (P[:, 2]-bz)/.0095); ok = (P[:, 2] < zoj-.050+.42*np.maximum(0, X-.030)+0*X)&(P[:, 2] > zoj-.150)&(P[:, 1] < cab[1]-.020)&(lab > 1)&~((P[:, 2] < zoj-.118)&(P[:, 1] > yf+.055)); N = np.empty(len(P)*3, np.float32); barba_base.data.vertex_normals.foreach_get('vector', N); N = N.reshape(-1, 3); largo = np.clip((zoj-.045-P[:, 2])/.06, .25, 1)
        for j, (al, de) in enumerate(((.0010, .90), (.0034, .46), (.0064, .24))):
            o = barba_base.copy(); o.data = barba_base.data.copy(); bpy.context.collection.objects.link(o); o.name = f'barba{j}'; o.data.vertices.foreach_set('co', (P+N*(al*largo)[:, None]+np.array([0, -.2, -.8])*(al*.5*largo)[:, None]).astype(np.float32).ravel()); b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v in b.verts if not ok[v.index]], context='VERTS'); b.to_mesh(o.data); b.free(); ub = _uv(o); r = np.random.default_rng(9).random((512, 512)); r = np.stack([np.roll(np.roll(r, k_, 0), k_//3, 1) for k_ in range(9)]).mean(0); L_ = 512; vr = np.stack([np.roll(np.random.default_rng(8).random((512, 512)), k_, 0) for k_ in range(12)]).mean(0)[..., None]; r = r[::2, ::2]*.5+r[1::2, 1::2]*.5 if L_ == 256 else r; lim = np.quantile(r, 1-de); vr = vr[::2, ::2]*.5+vr[1::2, 1::2]*.5; r = r[::2, ::2]*.5+r[1::2, 1::2]*.5; lim = np.quantile(r, 1-de); C = np.concatenate([np.clip(np.float32(D['barba'])*(.55+.90*np.clip((vr-.5)*2.4+.5, 0, 1))*(.70+.17*j), 0, 1), (np.clip((r-lim)*60+.5, 0, 1))[..., None]], 2); poner(o, (1536+256*(j % 2), 256*(1-j//2), 256), 520, _grupos(o), .7, C, (ub[:, 0].min(), ub[:, 0].max(), ub[:, 1].min(), ub[:, 1].max()), recorte=True)
        quitar(barba_base)
    if D.get('gorro'):
        zf = _v(oj)[:, 2].mean()+.052; s_ = hv[(hv[:, 2] > zf-.012)&(hv[:, 2] < zf+.03)]; a_, y0, y1 = np.abs(s_[:, 0]).max()+.009, s_[:, 1].min()-.008, s_[:, 1].max()+.012; cy, b_ = (y0+y1)/2, (y1-y0)/2; h_ = top-zf; th = np.linspace(-math.pi, math.pi, 120, endpoint=False)
        def copa(id, per): # per = [(radio relativo, z, corrimiento)]
            n = len(per); V_ = np.concatenate([np.stack([np.sin(th)*a_*r, cy+d-np.cos(th)*b_*r, np.full(120, z)], 1) for r, z, d in per]); R = lambda f, c: [(i*c+j, i*c+(j+1) % c, (i+1)*c+(j+1) % c, (i+1)*c+j) for i in range(f-1) for j in range(c)]; return Parte(id, V_, R(n, 120)+[tuple(range(120))[::-1], tuple(range((n-1)*120, n*120))], np.repeat(np.linspace(0, 1, n), 120), np.tile(th/math.pi, n))
        if D['gorro'] == 'lana': c1 = copa('lana', [(math.cos(t)**.62*1.02+.0, zf+(h_+.022)*math.sin(t), .006*math.sin(t)) for t in np.linspace(0, 1.55, 40)]); c2 = copa('vuelta', [(1.03, zf-.012, 0), (1.085, zf-.008, 0), (1.10, zf+.012, 0), (1.09, zf+.034, 0), (1.03, zf+.040, 0)]); Pz = [c1, c2]
        else: c1 = copa('copa', [(1.02, zf+.018, 0), (1.04, zf+.040, 0), (1.15, zf+.062, .004), (1.21, zf+.074, .006), (1.17, zf+.085, .008), (.8, zf+.092, .012), (.05, zf+.090, .014)]); c2 = copa('banda', [(1.0, zf-.006, 0), (1.035, zf-.004, 0), (1.045, zf+.018, 0), (1.045, zf+.036, 0), (1.0, zf+.040, 0)]); an = np.linspace(-1.05, 1.05, 9); vi = lamina('visera', [(math.sin(t)*a_*1.0, cy-math.cos(t)*b_*1.0, zf-.002) for t in an], [(math.sin(t)*a_*1.05, cy-math.cos(t)*(b_+.052), zf-.030-.004*math.cos(t)) for t in an], .0045, n=60, m=20); es = bola('escudo', (0, cy-b_*1.055, zf+.022), (.017, .006, .015), 24); Pz = [c1, c2, vi, es]
        def pin(q):
            g = fbm(q.P, 40, 3); n = len(q.P)
            if D['gorro'] == 'lana': pu = np.abs(np.sin(q.b*math.pi*46)); fi = np.abs(np.sin(q.P[:, 2]*620+pu)); c = mz(np.tile(RGB(.26, .135, .020), (n, 1)), np.tile(RGB(.40, .225, .045), (n, 1)), g); return c*(.55+.6*pu*(.6+.4*fi))[:, None], .92, 0, .0014*pu+.0007*fi
            c = np.tile(RGB(.62, .61, .57), (n, 1))*(.85+.25*g)[:, None]; ba = q.es('banda'); c[ba] = RGB(.010, .012, .020); v = q.es('visera'); c[v] = RGB(.010, .010, .011); o_ = q.es('escudo')|(ba&(np.abs(q.P[:, 2]-zf-.004) < .0035)); c[o_] = RGB(.55, .36, .08); return c, np.where(v, .16, np.where(o_, .3, .75)), np.where(o_, .9, 0), .0004*(g-.5)
        h = alto('gorro_', Pz, .0022, pin); o = ligero('gorro', [h], 620); hornear(o, [h], 512, jaula=.006, orm=512); quitar(h); mt = o.data.materials[0].node_tree.nodes; q = [n.image for n in mt if n.type == 'TEX_IMAGE' and n.image]; ic, ino, ior = [[i for i in q if s in i.name][0] for s in ('_color', '_normal', '_orm')]; po = _px(ior, 512); poner(o, (1024, 0, 256), 620, solo(o), _px(ior, 256)[..., 1], _px(ic, 256), normal=_px(ino, 256)[..., :3]); At['orm'][0:256, 1024:1280, 2] = _px(ior, 256)[..., 2]
        if D['pelo']: # el pelo no atraviesa la gorra
            pe = pz[D['pelo']]; P = _v(pe); k = P[:, 2] > zf-.004; r = np.hypot(P[:, 0]/a_, (P[:, 1]-cy)/b_); f = np.where(k, np.minimum(1, .93/np.maximum(r, 1e-4)), 1); P[:, 0] *= f; P[:, 1] = cy+(P[:, 1]-cy)*f; P[:, 2] = np.where(k, np.minimum(P[:, 2], zf+.05), P[:, 2]); pe.data.vertices.foreach_set('co', P.ravel())
    activar(*lista); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = nom; o.modifiers.clear(); a = esqueleto2(J); tejido(o, At); o.parent = a; md = o.modifiers.new('Esqueleto', 'ARMATURE'); md.object = a; quitar(*[x for x in bpy.data.objects if x.type == 'MESH' and x != o]); print('>>', nom, len(o.data.polygons), 'caras; alto', round(float(top), 3)); return o, None, a, J
if __name__ == '__main__':
    for e in sys.argv[sys.argv.index('--')+1:]:
        limpiar(); t0 = time.time(); r = buzo(e[5:]) if e.startswith('buzo_') else persona(e)
        import gente_poses; gente_poses.poner(e, r[2])
        if os.environ.get('PRUEBA'): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ['FOTO'], e+'.blend'))
        else: exportar(e, anim=True, jpg=True)
        if e.startswith('buzo_') and not os.environ.get('PRUEBA'): import caminata; caminata.hacer(os.path.join(caminata.R, e+'.glb')) # caminar y trotar con los pies fijos al suelo
        r[2].data.pose_position = 'REST'; retrato(e, ((30, 6), (90, 4), (180, 6)), tam=420, asp=1.25, carpeta=os.environ.get('FOTO')); retrato(e+'_cara', ((0, 0), (35, 8), (80, 4)), tam=460, asp=.9, foco=((0, -.05, r[3]['cabeza'][0][2]+.05), .17), carpeta=os.environ.get('FOTO')); print(f'>> {e} listo en {time.time()-t0:.0f} s', flush=True)
