"""Where the art tools read and write. Sources are downloaded on first use into .cache (or $IV_CACHE), which can be deleted at any time."""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); GAME = ROOT + '/game'
CACHE = os.environ.get('IV_CACHE', ROOT + '/.cache'); RAW, WORK, SRC = CACHE + '/raw', CACHE + '/work', CACHE + '/src'
def need(kind, name, res='1k'):
    """folder of a Poly Haven scan (kind: tex or model), fetched the first time"""
    d = f'{RAW}/{kind}{"" if res == "1k" else res}/{name}'
    if not (os.path.isdir(d) and os.listdir(d)): subprocess.run([sys.executable, f'{HERE}/ph_fetch.py', kind, os.path.dirname(d), res, name], check=True)
    return d
def native(name):
    """path of a small C++ helper from tools/baker, compiled for this machine the first time. Needs g++ and Embree 4"""
    s, o = f'{HERE}/baker/{name}.cpp', f'{HERE}/baker/{name}'
    if not os.path.exists(o) or os.path.getmtime(o) < os.path.getmtime(s):
        if not shutil.which('g++'): raise SystemExit(f'{name}: install g++ and the Embree 4 development package first')
        subprocess.run(['g++', '-O3', '-march=native', '-std=c++17', s, '-o', o, '-lembree4', '-lpthread'], check=True)
    return o
def source(path, what):
    """a file or folder from a source that has to be downloaded by hand"""
    p = f'{SRC}/{path}'
    if not os.path.exists(p): raise SystemExit(f'Missing {p}\n{what}')
    return p
