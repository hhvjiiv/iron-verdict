"""Retakes the pictures shown in the menus after a map has changed: one card per map and the poster of the browser entry page.
usage: menuart.py [map...|poster]   needs a display or xvfb; set GODOT to your editor binary"""
import os, subprocess, sys, tempfile
import cv2
from paths import GAME, HERE
GODOT = os.environ.get('GODOT', 'godot')
CAM = {'kasir': '-9,2.0,7.5,52,3,66', 'meridian': '0,1.7,13,-6,5,66', 'foundry': '-12,1.8,4,60,4,66', 'whiteout': '-25,2.0,9.6,80,4,60', 'proving': '-24,5.0,16,60,-10,62'}  # x, y, z, yaw, pitch, field of view
LIFT = {'foundry': (1.25, 8)}  # contrast and brightness for a dark interior
for m in sys.argv[1:] or [*CAM, 'poster']:
    with tempfile.TemporaryDirectory() as d:
        if m == 'poster':
            subprocess.run([GODOT, '--path', GAME, '--fixed-fps', '60', '--resolution', '1920x1080', 'res://tools/keyart.tscn', '--', 'gfx=3', 'map=foundry', 'cam=-12,1.35,4,61,4,40', f'out={d}/p.png'], capture_output=True); subprocess.run([sys.executable, f'{HERE}/web/grade.py', f'{d}/p.png'], check=True)
        else:
            subprocess.run([GODOT, '--path', GAME, '--resolution', '1280x720', 'res://tools/shots.tscn', '--', f'map={m}', f'out={d}', f'cams={CAM[m]}'], capture_output=True); a = cv2.resize(cv2.imread(f'{d}/shot0.png'), (960, 540), interpolation=cv2.INTER_AREA)
            if m in LIFT: a = cv2.convertScaleAbs(a, alpha=LIFT[m][0], beta=LIFT[m][1])
            cv2.imwrite(f'{GAME}/ui/maps/{m}.jpg', a, [cv2.IMWRITE_JPEG_QUALITY, 86])
        print(m, 'done', flush=True)
