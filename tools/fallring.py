# fallring.py — 落ちるカノンの作り直し：12個の球が輪になってはね、最後に全部そろう（1/2 持ち主「落ちるカノンをブラッシュアップ」「揃う気持ちよさ 楽曲は任せる 落ちるとか回るとかがやっぱり強い」）
#   きまり：T 秒のあいだに、球は順に 12, 13, … 23 回はねる。はねる高さは周期の2乗に比例（同じ重力）。音は着地の瞬間だけ、高さは今のカノン進行の和音の音。球をつなぐ輪は、そろうと完全な円に戻る
#   使い方：fallring.py o.mp4 [fps] / fallring.py o.png 秒
import sys, os, math, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as TK, kalimba as K
from fuguefloat import LIB, P_, W, H, E
from PIL import Image, ImageDraw
NB, CYC, INTRO, OUTRO = 12, E('CYC', 20), 1.1, 3.2; DUR = INTRO + CYC + OUTRO; PER = CYC / (12 + np.arange(NB)); HM = E('HM', 15.); G = 8 * HM / PER[0] ** 2; RR, RB = 10., .62
AN = np.pi * (.5 - 2 * np.arange(NB) / NB) + np.pi; BX, BY = RR * np.cos(AN), RR * np.sin(AN); CHL = CYC / 8
EV = sorted([(INTRO + n * PER[i], i) for i in range(NB) for n in range(12 + i + 1)])
def hgt(t):
    q = t - INTRO
    if q >= CYC - 1e-6: return np.zeros(NB)
    if q < 0: return np.full(NB, .5 * G * q * q)   # 最初は同じ高さから一緒に落ちる
    f = q % PER; return .5 * G * f * (PER - f)
def wav(p):
    a = TK.Audio(DUR, mat='wood', max_same=12, window=.012)
    for t, i in EV:
        ci = int((t - INTRO + 1e-6) // CHL) % 8; m = K.canon_tones(ci, 50, 112)[:NB][i]; al = t < INTRO + .01 or t > INTRO + CYC - .01; a.note(t, m, vel=(.62 + .25 * (1 - i / NB)) * (1.05 if al else .9), pan=.5 + .35 * BX[i] / RR, mat=('wood', 'bamboo', 'hollow')[i % 3])
    u = K.pad([(r, r + 12, f + 12) for r, _, f in K.CANON], CHL, DUR + .5, .035); return a.write(p, room=(.14, 1.1), under=np.concatenate([np.zeros(int(TK.SR * INTRO), np.float32), u])[:int(TK.SR * DUR)])
el, D, F = np.radians(E('EL', 31)), 140., E('FOC', 5.25) * W; tgt = np.array([0, 0, E('TZ', 3.2)]); org = tgt + D * np.array([0, -np.cos(el), np.sin(el)]); fw = (tgt - org) / D; rt = np.array([1., 0, 0]); up = np.cross(rt, fw)
def proj(p): d = p - org; z = d @ fw; return W / 2 + F * (d @ rt) / z, H / 2 - F * (d @ up) / z, z
yy, xx = np.mgrid[0:H, 0:W]; ray = fw + ((xx + .5 - W / 2) / F)[..., None] * rt - ((yy + .5 - H / 2) / F)[..., None] * up
def plane(z): h = org + ray * ((z - org[2]) / ray[..., 2])[..., None]; return h[..., 0], h[..., 1]
PX, PY = plane(0.); rad = np.hypot(PX, PY); DR, TH = 12.1, 1.15; rg = np.random.default_rng(5); nz = lambda sx, sy, s: cv2.GaussianBlur(rg.normal(size=(600, 600)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy) * s
TX = nz(26, 1.1, 2.6) + nz(60, 3, 4.5) + nz(8, .7, .7); ix = np.clip((PX / DR * .5 + .5) * 599, 0, 599).astype(np.float32); iy = np.clip((PY / DR * .5 + .5) * 599, 0, 599).astype(np.float32); gr = cv2.remap(TX, ix, iy, cv2.INTER_LINEAR)
base = np.array([.120, .052, .022]) * (1 + .42 * np.clip(gr, -1.6, 1.6))[..., None] * (1.12 - .25 * (rad / DR) ** 2 + .16 * np.clip(PY / DR, -1, 1))[..., None]
for r0, w, k in ((RR, .95, .80), (DR - .45, .05, .6)): base = base * (1 - (1 - k) * np.clip(1.5 - abs(rad - r0) / w * 1.5, 0, 1))[..., None]   # 球の通り道のくぼみと縁の線
BG = np.array([.006, .005, .0045]) + np.exp(-(((xx - W / 2) / 620) ** 2 + ((yy - 980) / 820) ** 2))[..., None] * np.array([.016, .011, .008]); m = np.clip((DR - rad) * 24 + .5, 0, 1)
for s in range(48, 0, -1):   # 円盤の厚み
    qx, qy = plane(-TH * s / 48); mm = np.clip((DR - np.hypot(qx, qy)) * 24 + .5, 0, 1)[..., None]; BG = BG * (1 - mm) + mm * np.array([.060, .025, .011]) * (.45 + .55 * (1 - s / 48)) * (.75 + .35 * np.clip(-qx / DR, -1, 1))[..., None]
sh = np.zeros((H, W), np.float32); cx, cy, _ = proj(np.array([0, 0, -TH - 1.4])); cv2.ellipse(sh, (int(cx), int(cy)), (560, 300), 0, 0, 360, 1, -1)
BG = (BG * (1 - m[..., None]) + base * m[..., None]).astype(np.float32); MASK = m.astype(np.float32)
CB = np.array([.92, .52, .15]); NOISE = np.random.default_rng(0).random((H, W, 1)).astype(np.float32); LAST = [np.array([t for t, j in EV if j == i]) for i in range(NB)]
DI = [np.hypot(PX - BX[i], PY - BY[i]).astype(np.float32) for i in range(NB)]; BOX = []
for i in range(NB): r_ = np.nonzero(DI[i] < 4.2); BOX.append((slice(r_[0].min(), r_[0].max() + 1), slice(r_[1].min(), r_[1].max() + 1)))
def txt(lines):
    im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
    for y, t, s, b, v in lines: dr.text((W / 2, y), t, font=TK.fnt(s) if b else TK.fnt(s, False), fill=v, anchor='mm')
    return np.array(im, np.float32)[..., None] / 255
TT = txt([(142, 'Canon in D', 38, 1, 225), (190, 'カノン進行', 32, 1, 215), (230, 'J. Pachelbel   ·   Kanon in D-Dur', 23, 0, 165)]); CT = {}
def frame(t):
    h = hgt(t); im = BG.copy(); q = t - INTRO
    for i in range(NB):
        b = BOX[i]; d = DI[i][b]; s = .30 + .10 * h[i]; k = .72 / (1 + .22 * h[i]) ; im[b] *= (1 - k * np.exp(-(d / (RB + s)) ** 2 * 1.3) * MASK[b])[..., None]; l = LAST[i][LAST[i] <= t + 1e-9]
        if len(l): a = math.exp(-(t - l[-1]) / .16); w_ = .9 + 2.2 * (t - l[-1]); im[b] += (a * .17 * np.exp(-(d / w_) ** 2) * MASK[b])[..., None] * np.array([1., .58, .22], np.float32)
    Z = RB + h; n = 20; s = np.arange(n) / n; L = []
    for i in range(NB):   # 球を通るなめらかな輪（閉じた曲線）
        P = [np.array([BX[j % NB], BY[j % NB], Z[j % NB]]) for j in (i - 1, i, i + 1, i + 2)]; zc_ = .5 * (2 * P[1][2] + (P[2][2] - P[0][2]) * s + (2 * P[0][2] - 5 * P[1][2] + 4 * P[2][2] - P[3][2]) * s ** 2 + (3 * P[1][2] - P[0][2] - 3 * P[2][2] + P[3][2]) * s ** 3); aa = AN[i] - 2 * np.pi / NB * s; L.append(np.stack([RR * np.cos(aa), RR * np.sin(aa), np.maximum(zc_, RB * .6)], 1))
    L = np.concatenate(L); lx, ly, lz = proj(L); pt = np.stack([lx, ly], 1); lay = np.zeros((H, W), np.uint8); bk = L[:, 1]
    for i in range(len(pt)): j = (i + 1) % len(pt); cv2.line(lay, tuple((pt[i] * 16).astype(int).tolist()), tuple((pt[j] * 16).astype(int).tolist()), int(190 - 45 * bk[i] / RR), 4, cv2.LINE_AA, 4)
    a = lay.astype(np.float32)[..., None] / 255; im = im * (1 - a) + a * np.array([.62, .44, .22], np.float32)
    p = np.stack([BX, BY, Z], 1); X, Y, zc = proj(p); R = RB * F / zc; o = np.argsort(-zc).astype(np.int64); C = np.tile(CB, (NB, 1)); lit = np.array([math.exp(-max(0, t - (l[l <= t + 1e-9][-1] if (l <= t + 1e-9).any() else -9)) / .15) for l in LAST]); Lm = np.ascontiguousarray((.95 - .10 * BY / RR) * (1 + .45 * lit)); w0 = np.zeros(NB); im = np.ascontiguousarray(im.astype(np.float32))
    LIB.metal(P_(im), H, W, P_(X), P_(Y), P_(R), P_(C), P_(Lm), P_(w0), P_(o), NB); e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2); im = im + (np.array([.96, .935, .89]) - im) * TT
    c = math.ceil(CYC - max(0, q) - 1e-6)
    if 0 <= q < CYC:
        if c not in CT: CT[c] = txt([(322, f'揃うまで {c}', 50, 1, 235)])
        im = im + (np.array([.96, .935, .89]) - im) * CT[c]
    return (im[..., ::-1] * 255 + NOISE).clip(0, 255).astype(np.uint8)
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    fps = int(sys.argv[2]) if len(sys.argv) > 2 else 60; N = int(DUR * fps); w_ = sys.argv[1] + '.wav'; wav(w_); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', w_, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-t', f'{N / fps:.3f}', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); os.remove(w_); print('ok', N, '着地', len(EV))
