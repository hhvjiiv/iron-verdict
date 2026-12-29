"""Pack scanned PBR sets into two RGBA arrays: albedo+ao and normal.xy+roughness+metal."""
import os, json, math, sys
import numpy as np, cv2
from mapkit import WORK, MATS, need
def rd(p, res, gray=False):
    a = cv2.imread(p, cv2.IMREAD_GRAYSCALE if gray else cv2.IMREAD_COLOR)
    if a is None: raise FileNotFoundError(p)
    if a.shape[0] != res or a.shape[1] != res: a = cv2.resize(a, (res, res), interpolation=cv2.INTER_AREA if a.shape[0] > res else cv2.INTER_CUBIC)
    a = a.astype(np.float32) / 255
    return a if gray else a[:, :, ::-1]
def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def pack(diff, nor, arm, res, tint=(1, 1, 1), op=None, opt=None):
    opt = opt or {}; d = lin(rd(diff, res))
    if opt.get('ds'): g = (d @ np.array([.2126, .7152, .0722], np.float32))[..., None]; d = d * (1 - opt['ds']) + g * opt['ds']
    if opt.get('norm'): d = d * (opt['norm'] / (d.mean() + 1e-6)); d = np.where(d > .8, .8 + (d - .8) * .25, d)
    n = rd(nor, res) if nor else np.dstack([np.full((res, res), .5)] * 2 + [np.ones((res, res))]).astype(np.float32)
    a = rd(arm, res) if arm else np.dstack([np.ones((res, res)), np.full((res, res), .7), np.zeros((res, res))]).astype(np.float32)
    d = np.clip(d * np.asarray(tint, np.float32) * (1 - .55 * (1 - a[:, :, :1])), 0, 1)
    
    if 'metal' in opt: a = a.copy(); a[:, :, 2] = opt['metal'] if opt['metal'] == 0 else np.maximum(a[:, :, 2] * opt['metal'], opt['metal'] * .5)
    al = rd(op, res, True) if op else a[:, :, 0]
    A = np.dstack([srgb(d), al]); B = np.dstack([n[:, :, 0], n[:, :, 1], a[:, :, 1], a[:, :, 2]])
    return A, B, d.reshape(-1, 3).mean(0)
def grid(n): c = 1 if n < 2 else 2 if n < 5 else 4; return c, int(math.ceil(n / c))
IMPORT = '''[remap]

importer="%s"
type="%s"

[deps]

source_file="res://%s"

[params]

%s
'''
REL = os.environ.get('IV_REL') == '1'
def import_array(path, res_path, cols, rows, mode=4, mip=True, hq=False):
    mode = mode if REL else 0
    p = f'compress/mode={mode}\ncompress/high_quality={"true" if hq else "false"}\ncompress/lossy_quality=0.8\ncompress/uastc_level=1\ncompress/rdo_quality_loss=1.0\ncompress/hdr_compression=1\ncompress/channel_pack=1\nmipmaps/generate={"true" if mip else "false"}\nmipmaps/limit=-1\nslices/horizontal={cols}\nslices/vertical={rows}'
    open(path + '.import', 'w').write(IMPORT % ('2d_array_texture', 'CompressedTexture2DArray', res_path, p))
def import_tex(path, res_path, mode=4, mip=True, normal=0, hq=False, rough=0, limit=0):
    mode = mode if REL else 0
    p = f'compress/mode={mode}\ncompress/high_quality={"true" if hq else "false"}\ncompress/lossy_quality=0.85\ncompress/uastc_level=1\ncompress/rdo_quality_loss=1.0\ncompress/hdr_compression=1\ncompress/normal_map={normal}\ncompress/channel_pack=1\nmipmaps/generate={"true" if mip else "false"}\nmipmaps/limit=-1\nroughness/mode={rough}\nroughness/src_normal=""\nprocess/fix_alpha_border=true\nprocess/premult_alpha=false\nprocess/normal_map_invert_y=false\nprocess/hdr_as_srgb=false\nprocess/hdr_clamp_exposure=false\nprocess/size_limit={limit}\ndetect_3d/compress_to=0'
    open(path + '.import', 'w').write(IMPORT % ('texture', 'CompressedTexture2D', res_path, p))
def write_array(layers, base, res_base, res):
    """layers: list of (A,B)"""
    n = len(layers); c, r = grid(n); H, W = r * res, c * res; A = np.zeros((H, W, 4), np.uint8); B = np.zeros((H, W, 4), np.uint8)
    for i, (a, b) in enumerate(layers):
        y, x = (i // c) * res, (i % c) * res; A[y:y + res, x:x + res] = (np.clip(a, 0, 1) * 255 + .5); B[y:y + res, x:x + res] = (np.clip(b, 0, 1) * 255 + .5)
    cv2.imwrite(base + '_a.png', cv2.cvtColor(A, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_PNG_COMPRESSION, 3]); cv2.imwrite(base + '_n.png', cv2.cvtColor(B, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_PNG_COMPRESSION, 3])
    import_array(base + '_a.png', res_base + '_a.png', c, r); import_array(base + '_n.png', res_base + '_n.png', c, r)
def mat_layers(names, res):
    out, avg = [], []
    for n in names:
        t, tile, sf, tint, *ex = MATS[n]; d = need('tex', t); arm = f'{d}/arm.jpg'
        ext = lambda k: next((f'{d}/{k}{e}' for e in ('.jpg', '.png') if os.path.exists(f'{d}/{k}{e}')), None)
        A, B, m = pack(ext('diff'), ext('nor'), ext('arm'), res, tint, opt=ex[0] if ex else None); out.append((A, B)); avg.append(m)
    return out, np.array(avg)
def prop_layers(ids, res):
    out, avg = [], []
    for i in ids:
        im = json.load(open(f'{WORK}/props/{i}.tex.json')); A, B, m = pack(im['diff'], im.get('nor'), im.get('arm'), res, op=None); out.append((A, B)); avg.append(m)
    return out, np.array(avg)
