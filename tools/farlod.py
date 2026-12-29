"""Thins the scenery outside the playable area, which is never closer than tens of metres. usage: farlod.py <map>...
Also called by mapbuild for new bakes."""
import json, os, sys, numpy as np
from mapkit import save_dict, load_dict
import simplify as SM
HERE = os.path.dirname(os.path.abspath(__file__))
def attrs(S, k, wn, wl):
    at = [S[k + 'n'] * wn, S[k + 'c'][:, :3] * wl]
    for q in ('c0', 'c1', 'c2'):
        if k + q in S: at.append(np.ascontiguousarray(S[k + q].astype(np.int32)).view(np.uint8).reshape(len(S[k + 'v']), -1) / 255 * wl)
    return np.concatenate(at, 1)
def thin(S, info, err=.20):
    for i, s in enumerate(info):
        if s['kind'] not in ('vb', 'prop') or not s['name'].endswith('_0'): continue
        k = f's{i}_'; t0 = len(S[k + 'i']); A = attrs(S, k, .12, .10); t, e = SM.simplify_attr(S[k + 'i'], S[k + 'v'], A, np.ones(A.shape[1]), err, int(t0 * .22)); t = SM.cache(t, len(S[k + 'v'])); ks = [q for q in S if q.startswith(k) and q != k + 'i']; r = SM.compact(t, *[S[q] for q in ks]); S[k + 'i'] = r[0]
        for q, a in zip(ks, r[1:]): S[q] = a
        s['tris'] = len(t); print(f'  far scenery {s["name"]} {t0} -> {len(t)} tris, error {e:.3f} m', flush=True)
if __name__ == '__main__':
    for m in sys.argv[1:]:
        p = f'{HERE}/../game/maps/{m}'; S = load_dict(f'{p}/map.bin'); M = json.load(open(f'{p}/map.json'))
        if M.get('thinned'): print(m, 'already thinned'); continue
        thin(S, M['surfaces']); M['thinned'] = True; save_dict(f'{p}/map.bin', S); json.dump(M, open(f'{p}/map.json', 'w'))
