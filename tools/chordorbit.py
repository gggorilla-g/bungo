# chordorbit.py — カノン進行を、輪を回る光る玉で鳴らす。36秒後に全部そろう（持ち主 12/16、@infinitelaws の「THEY ALIGN IN 48 SECONDS」を見せて「こういうのでいいよな」）
#   しくみは同じ型（同心の輪を回る玉、上の線を通ると鳴る、決まった秒数で全部そろう）。絵と音はうちのもの：暗い木、あたたかい色の光る玉、木の音、カノンの和音
#   きまり：15個の玉が、15本の輪を時計回りに回る。36秒の間に、外から 6周、7周 … 20周（内側ほど速い）。上の線を通るたびに、その玉の音が1つ鳴る
#     音の高さは玉ごとに決まっている（今の和音の音を、外＝低い から 内＝高い へ）。和音は 36/8 秒ごとに進む。36秒でちょうど全部が上の線にもどる＝継ぎ目なしのループ
#   python3 tools/chordorbit.py stills ／ all → output/chordorbit1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS = T.W, T.H, T.FPS
NB, CYC, K0 = int(os.environ.get("NB", "15")), float(os.environ.get("CYC", "36")), int(os.environ.get("K0", "6")); BIG = NB > 30   # NB=100：持ち主 12/16「これ100個でやると？」
DUR = CYC; NF = int(DUR * FPS); CHL = CYC / 8
LAPS = [K0 + i for i in range(NB)]; CX, CY = 540.0, 990.0; RAD = [440 - i * (364 if not BIG else 412) / (NB - 1) for i in range(NB)]; RB = 13 if not BIG else (8 if NB <= 50 else 5); MATS3 = ("wood", "bamboo", "hollow")
def chord_at(t): return int(math.floor(t / CHL + 1e-6)) % 8
def tones(ci): tt = K.canon_tones(ci, 50, 110); return [tt[min(len(tt) - 1, i if not BIG else i * 20 // NB)] for i in range(NB)]
def col(i):
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    v = a + (b - a) * (u / .5) if u < .5 else b + (c - b) * ((u - .5) / .5); return tuple(int(x) for x in v)
def ang(i, t): return 2 * math.pi * LAPS[i] * t / CYC                      # 上の線からの角度（時計回り）
def pos(i, t): a = ang(i, t); return CX + RAD[i] * math.sin(a), CY - RAD[i] * math.cos(a)
EV = sorted((m * CYC / LAPS[i], i) for i in range(NB) for m in range(LAPS[i]))
def make_bg():
    b = C.BG.copy() * .62; m = np.zeros((H, W), np.uint8)
    for r in (RAD if not BIG else RAD[::(2 if NB <= 50 else 5)]): cv2.circle(m, (int(CX * 16), int(CY * 16)), int(r * 16), 255, 2, cv2.LINE_AA, 4)
    cv2.line(m, (int(CX), int(CY - 26)), (int(CX), int(CY - RAD[0] - 34)), 255, 2, cv2.LINE_AA)
    mf = m.astype(np.float32) / 255; b[:] = b * (1 - (mf * .22)[..., None]) + np.array([.86, .72, .52], np.float32) * (mf * .22)[..., None]; return b
BG = make_bg(); SPR = [T.sprite(col(i), RB) for i in range(NB)]; GLB = T.glow(26 if not BIG else (15 if NB <= 50 else 9)); GLF = T.glow(60 if not BIG else (30 if NB <= 50 else 16)); LCOL = np.array([1.0, .93, .80], np.float32)
def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); P = [pos(i, t) for i in range(NB)]
    lm = np.zeros((H, W), np.uint8); cv2.polylines(lm, [np.array([[x * 16, y * 16] for x, y in P], np.float64).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    lf = lm.astype(np.float32) / 255 * (.6 if not BIG else .5); buf[:] = buf * (1 - lf[..., None]) + LCOL * lf[..., None]
    for i in range(NB):
        e_ = (t % (CYC / LAPS[i])); x, y = P[i]
        if e_ < .7: T.add_glow(buf, GLF, CX, CY - RAD[i], col(i), (.34 if not BIG else .22) * math.exp(-e_ / .2))           # 線を通った場所が光る
        T.add_glow(buf, GLB, x, y, col(i), .42 + .5 * math.exp(-e_ / .25)); T.blit(buf, SPR[i], x, y)
    def draw(d):
        INK = (246, 238, 226, 255); left = CYC - t
        T.fit_text(d, (W / 2, 168), T.tr("カノン進行を、回る光の玉で" if not BIG else f"カノン進行を、回る光の玉{NB}個で", "Pachelbel's Canon, played by orbiting lights" if not BIG else f"Pachelbel's Canon, played by {NB} orbiting lights"), 60, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr(f"{CYC:g}秒後に、全部そろう", f"They all align in {CYC:g} seconds"), 66, 980, INK)
        if t < 1.3: s = T.tr("そろった", "Aligned"); c = (255, 226, 150, 255)
        else: s = T.tr(f"そろうまで、あと {math.ceil(left)}秒", f"Aligning in {math.ceil(left)}s"); c = (232, 224, 210, 255)
        d.text((W / 2, 350), s, font=T.fnt(46), fill=c, anchor="mm")
        names = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]; ci = chord_at(t)
        d.text((W / 2, 1530), T.tr(f"いまの和音  {names[ci]}", f"Now: {names[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        if t < 9: cap = T.tr("上の線を通るたびに、1音鳴る", "Each ball rings as it crosses the line")
        elif t < 17: cap = T.tr("内側ほど、速く回る", "The inner ones go faster")
        elif t < 19.5: cap = T.tr("半分で、上と下に分かれてそろう", "Halfway: they line up above and below")
        elif t < 30: cap = T.tr("ずれていって、またそろいはじめる", "They drift apart, then come back")
        else: cap = T.tr("もうすぐ、全部そろう", "Almost aligned")
        T.fit_text(d, (W / 2, 1640), cap, 54, 980, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1790), T.tr(f"外から {K0}周、{K0 + 1}周 … {K0 + NB - 1}周。{CYC:g}秒でちょうど整数回まわる", f"From the outside: {K0}, {K0 + 1} … {K0 + NB - 1} laps in exactly {CYC:g} s"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
def audio(path):
    a = T.Audio(DUR + 3, mat="wood", max_same=8, window=.012)
    for (t, i) in EV: a.note(t, tones(chord_at(t))[i], vel=(.6 + .2 * (1 - i / NB)) * (1 if not BIG else .38 * math.sqrt(40 / NB)), pan=.5, mat=MATS3[i % 3])
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 3, .035)
    a.write(path, room=(.14, 1.1), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]
    x *= .8 / max(.8, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordorbit" + (str(NB) if BIG else ""); os.makedirs(BD, exist_ok=True)
    print("長さ", DUR, "音", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.3 / DUR, 3 / DUR, 9 / DUR, 18 / DUR, 27 / DUR, 35.6 / DUR))); sys.exit()
    out = f"output/chordorbit{NB if BIG else 1}_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
