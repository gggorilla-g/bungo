# canonflow.py — カノンのダイジェスト、1本の隊列の版。1/2 持ち主「順番に増える感減る感は欲しい」「最後の1個が恣意的」→「はい」
#   きまり：列ごとに坂の始まる所と終わる所が違う。列が始まると玉が1個落ちてきて隊列に加わり、列が終わると玉も落ちて抜ける。左から順。最後に残るのは最後に入ったサビの玉で、楽譜どおり続きの落ちサビ（21〜24小節）をそのまま弾く
#   隊列は画面の同じ高さにいて、坂が一定の速さで流れる。光は板ごとに先に焼きつけておく（canonreal.c の bake / flow）
#   使い方：canonflow.py o.mp4 / o.png 秒,秒 / o.wav     S（1.5＝1080x1920）SPP FPS
import sys, os, math, subprocess, ctypes, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); E = lambda k, d: float(os.environ.get(k, d))
import canonfull as F, canonsound as CS
Q, P = 1.0, 8.0; VZ, VY = 2.25, 1.125; HWI, RB, BK, PH, MREF, TH = 8.9, .66, .74, .11, 71, 11.; T0 = 1.1; END = 48.; DUR = T0 + END + .5
# 1/2 持ち主「最初は全部並んでた方がいい」→「a」：6列とも同じ縁から始まる坂。玉は空いている隣の列に1個ずつ落ちてきて加わる。列の終わりは左から順のまま
# 列：(場面＝2小節の番号, 玉が入る拍, 列が終わる拍)。サビの列だけは 9→10→11→12 と楽譜の続きを弾く
LANES = [(1, 0, 24), (3, 0, 28), (5, 4, 32), (7, 8, 36), (27, 12, 40), (9, 16, 48)]; NL = len(LANES); SABI = NL - 1; LW = 2 * HWI / NL; XC = [-HWI + LW * (a + .5) for a in range(NL)]
ALL = F.notes(1.0); LN = []
for a, (ph, s, e) in enumerate(LANES):
    N = []
    for c in range(6):
        b0 = 8. * (ph - 1 + (c - 2 if a == SABI else 0))
        for t, d, _, m in ALL:
            if b0 - 1e-6 <= t < b0 + 8 - 1e-6:
                t_ = t - b0 + 8 * c; d_ = min(d, b0 + 8 - t)
                if t_ < e - 1e-6: N.append((t_, min(d_, e - t_), m))
    assert any(abs(n[0] - s) < 1e-6 for n in N), a; N = [(n[0], (N[i + 1][0] if i < len(N) - 1 else e) - n[0], n[2]) for i, n in enumerate(N)]; LN.append(tuple(np.array(v) for v in zip(*N)))   # 板は次の音までつなげる（小節をまたぐ音・休みですき間をあけない）
py = lambda t: -t * VY; pz = lambda t: t * VZ; yof = lambda m: (m - MREF) * PH; lin = lambda c: np.where(np.asarray(c, float) <= .04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + .055) / 1.055) ** 2.4)
BX, LS = [], [0]
for a in range(NL):
    TT, DU, MI = LN[a]
    for k in range(len(TT)):
        u = min(1, max(0, (MI[k] - 59) / 24)); t_ = lin(np.array([.66, .43, .26]) * (1 - u) + np.array([.95, .80, .56]) * u); BX.append([-HWI + LW * a + .04, -HWI + LW * (a + 1) - .04, py(TT[k]) + yof(MI[k]), pz(TT[k]) - BK, pz(TT[k] + DU[k]) - BK - .025, *t_])
    LS.append(len(BX))
BX = np.array(BX, np.float32); LS = np.array(LS, np.int32); NB = len(BX)
def events():
    ev = []
    for a in range(NL):
        TT, DU, MI = LN[a]; s = LANES[a][1]; lo, hi = MI.min(), MI.max()
        for t, d, m in zip(TT, DU, MI):
            if t < s - 1e-6: continue   # 玉が入る前の段は鳴らない
            new = math.exp(-max(0, t - s - 5) / 3.); v = .38 + .36 * min(1, new); tone = .42
            if a == SABI: g = min(1, max(0, (t - 31.9) / .2)); v = .80 - .14 * g - .10 * min(1, max(0, (t - 38) / 3)); tone = .62 - .30 * g
            bt = t % 8; v *= 1.07 if abs(bt) < .01 or abs(bt - 4) < .01 else 1. if abs(bt - round(bt)) < .01 else .90
            v *= (.94 + .12 * (m - lo) / max(1, hi - lo)) * (1. if d >= .9 else .90 if d >= .45 else .78 if d >= .2 else .72); ev.append((T0 + t, int(m), v, -.62 + 1.24 * a / (NL - 1), float(d), tone, False))
    ev.sort(key=lambda e: -e[2]); keep = []; n_ = 0
    for e in ev:   # 半音でぶつかる瞬間は、後ろにいるほうを小さく
        h = any(k[0] < e[0] + min(e[4], .35) - .01 and e[0] < k[0] + min(k[4], .35) - .01 and abs(k[1] - e[1]) % 12 in (1, 11) for k in keep); n_ += h; keep.append((e[0], e[1], e[2] * (.38 if h else 1), *e[3:]))
    print('音', len(keep), 'うち小さくした音', n_)
    for n in range(int(END)): keep.append((T0 + n, [50, 45, 47, 42, 43, 38, 43, 45][n % 8], (.60 if n % 4 == 0 else .52) * (1 - .28 * min(1, max(0, (n - 30) / 10))), 0., 1., .15, True))
    return keep
def wav(p): return CS.render(events(), DUR + 1.5, p)
if sys.argv[1].endswith('.wav'): print(wav(sys.argv[1])); sys.exit()
# ---- 玉の道すじ（240分の1秒ごとの表） ----
def _floor(a, z): i, j = LS[a], LS[a + 1]; B_ = BX[i:j]; d = np.maximum(0, np.maximum(B_[:, 3] - z, z - B_[:, 4])); m = d < RB; return float((B_[m, 2] + np.sqrt(RB ** 2 - d[m] ** 2)).max()) if m.any() else -1e9
RT_ = 240; PATH = []
for a in range(NL):
    TT, DU, MI = LN[a]; s, e = LANES[a][1:]; n = len(TT); Nn = int((e - s) * RT_); tt = s + np.arange(Nn) / RT_; yb = np.zeros(Nn); Y = [py(t) + yof(m) + RB for t, m in zip(TT, MI)]; fl = np.array([_floor(a, pz(t)) for t in tt])
    for k in range(n):
        if TT[k] < s - 1e-6: continue
        t1 = TT[k + 1] if k < n - 1 else e; i = np.nonzero((tt >= TT[k] - 1e-9) & (tt < t1 - 1e-9))[0]; d = t1 - TT[k]; u = (tt[i] - TT[k]) / d; y0 = Y[k]; y1 = Y[k + 1] if k < n - 1 else y0; ue = max(0., 1 - BK / (VZ * d)); hq = .34 * min(1.1, d) ** 1.5
        if y1 < y0 and ue > .2: w = np.maximum(0, (u - ue) / (1 - ue)); g = np.minimum(1, u / ue); yb[i] = y0 + 2.4 * hq * g * (1 - g) + (y1 - y0) * w ** 3 + .48 * w * (1 - w)   # 板の上を進み、縁を越えてポトンと落ちる
        else:
            yb[i] = y0 * (1 - u) + y1 * u + 4 * hq * u * (1 - u)
            if y1 > y0: w = 4 * u * (1 - u); ok = (u > .08) & (u < .97); yb[i] += (min(2.2 * min(1., d / .5) ** 1.6, max(0., float(((fl[i] - yb[i]) / np.maximum(w, .05))[ok].max()))) if ok.any() else 0) * w
    L_ = np.maximum(0, fl - yb); dist = np.abs(tt[:, None] - TT[None]).min(1); K_ = 20 if DU.min() < .4 else 8; best = L_.copy()
    for dl in range(-K_, K_ + 1): best = np.maximum(best, np.roll(L_, dl) * math.cos(dl / (K_ + 1) * math.pi / 2) ** 2)
    PATH.append(yb + np.maximum(L_, best * np.clip(dist / .03, 0, 1) ** 2))
def dent(tau):
    D = np.zeros(NB, np.float32)
    for a in range(NL):
        TT, DU, MI = LN[a]; e = tau - TT; on = (e > 0) & (e < 1.6) & (TT >= LANES[a][1] - 1e-6); x = np.clip(e / .09, 0, 1); g = np.maximum(e - .09, 0) / .17; D[LS[a]:LS[a + 1]] = -np.where(on, x * x * (3 - 2 * x) * (1 + g) * np.exp(-g), 0) * np.sqrt(np.minimum(1, DU)) * .24
    return D
def ball(a, tau, dy):
    s, e = LANES[a][1:]; TT = LN[a][0]; n = len(TT); o = LS[a]
    if tau < s: q = (s - tau) / .95; return PATH[a][0] + 30 * q * q, pz(s), 1.
    if tau >= e - 1 / RT_: q = tau - e; return PATH[a][-1] - 6 * max(0, q) - 30 * q * q, pz(tau), float(np.clip(1.5 - q / .6, 0, 1))
    k = int(np.searchsorted(TT, tau + 1e-9, 'right')) - 1; t1 = TT[k + 1] if k < n - 1 else e; u = (tau - TT[k]) / (t1 - TT[k]); d1 = float(dy[o + k + 1]) if k < n - 1 else 0.; y = float(np.interp((tau - s) * RT_, np.arange(len(PATH[a])), PATH[a])) + float(dy[o + k]) * (1 - u) + d1 * u; z = pz(tau)
    B_ = BX[o:LS[a + 1]]; d = np.maximum(0, np.maximum(B_[:, 3] - z, z - B_[:, 4])); m = d < RB; return (max(y, float((B_[m, 2] + dy[o:LS[a + 1]][m] + np.sqrt(RB ** 2 - d[m] ** 2)).max())) if m.any() else y), z, 1.
# ---- カメラと光 ----
S = E('S', 1.5); W, H = int(720 * S), int(1280 * S); FPS = int(E('FPS', 30)); OC = np.array([0., 27., 42.]) * E('DIST', 1.); AT = np.array([0., -.72, 1.08]); fw = (AT - OC) / np.linalg.norm(AT - OC); rt = np.array([1., 0, 0]); up = np.cross(rt, fw); up *= np.sign(up[1]); FL = E('FL', 1660) * S; CX, CY = W / 2, E('CYR', 600) * S
SLP = VY / VZ; OFF = float((BX[:, 2] + SLP * BX[:, 4]).max()) + .3; KL = np.array([-.52, .80, .36]); so = f'/tmp/canonflow{os.getpid()}.so'; subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-w', os.path.join(HERE, 'canonreal.c'), '-o', so, '-lm']); LIB = ctypes.CDLL(so); os.remove(so); ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
PR = np.array([SLP, OFF, FL, CX, CY, *OC, *fw, *rt, *up, W, H, *KL, .17], np.float32); LIB.silver(1); LIB.setup(NL, ptr(LS), ptr(BX), ptr(PR)); BX0 = BX.copy()
DEN = E('DEN', 40) * S / 1.5 * 1.5; FI, FH, off = np.zeros((NB, 4, 3), np.int32), np.zeros((NB, 4), np.float32), 0
for a in range(NL):
    for b in range(LS[a], LS[a + 1]):
        x0, x1, y, z0, z1 = BX[b, :5]; hf = TH if b == LS[a + 1] - 1 else max(.5, float(y - BX[b + 1, 2]) + .7)
        for f, (w, h, dn) in enumerate(((x1 - x0, z1 - z0, DEN), (x1 - x0, hf, DEN if hf < 5 else DEN * .5), (z1 - z0, TH, DEN * .5), (z1 - z0, TH, DEN * .5))): FI[b, f] = max(2, int(math.ceil(w * dn))), max(2, int(math.ceil(h * dn))), off; FH[b, f] = h; off += int(FI[b, f, 0] * FI[b, f, 1])
TX = np.zeros((off, 9), np.float32); _t = time.time(); LIB.bake(NB, ptr(FI), ptr(FH), int(E('SPP', 48)), ctypes.c_float(SLP), ptr(OC.astype(np.float32)), ptr(TX)); print('板', NB, '焼きつけ', round(off / 1e6, 1), '百万点', round(time.time() - _t, 1), '秒', flush=True)
yy, xx = np.mgrid[0:H, 0:W]; ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
bg = (lin(np.array([.17, .115, .08])) * (np.clip(1.08 - np.hypot((xx - W / 2) / (560 * S), (yy - 690 * S) / (720 * S)), 0, 1) ** 1.5)[..., None]).astype(np.float32); HAZE = bg * .42 + .0006; bg = np.zeros_like(bg)   # うしろの暗い明かりは、木の奥にも同じだけ重ねる
POOL = ((1.12 - .55 * np.clip(np.hypot((xx - W / 2) / (480 * S), (yy - 640 * S) / (700 * S)), 0, 1.25) ** 2).clip(.12, 2) * (.02 + .98 * ss((yy / S - 120) / 260)))[..., None].astype(np.float32)   # 明かりは隊列のまわりに集まり、通りすぎた坂は上の闇に消える
from PIL import Image, ImageDraw
import trendkit as TK
FT = [TK.fnt(int(s * S)) for s in (26, 21, 15)]; _i = Image.new('L', (W, H), 0); _d = ImageDraw.Draw(_i)
for s, yv, f, v in (('Canon in D', 76, FT[0], 235), ('パッヘルベルのカノン', 106, FT[1], 215), ('J. Pachelbel  ·  Kanon in D-Dur', 130, FT[2], 130)): _d.text((W / 2, yv * S), s, font=f, fill=v, anchor='mm')
TXT = np.asarray(_i, np.float32)[..., None] / 255; DITH = (np.random.default_rng(1).random((H, W, 1)).astype(np.float32) - .5) / 255; WARM = np.array([.42, .36, .29]); _w = None
# カメラの横の位置：まだ終わっていない列の真ん中へ、ゆっくり寄る（向きは変えない）
_ct = np.arange(-4, END + 4, .05); _m = np.array([np.mean([XC[a] for a in range(NL) if min(max(t, 0), END - .1) < LANES[a][2]]) for t in _ct]); _k = np.exp(-.5 * (np.arange(-240, 241) * .05 / 3.6) ** 2); _m = np.convolve(np.pad(_m, 240, mode='edge'), _k / _k.sum(), 'valid') * E('PAN', .80)
def frame(t):
    global _w
    if _w is None: _w = [np.zeros((H, W, 3), np.float32) for _ in range(4)] + [np.zeros((H, W), np.int32), np.zeros((H, W, 3), np.float32)]
    tau = t - T0; k = .6; tc = (tau + k * math.exp(-tau / k) - k) if tau > 0 else 0.; C = OC + np.array([float(np.interp(tau, _ct, _m)), py(tc), pz(tc)]); LIB.cam(ptr(C.astype(np.float32)))
    dy = dent(tau); B1 = BX0.copy(); B1[:, 2] += dy; LIB.flow(ptr(B1), ptr(dy), ptr(FI), ptr(FH), ptr(TX), *[ptr(a) for a in _w])
    bl, lit = [], np.zeros((NB, 3), np.float32)
    for a in range(NL):
        s, e = LANES[a][1:]
        if tau < s - .95 or tau > e + .9: continue
        y, z, al = ball(a, tau, dy); bl.append([XC[a], y, z, RB, *WARM, al]); g = tau - LN[a][0]; lit[LS[a]:LS[a + 1]] = np.where((g >= 0) & (g < 1.4) & (LN[a][0] >= s - 1e-6), np.exp(-np.maximum(g, 0) / .22), 0)[:, None] * WARM * .6
    bl.sort(key=lambda b: b[2]); A = np.array(bl or [[0] * 8], np.float32); SG = np.zeros((1, 2), np.int32); out = np.zeros((H, W, 3), np.float32)
    LIB.frame(*[ptr(a) for a in _w], ptr(bg), len(bl), ptr(A), 0, ptr(SG), ptr(lit), ctypes.c_float(.05), ptr(out))
    x = out * POOL * E('EXP', .60) + HAZE; x = x * (1 + x / 5.0) / (1 + x * .62) * 1.05; x = np.clip(x, 0, 1); x = np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055); x = x * (1 - TXT) + TXT * np.array([.95, .90, .80], np.float32)
    return (np.clip(x + DITH, 0, 1) * 255 + .5).astype(np.uint8)
if __name__ == '__main__':
    o = sys.argv[1]
    if o.endswith('.png'): _t = time.time(); im = [frame(float(s)) for s in sys.argv[2].split(',')]; print('1コマ', round((time.time() - _t) / len(im), 2), '秒'); Image.fromarray(np.hstack(im)).save(o); sys.exit()
    wv = f'/tmp/canonflow{os.getpid()}.wav'; print(wav(wv)); n = int(DUR * FPS); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wv, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-t', str(DUR), '-af', f'afade=t=out:st={DUR-.9}:d=0.9', o], stdin=subprocess.PIPE)
    def job(i): return frame(i / FPS).tobytes()
    with Pool(2) as p:
        for b in p.imap(job, range(n), chunksize=4): ff.stdin.write(b)
    ff.stdin.close(); print('ffmpeg', ff.wait(), n); os.remove(wv)
