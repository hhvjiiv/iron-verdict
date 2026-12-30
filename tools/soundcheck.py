"""Finds sounds the game asks for that do not exist: Sfx skips those silently, so nobody would notice. usage: soundcheck.py"""
import glob, os, re, sys
from paths import GAME
KINDS = sorted(d for d in os.listdir(f'{GAME}/audio') if os.path.isdir(f'{GAME}/audio/{d}')) + ['hit']
def missing():
    bad = {}
    for f in glob.glob(f'{GAME}/**/*.gd', recursive=True):
        if '/tools/' in f: continue
        for n in re.findall(r'"((?:%s)/[a-z0-9_%%]*)"' % '|'.join(sorted(set(KINDS))), open(f).read()):
            g = re.sub(r'%[ds]', '*', n)  # a number or a name filled in while playing: one match is enough
            if n and not n.endswith('/') and not glob.glob(f'{GAME}/audio/{g}.ogg'): bad.setdefault(n, os.path.relpath(f, GAME))
    return bad
if __name__ == '__main__':
    b = missing(); [print('missing sound', n, 'used in', f) for n, f in b.items()]; print(f'{len(b)} missing'); sys.exit(bool(b))
