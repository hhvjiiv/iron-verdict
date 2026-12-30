"""Parked cars. Each body is one smooth skin made from the outlines of a real car: side view, plan view and window line. Nose toward +x"""
import math, numpy as np
from mapkit import *
KINDS = {  # tail, nose, axles, half width, height of the window line along x, foot and top of the windscreen, end of the roof, foot of the rear window, height, half width of the roof, middle and rear pillar
    'saloon': dict(x0=-2.30, x1=2.26, fa=1.40, ra=-1.36, w=.90, belt=((-2.30, .76), (-2.24, .93), (-1.70, .985), (0, .955), (1.0, .93), (1.7, .85), (2.1, .755), (2.26, .63)), cw=1.14, wt=.32, rt=-1.02, rb=-1.76, h=1.44, rw=.60, pb=-.10, pc=-1.02),
    'hatch': dict(x0=-1.98, x1=2.08, fa=1.28, ra=-1.24, w=.88, belt=((-1.98, .78), (-1.93, .97), (-1.2, .985), (0, .95), (.95, .93), (1.55, .86), (1.92, .77), (2.08, .64)), cw=1.12, wt=.34, rt=-1.46, rb=-1.90, h=1.49, rw=.61, pb=-.12, pc=-1.08),
    'suv': dict(x0=-2.24, x1=2.26, fa=1.38, ra=-1.36, w=.95, belt=((-2.24, .92), (-2.18, 1.10), (-1.2, 1.12), (0, 1.09), (1.0, 1.07), (1.75, 1.02), (2.12, .92), (2.26, .78)), cw=1.16, wt=.42, rt=-1.86, rb=-2.14, h=1.76, rw=.68, pb=-.10, pc=-1.18, wr=.38),
    'van': dict(x0=-2.58, x1=2.46, fa=1.62, ra=-1.54, w=1.0, belt=((-2.58, 1.0), (-2.52, 1.12), (0, 1.14), (1.5, 1.12), (2.0, 1.03), (2.32, .90), (2.46, .74)), cw=2.02, wt=1.12, rt=-2.44, rb=-2.50, h=2.22, rw=.86, pb=.34, pc=.34, wr=.34),
}
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
def grid(K, P, mat, tint, flip=False, tris=None, **k):
    """smooth skin through a grid of points [rows][columns]"""
    P = np.asarray(P, float); m, n = P.shape[:2]; V = P.reshape(-1, 3); T = []
    for i in range(m - 1):
        for j in range(n - 1):
            a, b, c, d = i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j
            for t in ((a, b, c), (a, c, d)):
                if np.linalg.norm(np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]])) > 1e-7: T.append(t[::-1] if flip else t)
    T = np.array(T); N, Tn = smooth_nt(V, T); tl = MATS[mat][1]; ax = np.abs(N).max(0) if 0 else None
    uv = np.c_[V[:, 0] + V[:, 2] * .37, V[:, 1] * -1 + V[:, 2] * .61] / tl; K.add(V, N, Tn, uv, T, mat, kind='vb', tint=tint, col=False, **k)
def wheel(K, c, s, r, w=.215, hub=(.46, .47, .49), n=5, flat=False):
    """seen from outside only. s: the side it faces (+1: +z)"""
    K.push(c, 0 if s > 0 else 180); R = rotX(math.pi / 2); h = w / 2
    K.lathe([(r * .66, -h), (r * .91, -h), (r, -h * .70), (r, h * .70), (r * .91, h), (r * .68, h * .97)][::1], (0, 0, 0), 'rubber', 18, R=R, tint=(.26, .26, .27), caps=False)
    K.lathe([(r * .69, h * .97), (r * .64, h * .84), (r * .61, h * .10), (.0, h * .06)], (0, 0, 0), 'plate', 16, R=R, tint=tuple(np.array(hub) * .30), caps=False)
    K.lathe([(r * .70, h * .99), (r * .645, h * 1.0), (r * .615, h * .80)], (0, 0, 0), 'plate', 16, R=R, tint=hub, caps=False, wet=.35)
    for i in range(n): a = 2 * math.pi * i / n + .3; q = r * .34; K.box((math.cos(a) * q, math.sin(a) * q, h * .74), (r * .60, .058, .035), 'plate', R=rz(a), kind='vb', skip='kb', grid=0, tint=hub, col=False, wet=.35)
    K.lathe([(.062, h * .60), (.058, h * .92), (0, h * .97)], (0, 0, 0), 'plate', 8, R=R, tint=tuple(np.array(hub) * .8), caps=False); K.pop()
def car(K, c, yaw, tint=(.4, .42, .45), wreck=False, van=False, kind=None, gloss=.5, extra=None, lights=False):
    kind = kind or ('van' if van else 'saloon'); k = KINDS[kind]; rng = np.random.default_rng(int(abs(c[0] * 31 + c[2] * 17 + yaw)) + 3); w, x0, x1 = k['w'], k['x0'], k['x1']; r = k.get('wr', .325); ar = r + .055; T = np.asarray(tint, float); K.push(c, yaw)
    if wreck: gloss = 0; K.push((0, -.05, 0), 0)
    bx, by = zip(*k['belt']); belt = lambda x: float(np.interp(x, bx, by)); lo0 = .20 if kind != 'suv' else .30; M = 'paint' if not wreck else 'rust'; T = T if not wreck else np.array((.16, .13, .12))
    def half(x):
        a = max(0, (x - (x1 - .72)) / .72); b = max(0, ((x0 + .55) - x) / .55); return w * (1 - .24 * min(a, 1) ** 2.4 - .15 * min(b, 1) ** 2.6)
    def low(x):
        y = lo0 + .07 * max(0, (x - (x1 - .5)) / .5) ** 2 + .10 * max(0, ((x0 + .5) - x) / .5) ** 2
        for q in (k['fa'], k['ra']):
            if abs(x - q) < ar: y = max(y, r + math.sqrt(max(0, ar * ar - (x - q) ** 2)))
        return y
    ROW = (0, .36, .54, .70, .86, 1.2) if kind in ('saloon', 'hatch') else (0, .42, .62, .82, 1.0, 1.4)
    def sec(x, sx=1.0):
        W, b, lo = half(x) * sx, belt(x), low(x); fl = max([0] + [.018 * (1 - abs(abs(x - q) - ar) / .22) for q in (k['fa'], k['ra']) if abs(x - q) < ar + .22]); y = [lo] + [max(lo + .010 * j, min(ROW[j], b - (5 - j) * .034)) for j in range(1, 5)] + [b]; dz = (.050, .010, 0, .004, .026, .080); return [(W - d + (fl if j < 3 else 0), y[j]) for j, d in enumerate(dz)]
    st = {x0, x0 + .06, x0 + .18, x0 + .38, x1 - .52, x1 - .32, x1 - .16, x1 - .05, x1, 0.0, k['cw'], k['cw'] - .5, k['rb'], -.55 if kind != 'van' else -.4}
    for q in (k['fa'], k['ra']): st |= {q + ar * f for f in (-1.0, -.95, -.72, -.38, 0, .38, .72, .95, 1.0)} | {q - ar - .002, q + ar + .002}
    st = sorted(st); st = [x for i, x in enumerate(st) if x0 <= x <= x1 and (i == 0 or x - st[i - 1] > .0015)]; S = [sec(x) for x in st]; ends = []
    for x, dx, sh in ((x0, -1, 1), (x1, 1, 1)): ends.append([(x + dx * .022, [(z * .965, y + (.03 if j == 0 else -.022 if j == 5 else 0)) for j, (z, y) in enumerate(sec(x))]), (x + dx * .034, [(z * .90, y + (.065 if j == 0 else .012 if j == 1 else -.012 if j == 4 else -.045 if j == 5 else 0)) for j, (z, y) in enumerate(sec(x))])])
    full = [(x, s) for x, s in reversed(ends[0])] + list(zip(st, S)) + ends[1]; dirt = np.array([.30, .62, .88, 1, 1, 1]) if not wreck else np.array([.5, .7, .8, .9, 1, 1])
    for s in (1, -1): P = [[(x, y, s * z) for z, y in q] for x, q in full]; grid(K, P, M, np.repeat((T[None] * dirt[:, None])[None], len(full), 0).reshape(-1, 3), flip=s > 0, wet=gloss)
    for (x, q), d in ((full[0], -1), (full[-1], 1)): p = [(x, y, z) for z, y in q] + [(x, y, -z) for z, y in q[::-1]]; K.poly(p if d < 0 else p[::-1], M, kind='vb', tint=tuple(T * .85), col=False, wet=gloss)
    # bonnet, boot lid and the ledge under the windows
    dk = ((0, 0), (.10, .016), (.42, .034), (1, .044)); D = lambda q: [(q[-1][0] * (1 - t), q[-1][1] + u) for t, u in dk]; Q = [(x, D(q)) for x, q in full]
    for cut in (lambda x: x >= k['cw'] - .32, lambda x: x <= k['rb'] + .34):
        P = [[(x, y, s * z) for s, z, y in [(1, *a) for a in q] + [(-1, *a) for a in q[-2::-1]]] for x, q in Q if cut(x)]
        if len(P) > 1: grid(K, P, M, tuple(T), flip=True, wet=gloss)
    P = [(x, q[:2]) for x, q in Q if k['rb'] < x < k['cw']]; [grid(K, [[(x, y, s * z) for z, y in q] for x, q in P], M, tuple(T), flip=s > 0, wet=gloss) for s in (1, -1)]
    # the cabin: a loop of points at the foot of the windows and one along the roof edge
    cw, wt, rt, rb, rw, pb, pc, h = (k[a] for a in ('cw', 'wt', 'rt', 'rb', 'rw', 'pb', 'pc', 'h')); zb = w - .118; vn = kind == 'van'
    lb = [(cw + .10, 0), (cw + .05, zb * .52), (cw - .09, zb - .11), (cw - .21, zb - .015), (pb + .05, zb), (pb - .05, zb), (pc - .14 if not vn else -1.0, zb - .008), (rb + (.24 if not vn else .06), zb - .045), (rb + (.12 if not vn else .015), zb - .13), (rb + .02 * (not vn), zb * .5), (rb, 0)]
    lr = [(wt + .10, 0), (wt + .07, rw * .52), (wt - .03, rw - .075), (wt - .13, rw - .006), (pb + .035, rw + .012), (pb - .065, rw + .012), (pc + (.10 if not vn else -1.0 - pc), rw), (rt + (.08 if not vn else .06), rw - .03), (rt - .01, rw - .11), (rt - .06 * (not vn), rw * .5), (rt - .075 * (not vn), 0)]
    xm = (wt + rt) / 2; hl = max(.4, (wt - rt) / 2 + .1); ye = lambda x: h - .045 - .032 * ((x - xm) / hl) ** 2
    lb += [(x, -z) for x, z in lb[-2:0:-1]]; lr += [(x, -z) for x, z in lr[-2:0:-1]]; nL = len(lb)
    def G(i, t):
        i %= nL; a = int(i); f = i - a; b = (a + 1) % nL; p = np.array(lb[a]) * (1 - f) + np.array(lb[b]) * f; q = np.array(lr[a]) * (1 - f) + np.array(lr[b]) * f; e = p * (1 - t) + q * t; y = (belt(p[0]) - .012) * (1 - t) + ye(q[0]) * t; bul = .020 * 4 * t * (1 - t); m = math.hypot(e[0] - xm, e[1] * 1.6) + 1e-6; return np.array((e[0] + bul * (e[0] - xm) / m, y, e[1] + bul * 1.6 * e[1] / m))
    ts = (0, .5, 1); grid(K, [[G(i, t) for t in ts] for i in range(nL + 1)], M, tuple(T), flip=False, wet=gloss)
    m = nL // 2; roof = [[(x, ye(x) + u, z * f) for f, u in ((1, 0), (.90, .020), (.5, .038), (0, .045), (-.5, .038), (-.90, .020), (-1, 0))] for x, z in lr[1:m]]; roof = [[(lr[0][0] - (lr[0][0] - lr[1][0]) * f * f, ye(lr[1][0]) + .001, lr[1][1] * f) for f in (1, .9, .5, 0, -.5, -.9, -1)]] + roof + [[(lr[m][0] + (lr[m - 1][0] - lr[m][0]) * f * f, ye(lr[m - 1][0]) + .001, lr[m - 1][1] * f) for f in (1, .9, .5, 0, -.5, -.9, -1)]]; grid(K, roof, M, tuple(T), flip=False, wet=gloss)
    GL = dict(tint=(.030, .036, .044), wet=.95) if not wreck else dict(tint=(.012, .012, .012), wet=0)
    def pane(i0, i1, t0, t1, n=1, out=.005, mat='plate', **q):
        P = []
        for i in np.linspace(i0, i1, n + 1):
            row = []
            for t in (t0, .5, t1): p = G(i, t); a = G(i + .02, t) - G(i - .02, t); b = G(i, t + .02) - G(i, t - .02); nn = np.cross(b, a); nn /= np.linalg.norm(nn); row.append(p + (nn if nn @ (p - (xm, h * .6, 0)) > 0 else -nn) * out)
            P.append(row)
        grid(K, P, mat, q.pop('tint'), flip=False, **q)
    pane(-1.94, 1.94, .05, .93, 4, **GL)
    for s in (1, -1):
        a, b = (3.12, 4.0) if s > 0 else (nL - 4.0, nL - 3.12); pane(a, b, .07, .88, 1, **GL); a, b = (4.0, 5.0) if s > 0 else (nL - 5.0, nL - 4.0); pane(a, b, .04, .92, 1, tint=(.05, .05, .05), wet=.2)
        if not vn: a, b = (5.0, 5.96) if s > 0 else (nL - 5.96, nL - 5.0); pane(a, b, .07, .88, 1, **GL)
    if not vn or rng.random() < .6: pane(8.10, nL - 8.10, .10, .86, 4, **GL)
    # lamps, grille, plates: strips laid on the skin along its outline at a given height
    def ring(x, y):
        q = sec(x); zs, ys = [a[0] for a in q], [a[1] for a in q]; return float(np.interp(y, ys, zs))
    def strip(front, side, inner, y0, y1, tn, wet=.8, out=.010, glow=0):
        X = x1 if front else x0; d = 1 if front else -1; zc = ring(X, (y0 + y1) / 2) * .90; path = [(X - d * side, None), (X - d * side * .55, None), (X - d * side * .22, None), (X, None), (X + d * .022, ring(X, (y0 + y1) / 2) * .968), (X + d * .035, zc), (X + d * .035, inner)]
        for s in (1, -1):
            P = []
            for x, z in path:
                row = [];
                for y in (y0, (y0 + y1) / 2, y1): yy = min(y, belt(x) - .02); zz = z if z is not None else ring(x, yy); e = out * (1 if z is None else 0); row.append((x + (d * out if z is not None else d * out * .5), yy, s * (zz + e)))
                P.append(row)
            grid(K, P, 'plate', tn, flip=(s > 0) == (d > 0) if 0 else s * d > 0, wet=wet)
    f0 = belt(x1 - .05); strip(True, .40, .40, f0 - .175, f0 - .055, (.80, .82, .84) if not wreck else (.05, .05, .05), .9); b0 = belt(x0 + .1); ly = (b0 - .20, b0 - .05) if not vn else (b0 - .46, b0 - .09); strip(False, .20, .42 if not vn else .80, *ly, (.40, .018, .014) if not wreck else (.06, .03, .025), .85)
    X = x1 + .040; bk = dict(kind='vb', skip='k', grid=0, col=False); K.box((X, f0 - .115, 0), (.012, .10, .72), 'plate', tint=(.03, .03, .03), **bk); K.box((X, .37, 0), (.014, .13, 1.0), 'plate', tint=(.028, .028, .028), **bk); K.box((X + .006, .50, 0), (.012, .11, .50), 'plate', tint=(.72, .72, .68) if not wreck else (.1, .1, .1), **bk)
    X = x0 - .040; K.box((X, .62 if not vn else .56, 0), (.012, .11, .50), 'plate', tint=(.72, .70, .55) if not wreck else (.1, .1, .1), **bk); K.box((X, .37, 0), (.014, .12, 1.1), 'plate', tint=(.04, .04, .04), **bk)
    def seam(pts, wd=.011):
        for s in (1, -1):
            P = []
            for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
                n = max(1, int(abs(yb - ya) / .17)); P += [(xa + (xb - xa) * i / n, ya + (yb - ya) * i / n) for i in range(n)]
            P.append(pts[-1]); P = [[(x + e, y, s * (ring(x, y) + .0035)) for e in (-wd / 2, wd / 2)] for x, y in P]; grid(K, P, 'plate', (.025, .025, .025), flip=s < 0)
    ys = lo0 + .10
    if not wreck:
        if vn: seam([(cw - .30, belt(cw) - .02), (cw - .30, .75), (pb + .9, ys)]) if 0 else None; seam([(pb - .02, ys), (pb - .02, belt(0) - .01)]); seam([(1.02, ys), (1.02, belt(1) - .01)]); seam([(-1.0, ys), (-1.0, belt(-1) - .01)])
        else: a = k['fa'] - ar - .06; seam([(a - .02, ys), (a - .02, .62), (cw - .24, belt(cw - .24) - .01)]); seam([(pb, ys), (pb, belt(pb) - .01)]); e = k['ra'] + ar; seam([(e + .16, ys), (e + .10, .44), (e - .06, .76), (pc - .16, belt(pc) - .01)])
        for x in ((pb + .16, pc + .14) if not vn else (pb + .16,)):
            for s in (1, -1): y = belt(x) - .115; K.box((x, y, s * (ring(x, y) + .016)), (.17, .026, .026), 'plate', kind='vb', skip='', grid=0, tint=tuple(T * .8 + .02), col=False, wet=.3)
        for s in (1, -1): K.cbox((cw - .30, belt(cw) + .085, s * (w + .035)), (.12, .13, .19), 'paint', .035, tint=tuple(T), col=False, wet=gloss)
    # wheels in dark arches, floor
    for q in (k['fa'], k['ra']):
        for s in (1, -1):
            a = np.linspace(-.35, math.pi + .35, 9); grid(K, [[(q + ar * math.cos(t), r + ar * math.sin(t), s * z) for z in (half(q) - .03, .46)] for t in a], 'plate', (.022, .022, .022), flip=s > 0); K.quad(*[(q + e * ar * s, y, s * .47) for e, y in ((-1, .12), (1, .12), (1, r + ar), (-1, r + ar))], 'plate', kind='vb', tint=(.018, .018, .018), col=False)
            if not (wreck and rng.random() < .45): wheel(K, (q, r - (.0 if not wreck else .02), s * (half(q) - .115)), s, r, hub=(.44, .45, .47) if not wreck else (.10, .08, .07), n=5 if kind != 'van' else 7)
            else: K.cyl((q, r, s * .5), (q, r, s * (half(q) - .16)), .15, 'rust', 10, tint=(.3, .25, .22))
    K.box((0, lo0 + .10, 0), (x1 - x0 - .5, .16, 2 * w - .30), 'plate', kind='vb', skip='t', grid=1.5, tint=(.03, .03, .03), col=False)
    L = x1 - x0; xc = (x0 + x1) / 2; K.collide((xc, belt(0) / 2 + .08, 0), (L - .1, belt(0) - .16, 2 * w - .04), 'metal'); K.collide(((cw + rb) / 2 - (.16 if not vn else .3), (h + belt(0)) / 2, 0), ((cw - rb) * (.72 if not vn else .86), h - belt(0) + .02, 2 * rw + .10), 'metal')
    if extra == 'taxi': K.cbox((xm + .1, h + .10, 0), (.16, .13, .52), 'plate', .02, tint=(.75, .72, .60), col=False); K.box((xm + .1, h + .015, 0), (.10, .07, .40), 'plate', kind='vb', grid=0, tint=(.05, .05, .05), col=False)
    if extra == 'police':
        K.cbox((xm + .22, h + .085, 0), (.30, .10, 1.12), 'plate', .03, tint=(.07, .07, .08), col=False)
        for s, q in ((1, (.12, .25, 1)), (-1, (1, .10, .08))): K.box((xm + .22, h + .092, s * .33), (.312, .065, .42), 0, kind='emis', skip='kb', grid=0, tint=q, emis=3.2 if lights else .8, col=False, shadow=False)
        for s in (1, -1): P = [[(x, y, s * (ring(x, y) + .004)) for y in (.60, .72)] for x in np.linspace(k['ra'] + ar + .06, k['fa'] - ar - .06, 6)]; grid(K, P, 'plate', (.05, .10, .30), flip=s > 0)
    if wreck: K.decal((0, .05, 0), (6.0, 4.8), 'scorch', alpha=.9); K.pop()
    K.pop()
