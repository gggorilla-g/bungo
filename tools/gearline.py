# gearline.py — 8つの歯車を大きさ順（上が小さい）に並べて、玉を1本の線で結ぶ（持ち主 12/24「ギアを大きさ順に並べて玉を線でむすぶの良さそう」）
#   歯数の組は gearcanon と同じ（積 840）。並べ替えても噛み合いの速さは同じなので、30秒で全部そろう性質は変わらない。そろう瞬間だけ線がまっすぐになる
#   ORDER=big で上が大きい。python3 tools/gearline.py check|stills t,t|audio|part a b out
import sys, math, os
_D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _D)
src = open(os.path.join(_D, "gearcanon.py")).read()
def r(a, b):
    global src
    assert src.count(a) == 1, (src.count(a), a[:60]); src = src.replace(a, b)
r("Z = [24, 42, 60, 56, 40, 35, 30, 28]", "Z = [60, 56, 42, 40, 35, 30, 28, 24]" if os.environ.get("ORDER") == "big" else "Z = [24, 28, 30, 35, 40, 42, 56, 60]"); r('BD = "build_gear"', 'BD = "build_gline"')
r('MAT = ["brass", "copper", "wood", "brass", "copper", "wood", "brass", "copper"]', 'MAT = ["brass", "copper", "wood", "brass", "copper", "wood", "brass", "copper"][::1]')
# 玉どうしを結ぶ糸（玉の後ろ、盤の上）。影も落とす
r("    p = Image.fromarray(im); d = ImageDraw.Draw", '''    pt = [proj(*b[i][:3]) for i in range(NG)]; o = [(x + 7, y + 12) for x, y in pt]; sh, st = np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8); I_ = lambda v: np.round(np.array(v) * 16).astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(sh, [I_(o)], False, 255, 5, cv2.LINE_AA, 4); sh = cv2.GaussianBlur(sh, (0, 0), 3); cv2.polylines(st, [I_(pt)], False, 255, 4, cv2.LINE_AA, 4)
    for i in range(NG): cv2.circle(sh, (int(pt[i][0] * 16), int(pt[i][1] * 16)), int((RB[i] + .5) * 16), 0, -1, cv2.LINE_AA, 4); cv2.circle(st, (int(pt[i][0] * 16), int(pt[i][1] * 16)), int((RB[i] + .5) * 16), 0, -1, cv2.LINE_AA, 4)
    im = cv2.convertScaleAbs(im * (1 - sh[..., None].astype(np.float32) / 255 * .45) * (1 - (m_ := st[..., None].astype(np.float32) / 255 * .92)) + np.array([255, 232, 186], np.float32) * m_)
    p = Image.fromarray(im); d = ImageDraw.Draw''')
r("CY[0] + PADY - R[0] - 44", "CY[0] + PADY - R[0] - 22"); r("CY[-1] + PADY + R[-1] + 44", "CY[-1] + PADY + R[-1] + 20"); r("YC, VC = 0.0, 962.0", "YC, VC = 0.0, 972.0")
r('"8つの歯車でカノン進行を鳴らすと？", 60', '"歯車を大きさ順に並べて玉を線で結ぶと？", 60'); r('"すべてが揃った。" if', '"1本の直線になった" if'); r('"30秒後、すべてが揃う。", 72', '"30秒後に1本の直線になる", 70'); r('"EIGHT GEARS PLAY THE CANON"', '"EIGHT GEARS ONE LINE"'); r("(k - 3.5) * 104, 1690)", "(k - 3.5) * 104, 1706)"); r("(540, 1760)", "(540, 1772)")
exec(src)
