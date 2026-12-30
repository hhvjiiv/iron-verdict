#!/usr/bin/env python3
"""Plants made from scans. A scanned tree has millions of triangles; this photographs its branches onto a few flat cards
(colour, coverage and the shade inside the crown) and notes where the real branches sit, so that town.tree() can put the
cards back in the same places. Output: layers for world/tex/cutouts.png (see decals.py) and tools/flora.json"""
import json, math, os, sys, time, numpy as np, cv2
from texarray import need
HERE = os.path.dirname(os.path.abspath(__file__)); R = 512
UP = np.array([0, 1., 0], np.float32)
def nrm(v): return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))
def load(name, node, skip=()):
    """triangles of one variant of a scan, grouped by material: {material: (corner positions, corner normals, corner uv, colour picture)}"""
    d = need('model', name); g = json.load(open(f'{d}/{name}.gltf')); buf = [np.memmap(f'{d}/{b["uri"]}', np.uint8, 'r') for b in g['buffers']]; T = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; W = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}; out = {}
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = np.dtype(T[a['componentType']]); w = W[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0) or t.itemsize * w; n = a['count']; b = buf[v['buffer']]
        return np.frombuffer(b[o:o + n * w * t.itemsize].tobytes(), t).reshape(n, w) if st == t.itemsize * w else np.frombuffer(np.lib.stride_tricks.as_strided(b[o:], (n, t.itemsize * w), (st, 1)).tobytes(), t).reshape(n, w)
    for nd in g['nodes']:
        if nd['name'] != node: continue
        for p in g['meshes'][nd['mesh']]['primitives']:
            m = g['materials'][p['material']]
            if any(s in m['name'] for s in skip): continue
            tri = acc(p['indices']).reshape(-1, 3).astype(np.int64); A = p['attributes']; im = cv2.imread(f'{d}/' + g['images'][g['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]['uri'])[:, :, ::-1].astype(np.float32) / 255
            out[m['name']] = (acc(A['POSITION'])[tri], acc(A['NORMAL'])[tri], acc(A['TEXCOORD_0'])[tri], im)
    return out
def points(part, n, rng):
    """n random points spread evenly over the surface: position, normal, colour"""
    P, N, U, im = part; ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); c = np.cumsum(ar, dtype=np.float64); t = np.searchsorted(c, np.sort(rng.random(n)) * c[-1]).clip(0, len(P) - 1)
    a, b = rng.random((2, n, 1), np.float32); f = a + b > 1; a, b = np.where(f, 1 - a, a), np.where(f, 1 - b, b); mix = lambda X: X[t, 0] * (1 - a - b) + X[t, 1] * a + X[t, 2] * b
    uv = mix(U) % 1.0; h, w = im.shape[:2]; return mix(P).astype(np.float32), nrm(mix(N)).astype(np.float32), im[(uv[:, 1] * h).astype(int) % h, (uv[:, 0] * w).astype(int) % w]
def shade(p, k=1.0, res=.11):
    """how much sky reaches each point through the crown (0..1), from a coarse density grid"""
    lo = p.min(0) - 3 * res; q = ((p - lo) / res).astype(int); dim = q.max(0) + 6; g = np.zeros(dim, np.float32); np.add.at(g, tuple(q.T), 1.0); occ = g[g > 0].mean(); g = np.minimum(g / occ, 2.0); t = np.zeros_like(g); wt = 0.0; ix = np.stack(np.meshgrid(*[np.arange(d) for d in dim], indexing='ij'), -1)
    for a, e, w in [(0, 90, 1.6)] + [(a, 48, 1.0) for a in range(0, 360, 60)] + [(a + 30, 14, .7) for a in range(0, 360, 60)]:
        d = np.array([math.cos(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e)), math.sin(math.radians(a)) * math.cos(math.radians(e))]); s = np.zeros_like(g)
        for i in range(1, 15): j = np.round(ix + d * i * 1.15).astype(int); ok = ((j >= 0) & (j < dim)).all(-1); jj = np.where(ok[..., None], j, 0); s += np.where(ok, g[tuple(np.moveaxis(jj, -1, 0))], 0)
        t += w * np.exp(-s * .16 * k); wt += w
    return cv2.GaussianBlur((t / wt).reshape(dim[0], -1), (0, 0), .6).reshape(dim)[tuple(q.T)]
def picture(p, col, u, v, w, box, size, ss=4, thick=1):
    """looks along -w onto the points. box = (u0, v0, u1, v1) in metres, size = (width, height) in pixels. returns rgba, v up = top row"""
    W, H = size[0] * ss, size[1] * ss; x = ((p @ u - box[0]) / (box[2] - box[0]) * W).astype(int); y = ((box[3] - p @ v) / (box[3] - box[1]) * H).astype(int); ok = (x >= 0) & (x < W) & (y >= 0) & (y < H); x, y, d, c = x[ok], y[ok], (p[ok] @ w), col[ok]
    o = np.argsort(d); im = np.zeros((H * W, 4), np.float32); i = (y * W + x)[o]; im[i, :3] = c[o]; im[i, 3] = 1; im = im.reshape(H, W, 4)
    if thick:  # close the pinholes between the points
        k = np.ones((3, 3), np.float32); s = cv2.filter2D(im, -1, k); hole = (im[..., 3] == 0) & (s[..., 3] >= 3); im[hole] = s[hole] / s[hole][:, 3:]
    a = cv2.resize(im, size, interpolation=cv2.INTER_AREA); a[..., :3] /= np.maximum(a[..., 3:], 1e-4); return a
def tidy(a):
    """drops loose bits that belong to a neighbour"""
    n, l, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > .12).astype(np.uint8), connectivity=8); big = st[1:, 4].max() if n > 1 else 1; a[(l > 0) & (st[l, 4] < big * .10)] = 0; return a
def snow(p, c, s, rng, res=.035, cover=.86, patch=3.2):
    """lays snow on whatever has free air above it: returns points and colours with the snow added"""
    lo = p.min(0) - 6 * res; q = ((p - lo) / res).astype(np.int32); dim = q.max(0) + 8; g = np.zeros(dim, bool); g[tuple(q.T)] = True; free = np.ones(dim, bool)
    for k in range(2, 6): free[:, :-k] &= ~g[:, k:]
    top = g & free; n = cv2.GaussianBlur(rng.random((dim[0], dim[2]), np.float32), (0, 0), patch); n = (n - n.mean()) / n.std(); t = np.argwhere(top); keep = n[t[:, 0], t[:, 2]] < 2.2 * (cover - .5); t = t[keep]; sm = np.zeros(dim, np.float32); sm[tuple(q.T)] = s
    m = max(6, int(3200000 / max(1, len(t)))); a = np.repeat(t, m, 0); f = rng.normal(0, .62, (len(a), 3)).astype(np.float32); f[:, 1] = np.abs(f[:, 1]) * 1.2 + .2; ps = lo + (a + f + [.5, 0, .5]) * res; k = .62 + .42 * sm[tuple(a.T)] + .10 * f[:, 1] + rng.normal(0, .025, len(a)); cs = np.clip(np.array([.86, .91, .98], np.float32) * k[:, None], 0, 1)
    d = np.clip(1 - .35 * (c.mean(1, keepdims=True) > 0), 0, 1); return np.concatenate([p, ps.astype(np.float32)]), np.concatenate([c * d, cs.astype(np.float32)])
TREES = {  # scan, variant, points, colour correction, half width of its picture as a share of the height, metres from the scan's axis to the trunk's
    'sapling': ('fir_sapling_medium', 'fir_sapling_medium_a_LOD0', 5e6, (.92, .98, .92), .30), 'fir': ('fir_tree_01', 'fir_tree_01_a_LOD0', 7e6, (.78, .84, .86), .18), 'pine': ('pine_tree_01', 'pine_tree_01_c_LOD0', 7e6, (1.12, 1.42, 1.18), .235),
    'leafy': ('tree_small_02', 'tree_small_02_LOD0', 6e6, (.98, .90, .84), .42), 'olive': ('island_tree_02', 'island_tree_02_LOD0', 5e6, (1.04, 1.02, 1.06), .62)}
def leaf_part(m): return 'twig' in m or 'leaves' in m
def tone(c, s, lift=(1, 1, 1)): return np.clip(c * np.asarray(lift, np.float32) * (.30 + 1.06 * s[:, None]), 0, 1)
def over(sheet, a, x, y): h, w = a.shape[:2]; sheet[y:y + h, x:x + w] = a
def crown(key, seed=1):
    """points of a whole tree: position, colour, shade, is it leaf"""
    scan, node, n, lift, hw = TREES[key]; rng = np.random.default_rng(seed); P, C, F = [], [], []
    for m, part in load(scan, node, ('dead',)).items(): lf = leaf_part(m); q = points(part, int(n if lf else n * .22), rng); P.append(q[0]); C.append(q[2] * (np.asarray(lift, np.float32) if lf else 1)); F.append(np.full(len(q[0]), lf))
    p, c, f = np.concatenate(P), np.concatenate(C), np.concatenate(F); return p, c, shade(p, 1.0, .11 if p[:, 1].max() < 9.5 else .19), f, rng
def side(p, c, hw, h, az, size, y0=0.0, cx=0.0):
    a = math.radians(az); u = np.array([math.cos(a), 0, math.sin(a)], np.float32); return picture(p, c, u, UP, np.array([-math.sin(a), 0, math.cos(a)], np.float32), (cx - hw, y0, cx + hw, h), size)
def limbs(seed=2, pick=(71, 73, 75, 68, 35, 12)):
    """the single branches of the young fir. returns their frames and six of them as pictures, green and with snow"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
    scan, node, n, lift, _ = TREES['sapling']; rng = np.random.default_rng(seed); L = load(scan, node, ('dead',)); wood = next(v for k, v in L.items() if not leaf_part(k)); twig = next(v for k, v in L.items() if leaf_part(k))
    P = wood[0]; _, i = np.unique(np.round(P.reshape(-1, 3) * 2000).astype(np.int64), axis=0, return_inverse=True); i = i.reshape(-1, 3); e = np.concatenate([i[:, [0, 1]], i[:, [1, 2]]]); m = i.max() + 1; _, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (m, m)), False); l = l[i[:, 0]]; tr = np.argmax(np.bincount(l))
    ax = P[l == tr].reshape(-1, 3); ys = np.linspace(0, ax[:, 1].max(), 9); ring = [ax[np.abs(ax[:, 1] - y) < .5] for y in ys]; cx = np.array([r[:, [0, 2]].mean(0) for r in ring]); rad = [float(np.linalg.norm(r[:, [0, 2]] - c, axis=1).mean()) for r, c in zip(ring, cx)]; at = lambda y: np.c_[np.interp(y, ys, cx[:, 0]), y, np.interp(y, ys, cx[:, 1])]
    ids = [j for j in np.unique(l) if j != tr]; q = P[l != tr].reshape(-1, 3); tl = np.repeat(l[l != tr], 3)[cKDTree(q).query(twig[0].mean(1), workers=4)[1]]; cut = lambda X, k: tuple(x[k] if x.shape[0] == len(k) else x for x in X); fr = []
    for j in ids:
        t = cut(twig, tl == j)
        if len(t[0]) < 40: continue
        a = points(t, 9000, rng); b = points(cut(wood, l == j), 3000, rng); p = np.concatenate([a[0], b[0]]); r = np.linalg.norm(p - at(p[:, 1]), axis=1); wr = np.linalg.norm(b[0] - at(b[0][:, 1]), axis=1); root = b[0][wr <= np.percentile(wr, 1.5)].mean(0); al = nrm(p[r >= np.percentile(r, 97)].mean(0) - root); d = p - root; res = d - (d @ al)[:, None] * al; ac = np.linalg.eigh(np.cov(res.T))[1][:, 2]; ac = nrm(ac - al * (ac @ al)); up = np.cross(al, ac)
        if up[1] < 0: ac, up = -ac, -up
        x, y = d @ al, d @ ac; fr.append(dict(j=j, root=root, al=al, ac=ac, up=up, x1=float(np.percentile(x, 99.8)), y0=float(np.percentile(y, .4)), y1=float(np.percentile(y, 99.6))))
    fr.sort(key=lambda b: -b['root'][1]); cells = []; G, S = np.zeros((R, R, 4), np.float32), np.zeros((R, R, 4), np.float32); w, h = 170, 256
    for n_, k in enumerate(pick):
        b = fr[k]; a = points(cut(twig, tl == b['j']), 1500000, rng); wd = points(cut(wood, l == b['j']), 300000, rng); p = np.concatenate([a[0], wd[0]]) - b['root']; c = np.concatenate([a[2] * np.asarray(lift, np.float32), wd[2]]); F = np.stack([b['ac'], b['up'], b['al']], 1); q = (p @ F).astype(np.float32); s = shade(q, .8, .05); pad = .02 * b['x1']; box = (b['y0'] - pad, -.01, b['y1'] + pad, b['x1'] + pad); X, Y = (n_ % 3) * w + 1, (n_ // 3) * h
        view = lambda q, c: picture(q, c, np.array([1, 0, 0], np.float32), np.array([0, 0, 1], np.float32), UP, box, (w - 2, h - 2)); over(G, tidy(view(q, tone(c, s))), X + 1, Y + 1); q2, c2 = snow(q, tone(c, s, (.8, .8, .85)), s, rng, .010, .60, 4.5); over(S, tidy(view(q2, c2)), X + 1, Y + 1); cells.append([(X + 1) / R, (Y + 1) / R, (X + w - 1) / R, (Y + h - 1) / R, *[round(float(v), 4) for v in box]])
    cards = []
    for b in fr:  # the picture whose proportions fit best, turned over at random
        ln, wd = b['x1'], b['y1'] - b['y0']; k = min(range(len(pick)), key=lambda k: abs(math.log(ln / (cells[k][7]))) + .7 * abs(math.log((wd / ln) / ((cells[k][6] - cells[k][4]) / cells[k][7]))) + .5 * rng.random()); cards.append(dict(p=np.round(b['root'], 3).tolist(), al=np.round(b['al'], 3).tolist(), ac=np.round(b['ac'], 3).tolist(), k=k, f=round(ln / cells[k][7], 3), m=int(rng.random() < .5)))
    return G, S, dict(h=round(float(ax[:, 1].max()) + .7, 2), cells=cells, cards=cards, trunk=[[round(float(c[0]), 3), round(float(y), 3), round(float(c[1]), 3), round(max(.012, r), 3)] for c, y, r in zip(cx, ys, rad)])
def silhouettes():
    from concurrent.futures import ProcessPoolExecutor
    G, S = np.zeros((R, R, 4), np.float32), np.zeros((R, R, 4), np.float32); info = []
    with ProcessPoolExecutor(2) as ex:
        for i, (g, s, h, hw) in enumerate(ex.map(conifer, ('sapling', 'fir', 'pine'))): over(G, g, i * 170 + 2, 1); over(S, s, i * 170 + 2, 1); info.append([(i * 170 + 2) / R, 1 / R, (i * 170 + 169) / R, 511 / R, round(hw, 3)])
    return G, S, info
def conifer(k):
    p, c, s, f, rng = crown(k); h = float(p[:, 1].max()); hw = TREES[k][4]; col = tone(c, s); a = side(p, col, hw * h, h, 20, (167, 510)); q, e = snow(p, tone(c, s, (.8, .8, .85)), s, rng, .035 if h < 10 else .06); return a, side(q, e, hw * h, h, 20, (167, 510)), h, hw
def clumps(key, K, seed=3):
    """a round crown: four clumps of leaves as pictures, two views of the whole tree, and where the clumps sit"""
    p, c, s, f, rng = crown(key); h = float(p[:, 1].max()); hw = TREES[key][4]; base = p[(~f) & (p[:, 1] < .3)][:, [0, 2]].mean(0); mid = p[f][:, [0, 2]].mean(0); col = tone(c, s); L = p[f][rng.integers(0, f.sum(), 60000)]
    _, lab, cen = cv2.kmeans(L.astype(np.float32), K, None, (3, 40, 1e-4), 4, cv2.KMEANS_PP_CENTERS); lab = lab.ravel(); rad = np.array([np.sqrt(((L[lab == k] - cen[k]) ** 2).sum(1).mean()) for k in range(K)]); n = np.bincount(lab, minlength=K); pick = np.argsort(-n)[:4]; sheet = np.zeros((R, R, 4), np.float32); cc = np.array([mid[0], cen[:, 1].mean() - .15 * h, mid[1]])
    vx = ((p - p.min(0)) / .05).astype(np.int64); hsh = ((vx[:, 0] * 73856093) ^ (vx[:, 1] * 19349663) ^ (vx[:, 2] * 83492791)) % 1009 / 1009.
    for i, k in enumerate(pick):
        d = np.linalg.norm(p - cen[k], axis=1) / rad[k]; keep = hsh < 1 - np.clip((d - .95) / .75, 0, 1); q = p[keep] - cen[k]; w = nrm((cen[k] - cc) * [1, .35, 1]); u = nrm(np.cross(UP, w)); v = np.cross(w, u); b = 1.62 * rad[k]; over(sheet, picture(q, col[keep], u.astype(np.float32), v.astype(np.float32), w.astype(np.float32), (-b, -b, b, b), (252, 252)), (i % 2) * 256 + 2, (i // 2) * 256 + 2)
    v = [side(p - [mid[0], 0, mid[1]], col, hw * h, h, a, (252, 252)) for a in (15, 105)]
    return sheet, v, dict(h=round(h, 2), hw=hw, base=np.round(base, 3).tolist(), mid=np.round(cc, 3).tolist(), clumps=[[*np.round(cen[k], 3).tolist(), round(float(rad[k]) * 1.62, 3)] for k in range(K)])
def trunk(key, tris):
    """the scanned trunk and main limbs as a prop of its own"""
    import simplify as SM; from paths import WORK
    scan, node, *_ = TREES[key]; d = need('model', scan); g = json.load(open(f'{d}/{scan}.gltf')); L = load(scan, node); m = next(k for k in L if not leaf_part(k) and 'branch' not in k); P, N, U, _ = L[m]; q = np.concatenate([P.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2)], 1); _, ix, inv = np.unique(np.round(q, 4), axis=0, return_index=True, return_inverse=True); v = q[ix].astype(np.float32); t = inv.reshape(-1, 3).astype(np.int32); at = np.ascontiguousarray(v[:, 3:8]); t, err = SM.simplify_attr(t, np.ascontiguousarray(v[:, :3]), at, np.r_[np.full(3, .02), np.full(2, .05)], .2, tris, SM.ABS | SM.PRUNE); t = SM.cache(t, len(v)); t, v = SM.compact(t, v)
    n = nrm(v[:, 3:6]); e1, e2 = v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]; det = e1[:, 6] * e2[:, 7] - e2[:, 6] * e1[:, 7]; tg = (e1[:, :3] * e2[:, 7:8] - e2[:, :3] * e1[:, 7:8]) * np.sign(det)[:, None]; T = np.zeros((len(v), 3)); [np.add.at(T, t[:, i], tg) for i in range(3)]; T = nrm(T - n * (T * n).sum(1, keepdims=True)); w = np.zeros(len(v)); [np.add.at(w, t[:, i], np.sign(det)) for i in range(3)]
    base = f'{d}/' + next(i['uri'] for i in g['images'] if re_diff(i['uri'], m, scan)); i = f'{scan}__trunk'; json.dump({k: base.replace('_diff_', f'_{s}_') for k, s in (('diff', 'diff'), ('nor', 'nor_gl'), ('arm', 'arm'))}, open(f'{WORK}/props/{i}.tex.json', 'w'))
    np.savez_compressed(f'{WORK}/props/{scan}#trunk.npz', p=np.array(dict(mats=[dict(id=i, v=v[:, :3], n=n.astype(np.float32), t=T.astype(np.float32), tw=np.where(w >= 0, 1., -1.), uv=v[:, 6:8], tri=t)], lo=v[:, :3].min(0).astype(float), hi=v[:, :3].max(0).astype(float), surf='wood'), dtype=object)); return len(t)
def re_diff(uri, m, scan):
    g = json.load(open(need('model', scan) + f'/{scan}.gltf')); k = next(x for x in g['materials'] if x['name'] == m); return uri == g['images'][g['textures'][k['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]['uri']
def tufts(kind, seed):
    """weeds and grass, planted from the single scanned plants and photographed from the side"""
    rng = np.random.default_rng(seed); src = {'grass_dry': 22, 'grass_green': 24, 'reeds': 30}[kind]; names = [f'grass_medium_01_{a}_{b}_LOD0' for a in (('tall', 'tall', 'mid') if kind == 'reeds' else ('tall', 'tall', 'mid', 'mid', 'large')) for b in 'abc']; X = {n: next(iter(load('grass_medium_01', n).values())) for n in names}; P, C = [], []
    for i in range(src):
        n = names[int(rng.integers(len(names)))]; k = (1.9 if 'tall' in n else 1.5 if 'mid' in n else 1.35) * rng.uniform(.75, 1.25) * (1.45 if kind == 'reeds' else 1); p, _, c = points(X[n], 220000, rng); ok = c.max(1) > .07; p, c = p[ok], c[ok]; a = rng.uniform(0, 6.283); r = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); x = np.clip(rng.normal(0, .085), -.20, .20); f = 1 - (abs(x) / .26) ** 2 * .6; P.append(p @ r.T.astype(np.float32) * [k, k * f, k] + [x, -.01, rng.normal(0, .07)]); C.append(c * rng.uniform(.8, 1.15))
    p, c = np.concatenate(P).astype(np.float32), np.concatenate(C).astype(np.float32); h = p[:, 1].max(); l = c.mean(1, keepdims=True); g = np.clip(p[:, 1:2] / h, 0, 1)
    if kind == 'grass_green': c = c * [1.10, 1.14, .90] * (.55 + .70 * g)
    else: c = (l * np.array([1.62, 1.34, .84] if kind == 'grass_dry' else [1.50, 1.30, .92]) * .86 + c * .14) * (.62 + .70 * g)
    a = side(p, np.clip(c, 0, 1).astype(np.float32), .31, h * 1.01, 0, (R, R)); y, x = np.mgrid[0:R, 0:R] / R; y = 1 - y; wave = .06 * np.sin(x * 61) + .05 * np.sin(x * 23 + 1); a[np.abs(x - .5) > .5 * (.26 + 3.0 * y + wave)] = 0; return a  # narrow foot, or the crossed cards draw a star on the ground
BUSH = [('searsia_lucida', 'searsia_lucida_a_LOD0', (.80, .80, .74)), ('searsia_burchellii', 'searsia_burchellii_large_LOD0', (.74, .76, .68)), ('shrub_02', 'shrub_02_a', (1.0, 1.0, .9)), ('wild_rooibos_bush', 'wild_rooibos_bush_b', (1.25, 1.35, 1.35))]
def bushes():
    o = np.zeros((R, R, 4), np.float32); info = []
    for i, (scan, node, lift) in enumerate(BUSH):
        rng = np.random.default_rng(i + 20); L = load(scan, node); area = {m: np.linalg.norm(np.cross(v[0][:, 1] - v[0][:, 0], v[0][:, 2] - v[0][:, 0]), axis=1).sum() for m, v in L.items()}; P, C = [], []
        for m, v in L.items(): q = points(v, int(4e6 * max(.08, area[m] / sum(area.values()))), rng); ok = q[2].max(1) > .06; P.append(q[0][ok]); C.append(q[2][ok] * np.asarray(lift, np.float32))
        p, c = np.concatenate(P), np.concatenate(C); lo, hi = p.min(0), p.max(0); s = shade(p, 1, max(.02, (hi[1] - lo[1]) / 45)); r = max(hi[1] - lo[1], hi[0] - lo[0]) / 2 * 1.02; over(o, side(p, tone(c, s), r, lo[1] + 2 * r, 0, (252, 252), lo[1], (lo[0] + hi[0]) / 2), (i % 2) * 256 + 2, (i // 2) * 256 + 2); info.append(round(float(2 * r), 3))
    return o, info
def sheets():
    """the finished layers in the order of decals.LEAF"""
    from paths import WORK
    g = lambda n: np.load(f'{WORK}/flora/{n}.npy').astype(np.float32); far = np.zeros((R, R, 4), np.float32); [over(far, g(f'{k}_far{i}'), i * 256 + 2, j * 256 + 2) for j, k in enumerate(('leafy', 'olive')) for i in (0, 1)]
    return {**{k: g(k) for k in ('grass_dry', 'grass_green', 'reeds', 'fir', 'fir_snow', 'firs', 'firs_snow', 'leafy', 'olive')}, 'leafies': far, 'bush': g('bush')}
def make():
    from paths import WORK; from concurrent.futures import ThreadPoolExecutor
    o = f'{WORK}/flora'; os.makedirs(o, exist_ok=True); D = {}; put = lambda n, a: np.save(f'{o}/{n}.npy', np.clip(a, 0, 1).astype(np.float16)); a = sys.argv[1:] or ['limbs', 'far', 'leafy', 'olive', 'grass', 'bush']; J = f'{HERE}/flora.json'
    if os.path.exists(J): D = json.load(open(J))
    if 'limbs' in a: g, s, D['fir'] = limbs(); put('fir', g); put('fir_snow', s)
    if 'far' in a: g, s, D['firs'] = silhouettes(); put('firs', g); put('firs_snow', s)
    for k, n, t in (('leafy', 22, 420), ('olive', 18, 520)):
        if k in a: g, v, D[k] = clumps(k, n); put(k, g); [put(f'{k}_far{i}', x) for i, x in enumerate(v)]; D[k]['tris'] = trunk(k, t)
    if 'grass' in a: [put(k, tufts(k, i + 5)) for i, k in enumerate(('grass_dry', 'grass_green', 'reeds'))]
    if 'bush' in a: g, D['bush'] = bushes(); put('bush', g)
    import fcntl
    with open(J, 'a+') as f:  # parts may run side by side
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); t = f.read(); E = json.loads(t) if t else {}; E.update({k: D[k] for k in D if (k == 'fir' and 'limbs' in a) or (k == 'firs' and 'far' in a) or k in a}); f.seek(0); f.truncate(); json.dump(E, f)
if __name__ == '__main__': t = time.time(); make(); print(sys.argv[1:], round(time.time() - t, 1), 's')
