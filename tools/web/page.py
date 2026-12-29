"""Builds the hosting page around a Godot web export: gzipped engine, split packs, progress, tap to enter."""
import sys, os, json, gzip, shutil
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
LIM = 31 * 1048576
def word(t, font):
    f = TTFont(font); gs = f.getGlyphSet(); cm = f.getBestCmap(); x = 0; H = f['OS/2'].sCapHeight or 700; out = []
    for c in t: g = cm[ord(c)]; p = SVGPathPen(gs, lambda v: f'{v:.0f}'); gs[g].draw(TransformPen(p, (1, 0, 0, -1, x, H))); out.append(p.getCommands()); x += gs[g].width
    return ' '.join(out), x, H
def font(src, dst, text):
    """small web font holding only the characters the entry page shows"""
    from fontTools import subset
    o = subset.Options(flavor='woff', layout_features=['kern']); f = subset.load_font(src, o); q = subset.Subsetter(o); q.populate(text=text); q.subset(f); subset.save_font(f, dst, o)
def split(d, f):
    n = os.path.getsize(f'{d}/{f}')
    if n <= LIM: return [f]
    b = open(f'{d}/{f}', 'rb').read(); r = []; base = f[:-4]
    for i in range(0, n, LIM): q = f'{base}-{i // LIM}.pck'; open(f'{d}/{q}', 'wb').write(b[i:i + LIM]); r.append(q)
    os.remove(f'{d}/{f}'); return r
def glue(d):
    """the engine draws each frame into a spare buffer, copies it to the page and has the browser copy it once more. it always draws whole frames, so neither copy is needed"""
    p = f'{d}/index.js'; s = open(p).read()
    a, b = 'if(contextAttributes.explicitSwapControl&&!contextAttributes.renderViaOffscreenBackBuffer){contextAttributes.renderViaOffscreenBackBuffer=true}', ''
    if s.count(a) != 1: raise SystemExit(f'the engine script changed, look at glue() in page.py: found {s.count(a)} times')
    open(p, 'w').write(s.replace(a, b))
def build(d, root):
    glue(d)
    with open(f'{d}/index.wasm', 'rb') as a, open(f'{d}/engine.bin', 'wb') as f, gzip.GzipFile('', 'wb', 9, f, 0) as b: shutil.copyfileobj(a, b) # no date inside, the same engine gives the same file
    size = {'index.wasm': os.path.getsize(f'{d}/engine.bin'), 'index.pck': os.path.getsize(f'{d}/index.pck')}; maps = {f'maps/{m}': os.path.getsize(f'{d}/maps/{m}') for m in sorted(os.listdir(f'{d}/maps'))}; os.remove(f'{d}/index.wasm'); parts = {'index.pck': split(d, 'index.pck')}
    for m in sorted(os.listdir(f'{d}/maps')): parts[f'maps/{m}'] = split(d, f'maps/{m}')
    F = f'{root}/game/ui/fonts/BigShoulders-Black.ttf'; a, wa, h = word('IRON', F); b, wb, _ = word('VERDICT', F); gap = int(h * .28)
    svg = f'<svg viewBox="0 0 {wa + gap + wb} {h}" role="img" aria-label="Iron Verdict"><path d="{a}" fill="#F2EFE8"/><path transform="translate({wa + gap} 0)" d="{b}" fill="#D4FF3A"/></svg>'
    t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.template.html')).read().replace('{{GL}}', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'glfast.js')).read()).replace('{{WORDMARK}}', svg).replace('{{SIZES}}', json.dumps(size)).replace('{{MAPS}}', json.dumps(maps)).replace('{{PARTS}}', json.dumps({k: v for k, v in parts.items() if v != [k]}))
    open(f'{d}/index.html', 'w').write(t); shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'key.jpg'), f'{d}/key.jpg')
    FT = f'{root}/game/ui/fonts'; asc = ''.join(chr(c) for c in range(32, 127)); font(f'{FT}/BarlowCondensed-ExtraBold.ttf', f'{d}/title.woff', 'ENTER RELOAD'); font(f'{FT}/Barlow-Medium.ttf', f'{d}/text.woff', asc)
    from PIL import Image # for the home screen of a phone, which wants no transparency
    im = Image.open(f'{root}/game/ui/icon.png').convert('RGBA'); bg = Image.new('RGBA', im.size, '#0B0D0F'); bg.alpha_composite(im)
    for n in (180, 512): bg.convert('RGB').resize((n, n), Image.LANCZOS).save(f'{d}/icon-{n}.png', optimize=True)
    for f in ('index.png', 'index.icon.png', 'index.apple-touch-icon.png'):
        if os.path.exists(f'{d}/{f}'): os.remove(f'{d}/{f}')
if __name__ == '__main__': build(sys.argv[1], os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
