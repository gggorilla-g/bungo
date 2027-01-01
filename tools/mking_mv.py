# 山の魔王の宮殿にて（グリーグ）ショートの試作。A 漏斗 / C せまくなる谷。音は共通
#   楽譜：Mutopia Project「In the Hall of the Mountain King」（グリーグ自身のピアノ編曲、組版 Coyau、CC0）を読んで、4小節の旋律12回ぶん（ロ短調2・嬰ヘ調2・ロ短調2 を2巡）に縮めた。オクターブの置き方はこちらの編曲
#   きまり：玉の速さはずっと一定。8分音符1つぶんの道のりが、1つごとに同じ割合（RHO）で短くなる → 音が速くなる。拍ごとに手で速くしてはいない
#   使い方：wav out.wav / A|C out.mp4 [still t]
import sys, math, subprocess; sys.path.insert(0, 'tools'); sys.path.insert(0, '/home/claude/bungo/tools')
import numpy as np, cv2, mking_stills as MS
MB = [(0,0),(1,2),(2,3),(3,5),(4,7),(5,3),(6,7),(8,6),(9,2),(10,6),(12,5),(13,1),(14,5),(16,0),(17,2),(18,3),(19,5),(20,7),(21,3),(22,7),(23,12),(24,10),(25,7),(26,3),(27,7),(28,10)]
h_ = [(0,-5),(1,-3),(2,-1),(3,0),(4,2),(5,-1),(6,2),(8,3),(9,-1),(10,3)]
MF = h_ + [(12,2),(13,-1),(14,2)] + [(o + 16, p) for o, p in h_] + [(28,2)]
PH = [(MB, 59), (MB, 59), (MF, 59), (MF, 71), (MB, 59), (MB, 59), (MB, 71), (MB, 71), (MF, 71), (MF, 83), (MB, 71), (MB, 71)]
NS = 32 * len(PH); E0, E1 = .205, .062; RHO = (E1 / E0) ** (1 / (NS - 1)); T0 = .7; tn = lambda n: T0 + E0 * (1 - RHO ** np.asarray(n, float)) / (1 - RHO)
NOTES = [(k * 32 + o, b + p) for k, (m, b) in enumerate(PH) for o, p in m]; TE = float(tn(NS)); CO = [TE, TE + .30, TE + 1.10, TE + 1.40]; END = TE + 2.9; DUR = END + 1.5
ROCK = len(sys.argv) > 1 and sys.argv[1] in ('R', 'wavR')
if ROCK:   # 三角→四角→…→14角形。同じ大きさの円に入る正N角形の1辺は 2R・sin(π/N)。ころがる速さは一定なので、1拍の長さもこれに比例する
    B0 = .41; EK = [B0 / 2 * math.sin(math.pi / (k + 3)) / math.sin(math.pi / 3) for k in range(len(PH))]; ST = [T0]
    for v in EK: ST.append(ST[-1] + 32 * v)
    def _tn(n): k = min(len(PH) - 1, int(n // 32)); return ST[k] + (n - 32 * k) * EK[k]
    tn = np.vectorize(_tn); E1 = EK[-1]; TE = ST[-1]; CO = [TE, TE + .30, TE + 1.10, TE + 1.40]; END = TE + 2.9; DUR = END + 1.5
    def slot(t):
        if t >= TE: return NS + (t - TE) / E1
        k = max(0, sum(t >= v for v in ST) - 1); return 32 * k + (t - ST[k]) / EK[k]
def _slotA(t): return math.log(max(1e-9, 1 - (t - T0) * (1 - RHO) / E0)) / math.log(RHO) if t < TE else NS + (t - TE) / E1
if not ROCK: slot = _slotA
STEP = len(sys.argv) > 1 and sys.argv[1] in ('G', 'wavG', 'infoG'); LP = 32
if STEP:   # 1/1 持ち主「段階的に重くしたい。一周ごとに」「球のスピードと実際の重力比率が合うように」「最後が恣意的すぎる」
    # 法則は1つだけ：布の形 z=-K/√(r²+a²) の上を回る玉の速さ ω² = K/(r²+a²)^1.5。K（重力）を m 倍にしてテンポ ω も m 倍になる半径は (r²+a²)^1.5 ∝ 1/m
    # 重力は周ごとに1段、曲の最後は和音ごとに1段あがる。m が30倍をこえると式の上で半径が0になり、玉は中央へ落ちる
    # 1/1 持ち主「ちゃらららら〜(ズン)　　ちゃららら くらいのタイミング」→ 最後の音（28）の次の拍（ZP=30）で沈む。1拍あけて次の旋律。1周は LP=32
    LP, ZP = 32, 30; NS = 11 * LP + ZP; NOTES = [(k * LP + o, b + p_) for k, (m, b) in enumerate(PH) for o, p_ in m]
    BPMS = [int(round(146 * (484 / 146) ** (k / 11))) for k in range(12)]; EK = [30 / b for b in BPMS]; QS = (484 / 146) ** (1 / 11); MX = 484 / 146 * QS;   # 1/1 持ち主「最後の和音がチープすぎるから無しで」→ 12回目の旋律のあとも、ほかの周と同じズンが1回だけ
    A2 = 1.2 ** 2   # 1/1 持ち主「布が引っ張られてる感じでなく重力の感じに」→ 広いお椀をやめ、遠くは平らで中央だけ急に落ちる井戸に。半径は同じ法則から決まる # RT＝緑の玉が中央の玉に隠れずに見える、いちばん近い半径。 布の広さ A2 は、同じ大きさの段を積んだ最後（12回のズン）でちょうど RT になる値。最後だけの特別な動きはない
    _sm = lambda u: (lambda w: w * w * (3 - 2 * w))(max(0., min(1., u)))
    # 1/1 持ち主「段階的に凹んでる感。ズンって感じ」→ 周の終わりの FL 秒で加速しながら沈み、次の周の1音目でぴたっと止まる。波や跳ね返りは足さない
    FL = .14; B13 = BPMS + [484 * (484 / 146) ** (1 / 11)]; fall = lambda u: max(0., min(1., u)) ** 2
    def MN(n): n = max(0., min(NS - 1e-9, n)); k = int(n // LP); d = FL / EK[k]; z = ZP; return (B13[k] + (B13[k + 1] - B13[k]) * fall((n - LP * k - z + d) / d)) / BPMS[0]
    RM = lambda m: math.sqrt(max(0., (25 + A2) * m ** (-2 / 3) - A2))
    _gn = np.linspace(0, NS, NS * 50 + 1); _ge = np.array([EK[0] / MN(min(NS - 1e-6, v + .01)) for v in _gn[:-1]]) * .02; _gt = T0 + np.concatenate([[0], np.cumsum(_ge)])
    tn = np.vectorize(lambda n: float(np.interp(n, _gn, _gt))); ST = [float(tn(min(NS, LP * k))) for k in range(13)]; ZT = [float(tn(LP * k + ZP)) for k in range(12)]; E1 = EK[-1]; TE = ST[-1]; CO = []; END = TE; SW = 3.3; MZ = (26.44 / 1.44) ** 1.5; DUR = TE + SW + .7   # 1/1 持ち主「最後は何も言われずに、回りながら真ん中の球と共に奈落に吸い込まれて」→ 重力が増え続け、同じ式で半径が0になるまで寄る
    def slot(t): return NS + (t - TE) / E1 if t >= TE else (t - T0) / EK[0] if t < T0 else float(np.interp(t, _gt, _gn))
    M12 = BPMS[-1] / BPMS[0]
    def MT(t):   # その時刻の重力の倍率（＝テンポの倍率）
        if t < TE: return MN(slot(t))
        return M12 * QS * (MZ / (M12 * QS)) ** (max(0., min(1., (t - TE) / SW)) ** 1.7)
    RC = lambda k: RM(146 * (484 / 146) ** (k / 11) / 146)
HEAVY = False
def wav(out):
    import kalimba as K, soundfile as sf; SR = K.SR; st = np.zeros((int(SR * (DUR + 1)), 2), np.float32)
    def put(t, m, v, g, mat, pan, i): x = K.knock(m, v, mat, i % 7); a = int(t * SR); k = min(len(x), len(st) - a); st[a:a + k] += x[:k, None] * g * np.array([1 - pan, pan]) * 1.4
    for i, (n, m) in enumerate(NOTES): c = n / NS; ac = 1.18 if n % 8 in (0, 4) else 1; put(float(tn(n)), m, .5 + .4 * c, (.40 + .34 * c) * ac, "iron", .5 + .16 * math.sin(2 * math.pi * n / 32), i)
    for k, (m, b) in enumerate(PH):   # 左手：前半は4分音符の根音と5度、後半は8分音符でおりる形（楽譜どおりの音）
        for o in range(0, 32, 2 if k < 6 else 1):
            bar = o // 8; q = o % 8
            if m is MB: L = [35, 42, 35, 42] if bar < 3 else [38, 45, 38, 45]; D = [47, 45, 43, 42] if bar < 3 else [50, 49, 47, 45]
            else: L = [42, 49, 42, 49] if bar % 2 == 0 else [38, 46, 42, 49]; D = [42, 52, 50, 49] if bar % 2 == 0 or q > 3 else [38, 49, 50, 52]
            if STEP and o >= ZP: continue
            n = k * LP + o; t = float(tn(n))
            if HEAVY and o % 2 == 0: put(t, (L[q // 2] if k < 6 else D[q % 4]) + (0 if k < 6 else -12 if D[q % 4] > 46 else 0), .8, .06 + .42 * (n / NS) ** 1.3, 'ironlong', .5, o)
            if k < 6: put(t, L[q // 2] + 12, .6, .34 + .02 * k, "ironlong", .5, o)
            else: put(t, D[q % 4] + (0 if q % 4 else 0), .7, .46 if q % 4 == 0 else .22, "ironlong" if q % 4 == 0 else "iron", .5, o)
    if STEP:
        for k in range(12): b_ = 0 if PH[min(11, k + 1)][0] is MB else 7; put(ZT[k], 23 + b_, 1, .72 + .03 * k, 'ironlong', .5, k); put(ZT[k], 35 + b_, .9, .40 + .02 * k, 'ironlong', .5, k)   # 沈みきった瞬間の低音（次の旋律の根音とその1オクターブ下）
    for j, t in enumerate(CO):   # 終わりの和音2回（低音 → 和音）
        for m in ([35, 47] if j % 2 == 0 else [62, 65, 68, 71, 83]): put(t, m, .95, .62 if j % 2 == 0 else .34, "ironlong", .5, j)
    for m in (() if STEP else (35, 47, 59, 62, 66, 71, 83)): put(END, m, 1, .42, "ironlong", .5, m)
    if STEP:   # 1/1 持ち主「後半の盛り上がりように裏でドラムとか低音」→ 6周目から。バスドラムは光の強い拍と同じ。ベースは楽譜の左手の根音
        pk = np.abs(st).max(); dr = np.zeros(len(st), np.float32); duck = np.ones(len(st), np.float32); sb = np.zeros(len(st), np.float32); tk = np.arange(int(.42 * SR)) / SR
        kk = np.sin(2 * np.pi * (46 * tk + 105 * .032 * (1 - np.exp(-tk / .032)))) * np.exp(-tk / .13) * np.minimum(1, tk / .002) * np.minimum(1, (.42 - tk) / .05); kk = np.tanh(1.6 * kk) / np.tanh(1.6)
        for k in range(5, 12):
            lv = (k - 4) / 7; P_ = 2 if BPMS[k] < 360 else 4
            for q in range(0, 14):
                v = 1. if q % P_ == 0 else .42 if k >= 8 and q % P_ == P_ // 2 else 0
                if v: a = int(float(tn(LP * k + 2 * q)) * SR); dr[a:a + len(kk)] += kk * v * (.11 + .17 * lv) * pk; c_ = np.arange(int(.16 * SR)) / SR / .16; duck[a:a + len(c_)] = np.minimum(duck[a:a + len(c_)], 1 - .75 * v * (1 - c_))
            if k >= 6:
                for bar in range(4):
                    m = (35 if bar < 3 else 38) if PH[k][0] is MB else (30 if bar % 2 == 0 else 38); a, e = int(float(tn(LP * k + 8 * bar)) * SR), int(float(tn(LP * k + min(28, 8 * bar + 8))) * SR); u = np.arange(e - a) / SR; f = 440 * 2 ** ((m - 69) / 12); w = np.sin(2 * np.pi * f * u) + .28 * np.sin(4 * np.pi * f * u) + .10 * np.sin(6 * np.pi * f * u); sb[a:e] += w * np.minimum(1, u / .015) * np.minimum(1, (u[-1] - u) / .03) * (.022 + .038 * (k - 5) / 6) * pk
        st += (dr + sb * duck)[:, None]
    x = K.room(st, .10, 1.0)[:int(SR * DUR)]; tt = np.arange(len(x)) / SR; x *= np.minimum(1, (DUR - tt) / .5)[:, None]; sf.write(out, x * (.89 / np.abs(x).max()), SR, subtype="PCM_24")
W, H = 1080, 1920; MS.S = 1; MS.W, MS.H = W, H
PC = lambda m: MS.col(float(np.clip((m - 54) / 41 * 19, 0, 19)))
def finish(im, g, k=.55):
    q = cv2.resize(g, (W // 4, H // 4), interpolation=cv2.INTER_AREA); im = im + cv2.resize(cv2.GaussianBlur(q, (0, 0), 4) * .9 + cv2.GaussianBlur(q, (0, 0), 16) * .8, (W, H)) * k
    return np.clip(255 * (1 - np.exp(-np.clip(im, 0, None) / 255 * 1.35)) / (1 - math.exp(-1.35)), 0, 255)
def ball(im, g, x, y, r):
    if not (r + 3 < x < W - r - 3 and r + 3 < y < H - r - 3): return
    MS.ball(im, g, (x, y), r)
lit_t = lambda t, te, tau=.22: math.exp(-(t - te) / tau) if t >= te else 0
def pal(m):   # 金属の板。低い音は暗い青緑、高い音は明るい銀
    x = float(np.clip((m - 54) / 41, 0, 1)); a, b, c = np.array([38, 84, 104.]), np.array([96, 168, 176.]), np.array([240, 240, 222.]); return a + (b - a) * x * 2 if x < .5 else b + (c - b) * (x * 2 - 1)
# 1/1 持ち主「重力っぽいへこみ」→ 重い玉が布に沈んだ形。1周の時間 ∝ (r²+a²)^(3/4)
class FA:
    MASS = 1.; RO = 5.   # 持ち主「aは転がる感じにしたらかなり綺麗な気もする」→ 玉は面から離れない。板は面に埋めてある。玉の回転は、進んだ道のり÷半径（すべらない）
    BR = .30; REND = 1.28; RP = 1.4
    def __init__(s):
        T = math.radians(60); R0 = 5.0; K_, a2 = 8.6, 1.7 ** 2; s.a2 = a2; s.r = s.rad; z = lambda r: -K_ * (1 / np.sqrt(np.asarray(r, float) ** 2 + a2) - 1 / math.sqrt(R0 * R0 + a2)); s.z = z; s.C = lambda P: MS.cam(P, T, 15, 1440, 1060); s.ang = lambda n: 2 * math.pi * n / LP - math.pi / 2
        s.eye = np.array([0, -math.cos(T), math.sin(T)]); s.up = np.array([0, math.sin(T), math.cos(T)]); s.rt = np.array([1., 0, 0])
        im = np.zeros((H, W, 3), np.float32) + np.array([11, 14, 19], np.float32); th = np.linspace(0, 2 * math.pi, 241); rr = 13 * (.05 / 13) ** np.linspace(0, 1, 130); Q = []; Lt = np.array([-.45, .35, .82]); Lt /= np.linalg.norm(Lt)
        def nrm(r, a): d = K_ * r / (r * r + a2) ** 1.5; n = np.array([-d * math.cos(a), -d * math.sin(a), 1.]); return n / np.linalg.norm(n)
        s.nrm = nrm; hv = Lt + s.eye; hv /= np.linalg.norm(hv); sh = lambda r, a: (.22 + .62 * max(0, nrm(r, a) @ Lt), max(0, nrm(r, a) @ hv) ** 26)
        for k in range(129):
            for j in range(240):
                a, b = th[j], th[j + 1]; q = np.array([[r * math.cos(x), r * math.sin(x), z(r)] for r, x in ((rr[k], a), (rr[k], b), (rr[k + 1], b), (rr[k + 1], a))]); pt, dd = s.C(q); d_, sp = sh((rr[k] + rr[k + 1]) / 2, (a + b) / 2); ed = max(0, 1 - (rr[k] / 11.5) ** 2) ** 1.5; dk = ed * min(1, .35 + rr[k] / 3); Q.append((dd.mean(), pt, (np.array([30, 38, 52.]) * d_ + 26 * sp) * dk + np.array([11, 14, 19]) * (1 - ed) + 4 * ed, None, -1, dd.mean()))
        for i, (n, m) in enumerate(NOTES):
            ro, ri = s.r(n), s.r(n + 32); w = ro - ri; ro, ri = ro - w * .07, ri + w * .07; a = s.ang(n); d = 2 * math.pi / 32 * .86; A = np.linspace(a - d / 2, a + d / 2, 5); q = np.array([[ro * math.cos(x), ro * math.sin(x), z(ro)] for x in A] + [[ri * math.cos(x), ri * math.sin(x), z(ri)] for x in A[::-1]]); pt, dd = s.C(q); d_, sp = sh((ro + ri) / 2, a); c = pal(m); 
            if nrm((ro + ri) / 2, a) @ s.eye > .03: Q.append((-1e3 - i, pt, c * (.10 + .16 * d_) + 60 * sp, c * (.45 + .75 * d_) + 150 * sp, i, dd.mean()))
        dk, lit = im.copy(), im.copy(); s.id = np.full((H, W), -1, np.int32); s.dep = np.full((H, W), 99, np.float32)
        for _, pt, c, cl, i, dm in sorted(Q, key=lambda e: -e[0]):
            MS.poly(dk, pt, c); MS.poly(lit, pt, c if cl is None else cl); ip = [np.round(pt).astype(np.int32)]; cv2.fillPoly(s.id, ip, i); cv2.fillPoly(s.dep, ip, float(dm))
        MSK = np.zeros((H, W), np.float32)   # 布の格子
        for ax in (0, 1):
            for v in np.arange(-11, 11.01, .8):
                u = np.linspace(-12, 12, 400); X, Y_ = (np.full(400, v), u) if ax else (u, np.full(400, v)); R_ = np.hypot(X, Y_); pp, dq = s.C(np.stack([X, Y_, z(R_)], 1)); vis = [nrm(max(a_, .05), math.atan2(y_, x_)) @ s.eye > .02 for a_, x_, y_ in zip(R_, X, Y_)]
                for q in range(399):
                    if vis[q] and vis[q + 1] and abs(pp[q]).max() < 6000: cv2.line(MSK, tuple(int(e * 16) for e in pp[q]), tuple(int(e * 16) for e in pp[q + 1]), float(max(0, 1 - (R_[q] / 11.5) ** 2)), 1, cv2.LINE_AA, 4)
        for I_ in (dk, lit): I_ += MSK[..., None] * np.array([52, 74, 96.], np.float32) * (np.where(s.id >= 0, .25, 1)[..., None])
        s.MR = .85; mc = np.array([0, 0, float(z(0)) + s.MR]); (mp,), (md,) = s.C(mc[None]); mr = 1440 / md * s.MR; yy, xx = np.mgrid[0:H, 0:W]; u = (xx - mp[0]) / mr; w_ = -(yy - mp[1]) / mr; nz = np.sqrt(np.clip(1 - u * u - w_ * w_, 0, 1)); Nw = u[..., None] * s.rt + w_[..., None] * s.up + nz[..., None] * s.eye; df = np.clip(Nw @ Lt, 0, 1); sp_ = np.clip(Nw @ (hv), 0, 1) ** 40; al = np.clip((1 - np.hypot(u, w_)) * mr + .5, 0, 1)[..., None]; cc = np.array([92, 100, 112.]) * (.10 + .75 * df[..., None]) + 190 * sp_[..., None]
        for I_ in (dk, lit): I_[:] = I_ * (1 - al) + cc * al
        s.id[al[..., 0] > .5] = -1; m_ = al[..., 0] > .5; s.dep[m_] = (md - s.MR * nz)[m_]; s.mc = mc; s.mp = mp; s.mr = mr
        s.lit, s.dk = lit, dk; s.nt = np.array([float(tn(n)) for n, _ in NOTES]); s.track()
    def rad(s, n): return math.sqrt((s.RO ** 2 + s.a2) * (RHO ** (2 * n) * s.MASS ** (n / NS)) ** (2 / 3) - s.a2)
    def track(s):   # 1/480秒ごとに位置と向きを先に計算。終わりは同じ速さのまま穴へ回りこんで落ちる
        dt = 1 / 480; N = int(DUR / dt) + 2; P = np.zeros((N, 3)); R = np.zeros((N, 3, 3)); M = np.eye(3); re = s.r(NS + 16); a = s.ang(NS); r = re; vz = 0; zz = None; last = None
        for i in range(N):
            t = i * dt
            if t < T0: n = (t - T0) / E0; r_, a_ = s.r(n + 16), s.ang(n)
            elif t < TE: n = slot(t); r_, a_ = s.r(n + 16), s.ang(n)
            elif s.RP > 2: a += 2 * math.pi / LP / EK[0] * MT(t) * dt; r = RM(MT(t)); r_, a_ = r, a
            else: u = min(1, (t - TE) / (END - .35 - TE)); u = min(1, (t - TE) / (END - TE)); r = re + (s.REND - re) * u ** s.RP; a += (2 * math.pi / 32 / E1 * ((re * re + s.a2) / (r * r + s.a2)) ** .75 * dt if u < 1 else 0); r_, a_ = r, a
            nn = s.nrm(max(r_, .5), a_); c = np.array([r_ * math.cos(a_), r_ * math.sin(a_), s.z(r_)]) + nn * s.BR
            if last is not None:
                d = c - last; L = np.linalg.norm(d)
                if L > 1e-7: ax = np.cross(nn, d / L); ax /= np.linalg.norm(ax) + 1e-9; q = L / s.BR; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); M = (np.eye(3) + math.sin(q) * K + (1 - math.cos(q)) * K @ K) @ M
            P[i] = c; R[i] = M; last = c
        s.P, s.R, s.dt = P, R, dt
    def frame(s, t):
        e = np.zeros(len(NOTES) + 1, np.float32); fl = np.zeros(len(NOTES) + 1, np.float32); on = t >= s.nt; e[:-1][on] = 1; fl[:-1][on] = np.exp(-(t - s.nt[on]) / .24); M = e[s.id][..., None]; F = fl[s.id][..., None]
        im = s.dk * (1 - M) + s.lit * M * .80; warm = np.array([1.15, .95, .66], np.float32); im += s.lit * warm * F * .95; g = s.lit * warm * (F * 1.0)
        i = min(len(s.P) - 1, int(t / s.dt)); c = s.P[i]; r_ = math.hypot(c[0], c[1]); a_ = math.atan2(c[1], c[0]); (p,), (dd,) = s.C(c[None]); rad = 1440 / dd * s.BR
        if rad + 4 < p[0] < W - rad - 4:
            nn = s.nrm(max(r_, .5), a_); f = c - nn * s.BR; (q,), _ = s.C((f + np.array([.07, -.05, 0]))[None]); m = np.zeros((H // 2, W // 2), np.float32); cv2.ellipse(m, (int(q[0] / 2), int(q[1] / 2)), (int(rad * .56), int(rad * .42)), 0, 0, 360, 1, -1); im *= (1 - .72 * cv2.resize(cv2.GaussianBlur(m, (0, 0), 3.5), (W, H)))[..., None] if r_ > .8 else 1
            y0, x0 = int(p[1] - rad - 2), int(p[0] - rad - 2); k = int(2 * rad + 5); yy, xx = np.mgrid[y0:y0 + k, x0:x0 + k]; u = (xx + .5 - p[0]) / rad; w = -(yy + .5 - p[1]) / rad; d = np.hypot(u, w); al = np.clip((1 - d) * rad + .5, 0, 1); nz = np.sqrt(np.clip(1 - u * u - w * w, 0, 1)); Nw = u[..., None] * s.rt + w[..., None] * s.up + nz[..., None] * s.eye
            B = Nw @ s.R[i]; band = np.clip((.20 - np.abs(B[..., 0])) * rad / 2.2 + .5, 0, 1) + np.clip((np.abs(B[..., 0]) - .90) * rad / 2.2 + .5, 0, 1); Lt = np.array([-.45, .35, .82]); Lt = Lt / np.linalg.norm(Lt); hv = Lt + s.eye; hv /= np.linalg.norm(hv); df = np.clip(Nw @ Lt, 0, 1); sp = np.clip(Nw @ hv, 0, 1) ** 70
            col = (np.array([238, 214, 170.]) * (1 - band[..., None]) + np.array([120, 58, 34.]) * band[..., None]) * (.20 + .95 * df[..., None]) + 255 * .8 * sp[..., None]; al = al * (s.dep[y0:y0 + k, x0:x0 + k] > dd - s.BR * .6); al = al[..., None]; z = im[y0:y0 + k, x0:x0 + k]; z[:] = z * (1 - al) + col * al; g[y0:y0 + k, x0:x0 + k] *= 1 - al
        if t >= END:   # 重い玉に当たって終わる
            f = math.exp(-(t - END) / .5); m = np.zeros((H, W), np.float32); cv2.circle(m, (int(s.mp[0]), int(s.mp[1])), int(s.mr), 1, -1, cv2.LINE_AA); im += m[..., None] * np.array([255, 214, 150]) * f * .55; g += m[..., None] * np.array([255, 200, 130]) * f * .8
        return im.astype(np.float32), g.astype(np.float32)
def silv(m):   # 1/1 持ち主「球の雰囲気を（深い緑と銀の）感じにしたい。色」→ 玉は深い緑に銀の帯、板は暗い緑から銀へ
    x = float(np.clip((m - 54) / 41, 0, 1)); a, b, c = np.array([44, 74, 66.]), np.array([124, 146, 142.]), np.array([232, 238, 236.]); return a + (b - a) * x * 2 if x < .5 else b + (c - b) * (x * 2 - 1)
class FG(FA):   # 持ち主「地球側も凹んでるイメージ」→ 重い玉だけでなく、回る玉も布をへこませる。布・格子・板を毎コマ、2つのへこみを足した形で描く
    # 1/1 持ち主「中央が重くなる→へこむ→引きこまれる→速くなる」「輪の数は減らさない（未来への未知の期待）」「もっと凹まないと。回る方の球もそれなりに凹んでる必要」
    #   内側へ寄る量を決めて、今のテンポになるために必要な中央の重さを「1周の時間² ∝ (r²+a²)^1.5 ÷ 重さ」から逆算する → 約3.8倍
    REND = .12; RP = 2.3; BR = .21; DD, DB = .40, .29; RO, K0 = 5.0, 5.6; MASS = 1.
    def rad(s, n): return RM(MN(n - 16))
    def mass(s, t): return MT(t)
    def __init__(s):
        super().__init__(); T = math.radians(63); cT, sT = math.cos(T), math.sin(T)
        def C(P): P = np.asarray(P, float); z = 15.5 - P[..., 1] * cT - P[..., 2] * sT; return np.stack([W / 2 + 1400 * P[..., 0] / z, 980 + 1400 * (P[..., 1] * sT - P[..., 2] * cT) / z], -1), z
        s.C = C; s.eye = np.array([0, cT, sT]); s.up = np.array([0, -sT, cT]); g = s.gx = np.arange(-11.2, 11.21, .25); gy = np.arange(-11.2, 11.21, .25); X, Y = np.meshgrid(g, gy); s.X0, s.Y0 = X, Y; s.X, s.Y = X, Y; s.a1 = math.sqrt(s.a2); s.Kt = s.K0; s.z = lambda r: -s.Kt * (1 / np.sqrt(np.asarray(r, float) ** 2 + s.a2) - 1 / math.sqrt(125 + s.a2)); s.L = np.array([-.45, -.35, .82]); s.L /= np.linalg.norm(s.L); s.hv = s.L + s.eye; s.hv /= np.linalg.norm(s.hv)
        u = np.linspace(-11.2, 11.2, 521); s.ln = [(np.full(521, v), u) for v in np.arange(-11.2, 11.21, .4)] + [(u, np.full(521, v)) for v in np.arange(-11.2, 11.21, .4)]; Q = []
        for n, m in NOTES: k_ = n // LP; q_ = s.mat2(k_); w = q_ - s.mat2(k_ + 1); ro, ri = math.sqrt(q_ + w * .44), math.sqrt(q_ - w * .44); a = s.ang(n); d = 2 * math.pi / LP * .87; A = np.linspace(a - d / 2, a + d / 2, 21); Q.append(np.concatenate([np.stack([ro * np.cos(A), ro * np.sin(A)], 1), np.stack([ri * np.cos(A[::-1]), ri * np.sin(A[::-1])], 1)]))
        s.pq = np.array(Q); s.pc = np.array([silv(m) for _, m in NOTES]); s.wt = 9.; s.wa = 0.; s.fade = lambda R: np.clip(1 - (R / 11.4) ** 2, 0, 1) ** 1.4
    # 1/1 持ち主「オチはブラックホールっぽい奈落に」→ 最後の周のあと、重さが際限なく増す。底が抜けて、玉も板も落ちる。光の輪などの飾りは足さない
    def dark(s, z): return np.clip(1 + .047 * np.asarray(z, float), 0, 1)   # 深いほど暗い。始めから終わりまで同じ式
    dk2 = dark
    def pit(s, X, Y, b): return 1 - .90 * np.exp(-((X - b[0]) ** 2 + (Y - b[1]) ** 2) / .32 ** 2)   # くぼみの中の陰。中心は進行ラインの上
    # 1/1 持ち主「重力的にいうと引き伸ばされるのでは」→ 布の上の点はみな中央へ吸い寄せられる：r² → r² − c。中央に近いほど大きく動くので、中央へ向かう向きに伸び、横には縮む。格子も板も同じ式
    BT = .22
    # 1/1 持ち主「EDM的な光の演出。ロイコクロリディウム的な光のウェーブを徐々に。緑系のグラデーションで」→ 帯が布の上を外から中央へ流れる。1小節に1本（曲と一緒に速くなる）、明るさは重力と一緒に1段ずつ増える
    # → 持ち主「光が広範囲すぎて視線が散らばる。音がなるマットを順に発光させて」→ 布は光らせない。踏んだ板だけが順に光り、縞（1小節に1本）が玉を追って流れる。前の周の同じ場所の板（dk周前）も一緒に響く。尾の長さと響く枚数は重力と一緒に増える
    # 持ち主「ろいこ光を音マット上で、外から内側（穴側）にグオングオン」「エスカレーションしていくときに」→ 6周目から。バスドラムの強い拍ごとに、踏み終えた板の上を帯が外の輪から穴へ流れる。重力と一緒に強くなる。最後の奈落では光らせない
    def suck(s, n):
        if s.ka <= 0: return 0.
        x = np.floor(n / LP) / 12 * .95; f = np.mod(s.kp - x, 1.); v = np.clip(np.clip(f / .07, 0, 1) * (1 - f) ** 1.5, 0, 1)[..., None]
        return np.where(v < .5, np.array([10, 150, 88.]) * v * 2, np.array([10, 150, 88.]) + (np.array([134, 248, 176.]) - np.array([10, 150, 88.])) * (v * 2 - 1)) * s.ka
    def wv(s, n):   # n＝板の順番（8分音符いくつめか）
        a0 = s.sl - n; ag = np.mod(a0, LP); dk = np.floor(a0 / LP); f = np.mod(s.wn - n / 8, 1.); v = np.clip(1 - ag / s.tl, 0, 1) ** .8 * (a0 >= 0) * np.exp(-dk / (.02 + 6.5 * s.gr ** 1.4)) * np.clip(f / .10, .35, 1) * (1 - f) ** 1.1; v = np.clip(v, 0, 1)[..., None]; a, b_, c = np.array([0, 0, 0.]), np.array([10, 150, 88.]), np.array([134, 248, 176.])
        return np.where(v < .5, a + (b_ - a) * v * 2, b_ + (c - b_) * (v * 2 - 1))
    def mat2(s, k): q = RC(k) ** 2; return q + s.BT * (25 - q)   # k周目の輪の、引かれる前の位置（2乗）。その周に玉の通り道へちょうど来る
    def warp(s, X, Y): R2 = X * X + Y * Y; f = np.sqrt(np.maximum(R2 - s.cw, .0025) / np.maximum(R2, .0025)); return X * f, Y * f
    def wave(s, X, Y):   # 重くなった瞬間に、布を伝わって外へ広がる波
        if s.wa < .004: return 0.
        R = np.hypot(X, Y); return s.wa * np.exp(-((R - 1.0 - 7.5 * s.wt) / .8) ** 2)
    # 1/1 持ち主「布を柔らかくして、回ってる方の球をのめり込ませたい」→ 膜に玉を押しこんだ形。玉の下 TH 度までは布が玉に沿い、その外は膜の釣り合いの形（高さ ∝ log 距離）
    TH, RMB = math.radians(78), .55
    def dent(s, X, Y, b):
        B = s.BR; dc = B * math.sin(s.TH); A = dc * math.tan(s.TH) * (1 + (dc / s.RMB) ** 2); d2 = (X - b[0]) ** 2 + (Y - b[1]) ** 2; d = np.sqrt(d2); out = lambda q: -.5 * A * np.log(1 + s.RMB ** 2 / q); hc = B * (1 - math.cos(s.TH)); D = -out(dc * dc) + hc
        h = np.where(d < dc, -D + B - np.sqrt(np.maximum(B * B - np.minimum(d2, dc * dc), 0)), out(np.maximum(d2, dc * dc))); w = 1 / (1 + (d / .30) ** 4); return h + w * (s.z(math.hypot(b[0], b[1])) - s.z(np.hypot(X, Y)))   # 玉の下では、中央へ向かう坂も平らにならす
    def norm(s, X, Y, b):
        h = .02; f = lambda x, y: s.z(np.hypot(x, y)) + s.dent(x, y, b); dx = (f(X + h, Y) - f(X - h, Y)) / 2 / h; dy = (f(X, Y + h) - f(X, Y - h)) / 2 / h; n = np.stack([-dx, -dy, np.ones_like(dx)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
    def frame(s, t):
        n_ = slot(max(t, T0)); k_ = min(12, int(n_ // 32)); tau = 9; sc = 1 - .06 * k_ / 1.2
        m_ = s.mass(t); s.cw = s.BT * (25 - RM(m_) ** 2); q_ = max(0., slot(t)) / 2; f_ = q_ % 1; s.wn = (math.floor(q_) + 1 - (1 - f_) ** 3.2) / 4   # バスドラム：拍ごとに帯がドンと押し出され、次の拍まで止まりかける
        bp = 146 * m_; P_ = 1 if bp < 180 else 2 if bp < 360 else 4; kick = math.exp(-(q_ % P_) * 60 / bp / .15)   # 強く光る拍は1秒に3回まで（光過敏への配慮）
        x_ = min([t - v for v in ZT if t >= v] or [9.]); y_ = (q_ % P_) * 60 / bp; gr = min(1., (m_ - 1) / (M12 * QS - 1))
        el = .15 * math.exp(-x_ / .17) * math.sin(2 * math.pi * x_ / .36) + .075 * gr * math.exp(-y_ / .11) * math.sin(2 * math.pi * y_ / .26) * (t < TE)   # 1/1 持ち主「もっと伸縮性がある感じ」→ 布はゴム。沈みすぎて弾んで戻る。ズンにも拍にも同じばね
        s.Kt *= 1 + el; s.dc = 5.5 * el * (.4 + .6 * gr); s.cw += s.dc; s.sl = slot(t); s.gr = gr; s.tl = 5 + 15 * gr; s.am = (.80 + .35 * kick * (t < TE)) * (.70 + .40 * gr) * max(0., 1 - max(0., t - TE) / 1.3); s.kp = q_ / P_; s.ka = .85 * max(0., (gr - .22) / .78) ** .9 * (1 if t < TE else max(0., 1 - (t - TE) / .6)); s.Kt = s.K0 * m_;   # へこみは重さより急に深くして、増していく感じを強める（1/1 持ち主「中心が重力がました感」「球の重力はもっと局所的」）
        s.u = max(0., min(1., math.log(m_ / M12) / math.log(MX / M12))); s.u2 = min(1., s.u / .25); s.Kw = s.K0 * min(m_, M12) ** 1.5
        s.a2 = A2; s.MR = .88;   # 持ち主「球を大きくするとかじゃなくて」→ 大きさは同じ。重さは布の沈み方だけで見せる
        s.wt = tau; s.wa = 0.;   # 1/1 持ち主「波動みたいな恣意的なエフェクトいらない」→ 波・揺れ・光の尾はなし。重さに応じて深く沈むだけ
        d_ = np.linspace(0, s.MR, 40); s.mc = np.array([0, 0, float((s.z(d_) + np.sqrt(np.maximum(0, s.MR ** 2 - d_ ** 2))).max())]); s.X, s.Y = s.X0, s.Y0; s.zc = s.z(np.hypot(s.X, s.Y))   # 1周ごとに、ずしんと沈む
        i = min(len(s.P) - 1, int(t / s.dt)); c0 = s.P[i]; a_ = math.atan2(c0[1], c0[0]); rr = math.hypot(c0[0], c0[1]); b = c0[:2] * math.sqrt(max(.2, 1 - s.dc / rr ** 2)); bg_ = np.array([11, 14, 19.]); h2 = np.zeros((H // 2, W // 2, 3), np.float32) + bg_.astype(np.float32); dep = np.full((H // 2, W // 2), 99, np.float32); v_ = np.linspace(-.9, .9, 61); dp2 = np.full((H // 2, W // 2), 99, np.float32); fx, fy = np.meshgrid(b[0] + v_, b[1] + v_)
        for MX_, MY in ((s.X, s.Y), (fx, fy)):   # 布ぜんたい → 回る玉のまわりだけ細かい目で描き直す
            pt, dq = s.C(np.stack([MX_, MY, s.z(np.hypot(MX_, MY)) + s.dent(MX_, MY, b)], -1)); xm, ym = (MX_[:-1, :-1] + MX_[1:, 1:]) / 2, (MY[:-1, :-1] + MY[1:, 1:]) / 2; N = s.norm(xm, ym, b); df = .16 + .84 * np.clip(N @ s.L, 0, 1) ** 1.6; sp = np.clip(N @ s.hv, 0, 1) ** 22; Rm = np.hypot(xm, ym); fd = s.fade(Rm)[..., None]
            col = (np.array([40, 52, 72.]) * df[..., None] + np.array([70, 80, 92.]) * .55 * sp[..., None]) * fd * np.minimum(1, .35 + Rm / 3)[..., None] + bg_ * (1 - fd); zm = s.z(Rm); col = col * (s.dark(zm) * s.pit(xm, ym, b))[..., None]; P4 = np.stack([pt[:-1, :-1], pt[:-1, 1:], pt[1:, 1:], pt[1:, :-1]], 2) / 2; dm = (dq[:-1, :-1] + dq[1:, 1:]) / 2
            for k in np.argsort(-dm, axis=None):
                j, l = divmod(int(k), dm.shape[1]); q = np.round(P4[j, l] * 16).astype(np.int32)
                if MX_ is fx and t > TE and dep[int(np.clip(P4[j, l, 0, 1], 0, H // 2 - 1)), int(np.clip(P4[j, l, 0, 0], 0, W // 2 - 1))] < dm[j, l] - 2.: continue   # 手前のふちに隠れたくぼみは描かない
                cv2.fillConvexPoly(h2, q, col[j, l].tolist(), cv2.LINE_8, 4); cv2.fillConvexPoly(dep if MX_ is not fx else dp2, q, float(dm[j, l]), cv2.LINE_8, 4)
        im = cv2.resize(cv2.GaussianBlur(h2, (0, 0), 2.4), (W, H), interpolation=cv2.INTER_LINEAR); m = np.zeros((H, W), np.float32)
        for x, y in s.ln:
            x, y = s.warp(x, y); z = s.z(np.hypot(x, y)) + s.dent(x, y, b); pp, pq_ = s.C(np.stack([x, y, z], 1)); vis = (s.norm(x, y, b) @ s.eye > .03) & (pq_ < dp2[np.clip(pp[:, 1] / 2, 0, H // 2 - 1).astype(int), np.clip(pp[:, 0] / 2, 0, W // 2 - 1).astype(int)] + .30); f = s.fade(np.hypot(x, y)) * s.dk2(z); ip = np.round(np.clip(pp, -4000, 6000) * 16).astype(np.int32)
            for q in range(0, 520, 4):
                if vis[q:q + 5].all() and f[q] > .01: cv2.polylines(m, [ip[q:q + 5]], False, float(f[q]), 1, cv2.LINE_AA, 4)
        im += m[..., None] * np.array([46, 66, 86], np.float32); g = np.zeros_like(im); warm = np.array([.80, 1.12, .90]); X, Y = s.warp(s.pq[..., 0], s.pq[..., 1]); pz, pd_ = s.C(np.stack([X, Y, s.z(np.hypot(X, Y)) + s.dent(X, Y, b)], -1)); mx, my = X.mean(1), Y.mean(1); N = s.norm(mx, my, b); vis = N @ s.eye; wp = s.wv(np.array([n for n, _ in NOTES], float)) * s.am; dk_ = s.dk2(s.z(np.hypot(mx, my))) * (.5 + .5 * s.pit(mx, my, b)); wp = np.maximum(wp, s.suck(np.array([n for n, _ in NOTES], float)) * (1 / np.maximum(dk_, .1) ** .4)[:, None]); df = .40 + .85 * np.clip(N @ s.L, 0, 1); sp = np.clip(N @ s.hv, 0, 1) ** 26
        def near(k):   # 回る玉のまわりの板は細かく分け、くぼみの曲がりと陰を面ごとに出す。手前のふちに隠れる面は描かない
            u = np.linspace(0, 1, 9)[:, None]; gx = X[k, :21] * (1 - u) + X[k, 21:][::-1] * u; gy = Y[k, :21] * (1 - u) + Y[k, 21:][::-1] * u; q, dq_ = s.C(np.stack([gx, gy, s.z(np.hypot(gx, gy)) + s.dent(gx, gy, b)], -1)); av = lambda v: (v[:-1, :-1] + v[1:, 1:]) / 2
            cx, cy, cd, cq = av(gx), av(gy), av(dq_), av(q); N_ = s.norm(cx, cy, b); ve = N_ @ s.eye; d_ = .40 + .85 * np.clip(N_ @ s.L, 0, 1); p_ = np.clip(N_ @ s.hv, 0, 1) ** 26; sh = s.dk2(s.z(np.hypot(cx, cy))) * (.30 + .70 * s.pit(cx, cy, b)); a = t - s.nt[k]; f = math.exp(-a / .24) if a >= 0 else 0
            zb = dp2[np.clip(cq[..., 1] / 2, 0, H // 2 - 1).astype(int), np.clip(cq[..., 0] / 2, 0, W // 2 - 1).astype(int)]; ok = (ve > .03) & (cd < np.where(zb > 90, 99, zb) + .30)
            for e in np.argsort(-cd, axis=None):
                y_, x_ = divmod(int(e), cd.shape[1])
                if not ok[y_, x_]: continue
                c = s.pc[k] * sh[y_, x_]; wl = wp[k] * sh[y_, x_]; v = np.round(np.array([q[y_, x_], q[y_, x_ + 1], q[y_ + 1, x_ + 1], q[y_ + 1, x_]]) * 16).astype(np.int32); w = 100 * p_[y_, x_] * sh[y_, x_]
                col_ = c * (.16 + .20 * d_[y_, x_]) + .34 * w if a < 0 else c * d_[y_, x_] * (.62 - .26 * s.gr) + w + wl * .80 + c * warm * f * .95; cv2.fillConvexPoly(im, v, tuple(float(o) for o in col_), cv2.LINE_8, 4)
                if f > .02: cv2.fillConvexPoly(g, v, tuple(float(o) for o in c * warm * f), cv2.LINE_8, 4)
        for k in np.argsort(pd_.mean(1))[::-1]:
            if abs(mx[k] - b[0]) < 1.05 and abs(my[k] - b[1]) < 1.05: near(k); continue
            if vis[k] < .03: continue
            if s.u > 0:   # 手前のふちに隠れた板と、闇に入った板は描かない
                q = pz[k].mean(0) / 2; 
                if dk_[k] < .05 or dep[int(np.clip(q[1], 0, H // 2 - 1)), int(np.clip(q[0], 0, W // 2 - 1))] < pd_[k].mean() - .7: continue
            a = t - s.nt[k]; c = s.pc[k] * dk_[k]; f = math.exp(-a / .24) if a >= 0 else 0; wl = wp[k] * dk_[k]; MS.poly(im, pz[k], c * (.16 + .20 * df[k]) + 34 * sp[k] if a < 0 else c * df[k] * (.62 - .26 * s.gr) + 100 * sp[k] * dk_[k] + wl * .80 + c * warm * f * .95)
            if a >= 0 and wl.max() > 4: MS.poly(g, pz[k], wl * .40)
            if f > .02: MS.poly(g, pz[k], c * warm * f)
        if False:   # 玉のあとの光。0.32秒ぶんの道のりなので、速いほど長い
            tq = np.linspace(max(0, t - .32), t, 34); L_ = np.array([s.P[int(q / s.dt)][:2] for q in tq]); zq = s.z(np.hypot(L_[:, 0], L_[:, 1])) + s.dent(L_[:, 0], L_[:, 1], b); pp, _ = s.C(np.stack([L_[:, 0], L_[:, 1], zq + .12], 1)); vv = s.norm(L_[:, 0], L_[:, 1], b) @ s.eye > .03; tr_ = np.zeros((H, W), np.float32)
            for q in range(33):
                if vv[q]: cv2.line(tr_, tuple(int(v * 16) for v in pp[q]), tuple(int(v * 16) for v in pp[q + 1]), float((q / 33) ** 1.6), max(2, int(4 + 18 * q / 33)), cv2.LINE_AA, 4)
            tr_ = cv2.GaussianBlur(tr_, (0, 0), 4)[..., None]; im += tr_ * np.array([60, 190, 120], np.float32) * .75; g += tr_ * np.array([50, 170, 105], np.float32) * .5
        n0 = np.array([0, 0, 1.]); surf = np.array([b[0], b[1], float(s.z(rr) + s.dent(b[0], b[1], b))]); fade_ = 1; c = surf + n0 * s.BR; O = [(s.mc, s.MR, None), (c, s.BR, s.R[i])]; O.sort(key=lambda o: -float(s.C(o[0][None])[1][0]))
        for (cc, BR, Rt) in O:
            dm_ = math.exp(.026 * float(cc[2])); (p,), (dd,) = s.C(cc[None]); rad = 1440 / dd * BR
            if s.u > 0 and (dm_ < .01 or rad < 3): continue
            m2 = np.zeros((H // 2, W // 2), np.float32); (q,), _ = s.C((cc - np.array([0, 0, BR]) + [.10, -.06, 0])[None]); cv2.ellipse(m2, (int(q[0] / 2), int(q[1] / 2)), (int(rad * .62), int(rad * .50)), 0, 0, 360, 1, -1); vs_ = t <= TE or dep[int(np.clip(p[1] / 2, 0, H // 2 - 1)), int(np.clip(p[0] / 2, 0, W // 2 - 1))] > dd - 2.4; im *= (1 - .62 * dm_ * vs_ * cv2.resize(cv2.GaussianBlur(m2, (0, 0), 7), (W, H)))[..., None]
            y0, x0 = int(p[1] - rad - 2), int(p[0] - rad - 2); k = int(2 * rad + 5); yy, xx = np.mgrid[y0:y0 + k, x0:x0 + k]; u = (xx + .5 - p[0]) / rad; w = -(yy + .5 - p[1]) / rad; d = np.hypot(u, w); al = np.clip((1 - d) * rad + .5, 0, 1); nz = np.sqrt(np.clip(1 - u * u - w * w, 0, 1)); Nw = u[..., None] * s.rt + w[..., None] * s.up + nz[..., None] * s.eye; df = np.clip(Nw @ s.L, 0, 1)[..., None]; sp = np.clip(Nw @ s.hv, 0, 1)[..., None]
            if Rt is None: f = 0; col = np.array([92, 100, 112.]) * (.10 + .80 * df) + 190 * sp ** 40 + np.array([255, 214, 150]) * f * .6
            else:   # 1/1 持ち主「回る方の球は緑のグラデーションマーブルっぽく」
                B = Nw @ Rt; x_, y_, z_ = B[..., 0], B[..., 1], B[..., 2]; v = np.sin(2.6 * x_ + 1.9 * np.sin(2.1 * y_ + .6) + 1.5 * np.sin(2.7 * z_ + 1.7)); v2 = np.sin(5.2 * y_ + 2.4 * np.sin(2.3 * x_ + 2.) + 1.8 * np.sin(3.1 * z_)); q = np.clip(.5 + .5 * v, 0, 1)[..., None]; vein = np.exp(-(v2 / .17) ** 2)[..., None] * (.35 + .65 * q)
                col = np.where(q < .55, np.array([3, 40, 26.]) + (np.array([14, 128, 72.]) - np.array([3, 40, 26.])) * q / .55, np.array([14, 128, 72.]) + (np.array([140, 222, 168.]) - np.array([14, 128, 72.])) * (q - .55) / .45); col = col + (np.array([222, 240, 228.]) - col) * vein * .75; col = col * (.24 + 1.0 * df) + 235 * sp ** 60 + np.array([20, 80, 50.]) * (1 - nz[..., None]) ** 2 * .8; f = 0
            col = col * dm_; al = (al * (dep[np.clip(yy // 2, 0, H // 2 - 1), np.clip(xx // 2, 0, W // 2 - 1)] > dd - 2.4))
            if Rt is not None: ds_ = cv2.remap(dp2, ((xx + .5) / 2 - .5).astype(np.float32), ((yy + .5) / 2 - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); al = al * np.clip((ds_ - (dd - nz * BR)) / .05 + 1., 0, 1)   # 手前の布に隠れる部分
            al = al[..., None]; z = im[y0:y0 + k, x0:x0 + k]; z[:] = z * (1 - al) + col * al; g[y0:y0 + k, x0:x0 + k] = g[y0:y0 + k, x0:x0 + k] * (1 - al) + np.array([255, 200, 130.]) * f * .8 * al
        (p,), (dd,) = s.C(s.mc[None]); s.lab = (p[0], p[1], 1400 / dd * s.MR, math.exp(.026 * float(s.mc[2])))
        return im, g
class FC:   # 持ち主「もう少しなんか、物理を感じるような」→ 重力 G は一定。横の速さも一定。すきまが狭いほど空中にいる時間が短いので、山が低くなる（高さ＝G×時間²÷8）
    def __init__(s):
        s.nt = dict((n, m) for n, m in NOTES); s.G0 = 340.; s.DY = 34.; s.VY = s.DY / E0; s.R = 24; s.G = 150 * 8 / E0 ** 2; s.gap = lambda n: s.G0 * RHO ** n; s.y = lambda n: s.VY * (float(tn(n)) - T0); s.base = np.zeros((H, W, 3), np.float32) + np.array([30, 33, 38], np.float32); s.Y = s.VY * E0 / (1 - RHO)
        s.rot = 0
    def at(s, t):   # 玉の中心（谷の座標）
        if t < T0: j = 0; return 540 - s.gap(0), -.5 * s.G * (T0 - t) ** 2 * .35
        if t < TE: n = slot(t); j = int(n); e = E0 * RHO ** j; f = (t - float(tn(j))) / e; sg = 1 if j % 2 else -1; return 540 + sg * (s.gap(j) * (1 - f) - s.gap(j + 1) * f), s.y(j) + (s.y(j + 1) - s.y(j)) * f - s.G * e * e / 2 * f * (1 - f)
        u = t - TE; x0 = 540 + (1 if NS % 2 else -1) * s.gap(NS); y = s.y(NS)
        for k, (a, b) in enumerate(((0, .30), (.30, 1.10), (1.10, 1.40), (1.40, 9))):
            if a <= u < b: d = b - a; w = u - a; sg = -1 if k % 2 == 0 else 1; f = min(1, w / d); y1 = s.y(NS) + 26 * k; h = s.G * d * d / 2 * (.16 if d > .5 else .45); return (540 + sg * s.gap(NS) * (1 - 2 * f), y1 + 26 * f - h * f * (1 - f)) if k < 3 else (540 + sg * s.gap(NS) * max(0, 1 - w / .5), y1 - 260 * w + s.G * .055 * w * w)
    def frame(s, t):
        yb = s.VY * (max(t, T0) - T0) if t < TE else s.y(NS); cam = yb - 960; im = s.base.copy(); g = np.zeros_like(im); Y = np.arange(-20, H + 21, 20.); gp = s.G0 * (1 - (Y + cam) / s.Y); L = np.stack([540 - gp - s.R, Y], 1); Rr = np.stack([540 + gp + s.R, Y], 1); MS.poly(im, np.concatenate([L, Rr[::-1]]), (11, 12, 15))
        for sgn, E in ((-1, L), (1, Rr)):
            for q in range(6): cv2.polylines(im, [np.round((E + [sgn * (3 + q * 8), 0]) * 16).astype(np.int32)], False, tuple(float(v) for v in np.array([70, 78, 86]) * .52 ** q + [30, 33, 38]), 9, cv2.LINE_AA, 4)
        n = slot(max(t, T0)); warm = np.array([1.15, .95, .66])
        for j in range(max(0, int(n) - 34), min(NS, int(n) + 44)):
            m = s.nt.get(j); y = s.y(j) - cam
            if m is None or not -30 < y < H + 30: continue
            sg = 1 if j % 2 else -1; a = t - float(tn(j)); k = 0
            if a >= 0: k = 17 * math.exp(-a / .11) * math.sin(min(a, 1) * 2 * math.pi * 7.5)   # 押されて戻る（ばね）
            x = 540 + sg * (s.gap(j) + s.R - 7 + max(-6, k)); ln = 40 + 130 * (m - 54) / 41; hh = max(9, s.VY * 2 * E0 * RHO ** j * .66); q = np.array([[x, y - hh / 2], [x + sg * ln, y - hh / 2], [x + sg * ln, y + hh / 2], [x, y + hh / 2]]); c = pal(m); f = math.exp(-a / .20) if a >= 0 else 0; MS.poly(im, q + [0, 4], (8, 9, 11)); MS.poly(im, q, c * (.30 if a < 0 else .80) + c * warm * f * .9); MS.poly(im, np.array([q[0], q[1], q[1] + [0, hh * .22], q[0] + [0, hh * .22]]), c * (.42 if a < 0 else 1.05) + c * warm * f)
            if f > .02: MS.poly(g, q, c * warm * f)
        P = [s.at(t - .008 * k) for k in range(46)] if t > .3 else [s.at(t)]
        for k in range(len(P) - 1, 0, -1):
            w = (1 - k / 46) ** 1.8 * .55
            if t - .008 * k > .1: cv2.line(im, (int(P[k][0] * 16), int((P[k][1] - cam) * 16)), (int(P[k - 1][0] * 16), int((P[k - 1][1] - cam) * 16)), tuple(float(v) for v in np.array([255, 214, 150]) * w + [11, 12, 15]), 3, cv2.LINE_AA, 4)
        x, y = P[0]; y -= cam; ball(im, g, x, y, s.R); return im, g * .8
class FR:   # 持ち主「大きな三角→四角とか角が落ちていくような」→ 山をころがる岩。角が1つ欠けるごとに辺が1つ増える
    RR = 330.; SL = math.radians(11)
    def __init__(s):
        s.V = 2 * s.RR * math.sin(math.pi / 3) / B0; dt = 1 / 480; s.dt = dt; M = int(DUR / dt) + 2; s.S = []; s.fr = []; phi = 0.; cx = 0.; piv = None; s.mk = {}
        rng = np.random.default_rng(5); n1 = cv2.resize(rng.normal(0, 1, (60, 60)).astype(np.float32), (760, 760), interpolation=cv2.INTER_CUBIC); n2 = cv2.resize(rng.normal(0, 1, (240, 240)).astype(np.float32), (760, 760), interpolation=cv2.INTER_CUBIC); s.tex = np.clip(1 + .07 * n1 + .05 * n2, .7, 1.3)[..., None]
        base = 0.; Y = [0.] * 0; seen = -1; vy = 0; oy = 0; s.edge = None
        for i in range(M):
            t = i * dt; n = slot(t) if t >= T0 else 0
            if n < NS:
                k = int(n // 32); N = k + 3; b = int((n - 32 * k) // 2); f = ((n - 32 * k) / 2) % 1; kp = 2.3 * (3 / N) ** .8; q = .5 + .5 * math.sinh(kp * (2 * f - 1)) / math.sinh(kp); step = 2 * math.pi / N; ph = -(b + q) * step if t >= T0 else 0
                A = self_ang(N); 
                if k: o = self_ang(N - 1); m = N // 2; oo = np.concatenate([o[:m + 1], o[m:]]); w = min(1, (t - float(tn(32 * k))) / .16); w = w * w * (3 - 2 * w); A = oo + (A - oo) * w
                if k != seen and k: s.fr.append((t, i, self_ang(N - 1)[(N) // 2], N - 1))
                seen = k
            else:
                if s.edge is None: ph0 = 0.; s.edge = True
                N = 72; A = self_ang(72) if True else A; ph0 -= s.V / s.RR * dt; ph = ph0
            V = s.RR * np.stack([np.cos(A + ph), np.sin(A + ph)], 1); j = int(np.argmin(np.round(V[:, 1], 4) - 1e-3 * V[:, 0] / s.RR)); fall = 0
            if n >= NS: cx = cx + s.V * dt
            else:
                if piv is not None and len(A) == piv[1] and piv[0] is not None: cx = piv[2] - V[piv[0], 0]
                if piv is None or piv[1] != len(A) or piv[0] != j: piv = (j, len(A), cx + V[j, 0])
            cy = -V[:, 1].min(); s.S.append((cx, cy, V))
        s.xe = s.S[int((TE + 2.05) / dt)][0]
        for i in range(int((TE + 2.05) / dt), M): u = i * dt - TE - 2.05; c = s.S[i]; s.S[i] = (c[0], c[1] - 1500 * u * u, c[2])
        s.cam = []; g_ = None
        X = np.array([c[0] for c in s.S]); k = np.ones(361) / 361; s.camx = np.convolve(np.pad(X, 180, mode='edge'), k, 'valid')
        for n in range(NS): k = n // 32; t = float(tn(n)); i0 = int(float(tn(n - n % 2)) / dt); L = 2 * s.RR * math.sin(math.pi / (k + 3)); a = s.S[i0 + 1]; V = a[2]; x1 = a[0] + sorted(V, key=lambda v: v[1])[0][0]; xr = a[0] + max(v[0] for v in sorted(V, key=lambda v: v[1])[:2]); s.mk[n] = (xr - L + (n % 2) * L / 2, L / 2, t)
        s.nt = dict(NOTES); g = np.linspace(-3000, 60000, 1500); rng = np.random.default_rng(2); s.rid = [(np.cumsum(rng.normal(0, 1, 4000)), .10, 560, (26, 31, 38)), (np.cumsum(rng.normal(0, 1, 4000)), .22, 330, (21, 25, 31))]
    def frame(s, t):
        i = min(len(s.S) - 1, int(t / s.dt)); cx, cy, V = s.S[i]; cam = s.camx[i]; gy = 1180.; y = np.linspace(0, 1, H)[:, None, None]; im = (np.array([20, 25, 33.]) * (1 - y) + np.array([44, 48, 54.]) * y) * np.ones((H, W, 1)); im = im.astype(np.float32); g = np.zeros_like(im)
        for a, sp, h, c in s.rid:
            x = np.arange(-20, W + 21, 20); u = (x + cam * sp) / 26.; a_ = a - np.linspace(a[0], a[-1], len(a)); v = np.interp(u + 20, np.arange(len(a)), a_); v = (v - v.mean() * .0); yy = gy - h - v * 14 + (x - 540) * math.tan(s.SL) * .6; MS.poly(im, np.concatenate([np.stack([x, yy], 1), [[W + 20, H], [-20, H]]]), c)
        ca, sa = math.cos(s.SL), math.sin(s.SL); Tm = lambda P: (lambda q: np.stack([540 + q[:, 0] * ca + q[:, 1] * sa, gy + q[:, 0] * sa - q[:, 1] * ca], 1))(np.asarray(P, float) - [cam, 0])
        xe = min(s.xe, cam + 1400); MS.poly(im, Tm([[cam - 1400, 0], [xe, 0], [xe, -2600], [cam - 1400, -2600]]), (15, 17, 21)); cv2.polylines(im, [np.round(Tm([[cam - 1400, 0], [xe, 0]]) * 16).astype(np.int32)], False, (92., 100., 108.), 3, cv2.LINE_AA, 4); warm = np.array([1.15, .95, .66])
        for n, (x, L, tt) in s.mk.items():   # 地面の下の棒＝旋律。長さは音の高さ、幅は岩の辺の半分
            if not cam - 900 < x < cam + 900 or n not in s.nt: continue
            m = s.nt[n]; a = t - tt; f = math.exp(-a / .22) if a >= 0 else 0; h = 60 + 420 * (m - 54) / 41; c = pal(m); q = Tm([[x + L * .05, -8], [x + L * .95, -8], [x + L * .95, -8 - h], [x + L * .05, -8 - h]]); MS.poly(im, q, c * (.20 if a < 0 else .62) + c * warm * f * .8)
            if f > .02: MS.poly(g, q, c * warm * f * .7)
        sh = Tm([[cx - s.RR * .8, 3], [cx + s.RR * .8, 3], [cx + s.RR * .8, -10], [cx - s.RR * .8, -10]]) if cy > 0 else None
        def rock(C, V, rad, tex=True, rot=0.):
            P = Tm(V + C); I = Tm(V * .80 + C); Lt = np.array([-.55, .83]); n_ = len(V)
            for k in range(n_):
                e = V[(k + 1) % n_] - V[k]; nn = np.array([e[1], -e[0]]); nn = nn / (np.linalg.norm(nn) + 1e-9); nn = -nn if nn @ (V[k] + V[(k + 1) % n_]) < 0 else nn; l = .30 + .85 * max(0, nn @ Lt); MS.poly(im, np.array([P[k], P[(k + 1) % n_], I[(k + 1) % n_], I[k]]), np.array([150, 146, 138.]) * l)
            m = np.zeros((H, W), np.float32); cv2.fillPoly(m, [np.round(I * 16).astype(np.int32)], 1., cv2.LINE_AA, 4); c = Tm(np.array([C]))[0]; M = cv2.getRotationMatrix2D((380, 380), math.degrees(rot), 1.); M[:, 2] += c - 380; tx = cv2.warpAffine(s.tex[..., 0].astype(np.float32), M, (W, H), borderValue=1.)[..., None] if tex else 1.; mm = m[..., None]; im[:] = im * (1 - mm) + np.array([112, 110, 106.]) * tx * mm
        if cy > -3000: rock(np.array([cx, cy]), V, s.RR, True, math.degrees(0) * 0 + (lambda n: 0)(0) + s.rot(t))
        for (tt, i0, an, N) in s.fr:   # 欠けた角：重力で落ち、地面で1回はねる
            u = t - tt
            if not 0 <= u < 1.1: continue
            c0 = s.S[i0 - 1]; vtx = max(c0[2], key=lambda v: v[1]); L = 2 * s.RR * math.sin(math.pi / N) * .30; h = math.pi * (1 - 2 / N) / 2; w = u; p = np.array([c0[0], c0[1]]) + vtx * .93 + np.array([s.V * .55 * w, 420 * w - 2300 * w * w])
            if p[1] < 14: p[1] = 14 + abs(math.sin((u - .5) * 6)) * 30 * math.exp(-3 * (u - .5)); 
            a = -7 * u; R_ = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); d = vtx / np.linalg.norm(vtx); o = np.array([-d[1], d[0]]); T_ = np.array([d * L * math.cos(h) * .6, o * L * math.sin(h) - d * L * math.cos(h) * .4, -o * L * math.sin(h) - d * L * math.cos(h) * .4]) @ R_.T; rock(p, T_, L, False)
        return im, g
    def rot(s, t):   # 模様の向き（ころがった角度）
        n = slot(max(t, T0))
        if n >= NS: return -(float(t) - TE) * s.V / s.RR - sum(16 * 2 * math.pi / (j + 3) for j in range(len(PH)))
        k = int(n // 32); N = k + 3; f = ((n - 32 * k) / 2) % 1; kp = 2.3 * (3 / N) ** .8; return -(int((n - 32 * k) // 2) + .5 + .5 * math.sinh(kp * (2 * f - 1)) / math.sinh(kp)) * 2 * math.pi / N - sum(16 * 2 * math.pi / (j + 3) for j in range(k))
def self_ang(N): return -math.pi / 2 + math.pi / N + np.arange(N) * 2 * math.pi / N
class FV:   # 持ち主「角が取れるやつは逆三のロート型の中で」→ 大きな三角がV字の中で左右の壁に当たり、角が欠けて小さく丸くなるほど下へ落ちる。横の速さは一定なので、すきまの幅に比例して1拍が短くなる
    W0, Y0, Y1, WN, YN = 440., 590., 1450., 78., 1600.
    def __init__(s):
        s.w = lambda n: s.W0 * RHO ** n; s.sl = (s.W0 - s.w(NS)) / (s.Y1 - s.Y0); s.al = math.atan(s.sl); s.yy = lambda w: s.Y0 + (s.W0 - w) / s.sl; s.Rn = lambda n: .60 * s.w(n) if n < NS else .60 * s.w(NS)
        s.nt = [(n, m, float(tn(n)), s.yy(s.w(n)) + s.Rn(n) * math.sin(s.al)) for n, m in NOTES]; nb = NS // 2; s.G = 95 * 8 / (2 * E0) ** 2; s.ph = []; phi = None; s.bt = [float(tn(2 * b)) for b in range(nb + 1)]
        for b in range(nb + 1):   # 当たる瞬間は、いつも角が壁を向く
            N = min(14, b // 16 + 3); sg = -1 if b % 2 == 0 else 1; d = math.pi - s.al * -1 if sg < 0 else -s.al; st = 2 * math.pi / N; t = -(math.pi - s.al) if sg < 0 else -s.al
            if phi is None: phi = t
            else: q = (phi - .55 - t) % st; phi = phi - .55 - q
            s.ph.append(phi)
        rng = np.random.default_rng(5); s.tex = np.clip(1 + .07 * cv2.resize(rng.normal(0, 1, (60, 60)).astype(np.float32), (760, 760), interpolation=cv2.INTER_CUBIC) + .05 * cv2.resize(rng.normal(0, 1, (240, 240)).astype(np.float32), (760, 760), interpolation=cv2.INTER_CUBIC), .7, 1.3); s.fr = []
        for k in range(1, 12): t = float(tn(32 * k)); c, ph, A, R = s.at(t - 1e-4); sg = -1 if (16 * k) % 2 == 0 else 1; s.fr.append((t, c + R * .9 * np.array([sg * math.cos(s.al), math.sin(s.al)]), R, k + 2, k))
        im = np.zeros((H, W, 3), np.float32); y = np.linspace(0, 1, H)[:, None, None]; im += np.array([20, 24, 31.]) * (1 - y) + np.array([34, 38, 45.]) * y; s.bg = im; L, Rr = s.walls(); MS.poly(im, np.concatenate([L, Rr[::-1]]), (11, 13, 17))
        for sgn, E in ((-1, L), (1, Rr)):
            for q in range(6): cv2.polylines(im, [np.round((E + [sgn * (3 + q * 8), 0]) * 16).astype(np.int32)], False, tuple(float(v) for v in np.array([120, 132, 144]) * .55 ** q + [22, 26, 33]), 9, cv2.LINE_AA, 4)
    def half(s, y): return np.where(y < s.Y1, s.W0 - (y - s.Y0) * s.sl, np.where(y < s.YN, s.w(NS) + (s.WN - s.w(NS)) * np.clip((y - s.Y1) / (s.YN - s.Y1), 0, 1), s.WN))
    def walls(s): Y = np.concatenate([np.linspace(s.Y0 - 190, s.YN, 60), [H + 20]]); g = s.half(Y); return np.stack([540 - g, Y], 1), np.stack([540 + g, Y], 1)
    def con(s, b): n = 2 * b; w = s.w(n); sg = -1 if b % 2 == 0 else 1; return np.array([540 + sg * max(0, w - s.Rn(n) / math.cos(s.al)), s.yy(w)])
    def at(s, t):
        nb = NS // 2
        if t < T0: c = s.con(0); u = T0 - t; return c + [u * 330, -.5 * s.G * u * u * .22 - 60 * u], s.ph[0] + 1.2 * u, s.angs(0, t), s.Rn(0)
        if t < TE:
            n = slot(t); b = int(n // 2); f = (t - s.bt[b]) / (s.bt[b + 1] - s.bt[b]); a, c = s.con(b), s.con(b + 1); e = s.bt[b + 1] - s.bt[b]; q = a + (c - a) * f; q[1] -= s.G * e * e / 2 * f * (1 - f); return q, s.ph[b] + (s.ph[b + 1] - s.ph[b]) * f, s.angs(n, t), s.Rn(n)
        u = t - TE; c = s.con(nb); ys = [0, 45, 80, 120, 160]; tt = [0, .30, 1.10, 1.40, 2.0]; R = s.Rn(NS) * (1 - .10 * min(1, u / 1.4))
        for k in range(4):   # 終わりの和音のたびに壁に当たり、口まで落ちて抜ける
            if tt[k] <= u < tt[k + 1]:
                f = (u - tt[k]) / (tt[k + 1] - tt[k]); sg = -1 if k % 2 == 0 else 1; g = lambda y: max(0, float(s.half(np.array(y))) - R / math.cos(s.al)); y0, y1 = c[1] + ys[k], c[1] + ys[k + 1]; h = min(150, s.G * (tt[k + 1] - tt[k]) ** 2 / 8) * .8; y = y0 + (y1 - y0) * f; x = sg * (g(y0) * (1 - f) - (g(y1) if k < 3 else 0) * f); return np.array([540 + x, y - 4 * h * f * (1 - f)]), s.ph[nb] - 3 * u, s.angs(NS, t), R
        v = u - 2.0; return np.array([540., c[1] + 160 + 90 * v + s.G * .16 * v * v]), s.ph[nb] - 6 - 3 * v, s.angs(NS, t), R
    def angs(s, n, t):   # いま欠けた角だけ、2つの角に分かれて整う
        k = min(11, int(n // 32)); N = k + 3; reg = np.arange(N) * 2 * math.pi / N
        if n >= NS: w = min(1, (t - TE) / .5); return np.linspace(0, 2 * math.pi, 42, endpoint=False) if w >= .0 else reg
        if k == 0: return reg
        o = np.arange(N - 1) * 2 * math.pi / (N - 1); o = np.concatenate([[0], o[0:]]); o[0] = 0; r_ = np.concatenate([[-2 * math.pi / N * 0], reg[1:], []]); w = min(1, (t - float(tn(32 * k))) / .22); w = w * w * (3 - 2 * w); return o + (reg - o) * w
    def rock(s, im, C, ang, ph, R, tex=True):
        V = R * np.stack([np.cos(ang + ph), -np.sin(ang + ph)], 1); P = V + C; I = V * .80 + C; Lt = np.array([-.55, -.83]); k_ = len(V)
        for k in range(k_):
            e = V[(k + 1) % k_] - V[k]; 
            if np.linalg.norm(e) < .5: continue
            nn = np.array([e[1], -e[0]]) / np.linalg.norm(e); nn = -nn if nn @ (V[k] + V[(k + 1) % k_]) < 0 else nn; MS.poly(im, np.array([P[k], P[(k + 1) % k_], I[(k + 1) % k_], I[k]]), np.array([158, 153, 144.]) * (.30 + .85 * max(0, nn @ Lt)))
        m = np.zeros((H, W), np.float32); cv2.fillPoly(m, [np.round(I * 16).astype(np.int32)], 1., cv2.LINE_AA, 4); M = cv2.getRotationMatrix2D((380, 380), math.degrees(ph), 1.); M[:, 2] += np.asarray(C) - 380; tx = cv2.warpAffine(s.tex.astype(np.float32), M, (W, H), borderValue=1.)[..., None] if tex else 1.; mm = m[..., None]; im[:] = im * (1 - mm) + np.array([120, 117, 111.]) * tx * mm
    def frame(s, t):
        im = s.bg.copy(); g = np.zeros_like(im); warm = np.array([1.15, .95, .66]); nw = slot(max(t, T0))
        for i, (n, m, tt, y) in enumerate(s.nt):   # 壁の外の棒＝旋律。当たっている高さに1音ずつ残る
            a = t - tt; sg = -1 if (n // 2) % 2 == 0 else 1; hf = s.w(n); hh = max(1.6, (s.yy(s.w(n + 4)) - s.yy(s.w(n))) / 2 * .72); y_ = y; x = 540 + sg * (float(s.half(np.array(y_))) + 12); ln = 22 + 105 * (m - 54) / 41; f = math.exp(-a / .22) if a >= 0 else 0; k = 12 * math.exp(-a / .10) * math.sin(min(a, 1) * 2 * math.pi * 8) if 0 <= a < .6 else 0; c = pal(m); q = np.array([[x + sg * k, y_ - hh / 2], [x + sg * (ln + k), y_ - hh / 2], [x + sg * (ln + k), y_ + hh / 2], [x + sg * k, y_ + hh / 2]]); MS.poly(im, q, c * (.17 if a < 0 else .62) + c * warm * f)
            if f > .02: MS.poly(g, q + [[-sg * 4, -2], [sg * 6, -2], [sg * 6, 2], [-sg * 4, 2]], c * warm * f)
        for (tt, p0, R, N, k) in s.fr:   # 欠けた角は、先に口から落ちていく
            u = t - tt
            if 0 <= u < 2.2:
                y = p0[1] - 90 * u + 1500 * u * u; sc = min(1, float(s.half(np.array(y))) / max(1, float(s.half(np.array(p0[1]))))); x = 540 + (p0[0] - 540) * sc * .86
                if y < H + 60: L = max(14, R * math.sin(math.pi / N) * .42); s.rock(im, np.array([x, y]), np.array([0, 2.3, 4.0]), -6 * u + k, L, False)
        c, ph, A, R = s.at(t)
        if c[1] < H + 200: s.rock(im, c, A, ph, R)
        return im, g
def clip(V, d, h):   # 凸多角形 V を、向き d の先端が h になる所で切る。残りと、切れたかけらを返す
    K, C_ = [], []; n = len(V)
    for i in range(n):
        a, b = V[i], V[(i + 1) % n]; da, db = a @ d - h, b @ d - h
        (K if da <= 0 else C_).append(a)
        if da * db < 0: q = a + (b - a) * da / (da - db); K.append(q); C_.append(q)
    return np.array(K), np.array(C_)
class FB(FV):   # 持ち主「物理演算というかある程度弾性とかバウンドを持たせてバウンドするたびに角が取れていく」→ 空中は放物線（重力は一定）、当たるとへしゃげて戻る、当たった角がその場でつぶれて欠ける。当たる時刻だけを拍に合わせる
    def __init__(s):
        super().__init__(); rng = np.random.default_rng(11); nb = NS // 2; s.G = 3300.; al = s.al; R0 = 285.
        T = lambda b: max(.585 * s.w(2 * b), 0) if b > 64 else .585 * s.w(128) + (R0 - .585 * s.w(128)) * (1 - b / 64) ** 1.25   # 大きさの目安
        pat = [-1, 1, -1, 1, -1, -1, 1, 1, -1, 1, -1, 1, 1, -1, 1]; B = []   # 1回の旋律で当たる拍と壁。最後の1拍はとばして高く跳ぶ
        for k in range(12): B += [(16 * k + i, pat[i] * (1 if k % 2 == 0 else -1)) for i in range(15)]
        B.append((nb, -1)); s.ev = []; V = R0 * np.stack([np.cos(np.arange(3) * 2 * math.pi / 3), np.sin(np.arange(3) * 2 * math.pi / 3)], 1); V *= np.array([1, 1.0]); phi = 0.; s.sh = []; t0 = float(tn(0)); pdir = 1
        rot = lambda a: np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        for j, (b, sg) in enumerate(B):
            t = float(tn(2 * b)); w = s.w(2 * b); y = s.yy(w) + (rng.uniform(-1, 1) * 46 * w / s.W0 if 0 < b < nb else 0); nrm = np.array([sg * math.cos(al), math.sin(al)]); want = phi + pdir * min(2.4, 3.4 * (t - t0) * (s.W0 / w) ** .55); rad = np.hypot(*V.T); far = rad.max(); cand = [i for i in range(len(V)) if rad[i] > far * .90]; best = None
            for i in cand:   # 出っぱった角のうち、今の回り方でいちばん自然に壁へ向くもの
                q = math.atan2(nrm[1], nrm[0]) - math.atan2(V[i][1], V[i][0]); q += 2 * math.pi * round((want - q) / 2 / math.pi)
                if best is None or abs(q - want) < abs(best - want): best = q
            phi = best; d = nrm @ rot(phi); h0 = (V @ d).max(); cut = None; V0 = V; h1 = T(b)
            if h1 < h0 - (9 if b < 100 else 2.5) and b < nb: V, cut = clip(V, d, h1)
            hw = float(s.half(np.array(y))); c = np.array([540 + sg * max(0, hw - h0 / math.cos(al)), y]); s.ev.append(dict(t=t, c=c, phi=phi, V0=V0, V=V, n=nrm, d=d, h=h0, sg=sg, w=w)); p = c + rot(phi) @ (d * h0)
            if j == 0: y = y
            if cut is not None and len(cut) > 2: s.shard(t, c + rot(phi) @ cut.mean(0), (cut - cut.mean(0)) @ rot(phi).T, sg, rng)
            for _ in range(2 if w > 160 else 1): L = rng.uniform(.012, .026) * w + 2; a = np.sort(rng.uniform(0, 6.28, 5)); s.shard(t, p - nrm * 8, L * np.stack([np.cos(a), np.sin(a)], 1), sg, rng)
            t0 = t; pdir = 1 if sg > 0 else -1
        s.te = np.array([e['t'] for e in s.ev])
        s.bars = [(b, float(tn(2 * b)), s.nt_at(2 * b), s.nt_at(2 * b + 1)) for b in range(nb)]
    def nt_at(s, n): return next((m for q, m, *_ in s.nt if q == n), None)
    def shard(s, t, p, P, sg, rng):   # かけら：重力で落ち、壁で少し跳ねる
        v = np.array([-sg * rng.uniform(60, 420), -rng.uniform(80, 520)]); om = rng.uniform(-14, 14); a = 0.; dt = 1 / 120; q = []; p = p.astype(float).copy(); ca, sa = math.cos(s.al), math.sin(s.al); rr = np.hypot(*P.T).max() * .6
        for _ in range(420):
            q.append((p[0], p[1], a)); v[1] += s.G * .75 * dt; p = p + v * dt; a += om * dt; hw = float(s.half(np.array(p[1])))
            for g in (-1, 1):
                n = np.array([-g * ca, -sa]) if p[1] < s.YN else np.array([-g, 0.]); over = g * (p[0] - 540) - (hw - rr)
                if over > 0: p[0] -= g * over; vn = v @ n; v = v - (1.42 * vn) * n if vn < 0 else v; om = om * .7 + g * abs(vn) * .012 if vn < 0 else om
            if p[1] > H + 80: break
        s.sh.append((t, np.array(q), P))
    def state(s, t):
        E = s.ev
        if t < E[0]['t']: e = E[0]; u = e['t'] - t; return e['c'] + np.array([u * 260, -.5 * s.G * u * u * .5 - 40 * u]), e['phi'] - 1.6 * u, e['V0'], None, 0, 0
        i = int(np.searchsorted(s.te, t, 'right')) - 1; e = E[i]; tau = t - e['t']; sc = (e['w'] / s.W0) ** .6
        fq = 6.5 / sc; A = .21 * math.exp(-tau / (.10 * sc)) * math.sin(min(tau * fq, 6) * 2 * math.pi)   # ばね：へこんで、のびて、しずまる
        if i + 1 < len(E): g = E[i + 1]; D = g['t'] - e['t']; f = tau / D; q = e['c'] + (g['c'] - e['c']) * f; q = q - np.array([0, s.G * D * D / 2 * f * (1 - f)]); return q, e['phi'] + (g['phi'] - e['phi']) * f, e['V'], e, A, tau
        q, _, _, R = super().at(max(t, TE)); return q, e['phi'] - 3 * (t - TE), e['V'] * (R / max(np.hypot(*e['V'].T).max(), 1)), None, 0, tau
    def body(s, im, C, V, ph, e, A):
        Rm = np.array([[math.cos(ph), -math.sin(ph)], [math.sin(ph), math.cos(ph)]]); P = V @ Rm.T; I = V * .80 @ Rm.T; C = np.asarray(C, float)
        if e is not None and abs(A) > .002: n = e['n']; t_ = np.array([-n[1], n[0]]); S_ = (1 - A) * np.outer(n, n) + (1 + A * .65) * np.outer(t_, t_); P = P @ S_; I = I @ S_; C = C + n * e['h'] * max(0, A) * .8
        P = P + C; I = I + C; k_ = len(V); Lt = np.array([-.55, -.83]); m0 = C
        for k in range(k_):
            a, b = P[k], P[(k + 1) % k_]; ed = b - a
            if np.hypot(*ed) < .3: continue
            nn = np.array([ed[1], -ed[0]]) / np.hypot(*ed); nn = -nn if nn @ ((a + b) / 2 - m0) < 0 else nn; MS.poly(im, np.array([a, b, I[(k + 1) % k_], I[k]]), np.array([158, 153, 144.]) * (.30 + .85 * max(0, nn @ Lt)))
        m = np.zeros((H, W), np.float32); cv2.fillPoly(m, [np.round(I * 16).astype(np.int32)], 1., cv2.LINE_AA, 4); M = cv2.getRotationMatrix2D((380, 380), -math.degrees(ph), 1.); M[:, 2] += C - 380; tx = cv2.warpAffine(s.tex.astype(np.float32), M, (W, H), borderValue=1.)[..., None]; mm = m[..., None]; im[:] = im * (1 - mm) + np.array([120, 117, 111.]) * tx * mm
    def frame(s, t):
        im = s.bg.copy(); g = np.zeros_like(im); warm = np.array([1.15, .95, .66])
        for b, tt, m1, m2 in s.bars:   # 壁の外の棒＝1拍ずつの旋律
            w = s.w(2 * b); y = s.yy(w) + 40 * w / s.W0; sg = -1 if b % 2 == 0 else 1; hh = max(3.2, (s.yy(s.w(2 * b + 4)) - s.yy(w)) * .66); m = m1 or m2 or 54; a = t - tt; f = math.exp(-a / .22) if a >= 0 else 0; k = 14 * math.exp(-a / .10) * math.sin(a * 50) if 0 <= a < .6 else 0; x = 540 + sg * (float(s.half(np.array(y))) + 12 + k); ln = 26 + 110 * (m - 54) / 41; c = pal(m); q = np.array([[x, y - hh / 2], [x + sg * ln, y - hh / 2], [x + sg * ln, y + hh / 2], [x, y + hh / 2]]); MS.poly(im, q, c * (.18 if a < 0 else .62) + c * warm * f)
            if f > .02: MS.poly(g, q, c * warm * f)
        i = int(np.searchsorted(s.te, t, 'right')) - 1
        for e in s.ev[max(0, i - 3):i + 1]:   # 当たった所の壁が光る
            f = math.exp(-(t - e['t']) / .13); p = e['c'] + e['n'] * e['h']; u = np.array([-e['n'][1], e['n'][0]]) * (30 + 60 * e['w'] / s.W0)
            if f > .03: a_, b_ = (p - u) * 16, (p + u) * 16; cl = tuple(float(v) for v in np.array([255, 226, 170]) * f); cv2.line(im, tuple(int(v) for v in a_), tuple(int(v) for v in b_), tuple(max(120., v) for v in cl), 5, cv2.LINE_AA, 4); cv2.line(g, tuple(int(v) for v in a_), tuple(int(v) for v in b_), cl, 9, cv2.LINE_AA, 4)
        for tt, q, P in s.sh:
            u = (t - tt) * 120
            if 0 <= u < len(q) - 1:
                j = int(u); x, y, a = q[j] + (q[j + 1] - q[j]) * (u - j); Rm = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); pp = P @ Rm.T + [x, y]; MS.poly(im, pp, (92, 89, 83)); MS.poly(im, (P * .72) @ Rm.T + [x - 1, y - 1.5], (158, 153, 144))
        c, ph, V, e, A, _ = s.state(t)
        if c[1] < H + 200: s.body(im, c, V, ph, e, A)
        return im, g
GTXT = None
def cap(im, t):
    from PIL import Image, ImageDraw
    import trendkit as TK
    nx = min(12, int(slot(max(t, T0)) // 32) + 1); bpm = 60 / (2 * E0 * RHO ** min(NS - 1, max(0, slot(max(t, T0))))); q = Image.fromarray(im.astype(np.uint8)).convert('RGBA'); o = Image.new('RGBA', q.size); d = ImageDraw.Draw(o)
    if ROCK and T0 <= t < TE: d.text((W / 2, 190), f"{nx + 2} sides", font=TK.fnt(58), fill=(250, 244, 232, 240), anchor='mm'); d.text((W / 2, 246), f"{nx + 2} Seiten", font=TK.fnt(28, False), fill=(250, 244, 232, 170), anchor='mm')
    elif sys.argv[1] == 'B':
        if T0 <= t < TE: d.text((W / 2, 150), f"{int(round(bpm))} BPM", font=TK.fnt(58), fill=(250, 244, 232, 240), anchor='mm'); d.text((W / 2, 206), f"Round {nx} / 12   ·   Runde {nx} / 12", font=TK.fnt(28, False), fill=(250, 244, 232, 170), anchor='mm')
    elif sys.argv[1] in 'VB' and T0 <= t < TE: d.text((W / 2, 150), f"{nx + 2} sides", font=TK.fnt(58), fill=(250, 244, 232, 240), anchor='mm'); d.text((W / 2, 206), f"{nx + 2} Seiten", font=TK.fnt(28, False), fill=(250, 244, 232, 170), anchor='mm')
    elif STEP:
        g_ = MT(min(t, TE)); fo = max(0., 1 - max(0., t - TE - .5) / .5); v = f"× {g_:.1f}" if g_ < 9.95 else f"× {g_:.0f}"; d.text((W / 2, 298), f"Gravity {v}", font=TK.fnt(56), fill=(250, 244, 232, int(240 * fo)), anchor='mm'); d.text((W / 2, 348), f"Schwerkraft {v}", font=TK.fnt(28, False), fill=(250, 244, 232, int(170 * fo)), anchor='mm')
        d.text((W / 2, 142), "In the Hall of the Mountain King", font=TK.fnt(36), fill=(250, 244, 232, int(225 * fo)), anchor='mm'); d.text((W / 2, 188), "山の魔王の宮殿にて", font=TK.fnt(32), fill=(250, 244, 232, int(215 * fo)), anchor='mm'); d.text((W / 2, 228), "Edvard Grieg   ·   In der Halle des Bergkönigs", font=TK.fnt(23, False), fill=(250, 244, 232, int(165 * fo)), anchor='mm')   # 1/1 持ち主「あしらい足して。曲名はわかった方がいいのかな」
        nl = sum(t >= v for v in ZT)   # 終わった周の数。点が1つずつ灯る
        for k in range(12): px = W / 2 + (k - 5.5) * 26; d.ellipse((px - 5, 387, px + 5, 397), fill=(120, 232, 168, int(235 * fo)) if k < nl else (250, 244, 232, int(62 * fo)))
        x, y, rd, al = F.lab; al *= fo; bp_ = int(round(146 * g_))
        if al > .05 and rd > 8: d.text((x, y - rd * .12), str(bp_), font=TK.fnt(max(6, int(rd * (.86 if bp_ < 1000 else .66)))), fill=(252, 248, 238, int(250 * al)), anchor='mm'); d.text((x, y + rd * .54), "BPM", font=TK.fnt(max(4, int(rd * .28))), fill=(252, 248, 238, int(200 * al)), anchor='mm')
    elif T0 <= t < TE: d.text((W / 2, 190), f"{int(round(bpm))} BPM", font=TK.fnt(58), fill=(250, 244, 232, 240), anchor='mm'); d.text((W / 2, 246), f"Round {nx} / 12   ·   Runde {nx} / 12", font=TK.fnt(28, False), fill=(250, 244, 232, 170), anchor='mm')
    return np.asarray(Image.alpha_composite(q, o).convert('RGB'))
if __name__ == '__main__':
    import os; FULL = bool(os.environ.get('FULL')); OS, CRF = ('1080x1920', '16') if FULL else ('720x1280', '20')   # FULL=1 で本番の大きさ
    if sys.argv[1] == 'wavG': HEAVY = True; wav(sys.argv[2])
    elif sys.argv[1] == 'infoG': print(BPMS, [round(MT(v + .01), 2) for v in ST], [round(RC(k), 2) for k in range(13)], [round(MT(c + .25), 1) for c in CO + [END]], [round(v, 2) for v in ST], 'DUR', round(DUR, 2), int(DUR * 60))
    elif sys.argv[1] == 'info': print(TE, END, DUR, RHO, [round(float(tn(32 * k)), 2) for k in range(13)])
    elif sys.argv[1] in ('wav', 'wavR'): wav(sys.argv[2])
    else:
        F = dict(A=FA, C=FC, R=FR, V=FV, B=FB, G=FG)[sys.argv[1]](); fr = lambda t: cap(finish(*F.frame(t)), t)
        if sys.argv[3:4] == ['still']:
            z = np.concatenate([cv2.resize(fr(float(v)), (540, 960), interpolation=cv2.INTER_AREA) for v in sys.argv[4].split(',')], 1); cv2.imwrite(sys.argv[2], z[..., ::-1], [1, 92])
        else:
            p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', OS, '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', CRF, '-pix_fmt', 'yuv420p', sys.argv[2]], stdin=subprocess.PIPE)
            for i in (range(int(sys.argv[4]), int(sys.argv[5])) if sys.argv[3:4] == ['part'] else range(int(DUR * 60))): p.stdin.write(cv2.resize(fr(i / 60), tuple(map(int, OS.split('x'))), interpolation=cv2.INTER_AREA).tobytes())
            p.stdin.close(); p.wait(); print('done', sys.argv[1])
