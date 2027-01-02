# canonrank.py — 列のカノン（試作）。1/2 持ち主「坂カノンの次の案 めっちゃ球増やす？」「音だけだとわかん」
#   27個の声を重ねる形は 12/30 に「音が汚い」で没。ここでは声は3つのまま、1つの声＝横一列の玉にして数だけ増やす。入ってくる列は 1, 2, 4, 8, 16, 16, 16 個
#   坂＝カノンの旋律の頭の6小節（32音、canonfull.py の楽譜データ）。列は2小節おきに入る。板の奥行き＝音の長さなので列は一定の速さで下りる
#   使い方：canonrank.py o.mp4 / o.png 秒  ／ canonrank.py clash
import sys, os, math, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canonfull as F
if sys.argv[1] == 'clash':   # N 声を2小節おきに重ねたとき、半音（または長7度・短9度）でぶつかる音が鳴っている時間の割合
    n1 = F.notes(1.0)
    at = np.full(int(round((n1[-1][0] + n1[-1][1]) * 8)), -1)
    for t, _, d, m in n1: at[int(round(t * 8)):int(round((t + d) * 8))] = m
    for N in (2, 3, 4, 5, 8, 16, 27):
        for nm, hi in (('はじめから', N), ('曲全体の平均', len(at) // 64)):
            r = []
            for s in range(0, max(1, hi - N + 1)):
                v = np.array([at[64 * (s + k):64 * (s + k) + 64] for k in range(N)]); c = np.zeros(64, bool)
                for a in range(N):
                    for b in range(a): c |= (v[a] >= 0) & (v[b] >= 0) & np.isin(abs(v[a] - v[b]) % 12, (1, 11))
                r.append(c.mean())
            print(N, nm, round(100 * float(np.mean(r))), '%')
    sys.exit()
import trendkit as TK, kalimba as K
W, H, FPS = 720, 1280, 30; E = lambda k, d: float(os.environ.get(k, d)); Q = .6; P = 8 * Q; NP = 3
NT = [n for n in F.notes(Q) if n[0] < NP * P - 1e-6]; TT = np.array([n[0] for n in NT]); DU = np.array([n[1] for n in NT]); MI = np.array([n[3] for n in NT]); NK = len(NT)
CNT = [1, 2, 4, 8, 16, 16, 16]; T0 = .7; DUR = T0 + P * len(CNT) + .2
SP, DRP, GAP = E('SP', 1.5), E('DRP', .75), 1.0; HWI = 8.9; RB = .44; VZ, VY = SP / Q, DRP / Q   # 1秒あたり進む距離・下がる高さ
G = 8 * E('HOP', 2.4) / Q ** 2; L = NP * P * VZ
pz = lambda t: t * VZ; py = lambda t: -t * VY
C0 = np.array([0, E('CAMY', 18), L + E('CAMZ', 24)]); AT = np.array([0, -NP * P * VY * .54, L * E('ATZ', .53)]); fw = (AT - C0) / np.linalg.norm(AT - C0); rt = np.array([1., 0, 0]); up = np.cross(rt, fw); up *= np.sign(up[1]); FL = E('FL', 1438)
def pr(x, y, z): d = np.stack(np.broadcast_arrays(x, y, z), -1).astype(float) - C0; w = d @ fw; return W / 2 + FL * (d @ rt) / w, E('CY', 650) - FL * (d @ up) / w, w
rg = np.random.default_rng(3); SS = 2
def plank(k):
    z0 = pz(TT[k]) - SP * .46; z1 = z0 + DU[k] * VZ * .88; y = py(TT[k]); th = .5; tone = (MI[k] - MI.min()) / (MI.max() - MI.min()); base = np.array([.33, .165, .075]) * (1 - tone) + np.array([.60, .36, .18]) * tone
    tx = cv2.GaussianBlur(rg.normal(size=(120, 700)).astype(np.float32), (0, 0), sigmaX=45, sigmaY=1.1); tx = tx / tx.std(); tx2 = cv2.GaussianBlur(rg.normal(size=(120, 700)).astype(np.float32), (0, 0), sigmaX=90, sigmaY=6); g = 1 + .11 * tx + .10 * tx2 / tx2.std(); u = np.linspace(-1, 1, 700)[None]; v = np.linspace(0, 1, 120)[:, None]
    top = (base * (g * (1.05 - .22 * u ** 2) * (.80 + .25 * v) + .35 * np.exp(-((1 - v) / .035) ** 2))[..., None]).astype(np.float32); fr = (base * .42 * (g * (1.0 - .2 * u ** 2) * (1.1 - .7 * v))[..., None]).astype(np.float32)
    q = [pr(np.array([-HWI, HWI, HWI, -HWI]), *yz)[:2] for yz in ((np.array([y, y, y, y]), np.array([z0, z0, z1, z1])), (np.array([y, y, y - th, y - th]), np.array([z1] * 4)))]; allp = np.hstack(q); x0, y0 = np.floor(allp.min(1)).astype(int) - 3; x1, y1 = np.ceil(allp.max(1)).astype(int) + 3; out = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS, 4), np.float32)
    for im, (px, pyy) in ((fr, q[1]), (top, q[0])):
        dst = (np.stack([px - x0, pyy - y0], 1) * SS).astype(np.float32); M = cv2.getPerspectiveTransform(np.float32([[0, 0], [700, 0], [700, 120], [0, 120]]), dst); a = cv2.warpPerspective(np.dstack([im, np.ones(im.shape[:2], np.float32)]), M, (out.shape[1], out.shape[0]), flags=cv2.INTER_LINEAR); out = out * (1 - a[..., 3:]) + a
    o = cv2.resize(out, None, fx=1 / SS, fy=1 / SS, interpolation=cv2.INTER_AREA); al = o[..., 3:]; o[..., :3] = np.where(al > .003, o[..., :3] / np.maximum(al, .003), 0); return o, (x0 + x1) / 2, (y0 + y1) / 2, pr(0, y, z0)[2], pr(0, y, (z0 + z1) / 2)
PL = [plank(k) for k in range(NK)]; yy, xx = np.mgrid[0:H, 0:W]; BG = (np.array([.012, .010, .009]) + np.exp(-(((xx - W / 2) / 420) ** 2 + ((yy - 620) / 560) ** 2))[..., None] * np.array([.034, .024, .017])).astype(np.float32)
PAL = [(238, 128, 150), (246, 170, 104), (240, 214, 112)]; SPR = [TK.sprite(c, 30) for c in PAL]; SH = np.zeros((64, 64, 4), np.float32); _y, _x = np.mgrid[-1:1:64j, -1:1:64j]; SH[..., 3] = np.exp(-(_x ** 2 + _y ** 2) * 4)
SC = lambda sp, w, h: cv2.resize(sp, (max(3, int(round(w))), max(3, int(round(h)))), interpolation=cv2.INTER_AREA)
lin = lambda c: (np.array(c) / 255.) ** 2.2
FT = [TK.fnt(s) for s in (26, 21, 15)]
from PIL import Image, ImageDraw
_t = Image.new('L', (W, H), 0); _d = ImageDraw.Draw(_t)
for s, yv, f, v in (('Canon in D', 76, FT[0], 235), ('パッヘルベルのカノン', 106, FT[1], 215), ('J. Pachelbel  ·  Kanon in D-Dur', 130, FT[2], 130)): _d.text((W / 2, yv), s, font=f, fill=v, anchor='mm')
TXT = np.asarray(_t, np.float32)[..., None] / 255
def frame(t):
    im = BG.copy(); lit = np.zeros(NK); dip = np.zeros(NK); act = []
    for r, n in enumerate(CNT):
        tau = t - T0 - r * P
        if tau < -.75 or tau > NP * P + .8: continue
        act.append((r, n, tau))
        for k in range(NK):
            e = tau - TT[k]
            if 0 <= e < 1.6: s = .35 + .65 * math.sqrt(n / 16); lit[k] = max(lit[k], s * math.exp(-e / .28)); dip[k] = max(dip[k], s * math.exp(-e / .16) * math.sin(min(1, e / .05) * math.pi / 2))
    for k in range(NK):
        o, cx, cy, _, c = PL[k]; oo = o
        if lit[k] > .01: oo = o.copy(); oo[..., :3] = o[..., :3] * (1 + 1.0 * lit[k]) + np.array([.10, .055, .02], np.float32) * lit[k]
        TK.blit(im, oo, cx, cy + dip[k] * .30 * FL / c[2], 1.)
    for r, n, tau in sorted(act, key=lambda a: a[2]):
        k = int(np.searchsorted(TT, tau + 1e-9, 'right')) - 1; xs = (np.arange(n) - (n - 1) / 2) * 1.06; 
        if k < 0: y = py(0) + .5 * G * 0 + 26 * tau * tau; z = pz(0); gy, sq, e = py(0), 0, 9
        elif tau >= NP * P: e = tau - NP * P; y = py(NP * P) - 14 * e - 30 * e * e; z = pz(NP * P) + VZ * e; gy, sq = None, 0
        else: e = tau - TT[k]; d = DU[k]; u = e / d; y = py(TT[k]) * (1 - u) + py(TT[k] + d) * u + .5 * G * e * (d - e); z = pz(tau); k2 = k if u < .5 or k == NK - 1 else k + 1; gy, sq = py(TT[k2]), .16 * math.exp(-e / .045)
        if gy is not None:
            gx, gyy, w = pr(xs, gy + .02, z); h = max(0, y - gy)
            for X, Y in zip(gx, gyy): s = FL / w[0] * RB * (2.5 + .5 * h); TK.blit(im, SC(SH, s * 1.25, s * .62), X, Y, .62 / (1 + .55 * h))
        X_, Y_, w = pr(xs, y + RB, z); s = FL / w[0] * RB * SPR[0].shape[0] / 30; al = 1. if tau < NP * P else max(0, 1 - e / .7); sp = SC(SPR[r % 3], s * (1 + sq * .5), s * (1 - sq))
        for X, Y in zip(X_, Y_): TK.blit(im, sp, X, Y + s * sq * .3, al)
    return im, 0
def out8(im): im = im * (1 - TXT) + TXT * np.array([.95, .90, .80], np.float32); return (np.clip(im, 0, 1) ** (1 / 1.0) * 255 + .5).astype(np.uint8)
# 画面の値はそのまま（sRGB の値で描いている）
def wav(p):
    a = TK.Audio(DUR + 1.5, mat='rosewood', max_same=8, window=.012)
    for r, n in enumerate(CNT):
        for t, d, m in zip(TT, DU, MI):
            T = T0 + r * P + t; v = (.52 + .22 * math.sqrt(n / 16)) * (1. if d > .5 else .86); a.note(T, m, v, .5 + (.22 * (r % 3 - 1)))
            if n >= 8: a.note(T, m - 12, v * .50, .5)   # 8個以上の列は、1オクターブ下を小さく足して厚くする
    u = K.pad([(r, r + 12, f + 12) for r, _, f in K.CANON], Q, P * len(CNT) + 1.5, .035); return a.write(p, room=(.10, .9), under=np.concatenate([np.zeros(int(TK.SR * T0), np.float32), u])[:int(TK.SR * (DUR + 1.5))])
if __name__ == '__main__':
    o = sys.argv[1]
    if o.endswith('.png'):
        cv2.imwrite(o, np.hstack([out8(frame(float(s))[0]) for s in sys.argv[2].split(',')])[..., ::-1]); sys.exit()
    wv = o[:-4] + '.wav'; wav(wv); n = int(DUR * FPS); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wv, '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-t', str(DUR), '-af', f'afade=t=out:st={DUR-.6}:d=0.6', o], stdin=subprocess.PIPE)
    global job
    def job(i): return out8(frame(i / FPS)[0]).tobytes()
    with Pool(2) as p:
        for b in p.imap(job, range(n), chunksize=8): ff.stdin.write(b)
    ff.stdin.close(); print('ffmpeg', ff.wait(), n)
