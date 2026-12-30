"""Building fronts seen from the street: recessed windows, brick arches, ledges, pilasters, pipes, shops and roof parts.
Every front is a single mesh, so it takes one piece of the light map. The windows are pictures made by windows.py"""
import json, math, os
import numpy as np
from mapkit import *
HERE = os.path.dirname(os.path.abspath(__file__)); SHEET = json.load(open(f'{HERE}/windows.json')) if os.path.exists(f'{HERE}/windows.json') else {}
STYLE = {  # sheet, how deep the windows sit, unlit pictures, lit pictures (with their glow), arched heads, lintel, sill
    'factory': dict(sheet='win_fac', deep=.24, dark=['arch'], lit=[], arch=.085, lintel=False), 'shed': dict(sheet='win_fac', deep=.20, dark=['tall'], lit=[], arch=0, lintel=True),
    'town': dict(sheet='win_apt', deep=.20, dark=['pair'], lit=['pair_a', 'pair_a', 'pair_b'], arch=0, lintel=True), 'old': dict(sheet='win_apt', deep=.20, dark=['pair'], lit=['pair_a', 'pair_b'], arch=.10, lintel=False),
    'office': dict(sheet='win_mod', deep=.16, dark=['dark', 'dark', 'blind', 'blind2', 'half'], lit=['office', 'office2', 'office', 'curtain', 'lamp'], arch=0, lintel=False),
}
def pic(K, sheet, key, x0, y0, x1, y1, z, tint=(1, 1, 1), glow=0.0, sub=(0, 0, 1, 1), flip=False):
    """one picture as a flat pane. Its corners hide in the recess where no light arrives, so a point in the open carries the lighting"""
    u0, v0, u1, v1 = SHEET[sheet][key][:4]; U = lambda a: u0 + (u1 - u0) * (sub[0] + (sub[2] - sub[0]) * (1 - a if flip else a)); Q = lambda b: v1 + (v0 - v1) * (sub[1] + (sub[3] - sub[1]) * b)
    if sheet not in K.props: K.props.append(sheet)
    c = [(0, 0), (1, 0), (1, 1), (0, 1), (.62, .42)]; K.add([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * b, z) for a, b in c], [(0, 0, 1)] * 5, [(-1 if flip else 1, 0, 0)] * 5, [(U(a), Q(b)) for a, b in c], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], sheet, kind='prop', tint=tint, emis=glow, col=False)
def curve(x0, x1, y1, rise, n=6):
    """points of a flat arch from the left spring to the right one, y1: its top"""
    w = (x1 - x0) / 2; r = (w * w + rise * rise) / (2 * rise); a = math.asin(w / r); t = np.linspace(-a, a, n + 1); cx = (x0 + x1) / 2; return [(cx + r * math.sin(q), y1 - r + r * math.cos(q)) for q in t], (cx, y1 - r), r
def skin(K, L, bands, mat, tint, H, off=0.0, step=9.0, dirt=1.0, kind='lm'):
    """the wall itself. bands: (y0, y1, [(x0, x1, ya, yb, rise)])"""
    tl = MATS[mat][1]; V, C, T, at = [], [], [], {}; rng = np.random.default_rng(int(L * 100) + int(H * 10)); ph = rng.uniform(0, 9, 4); tint = np.asarray(tint, float)
    def vtx(x, y, k=1.0):
        q = (round(x, 3), round(y, 3))
        if q not in at:
            g = 1 + .07 * math.sin(x * .55 + ph[0]) * math.sin(y * .7 + ph[1]) + .05 * math.sin(x * 1.7 + ph[2] + y * .3); g *= 1 - dirt * (.26 * max(0, 1 - y / 1.5) + .12 * max(0, 1 - (H - y) / 1.2)); at[q] = len(V); V.append((x, y, 0)); C.append(tint * g * (1 - dirt * (1 - k)))
        return at[q]
    def tri(*p): T.append([vtx(*q) for q in p])
    def quad(x0, y0, x1, y1, k0=1., k1=1.): a, b, c, d = vtx(x0, y0, k0), vtx(x1, y0, k0), vtx(x1, y1, k1), vtx(x0, y1, k1); T.extend([(a, b, c), (a, c, d)])
    for y0, y1, op in bands:
        xs = sorted({0., L} | {o[0] for o in op} | {o[1] for o in op}); more = [xs[0]]
        for x in xs[1:]: n = max(1, int(math.ceil((x - more[-1]) / step))); more += [more[-1] + (x - more[-1]) * (i + 1) / n for i in range(n)]
        for x0, x1 in zip(more[:-1], more[1:]):
            m = (x0 + x1) / 2; o = next((o for o in op if o[0] < m < o[1]), None)
            if o is None: quad(x0, y0, x1, y1); continue
            _, _, ya, yb, rise = o
            if ya > y0 + 1e-3: quad(x0, y0, x1, ya, 1., .86)
            if rise:
                p, _, _ = curve(x0, x1, yb, rise); h = len(p) // 2
                for i in range(h): tri((x0, y1), p[i], p[i + 1])
                tri((x0, y1), p[h], (x1, y1))
                for i in range(h, len(p) - 1): tri((x1, y1), p[i], p[i + 1])
            elif yb < y1 - 1e-3: quad(x0, yb, x1, y1)
    V = np.array(V, float); K.add(V, np.tile([0, 0, 1.], (len(V), 1)), np.tile([1., 0, 0], (len(V), 1)), np.c_[(V[:, 0] + off) / tl, -V[:, 1] / tl], T, mat, kind=kind, tint=np.array(C), col=False)
def recess(K, x0, ya, x1, yb, d, mat, tint, rise=0.0, bottom=True):
    k = dict(kind='vb', tint=tint, col=False); ys = yb if not rise else curve(x0, x1, yb, rise)[0][0][1]
    K.quad((x0, ya, 0), (x0, ya, -d), (x0, ys, -d), (x0, ys, 0), mat, **k); K.quad((x1, ya, -d), (x1, ya, 0), (x1, ys, 0), (x1, ys, -d), mat, **k)
    if bottom: K.quad((x0, ya, -d), (x0, ya, 0), (x1, ya, 0), (x1, ya, -d), mat, **k)
    if not rise: K.quad((x0, yb, 0), (x0, yb, -d), (x1, yb, -d), (x1, yb, 0), mat, **k); return
    p, c, r = curve(x0, x1, yb, rise)
    for a, b in zip(p[:-1], p[1:]): K.quad((*a, 0), (*a, -d), (*b, -d), (*b, 0), mat, **k)
def voussoirs(K, x0, x1, yb, rise, mat, tint, h=.30, out=.035):
    """bricks standing on end around the arch"""
    p, c, r = curve(x0 - .02, x1 + .02, yb, rise); tl = MATS[mat][1]; V, N, Tn, UV, T = [], [], [], [], []; arc = 0
    for i, (x, y) in enumerate(p):
        d = np.array([x - c[0], y - c[1]]) / r; arc += 0 if not i else math.dist(p[i], p[i - 1])
        for q, z, n in ((0, 0, (-d[0], -d[1], 0)), (0, out, (-d[0], -d[1], 0)), (0, out, (0, 0, 1)), (h, out, (0, 0, 1)), (h, out, (d[0], d[1], 0)), (h, 0, (d[0], d[1], 0))): V.append((x + d[0] * q, y + d[1] * q, z)); N.append(n); Tn.append((d[0], d[1], 0) if n[2] else (0, 0, 1)); UV.append(((q + z * (1 if q else -1)) / tl + .013, arc / tl))
        if i:
            b, a = (i - 1) * 6, i * 6
            for s in (0, 2, 4): T += [(b + s, a + s, a + s + 1), (b + s, a + s + 1, b + s + 1)]
    V, N, T = np.array(V, float), np.array(N, float), np.array(T); f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); bad = (f * N[T[:, 0]]).sum(1) < 0; T[bad] = T[bad][:, ::-1]; K.add(V, N, Tn, UV, T, mat, kind='vb', tint=tint, col=False)
def ledge(K, x0, x1, y, prof, mat, tint=(1, 1, 1), step=4.5, ends=True):
    """a moulding: prof = [(out, up)] from the lower wall line to the upper one"""
    n = max(1, int(round((x1 - x0) / step))); xs = np.linspace(x0, x1, n + 1)
    for (a, h0), (b, h1) in zip(prof[:-1], prof[1:]):
        for u, v in zip(xs[:-1], xs[1:]): K.quad((u, y + h0, a), (v, y + h0, a), (v, y + h1, b), (u, y + h1, b), mat, kind='vb', tint=tint, col=False)
    if ends:
        for x, s in ((x0, 1), (x1, -1)):
            p = [(x, y + h, a) for a, h in prof]; p = p if s > 0 else p[::-1]
            if len(p) > 2: K.poly(p, mat, kind='vb', tint=tint, col=False)
CORNICE = [(0, 0), (.07, .03), (.07, .10), (.13, .14), (.13, .19), (.26, .30), (.26, .42), (0, .46)]; BELT = [(0, 0), (.05, .02), (.05, .11), (.09, .13), (.09, .19), (0, .22)]
def pier(K, x, w, y0, y1, d, mat, tint, off=0.0):
    k = dict(kind='vb', tint=tint, col=False); a, b = x - w / 2, x + w / 2; n = max(1, int(round((y1 - y0) / 4.5))); ys = np.linspace(y0, y1, n + 1)
    for u, v in zip(ys[:-1], ys[1:]): K.quad((a, u, d), (b, u, d), (b, v, d), (a, v, d), mat, **k); K.quad((a, u, 0), (a, u, d), (a, v, d), (a, v, 0), mat, **k); K.quad((b, u, d), (b, u, 0), (b, v, 0), (b, v, d), mat, **k)
def rainpipe(K, x, y0, y1, z=.11, r=.055, tint=(.17, .17, .17)):
    K.tube([(x, y1, z - .10), (x, y1 - .25, z), (x, y0 + .35, z), (x + .02, y0 + .12, z + .12)], r, 'plate', 6, tint=tint, caps=False)
    for y in np.arange(y0 + 1.2, y1 - .5, 3.0): K.box((x, y, z / 2 + .02), (r * 2 + .06, .05, z + .06), 'plate', kind='vb', skip='kt', grid=0, tint=tint, col=False)
    K.box((x, y1 + .02, z - .02), (.24, .20, .20), 'plate', kind='vb', skip='k', grid=0, tint=tint, col=False)
def roofs(K, L, H, mat, tint, rng, kind):
    """what stands on the roof behind the edge"""
    k = dict(kind='vb', col=False); T = lambda t: tuple(np.asarray(t, float) * rng.uniform(.85, 1.1)); x = rng.uniform(1.5, 4)
    while x < L - 1.5:
        z = -rng.uniform(1.6, 3.4); q = rng.random()
        if kind in ('town', 'old') and q < .40:  # chimney with pots
            w, h = rng.uniform(.9, 1.5), rng.uniform(1.6, 2.6); K.box((x, H + h / 2, z), (w, h, .6), mat, skip='b', tint=T(tint), **k); K.box((x, H + h + .05, z), (w + .14, .12, .74), 'conc', tint=(.6, .6, .6), **k); [K.cyl((x + i * .32, H + h + .1, z), (x + i * .32, H + h + .52, z), .10, 'brickf', 6, tint=(.8, .5, .4)) for i in range(-int(w > 1.1), 2)]
        elif q < .55: w = rng.uniform(1.4, 2.4); K.box((x, H + .75, z), (w, 1.1, 1.3), 'corrlight', skip='b', tint=T((.62, .64, .64)), **k); K.box((x, H + 1.36, z), (w * .7, .14, .9), 'plate', tint=(.2, .2, .2), **k); x += w * .4
        elif q < .70: [K.cyl((x + i * .7, H, z), (x + i * .7, H + 1.3 + .3 * i, z), .13, 'corrlight', 8, tint=(.6, .6, .6)) for i in (0, 1)]
        elif q < .86:  # aerial
            h = rng.uniform(2.4, 4.6); K.cyl((x, H - .2, z), (x, H + h, z), .025, 'plate', 5, tint=(.25, .25, .25), caps=False); [K.cyl((x - w, H + h * f, z), (x + w, H + h * f, z), .012, 'plate', 4, tint=(.3, .3, .3), caps=False) for f, w in ((.97, .55), (.90, .7), (.82, .85))]
        elif kind != 'shed': w = rng.uniform(2.6, 3.6); K.box((x, H + 1.25, z - .8), (w, 2.5, 2.4), mat, skip='bk', tint=T(tint), **k); K.box((x, H + 2.55, z - .8), (w + .24, .12, 2.64), 'conc', tint=(.55, .55, .55), **k); x += w * .4
        x += rng.uniform(3.2, 7.5)
def front(K, a, b, h, mat, tint=(1, 1, 1), fh=3.5, y0=0.0, pitch=2.7, ww=1.68, wh=1.7, sill=.95, lit=.16, style='town', shop=None, trim='conc', trimt=(.62, .60, .56), col=True, piers=0, pipes=True, ac=0.0, roof=True, belt=True, doors=(), glow=.85, ground=None, body=7.0):
    """street front from a to b (x, z), its face looks right of a->b like K.wall. shop: glass and shutters on the ground floor.
    piers: a pilaster every so many windows. doors: positions along the wall. ground: material of the ground floor"""
    a, b = np.asarray(a, float), np.asarray(b, float); L = float(np.linalg.norm(b - a)); d = (b - a) / L; S = STYLE[style]; rng = np.random.default_rng(int(abs(a[0] * 7 + a[1] * 13 + b[0] * 3 + h * 11)) + 5); sh, dp = S['sheet'], S['deep']; far = K.far
    K.push((a[0], y0, a[1]), math.degrees(math.atan2(-d[1], d[0]))); n = max(1, int(L // pitch)); fl = max(1, int((h + .3) // fh)); X = [L * (i + .5) / n for i in range(n)]; bands, wins = [], []; tint = np.asarray(tint, float); y = 0.0
    dark = lambda q: tuple(np.asarray(q, float) * rng.uniform(.9, 1.08))
    if col: K.collide((L / 2, min(h, 9) / 2, -.25), (L, min(h, 9), .5), MATS[mat][2])
    for f in range(fl):
        t = min(h, y + fh) if f < fl - 1 else h; op = []
        if f == 0 and shop:
            m = max(1, int(L // 4.6)); w = L / m - .95; op = [(L * (i + .5) / m - w / 2, L * (i + .5) / m + w / 2, .0, fh - .95, 0) for i in range(m)]; shops = op
        else:
            for x in X:
                dr = f == 0 and any(abs(x - q) < pitch * .5 for q in doors); w = ww if not dr else (1.9 if ww > 1.5 else 1.3); ya, yb = (0.0, 2.5) if dr else (y + sill, y + sill + wh); op.append((x - w / 2, x + w / 2, ya, yb, 0 if dr else S['arch'] * wh)); wins.append((x, ya, w, yb, op[-1][4], dr, f))
        bands.append((y, t, op)); y = t
    if ground and len(bands) > 1: skin(K, L, bands[:1], ground, (1, 1, 1), 99, step=6); skin(K, L, bands[1:], mat, tint, h)
    else: skin(K, L, bands, mat, tint, h)
    # the body behind the front: keeps the sun out of the recesses and closes the sides and the roof
    K.quad((0, 0, -dp - .16), (L, 0, -dp - .16), (L, h, -dp - .16), (0, h, -dp - .16), 'plate', kind='vb', tint=(.03, .03, .03), col=False, dbl=True)
    if shop: K.quad((0, 0, -.32), (L, 0, -.32), (L, fh, -.32), (0, fh, -.32), 'plate', kind='vb', tint=(.03, .03, .03), col=False, dbl=True)
    for x, s in ((0, 1), (L, -1)): q = [(x, 0, -body), (x, 0, 0), (x, h, 0), (x, h, -body)]; K.poly(q if s > 0 else q[::-1], mat, kind='lm', tint=tuple(tint * .95), col=False)
    K.quad((0, h, -.3), (L, h, -.3), (L, h, -body), (0, h, -body), 'bitumen' if 'bitumen' in MATS else 'conc', kind='vb', tint=(.8, .8, .8), col=False); K.quad((L, 0, -body), (0, 0, -body), (0, h, -body), (L, h, -body), mat, kind='vb', tint=tuple(tint * .9), col=False)
    for x, ya, w, yb, rise, dr, f in wins:
        x0, x1 = x - w / 2, x + w / 2; m = ground if ground and f == 0 else mat; tt = tuple(tint * .92) if m == mat else (.92,) * 3; recess(K, x0, ya, x1, yb, dp, m, tt, rise, bottom=not dr and ya < 6)
        if dr: q = ('win_apt', 'door2' if w > 1.5 else 'door1') if sh != 'win_fac' else ('win_fac', 'door2' if w > 1.5 else 'door1'); pic(K, *q, x0, ya, x1, yb, -dp, flip=rng.random() < .5); K.box((x, yb + .13, .06), (w + .4, .22, .16), trim, kind='vb', skip='k', grid=0, tint=trimt, col=False); K.box((x, .06, .16), (w + .3, .12, .36), 'conc', kind='vb', skip='kb', grid=0, tint=(.7, .7, .7), col=False); continue
        on = rng.random() < lit and S['lit']; ks = S['lit'] if on else S['dark']; key = ks[int(rng.integers(len(ks)))]; pic(K, sh, key, x0, ya, x1, yb, -dp, tint=dark((1, 1, 1)), glow=glow * rng.uniform(.6, 1.1) if on else 0, flip=rng.random() < .5)
        K.box((x, ya - .045, .04), (w + .22, .10, .24), trim, kind='vb', skip='k' if ya < 5 else 'kt', grid=0, tint=trimt, col=False)
        if rise: voussoirs(K, x0, x1, yb, rise, mat, tuple(tint * (.86, .82, .80)))
        elif S['lintel']: K.box((x, yb + .10, .0), (w + .30, .20, .10), trim, kind='vb', skip='kt' if ya > 5 else 'k', grid=0, tint=trimt, col=False)
        if ac and rng.random() < ac and f: K.prop('exterior_aircon_unit', (x + w / 2 + .42, ya - .25, .22), 0, 1.0, col=None, part='rust' if rng.random() < .5 else 'clean')
    if shop:
        k = dict(kind='vb', col=False, grid=0)
        for x0, x1, ya, yb, _ in shops:
            x, w = (x0 + x1) / 2, x1 - x0; m = ground or mat; recess(K, x0, ya, x1, yb, .30, m, tuple(tint * .9) if m == mat else (.9,) * 3, bottom=False); r = rng.random(); fr = [(.10, .16, .12), (.20, .07, .06), (.10, .12, .20), (.14, .14, .14), (.30, .22, .12)][int(rng.integers(5))]; dw = 1.05; sd = 1 if rng.random() < .5 else -1; dx0, dx1 = (x1 - dw, x1) if sd > 0 else (x0, x0 + dw); gx0, gx1 = (x0, x1 - dw) if sd > 0 else (x0 + dw, x1)
            pic(K, 'win_apt', 'door1', dx0, 0, dx1, 2.45, -.30, tint=tuple(np.array(fr) * 6)); K.box(((dx0 + dx1) / 2, (2.45 + yb) / 2, -.27), (dw, yb - 2.45, .06), 'plate', skip='kb', tint=fr, **k)
            if r < .40: pic(K, 'win_fac', 'shutter', gx0, .0, gx1, yb, -.24, tint=dark([(.62, .64, .66), (.40, .46, .42), (.52, .40, .34)][int(rng.integers(3))]), sub=(0, 0, min(1, (gx1 - gx0) / 3.08), 1))
            else: pic(K, 'win_mod', 'shop0' if rng.random() < .5 else 'shop1', gx0, .55, gx1, yb, -.24, glow=.95 if r < .82 else 0, tint=(1, 1, 1) if r < .82 else (.22, .24, .27)); K.box(((gx0 + gx1) / 2, .275, -.17), (gx1 - gx0, .55, .26), 'plate', skip='kb', tint=fr, **k)
            K.box((x, yb + .20, .10), (w + .44, .62, .22), 'plate', skip='k', tint=fr, **k); ledge(K, x - w / 2 - .22, x + w / 2 + .22, yb + .50, [(.2, 0), (.30, .05), (.30, .12), (0, .16)], trim, trimt)
            if rng.random() < .42: awn(K, x, yb - .08, w + .1, tint=[(.42, .08, .06), (.08, .16, .28), (.12, .24, .14), (.5, .44, .34)][int(rng.integers(4))])
    if belt:
        for f in range(1, fl):
            if f == 1 or style in ('town', 'old') and f == fl - 1: ledge(K, 0, L, f * fh - .02, BELT, trim, trimt, ends=False)
    if piers:
        for i in range(0, n + 1, piers): x = min(max(L * i / n, .32), L - .32); pier(K, x, .62, 0 if not shop else fh - .1, h, .14, mat, tuple(tint * .96))
    ledge(K, 0, L, h - .02, CORNICE, trim, trimt); K.quad((0, h + .44, 0), (L, h + .44, 0), (L, h + .44, -.35), (0, h + .44, -.35), trim, kind='vb', tint=trimt, col=False)
    if pipes:
        for i in range(max(1, int(L // 16))): x = L * (i + .5) / max(1, int(L // 16)); g = L / n; x = round(x / g) * g + (.42 if piers else 0); rainpipe(K, min(max(x, .5), L - .5), fh if shop else 0, h - .1)
    if roof: roofs(K, L, h + .40, mat, tint, rng, style)
    K.pop()
def awn(K, x, y, w, d=1.1, tint=(.4, .1, .08)):
    import town; town.awning(K, x, y, w, d, tint)
