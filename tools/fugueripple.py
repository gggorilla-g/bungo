# fugueripple.py — 小フーガ ト短調：音符1つが1滴。浮いた球の面に輪の波が広がって重なる（1/1 持ち主「音符に準拠したい」「美しさ欲しい」）
#   きまり：4つの声は四辺に1つずつ。辺に沿った位置＝音の高さ（どの声も主題は同じ並び、90度ずつ回した形）。音が鳴った瞬間、その場所が持ち上がり、輪になって広がる。低い音ほど波が長く大きい。重なりは足し算
#   使い方：fugueripple.py o.mp4 音.wav [fps] / fugueripple.py o.png 秒
import sys, os, subprocess, numpy as np, cv2
os.environ.update(HU='1', B0='-8', SP='60'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuguefloat import LIB, P_, ON, HT, FS, U, LEN, W, H, E, MET, COL
G = int(E('G', 36)); SPX = 1.; n = HT.shape[1]; SM = E('SM', 2.1) * U * FS; STEP = E('STEP', 1.) * U; AMP = E('AMP', .46); RB = E('RB', .27)
HS = np.stack([cv2.GaussianBlur(HT[k][None], (0, 0), SM)[0] for k in range(4)])   # 波の形：音の高さの線をなめらかにする
c = (np.arange(G) - (G - 1) / 2) * SPX; gx, gy = [q.ravel() for q in np.meshgrid(c, c)]; hf = (G - 1) / 2
DIST = np.stack([gx + hf, gy + hf, hf - gx, hf - gy])   # 声ごとの、入ってくる辺からの距離（手前左・手前右・奥右・奥左）
az, el, D = np.radians(45), np.radians(E('EL', 30)), E('D', 80); tgt = np.array([0, 0, E('TZ', -4.5)]); org = tgt + D * np.array([-np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)])
fw = (tgt - org) / D; rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); F = E('FOC', 1.40) * W; ZF = E('ZF', -17.); WL = E('WL', 31.)
def proj(p): d = p - org; z = d @ fw; return W / 2 + F * (d @ rt) / z, H / 2 - F * (d @ up) / z, z
yy, xx = np.mgrid[0:H, 0:W]; ray = fw + ((xx + .5 - W / 2) / F)[..., None] * rt - ((yy + .5 - H / 2) / F)[..., None] * up
with np.errstate(divide='ignore'): tf = np.where(ray[..., 2] < 0, (ZF - org[2]) / ray[..., 2], 1e9); tx = (WL - org[0]) / ray[..., 0]; ty = (WL - org[1]) / ray[..., 1]
tx, ty = np.where(tx > 0, tx, 1e9), np.where(ty > 0, ty, 1e9); tm = np.minimum(np.minimum(tf, tx), ty); hit = org + ray * tm[..., None]; isf = tf <= tm
wall = np.where(tx < ty, .050, .039) * (.45 + .75 * np.exp(-((hit[..., 2] - 9) / 17) ** 2)) * (.62 + .38 * np.clip(np.minimum(abs(WL - hit[..., 0]) + abs(WL - hit[..., 1]), 26) / 26, 0, 1)); flo = .036 * np.exp(-((hit[..., 0] ** 2 + hit[..., 1] ** 2) / 42 ** 2)) + .009
edge = np.clip(np.minimum(np.where(isf, np.minimum(WL - hit[..., 0], WL - hit[..., 1]), hit[..., 2] - ZF), 5) / 5, 0, 1); BG = ((np.where(isf, flo, wall) * (.6 + .4 * edge))[..., None] * np.array([1., .985, .965])).astype(np.float32); MASKF = isf.astype(np.float32)[..., None]
NOISE = np.random.default_rng(0).random((H, W, 1)).astype(np.float32)
from fugue578 import NOTES, END; PRE = .4; SH = dict(S=0, A=5, T=12, B=17); CS = E('CS', 8.5); IN = hf - E('IN', 5.5); DEC = E('DEC', 2.4); EV = []
for k, v in enumerate('SATB'):
    for t, d, m in NOTES[v]:
        s_ = (m + SH[v] - 71) * 1.25; p = [(-IN, -s_), (s_, -IN), (IN, s_), (-s_, IN)][k]; w = 2.15 * 2 ** ((67 - m) / 26); EV.append((PRE + t * U, k, *p, w, E('AMP', 1.05) * (w / 2.15) * (.62 + .38 * min(1, d / 4))))
        if d > 16: EV += [(PRE + (t + j) * U, k, *p, w, .55 * E('AMP', 1.05)) for j in range(4, int(d), 4)]   # 長い音は1拍ごとに小さく波を足す
EV.sort()
def field(t):
    z = np.zeros(G * G); tint = np.zeros((G * G, 3)); gl = np.zeros(G * G)
    for t0, k, x, y, w, a in EV:
        q = t - t0
        if q < 0: break
        if q > 6: continue
        r = np.hypot(gx - x, gy - y); s_ = (r - CS * q) / w; en = (1 - np.exp(-(q / .035) ** 2)) * np.exp(-q / DEC) / np.sqrt(1 + r / 6); z += a * 1.9 * (1 - .8 * s_ ** 2) * np.exp(-s_ ** 2 / 2) * en
        g = np.exp(-s_ ** 2 / 1.2) * (1 - np.exp(-(q / .02) ** 2)) * np.exp(-q / .8); tint += g[:, None] * COL[k]; gl += g
    return z, tint, gl
def frame(t):
    z, tint, gl = field(t); p = np.stack([gx, gy, z], 1); X, Y, zc = proj(p); R = RB * F / zc; o = np.argsort(-zc).astype(np.int64); a = np.clip(gl, 0, 1)[:, None] * 1.; C = np.ascontiguousarray(MET * (1 - a) + tint / np.maximum(gl, 1e-6)[:, None] * a); L = (.55 + .10 * z) * (1 + .55 * np.clip(gl, 0, 1.2)); L = np.clip(L, .3, 2)
    im = BG.copy(); sh = np.zeros((H // 4, W // 4), np.float32); X2, Y2, z2 = proj(np.stack([gx, gy, np.full(G * G, ZF)], 1))
    for x, y, r in zip(X2, Y2, RB * 1.5 * F / z2): cv2.ellipse(sh, ((x / 4, y / 4), (r / 2, r / 2 * .45), 0), 1., -1)
    im *= 1 - .30 * np.clip(cv2.resize(cv2.GaussianBlur(sh, (0, 0), 1.6), (W, H), interpolation=cv2.INTER_LINEAR), 0, 1)[..., None] * MASKF
    X3, Y3, z3 = proj(np.stack([gx, gy, 2 * ZF - z], 1)); rf = np.zeros_like(im); LIB.metal(P_(rf), H, W, P_(X3), P_(Y3), P_(ra := RB * F / z3), P_(C), P_(L), P_(wz := np.zeros(G * G)), P_(o), len(o)); im += .13 * cv2.GaussianBlur(rf, (0, 0), 3.2) * MASKF   # 床のうすい映りこみ
    LIB.metal(P_(im), H, W, P_(X), P_(Y), P_(R), P_(C), P_(L), P_(wa := np.full(G * G, E('WA', 0))), P_(o), len(o)); e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2)
    return (im[..., ::-1] * 255 + NOISE).clip(0, 255).astype(np.uint8)
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 60; N = int(LEN * fps); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', sys.argv[2], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); print('ok', N)
