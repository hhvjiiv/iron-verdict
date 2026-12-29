"""Foot speed and average joint positions per animation, used for playback rate and hitboxes."""
import json, numpy as np
from mapkit import load_dict, WORK, GAME
from anims import qm, qr

D = load_dict(f'{WORK}/chr/anims.bin'); M = json.load(open(f'{WORK}/chr/anims.json')); B = json.load(open(f'{WORK}/chr/vanguard.json'))['bones']; H = {b['name']: np.array(b['head']) for b in B}; P = {b['name']: b['parent'] for b in B}; O = [b['name'] for b in B]
keep = ['head', 'neck_01', 'spine_03', 'spine_01', 'pelvis', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r', 'ball_l', 'ball_r']; out = {}
for a in M['anims']:
    n = a['frames']; G, X = {}, {}
    for b in O:
        r = D[f"{a['name']}/{b}"].astype(float); p = P[b]
        if not p: G[b] = r; X[b] = D[f"{a['name']}/pos"].astype(float)
        else: G[b] = qm(G[p], r); X[b] = X[p] + qr(G[p], np.tile(H[b] - H[p], (n, 1)))
    dt = a['dur'] / max(1, n - 1); sp = []
    for f in ('ball_l', 'ball_r'):
        v = np.diff(X[f], axis=0) / dt; y = (X[f][1:, 1] + X[f][:-1, 1]) / 2; g = y < y.min() + .035; sp.append(np.abs(np.median(v[g][:, [0, 2]], axis=0)) if g.sum() > 2 else np.zeros(2))
    s = np.mean(sp, 0); out[a['name']] = dict(dur=round(a['dur'], 3), loop=a['loop'], speed=round(float(np.hypot(*s)), 2), j={k: [round(float(x), 3) for x in X[k].mean(0)] for k in keep}, miny=round(float(min(X[k][:, 1].min() for k in ('ball_l', 'ball_r', 'foot_l', 'foot_r'))), 3))
json.dump(out, open(GAME + '/actors/anim_meta.json', 'w')); print({k: (v['speed'], v['j']['head'][1], v['j']['pelvis'][1], v['miny']) for k, v in out.items() if k in ('idle', 'walk', 'run', 'sprint', 'jog', 'walk_b', 'strafe_l', 'strafe_r', 'crouch_idle', 'crouch_walk', 'crawl', 'prone', 'slide', 'jump_air')}); print({k: np.round(v, 3).tolist() for k, v in H.items() if k in ('head', 'neck_01', 'upperarm_l', 'lowerarm_l', 'hand_l', 'spine_03', 'pelvis', 'calf_l', 'foot_l', 'middle_01_l', 'index_01_l', 'pinky_01_l', 'thumb_01_l')})
