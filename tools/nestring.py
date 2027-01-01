# 空洞の輪が一節ごとに内側ぴったりまで大きくなる ×「山の魔王の宮殿にて」（1/1 持ち主「空洞の円で、一節ごとに内側ピッタリまで大きくなる」）
#   旋律の音が鳴るたびに輪が壁に当たり、同じ量だけ大きくなる。節の終わりの低い一打（ズン）で、いまの部屋にぴったりはまる。はまった輪の内側が次の部屋
#   輪の厚みは半径に比例。部屋は毎回 Q 倍に狭くなり、曲はその逆数だけ速くなる（146→484）
#   使い方（output/nestring で）：info / wav a.wav / still o.jpg t,t / part a b o.mp4（FULL=1 で 1080x1920）
import sys, math, os; sys.path.insert(0, '/home/claude/bungo/tools'); _a = sys.argv; sys.argv = ['x', 'B']
import numpy as np, cv2, subprocess, mking_mv as M, trendkit as TK; sys.argv = _a
from PIL import Image, ImageDraw
MS = M.MS; W, H = 1080, 1920; MB, MF = M.MB, M.MF; PH = list(M.PH) + [(M.MB, 83), (M.MB, 83)]; NK = 14;   # 1/1 持ち主「あと2つ増やそう」→ 最後に、もう1オクターブ上の主旋律を2回
ZP = 28;   # 1/1 持ち主「ちゃらららら(ブンウン)〜」→ 旋律の最後の音と同時に、輪がはまって低音が響く
Q_ = (146 / 484) ** (1 / 11); R = [456 * Q_ ** k for k in range(NK + 1)]; BP = [146 / Q_ ** k for k in range(NK)]; EK = [30 / b for b in BP]; CX, CY = 540., 985.; C = .92; B0 = .17 if os.environ.get('MODE', 'phys') != 'phys' else .085
T0 = .3; ST = [T0]
for e in EK: ST.append(ST[-1] + 32 * e)
tn = lambda k, o: ST[k] + o * EK[k]
# 1/1 持ち主「バウンドを不規則に」→「bで」：当たる時刻は音のまま、跳ねる向きを旋律で決める。音が上がると時計回り、下がると反時計回り、音の差（半音の数）が大きいほど遠くの壁へ飛ぶ。同じ音なら真向かい
MODE = os.environ.get('MODE', 'phys')   # reg＝一定の角度／mel＝旋律の上がり下がり／free＝音と関係なく重力で跳ねる
hop = lambda q: math.radians(180 if q == 0 else math.copysign(min(172, 50 + 17 * abs(q)), q))
HS = []; A = math.radians(62)   # HS[k] = [(時刻, 向き, 隙間, 音)]
for k, (m, b) in enumerate(PH):
    os_ = sorted(o for o, _ in m); d = dict(m); os_ = os_[:-1]; n = len(os_); L = []; rm = R[k] * (1 - B0)
    for i, o in enumerate(os_): L.append((tn(k, o), A, rm * (1 - i / n), b + d[o])); u = (os_[i + 1] if i + 1 < n else ZP) - o; A += hop((d[os_[i + 1]] if i + 1 < n else d[max(d)]) - d[o]) if MODE == 'mel' else 2 * math.asin(min(1, min(u, 2) * C / 2))
    HS.append(L)
# 1/1 持ち主「音楽にがちっと合わせないようにすると？」→「aにして」→「当たったら一音よ」：輪は不規則に跳ね、当たった瞬間に旋律の次の1音が鳴る。リズムのほうが輪の動きでゆれる
#   飛ぶ速さは、次の音までの長さ（楽譜）と節の速さで決まる。実際に着く時刻は飛ぶ距離しだい＝遠ければ遅れ、近ければ早まる。ドラムと回転も同じゆれに乗る（tn を実際の時刻に置きかえる）
def free(k, ta, a0):
    m, b = PH[k]; d = dict(m); os_ = sorted(d)[:-1]; n = len(os_); rm = R[k] * (1 - B0); t = ta; n_ = np.array([math.cos(a0), math.sin(a0)]); v = n_ * 1.; out = []
    for i, o in enumerate(os_):
        u_ = (os_[i + 1] if i + 1 < n else ZP) - o; h = rm * (1 - i / n); h2 = rm * (1 - (i + 1) / n) if i + 1 < n else h
        w = v - 2 * v.dot(n_) * n_; w = w / np.hypot(*w); tg = np.array([-n_[1], n_[0]]); c_ = -w.dot(n_)
        if c_ < .42: w = -n_ * .42 + tg * math.copysign(math.sqrt(1 - .42 ** 2), w.dot(tg))   # 壁をこするだけの当たり方は避ける
        V = 1.62 * h2 / (u_ * EK[k]); G = .30 * V * V / h2; v = w * V; p = n_ * h2; rec = lambda: out.append((t, math.atan2(n_[1], n_[0]), h, b + d[o], h2, p, v.copy(), G))
        if i + 1 == n:
            rec(); f = ((t + u_ * EK[k]) - ta) / (ZP * EK[k])   # 節の長さは楽譜どおりにそろえる（道すじは同じまま、全体を同じ割合で早める・遅らせる）
            return [(ta + (q[0] - ta) / f, *q[1:6], q[6] * f, q[7] * f * f) for q in out], ta + ZP * EK[k]
        x = 0.; dt = EK[k] / 2000
        while True:
            x += dt; q = p + v * x + np.array([0, .5 * G * x * x])
            if x > dt * 60 and np.hypot(*q) >= h2: break
        q_ = x / (u_ * EK[k]); f = q_ / math.exp(.28 * math.tanh(math.log(q_) / .28)); v = v * f; G *= f * f; x /= f; rec()   # ゆれは楽譜の長さの 0.76〜1.32 倍まで（道すじは同じまま速さだけ変える）
        t += x; v = v + np.array([0, G * x]); n_ = q / np.hypot(*q)
if MODE == 'free':
    HS = []; ST = [T0]; KX = []; a_ = math.radians(62)
    for k in range(NK):
        L, z_ = free(k, ST[k], a_); HS.append(L); ST.append(z_ + (32 - ZP) * EK[k]); KX.append((sorted(dict(PH[k][0]))[:-1] + [ZP, 32], [h[0] for h in L] + [z_, ST[-1]])); a_ = L[-1][1] + math.radians(137.5)
    tn = lambda k, o: float(np.interp(o, *KX[k]))
# 1/1 持ち主「なるべく物理で行きたい」「多少ずれたとしても」：重力は全編で1つ。跳ね返りは入った角度と同じ角度で、勢い（運動＋高さのエネルギー）は全編で一定。速さの付け直しも時刻の調整もしない
#   作りごとは「当たるたびに同じ倍率で大きくなる」だけ。部屋が狭くなると次の壁が近いので、曲はひとりでに速くなる
V0 = float(os.environ.get('V0', 2400)); GR = float(os.environ.get('GR', 6200)); E0 = .5 * V0 ** 2; PL = []; FN = []
# 1/1 持ち主「各フレーズの最後が詰まりすぎるので最後だけ大きくなるレベルを下げる」→ 終わりの GN 回は育つ割合を GS 倍に。残ったすき間 GE は、最後の音で壁に当たった瞬間に一気にふくらんで埋める
GE = float(os.environ.get('GE', .20)); GN = 5; GS = .7; FT = .11; GX = float(os.environ.get('GX', .10)); ge = lambda k: GE + GX * k / 11   # 1/1 持ち主「小さくなるにつれて詰まっていくのでそこだけ、ほんのちょっと」→ 内側の部屋ほど残すすき間を少し広く（最初の節は同じ）
#  # 1/1 持ち主「もう少し自然に。最後がジャンプしすぎ」→ すき間を .34 から .20 に、育ち方はなだらかに、ふくらむ時間も長めに
def phys(k, t0, dr):
    m, b = PH[k]; d = dict(m); os_ = sorted(d); n = len(os_); wt = np.cumsum([1.] * (n - 1 - GN) + [GS] * GN); bs = B0 * ((1 - ge(k)) / B0) ** (wt / wt[-1]); G = np.array([0, GR]); p = np.zeros(2); v = dr * V0; h = R[k] * (1 - B0); t = t0; PL.append((t0, v.copy(), h)); out = []
    for i in range(n):
        A2, B2 = .25 * GR ** 2, v[1] * GR   # |p+vx+Gx²/2| = h の、いちばん早い正の解
        co = [A2, B2, v.dot(v) + p[1] * GR, 2 * p.dot(v), p.dot(p) - h * h]; rt = [z.real for z in np.roots(co) if abs(z.imag) < 1e-7 and z.real > 1e-6]; x = min(rt); q = p + v * x + .5 * G * x * x; v = v + G * x; t += x; n_ = q / np.hypot(*q)
        if i == n - 1: FN.append((n_, 1 - ge(k))); return out, t, v / np.hypot(*v)
        h2 = R[k] * (1 - bs[i]); w = v - 2 * v.dot(n_) * n_; p = n_ * h2; v = w / np.hypot(*w) * math.sqrt(2 * (E0 + GR * p[1])); out.append((t, math.atan2(n_[1], n_[0]), h, b + d[os_[i]], h2, p, v.copy(), GR)); h = h2
if MODE == 'phys':
    HS = []; KX = []; t_ = 0.; dr = np.array([math.cos(math.radians(62)), math.sin(math.radians(62))])
    for k in range(NK):
        L, z_, dr = phys(k, t_, dr); HS.append(L); KX.append((sorted(dict(PH[k][0]))[:-1] + [ZP], [h[0] for h in L] + [z_])); t_ = z_
    T0 = HS[0][0][0]; ST = [L[0][0] for L in HS] + [t_ + .1]; tn = lambda k, o: float(np.interp(o, *KX[k])); HV = HS
ZT = [tn(k, ZP) for k in range(NK)]; BD = BP if MODE != 'phys' else [14 * 60 / (ZT[k] - ST[k]) for k in range(NK)]   # phys の BPM は、その節に実際にかかった時間から出した平均
TE = ZT[-1]; DUR = TE + 3.1 * 2 * EK[-1] * 2 + .25; NT = 36; TA = 2 * math.pi / NT; _sm = lambda u: (lambda w: w * w * (3 - 2 * w))(max(0., min(1., u)))
HV = HS
# 1/1 持ち主「もう少しドーパミンだしたい」→ 輪ごとに色が進む／はまると衝撃が内から外へ伝わる／輪が互い違いに1目盛りずつカチッと回る／バスドラムで全体が脈打つ
COL = [np.array(c, float) for c in ((14, 150, 92), (8, 150, 128), (14, 138, 176), (34, 108, 214), (78, 86, 232), (132, 74, 228), (190, 62, 196), (224, 58, 138), (236, 74, 84), (238, 118, 44), (236, 164, 34), (196, 190, 52), (60, 190, 110), (20, 176, 190), (62, 124, 236))]
def kt(k):   # バスドラムの時刻と強さ。phys では当たり4回に1回（近すぎるものは打たない）
    if MODE != 'phys': P_ = 1 if BP[k] < 180 else 2 if BP[k] < 360 else 4; return [(tn(k, 2 * q), 1. if q % P_ == 0 else .42) for q in range(14) if q % P_ == 0 or (k >= 8 and q % P_ == P_ // 2)]
    o = []
    for i, h in enumerate(HS[k]):
        if i % 4 == 0 and ZT[k] - h[0] > .13 and (not o or h[0] - o[-1][0] > .16): o.append((h[0], 1.))
    return o
KICK = [t for k in range(3, NK) for t, v in kt(k) if v == 1]
# 1/1 持ち主「円を時計回りとか反時計に回そうか」→ 1枚ごとに逆向きへ回り続ける。2拍で1目盛り（曲が速くなると回りも速くなる）＋はまるたびに1目盛りカチッと進む
LQ = 1.55; TL = 2 * LQ * 4 * EK[-1]   # 1/1 持ち主「余韻無くして」→ DUR は止まってから .25 秒
def beat(t):
    if MODE == 'phys' and t < TE: return float(np.interp(t, [T0] + ZT, [0] + [32 * i + ZP for i in range(NK)])) if t >= T0 else 0.
    return beat_(t)
def beat_(t):   # 曲の位置（八分音符の数）。最後にはまったあとは、だんだん止まる
    if t < T0: return (t - T0) / EK[0]
    if t >= TE:   # 1/1 持ち主「ほい」（案1）：回りが落ちていき、最後の1目盛りでカチッと止まる。全部の輪の継ぎ目が中心から外まで一直線にそろう
        y = min(t - TE, TL); x = LQ * (2 * y / TL - (y / TL) ** 2); y = t - TE - TL
        return 32 * (NK - 1) + ZP + 4 * (x + ((2 - LQ) * (1 - math.exp(-y / .05) * math.cos(y * 38)) if y > 0 else 0))
    k = min(NK - 1, int(np.searchsorted(ST, t, 'right')) - 1); return 32 * k + (float(np.interp(t, KX[k][1], KX[k][0])) if MODE == 'free' else (t - ST[k]) / EK[k])
def rot(j, t):
    f = 0.
    for i, v in enumerate(ZT):
        if i >= max(0, j - 1) and t >= v: y = t - v; f += 1 - math.exp(-y / .055) * math.cos(y * 34)
    return (1 if j % 2 else -1) * (f + (beat(t) - (beat(ZT[j - 1]) if j else 0)) / 4)
def wav(out):
    import kalimba as K, soundfile as sf; SR = K.SR; st = np.zeros((int(SR * (DUR + 1)), 2), np.float32)
    def put(t, m, v, g, mat, pan, i): x = K.knock(m, v, mat, i % 7); a = int(t * SR); k = min(len(x), len(st) - a); st[a:a + k] += x[:k, None] * g * np.array([1 - pan, pan]) * 1.4
    for k, (m, b) in enumerate(PH):
        c = min(1., k / 11)
        for i, (t, a, r_, n, *_) in enumerate(HS[k]): put(t, n, .5 + .4 * c, (.42 + .32 * c) * (1.15 if i % 4 == 0 else 1), 'iron', .5 + .2 * math.cos(a), i); (put(t, n + (12 if n < 84 and PH[k][1] < 83 else -12), .7, .05 + .05 * (k - 7), 'iron', .5 - .3 * math.cos(a), i + 3) if k >= 8 else None)
        for o in range(0, 28, 2):
            br, q = o // 8, o % 8; L = ([35, 42, 35, 42] if br < 3 else [38, 45, 38, 45]) if m is MB else ([42, 49, 42, 49] if br % 2 == 0 else [38, 46, 42, 49]); put(tn(k, o), L[q // 2] + 12, .6, .30 + .015 * k, 'ironlong', .5, o)
        lm = b + m[-1][1]; put(ZT[k], lm, .9, .46 + .20 * c, 'ironlong', .5, k); put(ZT[k], lm, .8, .30 + .2 * c, 'iron', .5, k)   # 最後の音は長く伸ばす
        b_ = 0 if m is MB else 7; put(ZT[k], 23 + b_, 1, .72 + .03 * k, 'ironlong', .5, k); put(ZT[k], 35 + b_, .9, .42 + .02 * k, 'ironlong', .5, k); put(ZT[k], 47 + b_, .9, .20, 'iron', .5, k)
    b_ = 0 if PH[-1][0] is MB else 7; put(TE + TL, 47 + b_, .9, .50, 'wood', .5, 1); put(TE + TL, 59 + b_, .9, .28, 'wood', .5, 2)   # 継ぎ目がそろうカチッ
    pk = np.abs(st).max(); tk = np.arange(int(.42 * SR)) / SR; kk = np.sin(2 * np.pi * (46 * tk + 105 * .032 * (1 - np.exp(-tk / .032)))) * np.exp(-tk / .13) * np.minimum(1, tk / .002) * np.minimum(1, (.42 - tk) / .05); kk = np.tanh(1.6 * kk) / np.tanh(1.6)
    for k in range(NK):
        a = int(ZT[k] * SR); st[a:a + len(kk)] += (kk * (.16 + .16 * k / 11) * pk)[:, None]
        if k >= 3:
            for t_, v in kt(k): a = int(t_ * SR); st[a:a + len(kk)] += (kk * v * (.09 + .19 * (k - 2) / 9) * pk)[:, None]
    x = K.room(st, .10, 1.0)[:int(SR * DUR)]; tt = np.arange(len(x)) / SR; x *= np.minimum(1, (DUR - tt) / .12)[:, None]; sf.write(out, x * (.89 / np.abs(x).max()), SR, subtype='PCM_24')
def ring(t):
    """いま弾んでいる輪：部屋の番号 k、中心、外の半径、当たってからの秒、回り"""
    k = int(np.searchsorted(ZT, t, 'right'))   # はまった輪の数＝いまの部屋
    if k >= NK: return k, None, 0, 0, 0
    L = HV[k]; i = int(np.searchsorted([h[0] for h in L], t, 'right')); rm = R[k] * (1 - B0); tz = ZT[k - 1] if k else 0.
    u_ = lambda a: np.array([math.cos(a), math.sin(a)])
    if MODE == 'phys' and i == 0: a = t - PL[k][0]; return k, PL[k][1] * a + np.array([0, .5 * GR * a * a]), max(2., R[k] * B0 * _sm(a / .10 + .25)), 9., 1.6
    if i == 0: f = (t - tz) / (L[0][0] - tz); g = _sm(f / .5); return k, u_(L[0][1]) * rm * f ** 1.3, max(2., R[k] * B0 * g), 9., 1.6
    if MODE in ('free', 'phys'):
        h = L[i - 1]; a = t - h[0]; e = math.exp(-a / .045); d_ = np.array([math.cos(h[1]), math.sin(h[1])]); q = h[5] + h[6] * a + np.array([0, .5 * h[7] * a * a]) + d_ * (h[2] - h[4]) * e; rr = h[4] + (h[2] - h[4]) * e
        if i == len(L) and MODE != 'phys': f = a / (ZT[k] - h[0]); q = q * (1 - f ** 2); rr *= 1 - f ** 2   # 最後の一打のあとは、中心へ寄ってはまる
        m = np.hypot(*q); return k, q * min(1, rr / max(m, 1e-6)), R[k] - rr, a, 1.6 * rr / rm
    h = L[i - 1]; t1, p1, r1 = (L[i][0], u_(L[i][1]), L[i][2]) if i < len(L) else (ZT[k], np.zeros(2), 0.); a = t - h[0]; f = a / (t1 - h[0]); g = 1 - math.exp(-a / .045); rr = h[2] + (r1 - h[2]) * g if i < len(L) else h[2] * (1 - f ** 2)
    return k, (u_(h[1]) + (p1 - u_(h[1])) * f) * rr, R[k] - rr, a, 1.6 * rr / rm
# 1/1 持ち主「はまる方の円をもうちょっとだけボヨンとさせたい」→ 当たった向きにつぶれ、伸び、揺れて戻る。壁より外へは出ず、壁に押しつけられた所は平たくなる
WA = .075; WW = 2 * math.pi * 6.5; WT = .11   # 1/1 持ち主「やりすぎたかも」→ .17/.15 から下げた
def wob(t, k):   # ゆがみ（向き2倍角の成分）と、壁へ押しこむずれ（外の半径に対する割合）
    dx = dy = 0.; of = np.zeros(2)
    for h in HV[k]:
        a = t - h[0]
        if 0 <= a < .9:
            A_ = WA * (.45 + .55 * h[2] / (R[k] * (1 - B0))); v = A_ * math.sin(WW * a) * math.exp(-a / WT); dx += v * math.cos(2 * h[1]); dy += v * math.sin(2 * h[1])
            if a < math.pi / WW: of += v * np.array([math.cos(h[1]), math.sin(h[1])])
    m = math.hypot(dx, dy); q = min(1., .24 / m) if m else 1.; return dx * q, dy * q, of
def soft(t, k, p, b, z):   # 半径 r・角度 q の点を、やわらかい輪の上の点に移す
    dx, dy, of = wob(t, k); lim = R[k] * z
    def f(r, q, o=0.):
        e = np.stack([np.cos(q), np.sin(q)], 1) * ((r + o) * (1 - dx * np.cos(2 * q) - dy * np.sin(2 * q)))[:, None] + (p + of * b) * z; n = np.hypot(e[:, 0], e[:, 1]); return e * np.minimum(1, (lim - (b * z - r)) / np.maximum(n, 1e-6))[:, None]
    return f
def zoom(t):   # 部屋が狭くなる分の半分弱だけ、ズンのたびに寄る
    z = 0.
    for v in ZT[:-1]: z += _sm((t - v) / .45)
    return 1.   # 1/1 持ち主「全体がズームされると何が起こってるのかわかりにくい」→ カメラは固定
QA = np.linspace(0, 2 * np.pi, 97)[:-1]
yg, xg = np.mgrid[0:H, 0:W].astype(np.float32); hv = np.array([-.55, -.83]); EDGE = np.linspace(-.47, .47, 5) * TA; G_TOP = np.clip((np.arange(H) - 250) / 210, 0, 1)[:, None, None].astype(np.float32) * 0 + 1
def tiles(im, g, c0, Ro, Ri, sp, base, lit, glow, psh, hc, wf=None):
    """板に分かれた輪。外側ほど明るいふち"""
    bw = max(2., (Ro - Ri) * .10)
    for k in range(NT):
        th = k * TA + sp; q = th + EDGE; o = psh[k]; cs, sn = np.cos(q), np.sin(q); f = glow[k]; l = lit[k]; arc = (lambda r: np.stack([cs * (r + o), sn * (r + o)], 1) + c0) if wf is None else (lambda r: wf(r, q) + c0)
        sh = .62 + .40 * max(0, -(math.cos(th) * hv[0] + math.sin(th) * hv[1])); c = base * sh * (1 - .6 * l) + hc * .62 * l * sh; hi = hc * 1.08 * min(1, f * 1.6) + np.array([120, 112, 104.]) * max(0, f - .42) * 1.7; P = np.concatenate([arc(Ro), arc(Ri)[::-1]])
        if P[:, 1].min() > H + 5 or P[:, 1].max() < -5 or P[:, 0].min() > W + 5 or P[:, 0].max() < -5: continue
        MS.poly(im, P, c * (1 - .6 * f) + hi); MS.poly(im, np.concatenate([arc(Ri + bw), arc(Ri)[::-1]]), c * 1.55 * (1 - .5 * f) + hi * 1.1); MS.poly(im, np.concatenate([arc(Ro), arc(Ro - bw)[::-1]]), c * .62 * (1 - .5 * f) + hi * .8)
        if f > .03: MS.poly(g, P, hi * .75)
BASE = [np.array([46, 62, 62.]) * (1.18 if j % 2 else .92) for j in range(NK + 2)]; ZR = np.zeros(NT)
def frame(t):
    bd = 1.;   # 1/1 持ち主「FOしなくていい」→ 完成した形のまま終わる
    im = np.zeros((H, W, 3), np.float32) + np.array([15, 19, 26], np.float32) * bd; g = np.zeros_like(im); k, p, b, a_, sp = ring(t); z = 1 + (.5 + .5 * min(1, k / 11)) * .014 * sum(math.exp(-(t - v) / .09) for v in KICK if 0 <= t - v < .5) * (t < TE); c0 = np.array([CX, CY]); pr = min(1, k / 11); fin = t - TE
    cv2.circle(im, (int(CX * 16), int(CY * 16)), int(R[min(k, NK) - (1 if MODE == 'phys' and k and t - ZT[k - 1] < FT else 0)] * z * 16), (9. * bd, 12. * bd, 16. * bd), -1, cv2.LINE_AA, 4)
    for j in range(0, k + 1):   # j=0 は始めからある外の輪。j≥1 は j 回目にはまった輪。次の部屋 j の壁になる
        sk = 0.
        for i, v in enumerate(ZT):   # はまった衝撃が内から外へ
            y = t - v - .034 * (i + 1 - j)
            if 0 <= y < .7 and j <= i + 1: sk += (.030 + .022 * i / 11) * ((1.2 * math.exp(-y / .13)) if j == i + 1 else math.exp(-y / .12)) * math.sin(y * 30)   # はまった輪そのものは、ひとまわり大きく弾む
        Ri = R[j] * (z + sk); Ro = Ri / Q_; fa = rot(j, t); cj = c0; y = t - ZT[j - 1] if j else 9.
        if MODE == 'phys' and y < FT: nn, bf = FN[j - 1]; Rw = R[j - 1] * z; u = y / FT; Ro = Rw * (bf + (1 - bf) * (1 - (1 - u) ** 2)); Ri = Ro * Q_; cj = c0 + nn * (Rw - Ro)   # 壁に当たった所から、ひと息にふくらんではまる
        lit, glow, psh = np.zeros(NT), np.zeros(NT), np.zeros(NT)
        if Ri * .7 > 1400: continue
        if j < NK:
            for t_, a, *_ in HV[j]:
                if t_ > t: break
                e = t - t_; i0 = int(round(a / TA - rot(j, t_))) % NT; lit[i0] = min(1, lit[i0] * .9 + .55)
                if e < .9:
                    for d in range(0, 4 + int(3 * pr)):
                        y = e - .03 * d
                        if y < 0: break
                        v = .9 * .66 ** d * math.exp(-y / (.20 if d == 0 else .10))
                        for s in ((1, -1) if d else (1,)): q = (i0 + s * d) % NT; glow[q] = max(glow[q], v)
                    psh[i0] += 11 * math.exp(-e / .09) * math.sin(e * 46)
        for i, v in enumerate(ZT):   # ズン：はまった輪から外へ光が広がる（衝撃と同じ速さ）
            y = t - v - .034 * (i + 1 - j) if j <= i + 1 else -1.   # 1/1 持ち主「外内じゃなくて内外ならフィット感がよりでる」
            if 0 <= y < 1.2 and j <= i + 1: glow = np.maximum(glow, (.40 + .20 * i / 11) * math.exp(-y / .15) * (1. if j > i - 5 else .5))
        dm = 1.; tiles(im, g, cj, Ro - 1.5, Ri + 1.5, fa * TA, (BASE[j] * .55 + COL[j] * .30) * dm * (1. if j == k else .72), lit * dm * (1. if j == k else .78), glow, psh, COL[j])
    if p is not None and b > 3:
        for j in range(7, 0, -1):   # 残像
            tt = t - j * .012
            if tt > (ZT[k - 1] if k else 0) + .02: k2, p2, b2, _, _ = ring(tt); cv2.polylines(im, [((soft(tt, k, p2, b2, z)(b2 * z, QA) + c0) * 16).astype(np.int32)], True, tuple(float(v) for v in COL[k + 1] * .55 * (1 - j / 8) + [9, 12, 16]), 2, cv2.LINE_AA, 4)
        gl = np.full(NT, .42 * math.exp(-a_ / .10) if a_ < 1 else 0.); tiles(im, g, c0, b * z - 1.5, b * Q_ * z + 1.5, sp, COL[k + 1] * .72 + 34, ZR, gl, ZR, COL[k + 1], soft(t, k, p, b, z))
    im = M.finish(im * G_TOP, g * G_TOP * .8); Q = Image.fromarray(im.astype(np.uint8)).convert('RGBA'); O = Image.new('RGBA', Q.size); dr = ImageDraw.Draw(O); fo = 1; w = lambda v: (250, 244, 232, int(v * fo)); bp = BD[min(k, NK - 1)]
    for y_, tx, sz, b_, v in ((142, "In the Hall of the Mountain King", 36, 1, 225), (188, "山の魔王の宮殿にて", 32, 1, 215), (228, "Edvard Grieg   ·   In der Halle des Bergkönigs", 23, 0, 165), (300, f"{bp:.0f} BPM", 56, 1, 240)): dr.text((W / 2, y_), tx, font=TK.fnt(sz) if b_ else TK.fnt(sz, False), fill=w(v), anchor='mm')
    for j in range(NK): px = W / 2 + (j - (NK - 1) / 2) * 26; dr.ellipse((px - 6, 347, px + 6, 359), outline=tuple(int(min(255, v * 1.05 + 40)) for v in COL[j + 1]) + (int(240 * fo),) if j < k else (250, 244, 232, int(90 * fo)), width=3 if j < k else 2)
    return np.asarray(Image.alpha_composite(Q, O).convert('RGB'))
if __name__ == '__main__':
    OS, CRF = ('1080x1920', '16') if os.environ.get('FULL') else ('720x1280', '20'); c = sys.argv[1]
    if c == 'info': print('TE', round(TE, 2), 'DUR', round(DUR, 2), 'frames', int(DUR * 60), [round(v) for v in BD]); print('R', [round(v) for v in R]); print('ZT', [round(v, 2) for v in ZT])
    elif c == 'wav': wav(sys.argv[2])
    elif c == 'still': cv2.imwrite(sys.argv[2], np.concatenate([cv2.resize(frame(float(v)), (432, 768), interpolation=cv2.INTER_AREA) for v in sys.argv[3].split(',')], 1)[..., ::-1], [1, 92])
    else:
        q = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', OS, '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', CRF, '-pix_fmt', 'yuv420p', sys.argv[4]], stdin=subprocess.PIPE)
        for i in range(int(sys.argv[2]), min(int(DUR * 60), int(sys.argv[3]))): q.stdin.write(cv2.resize(frame(i / 60), tuple(map(int, OS.split('x'))), interpolation=cv2.INTER_AREA).tobytes())
        q.stdin.close(); q.wait(); print('done')
