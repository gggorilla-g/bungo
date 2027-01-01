# fuguemono.py — 小フーガ ト短調：色なしの輪の波（1/1 持ち主「動きで差別化できれば色すらいらない。ギミックとスケール感と伝わりやすさ」）
#   きまり：音符1つが1滴。主題の音は上へ（山）、それ以外の音は下へ（谷）。低い音ほど波が長く大きい。長い波ほど速い（水面の波と同じ、速さは波長の平方根に比例）。重なりは足し算
#   使い方：fuguemono.py o.mp4 音.wav [fps] / fuguemono.py o.png 秒
import sys, os, math, subprocess, numpy as np, cv2
os.environ.update(HU='1', B0='-8', SP='60'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuguefloat import LIB, P_, ON, HT, FS, U, LEN, W, H, E, MET, COL
G = int(E('G', 60)); SPX = 35 / (G - 1); n = HT.shape[1]; SM = E('SM', 2.1) * U * FS; STEP = E('STEP', 1.) * U; AMP = E('AMP', .46); RB = E('RB', .178)
HS = np.stack([cv2.GaussianBlur(HT[k][None], (0, 0), SM)[0] for k in range(4)])   # 波の形：音の高さの線をなめらかにする
c = (np.arange(G) - (G - 1) / 2) * SPX; gx, gy = [q.ravel() for q in np.meshgrid(c, c)]; hf = 17.5
DIST = np.stack([gx + hf, gy + hf, hf - gx, hf - gy])   # 声ごとの、入ってくる辺からの距離（手前左・手前右・奥右・奥左）
az, el, D = np.radians(45), np.radians(E('EL', 27)), E('D', 80); tgt = np.array([0, 0, E('TZ', -4.5)]); org = tgt + D * np.array([-np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)])
fw = (tgt - org) / D; rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); F = E('FOC', 1.40) * W; ZF = E('ZF', -17.); WL = E('WL', 31.)
def proj(p): d = p - org; z = d @ fw; return W / 2 + F * (d @ rt) / z, H / 2 - F * (d @ up) / z, z
yy, xx = np.mgrid[0:H, 0:W]; ray = fw + ((xx + .5 - W / 2) / F)[..., None] * rt - ((yy + .5 - H / 2) / F)[..., None] * up
with np.errstate(divide='ignore'): tf = np.where(ray[..., 2] < 0, (ZF - org[2]) / ray[..., 2], 1e9); tx = (WL - org[0]) / ray[..., 0]; ty = (WL - org[1]) / ray[..., 1]
tx, ty = np.where(tx > 0, tx, 1e9), np.where(ty > 0, ty, 1e9); tm = np.minimum(np.minimum(tf, tx), ty); hit = org + ray * tm[..., None]; isf = tf <= tm
wall = np.where(tx < ty, .050, .039) * (.45 + .75 * np.exp(-((hit[..., 2] - 9) / 17) ** 2)) * (.62 + .38 * np.clip(np.minimum(abs(WL - hit[..., 0]) + abs(WL - hit[..., 1]), 26) / 26, 0, 1)); flo = .036 * np.exp(-((hit[..., 0] ** 2 + hit[..., 1] ** 2) / 42 ** 2)) + .009
edge = np.clip(np.minimum(np.where(isf, np.minimum(WL - hit[..., 0], WL - hit[..., 1]), hit[..., 2] - ZF), 5) / 5, 0, 1); BG = ((np.where(isf, flo, wall) * (.6 + .4 * edge))[..., None] * np.array([1., .985, .965])).astype(np.float32); MASKF = isf.astype(np.float32)[..., None]
NOISE = np.random.default_rng(0).random((H, W, 1)).astype(np.float32)
from fugue578 import NOTES, ENTRY, END, SUBJ; PRE = .4; SH = dict(S=0, A=5, T=12, B=17); IN = hf - 5.5; DEC = E('DEC', 2.3); EV = []; gx, gy = gx.astype(np.float32), gy.astype(np.float32); W0 = 2.1
for k, v in enumerate('SATB'):
    for t, d, m in NOTES[v]:
        s_ = (m + SH[v] - 71) * 1.25; p = [(-IN, -s_), (s_, -IN), (IN, s_), (-s_, IN)][k]; w = W0 * 2 ** ((67 - m) / 20); sub = ENTRY[v] <= t < ENTRY[v] + SUBJ or t >= END; a = (w / W0) ** .75 * (.62 + .38 * min(1, d / 4)) * (E('UP', 1.15) if sub else -E('DN', .85)); EV.append((PRE + t * U, *p, w, a))
        if d > 16: EV += [(PRE + (t + j) * U, *p, w, .55 * a) for j in range(4, int(d), 4)]   # 長い音は1拍ごとに小さく波を足す
EV.sort()
def field(t):
    z = np.zeros(G * G, np.float32); gl = np.zeros(G * G, np.float32)
    for t0, x, y, w, a in EV:
        q = t - t0
        if q < 0: break
        if q > 6.5: continue
        r = np.sqrt((gx - x) ** 2 + (gy - y) ** 2); s_ = (r - 8.2 * (w / W0) ** .5 * q) / w; e = np.exp(-.5 * s_ * s_); en = (1 - math.exp(-(q / .035) ** 2)) * math.exp(-q / DEC); z += (a * 1.9 * en) * (1 - .8 * s_ * s_) * e / np.sqrt(1 + r / 6)
        if q < .6: gl += np.exp(-(r / (.45 * w + .3)) ** 2) * (1 - math.exp(-(q / .015) ** 2)) * math.exp(-q / .13)
    return z.astype(float), gl.astype(float)
SH_ = np.zeros((H // 4, W // 4), np.float32); q_ = proj(np.array([(-hf, -hf, ZF), (hf, -hf, ZF), (hf, hf, ZF), (-hf, hf, ZF)])); cv2.fillConvexPoly(SH_, (np.stack(q_[:2], 1) / 4).astype(np.int32), 1.); BG *= 1 - .30 * cv2.resize(cv2.GaussianBlur(SH_, (0, 0), 14), (W, H))[..., None] * MASKF
def frame(t):
    z, gl = field(t); p = np.stack([gx, gy, z], 1).astype(float); X, Y, zc = proj(p); R = RB * F / zc; o = np.argsort(-zc).astype(np.int64); C = np.tile(np.array([.84, .82, .79]), (G * G, 1)); g = z.reshape(G, G); dy, dx = np.gradient(g, SPX)
    L = np.clip((.50 + .17 * np.clip(z, -3, 5) - .16 * (dx + dy).ravel()) * (1 + .9 * np.clip(gl, 0, 1.3)), .12, 2.1); L = np.ascontiguousarray(L); im = BG.copy()
    X3, Y3, z3 = proj(np.stack([gx, gy, 2 * ZF - z], 1)); rf = np.zeros_like(im); LIB.metal(P_(rf), H, W, P_(X3), P_(Y3), P_(ra := RB * F / z3), P_(C), P_(L), P_(wz := np.zeros(G * G)), P_(o), len(o)); im += .13 * cv2.GaussianBlur(rf, (0, 0), 3.2) * MASKF   # 床のうすい映りこみ
    LIB.metal(P_(im), H, W, P_(X), P_(Y), P_(R), P_(C), P_(L), P_(wa := np.full(G * G, E('WA', 0))), P_(o), len(o)); e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2)
    return (im[..., ::-1] * 255 + NOISE).clip(0, 255).astype(np.uint8)
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 60; N = int(LEN * fps); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', sys.argv[2], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); print('ok', N)
