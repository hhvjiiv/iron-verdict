"""Synthesised loops and one shots for aircraft, wind, storm and incoming fire."""
import numpy as np, soundfile as sf, os
from scipy.signal import butter, sosfilt
from paths import GAME
SR = 44100; G = GAME + '/audio'; rng = np.random.default_rng(5)
def bp(x, lo, hi, o=2): s = butter(o, [lo / (SR / 2), hi / (SR / 2)], 'band', output='sos'); return sosfilt(s, x)
def lp(x, f, o=2): return sosfilt(butter(o, f / (SR / 2), 'low', output='sos'), x)
def loop(x, f=.4): n = int(SR * f); a = np.linspace(0, 1, n); y = x[:-n].copy(); y[:n] = y[:n] * np.sqrt(a) + x[-n:] * np.sqrt(1 - a); return y
def out(n, x, pk=.9):
    x = x / np.max(np.abs(x)) * pk; p = f'{G}/{n}.ogg'
    with sf.SoundFile(p, 'w', SR, 1, format='OGG', subtype='VORBIS') as f:
        for i in range(0, len(x), 16384): f.write(x[i:i + 16384].astype(np.float32))
t = np.arange(int(SR * 4.4)) / SR; N = rng.normal(size=len(t))
am = np.maximum(0, np.sin(2 * np.pi * 9.1 * t)) ** 3; out('amb/rotor', (lambda n: (lp(rng.normal(size=n), 260) * 5 + bp(rng.normal(size=n), 300, 1500) * .7) * np.exp(-np.linspace(0, 6, n)) * np.minimum(1, np.linspace(0, 40, n)))(int(SR * .34)))
eng = sum(np.sin(2 * np.pi * f * t + p) / (i + 1) for i, (f, p) in enumerate(((51, 0), (68.3, 1), (102, 2), (137, .4), (204, 1.7)))); out('amb/plane', loop(eng * (.8 + .2 * np.sin(2 * np.pi * 1.7 * t)) * .5 + bp(N, 80, 900) * 1.4 + bp(N, 900, 3500) * .25))
g = 1 + .45 * np.sin(2 * np.pi * .23 * t) + .25 * np.sin(2 * np.pi * .71 * t + 1); out('amb/wind', loop(bp(N, 200, 1300) * g + bp(N, 1300, 5200) * .35 * g)); out('amb/storm', loop(bp(N, 60, 500) * g * 1.6 + bp(N, 2400, 7000) * (.12 + .12 * np.maximum(0, np.sin(2 * np.pi * 3.3 * t)) ** 8), .4))
n = int(SR * 2.4); u = np.linspace(0, 1, n); f = 1500 - 950 * u ** 1.6; out('boom/whistle', (np.sin(2 * np.pi * np.cumsum(f) / SR) * .5 + bp(rng.normal(size=n), 700, 3000) * .5) * u ** 1.8 * np.minimum(1, (1 - u) * 30))
e = sum(np.sin(2 * np.pi * 38 * k * t + k) / k ** .8 for k in range(1, 9)); out('amb/engine', loop(np.tanh(e * 1.2) * .7 + bp(N, 100, 1200) * .5))
print('ok')
