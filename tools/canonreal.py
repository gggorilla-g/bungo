# canonreal.py — 8つの旋律のカノン、立体の光で描く版。1/2 持ち主「もう少しリアル志向でいくか モデリング」「音階による段の上下つけると紐の角度が変わって見応えあるかも」
#   旋律・時間・音は canonlanes.py をそのまま使う。絵は canonreal.c（光線の計算）。段の高さ＝坂＋音の高さ（1半音 PH）
#   使い方：canonreal.py o.mp4 / o.png 秒,秒    S=1.0（720x1280）/1.5（1080x1920）、SPP、FPS
import sys, os, math, subprocess, ctypes, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); E = lambda k, d: float(os.environ.get(k, d))
src = open(os.path.join(HERE, 'canonlanes.py')).read(); exec(src.split('ALLM = np.concatenate')[0].split('import sys, os', 1)[0] + 'import sys, os' + src.split('import sys, os', 1)[1].split('ALLM = np.concatenate')[0]); exec('def events():' + src.split('def events():', 1)[1].split("if __name__ == '__main__':")[0])
S = E('S', 1.5); W0, H0 = 720, 1280; W, H = int(W0 * S), int(H0 * S); FPS = int(E('FPS', 30)); ONLYWAV = E('ONLYWAV', 0); FL_, CX_, CY_ = FL * S * .965, W / 2, (E('CYR', 738)) * S; PH = E('PH', .11); MREF = 71; BK = .60; NRC = NR
RB = E('RB', .58)
yof = lambda m: (m - MREF) * PH
lin = lambda c: np.where(np.asarray(c, float) <= .04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + .055) / 1.055) ** 2.4)
BX, LS, IDX = [], [0], []
# 棚：1/2 持ち主「ぼやーって出てくるのが恣意的」→ 使う玉を全部、最初から坂の上の棚に並べておく。そこから転がり出し、縁から1段めへ落ちて拍の頭に着く。列の玉がなくなると、その列は終わる
SPC = 2 * RB + .07; ZF = -BK - RB - .30; SHY = max(py(0) + yof(l[2][0]) for l in LN) + .75; SHZ = ZF - SPC * (max(len(v) for v in ROWS) - 1) - RB - .35; TR = 2 * -ZF / VZ   # 列の先頭の位置、棚の高さ、棚の奥、転がり出してから着くまでの秒
for a_ in range(NL):
    TT, DU, MI = LN[a_]
    BX.append([-HWI + LW * a_ + .035, -HWI + LW * (a_ + 1) - .035, SHY, SHZ, -BK - .025, *lin(np.array([.80, .60, .40]))]); IDX.append((a_, -1))
    for k in range(len(TT)):
        u = min(1, max(0, (MI[k] - 59) / 24)); t_ = lin(np.array([.66, .43, .26]) * (1 - u) + np.array([.95, .80, .56]) * u); z0 = pz(TT[k]) - BK; nx = TT[k + 1] if k < len(TT) - 1 else NP * P; z1 = pz(TT[k] + DU[k]) - BK - .025
        BX.append([-HWI + LW * a_ + .035, -HWI + LW * (a_ + 1) - .035, py(TT[k]) + yof(MI[k]), z0, z1, *t_]); IDX.append((a_, k))
    LS.append(len(BX))
BX = np.array(BX, np.float32); LS = np.array(LS, np.int32); SLP = VY / VZ; OFF = float((BX[:, 2] + SLP * BX[:, 4]).max()) + .8
so = '/tmp/canonreal.so'; subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-w', os.path.join(HERE, 'canonreal.c'), '-o', so, '-lm']); LIB = ctypes.CDLL(so); ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
KL = np.array([-.52, .80, .36]); PR = np.array([SLP, OFF, FL_, CX_, CY_, *C0, *fw, *rt, *up, W, H, *KL, E('KA', .17)], np.float32); SIL = int(E('SILVER', 1)); STRG = int(E('STRG', 0)); LIB.silver(SIL); LIB.setup(NL, ptr(LS), ptr(BX), ptr(PR))
key, amb, pos, nor, alb = [np.zeros((H, W, 3), np.float32) for _ in range(5)]; ids = np.zeros((H, W), np.int32)
import time; _t0 = time.time(); LIB.still(int(E('SPP', 48)), ptr(key), ptr(amb), ptr(pos), ptr(nor), ptr(ids), ptr(alb)); print('木の計算', round(time.time() - _t0, 1), '秒', flush=True)
yy, xx = np.mgrid[0:H, 0:W]; bg = (lin(np.array([.17, .115, .08])) * (np.clip(1.08 - np.hypot((xx - W / 2) / (560 * S), (yy - 690 * S) / (720 * S)), 0, 1) ** 1.5)[..., None] * 1.0 + .0008).astype(np.float32)
_c = np.array([[238, 128, 150.], [246, 170, 104], [240, 214, 112]]); PAL = [lin((_c[0] + (_c[1] - _c[0]) * u * 2 if u < .5 else _c[1] + (_c[2] - _c[1]) * (u * 2 - 1)) / 255) ** 1.25 for u in np.linspace(0, 1, NL)]
if SIL: PAL = [np.array([.42, .36, .29])] * NL   # 銀の玉：当たった板は、色ではなくあたたかい明かりで少しだけ明るくなる（1/2 持ち主「銀の玉にして紐消して」）
from PIL import Image, ImageDraw, ImageFont
import trendkit as TK
FT = [TK.fnt(int(s * S)) for s in (26, 21, 15)]; _t = Image.new('L', (W, H), 0); _d = ImageDraw.Draw(_t)
for s, yv, f, v in (('Canon in D', 76, FT[0], 235), ('パッヘルベルのカノン', 106, FT[1], 215), ('J. Pachelbel  ·  Kanon in D-Dur', 130, FT[2], 130)): _d.text((W / 2, yv * S), s, font=f, fill=v, anchor='mm')
TXT = np.asarray(_t, np.float32)[..., None] / 255; XC = [-HWI + LW * (a_ + .5) for a_ in range(NL)]; DITH = (np.random.default_rng(1).random((H, W, 1)).astype(np.float32) - .5) / 255
POOL = (1.12 - .62 * np.clip(np.hypot((xx - W / 2) / (430 * S), (yy - 660 * S) / (700 * S)), 0, 1.25) ** 2).clip(.12, 2)[..., None].astype(np.float32)   # 明かりは真ん中に集まり、上下の端は暗くなる（坂のカノンの暗さに合わせる）
HOPQ = E('HOPQ', .34)   # 4分音符の跳ぶ高さ（1/2 持ち主「広い床の球が跳ねすぎてる」→ 2.4 から下げた）
def ball(a_, tau):   # 玉の中心（x, y, z）と透明度
    TT, DU, MI = LN[a_]; n = len(TT); k = int(np.searchsorted(TT, tau + 1e-9, 'right')) - 1; Y = lambda j: py(TT[j]) + yof(MI[j])
    if k < 0:
        z = ZF + .5 * (VZ / TR) * max(0., tau + TR) ** 2; w = min(1., max(0., (z + BK) / BK)); return XC[a_], SHY + (Y(0) - SHY) * w ** 3 + 4 * .10 * w * (1 - w) + RB, z, 1.
    if tau >= NP * P: e = tau - NP * P; return XC[a_], py(NP * P) + yof(MI[-1]) + RB - 9 * e - 30 * e * e, pz(tau) + 2 * e, 1.
    e = tau - TT[k]; t1, y1 = (TT[k + 1], Y(k + 1)) if k < n - 1 else (NP * P, py(NP * P) + yof(MI[k])); d = t1 - TT[k]; u = e / d
    ue = max(0., 1 - BK / (VZ * d)); hq = HOPQ * min(1.1, d / Q) ** 1.5
    # 下りは、板の上をほぼ水平に進み、縁を越えてからポトンと落ち、拍の頭で次の板に着く（1/2 持ち主「ポトンって感じでもいいけどね」）
    if y1 < Y(k) and ue > .2: w = max(0., (u - ue) / (1 - ue)); g_ = min(1., u / ue); return XC[a_], Y(k) + 4 * hq * g_ * (1 - g_) * .6 + (y1 - Y(k)) * w ** 3 + 4 * .12 * w * (1 - w) + RB, pz(tau), 1.
    return XC[a_], Y(k) * (1 - u) + y1 * u + 4 * hq * u * (1 - u) + RB, pz(tau), 1.
def ride(a_, tau, dy):   # 玉は、乗っている板・次に乗る板の上下についていく
    TT = LN[a_][0]; n = len(TT); k = int(np.searchsorted(TT, tau + 1e-9, 'right')) - 1; o = LS[a_] + 1
    if k < 0: return 0.
    if tau >= NP * P: return 0.
    if k == n - 1: return float(dy[o + k]) * (1 - (tau - TT[k]) / (NP * P - TT[k]))
    u = (tau - TT[k]) / (TT[k + 1] - TT[k]); return float(dy[o + k]) * (1 - u) + float(dy[o + k + 1]) * u
# 玉の道すじ（板が止まっているとき）を 240 分の1秒ごとの表にしておく：次の板が高いときは、越えられる高さまで大きく跳ぶ。細かい板では、上がる手前からなめらかに持ち上げる
def _floor(a_, z): i, j = LS[a_], LS[a_ + 1]; B_ = BX[i:j]; d = np.maximum(0, np.maximum(B_[:, 3] - z, z - B_[:, 4])); m = d < RB; return float((B_[m, 2] + np.sqrt(RB ** 2 - d[m] ** 2)).max()) if m.any() else -1e9
RT_ = 240; PATH = []
for a_ in range(NL):
    TT, DU, MI = LN[a_]; n = len(TT); N_ = int(NP * P * RT_) + 1; yb = np.array([ball(a_, i / RT_)[1] for i in range(N_)]); fl = np.array([_floor(a_, float(pz(i / RT_))) for i in range(N_)])
    for k in range(n):
        t1 = TT[k + 1] if k < n - 1 else NP * P; i = np.arange(int(np.ceil(TT[k] * RT_)), min(N_, int(np.ceil(t1 * RT_)))); u = (i / RT_ - TT[k]) / (t1 - TT[k]); w = 4 * u * (1 - u); ok = (u > .08) & (u < .97)
        if ok.any() and k < n - 1 and MI[k + 1] * PH + py(TT[k + 1]) > MI[k] * PH + py(TT[k]): yb[i] += min(2.2 * min(1., (t1 - TT[k]) / (Q * .5)) ** 1.6, max(0., float(((fl[i] - yb[i]) / np.maximum(w, .05))[ok].max()))) * w
    L_ = np.maximum(0, fl - yb); dist = np.abs(np.arange(N_)[:, None] / RT_ - np.r_[TT, NP * P][None]).min(1); K_ = 20 if DU.min() < Q * .4 else 8; best = L_.copy()
    for dl in range(-K_, K_ + 1): best = np.maximum(best, np.roll(L_, dl) * math.cos(dl / (K_ + 1) * math.pi / 2) ** 2)
    PATH.append(yb + np.maximum(L_, best * np.clip(dist / .03, 0, 1) ** 2))   # 着地の瞬間は持ち上げない
def path(a_, tau, y): return float(np.interp(tau * RT_, np.arange(len(PATH[a_])), PATH[a_])) if 0 <= tau < NP * P - 1 / RT_ else y
def onto(a_, tau, y, z, dy):   # 玉の丸みが触れる板（前後の板も）より下へは行かない＝板に埋まらない
    if tau >= NP * P - .02: return y
    i, j = LS[a_], LS[a_ + 1]; B_ = BX[i:j]; d = np.maximum(0, np.maximum(B_[:, 3] - z, z - B_[:, 4])); m = d < RB
    return max(y, float((B_[m, 2] + dy[i:j][m] + np.sqrt(RB ** 2 - d[m] ** 2)).max())) if m.any() else y
# 板の沈み：当たった板だけが浅く沈み、はね返らずに静かにもどる（1/2 持ち主「ボヨンって感じがやかましいな」→ まわりへ広がるゆれと盛り上がりはやめた）。深さは音の長さで決まる
DEP = E('DEP', .24)
def dent(t):
    D = np.zeros(len(BX), np.float32)
    for a_ in range(NL):
        TT, DU, MI = LN[a_]; A_ = np.sqrt(np.minimum(1, DU / Q)); v = np.zeros(len(TT))
        for r in rows(a_):
            e = t - T0 - r * P - TT; on = (e > 0) & (e < 1.6) & ((r >= 0) | (TT >= P - 1e-6)); x = np.clip(e / .09, 0, 1); v = np.maximum(v, np.where(on, x * x * (3 - 2 * x) * (1 + np.maximum(e - .09, 0) / .17) * np.exp(-np.maximum(e - .09, 0) / .17), 0))
        D[LS[a_] + 1:LS[a_ + 1]] = -v * A_ * DEP
    return D
_w = None
def frame(t):
    global _w
    if _w is None: _w = [np.empty_like(a) for a in (key, amb, pos, nor, ids, alb)] + [np.empty((H, W), np.uint8)]
    for a, b in zip(_w, (key, amb, pos, nor, ids, alb)): np.copyto(a, b)
    dy = dent(t); dy[abs(dy) < .002] = 0; B1 = BX.copy(); B1[:, 2] += dy; LIB.move(ptr(B1), ptr(dy), ptr(key), ptr(amb), ptr(alb), ptr(ids), *[ptr(a) for a in _w])
    bl, seg, lit = [], [], np.zeros((len(BX), 3), np.float32)
    for r in range(-1, NR):
        tau = t - T0 - r * P
        if tau > NP * P + .8 or (r < 0 and tau < P - .75): continue
        for a_ in [v for v in range(NL) if r in rows(v)]:
            if tau < -TR:   # 棚で待っている玉：前の玉が出るたびに1つ前へつめる
                i_ = rows(a_).index(r); adv = sum(np.clip((t - T0 - r2 * P + TR - .12) / .8, 0, 1) ** 2 * (3 - 2 * np.clip((t - T0 - r2 * P + TR - .12) / .8, 0, 1)) for r2 in rows(a_)[:i_]); bl.append([XC[a_], SHY + RB, ZF - SPC * (i_ - float(adv)), RB, *PAL[a_], 1., r, a_]); continue
            x, y, z, al = ball(a_, tau)
            if r < 0 and tau < P: k0 = int(np.searchsorted(LN[a_][0], P - 1e-6)); y = py(LN[a_][0][k0]) + yof(LN[a_][2][k0]) + RB + 14.6 * ((P - tau) / .75) ** 2; z = pz(P)   # はじめの1個は、坂の真ん中へ落ちてくる
            elif tau >= 0: y = onto(a_, tau, path(a_, tau, y) + ride(a_, tau, dy), z, dy)
            bl.append([x, y, z, RB, *PAL[a_], al, r, a_]); e = tau - LN[a_][0]; on = (e >= 0) & (e < 1.4) & ((r >= 0) | (LN[a_][0] >= P - 1e-6)); lit[LS[a_] + 1:LS[a_ + 1]] += (np.where(on, np.exp(-np.maximum(e, 0) / .22), 0)[:, None] * PAL[a_] * E('LIT', .55)).astype(np.float32)
    bl.sort(key=lambda b: b[2]); ix = {(b[8], b[9]): i for i, b in enumerate(bl)}; seg = [(i, ix[(r, a + 1)]) for (r, a), i in ix.items() if STRG and (r, a + 1) in ix]
    A = np.array([b[:8] for b in bl] or [[0, 0, 0, 0, 0, 0, 0, 0]], np.float32); SG = np.array(seg or [[0, 0]], np.int32); out = np.zeros((H, W, 3), np.float32)
    LIB.frame(*[ptr(a) for a in _w[:6]], ptr(bg), len(bl), ptr(A), len(seg), ptr(SG), ptr(lit), ctypes.c_float(.05), ptr(out))
    x = out * POOL * E('EXP', .60); x = x * (1 + x / 5.0) / (1 + x * .62) * 1.05; x = np.clip(x, 0, 1); x = np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055); x = x * (1 - TXT) + TXT * np.array([.95, .90, .80], np.float32)
    return (np.clip(x + DITH, 0, 1) * 255 + .5).astype(np.uint8)
if __name__ == '__main__':
    o = sys.argv[1]
    if o.endswith('.png'): Image.fromarray(np.hstack([frame(float(s)) for s in sys.argv[2].split(',')])).save(o); sys.exit()
    wv = '/tmp/canonreal.wav'; wav(wv); n = int(DUR * FPS); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wv, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-t', str(DUR), '-af', f'afade=t=out:st={DUR-.6}:d=0.6', o], stdin=subprocess.PIPE)
    def job(i): return frame(i / FPS).tobytes()
    with Pool(2) as p:
        for b in p.imap(job, range(n), chunksize=4): ff.stdin.write(b)
    ff.stdin.close(); print('ffmpeg', ff.wait(), n); os.remove(wv)
