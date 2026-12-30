"""Sound bank builder. Slices CC0 recordings and synthesises the rest. Output: game/audio/*.ogg"""
import numpy as np, soundfile as sf, os, sys, glob, math
from scipy import signal as sg
from paths import GAME, source
R = source('sounds', 'Unpack the OpenGameArt packs listed in docs/CREDITS.md there') + '/'; LIB = R + 'x/firearm/Prepared SFX Library/'; OUT = GAME + '/audio/'; SR = 44100; os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(3)
def rd(p):
    x, r = sf.read(p, always_2d=True); x = x.mean(1).astype(np.float64)
    return sg.resample_poly(x, SR, r) if r != SR else x
def bp(x, lo=None, hi=None, o=2):
    if lo: x = sg.sosfilt(sg.butter(o, lo, 'hp', fs=SR, output='sos'), x)
    if hi: x = sg.sosfilt(sg.butter(o, min(hi, SR * .49), 'lp', fs=SR, output='sos'), x)
    return x
def peak(x, v=.95): return x * (v / max(1e-9, np.abs(x).max()))
def fade(x, a=.001, b=.05): n, m = min(int(a * SR), len(x)), min(int(b * SR), len(x)); x = x.copy(); x[:n] *= np.linspace(0, 1, n) if n else 1; x[-m:] *= np.linspace(1, 0, m) ** 1.5; return x
def sat(x, k=2.0): return np.tanh(x * k) / math.tanh(k)
def wr(p, x):
    with sf.SoundFile(p, 'w', SR, 1 if x.ndim == 1 else x.shape[1], format='OGG', subtype='VORBIS') as f:
        for i in range(0, len(x), 8192): f.write(x[i:i + 8192])
def save(n, x, q=.95, sub=''): x = np.asarray(x); os.makedirs(os.path.dirname(OUT + n) or OUT, exist_ok=True); wr(OUT + n + '.ogg', (x * (q / max(1e-9, np.abs(x).max())) if q else x).astype(np.float32))
def env(n, a, d, p=1.0): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-5)) * np.exp(-np.maximum(0, t - a) / d) ** p
def noise(n): return rng.normal(size=n)
def onsets(x, gap=.3, th=.3):
    h = SR // 200; e = np.array([np.abs(x[i:i + h]).max() for i in range(0, len(x) - h, h)]); r = []; last = -10
    for i in range(1, len(e)):
        if e[i] > th * e.max() and e[i] > 1.9 * e[max(0, i - 3):i].mean() + .01 and (i - last) * h > gap * SR: j = i * h; k = max(0, j - h); q = k + int(np.argmax(np.abs(x[k:j + h]) > .25 * e[i])); r.append((q, e[i])); last = i
    return r
def shots(gun, want=3, L=1.0):
    c = []
    for f in sorted(glob.glob(LIB + gun + '/*.wav')):
        x = rd(f); o = onsets(x)
        for i, (p, a) in enumerate(o):
            nx = o[i + 1][0] if i + 1 < len(o) else len(x); room = (nx - p) / SR
            if room > .32: c.append((min(room, L) + a, p, nx, x))
    c.sort(key=lambda q: -q[0]); r = []
    for _, p, nx, x in c[:want]: s = x[max(0, p - int(.002 * SR)):min(nx - int(.01 * SR), p + int(L * SR))]; r.append(s)
    return r
def gunshot(src, low=70, lowamt=.7, crack=1.0, L=.62, pitch=1.0, drive=1.8, hp=45):
    s = src
    if pitch != 1: s = sg.resample(s, int(len(s) / pitch))
    n = int(L * SR); s = np.pad(s, (0, max(0, n - len(s))))[:n]; s = bp(s, hp); s = peak(s); t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (low * t + low * 1.5 * .035 * (1 - np.exp(-t / .035)))) * np.exp(-t / .075) * np.minimum(1, t / .0012); cr = bp(noise(n), 2600) * np.exp(-t / .007) + bp(noise(n), 900, 5200) * np.exp(-t / .028) * .5
    x = s * (.35 + .65 * np.exp(-t / .20)) * 1.0 + thump * lowamt + peak(cr) * .34 * crack; return fade(sat(peak(x), drive), .0005, .16)
GUNS = {'raven': ('AR-15', 78, .62, 1.0, 1.0), 'volk': ('AK-47', 62, .85, .8, .97), 'talon': ('SKS', 58, .95, .9, 1.0), 'kestrel': ('AR-15', 84, .55, 1.1, 1.07), 'viper': ('Carl Gustav M45', 96, .5, .8, 1.03), 'wasp': ('1911', 74, .75, .55, .95), 'hornet': ('PPSh', 104, .42, 1.0, 1.10), 'longbow': ('Tikka', 44, 1.15, 1.2, .90), 'huntsman': ('Mosin Nagant', 50, 1.0, 1.1, .98), 'sentinel': ('Savage 10 .300 Blackout', 60, .9, 1.0, 1.0), 'strelok': ('Arisaka', 54, .95, 1.0, 1.0),
        'breacher': ('Mossberg', 48, 1.15, .7, .94), 'hammer': ('Nova', 56, 1.0, .7, 1.03), 'rampart': ('AR-15', 66, .85, .8, .92), 'bulwark': ('AK-47', 56, .95, .7, .92), 'warden': ('Walther PPQ', 98, .5, .9, 1.0), 'stinger': ('Bersa', 110, .42, 1.0, 1.08), 'judge': ('Model 1894', 60, .95, 1.0, .97)}
def guns():
    for n, (g, lo, la, cr, pt) in GUNS.items():
        s = shots(g, 5 if n in ('kestrel', 'rampart', 'bulwark') else 3); s = s[2:5] if len(s) > 4 else s
        for i in range(3): x = gunshot(s[i % len(s)], lo, la, cr, pitch=pt * (1 + (i - 1) * .012)); save(f'gun/{n}_{i}', x)
        x = s[0]; m = int(.30 * SR); y = np.pad(x, (0, max(0, m - len(x))))[:m]; t = np.arange(m) / SR; y = bp(peak(y), 180, 2100) * np.exp(-t / .05) + bp(noise(m), 700, 3400) * np.exp(-t / .032) * .22 + bp(noise(m), 3500) * np.exp(-t / .004) * .3; save(f'gun/{n}_sup', fade(sat(peak(y), 1.4), .0005, .1), .8)
    # tails: the decay of the recordings after the direct sound
    for n, g, L in (('rifle', 'AR-15', 1.5), ('heavy', 'Mosin Nagant', 2.2), ('pistol', 'Walther PPQ', 1.2), ('shotgun', 'Mossberg', 1.7)):
        s = shots(g, 1, L)[0]; t = np.arange(len(s)) / SR; y = bp(s, 90, 3800) * np.minimum(1, np.maximum(0, t - .06) / .09); y = y * (1 + 2.2 * t); save(f'gun/tail_{n}', fade(peak(y), .001, .5), .6)
    n = int(.75 * SR); t = np.arange(n) / SR; ir = noise(n) * np.exp(-t / .13); 
    for d, a in ((.011, .8), (.019, .7), (.027, .55), (.041, .45)): ir[int(d * SR)] += a * 14
    for nm, g in (('rifle', 'AR-15'), ('heavy', 'Mosin Nagant'), ('pistol', 'Walther PPQ'), ('shotgun', 'Mossberg')): s = shots(g, 1, .3)[0]; y = sg.fftconvolve(bp(s, 140, 5200), bp(ir, 160, 5000))[:n]; save(f'gun/tail_{nm}_in', fade(peak(y), .001, .25), .7)
def cut(x, p, L): return x[max(0, p - 60):p + int(L * SR)]
def mech():
    W = {k: rd(R + v) for k, v in dict(a='assaultriflereload1_0.wav', g='gunreload1.wav', sc='shotguncock_0.wav', c1='clipload1.wav', c2='clipload2.wav', sb='singlebullet1.wav', r='reload.wav', lk='gun_reload_lock_or_click_sound.mp3', e2='equipmentclicks.wav', e3='equipment_clicks3.wav').items()}
    e2, e3 = onsets(W['e2'], .18, .22), onsets(W['e3'], .18, .22); print('clicks', len(e2), len(e3), {k: (round(len(v) / SR, 2), len(onsets(v, .08, .2))) for k, v in W.items()})
    pk = lambda x, o, i, L: fade(cut(x, o[i % len(o)][0], L), .0005, .05)
    save('mech/mag_out', pk(W['a'], onsets(W['a'], .08, .2), 0, .28), .8); o = onsets(W['a'], .08, .2); save('mech/mag_in', pk(W['a'], o, max(0, len(o) // 2), .30), .9); save('mech/bolt', fade(W['g'][:int(.6 * SR)], .0005, .1), .9); save('mech/pump', fade(W['sc'][:int(.75 * SR)], .0005, .1), .95); save('mech/mag_out_p', pk(W['c1'], onsets(W['c1'], .08, .2), 0, .25), .7); save('mech/mag_in_p', pk(W['c2'], onsets(W['c2'], .08, .2), 0, .25), .85); save('mech/shell', fade(W['sb'][:int(.35 * SR)], .0005, .06), .85); save('mech/slide', fade(W['r'][:int(.5 * SR)], .0005, .1), .85); save('mech/click', pk(W['e2'], e2, 0, .10), .6)
    for i in range(3): save(f'mech/handle_{i}', pk(W['e3'], e3, 1 + i, .22), .5)
    save('mech/mode', pk(W['e2'], e2, 2, .08), .6); save('mech/ads_in', fade(bp(pk(W['e3'], e3, 5, .16), 300), .001, .05), .28); n = int(.05 * SR); t = np.arange(n) / SR; save('mech/dry', fade(bp(noise(n), 1500, 7000) * np.exp(-t / .004) + np.sin(2 * np.pi * 1900 * t) * np.exp(-t / .008) * .4, .0002, .01), .6)
    for i in range(4):
        n = int(.42 * SR); t = np.arange(n) / SR; f = rng.uniform(3600, 5200); x = np.zeros(n)
        for k, d in enumerate((0, .09 + rng.uniform(0, .03), .16 + rng.uniform(0, .04), .21 + rng.uniform(0, .05))): j = int(d * SR); m = n - j; tt = np.arange(m) / SR; x[j:] += (.62 ** k) * (np.sin(2 * np.pi * f * (1 + .02 * k) * tt) + .6 * np.sin(2 * np.pi * f * 1.62 * tt) + .3 * np.sin(2 * np.pi * f * 2.41 * tt)) * np.exp(-tt / .035)
        save(f'mech/casing_{i}', fade(x, .0003, .06), .35)
    n = int(.22 * SR); t = np.arange(n) / SR; save('mech/swing', fade(bp(noise(n), 350, 2600) * np.sin(np.pi * np.minimum(1, t / .2)) ** 2, .01, .05), .5); n = int(.3 * SR); t = np.arange(n) / SR; save('mech/stab', fade(bp(noise(n), 150, 2400) * np.exp(-t / .045) + np.sin(2 * np.pi * 95 * t) * np.exp(-t / .06), .0005, .06), .8); save('mech/pin', pk(W['e2'], e2, 4, .2), .6)
    n = int(.35 * SR); t = np.arange(n) / SR; save('mech/throw', fade(bp(noise(n), 250, 1900) * np.sin(np.pi * np.minimum(1, t / .3)) ** 2, .01, .05), .5)
def steps():
    def seq(files, name, k=5, L=.30, hp=60, hi=None, v=.7, th=.28):
        c = []
        for f in files:
            if not f.lower().endswith(('.wav', '.ogg', '.flac', '.mp3')): continue
            x = rd(f); o = onsets(x, .22, th) or [(int(np.argmax(np.abs(x) > .2 * np.abs(x).max())), np.abs(x).max())]; [c.append((a, fade(bp(cut(x, p, L), hp, hi), .001, .10))) for p, a in o]
        c.sort(key=lambda q: -q[0]); m = c[len(c) // 8:][:max(k, 1)] if len(c) > k + 2 else c
        for i in range(k): save(f'step/{name}_{i}', m[i % len(m)][1], v)
        return len(c)
    X = R + 'x/'; st = X + 'steps/'; g = lambda p: sorted(glob.glob(p, recursive=True)); r = {}
    r['concrete'] = seq([st + 'stone01.ogg'], 'concrete'); r['wood'] = seq(g(st + 'wood0*.ogg'), 'wood', v=.75); r['gravel'] = seq([st + 'gravel.ogg'], 'gravel'); r['dirt'] = seq([st + 'mud02.ogg'], 'dirt', hi=5200); r['grass'] = seq(g(st + 'leaves0*.ogg'), 'grass', v=.55); r['metal'] = seq(g(X + 'metalsteps/**/*.wav'), 'metal', v=.7); r['snow'] = seq(g(X + 'drysnow/**/*.*') + g(X + 'snow42/**/*.*')[:14], 'snow', L=.36, v=.7, th=.4)
    sand = g(X + 'fantozzi/**/*and*.ogg'); r['sand'] = seq(sand if sand else [st + 'mud02.ogg'], 'sand', hi=6000, v=.6); print('steps', r)
    for i in range(3): n = int(.32 * SR); t = np.arange(n) / SR; save(f'step/cloth_{i}', fade(bp(noise(n), 700, 4200) * (np.sin(np.pi * t / t[-1]) ** 2) * (.6 + .4 * np.sin(t * 60 + i)), .02, .08), .22)
    n = int(.35 * SR); t = np.arange(n) / SR; save('step/land', fade(np.sin(2 * np.pi * 70 * t) * np.exp(-t / .06) + bp(noise(n), 200, 2200) * np.exp(-t / .05) * .7, .0005, .08), .8); n = int(.9 * SR); t = np.arange(n) / SR; save('step/slide', fade(bp(noise(n), 300, 3800) * np.exp(-t / .35) * np.minimum(1, t / .05), .01, .2), .6)
def impacts():
    def syn(n, L, bands, ring=(), v=.8, dbl=0):
        for i in range(4):
            m = int(L * SR); t = np.arange(m) / SR; x = np.zeros(m)
            for lo, hi, d, a in bands: x += bp(noise(m), lo, hi) * np.exp(-t / (d * rng.uniform(.85, 1.2))) * a
            for f, d, a in ring: f = f * rng.uniform(.88, 1.14); x += np.sin(2 * np.pi * f * t) * np.exp(-t / d) * a
            if dbl: j = int(dbl * SR * rng.uniform(.8, 1.3)); x[j:] += bp(noise(m - j), 1500, 7000) * np.exp(-t[:m - j] / .05) * .22 * (rng.random(m - j) > .6)
            save(f'hit/{n}_{i}', fade(sat(peak(x), 1.5), .0003, .05), v)
    syn('concrete', .32, ((900, 6500, .012, 1.0), (250, 1400, .03, .7)), ((160, .03, .5),), dbl=.05); syn('metal', .5, ((1500, 9000, .008, .9), (400, 2500, .02, .4)), ((1450, .11, .5), (2380, .08, .4), (3910, .06, .3), (610, .09, .3))); syn('wood', .28, ((300, 2600, .016, 1.0),), ((290, .035, .8), (520, .025, .5)), dbl=.04); syn('dirt', .3, ((120, 1500, .035, 1.0), (1500, 5000, .02, .3)), ((85, .04, .6),), .7); syn('sand', .3, ((400, 5200, .045, 1.0),), ((90, .03, .4),), .6); syn('snow', .28, ((500, 3800, .04, 1.0),), (), .55); syn('flesh', .26, ((180, 1700, .022, 1.0),), ((120, .045, .9),), .8); syn('fabric', .22, ((300, 2300, .025, 1.0),), ((130, .03, .5),), .6); syn('rubber', .22, ((250, 1500, .02, 1.0),), ((170, .04, .8),), .6); syn('tile', .34, ((1800, 9500, .010, 1.0), (500, 2600, .02, .5)), ((2700, .04, .4), (3300, .03, .3)), dbl=.05)
    g = sorted(glob.glob(R + 'x/cc0_100v2/**/*glass*.ogg', recursive=True))[:4]
    for i, f in enumerate(g): save(f'hit/glass_{i}', fade(rd(f)[:int(.9 * SR)], .0005, .1), .7)
    for i in range(3): m = int(.34 * SR); t = np.arange(m) / SR; f = rng.uniform(2200, 3400) - 2600 * t; save(f'hit/ricochet_{i}', fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .1) * .7 + bp(noise(m), 1500, 6000) * np.exp(-t / .03) * .5, .001, .1), .5)
    for i in range(4): m = int(.16 * SR); t = np.arange(m) / SR; c = rng.uniform(.045, .07); save(f'hit/whizz_{i}', fade(bp(noise(m), 1500 + 400 * i, 7000) * np.exp(-((t - c) / .018) ** 2) + np.sign(np.sin(2 * np.pi * 900 * t)) * np.exp(-((t - c) / .002) ** 2) * .6, .001, .03), .6)
    n = int(.12 * SR); t = np.arange(n) / SR; save('ui/hit', fade(bp(noise(n), 2500, 9000) * np.exp(-t / .006) + np.sin(2 * np.pi * 1250 * t) * np.exp(-t / .016) * .8, .0002, .03), .7); save('ui/hit_head', fade(np.sin(2 * np.pi * 2350 * t) * np.exp(-t / .035) + np.sin(2 * np.pi * 3525 * t) * np.exp(-t / .025) * .6 + bp(noise(n), 3000) * np.exp(-t / .004), .0002, .03), .8); save('ui/armor', fade(np.sin(2 * np.pi * 820 * t) * np.exp(-t / .02) + bp(noise(n), 1200, 6000) * np.exp(-t / .01), .0002, .03), .7)
    n = int(.42 * SR); t = np.arange(n) / SR; save('ui/kill', fade(np.sin(2 * np.pi * 98 * t) * np.exp(-t / .09) * 1.1 + np.sin(2 * np.pi * 1760 * t) * np.exp(-t / .05) * .45 + bp(noise(n), 1800, 8000) * np.exp(-t / .012) * .8, .0003, .1), .85)
def booms():
    def mk(n, L, base, lo, rum, v=.98): m = int(L * SR); b = np.pad(base, (0, max(0, m - len(base))))[:m]; t = np.arange(m) / SR; x = peak(b) + np.sin(2 * np.pi * (lo * t + lo * 1.2 * .09 * (1 - np.exp(-t / .09)))) * np.exp(-t / .28) * 1.0 + bp(noise(m), 30, 420) * np.exp(-t / rum) * .5 + bp(noise(m), 1200, 9000) * np.exp(-t / .05) * .35; save(n, fade(sat(peak(x), 2.2), .0005, .5), v)
    e, c, d = rd(R + 'explosion.wav'), rd(R + 'chunky.mp3'), rd(R + 'distexp.wav'); mk('boom/frag_0', 2.2, c, 42, .5); mk('boom/frag_1', 2.2, e, 46, .5); mk('boom/big', 3.2, c, 32, .9); save('boom/distant_0', fade(bp(d, 30, 900), .01, .6), .7); m = int(2.4 * SR); t = np.arange(m) / SR; save('boom/distant_1', fade(bp(noise(m), 30, 260) * np.exp(-t / .6) * np.minimum(1, t / .03), .01, .6), .6)
    m = int(1.6 * SR); t = np.arange(m) / SR; save('boom/flash', fade(sat(bp(noise(m), 300) * np.exp(-t / .05) + np.sin(2 * np.pi * 60 * t) * np.exp(-t / .1), 3), .0003, .4), .95); m = int(3.6 * SR); t = np.arange(m) / SR; save('boom/ring', np.sin(2 * np.pi * 4180 * t) * np.exp(-t / 1.4) * np.minimum(1, t / .02), .35); m = int(3.0 * SR); t = np.arange(m) / SR; save('boom/smoke', fade(bp(noise(m), 900, 6000) * np.minimum(1, t / .06) * np.exp(-t / 1.3), .01, .8), .5)
def ui():
    def tone(fs, L, d, sh=1.0, nz=0.0): n = int(L * SR); t = np.arange(n) / SR; x = sum(np.sin(2 * np.pi * f * t + .3 * np.sin(2 * np.pi * f * 2 * t) * sh) * a for f, a in fs) * np.exp(-t / d); return fade(x + (bp(noise(n), 3000) * np.exp(-t / .005) * nz if nz else 0), .0008, .02)
    def seq(notes, L, d, gap, sh=.6): n = int((L + gap * len(notes)) * SR); x = np.zeros(n); [x.__setitem__(slice(int(i * gap * SR), int(i * gap * SR) + int(L * SR)), x[int(i * gap * SR):int(i * gap * SR) + int(L * SR)] + tone([(f, 1), (f * 2, .35), (f * 3, .12)], L, d, sh)) for i, f in enumerate(notes)]; return x
    save('ui/tap', tone([(1500, 1), (2250, .4)], .06, .010, .5, .6), .45); save('ui/back', tone([(980, 1), (1470, .3)], .07, .014, .5, .4), .4); save('ui/open', seq([740, 1110], .12, .04, .045), .4); save('ui/equip', np.pad(tone([(320, 1), (2100, .25)], .16, .03, 1.5, 1.0), (0, 10)), .6); save('ui/error', seq([240, 190], .12, .05, .07, 2.0), .45); save('ui/buy', seq([660, 880, 1320], .3, .11, .07), .5); save('ui/levelup', seq([392, 523, 659, 784, 1046], .55, .22, .085), .6); save('ui/unlock', seq([523, 784, 1175], .5, .2, .09), .55); save('ui/medal', seq([880, 1318], .4, .12, .06), .5); save('ui/tick', tone([(1900, 1)], .04, .006, .2, .8), .4); save('ui/count', tone([(880, 1), (1760, .3)], .16, .05, .4), .5); save('ui/go', tone([(1320, 1), (1980, .4), (2640, .2)], .5, .16, .4), .55); save('ui/capture', seq([587, 784], .4, .16, .1), .5); save('ui/lost', seq([440, 330], .4, .16, .12), .5); save('ui/match', seq([440, 660, 880, 1320], .7, .3, .10), .6); save('ui/beep', tone([(2600, 1)], .09, .04, .1), .45); save('ui/pick', seq([700, 1050], .1, .03, .03), .45)
    n = int(.9 * SR); t = np.arange(n) / SR; save('ui/heart', fade(np.sin(2 * np.pi * 52 * t) * (np.exp(-((t - .06) / .035) ** 2) + .7 * np.exp(-((t - .28) / .04) ** 2)), .002, .1), .9); n = int(.5 * SR); t = np.arange(n) / SR; save('ui/whoosh', fade(bp(noise(n), 300, 3200) * np.sin(np.pi * t / t[-1]) ** 3, .01, .08), .4)
def amb():
    def loop(x, f=1.5): n = int(f * SR); a = x[:n] * np.linspace(0, 1, n) + x[-n:] * np.linspace(1, 0, n); return np.r_[a, x[n:-n]]
    def wind(L, lo, hi, sp, v): n = int(L * SR); t = np.arange(n) / SR; m = sum(np.sin(2 * np.pi * f * t + p) for f, p in ((sp, 0), (sp * 1.7, 1.3), (sp * .43, 2.1))) / 3 * .5 + .5; x = bp(noise(n), lo, hi) * (.25 + .75 * m ** 1.6); return x
    save('amb/desert', loop(wind(16, 120, 900, .11, 1) + .35 * wind(16, 900, 3600, .17, 1)), .35); save('amb/snow', loop(wind(16, 200, 1500, .15, 1) + .5 * wind(16, 1200, 3200, .23, 1)), .42); save('amb/urban', loop(wind(16, 50, 380, .07, 1) + .12 * wind(16, 500, 2200, .1, 1)), .35); hum = lambda L: sum(np.sin(2 * np.pi * f * np.arange(int(L * SR)) / SR) * a for f, a in ((60, 1), (120, .5), (180, .22), (240, .12))); save('amb/industrial', loop(peak(wind(16, 60, 500, .09, 1)) * .5 + peak(hum(16)) * .3), .35); save('amb/training', loop(wind(16, 100, 1100, .1, 1)), .28); save('amb/interior', loop(peak(wind(12, 60, 260, .1, 1)) * .4 + peak(hum(12)) * .35), .25); save('amb/forest', loop(wind(16, 300, 3200, .13, 1)), .3); save('amb/air', loop(wind(10, 200, 2600, .4, 1)), .6)
def music():
    BPM = 92; b = 60 / BPM; bars = 24; N = int(bars * 4 * b * SR); mix = np.zeros((N, 2)); T = np.arange(N) / SR
    def add(x, at, g=1.0, pan=0.0):
        i = int(at * SR) % N; m = min(len(x), N); idx = (i + np.arange(m)) % N; np.add.at(mix[:, 0], idx, x[:m] * g * math.sqrt(.5 * (1 - pan))); np.add.at(mix[:, 1], idx, x[:m] * g * math.sqrt(.5 * (1 + pan)))
    f0 = lambda m: 440 * 2 ** ((m - 69) / 12)
    def saw(f, L, det=(0, .006, -.007, .011), lp=900, a=.8, r=1.2): n = int(L * SR); t = np.arange(n) / SR; x = sum(sg.sawtooth(2 * np.pi * f * (1 + d) * t + k) for k, d in enumerate(det)); x = bp(x, 40, lp, 3); e = np.minimum(1, t / a) * np.minimum(1, (L - t) / r); return x * e / len(det)
    def boom(L=2.2, f=44): n = int(L * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (f * t + 60 * .05 * (1 - np.exp(-t / .05)))) * np.exp(-t / .5) + bp(noise(n), 60, 600) * np.exp(-t / .09) * .6
    def taiko(p=1.0): n = int(.7 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (78 * p * t + 45 * .03 * (1 - np.exp(-t / .03)))) * np.exp(-t / .16) + bp(noise(n), 200, 2400) * np.exp(-t / .025) * .5
    def tick(f=6000, d=.012): n = int(.08 * SR); t = np.arange(n) / SR; return bp(noise(n), f) * np.exp(-t / d)
    def brass(m, L): f = f0(m); n = int(L * SR); t = np.arange(n) / SR; x = sum(sg.sawtooth(2 * np.pi * f * (1 + d) * t) for d in (0, .004, -.005)); s = np.zeros(n); k = 24; 
    prog = [38, 38, 34, 41, 38, 38, 36, 33]; chords = {38: (50, 53, 57), 34: (46, 50, 53), 41: (48, 53, 57), 36: (48, 52, 55), 33: (45, 49, 52)}; bar = 4 * b
    for i in range(bars):
        r = prog[(i // 1) % 8] if i >= 4 else 38; add(saw(f0(r), bar * 1.15, lp=260, a=.2, r=.6), i * bar, .55); 
        if i >= 2:
            for k, m in enumerate(chords[r]): add(saw(f0(m), bar * 1.3, lp=700 + 60 * min(i, 16), a=1.2, r=1.6), i * bar, .16, (-.6, 0, .6)[k])
        if i % 4 == 0: add(boom(), i * bar, .9)
        if i >= 4:
            for s, g, p in ((0, .8, 1), (1.5, .45, 1.1), (2.5, .5, .95), (3, .62, 1), (3.5, .4, 1.2)): add(taiko(p), i * bar + s * b, g * (.8 if i < 8 else 1.0) * .62, rng.uniform(-.3, .3))
        if i >= 6:
            for s in range(16): add(tick(6500, .010 if s % 4 else .028), i * bar + s * b / 4, .07 if s % 4 else .13, .35 if s % 2 else -.35)
        if i >= 8:  # ostinato
            pat = [0, 0, 12, 0, 7, 0, 10, 7]; 
            for s in range(16): n = int(.20 * SR); t = np.arange(n) / SR; f = f0(r + 24 + pat[s % 8]); x = bp(sg.sawtooth(2 * np.pi * f * t) + sg.sawtooth(2 * np.pi * f * 1.006 * t), 120, 1500 + 700 * math.sin(i * .5)) * np.exp(-t / .07); add(x, i * bar + s * b / 4, .13, .5 * math.sin(s * .8))
        if i >= 12 and i % 2 == 0:
            for k, (m, st) in enumerate(((62, 0), (65, 1.5), (64, 3), (57, 5))): add(saw(f0(m), b * 2.2, lp=1700, a=.12, r=.9), i * bar + st * b, .13, -.2)
        if i % 8 == 7: n = int(bar * SR); t = np.arange(n) / SR; add(bp(noise(n), 500, 7000) * (t / t[-1]) ** 3, i * bar, .16)
    ir = np.stack([noise(int(2.6 * SR)) * np.exp(-np.arange(int(2.6 * SR)) / SR / .75) for _ in range(2)], 1); ir = np.stack([bp(ir[:, c], 220, 4200) for c in range(2)], 1); wet = np.stack([sg.fftconvolve(np.r_[mix[:, c], mix[:, c]], ir[:, c])[N:2 * N] for c in range(2)], 1); wet *= .28 * np.abs(mix).max() / np.abs(wet).max(); mix = np.tanh((mix + wet) / np.abs(mix + wet).max() * 1.9) / 1.0; wr(OUT + 'music/menu.ogg', (mix / np.abs(mix).max() * .8).astype(np.float32))
    def sting(notes, L, up):
        n = int(L * SR); x = np.zeros(n); q = boom(); m = min(n, len(q)); x[:m] += q[:m] * .8
        for i, nt in enumerate(notes):
            y = saw(f0(nt), L - i * .16, lp=1500 if up else 700, a=.06, r=L * .6); k = int(i * .16 * SR); m = min(len(y), n - k); x[k:k + m] += y[:m] * .34
        w = sg.fftconvolve(x, ir[:, 0])[:n]; return fade(np.tanh(peak(x + w / np.abs(w).max() * .3) * 1.6), .001, .8)
    save('music/victory', sting([50, 57, 62, 66, 69], 5.0, True), .85); save('music/defeat', sting([50, 53, 48, 45], 5.0, False), .85); save('music/start', sting([38, 50, 57], 3.2, True), .8)
    BP = 120; b2 = .5; n = int(16 * b2 * SR); x = np.zeros(n); 
    for s in range(16):
        q = tick(3000, .02) * .3; i = int(s * b2 * SR); x[i:i + len(q)] += q; h = taiko(1.0 if s % 2 else .8) * (.6 if s % 4 else .95); m = min(len(h), n - i); x[i:i + m] += h[:m]
    x += np.pad(saw(f0(38), 8.0, lp=420, a=.3, r=.3), (0, n))[:n] * .5; save('music/final', x, .7)
if __name__ == '__main__':
    os.makedirs(OUT + 'music', exist_ok=True); which = sys.argv[1:] or ['guns', 'mech', 'steps', 'impacts', 'booms', 'ui', 'amb', 'music']; [globals()[w]() for w in which]
