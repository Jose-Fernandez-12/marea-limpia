"""Ciclos de caminar y trotar del buzo, calculados con los pies clavados en el suelo (cinemática inversa de la pierna).
Escribe los clips directo en app/modelos/buzo_*.glb, sin volver a hornear la malla. Se puede repetir: quita lo que añadió antes.
Uso: <python de Blender> blender/caminata.py      (solo necesita numpy)
Ejes del glb: x = izquierda del buzo, y = arriba, z = frente. w = fase de cada pierna; en 0 el talón toca el suelo.
VEL y las duraciones son las que usa _postura() en principal.gd: si cambian aquí, cambian allá."""
import json, struct, os, math, numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'modelos'); N = 32; rad = math.radians
def q2m(q): x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def m2q(m):
    K = np.array([[m[0, 0]-m[1, 1]-m[2, 2], 0, 0, 0], [m[0, 1]+m[1, 0], m[1, 1]-m[0, 0]-m[2, 2], 0, 0], [m[0, 2]+m[2, 0], m[1, 2]+m[2, 1], m[2, 2]-m[0, 0]-m[1, 1], 0], [m[2, 1]-m[1, 2], m[0, 2]-m[2, 0], m[1, 0]-m[0, 1], np.trace(m)]])/3
    v = np.linalg.eigh(K)[1][:, -1]; return v if v[3] >= 0 else -v
def giro(e, g): c, s = math.cos(rad(g)), math.sin(rad(g)); return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), 'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[e]
def euler(x=0, y=0, z=0): return giro('y', y)@giro('x', x)@giro('z', z) # x > 0 inclina al frente; y > 0 gira a la izquierda
def lleva(a, b): # giro mínimo de a hacia b
    v = np.cross(a, b); c = float(a@b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3)+K+K@K/(1+c)
u_ = lambda v: np.asarray(v, float)/np.linalg.norm(v)
def ciclo(w, K): # curva cíclica suave (Hermite) por claves (fase, valor)
    K = sorted(K); n = len(K); w %= 1; i = max([k for k in range(n) if K[k][0] <= w], default=n-1); g = lambda k: (K[k % n][0]+k//n, K[k % n][1]); w += 1 if w < K[0][0] else 0
    (x0, a), (x1, b) = g(i), g(i+1); (xm, am), (xp, bp) = g(i-1), g(i+2); h = x1-x0; t = (w-x0)/h; m0 = (b-am)/(x1-xm)*h; m1 = (bp-a)/(xp-x0)*h
    return a*(2*t**3-3*t*t+1)+m0*(t**3-2*t*t+t)+b*(3*t*t-2*t**3)+m1*(t**3-t*t)
S = lambda x: math.sin(2*math.pi*x); C = lambda x: math.cos(2*math.pi*x)
MODO = {
 # vel m/s; dur s por ciclo (dos pasos); apoyo: parte del ciclo con el pie en el suelo; z0: dónde cae el talón delante de la cadera
 'caminar': dict(vel=1.8, dur=.88, apoyo=.61, z0=.40, pie=[(0, 20), (.11, 0), (.34, 0), (.48, -20), (.61, -50), (.76, -22), (.90, 14)], alza=[(.72, .058), (.86, .036)],
   baja=.032, bote=.020, fase=.05, tronco=5, pulso=1.0, cad_giro=8.5, cad_caida=4.2, pecho=12, lado=.020, brazo=(28, -28), codo=(14, 42), abre=.20, clav=(4.0, 2.0)),
 'correr': dict(vel=4.4, dur=.60, apoyo=.36, z0=.34, pie=[(0, 7), (.07, 0), (.18, 0), (.28, -25), (.36, -54), (.58, -66), (.80, -12)], alza=[(.50, .31), (.62, .39), (.78, .25), (.90, .08)],
   baja=.096, bote=.042, fase=.16, tronco=16, pulso=2.6, cad_giro=14, cad_caida=6.5, pecho=24, lado=.016, brazo=(46, -54), codo=(66, 110), abre=.28, clav=(9.0, 5.0))}
def pierna(w, M, a0, tal, bola):
    """Tobillo (z, y) y giro del pie. En el apoyo el punto que toca el suelo retrocede justo a la velocidad del avance."""
    L = M['vel']*M['dur']; w %= 1; f = lambda w: ciclo(w, M['pie']); T = M['apoyo']
    def suelo(w):
        g = f(w); piv = tal if g > 0 else bola; c, s = math.cos(rad(g)), math.sin(rad(g)); d = np.array([-piv, a0]); return np.array([M['z0']-L*w+piv, 0])+np.array([c*d[0]-s*d[1], s*d[0]+c*d[1]]) # z, y; g > 0 levanta la punta
    if w <= T: return suelo(w), f(w)
    e = 1e-3; p0, p1 = suelo(T), suelo(0); v0, v1 = (p0-suelo(T-e))/e, (suelo(e)-p1)/e; h = 1-T; t = (w-T)/h; k = .55 # vuelo: sale y llega con la velocidad del suelo
    p = p0*(2*t**3-3*t*t+1)+v0*k*h*(t**3-2*t*t+t)+p1*(3*t*t-2*t**3)+v1*k*h*(t**3-t*t); p = p+np.array([0, ciclo_alza(w, T, M['alza'])]); return p, f(w)
def ciclo_alza(w, T, K):
    K = [(T, 0.)]+list(K)+[(1., 0.)]; i = max(k for k in range(len(K)-1) if K[k][0] <= w); m = lambda k: 0 if k in (0, len(K)-1) else (K[k+1][1]-K[k-1][1])/(K[k+1][0]-K[k-1][0]); h = K[i+1][0]-K[i][0]; t = (w-K[i][0])/h
    return K[i][1]*(2*t**3-3*t*t+1)+m(i)*h*(t**3-2*t*t+t)+K[i+1][1]*(3*t*t-2*t**3)+m(i+1)*h*(t**3-t*t)
def suave_claves(u, K): # interpolación suave (no cíclica) entre claves (u, valor) en [0, 1]
    K = sorted(K)
    if u <= K[0][0]: return K[0][1]
    if u >= K[-1][0]: return K[-1][1]
    i = max(k for k in range(len(K)-1) if K[k][0] <= u)
    (x0, a), (x1, b) = K[i], K[i+1]; t = (u-x0)/(x1-x0); t = t*t*(3-2*t)
    return a+(b-a)*t
def pose_aire(nom, u, a0):
    """Devuelve (pelvis_offset, tor_dict, pies_meta, brazos_cfg, clav_cfg) para saltar, caer y aterrizar."""
    K = suave_claves
    if nom == 'saltar':
        py = K(u, [(0, -.11), (.15, .03), (.45, .02), (.80, -.01), (1, -.02)])
        tr = K(u, [(0, 18), (.16, 7), (.45, 11), (.80, 13), (1, 14)])
        tw = K(u, [(0, 8), (.20, -7), (.55, -5), (1, -3)])
        tor = {'pelvis': euler(tr*.35, tw*.5, 2.5*K(u, [(0, 0), (.25, 1), (1, .2)])), 'espalda1': euler(tr*.22, -tw*.3, 0), 'espalda2': euler(tr*.22, -tw*.4, 0), 'pecho': euler(tr*.21, -tw*.5, -2.0*K(u, [(0, 0), (.25, 1), (1, .2)])), 'cuello': euler(-tr*.42, tw*.4, 0), 'cabeza': euler(-tr*.48+K(u, [(0, 4), (.25, -4), (1, 2)]), tw*.3, 0)}
        pL = (K(u, [(0, .14), (.18, .28), (.55, .24), (1, .16)]), K(u, [(0, .12), (.20, .42), (.55, .36), (1, .22)]), K(u, [(0, -10), (.20, -24), (.65, -18), (1, -14)]))
        pR = (K(u, [(0, -.12), (.14, -.22), (.50, -.18), (1, -.11)]), K(u, [(0, a0), (.16, .14), (.50, .28), (1, .19)]), K(u, [(0, -35), (.16, -54), (.55, -36), (1, -24)]))
        brL = (K(u, [(0, -26), (.22, 34), (.60, 28), (1, 22)]), K(u, [(0, 56), (.24, 72), (.60, 62), (1, 56)]), K(u, [(0, .28), (.28, .44), (1, .48)]), K(u, [(0, .06), (.30, .12), (1, .16)]))
        brR = (K(u, [(0, 30), (.20, 58), (.58, 36), (1, 26)]), K(u, [(0, 74), (.22, 86), (.58, 66), (1, 58)]), K(u, [(0, .26), (.26, .40), (1, .48)]), K(u, [(0, -.14), (.28, .08), (1, .16)]))
        cl = (K(u, [(0, 2), (.22, 10), (.60, 8), (1, 6)]), K(u, [(0, 4), (.22, 12), (.60, 8), (1, 6)]))
        return np.array([0., py, 0.]), tor, {'L': pL, 'R': pR}, {'L': brL, 'R': brR}, {'L': cl[0], 'R': cl[1]}
    if nom == 'caer':
        s1, c1 = S(u), C(u)
        py = -.02+.016*s1; tr = 14.+2.2*s1; tw = 4.5*c1
        tor = {'pelvis': euler(tr*.36, tw*.5, 2.0*s1), 'espalda1': euler(tr*.22, -tw*.3, -1.0*s1), 'espalda2': euler(tr*.22, -tw*.4, -1.0*s1), 'pecho': euler(tr*.20, -tw*.5, -1.2*s1), 'cuello': euler(-tr*.42, tw*.35, 0), 'cabeza': euler(-tr*.46+2.0*c1, tw*.3, 0)}
        pL = (.16+.04*s1, .22+.04*c1, -14.+5.*s1); pR = (-.11-.04*s1, .19-.04*c1, -24.-5.*s1)
        brL = (22.+8.*s1, 56.+7.*c1, .48+.04*s1, .16+.04*c1); brR = (26.-8.*s1, 58.-7.*c1, .48-.04*s1, .16-.04*c1)
        return np.array([0., py, 0.]), tor, {'L': pL, 'R': pR}, {'L': brL, 'R': brR}, {'L': 6.+2.*s1, 'R': 6.-2.*s1}
    # aterrizar: amortiguación profunda de rodillas y rebote elástico a postura lista
    py = K(u, [(0, -.04), (.28, -.21), (.44, -.19), (.78, -.05), (1, -.01)])
    tr = K(u, [(0, 12), (.30, 23), (.52, 17), (.82, 5), (1, 2)])
    tor = {'pelvis': euler(tr*.38, 2.0*K(u, [(0, 1), (.4, .5), (1, 0)]), 0), 'espalda1': euler(tr*.22, 0, 0), 'espalda2': euler(tr*.22, 0, 0), 'pecho': euler(tr*.18, -2.0*K(u, [(0, 1), (.4, .5), (1, 0)]), 0), 'cuello': euler(-tr*.42, 0, 0), 'cabeza': euler(-tr*.52, 0, 0)}
    pL = (.08, a0, 0.); pR = (-.08, a0, 0.)
    br = K(u, [(0, 20), (.30, -24), (.62, -10), (1, 0)])
    cd = K(u, [(0, 56), (.30, 44), (.65, 30), (1, 20)])
    ab = K(u, [(0, .42), (.30, .38), (.68, .26), (1, .20)])
    lt = K(u, [(0, .14), (.30, .12), (1, .04)])
    cl = K(u, [(0, 6), (.30, -4), (1, 0)])
    return np.array([0., py, 0.]), tor, {'L': pL, 'R': pR}, {'L': (br, cd, ab, lt), 'R': (br, cd, ab, lt)}, {'L': cl, 'R': cl}
SALTO = {'saltar': .46, 'caer': .56, 'aterrizar': .32}
def hacer(ruta):
    b = open(ruta, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); bi = bytearray(b[28+n:]); ex = j['asset'].setdefault('extras', {}); an = ex.get('caminata')
    if an: bi = bi[:an[0]]; j['accessors'] = j['accessors'][:an[1]]; j['bufferViews'] = j['bufferViews'][:an[2]]
    ex['caminata'] = [len(bi), len(j['accessors']), len(j['bufferViews'])]
    nd = j['nodes']; id_ = {x['name']: i for i, x in enumerate(nd)}; pa = {c: i for i, x in enumerate(nd) for c in x.get('children', [])}; H = [k for k in id_ if k == 'pelvis' or any(k.startswith(p) for p in ('esp', 'pecho', 'cue', 'cab', 'clav', 'hom', 'ante', 'mano', 'mus', 'pant', 'pie', 'punta', 'aleta1', 'aleta2'))]
    tr = lambda k: np.array(nd[id_[k]].get('translation', [0, 0, 0]), float); padre = lambda k: nd[pa[id_[k]]]['name'] if k != 'pelvis' else None; orden = []; G0, P0 = {}, {}
    def baja(k):
        p = padre(k); r = q2m(nd[id_[k]].get('rotation', [0, 0, 0, 1])); G0[k] = G0[p]@r if p else r; P0[k] = P0[p]+G0[p]@tr(k) if p else tr(k); orden.append(k)
        for c in nd[id_[k]].get('children', []): baja(nd[c]['name'])
    baja('pelvis'); H = [k for k in orden if k in H]; a0 = P0['pie.L'][1]-.005; bola = P0['punta.L'][2]-P0['pie.L'][2]; tal = -.055; l1, l2 = np.linalg.norm(P0['pantorrilla.L']-P0['muslo.L']), np.linalg.norm(P0['pie.L']-P0['pantorrilla.L']); hijo = lambda k, c: u_(P0[c]-P0[k])
    print(os.path.basename(ruta), 'pierna', round(l1+l2, 3), 'tobillo', round(a0, 3), 'bola', round(bola, 3))
    for nom, M in MODO.items():
        Q = {k: [] for k in H}; T = []; corto = 0.; pat = 0.; pies = []
        baj = M['baja']+max(0., .916-(l1+l2))*.85
        for i in range(N+1):
            u = i/N; D = {None: np.eye(3)}; P = {}; tp = np.array([M['lado']*S(u+.05), -baj-M['bote']*C(2*(u-M['fase'])), 0.]) # lo más bajo, al cargar el peso
            pul = M['pulso']*C(2*(u-M['fase'])); tr_ = M['tronco']+pul
            tor = {'pelvis': euler(tr_*.38, -M['cad_giro']*C(u), M['cad_caida']*S(u+.08)), 'espalda1': euler(tr_*.22, M['cad_giro']*.55*C(u), -M['cad_caida']*.48*S(u+.08)), 'espalda2': euler(tr_*.22, M['pecho']*.45*C(u), -M['cad_caida']*.42*S(u+.08)), 'pecho': euler(tr_*.18, M['pecho']*.55*C(u), -M['cad_caida']*.32*S(u+.08)), 'cuello': euler(-tr_*.42+1, -M['pecho']*.45*C(u), 0), 'cabeza': euler(-tr_*.54+1.6*C(2*(u-M['fase'])), -M['pecho']*.48*C(u), 0)}
            meta = {}
            for l, f in (('L', 0.), ('R', .5)): (z, y), g = pierna(u+f, M, a0, tal, bola); meta[l] = (np.array([P0['pie.'+l][0]*.72, y, z]), g)
            for k in orden:
                p = padre(k); l = k[-1]; sg = 1 if l == 'L' else -1; f = 0 if l == 'L' else .5; A = D[p]; P[k] = P[p]+A@(P0[k]-P0[p]) if p else P0[k]+tp
                if k in tor: D[k] = A@tor[k]
                elif k.startswith('clavicula'): s_ = .5-.5*C(u+f); d_ = 2*s_-1; D[k] = A@euler(0, -sg*M['clav'][0]*d_, sg*M['clav'][1]*d_)
                elif k.startswith('muslo'):
                    v = meta[l][0]-P[k]; d = np.linalg.norm(v); m = (l1+l2)*.997; corto = max(corto, d-m); d = min(d, m); e = u_(v); c = (l1*l1+d*d-l2*l2)/(2*l1*d); q = np.array([sg*.05, 0, 1.]); q = u_(q-e*(q@e)); rod = P[k]+e*l1*c+q*l1*math.sqrt(max(0, 1-c*c)); D['tob'+l] = P[k]+e*d; D['rod'+l] = rod; D[k] = lleva(A@hijo(k, 'pantorrilla.'+l), u_(rod-P[k]))@A
                elif k.startswith('pantorrilla'): D[k] = lleva(A@hijo(k, 'pie.'+l), u_(D['tob'+l]-P[k]))@A
                elif k.startswith('pie'): D[k] = giro('y', sg*5)@giro('x', -meta[l][1]) # el pie manda en absoluto: plano, talón o punta
                elif k.startswith('punta'): w = (u+f) % 1; g = meta[l][1]; D[k] = giro('y', sg*5)@giro('x', -g if g > 0 else -g*(.12 if w <= M['apoyo'] else min(1, .12+(w-M['apoyo'])*6))) # los dedos se quedan en el suelo al despegar
                elif k.startswith('hombro'): s_ = .5-.5*C(u+f); a = M['brazo'][1]+(M['brazo'][0]-M['brazo'][1])*s_; ab = M['abre']+(.08*(1-s_)-.05*s_ if nom == 'correr' else 0.0); D['br'+l] = s_; D['an'+l] = a; D[k] = lleva(A@hijo(k, 'antebrazo.'+l), u_([sg*ab, -math.cos(rad(a)), math.sin(rad(a))]))@A
                elif k.startswith('antebrazo'): s_ = D['br'+l]; a = D['an'+l]+M['codo'][0]+(M['codo'][1]-M['codo'][0])*s_; lat = sg*(.06-.08*s_) if nom == 'caminar' else sg*(.05-.28*s_); D['fa'+l] = a; D[k] = lleva(A@hijo(k, 'mano.'+l), u_([lat, -math.cos(rad(a)), math.sin(rad(a))]))@A
                elif k.startswith('mano'): # dedos en línea con el antebrazo; el pulgar mira al frente y arriba
                    a = rad(D['fa'+l]-6); y = u_([sg*-.06, -math.cos(a), math.sin(a)]); z = np.array([sg*-.25, math.sin(a), math.cos(a)]); z = u_(z-y*(z@y)); D[k] = np.stack([np.cross(y, z), y, z], 1)@G0[k].T
                else: D[k] = A
                if k in Q:
                    q = m2q((D[p]@G0[p]).T@D[k]@G0[k] if p else D[k]@G0[k]); q = -q if Q[k] and Q[k][-1]@q < 0 else q; Q[k].append(q)
            T.append(P['pelvis']); pies.append([P['pie.L'], P['punta.L'], P['pie.R'], P['punta.R']])
        F = np.array(pies); L = M['vel']*M['dur']; k = int(M['apoyo']*N); pt = F[:k+1, 1, 2]+L*np.arange(k+1)/N # la punta del pie, en el mundo, no debe moverse mientras apoya
        print(f"  {nom}: falta de pierna {corto*100:.1f} cm; la bola del pie patina {np.ptp(pt[int(.12*N):k])*100:.1f} cm; altura mínima de la punta {F[:, 1, 1].min():.3f} (reposo {P0['punta.L'][1]:.3f})")
        def dato(a, tipo, mm=False):
            a = np.asarray(a, np.float32); bi.extend(b'\0'*(-len(bi) % 4)); j['bufferViews'].append({'buffer': 0, 'byteOffset': len(bi), 'byteLength': a.nbytes}); bi.extend(a.tobytes()); x = {'bufferView': len(j['bufferViews'])-1, 'componentType': 5126, 'count': len(a), 'type': tipo}
            if mm: x['min'], x['max'] = [float(a.min())], [float(a.max())]
            j['accessors'].append(x); return len(j['accessors'])-1
        t = dato(np.linspace(0, M['dur'], N+1), 'SCALAR', True); sa = []; ch = []
        def pista(k, ruta_, v, tipo): sa.append({'input': t, 'interpolation': 'LINEAR', 'output': dato(v, tipo)}); ch.append({'sampler': len(sa)-1, 'target': {'node': id_[k], 'path': ruta_}})
        pista('pelvis', 'translation', T, 'VEC3'); [pista(k, 'rotation', Q[k], 'VEC4') for k in H]
        i = [a['name'] for a in j['animations']].index(nom); j['animations'][i] = {'name': nom, 'channels': ch, 'samplers': sa}
    for nom, dur in SALTO.items():
        Q = {k: [] for k in H}; T = []
        for i in range(N+1):
            u = i/N; D = {None: np.eye(3)}; P = {}; tp, tor, pies_c, br_c, cl_c = pose_aire(nom, u, a0)
            if nom == 'aterrizar': tp = tp.copy(); tp[1] -= max(0., .916-(l1+l2))*.5
            meta = {l: (np.array([P0['pie.'+l][0]*(.86 if nom != 'aterrizar' else .95), pies_c[l][1], pies_c[l][0]]), pies_c[l][2]) for l in ('L', 'R')}
            for k in orden:
                p = padre(k); l = k[-1]; sg = 1 if l == 'L' else -1; A = D[p]; P[k] = P[p]+A@(P0[k]-P0[p]) if p else P0[k]+tp
                if k in tor: D[k] = A@tor[k]
                elif k.startswith('clavicula'): D[k] = A@euler(0, -sg*cl_c[l]*.5, sg*cl_c[l])
                elif k.startswith('muslo'):
                    v = meta[l][0]-P[k]; d = np.linalg.norm(v); m = (l1+l2)*.995; d = min(d, m); e = u_(v); c = (l1*l1+d*d-l2*l2)/(2*l1*d); q = np.array([sg*.08, 0, 1.]); q = u_(q-e*(q@e)); rod = P[k]+e*l1*c+q*l1*math.sqrt(max(0, 1-c*c)); D['tob'+l] = P[k]+e*d; D['rod'+l] = rod; D[k] = lleva(A@hijo(k, 'pantorrilla.'+l), u_(rod-P[k]))@A
                elif k.startswith('pantorrilla'): D[k] = lleva(A@hijo(k, 'pie.'+l), u_(D['tob'+l]-P[k]))@A
                elif k.startswith('pie'): D[k] = giro('y', sg*6)@giro('x', -meta[l][1])
                elif k.startswith('punta'): g = meta[l][1]; D[k] = giro('y', sg*6)@giro('x', -g if nom != 'aterrizar' else 0.)
                elif k.startswith('hombro'): a, _, ab, _ = br_c[l]; D['an'+l] = a; D[k] = lleva(A@hijo(k, 'antebrazo.'+l), u_([sg*ab, -math.cos(rad(a)), math.sin(rad(a))]))@A
                elif k.startswith('antebrazo'): a0_, cd, _, lt = br_c[l]; a = a0_+cd; D['fa'+l] = a; D[k] = lleva(A@hijo(k, 'mano.'+l), u_([sg*lt, -math.cos(rad(a)), math.sin(rad(a))]))@A
                elif k.startswith('mano'):
                    a = rad(D['fa'+l]-8); y = u_([sg*-.04, -math.cos(a), math.sin(a)]); z = np.array([sg*-.25, math.sin(a), math.cos(a)]); z = u_(z-y*(z@y)); D[k] = np.stack([np.cross(y, z), y, z], 1)@G0[k].T
                else: D[k] = A
                if k in Q:
                    q = m2q((D[p]@G0[p]).T@D[k]@G0[k] if p else D[k]@G0[k]); q = -q if Q[k] and Q[k][-1]@q < 0 else q; Q[k].append(q)
            T.append(P['pelvis'])
        def dato2(a, tipo, mm=False):
            a = np.asarray(a, np.float32); bi.extend(b'\0'*(-len(bi) % 4)); j['bufferViews'].append({'buffer': 0, 'byteOffset': len(bi), 'byteLength': a.nbytes}); bi.extend(a.tobytes()); x = {'bufferView': len(j['bufferViews'])-1, 'componentType': 5126, 'count': len(a), 'type': tipo}
            if mm: x['min'], x['max'] = [float(a.min())], [float(a.max())]
            j['accessors'].append(x); return len(j['accessors'])-1
        t = dato2(np.linspace(0, dur, N+1), 'SCALAR', True); sa = []; ch = []
        def pista2(k, ruta_, v, tipo): sa.append({'input': t, 'interpolation': 'LINEAR', 'output': dato2(v, tipo)}); ch.append({'sampler': len(sa)-1, 'target': {'node': id_[k], 'path': ruta_}})
        pista2('pelvis', 'translation', T, 'VEC3'); [pista2(k, 'rotation', Q[k], 'VEC4') for k in H]
        noms = [a['name'] for a in j['animations']]
        if nom in noms: j['animations'][noms.index(nom)] = {'name': nom, 'channels': ch, 'samplers': sa}
        else: j['animations'].append({'name': nom, 'channels': ch, 'samplers': sa})
        print(f"  {nom}: {dur:.2f} s ({len(ch)} pistas)")
    bi.extend(b'\0'*(-len(bi) % 4)); j['buffers'][0]['byteLength'] = len(bi); t = json.dumps(j, separators=(',', ':')).encode(); t += b' '*(-len(t) % 4)
    open(ruta, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28+len(t)+len(bi))+struct.pack('<I4s', len(t), b'JSON')+t+struct.pack('<I4s', len(bi), b'BIN\0')+bi)
if __name__ == '__main__':
    for g in ('hombre', 'mujer'): hacer(os.path.join(R, f'buzo_{g}.glb'))
