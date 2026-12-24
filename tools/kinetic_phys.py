# kinetic_phys.py — KINETIC CANON の運動の計算（12/24 持ち主の制作指示書）。長さ m・時間 s・g=9.8。30秒ループ
#   つながり：モーター → 円A(16回転) → X往復(cos)・Y往復(sin) に分岐。A の軸 → 傘歯車 3:4 → 円B(12回転、直交する面) → Z往復
#     X往復 → 振り子1(1.875秒) → 玉1を発射 → 階段5枚 → 壁 → 戻り坂 → 羽根車を45度押す＝和音が1つ進む → 昇降機の入口
#     Z往復 → 振り子2(2.5秒)   → 玉2を発射 → 階段9枚 → 樋 → 昇降機の入口（ここで合流）
#     Y往復 → 昇降機（玉をもとの高さへ持ち上げる＝エネルギーの補給）→ 3段で発射台1、2段で発射台2（また分岐）
import math, functools
import numpy as np
G = 9.8; TT = 30.0; TA, TB = 30 / 16, 30 / 12; WA, WB = 2 * math.pi / TA, 2 * math.pi / TB; BT = TA / 4; CHL = 3.75
RA, RBw = .30, .38; r, rb = .05, .065; A1, A2 = .14, .13
plen = lambda T, A: G * (T / (2 * math.pi) / (1 + A * A / 16 + 11 * A ** 4 / 3072)) ** 2   # 振幅の補正まで入れた長さ
L1, L2 = plen(TA, A1), plen(TB, A2); V1, V2 = A1 * WA * L1, A2 * WB * L2   # 最下点の速さ＝玉の発射の速さ（重いおもりが軽い玉を同じ速さで押し出す）
E1, E2 = .76, .70; Y0 = .35; XC, ZF, ZM = -.95, .35, .42; XA = -.35; XP = .30; XB = -1.25; XL1 = XP + rb + r
UP = 2 * RA                                        # 昇降機の1段
sm = lambda x: (lambda k: k * k * (3 - 2 * k))(min(1, max(0, x)))
class Path:   # 坂道。平面の折れ線（角を丸める）＋一定の加速（すべらず転がる球 a=5/7 g sinα）。高さは加速から決まる
    def __init__(s, pts, y1, T, v0=0.0, rnd=6):
        p = np.array(pts, float); q = [p[0]]
        for i in range(1, len(p) - 1): a, b, c = p[i - 1], p[i], p[i + 1]; d = min(.09, np.linalg.norm(a - b) * .45, np.linalg.norm(c - b) * .45); u, v = b + (a - b) / np.linalg.norm(a - b) * d, b + (c - b) / np.linalg.norm(c - b) * d; q += [(1 - k) ** 2 * u + 2 * k * (1 - k) * b + k * k * v for k in np.linspace(0, 1, rnd)]
        q.append(p[-1]); s.p = np.array(q); s.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.p, axis=0), axis=1))]); S = s.s[-1]; s.a = 2 * (S - v0 * T) / T ** 2; s.v0, s.T, s.S = v0, T, S; s.sin = s.a / (5 / 7 * G); s.tan = s.sin / math.sqrt(1 - s.sin ** 2); s.y1 = y1; s.y0 = y1 + S * s.tan
    def at(s, d): d = min(max(d, 0), s.S); return np.array([np.interp(d, s.s, s.p[:, 0]), s.y0 - d * s.tan, np.interp(d, s.s, s.p[:, 1])])
    def pos(s, t): t = min(max(t, 0), s.T); return s.at(s.v0 * t + .5 * s.a * t * t)
def stairs(v, tau, e, n):   # 水平に発射。最初の落下は tau/2、そのあと tau ごとに着地。段の高さは反発係数から決まる
    t, x, y, vd = tau / 2, v * tau / 2, -.5 * G * (tau / 2) ** 2, G * tau / 2; out = [(t, x, y, e * vd)]
    for _ in range(n - 1): vu = e * vd; vd = G * tau - vu; y += vu * tau - .5 * G * tau ** 2; x += v * tau; t += tau; out.append((t, x, y, e * vd))
    return out
N1, N2 = 5, 9; S1, S2 = stairs(V1, BT, E1, N1), stairs(V2, BT / 2, E2, N2)
LOAD1, LOAD2 = 5.15625, 3.28125; TOP1, TOP2 = LOAD1 + 2 * TA + TA / 2, LOAD2 + TA + TA / 2; CYC1, CYC2 = 11.25, 7.5
XL2, ZL2 = XB, None
# 坂1（昇降機の上 → 発射台1）、坂2（→ 発射台2）
R1 = Path([(XC, ZM), (XC + .16, .56), (XL1 - .02, .56), (XL1, ZF)], 0, 1.27); D1 = R1.y0; YL1 = Y0 + 3 * UP - D1; R1.y0 += YL1; R1.y1 = YL1
zend = S2[-1][1]
def fly2(YL):   # 最後の板から樋へ。樋は z=ZF（玉の中心）
    return None
TR2 = .27; ZL2 = ZF - (zend + V2 * TR2)            # 最後の着地から TR2 秒で樋へ入る
R2 = Path([(XC, ZM), (-1.07, .345), (-1.07, ZL2), (XB, ZL2)], 0, 1.27); D2 = R2.y0; YL2 = Y0 + 2 * UP - D2; R2.y0 += YL2; R2.y1 = YL2
yl = YL2 + S2[-1][2] + S2[-1][3] * TR2 - .5 * G * TR2 ** 2                   # 樋に着く高さ
TL2 = S2[-1][0] + TR2; CH2 = Path([(XB, ZF), (XC, ZF)], Y0, .78)                # 樋（着地の勢いは樋の壁で止まる）
FALL2 = yl - CH2.y0; tf = 0.0
if FALL2 > 0: vy = S2[-1][3] - G * TR2; tf = (vy + math.sqrt(vy * vy + 2 * G * FALL2)) / G   # まだ高ければ、そのまま落ちる（z は樋の壁で止まる）
YT2 = TL2 + tf
# 玉1：最後の板 → 壁（反発 .6）→ 戻り坂
XW = XL1 + S1[-1][1] + .13 + r; tw = (XW - r - (XL1 + S1[-1][1])) / V1; vx2 = -.6 * V1; TB1 = 5.03
def back():
    tl = .5
    for _ in range(60):
        x = XW - r + vx2 * (tl - tw); P = Path([(x, ZF), (XC, ZF)], Y0, TB1 - (S1[-1][0] + tl), -vx2); y = P.y0; y5 = YL1 + S1[-1][2]; vu = S1[-1][3]; tl += .5 * ((vu + math.sqrt(vu * vu + 2 * G * (y5 - y))) / G - tl)
    return tl, P
tl1, RB1 = back(); TLD = S1[-1][0] + tl1
def lift(t, load, n):   # 昇降機：上りは動く棚、下りのあいだは固定の棚で待つ
    u = t - load; j = min(int(u // TA), n - 1); f = u - j * TA; hw = .10
    w = sm((f + hw) / (2 * hw)) if f < TA / 4 else (1 - sm((f - TA / 2 + hw) / (2 * hw)) if j < n - 1 else 1)
    if f > TA - hw and j < n - 1: w = sm((f - TA + hw) / (2 * hw)); 
    ym = Y0 + UP * j + RA * (1 - math.cos(WA * f)); yf = Y0 + UP * (j + (1 if f > TA / 4 else 0)); 
    if f > TA * .75 and j < n - 1: ym = Y0 + UP * (j + 1) + RA * (1 - math.cos(WA * (f - TA)))
    return np.array([XC, yf + w * (ym - yf), ZF + (ZM - ZF) * w])
def hop(t, S, v):
    if t < S[0][0]: return v * t, -.5 * G * t * t
    k = max(i for i in range(len(S)) if S[i][0] <= t + 1e-12); u = t - S[k][0]; return S[k][1] + v * u, S[k][2] + S[k][3] * u - .5 * G * u * u
def ball1(t):
    t %= CYC1
    if t < TLD:
        x, y = hop(t, S1, V1)
        if t > S1[-1][0] + tw: x = XW - r - XL1 + vx2 * (t - S1[-1][0] - tw)
        return np.array([XL1 + x, YL1 + y, ZF])
    if t < LOAD1 - .10: return RB1.pos(t - TLD)
    if t < TOP1: return lift(t, LOAD1, 3)
    return R1.pos(t - TOP1)
def ball2(t):
    t %= CYC2
    if t < TL2: z, y = hop(t, S2, V2); return np.array([XB, YL2 + y, ZL2 + z])
    if t < YT2: u = t - S2[-1][0]; return np.array([XB, YL2 + S2[-1][2] + S2[-1][3] * u - .5 * G * u * u, ZF])
    if t < LOAD2 - .10: return CH2.pos(t - YT2)
    if t < TOP2: return lift(t, LOAD2, 2)
    return R2.pos(t - TOP2)
YA = YL1 + .42; PV1 = np.array([XP, YL1 + L1, ZF]); ZP2 = ZL2 - rb - r; PV2 = np.array([XB, YL2 + L2, ZP2])
psi1 = lambda t: A1 * math.sin(WA * t); psi2 = lambda t: A2 * math.sin(WB * t)
# 押し棒：X往復の先が振り子1にふれるのは1周期に1度だけ（同じ位置・同じ速さ＝こすらず押す）。先の位置の定数はここから決まる
h1, h2 = PV1[1] - YA, PV2[1] - YA
def kiss(h, A, W, R):
    t = np.linspace(0, 2 * math.pi / W, 200001); d = h * np.tan(A * np.sin(W * t)) - R * np.cos(W * t); k = d.argmin(); return d[k], t[k]
c1, tk1 = kiss(h1, A1, WA, RA); c2, tk2 = kiss(h2, A2, WB, RBw)      # 押し棒の先 = 支点の x + c + R cos
ZBw = ZP2 - .52 - RBw                              # 円B の中心
# 羽根車：t=3.75 に玉1が羽根にふれる位置に置く
HW = .24; RW = .250; s = RB1.v0 * (CHL - TLD) + .5 * RB1.a * (CHL - TLD) ** 2; pb = RB1.at(s); XWH = pb[0] - (r + .008); YWH = pb[1] + HW
def wheel(t):   # 羽根車の角（45度単位の段数、押されている途中は連続）
    k = math.floor((t + 1e-9) / CHL); u = t - k * CHL; p = RB1.pos(CHL + u - TLD); ph = math.atan2(p[0] - (r + .008) - XWH, YWH - p[1]); return k + min(1, max(0, -ph / (math.pi / 4)))   # k-1→k の押しは t=k*CHL から
def latch(u): return .055 * min(1, (u / .070) ** 2) * (1 - sm((u - .22) / .35)) if 0 <= u < .6 else 0.0   # 発射台の受け：玉が出た瞬間に下がり、あとで戻る（玉が角をこすらない）
CHD = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
if __name__ == "__main__":
    print("振り子の長さ", round(L1, 4), round(L2, 4), "発射の速さ", round(V1, 3), round(V2, 3)); print("発射台の高さ", round(YL1, 3), round(YL2, 3), "軸の高さ", round(YA, 3), "坂の傾き°", [round(math.degrees(math.asin(p.sin)), 1) for p in (R1, R2, RB1, CH2)])
    print("階段1", [(round(a, 3), round(XL1 + b, 2), round(YL1 + c, 2)) for a, b, c, _ in S1]); print("階段2", [(round(a, 3), round(ZL2 + b, 2), round(YL2 + c, 2)) for a, b, c, _ in S2]); print("樋へ落ちる残り", round(FALL2, 3), "樋着", round(YT2, 3), "→", LOAD2, " 戻り坂 着", round(TLD, 3), RB1.y0)
    print("押し棒がふれる時刻", round(tk1 - TA if tk1 > TA / 2 else tk1, 3), round(tk2 - TB if tk2 > TB / 2 else tk2, 3), "定数", round(c1, 3), round(c2, 3)); print("羽根車", round(XWH, 3), round(YWH, 3), "押し終わり", next(u for u in np.arange(0, 1, .01) if wheel(CHL + u) >= 1.999))
    for nm, f, c in (("玉1", ball1, CYC1), ("玉2", ball2, CYC2)):
        ts = np.arange(0, c + .002, .001); P = np.array([f(t) for t in ts]); d = np.linalg.norm(np.diff(P, axis=0), axis=1) / .001; print(nm, "最大の速さ", d.max().round(2), "at", ts[d.argmax()], "飛び（6m/s超）", [round(float(ts[i]), 3) for i in np.where(d > 6)[0]][:8])
    ts = np.arange(0, 7.5, .005); m = 9
    for i in range(3):
        for j in range(i): m = min(m, min(np.linalg.norm(ball1(t + 3.75 * i) - ball1(t + 3.75 * j)) for t in ts))
        m = min(m, min(np.linalg.norm(ball1(t + 3.75 * i) - ball2(t)) for t in ts))
    print("玉どうしの最小距離", round(m, 3), "（直径", 2 * r, "）"); print("30秒で元に戻る：玉1", 30 / 3.75, "玉2", 30 / 7.5, "羽根車", wheel(30.0) - wheel(0.0))
