# fuguescale.py — 小フーガ ト短調：1枚の面の高さがそのまま音の高さ（1/2 持ち主「1枚で波紋っぽくせずに音階にできないの なだらかな」）
#   きまり：右の端が今の音。球の高さ＝音の高さ。左の列は、右の列の動きを16分音符ひとつぶんずつ遅れてまねる（左から右へ読むと楽譜と同じ）。4つの声は手前からソプラノ・アルト・テノール・バスの順に並び、間はなめらかにつなぐ。声が休みの所は平ら
#   使い方：fuguescale.py o.mp4 音.wav [fps] / fuguescale.py o.png 秒
import sys, os, math, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuguefloat import LIB, P_, FS, U, LEN, W, H, E
from fugue578 import NOTES, ENTRY, END, SUBJ
LEN = LEN + 5.6; PRE = .4; NX, NY = int(E('NX', 80)), int(E('NY', 64)); SPX = .46; RB = E('RB', .172); HU = E('HU', .25); n = int((LEN + 1) * FS); SH = dict(S=0, A=5, T=12, B=17)
HT = np.zeros((4, n), np.float32); ON = np.zeros((4, n), np.float32); tt = np.arange(n) / FS
for k, v in enumerate('SATB'):
    nn = NOTES[v]
    for i, (t, d, m) in enumerate(nn):
        nx = nn[i + 1][0] if i + 1 < len(nn) else 1e9; e = nx if nx - t - d <= 4 else t + d   # 短い休みは高さを保つ
        a, b = int((PRE + t * U) * FS), min(n, int((PRE + e * U) * FS)); HT[k, a:b] = (m + SH[v] - 70) * HU; ON[k, a:] = np.exp(-(tt[a:] - tt[a]) / .18)
    HT[k] = cv2.GaussianBlur(HT[k][None], (0, 0), E('SM', 2.3) * U * FS)[0]
az, D, F, WL, ZF = np.radians(E('AZ', 40)), 300., E('FOC', 6.2) * W, 48., -30.; TGZ = E('TZ', 0.)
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
cam = Cam(np.radians(E('EL', 27))); BG = cam.bg(); cx, cy = (np.arange(NX) - (NX - 1) / 2) * SPX, (np.arange(NY) - (NY - 1) / 2) * SPX; YV = np.array([-.375, -.125, .125, .375]) * NY * SPX; LW = .25 * NY * SPX
d_ = np.clip(abs(cy[:, None] - YV[None]) / LW, 0, 1); WT = .5 + .5 * np.cos(np.pi * d_); WT[cy < YV[0], 0] = 1; WT[cy > YV[3], 3] = 1   # 声と声の間はなめらかに受けわたす
gx, gy = [q.ravel() for q in np.meshgrid(cx, cy)]; AGE = (NX - 1 - np.arange(NX)) * U * E('ST', .6)
from PIL import Image, ImageDraw; import trendkit as TK
TXT = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(TXT)
for y, tx, sz, b, v in ((142, 'Fugue in G minor, BWV 578', 36, 1, 225), (188, '小フーガ ト短調', 32, 1, 215), (228, 'J. S. Bach   ·   Kleine Fuge g-Moll', 23, 0, 165)): dr.text((W / 2, y), tx, font=TK.fnt(sz) if b else TK.fnt(sz, False), fill=v, anchor='mm')
TXT = np.array(TXT, np.float32)[..., None] / 255
def frame(t):
    q = np.clip((t - AGE) * FS, 0, n - 1).astype(int); z = WT @ HT[:, q]; on = WT @ (ON[:, q] * np.exp(-np.arange(NX)[::-1] / 1.5)); dy, dx = np.gradient(z, SPX)
    p = np.stack([gx, gy, z.ravel()], 1).astype(float); L = np.ascontiguousarray(np.clip((.52 + .07 * z - .20 * dx - .16 * dy) * (1 + .6 * on), .10, 2.1).ravel().astype(float)); N_ = len(p); X, Y, zc = cam.proj(p); R = RB * F / zc; o = np.argsort(-zc).astype(np.int64); C = np.tile(np.array([.84, .82, .79]), (N_, 1)); w0 = np.zeros(N_); im = BG.copy()
    Q3 = p.copy(); Q3[:, 2] = 2 * ZF - p[:, 2]; X3, Y3, z3 = cam.proj(Q3); rf = np.zeros_like(im); LIB.metal(P_(rf), H, W, P_(X3), P_(Y3), P_(r3 := RB * F / z3), P_(C), P_(L), P_(w0), P_(o), N_); im += .10 * cv2.GaussianBlur(rf, (0, 0), 4)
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
