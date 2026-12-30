"""Retarget the CC0 animation set onto the soldier skeleton. All target rest rotations are identity, so poses are plain model space offsets."""
import json, struct, sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mapkit import save_dict, WORK, source
SRC = source('mesh2motion-app/static/assets/human', 'Clone https://github.com/scottpetrovic/mesh2motion-app into .cache/src (CC0 animations)') + '/'
LIST = {  # file: (name, loop)
 'rifle-idle': ('idle', 1), 'rifle-walk': ('walk', 1), 'rifle-run': ('run', 1), 'sprint': ('sprint', 1), 'jog': ('jog', 1), 'walk-backwards': ('walk_b', 1), 'strafe-left': ('strafe_l', 1), 'strafe-right': ('strafe_r', 1), 'crouch-idle': ('crouch_idle', 1), 'crouch-walk': ('crouch_walk', 1), 'crawl': ('crawl', 1), 'pistol-prone': ('prone', 1), 'slide-start': ('slide_start', 0), 'slide': ('slide', 1), 'slide-exit': ('slide_exit', 0),
 'jump-start': ('jump_start', 0), 'jump-air': ('jump_air', 1), 'jump-land': ('jump_land', 0), 'death-a': ('death_a', 0), 'death-b': ('death_b', 0), 'death-c': ('death_c', 0), 'death-d': ('death_d', 0), 'hit-chest': ('hit_chest', 0), 'hit-head': ('hit_head', 0), 'rifle-reload': ('reload', 0), 'grenade-throw': ('throw', 0), 'dagger-stab': ('stab', 0), 'climbup-1m-rm': ('mantle', 0), 'ledge-climb-up': ('climb', 0), 'climb-ladder': ('ladder', 1), 'freefall': ('freefall', 1), 'glide': ('glide', 1),
 'idle-foldarms': ('fold_arms', 1), 'salute': ('salute', 0), 'victory': ('victory', 1), 'victory-fist-pump': ('fist_pump', 0), 'idle-a': ('stand', 1), 'idle-subtle': ('stand2', 1), 'kneel': ('kneel', 0), 'fixing-kneeling': ('plant', 1), 'turn-left-90': ('turn_l', 0), 'turn-right-90': ('turn_r', 0), 'greeting': ('wave', 0), 'clapping': ('clap', 1), 'dance-charleston': ('dance1', 1), 'dance-body-roll': ('dance2', 1), 'pushup': ('pushup', 1), 'pistol-idle-aim': ('pistol', 1), 'swim-fwd': ('swim', 1)}
def glb(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); return j, b[20 + n + 8:]
def acc(j, bn, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); k = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; t = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5122: '<i2', 5120: 'i1'}[a['componentType']]; r = np.frombuffer(bn, t, a['count'] * k, o).reshape(-1, k).astype(float)
    if a.get('normalized'): r = r / {5123: 65535, 5121: 255, 5122: 32767, 5120: 127}[a['componentType']]
    return r
def qm(a, b):  # xyzw
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0); return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)
def qi(a): return a * np.array([-1, -1, -1, 1.])
def qr(q, v): q = np.asarray(q); v = np.asarray(v, float); p = np.concatenate([v, np.zeros(v.shape[:-1] + (1,))], -1); return qm(qm(q, p), qi(q))[..., :3]
def nz(v): return v / np.maximum(1e-12, np.linalg.norm(v, axis=-1, keepdims=True))
def between(a, b):
    a, b = nz(np.asarray(a, float)), nz(np.asarray(b, float)); c = np.cross(a, b); w = 1 + a @ b
    if w < 1e-6: x = np.cross(a, (1, 0, 0) if abs(a[0]) < .9 else (0, 1, 0)); return np.r_[nz(x), 0]
    return nz(np.r_[c, w])
def mq(m): # matrix to quat
    t = np.trace(m)
    if t > 0: s = math.sqrt(t + 1) * 2; return np.array([(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4])
    i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(max(1e-12, 1 + m[i, i] - m[j, j] - m[k, k])) * 2; q = np.zeros(4); q[i] = s / 4; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s; q[3] = (m[k, j] - m[j, k]) / s; return q
def basis(x, y): x = nz(x); z = nz(np.cross(x, y)); return np.stack([x, np.cross(z, x), z], 1)
BACK = {'salute': (3, 25, 14, 46)} # straight from the first frame to the second in so many frames, and back the same way after the last one: the original swings the arm out wide and ends with it stretched out
def turn_back(D, a):
    """D: tracks, a: entry of the animation; both are changed"""
    p, q, n, k = BACK[a['name']]; s = np.linspace(0, 1, n + 1)[1:-1, None]; s = s * s * (3 - 2 * s)
    for t in [t for t in D if t.startswith(a['name'] + '/')]:
        x = D[t]; y = x[q] * (-1 if x.shape[1] == 4 and x[p] @ x[q] < 0 else 1); m = x[p] * (1 - s) + y * s; x = np.concatenate([x[:p + 1], nz(m) if x.shape[1] == 4 else m, x[q:k + 1]]).astype(np.float32); D[t] = np.concatenate([x, x[-2::-1]])
    a.update(frames=len(D[t]), dur=(len(D[t]) - 1) / 30)
def main():
    T = json.load(open(f'{WORK}/chr/vanguard.json'))['bones']; order = [b['name'] for b in T]; par = {b['name']: b['parent'] for b in T}; TH = {b['name']: np.array(b['head']) for b in T}; TT = {b['name']: np.array(b['tail']) for b in T}; F = np.array([-1., 1., -1.])
    out, info = {}, []; j0, b0 = glb(SRC + 'model.glb'); nd = j0['nodes']; names = {x['name']: i for i, x in enumerate(nd)}; p0 = {c: i for i, x in enumerate(nd) for c in x.get('children', [])}
    def rest(j):
        nd = j['nodes']; pr = {c: i for i, x in enumerate(nd) for c in x.get('children', [])}; R, P = {}, {}
        def g(i):
            if i in R: return
            x = nd[i]; t, q, s = np.array(x.get('translation', [0, 0, 0]), float), np.array(x.get('rotation', [0, 0, 0, 1]), float), 1
            if i in pr: g(pr[i]); R[i] = qm(R[pr[i]], q); P[i] = P[pr[i]] + qr(R[pr[i]], t * SC.get(pr[i], 1.0)); SC[i] = SC.get(pr[i], 1.0) * np.mean(x.get('scale', [1, 1, 1]))
            else: R[i], P[i] = q, t; SC[i] = np.mean(x.get('scale', [1, 1, 1]))
        SC = {}; [g(i) for i in range(len(nd))]; return {x['name']: R[i] for i, x in enumerate(nd)}, {x['name']: P[i] for i, x in enumerate(nd)}, SC
    SR, SP, _ = rest(j0); hip = TH['pelvis'][1] / (SP['pelvis'][1] - 0); child = {'pelvis': 'spine_01', 'spine_01': 'spine_02', 'spine_02': 'spine_03', 'spine_03': 'neck_01', 'neck_01': 'head'}
    # alignment of our rest pose to the source rest pose, model space
    A = {}
    def sv(a, b): return (SP[b] - SP[a]) * F
    for n in order:
        if n in SP:
            sd = n[-2:]
            if n.startswith('hand'): A[n] = mq(basis(sv(n, 'middle_01' + sd), sv('pinky_01' + sd, 'index_01' + sd)) @ basis(TH['middle_01' + sd] - TH[n], TH['index_01' + sd] - TH['pinky_01' + sd]).T)
            elif n.startswith(('upperarm', 'lowerarm', 'thigh', 'calf', 'clavicle')): c = {'upperarm': 'lowerarm', 'lowerarm': 'hand', 'thigh': 'calf', 'calf': 'foot', 'clavicle': 'upperarm'}[n[:-2]] + sd; A[n] = between(TH[c] - TH[n], sv(n, c))
            elif n.startswith('foot'): A[n] = between(TH['ball' + sd] - TH[n], sv(n, 'ball' + sd))
            elif n[:-5] in ('index', 'middle', 'ring', 'pinky', 'thumb') and n[-5:-2] in ('_01', '_02', '_03'):
                k = int(n[-3]); c = n[:-3] + str(k + 1) + sd; tv = (TH[c] if c in TH else TT[n]) - TH[n]; s2 = (n[:-5] + '_04_leaf' + sd) if k == 3 else c; base = A['hand' + sd]; A[n] = qm(between(qr(base, tv), sv(n, s2)), base)
            else: A[n] = np.array([0, 0, 0, 1.])
        else: A[n] = np.array([0, 0, 0, 1.]); print('no source bone', n)
    for f, (nm, loop) in LIST.items():
        j, bn = glb(f'{WORK}/m2m_anims/{f}.glb'); an = j['animations'][0]; R0, P0, SC = rest(j); nd = j['nodes']; pr = {c: i for i, x in enumerate(nd) for c in x.get('children', [])}; idx = {x['name']: i for i, x in enumerate(nd)}; ch = {}
        for c in an['channels']: s = an['samplers'][c['sampler']]; ch[(c['target']['node'], c['target']['path'])] = (acc(j, bn, s['input'])[:, 0], acc(j, bn, s['output']), s.get('interpolation', 'LINEAR'))
        dur = max(v[0][-1] for v in ch.values()); n = max(2, int(round(dur * 30)) + 1); t = np.linspace(0, dur, n)
        def samp(i, path, d):
            if (i, path) not in ch: return np.tile(np.array(d, float), (n, 1))
            k, v, ip = ch[(i, path)]
            if ip == 'CUBICSPLINE': v = v.reshape(len(k), 3, -1)[:, 1]
            if path == 'rotation':
                v = v.copy()
                for q in range(1, len(v)):
                    if v[q] @ v[q - 1] < 0: v[q] = -v[q]
            o = np.stack([np.interp(t, k, v[:, c]) for c in range(v.shape[1])], 1); return nz(o) if path == 'rotation' else o
        GR, GP = {}, {}
        def g(i):
            if i in GR: return
            x = nd[i]; q, tr = samp(i, 'rotation', x.get('rotation', [0, 0, 0, 1])), samp(i, 'translation', x.get('translation', [0, 0, 0]))
            if i in pr: p = pr[i]; g(p); GR[i] = qm(GR[p], q); GP[i] = GP[p] + qr(GR[p], tr * SC.get(p, 1.0))
            else: GR[i], GP[i] = q, tr
        G = {}
        for b in order:
            if b not in idx: G[b] = None; continue
            g(idx[b]); O = qm(GR[idx[b]], np.tile(qi(R0[b]), (n, 1))); O = O * np.array([-1, 1, -1, 1.]); G[b] = nz(qm(O, np.tile(A[b], (n, 1))))
        for b in order:
            pg = G[par[b]] if par[b] else None; lo = G[b] if pg is None else qm(qi(pg), G[b]); 
            for q in range(1, n):
                if lo[q] @ lo[q - 1] < 0: lo[q] = -lo[q]
            out[f'{nm}/{b}'] = lo.astype(np.float32)
        pos = (GP[idx['pelvis']] - P0['pelvis']) * F * hip + TH['pelvis']; out[f'{nm}/pos'] = pos.astype(np.float32); info.append(dict(name=nm, loop=loop, frames=n, dur=float(dur), z=[float(pos[0, 2]), float(pos[-1, 2])], y=[float(pos[:, 1].min()), float(pos[:, 1].max())]))
    [turn_back(out, a) for a in info if a['name'] in BACK]; save_dict(f'{WORK}/chr/anims.bin', out); json.dump(dict(anims=info, bones=order), open(f'{WORK}/chr/anims.json', 'w')); print(len(info), 'animations;', ' '.join(f"{i['name']}:{i['dur']:.1f}" for i in info))
if __name__ == '__main__': main()
