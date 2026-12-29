"""Tileable micro detail for weapons and gear: R,G normal, B roughness delta, A albedo variation (512, array)."""
import numpy as np, cv2, sys, os
from texarray import import_array, grid, import_tex
from decals import nz, ss
from paths import GAME
R = 512
def norm(h, k): dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return n[..., 0] * .5 + .5, n[..., 1] * .5 + .5
def L(h, k, r, a): x, y = norm(h, k); return np.dstack([x, y, np.clip(r, 0, 1), np.clip(a, 0, 1)]).astype(np.float32)
Y, X = np.mgrid[0:R, 0:R].astype(np.float32) / R; rg = np.random.default_rng(5)
def scratches(n, seed, l=(20, 170), w=1):
    r = np.random.default_rng(seed); im = np.zeros((R * 3, R * 3), np.float32)
    for _ in range(n):
        x, y = r.uniform(R, 2 * R, 2); a = r.normal(.3, .55) if r.random() < .7 else r.uniform(0, 3.14); q = r.uniform(*l); v = float(r.uniform(.25, 1))
        for ox in (-R, 0, R):
            for oy in (-R, 0, R): cv2.line(im, (int(x + ox), int(y + oy)), (int(x + ox + np.cos(a) * q), int(y + oy + np.sin(a) * q)), v, w, cv2.LINE_AA)
    return np.clip(im[R:2 * R, R:2 * R], 0, 1)
def layers():
    g = nz(.6, 1); g2 = nz(1.4, 2); gr = L(g, 1.6, .5 + (g2 - .5) * .7, .5 + (g2 - .5) * .5)
    br = nz(.9, 3, ax=.05, ay=1.0); m = nz(1.6, 4); brushed = L(br, .9, .5 + (m - .5) * .8, .5 + (br - .5) * .35)
    sc = np.maximum(scratches(150, 7), scratches(26, 8, (60, 260), 2) * .8); sm = nz(1.8, 6); scr = L(-sc * .5 + nz(.7, 9) * .2, 1.5, np.clip(.5 - sc * .35 + (sm - .5) * .8, 0, 1), np.clip(.35 + sc * .65, 0, 1))
    wob = nz(2.2, 11); u = Y * 9 + (wob - .5) * 1.7 + .25 * np.sin(X * 6.283 * 1); rings = (np.abs((u % 1) - .5) * 2) ** 1.6; pores = nz(.5, 12, ax=.06); wood = L(rings * .15 + pores * .5, 1.2, .5 + (pores - .5) * .6, np.clip(.25 + .5 * rings + (pores - .5) * .5, 0, 1))
    pts = rg.uniform(0, R, (2300, 2)); st = np.full((R, R), 99., np.float32)
    im = np.zeros((R, R), np.uint8) + 255
    for x, y in pts: im[int(y) % R, int(x) % R] = 0
    t = np.tile(im, (3, 3)); d = cv2.distanceTransform(t, cv2.DIST_L2, 5)[R:2 * R, R:2 * R]; h = np.sqrt(np.clip(1 - (d / 6.2) ** 2, 0, 1)); stip = L(h, 3.2, .5 + .3 * (h - .5), .35 + .3 * h)
    n = 64; tw = ((X * n + Y * n * .5) % 1); tw2 = ((X * n * .5 - Y * n) % 1); wv = np.where(((X * n / 2).astype(int) + (Y * n / 2).astype(int)) % 2 == 0, np.sin(X * n * np.pi) ** 2, np.sin(Y * n * np.pi) ** 2); cl = nz(1.8, 13); cloth = L(wv * .8 + nz(.6, 14) * .3, 2.2, .5 + (cl - .5) * .4, np.clip(.38 + .24 * wv + (cl - .5) * .6, 0, 1))
    lp = rg.uniform(0, R, (900, 2)); im[:] = 255
    for x, y in lp: im[int(y) % R, int(x) % R] = 0
    d, lab = cv2.distanceTransformWithLabels(np.tile(im, (3, 3)), cv2.DIST_L2, 5); d = d[R:2 * R, R:2 * R]; lh = np.clip(d / 9, 0, 1) ** .6; leather = L(-lh * .9 + nz(1.6, 15) * .4, 2.0, .5 + .25 * lh, .45 + (nz(1.8, 16) - .5) * .5)
    rn = L(np.sin(X * 6.283 * 48) * .5 * np.ones_like(Y), 1.6, np.full((R, R), .5, np.float32), .5 + .15 * np.sin(X * 6.283 * 48))
    return [gr, brushed, scr, wood, stip, cloth, leather, rn]
def camos():
    """R,G,B colour; A metal/gloss code"""
    def pick(cols, seed, betas=(2.2, 2.0, 1.9), th=(.5, .56, .6), dig=0):
        o = np.zeros((R, R, 3), np.float32) + np.array(cols[0], np.float32)
        for i, c in enumerate(cols[1:]):
            f = nz(betas[i % 3], seed + i * 7)
            if dig: q = R // dig; f = cv2.resize(cv2.resize(f, (q, q), interpolation=cv2.INTER_AREA), (R, R), interpolation=cv2.INTER_NEAREST)
            k = np.quantile(f, th[i % 3]); m = (f > k).astype(np.float32); m = m if dig else cv2.GaussianBlur(m, (0, 0), .8); o = o * (1 - m[..., None]) + np.array(c, np.float32) * m[..., None]
        return o
    def tiger(a, b, c, seed): w = nz(2.1, seed); f = np.sin((Y * 7 + (w - .5) * 5.5) * 6.283); g = np.sin((Y * 7 + (nz(2.1, seed + 3) - .5) * 6 + .3) * 6.283); o = np.zeros((R, R, 3), np.float32) + np.array(a, np.float32); o[g > .55] = c; o[f > .45] = b; return cv2.GaussianBlur(o, (0, 0), .7)
    a_ = lambda c, v=0.0: np.dstack([c, np.full((R, R), v, np.float32)]).astype(np.float32); out = {}
    out['woodland'] = a_(pick([(.16, .19, .10), (.09, .12, .06), (.24, .18, .11), (.05, .05, .045)], 21, th=(.45, .62, .76))); out['desert'] = a_(pick([(.55, .43, .29), (.42, .30, .19), (.66, .56, .42), (.28, .20, .13)], 31, th=(.5, .62, .8))); out['arctic'] = a_(pick([(.82, .84, .87), (.60, .64, .69), (.38, .42, .47)], 41, th=(.52, .72, .6))); out['digital'] = a_(pick([(.30, .31, .28), (.18, .20, .17), (.42, .42, .37), (.09, .10, .09)], 51, dig=10, th=(.5, .64, .8)))
    out['tiger'] = a_(tiger((.62, .30, .05), (.05, .04, .035), (.75, .48, .16), 61)); out['bluetiger'] = a_(tiger((.06, .18, .42), (.02, .025, .04), (.16, .38, .62), 65), .25); hx = np.stack([X * 14, Y * 14 * .866 * 1.1547], 2); 
    qx = X * 12; qy = Y * 12; ro = np.floor(qy); cx = np.floor(qx + .5 * (ro % 2)); fx, fy = (qx + .5 * (ro % 2)) % 1 - .5, qy % 1 - .5; e = np.maximum(np.abs(fx) * 1.0 + np.abs(fy) * .5, np.abs(fy)); idv = (np.sin(cx * 12.99 + ro * 78.2) * 43758.5) % 1; hexc = np.where((e > .44)[..., None], np.array([.02, .02, .022], np.float32), (np.array([.10, .105, .115], np.float32) * (.6 + .9 * idv[..., None]))); out['carbon'] = a_(hexc, .35)
    f1, f2 = nz(2.0, 71), nz(1.8, 72); lava = ss(.03, .0, np.abs(f1 - .5) - .004)[..., None]; out['magma'] = a_(np.array([.035, .03, .03], np.float32) * (.6 + f2[..., None]) + lava * np.array([1.0, .27, .03], np.float32), .1); gold = np.array([.95, .62, .20], np.float32) * (.82 + .3 * nz(1.7, 81)[..., None]); out['gold'] = a_(gold, 1.0); pl = np.array([.72, .75, .80], np.float32) * (.8 + .35 * nz(1.7, 85)[..., None]); out['platinum'] = a_(pl, 1.0)
    vor = rg.uniform(0, R, (170, 2)); im = np.full((R, R), 255, np.uint8)
    for x, y in vor: im[int(y), int(x)] = 0
    d, lb = cv2.distanceTransformWithLabels(np.tile(im, (3, 3)), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_CCOMP); lb = lb[R:2 * R, R:2 * R]; r1 = (np.sin(lb * 91.7) * 4375.5) % 1; out['diamond'] = a_(np.dstack([.55 + .45 * r1, .72 + .28 * r1, .85 + .15 * r1]) * (.55 + .5 * ((np.sin(lb * 17.3) * 9137.7) % 1))[..., None], 1.0); out['crimson'] = a_(pick([(.36, .02, .025), (.05, .015, .02), (.62, .05, .04)], 91, th=(.52, .78, .6)), .15)
    return out
CAMOS = ['woodland', 'desert', 'arctic', 'digital', 'tiger', 'bluetiger', 'carbon', 'magma', 'gold', 'platinum', 'diamond', 'crimson']
def put(ls, base, res):
    n = len(ls); c, r = grid(n); im = np.zeros((r * R, c * R, 4), np.uint8)
    for i, a in enumerate(ls): im[(i // c) * R:(i // c + 1) * R, (i % c) * R:(i % c + 1) * R] = np.clip(a, 0, 1) * 255 + .5
    cv2.imwrite(base, cv2.cvtColor(im, cv2.COLOR_RGBA2BGRA)); import_array(base, res, c, r)
if __name__ == '__main__':
    g = GAME + '/weapons/tex'; os.makedirs(g, exist_ok=True); put(layers(), f'{g}/detail.png', 'weapons/tex/detail.png'); c = camos(); assert list(c) == CAMOS; put(list(c.values()), f'{g}/camos.png', 'weapons/tex/camos.png')
