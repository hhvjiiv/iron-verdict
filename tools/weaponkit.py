"""Parametric hard-surface weapon modelling on top of Blender. Units: millimetres. X muzzle, Y up, Z right. Bore axis is y=0, z=0."""
import bpy, bmesh, math, sys, os, json
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mapkit import save_dict, WORK
# palette ids. the game shader resolves colour, roughness, metalness and micro detail
PAL = ['poly', 'alu', 'steel', 'barrel', 'grip', 'accent', 'brass', 'wood', 'glass', 'bore', 'bright', 'lens', 'red', 'white', 'tritium', 'mag']
S = .001
class W:
    def __init__(s, name):
        bpy.ops.wm.read_factory_settings(use_empty=True); s.name = name; s.obs = []; s.group = 'body'; s.sock = {}; s.decals = []; s.off = Matrix(); s.bv = .9
        s.mats = [bpy.data.materials.new(m) for m in PAL]; s.meta = {}
    def _obj(s, bm, mat, bevel, seg=2, cut=None, xf=None, smooth=True):
        me = bpy.data.meshes.new('p'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(o)
        for m in s.mats: me.materials.append(m)
        i = PAL.index(mat)
        for p in me.polygons: p.material_index = i
        if xf is not None: me.transform(xf)
        if s.off != Matrix(): me.transform(s.off)
        if cut:
            for c in cut:
                if s.off != Matrix(): c.data.transform(s.off)
                b = o.modifiers.new('b', 'BOOLEAN'); b.object = c; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'
            s._apply(o)
            for c in cut: bpy.data.objects.remove(c)
            for p in o.data.polygons: p.material_index = i
        if bevel:
            b = o.modifiers.new('v', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(34); b.use_clamp_overlap = True; b.harden_normals = False; b.miter_outer = 'MITER_ARC'
        s._apply(o)
        o.data.materials.clear()
        for m in s.mats: o.data.materials.append(m)
        for p in o.data.polygons: p.use_smooth = True; p.material_index = i
        o['g'] = s.group; s.obs.append(o); return o
    def _apply(s, o):
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old)
    @staticmethod
    def fil(pts, seg=4):
        """polygon with per-corner radii: (x, y) or (x, y, r)"""
        n = len(pts); out = []
        for i, p in enumerate(pts):
            r = p[2] if len(p) > 2 else 0; c = np.array(p[:2], float)
            if r <= 0: out.append(tuple(c)); continue
            a, b = np.array(pts[i - 1][:2], float) - c, np.array(pts[(i + 1) % n][:2], float) - c; la, lb = np.linalg.norm(a), np.linalg.norm(b); a /= la; b /= lb; co = max(-1, min(1, a @ b)); th = math.acos(co)
            if th > 3.1: out.append(tuple(c)); continue
            d = min(r / math.tan(th / 2), la * .49, lb * .49); r = d * math.tan(th / 2); ce = c + (a + b) / np.linalg.norm(a + b) * (r / math.sin(th / 2)); p0, p1 = c + a * d - ce, c + b * d - ce; a0, a1 = math.atan2(p0[1], p0[0]), math.atan2(p1[1], p1[0]); da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            for k in range(seg + 1): q = a0 + da * k / seg; out.append((ce[0] + r * math.cos(q), ce[1] + r * math.sin(q)))
        return out
    def _prism(s, pts, w, z=0, w2=None):
        bm = bmesh.new(); h = w / 2; v0 = [bm.verts.new((x, y, z - h)) for x, y in pts]; v1 = [bm.verts.new((x, y, z + h)) for x, y in pts]; bm.faces.new(v0[::-1]); bm.faces.new(v1); n = len(pts)
        for i in range(n): bm.faces.new((v0[i], v0[(i + 1) % n], v1[(i + 1) % n], v1[i]))
        return bm
    def cutter(s, pts, w=200, z=0, seg=4):
        bm = s._prism(s.fil(pts, seg), w, z); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('c', me); bpy.context.collection.objects.link(o); o.hide_render = True; return o
    def slot(s, x0, x1, y, h, w=200, z=0): r = h / 2; return s.cutter([(x0, y - r, r), (x1, y - r, r), (x1, y + r, r), (x0, y + r, r)], w, z)
    def ex(s, pts, w, mat='poly', z=0, bevel=None, seg=2, cut=None, fs=4, mir=False, xf=None):
        """side profile extruded across the gun"""
        s._obj(s._prism(s.fil(pts, fs), w, z), mat, s.bv if bevel is None else bevel, seg, cut, xf)
        if mir: s._obj(s._prism(s.fil(pts, fs), w, -z), mat, s.bv if bevel is None else bevel, seg, None, xf)
    def bx(s, x0, x1, y0, y1, w, mat='poly', z=0, bevel=None, r=0, cut=None, mir=False, seg=2): s.ex([(x0, y0, r), (x1, y0, r), (x1, y1, r), (x0, y1, r)], w, mat, z, bevel, seg, cut, mir=mir)
    def la(s, prof, mat='steel', y=0, z=0, seg=20, bevel=.5, cut=None, ax='x', smooth=True, xf=None):
        """turned part along X: [(x, r)...]"""
        bm = bmesh.new(); rings = []
        for x, r in prof: rings.append([bm.verts.new((x, y + r * math.cos(2 * math.pi * k / seg), z + r * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
        for a, b in zip(rings[:-1], rings[1:]):
            for k in range(seg): 
                try: bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
                except ValueError: pass
        bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1]); return s._obj(bm, mat, bevel, 2 if bevel > .4 else 1, cut, xf)
    def cy(s, x0, x1, r, mat='steel', y=0, z=0, seg=20, bevel=.6, **k): return s.la([(x0, r), (x1, r)], mat, y, z, seg, bevel, **k)
    def cz(s, x, y, z0, z1, r, mat='steel', seg=14, bevel=.5, cut=None):
        """pin / knob across the gun (axis Z)"""
        bm = bmesh.new(); a = [bm.verts.new((x + r * math.cos(2 * math.pi * k / seg), y + r * math.sin(2 * math.pi * k / seg), z0)) for k in range(seg)]; b = [bm.verts.new((v.co.x, v.co.y, z1)) for v in a]; bm.faces.new(a[::-1]); bm.faces.new(b)
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        return s._obj(bm, mat, bevel, 1, cut)
    def cyv(s, x, z, y0, y1, r, mat='steel', seg=16, bevel=.6, r2=None):
        bm = bmesh.new(); r2 = r2 or r; a = [bm.verts.new((x + r * math.cos(2 * math.pi * k / seg), y0, z + r * math.sin(2 * math.pi * k / seg))) for k in range(seg)]; b = [bm.verts.new((x + r2 * math.cos(2 * math.pi * k / seg), y1, z + r2 * math.sin(2 * math.pi * k / seg))) for k in range(seg)]; bm.faces.new(a); bm.faces.new(b[::-1])
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        return s._obj(bm, mat, bevel, 1)
    def pin(s, x, y, w, r=3.2, mat='steel'):
        for sg in (1, -1): s.cz(x, y, sg * (w / 2 - .4), sg * (w / 2 + .9), r, mat, 12, .35); s.cz(x, y, sg * (w / 2 + .5), sg * (w / 2 + 1.0), r * .45, 'bore', 6, 0)
    def screw(s, x, y, z, r=2.6, mat='steel'): sg = 1 if z > 0 else -1; s.cz(x, y, z - sg * .5, z + sg * 1.1, r, mat, 12, .4); s.cz(x, y, z + sg * .6, z + sg * 1.2, r * .5, 'bore', 6, 0)
    def loft(s, secs, mat='grip', n=20, p=2.6, bevel=0, seg=1, cut=None):
        """sections: (cx, cy, half length, half width, tilt degrees[, power]) stacked, planes tilted around Z"""
        bm = bmesh.new(); rings = []
        for q in secs:
            cx, cy, hl, hw, t = q[:5]; pw = q[5] if len(q) > 5 else p; t = math.radians(t); r = []
            for k in range(n):
                a = 2 * math.pi * k / n; c, si = math.cos(a), math.sin(a); u = math.copysign(abs(c) ** (2 / pw), c) * hl; v = math.copysign(abs(si) ** (2 / pw), si) * hw; r.append(bm.verts.new((cx + u * math.cos(t), cy + u * math.sin(t), v)))
            rings.append(r)
        for a, b in zip(rings[:-1], rings[1:]):
            for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1]); return s._obj(bm, mat, bevel, seg, cut)
    def rail(s, x0, x1, y, mat='alu', w=21.2, side=0, base=3.0, pitch=10.0):
        """picatinny section. side: 0 top, 90 right, 180 bottom, 270 left"""
        M = Matrix.Rotation(math.radians(-side), 4, 'X'); n = max(1, int((x1 - x0 + 4.7) // pitch)); x0 = (x0 + x1) / 2 - (n * pitch - 4.7) / 2; x1 = x0 + n * pitch - 4.7; bm = bmesh.new()
        def prism(xa, xb, sec):
            a = [bm.verts.new((xa, yy, zz)) for zz, yy in sec]; b = [bm.verts.new((xb, yy, zz)) for zz, yy in sec]; m = len(sec); bm.faces.new(a); bm.faces.new(b[::-1])
            for k in range(m): bm.faces.new((a[k], b[k], b[(k + 1) % m], a[(k + 1) % m]))
        h = w / 2; prism(x0, x1, [(-h * .74, y), (h * .74, y), (h * .74, y + base), (-h * .74, y + base)]); sec = [(-h * .74, y + base - .2), (h * .74, y + base - .2), (h, y + base + 2.6), (h * .80, y + base + 5.6), (-h * .80, y + base + 5.6), (-h, y + base + 2.6)]
        for i in range(n): prism(x0 + i * pitch, x0 + i * pitch + 5.3, sec)
        return s._obj(bm, mat, 0, 1, None, M)
    def spring_mag(s, top, ang0, ang1, L, dx, w, mat='mag', ribs=5, n=9, plate=True, bevel=1.6, y0=0, lip=True, rcol=None):
        """curved box magazine from the mag well down. top: (x centre, y)"""
        x, y = top; pts = []; st = L / n
        for i in range(n + 1):
            a = math.radians(ang0 + (ang1 - ang0) * i / n); pts.append((x, y, a)); x += math.sin(a) * st; y -= math.cos(a) * st
        f = [(px + math.cos(a) * dx / 2, py + math.sin(a) * dx / 2) for px, py, a in pts]; b = [(px - math.cos(a) * dx / 2, py - math.sin(a) * dx / 2) for px, py, a in pts]; s.ex(f + b[::-1], w, mat, bevel=bevel, seg=2)
        for i in range(ribs):
            t = .30 + .56 * i / max(1, ribs - 1); k = t * n; j = int(k); q = k - j; j = min(j, n - 1); px, py, a = [pts[j][m] * (1 - q) + pts[j + 1][m] * q for m in range(3)]; c, sn = math.cos(a), math.sin(a); h = 2.6; hw = dx * .5 + .9
            quad = [(px + c * u - sn * -v, py + sn * u + c * v) for u, v in ((-hw, -h), (hw, -h), (hw, h), (-hw, h))]; s.ex(quad, w + 2.2, rcol or mat, bevel=.9, seg=1)
        if plate: px, py, a = pts[-1]; c, sn = math.cos(a), math.sin(a); hw = dx / 2 + 3; s.ex([(px + c * u - sn * v, py + sn * u + c * v) for u, v in ((-hw, -7), (hw, -7), (hw, 3), (-hw, 3))], w + 5, rcol or mat, bevel=1.8)
        if lip:
            px, py, a = pts[0]
            for i in range(2): s.cy(px - dx * .34, px + dx * .22, 3.4, 'brass', py + 4.5 - i * 6, (2.6 if i % 2 else -2.6), 10, .4); s.la([(px + dx * .22, 3.0), (px + dx * .34, 2.4), (px + dx * .46, .6)], 'brass', py + 4.5 - i * 6, (2.6 if i % 2 else -2.6), 10, 0)
        s.sock['mag_bottom'] = [pts[-1][0], pts[-1][1]]
        return pts
    def decal(s, txt, x, y, z, h, w=None): s.decals.append((txt, x, y, z, h, w))
    # ---- finish: join per group, unwrap, bake, export
    def finish(s, res=1024, spp=5, bake=True):
        groups = sorted({o['g'] for o in s.obs}); objs = []; by = {g: [o for o in s.obs if o['g'] == g] for g in groups}
        for g in groups:
            q = by[g]; bpy.ops.object.select_all(action='DESELECT')
            for o in q: o.select_set(True)
            bpy.context.view_layer.objects.active = q[0]
            if len(q) > 1: bpy.ops.object.join()
            o = bpy.context.view_layer.objects.active; o.name = g; m = o.modifiers.new('w', 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 80; m.mode = 'FACE_AREA_WITH_ANGLE'; s._apply(o); t = o.modifiers.new('t', 'TRIANGULATE'); t.keep_custom_normals = True if hasattr(t, 'keep_custom_normals') else True; s._apply(o); o.name = g; objs.append(o)
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True); (o.data.uv_layers.new(name='UV') if not o.data.uv_layers else None)
        bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=.0022, area_weight=.2, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
        out = f'{WORK}/wpn/{s.name}'; imgs = {}
        if bake: imgs = s._bake(objs, res, spp)
        D = {}; info = []
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for o in objs:
            me = o.data; me.calc_loop_triangles(); nl = len(me.loops); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi); no = np.empty(nl * 3, np.float32); me.loops.foreach_get('normal', no); me.calc_tangents(); ta = np.empty(nl * 3, np.float32); me.loops.foreach_get('tangent', ta); bs = np.empty(nl, np.float32); me.loops.foreach_get('bitangent_sign', bs); uv = np.empty(nl * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); lt = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', lt); mi = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('material_index', mi); mi = np.array([PAL.index(m.name.split('.')[0]) for m in me.materials], np.int32)[mi]
            G = lambda a: np.stack([a[:, 2], a[:, 1], -a[:, 0]], 1)  # muzzle to -Z, right to +X
            lm = np.empty(nl, np.int32); lm[lt] = np.repeat(mi, 3); V, N, T, UV = G(co[vi]) * S, G(no.reshape(-1, 3)), G(ta.reshape(-1, 3)), uv.reshape(-1, 2) * [1, -1] + [0, 1]
            q = np.concatenate([np.round(V, 6), np.round(N, 3), np.round(UV, 5), bs[:, None], lm[:, None]], 1)[lt]; _, ix, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); src = lt[ix]; tr = inv.reshape(-1, 3); tr = tr[(tr[:, 0] != tr[:, 1]) & (tr[:, 1] != tr[:, 2]) & (tr[:, 0] != tr[:, 2])]
            k = o.name + '_'; D[k + 'v'] = V[src]; D[k + 'n'] = N[src]; D[k + 't'] = np.c_[T[src], bs[src]]; D[k + 'uv'] = UV[src]; D[k + 'm'] = lm[src].astype(np.int32); D[k + 'i'] = tr[:, [0, 2, 1]].astype(np.int32); info.append([o.name, len(tr)]); lo = np.minimum(lo, V.min(0)); hi = np.maximum(hi, V.max(0))
        g3 = lambda p: [p[2] * S if len(p) > 2 else 0.0, p[1] * S, -p[0] * S]; meta = dict(groups=info, sock={k: g3(v) for k, v in s.sock.items()}, decals=[[d[0]] + g3(d[1:4]) + [d[4] * S] for d in s.decals], lo=lo.tolist(), hi=hi.tolist(), **s.meta); save_dict(out + '.bin', D); json.dump(meta, open(out + '.json', 'w')); print(s.name, 'tris', sum(i[1] for i in info), info, 'size', np.round(hi - lo, 3).tolist(), flush=True)
    def _bake(s, objs, res, spp):
        sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = False; sc.render.bake.margin = 6; sc.unit_settings.scale_length = 1.0
        mt = bpy.data.materials.new('bake'); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; out = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); L(em.outputs[0], out.inputs[0])
        ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 22; ao.samples = 8; ed = N('ShaderNodeAmbientOcclusion'); ed.inside = True; ed.only_local = True; ed.samples = 8; ed.inputs['Distance'].default_value = 1.7; inv = N('ShaderNodeInvert'); L(ed.outputs['AO'], inv.inputs['Color'])
        ca = N('ShaderNodeAmbientOcclusion'); ca.inputs['Distance'].default_value = 3.0; ca.samples = 8; cb = N('ShaderNodeCombineColor'); L(inv.outputs[0], cb.inputs[0]); L(ao.outputs['AO'], cb.inputs[1]); L(ca.outputs['AO'], cb.inputs[2]); L(cb.outputs[0], em.inputs[0]); tex = N('ShaderNodeTexImage')
        bs = N('ShaderNodeBsdfDiffuse'); bv = N('ShaderNodeBevel'); bv.samples = 8; bv.inputs['Radius'].default_value = .9; L(bv.outputs[0], bs.inputs['Normal']); r = {}; orig = [list(o.data.materials) for o in objs]
        for o in objs:
            for i in range(len(o.data.materials)): o.data.materials[i] = mt
        for kind in ('mask', 'nrm'):
            im = bpy.data.images.new(kind, res, res, alpha=False, float_buffer=False); im.colorspace_settings.name = 'Non-Color'; im.generated_color = (0, 1, 1, 1) if kind == 'mask' else (.5, .5, 1, 1); tex.image = im; nt.nodes.active = tex; L((em if kind == 'mask' else bs).outputs[0], out.inputs[0])
            sc.cycles.samples = spp if kind == 'mask' else 3
            for j, o in enumerate(objs):
                bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='EMIT' if kind == 'mask' else 'NORMAL', use_clear=(j == 0), margin=6)
            a = np.empty(res * res * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(res, res, 4)[::-1]; r[kind] = a
        import cv2; m, n = r['mask'], r['nrm']; m[..., 0] = cv2.GaussianBlur(m[..., 0], (0, 0), .8); m[..., 1:3] = cv2.GaussianBlur(m[..., 1:3], (0, 0), 1.0); o = np.dstack([m[..., 0], m[..., 1], n[..., 0], n[..., 1]]); o[..., 1] = o[..., 1] * (.55 + .45 * m[..., 2]); cv2.imwrite(f'{WORK}/wpn/{s.name}.png', (np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)[..., [2, 1, 0, 3]])
        for o, q in zip(objs, orig):
            for i in range(len(q)): o.data.materials[i] = q[i]
        return r
