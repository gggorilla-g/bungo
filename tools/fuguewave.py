# fuguewave.py — 小フーガ ト短調：吊るした球の群れ（1/1、仕組みを確かめる簡単な図）
#   きまり：手前の列が今の音の高さ。奥の列は、ひとつ手前の動きを16分音符ひとつぶん遅れてまねる。休みは平ら。色つき＝主題
#   使い方：fuguewave.py o.mp4 音.wav [fps] / fuguewave.py o.png 秒
import sys, os, math, subprocess, ctypes, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fugue578 import NOTES, ENTRY, END, SUBJ
E = lambda k, d: float(os.environ.get(k, d)); W, H = 1080, 1920; BPM = 90; U = 15 / BPM; PRE = .4; LEN = PRE + END * U + 3.2; SH = dict(S=0, A=5, T=12, B=17)
NW, NR = int(E('NW', 5)), int(E('NR', 112)); SX, SY = E('SX', .40), E('SY', .30); RB = E('RB', .145); HU = E('HU', .125); GAPX = E('GAPX', .28)
COL = np.array([(.86, .22, .32), (.93, .38, .08), (.92, .72, .16), (.12, .50, .54)]); MET = np.array([.46, .43, .40])
FS = 240; n = int((LEN + 1) * FS); HT = np.zeros((4, n)); ON = np.zeros((4, n)); SU = np.zeros((4, n)); tt = np.arange(n) / FS
for k, v in enumerate('SATB'):   # 声ごとの高さ。目標の高さへ、ばねのようにすばやく動く（行き過ぎはわずか）
    tar = np.zeros(n); su = np.zeros(n)
    for t, d, m in NOTES[v]:
        a, b = int((PRE + t * U) * FS), int((PRE + (t + d) * U) * FS); tar[a:b] = E('B0', 1.0) + (m + SH[v] - 62) * HU; su[a:b] = ENTRY[v] <= t < ENTRY[v] + SUBJ; ON[k, a:] = np.exp(-(tt[a:] - tt[min(a, n - 1)]) / .16)
        if t >= END: tar[b:] = tar[b - 1]; su[b:] = su[b - 1]
    x = vv = s = 0.; w = E('SP', 40); z = .8
    for i in range(n): vv += (w * w * (tar[i] - x) - 2 * z * w * vv) / FS; x += vv / FS; s += (su[i] - s) * min(1, 30 / FS * 2); HT[k, i] = x; SU[k, i] = s
az, el, D = math.radians(E('AZ', 58)), math.radians(E('EL', 27)), E('D', 26); tgt = np.array([E('TX', 0), E('TY', 9), E('TZ', .8)]); org = tgt + D * np.array([-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)]); fw = (tgt - org) / np.linalg.norm(tgt - org); rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); F = 1.; OX = OY = 0.
CSRC = r"""#include <math.h>
void draw(float*im,int h,int w,const double*X,const double*Y,const double*R,const double*C,const long*O,int n){for(int k=0;k<n;k++){long i=O[k];double x=X[i],y=Y[i],r=R[i];int y0=fmax(0,y-r-1),y1=fmin(h,y+r+2),x0=fmax(0,x-r-1),x1=fmin(w,x+r+2);
for(int py=y0;py<y1;py++)for(int px=x0;px<x1;px++){double nx=(px+.5-x)/r,ny=(y-py-.5)/r,q=sqrt(nx*nx+ny*ny),a=(1-q)*r+.5;if(a<=0)continue;if(a>1)a=1;double nz=sqrt(fmax(0,1-q*q)),d=fmax(0,-.45*nx+.68*ny+.58*nz),l=pow(fmax(0,-.25*nx+.38*ny+.89*nz),46),f=pow(1-nz,4),g=.13+.95*d;
float*p=im+3*((long)py*w+px);for(int c=0;c<3;c++)p[c]=p[c]*(1-a)+a*(C[3*i+c]*g+.40*l+.07*f);}}}"""
SO = '/tmp/fuguewave.so'
if not os.path.exists(SO): open('/tmp/fuguewave.c', 'w').write(CSRC); subprocess.run(['gcc', '-O3', '-ffast-math', '-shared', '-fPIC', '-o', SO, '/tmp/fuguewave.c', '-lm'], check=True)
LIB = ctypes.CDLL(SO)
def draw(im, X, Y, R, C, O): p = lambda a: a.ctypes.data_as(ctypes.c_void_p); C = np.ascontiguousarray(C); LIB.draw(p(im), im.shape[0], im.shape[1], p(X), p(Y), p(R), p(C), p(O), len(O))
yy, xx = np.mgrid[0:H, 0:W]; BG = (np.array([.007, .006, .006]) + np.exp(-(((xx - W / 2) / 800) ** 2 + ((yy - 1150) / 900) ** 2))[..., None] * np.array([.014, .011, .009])).astype(np.float32)
LX = [(k * (NW * SX + GAPX) + i * SX) for k in range(4) for i in range(NW)]; LX = np.array(LX) - np.mean(LX); K = np.repeat(np.arange(4), NW)
xs, rw = np.meshgrid(LX, np.arange(NR)); ks = np.tile(K, (NR, 1)); xs, rw, ks = xs.ravel(), rw.ravel(), ks.ravel()
c = np.array([(x, y, z) for x in (LX[0], LX[-1]) for y in (0, (NR - 1) * SY) for z in (0, 2.9)]) - org; cx, cy = c @ rt / (c @ fw), c @ up / (c @ fw)   # 群れ全体が画面に収まるよう自動で合わせる
F = min((W - E('MX', 70)) / np.ptp(cx), (H - E('MY', 420)) / np.ptp(cy)); OX, OY = F * (cx.min() + cx.max()) / 2, F * (cy.min() + cy.max()) / 2
def frame(t):
    i = ((t - rw * U) * FS).astype(int); ok = i >= 0; i = np.clip(i, 0, n - 1); z = np.where(ok, HT[ks, i], 0.); su = np.where(ok, SU[ks, i], 0.); on = np.where(ok & (rw == 0), ON[ks, i], 0.)
    d = np.stack([xs, rw * SY, z], 1) - org; zc = d @ fw; X = W / 2 - OX + F * (d @ rt) / zc; Y = H / 2 + OY - F * (d @ up) / zc; R = RB * F / zc
    lit = (.16 + .17 * np.clip(z, 0, 3.6)) * np.exp(-rw / NR * .9); C = (MET * (1 - su[:, None]) + COL[ks] * su[:, None]) * (lit * (1 + .75 * on))[:, None]
    im = BG.copy(); draw(im, X, Y, R, C.astype(np.float64), np.argsort(-zc)); e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2)
    return (im[..., ::-1] * 255 + .5).astype(np.uint8)
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): import cv2; cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 60; N = int(LEN * fps); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', sys.argv[2], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); print('ok', N)
