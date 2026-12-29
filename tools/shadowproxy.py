"""Light weight stand-in for static geometry in the real time sun shadow map.
Keeps only surfaces the sun can reach, merges flat areas and splits the result into cells the shadow camera can cull.
usage: shadowproxy.py <map>...   rebuilds the proxy inside existing map.bin files"""
import os, sys, struct, subprocess, tempfile
import numpy as np, meshoptimizer as mo
from paths import native
HERE = os.path.dirname(os.path.abspath(__file__))
def weld(v, tri):
    u, inv = np.unique(np.round(v[tri.ravel()], 3), axis=0, return_inverse=True); t = inv.reshape(-1, 3); a = np.linalg.norm(np.cross(u[t[:, 1]] - u[t[:, 0]], u[t[:, 2]] - u[t[:, 0]]), axis=1) / 2; return u, t[a > 1e-6]
def proxy(v, tri, sun, err=.018, cell=15.0, small=.004):
    """v (n,3), tri (m,3), sun: direction to the sun. returns [(verts, tris), ...]"""
    v, t = weld(np.asarray(v, np.float32), np.asarray(tri, np.int32)); n0 = len(t)
    with tempfile.TemporaryDirectory() as d:
        with open(f'{d}/i', 'wb') as f: f.write(struct.pack('i', len(v)) + v.astype(np.float32).tobytes() + struct.pack('i', len(t)) + t.astype(np.int32).tobytes() + np.asarray(sun, np.float32).tobytes())
        subprocess.run([native('suncull'), f'{d}/i', f'{d}/o'], check=True); keep = np.fromfile(f'{d}/o', np.uint8) > 0
    v, t = weld(v, t[keep]); n1 = len(t); out = np.zeros(t.size, np.uint32); k = mo.simplify(out, t.ravel().astype(np.uint32), v.astype(np.float32), target_index_count=0, target_error=err, options=4)
    t = out[:k].reshape(-1, 3).astype(np.int64); a = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2; t = t[a > small]; c = np.floor(v[t].mean(1)[:, [0, 2]] / cell).astype(int); _, g = np.unique(c, axis=0, return_inverse=True); g = g.ravel(); r = []
    for i in range(g.max() + 1 if len(g) else 0): u, inv = np.unique(t[g == i].ravel(), return_inverse=True); r.append((v[u].astype(np.float32), inv.reshape(-1, 3).astype(np.int32)))
    print(f'  shadow proxy {n0} -> sunlit {n1} -> {len(t)} tris in {len(r)} cells', flush=True); return r
def put(S, cells):
    for k in [k for k in S if k.startswith('shadow_')]: del S[k]
    for i, (v, t) in enumerate(cells): S[f'shadow_{i}_v'] = v; S[f'shadow_{i}_i'] = t[:, [0, 2, 1]]
if __name__ == '__main__':
    import json
    from mapkit import save_dict, load_dict
    for m in sys.argv[1:]:
        p = f'{HERE}/../game/maps/{m}'; S = load_dict(f'{p}/map.bin'); M = json.load(open(f'{p}/map.json'))
        if 'shadow_v' not in S: print(m, 'already converted'); continue
        put(S, proxy(S['shadow_v'], S['shadow_i'][:, [0, 2, 1]], M['sun_dir'])); save_dict(f'{p}/map.bin', S)
