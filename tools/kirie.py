# kirie.py — 切り絵の画面を速く作るための部品（whalefall の長尺用）。持ち主の決まり：文字は出さない／チープな動きはしない
#   背景の紙の層：1回だけ横長の帯（色＋影つき）を作り、毎コマは横にずらして切り出すだけ（視差）
#   動く物の紙：影やぼかしは、その物のまわりの四角の中だけで計算する
import math
import numpy as np, cv2
W, H = 1920, 1080
R = np.random.default_rng(4)
def paper_tex():
    n = R.normal(0, 1, (H // 2, W // 2)).astype(np.float32); f = cv2.GaussianBlur(n, (0, 0), .8) * .6 + cv2.GaussianBlur(n, (0, 0), 3) * .8
    fib = np.zeros((H // 2, W // 2), np.float32)
    for _ in range(900):
        x, y = R.uniform(0, W // 2), R.uniform(0, H // 2); a = R.uniform(0, math.pi); l = R.uniform(4, 18)
        cv2.line(fib, (int(x), int(y)), (int(x + l * math.cos(a)), int(y + l * math.sin(a))), 1.0, 1, cv2.LINE_AA)
    return cv2.resize(f * .025 + fib * .02, (W, H))
TEX = paper_tex(); TEXM = (1 + TEX)[..., None].astype(np.float32); TEXA = (TEX * .2)[..., None].astype(np.float32)
def finish(buf): return np.clip(buf * TEXM + TEXA, 0, 1)
class Band:                                   # 波打つ紙の帯（下まで塗る）。period ピクセルでくり返す横長の帯を先に作る
    def __init__(self, y0, amp, col, k=.004, seed=0, shadow=5, sh_a=.25, period=None):
        self.period = period or int(round(2 * math.pi / k)) * 3; Wp = W + self.period
        xs = np.arange(0, Wp + 8, 4, dtype=np.float32); ph = seed * 1.7
        ys = y0 + amp * np.sin(xs * k + ph) + amp * .4 * np.sin(xs * k * 3 + ph * 1.3)      # 3倍の波数で、period でつながる
        m = np.zeros((H, Wp), np.uint8); cv2.fillPoly(m, [np.concatenate([np.stack([xs, ys], 1), [[Wp, H], [0, H]]]).astype(np.int32)], 255, cv2.LINE_AA)
        a = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), .7)
        s = cv2.GaussianBlur(np.roll(a, shadow, 0), (0, 0), max(shadow, 1) * .8) * sh_a; s[:shadow] = 0
        self.a = a; self.s = s; self.col = np.array(col, np.float32); self.y0 = y0
    def draw(self, buf, off, col=None, dy=0):
        o = int(off) % self.period; a = self.a[:, o:o + W]; s = self.s[:, o:o + W]
        if dy: a = np.roll(a, int(dy), 0); s = np.roll(s, int(dy), 0)
        c = self.col if col is None else np.array(col, np.float32)
        buf *= (1 - s)[..., None]; buf += (c - buf) * a[..., None]
def bbox(mask, pad):
    ys, xs = np.nonzero(mask)
    if len(ys) == 0: return None
    return max(0, ys.min() - pad), min(H, ys.max() + pad + 1), max(0, xs.min() - pad), min(W, xs.max() + pad + 1)
def layer(buf, mask, col, shadow=6, sh_a=.35, bb=None):     # 動く物の紙：まわりの四角だけで影とぼかし
    bb = bb or bbox(mask, shadow * 3 + 6)
    if bb is None: return
    y0, y1, x0, x1 = bb; m = cv2.GaussianBlur(mask[y0:y1, x0:x1].astype(np.float32) / 255, (0, 0), .7); sub = buf[y0:y1, x0:x1]
    if sh_a > 0 and shadow > 0:
        s = cv2.GaussianBlur(np.roll(np.roll(m, shadow, 0), shadow // 2, 1), (0, 0), shadow * .8) * sh_a; sub *= (1 - s)[..., None]
    sub += (np.array(col, np.float32) - sub) * m[..., None]
    e = np.clip(m - cv2.GaussianBlur(m, (0, 0), 1.5), 0, 1) * .04; sub += e[..., None]
def rays(buf, t, strength=.13, drift=14):     # 光のすじ（明るい紙の細長い切り抜き）。先に作った帯を横にずらすだけ
    global _RAY
    if "_RAY" not in globals():
        Wp = W + 2400; rm = np.zeros((H // 2, Wp // 2), np.uint8)
        for i in range(int(Wp / 265) + 2):
            x0 = (i * 265 + 40 * math.sin(i * 2.3)) / 2; w0 = (18 + 30 * ((i * 5) % 4) / 3) / 2
            cv2.fillPoly(rm, [np.array([[x0, 0], [x0 + w0, 0], [x0 + w0 * 3.2 + 95, H // 2], [x0 + 75, H // 2]], np.int32)], 255, cv2.LINE_AA)
        r = cv2.GaussianBlur(rm.astype(np.float32) / 255, (0, 0), 1) * np.linspace(1, 0, H // 2)[:, None]
        _RAY = cv2.resize(r, (Wp, H)); globals()["_RAY"] = _RAY
    o = int(t * drift) % 2400; buf += (_RAY[:, o:o + W] * strength)[..., None]
