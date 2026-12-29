"""One piece, distance optimised version of every weapon for soldiers, drops and pickups. usage: wpnworld.py <work dir> names...
The first person model keeps its separate moving parts; this one merges them so a carried weapon is a single draw."""
import sys, os, json, glob, numpy as np
from mapkit import save_dict, load_dict
import simplify as SM
def weld(v):
    _, first, inv = np.unique(np.round(v, 4), axis=0, return_index=True, return_inverse=True); return first[inv.ravel()]
def make(w, n):
    M = json.load(open(f'{w}/{n}.json')); D = load_dict(f'{w}/{n}.bin'); g = [q[0] for q in M['groups'] if q[0] not in ('irons', 'rotor', 'tail', 'prop')]; off = 0; V, N, T, UV, I, ID = [], [], [], [], [], []
    for k in g: v = D[k + '_v']; V.append(v); N.append(D[k + '_n']); T.append(D[k + '_t']); UV.append(D[k + '_uv']); ID.append(D[k + '_m']); I.append(D[k + '_i'] + off); off += len(v)
    V, N, T, UV, ID, I = map(np.concatenate, (V, N, T, UV, ID, I)); size = float((V.max(0) - V.min(0)).max()); sc = max(.35, min(1.0, size / .8)); lv = []; cur = I; e0 = .0009 * sc
    A = np.c_[N, UV, ID.astype(np.float32)]
    for e in (e0, e0 * 3.2): W = np.r_[np.full(3, e * 2.2), np.full(2, e * 60), e * 9]; t, r = SM.simplify_attr(cur, V, A, W, e, 0, SM.ABS | SM.PRUNE); lv.append((t, e)); cur = t
    base = len(lv[0][0]); rep = weld(V); flat = rep[I]; flat = flat[(flat[:, 0] != flat[:, 1]) & (flat[:, 1] != flat[:, 2]) & (flat[:, 0] != flat[:, 2])]
    for e, cap in ((.0065, .30), (.014, .14), (.030, .06)):
        t, r = SM.simplify(flat, V, e * sc, 0, SM.ABS | SM.PRUNE); lim = max(24, int(base * cap)) 
        if len(t) > lim: t, r = SM.simplify(flat, V, e * sc * 2.2, lim, SM.ABS | SM.PRUNE)
        if len(t) > lim * 1.6: t, r = SM.sloppy(flat, V, e * sc * 2.2, lim)
        if len(t) < len(lv[-1][0]) * .85: lv.append((t, max(e * sc, r)))
    # vertices used by any level, reordered for the most detailed one
    allt = np.concatenate([SM.cache(t, len(V)) for t, _ in lv]); r = SM.compact(allt, V, N, T, UV, ID); o = {'v': r[1], 'n': r[2], 't': r[3], 'uv': r[4], 'm': r[5]}; p = 0; errs = []
    for i, (t, e) in enumerate(lv): o[f'i{i}'] = r[0][p:p + len(t)]; p += len(t); errs.append(e)
    o['err'] = np.array(errs, np.float32); save_dict(f'{w}/{n}.world.bin', o); print(f'{n:12s} full {len(I):6d} world ' + '  '.join(f'{len(t)}@{e * 1000:.1f}mm' for t, e in lv), 'verts', len(r[1]))
if __name__ == '__main__':
    w = sys.argv[1]
    for n in sys.argv[2:] or sorted(os.path.basename(p)[:-5] for p in glob.glob(f'{w}/*.json') if '.tex' not in p): make(w, n)
