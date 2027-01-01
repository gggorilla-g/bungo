# fuguestrand.py — 小フーガ ト短調：4本の球の列（1/1、仕組みを確かめる簡単な図）
#   きまり：いちばん上の球が、今の音の高さだけ横へ動く（右＝高い）。下の球は、ひとつ上の動きを16分音符ひとつぶん遅れてまねる。休みは真ん中。色つき＝主題
#   使い方：fuguestrand.py o.mp4 音.wav [fps] / fuguestrand.py o.png 秒
import sys, os, subprocess, numpy as np, cv2
HU = 1.; os.environ.update(HU='1', B0='-8', SP=os.environ.get('SP', '34')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fuguewave as fw
from fuguewave import HT, ON, SU, FS, U, LEN, W, H, COL, draw, E
ROWS, TOP, BOT = int(E('ROWS', 124)), 210, 1800; PY = (BOT - TOP) / (ROWS - 1); RB = E('RB', .60) * PY; AMP = E('AMP', 9.2); CX = W / 2 + (np.arange(4) - 1.5) * 252; n = HT.shape[1]; DL = E('DL', 1) * U
yy, xx = np.mgrid[0:H, 0:W]; WALL = (np.array([.105, .088, .074]) * (.35 + .9 * np.exp(-(((xx - 380) / 900) ** 2 + ((yy - 620) / 1150) ** 2)))[..., None]).astype(np.float32)
MET = np.array([.50, .46, .42]); ks, rw = [q.ravel() for q in np.meshgrid(np.arange(4), np.arange(ROWS), indexing='ij')]
def frame(t):
    i = ((t - rw * DL) * FS).astype(int); ok = i >= 0; i = np.clip(i, 0, n - 1); x = np.where(ok, HT[ks, i], 0.); su = np.where(ok, SU[ks, i], 0.)[:, None]; on = np.where(ok & (rw == 0), ON[ks, i], 0.)
    X = CX[ks] + AMP * x; Y = TOP + rw * PY; R = np.where(rw == 0, RB * 1.9, RB); sh = np.zeros((H // 4, W // 4), np.float32)
    for a, b, r in zip(X, Y, R): cv2.circle(sh, (int((a + 26) * 4), int((b + 34) * 4)), int(r * 4), 1., -1, cv2.LINE_AA, 4)
    sh = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 3.), (W, H), interpolation=cv2.INTER_LINEAR); im = (WALL * (1 - .62 * np.clip(sh, 0, 1))[..., None]).astype(np.float32)
    for k in range(4):   # 糸
        p = np.stack([X[ks == k], Y[ks == k]], 1); p = np.concatenate([[[CX[k], -20]], p]); cv2.polylines(im, [(p * 16).astype(np.int32)], False, (.20, .175, .15), 2, cv2.LINE_AA, 4)
    C = (MET * (1 - su) + COL[ks] * su) * (.52 * (1 + .8 * on))[:, None]; draw(im, X, Y, R, C.astype(np.float64), np.argsort(-rw)); e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2)
    return (im[..., ::-1] * 255 + .5).astype(np.uint8)
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 60; N = int(LEN * fps); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', sys.argv[2], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); print('ok', N)
