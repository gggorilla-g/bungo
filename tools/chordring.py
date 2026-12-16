# chordring.py — カノンボールの新作「輪っか版」（持ち主 12/15「カノンボール系譜の新作欲しいっす」→ 案1「輪っか版」）
#   chordwood2 の決まり（左から 12〜回／18秒、18秒で全部そろう）はそのまま。板を円の上に12枚並べ、玉は中心に向かってはねる（外向きの重力）
#   となりの玉をつなぐ線は輪になる。ばらばらの間は花や星のような形になり、18秒ごとに全部そろって、まん丸の輪にもどる
#   はじめと終わりを切らずに 18秒×2周（36秒）の完全ループ。2周めは、上に卒業式のあの旋律
#   python3 tools/chordring.py stills ／ all → output/chordring1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
NB, CYC, INTRO, OUTRO = int(os.environ.get("NB", "20")), float(os.environ.get("CYC", "18")), 0.0, 0.0   # NB=100：コメント「100個にしてみたら」(12/15)
SPRING = os.environ.get("OUT") == "3"                                    # OUT=3：ばね。玉は輪を中心に内と外へゆれる（単振動。ゆれ幅は全部同じ、速さだけちがう）。輪が波の形になる
K0 = int(os.environ.get("K0", "24" if SPRING else "12")); SEC = f"{CYC:g}"
BIG = NB > 20; BOTH = os.environ.get("OUT") == "2"; OUTW = os.environ.get("OUT") in ("1", "2", "3")                       # OUT=1：逆向き。板は内側の輪、玉は外へはねる（持ち主 12/16「これの逆向きは綺麗そうだね100個くらいで」）。1周18秒、旋律なし
TAG = ("" if NB == 20 else str(NB)) + ("spring" if SPRING else "both" if BOTH else "out" if OUTW else "")   # OUT=2：板の両側ではねる（外と内に1個ずつ、同じ動き）。輪が音の波形のように見える（持ち主 12/16「もっと波形の感じ」「双方向的なモーション」）
PLAIN = os.environ.get("PLAIN") == "1"                                   # 長尺用：1周18秒、題・字幕・旋律なし（ボールの音だけ）
DUR = (1 if PLAIN or OUTW else 2) * CYC; NF = int(DUR * FPS)
PER = [CYC / (K0 + i) for i in range(NB)]; AMP = 150.0; HMAX = 345.0 if not OUTW else (200.0 if BOTH else 285.0); G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
CX, CY, R0 = 540.0, 1000.0, (410.0 if not OUTW else (305.0 if BOTH or SPRING else 228.0)); RB = 17 if not BIG else (8 if not OUTW else 7); SG = -1.0 if OUTW else 1.0; DIRS = (1.0, -1.0) if BOTH else (SG,)   # SG：玉がはねる向き（1＝中心へ、-1＝外へ）
DX = 150; MATS3 = ("bamboo", "wood", "bamboo", "hollow")
CHL = CYC / 8                                                          # 和音1つの長さ（18秒で8つ＝1周）
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO - 1e-6 else 0
def tones(ci):                                                         # ハ長調に下げて、低い方から20音。100個のときは5個ずつ同じ音（玉ごとに固定）
    tt = [m - 2 for m in K.canon_tones(ci, 44, 124)][:20]; return [tt[i * 20 // NB] for i in range(NB)]
def col(i):                                                            # やわらかい色：桃 → 橙 → 黄
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
def ypos(i, t):
    """板の上からの高さ。t=INTRO で全員が着地。その前は、上から落ちてくる"""
    if t < INTRO: tau = PER[i] / 2 - (INTRO - t); return max(0.0, HT[i] - .5 * G * (tau + PER[i] / 2 - PER[i] / 2) ** 2) if tau >= 0 else HT[i]
    ph = ((t - INTRO) % PER[i])
    if SPRING: return AMP * math.sin(2 * math.pi * ph / PER[i])            # 輪を外向きに横切る瞬間が ph=0（そこで鳴る）
    return .5 * G * ph * (PER[i] - ph)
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
PADI = board(70, 22, 60) if not BIG else board(20, 10, 60)
SPR = [T.sprite(col(i), RB) for i in range(NB)]; GL = T.glow(46 if not BIG else 14); GLS = T.glow(22 if not BIG else 7)
f_note = T.fnt(27); LCOL = np.array([1.0, .93, .80], np.float32)
ANG = [-math.pi / 2 + 2 * math.pi * i / NB for i in range(NB)]           # 上から時計回り
def rot_rgba(img, deg):
    h, w = img.shape[:2]; d = int(math.ceil(math.hypot(h, w))) + 2; c = np.zeros((d, d, 4), np.float32); c[(d - h) // 2:(d - h) // 2 + h, (d - w) // 2:(d - w) // 2 + w] = img
    M = cv2.getRotationMatrix2D((d / 2, d / 2), deg, 1.0); return cv2.warpAffine(c, M, (d, d), flags=cv2.INTER_LINEAR)
PADS = [rot_rgba(PADI, -math.degrees(ANG[i]) - 90) for i in range(NB)]
def at(i, r): return CX + r * math.cos(ANG[i]), CY + r * math.sin(ANG[i])

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); ci = chord_at(t); tn = tones(ci)
    sm = np.zeros((H, W), np.uint8)                                    # はねる高さの、うすい溝（中心へ向かう線）
    for i in range(NB):
        for SG in DIRS:
          x0, y0 = at(i, R0 - 4 * SG) if not SPRING else at(i, R0 - AMP); x1, y1 = at(i, R0 - (HT[i] + RB) * SG) if not SPRING else at(i, R0 + AMP); cv2.line(sm, (int(x0 * 16), int(y0 * 16)), (int(x1 * 16), int(y1 * 16)), 255, 10, cv2.LINE_AA, 4)
    buf[:] = buf * (1 - (sm.astype(np.float32) / 255 * .25)[..., None]) + np.array([.80, .62, .42], np.float32) * (sm.astype(np.float32) / 255 * .25)[..., None]
    ST = []
    for i in range(NB):
        e_ = (t - INTRO) % PER[i] if t >= INTRO else 9.0                 # 最後に着地してからの時間
        ST.append((e_, (6 if not BIG else 2) * math.exp(-e_ / .07) * math.sin(math.pi * min(1, e_ / .14)) if e_ < .4 else 0.0, ypos(i, t)))
    lm = np.zeros((H, W), np.uint8)                                    # となりの玉をつなぐ輪
    for SG in DIRS:
        pts = np.array([[c * 16 for c in at(i, R0 + SG * ((0 if SPRING else -RB) + (0 if SPRING else ST[i][1]) - ST[i][2]))] for i in range(NB)], np.float64).round().astype(np.int32)
        cv2.polylines(lm, [pts], True, 255, 3 if not SPRING else 2, cv2.LINE_AA, 4)
    lf = lm.astype(np.float32) / 255 * (0.0 if os.environ.get("NOLINE") == "1" else .55 if SPRING else 1.0); lg = cv2.GaussianBlur(lf, (0, 0), 7)   # ばね版は線をうすく（持ち主 12/16「もう少し落ち着いた感じ」）
    buf[:] = 1 - (1 - buf) * (1 - (lg * .34)[..., None] * LCOL); buf[:] = buf * (1 - (lf * .82)[..., None]) + LCOL * (lf * .82)[..., None]
    for i in range(NB):
        e_, dip, y = ST[i]; SG = DIRS[0]; px, py = at(i, R0 + (0 if BOTH or SPRING else SG * dip))
        if e_ < .6: T.add_glow(buf, GL, px, py, col(i), (.55 if not BIG else .35) * math.exp(-e_ / .16))
        T.blit(buf, PADS[i], *at(i, R0 + (0 if BOTH or SPRING else SG * ((11 if not BIG else 5) + dip))))
        for SG in DIRS:
            bx, by = at(i, R0 + SG * ((0 if SPRING else -RB) - (5 if BOTH else 0) + (0 if BOTH or SPRING else dip) - y)); T.add_glow(buf, GLS, bx, by, col(i), .10); T.blit(buf, SPR[i], bx, by)
    def draw(d):
        INK = (246, 238, 226, 255)
        if PLAIN:
            for i in (range(NB) if not BIG else []):
                x, y = at(i, R0 + 50); d.text((x, y), NOTE[tn[i] % 12], font=f_note, fill=(236, 226, 210, 255), anchor="mm")
            return
        T.fit_text(d, (W / 2, 168), T.tr("カノン進行を", "Pachelbel's Canon chords,"), 66, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr(f"輪になった{NB}個のボールで鳴らすと？", f"played by {NB} balls in a ring?") if not OUTW else (T.tr(f"{NB}個のボールが、ばねでゆれると？", f"{NB} balls swinging on springs?") if SPRING else T.tr(f"{NB}個のボールが、外へはねると？", f"{NB} balls bouncing outward?") if not BOTH else T.tr(f"{NB}組のボールが、内と外へはねると？", f"{NB} pairs bouncing in and out?")), 62, 980, INK)
        if t >= CYC: d.text((W / 2, 344), T.tr("2周め　旋律がのる", "Round 2: the melody joins"), font=T.fnt(40), fill=(232, 224, 210, int(255 * min(1, (t - CYC) / .4))), anchor="mm")
        elif OUTW: d.text((W / 2, 344), (T.tr("輪の内と外へ、同じ幅でゆれる", "In and out across the ring, all with the same swing") if SPRING else T.tr("こんどは逆向き。内側の輪から、外へ", "Reversed: from the inner ring, outward") if not BOTH else T.tr("板の両側で、同じ動き", "The same motion on both sides of each board")), font=T.fnt(40), fill=(232, 224, 210, 255), anchor="mm")
        elif BIG: d.text((W / 2, 344), T.tr(f"コメントでもらったお題：ボール{NB}個", f"From the comments: try {NB} balls"), font=T.fnt(40), fill=(232, 224, 210, 255), anchor="mm")
        for i in (range(NB) if not BIG else []):
            x, y = at(i, R0 + 50); d.text((x, y), NOTE[tn[i] % 12], font=f_note, fill=(236, 226, 210, 255), anchor="mm")
        names = ["C", "G", "Am", "Em", "F", "C", "F", "G"]
        d.text((W / 2, 1560), T.tr(f"いまの和音  {names[ci]}", f"Now: {names[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        cap = None; tc = t % CYC; a = 255
        if CYC / 2 - .3 <= tc < CYC / 2 + 1.4: cap = (T.tr("半分で、もう一度まん丸。1つおきに逆向き", "Halfway: a circle again, every other one reversed") if SPRING else T.tr("1つおきに、そろった", "Every other ball lines up")); a = int(255 * min(1, (tc - CYC / 2 + .3) / .25))
        if tc >= CYC - .15 or tc < 1.2: cap = T.tr("全部そろって、まん丸", "All in sync: a perfect circle"); a = 255 if tc < 1.2 else int(255 * min(1, (tc - CYC + .15) / .15))
        if cap: T.fit_text(d, (W / 2, 1660), cap, 54, 980, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), T.tr(f"上から時計回りに {K0}回、{K0 + 1}回 … {K0 - 1 + NB}回。{SEC}秒でちょうど整数回" + ("ゆれる" if SPRING else "はねる"), f"Clockwise from the top: 12, 13 … {11 + NB} bounces in 18 seconds"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)

def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    for (t, i) in EV:
        m = tones(chord_at(t))[i]; a.note(t, m, vel=(.62 + .25 * (1 - i / NB)) * (1 if not BIG else .38 * math.sqrt(40 / NB)), pan=.15 + .7 * i / (NB - 1), mat=MATS3[i % 4])
    under = K.pad([(r + 10, r + 22, f5 + 10) for (r, t3, f5) in K.CANON], CHL, DUR + .5, .03)[: int(T.SR * DUR)]
    a.write(path, room=(.14, 1.1), under=under)
    # 2周め：卒業式のあの旋律（ミ・ド／レ・シ／ド・ラ／シ・ソ／ラ・ファ／ソ・ミ／ラ・ファ／シ・レ）。1つの和音に2音
    import wave, pleasant as P
    if PLAIN or OUTW: mel_on = False
    else: mel_on = True
    L1 = [76, 74, 72, 71, 69, 67, 69, 71]; L2 = [72, 71, 69, 67, 65, 64, 65, 62]; mel = [m for k in range(8) for m in (L1[k], L2[k])]
    w = wave.open(path); ch = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, ch) / 32768; w.close()
    if ch == 1: x = np.repeat(x, 2, 1)
    U = CHL / 2
    for j, m in enumerate(mel if mel_on else []):
        tone = P.tone(m, "marimba_s", .75).astype(np.float32); L = min(len(tone), int(U * 1.8 * T.SR)); tone = tone[:L].copy(); tone[-int(.06 * T.SR):] *= np.linspace(1, 0, int(.06 * T.SR), dtype=np.float32)
        s0 = int((CYC + j * U) * T.SR); k = min(L, len(x) - s0); x[s0:s0 + k] += tone[:k, None] * .42
    tail = x[int(DUR * T.SR):].copy(); x = x[:int(DUR * T.SR)]
    if len(tail): k = min(len(tail), len(x)); x[:k] += tail[:k]                          # 終わりの響きを頭に重ねる（ループのつなぎ目）
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordring" + TAG; os.makedirs(BD, exist_ok=True)
    print("長さ", round(DUR, 2), "着地", len(EV))
    if cmd == "long":                                                  # PLAIN=1 で作った1周をくり返す
        reps = int(sys.argv[2]) if len(sys.argv) > 2 else 200
        with open("build_chordring/list.txt", "w") as f: f.write("file 'plain_cycle.mp4'\n" * reps)
        import subprocess; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "build_chordring/list.txt", "-stream_loop", str(reps - 1), "-i", "build_chordring/a.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "output/chordring_long.mp4"], check=True)
        print("output/chordring_long.mp4"); sys.exit()                 # 音は wav をそのまま回す（つなぎ目でずれない）
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.01, .25 * CYC / DUR, .34 * CYC / DUR, .5 * CYC / DUR, .75 * CYC / DUR, (CYC - .1) / DUR) + ((27.2 / DUR,) if DUR > 20 else ()))); sys.exit()
    out = f"output/chordring{TAG or 1}_{T.LANG}.mp4" if not PLAIN else f"{BD}/plain_cycle.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
