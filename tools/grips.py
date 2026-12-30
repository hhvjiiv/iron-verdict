"""Lays the hands of the soldiers around every weapon. The weapon becomes a distance field; of all places of the wrist near the usual one and all bends of the
fingers the ones win that leave the least air between glove and weapon without going in. Input: game/tools/dump_guns.gd out=$WORK/grip and the arms of avatar.py.
Output: game/weapons/grips.gd, read by actors/arm_rig.gd. usage: grips.py [weapon...]"""
import json, os, sys, itertools
import numpy as np
from scipy import ndimage
from mapkit import WORK, load_dict
G = WORK + '/grip/'; GUNS = json.load(open(G + 'guns.json')); FING = ('index', 'middle', 'ring', 'pinky'); IDS = 'raven volk talon kestrel viper wasp hornet longbow huntsman sentinel strelok breacher hammer rampart bulwark warden stinger judge'.split()
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
def frame(x, h): x = unit(x); h = np.asarray(h, float); h = unit(h - x * (x @ h)); return np.stack([x, h, np.cross(x, h)], 1)
def rot(ax, deg):
    """matrices for an axis and many angles"""
    a = np.radians(np.asarray(deg, float))[..., None, None]; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)
def arc(a, b): c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-9 else rot(c / s, np.degrees(np.arctan2(s, a @ b)))
class Hand:
    """one hand relative to its wrist: the glove itself, and samples of its skin on every finger in many bends"""
    def __init__(s, side, op='vanguard'):
        J = json.load(open(f'{WORK}/chr/arms_{op}.json'))['bones']; P = {b['name']: np.array(b['head']) for b in J}; nm = [b['name'] for b in J]; D = load_dict(f'{WORK}/chr/arms_{op}.bin'); o = P['hand_' + side]; at = lambda n: P[f'{n}_{side}'] - o
        s.mid = at('middle_01'); s.f = unit(s.mid); l = at('index_01') - at('pinky_01'); s.l = unit(l - s.f * (l @ s.f)); s.n = np.cross(s.f, s.l) * (-1 if side == 'r' else 1); s.inv = frame(s.f, s.l).T; s.base = np.stack([s.f, s.l, s.n]); s.palm = np.linalg.norm(s.mid) * .86; s.j = {}
        name = np.array(nm)[D['j']]; v = D['v'] - o; mine = np.char.endswith(name[np.arange(len(v)), D['w'].argmax(1)], '_' + side) & ((v @ s.f) > -.05); t = D['i'].reshape(-1, 3); t = t[mine[t].all(1)]; u, k = np.unique(t, return_inverse=True); s.t = k.reshape(-1, 3); s.v = v[u].astype(float); nr = D['n'][u]; name, w = name[u], D['w'][u].astype(float)
        s.w = {q: np.stack([(w * (name == f'{q}_0{k}_{side}')).sum(1) for k in (1, 2, 3)], 1) for q in ('thumb',) + FING}; s.touch, s.grid, s.few = {}, {}, {}
        for q in ('thumb',) + FING:
            p = [at(f'{q}_0{k}') for k in (1, 2, 3)]; d = [unit(p[1] - p[0]), unit(p[2] - p[1])]; d.append(d[1]); to = s.n if q != 'thumb' else unit(s.n * .85 - s.l * .55); s.j[q] = dict(p=p, d=d, ax=[unit(np.cross(x, to)) for x in d]); top = s.w[q].argmax(1); own = s.w[q].sum(1) > .5; inner = np.stack([np.cross(a, x) for a, x in zip(s.j[q]['ax'], d)])[top]; face = (nr * inner).sum(1); tch = []
            for k in range(1 if q == 'thumb' else 0, 3): tch += s.spread(np.flatnonzero(own & (top == k) & (face > .72)), 5)
            s.touch[q] = np.array(tch), np.array(s.spread(np.flatnonzero(own & (face < .5)), 10))
        own = (np.stack([x.sum(1) for x in s.w.values()]).sum(0) < .6) & (s.v @ s.f > .015); s.skin = s.v[own & (nr @ s.n > .45)][::3]; s.rest = s.v[s.spread(np.flatnonzero(own & (nr @ s.n > -.3)), 60)]
        b = np.array([(x, y, z * y) for x in range(-12, 88, 4) for y in range(4, 104, 5) for z in (.3, .5, .7)]); lo = np.flatnonzero((b[:, 0] % 12 == 0) & (b[:, 1] % 10 == 9) & (np.arange(len(b)) % 3 == 1))
        for q in FING: s.grid[q] = (b,) + s.reach(q, s.turn(q, b)); s.few[q] = tuple(x[lo] for x in s.grid[q])
        J = s.j['thumb']; x, y, z = J['d'][0], J['ax'][0], np.cross(J['ax'][0], J['d'][0]); first = [unit(x * np.cos(a) + (y * np.cos(c) + z * np.sin(c)) * np.sin(a)) for a in np.radians((0, 12, 24, 36, 48, 58, 68)) for c in np.arange(0, 6.28, .524 if a else 9)]; first = [a for a in first if a @ x > .65 or a @ s.n > .72] # far out only toward the palm
        t = np.array([(i, u, w) for i in range(len(first)) for u in range(-10, 56, 8) for w in range(-10, 71, 10)]); R1 = np.array([arc(x, a) for a in first])[t[:, 0]]; R2 = R1 @ rot(J['ax'][1], t[:, 1]); R3 = R2 @ rot(J['ax'][2], t[:, 2]); far = np.degrees(np.arccos(np.clip(np.array(first)[t[:, 0]] @ x, -1, 1))) ** 2 + t[:, 1] ** 2 * .5 + t[:, 2] ** 2 * .3
        s.grid['thumb'] = (np.concatenate([R1 @ x, R2 @ J['d'][1], R3 @ J['d'][2]], 1),) + s.reach('thumb', (R1, R2, R3)) + (far,); lo = np.flatnonzero((t[:, 1] % 16 == 6) & (t[:, 2] % 20 == 10)); s.few['thumb'] = tuple(x[lo] for x in s.grid['thumb'])
    def spread(s, i, n):
        """n of the points i, far from each other"""
        if len(i) <= n: return list(i)
        o = [int(i[(s.v[i] @ s.f).argmax()])]
        while len(o) < n: o.append(int(i[np.min([((s.v[i] - s.v[k]) ** 2).sum(1) for k in o], 0).argmax()]))
        return o
    def turn(s, q, b): J = s.j[q]; b = np.asarray(b, float).reshape(-1, 3); R1 = rot(J['ax'][0], b[:, 0]); R2 = R1 @ rot(J['ax'][1], b[:, 1]); return R1, R2, R2 @ rot(J['ax'][2], b[:, 2])
    def bend(s, q, R, i):
        """the points i of the glove when the finger is turned by R"""
        p = s.j[q]['p']; o = np.broadcast_to(p[0], (len(R[0]), 3)); v, w = s.v[i], s.w[q][i]; out = (1 - w.sum(1))[None, :, None] * v
        for k in range(3): out = out + w[None, :, k, None] * ((v - p[k]) @ R[k].transpose(0, 2, 1) + o[:, None]); o = o + R[k] @ (p[k + 1] - p[k]) if k < 2 else o
        return out
    def reach(s, q, R): a, b = s.touch[q]; return s.bend(q, R, a).astype(np.float32), s.bend(q, R, b).astype(np.float32)
    def pose(s, c):
        """the whole glove in the pose of ArmRig.fingers"""
        v = s.v.copy(); J = s.j['thumb']; g, R = np.eye(3), []
        for k in range(3): d = s.base.T @ np.array(c[k * 3:k * 3 + 3]); g = g @ arc(J['d'][k], g.T @ unit(d)); R.append(g[None])
        for i, q in enumerate(('thumb',) + FING): m = np.flatnonzero(s.w[q].sum(1) > 0); v[m] = s.bend(q, R if i == 0 else s.turn(q, c[6 + i * 3:9 + i * 3]), m)[0]
        return v
class Field:
    """signed distance to a weapon around a point, 1.5 mm cells"""
    def __init__(s, T, at, size=.13, h=.0015):
        s.o = np.asarray(at, float) - size; s.h = h; n = int(2 * size / h); near = (T.min(1) < s.o + 2 * size).all(1) & (T.max(1) > s.o).all(1); T = T[near]; a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; g = np.random.default_rng(1); k = np.maximum(3, (a / (h * .45) ** 2).astype(int)); i = np.repeat(np.arange(len(T)), k); u, v = g.random((2, len(i))); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; t = T[i]
        p = np.concatenate([T.reshape(-1, 3), t[:, 0] + u[:, None] * (t[:, 1] - t[:, 0]) + v[:, None] * (t[:, 2] - t[:, 0])]); c = np.floor((p - s.o) / h).astype(int); c = c[((c >= 0) & (c < n)).all(1)]; wall = np.zeros((n, n, n), bool); wall[c[:, 0], c[:, 1], c[:, 2]] = True
        seen = sum((~np.maximum.accumulate(w, a)[t] for a in (0, 1) for w, t in ((wall, np.s_[:]), (np.flip(wall, a), np.s_[::-1] if a == 0 else np.s_[:, ::-1]))), np.zeros(wall.shape, np.int8)); out = seen > 1 # a hollow receiver is no place for a thumb: outside is what shows from two of left, right, above, below
        s.d = (ndimage.distance_transform_edt(out) - ndimage.distance_transform_edt(~out) + (.5 - out)).astype(np.float32) * h; s.n = n
    def __call__(s, p): c = np.clip(((p - s.o) / s.h).astype(np.int32), 0, s.n - 1); return s.d[c[..., 0], c[..., 1], c[..., 2]]
def deep(gap, hard, soft=.001): return hard * (np.clip(-gap - soft, 0, None) ** 2).mean(-1)
def lay(H, F, f, l, w0, moves, way, goal, fingers=FING, like=(20, 60), pull=.12, reach=None, grid=None):
    """best place of the wrist: w0 plus one of moves. The thumb wants its end near goal, pointing along way; reach: where the tip of the first finger has to be"""
    G = grid or H.grid; hard = 10 if grid else 60; best = None; M = frame(f, l) @ H.inv; D, Q, Q2, far = G['thumb']; tip = Q[:, -5:].mean(1) @ M.T; Q, Q2 = (Q @ M.T).astype(np.float32), (Q2 @ M.T).astype(np.float32); base = 2.5e-5 * (1 - D[:, 6:] @ M.T @ unit(way)) + 6e-9 * far; skin, rest = H.skin @ M.T, H.rest @ M.T
    B = {q: (G[q][0], (G[q][1] @ M.T).astype(np.float32), (G[q][2] @ M.T).astype(np.float32), 2.5e-9 * ((G[q][0][:, 0] - like[0]) ** 2 + (G[q][0][:, 1] - like[1]) ** 2 * .5)) for q in fingers + (() if reach is None else ('index',))}
    for m in moves:
        w = w0 + m; s = F(skin + w); c = 2 * (np.clip(np.sort(s)[:len(s) // 3], 0, .02) ** 2).mean() + hard * (np.clip(-s - .002, 0, None) ** 2).mean() + 2 * hard * (np.clip(-F(rest + w) - .002, 0, None) ** 2).mean(); A = []
        if best is not None and c > best[0]: continue
        for q in fingers: # neighbours bend alike
            b, P, P2, e0 = B[q]; g = F(P + w); e = (np.clip(g, 0, .02) ** 2).mean(-1) + deep(g, hard) + deep(F(P2 + w), hard) + e0
            if A: e = e + 4e-9 * ((b[:, 0] - A[-1][0]) ** 2 + (b[:, 1] - A[-1][1]) ** 2 * .5)
            k = e.argmin(); c += e[k]; A.append(b[k])
        if reach is not None: b, P, P2, _ = B['index']; e = .2 * ((P[:, -5:].mean(1) + w - reach) ** 2).sum(1) + deep(F(P + w), hard) + deep(F(P2 + w), hard) + 1e-10 * (b[:, 0] - b[:, 1]) ** 2; k = e.argmin(); c += e[k]; A.insert(0, b[k])
        if best is not None and c > best[0]: continue
        g = F(Q + w); e = (np.clip(g, 0, .02) ** 2).mean(-1) + deep(g, hard) + deep(F(Q2 + w), hard, .002) + base + pull * ((tip + w - goal) ** 2).sum(1); k = e.argmin(); c += e[k]
        if best is None or c < best[0]: best = (c, w, M, dict(zip(fingers if reach is None else ('index',) + tuple(fingers), A)), D[k].reshape(3, 3) @ H.base.T)
    return best
def seek(H, F, frames, start, moves, way, goal, **kw):
    """tries the frames (fingers, index side, extra cost) with few bends, then refines the best"""
    O = []
    for f, l, x in frames: b = lay(H, F, f, l, start(f, frame(f, l) @ H.inv), moves, way, goal, grid=H.few, **kw); O.append((b[0] + x, f, l, b[1], x))
    O.sort(key=lambda o: o[0]); R = []
    for c, f, l, w, x in O[:6]:
        for h in (4, 2, 1): b = lay(H, F, f, l, w, mm(*[(-h, 0, h)] * 3), way, goal, **kw); w = b[1]
        o = done(H, f, l, b); d = F(H.pose(o['c']) @ o['M'].T + o['w']); o['e'] += x + 400 * (np.clip(-d - .003, 0, None) ** 2).mean(); o['deep'] = -d.min(); R.append(o)
    return min(R, key=lambda o: o['e'])
UP = np.array([0, 1., 0]); HANDS = {}; mm = lambda *r: [np.array(x) / 1e3 for x in itertools.product(*r)]
def hand(side): return HANDS.get(side) or HANDS.setdefault(side, Hand(side))
def tris(ids, off={}, leave=()):
    T = []
    for n in ids: t = np.fromfile(G + n + '.bin', '<f4').reshape(-1, 3, 3); T.append(np.concatenate([t[a:b] for k, (a, b) in GUNS[n]['parts'].items() if k not in leave]) + off.get(n, 0))
    return np.concatenate(T)
def done(H, f, l, best): c, w, M, A, t = best; return dict(p=w + unit(f) * H.palm * .92, f=unit(f), l=frame(f, l)[:, 1], c=np.r_[np.ravel(t), np.ravel([A[q] for q in FING])], M=M, w=w, e=c)
def side(F, p, way=(-1, 0, 0)):
    """the surface seen from outside at p"""
    t = np.arange(.06, -.01, -.0005)[:, None] * np.asarray(way, float) + p; k = np.flatnonzero(F(t) < .0005); return t[k[0]] if len(k) else np.asarray(p, float)
def aim(yaw, pitch, roll, like, dear=4e-5):
    """frames of a hand that points forward: how far to the right, how far up, the lean of its index side; dearer the further from like, where the wrist is at ease"""
    for a, b, c in itertools.product(yaw, pitch, roll): x, y = np.radians((a, b)); f = np.array([np.sin(x) * np.cos(y), np.sin(y), -np.cos(x) * np.cos(y)]); l = rot(f, c) @ unit(UP - f * f[1]); yield f, l, dear * (((a - like[0]) / 20) ** 2 + ((b - like[1]) / 20) ** 2 + ((c - like[2]) / 20) ** 2)
def trigger(id):
    """right hand on the pistol grip, thumb across its back, first finger on the trigger, or along the receiver"""
    H = hand('r'); s = GUNS[id]; g = np.array(s['sock']['grip']); F = Field(tris([id], leave=('trigger',)), g + (0, .01, -.01))
    a, b = s['parts']['trigger']; t = np.fromfile(G + id + '.bin', '<f4').reshape(-1, 3, 3)[a:b].reshape(-1, 3); goal = np.array([.001, t[:, 1].min() * .55 + t[:, 1].max() * .45, t[:, 2].min()])
    left = side(F, g + (0, .020, -.012)); O = []; frames = aim((4, 13, 22), (14, 4, -6), (-22, -8, 6), (6, 6, -8), 1e-4); m = mm(range(34, 51, 6), range(-14, 27, 8), range(-16, 33, 8))
    if id == 'huntsman': left = side(F, g + (-.012, .030, .020), (0, 1, 0)); frames = aim((2, 14, 26), (-22, -34, -46), (-20, -5, 10), (14, -34, 0)); m = mm(range(30, 47, 5), range(-4, 37, 8), range(-24, 25, 8)) # a stock without a grip: thumb over the top
    frames = list(frames)
    for pull in (.45, .04): # with the thumb on the left, or wherever the weapon leaves room for it
        o = seek(H, F, frames, lambda f, M: g - M @ H.mid, m, (-.8, -.1, -.6) if id == 'huntsman' else (.1, -.15, -1), left, fingers=FING[1:], like=(35, 70), reach=goal, pull=pull); o['far'] = np.linalg.norm((H.pose(o['c']) @ o['M'].T + o['w'])[H.touch['thumb'][0][-5:]].mean(0) - left); o['e'] -= pull * o['far'] ** 2; O.append(o)
    a, b = O; o = a if a['far'] < .019 and a['deep'] < max(.0105, b['deep'] + .0025) else b
    b, P, P2 = H.grid['index']; P, P2 = P @ o['M'].T + o['w'], P2 @ o['M'].T + o['w']; k = (b == o['c'][9:12]).all(1).argmax(); m = (b[:, 0] < 46) & (b[:, 1] < 20); e = (np.clip(F(P), 0, .02) ** 2).mean(-1) + deep(F(P), 60) + deep(F(P2), 60) + 1e-8 * b[:, 1] ** 2; e[~m] = 9; o.update(miss=np.linalg.norm(P[k, -5:].mean(0) - goal), safe=b[e.argmin()]); return o
def turns(yaw, pitch, roll, up=1):
    """left hand with the palm up, or down: how far the fingers point to the right of the barrel, how far they rise, and the lean of the palm"""
    for a, b, c in itertools.product(yaw, pitch, roll): a, b = np.radians((a, b)); f = np.array([np.sin(a) * np.cos(b), np.sin(b), -np.cos(a) * np.cos(b)]); n = rot(f, c) @ unit(up * (UP - f * f[1])); yield f, np.cross(n, f), 0
def below(id, T, at):
    H = hand('l'); F = Field(T, at); at = np.array(at); return seek(H, F, turns((40, 52, 64), (4, 16, 28), (-12, 6, 24)), lambda f, M: at - f * H.palm * .92, mm(range(-28, 5, 8), range(-46, -2, 6), (0,)), (.10, .20, -1), side(F, at + (0, .014, -.050)), like=(25, 45))
def magazine(id, T):
    """left hand on the magazine: a fist around the middle of a long one, else the palm under it with thumb and fingers up its sides"""
    a, b = GUNS[id]['parts']['mag']; t = np.fromfile(G + id + '.bin', '<f4').reshape(-1, 3); m = t[a * 3:b * 3]; lo = m[:, 1].min(); mid = lambda y: np.array([0, y, np.ptp(q := m[abs(m[:, 1] - y) < .012][:, 2]) / 2 + q.min()]); well = min(GUNS[id]['sock']['magc'][1] + .06, -.02)
    if well - lo > .11 and np.ptp(m[m[:, 1] < lo + .04][:, 2]) < .085: p, q = mid(lo + .02), mid(lo + .09); lean = np.degrees(np.arctan2(p[2] - q[2], q[1] - p[1])); return upright(id, T, mid(lo + .052), (lean - 8, lean + 4))
    m = m[m[:, 1] < lo + .02]; at = np.array([(m[:, 0].min() + m[:, 0].max()) / 2, lo, (m[:, 2].min() + m[:, 2].max()) / 2]); H = hand('l'); F = Field(T, at + (0, .04, 0))
    return seek(H, F, turns((46, 60, 74), (8, 20, 32), (-12, 4, 20)), lambda f, M: at - f * H.palm * .92, mm(range(-28, 21, 8), range(-46, 3, 6), (-10, 0, 10)), (.1, .9, -.4), side(F, at + (0, .032, 0)), like=(25, 45))
def upright(id, T, at, tilt=(0, 12)):
    """left hand around a grip that stands up, or leans forward by tilt"""
    H = hand('l'); F = Field(T, at); at = np.array(at); O = []
    for t, y, r in itertools.product(np.radians(tilt), np.radians((6, 18, 30)), (0, 10)): l = np.array([0, np.cos(t), -np.sin(t)]); b = np.array([0, -np.sin(t), -np.cos(t)]); l = rot(b, r) @ l; O.append((b * np.cos(y) + np.array([1, 0, 0]) * np.sin(y), l, 0))
    return seek(H, F, O, lambda f, M: at - M @ H.mid, mm(range(-42, -9, 8), range(-8, 25, 8), range(-24, 17, 8)), (.5, -.1, -.8), side(F, at + (0, .030, .0), (.5, 0, .85)), like=(35, 80))
def gripped(id, r): Q = hand('r'); return np.concatenate([tris([id]), (Q.pose(r['c']) @ r['M'].T + r['w'])[Q.t]]) # the weapon with the right hand on it
def both(id, R):
    """left hand around the right one on a pistol"""
    H = hand('l'); g = np.array(GUNS[id]['sock']['grip']); T = gripped(id, R); F = Field(T, g + (0, .0, -.01))
    return seek(H, F, aim((14, 26, 38), (-14, -26, -38), (-24, -10, 4), (24, -26, -10)), lambda f, M: g - M @ H.mid, mm(range(-54, -13, 8), range(-24, 17, 8), range(-46, 3, 8)), (0, .02, -1), side(F, g + (0, .036, -.045)), like=(35, 60))
def over(id, T, at, sink=.018):
    """left hand from above, fingers down the right side, thumb down the left"""
    H = hand('l'); at = np.array(at, float); F = Field(T, at); return seek(H, F, turns((50, 64, 78), (-34, -22, -10), (-14, 0, 14), -1), lambda f, M: at - f * H.palm * .92, mm(range(-28, 29, 8), range(4, 47, 6), (-12, 0, 12)), (.1, -.6, .6), side(F, at - (0, sink, 0)), like=(30, 40))
def flat(id, T, at):
    """left hand laid against the left side of the receiver"""
    H = hand('l'); at = np.array(at, float); F = Field(T, at); return seek(H, F, aim((-8, 0, 8), (0, 14, 28), (-14, 0, 14), (0, 16, 0)), lambda f, M: at - M @ H.mid, mm(range(-62, -17, 7), range(-16, 17, 8), range(-16, 17, 8)), (.1, .3, -.9), side(F, at + (0, .022, -.030)), like=(6, 8))
def item(id, l, c=(0, 0, 0), scale=1., like=(40, 62)):
    """left fist around something small; l: the end of it on the thumb side"""
    H = hand('l'); T = tris([id]) * scale; c = np.array(c, float); l = np.array(l, float); F = Field(T, c); f = np.array([1., 0, 0]); M = frame(f, l) @ H.inv; n = M @ H.n; p = T.reshape(-1, 3) - c; p = p[abs(p @ l) < .03]; r = np.percentile(np.linalg.norm(p - np.outer(p @ l, l), axis=1), 70)
    return seek(H, F, [(f, unit(rot(f, a) @ l), 0) for a in (-8, 0, 8)], lambda f, M: c - M @ H.mid - n * (r + .014), mm(range(-34, 27, 6), range(-14, 15, 5), (-10, 0, 10)), unit(n * .8 + l * .3 + f * .3), c + n * r * .8 - f * r * .5 + l * .018, like=like)
ITEMS = dict(frag=((0, 0, -1), (0, 0, .002)), flash=((0, 0, -1), (0, 0, -.004)), smoke=((0, 0, -1), (0, 0, -.004)), charge=((0, 0, -1), (0, 0, 0), .42), blade=((0, 0, -1), (0, 0, .050)), stim=((0, 0, 1), (0, 0, .010)))
def extra(id, r=None):
    """the holds of the reload: magazine, bolt catch, slide, what sits on top"""
    s = GUNS[id]; o = {}; T = tris([id]); top = lambda z: T[abs(T[..., 2] - z).min(1) < .012].reshape(-1, 3)[:, 1].max()
    if 'pistol' in s['sock']: G2 = gripped(id, r or trigger(id)); z = np.fromfile(G + id + '.bin', '<f4').reshape(-1, 9)[slice(*s['parts']['slide'])][:, 2::3].max() - .030; o['s'] = over(id, G2, (0, top(z), z), .012); return o
    if id not in ('hornet', 'breacher'): o['m'] = magazine(id, T)
    if id in ('raven', 'talon', 'kestrel', 'viper', 'wasp', 'sentinel', 'hammer'): o['b'] = flat(id, T, (0, -.026, .050 if id == 'kestrel' else -.004))
    if id == 'hornet': o['t'] = over(id, T, (0, .045, .050), .010)
    if id == 'rampart': o['t'] = over(id, T, (0, top(-.045), -.045))
    return o
def solve(id, only=os.environ.get('ONLY')):
    if id in ITEMS: return {'h': item(id, *ITEMS[id])}
    s = GUNS[id]['sock']; o = {}
    if only == 'x': return extra(id)
    o['r'] = trigger(id)
    o.update(extra(id, o['r']))
    if only and 'pistol' not in s: return o
    if 'pistol' in s: o['l'] = both(id, o['r'])
    else:
        T = tris([id]); up = id == 'hornet' or 'vgrip' in s; o['l'] = upright(id, T, np.array(s['hand']) + (0, .014, -.012), (22, 32, 42)) if id == 'hornet' else upright(id, T, s['hand']) if up else below(id, T, s['hand'])
        if id == 'hornet': o['body'] = below(id, gripped(id, o['r']), np.array(s['hand']) - (0, .012, 0)) # so short that the hold seen in first person would kink the wrist of a whole soldier
        if 'under' in s and not up:
            for a, d in (('g_vert', .055), ('g_angled', .030)): o[a] = (upright if a == 'g_vert' else below)(id, tris([id, a], {a: np.array(s['under'])}), [0, s['under'][1] - d, s['under'][2]])
    return o
def plain(x): return dict(p=np.round(x['p'], 4).tolist(), f=np.round(x['f'], 3).tolist(), l=np.round(x['l'], 3).tolist(), c=[round(float(y), 2 if j < 9 else 0) for j, y in enumerate(x['c'])], **({'safe': [round(float(y)) for y in x['safe']]} if 'safe' in x else {}))
def save(R):
    J = json.load(open(G + 'grips.json')) if os.path.exists(G + 'grips.json') else {}
    for i, o in R.items(): J.setdefault(i, {}).update({h: plain(x) for h, x in o.items()})
    json.dump(J, open(G + 'grips.json', 'w')); line = lambda x: '[%s]' % ', '.join(json.dumps(x[k]) for k in ('p', 'f', 'l', 'c', 'safe') if k in x)
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../game/weapons/grips.gd'), 'w').write('class_name Grips\n## written by tools/grips.py: where the hands lie on each weapon. Palm, along the fingers, toward the index finger, finger pose (see ArmRig.fingers), safe index finger\nconst G := {\n' + ',\n'.join('\t"%s": {%s}' % (i, ', '.join('"%s": %s' % (h, line(x)) for h, x in J[i].items())) for i in IDS + list(ITEMS) if i in J) + '}\n'); return J
if __name__ == '__main__':
    from multiprocessing import Pool
    new = sys.argv[1:] or IDS + list(ITEMS)
    with Pool(4) as p: R = dict(zip(new, p.map(solve, new, chunksize=1)))
    J = save(R)
    for i in new: print(i, ' '.join('%s %.0f' % (h, x['e'] * 1e6) for h, x in R[i].items())) if 'r' not in R[i] else print(i, '  '.join('%s %s %s e %.0f' % (h, np.round(R[i][h]['p'] * 1e3 - np.array(GUNS[i]['sock']['grip' if h == 'r' else 'hand']) * 1e3).astype(int).tolist(), [int(y) for y in x['c'][9:]], R[i][h]['e'] * 1e6) for h, x in J[i].items() if h in R[i]), 'safe', R[i]['r']['safe'].tolist(), 'miss %.1f thumb %.1f deep %.1f mm' % tuple(R[i]['r'][k] * 1e3 for k in ('miss', 'far', 'deep')))
