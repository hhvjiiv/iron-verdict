"""Grades the raw poster render into tools/web/key.jpg. usage: grade.py <render.png>"""
import sys, os, cv2, numpy as np
a = cv2.imread(sys.argv[1]).astype(np.float32) / 255; h, w = a.shape[:2]; l = a @ np.array([.0722, .7152, .2126], np.float32)
a = np.clip(a + (a - l[..., None]) * .10, 0, 1); a = a * a * (3 - 2 * a) * .42 + a * .58 # saturation, soft contrast
warm = np.array([.90, .985, 1.07], np.float32); cool = np.array([1.10, 1.0, .90], np.float32); t = np.clip(l * 1.4, 0, 1)[..., None]; a = a * (cool * (1 - t) + warm * t)
a = a + cv2.GaussianBlur(np.clip(a - .72, 0, 1), (0, 0), 28) * .9; y, x = np.mgrid[0:h, 0:w]; v = 1 - .34 * np.clip(np.hypot((x / w - .58) / .75, (y / h - .48) / .72) - .35, 0, 1) ** 1.4; a = a * v[..., None]
a = np.clip(a + np.random.default_rng(3).normal(0, .010, (h, w, 1)).astype(np.float32), 0, 1); cv2.imwrite(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'key.jpg'), (a * 255).astype(np.uint8), [1, 86])
