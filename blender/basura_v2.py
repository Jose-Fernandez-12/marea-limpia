"""Modelos de basura v2 (12 piezas) para Marea Limpia.
Pipeline estilizado de alta precision: geometria bmesh limpia + materiales procedurales/graficos
horneados en Cycles (Color + AO estilizado con tinte azul-violeta de comun.py) -> 1 malla, 1 material -> .glb.
Frente = -Y en Blender (+Z en Godot), Arriba = +Z en Blender (+Y en Godot). Unidades en metros.
Uso:
  blender -b -P blender/basura_v2.py -- botella
  blender -b -P blender/basura_v2.py -- all
"""
import sys, os, math, time, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
from comun import limpiar, exportar, guardar, foto, lin, srgb, AQUI, SALIDA, FOTOS


# ==============================================================================
# UTILIDADES DE CONSTRUCCION DE MALLA LIMPIA (BMESH)
# ==============================================================================

def _new_obj(name, bm, mat=None, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def _ensure_uv(bm):
    uv = bm.loops.layers.uv.get('UVMap')
    if uv is None:
        uv = bm.loops.layers.uv.new('UVMap')
    return uv


def make_lathe(name, profile, segs=24, mat=None, cap_bot=True, cap_top=True,
               deform=None, uv_v_mode='index', smooth=True):
    """Revolucion suave a partir de lista de (r, z). deform(x, y, z, a, t) -> (x, y, z)."""
    bm = bmesh.new()
    uv = _ensure_uv(bm)
    n_rings = len(profile)
    zs = [p[1] for p in profile]
    zmin, zmax = min(zs), max(zs)
    dz = max(zmax - zmin, 1e-5)
    rings = []
    for ri, (r, z) in enumerate(profile):
        t = ri / max(n_rings - 1, 1) if uv_v_mode == 'index' else (z - zmin) / dz
        ring = []
        for si in range(segs):
            a = si * 2.0 * math.pi / segs
            x = r * math.cos(a)
            y = r * math.sin(a)
            zz = z
            if deform is not None:
                x, y, zz = deform(x, y, zz, a, t)
            ring.append(bm.verts.new((x, y, zz)))
        rings.append((ring, t))

    for ri in range(n_rings - 1):
        r0, t0 = rings[ri]
        r1, t1 = rings[ri + 1]
        for si in range(segs):
            sn = (si + 1) % segs
            u0 = si / segs
            u1 = (si + 1) / segs
            f = bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
            f.loops[0][uv].uv = (u0, t0)
            f.loops[1][uv].uv = (u1, t0)
            f.loops[2][uv].uv = (u1, t1)
            f.loops[3][uv].uv = (u0, t1)

    if cap_bot and profile[0][0] > 1e-4:
        r0, t0 = rings[0]
        cx = sum(v.co.x for v in r0) / segs
        cy = sum(v.co.y for v in r0) / segs
        cz = sum(v.co.z for v in r0) / segs
        c = bm.verts.new((cx, cy, cz))
        for si in range(segs):
            sn = (si + 1) % segs
            f = bm.faces.new((r0[sn], r0[si], c))
            for l in f.loops:
                l[uv].uv = (0.5, 0.0)
    if cap_top and profile[-1][0] > 1e-4:
        r1, t1 = rings[-1]
        cx = sum(v.co.x for v in r1) / segs
        cy = sum(v.co.y for v in r1) / segs
        cz = sum(v.co.z for v in r1) / segs
        c = bm.verts.new((cx, cy, cz))
        for si in range(segs):
            sn = (si + 1) % segs
            f = bm.faces.new((r1[si], r1[sn], c))
            for l in f.loops:
                l[uv].uv = (0.5, 1.0)
    return _new_obj(name, bm, mat, smooth)


def make_bevel_box(name, center, half_size, bevel=0.04, segs=2, rot_deg=(0, 0, 0),
                   mat=None, uv_box=True, deform=None, subdiv=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    for v in bm.verts:
        v.co.x *= half_size[0]
        v.co.y *= half_size[1]
        v.co.z *= half_size[2]
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs,
                        profile=0.5, affect='EDGES', clamp_overlap=True)
    if subdiv > 0:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=subdiv, use_grid_fill=True)
    if deform is not None:
        for v in bm.verts:
            nx, ny, nz = deform(v.co.x, v.co.y, v.co.z)
            v.co = Vector((nx, ny, nz))
    uv = _ensure_uv(bm)
    if uv_box:
        hx, hy, hz = [max(h, 1e-4) for h in half_size]
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for l in f.loops:
                co = l.vert.co
                if ay >= ax and ay >= az:
                    u = (co.x / hx) * 0.5 + 0.5
                    v_ = (co.z / hz) * 0.5 + 0.5
                elif ax >= ay and ax >= az:
                    u = (co.y / hy) * 0.5 + 0.5
                    v_ = (co.z / hz) * 0.5 + 0.5
                else:
                    u = (co.x / hx) * 0.5 + 0.5
                    v_ = (co.y / hy) * 0.5 + 0.5
                l[uv].uv = (u, v_)
    R = Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    T = Matrix.Translation(center)
    bmesh.ops.transform(bm, matrix=T @ R, verts=bm.verts)
    return _new_obj(name, bm, mat, True)


def make_cyl(name, center, r, h, segs=18, bevel=0.0, rot_deg=(0, 0, 0), mat=None, r_top=None):
    bm = bmesh.new()
    rt = r if r_top is None else r_top
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r, radius2=rt, depth=h)
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=2,
                        profile=0.5, affect='EDGES', clamp_overlap=True)
    uv = _ensure_uv(bm)
    for f in bm.faces:
        for l in f.loops:
            co = l.vert.co
            a = math.atan2(co.y, co.x) / (2 * math.pi) + 0.5
            v_ = (co.z / max(h, 1e-4)) + 0.5
            l[uv].uv = (a, v_)
    R = Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ R, verts=bm.verts)
    return _new_obj(name, bm, mat, True)


def make_sphere(name, center, radii, u_segs=14, v_segs=10, rot_deg=(0, 0, 0), mat=None, deform=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0)
    rx, ry, rz = radii if hasattr(radii, '__len__') else (radii,) * 3
    for v in bm.verts:
        v.co = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))
        if deform is not None:
            v.co = Vector(deform(v.co.x, v.co.y, v.co.z))
    uv = _ensure_uv(bm)
    for f in bm.faces:
        for l in f.loops:
            co = l.vert.co
            l[uv].uv = (math.atan2(co.y, co.x) / (2 * math.pi) + 0.5, co.z / max(rz * 2, 1e-4) + 0.5)
    R = Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ R, verts=bm.verts)
    return _new_obj(name, bm, mat, True)


def _catmull_rom(pts, subs=4, closed=False):
    P = [np.array(p, dtype=np.float64) for p in pts]
    if len(P) < 2:
        return P
    if closed:
        n = len(P)
        out = []
        for i in range(n):
            p0, p1, p2, p3 = P[(i - 1) % n], P[i], P[(i + 1) % n], P[(i + 2) % n]
            for s in range(subs):
                t = s / subs
                q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                           (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
                out.append(q)
        return out
    E = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(E) - 2):
        p0, p1, p2, p3 = E[i - 1], E[i], E[i + 1], E[i + 2]
        for s in range(subs):
            t = s / subs
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                       (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            out.append(q)
    out.append(P[-1])
    return out


def make_tube(name, pts, rad=0.04, segs=8, subs=4, closed=False, mat=None,
              flat=(1.0, 1.0), cap=True, twist=0.0):
    """Tubo barrido suave con marco Bishop (sin torsiones raras). rad puede ser escalar o lista."""
    if hasattr(rad, '__len__'):
        P4 = [list(p) + [float(r)] for p, r in zip(pts, rad)]
        S4 = _catmull_rom(P4, subs=subs, closed=closed)
        S = [Vector(q[:3]) for q in S4]
        R = [max(float(q[3]), 0.002) for q in S4]
    else:
        S3 = _catmull_rom(pts, subs=subs, closed=closed)
        S = [Vector(q) for q in S3]
        R = [float(rad)] * len(S)

    n = len(S)
    tangents = []
    for i in range(n):
        if closed:
            t = S[(i + 1) % n] - S[(i - 1) % n]
        elif i == 0:
            t = S[1] - S[0]
        elif i == n - 1:
            t = S[-1] - S[-2]
        else:
            t = S[i + 1] - S[i - 1]
        if t.length < 1e-6:
            t = Vector((0, 0, 1))
        tangents.append(t.normalized())

    # Marco inicial
    ref = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.92 else Vector((1, 0, 0))
    N0 = tangents[0].cross(ref).normalized()
    B0 = tangents[0].cross(N0).normalized()
    frames = [(N0, B0)]
    for i in range(1, n):
        t_prev, t_cur = tangents[i - 1], tangents[i]
        axis = t_prev.cross(t_cur)
        if axis.length > 1e-6:
            ang = math.acos(max(-1.0, min(1.0, t_prev.dot(t_cur))))
            rot_m = Matrix.Rotation(ang, 3, axis.normalized())
            Ni = (rot_m @ frames[-1][0]).normalized()
        else:
            Ni = frames[-1][0].copy()
        Bi = t_cur.cross(Ni).normalized()
        Ni = Bi.cross(t_cur).normalized()
        frames.append((Ni, Bi))

    if closed and n > 2:
        # Cierre suave del marco para lazos cerrados
        t_last, t_first = tangents[-1], tangents[0]
        axis = t_last.cross(t_first)
        Nf = frames[-1][0]
        if axis.length > 1e-6:
            ang = math.acos(max(-1.0, min(1.0, t_last.dot(t_first))))
            Nf = (Matrix.Rotation(ang, 3, axis.normalized()) @ Nf).normalized()
        dot_c = max(-1.0, min(1.0, Nf.dot(frames[0][0])))
        err = math.acos(dot_c)
        if Nf.cross(frames[0][0]).dot(t_first) < 0:
            err = -err
        for i in range(n):
            a = err * (i / n)
            Ni, Bi = frames[i]
            ca, sa = math.cos(a), math.sin(a)
            frames[i] = (Ni * ca + Bi * sa, -Ni * sa + Bi * ca)

    bm = bmesh.new()
    uv = _ensure_uv(bm)
    rings = []
    for i in range(n):
        Ni, Bi = frames[i]
        tw = twist * (i / max(n - 1, 1))
        ring = []
        for s in range(segs):
            a = s * 2.0 * math.pi / segs + tw
            pt = S[i] + (Ni * (math.cos(a) * flat[0]) + Bi * (math.sin(a) * flat[1])) * R[i]
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    end_i = n if closed else n - 1
    for i in range(end_i):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        v0 = i / max(end_i, 1)
        v1 = (i + 1) / max(end_i, 1)
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.loops[0][uv].uv = (s / segs, v0)
            f.loops[1][uv].uv = ((s + 1) / segs, v0)
            f.loops[2][uv].uv = ((s + 1) / segs, v1)
            f.loops[3][uv].uv = (s / segs, v1)

    if cap and not closed:
        c0 = bm.verts.new(S[0])
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[0][sn], rings[0][s], c0))
            for l in f.loops:
                l[uv].uv = (0.5, 0.0)
        c1 = bm.verts.new(S[-1])
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[-1][s], rings[-1][sn], c1))
            for l in f.loops:
                l[uv].uv = (0.5, 1.0)
    return _new_obj(name, bm, mat, True)


def make_torus(name, center, R, r, maj_segs=24, min_segs=10, rot_deg=(0, 0, 0),
               scale=(1, 1, 1), mat=None, deform=None):
    bm = bmesh.new()
    uv = _ensure_uv(bm)
    rings = []
    for i in range(maj_segs):
        a = i * 2.0 * math.pi / maj_segs
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(min_segs):
            b = j * 2.0 * math.pi / min_segs
            cb, sb = math.cos(b), math.sin(b)
            rad = R + r * cb
            x = rad * ca * scale[0]
            y = rad * sa * scale[1]
            z = r * sb * scale[2]
            if deform is not None:
                x, y, z = deform(x, y, z, a, b)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for i in range(maj_segs):
        r0 = rings[i]
        r1 = rings[(i + 1) % maj_segs]
        for j in range(min_segs):
            jn = (j + 1) % min_segs
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.loops[0][uv].uv = (i / maj_segs, j / min_segs)
            f.loops[1][uv].uv = ((i + 1) / maj_segs, j / min_segs)
            f.loops[2][uv].uv = ((i + 1) / maj_segs, (j + 1) / min_segs)
            f.loops[3][uv].uv = (i / maj_segs, (j + 1) / min_segs)
    Rm = Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ Rm, verts=bm.verts)
    return _new_obj(name, bm, mat, True)


def make_barnacles(prefix, positions, mat_shell, mat_hole):
    """Grupo de percebes 3D conicos con abertura oscura arriba."""
    objs = []
    for idx, (pos, nrm, sc) in enumerate(positions):
        n = Vector(nrm).normalized()
        q = Vector((0, 0, 1)).rotation_difference(n)
        rot_d = [math.degrees(a) for a in q.to_euler('XYZ')]
        bm = bmesh.new()
        uv = _ensure_uv(bm)
        segs = 7
        rings_spec = [(sc * 1.0, 0.0), (sc * 0.85, sc * 0.55), (sc * 0.45, sc * 1.05),
                      (sc * 0.30, sc * 0.95)]
        rings = []
        for ri, (rr, zz) in enumerate(rings_spec):
            ring = []
            for s in range(segs):
                a = s * 2.0 * math.pi / segs + idx * 0.7
                w = 1.0 + 0.14 * math.sin(a * 5 + idx)
                ring.append(bm.verts.new((rr * w * math.cos(a), rr * w * math.sin(a), zz)))
            rings.append(ring)
        for ri in range(len(rings) - 1):
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm.faces.new((rings[ri][s], rings[ri][sn], rings[ri + 1][sn], rings[ri + 1][s]))
                for l in f.loops:
                    l[uv].uv = (0.5, ri / 3.0)
        c = bm.verts.new((0, 0, sc * 0.68))
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[-1][s], rings[-1][sn], c))
            for l in f.loops:
                l[uv].uv = (0.5, 1.0)
        Rm = q.to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation(pos) @ Rm, verts=bm.verts)
        objs.append(_new_obj(f'{prefix}_{idx}', bm, mat_shell, True))
        # Punto oscuro del centro
        objs.append(make_sphere(f'{prefix}_h_{idx}', Vector(pos) + n * (sc * 0.75),
                                (sc * 0.28, sc * 0.28, sc * 0.14), 6, 4, rot_d, mat_hole))
    return objs


# ==============================================================================
# MATERIALES ESTILIZADOS (CYCLES NODES + IMAGENES NUMPY NITIDAS)
# ==============================================================================

def _rgba_lin(hex_col):
    c = lin(hex_col)
    return (float(c[0]), float(c[1]), float(c[2]), 1.0)


def img_from_srgb(name, arr_srgb):
    """arr_srgb: (H, W, 3) float32 en [0, 1] sRGB -> bpy.data.images (con y=0 abajo)."""
    h, w = arr_srgb.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.colorspace_settings.name = 'sRGB'
    rgba = np.concatenate([np.clip(arr_srgb, 0, 1).astype(np.float32),
                           np.ones((h, w, 1), np.float32)], axis=-1)
    im.pixels.foreach_set(rgba.ravel())
    im.pack()
    return im


def mat_stylized(name, hex_col, var_hex=None, scale=6.0, var_amt=0.22,
                 top_lift=0.14, grime_hex=None, grime_scale=4.0, grime_thr=0.62,
                 stripes=None, glossy_fake=0.0):
    """Material estilizado pintado para hornear en EMIT (con variacion organica y luz cenital)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    n.clear()

    tc = n.new('ShaderNodeTexCoord')
    geom = n.new('ShaderNodeNewGeometry')

    c_base = _rgba_lin(hex_col)
    if var_hex is None:
        arr = lin(hex_col) * 0.78
        c_var = (float(arr[0]), float(arr[1]), float(arr[2]), 1.0)
    else:
        c_var = _rgba_lin(var_hex)

    ns = n.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = scale
    ns.inputs['Detail'].default_value = 4.0
    ns.inputs['Roughness'].default_value = 0.6
    l.new(tc.outputs['Object'], ns.inputs['Vector'])

    mix1 = n.new('ShaderNodeMix')
    mix1.data_type = 'RGBA'
    mix1.inputs['A'].default_value = c_base
    mix1.inputs['B'].default_value = c_var
    mul_v = n.new('ShaderNodeMath')
    mul_v.operation = 'MULTIPLY'
    mul_v.inputs[1].default_value = var_amt
    l.new(ns.outputs['Fac'], mul_v.inputs[0])
    l.new(mul_v.outputs[0], mix1.inputs['Factor'])
    cur = mix1.outputs['Result']

    # Manchas opcionales (oxido / algas / mugre)
    if grime_hex is not None:
        ns2 = n.new('ShaderNodeTexNoise')
        ns2.inputs['Scale'].default_value = grime_scale
        ns2.inputs['Detail'].default_value = 5.0
        ns2.inputs['Roughness'].default_value = 0.68
        l.new(tc.outputs['Object'], ns2.inputs['Vector'])
        mr = n.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = grime_thr
        mr.inputs['From Max'].default_value = min(0.98, grime_thr + 0.14)
        l.new(ns2.outputs['Fac'], mr.inputs['Value'])
        mix_g = n.new('ShaderNodeMix')
        mix_g.data_type = 'RGBA'
        mix_g.inputs['B'].default_value = _rgba_lin(grime_hex)
        l.new(mr.outputs['Result'], mix_g.inputs['Factor'])
        l.new(cur, mix_g.inputs['A'])
        cur = mix_g.outputs['Result']

    # Sutil gradiente de luz cenital + volumen (como comun.py N[:, 2])
    sep = n.new('ShaderNodeSeparateXYZ')
    l.new(geom.outputs['Normal'], sep.inputs['Vector'])
    mr_z = n.new('ShaderNodeMapRange')
    mr_z.inputs['From Min'].default_value = -0.8
    mr_z.inputs['From Max'].default_value = 0.9
    mr_z.inputs['To Min'].default_value = 1.0 - top_lift * 0.65
    mr_z.inputs['To Max'].default_value = 1.0 + top_lift
    l.new(sep.outputs['Z'], mr_z.inputs['Value'])

    mul_z = n.new('ShaderNodeMix')
    mul_z.data_type = 'RGBA'
    mul_z.blend_type = 'MULTIPLY'
    mul_z.inputs['Factor'].default_value = 1.0
    l.new(cur, mul_z.inputs['A'])
    l.new(mr_z.outputs['Result'], mul_z.inputs['B'])
    cur = mul_z.outputs['Result']

    # Brillo especular estilizado horneado para plastico/vidrio (bandas suaves)
    if glossy_fake > 0.0:
        sep_n = n.new('ShaderNodeSeparateXYZ')
        l.new(geom.outputs['Normal'], sep_n.inputs['Vector'])
        # Dos brillos direccionales fijos (estilo cristal/plastico caricatura)
        dot_n = n.new('ShaderNodeVectorMath')
        dot_n.operation = 'DOT_PRODUCT'
        dot_n.inputs[1].default_value = (0.55, -0.68, 0.48)
        l.new(geom.outputs['Normal'], dot_n.inputs[0])
        mr_s = n.new('ShaderNodeMapRange')
        mr_s.inputs['From Min'].default_value = 0.72
        mr_s.inputs['From Max'].default_value = 0.94
        l.new(dot_n.outputs['Value'], mr_s.inputs['Value'])
        mix_s = n.new('ShaderNodeMix')
        mix_s.data_type = 'RGBA'
        mix_s.inputs['B'].default_value = (0.95, 0.99, 1.0, 1.0)
        mul_s = n.new('ShaderNodeMath')
        mul_s.operation = 'MULTIPLY'
        mul_s.inputs[1].default_value = glossy_fake
        l.new(mr_s.outputs['Result'], mul_s.inputs[0])
        l.new(mul_s.outputs[0], mix_s.inputs['Factor'])
        l.new(cur, mix_s.inputs['A'])
        cur = mix_s.outputs['Result']

    em = n.new('ShaderNodeEmission')
    em.name = 'COLOR_EMIT'
    l.new(cur, em.inputs['Color'])
    out = n.new('ShaderNodeOutputMaterial')
    out.name = 'OUT'
    l.new(em.outputs[0], out.inputs['Surface'])
    return m


def mat_image_uv(name, img, top_lift=0.10, grime_hex=None, grime_scale=5.0,
                 grime_thr=0.70, glossy_fake=0.0):
    """Material que lee una textura 2D nitida por UVMap (antes del horneado unificado)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    n.clear()

    uvm = n.new('ShaderNodeUVMap')
    uvm.uv_map = 'UVMap'
    tex = n.new('ShaderNodeTexImage')
    tex.image = img
    tex.extension = 'REPEAT'
    l.new(uvm.outputs['UV'], tex.inputs['Vector'])
    cur = tex.outputs['Color']

    tc = n.new('ShaderNodeTexCoord')
    geom = n.new('ShaderNodeNewGeometry')

    if grime_hex is not None:
        ns = n.new('ShaderNodeTexNoise')
        ns.inputs['Scale'].default_value = grime_scale
        ns.inputs['Detail'].default_value = 5.0
        ns.inputs['Roughness'].default_value = 0.65
        l.new(tc.outputs['Object'], ns.inputs['Vector'])
        mr = n.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = grime_thr
        mr.inputs['From Max'].default_value = min(0.98, grime_thr + 0.12)
        l.new(ns.outputs['Fac'], mr.inputs['Value'])
        mix_g = n.new('ShaderNodeMix')
        mix_g.data_type = 'RGBA'
        mix_g.inputs['B'].default_value = _rgba_lin(grime_hex)
        l.new(mr.outputs['Result'], mix_g.inputs['Factor'])
        l.new(cur, mix_g.inputs['A'])
        cur = mix_g.outputs['Result']

    sep = n.new('ShaderNodeSeparateXYZ')
    l.new(geom.outputs['Normal'], sep.inputs['Vector'])
    mr_z = n.new('ShaderNodeMapRange')
    mr_z.inputs['From Min'].default_value = -0.8
    mr_z.inputs['From Max'].default_value = 0.9
    mr_z.inputs['To Min'].default_value = 1.0 - top_lift * 0.6
    mr_z.inputs['To Max'].default_value = 1.0 + top_lift
    l.new(sep.outputs['Z'], mr_z.inputs['Value'])

    mul_z = n.new('ShaderNodeMix')
    mul_z.data_type = 'RGBA'
    mul_z.blend_type = 'MULTIPLY'
    mul_z.inputs['Factor'].default_value = 1.0
    l.new(cur, mul_z.inputs['A'])
    l.new(mr_z.outputs['Result'], mul_z.inputs['B'])
    cur = mul_z.outputs['Result']

    if glossy_fake > 0.0:
        dot_n = n.new('ShaderNodeVectorMath')
        dot_n.operation = 'DOT_PRODUCT'
        dot_n.inputs[1].default_value = (0.55, -0.68, 0.48)
        l.new(geom.outputs['Normal'], dot_n.inputs[0])
        mr_s = n.new('ShaderNodeMapRange')
        mr_s.inputs['From Min'].default_value = 0.72
        mr_s.inputs['From Max'].default_value = 0.93
        l.new(dot_n.outputs['Value'], mr_s.inputs['Value'])
        mix_s = n.new('ShaderNodeMix')
        mix_s.data_type = 'RGBA'
        mix_s.inputs['B'].default_value = (0.96, 0.99, 1.0, 1.0)
        mul_s = n.new('ShaderNodeMath')
        mul_s.operation = 'MULTIPLY'
        mul_s.inputs[1].default_value = glossy_fake
        l.new(mr_s.outputs['Result'], mul_s.inputs[0])
        l.new(mul_s.outputs[0], mix_s.inputs['Factor'])
        l.new(cur, mix_s.inputs['A'])
        cur = mix_s.outputs['Result']

    em = n.new('ShaderNodeEmission')
    em.name = 'COLOR_EMIT'
    l.new(cur, em.inputs['Color'])
    out = n.new('ShaderNodeOutputMaterial')
    out.name = 'OUT'
    l.new(em.outputs[0], out.inputs['Surface'])
    return m


# ==============================================================================
# PIPELINE UNIFICADO: UNIR -> UV -> HORNEAR (EMIT + AO) -> 1 MATERIAL -> GLB
# ==============================================================================

def _hex_rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255.0


def _smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def finalizar_y_hornear(nom, objs, tex=512, rug=0.45, ao=0.52, ao_dist=0.35,
                        max_tris=1800, min_tris=700, vistas=((35, 16), (145, 12), (240, 22)),
                        zoom=1.08, tam=360, centrar=True):
    """Une todas las piezas en 1 objeto, hornea color+AO a 1 textura sRGB empaquetada,
    verifica presupuesto de triangulos, exporta .glb, .blend y vista previa."""
    t0 = time.time()
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = nom
    obj.data.name = nom
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Centrar en origen si se solicita (basura centrada para rotar/flotar bien)
    if centrar:
        verts = np.array([v.co for v in obj.data.vertices], np.float32)
        mid = (verts.min(0) + verts.max(0)) * 0.5
        for v in obj.data.vertices:
            v.co -= Vector(mid)
        obj.data.update()

    # Verificar numero de triangulos
    tris_raw = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if tris_raw > max_tris:
        dec = obj.modifiers.new('Decimate', 'DECIMATE')
        dec.ratio = max(0.25, (max_tris * 0.94) / max(tris_raw, 1))
        bpy.ops.object.modifier_apply(modifier='Decimate')

    # Garantizar UVMap original y crear BakeUV limpio
    if not obj.data.uv_layers:
        obj.data.uv_layers.new(name='UVMap')
    orig_uv = obj.data.uv_layers[0].name
    bake_uv = obj.data.uv_layers.new(name='BakeUV')
    obj.data.uv_layers.active = bake_uv
    bake_uv.active_render = True

    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.012)
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.data.shade_smooth()

    # Preparar horneado Cycles
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.use_denoising = False
    r = s.render.bake
    r.use_selected_to_active = False
    r.margin = 12
    r.margin_type = 'EXTEND'

    img_col = bpy.data.images.new(f'_bk_col_{nom}', tex, tex, float_buffer=True, alpha=True)
    img_ao = bpy.data.images.new(f'_bk_ao_{nom}', tex, tex, float_buffer=True, alpha=True)
    img_ao.colorspace_settings.name = 'Non-Color'

    # 1) Pass EMIT (Color estilizado)
    bake_nodes = []
    for slot in obj.material_slots:
        m = slot.material
        if m is None:
            continue
        nt = m.node_tree
        ti = nt.nodes.new('ShaderNodeTexImage')
        ti.image = img_col
        nt.nodes.active = ti
        bake_nodes.append((m, ti))

    s.cycles.samples = 4
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type='EMIT')
    col_px = np.array(img_col.pixels[:], np.float32).reshape(-1, 4)

    # 2) Pass AO usando ShaderNodeAmbientOcclusion conectado a Emission (rapido y controlable!)
    for m, ti in bake_nodes:
        nt = m.node_tree
        n, l = nt.nodes, nt.links
        ao_n = n.new('ShaderNodeAmbientOcclusion')
        ao_n.samples = 16
        ao_n.only_local = True
        ao_n.inputs['Distance'].default_value = ao_dist
        em_ao = n.new('ShaderNodeEmission')
        out = n.get('OUT') or [x for x in n if x.type == 'OUTPUT_MATERIAL'][0]
        l.new(ao_n.outputs['AO'], em_ao.inputs['Color'])
        l.new(em_ao.outputs[0], out.inputs['Surface'])
        ti.image = img_ao
        n.active = ti

    s.cycles.samples = 8
    bpy.ops.object.bake(type='EMIT')
    ao_px = np.array(img_ao.pixels[:], np.float32).reshape(-1, 4)

    # Componer color final con tinte estilizado de comun.py
    c = np.clip(col_px[:, :3], 0.0, 1.0)
    o = np.clip(ao_px[:, :1], 0.0, 1.0)
    alpha = col_px[:, 3]
    hueco = (alpha < 0.01).reshape(tex, tex)
    if hueco.any():
        C = c.reshape(tex, tex, 3)
        O = o.reshape(tex, tex, 1)
        for _ in range(16):
            if not hueco.any():
                break
            su = np.zeros_like(C); so_ = np.zeros_like(O); ct = np.zeros((tex, tex, 1), np.float32)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                v = np.roll(~hueco, (dx, dy), (0, 1))[..., None]
                su += np.roll(C, (dx, dy), (0, 1)) * v
                so_ += np.roll(O, (dx, dy), (0, 1)) * v
                ct += v
            mk = hueco & (ct[..., 0] > 0)
            C[mk] = (su / np.maximum(ct, 1.0))[mk]
            O[mk] = (so_ / np.maximum(ct, 1.0))[mk]
            hueco &= ~mk
        c = C.reshape(-1, 3)
        o = O.reshape(-1, 1)

    tinte = (c ** 1.35) * np.array([0.62, 0.60, 0.78], np.float32)
    c_final = np.clip(c * (1.0 - ao * (1.0 - o)) + tinte * ao * (1.0 - o) * 0.6, 0.0, 1.0)
    c_srgb = srgb(c_final)

    # Crear textura empaquetada final y unico material Principled BSDF
    final_img = bpy.data.images.new(f'{nom}_color', tex, tex, alpha=False)
    final_img.colorspace_settings.name = 'sRGB'
    final_img.file_format = 'PNG'
    final_img.pixels.foreach_set(
        np.concatenate([c_srgb, np.ones((len(c_srgb), 1), np.float32)], axis=1).astype(np.float32).ravel()
    )
    final_img.pack()

    # Dejar solo el UV horneado como UVMap
    if orig_uv in obj.data.uv_layers and orig_uv != bake_uv.name:
        obj.data.uv_layers.remove(obj.data.uv_layers[orig_uv])
    bake_uv.name = 'UVMap'

    mat_final = bpy.data.materials.new(nom)
    mat_final.use_nodes = True
    nt = mat_final.node_tree
    n, l = nt.nodes, nt.links
    bsdf = [x for x in n if x.type == 'BSDF_PRINCIPLED'][0]
    bsdf.inputs['Roughness'].default_value = rug
    ti = n.new('ShaderNodeTexImage')
    ti.image = final_img
    l.new(ti.outputs['Color'], bsdf.inputs['Base Color'])

    obj.data.materials.clear()
    obj.data.materials.append(mat_final)

    # Limpiar imagenes y materiales temporales
    for im in list(bpy.data.images):
        if im.name != final_img.name:
            bpy.data.images.remove(im)
    for m in list(bpy.data.materials):
        if m.name != mat_final.name:
            bpy.data.materials.remove(m)

    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    V = np.array([v.co for v in obj.data.vertices], np.float32)
    lo, hi = V.min(0), V.max(0)
    sz = hi - lo
    print(f'>> [BASURA] {nom}: tris={tris} (raw {tris_raw}), '
          f'godot_size=({sz[0]:.2f}x{sz[2]:.2f}x{sz[1]:.2f}m), '
          f'godot_y=({lo[2]:.2f}..{hi[2]:.2f}), {time.time() - t0:.1f}s', flush=True)

    exportar(nom, obj)
    guardar(nom)
    foto(nom, vistas=vistas, zoom=zoom, tam=tam)
    return obj


# ==============================================================================
# 12 MODELOS DE BASURA (6 MEJORADOS + 6 NUEVOS)
# ==============================================================================

def _tex_botella_label():
    """Etiqueta nitida para botella plastica: blanca con ondas azul cobalto y gotas."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#f6fcff'), (H, W, 3)).copy()
    # Borde superior e inferior turquesa
    top_b = _smoothstep(0.84, 0.87, v)
    bot_b = 1.0 - _smoothstep(0.11, 0.14, v)
    img = img * (1 - top_b[..., None]) + _hex_rgb('#19a8d8') * top_b[..., None]
    img = img * (1 - bot_b[..., None]) + _hex_rgb('#19a8d8') * bot_b[..., None]
    # Banda ondulada azul cobalto + segunda onda celeste
    w1 = 0.48 + 0.13 * np.sin(u * 6.0 * math.pi)
    m1 = 1.0 - _smoothstep(0.08, 0.11, np.abs(v - w1))
    img = img * (1 - m1[..., None]) + _hex_rgb('#1d6ef0') * m1[..., None]
    w2 = 0.34 + 0.10 * np.sin(u * 6.0 * math.pi + 0.9)
    m2 = 1.0 - _smoothstep(0.04, 0.06, np.abs(v - w2))
    img = img * (1 - m2[..., None]) + _hex_rgb('#32d2f0') * m2[..., None]
    # Gota coral-roja llamativa al frente (u ~ 0.25 y 0.75)
    for uc in (0.25, 0.75):
        du = (u - uc) * 2.0
        dv = v - 0.62
        drop = 1.0 - _smoothstep(0.11, 0.13, np.hypot(du, dv * 0.85))
        img = img * (1 - drop[..., None]) + _hex_rgb('#ff5252') * drop[..., None]
        ring = (1.0 - _smoothstep(0.04, 0.055, np.hypot(du - 0.03, (dv - 0.04) * 0.85))) * drop
        img = img * (1 - ring[..., None]) + _hex_rgb('#ffffff') * ring[..., None]
    return img_from_srgb('lbl_botella', img)


def botella():
    """1. Botella de plastico aplastada estilo translucido con costillas, etiqueta nitida y tapa roja."""
    mat_pet = mat_stylized('pet', '#9ef0f7', '#58c9e0', scale=8.0, var_amt=0.35,
                           top_lift=0.22, glossy_fake=0.68)
    mat_lbl = mat_image_uv('lbl', _tex_botella_label(), top_lift=0.14, glossy_fake=0.35)
    mat_cap = mat_stylized('cap', '#ff3b3b', '#cc1e28', scale=14.0, var_amt=0.18,
                           top_lift=0.18, glossy_fake=0.35)
    mat_ring = mat_stylized('ring', '#ff645a', '#d62828', scale=12.0, var_amt=0.15, top_lift=0.14)

    # Perfil detallado: base petalo -> costillas -> cintura -> hombro -> cuello -> boquilla
    prof = [
        (0.06, -0.56), (0.17, -0.55), (0.215, -0.49), (0.210, -0.40),
        (0.198, -0.35), (0.215, -0.31), (0.198, -0.27), (0.212, -0.23),
        (0.205, -0.05), (0.205, 0.10),
        (0.215, 0.14), (0.198, 0.18), (0.212, 0.22),
        (0.190, 0.29), (0.145, 0.36), (0.095, 0.42),
        (0.082, 0.47), (0.094, 0.485), (0.080, 0.50), (0.075, 0.53)
    ]

    def crush(x, y, z, a, t):
        # 5 lobulos en la base PET
        if z < -0.43:
            k = max(0.0, (-0.43 - z) / 0.13)
            pet = 1.0 + 0.065 * k * math.cos(a * 5.0)
            x *= pet; y *= pet
        # Aplastamiento diagonal realista en el cuerpo medio
        dent = math.exp(-(((z + 0.06) / 0.24) ** 2))
        s = 1.0 - 0.36 * dent * (0.5 + 0.5 * math.cos(a * 2.0 - 0.6))
        # Hendidura de pulgar en un lado
        thumb = math.exp(-(((z - 0.04) / 0.16) ** 2 + ((a - 0.9) / 0.65) ** 2))
        x = x * s - 0.045 * thumb * math.cos(a)
        y = y * s - 0.045 * thumb * math.sin(a)
        # Leve curvatura por torsion
        x += 0.025 * math.sin(z * 4.5) * dent
        return x, y, z

    body = make_lathe('body', prof, segs=22, mat=mat_pet, deform=crush)

    # Etiqueta envolviendo la cintura aplastada (sin clipping en abolladura)
    lbl_prof = [(0.214, -0.22), (0.212, -0.14), (0.211, -0.05), (0.211, 0.03), (0.212, 0.10)]
    def crush_lbl(x, y, z, a, t):
        x, y, z = crush(x, y, z, a, t)
        return x * 1.09, y * 1.09, z
    lbl = make_lathe('lbl', lbl_prof, segs=22, mat=mat_lbl, cap_bot=False, cap_top=False,
                     deform=crush_lbl, uv_v_mode='z')

    # Tapa roja acanalada + anillo de seguridad
    cap_prof = [(0.088, 0.495), (0.098, 0.505), (0.098, 0.585), (0.086, 0.602), (0.04, 0.605)]
    def cap_rib(x, y, z, a, t):
        if 0.505 < z < 0.585:
            rr = 1.0 + 0.032 * math.sin(a * 18.0)
            x *= rr; y *= rr
        return x, y, z
    cap = make_lathe('cap', cap_prof, segs=20, mat=mat_cap, deform=cap_rib)
    collar = make_torus('collar', (0, 0, 0.482), 0.090, 0.015, maj_segs=18, min_segs=6, mat=mat_ring)

    finalizar_y_hornear('botella', [body, lbl, cap, collar], tex=512, rug=0.22, ao=0.42, ao_dist=0.22,
                        max_tris=1550)


def _tex_lata_label():
    """Etiqueta retro nitida de refresco tropical: turquesa, dorado, sol coral y franjas."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#ffd836'), (H, W, 3)).copy()
    # Banda inferior turquesa con borde ondulado y linea blanca nitida
    wave = 0.34 + 0.035 * np.sin(u * 4.0 * math.pi)
    m_teal = 1.0 - _smoothstep(wave - 0.012, wave + 0.012, v)
    img = img * (1 - m_teal[..., None]) + _hex_rgb('#14b8a6') * m_teal[..., None]
    m_wline = 1.0 - _smoothstep(0.018, 0.030, np.abs(v - wave))
    img = img * (1 - m_wline[..., None]) + _hex_rgb('#fffef5') * m_wline[..., None]
    # Franja superior coral-rojo delgada
    m_top = _smoothstep(0.84, 0.86, v)
    img = img * (1 - m_top[..., None]) + _hex_rgb('#ff5733') * m_top[..., None]
    m_top_w = 1.0 - _smoothstep(0.012, 0.022, np.abs(v - 0.835))
    img = img * (1 - m_top_w[..., None]) + _hex_rgb('#fffef5') * m_top_w[..., None]
    # Sol retro coral en frente (u=0.25) y dorso (u=0.75) con rayas horizontales retro
    for uc in (0.25, 0.75):
        du = (u - uc) * 2.15
        dv = v - 0.60
        r = np.hypot(du, dv)
        sun = 1.0 - _smoothstep(0.175, 0.19, r)
        # Borde blanco fino
        halo = (1.0 - _smoothstep(0.195, 0.21, r)) * (1.0 - sun)
        img = img * (1 - halo[..., None]) + _hex_rgb('#fffef5') * halo[..., None]
        img = img * (1 - sun[..., None]) + _hex_rgb('#ff5c33') * sun[..., None]
        # Rayitas retro dentro de la parte baja del sol
        slits = sun * (v < 0.57) * _smoothstep(0.55, 0.72, np.sin(v * 115.0))
        img = img * (1 - slits[..., None]) + _hex_rgb('#ffd836') * slits[..., None]
    return img_from_srgb('lbl_lata', img)


def lata():
    """2. Lata de refresco aplastada con bordes metalicos, hueco y anilla 3D real."""
    mat_lbl = mat_image_uv('can_lbl', _tex_lata_label(), top_lift=0.14, glossy_fake=0.40)
    mat_alu = mat_stylized('alu', '#dbe5ea', '#9fb0ba', scale=10.0, var_amt=0.20,
                           top_lift=0.20, glossy_fake=0.55)
    mat_hole = mat_stylized('hole', '#18242c', '#0e171c', scale=8.0, var_amt=0.10, top_lift=0.05)

    # Cuerpo pintado de la lata (entre hombros)
    body_prof = [
        (0.215, -0.32), (0.242, -0.27), (0.244, -0.15), (0.244, 0.0),
        (0.244, 0.14), (0.240, 0.26), (0.208, 0.325)
    ]

    def dent_can(x, y, z, a, t):
        # Abolladura fuerte asimetrica en el costado + ligera abolladura opuesta
        d1 = math.exp(-(((z - 0.02) / 0.16) ** 2 + ((a - 0.45) / 0.70) ** 2))
        d2 = math.exp(-(((z + 0.06) / 0.14) ** 2 + ((a - 3.3) / 0.85) ** 2))
        s = 1.0 - 0.34 * d1 - 0.18 * d2
        # Pequeno pliegue por el aplastamiento
        crease = 0.012 * math.sin(z * 26.0) * d1
        return x * s + crease, y * s, z

    body = make_lathe('body', body_prof, segs=22, mat=mat_lbl, cap_bot=False, cap_top=False,
                      deform=dent_can, uv_v_mode='z')

    # Tapa superior e inferior metalicas concavas + rebordes enrollados
    top_prof = [(0.208, 0.325), (0.205, 0.360), (0.195, 0.365), (0.184, 0.352), (0.175, 0.336)]
    top_cap = make_lathe('top_cap', top_prof, segs=20, mat=mat_alu, cap_bot=False, cap_top=True)
    bot_prof = [(0.175, -0.340), (0.196, -0.360), (0.210, -0.355), (0.215, -0.320)]
    bot_cap = make_lathe('bot_cap', bot_prof, segs=20, mat=mat_alu, cap_bot=True, cap_top=False)
    rim_t = make_torus('rim_t', (0, 0, 0.358), 0.198, 0.015, maj_segs=20, min_segs=6, mat=mat_alu)
    rim_b = make_torus('rim_b', (0, 0, -0.352), 0.200, 0.015, maj_segs=20, min_segs=6, mat=mat_alu)

    # Abertura oscura para beber + remache + anilla 3D levantada
    sip = make_sphere('sip', (-0.072, -0.02, 0.339), (0.056, 0.044, 0.010), 8, 5, (0, 0, 12), mat_hole)
    rivet = make_cyl('rivet', (0.015, 0.0, 0.346), 0.020, 0.016, segs=8, mat=mat_alu)
    # Anilla con aro real levantada 18 grados
    tab_pts = [
        (0.010, -0.028, 0.352), (0.065, -0.036, 0.370), (0.125, -0.024, 0.392),
        (0.135, 0.000, 0.396), (0.125, 0.024, 0.392), (0.065, 0.036, 0.370),
        (0.010, 0.028, 0.352), (-0.004, 0.000, 0.348)
    ]
    tab = make_tube('tab', tab_pts, rad=0.013, segs=6, subs=2, closed=True, mat=mat_alu, flat=(1.2, 0.55))

    finalizar_y_hornear('lata', [body, top_cap, bot_cap, rim_t, rim_b, sip, rivet, tab],
                        tex=512, rug=0.28, ao=0.45, ao_dist=0.20, max_tris=1600)


def _tex_bolsa():
    """Bolsa translucida blanca-celeste con franjas rojas de supermercado y estrella/icono."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    # Gradiente celeste translucido abajo -> blanco lechoso arriba
    c_bot = _hex_rgb('#b4e8f7')
    c_top = _hex_rgb('#f2fbff')
    t = _smoothstep(0.05, 0.75, v)
    img = c_bot * (1 - t[..., None]) + c_top * t[..., None]
    # Franjas verticales de supermercado coral-rojo en frente (u~0.25) y espalda (u~0.75)
    for uc in (0.25, 0.75):
        for off in (-0.11, 0.11):
            m = (1.0 - _smoothstep(0.014, 0.022, np.abs(u - (uc + off)))) * (
                _smoothstep(0.08, 0.15, v) * (1.0 - _smoothstep(0.86, 0.92, v))
            )
            img = img * (1 - m[..., None]) + _hex_rgb('#ff5268') * m[..., None]
        # Logo circular coral-turquesa al centro del frente
        du = (u - uc) * 2.2
        dv = v - 0.48
        r = np.hypot(du, dv)
        circ = (1.0 - _smoothstep(0.11, 0.13, r)) * _smoothstep(0.075, 0.09, r)
        img = img * (1 - circ[..., None]) + _hex_rgb('#ff5268') * circ[..., None]
        # Sonrisa / ola dentro del circulo
        smile = (1.0 - _smoothstep(0.014, 0.022, np.abs(r - 0.048))) * (dv < -0.005)
        img = img * (1 - smile[..., None]) + _hex_rgb('#17a8c9') * smile[..., None]
        # Dos puntitos
        for sx in (-0.032, 0.032):
            eye = 1.0 - _smoothstep(0.014, 0.022, np.hypot(du - sx, dv - 0.028))
            img = img * (1 - eye[..., None]) + _hex_rgb('#17a8c9') * eye[..., None]
    return img_from_srgb('tex_bolsa', img)


def bolsa():
    """3. Bolsa de supermercado ondeante, boca abierta real, pliegues fluidos y asas anudadas."""
    mat_bag = mat_image_uv('bag', _tex_bolsa(), top_lift=0.18, glossy_fake=0.50)
    mat_in = mat_stylized('bag_in', '#7bc4dc', '#4b92b0', scale=6.0, var_amt=0.25, top_lift=0.08)
    mat_hdl = mat_stylized('hdl', '#ffeef2', '#ff8aa3', scale=8.0, var_amt=0.28,
                           top_lift=0.18, glossy_fake=0.35)
    mat_knot = mat_stylized('knot', '#ff6b84', '#e04260', scale=10.0, var_amt=0.2, top_lift=0.15)

    # Bolsa tipo saco aplanado ondulante con boca superior escotada en U y grosor real (doble pared)
    bm = bmesh.new()
    uv = _ensure_uv(bm)
    segs = 22
    rows = 10
    # Construimos exterior e interior conectados en el borde superior (boca abierta!)
    ext_rings = []
    int_rings = []
    for ri in range(rows):
        t = ri / (rows - 1)  # 0=fondo, 1=boca superior
        # Altura base
        z_base = -0.44 + t * 0.78
        # Forma ancha de bolsa de supermercado (mas ancha en X, mas plana en Y)
        rx = 0.25 + 0.17 * math.sin(t * math.pi * 0.82) + 0.03 * (1 - t)
        ry = 0.11 + 0.12 * math.sin(t * math.pi * 0.85)
        e_ring = []
        i_ring = []
        for si in range(segs):
            a = si * 2.0 * math.pi / segs
            ca, sa = math.cos(a), math.sin(a)
            # Escote en U en frente y atras (donde |sa| es grande) cerca de la boca
            scoop = (sa ** 2) * (t ** 2.2) * 0.15
            z = z_base - scoop
            # Pliegues fluidos ondeantes por corriente marina
            billow = 1.0 + 0.12 * math.sin(a * 5.0 + t * 4.0) * math.sin(t * math.pi)
            billow += 0.06 * math.cos(a * 3.0 - t * 5.2)
            # Deriva suave hacia un lado
            drift_x = 0.06 * math.sin(t * 3.1) + 0.04 * (t ** 2)
            drift_y = 0.05 * math.cos(t * 2.6 + ca * 1.4)
            x = rx * ca * billow + drift_x
            y = ry * sa * billow + drift_y
            # Esquinas del fondo un poco mas cuadradas
            if t < 0.2:
                sq = 1.0 + 0.12 * (1 - t / 0.2) * (ca ** 4)
                x *= sq
            e_ring.append(bm.verts.new((x, y, z)))
            # Pared interior ligeramente metida hacia adentro
            if ri >= 2:
                ins = 0.82
                i_ring.append(bm.verts.new((x * ins + drift_x * (1 - ins),
                                            y * ins + drift_y * (1 - ins), z - 0.01)))
        ext_rings.append((e_ring, t))
        if i_ring:
            int_rings.append((i_ring, t))

    # Caras exteriores
    for ri in range(rows - 1):
        r0, t0 = ext_rings[ri]
        r1, t1 = ext_rings[ri + 1]
        for si in range(segs):
            sn = (si + 1) % segs
            f = bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
            f.material_index = 0
            f.loops[0][uv].uv = (si / segs, t0)
            f.loops[1][uv].uv = ((si + 1) / segs, t0)
            f.loops[2][uv].uv = ((si + 1) / segs, t1)
            f.loops[3][uv].uv = (si / segs, t1)

    # Cerrar fondo exterior
    c_bot = bm.verts.new((0.0, 0.0, -0.45))
    r0 = ext_rings[0][0]
    for si in range(segs):
        sn = (si + 1) % segs
        f = bm.faces.new((r0[sn], r0[si], c_bot))
        f.material_index = 0
        for l in f.loops:
            l[uv].uv = (0.5, 0.02)

    # Conectar labio de boca exterior -> interior
    e_top = ext_rings[-1][0]
    i_top = int_rings[-1][0]
    for si in range(segs):
        sn = (si + 1) % segs
        f = bm.faces.new((e_top[si], e_top[sn], i_top[sn], i_top[si]))
        f.material_index = 1
        for l in f.loops:
            l[uv].uv = (0.5, 0.95)

    # Caras interiores (orientadas hacia adentro)
    for ri in range(len(int_rings) - 1):
        r0 = int_rings[ri][0]
        r1 = int_rings[ri + 1][0]
        for si in range(segs):
            sn = (si + 1) % segs
            f = bm.faces.new((r0[sn], r0[si], r1[si], r1[sn]))
            f.material_index = 1
            for l in f.loops:
                l[uv].uv = (0.5, 0.5)

    c_in = bm.verts.new((0.02, 0.0, -0.26))
    r_ib = int_rings[0][0]
    for si in range(segs):
        sn = (si + 1) % segs
        f = bm.faces.new((r_ib[si], r_ib[sn], c_in))
        f.material_index = 1
        for l in f.loops:
            l[uv].uv = (0.5, 0.1)

    bag_obj = _new_obj('bag_body', bm, None, True)
    bag_obj.data.materials.append(mat_bag)
    bag_obj.data.materials.append(mat_in)

    # Dos asas planas de bolsa que se juntan en un nudo gracioso arriba + puntas sueltas
    h_left = make_tube('hdl_l', [
        (-0.34, 0.02, 0.28), (-0.33, 0.04, 0.47), (-0.21, 0.05, 0.58),
        (-0.07, 0.02, 0.54), (-0.01, 0.01, 0.48)
    ], rad=[0.042, 0.036, 0.032, 0.030, 0.026], segs=7, subs=3, mat=mat_hdl, flat=(1.35, 0.45))

    h_right = make_tube('hdl_r', [
        (0.37, 0.02, 0.29), (0.37, -0.02, 0.49), (0.24, -0.04, 0.59),
        (0.08, -0.01, 0.53), (0.01, 0.01, 0.48)
    ], rad=[0.042, 0.036, 0.032, 0.030, 0.026], segs=7, subs=3, mat=mat_hdl, flat=(1.35, 0.45))

    # Nudo central y dos orejitas ondeantes
    knot = make_sphere('knot', (0.0, 0.01, 0.51), (0.062, 0.048, 0.052), 10, 8, (10, -8, 15), mat_knot)
    ear1 = make_tube('ear1', [(0.0, 0.01, 0.52), (-0.08, -0.03, 0.62), (-0.15, -0.06, 0.67)],
                     rad=[0.028, 0.026, 0.016], segs=6, subs=2, mat=mat_knot, flat=(1.4, 0.4))
    ear2 = make_tube('ear2', [(0.0, 0.01, 0.52), (0.09, 0.04, 0.61), (0.17, 0.07, 0.64)],
                     rad=[0.028, 0.025, 0.015], segs=6, subs=2, mat=mat_knot, flat=(1.4, 0.4))

    finalizar_y_hornear('bolsa', [bag_obj, h_left, h_right, knot, ear1, ear2],
                        tex=512, rug=0.30, ao=0.45, ao_dist=0.30, max_tris=1650)


def _tex_bidon_hazard():
    """Cartel de peligro nitido: fondo blanco-crema, rombo amarillo con borde negro y exclamacion/gota."""
    H, W = 256, 256
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#f8f6eb'), (H, W, 3)).copy()
    # Borde exterior negro fino
    border = (u < 0.05) | (u > 0.95) | (v < 0.05) | (v > 0.95)
    img[border] = _hex_rgb('#1d2738')
    # Franja roja arriba "PELIGRO"
    top_r = (v > 0.78) & (v < 0.93) & (u > 0.07) & (u < 0.93)
    img[top_r] = _hex_rgb('#e83b3b')
    # Rombo amarillo centrado abajo (0.5, 0.42)
    du = np.abs(u - 0.5)
    dv = np.abs(v - 0.42)
    d = du + dv
    in_diam = 1.0 - _smoothstep(0.31, 0.325, d)
    out_blk = (1.0 - _smoothstep(0.335, 0.35, d)) * (1.0 - in_diam)
    inner_blk = (1.0 - _smoothstep(0.27, 0.285, d)) * _smoothstep(0.245, 0.26, d)
    img = img * (1 - out_blk[..., None]) + _hex_rgb('#18202c') * out_blk[..., None]
    img = img * (1 - in_diam[..., None]) + _hex_rgb('#ffd629') * in_diam[..., None]
    img = img * (1 - inner_blk[..., None]) + _hex_rgb('#18202c') * inner_blk[..., None]
    # Signo de exclamacion grueso y nitido en el centro del rombo
    bar = (np.abs(u - 0.5) < 0.036) & (v > 0.39) & (v < 0.58)
    dot = np.hypot(u - 0.5, v - 0.305) < 0.040
    img[bar | dot] = _hex_rgb('#18202c')
    # Barras blancas graficas en la banda roja
    for bx in (0.20, 0.35, 0.50, 0.65, 0.80):
        bl = (np.abs(u - bx) < 0.045) & (v > 0.83) & (v < 0.88)
        img[bl] = _hex_rgb('#fffef8')
    return img_from_srgb('lbl_bidon', img)


def bidon():
    """4. Bidon quimico azul desgastado con rombo de peligro nitido, asa moldeada y tapa roja."""
    mat_blue = mat_stylized('jug_blue', '#2171e5', '#154ea8', scale=5.5, var_amt=0.25,
                            top_lift=0.18, grime_hex='#4f7c54', grime_scale=4.5, grime_thr=0.69,
                            glossy_fake=0.25)
    mat_lbl = mat_image_uv('jug_lbl', _tex_bidon_hazard(), top_lift=0.10,
                           grime_hex='#556b46', grime_scale=6.0, grime_thr=0.75)
    mat_cap = mat_stylized('jug_cap', '#ff4933', '#c72818', scale=12.0, var_amt=0.18,
                           top_lift=0.18, glossy_fake=0.30)
    mat_ring = mat_stylized('jug_ring', '#ffd93b', '#d9a416', scale=10.0, var_amt=0.15, top_lift=0.15)

    # Cuerpo principal biselado con hendiduras estructurales en los costados
    def jug_deform(x, y, z):
        # Techo suavemente inclinado hacia el asa
        if z > 0.28:
            z -= 0.05 * max(0.0, (-x + 0.1))
        # Nervaduras horizontales en los laterales
        if abs(x) > 0.32 and abs(z) < 0.28:
            rib = 0.016 * math.sin(z * 26.0)
            x += math.copysign(rib, x)
        return x, y, z

    body = make_bevel_box('body', (0, 0, -0.02), (0.37, 0.23, 0.42), bevel=0.075, segs=2,
                          mat=mat_blue, deform=jug_deform, subdiv=0)

    # Costillas moldeadas en laterales (relieve claro)
    ribs = []
    for sx in (-1, 1):
        for rz in (-0.18, 0.0, 0.18):
            ribs.append(make_bevel_box(f'rib_{sx}_{rz}', (sx * 0.365, 0.0, rz),
                                       (0.022, 0.145, 0.032), bevel=0.012, segs=1, mat=mat_blue))

    # Placas de etiqueta frente (-Y) y dorso (+Y)
    lbl_f = make_bevel_box('lbl_f', (0, -0.228, -0.03), (0.24, 0.014, 0.25), bevel=0.008, segs=1, mat=mat_lbl)
    lbl_b = make_bevel_box('lbl_b', (0, 0.228, -0.03), (0.24, 0.014, 0.25), bevel=0.008, segs=1, mat=mat_lbl)

    # Asa robusta moldeada en la parte superior izquierda
    handle = make_tube('handle', [
        (-0.24, 0, 0.35), (-0.23, 0, 0.54), (-0.10, 0, 0.56), (0.04, 0, 0.54), (0.06, 0, 0.37)
    ], rad=0.052, segs=10, subs=3, mat=mat_blue, flat=(1.0, 1.15))

    # Cuello vertedor + collar amarillo + tapa roja estriada
    neck = make_cyl('neck', (0.22, 0, 0.415), 0.088, 0.09, segs=16, bevel=0.01, mat=mat_blue)
    seal = make_torus('seal', (0.22, 0, 0.455), 0.094, 0.016, maj_segs=16, min_segs=6, mat=mat_ring)
    cap_prof = [(0.086, 0.455), (0.102, 0.468), (0.102, 0.545), (0.090, 0.562), (0.04, 0.565)]
    def cap_grip(x, y, z, a, t):
        if 0.468 < z < 0.545:
            r = 1.0 + 0.04 * math.sin(a * 16.0)
            x *= r; y *= r
        return x + 0.22, y, z
    cap = make_lathe('cap', cap_prof, segs=20, mat=mat_cap, deform=cap_grip)

    finalizar_y_hornear('bidon', [body, lbl_f, lbl_b, handle, neck, seal, cap] + ribs,
                        tex=512, rug=0.40, ao=0.50, ao_dist=0.30, max_tris=1550)


def llanta():
    """5. Llanta de caucho detallada con 24 tacos 3D, rin oxidado con birlos, percebes y algas."""
    mat_rub = mat_stylized('rubber', '#2b303a', '#1b1f26', scale=7.0, var_amt=0.25,
                           top_lift=0.16, grime_hex='#5b8f55', grime_scale=3.8, grime_thr=0.66)
    mat_tread = mat_stylized('tread', '#383e4a', '#21262e', scale=9.0, var_amt=0.22,
                             top_lift=0.18, grime_hex='#619657', grime_scale=4.0, grime_thr=0.70)
    mat_rim = mat_stylized('rim', '#98a6b0', '#6d7a84', scale=8.0, var_amt=0.25,
                           top_lift=0.18, grime_hex='#9e522b', grime_scale=5.0, grime_thr=0.60)
    mat_bolt = mat_stylized('bolt', '#c2ccd1', '#7d4425', scale=12.0, var_amt=0.30, top_lift=0.20)
    mat_barn = mat_stylized('barn', '#efe7d6', '#c5b89e', scale=14.0, var_amt=0.25, top_lift=0.18)
    mat_bh = mat_stylized('bh', '#332e2c', '#1c1816', scale=10.0, var_amt=0.1, top_lift=0.05)

    # Perfil real de neumatico (banda plana + hombros + flancos curvos + pestana de rin)
    def tire_deform(x, y, z, a, b):
        # Aplanar banda exterior (cuando cos(b) > 0.3) y perfilar flancos
        cb, sb = math.cos(b), math.sin(b)
        R = 0.50
        # Seccion cuadrada-redondeada de llanta real
        rr = 0.21
        rad_off = rr * (cb * (1.0 - 0.12 * (sb ** 2)))
        z_off = rr * 1.08 * (sb * (1.0 - 0.14 * (cb ** 2)))
        # Anillo lateral decorativo en flancos
        if abs(sb) > 0.72 and abs(cb) < 0.45:
            z_off += math.copysign(0.012, sb)
        rad = R + rad_off
        return rad * math.cos(a), rad * math.sin(a), z_off

    tire = make_torus('tire', (0, 0, 0), 0.50, 0.21, maj_segs=26, min_segs=12,
                      mat=mat_rub, deform=tire_deform)

    # 20 tacos 3D escalonados en chevron alrededor de la banda exterior (mas integrados)
    objs = [tire]
    n_treads = 20
    for i in range(n_treads):
        a = i * 2.0 * math.pi / n_treads
        for side in (-1, 1):
            ang = a + (0.07 if side > 0 else -0.07)
            r_t = 0.692
            cx, cy, cz = r_t * math.cos(ang), r_t * math.sin(ang), side * 0.092
            rot_z = math.degrees(ang)
            objs.append(make_bevel_box(
                f'tr_{i}_{side}', (cx, cy, cz), (0.022, 0.072, 0.072),
                bevel=0.008, segs=1, rot_deg=(side * 15, 0, rot_z), mat=mat_tread
            ))

    # Rin metalico interior HUECO con canal profundo, 5 radios visibles y 5 birlos sobresalientes
    rim_lip_t = make_torus('rl_t', (0, 0, 0.145), 0.325, 0.026, maj_segs=20, min_segs=6, mat=mat_rim)
    rim_lip_b = make_torus('rl_b', (0, 0, -0.145), 0.325, 0.026, maj_segs=20, min_segs=6, mat=mat_rim)
    # Cilindro abierto (anillo interior del rin, SIN tapas que tapen los radios!)
    rim_wall = make_lathe('r_wall', [(0.318, -0.145), (0.312, 0.0), (0.318, 0.145)],
                          segs=18, mat=mat_rim, cap_bot=False, cap_top=False)
    # Disco central profundo en z=0 para que no se vea completamente transparente pero si hondo
    mat_rim_dk = mat_stylized('rim_dk', '#465059', '#2b3238', scale=9.0, var_amt=0.25,
                              top_lift=0.10, grime_hex='#7d3c1e', grime_scale=6.0, grime_thr=0.58)
    rim_back = make_cyl('r_back', (0, 0, -0.06), 0.305, 0.03, segs=16, mat=mat_rim_dk)
    hub = make_cyl('hub', (0, 0, 0.03), 0.115, 0.14, segs=12, bevel=0.012, mat=mat_rim)
    objs += [rim_lip_t, rim_lip_b, rim_wall, rim_back, hub]
    for i in range(5):
        a = i * 2.0 * math.pi / 5.0
        objs.append(make_bevel_box(
            f'spoke_{i}', (0.205 * math.cos(a), 0.205 * math.sin(a), 0.045),
            (0.115, 0.036, 0.032), bevel=0.008, segs=1, rot_deg=(0, 0, math.degrees(a)), mat=mat_rim
        ))
        objs.append(make_cyl(
            f'lug_{i}', (0.072 * math.cos(a + 0.3), 0.072 * math.sin(a + 0.3), 0.112),
            0.019, 0.032, segs=6, mat=mat_bolt
        ))

    # Percebes 3D incrustados en el hombro de la llanta (mas asentados)
    barn_pos = [
        ((0.46, -0.25, 0.185), (0.3, -0.2, 0.9), 0.064),
        ((0.52, -0.15, 0.172), (0.4, -0.1, 0.85), 0.050),
        ((0.39, -0.32, 0.185), (0.2, -0.3, 0.9), 0.046),
        ((-0.50, 0.22, 0.178), (-0.4, 0.2, 0.88), 0.056),
        ((-0.44, 0.30, 0.185), (-0.3, 0.3, 0.9), 0.044),
    ]
    objs += make_barnacles('barn_t', barn_pos, mat_barn, mat_bh)

    finalizar_y_hornear('llanta', objs, tex=512, rug=0.78, ao=0.58, ao_dist=0.35,
                        max_tris=1800, vistas=((35, 38), (150, 18), (240, 48)))


def red():
    """6. Red fantasma enredada y drapeada con boyas de corcho naranja, nudos y cabos sueltos."""
    mat_net = mat_stylized('net', '#2cc98d', '#1c8a68', scale=9.0, var_amt=0.28,
                           top_lift=0.18, grime_hex='#6fa850', grime_scale=5.0, grime_thr=0.68)
    mat_rope = mat_stylized('rope', '#d8be82', '#9e8450', scale=12.0, var_amt=0.26, top_lift=0.16)
    mat_buoy = mat_stylized('buoy', '#ff6426', '#d64112', scale=10.0, var_amt=0.22,
                            top_lift=0.20, grime_hex='#e6dec8', grime_scale=6.0, grime_thr=0.72)

    # Superficie organica ondulada y parcialmente plegada (no rejilla plana rigida!)
    def surf(u, v):
        # u, v en [-1, 1]
        # Ligero giro organico y doblez en una esquina
        x = u * 0.82 + 0.12 * math.sin(v * 2.3 + 0.5)
        y = v * 0.78 + 0.10 * math.cos(u * 2.1)
        z = (0.26 * math.cos(u * 1.45) * math.cos(v * 1.35)
             + 0.14 * math.sin(u * 3.1 - v * 2.4)
             - 0.14 * (u * u + v * v))
        # Esquina doblada hacia arriba-adentro
        if u > 0.45 and v > 0.35:
            f = (u - 0.45) * (v - 0.35)
            z += 0.48 * f
            x -= 0.25 * f
        return Vector((x, y, z))

    objs = []
    # Malla de 6x6 hilos visibles con nudos en cruces
    vals = [-0.88, -0.53, -0.18, 0.18, 0.53, 0.88]
    for i, u in enumerate(vals):
        pts = [surf(u, v) for v in np.linspace(-0.92, 0.92, 6)]
        objs.append(make_tube(f'nu_{i}', pts, rad=0.025, segs=5, subs=2, mat=mat_net))
    for j, v in enumerate(vals):
        pts = [surf(u, v) for u in np.linspace(-0.92, 0.92, 6)]
        objs.append(make_tube(f'nv_{j}', pts, rad=0.025, segs=5, subs=2, mat=mat_net))

    # Hilos diagonales extra enredados para aspecto de red fantasma hecha bola
    tangle1 = [surf(t, t * 0.85 - 0.15) + Vector((0, 0, 0.05 * math.sin(t * 5)))
               for t in np.linspace(-0.9, 0.85, 6)]
    tangle2 = [surf(t, -t * 0.8 + 0.1) + Vector((0, 0, 0.05 * math.cos(t * 5)))
               for t in np.linspace(-0.85, 0.9, 6)]
    objs.append(make_tube('tan1', tangle1, rad=0.027, segs=5, subs=2, mat=mat_net))
    objs.append(make_tube('tan2', tangle2, rad=0.023, segs=5, subs=2, mat=mat_rope))

    # Relinga perimetral (cuerda gruesa de borde)
    perim = ([surf(t, -0.92) for t in np.linspace(-0.92, 0.92, 5)]
             + [surf(0.92, t) for t in np.linspace(-0.6, 0.92, 4)]
             + [surf(t, 0.92) for t in np.linspace(0.6, -0.92, 4)]
             + [surf(-0.92, t) for t in np.linspace(0.6, -0.6, 3)])
    objs.append(make_tube('border', perim, rad=0.038, segs=6, subs=2, closed=True, mat=mat_rope))

    # Nudos visibles en cruces clave
    for u in (-0.53, -0.18, 0.18, 0.53):
        for v in (-0.53, 0.18, 0.53):
            objs.append(make_sphere(f'kn_{u}_{v}', surf(u, v), 0.036, 5, 4, mat=mat_rope))

    # 5 cabos sueltos deshilachados colgando
    frays = [
        [surf(-0.92, -0.44), surf(-0.92, -0.44) + Vector((-0.18, -0.08, -0.10)),
         surf(-0.92, -0.44) + Vector((-0.34, -0.02, -0.22))],
        [surf(0.92, 0.0), surf(0.92, 0.0) + Vector((0.20, 0.08, -0.08)),
         surf(0.92, 0.0) + Vector((0.36, -0.05, -0.19))],
        [surf(0.0, -0.92), surf(0.0, -0.92) + Vector((0.10, -0.20, -0.09)),
         surf(0.0, -0.92) + Vector((0.02, -0.35, -0.21))],
        [surf(-0.44, 0.92), surf(-0.44, 0.92) + Vector((-0.09, 0.22, -0.06)),
         surf(-0.44, 0.92) + Vector((-0.18, 0.36, -0.17))],
    ]
    for idx, fpts in enumerate(frays):
        objs.append(make_tube(f'fray_{idx}', fpts, rad=[0.024, 0.018, 0.009], segs=5, subs=2, mat=mat_net))

    # 6 boyas de corcho naranja en barril ensartadas en la relinga
    buoy_uvs = [(-0.92, -0.82, 35), (0.0, -0.92, 0), (0.92, -0.78, -40),
                (0.92, 0.78, 55), (-0.1, 0.92, 10), (-0.92, 0.70, -65)]
    for idx, (bu, bv, rotz) in enumerate(buoy_uvs):
        p = surf(bu, bv) + Vector((0, 0, 0.02))
        objs.append(make_cyl(f'buoy_{idx}', p, 0.102, 0.22, segs=10, bevel=0.036,
                             rot_deg=(90, 0, rotz), mat=mat_buoy))

    finalizar_y_hornear('red', objs, tex=512, rug=0.72, ao=0.50, ao_dist=0.30,
                        max_tris=1800, vistas=((35, 32), (145, 22), (245, 42)))


def _tex_vidrio_label():
    """Etiqueta de papel pergamino envejecido con borde desgarrado y olas oscuras."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#ebdcb8'), (H, W, 3)).copy()
    # Manchas de humedad
    stain = 0.5 + 0.5 * np.sin(u * 19.0 + v * 7.0) * np.cos(v * 13.0 - u * 5.0)
    img = img * (1 - 0.16 * stain[..., None]) + _hex_rgb('#b89a66') * (0.16 * stain[..., None])
    # Marco doble azul marino antiguo
    for b in (0.08, 0.14):
        m = ((v < b) | (v > 1.0 - b)) & ((v > b - 0.025) & (v < 1.0 - b + 0.025))
        img[m[:, 0], :] = _hex_rgb('#1d4b4a')
    # Emblema ancla / ola en el frente (u~0.25)
    du = (u - 0.25) * 2.4
    dv = v - 0.52
    r = np.hypot(du, dv)
    em = (r < 0.22) & (r > 0.18)
    img[em] = _hex_rgb('#8a3824')
    w = np.abs(dv + 0.04 * np.sin(du * 18.0)) < 0.025
    img[w & (r < 0.17)] = _hex_rgb('#1d4b4a')
    # Lineas tipo texto vintage
    for ly in (0.28, 0.74):
        m = (np.abs(v - ly) < 0.022) & (np.abs(u - 0.25) < 0.12)
        img[m] = _hex_rgb('#3d3228')
    return img_from_srgb('lbl_vidrio', img)


def botella_vidrio():
    """7. NUEVA: Botella de vidrio verde desgastada con corcho, etiqueta vintage y percebes."""
    mat_glass = mat_stylized('glass', '#239452', '#105430', scale=6.0, var_amt=0.35,
                             top_lift=0.22, grime_hex='#63b572', grime_scale=4.5, grime_thr=0.72,
                             glossy_fake=0.48)
    mat_cork = mat_stylized('cork', '#c89258', '#8c5c2e', scale=16.0, var_amt=0.35, top_lift=0.14)
    mat_lbl = mat_image_uv('lbl_v', _tex_vidrio_label(), top_lift=0.10,
                           grime_hex='#557852', grime_scale=6.0, grime_thr=0.72)
    mat_barn = mat_stylized('barn_v', '#f2ead9', '#c9bca2', scale=14.0, var_amt=0.25, top_lift=0.18)
    mat_bh = mat_stylized('bh_v', '#2e2926', '#181412', scale=10.0, var_amt=0.1, top_lift=0.05)

    # Perfil clasico elegante de botella de vidrio (base con punt, cuerpo firme, cuello largo, labio)
    prof = [
        (0.05, -0.44), (0.14, -0.50), (0.205, -0.52), (0.218, -0.47),
        (0.214, -0.25), (0.212, -0.02), (0.205, 0.10),
        (0.165, 0.19), (0.105, 0.27), (0.078, 0.35),
        (0.074, 0.48), (0.092, 0.505), (0.092, 0.545), (0.078, 0.560), (0.056, 0.555)
    ]
    bottle = make_lathe('bottle', prof, segs=22, mat=mat_glass)

    # Etiqueta ligeramente inclinada/desgastada alrededor de la panza
    lbl_prof = [(0.219, -0.29), (0.218, -0.14), (0.217, 0.01)]
    def torn_lbl(x, y, z, a, t):
        z += 0.018 * math.sin(a * 3.0 + 0.8) * (t - 0.5)
        return x, y, z
    lbl = make_lathe('lbl', lbl_prof, segs=22, mat=mat_lbl, cap_bot=False, cap_top=False,
                     deform=torn_lbl, uv_v_mode='z')

    # Corcho ligeramente chueco metido en la boca
    cork = make_cyl('cork', (0.008, -0.005, 0.605), 0.054, 0.135, segs=12, bevel=0.014,
                    rot_deg=(7, -5, 0), mat=mat_cork, r_top=0.062)

    # Percebes bien incrustados al ras del vidrio (0 hueco)
    barns = make_barnacles('barn_g', [
        ((0.155, -0.095, 0.135), (0.75, -0.45, 0.45), 0.056),
        ((0.125, -0.130, 0.175), (0.60, -0.60, 0.52), 0.044),
        ((0.180, -0.045, 0.085), (0.90, -0.25, 0.25), 0.042),
        ((-0.180, 0.085, -0.36), (-0.88, 0.42, -0.1), 0.050),
        ((-0.150, 0.130, -0.42), (-0.75, 0.62, -0.15), 0.040),
    ], mat_barn, mat_bh)

    finalizar_y_hornear('botella_vidrio', [bottle, lbl, cork] + barns,
                        tex=512, rug=0.18, ao=0.45, ao_dist=0.25, max_tris=1450)


def anillos():
    """8. NUEVA: Anillos de plastico de six-pack (6 aros translucidos blanco-cian ondulantes)."""
    mat_pl = mat_stylized('sixpack', '#e6fcff', '#6ee4f7', scale=6.0, var_amt=0.35,
                          top_lift=0.22, glossy_fake=0.72)

    def warp(p):
        x, y, z = p
        # Ondulacion organica de plastico flexible flotando en el mar
        z += 0.11 * math.sin(x * 3.2 + 0.4) + 0.07 * math.cos(y * 3.8 - 0.5)
        return Vector((x, y, z))

    objs = []
    # Rejilla 3x2 de 6 anillos grandes y super reconocibles
    xs = [-0.34, 0.0, 0.34]
    ys = [-0.175, 0.175]
    R = 0.165
    for ix, cx in enumerate(xs):
        for iy, cy in enumerate(ys):
            # Un anillo de la esquina ligeramente roto/estirado
            broken = (ix == 2 and iy == 1)
            pts = []
            n_p = 12
            if broken:
                for k in range(n_p - 1):
                    a = 0.45 + k * (2.0 * math.pi - 0.95) / (n_p - 2)
                    px = cx + R * 1.08 * math.cos(a)
                    py = cy + R * 1.12 * math.sin(a)
                    pz = 0.05 * math.sin(a * 2.0)
                    pts.append(warp((px, py, pz)))
                objs.append(make_tube(f'ring_{ix}_{iy}', pts, rad=0.025, segs=7, subs=2,
                                      closed=False, mat=mat_pl, flat=(1.35, 0.48)))
            else:
                for k in range(n_p):
                    a = k * 2.0 * math.pi / n_p
                    pts.append(warp((cx + R * math.cos(a), cy + R * math.sin(a), 0.0)))
                objs.append(make_tube(f'ring_{ix}_{iy}', pts, rad=0.025, segs=7, subs=2,
                                      closed=True, mat=mat_pl, flat=(1.35, 0.48)))

    # 2 diamantes/ojales centrales caracteristicos del six-pack (entre columnas)
    for cx in (-0.17, 0.17):
        dpts = [
            warp((cx, -0.075, 0.0)), warp((cx + 0.055, 0.0, 0.0)),
            warp((cx, 0.075, 0.0)), warp((cx - 0.055, 0.0, 0.0))
        ]
        objs.append(make_tube(f'web_{cx}', dpts, rad=0.020, segs=6, subs=2, closed=True,
                              mat=mat_pl, flat=(1.2, 0.45)))

    # Rotar ligeramente para que tenga presencia tridimensional
    for o in objs:
        o.rotation_euler = Euler((math.radians(18), math.radians(-12), 0), 'XYZ')

    finalizar_y_hornear('anillos', objs, tex=512, rug=0.22, ao=0.38, ao_dist=0.20,
                        max_tris=1550, vistas=((35, 42), (145, 24), (240, 55)))


def zapato():
    """9. NUEVA: Tenis retro estilizado (suela suave contorneada, capellada coral/turquesa, puntera blanca, lengueta, hueco y agujetas)."""
    mat_up = mat_stylized('sneak_up', '#ef4b3f', '#ba2c24', scale=10.0, var_amt=0.22,
                          top_lift=0.18, grime_hex='#5b7d54', grime_scale=5.5, grime_thr=0.72)
    mat_teal = mat_stylized('sneak_tl', '#1ac2b6', '#10857e', scale=9.0, var_amt=0.20, top_lift=0.18)
    mat_sole = mat_stylized('sole', '#f7f3e6', '#d6ccb4', scale=12.0, var_amt=0.20,
                            top_lift=0.16, grime_hex='#73875c', grime_scale=5.0, grime_thr=0.70)
    mat_trim = mat_stylized('trim', '#1b3452', '#102136', scale=8.0, var_amt=0.14, top_lift=0.12)
    mat_lace = mat_stylized('lace', '#fffef8', '#dbd7cc', scale=12.0, var_amt=0.12, top_lift=0.16)
    mat_in = mat_stylized('shoe_in', '#1f252e', '#11151b', scale=8.0, var_amt=0.10, top_lift=0.05)
    mat_eye = mat_stylized('eyelet', '#f0cc54', '#b88d24', scale=12.0, var_amt=0.18, top_lift=0.20)

    def foot_outline(a):
        """Contorno ovalado suave de plantilla de tenis en plano XY (-Y = punta, +Y = talon)."""
        ca, sa = math.cos(a), math.sin(a)
        # Largo total ~0.94m (punta en y=-0.48, talon en y=+0.46)
        y = 0.47 * sa
        # Ancho realista: mas ancho en metatarsos (y~-0.18), ligeramente angosto en arco (y~+0.15)
        t = (y + 0.47) / 0.94  # 0=punta, 1=talon
        rx = 0.195 * (0.86 + 0.22 * math.sin(t * math.pi) - 0.10 * math.exp(-((t - 0.65) / 0.18) ** 2))
        if t < 0.22:
            rx *= 0.72 + 0.28 * (t / 0.22)
        x = rx * ca
        # Ligero levante en la punta (toe rocker)
        rock = 0.042 * max(0.0, (-0.22 - y) / 0.25) ** 1.6
        return x, y, rock

    def make_shoe_loft(name, levels, segs=24, mat=None, cap_bot=True, cap_top=True):
        """Loft suave a lo largo del contorno del pie: levels = [(scale_xy, z_base, z_toe_mul, y_shift), ...]."""
        bm = bmesh.new()
        uv = _ensure_uv(bm)
        rings = []
        for li, (sc, zb, z_slope, ysh) in enumerate(levels):
            ring = []
            for si in range(segs):
                a = si * 2.0 * math.pi / segs
                fx, fy, rock = foot_outline(a)
                t = (fy + 0.47) / 0.94  # 0=punta, 1=talon
                x = fx * sc
                y = fy * sc + ysh
                z = zb + rock + z_slope * (t - 0.5)
                ring.append(bm.verts.new((x, y, z)))
            rings.append((ring, li / max(len(levels) - 1, 1)))
        for li in range(len(rings) - 1):
            r0, v0 = rings[li]
            r1, v1 = rings[li + 1]
            for si in range(segs):
                sn = (si + 1) % segs
                f = bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
                f.loops[0][uv].uv = (si / segs, v0)
                f.loops[1][uv].uv = ((si + 1) / segs, v0)
                f.loops[2][uv].uv = ((si + 1) / segs, v1)
                f.loops[3][uv].uv = (si / segs, v1)
        if cap_bot:
            r0 = rings[0][0]
            c = bm.verts.new((0, 0, sum(v.co.z for v in r0) / segs))
            for si in range(segs):
                sn = (si + 1) % segs
                f = bm.faces.new((r0[sn], r0[si], c))
                for l in f.loops:
                    l[uv].uv = (0.5, 0.0)
        if cap_top:
            r1 = rings[-1][0]
            c = bm.verts.new((0, 0, sum(v.co.z for v in r1) / segs))
            for si in range(segs):
                sn = (si + 1) % segs
                f = bm.faces.new((r1[si], r1[sn], c))
                for l in f.loops:
                    l[uv].uv = (0.5, 1.0)
        return _new_obj(name, bm, mat, True)

    objs = []
    # 1. Suela inferior oscura + entresuela gruesa blanca + linea foxing azul marino
    objs.append(make_shoe_loft('outsole', [(0.98, -0.22, 0.0, 0.0), (1.01, -0.19, 0.0, 0.0)],
                               segs=22, mat=mat_trim, cap_bot=True, cap_top=False))
    objs.append(make_shoe_loft('midsole', [
        (1.01, -0.19, 0.0, 0.0), (1.03, -0.145, 0.0, 0.0), (1.02, -0.095, 0.0, 0.0), (0.95, -0.085, 0.0, 0.0)
    ], segs=22, mat=mat_sole, cap_bot=False, cap_top=True))
    objs.append(make_shoe_loft('foxing', [
        (1.036, -0.125, 0.0, 0.0), (1.036, -0.105, 0.0, 0.0)
    ], segs=22, mat=mat_trim, cap_bot=False, cap_top=False))

    # 2. Capellada suave (canvas rojo coral) esculpida en forma de tenis autentico (baja adelante, alta atras!)
    bm = bmesh.new()
    uv = _ensure_uv(bm)
    segs = 22
    # Capas desde base hasta borde del tobillo/empeine
    up_levels = [
        (0.96, -0.090, 0.00),
        (0.95, -0.025, 0.05),
        (0.89,  0.045, 0.14),
        (0.79,  0.105, 0.21),
        (0.68,  0.140, 0.24),
    ]
    rings = []
    for li, (sc, zb, z_slope) in enumerate(up_levels):
        ring = []
        for si in range(segs):
            a = si * 2.0 * math.pi / segs
            fx, fy, rock = foot_outline(a)
            t = (fy + 0.47) / 0.94  # 0=punta, 1=talon
            # En la punta (t < 0.35), la capellada baja suavemente formando la caja de dedos
            toe_drop = (1.0 - min(1.0, t / 0.42)) ** 1.6 * (0.14 * li / 4.0)
            x = fx * sc
            y = fy * sc
            z = zb + rock + z_slope * (t - 0.45) - toe_drop
            ring.append(bm.verts.new((x, y, z)))
        rings.append((ring, li / 4.0))
    for li in range(len(rings) - 1):
        r0, v0 = rings[li]
        r1, v1 = rings[li + 1]
        for si in range(segs):
            sn = (si + 1) % segs
            f = bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
            for l, uvv in zip(f.loops, [(si / segs, v0), ((si + 1) / segs, v0),
                                        ((si + 1) / segs, v1), (si / segs, v1)]):
                l[uv].uv = uvv
    # Cerrar interior del zapato hundido debajo del collarin para que se vea hueco oscuro
    r_top = rings[-1][0]
    c_top = bm.verts.new((0.0, 0.18, 0.06))
    for si in range(segs):
        sn = (si + 1) % segs
        f = bm.faces.new((r_top[si], r_top[sn], c_top))
        for l in f.loops:
            l[uv].uv = (0.5, 1.0)
    objs.append(_new_obj('upper', bm, mat_up, True))

    # 3. Puntera blanca redondeada lisa (clasico tenis retro!)
    objs.append(make_sphere('toecap', (0, -0.34, -0.028), (0.165, 0.145, 0.082), 14, 8, (10, 0, 0), mat_sole))

    # 4. Contrafuerte de talon turquesa limpio (tira vertical trasera) + franjas deportivas laterales
    objs.append(make_bevel_box('heel_strip', (0, 0.415, 0.045), (0.045, 0.032, 0.125),
                               bevel=0.014, segs=1, rot_deg=(-12, 0, 0), mat=mat_teal))
    for sx in (-1, 1):
        objs.append(make_tube(f'sw_{sx}', [
            (sx * 0.178, -0.08, -0.035), (sx * 0.182, 0.08, 0.005), (sx * 0.168, 0.25, 0.095)
        ], rad=[0.018, 0.026, 0.020], segs=6, subs=2, mat=mat_teal, flat=(0.45, 1.4)))

    # 5. Collarin acolchado blanco del tobillo + abertura oscura interior + lengueta turquesa levantada
    collar_pts = [
        (0.0, 0.39, 0.22), (0.125, 0.32, 0.20), (0.140, 0.15, 0.18),
        (0.105, 0.02, 0.18), (-0.105, 0.02, 0.18), (-0.140, 0.15, 0.18), (-0.125, 0.32, 0.20)
    ]
    objs.append(make_tube('collar', collar_pts, rad=0.040, segs=8, subs=2, closed=True, mat=mat_sole))
    objs.append(make_sphere('inner_hole', (0, 0.21, 0.162), (0.118, 0.150, 0.042), 10, 6, (0, 0, 0), mat_in))
    objs.append(make_bevel_box('tongue', (0, -0.01, 0.185), (0.085, 0.115, 0.022), bevel=0.015, segs=1,
                               rot_deg=(46, 0, 0), mat=mat_teal))

    # 6. Ojales dorados + 3 cruces en X de agujetas blancas + 2 lazos sueltos graciosos
    lace_ys = [-0.21, -0.14, -0.07, 0.00]
    lace_zs = [0.072, 0.108, 0.144, 0.178]
    for i in range(4):
        for sx in (-1, 1):
            objs.append(make_sphere(f'ey_{i}_{sx}', (sx * 0.098, lace_ys[i], lace_zs[i]),
                                    0.015, 6, 4, mat=mat_eye))
        if i < 3:
            p1 = (-0.095, lace_ys[i], lace_zs[i] + 0.010)
            p2 = (0.095, lace_ys[i + 1], lace_zs[i + 1] + 0.010)
            pm = (0.0, (p1[1] + p2[1]) * 0.5, (p1[2] + p2[2]) * 0.5 + 0.014)
            objs.append(make_tube(f'la_{i}', [p1, pm, p2], rad=0.012, segs=5, subs=2, mat=mat_lace))
            q1 = (0.095, lace_ys[i], lace_zs[i] + 0.010)
            q2 = (-0.095, lace_ys[i + 1], lace_zs[i + 1] + 0.010)
            qm = (0.0, (q1[1] + q2[1]) * 0.5, (q1[2] + q2[2]) * 0.5 + 0.018)
            objs.append(make_tube(f'lb_{i}', [q1, qm, q2], rad=0.012, segs=5, subs=2, mat=mat_lace))

    objs.append(make_tube('loop1', [
        (0.08, 0.00, 0.185), (0.18, -0.05, 0.20), (0.24, -0.13, 0.10), (0.21, -0.19, 0.01)
    ], rad=0.012, segs=5, subs=2, mat=mat_lace))
    objs.append(make_tube('loop2', [
        (-0.08, 0.00, 0.185), (-0.18, 0.04, 0.21), (-0.23, 0.01, 0.11), (-0.25, -0.08, 0.03)
    ], rad=0.012, segs=5, subs=2, mat=mat_lace))

    finalizar_y_hornear('zapato', objs, tex=512, rug=0.68, ao=0.52, ao_dist=0.26,
                        max_tris=1800, vistas=((42, 18), (135, 16), (225, 28)))


def _tex_bateria_label():
    """Etiqueta nitida de bateria de auto: amarillo/rojo con rayo electrico y + / -."""
    H, W = 256, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.broadcast_to(_hex_rgb('#ffd426'), (H, W, 3)).copy()
    # Borde negro
    b = (u < 0.03) | (u > 0.97) | (v < 0.06) | (v > 0.94)
    img[b] = _hex_rgb('#1b1f26')
    # Banda roja superior
    top = (v > 0.72) & (v < 0.93) & (u > 0.04) & (u < 0.96)
    img[top] = _hex_rgb('#e6352e')
    # Circulo oscuro central con rayo amarillo brillante
    du = (u - 0.5) * 2.0
    dv = v - 0.39
    r = np.hypot(du, dv)
    img[r < 0.27] = _hex_rgb('#1d222b')
    # Rayo estilizado en dos triangulos/barras diagonales
    b1 = (dv > -0.02) & (dv < 0.20) & (np.abs(du - (0.04 - dv * 0.45)) < 0.055)
    b2 = (dv > -0.21) & (dv < 0.03) & (np.abs(du - (-0.02 - dv * 0.45)) < 0.055)
    b3 = (np.abs(dv) < 0.035) & (np.abs(du) < 0.095)
    img[b1 | b2 | b3] = _hex_rgb('#ffe842')
    # Simbolo + rojo a la izquierda (u~0.16) y - negro a la derecha (u~0.84)
    p1 = (np.abs(u - 0.16) < 0.022) & (np.abs(v - 0.39) < 0.14)
    p2 = (np.abs(u - 0.16) < 0.075) & (np.abs(v - 0.39) < 0.042)
    img[p1 | p2] = _hex_rgb('#e6352e')
    m1 = (np.abs(u - 0.84) < 0.075) & (np.abs(v - 0.39) < 0.042)
    img[m1] = _hex_rgb('#1b1f26')
    return img_from_srgb('lbl_bat', img)


def bateria():
    """10. NUEVA: Bateria de auto pesada y corroída con bornes +/- rojo y negro, rayo y oxido."""
    mat_case = mat_stylized('bat_case', '#2c323d', '#1c2028', scale=7.0, var_amt=0.22,
                            top_lift=0.16, grime_hex='#4f7c4a', grime_scale=4.5, grime_thr=0.68)
    mat_top = mat_stylized('bat_top', '#3b4352', '#262b36', scale=8.0, var_amt=0.22,
                           top_lift=0.18, grime_hex='#8f4a24', grime_scale=5.5, grime_thr=0.66)
    mat_lbl = mat_image_uv('bat_lbl', _tex_bateria_label(), top_lift=0.10,
                           grime_hex='#7d4726', grime_scale=6.0, grime_thr=0.73)
    mat_red = mat_stylized('bat_red', '#ef342a', '#b31e19', scale=10.0, var_amt=0.18, top_lift=0.18)
    mat_blk = mat_stylized('bat_blk', '#192230', '#0e141d', scale=10.0, var_amt=0.15, top_lift=0.18)
    mat_lead = mat_stylized('bat_lead', '#aeb8bf', '#737d85', scale=12.0, var_amt=0.25, top_lift=0.20)
    mat_acid = mat_stylized('bat_acid', '#a8f0c8', '#70bf97', scale=16.0, var_amt=0.35, top_lift=0.20)
    mat_cap = mat_stylized('bat_cap', '#ffd230', '#cc9c16', scale=12.0, var_amt=0.18, top_lift=0.18)

    objs = []
    # Carcasa principal + pestana base + tapa escalonada
    objs.append(make_bevel_box('case', (0, 0, -0.02), (0.42, 0.28, 0.30), bevel=0.032, segs=2, mat=mat_case))
    objs.append(make_bevel_box('base_flange', (0, 0, -0.31), (0.445, 0.30, 0.032), bevel=0.014, segs=1, mat=mat_case))
    objs.append(make_bevel_box('lid', (0, 0, 0.305), (0.432, 0.292, 0.048), bevel=0.022, segs=2, mat=mat_top))

    # Costillas verticales en laterales X
    for sx in (-1, 1):
        for ry in (-0.15, 0.0, 0.15):
            objs.append(make_bevel_box(f'srib_{sx}_{ry}', (sx * 0.422, ry, -0.02),
                                       (0.018, 0.028, 0.24), bevel=0.008, segs=1, mat=mat_case))

    # Etiqueta frontal (-Y) y trasera (+Y)
    objs.append(make_bevel_box('lbl_f', (0, -0.282, 0.0), (0.31, 0.012, 0.17), bevel=0.006, segs=1, mat=mat_lbl))
    objs.append(make_bevel_box('lbl_b', (0, 0.282, 0.0), (0.31, 0.012, 0.17), bevel=0.006, segs=1, mat=mat_lbl))

    # 6 tapones amarillos de celdas en la tapa superior
    for i in range(6):
        cx = -0.275 + i * 0.11
        objs.append(make_cyl(f'cell_{i}', (cx, 0.08, 0.362), 0.036, 0.032, segs=10, bevel=0.006, mat=mat_cap))

    # Borne positivo (+) rojo a la izquierda (-X) con costra verde-blanca de sulfatacion
    objs.append(make_cyl('col_pos', (-0.28, -0.14, 0.368), 0.068, 0.044, segs=12, bevel=0.008, mat=mat_red))
    objs.append(make_cyl('post_pos', (-0.28, -0.14, 0.425), 0.036, 0.095, segs=12, bevel=0.006,
                         mat=mat_lead, r_top=0.031))
    # Costra corroída alrededor del borne positivo
    for k, (dx, dy, dz, rr) in enumerate([
        (-0.045, -0.02, 0.39, 0.040), (0.04, -0.03, 0.385, 0.035),
        (-0.01, 0.045, 0.395, 0.038), (0.02, -0.01, 0.445, 0.026)
    ]):
        objs.append(make_sphere(f'acid_{k}', (-0.28 + dx, -0.14 + dy, dz),
                                (rr, rr * 0.9, rr * 0.72), 8, 6, mat=mat_acid))

    # Borne negativo (-) negro-azul a la derecha (+X)
    objs.append(make_cyl('col_neg', (0.28, -0.14, 0.368), 0.068, 0.044, segs=12, bevel=0.008, mat=mat_blk))
    objs.append(make_cyl('post_neg', (0.28, -0.14, 0.425), 0.036, 0.095, segs=12, bevel=0.006,
                         mat=mat_lead, r_top=0.031))

    # Asa abatible caida hacia un lado
    strap = make_tube('strap', [
        (-0.43, 0.0, 0.28), (-0.49, 0.0, 0.16), (-0.48, 0.0, 0.02), (-0.43, 0.0, -0.05)
    ], rad=0.022, segs=6, subs=2, mat=mat_red, flat=(0.7, 1.4))
    objs.append(strap)

    finalizar_y_hornear('bateria', objs, tex=512, rug=0.58, ao=0.55, ao_dist=0.30, max_tris=1650)


def caja_unicel():
    """11. NUEVA: Hielera/caja de unicel despostillada con textura granulada, tapa azul y correa."""
    # Unicel granulado (escala alta de ruido en shader + borde manchado de agua)
    mat_eps = mat_stylized('eps', '#f7fafc', '#d5dfe6', scale=28.0, var_amt=0.28,
                           top_lift=0.14, grime_hex='#9cb090', grime_scale=5.0, grime_thr=0.72)
    mat_chip = mat_stylized('eps_chip', '#ffffff', '#c5d2db', scale=38.0, var_amt=0.36, top_lift=0.16)
    mat_lid = mat_stylized('cool_lid', '#1c8ce8', '#1263b0', scale=8.0, var_amt=0.22,
                           top_lift=0.20, glossy_fake=0.28)
    mat_latch = mat_stylized('latch', '#ff5b45', '#cc3523', scale=10.0, var_amt=0.16, top_lift=0.16)
    mat_strap = mat_stylized('strap', '#ffd433', '#d4a317', scale=12.0, var_amt=0.20, top_lift=0.15)

    # Cuerpo de unicel con 2 mordidas/despostilladuras esculpidas en esquinas superiores
    def chip_body(x, y, z):
        # Ligero estrechamiento hacia abajo (forma clasica de hielera)
        t = (z + 0.28) / 0.56
        s = 0.90 + 0.12 * t
        x *= s; y *= s
        # Mordida 1 en esquina frente-derecha superior (+X, -Y, +Z)
        d1 = math.sqrt(((x - 0.45) / 0.18) ** 2 + ((y + 0.28) / 0.18) ** 2 + ((z - 0.24) / 0.18) ** 2)
        if d1 < 1.0:
            k = (1.0 - d1) ** 1.3
            x -= 0.14 * k; y += 0.12 * k; z -= 0.11 * k
        # Mordida 2 en esquina atras-izquierda (-X, +Y, +Z)
        d2 = math.sqrt(((x + 0.44) / 0.15) ** 2 + ((y - 0.27) / 0.15) ** 2 + ((z - 0.22) / 0.15) ** 2)
        if d2 < 1.0:
            k = (1.0 - d2) ** 1.3
            x += 0.10 * k; y -= 0.09 * k; z -= 0.09 * k
        # Hendidura de agarre en costados
        if abs(x) > 0.40 and abs(y) < 0.14 and 0.02 < z < 0.18:
            x -= math.copysign(0.032, x)
        return x, y, z

    body = make_bevel_box('body', (0, 0, -0.02), (0.48, 0.32, 0.27), bevel=0.042, segs=2,
                          mat=mat_eps, deform=chip_body, subdiv=2)

    # Bolitas/fragmentos de espuma rota en la despostilladura
    objs = [body]
    for k, (px, py, pz, r) in enumerate([
        (0.39, -0.22, 0.19, 0.042), (0.34, -0.25, 0.21, 0.032), (0.41, -0.17, 0.16, 0.030),
        (-0.39, 0.22, 0.18, 0.036), (-0.34, 0.25, 0.19, 0.028)
    ]):
        objs.append(make_sphere(f'crumb_{k}', (px, py, pz), (r, r * 0.85, r * 0.9), 7, 5, mat=mat_chip))

    # Tapa azul ligeramente movida/chueca (se ve flotando abierta un pelin!) con 2 portavasos hundidos
    def lid_cups(x, y, z):
        if z > 0.02:
            for cx in (-0.22, 0.22):
                r = math.hypot(x - cx, y)
                if r < 0.105:
                    z -= 0.032 * (1.0 - (r / 0.105) ** 2)
        return x, y, z

    lid = make_bevel_box('lid', (-0.02, 0.015, 0.295), (0.505, 0.345, 0.068), bevel=0.032, segs=2,
                         rot_deg=(-3.5, 4.5, 5.0), mat=mat_lid, deform=lid_cups, subdiv=2)
    objs.append(lid)

    # Dos broches rojos frontales
    for sx in (-0.24, 0.22):
        objs.append(make_bevel_box(f'latch_{sx}', (sx, -0.33, 0.23), (0.045, 0.025, 0.072),
                                   bevel=0.010, segs=1, rot_deg=(-4, 0, 5), mat=mat_latch))

    # Correa amarilla arqueando limpiamente SOBRE la tapa sin recortarla
    strap = make_tube('strap', [
        (-0.48, 0.0, 0.12), (-0.56, 0.0, 0.28), (-0.48, -0.05, 0.43),
        (0.0, -0.08, 0.50), (0.48, -0.05, 0.41), (0.56, 0.0, 0.26), (0.48, 0.0, 0.12)
    ], rad=0.026, segs=6, subs=3, mat=mat_strap, flat=(0.55, 1.55))
    objs.append(strap)

    finalizar_y_hornear('caja_unicel', objs, tex=512, rug=0.78, ao=0.46, ao_dist=0.30, max_tris=1550)


def _tex_barril():
    """Textura de barril industrial oxidado: metal oscuro, franja diagonal amarillo/negro, rombo y oxido."""
    H, W = 512, 512
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None]

    # Metal industrial azul-gris oxidado
    img = np.broadcast_to(_hex_rgb('#42525c'), (H, W, 3)).copy()
    # Banda central de peligro diagonal amarilla y negra (v en 0.36..0.64)
    in_band = (v > 0.37) & (v < 0.63)
    diag = np.sin((u * 12.0 + v * 4.2) * math.pi)
    yellow = _hex_rgb('#ffcf24')
    black = _hex_rgb('#1a1f26')
    stripe = np.where(diag[..., None] > 0.0, yellow, black)
    img = np.where(in_band[..., None], stripe, img)
    # Bordes finos negros de la banda
    eb = (np.abs(v - 0.37) < 0.015) | (np.abs(v - 0.63) < 0.015)
    img[eb[:, 0], :] = black

    # Rombo de peligro toxico en el frente (u~0.25)
    du = np.abs(u - 0.25) * 2.1
    dv = np.abs(v - 0.50)
    d = du + dv
    img[d < 0.165] = black
    img[d < 0.145] = _hex_rgb('#ffdf33')
    # Simbolo gota/calavera simplificada nitida en el rombo
    c_m = np.hypot((u - 0.25) * 2.1, v - 0.52) < 0.055
    c_jaw = (np.abs(u - 0.25) < 0.018) & (v > 0.42) & (v < 0.48)
    img[c_m | c_jaw] = black
    for ex in (-0.012, 0.012):
        eye = np.hypot((u - (0.25 + ex)) * 2.1, v - 0.525) < 0.015
        img[eye] = _hex_rgb('#ffdf33')

    # Oxido fino cerca de bordes superior e inferior (la textura organica irregular viene del shader Cycles)
    edge_rust = _smoothstep(0.76, 0.96, np.abs(v - 0.5) * 2.0) * 0.65
    img = img * (1 - edge_rust[..., None]) + _hex_rgb('#8a3818') * edge_rust[..., None]
    return img_from_srgb('tex_barril', img)


def barril_oxido():
    """12. NUEVA: Barril de aceite oxidado con aros, abolladura, franja de peligro y lodo escurriendo."""
    mat_drum = mat_image_uv('drum', _tex_barril(), top_lift=0.16,
                            grime_hex='#9e4219', grime_scale=8.5, grime_thr=0.56)
    mat_rust = mat_stylized('drum_rust', '#9e3e1b', '#5c2311', scale=10.0, var_amt=0.35, top_lift=0.16)
    mat_ooze = mat_stylized('ooze', '#241430', '#4d2b66', scale=9.0, var_amt=0.35,
                            top_lift=0.18, grime_hex='#5ec73a', grime_scale=8.0, grime_thr=0.68,
                            glossy_fake=0.68)

    # Perfil de tambor de 200L con dos aros reforzados y rebordes superior/inferior
    prof = [
        (0.365, -0.58), (0.390, -0.56), (0.382, -0.52),
        (0.380, -0.24), (0.408, -0.20), (0.380, -0.16),
        (0.380, 0.16), (0.408, 0.20), (0.380, 0.24),
        (0.382, 0.52), (0.394, 0.56), (0.376, 0.585), (0.355, 0.555)
    ]

    def dent_drum(x, y, z, a, t):
        # Fuerte abolladura en la parte superior lateral
        d = math.exp(-(((z - 0.34) / 0.22) ** 2 + ((a - 0.55) / 0.65) ** 2))
        s = 1.0 - 0.24 * d
        return x * s, y * s, z

    drum = make_lathe('drum', prof, segs=24, mat=mat_drum, cap_bot=True, cap_top=True,
                      deform=dent_drum, uv_v_mode='z')

    # Tapones roscados en la tapa superior (uno flojo de donde sale el lodo!)
    bung_big = make_cyl('bung1', (0.14, -0.14, 0.575), 0.052, 0.055, segs=10, bevel=0.008,
                        rot_deg=(12, -8, 0), mat=mat_rust)
    bung_sml = make_cyl('bung2', (-0.17, 0.12, 0.565), 0.032, 0.042, segs=8, bevel=0.006, mat=mat_rust)

    # Lodo toxico viscoso 3D brotando de la tapa y escurriendo por el borde frontal
    objs = [drum, bung_big, bung_sml]
    # Charco viscoso arriba
    objs.append(make_sphere('ooze_pool', (0.12, -0.21, 0.565), (0.15, 0.14, 0.038), 10, 6, mat=mat_ooze))
    # Tres chorros gruesos goteando por el costado (-Y)
    drips = [
        ([(0.10, -0.34, 0.565), (0.11, -0.395, 0.44), (0.12, -0.402, 0.22), (0.11, -0.392, 0.04)],
         [0.044, 0.036, 0.030, 0.040]),
        ([(0.22, -0.30, 0.565), (0.24, -0.335, 0.46), (0.25, -0.342, 0.32)],
         [0.034, 0.026, 0.035]),
        ([(-0.02, -0.36, 0.565), (-0.02, -0.398, 0.45), (-0.03, -0.396, 0.29)],
         [0.030, 0.022, 0.030]),
    ]
    for idx, (pts, rads) in enumerate(drips):
        objs.append(make_tube(f'drip_{idx}', pts, rad=rads, segs=6, subs=2, mat=mat_ooze))

    finalizar_y_hornear('barril_oxido', objs, tex=512, rug=0.60, ao=0.55, ao_dist=0.35, max_tris=1700)


MODELOS = {
    'botella': botella,
    'lata': lata,
    'bolsa': bolsa,
    'bidon': bidon,
    'llanta': llanta,
    'red': red,
    'botella_vidrio': botella_vidrio,
    'anillos': anillos,
    'zapato': zapato,
    'bateria': bateria,
    'caja_unicel': caja_unicel,
    'barril_oxido': barril_oxido,
}


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
    targets = list(MODELOS.keys()) if (not args or args[0] == 'all') else args
    for name in targets:
        if name not in MODELOS:
            print(f'Modelo desconocido: {name}', file=sys.stderr)
            sys.exit(1)
        limpiar()
        MODELOS[name]()
