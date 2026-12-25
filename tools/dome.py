# dome.py — カノンの丘（12/26）。計算 dome_phys.py、描画 hyper.c、部品とカメラの補間は orch.py の流用。1080x1920・64秒ループ
#   python3 tools/dome.py audio|stills t,t|part a b out|occ    （環境変数 Z 大きさ、ST コマ飛ばし）
import os, sys, math, subprocess, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import orch as M
from orch import O, Q, geneva9, chain, WAL, BRS, GOLD, COP, BLK, IVO, W, H, FPS, FL, dip, glow, lit, B
import dome_phys as P
from dome_phys import *
from theone4 import _rot
BD = "build_dome"; os.makedirs(BD, exist_ok=True); NF = FPS * 64
NVY, PLM, MPL, PAD, POR = (.012, .030, .075, .86, 0), (.055, .016, .030, .8, 0), (.30, .145, .058, .66, 0), (.20, .040, .018, .72, 0), (.80, .79, .76, .72, 0)
BALLS = [(.80, .045, .025, .88, 0), (.80, .085, .035, .86, 0), (.80, .13, .045, .86, 0), (.80, .19, .05, .86, 0), (.80, .26, .055, .86, 0), (.80, .33, .06, .86, 0), (.80, .41, .075, .86, 0), (.80, .50, .10, .86, 0)]      # カノンボールと同じ 朱→橙→黄。朱がカメラの玉
if 10 not in Q.IDX: Q.IDX[10] = Q.IDX[7]
# ---- 転がりの向き
SPR = 240; AX_ = V3(.3, .5, .81) / np.linalg.norm(V3(.3, .5, .81))
@functools.lru_cache(None)
def spin():
    n = int(TT * SPR); Z = [bpos(min(i / SPR, TT - 1e-9)) for i in range(n + 1)]; Qs = np.zeros((n + 1, 3, 3)); q = np.eye(3)
    for i in range(n + 1):
        Qs[i] = q
        if i == n: break
        c = (i + .5) / SPR; q = _rot(np.cross(nrm(Z[i]) if c < C_E else Y3, Z[i + 1] - Z[i]) / RBL * (0 if C_L <= c < C_T else 1)) @ q
    vee = lambda R: (lambda a: np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * math.sin(a)) * a)(math.acos(max(-1, min(1, (np.trace(R) - 1) / 2))))
    i0, i1 = int((C_L + .1) * SPR), int((C_T - .1) * SPR); A = Qs[i0].copy(); G = vee((Qs[-1] @ A.T).T @ A.T)
    for i in range(i0, n + 1): Qs[i] = (Qs[i] @ A.T) @ _rot(G * sm((i - i0) / (i1 - i0))) @ A
    return Qs
def bdir(c): S = spin(); v = S[int(c % TT * SPR)] @ AX_; return v / np.linalg.norm(v)
def ball(b, q, n, c):
    b.ball(q, RBL, c)
    for s in (1, -1): b.ball(q + n * s * .0157, RBL - .012, IVO); b.ring(q + n * s * RBL * .775, tuple(n), RBL * .64, .0085, GOLD)
    b.ring(q, tuple(n), RBL * .99, .0085, GOLD)
def frm(c):   # 道の向き f、外向き w、上 u（丘の面に垂直）
    q = bpos(c); f = dirv(AT + math.pi / 2) if C_L - .01 < c <= C_T else bpos(c + .02) - bpos(c - .02) if .02 < c < 63.98 else bpos(.04) - bpos(.0); f /= np.linalg.norm(f); u = nrm(q) if c < 57 else Y3; u = u - f * (u @ f); u /= np.linalg.norm(u); w = np.cross(f, u); return q, f, w * _WS, u
_WS = 1.0; _WS = 1.0 if frm(20.0)[2] @ bpos(20.0) > 0 else -1.0
G_ = 9.81 / UM; HJ = .60
rb1 = lambda m: .150 - .0060 * (m - 69)      # 1周目の吊り鈴の半径
@functools.lru_cache(None)
def swing(k):   # 1周目の鈴のふれ（玉に押し上げられて、あとは減りながら振れる）
    m = V1[k]; RJ = rb1(m); L = HJ - (RBL + RJ - .07); v = float(np.linalg.norm(bpos(k + .52) - bpos(k + .48)) / .04); R_ = RBL + RJ; x0 = -math.sqrt(R_ ** 2 - (HJ - L) ** 2); th = om = 0.0; out = []
    for i in range(2001):
        out.append(th); h = .004; om += (-G_ / L * math.sin(th) - .7 * om) * h; o = th; th += om * h; xb = x0 + v * i * h
        while xb < L * math.sin(th) + .02 and math.hypot(L * math.sin(th) - xb, HJ - L * math.cos(th)) < R_ and th < 1.3: th += .002
        if th > o + om * h + 1e-9: om = min((th - o) / h, v / L)
    out = np.array(out); return out * (1 - np.clip((np.arange(2001) * .004 - 6.4) / 1.5, 0, 1) ** 2)
SHAPE = {2: (GOLD, .30, .006, 74, .165), 3: (MPL, .30, .006, 57, .165), 5: (PAD, .29, .006, 57, .165), 6: (POR, .27, .006, 69, .165)}      # 周ごとの板：材質、長さ、音が1つ上がるごとに短くなる分、基準の音、幅
def deskbell(b, q, out, up, r, m, e, c=GOLD):   # 道の横に据えた鈴：玉の横腹が当たる
    k_ = .03 * math.exp(-e / .30) * math.sin(26 * e) if e < 2.6 else 0; c0 = q + out * (RBL + r - .008 + max(0, k_)); b.ball(c0, r, lit(c, e), .5 * glow(e)); b.ring(c0, tuple(up), r, max(.008, r * .09), BRS); b.rod(c0 - up * r, c0 - up * (r + .30), max(.014, r * .16), BRS)
@functools.lru_cache(None)
def fixed():   # 動かない物の場所
    return [(c, n, j, m, *frm(c)) for c, n, j, m in items()]
def rails(b, cs, r=.032, g=None):
    F = [frm(c) for c in cs]
    for s in (1, -1): chain(b, [q + w * .115 * s - u * .150 for q, f, w, u in F], r, BRS, 0, 10)
    if g: chain(b, [q - u * .33 for q, f, w, u in F], .085, g, 0, 10)
    b.end()
def machine(t, D):
    b = B(); b.m[0] = [*O.BG, 0, 0, 0, 0, 0]; ye = yy_(5.6)
    # 丘と台
    ks = KP * 1.06; RD = 6.02; ap = Y3 * (Y0 - GAP - .03); geneva9(b, 10, ap, Y3, V3(0, 0, 1), ks * RD * RD, RD, RD, 0, 0, NVY); b.end(); yb = ap[1] - ks * RD * RD
    b.ring(Y3 * (yb + .02), (0, 1, 0), RD + .02, .075, GOLD); b.end(); b.cyl(Y3 * (yb - .75), Y3 * (yb - .03), 6.14, WAL, rr=.05); b.end(); b.cyl(Y3 * (yb - 1.02), Y3 * (yb - .75), 9.2, IVO, rr=.08); b.end()
    # 道
    ns = 60 if D > 30 else 72
    for k in range(7): rails(b, np.linspace(8 * k, 8 * k + 8, 40 + 14 * k))
    rails(b, np.linspace(56, C_L + .02, 26), g=GOLD); rails(b, np.r_[np.linspace(C_T, 62.3, 18), np.linspace(62.36, 63.99, 34)], g=GOLD)
    # 鳴る物
    n_ = 0
    for c, n, j, m, q, f, w, u in fixed():
        e = (t - c) % PB
        if n in SHAPE:
            col, L0, dl, m0, wd = SHAPE[n]; L = max(.14, L0 - dl * (m - m0)); b.box(q - u * (RBL + .022 + .7 * dip(e)), (L, .022, wd * .5 * 1.05), lit(col, e), glow(e), u=tuple(w), v=tuple(u), r=.010)
        elif n == 1:
            RJ = rb1(m); L = HJ - (RBL + RJ - .07); o = q + f * math.sqrt((RBL + RJ) ** 2 - (HJ - L) ** 2); pv = o + u * HJ; th = float(np.interp(e, np.arange(2001) * .004, swing(j))); dn = f * math.sin(th) - u * math.cos(th); b.rod(o + w * .27 - u * .32, o + w * .27 + u * (HJ - .06), .028, BRS); b.rod(o + w * .27 + u * (HJ - .06), pv, .024, BRS); M.suzu(b, pv, dn, L, RJ, f, w, e)
        elif n == 4: deskbell(b, q, w, u, .108 - .0016 * (m - 61), m, e)
        elif n == 7: deskbell(b, q, w, u, .086 - .0018 * (m - 74), m, e, (.86, .72, .50, .92, 1))
        else:      # 帰り道の低音の鈴
            r = .30 - .009 * (m - 50); sd = dirv(AT + math.pi / 2)
            if j == 7: c0 = Y3 * (q[1] + .02); k_ = .02 * math.exp(-e / .5) * math.sin(18 * e); c0 = c0 + dirv(rad(205) + math.pi) * max(0, k_); b.ball(c0, r, lit(GOLD, e), .5 * glow(e)); b.ring(c0, (0, 1, 0), r, .022, BRS); b.rod(c0 - Y3 * r, c0 - Y3 * 1.2, .05, BRS); b.rod(c0 + Y3 * r, c0 + Y3 * (r + .30), .035, BRS); b.ball(c0 + Y3 * (r + .34), .07, GOLD)
            else:
                out = w if j < 2 else sd * (1 if j % 2 else -1) if j < 5 else (w if j == 5 else w); deskbell(b, q, out, Y3, r, m, e); c0 = q + out * (RBL + r - .008); h = c0 - Y3 * (r + .30)
                if j < 2: b.rod(h, V3(h[0], yb - .75, h[2]), .045, IVO)
                elif j < 6: b.rod(h, V3(CT[0], h[1], CT[2]), .040, BRS)
                else: b.rod(h, q - Y3 * .33, .040, BRS)
        n_ += 1
        if n_ % 7 == 0: b.end()
    b.end()
    # 塔：ねじの昇降機
    y0 = bpos(C_L)[1]; pit = (YT - y0) / (C_T - C_L) / 2; ps = TAU * 2 * t; f0 = AT + math.pi - TAU * 2 * C_L; ys = np.arange(y0 - .55, YT + .25, pit / 14); LS = [CT + dirv(ps + f0 - TAU * (y - y0 + .16) / pit) * (RX - .13) + Y3 * y for y in ys]
    for i in range(0, len(LS) - 1, 7): chain(b, LS[i:i + 8], .062, (PAD if (i // 7) % 2 else POR), 0, 8)
    b.end(); b.cyl(CT + Y3 * (yb - .75), CT + Y3 * (YT + .55), .20, IVO, rr=.04); b.ball(CT + Y3 * (YT + .72), .24, GOLD); b.end()
    for s in (.055, -.055): b.rod(dirv(AT + s) * (RT - .10) + Y3 * (y0 - .3), dirv(AT + s) * (RT - .10) + Y3 * (YT + .25), .024, BRS)
    for q_ in (56.55, 57.1): q, f, w, u = frm(q_); b.cyl(q * V3(1, 0, 1) + Y3 * (yb - .75), q - Y3 * .36, .075, IVO, rr=.03)
    q = bpos(61.05); b.rod(q - Y3 * .33, V3(CT[0], q[1] - .33, CT[2]), .075, GOLD); b.end()
    for k in range(NB): c = (t + 8 * k) % TT; ball(b, bpos(c), bdir(c), BALLS[k]); (k % 3 == 2) and b.end()
    b.end(); return b
# ---- カメラ：時刻, 玉を追う割合, 注視点（半径, 向き, 高さ）, 距離, 上向き, 横
CK = [(0, .45, 0, 0, 3.3, 7.6, 44, 20), (7, .45, 0, 0, 3.1, 8.8, 48, 34), (15, .42, 0, 0, 2.9, 11.5, 53, 58), (24, .32, 0, 0, 2.6, 15.5, 58, 88), (33, .24, 0, 0, 2.2, 20.0, 61, 122), (42, .16, 0, 0, 1.8, 24.5, 61, 158), (50, .10, 0, 0, 1.5, 29.5, 54, 194), (55, .25, 0, 0, 1.6, 27.0, 40, 222), (57.8, .75, 4, 78, 2.0, 15.0, 24, 246), (60.5, .80, 3, 78, 3.6, 11.5, 25, 276), (62.4, .60, 0, 0, 3.6, 9.0, 36, 332), (64, .45, 0, 0, 3.3, 7.6, 44, 380)]
START = 63.8
M.TT, M.SLOW, M.NF, M.CK = TT, 1, NF, CK; M.bpos = bpos; M.machine = machine; M.START = START
@functools.lru_cache(None)
def smooth(): Z = np.array([bpos(i / FPS) for i in range(NF)]); w = np.hanning(91); w /= w.sum(); E_ = np.concatenate([Z[-45:], Z, Z[:45]]); return np.stack([np.convolve(E_[:, k], w, "valid") for k in range(3)], 1)
M.smooth = smooth; camera = M.camera; base = M.base; frame = M.frame
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".3")); T_ = [float(q) for q in sys.argv[2].split(",")]; [os.remove(f"{BD}/{f}") for f in os.listdir(BD) if f.startswith("s") and f.endswith(".png")]; t0 = time.time()
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n:02d}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2), "部品", len(machine(0, 10).p))
    elif c == "audio": import dome_snd; dome_snd.sound(f"{BD}/a.wav")
    elif c == "part":
        z, st = (float(os.environ.get("Z", "1")), int(os.environ.get("ST", "1"))); w_, h_ = int(W * z), int(H * z); a, e = int(sys.argv[2]), int(sys.argv[3]); ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w_}x{h_}", "-r", str(FPS // st), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, e, st): ff.stdin.write(frame((fi + round(START * FPS)) % NF, w_, h_).tobytes())
        ff.stdin.close(); ff.wait()
