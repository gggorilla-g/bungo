# orbit3d.py — 「カノン進行を、回る光の玉で鳴らすと？」（chordorbit1 2FCNntSFY_I、57万回）を木と真鍮の世界で作り直す（12/26 持ち主「回るやつも3Dにしてみましょうか」）
#   決まりと音は chordorbit と同じ：15個の玉が36秒に外から 6,7…20 周。手前の線を通ると鳴る。和音は 4.5 秒ごとに8つ
#   変えた所：線の代わりに木の筒が台から顔を出している。筒は36秒で1回転、板は 15列×和音8つ。いま上に来ている和音の板を玉が踏むので、音の高さは板が持つ
#   python3 tools/orbit3d.py check|audio|stills t,t|part a b out
import os, sys, math, subprocess, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import orch as M
from orch import O, WAL, BRS, GOLD, BLK, IVO, W, H, FPS, B, lit, glow, dip
import trendkit as T, kalimba as K
from dome import POR
from wood3d import CHC, CHS, lin
TAU = 2 * math.pi; V3 = lambda *a: np.array(a, float); Y3 = V3(0, 1, 0); Z3 = V3(0, 0, 1); BD = "build_orbit3d"; os.makedirs(BD, exist_ok=True)
NB, CYC, K0 = 15, 36.0, 6; NF = int(FPS * CYC); LAPS = [K0 + i for i in range(NB)]; PER = [CYC / n for n in LAPS]; CHL = CYC / 8; START = .5
RO, RI = 4.52, .80; _g = [1.25 - .5 * i / (NB - 2) for i in range(NB - 1)]; _g = [(RO - RI) * g / sum(_g) for g in _g]; R = [RO - sum(_g[:i]) for i in range(NB)]; RBS = [.158 - .058 * i / (NB - 1) for i in range(NB)]; SPB = [_g[max(0, i - 1)] * .5 + _g[min(NB - 2, i)] * .5 for i in range(NB)]; DR, UP = 1.30, .072; HWX = math.sqrt(DR ** 2 - (DR - UP) ** 2)      # 輪の半径、玉、筒の半径、台から出ている高さ
chord = lambda t: int(math.floor((t % CYC) / CHL + 1e-6)) % 8
tones = lambda ci: K.canon_tones(ci, 50, 110)[:NB]
def pos(i, t):
    a = TAU * LAPS[i] * t / CYC; x, z = -R[i] * math.sin(a), R[i] * math.cos(a); y = RBS[i] + (max(0, math.sqrt(DR ** 2 - x * x) - DR + UP) if z > 0 and abs(x) < HWX else 0); return V3(x, y, z)
def col(i):
    u = i / (NB - 1); a, b, c = np.array([236, 92, 110.]), np.array([243, 140, 80.]), np.array([242, 212, 92.]); return lin(a + (b - a) * u * 2 if u < .5 else b + (c - b) * (u * 2 - 1))
TBL = (.80, .43, .175, .66, 1); GRV = (.13, .065, .028, .5, 0); RIM = (.87, .57, .30, .85, 1)      # 台は真鍮、輪は彫った溝（12/26 持ち主「真鍮ぽくしたい」）
def machine(t, D):
    b = B(); b.m[0] = [*O.BG, 0, 0, 0, 0, 0]; yf = -2.85
    b.cyl(Y3 * (yf - .25), Y3 * yf, 40, IVO, rr=.08); b.end()
    b.cyl(Y3 * -.34, Y3 * 0, RO + .42, TBL, rr=.05); b.end(); b.ring(Y3 * -.17, (0, 1, 0), RO + .42, .075, RIM); b.end()
    for k in range(4): a = TAU * (k + .5) / 4; b.rod(V3(math.cos(a) * 3.7, -.3, math.sin(a) * 3.7), V3(math.cos(a) * 4.1, yf, math.sin(a) * 4.1), .13, BRS)
    b.end()
    for i in range(NB): b.ring(Y3 * .0, (0, 1, 0), R[i], .020, GRV); b.end()
    b.cyl(Y3 * -.02, Y3 * .10, .44, GOLD, rr=.03); b.cyl(Y3 * .08, Y3 * .30, .17, BRS, rr=.03); b.ball(Y3 * .42, .19, GOLD); b.end()
    # 筒：軸は手前向き。36秒で1回転
    yd = UP - DR; z0, z1 = RI - .16, RO + .2; w = TAU / CYC
    b.cyl(V3(0, yd, z0), V3(0, yd, RO + .62), DR - .07, WAL, rr=.02); b.end(); b.cyl(V3(0, yd, RO + .60), V3(0, yd, RO + .76), DR + .03, GOLD, rr=.03); b.end()
    b.rod(V3(0, yd, RO + .7), V3(0, yd, RO + 1.05), .10, BRS); b.ball(V3(0, yd, RO + 1.08), .15, GOLD)
    for k in range(8): a = TAU * k / 8 - w * t; b.ball(V3(math.sin(a) * (DR - .16), yd + math.cos(a) * (DR - .16), RO + .76), .045, BRS)
    b.end()
    for i in range(NB):
        k = math.floor(t / PER[i] + 1e-9); e0 = t - k * PER[i]; ch = chord(k * PER[i]); n_ = 0
        for j in range(8):
            for s in range(3):
                ph = TAU * ((j + (s + .5) / 3) / 8 - t / CYC); ph = (ph + math.pi) % TAU - math.pi
                if abs(ph) > 1.15: continue
                e = e0 if j == ch else 9.0; u = V3(math.sin(ph), math.cos(ph), 0); gap = .035 if s != 1 else .06; r = DR - .035 - .35 * dip(e)
                b.box(V3(0, yd, R[i]) + u * r, (TAU * DR / 48 - (.012 if s != 1 else -.004), .035, SPB[i] * .5 - .014), lit(CHC[CHS[j]], e), .8 * glow(e), u=(math.cos(ph), -math.sin(ph), 0), v=tuple(u), r=.010)
        b.end()
    P = [pos(i, t) for i in range(NB)]
    for p, q in zip(P, P[1:]): b.rod(p, q, .024, (.075, .030, .015, .7, 0))
    b.end()
    for i, p in enumerate(P):      # 玉。転がる向きの金の帯
        a = TAU * LAPS[i] * t / CYC; tv = V3(-math.cos(a), 0, -math.sin(a)); r_ = R[i] * a / RBS[i]; n = V3(math.cos(a) * 0, math.cos(r_), 0) + tv * math.sin(r_); n = n / np.linalg.norm(n)
        b.ball(p, RBS[i], col(i)); b.ring(p, tuple(n), RBS[i] * .99, .007, GOLD); (i % 4 == 3) and b.end()
    b.end(); b.m[b.mat(TBL)][6] = 4; return b      # 4＝旋盤で挽いた真鍮
def camera(t):   # ゆっくり1往復：手前ななめ上 → ほぼ真上（渦の形）→ 手前
    s = .5 - .5 * math.cos(TAU * t / CYC); return math.radians(16 - 16 * s), math.radians(46 + 28 * s), 34.5 + .3 * s, V3(0, -.5 + .15 * s, .30 - .15 * s)
M.TT, M.SLOW, M.NF = CYC, 1, NF; M.machine, M.camera = machine, camera; frame = M.frame
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".3")); T_ = [float(q) for q in sys.argv[2].split(",")]; t0 = time.time()
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n:02d}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2), "部品", len(machine(0, 10).p))
