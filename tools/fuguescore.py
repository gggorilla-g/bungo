# fuguescore.py — 小フーガ ト短調：面がそのまま楽譜になる浮く球（1/1 持ち主「音符に準拠したい」）
#   きまり：横＝音の高さ（半音1つ＝球1列、左が低い）、奥行き＝時間（16分音符1つ＝球1行、手前が今）。1つの音が鳴ると、その高さの球が手前で跳ね上がり、音の長さぶんの尾根になって奥へ流れる。色つき＝主題
#   使い方：fuguescore.py o.mp4 音.wav [fps] / fuguescore.py o.png 秒
import sys, os, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fugue578 import NOTES, ENTRY, END, SUBJ
from fuguefloat import LIB, P_, FS, U, LEN, W, H, E, MET, COL
PRE = .4; M0, M1 = 36, 84; NC = M1 - M0 + 1; NR = int(E('NR', 60)); SY = E('SY', 1.0); RB = E('RB', .31); AMP = E('AMP', 2.9); n = int((LEN + 1) * FS); tt = np.arange(n) / FS
KER = np.exp(-.5 * (np.arange(-4, 5) / E('SX', 1.15)) ** 2)   # となりの球への広がり（面に見せる）
Z = np.zeros((n, NC), np.float32); CT = np.zeros((n, NC, 3), np.float32); BW = np.zeros((n, NC), np.float32); GL = np.zeros((n, NC), np.float32)
for k, v in enumerate('SATB'):
    for t, d, m in NOTES[v]:
        a = PRE + t * U; b = a + d * U; i0, i1 = int(a * FS), min(n, int((b + .5) * FS)); q = tt[i0:i1] - a
        if t >= END: b = LEN + 9; i1 = n; q = tt[i0:i1] - a
        up = 1 - np.exp(-(q / .018) ** 2); e = up * (.80 + .20 * np.exp(-q / .14)) * np.where(q > b - a - .03, np.exp(-np.maximum(0, q - (b - a - .03)) / .045), 1)
        sub = 1. if ENTRY[v] <= t < ENTRY[v] + SUBJ else .0
        for o in range(-4, 5):
            c = m - M0 + o
            if 0 <= c < NC:
                h = (e * KER[o + 4]).astype(np.float32); new = h > Z[i0:i1, c]; Z[i0:i1, c][new] = h[new]; CT[i0:i1, c][new] = COL[k]; BW[i0:i1, c][new] = h[new] * sub; GL[i0:i1, c] = np.maximum(GL[i0:i1, c], KER[o + 4] * up * np.exp(-q / .15))
rw, cl = [q.ravel() for q in np.meshgrid(np.arange(NR), np.arange(NC), indexing='ij')]; gx = (cl - (NC - 1) / 2) * 1.; gy = (rw - (NR - 1) / 2) * SY
az, el, D = np.radians(E('AZ', 9)), np.radians(E('EL', 43)), E('D', 104); tgt = np.array([0, 0, E('TZ', -6.)]); org = tgt + D * np.array([-np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)])
fw = (tgt - org) / D; rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); F = E('FOC', 1.44) * W; ZF = E('ZF', -24.); WL = E('WL', 52.)
def proj(p): d = p - org; z = d @ fw; return W / 2 + F * (d @ rt) / z, H / 2 - F * (d @ up) / z, z
yy, xx = np.mgrid[0:H, 0:W]; ray = fw + ((xx + .5 - W / 2) / F)[..., None] * rt - ((yy + .5 - H / 2) / F)[..., None] * up
with np.errstate(divide='ignore'): tf = np.where(ray[..., 2] < 0, (ZF - org[2]) / ray[..., 2], 1e9); tx = (WL - org[0]) / ray[..., 0]; ty = (WL - org[1]) / ray[..., 1]
tx, ty = np.where(tx > 0, tx, 1e9), np.where(ty > 0, ty, 1e9); tm = np.minimum(np.minimum(tf, tx), ty); hit = org + ray * tm[..., None]; isf = tf <= tm
wall = np.where(tx < ty, .050, .039) * (.45 + .75 * np.exp(-((hit[..., 2] - 9) / 17) ** 2)) * (.62 + .38 * np.clip(np.minimum(abs(WL - hit[..., 0]) + abs(WL - hit[..., 1]), 26) / 26, 0, 1)); flo = .036 * np.exp(-((hit[..., 0] ** 2 + hit[..., 1] ** 2) / 60 ** 2)) + .009
edge = np.clip(np.minimum(np.where(isf, np.minimum(WL - hit[..., 0], WL - hit[..., 1]), hit[..., 2] - ZF), 5) / 5, 0, 1); BG = ((np.where(isf, flo, wall) * (.6 + .4 * edge))[..., None] * np.array([1., .985, .965])).astype(np.float32); MASKF = isf.astype(np.float32)[..., None]
NOISE = np.random.default_rng(0).random((H, W, 1)).astype(np.float32)
def frame(t):
    i = ((t - rw * U) * FS).astype(int); ok = i >= 0; i = np.clip(i, 0, n - 1); h = np.where(ok, Z[i, cl], 0.); z = AMP * h.astype(float); a = np.clip(np.where(ok, BW[i, cl], 0) * 1.7, 0, 1)[:, None]; gl = np.where(ok & (rw < 2), GL[i, cl], 0)
    p = np.stack([gx, gy, z], 1); X, Y, zc = proj(p); R = RB * F / zc; o = np.argsort(-zc).astype(np.int64); C = np.ascontiguousarray((MET * (1 - a) + CT[i, cl] * a).astype(np.float64)); L = (.30 + .62 * np.clip(h * 1.5, 0, 1)) * (1 + .7 * gl); L = np.ascontiguousarray(L.astype(np.float64)); gxy = len(gx)
    im = BG.copy(); sh = np.zeros((H // 4, W // 4), np.float32); X2, Y2, z2 = proj(np.stack([gx, gy, np.full(gxy, ZF)], 1))
    for x, y, r in zip(X2, Y2, RB * 1.5 * F / z2): cv2.ellipse(sh, ((x / 4, y / 4), (r / 2, r / 2 * .45), 0), 1., -1)
    im *= 1 - .30 * np.clip(cv2.resize(cv2.GaussianBlur(sh, (0, 0), 1.6), (W, H), interpolation=cv2.INTER_LINEAR), 0, 1)[..., None] * MASKF
    X3, Y3, z3 = proj(np.stack([gx, gy, 2 * ZF - z], 1)); rf = np.zeros_like(im); LIB.metal(P_(rf), H, W, P_(X3), P_(Y3), P_(ra := RB * F / z3), P_(C), P_(L), P_(wz := np.zeros(gxy)), P_(o), len(o)); im += .13 * cv2.GaussianBlur(rf, (0, 0), 3.2) * MASKF   # 床のうすい映りこみ
    LIB.metal(P_(im), H, W, P_(X), P_(Y), P_(R), P_(C), P_(L), P_(wa := np.zeros(gxy)), P_(o), len(o)); e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2)
    return (im[..., ::-1] * 255 + NOISE).clip(0, 255).astype(np.uint8)
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 60; N = int(LEN * fps); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', sys.argv[2], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); print('ok', N)
