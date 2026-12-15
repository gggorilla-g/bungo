# chordgrow.py — カノンボールの新作「増える版」（持ち主 12/15「カノンショートも作って新しいやつ」。案3）
#   chordwood2 の板（左から 12〜回／18秒、18秒で全部そろう）を12個にして、ボールを1個から始め、1個ずつ足す
#   足すボールは、自分のはね方の「いちばん上」の瞬間に現れる（はねる時刻は最初から決まっているので、18秒でちゃんと全部そろう）
#   18秒で12個そろったら、2周めは上に旋律がのり、右から1個ずつ消えて、36秒でまた1個にもどる（完全ループ）
#   python3 tools/chordgrow.py stills ／ all → output/chordgrow1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
NB, CYC, INTRO, OUTRO = 12, 18.0, 0.0, 0.0
DUR = 2 * CYC; NF = int(DUR * FPS)
PER = [CYC / (12 + i) for i in range(NB)]; HMAX = 720.0; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
XL, XR, PADY = 50, 1030, 1330; DX = (XR - XL) / NB; RB = 22; MATS3 = ("bamboo", "wood", "bamboo", "hollow")
CHL = CYC / 8                                                          # 和音1つの長さ（18秒で8つ＝1周）
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO - 1e-6 else 0
def tones(ci): return [m - 2 for m in K.canon_tones(ci, 50, 110)][:NB]   # ハ長調に下げて、低い方から14音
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
STEP = 1.45                                                            # 何秒ごとに1個足すか（消すか）
def apex_after(i, t0):
    P = PER[i]; m = math.ceil(t0 / P - .5); return (m + .5) * P
APP = [0.0] + [apex_after(i, i * STEP) for i in range(1, NB)]           # 現れる時刻
DIS = [DUR + 1] + [apex_after(i, CYC + (NB - i) * STEP - .4) for i in range(1, NB)]   # 消える時刻（右から）
def vis(i, t):
    """見えている度合い 0..1（現れるとき・消えるときは 0.25 秒で）"""
    if t < APP[i] or t >= DIS[i] + .25: return 0.0 if i else 1.0
    a = min(1.0, (t - APP[i]) / .25) if i else 1.0; b = 1 - min(1.0, max(0.0, (t - DIS[i]) / .25)); return a * b
EV = [e for e in landings() if vis(e[1], e[0]) > .5]; TE = np.array([e[0] for e in EV])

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
SPR = [T.sprite(col(i), RB) for i in range(NB)]; GL = T.glow(46); GLS = T.glow(22)
f_note = T.fnt(40); f_cnt = T.fnt(64); LCOL = np.array([1.0, .93, .80], np.float32)          # 線の色（生成りの糸）
def squash(sp, k):
    """ボールを縦に k 倍（面積はそのまま）。下はしをそろえる"""
    h, w = sp.shape[:2]; nh, nw = max(2, int(round(h * k))), max(2, int(round(w / math.sqrt(k))))
    return cv2.resize(sp, (nw, nh), interpolation=cv2.INTER_LINEAR)

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); ci = chord_at(t); tn = tones(ci)
    for i in range(NB):                                                # 柱（はねる高さ）
        x = XL + (i + .5) * DX; pl = PILLAR[i]; v = vis(i, t)
        if v > 0: T.paste(buf, pl, int(x - pl.shape[1] / 2), int(PADY - pl.shape[0]), .26 * v)
    nland = int(np.searchsorted(TE, t, "right")); ST = []
    for i in range(NB):                                                # 先に、ボールの位置を全部出す（線を引くため）
        ks = [e[0] for e in EV if e[1] == i and e[0] <= t]; e_ = t - ks[-1] if ks else 9.0
        ST.append((e_, 6 * math.exp(-e_ / .07) * math.sin(math.pi * min(1, e_ / .14)) if e_ < .4 else 0.0, ypos(i, t)))
    # ボールどうしをつなぐ線（持ち主 11/28「球同士を繋ぐ線はあったほうがいい」。元の chord1 と同じく、となりのボールの中心を順につなぐ。そろうと1本のまっすぐな線になる）
    y0 = int(PADY - HMAX - 90); lm = np.zeros((PADY + 30 - y0, W), np.uint8)
    pts = np.array([[(XL + (i + .5) * DX) * 16, (PADY + ST[i][1] - ST[i][2] - RB - y0) * 16] for i in range(NB) if vis(i, t) > .5], np.float64).round().astype(np.int32)
    if len(pts) > 1: cv2.polylines(lm, [pts], False, 255, 3, cv2.LINE_AA, 4)
    lf = lm.astype(np.float32) / 255; lg = cv2.GaussianBlur(lf, (0, 0), 7)
    reg = buf[y0:PADY + 30]; reg[:] = 1 - (1 - reg) * (1 - (lg * .34)[..., None] * LCOL); reg[:] = reg * (1 - (lf * .82)[..., None]) + LCOL * (lf * .82)[..., None]
    for i in range(NB):
        x = XL + (i + .5) * DX; e_, dip, y = ST[i]; v = vis(i, t)
        if v <= 0: e_ = 9.0
        if e_ < .6: T.add_glow(buf, GL, x, PADY + 6 + dip, col(i), .55 * math.exp(-e_ / .16))      # 板にやわらかい光
        T.paste(buf, PAD[i], int(x - PAD[i].shape[1] / 2), int(PADY + dip))
        k = 1 - .16 * math.exp(-e_ / .045) if e_ < .25 else 1.0                                       # 着地で少しつぶれる
        if v <= 0: continue
        sp = SPR[i] if k > .995 else squash(SPR[i], k)
        if v < .999: sp = cv2.resize(sp, (max(2, int(sp.shape[1] * (.4 + .6 * v))), max(2, int(sp.shape[0] * (.4 + .6 * v))))); sp = sp.copy(); sp[..., 3] *= v
        yc = PADY + dip - y - sp.shape[0] / 2 + 4
        if v < .999: T.add_glow(buf, GL, x, PADY + dip - y - RB, col(i), .35 * (1 - abs(2 * v - 1)))   # 現れる・消えるときに、ふわっと光る
        T.add_glow(buf, GLS, x, PADY + dip - y - RB, col(i), .10 * v)
        T.blit(buf, sp, x, yc)
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("カノン進行を", "Pachelbel's Canon chords,"), 66, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("ボールを1個ずつ足していくと？", "one more ball at a time?"), 66, 980, INK)
        nv = sum(1 for i in range(NB) if vis(i, t) > .5)
        d.text((W / 2, 344), T.tr(f"ボール {nv} 個", f"{nv} ball{'s' if nv > 1 else ''}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        for i in range(NB):
            x = XL + (i + .5) * DX; a_ = int(90 + 165 * vis(i, t)); d.text((x, PADY + 80), NOTE[tn[i] % 12], font=f_note, fill=(236, 226, 210, a_), anchor="mm")
        names = ["C", "G", "Am", "Em", "F", "C", "F", "G"]
        if t >= INTRO: d.text((W / 2, PADY + 156), T.tr(f"いまの和音  {names[ci]}", f"Now: {names[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        cap = None; tc = t % CYC; a = 255
        if CYC - .15 <= t < CYC + 1.4: cap = T.tr("18秒で12個、全部そろった", "18 s: all 12 land together"); a = int(255 * min(1, (t - CYC + .15) / .15))
        if t >= CYC + 1.4: cap = T.tr("2周め　旋律がのって、1個ずつ帰っていく", "Round 2: the melody joins, balls leave one by one"); a = int(255 * min(1, (t - CYC - 1.4) / .4))
        if cap: T.fit_text(d, (W / 2, 1640), cap, 54, 980, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), T.tr("左から 12回、13回 … 23回。18秒でちょうど整数回はねる", "From left: 12, 13 … 23 bounces in exactly 18 s"), 32, 980, (190, 178, 160, 255), bold=False)
    out = T.to_frame(buf, draw, grain=fi); g = 1.0                                       # 完全ループ：はじめも終わりも暗くしない
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    for (t, i) in EV:
        m = tones(chord_at(t))[i]; a.note(t, m, vel=.62 + .25 * (1 - i / NB), pan=.15 + .7 * i / (NB - 1), mat=MATS3[i % 4])
    under = K.pad([(r + 10, r + 22, f5 + 10) for (r, t3, f5) in K.CANON], CHL, DUR + .5, .03)[: int(T.SR * DUR)]
    a.write(path, room=(.14, 1.1), under=under)
    # 2周め：卒業式のあの旋律（ミ・ド／レ・シ／ド・ラ／シ・ソ／ラ・ファ／ソ・ミ／ラ・ファ／シ・レ）。1つの和音に2音
    import wave, pleasant as P
    L1 = [76, 74, 72, 71, 69, 67, 69, 71]; L2 = [72, 71, 69, 67, 65, 64, 65, 62]; mel = [m for k in range(8) for m in (L1[k], L2[k])]
    w = wave.open(path); ch = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, ch) / 32768; w.close()
    if ch == 1: x = np.repeat(x, 2, 1)
    U = CHL / 2
    for j, m in enumerate(mel):
        tone = P.tone(m, "marimba_s", .75).astype(np.float32); L = min(len(tone), int(U * 1.8 * T.SR)); tone = tone[:L].copy(); tone[-int(.06 * T.SR):] *= np.linspace(1, 0, int(.06 * T.SR), dtype=np.float32)
        s0 = int((CYC + j * U) * T.SR); k = min(L, len(x) - s0); x[s0:s0 + k] += tone[:k, None] * .42
    tail = x[int(DUR * T.SR):].copy(); x = x[:int(DUR * T.SR)]
    if len(tail): k = min(len(tail), len(x)); x[:k] += tail[:k]                          # 終わりの響きを頭に重ねる（ループのつなぎ目）
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_chordgrow", exist_ok=True)
    print("長さ", round(DUR, 2), "着地", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_chordgrow/s", at=(.01, 4.5 / DUR, 9.2 / DUR, 14 / DUR, 18.3 / DUR, 27.2 / DUR))); sys.exit()
    out = f"output/chordgrow1_{T.LANG}.mp4"; audio("build_chordgrow/a.wav"); T.encode(NF, make_frame, "build_chordgrow/a.wav", out); print(out)
