"""Menu stage: a dusk hangar. The operator stands near the origin facing +x, the camera looks back along -x toward the open doors."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mapkit import *
from blocks import *
def make(quick=False):
    K = Kit('lobby', 5); rg = K.rng
    for m in ('concfloor', 'corrworn', 'conc', 'plate', 'paint', 'canvas', 'planks', 'container', 'sand', 'rubber', 'tread'): K.layer(m)
    DKG, OLV = (.30, .31, .33), (.40, .44, .30)
    hf = lambda x, z: -.02 + np.maximum(np.abs(x) - 60, 0) * .02
    K.terrain(hf, -26, -14, 14, 14, 1.0, ('concfloor', 'sand'), lambda x, z: np.clip((-17 - x) * .25, 0, .9), lambda x, z: np.stack([np.ones_like(x)] * 3, 1) * .86)
    K.lmscale = .22; K.far = True; K.terrain(hf, -130, -90, 60, 90, 5.0, ('sand', 'concfloor'), lambda x, z: .12 + .1 * np.sin(x * .1), None, skip=lambda x, z: (x > -26) & (x < 14) & (np.abs(z) < 14), col=False)
    for i in range(9):
        a = math.pi + (i - 4) * .22; r = rg.uniform(80, 118); nm = 'namaqualand_cliff_02' if i % 2 else 'namaqualand_cliff_01'; x, z = math.cos(a) * r, math.sin(a) * r; K.prop(nm, (x, -1.5, z), face_yaw(nm, x, z), rg.uniform(1.6, 2.6), tint=(1.0, .9, .78), col=None)
    K.far = False; K.lmscale = 1.0
    hangar(K, -15, -9, 11, 9, 6.0, 8.6, doors=((0, 10.0, 5.2),), side=((-9.0, 1.5, 2.5),), tint=(.86, .88, .90))
    # blank off the near doors behind the camera
    K.wall((11.3, 9), (11.3, -9), 6.0, 'corrworn', t=.1, tint=(.5, .52, .55), tint_in=(.5, .52, .55))
    helicopter(K, (-7.4, 0, -3.9), 18, (.30, .33, .27), rotor=32); truck(K, (-9.4, 0, 4.9), -12, OLV, canvas=(.80, .74, .55))
    # armoury wall, north side
    for i, x in enumerate((1.2, 2.55, 3.9)): K.prop('worn_metal_rack', (x, 0, -8.2), 0)
    K.prop('metal_tool_chest', (5.4, 0, -8.1), 0); K.prop('metal_office_desk', (3.2, 0, -5.2), 180, tint=(.7, .7, .72)); K.prop('portable_searchlight', (-1.6, 0, -6.8), 40); locker(K, (7.6, 0, -8.4), 0, 4)
    crate_stack(K, (-2.6, 0, 6.4), 24, 6); crate_stack(K, (1.6, 0, 7.3), 5, 4); big_crate(K, (4.2, 0, 7.4), -6); barrels(K, (-5.0, 0, 7.4), 5); K.prop('old_military_crate', (-.6, 0, 7.6), 12); K.prop('wooden_military_crate', (-3.6, 0, -7.6), 6); K.prop('wooden_military_crate', (-3.6, .46, -7.6), -4)
    K.prop('industrial_storage_cart', (-3.2, 0, 3.7), 70); K.prop('metal_jerrycan_green', (-1.5, 0, 5.5), 30); K.prop('metal_jerrycan_green', (-1.1, 0, 5.75), 76); K.prop('old_tyre', (-5.8, 0, 7.9), 0); K.prop('old_tyre', (-5.8, .2, 7.9), 30); K.prop('hand_truck', (5.9, 0, 8.3), 180); K.prop('old_military_compressor', (-12.4, 0, -7.0), 90)
    K.sandbags([(-14.2, -5.9), (-12.6, -5.9)], 4) if False else None
    # stage light: warm key over the operator, cool work lights along the armoury
    K.lamp((3.6, 4.6, 1.9), (1.3, .5), (1, .86, .66), 9.0, 20, 9.0, 9, 62, (-.42, -1, -.22)); K.lamp((3.0, 4.4, -2.2), (1.3, .2), (.62, .80, 1), 7.0, 0, 4.0, 8, 70, (-.3, -1, .35))
    for x in (1.2, 3.9): K.lamp((x, 3.5, -7.6), (1.25, .16), (.85, .95, 1), 8.0, 0, 2.6, 6)
    for x, z in ((-20, -6), (-20, 6)): K.twall((x, 0, z), 90, 3, 3.0)
    for i in range(16): K.decal((rg.uniform(-13, 9), 0, rg.uniform(-7, 7)), (rg.uniform(1.4, 3.2),) * 2, rg.choice(['oil', 'crack1', 'dirt', 'tires']), rot=rg.uniform(0, 360), alpha=.7)
    K.decal((0, 0, 0), (3.4, 3.4), 'heli', alpha=.55); K.decal((-15.1 + .2, 6.4, 0), (2.0, 2.0), 'vanguard', n=(1, 0, 0), depth=.4)
    M = K.meta; M['spawns'] = {'a': [[0, 0, 0, 90]], 'b': [[-8, 0, 2, 90]], 'ffa': [[0, 0, 0, 90]]}; M['points'] = {'dom': [], 'hp': [], 'snd': []}; M['pano'] = [[1.5, 1.6, 0]]; M['title'] = 'HANGAR'; M['ambience'] = 'industrial'
    return K
SKY = dict(hdr='industrial_sunset_02_puresky', sun_az=-82, sun_el=11, sun=(4.4, 2.75, 1.45), ambient=.55, ambient_tint=(1.0, .96, 1.0), display=1.0, sun_ang=.02)
ENV = dict(bounds=[(-17, -.5, -10), (12, 8.0, 10)], probe=(1.5, 1.2, 1.5), fog=(.62, .50, .42, .0045), fog2=(.70, .42, .20, .04), exposure=1.0, haze=(.86, .62, .42, .35), grade=[1.0, 1.06, .16, 0.0])
if __name__ == '__main__':
    q = '-q' in sys.argv; K = make(q); K.build(None, dict(texels=11, atlas=(1024, 1024), tex='-t' not in sys.argv, bake=[24, 2, 48, 10, 3] if q else [96, 4, 320, 48, 3]), SKY, ENV)
