import math
"""Procedural decal and cutout layers (RGBA, 512). Order here is the array order used by the shaders."""
import numpy as np, cv2, os, math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from texarray import import_array, grid
from paths import GAME
R = 512; rng = np.random.default_rng(7)
FD = GAME + '/ui/fonts'
def fbm(beta=2.0, seed=0, n=R, ax=1.0, ay=1.0):
    r = np.random.default_rng(seed); f = np.fft.fft2(r.normal(size=(n, n))); fy, fx = np.meshgrid(np.fft.fftfreq(n) * ay, np.fft.fftfreq(n) * ax, indexing='ij'); k = np.sqrt(fx * fx + fy * fy); k[0, 0] = 1
    a = np.real(np.fft.ifft2(f / k ** (beta / 2 + .0))); a -= a.min(); return (a / a.max()).astype(np.float32)
def nz(beta=2.0, seed=0, **k): a = fbm(beta, seed, **k); return np.clip((a - a.mean()) / (a.std() * 5) + .5, 0, 1)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
Y, X = np.mgrid[0:R, 0:R].astype(np.float32) / (R - 1); U, V = X * 2 - 1, Y * 2 - 1; RAD = np.sqrt(U * U + V * V)
def lay(rgb, a): return np.dstack([np.broadcast_to(np.asarray(c, np.float32), (R, R)) for c in rgb] + [np.clip(a, 0, 1)]).astype(np.float32)
def edge(p=.12): return ss(0, p, X) * ss(0, p, 1 - X) * ss(0, p, Y) * ss(0, p, 1 - Y)
def streaks(seed, n, col, w=(4, 26), top=True):
    a = np.zeros((R, R), np.float32); r = np.random.default_rng(seed)
    for _ in range(n):
        x = r.uniform(.06, .94) * R; wd = r.uniform(*w); L = r.uniform(.3, .97); s = r.uniform(.35, 1); wob = np.cumsum(r.normal(0, .25, R)); xx = X * (R - 1) - x - wob[:, None]
        a = np.maximum(a, np.exp(-(xx / wd) ** 2) * s * ss(L, L * .25, Y) * ss(0, .03, Y))
    m = .45 + .75 * nz(1.6, seed + 1, ax=1, ay=.12); g = nz(2.4, seed + 2)
    return lay([c * (.8 + .4 * g) for c in col], a * m)
def crack(seed, n=5):
    im = Image.new('L', (R, R), 0); d = ImageDraw.Draw(im); r = np.random.default_rng(seed)
    def walk(x, y, a, w, L):
        for _ in range(L):
            a += r.normal(0, .38); nx, ny = x + math.cos(a) * 9, y + math.sin(a) * 9; d.line((x, y, nx, ny), fill=255, width=max(1, int(w))); x, y = nx, ny; w *= .985
            if r.random() < .07 and L > 12: walk(x, y, a + r.choice([-1, 1]) * r.uniform(.5, 1.2), w * .6, L // 2)
            if not (4 < x < R - 4 and 4 < y < R - 4): break
    for i in range(n): walk(R / 2 + r.normal(0, 30), R / 2 + r.normal(0, 30), 2 * math.pi * i / n + r.normal(0, .3), 4, 34)
    a = np.asarray(im, np.float32) / 255; b = cv2.GaussianBlur(a, (0, 0), 5); return lay([.05, .045, .04], np.clip(a * .85 + b * .5, 0, 1) * edge(.06))
def text(lines, col, worn=.45, font='BarlowCondensed-Bold.ttf', size=150, box=False, seed=3, stencil=True, sp=1.0):
    im = Image.new('L', (R, R), 0); d = ImageDraw.Draw(im); fs = [ImageFont.truetype(f'{FD}/{font}', s if isinstance(s, int) else size) for _, s in [(l if isinstance(l, tuple) else (l, size)) for l in lines]]; tx = [l[0] if isinstance(l, tuple) else l for l in lines]
    hs = [f.getbbox('H')[3] - f.getbbox('H')[1] for f in fs]; tot = sum(hs) + 34 * (len(hs) - 1); y = (R - tot) / 2
    for t, f, h in zip(tx, fs, hs):
        b = f.getbbox(t); d.text(((R - (b[2] - b[0])) / 2 - b[0], y - f.getbbox('H')[1]), t, font=f, fill=255); y += h + 34
    if box: d.rectangle((24, 24, R - 24, R - 24), outline=255, width=10)
    a = np.asarray(im, np.float32) / 255; w = nz(1.5, seed); a = a * ss(worn - .16, worn + .1, w + .28)
    return lay([c * (.85 + .25 * nz(2, seed + 1)) for c in col], a)
def hazard():
    s = ((X + Y) * 4) % 1; a = ss(.0, .02, X) * (nz(1.6, 11) > .36); y = (s < .5)[..., None]; c = np.where(y, np.array([.86, .62, .06], np.float32), np.array([.05, .05, .05], np.float32)); return np.dstack([c, (cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.0) * .95)]).astype(np.float32)
def line(col, seed): return lay(col, ss(.30, .33, X) * ss(.30, .33, 1 - X) * ss(.30, .46, nz(1.5, seed) + .06) * .92)
def arrow():
    im = Image.new('L', (R, R), 0); d = ImageDraw.Draw(im); d.polygon([(256, 40), (430, 250), (322, 250), (322, 480), (190, 480), (190, 250), (82, 250)], fill=255); a = np.asarray(im, np.float32) / 255; return lay(W, a * ss(.26, .44, nz(1.5, 8) + .06))
def heli():
    a = ((RAD > .82) & (RAD < .92)) | ((np.abs(U) > .28) & (np.abs(U) < .42) & (np.abs(V) < .5)) | ((np.abs(U) < .3) & (np.abs(V) < .075)); a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1); return lay([.85, .84, .8], a * ss(.28, .46, nz(1.5, 31) + .06))
def tires():
    a = np.zeros((R, R), np.float32)
    for c in (.22, .78):
        x = (X - c - .02 * np.sin(Y * 5)) / .09; t = ((Y * 46 + np.abs(x) * 1.4) % 1 < .55) & (np.abs(x) < 1); a = np.maximum(a, t * ss(1, .8, np.abs(x)))
    return lay([.05, .045, .04], cv2.GaussianBlur(a, (0, 0), 1.2) * ss(.25, .6, nz(2, 5)) * .6 * ss(0, .12, Y) * ss(0, .12, 1 - Y))
def soft(col, seed, lo, hi, amt, beta=2.2, var=.25):
    n = nz(beta, seed); a = ss(1.0, .25, RAD + (n - .5) * 1.1) * ss(lo, hi, n + .1); g = nz(1.6, seed + 9); return lay([c * (1 - var + 2 * var * g) for c in col], a * amt)
def bullets(seed):
    r = np.random.default_rng(seed); im = np.zeros((R, R, 4), np.float32); im[..., :3] = .5
    for _ in range(9):
        cx, cy = r.uniform(.15, .85, 2); q = r.uniform(.010, .017); d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) + (nz(2, r.integers(999)) - .5) * .02; chip = ss(q * 4.4, q * 1.6, d); hole = ss(q * 1.5, q * .8, d)
        c = np.dstack([.62 - .58 * hole, .6 - .56 * hole, .56 - .52 * hole]); a = np.maximum(chip * .85, hole); im[..., :3] = np.where(a[..., None] > im[..., 3:], c, im[..., :3]); im[..., 3] = np.maximum(im[..., 3], a)
    return im
def scorch():
    n = nz(1.8, 21); th = np.arctan2(V, U); ray = .5 + .5 * np.sin(th * 23 + n * 9) * np.sin(th * 11); a = ss(1.0, .1, RAD * (1.0 + .28 * (ray - .5)) + (n - .5) * .5); return lay([.03, .028, .026], a * .92)
def poster(seed, bg, fg, head, sub):
    im = Image.new('RGB', (R, R), bg); d = ImageDraw.Draw(im); f1 = ImageFont.truetype(f'{FD}/BigShoulders-Black.ttf', 150); f2 = ImageFont.truetype(f'{FD}/BarlowCondensed-SemiBold.ttf', 25)
    d.polygon([(R * .5, 70), (R * .8, 250), (R * .2, 250)], fill=fg); d.rectangle((R * .3, 250, R * .7, 275), fill=fg); d.ellipse((R * .42, 135, R * .58, 217), fill=bg)
    b = f1.getbbox(head); d.text(((R - b[2]) / 2, 268), head, font=f1, fill=fg); b = f2.getbbox(sub); d.text(((R - b[2]) / 2, 440), sub, font=f2, fill=fg)
    c = np.asarray(im, np.float32) / 255; m = ((X > .12) & (X < .88)).astype(np.float32); t = nz(1.7, seed); m *= ss(.18, .24, t + .5 * np.minimum(np.minimum(X - .12, .88 - X), np.minimum(Y, 1 - Y)) + .02); c = c * (.62 + .5 * nz(2, seed + 1))[..., None]
    return np.dstack([c, cv2.GaussianBlur(m, (0, 0), .8)]).astype(np.float32)
def graffiti(seed, col, word):
    im = Image.new('L', (R, R), 0); d = ImageDraw.Draw(im); f = ImageFont.truetype(f'{FD}/PermanentMarker-Regular.ttf', 190 if len(word) < 5 else 100); b = f.getbbox(word); d.text(((R - b[2]) / 2, (R - b[3]) / 2 - 20), word, font=f, fill=255); im = im.rotate(8, resample=Image.BICUBIC); a = np.asarray(im, np.float32) / 255
    r = np.random.default_rng(seed); out = cv2.GaussianBlur(a, (0, 0), 9) * .35
    ys, xs = np.where(a > .5)
    for _ in range(16):
        i = r.integers(len(ys)); L = r.integers(20, 130); y0, x0 = ys[i], xs[i]; a[y0:min(R, y0 + L), max(0, x0 - 1):x0 + 2] = np.maximum(a[y0:min(R, y0 + L), max(0, x0 - 1):x0 + 2], .8)
    return lay(col, np.maximum(cv2.GaussianBlur(a, (0, 0), 1.0) * .92, out))
def scatter(seed, col, n, sz):
    im = Image.new('RGBA', (R, R), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = np.random.default_rng(seed)
    for _ in range(n):
        q = r.normal(.5, .19, 2) * R; s = r.uniform(*sz); a = np.sort(r.uniform(0, 6.283, r.integers(4, 7))); k = r.uniform(.55, 1.15); c = tuple(int(255 * min(1, v * k)) for v in col); p = [(q[0] + math.cos(t) * s, q[1] + math.sin(t) * s * .8) for t in a]
        d.polygon([(x + 2, y + 3) for x, y in p], fill=(10, 9, 8, 120)); d.polygon(p, fill=c + (255,))
    return np.asarray(im, np.float32) / 255
def emblem(kind):
    im = Image.new('L', (R * 2, R * 2), 0); d = ImageDraw.Draw(im); S = R * 2; c = S / 2
    if kind == 0:  # vanguard: chevroned shield
        d.polygon([(c, S * .07), (S * .86, S * .2), (S * .8, S * .66), (c, S * .94), (S * .2, S * .66), (S * .14, S * .2)], fill=255); d.polygon([(c, S * .13), (S * .8, S * .245), (S * .745, S * .63), (c, S * .87), (S * .255, S * .63), (S * .2, S * .245)], fill=0)
        for i in range(3): y = S * (.34 + i * .14); d.polygon([(S * .29, y + S * .1), (c, y), (S * .71, y + S * .1), (S * .71, y + S * .17), (c, y + S * .07), (S * .29, y + S * .17)], fill=255)
    else:  # crimson: broken sun
        for i in range(12):
            a = i * math.pi / 6; d.polygon([(c + math.cos(a - .1) * S * .27, c + math.sin(a - .1) * S * .27), (c + math.cos(a) * S * .46, c + math.sin(a) * S * .46), (c + math.cos(a + .1) * S * .27, c + math.sin(a + .1) * S * .27)], fill=255)
        d.ellipse((c - S * .24, c - S * .24, c + S * .24, c + S * .24), fill=255); d.polygon([(c - S * .1, c - S * .17), (c + S * .17, c), (c - S * .1, c + S * .17)], fill=0)
    a = np.asarray(im.resize((R, R), Image.LANCZOS), np.float32) / 255; return a
W = [.86, .85, .82]; YL = [.84, .6, .08]
def decals():
    v, c = emblem(0), emblem(1); wn = ss(.24, .42, nz(1.5, 77) + .08)
    return {
     'leak_rust': streaks(1, 13, [.24, .10, .04]), 'leak_dark': streaks(5, 18, [.05, .045, .04], (3, 20)), 'leak_soft': streaks(9, 8, [.12, .10, .08], (20, 60)), 'crack1': crack(2), 'crack2': crack(14, 3), 'oil': soft([.02, .018, .016], 40, .3, .5, .95, 2.4, .1), 'dirt': soft([.17, .13, .09], 44, .3, .62, .75), 'bullets': bullets(3), 'scorch': scorch(),
     'arrow': arrow(), 'hazard': hazard(), 'line_w': line(W, 12), 'line_y': line(YL, 13), 'A': text([('A', 430)], W, .42, seed=21, box=True), 'B': text([('B', 430)], W, .42, seed=22, box=True), 'C': text([('C', 430)], W, .42, seed=23, box=True),
     'restricted': text([('RESTRICTED', 96), ('AREA', 180), ('AUTHORIZED ONLY', 58)], [.62, .07, .05], .36, box=True, seed=24), 'sector': text([('SECTOR', 130), ('04', 270)], W, .44, seed=25), 'danger': text([('DANGER', 142), ('HIGH VOLTAGE', 74)], [.78, .55, .05], .36, box=True, seed=26), 'heli': heli(), 'tires': tires(),
     'sand': soft([.60, .44, .28], 50, .22, .5, .95, 2.0, .12), 'puddle': soft([.05, .05, .05], 54, .38, .46, 1.0, 2.6, .05), 'poster1': poster(60, (196, 186, 160), (150, 28, 22), 'STAND', 'HOLD THE LINE  -  VANGUARD CORPS'), 'poster2': poster(64, (28, 42, 56), (222, 214, 196), 'WATCH', 'REPORT WHAT YOU SEE  -  SECTOR 9'), 'graf1': graffiti(70, [.55, .05, .05], 'NO GODS'), 'graf2': graffiti(72, [.06, .12, .3], 'RUN'), 'gravel': scatter(80, (.42, .39, .35), 420, (2, 11)), 'paper': scatter(82, (.8, .78, .72), 26, (10, 26)), 'moss': soft([.10, .13, .04], 84, .34, .56, .8, 1.9, .3), 'snow': soft([.88, .90, .95], 86, .26, .46, 1.0, 2.0, .05),
     'vanguard': lay(W, v * wn), 'crimson': lay([.62, .08, .06], c * wn),
    }
def cutouts():
    out = {}
    d1, d2 = ((X + Y) * 8) % 1, ((X - Y) * 8) % 1; k = np.minimum(np.abs(d1 - .5), np.abs(d2 - .5)); a = ss(.085, .035, k); sh = .52 + .3 * ss(.08, 0, k); out['chainlink'] = lay([sh, sh, sh * 1.02], a)
    e = 15; gx = np.minimum((X * e) % 1, 1 - (X * e) % 1); gy = np.minimum((Y * e) % 1, 1 - (Y * e) % 1); mm = ss(.075, .03, np.minimum(gx, gy)); sh2 = .55 + .25 * ss(.07, 0, np.minimum(gx, gy)); weld = lay([sh2, sh2 * .98, sh2 * .93], mm)
    im = Image.new('L', (R * 2, R * 2), 0); d = ImageDraw.Draw(im)
    for i in range(-1, 4): x = i * R * 2 / 3; d.ellipse((x - 330 + 170, 130, x + 330 + 170, 900), outline=255, width=13)
    d.line((0, 520, R * 2, 520), fill=255, width=9)
    for i in range(110):
        t = i / 110 * 6.283 * 1; 
        for q in range(-1, 4): x, y = q * R * 2 / 3 + 170 + 330 * math.cos(t), 515 + 385 * math.sin(t); an = t + .8; d.line((x - 24 * math.cos(an), y - 24 * math.sin(an), x + 24 * math.cos(an), y + 24 * math.sin(an)), fill=255, width=6) if i % 3 == 0 else None
    a = np.asarray(im.resize((R, R), Image.LANCZOS), np.float32) / 255; g = .55 + .2 * nz(1.2, 3); out['razor'] = lay([g, g, g], a * 1.2)
    def net(seed, cols):
        r = np.random.default_rng(seed); im = Image.new('RGBA', (R * 2, R * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for i in range(0, 33): p = i * 64; d.line((p, 0, p, R * 2), fill=(40, 38, 30, 255), width=4); d.line((0, p, R * 2, p), fill=(40, 38, 30, 255), width=4)
        for _ in range(1500):
            x, y = r.uniform(-20, R * 2 + 20, 2); s = r.uniform(14, 46); c = cols[r.integers(len(cols))]; kk = r.uniform(.7, 1.15); a0 = r.uniform(0, 6.28); pts = [(x + math.cos(a0 + t) * s * r.uniform(.45, 1), y + math.sin(a0 + t) * s * r.uniform(.3, .7)) for t in np.linspace(0, 5.6, 6)]; col = tuple(int(min(255, v * kk)) for v in c) + (255,)
            for ox in (-R * 2, 0, R * 2):
                for oy in (-R * 2, 0, R * 2):
                    if -60 < x + ox < R * 2 + 60 and -60 < y + oy < R * 2 + 60: d.polygon([(p + ox, q + oy) for p, q in pts], fill=col)
        return np.asarray(im.resize((R, R), Image.LANCZOS), np.float32) / 255
    out['camonet'] = net(5, [(150, 126, 88), (122, 102, 70), (172, 148, 108), (98, 84, 58), (84, 82, 56)]); out['camonet_snow'] = net(6, [(214, 218, 224), (190, 196, 204), (150, 156, 164), (232, 234, 238)]); out['camonet_green'] = net(8, [(74, 82, 48), (58, 64, 38), (96, 98, 62), (46, 50, 32), (104, 90, 62)])
    def tuft(seed, n, cols, h=(.35, .95), lean=.35, w=(3, 7)):
        S = R * 2; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = np.random.default_rng(seed)
        for _ in range(n):
            x0 = S * r.normal(.5, .13); L = r.uniform(*h) * S; ln = (x0 / S - .5) * 1.5 + r.normal(0, lean); wd = r.uniform(*w); c = np.array(cols[r.integers(len(cols))]) * r.uniform(.7, 1.15); P = []
            for t in np.linspace(0, 1, 9): P.append((x0 + ln * L * t * t * .7, S - 2 - L * t * (1 - .18 * abs(ln) * t), wd * (1 - t) ** .7 + .4))
            for (x, y, q), (x2, y2, q2) in zip(P[:-1], P[1:]): kk = .5 + .5 * (S - y) / L; d.polygon([(x - q, y), (x + q, y), (x2 + q2, y2), (x2 - q2, y2)], fill=tuple(int(min(255, v * kk)) for v in c) + (255,))
        return np.asarray(im.resize((R, R), Image.LANCZOS), np.float32) / 255
    out['grass_dry'] = tuft(11, 170, [(176, 146, 92), (150, 122, 74), (196, 168, 112), (120, 100, 62)]); out['grass_green'] = tuft(12, 210, [(92, 112, 48), (74, 94, 40), (118, 130, 62), (142, 138, 76)]); out['reeds'] = tuft(13, 60, [(150, 128, 82), (128, 112, 70), (104, 104, 60)], (.6, 1.0), .16, (4, 8)); out['weldmesh'] = weld
    out['pine'] = conifer(31); out['pine_snow'] = conifer(33, 1.0); out['leaves'] = canopy(41, [(92, 112, 52), (74, 96, 42), (112, 128, 62), (66, 84, 40)]); out['leaves_dry'] = canopy(43, [(140, 112, 58), (120, 92, 48), (156, 130, 72), (98, 84, 48)])
    return out
def conifer(seed, snow=0.0):
    from PIL import Image, ImageDraw
    g = np.random.default_rng(seed); S = R * 3; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); cx = S / 2; d.polygon([(cx - S * .013, S), (cx + S * .013, S), (cx + S * .003, S * .04), (cx - S * .003, S * .04)], fill=(58, 44, 33, 255)); br = []
    for i in range(120): t = g.random() ** .8; br.append((t, g.choice([-1, 1]), g.uniform(.45, 1.12), g.uniform(.10, .55)))
    for t, sg, ls, dr in sorted(br):
        y = S * (.03 + .90 * t) + g.uniform(-1, 1) * S * .012; L = S * (.025 + .43 * t ** .85) * ls; dy = L * dr; m = int(14 + 60 * L / (S * .45)); shade = g.uniform(.62, 1.15); pts = [(cx + sg * L * u, y + dy * u ** 1.5 + S * .004 * math.sin(u * 9 + seed)) for u in np.linspace(0, 1, m)]; d.line(pts, fill=(50, 40, 30, 255), width=max(2, int(S * .0035)))
        for j, (bx, by) in enumerate(pts):
            u = j / m; ln = S * (.020 + .016 * t) * (1.25 - .75 * u)
            for q in range(3):
                a = g.uniform(.2, 2.94) if q else g.uniform(-.4, .4) + (0 if sg > 0 else math.pi); c = np.array([(40, 62, 36), (52, 78, 44), (33, 52, 33), (64, 88, 50)][int(g.integers(4))]) * shade; d.line([(bx, by), (bx + math.cos(a) * ln, by + abs(math.sin(a)) * ln * .9)], fill=tuple(int(v) for v in c) + (255,), width=max(2, int(S * .004)))
        if snow > 0:
            for bx, by in pts[int(m * .15):]:
                if g.random() < .62 * snow: r = S * (.004 + .006 * t) * g.uniform(.5, 1.5); q = int(g.integers(206, 248)); d.ellipse([bx - r * 1.9, by - r * 1.3, bx + r * 1.9, by + r * .5], fill=(q - 8, q - 3, q + 4, 255))
    return np.asarray(im.resize((R, R), Image.LANCZOS)).astype(np.float32) / 255
def canopy(seed, cols):
    from PIL import Image, ImageDraw
    g = np.random.default_rng(seed); S = R * 3; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); blobs = [(.5, .42, .27)] + [(.5 + math.cos(a) * r, .43 + math.sin(a) * r * .8, g.uniform(.12, .20)) for a, r in zip(g.uniform(0, 6.283, 13), g.uniform(.14, .29, 13))]
    for bx, by, r in blobs[1:]: d.line([(S / 2, S * .99), (S * (.5 + (bx - .5) * .35), S * .74), (S * bx, S * by)], fill=(66, 51, 38, 255), width=int(S * .007))
    pts = []
    for bx, by, r in blobs:
        for _ in range(int(9000 * r * r) + 40): a, q = g.uniform(0, 6.283), math.sqrt(g.random()) * r; pts.append((bx + math.cos(a) * q, by + math.sin(a) * q, (by - r * .5) + math.sin(a) * q))
    g.shuffle(pts)
    for x, y, hh in pts:
        x, y = x * S, y * S; q = S * g.uniform(.008, .016); c = np.array(cols[int(g.integers(len(cols)))]) * np.clip(1.25 - .95 * (y / S) + g.uniform(-.12, .12), .45, 1.35); b = g.uniform(0, 3.1); p = [(x + math.cos(b + t) * q * (1 if k % 2 == 0 else .55), y + math.sin(b + t) * q * (1 if k % 2 == 0 else .55)) for k, t in enumerate(np.linspace(0, 6.283, 7)[:-1])]; d.polygon(p, fill=tuple(int(v) for v in np.clip(c, 0, 255)) + (255,))
    return np.asarray(im.resize((R, R), Image.LANCZOS)).astype(np.float32) / 255
def write(d, base, res):
    n = len(d); c, r = grid(n); im = np.zeros((r * R, c * R, 4), np.uint8)
    for i, a in enumerate(d.values()):
        a = a.copy(); m = a[..., 3] > .02
        if a[..., :3][m].size and not m.all():  # bleed colour under transparent texels
            bl = cv2.GaussianBlur(a[..., :3] * a[..., 3:], (0, 0), 6); bw = cv2.GaussianBlur(a[..., 3], (0, 0), 6)[..., None]; fill = np.where(bw > .001, bl / np.maximum(bw, .001), a[..., :3][m].mean(0)); a[..., :3] = np.where(a[..., 3:] > .5, a[..., :3], fill)
        im[(i // c) * R:(i // c + 1) * R, (i % c) * R:(i % c + 1) * R] = np.clip(a, 0, 1) * 255 + .5
    cv2.imwrite(base, cv2.cvtColor(im, cv2.COLOR_RGBA2BGRA)); import_array(base, res, c, r); return list(d)
DECALS = ['leak_rust', 'leak_dark', 'leak_soft', 'crack1', 'crack2', 'oil', 'dirt', 'bullets', 'scorch', 'arrow', 'hazard', 'line_w', 'line_y', 'A', 'B', 'C', 'restricted', 'sector', 'danger', 'heli', 'tires', 'sand', 'puddle', 'poster1', 'poster2', 'graf1', 'graf2', 'gravel', 'paper', 'moss', 'snow', 'vanguard', 'crimson']
LEAF = ['chainlink', 'razor', 'camonet', 'camonet_snow', 'camonet_green', 'grass_dry', 'grass_green', 'reeds', 'weldmesh', 'pine', 'pine_snow', 'leaves', 'leaves_dry']
if __name__ == '__main__':
    g = GAME; os.makedirs(f'{g}/world/tex', exist_ok=True); d = decals(); l = cutouts(); assert list(d) == DECALS, [a for a in d if a not in DECALS]
    write(d, f'{g}/world/tex/decals.png', 'world/tex/decals.png'); assert list(l) == LEAF; write(l, f'{g}/world/tex/cutouts.png', 'world/tex/cutouts.png')
