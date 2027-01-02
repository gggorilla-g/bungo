# canonlongmove.py — カノン全曲の横長版、動く試作。静止画は canonlongstill.py
#   27列＝54小節を2小節ずつ、左から曲の順。列 a の玉は a 周めの頭に入り、同じ2小節を3回弾いて抜ける＝いつも3個＝原曲の3声部と同じ重なり
#   列は右へ1つ行くごとに坂の下へ1周ぶんずれている：次の玉は、走っている2個の真横に落ちてくる。3個はいつも横一列。カメラは右ななめ下へ一定の速さですべるだけで、追い直しや揺れがない
#   列は3回で終わり、玉は縁から落ちる。光は板ごとに焼きつけ（canonreal.c の bake / flow）
#   使い方：canonlongmove.py o.mp4 / o.png 秒,秒 / o.wav   FROM（始まりの周）SEC S（1＝1280x720）SPP FPS
import sys, os, math, subprocess, ctypes, time, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); E = lambda k, d: float(os.environ.get(k, d))
import canonfull as F, canonsound as CS
from PIL import Image
Q = E('Q', 1.5); STR = 2.; VZ, VY = 2.25 * STR, 1.125 * STR; PH = .033; LW, RB = 2.97, .57; G = E('G', 18); C27 = 27; TH = 7.   # VZ・VY＝1拍で進む・下がる量
FROM, SEC = E('FROM', 9.55), E('SEC', 15); T0 = E('T0', 0); B0 = FROM * 8; NOW = lambda t: (B0 + t / Q) / 8   # いまの周（1周＝2小節＝8拍）
ALL = F.notes(1.0); lin = lambda c: np.where(np.asarray(c, float) <= .04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + .055) / 1.055) ** 2.4)
def cut(q): b = 8. * q; return [(n[0] - b, min(n[1], b + 8 - n[0]), n[3]) for n in ALL if b - 1e-6 <= n[0] < b + 8 - 1e-6]
# ---- カメラ ----
S = E('S', 1); W, H = int(1280 * S), int(720 * S); FPS = int(E('FPS', 30)); az, el, D = math.radians(E('AZ', -35)), math.radians(E('EL', 36)), E('D', 22.7); FL = E('FL', 1600) * S; CX, CY = W * E('CXF', .45), H * E('CYF', .47)
back = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); fw = -back; rt = np.cross(fw, [0, 1., 0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); SLP = VY / VZ
xl = lambda a: LW * a; zb = lambda b: (b - B0) * VZ; yb_ = lambda b: -(b - B0) * VY
LASTB = 8. * (C27 + 2)   # 最後の玉が最後の板（レ）に着く拍。1/2 持ち主「つまり。の方でいい」＝ほかの玉は縁から落ちて消え、最後の1個だけが着地して終わる
def stop(b): x = (b - LASTB) * Q; return b if x <= 0 else LASTB + .75 * (1 - math.exp(-x / .75)) / Q   # 着いたあと、なめらかに止まる（玉もカメラも同じ）
def mid(n): return 0. if n <= .5 else (n - .5) ** 2 / 4 if n < 2.5 else n - 1.5 if n <= C27 - .5 else C27 - 1 - (C27 + 1.5 - n) ** 2 / 4 if n < C27 + 1.5 else C27 - 1.   # いま走っている玉の真ん中の列（始めと終わりは1個なので、そこへなめらかに寄る）
def focus(t): n = NOW(t); b = stop(n * 8); return np.array([xl(mid(n) + .5), yb_(b) + .5, zb(b)])
def camera(t): return focus(t) + back * D
# ---- 板 ----
n0, n1 = math.floor(NOW(T0)), NOW(T0 + SEC); LA = list(range(max(0, int(n0) - 6), min(C27, int(n1) + int(E('AHEAD', 9))))); NL = len(LA); BX, LS, LN, BKS, IDS = [], [0], [], [], []
for a in LA:
    N = [(8. * c + t, d, m) for c in range(int(n0) - 3, min(a + 3, int(n1) + 4)) for t, d, m in cut(a)]
    N = [(t, (N[i + 1][0] if i < len(N) - 1 else min(a + 3, int(n1) + 4) * 8.) - t, m) for i, (t, d, m) in enumerate(N)]   # 板は次の音までつなげる（小節をまたぐ音・休みで穴をあけない）
    if a == C27 - 1 and n1 > C27 + 1: N.append((LASTB, 6.5 / VZ, 74))
    LN.append(tuple(np.array(v) for v in zip(*N)) if N else (np.zeros(0),) * 3)
    # 1/2 持ち主「ちょっと重力強すぎるかな」→ 落ちる・段を下りる・消える、を全部同じ重力 G にそろえる（前は 42、段は決まった0.2秒で落としていたので深い段ほど急だった）。段の深さから落ちる秒数を出し、そのぶん手前で前の板を終わらせる
    Yp = [yb_(t) + (m - 71) * PH for t, d, m in N]; bk = [.6 if i == 0 else max(.28, min(.5 * VZ * N[i][1], math.sqrt(2 * max(.05, Yp[i - 1] - Yp[i]) / G) * VZ / Q)) for i in range(len(N))] + [0.]; BKS.append(bk)
    for i_, (t, d, m) in enumerate(N): u = min(1, max(0, (m - 59) / 24)); BX.append([xl(a) + .035, xl(a + 1) - .035, yb_(t) + (m - 71) * PH, zb(t) - bk[i_], zb(t + d) - bk[i_ + 1] - .025, *lin(np.array([.66, .43, .26]) * (1 - u) + np.array([.95, .80, .56]) * u)]); IDS.append(int(round(t * 8) * 7 + a * 131) % 601)
    LS.append(len(BX))
keepl = [i for i in range(NL) if LS[i + 1] > LS[i]]; LA = [LA[i] for i in keepl]; LN = [LN[i] for i in keepl]; BKS = [BKS[i] for i in keepl]; LS = [0] + [LS[i + 1] for i in keepl]; NL = len(LA)
BX = np.array(BX, np.float32); LS = np.array(LS, np.int32); NB = len(BX); SABI = {8, 9}
def events():
    ev = []; b1 = B0 + SEC / Q + 1
    for i, a in enumerate(LA):
        TT, DU, MI = LN[i]; lo, hi = (MI.min(), MI.max())
        for t, d, m in zip(TT, DU, MI):
            if not (8 * a - 1e-6 <= t and B0 - 1e-6 <= t < b1): continue
            g = (t / 8 - a); v = .70 - .20 * min(1, max(0, (g - .8) / .4)) * (0 if t >= LASTB - 8 else 1); bt = t % 8; v *= 1.06 if abs(bt) < .01 or abs(bt - 4) < .01 else 1. if abs(bt - round(bt)) < .01 else .91   # 入ったばかりの旋律を少し前に
            v *= (.94 + .12 * (m - lo) / max(1, hi - lo)) * (1. if d >= .9 else .92 if d >= .45 else .82 if d >= .2 else .74); ev.append(((t - B0) * Q, int(m), v, float(np.clip(.36 * (a - (t / 8 - 1.5)), -.6, .6)), float(d * Q if t < LASTB else 5.), .36, False))
    ev.sort(key=lambda e: -e[2]); keep = []; n_ = 0
    for e in ev: h = any(k[0] < e[0] + min(e[4], .5) - .01 and e[0] < k[0] + min(k[4], .5) - .01 and abs(k[1] - e[1]) % 12 in (1, 11) for k in keep); n_ += h; keep.append((e[0], e[1], e[2] * (.45 if h else 1), *e[3:]))
    for b in range(max(0, math.ceil(B0 - 1e-6)), min(int(LASTB), int(b1)) + 1): keep.append(((b - B0) * Q, [50, 45, 47, 42, 43, 38, 43, 45][b % 8], .60 if b % 4 == 0 else .52, 0., Q, .15, True))
    if b1 > LASTB: keep.append(((LASTB - B0) * Q, 38, .5, 0., 5., .15, True))
    print('音', len(keep), '小さくした音', n_); return keep
def wav(p): CS.RING, CS.WET = E('RING', 1.6), E('WET', .26); return CS.render(events(), SEC + 1.5, p)
if sys.argv[1].endswith('.wav'): print(wav(sys.argv[1])); sys.exit()
# ---- 玉の道（240分の1拍の表） ----
RT_ = 360; PATH = []
def floor_(i, z, dy=None): B_ = BX[LS[i]:LS[i + 1]]; d = np.maximum(0, np.maximum(B_[:, 3] - z, z - B_[:, 4])); m = d < RB; return float((B_[m, 2] + (0 if dy is None else dy[LS[i]:LS[i + 1]][m]) + np.sqrt(RB ** 2 - d[m] ** 2)).max()) if m.any() else -1e9
for i, a in enumerate(LA):
    TT, DU, MI = LN[i]; s, e = max(8. * a, float(TT[0])), 8. * (a + 3); e = min(e, float(TT[-1] + DU[-1])) if a < C27 - 1 or TT[-1] < LASTB - 1e-6 else float(TT[-1] + DU[-1])
    if e <= s: PATH.append((s, e, np.zeros(1))); continue
    tt = s + np.arange(int((e - s) * RT_)) / RT_; Y = [yb_(t) + (m - 71) * PH + RB for t, m in zip(TT, MI)]; y = np.zeros(len(tt))
    for k in range(len(TT)):
        t1 = TT[k] + DU[k]; j = np.nonzero((tt >= TT[k] - 1e-9) & (tt < t1 - 1e-9))[0]; u = (tt[j] - TT[k]) / DU[k]; y0 = Y[k]; y1 = Y[k + 1] if k < len(TT) - 1 else y0 
        if len(j) == 0: continue
        ue = max(0., 1 - BKS[i][k + 1] / (VZ * DU[k])); hq = .26 * min(1.1, DU[k]) ** 1.5
        if ue >= 1: y[j] = y0
        elif ue > .2: w = np.maximum(0, (u - ue) / (1 - ue)); g = np.minimum(1, u / ue); y[j] = y0 + 2.4 * hq * g * (1 - g) + (y1 - y0) * w ** 2
        else: y[j] = y0 * (1 - u) + y1 * u + 4 * hq * u * (1 - u)
    PATH.append((s, e, np.maximum(y, [floor_(i, zb(t)) for t in tt])))
def dent(b):
    D_ = np.zeros(NB, np.float32)
    for i, a in enumerate(LA): TT, DU, _ = LN[i]; e = (b - TT) * Q; on = (e > 0) & (e < 1.8) & (TT >= 8 * a - 1e-6); x = np.clip(e / .09, 0, 1); g = np.maximum(e - .09, 0) / .19; D_[LS[i]:LS[i + 1]] = -np.where(on, x * x * (3 - 2 * x) * (1 + g) * np.exp(-g), 0) * np.sqrt(np.minimum(1, DU)) * .13
    return D_
TTL = lambda i: LA[i] == C27 - 1 and LN[i][0][-1] > LASTB - 1e-6
def ball(i, b, dy):
    a = LA[i]; s, e, P = PATH[i]; x = xl(a + .5)
    if len(P) < 2: return None
    if b < s:
        if s > 8 * a + 1e-6: return None
        q = (s - b) * Q; T_ = math.sqrt(2 * 19 / G)
        return None if q > T_ else (x, P[0] + 19 - .5 * G * (T_ - q) ** 2, zb(b), 1.)   # 画面の外からの自由落下
    if b >= LASTB and TTL(i): z = zb(stop(b)); return x, floor_(i, z, dy), z, 1.
    if b >= e - 1.5 / RT_:
        if e < 8 * (a + 3) - 1e-6: return None
        q = (b - e) * Q; return None if q > 1.6 else (x, P[-1] - .5 * G * max(0, q) ** 2, zb(b), 1.)   # 列の終わりの縁から、そのまま落ちる
    y = float(np.interp((b - s) * RT_, np.arange(len(P)), P)); TT, DU, _ = LN[i]; k = int(np.searchsorted(TT, b + 1e-9, 'right')) - 1; u = (b - TT[k]) / DU[k]; d1 = float(dy[LS[i] + k + 1]) if k < len(TT) - 1 else 0.
    return x, max(y + float(dy[LS[i] + k]) * (1 - u) + d1 * u, floor_(i, zb(b), dy)), zb(b), 1.
# ---- 光を焼きつける（見える板だけ、近さに合わせた細かさで） ----
OFF = 3.64; assert float((BX[:, 2] + SLP * BX[:, 4]).max()) < OFF   # 全曲で同じ値にする（区切って書き出しても、木の暗さが変わらないように）
if 1: pass; so = f'/tmp/canonlm{os.getpid()}.so'; subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-w', os.path.join(HERE, 'canonreal.c'), '-o', so, '-lm']); LIB = ctypes.CDLL(so); os.remove(so); ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
C0 = camera(T0); PR = np.array([SLP, OFF, FL, CX, CY, *C0, *fw, *rt, *up, W, H, -.52, .80, .36, .17], np.float32); LIB.silver(1); LIB.brel(1); IDS = np.array(IDS, np.int32); LIB.idm(ptr(IDS)); LIB.setup(NL, ptr(LS), ptr(BX), ptr(PR)); BX0 = BX.copy()
near = np.full(NB, 1e9); cn = np.stack([np.stack([BX[:, x], BX[:, 2] - h, BX[:, z]], 1) for x in (0, 1) for z in (3, 4) for h in (0, 4)], 1)
for t in np.linspace(T0, T0 + SEC, 31 if SEC > 1 else 2):
    v = cn - camera(t); w = np.maximum(v @ fw, .5); px, py = CX + FL * (v @ rt) / w, CY - FL * (v @ up) / w; m = 60 * S; vis = (px.max(1) > -m) & (px.min(1) < W + m) & (py.max(1) > -m) & (py.min(1) < H + m); near = np.where(vis, np.minimum(near, w.min(1)), near)
FI, FH, off = np.zeros((NB, 4, 3), np.int32), np.zeros((NB, 4), np.float32), 0
for i in range(NL):
    for b in range(LS[i], LS[i + 1]):
        x0, x1, y, z0, z1 = BX[b, :5]; hf = TH if b == LS[i + 1] - 1 else float(y - BX[b + 1, 2]) + .5; dn = 0 if near[b] > 1e8 else min(75 * S, FL / near[b]) * E('DEN', .9)
        for f, (w, h, q) in enumerate(((x1 - x0, z1 - z0, dn), (x1 - x0, hf, dn), (z1 - z0, TH, 0), (z1 - z0, TH, dn * .7))): FI[b, f] = max(2, int(math.ceil(w * q))), max(2, int(math.ceil(h * q))), off; FH[b, f] = h; off += int(FI[b, f, 0] * FI[b, f, 1])
TX = np.zeros((off, 9), np.float32); _t = time.time(); LIB.bake(NB, ptr(FI), ptr(FH), int(E('SPP', 24)), ctypes.c_float(SLP), ptr((back * D).astype(np.float32)), ptr(TX)); print('板', NB, '見える', int((near < 1e8).sum()), '焼きつけ', round(off / 1e6, 1), '百万点', round(time.time() - _t, 1), '秒', flush=True)
yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot((xx - W / 2) / (W * .56), (yy - H * .5) / (H * .72)); bg = np.zeros((H, W, 3), np.float32); HAZE = (lin(np.array([.17, .115, .08])) * (np.clip(1.08 - rr, 0, 1) ** 1.5)[..., None] * .35 + .0006).astype(np.float32)
POOL = (1.12 - .55 * np.clip(rr * 1.1, 0, 1.25) ** 2).clip(.15, 2)[..., None].astype(np.float32); DITH = (np.random.default_rng(1).random((H, W, 1)).astype(np.float32) - .5) / 255; WARM = np.array([.42, .36, .29]); _w = None
import trendkit as TK
from PIL import ImageDraw
_i = Image.new('L', (W, H), 0); _d = ImageDraw.Draw(_i)
for s_, yv, sz, v in (('Canon in D', 578, 36, 240), ('パッヘルベルのカノン', 615, 18, 205), ('Kanon in D-Dur', 643, 18, 165), ('J. Pachelbel', 669, 18, 165)): _d.text((44 * S, yv * S), s_, font=TK.fnt(int(sz * S)), fill=v, anchor='lm')
TP = os.path.join(HERE, f'../assets/canonlong_txt_{W}.png')   # 手分けの機械には日本語の書体がないので、字はここで描いた絵を使う
if E('PART', 0): _i = Image.open(TP); assert _i.size == (W, H)
elif os.environ.get('SAVETXT'): _i.save(TP)
TXT = np.asarray(_i, np.float32)[..., None] / 255 * (1 - E('NOTXT', 0)); sm = lambda x: min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))
def frame(t):
    global _w
    if _w is None: _w = [np.zeros((H, W, 3), np.float32) for _ in range(4)] + [np.zeros((H, W), np.int32), np.zeros((H, W, 3), np.float32)]; cv2.setNumThreads(1)
    b = B0 + t / Q; C = camera(t); LIB.cam(ptr(C.astype(np.float32))); dy = dent(b); B1 = BX0.copy(); B1[:, 2] += dy; LIB.flow(ptr(B1), ptr(dy), ptr(FI), ptr(FH), ptr(TX), *[ptr(a) for a in _w])
    bl, lit = [], np.zeros((NB, 3), np.float32)
    for i, a in enumerate(LA):
        p = ball(i, b, dy); g = (b - LN[i][0]) * Q; lit[LS[i]:LS[i + 1]] = np.where((g >= 0) & (g < 1.4) & (LN[i][0] >= 8 * a - 1e-6), np.exp(-np.maximum(g, 0) / .25), 0)[:, None] * WARM * .5
        if p: bl.append([*p[:3], RB, *WARM, p[3]])
    bl.sort(key=lambda p: -(np.array(p[:3]) - C) @ fw); A = np.array(bl or [[0] * 8], np.float32); SG = np.zeros((1, 2), np.int32); out = np.zeros((H, W, 3), np.float32); LIB.frame(*[ptr(a) for a in _w], ptr(bg), len(bl), ptr(A), 0, ptr(SG), ptr(lit), ctypes.c_float(.05), ptr(out))
    dz = np.where(_w[4] >= 0, (_w[2] - C.astype(np.float32)) @ fw.astype(np.float32), D * 1.6).astype(np.float32)
    for p in bl:   # 玉のある所は、玉の奥ゆきでピントを決める
        v = np.array(p[:3]) - C; w = v @ fw; cv2.circle(dz, (int(CX + FL * (v @ rt) / w), int(CY - FL * (v @ up) / w)), int(FL * RB / w + 2), float(w), -1)
    coc = cv2.GaussianBlur(np.clip((np.abs(dz - D) / np.maximum(dz, 1) - .12) * E('DOF', 11) * S, 0, 5 * S).astype(np.float32), (0, 0), 2 * S); lv = [0, 1.2 * S, 2.6 * S, 5 * S]; o2 = np.zeros_like(out)
    for i in range(4): o2 += (out if i == 0 else cv2.GaussianBlur(out, (0, 0), lv[i] * .6)) * np.interp(coc, lv, np.eye(4)[i]).astype(np.float32)[..., None]
    x = o2 * POOL * E('EXP', .62) + HAZE; x = x * (1 + x / 5.) / (1 + x * .62) * 1.05; x = np.clip(x, 0, 1); x = np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055); tt_ = b * Q; x = x * sm((tt_ + 3) / 1.8) * (1 - sm(((b - LASTB) * Q - 4.2) / 2.2)); a_ = sm((tt_ + 2.2) / 1.2) * (1 - sm(((b - LASTB) * Q - 4.2) / 2.2)); x = x * (1 - TXT * a_) + TXT * a_ * np.array([.95, .90, .80], np.float32)   # 始めは闇から、題名は左下にずっと出しておく（1/2 持ち主「左下のキャプションずっと出してていい」）。終わりは玉が止まってから暗くなる
    return (np.clip(x + DITH, 0, 1) * 255 + .5).astype(np.uint8)
if __name__ == '__main__':
    o = sys.argv[1]
    if o.endswith('.png'): _t = time.time(); im = [frame(float(s)) for s in sys.argv[2].split(',')]; print('1コマ', round((time.time() - _t) / len(im), 2), '秒'); Image.fromarray(np.vstack([np.hstack(im[i:i + 2]) for i in range(0, len(im), 2)])).save(o); sys.exit()
    PT = E('PART', 0); wv = f'/tmp/canonlm{os.getpid()}.wav'; PT or print(wav(wv)); n = round(SEC * FPS); from multiprocessing import Pool   # PART=1：音なしの1区間（T0 秒から SEC 秒）
    if PT: ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', o], stdin=subprocess.PIPE)
    else: ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wv, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-t', str(SEC), '-af', f'afade=t=in:d=0.3,afade=t=out:st={SEC-.8}:d=0.8', o], stdin=subprocess.PIPE)
    def job(i): return frame(T0 + i / FPS).tobytes()
    _t = time.time()
    with Pool(int(E('J', 2))) as p:
        for k in p.imap(job, range(n), chunksize=4): ff.stdin.write(k)
    ff.stdin.close(); print('ffmpeg', ff.wait(), n, round(time.time() - _t), '秒'); PT or os.remove(wv)
