"""FOUNDRY 9 - dead steelworks under a rail yard sunset. 78 x 54 m. Casting hall in the middle, rail yard north, offices and tank farm south."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from town import *
from fronts import front
from dress import *
DKF = (.15, .16, .17); YL = (.75, .55, .12)
def track(K, x0, x1, z):
    m = int((x1 - x0) / 7)  # ballast bed
    for i in range(m):
        a, b = x0 + (x1 - x0) * i / m, x0 + (x1 - x0) * (i + 1) / m
        for za, ya, zb, yb in ((2.15, -.02, 1.55, .055), (1.55, .055, -1.55, .055), (-1.55, .055, -2.15, -.02)): K.quad((a, ya, z + za), (b, ya, z + za), (b, yb, z + zb), (a, yb, z + zb), 'gravelfloor', tint=(.70, .66, .62), col=False)
    for i in range(int((x1 - x0) * 1.3)): s_ = 1 if i % 2 else -1; stone(K, (K.rng.uniform(x0, x1), .03, z + s_ * K.rng.uniform(.9, 2.3)), K.rng.uniform(.07, .17), 'gravelfloor', (1.0, .95, .9))
    for i in range(int((x1 - x0) / .72)): K.box((x0 + .36 + i * .72, .03, z), (.24, .12, 2.5), 'planks', kind='vb', tint=(.42, .36, .32), col=False)
    for s in (-.72, .72): K.box(((x0 + x1) / 2, .13, z + s), (x1 - x0, .13, .07), 'rust', kind='vb', tint=(.7, .6, .55), col=False, grid=3.0)
def wagon(K, c, yaw, tint, kind='box'):
    K.push(c, yaw); L = 9.6
    for x in (-3.4, 3.4):
        for q in (-.8, .8):
            for s in (-.72, .72): K.lathe([(0, -.05), (.43, -.05), (.43, .05), (0, .05)], (x + q, .56, s), 'rust', 16, R=rotX(math.pi / 2), tint=(.55, .5, .48))
        K.cbox((x, .62, 0), (2.4, .26, 1.9), 'plate', .02, tint=(.12, .11, .11), col=False)
    K.cbox((0, 1.0, 0), (L, .22, 2.7), 'plate', .02, tint=(.16, .15, .15)); K.collide((0, .5, 0), (L, .9, 1.7), 'metal')
    if kind == 'box':
        K.push((0, 1.11, 0)); W = dict(inner='planks', t=.1, tint=tint, tint_in=(.6, .52, .45), cap=False); K.wall((-L / 2 + .1, 1.32), (L / 2 - .1, 1.32), 2.6, 'container', open_=[dict(x=L / 2 - .1, w=2.2, y0=0, y1=2.3, kind='door')], **W); K.wall((L / 2 - .1, -1.32), (-L / 2 + .1, -1.32), 2.6, 'container', open_=[dict(x=L / 2 - .1, w=2.2, y0=0, y1=2.3, kind='door')], **W); K.wall((L / 2 - .1, 1.32), (L / 2 - .1, -1.32), 2.6, 'container', **W); K.wall((-L / 2 + .1, -1.32), (-L / 2 + .1, 1.32), 2.6, 'container', **W); K.slab(-L / 2, -1.45, L / 2, 1.45, 2.75, .12, 'corrworn', 'planks', 'plate', tint=(.6, .55, .5)); K.pop()
        for s in (1, -1): K.cbox((1.9, 2.3, s * 1.42), (2.1, 2.25, .06), 'container', .01, tint=tuple(np.array(tint) * .8), col=False); K.box((0, .55, s * 1.75), (1.6, .2, .6), 'planks', tint=(.6, .5, .42)); K.box((0, .24, s * 2.15), (1.6, .2, .6), 'planks', tint=(.6, .5, .42))
    elif kind == 'tank': K.push((0, 0, 0)); K.lathe([(0, -4.4), (.9, -4.25), (1.25, -3.8), (1.25, 3.8), (.9, 4.25), (0, 4.4)], (0, 2.45, 0), 'rust', 24, R=rotZ(math.pi / 2), tint=tint); K.lathe([(.4, 0), (.4, .3), (.3, .36), (0, .38)], (0, 3.66, 0), 'plate', 14, tint=DKF); K.collide((0, 2.4, 0), (8.6, 2.5, 2.2), 'metal'); K.pop()
    else:
        for s in (1, -1): K.cbox((0, 1.75, s * 1.3), (L, 1.3, .08), 'rust', .01, tint=tint)
        for s in (1, -1): K.cbox((s * (L / 2 - .04), 1.75, 0), (.08, 1.3, 2.6), 'rust', .01, tint=tint)
        for i in range(9): K.prop('namaqualand_boulder_05', (-3.8 + i * .95, 1.3, K.rng.uniform(-.4, .4)), K.rng.uniform(0, 360), .8, tint=(.32, .32, .34), col=None)
    K.pop()
def make(quick=False):
    K = Kit('foundry', 31); rg = K.rng
    for m in ('gravelfloor', 'wornasphalt', 'brickf', 'conc', 'corrworn', 'rust', 'plate', 'concfloor2', 'planks', 'container', 'tread', 'grate', 'smoothwall', 'paint', 'bitumen', 'canvas', 'rubber', 'tile', 'peel', 'mudleaves', 'greenmetal', 'bark', 'rock'): K.layer(m)
    hf = lambda x, z: np.where((np.abs(x) > 41) | (np.abs(z) > 29), .04 * np.sin(x * .5) * np.cos(z * .4), 0.0); K.terrain(hf, -44, -31, 44, 31, 1.4, ('wornasphalt', 'gravelfloor'), lambda x, z: np.clip(np.where(z < -12.6, 1.0, .35 + .5 * np.sin(x * .3) * np.sin(z * .4 + 1)), 0, 1), lambda x, z: np.stack([1.0 + .10 * np.sin(x * .3) + .07 * np.sin(z * .53 + x * .11)] * 3, 1) * np.array([1.22, 1.16, 1.10]))['wet'] = .62
    K.lmscale = .22; K.far = True; K.terrain(hf, -120, -100, 120, 100, 5.0, ('gravelfloor', 'mudleaves'), lambda x, z: .5 + .5 * np.sin(x * .08) * np.sin(z * .07), None, skip=lambda x, z: (np.abs(x) < 44) & (np.abs(z) < 31), col=False); K.far = False; K.lmscale = 1.0
    # ---------------------------------------------------------------- casting hall
    X0, X1, Z0, Z1, H, HR = -17.0, 17.0, -11.6, 6.4, 8.2, 11.0; hw = lambda n, L: [dict(x=L * (i + .5) / n, w=L / n - 1.3, y0=5.0, y1=7.2, kind='window', glass='broken' if i % 2 else 'dirty', mull=4, trans=(.5,), sill='plate', sillt=DKF) for i in range(n)]; LX = X1 - X0; LZ = Z1 - Z0
    kw = dict(tint=(.86, .76, .70), tint_in=(.86, .84, .80), tbase=(.78, .63, .57))
    wall2(K, (X0, Z1), (X1, Z1), 3.2, H, 'brickf', 'corrworn', 'brickf', 'corrworn', open_=[dict(x=7.6, w=3.0, y0=0, y1=3.0, kind='door'), dict(x=17.0, w=1.5, y0=0, y1=2.4, kind='door'), dict(x=26.4, w=3.0, y0=0, y1=3.0, kind='door'), dict(x=12.4, w=2.2, y0=1.0, y1=2.4, kind='window', mull=2), dict(x=21.6, w=2.2, y0=1.0, y1=2.4, kind='window', mull=2)] + hw(6, LX), **kw)
    wall2(K, (X1, Z0), (X0, Z0), 3.2, H, 'brickf', 'corrworn', 'brickf', 'corrworn', open_=[dict(x=7.6, w=3.0, y0=0, y1=3.0, kind='door'), dict(x=26.4, w=3.0, y0=0, y1=3.0, kind='door'), dict(x=17.0, w=2.4, y0=.9, y1=2.4, kind='window', mull=2)] + hw(6, LX), **kw)
    for x, s in ((X0, -1), (X1, 1)): a, b = ((x, Z0), (x, Z1)) if s < 0 else ((x, Z1), (x, Z0)); wall2(K, a, b, 3.2, H, 'brickf', 'corrworn', 'brickf', 'corrworn', open_=[dict(x=LZ / 2, w=5.0, y0=0, y1=4.6, kind='door', fw=.18), dict(x=2.8 if s < 0 else LZ - 2.8, w=1.5, y0=0, y1=2.4, kind='door')] + [dict(x=q, w=2.0, y0=5.2, y1=7.0, kind='window', glass='broken', mull=3) for q in (3.4, LZ - 3.4)], **kw)
    for x, s in ((X0, -1), (X1, 1)):
        for o in (.07, -.07): f = s if o > 0 else -s; p = [(x + s * o, H, Z1), (x + s * o, H, Z0), (x + s * o, HR, (Z0 + Z1) / 2)]; n = np.cross(np.array(p[1]) - p[0], np.array(p[2]) - p[0]); K.poly(p if n[0] * f > 0 else p[::-1], 'corrworn', tint=(.9, .82, .76))
        for q in (-1, 1): K.cbox((x + s * .28, 2.3, (Z0 + Z1) / 2 + q * 3.9), (.09, 4.6, 2.6), 'greenmetal', .015, tint=(.9, .9, .9))
    zc = (Z0 + Z1) / 2; sl = (HR - H) / ((Z1 - Z0) / 2); gone = {(2, 0), (3, 0), (3, 1), (7, 1), (8, 1), (8, 2), (11, 0), (5, 2)}
    for (xa, xb, z, zr, hol) in ((X0 - .4, X1 + .4, Z1 + .5, zc, {(i, 1) for i in (1, 4, 10, 12)} | {(6, 0), (6, 1), (7, 1), (2, 2)}), (X1 + .4, X0 - .4, Z0 - .5, zc, {(i, 1) for i in (2, 5, 9)} | {(3, 0), (3, 1), (4, 1), (11, 2)})): gable(K, (xa, H - .5 * sl + .07, z), (xb, H - .5 * sl + .07, z), (xb, HR + .07, zr), (xa, HR + .07, zr), 'corrworn', 'corrworn', 14, 3, hol, (.92, .84, .78), (.7, .68, .66), glass=False)
    st = (.36, .33, .31); a = math.atan2(HR - H, (Z1 - Z0) / 2); Ls = math.hypot(HR - H, (Z1 - Z0) / 2)
    for i in range(8):
        x = X0 + .3 + (LX - .6) * i / 7
        for z, s in ((Z0 + .3, 1), (Z1 - .3, -1)): K.cbox((x, H / 2, z), (.26, H, .34), 'rust', .012, tint=st, uvscale=.7); K.collide((x, H / 2, z), (.28, H, .36), 'metal')
        for s in (1, -1): K.cbox((x, (H + HR) / 2 - .2, zc + s * (Z1 - Z0) / 4), (.16, .32, Ls), 'rust', .01, R=rotX(s * a), tint=st, col=False, uvscale=.7)
        K.cbox((x, H - .1, zc), (.12, .14, Z1 - Z0 - .6), 'rust', .01, tint=st, col=False)
        for q in (-.5, 0, .5): K.cyl((x, H, zc + q * 8), (x, H + (HR - H) * (1 - abs(q)) - .2, zc + q * 8), .035, 'rust', 6, tint=st)
    for z in (Z0 + .8, Z1 - .8): K.box((0, 6.5, z), (LX - .8, .4, .3), 'rust', kind='vb', tint=(.7, .52, .12), col=False, grid=3)
    K.push((-5.6, 6.7, zc), 90); K.prop('overhead_crane', (0, 0, 0), 0, 1.36, col=None); K.pop()
    # furnace and moulds
    K.push((0, 0, -3.0)); K.lathe([(2.5, 0), (2.5, .5), (2.15, .6), (2.15, 3.0), (2.35, 3.05), (2.35, 3.35), (2.0, 3.45), (1.6, 4.9), (1.0, 5.7), (1.0, 9.6)], (0, 0, 0), 'rust', 28, tint=(.62, .52, .48)); K.collide((0, 2.2, 0), (4.2, 4.4, 2.2), 'metal'); K.collide((0, 2.2, 0), (2.2, 4.4, 4.2), 'metal'); K.collide((0, 2.2, 0), (4.2, 4.4, 2.2), 'metal', yaw=45); K.collide((0, 2.2, 0), (4.2, 4.4, 2.2), 'metal', yaw=-45)
    for q in (1.2, 2.2): K.lathe([(2.16, q), (2.26, q + .02), (2.26, q + .14), (2.16, q + .16)], (0, 0, 0), 'plate', 28, tint=(.2, .19, .19), caps=False)
    for ang in (90, -90): K.push((0, 0, 0), ang); K.cbox((0, 1.1, 2.2), (1.2, 1.1, .3), 'plate', .03, tint=(.12, .11, .11), col=False); K.add([(-.42, .75, 2.37), (.42, .75, 2.37), (.42, 1.45, 2.37), (-.42, 1.45, 2.37)], [(0, 0, 1)] * 4, [(1, 0, 0)] * 4, [(0, 0)] * 4, [(0, 1, 2), (0, 2, 3)], 0, kind='emis', tint=(1, .32, .06), emis=4.0, col=False, shadow=False); K.light((0, 1.2, 2.9), (7, 2.4, .6), 8); K.pop()
    K.pop()
    for x, z, a in ((-8.4, -8.6, 0), (-11.0, -8.6, 0), (8.6, -8.4, 0), (11.4, -8.4, 0)): K.push((x, 0, z), a); K.cbox((0, .45, 0), (1.9, .9, 1.3), 'rust', .05, tint=(.55, .48, .44)); K.cbox((0, .92, 0), (1.5, .08, .9), 'concfloor2', .01, tint=(.3, .28, .26), col=False); K.pop()
    for x, z, a in ((-5.8, 2.6, 0), (6.2, 2.4, 0)): K.push((x, 0, z), a); K.lathe([(.7, 0), (.95, .1), (1.05, 1.5), (1.15, 1.55), (1.1, 1.65), (.95, 1.6), (.85, .4), (0, .36)], (0, .35, 0), 'rust', 20, tint=(.5, .42, .38)); K.collide((0, 1.0, 0), (1.9, 2.0, 1.9), 'metal'); [K.cbox((s * .6, .2, 0), (.2, .4, 1.6), 'plate', .02, tint=DKF, col=False) for s in (1, -1)]; K.pop()
    crate_stack(K, (-13.4, 0, 3.0), 10, 5); crate_stack(K, (13.6, 0, 2.6), -20, 5); barrels(K, (-14.6, 0, -9.2), 5); barrels(K, (15.4, 0, 5.0), 4); K.prop('old_military_compressor', (3.6, 0, 4.4), 180); K.prop('hand_truck', (-12.2, 0, 5.4), 30); K.prop('industrial_storage_cart', (9.6, 0, -.4), 70); K.sandbags([(-10.0, -1.4), (-10.0, 1.0)], 5); K.sandbags([(10.4, -4.2), (10.4, -2.2)], 5)
    # catwalk loop at 3.6 m
    CY = 3.6; cw = dict(tint=(.55, .5, .46)); K.slab(X0 + .6, Z0 + .6, X1 - .6, Z0 + 2.1, CY, .1, 'grate', 'plate', 'plate', **cw); K.slab(X0 + .6, Z0 + 2.1, X0 + 2.1, -5.4, CY, .1, 'grate', 'plate', 'plate', **cw); K.slab(X1 - 2.1, Z0 + 2.1, X1 - .6, -5.4, CY, .1, 'grate', 'plate', 'plate', **cw); K.slab(-.75, Z0 + 2.1, .75, -5.5, CY, .1, 'grate', 'plate', 'plate', **cw)
    for p in ([(X0 + 2.1, -6.86), (X0 + 2.1, Z0 + 2.1), (-.75, Z0 + 2.1), (-.75, -5.6)], [(.75, -5.6), (.75, Z0 + 2.1), (X1 - 2.1, Z0 + 2.1), (X1 - 2.1, -6.86)]): K.railing(p, y=CY, tint=YL)
    K.stairs((X0 + 7.1, 0, -6.1), 90, 1.4, CY, 5.0, 'tread', tint=(.5, .48, .46), solid=False, rail='both', railt=YL); K.stairs((X1 - 7.1, 0, -6.1), -90, 1.4, CY, 5.0, 'tread', tint=(.5, .48, .46), solid=False, rail='both', railt=YL)
    for s in (1, -1): K.railing([(s * (X0 + .65), -5.45), (s * (X0 + 2.05), -5.45)], y=CY, tint=YL)
    for x in (-12, -6, 6, 12): K.cyl((x, 0, Z0 + 2.0), (x, CY - .1, Z0 + 2.0), .07, 'rust', 8, tint=st); K.collide((x, 1.7, Z0 + 2.0), (.16, 3.4, .16), 'metal')
    K.cbox((-3.4, CY + 1.2, Z0 + .70), (1.4, 1.0, .20), 'plate', .03, tint=(.28, .34, .30), col=False); K.cbox((8.4, CY + 1.2, Z0 + .70), (1.2, 1.0, .20), 'plate', .03, tint=(.28, .34, .30), col=False)
    pipes(K, [(-16.4, 7.4, 5.4), (16.4, 7.4, 5.4)], .16, 2, .45, (.55, .42, .34)); pipes(K, [(1.0, 5.2, -3.0), (6.0, 5.2, -3.0), (6.0, 5.2, -11.0)], .2, 1, tint=(.5, .4, .34))
    # ---------------------------------------------------------------- rail yard
    track(K, -42, 42, -17.4); track(K, -42, 42, -23.0)
    wagon(K, (-9.0, 0, -17.4), 0, (.46, .20, .13)); wagon(K, (4.4, 0, -17.4), 0, (.30, .32, .34), 'hopper'); wagon(K, (21.0, 0, -17.4), 0, (.22, .30, .26)); wagon(K, (-22.6, 0, -23.0), 0, (.34, .33, .32), 'tank'); wagon(K, (-3.0, 0, -23.0), 0, (.40, .28, .18)); wagon(K, (12.0, 0, -23.0), 0, (.36, .20, .16), 'tank'); wagon(K, (27.0, 0, -23.0), 0, (.30, .30, .31), 'hopper')
    for x, z, a in ((-24.6, -14.6, 0), (14.0, -14.4, 5), (-1.4, -14.0, 92), (30.0, -16.0, 80)): K.prop('concrete_road_barrier', (x, 0, z), a)
    crate_stack(K, (-16.8, 0, -14.6), 12, 4); barrels(K, (12.8, 0, -13.9), 5); K.container((-31.0, 0, -15.8), 90, (.38, .20, .12), open_=True)
    # ---------------------------------------------------------------- office block (south west)
    house(K, -19.0, 12.0, -6.0, 21.6, [dict(N=[win(2.4, 1.6), door(6.4, 1.4, 2.3), win(10.4, 1.6)], E=[door(2.5, 1.5, 2.3), win(8.0, 1.2)], S=[win(3.4), door(9.6, 1.4, 2.3)], W=[door(3.4, 1.4, 2.3), win(7.2)]), dict(N=[win(2.4, 1.8, .85, 2.1), win(6.4, 1.8, .85, 2.1), win(10.4, 1.8, .85, 2.1)], E=[door(2.6, 1.3, 2.2), win(7.4, 1.6, .85, 2.1)], S=[win(4.0, 1.6, .85, 2.1), win(9.4, 1.6, .85, 2.1)], W=[win(4.6, 1.8, .85, 2.1)])],
          'brickf', tint=(.76, .60, .54), inner='peel', tint_in=(.95, .95, .9), floor='concfloor2', stairs=[(0, -18.2, 20.4, 0, 1.35, 4.6, 'r')], tint_fl=(.8, .78, .74))
    K.wall((-13.6, 21.3), (-13.6, 16.8), 3.2, 'peel', .15, 0, [door(2.6, 1.3, 2.2)], tint=(.9, .92, .88), cap=False); K.push((0, 3.45, 0)); K.wall((-12.4, 21.3), (-12.4, 12.3), 3.2, 'peel', .15, 0, [door(3.0, 1.3, 2.2), door(7.4, 1.2, 2.2)], tint=(.9, .92, .88), cap=False); K.prop('metal_office_desk', (-9.0, 0, 19.6), 0); K.prop('metal_office_desk', (-9.6, 0, 14.0), 90); locker(K, (-12.0, 0, 16.8), 90, 3); K.prop('plastic_monobloc_chair_01', (-8.6, 0, 18.4), 160); K.prop('cardboard_box_01', (-15.6, 0, 13.4), 10); K.prop('steel_frame_shelves_01#unit', (-16.6, 0, 12.6), 0); K.sandbags([(-10.2, 13.0), (-8.4, 13.0)], 3) if False else None; K.pop()
    locker(K, (-6.6, .03, 17.4), -90, 3); K.prop('metal_office_desk', (-11.9, .03, 20.5), 180); K.prop('old_military_crate', (-15.6, .03, 13.2), 6); K.prop('trashbag', (-8.0, .03, 20.8), 0); K.sandbags([(-12.2, 14.0), (-10.4, 14.0)], 4, y=.03)
    for x, y, z in ((-10.0, 3.18, 16.8), (-16.0, 3.18, 15.0), (-9.4, 6.62, 16.8), (-15.6, 6.62, 16.8)): fluor(K, x, y, z, 0, y < 4 or x > -12, (1, .88, .68), 2.8)
    K.stairs((-5.4 + .1, 0, 18.4 + 2.4), 0, 1.3, 3.45, 4.4, 'tread', tint=(.5, .48, .46), solid=False, rail='r', railt=YL) if False else None; K.slab(-5.85, 13.6, -4.3, 15.6, 3.45, .1, 'tread', 'plate', 'plate', tint=(.5, .48, .46)); K.stairs((-5.05, 0, 20.3), 0, 1.3, 3.45, 4.7, 'tread', tint=(.5, .48, .46), solid=False, rail='r', railt=YL); K.railing([(-4.35, 15.6), (-4.35, 13.65), (-5.8, 13.65)], y=3.45, tint=YL); [K.cyl((x, 0, 13.75), (x, 3.4, 13.75), .05, 'rust', 8, tint=st) for x in (-4.4, -5.7)]
    # ---------------------------------------------------------------- tank farm (south east)
    for x, z, r, hh in ((9.4, 14.6, 2.5, 6.0), (15.6, 14.4, 2.5, 6.0), (12.6, 20.2, 2.5, 6.0), (21.6, 18.0, 1.8, 7.4)):
        K.lathe([(r + .25, 0), (r + .25, .35), (r, .4), (r, hh), (r * .96, hh + .12), (0, hh + r * .28)], (x, 0, z), 'rust', 28, tint=K.jitter((.80, .70, .60), .12)); [K.collide((x, hh / 2, z), (r * 1.95, hh, r * .82), 'metal', yaw=q) for q in (0, 45, 90, 135)]
        for q in (.33, .66): K.lathe([(r + .005, hh * q), (r + .06, hh * q + .02), (r + .06, hh * q + .1), (r + .005, hh * q + .12)], (x, 0, z), 'plate', 28, tint=(.4, .33, .28), caps=False)
    K.ladder((9.4, 0, 12.0 - .04), 0, 6.1); pipes(K, [(9.4, 1.0, 11.2), (22.4, 1.0, 11.2), (22.4, 1.0, 23.0)], .2, 2, .5, (.6, .46, .34)); K.collide((15.9, .7, 11.2), (13.4, 1.4, .8), 'metal') if False else [K.collide((x, .6, 11.2), (.5, 1.2, .9), 'metal') for x in (11, 15, 19)]; K.collide((13.6, 1.0, 11.2), (8.2, .5, .9), 'metal'); K.collide((20.4, 1.0, 11.2), (3.4, .5, .9), 'metal')
    for x in (11, 15, 19): K.cbox((x, .45, 11.2), (.3, .9, 1.2), 'conc', .02)
    pipes(K, [(12.6, 5.4, 17.6), (12.6, 5.4, 6.6)], .18, 1, tint=(.55, .42, .32)); K.container((27.4, 0, 14.4), 90, (.20, .26, .22)); K.container((-26.6, 0, 14.6), 90, (.42, .22, .14), open_=True); K.container((-26.6, 2.59, 14.2), 96, (.34, .33, .30)); crate_stack(K, (4.0, 0, 13.4), 30, 5); K.prop('covered_car', (.6, 0, 18.8), 12, tint=(.9, .85, .8)); car(K, (-1.4, 0, 9.2), 172, (.34, .30, .26), wreck=True, van=True); K.prop('concrete_road_barrier_02', (3.6, 0, 9.2), 88); K.sandbags([(24.0, 9.0), (26.0, 9.0)], 5); K.sandbags([(-24.6, 8.6), (-22.6, 8.6)], 5)
    # ---------------------------------------------------------------- smokestacks and horizon mass
    for x, z, r, hh in ((-30, -40, 2.4, 34), (-20, -44, 2.0, 28), (34, 42, 2.2, 30)):
        K.lathe([(r * 1.25, 0), (r, hh * .5), (r * .82, hh), (r * .92, hh + .1), (r * .92, hh + .9), (r * .7, hh + 1)], (x, 0, z), 'brickf', 22, tint=(.8, .62, .54))
        for q in (.7, .84): K.lathe([(r * .92, hh * q), (r * .92, hh * q + 1.4)], (x, 0, z), 'paint', 22, tint=(.7, .68, .64), caps=False)
    BR = (.70, .54, .48); K.lmscale = .45
    front(K, (-58, -38), (-6, -38), 13.2, 'brickf', BR, fh=4.4, pitch=3.7, ww=2.4, wh=2.8, sill=.85, style='factory', piers=2, doors=(9, 35), col=False); front(K, (2, -40), (52, -40), 9.6, 'brickf', (.76, .60, .50), fh=4.6, pitch=4.4, ww=3.0, wh=2.7, sill=1.0, style='shed', doors=(20,), col=False)
    front(K, (48, 38), (-8, 38), 13.2, 'brickf', (.66, .50, .46), fh=4.4, pitch=3.7, ww=2.4, wh=2.8, sill=.85, style='factory', piers=3, doors=(18, 44), col=False); front(K, (-16, 36), (-52, 36), 9.4, 'brickf', BR, fh=4.5, pitch=4.4, ww=3.0, wh=2.7, sill=1.0, style='shed', doors=(9, 26), col=False)
    for sx in (-1, 1): front(K, (sx * 47, -sx * 33), (sx * 47, sx * 33), 9.4, 'brickf', (.72, .56, .50) if sx > 0 else (.66, .52, .46), fh=4.5, pitch=3.9, ww=2.5, wh=2.7, sill=.95, style='factory', piers=4, doors=(20, 50), col=False)
    K.lmscale = 1.0
    for sz in (-1, 1): K.fence([(-41, sz * 27.4), (41, sz * 27.4)], 3.0); K.collide((0, 5, sz * 27.4), (84, 10, .6), 'none')
    for sx in (-1, 1): K.fence([(sx * 39.8, -27.4), (sx * 39.8, 27.4)], 3.0); K.collide((sx * 39.6, 5, 0), (.8, 10, 56), 'none'); K.twall((sx * 25.6, 0, -8.4), 90, 3, 3.2, tint=(.9, .84, .78)); K.twall((sx * 25.6, 0, 1.6), 90, 3, 3.2, tint=(.9, .84, .78)); K.container((sx * 31.0, 0, 4.2), 90 + sx * 4, (.30, .33, .34) if sx > 0 else (.44, .34, .20)); light_mast(K, (sx * 24.0, 0, 24.6), 180, on=True); light_mast(K, (sx * 24, 0, -26.0), 0)
    for _ in range(70):
        x, z = rg.uniform(-39, 39), rg.uniform(-27, 27)
        if X0 - 1 < x < X1 + 1 and Z0 - 1 < z < Z1 + 1 or (z > 11 and -20 < x < 24): continue
        shrub(K, (x, 0, z), rg.uniform(.4, .95), rg.choice(['grass_dry', 'grass_dry', 'reeds']))
    for _ in range(60): a, r = rg.uniform(0, 6.283), rg.uniform(50, 84); tree(K, (math.cos(a) * r, 0, math.sin(a) * r * .8), rg.uniform(6, 11), 'leafy' if rg.random() < .75 else 'fir', tint=(.68, .72, .56), col=False)
    # ---------------------------------------------------------------- worn edges: plants, pipes, scrap
    BT = (.80, .66, .60)
    for a_, b_, o_ in (((X0, Z1 + .15), (X1, Z1 + .15), (0, 1)), ((X1, Z0 - .15), (X0, Z0 - .15), (0, -1))): gutter(K, (a_[0], a_[1] + o_[1] * .42), (b_[0], b_[1] + o_[1] * .42), H - .02, o_, 4, tint=(.24, .22, .21), wall=.42)
    buttress(K, (X0 + 2.2, Z1 + .15), (X0 + 5.2, Z1 + .15), 1, 3.0, (0, 1), tint=BT); buttress(K, (X0 + 10.2, Z1 + .15), (X0 + 14.6, Z1 + .15), 1, 3.0, (0, 1), tint=BT); buttress(K, (X0 + 19.4, Z1 + .15), (X0 + 23.6, Z1 + .15), 1, 3.0, (0, 1), tint=BT); buttress(K, (X1 - 2.0, Z1 + .15), (X1 - 5.0, Z1 + .15), 1, 3.0, (0, 1), tint=BT)
    for x in (-14.8, -11.6, -4.6, -1.8, 1.8, 4.6, 11.6, 14.8): buttress(K, (x, Z0 - .15), (x + 1, Z0 - .15), 0, 3.0, (0, -1), tint=BT)
    for x, z, yw, on in ((-9.4, Z1 + .16, 0, True), (9.4, Z1 + .16, 0, False), (0, Z1 + .16, 0, True), (9.4, Z0 - .16, 180, True), (-9.4, Z0 - .16, 180, False), (-12.6, 11.84, 180, True), (-5.84, 14.5, 90, True)): walllamp(K, (x, 3.30 if abs(z) < 12 and z != 11.84 else 2.75, z), yw, on)
    conduit(K, [(3.4, 0, Z1 + .19), (3.4, 2.9, Z1 + .19), (6.9, 2.9, Z1 + .19), (6.9, 1.6, Z1 + .19)]); conduit(K, [(-3.2, 3.3, Z0 - .19), (-3.2, 1.5, Z0 - .19)]); conduit(K, [(X0 - .19, 3.0, 1.0), (X0 - .19, 3.0, 3.0), (X0 - .19, 1.5, 3.0)]); conduit(K, [(X1 + .19, 3.0, -9.0), (X1 + .19, 3.0, -7.0), (X1 + .19, 1.5, -7.0)])
    for a_, b_ in (((X0, Z1 + .5), (X0 + 5.8, Z1 + .5)), ((X0 + 9.4, Z1 + .5), (X0 + 16, Z1 + .5)), ((X0 + 18.2, Z1 + .5), (X1 - 9.4, Z1 + .5)), ((X1 - 5.8, Z1 + .5), (X1, Z1 + .5)), ((X0, Z0 - .5), (X0 + 5.8, Z0 - .5)), ((X0 + 9.4, Z0 - .5), (X1 - 9.4, Z0 - .5)), ((X1 - 5.8, Z0 - .5), (X1, Z0 - .5)), ((-19.4, 12), (-19.4, 21.6)), ((-19, 22), (-10, 22)), ((-5.5, 16.4), (-5.5, 21.6))): weeds(K, a_, b_, .62, lo=.20, hi=.62)
    for z in (-26.6, 26.6): weeds(K, (-38, z), (38, z), .75, ('grass_dry', 'grass_dry', 'reeds', 'grass_green'), .3, .95, .9)
    for x in (-39, 39): weeds(K, (x, -26), (x, 26), .75, ('grass_dry', 'grass_dry', 'reeds', 'grass_green'), .3, .95, .9)
    for z in (-17.4, -23.0): weeds(K, (-40, z), (40, z), 1.3, ('grass_dry', 'grass_dry', 'grass_green'), .18, .42, 1.3, y=.05)
    for _ in range(26): a, q = rg.uniform(-37, 37), rg.choice([-1, 1]); bush(K, (a, 0, q * rg.uniform(28.6, 33.5)), int(rg.integers(4)), rg.uniform(.8, 1.5), tint=(.76, .78, .62))
    for x, z, k, s_ in ((-40.9, -11.6, 0, 1.0), (-41.2, 22.8, 1, 1.0), (41.4, 23.2, 0, 1.2), (41.2, -12.2, 1, .9), (-41.0, 4.0, 2, 1.1), (41.0, 3.0, 2, 1.0), (-28.6, 26.4, 3, 1.2), (30.2, 8.8, 3, 1.2), (-20.4, 23.6, 3, 1.3), (-37.6, 15.6, 3, 1.1), (4.0, 26.2, 3, 1.2), (38.0, -9.6, 3, 1.1)): bush(K, (x, 0, z), k, s_, tint=(.78, .80, .66))
    for x, z, h_ in ((-42.6, -30, 8.6), (-43, 18, 9.4), (43, 9, 9.0), (42.6, -24, 7.6), (18, 31.4, 8.4), (-34, 31.6, 7.8), (32, -31.6, 9.0), (-1.4, -32.4, 7.4)): tree(K, (x, 0, z), h_, 'leafy', tint=(.70, .74, .58), near=True, col=False)
    ivy(K, (-19.02, 21.6), (-19.02, 15.2), 6.9, 3.6, tint=(.66, .70, .54)); ivy(K, (-6, -37.98), (-20, -37.98), 13, 7.0, tint=(.9, .84, .7)) if False else ivy(K, (-24, -37.96), (-9, -37.96), 12.6, 6.5, tint=(.66, .70, .54))
    a_ = [pole(K, (x, 0, -20.25), 90, 8.6, 2, can=i == 1) for i, x in enumerate((-36, -13.4, 9.4, 34))]; line(K, a_); b_ = [K.P((-6.1, 6.6, 12.2 + i * .3)) for i in range(4)]; line(K, [a_[1][:4], [np.array((X0 + 3.6 + i * .3, H + .15, Z0 + .1)) for i in range(4)]], .02)
    rubble(K, (-37.0, 0, 6.2), 1.9, .85, tint=(.9, .86, .82), n=14); rubble(K, (37.2, 0, -14.6), 1.7, .7, n=12); rubble(K, (-15.2, 0, 23.6), 1.3, .5, 'mudleaves', 'brickf', ctint=(.8, .6, .5), n=14); rubble(K, (14.8, 0, -3.6), 1.0, .32, 'conc', 'conc', (.5, .47, .44), (.62, .58, .54), 10); rubble(K, (-14.8, 0, -2.2), .9, .3, 'conc', 'brickf', (.5, .47, .44), (.8, .6, .5), 10)
    pallets(K, (-20.0, 0, 9.4), 12, 5); pallets(K, (28.6, 0, 20.4), -8, 4); pallets(K, (18.8, 0, -13.2), 4, 3); tyres(K, (-27.6, 0, 20.6)); tyres(K, (24.4, 0, 12.6), 3); reel(K, (-22.4, 0, 19.8), 70); reel(K, (-21.0, 0, 21.6), 20, .5, .45); reel(K, (31.4, 0, -13.0), 100); brickstack(K, (6.6, 0, 24.6), 6); brickstack(K, (8.0, 0, 24.9), -5); bricks(K, (7.2, 0, 23.6), 12); scrap(K, (-33.6, 0, -12.4), 1.3, 12); scrap(K, (35.6, 0, 16.4), 1.2, 11); scrap(K, (2.4, 0, -13.2), 1.0, 9)
    out = lambda r: (lambda x, z: None if X0 - .6 < x < X1 + .6 and Z0 - .6 < z < Z1 + .6 or -19.4 < x < -5.6 and 11.6 < z < 22 else (x, z))(r.uniform(-38, 38), r.uniform(-13, 26)); stones(K, out, 150, .06, .26); stones(K, lambda r: (r.uniform(X0 + 1, X1 - 1), r.uniform(Z0 + 1, Z1 - 1)), 60, .05, .16, 'conc', (.55, .52, .48), sharp=True); litter(K, out, 60); litter(K, lambda r: (r.uniform(X0 + 1, X1 - 1), r.uniform(Z0 + 1, Z1 - 1)), 34)
    D = K.decal
    for i in range(34): x, z = rg.uniform(-38, 38), rg.uniform(-12, 25); D((x, 0, z), (rg.uniform(1.4, 3.4),) * 2, rg.choice(['dirt', 'crack1', 'crack2', 'oil', 'puddle', 'gravel', 'moss'], p=[.2, .16, .14, .18, .12, .1, .1]), rot=rg.uniform(0, 360))
    for x, z, s in ((-3, 8.4, 3.4), (-11, 1.0, 3.0), (5, -8.6, 3.0), (26, -4, 3.4), (-24, 4, 3.0)): D((x, 0, z), (s, s * .8), 'puddle', rot=rg.uniform(0, 360))
    for a, b, o, y in (((X0, Z1), (X1, Z1), (0, 0, 1), 7.9), ((X1, Z0), (X0, Z0), (0, 0, -1), 7.9), ((X0, Z0), (X0, Z1), (-1, 0, 0), 7.8), ((X1, Z1), (X1, Z0), (1, 0, 0), 7.8), ((-19, 12), (-6, 12), (0, 0, -1), 6.8), ((-6, 21.6), (-6, 12), (1, 0, 0), 6.8)): leaks(K, a, b, y, o, 9, h=3.2)
    D((-10.4, 1.7, 11.84), (1.7, 1.7), 'graf1', n=(0, 0, -1)); D((9.6, 1.6, Z1 + .16), (1.9, 1.9), 'graf2', n=(0, 0, 1)); D((-9.6, 1.7, Z0 - .16), (1.8, 1.8), 'graf1', n=(0, 0, -1)); D((X0 - .16, 1.8, 3.6), (1.4, 1.4), 'danger', n=(-1, 0, 0)); D((X1 + .16, 1.8, 3.4), (1.4, 1.4), 'restricted', n=(1, 0, 0)); paint(K, 'FOUNDRY 9', (0, 4.1, Z1 + .24), 0, .95, (.72, .68, .60)); paint(K, '9', (X0 - .30, 6.1, zc), -90, 1.6, (.72, .68, .60)); paint(K, '9', (X1 + .30, 6.1, zc), 90, 1.6, (.72, .68, .60))
    M = K.meta
    M['spawns'] = {'a': [[-35, 0, -8, 90], [-36, 0, -5.4, 90], [-34.4, 0, -2.6, 90], [-36.4, 0, 0, 90], [-35, 0, 9, 90], [-36.6, 0, 11.4, 90], [-34.4, 0, 14.4, 90], [-36, 0, -13, 90], [-34, 0, 20, 90], [-36.6, 0, 17.4, 90]], 'b': [[35, 0, -8, -90], [36, 0, -5.4, -90], [34.4, 0, -2.6, -90], [36.4, 0, 0, -90], [35, 0, 9.4, -90], [36.6, 0, 11.4, -90], [34.4, 0, 14.4, -90], [36, 0, -12, -90], [34, 0, 21, -90], [36.6, 0, 17.4, -90]],
                   'ffa': [[-35, 0, 0, 90], [35, 0, 0, -90], [-12.4, 0, -4.6, 90], [12.6, 0, -1.6, -90], [-10.4, .03, 17.6, 0], [5.6, 0, 23.4, 0], [24.4, 0, 22.6, -90], [-23, 0, 23.4, 90], [-28, 0, -20.2, 90], [33, 0, -20, -90], [0, 0, -20.2, 0], [14, 0, -20.2, 0], [-8.4, 3.45, 16.2, 0], [0, 0, 10.8, 0]]}
    M['points'] = {'dom': [['A', [-21.4, 0, -2.8], 3.4], ['B', [0, 0, 1.8], 3.4], ['C', [21.4, 0, -2.8], 3.4]], 'hp': [[[0, 0, 1.6], [6.0, 3.0]], [[-10.0, 0, 16.6], [3.6, 4.2]], [[12.4, 0, 16.6], [3.4, 3.0]], [[-9.0, 0, -14.4], [5.4, 2.6]], [[10.6, 0, -6.8], [4.4, 3.4]]], 'snd': [['A', [-10.4, 0, -6.0], 2.6], ['B', [2.8, 0, 16.0], 2.6]]}
    M['snd_attack'] = 'b'; M['pano'] = [[0, 2.2, 3], [-11, 2.0, -5], [11, 2.0, -5], [-24, 2, 0], [24, 2, 0], [-10, 1.8, 16.6], [4, 2, 17], [0, 2, -20], [0, 5.4, -9.6]]; M['title'] = 'FOUNDRY 9'; M['blurb'] = 'Abandoned steelworks, golden hour'; M['ambience'] = 'industrial'
    M['ladders'] = M.get('ladders', []); return K
SKY = dict(hdr='freight_station', sun_az=-128, sun_el=17, sun=(3.7, 2.45, 1.25), ambient=.62, ambient_tint=(1.02, .97, 1.0), display=.85, sun_ang=.016)
ENV = dict(bounds=[(-42, -.5, -29), (42, 12.0, 29)], probe=(2.0, 1.6, 2.0), fog=(.66, .54, .40, .0036), fog2=(.62, .38, .16, .05), exposure=1.0, haze=(.80, .64, .46, .30), grade=[1.20, 1.10, .36, 0.0], tint=[1.05, 1.0, .90], shade=[.84, 1.0, 1.12, .012])
if __name__ == '__main__':
    q = '-q' in sys.argv; K = make(q); K.build(None, dict(texels=7.6, atlas=(2048, 2048), tex='-t' not in sys.argv, bake=[24, 2, 48, 10, 3] if q else [64, 3, 224, 32, 3]), SKY, ENV)
