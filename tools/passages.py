"""Lists every doorway and staircase of a map so game/tools/passcheck.gd can try them. usage: passages.py <map>... > passages.json"""
import importlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/maps']
import numpy as np, mapkit
out = {}; cur = None
def spy(name, note):
    f = getattr(mapkit.Kit, name)
    def g(s, *a, **k): r = f(s, *a, **k); note(s, *a, **k); return r
    setattr(mapkit.Kit, name, g)
def wall(s, a, b, h, mat, t=.25, y=0.0, open_=(), **k):
    a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]])
    for o in open_:
        if o['y0'] < .12 and o['y1'] > 1.1 and o['w'] > .8 and y < .1 + o['y0']:
            c = a + d * o['x']; p = [s.P((c[0] + n[0] * q, y + o['y0'], c[1] + n[1] * q)) for q in (t / 2 + .55, -t / 2 - .55)]; cur['doors'].append([np.round(x, 3).tolist() for x in p])
def stairs(s, c, yaw, w, rise, run, *a, **k):
    R = mapkit.rotY(np.radians(yaw)); f = lambda x, y, z: np.round(s.P(np.asarray(c, float) + R @ np.array([x, y, z], float)), 3).tolist(); cur['stairs'].append([f(0, 0, .6), f(0, rise, -run - .5)])
spy('wall', wall); spy('stairs', stairs)
for m in sys.argv[1:]: cur = out[m] = dict(doors=[], stairs=[]); importlib.import_module(m).make(True)
print(json.dumps(out))
