# jinglewood.py — ジングルベルを、落ちるボールで鳴らすと？ 29秒後に、全部がまた同時に着地する（縦のショート・クリスマス版）
#   持ち主 11/29：「カノンで板叩いてかつ、ウェーブするボールとかをジングルベル仕様でやりましょうか。今の視聴者に人気のあるやつをもう少し厚みを増した方がいい」
#   土台は chordwood（カノン進行を、落ちるボールで鳴らすと？ 登録率がいちばん高い型）。決まりは同じ：10個のボールがそれぞれの板ではね、
#     29秒の間に左から 20, 21, …, 29 回はねる → 少しずつずれて波になり、半分で1つおきにそろい、最後に全部そろう
#   厚みを足したところ：
#     ・和音：ジングルベル（サビ16小節）の和音。1小節ごとに進む。板の音は「今の和音の音」を低い方から順に
#     ・旋律：上の金の玉が、5つの鐘（ド レ ミ ファ ソ）の上を、ジングルベルの旋律どおりにとびうつる。1音の長さ＝1回のとび。
#       同じ重力なので、長い音ほど高くとぶ（高さは長さの2乗に比例）。鐘に着いた瞬間に鐘の音
#     ・絵：雪、赤・緑・金のボール
#   曲：ジングルベル（J. ピアポント、1857年。パブリックドメイン）
#   python3 tools/jinglewood.py stills ／ all（LANG_OUT=en で英語）→ output/jinglewood1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
BPM = 132.0; BT = 60 / BPM; NB, INTRO, OUTRO = 10, .9, 3.0; CYC = 64 * BT          # サビ16小節＝64拍
DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
PER = [CYC / (20 + i) for i in range(NB)]; HMAX = 640.0; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
XL, XR, PADY = 110, 970, 1330; DX = (XR - XL) / NB; RB = 25; MATS3 = ("wood", "bamboo", "hollow")
CHL = 4 * BT                                                           # 和音1つの長さ＝1小節
#   ハ長調。和音（MIDI）：C F G7 D7
CH = {"C": (48, 52, 55), "F": (41, 45, 48, 53), "G7": (43, 47, 50, 53), "D7": (38, 42, 45, 48)}
PROG = ["C", "C", "C", "C", "F", "C", "D7", "G7", "C", "C", "C", "C", "F", "C", "G7", "C"]
#   旋律（拍の長さ）：ジングルベル　ジングルベル　鈴が鳴る……
MEL = [("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4),
       ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("E", 1), ("D", 1), ("D", 1), ("E", 1), ("D", 2), ("G", 2),
       ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4),
       ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("G", 1), ("G", 1), ("F", 1), ("D", 1), ("C", 4)]
assert abs(sum(d for _, d in MEL) - 64) < 1e-9
BELLS = ["C", "D", "E", "F", "G"]; BMIDI = {"C": 72, "D": 74, "E": 76, "F": 77, "G": 79}
BX = {n: 200 + k * 170 for k, n in enumerate(BELLS)}; BY = 560; MHMAX = 170.0; MG = 8 * MHMAX / (4 * BT) ** 2   # 全音符のとびが 170px
MT = []; _a = 0.0
for n, dbeat in MEL: MT.append((INTRO + _a * BT, n, dbeat * BT)); _a += dbeat
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
def chord_at(t): return min(15, int(math.floor((t - INTRO + 1e-6) / CHL))) if t >= INTRO - 1e-6 else 0
def tones(ci):
    pcs = {m % 12 for m in CH[PROG[ci]]}; return [m for m in range(48, 110) if m % 12 in pcs][:NB]   # 低い方から10音
def col(i): return [(226, 72, 72), (70, 170, 96), (238, 196, 90)][i % 3]   # 赤・緑・金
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
BG = make_bg(); _r = np.random.default_rng(5); SNOW = np.stack([_r.uniform(0, W, 140), _r.uniform(0, H, 140), _r.uniform(0, 6.3, 140), _r.uniform(30, 90, 140), _r.choice([1, 2, 2, 3], 140)], 1)
PILLAR = [board(int(DX) - 30, int(HT[i]), 40 + i, (np.array([.80, .62, .42], np.float32), np.array([.64, .45, .28], np.float32)), vertical=True) for i in range(NB)]
PAD = [board(int(DX) - 14, 34, 60 + i) for i in range(NB)]
SPR = [T.sprite(col(i), RB) for i in range(NB)]; GL = T.glow(46); GLS = T.glow(22)
f_note = T.fnt(40); f_cnt = T.fnt(64); LCOL = np.array([1.0, .93, .80], np.float32)          # 線の色（生成りの糸）
def squash(sp, k):
    """ボールを縦に k 倍（面積はそのまま）。下はしをそろえる"""
    h, w = sp.shape[:2]; nh, nw = max(2, int(round(h * k))), max(2, int(round(w / math.sqrt(k))))
    return cv2.resize(sp, (nw, nh), interpolation=cv2.INTER_LINEAR)

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); ci = chord_at(t); tn = tones(ci)
    for i in range(NB):                                                # 柱（はねる高さ）
        x = XL + (i + .5) * DX; pl = PILLAR[i]; T.paste(buf, pl, int(x - pl.shape[1] / 2), int(PADY - pl.shape[0]), .26)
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
        T.blit(buf, sp, x, yc)
    for n in BELLS:                                                    # 鐘（金）。鳴ったばかりの鐘は光ってゆれる
        lt = max([tm for tm, nn, du in MT if nn == n and tm <= t] + [-9]); e_ = t - lt; sw = 5 * math.exp(-e_ / .35) * math.sin(e_ * 18) if e_ < 1.5 else 0
        T.add_glow(buf, GL, BX[n], BY, (255, 210, 120), .5 * math.exp(-e_ / .3) if e_ < 1.5 else 0)
        bx = BX[n] + sw; cv2.ellipse(buf, (int(bx), BY - 6), (34, 30), 0, 180, 360, (.86, .68, .26), -1, cv2.LINE_AA)
        pts_ = np.array([[bx - 34, BY - 6], [bx - 44, BY + 26], [bx + 44, BY + 26], [bx + 34, BY - 6]], np.int32); cv2.fillPoly(buf, [pts_], (.86, .68, .26), cv2.LINE_AA)
        cv2.circle(buf, (int(bx), BY + 30), 9, (.62, .45, .16), -1, cv2.LINE_AA); cv2.ellipse(buf, (int(bx - 12), BY - 12), (8, 16), 20, 0, 360, (1, .9, .6), -1, cv2.LINE_AA)
    k_ = max(0, int(np.searchsorted([m[0] for m in MT], t, "right")) - 1)   # 旋律の玉：いまの音の鐘から、次の音の鐘へとぶ
    if t < INTRO: mx, my = BX["E"], BY - 52 - MHMAX * (1 - t / INTRO)
    else:
        t0, n0, du = MT[k_]; n1 = MT[k_ + 1][1] if k_ + 1 < len(MT) else n0; u = min(1.0, (t - t0) / du)
        mx = BX[n0] + (BX[n1] - BX[n0]) * u; my = BY - 52 - .5 * MG * (t - t0) * (du - (t - t0)) if t - t0 < du else BY - 52
    T.add_glow(buf, GLS, mx, my, (255, 220, 140), .4); cv2.circle(buf, (int(mx), int(my)), 20, (1.0, .84, .4), -1, cv2.LINE_AA); cv2.circle(buf, (int(mx - 6), int(my - 6)), 6, (1, 1, .9), -1, cv2.LINE_AA)
    sx = (SNOW[:, 0] + 30 * np.sin(t * .6 + SNOW[:, 2])) % W; sy = (SNOW[:, 1] + t * SNOW[:, 3]) % H   # 雪
    for x_, y_, r_ in zip(sx, sy, SNOW[:, 4]): cv2.circle(buf, (int(x_), int(y_)), int(r_), (.92, .94, 1.0), -1, cv2.LINE_AA)
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("ジングルベルを", "Jingle Bells,"), 66, 840, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("落ちるボールで鳴らすと？", "played by falling balls?"), 66, 840, INK)
        
        for i in range(NB):
            x = XL + (i + .5) * DX; d.text((x, PADY + 80), NOTE[tn[i] % 12], font=f_note, fill=(236, 226, 210, 255), anchor="mm")
        if t >= INTRO: d.text((W / 2, PADY + 156), T.tr(f"いまの和音  {PROG[ci]}", f"Now: {PROG[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        for n in BELLS: d.text((BX[n], BY + 66), T.tr({"C": "ド", "D": "レ", "E": "ミ", "F": "ファ", "G": "ソ"}[n], n), font=T.fnt(30), fill=(236, 214, 150, 255), anchor="mm")
        cap = None; tc = t - INTRO
        if CYC / 2 - .3 <= tc < CYC / 2 + 1.4: cap = T.tr("1つおきに、そろった", "Every other ball lines up")
        if tc >= CYC - .15: cap = T.tr(f"{CYC:.0f}秒後、全部そろった", f"{CYC:.0f} seconds later, all together again")
        if cap:
            a0 = (INTRO + CYC / 2 - .3) if tc < CYC * .7 else (INTRO + CYC - .15); a = int(255 * min(1, (t - a0) / .25))
            T.fit_text(d, (W / 2, 1640), cap, 54, 840, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), T.tr(f"左から 20回、21回 … 29回。{CYC:.0f}秒でちょうど整数回はねる", f"From left: 20, 21 … 29 bounces in exactly {CYC:.0f} s"), 32, 840, (190, 178, 160, 255), bold=False)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    for (t, i) in EV:
        m = tones(chord_at(t))[i]; a.note(t, m, vel=.62 + .25 * (1 - i / NB), pan=.15 + .7 * i / (NB - 1), mat=MATS3[i % 3])
    under = K.pad([tuple(m + 12 for m in CH[c][:3]) for c in PROG], CHL, DUR + .5, .030)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[: int(T.SR * DUR)]
    for tm, n, du in MT:                                                # 旋律：鐘の音（玉が鐘に着いた瞬間＝その音の頭）
        x = K.bell(BMIDI[n], .9) * .55; a_ = int(tm * T.SR); k = min(len(x), len(under) - a_); under[a_:a_ + k] += x[:k]
    x = K.bell(BMIDI["C"] - 12, .9) * .5; a_ = int((INTRO + CYC) * T.SR); k = min(len(x), len(under) - a_); under[a_:a_ + k] += x[:k]   # 最後の着地に、低いドの鐘
    return a.write(path, room=(.14, 1.1), under=under)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_jinglewood", exist_ok=True)
    print("長さ", round(DUR, 2), "着地", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_jinglewood/s", at=(.03, .2, (INTRO + CYC / 2) / DUR, .6, (INTRO + CYC + .2) / DUR))); sys.exit()
    out = f"output/jinglewood1_{T.LANG}.mp4"; audio("build_jinglewood/a.wav"); T.encode(NF, make_frame, "build_jinglewood/a.wav", out); print(out)
