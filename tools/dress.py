"""Small things that make a place look used: weeds along walls, stones, rubble, cables, pipes, pallets, litter.
Cheap shapes without collision unless noted, because players must not stumble over decoration."""
import math
import numpy as np
from mapkit import *
from plants import shrub, bush
V3 = lambda *a: np.array(a, float)
def _ico():
    p = (1 + 5 ** .5) / 2; v = np.array([(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)], float); v /= np.linalg.norm(v[0])
    return v, np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
ICO = _ico()
def stone(K, p, s, mat='rock', tint=(1, 1, 1), flat=.62, sink=.25, sharp=False):
    """a stone of about s metres. sharp: broken concrete or brick with hard edges"""
    r = K.rng; v, t = ICO; q = v * r.uniform(.72, 1.18, (12, 1)) * np.array([1, flat, r.uniform(.65, 1.0)]) * s / 2; a = r.uniform(0, 6.28); q = q @ rotY(a).T; tl = MATS[mat][1]; t = t[(q[t][:, :, 1].max(1) > -s * flat / 2 + s * flat * sink)]; q = q + [0, s * flat / 2 - s * flat * sink, 0]
    if sharp: V = q[t].reshape(-1, 3); n = np.repeat(np.array([nrm(np.cross(b - a_, c - a_)) for a_, b, c in q[t]]), 3, 0); T = np.arange(len(V)).reshape(-1, 3)
    else: V, T = q, t; n = np.array([nrm(x - [0, s * flat * .2, 0]) for x in q])
    tg = np.array([nrm(np.cross(UPV + [.01, 0, .02], x)) for x in n]); uv = np.where(np.abs(n[:, 1:2]) > .7, V[:, [0, 2]], np.where(np.abs(n[:, :1]) > np.abs(n[:, 2:3]), V[:, [2, 1]], V[:, [0, 1]])) / tl + r.random(2)
    K.push(p); K.add(V, n, tg, uv, T, mat, kind='vb', tint=K.jitter(tint, .12), col=False, detail=s < .22); K.pop()
def stones(K, where, n, lo=.08, hi=.30, mat='rock', tint=(.62, .60, .56), y=0.0, sharp=False):
    """where(rng) -> (x, z) or None"""
    for _ in range(n):
        q = where(K.rng)
        if q is not None: stone(K, (q[0], y, q[1]), lo + (hi - lo) * K.rng.random() ** 2.2, mat, tint, sharp=sharp)
def rubble(K, c, r, h, mat='gravelfloor', chunk='conc', tint=(1, 1, 1), ctint=(.8, .8, .8), n=10, seg=14, yaw=0, squash=.7, solid=False):
    """heap: a lumpy mound with broken pieces on it"""
    g = K.rng; K.push(c, yaw); V, UV = [(0, h, 0)], [(0, 0)]; tl = MATS[mat][1]
    for f, y in ((.38, .74), (.72, .30), (1.0, -.02)):
        for i in range(seg): a = 6.2832 * i / seg; q = r * f * g.uniform(.82, 1.15); V.append((math.cos(a) * q, max(-.03, h * y * g.uniform(.75, 1.2)) if f < 1 else -.03, math.sin(a) * q * squash)); UV.append((V[-1][0] / tl, V[-1][2] / tl))
    T = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)] + [q for k in (0, 1) for i in range(seg) for q in ((1 + k * seg + i, 1 + k * seg + (i + 1) % seg, 1 + (k + 1) * seg + (i + 1) % seg), (1 + k * seg + i, 1 + (k + 1) * seg + (i + 1) % seg, 1 + (k + 1) * seg + i))]; V = np.array(V, float); N, Tn = smooth_nt(V, np.array(T))
    if N[0][1] < 0: T = [t[::-1] for t in T]; N, Tn = smooth_nt(V, np.array(T))
    K.add(V, N, Tn, UV, T, mat, kind='vb', tint=tint, col=False)
    for _ in range(n): a, q = g.uniform(0, 6.28), r * g.uniform(.1, 1.08); stone(K, (math.cos(a) * q, max(0, h * (1 - q / r)) * .8, math.sin(a) * q * squash), g.uniform(.12, .42), chunk, ctint, sharp=True, sink=.15)
    if solid: K.collide((0, h * .3, 0), (r * 1.2, h * .6, r * 1.2 * squash), MATS[mat][2])
    K.pop()
def weeds(K, a, b, step=.8, kinds=('grass_dry', 'grass_dry', 'grass_green'), lo=.22, hi=.55, spread=.30, skip=.35, y=0.0, tint=(1, 1, 1)):
    """tufts where dirt gathers: along the foot of a wall, a fence or a curb from a to b (x, z)"""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); r = K.rng
    for i in range(int(L / step)):
        if r.random() < skip: continue
        p = a + (b - a) * (i + r.random()) / (L / step) + r.normal(0, spread * .5, 2); shrub(K, (p[0], y, p[1]), lo + (hi - lo) * r.random() ** 1.6, kinds[int(r.integers(len(kinds)))], n=2, tint=tint)
def wire(K, a, b, sag=.05, r=.019, seg=7, tint=(.04, .04, .045)):
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); K.tube([a + (b - a) * q - [0, 4 * sag * L * q * (1 - q), 0] for q in np.linspace(0, 1, seg)], r, 'plate', 3, tint=tint, caps=False)
def pole(K, c, yaw=0, h=8.4, arms=2, can=False, col=True):
    """timber mast. returns the points where wires hang"""
    K.push(c, yaw); K.lathe([(.15, -.1), (.13, h * .5), (.10, h)], (0, 0, 0), 'planks', 7, tint=(.42, .36, .32), caps=True); at = []
    for i in range(arms):
        y = h - .35 - i * .75; K.box((0, y, .13), (1.9, .10, .09), 'planks', kind='vb', grid=0, tint=(.40, .34, .30), col=False)
        for x in (-.85, -.42, .42, .85): K.lathe([(.028, 0), (.045, .05), (.03, .09), (.045, .12), (.0, .16)], (x, y + .05, .13), 'tile', 5, tint=(.62, .60, .55)); at.append(K.P((x, y + .20, .13)))
    if can: K.lathe([(.24, 0), (.26, .04), (.26, .82), (.20, .90), (0, .92)], (.0, h - 2.9, .42), 'plate', 10, tint=(.55, .57, .58)); K.box((0, h - 2.4, .2), (.3, .12, .3), 'plate', kind='vb', grid=0, tint=(.2, .2, .2), col=False)
    if col: K.collide((0, h / 2, 0), (.28, h, .28), 'wood')
    K.pop(); return at
def line(K, ps, sag=.035, which=None):
    """wires from pole to pole"""
    for a, b in zip(ps[:-1], ps[1:]):
        for i in (which or range(min(len(a), len(b)))): wire(K, a[i], b[i], sag)
def gutter(K, a, b, y, out, drops=2, foot=0.0, tint=(.30, .30, .30), r=.075, wall=.18):
    """half pipe under a roof edge from a to b (x, z) with rain pipes. out: (x, z) direction away from the wall, wall: distance of the edge from the wall"""
    a, b, o = V3(a[0], y, a[1]), V3(b[0], y, b[1]), V3(out[0], 0, out[1]); L = np.linalg.norm(b - a); d = (b - a) / L; m = max(1, int(L / 5)); A = [(math.cos(q) * r, math.sin(q) * r) for q in np.linspace(math.pi, 2 * math.pi, 5)]
    for i in range(m):
        p, q = a + d * L * i / m, a + d * L * (i + 1) / m
        for (x0, y0), (x1, y1) in zip(A[:-1], A[1:]):
            u = [p + o * x0 + UPV * y0, q + o * x0 + UPV * y0, q + o * x1 + UPV * y1, p + o * x1 + UPV * y1]; n = np.cross(u[1] - u[0], u[2] - u[0]); c = (u[0] + u[2]) / 2 - (p + q) / 2; u = u if n @ c > 0 else u[::-1]; K.poly(u, 'plate', kind='vb', tint=tint, col=False); K.poly(u[::-1], 'plate', kind='vb', tint=tuple(np.array(tint) * .6), col=False)
    for i in range(drops): p = a + d * L * ((i + .5) / drops if drops > 1 else .97); w = p - o * (wall - .07); K.tube([p - UPV * r, p - UPV * (r + .12), w - UPV * (r + .42), V3(w[0], foot + .30, w[2]), V3(w[0], foot + .10, w[2]) + o * .14], .045, 'plate', 6, tint=tint, caps=False)
def conduit(K, pts, r=.022, box=True, tint=(.40, .41, .42), sides=5):
    """cable pipe on a wall through points, with a switch box at the end"""
    K.tube(pts, r, 'plate', sides, tint=tint, caps=False)
    if box: K.box(pts[-1], (.26, .34, .26), 'plate', kind='vb', grid=0, tint=tint, col=False)
def pallets(K, c, yaw=0, n=3, tint=(.80, .74, .66), col=True):
    K.push(c, yaw); r = K.rng
    for i in range(n):
        K.push((r.normal(0, .02), i * .145, r.normal(0, .02)), r.normal(0, 3)); t = K.jitter(tint, .12)
        for k in range(6): K.box((0, .132, -.5 + k * .2), (1.2, .022, .13), 'planks', kind='vb', grid=0, tint=t, col=False, skip='' if i == n - 1 or k in (0, 5) else 'tb')
        for z in (-.5, 0, .5): K.box((0, .065, z), (1.2, .09, .09), 'planks', kind='vb', grid=0, tint=t, col=False, skip='tb')
        K.pop()
    if col: K.collide((0, n * .0725, 0), (1.2, n * .145, 1.15), 'wood')
    K.pop()
def tyre(K, c, yaw=0, lying=True, r=.31, w=.19, tint=(.9, .9, .9)):
    K.push(c, yaw, None if lying else rotY(math.radians(yaw)) @ rotX(math.radians(82))); K.lathe([(r * .60, -w * .36), (r * .74, -w * .5), (r * .94, -w * .42), (r, -w * .2), (r, w * .2), (r * .94, w * .42), (r * .74, w * .5), (r * .60, w * .36), (r * .60, -w * .36)], (0, w / 2 if lying else r, 0), 'rubber', 14, tint=tint, caps=False); K.pop()
def tyres(K, c, n=4, col=True):
    r = K.rng; K.push(c, r.uniform(0, 360))
    for i in range(n): tyre(K, (r.normal(0, .03), i * .19, r.normal(0, .03)))
    tyre(K, (.52, .0, .12), 70, False)
    if col: K.collide((0, n * .095, 0), (.6, n * .19, .6), 'rubber')
    K.pop()
def reel(K, c, yaw=0, r=.62, w=.55, col=True):
    """cable drum standing on its rim"""
    K.push(c, yaw); R = rotZ(math.pi / 2)
    for s in (-1, 1): K.lathe([(.05, -.025), (r, -.025), (r, .025), (.05, .025)], (s * w / 2, r, 0), 'planks', 18, R=R, tint=(.80, .70, .58), caps=False, smooth=False)
    K.lathe([(r * .66, -w / 2), (r * .70, -w / 4), (r * .66, 0), (r * .70, w / 4), (r * .66, w / 2)], (0, r, 0), 'rubber', 16, R=R, tint=(.7, .7, .7), caps=False)
    if col: K.collide((0, r, 0), (w, 2 * r, 2 * r * .8), 'wood')
    K.pop()
def bricks(K, c, n=9, spread=.9, tint=(.95, .70, .58), y=0.0):
    r = K.rng
    for _ in range(n): x, z = r.normal(0, spread / 2, 2); K.box((c[0] + x, y + .032, c[2] + z), (.215, .065, .10), 'brickf', yaw=r.uniform(0, 180), kind='vb', skip='b', grid=0, tint=K.jitter(tint, .18), col=False, detail=True)
def brickstack(K, c, yaw=0, w=1.0, h=.75, d=.55, tint=(.95, .72, .60)):
    """a pallet of new bricks"""
    pallets(K, c, yaw, 1); K.push(c, yaw); K.cbox((0, .145 + h / 2, 0), (w, h, d), 'brickf', .012, tint=tint); K.pop()
def litter(K, where, n, y=.012):
    """paper and cardboard on the ground"""
    r = K.rng
    for _ in range(n):
        q = where(r)
        if q is None: continue
        s = r.uniform(.06, .15); a = r.uniform(0, 6.28); e, f = V3(math.cos(a), 0, math.sin(a)) * s, V3(-math.sin(a), 0, math.cos(a)) * s * r.uniform(.6, 1.2); p = V3(q[0], y, q[1]); h = r.uniform(0, .05, 4); v = [p - e + f, p + e + f, p + e - f, p - e - f]; v = [a_ + UPV * b for a_, b in zip(v, h)]
        n_ = nrm(np.cross(v[1] - v[0], v[3] - v[0])); v = v if n_[1] > 0 else v[::-1]; K.poly(v, 'smoothwall' if r.random() < .6 else 'canvas', kind='vb', tint=[(.58, .56, .50), (.46, .35, .23), (.42, .42, .40), (.36, .15, .12)][int(r.choice(4, p=[.45, .3, .15, .1]))], col=False, detail=True)
def scrap(K, c, r=1.2, n=9, mats=('rust', 'corrworn', 'plate')):
    """bent sheets, bars and pipes thrown on a heap"""
    g = K.rng; K.push(c, g.uniform(0, 360))
    for i in range(n):
        a = g.uniform(0, 6.28); d = V3(math.cos(a), g.uniform(-.1, .35), math.sin(a)); p = V3(g.normal(0, r * .3), g.uniform(.05, .35), g.normal(0, r * .3)); m = mats[int(g.integers(len(mats)))]; t = tuple(np.array((.62, .56, .52)) * g.uniform(.6, 1.2)); L = g.uniform(.7, 1.7) * r * .8
        if i % 3: K.cyl(p - d * L / 2 + UPV * .06, p + d * L / 2 + UPV * .10, g.uniform(.018, .06), m, 6, tint=t)
        else: e = nrm(np.cross(d, UPV)) * g.uniform(.25, .5); q = [p - d * L / 2 - e, p + d * L / 2 - e, p + d * L / 2 + e, p - d * L / 2 + e]; q = [v + UPV * g.uniform(0, .18) for v in q]; n_ = np.cross(q[1] - q[0], q[3] - q[0]); q = q if n_[1] > 0 else q[::-1]; K.poly(q, m, kind='vb', tint=t, col=False); K.poly(q[::-1], m, kind='vb', tint=tuple(np.array(t) * .6), col=False)
    K.pop()
def buttress(K, a, b, n, h, out, mat='brickf', tint=(1, 1, 1), w=.55, d=.24, cap='conc', skip=()):
    """brick piers along a wall from a to b (x, z), out: direction away from it"""
    a, b = np.array(a, float), np.array(b, float); yaw = math.degrees(math.atan2(out[0], out[1]))
    for i in range(n + 1):
        if i in skip: continue
        p = a + (b - a) * i / max(1, n); K.push((p[0], 0, p[1]), yaw); K.box((0, h / 2, d / 2), (w, h, d), mat, kind='vb', skip='kb', grid=1.6, tint=tint, col=False); K.quad((-w / 2 - .05, h, d + .06), (w / 2 + .05, h, d + .06), (w / 2 + .05, h + .22, 0), (-w / 2 - .05, h + .22, 0), cap, kind='vb', tint=(.62, .6, .57), col=False); K.box((0, h - .05, d / 2 + .03), (w + .1, .1, d + .06), cap, kind='vb', skip='kt', grid=0, tint=(.62, .6, .57), col=False); K.pop()
def walllamp(K, c, yaw, on=True, col=(1, .74, .42), p=3.0, rng=6):
    """lamp on a bent arm over a door, facing local +z"""
    K.push(c, yaw); K.tube([(0, 0, 0), (0, .22, .06), (0, .30, .24), (0, .22, .40)], .018, 'plate', 5, tint=(.12, .13, .12), caps=False); K.lathe([(.03, .10), (.06, .08), (.20, -.04), (.21, -.06)], (0, .12, .42), 'plate', 12, tint=(.13, .20, .16), caps=False); K.lathe([(.19, -.05), (.05, .06), (0, .07)], (0, .115, .42), 'smoothwall', 12, tint=(.9, .9, .85), caps=False)
    K.lathe([(0, -.05), (.05, -.02), (.05, .04), (0, .06)], (0, .10, .42), 'plate', 8, tint=(.95, .85, .6)) if not on else K.add(*_bulb(.055, (0, .10, .42)), 0, kind='emis', tint=col, emis=5.0, col=False, shadow=False)
    if on: K.light((0, -.05, .5), tuple(np.array(col) * p), rng)
    K.pop()
def _bulb(r, c): v, t = ICO; return v * r + np.array(c), v, np.tile([1., 0, 0], (12, 1)), np.zeros((12, 2)), t
