"""Paint for the soldiers of avatar.py: the camouflage of every operator, and the insignia of the two factions where the avatars wore real ones.
A picture is worked on as [colour BGR, relief, gloss] at the size of the source."""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from decals import emblem, FD
# colours by brightness of the source cloth (sRGB). cloth: camouflage, web: vest and straps, glove, boot
RAMP = {
 'vanguard': dict(cloth=[(.10, 28, 22, 16), (.26, 74, 57, 40), (.40, 118, 95, 67), (.54, 156, 132, 98), (.70, 184, 164, 130), (.95, 190, 171, 138)], web=[(.10, 24, 19, 13), (.28, 68, 53, 36), (.46, 108, 87, 61), (.62, 134, 111, 80), (.95, 146, 123, 92)], glove=[(.10, 22, 18, 14), (.36, 74, 60, 43), (.6, 112, 93, 69)], boot=[(.10, 30, 23, 15), (.5, 112, 88, 60), (.8, 150, 124, 90)]),
 'spectre': dict(cloth=[(.10, 10, 11, 13), (.26, 27, 31, 36), (.40, 47, 52, 58), (.54, 71, 77, 83), (.70, 96, 102, 108), (.95, 102, 108, 114)], web=[(.10, 8, 8, 10), (.28, 23, 25, 28), (.46, 38, 40, 44), (.62, 53, 56, 60), (.95, 60, 63, 67)], glove=[(.10, 8, 8, 9), (.36, 28, 29, 32), (.6, 52, 54, 57)], boot=[(.10, 9, 9, 10), (.5, 38, 37, 38), (.8, 68, 67, 68)]),
 'recon': dict(cloth=[(.10, 14, 15, 11), (.26, 36, 39, 27), (.40, 59, 64, 43), (.54, 92, 87, 61), (.70, 121, 111, 83), (.95, 127, 117, 89)], web=[(.10, 17, 17, 13), (.28, 44, 44, 33), (.46, 69, 68, 51), (.62, 87, 85, 65), (.95, 95, 93, 73)], glove=[(.10, 14, 14, 11), (.36, 43, 42, 33), (.6, 72, 70, 56)], boot=[(.10, 21, 15, 10), (.5, 72, 55, 39), (.8, 107, 88, 67)]),
 'frost': dict(cloth=[(.10, 60, 66, 74), (.26, 106, 114, 123), (.40, 150, 157, 166), (.54, 186, 191, 197), (.70, 206, 209, 213), (.95, 209, 212, 216)], web=[(.10, 40, 44, 50), (.28, 84, 90, 97), (.46, 127, 133, 140), (.62, 153, 158, 164), (.95, 162, 167, 172)], glove=[(.10, 20, 22, 25), (.36, 64, 69, 75), (.6, 107, 112, 119)], boot=[(.10, 30, 30, 32), (.5, 98, 99, 102), (.8, 146, 148, 151)]),
 'crimson': dict(cloth=[(.0, 5, 5, 6), (.07, 17, 17, 18), (.14, 31, 31, 33), (.26, 50, 49, 51), (.6, 74, 72, 73)], web=[(.0, 4, 4, 5), (.07, 14, 14, 15), (.14, 25, 25, 26), (.26, 42, 41, 42), (.6, 70, 68, 68)], mask=[(.0, 9, 3, 3), (.07, 27, 7, 7), (.14, 49, 12, 11), (.24, 70, 20, 18), (.6, 98, 38, 34)]),
 'warlord': dict(cloth=[(.0, 9, 9, 9), (.07, 30, 29, 26), (.14, 54, 52, 46), (.26, 88, 84, 74), (.6, 150, 144, 130)], web=[(.10, 13, 13, 10), (.28, 36, 35, 27), (.46, 57, 55, 43), (.62, 74, 71, 56), (.95, 82, 79, 63)], pouch=[(.10, 13, 13, 10), (.28, 36, 35, 27), (.46, 57, 55, 43), (.62, 74, 71, 56), (.95, 82, 79, 63)])}
FACTION = {'vanguard': 0, 'spectre': 0, 'recon': 0, 'frost': 0, 'crimson': 1, 'warlord': 1}
NAME = {'vanguard': 'HALVORSEN', 'spectre': 'NIGHTJAR', 'recon': 'OSPREY', 'frost': 'VINTER', 'crimson': 'RASK', 'warlord': 'KOVACH'}
WEB = {'Military_Male_03': [25, 0, 61, 22, 43, 40, 60, 34, 1, 32, 37, 9, 12, 16, 46, 53, 56, 19, 23, 45, 51, 17, 52, 33, 50, 11, 20, 24, 39], 'Military_Male_04': [19, 1, 54, 17, 36, 33, 40, 28, 0, 26, 31, 10, 12, 14, 39, 48, 50, 15, 18, 38, 43, 13, 45, 27, 42, 44, 46], 'Military_Male_01': [19, 1, 53, 17, 36, 33, 40, 28, 0, 26, 31, 10, 12, 14, 39, 47, 49, 15, 18, 38, 43, 13, 45, 27, 42, 44], 'Military_Female_01': [19, 1, 52, 17, 36, 33, 40, 28, 0, 26, 31, 10, 12, 14, 39, 46, 48, 15, 18, 38, 43, 13, 44, 27, 42], 'Police_Male_02': [46, 53, 41, 47, 48, 50, 34, 36, 56, 57, 40, 67, 51, 54, 65, 29, 23, 62, 26]}
VEST = {'Military_Male_03': 25, 'Military_Male_04': 19, 'Military_Male_01': 19, 'Military_Female_01': 19}
rng = np.random.default_rng(3)
def lum(a): return (a.astype(np.float32) @ np.array([.114, .587, .299], np.float32)) / 255
def ramp(L, stops): s = np.array(stops, np.float32); return np.stack([np.interp(L, s[:, 0], s[:, i]) for i in (3, 2, 1)], -1).astype(np.float32)
def pieces(d, c, m, h, w):
    """the piece of cloth nearest to every pixel"""
    from scipy.ndimage import distance_transform_edt as edt
    lab = np.full((h, w), -1, np.int32); s = d['mat'] == m
    for t, i in zip(d['uv'][s] * [w, h], c[s]): cv2.fillConvexPoly(lab, np.round(t * 16).astype(np.int32), int(i), cv2.LINE_8, 4)
    far, ix = edt(lab < 0, return_indices=True); return np.where(far < 26, lab[ix[0], ix[1]], -1)
def noise(h, w, s=1.0): a = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), s); return a / (a.std() + 1e-6)
def tiger(h, w, px):
    """brush strokes along the girth of the limbs. px: pixels per metre. returns the weights of light strokes, brown strokes and black strokes"""
    q = 3; H, W = h // q, w // q; m = px / q; Y, X = np.mgrid[0:H, 0:W].astype(np.float32); wv = noise(H, W, .055 * m) * .0075 * m
    def strokes(sx, sy, t): a = rng.standard_normal((H, W)).astype(np.float32); a = cv2.GaussianBlur(a, (0, 0), sigmaX=sx * m, sigmaY=sy * m); a = cv2.remap(a / a.std(), X, Y + wv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); return np.clip((cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC) - t) / .10 + .5, 0, 1)
    return strokes(.040, .0085, .55), strokes(.034, .0080, .75), strokes(.046, .0068, .42)
def density(d, s, w, h): t = d['uv'][s] * [w, h]; a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; P = d['v'][d['tri'][s]]; return math.sqrt(np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum())
def font(n, size): return ImageFont.truetype(f'{FD}/{n}.ttf', size)
def fabric(w, h, col, edge=None, stitch=None):
    a = np.zeros((h, w, 4), np.float32); a[..., :3] = np.array(col, np.float32) * (1 + .07 * np.clip(noise(h, w, 1.6), -2, 2) + .05 * np.sin(np.arange(h) * 1.9)[:, None])[..., None]; a[..., 3] = 255; b = max(4, round(min(w, h) * .045))
    if edge is not None:
        m = np.ones((h, w), bool); m[b:h - b, b:w - b] = False; k = 1 + .16 * np.sin(np.add.outer(np.arange(h), np.arange(w)) * 1.3); a[..., :3][m] = (np.array(edge, np.float32) * k[..., None])[m]
    if stitch is not None:
        for t in range(b, w - b, 14): a[b + 3:b + 6, t:t + 8, :3] = stitch; a[h - b - 6:h - b - 3, t:t + 8, :3] = stitch
        for t in range(b, h - b, 14): a[t:t + 8, b + 3:b + 6, :3] = stitch; a[t:t + 8, w - b - 6:w - b - 3, :3] = stitch
    return a
def ink(a, m, col, k=1.0): m = np.clip(m, 0, 1)[..., None] * k; a[..., :3] = a[..., :3] * (1 - m) + np.array(col, np.float32) * m; return a
def words(w, h, text, fill=.62, wide=.86, f='BarlowCondensed-Bold'):
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im); s = 400; b = font(f, s).getbbox(text); s = int(s * min(w * wide / (b[2] - b[0]), h * fill / (b[3] - b[1]))); q = font(f, s); b = q.getbbox(text); d.text(((w - b[2] - b[0]) / 2, (h - b[3] - b[1]) / 2), text, font=q, fill=255); return np.asarray(im, np.float32) / 255
def crest(kind):
    if kind: return emblem(1)
    S = 1024; im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im); P = lambda *q: [(S * x, S * y) for x, y in q]; d.polygon(P((.5, .05), (.88, .19), (.82, .66), (.5, .95), (.18, .66), (.12, .19)), fill=255); inner = Image.new('L', (S, S), 0); ImageDraw.Draw(inner).polygon(P((.5, .165), (.775, .265), (.73, .615), (.5, .82), (.27, .615), (.225, .265)), fill=255); c = Image.new('L', (S, S), 0); e = ImageDraw.Draw(c)
    for i in range(3): y = .27 + i * .165; e.polygon(P((.1, y + .185), (.5, y), (.9, y + .185), (.9, y + .275), (.5, y + .09), (.1, y + .275)), fill=255)
    a, n, c = [np.asarray(x, np.float32) / 255 for x in (im, inner, c)]; return cv2.resize(a * (1 - n) + n * c, (512, 512), interpolation=cv2.INTER_AREA)
def mark(w, h, kind, x, y, s): e = cv2.resize(crest(kind), (int(s), int(s)), interpolation=cv2.INTER_AREA); m = np.zeros((h, w), np.float32); x0, y0 = int(x - s / 2), int(y - s / 2); a, b = max(0, -y0), max(0, -x0); q = m[max(0, y0):y0 + int(s), max(0, x0):x0 + int(s)]; q[:] = e[a:a + q.shape[0], b:b + q.shape[1]]; return m
def tape(op, w, h, text=None, cloth=None, col=None): cl = cloth or tone(op, .56); return ink(fabric(w, h, cl, stitch=np.array(cl) * .72), words(w, h, text or NAME[op], .60, .84), col or np.array(tone(op, .10)) * .8)
def tone(op, L, g='web'): return ramp(np.array([L]), RAMP[op][g])[0]
def banner(op, w, h):
    """the colours of the faction on the right sleeve"""
    if FACTION[op]: a = fabric(w, h, (26, 24, 122), (14, 12, 12)); return ink(a, mark(w, h, 1, w / 2, h / 2, h * .80), (12, 12, 14))
    a = fabric(w, h, (62, 44, 30), (150, 184, 204)); m = np.zeros((h, w), np.float32); s = h * .34; cv2.fillPoly(m, [np.array([[w * .60, 0], [w * .72, 0], [w * .72 - s, h], [w * .60 - s, h]], np.int32)], 1); a = ink(a, m, (44, 124, 214)); m[:] = 0; cv2.fillPoly(m, [np.array([[w * .77, 0], [w * .81, 0], [w * .81 - s, h], [w * .77 - s, h]], np.int32)], 1); a = ink(a, m, (206, 220, 228)); return ink(a, mark(w, h, 0, w * .235, h * .5, h * .76), (214, 226, 232))
def badge(op, w, h):
    """shield of the unit on the left sleeve"""
    cl = tone(op, .50); a = fabric(w, h, cl, np.array(cl) * .55); a = ink(a, mark(w, h, FACTION[op], w / 2, h * .42, w * .86), np.array(tone(op, .10)) * .8); t = words(w, int(h * .17), 'VANGUARD' if not FACTION[op] else 'CRIMSON', .8, .8); m = np.zeros((h, w), np.float32); m[int(h * .77):int(h * .77) + t.shape[0]] = t; return ink(a, m, np.array(tone(op, .10)) * .8)
def rank(op, w, h):
    n = {'vanguard': 3, 'spectre': 2, 'recon': 1, 'frost': 2}.get(op, 3); cl = tone(op, .52); a = fabric(w, h, cl, stitch=np.array(cl) * .72); m = np.zeros((h, w), np.float32)
    for i in range(n): y = h * (.30 + i * .17); cv2.fillPoly(m, [np.array([[w * .22, y + h * .16], [w * .5, y], [w * .78, y + h * .16], [w * .78, y + h * .26], [w * .5, y + h * .10], [w * .22, y + h * .26]], np.int32)], 1)
    cv2.circle(m, (w // 2, int(h * .19)), int(h * .055), 1, -1); return ink(a, m, np.array(tone(op, .10)) * .8)
def plate(op, w, h): a = fabric(w, h, (24, 23, 23)); f = np.zeros((h, w), np.float32); r = h * .10; cv2.rectangle(f, (int(r * .4), int(r * .4)), (w - int(r * .4), h - int(r * .4)), 1, max(2, int(h * .045))); a = ink(a, f, (34, 32, 158)); a = ink(a, mark(w, h, 1, h * .54, h * .5, h * .74), (38, 36, 176)); t = words(int(w - h * 1.12), h, 'CRIMSON', .46, .94, 'BigShoulders-Black'); m = np.zeros((h, w), np.float32); m[:, int(h * 1.0):int(h * 1.0) + t.shape[1]] = t; return ink(a, m, (196, 202, 208))
def stick(z, q, art, turn=0, lift=1.0):
    """lays art(w, h) over the corners q (top left, top right, bottom right, bottom left in pixels of the source); turn: quarter turns of the corners"""
    q = np.roll(np.array(q, np.float32), -turn, 0); S = 4; w, h = int(S * (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2), int(S * (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2); a = art(w, h) if callable(art) else art; h, w = a.shape[:2]; pad = 6; lo = np.floor(q.min(0)).astype(int) - pad; hi = np.ceil(q.max(0)).astype(int) + pad; n = hi - lo
    H = cv2.getPerspectiveTransform(np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32), ((q - lo) * S).astype(np.float32)); al = a[..., 3:] / 255; p = cv2.warpPerspective(np.dstack([a[..., :3] * al, al]), H, tuple(int(x) for x in n * S), flags=cv2.INTER_LINEAR); p = cv2.resize(p, tuple(int(x) for x in n), interpolation=cv2.INTER_AREA); m = p[..., 3:]; box = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
    c = z[0][box].astype(np.float32); sh = cv2.GaussianBlur(m[..., 0], (0, 0), 1.6); c *= (1 - .45 * np.clip(sh - m[..., 0], 0, 1))[..., None]; z[0][box] = np.clip(c * (1 - m) + p[..., :3], 0, 255)
    ht = cv2.GaussianBlur(m[..., 0], (0, 0), .9) * 1.3 * lift + cv2.GaussianBlur(lum(p[..., :3]), (0, 0), .6) * .8 * m[..., 0]; dx = np.gradient(ht, axis=1); dy = np.gradient(ht, axis=0); nn = np.dstack([-dx, dy, np.ones_like(ht)]); nn /= np.linalg.norm(nn, axis=2, keepdims=True); k = np.clip(sh * 1.6, 0, 1)[..., None]; z[1][box] = np.clip(z[1][box] * (1 - k) + (nn[..., [2, 1, 0]] * 127.5 + 127.5) * k, 0, 255); z[2][box] = np.clip(z[2][box] * (1 - m) + 22 * m, 0, 255)
def spot(d, c, i, p, up, size, dim):
    """corners in the picture for a decal of size (w, h) metres at the point of piece i next to p, seen from outside with the direction up"""
    s = np.nonzero(c == i)[0]; P = d['v'][d['tri'][s]].astype('f8'); i = np.linalg.norm(P.mean(1) - np.array(p), axis=1).argmin(); e = np.stack([P[i, 1] - P[i, 0], P[i, 2] - P[i, 0]]); uv = d['uv'][s[i]] * dim; du = np.stack([uv[1] - uv[0], uv[2] - uv[0]]); n = d['nr'][s[i]].mean(0); n /= np.linalg.norm(n); u = np.array(up, float); u -= n * u.dot(n); u /= np.linalg.norm(u); r = np.cross(u, n); J = du.T @ np.linalg.pinv(e.T) # 2x3: pixels per metre
    q = np.array(p, float); q = P[i].mean(0) + (q - P[i].mean(0)) - n * n.dot(q - P[i].mean(0)); c = uv.mean(0) + J @ (q - P[i].mean(0)); return [c + J @ (r * x * size[0] / 2 + u * y * size[1] / 2) for x, y in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
LONG = dict(flag=[(324, 1093), (405, 1116), (392, 1162), (311, 1139)], rank=[(321, 1167), (365, 1177), (357, 1224), (310, 1214)], name=[(291, 1221), (385, 1241), (380, 1261), (285, 1241)], rank2=[(1666, 1110), (1713, 1098), (1727, 1141), (1681, 1157)], unit=[(1660, 1168), (1727, 1151), (1752, 1244), (1685, 1262)])
SHORT = dict(flag=[(350, 1028), (426, 1069), (403, 1111), (329, 1070)], rank=[(346, 1105), (389, 1124), (371, 1167), (327, 1148)], name=[(300, 1152), (388, 1190), (381, 1209), (292, 1172)], rank2=[(1635, 1060), (1678, 1039), (1700, 1081), (1657, 1104)], unit=[(1643, 1125), (1708, 1095), (1748, 1179), (1684, 1209)])
def even(L, s, mean, r):
    """what brings the broad dark areas of a piece up to its mean; worked out small, it is a soft thing"""
    ys, xs = np.nonzero(s); y0, x0 = max(ys.min() - int(r), 0), max(xs.min() - int(r), 0); q = s[y0:ys.max() + int(r), x0:xs.max() + int(r)].astype(np.float32); H, W = q.shape; f = 8; sz = (max(W // f, 1), max(H // f, 1)); a = cv2.GaussianBlur(cv2.resize(L[y0:y0 + H, x0:x0 + W] * q, sz, interpolation=cv2.INTER_AREA), (0, 0), r / f); b = cv2.GaussianBlur(cv2.resize(q, sz, interpolation=cv2.INTER_AREA), (0, 0), r / f)
    return cv2.resize(np.clip(mean / np.maximum(a / np.maximum(b, 1e-3), .01), 1, 2.6) ** .85, (W, H), interpolation=cv2.INTER_LINEAR)[ys - y0, xs - x0]
def paint(op, av, mat, z, d, c, k):
    """dresses one picture of the avatar av for the operator"""
    z = [a.copy() for a in z]; m = [str(x) for x in d['mats']].index(mat); h, w = z[0].shape[:2]; lab = pieces(d, c, m, h, w); ids = np.unique(lab[lab >= 0]); L = lum(z[0]); hsv = cv2.cvtColor(z[0], cv2.COLOR_BGR2HSV); vivid = cv2.GaussianBlur(((hsv[..., 1] > 110) & (hsv[..., 2] > 70)).astype(np.float32), (0, 0), 1.2); R = RAMP[op]; body = '_body' in mat; col = z[0].astype(np.float32); web = set(WEB.get(av, []))
    for i in ids:
        s = lab == i; g = None; n = int(k[i])
        if body: g = {8: None, 6: 'boot', 7: 'glove'}.get(n, 'web' if i in web else 'cloth')
        elif 'helmet' in mat: g = 'cloth' if n == 4 else None
        elif 'equipment' in mat: b_, _, r_, _ = cv2.mean(z[0], s.astype(np.uint8)); g = 'cloth' if n == 2 else 'web' if av.startswith('Mil') and b_ > r_ + 3 and r_ < 100 and s.sum() > 300 else None
        elif 'head' in mat and op == 'crimson' and i in (81, 82, 85): g = 'mask'
        if g is None or g not in R: continue
        l = L[s]; mean = l.mean(); lift = 1
        if body and g in ('cloth', 'web'): lift = even(L, s, mean, h / 2048 * 62); l = l * lift; mean = l.mean() # shadows that were painted on under the arms
        pol = av.startswith('Pol'); ref = .13 if pol else {'cloth': .40, 'web': .46, 'glove': .36, 'boot': .5, 'mask': .13}[g]
        t = l * (ref / max(mean, .02)) ** .75; q = ramp(t, R[g])
        if op == 'warlord' and g == 'cloth' and (not pol or i in (0, 20, 2, 21, 9)): # tiger stripes
            if (mat, h, w) not in TIGER: e = d['mat'] == m; TIGER[mat, h, w] = tiger(h, w, density(d, e, w, h))
            sh = np.clip(cv2.GaussianBlur(L, (0, 0), 1.4 if pol else 7)[s] * lift / max(mean, .02), .35, 2.2) ** (.8 if pol else .55); q = np.full((s.sum(), 3), (58, 82, 80), np.float32)
            for wt, cl in zip(TIGER[mat, h, w], ((92, 134, 146), (40, 58, 78), (19, 23, 24))): t = wt[s][:, None]; q = q * (1 - t) + np.array(cl, np.float32) * t
            q *= sh[:, None] * .80
            if pol and i == 0: # the holster hangs on two black straps
                st = np.zeros((h, w), np.uint8); [cv2.fillPoly(st, [np.round(np.array(x) * 1.06).astype(np.int32)], 1) for x in ([(0, 292), (95, 290), (180, 272), (320, 274), (380, 268), (600, 286), (600, 310), (380, 306), (320, 308), (180, 310), (95, 318), (0, 320)], [(0, 336), (95, 334), (180, 322), (330, 316), (395, 308), (600, 329), (600, 355), (395, 350), (330, 352), (180, 360), (95, 364), (0, 362)])]; q = np.where(st[s][:, None] > 0, ramp(l * (ref / .16) ** .6, [(.0, 5, 5, 5), (.14, 24, 24, 23), (.6, 74, 73, 70)]), q)
        if g == 'web' and i == VEST.get(av): hot = np.clip((cv2.GaussianBlur(L, (0, 0), 1.5)[s] - .74) / .08, 0, 1)[:, None]; q = q * (1 - hot) + (q * .22 + 8) * hot # white buckles
        v = vivid[s][:, None] if body and n != 6 else 0; col[s] = q * (1 - v) + col[s] * v
    if 'knife' in mat: col *= .5
    if 'head' in mat: # the whites of the eyes are not white
        gr = [str(x) for x in d['groups']]; ey = [j for j, x in enumerate(gr) if x.endswith('REye') or x.endswith('LEye')]
        for i in ids:
            if ey and d['w'][np.unique(d['tri'][c == i])][:, ey].sum(1).mean() > .8: col[lab == i] *= .74
    if op == 'crimson' and ('helmet' in mat or 'equipment' in mat): col *= .62
    if op == 'warlord' and ('head' in mat or body):
        for i in ids:
            if (body and i in (1, 22)) or (not body and k[i] == 8 and i not in (33, 34, 35, 36, 37)): s = lab == i; col[s] *= np.array((.70, .76, .82), np.float32) # sunburnt
        if not body: s = np.isin(lab, (35, 37)); col[s] *= .72
    z[0] = np.clip(col, 0, 255).astype(np.uint8); sq = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; T = lambda **kw: (lambda W, H: tape(op, W, H, **kw))
    if body and av.startswith('Mil'):
        P = SHORT if av == 'Military_Male_03' else LONG; stick(z, P['flag'], lambda W, H: banner(op, W, H)); stick(z, P['rank'], lambda W, H: rank(op, W, H)); stick(z, P['name'], T()); stick(z, P['rank2'], lambda W, H: rank(op, W, H)); stick(z, P['unit'], lambda W, H: badge(op, W, H)); stick(z, sq(972, 734, 1072, 759), T(), 2); stick(z, sq(1142, 1919, 1192, 1970), lambda W, H: rank(op, W, H), 3)
    elif 'helmet' in mat and av.startswith('Mil'): stick(z, [(1246, 1172), (1353, 1125), (1368, 1160), (1258, 1206)], T())
    elif body and av == 'Police_Male_02':
        stick(z, sq(898, 536, 1142, 629), lambda W, H: plate(op, W, H), 2); stick(z, [(819, 877), (975, 891), (972, 949), (818, 936)], lambda W, H: plate(op, W, H))
        for q in ([(250, 1106), (324, 1106), (324, 1190), (250, 1190)], [(1710, 1106), (1784, 1106), (1784, 1190), (1710, 1190)]): stick(z, q, lambda W, H: ink(fabric(W, H, (28, 26, 128), (14, 12, 12)), mark(W, H, 1, W / 2, H / 2, W * .84), (14, 14, 16)))
        for q in ([(238, 1042), (340, 1054), (337, 1086), (236, 1073)], [(1693, 1058), (1797, 1044), (1800, 1074), (1697, 1088)]): stick(z, q, T(cloth=(40, 38, 38), col=(178, 184, 190)))
    elif body and av == 'Police_Male_04':
        for q in ([(258, 936), (342, 942), (342, 980), (257, 976)], [(1726, 929), (1806, 929), (1806, 967), (1726, 967)]): stick(z, q, lambda W, H: ink(fabric(W, H, (28, 26, 128), (14, 12, 12)), words(W, H, 'CRIMSON', .6, .8), (196, 202, 208)))
    if op == 'crimson' and 'helmet' in mat:
        for x in (-1, 1): stick(z, spot(d, c, 88, (x * .135, 1.79, .0), (0, 1, 0), (.062, .062), (w, h)), lambda W, H: np.dstack([np.full((H, W, 3), (40, 36, 168), np.float32), mark(W, H, 1, W / 2, H / 2, W * .98) * 255]), lift=.2)
    if op == 'warlord' and 'head' in mat: stick(z, spot(d, c, 37, (-.055, 1.775, -.085), (0, 1, 0), (.036, .036), (w, h)), lambda W, H: np.dstack([np.full((H, W, 3), (96, 168, 206), np.float32) * (1 + .1 * noise(H, W, 3)[..., None]), mark(W, H, 1, W / 2, H / 2, W * .98) * 255]), lift=1.5)
    return z
TIGER = {}
