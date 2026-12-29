"""Closes the open end of the trouser legs. The cloth has one side only, so without this one looks through the cuff at whatever is behind the soldier.
Used by soldier.py on export. By hand: python3 cuffs.py <folder with name.bin and name.json> names..."""
import sys, json, struct
import numpy as np
CLOTH = 0
def read(p):
    b = open(p, 'rb').read(); o = 4; d = {}
    for _ in range(struct.unpack_from('<I', b, 0)[0]):
        n = struct.unpack_from('<I', b, o)[0]; k = b[o + 4:o + 4 + n].decode(); o += 4 + n; t = b[o]; nd = struct.unpack_from('<I', b, o + 1)[0]; dm = struct.unpack_from(f'<{nd}I', b, o + 5); o += 5 + 4 * nd; c = int(np.prod(dm)); d[k] = np.frombuffer(b, np.int32 if t == ord('i') else np.float32, c, o).reshape(dm).copy(); o += c * 4
    return d
def close(D, inward=.045, up=.006):
    v, tri = D['v'], D['i'].reshape(-1, 3); _, w = np.unique(np.round(v, 5), axis=0, return_inverse=True); w = w.ravel(); T = tri[(D['m'].ravel()[tri] == CLOTH).all(1)]
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); W = np.sort(w[E], 1); u, ix, n = np.unique(W, axis=0, return_index=True, return_counts=True); B = E[ix[n == 1]] # edges with cloth on one side only
    B = B[v[B][:, :, 1].max(1) < .34]; add = {k: [] for k in D if k != 'i'}; idx = []; base = len(v); rings = 0
    for side in (-1, 1):
        e = B[np.sign(v[B][:, :, 0].mean(1)) == side]
        if len(e) < 6: continue
        rings += 1; c = v[np.unique(e)].mean(0); down = np.array([0, -1., 0])
        for a, b in e:
            q = [a, b]; P = v[q]; h = (c - P) * [1, 0, 1]; h /= np.linalg.norm(h, axis=1, keepdims=True) + 1e-9; Q = P + h * inward + [0, up, 0]; k = base + sum(len(x) for x in add['v']); pos = np.r_[P, Q]
            for name in add:
                x = D[name][[a, b, a, b]].copy()
                if name == 'v': x[:] = pos
                elif name == 'n': x[:] = down
                elif name == 't': x[:, :3] = h[0] * 1.0; x[:, 3] = 1
                add[name].append(x)
            f = [k, k + 1, k + 3, k, k + 3, k + 2] # the wall's own winding decides which way is out
            idx += f if np.cross(pos[1] - pos[0], pos[3] - pos[0])[1] > 0 else [k, k + 3, k + 1, k, k + 2, k + 3]
    if not idx: return D, 0, 0
    r = {k: np.concatenate([D[k]] + add[k]).astype(D[k].dtype) for k in add}; r['i'] = np.concatenate([D['i'].reshape(-1, 3), np.array(idx, D['i'].dtype).reshape(-1, 3)]).reshape((-1,) + D['i'].shape[1:]); return {k: r[k] for k in D}, rings, len(idx) // 3
if __name__ == '__main__':
    from mapkit import save_dict
    for n in sys.argv[2:]:
        p = f'{sys.argv[1]}/{n}'; M = json.load(open(p + '.json'))
        if M.get('cuffs'): print(n, 'is closed already'); continue
        D, rings, tris = close(read(p + '.bin')); save_dict(p + '.bin', D); M.update(cuffs=True, tris=len(D['i']), verts=len(D['v'])); json.dump(M, open(p + '.json', 'w')); print(n, rings, 'cuffs closed with', tris, 'triangles')
