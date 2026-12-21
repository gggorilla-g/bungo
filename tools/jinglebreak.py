# jinglebreak.py — ジングルベルの板を玉が割っていく（縦のショート・クリスマス版）
#   持ち主 12/21：板を割る型（chordbreak）は筋がいい。ただ「ジングルベルは特定のリズムあってこそ」「ボールとか一定のリズムのやつがいい」
#     → chordbreak のジングルベル版（玉が自分の周期ではねる）はリズムが崩れて心地よくなかった
#   決まり：
#     ・柱は5本で、ド・レ・ミ・ファ・ソ（C D E F G）に1本ずつ
#     ・玉は、旋律でその音が鳴る瞬間にだけ着地する。着地のたびに板が1枚割れる。柱の板の枚数＝その音が旋律に出る回数（最後の和音のぶんを足す）
#     ・次の着地までが長いほど高くはねる。ただし2拍より長いときは板の上で待ってから2拍ぶんだけはねる
#     ・最後の小節の頭で5つの玉が同時に着地して、全部の柱を割りきる（C の和音）
#   曲：ジングルベル（J. ピアポント、1857年。パブリックドメイン）サビ16小節。120BPM
#   音：自作の合成音（T.Audio）。作曲AIは使っていない
#   python3 tools/jinglebreak.py stills ／ all（EN=1 で英語のあしらい）→ output/jinglebreak1_ja.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
EN = os.environ.get("EN", "1") == "1"
BPM = 120.0; BT = 60 / BPM; INTRO = 1.2; OUTRO = 2.2
MEL = [("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4),
       ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("E", 1), ("D", 1), ("D", 1), ("E", 1), ("D", 2), ("G", 2),
       ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4),
       ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("G", 1), ("G", 1), ("F", 1), ("D", 1), ("C", 4)]
assert abs(sum(d for _, d in MEL) - 64) < 1e-9
PROG = ["C", "C", "C", "C", "F", "C", "D7", "G7", "C", "C", "C", "C", "F", "C", "G7", "C"]
CH = {"C": (48, 52, 55), "F": (41, 45, 48), "G7": (43, 47, 53), "D7": (38, 42, 48)}
PITCH = ["C", "D", "E", "F", "G"]; MIDI = {"C": 72, "D": 74, "E": 76, "F": 77, "G": 79}
FINAL = {"C": 72, "D": 67, "E": 76, "F": 84, "G": 79}                  # 最後の小節：5つ同時に着地して C の和音（C G E C G）
NB = 5
ON = []; _b = 0.0
for n, d in MEL: ON.append((INTRO + _b * BT, n)); _b += d
TFIN = ON[-1][0]                                                        # 最後の C の頭＝全部そろう瞬間
LAND = {p: [t for t, n in ON if n == p and t < TFIN - 1e-6] + [TFIN] for p in PITCH}
NL = [len(LAND[p]) for p in PITCH]
DUR = TFIN + OUTRO; NF = int(DUR * FPS)
DMAX = 2 * BT; HMAX = 440.0; G = 8 * HMAX / DMAX ** 2
XL, XR, PADY = 90, 990, 1360; DX = (XR - XL) / NB; RB = 34; TH = 12
MATS3 = ("hollow", "wood", "bamboo", "wood", "hollow")
def chord_at(t): return PROG[min(15, max(0, int((t - INTRO + 1e-6) // (4 * BT))))]
def col(i):
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
def nbroken(i, t): return int(np.searchsorted(LAND[PITCH[i]], t + 1e-6, "right"))
def last_land(i, t):
    L = LAND[PITCH[i]]; k = int(np.searchsorted(L, t + 1e-6, "right")) - 1; return (L[k] if k >= 0 else None), k
def surface(i, t):
    """柱のいちばん上（割れていない板）の高さ。割れた直後は 0.08 秒で1枚ぶん下りる"""
    nb = nbroken(i, t); s = (NL[i] - nb) * TH; tl, _ = last_land(i, t)
    if tl is not None and t - tl < .08: s += TH * (1 - (t - tl) / .08)
    return s
def ypos(i, t):
    """板の上面からの玉の高さ。次の着地までの間 Δ（2拍まで）で放物線。長い休みは板の上で待つ"""
    L = LAND[PITCH[i]]; k = int(np.searchsorted(L, t + 1e-6, "right"))
    if k >= len(L): return 0.0                                          # 最後の着地のあとは底で止まる
    tn = L[k]; tp = L[k - 1] if k > 0 else -9.0; d = min(DMAX, tn - tp); t0 = tn - d
    if t < t0: return 0.0
    u = t - t0; return .5 * G * u * (d - u)
EV = sorted([(t, i) for i in range(NB) for t in LAND[PITCH[i]]]); TE = np.array([e[0] for e in EV])

# ---------- 絵（chordbreak と同じ木の壁・板） ----------
DARK = (np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32))
def make_bg():
    b = np.zeros((H, W, 3), np.float32)
    panel = T.wood_stack(W, 160, 12, seed=77, gap=3, tones=DARK)
    b[:panel.shape[0]] = panel[..., :3] * panel[..., 3:4]; b[panel.shape[0]:] = panel[-1:, :, :3] * .6
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b *= (1 - .55 * np.clip(np.hypot((xx - W / 2) / W, (yy - 1000) / H) * 1.6 - .2, 0, 1) ** 1.5)[..., None]
    b *= .62; b += (np.exp(-((yy - 900) / 700) ** 2) * .05)[..., None] * np.array([1, .8, .6], np.float32)
    return np.clip(b, 0, 1).astype(np.float32)
BG = make_bg()
PAD = [T.wood_stack(int(DX) - 30, 34, 1, seed=60 + i, gap=0) for i in range(NB)]
STACK = [T.wood_stack(int(DX) - 44, TH, NL[i], seed=200 + i, gap=2) for i in range(NB)]
SPR = [T.sprite(col(i), RB) for i in range(NB)]; GL = T.glow(60); GLS = T.glow(28)
f_note = T.fnt(48); LCOL = np.array([1.0, .93, .80], np.float32)
def squash(sp, k):
    h, w = sp.shape[:2]; nh, nw = max(2, int(round(h * k))), max(2, int(round(w / math.sqrt(k))))
    return cv2.resize(sp, (nw, nh), interpolation=cv2.INTER_LINEAR)

FENB = lambda s_: __import__("PIL.ImageFont", fromlist=["x"]).truetype("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", s_)
EF1, EF2, EF3 = FENB(24), FENB(34), FENB(24); NTOT = sum(NL)
def _trk(d, y, s_, f, cols, track, amps=None):
    w = sum(d.textlength(c, font=f) for c in s_) + track * (len(s_) - 1); x = W / 2 - w / 2
    for j, (c, cl) in enumerate(zip(s_, cols)):
        cw = d.textlength(c, font=f); dy = amps[j] if amps else 0.0
        d.text((x, y + dy), c, font=f, fill=cl, anchor="lm"); x += cw + track
def _mix(a, b, u): return tuple(int(a[j] + (b[j] - a[j]) * u) for j in range(3)) + (255,)
BTALL = sorted(t for t, _ in EV)
def en_accent(d, t):
    """英語のあしらい（chordbreak と同じ決まり：和音が変わると上が少し明るく／割れた板の割合で中が左から明るく、明るくなりはじめた文字が少し沈む／下は残りの板の数）"""
    DIM, BR, GOLD = (150, 136, 116), (240, 230, 212), (255, 214, 128)
    tz = [z for z in (TFIN,) if z <= t]; el = (t - tz[-1]) if tz else 9.0
    jt = lambda a: a * math.exp(-el / .07) * math.sin(math.pi * min(1, el / .14)) if el < .4 else 0.0
    tc = t - INTRO; ec = math.exp(-((tc % (4 * BT)) if tc >= 0 else 9) / .35) * .45
    s1 = "JINGLE  BELLS  IN  C"; _trk(d, 96, s1, EF1, [_mix(DIM, BR, ec)] * len(s1), 7, [jt(2)] * len(s1))
    nb = sum(nbroken(k, t) for k in range(NB)); pr = nb / NTOT; s2 = "WILL THEY ALL HIT THE BOTTOM TOGETHER?"; n2 = len(s2)
    us = [float(np.clip(pr * (n2 + 3) - j, 0, 1)) for j in range(n2)]; cols = [_mix(DIM, GOLD if pr >= 1 else BR, u) for u in us]
    def jc(j):
        need = int(j * NTOT / (n2 + 3)) + 1; e_ = t - BTALL[min(need, NTOT) - 1]
        return 4 * math.exp(-e_ / .07) * math.sin(math.pi * min(1, e_ / .14)) if 0 <= e_ < .4 else 0.0
    _trk(d, 440, s2, EF2, cols, 3, [jt(3.5) + jc(j) for j in range(n2)])
    past = TE[TE <= t]; pk = min(1.0, float(np.exp(-(t - past[-1]) / .18)) * .6) if len(past) else 0.0
    s3 = f"5 BALLS  /  LAYERS LEFT  {NTOT - nb:2d}  /  {BPM:g} BPM"; _trk(d, 1730, s3, EF3, [_mix(DIM, BR, pk)] * len(s3), 6, [jt(2.5)] * len(s3))

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); ST = []
    for i in range(NB):
        tl, k = last_land(i, t); e_ = t - tl if tl is not None else 9.0
        dip = 6 * math.exp(-e_ / .07) * math.sin(math.pi * min(1, e_ / .14)) if e_ < .4 else 0.0
        ST.append((e_, dip, ypos(i, t) + surface(i, t)))
    y0 = int(PADY - HMAX - max(NL) * TH - 100); lm = np.zeros((PADY + 30 - y0, W), np.uint8)
    pts = np.array([[(XL + (i + .5) * DX) * 16, (PADY + ST[i][1] - ST[i][2] - RB - y0) * 16] for i in range(NB)], np.float64).round().astype(np.int32)
    cv2.polylines(lm, [pts], False, 255, 3, cv2.LINE_AA, 4); lf = lm.astype(np.float32) / 255; lg = cv2.GaussianBlur(lf, (0, 0), 7)
    reg = buf[y0:PADY + 30]; reg[:] = 1 - (1 - reg) * (1 - (lg * .34)[..., None] * LCOL); reg[:] = reg * (1 - (lf * .82)[..., None]) + LCOL * (lf * .82)[..., None]
    for i in range(NB):
        x = XL + (i + .5) * DX; e_, dip, y = ST[i]; nb = nbroken(i, t); rem = NL[i] - nb; st = STACK[i]
        if e_ < .6: T.add_glow(buf, GL, x, PADY - rem * TH + 6 + dip, col(i), .55 * math.exp(-e_ / .16))
        T.paste(buf, PAD[i], int(x - PAD[i].shape[1] / 2), int(PADY + dip))
        if rem > 0: T.paste(buf, st[nb * TH:], int(x - st.shape[1] / 2), int(PADY - rem * TH + dip))
        if nb > 0 and e_ < .9:                                          # 割れた板：左右に分かれて落ちる（着地はどれも板を割る）
            piece = st[(nb - 1) * TH:nb * TH]; hw = piece.shape[1] // 2; fy = PADY - (rem + 1) * TH + 700 * e_ * e_; al = max(0.0, 1 - e_ / .9)
            for sgn, part in ((-1, piece[:, :hw]), (1, piece[:, hw:])):
                M = cv2.getRotationMatrix2D((part.shape[1] / 2, part.shape[0] / 2), -sgn * 40 * e_, 1.0)
                pr = cv2.warpAffine(part, M, (part.shape[1], part.shape[0] + 20), borderValue=(0, 0, 0, 0))
                T.paste(buf, pr, int(x + (sgn * hw / 2) - hw / 2 + sgn * 110 * e_), int(fy), al)
        k = 1 - .16 * math.exp(-e_ / .045) if e_ < .25 else 1.0
        sp = SPR[i] if k > .995 else squash(SPR[i], k); yc = PADY + dip - y - sp.shape[0] / 2 + 4
        T.add_glow(buf, GLS, x, PADY + dip - y - RB, col(i), .10); T.blit(buf, sp, x, yc)
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), "ジングルベルの板を玉が割っていく", 66, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), "全部同時に底に着く？", 66, 980, INK)
        d.text((W / 2, 344), f"割れた板 {sum(nbroken(k, t) for k in range(NB))}", font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        for i in range(NB):
            x = XL + (i + .5) * DX; d.text((x, PADY + 84), ["ド", "レ", "ミ", "ファ", "ソ"][i], font=f_note, fill=(236, 226, 210, 255), anchor="mm")
            d.text((x, PADY + 140), f"{NL[i]}枚", font=T.fnt(32, False), fill=(190, 178, 160, 255), anchor="mm")
        if t >= TFIN - .05:
            a = int(255 * min(1, (t - TFIN + .05) / .25)); T.fit_text(d, (W / 2, 1640), "最後の和音で全部そろって底に着いた", 54, 980, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1800), "どの玉も自分の音が鳴るときだけ着地する", 32, 980, (190, 178, 160, 255), bold=False)
        if EN: en_accent(d, t)
    return T.to_frame(buf, draw, grain=fi)

def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    for (t, i) in EV:
        p = PITCH[i]; m = FINAL[p] if abs(t - TFIN) < 1e-6 else MIDI[p]
        a.note(t, m, vel=.95 if abs(t - TFIN) < 1e-6 else .85, pan=.2 + .6 * i / (NB - 1), mat=MATS3[i])
    for b in range(16):                                                 # 小節の頭に低い和音の根音（リズムの土台）
        r = CH[PROG[b]][0]; a.note(INTRO + b * 4 * BT, r - 12 if r >= 48 else r, vel=.45, pan=.5, mat="hollow")
    under = K.pad([(c[0], c[0] + 12, c[2] + 12) for c in (CH[p] for p in PROG)], 4 * BT, DUR + .5, .03)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[: int(T.SR * DUR)]
    return a.write(path, room=(.14, 1.1), under=under)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_jinglebreak"; os.makedirs(BD, exist_ok=True)
    print("長さ", round(DUR, 2), "板", NL, "合計", NTOT)
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.02, .15, .45, .8, (TFIN + .3) / DUR))); sys.exit()
    out = "output/jinglebreak1_ja.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
