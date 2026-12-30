"""Finds the places where a soldier could be looked through once they move: an arm lifts and the eye passes behind a vest that has no inner side.
The few faces that stand in the way of those looks get a dark back. Runs after avatar.py on its result; the poses come from game/tools/poses.gd.
usage: lining.py <poses.json> <operator>..."""
import sys, os, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mapkit import load_dict, save_dict, WORK
from propbake import cast
def views(n=30):
    i = np.arange(n) + .5; y = 1 - 1.5 * i / n; a = i * 2.399963; r = np.sqrt(1 - y * y); return np.stack([r * np.cos(a), y, r * np.sin(a)], 1)
def base(op):
    """the mesh as avatar.py left it"""
    D = load_dict(f'{WORK}/chr/{op}.bin'); n = json.load(open(f'{WORK}/chr/{op}.json')).get('outer', [len(D['v']), len(D['i'])]); return {k: a[:n[1]] if k == 'i' else a[:n[0]] for k, a in D.items()}
def holes(op, poses, step=.010):
    D = base(op); v, t = D['v'].reshape(-1, 3), D['i'].reshape(-1, 3); j, w = D['j'].reshape(-1, 4), D['w'].reshape(-1, 4); T = v[t]; f = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); turn = np.sign((f * D['n'].reshape(-1, 3)[t].sum(1)).sum(1).sum()); ray, face, rows, count = [], [], [], 0
    for name, m in poses['poses']:
        M = np.array(m, 'f4').reshape(-1, 4, 3); P = np.zeros_like(v)
        for k in range(4): P += w[:, k:k + 1] * (np.einsum('nj,njk->nk', v, M[j[:, k], :3]) + M[j[:, k], 3])
        q = P[t]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * turn; O, R = [], []
        for d in views():
            x = np.cross(d, [0, 1, 0]); x /= np.linalg.norm(x); y = np.cross(x, d); a, b = P @ x, P @ y; g = np.stack(np.meshgrid(np.arange(a.min(), a.max(), step), np.arange(b.min(), b.max(), step)), -1).reshape(-1, 2); O.append(g[:, :1] * x + g[:, 1:] * y + d * ((P @ d).max() + .05)); R.append(np.broadcast_to(-d, (len(g), 3)))
        O, R = np.concatenate(O).astype('f4'), np.concatenate(R).astype('f4'); a = cast(P, t, O, R, 9.0, 0)[0]; h = a['tri'] >= 0; O, R, a = O[h], R[h], a[h]; s = (fn[a['tri']] * R).sum(1) > 0; O, R, a = O[s], R[s], a[s] # an inner side comes first
        f = cast(P, t, O, R, 9.0, 2)[0]; end = np.where(f['tri'] >= 0, f['t'], 9); gap = end - a['t']; s = gap > .07; O, R, end, gap = O[s], R[s], end[s], gap[s] # and nothing is drawn behind it for a while
        rows.append((len(O), name)); at = np.zeros(len(O)); live = np.arange(len(O)) # every inner side the eye passes
        for _ in range(6):
            b = cast(P, t, O[live] + R[live] * at[live, None].astype('f4'), R[live], 9.0, 1)[0]; h = (b['tri'] >= 0) & (at[live] + b['t'] < end[live] - 1e-3); live = live[h]
            if not len(live): break
            ray.append(live + count); face.append(b['tri'][h]); at[live] += b['t'][h] + 1e-4
        count += len(O)
    return D, np.concatenate(ray), np.concatenate(face), count, rows
def cover(ray, face, n, share=.97, least=4):
    """the fewest faces that together stand in the way of nearly all those looks"""
    o = np.argsort(face); f, r = face[o], ray[o]; u, a = np.unique(f, return_index=True); R = dict(zip(u, np.split(r, a[1:]))); c = {k: len(x) for k, x in R.items()}; open_ = np.ones(n, bool); got = []
    while c and open_.sum() > (1 - share) * n:
        k = max(c, key=c.get); m = int(open_[R[k]].sum())
        if m < max(least, .999 * sorted(c.values())[-2] if len(c) > 1 else 0): c[k] = m; c = c if m >= least else {q: x for q, x in c.items() if q != k}; continue
        got.append(k); open_[R[k]] = False; del c[k]
    return np.array(got, int), 1 - open_.mean()
def line(op, D, faces):
    """the chosen faces once more, turned round, all in the darkest colour of the picture"""
    c = f'{WORK}/chr/{op}'; q = cv2.blur((cv2.imread(c + '_c.png').mean(2) + 3) * (cv2.imread(c + '.png', -1)[..., 1] + 9.), (9, 9)); n = len(q); y, x = np.unravel_index(q[8:-8, 8:-8].argmin(), (n - 16, n - 16))
    u, i = np.unique(D['i'][faces], return_inverse=True); E = {k: a[u] for k, a in D.items() if k != 'i'}; E['n'] = -E['n']; E['uv'] = np.tile(np.float32([(x + 8.5) / n, (y + 8.5) / n]), (len(u), 1)); E['i'] = i.ravel().reshape(-1, 3)[:, ::-1] + len(D['v'])
    save_dict(c + '.bin', {k: np.concatenate([a, E[k].astype(a.dtype)]) for k, a in D.items()}); J = json.load(open(c + '.json')); J.update(outer=[len(D['v']), len(D['i'])], tris=len(D['i']) + len(faces), verts=len(D['v']) + len(u)); json.dump(J, open(c + '.json', 'w'))
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    J = json.load(open(sys.argv[1])); ops = sys.argv[2:] or list(J)
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(holes, ops, [J[o] for o in ops]))
    for o, (D, ray, face, n, rows) in zip(ops, R):
        names = [b for b in J[o]['bones']]; g, c = cover(ray, face, n); t = D['i'][g]; where = {}
        for b in D['j'][t[:, 0], 0]: where[names[b]] = where.get(names[b], 0) + 1
        print(o, 'looks through', n, 'lining', len(g), 'faces cover', round(c, 3), sorted(where.items(), key=lambda x: -x[1])[:7]); print('   ', '  '.join(f'{b} {a}' for a, b in sorted(rows, reverse=True)[:9]), '| ready', [a for a, b in rows if b.startswith(('raven_1', 'raven_0', 'sprint'))])
        line(o, D, g)
