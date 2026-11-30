# spiral.py — 天の川を進む太陽系。らせんは本当はどう見える？（縦のショート）
#   持ち主 11/30：「天の川をらせんで進む太陽系」の画面（惑星が輪を描きながら太陽についていく絵）を見せて「作って」
#   ひねり（事実）：太陽が天の川を回る速さは秒速 約220km、地球の公転は秒速 約30km。本当の比率だと、惑星の通り道は輪ではなく「ほぼまっすぐな波線」になる
#     1) 止まった太陽のまわりを惑星が回る → 2) 太陽が動き出すと、らせんの輪 → 3) 本当の速さまで上げると、輪がのびて波線に → 4) 天の川を1周するのに 約2億3000万年
#   向き：惑星の公転面は、天の川の面に対して約60°かたむいている（ここでは、太陽の進む向きと公転面の軸のなす角を 30° とした簡略）
#   距離・大きさは実際の比（水星〜木星の軌道半径の比）。玉の大きさだけ見やすく大きく。時間は 1年＝2秒
#   音：惑星が1周するたびに1音（内側ほど高い）。うしろにカノンの和音
#   python3 tools/spiral.py stills ／ all（LANG_OUT=en で英語）→ output/spiral1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
YRS = 2.0                                  # 1年 ＝ 2秒
PL = [("水星", "Mercury", .387, .241, (190, 180, 170)), ("金星", "Venus", .723, .615, (236, 200, 140)), ("地球", "Earth", 1.0, 1.0, (100, 160, 236)),
      ("火星", "Mars", 1.524, 1.881, (226, 120, 90))]   # 木星は外すぎて、内側の輪が小さくなるので入れない
VREAL = 220 / 4.74                         # 秒速220km ＝ 約46 AU／年
T1, T2, T3, DUR = 4.0, 11.0, 21.0, 30.0    # 動き出す・らせん・本当の速さに達する・終わり
NF = int(DUR * FPS)
TILT = math.radians(30)                    # 進む向きと、公転面の軸のなす角

def vsun(t):   # 太陽の速さ（AU／年）。0 → らせんが見える速さ → 本当の速さ
    if t < T1: return 0.0
    if t < T2: return 1.6 * T.sstep(T1, T1 + 2.5, t)
    return 1.6 + (VREAL - 1.6) * T.sstep(T2, T3, t) ** 2
# 太陽の位置（x＝進む向き）を時間で積分
_ts = np.linspace(0, DUR, int(DUR * 240) + 1); _v = np.array([vsun(t) for t in _ts]); _x = np.concatenate([[0], np.cumsum((_v[1:] + _v[:-1]) / 2 * np.diff(_ts) / YRS)])
def sunx(t): return float(np.interp(t, _ts, _x))
def pos(k, t):
    """惑星 k の、天の川の中での位置（AU）。公転面は x 軸（進む向き）から 30° かたむいた軸のまわり"""
    _, _, a, P, _ = PL[k]; th = 2 * math.pi * (t / YRS) / P + k * 1.3
    u, w = a * math.cos(th), a * math.sin(th)      # 公転面の中の座標
    # 公転面の軸 n = (cos TILT, 0, sin TILT)。面の2つの向き e1 = (−sin TILT, 0, cos TILT), e2 = (0, 1, 0)
    return np.array([sunx(t) - u * math.sin(TILT), w, u * math.cos(TILT)])
def scale_at(t):   # 1 AU が何 px か。速くなるほど引いて、通り道が画面に収まるように
    s0 = 230.0; v = vsun(t)
    return s0 / (1 + v / 6.0) if t < T2 else s0 / (1 + v / 6.0)
YAW, PITCH = math.radians(38), math.radians(22)
def proj(p, c, s):
    x, y, z = p - c
    x1 = x * math.cos(YAW) - z * math.sin(YAW); z1 = x * math.sin(YAW) + z * math.cos(YAW)
    y1 = y * math.cos(PITCH) - z1 * math.sin(PITCH)
    return W * .62 + x1 * s, 1000 - y1 * s
BG = T.background((W / 2, 900))
_r = np.random.default_rng(3); STARS = np.stack([_r.uniform(0, W, 500), _r.uniform(0, H, 500), _r.uniform(.15, 1, 500) ** 2], 1)
SPR = [T.sprite(c, r) for (_, _, _, _, c), r in zip(PL, (10, 13, 14, 12))]; SUN = T.sprite((255, 214, 120), 26); GL = T.glow(60)

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); s = scale_at(t); c = np.array([sunx(t), 0, 0])
    for x_, y_, b in STARS: buf[int(y_), int(x_)] += .5 * b   # 星（動かない遠くの星）
    TR = 3.2 if t < T2 else 3.2 + 2.8 * T.sstep(T2, T3, t)    # 通り道を何秒ぶん残すか
    lay = np.zeros_like(buf)
    for k in range(len(PL)):
        ts = np.arange(max(0, t - TR), t + 1e-6, 1 / 60); pts = np.array([proj(pos(k, tt), c, s) for tt in ts])
        if len(pts) < 2: continue
        col = np.array(PL[k][4], np.float32) / 255; n = len(pts)
        for j in range(1, n, 2):
            a = (j / n) ** 1.3 * .85; p0, p1 = pts[j - 1], pts[min(n - 1, j + 1)]
            cv2.line(lay, (int(p0[0] * 16), int(p0[1] * 16)), (int(p1[0] * 16), int(p1[1] * 16)), tuple(float(v) * a for v in col), 3, cv2.LINE_AA, 4)
    buf += lay   # 通り道は足し算で重ねる（薄いところが黒い線にならないように）
    sx, sy = proj(c, c, s); T.add_glow(buf, GL, sx, sy, (255, 200, 120), .45); T.blit(buf, SUN, sx, sy)
    labels = []
    for k in range(len(PL)):
        px, py = proj(pos(k, t), c, s); T.blit(buf, SPR[k], px, py); labels.append((px, py, PL[k][0 if T.LANG == "ja" else 1]))
    v = vsun(t); kms = v * 4.74; yr = t / YRS
    def draw(d):
        T.fit_text(d, (W / 2, 150), T.tr("天の川を進む太陽系", "The Solar System moving through the Milky Way"), 62, 960, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 232), T.tr("惑星の通り道は、本当はどう見える？", "What do the planets' paths really look like?"), 52, 960, (240, 240, 236, 255))
        for px, py, nm in labels:
            if 0 < px < W and 0 < py < H and s > 70: d.text((px + 18, py - 20), nm, font=T.fnt(30, False), fill=(226, 228, 236, 220), anchor="lm")
        d.text((W / 2, 1600), T.tr(f"太陽の速さ　秒速 {kms:.0f} km", f"Sun's speed  {kms:.0f} km/s"), font=T.fnt(48), fill=(255, 226, 170, 255), anchor="mm")
        d.text((W / 2, 1672), T.tr(f"{yr:.1f} 年", f"{yr:.1f} years"), font=T.fnt(38, False), fill=(210, 212, 220, 255), anchor="mm")
        cap = None
        if T1 + .3 < t < T2 - .5: cap = T.tr("太陽も、天の川の中を動いている", "The Sun is moving too")
        elif T2 + .5 < t < T3: cap = T.tr("本当の速さ（秒速 約220km）まで上げると…", "Now at its real speed, about 220 km/s...")
        elif t >= T3 + .3 and t < T3 + 4.5: cap = T.tr("輪はのびて、ほぼまっすぐな波になる", "The loops stretch into almost straight waves")
        elif t >= T3 + 4.5: cap = T.tr("天の川を1周するのに、約2億3000万年", "One lap of the Milky Way: about 230 million years")
        if cap: T.fit_text(d, (W / 2, 1780), cap, 46, 960, (240, 240, 236, 255))
        d.text((W / 2, 1860), T.tr("距離は実際の比。玉の大きさだけ大きく描いています", "Distances to scale. Planet sizes enlarged"), font=T.fnt(26, False), fill=(150, 152, 162, 255), anchor="mm")
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    a = T.Audio(DUR, lo=60, hi=90, mat="bamboo", max_same=3, window=.03)
    pitch = [86, 81, 76, 72]
    for k, (_, _, _, P, _) in enumerate(PL):
        n = 1
        while n * P * YRS < DUR - .3: a.note(n * P * YRS - k * 1.3 / (2 * math.pi) * P * YRS % (P * YRS), pitch[k], vel=.6, pan=.3 + .1 * k); n += 1
    N_ = int(T.SR * DUR); under = K.pad([K.CANON[i % 8] for i in range(int(DUR / 2.5) + 2)], 2.5, DUR, .05)[:N_]
    return a.write(path, under=under.astype(np.float32))

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_spiral", exist_ok=True)
    if cmd == "stills": print(T.stills(NF, make_frame, "build_spiral/s", at=(.08, .3, .45, .6, .75, .95))); sys.exit()
    out = f"output/spiral1_{T.LANG}.mp4"; audio("build_spiral/a.wav"); T.encode(NF, make_frame, "build_spiral/a.wav", out); print(out)
