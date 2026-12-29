"""Moving machinery built with the weapon kit, but in centimetres. X forward, Y up, Z right."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weaponkit as K
from weaponkit import *
K.S = .01
def wheel(w, x, y, z, r=42, b=26, rim=.56):
    w.la([(-b / 2, r * .80), (-b * .42, r * .97), (-b * .2, r), (b * .2, r), (b * .42, r * .97), (b / 2, r * .80)], 'grip', 0, 0, 24, 1.2, xf=Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
    for sg in (1, -1): w.la([(sg * b * .30, r * rim), (sg * b * .50, r * rim), (sg * b * .50, r * rim * .82), (sg * b * .32, r * rim * .60), (sg * b * .44, r * .16), (sg * b * .52, r * .14)], 'poly', 0, 0, 20, .4, xf=Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
def transport():
    """four engine turboprop airlifter"""
    w = W('transport'); w.loft([(1480, 330, 1, 20, 90, 2.0), (1440, 325, 90, 100, 90, 2.0), (1330, 325, 175, 180, 90, 2.1), (1150, 330, 215, 215, 90, 2.2), (300, 330, 220, 220, 90, 2.2), (-600, 335, 218, 218, 90, 2.2), (-1000, 395, 165, 180, 90, 2.2), (-1350, 455, 100, 100, 90, 2.1), (-1520, 480, 40, 40, 90, 2.0)], 'accent', 28)
    w.ex([(1395, 420, 6), (1290, 505, 10), (1210, 508, 10), (1230, 430, 6)], 250, 'glass', bevel=14, seg=3)
    for i in range(5): w.cz(900 - i * 330, 380, -222, 222, 22, 'glass', 18, 2)
    wing = [(330, 0), (-90, 0)]
    for sg in (1, -1):
        bm = bmesh.new(); prof = lambda c, t, x0, y0: [(x0 + c * .5 * math.cos(a) , y0 + t * math.sin(a) * (1.15 if math.sin(a) > 0 else .7)) for a in [k * math.pi / 8 for k in range(16)]]; A = [bm.verts.new((x, y, 0)) for x, y in prof(440, 34, 130, 548)]; B = [bm.verts.new((x, y, sg * 1950)) for x, y in prof(210, 14, 130, 590)]; bm.faces.new(A); bm.faces.new(B[::-1])
        for k in range(16): bm.faces.new((A[k], A[(k + 1) % 16], B[(k + 1) % 16], B[k]))
        w._obj(bm, 'accent', 0)
        for zz in (560, 1130): w.la([(-60, 20), (20, 48), (240, 56), (380, 48), (420, 30)], 'accent', 520 + zz * .018, sg * zz, 22, 2); w.la([(418, 28), (450, 22), (474, 6)], 'steel', 520 + zz * .018, sg * zz, 18, 1); w.group = 'prop'; w.la([(440, 192), (443, 192)], 'lens', 520 + zz * .018, sg * zz, 36, 0) if False else [w.ex([(438, 520 + zz * .018 - 7), (444, 520 + zz * .018 - 7), (444, 520 + zz * .018 + 190), (438, 520 + zz * .018 + 190)], 24, 'poly', bevel=1, xf=Matrix.Translation((0, 520 + zz * .018, sg * zz)) @ Matrix.Rotation(math.radians(a), 4, 'X') @ Matrix.Translation((0, -(520 + zz * .018), 0))) for a in range(0, 360, 60)]; w.group = 'body'
        w.ex([(-1290, 500, 10), (-1500, 505, 10), (-1500, 520, 8), (-1290, 530, 10)], 640, 'accent', sg * 320, 5)
        w.loft([(250, 120, 40, 34, 0, 2.4), (250, 160, 330, 48, 0, 2.6), (250, 215, 340, 40, 0, 2.6)], 'accent', 24) if False else w.ex([(520, 90, 40), (-60, 90, 40), (-140, 190, 40), (600, 190, 40)], 90, 'accent', sg * 215, 24, 3)
        for x in (330, 120): wheel(w, x, 62, sg * 215, 62, 40)
    w.ex([(-1230, 520, 20), (-1430, 1080, 30), (-1580, 1080, 30), (-1540, 500, 10)], 34, 'accent', bevel=12, seg=3); wheel(w, 1180, 55, 0, 46, 50); w.bx(1170, 1190, 60, 180, 16, 'steel', bevel=2); w.bx(-560, -1010, 122, 130, 300, 'poly', bevel=2)
    w.sock['muzzle'] = [1480, 330]; w.finish(1024, 4)
def gunship():
    w = W('gunship'); w.loft([(520, 150, 1, 14, 90, 2.0), (500, 148, 40, 42, 90, 2.1), (430, 158, 74, 78, 90, 2.3), (330, 172, 96, 100, 90, 2.5), (120, 180, 104, 106, 90, 2.6), (-180, 184, 100, 104, 90, 2.6), (-300, 206, 72, 76, 90, 2.4), (-420, 226, 40, 40, 90, 2.2), (-860, 252, 20, 20, 90, 2.0), (-900, 254, 14, 14, 90, 2.0)], 'accent', 26)
    w.ex([(488, 172, 6), (392, 246, 12), (330, 250, 10), (336, 186, 8)], 168, 'glass', bevel=16, seg=3); w.ex([(260, 262, 20), (-240, 262, 20), (-300, 300, 30), (-120, 334, 30), (190, 330, 30), (260, 296, 20)], 120, 'accent', bevel=22, seg=3)
    for sg in (1, -1):
        w.cy(120, 220, 32, 'poly', 300, sg * 54, 20, 3); w.cy(-270, -200, 26, 'bore', 300, sg * 60, 18, 2); w.bx(-120, 150, 110, 246, 6, 'bore', sg * 104, 1, 14); w.ex([(60, 128, 8), (-90, 128, 8), (-90, 140, 8), (60, 146, 8)], 120, 'accent', sg * 160, 4); w.cy(-60, 100, 15, 'poly', 112, sg * 186, 18, 1.5); w.cy(-40, 60, 11, 'steel', 116, sg * 150, 14, 1)
        for k in range(5): w.cy(40, 62, 2, 'barrel', 116 + 6 * math.sin(k * 1.257), sg * 150 + 6 * math.cos(k * 1.257), 8, 0)
        w.ex([(172, 34, 3), (188, 34, 3), (204, 104, 4), (176, 104, 4)], 9, 'steel', sg * 108, 2); wheel(w, 180, 40, sg * 124, 38, 22); w.ex([(-640, 246, 3), (-740, 246, 3), (-740, 256, 3), (-640, 258, 3)], 150, 'accent', sg * 75, 3)
    w.ex([(-790, 246, 8), (-880, 390, 14), (-950, 392, 14), (-912, 236, 8)], 14, 'accent', bevel=5, seg=2); w.cyv(20, 0, 320, 386, 13, 'steel', 18, 2); wheel(w, -780, 206, 0, 22, 14); w.bx(-786, -774, 210, 244, 6, 'steel'); w.group = 'rotor'; w.cyv(20, 0, 372, 394, 26, 'steel', 20, 3)
    for a in range(4): w.ex([(-8, 380, 2), (48, 380, 2), (48, 387, 2), (-8, 387, 2)], 730, 'poly', 390, 1.5, xf=Matrix.Translation((20, 0, 0)) @ Matrix.Rotation(math.radians(45 + 90 * a), 4, 'Y') @ Matrix.Translation((-20, 0, 0)))
    w.group = 'tail'; [w.ex([(-926, 380 - 5), (-914, 380 - 5), (-914, 380 + 118, 3), (-926, 380 + 118, 3)], 4, 'poly', 14, 1, xf=Matrix.Translation((-920, 380, 0)) @ Matrix.Rotation(math.radians(a), 4, 'Z') @ Matrix.Translation((920, -380, 0))) for a in range(0, 360, 90)]; w.group = 'body'
    w.sock['muzzle'] = [60, 116, 150]; w.finish(1024, 5)
def drone():
    w = W('drone'); w.loft([(210, 62, 1, 6, 90, 2.0), (196, 62, 26, 24, 90, 2.1), (140, 66, 34, 30, 90, 2.1), (40, 60, 26, 26, 90, 2.2), (-190, 60, 22, 22, 90, 2.2), (-230, 60, 14, 14, 90, 2.0)], 'white', 22); w.cyv(170, 0, 24, 42, 13, 'poly', 18, 5); w.cz(170, 26, -9, 9, 9, 'lens', 16, 1)
    for sg in (1, -1):
        bm = bmesh.new(); P = lambda c, t, x0: [(x0 + c * .5 * math.cos(a), 66 + t * math.sin(a)) for a in [k * math.pi / 6 for k in range(12)]]; A = [bm.verts.new((x, y, 0)) for x, y in P(80, 5, 10)]; B = [bm.verts.new((x, y + 12, sg * 560)) for x, y in P(38, 2.4, 0)]; bm.faces.new(A); bm.faces.new(B[::-1])
        for k in range(12): bm.faces.new((A[k], A[(k + 1) % 12], B[(k + 1) % 12], B[k]))
        w._obj(bm, 'white', 0); w.ex([(-150, 60, 2), (-210, 60, 2), (-215, 66, 2), (-160, 66, 2)], 150, 'white', 0, 2, xf=Matrix.Translation((0, 62, 0)) @ Matrix.Rotation(math.radians(-sg * 38), 4, 'X') @ Matrix.Translation((0, -62, sg * 82)))
    w.group = 'prop'; [w.ex([(-238, 56, 1), (-234, 56, 1), (-234, 60 + 62, 1), (-238, 60 + 62, 1)], 8, 'poly', 0, .6, xf=Matrix.Translation((0, 60, 0)) @ Matrix.Rotation(math.radians(a), 4, 'X') @ Matrix.Translation((0, -60, 0))) for a in (0, 180)]; w.group = 'body'; w.sock['muzzle'] = [200, 60]; w.finish(512, 5)
def buggy():
    """light strike vehicle"""
    w = W('buggy'); w.ex([(168, 58, 10), (-140, 56, 10), (-176, 76, 12), (-172, 104, 10), (-60, 104, 6), (-52, 66, 8), (62, 66, 8), (74, 98, 8), (150, 92, 14), (184, 78, 10)], 132, 'accent', bevel=5, seg=2); w.ex([(148, 90, 8), (76, 98, 6), (74, 104, 6), (140, 100, 8)], 118, 'accent', bevel=3)
    def tube(a, b, r=3.6): a, b = Vector(a), Vector(b); d = b - a; q = d.to_track_quat('X', 'Z').to_matrix().to_4x4(); w.la([(0, r), (d.length, r)], 'poly', 0, 0, 12, 0, xf=Matrix.Translation(a) @ q)
    for sg in (1, -1):
        z = sg * 62; tube((74, 100, z), (28, 172, z * .92)); tube((28, 172, z * .92), (-70, 176, z * .92)); tube((-70, 176, z * .92), (-128, 104, z)); tube((-62, 70, z), (-70, 176, z * .92)); tube((74, 100, z), (-62, 78, z), 3); wheel(w, 126, 40, sg * 78, 40, 28); wheel(w, -118, 40, sg * 78, 40, 30)
        w.ex([(168, 88, 6), (84, 92, 6), (84, 98, 4), (166, 94, 4)], 34, 'poly', sg * 74, 2); w.ex([(-76, 88, 6), (-160, 88, 6), (-164, 96, 4), (-76, 96, 4)], 36, 'poly', sg * 74, 2); w.cy(178, 186, 9, 'white', 84, sg * 46, 18, 1.5); w.cy(-178, -174, 6, 'red', 92, sg * 54, 14, 1)
        w.ex([(10, 66, 6), (-34, 66, 6), (-34, 78, 8), (10, 80, 8)], 44, 'grip', sg * 28, 5, 3); w.ex([(-28, 74, 6), (-44, 134, 8), (-56, 134, 8), (-46, 70, 6)], 44, 'grip', sg * 28, 5, 3)
    for x, y in ((28, 172), (-70, 176), (-20, 174)): tube((x, y, -57), (x, y, 57))
    tube((74, 100, -62), (74, 100, 62)); w.la([(0, 15.5), (3, 15.5)], 'grip', 0, 0, 24, 1, xf=Matrix.Translation((44, 104, -28)) @ Matrix.Rotation(math.radians(62), 4, 'Z')) ; tube((66, 92, -28), (46, 104, -28), 2); w.bx(-166, -92, 104, 128, 96, 'poly', bevel=4, r=5); w.bx(186, 194, 54, 80, 120, 'steel', bevel=2, r=3); w.cy(-196, -170, 5, 'steel', 62, 34, 14, 1)
    for x in (126, -118): w.cz(x, 42, -70, 70, 6, 'steel', 12, 1)
    w.sock['muzzle'] = [190, 80]; w.finish(1024, 5)
if __name__ == '__main__':
    for n in sys.argv[1:]:
        try: globals()[n]()
        except Exception as e: import traceback; print('FAILED', n, repr(e), traceback.format_exc()[-400:].replace('\n', ' '), flush=True)
