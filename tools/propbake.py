"""Low poly stand-ins for scanned props: a clean shell with fresh UVs that carries the scan's colour, normals and occlusion.
usage: propbake.py [-f] [names...]   writes work/props/<name>.npz and the baked textures beside it"""
import json, math, os, re, struct, subprocess, sys, tempfile
import numpy as np, cv2
import props as P, simplify as SM
from paths import native
HERE = os.path.dirname(os.path.abspath(__file__)); RES = 1024
# name: dict(rx: which objects, split: one stand-in per material, shapes: [...]). Shapes use the scan's own space, y up:
#   ('box', lo, hi)   ('open', lo, hi, wall, floor, axis) box open towards +axis   ('cyl', (x, z), radius, y0, y1, sides)
#   ('pot', (x, z), radius, wall, y0, y1, floor, sides) open cylinder
#   ('bar', lo, hi) box of plain dark metal, for frames the scan does not have
#   ('obb', lo, hi) tilted box around the parts inside the window   ('shell', tris, lo, hi) simplified copy of the parts inside the window
# depth: how far a flat stand-in looks into the scan behind it, as a share of its size. dark: what it finds nothing behind is a hole, not an edge
# sat: colour strength. back: leave out faces turned to the wall. notch in 'open': (sides, half width below, half width above, depth)
def sym(kind, lo, hi, *a): return [(kind, lo, hi, *a), (kind, (-hi[0], *lo[1:]), (-lo[0], *hi[1:]), *a)]
ALL = ((-99,) * 3, (99,) * 3); O = .5  # half the distance between the two variants of the air conditioner
crate2 = lambda x: [('box', (x - .385, .014, -.216), (x + .385, .252, .216))]
CFG = {
 'wooden_military_crate': dict(sat=.70, shapes=[('box', (-.602, .031, -.231), (.602, .440, .231)), *sym('box', (.342, .436, -.229), (.402, .464, .229)), ('box', (-.026, .436, -.229), (.026, .464, .229)), *sym('box', (.416, .056, .228), (.476, .414, .26)), *sym('box', (.416, .056, -.26), (.476, .414, -.228)), *sym('box', (.261, .003, -.229), (.311, .034, .229)), *sym('box', (.083, .003, -.229), (.132, .034, .229))]),
 'old_military_crate': dict(shapes=[('box', (-.886, .014, -.217), (-.114, .254, .217)), ('box', (-.886, .236, -.230), (-.114, .286, .234)), ('open', (.114, .014, -.217), (.886, .254, .217), .028, .052, 1), ('obb', (.10, .11, -.70), (.90, .27, -.20))]
   + [('box', (x, .280, -.216), (x + .064, .301, .216)) for x in (-.77, -.294)] + [('box', (x, 0, -.215), (x + .064, .018, .215)) for x in (-.77, -.294, .23, .706)]),
 'metal_tool_chest': dict(shapes=[('open', (-.357, .001, -.126), (.303, .349, .180), .007, .276, 1), ('open', (-.357, .349, -.197), (.303, .653, -.125), .006, -.191, 2)]),
 'power_box_01': dict(shapes=[('open', (-.171, -.252, -.047), (.171, .252, .047), .016, .014, 2), ('obb', (-.30, -.26, .03), (-.16, .26, .36))]),
 'classic_laptop': dict(shapes=[('box', (-.325, .003, -.240), (.325, .070, .243)), ('obb', (-.33, .07, -.24), (.33, .55, -.18))]),
 'water_manhole_cover': dict(shapes=[('cyl', (0, 0), .345, -.029, .039, 22)]),
 'exterior_aircon_unit': dict(split=True, depth=.3, dark=True, bottom=True, shapes=[('box', (-.378, .114, -.103), (.378, .608, .115)), ('box', (.378, .421, -.05), (.402, .585, .067)), *sym('box', (.238, .058, -.2), (.277, .114, .158)), *sym('box', (.233, 0, -.216), (.283, .25, -.2))]),
 'plastic_crate_01': dict(depth=1.2, dark=True, shapes=[('open', (-.147, 0, -.202), (.147, .263, .202), .006, .008, 1, ('x', .044, .058, .015))]), 'plastic_crate_02': dict(depth=1.2, dark=True, shapes=[('open', (-.247, 0, -.197), (.247, .253, .197), .006, .008, 1, ('z', .120, .156, .033))]),
 'vintage_radio_transceiver': dict(shapes=[('box', (-.142, 0, -.137), (.144, .136, .107)), ('box', (-.084, .13, .023), (-.01, .201, .085)), ('obb', (.02, -.01, .16), (.135, .035, .275)), ('shell', 230, (-.29, .03, -.05), (-.18, .44, .05)), ('shell', 130, (.14, 0, .13), (.24, .22, .23))]),
 'metal_trash_can': dict(shapes=[('pot', (.5, 0), .270, .010, 0, .904, .08, 18), ('pot', (-.5, 0), .270, .010, 0, .904, .08, 18), ('shell', 110, (.04, 0, -.29), (.24, .56, .29)), ('shell', 110, (-.96, 0, -.28), (-.76, .56, .28))]),
 'ammo_box': dict(sat=.80, shapes=[('box', (-.0405, 0, -.1235), (.0405, .150, .1235)), ('box', (-.043, .118, -.127), (.043, .157, .127)), ('box', (-.034, .061, .12), (.034, .142, .128)), ('box', (-.010, .15, -.038), (.010, .177, .044))]),
 'rollershutter_door': dict(split=True, back=True, shapes=[('box', (-.54, 0, -.001), (.54, 2.12, .018)), ('box', (-.54, 2.1, -.001), (.54, 2.4, .297))]), 'rollershutter_window_01': dict(split=True, back=True, shapes=[('box', (-1.05, 0, -.001), (1.05, 1.57, .018)), ('box', (-1.05, 1.55, -.001), (1.05, 1.851, .297))]),
 'modular_street_seating': dict(rx=r'^(legs_double|legs_single|seat$|seat_back|back_support_[rl])', drop=.02, shapes=[('box', (-2.08, .424, -.3), (-.24, .451, .3)), ('obb', (-2.05, .48, -.4), (-.3, .88, -.25)), ('bar', (-2.29, .392, -.20), (-.02, .425, -.16)), ('bar', (-2.29, .392, .16), (-.02, .425, .20)), ('bar', (-2.3, .145, -.02), (-.02, .185, .02)), ('shell', 90, (-2.4, -.01, -.32), (-2.2, .46, .32)), ('shell', 90, (-.1, -.01, -.32), (.1, .46, .32)), ('obb', (-.28, .42, -.38), (-.13, .88, -.19)), ('obb', (-2.19, .42, -.38), (-2.04, .88, -.19))]),
 'fire_hydrant': dict(rx=r'aged', shapes=[('shell', 520, *ALL)], drop=.06), 'hanging_industrial_lamp': dict(bottom=True, rod=True, drop=.05, shapes=[('shell', 330, *ALL)]),
}
def cast(V, T, o=None, d=None, tmax=0, want=1, ap=None, an=None, dist=0, rays=40, dirs=0):
    n = 0 if o is None else len(o); a = 0 if ap is None else len(ap)
    with tempfile.TemporaryDirectory() as td:
        with open(td + '/i', 'wb') as f:
            f.write(struct.pack('i', len(V)) + np.asarray(V, '<f4').tobytes() + struct.pack('i', len(T)) + np.asarray(T, '<i4').tobytes() + struct.pack('i', n))
            if n: f.write(np.concatenate([o, d, np.broadcast_to(tmax, n)[:, None], np.full((n, 1), want)], 1).astype('<f4').tobytes())
            f.write(struct.pack('i', a))
            if a: f.write(np.concatenate([ap, an], 1).astype('<f4').tobytes())
            f.write(struct.pack('fii', dist, rays, dirs))
        subprocess.run([native('cast'), td + '/i', td + '/o'], check=True); b = open(td + '/o', 'rb').read()
    h = np.frombuffer(b, np.dtype([('tri', '<i4'), ('u', '<f4'), ('v', '<f4'), ('t', '<f4')]), n); return h, np.frombuffer(b, '<f4', a, n * 16), np.frombuffer(b, np.uint8, len(T) if dirs else 0, n * 16 + a * 4)
nz = lambda a: a / np.maximum(1e-12, np.linalg.norm(a, axis=-1, keepdims=True))
def weld(v, t, tol):
    u, inv = np.unique(np.round(v / tol).astype(np.int64), axis=0, return_inverse=True); inv = inv.ravel(); q = np.zeros((len(u), 3)); q[inv] = v; t = inv[t]; ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); return q.astype(np.float32), t[ok].astype(np.int32)
def parts(v, t):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    return connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (len(v), len(v))), directed=False)[1][t[:, 0]]
def window(v, t, lab, lo, hi):
    keep = np.zeros(len(t), bool)
    for k in np.unique(lab): q = lab == k; p = v[np.unique(t[q])]; keep |= q & bool((p.min(0) >= np.array(lo) - 1e-3).all() and (p.max(0) <= np.array(hi) + 1e-3).all())
    return keep
def shell(v, t, budget, size, drop):
    """what can be seen from outside, without the small hardware, simplified by shape alone"""
    t = t[cast(v, t, dirs=96)[2] > 0]; lab = parts(v, t); keep = np.zeros(len(t), bool)
    for k in np.unique(lab): s = lab == k; e = np.sort(np.ptp(v[np.unique(t[s])], 0)); keep |= s & (np.linalg.norm(e) > drop * size and e[1] > drop * size * .35)
    r, e = SM.simplify(t[keep], v, size * .04, budget, SM.ABS | SM.PRUNE); return r
def box_faces(lo, hi, ax=np.eye(3)):
    c = [np.array((x, y, z)) @ ax for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; return [[c[i] for i in f] for f in ((1, 5, 7, 3), (4, 0, 2, 6), (5, 4, 6, 7), (0, 1, 3, 2), (3, 7, 6, 2), (0, 4, 5, 1))]
def open_box(lo, hi, wall, floor, axis, notch=None):
    """floor: height of the inner floor along the open axis"""
    R = {1: np.eye(3), 2: np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]])}[axis]; a, b = np.array(lo) @ R.T, np.array(hi) @ R.T; lo, hi = np.minimum(a, b), np.maximum(a, b)  # rows of R: world axes of the canonical x, y, z
    o = np.array([(lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2])]); i = np.array([(lo[0] + wall, lo[2] + wall), (hi[0] - wall, lo[2] + wall), (hi[0] - wall, hi[2] - wall), (lo[0] + wall, hi[2] - wall)]); at = lambda c, y: np.array((c[0], y, c[1])) @ R; F = [[at(o[k], lo[1]) for k in range(4)], [at(i[k], floor) for k in (3, 2, 1, 0)]]
    for k in range(4):
        n = (k + 1) % 4; L = np.linalg.norm(o[n] - o[k]); st = [(0, hi[1]), (1, hi[1])]
        if notch and 'zxzx'[k] == notch[0]: st = [(0, hi[1]), (.5 - notch[2] / L, hi[1]), (.5 - notch[1] / L, hi[1] - notch[3]), (.5 + notch[1] / L, hi[1] - notch[3]), (.5 + notch[2] / L, hi[1]), (1, hi[1])]
        for (f, y), (g, z) in zip(st, st[1:]): oa, ob, ia, ib = o[k] + (o[n] - o[k]) * f, o[k] + (o[n] - o[k]) * g, i[k] + (i[n] - i[k]) * f, i[k] + (i[n] - i[k]) * g; F += [[at(ob, lo[1]), at(oa, lo[1]), at(oa, y), at(ob, z)], [at(ia, floor), at(ib, floor), at(ib, z), at(ia, y)], [at(ob, z), at(oa, y), at(ia, y), at(ib, z)]]
    return F
def pot(c, r, wall, y0, y1, floor, n):
    a = np.arange(n + 1) * 2 * math.pi / n; P2 = lambda q, y: [np.array((c[0] + q * math.cos(x), y, c[1] + q * math.sin(x))) for x in a]; o0, o1, i0, i1 = P2(r, y0), P2(r, y1), P2(r - wall, floor), P2(r - wall, y1); F = []
    for k in range(n): F += [[o0[k], o1[k], o1[k + 1], o0[k + 1]], [i0[k + 1], i1[k + 1], i1[k], i0[k]], [o1[k], i1[k], i1[k + 1], o1[k + 1]]]
    v, t = quads(F); m = len(v); f = [np.array((c[0], floor, c[1]))] + i0[:-1]; return np.concatenate([v, np.array(f, np.float32)]), np.concatenate([t, np.array([(m, m + 1 + (k + 1) % n, m + 1 + k) for k in range(n)], np.int32)])
def obb(v, t):
    a = P.tri_area(v, t); c = v[t].mean(1); m = (c * a[:, None]).sum(0) / a.sum(); w, ax = np.linalg.eigh(((c - m) * a[:, None]).T @ (c - m)); ax = ax.T[::-1].copy()
    if np.linalg.det(ax) < 0: ax[2] *= -1
    q = v[np.unique(t)] @ ax.T; return box_faces(np.percentile(q, 1, axis=0), np.percentile(q, 99, axis=0), ax)
def cylinder(c, r, y0, y1, n):
    a = np.arange(n) * 2 * math.pi / n; p = [(c[0] + r * math.cos(x), c[1] + r * math.sin(x)) for x in a]; v = [(x, y, z) for y in (y0, y1) for x, z in p]; t = [q for i in range(n) for q in ((i, n + i, n + (i + 1) % n), (i, n + (i + 1) % n, (i + 1) % n))] + [(n, n + i + 1, n + i) for i in range(1, n - 1)]; return np.array(v, np.float32), np.array(t, np.int32)
def build(v, t, size, cfg, shift):
    """returns vertices, triangles and which of them look straight into the scan"""
    v, t = weld(v, t, size * 2e-4); lab = parts(v, t); V, T, Q = [], [], []; b = 0; sh = np.array([shift, 0, 0]); lo = v.min(0)
    for k, *a in cfg['shapes']:
        if k in ('box', 'bar'): x, y = quads(box_faces(np.array(a[0]) + sh, np.array(a[1]) + sh))
        elif k == 'open': x, y = quads(open_box(*a))
        elif k == 'cyl': x, y = cylinder(*a)
        elif k == 'pot': x, y = pot(*a)
        elif k == 'obb': x, y = quads(obb(v, t[window(v, t, lab, *a)]))
        elif k == 'shell': y = shell(v, t[window(v, t, lab, *a[1:])], a[0], size, cfg.get('drop', .04)); x = v
        V.append(x); T.append(y + b); Q.append(np.full(len(y), {'shell': 0, 'bar': 2}.get(k, 1))); b += len(x)
    if cfg.get('rod'): top = V[0][np.unique(T[0])][:, 1].max(); cx, cz = v[v[:, 1] > top + .05][:, [0, 2]].mean(0); x, y = quads(box_faces((cx - .007, top - .02, cz - .007), (cx + .007, v[:, 1].max(), cz + .007))); V.append(x); T.append(y + b); Q.append(np.ones(len(y), int))
    V, T, Q = map(np.concatenate, (V, T, Q)); seen = cast(V, T, dirs=128)[2] > 0; n = nz(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))
    if not cfg.get('bottom'): seen &= ~((n[:, 1] < -.9) & (V[T].max(1)[:, 1] < lo[1] + size * .03))
    if cfg.get('back'): seen &= n[:, 2] > -.9
    return V.astype(np.float32), T[seen].astype(np.int32), Q[seen]
def quads(F): v = np.array([p for f in F for p in f], np.float32); t = np.array([[i * 4 + a, i * 4 + b, i * 4 + c] for i in range(len(F)) for a, b, c in ((0, 1, 2), (0, 2, 3))], np.int32); return v, t
def smooth(v, t, ang=40):
    """corner normals: faces meeting at less than ang degrees share one"""
    v, t = weld(v, t, 1e-5); f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); fn = nz(f); by = {}
    for i, q in enumerate(t):
        for j in q: by.setdefault(int(j), []).append(i)
    c = math.cos(math.radians(ang)); N = np.zeros((len(t), 3, 3))
    for i, q in enumerate(t):
        for k, j in enumerate(q): m = by[int(j)]; w = fn[m] @ fn[i] > c; N[i, k] = f[m][w].sum(0)
    N = nz(N).reshape(-1, 3); q = np.concatenate([t.reshape(-1, 1), np.round(N * 200)], 1); _, ix, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); return v[t.ravel()[ix]], N[ix].astype(np.float32), inv.reshape(-1, 3).astype(np.int32)
def unwrap(v, n, t):
    import xatlas
    a = xatlas.Atlas(); a.add_mesh(v.astype(np.float32), t.astype(np.uint32), n.astype(np.float32)); c = xatlas.ChartOptions(); c.max_iterations = 4; c.normal_deviation_weight = 1.6; o = xatlas.PackOptions(); o.resolution = RES; o.padding = 6; o.bilinear = True; o.rotate_charts = True; o.bruteForce = True; a.generate(c, o)
    if a.atlas_count > 1: o.texels_per_unit = a.texels_per_unit * .9; a.generate(c, o)
    m, i, uv = a.get_mesh(0); return v[m], n[m], i.reshape(-1, 3).astype(np.int32), uv.astype(np.float32)
def tangents(v, n, t, uv):
    e1, e2 = v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]; d1, d2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]; r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; s = np.sign(r)[:, None]; tu, tv = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * s, (e2 * d1[:, :1] - e1 * d2[:, :1]) * s; T, Bt = np.zeros_like(v), np.zeros_like(v)
    for k in range(3): np.add.at(T, t[:, k], nz(tu)); np.add.at(Bt, t[:, k], -nz(tv))  # image rows run down, the bitangent runs up
    T = nz(T - n * (T * n).sum(1, keepdims=True)); w = np.where((np.cross(n, T) * Bt).sum(1) < 0, -1., 1.); return T.astype(np.float32), w.astype(np.float32)
def raster(uv, t, res):
    I = np.full((res, res), -1, np.int32); A, C = np.zeros((res, res), np.float32), np.zeros((res, res), np.float32); D = np.full((res, res), 1e9, np.float32); p = uv * res
    for i, q in enumerate(t):
        a, b, c = p[q]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), c) - 2).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c) + 2).astype(int); x0, y0, x1, y1 = max(0, x0), max(0, y0), min(res, x1), min(res, y1); X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9 or X.size == 0: continue
        u = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / det; w = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / det; out = np.maximum(0, np.maximum(np.maximum(-u, -w), u + w - 1)); u2, w2 = np.clip(u, 0, 1), np.clip(w, 0, 1); s = np.maximum(1, u2 + w2); u2, w2 = u2 / s, w2 / s; px = a[0] + (b[0] - a[0]) * u2 + (c[0] - a[0]) * w2; py = a[1] + (b[1] - a[1]) * u2 + (c[1] - a[1]) * w2; dd = np.where(out > 0, np.hypot(X - px, Y - py), 0)
        S = (slice(y0, y1), slice(x0, x1)); m = (dd < 1.6) & (dd < D[S]); D[S] = np.where(m, dd, D[S]); I[S] = np.where(m, i, I[S]); A[S] = np.where(m, u2, A[S]); C[S] = np.where(m, w2, C[S])
    return I, A, C
def tex(p): a = cv2.imread(p, cv2.IMREAD_COLOR); return a[:, :, ::-1].astype(np.float32) / 255
def pick(img, uv): h, w = img.shape[:2]; x, y = (uv[:, 0] % 1) * w - .5, (uv[:, 1] % 1) * h - .5; n = len(uv); W = 4096; H = (n + W - 1) // W; mx, my = np.zeros(W * H, np.float32), np.zeros(W * H, np.float32); mx[:n], my[:n] = x, y; return cv2.remap(img, mx.reshape(H, W), my.reshape(H, W), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).reshape(-1, 3)[:n]
def tint(a, f):
    import texarray as TA; return TA.srgb(TA.lin(a) * np.asarray(f, np.float32)).astype(np.float32)
def bake(H, low, size, pid, depth, dark, sat):
    """H: detailed surfaces [dict(v,n,t,tw,uv,tri,im)], low: (v, tris)"""
    v, n, t = smooth(low[0], low[1]); C0 = v[t].mean(1); v, n, t, uv = unwrap(v, n, t); from scipy.spatial import cKDTree as KD; flat = low[2][KD(C0).query(v[t].mean(1))[1]]; T, w = tangents(v, n, t, uv); I, A, C = raster(uv, t, RES); yy, xx = np.where(I >= 0); q = t[I[yy, xx]]; b = np.stack([1 - A[yy, xx] - C[yy, xx], A[yy, xx], C[yy, xx]], 1)[:, :, None]; mix = lambda a: (a[q] * b).sum(1); p, nn, tt = mix(v), nz(mix(n)), mix(T); tt = nz(tt - nn * (tt * nn).sum(1, keepdims=True)); bb = np.cross(nn, tt) * w[q[:, :1]]
    cards = [m for m in H if m['card']]; H = [m for m in H if not m['card']]; off = np.cumsum([0] + [len(m['v']) for m in H]); V = np.concatenate([m['v'] for m in H]); TR = np.concatenate([m['tri'] + o for m, o in zip(H, off)]); mid = np.concatenate([np.full(len(m['tri']), i) for i, m in enumerate(H)]); N, TT, TW, UV = (np.concatenate([m[k] for m in H]) for k in ('n', 't', 'tw', 'uv'))
    fn = nz(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]))[I[yy, xx]]; hit = np.zeros(len(p), np.dtype([('tri', '<i4'), ('u', '<f4'), ('v', '<f4'), ('t', '<f4')])); hit['tri'] = -1
    fl = flat[I[yy, xx]] == 1; sh = flat[I[yy, xx]] == 0; bar = flat[I[yy, xx]] == 2
    for cage, dep, d, who in ((.03, depth, fn, fl), (.012, .02, nn, sh), (.03, .04, nn, sh), (.03, .05, fn, sh), (.06, .12, fn, sh)):
        m = np.where((hit['tri'] < 0) & who)[0]
        if len(m): hit[m] = cast(V, TR, p[m] + d[m] * size * cage, -d[m], size * (cage + dep), 1)[0]
    ok = hit['tri'] >= 0; k = np.where(ok)[0]; ht = TR[hit['tri'][k]]; hb = np.stack([1 - hit['u'][k] - hit['v'][k], hit['u'][k], hit['v'][k]], 1)[:, :, None]; hm = lambda a: (a[ht] * hb).sum(1); hp, hn, htt = hm(V), nz(hm(N)), hm(TT); htt = nz(htt - hn * (htt * hn).sum(1, keepdims=True)); hbt = np.cross(hn, htt) * TW[ht[:, :1]]; huv = hm(UV); hg = nz(np.cross(V[ht[:, 1]] - V[ht[:, 0]], V[ht[:, 2]] - V[ht[:, 0]]))
    D, R, S = np.full((len(p), 3), .02, np.float32), np.tile(np.float32([.25, .8, 0]), (len(p), 1)), np.tile(np.float32([0, 0, 1]), (len(p), 1)); mm = mid[hit['tri'][k]]
    for i, m in enumerate(H):
        s = np.where(mm == i)[0]; im = m['im']
        if not len(s): continue
        if 'diff' not in im: D[k[s]] = tint(np.ones(3, np.float32), m['tint']); R[k[s]] = (1, .12, 0); S[k[s]] = hn[s]; continue
        D[k[s]] = tint(pick(tex(im['diff']), huv[s]), m['tint']); R[k[s]] = pick(tex(im['arm']), huv[s]) if 'arm' in im else (1, .7, 0); a = pick(tex(im['nor']), huv[s]) * 2 - 1 if 'nor' in im else np.float32([[0, 0, 1]]); S[k[s]] = nz(htt[s] * a[:, :1] + hbt[s] * a[:, 1:2] + hn[s] * np.maximum(.05, a[:, 2:3]))
    _, ao, _ = cast(V, TR, ap=hp + hg * size * 6e-4, an=nz(hg + hn * .5), dist=size * .13, rays=48); R[k, 0] *= .12 + .88 * ao; S[~ok] = nn[~ok]; ok[bar] = True; D[bar] = (.19, .19, .20); R[bar] = (1, .5, .7); S[bar] = nn[bar]; good = ok | dark;
    for m in cards:  # wire mesh in front of a dark coil
        c = np.where(~ok)[0]; h = cast(m['v'], m['tri'], p[c] + fn[c] * size * .03, -fn[c], size * (.03 + depth), 0)[0]; g = h['tri'] >= 0; c, h = c[g], h[g]
        if len(c): q = m['tri'][h['tri']]; w3 = np.stack([1 - h['u'] - h['v'], h['u'], h['v']], 1)[:, :, None]; a = pick(tex(m['im']['op']), (m['uv'][q] * w3).sum(1))[:, :1]; D[c] = (a * .62 + (1 - a) * .11) * np.where(h['t'] > size * .09, .16, 1.)[:, None]; R[c] = np.c_[.45 + .55 * a, .75 - .2 * a, a * .6]; ok[c] = True
    if sat < 1: g = (D @ np.float32([.3, .55, .15]))[:, None]; D = g + (D - g) * sat
    q3 = np.stack([(S * tt).sum(1), (S * bb).sum(1), (S * nn).sum(1)], 1); q3[:, 2] = np.maximum(q3[:, 2], .15); q3 = nz(q3) * .5 + .5; cov = (I >= 0).astype(np.uint8); out = {}
    for key, a in (('diff', D), ('nor', q3), ('arm', R)):
        g = np.zeros((RES, RES, 3), np.float32); g[yy[good], xx[good]] = a[good]; c = np.zeros_like(cov); c[yy[good], xx[good]] = 1
        for _ in range(48):  # grow the charts so mip levels stay clean
            bl = cv2.blur(g * c[..., None], (3, 3)); cn = cv2.blur(c.astype(np.float32), (3, 3)); e = (c == 0) & (cn > 0); g[e] = (bl / np.maximum(1e-6, cn)[..., None])[e]; c[e] = 1
        g[c == 0] = a.mean(0); f = f'{P.OUT}/{pid}_lp_{key}.png'; cv2.imwrite(f, (np.clip(g, 0, 1) * 255 + .5).astype(np.uint8)[:, :, ::-1]); out[key] = f
    json.dump(out, open(f'{P.OUT}/{pid}.tex.json', 'w')); print(f'    {pid}: {len(t)} tris, {len(v)} verts, missed {(~ok).mean() * 100:.1f}% of texels, charts filled {cov.mean() * 100:.0f}%', flush=True); return dict(id=pid, v=v.astype(np.float32), n=n.astype(np.float32), t=T, tw=w, uv=uv, tri=t)
def run(names):
    for name in names:
        out = f'{P.OUT}/{name}.npz'; src = name.split('#')[0]; cfg = CFG[src]; H = P.surfaces(name, cfg.get('rx')); mats = []
        for grp in ([[m] + [c for c in H if c['card'] and abs(c['node'][0] - m['node'][0]) < .01] for m in H if 'diff' in m['im']] if cfg.get('split') else [H]):
            solid = [m for m in grp if not m['card']]; v = np.concatenate([m['v'] for m in solid]); off = np.cumsum([0] + [len(m['v']) for m in solid]); t = np.concatenate([m['tri'] + o for m, o in zip(solid, off)]); lo, hi = v.min(0), v.max(0); size = float(np.linalg.norm(hi - lo)); low = build(v, t, size, cfg, grp[0]['node'][0] if cfg.get('split') else 0)
            m = bake(grp, low, size, re.sub(r'\W', '_', f'{src}__{grp[0]["mat"]}'), cfg.get('depth', .06), cfg.get('dark', False), cfg.get('sat', 1.)); r = P.rays(lo, hi); r0, z0 = P.look(v, t, r); r1, z1 = P.look(m['v'], m['tri'], r); see = r0 == 1; print(f'    holes {((r1 != 1) & see).sum() / see.sum() * 100:.1f}%, moved {(np.abs(z1 - z0)[(r1 == 1) & see] > size * .03).mean() * 100:.1f}%', flush=True); mats.append(m)
        P.save(out, mats, P.CFG[src][1] if src in P.CFG else 'metal'); print(name, 'tris', sum(len(m['tri']) for m in mats), flush=True)
if __name__ == '__main__': run([x for x in sys.argv[1:] if x != '-f'] or list(CFG))
