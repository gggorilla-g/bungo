# fallring3.py — 輪のカノン：揃った瞬間に旋律が始まる（1/2 持ち主「はい」）
#   1周め：金の球12個が和音だけを鳴らし、CYC 秒で揃う。銀の球は宙で止まっている。盤には旋律（19〜22小節、canonfull.py の楽譜データ）の音が112本のピンで打ってある（向き＝時刻、中心からの遠さ＝音の高さ）
#   2周め：揃った瞬間に手前の銀の球が落ち、回ってくるピンを踏んで旋律を鳴らす。半周（2小節）後に真向かいの球が落ち、同じピンをたどる＝カノン。和音は倍の速さで進む（楽譜どおり4分音符に1つ）
# 元： 落ちるカノンの作り直し：12個の球が輪になってはね、最後に全部そろう（1/2 持ち主「落ちるカノンをブラッシュアップ」「揃う気持ちよさ 楽曲は任せる 落ちるとか回るとかがやっぱり強い」）
#   きまり：T 秒のあいだに、球は 12, 13, … 23 回はねる（遅い球から左右に分かれて速くなる順に輪に並べる）。円盤は揃った瞬間から回り、次に揃うまでにちょうど1回転。揃ったあとも止まらず、はねて回り続ける（持ち主「最後ビタってつかないで」）。1回転＝カノン進行の8つの和音なので、盤に和音の名前を彫り、手前に来た和音がいま鳴っている和音（持ち主「コードがわかるように」→「ダサすぎる なしで」。ふだんは出さない。CHORD=1 で出る）。はねる高さは周期の2乗に比例（同じ重力）。音は着地の瞬間だけ、高さは今のカノン進行の和音の音。球をつなぐ輪は、そろうと完全な円に戻る
#   使い方：fallring.py o.mp4 [fps] / fallring.py o.png 秒
import sys, os, math, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as TK, kalimba as K
from fuguefloat import LIB, P_, W, H, E
from PIL import Image, ImageDraw
NB, CYC, INTRO, OUTRO = 12, E('CYC', 19.2), 1.1, 3.0; DUR = INTRO + 2 * CYC + OUTRO; CNT = np.array([12, 14, 16, 18, 20, 22, 23, 21, 19, 17, 15, 13]); PER = CYC / CNT; HM = E('HM', 15.); G = 8 * HM / PER.max() ** 2; RR, RB = 10., .62
import canonfull as CF; QN = CYC / 16; NT = [(n[0] - 64 * QN, n[1], int(n[3])) for n in CF.notes(QN) if 64 * QN - 1e-6 <= n[0] < 84 * QN]; MT = np.array([n[0] for n in NT]); MEL = np.array([n[2] for n in NT]); MR = 5.5 + (MEL - 72) * .20; NP = int((MT < CYC - 1e-6).sum()); MA = -np.pi / 2 - 2 * np.pi * MT / CYC; MB = .62; MS = (CYC, CYC * 1.5); HW = E('HW', 11.)
AN = np.pi * (.5 - 2 * np.arange(NB) / NB) + np.pi; BX, BY = RR * np.cos(AN), RR * np.sin(AN); CHL = CYC / 8
EV = sorted([(INTRO + n * PER[i], i) for i in range(NB) for n in range(3 * CNT[i]) if n * PER[i] < 2 * CYC + OUTRO - .05])
def mel(t, v):   # 旋律の球（v=0 手前、1 奥）：位置・高さ・直前に当たった時刻・何音め
    q = t - INTRO - MS[v]; a = (-1 if v == 0 else 1) * np.pi / 2
    if q < 0: d = max(0, q + math.sqrt(2 * HW / G)); return 0., MR[0] * np.sin(a), HW - .5 * G * d * d, None, 0
    j = min(len(MT) - 2, int(np.searchsorted(MT, q + 1e-6, 'right') - 1)); p = MT[j + 1] - MT[j]; f = min(p, max(0, q - MT[j])); x = f / p; x = x * x * (3 - 2 * x); return 0., (MR[j] * (1 - x) + MR[j + 1] * x) * np.sin(a), .5 * G * f * (p - f), t - INTRO - MS[v] - MT[j], j
def hgt(t):
    q = t - INTRO
    if q < 0: d = np.maximum(0, q + PER / 2); return G * PER ** 2 / 8 - .5 * G * d * d   # 最初は、自分がはねる高さに止まっていて、同時に着地するように順に落ち始める
    f = q % PER; return .5 * G * f * (PER - f)
def chd(q): return int((q + 1e-6) // CHL) if q < CYC - 1e-6 else int((q - CYC + 1e-6) // (CHL / 2))
def wav(p):
    a = TK.Audio(DUR, mat='wood', max_same=12, window=.012)
    for t, i in EV:
        q_ = t - INTRO; ci = chd(q_) % 8; r2 = q_ > CYC - .01; m = K.canon_tones(ci, 50, 112)[:NB][CNT[i] - 12]; al = t < INTRO + .01 or abs(q_ - CYC) < .01 or abs(q_ - 2 * CYC) < .01; a.note(t, m, vel=(.62 + .25 * (1 - (CNT[i] - 12) / NB)) * ((.85 if al else .44) if r2 else (1.05 if al else .85)), pan=.5 + .35 * BX[i] / RR, mat=('wood', 'bamboo', 'hollow')[i % 3])
    for v in (0, 1):
        for a_, d_, m_ in NT:
            t = INTRO + MS[v] + a_
            if t < DUR - .05: a.note(t, m_, vel=(1.0 if v == 0 else .80) * (1 if d_ > QN * .2 else .88), pan=.5 if v == 0 else .58, mat='rosewoodlong' if d_ > QN * .2 else 'rosewood')
    pd = [(r, r + 12, f + 12) for r, _, f in K.CANON]; u = np.concatenate([K.pad(pd, CHL, CYC, .035)[:int(TK.SR * CYC)], K.pad(pd, CHL / 2, CYC + OUTRO + 1, .035)]); return a.write(p, room=(.14, 1.1), under=np.concatenate([np.zeros(int(TK.SR * INTRO), np.float32), u])[:int(TK.SR * DUR)])
el, D, F = np.radians(E('EL', 31)), 140., E('FOC', 5.25) * W; tgt = np.array([0, 0, E('TZ', 3.2)]); org = tgt + D * np.array([0, -np.cos(el), np.sin(el)]); fw = (tgt - org) / D; rt = np.array([1., 0, 0]); up = np.cross(rt, fw)
def proj(p): d = p - org; z = d @ fw; return W / 2 + F * (d @ rt) / z, H / 2 - F * (d @ up) / z, z
yy, xx = np.mgrid[0:H, 0:W]; ray = fw + ((xx + .5 - W / 2) / F)[..., None] * rt - ((yy + .5 - H / 2) / F)[..., None] * up
def plane(z): h = org + ray * ((z - org[2]) / ray[..., 2])[..., None]; return h[..., 0], h[..., 1]
PX, PY = plane(0.); rad = np.hypot(PX, PY); DR, TH = 12.1, 1.15; rg = np.random.default_rng(5); nz = lambda sx, sy, s: cv2.GaussianBlur(rg.normal(size=(600, 600)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy) * s
TX = nz(26, 1.1, 2.6) + nz(60, 3, 4.5) + nz(8, .7, .7); ins = np.nonzero(rad < DR + .1); IPX, IPY, IR = PX[ins].astype(np.float32), PY[ins].astype(np.float32), rad[ins].astype(np.float32)
LITE = ((1.12 - .25 * (IR / DR) ** 2 + .16 * np.clip(IPY / DR, -1, 1)) * (1 - .20 * np.clip(1.5 - abs(IR - RR) / .95 * 1.5, 0, 1)) * (1 - .4 * np.clip(1.5 - abs(IR - DR + .45) / .05 * 1.5, 0, 1)))[:, None]
CHN = ['D', 'A', 'Bm', 'F#m', 'G', 'D', 'G', 'A'] if E('CHORD', 0) else []; TS = 1400; PXU = TS / (2 * DR); CL = []   # 盤に彫る和音の名前（手前に来たとき正面から読める向き）
for k_, c_ in enumerate(CHN):
    a_ = -np.pi / 2 - 2 * np.pi * (k_ + .5) / 8; im_ = Image.new('L', (TS, TS), 0); ImageDraw.Draw(im_).text((TS / 2, TS / 2 + E('LR', 6.35) * PXU), c_, font=TK.fnt(int(E('LS', 2.5) * PXU)), fill=255, anchor='mm'); CL.append(np.array(im_.rotate(np.degrees(a_ + np.pi / 2), resample=Image.BICUBIC), np.float32) / 255)
pm = [(int((TS / 2 + MR[j] * np.cos(MA[j]) * PXU) * 16), int((TS / 2 - MR[j] * np.sin(MA[j]) * PXU) * 16)) for j in range(NP)]; ang = np.linspace(0, 2 * np.pi, 721)[:-1]; rk = ang * 0 + 5.5; ca = -np.pi / 2 - ang
GV = np.zeros((TS, TS), np.uint8); SV = np.zeros((TS, TS), np.uint8)
for p_ in pm: cv2.circle(SV, p_, int(.135 * PXU * 16), 255, -1, cv2.LINE_AA, 4)
GV, SV = GV.astype(np.float32) / 255 * .75, SV.astype(np.float32) / 255 * .9
def smp(T_, i0, j0, fu, fv): return (T_[j0, i0] * (1 - fu) * (1 - fv) + T_[j0, i0 + 1] * fu * (1 - fv) + T_[j0 + 1, i0] * (1 - fu) * fv + T_[j0 + 1, i0 + 1] * fu * fv)[:, None]
LBL = np.zeros((TS, TS), np.float32); LID = np.zeros((TS, TS), np.int8)
for k_, c_ in enumerate(CL): LID[c_ > LBL] = k_; LBL = np.maximum(LBL, c_)
def top(ph, q_):
    c, s_ = math.cos(ph), math.sin(ph); u, v = (c * IPX + s_ * IPY), (-s_ * IPX + c * IPY); g = cv2.remap(TX, ((u / DR * .5 + .5) * 599).clip(0, 599)[None].astype(np.float32).reshape(-1, 1), ((v / DR * .5 + .5) * 599).clip(0, 599).astype(np.float32).reshape(-1, 1), cv2.INTER_LINEAR)[:, 0] if len(u) < 32000 else np.concatenate([cv2.remap(TX, ((u[k:k + 30000] / DR * .5 + .5) * 599).clip(0, 599).reshape(-1, 1), ((v[k:k + 30000] / DR * .5 + .5) * 599).clip(0, 599).reshape(-1, 1), cv2.INTER_LINEAR)[:, 0] for k in range(0, len(u), 30000)])
    col = np.array([.120, .052, .022]) * (1 + .42 * np.clip(g, -1.6, 1.6))[:, None] * LITE; aa = (np.arctan2(v, u) - AN[0]) / (2 * np.pi / NB); d = np.hypot((aa - np.round(aa)) * 2 * np.pi / NB * RR, np.hypot(u, v) - RR); k = np.clip((.34 - d) * 22 + .5, 0, 1)[:, None] * .85   # 球の落ちる所の小さな真ちゅうの鋲
    col = col * (1 - k) + k * np.array([.34, .19, .06]); iu, iv = ((u / DR * .5 + .5) * (TS - 1)), ((.5 - v / DR * .5) * (TS - 1)); i0, j0 = iu.clip(0, TS - 2).astype(int), iv.clip(0, TS - 2).astype(int); fu, fv = iu - i0, iv - j0
    gv, sv = smp(GV, i0, j0, fu, fv), smp(SV, i0, j0, fu, fv); col = col * (1 - gv) + gv * np.array([.035, .015, .006]); col = col * (1 - sv) + sv * np.array([.30, .29, .27])
    lb = (LBL[j0, i0] * (1 - fu) * (1 - fv) + LBL[j0, i0 + 1] * fu * (1 - fv) + LBL[j0 + 1, i0] * (1 - fu) * fv + LBL[j0 + 1, i0 + 1] * fu * fv)[:, None]; on = np.zeros(8)
    if q_ >= 0: c0 = int((q_ + 1e-6) // CHL); f = min(1, (q_ - c0 * CHL) / .12); on[c0 % 8] = f; on[(c0 - 1) % 8] = max(on[(c0 - 1) % 8], (1 - f) if c0 else 0)
    if not CHN: return col
    g_ = on[LID[j0, i0]][:, None]; return col * (1 - lb) + lb * (np.array([.040, .017, .007]) * (1 - g_) + np.array([.95, .62, .24]) * g_)
BG = np.array([.006, .005, .0045]) + np.exp(-(((xx - W / 2) / 620) ** 2 + ((yy - 980) / 820) ** 2))[..., None] * np.array([.016, .011, .008]); m = np.clip((DR - rad) * 24 + .5, 0, 1)
for s in range(48, 0, -1):   # 円盤の厚み
    qx, qy = plane(-TH * s / 48); mm = np.clip((DR - np.hypot(qx, qy)) * 24 + .5, 0, 1)[..., None]; BG = BG * (1 - mm) + mm * np.array([.060, .025, .011]) * (.45 + .55 * (1 - s / 48)) * (.75 + .35 * np.clip(-qx / DR, -1, 1))[..., None]
sh = np.zeros((H, W), np.float32); cx, cy, _ = proj(np.array([0, 0, -TH - 1.4])); cv2.ellipse(sh, (int(cx), int(cy)), (560, 300), 0, 0, 360, 1, -1)
BG = BG.astype(np.float32); MASK = m.astype(np.float32); MI = m[ins][:, None].astype(np.float32); BGI = BG[ins]
CB = np.array([.92, .52, .15]); NOISE = np.random.default_rng(0).random((H, W, 1)).astype(np.float32); LAST = [np.array([t for t, j in EV if j == i]) for i in range(NB)]
def txt(lines):
    im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
    for y, t, s, b, v in lines: dr.text((W / 2, y), t, font=TK.fnt(s) if b else TK.fnt(s, False), fill=v, anchor='mm')
    return np.array(im, np.float32)[..., None] / 255
TT = txt([(142, 'Canon in D', 38, 1, 225), (190, 'カノン進行', 32, 1, 215), (230, 'J. Pachelbel   ·   Kanon in D-Dur', 23, 0, 165)]); CT = {}
def frame(t):
    h = hgt(t); q = t - INTRO; ph = 2 * np.pi * max(0, q / CYC); an = AN + ph; bx, by = RR * np.cos(an), RR * np.sin(an); im = BG.copy(); im[ins] = (BGI * (1 - MI) + top(ph, q) * MI).astype(np.float32); gx_, gy_, gz_ = proj(np.stack([bx, by, np.zeros(NB)], 1))
    for i in range(NB):
        x0, y0 = int(gx_[i]), int(gy_[i]); b = (slice(max(0, y0 - 110), y0 + 110), slice(max(0, x0 - 175), min(W, x0 + 175))); d = np.hypot(PX[b] - bx[i], PY[b] - by[i]).astype(np.float32); s = .30 + .10 * h[i]; k = .72 / (1 + .22 * h[i]); im[b] *= (1 - k * np.exp(-(d / (RB + s)) ** 2 * 1.3) * MASK[b])[..., None]; l = LAST[i][LAST[i] <= t + 1e-9]
        if len(l): a = math.exp(-(t - l[-1]) / .16); w_ = .9 + 2.0 * min(1, t - l[-1]); im[b] += (a * .17 * np.exp(-(d / w_) ** 2) * MASK[b])[..., None] * np.array([1., .58, .22], np.float32)
    ms = [mel(t, v) for v in (0, 1)]
    for mx, my, mh, tl, _ in ms:
        cxp, cyp, _z = proj(np.array([mx, my, 0.])); b = (slice(max(0, int(cyp) - 110), int(cyp) + 110), slice(int(cxp) - 175, int(cxp) + 175)); d = np.hypot(PX[b] - mx, PY[b] - my).astype(np.float32); s = .30 + .10 * mh; im[b] *= (1 - .72 / (1 + .22 * mh) * np.exp(-(d / (MB + s)) ** 2 * 1.3))[..., None]
        if tl is not None: a = math.exp(-(t - tl) / .2); im[b] += (a * .26 * np.exp(-(d / (.9 + 2.2 * (t - tl))) ** 2))[..., None] * np.array([1., .93, .82], np.float32)
    Z = RB + h; lx, ly, lz = proj(np.stack([bx, by, Z], 1)); lay = np.zeros((H, W), np.uint8)
    for i in range(NB): j = (i + 1) % NB; cv2.line(lay, (int(lx[i] * 16), int(ly[i] * 16)), (int(lx[j] * 16), int(ly[j] * 16)), int(190 - 45 * (by[i] + by[j]) / 2 / RR), 4, cv2.LINE_AA, 4)   # ぴんと張った線
    a = lay.astype(np.float32)[..., None] / 255; im = im * (1 - a) + a * np.array([.62, .40, .16], np.float32)
    p = np.stack([bx, by, Z], 1); X, Y, zc = proj(p); R = RB * F / zc; o = np.argsort(-zc).astype(np.int64); C = np.tile(CB, (NB, 1)); lit = np.array([math.exp(-max(0, t - (l[l <= t + 1e-9][-1] if (l <= t + 1e-9).any() else -9)) / .15) for l in LAST]); Lm = np.ascontiguousarray((.95 - .10 * by / RR) * (1 + .45 * lit)); w0 = np.zeros(NB); im = np.ascontiguousarray(im.astype(np.float32))
    p = np.concatenate([p, [[mx, my, MB + mh] for mx, my, mh, _, _ in ms]]); X, Y, zc = proj(p); R = np.r_[np.full(NB, RB), MB, MB] * F / zc; o = np.argsort(-zc).astype(np.int64); C = np.ascontiguousarray(np.concatenate([C, np.tile([.90, .89, .87], (2, 1))])); Lm = np.r_[Lm, [1.0 + .5 * (math.exp(-(t - tl) / .15) if tl is not None else 0) for *_, tl, _ in ms]]; w0 = np.zeros(NB + 2)
    LIB.metal(P_(im), H, W, P_(X), P_(Y), P_(R), P_(C), P_(Lm), P_(w0), P_(o), NB + 2); e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2); im = im + (np.array([.96, .935, .89]) - im) * TT
    left = CYC - q if q < CYC else 2 * CYC - q; c = math.ceil(left - 1e-6)
    if q >= 0 and left > 0:
        if c not in CT: CT[c] = txt([(322, f'揃うまで {c}', 50, 1, 235)])
        im = im + (np.array([.96, .935, .89]) - im) * CT[c]
    return (im[..., ::-1] * 255 + NOISE).clip(0, 255).astype(np.uint8)
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    fps = int(sys.argv[2]) if len(sys.argv) > 2 else 60; N = int(DUR * fps); w_ = sys.argv[1] + '.wav'; wav(w_); from multiprocessing import Pool
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', w_, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-af', f'afade=t=out:st={DUR - .9:.2f}:d=0.9', '-c:a', 'aac', '-b:a', '192k', '-t', f'{N / fps:.3f}', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); os.remove(w_); print('ok', N, '着地', len(EV))
