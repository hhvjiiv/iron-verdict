"""Plants for the maps, built from the pictures and frames that flora.py took from scans. Everything is flat cards with the
normals of a round body, so that light falls on a tree as a whole and not on each card."""
import json, math, os, numpy as np
from mapkit import nrm, UPV
_F = {}
def flora():
    if not _F: _F.update(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flora.json'))))
    return _F
class Cards:
    def __init__(s): s.v, s.n, s.uv, s.t, s.sw, s.b = [], [], [], [], [], 0
    def strip(s, rows, cell, sway, normals):
        """rows: pairs of points (left, right) from the bottom to the top. cell: u0, v0, u1, v1 with v0 at the top"""
        m = len(rows); acc = np.r_[0, np.cumsum([np.linalg.norm(np.mean(b, 0) - np.mean(a, 0)) for a, b in zip(rows[:-1], rows[1:])])]; acc /= acc[-1]
        for (l, r), f, w, nn in zip(rows, acc, sway, normals): s.v += [l, r]; s.n += [nn[0], nn[1]]; v = cell[3] + (cell[1] - cell[3]) * f; s.uv += [(cell[0], v), (cell[2], v)]; s.sw += [w, w]
        for i in range(m - 1): a = s.b + i * 2; s.t += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
        s.b += m * 2
    def put(s, K, lay, tint, wet=.5, alpha=.45, shadow=True):
        n = nrm(np.asarray(s.n, float)); t = nrm(np.cross(UPV, n) + [1e-4, 0, 0]); p = K.add(s.v, n, t, s.uv, s.t, lay, kind='leaf', tint=tint, col=False, alpha=alpha, dbl=True, shadow=shadow, blend=1 - np.clip(np.asarray(s.sw, float), 0, 1)); p['wet'] = wet; p['soft'] = 1; return p
def bark(K, rings, mat, tint, sides=6):
    """trunk through rings (x, y, z, radius)"""
    from mapkit import MATS
    tl = MATS[mat][1]; V, N, T, UV, tr = [], [], [], [], []; L = 0; r0 = max(r[3] for r in rings); rep = max(1, round(2 * math.pi * r0 / tl * 2)) * .5
    for i, (x, y, z, r) in enumerate(rings):
        if i: L += math.dist(rings[i][:3], rings[i - 1][:3])
        for j in range(sides + 1): a = 2 * math.pi * j / sides; d = np.array([math.cos(a), 0, math.sin(a)]); V.append(np.array([x, y, z]) + d * r); N.append(d); T.append((-math.sin(a), 0, math.cos(a))); UV.append((j / sides * rep, -L / tl))
    for i in range(len(rings) - 1):
        for j in range(sides): a = i * (sides + 1) + j; b = a + sides + 1; tr += [(a, b, b + 1), (a, b + 1, a + 1)]
    K.add(V, N, T, UV, tr, mat, kind='vb', tint=tint, col=False)
def far_tree(K, h, cell, hw, lay, t, n=3):
    c = Cards()
    for i in range(n):
        a = math.pi * i / n; e = np.array([math.cos(a), 0, math.sin(a)]); rows = [(-e * hw * h + UPV * h * f, e * hw * h + UPV * h * f) for f in (0, .5, 1)]; c.strip(rows, cell if i % 2 == 0 else (cell[2], cell[1], cell[0], cell[3]), (0, .4, 1), [(-e + UPV * u, e + UPV * u) for u in (.05, .3, .7)])
    c.put(K, lay, t)
def tree(K, p, h=9.0, kind='fir', tint=(1, 1, 1), n=3, col=True, near=False, pick=None):
    """kind: fir, fir_snow, leafy, olive. near: real branches (about 400 triangles) instead of crossed pictures of the whole tree"""
    F = flora(); r = K.rng; t = K.jitter(tint, .12); K.push(p, r.uniform(0, 360)); snowy = 'snow' in kind
    if kind.startswith('fir'):
        if near:
            D = F['fir']; s = h / D['h']; c = Cards(); tr = np.array(D['trunk'], float); ax = lambda y: np.array([np.interp(y, tr[:, 1], tr[:, 0]), y, np.interp(y, tr[:, 1], tr[:, 2])])
            for i, b in enumerate(D['cards']):
                u0, v0, u1, v1, y0, x0, y1, x1 = D['cells'][b['k']]; root, al, ac0 = (np.array(b[k], float) for k in ('p', 'al', 'ac')); f = b['f'] * 1.06; up = np.cross(al, ac0); L = x1 * f; drop = .13 if snowy else .05
                if b['m']: u0, u1, y0, y1 = u1, u0, -y1, -y0
                for ro in ((-40, 44) if L > .9 else (30 - 60 * (i % 2),)):  # two cards across, so that one always faces you
                    ro = math.radians(ro); ac = ac0 * math.cos(ro) + up * math.sin(ro); rows, nn = [], []
                    for x in (x0, .5 * x1, x1): m = root + al * x * f - UPV * L * drop * (x / x1) ** 2; q = [m + ac * y * f for y in (y0, y1)]; rows.append([v * s for v in q]); nn.append([nrm(nrm((v - ax(root[1])) * [1, .3, 1]) * .8 + UPV * .75) for v in q])
                    c.strip(rows, (u0, v0, u1, v1), (.05, .45, 1), nn)
            c.put(K, 'fir_snow' if snowy else 'fir', t, .6); bark(K, [[x * s, y * s - (.1 if i == 0 else 0), z * s, q * s * 1.5] for i, (x, y, z, q) in enumerate(D['trunk'])], 'bark', (.62, .56, .52) if snowy else (.9, .85, .8))
        else: i = int(r.choice(3, p=[.42, .33, .25])) if pick is None else pick; q = F['firs'][i]; far_tree(K, h, q[:4], q[4], 'firs_snow' if snowy else 'firs', t, n)
    else:
        D = F[kind]; s = h / D['h']; j = 0 if kind == 'leafy' else 1
        if near:
            K.push((-D['base'][0] * s, 0, -D['base'][1] * s)); K.prop({'leafy': 'tree_small_02', 'olive': 'island_tree_02'}[kind], (0, 0, 0), 0, s, col=None, part='trunk'); c = Cards(); mid = np.array(D['mid'], float); Rm = max(math.dist(q[:3], D['mid']) for q in D['clumps'])
            for i, (x, y, z, w) in enumerate(D['clumps']):
                o = np.array([x, y, z]); k = i % 4; cell = ((k % 2) * .5 + .004, (k // 2) * .5 + .004, (k % 2) * .5 + .496, (k // 2) * .5 + .496); d = nrm((o - mid) * [1, .3, 1]); e = nrm(np.cross(UPV, d))
                for a, b, tl in ((e, UPV, 0), (d, UPV, 0), (e, d, .35)):  # facing out, edge on, lying
                    b = nrm(b + UPV * tl); rows = [((o + b * w * g - a * w) * s, (o + b * w * g + a * w) * s) for g in (-1, 1)]; c.strip(rows, cell if (i + len(c.v)) % 3 else (cell[2], cell[1], cell[0], cell[3]), (.5, 1), [[nrm(v / s - mid) * min(1, .35 + .65 * np.linalg.norm(v / s - mid) / Rm) for v in q] for q in rows])
            c.put(K, kind, t, .5); K.pop()
        else:
            i = int(r.integers(2)); far_tree(K, h, (i * .5 + .004, j * .5 + .004, i * .5 + .496, j * .5 + .496), D['hw'], 'leafies', t, n)
    if col: K.collide((0, h * .16, 0), (h * .045,) * 1 + (h * .32,) + (h * .045,), 'wood')
    K.pop()
def bush(K, p, kind=0, s=1.0, tint=(1, 1, 1), n=3, yaw=None):
    """0 round green bush 2.3 m, 1 wide dry bush 3.2 m, 2 leafy shoots 1.7 m, 3 low heather .5 m; s scales it"""
    w = flora()['bush'][kind] * s; K.push(p, K.rng.uniform(0, 180) if yaw is None else yaw); t = K.jitter(tint, .12); c = Cards(); cell = ((kind % 2) * .5 + .004, (kind // 2) * .5 + .004, (kind % 2) * .5 + .496, (kind // 2) * .5 + .496)
    for i in range(n): a = math.pi * i / n; e = np.array([math.cos(a), 0, math.sin(a)]) * w / 2; c.strip([(-e + UPV * w * f, e + UPV * w * f) for f in (-.01, .99)], cell if i % 2 else (cell[2], cell[1], cell[0], cell[3]), (0, 1), [(-e + UPV * w * u, e + UPV * w * u) for u in (.12, .55)])
    c.put(K, 'bush', t, .45, .4); K.pop()
def shrub(K, p, s, leaf='grass_dry', n=3, tint=(1, 1, 1)):
    """tuft of grass or reeds"""
    K.push(p, K.rng.uniform(0, 180)); t = K.jitter(tint, .15); c = Cards(); k = .0175
    for i in range(n): a = math.pi * i / n; e = np.array([math.cos(a), 0, math.sin(a)]) * s * .62; c.strip([(-e, e), (-e + UPV * s, e + UPV * s)], (k, k, 1 - k, 1 - k) if i % 2 else (1 - k, k, k, 1 - k), (0, 1), [(-e + UPV * s * .9, e + UPV * s * .9)] * 2)
    c.put(K, leaf, t, .35 if s > .5 else .2, .3, False); K.pop()
def palm(K, p, h=7.0, tint=(.82, .86, .78), lean=.10, fronds=28, col=True):
    """date palm: bent trunk, a crown of arched leaves and a skirt of dead ones"""
    r = K.rng; K.push(p, r.uniform(0, 360)); L = lambda y: lean * h * (y / h) ** 2; K_ = [[L(y), y - (.1 if y == 0 else 0), 0, .215 - .05 * min(1, y / h) + (.10 if y == 0 else 0)] for y in np.linspace(0, h, 7)]; bark(K, K_, 'palmbark', K.jitter((.80, .70, .60), .06), 8); top = np.array([L(h), h, 0]); c = Cards(); bark(K, [[top[0], h - .5, 0, .17], [top[0] + .02, h - .12, 0, .27], [top[0] + .02, h + .25, 0, .10]], 'palmbark', (.70, .58, .42), 8)
    for i in range(fronds):
        dead = i >= fronds * .74; a = i * 2.39996 + r.uniform(-.2, .2); up = (r.uniform(-1.15, -.75) if dead else 1.15 - 1.45 * (i / (fronds * .74)) + r.uniform(-.1, .1)); ln = r.uniform(2.3, 2.9) * (.72 if dead else 1); d = np.array([math.cos(a), 0, math.sin(a)]); e = np.array([-math.sin(a), 0, math.cos(a)]); w = ln * .245; P = []; q = top + d * .03 + UPV * (.10 if not dead else -.12); an = up
        for k in range(5): P.append(q.copy()); q = q + (d * math.cos(an) + UPV * math.sin(an)) * ln / 4; an -= (.34 if not dead else .16)
        x = .5 if dead else 0
        for sg in (-1, 1):  # the two halves of a leaf form a shallow V
            rows = [((m, m + (e * sg * .94 + UPV * -.30) * w) if sg > 0 else (m + (e * sg * .94 + UPV * -.30) * w, m)) for m in P]; cell = (x + .25, .004, x + .498, .996) if sg > 0 else (x + .002, .004, x + .25, .996); c.strip(rows, cell, np.linspace(.15, 1, 5), [(UPV * .8 + d * .45, UPV * .8 + d * .45)] * 5)
    c.put(K, 'frond', K.jitter(tint, .05), .7, .55)
    if col: K.collide((L(h * .3) * .5, h * .25, 0), (.42, h * .5, .42), 'wood')
    K.pop()
def ivy(K, a, b, y1, drop, off=.05, tint=(1, 1, 1), rep=None):
    """ivy over the wall face from a to b (x, z), hanging down from height y1. the wall's outside is to the right of a->b"""
    a, b = np.array([a[0], 0, a[1]], float), np.array([b[0], 0, b[1]], float); d = nrm(b - a); L = np.linalg.norm(b - a); n = np.array([-d[2], 0, d[0]]); m = max(1, int(round(L / 2.4))); c = Cards(); k = rep or L / (drop * 1.05); u0 = K.rng.random()
    for i in range(m):
        for o, w in ((off, 1.0), (off + .10, .72)):
            l, r = (a + d * L * f + n * (o + .05 * math.sin(f * 17 + o * 40)) for f in (i / m, (i + 1) / m)); cu = u0 + (.37 if w < 1 else 0); c.strip([(l + UPV * (y1 - drop * w), r + UPV * (y1 - drop * w)), (l + UPV * y1, r + UPV * y1)], (cu + k * i / m, .004, cu + k * (i + 1) / m, .996), (.5, 0), [(n + UPV * .3, n + UPV * .3)] * 2)
    c.put(K, 'ivy', K.jitter(tint, .06), .25, .7, False)['soft'] = .5
