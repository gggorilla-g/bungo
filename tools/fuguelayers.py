# fuguelayers.py — 小フーガ ト短調：声の数だけ面を縦に重ねる（1/2 持ち主「もうちょいアピールしたい」）
#   きまり：1つの声に1枚の面（上からソプラノ・アルト・テノール・バス）。音符1つが1滴。横の位置は主題の中での音の高さなので、主題はどの面でも同じ場所に同じ順で落ちる。1オクターブ低いと波の長さが2倍。大きい波は主題だけ
#   使い方：fuguelayers.py o.mp4 音.wav [fps] / fuguelayers.py o.png 秒
import sys, os, math, subprocess, numpy as np, cv2
os.environ.update(HU='1', B0='-8', SP='60'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuguefloat import LIB, P_, ON, HT, FS, U, LEN, W, H, E, MET, COL
LEN = LEN + 2.4; G = int(E('G', 46)); SPX = 35 / (G - 1); n = HT.shape[1]; SM = E('SM', 2.1) * U * FS; STEP = E('STEP', 1.) * U; AMP = E('AMP', .46); RB = E('RB', .225)
HS = np.stack([cv2.GaussianBlur(HT[k][None], (0, 0), SM)[0] for k in range(4)])   # 波の形：音の高さの線をなめらかにする
c = (np.arange(G) - (G - 1) / 2) * SPX; gx, gy = [q.ravel() for q in np.meshgrid(c, c)]; hf = 17.5
DIST = np.stack([gx + hf, gy + hf, hf - gx, hf - gy])   # 声ごとの、入ってくる辺からの距離（手前左・手前右・奥右・奥左）
az, el, D = np.radians(45), np.radians(E('EL', 18)), E('D', 250); tgt = np.array([0, 0, E('TZ', 4.)]); org = tgt + D * np.array([-np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)])
fw = (tgt - org) / D; rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); F = E('FOC', 4.4) * W; ZF = E('ZF', -46.); WL = E('WL', 40.)
def proj(p): d = p - org; z = d @ fw; return W / 2 + F * (d @ rt) / z, H / 2 - F * (d @ up) / z, z
yy, xx = np.mgrid[0:H, 0:W]; ray = fw + ((xx + .5 - W / 2) / F)[..., None] * rt - ((yy + .5 - H / 2) / F)[..., None] * up
with np.errstate(divide='ignore'): tf = np.where(ray[..., 2] < 0, (ZF - org[2]) / ray[..., 2], 1e9); tx = (WL - org[0]) / ray[..., 0]; ty = (WL - org[1]) / ray[..., 1]
tx, ty = np.where(tx > 0, tx, 1e9), np.where(ty > 0, ty, 1e9); tm = np.minimum(np.minimum(tf, tx), ty); hit = org + ray * tm[..., None]; isf = tf <= tm
wall = np.where(tx < ty, .030, .023) * (.45 + .75 * np.exp(-((hit[..., 2] - 6) / 46) ** 2)) * (.62 + .38 * np.clip(np.minimum(abs(WL - hit[..., 0]) + abs(WL - hit[..., 1]), 26) / 26, 0, 1)); flo = .022 * np.exp(-((hit[..., 0] ** 2 + hit[..., 1] ** 2) / 42 ** 2)) + .009
edge = np.clip(np.minimum(np.where(isf, np.minimum(WL - hit[..., 0], WL - hit[..., 1]), hit[..., 2] - ZF), 5) / 5, 0, 1); BG = ((np.where(isf, flo, wall) * (.6 + .4 * edge))[..., None] * np.array([1., .985, .965])).astype(np.float32); MASKF = isf.astype(np.float32)[..., None]
NOISE = np.random.default_rng(0).random((H, W, 1)).astype(np.float32)
from fugue578 import NOTES, ENTRY, END, SUBJ; PRE = .4; SH = dict(S=0, A=5, T=12, B=17); IN = hf - 5.5; DEC = E('DEC', 2.3); EV = []; gx, gy = gx.astype(np.float32), gy.astype(np.float32); W0 = 2.1
EV = [[], [], [], []]; ZL = (1.5 - np.arange(4)) * E('DZ', 21.2)
for k, v in enumerate('SATB'):
    for t, d, m in NOTES[v]:
        sub = ENTRY[v] <= t < ENTRY[v] + SUBJ or t >= END; n_ = int(d * 2) if d > 16 else 1
        for i in range(n_):
            q = m + i % 2; s_ = (q + SH[v] - 71) * E('PX', .95) / 2 ** .5; w = E('W0', 1.9) * 2 ** ((67 - q) / 12 * E('OCT', .72)); EV[k].append((PRE + (t + i / 2) * U, s_, -s_, w, (E('UP', 1.25) if sub else E('DN', .62)) * (w / W0) ** .55 * (.65 + .35 * min(1, d / 4)) * (1 if n_ == 1 or i == 0 else .42)))
def field(t, k):
    z = np.zeros(G * G, np.float32); gl = np.zeros(G * G, np.float32)
    for t0, x, y, w, a in EV[k]:
        q = t - t0
        if q < 0: break
        if q > 6.5: continue
        r = np.sqrt((gx - x) ** 2 + (gy - y) ** 2); s_ = (r - 8.2 * (w / W0) ** .5 * q) / w; e = np.exp(-.5 * s_ * s_); en = (1 - math.exp(-(q / .035) ** 2)) * math.exp(-q / DEC); z += (a * 1.9 * en) * (1 - .8 * s_ * s_) * e / np.sqrt(1 + r / 6)
        if q < .6: gl += np.exp(-(r / (.45 * w + .3)) ** 2) * (1 - math.exp(-(q / .015) ** 2)) * math.exp(-q / .13)
    return z.astype(float), gl.astype(float)
SH_ = np.zeros((H // 4, W // 4), np.float32); q_ = proj(np.array([(-hf, -hf, ZF), (hf, -hf, ZF), (hf, hf, ZF), (-hf, hf, ZF)])); cv2.fillConvexPoly(SH_, (np.stack(q_[:2], 1) / 4).astype(np.int32), 1.); BG *= 1 - .30 * cv2.resize(cv2.GaussianBlur(SH_, (0, 0), 14), (W, H))[..., None] * MASKF
from PIL import Image, ImageDraw; import trendkit as TK
TXT = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(TXT)
for y, tx, sz, b, v in ((142, 'Fugue in G minor, BWV 578', 36, 1, 225), (188, '小フーガ ト短調', 32, 1, 215), (228, 'J. S. Bach   ·   Kleine Fuge g-Moll', 23, 0, 165)): dr.text((W / 2, y), tx, font=TK.fnt(sz) if b else TK.fnt(sz, False), fill=v, anchor='mm')
TXT = np.array(TXT, np.float32)[..., None] / 255
def frame(t):
    P3, LL = [], []
    for k in range(4):
        z, gl = field(t, k); dy, dx = np.gradient(z.reshape(G, G), SPX); P3.append(np.stack([gx, gy, ZL[k] + z], 1)); LL.append(np.clip((.50 + .17 * np.clip(z, -3, 5) - .16 * (dx + dy).ravel()) * (1 + .9 * np.clip(gl, 0, 1.3)), .12, 2.1))
    p = np.concatenate(P3).astype(float); L = np.concatenate(LL).astype(float); N_ = len(p); X, Y, zc = proj(p); R = RB * F / zc; o = np.argsort(-zc).astype(np.int64); C = np.tile(np.array([.84, .82, .79]), (N_, 1)); w0 = np.zeros(N_); im = BG.copy()
    LIB.metal(P_(im), H, W, P_(X), P_(Y), P_(R), P_(C), P_(L), P_(w0), P_(o), N_); e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2)
    im = im + (np.array([.96, .945, .92]) - im) * TXT
    return (im[..., ::-1] * 255 + NOISE).clip(0, 255).astype(np.uint8)
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 60; N = int(LEN * fps); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', sys.argv[2], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-af', 'apad', '-t', f'{N / fps:.3f}', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); print('ok', N)
