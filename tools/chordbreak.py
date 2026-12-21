# chordbreak.py — 落ちるボールの原本（chordwood）に、しくみを1つ足した2本（持ち主 12/20「1と2」）
#   MODE=break：板を重ねた柱を玉が1枚ずつ割っていく。左から 12枚 … 21枚。玉は18秒で 12 … 21回 はねるので、どの柱も18秒でちょうど割りきり、全部の玉が同時に土台に着く
#     （元ネタの型：海外で「Will the ball break through the wood?」1,470万回。うちの核＝カノン進行と「全部そろう」をのせた）
#   MODE=chord：どの玉も D の和音の音（D F# A）だけを鳴らす。ばらばらに鳴っていた音が、18秒後に全部同時に当たってひとつの D の和音になる
#     （元ネタの型：「Can 10 Balls Build One Chord?」34.8万回）
#   はね方と周期は原本と同じ。キャプションは共通ルール（読点・体言止め・助詞止め・倒置・擬人化なし）
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
MODE = os.environ.get("MODE", "break")
NB, CYC, INTRO, OUTRO = 10, float(os.environ.get("CYC", "18")), .9, 2.8   # CYC=36：全体をゆっくり（持ち主 12/16「カノンボールを全体遅くして、ゆっくり奏でられるバージョン」）。高さは同じで、重力だけ弱くなる
SEC = f"{CYC:g}"; SLOW = CYC != 18.0
EN = os.environ.get("EN") == "1"                                       # 英語のあしらい（持ち主 12/21「音や動きに合わせて英語も反応する」「目立ちすぎないように」）
DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
PER = [CYC / (12 + i) for i in range(NB)]; HMAX = 760.0 if MODE == "chord" else 560.0; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
XL, XR, PADY = 72, 1008, 1330; DX = (XR - XL) / NB; RB = 25; MATS3 = ("wood", "bamboo", "hollow")
CHL = CYC / 8                                                          # 和音1つの長さ（18秒で8つ＝1周）
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO - 1e-6 else 0
def tones(ci): return K.canon_tones(0 if MODE == "chord" else ci, 52, 110)[:NB]          # 低い方から10音（およそ E3〜F#6）
# ---- ジングルベル版（JINGLE=1。持ち主 12/21「A」＝板を割る型のまま曲をジングルベルに替える） ----
#   曲：ジングルベル（J. ピアポント、1857年。パブリックドメイン）のサビ前半8小節（32拍）を18秒に。1小節＝2.25秒（約107BPM）
#   板の音は jinglewood と同じ決まり：左3つ＝今の和音の土台、残り7つ＝今の旋律の音をオクターブちがいで。どの玉が着地しても旋律の音が鳴る
JINGLE = os.environ.get("JINGLE") == "1"
if JINGLE:
    J_CH = {"C": (48, 52, 55), "F": (41, 45, 48, 53), "G7": (43, 47, 50, 53), "D7": (38, 42, 45, 48)}
    J_PROG = ["C", "C", "C", "C", "F", "C", "D7", "G7"]
    J_MEL = [("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4),
             ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("E", 1), ("D", 1), ("D", 1), ("E", 1), ("D", 2), ("G", 2)]
    assert abs(sum(d_ for _, d_ in J_MEL) - 32) < 1e-9
    J_MIDI = {"C": 72, "D": 74, "E": 76, "F": 77, "G": 79}; J_BT = CHL / 4; J_MT = []; _a = 0.0
    for n_, d_ in J_MEL: J_MT.append(INTRO + _a * J_BT); _a += d_
    def tones_t(t):
        tt = INTRO + ((t - INTRO) % CYC) if t >= INTRO else INTRO
        r = J_CH[J_PROG[chord_at(tt)]]; k = max(0, int(np.searchsorted(J_MT, tt + 1e-6, "right")) - 1); m = J_MIDI[J_MEL[k][0]]
        base = [r[0] - 12 if r[0] >= 48 else r[0], r[2] if len(r) > 2 else r[1], r[0] + 12]
        return base + [m - 24, m - 12, m - 12, m, m, m + 12, m + 12]
    tones = lambda ci: tones_t(INTRO + ci * CHL)
def col(i):                                                            # やわらかい色：桃 → 橙 → 黄
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
TH = 16; NL = [12 + i for i in range(NB)]                             # 板1枚の厚さ・枚数
def nbroken(i, t): return 0 if t < INTRO else min(NL[i], int((t - INTRO + 1e-6) // PER[i]))   # t までに割れた枚数（着地のたびに1枚）
def floor(i, t):
    """玉の弧の基準の高さ（土台から上）。着地 k のあと、次の板の上面へ一定の速さで下りる（着地の瞬間に板の上面とぴったり合う）"""
    if MODE != "break": return 0.0
    if t < INTRO: return NL[i] * TH
    k = (t - INTRO) / PER[i]; kk = math.floor(k + 1e-6)
    if kk >= NL[i]: return 0.0
    return (NL[i] - kk) * TH - TH * (k - kk)
def top(i, t): return 0.0 if MODE != "break" else (NL[i] - nbroken(i, t)) * TH if t >= INTRO else NL[i] * TH   # 柱のいちばん上（割れていない板）
def ypos(i, t):
    """板の上からの高さ。t=INTRO で全員が着地。その前は、上から落ちてくる"""
    if t < INTRO: tau = PER[i] / 2 - (INTRO - t); return max(0.0, HT[i] - .5 * G * (tau + PER[i] / 2 - PER[i] / 2) ** 2) if tau >= 0 else HT[i]
    ph = ((t - INTRO) % PER[i]); return .5 * G * ph * (PER[i] - ph)
def landings():
    ev = []
    for i in range(NB):
        k = 0
        while True:
            t = INTRO + k * PER[i]
            if t > DUR - .3: break
            ev.append((t, i)); k += 1
    return sorted(ev)
EV = landings(); TE = np.array([e[0] for e in EV])

# ---------- 絵 ----------
def board(w, h, seed, tones_=T.WOOD, vertical=False):
    if vertical: b = T.wood_stack(h, w, 1, seed=seed, gap=0, tones=tones_); return np.ascontiguousarray(np.rot90(b))
    return T.wood_stack(w, h, 1, seed=seed, gap=0, tones=tones_)
DARK = (np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32))
def make_bg():
    b = np.zeros((H, W, 3), np.float32)
    panel = T.wood_stack(W, 160, 12, seed=77, gap=3, tones=DARK)       # 暗い木の壁（横板）
    b[:panel.shape[0]] = panel[..., :3] * panel[..., 3:4]; b[panel.shape[0]:] = panel[-1:, :, :3] * .6
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b *= (1 - .55 * np.clip(np.hypot((xx - W / 2) / W, (yy - 1000) / H) * 1.6 - .2, 0, 1) ** 1.5)[..., None]   # まわりを落とす
    b *= .62; b += (np.exp(-((yy - 900) / 700) ** 2) * .05)[..., None] * np.array([1, .8, .6], np.float32)
    return np.clip(b, 0, 1).astype(np.float32)
BG = make_bg()
PILLAR = [board(int(DX) - 30, int(HT[i]), 40 + i, (np.array([.80, .62, .42], np.float32), np.array([.64, .45, .28], np.float32)), vertical=True) for i in range(NB)]
PAD = [board(int(DX) - 14, 34, 60 + i) for i in range(NB)]
STACK = [T.wood_stack(int(DX) - 22, TH, NL[i], seed=200 + i, gap=2) for i in range(NB)] if MODE == "break" else None
SPR = [T.sprite(col(i), RB) for i in range(NB)]; GL = T.glow(46); GLS = T.glow(22)
f_note = T.fnt(40); f_cnt = T.fnt(64); LCOL = np.array([1.0, .93, .80], np.float32)          # 線の色（生成りの糸）
def squash(sp, k):
    """ボールを縦に k 倍（面積はそのまま）。下はしをそろえる"""
    h, w = sp.shape[:2]; nh, nw = max(2, int(round(h * k))), max(2, int(round(w / math.sqrt(k))))
    return cv2.resize(sp, (nw, nh), interpolation=cv2.INTER_LINEAR)

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); ci = chord_at(t); tn = tones(ci)
    for i in range(NB):                                                # 柱（はねる高さ）
        if MODE == "break": continue
        x = XL + (i + .5) * DX; pl = PILLAR[i]; T.paste(buf, pl, int(x - pl.shape[1] / 2), int(PADY - pl.shape[0]), .26)
    nland = int(np.searchsorted(TE, t, "right")); ST = []
    for i in range(NB):                                                # 先に、ボールの位置を全部出す（線を引くため）
        ks = [e[0] for e in EV if e[1] == i and e[0] <= t]; e_ = t - ks[-1] if ks else 9.0
        ST.append((e_, 6 * math.exp(-e_ / .07) * math.sin(math.pi * min(1, e_ / .14)) if e_ < .4 else 0.0, ypos(i, t) + floor(i, t)))
    # ボールどうしをつなぐ線（持ち主 11/28「球同士を繋ぐ線はあったほうがいい」。元の chord1 と同じく、となりのボールの中心を順につなぐ。そろうと1本のまっすぐな線になる）
    # 線を引く範囲は、板の柱の高さぶんも上までとる（持ち主 12/21「1番左の球の紐が外れてる」：柱の上の玉が範囲からはみ出していた）
    y0 = int(PADY - HMAX - (max(NL) * TH if MODE == "break" else 0) - 90); lm = np.zeros((PADY + 30 - y0, W), np.uint8)
    pts = np.array([[(XL + (i + .5) * DX) * 16, (PADY + ST[i][1] - ST[i][2] - RB - y0) * 16] for i in range(NB)], np.float64).round().astype(np.int32)
    cv2.polylines(lm, [pts], False, 255, 3, cv2.LINE_AA, 4); lf = lm.astype(np.float32) / 255; lg = cv2.GaussianBlur(lf, (0, 0), 7)
    reg = buf[y0:PADY + 30]; reg[:] = 1 - (1 - reg) * (1 - (lg * .34)[..., None] * LCOL); reg[:] = reg * (1 - (lf * .82)[..., None]) + LCOL * (lf * .82)[..., None]
    for i in range(NB):
        x = XL + (i + .5) * DX; e_, dip, y = ST[i]
        tp = top(i, t); nb = nbroken(i, t)
        if e_ < .6: T.add_glow(buf, GL, x, PADY - tp + 6 + dip, col(i), .55 * math.exp(-e_ / .16))      # 板にやわらかい光
        T.paste(buf, PAD[i], int(x - PAD[i].shape[1] / 2), int(PADY + dip))
        if MODE == "break":
            st = STACK[i]; rem = NL[i] - nb
            if rem > 0: T.paste(buf, st[nb * TH:], int(x - st.shape[1] / 2), int(PADY - rem * TH + dip))
            kk = int(round((t - e_ - INTRO) / PER[i])) if e_ < 9 else 0                                # いまの破片を出した着地が何回目か
            if nb > 0 and e_ < .9 and 1 <= kk <= NL[i]:                                               # 板が残っていた着地だけ破片を出す（持ち主 12/21「全部外れた後のバウンドなのに木の破片が出るのはおかしい」）                                                                    # 割れた板：左右に分かれて落ちる
                piece = st[(nb - 1) * TH:nb * TH]; hw = piece.shape[1] // 2; fy = PADY - (rem + 1) * TH + 1400 * e_ * e_ / 2 * 1.0
                al = max(0.0, 1 - e_ / .9)
                for sgn, part in ((-1, piece[:, :hw]), (1, piece[:, hw:])):
                    ang = sgn * 40 * e_; M = cv2.getRotationMatrix2D((part.shape[1] / 2, part.shape[0] / 2), -ang, 1.0)
                    pr = cv2.warpAffine(part, M, (part.shape[1], part.shape[0] + 20), borderValue=(0, 0, 0, 0))
                    T.paste(buf, pr, int(x + (sgn * hw / 2) - hw / 2 + sgn * 90 * e_), int(fy), al)
        k = 1 - .16 * math.exp(-e_ / .045) if e_ < .25 else 1.0                                       # 着地で少しつぶれる
        sp = SPR[i] if k > .995 else squash(SPR[i], k); yc = PADY + dip - y - sp.shape[0] / 2 + 4
        T.add_glow(buf, GLS, x, PADY + dip - y - RB, col(i), .10)
        T.blit(buf, sp, x, yc)
    def draw(d):
        INK = (246, 238, 226, 255)
        if MODE == "break":
            T.fit_text(d, (W / 2, 168), (T.tr("ジングルベルの板を玉が割っていく", "Balls break wooden layers to Jingle Bells") if JINGLE else T.tr("カノン進行の板を玉が割っていく", "Balls break wooden layers to Pachelbel's Canon")), 66, 980, (255, 214, 128, 255))
            T.fit_text(d, (W / 2, 252), T.tr("全部同時に底に着く？", "Will they all hit the bottom together?"), 66, 980, INK)
            d.text((W / 2, 344), T.tr(f"割れた板 {sum(nbroken(k, t) for k in range(NB))}", f"Boards broken {sum(nbroken(k, t) for k in range(NB))}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        else:
            T.fit_text(d, (W / 2, 168), T.tr("10個のボールは18秒後に", "10 bouncing balls in 18 seconds"), 66, 980, (255, 214, 128, 255))
            T.fit_text(d, (W / 2, 252), T.tr("ひとつの和音になる？", "Can they build one chord?"), 66, 980, INK)
            d.text((W / 2, 344), T.tr(f"鳴った音 {nland}", f"Notes played {nland}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        for i in range(NB):
            x = XL + (i + .5) * DX; d.text((x, PADY + 80), NOTE[tn[i] % 12], font=f_note, fill=(236, 226, 210, 255), anchor="mm")
        names = J_PROG if JINGLE else ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
        if MODE == "chord": d.text((W / 2, PADY + 156), T.tr("どの玉も D の和音の音だけを鳴らす", "Every ball plays only a note of D major"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        elif t >= INTRO: d.text((W / 2, PADY + 156), T.tr(f"いまの和音  {names[ci]}", f"Now: {names[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        cap = None; tc = t - INTRO
        if CYC / 2 - .3 <= tc < CYC / 2 + 1.4: cap = T.tr("1つおきにそろった", "Every other ball lines up")
        if tc >= CYC - .15: cap = T.tr(f"{SEC}秒後に全部そろって底に着いた", f"After {SEC} s they all hit the bottom together") if MODE == "break" else T.tr(f"{SEC}秒後に全部そろって D の和音になった", f"After {SEC} s: one D major chord")
        if cap:
            a0 = (INTRO + CYC / 2 - .3) if tc < CYC * 2 / 3 else (INTRO + CYC - .15); a = int(255 * min(1, (t - a0) / .25))
            T.fit_text(d, (W / 2, 1640), cap, 54, 980, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), (T.tr(f"左から 12枚 13枚 … 21枚。どの玉も{SEC}秒でちょうど割りきる", f"From left: 12, 13 … 21 boards, all broken in exactly {SEC} s") if MODE == "break" else T.tr(f"左から 12回 13回 … 21回。{SEC}秒でちょうど整数回はねる", f"From left: 12, 13 … 21 bounces in exactly {SEC} s")), 32, 980, (190, 178, 160, 255), bold=False)
        if EN and MODE == "break" and T.LANG == "ja": en_accent(d, t)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

# ---------- 英語のあしらい（動きは玉と板のきまりから出す。新しい動きは足さない） ----------
#   上：PACHELBEL CANON IN D … 和音が変わるたびに少しだけ明るくなって戻る
#   中：WILL THEY ALL HIT THE BOTTOM TOGETHER? … 割れた板の割合だけ左から文字が明るくなる（全部割れると全部明るい）
#   下：LAYERS LEFT nnn … 残りの板の数。板が割れるたびに数字が少しだけ明るくなって戻る
FENB = lambda s_: __import__("PIL.ImageFont", fromlist=["x"]).truetype("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", s_)
EF1, EF2, EF3 = FENB(24), FENB(34), FENB(24); NTOT = sum(NL)
BT = sorted(INTRO + k * PER[i] for i in range(NB) for k in range(1, NL[i] + 1))   # 板が1枚割れる時刻（全部）
def _trk(d, y, s_, f, cols, track, amps=None):
    w = sum(d.textlength(c, font=f) for c in s_) + track * (len(s_) - 1); x = W / 2 - w / 2
    for j, (c, cl) in enumerate(zip(s_, cols)):
        cw = d.textlength(c, font=f); dy = amps[j] if amps else 0.0
        d.text((x, y + dy), c, font=f, fill=cl, anchor="lm"); x += cw + track
def _mix(a, b, u): return tuple(int(a[j] + (b[j] - a[j]) * u) for j in range(3)) + (255,)
def en_accent(d, t):
    DIM, BR, GOLD = (150, 136, 116), (240, 230, 212), (255, 214, 128)
    past = TE[(TE <= t) & (TE >= INTRO)]
    # 全部の玉が同時に着地した瞬間（最初と18秒後）だけ、英語が「トン」と少し沈む。ばらばらの着地では動かさない（持ち主 12/21「バラバラになってくるとノイズになる」）
    tz = [z for z in (INTRO, INTRO + CYC) if z <= t]; el = (t - tz[-1]) if tz else 9.0
    jt = lambda a: a * math.exp(-el / .07) * math.sin(math.pi * min(1, el / .14)) if el < .4 else 0.0
    tc = t - INTRO; ec = math.exp(-((tc % CHL) if tc >= 0 else 9) / .35) * .45
    s1 = "JINGLE  BELLS  IN  C" if JINGLE else "PACHELBEL  CANON  IN  D"; _trk(d, 96, s1, EF1, [_mix(DIM, BR, ec)] * len(s1), 7, [jt(2)] * len(s1))
    nb = sum(nbroken(k, t) for k in range(NB)); pr = nb / NTOT; s2 = "WILL THEY ALL HIT THE BOTTOM TOGETHER?"; n2 = len(s2)
    us = [float(np.clip(pr * (n2 + 3) - j, 0, 1)) for j in range(n2)]; cols = [_mix(DIM, GOLD if pr >= 1 else BR, u) for u in us]
    def lit(j):                                                        # j 文字目が明るくなりはじめた時刻：その文字の分だけ板が割れた瞬間
        need = int(j * NTOT / (n2 + 3)) + 1; return BT[min(need, NTOT) - 1]
    def jc(j):
        e_ = t - lit(j); return 4 * math.exp(-e_ / .07) * math.sin(math.pi * min(1, e_ / .14)) if 0 <= e_ < .4 else 0.0
    _trk(d, 440, s2, EF2, cols, 3, [jt(3.5) + jc(j) for j in range(n2)])   # 明るくなりはじめた文字が1文字ずつ「トン」と沈む（持ち主 12/21「オーバラップに合わせて1文字ずつはびっくりして欲しい」）
    pk = min(1.0, float(np.exp(-(t - past[-1]) / .18)) * .6) if len(past) else 0.0
    s3 = f"10 BALLS  /  LAYERS LEFT  {NTOT - nb:3d}  /  {SEC} SEC"; _trk(d, 1716, s3, EF3, [_mix(DIM, BR, pk)] * len(s3), 6, [jt(2.5)] * len(s3))

def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    seen = set()
    for (t, i) in sorted(EV):
        m = (tones_t(t) if JINGLE else tones(chord_at(t)))[i]; v = .62 + .25 * (1 - i / NB)
        if JINGLE and t >= INTRO and i >= 3:                            # 旋律の音が変わってから最初の着地だけ強く（「ジン・グル・ベー・ル」の刻みが浮かぶ。jinglewood と同じ決まり）
            tt = INTRO + ((t - INTRO) % CYC); k = max(0, int(np.searchsorted(J_MT, tt + 1e-6, "right")) - 1) + 1000 * int((t - INTRO) // CYC)
            if k not in seen: seen.add(k); v = 1.0
            else: v *= .7
        a.note(t, m, vel=v, pan=.15 + .7 * i / (NB - 1), mat=MATS3[i % 3])
    chs = [J_CH[c][:3] for c in J_PROG] if JINGLE else (K.CANON[:1] * 8 if MODE == "chord" else K.CANON)
    under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in chs], CHL, DUR + .5, .035)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[: int(T.SR * DUR)]
    return a.write(path, room=(.14, 1.1), under=under)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordbreak_" + MODE + ("_jingle" if JINGLE else ""); os.makedirs(BD, exist_ok=True)
    print("長さ", round(DUR, 2), "着地", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.03, .2, (INTRO + CYC / 2) / DUR, .6, (INTRO + CYC + .2) / DUR))); sys.exit()
    out = f"output/chordbreak_{MODE}{'_jingle' if JINGLE else ''}{'_en' if EN else ''}_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
