# chordpolyrot.py — 角形ごと回す（持ち主 12/16「角形ごと回転するのがいいのか」）。chordpoly（玉が辺の上を回る）は、玉が1列のまま回って地味だった
#   中心を同じにした三角形 … 十二角形（10個）が、それぞれ別の速さで時計回りに回る。36秒の間に、内から 10周、9周 … 1周（内側ほど速い）
#   角が上の線を通るたびに、その図形の音が1つ鳴る → 三角形 3×10=30回、四角形 4×9=36回 … 十二角形 12×1=12回
#   36秒でちょうど全部の図形の角が上の線にもどる（継ぎ目なしのループ）。音の高さは図形ごとに決まっている（内＝低い、外＝高い）。和音は 36/8 秒ごと
#   python3 tools/chordpolyrot.py stills ／ all → output/chordpolyrot1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS = T.W, T.H, T.FPS
PRIME = os.environ.get("PRIME") == "1"                                    # PRIME=1：角の数を素数だけに（持ち主 12/16「素数角形だけにすると」）
NS = [3, 5, 7, 11, 13, 17, 19] if PRIME else list(range(3, 13)); NB = len(NS); CYC = 36.0; DUR = CYC; NF = int(DUR * FPS); CHL = CYC / 8; LAPS = [NB - i for i in range(NB)]
CX, CY = 540.0, 1000.0; RAD = [78 + i * (369 / (NB - 1)) for i in range(NB)]; MATS3 = ("wood", "bamboo", "hollow")
def chord_at(t): return int(math.floor(t / CHL + 1e-6)) % 8
def tones(ci): tt = K.canon_tones(ci, 50, 110); return [tt[min(len(tt) - 1, i + 1)] for i in range(NB)]
def col(i):
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    v = a + (b - a) * (u / .5) if u < .5 else b + (c - b) * ((u - .5) / .5); return tuple(int(x) for x in v)
def vert(i, k, t): a = 2 * math.pi * (k / NS[i] + LAPS[i] * t / CYC); return CX + RAD[i] * math.sin(a), CY - RAD[i] * math.cos(a)
HITS = [NS[i] * LAPS[i] for i in range(NB)]; EV = sorted((m * CYC / HITS[i], i) for i in range(NB) for m in range(HITS[i]))
def make_bg():
    b = C.BG.copy() * .62; m = np.zeros((H, W), np.uint8); cv2.line(m, (int(CX), int(CY - 40)), (int(CX), int(CY - RAD[-1] - 36)), 255, 2, cv2.LINE_AA)
    mf = m.astype(np.float32) / 255; b[:] = b * (1 - (mf * .35)[..., None]) + np.array([.86, .72, .52], np.float32) * (mf * .35)[..., None]; return b
BG = make_bg(); DOT = [T.sprite(col(i), 8) for i in range(NB)]; GLB = T.glow(14); GLF = T.glow(46)
def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); m = np.zeros((H, W), np.uint8)
    for i in range(NB):
        pts = np.array([[c * 16 for c in vert(i, k, t)] for k in range(NS[i])], np.float64).round().astype(np.int32); cv2.polylines(m, [pts], True, 255, 3, cv2.LINE_AA, 4)
    mf = m.astype(np.float32) / 255; buf[:] = buf * (1 - (mf * .62)[..., None]) + np.array([.92, .80, .60], np.float32) * (mf * .62)[..., None]
    for i in range(NB):
        e_ = t % (CYC / HITS[i])
        if e_ < .6: T.add_glow(buf, GLF, CX, CY - RAD[i], col(i), .50 * math.exp(-e_ / .18))                    # 上の線を角が通った場所が光る
        for k in range(NS[i]): x, y = vert(i, k, t); T.add_glow(buf, GLB, x, y, col(i), .30); T.blit(buf, DOT[i], x, y)
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), (T.tr("カノン進行を、回る素数角形で", "Pachelbel's Canon, played by prime polygons") if PRIME else T.tr("カノン進行を、回る多角形で", "Pachelbel's Canon, played by spinning polygons")), 60, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr(f"{CYC:g}秒後に、全部そろう", f"They all align in {CYC:g} seconds"), 66, 980, INK)
        left = CYC - t; s = T.tr("そろった", "Aligned") if t < 1.2 else T.tr(f"そろうまで、あと {math.ceil(left)}秒", f"Aligning in {math.ceil(left)}s")
        d.text((W / 2, 350), s, font=T.fnt(46), fill=(255, 226, 150, 255) if t < 1.2 else (232, 224, 210, 255), anchor="mm")
        names = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]; d.text((W / 2, 1530), T.tr(f"いまの和音  {names[chord_at(t)]}", f"Now: {names[chord_at(t)]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        if t < 9: cap = T.tr("角が上の線を通るたびに、1音", "A note each time a corner crosses the line")
        elif t < 18: cap = T.tr("内側の図形ほど、速く回る", "The inner shapes spin faster")
        elif t < 28: cap = (T.tr("角の数は素数だけ：3・5・7・11・13・17・19", "Only prime numbers of corners: 3, 5, 7, 11, 13, 17, 19") if PRIME else T.tr("三角形は10周、十二角形は1周", "The triangle turns 10 times, the 12-gon once"))
        else: cap = T.tr("もうすぐ、全部の角がそろう", "Almost aligned")
        T.fit_text(d, (W / 2, 1640), cap, 54, 980, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1790), T.tr(f"内から {NB}周、{NB - 1}周 … 1周。{CYC:g}秒でちょうど整数回まわる", f"From the inside: {NB}, {NB - 1} … 1 turns in exactly {CYC:g} s"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
def audio(path):
    a = T.Audio(DUR + 3, mat="wood", max_same=10, window=.012)
    for (t, i) in EV: a.note(t, tones(chord_at(t))[i], vel=.58 - .14 * i / NB, pan=.5, mat=MATS3[i % 3])
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 3, .035); a.write(path, room=(.14, 1.1), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]; x *= .8 / max(.8, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_chordpoly", exist_ok=True); print("長さ", DUR, "音", len(EV), HITS)
    if cmd == "stills": print(T.stills(NF, make_frame, "build_chordpoly/r" + ("p" if PRIME else ""), at=(.1 / DUR, 2.2 / DUR, 7 / DUR, 12 / DUR, 18 / DUR, 27 / DUR, 35.5 / DUR))); sys.exit()
    out = f"output/chordpolyrot{'prime' if PRIME else '1'}_{T.LANG}.mp4"; audio("build_chordpoly/ar.wav"); T.encode(NF, make_frame, "build_chordpoly/ar.wav", out); print(out)
