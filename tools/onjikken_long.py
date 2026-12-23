# onjikken_long.py — 長尺「円だけの音楽」：文字なし・16:9・504秒（42周×12秒）・ループ
#   持ち主 12/23：「カクカクしすぎないように」「恣意的になりすぎたくない。ハンスジマーになりたい」「（試作3）おもろ」「（ショート）理屈っぽすぎる」
#   きまり：n番目の玉は12秒で n 周し、前の玉の上に乗る。変えるのは玉の大きさと出発の向き（c_n）だけ
#     1 のこぎり c=1/n         ゆっくり上がって一気に落ちる   0〜108秒（試作3と同じ育ち方）
#     2 花       c=-i/n 1,5,9,13番  寄せて返す（道すじは4つの花びら） 108〜168
#     3 四角     c=-1/n 奇数    鳴る／止まる                   168〜264
#     4 1点      c=i・同じ大きさ 静けさと一撃                   264〜324
#     5 カノンの旋律 8音の高さを円に分けたもの（フーリエ係数）    324〜480 → 玉1個へ戻る 504
#   先端の高さ＝弦の大きさと明るさ（1〜4）。5では先端の高さ＝旋律の高さ
#   python3 tools/onjikken_long.py [stills|audio|video|all]
import math, os, sys, subprocess
import numpy as np, cv2
from PIL import Image
from scipy.signal import butter, sosfilt, oaconvolve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import onjikken as O, onjikken3 as M
T, K, SR, W, H, FPS = O.T, O.K, O.SR, O.W, O.H, O.FPS; poly, ring, mix, sst = O.poly, O.ring, O.mix, M.sst
CYC, NV, DUR, CHL = 12.0, 16, 504.0, 1.5; NF = int(DUR * FPS); N = np.arange(1, NV + 1)
def hx(i): u = i / (NV - 1); a = np.array([[120, 204, 190], [238, 214, 118], [246, 168, 104], [236, 116, 142], [178, 140, 214]], float); x = u * 4; k = min(3, int(x)); return tuple(int(v) for v in a[k] + (a[k + 1] - a[k]) * (x - k))
COL = [hx(i) for i in range(NV)]; O.SPB = [T.sprite(c, 40) for c in COL]
# カノンの旋律（1周8音）の高さを、円の大きさと向きへ
MEL = np.array(M.MEL, float); q_ = np.arange(4800) / 4800 * 8; k_ = q_.astype(int) % 8; fr = q_ % 1; hgt = MEL[k_] + (MEL[(k_ + 1) % 8] - MEL[k_]) * sst(.80, 1.0, fr) * .5 + (MEL[(k_ - 1) % 8] - MEL[k_]) * (1 - sst(0, .20, fr)) * .5
MID = hgt.mean(); PX = 1.62 / (66 - MID); FT = np.fft.rfft((hgt - MID) * PX) / 4800 * 2
odd = N % 2 == 1; TG = [np.where(N <= 8, 1 / N, 0) + 0j, np.where((N - 1) % 4 == 0, -1.12j / N, 0), np.where(odd, -1.25 / N, 0) + 0j, np.where(N <= 12, .165j, 0), 1j * np.conj(FT[1:NV + 1])]
IN_ = [[0] + [12 * i for i in range(1, 8)] + [0] * 8, [108, 0, 0, 0, 120, 0, 0, 0, 132, 0, 0, 0, 144, 0, 0, 0], [168, 0, 180, 0, 192, 0, 204, 0, 216, 0, 228, 0, 240, 0, 240, 0], [264] * NV, [324, 336, 348, 360, 372, 384, 396, 396, 408, 408, 420, 420, 432, 432, 432, 432]]
def wts(t):
    """各楽章の各玉の濃さ [5, NV, ...t]。次の楽章へは、玉ごとに同じ12秒の中で入れかわる"""
    t = np.asarray(t, float) % DUR; w = np.zeros((5, NV) + t.shape)
    for m in range(5):
        for i in range(NV):
            if abs(TG[m][i]) < 1e-9: continue
            a = IN_[m][i]; up = np.ones_like(t) if (m == 0 and i == 0) else sst(a, a + (12 if m != 4 or i < 12 else 14), t)
            e = [108 + (7 - i) * .9, 168, 264, 324, 480 + (15 - i) * .75][m]; dn = sst(e, e + ([9, 11, 11, 11, 11][m]), t)
            w[m, i] = up * (1 - dn)
    w[0, 0] = np.maximum(1 - sst(108, 118, t), sst(491, 503, t)); return w
def coef(t): w = wts(t); return np.einsum("mi...,mi->i...", w, np.array(TG)), w
def off(t): c, w = coef(t); t = np.asarray(t, float); return c * np.exp(-1j * 2 * np.pi * N.reshape((-1,) + (1,) * t.ndim) * t / CYC)     # 上が正の向き
def tip(t): return off(t).sum(0)
mv = lambda t, a, b, d=8: sst(a, a + d, np.asarray(t, float) % DUR) * (1 - sst(b, b + d, np.asarray(t, float) % DUR))      # 楽章の濃さ
side = lambda t: float(1 - mv(t, 108, 166, 12) - mv(t, 264, 322, 12))         # 1＝左に円・右に波　0＝円だけをまん中に大きく

# ---------- 音 ----------
def audio(path):
    PRE = 12.0; TOT = PRE + DUR + .5; n = int(TOT * SR); td = np.arange(0, TOT, .01); u = (td - PRE) % DUR; y = tip(u).imag; w = wts(u); amp = np.array([1.85, 1.6, 1.0, 1.9, 1.6]); tt = np.arange(n, dtype=np.float32) / SR
    gr = np.array([(w[m] * np.abs(TG[m])[:, None]).sum(0) / np.abs(TG[m]).sum() for m in range(5)]); cnt = np.array([(w[m] > .5).sum(0) / max(1, (np.abs(TG[m]) > 0).sum()) for m in range(5)])
    from scipy.ndimage import gaussian_filter1d as gf
    cnt = gf(cnt, 260, axis=1); mac = cnt[0] * 1.0 + cnt[1] * .30 + cnt[2] * .80 + cnt[3] * .85 + cnt[4] * 1.12; g = np.clip(y / 1.75, -1, 1) * .5 + .5; m4 = gf(w[4, 0], 100); g = g * (1 - m4) + (.42 + .55 * cnt[4]) * m4; up = lambda a: np.interp(tt, td, a).astype(np.float32)
    at = lambda a, t: float(np.interp(t, td, a)); rng = np.random.default_rng(8); STR, ORG, LOW, HIT, PLK, OST = (np.zeros((n, 2), np.float32) for _ in range(6))
    env = lambda L, a, r: np.concatenate([np.sin(np.linspace(0, np.pi / 2, int(a * SR))) ** 2, np.ones(L - int(a * SR) - int(r * SR)), np.cos(np.linspace(0, np.pi / 2, int(r * SR))) ** 2])[:, None].astype(np.float32)
    def add(bus, x, t, k):
        i0 = int(t * SR); q = min(len(x), n - i0)
        if q > 0: bus[i0:i0 + q] += (x[:q] * k).astype(np.float32)
    CH = [K.CANON[c] for c in range(8)]; memo = {}
    def sw(m, L, k, c, v):
        if (m, L, k, c, v) not in memo: memo[(m, L, k, c, v)] = M.saw_ens(m, L, np.random.default_rng(m * 7 + v), k, c)
        return memo[(m, L, k, c, v)]
    Ls = int((CHL + .55) * SR); e1 = env(Ls, .30, .55); Lo = int(.34 * SR); eo = env(Lo, .008, .20)
    for q in range(int(TOT / CHL)):
        t = q * CHL; c = q % 8; r, th, f5 = CH[c]; r0 = r
        while r0 > 45: r0 -= 12
        while r0 < 34: r0 += 12
        a = at(mac, t + .5); s = lambda x: float(sst(x, x + .16, a)); v5 = at(cnt[4], t + .5); v3 = at(cnt[2], t + .5); v2 = at(gr[1], t + .5); ld = 1 + .9 * v5
        for m, k in ((r0, .9), (r0 + 12, .8 * s(.10)), (r0 + 12 + (f5 - r) % 12, .55 * s(.22)), (r0 + 24, .5 * s(.36)), (r0 + 24 + (th - r) % 12, .42 * s(.48))): k > .02 and add(STR, sw(m, Ls, 5, 9, q % 3) * e1, t, k * .5)
        for d, oc, k0, vol in ((0, 0, .12, .75), (2, 12, .50, .55), (4, 24, .74, .42)): k = s(k0) * vol * ld; k > .02 and add(STR, sw(int(MEL[(q - d) % 8]) + oc, Ls, 5, 7, q % 3) * e1, t, k)
        to = np.arange(Ls) / SR
        for m, k in ((r0 + 12, .5), (r0 + 24, .34), (r0 + 24 + (f5 - r) % 12, .24), (r0 + 36 + (th - r) % 12, .15), (int(MEL[c]) + 12, .30 + .30 * v2)): x = sum(b * np.sin(2 * np.pi * M.hz(m) * h * to + m * h) for h, b in ((1, 1), (2, .34), (3, .16), (4, .10))); add(ORG, np.stack([x, x], -1) * e1, t, k * .30)
        x = np.sin(2 * np.pi * M.hz(r0) * to) + .35 * np.sin(4 * np.pi * M.hz(r0) * to); add(LOW, np.stack([x, x], -1) * e1, t, .5)
        dv = 4 if v5 < .55 else 8                                              # きざむ弦（四角の波と、最後の旋律）
        ok = max(v3, float(sst(.35, .7, v5)))
        if ok > .03:
            nt = [r0 + 12, r0 + 12 + (f5 - r) % 12, r0 + 24, r0 + 24 + (th - r) % 12, r0 + 24 + (f5 - r) % 12, r0 + 24 + (th - r) % 12, r0 + 24, r0 + 12 + (f5 - r) % 12]
            for j in range(dv): add(OST, sw(nt[(j * (8 // dv)) % 8], Lo, 3, 8, j % 2) * eo, t + j * CHL / dv, ok * (.62 if j % (dv // 4 * 2 if dv > 4 else 2) else .85))
    for q in range(1, int(TOT / CYC) + 1):                                     # 1周の区切りの低い一撃
        t = q * CYC; b = t - .05; k = min(1.1, at(cnt[0], b) + .55 * at(cnt[2], b) + 1.0 * at(cnt[3], b) + .85 * at(cnt[4], b)) if t > PRE else 0; k = k if abs((t - PRE) - 480) > .1 else 1.15
        if k < .1 or t > TOT - 1: continue
        L = min(int(5 * SR), n - int(t * SR)); to = np.arange(L) / SR; f = 38 + 46 * np.exp(-to / .055); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-to / (.5 + 1.1 * k)); nz = sosfilt(butter(2, 900, fs=SR, output="sos"), rng.normal(0, 1, L) * np.exp(-to / .05)); add(HIT, np.stack([x + .35 * nz] * 2, -1), t, 1.15 * k ** 1.3)
        r, th, f5 = CH[0]; br = sum(M.saw_ens(m, L, rng, 5, 14) for m in (26, 38, 45)) * (np.exp(-to / (.35 + 1.0 * k)) * (1 - np.exp(-to / .012)))[:, None]; add(HIT, sosfilt(butter(2, 260 + 1500 * k, fs=SR, output="sos"), br, axis=0), t, .55 * k ** 1.4)
    for t, i in EV + [(b, -1) for b in BEAD]:                                  # 玉が端を通る木の音（1・3）と、旋律の鐘（5）
        c = int((t % CYC + 1e-6) // CHL) % 8
        if i >= 0: to = K.canon_tones(c, 50, 100); x = K.knock(to[min(i, 12)], .7, "hollow" if i < 3 else "wood", i % 3); k = .30
        else: x = K.note(int(MEL[c]) + 12, .9); k = .42 * float(sst(.15, .6, np.interp(t + PRE, td, cnt[4])))
        x = np.asarray(x, np.float32); x = np.stack([x, x], -1) if x.ndim == 1 else x; p = .5 + .3 * (-1) ** i * (i / NV if i >= 0 else 0); add(PLK, x * np.array([math.cos(p * math.pi / 2), math.sin(p * math.pi / 2)]) * 1.4, t + PRE, k)
    print("素材ができた", flush=True); STR += OST * up(np.clip(.15 + .85 * g ** 1.3, 0, 1))[:, None] * .9; del OST; memo.clear()
    fc = 260 * 2 ** (1.0 + 4.3 * g * (.25 + .75 * np.clip(mac, 0, 1))); F_ = [220, 480, 1050, 2300, 5000, 10000]; pos = np.clip(np.interp(np.log(fc), np.log(F_), np.arange(6)), 0, 5); out = np.zeros_like(STR)
    for j, f in enumerate(F_): out += sosfilt(butter(2, f, fs=SR, output="sos").astype(np.float32), STR, axis=0).astype(np.float32) * up(np.clip(1 - np.abs(pos - j), 0, 1))[:, None]
    del STR; hi = sosfilt(butter(1, 700, "high", fs=SR, output="sos").astype(np.float32), out, axis=0).astype(np.float32); out = (out * 1.25 + hi * 2.0) * up((.16 + .84 * g ** 1.5) * (.30 + .70 * mac))[:, None]; del hi
    out += ORG * up((.55 + .45 * g) * (.75 + .25 * mac) * (1 - .55 * cnt[3]))[:, None]; del ORG; out += LOW * up(.24 + .34 * mac * g)[:, None]; del LOW; out += HIT; del HIT
    out /= np.percentile(np.abs(out[::7]), 99.9); PLK /= np.percentile(np.abs(PLK), 99.99); out += PLK * .30; del PLK
    IR = rng.normal(0, 1, (int(4.6 * SR), 2)) * np.exp(-np.arange(int(4.6 * SR)) / SR / 1.05)[:, None]; IR = sosfilt(butter(1, [180, 4200], "band", fs=SR, output="sos"), IR, axis=0); IR = (IR / np.sqrt((IR ** 2).sum(0))).astype(np.float32); s25 = int(.025 * SR)
    for q in range(2): x = oaconvolve(out[:, q], IR[:, q])[:n - s25].astype(np.float32); out[s25:, q] += .44 * x
    y = sosfilt(butter(2, 28, "high", fs=SR, output="sos").astype(np.float32), out, axis=0)[int(PRE * SR):int((PRE + DUR) * SR)].astype(np.float32); del out; y.tofile(path + ".f32")
    src = ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32"]; q = subprocess.run(["ffmpeg", *src, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; I = float(q.split("Integrated loudness:")[1].split("I:")[1].split("LUFS")[0]); y *= 10 ** ((-15.5 - I) / 20)
    print("山（おさえる前）", round(float(np.abs(y).max()), 2)); y = np.where(np.abs(y) > .6, np.sign(y) * (.6 + .24 * np.tanh((np.abs(y) - .6) / .24)), y); y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", *src, path], check=True)
def lane(i, te):
    """木の音が鳴る時刻か（1楽章＝全部の玉、3楽章＝奇数の玉）"""
    u = (te + 1e-6) % DUR
    if i < 8 and (i == 0 or u > IN_[0][i] + .5) and u <= 108.1: return True
    return i % 2 == 0 and IN_[2][i] + .5 < u <= 264.1 and i <= 10
EV = sorted((k * CYC / (i + 1), i) for i in range(NV) for k in range(42 * (i + 1)) if lane(i, k * CYC / (i + 1))); BEAD = [k * CHL for k in range(int(348 / CHL), int(480 / CHL) + 1)]

# ---------- 絵 ----------
R1 = 134.0; REACH = R1 * float((1 / N[:8]).sum()); VX = 82.0; BG = None; XS = np.arange(0, 1500, 2.5)
def frame(fi):
    global BG
    if BG is None: BG = O.mkbg()
    t = (fi / FPS) % DUR; c, w = coef(t); a = np.abs(c); o = c * np.exp(-1j * 2 * np.pi * N * t / CYC); g = float(np.clip(o.sum().imag / 1.75, -1, 1)) * .5 + .5; m_ = min(1, a.sum() / 2.6); frame.al = 1 + .6 * g * m_; im = cv2.convertScaleAbs(BG, alpha=frame.al)
    sd = side(t); z = (1 + .42 * (1 - float(sst(0, 90, t)) + float(sst(488, DUR, t)))) * sd + 1.88 * (1 - sd) + .26 * sd * float(mv(t, 172, 470, 14)); cx = (392 + (z - 1) * 150) * sd + 960 * (1 - sd); ax = (400 + (z - 1) * 210 + 85 * float(mv(t, 170, 470, 14))) * sd + (540 + 180 * float(mv(t, 262, 322, 12))) * (1 - sd); s_ = R1 * z; x0 = cx + REACH * z + 500 * (1 - sd)
    pt = lambda v: np.stack([cx + v.real * s_, ax - v.imag * s_], -1); cum = np.cumsum(o); Q = pt(cum); C = np.vstack([[cx, ax], Q[:-1]]); act = [i for i in range(NV) if a[i] > .006]; L = act[-1]
    tt = np.linspace(t - CYC * .99, t, 1100); ph = np.exp(-1j * 2 * np.pi * N[:, None] * tt / CYC); P = pt((c[:, None] * ph).sum(0)); gl = 3 if sd > .5 else 4     # 先端の道すじ
    for q in range(0, 1100, 44): poly(im, P[q:q + 45], mix((238, 226, 204), .07 + (.62 + .25 * (1 - sd)) * (q / 1100) ** 1.5), gl)
    an = np.linspace(0, 2 * math.pi, 150)
    for i in act: v = min(1, a[i] / .05); r = a[i] * s_; r > 2.5 and poly(im, np.stack([C[i][0] + r * np.cos(an), C[i][1] + r * np.sin(an)], -1), mix(COL[i], .40 * v), 2); poly(im, np.array([C[i], Q[i]]), mix(COL[i], .75 * v), 3)
    if sd > .02:
        xs = XS[XS < W - x0 + 20]; ts = t + xs / (VX * z); part = np.cumsum(c[:, None] * np.exp(-1j * 2 * np.pi * N[:, None] * ts / CYC), 0).imag; wm = float(w[4, 0])
        for i in act[:-1]: poly(im, np.stack([x0 + xs, ax - part[i] * s_], -1), mix(COL[i], .22 * sd * (1 - .45 * wm)), 2)
        if wm > .02 and t > 340:                                              # 5楽章：波の上に旋律の音が乗る
            for te in BEAD:
                x = x0 + (te - t) * VX * z
                if x < x0 - 60 or x > W + 20: continue
                yb = ax - (MEL[int(round(te / CHL)) % 8] - MID) * PX * s_; b = float(sst(348, 396, t)) * wm * sd * max(0, 1 - max(0, x0 - x) / 60) * (1 - float(sst(1740, 1930, x)))
                xa, xb = x + .10 * CHL * VX * z, x + .90 * CHL * VX * z; e = math.exp(-(t - te) / .35) if te <= t else 0
                if b > .02 and xb > x0: poly(im, np.array([[max(x0, xa), yb], [xb, yb]]), mix((255, 214, 128), b * (.55 + .45 * (x <= x0))), 9 + int(6 * e))
        F = np.stack([x0 + xs, ax - part[L] * s_], -1)
        for q in range(0, len(xs) - 1, 60): poly(im, F[q:q + 61], mix((255, 236, 214), sd * (1 - .5 * float(sst(W - 420, W, x0 + xs[q])))), 4)
        d = t % CYC; h = math.exp(-d / .55) * min(1, a.sum() / 2.4); ba = float(max(1 - sst(100, 110, t), sst(496, 503.5, t)))
        poly(im, np.array([[x0, ax - 268 * z], [x0, ax + 268 * z + ((LAN(7) - 400 + 24) * z - 268 * z) * ba]]), mix((255, 240, 220), sd * (.42 + .5 * h)), 2 + int(round(4 * h))); poly(im, np.array([Q[L], [x0, Q[L][1]]]), mix((255, 236, 214), .5 * sd), 2)
        if ba > .02:                                                          # 1楽章だけの譜面
            for i in range(8):
                y = ax + (LAN(i) - 400) * z; vis = float(w[0, i]) if t < 300 else float(i == 0)
                if vis < .02 or y > H + 30: continue
                poly(im, np.array([[x0 - 84, y], [W + 10, y]]), mix((150, 142, 134), .36 * vis * ba), 1); p = CYC / (i + 1)
                for q in range(int(math.floor((t - .9) / p)), int((t + (W - x0) / (VX * z)) / p) + 1):
                    te = q * p; x = x0 + (te - t) * VX * z
                    if x < x0 - 80 or not (lane(i, te) and (te % DUR <= 108.1 or i == 0)): continue
                    b = ba * (.8 if x > x0 else 1) * max(0, 1 - max(0, x0 - x) / 78) * vis ** .5 * (1 - float(sst(1740, 1930, x))); e = math.exp(-(t - te) / .18) if te <= t else 0; b > .02 and cv2.circle(im, (int(x * 16), int(y * 16)), int((8 + 5 * e) * z ** .5 * 16), mix(COL[i], b), -1, cv2.LINE_AA, 4)
    d = t % CYC; h = math.exp(-d / .5) * float(w[3, 0]) if t > 270 else 0
    if h > .03: ring(im, Q[L], 30 + 420 * (1 - math.exp(-d / .7)), mix((255, 236, 214), .7 * h), 3)
    for i in act:
        q = t % (CYC / (i + 1)); e = math.exp(-q / .2) if lane(i, t - q) else 0; v = min(1, a[i] / .04)
        if e > .04: ring(im, Q[i], (13 + 24 * (1 - e)) * z ** .5, mix(COL[i], e * v), 2)
        O.ball(im, i, Q[i][0], Q[i][1], min(19 / (i + 1) ** .30, 7 + 60 * a[i]) * z ** .6 * (1 + .14 * e) * v ** .5)
    return im
LAN = lambda i: 772 + 34 * i
def video(out, a, b):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-g", "600", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_onjikken_long"; os.makedirs(BD, exist_ok=True)
    if cmd == "stills":
        import time
        for n, t in enumerate((6, 114, 130, 157, 164, 200, 258, 268, 288, 300.2, 356, 400, 446, 479.9, 492)): Image.fromarray(frame(int(round(t * FPS)))).save(f"{BD}/s{n:02d}.jpg", quality=92)
        z = time.time(); [frame(27000 + q) for q in range(40)]; print("ms/コマ", (time.time() - z) / 40 * 1000); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%02d.jpg", "-vf", "scale=720:-1,tile=3x5:padding=6", "-frames:v", "1", f"{BD}/m.jpg"])
    if cmd in ("audio", "all"): audio(f"{BD}/a.wav"); print("音 書き出し", flush=True)
    if cmd in ("video", "all"):
        import multiprocessing as mp
        ps = [mp.Process(target=video, args=(f"{BD}/v{q}.mp4", NF * q // 2, NF * (q + 1) // 2)) for q in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]
        open(f"{BD}/l.txt", "w").write("file 'v0.mp4'\nfile 'v1.mp4'\n"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{BD}/l.txt", "-i", f"{BD}/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", "output/onjikken_long.mp4"], check=True); print("動画 書き出し", flush=True)
