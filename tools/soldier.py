"""Soldier builder: MakeHuman CC0 base, fitted uniform and gear, UE style skeleton. usage: soldier.py <variant> | arms"""
import sys, os, math, json, gzip
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Matrix, Vector, bvhtree, kdtree
from mapkit import save_dict, WORK, source
import cuffs
MH = source('mpfb2/src/mpfb/data', 'Clone https://github.com/makehumancommunity/mpfb2 into .cache/src (CC0 base mesh)') + '/'
# palette ids shared with actors/gear.gdshader
G = ['cloth', 'vest', 'pouch', 'strap', 'helmet', 'rubber', 'boot', 'glove', 'skin', 'lens', 'metal', 'scarf', 'plastic', 'patch', 'light', 'hair']
def tgt(name):
    o = {}
    for l in gzip.open(MH + 'targets/' + name + '.target.gz', 'rt'):
        q = l.split()
        if len(q) == 4 and not l.startswith('#'): o[int(q[0])] = [float(x) for x in q[1:]]
    return o
class Body:
    def __init__(s, morphs):
        V, F, grp = [], [], {}; g = None
        for l in open(MH + '3dobjs/base.obj'):
            if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('g '): g = l.split()[1]; grp.setdefault(g, [])
            elif l.startswith('f '): f = [int(x.split('/')[0]) - 1 for x in l.split()[1:]]; grp[g].append(f)
        V = np.array(V)
        for n, w in morphs:
            for i, d in tgt(n).items(): V[i] += np.array(d) * w
        body = grp['body']; bv = np.unique(np.concatenate([np.array(f) for f in body])); lo = V[bv][:, 1].min(); V[:, 1] -= lo; V *= .1; s.V = V; s.F = body
        s.J = {k[6:]: V[np.unique(np.concatenate([np.array(f) for f in v]))].mean(0) for k, v in grp.items() if k.startswith('joint-')}
        rig = json.load(open(MH + 'rigs/standard/rig.game_engine.json')); s.bones = {}
        for n, b in rig.items():
            if n == 'Root': continue
            hd = s.J.get(b['head'].get('cube_name', '')[6:]); tl = s.J.get(b['tail'].get('cube_name', '')[6:]); s.bones[n] = dict(p=b['parent'] if b['parent'] != 'Root' else '', h=hd, t=tl)
        miss = [n for n, b in s.bones.items() if b['h'] is None or b['t'] is None]
        for n in miss: d = rig[n]; print('joint fallback', n, d['head'].get('strategy'), d['tail'].get('strategy'))
        s.order = []
        def rec(n):
            s.order.append(n); [rec(c) for c in s.bones if s.bones[c]['p'] == n]
        [rec(n) for n in s.bones if not s.bones[n]['p']]
        W = np.zeros((len(V), len(s.order))); ww = json.load(open(MH + 'rigs/standard/weights.game_engine.json'))['weights']
        for n, l in ww.items():
            if n in s.order:
                k = s.order.index(n)
                for i, w in l: W[i, k] = w
        W /= np.maximum(1e-6, W.sum(1))[:, None]; s.W = W; s.kd = kdtree.KDTree(len(bv)); [s.kd.insert(Vector(V[i]), int(i)) for i in bv]; s.kd.balance(); s.bv = bv
    def dom(s, i): return s.order[int(np.argmax(s.W[i]))]
    def weights_at(s, p, k=5):
        r = s.kd.find_n(Vector(p), k); w = np.zeros(len(s.order)); 
        for co, i, d in r: w += s.W[i] / (d + .002)
        return w / w.sum()
class Outfit:
    def __init__(s, body, name):
        bpy.ops.wm.read_factory_settings(use_empty=True); s.b = body; s.name = name; s.parts = []; s.mats = [bpy.data.materials.new(m) for m in G]; s.surf = []
    # Blender runs in the same Y up space here: nothing is imported or exported through its own axis conventions
    def mesh(s, V, F, name='p'): me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
    def mod(s, o, kind, **k):
        m = o.modifiers.new('m', kind)
        for a, v in k.items(): setattr(m, a, v)
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old); return o
    def finish_part(s, o, mat, rigid=None, tris=None, hi=None):
        if tris:
            o.data.calc_loop_triangles(); n = len(o.data.loop_triangles)
            if n > tris: s.mod(o, 'DECIMATE', ratio=tris / n)
        o.data.materials.clear(); [o.data.materials.append(m) for m in s.mats]; i = G.index(mat)
        for p in o.data.polygons: p.material_index = i; p.use_smooth = True
        s.parts.append(dict(o=o, rigid=rigid, hi=hi)); return o
    def region(s, pred, smooth=0, off=0.0, keep=.0, fn=None):
        """copy body faces selected by predicate on vertex index, smooth and inflate"""
        B = s.b; F = [f for f in B.F if all(pred(i) for i in f)]; u = np.unique(np.concatenate([np.array(f) for f in F])); m = {int(v): k for k, v in enumerate(u)}; V = B.V[u].copy(); F2 = [[m[int(i)] for i in f] for f in F]
        nb = [set() for _ in u]
        for f in F2:
            for a, b in zip(f, f[1:] + f[:1]): nb[a].add(b); nb[b].add(a)
        L = max(len(n) for n in nb); I = np.array([list(n) + [list(n)[0]] * (L - len(n)) for n in nb]); C = np.array([len(n) for n in nb], float)[:, None]; K = np.array([[1.0] * len(n) + [0.0] * (L - len(n)) for n in nb])[..., None]
        edge = {}
        for f in F2:
            for a, b in zip(f, f[1:] + f[:1]): e = (min(a, b), max(a, b)); edge[e] = edge.get(e, 0) + 1
        bd = np.zeros(len(u), bool)
        for (a, b), c in edge.items():
            if c == 1: bd[a] = bd[b] = True
        for it in range(smooth):
            avg = (V[I] * K).sum(1) / C; lam = .55 if it % 2 == 0 else -.0; V = np.where(bd[:, None], V, V + (avg - V) * .5)
        N = np.zeros_like(V)
        for f in F2:
            n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
            for i in f: N[i] += n
        N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]; o = off if fn is None else np.array([fn(p, n) for p, n in zip(V, N)])[:, None]; V = V + N * o; return s.mesh(V, F2), u
    def track(s, *obs):
        """surfaces that later pieces are fitted on"""
        s.surf += list(obs); bm = bmesh.new()
        for o in s.surf: bm.from_mesh(o.data)
        s.bvh = bvhtree.BVHTree.FromBMesh(bm); bm.free()
    def cast(s, p, d, far=1.0):
        h = s.bvh.ray_cast(Vector(p), Vector(d).normalized(), far); return (np.array(h[0]), np.array(h[1])) if h[0] is not None else (None, None)
    def patch(s, c, right, up, w, h, th, mat, n=(8, 8), off=.004, bevel=.004, smooth=6, corner=0.0, rigid=None, d=None, far=.5, seg=2, curve=1.0, tris=None, taper=1.0):
        """curved slab laid on the body: a grid is cast onto the surface from outside, relaxed, then thickened"""
        right, up = np.asarray(right, float), np.asarray(up, float); d = np.asarray(d if d is not None else np.cross(up, right), float); d /= np.linalg.norm(d); c = np.asarray(c, float); nx, ny = n; P = np.full((ny + 1, nx + 1, 3), np.nan)
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, v = i / nx * 2 - 1, j / ny * 2 - 1; k = 1 - (1 - taper) * (v * .5 + .5); q = c + right * u * w / 2 * k + up * v * h / 2; hit, _ = s.cast(q - d * .28, d, far)
                if hit is not None: P[j, i] = hit
        dep = (P - c) @ d; md = np.nanmedian(dep) if not np.isnan(dep).all() else 0.0; dep = np.where(np.isnan(dep), md, dep); dep = np.clip(dep, md - .07 * curve, md + .07 * curve)
        for _ in range(smooth):
            q = np.pad(dep, 1, mode='edge'); dep = (q[1:-1, 1:-1] * 2 + q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 6
        V, ids = [], {}; F = []
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, v = i / nx * 2 - 1, j / ny * 2 - 1; k = 1 - (1 - taper) * (v * .5 + .5); ids[i, j] = len(V); V.append(c + right * u * w / 2 * k + up * v * h / 2 + d * (dep[j, i] - off))
        for j in range(ny):
            for i in range(nx):
                if corner:
                    u, v = abs((i + .5) / nx * 2 - 1) * w / 2, ((j + .5) / ny * 2 - 1) * h / 2
                    if u + max(0, v) > w / 2 + h / 2 - corner: continue
                F.append((ids[i, j], ids[i + 1, j], ids[i + 1, j + 1], ids[i, j + 1]))
        o = s.mesh(V, F); s.mod(o, 'SOLIDIFY', thickness=th, offset=1.0 if s._facing(o, -d) else -1.0)
        if bevel: s.mod(o, 'BEVEL', width=bevel, segments=seg, limit_method='ANGLE', angle_limit=math.radians(38))
        return s.finish_part(o, mat, rigid if rigid is not None else c, tris)
    def _facing(s, o, d): n = sum((np.array(p.normal) * p.area for p in o.data.polygons), np.zeros(3)); return n @ d > 0
    def box(s, c, right, up, size, mat, bevel=.006, seg=2, rigid=None, taper=None):
        right, up = np.asarray(right, float), np.asarray(up, float); right /= np.linalg.norm(right); up = up - right * (up @ right); up /= np.linalg.norm(up); f = np.cross(right, up); V = []; w, h, d = np.asarray(size) / 2
        for z in (-1, 1):
            for y in (-1, 1):
                for x in (-1, 1): k = taper if (taper and z > 0) else 1; V.append(np.asarray(c) + right * x * w * k + up * y * h * k + f * z * d)
        o = s.mesh(V, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]); s._recalc(o)
        if bevel: s.mod(o, 'BEVEL', width=bevel, segments=seg, limit_method='NONE')
        return s.finish_part(o, mat, rigid if rigid is not None else np.asarray(c))
    def _recalc(s, o): bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    def on(s, p, d, lift=0.0, bk=.3):
        """surface frame at the hit of a ray toward the body"""
        h, n = s.cast(np.asarray(p, float) - np.asarray(d, float) * bk, d); 
        if h is None: h, n = np.asarray(p, float), -np.asarray(d, float)
        if n @ np.asarray(d) > 0: n = -n
        return h + n * lift, n
    def pouch(s, p, d, w, h, t, mat='pouch', flap=True, lift=0.0, tilt=None, up=(0, 1, 0), nmix=.5, strap=True, bevel=.007, bk=.3):
        c, n = s.on(p, d, 0.0, bk); d = np.asarray(d, float); n = n * nmix - d * (1 - nmix); n /= np.linalg.norm(n); up = np.asarray(up, float); up = up - n * (up @ n); up /= np.linalg.norm(up); r = np.cross(up, n); q = c + n * (t / 2 - .004 + lift); s.box(q, r, up, (w, h, t), mat, bevel, 1, rigid=c)
        if flap: s.box(q + up * (h * .36) + n * (t * .5 - .002), r, up, (w * 1.03, h * .34, .008), mat, .0025, 1, rigid=c); s.box(q + up * (h * .5 - .002), r, up, (w * 1.02, .009, t * 1.02), mat, 0, 1, rigid=c)
        if strap: s.box(q + up * (h * .02) + n * (t * .5 + .002), r, up, (min(.022, w * .4), h * .62, .004), 'strap', 0, 1, rigid=c); s.box(q - up * (h * .06) + n * (t * .5 + .006), r, up, (min(.026, w * .5), .017, .007), 'plastic', 0, 1, rigid=c)
        return c, n, up, r
    def band(s, src, y0, y1, th, mat, pred=None, plane=None, off=.002, tris=700, rigid=None):
        """closed strap cut out of a fitted surface between two heights (or planes)"""
        bm = bmesh.new(); bm.from_mesh(src.data)
        P = plane or [((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, -1, 0))]
        for co, no in P: g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no, clear_inner=True, clear_outer=False)
        if pred: bmesh.ops.delete(bm, geom=[f for f in bm.faces if not pred(np.array(f.calc_center_median()))], context='FACES')
        bm.normal_update()
        for v in bm.verts: v.co += v.normal * off
        me = bpy.data.meshes.new('band'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('band', me); bpy.context.collection.objects.link(o)
        if not len(me.polygons): bpy.data.objects.remove(o); return None
        s.mod(o, 'SOLIDIFY', thickness=th, offset=1.0); s.mod(o, 'BEVEL', width=min(.004, th * .4), segments=1, limit_method='ANGLE', angle_limit=math.radians(50)); return s.finish_part(o, mat, rigid, tris)
    def tube(s, pts, r, mat, seg=8, rigid=None, flat=1.0):
        V, F = [], []; P = [np.asarray(p, float) for p in pts]; ref = None
        for i, p in enumerate(P):
            d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d); ref = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)) if ref is None else ref - d * (ref @ d); ref /= np.linalg.norm(ref); b = np.cross(d, ref)
            for k in range(seg): a = 2 * math.pi * k / seg; V.append(p + (ref * math.cos(a) + b * math.sin(a) * flat) * r)
        for i in range(len(P) - 1):
            for k in range(seg): F.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
        F += [tuple(range(seg))[::-1], tuple(range((len(P) - 1) * seg, len(P) * seg))]; o = s.mesh(V, F); s._recalc(o); return s.finish_part(o, mat, rigid)
    def ellipsoid(s, c, r, seg=28, rings=16, power=2.0):
        V, F = [], []; se = lambda q: math.copysign(abs(q) ** (2 / power), q)
        for j in range(rings + 1):
            b = math.pi * (j / rings - .5)
            for i in range(seg): a = 2 * math.pi * i / seg; V.append((c[0] + r[0] * se(math.cos(b) * math.sin(a)), c[1] + r[1] * math.sin(b), c[2] + r[2] * se(math.cos(b) * math.cos(a))))
        for j in range(rings):
            for i in range(seg): F.append((j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i))
        o = s.mesh(V, F); s.mod(o, 'WELD', merge_threshold=1e-5); s._recalc(o); return o
    # ---- export: join, unwrap, bake wear/ao/normal, weights
    def build(s, res=1024, spp=6, budget=None, wrinkle=True):
        for p in s.parts: s.mod(p['o'], 'TRIANGULATE')
        # vertex weights before joining
        order = s.b.order
        for p in s.parts:
            o = p['o']; co = np.array([v.co for v in o.data.vertices]); rg = p['rigid']
            if rg is None: w = np.array([s.b.weights_at(q) for q in co])
            elif isinstance(rg, str): w = np.zeros((len(co), len(order))); w[:, order.index(rg)] = 1
            elif isinstance(rg, dict): w = np.zeros((len(co), len(order))); [w.__setitem__((slice(None), order.index(k)), v) for k, v in rg.items()]
            else: w = np.tile(s.b.weights_at(rg, 12), (len(co), 1))
            p['w'] = w
        s.hi = [p['hi'] for p in s.parts if p.get('hi')]
        bpy.ops.object.select_all(action='DESELECT'); n0 = 0; W = []; tri = 0
        for p in s.parts: p['o'].select_set(True); W.append(p['w'])
        # keep weights through the join with vertex attributes
        for p in s.parts:
            o = p['o']; top = np.argsort(-p['w'], axis=1)[:, :4]; wt = np.take_along_axis(p['w'], top, 1); wt /= wt.sum(1, keepdims=True)
            for k in range(4): a = o.data.attributes.new(f'j{k}', 'INT', 'POINT'); a.data.foreach_set('value', top[:, k].astype(np.int32)); a = o.data.attributes.new(f'w{k}', 'FLOAT', 'POINT'); a.data.foreach_set('value', wt[:, k].astype(np.float32))
        bpy.context.view_layer.objects.active = s.parts[0]['o']; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; s.mod(o, 'WEIGHTED_NORMAL', keep_sharp=True, weight=60) if False else None
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UV'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.003, area_weight=.3); bpy.ops.object.mode_set(mode='OBJECT')
        s._bake(o, res, spp); s._export(o)
    def _bake(s, o, res, spp):
        import cv2
        sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False
        mt = bpy.data.materials.new('bake'); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; out = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .07; ao.samples = 8
        ed = N('ShaderNodeAmbientOcclusion'); ed.inside = True; ed.only_local = True; ed.samples = 8; ed.inputs['Distance'].default_value = .004; inv = N('ShaderNodeInvert'); L(ed.outputs['AO'], inv.inputs['Color']); cb = N('ShaderNodeCombineColor'); L(inv.outputs[0], cb.inputs[0]); L(ao.outputs['AO'], cb.inputs[1]); L(cb.outputs[0], em.inputs[0]); tex = N('ShaderNodeTexImage'); bs = N('ShaderNodeBsdfDiffuse')
        # cloth folds: stretched noise driven by rest position, stronger where the uniform bunches up
        at = N('ShaderNodeAttribute'); at.attribute_name = 'fold'; ge = N('ShaderNodeNewGeometry'); bp = N('ShaderNodeBump'); bp.inputs['Distance'].default_value = .020
        w1 = N('ShaderNodeTexNoise'); w1.inputs['Scale'].default_value = 9.0; w1.inputs['Detail'].default_value = 3.0; w1.inputs['Distortion'].default_value = 1.1; mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.8, 2.3, .8); L(ge.outputs['Position'], mp.inputs['Vector']); L(mp.outputs[0], w1.inputs['Vector'])
        mth = N('ShaderNodeMath'); mth.operation = 'SUBTRACT'; mth.inputs[1].default_value = .5; L(w1.outputs[0], mth.inputs[0]); ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L(mth.outputs[0], ab.inputs[0]); sq = N('ShaderNodeMath'); sq.operation = 'POWER'; sq.inputs[1].default_value = .55; L(ab.outputs[0], sq.inputs[0]); ml = N('ShaderNodeMath'); ml.operation = 'MULTIPLY'; L(sq.outputs[0], ml.inputs[0]); L(at.outputs['Fac'], ml.inputs[1]); L(ml.outputs[0], bp.inputs['Height'])
        bv = N('ShaderNodeBevel'); bv.samples = 6; bv.inputs['Radius'].default_value = .0035; L(bv.outputs[0], bp.inputs['Normal']); L(bp.outputs[0], bs.inputs['Normal'])
        me = o.data; co = np.array([v.co for v in me.vertices]); mi = np.zeros(len(co), int); 
        for p in me.polygons:
            for v in p.vertices: mi[v] = p.material_index
        J = s.b.J; fold = np.zeros(len(co)); joints = [(J['l-elbow'], .15), (J['r-elbow'], .15), (J['l-knee'], .15), (J['r-knee'], .15), (J['l-ankle'] + [0, .16, 0], .12), (J['r-ankle'] + [0, .16, 0], .12), (J['l-shoulder'], .16), (J['r-shoulder'], .16), (J['pelvis'] + [0, .12, 0], .16), (J['pelvis'] - [0, .10, 0], .16)]
        for p, r in joints: fold = np.maximum(fold, np.exp(-((co - p) ** 2).sum(1) / (r * r)))
        fold = (.30 + .75 * fold) * np.isin(mi, [0]) + .35 * np.isin(mi, [11]) + .12 * np.isin(mi, [1, 2]); a = me.attributes.new('fold', 'FLOAT', 'POINT'); a.data.foreach_set('value', fold.astype(np.float32))
        orig = list(me.materials); 
        for i in range(len(me.materials)): me.materials[i] = mt
        r = {}
        for kind in ('mask', 'nrm'):
            im = bpy.data.images.new(kind, res, res, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.generated_color = (0, 1, 1, 1) if kind == 'mask' else (.5, .5, 1, 1); tex.image = im; nt.nodes.active = tex; L((em if kind == 'mask' else bs).outputs[0], out.inputs[0]); sc.cycles.samples = spp if kind == 'mask' else 3; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='EMIT' if kind == 'mask' else 'NORMAL', use_clear=True, margin=5); a = np.empty(res * res * 4, np.float32); im.pixels.foreach_get(a); r[kind] = a.reshape(res, res, 4)[::-1]
        for i, m in enumerate(orig): me.materials[i] = m
        m, n = r['mask'], r['nrm']; m = cv2.GaussianBlur(m, (0, 0), 1.0); x = np.dstack([m[..., 0], m[..., 1], n[..., 0], n[..., 1]]); cv2.imwrite(f'{WORK}/chr/{s.name}.png', (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)[..., [2, 1, 0, 3]])
    def _export(s, o):
        me = o.data; me.calc_loop_triangles(); me.calc_tangents(); nl = len(me.loops); nv = len(me.vertices); f = lambda coll, a, n, t=np.float32: (lambda b: (coll.foreach_get(a, b), b)[1])(np.empty(n, t)); co = f(me.vertices, 'co', nv * 3).reshape(-1, 3); vi = f(me.loops, 'vertex_index', nl, np.int32); no = f(me.loops, 'normal', nl * 3).reshape(-1, 3); ta = f(me.loops, 'tangent', nl * 3).reshape(-1, 3); bs = f(me.loops, 'bitangent_sign', nl); uv = f(me.uv_layers[0].data, 'uv', nl * 2).reshape(-1, 2) * [1, -1] + [0, 1]; lt = f(me.loop_triangles, 'loops', len(me.loop_triangles) * 3, np.int32); mi = f(me.loop_triangles, 'material_index', len(me.loop_triangles), np.int32); mi = np.array([G.index(m.name.split('.')[0]) for m in me.materials])[mi]
        jn = np.stack([f(me.attributes[f'j{k}'].data, 'value', nv, np.int32) for k in range(4)], 1); wt = np.stack([f(me.attributes[f'w{k}'].data, 'value', nv) for k in range(4)], 1); wt /= wt.sum(1, keepdims=True)
        lm = np.empty(nl, np.int32); lm[lt] = np.repeat(mi, 3); V = co[vi]
        # camo coordinates from the rest pose, one dominant axis per triangle
        t = lt.reshape(-1, 3); fn = np.abs(np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])); ax = np.where(fn[:, 0] > fn[:, 2] * 1.0, 0, 2); uv2 = np.zeros((nl, 2)); q = V[t.ravel()]; a = np.repeat(ax, 3); uv2[t.ravel()] = np.where(a[:, None] == 0, q[:, [2, 1]] + [.37, 0], q[:, [0, 1]])
        key = np.concatenate([np.round(V, 5), np.round(no, 2), np.round(uv, 5), np.round(uv2, 4), bs[:, None], lm[:, None]], 1)[lt]; _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); src = lt[ix]; tr = inv.reshape(-1, 3); tr = tr[(tr[:, 0] != tr[:, 1]) & (tr[:, 1] != tr[:, 2]) & (tr[:, 0] != tr[:, 2])]
        # model faces +Z in MakeHuman; Godot forward is -Z
        R = np.array([-1., 1., -1.]); B = s.b; D = dict(v=V[src] * R, n=no[src] * R, t=np.c_[ta[src] * R, bs[src]], uv=uv[src], uv2=uv2[src], m=lm[src].astype(np.int32), i=tr[:, [0, 2, 1]].astype(np.int32), j=jn[vi[src]].astype(np.int32), w=wt[vi[src]].astype(np.float32)); D = cuffs.close(D)[0]; save_dict(f'{WORK}/chr/{s.name}.bin', D)
        json.dump(dict(bones=[dict(name=n, parent=B.bones[n]['p'], head=(B.bones[n]['h'] * R).tolist(), tail=(B.bones[n]['t'] * R).tolist()) for n in B.order], tris=len(D['i']), verts=len(D['v']), cuffs=True), open(f'{WORK}/chr/{s.name}.json', 'w')); print(s.name, 'tris', len(tr), 'verts', len(src), flush=True)

MORPH = [('macrodetails/universal-male-young-maxmuscle-averageweight', .55), ('macrodetails/universal-male-young-averagemuscle-averageweight', .45), ('macrodetails/caucasian-male-young', .7), ('macrodetails/african-male-young', .3), ('macrodetails/proportions/male-young-averagemuscle-averageweight-idealproportions', .5)]
def dress(name, head='helmet', vest='plate', pack=False, scarf=False, sleeves=True):
    B = Body(MORPH); s = Outfit(B, name); J, V, W, O = B.J, B.V, B.W, B.order; L = lambda n: O.index(n); dom = np.array([O[k] for k in W.argmax(1)]); hd = {'hand_l', 'hand_r'} | {n for n in O if any(n.startswith(f) for f in ('index', 'middle', 'ring', 'pinky', 'thumb'))}; ft = {'foot_l', 'foot_r', 'ball_l', 'ball_r'}
    ankle, knee, wristl, hipy = J['l-ankle'][1], J['l-knee'][1], J['l-hand'], J['pelvis'][1]; top = V[B.bv][:, 1].max(); neck = J['neck'][1] if 'neck' in J else B.bones['neck_01']['h'][1]; waist = B.bones['spine_01']['h'][1] + .02
    ishand = np.array([d in hd for d in dom]); isfoot = np.array([d in ft for d in dom]); ishead = (V[:, 1] > neck + .035) & np.isin(dom, ['head', 'neck_01'])
    # ---- skin
    chin = J['head'][1] - .03 if 'head' in J else neck + .06
    ey = (J['l-eye'][1] + J['r-eye'][1]) / 2; o, _ = s.region(lambda i: ishead[i] and abs(V[i][1] - ey) < .055 and V[i][2] > J['l-eye'][2] - .055); s.finish_part(o, 'skin', 'head', 420)
    # ---- shirt and trousers
    arm = np.isin(dom, ['upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r']); leg = np.isin(dom, ['thigh_l', 'thigh_r', 'calf_l', 'calf_r'])
    def shirt_off(p, n): return .013 + .006 * max(0, 1 - abs(p[1] - waist) / .12)
    shirt, _ = s.region(lambda i: not ishand[i] and not isfoot[i] and not ishead[i] and V[i][1] > hipy - .02 and not leg[i], 14, fn=shirt_off); 
    def pant_off(p, n): k = max(0, 1 - abs(p[1] - knee) / .16); b = max(0, 1 - abs(p[1] - (ankle + .17)) / .08); return .012 + .006 * k + .018 * b + .008 * (p[1] < knee - .05)
    pants, _ = s.region(lambda i: (leg[i] or dom[i] in ('pelvis', 'spine_01')) and ankle + .12 < V[i][1] < waist + .05, 12, fn=pant_off)
    s.track(shirt, pants); fs = s.mesh([v.co for v in shirt.data.vertices], [p.vertices for p in shirt.data.polygons]); fp = s.mesh([v.co for v in pants.data.vertices], [p.vertices for p in pants.data.polygons]); s.finish_part(shirt, 'cloth', None, 1700); s.finish_part(pants, 'cloth', None, 1500)
    # collar
    c = B.bones['neck_01']['h']; s.band(fs, neck - .02, neck + .05, .006, 'cloth', off=.006, tris=260) if False else None
    # ---- boots: hull of the foot, relaxed, with a separate sole
    from scipy.spatial import ConvexHull
    for sd in ('l', 'r'):
        idx = [i for i in B.bv if dom[i] in (f'foot_{sd}', f'ball_{sd}') and V[i][1] < ankle + .03]; p = V[idx]; c = p.mean(0); q = p + (p - c) / np.maximum(.03, np.linalg.norm(p - c, axis=1))[:, None] * .009; q[:, 1] = np.maximum(q[:, 1], .022); h = ConvexHull(q); o = s.mesh(q, h.simplices); s._recalc(o); s.mod(o, 'REMESH', mode='SMOOTH', octree_depth=5, scale=.95, use_smooth_shade=True); s.mod(o, 'SMOOTH', iterations=9, factor=.6); s.finish_part(o, 'boot', f'foot_{sd}' if False else None, 620)
        shaft, _ = s.region(lambda i, sd=sd: dom[i] in (f'calf_{sd}', f'foot_{sd}') and ankle - .03 < V[i][1] < ankle + .175, 10, fn=lambda p, n: .013); s.mod(shaft, 'SOLIDIFY', thickness=.004, offset=1.0); s.finish_part(shaft, 'boot', None, 420)
        ys = q[q[:, 1] < .06][:, [0, 2]]; hh = ConvexHull(ys); ring = ys[hh.vertices]; cc = ring.mean(0); ring = cc + (ring - cc) * 1.045; n = len(ring); SV = [(x, y, z) for y in (.0, .030) for x, z in ring]; o = s.mesh(SV, [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); s._recalc(o); s.mod(o, 'BEVEL', width=.005, segments=2, limit_method='ANGLE', angle_limit=math.radians(50)); s.finish_part(o, 'rubber', None, 260)
        s.track(o0 := shaft, s.parts[-3]['o'] if False else shaft)
        for k in range(7):
            y = ankle + .012 + k * .023; a = J[f'{sd}-ankle']; h1, _ = s.cast(np.array([a[0] - .021, y, a[2] + .22]), (0, 0, -1), .4); h2, _ = s.cast(np.array([a[0] + .021, y + .012, a[2] + .22]), (0, 0, -1), .4)
            if h1 is not None and h2 is not None: s.tube([h1 + [0, 0, .003], (h1 + h2) / 2 + [0, 0, .006], h2 + [0, 0, .003]], .0028, 'strap', 4, rigid=f'calf_{sd}')
        s.band(shaft, ankle + .150, ankle + .172, .006, 'rubber', tris=130)
        # knee pads
        kn = J[f'{sd}-knee']; s.patch(kn + [0, -.005, .10], (1, 0, 0), (0, 1, 0), .135, .17, .016, 'plastic', (6, 7), .003, .005, 5, corner=.045, d=(0, 0, -1), rigid={f'calf_{sd}': .45, f'thigh_{sd}': .55}); s.patch(kn + [0, .0, .12], (1, 0, 0), (0, 1, 0), .085, .10, .024, 'rubber', (4, 4), .004, .006, 5, d=(0, 0, -1), rigid={f'calf_{sd}': .45, f'thigh_{sd}': .55})
        for dy in (.055, -.055): s.band(fp, kn[1] + dy - .011, kn[1] + dy + .011, .004, 'strap', pred=lambda c, x=kn[0]: abs(c[0] - x) < .13, tris=150)
    # ---- gloves
    for sd in ('l', 'r'):
        hn = {n for n in hd if n.endswith('_' + sd)}; wr = J[f'{sd}-hand']; el = J[f'{sd}-elbow']; ax = (wr - el) / np.linalg.norm(wr - el); o, _ = s.region(lambda i: (dom[i] in hn) or (dom[i] == f'lowerarm_{sd}' and (V[i] - wr) @ ax > -.055), 1, fn=lambda p, n: .0032); s.finish_part(o, 'glove', None, 760)
    if vest: carrier(s, B, fs, vest, waist, neck)
    # ---- belt and hip gear
    s.band(fp, waist - .035, waist + .012, .007, 'strap', tris=320); s.track(*[p['o'] for p in s.parts if p['o'].name.startswith('band')][-1:])
    s.box(s.on((0, waist - .012, .2), (0, 0, -1), .008)[0], (1, 0, 0), (0, 1, 0), (.055, .042, .012), 'metal', .004)
    for x, z, dx, dz, w, h, t in ((.19, .04, -1, -.25, .085, .12, .055), (-.19, .05, 1, -.3, .07, .10, .05), (.13, -.16, -.6, 1, .11, .13, .06), (-.10, -.18, .4, 1, .12, .10, .06)): d = np.array([dx, 0, dz], float); s.pouch((x, waist - .055, z), d / np.linalg.norm(d), w, h, t, 'pouch', bk=.02)
    # thigh holster (right leg is -X in this space)
    hp = J['r-upper-leg']; q, n = s.on((hp[0] - .2, hipy - .16, hp[2] + .01), (1, 0, 0)); s.box(q + n * .022, (0, 0, 1), (0, 1, .08), (.075, .20, .038), 'plastic', .008, rigid='thigh_r'); s.box(q + n * .030 + [0, .115, -.012], (0, 0, 1), (0, 1, -.35), (.048, .085, .028), 'rubber', .008, rigid='thigh_r'); s.box(q + n * .004 + [0, .02, 0], (0, 0, 1), (0, 1, 0), (.12, .15, .010), 'strap', .004, rigid='thigh_r')
    for dy in (-.13, -.21): s.band(fp, hipy + dy - .013, hipy + dy + .013, .004, 'strap', pred=lambda c: c[0] < -.012, tris=150)
    headgear(s, B, head, scarf, neck, top); 
    for sd, sx in (('l', 1), ('r', -1)):  # shoulder patches
        sh = J[f'{sd}-shoulder']; el = J[f'{sd}-elbow']; m = sh * .62 + el * .38; ax = (el - sh) / np.linalg.norm(el - sh); out = np.array([sx * .8, .55, 0]); out -= ax * (out @ ax); out /= np.linalg.norm(out); s.patch(m, np.cross(-ax, out) * -1, -ax, .062, .062, .003, 'patch', (3, 3), .003, .001, 3, d=-out)
    if pack: backpack(s, B, waist, neck)
    s.build()

def carrier(s, B, fs, kind, waist, neck):
    J = B.J; ch = B.bones['spine_03']['h']; y0, y1 = waist + .055, neck - .055; sh = J['l-shoulder'][0]
    # soft shell around the torso, cut clean with planes so the hem and arm holes are straight
    def shell(p):
        ax = abs(p[0]); arm = ax > sh * .80 + max(0, (p[1] - (y1 - .14))) * -.55; return not arm
    P = [((0, y0, 0), (0, 1, 0)), ((0, neck + .012, 0), (0, -1, 0)), ((sh * .86, 0, 0), (-1, 0, 0)), ((-sh * .86, 0, 0), (1, 0, 0))]
    v = s.band(fs, 0, 0, .014, 'vest', plane=P, off=.004, tris=1500, pred=lambda c: not (abs(c[0]) > sh * .60 and c[1] > y1 - .10 and False)); s.track(v)
    my = (y0 + y1) / 2 + .02; f, b = (0, 0, -1), (0, 0, 1)
    if kind in ('plate', 'heavy'):
        s.patch((0, my + .015, .25), (1, 0, 0), (0, 1, 0), .265, .315, .024, 'vest', (8, 8), .002, .007, 10, corner=.07, d=f); s.patch((0, my + .02, -.25), (-1, 0, 0), (0, 1, 0), .275, .33, .024, 'vest', (8, 8), .002, .007, 10, corner=.07, d=b); s.track(*[p['o'] for p in s.parts[-2:]])
        for i in range(6): s.patch((0, my - .10 + i * .042, .27), (1, 0, 0), (0, 1, 0), .235, .017, .0026, 'strap', (8, 1), .0015, 0, 3, d=f)
        for i in range(6): s.patch((0, my - .12 + i * .046, -.27), (-1, 0, 0), (0, 1, 0), .24, .017, .0026, 'strap', (8, 1), .0015, 0, 3, d=b)
        for i in (-1, 0, 1): s.pouch((i * .082, y0 + .085, .3), f, .074, .145, .040, 'pouch', nmix=.25)
        for i in (-1, 0, 1): s.box(s.on((i * .082, y0 + .170, .3), f)[0] + [0, -.012, .022], (1, 0, 0), (0, 1, -.06), (.058, .06, .022), 'plastic', .004)
        s.pouch((.06, my + .125, .3), f, .10, .062, .022, 'pouch', strap=False); s.patch((-.062, my + .128, .28), (1, 0, 0), (0, 1, 0), .088, .034, .004, 'patch', (3, 2), .002, .001, 2, d=f)
        c, n, u, r = s.pouch((-.145, y0 + .13, .25), (.45, 0, -.9), .062, .15, .042, 'pouch', nmix=.6); s.box(c + n * .02 + u * .088, r, u, (.045, .05, .028), 'plastic', .005, rigid=c); s.tube([c + n * .02 + u * .1 + r * .012, c + n * .015 + u * .22 + r * .014, c + n * .0 + u * .36 + r * .02], .0042, 'rubber', 6, rigid=c)
    else:  # chest rig
        for i in range(-2, 3): s.pouch((i * .070, y0 + .10, .3), (-i * .16, 0, -1), .064, .150, .036, 'pouch', nmix=.5)
        for i in (-1, 1): s.pouch((i * .06, my + .10, .3), f, .085, .07, .024, 'pouch', strap=False)
        s.patch((0, my + .04, -.25), (-1, 0, 0), (0, 1, 0), .20, .22, .012, 'vest', (6, 6), .002, .004, 8, corner=.05, d=b); s.track(s.parts[-1]['o'])
        for i in range(4): s.patch((0, my - .03 + i * .046, -.27), (-1, 0, 0), (0, 1, 0), .17, .017, .0026, 'strap', (6, 1), .0015, 0, 3, d=b)
    for sx in (1, -1):  # side pouches, shoulder pads
        d = np.array([-sx, 0, -.12]); s.pouch((sx * .25, y0 + .085, .02), d / np.linalg.norm(d), .10, .13, .045, 'pouch', nmix=.6, bk=.0)
        s.patch((sx * .098, neck + .10, -.01), (1, 0, 0), (0, 0, 1), .068, .19, .013, 'strap', (3, 8), .002, .004, 4, d=(0, -1, 0), far=.6, curve=2.0, rigid=np.array([sx * .098, neck - .02, 0]))
    if kind == 'heavy':
        s.patch((0, y0 - .06, .22), (1, 0, 0), (0, 1, 0), .16, .15, .014, 'vest', (5, 5), .012, .005, 8, corner=.03, d=f, rigid='pelvis')
        for sx in (1, -1): sh_ = J['l-shoulder' if sx > 0 else 'r-shoulder']; el = J['l-elbow' if sx > 0 else 'r-elbow']; m = sh_ * .82 + el * .18; ax = (el - sh_) / np.linalg.norm(el - sh_); out = np.array([sx * .75, .66, 0]); out -= ax * (out @ ax); out /= np.linalg.norm(out); s.patch(m, np.cross(-ax, out) * -1, -ax, .16, .15, .014, 'vest', (6, 6), .004, .005, 6, corner=.03, d=-out, rigid=f'upperarm_{"l" if sx > 0 else "r"}')

def headgear(s, B, kind, scarf, neck, top):
    V, J = B.V, B.J; hb = [i for i in B.bv if B.dom(i) == 'head']; h = V[hb]; hi, lo = h.max(0), h.min(0); eye = (J['l-eye'] + J['r-eye']) / 2; c = np.array([0, eye[1] + .018, (hi[2] + lo[2]) / 2 - .004]); r = np.array([(hi[0] - lo[0]) / 2 * .93 + .016, top - c[1] + .024, (hi[2] - lo[2]) / 2 + .012]); H = 'head'
    ear = np.array([(hi[0] - lo[0]) / 2 * .94, eye[1] - .012, c[2] - .008])
    if kind in ('helmet', 'helmet_nvg', 'bump'):
        def make(k, th, mat, front, back, side, bev=.003, seg=30, tris=900):
            o = s.ellipsoid(c, r * k, seg, 18, 2.25); bm = bmesh.new(); bm.from_mesh(o.data)
            for co, no in (((0, front, c[2] + r[2]), (0, 1, -.42)), ((0, back, c[2] - r[2] * .5), (0, 1, 0))): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)
            for sx in (1, -1): # raised ear cut
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda q: q.x * sx > 0 and q.y < side and abs(q.z - ear[2]) < .062)(f.calc_center_median())], context='FACES')
            bm.to_mesh(o.data); bm.free(); s.mod(o, 'SMOOTH', iterations=2, factor=.3); s.mod(o, 'SOLIDIFY', thickness=th, offset=1.0); s.mod(o, 'BEVEL', width=bev, segments=2, limit_method='ANGLE', angle_limit=math.radians(48)); return s.finish_part(o, mat, H, tris)
        hel = make(1.0, .010, 'helmet', eye[1] + .050, eye[1] - .045, eye[1] + .020); s.surf = []; s.track(hel); f = (0, 0, -1)
        s.patch((0, eye[1] + .098, .3), (1, 0, 0), (0, 1, 0), .050, .050, .010, 'plastic', (3, 3), .002, .003, 3, d=f, rigid=H); s.box(s.on((0, eye[1] + .098, .3), f, .014)[0], (1, 0, 0), (0, 1, 0), (.026, .030, .010), 'metal', .003, rigid=H)
        for sx in (1, -1):
            s.patch((sx * .3, eye[1] + .062, c[2] + .01), (0, 0, -sx), (0, 1, 0), .135, .018, .009, 'plastic', (7, 1), .002, .002, 3, d=(-sx, 0, 0), rigid=H); s.patch((sx * .25, eye[1] + .118, c[2] - .01), (0, 0, -sx), (0, 1, 0), .085, .038, .0025, 'patch' if sx > 0 else 'strap', (4, 2), .001, 0, 3, d=(-sx, -.35, 0), rigid=H)
        s.patch((0, top + .2, c[2]), (1, 0, 0), (0, 0, 1), .07, .10, .0025, 'strap', (4, 5), .001, 0, 3, d=(0, -1, 0), rigid=H); s.pouch((0, eye[1] + .058, -.3), (0, 0, 1), .075, .055, .022, 'plastic', flap=False, strap=False, bevel=.006)
        s.parts[-1]['rigid'] = H
        if kind == 'helmet_nvg':
            q = s.on((0, eye[1] + .10, .3), f, .03)[0]; s.box(q + [0, .018, .012], (1, 0, 0), (0, 1, 0), (.030, .034, .05), 'plastic', .004, rigid=H)
            for sx in (1, -1): s.tube([q + [sx * .031, .052, .0], q + [sx * .031, .060, .058]], .0195, 'plastic', 16, rigid=H); s.tube([q + [sx * .031, .060, .056], q + [sx * .031, .0612, .066]], .0215, 'plastic', 16, rigid=H); s.tube([q + [sx * .031, .0608, .0655], q + [sx * .031, .061, .0668]], .0165, 'lens', 16, rigid=H); s.box(q + [sx * .031, .038, .022], (1, 0, 0), (0, 1, 0), (.018, .022, .03), 'plastic', .003, rigid=H)
        else:  # goggles parked on the shell
            g = s.patch((0, eye[1] + .092, .34), (1, 0, 0), (0, 1, 0), .175, .074, .022, 'rubber', (10, 3), .012, .012, 3, d=f, rigid=H, seg=2) if kind == 'helmet' else None
            if g: s.patch((0, eye[1] + .092, .36), (1, 0, 0), (0, 1, 0), .150, .052, .008, 'lens', (10, 2), .030, .007, 3, d=f, rigid=H)
    elif kind == 'cap':
        o, _ = s.region(lambda i: B.dom(i) == 'head' and V[i][1] > eye[1] + .035 - (V[i][2] - c[2]) * -.05, 8, fn=lambda p, n: .010); s.finish_part(o, 'cloth', H, 420); s.track(o); bV, bF = [], []; n = 12
        for k in range(n + 1): a = math.pi * (k / n - .5) * .82; x = math.sin(a) * r[0] * .98; z = c[2] + math.cos(a) * r[2] * 1.0; bV += [(x, eye[1] + .050, z), (x * 1.02, eye[1] + .043 - .010 * math.cos(a) - abs(x) * .16, z + .068 * math.cos(a) ** .6)]
        for k in range(n): bF.append((k * 2, k * 2 + 1, k * 2 + 3, k * 2 + 2))
        o = s.mesh(bV, bF); s._recalc(o); s.mod(o, 'SOLIDIFY', thickness=.004, offset=0); s.finish_part(o, 'cloth', H)
    elif kind == 'hood':
        o, _ = s.region(lambda i: B.dom(i) in ('head', 'neck_01') and (V[i][1] > eye[1] + .03 or V[i][2] < c[2] + .035) and V[i][1] > neck + .02, 14, fn=lambda p, n: .016 + .012 * (p[2] < c[2])); s.mod(o, 'SOLIDIFY', thickness=.006, offset=1.0); s.finish_part(o, 'cloth', H, 700); s.track(o)
    # headset
    if kind != 'hood':
        for sx in (1, -1):
            q = np.array([sx * (ear[0] + .013), ear[1] - .004, ear[2]]); s.box(q, (0, 0, 1), (0, 1, 0), (.062, .078, .034), 'plastic', .013, 2, rigid=H); s.box(q + [sx * .017, 0, 0], (0, 0, 1), (0, 1, 0), (.040, .052, .010), 'rubber', .005, rigid=H)
            if kind in ('cap',): s.tube([q + [0, .035, 0], np.array([sx * r[0] * 1.02, top - .035, ear[2]]), np.array([0, top + .022, ear[2]])], .008, 'plastic', 8, rigid=H, flat=.5)
        q = np.array([ear[0] + .012, ear[1] - .035, ear[2] + .02]); s.tube([q, q + [-.002, -.022, .045], [ear[0] * .55, eye[1] - .092, hi[2] + .004]], .0032, 'plastic', 6, rigid=H); s.box((ear[0] * .50, eye[1] - .092, hi[2] + .008), (1, 0, 0), (0, 1, 0), (.026, .013, .012), 'rubber', .004, rigid=H)
    # balaclava / gaiter, glasses
    win = lambda p: abs(p[1] - eye[1]) < .024 and p[2] > c[2] + .02 and abs(p[0]) < .066
    o, _ = s.region(lambda i: B.dom(i) in ('head', 'neck_01', 'spine_03') and neck - .03 < V[i][1] and abs(V[i][0]) < .12 and not win(V[i]) and not (V[i][1] > eye[1] + .10), 9, fn=lambda p, n: .0055); s.finish_part(o, 'scarf', None, 1000)
    if scarf:
        for k in range(3): R0 = .085 + .010 * k; y = neck + .006 + k * .017; s.tube([(math.sin(a) * R0 * 1.05, y + .012 * math.sin(a * 2 + k * 2) + .010 * math.cos(a), math.cos(a) * R0 + .018 - k * .003) for a in np.linspace(0, 2 * math.pi, 22)], .021 - k * .002, 'scarf', 8, rigid={'neck_01': .5, 'spine_03': .5}, flat=.8)
    if kind != 'none':
        s.surf = []; o2, _ = s.region(lambda i: B.dom(i) == 'head', 4); s.track(o2); s.patch((0, eye[1] + .001, .3), (1, 0, 0), (0, 1, 0), .148, .040, .004, 'lens', (12, 2), .010, .0015, 8, d=(0, 0, -1), rigid=H); s.patch((0, eye[1] + .020, .3), (1, 0, 0), (0, 1, 0), .150, .008, .006, 'plastic', (12, 1), .010, .001, 8, d=(0, 0, -1), rigid=H); bpy.data.objects.remove(o2)
        for sx in (1, -1): s.tube([(sx * .073, eye[1] + .012, hi[2] - .045), (sx * (ear[0] + .002), eye[1] + .010, ear[2] + .02)], .0032, 'plastic', 6, rigid=H)

def backpack(s, B, waist, neck):
    c = np.array([0, (waist + neck) / 2 + .055, -.245]); s.box(c, (-1, 0, 0), (0, 1, 0), (.29, .40, .15), 'pouch', .035, 3, rigid='spine_03'); s.box(c + [0, -.045, -.085], (-1, 0, 0), (0, 1, 0), (.23, .24, .055), 'pouch', .02, 2, rigid='spine_03'); s.box(c + [0, .165, -.02], (-1, 0, 0), (0, 1, 0), (.27, .07, .14), 'pouch', .025, 2, rigid='spine_03')
    for sx in (1, -1): s.box(c + [sx * .165, -.06, .0], (0, 0, 1), (0, 1, 0), (.11, .20, .05), 'pouch', .016, 2, rigid='spine_03'); s.box(c + [sx * .075, .02, -.088], (-1, 0, 0), (0, 1, 0), (.022, .37, .006), 'strap', .002, 1, rigid='spine_03')
    s.tube([c + [-.18, .225, .02], c + [.18, .225, .02]], .042, 'cloth', 14, rigid='spine_03')
VAR = {'vanguard': dict(head='helmet', vest='plate'), 'spectre': dict(head='helmet_nvg', vest='heavy'), 'crimson': dict(head='hood', vest='rig', scarf=True), 'warlord': dict(head='cap', vest='plate', scarf=True), 'recon': dict(head='bump', vest='rig', pack=True)}
def arms():
    """first person arms: full resolution hands with glove panels and sleeves"""
    B = Body(MORPH); s = Outfit(B, 'arms'); V, W, O, J = B.V, B.W, B.order, B.J; dom = np.array([O[k] for k in W.argmax(1)]); fing = ('index', 'middle', 'ring', 'pinky', 'thumb')
    for sd in ('l', 'r'):
        hn = {f'hand_{sd}'} | {n for n in O if any(n.startswith(f) for f in fing) and n.endswith('_' + sd)}; wr, el = J[f'{sd}-hand'], J[f'{sd}-elbow']; ax = (wr - el) / np.linalg.norm(wr - el); o, _ = s.region(lambda i: dom[i] in hn or (dom[i] == f'lowerarm_{sd}' and (V[i] - wr) @ ax > -.05), 1, fn=lambda p, n: .0026); g = s.mesh([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]); s.finish_part(o, 'glove'); s.surf = []; s.track(g)
        k = [J[f'{sd}-finger-{i}-1'] for i in range(2, 6)]; m = (k[0] + k[3]) / 2; along = ((m - wr) / np.linalg.norm(m - wr)); across = (k[0] - k[3]) / np.linalg.norm(k[0] - k[3]); up = np.cross(along, across); up = up if up[1] > 0 else -up; up /= np.linalg.norm(up)
        # back of the hand plate, knuckle guard, wrist strap, finger armour
        s.patch(m * .62 + wr * .38 + up * .02, across, along, .066, .046, .0045, 'vest', (6, 5), .001, .0018, 4, d=-up, corner=.012, rigid=f'hand_{sd}'); s.patch(m + up * .02 - along * .006, across, along, .080, .024, .0085, 'plastic', (9, 3), .0008, .003, 2, d=-up, rigid=f'hand_{sd}')
        for i in range(2, 6):
            for a, b, ln, wd in ((1, 2, .60, .0145), (2, 3, .62, .013)):
                p, q = J[f'{sd}-finger-{i}-{a}'], J[f'{sd}-finger-{i}-{b}']; d = (q - p) / np.linalg.norm(q - p); u = up - d * (up @ d); u /= np.linalg.norm(u); nm = {2: 'index', 3: 'middle', 4: 'ring', 5: 'pinky'}[i]; s.patch((p + q) / 2 + d * .003, np.cross(d, u), d, wd * (1 if i < 5 else .85), np.linalg.norm(q - p) * ln, .0024, 'vest', (4, 4), .0006, .001, 2, d=-u, far=.4, rigid=f'{nm}_0{a}_{sd}')
        s.band(g, 0, 0, .0036, 'strap', plane=[(tuple(wr - ax * .034), tuple(ax)), (tuple(wr - ax * .008), tuple(-ax))], off=.0012, tris=260); q, n = s.on(wr - ax * .021 + up * .1, -up); s.box(q + n * .005, across, ax, (.026, .024, .005), 'rubber', .0015, rigid=f'lowerarm_{sd}')
        if sd == 'l': q, n = s.on(wr - ax * .060 + up * .1, -up); s.watch = (q, n)
        sl, _ = s.region(lambda i: dom[i] in (f'lowerarm_{sd}', f'upperarm_{sd}') and (V[i] - wr) @ ax < -.030, 10, fn=lambda p, n: .0125 + .004 * math.sin((p - wr) @ ax * 95)); fs = s.mesh([v.co for v in sl.data.vertices], [p.vertices for p in sl.data.polygons]); s.mod(sl, 'SUBSURF', levels=1, render_levels=1); s.finish_part(sl, 'cloth', None, 1700); s.band(fs, 0, 0, .004, 'cloth', plane=[(tuple(wr - ax * .062), tuple(ax)), (tuple(wr - ax * .030), tuple(-ax))], off=.002, tris=260)
        for h in (g, fs): bpy.data.objects.remove(h)
    for sd in ('l',):  # watch
        wr, el = J['l-hand'], J['l-elbow']; ax = (wr - el) / np.linalg.norm(wr - el)
    s.build(res=1024, spp=6)
if __name__ == '__main__':
    for n in sys.argv[1:]: arms() if n == 'arms' else dress(n, **VAR[n])
