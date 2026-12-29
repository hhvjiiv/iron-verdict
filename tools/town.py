"""Reusable civil and industrial architecture on top of the map kit."""
import math, numpy as np
from mapkit import *
from blocks import *
FONT = {}
def glyphs(text, font='BigShoulders-Black'):
    """outline text as triangles, unit cap height, returns (verts xy, tris, width)"""
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    import mapbox_earcut as ec
    if font not in FONT: FONT[font] = TTFont(f'{os.path.dirname(HERE)}/game/ui/fonts/{font}.ttf')
    f = FONT[font]; gs = f.getGlyphSet(); cm = f.getBestCmap(); H = f['OS/2'].sCapHeight or 700; x = 0; V, T = [], []
    for ch in text:
        g = cm.get(ord(ch), '.notdef'); pen = DecomposingRecordingPen(gs); gs[g].draw(pen); cs, cur = [], []
        for op, a in pen.value:
            if op == 'moveTo': cur = [a[0]]
            elif op == 'lineTo': cur.append(a[0])
            elif op == 'qCurveTo':
                pts = list(a); p0 = cur[-1]
                for i in range(len(pts) - 1):
                    c = pts[i]; e = pts[-1] if i == len(pts) - 2 else ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
                    for t in (.5, 1): cur.append(((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * c[0] + t * t * e[0], (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * c[1] + t * t * e[1]))
                    p0 = e
            elif op == 'curveTo':
                p0 = cur[-1]
                for t in (.33, .66, 1): cur.append(tuple((1 - t) ** 3 * p0[k] + 3 * t * (1 - t) ** 2 * a[0][k] + 3 * t * t * (1 - t) * a[1][k] + t ** 3 * a[2][k] for k in (0, 1)))
            elif op in ('closePath', 'endPath') and len(cur) > 2: cs.append(np.array(cur if cur[0] != cur[-1] else cur[:-1], float))
        area = lambda p: .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); outs = [c for c in cs if area(c) < 0]; ins = [c for c in cs if area(c) > 0]
        for o in outs:
            lo, hi = o.min(0), o.max(0); h = [i for i in ins if (i.min(0) >= lo - 1).all() and (i.max(0) <= hi + 1).all()]; r = [o] + h; pts = np.concatenate(r); idx = np.asarray(ec.triangulate_float64(pts, np.cumsum([len(q) for q in r]))).reshape(-1, 3); T.append(idx + sum(len(v) for v in V)); V.append((pts + [x, 0]) / H)
        x += gs[g].width
    if not V: return np.zeros((0, 2)), np.zeros((0, 3), int), 0
    return np.concatenate(V), np.concatenate(T), x / H
def neon(K, text, c, yaw, h, color=(1, .3, .2), power=3.0, back=None, light=None, font='BigShoulders-Black'):
    """glowing sign, centred on c, facing local +z"""
    V, T, w = glyphs(text, font); K.push(c, yaw); p = np.c_[(V[:, 0] - w / 2) * h, (V[:, 1] - .5) * h, np.full(len(V), .06)]; n = np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]); T = np.where((n[:, 2] < 0)[:, None], T[:, ::-1], T)
    K.add(p, np.tile([0, 0, 1.], (len(p), 1)), np.tile([1., 0, 0], (len(p), 1)), p[:, :2], T, 0, kind='emis', tint=color, emis=power, col=False, shadow=False)
    if back: K.box((0, 0, -.01), (w * h + h * .5, h * 1.5, .1), 'plate', kind='vb', tint=back, col=False)
    if light: K.light((0, 0, .7), np.array(color) * light, 7)
    K.pop(); return w * h
def paint(K, text, c, yaw, h, color=(.8, .8, .78), mat='paint', font='BigShoulders-Black'):
    V, T, w = glyphs(text, font); K.push(c, yaw); p = np.c_[(V[:, 0] - w / 2) * h, (V[:, 1] - .5) * h, np.full(len(V), .012)]; n = np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]); T = np.where((n[:, 2] < 0)[:, None], T[:, ::-1], T); K.add(p, np.tile([0, 0, 1.], (len(p), 1)), np.tile([1., 0, 0], (len(p), 1)), p[:, :2], T, mat, kind='vb', tint=color, col=False, shadow=False); K.pop()
def pane(K, x0, y0, x1, y1, z, mat, **k):
    """flat glass. Its corners hide inside the frame where no light arrives, so one point in the open carries the lighting"""
    v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0 + (x1 - x0) * .75, (y0 + y1) / 2, z)]; tl = MATS[mat][1]
    K.add(v, [(0, 0, 1)] * 5, [(1, 0, 0)] * 5, [(a / tl, -b / tl) for a, b, _ in v], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], mat, kind='vb', col=False, **k)
def pane_dark(K, x, y, w, h, z=0, lit=None, tint=(.05, .06, .07), blind=0.0):
    """window glass seen from outside only. blind: share of windows with a half drawn blind behind the glass"""
    q = [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y + h, z), (x - w / 2, y + h, z)]
    if lit: K.add(q, [(0, 0, 1)] * 4, [(1, 0, 0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2), (0, 2, 3)], 0, kind='emis', tint=lit, emis=.62, col=False, shadow=False)
    else: pane(K, x - w / 2, y, x + w / 2, y + h, z, 'plate', tint=tint, wet=.95)
    r = np.random.default_rng(abs(hash((round(x * 7), round(y * 7), round(w * 9), len(K.parts)))) % 2**32)
    if r.random() < blind:
        k = h * r.uniform(.2, .9); q = [(x - w / 2, y + h - k, z + .006), (x + w / 2, y + h - k, z + .006), (x + w / 2, y + h, z + .006), (x - w / 2, y + h, z + .006)]
        if lit: K.add(q, [(0, 0, 1)] * 4, [(1, 0, 0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2), (0, 2, 3)], 0, kind='emis', tint=tuple(np.array(lit) * (.34, .30, .26)), emis=.62, col=False, shadow=False)
        else: pane(K, x - w / 2, y + h - k, x + w / 2, y + h, z + .006, 'smoothwall', tint=tuple(np.array((.40, .38, .34)) * r.uniform(.45, 1)), wet=.45)
def facade(K, a, b, h, mat, tint=(1, 1, 1), fh=3.5, y0=0.0, pitch=2.7, ww=1.35, wh=1.7, lit=.16, frame=(.16, .17, .18), shop=None, cornice='conc', sill=True, col=True, blind=0.0, warm=((1, .62, .28), (1, .72, .40), (.66, .80, 1))):
    """street wall with rows of windows; the face looks right of a->b like K.wall"""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; yaw = math.degrees(math.atan2(-d[1], d[0])); K.push((a[0], y0, a[1]), yaw); K.quad((0, 0, 0), (L, 0, 0), (L, h, 0), (0, h, 0), mat, tint=tint, col=False)
    if col: K.collide((L / 2, min(h, 9) / 2, -.2), (L, min(h, 9), .4), MATS[mat][2])
    n = max(1, int(L // pitch)); fl = int(h // fh)
    for f in range(fl):
        if f == 0 and shop: continue
        for i in range(n):
            x = L * (i + .5) / n; y = f * fh + .95; li = warm[int(K.rng.integers(len(warm)))] if K.rng.random() < lit else None; pane_dark(K, x, y, ww, wh, .012, li, blind=blind)
            K.box((x, y + wh + .04, .05), (ww + .16, .08, .1), 'plate', kind='vb', tint=frame, col=False); K.box((x - ww / 2 - .03, y + wh / 2, .04), (.07, wh, .08), 'plate', kind='vb', tint=frame, col=False); K.box((x + ww / 2 + .03, y + wh / 2, .04), (.07, wh, .08), 'plate', kind='vb', tint=frame, col=False); K.box((x, y + wh / 2, .03), (.05, wh, .05), 'plate', kind='vb', tint=frame, col=False)
            if sill: K.box((x, y - .05, .09), (ww + .3, .1, .2), cornice, kind='vb', col=False)
        if f: K.box((L / 2, f * fh + .12, .05), (L, .22, .12), cornice, kind='vb', tint=tint, col=False)
    if shop:
        m = max(1, int(L // 4.4)); K.box((L / 2, fh - .25, .1), (L, .5, .24), cornice, kind='vb', tint=(.8, .8, .8), col=False)
        for i in range(m):
            x = L * (i + .5) / m; w = L / m - .7; r = K.rng.random()
            if r < .42:  # closed shop: a wide shutter over the window and a narrow one over the door. The scans are centred on their housing
                s = 1 if K.rng.random() < .5 else -1; v = lambda: 'tag' if K.rng.random() < .6 else 'clean'
                K.prop('rollershutter_window_01', (x - s * .66, .58, .162), 0, 1.05, col=None, part=v()); K.prop('rollershutter_door', (x + s * 1.2, .0, .162), 0, 1.05, col=None, part=v()); K.box((x - s * .66, .29, .06), (2.3, .58, .14), cornice, kind='vb', tint=(.62, .62, .62), col=False)
            else: pane_dark(K, x, .55, w, fh - 1.35, .012, (.55, .42, .28) if r > .8 else None); K.box((x, .28, .06), (w + .1, .56, .14), 'plate', kind='vb', tint=frame, col=False); [K.box((x + q * w / 2, (fh - .8) / 2 + .2, .05), (.08, fh - 1.1, .1), 'plate', kind='vb', tint=frame, col=False) for q in (-1, -.33, .33, 1)]
            if K.rng.random() < .6: awning(K, x, fh - .72, w + .3, tint=[(.42, .08, .06), (.08, .16, .28), (.12, .24, .14), (.5, .44, .34)][int(K.rng.integers(4))])
    K.box((L / 2, h + .2, .1), (L + .2, .45, .5), cornice, kind='vb', tint=tint, col=False); K.pop()
def awning(K, x, y, w, d=1.1, tint=(.4, .1, .08)):
    q = [(x - w / 2, y - .42, d), (x + w / 2, y - .42, d), (x + w / 2, y, .06), (x - w / 2, y, .06)]; K.poly(q, 'canvas', tint=tint, kind='vb', dbl=True, col=False); K.poly(q[::-1], 'canvas', tint=tuple(np.array(tint) * .7), kind='vb', col=False); v = [(x - w / 2, y - .60, d + .01), (x + w / 2, y - .60, d + .01), (x + w / 2, y - .42, d + .01), (x - w / 2, y - .42, d + .01)]; K.poly(v, 'canvas', tint=tint, kind='vb', dbl=True, col=False)
    for s in (-1, 1): K.cyl((x + s * w * .48, y - .42, d), (x + s * w * .48, y - .1, .05), .012, 'plate', 5, tint=(.2, .2, .2), caps=False)
def house(K, x0, z0, x1, z1, floors, mat, tint=(1, 1, 1), inner='smoothwall', tint_in=(1, 1, 1), fh=3.2, th=.25, t=.3, base=('conc', .3, .03), stairs=(), floor='tile', roof='bitumen', parapet=.9, roof_hole=None, roof_gap=(), soff='smoothwall', slab_side='conc', tint_fl=(1, 1, 1), top=True):
    """enterable building. floors: list of dicts S/E/N/W -> openings. stairs: list of (floor, x, z, yaw, width, run, rail)"""
    y = 0.0; W = dict(inner=inner, t=t, tint=tint, tint_in=tint_in); tops = []
    K.slab(x0 + .1, z0 + .1, x1 - .1, z1 - .1, .03, .1, floor, tint=tint_fl)
    for i, f in enumerate(floors):
        K.push((0, y, 0)); rect(K, x0, z0, x1, z1, fh, mat, S=f.get('S', ()), E=f.get('E', ()), N=f.get('N', ()), W=f.get('W', ()), base=base if i == 0 else None, cap=False, **W); K.pop()
        y1 = y + fh + th; holes = []
        for q in stairs:
            if q[0] != i: continue
            _, sx, sz, yaw, w, run, rail = q; a = math.radians(yaw); d = (-math.sin(a), -math.cos(a)); K.stairs((sx, y + (.03 if i == 0 else 0), sz), yaw, w, y1 - y - (.03 if i == 0 else 0), run, 'conc', tint=(.95, .95, .95), rail=rail)
            e = (sx + d[0] * (run - .02), sz + d[1] * (run - .02)); s = (sx + d[0] * .25, sz + d[1] * .25); p = (abs(d[1]) * (w / 2 + .06), abs(d[0]) * (w / 2 + .06)); holes.append((min(s[0], e[0]) - p[0], min(s[1], e[1]) - p[1], max(s[0], e[0]) + p[0], max(s[1], e[1]) + p[1]))
            hx = holes[-1]; c = [((hx[0], hx[1]), (hx[2], hx[1])), ((hx[2], hx[1]), (hx[2], hx[3])), ((hx[2], hx[3]), (hx[0], hx[3])), ((hx[0], hx[3]), (hx[0], hx[1]))]
            for u, v in c: # guard every edge except where people step off, and edges already against a wall
                m = ((u[0] + v[0]) / 2, (u[1] + v[1]) / 2); off = (m[0] - (hx[0] + hx[2]) / 2) * d[0] + (m[1] - (hx[1] + hx[3]) / 2) * d[1]; horiz = abs(u[1] - v[1]) < .01
                if off > .3 * run and horiz == (abs(d[1]) > .5): continue
                if min(abs(m[0] - x0), abs(m[0] - x1)) < .55 and not horiz or min(abs(m[1] - z0), abs(m[1] - z1)) < .55 and horiz: continue
                if i < len(floors) - 1 or top: K.railing([u, v], y=y1, tint=DK)
        last = i == len(floors) - 1; o = .12 if not last else .25; K.slab(x0 - o, z0 - o, x1 + o, z1 + o, y1, th, roof if last else floor, soff, slab_side, holes=holes, tint=tint_fl if not last else (1, 1, 1)); tops.append(y1); y = y1
    if parapet:
        K.push((0, y, 0)); g = lambda L, s: [dict(x=q[1], w=q[2], y0=0, y1=parapet, kind='hole', jamb=mat) for q in roof_gap if q[0] == s]; rect(K, x0 - .1, z0 - .1, x1 + .1, z1 + .1, parapet, mat, S=g(0, 'S'), E=g(0, 'E'), N=g(0, 'N'), W=g(0, 'W'), tint=tint, t=.22); K.pop()
    return tops
def lamp_post(K, c, yaw=0, on=True, col=(1, .72, .42), p=7.0, kind='street_lamp_01'):
    K.prop(kind, c, yaw, 1.32, col=None); K.collide((c[0], c[1] + 2.4, c[2]), (.24, 4.8, .24), 'metal')
    if on: h = 5.05; K.light((c[0], c[1] + h - .35, c[2]), np.array(col) * p, 11, 80); K.lathe([(0, 0), (.11, .02), (.13, .10), (.05, .14)], (c[0], c[1] + h - .42, c[2]), 0, 10, kind='emis', tint=col, emis=6.0, shadow=False)
def car(K, c, yaw, tint=(.4, .42, .45), wreck=False, van=False):
    """parked saloon or van. nose toward +x"""
    K.push(c, yaw); T = tint; GL = (.035, .042, .05); H = 1.0 if not van else 1.36
    low = [(-2.12, .34), (2.10, .34), (2.18, .52), (2.14, .74), (1.98, .84), (1.02, .95), (-1.42, .98), (-2.06, .95), (-2.18, .74), (-2.18, .46)] if not van else [(-2.25, .36), (2.25, .36), (2.32, .58), (2.26, .92), (1.72, 1.10), (1.4, 1.16), (-2.25, 1.16), (-2.3, .8)]
    cab = [(-1.62, .96), (1.06, .93), (.38, 1.42), (.18, 1.47), (-.92, 1.47), (-1.12, 1.42)] if not van else [(-2.24, 1.14), (1.62, 1.12), (1.02, 1.86), (.86, 1.92), (-2.14, 1.92), (-2.22, 1.84)]
    K.extrude(low, 1.76, (0, 0, 0), 'paint', bevel=.07, tint=T, sub=.8, smooth=True); K.extrude(cab, 1.50 if not van else 1.66, (0, 0, 0), 'paint', bevel=.10, tint=T, sub=.8, smooth=True)
    zc = .755 if not van else .835; g = lambda p, s, z: K.poly([(x, y, s * z) for x, y in (p if s > 0 else p[::-1])], 'plate', tint=GL, kind='vb', wet=.95, col=False)
    for s in (1, -1):
        if not van: g([(-.02, 1.0), (.86, .99), (.34, 1.37), (.0, 1.38)], s, zc + .002); g([(-1.32, 1.02), (-.10, 1.0), (-.08, 1.38), (-.92, 1.38)], s, zc + .002)
        else: g([(.42, 1.2), (1.42, 1.18), (.95, 1.78), (.42, 1.8)], s, zc + .002); g([(-1.9, 1.24), (.26, 1.22), (.26, 1.78), (-1.9, 1.78)], s, zc + .002) if K.rng.random() < .5 else None
        for x in (1.32, -1.30) if not van else (1.42, -1.36):
            K.lathe([(0, 0), (.37, 0), (.40, .02)], (x, .34, s * .80), 'plate', 18, R=rotX(s * math.pi / 2), tint=(.03, .03, .03), col=None)
            if not (wreck and K.rng.random() < .5): wheel(K, (x, .325, s * .77), .325, .21, hub=(.42, .43, .44) if not wreck else (.1, .09, .08))
        K.box((2.13 if not van else 2.27, .66, s * .62), (.06, .13, .34), 'plate', kind='vb', tint=(.9, .9, .85) if not wreck else (.1, .1, .1), wet=.8, col=False); K.box((-2.15 if not van else -2.27, .74, s * .64), (.06, .15, .28), 'plate', kind='vb', tint=(.55, .03, .02) if not wreck else (.1, .05, .04), wet=.8, col=False)
        K.cbox((.72 if not van else 1.2, 1.02 if not van else 1.3, s * (.95 if not van else 1.0)), (.14, .11, .18), 'plate', .02, tint=(.06, .06, .06), col=False)
    a, b = ((1.03, .955), (.40, 1.40)) if not van else ((1.60, 1.15), (1.05, 1.83)); K.poly([(a[0] + .022, a[1] + .01, .66), (a[0] + .022, a[1] + .01, -.66), (b[0] + .022, b[1] + .01, -.60), (b[0] + .022, b[1] + .01, .60)], 'plate', tint=GL, kind='vb', wet=.95, col=False)
    if not van: K.poly([(-1.60, .99, -.64), (-1.60, .99, .64), (-1.14, 1.41, .58), (-1.14, 1.41, -.58)], 'plate', tint=GL, kind='vb', wet=.95, col=False)
    K.box((2.17 if not van else 2.30, .47, 0), (.05, .16, 1.3), 'plate', kind='vb', tint=(.05, .05, .05), col=False); K.box((-2.19, .52, 0), (.05, .12, .5), 'plate', kind='vb', tint=(.75, .75, .72), col=False)
    K.collide((0, .62, 0), (4.3 if not van else 4.6, .75, 1.76), 'metal'); K.collide((-.28 if not van else -.5, 1.2, 0), (2.2 if not van else 3.4, .52 if not van else 1.4, 1.5), 'metal')
    if wreck: K.decal((0, 0, 0), (5.6, 4.6), 'scorch', alpha=.9)
    K.pop()
def bus(K, c, yaw, tint=(.55, .10, .08), tint2=(.72, .72, .70)):
    """abandoned city bus. both doors are open and the aisle is walkable"""
    K.push(c, yaw); L, W2, y0, H = 10.4, 1.22, .42, 2.95; GL = dict(kind='window', frame=True, fw=.05, sill='plate', sillt=(.1, .1, .1))
    win_ = [dict(x=1.3 + i * 1.62, w=1.45, y0=.85, y1=1.95, **GL) for i in range(6)]; dr = [dict(x=1.0, w=1.05, y0=0, y1=2.1, kind='door'), dict(x=6.3, w=1.15, y0=0, y1=2.1, kind='door')]
    K.push((0, y0, 0)); W = dict(inner='paint', t=.08, tint=tint, tint_in=(.62, .63, .62), cap=False, ends=False, kind='lm'); K.wall((-L / 2, W2), (L / 2, W2), H - y0, 'paint', open_=[dict(x=L - o['x'], **{k: v for k, v in o.items() if k != 'x'}) for o in dr] + [o for o in win_ if all(abs(o['x'] - (L - q['x'])) > 1.25 for q in dr)], **W); K.wall((L / 2, -W2), (-L / 2, -W2), H - y0, 'paint', open_=win_, **W); K.wall((L / 2, W2), (L / 2, -W2), H - y0, 'paint', open_=[dict(x=W2, w=2.0, y0=.8, y1=2.05, **GL)], **W); K.wall((-L / 2, -W2), (-L / 2, W2), H - y0, 'paint', open_=[dict(x=W2, w=1.8, y0=1.1, y1=2.0, **GL)], **W); K.pop()
    K.slab(-L / 2, -W2, L / 2, W2, y0, .14, 'rubber', 'plate', 'plate', tint=(.6, .6, .6), tintb=(.1, .1, .1)); K.slab(-L / 2 - .03, -W2 - .03, L / 2 + .03, W2 + .03, H + .1, .1, 'paint', 'paint', 'paint', tint=tint2, tintb=(.7, .7, .7)); K.cbox((-.8, H + .3, 0), (3.2, .34, 1.7), 'paint', .06, tint=tint2, col=False)
    for s in (1, -1):
        K.box((0, .78, s * (W2 + .05)), (L, .10, .02), 'paint', kind='vb', tint=tint2, col=False)
        for x in (3.3, -2.9): wheel(K, (x, .46, s * (W2 - .16)), .46, .28, hub=(.35, .35, .36))
        K.box((L / 2 + .05, .72, s * .85), (.05, .18, .42), 'plate', kind='vb', tint=(.85, .85, .8), wet=.8, col=False)
    for i in range(5):
        x = -4.1 + i * 1.25
        if abs(x + 1.1) > .8: K.push((x, y0, -.78)); K.cbox((0, .42, 0), (.44, .10, .82), 'canvas', .03, tint=(.12, .16, .3), col=False); K.cbox((-.22, .82, 0), (.09, .78, .82), 'canvas', .03, tint=(.12, .16, .3), col=False); K.cbox((0, .2, 0), (.06, .4, .5), 'plate', .01, tint=DK, col=False); K.collide((-.05, .5, 0), (.5, 1.0, .82), 'fabric'); K.pop()
    for x in (-3.4, -.4, 2.6): K.cyl((x, y0, .34), (x, H, .34), .018, 'plate', 6, tint=(.8, .66, .1), caps=False)
    K.box((L / 2 - .3, y0 + .55, -.5), (.4, 1.0, 1.1), 'plate', kind='vb', tint=(.12, .12, .13)); K.box((L / 2 + .06, H - .22, 0), (.04, .26, 1.7), 'plate', kind='vb', tint=(.02, .02, .02), col=False); neon(K, '47  HARBOUR LOOP', (L / 2 + .05, H - .22, 0), 90, .17, (1, .55, .1), 2.0)
    K.stairs((-L / 2 + L - 1.0 + .0, 0, W2 + .52), 0, 1.0, y0, .5, 'conc', n=2, tint=(.4, .4, .4)) if False else K.box((L / 2 - 1.0, .11, W2 + .28), (1.0, .22, .5), 'conc', tint=(.8, .8, .8)); K.box((L / 2 - 6.3, .11, W2 + .28), (1.1, .22, .5), 'conc', tint=(.8, .8, .8)); K.collide((0, .2, 0), (L, .4, 2 * W2), 'metal'); K.pop()
def curb(K, x0, z0, x1, z1, h=.14, mat='pavement', tint=(.70, .68, .65)): K.slab(x0, z0, x1, z1, h, h, mat, side='conc', tint=tint)
def crossing(K, c, yaw, w=3.4, L=7.0, n=8):
    K.push(c, yaw)
    for i in range(n): K.decal((-L / 2 + L * (i + .5) / n, 0, 0), (L / n * .55, w), 'line_w', alpha=.75)
    K.pop()
def traffic_light(K, c, yaw, arm=3.4, on='red'):
    K.push(c, yaw); K.lathe([(.12, 0), (.12, .5), (.07, .6), (.06, 5.2)], (0, 0, 0), 'plate', 10, tint=(.12, .13, .13)); K.cyl((0, 5.0, 0), (arm, 5.25, 0), .045, 'plate', 8, tint=(.12, .13, .13)); K.collide((0, 2.5, 0), (.2, 5, .2), 'metal')
    for x, y in ((arm - .2, 4.7), (.0, 3.1)):
        K.cbox((x, y, .14), (.30, .86, .2), 'plate', .02, tint=(.03, .03, .03), col=False)
        for i, k in enumerate(('red', 'amber', 'green')):
            q = dict(red=(1, .06, .03), amber=(1, .5, .05), green=(.1, 1, .4))[k]; K.lathe([(0, .012), (.09, .01), (.095, 0)], (x, y + .26 - i * .26, .245), 0 if k == on else 'plate', 10, R=rotX(math.pi / 2), kind='emis' if k == on else 'vb', tint=q if k == on else tuple(np.array(q) * .06), **(dict(emis=5.0, shadow=False) if k == on else {}))
    K.pop()
def scaffold(K, c, yaw, w=2.4, h=2.0, d=1.3, n=2, floors=2, tint=(.55, .56, .58)):
    K.push(c, yaw)
    for i in range(n + 1):
        for z in (-d / 2, d / 2): K.cyl((i * w, 0, z), (i * w, floors * h + 1.0, z), .024, 'plate', 6, tint=tint); K.collide((i * w, floors * h / 2, z), (.08, floors * h, .08), 'metal')
    for f in range(1, floors + 1):
        K.slab(0, -d / 2, n * w, d / 2, f * h, .05, 'planks', 'planks', 'planks', kind='vb')
        for z in (-d / 2, d / 2): K.cyl((0, f * h + .95, z), (n * w, f * h + .95, z), .02, 'plate', 6, tint=tint, caps=False); K.cyl((0, f * h - .1, z), (n * w, f * h - .1, z), .02, 'plate', 6, tint=tint, caps=False)
        for i in range(n): K.cyl((i * w, (f - 1) * h, -d / 2), ((i + 1) * w, f * h, -d / 2), .016, 'plate', 5, tint=tint, caps=False)
    K.pop()
def pipes(K, pts, r=.14, n=2, gap=.42, tint=(.5, .42, .3), mat='rust', axis=(0, 0, 1), flange=3.0):
    ax = np.array(axis, float)
    for i in range(n): p = [tuple(np.array(q, float) + ax * gap * (i - (n - 1) / 2)) for q in pts]; K.tube(p, r, mat, 12, tint=K.jitter(tint, .12), col=False)
def walkway(K, pts, y, w=1.4, tint=(.5, .5, .5), rail=(.75, .55, .12), legs=0.0):
    """grated catwalk along an axis aligned path"""
    for a, b in zip(pts[:-1], pts[1:]):
        x0, x1 = sorted((a[0], b[0])); z0, z1 = sorted((a[1], b[1])); hx, hz = (0, w / 2) if abs(x1 - x0) > abs(z1 - z0) else (w / 2, 0); K.slab(x0 - hx - (w / 2 if hx == 0 and False else 0), z0 - hz, x1 + hx, z1 + hz, y, .08, 'tread', 'plate', 'plate', tint=tint)

def tree(K, p, h=9.0, kind='pine', tint=(1, 1, 1), n=3, col=True):
    """crossed silhouettes with rounded normals plus a solid trunk collider"""
    w = h * (.62 if 'pine' in kind else .95); K.push(p, K.rng.uniform(0, 180)); t = K.jitter(tint, .16)
    if 'leaves' in kind: K.lathe([(h * .028, 0), (h * .018, h * .30), (h * .010, h * .55)], (0, 0, 0), 'planks', 6, tint=(.34, .27, .21), caps=False); y0 = h * .16
    else: K.lathe([(h * .020, 0), (h * .012, h * .4)], (0, 0, 0), 'planks', 5, tint=(.30, .23, .18), caps=False); y0 = 0
    for i in range(n):
        a = math.pi * i / n; d = np.array([math.cos(a), 0, math.sin(a)]) * w / 2; q = [-d + [0, y0, 0], d + [0, y0, 0], d + [0, h, 0], -d + [0, h, 0]]; prt = K.card(q, kind, (1, 1), t, .45, grid=h / 2.2, nrmup=.45); prt['wet'] = .5; prt['uv'] = np.asarray(prt['uv']) * .965 + .0175
    if col: K.collide((0, h * .3, 0), (h * .045, h * .6, h * .045), 'wood')
    K.pop()
