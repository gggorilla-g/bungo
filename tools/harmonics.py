# harmonics.py — 1つの音の中に、9つの形。倍音を1つずつ鳴らすと、角が1つずつ増える（縦のショート）
#   持ち主 11/30：resonara1 のリール（「9 tones, 9 shapes」：ソルフェジオ周波数ごとに円の中の星形が描かれ、最後に9つ全部が重なる）の録画 →「ほい」
#   まねたのは仕組みと見せ方だけ（黒地に細い光の線、円の中の星形、最後に全部重ねる）。ソルフェジオ周波数は根拠のない効果をうたうので使わない
#   中身（事実）：ド（65.4Hz）の倍音。n 倍の高さの音を鳴らすと、角が n 個の形（n=1 円、2 直径、3 三角形、4 四角形、5〜9 星形 {n/k}）
#     鳴らした倍音は消さずに少しずつ重ねていく。最後に9つ全部 → 9つの音が溶けて「1つの低いド」に聞こえる（楽器の音色が倍音の重なりでできている、のと同じ）
#   python3 tools/harmonics.py stills ／ all（LANG_OUT=en で英語）→ output/harmonics1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
F0 = 65.406                                   # ド（C2）
NS = 9; STEP = 2.3; T0 = 1.0; TFIN = T0 + NS * STEP; DUR = TFIN + 7.0; NF = int(DUR * FPS)
CX, CY, R = W / 2, 1000, 400
STAR = {1: None, 2: None, 3: 1, 4: 1, 5: 2, 6: 2, 7: 3, 8: 3, 9: 4}    # {n/k}：k 個とびに結ぶ
NAME_JA = ["ド", "ド", "ソ", "ド", "ミ", "ソ", "シ♭に近い音", "ド", "レ"]; NAME_EN = ["C", "C", "G", "C", "E", "G", "near B♭", "C", "D"]
def col(n):   # 暖色 → 紫
    u = (n - 1) / 8; a, b, c = np.array([255, 176, 90.]), np.array([250, 150, 170.]), np.array([180, 140, 255.])
    v = a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1); return v / 255
def shape_pts(n, rot=0.0):
    """形の線（順にたどる点の列）を返す。n=1 は円、n=2 は直径、3 以上は {n/k}"""
    if n == 1: th = np.linspace(0, 2 * np.pi, 200); return [np.stack([CX + R * np.cos(th), CY + R * np.sin(th)], 1)]
    if n == 2: return [np.array([[CX, CY - R], [CX, CY + R]])]
    k = STAR[n]; g = math.gcd(n, k); out = []
    for s in range(g):
        idx = [(s + j * k) % n for j in range(n // g + 1)]
        out.append(np.array([[CX + R * math.cos(-math.pi / 2 + 2 * math.pi * i / n + rot), CY + R * math.sin(-math.pi / 2 + 2 * math.pi * i / n + rot)] for i in idx]))
    return out
def flower(n):   # 中の模様：半径 R/2 の円を n 個、中心を R/2 の円の上にならべる（n>=3）
    if n < 3: return []
    return [(CX + R / 2 * math.cos(-math.pi / 2 + 2 * math.pi * i / n), CY + R / 2 * math.sin(-math.pi / 2 + 2 * math.pi * i / n)) for i in range(n)]
def polyline_partial(pl, u):
    """点の列の、はじめから u（0..1）の長さぶん"""
    seg = np.linalg.norm(np.diff(pl, axis=0), axis=1); L = seg.sum() * u; out = [pl[0]]
    for j, s_ in enumerate(seg):
        if L <= 0: break
        if s_ <= L: out.append(pl[j + 1]); L -= s_
        else: out.append(pl[j] + (pl[j + 1] - pl[j]) * L / s_); L = 0
    return np.array(out)
BG = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG += (np.exp(-((xx - CX) ** 2 + (yy - CY) ** 2) / (2 * 520 ** 2)) * .05)[..., None] * np.array([.6, .5, .9], np.float32)

def draw_layer(lay, n, u, a):
    c = tuple(float(v) * a for v in col(n)); S = 16
    ring = np.linspace(0, 2 * np.pi, 160)
    for (fx, fy) in flower(n):   # 中の円（細く、うすく）
        pts = np.stack([fx + R / 2 * np.cos(ring), fy + R / 2 * np.sin(ring)], 1)
        pp = polyline_partial(pts, min(1, u * 1.4)); cv2.polylines(lay, [(pp * S).round().astype(np.int32)], False, tuple(v * .45 for v in c), 2, cv2.LINE_AA, 4)
    for pl in shape_pts(n):
        pp = polyline_partial(pl, u)
        if len(pp) > 1: cv2.polylines(lay, [(pp * S).round().astype(np.int32)], False, c, 4, cv2.LINE_AA, 4)
    if n >= 3 and u >= 1:
        for pl in shape_pts(n):
            for p in pl: cv2.circle(lay, (int(p[0] * S), int(p[1] * S)), 7 * S, c, -1, cv2.LINE_AA, 4)

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); lay = np.zeros_like(buf)
    cur = int(min(NS, max(1, (t - T0) // STEP + 1))) if t >= T0 else 0
    if t < TFIN:
        if cur >= 1:
            u = min(1, (t - T0 - (cur - 1) * STEP) / (STEP * .65)); fade = 1.0
            if cur > 1: draw_layer(lay, cur - 1, 1, .22 * (1 - T.sstep(T0 + (cur - 1) * STEP, T0 + (cur - 1) * STEP + .6, t)))
            draw_layer(lay, cur, u, 1.0)
        cv2.circle(lay, (int(CX * 16), int(CY * 16)), int(R * 16), (.35, .30, .40), 2, cv2.LINE_AA, 4)
    else:   # 9つ全部を重ねる（ゆっくり回る）
        e = t - TFIN
        for n in range(1, NS + 1): draw_layer(lay, n, min(1, e * 1.2 / (1 + .08 * n)), .85)
        M = cv2.getRotationMatrix2D((CX, CY), e * 4, 1 + .03 * math.sin(e * 1.3)); lay = cv2.warpAffine(lay, M, (W, H))
    glow = cv2.GaussianBlur(lay, (0, 0), 9) * 1.3 + cv2.GaussianBlur(lay, (0, 0), 28) * .9
    buf = 1 - (1 - buf) * (1 - np.clip(lay + glow, 0, 1))
    def draw(d):
        T.fit_text(d, (W / 2, 160), T.tr("1つの音の中に、9つの形", "9 shapes inside one note"), 64, 960, (255, 214, 140, 255))
        T.fit_text(d, (W / 2, 245), T.tr("倍音を1つずつ鳴らすと？（イヤホン推奨）", "Play its overtones one by one (headphones on)"), 46, 960, (236, 232, 240, 255))
        if 1 <= cur and t < TFIN:
            n = cur; hz = F0 * n; nm = (NAME_JA if T.LANG == "ja" else NAME_EN)[n - 1]
            d.text((W / 2, 1520), T.tr(f"{n}倍　{hz:.0f} Hz", f"x{n}   {hz:.0f} Hz"), font=T.fnt(64), fill=tuple(int(v * 255) for v in col(n)) + (255,), anchor="mm")
            d.text((W / 2, 1600), T.tr(f"音名：{nm}", f"Note: {nm}"), font=T.fnt(40, False), fill=(214, 210, 224, 255), anchor="mm")
        if t >= TFIN:
            a = int(255 * min(1, (t - TFIN) / .5)); T.fit_text(d, (W / 2, 1540), T.tr("9つ全部を、同時に鳴らすと…", "All nine at once..."), 56, 960, (255, 226, 170, a))
            if t >= TFIN + 2.2:
                a2 = int(255 * min(1, (t - TFIN - 2.2) / .5)); T.fit_text(d, (W / 2, 1630), T.tr("溶けあって、1つの低いドに聞こえる", "they blend into one low C"), 52, 960, (240, 236, 246, a2))
                T.fit_text(d, (W / 2, 1712), T.tr("楽器の音色も、この倍音の重なりでできている", "That stack of overtones is what gives an instrument its tone"), 36, 960, (190, 186, 204, a2), bold=False)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .4, t), 1 - T.sstep(DUR - .8, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    N = int(SR * DUR); tt = np.arange(N) / SR; x = np.zeros(N, np.float64)
    for n in range(1, NS + 1):
        ts = T0 + (n - 1) * STEP; f = F0 * n
        env = np.clip((tt - ts) / .04, 0, 1)                                         # 入り
        solo = np.exp(-np.clip(tt - ts, 0, None) / 1.6)                               # 鳴らした直後は大きく、だんだん下がって…
        keep = .22                                                                    # …うしろで小さく鳴り続ける（重なっていく）
        lvl = (keep + (1 - keep) * solo) * env
        uu = np.clip((tt - TFIN) / 1.2, 0, 1); fin = uu * uu * (3 - 2 * uu) * (1.0 / n ** .7 - keep)  # 最後：9つを、のこぎり波に近い強さで同時に
        amp = (lvl + fin) * (1 / (1 + .15 * (n - 1)))
        x += amp * np.sin(2 * np.pi * f * tt + n * .7)
    x *= np.minimum(1, (DUR - tt) / 2.5).clip(0, 1) * np.minimum(1, tt / .3)
    x = x / (np.sqrt((x[x != 0] ** 2).mean()) + 1e-9) * .16; x = np.tanh(x * 1.2) / 1.2
    st = np.stack([x, x], 1)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_harmonics", exist_ok=True)
    if cmd == "stills": print(T.stills(NF, make_frame, "build_harmonics/s", at=(.06, .25, .45, .65, .8, .95))); sys.exit()
    out = f"output/harmonics1_{T.LANG}.mp4"; audio("build_harmonics/a.wav"); T.encode(NF, make_frame, "build_harmonics/a.wav", out); print(out)
