# 正多角形のバウンド（1/1 持ち主「三角→四角みたいな正多角形へのトランスフォーム」「音楽はなり続けて、バウンドしたらbpmが早くなる」）
#   1回のバウンド＝1小節。弾むたびに高さが減り、間隔が同じ割合で縮む（跳ねる物と同じ）。その間隔がそのまま曲のテンポになる
#   形：内接円の半径 r はずっと同じ。当たった角が平らに切れて新しい面になり、残りの面が均等に並び直して、角が1つ増える。穴の幅＝円の直径なので、円に近づいて初めて通れる
#   使い方（output/polybounce で）：info / wav a.wav / still o.jpg t,t / part a b o.mp4（FULL=1 で 1080x1920）
import sys, math, os; sys.path.insert(0, '/home/claude/bungo/tools'); _a = sys.argv; sys.argv = ['x', 'B']
import numpy as np, cv2, subprocess, mking_mv as M, trendkit as TK; sys.argv = _a
from PIL import Image, ImageDraw
MS = M.MS; W, H = 1080, 1920; MB, MF = M.MB, M.MF
PH = [M.PH[i] for i in (0, 1, 2, 3, 4, 5, 10, 11)]; NB = 32; B0, B1 = 146., 500.; q_ = (B0 / B1) ** (1 / (NB - 1)); BT = [240 / B0 * q_ ** k for k in range(NB)]; T0 = BT[0] / 2
TB = [T0]
for v in BT: TB.append(TB[-1] + v)
TE = TB[-1]; DUR = TE + 1.7; bar = lambda t: int(np.searchsorted(TB, t, 'right')) - 1
tn = lambda n: TB[min(NB - 1, int(n // 8))] + (n - 8 * min(NB - 1, int(n // 8))) * BT[min(NB - 1, int(n // 8))] / 8
NOTES = [(k * 32 + o, b + p) for k, (m, b) in enumerate(PH) for o, p in m]
r0, hm, al, yb = 124., 128., math.radians(38), 1560.; ca, sa, ta = math.cos(al), math.sin(al), math.tan(al); hw = lambda y: np.where(np.asarray(y) < yb, hm + (yb - np.asarray(y)) * ta, hm)
G_ = 8 * 410 / BT[0] ** 2; RN = lambda n: r0 / math.cos(math.pi / n); X0, X1 = 232., hm - r0 * ca + 1
SG = [-1 if k % 2 else 1 for k in range(NB + 1)]; PHI = [math.atan2(sa, s * ca) for s in SG]
CP = []
for k in range(NB + 1): x = X1 + (X0 - X1) * (q_ ** k - q_ ** NB) / (1 - q_ ** NB); R = RN(3 + k); CP.append((540 + SG[k] * x, yb - (x + R / ca - hm) / ta))   # 当たる時の中心
DL = []   # 次の角が壁に向くまで回す角
for k in range(NB):
    n = 4 + k; st = 2 * math.pi / n; d = (PHI[k + 1] - PHI[k] - st / 2) % st; c = [d + st * j for j in range(-n, 2 * n)]; DL.append(min(c, key=lambda v: abs(v - 2.1)))
def pos(t):
    if t < T0: u = T0 - t; return CP[0][0] - 30 * u / T0 * 0, CP[0][1] - .5 * G_ * (T0 ** 2 - t ** 2)
    k = bar(t)
    if k >= NB: u = t - TE; x = CP[NB][0]; f = min(1, u / .16); return x + (540 - x) * f * f * (3 - 2 * f), CP[NB][1] + 60 * u + .5 * 2600 * u * u
    T = BT[k]; u = t - TB[k]; (xa, ya), (xb, yb_) = CP[k], CP[k + 1]; v = (yb_ - ya - .5 * G_ * T * T) / T; return xa + (xb - xa) * u / T, ya + v * u + .5 * G_ * u * u
def sides(t):
    """面の向き、中心からの距離、面の番号。面0＝いま当たってできた面"""
    if t < T0: st = 2 * math.pi / 3; a = PHI[0] + (np.arange(3) + .5) * st - 1.1 * (T0 - t); return a, np.full(3, r0), 3
    k = min(NB, bar(t)); n = 3 + k; u = t - TB[k]; w = min(1, u / min(.34, .55 * BT[min(k, NB - 1)])); w = 1 - (1 - w) ** 3; m = np.arange(n); a = np.concatenate([[0.], (m + .5) * 2 * math.pi / n * (1 - w) + (m + 1) * 2 * math.pi / (n + 1) * w]); d = np.full(n + 1, r0); d[0] = RN(n) + (r0 - RN(n)) * w
    return a + PHI[k] + (DL[k] * u / BT[k] if k < NB else 2.5 * u), d, n + 1
def verts(a, d):
    b, e = np.roll(a, 1), np.roll(d, 1); D = np.cos(b) * np.sin(a) - np.sin(b) * np.cos(a); return np.stack([(e * np.sin(a) - d * np.sin(b)) / D, (d * np.cos(b) - e * np.cos(a)) / D], 1)   # 面 i-1 と i の交点
NT = np.array([tn(n) for n, _ in NOTES]); NBAR = np.array([n // 8 for n, _ in NOTES]); NJ = np.zeros(len(NOTES), int)   # 小節の中で何番目の音か
for i in range(1, len(NOTES)): NJ[i] = NJ[i - 1] + 1 if NBAR[i] == NBAR[i - 1] else 0
NP = 13; YT = yb - (560 - hm) / ta; ED = [yb - ((560 * (hm / 560) ** (i / NP)) - hm) / ta for i in range(NP + 1)]
def wav(out):
    import kalimba as K, soundfile as sf; SR = K.SR; st = np.zeros((int(SR * (DUR + 1)), 2), np.float32)
    def put(t, m, v, g, mat, pan, i): x = K.knock(m, v, mat, i % 7); a = int(t * SR); k = min(len(x), len(st) - a); st[a:a + k] += x[:k, None] * g * np.array([1 - pan, pan]) * 1.4
    for i, (n, m) in enumerate(NOTES): c = n / 256; put(tn(n), m, .5 + .4 * c, (.44 + .32 * c) * (1.18 if n % 8 in (0, 4) else 1), 'iron', .5 + .16 * math.sin(2 * math.pi * n / 32), i)
    for k, (m, b) in enumerate(PH):
        for o in range(0, 32, 2):
            br, q = o // 8, o % 8; L = ([35, 42, 35, 42] if br < 3 else [38, 45, 38, 45]) if m is MB else ([42, 49, 42, 49] if br % 2 == 0 else [38, 46, 42, 49]); put(tn(32 * k + o), L[q // 2] + 12, .6, .30 + .02 * k, 'ironlong', .5, o)
    pk = np.abs(st).max(); tk = np.arange(int(.42 * SR)) / SR; kk = np.sin(2 * np.pi * (46 * tk + 105 * .032 * (1 - np.exp(-tk / .032)))) * np.exp(-tk / .13) * np.minimum(1, tk / .002) * np.minimum(1, (.42 - tk) / .05); kk = np.tanh(1.6 * kk) / np.tanh(1.6)
    for k in range(NB + 1):   # 当たった音＝低い一打。後半は小節の半ばにも入る
        c = k / NB; m = (35 if k >= 32 or PH[k // 4][0] is MB else 42) - (12 if k >= 32 or PH[k // 4][0] is MB else 12)
        for t, v in [(TB[k], 1.)] + ([(TB[k] + BT[k] / 2, .55)] if 14 <= k < NB else []): a = int(t * SR); st[a:a + len(kk)] += (kk * v * (.16 + .22 * c) * pk)[:, None]
        put(TB[k], m + 12, .9, .22 + .26 * c, 'ironlong', .5, k)
    x = K.room(st, .10, 1.0)[:int(SR * DUR)]; tt = np.arange(len(x)) / SR; x *= np.minimum(1, (DUR - tt) / .5)[:, None]; sf.write(out, x * (.89 / np.abs(x).max()), SR, subtype='PCM_24')
def bg():
    y = np.linspace(0, 1, H)[:, None, None]; im = ((np.array([24, 30, 39.]) * (1 - y) + np.array([34, 41, 50.]) * y) * np.ones((H, W, 1))).astype(np.float32); Y = np.array([-40, yb, H + 40.]); g = hw(Y); MS.poly(im, np.concatenate([np.stack([540 - g, Y], 1), np.stack([540 + g, Y], 1)[::-1]]), (11, 14, 19)); return im
BG = bg(); hv = np.array([-.55, -.83])
def frame(t):
    im = BG.copy(); g = np.zeros_like(im); K_ = bar(t); pr = max(0, min(1, K_ / NB)); lit = {}
    for k in range(max(0, K_ - 5), min(NB, K_) + 1):   # 当たった板が光り、帯が穴へ流れる
        a = t - TB[k]; cy = CP[k][1] + RN(3 + k) * sa; i0 = int(np.clip(np.searchsorted(ED, cy) - 1, 0, NP - 1))
        for d in range(0, 8):
            b = a - .04 * d
            if i0 + d >= NP or b < 0: break
            key = (SG[k], i0 + d); lit[key] = max(lit.get(key, 0), (.75 + .25 * pr) * (.84 + .1 * pr) ** d * math.exp(-b / (.22 if d == 0 else .13)))
    for s in (-1, 1):
        n = np.array([s * ca, sa]); A, B = np.array([540 + s * hm, yb]), np.array([540 + s * hm, H + 40.])
        for q in range(5): o = np.array([s * (4 + 8 * q), 0]); cv2.line(im, tuple(int(v * 16) for v in A + o), tuple(int(v * 16) for v in B + o), tuple(float(v) for v in np.array([70, 92, 92]) * .55 ** q + [20, 26, 32]), 9, cv2.LINE_AA, 4)
        for i in range(NP):
            y0, y1 = ED[i], ED[i + 1]; gp = (y1 - y0) * .04; f = lit.get((s, i), 0); th = 62 - 30 * i / NP; a, b = np.array([540 + s * float(hw(y0 + gp)), y0 + gp]) + n * 3, np.array([540 + s * float(hw(y1 - gp)), y1 - gp]) + n * 3; c = np.array([44, 62, 60.]) * (1 - .25 * ((i * 7 + (s > 0)) % 5) / 4); hi = np.array([14, 156, 94.]) * min(1, f * 1.7) + np.array([120, 96, 84.]) * max(0, f - .45) * 1.8
            MS.poly(im, np.array([a, b, b + n * th, a + n * th]), c * (1 - f * .6) + hi); MS.poly(im, np.array([a, b, b + n * 7, a + n * 7]), c * 1.55 * (1 - f * .5) + hi * 1.1)
            if f > .02: MS.poly(g, np.array([a, b, b + n * th, a + n * th]), hi * .7)
    C = np.array(pos(t)); a, d, n = sides(t); al_ = 0
    if C[1] < H + 260:
        V = verts(a, d); I = V * .56; Vn = np.roll(V, -1, 0); In = np.roll(I, -1, 0); F = np.zeros(n); D_ = .16 + .30 * pr
        for i in range(max(0, int(np.searchsorted(NT, t, 'right')) - 14), int(np.searchsorted(NT, t, 'right'))):   # 音が鳴るたびに、面が1枚ずつ順に光る。小節の1音目＝当たってできた面
            k = NBAR[i]; sh = K_ - k
            if sh > 1: continue
            j = NJ[i] % (4 + k); j = (j + sh) % n if sh else j; F[j] = max(F[j], math.exp(-(t - NT[i]) / D_))
        for j in range(n):
            nn = np.array([math.cos(a[j]), math.sin(a[j])]); sdw = .34 + .80 * max(0, nn @ hv) + .10 * (j % 2); f = F[j]; c = np.array([104, 128, 118.]) * sdw; hi = np.array([14, 156, 94.]) * min(1, f * 1.6) + np.array([130, 100, 88.]) * max(0, f - .4) * 1.7; P = np.array([V[j], Vn[j], In[j], I[j]]) + C
            MS.poly(im, P, c * (1 - .55 * f) + hi)
            if f > .03: MS.poly(g, P, hi * .75)
            cv2.line(im, tuple(int(v * 16) for v in V[j] + C), tuple(int(v * 16) for v in I[j] + C), tuple(float(v) for v in c * .45), 2, cv2.LINE_AA, 4)
        MS.poly(im, I + C, np.array([46, 62, 60.])); 
        for j in range(n): cv2.line(im, tuple(int(v * 16) for v in I[j] + C), tuple(int(v * 16) for v in In[j] + C), tuple(float(v) for v in np.array([120, 150, 138.]) * (.5 + .6 * F[j])), 2, cv2.LINE_AA, 4); cv2.line(im, tuple(int(v * 16) for v in V[j] + C), tuple(int(v * 16) for v in Vn[j] + C), (168., 196., 184.), 2, cv2.LINE_AA, 4)
        al_ = 1
    im = M.finish(im, g * .8); Q = Image.fromarray(im.astype(np.uint8)).convert('RGBA'); O = Image.new('RGBA', Q.size); dr = ImageDraw.Draw(O); w = lambda v: (250, 244, 232, int(v)); bp = 240 / BT[max(0, min(NB - 1, K_))]; fo = max(0, 1 - max(0, t - TE - .25) / .5)
    for y_, tx, sz, b_, v in ((142, "In the Hall of the Mountain King", 36, 1, 225), (188, "山の魔王の宮殿にて", 32, 1, 215), (228, "Edvard Grieg   ·   In der Halle des Bergkönigs", 23, 0, 165), (300, f"{bp:.0f} BPM", 56, 1, 240), (350, f"Bounce {max(0, K_ + 1)}   ·   Aufprall {max(0, K_ + 1)}", 27, 0, 170)): dr.text((W / 2, y_), tx, font=TK.fnt(sz) if b_ else TK.fnt(sz, False), fill=w(v * fo), anchor='mm')
    if al_: dr.text((C[0], C[1] - 3), str(n), font=TK.fnt(74), fill=w(245), anchor='mm')
    return np.asarray(Image.alpha_composite(Q, O).convert('RGB'))
if __name__ == '__main__':
    OS, CRF = ('1080x1920', '16') if os.environ.get('FULL') else ('720x1280', '20'); c = sys.argv[1]
    if c == 'info': print('TE', round(TE, 2), 'DUR', round(DUR, 2), 'frames', int(DUR * 60), 'bpm', [round(240 / v) for v in BT]); print('y', [round(p[1]) for p in CP]); print('x', [round(p[0]) for p in CP]); print('rot', [round(v, 2) for v in DL]); print('apex', round(min(pos(v)[1] for v in np.arange(0, 4, .02))), 'ytop wall', round(YT))
    elif c == 'wav': wav(sys.argv[2])
    elif c == 'still': cv2.imwrite(sys.argv[2], np.concatenate([cv2.resize(frame(float(v)), (432, 768), interpolation=cv2.INTER_AREA) for v in sys.argv[3].split(',')], 1)[..., ::-1], [1, 92])
    else:
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', OS, '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', CRF, '-pix_fmt', 'yuv420p', sys.argv[4]], stdin=subprocess.PIPE)
        for i in range(int(sys.argv[2]), min(int(DUR * 60), int(sys.argv[3]))): p.stdin.write(cv2.resize(frame(i / 60), tuple(map(int, OS.split('x'))), interpolation=cv2.INTER_AREA).tobytes())
        p.stdin.close(); p.wait(); print('done')
