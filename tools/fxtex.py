"""Particle atlas (4x4 cells of 256) and small utility textures."""
import numpy as np, cv2, os
from decals import ss
import texarray as TA
from paths import GAME
C = 256; Y, X = np.mgrid[0:C, 0:C].astype(np.float32) / (C - 1) * 2 - 1; r = np.sqrt(X * X + Y * Y); th = np.arctan2(Y, X)
def nz(seed, beta=2.0): g = np.random.default_rng(seed); f = np.fft.fft2(g.normal(size=(C, C))); k = np.hypot(*np.meshgrid(np.fft.fftfreq(C), np.fft.fftfreq(C))); k[0, 0] = 1; a = np.real(np.fft.ifft2(f / k ** (beta / 2))); a = (a - a.mean()) / (a.std() * 5) + .5; return np.clip(a, 0, 1).astype(np.float32)
def smoke(s, sharp=1.0): n = nz(s, 2.6); m = nz(s + 1, 1.7); d = ss(1.0, .15, r + (n - .5) * 1.0); a = np.clip(d * (.35 + .95 * m) * sharp, 0, 1) * ss(1, .82, r); l = np.clip(.62 + .5 * (np.roll(n, 6, 0) - np.roll(n, -6, 0)) * 6 - .22 * Y + .2 * (m - .5), 0, 1); return l, a
def fire(s): n = nz(s, 2.1); a = ss(.95, .1, r + (n - .5) * 1.25); return np.clip(a * 1.2, 0, 1), a
def flash(s): g = np.random.default_rng(s); a = np.zeros_like(r)
def star(s, k=5):
    g = np.random.default_rng(s); a = np.exp(-(r / .20) ** 2) * 1.2
    for i in range(k): t = 2 * np.pi * i / k + g.uniform(-.3, .3); d = np.abs(np.angle(np.exp(1j * (th - t)))); L = g.uniform(.65, .98); a += np.exp(-(d * r / .055) ** 2) * ss(L, L * .15, r) * (d < 1.4) * 1.1
    a += np.exp(-(r / .45) ** 2) * .35 * (nz(s + 3) + .3); return np.clip(a, 0, 1), np.clip(a, 0, 1) * ss(1, .9, r)
def chip(s): g = np.random.default_rng(s); im = np.zeros((C, C), np.float32); n = 6; t = np.sort(g.uniform(0, 6.28, n)); p = np.stack([np.cos(t), np.sin(t)], 1) * g.uniform(.45, .9, (n, 1)); cv2.fillPoly(im, [((p * .5 + .5) * C).astype(np.int32)], 1.0, cv2.LINE_AA); return np.clip(.45 + .5 * (-.6 * X - .8 * Y) + .3 * (nz(s) - .5), 0, 1), im
def spark(): a = np.exp(-(X / .10) ** 2) * ss(1, .2, np.abs(Y)); return np.ones_like(a), a
def ring(): a = np.exp(-((r - .8) / .06) ** 2) * (.5 + nz(77)); return np.ones_like(a), np.clip(a, 0, 1)
def drop(s): n = nz(s, 1.9); a = ss(.8, .2, r + (n - .5) * 1.5); return np.clip(.5 + .3 * (n - .5), 0, 1), a
def glow(): a = np.exp(-(r / .38) ** 2) * ss(1, .7, r); return a, a
cells = [smoke(1), smoke(5), smoke(9), smoke(13), fire(21), fire(25), fire(29), star(31), star(35, 6), star(39, 4), chip(41), chip(43), spark(), ring(), drop(47), glow()]
im = np.zeros((1024, 1024, 2), np.float32)
for i, (l, a) in enumerate(cells): y, x = i // 4 * C, i % 4 * C; im[y:y + C, x:x + C, 0] = l; im[y:y + C, x:x + C, 1] = a
g = GAME + '/fx'; os.makedirs(g, exist_ok=True); o = np.dstack([im[..., 0]] * 3 + [im[..., 1]]); cv2.imwrite(f'{g}/atlas.png', (np.clip(o, 0, 1) * 255).astype(np.uint8)); TA.import_tex(f'{g}/atlas.png', 'fx/atlas.png', mode=4, mip=True)
# bullet holes: concrete, metal, wood, soft (2x2 of 128)
q = np.zeros((256, 256, 4), np.float32); c = 128; y, x = np.mgrid[0:c, 0:c].astype(np.float32) / (c - 1) * 2 - 1; R = np.hypot(x, y); T = np.arctan2(y, x)
def hole(i, col, rim, hr, cr, jag): g = np.random.default_rng(i); w = sum(np.sin(T * k + g.uniform(0, 6.3)) * g.uniform(.3, 1) / k for k in range(2, 9)) * jag; h = ss(hr * 1.25, hr * .8, R + w * .04); cc = ss(cr, cr * .55, R + w * .22); a = np.maximum(h, cc * .85); rgb = np.array(rim)[None, None] * (1 - h[..., None]) * (.8 + .4 * ss(-.4, .4, -x - y)[..., None]) + np.array(col)[None, None] * h[..., None]; return np.dstack([rgb, a])
for i, (col, rim, hr, cr, jg) in enumerate((((.03, .03, .03), (.62, .60, .56), .16, .62, 1.0), ((.02, .02, .02), (.75, .76, .78), .17, .34, .25), ((.03, .02, .015), (.70, .54, .36), .15, .44, 1.5), ((.05, .045, .04), (.30, .26, .20), .16, .50, 1.1))): q[i // 2 * c:(i // 2 + 1) * c, i % 2 * c:(i % 2 + 1) * c] = hole(i, col, rim, hr, cr, jg)
cv2.imwrite(f'{g}/holes.png', (np.clip(q[..., [2, 1, 0, 3]], 0, 1) * 255).astype(np.uint8)); TA.import_tex(f'{g}/holes.png', 'fx/holes.png', mode=4, mip=True)
