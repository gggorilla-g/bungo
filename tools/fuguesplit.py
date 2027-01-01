# fuguesplit.py — 小フーガ ト短調：1枚の面が声の数だけ分かれ、最後の音で1枚に戻る（1/2 持ち主「構造的に美しいギミック」）
#   きまり：面の枚数＝入った声の数。密な1枚は4つの格子の編み込みで、声が入る音ちょうどに1つの格子が降りきる（2声目で1つおきに抜けて2枚、3声目で3枚、4声目は上の面の残り半分が他の面のすき間を通り抜けて一番下へ）。最後の音ちょうどに4枚がはまって1枚に戻る。球の数は変わらない。波は fuguelayers.py と同じで、1枚に重なっている声の波は足し算
#   使い方：fuguesplit.py o.mp4 音.wav [fps] / fuguesplit.py o.png 秒
import sys, os, math, subprocess, numpy as np, cv2
os.environ.update(HU='1', B0='-8', SP='60'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuguefloat import LIB, P_, ON, HT, FS, U, LEN, W, H, E, MET, COL
LEN = LEN + 3.6; G = int(E('G', 88)); SPX = 35 / (G - 1); n = HT.shape[1]; SM = E('SM', 2.1) * U * FS; STEP = E('STEP', 1.) * U; AMP = E('AMP', .46); RB = E('RB', .187)
HS = np.stack([cv2.GaussianBlur(HT[k][None], (0, 0), SM)[0] for k in range(4)])   # 波の形：音の高さの線をなめらかにする
c = (np.arange(G) - (G - 1) / 2) * SPX; gx, gy = [q.ravel() for q in np.meshgrid(c, c)]; hf = 17.5
DIST = np.stack([gx + hf, gy + hf, hf - gx, hf - gy])   # 声ごとの、入ってくる辺からの距離（手前左・手前右・奥右・奥左）
az, D, F, WL, ZF = np.radians(45), 600., E('FOC', 11.1) * W, 40., -50.; TGZ = E('TZ', 4.2)
Q = 4; yy, xx = np.mgrid[0:H // Q, 0:W // Q] * float(Q) + Q / 2
class Cam:
    def __init__(s, el):
        tgt = np.array([0, 0, TGZ]); s.org = tgt + D * np.array([-np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)]); s.fw = (tgt - s.org) / D; r = np.cross(s.fw, [0, 0, 1]); s.rt = r / np.linalg.norm(r); s.up = np.cross(s.rt, s.fw)
    def proj(s, p): d = p - s.org; z = d @ s.fw; return W / 2 + F * (d @ s.rt) / z, H / 2 - F * (d @ s.up) / z, z
    def bg(s):
        ray = s.fw + ((xx - W / 2) / F)[..., None] * s.rt - ((yy - H / 2) / F)[..., None] * s.up; o = s.org
        tf = (ZF - o[2]) / ray[..., 2]; tx = (WL - o[0]) / ray[..., 0]; ty = (WL - o[1]) / ray[..., 1]; tm = np.minimum(np.minimum(tf, tx), ty); h = o + ray * tm[..., None]; isf = tf <= tm
        wall = np.where(tx < ty, .030, .023) * (.45 + .75 * np.exp(-((h[..., 2] - 6) / 46) ** 2)) * (.62 + .38 * np.clip((abs(WL - h[..., 0]) + abs(WL - h[..., 1])) / 26, 0, 1)); flo = .022 * np.exp(-(h[..., 0] ** 2 + h[..., 1] ** 2) / 42 ** 2) + .009
        ed = np.clip(np.minimum(np.where(isf, np.minimum(WL - h[..., 0], WL - h[..., 1]), h[..., 2] - ZF), 5) / 5, 0, 1); return cv2.resize(((np.where(isf, flo, wall) * (.6 + .4 * ed))[..., None] * np.array([1., .985, .965])).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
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
from PIL import Image, ImageDraw; import trendkit as TK
TXT = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(TXT)
for y, tx, sz, b, v in ((142, 'Fugue in G minor, BWV 578', 36, 1, 225), (188, '小フーガ ト短調', 32, 1, 215), (228, 'J. S. Bach   ·   Kleine Fuge g-Moll', 23, 0, 165)): dr.text((W / 2, y), tx, font=TK.fnt(sz) if b else TK.fnt(sz, False), fill=v, anchor='mm')
TXT = np.array(TXT, np.float32)[..., None] / 255
II, JJ = [q.ravel() for q in np.meshgrid(np.arange(G) % 2, np.arange(G) % 2)]; VC = np.select([(II == 0) & (JJ == 0), (II == 1) & (JJ == 0), (II == 0) & (JJ == 1)], [0, 1, 2], 3)   # S と B が市松の片方、A と T がもう片方
TE = [PRE + ENTRY[v] * U for v in 'SATB']; TM = PRE + max(t for v in 'SATB' for t, d, m in NOTES[v]) * U
def ss(t, a, b): x = min(1, max(0, (t - a) / (b - a))); return x * x * x * (x * (6 * x - 15) + 10)
DZ = E('DZ', 21.6); LAY = np.array([[0, 0, 0, 0], [16.5, -16.5, -16.5, 16.5], [25, 0, -25, 25], [1.5 * DZ, .5 * DZ, -.5 * DZ, -1.5 * DZ]]); ELS = np.radians([38, 31, 25, 21.])
def frame(t):
    u = [ss(t, TE[1] - 1.5, TE[1]), ss(t, TE[2] - 1.5, TE[2]), ss(t, TE[3] - 2.1, TE[3])]; mg = ss(t, TM - 2.6, TM); lay, el = LAY[0], ELS[0]
    for i in range(3): lay = lay + (LAY[i + 1] - LAY[i]) * u[i]; el = el + (ELS[i + 1] - ELS[i]) * u[i]
    lay = lay * (1 - mg); el = el + (ELS[0] - el) * mg; cam = Cam(el)
    w_ = np.eye(4); w_[1, 0] = w_[2, 0] = 1 - u[0]; w_[3, 0] = 1 - u[2]; w_[2, 1] = 1 - u[1]; w_ = w_ + (1 - w_) * mg   # どの球がどの声の波に乗るか（同じ面にいる声の足し算）
    z = np.zeros(G * G); sh = np.zeros(G * G); gl = np.zeros(G * G)
    for j in range(4):
        zj, gj = field(t, j); dy, dx = np.gradient(zj.reshape(G, G), SPX); ww = w_[VC, j]; z += ww * zj; sh += ww * (dx + dy).ravel(); gl += ww * gj
    p = np.stack([gx, gy, lay[VC] + z], 1).astype(float); L = np.ascontiguousarray(np.clip((.50 + .17 * np.clip(z, -3, 5) - .16 * sh) * (1 + .9 * np.clip(gl, 0, 1.3)), .12, 2.1)); N_ = len(p); X, Y, zc = cam.proj(p); R = RB * F / zc; o = np.argsort(-zc).astype(np.int64); C = np.tile(np.array([.84, .82, .79]), (N_, 1)); w0 = np.zeros(N_); im = np.ascontiguousarray(cam.bg())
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
