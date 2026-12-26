# orbit3d.py — 「カノン進行を、回る光の玉で鳴らすと？」（chordorbit1 2FCNntSFY_I、57万回）を木と真鍮の世界で作り直す（12/26 持ち主「回るやつも3Dにしてみましょうか」）
#   決まりと音は chordorbit と同じ：15個の玉が36秒に外から 6,7…20 周。手前の線を通ると鳴る。和音は 4.5 秒ごとに8つ
#   変えた所：線の代わりに木の筒が台から顔を出している。筒は36秒で1回転、板は 15列×和音8つ。いま上に来ている和音の板を玉が踏むので、音の高さは板が持つ
#   python3 tools/orbit3d.py check|audio|stills t,t|part a b out
import os, sys, math, subprocess, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import orch as M
from orch import O, chain, WAL, BRS, GOLD, BLK, IVO, W, H, FPS, B, lit, glow, dip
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
NS = 20
def curve(t):   # 15個の玉を通るなめらかな曲線。となりの玉との角度が小さい間は、ちょうど渦（円弧のつながり）になる
    P = np.array([[-R[i] * math.sin(TAU * LAPS[i] * t / CYC), R[i] * math.cos(TAU * LAPS[i] * t / CYC)] for i in range(NB)]); E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    th = TAU * ((t / CYC + .5) % 1 - .5); a = lambda r, q: np.array([-r * math.sin(q), r * math.cos(q)]); E[0] = a(2 * R[0] - R[1], TAU * (K0 - 1) * t / CYC); E[-1] = a(2 * R[-1] - R[-2], TAU * (K0 + NB) * t / CYC)
    k = min(1.9, 4 * math.tan(abs(th) / 4) / max(1e-6, math.sin(abs(th)))) if abs(th) > 1e-3 else 1.0; M_ = (E[2:] - E[:-2]) / 2 * k; o = []
    for i in range(NB - 1):
        for j in range(NS + (i == NB - 2)):
            u = j / NS; h = (2 * u ** 3 - 3 * u * u + 1, u ** 3 - 2 * u * u + u, 3 * u * u - 2 * u ** 3, u ** 3 - u * u); x, z = h[0] * P[i] + h[1] * M_[i] + h[2] * P[i + 1] + h[3] * M_[i + 1]
            o.append(V3(x, RBS[i] * (1 - u) + RBS[i + 1] * u + (max(0, math.sqrt(DR ** 2 - x * x) - DR + UP) if z > 0 and abs(x) < HWX else 0), z))
    return o
def col(i):
    u = i / (NB - 1); a, b, c = np.array([236, 92, 110.]), np.array([243, 140, 80.]), np.array([242, 212, 92.]); return lin(a + (b - a) * u * 2 if u < .5 else b + (c - b) * (u * 2 - 1))
TBL = (.060, .025, .013, .66, 0); GRV = (.030, .012, .007, .5, 0); RIM = GOLD      # 台を真鍮にした版（材質4）は「やり過ぎたかも綺麗な曲線を見たい」→ 台は木、輪は目立たない溝、真鍮は玉をつなぐ曲線だけに
def machine(t, D):
    b = B(); b.m[0] = [*O.BG, 0, 0, 0, 0, 0]; yf = -2.85
    b.cyl(Y3 * (yf - .25), Y3 * yf, 40, IVO, rr=.08); b.end()
    b.cyl(Y3 * -.34, Y3 * 0, RO + .42, TBL, rr=.05); b.end(); b.ring(Y3 * -.17, (0, 1, 0), RO + .42, .040, RIM); b.end()
    for k in range(4): a = TAU * (k + .5) / 4; b.rod(V3(math.cos(a) * 3.7, -.3, math.sin(a) * 3.7), V3(math.cos(a) * 4.1, yf, math.sin(a) * 4.1), .13, WAL)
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
                b.box(V3(0, yd, R[i]) + u * r, (TAU * DR / 48 - (.012 if s != 1 else -.004), .035, SPB[i] * .5 - .007), lit(CHC[CHS[j]], e), .8 * glow(e), u=(math.cos(ph), -math.sin(ph), 0), v=tuple(u), r=.010)
        b.end()
    P = [pos(i, t) for i in range(NB)]
    C_ = curve(t); [chain(b, C_[j:j + 9], .036, GOLD, 0, 8) for j in range(0, len(C_) - 1, 8)]; b.end()
    for i, p in enumerate(P):      # 玉。転がる向きの金の帯
        a = TAU * LAPS[i] * t / CYC; tv = V3(-math.cos(a), 0, -math.sin(a)); r_ = R[i] * a / RBS[i]; n = V3(math.cos(a) * 0, math.cos(r_), 0) + tv * math.sin(r_); n = n / np.linalg.norm(n)
        b.ball(p, RBS[i], col(i)); b.ring(p, tuple(n), RBS[i] * .99, .007, GOLD); (i % 4 == 3) and b.end()
    b.end(); b.m[b.mat(TBL)][6] = 3; return b      # 3＝しみの無い塗り
def camera(t):   # ゆっくり1往復：手前ななめ上 → ほぼ真上（渦の形）→ 手前
    s = .5 - .5 * math.cos(TAU * t / CYC); return math.radians(16 - 16 * s), math.radians(46 + 28 * s), 34.5 + .3 * s, V3(0, -.5 + .15 * s, .30 - .15 * s)
M.TT, M.SLOW, M.NF = CYC, 1, NF; M.machine, M.camera = machine, camera; frame = M.frame
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".3")); T_ = [float(q) for q in sys.argv[2].split(",")]; t0 = time.time()
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n:02d}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2), "部品", len(machine(0, 10).p))
