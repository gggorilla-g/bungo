# chordwood.py — カノン進行を、落ちるボールで鳴らすと？ 18秒後に、全部がまた同時に着地する（縦のショート 1080×1920・60コマ）
#   持ち主 11/28：妄想 chord1（いちばん切ない和音を、落ちるボールで鳴らすと？）の画面を見せて「これの234verカノン。木っぽいテクスチャで質感は少し柔らかいエフェクトで」
#   決まりは chord1 と同じ：10個のボールが、それぞれの板の上ではね続ける。18秒の間に、左から 12, 13, …, 21 回はねる（周期 18/12 … 18/21 秒）。
#     はねる高さは周期の2乗に比例（同じ重力で落ちるから）。だから少しずつずれて波になり、9秒で1つおきにそろい、18秒で全部そろう
#   変えたところ：
#     ・音の高さ：カノン進行（D A Bm F#m G D G A）。和音は 18/8 秒ごとに1つ進み、板の音は「今の和音の音」を低い方から順に。18秒で1周して、最初の D にもどる所で全部そろう
#     ・音色：2・3・4（木・竹・空洞のある木）を、板ごとに順に（左から 木・竹・空洞・木…）。当たった瞬間に1打だけ
#     ・ボールどうしを、細い線でつなぐ（元の chord1 と同じ。波の形が見え、そろうと1本のまっすぐな線になる）
#     ・絵：木の板と、木目の柱（うしろの柱＝はねる高さ）。暗い木の背景。ボールはやわらかい色。着地でボールが少しつぶれ、板が少ししずみ、板にやわらかい光が広がる
#   python3 tools/chordwood.py stills ／ all（LANG_OUT=en で英語）→ output/chordwood1_<ja|en>.mp4
# ---- chordwood_q.py：次のヒット用の試作（持ち主 12/6「そろそろ次のヒット作うまないと」→ 案1「カノンの板で予想勝負」）----
#   1番伸びた chordwood1 の絵に、2番手（1.4万再生前後）に共通する「最初に予想できる問い」と「最後にはっきり出る答え」を足す
#   Q=odd ：10個のうち1個だけ 18秒でそろわないボールがいる。どれ？（7番が 18.5回。18秒の瞬間、そのボールだけ空中のてっぺん）
#   Q=many：ボールを40個にしたら、全部そろうのは何秒後？（答え：同じ18秒。左から12回…51回）
#   Q=hundred：12/10 40個の版が初日2.8万回 →「100個にしたら？」（答え：また18秒。左から12回…111回）。持ち主「なんでもいい」
#   Q=oudou：40個のまま、和音だけ王道進行（G A F#m Bm）。答えは同じ18秒
#   Q=oudou2：コメントでもらった進行（IV V iii vi IV V I I7）
#   Q=glass：12/12 持ち主「ガラス板作らないとカノン板の」「15個ショート」→ 15個、板と柱をガラスに、音はグラス（P.Mix の glass）
#   Q=odd|many|hundred|oudou|oudou2 python3 tools/chordwood_q.py stills ／ all → output/chordwood_q_<odd|many>_ja.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
Q = os.environ.get("Q", "odd"); ODD = 6
NB, CYC, INTRO, OUTRO = (10 if Q == "glass" else 100 if Q == "hundred" else 40 if Q in ("many", "oudou", "oudou2") else 10), 18.0, .9, 3.4
DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
CNT = [12 + i + (.5 if (Q == "odd" and i == ODD) else 0) for i in range(NB)]
PER = [CYC / c for c in CNT]; HMAX = 760.0; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
XL, XR, PADY = 72, 1008, 1330; DX = (XR - XL) / NB; RB = 25 if NB <= 10 else 18 if NB <= 15 else (10 if NB <= 40 else 4); MATS3 = ("wood", "bamboo", "hollow")
CHL = CYC / 8                                                          # 和音1つの長さ（18秒で8つ＝1周）
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
if Q == "oudou":                                                       # 12/10「たたみかけよう」：同じ40個の板で、和音だけ王道進行（IV V iii vi、ニ長調で G A F#m Bm）に
    K.CANON = [(43, 47, 50), (45, 49, 52), (42, 45, 49), (47, 50, 54)] * 2
if Q == "oudou2":                                                      # 12/11 コメント「4→5→3→6→4→5→1→1₇みたいに繋げたらもっと綺麗」→ G A F#m Bm G A D D7（D7 から次の G へ戻る）
    K.CANON = [(43, 47, 50), (45, 49, 52), (42, 45, 49), (47, 50, 54), (43, 47, 50), (45, 49, 52), (50, 54, 57), (50, 54, 57, 60)]
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO - 1e-6 else 0
def tones(ci): tt = K.canon_tones(ci, 52, 110); return [tt[i * len(tt[:10]) // NB] if NB > 10 else tt[i] for i in range(NB)] if NB > 10 else tt[:NB]          # 低い方から10音（およそ E3〜F#6）
def col(i):                                                            # やわらかい色：桃 → 橙 → 黄
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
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
PILLAR = [board(max(4, int(DX) - (30 if NB <= 10 else 6)), int(HT[i]), 40 + i, (np.array([.80, .62, .42], np.float32), np.array([.64, .45, .28], np.float32)), vertical=True) for i in range(NB)]
PAD = [board(max(6, int(DX) - (14 if NB <= 10 else 3)), 34 if NB <= 10 else 18, 60 + i) for i in range(NB)]
def glass(w, h, a=.30, edge=.85):
    """ガラスの板（RGBA）：うすい青みの透明な面＋上のふちの光る線、下のふちは少し暗く"""
    g = np.zeros((h, w, 4), np.float32); g[..., :3] = (.72, .86, .90); g[..., 3] = a
    yy = np.linspace(0, 1, h)[:, None]; g[..., 3] *= (.75 + .5 * np.exp(-((yy - .15) / .2) ** 2)) if h < 60 else 1           # 上のほうが少し明るい（反射）
    et = 3 if h < 60 else 2; eb = 2                                       # ふちは数pxの細い線（柱は高いので、割合で決めると太い帯になる）
    g[:et, :, :3] = (.96, .99, 1.0); g[:et, :, 3] = edge                                                     # 上のふち
    g[-eb:, :, :3] = (.40, .55, .60); g[-eb:, :, 3] = .6                                                      # 下のふち
    g[:, :2, 3] = np.maximum(g[:, :2, 3], .55); g[:, -2:, 3] = np.maximum(g[:, -2:, 3], .45); g[:, :2, :3] = .9; g[:, -2:, :3] = .8   # 左右のふち
    return g
if Q == "glass":
    PILLAR = [glass(max(4, int(DX) - 18), int(HT[i]), .07, .35) for i in range(NB)]
    PAD = [glass(max(6, int(DX) - 8), 26, .34, .95) for i in range(NB)]
def marble(col, r, ss=4):
    """ガラス玉（RGBA、tools/suribachi.py と同じ描き方）：ふちほど濃い、中は透けて光の反対側の内側が明るい、左上に鋭い映りこみ"""
    R = r * ss; s_ = int(2 * R + 6 * ss); yy, xx = np.mgrid[0:s_, 0:s_].astype(np.float32); c0 = (s_ - 1) / 2
    X = (xx - c0) / R; Y = (yy - c0) / R; d2 = X * X + Y * Y; d = np.sqrt(d2); nz = np.sqrt(np.clip(1 - d2, 0, 1)); edge = np.clip((1 - d) * R + .5, 0, 1)
    c = np.asarray(col, np.float32) / 255; fres = (1 - nz) ** 2.2; inner = np.exp(-(((X - .30) ** 2) + ((Y - .38) ** 2)) / .16)
    rgb = c[None, None, :] * (.50 + .55 * inner[..., None]) + (.45 * fres)[..., None] * np.array([.80, .86, .92], np.float32)
    spot = np.exp(-(((X + .36) ** 2) + ((Y + .40) ** 2)) / .0035); win = ((np.abs(X + .22) < .16) & (np.abs(Y + .46) < .07)).astype(np.float32) * np.clip(nz * 2, 0, 1) * .35
    rgb = rgb + (spot * 1.1 + win)[..., None]; a = np.clip(.62 + .38 * fres + .25 * inner + spot, 0, 1) * edge
    return cv2.resize(np.dstack([np.clip(rgb, 0, 1), a]).astype(np.float32), (s_ // ss, s_ // ss), interpolation=cv2.INTER_AREA)
def pale(c): return tuple(int(v * .45 + w * .55) for v, w in zip(c, (214, 232, 240)))             # ガラス玉の色：もとの色を、うすい水色に寄せる
SPR = [marble(pale(col(i)), RB) for i in range(NB)] if Q == "glass" else [T.sprite(col(i), RB) for i in range(NB)]; GL = T.glow(46 if NB <= 10 else 18 if NB <= 40 else 9); GLS = T.glow(22 if NB <= 10 else 10 if NB <= 40 else 6)
f_note = T.fnt(40); f_cnt = T.fnt(64); LCOL = np.array([1.0, .93, .80], np.float32)          # 線の色（生成りの糸）
def squash(sp, k):
    """ボールを縦に k 倍（面積はそのまま）。下はしをそろえる"""
    h, w = sp.shape[:2]; nh, nw = max(2, int(round(h * k))), max(2, int(round(w / math.sqrt(k))))
    return cv2.resize(sp, (nw, nh), interpolation=cv2.INTER_LINEAR)

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); ci = chord_at(t); tn = tones(ci)
    for i in range(NB):                                                # 柱（はねる高さ）
        x = XL + (i + .5) * DX; pl = PILLAR[i]; T.paste(buf, pl, int(x - pl.shape[1] / 2), int(PADY - pl.shape[0]), (1.0 if Q == "glass" else .26))
    nland = int(np.searchsorted(TE, t, "right")); ST = []
    for i in range(NB):                                                # 先に、ボールの位置を全部出す（線を引くため）
        ks = [e[0] for e in EV if e[1] == i and e[0] <= t]; e_ = t - ks[-1] if ks else 9.0
        ST.append((e_, 6 * math.exp(-e_ / .07) * math.sin(math.pi * min(1, e_ / .14)) if e_ < .4 else 0.0, ypos(i, t)))
    # ボールどうしをつなぐ線（持ち主 11/28「球同士を繋ぐ線はあったほうがいい」。元の chord1 と同じく、となりのボールの中心を順につなぐ。そろうと1本のまっすぐな線になる）
    y0 = int(PADY - HMAX - 90); lm = np.zeros((PADY + 30 - y0, W), np.uint8)
    pts = np.array([[(XL + (i + .5) * DX) * 16, (PADY + ST[i][1] - ST[i][2] - RB - y0) * 16] for i in range(NB)], np.float64).round().astype(np.int32)
    cv2.polylines(lm, [pts], False, 255, 3, cv2.LINE_AA, 4); lf = lm.astype(np.float32) / 255; lg = cv2.GaussianBlur(lf, (0, 0), 7)
    reg = buf[y0:PADY + 30]; reg[:] = 1 - (1 - reg) * (1 - (lg * .34)[..., None] * LCOL); reg[:] = reg * (1 - (lf * .82)[..., None]) + LCOL * (lf * .82)[..., None]
    for i in range(NB):
        x = XL + (i + .5) * DX; e_, dip, y = ST[i]
        if e_ < .6: T.add_glow(buf, GL, x, PADY + 6 + dip, col(i), .55 * math.exp(-e_ / .16))      # 板にやわらかい光
        T.paste(buf, PAD[i], int(x - PAD[i].shape[1] / 2), int(PADY + dip))
        k = 1 - .16 * math.exp(-e_ / .045) if e_ < .25 else 1.0                                       # 着地で少しつぶれる
        sp = SPR[i] if k > .995 else squash(SPR[i], k); yc = PADY + dip - y - sp.shape[0] / 2 + 4
        T.add_glow(buf, GLS, x, PADY + dip - y - RB, col(i), .10)
        if Q == "odd" and i == ODD and t - INTRO >= CYC - .15: T.add_glow(buf, GL, x, PADY + dip - y - RB, (255, 236, 170), .9 * min(1, (t - INTRO - CYC + .15) / .3))
        T.blit(buf, sp, x, yc)
    def draw(d):
        INK = (246, 238, 226, 255); tc = t - INTRO; AC = (255, 214, 128, 255)
        if Q == "odd":
            T.fit_text(d, (W / 2, 168), "1個だけ、18秒でそろわない", 66, 980, AC)
            T.fit_text(d, (W / 2, 252), "ボールがいる。どれ？", 66, 980, INK)
        else:
            T.fit_text(d, (W / 2, 168), ("ガラスの板で、ボール10個" if Q == "glass" else "王道進行を、1に帰したら" if Q == "oudou2" else "王道進行で鳴らしたら" if Q == "oudou" else f"ボールを{NB}個にしたら"), 66, 980, AC)
            T.fit_text(d, (W / 2, 252), "全部そろうのは何秒後？", 66, 980, INK)
        if Q == "oudou2":                                              # 12/11 持ち主「コメントも出したら」：もらったコメントを、名前なしでそのまま出す
            d.rounded_rectangle((110, 392, 970, 604), 22, fill=(248, 242, 230, 236), outline=(200, 170, 120, 255), width=3)
            d.text((140, 404), "視聴者のコメント", font=T.fnt(26, False), fill=(140, 110, 70, 255))
            fc = T.fnt(36); ink = (50, 40, 32, 255)
            d.text((140, 440), "4536繰り返すのもいいけど", font=fc, fill=ink)
            l2 = "4→5→3→6→4→5→1→1"; d.text((140, 490), l2, font=fc, fill=ink)
            d.text((140 + d.textlength(l2, font=fc) + 2, 508), "7", font=T.fnt(24), fill=ink)       # 「1₇」の小さい7（下付きの字がフォントに無いので、小さく下げて書く）
            d.text((140, 540), "みたいに繋げたらもっと綺麗だと思う", font=fc, fill=ink)
        d.text((W / 2, 344), f"{max(0.0, min(tc, CYC)):4.1f} 秒", font=T.fnt(48), fill=(232, 224, 210, 255), anchor="mm")
        if NB <= 10:
            for i in range(NB):
                x = XL + (i + .5) * DX; hit = Q == "odd" and i == ODD and tc >= CYC - .15
                d.text((x, PADY + 80), str(i + 1), font=f_note, fill=((255, 226, 150, 255) if hit else (236, 226, 210, 255)), anchor="mm")
        names = ["G", "A", "F#m", "Bm", "G", "A", "D", "D7"] if Q == "oudou2" else ["G", "A", "F#m", "Bm"] * 2 if Q == "oudou" else ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
        if t >= INTRO: d.text((W / 2, PADY + 156), f"いまの和音  {names[ci]}", font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        cap = None; a0 = 0
        if Q == "odd":
            if tc < CYC - .15: cap, sub = "番号をコメントで", None; a0 = INTRO + 1.0
            else: cap, sub = "答え：7番。18秒で18.5回はねる", "ほかは整数回なので、そろう"; a0 = INTRO + CYC - .15
        else:
            if 8.7 <= tc < 10.4: cap, sub, a0 = "9秒で、1つおきにそろう", None, INTRO + 8.7
            elif tc >= CYC - .15: cap, sub, a0 = "答え：同じ18秒", ("和音を変えても、はねる回数は同じ" if Q in ("oudou", "oudou2") else f"左から12回…{11 + NB}回。どれも18秒でちょうど整数回"), INTRO + CYC - .15
            else: sub = None
        if cap:
            a = int(255 * min(1, max(0, (t - a0) / .25))); T.fit_text(d, (W / 2, 1640), cap, 54, 980, (255, 226, 150, a))
            if sub: T.fit_text(d, (W / 2, 1720), sub, 36, 980, (220, 208, 190, a), bold=False)
        T.fit_text(d, (W / 2, 1800), ("木の板の10個は 18秒でそろった" if Q == "glass" else "左から 12回、13回 … 21回 はねる…はず" if Q == "odd" else "コメントでもらった進行  IV V iii vi IV V I I7" if Q == "oudou2" else "カノン進行の40個は 18秒でそろった" if Q == "oudou" else "40個のときも 12回…51回で 18秒" if Q == "hundred" else "10個のときは 12回…21回で 18秒"), 32, 980, (190, 178, 160, 255), bold=False)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    if Q == "glass":                                                   # 12/12 聞き比べ「2.4がいいかもガラス的なやつは」→ 録音の音のマリンバ（marimba_s）かカリンバ（kalimba_s）。SND で選ぶ。響きなし
        # 12/12「やかましい」：1秒に約9回鳴るのに、1音が1秒以上のびて重なり、高い音（F#6 まで）も強かった →
        #   鍵を押す時間を短く（0.08秒）して 0.25秒でしぼむように、A5 より上は1オクターブ下げ、全体も -17 LUFS に下げる
        import pleasant as P
        inst = os.environ.get("SND", "marimba_s"); st = np.zeros((int(P.SR * (DUR + 2)), 2))
        for (t, i) in EV:
            m = tones(chord_at(t))[i]
            while m > 81: m -= 12
            same = int(np.sum(np.abs(TE - t) < .03))                  # そろう瞬間は、重なる数で割って大きくなりすぎないように
            y = P.sampled(m, inst, .5 + .15 * (1 - i / NB), hold=.08) / math.sqrt(same); tt = np.arange(len(y)) / P.SR; y = y * np.exp(-np.maximum(0, tt - .03) / .25); y = y[:int(P.SR * 1.0)]
            y = y * (.5 - .5 * np.cos(np.pi * np.minimum(1, tt[:len(y)] / .009)))   # 12/12「もうちょいアタック感減らして、角を取れば」：立ち上がりを 9ms でやわらかく
            pan = .15 + .7 * i / (NB - 1); j = int(t * P.SR); k = min(len(st), j + len(y))
            st[j:k, 0] += y[:k - j] * math.sqrt(1 - pan); st[j:k, 1] += y[:k - j] * math.sqrt(pan)
        from scipy.signal import butter, lfilter
        bl, al = butter(2, 3800 / (P.SR / 2)); st = lfilter(bl, al, st, axis=0)   # 角を取る：3.8kHz から上をなだらかに落とす
        st = P.loud(st[:int(P.SR * DUR)], -17.0)
        import wave
        with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(P.SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
        return path
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    for (t, i) in EV:
        m = tones(chord_at(t))[i]; a.note(t, m, vel=(.62 + .25 * (1 - i / NB)) * (1 if NB <= 10 else .38 * math.sqrt(40 / NB)), pan=.15 + .7 * i / (NB - 1), mat=MATS3[i % 3])
    under = K.pad([(c[0], c[0] + 12, c[2] + 12) for c in K.CANON], CHL, DUR + .5, .035)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[: int(T.SR * DUR)]
    return a.write(path, room=(.14, 1.1), under=under)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_chordwood_q", exist_ok=True)
    print("長さ", round(DUR, 2), "着地", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, f"build_chordwood_q/{Q}", at=(.03, .2, (INTRO + 9.0) / DUR, .6, (INTRO + CYC + .2) / DUR))); sys.exit()
    out = f"output/chordwood_q_{Q}" + ("_" + os.environ.get("SND", "marimba_s").replace("_s", "") if Q == "glass" else "") + f"_{T.LANG}.mp4"; audio(f"build_chordwood_q/{Q}.wav"); T.encode(NF, make_frame, f"build_chordwood_q/{Q}.wav", out); print(out)
