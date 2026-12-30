"""Window and door pictures for building fronts: straight-on views of scanned windows (colour, relief, roughness, occlusion),
several per sheet, plus drawn modern ones. Each sheet is one layer of the object textures of a map.
usage: windows.py            writes work/props/<sheet>_lp_*.png, <sheet>.tex.json and tools/windows.json"""
import json, math, os, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import props as P, propbake as B
R = 1024; F, A = 'modular_factory_facade', 'modular_urban_apartments_facade'
# key: (scan, part, crop in metres from the lower left corner of the part (x0, y0, x1, y1) or None, size on the sheet in px, light behind the glass)
SHEETS = {
    'win_fac': dict(tall=(F, 'window_tall_large_02', None, (360, 540), None), arch=(F, 'window_tall_large_04', None, (360, 472), None), door2=(F, 'door_centered_large_01', (.1, 0, 1.7, 2.18), (260, 355), None),
                    large=(F, 'window_centered_large_01', (.12, .115, 2.10, 1.60), (360, 270), None), shutter=(F, 'door_garage_door_01', (2.12, 0, 5.20, 2.60), (400, 338), None), door1=(F, 'door_centered_small_01', (.1, 0, 1.16, 2.18), (190, 394), None)),
    'win_apt': dict(door2=(A, 'door_centered_large_01', (.13, 0, 1.95, 2.60), (350, 500), None), door1=(A, 'door_centered_small_01', (.13, 0, 1.35, 2.60), (235, 500), None), bay=(A, 'window_centered_large_01', (.07, 0, 2.05, 2.10), (400, 424), None),
                    pair=(A, 'window_centered_large_03', (.03, .05, 1.71, 1.66), (250, 240), None), pair_a=(A, 'window_centered_large_03', (.03, .05, 1.71, 1.66), (250, 240), 'curtain'), pair_b=(A, 'window_centered_large_03', (.03, .05, 1.71, 1.66), (250, 240), 'lamp'),
                    single=(A, 'window_centered_small_03', (.03, .05, .81, 1.66), (120, 240), None), single_a=(A, 'window_centered_small_03', (.03, .05, .81, 1.66), (120, 240), 'curtain'), crown=(A, 'crown_standard_standard_01', None, (560, 140), None)),
}
def room(kind, w, h, rng):
    """what one sees through a lit window, linear light, drawn once per window"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); x /= w; y /= h; im = np.ones((h, w, 3), np.float32)
    if kind == 'curtain':  # drawn curtains, lit from behind
        f = .72 + .22 * np.sin(x * 58 + 1.6 * np.sin(x * 9)) + .06 * np.sin(x * 131); im = np.dstack([f, f * .70, f * .40]) * (.55 + .55 * np.exp(-((x - .55) ** 2 * 5 + (y - .30) ** 2 * 7)))[..., None]; gap = np.abs(x - .5) < .015 + .02 * y; im[gap] *= 1.5
    elif kind == 'lamp':  # half open curtains, a wall, a lamp
        wall = (.42 + .40 * np.exp(-((x - .68) ** 2 * 9 + (y - .42) ** 2 * 9)))[..., None] * np.float32([1., .72, .44]); im = wall.copy(); c = (.50 + .16 * np.sin(x * 74)) * (.7 + .3 * y); side = (x < .20 + .05 * y) | (x > .86 - .03 * y); im[side] = (c[..., None] * np.float32([.62, .30, .20]))[side]
        s = (np.abs(x - .68) < .055 + .05 * (y - .40)) & (y > .40) & (y < .52); im[s] = (1.6, 1.35, .95); im[(np.abs(x - .68) < .008) & (y > .52) & (y < .74)] = .10; im[(y > .74)] = np.float32([.16, .10, .07]); im[(x > .28) & (x < .44) & (y > .30) & (y < .52)] = np.float32([.20, .26, .24]); im[(x > .295) & (x < .425) & (y > .32) & (y < .50)] = np.float32([.42, .46, .38])
    elif kind == 'office':  # bright ceiling, desks
        im = (np.float32([.62, .72, .78]) * (.55 + .30 * (1 - y))[..., None]); im[y < .20] = np.float32([.50, .56, .58]); im[(y < .20) & ((x * 3.0 + y * .5) % 1 < .34) & ((y * 14) % 1 < .55)] = (1.7, 1.75, 1.65)
        for k in range(5): a = rng.uniform(0, .9); b = rng.uniform(.10, .24); t = rng.uniform(.58, .74); im[(x > a) & (x < a + b) & (y > t)] = np.float32([.16, .17, .19]) * rng.uniform(.6, 1.6)
        im[y > .86] = np.float32([.12, .13, .14])
    elif kind == 'dark':  # an unlit room: a hint of ceiling and things behind the glass
        im = (np.float32([.055, .065, .075]) * (.6 + .8 * (1 - y))[..., None])
        for k in range(6): a = rng.uniform(0, .95); b = rng.uniform(.04, .22); t = rng.uniform(.35, .85); im[(x > a) & (x < a + b) & (y > t)] *= rng.uniform(.4, 1.7)
    return cv2.GaussianBlur(im, (0, 0), 1.2)
def view(src, part, crop, size, light, rng):
    """straight-on picture of a kit part. Returns colour, normal, (occlusion, roughness, metal), width and height in metres"""
    H = P.surfaces(src, '^' + part + '$'); V = np.concatenate([m['v'] for m in H]); off = np.cumsum([0] + [len(m['v']) for m in H]); T = np.concatenate([m['tri'] + o for m, o in zip(H, off)]); mid = np.concatenate([np.full(len(m['tri']), i) for i, m in enumerate(H)]); N, TT, TW, UV = (np.concatenate([m[k] for m in H]) for k in ('n', 't', 'tw', 'uv'))
    lo, hi = V.min(0), V.max(0); c = crop or (0, 0, hi[0] - lo[0], hi[1] - lo[1]); S = 2; w, h = size[0] * S, size[1] * S; X, Y = np.meshgrid(lo[0] + c[0] + (np.arange(w) + .5) / w * (c[2] - c[0]), lo[1] + c[3] - (np.arange(h) + .5) / h * (c[3] - c[1])); o = np.stack([X, Y, np.full_like(X, hi[2] + .05)], 2).reshape(-1, 3)
    hit = B.cast(V, T, o, np.tile([0, 0, -1.], (len(o), 1)), 5., 1)[0]; k = np.where(hit['tri'] >= 0)[0]; ht = T[hit['tri'][k]]; hb = np.stack([1 - hit['u'][k] - hit['v'][k], hit['u'][k], hit['v'][k]], 1)[:, :, None]; hm = lambda a: (a[ht] * hb).sum(1); p, n, t, uv = hm(V), B.nz(hm(N)), hm(TT), hm(UV); t = B.nz(t - n * (t * n).sum(1, keepdims=True)); b = np.cross(n, t) * TW[ht[:, :1]]
    D, Q, G = np.full((len(o), 3), .03, np.float32), np.tile(np.float32([.6, .8, 0]), (len(o), 1)), np.tile(np.float32([0, 0, 1]), (len(o), 1)); glass = np.zeros(len(o), bool)
    for i, m in enumerate(H):
        s = np.where(mid[hit['tri'][k]] == i)[0]; im = m['im']
        if not len(s): continue
        D[k[s]] = B.pick(B.tex(im['diff']), uv[s]); Q[k[s]] = B.pick(B.tex(im['arm']), uv[s]); a = B.pick(B.tex(im['nor']), uv[s]) * 2 - 1; G[k[s]] = B.nz(t[s] * a[:, :1] + b[s] * a[:, 1:2] + n[s] * np.maximum(.05, a[:, 2:3]))
        if 'glass' in m['mat'].lower(): glass[k[s]] = True
    ao = B.cast(V, T, ap=p + n * 8e-4, an=B.nz(n + [0, 0, .4]), dist=.16, rays=32)[1]; Q[k, 0] *= .15 + .85 * ao
    q = np.where(glass)[0]
    if len(q):
        import texarray as TA
        dirt = D[q].mean(1, keepdims=True); pic = room(light or 'dark', w, h, rng).reshape(-1, 3)[q]; Q[q, 2] = 0; G[q] = B.nz(G[q] * [.35, .35, 1])
        if light: D[q] = TA.srgb(np.clip(pic * (.55 + dirt), 0, 1)); Q[q, 0] = 1; Q[q, 1] = .10
        else: D[q] = np.clip(D[q] * .30 + TA.srgb(pic) * .55, 0, 1); Q[q, 1] = np.clip(.10 + dirt[:, 0] * .55, .12, .30)
    f = lambda a: cv2.resize(a.reshape(h, w, 3), size, interpolation=cv2.INTER_AREA); return f(D), f(G), f(Q), c[2] - c[0], c[3] - c[1]
def modern(size, wm, hm_, kind, frame, blind, rng, mull=1, trans=.72, shop=False):
    """aluminium window with a room, blinds or curtains behind it"""
    import texarray as TA
    w, h = size; y, x = np.mgrid[0:h, 0:w].astype(np.float32); X, Y = (x + .5) / w * wm, (y + .5) / h * hm_; pic = room(kind, w, h, rng); lit = kind != 'dark'
    if blind:
        k = Y < blind * hm_; s = (Y * 22) % 1; slat = np.float32([.50, .47, .41]) * (.35 + .65 * s)[..., None] * (1.25 if lit else .55); pic[k] = slat[k] * (np.float32([1.2, 1.02, .8]) if lit else 1); e = np.abs(Y - blind * hm_) < .015; pic[e] = .12
    d = TA.srgb(np.clip(pic, 0, 1)); H = np.zeros((h, w), np.float32); fw = .055; bars = [(-1, fw), (wm - fw, wm + 1)] + [(wm * (i + 1) / (mull + 1) - .03, wm * (i + 1) / (mull + 1) + .03) for i in range(mull)]; rows = [(-1, fw), (hm_ - fw, hm_ + 1)] + ([(hm_ * (1 - trans) - .028, hm_ * (1 - trans) + .028)] if trans else [])
    m = np.zeros((h, w), bool)
    for a, b in bars: m |= (X > a) & (X < b)
    for a, b in rows: m |= (Y > a) & (Y < b)
    H[m] = 1; grime = cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), 5); grime = (grime - grime.min()) / np.ptp(grime); d[m] = (np.float32(frame) * (.82 + .30 * grime[..., None]))[m]; drip = cv2.GaussianBlur(rng.random((1, w)).astype(np.float32), (0, 0), 2.0); drip = (drip - drip.mean()) / drip.std(); d[~m] = np.clip(d * (1 - .05 * np.clip(drip, -1, 2) * (Y / hm_))[..., None], 0, 1)[~m]
    Hs = cv2.GaussianBlur(H, (0, 0), 1.3); gx, gy = np.gradient(Hs, axis=1) * 2.4, np.gradient(Hs, axis=0) * 2.4; n = B.nz(np.dstack([-gx, gy, np.ones_like(gx)])); ao = 1 - .55 * np.clip(cv2.GaussianBlur(H, (0, 0), 7) * 1.6, 0, 1) * (1 - H); ro = np.where(m, .42 + .2 * grime, .10 + .10 * grime * (0 if lit else 1)); me = np.where(m, .25, 0); return d.astype(np.float32), n.astype(np.float32), np.dstack([ao, ro, me]).astype(np.float32), wm, hm_
def shop(size, wm, hm_, kind, rng):
    """shop window: shelves of goods under strip lights, seen through big panes"""
    import texarray as TA
    d, n, q, *_ = modern(size, wm, hm_, 'office', (.13, .14, .15), 0, rng, 2, .80); w, h = size; y, x = np.mgrid[0:h, 0:w].astype(np.float32); X, Y = (x + .5) / w * wm, (y + .5) / h * hm_; g = q[:, :, 1] < .3; pic = np.tile(np.float32([.40, .36, .30]) if kind == 0 else np.float32([.30, .36, .40]), (h, w, 1)) * (.65 + .5 * (1 - Y / hm_))[..., None]; pic[(Y > .30) & (Y < .36)] = 1.7
    for r0 in np.arange(.75, hm_ - .3, .42):
        X0 = 0.
        while X0 < wm: b = rng.uniform(.06, .22); t = rng.uniform(.14, .33); c = np.float32(rng.random(3)) ** 1.4 * (.75 if kind == 0 else .55) + .05; c = c * .5 + c.mean() * .5; pic[(X > X0) & (X < X0 + b - .012) & (Y > r0 + .36 - t) & (Y < r0 + .36)] = c; X0 += b
        pic[(Y > r0 + .36) & (Y < r0 + .39)] = np.float32([.55, .52, .46])
    pic[Y > hm_ - .16] = np.float32([.10, .09, .08]); pic = cv2.GaussianBlur(pic, (0, 0), 1.1); d[g] = TA.srgb(np.clip(pic, 0, 1))[g]; return d, n, q, wm, hm_
def sheet(name, items, atlas):
    D, N, Q = np.full((R, R, 3), .10, np.float32), np.tile(np.float32([0, 0, 1]), (R, R, 1)), np.tile(np.float32([1, .7, 0]), (R, R, 1)); x = y = rh = 0; at = {}; PAD = 6
    for key, (d, n, q, wm, hm_) in items:
        h, w = d.shape[:2]
        if x + w + 2 * PAD > R: x, y, rh = 0, y + rh, 0
        assert y + h + 2 * PAD <= R, (name, key, 'does not fit')
        for im, a in ((D, d), (N, n), (Q, q)): im[y:y + h + 2 * PAD, x:x + w + 2 * PAD] = cv2.copyMakeBorder(a, PAD, PAD, PAD, PAD, cv2.BORDER_REPLICATE)
        at[key] = [round(v, 5) for v in ((x + PAD) / R, (y + PAD) / R, (x + PAD + w) / R, (y + PAD + h) / R)] + [round(float(wm), 3), round(float(hm_), 3)]; x += w + 2 * PAD; rh = max(rh, h + 2 * PAD)
    out = {}
    for key, a in (('diff', D), ('nor', B.nz(N) * .5 + .5), ('arm', Q)): f = f'{P.OUT}/{name}_lp_{key}.png'; cv2.imwrite(f, (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[:, :, ::-1]); out[key] = f
    json.dump(out, open(f'{P.OUT}/{name}.tex.json', 'w')); atlas[name] = at; print(name, len(at), 'pictures, used to row', y + rh, flush=True)
def main():
    atlas = {}; rng = np.random.default_rng(5)
    for name, its in SHEETS.items(): sheet(name, [(k, view(*v, rng)) for k, v in its.items()], atlas)
    al, dk = (.40, .41, .42), (.10, .105, .11); S = (240, 300); W, H = 1.70, 2.12; M = lambda kind, fr, bl, mu=1, tr=.72: modern(S, W, H, kind, fr, bl, rng, mu, tr)
    sheet('win_mod', [('dark', M('dark', dk, 0)), ('blind', M('dark', dk, .62)), ('blind2', M('dark', dk, .95)), ('half', M('dark', dk, .30)), ('office', M('office', dk, 0)), ('office2', M('office', dk, .35)), ('curtain', M('curtain', dk, 0)), ('lamp', M('lamp', dk, 0)),
                      ('shop0', shop((500, 330), 3.40, 2.24, 0, rng)), ('shop1', shop((500, 330), 3.40, 2.24, 1, rng))], atlas)
    json.dump(atlas, open(f'{HERE}/windows.json', 'w'), indent=0)
if __name__ == '__main__': main()
