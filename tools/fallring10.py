# fallring10.py — 砂時計のカノン：同時に着地した球どうしを、台の面の上で光の線で結ぶ（1/2 持ち主「同着同士の地面を線で結ぶと？3つ同時なら三角形とか」）
#   はねる回数を輪にそって 12, 13, … 23 の順に並べる。時刻 k/n 周に同時に着地するのは n の倍数回はねる球だけなので、4の倍数＝正三角形、3の倍数＝正方形、偶数＝正六角形、全部＝正十二角形になる。5・6・7 の倍数は2つだけ＝1本の線
# 元：fallring9.py — 砂時計のカノン：継ぎ目のないループ（1/2 持ち主「ループにして」）。1周＝CYC 秒で球・円盤・コードが全部もどる。揃った LS0 秒あとから始まり、揃う瞬間は終わりぎわに来る。音は3周ぶん作って真ん中の1周を使う（響きもつながる）
# 元：fallring8.py — 砂時計のカノン：目線を少し上げ、中央の空中に今のコードを1つだけ、着地の光・広がる輪・糸の光・球のつぶれを足す（1/2 持ち主「もう少し目線あげて見下ろし」「中央にコードだけ」「落ちた先の発光 接地アピールもう少し」）
# 元：fallring6.py — 輪のカノン：上にも同じ台を置き、上下の鋲を細い糸でつないだ砂時計の形（1/2 持ち主「砂時計みたいに上にも同じ台をつけて両端を細い糸でそれぞれつないで」）
#   カメラは2枚の台のちょうど真ん中の高さ＝絵は上下対称。球は自分の糸を通って上下する。TW＝上の台をひねる角度（度。0＝まっすぐ）
# 元：fallring5.py — 輪のカノン：球の色と質感を元の「落ちるカノン」（chordwood.py、桃→橙→黄の飴玉、生成りの線）にそろえた版。旋律なし（1/2 持ち主「落ちるカノンのグラデーションにして 真ん中の旋律も無し」）
# 元：fallring.py — 落ちるカノンの作り直し：12個の球が輪になってはね、最後に全部そろう（1/2 持ち主「落ちるカノンをブラッシュアップ」「揃う気持ちよさ 楽曲は任せる 落ちるとか回るとかがやっぱり強い」）
#   きまり：T 秒のあいだに、球は 12, 13, … 23 回はねる（遅い球から左右に分かれて速くなる順に輪に並べる）。円盤は揃った瞬間から回り、次に揃うまでにちょうど1回転。揃ったあとも止まらず、はねて回り続ける（持ち主「最後ビタってつかないで」）。1回転＝カノン進行の8つの和音なので、盤に和音の名前を彫り、手前に来た和音がいま鳴っている和音（持ち主「コードがわかるように」→「ダサすぎる なしで」。ふだんは出さない。CHORD=1 で出る）。はねる高さは周期の2乗に比例（同じ重力）。音は着地の瞬間だけ、高さは今のカノン進行の和音の音。球をつなぐ輪は、そろうと完全な円に戻る
#   使い方：fallring.py o.mp4 [fps] / fallring.py o.png 秒
import sys, os, math, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as TK, kalimba as K
from fuguefloat import LIB, P_, W, H, E
from PIL import Image, ImageDraw, ImageFont
NB, CYC, INTRO, OUTRO = 12, E('CYC', 20), 1.1, 2 * E('CYC', 20) + 2; DUR = INTRO + CYC + OUTRO; CNT = np.arange(12, 24); PER = CYC / CNT; HM = E('HM', 15.); G = 8 * HM / PER.max() ** 2; RR, RB = 10., .62
AN = np.pi * (.5 - 2 * np.arange(NB) / NB) + np.pi; BX, BY = RR * np.cos(AN), RR * np.sin(AN); CHL = CYC / 8
EV = sorted([(INTRO + n * PER[i], i) for i in range(NB) for n in range(4 * CNT[i]) if n * PER[i] < CYC + OUTRO - .05])
def hgt(t):
    q = t - INTRO
    if q < 0: d = np.maximum(0, q + PER / 2); return G * PER ** 2 / 8 - .5 * G * d * d   # 最初は、自分がはねる高さに止まっていて、同時に着地するように順に落ち始める
    f = q % PER; return .5 * G * f * (PER - f)
def wav(p):
    a = TK.Audio(DUR, mat='wood', max_same=12, window=.012)
    for t, i in EV:
        ci = int((t - INTRO + 1e-6) // CHL) % 8; m = K.canon_tones(ci, 50, 112)[:NB][CNT[i] - 12]; al = t < INTRO + .01 or abs((t - INTRO + 1) % CYC - 1) < .01; a.note(t, m, vel=(.62 + .25 * (1 - (CNT[i] - 12) / NB)) * (1.05 if al else .9), pan=.5 + .35 * BX[i] / RR, mat=('wood', 'bamboo', 'hollow')[i % 3])
    u = K.pad([(r, r + 12, f + 12) for r, _, f in K.CANON], CHL, DUR + .5, .035); return a.write(p, room=(.14, 1.1), under=np.concatenate([np.zeros(int(TK.SR * INTRO), np.float32), u])[:int(TK.SR * DUR)])
ZT = E('ZT', 19.5); TW = math.radians(E('TW', 0)); ZC = E('ZC', 14.2); CY = E('CY', 885); D, F = E('D', 46), E('FF', 1830.); tgt = np.array([0, 0, ZT / 2]); org = np.array([0, -D, ZC]); tgt = np.array([0, 0, ZC]); fw = (tgt - org) / D; rt = np.array([1., 0, 0]); up = np.cross(rt, fw)
def proj(p): d = p - org; z = d @ fw; return W / 2 + F * (d @ rt) / z, CY - F * (d @ up) / z, z
yy, xx = np.mgrid[0:H, 0:W]; ray = fw + ((xx + .5 - W / 2) / F)[..., None] * rt - ((yy + .5 - CY) / F)[..., None] * up
def plane(z): h = org + ray * ((z - org[2]) / ray[..., 2])[..., None]; return h[..., 0], h[..., 1]
np.seterr(all='ignore'); PX, PY = plane(0.); rad = np.where(yy > CY + 1, np.nan_to_num(np.hypot(PX, PY), nan=1e9, posinf=1e9), 1e9); PX, PY = np.nan_to_num(PX, nan=1e9, posinf=1e9, neginf=-1e9), np.nan_to_num(PY, nan=1e9, posinf=1e9, neginf=-1e9); DR, TH = 12.1, 1.15; rg = np.random.default_rng(5); nz = lambda sx, sy, s: cv2.GaussianBlur(rg.normal(size=(600, 600)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy) * s
TX = nz(26, 1.1, 2.6) + nz(60, 3, 4.5) + nz(8, .7, .7); ins = np.nonzero(rad < DR + .1); IPX, IPY, IR = PX[ins].astype(np.float32), PY[ins].astype(np.float32), rad[ins].astype(np.float32)
LITE = ((1.12 - .25 * (IR / DR) ** 2 + .16 * np.clip(IPY / DR, -1, 1)) * (1 - .20 * np.clip(1.5 - abs(IR - RR) / .95 * 1.5, 0, 1)) * (1 - .4 * np.clip(1.5 - abs(IR - DR + .45) / .05 * 1.5, 0, 1)))[:, None]
CHN = ['D', 'A', 'Bm', 'F#m', 'G', 'D', 'G', 'A'] if E('CHORD', 0) else []; TS = 1400; PXU = TS / (2 * DR); CL = []   # 盤に彫る和音の名前（手前に来たとき正面から読める向き）
for k_, c_ in enumerate(CHN):
    a_ = -np.pi / 2 - 2 * np.pi * (k_ + .5) / 8; im_ = Image.new('L', (TS, TS), 0); ImageDraw.Draw(im_).text((TS / 2, TS / 2 + E('LR', 6.35) * PXU), c_, font=TK.fnt(int(E('LS', 2.5) * PXU)), fill=255, anchor='mm'); CL.append(np.array(im_.rotate(np.degrees(a_ + np.pi / 2), resample=Image.BICUBIC), np.float32) / 255)
LBL = np.zeros((TS, TS), np.float32); LID = np.zeros((TS, TS), np.int8)
for k_, c_ in enumerate(CL): LID[c_ > LBL] = k_; LBL = np.maximum(LBL, c_)
def top(ph, q_, co=None):
    IPX, IPY, LT_ = (co[0], co[1], co[2]) if co else (globals()['IPX'], globals()['IPY'], LITE)
    c, s_ = math.cos(ph), math.sin(ph); u, v = (c * IPX + s_ * IPY), (-s_ * IPX + c * IPY); g = cv2.remap(TX, ((u / DR * .5 + .5) * 599).clip(0, 599)[None].astype(np.float32).reshape(-1, 1), ((v / DR * .5 + .5) * 599).clip(0, 599).astype(np.float32).reshape(-1, 1), cv2.INTER_LINEAR)[:, 0] if len(u) < 32000 else np.concatenate([cv2.remap(TX, ((u[k:k + 30000] / DR * .5 + .5) * 599).clip(0, 599).reshape(-1, 1), ((v[k:k + 30000] / DR * .5 + .5) * 599).clip(0, 599).reshape(-1, 1), cv2.INTER_LINEAR)[:, 0] for k in range(0, len(u), 30000)])
    col = np.array([.120, .052, .022]) * (1 + .42 * np.clip(g, -1.6, 1.6))[:, None] * LT_; aa = (np.arctan2(v, u) - AN[0]) / (2 * np.pi / NB); d = np.hypot((aa - np.round(aa)) * 2 * np.pi / NB * RR, np.hypot(u, v) - RR); k = np.clip((.34 - d) * 22 + .5, 0, 1)[:, None] * .85   # 球の落ちる所の小さな真ちゅうの鋲
    col = col * (1 - k) + k * np.array([.34, .19, .06]); iu, iv = ((u / DR * .5 + .5) * (TS - 1)), ((.5 - v / DR * .5) * (TS - 1)); i0, j0 = iu.clip(0, TS - 2).astype(int), iv.clip(0, TS - 2).astype(int); fu, fv = iu - i0, iv - j0
    lb = (LBL[j0, i0] * (1 - fu) * (1 - fv) + LBL[j0, i0 + 1] * fu * (1 - fv) + LBL[j0 + 1, i0] * (1 - fu) * fv + LBL[j0 + 1, i0 + 1] * fu * fv)[:, None]; on = np.zeros(8)
    if q_ >= 0: c0 = int((q_ + 1e-6) // CHL); f = min(1, (q_ - c0 * CHL) / .12); on[c0 % 8] = f; on[(c0 - 1) % 8] = max(on[(c0 - 1) % 8], (1 - f) if c0 else 0)
    if not CHN: return col
    g_ = on[LID[j0, i0]][:, None]; return col * (1 - lb) + lb * (np.array([.040, .017, .007]) * (1 - g_) + np.array([.95, .62, .24]) * g_)
BG = np.array([.006, .005, .0045]) + np.exp(-(((xx - W / 2) / 620) ** 2 + ((yy - 980) / 820) ** 2))[..., None] * np.array([.016, .011, .008]); m = np.clip((DR - rad) * 24 + .5, 0, 1)
RIM, RM = np.zeros((H, W, 3)), np.zeros((H, W, 1))
for s in range(60, 0, -1):   # 円盤の厚み
    qx, qy = plane(-TH * s / 60); mm = np.nan_to_num(np.clip((DR - np.hypot(qx, qy)) * 24 + .5, 0, 1) * (yy > CY + 1))[..., None]; RIM = RIM * (1 - mm) + mm * np.array([.060, .025, .011]) * (.45 + .55 * (1 - s / 60)) * (.75 + .35 * np.clip(np.nan_to_num(-qx) / DR, -1, 1))[..., None]; RM = np.maximum(RM, mm)
BG = BG * (1 - RM) + RIM * RM; upm = yy < CY - 1
for s in range(60, 0, -1):   # 上の台の厚み
    qx, qy = plane(ZT + TH * s / 60); mm = np.nan_to_num(np.clip((DR - np.hypot(qx, qy)) * 24 + .5, 0, 1) * upm)[..., None]; BG = BG * (1 - mm) + mm * .95 * np.array([.060, .025, .011]) * (.45 + .55 * (1 - s / 60)) * (.75 + .35 * np.clip(np.nan_to_num(-qx) / DR, -1, 1))[..., None]
UX, UY = plane(ZT); UR = np.where(upm, np.nan_to_num(np.hypot(UX, UY), nan=1e9, posinf=1e9), 1e9); TINS = np.nonzero(UR < DR + .1); TC_ = (UX[TINS].astype(np.float32), UY[TINS].astype(np.float32), UR[TINS].astype(np.float32)); TMI = np.clip((DR - UR[TINS]) * 24 + .5, 0, 1)[:, None].astype(np.float32)
lite = lambda IPX, IPY, IR: ((1.12 - .25 * (IR / DR) ** 2 + .16 * np.clip(IPY / DR, -1, 1)) * (1 - .20 * np.clip(1.5 - abs(IR - RR) / .95 * 1.5, 0, 1)) * (1 - .4 * np.clip(1.5 - abs(IR - DR + .45) / .05 * 1.5, 0, 1)))[:, None]
TLITE = lite(*TC_)
BG = BG.astype(np.float32); MASK = m.astype(np.float32); MI = m[ins][:, None].astype(np.float32); BGI = BG[ins]; TBG = BG[TINS]
_a, _b, _c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.]); CS = [tuple(int(v) for v in (_a + (_b - _a) * u * 2 if u < .5 else _b + (_c - _b) * (u * 2 - 1))) for u in (CNT - 12) / 11]; CB = (np.array(CS) / 255) ** 2.2
SR_ = 34; SPR = [np.dstack([p[..., :3] * p[..., 3:], p[..., 3:]]).astype(np.float32) for p in (TK.sprite(c, SR_) for c in CS)]; NOISE = np.random.default_rng(0).random((H, W, 1)).astype(np.float32); LAST = [np.array([t for t, j in EV if j == i]) for i in range(NB)]
def txt(lines):
    im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
    for y, t, s, b, v in lines: dr.text((W / 2, y), t, font=TK.fnt(s) if b else TK.fnt(s, False), fill=v, anchor='mm')
    return np.array(im, np.float32)[..., None] / 255
TT = txt([(142, 'Canon in D', 38, 1, 225), (190, 'カノン進行', 32, 1, 215), (230, 'J. Pachelbel   ·   Kanon in D-Dur', 23, 0, 165)]); CT = {}
GRP = []; _g = []
for t_, i_ in EV:
    if _g and abs(t_ - _g[0]) < 1e-4: _g[1].append(i_)
    else:
        if _g and len(_g[1]) > 1: GRP.append((_g[0], sorted(_g[1])))
        _g = [t_, [i_]]
GT = np.array([x[0] for x in GRP])
def chord(c):   # 中央のコード：頭の文字を大きく、♯と m は小さく
    im = Image.new('L', (620, 300), 0); dr = ImageDraw.Draw(im); fd = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../bigface/fonts/ZenOldMincho-Medium.ttf'); f1, f2, f3 = ImageFont.truetype(fd, 190), ImageFont.truetype(fd, 112), ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc', 84)
    pr = [(c[0], f1, 0)] + [('♯', f3, -66) if x == '#' else (x, f2, 0) for x in c[1:]]; bb = [f.getbbox(x, anchor='ls') for x, f, _ in pr]; gp = [-6 if x == '♯' else (-16 if p_ == '♯' else 8) for (p_, _, _), (x, _, _) in zip(pr, pr[1:])] + [0]; wd = sum(k[2] - k[0] for k in bb) + sum(gp); x0 = 310 - wd / 2   # 字の形そのものの幅で詰める
    for (x, f, dy), k, g in zip(pr, bb, gp): dr.text((x0 - k[0], 225 + dy), x, font=f, fill=235, anchor='ls'); x0 += k[2] - k[0] + g
    return np.array(im, np.float32)[..., None] / 255 * .92
CTX = [chord(c) for c in ['D', 'A', 'Bm', 'F#m', 'G', 'D', 'G', 'A']]; _cy = int(proj(np.array([0, 0, E('CHZ', 11.2)]))[1]); CBX = (slice(_cy - 160, _cy + 140), slice(W // 2 - 310, W // 2 + 310))
def frame(t):
    h = hgt(t); q = t - INTRO; ph = 2 * np.pi * max(0, q / CYC); an = AN + ph; bx, by = RR * np.cos(an), RR * np.sin(an); im = BG.copy(); im[ins] = (BGI * (1 - MI) + (tc := top(ph, q)) * MI).astype(np.float32); im[TINS] = (TBG * (1 - TMI) + .62 * top(ph, q, (TC_[0], TC_[1], TLITE)) * TMI).astype(np.float32); gx_, gy_, gz_ = proj(np.stack([bx, by, np.zeros(NB)], 1))
    for i in range(NB):
        x0, y0 = int(gx_[i]), int(gy_[i]); b = (slice(max(0, y0 - 190), y0 + 190), slice(max(0, x0 - 330), min(W, x0 + 330))); d = np.hypot(PX[b] - bx[i], PY[b] - by[i]).astype(np.float32); s = .30 + .10 * h[i]; k = .72 / (1 + .22 * h[i]); im[b] *= (1 - k * np.exp(-(d / (RB + s)) ** 2 * 1.3) * MASK[b])[..., None]; l = LAST[i][LAST[i] <= t + 1e-9]
        if len(l):
            tl = t - l[-1]; a = math.exp(-tl / .22); w_ = 1.0 + 1.6 * min(1, tl); c_ = (CB[i] * .9 + .1).astype(np.float32); im[b] += ((a * .40 * np.exp(-(d / w_) ** 2) + math.exp(-tl / .20) * min(1, tl / .03) * .26 * np.exp(-((d - .7 - 9. * tl) / (.16 + .5 * tl)) ** 2)) * MASK[b])[..., None] * c_   # 落ちた所の光と、広がる細い輪
    for gi in range(np.searchsorted(GT, t - 1.8), np.searchsorted(GT, t + 1e-6, 'right')):   # 同着の球を結ぶ光の線（台と一緒に回る）
        tg, ids = GRP[gi]; tl = t - tg; n_ = len(ids); life = .30 if n_ == 2 else .62; a = min(1, tl / .04 + .25) * math.exp(-tl / life) * (.55 if n_ == 2 else 1.)
        if a < .01: continue
        vx, vy, _v = proj(np.c_[bx[ids], by[ids], np.full(n_, .03)]); y0, y1 = int(vy.min()) - 50, int(vy.max()) + 50; M1 = np.zeros((y1 - y0, W), np.uint8); CL_ = np.zeros((y1 - y0, W, 3), np.float32); pq = [(vx[k], vy[k] - y0) for k in range(n_)]
        for k in range(n_ if n_ > 2 else 1):
            p0, p1 = np.array(pq[k]), np.array(pq[(k + 1) % n_]); c0_, c1_ = CB[ids[k]], CB[ids[(k + 1) % n_]]; cv2.line(M1, tuple((p0 * 16).astype(int).tolist()), tuple((p1 * 16).astype(int).tolist()), 255, 5, cv2.LINE_AA, 4)
            for s_ in range(8): cv2.line(CL_, tuple((p0 + (p1 - p0) * s_ / 8).astype(int).tolist()), tuple((p0 + (p1 - p0) * (s_ + 1) / 8).astype(int).tolist()), (c0_ + (c1_ - c0_) * (s_ + .5) / 8).tolist(), 60)
        m1 = M1.astype(np.float32) / 255; gl = cv2.GaussianBlur(m1, (0, 0), 11); im[y0:y1] += a * (m1[..., None] * (.50 * CL_ + .34) + 1.7 * gl[..., None] * CL_)
        if n_ > 2: F1 = np.zeros((y1 - y0, W), np.uint8); cv2.fillPoly(F1, [(np.array(pq) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); im[y0:y1] += (a * .045 * F1.astype(np.float32) / 255)[..., None] * CB[ids].mean(0).astype(np.float32)
    Z = RB + h; u_ = (Z / ZT)[:, None]; B0, B1 = np.stack([bx, by], 1), RR * np.stack([np.cos(an + TW), np.sin(an + TW)], 1); pb = np.c_[B0 * (1 - u_) + B1 * u_, Z]; X, Y, zc = proj(pb); R = RB * F / zc; gx0, gy0, gz0 = proj(np.c_[B0, np.zeros(NB)]); gx1, gy1, gz1 = proj(np.c_[B1, np.full(NB, ZT)])
    e = 1.35 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2); im = np.ascontiguousarray((im * 255).astype(np.uint8)); S_ = lambda a, b: (int(a * 16), int(b * 16)); near = lambda z: np.clip((D + RR - z) / (2 * RR), 0, 1)
    hit = np.array([math.exp(-(t - l[l <= t + 1e-9][-1]) / .20) if (l <= t + 1e-9).any() else 0 for l in LAST]); sq = np.array([1 - .17 * math.exp(-(np.min(np.abs(l - t)) / .028) ** 2) for l in LAST])   # 糸の光、球のつぶれ
    job = [((gz0[i] + gz1[i]) / 2 + .02, 0, i) for i in range(NB)] + [(max(zc[i], zc[(i + 1) % NB]) + .01, 1, i) for i in range(NB)] + [(zc[i], 2, i) for i in range(NB)] + [(float(D), 3, 0)]
    for z_, kd, i in sorted(job, reverse=True):   # 奥から順に：細い糸、球をつなぐ線、球
        nz_ = near(z_)
        if kd == 3:
            if q >= 0:
                ck = int((q + 1e-6) // CHL); al = CTX[ck % 8] * min(1, .35 + (q - ck * CHL) / .12); im[CBX] = (im[CBX] * (1 - al) + np.array([244, 232, 208]) * al).astype(np.uint8)
            continue
        if kd == 0: c_ = (.34 + .30 * nz_) * np.array([235, 214, 178]) * (1 - .75 * hit[i]) + .75 * hit[i] * (.55 + .45 * nz_) * np.array(CS[i]) * 1.05; cv2.line(im, S_(gx0[i], gy0[i]), S_(gx1[i], gy1[i]), c_.tolist(), 1 if nz_ < .55 else 2, cv2.LINE_AA, 4)
        elif kd == 1: j = (i + 1) % NB; cv2.line(im, S_(X[i], Y[i]), S_(X[j], Y[j]), ((.74 + .22 * nz_) * np.array([244, 228, 198])).tolist(), 3 if nz_ < .5 else 4, cv2.LINE_AA, 4)
        else:
            k = R[i] / SR_; c0 = (SPR[i].shape[0] - 1) / 2; x0, y0 = int(X[i]) - 60, int(Y[i]) - 60; w = cv2.warpAffine(SPR[i], np.float32([[k * (1 + (1 - sq[i]) * .6), 0, X[i] - .5 - x0 - k * (1 + (1 - sq[i]) * .6) * c0], [0, k * sq[i], Y[i] + R[i] * (1 - sq[i]) - .5 - y0 - k * sq[i] * c0]]), (120, 120), flags=cv2.INTER_LINEAR); xa, xb = max(0, x0), min(W, x0 + 120); w = w[:, xa - x0:xb - x0]; b = (slice(y0, y0 + 120), slice(xa, xb)); im[b] = (im[b] * (1 - w[..., 3:]) + 255 * w[..., :3]).clip(0, 255)
    im = im.astype(np.float32) / 255
    im = im + (np.array([.96, .935, .89]) - im) * TT
    c = math.ceil(CYC - max(0, q) % CYC - 1e-6)
    if q >= 0:
        if c not in CT: CT[c] = txt([(322, f'揃うまで {c}', 50, 1, 235)])
        im = im + (np.array([.96, .935, .89]) - im) * CT[c]
    return (im[..., ::-1] * 255 + NOISE).clip(0, 255).astype(np.uint8)
def _f(t): return frame(t).tobytes()
if __name__ == '__main__':
    if sys.argv[1].endswith('.png'): cv2.imwrite(sys.argv[1], frame(float(sys.argv[2]))); sys.exit()
    import soundfile as sf
    fps = int(sys.argv[2]) if len(sys.argv) > 2 else 60; N = int(round(CYC * fps)); T0 = INTRO + CYC + E('LS0', .72); w_ = sys.argv[1] + '.wav'; wav(w_); from multiprocessing import Pool
    x, sr = sf.read(w_); i0, n_, f_ = int(round(T0 * sr)), int(round(CYC * sr)), int(.05 * sr); y = x[i0:i0 + n_].copy(); k = np.linspace(0, 1, f_)[:, None]; y[-f_:] = y[-f_:] * np.sqrt(1 - k) + x[i0 - f_:i0] * np.sqrt(k) if E('XF', 0) else y[-f_:]; sf.write(w_, y, sr)
    print('絵のつなぎ目のずれ（最大、0〜255）', int(np.abs(frame(T0).astype(int) - frame(T0 + CYC).astype(int)).max()), '音：終わりの次と頭の差', round(float(np.abs(x[i0 + n_:i0 + n_ + 2000] - x[i0:i0 + 2000]).max()), 4), '頭と終わりの段差', round(float(np.abs(y[0] - y[-1]).max()), 4))
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', w_, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-t', f'{N / fps:.3f}', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
    with Pool(2) as po:
        for im in po.imap(_f, (T0 + i / fps for i in range(N)), chunksize=8): ff.stdin.write(im)
    ff.stdin.close(); ff.wait(); os.remove(w_); print('ok', N, '着地', len(EV))
