# fibbeat.py — 数式4つで、カノン進行のEDMを作る（縦のショート）
#   持ち主 11/29：「I Made a Phonk Beat Using Only Math」の録画を見せて「これ系作って」。
#     続けて「When math sounds like a final boss」の録画と「コードはカノン進行なんだけどEDMっぽい重低音電子音で」
#   まねたのは仕組み（数式 → グラフ → 音。番号つきで1つずつ出て、最後に全部が合わさる）だけ。数式・色・字の置き方・音は自前（formulabeat・dropvote の続き）
#   元の動画とちがう所：数式はぜんぶ別（黄金比のキック／フィボナッチ数のメロディ／指数関数ですべる808／tanh の歪み）。番号は 1 から数え上げ、#4 のあとにビルドアップ、最後に #∞ で4つを上下に重ねる
#     #1 キック    y = ⌊(n+3)/φ²⌋（n は8分音符の番号）。段が1つ上がるたびにキック。φ は無理数なので、リズムは同じ形をくり返さない
#     #2 メロディ  音 = F_n mod 7（F_n はフィボナッチ数）。余りがニ長調の音階の何番目かを決める。7で割った余りは16個で1周する（鋸波2本の電子音）
#     #3 808       y = b + (a − b)e^(−6u)（u は拍）。前の音 a から次の音 b へ、指数関数ですべって着く。カノン進行の根音 D A B F# G D G A（2拍ずつ）
#     うしろの和音もカノン進行（ずらした鋸波。#∞ は拍ごとにうねらせる）
#     #4 歪み      y = tanh(g·sin θ)、g = 2^(x/2)。g が大きいほどサイン波が四角くなり、808 がざらつく
#     ビルドアップ x_k = 8(1 − 0.85^k)。スネアの間がだんだんつまって 8 に近づく
#     #∞ 4つを重ねる（16拍）。終わりは、キック1つと、低いレと、こもったDの和音が残って消える
#   130 BPM。x は拍
#   python3 tools/fibbeat.py stills ／ audio ／ all（LANG_OUT=en で英語）→ output/fibbeat1_<ja|en>.mp4
import math, os, sys, io, wave
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
BPM = 130.0; BT = 60 / BPM; NB = 8; ND = 4; INTRO = .15
T0 = [INTRO + BT * NB * i for i in range(ND + 1)]; TB = T0[ND]; TALL = TB + 8 * BT; TEND = TALL + 16 * BT; DUR = TEND + 2.2
NF = int(DUR * FPS); TALL_X = (TALL - INTRO) / BT; TB_X = (TB - INTRO) / BT
COL = [(255, 96, 132), (255, 196, 92), (100, 214, 255), (196, 128, 255)]; CB = (255, 236, 214)
PHI2 = ((1 + 5 ** .5) / 2) ** 2
def kstep(n): return np.floor((np.asarray(n) + 3) / PHI2)
KICKN = [n for n in range(0, 200) if kstep(n) > kstep(n - 1)]                       # キックが鳴る8分音符の番号
FIB7 = [0, 1]
while len(FIB7) < 16: FIB7.append((FIB7[-1] + FIB7[-2]) % 7)
SCALE = [0, 2, 4, 5, 7, 9, 11]                                                        # ニ長調の音階（レ・ミ・ファ#・ソ・ラ・シ・ド#）
PROG = [0, -5, -3, -8, -7, -12, -7, -5]                                               # カノン進行の根音 D A B F# G D G A（低いレ D2 からの半音）
NOTE = ["D", "A", "B", "F#", "G", "D", "G", "A"]
def cow_deg(X): return np.array(FIB7)[np.floor(2 * np.asarray(X)).astype(int) % 16]
def pitch808(X):
    X = np.asarray(X, float); j = np.floor(X / 2).astype(int); u = X - 2 * j; b = np.array(PROG)[j % 8]; a = np.array(PROG)[(j - 1) % 8]
    return b + (a - b) * np.exp(-6 * u)
def gain_dist(xl): return 2 ** (np.clip(xl, 0, 8) / 2)
def dist(th, g): return np.tanh(g * np.sin(th)) / np.tanh(g)

TEX = [r"$y=\left\lfloor \frac{n+3}{\varphi^{2}} \right\rfloor$", r"$\mathrm{note}=F_n \ \mathrm{mod}\ 7$", r"$y=b+(a-b)\,e^{-6u}$", r"$y=\tanh(g\,\sin\theta),\quad g=2^{x/2}$"]
NAME = [("黄金比のキック", "Golden-ratio kick"), ("フィボナッチのメロディ", "Fibonacci melody"), ("すべる808", "Sliding 808"), ("歪み", "Distortion")]
CAP = [("段が1つ上がるたびに、キック（同じ形をくり返さない）", "A kick on every step up. It never repeats"),
       ("フィボナッチ数を7で割った余りが、音階の何番目か", "Fibonacci numbers mod 7 pick the note"),
       ("カノン進行の根音へ、指数関数ですべって着く", "It slides into each Canon root, exponentially"),
       ("g が大きいほど波が四角くなって、低音がうなる", "Bigger g squares the wave. The bass growls")]
def tex_img(s, col):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    matplotlib.rcParams["mathtext.fontset"] = "cm"; fig = plt.figure(figsize=(11, 1.8), dpi=100); fig.patch.set_alpha(0)
    fig.text(.5, .5, s, ha="center", va="center", fontsize=36, color=np.array(col) / 255); buf = io.BytesIO(); fig.savefig(buf, format="png", transparent=True, dpi=100); plt.close(fig)
    im = Image.open(buf).convert("RGBA"); bb = im.getbbox(); return im.crop(bb) if bb else im
TEXI = [tex_img(TEX[i], COL[i]) for i in range(ND)]; TEXS = []
for i_ in range(ND):
    im_ = tex_img(TEX[i_], COL[i_]); sc_ = min(.95, 500 / im_.width); TEXS.append(im_.resize((int(im_.width * sc_), int(im_.height * sc_)), Image.LANCZOS))
TEXBI = tex_img(r"$x_k=8\,(1-0.85^{k})\ \longrightarrow\ 8$", CB)
BXK = [0.0]
for k_ in range(1, 80):
    v_ = 8 * (1 - .85 ** k_)
    if v_ - BXK[-1] < .09: break
    BXK.append(v_)
BXK = np.array(BXK)

GX0, GX1, GY = 120, 960, 880                                                          # 横 120〜960px に収める（スマホで見切れない）
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = (yy / H)[..., None]; d = np.sqrt((xx - W / 2) ** 2 + ((yy - 900) * .8) ** 2)
    b = np.array([16, 7, 26], np.float32) / 255 * (1 - v) + np.array([5, 3, 10], np.float32) / 255 * v
    return np.clip(b + (np.exp(-(d / 700) ** 2) * .03)[..., None] * np.array([1.0, .5, 1.3], np.float32), 0, 1).astype(np.float32)
BG = make_bg(); GS = T.glow(18); GL = T.glow(40); INK = (246, 242, 255, 255)
def sec_at(t): return ND + 1 if t >= TALL else (ND if t >= TB else int(min(ND - 1, max(0, (t - INTRO) // (BT * NB)))))
def bx(t): return (min(t, TEND) - INTRO) / BT
def px_of(xl): return GX0 + np.asarray(xl) / NB * (GX1 - GX0)
def stroke(d, buf, pts, c, w, head=True, hg=.7):
    if len(pts) > 1: d.line(pts, fill=c + (60,), width=w + 12, joint="curve"); d.line(pts, fill=c + (255,), width=w, joint="curve")
    if head and pts:
        T.add_glow(buf, GS, pts[-1][0], pts[-1][1], c, hg); r = 5 + w; d.ellipse([pts[-1][0] - r, pts[-1][1] - r, pts[-1][0] + r, pts[-1][1] + r], fill=(255, 255, 255, 255))

def draw_layer(d, buf, j, x0, x, yc, amp, w, big=False):
    """数式 j のグラフを、拍 x0 から x まで（8拍で横いっぱい）。amp は縦の大きさ（片側）"""
    c = COL[j]; xl = x - x0
    if j == 0:                                                                         # 階段。段が上がった所にキックの光
        n0 = int(round(2 * x0)); n1 = int(math.floor(2 * x)); s0 = kstep(n0); pts = []; step = amp * 2 / 7
        for n in range(n0, n1 + 1):
            yv = yc + amp - (kstep(n) - s0) * step; xa = px_of(n / 2 - x0); xb_ = px_of(min(x, (n + 1) / 2) - x0)
            pts += [(float(xa), float(yv)), (float(xb_), float(yv))]
            if n in KICKN:
                fresh = math.exp(-(x - n / 2) * 5); c2 = c + (int(70 + 150 * fresh),)
                d.line([(float(xa), yc + amp + 14), (float(xa), float(yv))], fill=c2, width=3 if not big else 4)
                if fresh > .02: T.add_glow(buf, GL if big else GS, float(xa), float(yv), c, .9 * fresh)
        stroke(d, buf, pts, c, w)
    elif j == 1:                                                                       # 余り（0〜6）を、高さのちがう短い棒で。鳴った棒が光る
        n0 = int(round(2 * x0)); n1 = int(math.floor(2 * x)); step = amp * 2 / 6; hw = (5 if big else 3)
        for n in range(n0, n1 + 1):
            dg = FIB7[n % 16]; yv = float(yc + amp - dg * step); xa = float(px_of(n / 2 - x0)) + 4; xe = float(px_of(min(x, n / 2 + .42) - x0))
            fresh = math.exp(-(x - n / 2) * 6); cc = tuple(int(v + (255 - v) * .45 * fresh) for v in c)
            d.rounded_rectangle([xa, yv - hw - 2 * fresh, max(xa + 2 * hw, xe), yv + hw + 2 * fresh], radius=hw, fill=cc + (255,))
            if big: d.text((xa + 22, yv - 34), str(dg), font=T.fnt(34), fill=c + (int(130 + 125 * fresh),), anchor="mm")
            if fresh > .02: T.add_glow(buf, GS, xa + 10, yv, c, .8 * fresh)
    elif j == 2:                                                                       # 音の高さ（半音）。すべって次の音に着く
        xs = np.linspace(x0, max(x0 + 1e-3, x), max(2, int(xl * 200))); ys = pitch808(xs); step = amp * 2 / 13
        pts = list(zip(px_of(xs - x0).tolist(), (yc + amp - (ys + 12.5) * step).tolist())); stroke(d, buf, pts, c, w)
        if big:
            for k in range(int(round(x0 / 2)), int(math.floor(x / 2)) + 1):
                xa = px_of(2 * k - x0 + .55); yv = yc + amp - (PROG[k % 8] + 12.5) * step
                if 2 * k + .3 <= x: d.text((float(xa), float(yv) - 40), NOTE[k % 8], font=T.fnt(36), fill=c + (220,), anchor="mm")
    else:                                                                              # 歪んだ波（いまの g で）。波は時間とともに流れる
        g = float(gain_dist(xl)) if big else 5.0; th = np.linspace(0, 4 * math.pi, 400) + x * math.pi
        xs = np.linspace(GX0, GX1, 400); ys = dist(th, g); pts = list(zip(xs.tolist(), (yc - ys * amp).tolist()))
        d.line(pts, fill=c + (60,), width=w + 12, joint="curve"); d.line(pts, fill=c + (255,), width=w, joint="curve")
        return g

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); i = sec_at(t); x = bx(t); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    pulse = math.exp(-(x % 1) * 5) if INTRO <= t < TEND else 0.0
    T.fit_text(d, (W / 2, 150), T.tr("数式4つで、EDMは作れる？", "Can four formulas make an EDM drop?"), 58, 840, INK)
    if i == ND:                                                                        # ビルドアップ：スネアの間がつまっていく
        xb = x - TB_X; d.line([(GX0, 1100), (GX1, 1100)], fill=(90, 80, 120, 150), width=2)
        for k in range(0, NB + 1): xx_ = px_of(k); d.line([(xx_, 1092), (xx_, 1108)], fill=(90, 80, 120, 150), width=2)
        for k, v in enumerate(BXK):
            if v > xb: break
            px = float(px_of(v)); hh = 60 + 520 * (k / (len(BXK) - 1)) ** 1.3; fresh = math.exp(-(xb - v) * 6)
            d.line([(px, 1100), (px, 1100 - hh)], fill=CB + (int(110 + 145 * fresh),), width=6); T.add_glow(buf, GS, px, 1100 - hh, CB, .25 + .5 * fresh)
        d.text((W / 2, 330), T.tr("ビルドアップ", "Build-up"), font=T.fnt(90), fill=CB + (255,), anchor="mm")
        im = TEXBI; sc_ = min(2.0, 820 / im.width, 130 / im.height); im2 = im.resize((int(im.width * sc_), int(im.height * sc_)), Image.LANCZOS); ov.alpha_composite(im2, (int(W / 2 - im2.width / 2), 1330))
        T.fit_text(d, (W / 2, 1520), T.tr("スネアの間が、だんだんつまって 8 に近づく", "The gaps shrink as the snares close in on 8"), 36, 840, (220, 214, 236, 255), bold=False)
        buf = buf + np.float32(.06 * min(1.0, xb / 8) ** 2)
        return finish(buf, ov, fi, t)
    if i == ND + 1:                                                                    # #∞：4つを上下に重ねる
        x0 = min(x, TALL_X + math.floor((x - TALL_X - 1e-6) / NB) * NB); fin = t >= TEND
        d.text((W / 2, 320), "#∞", font=T.fnt(int(140 * (1 + .06 * pulse))), fill=CB + (255,), anchor="mm")
        for j in range(ND):
            yc = 600 + j * 250; d.line([(GX0, yc + 90), (GX1, yc + 90)], fill=(70, 60, 100, 100), width=1)
            draw_layer(d, buf, j, x0, x, yc, 80, 4)
            d.text((GX0, yc - 115), f"#{j + 1}  " + T.tr(NAME[j][0], NAME[j][1]), font=T.fnt(30), fill=COL[j] + (230,), anchor="lm")
            im = TEXS[j]; ov.alpha_composite(im, (int(GX1 - im.width), int(yc - 115 - im.height / 2)))   # #∞ でも数式を見せる（持ち主 11/29「ビート系の♾️パートは数式も見せた方がいい」）
        buf = buf + np.float32(.07 * pulse)
        if fin: buf = buf + np.float32(.06 * math.exp(-(t - TEND) * 2.5))
        return finish(buf, ov, fi, t)
    x0 = i * NB; c = COL[i]
    d.text((W / 2, 310), f"#{i + 1}", font=T.fnt(int(140 * (1 + .05 * pulse))), fill=c + (255,), anchor="mm")
    d.text((W / 2, 420), T.tr(NAME[i][0], NAME[i][1]), font=T.fnt(46), fill=(232, 226, 246, 255), anchor="mm")
    if i == 3:
        g = draw_layer(d, buf, 3, x0, x, GY - 60, 200, 6, big=True)                   # 上：いまの g の波。下：g = 2^(x/2) が大きくなっていくグラフ
        gy0 = 1230; d.line([(GX0, gy0), (GX1, gy0)], fill=(90, 80, 120, 140), width=2)
        xs = np.linspace(0, max(1e-3, x - x0), max(2, int((x - x0) * 120))); pts = list(zip(px_of(xs).tolist(), (gy0 - (gain_dist(xs) - 1) / 15 * 150).tolist())); stroke(d, buf, pts, c, 4, hg=.5)
        d.text((GX1, gy0 - 175), f"g = {g:.1f}", font=T.fnt(40), fill=c + (255,), anchor="rm")
    else:
        d.line([(GX0, GY + 240), (GX1, GY + 240)], fill=(80, 70, 110, 140), width=2)
        for k in range(0, NB + 1): xx_ = px_of(k); d.line([(xx_, GY + 232), (xx_, GY + 248)], fill=(80, 70, 110, 140), width=2)
        if t >= INTRO: draw_layer(d, buf, i, x0, x, GY, 220, 6, big=True)
    im = TEXI[i]; sc_ = min(2.0, 820 / im.width, 140 / im.height); im2 = im.resize((int(im.width * sc_), int(im.height * sc_)), Image.LANCZOS); ov.alpha_composite(im2, (int(W / 2 - im2.width / 2), 1330))
    T.fit_text(d, (W / 2, 1530), T.tr(CAP[i][0], CAP[i][1]), 36, 840, (220, 214, 236, 255), bold=False)
    for k in range(ND):                                                                # 下に4つの番号（いまの番号が光る）
        cx = W / 2 + (k - 1.5) * 160; on = k == i; cc = COL[k] + ((255 if on else 80),)
        d.ellipse([cx - 44, 1700 - 44, cx + 44, 1700 + 44], outline=cc, width=4 if on else 2); d.text((cx, 1700), str(k + 1), font=T.fnt(44), fill=cc, anchor="mm")
    buf = buf + np.float32(.03 * pulse)
    return finish(buf, ov, fi, t)
def finish(buf, ov, fi, t):
    out = np.asarray(Image.alpha_composite(Image.fromarray(T.to_frame(buf, None, grain=fi)).convert("RGBA"), ov).convert("RGB"))
    g = min(T.sstep(0, .12, t), 1 - T.sstep(DUR - .8, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def saw(ph): return 2 * np.mod(ph, 1.0) - 1
def synth(path):
    N = int(SR * DUR); tt = np.arange(N) / SR; X = (np.minimum(tt, TEND) - INTRO) / BT; live = ((tt >= INTRO) & (tt < TEND)).astype(np.float32)
    sec = np.where(tt >= TALL, ND + 1, np.where(tt >= TB, ND, np.clip(((tt - INTRO) // (BT * NB)).astype(int), 0, ND - 1)))
    inf = (sec == ND + 1).astype(np.float32); bd = (sec == ND).astype(np.float32); xb = X - TB_X
    def lp(x, fc): return K._lp(x.astype(np.float32), fc)
    def hp(x, fc): return x - lp(lp(x, fc), fc)
    from scipy.signal import lfilter
    def vcf(src, cut):
        cut = np.broadcast_to(np.asarray(cut, float), src.shape); o = np.zeros(len(src), np.float32); zi = np.zeros(1)
        for k in range(0, len(src), 256):
            c = math.exp(-2 * math.pi * cut[k] / SR); oo, zi = lfilter([1 - c], [1, -c], src[k:k + 256], zi=zi); o[k:k + 256] = oo
        return lp(o, 4000)
    def at(tsec): return int(round((INTRO + tsec * BT) * SR))                         # 拍 → サンプル
    rng = np.random.default_rng(3); n = rng.normal(0, 1, N).astype(np.float32)
    def put(dst, a0, x, g=1.0):
        if a0 >= N or a0 < 0: return
        k = min(len(x), N - a0); dst[a0:a0 + k] += x[:k] * g
    # キック（段が上がった所だけ）
    ks = np.arange(int(.45 * SR)) / SR; kick1 = np.tanh(np.sin(2 * np.pi * np.cumsum(46 + 150 * np.exp(-ks * 28)) / SR) * 2.6) * np.exp(-ks * 6.5)
    kick1[:int(.004 * SR)] += rng.normal(0, .5, int(.004 * SR)); kick = np.zeros(N, np.float32)
    for nn in KICKN:
        xk = nn / 2
        if xk * BT + INTRO >= TEND: break
        gk = 1.35 if xk < 8 else 1.0 if xk >= TALL_X else (.55 if xk < TB_X else (.7 if xk < TB_X + 6 else 0.0))   # #2〜#4 は控えめ、ビルドアップの最後の2拍は止める
        put(kick, at(xk), kick1, gk)
    # メロディ（8分ごと。鋸波2本を少しずらした電子音。音の頭でこもりが開いて、すぐ閉じる）
    cs = np.arange(int(.40 * SR)) / SR; mel = np.zeros(N, np.float32); melR = np.zeros(N, np.float32)
    for nn in range(int(TEND / BT * 2) + 2):
        xk = nn / 2
        if INTRO + xk * BT >= TEND: break
        if xk < 8: continue
        g = 3.2 if xk < 16 else (.32 if xk < TB_X else (.5 + .4 * (xk - TB_X) / 8 if xk < TALL_X else 1.25))   # #2 は1人で鳴るので大きめ。#∞ は低音に埋もれないように
        f = K.mtof(74 + SCALE[FIB7[nn % 16]])
        ph1 = f * cs; ph2 = f * 1.006 * cs; wl = saw(ph1) * .7 + saw(ph2 * .5) * .3; wr = saw(ph2) * .7 + saw(ph1 * .5) * .3   # 右と左で少しずらす。1オクターブ下を少し混ぜる
        env = np.exp(-cs * 7) * np.minimum(1, cs / .004); cut = 600 + 2600 * np.exp(-cs * 18)
        wl = vcf(wl * env, cut); wr = vcf(wr * env, cut)
        put(mel, at(xk), wl, g * .42); put(melR, at(xk), wr, g * .42)
    # うしろの和音：カノン進行（2拍ずつ）。ずらした鋸波を3本ずつ。#∞ は拍ごとに音量がうねる（キックに合わせて息をする）
    ci = (np.floor(np.maximum(X, 0) / 2).astype(int)) % 8; pad = np.zeros(N, np.float32)
    for q in range(4):
        fq = np.array([K.mtof(K.canon_tones(c, 57, 78)[q]) for c in range(8)])[ci]
        for det in (-.011, 0, .010): pad += saw(np.cumsum(fq * (1 + det)) / SR) / 12
    padcut = np.where(bd > 0, 400 + 2600 * np.clip(xb / 8, 0, 1) ** 2, np.where(inf > 0, 2600.0, 1100.0))
    pad = vcf(pad, padcut) * np.where(sec == 0, 0.0, np.where(inf > 0, 1.0, np.where(bd > 0, .9, .45))) * (1 - .7 * np.exp(-np.mod(X, 1) * 5) * inf)
    tz = np.arange(N) / SR; endpad = np.zeros(N, np.float32)
    for m in K.canon_tones(0, 50, 69)[:4]:
        for det in (-.006, .006): endpad += saw(K.mtof(m) * (1 + det) * tz) / 8
    endpad = lp(lp(endpad, 800), 800)
    # 808：すべる音の高さ、歪みの g
    f808 = K.mtof(38) * 2 ** (pitch808(X) / 12); ph = 2 * np.pi * np.cumsum(f808) / SR
    xl = X - 24; g = np.where(sec == 3, gain_dist(xl), np.where(inf > 0, 5.0, 1.2))
    b808 = np.tanh(g * np.sin(ph)) / np.tanh(g); u = np.mod(X, 2); b808 *= .72 + .28 * np.exp(-u * 1.8)
    b808 = lp(b808, 1600); on808 = ((sec == 2) | (sec == 3)).astype(np.float32) + inf
    sub = np.sin(ph) * .5 * on808
    # ハイハット（8分。#∞ は16分）・スネア（2拍目と4拍目。#∞）
    hn = lp(lp(hp(n, 3000), 4400), 4400)
    hat = hn * (np.exp(-34 * np.mod(X * 2, 1)) * (1 - inf) + np.exp(-38 * np.mod(X * 4, 1)) * inf * .9) * .40 * (sec >= 1)
    sn = lp(lp(hp(n, 700), 3200), 3200); snare = np.zeros(N, np.float32); ss = np.arange(int(.25 * SR)) / SR
    sn1 = (rng.normal(0, 1, len(ss)) * np.exp(-ss * 16) + np.sin(2 * np.pi * 185 * ss) * np.exp(-ss * 30) * 1.2); sn1 = lp(hp(sn1.astype(np.float32), 200), 3400)
    for b in range(int(TALL_X), int(TEND / BT) + 2):
        if b % 2 == 1 and INTRO + b * BT < TEND: put(snare, at(b), sn1, .9)
    roll = np.zeros(N, np.float32)
    for k, v in enumerate(BXK):
        uu = k / (len(BXK) - 1); put(roll, at(TB_X + v), sn1, .45 + .75 * uu)
    rise = lp(lp(hp(n, 500) * np.clip(xb / 8, 0, 1) ** 2 * .3 * bd, 2800), 2800)
    crash = lp(hp(n, 1200), 4200) * np.exp(-np.maximum(tt - TALL, 0) * 2.6) * (tt >= TALL) * .5
    duck = 1 - .65 * np.exp(-np.mod(X * 2, 1) * 8) * np.isin(np.floor(2 * X).astype(int), KICKN)   # キックの所で、808 とメロディを少し下げる
    solo808 = np.where(sec == 2, 1.0, np.where(sec == 3, .9, .75))
    mix = kick + pad * .55 + ((mel + melR) * .5 + (b808 * .55 * solo808 + sub * np.where(inf > 0, .42, .6)) * on808 * (1 - bd * np.clip(xb / 3, 0, 1))) * duck + hat + snare + roll + rise + crash
    mix = mix * live
    te = np.maximum(tt - TEND, 0); tl = (tt >= TEND).astype(np.float32)                 # 終わり：キック1つと、低いレと、こもったDの和音が残って消える
    mix += (np.tanh(np.sin(2 * np.pi * np.cumsum(44 + 90 * np.exp(-te * 26)) / SR) * 2.0) * np.exp(-te * 4) + np.tanh(1.6 * np.sin(2 * np.pi * K.mtof(26) * te)) * np.exp(-te * 1.4) * .55 + endpad * np.exp(-te * 1.2) * np.minimum(1, te / .02) * .5) * tl
    L = mix + (mel - melR) * .25 * live; R = mix - (mel - melR) * .25 * live; fade = np.clip((DUR - tt) / .5, 0, 1)
    st = np.stack([L * fade, R * fade], 1); st = np.tanh(st * 1.2) / 1.2; st *= LEVEL / (np.abs(st).max() + 1e-9)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
LEVEL = float(os.environ.get("LEVEL", ".40"))

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_fibbeat", exist_ok=True); os.makedirs("output", exist_ok=True)
    print("長さ", round(DUR, 1), "区切り", [round(v, 2) for v in T0], "ビルドアップ", round(TB, 2), "#∞", round(TALL, 2), "終わり", round(TEND, 2))
    print("キック（8分の番号、最初の16個）", KICKN[:16], " F_n mod 7", FIB7, " ビルドアップの打数", len(BXK))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_fibbeat/s", at=[(T0[i] + 3.0) / DUR for i in range(4)] + [(TB + 2.8) / DUR, (TALL + 5) / DUR, (TEND + .2) / DUR])); sys.exit()
    if cmd == "audio": synth("build_fibbeat/a.wav"); sys.exit()
    out = f"output/fibbeat1_{T.LANG}.mp4"; synth("build_fibbeat/a.wav"); T.encode(NF, make_frame, "build_fibbeat/a.wav", out); print(out)
