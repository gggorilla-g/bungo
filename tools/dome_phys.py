# dome_phys.py — カノンの丘（12/26 持ち主「次は同じ要領でカノンに。連なるカノンボールのようにポリリズム感で」）の計算
#   長さは場面の単位、時間は秒。1周8秒 ＝ パッヘルベルの低音8つ（1秒に1和音）。玉8個が8秒ずつ離れて同じ道を通る ＝ 8声のカノン。64秒で元に戻る
#   うず巻きの道：r ＝ .7(u＋1)（u＝周の数）。n周目には 8n 個の鳴る物が等間隔に並ぶ → 1和音を n 個に割る。間隔はどの周もほぼ同じ
#   坂は放物面 y ＝ Y0 − KP r²：転がる玉の v² ＝ (10/7)g×下りた高さ なので v ∝ r、つまり内でも外でも同じ角速度。だから8個の玉はいつも1列に並ぶ
import math, functools
import numpy as np
TAU = 2 * math.pi; V3 = lambda *a: np.array(a, float); Y3 = V3(0, 1, 0); rad = math.radians
dirv = lambda a: V3(math.sin(a), 0, math.cos(a)); sm = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1.0, max(0.0, x)))
TT, PB, NB, NL = 64.0, 8.0, 8, 7; WB = TAU / PB; RBL = .155; R1 = .70; KP = .089; Y0 = 3.4; GAP = .30
C_E, C_L, C_T, C_B = 56.0, 57.75, 61.0, 62.3; AT = rad(78.75); RT = 7.2; YT = 4.72; RX = .62; CT = dirv(AT) * (RT + RX)
rr_ = lambda c: R1 * (c / PB + 1); yy_ = lambda r: Y0 - KP * r * r; UM = 14.01 * KP / WB ** 2      # UM：場面の1単位が何mか（重力から決まる）
nrm = lambda q: (lambda v: v / np.linalg.norm(v))(V3(2 * KP * q[0], 1, 2 * KP * q[2]))
@functools.lru_cache(None)
def _tail():
    from scipy.interpolate import CubicSpline as CS
    e = rr_(C_E); ro = CS([C_E, C_L], [e, RT], bc_type=((1, R1 / PB), (1, 0)))      # 丘の縁から塔へ
    r2 = CS([C_T, 61.65, C_B, 63.0, 64.0], [RT, 4.4, 1.25, .425, R1], bc_type=((1, -1.6), (1, R1 / PB))); a2 = CS([C_B, 63.0, 64.0], [AT, rad(205), TAU], bc_type=((1, .6), (1, WB))); y2 = CS([C_T, C_B, 63.0, 64.0], [YT, 4.02, 3.62, yy_(R1)], bc_type=((1, 0), (1, 0)))
    return ro, r2, a2, y2
def bpos(c):
    c %= TT; ro, r2, a2, y2 = _tail()
    if c < C_E: r = rr_(c); return dirv(WB * c) * r + Y3 * yy_(r)
    ye = yy_(rr_(C_E))
    if c < C_L: return dirv(WB * c) * float(ro(c)) + Y3 * (ye - .25 * sm((c - C_E) / 1.2) + .10 * sm((c - 57.0) / .75))
    if c < C_T: return dirv(AT) * RT + Y3 * (ye - .15 + (YT - ye + .15) * (c - C_L) / (C_T - C_L))
    return dirv(AT if c < C_B else float(a2(c))) * float(r2(c)) + Y3 * float(y2(c))
# ---------- 曲（パッヘルベルのカノン、著作権なし）
ROOT = [50, 57, 59, 54, 55, 50, 55, 57]; CH = "D A Bm F#m G D G A".split(); TN = {"D": (2, 6, 9), "A": (9, 1, 4), "Bm": (11, 2, 6), "F#m": (6, 9, 1), "G": (7, 11, 2)}
ladder = lambda k, lo, n=8: [m for m in range(lo, lo + 40) if m % 12 in TN[CH[k]]][:n]
V1 = [78, 76, 74, 73, 71, 69, 71, 73]                                               # 主題
V2 = [74, 78, 81, 79, 78, 74, 78, 76, 74, 71, 74, 81, 79, 83, 81, 79]                # 8分音符の変奏
V4 = [74, 73, 74, 62, 61, 69, 64, 66, 62, 74, 73, 71, 73, 78, 81, 83, 79, 78, 76, 79, 78, 76, 74, 73, 71, 69, 67, 66, 64, 67, 66, 64]      # 16分音符の変奏
def note(n, j):   # n周目の j 番目（1和音に n 個）
    k, i = divmod(j, n)
    if n == 1: return V1[k]
    if n == 2: return V2[j]
    if n == 4: return V4[j] + (12 if V4[j] < 70 else 0) if 0 else V4[j]
    if n == 3: return ladder(k, 57)[i]
    if n == 5: return ladder(k, 57)[(0, 1, 2, 3, 2)[i]]
    if n == 6: return ladder(k, 69)[(0, 1, 2, 3, 2, 1)[i]]
    return ladder(k, 74)[(0, 1, 2, 3, 4, 3, 2)[i]]
@functools.lru_cache(None)
def items():   # 道に固定した鳴る物： (玉がそこへ来る時刻 c, 周 n（0＝帰り道の低音）, 番号, 音程)
    out = [(8.0 * (n - 1) + j / n, n, j, note(n, j)) for n in range(1, NL + 1) for j in range(8 * n)]
    return out + [(C_E + k, 0, k, ROOT[k]) for k in range(8)]
@functools.lru_cache(None)
def events(): return sorted((8.0 * b + c % 8.0, n, j, m, c) for c, n, j, m in items() for b in range(8))
if __name__ == "__main__":
    v = lambda c, h=.004: np.linalg.norm(bpos(c + h) - bpos(c)) / h
    J = [0, C_E, C_L, C_T, C_B, 63.0]; print("1単位 =", round(UM, 2), "m。丘の半径", round(5.6 * UM, 1), "m"); print("切れ目の飛び", [round(float(np.linalg.norm(bpos(c + 1e-6) - bpos(c - 1e-6))), 4) for c in J]); print("速さ", [(c, round(float(v(c)), 2)) for c in (0, 8, 24, 40, 55.9, 56.5, 57.5, 58, 60.9, 61.1, 61.6, 62.2, 62.6, 63, 63.5, 63.95)])
    e = max(abs(v(c, 1e-4) ** 2 - 10 / 7 * 9.81 / UM * (Y0 - bpos(c)[1])) / v(c) ** 2 for c in np.arange(4, 55, 1.3)); print("坂の速さの式とのずれ（割合、最大）", round(float(e), 3))
    m = min(np.linalg.norm(bpos(t + 8 * i) - bpos(t + 8 * j)) for t in np.arange(0, 8, .02) for i in range(8) for j in range(i)); print("玉どうしの最短", round(float(m), 3), " 鳴る物", len(items()), " 音", len(events()))
    g = min((np.linalg.norm(bpos(c) - bpos(d)), c, d) for c in np.arange(61.2, 63.9, .02) for d in np.arange(0, 20, .02)); print("橋と丘の道の最短", [round(float(x), 2) for x in g])
