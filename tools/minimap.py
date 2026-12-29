"""Top down radar plates cut from collision geometry. usage: minimap.py <map>"""
import sys, json, numpy as np, cv2
from mapkit import load_dict, GAME
import texarray as T
def run(n, res=1024, hs=(1.0, 1.9)):
    d = f'{GAME}/maps/{n}'; D = load_dict(f'{d}/map.bin'); M = json.load(open(f'{d}/map.json')); lo, hi = np.array(M['bounds'][0]), np.array(M['bounds'][1]); span = max(hi[0] - lo[0], hi[2] - lo[2]); c = (lo + hi) / 2; ss = 2; R = res * ss; to = lambda p: ((p[..., [0, 2]] - c[[0, 2]]) / span + .5) * R
    im = np.zeros((R, R, 4), np.uint8); fl = np.zeros((R, R), np.uint8); roof = np.zeros((R, R), np.uint8); wall = np.zeros((R, R), np.uint8)
    for k in M['collision']:
        if k in ('none', 'glass'): continue
        v = D['col_' + k].reshape(-1, 3, 3); nn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); ln = np.linalg.norm(nn, axis=1); up = np.abs(nn[:, 1]) / np.maximum(ln, 1e-9)
        for t in v[(up > .75) & (v[:, :, 1].max(1) < .5)]: cv2.fillConvexPoly(fl, to(t).astype(np.int32), 1)
        for t in v[(up > .5) & (v[:, :, 1].min(1) > 2.2) & (v[:, :, 1].min(1) < 9.5)]: cv2.fillConvexPoly(roof, to(t).astype(np.int32), 1)
        for h in hs:
            s = v[:, :, 1] - h; cr = (s.min(1) < 0) & (s.max(1) > 0)
            for t, q in zip(v[cr], s[cr]):
                p = [t[i] + (t[(i + 1) % 3] - t[i]) * (q[i] / (q[i] - q[(i + 1) % 3])) for i in range(3) if (q[i] < 0) != (q[(i + 1) % 3] < 0)]
                if len(p) == 2: a, b = to(np.array(p)).astype(np.int32); cv2.line(wall, tuple(int(x) for x in a), tuple(int(x) for x in b), 255 if h > 1.5 else 150, int(3.2 * ss) if h > 1.5 else int(2 * ss), cv2.LINE_AA)
    base = np.where(fl > 0, 1, .25)[..., None]; col = np.array([44, 48, 54]) * base + np.array([34, 36, 34]) * (roof > 0)[..., None]; w = (wall / 255.)[..., None]; col = col * (1 - w) + np.array([176, 182, 186]) * w; a = np.where(fl > 0, 215, 0) + (wall > 0) * 40; m = cv2.GaussianBlur((fl > 0).astype(np.float32), (0, 0), 5 * ss); o = np.dstack([col, np.clip(np.maximum(a * np.clip(m * 1.6 - .4, 0, 1), wall), 0, 255)]).astype(np.uint8); o = cv2.resize(o, (res, res), interpolation=cv2.INTER_AREA); cv2.imwrite(f'{d}/mini.png', o); T.import_tex(f'{d}/mini.png', f'maps/{n}/mini.png', mode=0, mip=True)
for n in sys.argv[1:]: run(n)
