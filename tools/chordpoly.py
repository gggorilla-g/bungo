# chordpoly.py — 回数を、角の数にする（持ち主 12/16「それぞれの跳ねる回数みたいなのを角形の動きに変換したら？中心からなイメージ」→ 案に「はい」）
#   中心を同じにした三角形・四角形 … 十二角形（10個）。それぞれの辺の上を、玉が1個ずつ同じ時間（18秒）で1周する。角を通るたびに、その玉の音が1つ鳴る
#     → 三角形は1周で3回、四角形は4回 … 十二角形は12回。カノンボールの「18秒で◯回」が、そのまま角の数になる。1周ごとに全部が上の角にそろう（継ぎ目なしのループ）
#   音の高さは図形ごとに決まっている（今の和音の音を、内＝低い から 外＝高い へ）。和音は 18/8 秒ごとに進む。木・竹・空洞の木の音
#   python3 tools/chordpoly.py stills ／ all → output/chordpoly1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS = T.W, T.H, T.FPS
NS = list(range(3, 13)); NB = len(NS); CYC = 18.0; DUR = CYC; NF = int(DUR * FPS); CHL = CYC / 8
CX, CY = 540.0, 1000.0; RAD = [78 + i * 41 for i in range(NB)]; RB = 13; MATS3 = ("wood", "bamboo", "hollow")
def chord_at(t): return int(math.floor(t / CHL + 1e-6)) % 8
def tones(ci): tt = K.canon_tones(ci, 50, 110); return [tt[min(len(tt) - 1, i + 1)] for i in range(NB)]
def col(i):
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    v = a + (b - a) * (u / .5) if u < .5 else b + (c - b) * ((u - .5) / .5); return tuple(int(x) for x in v)
def vert(i, k): a = 2 * math.pi * k / NS[i]; return CX + RAD[i] * math.sin(a), CY - RAD[i] * math.cos(a)      # 上の角から時計回り
def pos(i, t):
    s = (t / CYC * NS[i]) % NS[i]; k = int(s); f = s - k; x0, y0 = vert(i, k); x1, y1 = vert(i, k + 1); return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
EV = sorted((k * CYC / NS[i], i) for i in range(NB) for k in range(NS[i]))
def make_bg():
    b = C.BG.copy() * .62; m = np.zeros((H, W), np.uint8)
    for i in range(NB):
        pts = np.array([[c * 16 for c in vert(i, k)] for k in range(NS[i])], np.float64).round().astype(np.int32); cv2.polylines(m, [pts], True, 255, 3, cv2.LINE_AA, 4)
    mf = m.astype(np.float32) / 255; b[:] = b * (1 - (mf * .50)[..., None]) + np.array([.86, .72, .52], np.float32) * (mf * .50)[..., None]
    for i in range(NB):
        for k in range(NS[i]): x, y = vert(i, k); cv2.circle(b, (int(x * 16), int(y * 16)), 5 * 16, (.92, .80, .58), -1, cv2.LINE_AA, 4)                  # 角の小さな印
    return b
BG = make_bg(); SPR = [T.sprite(col(i), RB) for i in range(NB)]; GLB = T.glow(24); GLF = T.glow(42)
def make_frame(fi):
    t = fi / FPS; buf = BG.copy()
    for i in range(NB):
        seg = CYC / NS[i]; e_ = t % seg; k = int(t / seg) % NS[i]; vx, vy = vert(i, k); x, y = pos(i, t)
        if e_ < .6: T.add_glow(buf, GLF, vx, vy, col(i), .40 * math.exp(-e_ / .18))                                                                          # 通った角が光る
        T.add_glow(buf, GLB, x, y, col(i), .40 + .45 * math.exp(-e_ / .22)); T.blit(buf, SPR[i], x, y)
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("カノン進行を、角の数で鳴らすと？", "Pachelbel's Canon, played by corners"), 60, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("角を通るたびに、1音", "One note at every corner"), 66, 980, INK)
        left = CYC - t; s = T.tr("そろった", "Aligned") if t < 1.2 else T.tr(f"そろうまで、あと {math.ceil(left)}秒", f"Aligning in {math.ceil(left)}s")
        d.text((W / 2, 350), s, font=T.fnt(46), fill=(255, 226, 150, 255) if t < 1.2 else (232, 224, 210, 255), anchor="mm")
        names = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]; d.text((W / 2, 1530), T.tr(f"いまの和音  {names[chord_at(t)]}", f"Now: {names[chord_at(t)]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        if t < 5: cap = T.tr("三角形は3回、四角形は4回", "The triangle rings 3 times, the square 4")
        elif t < 8.6: cap = T.tr("外へ行くほど、角が多い", "More corners toward the outside")
        elif t < 10.6: cap = T.tr("半分で、角が偶数の図形がそろう", "Halfway: the even-sided shapes line up")
        elif t < 15: cap = T.tr("どの玉も、同じ時間で1周する", "Every ball takes the same time per lap")
        else: cap = T.tr("もうすぐ、全部そろう", "Almost aligned")
        T.fit_text(d, (W / 2, 1640), cap, 54, 980, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1790), T.tr("内から 三角形、四角形 … 十二角形。1周 18秒", "From the inside: triangle, square … 12-gon. One lap takes 18 s"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
def audio(path):
    a = T.Audio(DUR + 3, mat="wood", max_same=10, window=.012)
    for (t, i) in EV: a.note(t, tones(chord_at(t))[i], vel=.66 - .16 * i / NB, pan=.5, mat=MATS3[i % 3])
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 3, .035); a.write(path, room=(.14, 1.1), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]; x *= .8 / max(.8, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_chordpoly", exist_ok=True); print("長さ", DUR, "音", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_chordpoly/s", at=(.2 / DUR, 2.2 / DUR, 6 / DUR, 9.05 / DUR, 13.4 / DUR, 17.5 / DUR))); sys.exit()
    out = f"output/chordpoly1_{T.LANG}.mp4"; audio("build_chordpoly/a.wav"); T.encode(NF, make_frame, "build_chordpoly/a.wav", out); print(out)
