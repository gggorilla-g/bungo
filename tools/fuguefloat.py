# fuguefloat.py — 小フーガ ト短調：宙に浮く球の群れ（1/1 持ち主「一玉ずつ浮いてる感じ。BMWみたいに」）
#   きまり：いちばん手前の球が今の音（右＝高い）。ひとつ奥の球は、手前の動きを16分音符ひとつぶん遅れてまねる。奥ほど長いワイヤーで低く吊る。休みは真ん中。色つき＝主題
#   使い方：fuguefloat.py o.mp4 音.wav [fps] / fuguefloat.py o.png 秒
import sys, os, subprocess, ctypes, hashlib, numpy as np, cv2
os.environ.update(HU='1', B0='-8', SP=os.environ.get('SP', '34')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuguewave import HT, ON, SU, FS, U, LEN, W, H, E
CSRC = r"""#include <math.h>
static double ss(double a,double b,double x){x=(x-a)/(b-a);x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
void wire(float*im,int h,int w,double x,double y1,double wd,double a0){int x0=floor(x-1),i,y;for(i=x0;i<=x0+2;i++){if(i<0||i>=w)continue;double c=wd/2+.5-fabs(i+.5-x);c=c<0?0:c>1?1:c;if(wd<1)c*=1;if(c<=0)continue;for(y=0;y<y1&&y<h;y++){double a=c*a0*(.45+.55*y/h);float*p=im+3*((long)y*w+i);p[0]+=(.62-p[0])*a;p[1]+=(.58-p[1])*a;p[2]+=(.53-p[2])*a;}}}
void metal(float*im,int h,int w,const double*X,const double*Y,const double*R,const double*C,const double*L,const double*WA,const long*O,int n){for(int k=0;k<n;k++){long i=O[k];double x=X[i],y=Y[i],r=R[i];wire(im,h,w,x,y-r+.5,r*.055+.35,WA[i]);
int y0=fmax(0,y-r-1),y1=fmin(h,y+r+2),x0=fmax(0,x-r-1),x1=fmin(w,x+r+2);
for(int py=y0;py<y1;py++)for(int px=x0;px<x1;px++){double nx=(px+.5-x)/r,ny=(y-py-.5)/r,q=sqrt(nx*nx+ny*ny),a=(1-q)*r+.5;if(a<=0)continue;if(a>1)a=1;double nz=sqrt(fmax(0,1-q*q)),rx=2*nz*nx,ry=2*nz*ny,rz=2*nz*nz-1;
double sky=.10+.34*ss(-.15,.9,ry)+.10*ss(.1,1,-ry),box=ss(.50,.62,ry)*ss(.97,.88,ry)*ss(-.72,-.60,rx)*ss(.22,.10,rx),strip=ss(.70,.80,rx)*ss(-.5,-.2,ry)*ss(.65,.4,ry),dark=.55+.45*ss(-.30,.02,fabs(ry+.12)-.16),e=sky*dark+1.5*box+.40*strip,f=pow(1-nz,4);
float*p=im+3*((long)py*w+px);for(int c=0;c<3;c++){double t=C[3*i+c];p[c]=p[c]*(1-a)+a*L[i]*(e*(t+(1-t)*(.55*box+.5*f))+.16*t*fmax(0,.5+.5*ny));}}}}"""
SO = '/tmp/ff_' + hashlib.md5(CSRC.encode()).hexdigest()[:8] + '.so'
if not os.path.exists(SO): open(SO + '.c', 'w').write(CSRC); subprocess.run(['gcc', '-O3', '-ffast-math', '-shared', '-fPIC', '-o', SO, SO + '.c', '-lm'], check=True)
LIB = ctypes.CDLL(SO); P_ = lambda a: a.ctypes.data_as(ctypes.c_void_p)
NR = int(E('NR', 104)); FAR = E('FAR', .52); TOP, BOT = E('TOP', 250), E('BOT', 1790); n = HT.shape[1]; LANE, AMP, R0 = E('LANE', 262), E('AMP', 10.5), E('R0', 11.5)
s = 1 / (1 + (1 / FAR - 1) * np.arange(NR) / (NR - 1)); yy = np.cumsum(np.r_[0, s[:-1]]); YR = TOP + (BOT - TOP) * yy / yy[-1]   # 奥ほど小さく、間もつまる
ks, rw = [q.ravel() for q in np.meshgrid(np.arange(4), np.arange(NR), indexing='ij')]; sr = s[rw]; ORD = np.argsort(-rw, kind='stable').astype(np.int64)
COL = np.array([(.90, .20, .30), (.96, .40, .07), (.95, .74, .16), (.10, .56, .60)]); MET = np.array([.80, .77, .73])
gy, gx = np.mgrid[0:H, 0:W]; BG = (np.array([.011, .010, .010]) + np.exp(-(((gx - 540) / 760) ** 2 + ((gy - 760) / 980) ** 2))[..., None] * np.array([.040, .035, .032])).astype(np.float32)
def frame(t):
    i = ((t - rw * U) * FS).astype(int); ok = i >= 0; i = np.clip(i, 0, n - 1); x = np.where(ok, HT[ks, i], 0.); su = np.where(ok, SU[ks, i], 0.)[:, None]; on = np.where(ok & (rw < 1), ON[ks, i], 0.)
    X = W / 2 + sr ** .45 * ((ks - 1.5) * LANE + AMP * x); Y = YR[rw]; R = R0 * sr; C = np.ascontiguousarray(MET * (1 - su) + COL[ks] * su); L = (.35 + .65 * (sr - FAR) / (1 - FAR)) * (1 + .9 * on); WA = .085 * sr ** 2
    im = BG.copy(); LIB.metal(P_(im), H, W, P_(X), P_(Y), P_(R), P_(C), P_(L), P_(WA), P_(ORD), len(ORD)); e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2)
    return (im[..., ::-1] * 255 + NOISE).clip(0, 255).astype(np.uint8)
NOISE = np.random.default_rng(0).random((H, W, 1)).astype(np.float32)   # 背景の縞を消す
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 60; N = int(LEN * fps); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', sys.argv[2], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); print('ok', N)
