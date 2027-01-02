# canonlanes.py — 8つの旋律のカノン（試作）。1/2 持ち主「これなら普通にそれぞれ旋律やっていんじゃね」
#   カノンは2小節で和音がひとまわりするので、曲のどの2小節も同じ和音の上にある。27個の2小節から、全部同時に鳴らしても半音でぶつからない組を計算で選ぶ（最大11個。ここでは8個）
#   1列＝1つの旋律（2小節）。左から曲に出てくる順。2小節ごとに1列ずつ増え、玉は全員が同じ速さで下りるので、拍の頭で横一列に揃う。板の奥行き＝音の長さ
#   元：canonrank.py
import sys, os, math, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canonfull as F
import trendkit as TK, kalimba as K
W, H, FPS = 720, 1280, 30; E = lambda k, d: float(os.environ.get(k, d)); Q = E('Q', 1.0); P = 8 * Q; NP = 2; SEL = [int(v) for v in os.environ.get('SEL', '1,3,7,27,9,11').split(',')]; SABI, OCHI = 4, 5; ROWS = [[0, 1, 2], [0, 1, 2], [1, 2, 3], [1, 2, 3], [2, 3, 4], [2, 3, 4, 5]]; ENT = [v[0] for v in ROWS]; rows = lambda a: ROWS[a]; NL = len(SEL)
ALL = F.notes(1.0); LN = []
for p_ in SEL:   # 2小節の旋律（拍で）。坂は2小節×NP なので、同じ旋律が NP 回ならぶ
    # 最後の列はサビ（1/2 持ち主「最後の一段はサビ持ってこようか」）：坂の前半に17〜18小節、後半に19〜20小節。ほかの列は同じ2小節のくり返し
    def cut(q_): b0 = 8. * (q_ - 1); return [(n[0] - b0, min(n[1], b0 + 8 - n[0]), n[3]) for n in ALL if b0 - 1e-6 <= n[0] < b0 + 8 - 1e-6]
    seq = [cut(p_ + (c if len(LN) in (SABI, OCHI) else 0)) for c in range(NP)]
    LN.append((np.array([(t + 8 * c) * Q for c in range(NP) for t, _, _ in seq[c]]), np.array([d * Q for c in range(NP) for _, d, _ in seq[c]]), np.array([m for c in range(NP) for _, _, m in seq[c]])))
NR = 7; T0 = 1.1; DUR = T0 + P * NR + .2
SP, DRP, GAP = E('SP', 2.25), E('DRP', 1.125), 1.0; HWI = 8.9; LW = 2 * HWI / NL; RB = .44; VZ, VY = SP / Q, DRP / Q   # 1秒あたり進む距離・下がる高さ
G = 8 * E('HOP', 2.4) / Q ** 2; L = NP * P * VZ
pz = lambda t: t * VZ; py = lambda t: -t * VY
C0 = np.array([0, E('CAMY', 18), L + E('CAMZ', 24)]); AT = np.array([0, -NP * P * VY * .54, L * E('ATZ', .53)]); fw = (AT - C0) / np.linalg.norm(AT - C0); rt = np.array([1., 0, 0]); up = np.cross(rt, fw); up *= np.sign(up[1]); FL = E('FL', 1438)
def pr(x, y, z): d = np.stack(np.broadcast_arrays(x, y, z), -1).astype(float) - C0; w = d @ fw; return W / 2 + FL * (d @ rt) / w, E('CY', 650) - FL * (d @ up) / w, w
rg = np.random.default_rng(3); SS = 2
ALLM = np.concatenate([l[2] for l in LN]); MN, MX = ALLM.min(), ALLM.max()
def plank(L_, k):
    TT, DU, MI = LN[L_]; XA, XB = -HWI + LW * L_ + .07, -HWI + LW * (L_ + 1) - .07
    # 色と作りは坂のカノン（canonbowl.py）に合わせる（1/2 持ち主「板の色は坂カノンのアートディレクション参考にして」）：高い音ほど淡いメープル、下まで詰まった柱、下へ行くほど暗い
    z0 = pz(TT[k]) - SP * .10; z1 = z0 + DU[k] * VZ - min(.07, .16 * DU[k] * VZ); y = py(TT[k]); th = TH_; u = min(1, max(0, (MI[k] - 59) / 24)); tone = np.array([.66, .43, .26], np.float32) * (1 - u) + np.array([.95, .80, .56], np.float32) * u
    tw, td = 220, max(24, int(220 * (z1 - z0) / (XB - XA))); bd = TK.wood_stack(tw, td, 1, seed=200 + k * 9 + L_, gap=0, tones=(tone, tone * .80)); bd = (bd[..., :3] * bd[..., 3:4] + tone * .9 * (1 - bd[..., 3:4])).astype(np.float32); td, tw = bd.shape[:2]
    gr = (1 - .78 * np.linspace(0, 1, 120) ** .55)[:, None, None].astype(np.float32); ed = np.ones((td, tw, 1), np.float32); ed[-max(1, td // 40):] = 1.12
    top = bd * ed * .93; fr = np.repeat(tone[None, None] * .60 * gr, 60, 1).astype(np.float32); sd = np.repeat(tone[None, None] * .42 * gr, 60, 1).astype(np.float32); xs = XB if XB < 0 else XA if XA > 0 else None; Z = np.array
    Fs = [(fr, [XA, XB, XB, XA], [y, y, y - th, y - th], [z1] * 4), (top, [XA, XB, XB, XA], [y] * 4, [z0, z0, z1, z1])]
    if xs is not None: Fs.insert(0, (sd, [xs] * 4, [y, y, y - th, y - th], [z0, z1, z1, z0]))
    q = [pr(Z(a), Z(b), Z(c))[:2] for _, a, b, c in Fs]; allp = np.hstack(q); x0, y0 = np.floor(allp.min(1)).astype(int) - 3; x1, y1 = np.ceil(allp.max(1)).astype(int) + 3; out = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS, 4), np.float32); tm = np.zeros(out.shape[:2], np.float32)
    for n_, ((im, *_), (px, pyy)) in enumerate(zip(Fs, q)):
        h_, w_ = im.shape[:2]; dst = (np.stack([px - x0, pyy - y0], 1) * SS).astype(np.float32); M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w_, 0], [w_, h_], [0, h_]]), dst); a = cv2.warpPerspective(np.dstack([im, np.ones(im.shape[:2], np.float32)]), M, (out.shape[1], out.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); out = out * (1 - a[..., 3:]) + a
        if n_ == len(Fs) - 1: tm = a[..., 3]
    o = cv2.resize(out, None, fx=1 / SS, fy=1 / SS, interpolation=cv2.INTER_AREA); tm = cv2.resize(tm, (o.shape[1], o.shape[0]), interpolation=cv2.INTER_AREA); al = o[..., 3:]; o[..., :3] = np.where(al > .003, o[..., :3] / np.maximum(al, .003), 0); return o, (x0 + x1) / 2, (y0 + y1) / 2, tm[..., None], pr(0, y, (z0 + z1) / 2)
TH_ = E('TH', 4.6)
PL = [[plank(a_, k) for k in range(len(LN[a_][0]))] for a_ in range(NL)]; yy, xx = np.mgrid[0:H, 0:W]; BG = (np.array([.17, .115, .08]) * (np.clip(1.08 - np.hypot((xx - W / 2) / 533, (yy - 690) / 700), .10, 1) ** 1.7)[..., None] * .8).astype(np.float32)
_c = np.array([[238, 128, 150.], [246, 170, 104], [240, 214, 112]]); PAL = [tuple(_c[0] + (_c[1] - _c[0]) * u * 2 if u < .5 else _c[1] + (_c[2] - _c[1]) * (u * 2 - 1)) for u in np.linspace(0, 1, NL)]; SPR = [TK.sprite(c, 30) for c in PAL]; SH = np.zeros((64, 64, 4), np.float32); _y, _x = np.mgrid[-1:1:64j, -1:1:64j]; SH[..., 3] = np.exp(-(_x ** 2 + _y ** 2) * 4)
SC = lambda sp, w, h: cv2.resize(sp, (max(3, int(round(w))), max(3, int(round(h)))), interpolation=cv2.INTER_AREA)
lin = lambda c: (np.array(c) / 255.) ** 2.2
FT = [TK.fnt(s) for s in (26, 21, 15)]
from PIL import Image, ImageDraw
_t = Image.new('L', (W, H), 0); _d = ImageDraw.Draw(_t)
for s, yv, f, v in (('Canon in D', 76, FT[0], 235), ('パッヘルベルのカノン', 106, FT[1], 215), ('J. Pachelbel  ·  Kanon in D-Dur', 130, FT[2], 130)): _d.text((W / 2, yv), s, font=f, fill=v, anchor='mm')
TXT = np.asarray(_t, np.float32)[..., None] / 255
XC = [-HWI + LW * (a_ + .5) for a_ in range(NL)]
def frame(t):
    im = BG.copy(); LITP, DIPP, balls = [], [], []
    for a_ in range(NL):
        TT, DU, MI = LN[a_]; NK = len(TT); lit = np.zeros(NK); dip = np.zeros(NK)
        for r in range(a_, NR):   # a_ 番目の列は a_ 周めから玉が入る
            tau = t - T0 - r * P
            if tau < -.75 or tau > NP * P + .8: continue
            e = tau - TT; on = (e >= 0) & (e < 1.6); lit = np.maximum(lit, np.where(on, np.exp(-np.maximum(e, 0) / .24), 0)); dip = np.maximum(dip, np.where(on, np.exp(-np.maximum(e, 0) / .12) * np.sin(np.clip(e / .05, 0, 1) * np.pi / 2), 0)); balls.append((tau, a_, r))
        LITP.append(lit); DIPP.append(dip)
    for zo, a_, k in ORD:
        o, cx, cy, _, c = PL[a_][k]; l_ = LITP[a_][k]
        if l_ > .01: m_ = (.30 + .70 * _) * .50 * l_; o = o.copy(); o[..., :3] = 1 - (1 - o[..., :3]) * (1 - m_ * (np.array(PAL[a_]) / 255).astype(np.float32))   # 当たった板は玉の色に染まる
        TK.blit(im, o, cx, cy + DIPP[a_][k] * .22 * FL / c[2], 1.)
    DR = []; PT = {}
    for tau, a_, r_ in sorted(balls):
        TT, DU, MI = LN[a_]; NK = len(TT); k = int(np.searchsorted(TT, tau + 1e-9, 'right')) - 1; x = XC[a_]; e = 9; sq = 0; gy = None
        if k < 0: q = (TT[0] - tau) / (TT[0] + .75); y = py(TT[0]) + 14.6 * q * q; z = pz(max(tau, 0)); gy = py(TT[0])   # 頭が休みの列も、全員同じ高さから落ち始める
        elif tau >= NP * P: e = tau - NP * P; y = py(NP * P) - 14 * e - 30 * e * e; z = pz(NP * P) + VZ * e
        else:
            e = tau - TT[k]; t1 = TT[k + 1] if k < NK - 1 else NP * P; d = t1 - TT[k]; u = e / d; y = py(TT[k]) * (1 - u) + py(t1) * u + .5 * G * min(1., (Q / d) ** 1.0 if d > Q else 1.) * e * (d - e); z = pz(tau); k2 = k if u < .5 or k == NK - 1 else k + 1; gy, sq = py(TT[k2]), .16 * math.exp(-e / .045) * min(1, d / Q + .3)
        if gy is not None:
            X, Y, w = pr(x, gy + .02, z); h = max(0, y - gy); s = FL / w * RB * (2.5 + .5 * h); TK.blit(im, SC(SH, s * 1.25, s * .62), float(X), float(Y), .62 / (1 + .55 * h))
        X, Y, w = pr(x, y + RB, z); s = FL / w * RB * SPR[0].shape[0] / 30; al = 1. if tau < NP * P else max(0, 1 - e / .7); DR.append((SC(SPR[a_], s * (1 + sq * .5), s * (1 - sq)), float(X), float(Y + s * sq * .3), al)); PT.setdefault(r_, {})[a_] = (float(X), float(Y), al * min(1, max(0, (tau + .75) / .2)), FL / w)
    for g in PT.values():   # 同じ列の玉を、となりどうし線で結ぶ（1/2 持ち主「球同士を線で繋ぐか お得意の」）
        k_ = sorted(g)
        for p_, q_ in zip(k_, k_[1:]):
            (x0, y0, a0, s0), (x1, y1, a1, s1) = g[p_], g[q_]; al = min(a0, a1) * .82
            if al < .01: continue
            X0, X1, Y0, Y1 = int(min(x0, x1)) - 5, int(max(x0, x1)) + 6, int(min(y0, y1)) - 5, int(max(y0, y1)) + 6; X0, Y0, X1, Y1 = max(0, X0), max(0, Y0), min(W, X1), min(H, Y1)
            if X1 <= X0 or Y1 <= Y0: continue
            m_ = np.zeros(((Y1 - Y0) * 4, (X1 - X0) * 4), np.uint8); cv2.line(m_, (int((x0 - X0) * 64), int((y0 - Y0) * 64)), (int((x1 - X0) * 64), int((y1 - Y0) * 64)), 255, max(5, int(round(.085 * 4 * (s0 + s1) / 2))), cv2.LINE_AA, 4); m_ = (cv2.resize(m_, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * al)[..., None]
            im[Y0:Y1, X0:X1] = im[Y0:Y1, X0:X1] * (1 - m_) + m_ * np.array([.96, .90, .78], np.float32)
    for d_ in DR: TK.blit(im, *d_)
    return im, 0
ORD = sorted(((LN[a_][0][k], a_, k) for a_ in range(NL) for k in range(len(LN[a_][0]))), key=lambda v: (round(v[0], 4), -abs(v[1] - (NL - 1) / 2)))
def out8(im): im = im * (1 - TXT) + TXT * np.array([.95, .90, .80], np.float32); return (np.clip(im, 0, 1) ** (1 / 1.0) * 255 + .5).astype(np.uint8)
# 画面の値はそのまま（sRGB の値で描いている）
# 1/2 持ち主「カノンのいいところだけダイジェストみたいなラインナップにするか」→ 列は曲の名場面：1小節の主題、5小節の歌う8分、9小節の16分、13小節の跳躍、43小節の弾むリズム、51・53小節のオクターブ、最後に17〜20小節のサビ
# 1/2 持ち主「246でいく？で421てきな。減り方」→ 画面の玉の数＝鳴る旋律の数が、2小節ごとに 2, 4, 6, 4, 2, 1。ROWS＝各列に玉が入る周（1個の玉は坂を2周ぶんで下りる。-1 は坂の真ん中から始まる玉）。長尺は27場面ぜんぶの横長版にする構想（「2つずつ増やして省略して、長尺化でフルに」）
# 1/2 持ち主「順番に増える感減る感は欲しいんだよな」→ 横一列の隊列で、左から2列ずつ埋まり（2・4・6）、左から2列ずつ抜け（4・2）、1周あけて右端の1個（落ちサビ）
# 1/2 持ち主「終わるのは右側のみがいいんだけど、特別扱いするのが恣意的」「6421で残せば恣意的じゃない」「左側で一本間引いてもいい」→ 右端の落ちサビも最初から隊列の一員。隊列は 2・4・6・4・2・1、間をあけず、左から抜けた結果として右端が残る。外したのは16分の列（計算でいちばん濁らない組）
# 1/2 持ち主「サビがやっぱめっちゃ早くなるな」→ 全体を3割ゆっくり（4分音符1秒）。「サビの後の落ちサビみたいなのもめっちゃ好き」→ サビ（17〜20小節）を最後に玉の補給を止め、空になった坂を1個だけが21〜24小節を弾いて下りる
def events():   # (時刻, 高さ, 強さ, 位置, 長さ秒, ばちの硬さ, 低音か)
    ev = []
    for a_ in range(NL):
        TT, DU, MI = LN[a_]; lo, hi = MI.min(), MI.max()
        for r in rows(a_):
            for t, d, m in zip(TT, DU, MI):
                if a_ < SABI and t >= P - 1e-6 and r + 1 in rows(a_): continue   # 下の隊列は、次に入った隊列と同じ音を同じ瞬間に打つ＝1回の音にまとめる
                T = T0 + r * P + t
                if T > DUR + .5: continue
                new = math.exp(-max(0, T - T0 - ENT[a_] * P - P * .7) / (P * .35)); v = .38 + .38 * min(1, new)       # 入ったばかりの列は前に、やがて周りに溶ける
                if a_ == SABI: v = .80 if r == 2 else .66 if r == 4 and t >= P - 1e-6 else .48   # サビは2小節おくれで自分を追いかける（もとの曲のカノンと同じ）。はじめの1個を前に
                if a_ == OCHI: v = .62 if r == 2 else .56 if r == 5 else .44   # ほかの列と同じく、はじめの1個と、1個になってからを前に
                bt = (t / Q) % 8; v *= 1.07 if abs(bt) < .01 or abs(bt - 4) < .01 else 1. if abs(bt - round(bt)) < .01 else .90   # 小節の頭を少し強く、裏を少し弱く
                v *= (.94 + .12 * (m - lo) / max(1, hi - lo)) * (1. if d >= Q * .9 else .90 if d >= Q * .45 else .78 if d >= Q * .2 else .72)   # 山なりの旋律は高い所を少し強く、細かい音は軽く
                ev.append((T, int(m), v, -.62 + 1.24 * a_ / (NL - 1) if a_ != OCHI else .25, float(d), .62 if a_ == SABI else .25 if a_ == OCHI else .42, False))
    # 半音（長7度・短9度も）でぶつかる瞬間は、後ろにいるほうの音だけを小さくする（音の高さは変えない）
    ev.sort(key=lambda e: -e[2]); keep = []; n_ = 0
    for e in ev:
        h = [k for k in keep if k[0] < e[0] + min(e[4], .35) - .01 and e[0] < k[0] + min(k[4], .35) - .01 and abs(k[1] - e[1]) % 12 in (1, 11)]; n_ += bool(h); keep.append((e[0], e[1], e[2] * (.38 if h else 1), *e[3:]))
    ev = keep; print('音', len(ev), 'うち小さくした音', n_)
    for n in range(8 * NR): ev.append((T0 + n * Q, [50, 45, 47, 42, 43, 38, 43, 45][n % 8], (.60 if n % 4 == 0 else .52) * (.72 if n >= 48 else .88 if n >= 40 else 1), 0., Q, .15, True))   # 原曲の通奏低音を、拍の頭で
    return ev
def wav(p): import canonsound as CS; return CS.render(events(), DUR + 1.5, p)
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
