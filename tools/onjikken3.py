# onjikken3.py — 「音楽実験室」試作3：1つのきまりだけで積み上がる（16:9・108秒・ループ・文字なし）
#   持ち主 12/23「恣意的になりすぎたくない。ハンスジマーになりたい」
#   きまり（これだけ）：n番目の玉は 12秒で n 周する。大きさは 1/n。前の玉の上に乗る。12秒ごとに次の玉が1つ育つ
#   そこから勝手に出てくること：
#     ・先端の高さ −Σ sin(nθ)/n は、玉が増えるほど「ゆっくり上がって一気に落ちる」のこぎりの形へ近づく
#     ・先端の高さをそのまま弦の大きさと明るさに使う → 12秒かけて盛り上がり、落ちる瞬間に低い一撃
#     ・縦線は、8個の腕がまっすぐ伸びたときにちょうど届く距離に置く（届くのは8個めが育ちきった96秒だけ）
#     ・8番目の玉は和音の変わり目（1.5秒）と同じ速さになる
#   音：弦・オルガン・低音・残響をここで合成（サンプルは使わない）。旋律はカノンの8音で、2声めと3声めは和音2つずつ遅れて追いかける
#   python3 tools/onjikken3.py [stills|audio|all]
import math, os, sys, subprocess
import numpy as np, cv2
from PIL import Image
from scipy.signal import butter, sosfilt, fftconvolve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import onjikken as O
T, K, S, SR, W, H, FPS = O.T, O.K, O.S, O.SR, O.W, O.H, O.FPS; poly, ring, mix = O.poly, O.ring, O.mix
CYC, NV = 12.0, 8; PEAK = CYC * NV; DUR = PEAK + CYC; CHL = CYC / 8; NF = int(DUR * FPS); N = np.arange(1, NV + 1); COL = [O.hexc(NV - 1 - i) for i in range(NV)]; SPB = [T.sprite(c, 40) for c in COL]
def sst(a, b, x): u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def grow(i, t):
    """玉 i の育ちぐあい。i番目の周の間に0から1へ。96秒のあと、先端の玉から順にたたむ"""
    t = np.asarray(t, float) % DUR
    if i == 0: return np.ones_like(t)
    a = sst((i - .0) * CYC, (i + 1) * CYC, t); b = PEAK + .6 + (NV - 1 - i) * 1.05; return a * (1 - sst(b, b + 3.6, t))
def tip(t): t = np.asarray(t, float); return -sum(grow(i, t) * np.sin(2 * math.pi * (i + 1) * t / CYC) / (i + 1) for i in range(NV))
def live(i, te): u = (te + 1e-6) % DUR; return i == 0 or (i * CYC + .5 < u <= PEAK + .1)
EV = sorted((k * CYC / (i + 1), i) for i in range(NV) for k in range(int(DUR / CYC) * (i + 1)) if live(i, k * CYC / (i + 1)))

# ---------- 音 ----------
MEL = [66, 64, 62, 61, 59, 57, 59, 61]; hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def saw_ens(m, n, rng, k=5, cents=9):
    """弦の集まり：少しずつ高さのちがう、のこぎり波（折り返しの出ない倍音まで）"""
    t = np.arange(n) / SR; L = np.zeros(n, np.float32); R_ = np.zeros(n, np.float32); f0 = hz(m); P = int(min(60, 9000 / f0)); tb = np.linspace(0, 1, 2049); w = sum(np.sin(2 * np.pi * p * tb) / p for p in range(1, P + 1))
    for q in range(k):
        f = f0 * 2 ** (cents * (q - (k - 1) / 2) / ((k - 1) / 2) / 1200); vib = .0016 * np.sin(2 * np.pi * (4.6 + .35 * q) * t + rng.uniform(0, 6.28)); ph = (np.cumsum(f * (1 + vib)) / SR + rng.uniform()) % 1; x = np.interp(ph, tb, w).astype(np.float32); p = (q + .5) / k; L += x * math.cos(p * math.pi / 2); R_ += x * math.sin(p * math.pi / 2)
    return np.stack([L, R_], -1) / k
def audio(path):
    TOT = 2 * DUR + 6; n = int(TOT * SR); tt = np.arange(n) / SR; rng = np.random.default_rng(8); td = tt[::480]; g = np.interp(tt, td, np.clip(tip(td) / 1.85, -1, 1)) * .5 + .5; m_ = np.interp(tt, td, sum(grow(i, td) for i in range(NV))) / NV   # g＝先端の高さ、m_＝育った玉の数
    STR, ORG, LOW, HIT = (np.zeros((n, 2), np.float32) for _ in range(4)); ch = [(r, th, f5) for r, th, f5 in (K.CANON[c] for c in range(8))]
    def env(L, a, r): e = np.ones(L); A, B = int(a * SR), int(r * SR); e[:A] = np.sin(np.linspace(0, np.pi / 2, A)) ** 2; e[-B:] *= np.cos(np.linspace(0, np.pi / 2, B)) ** 2; return e[:, None].astype(np.float32)
    def add(bus, x, t, k): i0 = int(t * SR); q = min(len(x), n - i0); q > 0 and bus.__setitem__(slice(i0, i0 + q), bus[i0:i0 + q] + x[:q] * k)
    for q in range(int(TOT / CHL)):
        t = q * CHL; c = q % 8; u = t % DUR; cyc = int(u // CYC); r, th, f5 = ch[c]; r0 = r
        while r0 > 45: r0 -= 12
        while r0 < 34: r0 += 12
        Ls = int((CHL + .55) * SR); e = env(Ls, .30, .55); peak = 1.0
        sz = lambda i: float(grow(i, u + .4))                                 # 玉が育つのに合わせて声部が増える
        for m, k in ((r0, .9), (r0 + 12, .8 * sz(1)), (r0 + 12 + (f5 - r) % 12, .55 * sz(2)), (r0 + 24, .5 * sz(3)), (r0 + 24 + (th - r) % 12, .42 * sz(4))):
            if k > .02: add(STR, saw_ens(m, Ls, rng) * e, t, k * .5)
        for j, (d, oc, i) in enumerate(((0, 0, 1), (2, 12, 4), (4, 24, 6))):   # カノン：同じ8音を和音2つずつ遅れて
            k = sz(i) * (.75, .55, .42)[j]
            if k > .02: add(STR, saw_ens(MEL[(q - d) % 8] + oc, Ls, rng, 5, 7) * e, t, k)
        to = np.arange(Ls) / SR                                               # オルガン：正弦波の重ね。はじめから鳴る
        for m, k in ((r0 + 12, .5), (r0 + 24, .34), (r0 + 24 + (f5 - r) % 12, .24), (r0 + 36 + (th - r) % 12, .15), (MEL[c] + 12, .30)):
            x = sum(a * np.sin(2 * np.pi * hz(m) * h * to + rng.uniform(0, 6.28)) for h, a in ((1, 1), (2, .34), (3, .16), (4, .10))); add(ORG, np.stack([x, x], -1).astype(np.float32) * e, t, k * .30)
        x = np.sin(2 * np.pi * hz(r0) * to) + .35 * np.sin(4 * np.pi * hz(r0) * to); add(LOW, np.stack([x, x], -1).astype(np.float32) * e, t, .5)
    for q in range(int(TOT / CYC) + 1):                                       # 落ちる瞬間の低い一撃（育った玉の数だけ強い）
        t = q * CYC; u = t % DUR; k = float(sum(grow(i, max(0, (u - .01) % DUR)) for i in range(NV)) / NV) if q else 0
        if k < .1: continue
        L = int(4.5 * SR); to = np.arange(L) / SR; f = 38 + 46 * np.exp(-to / .055); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-to / (.5 + 1.1 * k)); nz = rng.normal(0, 1, L) * np.exp(-to / .05); nz = sosfilt(butter(2, 900, fs=SR, output="sos"), nz); add(HIT, np.stack([x + .35 * nz] * 2, -1).astype(np.float32), t, 1.15 * k ** 1.3)
        br = sum(saw_ens(m, L, rng, 5, 14) for m in (26, 38, 45)) * (np.exp(-to / (.35 + 1.0 * k)) * (1 - np.exp(-to / .012)))[:, None]; add(HIT, sosfilt(butter(2, 260 + 1500 * k, fs=SR, output="sos"), br, axis=0).astype(np.float32), t, .55 * k ** 1.4)
    fc = 260 * 2 ** (1.0 + 4.3 * g * (.25 + .75 * m_)); F_ = [220, 480, 1050, 2300, 5000, 10000]; pos = np.clip(np.interp(np.log(fc), np.log(F_), np.arange(6)), 0, 5); out = np.zeros_like(STR)   # 先端が高いほど明るい
    for j, f in enumerate(F_): out += sosfilt(butter(2, f, fs=SR, output="sos"), STR, axis=0).astype(np.float32) * np.clip(1 - np.abs(pos - j), 0, 1)[:, None].astype(np.float32)
    lev = (.16 + .84 * g ** 1.5) * (.35 + .65 * m_); dry = (out * 1.25 + .9 * sosfilt(butter(1, 700, "high", fs=SR, output="sos"), out, axis=0).astype(np.float32) * 2.2) * lev[:, None] + ORG * (.55 + .45 * g)[:, None] * (.75 + .25 * m_)[:, None] + LOW * (.24 + .34 * m_ * g)[:, None] + HIT
    a = T.Audio(TOT, max_same=6, window=.012)                                  # 玉が1周した音（右端を通る瞬間）
    for q in range(2):
        for t, i in EV: c = int((t + 1e-6) // CHL) % 8; to = K.canon_tones(c, 50, 100); a.note(q * DUR + t, to[min(i, len(to) - 1)], vel=.62 + .2 * (i == 0), pan=.5 + .35 * (-1) ** i * i / NV, mat="hollow" if i < 3 else "wood")
    a.write(path + ".n.wav", room=(.05, .6), under=np.zeros(n, np.float32)); rd = lambda p: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
    nt = rd(path + ".n.wav")[:n]; nt = np.pad(nt, ((0, n - len(nt)), (0, 0))); nt = nt / np.abs(nt).max(); dry = dry / np.percentile(np.abs(dry), 99.9)
    dry = dry + nt * .30; IR = rng.normal(0, 1, (int(4.2 * SR), 2)) * np.exp(-np.arange(int(4.2 * SR)) / SR / .95)[:, None]; IR = sosfilt(butter(1, [180, 4200], "band", fs=SR, output="sos"), IR, axis=0); IR /= np.sqrt((IR ** 2).sum(0)); wet = np.stack([fftconvolve(dry[:, q], IR[:, q])[:n] for q in range(2)], -1)
    y = (dry + .42 * np.roll(wet, int(.025 * SR), 0))[int(DUR * SR):int(2 * DUR * SR)]; y = sosfilt(butter(2, 28, "high", fs=SR, output="sos"), np.concatenate([y, y]), axis=0)[len(y):]
    y.astype(np.float32).tofile(path + ".f32"); src = ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32"]; q = subprocess.run(["ffmpeg", *src, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; I = float(q.split("Integrated loudness:")[1].split("I:")[1].split("LUFS")[0])
    z = y * 10 ** ((-15.0 - I) / 20); print("山（おさえる前）", round(float(np.abs(z).max()), 2)); z = np.where(np.abs(z) > .6, np.sign(z) * (.6 + .24 * np.tanh((np.abs(z) - .6) / .24)), z); z.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", *src, path], check=True)

# ---------- 絵 ----------
ZK, ZP = .42, (150, 210); R1 = 134.0; REACH = R1 * float((1 / N).sum()); CX0, X00, AX0 = 392, 392 + REACH, 400; VX = 82.0; LY = lambda i: 772 + 34 * i; BG = None
def frame(fi):
    global BG
    if BG is None: BG = O.mkbg()
    t = (fi / FPS) % DUR; G = np.array([float(grow(i, t)) for i in range(NV)]); g = float(np.clip(tip(t) / 1.85, -1, 1)) * .5 + .5; m_ = G.sum() / NV; im = BG if False else cv2.convertScaleAbs(BG, alpha=1 + .55 * g * m_)
    z = 1 + ZK * (1 - S(0, PEAK - 6, t) + S(PEAK + 1, DUR, t)); cx, ax = CX0 + (z - 1) * ZP[0], AX0 + (z - 1) * ZP[1]; x0 = cx + REACH * z; r = R1 * z / N; w = 2 * math.pi * N / CYC; ly = lambda i: ax + (LY(i) - AX0) * z
    C, Q = [], []; c = np.array([cx, ax])
    for i in range(NV): a = w[i] * t; u = np.array([math.cos(a), math.sin(a)]); C.append(c.copy()); c = c + u * r[i] * G[i]; Q.append(c.copy())
    tt = np.linspace(t - CYC * .985, t, 900); P = np.zeros((900, 2)) + [cx, ax]                     # 先端の道すじ
    for i in range(NV): P[:, 0] += G[i] * r[i] * np.cos(w[i] * tt); P[:, 1] += G[i] * r[i] * np.sin(w[i] * tt)
    for q in range(0, 900, 30): poly(im, P[q:q + 31], mix((238, 226, 204), .08 + .62 * (q / 900) ** 1.6), 3)
    for i in range(NV):
        if G[i] < .02: continue
        an = np.linspace(0, 2 * math.pi, 140); poly(im, np.stack([C[i][0] + r[i] * G[i] * np.cos(an), C[i][1] + r[i] * G[i] * np.sin(an)], -1), mix(COL[i], .42 * G[i]), 2); poly(im, np.array([C[i], Q[i]]), mix(COL[i], .75 * G[i]), 3)
    xs = np.arange(0, W - x0 + 30, 2.0); ts = t + xs / (VX * z); base = np.zeros(len(xs)); L = max(np.nonzero(G > .02)[0])
    for i in range(NV):                                                       # 1個ずつ足していった波。いちばん上が全部の和
        if G[i] < .02 and i: continue
        base = base + G[i] * r[i] * np.sin(w[i] * ts); q = np.stack([x0 + xs, ax + base], -1)
        if i < L: poly(im, q, mix(COL[i], .22 + .20 * (1 - G[min(NV - 1, i + 1)])), 2)
    al = 1 - np.clip((x0 + xs - W + 420) / 420, 0, 1) * .5
    for a in range(0, len(xs) - 1, 60): poly(im, np.stack([x0 + xs, ax + base], -1)[a:a + 61], mix((255, 236, 214), al[a]), 4)
    d = t % CYC; k = float(sum(grow(i, max(0, t - d - .01)) for i in range(NV)) / NV) if t > 1 else 0; h = math.exp(-d / .55) * k     # 一撃：縦線が光る
    poly(im, np.array([[x0, ax - 268 * z], [x0, ly(NV - 1) + 24 * z]]), mix((255, 240, 220), .42 + .58 * h), 2 + int(round(5 * h)))
    poly(im, np.array([Q[-1], [x0, Q[-1][1]]]), mix((255, 236, 214), .55), 2)
    for i in range(NV):                                                       # 譜面
        y = ly(i); vis = float(max(grow(i, t), 0))
        if vis < .02 or y > H + 30: continue
        poly(im, np.array([[x0 - 84, y], [W + 10, y]]), mix((150, 142, 134), .36 * vis), 1); p = CYC / (i + 1)
        for q in range(int(math.floor((t - .9) / p)), int((t + (W - x0) / (VX * z)) / p) + 1):
            te = q * p; x = x0 + (te - t) * VX * z
            if not live(i, te) or x < x0 - 80: continue
            b = (.80 if x > x0 else 1) * max(0, 1 - max(0, x0 - x) / 78) * vis ** .5 * (1 - S(W - 180, W + 10, x)); e = math.exp(-(t - te) / .18) if te <= t else 0
            if b > .02: cv2.circle(im, (int(x * 16), int(y * 16)), int((8 + 5 * e) * z ** .5 * 16), mix(COL[i], b), -1, cv2.LINE_AA, 4)
    for i in range(NV):
        if G[i] < .05: continue
        q = t % (CYC / (i + 1)); e = math.exp(-q / .2) if live(i, t - q) else 0
        if e > .04: ring(im, Q[i], (13 + 24 * (1 - e)) * z ** .5, mix(COL[i], e * G[i]), 2)
        O.SPB[i] = SPB[i]; O.ball(im, i, Q[i][0], Q[i][1], (19 / (i + 1) ** .32) * z ** .6 * (1 + .14 * e) * G[i] ** .5)
    return im
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_onjikken3"; os.makedirs(BD, exist_ok=True); print("発音", len(EV))
    if cmd in ("audio", "all"): audio(f"{BD}/a.wav")
    if cmd == "stills":
        import time
        for n, t in enumerate((3, 11.5, 22, 34, 47, 59.6, 71, 83.4, 94, 95.95, 96.3, 102)): Image.fromarray(frame(int(round(t * FPS)))).save(f"{BD}/s{n:02d}.jpg", quality=92)
        z = time.time(); [frame(5000 + q) for q in range(40)]; print("ms/コマ", (time.time() - z) / 40 * 1000); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%02d.jpg", "-vf", "scale=800:-1,tile=3x4:padding=6", "-frames:v", "1", f"{BD}/m.jpg"]); sys.exit()
    if cmd == "all":
        out = "output/onjikken3_proto.mp4"; ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{BD}/a.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-g", "600", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        for fi in range(NF): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait(); print("書き出し", out)
