"""Iron Verdict map kit.

Authoring happens directly in Godot space (Y up, metres). Geometry is split in kinds:
  lm    static surfaces with a lightmap (UV2) sampling the material arrays
  gnd   as lm, but blends two material layers by vertex weight + height
  vb    small static detail, lighting baked per vertex
  prop  scanned props, lighting baked per vertex, sampling the prop arrays
  leaf  alpha-tested cards (nets, fences, foliage), vertex lit
  emis  unlit emissive surfaces
  glass transparent panes
Collision is grouped by surface type so footsteps, impacts and penetration know what was hit.
"""
import json, math, os, struct, subprocess, sys
import numpy as np

from paths import *

# name: (texture set, metres per repeat, surface, tint)
MATS = {
    'sand': ('sandy_gravel_02', 3.2, 'sand', (.98, .97, .92), dict(norm=.25)),
    'sandfine': ('aerial_sand', 5.0, 'sand', (1.02, .93, .80)),
    'gravel': ('sandy_gravel', 2.6, 'gravel', (1, .95, .87), dict(norm=.19)),
    'dirt': ('dirt', 3.0, 'dirt', (1.25, 1.2, 1.12)),
    'dryground': ('dry_ground_01', 3.0, 'dirt', (1, 1, 1)),
    'rocky': ('rocky_trail', 3.5, 'gravel', (1, 1, 1)),
    'rock': ('rock_boulder_dry', 4.0, 'rock', (1, .95, .88)),
    'cliff': ('rock_face_03', 6.0, 'rock', (1.1, 1.05, 1)),
    'asphalt': ('asphalt_02', 4.0, 'asphalt', (1, 1, 1)),
    'asphalt2': ('asphalt_04', 4.0, 'asphalt', (.72, .72, .74)),
    'wornasphalt': ('worn_asphalt', 3.0, 'asphalt', (.95, .95, .98)),
    'concfloor': ('hangar_concrete_floor', 4.0, 'concrete', (1, .985, .95), dict(norm=.225)),
    'concfloor2': ('concrete_floor_worn_001', 3.0, 'concrete', (1.25, 1.25, 1.25)),
    'garage': ('garage_floor', 3.5, 'concrete', (.66, .65, .63)),
    'pavement': ('concrete_pavement', 3.0, 'concrete', (1, 1, 1)),
    'pavers': ('concrete_pavers', 2.2, 'concrete', (1.2, 1.2, 1.2)),
    'conc': ('concrete_wall_007', 3.0, 'concrete', (1, 1, 1)),
    'concpanel': ('concrete_wall_004', 3.0, 'concrete', (1, 1, 1)),
    'concdark': ('concrete_wall_006', 3.0, 'concrete', (1.35, 1.35, 1.35)),
    'concslab': ('concrete_slab_wall', 3.0, 'concrete', (.95, .95, .95)),
    'concform': ('concrete_layers_02', 3.0, 'concrete', (1.15, 1.15, 1.15)),
    'plaster': ('beige_wall_001', 3.0, 'concrete', (1, .97, .90), dict(norm=.36, ds=.45)),
    'plaster2': ('worn_cracked_plaster', 3.0, 'concrete', (1.15, 1.1, 1.05)),
    'plasterw': ('white_plaster_rough_01', 3.0, 'concrete', (1.2, 1.2, 1.2)),
    'plasterp': ('white_rough_plaster', 3.0, 'concrete', (.95, .95, .95)),
    'greyplaster': ('grey_plaster', 3.0, 'concrete', (1, 1, 1)),
    'smoothwall': ('plastered_wall_04', 3.0, 'concrete', (1, 1, 1), dict(norm=.38)),
    'paintwall': ('painted_concrete', 3.0, 'concrete', (1, 1, 1)),
    'peel': ('peeling_painted_wall', 3.0, 'concrete', (1, 1, 1)),
    'brick': ('red_brick_03', 2.0, 'concrete', (1, 1, 1)),
    'brickf': ('factory_brick', 1.35, 'concrete', (1, 1, 1)),
    'brickw': ('brick_wall_13', 3.0, 'concrete', (1, 1, 1)),
    'brickp': ('painted_brick', 2.4, 'concrete', (1, 1, 1)),
    'block': ('concrete_block_wall', 2.4, 'concrete', (1.9, 1.85, 1.75)),
    'facade': ('concrete_tile_facade', 3.0, 'concrete', (1.6, 1.6, 1.6)),
    'cladding': ('exterior_wall_cladding', 3.0, 'metal', (1, 1, 1)),
    'container': ('container_side', 2.6, 'metal', (1, 1, 1), dict(ds=1, norm=.40, metal=0)),
    'paint': ('blue_metal_plate', 2.2, 'metal', (1, 1, 1), dict(ds=1, norm=.42, metal=0)),
    'corr': ('corrugated_iron_02', 2.4, 'metal', (1.5, 1.5, 1.45)),
    'corrlight': ('corrugated_iron_03', 2.4, 'metal', (1, 1, 1)),
    'corrworn': ('worn_corrugated_iron', 2.4, 'metal', (1, .99, .96), dict(norm=.28, metal=.4)),
    'facwall': ('factory_wall', 3.0, 'metal', (1, 1, 1)),
    'boxprofile': ('box_profile_metal_sheet', 3.0, 'metal', (1, 1, 1)),
    'metal': ('blue_metal_plate', 2.4, 'metal', (1, 1, 1)),
    'greenmetal': ('green_metal_rust', 2.4, 'metal', (1, 1, 1)),
    'tread': ('metal_plate', 1.0, 'metal', (2.4, 2.3, 2.4)),
    'plate': ('metal_plate_02', 2.4, 'metal', (1, 1, 1), dict(ds=.85, norm=.36, metal=.35)),
    'rust': ('rusty_metal_04', 2.4, 'metal', (1, 1, 1)),
    'rustlight': ('rusty_metal_02', 2.4, 'metal', (.9, .9, .9)),
    'shutter': ('painted_metal_shutter', 2.4, 'metal', (1, 1, 1)),
    'grate': ('metal_grate_rusty', 1.2, 'metal', (.8, .85, .95)),
    'grid': ('rusty_metal_grid', 2.4, 'metal', (1, 1, 1)),
    'ply': ('plywood', 2.4, 'wood', (1.25, 1.2, 1.12)),
    'osb': ('oriented_strand_board', 2.4, 'wood', (.72, .71, .67)),
    'planks': ('brown_planks_09', 2.0, 'wood', (.95, .93, .9)),
    'bark': ('pine_bark', 1.1, 'wood', (.95, .95, .95)), 'palmbark': ('palm_tree_bark', 1.2, 'wood', (1, 1, 1)),
    'roughwood': ('rough_wood', 1.6, 'wood', (1.1, 1.05, 1)),
    'tile': ('interior_tiles', 2.4, 'tile', (1, 1, 1)),
    'granite': ('granite_tile', 2.4, 'tile', (1.6, 1.6, 1.6)),
    'lino': ('floor_tiles_06', 2.4, 'tile', (1, 1, 1)),
    'laminate': ('laminate_floor_02', 2.4, 'wood', (.9, .9, .9)),
    'carpet': ('dirty_carpet', 2.4, 'fabric', (1.6, 1.6, 1.7)),
    'bitumen': ('bitumen', 3.0, 'asphalt', (.85, .85, .86)),
    'roof': ('grey_roof_01', 2.6, 'concrete', (1, 1, 1)),
    'canvas': ('hessian_230', .9, 'fabric', (1, 1, 1), dict(ds=.6, norm=.32)),
    'rubber': ('rubber_tiles', 1.4, 'rubber', (1.6, 1.6, 1.6)),
    'snow': ('snow_02', 3.0, 'snow', (.97, 1.0, 1.05), dict(norm=.50)),
    'snowpatch': ('snow_03', 3.0, 'snow', (.99, 1.0, 1.02), dict(norm=.34)),
    'snowasphalt': ('asphalt_snow', 3.0, 'snow', (1, 1, 1)),
    'grass': ('leafy_grass', 3.0, 'grass', (.8, .85, .7)),
    'grassdry': ('grass_path_2', 3.4, 'grass', (1, 1, .95)),
    'forest': ('forest_ground_04', 3.0, 'dirt', (1, 1, 1)),
    'mudleaves': ('brown_mud_leaves_01', 3.0, 'dirt', (1, 1, 1)),
    'aerialgrass': ('aerial_grass_rock', 9.0, 'grass', (.75, .82, .7)),
    'aerialrock': ('aerial_rocks_02', 9.0, 'rock', (1, 1, 1)),
    'gravelfloor': ('gravel_floor_02', 2.4, 'gravel', (.38, .365, .345)),
}
UPV = np.array([0., 1., 0.])


def nrm(v):
    v = np.asarray(v, float)
    return v / max(1e-12, np.linalg.norm(v))


def rotY(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rotX(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rotZ(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def save_dict(path, D):
    with open(path, 'wb') as f:
        f.write(struct.pack('<i', len(D)))
        for k, a in D.items():
            a = np.ascontiguousarray(a)
            isf = a.dtype.kind == 'f'
            a = a.astype('<f4' if isf else '<i4')
            b = k.encode()
            f.write(struct.pack('<i', len(b)) + b + (b'f' if isf else b'i') + struct.pack('<i', a.ndim) + struct.pack('<%di' % a.ndim, *a.shape))
            f.write(a.tobytes())


def load_dict(path):
    D = {}
    with open(path, 'rb') as f:
        b = f.read()
    o = 4
    for _ in range(struct.unpack_from('<i', b, 0)[0]):
        n = struct.unpack_from('<i', b, o)[0]; o += 4
        k = b[o:o + n].decode(); o += n
        t = b[o:o + 1]; o += 1
        nd = struct.unpack_from('<i', b, o)[0]; o += 4
        d = struct.unpack_from('<%di' % nd, b, o); o += 4 * nd
        c = int(np.prod(d)) if nd else 1
        D[k] = np.frombuffer(b, '<f4' if t == b'f' else '<i4', c, o).reshape(d).copy(); o += 4 * c
    return D


class Kit:
    def __init__(s, name, seed=1):
        s.name = name
        s.rng = np.random.default_rng(seed)
        s.parts = []
        s.col = {}        # surface -> list of (v, tri)
        s.lights = []
        s.layers = []     # material names used, in array order
        s.props = []      # prop layers used
        s.leaves = []
        s.decals = []
        s.meta = {'spawns': {}, 'points': {}, 'zones': [], 'pano': [], 'lamps': [], 'sounds': [], 'sites': []}
        s.xf = [(np.eye(3), np.zeros(3))]
        s.lmscale = 1.0
        s.far = False

    # ---- transform stack
    def push(s, pos=(0, 0, 0), yaw=0.0, R=None):
        r, t = s.xf[-1]
        m = rotY(math.radians(yaw)) if R is None else R
        s.xf.append((r @ m, r @ np.asarray(pos, float) + t))
        return s

    def pop(s):
        s.xf.pop()

    def P(s, p):
        r, t = s.xf[-1]
        return np.asarray(p, float) @ r.T + t

    def layer(s, m):
        if m not in s.layers:
            if m not in MATS: raise KeyError(m)
            s.layers.append(m)
        return s.layers.index(m)

    def jitter(s, tint, amt=.05):
        k = 1 + s.rng.uniform(-amt, amt)
        return tuple(np.clip(np.array(tint) * k, 0, 2))

    # ---- raw add; v,n,t in local space
    def add(s, v, n, t, uv, tri, mat, kind='lm', tint=(1, 1, 1), col=True, blend=None, layb=None, surf=None, shadow=True, emis=0.0, wet=0.0, dbl=False, alpha=1.0, detail=False):
        r, o = s.xf[-1]
        v = np.asarray(v, float); tri = np.asarray(tri, int).reshape(-1, 3)
        wv = v @ r.T + o
        wn = np.asarray(n, float) @ r.T
        wt = np.asarray(t, float) @ r.T
        if kind in ('leaf', 'prop', 'emis', 'glass'): L = mat
        else: L = s.layer(mat)
        tn = np.asarray(tint, float)
        if tn.ndim == 1: tn = np.tile(tn, (len(v), 1))
        b = np.zeros(len(v)) if blend is None else np.asarray(blend, float)
        part = dict(v=wv, n=wn, t=wt, uv=np.asarray(uv, float), tri=tri, lay=L, layb=(s.layer(layb) if layb else (L if isinstance(L, int) else 0)), tint=tn, blend=b, kind=kind,
                    shadow=shadow, emis=emis, wet=wet, dbl=dbl, alpha=alpha, lms=s.lmscale, detail=detail, far=s.far)
        s.parts.append(part)
        if col and kind != 'emis':
            sf = surf or (MATS[mat][2] if kind in ('lm', 'gnd', 'vb') else 'metal')
            s.col.setdefault(sf, []).append((wv, tri))
        return part

    def collide(s, c, size, surf='concrete', yaw=0.0, R=None):
        """collision only box"""
        s.push(c, yaw, R)
        h = np.asarray(size, float) / 2
        v = np.array([[x, y, z] for x in (-h[0], h[0]) for y in (-h[1], h[1]) for z in (-h[2], h[2])])
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        tri = [t for a, b, c_, d in f for t in ((a, b, c_), (a, c_, d))]
        r, o = s.xf[-1]
        s.col.setdefault(surf, []).append((v @ r.T + o, np.array(tri)))
        s.pop()

    # ---- polygons with planar metre-scaled UVs
    def frame(s, n):
        n = nrm(n)
        t = np.array([1., 0, 0]) if abs(n[1]) > .8 else nrm(np.cross(UPV, n))
        return n, t, np.cross(n, t)

    def poly(s, pts, mat, uvo=None, uvrot=0, tile=None, grid=0, **k):
        pts = np.asarray(pts, float)
        n = np.zeros(3)
        for i in range(1, len(pts) - 1): n += np.cross(pts[i] - pts[0], pts[i + 1] - pts[0])
        n, t, b = s.frame(n)
        if uvrot:
            a = math.radians(uvrot); t, b = t * math.cos(a) + b * math.sin(a), b * math.cos(a) - t * math.sin(a)
        tl = tile or (MATS[mat][1] if mat in MATS else 1.0)
        # UVs from world position keep neighbouring walls continuous
        w = s.P(pts) if uvo is None else pts + np.array([uvo[0], uvo[1], uvo[0]])
        r = s.xf[-1][0] if uvo is None else np.eye(3)
        T, B = r @ t, r @ b
        uv = np.stack([w @ T / tl, -(w @ B) / tl], 1)
        if grid and len(pts) == 4:
            e1, e2 = np.linalg.norm(pts[1] - pts[0]), np.linalg.norm(pts[2] - pts[1])
            nu, nv = max(1, int(math.ceil(e1 / grid))), max(1, int(math.ceil(e2 / grid)))
            U, V = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); U = U.ravel()[:, None]; V = V.ravel()[:, None]
            q = lambda a: a[0] * (1 - U) * (1 - V) + a[1] * U * (1 - V) + a[2] * U * V + a[3] * (1 - U) * V
            P2, U2 = q(pts), q(uv)
            tri = []
            for j in range(nv):
                for i in range(nu):
                    a = j * (nu + 1) + i; tri += [(a, a + 1, a + nu + 2), (a, a + nu + 2, a + nu + 1)]
            pts, uv = P2, U2
        else:
            tri = [(0, i, i + 1) for i in range(1, len(pts) - 1)]
        return s.add(pts, np.tile(n, (len(pts), 1)), np.tile(t, (len(pts), 1)), uv, tri, mat, **k)

    def quad(s, a, b, c, d, mat, **k):
        return s.poly([a, b, c, d], mat, **k)

    # ---- boxes
    def box(s, c, size, mat, yaw=0.0, R=None, top=None, skip='', kind='lm', grid=None, **k):
        s.push(c, yaw, R)
        x, y, z = np.asarray(size, float) / 2
        g = grid if grid is not None else (1.0 if kind == 'vb' else 0)
        F = {'t': [(-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)], 'b': [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)],
             'f': [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], 'k': [(x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z)],
             'r': [(x, -y, z), (x, -y, -z), (x, y, -z), (x, y, z)], 'l': [(-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z)]}
        for f, p in F.items():
            if f in skip: continue
            s.poly(p, (top or mat) if f == 't' else mat, kind=kind, grid=g, **k)
        s.pop()

    def cbox(s, c, size, mat, bevel=.02, yaw=0.0, R=None, kind='vb', tint=(1, 1, 1), col=True, sub=1.1, uvscale=1.0, **k):
        """chamfered box with smooth bevel normals"""
        sz = sorted(size); sub = max(sub or 9, max(size) / 7)
        if kind == 'vb' and ((sz[0] <= .065 and bevel <= .015) or sz[1] <= .1):
            self_col = col; s.box(c, size, mat, yaw, R, kind='vb', grid=max(1.2, max(size) / 7), tint=s.jitter(tint, .03), col=False, **k)
            if self_col: s.collide(c, size, k.get('surf') or MATS[mat][2], yaw, R)
            return
        s.push(c, yaw, R)
        h = np.asarray(size, float) / 2; b = min(bevel, h.min() * .49)
        V, N, T, UV, tri, idx = [], [], [], [], [], {}
        tl = MATS[mat][1] / uvscale; off = s.rng.uniform(0, 1, 2)
        for ax in range(3):
            for sg in (1, -1):
                n = np.zeros(3); n[ax] = sg
                n, t, bb = s.frame(n)
                for su in (-1, 1):
                    for sv in (-1, 1):
                        p = n * h[ax] + t * (su * (abs(t @ h) - b)) + bb * (sv * (abs(bb @ h) - b))
                        key = (ax, sg) + tuple(np.sign(np.round(p, 6) * (np.abs(np.eye(3)[ax] - 1)) + 0).astype(int))
                        idx[key] = len(V); V.append(p); N.append(n); T.append(t); UV.append((p @ t / tl + off[0], -(p @ bb) / tl + off[1]))
                q = len(V) - 4
                tri += [(q, q + 2, q + 3), (q, q + 3, q + 1)]
        V = np.array(V); N = np.array(N)
        for ax in range(3):  # edges
            a1, a2 = [a for a in range(3) if a != ax]
            for s1 in (1, -1):
                for s2 in (1, -1):
                    def kf(axf, sgf, others):
                        o = [0, 0, 0]
                        for a, sg in others: o[a] = sg
                        return (axf, sgf) + tuple(o)
                    A = idx[kf(a1, s1, [(a2, s2), (ax, -1)])]; B = idx[kf(a1, s1, [(a2, s2), (ax, 1)])]
                    C = idx[kf(a2, s2, [(a1, s1), (ax, 1)])]; D = idx[kf(a2, s2, [(a1, s1), (ax, -1)])]
                    nn = np.cross(V[B] - V[A], V[C] - V[A]); out = N[A] + N[C]
                    tri += [(A, B, C), (A, C, D)] if nn @ out > 0 else [(A, C, B), (A, D, C)]
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1):
                    A = idx[(0, sx, 0, sy, sz)]; B = idx[(1, sy, sx, 0, sz)]; C = idx[(2, sz, sx, sy, 0)]
                    nn = np.cross(V[B] - V[A], V[C] - V[A])
                    tri += [(A, B, C)] if nn @ np.array([sx, sy, sz]) > 0 else [(A, C, B)]
        T = np.array(T); UV = np.array(UV); tri = np.array(tri)
        if kind == 'vb' and sub and max(size) > sub * 1.2:
            V, N, T, UV, tri = subdivide(V, N, T, UV, tri, sub)
        s.add(V, N, T, UV, tri, mat, kind=kind, tint=s.jitter(tint, .03), col=False, **k)
        s.pop()
        if col: s.collide(c, size, k.get('surf') or MATS[mat][2], yaw, R)

    # ---- round things
    def lathe(s, prof, c, mat, segs=16, kind='vb', R=None, yaw=0, smooth=True, col=None, caps=True, arc=360, vscale=1.0, **k):
        """profile [(radius, y)...] bottom to top"""
        s.push(c, yaw, R)
        prof = np.asarray(prof, float); tl = MATS[mat][1] if mat in MATS else 1.0
        full = arc >= 360; ns = segs + 1; a = np.linspace(0, math.radians(arc), ns)
        V, N, T, UV, tri = [], [], [], [], []
        dl = np.r_[0, np.cumsum(np.hypot(np.diff(prof[:, 0]), np.diff(prof[:, 1])))]
        rm = max(prof[:, 0].max(), .01); circ = max(1, round(2 * math.pi * rm / tl)) if mat in MATS else 1.0
        segsn = []
        for i in range(len(prof) - 1):
            d = prof[i + 1] - prof[i]; segsn.append(nrm((d[1], -d[0], 0))[:2] if np.hypot(*d) > 1e-9 else np.array([1., 0]))
        for i in range(len(prof) - 1):
            n0, n1 = segsn[i], segsn[i]
            if smooth:
                if i > 0 and segsn[i - 1] @ segsn[i] > .72: n0 = nrm(np.r_[segsn[i - 1] + segsn[i], 0])[:2]
                if i < len(prof) - 2 and segsn[i + 1] @ segsn[i] > .72: n1 = nrm(np.r_[segsn[i + 1] + segsn[i], 0])[:2]
            b = len(V)
            for (r, y), n, l in ((prof[i], n0, dl[i]), (prof[i + 1], n1, dl[i + 1])):
                for q in a:
                    V.append((r * math.sin(q), y, r * math.cos(q))); N.append((n[0] * math.sin(q), n[1], n[0] * math.cos(q))); T.append((math.cos(q), 0, -math.sin(q)))
                    UV.append((q / (2 * math.pi) * circ, -l / tl * vscale))
            for j in range(segs): tri += [(b + j, b + j + 1, b + ns + j + 1), (b + j, b + ns + j + 1, b + ns + j)]
        if caps and full:
            for (r, y), sg in ((prof[0], -1), (prof[-1], 1)):
                if r < 1e-4: continue
                b = len(V); V.append((0, y, 0)); N.append((0, sg, 0)); T.append((1, 0, 0)); UV.append((0, 0))
                for q in a: V.append((r * math.sin(q), y, r * math.cos(q))); N.append((0, sg, 0)); T.append((1, 0, 0)); UV.append((r * math.sin(q) / tl, r * math.cos(q) / tl * sg))
                for j in range(segs): tri += [(b, b + 1 + j, b + 2 + j)] if sg > 0 else [(b, b + 2 + j, b + 1 + j)]
        p = s.add(V, N, T, UV, tri, mat, kind=kind, col=(kind == 'lm' if col is None else col), **k)
        s.pop(); return p

    def tube(s, path, r, mat, segs=8, kind='vb', caps=True, closed=False, col=False, **k):
        path = [np.asarray(p, float) for p in path]
        if closed: path = path + [path[0]]
        tl = MATS[mat][1] if mat in MATS else 1.0
        n = len(path); V, N, T, UV, tri = [], [], [], [], []
        ref = None; L = 0
        for i, p in enumerate(path):
            if closed: d = nrm(path[(i + 1) % (n - 1)] - path[(i - 1) % (n - 1)])
            else: d = nrm(path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
            if ref is None: ref = nrm(np.cross(d, UPV if abs(d[1]) < .9 else np.array([1., 0, 0])))
            ref = nrm(ref - d * (ref @ d)); b = np.cross(d, ref)
            if i: L += np.linalg.norm(p - path[i - 1])
            for j in range(segs + 1):
                a = 2 * math.pi * j / segs; nn = ref * math.cos(a) + b * math.sin(a)
                V.append(p + nn * r); N.append(nn); T.append(d); UV.append((L / tl, j / segs * max(1, round(2 * math.pi * r / tl * 2)) * .5))
        m = segs + 1
        for i in range(n - 1):
            for j in range(segs): a = i * m + j; tri += [(a, a + 1, a + m + 1), (a, a + m + 1, a + m)]
        if caps and not closed:
            for i, sg in ((0, -1), (n - 1, 1)):
                b0 = len(V); d = nrm(path[1] - path[0]) if i == 0 else nrm(path[-1] - path[-2])
                V.append(path[i]); N.append(d * sg); T.append(V[i * m] - path[i]); UV.append((0, 0))
                for j in range(m): V.append(V[i * m + j]); N.append(d * sg); T.append((1, 0, 0)); UV.append((.05, .05))
                for j in range(segs): tri += [(b0, b0 + 1 + j, b0 + 2 + j)] if sg > 0 else [(b0, b0 + 2 + j, b0 + 1 + j)]
        V = np.array(V); tri = np.array(tri); N = np.array(N)
        # make winding agree with normals
        fn = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]); bad = np.einsum('ij,ij->i', fn, N[tri[:, 0]]) < 0
        tri[bad] = tri[bad][:, ::-1]
        return s.add(V, N, T, UV, tri, mat, kind=kind, col=col, **k)

    def cyl(s, a, b, r, mat, segs=10, **k):
        return s.tube([a, b], r, mat, segs, **k)

    def extrude(s, prof, depth, c, mat, yaw=0, R=None, kind='vb', bevel=0.0, col=False, sub=1.2, smooth=False, **k):
        """extrude an XY profile (CCW) along Z, centred"""
        s.push(c, yaw, R)
        p = np.asarray(prof, float); n = len(p); h = depth / 2
        cen = p.mean(0); q = p
        import mapbox_earcut as ec
        if bevel:
            e1 = p - np.roll(p, 1, 0); e2 = np.roll(p, -1, 0) - p
            e1 /= np.linalg.norm(e1, axis=1)[:, None]; e2 /= np.linalg.norm(e2, axis=1)[:, None]
            n1 = np.stack([-e1[:, 1], e1[:, 0]], 1); n2 = np.stack([-e2[:, 1], e2[:, 0]], 1); m = n1 + n2; m /= np.maximum(.35, np.einsum('ij,ij->i', m, n1))[:, None]
            q = p + m * bevel
        idx = np.asarray(ec.triangulate_float64(q, np.array([n]))).reshape(-1, 3)
        a, b_, c_ = q[idx[:, 0]], q[idx[:, 1]], q[idx[:, 2]]
        u_, w_ = b_ - a, c_ - a; flip = u_[:, 0] * w_[:, 1] - u_[:, 1] * w_[:, 0] < 0; idx[flip] = idx[flip][:, ::-1]
        tl = MATS[mat][1]
        V, N, T, UV, tri = [], [], [], [], []
        for sg in (1, -1):
            b0 = len(V)
            for x, y in q: V.append((x, y, sg * h)); N.append((0, 0, sg)); T.append((sg, 0, 0)); UV.append((sg * x / tl, -y / tl))
            tri += [tuple(b0 + i for i in (t if sg > 0 else t[::-1])) for t in idx]
        e = np.roll(p, -1, 0) - p; el = np.linalg.norm(e, axis=1); en = np.stack([e[:, 1], -e[:, 0]], 1) / np.maximum(el, 1e-9)[:, None]; L = np.r_[0, np.cumsum(el)]
        hb = h - bevel
        for i in range(n):
            j = (i + 1) % n; n0 = n1 = en[i]
            if smooth:
                if en[i - 1] @ en[i] > .75: n0 = nrm(np.r_[en[i - 1] + en[i], 0])[:2]
                if en[j] @ en[i] > .75: n1 = nrm(np.r_[en[j] + en[i], 0])[:2]
            b0 = len(V)
            for (x, y), nn, l in ((p[i], n0, L[i]), (p[j], n1, L[i + 1])):
                for z in (hb, -hb): V.append((x, y, z)); N.append((nn[0], nn[1], 0)); T.append((0, 0, -1)); UV.append((-z / tl, l / tl))
            tri += [(b0, b0 + 1, b0 + 3), (b0, b0 + 3, b0 + 2)]
            if bevel:
                F = i; G = j
                tri += [(b0, b0 + 2, G), (b0, G, F)]
                F2, G2 = n + i, n + j
                tri += [(b0 + 1, F2, G2), (b0 + 1, G2, b0 + 3)]
        V, N, T, UV, tri = map(np.asarray, (V, N, T, UV, tri))
        fn = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]); bad = np.einsum('ij,ij->i', fn, N[tri].sum(1)) < 0; tri[bad] = tri[bad][:, ::-1]
        if kind == 'vb' and sub: V, N, T, UV, tri = subdivide(V.astype(float), N.astype(float), T.astype(float), UV.astype(float), tri, sub)
        r = s.add(V, N, T, UV, tri, mat, kind=kind, col=col, **k)
        s.pop(); return r

    # ---- architecture
    def wall(s, a, b, h, mat, t=.25, y=0.0, open_=(), inner=None, tint=(1, 1, 1), tint_in=None, frame=None, base=None, cap=True, ends=True, kind='lm', sill=True, fmat='plate', ftint=(.35, .36, .38), basec=None):
        """wall from a to b (x,z). The front ('mat') faces right of a->b looking down (-Y); the back uses 'inner'.
        open_: list of dicts x (centre from a), w, y0, y1, kind door|window|hole, optional frame/glass"""
        a = np.asarray(a, float); b = np.asarray(b, float); L = np.linalg.norm(b - a); d = (b - a) / L
        yaw = math.degrees(math.atan2(-d[1], d[0]))
        s.push((a[0], y, a[1]), yaw)  # local x along the wall, front is +z
        inner = inner or mat; tint_in = tint_in or (tint if inner == mat else (1, 1, 1))
        z = t / 2
        xs = sorted({0.0, L} | {max(0, o['x'] - o['w'] / 2) for o in open_} | {min(L, o['x'] + o['w'] / 2) for o in open_})
        tops = []  # stretches where the wall reaches its full height: only those get a top face
        for x0, x1 in zip(xs[:-1], xs[1:]):
            if x1 - x0 < 1e-6: continue
            m = (x0 + x1) / 2; ops = sorted([(o['y0'], o['y1']) for o in open_ if abs(m - o['x']) < o['w'] / 2])
            yy = 0.0; spans = []
            for o0, o1 in ops:
                if o0 > yy + 1e-6: spans.append((yy, o0))
                yy = max(yy, o1)
            if yy < h - 1e-6:
                spans.append((yy, h))
                if tops and abs(tops[-1][1] - x0) < 1e-6: tops[-1][1] = x1
                else: tops.append([x0, x1])
            for y0, y1 in spans:
                s.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mat, tint=tint, kind=kind)
                s.quad((x1, y0, -z), (x0, y0, -z), (x0, y1, -z), (x1, y1, -z), inner, tint=tint_in, kind=kind)
        if cap:
            for x0, x1 in tops: s.quad((x0, h, z), (x1, h, z), (x1, h, -z), (x0, h, -z), mat, tint=tint, kind=kind)
        if ends:
            s.quad((0, 0, -z), (0, 0, z), (0, h, z), (0, h, -z), mat, tint=tint, kind=kind)
            s.quad((L, 0, z), (L, 0, -z), (L, h, -z), (L, h, z), mat, tint=tint, kind=kind)
        for o in open_:
            x0, x1, y0, y1 = o['x'] - o['w'] / 2, o['x'] + o['w'] / 2, o['y0'], o['y1']
            jm = o.get('jamb', inner if o.get('kind') == 'hole' else mat)
            s.quad((x0, y0, z), (x0, y0, -z), (x0, y1, -z), (x0, y1, z), jm, tint=tint, kind=kind)
            s.quad((x1, y0, -z), (x1, y0, z), (x1, y1, z), (x1, y1, -z), jm, tint=tint, kind=kind)
            if y1 < h - 1e-6: s.quad((x0, y1, z), (x0, y1, -z), (x1, y1, -z), (x1, y1, z), jm, tint=tint, kind=kind)
            if y0 > 1e-6: s.quad((x0, y0, -z), (x0, y0, z), (x1, y0, z), (x1, y0, -z), jm, tint=tint, kind=kind)
            k = o.get('kind', 'hole'); fr = o.get('frame', k != 'hole')
            if fr:
                w = o.get('fw', .07); dp = t + .05; fm = o.get('fmat', fmat); ft = o.get('ftint', ftint)
                for sx in (x0 + w / 2 - .005, x1 - w / 2 + .005): s.cbox((sx, (y0 + y1) / 2, 0), (w, y1 - y0, dp), fm, .008, tint=ft, col=False)
                s.cbox(((x0 + x1) / 2, y1 - w / 2 + .005, 0), (x1 - x0, w, dp), fm, .008, tint=ft, col=False)
                if k == 'window':
                    s.cbox(((x0 + x1) / 2, y0 + .02, z + .03), (x1 - x0 + .16, .07, .16), o.get('sill', 'conc'), .012, tint=o.get('sillt', (1, 1, 1)), col=False)
                    mu = o.get('mull', 0)
                    for i in range(mu): s.cbox((x0 + (x1 - x0) * (i + 1) / (mu + 1), (y0 + y1) / 2, 0), (.045, y1 - y0, .05), fm, .006, tint=ft, col=False)
                    for ty in o.get('trans', ()): s.cbox(((x0 + x1) / 2, y0 + (y1 - y0) * ty, 0), (x1 - x0, .045, .05), fm, .006, tint=ft, col=False)
            if o.get('glass'):
                g = o['glass']; s.pane((x0, y0, 0), (x1, y1, 0), broken=(g == 'broken'), dirty=o.get('dirty', .3))
            if o.get('bars'):
                nb = max(2, int((x1 - x0) / .14))
                for i in range(1, nb): s.cyl((x0 + (x1 - x0) * i / nb, y0, z * .4), (x0 + (x1 - x0) * i / nb, y1, z * .4), .009, 'plate', 5, tint=(.3, .3, .3), caps=False, detail=True)
                s.collide(((x0 + x1) / 2, (y0 + y1) / 2, 0), (x1 - x0, y1 - y0, .06), 'metal')
        if base:
            bm, bh, bt = base
            segs = [(0.0, L)]
            for o in open_:
                if o['y0'] < bh:
                    n2 = []
                    for u0, u1 in segs:
                        c0, c1 = o['x'] - o['w'] / 2, o['x'] + o['w'] / 2
                        if c0 > u0 + .02: n2.append((u0, min(u1, c0)))
                        if c1 < u1 - .02: n2.append((max(u0, c1), u1))
                        if c1 <= u0 or c0 >= u1: n2.append((u0, u1))
                    segs = sorted(set(n2))
            for u0, u1 in segs:
                if u1 - u0 < .05: continue
                p = [(u0, 0, z + bt), (u1, 0, z + bt), (u1, bh, z + bt), (u0, bh, z + bt)]
                s.quad(*p, bm, tint=basec or (1, 1, 1), kind=kind)
                s.quad((u0, bh, z + bt), (u1, bh, z + bt), (u1, bh + bt * .7, z), (u0, bh + bt * .7, z), bm, tint=basec or (1, 1, 1), kind=kind)
                s.quad((u0, 0, z), (u0, 0, z + bt), (u0, bh, z + bt), (u0, bh, z), bm, tint=basec or (1, 1, 1), kind=kind, col=False)
                s.quad((u1, 0, z + bt), (u1, 0, z), (u1, bh, z), (u1, bh, z + bt), bm, tint=basec or (1, 1, 1), kind=kind, col=False)
        s.pop()

    def pane(s, a, b, broken=False, dirty=.3):
        a = np.asarray(a, float); b = np.asarray(b, float)
        x0, y0, z = a; x1, y1, _ = b
        if not broken:
            s.add([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 0, 1)] * 4, [(1, 0, 0)] * 4, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [(0, 1, 2), (0, 2, 3)], dirty, kind='glass', col=False, shadow=False)
            s.collide(((x0 + x1) / 2, (y0 + y1) / 2, z), (x1 - x0, y1 - y0, .02), 'glass')
        else:  # shards left in the frame
            rg = s.rng; c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
            per = [(x0, y0), ((x0 + x1) / 2, y0), (x1, y0), (x1, (y0 + y1) / 2), (x1, y1), ((x0 + x1) / 2, y1), (x0, y1), (x0, (y0 + y1) / 2)]
            for i in range(8):
                if rg.random() < .3: continue
                p, q = np.array(per[i]), np.array(per[(i + 1) % 8]); m = (p + q) / 2 + (c - (p + q) / 2) * rg.uniform(.2, .7)
                v = [(p[0], p[1], z), (q[0], q[1], z), (m[0], m[1], z)]
                s.add(v, [(0, 0, 1)] * 3, [(1, 0, 0)] * 3, [(p[0], p[1]), (q[0], q[1]), (m[0], m[1])], [(0, 1, 2)], dirty, kind='glass', col=False, shadow=False)

    def slab(s, x0, z0, x1, z1, y, th, top, bot=None, side=None, holes=(), tint=(1, 1, 1), tintb=None, kind='lm'):
        bot = bot or top; side = side or top; tintb = tintb or (1, 1, 1)
        xs = sorted({x0, x1} | {h[0] for h in holes} | {h[2] for h in holes}); zs = sorted({z0, z1} | {h[1] for h in holes} | {h[3] for h in holes})
        for a, b in zip(xs[:-1], xs[1:]):
            for c, d in zip(zs[:-1], zs[1:]):
                mx, mz = (a + b) / 2, (c + d) / 2
                if any(h[0] < mx < h[2] and h[1] < mz < h[3] for h in holes): continue
                s.quad((a, y, d), (b, y, d), (b, y, c), (a, y, c), top, tint=tint, kind=kind)
                s.quad((a, y - th, c), (b, y - th, c), (b, y - th, d), (a, y - th, d), bot, tint=tintb, kind=kind)
        def rim(x0, z0, x1, z1, s_):
            e = [((x0, z1), (x1, z1)), ((x1, z1), (x1, z0)), ((x1, z0), (x0, z0)), ((x0, z0), (x0, z1))]
            for p, q in e:
                if s_ < 0: p, q = q, p
                s.quad((p[0], y - th, p[1]), (q[0], y - th, q[1]), (q[0], y, q[1]), (p[0], y, p[1]), side, tint=tint, kind=kind)
        rim(x0, z0, x1, z1, 1)
        for h in holes: rim(*h, -1)

    def stairs(s, c, yaw, w, rise, run, mat='conc', n=None, tint=(1, 1, 1), solid=True, rail=None, railmat='plate', railt=(.3, .31, .33), th=.05):
        """local: climbs toward -z from c (bottom centre)"""
        s.push(c, yaw)
        n = n or max(2, round(rise / .18)); r, g = rise / n, run / n
        for i in range(n):
            y0, y1, z0, z1 = i * r, (i + 1) * r, -i * g, -(i + 1) * g
            if solid:
                s.quad((-w / 2, y0, z0), (w / 2, y0, z0), (w / 2, y1, z0), (-w / 2, y1, z0), mat, tint=tint, col=False)
                s.quad((-w / 2, y1, z0), (w / 2, y1, z0), (w / 2, y1, z1), (-w / 2, y1, z1), mat, tint=tint, col=False)
                for sg in (1, -1):
                    p = [(sg * w / 2, 0, z0), (sg * w / 2, 0, z1), (sg * w / 2, y1, z1), (sg * w / 2, y1, z0)]
                    s.poly(p if sg > 0 else p[::-1], mat, tint=tint, col=False)
            else:
                s.cbox((0, y1 - th / 2, (z0 + z1) / 2), (w, th, g + .03), mat, .008, tint=tint, col=False)
        if solid: s.quad((w / 2, 0, -run), (-w / 2, 0, -run), (-w / 2, rise, -run), (w / 2, rise, -run), mat, tint=tint)
        else:
            a = math.atan2(rise, run); Ls = math.hypot(rise, run)
            for sg in (1, -1): s.cbox((sg * (w / 2 + .03), rise / 2 - .04, -run / 2), (.06, .24, Ls), railmat, .01, R=rotX(a), tint=railt, col=False)
        sf = MATS[mat][2]
        v = np.array([(-w / 2, 0, .02), (w / 2, 0, .02), (w / 2, rise, -run + g * .3), (-w / 2, rise, -run + g * .3), (-w / 2, rise, -run), (w / 2, rise, -run), (-w / 2, 0, -run), (w / 2, 0, -run)])
        R_, o = s.xf[-1]
        s.col.setdefault(sf, []).append((v @ R_.T + o, np.array([(0, 1, 2), (0, 2, 3), (3, 2, 5), (3, 5, 4), (1, 7, 5), (1, 5, 2), (0, 3, 4), (0, 4, 6)])))
        if rail:
            for sg in ((1, -1) if rail == 'both' else ((1,) if rail == 'r' else (-1,))):
                x = sg * (w / 2 - .03 if solid else w / 2 + .03)
                pts = [(x, .95, 0), (x, rise + .95, -run)]
                s.tube(pts, .022, railmat, 8, tint=railt); s.tube([(x, .5, 0), (x, rise + .5, -run)], .014, railmat, 6, tint=railt)
                for q in np.linspace(0, 1, max(2, int(run / 1.1) + 1)): s.cyl((x, rise * q, -run * q), (x, rise * q + .95, -run * q), .018, railmat, 6, tint=railt)
                a = math.atan2(rise, run); s.collide((x, rise / 2 + .5, -run / 2), (.05, 1.0, max(.5, math.hypot(rise, run) - .75)), 'metal', R=rotX(a))  # the tilted box must not reach past the first and last step
        s.pop()

    def railing(s, path, h=1.0, y=None, mat='plate', tint=(.3, .31, .33), mid=2, post=1.4, toe=False):
        p = [np.asarray(q, float) if len(q) == 3 else np.array([q[0], y or 0, q[1]]) for q in path]
        for a, b in zip(p[:-1], p[1:]):
            L = np.linalg.norm(b - a); n = max(1, round(L / post)); up = np.array([0, h, 0])
            s.cyl(a + up, b + up, .024, mat, 8, tint=tint)
            for i in range(mid): q = up * (i + 1) / (mid + 1); s.cyl(a + q, b + q, .013, mat, 6, tint=tint, detail=True)
            for i in range(n + 1): q = a + (b - a) * i / n; s.cyl(q, q + up, .02, mat, 6, tint=tint)
            if toe: s.cbox((a + b) / 2 + np.array([0, .07, 0]), (L, .14, .012), mat, .003, yaw=math.degrees(math.atan2(-(b - a)[2], (b - a)[0])), tint=tint, col=False)
            m = (a + b) / 2; dy = b[1] - a[1]
            s.collide(m + np.array([0, h / 2, 0]), (L, h + abs(dy), .05), 'metal', math.degrees(math.atan2(-(b - a)[2], (b - a)[0])))

    def ladder(s, c, yaw, h, w=.46, mat='plate', tint=(.45, .42, .3)):
        s.push(c, yaw)
        for sg in (1, -1):
            s.cbox((sg * w / 2, h / 2 + .4, 0), (.045, h + .8, .07), mat, .008, tint=tint, col=False)
        for i in range(int(h / .3) + 1): s.cyl((-w / 2, .25 + i * .3, 0), (w / 2, .25 + i * .3, 0), .015, mat, 6, tint=tint, caps=False)
        for yy in (h * .15, h * .85):
            for sg in (1, -1): s.cbox((sg * w / 2, yy, -.12), (.03, .03, .22), mat, .005, tint=tint, col=False)
        s.pop()
        r = s.P((0, 0, 0)); R = s.xf[-1][0] @ rotY(math.radians(yaw)); c = s.P(c)
        s.meta.setdefault('ladders', []).append({'pos': list(c), 'fwd': list(R @ np.array([0, 0, -1.])), 'h': h, 'w': w + .3})

    def container(s, c, yaw=0, tint=(.35, .4, .3), open_=False, L=6.06, stack=0, dirty=1, doors=True):
        s.push(c, yaw)
        W, Hh = 2.44, 2.59; tint = s.jitter(tint, .05); fr = tuple(np.array(tint) * .82)
        x, z = L / 2 - .06, W / 2 - .05; y0, y1 = .15, Hh - .08; g = 1.1
        TT = tint
        for sg in (1, -1):
            s.poly([(-x * sg, y0, sg * z), (x * sg, y0, sg * z), (x * sg, y1, sg * z), (-x * sg, y1, sg * z)], 'container', uvo=(0, 0), tint=TT, tile=2.44)
        if open_ is not True: s.poly([(-x, y0, -z), (-x, y0, z), (-x, y1, z), (-x, y1, -z)], 'container', uvo=(0, 0), tint=TT, tile=2.44)
        s.quad((-x, y1, z), (x, y1, z), (x, y1, -z), (-x, y1, -z), 'container', tint=TT, uvo=(0, 0), uvrot=90, tile=2.44)
        s.collide((0, Hh - .04, 0), (L, .08, W), 'metal')
        if open_:
            xi, zi = x - .03, z - .05
            for sg in (1, -1): s.poly([(xi * sg, y0, sg * zi), (-xi * sg, y0, sg * zi), (-xi * sg, y1 - .04, sg * zi), (xi * sg, y1 - .04, sg * zi)], 'container', uvo=(0, 0), tint=TT, tile=2.44)
            s.quad((-xi, y1 - .04, -zi), (xi, y1 - .04, -zi), (xi, y1 - .04, zi), (-xi, y1 - .04, zi), 'container', tint=TT, uvo=(0, 0), tile=2.44)
            if open_ is not True: s.poly([(-xi, y0, zi), (-xi, y0, -zi), (-xi, y1, -zi), (-xi, y1, zi)], 'container', uvo=(0, 0), tint=TT, tile=2.44)
            s.quad((-xi, y0 + .02, zi), (xi, y0 + .02, zi), (xi, y0 + .02, -zi), (-xi, y0 + .02, -zi), 'ply', tint=(.7, .66, .6))
            s.collide((0, .08, 0), (L, .16, W), 'wood')
            for sg in ((1, -1) if open_ is True else (1,)): s.poly([(sg * (x + .55), 0, sg * z), (sg * (x + .55), 0, -sg * z), (sg * x, y0 + .02, -sg * z), (sg * x, y0 + .02, sg * z)], 'tread', tint=(.4, .4, .4))
        else: s.quad((-x, .02, -z), (x, .02, -z), (x, .02, z), (-x, .02, z), 'container', tint=(.3, .3, .3), col=False)
        for sx in (1, -1):
            for sz in (1, -1):
                s.cbox((sx * (L / 2 - .08), Hh / 2, sz * (W / 2 - .08)), (.16, Hh, .16), 'container', .02, tint=fr, col=False, uvscale=.25)
                for yy in (.06, Hh - .06): s.cbox((sx * (L / 2 - .085), yy, sz * (W / 2 - .085)), (.18, .12, .18), 'container', .015, tint=tuple(np.array(fr) * .8), col=False, uvscale=.2)
        for sz in (1, -1):
            for yy in (.08, Hh - .05): s.cbox((0, yy, sz * (W / 2 - .06)), (L - .3, .11, .1), 'container', .015, tint=fr, col=False, uvscale=.2)
        for sx in (1, -1):
            for yy in (.08, Hh - .05): s.cbox((sx * (L / 2 - .07), yy, 0), (.1, .11, W - .3), 'container', .015, tint=fr, col=False, uvscale=.2)
        dt = tuple(np.array(tint) * .95)
        def door(px, pz, rot):
            s.push((px, 0, pz), rot)
            s.cbox((.58, Hh / 2 + .03, 0), (1.12, Hh - .28, .05), 'container', .012, tint=dt, uvscale=.9, col=True)
            for bx in (.32, .86):
                s.cyl((bx, .2, .05), (bx, Hh - .16, .05), .019, 'plate', 7, tint=(.62, .62, .6))
                for yy in (.35, Hh / 2 + .1, Hh - .3): s.cbox((bx, yy, .045), (.1, .06, .05), 'plate', .008, tint=(.5, .5, .5), col=False, detail=True)
                s.cbox((bx + .13, 1.05, .07), (.3, .035, .02), 'plate', .005, tint=(.62, .62, .6), col=False, detail=True)
            s.pop()
        if doors:
            for e in ((1,) if open_ is not True else (1, -1)):
                s.push((0, 0, 0), 0 if e == 1 else 180)
                if open_:
                    door(L / 2 + .02, W / 2 - .1, 90 - 115 - 90 + 180 + 0); s.push((0, 0, 0)); s.pop()
                    door(L / 2 + .02, -W / 2 + .1, -10)
                else:
                    s.push((L / 2 - .015, 0, 0), 90)
                    door(-1.16, 0, 0); door(.04, 0, 0); s.pop()
                s.pop()
        if open_:
            for sg in (1, -1): s.collide((0, Hh / 2, sg * (W / 2 - .05)), (L, Hh, .1), 'metal')
            if open_ is not True: s.collide((-L / 2 + .05, Hh / 2, 0), (.1, Hh, W), 'metal')
        else: s.collide((0, Hh / 2, 0), (L, Hh, W), 'metal')
        s.pop()

    _bag = None
    def bagmesh(s):
        if Kit._bag is None:
            nu, nv = 8, 5; V, N, UV, tri = [], [], [], []
            for j in range(nv + 1):
                for i in range(nu + 1):
                    a = 2 * math.pi * i / nu; b = math.pi * (j / nv - .5)
                    sp = lambda q, e: math.copysign(abs(q) ** e, q)
                    V.append((sp(math.cos(b), .55) * sp(math.cos(a), .62) * .29, sp(math.sin(b), .75) * .095, sp(math.cos(b), .55) * sp(math.sin(a), .62) * .17)); UV.append((i / nu * 1.0, j / nv * .45))
            V = np.array(V); m = nu + 1
            for j in range(nv):
                for i in range(nu): a = j * m + i; tri += [(a, a + m + 1, a + 1), (a, a + m, a + m + 1)]
            tri = np.array(tri); fn = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]); c = V[tri].mean(1); bad = np.einsum('ij,ij->i', fn, c) < 0; tri[bad] = tri[bad][:, ::-1]
            N = V / np.array([.29, .095, .17]) ** 2; N /= np.linalg.norm(N, axis=1)[:, None]
            T = np.cross(UPV, N); T /= np.maximum(1e-6, np.linalg.norm(T, axis=1))[:, None]
            Kit._bag = (V, N, T, np.array(UV), tri)
        return Kit._bag

    def sandbags(s, path, rows=4, tint=(.92, .82, .64), depth=1, mat='canvas', y=0.0, taper=False):
        V, N, T, UV, tri = s.bagmesh()
        path = [np.asarray(p, float) for p in path]
        for a, b in zip(path[:-1], path[1:]):
            L = np.linalg.norm(b - a); d = (b - a) / L; yaw = math.degrees(math.atan2(-d[1], d[0])); n = max(1, int(round(L / .54)))
            rw = rows
            for r in range(rw):
                off = .27 if r % 2 else 0; nn = n - (1 if r % 2 else 0) - (2 * r // 2 if taper else 0)
                for dd in range(depth if r < rows - 1 else 1):
                    vs, ns, ts, us, tr, tn = [], [], [], [], [], []
                    for i in range(nn):
                        x = (i + .5) * L / n + off + (r * .27 if taper else 0)
                        R = rotY(math.radians(yaw + s.rng.uniform(-7, 7))) @ rotZ(s.rng.uniform(-.05, .05)); sc = s.rng.uniform(.94, 1.06, 3)
                        off3 = np.array([a[0] + d[0] * x + d[1] * (dd - .5 * (depth - 1)) * .32, y + .085 + r * .152 + s.rng.uniform(-.008, .008), a[1] + d[1] * x - d[0] * (dd - .5 * (depth - 1)) * .32])
                        k = len(vs) * len(V); vs.append((V * sc) @ R.T + off3); ns.append(N @ R.T); ts.append(T @ R.T); us.append(UV + s.rng.uniform(0, 1, 2)); tr.append(tri + k); tn.append(np.tile(np.array(tint) * s.rng.uniform(.86, 1.1), (len(V), 1)))
                    if vs: s.add(np.concatenate(vs), np.concatenate(ns), np.concatenate(ts), np.concatenate(us), np.concatenate(tr), mat, kind='vb', tint=np.concatenate(tn), col=False)
            m = (a + b) / 2; h = rows * .152 + .03
            s.collide((m[0], y + h / 2, m[1]), (L, h, .3 + .32 * (depth - 1)), 'sand', yaw)

    def hesco(s, c, yaw, n, h=1.4, w=1.1, tint=(.9, .8, .62), rows=1):
        s.push(c, yaw)
        for i in range(n):
            x = (i - (n - 1) / 2) * w; k = s.jitter(tint, .06)
            bul = .05
            for f, nn in (((0, 1), (0, 0, 1)), ((0, -1), (0, 0, -1))):
                sg = f[1]
                g = 3; vs = []
                for j in range(g + 1):
                    for q in range(g + 1):
                        u, v = q / g, j / g; b = bul * math.sin(math.pi * u) * math.sin(math.pi * min(1, v * 1.1)); vs.append(((u - .5) * w * sg + x, v * h, sg * (w / 2 + b)))
                tr = []
                for j in range(g):
                    for q in range(g): a = j * (g + 1) + q; tr += [(a, a + 1, a + g + 2), (a, a + g + 2, a + g + 1)]
                vs = np.array(vs); s.add(vs, np.tile(np.array(nn, float), (len(vs), 1)), np.tile((sg, 0, 0), (len(vs), 1)), np.stack([sg * vs[:, 0] / .9, -vs[:, 1] / .9], 1), tr, 'canvas', kind='lm', tint=k, col=False)
        L = n * w
        for sg in (1, -1): s.poly([(sg * L / 2, 0, sg * w / 2), (sg * L / 2, 0, -sg * w / 2), (sg * L / 2, h, -sg * w / 2), (sg * L / 2, h, sg * w / 2)], 'canvas', tint=tint, col=False)
        nx, nz = max(2, int(L / .37)), 3; V = []
        for j in range(nz + 1):
            for i in range(nx + 1):
                u, v = i / nx, j / nz; e = min(u, 1 - u, 1) * min(v, 1 - v) * 4; V.append(((u - .5) * L, h - .06 + min(.14, e * .7) + s.rng.uniform(-.02, .03) * (0 < v < 1), (.5 - v) * w))
        V = np.array(V); tr = []
        for j in range(nz):
            for i in range(nx): a = j * (nx + 1) + i; tr += [(a, a + 1, a + nx + 2), (a, a + nx + 2, a + nx + 1)]
        s.add(V, *smooth_nt(V, tr), V[:, [0, 2]] / 3.0, tr, 'sand' if 'sand' in s.layers else 'dirt', kind='lm', col=False)
        for sg in (1, -1):
            zz = sg * (w / 2 + .06); x0 = -sg * L / 2
            s.card([(x0, 0, zz), (-x0, 0, zz), (-x0, h, zz), (x0, h, zz)], 'weldmesh', (L / 1.12, h / 1.12), alpha=.12, grid=2.5, shadow=False)
            for i in range(n + 1): s.cyl((-L / 2 + i * w, 0, zz), (-L / 2 + i * w, h, zz), .012, 'plate', 4, tint=(1.1, 1.05, .98), caps=False)
        s.collide((0, h / 2, 0), (L, h, w + .08), 'sand')
        s.pop()

    def twall(s, c, yaw, n, h=3.2, mat='conc', tint=(1, 1, 1)):
        """row of concrete T-walls"""
        s.push(c, yaw)
        prof = [(-.62, 0), (.62, 0), (.62, .16), (.2, .42), (.12, h), (-.12, h), (-.2, .42), (-.62, .16)]
        for i in range(n):
            x = (i - (n - 1) / 2) * 1.52
            s.extrude(prof, 1.48, (x, 0, 0), mat, yaw=90, kind='vb', bevel=.03, sub=1.0, tint=s.jitter(tint, .07))
            for sx in (.38, -.38): s.tube([(x + sx - .07, h - .02, 0), (x + sx - .06, h + .09, 0), (x + sx + .06, h + .09, 0), (x + sx + .07, h - .02, 0)], .014, 'plate', 5, tint=(.5, .4, .35), detail=True)
        L = n * 1.52
        s.collide((0, h / 2, 0), (L, h, .34), 'concrete'); s.collide((0, .15, 0), (L, .3, 1.24), 'concrete')
        s.pop()

    def fence(s, path, h=2.6, y=0.0, razor=True, tint=(.62, .63, .64), leaf='chainlink'):
        path = [np.asarray(p, float) for p in path]
        for a, b in zip(path[:-1], path[1:]):
            L = np.linalg.norm(b - a); n = max(1, round(L / 2.6)); d = (b - a) / L
            pa, pb = np.array([a[0], y, a[1]]), np.array([b[0], y, b[1]]); up = np.array([0, h, 0.])
            s.card([pa, pb, pb + up, pa + up], leaf, (L / .8, h / .8), alpha=.2)
            for i in range(n + 1): q = pa + (pb - pa) * i / n; s.cyl(q, q + up + np.array([0, .06, 0]), .03, 'plate', 7, tint=tint)
            s.cyl(pa + up, pb + up, .02, 'plate', 6, tint=tint, caps=False)
            if razor:
                nn = np.array([-d[1], 0, d[0]]) * .0
                s.card([pa + up + nn, pb + up + nn, pb + up * (1 + .42 / h) + nn, pa + up * (1 + .42 / h) + nn], 'razor', (L / .84, 1), alpha=.15)
            m = (pa + pb) / 2; s.collide((m[0], y + h / 2, m[2]), (L, h, .06), 'fence', math.degrees(math.atan2(-d[1], d[0])))

    def card(s, q, leaf, rep=(1, 1), tint=(1, 1, 1), alpha=.5, grid=1.5, nrmup=0.0, **k):
        """alpha tested card, both faces"""
        q = np.asarray(q, float); L1, L2 = np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[3] - q[0]); nu, nv = max(1, int(L1 / grid)), max(1, int(L2 / grid))
        U, V = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); U = U.ravel()[:, None]; V = V.ravel()[:, None]
        p = q[0] * (1 - U) * (1 - V) + q[1] * U * (1 - V) + q[2] * U * V + q[3] * (1 - U) * V
        n = nrm(np.cross(q[1] - q[0], q[3] - q[0])); n = nrm(n * (1 - nrmup) + UPV * nrmup); t = nrm(q[1] - q[0]); tr = []
        for j in range(nv):
            for i in range(nu): a = j * (nu + 1) + i; tr += [(a, a + 1, a + nu + 2), (a, a + nu + 2, a + nu + 1)]
        return s.add(p, np.tile(n, (len(p), 1)), np.tile(t, (len(p), 1)), np.c_[U * rep[0], (1 - V) * rep[1]], tr, leaf, kind='leaf', tint=tint, col=False, alpha=alpha, dbl=True, **k)

    def cloth(s, corners, leaf, sag=.5, n=(10, 10), rep=(4, 4), tint=(1, 1, 1), alpha=.6, noise=.05, kind='leaf', mat=None):
        q = np.asarray(corners, float); nu, nv = n
        U, V = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); u = U.ravel()[:, None]; v = V.ravel()[:, None]
        p = q[0] * (1 - u) * (1 - v) + q[1] * u * (1 - v) + q[2] * u * v + q[3] * (1 - u) * v
        p[:, 1] -= (sag * 4 * (u * (1 - u) * .5 + v * (1 - v) * .5))[:, 0]; p[:, 1] += s.rng.normal(0, noise, len(p)) * ((u > 0) & (u < 1) & (v > 0) & (v < 1))[:, 0]
        tr = []
        for j in range(nv):
            for i in range(nu): a = j * (nu + 1) + i; tr += [(a, a + 1, a + nu + 2), (a, a + nu + 2, a + nu + 1)]
        N, T = smooth_nt(p, tr); uv = np.c_[u * rep[0], (1 - v) * rep[1]]
        if kind == 'leaf': return s.add(p, N, T, uv, tr, leaf, kind='leaf', tint=tint, col=False, alpha=alpha, dbl=True)
        s.add(p, N, T, uv, tr, mat, kind='vb', tint=tint, col=False); tr2 = np.array(tr)[:, ::-1]
        s.add(p - N * .004, -N, T, uv, tr2, mat, kind='vb', tint=tint, col=False)

    def lamp(s, c, size, color=(1, .95, .85), power=6.0, yaw=0, light=None, rng=9, spot=None, d=(0, -1, 0), housing=True, htint=(.75, .76, .78), flick=0):
        """emissive panel facing down, with an optional baked light"""
        s.push(c, yaw); x, z = size[0] / 2, size[1] / 2
        if housing: s.cbox((0, .03, 0), (size[0] + .06, .05, size[1] + .06), 'plate', .008, tint=htint, col=False)
        s.add([(-x, 0, -z), (x, 0, -z), (x, 0, z), (-x, 0, z)], [(0, -1, 0)] * 4, [(1, 0, 0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2), (0, 2, 3)], 0, kind='emis', tint=color, emis=power, col=False, shadow=False)
        s.pop()
        if light: s.light(np.asarray(c, float) + np.array([0, -.08, 0]), np.array(color) * light, rng, spot, d)

    def light(s, p, col, rng=9, spot=None, d=(0, -1, 0)):
        w = s.P(p); dd = s.xf[-1][0] @ nrm(d)
        s.lights.append([*w, *col, rng, 1.0 if spot else 0.0, *dd, math.cos(math.radians(spot)) if spot else -1.0])

    # ---- scanned props
    def prop(s, name, c, yaw=0, scale=1.0, R=None, tint=(1, 1, 1), col='box', part=None, detail=False, surf=None, shrink=0.0):
        P = load_prop(name if part is None else f'{name}#{part}')
        s.push(c, yaw, None if R is None else rotY(math.radians(yaw)) @ R)
        for m in P['mats']:
            if m['id'] not in s.props: s.props.append(m['id'])
            s.add(m['v'] * scale, m['n'], m['t'], m['uv'], m['tri'], m['id'], kind='prop', tint=s.jitter(tint, .04), col=False, detail=detail)
        lo, hi = P['lo'] * scale, P['hi'] * scale; ce, sz = (lo + hi) / 2, (hi - lo) * (1 - shrink)
        sf = surf or P['surf']
        if col == 'box': s.collide(ce, np.maximum(sz, .03), sf)
        elif col == 'mesh':
            r, o = s.xf[-1]
            for m in P['mats']: s.col.setdefault(sf, []).append((m['v'] * scale @ r.T + o, m['tri']))
        elif col == 'hull':
            from scipy.spatial import ConvexHull
            v = np.concatenate([m['v'] for m in P['mats']]) * scale; h = ConvexHull(v); r, o = s.xf[-1]
            tr = h.simplices.copy(); fn = np.cross(v[tr[:, 1]] - v[tr[:, 0]], v[tr[:, 2]] - v[tr[:, 0]]); bad = np.einsum('ij,ij->i', fn, h.equations[:, :3]) < 0; tr[bad] = tr[bad][:, ::-1]
            s.col.setdefault(sf, []).append((v @ r.T + o, tr))
        s.pop()

    def terrain(s, fn, x0, z0, x1, z1, step, mats=('sand', 'concfloor'), weight=None, tintf=None, kind='gnd', col=True, uvrot=0, skip=None):
        """heightfield; fn(x,z)->y arrays; weight(x,z)->0..1 for the second layer"""
        nx, nz = int(round((x1 - x0) / step)), int(round((z1 - z0) / step)); X, Z = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(z0, z1, nz + 1))
        Y = fn(X, Z); V = np.stack([X, Y, Z], 2).reshape(-1, 3); tr = []
        id_ = lambda i, j: j * (nx + 1) + i
        I, J = np.meshgrid(np.arange(nx), np.arange(nz)); I = I.ravel(); J = J.ravel(); cx, cz = x0 + (I + .5) * step, z0 + (J + .5) * step
        if skip is not None: k = ~skip(cx, cz); I, J = I[k], J[k]
        a, b, c, d = id_(I, J + 1), id_(I + 1, J + 1), id_(I + 1, J), id_(I, J); tr = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        N, T = smooth_nt(V, tr); tl = MATS[mats[0]][1]; w = np.zeros(len(V)) if weight is None else np.clip(weight(V[:, 0], V[:, 2]), 0, 1)
        used = np.unique(tr); m = -np.ones(len(V), int); m[used] = np.arange(len(used)); tr = m[tr]; V, N, T, w = V[used], N[used], T[used], w[used]
        tint = np.ones((len(V), 3)) if tintf is None else tintf(V[:, 0], V[:, 2])
        return s.add(V, N, np.tile([1., 0, 0], (len(V), 1)), V[:, [0, 2]] / tl, tr, mats[0], kind=kind, layb=mats[1], blend=w, tint=tint, col=col)

    def decal(s, c, size, img, n=(0, 1, 0), rot=0.0, depth=.35, tint=(1, 1, 1), alpha=1.0, kinds=('lm', 'gnd')):
        """projected mesh decal, clipped from the surfaces below and sharing their lightmap texels"""
        r, o = s.xf[-1]
        s.decals.append(dict(c=np.asarray(c, float) @ r.T + o, n=r @ nrm(n), size=size, img=img, rot=rot, depth=depth, tint=tint, alpha=alpha))

    # ---- output
    def build(s, out, opts, sky, env):
        from mapbuild import build
        return build(s, out, opts, sky, env)


def smooth_nt(V, tri):
    V = np.asarray(V, float); tri = np.asarray(tri)
    fn = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]); N = np.zeros_like(V)
    for i in range(3): np.add.at(N, tri[:, i], fn)
    N /= np.maximum(1e-12, np.linalg.norm(N, axis=1))[:, None]
    T = np.tile([1., 0, 0], (len(V), 1)); T -= N * np.einsum('ij,ij->i', T, N)[:, None]; l = np.linalg.norm(T, axis=1); T[l < .05] = [0, 0, 1]; T /= np.maximum(1e-6, np.linalg.norm(T, axis=1))[:, None]
    return N, T


def subdivide(V, N, T, UV, tri, L, passes=6):
    """crack free midpoint subdivision until edges are shorter than L"""
    V, N, T, UV, tri = [np.asarray(a, float) for a in (V, N, T, UV)] + [np.asarray(tri, int)]
    for _ in range(passes):
        e = np.stack([tri, np.roll(tri, -1, 1)], 2)  # t,3,2
        ln = np.linalg.norm(V[e[:, :, 0]] - V[e[:, :, 1]], axis=2); sp = ln > L
        if not sp.any(): break
        ek = np.sort(e[sp], 1); u, inv = np.unique(ek, axis=0, return_inverse=True); inv = inv.ravel(); base = len(V)
        mid = lambda A: (A[u[:, 0]] + A[u[:, 1]]) / 2
        V = np.concatenate([V, mid(V)]); n = mid(N); N = np.concatenate([N, n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]]); T = np.concatenate([T, mid(T)]); UV = np.concatenate([UV, mid(UV)])
        M = -np.ones(sp.shape, int); M[sp] = base + inv; out = []
        for (a, b, c), (x, y, z) in zip(tri.tolist(), M.tolist()):
            k = (x >= 0) + (y >= 0) + (z >= 0)
            if k == 0: out.append((a, b, c))
            elif k == 3: out += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
            elif k == 1:
                if x >= 0: out += [(a, x, c), (x, b, c)]
                elif y >= 0: out += [(b, y, a), (y, c, a)]
                else: out += [(c, z, b), (z, a, b)]
            else:
                if x < 0: out += [(y, c, z), (a, b, y), (a, y, z)]
                elif y < 0: out += [(a, x, z), (x, b, c), (x, c, z)]
                else: out += [(x, b, y), (a, x, y), (a, y, c)]
        tri = np.array(out)
    return V, N, T, UV, tri


def face_yaw(name, x, z, tx=0.0, tz=0.0):
    """yaw that turns the scanned side of a one sided rock toward (tx, tz)"""
    P = load_prop(name); n = np.zeros(3)
    for m in P['mats']: v, t = m['v'], m['tri']; n += np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]).sum(0)
    return math.degrees(math.atan2(tx - x, tz - z) - math.atan2(n[0], n[2]))

_props = {}
def load_prop(key):
    if key not in _props:
        f = f'{WORK}/props/{key}.npz'
        if not os.path.exists(f): subprocess.run([sys.executable, f'{HERE}/props.py', key], check=True)
        d = np.load(f, allow_pickle=True); _props[key] = d['p'].item()
    return _props[key]
