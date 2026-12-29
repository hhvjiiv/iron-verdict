"""KASIR OUTPOST - desert military base. 76 x 54 m, three lanes. West spawn: Vanguard, east spawn: Crimson."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mapkit import *
from blocks import *
def make(quick=False):
    K = Kit('kasir', 11); rg = K.rng
    for m in ('sand', 'concfloor', 'gravel', 'plaster', 'conc', 'corrworn', 'container', 'paint', 'canvas', 'plate', 'smoothwall', 'cliff', 'tread', 'ply', 'planks', 'tile', 'rubber'): K.layer(m)
    TAN, OLV, DK = (1.02, .90, .70), (.42, .46, .30), (.30, .31, .33)
    # ---------------------------------------------------------------- ground
    def hf(x, z):
        e = np.maximum(np.abs(x) - 41, 0) * 1.0 + np.maximum(np.abs(z) - 30, 0) * 1.0
        base = .035 * np.sin(x * .7 + z * .3) * np.sin(z * .5) ; dune = np.clip(e / 26, 0, 1) ** 1.4 * (4.5 + 2.6 * np.sin(x * .09 + 1) * np.cos(z * .11) + 1.2 * np.sin(x * .21 + z * .17)); return np.where(e > 0, dune, base * np.clip((40 - np.abs(x)) / 6, 0, 1))
    pads = [(-15, -26, 15, -9), (-6.4, -5.4, 6.4, 5.4), (28, -9, 38.5, 9), (-24, 9.6, -9, 20.4), (7, 9.6, 22, 21.4), (-38, -12, -29, 4)]
    def wt(x, z):
        w = np.zeros_like(x)
        for a, b, c, d in pads: w = np.maximum(w, np.clip(.5 - np.maximum(np.maximum(a - x, x - c), np.maximum(b - z, z - d)) * .9, 0, 1))
        return w * (.86 + .14 * np.sin(x * 1.3) * np.sin(z * 1.7))
    def tf(x, z):
        k = 1 + .07 * np.sin(x * .23 + 2) * np.sin(z * .31) ; road = np.exp(-((z - 6.5 * np.sin(x * .05)) / 3.2) ** 2) * (np.abs(x) < 44) * .16; return np.stack([k - road, k - road * 1.05, k - road * 1.1], 1)
    K.terrain(hf, -44, -33, 44, 33, 1.0, ('sand', 'concfloor'), wt, tf)
    K.lmscale = .25; K.far = True
    K.terrain(hf, -140, -140, 140, 140, 4.0, ('sand', 'gravel'), lambda x, z: .25 + .25 * np.sin(x * .05) * np.sin(z * .06), tf, skip=lambda x, z: (np.abs(x) < 44) & (np.abs(z) < 33), col=False)
    K.far = False; K.lmscale = 1.0
    # vista rocks
    K.far = True
    for i in range(13):
        a = i / 13 * 6.283 + rg.uniform(-.1, .1); r = rg.uniform(74, 125); x, z = math.cos(a) * r, math.sin(a) * r * .9; y = float(hf(np.array(x), np.array(z)))
        nm = 'namaqualand_cliff_02' if i % 2 else 'namaqualand_cliff_01'; K.prop(nm, (x, y - 1.5, z), face_yaw(nm, x, z) + rg.uniform(-12, 12), rg.uniform(1.4, 2.6), tint=(1.05, .95, .82), col=None)
    K.far = False
    for x, z, s in ((-41.5, -30, 1.4), (43, -27, 1.3), (42, 29, 1.5), (-43, 26, 1.2), (12, -31.5, 1.3), (-22, 31, 1.4)): K.prop('rock_face_02', (x, -.4, z), face_yaw('rock_face_02', x, z), s, tint=(1.05, .95, .84), col='hull')
    # ---------------------------------------------------------------- hangar (north lane)
    hangar(K, -14, -25, 14, -10, 6.0, 8.4, doors=((-17.5, 8.0, 5.0),), side=((-7.5, 1.5, 2.5), (7.5, 1.5, 2.5)), tint=(1.0, .93, .82))
    # mezzanine
    MZ = 3.1
    K.slab(-9, -24.7, 9, -21.4, MZ, .16, 'tread', 'plate', 'plate', tint=(.62, .62, .62), tintb=(.4, .4, .42), kind='lm')
    for x in (-8.8, -3, 3, 8.8): K.cbox((x, MZ / 2 - .08, -21.55), (.16, MZ - .16, .16), 'plate', .012, tint=DK)
    for zz in (-21.5,): K.cbox((0, MZ - .1, zz), (18, .26, .1), 'plate', .012, tint=(.75, .55, .12), col=False)
    K.railing([(-9, -21.45), (9, -21.45)], y=MZ, tint=(.75, .55, .12))
    K.stairs((-11.9, 0, -24.0 + .9), 90, 1.4, MZ, 2.9 + 0.0, 'tread', tint=(.6, .6, .6), solid=False, rail='l', railt=(.75, .55, .12)) if False else None
    K.stairs((-12.4, 0, -23.95), -90, 1.35, MZ, 3.4, 'tread', tint=(.6, .6, .6), solid=False, rail='r', railt=(.75, .55, .12))
    K.stairs((12.4, 0, -23.95), 90, 1.35, MZ, 3.4, 'tread', tint=(.6, .6, .6), solid=False, rail='l', railt=(.75, .55, .12))
    K.prop('steel_frame_shelves_01#unit', (-5.6, MZ, -24.4), 0, tint=(1, 1, 1)); K.prop('steel_frame_shelves_01#unit', (-4.9, MZ, -24.4), 0); K.prop('old_military_crate', (2.2, MZ, -24.0), 8); K.prop('wooden_military_crate', (5.2, MZ, -24.1), -4); K.prop('wooden_military_crate', (5.3, MZ + .46, -24.1), 9)
    # hangar floor: truck, crates, tools
    truck(K, (-2.5, 0, -16.2), 8, OLV, canvas=(.86, .80, .58))
    crate_stack(K, (6.4, 0, -14.2), 18, 5); crate_stack(K, (-9.6, 0, -13.2), -12, 4); crate_stack(K, (9.8, 0, -20.2), 80, 6)
    for x, z, r in ((-11.8, -12.0, 0), (-11.1, -11.7, 40), (11.9, -11.6, 10), (11.2, -11.9, 70), (12.0, -12.4, 30)): K.prop('Barrel_01' if r % 20 else 'Barrel_02', (x, 0, z), r, tint=(1, 1, 1))
    K.prop('metal_tool_chest', (-9.3, 0, -20.9), 90); K.prop('industrial_storage_cart', (2.8, 0, -20.0), 15); K.prop('old_tyre', (-5.8, 0, -18.9), 0, R=rotX(math.pi / 2)); K.prop('old_tyre', (-5.7, .17, -18.95), 30, R=rotX(math.pi / 2)); K.prop('hand_truck', (4.0, 0, -11.1), 170); K.prop('portable_generator', (-12.6, 0, -20.8), 90)
    K.prop('worn_metal_rack', (0.5, 0, -10.6), 180); K.prop('old_military_compressor', (9.4, 0, -11.3), 85); K.prop('korean_fire_extinguisher_01', (-6.2, .8, -10.35), 180, col=None)
    # ---------------------------------------------------------------- command post (mid)
    command_post(K, 0, 0, TAN)
    # ---------------------------------------------------------------- barracks (south west)
    barracks(K, -23, 10.5, -10, 19.0, (1.0, .90, .74))
    comms(K, 8, 10.5, 21, 20.0, (.98, .93, .84))
    # ---------------------------------------------------------------- yard cover, west
    K.container((-14.6, 0, 6.2), 8, (.36, .42, .26), open_=True); K.container((-19.6, 0, -6.6), 90, (.62, .50, .32)); K.container((-19.6, 2.59, -6.2), 96, (.30, .36, .42))
    K.container((-25.2, 0, 15.6), 90, (.34, .38, .28)); K.container((-28.6, 0, -19.0), 90, (.50, .22, .14), open_=True)
    for i, (x, z, a) in enumerate(((-12.2, -4.6, 6), (-10.6, -4.5, -4), (-25.6, -1.0, 88), (-25.5, .7, 92), (-9.4, 7.8, 95))): K.prop('concrete_road_barrier' if i % 2 else 'concrete_road_barrier_02', (x, 0, z), a, tint=(1.05, 1, .92))
    K.sandbags([(-15.6, 0.0), (-13.4, 0.0), (-12.6, 1.6)], 6); K.sandbags([(-15.7, 0.35), (-15.9, 2.0)], 6)
    K.prop('covered_car', (-23.4, 0, 4.4), 28, tint=(1, .95, .85)); crate_stack(K, (-17.2, 0, 1.6), 30, 3); barrels(K, (-22.0, 0, -9.4), 5); K.prop('wooden_military_crate', (-8.0, 0, -7.2), 12); K.prop('wooden_military_crate', (-8.0, .46, -7.2), 2)
    pallet(K, (-27.2, 0, 7.4), 12); K.prop('cement_bag', (-27.3, .15, 7.2), 5); K.prop('cement_bag', (-27.0, .15, 7.8), -8); K.prop('cement_bag', (-27.2, .32, 7.5), 80)
    # yard cover, east
    fuel_tank(K, (17.6, 0, -5.4), 90, 5.2, 1.25, (.80, .76, .66)); K.container((14.4, 0, 6.0), -10, (.55, .46, .30), open_=True); K.container((24.6, 0, 15.4), 90, (.36, .42, .30)); K.container((23.4, 0, 1.4), 4, (.34, .40, .26)); K.container((28.6, 0, -19.0), 90, (.28, .34, .40), open_=True)
    for i, (x, z, a) in enumerate(((12.4, 1.9, 4), (10.8, 2.0, -6), (25.8, -6.0, 90), (25.7, -4.3, 94), (9.4, -7.4, 86))): K.prop('concrete_road_barrier' if i % 2 else 'concrete_road_barrier_02', (x, 0, z), a, tint=(1.05, 1, .92))
    K.sandbags([(15.6, 0.4), (13.6, -.4), (12.6, -2.0)], 6); jeep(K, (21.4, 0, 7.6), -152, (.78, .68, .48)); crate_stack(K, (18.4, 0, 2.0), 65, 4); barrels(K, (21.0, 0, -9.0), 6); K.prop('portable_generator', (11.4, 0, -8.6), 20); K.prop('metal_jerrycan_green', (12.3, 0, -8.7), 40); K.prop('metal_jerrycan_green', (12.7, 0, -8.5), 10)
    # ---------------------------------------------------------------- courtyard (south mid)
    camo_shelter(K, (-1.6, 0, 14.0), 0, 7.6, 6.4, 3.2); K.prop('metal_office_desk', (-2.6, 0, 14.6), 4); K.prop('vintage_radio_transceiver', (-2.3, .79, 14.6), 184, col=None); K.prop('plastic_monobloc_chair_01', (-2.4, 0, 15.6), 165); K.prop('old_military_crate', (.6, 0, 12.4), 24); crate_stack(K, (1.4, 0, 16.2), 12, 3)
    K.sandbags([(-6.6, 11.2), (-3.2, 10.4)], 5); K.sandbags([(2.6, 10.6), (5.4, 11.4)], 5); K.prop('concrete_road_barrier', (-6.8, 0, 17.6), 80); K.prop('concrete_road_barrier_02', (5.6, 0, 18.2), 100); barrels(K, (4.6, 0, 21.8), 4); K.prop('trashbag', (-6.2, 0, 21.4), 30); K.prop('trashbag', (-5.6, 0, 21.8), 120)
    # ---------------------------------------------------------------- spawns
    tent(K, (-34.0, 0, 12.5), 90, 5.0, 7.0, 2.9, (.80, .74, .62)); tent(K, (-34.0, 0, -4.0), 90, 5.0, 7.0, 2.9, (.80, .74, .62)); truck(K, (-34.8, 0, -17.6), 14, (.74, .64, .44), canvas=(1.05, .92, .66)); crate_stack(K, (-30.0, 0, 3.6), 14, 4)
    helicopter(K, (33.6, 0.05, 0.4), 62, (.34, .37, .28)); tent(K, (34.4, 0, 15.6), 90, 5.0, 7.0, 2.9, (.58, .58, .50)); jeep(K, (33.0, 0, -14.6), 30, (.42, .45, .30)); crate_stack(K, (30.2, 0, 9.6), 40, 4)
    # screens between spawns and lanes
    for sx in (-1, 1):
        K.hesco((sx * 27.4, 0, -11.2), 90, 4, 2.0); K.hesco((sx * 27.4, 0, 3.2), 90, 4, 2.0); K.hesco((sx * 28.6, 0, 22.6), 90, 3, 2.0)
        K.twall((sx * 23.6, 0, -14.0), 90, 3, 3.0, tint=(1.05, .99, .9))
    # ---------------------------------------------------------------- perimeter
    for sz in (-1, 1):
        zz = sz * 27.6
        for i in range(9):
            x = -36 + i * 9.0
            if i % 3 == 1: K.twall((x + .1, 0, zz), 0, 6, 3.4, tint=(1.06, 1.0, .9))
            else: K.hesco((x, 0, zz), 0, 8, 2.8, w=1.12)
        K.fence([(-41, sz * 29.2), (41, sz * 29.2)], 2.8)
    for sx in (-1, 1):
        for i in range(6): K.hesco((sx * 39.6, 0, -22.4 + i * 9.0), 90, 8, 2.8, w=1.12)
        K.collide((sx * 39.6, 5, 0), (1.2, 10, 58), 'none')
    for sz in (-1, 1): K.collide((0, 5, sz * 27.8), (80, 10, 1.2), 'none')
    watchtower(K, (-36.0, 0, -24.0), 45, 6.0, TAN); watchtower(K, (36.0, 0, 24.0), 225, 6.0, TAN)
    for x, z, a in ((-27, -25.6, 0), (26, -25.4, 0), (-8, 25.2, 180), (25, 25.2, 180)): light_mast(K, (x, 0, z), a)
    cable_run(K, [(-27, 8.6, -25.6), (-14.2, 6.3, -20)]); cable_run(K, [(14.2, 6.3, -20), (26, 8.6, -25.4)]); cable_run(K, [(5, 7.4, 3), (10, 6.0, 11)]); cable_run(K, [(-5, 7.4, 3), (-12, 4.2, 11)]); cable_run(K, [(2, 7.4, -4), (4, 6.2, -10)])
    # ---------------------------------------------------------------- vegetation and debris
    for _ in range(90):
        x, z = rg.uniform(-40, 40), rg.uniform(-28, 28)
        if wt(np.array([x]), np.array([z]))[0] > .1 or (abs(z) < 24 and abs(x) < 36 and rg.random() < .75): continue
        shrub(K, (x, float(hf(np.array(x), np.array(z))), z), rg.uniform(.35, .8), 'grass_dry')
    for _ in range(150):
        a, r = rg.uniform(0, 6.283), rg.uniform(46, 90); x, z = math.cos(a) * r, math.sin(a) * r * .8
        if abs(x) < 44 and abs(z) < 33: continue
        shrub(K, (x, float(hf(np.array(x), np.array(z))), z), rg.uniform(.6, 1.3), 'grass_dry')
    for x, z, s in ((-29.5, 24.2, .7), (30.6, -24.0, .8), (-38, 20, .6), (38, -8, .5), (3, 25.6, .5)): K.prop('namaqualand_boulder_03', (x, -.25, z), rg.uniform(0, 360), s, tint=(1.05, .96, .85), col='hull')
    # decals
    D = K.decal
    for i in range(26): D((rg.uniform(-38, 38), 0, rg.uniform(-25, 25)), (rg.uniform(1.6, 3.6),) * 2, rg.choice(['dirt', 'gravel', 'crack1', 'sand', 'oil'], p=[.3, .3, .1, .2, .1]), rot=rg.uniform(0, 360))
    for x, z, a in ((-2, 7.0, 82), (-12, 8.6, 78), (9, 7.6, 100), (20, 4.4, 96), (-24, 6.8, 80), (0, -8.2, 90), (12, -8.3, 92), (-12, -8.4, 88)): D((x, 0, z), (2.3, 9.0), 'tires', rot=a, alpha=.42)
    for x, z in ((-2.5, -13.4), (4, -17), (-8, -17), (30, -14)): D((x, 0, z), (2.0, 2.0), 'oil', rot=rg.uniform(0, 360))
    D((33.6, 0, .4), (9.5, 9.5), 'heli'); D((-6, 0, -9.2), (3.2, 3.2), 'arrow', rot=90, alpha=.8); D((13, 0, -13.5), (2.4, 2.4), 'hazard', alpha=.9)
    for x, z in ((-16, 3.5), (12, 3.6), (22.6, -7.4), (-7.8, 1.6)): D((x, 0, z), (3.4, 3.4), 'scorch', rot=rg.uniform(0, 360), alpha=.85)
    # ---------------------------------------------------------------- gameplay
    M = K.meta
    M['spawns'] = {'a': [[-35, 0, -10, 90], [-33.5, 0, -11.5, 90], [-35.5, 0, -8, 90], [-31.5, 0, -9, 90], [-34, 0, 4.2, 90], [-32, 0, 5.6, 90], [-36, 0, 5.4, 90], [-31.6, 0, 18.2, 90], [-34.5, 0, 19, 90], [-31.4, 0, -13.6, 90]],
                   'b': [[35, 0, -8.6, -90], [33.4, 0, -9.6, -90], [36, 0, -6.4, -90], [31, 0, -8.4, -90], [34, 0, 8.6, -90], [32.2, 0, 10.6, -90], [36.2, 0, 9.2, -90], [31.6, 0, 19.4, -90], [34.6, 0, 20.6, -90], [31.2, 0, -20.6, -90]],
                   'ffa': [[-35, 0, -10, 90], [35, 0, -8, -90], [-11.5, 0, -18, 90], [11.6, 0, -15, -90], [0, 0, 22.8, 0], [-16.5, 0, 22.4, 90], [16, 0, 22.8, -90], [-26, 0, -24, 120], [25.6, 0, -23.6, 220], [-21, 0, -2.6, 90], [20.2, 0, 4.4, -90], [-6.8, 0, 8.6, 0], [7, 0, -8.2, 0], [31.5, 0, 12.4, -90], [-31, 0, 8.2, 90]]}
    M['points'] = {'dom': [['A', [-20.6, 0, -2.4], 3.4], ['B', [0, 0, 0], 3.6], ['C', [20.6, 0, -2.0], 3.4]], 'hp': [[[0, 0, 0], [4.6, 3.4]], [[0.5, 0, -16.6], [6, 4.2]], [[-1.0, 0, 14.0], [4.4, 3.8]], [[-16.6, 0, 14.8], [5.6, 3.6]], [[19.6, 0, 1.0], [5, 4]]], 'snd': [['A', [6.8, 0, -17.4], 2.6], ['B', [14.4, 0, 14.4], 2.6]]}
    M['snd_attack'] = 'a'; M['pano'] = [[0, 2.2, 8], [-20, 2.0, 0], [20, 2.0, 0], [0, 2.4, -14], [0, 1.7, 0], [-16.5, 1.7, 14.8], [14.5, 1.7, 15], [0, 5.0, 0]]
    M['title'] = 'KASIR OUTPOST'; M['blurb'] = 'Forward operating base, southern desert'; M['ambience'] = 'desert'
    return K
SKY = dict(hdr='goegap', sun_az=62, sun_el=43, sun=(3.35, 2.95, 2.35), ambient=.92, ambient_tint=(1.20, 1.0, .80), display=1.0, sun_ang=.012)
ENV = dict(bounds=[(-42, -.5, -31), (42, 11.5, 31)], probe=(2.0, 1.5, 2.0), fog=(.74, .66, .54, .0028), fog2=(.42, .32, .18, .05), exposure=1.0, haze=(.80, .72, .60, .35))
if __name__ == '__main__':
    q = '-q' in sys.argv; K = make(q); K.build(None, dict(texels=8.6, atlas=(2048, 2048), tex='-t' not in sys.argv, bake=[24, 2, 48, 10, 3] if q else [64, 3, 224, 32, 3]), SKY, ENV)
