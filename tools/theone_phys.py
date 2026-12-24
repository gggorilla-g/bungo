# theone_phys.py — KINETIC CANON THE ONE（12/25 持ち主の指示書 docs/long/theone_shijisho.txt。「物理が支配する宇宙の遊園地のような世界観で」）。32秒ループ
#   動力は中心の軸1本。原理は遊星歯車だけで、大小2回くり返す
#   大：太陽 16枚・惑星 24枚×4・外の輪 64枚（固定）。腕（COSMOS）は 32秒に 1/2 回転、太陽は 1/2×(16+64)/16 = 2.5 回転、惑星は腕から見て -4/3 回転
#   小：惑星の上の24基の小歯車が、腕に固定された中心歯車のまわりを転がる。歯数比 12（惑星A）・18（惑星B）→ 軸は 16・24 回転＝周期 2秒・4/3秒（2:3）
#   各基：傾いた円板 → 受け皿が正弦で上下 → 玉が跳ね続ける（反発 .8 で減るぶんを、受け皿が当たる瞬間に足す）／同じ軸の偏心ピン → 横の往復（花弁）／振り子（周期＝軸の周期）
#   位相は隣どうし 45度。32秒で惑星は -480度＝8基ぶんずれて、位相も一致＝元の画面
import math
import numpy as np
TT = 32.0; ZS, ZP, ZR = 16, 24, 64; NP = 4; NC = .5; MOD = .25; RS_, RP, RR0 = ZS * MOD / 2, ZP * MOD / 2, ZR * MOD / 2; RCR = RS_ + RP; NSUN = NC * (ZS + ZR) / ZS; NREL = -NC * ZR / ZP
M = 24; RHO = 2.2; RAT = [12, 18]; ZM = [8, 8]; ZC = [96, 144]; NMIC = [-NREL * q for q in RAT]; G = 2.8; EB = .8; SW = .14; RF = .18; YPL = .85; RBL = .055
W_ = lambda n: 2 * math.pi * n / TT
psi = lambda t: W_(NC) * t                                        # 腕の角
def cen(p, t): a = psi(t) + p * math.pi / 2; return np.array([RCR * math.sin(a), 0, RCR * math.cos(a)])
beta = lambda p, t: psi(t) + p * math.pi / 2 + W_(NREL) * t           # 惑星の円盤の角（0 番の基の方位）
TB = [TT / n for n in NMIC]; VIM = [G * T / 2 for T in TB]; WPL = [(1 - EB) / (1 + EB) * v for v in VIM]
PHI = [-math.acos(w / (SW * 2 * math.pi / T)) for w, T in zip(WPL, TB)]     # 玉が当たるときの受け皿の位相（上へ動いている途中）
HB = [G * T * T / 8 for T in TB]
phase = lambda ty, j, t: 2 * math.pi * NMIC[ty] * t / TT + j * math.pi / 4      # 軸の位相
plate = lambda ty, j, t: SW * math.sin(phase(ty, j, t))
def thit(ty, j): return ((PHI[ty] - j * math.pi / 4) / (2 * math.pi) % 1) * TB[ty]   # 最初に当たる時刻
def ballh(ty, j, t): u = (t - thit(ty, j)) % TB[ty]; return SW * math.sin(PHI[ty]) + VIM[ty] * u - G * u * u / 2
LPEN = [G * (T / 2 / math.pi) ** 2 for T in TB]
if __name__ == "__main__":
    print("太陽", NSUN, "回転 惑星（腕から）", round(NREL, 4), "軸", NMIC, "周期", [round(x, 3) for x in TB]); print("組み立て条件 (太陽+輪)/惑星数 =", (ZS + ZR) / NP, " 惑星どうしのすき間", round(RCR * math.sqrt(2) - 2 * RP - .3, 2)); print("跳ねる高さ", np.round(HB, 3), "当たる位相°", np.round(np.degrees(PHI), 1), "受け皿の速さ", np.round(WPL, 3), "振り子の長さ", np.round(LPEN, 3))
    ok = 9
    for ty in (0, 1):
        for t in np.linspace(0, 2 * TB[ty], 4001): ok = min(ok, ballh(ty, 3, t) - plate(ty, 3, t))
    print("玉が受け皿より下へ行かない（最小のすき間）", round(ok, 5))
    e = 0
    for p in range(4):
        for j in range(M):
            a = cen(p, TT) + 0; b = cen((p + 2) % 4, 0); e = max(e, np.abs(a - b).max(), abs(math.sin((beta(p, TT) + j * math.pi / 12 - beta((p + 2) % 4, 0) - (j - 8) * math.pi / 12) / 2)), abs(math.sin((phase(p % 2, j, TT) - phase(p % 2, j - 8, 0)) / 2)))
    print("32秒後に全部が元の配置へ戻るずれ", e); print("12本の突起が鐘に当たる間隔", TT / (abs(NREL) * 12), "秒（1小節4秒に2回）")
