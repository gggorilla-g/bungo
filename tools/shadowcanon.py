# shadowcanon.py — 影のカノン。旋律の形をした物は1つだけ。明かりを3つ灯すと影が3つにずれ、壁の線を2小節ずつおくれて通る＝カノン
#   12/31 持ち主「もっと革新的なコンセプトに基づいたビジュアルアイデア」→ 案A「影のカノン」→「Aで」
#   きまり（全部、光の幾何から出る）：
#     ・玉1つ＝音1つ。棒の高さ＝音の高さ、並びの間隔＝時間。物は左へ同じ速さで流れる
#     ・壁の影の位置 = M*物の位置 - (M-1)*明かりの位置。だから明かりを D/(M-1) ずつ離すと、影はちょうど2小節（8拍）ぶんずつずれる
#     ・明かりは赤・緑・青に近い3色で、合わせると白。影はその色が抜けた色（青緑・赤紫・黄）になり、重なるほど暗い
#   python3 tools/shadowcanon.py still out.jpg 拍 灯っている数
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import canonfull as F
from PIL import Image
W, H, SS = 1080, 1920, 2
DOBJ, LZ, LY, SPAN = 260.0, 450.0, 40.0, 520.0; M = LZ / (LZ - DOBJ); V = SPAN / M / 8      # V：1拍で物が進む長さ
LX = [SPAN / (M - 1), 0.0, -SPAN / (M - 1)]      # 右の明かりの影が先頭
LC = np.array([[1.0, .20, .09], [.10, .62, .16], [.06, .28, 1.0]], np.float32)
CAMZ, CAMY, BASE = 2600.0, 620.0, 1590.0; RB = 8.6; NS = F.notes(1.0); YP = lambda m: 176 + (m - 55) * 262 / 31
def notes_at(b): return [((n[0] - b) * V, YP(n[3]), n) for n in NS if abs(n[0] - b) * V < 760]
def blur_mask(q, sc=2.0):      # 物を正面から見た形（影の元）。明かりには少し大きさがあるので、ふちをぼかす
    w, h = int(1600 * sc), int(480 * sc); m = np.zeros((h, w), np.uint8); f = lambda x, y: (int((x + 800) * sc * 16), int((480 - y) * sc * 16))
    for x, y, _ in q: cv2.line(m, f(x, 0), f(x, y), 120, 1, cv2.LINE_AA, 4); cv2.circle(m, f(x, y), int(RB * sc * 16), 255, -1, cv2.LINE_AA, 4)
    cv2.rectangle(m, (0, int((480 - 60) * sc)), (w, int((480 - 55) * sc)), 255, -1); return cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), .9 * sc)
def frame(b, on=3):
    q = notes_at(b); mk = blur_mask(q); w, h = W * SS, H * SS; xs = ((np.arange(w) + .5) / SS - W / 2).astype(np.float32); ys = ((np.arange(h) + .5) / SS).astype(np.float32); dx, dy = np.meshgrid(xs, (BASE - CAMY) - ys); dy = dy.astype(np.float32)      # 画面＝壁の上の寸法
    # 壁（z=0）か床（y=0）
    wy = CAMY + dy; fl = wy < 0; tf = np.where(fl, CAMY / np.maximum(-dy, 1e-3), 1.0); px, py, pz = dx * tf, np.where(fl, 0, wy), np.where(fl, CAMZ * (1 - tf), 0); out = np.zeros((h, w, 3), np.float32); alb = np.where(fl[..., None], np.array([.50, .47, .44], np.float32), np.array([.86, .84, .80], np.float32))
    rng = np.random.default_rng(2); g = cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (0, 0), 3), (w, h)) * .10 + cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .8), (w, h)) * .025; alb = alb * (1 + g)[..., None]
    cov = lambda x, y: cv2.remap(mk, ((x + 800) * 2).astype(np.float32), ((480 - y) * 2).astype(np.float32), cv2.INTER_LINEAR, borderValue=0)
    for i in range(on):
        ex, ey, ez = LX[i] - px, LY - py, LZ - pz; d = np.sqrt(ex * ex + ey * ey + ez * ez); nl = np.where(fl, ey, ez) / d; s = (DOBJ - pz) / np.where(np.abs(ez) < 1e-3, 1e-3, ez); hit = (s > 0) & (s < 1); sh = np.where(hit, cov(px + ex * s, py + ey * s), 0); I = np.maximum(nl, 0) * 1.18 * (620 / (d + 170)) ** 1.35; I = np.where(fl & (pz > LZ - 26), I * 0, I); out += alb * LC[i] * (I * (1 - sh))[..., None]
    ao = np.exp(-np.abs(np.where(fl, pz, wy)) / 40) * .35; out *= (1 - ao)[..., None]; out += alb * .012
    sc = CAMZ / (CAMZ - DOBJ); P = lambda x, y, z: ((W / 2 + x * CAMZ / (CAMZ - z)) * SS, (BASE - CAMY - (y - CAMY) * CAMZ / (CAMZ - z)) * SS)
    def lit(n, p, base, spec):      # 物の表面の明るさ（明かりは物の向こう側＝壁側でなく手前の床にある）
        c = np.zeros(n.shape, np.float32); v = np.array([0, 0, 1.0])
        for i in range(on): l = np.array([LX[i] - p[0], LY - p[1], LZ - p[2]]); d = np.linalg.norm(l); l /= d; k = np.clip(n @ l, 0, 1); hv = (l + v) / np.linalg.norm(l + v); c += base * LC[i] * (k * 2.0 * (620 / (d + 170)) ** 1.35)[..., None] + LC[i] * (np.clip(n @ hv, 0, 1) ** 60 * spec)[..., None]
        return c + base * .02
    a, e = P(-900, 60, DOBJ), P(900, 55, DOBJ); y0, y1 = int(a[1]), int(e[1]); X = np.arange(w); wx = (X / SS - W / 2) / sc; r = np.zeros((w, 3), np.float32)
    for i in range(on): r += LC[i] * (2.0 * (190 / np.sqrt((LX[i] - wx) ** 2 + 190 ** 2 + 45 ** 2)) ** 2.2)[:, None]
    out[y0:y1] = (r * np.array([.42, .27, .15]))[None] * np.linspace(.75, 1.15, y1 - y0)[:, None, None] + .004      # 横木
    for x, y, n in q:
        cx, cy = P(x, y, DOBJ); x0, ya, yb = int(cx), int(cy), int(P(x, 60, DOBJ)[1])
        if not 3 < x0 < w - 40: continue
        col = lit(np.array([[-.5, 0, .85], [.1, 0, .99], [.6, 0, .8]], np.float32), (x, (y + 92) / 2, DOBJ), np.array([.55, .40, .20], np.float32), .9); out[ya:yb, x0 - 1:x0 + 2] = col[None]
        R = RB * sc * SS; k = int(R) + 2; yy, xx = np.mgrid[-k:k + 1, -k:k + 1].astype(np.float32); X0, Y0 = int(cx) - k, int(cy) - k
        if X0 < 0 or X0 + 2 * k + 1 > w: continue
        u, v = (xx) / R, -(yy) / R; rr = u * u + v * v; nz = np.sqrt(np.clip(1 - rr, 0, 1)); nn = np.stack([u, v, nz], -1); al = np.clip((1 - np.sqrt(rr)) * R + .5, 0, 1)[..., None]; c = lit(nn, (x, y, DOBJ), np.array([.80, .77, .72], np.float32), .5); t = out[Y0:Y0 + 2 * k + 1, X0:X0 + 2 * k + 1]; t[:] = t * (1 - al) + c * al
    # 明かり（手前から見た灯体の背中。前のふちだけ光る）
    for i in range(3):
        cx, cy = P(LX[i], LY, LZ); s_ = SS * CAMZ / (CAMZ - LZ); im = np.zeros((h, w), np.float32); cv2.circle(im, (int(cx), int(cy - 3 * s_)), int(21 * s_), 1, -1, cv2.LINE_AA)
        if i < on: gl = np.zeros((h // 8, w // 8), np.float32); cv2.circle(gl, (int(cx / 8), int((cy - 5 * s_) / 8)), int(20 * s_ / 8), 1, -1, cv2.LINE_AA); out += cv2.resize(cv2.GaussianBlur(gl, (0, 0), 7), (w, h))[..., None] * LC[i] * .9; out[:] = out * (1 - im[..., None]) + LC[i] * im[..., None] * 1.5
        bd = np.zeros((h, w), np.float32); cv2.circle(bd, (int(cx), int(cy)), int(20 * s_), 1, -1, cv2.LINE_AA); cv2.rectangle(bd, (int(cx - 5 * s_), int(cy)), (int(cx + 5 * s_), int(cy + 40 * s_)), 1, -1); cv2.rectangle(bd, (int(cx - 17 * s_), int(cy + 36 * s_)), (int(cx + 17 * s_), int(cy + 41 * s_)), 1, -1); sd = np.clip(.022 + .02 * (cx - dx * SS - w / 2) / (20 * s_), .008, .05); out[:] = out * (1 - bd[..., None]) + sd[..., None] * bd[..., None]
    # 壁の線（ここを影の玉が通ると鳴る）
    lx = w // 2; ya, yb = int(430 * SS), int(1290 * SS); fade = np.minimum(1, np.minimum(np.arange(yb - ya), np.arange(yb - ya)[::-1]) / (70 * SS))[:, None, None]; out[ya:yb, lx - 1:lx + 2] = out[ya:yb, lx - 1:lx + 2] * (1 - fade * .8) + np.array([1.5, 1.42, 1.25]) * fade * .8
    o = cv2.resize(out, (W, H), interpolation=cv2.INTER_AREA); o = 1 - np.exp(-o * 1.15); o = np.clip(o, 0, 1) ** (1 / 2.2); vg = 1 - .35 * np.clip(np.hypot((np.arange(W)[None] - 540) / 760, (np.arange(H)[:, None] - 1000) / 1180) - .45, 0, 1); o = o * vg[..., None] + rng.normal(0, .006, (H, W, 1)); return (np.clip(o, 0, 1) * 255).astype(np.uint8)
if __name__ == "__main__":
    if sys.argv[1] == "still": Image.fromarray(frame(float(sys.argv[3]), int(sys.argv[4]))).save(sys.argv[2], quality=94)
