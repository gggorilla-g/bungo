# joywood.py — 歓喜の歌を、落ちるボールで鳴らすと？ 最後に全部がまた同時に着地する（縦のショート）。jinglewood の曲と絵を差しかえたもの
#   持ち主 11/30：「視聴者が好きなものをもっとよくして増やしていきましょう」「知名度があるやつでいい」→ 登録率がいちばん高い「落ちるボール×曲」を増やす
#   決まりは chordwood／jinglewood と同じ：10個のボールがそれぞれの板ではね、1周の間に左から 12, 13, …, 21 回はねる（前半8小節版） → 波になり、半分で1つおきに、最後に全部そろう
#   和音：歓喜の歌（16小節）の和音。1小節ごとに進む。板＝左3枚は今の和音の土台、残り7枚は今の旋律の音（オクターブちがい）。旋律の音が変わってから最初の着地だけ強く鳴る
#   絵：暗い木の部屋、雪なし。玉は 木・竹・石 の3つの材質（見た目どおりの音）
#   曲：ベートーヴェン「交響曲第9番」第4楽章より「歓喜の歌」の旋律（1824年。パブリックドメイン）。旋律と和音の音だけを、こちらで合成
#   python3 tools/joywood.py stills ／ all（LANG_OUT=en で英語）→ output/joywood1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
BPM = 107.0; BT = 60 / BPM; NB, INTRO, OUTRO = 10, .9, 3.0; NBAR = 8; CYC = 4 * NBAR * BT   # 前半8小節＝32拍（約18秒）。持ち主 11/30：37秒版はジングルベル（34秒・平均視聴53%）と同じく長すぎ → カノンの板（22秒・113.8%）の長さに
DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
PER = [CYC / (12 + i) for i in range(NB)]; HMAX = 640.0; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
XL, XR, PADY = 110, 970, 1330; DX = (XR - XL) / NB; RB = 25; MATS3 = ("wood", "bamboo", "hollow")
CHL = 4 * BT                                                           # 和音1つの長さ＝1小節
#   ハ長調。和音（MIDI）：C F G7 D7
CH = {"C": (48, 52, 55), "F": (41, 45, 48, 53), "G": (43, 47, 50), "G7": (43, 47, 50, 53), "D7": (38, 42, 45, 48)}
PROG = ["C", "G", "C", "G", "C", "G", "C", "C",  "G", "C", "G", "G",  "C", "G", "C", "C"]   # 小節ごとの和音（ハ長調）
#   旋律（拍の長さ）：A A' B A'（ミミファソ ソファミレ ドドレミ ミーレレー ／ … ／ レレミド レミファミド レミファミレ ドレソー ／ …）。小文字 g は低いソ
MEL = [("E", 1), ("E", 1), ("F", 1), ("G", 1), ("G", 1), ("F", 1), ("E", 1), ("D", 1), ("C", 1), ("C", 1), ("D", 1), ("E", 1), ("E", 1.5), ("D", .5), ("D", 2),
       ("E", 1), ("E", 1), ("F", 1), ("G", 1), ("G", 1), ("F", 1), ("E", 1), ("D", 1), ("C", 1), ("C", 1), ("D", 1), ("E", 1), ("D", 1.5), ("C", .5), ("C", 2),
       ("D", 1), ("D", 1), ("E", 1), ("C", 1), ("D", 1), ("E", .5), ("F", .5), ("E", 1), ("C", 1), ("D", 1), ("E", .5), ("F", .5), ("E", 1), ("D", 1), ("C", 1), ("D", 1), ("g", 2),
       ("E", 1), ("E", 1), ("F", 1), ("G", 1), ("G", 1), ("F", 1), ("E", 1), ("D", 1), ("C", 1), ("C", 1), ("D", 1), ("E", 1), ("D", 1.5), ("C", .5), ("C", 2)]
_c = 0; _m = []
for _n, _d in MEL:
    if _c >= 4 * NBAR - 1e-9: break
    _m.append((_n, _d)); _c += _d
MEL = _m; PROG = PROG[:NBAR]   # 前半だけ使う
assert abs(sum(d for _, d in MEL) - 4 * NBAR) < 1e-9
BELLS = ["g", "C", "D", "E", "F", "G"]; BMIDI = {"g": 67, "C": 72, "D": 74, "E": 76, "F": 77, "G": 79}
BX = {n: 160 + k * 152 for k, n in enumerate(BELLS)}; BY = 560; MHMAX = 170.0; MG = 8 * MHMAX / (4 * BT) ** 2   # 全音符のとびが 170px
MT = []; _a = 0.0
for n, dbeat in MEL: MT.append((INTRO + _a * BT, n, dbeat * BT)); _a += dbeat
SOL = ["ド", "ド#", "レ", "レ#", "ミ", "ファ", "ファ#", "ソ", "ソ#", "ラ", "ラ#", "シ"]
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
def chord_at(t): return min(NBAR - 1, int(math.floor((t - INTRO + 1e-6) / CHL))) if t >= INTRO - 1e-6 else 0
def mel_at(t):
    k = max(0, int(np.searchsorted([m[0] for m in MT], t + 1e-6, "right")) - 1); return k, BMIDI[MT[k][1]]
def tones_t(t):
    """板の高さ（持ち主 11/29「板がジングルベル的な音階、ベル音」）：左3枚＝今の和音の土台、残り7枚＝今の旋律の音をオクターブちがいで"""
    ci = chord_at(t); r = CH[PROG[ci]]; k, m = mel_at(max(t, INTRO))
    base = [r[0] - 12 if r[0] >= 48 else r[0], r[2] if len(r) > 2 else r[1], r[0] + 12]
    return base + [m - 24, m - 12, m - 12, m, m, m + 12, m + 12]
def tones(ci): return tones_t(INTRO + ci * CHL)
def col(i):   # 玉の色はカノンの板（chordwood1）と同じ：桃 → 橙 → 黄（持ち主 11/30「球の色とテクスチャは売れてるカノンのやつに戻して」）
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
BG = make_bg(); _r = np.random.default_rng(5); SNOW = np.stack([_r.uniform(0, W, 140), _r.uniform(0, H, 140), _r.uniform(0, 6.3, 140), _r.uniform(30, 90, 140), _r.choice([1, 2, 2, 3], 140)], 1)
PILLAR = [board(int(DX) - 30, int(HT[i]), 40 + i, (np.array([.80, .62, .42], np.float32), np.array([.64, .45, .28], np.float32)), vertical=True) for i in range(NB)]
PAD = [board(int(DX) - 14, 34, 60 + i) for i in range(NB)]
def bell_sprite(c):
    """鈴（ジングルベルの鈴）に見える玉：つやのある玉に、下の切れ目と両はしの丸い穴、上に小さな吊り輪（持ち主 11/29「ボール自体のテクスチャを変えて、なる音質を変える」）"""
    b = T.sprite(c, RB); h0, w0 = b.shape[:2]; P = 10; sp = np.zeros((h0 + P, w0, 4), np.float32); sp[P:] = b; h, w = sp.shape[:2]; cx, cy = w / 2, P + h0 / 2; S = 4
    m = np.zeros((h * S, w * S), np.uint8); y = int((cy + RB * .46) * S)
    cv2.line(m, (int((cx - RB * .56) * S), y), (int((cx + RB * .56) * S), y), 255, int(RB * .13 * S), cv2.LINE_AA)
    for sx in (-1, 1): cv2.circle(m, (int((cx + sx * RB * .58) * S), y), int(RB * .17 * S), 255, -1, cv2.LINE_AA)
    k = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * (sp[..., 3] > .5)
    sp[..., :3] = sp[..., :3] * (1 - .85 * k[..., None])
    r = np.zeros((h * S, w * S), np.uint8); cv2.circle(r, (int(cx * S), int((cy - RB - 4) * S)), int(6 * S), 255, int(2.6 * S), cv2.LINE_AA)   # 吊り輪
    ra = cv2.resize(r, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * (sp[..., 3] < .5)
    sp[..., :3] = sp[..., :3] * (1 - ra[..., None]) + np.array([.78, .66, .38], np.float32) * ra[..., None]; sp[..., 3] = np.maximum(sp[..., 3], ra); return sp
KIND = ["bell", "glass", "wood", "bamboo", "stone"]                    # 玉ごとに材質をかえ、音も材質の音に（持ち主 11/29「球ごとにテクスチャを変える」）
KNAME = {"bell": ("金の鈴", "gold bell"), "glass": ("ガラスの玉", "glass ornament"), "wood": ("木の玉", "wooden bead"), "bamboo": ("竹の玉", "bamboo ball"), "stone": ("石の玉", "stone ball")}
def kind(i): return MATS3[i % 3]   # 音の材質もカノンの板と同じ（木・竹・空洞の木を順に）
def tex_sprite(k):
    S = 4; Rr = RB * S; s_ = int(2 * Rr + 8 * S); yy, xx = np.mgrid[0:s_, 0:s_].astype(np.float32); c0 = (s_ - 1) / 2
    X = (xx - c0) / Rr; Y = (yy - c0) / Rr; d2 = X * X + Y * Y; nz = np.sqrt(np.clip(1 - d2, 0, 1)); a = np.clip((1 - np.sqrt(d2)) * Rr + .5, 0, 1)
    lam = np.clip(-.45 * X - .55 * Y + .70 * nz, 0, 1)                 # 光（左上から）
    if k == "wood":                                                     # 木目：ゆがんだ縞
        u = np.sin((Y * 7 + .8 * np.sin(X * 3.1) + .3 * np.sin(Y * 11)) * 3.2) * .5 + .5; base = np.array([.62, .40, .22]) * (.78 + .22 * u[..., None])
        spec = .25; sh = 18
    elif k == "bamboo":                                                 # 竹：緑に節の線
        base = np.array([.36, .62, .30]) * (.9 + .1 * np.sin(X * 20)[..., None]); node = np.exp(-((Y - .15) / .05) ** 2) + np.exp(-((Y + .55) / .05) ** 2); base = base * (1 - .45 * node[..., None]) + np.array([.80, .84, .55]) * (.25 * node[..., None])
        spec = .45; sh = 40
    elif k == "stone":                                                  # 石：つやのない灰色に、細かいまだら
        rng = np.random.default_rng(4); nzs = cv2.GaussianBlur(rng.normal(0, 1, X.shape).astype(np.float32), (0, 0), 3) * .06; base = np.array([.58, .58, .56]) * (1 + nzs[..., None] * 2)
        spec = .06; sh = 8
    else:
        base = None
    if base is None: return None
    hv = np.array([-.3, -.4, .87]); hv /= np.linalg.norm(hv); nh = np.clip(X * hv[0] + Y * hv[1] + nz * hv[2], 0, 1)
    rgb = base * (.38 + .62 * lam[..., None]) + spec * nh[..., None] ** sh; rgb = np.clip(rgb, 0, 1) * a[..., None]; kk = s_ // S
    rgb = cv2.resize(rgb.astype(np.float32), (kk, kk), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (kk, kk), interpolation=cv2.INTER_AREA)
    sp = np.dstack([rgb / np.maximum(a, 1e-4)[..., None], a]).astype(np.float32)
    P = 10; out = np.zeros((kk + P, kk, 4), np.float32); out[P:] = sp; return out
def ornament_sprite():                                                  # ガラスのオーナメント：赤いつやの玉に、金のふたと吊り輪
    b = T.sprite((214, 46, 58), RB); h0, w0 = b.shape[:2]; P = 10; sp = np.zeros((h0 + P, w0, 4), np.float32); sp[P:] = b; cx = w0 / 2; top = P + (h0 / 2 - RB)
    cv2.rectangle(sp, (int(cx - 6), int(top - 3)), (int(cx + 6), int(top + 4)), (.84, .70, .36, 1.0), -1)
    cv2.circle(sp, (int(cx), int(top - 6)), 4, (.84, .70, .36, 1.0), 2, cv2.LINE_AA); return sp
SPR = [T.sprite(col(i), RB) for i in range(NB)]   # カノンの板と同じ、つやのある玉
GL = T.glow(46); GLS = T.glow(22)
f_note = T.fnt(40); f_cnt = T.fnt(64); LCOL = np.array([1.0, .93, .80], np.float32)          # 線の色（生成りの糸）
def squash(sp, k):
    """ボールを縦に k 倍（面積はそのまま）。下はしをそろえる"""
    h, w = sp.shape[:2]; nh, nw = max(2, int(round(h * k))), max(2, int(round(w / math.sqrt(k))))
    return cv2.resize(sp, (nw, nh), interpolation=cv2.INTER_LINEAR)

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); ci = chord_at(t); tn = tones_t(t)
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
    sx = (SNOW[:, 0] + 30 * np.sin(t * .6 + SNOW[:, 2])) % W; sy = (SNOW[:, 1] + t * SNOW[:, 3]) % H   # 雪
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("歓喜の歌を", "Ode to Joy,"), 66, 840, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("落ちるボールで鳴らすと？", "played by falling balls?"), 66, 840, INK)
        d.text((W / 2, 344), T.tr(f"鳴った音 {nland}", f"Notes played {nland}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        for i in range(NB):   # 板の下の音名（持ち主 11/30「a とか d とか出していいよ」＝カノンの板と同じく出す）
            x = XL + (i + .5) * DX; d.text((x, PADY + 80), NOTE[tn[i] % 12], font=f_note, fill=(236, 226, 210, 255), anchor="mm")
        if t >= INTRO: d.text((W / 2, PADY + 156), T.tr(f"いまの和音  {PROG[ci]}", f"Now: {PROG[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")

        cap = None; tc = t - INTRO
        if CYC / 2 - .3 <= tc < CYC / 2 + 1.4: cap = T.tr("1つおきに、そろった", "Every other ball lines up")
        if tc >= CYC - .15: cap = T.tr(f"{CYC:.0f}秒後、全部そろった", f"{CYC:.0f} seconds later, all together again")
        if cap:
            a0 = (INTRO + CYC / 2 - .3) if tc < CYC * .7 else (INTRO + CYC - .15); a = int(255 * min(1, (t - a0) / .25))
            T.fit_text(d, (W / 2, 1640), cap, 54, 840, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), T.tr(f"左から 12回、13回 … 21回。{CYC:.0f}秒でちょうど整数回はねる", f"From left: 12, 13 … 21 bounces in exactly {CYC:.0f} s"), 32, 840, (190, 178, 160, 255), bold=False)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    N_ = int(T.SR * DUR); st = np.zeros((N_, 2), np.float32); last_k = -1
    for (t, i) in EV:                                                   # 板＝ベル。旋律の音が変わってから最初の着地だけ強く（リズムが浮かぶ）
        tn = tones_t(t); m = tn[i]; k, _ = mel_at(max(t, INTRO)); acc = (k != last_k and i >= 3 and t >= INTRO - .01)
        if acc: last_k = k
        vel = (1.0 if acc else .30) if i >= 3 else .42; kd = kind(i); x = (K.bell(m, min(1, vel)) if kd == "bell" else K.knock(m, min(1, vel), kd, i % 7) * 1.2) * vel; pan = .15 + .7 * i / (NB - 1)
        a_ = int(t * T.SR); kk = min(len(x), N_ - a_); st[a_:a_ + kk, 0] += x[:kk] * math.cos(pan * math.pi / 2); st[a_:a_ + kk, 1] += x[:kk] * math.sin(pan * math.pi / 2)
    under = K.pad([tuple(m + 12 for m in CH[c][:3]) for c in PROG], CHL, DUR + .5, .022)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[:N_]; st += under[:, None]
    st = K.room(st, .16, 1.4); tt = np.arange(N_) / T.SR; st *= (np.minimum(1, tt / .05) * np.minimum(1, (DUR - tt) / .5))[:, None]
    act = np.abs(st).max(1) > 1e-4; rms = float(np.sqrt((st[act] ** 2).mean())); st = np.tanh(st / rms * .15 * 1.2) / 1.2
    import wave
    with wave.open(path, "wb") as w_: w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(T.SR); w_.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_joywood", exist_ok=True)
    print("長さ", round(DUR, 2), "着地", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_joywood/s", at=(.03, .2, (INTRO + CYC / 2) / DUR, .6, (INTRO + CYC + .2) / DUR))); sys.exit()
    out = f"output/joywood1_{T.LANG}.mp4"; audio("build_joywood/a.wav"); T.encode(NF, make_frame, "build_joywood/a.wav", out); print(out)
