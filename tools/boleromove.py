# boleromove.py — ボレロの坂、動く試作（1/3 持ち主「ほい」＝1個から2個になる所を30秒）。静止画は bolerostill.py、土台は canonlongmove.py
#   列0＝小太鼓の2小節のリズム（濃い木）、列1＝5小節めに入る主題A。列は玉が入る所から始まる。のばす音は拍ごとの段に分け、沈む・光るのは鳴った最初の段だけ
#   使い方：boleromove.py o.mp4 / o.png 秒,秒 / o.wav   SEC S SPP FPS
import sys, os, math, subprocess, ctypes, time, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); E = lambda k, d: float(os.environ.get(k, d))
import canonsound as CS, boleroscore as BS
from PIL import Image
TH = 9.; Q = E('Q', 60 / 72); STR = 2.; VZ, VY = 2.25 * STR, 1.125 * STR; PH = .033; LW, RB = 2.97, .57; G = E('G', 18); 
SEC = E('SEC', 31.2); T0 = E('T0', 0); B0 = E('B0', -1.44); S0 = [0., 12.]   # 列ごとの入りの拍
lin = lambda c: np.where(np.asarray(c, float) <= .04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + .055) / 1.055) ** 2.4)
# ---- カメラ ----
S = E('S', 1); W, H = int(1280 * S), int(720 * S); FPS = int(E('FPS', 30)); az, el, D = math.radians(E('AZ', -35)), math.radians(E('EL', 36)), E('D', 22.7); FL = E('FL', 1600) * S; CX, CY = W * E('CXF', .45), H * E('CYF', .47)
back = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); fw = -back; rt = np.cross(fw, [0, 1., 0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); SLP = VY / VZ
xl = lambda a: LW * a; zb = lambda b: (b - B0) * VZ; yb_ = lambda b: -(b - B0) * VY
LASTB = 1e6; stop = lambda b: b; sm_ = lambda x: min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))
GR = lambda t: sm_((B0 + t / Q - 9) / 10)   # 2個めが入るころ、1拍ずつゆっくり引く
def focus(t): b = B0 + t / Q; return np.array([xl(.5 + .5 * GR(t)), yb_(b) + .5, zb(b)])
def camera(t): return focus(t) + back * (D + 3.2 * GR(t))
# ---- 板 ----
LA = [0, 1]; NL = 2; BX, LS, LN, BKS, IDS, SND = [], [0], [], [], [], []; BE = B0 + SEC / Q + 14; A_ = BS.themeA()
def grid(t, d):   # のばす音：拍の頭で段を分ける
    if d <= 1.51: return [(t, d, 1)]
    c = [t] + [k for k in range(math.ceil(t + .3), math.ceil(t + d)) if k < t + d - .2] + [t + d]; return [(a, b - a, i == 0) for i, (a, b) in enumerate(zip(c, c[1:]))]
MUS = [BS.snare(0, BE), [(t + 12, d, m) for t, d, m in A_ if t + 12 < BE]]
for a in LA:
    N = [(*g, m) for t, d, m in MUS[a] for g in grid(t, d)]; PB = 0 if a == 0 else PH; SND.append(np.array([n[2] for n in N], bool)); N = [(t, d, m) for t, d, _, m in N]; LN.append(tuple(np.array(v, float) for v in zip(*N)))
    Yp = [yb_(t) + (m - 71) * PB for t, d, m in N]; bk = [.6 if i == 0 else .28 if min(N[i][1], N[i - 1][1]) < .3 else max(.28, min(.5 * VZ * N[i][1], math.sqrt(2 * max(.05, Yp[i - 1] - Yp[i]) / G) * VZ / Q)) for i in range(len(N))] + [0.]; BKS.append(bk)
    for i_, (t, d, m) in enumerate(N):
        u = min(1, max(0, (m - 55) / 30)); c = np.array([.40, .245, .155]) if a == 0 else np.array([.66, .43, .26]) * (1 - u) + np.array([.95, .80, .56]) * u
        BX.append([xl(a) + .035, xl(a + 1) - .035, Yp[i_], zb(t) - bk[i_], zb(t + d) - bk[i_ + 1] - .025, *lin(c)]); IDS.append(int(round(t * 12) * 7 + a * 131) % 601)
    LS.append(len(BX))
BX = np.array(BX, np.float32); LS = np.array(LS, np.int32); NB = len(BX); assert all(BX[i + 1, 2] < BX[i, 2] for a in LA for i in range(LS[a], LS[a + 1] - 1)); SNDF = np.concatenate(SND); assert (BX[:, 4] > BX[:, 3] + .3).all()
def wav(p):   # 旋律と弦のはじく音はマリンバの板。小太鼓は自作の打音（皮の低い音＋響き線の短いざらつき）を、ごく小さく
    import wave; from scipy.signal import butter, sosfilt
    ev = [((t - B0) * Q, int(m), .62, .22, d * Q, .36, False) for t, d, m in MUS[1]]; SR = CS.SR
    for b in range(0, int(BE)):   # ヴィオラ・チェロのはじく音（総譜どおり：ド・ソ・ソ）
        ev += [((b - B0) * Q, m, .42, 0., Q, .15, True) for m in ([36 + 12] if b % 3 == 0 else [55] if b % 3 == 1 else [43])]
    CS.RING, CS.WET = E('RING', 2.1), E('WET', .26); N = SEC + 1.5; CS.render([e for e in ev if e[0] < N], N, p)
    w = wave.open(p, 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2) / 32768.; w.close(); dr = np.zeros((len(x), 2)); rg = np.random.default_rng(3); n = int(SR * .22); tt = np.arange(n) / SR
    for i, (t, d, m) in enumerate(MUS[0]):
        k = int((t - B0) * Q * SR)
        if k + n >= len(x): break
        v = (1. if t % 3 < .01 else .82 if d > .3 else .55) * (1 + .06 * rg.normal()); nz = sosfilt(butter(2, [900, 5200], 'band', fs=SR, output='sos'), rg.normal(0, 1, n)) * np.exp(-tt / .032) * .30; bd = np.sin(2 * np.pi * (182 * tt + 1.2 * (1 - np.exp(-tt / .012)))) * np.exp(-tt / .05) * .55 + np.sin(2 * np.pi * 331 * tt) * np.exp(-tt / .03) * .2
        h = (nz + bd) * (1 - np.exp(-tt / .0008)) * v; dr[k:k + n, 0] += h * .78; dr[k:k + n, 1] += h * .62
    dr = CS.hall(dr, .22); x = x + dr * E('SNARE', .16); x *= min(1, .9 / np.abs(x).max())
    with wave.open(p, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
    return 'rms', float(np.sqrt((x ** 2).mean())), 'drum rms', float(np.sqrt((dr ** 2).mean()) * E('SNARE', .16))
if sys.argv[1].endswith('.wav'): print(wav(sys.argv[1])); sys.exit()
# ---- 玉の道（240分の1拍の表） ----
RT_ = 360; PATH = []
def floor_(i, z, dy=None): B_ = BX[LS[i]:LS[i + 1]]; d = np.maximum(0, np.maximum(B_[:, 3] - z, z - B_[:, 4])); m = d < RB; return float((B_[m, 2] + (0 if dy is None else dy[LS[i]:LS[i + 1]][m]) + np.sqrt(RB ** 2 - d[m] ** 2)).max()) if m.any() else -1e9
for i, a in enumerate(LA):
    TT, DU, MI = LN[i]; s, e = S0[a], float(TT[-1] + DU[-1]); PB = 0 if a == 0 else PH
    if e <= s: PATH.append((s, e, np.zeros(1))); continue
    tt = s + np.arange(int((e - s) * RT_)) / RT_; Y = [yb_(t) + (m - 71) * PB + RB for t, m in zip(TT, MI)]; y = np.zeros(len(tt))
    for k in range(len(TT)):
        t1 = TT[k] + DU[k]; j = np.nonzero((tt >= TT[k] - 1e-9) & (tt < t1 - 1e-9))[0]; u = (tt[j] - TT[k]) / DU[k]; y0 = Y[k]; y1 = Y[k + 1] if k < len(TT) - 1 else y0 
        if len(j) == 0: continue
        ue = max(0., 1 - BKS[i][k + 1] / (VZ * DU[k])); hq = .26 * min(1.1, DU[k]) ** 1.5 * float(SND[i][k])
        if DU[k] < .3: y[j] = y0 * (1 - u) + y1 * u + .5 * G * (DU[k] * Q) ** 2 * u * (1 - u)   # 細かい音は、同じ重力のまま下りつづける
        elif ue >= 1: y[j] = y0
        elif ue > .2: w = np.maximum(0, (u - ue) / (1 - ue)); g = np.minimum(1, u / ue); y[j] = y0 + 2.4 * hq * g * (1 - g) + (y1 - y0) * w ** 2
        else: y[j] = y0 * (1 - u) + y1 * u + 4 * hq * u * (1 - u)
    PATH.append((s, e, np.maximum(y, [floor_(i, zb(t)) for t in tt])))
def dent(b):
    D_ = np.zeros(NB, np.float32)
    for i, a in enumerate(LA): TT, DU, _ = LN[i]; e = (b - TT) * Q; on = (e > 0) & (e < 1.8) & SND[i]; x = np.clip(e / .09, 0, 1); g = np.maximum(e - .09, 0) / .19; D_[LS[i]:LS[i + 1]] = -np.where(on, x * x * (3 - 2 * x) * (1 + g) * np.exp(-g), 0) * np.sqrt(np.minimum(1, DU)) * .13
    return D_
TTL = lambda i: False
def ball(i, b, dy):
    a = LA[i]; s, e, P = PATH[i]; x = xl(a + .5)
    if len(P) < 2: return None
    if b < s:
        if 0: return None
        q = (s - b) * Q; T_ = math.sqrt(2 * 19 / G)
        return None if q > T_ else (x, P[0] + 19 - .5 * G * (T_ - q) ** 2, zb(b), 1.)   # 画面の外からの自由落下
    if b >= LASTB and TTL(i): z = zb(stop(b)); return x, floor_(i, z, dy), z, 1.
    if b >= e - 1.5 / RT_:
        if e < 8 * (a + 3) - 1e-6: return None
        q = (b - e) * Q; return None if q > 1.6 else (x, P[-1] - .5 * G * max(0, q) ** 2, zb(b), 1.)   # 列の終わりの縁から、そのまま落ちる
    y = float(np.interp((b - s) * RT_, np.arange(len(P)), P)); TT, DU, _ = LN[i]; k = int(np.searchsorted(TT, b + 1e-9, 'right')) - 1; u = (b - TT[k]) / DU[k]; d1 = float(dy[LS[i] + k + 1]) if k < len(TT) - 1 else 0.
    return x, max(y + float(dy[LS[i] + k]) * (1 - u) + d1 * u, floor_(i, zb(b), dy)), zb(b), 1.
# ---- 光を焼きつける（見える板だけ、近さに合わせた細かさで） ----
OFF = float((BX[:, 2] + SLP * BX[:, 4]).max()) + .8   # 全曲で同じ値にする（区切って書き出しても、木の暗さが変わらないように）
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
for i in range(NL):   # 手前の面で次の板に隠れている所は光が0で焼ける。板が沈むと黒いすき間に見えるので、見えている一番下の色で埋める
    for b in range(LS[i], LS[i + 1] - 1):
        w, h, o = FI[b, 1]; T_ = TX[o:o + w * h].reshape(h, w, 9); k = int((BX[b, 2] - BX[b + 1, 2]) / FH[b, 1] * h) - 1; k = min(h - 1, max(0, k))
        if k < h - 1: T_[k + 1:] = T_[max(0, k - 2):k + 1].mean(0) * np.linspace(.9, .55, h - 1 - k)[:, None, None]
yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot((xx - W / 2) / (W * .56), (yy - H * .5) / (H * .72)); bg = np.zeros((H, W, 3), np.float32); HAZE = (lin(np.array([.17, .115, .08])) * (np.clip(1.08 - rr, 0, 1) ** 1.5)[..., None] * .35 + .0006).astype(np.float32)
POOL = (1.12 - .55 * np.clip(rr * 1.1, 0, 1.25) ** 2).clip(.15, 2)[..., None].astype(np.float32); DITH = (np.random.default_rng(1).random((H, W, 1)).astype(np.float32) - .5) / 255; WARM = np.array([.42, .36, .29]); _w = None
import trendkit as TK
from PIL import ImageDraw
_i = Image.new('L', (W, H), 0); _d = ImageDraw.Draw(_i)
for s_, yv, sz, v in (('Boléro', 606, 36, 240), ('ラヴェルのボレロ', 643, 18, 205), ('Maurice Ravel', 669, 18, 165)): _d.text((44 * S, yv * S), s_, font=TK.fnt(int(sz * S)), fill=v, anchor='lm')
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
        p = ball(i, b, dy); g = (b - LN[i][0]) * Q; lit[LS[i]:LS[i + 1]] = np.where((g >= 0) & (g < 1.4) & SND[i], np.exp(-np.maximum(g, 0) / .25), 0)[:, None] * WARM * .5
        if p: bl.append([*p[:3], RB, *WARM, p[3]])
    bl.sort(key=lambda p: -(np.array(p[:3]) - C) @ fw); A = np.array(bl or [[0] * 8], np.float32); SG = np.zeros((1, 2), np.int32); out = np.zeros((H, W, 3), np.float32); LIB.frame(*[ptr(a) for a in _w], ptr(bg), len(bl), ptr(A), 0, ptr(SG), ptr(lit), ctypes.c_float(.05), ptr(out))
    dz = np.where(_w[4] >= 0, (_w[2] - C.astype(np.float32)) @ fw.astype(np.float32), D * 1.6).astype(np.float32)
    for p in bl:   # 玉のある所は、玉の奥ゆきでピントを決める
        v = np.array(p[:3]) - C; w = v @ fw; cv2.circle(dz, (int(CX + FL * (v @ rt) / w), int(CY - FL * (v @ up) / w)), int(FL * RB / w + 2), float(w), -1)
    coc = cv2.GaussianBlur(np.clip((np.abs(dz - D) / np.maximum(dz, 1) - .12) * E('DOF', 11) * S, 0, 5 * S).astype(np.float32), (0, 0), 2 * S); lv = [0, 1.2 * S, 2.6 * S, 5 * S]; o2 = np.zeros_like(out)
    for i in range(4): o2 += (out if i == 0 else cv2.GaussianBlur(out, (0, 0), lv[i] * .6)) * np.interp(coc, lv, np.eye(4)[i]).astype(np.float32)[..., None]
    x = o2 * POOL * E('EXP', .62) + HAZE; x = x * (1 + x / 5.) / (1 + x * .62) * 1.05; x = np.clip(x, 0, 1); x = np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055); tt_ = b * Q; tt_ = t; x = x * sm(t / 1.2) * (1 - sm(((b - LASTB) * Q - 4.2) / 2.2)); a_ = sm((t - .6) / 1.2) * (1 - sm(((b - LASTB) * Q - 4.2) / 2.2)); x = x * (1 - TXT * a_) + TXT * a_ * np.array([.95, .90, .80], np.float32)   # 始めは闇から、題名は左下にずっと出しておく（1/2 持ち主「左下のキャプションずっと出してていい」）。終わりは玉が止まってから暗くなる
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
