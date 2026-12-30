"""Soldiers from the Microsoft Rocketbox avatars (MIT). Brings each one onto the skeleton of the game, packs its textures into one atlas and
paints the uniform of the operator. lining.py comes after it. usage: avatar.py <operator>... arms_<operator>... | all"""
import sys, os, json, math, glob
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mapkit import save_dict, WORK, source, HERE
SRC = source('rocketbox', 'Copy the folders named in OPS from Assets/Avatars/Professions of https://github.com/microsoft/Microsoft-Rocketbox (fbx and textures together) into .cache/src/rocketbox')
# the avatars an operator is put together from, with the pieces to leave out and those that go under the gear of the other. All men share one set of joints, so their gear fits each other
OPS = {'vanguard': [('Military_Male_03', ())], 'spectre': [('Military_Male_04', ())], 'crimson': [('Police_Male_02', ())], 'recon': [('Military_Male_01', ())], 'frost': [('Military_Female_01', ())],
       'warlord': [('Police_Male_04', {5, 6, 7, *range(10, 14), 15, 17, 18, *range(38, 102), 104, *range(107, 115), 116, 118, 120, 121, *range(123, 131), 133, 134, 136, *range(138, 141), *range(142, 163)}, {9}), ('Military_Male_04', {0, 2, 3, 4, 5, 6, 7, 8, 9, 11, 34, 41, 47, 49, 51, 52, 53, *range(55, 150)})]}
def load(name):
    """mesh, weights and joints in the space of the game: metres, y up, the soldier looks along -z, his left is -x"""
    c = f'{WORK}/chr/{name}.npz'
    if os.path.exists(c): return dict(np.load(c, allow_pickle=True))
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=f'{SRC}/{name}/{name}.fbx'); turn = lambda p: np.stack([-p[:, 0], p[:, 2], p[:, 1]], 1)
    o = next(o for o in bpy.data.objects if o.type == 'MESH'); a = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); me = o.data; me.calc_loop_triangles(); M = np.array(o.matrix_world); n = len(me.vertices)
    v = np.zeros(n * 3, 'f4'); me.vertices.foreach_get('co', v); v = turn(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); T = len(me.loop_triangles); g = lambda k, w, t: (lambda b: (me.loop_triangles.foreach_get(k, b), b)[1])(np.zeros(T * w, t)).reshape(T, w)
    lp = g('loops', 3, 'i4'); tri = g('vertices', 3, 'i4'); mat = g('material_index', 1, 'i4')[:, 0]; uv = np.zeros(len(me.loops) * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)[lp]; uv[..., 1] = 1 - uv[..., 1]
    nr = np.zeros(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); nr = turn(nr / np.linalg.norm(nr, axis=1, keepdims=True))[lp]
    G = [x.name for x in o.vertex_groups]; w = np.zeros((n, len(G)), 'f4')
    for x in me.vertices:
        for q in x.groups: w[x.index, q.group] = q.weight
    A = a.matrix_world; J = {b.name: turn(np.array([A @ b.head_local]))[0] for b in a.data.bones}; par = {b.name: b.parent.name if b.parent else '' for b in a.data.bones}
    d = dict(v=v, tri=tri, mat=mat, uv=uv, nr=nr, w=w, groups=np.array(G), mats=np.array([m.name for m in me.materials]), joints=np.array(list(J)), jpos=np.array(list(J.values()), 'f4'), jpar=np.array([par[k] for k in J])); os.makedirs(os.path.dirname(c), exist_ok=True); np.savez(c, **d); return d
def picture(name, mat, kind):
    """a texture of the avatar as BGR; kind: color normal specular"""
    from PIL import Image
    p = glob.glob(f'{SRC}/{name}/{mat}_{kind}*.tga'); return np.array(Image.open(p[0]))[..., [2, 1, 0]] if p else None
def dims(name, mat):
    from PIL import Image
    return Image.open(glob.glob(f'{SRC}/{name}/{mat}_color*.tga')[0]).size
def comps(pairs, n):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    p = np.asarray(pairs); return connected_components(coo_matrix((np.ones(len(p)), (p[:, 0], p[:, 1])), (n, n)), False)[1]
def charts(d):
    """piece of cloth each triangle belongs to in the texture; pieces that lie on top of each other count as one"""
    T = len(d['tri']); key = np.concatenate([np.repeat(d['mat'], 3)[:, None], np.round(d['uv'].reshape(-1, 2) * 8192)], 1); _, ix = np.unique(key, axis=0, return_inverse=True); ix = ix.ravel().reshape(-1, 3)
    c = comps(np.concatenate([ix[:, [0, 1]], ix[:, [1, 2]]]), ix.max() + 1)[ix[:, 0]]; _, c = np.unique(c, return_inverse=True); n = c.max() + 1; R = 1024; same = [(i, i) for i in range(n)]
    for m in range(len(d['mats'])):
        ids = np.unique(c[d['mat'] == m]); mk = {}
        for i in ids:
            q = np.round(d['uv'][c == i] * R * 16).astype(np.int32); a = np.zeros((R, R), np.uint8); [cv2.fillConvexPoly(a, t, 1, cv2.LINE_8, 4) for t in q]; mk[i] = np.packbits(a), int(a.sum())
        for x in range(len(ids)):
            for y in range(x):
                a, b = mk[ids[x]], mk[ids[y]]; s = int(np.unpackbits(a[0] & b[0]).sum())
                if s > .35 * min(a[1], b[1]) and s > 12: same.append((ids[x], ids[y]))
    c = comps(same, n)[c]; return np.unique(c, return_inverse=True)[1]
FINGER = {'0': 'thumb', '1': 'index', '2': 'middle', '3': 'ring', '4': 'pinky'}
def bone(n):
    """name of a Rocketbox joint in the skeleton of the game"""
    q = n.replace('Bip01 ', '').split(' '); side = {'L': '_l', 'R': '_r'}
    if q[0] in side and len(q) == 2:
        k = {'Clavicle': 'clavicle', 'UpperArm': 'upperarm', 'Forearm': 'lowerarm', 'Hand': 'hand', 'Thigh': 'thigh', 'Calf': 'calf', 'Foot': 'foot', 'Toe0': 'ball'}.get(q[1])
        if k: return k + side[q[0]]
        if q[1].startswith('Finger'): return f"{FINGER[q[1][6]]}_0{int(q[1][7:] or 0) + 1}{side[q[0]]}"
    return {'Bip01': 'pelvis', 'Pelvis': 'pelvis', 'Spine': 'spine_01', 'Spine1': 'spine_02', 'Spine2': 'spine_03', 'Neck': 'neck_01'}.get(q[0], 'head')
def frame(x, h): x = x / np.linalg.norm(x); h = h - x * x.dot(h); h /= np.linalg.norm(h); return np.stack([x, h, np.cross(x, h)], 1)
def repose(d):
    """moves the avatar into the rest pose the motion library was made for. Directions of the limbs come from there, their lengths from the avatar"""
    ref = json.load(open(f'{HERE}/skeleton.json')); R = {b['name']: np.array(b['head']) for b in ref}; S = {bone(n): p.astype('f8') for n, p in zip(d['joints'], d['jpos']) if bone(n) != 'head'}; S['head'] = d['jpos'][list(d['joints']).index('Bip01 Head')].astype('f8'); T = {k: R[k].copy() for k in ('pelvis', 'spine_01', 'spine_02', 'spine_03')}
    hip, neck = S['thigh_l'][1], S['neck_01'][1]; a = (R['neck_01'][1] - R['thigh_l'][1]) / (neck - hip); size = 1.0
    def torso(p): # shorter trunk, a slight lean
        y = np.where(p[:, 1] < neck, R['thigh_l'][1] + (p[:, 1] - hip) * a, R['neck_01'][1] + p[:, 1] - neck); return np.stack([p[:, 0], y, p[:, 2] + R['thigh_l'][2] + (R['neck_01'][2] - .012 - R['thigh_l'][2]) * np.clip((y - R['thigh_l'][1]) / (R['neck_01'][1] - R['thigh_l'][1]), 0, 1)], 1)
    one = lambda p: torso(p[None])[0]; M = {}
    for k in ('neck_01', 'head', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r'): T[k] = one(S[k])
    for s in '_l', '_r':
        n = lambda k: k + s; up, lo = (R[n('lowerarm')] - R[n('upperarm')]), (R[n('hand')] - R[n('lowerarm')]); su, sl = S[n('lowerarm')] - S[n('upperarm')], S[n('hand')] - S[n('lowerarm')]; ln = np.linalg.norm
        T[n('lowerarm')] = T[n('upperarm')] + up / ln(up) * ln(su); T[n('hand')] = T[n('lowerarm')] + lo / ln(lo) * ln(sl); fu = lambda x, u, l: frame(x, np.cross(u, l)); A = {}
        A['upperarm'] = fu(up, up, lo) @ fu(su, su, sl).T; A['lowerarm'] = fu(lo, up, lo) @ fu(sl, su, sl).T; hf = lambda J: frame(J[n('middle_01')] - J[n('hand')], J[n('index_01')] - J[n('pinky_01')]); A['hand'] = hf(R) @ hf(S).T
        for f in FINGER.values():
            for i in 1, 2, 3: T[n(f'{f}_0{i}')] = T[n('hand')] + A['hand'] @ (S[n(f'{f}_0{i}')] - S[n('hand')]); M[n(f'{f}_0{i}')] = (A['hand'], S[n('hand')], T[n('hand')])
        for k in ('upperarm', 'lowerarm', 'hand'): M[n(k)] = (A[k], S[n(k)], T[n(k)])
        # legs: joints stay on the lines of the motion library, the sole stays on the floor
        T[n('thigh')] = np.array([np.sign(R[n('thigh')][0]) * .098, *R[n('thigh')][1:]]); T[n('calf')] = T[n('thigh')] + R[n('calf')] - R[n('thigh')]; c = R[n('foot')] - R[n('calf')]; T[n('foot')] = T[n('calf')] + c * (S[n('foot')][1] - T[n('calf')][1]) / c[1]; X = np.array([1., 0, 0])
        for k, q in (('thigh', 'calf'), ('calf', 'foot')): x, y = S[n(q)] - S[n(k)], T[n(q)] - T[n(k)]; fx = frame(x, X); L = np.diag([ln(y) / ln(x), 1, 1]); M[n(k)] = (frame(y, X) @ L @ fx.T, S[n(k)], T[n(k)])
        x, y = S[n('ball')] - S[n('foot')], R[n('ball')] - R[n('foot')]; an = np.arctan2(y[0], y[2]) - np.arctan2(x[0], x[2]); F = np.array([[math.cos(an), 0, math.sin(an)], [0, 1, 0], [-math.sin(an), 0, math.cos(an)]]); M[n('foot')] = M[n('ball')] = (F, S[n('foot')], T[n('foot')]); T[n('ball')] = T[n('foot')] + F @ x
    names = [b['name'] for b in ref]; W = np.zeros((len(d['v']), len(names)))
    for i, g in enumerate(d['groups']): W[:, names.index(bone(g))] += d['w'][:, i]
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9); v = d['v'].astype('f8'); out = np.zeros_like(v); lin = np.zeros((len(v), 3, 3)); base = torso(v); e = 1e-4; jt = np.stack([(torso(v + np.eye(3)[i] * e) - base) / e for i in range(3)], 2)
    for i, k in enumerate(names):
        w = W[:, i]
        if not w.any(): continue
        if k in M: A, s, t = M[k]; out += w[:, None] * ((v - s) @ A.T + t); lin += w[:, None, None] * A
        else: out += w[:, None] * base; lin += w[:, None, None] * jt
    inv = np.linalg.inv(lin)[d['tri']]; nr = np.einsum('tcji,tcj->tci', inv, d['nr'].astype('f8')); nr /= np.linalg.norm(nr, axis=2, keepdims=True) + 1e-12
    B = [dict(name=b['name'], parent=b['parent'], head=[round(float(x), 6) for x in T[b['name']]]) for b in ref]
    # the forearm turns over its whole length and the shoulder does not turn with the upper arm: helper joints carry those parts (see arm_rig.gd)
    for s in '_l', '_r':
        sh, el, wr = T['upperarm' + s], T['lowerarm' + s], T['hand' + s]; al = lambda a, b: np.clip((out - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); add = lambda n, par, at: B.append(dict(name=n + s, parent=par + s, head=[round(float(x), 6) for x in at])); u, f = names.index('upperarm' + s), names.index('lowerarm' + s)
        t = np.clip((al(el, wr) - .06) / .86, 0, 1); a = np.clip(1 - 2 * t, 0, 1); c = np.clip(2 * t - 1, 0, 1); g = 1 - np.clip((al(sh, el) - .15) / .65, 0, 1); g = g * g * (3 - 2 * g); wf, wu = W[:, f].copy(), W[:, u].copy(); W[:, f] = wf * a; W[:, u] = wu * (1 - g); W = np.c_[W, wu * g, wf * (1 - a - c), wf * c]
        add('upperarm_free', 'upperarm', sh); add('lowerarm_twist_01', 'lowerarm', (el + wr) / 2); add('lowerarm_twist_02', 'lowerarm', wr)
    return out, nr, W, B
def v_at(K, p): return sum(len(x['v']) for x in K[:next(i for i, x in enumerate(K) if x is p)])
def gather(op):
    """the parts of an operator as one mesh in the rest pose of the game. its pictures are named avatar/material, its pieces are counted through"""
    K = []; v0 = t0 = c0 = m0 = 0; floor = None
    for av, drop, *_ in OPS[op]:
        d = load(av); c = charts(d); k = kinds(d, c, av); v, nr, W, B = repose(d); floor = v[:, 1].min() if floor is None else floor; v[:, 1] -= floor; s = ~np.isin(c, list(drop)); K.append(dict(av=av, d=d, c=c, k=k, c0=c0, v=v, W=W, tri=d['tri'][s] + v0, mat=d['mat'][s] + m0, uv=d['uv'][s], nr=nr[s], ci=c[s] + c0, mats=[f'{av}/{m}' for m in d['mats']])); v0 += len(v); c0 += c.max() + 1; m0 += len(d['mats'])
    for p, (_, _, *under) in zip(K, OPS[op]): # a shirt is pushed in until the vest of the other avatar covers it
        if not under: continue
        from propbake import cast
        q = np.isin(p['ci'] - p['c0'], list(under[0])); off = v_at(K, p); t = p['tri'][q] - off; u = np.unique(t); n = np.zeros_like(p['v']); np.add.at(n, t.ravel(), p['nr'][q].reshape(-1, 3)); n = n[u] / (np.linalg.norm(n[u], axis=1, keepdims=True) + 1e-9); o = next(x for x in K if x is not p); h = cast(o['v'], o['tri'] - v_at(K, o), p['v'][u] - n * .07, n, .15)[0]; dl = np.zeros(len(p['v'])); dl[u] = np.where(h['tri'] >= 0, np.minimum(0, h['t'] - .07 - .012 - .014 * np.clip((.15 - np.abs(p['v'][u][:, 0])) / .05, 0, 1)), 0); e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
        for _ in range(3): a = np.bincount(e[:, 0], dl[e[:, 1]], len(dl)) / np.maximum(1, np.bincount(e[:, 0], minlength=len(dl))); dl = np.minimum(dl, a * .8)
        p['v'][u] += n * dl[u, None]; nk = next(b['head'] for b in B if b['name'] == 'neck_01'); m = p['v'][t].mean(1); bad = np.zeros(len(q), bool); bad[np.flatnonzero(q)[(dl[t].min(1) < -.030) & (np.hypot(m[:, 0] - nk[0], m[:, 2] - nk[2]) < .11) & (m[:, 1] > nk[1] - .10)]] = True # its own collar only crumples inside the other one
        for x in ('tri', 'mat', 'uv', 'nr', 'ci'): p[x] = p[x][~bad]
        print(op, 'collar faces left out', int(bad.sum()), '| shirt pushed in at', int((dl[u] < -.001).sum()), 'of', len(u), 'points, up to', round(-dl[u].min() * 1000), 'mm', flush=True)
    cat = lambda n: np.concatenate([p[n] for p in K]); return dict(v=cat('v'), W=cat('W'), tri=cat('tri'), mat=cat('mat'), uv=cat('uv'), nr=cat('nr'), c=cat('ci'), k=cat('k'), mats=sum((p['mats'] for p in K), []), parts=K, bones=B)
# materials of the shader: 0 cloth 1 vest 2 pouch 3 strap 6 boot 7 glove 8 skin 9 lens 10 metal 12 plastic 15 hair
def kinds(d, c, av):
    """material of every piece, from the texture it sits in, its colour and the limb it belongs to"""
    n = c.max() + 1; k = np.zeros(n, int); V = d['v'][d['tri']]; A = np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), axis=1) / 2; G = np.array([bone(g) for g in d['groups']]); W = d['w'][d['tri']].sum(1); im = {}
    for i in range(n):
        s = c == i; m = str(d['mats'][d['mat'][s][0]]); q = d['uv'][s]
        if m not in im: im[m] = cv2.resize(picture(av, m, 'color')[..., :3], (512, 512), interpolation=cv2.INTER_AREA)
        mk = np.zeros((512, 512), np.uint8); [cv2.fillConvexPoly(mk, np.round(t * 512 * 16).astype(np.int32), 1, cv2.LINE_8, 4) for t in q]; b, g, r = [x / 255 for x in cv2.mean(im[m], mk)[:3]]; hi, lo = max(r, g, b), min(r, g, b); sat = (hi - lo) / (hi + 1e-6); w = np.bincount(np.arange(len(G)), W[s].sum(0)); on = G[w.argmax()]; skin = sat > .38 and r > g > b and hi > .3
        if 'head' in m: k[i] = 8 if A[s].sum() > .02 or skin else 12
        elif 'helmet' in m: k[i] = 4 if A[s].sum() > .06 else 3
        elif 'equipment' in m or 'opacity' in m: k[i] = 12 if hi < .3 else 2
        elif 'pistol' in m or 'knife' in m: k[i] = 10
        elif skin: k[i] = 8
        elif 'foot' in on or 'ball' in on or (sat > .14 and 'calf' in on and r > g > b): k[i] = 6
        elif 'hand' in on or on[:3] in ('thu', 'ind', 'mid', 'rin', 'pin'): k[i] = 7
        else: k[i] = 0
    return k
DENSE = {8: 1.0, 7: 1.15, 4: 1.2, 9: 1.3}
def pack(g, keep, open_, size, dense=DENSE, grid=512, gap=1):
    """places every piece in the atlas. returns for each its scale, quarter turns and offset in atlas pixels"""
    from scipy.fft import rfft2, irfft2
    c, k = g['c'], g['k']; n = c.max() + 1; P = g['v'][g['tri']]; A = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; dim = {m: dims(*m.split('/')) for m in g['mats']}; F = []
    for i in range(n):
        s = (c == i) & keep
        if not s.any(): continue
        m = g['mats'][g['mat'][s][0]]; q = g['uv'][s] * np.array(dim[m]); a, b = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; e = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2; dens = math.sqrt(e / max(A[s].sum(), 1e-9)); up = (P[s].mean(1)[:, 1] * A[s]).sum() / A[s].sum(); w = dense.get(k[i], 1.0)
        if 'head' in m: w = 1.75 if A[s].sum() > .02 else 1.5
        if k[i] == 6 and up < .012: w = .5
        o = (open_[s] * A[s]).sum() / A[s].sum(); w *= np.clip(.25 + o * 2.2, .3, 1) # what is hardly seen gets less room
        F.append(dict(i=i, m=m, q=q, lo=q.reshape(-1, 2).min(0), hi=q.reshape(-1, 2).max(0), f=w / dens, src=dens, e=e))
    S = math.sqrt(.80 * size * size / sum(x['e'] * x['f'] ** 2 for x in F)); cell = size / grid
    while True:
        occ = np.zeros((grid, grid), np.float32); ok = True
        for x in F: x['s'] = min(S * x['f'], 1.0)
        for x in sorted(F, key=lambda x: -(x['hi'] - x['lo']).max() * x['s']):
            q = (x['q'] - x['lo']) * x['s'] / cell; w, h = np.ceil((x['hi'] - x['lo']) * x['s'] / cell).astype(int) + 1 + 2 * gap; best = None; mk = np.zeros((h, w), np.uint8); [cv2.fillConvexPoly(mk, np.round((t + gap) * 16).astype(np.int32), 1, cv2.LINE_8, 4) for t in q]; mk = cv2.dilate(mk, np.ones((3, 3), np.uint8), iterations=gap); fo = rfft2(occ, workers=4)
            for r in range(4):
                a = np.rot90(mk, -r); hh, ww = a.shape # np.rot90 with -1 turns clockwise
                if hh > grid or ww > grid: continue
                co = irfft2(fo * np.conj(rfft2(a.astype(np.float32), (grid, grid), workers=4)), (grid, grid), workers=4)[:grid - hh + 1, :grid - ww + 1] < .5
                if not co.any(): continue
                ys, xs = np.nonzero(co); cost = ys + hh * .5 + xs * .02; j = cost.argmin()
                if best is None or cost[j] < best[0]: best = (cost[j], r, ys[j], xs[j], a)
            if best is None: ok = False; break
            _, r, y, xx, a = best; occ[y:y + a.shape[0], xx:xx + a.shape[1]] += a; x.update(r=r, at=(xx, y), box=(w, h))
        if ok: break
        S *= .97
    for x in F: # p in source pixels -> atlas pixels: M @ (p, 1)
        w, h = np.array(x['box']) * cell; s = x['s']; o = -x['lo'] * s + gap * cell; t = np.array(x['at']) * cell
        R, t2 = {0: ([[1, 0], [0, 1]], (0, 0)), 1: ([[0, -1], [1, 0]], (h, 0)), 2: ([[-1, 0], [0, -1]], (w, h)), 3: ([[0, 1], [-1, 0]], (0, w))}[x['r']]; R = np.array(R, float); x['R'] = R; x['M'] = np.c_[R * s, R @ o + np.array(t2) + t]
    print(f'  atlas {size}: {len(F)} pieces, {(occ > 0).mean() * 100:.0f}% used, {S:.0f} px/m on cloth', flush=True); return F
def raster(uv, size, *att):
    """interpolates per corner attributes over the atlas; uv in pixels. returns the covering triangle and the values"""
    T = np.full((size, size), -1, np.int32); out = [np.zeros((size, size, a.shape[2]), np.float32) for a in att]
    for i, q in enumerate(uv):
        lo = np.maximum(np.floor(q.min(0) - .5).astype(int), 0); hi = np.minimum(np.ceil(q.max(0) + .5).astype(int), size - 1); e1, e2 = q[1] - q[0], q[2] - q[0]; D = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(D) < 1e-9 or (hi < lo).any(): continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1) + .5 - q[0, 0], np.arange(lo[1], hi[1] + 1) + .5 - q[0, 1]); a = (X * e2[1] - Y * e2[0]) / D; b = (e1[0] * Y - e1[1] * X) / D; g = 1 - a - b; m = (a >= -1e-4) & (b >= -1e-4) & (g >= -1e-4)
        if not m.any(): continue
        ys, xs = np.nonzero(m); ys += lo[1]; xs += lo[0]; T[ys, xs] = i; wt = np.stack([g[m], a[m], b[m]], 1)
        for o, at in zip(out, att): o[ys, xs] = wt @ at[i]
    return T, out
DUST = {'vanguard': (.17, .26, .36), 'frost': (.46, .44, .42)}
def atlas(op, g, F, keep, size, paint=None):
    """copies the pictures into the atlas and measures how open every texel is to the sky"""
    from scipy.ndimage import distance_transform_edt as edt
    from propbake import cast
    c, v, nr = g['c'], g['v'], g['nr']; tri = np.nonzero(keep)[0]; dim = {m: dims(*m.split('/')) for m in g['mats']}; Q = np.zeros((len(tri), 3, 2))
    for x in F: s = c[tri] == x['i']; Q[s] = (g['uv'][tri[s]] * np.array(dim[x['m']])) @ x['M'][:, :2].T + x['M'][:, 2]
    T, (pos, nor) = raster(Q, size, v[g['tri']][tri], nr[tri]); own = np.where(T >= 0, c[tri][T], -1); far, ix = edt(own < 0, return_indices=True); lab = own[ix[0], ix[1]]; col = np.zeros((size, size, 3), np.float32); spc = np.zeros((size, size), np.float32); nxy = np.zeros((size, size, 2), np.float32); im = {}
    for x in F:
        if x['m'] not in im:
            av, mt = x['m'].split('/'); p = next(p for p in g['parts'] if p['av'] == av); z = [picture(av, mt, q)[..., :3].copy() for q in ('color', 'normal', 'specular')]; im[x['m']] = paint(op, av, mt, z, p['d'], p['c'], p['k']) if paint else z
        m = (lab == x['i']) & (far < 14); ys, xs = np.nonzero(m)
        if not len(ys): continue
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; ss = max(1, min(4, math.ceil(1 / x['s'] * 1.01))); M = np.r_[x['M'], [[0, 0, 1]]]; M = np.array([[ss, 0, -x0 * ss], [0, ss, -y0 * ss], [0, 0, 1.]]) @ M; I = np.linalg.inv(M); I = I @ np.array([[1, 0, .5], [0, 1, .5], [0, 0, 1.]]); I[:2, 2] -= .5 # pixel centres
        get = lambda a: cv2.resize(cv2.warpAffine(a, I[:2], ((x1 - x0) * ss, (y1 - y0) * ss), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(np.float32), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
        sub = m[y0:y1, x0:x1]; q = np.nonzero(sub); lin = lambda a: (a.astype(np.float32) / 255) ** 2.2; a = get(lin(im[x['m']][0])); col[y0:y1, x0:x1][q] = a[q]; spc[y0:y1, x0:x1][q] = get(im[x['m']][2].astype(np.float32).max(2) / 255)[q]
        n = get(im[x['m']][1].astype(np.float32) / 127.5 - 1); nx, ny = n[..., 2], n[..., 1]; R = x['R']; dx, dy = nx, -ny; ex = R[0, 0] * dx + R[0, 1] * dy; ey = R[1, 0] * dx + R[1, 1] * dy; nxy[y0:y1, x0:x1][q] = np.stack([ex, -ey], -1)[q]
    q = T >= 0; nn = nor[q] / (np.linalg.norm(nor[q], axis=1, keepdims=True) + 1e-9); V, I3 = v, g['tri'][tri]; ao = np.ones((size, size), np.float32); ao[q] = cast(V, I3, ap=pos[q] + nn * .0015, an=nn, dist=.16, rays=48)[1]; ao[~q] = 0
    limb = g['W'][:, [i for i, b in enumerate(g['bones']) if b['name'].startswith(ARM)]].sum(1)[I3].mean(1) > .5; at = limb[T[q]]
    if not limb.all(): # arms move: what they hide at rest, and what hides them, is mostly open in the game
        w = ao[q]
        for s in (True, False): w[at == s] = np.maximum(w[at == s], .8 * cast(V, I3[limb == s], ap=(pos[q] + nn * .0015)[at == s], an=nn[at == s], dist=.16, rays=48)[1])
        ao[q] = w
    ao = ao[ix[0], ix[1]] ** .7; ao = cv2.GaussianBlur(ao, (0, 0), size / 2048 * 1.2)
    fill = lambda a: np.where((far < 14)[..., None] if a.ndim == 3 else far < 14, a, a[ix[0], ix[1]]); col, spc, nxy = fill(col), fill(spc), fill(nxy)
    P3 = pos[ix[0], ix[1]]; y = P3[..., 1]; nz = np.sin(P3[..., 0] * 41 + y * 23) + np.sin(P3[..., 2] * 37 - y * 31 + 1.3) + .7 * np.sin(P3[..., 0] * 97 + P3[..., 2] * 71 + y * 13); du = np.clip((.30 - y) / .30, 0, 1) ** 1.6 * np.clip(.24 + .11 * nz, .03, .55); du = np.where(own[ix[0], ix[1]] >= 0, du, 0)[..., None]; col = col * (1 - du) + np.array(DUST.get(op, (.075, .10, .125)), np.float32) * du # boots and shins are dusty
    return Q / size, tri, col, spc, nxy, ao
def export(op, size=2048):
    from propbake import cast
    g = gather(op); tri, v, c = g['tri'], g['v'], g['c']; keep = np.ones(len(tri), bool); T = v[tri]; e = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n = g['nr'].mean(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    hard = np.array([any(x in m for x in ('head', 'helmet')) for m in g['mats']])[g['mat']]; seen = cast(v, tri, dirs=256)[2] > 0; keep[hard & ~seen] = False
    print(op, 'hidden triangles dropped', (~keep).sum(), flush=True); finish(op, op, g, keep, cast(v, tri[keep], ap=T.mean(1) + n * .002, an=n, dist=.16, rays=32)[1], size)
ARM = ('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')
def arms(op, size=1024):
    """sleeves and hands of the operator for the first person view, from the middle of the upper arm on, with four triangles for every one of the soldier"""
    from propbake import cast
    g = gather(op); names = [b['name'] for b in g['bones']]; at = {b['name']: np.array(b['head']) for b in g['bones']}; v, tri = g['v'], g['tri']; on = np.array([n.startswith(ARM) for n in names]); m = v[tri].mean(1); s = g['W'][:, on].sum(1)[tri].mean(1) > .5
    for x in '_l', '_r': a, b = at['upperarm' + x], at['lowerarm' + x]; s &= (np.sign(m[:, 0]) != np.sign(a[0])) | ((m - a) @ (b - a) / ((b - a) @ (b - a)) > .34)
    for n in ('tri', 'mat', 'uv', 'nr', 'c'): g[n] = g[n][s]
    g = round_off(g); v, tri = g['v'], g['tri']; T = v[tri]; n = g['nr'].mean(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; keep = np.ones(len(tri), bool); live = [i for i, n in enumerate(names) if n.startswith(ARM + ('clavicle', 'pelvis', 'spine'))]
    finish(op, 'arms_' + op, g, keep, cast(v, tri, ap=T.mean(1) + n * .002, an=n, dist=.10, rays=32)[1], size, {7: 1.5, 8: 1.35}, live)
def round_off(g):
    """splits every triangle in four and bends the new edges along the normals"""
    t, v, nr = g['tri'], g['v'], g['nr']; pid = np.unique(np.round(v * 2e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); A = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1); n = np.zeros((pid.max() + 1, 3)); [np.add.at(n, pid[t[:, i]], nr[:, i] * A[:, None]) for i in range(3)]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    e = np.stack([t, np.roll(t, -1, 1)], 2).reshape(-1, 2); e.sort(1); e, ix = np.unique(e, axis=0, return_inverse=True); ix = ix.ravel().reshape(-1, 3) + len(v); p, q, a, b = v[e[:, 0]], v[e[:, 1]], n[pid[e[:, 0]]], n[pid[e[:, 1]]]; f = np.clip(((a * b).sum(1) - .1) / .5, 0, 1)[:, None] / 8
    mid = (p + q) / 2 - f * (((q - p) * a).sum(1, keepdims=True) * a + ((p - q) * b).sum(1, keepdims=True) * b); x, y, z = ix[:, 0], ix[:, 1], ix[:, 2]; T = np.stack([np.stack(r, 1) for r in ((t[:, 0], x, z), (x, t[:, 1], y), (z, y, t[:, 2]), (x, y, z))], 1).reshape(-1, 3)
    def split(a, unit=False): m = (a + np.roll(a, -1, 1)) / 2; m = m / (np.linalg.norm(m, axis=2, keepdims=True) + 1e-12) if unit else m; return np.stack([np.stack(r, 1) for r in ((a[:, 0], m[:, 0], m[:, 2]), (m[:, 0], a[:, 1], m[:, 1]), (m[:, 2], m[:, 1], a[:, 2]), (m[:, 0], m[:, 1], m[:, 2]))], 1).reshape(-1, 3, a.shape[2])
    return dict(g, v=np.concatenate([v, mid]), W=np.concatenate([g['W'], (g['W'][e[:, 0]] + g['W'][e[:, 1]]) / 2]), tri=T, uv=split(g['uv']), nr=split(nr, True), mat=np.repeat(g['mat'], 4), c=np.repeat(g['c'], 4))
def finish(op, name, g, keep, open_, size, dense=DENSE, live=None):
    """textures and mesh of an operator, or of a part, for build_actors.gd"""
    from uniform import paint
    tri, v, W, B, k, c = g['tri'], g['v'], g['W'], g['bones'], g['k'], g['c']
    if live is not None: W = W[:, live]; B = [B[i] for i in live]
    F = pack(g, keep, open_, size, dense); uv, ti, col, spc, nxy, ao = atlas(op, g, F, keep, size, paint); nr = g['nr']; out = f'{WORK}/chr/{name}'
    cv2.imwrite(out + '_c.png', (np.clip(col, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)); cv2.imwrite(out + '.png', (np.clip(np.dstack([nxy[..., 0] * .5 + .5, ao, spc, nxy[..., 1] * .5 + .5]), 0, 1) * 255 + .5).astype(np.uint8)) # file order BGRA: gloss, openness, normal x, normal y
    t = tri[ti]; P = v[t]; e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; u1, u2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; r = u1[:, 0] * u2[:, 1] - u1[:, 1] * u2[:, 0]; sg = np.where(r < 0, -1.0, 1.0); ta = (e1 * u2[:, 1:] - e2 * u1[:, 1:]) * sg[:, None]; bt = -(e2 * u1[:, :1] - e1 * u2[:, :1]) * sg[:, None] # up in the picture
    nrm = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12); hand = np.sign(np.einsum('ij,ij->i', np.cross(np.cross(e1, e2) * 1.0, ta), bt)); fn = np.cross(e1, e2); flip = np.sign(np.einsum('ij,ij->i', fn, nr[ti].mean(1))); hand *= flip
    ax = np.where(np.abs(fn[:, 0]) > np.abs(fn[:, 2]), 0, 2); uv2 = np.where((ax == 0)[:, None, None], P[..., [2, 1]] + [.37, 0], P[..., [0, 1]]); N = nr[ti]; C = lambda a: a.reshape(-1, a.shape[-1]); mt = np.repeat(k[c[ti]], 3); vi = t.ravel()
    key = np.concatenate([np.round(v[vi], 5), np.round(C(N), 2), np.round(C(uv), 5), np.round(C(uv2), 4), np.repeat(hand, 3)[:, None], mt[:, None]], 1); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); tr = inv.reshape(-1, 3); tn = np.zeros((len(ix), 3)); np.add.at(tn, inv, np.repeat(ta, 3, 0)); n = nrm(C(N)[ix]); tn = nrm(tn - n * (tn * n).sum(1, keepdims=True))
    tr = np.where((flip > 0)[:, None], tr[:, [0, 2, 1]], tr); good = (tr[:, 0] != tr[:, 1]) & (tr[:, 1] != tr[:, 2]) & (tr[:, 0] != tr[:, 2]); tr = tr[good]; w = W[vi[ix]]; top = np.argsort(-w, 1)[:, :4]; wt = np.take_along_axis(w, top, 1); wt /= wt.sum(1, keepdims=True); f4 = lambda a: a.astype(np.float32)
    save_dict(out + '.bin', dict(v=f4(v[vi[ix]]), n=f4(n), t=f4(np.c_[tn, np.repeat(hand, 3)[ix]]), uv=f4(C(uv)[ix]), uv2=f4(C(uv2)[ix]), m=mt[ix].astype(np.int32), i=tr.astype(np.int32), j=top.astype(np.int32), w=f4(wt)))
    json.dump(dict(bones=B, tris=len(tr), verts=len(ix), textured=True), open(out + '.json', 'w')); print(name, 'tris', len(tr), 'verts', len(ix), 'height', round(float(v[:, 1].max()), 3), flush=True)
if __name__ == '__main__':
    for n in ([x + y for y in OPS for x in ('', 'arms_')] if sys.argv[1:] == ['all'] else sys.argv[1:]): arms(n[5:]) if n.startswith('arms_') else export(n)
