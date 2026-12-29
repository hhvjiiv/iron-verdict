"""Launcher icon: chevron shield mark from the same geometry as the in game rank badge."""
from PIL import Image, ImageDraw
from paths import GAME
S = 1728; G = GAME + '/ui'
def mark(d, c, r, col, bg):
    P = lambda q: [(c + x * r, c + y * r) for x, y in q]; sh = [(-.80, -.86), (0, -1.10), (.80, -.86), (.74, .22), (0, 1.06), (-.74, .22)]; d.polygon(P(sh), fill=col); d.polygon(P([(x * .86, y * .86 - .01) for x, y in sh]), fill=bg)
    for i in range(3): y = -.44 + i * .34; w = .17; d.polygon(P([(-.50, y), (0, y + .30), (.50, y), (.50, y + w), (0, y + .30 + w), (-.50, y + w)]), fill=col)
bg = Image.new('RGBA', (S, S), (14, 17, 19, 255)); d = ImageDraw.Draw(bg)
for i in range(-12, 13): d.line([(S / 2 + i * S * .09 - S * .5, S), (S / 2 + i * S * .09 + S * .5, 0)], fill=(24, 29, 32, 255), width=int(S * .02))
fg = Image.new('RGBA', (S, S), (0, 0, 0, 0)); mark(ImageDraw.Draw(fg), S / 2, S * .235, (212, 255, 58, 255), (14, 17, 19, 255)); bg.resize((432, 432), Image.LANCZOS).save(f'{G}/icon_bg.png'); fg.resize((432, 432), Image.LANCZOS).save(f'{G}/icon_fg.png')
full = bg.copy(); f2 = Image.new('RGBA', (S, S), (0, 0, 0, 0)); mark(ImageDraw.Draw(f2), S / 2, S * .36, (212, 255, 58, 255), (14, 17, 19, 255)); full.alpha_composite(f2); full.resize((192, 192), Image.LANCZOS).save(f'{G}/icon_192.png'); full.resize((512, 512), Image.LANCZOS).save(f'{G}/icon.png')
