# fuguestars.py — （fuguekeys.py に、主題の音だけが宙に残る球を足した版。1/2 持ち主「この曲の特徴がもう少しアピールできるといい」）
# 元： 小フーガ ト短調：鍵盤の並びの球から波紋が出る面（1/2 持ち主「音楽的ルールがもう少しわかると気持ちいい」）
#   きまり：横＝音の高さ（半音1つ＝球1列、左が低い）。手前に鍵盤の並びの球（白鍵＝白、黒鍵＝黒）。弾いた鍵が沈み、真うしろから波紋が出る。1オクターブ上がると波の長さが半分。長い波ほど速い（速さは波長の平方根に比例）。重なりは足し算
#   使い方：fuguekeys.py o.mp4 音.wav [fps] / fuguekeys.py o.png 秒
import sys, os, math, subprocess, numpy as np, cv2
os.environ.update(HU='1', B0='-8', SP='60'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuguefloat import LIB, P_, ON, HT, FS, U, LEN, W, H, E, MET, COL
LEN = LEN + 2.4; M0, M1 = 36, 84; NC = M1 - M0 + 1; NR = int(E('NR', 62)); SPX = .74; RB = E('RB', .215); hx = (NC - 1) / 2 * SPX; YF = -22.; cx_ = (np.arange(NC) - (NC - 1) / 2) * SPX
gx, gy = [q.ravel() for q in np.meshgrid(cx_, YF + np.arange(NR) * SPX)]; hf = hx
az, el, D = 0., np.radians(E('EL', 31)), E('D', 84); tgt = np.array([0, E('TY', -2.), E('TZ', 5.2)]); org = tgt + D * np.array([0, -np.cos(el), np.sin(el)])
fw = (tgt - org) / D; rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); F = E('FOC', 1.50) * W; ZF = E('ZF', -17.); WL = E('WL', 34.)
def proj(p): d = p - org; z = d @ fw; return W / 2 + F * (d @ rt) / z, H / 2 - F * (d @ up) / z, z
yy, xx = np.mgrid[0:H, 0:W]; ray = fw + ((xx + .5 - W / 2) / F)[..., None] * rt - ((yy + .5 - H / 2) / F)[..., None] * up
with np.errstate(divide='ignore'): tf = np.where(ray[..., 2] < 0, (ZF - org[2]) / ray[..., 2], 1e9); tx = (np.where(ray[..., 0] > 0, WL, -WL) - org[0]) / ray[..., 0]; ty = (WL - org[1]) / ray[..., 1]
tx, ty = np.where(tx > 0, tx, 1e9), np.where(ty > 0, ty, 1e9); tm = np.minimum(np.minimum(tf, tx), ty); hit = org + ray * tm[..., None]; isf = tf <= tm
wall = np.where(tx < ty, .036, .046) * (.45 + .75 * np.exp(-((hit[..., 2] - 9) / 17) ** 2)) * (.62 + .38 * np.clip(np.minimum(abs(WL - abs(hit[..., 0])) + abs(WL - hit[..., 1]), 26) / 26, 0, 1)); flo = .036 * np.exp(-((hit[..., 0] ** 2 + hit[..., 1] ** 2) / 42 ** 2)) + .009
edge = np.clip(np.minimum(np.where(isf, np.minimum(WL - abs(hit[..., 0]), WL - hit[..., 1]), hit[..., 2] - ZF), 5) / 5, 0, 1); BG = ((np.where(isf, flo, wall) * (.6 + .4 * edge))[..., None] * np.array([1., .985, .965])).astype(np.float32); MASKF = isf.astype(np.float32)[..., None]
NOISE = np.random.default_rng(0).random((H, W, 1)).astype(np.float32)
from fugue578 import NOTES, ENTRY, END; PRE = .4; DEC = E('DEC', 2.2); EV = []; WN = [0, .5, 1, 1.5, 2, 3, 3.5, 4, 4.5, 5, 5.5, 6]; KEYX = lambda m: ((m // 12 - 3) * 7 + WN[m % 12] - 14) * (2 * hx / 28); gx, gy = gx.astype(np.float32), gy.astype(np.float32); W0 = 2.1
for k, v in enumerate('SATB'):
    for t, d, m in NOTES[v]:
        sub = ENTRY[v] <= t < ENTRY[v] + 76; n_ = int(d * 2) if d > 16 else 1   # 長い音（楽譜はトリル）は、音と同じ 32分音符ごとの連打
        for i in range(n_):
            q = m + i % 2; w = W0 * 2 ** ((67 - q) / 12); a = E('AMP', 1.45) * (w / W0) ** .5 * (.65 + .35 * min(1, d / 4)) * (1 if i == 0 or n_ == 1 else .42); EV.append((PRE + (t + i / 2) * U, KEYX(q), YF, w, a, q, d * U if n_ == 1 else .5 * U, 1. if sub else .0))
EV.sort(); BLK = np.array([(M0 + c) % 12 in (1, 3, 6, 8, 10) for c in range(NC)]); KX = np.array([KEYX(M0 + c) for c in range(NC)]); KY = np.where(BLK, YF - 2.2, YF - 3.5); KZ = np.where(BLK, .75, 0.); KR = np.where(BLK, .42, .56); KC = np.where(BLK[:, None], np.array([.05, .05, .055]), np.array([.93, .91, .88]))
def field(t):
    z = np.zeros(len(gx), np.float32); gl = np.zeros(len(gx), np.float32); key = np.zeros(NC); lit = np.zeros(NC)
    for t0, x, y, w, a, m, d, sub in EV:
        q = t - t0
        if q < 0: break
        if q > 6.5: continue
        r = np.sqrt((gx - x) ** 2 + (gy - y) ** 2); s_ = (r - 8.2 * (w / W0) ** .5 * q) / w; e = np.exp(-.5 * s_ * s_); en = (1 - math.exp(-(q / .035) ** 2)) * math.exp(-q / DEC); z += (a * 1.9 * en) * (1 - .8 * s_ * s_) * e / np.sqrt(1 + r / 6)
        kv = (1 - math.exp(-(q / .02) ** 2)) * (1 if q < d - .05 else math.exp(-(q - d + .05) / .07)); key[m - M0] = max(key[m - M0], kv); lit[m - M0] = max(lit[m - M0], kv * (.28 + .72 * sub))
        if q < .6: gl += (.45 + .55 * sub) * np.exp(-(r / (.45 * w + .3)) ** 2) * (1 - math.exp(-(q / .015) ** 2)) * math.exp(-q / .13)
    return z.astype(float), gl.astype(float), key, lit
PY_ = YF - 3.5   # 主題の球：弾いた鍵の真上へ上がり、入りからの時刻の順に上から並んで残る
def zat(Y): A_ = (H / 2 - Y) / F; b0 = np.array([0, PY_, 0.]) - org; return (A_ * (b0 @ fw) - b0 @ up) / (up[2] - A_ * fw[2])
HEAD = int(E('HEAD', 36)); BH, BG_ = E('BH', 92), E('BG', 22); STAR, VID = [], []   # 主題の出だし（2小節ちょっと、12音）。声が入るたびに1段下へ
for k, v in enumerate('SATB'):
    for t, d, m in NOTES[v]:
        if ENTRY[v] <= t < ENTRY[v] + HEAD - 4 + .1: STAR.append((PRE + t * U, KEYX(m), zat(E('Y0', 368) + k * (BH + BG_) + (t - ENTRY[v]) / (HEAD - 4) * BH), .20 + .075 * min(d, 6) ** .6)); VID.append(k)
STAR = np.array(STAR); VID = np.array(VID)
from PIL import Image, ImageDraw; import trendkit as TK
def _txt(c):
    im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
    for y, tx, sz, b, v in ((142, 'Fugue in G minor, BWV 578', 36, 1, 225), (188, '小フーガ ト短調', 32, 1, 215), (228, 'J. S. Bach   ·   Kleine Fuge g-Moll', 23, 0, 165), (300, ('1st', '2nd', '3rd', '4th')[c - 1] + ' voice', 40, 1, 225)): dr.text((W / 2, y), tx, font=TK.fnt(sz) if b else TK.fnt(sz, False), fill=v, anchor='mm')
    return np.array(im, np.float32)[..., None] / 255
TXT = [_txt(c) for c in (1, 2, 3, 4)]; ENT = sorted(PRE + x * U for x in ENTRY.values())
def frame(t):
    z, gl, key, lit = field(t); g = z.reshape(NR, NC); dy, dx = np.gradient(g, SPX); L = np.clip((.50 + .17 * np.clip(z, -3, 5) - .15 * dx.ravel() - .10 * dy.ravel()) * (1 + .7 * np.clip(gl, 0, 1.3)), .12, 2.1)
    P3 = np.concatenate([np.stack([gx, gy, z], 1), np.stack([KX, KY, KZ - .9 * key], 1)]).astype(float); RR = np.concatenate([np.full(len(gx), RB), KR]); C = np.ascontiguousarray(np.concatenate([np.tile([.84, .82, .79], (len(gx), 1)), KC])); L = np.concatenate([L, (.56 + 1.5 * lit) * np.where(BLK, 1.5, 1)])
    q = t - STAR[:, 0]; on = q > 0; S_ = STAR[on]; q = q[on]; u = np.clip(q / .55, 0, 1); u = 1 - (1 - u) ** 3; zz = S_[:, 2] * u
    P3 = np.concatenate([P3, np.stack([S_[:, 1], np.full(len(S_), PY_), zz], 1)]); RR = np.concatenate([RR, S_[:, 3]]); C = np.ascontiguousarray(np.concatenate([C, np.tile([.95, .93, .90], (len(S_), 1))])); L = np.concatenate([L, .95 + .9 * np.exp(-q / .5)])
    X, Y, zc = proj(P3); R = RR * F / zc; o = np.argsort(-zc).astype(np.int64); n0 = np.zeros(len(P3)); im = BG.copy(); Q = P3.copy(); Q[:, 2] = 2 * ZF - Q[:, 2]; X3, Y3, z3 = proj(Q); rf = np.zeros_like(im)
    LIB.metal(P_(rf), H, W, P_(X3), P_(Y3), P_(ra := RR * F / z3), P_(C), P_(L), P_(n0), P_(o), len(o)); im += .11 * cv2.GaussianBlur(rf, (0, 0), 3.2) * MASKF; ns = len(S_); sx, sy = X[-ns:] if ns else X[:0], Y[-ns:] if ns else Y[:0]; lay = np.zeros((H, W), np.uint8)
    for i in range(1, ns):   # 順番をつなぐ細い線
        if VID[i] == VID[i - 1]: cv2.line(lay, (int(sx[i - 1] * 16), int(sy[i - 1] * 16)), (int(sx[i] * 16), int(sy[i] * 16)), 255, 2, cv2.LINE_AA, 4)
    im += (lay.astype(np.float32) / 255 * .22)[..., None]; LIB.metal(P_(im), H, W, P_(X), P_(Y), P_(R), P_(C), P_(L), P_(n0), P_(o), len(o))
    e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2)
    im = im + (np.array([.96, .945, .92]) - im) * TXT[max(0, sum(t >= x for x in ENT) - 1)]
    return (im[..., ::-1] * 255 + NOISE).clip(0, 255).astype(np.uint8)
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 60; N = int(LEN * fps); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', sys.argv[2], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-af', 'apad', '-t', f'{N / fps:.3f}', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); print('ok', N)
