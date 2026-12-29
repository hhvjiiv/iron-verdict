"""WHITEOUT - arctic radar station. 78 x 56 m. Radome bunker mid, Quonset huts south, generator hall and antenna field north."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from town import *
DKF = (.15, .16, .17); OR = (.80, .26, .05)
def quonset(K, x0, x1, zc, r, tint, ends=True):
    """half round steel hut along x with open doorways at both ends"""
    n = 14; L = x1 - x0; hh = r * .92; A = [math.pi * i / n for i in range(n + 1)]; pt = lambda a, k: (zc - math.cos(a) * (r + k), math.sin(a) * (hh + k))
    for i in range(n):
        a, b = pt(A[i], 0), pt(A[i + 1], 0); c, d = pt(A[i], -.09), pt(A[i + 1], -.09); w = i in (3, 10)
        segs = [(x0, x1)] if not w else [(x0, x0 + L * .28), (x0 + L * .28 + 1.5, x0 + L * .64), (x0 + L * .64 + 1.5, x1)]
        for u, v in segs: K.quad((v, a[1], a[0]), (u, a[1], a[0]), (u, b[1], b[0]), (v, b[1], b[0]), 'corrlight', tint=tint) if b[0] < zc + 1e-6 and False else K.quad((u, b[1], b[0]), (v, b[1], b[0]), (v, a[1], a[0]), (u, a[1], a[0]), 'corrlight', tint=tint); K.quad((u, c[1], c[0]), (v, c[1], c[0]), (v, d[1], d[0]), (u, d[1], d[0]), 'corrlight', tint=(.8, .8, .78))
    for x in np.linspace(x0 + .3, x1 - .3, 6): K.tube([(x, pt(a, -.14)[1], pt(a, -.14)[0]) for a in A], .035, 'plate', 6, tint=DKF)
    K.slab(x0, zc - r, x1, zc + r, .06, .2, 'planks', side='conc', tint=(.8, .75, .7))
    for x, s in ((x0 + .05, -1), (x1 - .05, 1)):
        ww = 1.5; dh = 2.3
        for sd in (-1, 1):
            p = [(zc + sd * ww / 2, 0)] + [(q[0], q[1]) for q in (pt(a, -.05) for a in (A if sd < 0 else A[::-1])) if (q[0] - zc) * sd > ww / 2 - .01]; top = math.sqrt(max(0, 1 - (ww / 2 / r) ** 2)) * hh; p.append((zc + sd * ww / 2, top)); o = [p[0]] + p[1:]
            for f in (s, -s): q = [(x + f * .05, y, z) for z, y in o]; nn = sum(np.cross(np.array(q[i]) - q[0], np.array(q[i + 1]) - q[0]) for i in range(1, len(q) - 1)); K.poly(q if nn[0] * f > 0 else q[::-1], 'planks', tint=(.62, .36, .26) if f == s else (.75, .72, .66))
        top = hh - .06
        for f in (s, -s): q = [(x + f * .05, dh, zc - ww / 2), (x + f * .05, dh, zc + ww / 2), (x + f * .05, top, zc + ww / 2), (x + f * .05, top, zc - ww / 2)]; nn = np.cross(np.array(q[1]) - q[0], np.array(q[2]) - q[0]); K.quad(*(q if nn[0] * f > 0 else q[::-1]), 'planks', tint=(.62, .36, .26) if f == s else (.75, .72, .66))
        for sd in (-1, 1): K.cbox((x, dh / 2, zc + sd * ww / 2), (.2, dh, .09), 'planks', .01, tint=(.9, .9, .88), col=False)
        K.cbox((x, dh, zc), (.2, .1, ww + .1), 'planks', .01, tint=(.9, .9, .88), col=False)
def dome(K, c, r, tint=(.86, .88, .9)):
    prof = [(r * math.cos(a), r * .5 + r * math.sin(a)) for a in np.linspace(-.45, math.pi / 2, 12)]; prof[-1] = (0, prof[-1][1]); K.lathe([(p[0], p[1] - prof[0][1]) for p in prof], c, 'paint', 26, tint=tint)
    for q in range(8): a = q * math.pi / 4; K.tube([(c[0] + math.cos(a) * (p[0] + .02), c[1] + p[1] - prof[0][1], c[2] + math.sin(a) * (p[0] + .02)) for p in prof[:-1]], .025, 'plate', 5, tint=(.6, .62, .65), caps=False)
    K.collide((c[0], c[1] + r * .6, c[2]), (r * 1.7, r * 1.2, r * 1.7), 'metal')
def make(quick=False):
    K = Kit('whiteout', 47); rg = K.rng
    for m in ('snow', 'snowpatch', 'conc', 'concfloor2', 'corrlight', 'plate', 'planks', 'paint', 'container', 'smoothwall', 'cliff', 'canvas', 'tread', 'rubber', 'tile', 'cladding', 'snowasphalt', 'corr'): K.layer(m)
    def hf(x, z):
        e = np.maximum(np.abs(x) - 40.5, 0) + np.maximum(np.abs(z) - 28.5, 0); b = .10 * np.sin(x * .33 + 1) * np.sin(z * .41) + .05 * np.sin(x * .9) * np.sin(z * .8 + 2); return np.where(e > 0, np.clip(e / 24, 0, 1) ** 1.3 * (6 + 3 * np.sin(x * .1) * np.cos(z * .09 + 1)) + b, b * np.clip((39 - np.abs(x)) / 4, 0, 1) * np.clip((27.5 - np.abs(z)) / 4, 0, 1))
    pads = [(-9, -8, 9, 8), (-26, -24, -8, -12), (9, -24, 26, -12), (-24, 11, -6, 23), (7, 11, 24, 23)]
    def wt(x, z):
        w = np.exp(-((z - 9.4 - .8 * np.sin(x * .2)) / 1.9) ** 2) * .9 + np.exp(-((z + 10 - .7 * np.sin(x * .17)) / 1.9) ** 2) * .9
        return np.clip(w * (np.abs(x) < 41), 0, 1)
    def hf2(x, z):
        h = hf(x, z)
        for a, b, c, d in pads: q = np.maximum(np.maximum(a - x, x - c), np.maximum(b - z, z - d)); h = np.where(q < 0, 0, h * np.clip(q / 2.5, 0, 1))
        return h
    K.terrain(hf2, -44, -32, 44, 32, 1.0, ('snow', 'snowasphalt'), wt, lambda x, z: np.stack([np.ones_like(x)] * 3, 1)); K.lmscale = .22; K.far = True; K.terrain(hf2, -150, -140, 150, 140, 4.5, ('snow', 'snowpatch'), lambda x, z: .3 + .3 * np.sin(x * .06) * np.sin(z * .05), None, skip=lambda x, z: (np.abs(x) < 44) & (np.abs(z) < 32), col=False)
    for i in range(16): a = i / 16 * 6.283 + rg.uniform(-.1, .1); r = rg.uniform(82, 130); x, z = math.cos(a) * r, math.sin(a) * r * .9; nm = 'namaqualand_cliff_02' if i % 2 else 'namaqualand_cliff_01'; K.prop(nm, (x, float(hf(np.array(x), np.array(z))) - 2, z), face_yaw(nm, x, z), rg.uniform(1.8, 3.4), tint=(.86, .92, 1.06), col=None)
    K.far = False; K.lmscale = 1.0
    # ---------------------------------------------------------------- radome bunker, two levels
    house(K, -7.4, -6.2, 7.4, 6.2, [dict(S=[door(4.2, 1.5, 2.3), dict(x=8.6, w=2.8, y0=1.15, y1=1.75, kind='hole'), dict(x=12.6, w=1.8, y0=1.15, y1=1.75, kind='hole')], N=[door(10.6, 1.5, 2.3), dict(x=5.4, w=2.8, y0=1.15, y1=1.75, kind='hole')], E=[door(4.2, 1.5, 2.3), dict(x=2.1, w=2.0, y0=1.15, y1=1.75, kind='hole')], W=[door(6.2, 1.5, 2.3), dict(x=9.8, w=2.0, y0=1.15, y1=1.75, kind='hole')])], 'conc', tint=(.95, .97, 1.0), t=.45, tint_in=(.92, .94, .95), floor='concfloor2', roof='snow', base=None, fh=3.3, stairs=[(0, 6.55, 4.4, 0, 1.3, 4.4, 'l')], parapet=1.0, tint_fl=(.85, .87, .9))
    K.cbox((-1.6, 5.0, -.8), (6.6, 2.9, 6.0), 'conc', .05, tint=(.95, .97, 1.0)); dome(K, (-1.6, 6.45, -.8), 4.1); K.box((-1.6, 6.47, -.8), (7.2, .1, 6.6), 'conc', kind='vb')
    K.wall((-2.4, 5.8), (-2.4, .4), 3.3, 'conc', .2, 0, [door(2.8, 1.4, 2.2)], tint=(.9, .92, .95), cap=False); K.wall((-2.4, .4), (3.2, .4), 3.3, 'conc', .2, 0, [door(3.4, 1.6, 2.2)], tint=(.9, .92, .95), cap=False)
    for x, z in ((-5.6, -5.2), (-4.6, -5.2), (-3.6, -5.2)): rack(K, (x, .03, z), 0)
    K.prop('metal_office_desk', (1.4, .03, -5.0), 180); K.prop('vintage_radio_transceiver', (1.2, .82, -5.1), 0, col=None); K.prop('classic_laptop', (2.0, .82, -5.0), 0, col=None); K.prop('plastic_monobloc_chair_01', (1.4, .03, -3.9), 0); K.sandbags([(-.9, -1.6), (1.1, -1.6)], 4, y=.03); K.prop('old_military_crate', (-5.8, .03, 4.6), 88); K.prop('wooden_military_crate', (-4.4, .03, 5.2), 4); locker(K, (-6.6, .03, 1.6), 90, 3); K.prop('metal_jerrycan', (2.4, .03, 5.4), 30)
    for x, z, on in ((-4.8, 3.2, True), (0.6, 3.4, True), (-3.6, -2.6, True), (3.6, -2.8, True)): fluor(K, x, 3.28, z, 0, on, (.80, .92, 1.0), 3.0)
    K.push((0, 3.55, 0)); K.sandbags([(4.0, -5.4), (6.4, -5.4)], 2); K.sandbags([(-6.6, 3.6), (-6.6, 5.4)], 2); K.prop('exterior_aircon_unit', (4.4, 0, 1.0), 90); K.pop()
    # ---------------------------------------------------------------- quonset huts
    for (x0, x1, zc) in ((-23.0, -7.4, 17.2), (8.4, 23.0, 17.4)):
        quonset(K, x0, x1, zc, 4.3, (.70, .74, .76)); xm = (x0 + x1) / 2
        for q in (.22, .5, .78): fluor(K, x0 + (x1 - x0) * q, 3.55, zc, 0, q != .5 or x0 > 0, (1, .86, .66), 3.0); K.cyl((x0 + (x1 - x0) * q, 3.6, zc), (x0 + (x1 - x0) * q, 3.9, zc), .01, 'plate', 4, tint=DKF)
    for x, z, a in ((-20.6, 14.6, 0), (-17.4, 14.6, 0), (-20.4, 19.8, 0), (-13.0, 19.8, 0)): bunk(K, (x, .06, z), a)
    K.lathe([(.34, 0), (.38, .1), (.38, .8), (.3, .9), (.09, .95), (.09, 4.6)], (-15.0, .06, 17.2), 'plate', 14, tint=(.14, .14, .14)); K.collide((-15.0, .6, 17.2), (.7, 1.2, .7), 'metal'); K.add([(-15.12, .3, 17.59), (-14.88, .3, 17.59), (-14.88, .55, 17.59), (-15.12, .55, 17.59)], [(0, 0, 1)] * 4, [(1, 0, 0)] * 4, [(0, 0)] * 4, [(0, 1, 2), (0, 2, 3)], 0, kind='emis', tint=(1, .42, .1), emis=4, col=False, shadow=False); K.light((-15.0, .6, 18.2), (3.4, 1.3, .4), 5); locker(K, (-10.4, .06, 14.0), 0, 3); K.prop('metal_office_desk', (-9.8, .06, 19.4), 0); K.prop('wooden_military_crate', (-11.6, .06, 16.4), 80)
    for x, z, a, n in ((11.0, 15.4, 0, 0), (13.4, 15.2, 4, 1), (17.0, 19.6, 90, 2), (20.4, 15.4, 90, 3), (19.2, 19.4, 8, 4)): K.prop(['worn_metal_rack', 'old_military_compressor', 'metal_tool_chest', 'portable_generator', 'old_military_crate'][n], (x, .06, z), a)
    crate_stack(K, (14.6, .06, 19.2), 6, 4); K.sandbags([(11.8, 18.0), (13.0, 18.0)], 3, y=.06); barrels(K, (21.6, .06, 18.6), 4)
    # ---------------------------------------------------------------- generator hall and stores, north
    house(K, -25.0, -23.0, -9.4, -13.0, [dict(S=[door(4.0, 3.0, 2.8), win(8.4, 1.8), door(12.8, 1.5, 2.3)], N=[win(3.4), door(9.4, 1.4, 2.3)], E=[door(5.0, 1.5, 2.3), win(8.2, 1.4)], W=[win(3.0, 1.6), door(7.4, 1.4, 2.3)])], 'cladding', tint=(.85, .34, .22), inner='smoothwall', tint_in=(.95, .97, .98), floor='concfloor2', roof='snow', parapet=.45, fh=3.6)
    for x, z in ((-22.0, -20.4), (-18.4, -20.4)): K.push((x, .03, z), 0); K.cbox((0, .85, 0), (2.6, 1.5, 1.3), 'paint', .06, tint=(.70, .52, .10)); K.cbox((0, 1.75, 0), (1.6, .35, .9), 'plate', .04, tint=DKF); K.lathe([(.12, 0), (.12, 1.7)], (.7, 1.8, 0), 'plate', 10, tint=DKF); K.pop()
    K.wall((-14.6, -13.3), (-14.6, -22.7), 3.6, 'smoothwall', .16, 0, [door(4.6, 1.5, 2.3)], tint=(.95, .97, .98), cap=False); locker(K, (-13.8, .03, -21.8), 0, 3); K.prop('steel_frame_shelves_01#unit', (-10.4, .03, -20.6), -90); K.prop('steel_frame_shelves_01#unit', (-10.4, .03, -19.6), -90); K.prop('cardboard_box_01', (-12.4, .03, -15.0), 20); K.prop('cardboard_box_01', (-12.0, .03, -14.4), 60); K.sandbags([(-20.6, -15.8), (-18.4, -15.8)], 4, y=.03)
    for x, z in ((-21.4, -17.6), (-17.0, -17.6), (-12.0, -17.8)): fluor(K, x, 3.56, z, 0, True, (.9, .96, 1), 3.2)
    house(K, 10.0, -23.0, 24.0, -13.4, [dict(S=[win(2.6, 1.8), door(8.8, 1.5, 2.3), win(11.8, 1.8)], N=[door(4.4, 1.4, 2.3), win(9.6, 1.8)], E=[door(6.0, 1.5, 2.3), win(2.4, 1.4)], W=[door(3.6, 1.5, 2.3), win(7.0, 1.4)])], 'cladding', tint=(.24, .40, .56), inner='smoothwall', tint_in=(.96, .97, .96), floor='tile', roof='snow', parapet=.9, fh=3.3, roof_gap=[('S', 1.9, 1.5)], tint_fl=(.95, .97, 1.0))
    K.wall((17.6, -13.7), (17.6, -22.7), 3.3, 'smoothwall', .16, 0, [door(5.4, 1.5, 2.2)], tint=(.96, .97, .96), cap=False); [K.prop('metal_office_desk', (x, .03, z), a) for x, z, a in ((12.2, -21.6, 180), (16.5, -21.6, 180), (22.4, -17.6, 90))]; K.prop('classic_laptop', (12.2, .82, -21.6), 0, col=None); rack(K, (19.0, .03, -22.2), 0); rack(K, (20.0, .03, -22.2), 0); K.prop('plastic_monobloc_chair_01', (12.4, .03, -20.6), 10); K.prop('worn_metal_rack', (23.3, .03, -15.0), -90); K.sandbags([(13.0, -16.4), (15.0, -16.4)], 4, y=.03)
    for x, z in ((13.8, -18.2), (20.8, -18.2)): fluor(K, x, 3.28, z, 0, True, (.9, .96, 1), 3.2)
    K.stairs((17.6, 0, -12.6), 90, 1.35, 3.55, 4.7, 'tread', tint=(.6, .6, .62), solid=False, rail='l', railt=OR); K.slab(10.9, -13.5, 12.92, -11.9, 3.55, .1, 'tread', 'plate', 'plate', tint=(.6, .6, .62)); K.railing([(12.9, -11.95), (10.95, -11.95), (10.95, -13.3)], y=3.55, tint=OR); [K.cyl((x, 0, -12.0), (x, 3.5, -12.0), .05, 'plate', 8, tint=DKF) for x in (11.0, 12.8)]
    K.push((0, 3.55, 0)); K.push((20.6, 0, -19.4), 150); dish(K, (0, 0, 0), 1.7); K.pop(); K.prop('exterior_aircon_unit', (13.0, 0, -20.4), 0); K.sandbags([(15.6, -14.2), (18.0, -14.2)], 2); K.pop()
    # antenna field
    for x, z, h_ in ((-2.0, -20.0, 17), (4.6, -24.6, 14)):
        for sx, sz in ((-.45, -.35), (.45, -.35), (0, .5)): K.cyl((x + sx, 0, z + sz), (x + sx * .4, h_, z + sz * .4), .035, 'plate', 6, tint=(.75, .16, .08))
        for i in range(int(h_ / .9)):
            k = 1 - .6 * i * .9 / h_; y = .5 + i * .9; p = [(x + a * k, y, z + b * k) for a, b in ((-.45, -.35), (.45, -.35), (0, .5))]
            for a, b in zip(p, p[1:] + p[:1]): K.cyl(a, b, .016, 'plate', 5, tint=(.75, .16, .08) if i % 6 < 3 else (.88, .88, .88), caps=False)
        K.collide((x, 1.5, z), (1.0, 3, .9), 'metal'); [cable_run(K, [(x, h_ * .8, z), (x + math.cos(a) * 9, .1, z + math.sin(a) * 9)], .012, .0) for a in (.6, 2.7, 4.8)]
    # ---------------------------------------------------------------- yard
    helicopter(K, (29.6, .02, -17.4), 118, (.62, .24, .08)); truck(K, (-28.6, 0, 8.4), 96, (.74, .76, .78), canvas=(.80, .80, .78)); jeep(K, (28.4, 0, 9.6), -72, (.74, .76, .78), gun=False); fuel_tank(K, (-31.0, 0, -7.4), 90, 5.6, 1.15, (.80, .82, .84)); fuel_tank(K, (31.4, 0, 2.6), 90, 5.6, 1.15, (.80, .82, .84))
    K.container((-13.0, 0, 1.4), 92, (.72, .30, .10)); K.container((13.4, 0, -1.6), 88, (.20, .34, .48)); K.container((-15.6, 0, -6.4), 0, (.70, .72, .74), open_=True); K.container((16.4, 0, 7.4), 2, (.70, .28, .10), open_=True); K.container((-29.0, 0, 20.4), 90, (.26, .38, .30)); K.container((29.2, 0, 21.4), 84, (.72, .30, .10))
    for x, z, a in ((-9.6, 9.4, 30), (9.8, 9.2, -20), (-20.0, 5.6, 80), (20.4, .6, 100), (-5.2, -10.2, 6), (4.6, -9.8, -8), (0.4, 12.4, 0), (-24.4, -4.0, 88), (24.6, -6.2, 94)): K.prop('concrete_road_barrier' if a % 20 else 'concrete_road_barrier_02', (x, 0, z), a, tint=(1.0, 1.05, 1.12))
    K.sandbags([(-3.2, 9.8), (-1.0, 9.8)], 5, tint=(1.1, 1.15, 1.22)); K.sandbags([(1.6, -9.6), (3.4, -9.6)], 5, tint=(1.1, 1.15, 1.22)) if False else None; crate_stack(K, (-19.4, 0, .6), 20, 5); crate_stack(K, (20.8, 0, -8.6), -14, 5); crate_stack(K, (1.6, 0, 18.4), 50, 5); barrels(K, (-7.6, 0, 11.4), 5); barrels(K, (8.4, 0, -11.2), 5); K.prop('wooden_military_crate', (0.6, 0, -14.0), 20); big_crate(K, (-.6, 0, 22.6), 14); big_crate(K, (-2.6, 0, -15.0), -8)
    for sx in (-1, 1): K.twall((sx * 25.4, 0, 12.4), 90, 3, 3.0, tint=(.98, 1.02, 1.08)); K.twall((sx * 25.6, 0, -11.2), 90, 2, 3.0, tint=(.98, 1.02, 1.08))
    watchtower(K, (-35.4, 0, -23.4), 45, 6.0, (.92, .95, 1.0), roofmat='corr'); watchtower(K, (35.4, 0, 23.4), 225, 6.0, (.92, .95, 1.0), roofmat='corr')
    for x, z, a in ((-27, -25.8, 0), (27, 25.8, 180), (0, 26.0, 180), (-28, 25.8, 180)): light_mast(K, (x, 0, z), a)
    camo_shelter(K, (-19.8, 0, -7.2) if False else (27.6, 0, -5.6), 4, 6.0, 5.0, 2.7, leaf='camonet_snow')
    for sz in (-1, 1): K.fence([(-40, sz * 27.8), (40, sz * 27.8)], 2.9); K.collide((0, 5, sz * 27.7), (84, 10, .6), 'none')
    for sx in (-1, 1): K.fence([(sx * 39.6, -27.8), (sx * 39.6, 27.8)], 2.9); K.collide((sx * 39.4, 5, 0), (.6, 10, 56), 'none')
    for _ in range(150):
        a, r = rg.uniform(0, 6.283), rg.uniform(44, 118); x, z = math.cos(a) * r, math.sin(a) * r * .85
        if abs(x) < 43 and abs(z) < 31: continue
        tree(K, (x, float(hf(np.array(x), np.array(z))) - .15, z), rg.uniform(6, 13), 'pine_snow' if rg.random() < .8 else 'pine', tint=(.95, 1.0, 1.05), n=2 if r > 70 else 3, col=False)
    for x, z, h_ in ((-33, 25, 7), (34.6, -25, 8), (-37.4, 2, 6), (37.2, 14.8, 7), (12.0, 25.4, 6.5), (-12.6, 25.6, 7)): tree(K, (x, 0, z), h_, 'pine_snow')
    for x, z, s in ((-29.4, -24.4, .9), (31.0, 26.0, .8), (-37, 14, .6), (37.6, -10, .7), (6.0, 24.8, .6)): K.prop('namaqualand_boulder_03', (x, -.2, z), rg.uniform(0, 360), s, tint=(.86, .93, 1.08), col='hull')
    for x, z, s in ((-41.4, -29, 1.4), (42, 28, 1.4), (-42, 27, 1.2), (41.6, -29.4, 1.3)): K.prop('rock_face_02', (x, -.5, z), face_yaw('rock_face_02', x, z), s, tint=(.84, .92, 1.08), col='hull')
    # drifts against walls
    for x, z, sx, sz, a in ((-8.4, 0, 1.6, 9, 0), (8.4, -2, 1.5, 7, 0), (0, 7.2, 10, 1.6, 0), (-17, -11.9, 12, 1.4, 0), (15.0, 12.6, 9, 1.0, 0), (-15, 12.2, 9, 1.0, 0), (17.5, -24.2, 12, 1.6, 0), (-13.0, 4.9, 2.2, 2.0, 0), (16.4, 9.0, 5.6, 1.6, 0)): K.lathe([(1.0, 0), (.86, .10), (.6, .24), (.3, .33), (0, .36)], (x, -.04, z), 'snow', 16, R=np.diag([sx / 2, 1, sz / 2]), smooth=True, col=None)
    D = K.decal
    for i in range(30): x, z = rg.uniform(-37, 37), rg.uniform(-26, 26); D((x, 0, z), (rg.uniform(1.4, 3.2),) * 2, rg.choice(['dirt', 'snow', 'oil', 'gravel'], p=[.3, .4, .12, .18]), rot=rg.uniform(0, 360), alpha=.6)
    for x, z, a in ((-20, 9.4, 90), (-8, 10.0, 86), (8, 9.8, 94), (22, 9.0, 88), (-18, -10.4, 90), (0, -10.6, 92), (18, -9.8, 88)): D((x, 0, z), (2.4, 10.0), 'tires', rot=a, alpha=.55)
    D((29.6, 0, -17.4), (9, 9), 'heli', alpha=.7); D((-7.64, 2.4, -3.2), (1.6, 1.6), 'vanguard', n=(-1, 0, 0)); D((7.64, 2.4, 3.6), (1.6, 1.6), 'crimson', n=(1, 0, 0)); D((2.0, 1.8, 6.44), (1.3, 1.3), 'restricted', n=(0, 0, 1)); D((-12.6, 1.7, -12.84), (1.3, 1.3), 'danger', n=(0, 0, 1)); D((-7.64, 1.4, 2.4), (1.5, 1.5), 'bullets', n=(-1, 0, 0)); D((7.64, 1.4, -4.4), (1.5, 1.5), 'bullets', n=(1, 0, 0)); paint(K, 'STATION 4', (-17.2, 3.1, -12.82), 0, .62, (.88, .88, .86)); paint(K, 'LAB', (20.8, 2.75, -13.2), 0, .6, (.88, .88, .86))
    for a, b, o in (((-7.4, 6.2), (7.4, 6.2), (0, 0, 1)), ((7.4, 6.2), (7.4, -6.2), (1, 0, 0)), ((7.4, -6.2), (-7.4, -6.2), (0, 0, -1)), ((-7.4, -6.2), (-7.4, 6.2), (-1, 0, 0))): leaks(K, a, b, 3.4, o, 4, h=2.0, imgs=('leak_dark', 'leak_soft'))
    M = K.meta
    M['spawns'] = {'a': [[-34.5, 0, -12.8, 90], [-33.4, 0, -11.4, 90], [-36, 0, 1.4, 90], [-34, 0, 3.4, 90], [-36.4, 0, 5.4, 90], [-35, 0, 12.0, 90], [-33.6, 0, 14.2, 90], [-36.2, 0, 17.0, 90], [-34.4, 0, 22.4, 90], [-32.2, 0, -20.4, 90]], 'b': [[35, 0, 13, -90], [33.4, 0, 14.6, -90], [36, 0, -1.4, -90], [34.4, 0, 6.6, -90], [36.4, 0, 8.6, -90], [35, 0, -7.0, -90], [36.2, 0, -5.0, -90], [36.2, 0, 17.0, -90], [34.4, 0, 19.4, -90], [35.6, 0, -11.4, -90]],
                   'ffa': [[-34.35, 0, 3.85, 90], [35, 0, 7, -90], [-4.6, .03, 3.0, 0], [3.4, .03, -3.0, 0], [-15.4, .06, 16.2, 0], [15.6, .06, 17.2, 0], [-17, .03, -18, 180], [14.4, .03, -18.6, 180], [0, 0, 24.6, 0], [0.6, 0, -24.8, 180], [-27, 0, -14.6, 90], [22, 0, 25.2, 0], [-26.4, 0, 24.6, 90], [24.6, 0, -25.6, 180], [5.4, 3.55, -3.4, 0]]}
    M['points'] = {'dom': [['A', [-19.6, 0, 3.4], 3.3], ['B', [0.4, .03, 2.6], 3.2], ['C', [20.2, 0, 4.0], 3.3]], 'hp': [[[0, .03, 0], [6.4, 5.2]], [[-15.2, .06, 17.2], [5.0, 3.4]], [[15.6, .03, -18.2], [5.6, 4.0]], [[15.8, .06, 17.4], [5.0, 3.4]], [[-17.4, .03, -18.0], [6.0, 4.2]]], 'snd': [['A', [-12.0, .03, -17.6], 2.5], ['B', [15.2, .06, 17.4], 2.5]]}
    M['snd_attack'] = 'b' if False else 'a'; M['pano'] = [[0, 2, 9.6], [-1.6, 1.8, 2.8], [2, 1.8, -3], [-20, 2, 0], [21, 2, 0], [-15, 1.8, 17.2], [15.6, 1.8, 17.4], [-17, 1.9, -17.6], [14, 1.8, -18.4], [0, 2, -13]]; M['title'] = 'WHITEOUT'; M['blurb'] = 'Arctic radar station'; M['ambience'] = 'snow'; return K
SKY = dict(hdr='passendorf_snow', sun_az=-52, sun_el=24, sun=(2.7, 2.45, 2.1), ambient=.78, ambient_tint=(.96, .99, 1.06), display=.95, sun_ang=.01)
ENV = dict(bounds=[(-42, -.5, -30), (42, 12.0, 30)], probe=(2.0, 1.5, 2.0), fog=(.70, .77, .88, .0052), fog2=(.30, .24, .16, .05), exposure=1.0, haze=(.78, .84, .93, .45), grade=[.82, 1.02, .16, 0.0], tint=[1, 1, 1])
if __name__ == '__main__':
    q = '-q' in sys.argv; K = make(q); K.build(None, dict(texels=7.6, atlas=(2048, 2048), tex='-t' not in sys.argv, bake=[24, 2, 48, 10, 3] if q else [64, 3, 224, 32, 3]), SKY, ENV)
