# fuguemove.py — 小フーガの塔を動かす（1/1）。塔は fuguetower2.py の下地（.npz）を1回だけ焼き、玉・影・板の反応だけを毎コマ重ねる
#   きまり：玉が板に当たった時刻＝その音が鳴る時刻（fugue578.py の音と同じ並び）。長い音は小さく連打、長い休みは低い所を転がる
#   使い方：fuguemove.py plate.npz o.mp4 音.wav [fps] / 静止画：fuguemove.py plate.npz o.png 秒
import sys, os, math, subprocess, bisect, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fugue578 import NOTES, ENTRY, END
Z = np.load(sys.argv[1]); rgb, pos = Z['rgb'], Z['pos']; H, W = rgb.shape[:2]; R, DA, A0, RB, WD = Z['R'], float(Z['DA']), float(Z['A0']), float(Z['RB']), float(Z['WD']); org, tgt = Z['org'], Z['tgt']; COL = np.array([(.80, .15, .25), (.86, .27, .04), (.88, .66, .10), (.07, .33, .36)])
BPM = 90; U = 15 / BPM; PRE = .4; G = 20.; LEN = PRE + END * U + 3.2
fw = (tgt - org) / np.linalg.norm(tgt - org); rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); F = W / 2 / math.tan(math.radians(float(Z['fov'])) / 2)
def proj(p): d = np.asarray(p) - org; z = d @ fw; return W / 2 + F * (d @ rt) / z, H / 2 - F * (d @ up) / z, z
depth = (pos - org) @ fw; depth[(pos == 0).all(-1)] = 1e9
SEG = [[(a, b, z, int(l)) for kk, a, b, z, l in Z['seg'] if kk == k] for k in range(4)]; OFF = [A0 - ENTRY[v] * DA for v in 'SATB']
def rest(k, c):   # 位置 c（16分音符）で板に乗ったときの玉の中心の高さ
    u = R[k] * DA; return max(h + math.sqrt(RB ** 2 - x ** 2) for a, b, h, _ in SEG[k] for x in [max(0, (a - c) * u, (c - b) * u)] if x < RB)
HIT, KEY = [], []   # KEY[k]: (秒, 位置, 高さ, ここまでの動き方)
for k, v in enumerate('SATB'):
    n = NOTES[v]; hit = []; key = []
    for i, (t, d, m) in enumerate(n):
        if t >= END + 8: break
        s = next(j for j, q in enumerate(SEG[k]) if q[0] == t); roll = d > 16; c = t + min(d / 2, 2) if not roll else t + .5
        key.append((PRE + t * U, c, rest(k, c), 'hop')); hit.append((PRE + t * U, s, 1.))
        if roll:
            for j in range(1, int(d * 2)): c = t + .5 + j / 2 * (d - 1) / d; key.append((PRE + (t + j / 2) * U, c, rest(k, c), 'hop')); hit.append((PRE + (t + j / 2) * U, s, .35))
        nx = n[i + 1][0] if i + 1 < len(n) else END + 8; e = t + d
        if nx - e > 4 and nx < END + 8: key.append((PRE + (e + .5) * U, e + 2.5, rest(k, e + 4), 'hop')); key.append((PRE + (nx - 2) * U, nx - 2, rest(k, nx - 4), 'roll'))
    HIT.append(hit); KEY.append(key)
def ball(k, t):
    K = KEY[k]; i = bisect.bisect_right([q[0] for q in K], t) - 1
    if i < 0:   # 最初の音へ、上から落ちてくる
        dt = K[0][0] - t; z = K[0][2] + .5 * G * dt * dt; c = K[0][1]
        if dt > 1.15: return None
    elif i == len(K) - 1: c, z = K[i][1:3]
    else:
        (t0, c0, z0, _), (t1, c1, z1, how) = K[i], K[i + 1]; T = t1 - t0; x = (t - t0) / T; c = c0 + (c1 - c0) * x
        if how == 'roll': z = z0 + (z1 - z0) * x
        else: z = z0 + (z1 - z0) * x + 4 * (min(G * T * T / 8, 1.05) + abs(z1 - z0) * .25) * x * (1 - x)
    a = OFF[k] + c * DA; return np.array([R[k] * math.sin(a), -R[k] * math.cos(a), z])
TM = lambda im: np.clip(((e := 1.25 * im) * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2) * 255
base = TM(rgb).astype(np.uint8)[..., ::-1].copy()
rad = np.hypot(pos[..., 0], pos[..., 1]); ang = np.arctan2(pos[..., 0], -pos[..., 1]); ID = np.full((H, W), -1, np.int32); BID = {}   # 画素 → どの板か
zt = {k: max(q[2] for q in SEG[k]) for k in range(4)}; zb = [3, 2, 1, 0]; ZS = (SEG[0][0][2] - SEG[1][0][2])
for k in range(4):
    on = (abs(rad - R[k]) < WD + .01) & (pos[..., 2] > (3 - k) * ZS - .04) & (depth < 1e8); c = ((ang - OFF[k]) / DA - ENTRY['SATB'[k]]) % (2 * math.pi / DA) + ENTRY['SATB'[k]]; st = np.array([q[0] for q in SEG[k]]); j = np.clip(np.searchsorted(st, c, 'right') - 1, 0, len(st) - 1); en = np.array([q[1] for q in SEG[k]]); ID[on & (c < en[j])] = (k * 1000 + j)[on & (c < en[j])]
o = np.argsort(ID.ravel(), kind='stable'); v, s = np.unique(ID.ravel()[o], return_index=True)
for a, b, i in zip(s, list(s[1:]) + [o.size], v):
    if i >= 0: BID[int(i)] = o[a:b]
LK = np.array([-9, -9, 17.]); LR = np.array([11, 9, 9.]); FL = rgb.reshape(-1, 3); PF = pos.reshape(-1, 3)
def frame(t):
    gain = {}   # 鳴った板が少し明るくなって戻る
    for k in range(4):
        h = HIT[k]; i = bisect.bisect_right([q[0] for q in h], t) - 1
        while i >= 0 and t - h[i][0] < 1.3: s = k * 1000 + h[i][1]; gain[s] = max(gain.get(s, 0), h[i][2] * math.exp(-(t - h[i][0]) / .30)); i -= 1
    im = base.copy(); flat = im.reshape(-1, 3); lin = {}; bs = [(k, b) for k in range(4) if (b := ball(k, t)) is not None]; g = None
    gm = np.zeros(1, np.float32)
    dirty = [BID[s] for s in gain if s in BID]; boxes = []
    for k, b in bs:   # 影が落ちる所の画素
        d = (b - LK) / np.linalg.norm(b - LK); x, y, z = proj(b); r = int(3.2 * RB * F / z); y0, y1, x0, x1 = max(0, int(y) - r), min(H, int(y) + 2 * r), max(0, int(x) - r), min(W, int(x) + 2 * r)
        if y1 > y0 and x1 > x0: yy, xx = np.mgrid[y0:y1, x0:x1]; dirty.append((yy * W + xx).ravel())
    if dirty:
        q = np.unique(np.concatenate(dirty)); c = FL[q].copy(); p = PF[q]; idq = ID.ravel()[q]
        for s, a in gain.items(): m = idq == s; lit = SEG[s // 1000][s % 1000][3] == 1; c[m] *= 1 + a * (np.array([.75, .62, .45]) if lit else np.array([1.9, 1.6, 1.2]))
        for k, b in bs:
            L = LK - p; D = np.linalg.norm(L, axis=1); L /= D[:, None]; w = b - p; s_ = (w * L).sum(1); dist = np.sqrt(np.maximum(0, (w * w).sum(1) - s_ ** 2)); pen = .035 + np.maximum(s_, 0) * .16; sh = np.clip((RB + pen - dist) / (2 * pen), 0, 1) * (s_ > 0) * min(1, 1.) ; ao = np.exp(-np.maximum(0, np.linalg.norm(w, axis=1) - RB) / .07) * .45
            c *= ((1 - .80 * sh * np.minimum(1, (RB / pen) ** 2)) * (1 - ao))[:, None]
        flat[q] = TM(c).astype(np.uint8)[:, ::-1]
    for k, b in sorted(bs, key=lambda q: -proj(q[1])[2]):   # 玉
        x, y, z = proj(b); r = RB * F / z; n = int(r + 3); y0, y1, x0, x1 = max(0, int(y) - n), min(H, int(y) + n + 1), max(0, int(x) - n), min(W, int(x) + n + 1)
        if y1 <= y0 or x1 <= x0: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; nx, ny = (xx + .5 - x) / r, (y - yy - .5) / r; q2 = nx ** 2 + ny ** 2; al = np.clip((1 - np.sqrt(q2)) * r + .5, 0, 1); nz = np.sqrt(np.clip(1 - q2, 0, 1)); N = nx[..., None] * rt + ny[..., None] * up - nz[..., None] * fw
        vis = np.clip((depth[y0:y1, x0:x1] - (z - nz * RB)) / .03, 0, 1); al = al * vis; V = -fw
        def lam(Lp): l = (Lp - b) / np.linalg.norm(Lp - b); h = (l + V) / np.linalg.norm(l + V); return np.clip(N @ l, 0, 1), np.clip(N @ h, 0, 1)
        d1, h1 = lam(LK); d2, h2 = lam(LR); fr = .04 + .96 * (1 - nz) ** 5; upn = .5 + .5 * N[..., 2]
        c = COL[k] * (d1[..., None] * np.array([1.05, .92, .76]) * .66 + d2[..., None] * np.array([.35, .32, .31]) * .6 + .075 + .10 * (1 - upn[..., None]) * np.array([1, .7, .45])) + (np.clip((h1 - .9925) / .003, 0, 1) * .85 + np.clip((h2 - .994) / .003, 0, 1) * .25 + fr * .07)[..., None] * np.array([1, .95, .88])
        im[y0:y1, x0:x1] = np.clip(im[y0:y1, x0:x1] * (1 - al[..., None]) + TM(c)[..., ::-1] * al[..., None], 0, 255).astype(np.uint8)
    return im
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    yy, xx = np.nonzero(depth < 1e8); i = np.random.default_rng(0).integers(0, len(yy), 500); X_, Y_, _ = zip(*[proj(pos[a, b]) for a, b in zip(yy[i], xx[i])]); print('投影のずれ（画素）', round(float(np.abs(np.array(X_) - xx[i] - .5).max()), 2), round(float(np.abs(np.array(Y_) - yy[i] - .5).max()), 2))
    if sys.argv[2].endswith('.png'): cv2.imwrite(sys.argv[2], frame(float(sys.argv[3]))); sys.exit()
    fps = int(sys.argv[4]) if len(sys.argv) > 4 else 60; N = int(LEN * fps); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', sys.argv[3], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', sys.argv[2]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, ((i / fps) for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); print('ok', N)
