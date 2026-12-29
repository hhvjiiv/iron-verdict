"""PROVING GROUND - live fire training facility. 62 x 46 m. Plywood kill house under observation catwalks, rifle range north, obstacle yard south."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from town import *
DKF = (.15, .16, .17); YL = (.78, .58, .10); BL = (.08, .22, .48); RD = (.55, .08, .05)
def target(K, c, yaw=0, tint=(.75, .30, .06), stand=True):
    K.push(c, yaw); p = [(-.24, .55), (.24, .55), (.27, 1.28), (.20, 1.42), (.09, 1.46), (.12, 1.62), (.09, 1.76), (-.09, 1.76), (-.12, 1.62), (-.09, 1.46), (-.20, 1.42), (-.27, 1.28)]; K.extrude(p, .03, (0, 0, 0), 'paint', tint=tint, sub=0)
    K.lathe([(0, .02), (.10, .018), (.10, 0)], (0, 1.12, .015), 'paint', 14, R=rotX(math.pi / 2), tint=(.85, .85, .82), caps=False)
    if stand: K.cyl((0, 0, -.03), (0, .9, -.03), .025, 'plate', 6, tint=DKF); K.cbox((0, .03, 0), (.6, .06, .5), 'plate', .01, tint=DKF, col=False)
    K.collide((0, 1.0, 0), (.5, 1.5, .06), 'metal'); K.pop()
def pw(K, a, b, h=2.7, o=(), tint=(1, .97, .92), mat='ply'):
    """plywood training wall with studs and sprayed trim"""
    K.wall(a, b, h, mat, .12, 0, [dict(q, frame=True, fmat='planks', ftint=(.62, .52, .40), sill='planks', fw=.06) for q in o], inner='osb', tint=tint, tint_in=(1, .96, .9)); a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); n = max(1, int(L / 1.6)); c = (a + b) / 2; yaw = math.degrees(math.atan2(-(b - a)[1], (b - a)[0])); K.cbox((c[0], h + .03, c[1]), (L, .07, .17), 'planks', .008, yaw=yaw, tint=(.8, .7, .56), col=False)
def make(quick=False):
    K = Kit('proving', 61); rg = K.rng
    for m in ('garage', 'gravelfloor', 'ply', 'osb', 'planks', 'conc', 'corrlight', 'plate', 'paint', 'container', 'tread', 'grate', 'rubber', 'smoothwall', 'block', 'canvas', 'tile', 'sand', 'grassdry', 'concpanel'): K.layer(m)
    hf = lambda x, z: np.where(np.maximum(np.abs(x) - 32, np.abs(z) - 24) > 0, np.clip(np.maximum(np.abs(x) - 32, np.abs(z) - 24) / 30, 0, 1) ** 1.4 * 3.0, 0.0)
    K.terrain(hf, -34, -26, 34, 26, 1.2, ('gravelfloor', 'sand'), lambda x, z: np.clip(.25 + .5 * np.sin(x * .3) * np.sin(z * .37 + 1), 0, 1), lambda x, z: np.stack([.80 * np.ones_like(x)] * 3, 1)); K.lmscale = .22; K.far = True; K.terrain(hf, -110, -100, 110, 100, 5.0, ('grassdry', 'gravelfloor'), lambda x, z: .3 + .3 * np.sin(x * .07) * np.sin(z * .08), None, skip=lambda x, z: (np.abs(x) < 34) & (np.abs(z) < 26), col=False); K.far = False; K.lmscale = 1.0
    K.slab(-16.4, -9.6, 16.4, 9.6, .06, .2, 'garage', side='conc', tint=(.88, .88, .90))
    # ---------------------------------------------------------------- shed roof over the kill house
    H = 7.2; st = (.70, .72, .74)
    for x in (-16, -8, 0, 8, 16):
        for z in (-9.3, 9.3): K.cbox((x, H / 2, z), (.28, H, .28), 'plate', .015, tint=st, uvscale=.7); K.box((x, .8, z), (.34, 1.5, .34), 'paint', kind='vb', tint=YL, col=False)
        K.cbox((x, H + .5, 0), (.16, .5, 19.4), 'plate', .012, tint=st, col=False); [K.cyl((x, H + .3, q), (x, H + 1.3, q + 1.6), .03, 'plate', 5, tint=st, caps=False) for q in np.arange(-8.8, 8, 3.2)]
    for i in range(10):
        x0 = -17 + i * 3.4; mat = 'corrlight'; clear = i in (2, 5, 7)
        if not clear: K.quad((x0, H + 1.0, 10.2), (x0 + 3.4, H + 1.0, 10.2), (x0 + 3.4, H + 1.7, 0), (x0, H + 1.7, 0), mat, tint=(.95, .97, 1), col=False); K.quad((x0, H + 1.7, 0), (x0 + 3.4, H + 1.7, 0), (x0 + 3.4, H + 1.0, -10.2), (x0, H + 1.0, -10.2), mat, tint=(.95, .97, 1), col=False); K.quad((x0, H + .97, -10.2), (x0 + 3.4, H + .97, -10.2), (x0 + 3.4, H + 1.67, 0), (x0, H + 1.67, 0), mat, tint=(.8, .82, .84), col=False); K.quad((x0, H + 1.67, 0), (x0 + 3.4, H + 1.67, 0), (x0 + 3.4, H + .97, 10.2), (x0, H + .97, 10.2), mat, tint=(.8, .82, .84), col=False)
    for x in (-12, -4, 4, 12):
        for z in (-5.6, 5.6): K.lamp((x, H - .4, z), (1.5, .4), (.96, .98, 1), 9.0, 0, 7.0, 12); K.cyl((x, H - .35, z), (x, H + .4, z), .012, 'plate', 4, tint=DKF)
    # ---------------------------------------------------------------- kill house
    K.push((0, .06, 0)); D1 = lambda x, w=1.35: dict(x=x, w=w, y0=0, y1=2.2, kind='door'); W1 = lambda x, w=1.5, y0=1.0, y1=1.95: dict(x=x, w=w, y0=y0, y1=y1, kind='window')
    pw(K, (-14, 7.6), (-4.4, 7.6), o=[D1(3.0), W1(6.8)]); pw(K, (-2.6, 7.6), (7.0, 7.6), o=[W1(2.4), D1(6.6)]); pw(K, (8.8, 7.6), (14, 7.6), o=[D1(2.6)])
    pw(K, (14, -7.6), (4.4, -7.6), o=[D1(3.0), W1(6.8)]); pw(K, (2.6, -7.6), (-7.0, -7.6), o=[W1(2.4), D1(6.6)]); pw(K, (-8.8, -7.6), (-14, -7.6), o=[D1(2.6)])
    pw(K, (-14, -7.6), (-14, -1.0), o=[W1(3.2)]); pw(K, (-14, 1.0), (-14, 7.6), o=[W1(3.4)]); pw(K, (14, 7.6), (14, 1.0), o=[W1(3.2)]); pw(K, (14, -1.0), (14, -7.6), o=[W1(3.4)])
    pw(K, (-14, 2.4), (-7.4, 2.4), o=[D1(3.8)]); pw(K, (-7.4, 7.6), (-7.4, 3.4), o=[D1(2.0, 1.2)]); pw(K, (-9.0, -2.4), (-3.4, -2.4), o=[W1(2.6)]); pw(K, (-9.0, -7.6), (-9.0, -4.0)); pw(K, (-3.4, -2.4), (-3.4, -5.8), o=[D1(1.7, 1.2)])
    pw(K, (14, -2.4), (7.4, -2.4), o=[D1(3.8)]); pw(K, (7.4, -7.6), (7.4, -3.4), o=[D1(2.0, 1.2)]); pw(K, (9.0, 2.4), (3.4, 2.4), o=[W1(2.6)]); pw(K, (9.0, 7.6), (9.0, 4.0)); pw(K, (3.4, 2.4), (3.4, 5.8), o=[D1(1.7, 1.2)])
    pw(K, (-3.4, 4.6), (.8, 4.6), o=[W1(2.0)]); pw(K, (3.4, -4.6), (-.8, -4.6), o=[W1(2.0)]); pw(K, (-1.6, 1.4), (1.6, 1.4), 1.25); pw(K, (1.6, -1.4), (-1.6, -1.4), 1.25); pw(K, (-5.6, .9), (-5.6, -.9), 1.25) ; pw(K, (5.6, -.9), (5.6, .9), 1.25)
    for x, z, a in ((-11.4, 5.0, 200), (-5.6, 5.8, 180), (-11.8, -5.6, 30), (-6.2, -5.4, 10), (11.4, -5.0, 20), (5.6, -5.8, 0), (11.8, 5.6, 210), (6.2, 5.4, 190), (0, 6.2, 180), (0, -6.2, 0)): target(K, (x, 0, z), a, (.75, .30, .06) if rg.random() < .7 else (.12, .36, .62))
    for x, z, a in ((-12.8, -3.6, 10), (12.8, 3.6, 190), (-1.2, 3.4, 90), (1.2, -3.4, 90), (-10.4, .2, 0), (10.4, -.2, 0)): K.prop('wooden_military_crate', (x, 0, z), a)
    barrels(K, (-4.6, 0, -1.4), 3); barrels(K, (4.6, 0, 1.4), 3); K.prop('metal_office_desk', (-12.6, 0, 6.6), 0); K.prop('metal_office_desk', (12.6, 0, -6.6), 180); K.prop('plastic_monobloc_chair_01', (-12.4, 0, 5.4), 160); K.prop('old_tyre', (0, 0, 0), 0); K.prop('old_tyre', (0, .2, 0), 40); K.prop('old_tyre', (.1, .4, 0), 80); K.pop()
    # observation catwalk
    CY = 3.7; g = dict(tint=(.72, .73, .75)); K.slab(-1.0, -9.0, 1.0, 9.0, CY, .1, 'grate', 'plate', 'plate', **g); K.slab(-15.6, -1.0, -1.0, 1.0, CY, .1, 'grate', 'plate', 'plate', **g); K.slab(1.0, -1.0, 15.6, 1.0, CY, .1, 'grate', 'plate', 'plate', **g)
    for sx in (-1, 1):
        for sz in (-1, 1): K.railing([(sx * 1.0, sz * 8.95), (sx * 1.0, sz * 1.0), (sx * 15.55, sz * 1.0)], y=CY, tint=YL)
    for sz in (-1, 1): K.stairs((sz * 5.9, .06, sz * 9.62) if False else (sz * 6.0, .0, sz * 10.0), 90 * sz, 1.3, CY, 4.9, 'tread', tint=(.6, .6, .62), solid=False, rail='both', railt=YL); K.slab(min(sz * 1.1, -sz * 1.0), min(sz * 9.0, sz * 10.7), max(sz * 1.1, -sz * 1.0), max(sz * 9.0, sz * 10.7), CY, .1, 'tread', 'plate', 'plate', **g); K.railing([(-sz * 1.0, sz * 9.0), (-sz * 1.0, sz * 10.66), (sz * 1.05, sz * 10.66)], y=CY, tint=YL)
    for x, z in ((-1, -5), (1, -5), (-1, 5), (1, 5), (-10, -1), (-10, 1), (10, -1), (10, 1), (-15.4, 0), (15.4, 0)): K.cyl((x, 0, z), (x, CY - .1, z), .055, 'plate', 8, tint=st); K.collide((x, 1.8, z), (.12, 3.6, .12), 'metal')
    for x in (-15.6, 15.6): K.railing([(x, -1), (x, 1)], y=CY, tint=YL)
    # ---------------------------------------------------------------- rifle range, north
    RX0, RX1 = -13.0, 13.0; K.slab(RX0, -14.2, RX1, -11.2, .08, .2, 'conc', side='conc')
    for i in range(7):
        x = RX0 + 1.8 + i * 3.7; K.cbox((x, .95, -13.4), (1.7, .07, .62), 'planks', .01, tint=(.85, .72, .55)); [K.cbox((x + s * .75, .47, -13.4), (.09, .9, .5), 'planks', .01, tint=(.7, .6, .46), col=False) for s in (-1, 1)]; K.collide((x, .5, -13.4), (1.7, .95, .55), 'wood'); paint(K, str(i + 1), (x, 2.55, -13.98), 0, .42, (.85, .85, .82))
        if i < 6: K.wall((x + 1.85, -14.1), (x + 1.85, -12.2), 2.1, 'ply', .08, .08, tint=(1, .97, .9), cap=True)
        target(K, (x, 0, [-18.4, -20.6, -22.4][i % 3]), 0, (.75, .30, .06)); K.box((x, .02, -18.8), (.06, .02, 9.0), 'paint', kind='vb', tint=(.8, .8, .78), col=False)
    for x in np.linspace(RX0, RX1, 5): K.cyl((x, 0, -14.1), (x, 2.9, -14.1), .05, 'plate', 8, tint=st); K.cyl((x, 0, -11.3), (x, 3.3, -11.3), .05, 'plate', 8, tint=st); K.collide((x, 1.5, -14.1), (.12, 3, .12), 'metal'); K.collide((x, 1.5, -11.3), (.12, 3, .12), 'metal')
    K.quad((RX0 - .4, 2.9, -14.5), (RX0 - .4, 3.35, -10.9), (RX1 + .4, 3.35, -10.9), (RX1 + .4, 2.9, -14.5), 'corrlight', tint=(.4, .5, .42)); K.quad((RX0 - .4, 2.87, -14.5), (RX1 + .4, 2.87, -14.5), (RX1 + .4, 3.32, -10.9), (RX0 - .4, 3.32, -10.9), 'corrlight', tint=(.6, .62, .6), col=False); K.box((0, 2.75, -14.05), (RX1 - RX0 + .8, .34, .08), 'paint', kind='vb', tint=BL, col=False); paint(K, 'KEEP MUZZLES DOWNRANGE', (0, 2.75, -13.99), 0, .24, (.9, .9, .88))
    K.sandbags([(RX0, -23.4), (RX1, -23.4)], 6, tint=(.9, .84, .7)); K.sandbags([(RX0, -23.9), (RX1, -23.9)], 9, tint=(.88, .82, .68))
    # ---------------------------------------------------------------- yard, south
    K.container((-11.0, 0, 15.2), 4, (.12, .28, .46), open_=True); K.container((-11.2, 2.59, 15.0), 12, (.60, .16, .10)); K.container((-3.4, 0, 19.6), 90, (.70, .52, .10)); K.container((10.6, 0, 15.4), -3, (.60, .16, .10), open_=True); K.container((4.2, 0, 19.4), 88, (.16, .34, .22)); bus(K, (18.8, 0, 15.6), 96, (.62, .60, .54), (.18, .30, .46)); K.sandbags([(-2.0, 13.4), (.6, 13.4)], 5); big_crate(K, (6.2, 0, 13.6), 14); big_crate(K, (-6.0, 0, 13.0), -10); crate_stack(K, (0, 0, 21.0), 10, 5)
    for i in range(5): K.push((-20.2 + i * 1.05, 0, 13.4 + (i % 2) * .5)); K.prop('old_tyre', (0, 0, 0), i * 30); K.pop()
    for x in (-23.4, -21.0, -18.6): K.cbox((x, .55, 18.2), (.16, 1.1, 2.6), 'planks', .02, tint=(.8, .66, .5))
    # climb wall and ramp
    K.wall((-26.0, 14.6), (-26.0, 20.6), 2.0, 'planks', .16, tint=(.9, .75, .56)); target(K, (-24.0, 0, 21.6), 160)
    # ---------------------------------------------------------------- briefing hut (west), control tower (east)
    house(K, -27.4, -20.6, -17.8, -13.0, [dict(S=[door(3.0, 1.5, 2.3), win(6.8, 1.8)], E=[door(4.8, 1.5, 2.3), win(2.0, 1.4)], N=[win(4.8, 1.8)], W=[door(3.4, 1.4, 2.3)])], 'block', tint=(1, 1, .98), tint_in=(.95, .97, .95), floor='tile', roof='corrlight', parapet=0, fh=3.1, tint_fl=(.95, .95, .92))
    for i in range(3): [K.prop('plastic_monobloc_chair_01', (-25.0 + i * 1.3, .03, -16.6 - j * 1.3), 180 + rg.uniform(-12, 12)) for j in range(2)]
    K.prop('metal_office_desk', (-21.4, .03, -14.4), 0); K.cbox((-22.6, 1.7, -20.4), (3.4, 1.6, .06), 'paint', .01, tint=(.10, .20, .14), col=False); fluor(K, -24.4, 3.08, -16.8, 0); fluor(K, -20.6, 3.08, -16.8, 0); locker(K, (-18.4, .03, -19.0), -90, 3); paint(K, 'BRIEFING', (-23.0, 2.7, -12.82), 0, .42, (.85, .85, .82))
    house(K, 20.0, -20.4, 26.6, -13.4, [dict(S=[door(3.3, 1.5, 2.3)], W=[door(3.6, 1.5, 2.3)], E=[win(3.4)], N=[win(3.2)]), dict(S=[win(3.3, 3.6, .9, 2.2)], W=[win(3.5, 3.6, .9, 2.2)], E=[win(3.4, 3.0, .9, 2.2)], N=[win(3.2, 3.0, .9, 2.2)])], 'block', tint=(1, 1, .98), tint_in=(.95, .97, .95), floor='garage', roof='corrlight', parapet=0, fh=3.1, stairs=[(0, 25.75, -14.75, 0, 1.25, 4.2, 'l')]); K.prop('metal_office_desk', (22.0, 3.35, -14.4), 0); K.prop('vintage_radio_transceiver', (22.0, 4.14, -14.4), 180, col=None); K.prop('old_military_crate', (21.0, .03, -19.4), 6); fluor(K, 22.4, 3.08, -17, 90); fluor(K, 22.4, 6.42, -17, 90); paint(K, 'RANGE CONTROL', (23.3, 5.95, -13.22), 0, .5, RD)
    # ---------------------------------------------------------------- yard cover east / west and perimeter
    for sx in (-1, 1): K.container((sx * 21.4, 0, sx * -4.6 if sx > 0 else 4.4), 90, (.30, .36, .30) if sx < 0 else (.44, .40, .34)); K.sandbags([(sx * 19.8, sx * 5.2 - 1.3), (sx * 19.8, sx * 5.2 + 1.3)], 5) if False else None; K.twall((sx * 25.0, 0, sx * 5.0), 90, 3, 2.8); K.prop('concrete_road_barrier', (sx * 18.6, 0, -.4), 90); crate_stack(K, (sx * 27.6, 0, -8.6), 20, 4); K.sandbags([(sx * 18.4, 9.0), (sx * 20.6, 9.0)], 4)
    truck(K, (-27.8, 0, 9.6), 84, (.40, .44, .30), canvas=(.78, .74, .56)); jeep(K, (28.0, 0, 9.4), -100, (.40, .44, .30)); K.prop('portable_generator', (17.6, 0, -11.6), 40); K.prop('old_military_compressor', (-16.8, 0, -11.8), 10); K.prop('utility_box_02', (-17.6, 0, 11.0), 90)
    for a, b in (((-31, 23.4), (31, 23.4)), ((31, 23.4), (31, -24.6)), ((31, -24.6), (-31, -24.6)), ((-31, -24.6), (-31, 23.4))): K.wall(b, a, 4.4, 'concpanel', .3, tint=(.96, .97, .95)); d = np.array(b, float) - a; L = np.linalg.norm(d); d /= L; m = (np.array(a) + b) / 2; yaw = math.degrees(math.atan2(-d[1], d[0])); K.box((m[0], 1.1, m[1]), (L - .4, .34, .33), 'paint', yaw=yaw, kind='vb', tint=BL if a[0] == b[0] and a[0] < 0 else (RD if a[0] == b[0] else YL), col=False, grid=3)
    for x, y, z, a, t, c in ((-30.82, 2.7, -4.0, 90, 'BLUE', BL), (30.82, 2.7, 4.0, -90, 'RED', RD), (0, 2.9, 23.22, 180, 'PROVING GROUND 7', (.16, .17, .18)), (0, 3.4, -24.42, 0, 'BACKSTOP', (.16, .17, .18))): paint(K, t, (x, y, z), a, 1.5 if len(t) < 6 else 1.0, c)
    for x, z, a in ((-29, 21.6, 200), (29, 21.6, 160), (-29.4, -23, -20), (29.4, -23, 20)): light_mast(K, (x, 0, z), a, on=False)
    for sz in (-24.6, 23.4): K.collide((0, 7, sz), (64, 6, .5), 'none')
    for sx in (-1, 1): K.collide((sx * 31, 7, 0), (.5, 6, 50), 'none')
    for _ in range(120):
        a, r = rg.uniform(0, 6.283), rg.uniform(38, 92); x, z = math.cos(a) * r, math.sin(a) * r * .9
        if abs(x) < 34 and abs(z) < 27: continue
        tree(K, (x, float(hf(np.array(x), np.array(z))) - .1, z), rg.uniform(8, 15), 'pine' if rg.random() < .75 else 'leaves', tint=(.56, .55, .46), n=2, col=False)
    for _ in range(40): x, z = rg.uniform(-30, 30), rg.choice([rg.uniform(11, 23), rg.uniform(-24, -15)]); shrub(K, (x, 0, z), rg.uniform(.3, .6), 'grass_dry')
    D = K.decal
    for i in range(30): x, z = rg.uniform(-29, 29), rg.uniform(-22, 22); D((x, .06 if abs(x) < 16 and abs(z) < 9.4 else 0, z), (rg.uniform(1.2, 2.8),) * 2, rg.choice(['dirt', 'crack1', 'oil', 'tires', 'gravel']), rot=rg.uniform(0, 360), alpha=.7)
    for x, z, k in ((-13, -9.0, 'A'), (13, 9.0, 'C')): D((x, .06, z), (1.2, 1.2), k, alpha=.8)
    for x, z in ((-15.2, 0), (15.2, 0)): D((x, .06, z), (1.4, 2.0), 'hazard', rot=90, alpha=.9)
    for z in (-8.6, 8.6): K.box((0, .068, z), (31, .012, .10), 'paint', kind='vb', tint=YL, col=False, grid=3)
    for x, y, z, n in ((-14.08, 1.5, -5.6, (-1, 0, 0)), (14.08, 1.5, 5.6, (1, 0, 0)), (-10.4, 1.5, 7.68, (0, 0, 1)), (10.4, 1.5, -7.68, (0, 0, -1)), (-6.0, 1.4, -2.32, (0, 0, 1)), (6.0, 1.4, 2.32, (0, 0, -1))): D((x, y, z), (1.6, 1.6), 'bullets', n=n)
    M = K.meta
    M['spawns'] = {'a': [[-28.6, 0, -3.4, 90], [-29.2, 0, -1.2, 90], [-28.4, 0, 1.2, 90], [-29.4, 0, 3.0, 90], [-28.6, 0, -6.2, 90], [-29.2, 0, 13.6, 90], [-28.2, 0, 16.6, 90], [-29.4, 0, -10.8, 90]], 'b': [[28.6, 0, 3.4, -90], [29.2, 0, 1.2, -90], [28.4, 0, -1.2, -90], [29.4, 0, -3.0, -90], [28.6, 0, 5.8, -90], [29.2, 0, 14.6, -90], [28.2, 0, 17.4, -90], [29.4, 0, -11.2, -90]],
                   'ffa': [[-28.8, 0, 0, 90], [28.8, 0, 0, -90], [-12.0, .06, 4.4, 0], [12.0, .06, -4.4, 180], [-21.65, .05, -17.85, 90], [22.4, .03, -17.4, -90], [0, 0, 16.4, 0], [15.0, 0, 20.4, 0], [-15.6, 0, 20.8, 0], [0, 0, -16.4, 180], [-5.0, .06, -6.4, 0], [5.0, .06, 6.4, 180], [0, 3.7, 7.4, 0]], 'range': [[-11.2, 0, -21.6, 180], [-3.8, 0, -21.6, 180], [3.6, 0, -21.6, 180], [9.4, 0, -19.4, 180], [-7.4, 0, -17.2, 180], [0, 0, -17.0, 180]], 'range_a': [[0.85, .08, -11.4, 0]]}
    M['points'] = {'dom': [['A', [-19.4, 0, .4], 3.1], ['B', [0, .06, 0], 3.0], ['C', [19.4, 0, -.2], 3.1]], 'hp': [[[0, .06, 0], [5.2, 2.2]], [[-10.6, .06, 5.0], [3.2, 2.4]], [[0, 0, 15.6], [6.0, 3.0]], [[10.6, .06, -5.0], [3.2, 2.4]], [[0, .08, -12.6], [9.0, 1.8]]], 'snd': [['A', [-10.6, .06, -5.0], 2.4], ['B', [6.4, .06, 5.2], 2.4]]}
    M['snd_attack'] = 'a'; M['pano'] = [[0, 2, 0], [-10.6, 1.7, 5], [10.6, 1.7, -5], [-20, 2, 0], [20, 2, 0], [0, 2, 16], [0, 1.9, -12.6], [-22.6, 1.8, -16.6], [22.8, 1.8, -17], [0, 5.2, 4]]; M['title'] = 'PROVING GROUND'; M['blurb'] = 'Live fire kill house'; M['ambience'] = 'training'; return K
SKY = dict(hdr='abandoned_tank_farm_03', sun_az=36, sun_el=38, sun=(3.0, 2.75, 2.35), ambient=.86, ambient_tint=(1.0, 1.0, 1.02), display=.95, sun_ang=.012)
ENV = dict(bounds=[(-33, -.5, -26), (33, 11.0, 25)], probe=(1.8, 1.4, 1.8), fog=(.72, .76, .80, .0022), fog2=(.24, .20, .14, .05), exposure=1.0, haze=(.76, .80, .84, .22), grade=[.90, 1.04, .13, 0.0])
if __name__ == '__main__':
    q = '-q' in sys.argv; K = make(q); K.build(None, dict(texels=8.4, atlas=(2048, 2048), tex='-t' not in sys.argv, bake=[24, 2, 48, 10, 3] if q else [64, 3, 224, 32, 3]), SKY, ENV)
