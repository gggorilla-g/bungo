# fallring4.py — 輪のカノン：球はグラデーション、旋律は中央の1球だけ（1/2 持ち主「ボールはグラデーションつけて中央の旋律は一玉ど真ん中で」）
#   色＝はねる回数（12回の遅い球が紺、23回の速い球が金）。旋律の白い球は盤の中心でまっすぐはねる（16音、高さは同じ重力）。音の大きさの流れは fallring2.py と同じ：旋律は揃う瞬間へ近づくほど浮かび上がり、揃った一打がいちばん強い
# 元： 落ちるカノンの作り直し：12個の球が輪になってはね、最後に全部そろう（1/2 持ち主「落ちるカノンをブラッシュアップ」「揃う気持ちよさ 楽曲は任せる 落ちるとか回るとかがやっぱり強い」）
#   きまり：T 秒のあいだに、球は 12, 13, … 23 回はねる（遅い球から左右に分かれて速くなる順に輪に並べる）。円盤は揃った瞬間から回り、次に揃うまでにちょうど1回転。揃ったあとも止まらず、はねて回り続ける（持ち主「最後ビタってつかないで」）。1回転＝カノン進行の8つの和音なので、盤に和音の名前を彫り、手前に来た和音がいま鳴っている和音（持ち主「コードがわかるように」→「ダサすぎる なしで」。ふだんは出さない。CHORD=1 で出る）。はねる高さは周期の2乗に比例（同じ重力）。音は着地の瞬間だけ、高さは今のカノン進行の和音の音。球をつなぐ輪は、そろうと完全な円に戻る
#   使い方：fallring.py o.mp4 [fps] / fallring.py o.png 秒
import sys, os, math, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as TK, kalimba as K
from fuguefloat import LIB, P_, W, H, E
from PIL import Image, ImageDraw
NB, CYC, INTRO, OUTRO = 12, E('CYC', 20), 1.1, 3.2; DUR = INTRO + CYC + OUTRO; CNT = np.array([12, 14, 16, 18, 20, 22, 23, 21, 19, 17, 15, 13]); PER = CYC / CNT; HM = E('HM', 15.); G = 8 * HM / PER.max() ** 2; RR, RB = 10., .62
MEL = np.array([74, 78, 81, 79, 78, 74, 78, 76, 74, 71, 74, 81, 79, 83, 81, 79]); MP = CYC / 16; MR = 5.5 + (MEL - 77) * .30; MA = -np.pi / 2 - 2 * np.pi * np.arange(16) / 16; MB = .74; MS = (0.,)
AN = np.pi * (.5 - 2 * np.arange(NB) / NB) + np.pi; BX, BY = RR * np.cos(AN), RR * np.sin(AN); CHL = CYC / 8
EV = sorted([(INTRO + n * PER[i], i) for i in range(NB) for n in range(CNT[i] + 9) if n * PER[i] < CYC + OUTRO - .05])
def mel(t, v):   # 旋律の球（v=0 手前、1 奥）：位置・高さ・直前に当たった時刻・何音め
    q = t - INTRO - MS[v]; a = (-1 if v == 0 else 1) * np.pi / 2
    if q < 0: d = max(0, q + MP / 2); return 0., 0., G * MP ** 2 / 8 - .5 * G * d * d, None, 0
    j = int((q + 1e-9) // MP); f = max(0, q - j * MP); x = f / MP; rr = MR[j % 16] * (1 - x) + MR[(j + 1) % 16] * x; return 0., 0., .5 * G * f * (MP - f), t - f, j
def hgt(t):
    q = t - INTRO
    if q < 0: d = np.maximum(0, q + PER / 2); return G * PER ** 2 / 8 - .5 * G * d * d   # 最初は、自分がはねる高さに止まっていて、同時に着地するように順に落ち始める
    f = q % PER; return .5 * G * f * (PER - f)
def grow(q): x = max(0, q / CYC); return x ** 1.7 if x < 1 - 1e-6 else max(0, .55 - (x - 1) * 5)   # 0＝まぎれている 1＝はっきり
def wav(p):
    a = TK.Audio(DUR, mat='wood', max_same=12, window=.012)
    for t, i in EV:
        ci = int((t - INTRO + 1e-6) // CHL) % 8; m = K.canon_tones(ci, 50, 112)[:NB][CNT[i] - 12]; al = t < INTRO + .01 or abs(t - INTRO - CYC) < .01; a.note(t, m, vel=(.62 + .25 * (1 - (CNT[i] - 12) / NB)) * (1.15 if al else .78 - .26 * min(1, grow(t - INTRO))), pan=.5 + .35 * BX[i] / RR, mat=('wood', 'bamboo', 'hollow')[i % 3])
    for v in (0,):
        for j in range(40):
            t = INTRO + MS[v] + j * MP
            if t < DUR - .05: a.note(t, int(MEL[j % 16]), vel=(1.1 if abs(t - INTRO - CYC) < .01 else .13 + .80 * grow(t - INTRO)) * (1 if v == 0 else .8), pan=.5 if v == 0 else .56, mat='rosewoodlong')
    u = K.pad([(r, r + 12, f + 12) for r, _, f in K.CANON], CHL, DUR + .5, .035); return a.write(p, room=(.14, 1.1), under=np.concatenate([np.zeros(int(TK.SR * INTRO), np.float32), u])[:int(TK.SR * DUR)])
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
pm = [(int((TS / 2 + MR[j] * np.cos(MA[j]) * PXU) * 16), int((TS / 2 - MR[j] * np.sin(MA[j]) * PXU) * 16)) for j in range(16)]; ang = np.linspace(0, 2 * np.pi, 721)[:-1]; rk = np.interp(ang / (2 * np.pi) * 16, np.arange(17), np.r_[MR, MR[0]]); ca = -np.pi / 2 - ang
GV = np.zeros((TS, TS), np.uint8); cv2.polylines(GV, [(np.stack([TS / 2 + rk * np.cos(ca) * PXU, TS / 2 - rk * np.sin(ca) * PXU], 1) * 16).astype(np.int32)], True, 255, 3, cv2.LINE_AA, 4); SV = np.zeros((TS, TS), np.uint8)
GV[:] = 0
for p_ in [(TS * 8, TS * 8)]: cv2.circle(SV, p_, int(.42 * PXU * 16), 255, -1, cv2.LINE_AA, 4)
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
_k = np.array([(.05, .09, .36), (.24, .07, .42), (.62, .06, .26), (.88, .20, .07), (.95, .46, .07), (.96, .72, .24)]); CB = np.stack([np.interp((CNT - 12) / 11, np.linspace(0, 1, 6), _k[:, c]) for c in range(3)], 1); NOISE = np.random.default_rng(0).random((H, W, 1)).astype(np.float32); LAST = [np.array([t for t, j in EV if j == i]) for i in range(NB)]
def txt(lines):
    im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
    for y, t, s, b, v in lines: dr.text((W / 2, y), t, font=TK.fnt(s) if b else TK.fnt(s, False), fill=v, anchor='mm')
    return np.array(im, np.float32)[..., None] / 255
TT = txt([(142, 'Canon in D', 38, 1, 225), (190, 'カノン進行', 32, 1, 215), (230, 'J. Pachelbel   ·   Kanon in D-Dur', 23, 0, 165)]); CT = {}
def frame(t):
    h = hgt(t); q = t - INTRO; ph = 2 * np.pi * max(0, q / CYC); an = AN + ph; bx, by = RR * np.cos(an), RR * np.sin(an); im = BG.copy(); im[ins] = (BGI * (1 - MI) + top(ph, q) * MI).astype(np.float32); gx_, gy_, gz_ = proj(np.stack([bx, by, np.zeros(NB)], 1))
    for i in range(NB):
        x0, y0 = int(gx_[i]), int(gy_[i]); b = (slice(max(0, y0 - 110), y0 + 110), slice(max(0, x0 - 175), min(W, x0 + 175))); d = np.hypot(PX[b] - bx[i], PY[b] - by[i]).astype(np.float32); s = .30 + .10 * h[i]; k = .72 / (1 + .22 * h[i]); im[b] *= (1 - k * np.exp(-(d / (RB + s)) ** 2 * 1.3) * MASK[b])[..., None]; l = LAST[i][LAST[i] <= t + 1e-9]
        if len(l): a = math.exp(-(t - l[-1]) / .16); w_ = .9 + 2.0 * min(1, t - l[-1]); im[b] += (a * .17 * np.exp(-(d / w_) ** 2) * MASK[b])[..., None] * (CB[i] * .8 + .2).astype(np.float32)
    ms = [mel(t, v) for v in (0,)]
    for mx, my, mh, tl, _ in ms:
        cxp, cyp, _z = proj(np.array([mx, my, 0.])); b = (slice(max(0, int(cyp) - 110), int(cyp) + 110), slice(int(cxp) - 175, int(cxp) + 175)); d = np.hypot(PX[b] - mx, PY[b] - my).astype(np.float32); s = .30 + .10 * mh; im[b] *= (1 - .72 / (1 + .22 * mh) * np.exp(-(d / (MB + s)) ** 2 * 1.3))[..., None]
        if tl is not None: a = math.exp(-(t - tl) / .2); im[b] += (a * .26 * np.exp(-(d / (.9 + 2.2 * (t - tl))) ** 2))[..., None] * np.array([1., .93, .82], np.float32)
    Z = RB + h; lx, ly, lz = proj(np.stack([bx, by, Z], 1)); LC = np.zeros((H, W, 3), np.float32); lay = np.zeros((H, W), np.uint8)
    for i in range(NB):
        j = (i + 1) % NB; P0, P1 = np.array([lx[i], ly[i]]), np.array([lx[j], ly[j]]); cv2.line(lay, tuple((P0 * 16).astype(int).tolist()), tuple((P1 * 16).astype(int).tolist()), 255, 4, cv2.LINE_AA, 4)
        for k in range(8): cv2.line(LC, tuple((P0 + (P1 - P0) * k / 8).astype(int).tolist()), tuple((P0 + (P1 - P0) * (k + 1) / 8).astype(int).tolist()), tuple((.75 * (CB[i] + (CB[j] - CB[i]) * (k + .5) / 8) + .10).tolist()), 9)
    a = lay.astype(np.float32)[..., None] / 255 * .9; im = im * (1 - a) + a * LC
    p = np.stack([bx, by, Z], 1); X, Y, zc = proj(p); R = RB * F / zc; o = np.argsort(-zc).astype(np.int64); C = CB.copy(); lit = np.array([math.exp(-max(0, t - (l[l <= t + 1e-9][-1] if (l <= t + 1e-9).any() else -9)) / .15) for l in LAST]); Lm = np.ascontiguousarray((.95 - .10 * by / RR) * (1 + .45 * lit)); w0 = np.zeros(NB); im = np.ascontiguousarray(im.astype(np.float32))
    p = np.concatenate([p, [[mx, my, MB + mh] for mx, my, mh, _, _ in ms]]); X, Y, zc = proj(p); R = np.r_[np.full(NB, RB), MB] * F / zc; o = np.argsort(-zc).astype(np.int64); C = np.ascontiguousarray(np.concatenate([C, np.tile([.93, .92, .90], (1, 1))])); Lm = np.r_[Lm, [1.0 + .5 * (math.exp(-(t - tl) / .15) if tl is not None else 0) for *_, tl, _ in ms]]; w0 = np.zeros(NB + 1)
    LIB.metal(P_(im), H, W, P_(X), P_(Y), P_(R), P_(C), P_(Lm), P_(w0), P_(o), NB + 1); e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2); im = im + (np.array([.96, .935, .89]) - im) * TT
    c = math.ceil(CYC - max(0, q) - 1e-6)
    if 0 <= q < CYC:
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
