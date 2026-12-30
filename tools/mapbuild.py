"""UV2 atlas, GI bake, mesh decals, chunking and export for a Kit."""
import json, math, os, subprocess, time
import numpy as np, cv2, xatlas
from mapkit import *
from mapkit import MATS
import texarray as TA, shadowproxy as SP, surfdetail as SD
from decals import DECALS, LEAF
LM_MAX, SUNK = 4.0, 1.0
LEAF_ALB = {'chainlink': (.4, .4, .4), 'razor': (.4, .4, .4), 'camonet': (.24, .18, .10), 'camonet_snow': (.62, .64, .68), 'camonet_green': (.08, .09, .04), 'grass_dry': (.32, .23, .11), 'grass_green': (.10, .14, .04), 'reeds': (.25, .19, .09), 'weldmesh': (.4, .4, .38), 'fir': (.05, .08, .03), 'fir_snow': (.42, .45, .50), 'firs': (.05, .07, .03), 'firs_snow': (.36, .39, .44), 'leafy': (.07, .10, .035), 'olive': (.09, .10, .04), 'leafies': (.08, .10, .035), 'bush': (.11, .11, .055), 'frond': (.14, .16, .07), 'ivy': (.06, .08, .025)}
rgba = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8).copy().view('<i4').ravel()
enc = lambda x: np.sqrt(np.clip(x / LM_MAX, 0, 1))
def load_hdr(name, res='1k'):
    p = f'{RAW}/hdr{res}/{name}_{res}.hdr'
    if not os.path.exists(p): subprocess.run([sys.executable, f'{HERE}/ph_fetch.py', 'hdri', f'{RAW}/hdr{res}', res, name], check=True)
    return cv2.imread(p, cv2.IMREAD_ANYDEPTH | cv2.IMREAD_COLOR)[:, :, ::-1].astype(np.float32)
def sky_setup(sky):
    """returns (sky image for the baker, sun direction). Panorama convention: u=.5 faces -Z, matching the shaders"""
    a = load_hdr(sky['hdr']); h, w = a.shape[:2]; lum = a @ np.array([.2126, .7152, .0722], np.float32)
    y, x = np.unravel_index(np.argmax(cv2.GaussianBlur(np.minimum(lum, 1e5), (0, 0), 2)), lum.shape)
    if 'sun_uv' in sky: x, y = sky['sun_uv'][0] * w, sky['sun_uv'][1] * h
    az0 = ((x + .5) / w - .5) * 2 * math.pi
    want = math.radians(sky.get('sun_az', math.degrees(az0))); shift = int(round((want - az0) / (2 * math.pi) * w)); a = np.roll(a, shift, 1)
    el = math.radians(sky['sun_el']) if 'sun_el' in sky else math.pi / 2 - (y + .5) / h * math.pi
    d = np.array([math.sin(want) * math.cos(el), math.sin(el), -math.cos(want) * math.cos(el)])
    m = np.percentile(a[:h // 2].max(2), 97.5); a = a * np.minimum(1, m / np.maximum(1e-6, a.max(2)))[..., None]
    th = (np.arange(h) + .5) / h * math.pi; wt = np.maximum(0, np.cos(th)) * np.sin(th); e = (a[:, :].mean(1) * wt[:, None])[:h // 2].sum(0) / wt[:h // 2].sum(); k = sky['ambient'] / (e @ [.2126, .7152, .0722])
    a = a * k * np.asarray(sky.get('ambient_tint', (1, 1, 1)), np.float32)
    if 'ground' in sky: a[h // 2:] = np.asarray(sky['ground'], np.float32)
    return a, d, shift / w, k
def build(K, out, opts, sky, env):
    t0 = time.time(); od = f'{GAME}/maps/{K.name}'; os.makedirs(od, exist_ok=True); rp = f'maps/{K.name}'; wd = f'{WORK}/{K.name}'; os.makedirs(wd, exist_ok=True); res = opts.get('res', 1024)
    ml, mavg = TA.mat_layers(K.layers, res); pl, pavg = TA.prop_layers(K.props, opts.get('pres', 512)) if K.props else ([], np.zeros((0, 3)))
    if opts.get('tex', True):
        TA.write_array(ml, f'{od}/mat', f'{rp}/mat', res)
        if pl: TA.write_array(pl, f'{od}/prop', f'{rp}/prop', opts.get('pres', 512))
    # ---- flatten
    P = K.parts
    for p in P:
        p['tw'] = p.get('tw', np.ones(len(p['v'])))
    off = np.cumsum([0] + [len(p['v']) for p in P]); V = np.concatenate([p['v'] for p in P]); N = np.concatenate([p['n'] for p in P]); T3 = np.concatenate([p['t'] for p in P]); TW = np.concatenate([p['tw'] for p in P]); UV = np.concatenate([p['uv'] for p in P]); TINT = np.concatenate([p['tint'] for p in P]); BL = np.concatenate([p['blend'] for p in P])
    TR = np.concatenate([p['tri'] + o for p, o in zip(P, off)]); pid = np.concatenate([np.full(len(p['tri']), i) for i, p in enumerate(P)]); kinds = np.array([p['kind'] for p in P])
    nl = np.linalg.norm(N, axis=1); N = N / np.maximum(1e-9, nl)[:, None]
    ar = np.linalg.norm(np.cross(V[TR[:, 1]] - V[TR[:, 0]], V[TR[:, 2]] - V[TR[:, 0]]), axis=1) / 2; keep = ar > 1e-9; TR, pid, ar = TR[keep], pid[keep], ar[keep]
    tk = kinds[pid]; islm = (tk == 'lm') | (tk == 'gnd')
    # ---- lightmap atlas
    planar = {i: P[i]['planar'] for i in range(len(P)) if P[i].get('planar')}; isp = np.array([i in planar for i in range(len(P))])[pid]; RY = max([o[4] + o[5] for o in planar.values()], default=0)  # terrain gets fixed square regions in the top rows
    lmt = np.where(islm & ~isp)[0]; scales = sorted({p['lms'] for i, p in enumerate(P) if p['kind'] in ('lm', 'gnd') and i not in planar}); W, H = opts.get('atlas', (2048, 2048)); tpu = opts.get('texels', 9.0); groups = []
    for sc in scales:
        t = lmt[np.array([P[i]['lms'] == sc for i in pid[lmt]])]; u, inv = np.unique(TR[t], return_inverse=True); groups.append((sc, t, u, inv.reshape(-1, 3)))
    while True:
        at = xatlas.Atlas()
        for sc, t, u, tri in groups: at.add_mesh((V[u] * sc).astype(np.float32), tri.astype(np.uint32), N[u].astype(np.float32))
        co = xatlas.ChartOptions(); co.max_iterations = 1; co.normal_deviation_weight = 2.0; co.max_cost = 2.0; po = xatlas.PackOptions(); po.resolution = min(W, H - RY) if RY else max(W, H); po.texels_per_unit = tpu; po.padding = 3; po.bilinear = True; po.blockAlign = False; po.rotate_charts = True
        at.generate(co, po)
        print(f'  atlas try tpu {tpu:.2f} lm {len(lmt)} -> {at.width}x{at.height} pages {at.atlas_count} {time.time() - t0:.1f}s', flush=True)
        if at.atlas_count <= 1 and at.height <= H - RY and at.width <= W: break
        tpu *= max(.55, min(.93, math.sqrt((H - RY) * W / max(1, at.width * at.height * max(1, at.atlas_count))) * .96))
    print(f'[{K.name}] parts {len(P)} tris {len(TR)} lm tris {len(lmt)} texels/m {tpu:.2f} atlas {at.width}x{at.height} charts {at.chart_count} {time.time() - t0:.1f}s', flush=True)
    nv, nn, nt3, ntw, nuv, ntint, nbl, nuv2, ntr, npid, src_t = [], [], [], [], [], [], [], [], [], [], []; b = 0
    for gi, (sc, t, u, tri) in enumerate(groups):
        vm, idx, uv2 = at.get_mesh(gi); o = u[vm]; idx = idx.reshape(-1, 3)
        nv.append(V[o]); nn.append(N[o]); nt3.append(T3[o]); ntw.append(TW[o]); nuv.append(UV[o]); ntint.append(TINT[o]); nbl.append(BL[o]); nuv2.append(uv2 * [at.width / W, at.height / H] + [0, RY / H]); ntr.append(idx + b); npid.append(pid[t]); b += len(o)
    for i, (px, pz, size, ox, oy, rs) in planar.items():
        t = np.where(pid == i)[0]; o, inv = np.unique(TR[t], return_inverse=True); nv.append(V[o]); nn.append(N[o]); nt3.append(T3[o]); ntw.append(TW[o]); nuv.append(UV[o]); ntint.append(TINT[o]); nbl.append(BL[o]); nuv2.append((np.clip((V[o][:, [0, 2]] - [px, pz]) / size, 0, 1) * (rs - 4) + 2 + [ox, oy]) / [W, H]); ntr.append(inv.reshape(-1, 3) + b); npid.append(pid[t]); b += len(o)
    rest = np.where(~islm)[0]; u, inv = np.unique(TR[rest], return_inverse=True)
    nv.append(V[u]); nn.append(N[u]); nt3.append(T3[u]); ntw.append(TW[u]); nuv.append(UV[u]); ntint.append(TINT[u]); nbl.append(BL[u]); nuv2.append(np.zeros((len(u), 2))); ntr.append(inv.reshape(-1, 3) + b); npid.append(pid[rest]); nlm = b
    V, N, T3, TW, UV, TINT, BL, UV2, TR, pid = [np.concatenate(a) for a in (nv, nn, nt3, ntw, nuv, ntint, nbl, nuv2, ntr, npid)]; tk = kinds[pid]; islm = (tk == 'lm') | (tk == 'gnd')
    # ---- baker input
    lay = np.array([p['lay'] if p['kind'] in ('lm', 'gnd', 'vb') else 0 for p in P]); layb = np.array([p['layb'] for p in P]); tt = TINT[TR].mean(1); bl = BL[TR].mean(1)[:, None]; alb = np.zeros((len(TR), 3)); g = np.isin(tk, ('lm', 'gnd', 'vb'))
    alb[g] = (mavg[lay[pid[g]]] * (1 - bl[g]) + mavg[layb[pid[g]]] * bl[g]) * tt[g]
    for i, p in enumerate(P):
        if p['kind'] == 'prop': alb[pid == i] = pavg[K.props.index(p['lay'])] * tt[pid == i]
        elif p['kind'] == 'leaf': alb[pid == i] = np.array(LEAF_ALB[p['lay']]) * tt[pid == i]
    emi = np.zeros((len(TR), 3)); e = tk == 'emis'; pe = np.array([p['emis'] for p in P]); emi[e] = tt[e] * np.minimum(pe[pid[e]], 6)[:, None] * .5; e = (tk == 'prop') & (pe[pid] > 0); emi[e] = alb[e] * pe[pid[e]][:, None] * .55  # lit windows
    fl = np.zeros(len(TR), int); dbl = np.array([p['dbl'] for p in P]); fl |= dbl[pid].astype(int); sh = np.array([p['shadow'] for p in P]); fl |= (~sh[pid]).astype(int) * 4; al = np.array([p['alpha'] for p in P])[pid]
    use = tk != 'glass'; skyimg, sund, skyrot, skyk = sky_setup(sky); sunc = np.asarray(sky['sun'], float)
    lo, hi = np.array(env['bounds'][0], float), np.array(env['bounds'][1], float); st = np.array(env.get('probe', (2.0, 1.5, 2.0))); dim = np.maximum(2, np.ceil((hi - lo) / st).astype(int) + 1)
    vbi = np.unique(TR[use & ~islm]); D = dict(pos=V, nrm=N, uv2=UV2, tri=TR[use], tri_page=np.where(islm[use], 0, -1), tri_alb=np.clip(alb[use], 0, .92), tri_emi=emi[use], tri_flag=fl[use], tri_alpha=al[use], vb_idx=vbi, atlas=np.array([1, W, H]), sky=skyimg, sun_dir=sund, sun_col=sunc, sun_ang=np.array([sky.get('sun_ang', .012)]),
             lights=np.array(K.lights, float).ravel(), probe_org=lo, probe_step=st, probe_dim=dim, pano_pos=np.array(K.meta['pano'], float).ravel(), pano_res=np.array([128]), opts=np.array(opts.get('bake', [48, 3, 192, 24, 3]), float))
    save_dict(f'{wd}/in.bin', {k: np.asarray(v) for k, v in D.items()}); r = subprocess.run([native('bake'), f'{wd}/in.bin', f'{wd}/out.bin'], capture_output=True, text=True); print(r.stderr.strip().replace('\n', ' | '), r.returncode, f'{time.time() - t0:.1f}s', flush=True); R = load_dict(f'{wd}/out.bin')
    irr, dr, sv = R['lm_irr'][0], R['lm_dir'][0], R['lm_sun'][0]
    if not opts.get('keep', False): os.remove(f'{wd}/in.bin')
    A = np.dstack([enc(irr), np.ones(sv.shape)]); B = np.dstack([dr * .5 + .5, sv])
    for nme, a in (('lm_a', A), ('lm_b', B)):
        cv2.imwrite(f'{od}/{nme}.png', cv2.cvtColor((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), cv2.COLOR_RGBA2BGRA)); TA.import_tex(f'{od}/{nme}.png', f'{rp}/{nme}.png', mode=2, mip=False, hq=True)
    VI = np.zeros((len(V), 3)); VD = np.zeros((len(V), 3)); VS = np.zeros(len(V)); VI[vbi] = R['vb_irr']; VD[vbi] = R['vb_dir']; VS[vbi] = R['vb_sun']
    vp = np.zeros(len(V), int); vp[TR.ravel()] = np.repeat(pid, 3)
    for i in [i for i, p in enumerate(P) if p.get('soft')]:  # plants: light that runs evenly through the whole crown instead of a value for each card
        q = np.where(vp == i)[0]
        if len(q) < 12: continue
        x = V[q] - V[q].mean(0); x = x / (np.abs(x).max(0) + 1e-6); a = np.c_[np.ones(len(q)), x]; y = np.c_[VI[q], VD[q], VS[q]]; f = a @ np.linalg.lstsq(a.T @ a + np.diag([0, .02, .02, .02]) * len(q), a.T @ y, rcond=None)[0]; lo_, hi_ = np.percentile(y, 12, 0), np.percentile(y, 88, 0); y = np.clip(f, lo_, hi_) * .85 + y * .15; VI[q], VD[q], VS[q] = y[:, :3], y[:, 3:6], y[:, 6]
    # ---- chunks
    S = {}; info = []; cen = V[TR].mean(1); cell = opts.get('cell', 18.0); far = np.array([p['far'] for p in P]); det = np.array([p['detail'] for p in P]); cx = np.floor((cen[:, 0] - lo[0]) / cell).astype(int); cz = np.floor((cen[:, 2] - lo[2]) / cell).astype(int); key = (cx + 500) * 1000 + (cz + 500); key[far[pid]] = 0
    cls = {'lm': 0, 'gnd': 1, 'vb': 2, 'prop': 3, 'leaf': 4, 'emis': 5, 'glass': 6}; kc = np.array([cls[k] for k in kinds])[pid]; big = key * 100 + kc * 10 + det[pid]
    propidx = np.array([K.props.index(p['lay']) if p['kind'] == 'prop' else LEAF.index(p['lay']) if p['kind'] == 'leaf' else 0 for p in P]); wet = np.array([p['wet'] for p in P]); soft = np.array([p.get('soft', 0) for p in P]); emv = np.array([p['emis'] for p in P]); dirt = np.array([p['lay'] if p['kind'] == 'glass' else 0 for p in P], float)
    def emit(nme, sel, kind, detail):
        t = TR[sel]; pp = pid[sel]; vp = np.zeros(len(V), int); vp[t.ravel()] = np.repeat(pp, 3); u, inv = np.unique(t, return_inverse=True); tri = inv.reshape(-1, 3)[:, [0, 2, 1]]; q = vp[u]; i = len(info); k = f's{i}_'
        S[k + 'v'] = V[u]; S[k + 'n'] = N[u]; S[k + 't'] = np.c_[T3[u], TW[u]]; S[k + 'uv'] = UV[u]; S[k + 'i'] = tri.astype(np.int32)
        a = BL[u] if kind in ('lm', 'gnd') else 1 - BL[u] if kind == 'leaf' else np.ones(len(u)); S[k + 'c'] = np.c_[np.clip(TINT[u] * .5, 0, 1), a]
        if kind in ('lm', 'gnd'): S[k + 'uv2'] = UV2[u]; S[k + 'c0'] = rgba(np.c_[lay[q], layb[q], np.round(wet[q] * 255), 0 * q])
        elif kind in ('vb', 'prop', 'leaf'): L = lay[q] if kind == 'vb' else propidx[q]; S[k + 'c0'] = rgba(np.c_[L, np.round(wet[q] * 255), np.round(soft[q] * 255), np.round(np.where(kind == 'prop', np.clip(emv[q], 0, 1), 0) * 255)]); S[k + 'c1'] = rgba(np.round(np.c_[enc(VI[u]), VS[u]] * 255)); S[k + 'c2'] = rgba(np.round(np.c_[VD[u] * .5 + .5, np.ones(len(u))] * 255))
        elif kind == 'emis': S[k + 'c'] = np.c_[np.clip(TINT[u], 0, 1), np.clip(emv[q] / 16, 0, 1)]
        elif kind == 'glass': S[k + 'c'] = np.c_[TINT[u] * .5, dirt[q]]
        info.append(dict(name=nme, kind=kind, detail=bool(detail), tris=len(tri)))
    inv_cls = {v: k for k, v in cls.items()}
    for kk in np.unique(big):
        sel = np.where(big == kk)[0]; kd = inv_cls[(kk // 10) % 10]; emit(f'{kd}_{kk // 100}{"_d" if kk % 10 else ""}', sel, kd, kk % 10)
    # ---- decals
    LT = np.where(islm)[0]; tv = V[TR[LT]]; tn = np.cross(tv[:, 1] - tv[:, 0], tv[:, 2] - tv[:, 0]); tn /= np.maximum(1e-12, np.linalg.norm(tn, axis=1))[:, None]; tlo, thi = tv.min(1), tv.max(1); dv, dn, dt, du, du2, dc, dl, di = [], [], [], [], [], [], [], []; nb = 0
    for dz in K.decals:
        n = dz['n']; tt_ = np.array([1., 0, 0]) if abs(n[1]) > .8 else nrm(np.cross(UPV, n)); a = math.radians(dz['rot']); bb = np.cross(n, tt_); tg, bt = tt_ * math.cos(a) + bb * math.sin(a), bb * math.cos(a) - tt_ * math.sin(a); hx, hy, hd = dz['size'][0] / 2, dz['size'][1] / 2, dz['depth']; c = dz['c']; ext = np.abs(tg) * hx + np.abs(bt) * hy + np.abs(n) * hd
        cand = np.where((tlo < c + ext).all(1) & (thi > c - ext).all(1) & (tn @ n > .45))[0]
        for q in cand:
            vi = TR[LT[q]]; loc = V[vi] - c; poly = [(np.array([p @ tg / hx, p @ bt / hy, p @ n / hd]), w) for p, w in zip(loc, np.eye(3))]
            for ax in range(3):
                for sg in (1, -1):
                    new = []
                    for (p, w), (p2, w2) in zip(poly, poly[1:] + poly[:1]):
                        d1, d2 = 1 - sg * p[ax], 1 - sg * p2[ax]
                        if d1 >= 0: new.append((p, w))
                        if (d1 < 0) != (d2 < 0): f = d1 / (d1 - d2); new.append((p + (p2 - p) * f, w + (w2 - w) * f))
                    poly = new
                    if len(poly) < 3: break
                if len(poly) < 3: break
            if len(poly) < 3: continue
            w = np.array([x[1] for x in poly]); l = np.array([x[0] for x in poly]); m = len(w); dv.append(w @ V[vi] + tn[q] * .006); dn.append(w @ N[vi]); dt.append(np.c_[np.tile(tg, (m, 1)), np.ones(m)]); du.append(np.c_[l[:, 0] * .5 + .5, .5 - l[:, 1] * .5]); du2.append(w @ UV2[vi]); dc.append(np.tile(np.r_[np.clip(np.array(dz['tint']) * .5, 0, 1), dz['alpha']], (m, 1))); dl.append(np.tile([DECALS.index(dz['img']), 0, 0, 0], (m, 1))); di += [(nb, nb + j + 1, nb + j) for j in range(1, m - 1)]; nb += m
    if dv:
        k = f's{len(info)}_'; S[k + 'v'] = np.concatenate(dv); S[k + 'n'] = np.concatenate(dn); S[k + 't'] = np.concatenate(dt); S[k + 'uv'] = np.concatenate(du); S[k + 'uv2'] = np.concatenate(du2); S[k + 'c'] = np.concatenate(dc); S[k + 'c0'] = rgba(np.concatenate(dl)); S[k + 'i'] = np.array(di, np.int32); info.append(dict(name='decals', kind='decal', detail=False, tris=len(di)))
    # ---- shadow proxy: everything that casts, positions only
    cs = np.isin(tk, ('lm', 'vb', 'prop')) & sh[pid] & ~far[pid] & ~det[pid]; cells = SP.proxy(V, TR[cs], sund); SP.put(S, cells); nsh = sum(len(c[1]) for c in cells)
    # ---- collision
    cinfo = []
    for sf, L in K.col.items():
        fv = np.concatenate([v[t] for v, t in L]).reshape(-1, 3, 3); ok = np.linalg.norm(np.cross(fv[:, 1] - fv[:, 0], fv[:, 2] - fv[:, 0]), axis=1) > 1e-8; fv = fv[ok][:, [0, 2, 1]]; S['col_' + sf] = fv.reshape(-1, 3); cinfo.append(sf)
    S['probe_sh'] = R['probe_sh']; S['probe_sun'] = R['probe_sun']
    # ---- reflections with roughness mips
    if 'pano' in R: S.update(pano_mips(R['pano']))
    import farlod; farlod.thin(S, info)
    save_dict(f'{od}/map.bin', S)
    # ---- sky
    rs = opts.get('skyres', '4k'); s = np.roll(load_hdr(sky['hdr'], rs), 0, 1); s = np.roll(s, int(round(skyrot * s.shape[1])), 1); s = s * skyk * sky.get('display', 1.0) * np.asarray(sky.get('ambient_tint', (1, 1, 1)), np.float32); hh = s.shape[0]; s = s[:int(hh * .56)]; cv2.imwrite(f'{od}/sky.jpg', cv2.cvtColor((np.sqrt(np.clip(s / LM_MAX, 0, 1)) * 255 + .5).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 93]); TA.import_tex(f'{od}/sky.jpg', f'{rp}/sky.jpg', mode=4, mip=False)
    lp = [dict(p=l[:3], c=l[3:6], r=l[6]) for l in K.lights]
    M = dict(name=K.name, thinned=True, surfaces=info, collision=cinfo, layers=[dict(name=m, tile=MATS[m][1], surf=MATS[m][2], metal=MATS[m][2] == 'metal', **SD.info(m, MATS[m][2], MATS[m][1])) for m in K.layers], props=K.props, sun_dir=sund.tolist(), sun_col=sunc.tolist(), bounds=[lo.tolist(), hi.tolist()], probe=dict(org=lo.tolist(), step=st.tolist(), dim=dim.tolist()), lights=lp, env=env, meta=json.loads(json.dumps(K.meta, default=lambda o: o.tolist() if hasattr(o, 'tolist') else float(o))), sky_v=.56)
    json.dump(M, open(f'{od}/map.json', 'w')); print(f'[{K.name}] surfaces {len(info)} shadow tris {nsh} decal tris {len(di)} bin {os.path.getsize(od + "/map.bin") / 1e6:.1f}MB sun {np.round(sund, 2).tolist()} total {time.time() - t0:.1f}s', flush=True); return M
def pano_mips(p):
    n, h, w, _ = p.shape; out = {}; out['pano0'] = p.astype(np.float32)
    def dirs(w, h):
        u = ((np.arange(w) + .5) / w - .5) * 2 * math.pi; th = (np.arange(h) + .5) / h * math.pi; U, Tt = np.meshgrid(u, th); return np.stack([np.sin(Tt) * np.sin(U), np.cos(Tt), -np.sin(Tt) * np.cos(U)], 2).reshape(-1, 3), np.sin(Tt).ravel()
    sw, shh = 64, 32; src = np.stack([cv2.resize(x, (sw, shh), interpolation=cv2.INTER_AREA) for x in p]).reshape(n, -1, 3); sd, sa = dirs(sw, shh); i = 1; ww, hh = w // 2, h // 2
    while ww >= 1 and hh >= 1:
        r = min(1, .12 + i * .16); pw = max(1.0, 2 / max(1e-4, r ** 4) - 2) * .5; d, _ = dirs(ww, hh); m = np.maximum(0, d @ sd.T) ** min(pw, 600) * sa; m /= m.sum(1, keepdims=True); o = np.einsum('ij,njk->nik', m, src).reshape(n, hh, ww, 3); 
        if i == 1: o = np.stack([cv2.GaussianBlur(cv2.resize(x, (ww, hh), interpolation=cv2.INTER_AREA), (0, 0), 1.2) for x in p]).reshape(n, hh, ww, 3)
        out[f'pano{i}'] = o.astype(np.float32); i += 1; ww //= 2; hh //= 2
        if ww < 1 or hh < 1: break
    return out
