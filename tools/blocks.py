"""Reusable assemblies built from map kit primitives."""
import math
import numpy as np
from mapkit import *
DK, STEEL, YEL = (.30, .31, .33), (.55, .56, .57), (.75, .55, .12)
BLK = (.035, .037, .04)

def loft(K, secs, mat, segs=20, axis='x', p=2.6, **k):
    """hull through superellipse sections (s, cy, cz, half width z, half height y)"""
    V, N, T, UV, tri = [], [], [], [], []; tl = MATS[mat][1]; a = np.linspace(0, 2 * math.pi, segs + 1); pr = k.pop('power', p); L = 0; prev = None
    se = lambda q, e: np.sign(q) * np.abs(q) ** (2 / e)
    for s, cy, cz, hw, hh in secs:
        ring = np.stack([np.full(len(a), s), cy + hh * se(np.sin(a), pr), cz + hw * se(np.cos(a), pr)], 1); V.append(ring)
        if prev is not None: L += abs(s - prev)
        prev = s; per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]; UV.append(np.c_[np.full(len(a), L / tl), per / tl])
    V = np.concatenate(V); UV = np.concatenate(UV); m = segs + 1
    for i in range(len(secs) - 1):
        for j in range(segs): q = i * m + j; tri += [(q, q + 1, q + m + 1), (q, q + m + 1, q + m)]
    tri = np.array(tri); fn = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]); c = V[tri].mean(1); cen = np.array([[s, cy, cz] for s, cy, cz, *_ in secs]); ci = np.repeat(np.arange(len(secs) - 1), segs * 2); out = c - (cen[ci] + cen[ci + 1]) / 2; bad = np.einsum('ij,ij->i', fn, out) < 0; tri[bad] = tri[bad][:, ::-1]
    N, _ = smooth_nt(V, tri)
    for i in range(len(secs)): q = N[i * m] + N[i * m + segs]; q = q / max(1e-9, np.linalg.norm(q)); N[i * m] = N[i * m + segs] = q
    T = np.tile([1., 0, 0], (len(V), 1)); T -= N * np.einsum('ij,ij->i', T, N)[:, None]; T /= np.maximum(1e-6, np.linalg.norm(T, axis=1))[:, None]; T[np.linalg.norm(T, axis=1) < .5] = [0, 0, 1]
    return K.add(V, N, T, UV, tri, mat, kind='vb', col=False, **k)

def wheel(K, c, r, w, hub=(.3, .3, .3), axis_yaw=0, tint=(1, 1, 1)):
    R = rotX(math.pi / 2); h = w / 2
    K.push(c, axis_yaw, None)
    K.lathe([(r * .55, -h), (r * .9, -h), (r, -h * .7), (r, h * .7), (r * .9, h), (r * .55, h)], (0, 0, 0), 'rubber', 20, R=R, tint=(.32, .32, .33), caps=False)
    K.lathe([(.0, -h * .35), (r * .3, -h * .35), (r * .5, -h * .8), (r * .57, -h * .95)], (0, 0, 0), 'plate', 16, R=R, tint=hub, caps=False, smooth=False)
    K.lathe([(r * .57, h * .95), (r * .5, h * .8), (r * .3, h * .35), (.0, h * .35)], (0, 0, 0), 'plate', 16, R=R, tint=hub, caps=False, smooth=False)
    for i in range(6): a = i * math.pi / 3; K.cbox((math.cos(a) * r * .22, math.sin(a) * r * .22, h * .38), (.05, .05, .04), 'plate', .008, tint=(.2, .2, .2), col=False, detail=True); K.cbox((math.cos(a) * r * .22, math.sin(a) * r * .22, -h * .38), (.05, .05, .04), 'plate', .008, tint=(.2, .2, .2), col=False, detail=True)
    K.pop()

def truck(K, c, yaw, tint, canvas=(1, .9, .7)):
    """6x6 cargo truck, nose toward +x"""
    K.push(c, yaw); t2 = tuple(np.array(tint) * .8); M = 'paint'
    for z in (.42, -.42): K.cbox((-.2, .78, z), (6.6, .2, .1), 'plate', .015, tint=DK, col=False)
    prof = [(1.75, .72), (3.42, .72), (3.46, 1.42), (3.38, 1.58), (2.55, 1.72), (2.22, 2.56), (2.02, 2.66), (1.0, 2.66), (.92, 2.58), (.92, .72)]
    K.extrude(prof, 2.26, (0, 0, 0), M, bevel=.05, tint=tint, smooth=True)
    K.quad((2.50, 1.80, .98), (2.50, 1.80, -.98), (2.245, 2.50, -.98), (2.245, 2.50, .98), 'plate', tint=BLK, kind='vb', wet=1.0, col=False)
    K.quad((2.53, 1.79, .98), (2.53, 1.79, -.98), (2.265, 2.51, -.98), (2.265, 2.51, .98), 'plate', tint=BLK, kind='vb', wet=1.0, col=False)
    K.cbox((2.4, 2.15, 0), (.06, .75, .05), M, .01, R=rotZ(.36), tint=tint, col=False)
    for s in (1, -1):
        z = s * 1.135
        p = [(1.12, 1.82, z), (2.05, 1.82, z), (1.93, 2.45, z), (1.12, 2.45, z)]; K.poly(p if s > 0 else p[::-1], 'plate', tint=BLK, kind='vb', wet=1.0, col=False)
        K.cbox((1.55, 1.25, z), (1.0, .95, .03), M, .012, tint=tint, col=False); K.cbox((1.95, 1.55, z + s * .03), (.14, .03, .03), 'plate', .008, tint=DK, col=False, detail=True)
        K.cbox((2.72, .62 + .56, s * 1.02), (1.36, .08, .5), M, .03, tint=t2, col=False); K.cbox((2.02, .9, s * 1.05), (.1, .6, .42), M, .03, R=rotZ(-.25), tint=t2, col=False); K.cbox((3.42, .95, s * 1.02), (.1, .5, .46), M, .03, R=rotZ(.18), tint=t2, col=False)
        K.lathe([(0, 0), (.12, .0), (.13, .05), (.10, .07)], (3.47, 1.12, s * .82), 'plate', 14, R=rotZ(-math.pi / 2), tint=(.9, .9, .85), wet=1.0); K.cbox((1.35, .5, s * 1.0), (.5, .05, .28), 'tread', .01, tint=(.35, .35, .35), col=False)
        K.tube([(2.3, 1.95, s * 1.14), (2.42, 2.05, s * 1.34), (2.42, 2.35, s * 1.34)], .014, 'plate', 6, tint=DK); K.cbox((2.42, 2.2, s * 1.36), (.05, .34, .2), 'plate', .02, tint=DK, col=False)
    for i in range(6): K.cbox((3.47, 1.12, -.45 + i * .18), (.04, .5, .07), 'plate', .01, tint=(.15, .15, .15), col=False)
    K.cbox((3.62, .66, 0), (.16, .26, 2.36), 'plate', .03, tint=DK, col=False)
    for s in (.7, -.7): K.tube([(3.7, .62, s - .05), (3.78, .62, s), (3.7, .62, s + .05)], .02, 'plate', 6, tint=(.6, .15, .1))
    K.cbox((-1.35, 1.12, 0), (4.3, .1, 2.36), 'planks', .015, tint=(.8, .75, .7), col=False)
    for s in (1, -1):
        for y in (1.3, 1.52, 1.74): K.cbox((-1.35, y, s * 1.16), (4.3, .17, .035), 'planks', .01, tint=tuple(np.array(tint) * 1.3), col=False)
        for x in (-3.4, -2.4, -1.35, -.3, .72): K.cbox((x, 1.48, s * 1.19), (.07, .8, .05), 'plate', .008, tint=DK, col=False)
    for x in (-3.5,): 
        for y in (1.3, 1.52, 1.74): K.cbox((x, y, 0), (.035, .17, 2.3), 'planks', .01, tint=tuple(np.array(tint) * 1.3), col=False)
    a = np.linspace(0, math.pi, 13); arc = [(1.17 * math.cos(q) * (1 if abs(math.cos(q)) < .9 else 1), 1.84 + .98 * math.sin(q) ** .62) for q in a]
    V, N, UV, T, tri = [], [], [], [], []; nx = 9
    for i in range(nx + 1):
        x = .8 - i * 4.32 / nx; sg = .045 * math.sin(math.pi * ((i * 4 / nx) % 1))
        for j, (z, y) in enumerate(arc): V.append((x, y - sg * math.sin(a[j]), z * (1 - sg * .2))); UV.append((x / .9, j * .3 / .9))
    m = len(arc)
    for i in range(nx):
        for j in range(m - 1): q = i * m + j; tri += [(q, q + 1, q + m + 1), (q, q + m + 1, q + m)]
    V = np.array(V); tri = np.array(tri); fn = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]); cc = V[tri].mean(1) - np.array([0, 1.8, 0]); cc[:, 0] = 0; bad = np.einsum('ij,ij->i', fn, cc) < 0; tri[bad] = tri[bad][:, ::-1]; n, t = smooth_nt(V, tri); K.add(V, n, t, UV, tri, 'canvas', kind='vb', tint=canvas, col=False)
    for x, sg in ((.8, 1), (-3.52, -1)):
        pts = [(x, y, z) for z, y in arc] ; b = [(x, 1.84, -1.17), (x, 1.84, 1.17)]; f = pts if sg < 0 else pts[::-1]
        if sg > 0: K.poly(f, 'canvas', kind='vb', tint=canvas, col=False)
        else: K.poly(f, 'canvas', kind='vb', tint=tuple(np.array(canvas) * .35), col=False)
    for x in (2.72, -1.6, -2.75):
        for s in (1, -1): wheel(K, (x, .52, s * .98), .52, .34, hub=t2)
        K.cyl((x, .52, -.9), (x, .52, .9), .07, 'plate', 8, tint=DK)
    K.cbox((.25, .72, .95), (.9, .5, .45), 'plate', .06, tint=t2, col=False); K.cbox((.3, .72, -.95), (.7, .42, .42), 'plate', .03, tint=t2, col=False); K.tube([(.98, .9, -1.05), (.98, 2.9, -1.05), (.9, 3.02, -1.05)], .05, 'rust' if 'rust' in K.layers else 'plate', 8, tint=(.35, .3, .28))
    K.collide((-1.35, 1.75, 0), (4.4, 2.1, 2.4), 'metal'); K.collide((2.2, 1.6, 0), (2.6, 2.1, 2.3), 'metal'); K.collide((-2.2, .55, 0), (2.3, .9, 2.2), 'rubber'); K.collide((2.7, .55, 0), (1.2, 1.0, 2.2), 'rubber'); K.collide((3.45, 1.0, 0), (.5, 1.1, 2.3), 'metal')
    K.pop()

def jeep(K, c, yaw, tint, gun=True):
    """armoured 4x4, nose toward +x"""
    K.push(c, yaw); t2 = tuple(np.array(tint) * .78); M = 'paint'
    K.extrude([(-2.25, .62), (2.2, .62), (2.3, .78), (2.28, 1.06), (1.05, 1.24), (.98, 1.26), (-2.25, 1.26), (-2.32, 1.1)], 2.06, (0, 0, 0), M, bevel=.05, tint=tint)
    K.extrude([(-1.62, 1.24), (.92, 1.24), (.46, 1.80), (.36, 1.86), (-1.5, 1.86), (-1.6, 1.78)], 1.84, (0, 0, 0), M, bevel=.045, tint=tint)
    n = nrm((.56, .46, 0)); up = nrm((-.46, .56, 0))
    for s in (.44, -.44):
        c0 = np.array([.70, 1.535, s]) + n * .012; a = np.array([0, 0, -.39]); b = up * .27
        K.poly([c0 - a - b, c0 + a - b, c0 + a + b, c0 - a + b], M, tint=BLK, kind='vb', wet=1.0, col=False)
    for s in (1, -1):
        z = s * .932
        for x0, x1 in ((-.42, .42), (-1.42, -.55)):
            p = [(x0, 1.34, z), (x1, 1.34, z), (x1 - (.3 if x0 > -.5 else 0), 1.74, z), (x0, 1.74, z)]; K.poly(p if s > 0 else p[::-1], M, tint=BLK, kind='vb', wet=1.0, col=False)
        for x in (.02, -.98): K.cbox((x, .98, s * 1.04), (.92, .56, .05), M, .02, tint=tint, col=False); K.cbox((x - .32, 1.1, s * 1.08), (.14, .035, .03), M, .008, tint=DK, col=False, detail=True)
        for x in (1.42, -1.55): K.cbox((x, 1.02, s * 1.02), (1.05, .07, .3), M, .03, tint=t2, col=False)
        K.cbox((-.45, .56, s * 1.02), (1.5, .06, .14), M, .02, tint=DK, col=False); K.tube([(.72, 1.3, s * .95), (.8, 1.36, s * 1.12), (.8, 1.58, s * 1.12)], .012, M, 6, tint=DK); K.cbox((.8, 1.47, s * 1.15), (.04, .24, .16), M, .015, tint=DK, col=False)
        K.lathe([(0, 0), (.085, 0), (.09, .04), (.07, .055)], (2.29, .93, s * .78), M, 12, R=rotZ(-math.pi / 2), tint=(.9, .9, .85), wet=1.0)
        for x in (1.42, -1.55): wheel(K, (x, .46, s * .92), .46, .32, hub=t2)
    for i in range(7): K.cbox((2.3, .92, -.42 + i * .14), (.04, .26, .05), M, .01, tint=(.12, .12, .12), col=False)
    K.cbox((2.42, .66, 0), (.14, .2, 2.0), M, .03, tint=DK, col=False); K.tube([(2.45, .7, -.6), (2.5, 1.1, -.6), (2.5, 1.1, .6), (2.45, .7, .6)], .03, M, 8, tint=DK); K.tube([(-2.1, 1.25, .8), (-2.1, 3.2, .85)], .008, M, 5, tint=BLK); K.cbox((1.6, 1.17, 0), (.8, .03, .9), M, .012, R=rotZ(-.13), tint=t2, col=False)
    K.push((-2.45, 1.0, .2)); K.pop(); wheel(K, (-2.45, 1.0, .2), .43, .26, hub=t2, axis_yaw=90)
    if gun:
        K.lathe([(.46, 0), (.46, .1), (.4, .12)], (-.55, 1.86, 0), M, 20, tint=t2); K.cbox((-.2, 2.12, .3), (.05, .42, .5), M, .015, tint=t2, col=False); K.cbox((-.2, 2.12, -.3), (.05, .42, .5), M, .015, tint=t2, col=False); K.cbox((-.4, 2.16, 0), (.62, .13, .1), M, .02, tint=(.1, .1, .1), col=False); K.cyl((-.1, 2.17, 0), (.75, 2.17, 0), .02, M, 8, tint=(.09, .09, .09)); K.cbox((-.35, 2.08, .16), (.2, .18, .16), M, .015, tint=(.3, .32, .22), col=False); K.cyl((-.5, 1.95, 0), (-.5, 2.12, 0), .035, M, 8, tint=DK)
    K.collide((0, .92, 0), (4.7, .85, 2.1), 'metal'); K.collide((-.45, 1.5, 0), (2.3, .75, 1.86), 'metal')
    K.pop()

def helicopter(K, c, yaw, tint, rotor=20):
    """transport helicopter, nose toward +x"""
    K.push(c, yaw); M = 'paint'; t2 = tuple(np.array(tint) * .72)
    loft(K, [(4.35, 1.28, 0, .05, .05), (4.25, 1.28, 0, .34, .3), (3.9, 1.32, 0, .66, .55), (3.3, 1.45, 0, .92, .8), (2.7, 1.62, 0, 1.06, 1.0), (1.9, 1.68, 0, 1.13, 1.08), (-1.2, 1.68, 0, 1.13, 1.08), (-2.0, 1.78, 0, 1.0, .95), (-2.9, 1.98, 0, .66, .68), (-3.6, 2.1, 0, .42, .48), (-7.2, 2.42, 0, .22, .27), (-8.3, 2.55, 0, .14, .2)], M, 24, power=3.4, tint=tint)
    loft(K, [(1.9, 2.86, 0, .05, .05), (1.75, 2.86, 0, .5, .2), (1.2, 2.95, 0, .72, .34), (-.9, 2.95, 0, .72, .34), (-2.4, 2.75, 0, .3, .28), (-3.0, 2.6, 0, .08, .1)], M, 18, power=3.0, tint=t2)
    for s in (1, -1):
        loft(K, [(1.35, 2.92, s * .78, .05, .05), (1.32, 2.92, s * .78, .24, .24), (.2, 2.95, s * .8, .3, .29), (-1.3, 2.9, s * .8, .27, .27), (-1.9, 2.86, s * .82, .2, .2)], M, 14, tint=t2, power=2.2); K.lathe([(0, 0), (.17, 0)], (1.34, 2.92, s * .78), M, 14, R=rotZ(-math.pi / 2), tint=BLK); K.lathe([(0, 0), (.17, .0)], (-1.905, 2.86, s * .82), M, 14, R=rotZ(math.pi / 2), tint=(.05, .045, .04))
        # cockpit side window, cabin door opening (dark), windows
        def pan(x0, y0, x1, y1, z, tn, wet=1.0, x0t=None, x1t=None):
            p = [(x0, y0, s * z), (x1, y0, s * z), (x1t if x1t is not None else x1, y1, s * z), (x0t if x0t is not None else x0, y1, s * z)]; K.poly(p if s > 0 else p[::-1], M, tint=tn, kind='vb', wet=wet, col=False)
        pan(1.95, 1.75, 2.95, 2.45, 1.135, BLK, 1.0, 2.05, 2.6); pan(-.55, .98, 1.05, 2.42, 1.142, (.02, .02, .022), .2); K.cbox((-1.45, 1.7, s * 1.17), (1.55, 1.5, .05), M, .03, tint=tint, col=False)
        for x in (-1.85, -1.1): pan(x - .22, 1.85, x + .22, 2.3, 1.2, BLK)
        K.cbox((.25, 2.5, s * 1.17), (3.4, .05, .06), M, .015, tint=DK, col=False); K.tube([(1.5, 1.0, s * .9), (1.55, .75, s * 1.35), (1.5, .42, s * 1.42)], .06, M, 8, tint=t2); K.tube([(1.0, 1.9, s * 1.12), (1.5, .75, s * 1.36)], .035, M, 6, tint=t2); wheel(K, (1.5, .34, s * 1.46), .34, .22, hub=DK); K.cbox((-.1, .78, s * 1.18), (2.6, .05, .2), 'tread', .01, tint=(.3, .3, .3), col=False)
        K.cbox((-7.7, 2.5, s * .85), (.72, .05, 1.4), M, .02, tint=tint, col=False)
    # windscreen panels
    for s in (1, -1):
        for a, b, c_, d in (((3.62, 1.72, .12), (3.12, 1.86, .86), (2.62, 2.5, .78), (2.86, 2.52, .10)),):
            q = [np.array(p) * [1, 1, s] + np.array([.05, .03, .02 * s]) for p in (a, b, c_, d)]; nn = np.cross(q[1] - q[0], q[2] - q[0]); q = q if nn[0] > 0 else q[::-1]; K.poly(q, M, tint=BLK, kind='vb', wet=1.0, col=False)
    K.extrude([(-8.7, 2.4), (-7.6, 2.4), (-8.35, 4.05), (-8.95, 4.05)], .14, (0, 0, 0), M, bevel=.03, tint=tint); K.lathe([(0, 0), (.12, 0), (.12, .16), (0, .2)], (-8.55, 3.85, .08), M, 12, R=rotX(math.pi / 2), tint=DK)
    for i in range(4): a = i * math.pi / 2 + .4; K.cbox((-8.55 + math.cos(a) * .68, 3.85 + math.sin(a) * .68, .24), (1.25, .15, .025), M, .01, R=rotZ(a), tint=(.12, .12, .12), col=False)
    K.lathe([(.16, 3.2), (.13, 3.75), (.3, 3.78), (.32, 3.9), (.12, 3.98), (0, 4.0)], (0, 0, 0), M, 16, tint=DK)
    for i in range(4):
        a = math.radians(rotor + 90 * i); d = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-d[2], 0, d[0]]); pr = []; n = 9
        V = [d * (.3 + 7.6 * q) + np.array([0, 3.86 - .55 * q ** 2.0, 0]) + s * w * (.12 if q < .08 else .27) for q in np.linspace(0, 1, n) for w in (1, -1)]; V = np.array(V); tr = []
        for j in range(n - 1): q = j * 2; tr += [(q, q + 1, q + 3), (q, q + 3, q + 2)]
        N, T = smooth_nt(V, tr); sg = 1 if N[0][1] > 0 else -1; tr = np.array(tr); tr = tr if sg > 0 else tr[:, ::-1]; N = N * sg; UV = np.c_[np.repeat(np.linspace(0, 3, n), 2), np.tile([0, .2], n)]; K.add(V, N, T, UV, tr, M, kind='vb', tint=(.14, .14, .14), col=False); K.add(V - N * .035, -N, T, UV, tr[:, ::-1], M, kind='vb', tint=(.10, .10, .10), col=False)
    K.tube([(-6.6, 2.2, 0), (-6.7, .5, 0)], .05, M, 8, tint=t2); wheel(K, (-6.7, .26, 0), .26, .16, hub=DK); K.cbox((3.7, .82, 0), (.4, .3, .4), M, .08, tint=BLK, col=False, wet=.6)
    K.decal((0, 0, 0), (1, 1), 'oil', alpha=0) if False else None
    K.collide((.8, 1.65, 0), (5.6, 2.2, 2.4), 'metal'); K.collide((-4.8, 2.2, 0), (5.6, .9, .8), 'metal'); K.collide((3.7, 1.35, 0), (1.2, 1.2, 1.7), 'metal'); K.collide((0, 3.0, 0), (3.6, .8, 2.0), 'metal'); K.collide((-8.3, 3.2, 0), (1.0, 1.7, .2), 'metal'); K.collide((1.5, .4, 0), (.8, .8, 3.0), 'rubber')
    K.pop()

def big_crate(K, c, yaw, s=(1.2, 1.1, 1.2), tint=(1, 1, 1), mat='planks'):
    K.push(c, yaw); x, y, z = s; b = .09; K.box((0, y / 2, 0), (x - .05, y - .05, z - .05), mat, kind='vb', grid=.42, tint=tint, col=False); t = tuple(np.array(tint) * .86)
    for sx in (1, -1):
        for sz in (1, -1): K.cbox((sx * (x / 2 - b / 2), y / 2, sz * (z / 2 - b / 2)), (b, y, b), mat, .008, tint=t, col=False, uvscale=1.4)
        for yy in (b / 2, y - b / 2): K.cbox((sx * (x / 2 - .02), yy, 0), (.045, b, z - 2 * b), mat, .008, tint=t, col=False); K.cbox((0, yy, sx * (z / 2 - .02)), (x - 2 * b, b, .045), mat, .008, tint=t, col=False)
        d = math.atan2(y - 2 * b, x - 2 * b); K.cbox((0, y / 2, sx * (z / 2 - .012)), (math.hypot(x - 2 * b, y - 2 * b) * .97, b * .9, .03), mat, .006, R=rotZ(d), tint=t, col=False)
    K.collide((0, y / 2, 0), s, 'wood'); K.pop()

def crate_stack(K, c, yaw, n=4, tint=(1.05, .98, .85)):
    K.push(c, yaw); r = K.rng
    L = [((0, 0, 0), 1.2), ((1.28, 0, .08), 1.0), ((.05, 1.14, .02), .95), ((-.1, 0, 1.22), .9), ((1.3, 0, 1.2), .8), ((1.25, 1.02, .1), .7)][:n]
    for i, (p, s) in enumerate(L):
        if i % 3 == 2: K.prop('wooden_military_crate', p, r.uniform(-14, 14)); K.prop('wooden_military_crate', (p[0], p[1] + .46, p[2]), r.uniform(-20, 20)) if n > 3 else None
        else: big_crate(K, p, r.uniform(-7, 7), (s, s * .94, s), K.jitter(tint, .12))
    K.pop()

def barrels(K, c, n=4):
    K.push(c, K.rng.uniform(0, 360)); r = K.rng; pos = [(0, 0), (.64, .05), (.3, .56), (-.36, .52), (.95, .62), (-.02, 1.12)][:n]
    for i, (x, z) in enumerate(pos): K.prop(['Barrel_01', 'Barrel_02', 'barrel_03'][int(r.integers(3))], (x, 0, z), r.uniform(0, 360))
    if n > 4: K.prop('Barrel_02', (1.7, .25, .2), r.uniform(0, 360), R=rotX(math.pi / 2), col='hull')
    K.pop()

def pallet(K, c, yaw, tint=(.95, .9, .82)):
    K.push(c, yaw)
    for i in range(6): K.cbox((0, .13, -.5 + i * .2), (1.2, .022, .13), 'planks', .004, tint=tint, col=False)
    for z in (-.5, 0, .5): K.cbox((0, .065, z), (1.2, .09, .09), 'planks', .005, tint=tint, col=False)
    K.collide((0, .07, 0), (1.2, .14, 1.15), 'wood'); K.pop()

def fuel_tank(K, c, yaw, L, r, tint):
    K.push(c, yaw); R = rotZ(math.pi / 2); cy = r + .75
    K.lathe([(.02, -L / 2 - r * .28), (r * .55, -L / 2 - r * .24), (r * .86, -L / 2 - r * .13), (r, -L / 2), (r, L / 2), (r * .86, L / 2 + r * .13), (r * .55, L / 2 + r * .24), (.02, L / 2 + r * .28)], (0, cy, 0), 'plate', 28, R=R, tint=tint, caps=False)
    for x in (-L * .32, L * .32):
        K.lathe([(r + .015, -.05), (r + .015, .05)], (x, cy, 0), 'plate', 28, R=R, tint=DK, caps=False); K.extrude([(-r * .8, 0), (r * .8, 0), (r * .72, .75 + r * .28), (r * .4, .75 + r * .08), (0, .75), (-r * .4, .75 + r * .08), (-r * .72, .75 + r * .28)], .28, (x, 0, 0), 'conc', yaw=90, bevel=.02)
    K.lathe([(.28, 0), (.28, .16), (.34, .16), (.34, .22), (0, .24)], (0, cy + r - .03, 0), 'plate', 16, tint=DK); K.ladder((L * .12, 0, r + .16), 0, cy + r - .1); K.tube([(-L / 2 - r * .2, cy - r * .5, 0), (-L / 2 - .62, cy - r * .5, 0), (-L / 2 - .62, .35, 0), (-L / 2 - .62, .35, 1.6)], .07, 'plate', 10, tint=(.6, .2, .12)); K.lathe([(.16, 0), (.18, .02), (.18, .04), (.16, .06)], (-L / 2 - .62, 1.0, .14), 'plate', 14, R=rotX(math.pi / 2), tint=(.65, .1, .08))
    K.decal((0, cy, r), (2.4, 2.4), 'danger', n=(0, 0, 1)) if False else None
    K.collide((0, cy, 0), (L + r * .5, r * 1.75, r * 1.75), 'metal'); K.collide((0, .5, 0), (L * .75, 1.0, r * 1.5), 'concrete'); K.pop()

def tent(K, c, yaw, w, L, h, tint, he=1.5):
    """ridge along local x"""
    K.push(c, yaw); x, z = L / 2, w / 2; n = (10, 4); r = (L / .9, w * .62 / .9)
    K.cloth([(-x, he, z + .12), (x, he, z + .12), (x, h, 0), (-x, h, 0)], None, .10, n, r, tint, noise=.012, kind='vb', mat='canvas'); K.cloth([(x, he, -z - .12), (-x, he, -z - .12), (-x, h, 0), (x, h, 0)], None, .10, n, r, tint, noise=.012, kind='vb', mat='canvas')
    K.cloth([(-x, 0, z), (x, 0, z), (x, he, z), (-x, he, z)], None, .0, (10, 2), (L / .9, he / .9), tint, noise=.02, kind='vb', mat='canvas'); K.cloth([(x, 0, -z), (-x, 0, -z), (-x, he, -z), (x, he, -z)], None, .0, (10, 2), (L / .9, he / .9), tint, noise=.02, kind='vb', mat='canvas')
    d = tuple(np.array(tint) * .25)
    for s in (1, -1):
        X = s * x; p = [(X, 0, s * z), (X, 0, s * .7), (X, h - .55, s * .7), (X, h - (h - he) * .28, s * .7), (X, he, s * z)]; q = [(X, 0, -s * .7), (X, 0, -s * z), (X, he, -s * z), (X, h - (h - he) * .28, -s * .7)]
        K.poly([(X, 0, s * z), (X, 0, s * .7), (X, h - (h - he) * (.7 / z), s * .7), (X, he, s * z)], 'canvas', kind='vb', tint=tint, col=False); K.poly(q[:3] + [(X, h - (h - he) * (.7 / z), -s * .7)], 'canvas', kind='vb', tint=tint, col=False); K.poly([(X, 2.05, s * .7), (X, 2.05, -s * .7), (X, h - (h - he) * (.7 / z), -s * .7), (X, h, 0), (X, h - (h - he) * (.7 / z), s * .7)], 'canvas', kind='vb', tint=tint, col=False); K.poly([(X - s * .25, 0, s * .7), (X - s * .25, 0, -s * .7), (X - s * .25, 2.05, -s * .7), (X - s * .25, 2.05, s * .7)], 'canvas', kind='vb', tint=d, col=False)
        for zz in (1, -1): K.cyl((X * .98, he, zz * z), (X * 1.12, 0, zz * (z + 1.0)), .008, 'plate', 4, tint=(.8, .75, .6), detail=True)
    for xx in (-x, -x / 3, x / 3, x): K.cyl((xx, he, z + .02), (xx, h, 0), .025, 'plate', 6, tint=STEEL, detail=True)
    K.collide((0, he / 2 + .3, 0), (L, he + .6, w), 'fabric'); K.collide((0, h * .75, 0), (L, h * .4, w * .5), 'fabric'); K.pop()

def camo_shelter(K, c, yaw, w, d, h, leaf='camonet', tint=(1, 1, 1)):
    K.push(c, yaw); x, z = w / 2, d / 2
    for sx in (-1, 0, 1):
        for sz in (-1, 1): K.cyl((sx * x, 0, sz * z), (sx * x, h - (.35 if sx else 0), sz * z), .035, 'plate', 8, tint=(.4, .38, .3)); K.collide((sx * x, h / 2, sz * z), (.09, h, .09), 'metal')
    K.cloth([(-x - .5, h - .42, z + .5), (0, h + .05, z + .5), (0, h + .05, -z - .5), (-x - .5, h - .42, -z - .5)], leaf, .22, (8, 10), (w / 4.2, d / 2.4), tint, .6, .05); K.cloth([(0, h + .05, z + .5), (x + .5, h - .42, z + .5), (x + .5, h - .42, -z - .5), (0, h + .05, -z - .5)], leaf, .22, (8, 10), (w / 4.2, d / 2.4), tint, .6, .05)
    for sx in (-1, 1): K.cloth([(sx * (x + .5), .5, sx * (z + .5)), (sx * (x + .5), .5, -sx * (z + .5) * .1), (sx * (x + .5), h - .42, -sx * (z + .5) * .1), (sx * (x + .5), h - .42, sx * (z + .5))], leaf, .0, (6, 5), (d / 5, h / 2.6), tint, .6, .06)
    K.pop()

def watchtower(K, c, yaw, h, tint, roofmat='corrworn'):
    K.push(c, yaw); w = 1.25; wd = (.9, .8, .66)
    for sx in (1, -1):
        for sz in (1, -1): K.cbox((sx * (w + .1), h / 2 + 1.2, sz * (w + .1)), (.18, h + 2.4, .18), 'planks', .015, tint=wd, col=True)
    for y0 in np.arange(.4, h - 1.4, 2.6):
        for s in (1, -1):
            for q in (1, -1): a = math.atan2(2.3, 2 * w + .2); K.cbox((0, y0 + 1.15, s * (w + .2)), (math.hypot(2.3, 2 * w + .2), .13, .05), 'planks', .01, R=rotZ(q * a), tint=wd, col=False); K.cbox((s * (w + .2), y0 + 1.15, 0), (.05, .13, math.hypot(2.3, 2 * w + .2)), 'planks', .01, R=rotX(q * a), tint=wd, col=False)
    K.cbox((0, h, 0), (2 * w + .9, .14, 2 * w + .9), 'planks', .015, tint=wd)
    for s in (1, -1): 
        K.cbox((0, h + .58, s * (w + .3)), (2 * w + .7, 1.0, .06), 'corrworn', .01, tint=tint); K.cbox((s * (w + .3), h + .58, 0), (.06, 1.0, 2 * w + .7), 'corrworn', .01, tint=tint) if s > 0 else None
    K.push((0, h + 2.45, 0)); 
    for s in (1, -1): K.quad((-w - .8, -.05, s * (w + .8)) if s > 0 else (w + .8, -.05, -w - .8), (w + .8, -.05, w + .8) if s > 0 else (-w - .8, -.05, -w - .8), (w + .8, .6, 0) if s > 0 else (-w - .8, .6, 0), (-w - .8, .6, 0) if s > 0 else (w + .8, .6, 0), roofmat, kind='vb', grid=1.2, tint=tint); K.quad((w + .8, -.07, w + .8) if s > 0 else (-w - .8, -.07, -w - .8), (-w - .8, -.07, w + .8) if s > 0 else (w + .8, -.07, -w - .8), (-w - .8, .58, 0) if s > 0 else (w + .8, .58, 0), (w + .8, .58, 0) if s > 0 else (-w - .8, .58, 0), roofmat, kind='vb', grid=1.2, tint=tuple(np.array(tint) * .7), col=False)
    K.pop(); K.ladder((-w - .42, 0, 0), 90, h); K.sandbags([(-w - .2, w + .1), (w + .2, w + .1)], 3, y=h + .07); K.prop('portable_searchlight', (.9, h + 1.12, w + .2), 180, 1.6, col=None); K.pop()

def light_mast(K, c, yaw, h=8.4, on=False, tint=(.62, .63, .64)):
    K.push(c, yaw); K.lathe([(.11, 0), (.085, h * .5), (.06, h)], (0, 0, 0), 'plate', 10, tint=tint); K.lathe([(.26, 0), (.26, .32), (.13, .4)], (0, 0, 0), 'conc', 12); K.cbox((0, h, 0), (1.9, .09, .09), 'plate', .01, tint=tint, col=False)
    for x in (-.75, -.25, .25, .75):
        K.push((x, h + .2, .1), R=rotX(math.radians(38))); K.cbox((0, 0, 0), (.36, .3, .16), 'plate', .03, tint=(.3, .31, .32), col=False); K.add([(-.15, -.12, .083), (.15, -.12, .083), (.15, .12, .083), (-.15, .12, .083)], [(0, 0, 1)] * 4, [(1, 0, 0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2), (0, 2, 3)], 0, kind='emis', tint=(1, .96, .86) if on else (.5, .52, .55), emis=9.0 if on else .5, col=False, shadow=False); K.pop()
    K.collide((0, h / 2, 0), (.22, h, .22), 'metal'); K.pop()

def cable_run(K, pts, r=.014, sag=.09):
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); P = [a + (b - a) * q - np.array([0, 4 * sag * L * .25 * q * (1 - q) * 1.6, 0]) for q in np.linspace(0, 1, 12)]; K.tube(P, r, 'plate', 5, tint=(.05, .05, .05), caps=False)

def shrub(K, p, s, leaf='grass_dry', n=3, tint=(1, 1, 1)):
    K.push(p, K.rng.uniform(0, 180)); t = K.jitter(tint, .15)
    for i in range(n):
        a = math.pi * i / n; d = np.array([math.cos(a), 0, math.sin(a)]) * s * .62; q = [-d, d, d + np.array([0, s, 0]), -d + np.array([0, s, 0])]; prt = K.card(q, leaf, (1, 1), t, .3, grid=9, nrmup=.7, shadow=False); prt['wet'] = .35 if s > .5 else .2; prt['uv'] = np.asarray(prt['uv']) * .965 + .0175
    K.pop()

def gable(K, p00, p10, p11, p01, mat, inner, nu, nv, holes=(), tint=(1, 1, 1), tinti=(1, 1, 1), th=.08, glass=True):
    """sheet with skylight cells. corners: eave a, eave b, ridge b, ridge a (outer face up)"""
    q = [np.asarray(p, float) for p in (p00, p10, p11, p01)]; n = nrm(np.cross(q[1] - q[0], q[3] - q[0])); f = lambda u, v: q[0] * (1 - u) * (1 - v) + q[1] * u * (1 - v) + q[2] * u * v + q[3] * (1 - u) * v
    done = set()
    for j in range(nv):
        i = 0
        while i < nu:
            if (i, j) in holes:
                a, b, c, d = f(i / nu, j / nv), f((i + 1) / nu, j / nv), f((i + 1) / nu, (j + 1) / nv), f(i / nu, (j + 1) / nv)
                if glass: K.add([a, b, c, d], [n] * 4, [nrm(b - a)] * 4, [(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5)], [(0, 1, 2), (0, 2, 3)], .9, kind='glass', col=False, shadow=False)
                for x, y in ((a, b), (b, c), (c, d), (d, a)): K.cbox((x + y) / 2 - n * .04, (np.linalg.norm(y - x), .1, .06), 'plate', .008, R=np.stack([nrm(y - x), n, np.cross(nrm(y - x), n)], 1), tint=DK, col=False)
                i += 1; continue
            k = i
            while k < nu and (k, j) not in holes and k - i < 6: k += 1
            a, b, c, d = f(i / nu, j / nv), f(k / nu, j / nv), f(k / nu, (j + 1) / nv), f(i / nu, (j + 1) / nv)
            K.quad(a, b, c, d, mat, tint=tint); K.quad(b - n * th, a - n * th, d - n * th, c - n * th, inner, tint=tinti, col=False); i = k

def wall2(K, a, b, hb, h, base, up, inb, inu, tb=.3, tu=.14, open_=(), tint=(1, 1, 1), tint_in=(1, 1, 1), tbase=(1, 1, 1), **k):
    """masonry base with a lighter wall above"""
    lo, hi = [], []
    for o in open_:
        if o['y0'] < hb: q = dict(o); q['y1'] = min(o['y1'], hb); q['frame'] = False; lo.append(q)
        if o['y1'] > hb: q = dict(o); q['y0'] = max(0, o['y0'] - hb); q['y1'] = o['y1'] - hb; hi.append(q)
    K.wall(a, b, hb, base, tb, 0, lo, inner=inb, tint=tbase, **k); K.wall(a, b, h - hb, up, tu, hb, hi, inner=inu, tint=tint, tint_in=tint_in, **k)

def hangar(K, x0, z0, x1, z1, h, hr, doors, side, tint=(1, 1, 1), up='corrworn', base='conc', bays=6):
    zc = (z0 + z1) / 2; L, W = x1 - x0, z1 - z0; dz, dw, dh = doors[0]; ti = tuple(np.array(tint) * .8)
    hiw = [dict(x=2.6 + i * (L - 5.2) / 4, w=2.6, y0=4.1, y1=5.2, kind='window', glass='dirty', mull=2, dirty=.8, sill='plate', sillt=DK) for i in range(5)]
    wall2(K, (x0, z1), (x1, z1), 1.2, h, base, up, base, up, open_=[dict(x=q - x0, w=w, y0=0, y1=hh, kind='door') for q, w, hh in side] + hiw, tint=tint, tint_in=ti)
    wall2(K, (x1, z0), (x0, z0), 1.2, h, base, up, base, up, open_=hiw, tint=tint, tint_in=ti)
    wall2(K, (x0, z0), (x0, z1), 1.2, h, base, up, base, up, open_=[dict(x=dz - z0, w=dw, y0=0, y1=dh, kind='door', fw=.16)], tint=tint, tint_in=ti)
    wall2(K, (x1, z1), (x1, z0), 1.2, h, base, up, base, up, open_=[dict(x=z1 - dz, w=dw, y0=0, y1=dh, kind='door', fw=.16)], tint=tint, tint_in=ti)
    for x, s in ((x0, -1), (x1, 1)):
        for o in (.07, -.07):
            f = (s if o > 0 else -s); p = [(x + s * o, h, z1), (x + s * o, h, z0), (x + s * o, hr, zc)]; n = np.cross(np.array(p[1]) - p[0], np.array(p[2]) - p[0]); K.poly(p if n[0] * f > 0 else p[::-1], up, tint=tint if o > 0 else ti)
        # sliding door leaves parked beside the opening
        for q in (-1, 1): K.cbox((x + s * .26, dh / 2, dz + q * (dw / 2 + dw * .24)), (.08, dh, dw * .46), up, .015, tint=tuple(np.array(tint) * [.62, .72, .62]), uvscale=1.0); K.decal((x + s * .31, dh * .62, dz + q * (dw / 2 + dw * .24)), (2.2, 2.2), 'hazard' if q > 0 else 'sector', n=(s, 0, 0)) if False else None
        K.cbox((x + s * .26, dh + .08, dz), (.18, .14, dw * 2.1), 'plate', .02, tint=DK, col=False)
    e = .5; sl = (hr - h) / (W / 2); hy = h - e * sl + .07
    H = {(i, 1) for i in (2, 5, 8, 11)}
    gable(K, (x0 - .4, hy, z1 + e), (x1 + .4, hy, z1 + e), (x1 + .4, hr + .07, zc), (x0 - .4, hr + .07, zc), up, up, 14, 3, H, tint, ti); gable(K, (x1 + .4, hy, z0 - e), (x0 - .4, hy, z0 - e), (x0 - .4, hr + .07, zc), (x1 + .4, hr + .07, zc), up, up, 14, 3, H, tint, ti)
    K.cbox(((x0 + x1) / 2, hr + .1, zc), (L + .9, .06, .5), up, .02, tint=tint, col=False)
    a = math.atan2(hr - h, W / 2); Ls = math.hypot(hr - h, W / 2); st = (.46, .47, .46)
    for i in range(bays + 1):
        x = x0 + .22 + (L - .44) * i / bays
        for z, s in ((z0 + .24, 1), (z1 - .24, -1)):
            K.cbox((x, h / 2, z), (.18, h, .06), 'plate', .008, tint=st, col=False, uvscale=.7); K.cbox((x, h / 2, z - .11), (.2, h, .03), 'plate', .006, tint=st, col=False); K.cbox((x, h / 2, z + .11), (.2, h, .03), 'plate', .006, tint=st, col=False); K.collide((x, h / 2, z), (.2, h, .26), 'metal')
        if 0 < i < bays or True:
            for s in (1, -1): K.cbox((x, (h + hr) / 2 - .2, zc + s * W / 4), (.14, .28, Ls), 'plate', .01, R=rotX(s * a), tint=st, col=False, uvscale=.7)
            K.cbox((x, h - .12, zc), (.08, .1, W - .5), 'plate', .01, tint=st, col=False); K.cbox((x, (h + hr) / 2 - .2, zc), (.06, hr - h - .2, .06), 'plate', .008, tint=st, col=False)
    for s in (1, -1):
        for q in (.2, .5, .8): K.cbox(((x0 + x1) / 2, h + (hr - h) * (1 - q) - .08, zc + s * W / 2 * q), (L - .2, .12, .06), 'plate', .008, tint=st, col=False)
    for i in range(3):
        for zz in (zc - 2.6, zc + 3.0):
            x = x0 + L * (i + .5) / 3; K.prop('hanging_industrial_lamp', (x, h - 1.5, zz), 0, 1.15, col=None); K.lathe([(.01, -.006), (.110, .012), (.174, .042), (.214, .086), (.258, .132)], (x, h - 1.5, zz), 0, 14, kind='emis', tint=(1, .9, .72), emis=9.0, shadow=False, caps=False); K.light((x, h - 1.55, zz), (3.6, 3.0, 2.2), 11, 74)
    for x, s in ((x0 + .1, 1), (x1 - .1, -1)):
        K.push((x, 0, zc)); K.pop()
    K.tube([(x0 + 1.0, 3.6, z1 - .42), (x0 + 1.0, 4.0, z1 - .42), (x1 - 1.0, 4.0, z1 - .42)], .035, 'plate', 8, tint=(.6, .16, .12)); K.tube([(x0 + .8, 0.1, z1 - .4), (x0 + .8, 3.8, z1 - .4), (x1 - .6, 3.8, z1 - .4)], .02, 'plate', 6, tint=STEEL)
    for q in (.28, .72): K.prop('power_box_01', (x0 + L * q, 1.4, z1 - .34), 180, col=None)
    for x in np.linspace(x0 + 1.5, x1 - 1.5, 9): K.decal((x, 3.6, z1 + .07), (2.4, 4.4), K.rng.choice(['leak_rust', 'leak_dark', 'leak_soft']), n=(0, 0, 1), alpha=.8, depth=.4)
    for x, s in ((x0, -1), (x1, 1)):
        K.decal((x + s * .07, 5.6, dz), (6.5, 1.8), 'leak_dark', n=(s, 0, 0), alpha=.7, depth=.4); K.decal((x + s * .07, 6.4, dz), (2.2, 2.2), 'vanguard' if s < 0 else 'crimson', n=(s, 0, 0), depth=.4)

def rect(K, x0, z0, x1, z1, h, mat, S=(), E=(), N=(), W=(), **k):
    """four outward facing walls. openings use coordinates along +x or +z from the minimum corner"""
    L, D = x1 - x0, z1 - z0; f = lambda L_, o: [dict(q, x=L_ - q['x']) for q in o]
    K.wall((x0, z1), (x1, z1), h, mat, open_=S, **k); K.wall((x1, z1), (x1, z0), h, mat, open_=f(D, E), **k); K.wall((x1, z0), (x0, z0), h, mat, open_=f(L, N), **k); K.wall((x0, z0), (x0, z1), h, mat, open_=W, **k)

win = lambda x, w=1.5, y0=.95, y1=2.1, **k: dict(x=x, w=w, y0=y0, y1=y1, kind='window', **k)
door = lambda x, w=1.3, h=2.25, **k: dict(x=x, w=w, y0=0, y1=h, kind='door', **k)

def fluor(K, x, y, z, yaw=0, on=True, col=(.95, 1.0, .96), p=2.6):
    K.lamp((x, y, z), (1.25, .16), col, 7.0 if on else .3, yaw, p if on else None, 8)

def bunk(K, c, yaw, tint=(.35, .38, .3)):
    K.push(c, yaw)
    for sx in (1, -1):
        for sz in (1, -1): K.cbox((sx * .98, .86, sz * .42), (.05, 1.72, .05), 'plate', .008, tint=tint, col=False)
    for y in (.42, 1.32): K.cbox((0, y, 0), (1.96, .06, .84), 'plate', .01, tint=tint, col=False); K.cbox((0, y + .11, 0), (1.9, .15, .8), 'canvas', .05, tint=(.62, .66, .5), col=False); K.cbox((-.75, y + .22, 0), (.38, .11, .56), 'canvas', .04, tint=(1.1, 1.08, 1.0), col=False)
    K.collide((0, .9, 0), (2.0, 1.75, .88), 'metal'); K.pop()

def locker(K, c, yaw, n=3, tint=(.42, .48, .44)):
    K.push(c, yaw)
    for i in range(n):
        x = (i - (n - 1) / 2) * .42; K.cbox((x, .95, 0), (.41, 1.9, .48), 'plate', .012, tint=tint, col=False); K.cbox((x, .95, .245), (.37, 1.82, .02), 'plate', .008, tint=K.jitter(tint, .12), col=False); K.cbox((x + .13, 1.0, .262), (.025, .12, .02), 'plate', .005, tint=(.7, .7, .7), col=False, detail=True)
        for q in range(3): K.cbox((x, 1.6 + q * .05, .257), (.2, .015, .01), 'plate', .003, tint=BLK, col=False, detail=True)
    K.collide((0, .95, 0), (.42 * n, 1.9, .5), 'metal'); K.pop()

def leaks(K, a, b, y, out, n, imgs=('leak_dark', 'leak_soft', 'leak_rust'), h=2.0):
    for i in range(n):
        q = (i + K.rng.uniform(.1, .9)) / n; p = np.array(a) + (np.array(b) - np.array(a)) * q; s = K.rng.uniform(1.2, 2.4); K.decal((p[0], y - h / 2, p[1]), (s, h * K.rng.uniform(.7, 1.1)), K.rng.choice(imgs), n=out, alpha=K.rng.uniform(.35, .75), depth=.5)

def command_post(K, cx, cz, tint, mat='plaster', x=5.2, z=4.2):
    K.push((cx, 0, cz)); h1, th, h2 = 3.1, .25, 2.9; y2 = h1 + th; B = ('conc', .35, .035); ti = (1.0, 1.0, .97); W = dict(inner='smoothwall', t=.3, tint=tint, tint_in=ti)
    rect(K, -x, -z, x, z, h1, mat, S=[door(7.4), win(2.6, 1.7)], E=[door(5.6), win(2.2, 1.0, 1.2, 2.1, bars=True)], N=[win(2.6, 1.5)], W=[door(5.9), win(2.4, 1.6)], base=B, cap=False, **W)
    K.slab(-x + .1, -z + .1, x - .1, z - .1, .03, .1, 'tile'); hole = (x - 5.38, -z + .15, x - .95, -z + 1.5)
    K.slab(-x - .15, -z - .15, x + .15, z + .15, y2, th, 'concfloor', 'smoothwall', 'conc', holes=[hole], tint=(1, .98, .94))
    K.stairs((x - 1.0, .03, -z + .84), 90, 1.24, y2 - .03, 4.4, 'conc', tint=(.95, .95, .95), rail='r')
    K.push((0, y2, 0)); ow = dict(sill='conc'); rect(K, -x, -z, x, z, h2, mat, S=[win(2.4, 1.9, .85, 1.95), win(7.9, 1.9, .85, 1.95)], E=[win(2.0, 1.7, .85, 1.95), win(6.2, 1.7, .85, 1.95)], N=[door(4.2), win(8.6, 1.4, .95, 1.95)], W=[win(2.2, 1.7, .85, 1.95), win(6.2, 1.7, .85, 1.95)], cap=False, **W)
    K.railing([(x - 5.35, -z + 1.56), (x - .95, -z + 1.56)], y=0, tint=DK); K.railing([(x - .9, -z + 1.56), (x - .9, -z + .3)], y=0, tint=DK); K.pop()
    yr = y2 + h2; K.slab(-x - .25, -z - .25, x + .25, z + .25, yr + .22, .22, 'concfloor', 'smoothwall', 'conc', tint=(.95, .92, .86))
    K.push((0, yr + .22, 0)); rect(K, -x - .1, -z - .1, x + .1, z + .1, .62, mat, tint=tint, t=.22); K.pop()
    for sx in (1, -1): K.cbox((0, yr + .87, sx * (z + .1)), (2 * x + .6, .08, .34), 'conc', .015, col=False); K.cbox((sx * (x + .1), yr + .87, 0), (.34, .08, 2 * z + .5), 'conc', .015, col=False)
    # outside stair and landing on the north face
    K.stairs((-x + .1, 0, -z - .95), -90, 1.3, y2, 4.3, 'tread', tint=(.55, .55, .55), solid=False, rail='l', railt=YEL); K.slab(-x + 4.4, -z - 1.62, -x + 6.4, -z - .15, y2, .1, 'tread', 'plate', 'plate', tint=(.55, .55, .55)); K.railing([(-x + 4.5, -z - 1.58), (-x + 6.35, -z - 1.58), (-x + 6.35, -z - .2)], y=y2, tint=YEL)
    for q in (4.5, 6.3): K.cyl((-x + q, 0, -z - 1.55), (-x + q, y2 - .1, -z - 1.55), .045, 'plate', 8, tint=DK); K.collide((-x + q, 1.6, -z - 1.55), (.1, 3.2, .1), 'metal')
    # interior dressing
    K.prop('metal_office_desk', (-2.6, .03, -2.6), 180); K.prop('classic_laptop', (-2.6, .82, -2.6), 0, col=None); K.prop('plastic_monobloc_chair_01', (-2.7, .03, -1.7), 10); locker(K, (-4.6, .03, .1), 90, 3); K.prop('old_military_crate', (.2, .03, 3.2), 5); K.prop('cardboard_box_01', (.8, .03, 3.4), 20); K.prop('cardboard_box_01', (.85, .37, 3.4), 40); K.prop('worn_metal_rack', (4.5, .03, 3.0), -90); K.sandbags([(-.9, .4), (.9, .4)], 5, y=.03)
    K.prop('metal_office_desk', (-3.6, y2, 1.6), 90); K.prop('vintage_radio_transceiver', (-3.6, y2 + .79, 1.3), 90, col=None); K.prop('plastic_monobloc_chair_01', (-2.6, y2, 1.8), -80); K.prop('wooden_military_crate', (2.4, y2, 3.4), 3); K.prop('ammo_box', (2.2, y2 + .46, 3.4), 30, 1.3, col=None); K.prop('ammo_box', (2.6, y2 + .46, 3.35), 80, 1.3, col=None); K.sandbags([(2.9, 1.0), (4.6, 1.0)], 3, y=y2); K.prop('steel_frame_shelves_01#unit', (-1.0, y2, 3.8), 180)
    for q, on in ((-2.6, True), (2.6, True)): fluor(K, q, h1 - .02, .4, 90, on); fluor(K, q, y2 + h2 - .02, .2, 90, on)
    # exterior dressing
    for px, pz, a in ((-x - .16, -2.9, -90), (x + .16, 2.7, 90)): K.push((px, 2.3, pz), a); K.prop('exterior_aircon_unit', (0, 0, .117), 0, .95, col=None, part='clean' if a < 0 else 'rust'); K.pop()
    K.tube([(x + .22, .1, 3.6), (x + .22, yr + .3, 3.6)], .05, 'plate', 8, tint=(.7, .66, .56)); K.tube([(-x - .22, .1, -3.7), (-x - .22, yr + .3, -3.7)], .05, 'plate', 8, tint=(.7, .66, .56)); K.prop('utility_box_01', (-x - .4, 0, 3.6), -90); K.prop('security_camera_01', (-x - .3, 2.8, 1.0), -90, col=None)
    K.lathe([(.05, 0), (.035, 4.6)], (-3.6, yr + .22, -2.8), 'plate', 8, tint=STEEL)
    for q in (1.6, 2.8, 4.0): K.cbox((-3.6, yr + .22 + q, -2.8), (1.3, .03, .03), 'plate', .006, tint=STEEL, col=False); K.cbox((-3.6, yr + .22 + q, -2.8), (.03, .03, .9), 'plate', .006, tint=STEEL, col=False)
    K.prop('exterior_aircon_unit', (2.6, yr + .22, -1.4), 12, col=None); K.lathe([(.62, 0), (.62, 1.1), (.5, 1.24), (.12, 1.3)], (3.0, yr + .3, 1.8), 'plate', 20, tint=(.85, .82, .74)); K.push((-.6, yr + .22, 1.0), 40); dish(K, (0, 0, 0), .95); K.pop()
    for a, b, o in (((-x, z), (x, z), (0, 0, 1)), ((x, z), (x, -z), (1, 0, 0)), ((x, -z), (-x, -z), (0, 0, -1)), ((-x, -z), (-x, z), (-1, 0, 0))): leaks(K, a, b, yr - .1, o, 4); leaks(K, a, b, 3.0, o, 3, h=1.6)
    K.decal((-x - .15, 5.6, 0), (1.9, 1.9), 'vanguard', n=(-1, 0, 0)); K.decal((x + .15, 5.6, 0), (1.9, 1.9), 'crimson', n=(1, 0, 0)); K.decal((-.4, 1.6, z + .15), (1.3, 1.3), 'poster1', n=(0, 0, 1)); K.decal((4.6, 1.6, z + .15), (1.4, 1.4), 'bullets', n=(0, 0, 1)); K.decal((-x - .15, 1.7, 0), (1.5, 1.5), 'bullets', n=(-1, 0, 0)); K.decal((x + .15, 1.5, -1.3), (1.6, 1.6), 'bullets', n=(1, 0, 0)); K.decal((-3.0, 1.2, -z - .15), (1.8, 1.8), 'crack1', n=(0, 0, -1))
    K.pop()

def dish(K, c, r, tint=(.86, .85, .8)):
    K.push(c); K.lathe([(.16, 0), (.16, .1), (.06, .14), (.05, 1.1)], (0, 0, 0), 'plate', 10, tint=DK); K.push((0, 1.2, 0), R=rotX(math.radians(52))); p = [(r * q, r * .28 * q * q) for q in np.linspace(.03, 1, 7)]
    K.lathe(p, (0, 0, 0), 'plate', 22, tint=tuple(np.array(tint) * .8), caps=False); q = [(a, b + .012) for a, b in p][::-1]; K.lathe(q, (0, 0, 0), 'plate', 22, tint=tint, caps=False)
    for a in (0, 2.1, 4.2): K.cyl((math.cos(a) * r * .9, r * .24, math.sin(a) * r * .9), (0, r * .75, 0), .012, 'plate', 5, tint=DK)
    K.lathe([(.05, 0), (.06, .1), (.0, .14)], (0, r * .72, 0), 'plate', 8, tint=DK); K.pop(); K.pop()

def barracks(K, x0, z0, x1, z1, tint, mat='plaster'):
    h = 3.1; L, D = x1 - x0, z1 - z0; zc = (z0 + z1) / 2; B = ('conc', .35, .035); W = dict(inner='smoothwall', t=.28, tint=tint, tint_in=(.92, .97, .92))
    rect(K, x0, z0, x1, z1, h, mat, S=[win(2.4), door(6.4), win(10.2)], N=[win(2.2), door(4.6), win(8.0), win(11.0, 1.2)], E=[door(5.6), win(2.2)], W=[door(3.2), win(6.4)], base=B, cap=False, **W)
    K.slab(x0 + .1, z0 + .1, x1 - .1, z1 - .1, .03, .1, 'tile', tint=(.95, .95, .9)); K.slab(x0 - .35, z0 - .35, x1 + .35, z1 + .35, h + .22, .22, 'concfloor', 'smoothwall', 'conc', tint=(.98, .94, .86)); K.push((0, h + .22, 0)); rect(K, x0 - .2, z0 - .2, x1 + .2, z1 + .2, .4, mat, tint=tint, t=.2); K.pop()
    K.wall((x0 + 7.4, z1 - .14), (x0 + 7.4, z0 + .14), h, 'smoothwall', .14, 0, [door(4.6, 1.2, 2.2)], tint=(.92, .97, .92), cap=False, ends=False)
    for i, (x, z, a) in enumerate(((x0 + 1.4, z0 + .75, 0), (x0 + 1.4, z1 - .75, 0), (x0 + 3.9, z1 - .75, 0))): bunk(K, (x, .03, z), a)
    locker(K, (x0 + 7.1, .03, z0 + 1.6), -90, 4); K.prop('metal_office_desk', (x1 - 1.5, .03, z0 + .8), 180); K.prop('plastic_monobloc_chair_01', (x1 - 1.6, .03, z0 + 1.7), 20); locker(K, (x0 + 7.8, .03, z1 - 1.4), 90, 3); K.prop('old_military_crate', (x1 - .9, .03, z1 - 1.3), 90); K.prop('cardboard_box_01', (x1 - .8, .4, z1 - 1.5), 12, col=None); K.prop('metal_trash_can', (x1 - .5, .03, z0 + 3.9), 0, col=None) if False else None
    for x, on in ((x0 + 2.4, True), (x0 + 5.4, False), (x1 - 2.6, True)): fluor(K, x, h - .02, zc, 0, on)
    K.prop('exterior_aircon_unit', (x0 + 3.4, 2.1, z0 - .278), 180, .95, col=None, part='rust'); K.prop('utility_box_02', (x0 + 8.8, 0, z1 + .42), 0); K.tube([(x1 + .2, .1, z0 + .4), (x1 + .2, h, z0 + .4)], .045, 'plate', 8, tint=(.7, .66, .56)); K.cbox((x0 + 4, h + .5, zc), (1.3, .55, .9), 'plate', .03, tint=(.75, .74, .7), col=False); K.lathe([(.18, 0), (.18, .5), (.26, .56), (.26, .7), (0, .8)], (x1 - 3, h + .22, zc + 1), 'plate', 12, tint=STEEL)
    for a, b, o in (((x0, z1), (x1, z1), (0, 0, 1)), ((x1, z1), (x1, z0), (1, 0, 0)), ((x1, z0), (x0, z0), (0, 0, -1)), ((x0, z0), (x0, z1), (-1, 0, 0))): leaks(K, a, b, h + .1, o, 4, h=1.8)
    K.decal((x0 + 6.4, 1.7, z0 - .14), (1.5, 1.5), 'poster2', n=(0, 0, -1)); K.decal((x1 + .14, 1.6, z0 + 4.0), (1.6, 1.6), 'graf2', n=(1, 0, 0)); K.decal((x0 + 9.6, 1.6, z0 - .14), (1.4, 1.4), 'bullets', n=(0, 0, -1))

def comms(K, x0, z0, x1, z1, tint, mat='plaster'):
    h = 3.3; L, D = x1 - x0, z1 - z0; zc = (z0 + z1) / 2; B = ('conc', .35, .035); W = dict(inner='smoothwall', t=.28, tint=tint, tint_in=(.93, .95, 1.0)); hr = h + .24
    rect(K, x0, z0, x1, z1, h, mat, S=[door(4.55)], N=[door(3.0), win(6.6, 1.9), win(10.6)], E=[door(3.0), win(7.0)], W=[door(5.4), win(2.0)], base=B, cap=False, **W)
    K.slab(x0 + .1, z0 + .1, x1 - .1, z1 - .1, .03, .1, 'tile', tint=(.9, .92, .95)); K.slab(x0 - .3, z0 - .3, x1 + .3, z1 + .3, hr, .24, 'concfloor', 'smoothwall', 'conc', tint=(.96, .94, .88))
    K.push((0, hr, 0)); K.wall((x1 + .15, z1 + .15), (x1 + .15, z0 - .15), .95, mat, .22, tint=tint); K.wall((x1 + .15, z0 - .15), (x0 - .15, z0 - .15), .95, mat, .22, tint=tint); K.wall((x0 - .15, z0 - .15), (x0 - .15, z1 + .15), .95, mat, .22, tint=tint); K.wall((x0 - .15, z1 + .15), (x1 - 3.2, z1 + .15), .95, mat, .22, tint=tint); K.wall((x1 - 1.7, z1 + .15), (x1 + .15, z1 + .15), .95, mat, .22, tint=tint); K.pop()
    K.stairs((x1 - 3.3 - 4.6 + .05, 0, z1 + 1.02), -90, 1.35, hr, 4.6, 'conc', tint=(1, .98, .93), rail='r'); K.slab(x1 - 3.3, z1 + .3, x1 - 1.6, z1 + 1.7, hr, .24, 'concfloor', 'conc', 'conc'); K.railing([(x1 - 3.3, z1 + 1.66), (x1 - 1.64, z1 + 1.66), (x1 - 1.64, z1 + .3)], y=hr, tint=DK); K.cbox((x1 - 1.8, hr / 2 - .12, z1 + 1.5), (.24, hr - .24, .24), 'conc', .02); K.cbox((x1 - 3.1, hr / 2 - .12, z1 + 1.5), (.24, hr - .24, .24), 'conc', .02)
    K.wall((x0 + 8.4, z1 - .14), (x0 + 8.4, z0 + .14), h, 'smoothwall', .14, 0, [door(6.0, 1.2, 2.2)], tint=(.93, .95, 1.0), cap=False, ends=False)
    for i in range(3): rack(K, (x0 + 1.6 + i * .95, .03, z1 - .7), 180)
    for i in range(2): rack(K, (x0 + 9.4 + i * .95, .03, z0 + .7), 0)
    K.prop('metal_office_desk', (x0 + 5.9, .03, z0 + .85), 180); K.prop('classic_laptop', (x0 + 5.5, .82, z0 + .85), 0, col=None); K.prop('vintage_radio_transceiver', (x0 + 6.4, .82, z0 + .8), 0, col=None); K.prop('plastic_monobloc_chair_01', (x0 + 5.7, .03, z0 + 1.8), 12); K.prop('metal_office_desk', (x0 + 7.6, .03, zc + 1.4), 90); K.prop('wooden_military_crate', (x1 - 1.2, .03, z1 - 1.2), 90); K.prop('cardboard_box_01', (x1 - 1.2, .49, z1 - 1.3), 20, col=None)
    for x, on in ((x0 + 2.6, True), (x0 + 6.0, True), (x1 - 2.4, True)): fluor(K, x, h - .02, zc, 0, on, (.85, .95, 1.0))
    K.push((0, hr, 0)); K.sandbags([(x0 + .4, z0 + .8), (x0 + .4, z0 + 3.4)], 3); K.sandbags([(x0 + 4.4, z0 + .35), (x0 + 7.6, z0 + .35)], 3); K.pop(); K.push((x0 + 3.2, hr, z1 - 2.4), 200); dish(K, (0, 0, 0), 1.7); K.pop(); K.prop('exterior_aircon_unit', (x1 - 3.2, hr, zc - 1.6), 8); K.prop('wooden_military_crate', (x0 + 8.4, hr, zc + .6), 24); K.prop('old_military_crate', (x0 + 1.8, hr, z0 + 1.2), 12)
    x, z = x1 - 1.4, z0 + 1.6
    for sx, sz in ((-.35, -.35), (.35, -.35), (0, .4)): K.cyl((x + sx, hr, z + sz), (x + sx * .35, hr + 7.0, z + sz * .35), .03, 'plate', 6, tint=(.72, .2, .14))
    for i in range(9):
        k = 1 - .65 * i / 9; y = hr + .4 + i * .75; p = [(x + a * k, y, z + b * k) for a, b in ((-.35, -.35), (.35, -.35), (0, .4))]
        for a, b in zip(p, p[1:] + p[:1]): K.cyl(a, b, .014, 'plate', 5, tint=(.72, .2, .14) if i % 4 < 2 else (.85, .85, .82), caps=False, detail=True)
    for a, b, o in (((x0, z1), (x1, z1), (0, 0, 1)), ((x1, z1), (x1, z0), (1, 0, 0)), ((x1, z0), (x0, z0), (0, 0, -1)), ((x0, z0), (x0, z1), (-1, 0, 0))): leaks(K, a, b, h + .1, o, 4, h=1.9)
    K.decal((x0 - .14, 1.8, z0 + 3.6), (1.4, 1.4), 'restricted', n=(-1, 0, 0)); K.decal((x0 + 4.7, 1.8, z0 - .14), (1.4, 1.4), 'danger', n=(0, 0, -1)); K.decal((x1 + .14, 1.6, z0 + 5.0), (1.5, 1.5), 'bullets', n=(1, 0, 0)); K.prop('utility_box_01', (x0 + 1.0, 0, z0 - .45), 180); K.prop('power_box_01', (x0 + 12.2, 1.3, z0 - .3), 180, col=None)

def rack(K, c, yaw):
    """server / radio rack"""
    K.push(c, yaw); K.cbox((0, 1.0, 0), (.8, 2.0, .7), 'plate', .015, tint=(.14, .145, .15), col=False)
    for i in range(9):
        y = .25 + i * .19; K.cbox((0, y, .345), (.68, .15, .03), 'plate', .006, tint=(.24, .25, .26) if i % 3 else (.4, .41, .42), col=False)
        for q in range(4):
            if K.rng.random() < .7: g = [(.1, 1, .3), (1, .6, .1), (.2, .6, 1)][int(K.rng.integers(3))]; x = -.26 + q * .045; K.add([(x, y, .362), (x + .016, y, .362), (x + .016, y + .016, .362), (x, y + .016, .362)], [(0, 0, 1)] * 4, [(1, 0, 0)] * 4, [(0, 0)] * 4, [(0, 1, 2), (0, 2, 3)], 0, kind='emis', tint=g, emis=3.0, col=False, shadow=False)
    K.collide((0, 1.0, 0), (.8, 2.0, .7), 'metal'); K.pop()
