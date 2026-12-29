"""Convert Poly Haven scans to mobile budgets. usage: props.py [names...]; writes work/props/<name>.npz and layer images"""
import sys, os, re, math, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import RAW, WORK, need
OUT = os.environ.get('IV_PROPS', f'{WORK}/props'); os.makedirs(OUT, exist_ok=True)
# name: (target tris, surface, include regex or None, options)
CFG = {
 'Barrel_01': (420, 'metal', None, {}), 'Barrel_02': (420, 'metal', None, {}), 'barrel_03': (420, 'metal', None, {}),
 'ammo_box': (420, 'metal', None, {'scale': 1.0}), 'boulder_01': (700, 'rock', None, {}), 'cardboard_box_01': (180, 'wood', None, {}),
 'cement_bag': (300, 'sand', None, {}), 'concrete_road_barrier': (520, 'concrete', None, {}), 'concrete_road_barrier_02': (520, 'concrete', None, {}),
 'covered_car': (3600, 'metal', None, {}), 'exterior_aircon_unit': (900, 'metal', None, {'mats': 1}), 'fire_hydrant': (900, 'metal', None, {}),
 'hand_truck': (900, 'metal', None, {}), 'industrial_pastic_container': (420, 'wood', None, {}), 'industrial_storage_cart': (1200, 'metal', None, {}),
 'machete': (900, 'metal', None, {}), 'medical_box': (420, 'metal', None, {}), 'metal_jerrycan': (420, 'metal', None, {}), 'metal_jerrycan_green': (420, 'metal', None, {}),
 'metal_office_desk': (900, 'metal', None, {}), 'metal_tool_chest': (700, 'metal', None, {}), 'metal_trash_can': (900, 'metal', None, {'mats': 1}),
 'modular_street_seating': (900, 'wood', r'^(legs_double|seat|seat_back|back_support_[rl]|crossbar)', {'mats': 1}),
 'namaqualand_boulder_02': (900, 'rock', None, {}), 'namaqualand_boulder_03': (900, 'rock', None, {}), 'namaqualand_boulder_05': (600, 'rock', None, {}),
 'namaqualand_cliff_01': (1600, 'rock', None, {}), 'namaqualand_cliff_02': (2600, 'rock', None, {}), 'rock_face_01': (1200, 'rock', None, {}), 'rock_face_02': (1000, 'rock', None, {}),
 'old_military_compressor': (2600, 'metal', None, {'mats': 1}), 'old_military_crate': (600, 'wood', None, {}), 'old_tyre': (420, 'rubber', None, {}),
 'plastic_crate_01': (500, 'wood', None, {}), 'plastic_crate_02': (420, 'wood', None, {}), 'plastic_jerrycan': (420, 'wood', None, {}),
 'portable_generator': (2000, 'metal', None, {'mats': 1}), 'power_box_01': (500, 'metal', None, {}), 'propane_tank': (520, 'metal', None, {}),
 'rollershutter_door': (700, 'metal', None, {'mats': 1}), 'rollershutter_window_01': (700, 'metal', None, {'mats': 1}), 'security_camera_01': (600, 'metal', None, {'mats': 1}),
 'small_lpg_tank': (520, 'metal', None, {}), 'steel_frame_shelves_01': (1300, 'metal', None, {}), 'steel_frame_shelves_02': (900, 'metal', None, {}),
 'street_lamp_01': (900, 'metal', None, {'mats': 1}), 'street_lamp_02': (900, 'metal', None, {'mats': 1}), 'trashbag': (420, 'fabric', None, {}),
 'utility_box_01': (600, 'metal', None, {}), 'utility_box_02': (700, 'metal', None, {}), 'water_manhole_cover': (160, 'metal', None, {}),
 'wooden_barrels_01': (900, 'wood', None, {'mats': 1}), 'wooden_crate_01': (420, 'wood', None, {}), 'wooden_crate_02': (420, 'wood', None, {}), 'wooden_military_crate': (700, 'wood', None, {}),
 'worn_metal_rack': (900, 'metal', None, {}), 'mounted_fluorescent_lights': (300, 'metal', None, {'mats': 1}), 'hanging_industrial_lamp': (420, 'metal', None, {'mats': 1}),
 'industrial_wall_lamp': (420, 'metal', None, {'mats': 1}), 'SchoolDesk_01': (700, 'wood', None, {}), 'plastic_monobloc_chair_01': (700, 'wood', None, {}), 'classic_laptop': (900, 'metal', None, {'mats': 1}),
 'WetFloorSign_01': (160, 'wood', None, {}), 'korean_fire_extinguisher_01': (700, 'metal', None, {'mats': 1}), 'ladder_sectioned_01': (900, 'metal', None, {}),
 'vintage_radio_transceiver': (1500, 'metal', None, {'mats': 1}), 'portable_searchlight': (900, 'metal', None, {'mats': 1}), 'overhead_crane': (5200, 'metal', r'^overhead_crane$|winch', {'mats': 1}),
 'modular_industrial_pipes_01': (900, 'metal', r'pipe0(2|4|6)$', {'mats': 1}), 'modular_fire_escape': (4200, 'metal', None, {'mats': 1}),
 'dead_tree_trunk': (900, 'wood', None, {}), 'binoculars': (900, 'metal', None, {'mats': 1}), 'security_light': (700, 'metal', None, {'mats': 1}),
}
PARTS = {  # variants pulled out of kits: key -> (source, regex, tris)
 'steel_frame_shelves_01#unit': ('steel_frame_shelves_02', None, 900),
 'modular_airduct_rectangular_01#triple': ('modular_airduct_rectangular_01', r'_tripple_01$', 260),
 'modular_airduct_rectangular_01#corner': ('modular_airduct_rectangular_01', r'_corner_01$', 420),
 'modular_airduct_rectangular_01#vent': ('modular_airduct_rectangular_01', r'_vent_01$', 160),
 'rollershutter_door#clean': ('rollershutter_door', r'^rollershutter_door$', 300), 'rollershutter_door#tag': ('rollershutter_door', r'graffiti', 300), 'rollershutter_window_01#clean': ('rollershutter_window_01', r'^rollershutter_window_01$', 300), 'rollershutter_window_01#tag': ('rollershutter_window_01', r'graffiti', 300),
 'exterior_aircon_unit#clean': ('exterior_aircon_unit', r'^exterior_aircon_unit$', 900), 'exterior_aircon_unit#rust': ('exterior_aircon_unit', r'rusted', 900),
 'flood_lights#stand': ('flood_lights', r'(stand|tripod).*', 2200),
}
def tri_area(v, t): return np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2
def dark_spot(im):
    import cv2
    d = cv2.resize(cv2.imread(im['diff']), (64, 64), interpolation=cv2.INTER_AREA).astype(float).max(2); d = cv2.erode(-d, np.ones((3, 3))); y, x = np.unravel_index(np.argmax(d), d.shape); return [(x + .5) / 64, (y + .5) / 64]
def sample(v, t, n, r):
    a = tri_area(v, t); k = r.choice(len(t), n, p=a / a.sum()); u, w = r.random((2, n)); f = u + w > 1; u[f], w[f] = 1 - u[f], 1 - w[f]; return v[t[k, 0]] * (1 - u - w)[:, None] + v[t[k, 1]] * u[:, None] + v[t[k, 2]] * w[:, None]
def rays(lo, hi, n=26):
    """(origin, direction) pairs looking at a box from 18 sides, more from above than below"""
    c, R = (lo + hi) / 2, np.linalg.norm(hi - lo) / 2; g = (np.arange(n) + .5) / n * 2 - 1; X, Y = np.meshgrid(g, g); k = X * X + Y * Y < 1; X, Y = X[k], Y[k]; out = []
    for el, cnt in ((12, 7), (40, 6), (75, 3), (-20, 2)):
        for i in range(cnt):
            a = 2 * math.pi * (i + .37 * (el % 5)) / cnt; e = math.radians(el); d = np.array([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)]); u = np.cross(d, [.01, 1, .02]); u /= np.linalg.norm(u); w = np.cross(d, u)
            for x, y in zip(X, Y): out.append((c + (d * 2 + u * x + w * y) * R, -d))
    return out
def look(v, t, R):
    """per ray: 0 nothing, 1 the front of a surface, 2 the inside of one"""
    from mathutils.bvhtree import BVHTree
    b = BVHTree.FromPolygons(v.tolist(), t.tolist()); r = np.zeros(len(R), np.uint8); z = np.full(len(R), 1e9)
    for i, (o, d) in enumerate(R):
        h = b.ray_cast(o, d)
        if h[0] is not None: r[i] = 1 if h[1][0] * d[0] + h[1][1] * d[1] + h[1][2] * d[2] < 0 else 2; z[i] = h[3]
    return r, z
def fit(m, budget, size, name, cap=2.0, goal=.012):
    """Simplifies to the budget, but spends up to cap times as much while a viewer could still see holes."""
    import simplify as SM
    t0 = m['tri'].astype(np.int32)
    if len(t0) <= budget: return m
    u3 = np.c_[m['uv'], np.zeros(len(m['v']))]; dens = np.sqrt(tri_area(m['v'], t0).sum() / max(1e-9, tri_area(u3, t0).sum())); at = np.concatenate([m['n'], m['uv']], 1)
    R = rays(m['v'].min(0), m['v'].max(0)); r0, z0 = look(m['v'], t0, R); see = r0 == 1; best = None; b = budget
    while b <= budget * cap + 1:
        for wn in (.004, .010):
            t, err = SM.simplify_attr(t0, m['v'], at, np.r_[np.full(3, size * wn), np.full(2, dens * .10)], size * .05, b, SM.ABS | SM.PRUNE); r1, z1 = look(m['v'], t, R); bad = ((r1 != 1) & see).sum() / see.sum(); off = (np.abs(z1 - z0)[(r1 == 1) & see] > size * .02).mean(); sil = ((r0 == 0) & (r1 > 0)).sum() / see.sum(); q = bad + off * .5 + sil * .5
            if best is None or q < best[0] * .85: best = (q, t, bad, off, sil)
        if best[0] < goal: break
        b = int(b * 1.22) + 1
    q, t, bad, off, sil = best
    print(f'    {name}: {len(t0)} -> {len(t)} tris (budget {budget}), holes {bad * 100:.1f}%, moved {off * 100:.1f}%, outline {sil * 100:.1f}%', flush=True); ks = ('v', 'n', 't', 'tw', 'uv'); t, *s = SM.compact(SM.cache(t, len(m['v'])), *[m[k] for k in ks]); return dict(id=m['id'], tri=t, **dict(zip(ks, s)))
def surfaces(name, rx=None):
    """full detail surfaces of a scan, one per material: dict(id, mat, im, v, n, t, tw, uv, tri, node), y up, v down"""
    import bpy
    src, r0 = (PARTS[name][0], PARTS[name][1]) if name in PARTS else (name, CFG[name][2] if name in CFG else None); rx = rx or r0
    d = need('model', src); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{d}/{src}.gltf')
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and (rx is None or re.search(rx, o.name))]
    if not obs: raise SystemExit(f'{name}: no parts in {[o.name for o in bpy.data.objects][:80]}')
    fac = {m['name']: m.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1])[:3] for m in json.load(open(f'{d}/{src}.gltf')).get('materials', [])}; groups = {}; y = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
    for o in obs:
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
        if not me.uv_layers: continue
        me.calc_loop_triangles()
        try: me.calc_tangents()
        except Exception: pass
        nl, nt = len(me.loops), len(me.loop_triangles); g = lambda c, k, n, dt=np.float32: (lambda a: (c.foreach_get(k, a), a)[1])(np.empty(n, dt))
        co = g(me.vertices, 'co', len(me.vertices) * 3).reshape(-1, 3); vi = g(me.loops, 'vertex_index', nl, np.int32); no = g(me.loops, 'normal', nl * 3).reshape(-1, 3); ta = g(me.loops, 'tangent', nl * 3).reshape(-1, 3); bs = g(me.loops, 'bitangent_sign', nl); uv = g(me.uv_layers[0].data, 'uv', nl * 2).reshape(-1, 2) * [1, -1] + [0, 1]; tri = g(me.loop_triangles, 'loops', nt * 3, np.int32).reshape(-1, 3); mi = g(me.loop_triangles, 'material_index', nt, np.int32)
        for k in np.unique(mi):
            mat = me.materials[k] if len(me.materials) > k else None
            if mat is not None and re.search('bulb', mat.name): continue
            groups.setdefault(mat.name if mat else 'x', []).append((y(co[vi]), y(no), y(ta), bs, uv, tri[mi == k], mat, y(np.array(o.matrix_world.translation)[None])[0]))
    out = []
    for mn, gs in sorted(groups.items(), key=lambda kv: -sum(len(g[5]) for g in kv[1])):
        im = {}
        for nd in (gs[0][6].node_tree.nodes if gs[0][6] else []):
            if nd.type == 'TEX_IMAGE' and nd.image:
                f = bpy.path.abspath(nd.image.filepath) or nd.image.name; b = os.path.basename(f); k = next((q for q, x in (('nor', '_nor'), ('arm', '_(arm|rough|metal)(ness|allic)?'), ('op', '_(opacity|alpha)'), ('emi', '_emi')) if re.search(x + r'(_|\.|-|$|ssive)', b)), 'diff'); im.setdefault(k, f)
        card = 'diff' not in im and 'op' in im  # cut-out cards such as wire mesh, only the prop baker uses them
        if 'diff' not in im and not card and not (out and re.search('glass|screen|lens', mn)): continue
        off = np.cumsum([0] + [len(g[0]) for g in gs]); V, N, T, W, UV = (np.concatenate([g[i] for g in gs]) for i in range(5)); TR = np.concatenate([g[5] + o for g, o in zip(gs, off)]); q = np.concatenate([np.round(V, 5), np.round(N, 2), np.round(UV, 4), W[:, None]], 1)[TR.ravel()]; _, ix, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); k = TR.ravel()[ix]; t = inv.reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        out.append(dict(id=re.sub(r'\W', '_', f'{src}__{mn}'), mat=mn, im=im, card=card, tint=fac.get(re.sub(r'\.\d+$', '', mn), [1, 1, 1]), node=gs[0][7], v=V[k].astype(np.float32), n=N[k].astype(np.float32), t=T[k].astype(np.float32), tw=W[k], uv=UV[k].astype(np.float32), tri=t))
    return out
def save(out, mats, surf, raw=False):
    """stands the prop on the ground, centred"""
    a = np.concatenate([m['v'] for m in mats]); lo, hi = a.min(0), a.max(0)
    if not raw:
        off = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2], np.float32); lo, hi = lo - off, hi - off
        for m in mats: m['v'] = m['v'] - off
    np.savez_compressed(out, p=np.array(dict(mats=[{k: m[k] for k in ('id', 'v', 'n', 't', 'tw', 'uv', 'tri')} for m in mats], lo=lo.astype(float), hi=hi.astype(float), surf=surf), dtype=object))
def run(names):
    import propbake as PB
    for name in names:
        out = f'{OUT}/{name}.npz'
        if os.path.exists(out) and '-f' not in sys.argv: continue
        if name in PB.CFG or name.split('#')[0] in PB.CFG: PB.run([name]); continue
        tris, surf = PARTS[name][2] if name in PARTS else CFG[name][0], (CFG.get(PARTS[name][0], (0, 'metal')) if name in PARTS else CFG[name])[1]; S = [m for m in surfaces(name) if not m['card']]; raw = [m for m in S if 'diff' in m['im']]
        for g in S:  # glass keeps its shape and borrows a dark spot of the main texture
            if 'diff' in g['im']: json.dump(g['im'], open(f'{WORK}/props/{g["id"]}.tex.json', 'w')); continue
            m = raw[0]; g['uv'][:] = dark_spot(m['im']); m['tri'] = np.concatenate([m['tri'], g['tri'] + len(m['v'])])
            for q in ('v', 'n', 't', 'tw', 'uv'): m[q] = np.concatenate([m[q], g[q]])
        size = float(np.linalg.norm(np.ptp(np.concatenate([m['v'] for m in raw]), 0))); area = [tri_area(m['v'], m['tri']).sum() for m in raw]; mats = [fit(m, max(60, int(tris * a / sum(area))), size, name) for m, a in zip(raw, area)]
        save(out, mats, surf, (PARTS.get(name) or CFG[name])[3].get('raw') if name in CFG else False); print(name, 'tris', sum(len(m['tri']) for m in mats), 'of', sum(len(m['tri']) for m in raw), 'mats', len(mats), flush=True)
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != '-f'] or (list(CFG) + list(PARTS))
    run(a)
