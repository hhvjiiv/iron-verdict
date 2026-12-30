"""Fine relief for world surfaces, cut from 4k scans: what a wall or the ground looks like from an arm's length, where the
main textures run out of pixels. One 512 px tile covers about half a metre. R,G normal, B brightness, A roughness, all of them
centred on .5 so a tile fades to nothing in the distance. usage: surfdetail.py"""
import numpy as np, cv2, os
from paths import GAME, need
from texarray import import_array, grid
R = 512
# scan, its size in metres, metres shown on one tile, contrast of brightness / relief / roughness
LAYERS = [
    ('asphalt', 'asphalt_02', 3.0, .50, .16, 1.0, .16),
    ('concrete', 'hangar_concrete_floor', 2.0, .42, .10, 1.6, .14),
    ('gravel', 'sandy_gravel', 2.1, .55, .17, 1.0, .10),
    ('sand', 'sandy_gravel_02', 2.53, .55, .13, 1.0, .10),
    ('plaster', 'grey_plaster', 1.0, .36, .08, 1.7, .12),
    ('metal', 'blue_metal_plate', 2.5, .42, .07, 1.6, .16),
    ('wood', 'plywood', .5, .24, .12, 1.6, .14),
    ('snow', 'snow_02', 2.0, .50, .05, 1.3, .16),
]
NAMES = [l[0] for l in LAYERS]
# which one belongs to a material: by its name, else by its surface
BY_NAME = {'plaster': 'plaster', 'plaster2': 'plaster', 'plasterw': 'plaster', 'plasterp': 'plaster', 'greyplaster': 'plaster', 'smoothwall': 'plaster', 'paintwall': 'plaster', 'peel': 'plaster', 'brick': 'plaster', 'brickf': 'plaster', 'brickw': 'plaster', 'brickp': 'plaster', 'block': 'concrete', 'bitumen': 'asphalt', 'roof': 'asphalt', 'canvas': None, 'carpet': None, 'tile': None, 'granite': None, 'lino': None, 'laminate': 'wood'}
BY_SURF = {'concrete': 'concrete', 'asphalt': 'asphalt', 'sand': 'sand', 'gravel': 'gravel', 'dirt': 'gravel', 'grass': 'gravel', 'rock': 'concrete', 'metal': 'metal', 'wood': 'wood', 'snow': 'snow'}
def of(mat, surf, tile):
    """x layer or -1, y repeats per texture repeat, z relief, w brightness"""
    n = BY_NAME.get(mat, BY_SURF.get(surf))
    if n is None: return [-1, 1, 0, 0]
    size = LAYERS[NAMES.index(n)][3]; k = round(tile / size) + .37  # not a whole number, so the two patterns never lock into each other
    return [NAMES.index(n), k, {'metal': .45, 'wood': .6, 'snow': .8}.get(n, .8), {'metal': .6}.get(n, 1.0)]
# how deep the relief of the main texture goes, in metres. Only Ultra shows it as real depth
DEEP = {'gravel': .022, 'gravelfloor': .022, 'rocky': .03, 'sand': .016, 'dirt': .014, 'dryground': .012, 'rock': .04, 'cliff': .06, 'brick': .012, 'brickf': .012, 'brickw': .012, 'brickp': .010, 'block': .010, 'pavers': .012, 'pavement': .008, 'planks': .008, 'roughwood': .008, 'corr': .018, 'corrlight': .018, 'corrworn': .018, 'boxprofile': .02, 'container': .02, 'snow': .02, 'snowpatch': .02, 'mudleaves': .02, 'forest': .03, 'grassdry': .03, 'grass': .03, 'leafy': .03, 'facade': .012, 'cladding': .012, 'concform': .010, 'tread': .004}
def info(mat, surf, tile): return dict(fine=of(mat, surf, tile), deep=DEEP.get(mat, .004))
def seamless(a, n):
    """tile of n pixels: the overlap is mixed so that the contrast stays the same across the seam"""
    o = a.shape[0] - n; m = a.reshape(-1, a.shape[2]).mean(0); a = a - m; t = np.linspace(0, 1, o, dtype=np.float32); w0, w1 = np.sin(t * np.pi / 2), np.cos(t * np.pi / 2)
    b = a[:n].copy(); b[:o] = a[:o] * w0[:, None, None] + a[n:n + o] * w1[:, None, None]; c = b[:, :n].copy(); c[:, :o] = b[:, :o] * w0[None, :, None] + b[:, n:n + o] * w1[None, :, None]; return c + m
def high(a, s):
    """without what is larger than s of the tile, that belongs to the main texture"""
    k = int(R * s); p = np.tile(a, (3, 3, 1)); b = cv2.GaussianBlur(p, (0, 0), k); return a - (b if b.ndim == 3 else b[..., None])[R:2 * R, R:2 * R]
def calm(im, w):
    """corner of the most even part: a crack or a stain would show again every half metre"""
    k = 4096 / im.shape[0]; w = int(w / k) + 2; best = None
    for y in np.linspace(0, im.shape[0] - w, 14).astype(int):
        for x in np.linspace(0, im.shape[1] - w, 14).astype(int):
            c = im[y:y + w, x:x + w]; b = 6; h = (w // b) * b; t = c[:h, :h].reshape(b, h // b, b, h // b, -1); e = t.std((1, 3)); m = t.mean((1, 3)); q = (e.std((0, 1)) / (e.mean((0, 1)) + 1e-6) + m.std((0, 1)) / (e.mean((0, 1)) + 1e-6)).mean()
            if best is None or q < best[0]: best = (q, int(x * k), int(y * k))
    return min(best[1], 4096 - int(w * k) - 8), min(best[2], 4096 - int(w * k) - 8)
def layer(q):
    _, src, m, show, kb, kn, kr = q; d = need('tex', src, '4k'); n = int(4096 / m * show); o = n // 3; F = {f: cv2.imread(f'{d}/{f}.jpg')[:, :, ::-1].astype(np.float32) / 255 for f in ('nor', 'diff', 'arm')}
    sm = lambda f: cv2.resize(F[f], (1024, 1024), interpolation=cv2.INTER_AREA); x, y = calm(np.dstack([sm('nor')[:, :, :2], sm('diff').mean(2)]), n + o); cut = lambda f: F[f][y:y + n + o, x:x + n + o]
    a = np.dstack([cut('nor')[:, :, :2] - .5, np.log(cut('diff').mean(2) + .02), cut('arm')[:, :, 1]]); a = cv2.resize(seamless(a, n), (R, R), interpolation=cv2.INTER_AREA if n > R else cv2.INTER_CUBIC)
    h = high(a, .10); nx = h[:, :, :2] * kn; b = h[:, :, 2]; b = np.clip(b / (b.std() + 1e-6), -3, 3) * kb; r = h[:, :, 3]; r = np.clip(r / (r.std() + 1e-6), -3, 3) * kr * .5
    return np.dstack([nx + .5, np.exp(b) * .5, r + .5]).astype(np.float32)
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    c, r = grid(len(LAYERS)); im = np.zeros((r * R, c * R, 4), np.uint8); [need('tex', q[1], '4k') for q in LAYERS]
    with ProcessPoolExecutor(4) as ex:
        for i, a in enumerate(ex.map(layer, LAYERS)): im[(i // c) * R:(i // c + 1) * R, (i % c) * R:(i % c + 1) * R] = np.clip(a, 0, 1) * 255 + .5; print(LAYERS[i][0], 'std', np.round(a.reshape(-1, 4).std(0), 3))
    f = f'{GAME}/world/tex/surf.png'; cv2.imwrite(f, cv2.cvtColor(im, cv2.COLOR_RGBA2BGRA)); import_array(f, 'world/tex/surf.png', c, r); print(os.path.getsize(f) >> 10, 'KB')
