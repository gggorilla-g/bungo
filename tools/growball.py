# 当たるたびに大きくなる玉 ×「山の魔王の宮殿にて」（1/1 持ち主「バウンドするたびに円が大きくなるやつ」「それに音楽をぶつけようという試み」）
#   決まり：玉の速さは一定。音の長さ＝渡る距離（8分音符は C·ρ、4分音符は 2C·ρ。ρ＝輪の半径−玉の半径）。当たるたびに玉の半径が同じ量ふえる → ρ が減る → 曲がその割合で速くなる → ρ=0 でぴったりはまって終わる
#   旋律の終わりの長い音の間は、2拍目の低い一打（ズン）で当たる
#   使い方（output/growball で）：info / wav a.wav / still o.jpg t,t / part a b o.mp4（FULL=1 で 1080x1920）
import sys, math, os; sys.path.insert(0, '/home/claude/bungo/tools'); _a = sys.argv; sys.argv = ['x', 'B']
import numpy as np, cv2, subprocess, mking_mv as M, trendkit as TK; sys.argv = _a
from PIL import Image, ImageDraw
MS = M.MS; W, H = 1080, 1920; MB, MF = M.MB, M.MF; PH = [M.PH[i] for i in range(12)]; NS = 32 * len(PH)
ML = {k * 32 + o: b + p for k, (m, b) in enumerate(PH) for o, p in m}; HT = sorted(ML); Hs = []
for a, b in zip(HT, HT[1:] + [NS]):   # 長さが3つ分以上あく所は、途中の拍でも当たる（低い音）
    Hs.append(a); x = a + 2 - a % 2
    while b - Hs[-1] > 2: Hs.append(x); x += 2
N = len(Hs); CX, CY, RR, RH0 = 540., 985., 430., 380.; C = .95; E0 = 30 / 146.; rho = lambda i: RH0 * max(0., 1 - i / N)   # i 回当たったあとの隙間
U = [b - a for a, b in zip(Hs, Hs[1:] + [NS])]; T0 = 1.1; TH = [T0]; PHS = [math.radians(62)]
for i in range(N - 1): TH.append(TH[-1] + U[i] * E0 * rho(i + 1) / RH0); PHS.append(PHS[-1] + 2 * math.asin(min(1, U[i] * C / 2)))
TH = np.array(TH); TE = float(TH[-1]); DUR = TE + 2.0; SLT = np.array(Hs, float)
def tn(n): return float(np.interp(n, SLT, TH))
NT = 48; TA = 2 * math.pi / NT
def wav(out):
    import kalimba as K, soundfile as sf; SR = K.SR; st = np.zeros((int(SR * (DUR + 1)), 2), np.float32)
    def put(t, m, v, g, mat, pan, i): x = K.knock(m, v, mat, i % 7); a = int(t * SR); k = min(len(x), len(st) - a); st[a:a + k] += x[:k, None] * g * np.array([1 - pan, pan]) * 1.4
    for i, s in enumerate(Hs):
        c = i / N; r_ = max(rho(i), 1) / RH0; q = min(1, (r_ / .16) ** .6); pan = .5 + .2 * math.cos(PHS[i])
        if s in ML: put(TH[i], ML[s], .5 + .4 * c, (.44 + .30 * c) * (1.15 if s % 8 in (0, 4) else 1) * q, 'iron', pan, i)
        else: b_ = 35 if PH[s // 32][0] is MB else 42; put(TH[i], b_, .9, (.50 + .2 * c) * q, 'ironlong', .5, i); put(TH[i], b_ - 12, 1, (.45 + .2 * c) * q, 'ironlong', .5, i)
    for k, (m, b) in enumerate(PH):
        for o in range(0, 30, 2):
            t = tn(32 * k + o); r_ = float(np.interp(t, TH, [rho(i) for i in range(N)])) / RH0
            if r_ < .12: continue
            br, q = o // 8, o % 8; L = ([35, 42, 35, 42] if br < 3 else [38, 45, 38, 45]) if m is MB else ([42, 49, 42, 49] if br % 2 == 0 else [38, 46, 42, 49]); put(t, L[q // 2] + 12, .6, .28 + .01 * k, 'ironlong', .5, o)
    pk = np.abs(st).max(); tk = np.arange(int(.42 * SR)) / SR; kk = np.sin(2 * np.pi * (46 * tk + 105 * .032 * (1 - np.exp(-tk / .032)))) * np.exp(-tk / .13) * np.minimum(1, tk / .002) * np.minimum(1, (.42 - tk) / .05); kk = np.tanh(1.6 * kk) / np.tanh(1.6); last = -9
    for k in range(4, 12):   # 後半：バスドラム（拍に合わせる。速くなったら間引く）
        for o in range(0, 30, 2):
            t = tn(32 * k + o)
            if t - last > .26 and (o % 8 == 0 or t - last > .30): last = t; a = int(t * SR); st[a:a + len(kk)] += (kk * (.10 + .20 * (k - 4) / 7) * pk)[:, None]
    for m, g in ((23, .9), (35, .9), (47, .5)): put(TE, m, 1, g, 'ironlong', .5, m)   # はまった瞬間
    a = int(TE * SR); st[a:a + len(kk)] += (kk * .55 * pk)[:, None]
    x = K.room(st, .10, 1.1)[:int(SR * DUR)]; tt = np.arange(len(x)) / SR; x *= np.minimum(1, (DUR - tt) / .6)[:, None]; sf.write(out, x * (.89 / np.abs(x).max()), SR, subtype='PCM_24')
rng = np.random.default_rng(3); nz = lambda n: cv2.resize(rng.normal(0, 1, (n, n)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_CUBIC); w1 = nz(6) + .5 * nz(14); yy_, xx_ = np.mgrid[0:1024, 0:1024].astype(np.float32); TX = np.sin((xx_ * .9 + yy_ * .5) / 70 + 2.6 * w1) * .5 + .5; TX = np.clip(TX ** 2.2 + .12 * nz(40), 0, 1).astype(np.float32)   # 緑のマーブル
yg, xg = np.mgrid[0:H, 0:W].astype(np.float32)
def state(t):
    """中心、玉の半径、当たった回数、つぶれ"""
    i = int(np.searchsorted(TH, t, 'right'))   # i＝当たった回数
    if i == 0: u = (T0 - t); r = rho(0); p = np.array([math.cos(PHS[0]), math.sin(PHS[0])]) * r; v = C * RH0 / E0; d = np.array([math.cos(PHS[0] - .35), math.sin(PHS[0] - .35)]); s = min(v * u, 1.15 * r); return p - d * s, RR - r, 0, 0.
    j = i - 1; a = t - TH[j]; r0, r1 = rho(j), rho(i); g = 1 - math.exp(-a / .05); r = r1
    if i >= N: return np.array([math.cos(PHS[j]), math.sin(PHS[j])]) * r0 * max(0, 1 - a / .05), RR - r0 * max(0, 1 - a / .05), N, a
    f = min(1, a / max(1e-4, TH[i] - TH[j])); p0, p1 = (np.array([math.cos(PHS[q]), math.sin(PHS[q])]) for q in (j, i)); return (p0 + (p1 - p0) * f) * r1, RR - r1, i, a
def bg():
    d = np.hypot(xg - CX, yg - CY); im = np.array([17, 22, 29.]) * (1.15 - .35 * np.clip(d / 1000, 0, 1))[..., None]; ins = np.clip(RR + 2 - d, 0, 1)[..., None]; return (im * (1 - ins) + np.array([10, 13, 18.]) * ins).astype(np.float32)
BG = bg(); hv = np.array([-.55, -.83]); IDX = [int(round(p / TA)) % NT for p in PHS]
def frame(t):
    im = BG.copy(); g = np.zeros_like(im); p, rb, i, a_ = state(t); pr = i / N; lit = np.zeros(NT); glow = np.zeros(NT); psh = np.zeros(NT)
    for j in range(i):   # 踏まれた板は薄く緑に残る
        lit[IDX[j]] = min(1, lit[IDX[j]] * .9 + .30) if j < N else 0
    dec = .20 + .10 * pr
    for j in range(max(0, i - 26), i):   # 当たった板が光り、左右へ帯が流れる
        a = t - TH[j]; w = .9
        for d in range(0, 5 + int(3 * pr)):
            b = a - .030 * d
            if b < 0: break
            z = w * .66 ** d * math.exp(-b / (dec if d == 0 else .10))
            for s in ((1, -1) if d else (1,)): q = (IDX[j] + s * d) % NT; glow[q] = max(glow[q], z)
        psh[IDX[j]] += 13 * math.exp(-a / .09) * math.sin(a * 46)
    if i >= N: glow = np.maximum(glow, math.exp(-a_ / .55))
    for k in range(NT):
        th = k * TA; q = np.linspace(th - TA * .46, th + TA * .46, 5); o = psh[k]; Ri, Ro = RR + 5 + o, RR + 50 + o; P = np.concatenate([np.stack([np.cos(q) * Ro, np.sin(q) * Ro], 1), np.stack([np.cos(q[::-1]) * Ri, np.sin(q[::-1]) * Ri], 1)]) + [CX, CY]; sh = .55 + .45 * max(0, -(np.cos(th) * hv[0] + np.sin(th) * hv[1]) * -1); f = glow[k]
        c = np.array([46, 62, 62.]) * sh * (1 - .6 * lit[k]) + np.array([18, 92, 62.]) * lit[k] * sh; hi = np.array([14, 156, 94.]) * min(1, f * 1.6) + np.array([130, 100, 88.]) * max(0, f - .42) * 1.7; MS.poly(im, P, c * (1 - .6 * f) + hi)
        qi = np.concatenate([np.stack([np.cos(q) * (Ri + 6), np.sin(q) * (Ri + 6)], 1), np.stack([np.cos(q[::-1]) * Ri, np.sin(q[::-1]) * Ri], 1)]) + [CX, CY]; MS.poly(im, qi, c * 1.6 * (1 - .5 * f) + hi * 1.1)
        if f > .03: MS.poly(g, P, hi * .8)
    K_ = 9   # 玉の残像（中心の通り道）
    for j in range(K_, 0, -1):
        pp, rr, ii, _ = state(max(0, t - j * .012)); x, y = pp + [CX, CY]; cv2.circle(im, (int(x * 16), int(y * 16)), int(rr * 16), tuple(float(v) for v in np.array([12, 74, 50.]) * (1 - j / (K_ + 1)) * .9 + [10, 13, 18]), 3, cv2.LINE_AA, 4)
    x0, y0 = p + [CX, CY]; A = .05 * math.exp(-a_ / .05) * math.cos(a_ * 60) * min(1, 40 / max(40, rb)) if 0 < i < N else 0; pn = PHS[max(0, i - 1)]; n = np.array([math.cos(pn), math.sin(pn)]); m = int(rb + 6); xa, xb, ya, yb = max(0, int(x0) - m), min(W, int(x0) + m + 2), max(0, int(y0) - m), min(H, int(y0) + m + 2)
    X, Y = (xg[ya:yb, xa:xb] - x0) / rb, (yg[ya:yb, xa:xb] - y0) / rb; un = X * n[0] + Y * n[1]; X, Y = X + un * A * n[0], Y + un * A * n[1]; d2 = X * X + Y * Y; Z = np.sqrt(np.clip(1 - d2, 0, 1)); al = np.clip((1 - np.sqrt(d2)) * rb + .5, 0, 1)[..., None]
    sp = -(t * 1.1); ct, st_ = math.cos(sp), math.sin(sp); u1, v1 = X * ct - Y * st_, X * st_ + Y * ct; k_ = np.arctan2(np.sqrt(d2), Z + 1e-3) / np.maximum(np.sqrt(d2), 1e-3); tx = cv2.remap(TX, (512 + u1 * k_ * 300).astype(np.float32), (512 + v1 * k_ * 300).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)[..., None]
    df = np.clip(X * -.45 + Y * -.62 + Z * .64, 0, 1)[..., None]; spc = np.clip(X * -.30 + Y * -.42 + Z * .86, 0, 1)[..., None] ** 60; rim = (1 - Z[..., None]) ** 3; col = (np.array([6, 48, 32.]) * (1 - tx) + np.array([38, 150, 100.]) * tx) * (.22 + 1.0 * df) + np.array([190, 230, 210.]) * .55 * spc + np.array([20, 80, 58.]) * rim * .6; im[ya:yb, xa:xb] = im[ya:yb, xa:xb] * (1 - al) + col * al
    im = M.finish(im, g * .8); Q = Image.fromarray(im.astype(np.uint8)).convert('RGBA'); O = Image.new('RGBA', Q.size); dr = ImageDraw.Draw(O); w = lambda v: (250, 244, 232, int(v)); bp = 146 * RH0 / max(rho(min(i, N - 6)), 1e-3); fo = 1 if i < N else max(0, 1 - a_ / .25)
    for y_, tx_, sz, b_, v in ((142, "In the Hall of the Mountain King", 36, 1, 225), (188, "山の魔王の宮殿にて", 32, 1, 215), (228, "Edvard Grieg   ·   In der Halle des Bergkönigs", 23, 0, 165), (300, f"{bp:,.0f} BPM", 56, 1, 240), (350, f"Bounce {i}   ·   Aufprall {i}", 27, 0, 170)): dr.text((W / 2, y_), tx_, font=TK.fnt(sz) if b_ else TK.fnt(sz, False), fill=w(v * fo), anchor='mm')
    return np.asarray(Image.alpha_composite(Q, O).convert('RGB'))
if __name__ == '__main__':
    OS, CRF = ('1080x1920', '16') if os.environ.get('FULL') else ('720x1280', '20'); c = sys.argv[1]
    if c == 'info': print('N', N, 'TE', round(TE, 2), 'DUR', round(DUR, 2), 'frames', int(DUR * 60)); print('units', {u: U.count(u) for u in set(U)}); print('t at bpm', [(b, round(float(np.interp(146 / b, [max(rho(i), 0) / RH0 for i in range(N)][::-1], TH[::-1])), 1)) for b in (200, 300, 484, 800, 1600)]); print('statement start', [round(tn(32 * k), 1) for k in range(12)])
    elif c == 'wav': wav(sys.argv[2])
    elif c == 'still': cv2.imwrite(sys.argv[2], np.concatenate([cv2.resize(frame(float(v)), (432, 768), interpolation=cv2.INTER_AREA) for v in sys.argv[3].split(',')], 1)[..., ::-1], [1, 92])
    else:
        q = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', OS, '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', CRF, '-pix_fmt', 'yuv420p', sys.argv[4]], stdin=subprocess.PIPE)
        for i in range(int(sys.argv[2]), min(int(DUR * 60), int(sys.argv[3]))): q.stdin.write(cv2.resize(frame(i / 60), tuple(map(int, OS.split('x'))), interpolation=cv2.INTER_AREA).tobytes())
        q.stdin.close(); q.wait(); print('done')
