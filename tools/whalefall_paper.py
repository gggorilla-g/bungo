# whalefall_paper.py — 鯨骨生物群集を、切り絵・影絵のような層で見せる見本（持ち主 12/17「紙芝居っぽい切り絵っぽいシルエットぽい感じはどうだろう。再現性ありそう」「生物は描写したい」）
#   紙の層を重ねる：奥ほど海の色に近く、手前ほど濃い。層のあいだに小さな影を落とし、紙のせんい（ざらつき）を全体にかける
#   生き物は横から見た輪郭で描く（輪郭だけで何の生き物かわかる形）。中の模様（のどのひだ、骨のすきま、光る点）は「切り抜き」で入れる
#   クジラの輪郭は tools/c/wh.c で描いた形を、そのまま型として使う
#   python3 tools/whalefall_paper.py → build_whalefall/paper_alive.png, paper_deep.png
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import whalefall_alive as A
W, H = 1920, 1080; BD = "build_whalefall"; R = np.random.default_rng(4)
def paper_tex():
    n = R.normal(0, 1, (H // 2, W // 2)).astype(np.float32); f = cv2.GaussianBlur(n, (0, 0), .8) * .6 + cv2.GaussianBlur(n, (0, 0), 3) * .8
    fib = np.zeros((H // 2, W // 2), np.float32)
    for _ in range(900):
        x, y = R.uniform(0, W // 2), R.uniform(0, H // 2); a = R.uniform(0, math.pi); l = R.uniform(4, 18)
        cv2.line(fib, (int(x), int(y)), (int(x + l * math.cos(a)), int(y + l * math.sin(a))), 1.0, 1, cv2.LINE_AA)
    return cv2.resize(f * .025 + fib * .02, (W, H))
TEX = paper_tex()
def layer(buf, mask, col, shadow=6, sh_a=.35):
    m = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), .7)
    s = cv2.GaussianBlur(np.roll(np.roll(m, shadow, 0), shadow // 2, 1), (0, 0), max(shadow, 1) * .8) * sh_a   # 層の下に落ちる影
    buf[:] = buf * (1 - s[..., None]); buf[:] = buf * (1 - m[..., None]) + np.array(col, np.float32) * m[..., None]
    e = np.clip(m - cv2.GaussianBlur(m, (0, 0), 1.5), 0, 1) * .5                                          # 切り口のわずかな明るさ
    buf += e[..., None] * .08
def finish(buf): return np.clip(buf * (1 + TEX[..., None]) + TEX[..., None] * .2, 0, 1)
def wave_band(y0, amp, ph, k=.004):
    xs = np.arange(0, W + 8, 8); ys = y0 + amp * np.sin(xs * k + ph) + amp * .4 * np.sin(xs * k * 2.7 + ph * 1.3)
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.concatenate([np.stack([xs, ys], 1), [[W, H], [0, H]]]).astype(np.int32)], 255, cv2.LINE_AA); return m
def alive():
    b = np.zeros((H, W, 3), np.float32) + np.array([.78, .88, .86], np.float32)          # 水面の近く（いちばん明るい紙）
    cols = [(.52, .74, .78), (.36, .60, .68), (.22, .45, .56), (.12, .30, .42), (.06, .18, .28)]
    for k, c in enumerate(cols): layer(b, wave_band(120 + k * 200, 18 - 2 * k, k * 1.7), c, 5, .25)
    rm = np.zeros((H, W), np.uint8)                                                             # 光のすじ：細長い切り抜き（明るい紙を重ねる）
    for i in range(7):
        x0 = 120 + i * 265 + 40 * math.sin(i * 2.3); w0 = 18 + 30 * ((i * 5) % 4) / 3; cv2.fillPoly(rm, [np.array([[x0, 0], [x0 + w0, 0], [x0 + w0 * 3.2 + 190, H], [x0 + 150, H]], np.int32)], 255, cv2.LINE_AA)
    rmf = cv2.GaussianBlur(rm.astype(np.float32) / 255, (0, 0), 2) * np.linspace(.13, 0, H)[:, None] ** 1.3 / .13 ** .3 * .13 ** .3; b += rmf[..., None] * np.array([1, 1, .95], np.float32)
    for (px, ph, yaw, pitch, cx, cy, col) in ((430, 2.6, .6, -.30, 1250, 420, (.10, .26, .36)), (1000, 1.1, .55, -.38, 900, 580, (.03, .09, .14))):
        s = A.whale(px, ph, yaw=yaw, pitch=pitch); a = (s[..., 3] > 0).astype(np.uint8) * 255
        m = np.zeros((H, W), np.uint8); h, w = a.shape; x0, y0 = int(cx - w / 2), int(cy - h / 2); m[max(0, y0):y0 + h, max(0, x0):x0 + w] = a[max(0, -y0):H - y0, max(0, -x0):W - x0]
        layer(b, m, col, 8, .4)
        belly = ((s[..., 1] > .12) & (s[..., 3] > 0)).astype(np.uint8) * 255                      # 腹と胸びれの白い部分は、明るい紙を重ねる
        mb = np.zeros((H, W), np.uint8); mb[max(0, y0):y0 + h, max(0, x0):x0 + w] = belly[max(0, -y0):H - y0, max(0, -x0):W - x0]
        mb = cv2.morphologyEx(mb, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); layer(b, mb, tuple(np.array(col) * .4 + np.array([.55, .62, .64]) * .6), 2, .2)
    for i in range(40):                                                                          # 泡：丸い切り抜き
        x, y, r = 1150 + 30 * math.sin(i * .9), 520 - i * 13, 3 + (i % 5)
        m = np.zeros((H, W), np.uint8); cv2.circle(m, (int(x), int(y)), int(r), 255, 2, cv2.LINE_AA); layer(b, m, (.85, .93, .94), 1, .1)
    return finish(b)
def deep():
    b = np.zeros((H, W, 3), np.float32) + np.array([.035, .06, .085], np.float32)
    cols = [(.05, .08, .11), (.07, .10, .12), (.09, .11, .12)]
    for k, c in enumerate(cols): layer(b, wave_band(700 + k * 60, 14, k * 2.1, .003), c, 6, .5)
    import whalefall as WF
    m = np.zeros((H, W), np.float32); WF.H, WF.W = H, W
    tmp = np.zeros((H, W, 3), np.float32); WF.skeleton(tmp, 960, 770, 1300, 1.0, (1, 1, 1)); bm = (tmp[..., 0] > .35).astype(np.uint8) * 255
    layer(b, bm, (.80, .77, .68), 5, .55)
    mat = np.zeros((H, W), np.uint8)                                                              # 骨の上の細菌のマット（白とピンクの紙片）
    for _ in range(70):
        x = R.uniform(400, 1600); y = 772 + R.normal(0, 8); cv2.ellipse(mat, (int(x), int(y)), (int(R.uniform(8, 26)), int(R.uniform(3, 7))), R.uniform(-10, 10), 0, 360, 255, -1, cv2.LINE_AA)
    mat &= cv2.dilate(bm, np.ones((9, 9), np.uint8)); layer(b, mat, (.93, .78, .80), 1, .15)
    pl = np.zeros((H, W), np.uint8)                                                               # ホネクイハナムシ：赤い小さな羽
    for _ in range(160):
        x = R.uniform(420, 1580); y = 770 - 1300 * .02 * math.sin(math.pi * min(1, max(0, (x - 544) / 1040))) - 6; a = R.uniform(-.5, .5)
        cv2.line(pl, (int(x), int(y)), (int(x + 6 * math.sin(a)), int(y - 10 * math.cos(a))), 255, 2, cv2.LINE_AA)
    layer(b, pl, (.72, .16, .18), 1, .1)
    def sil(pts, col, sh=4):
        mm = np.zeros((H, W), np.uint8); cv2.fillPoly(mm, [np.array(pts, np.int32)], 255, cv2.LINE_AA); layer(b, mm, col, sh, .4)
    for (x, y, s, d) in ((520, 640, 1.0, 1), (1480, 600, 1.3, -1), (1180, 520, .8, 1)):         # ソコダラ（大きな頭、細くとがる尾）
        pts = [(x, y), (x + d * 40 * s, y - 22 * s), (x + d * 90 * s, y - 14 * s), (x + d * 200 * s, y - 2 * s), (x + d * 92 * s, y + 10 * s), (x + d * 40 * s, y + 18 * s)]; sil(pts, (.20, .24, .26))
    for (x, y, s) in ((700, 806, 1.0), (1320, 812, .8)):                                        # コシオリエビ（細長いはさみ）
        mm = np.zeros((H, W), np.uint8); cv2.ellipse(mm, (x, y), (int(16 * s), int(9 * s)), 0, 0, 360, 255, -1, cv2.LINE_AA)
        for k in (-1, 1): cv2.line(mm, (x + k * int(10 * s), y - 3), (x + k * int(46 * s), y - int(18 * s)), 255, 3, cv2.LINE_AA)
        for l in range(4): cv2.line(mm, (x - 10 + l * 7, y + 4), (x - 14 + l * 9, y + 14), 255, 2, cv2.LINE_AA)
        layer(b, mm, (.62, .30, .26), 3, .3)
    for (x, y) in ((1640, 330), (380, 280)):                                                     # クラゲ：半透明の紙（重ねると透ける）
        mm = np.zeros((H, W), np.uint8); cv2.ellipse(mm, (x, y), (40, 30), 0, 180, 360, 255, -1, cv2.LINE_AA)
        for q in range(6): cv2.polylines(mm, [np.array([(x - 30 + q * 12 + 6 * math.sin(s / 3 + q), y + s * 7) for s in range(16)], np.int32)], False, 255, 2, cv2.LINE_AA)
        mf = cv2.GaussianBlur(mm.astype(np.float32) / 255, (0, 0), .8) * .35; b += mf[..., None] * np.array([.55, .70, .85], np.float32)
    dots = np.zeros((H, W), np.uint8)
    for _ in range(140): cv2.circle(dots, (int(R.uniform(0, W)), int(R.uniform(0, 700))), 1, 255, -1, cv2.LINE_AA)
    b += (cv2.GaussianBlur(dots.astype(np.float32) / 255, (0, 0), 1.5) * .9)[..., None] * np.array([.5, .8, .9], np.float32)   # 遠くの小さな光
    return finish(b)
if __name__ == "__main__":
    for name, f in (("paper_alive", alive), ("paper_deep", deep)):
        img = f(); cv2.imwrite(f"{BD}/{name}.png", (np.clip(img, 0, 1) ** (1 / 1.0) * 255)[..., ::-1].astype(np.uint8)); print(f"{BD}/{name}.png")
