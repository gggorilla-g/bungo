# chordpath.py — 回る光の玉（chordorbit／chordtri）の「ずらし」（持ち主 12/20「視聴者に飽きられないよううまくずらしを入れたい」「つくろう」）。核（カノン進行・玉・36秒後に全部そろう）は残し、軸を1つだけ変える
#   KIND=rev：円のまま、1本おきに逆回り　KIND=eight：通り道を8の字に（どの玉もまん中を通る）
#   玉の速さ・周回数・鳴るきまりは chordorbit と同じ。玉は三角形の周を一定の速さで進み、上の頂点を通るたびに鳴る
#   字幕のきまり（持ち主 12/19）：読点・倒置法・体言止め・助詞止めは使わない。文は動詞で終える
#   持ち主 12/18 のコメント対応：そろう瞬間を最後から2秒前に置く（始まりを2秒ずらす。36秒で全部が元にもどるのでループは切れない）
# 元：カノン進行を、輪を回る光る玉で鳴らす。36秒後に全部そろう（持ち主 12/16、@infinitelaws の「THEY ALIGN IN 48 SECONDS」を見せて「こういうのでいいよな」）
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
NB, CYC, K0 = int(os.environ.get("NB", "15")), float(os.environ.get("CYC", "36")), int(os.environ.get("K0", "6")); BIG = NB > 30   # CYC・K0：12/21 視聴者リクエスト「ゆっくりで百個の五角形」→ NB=100 CYC=60 K0=1   # NB=100：持ち主 12/16「これ100個でやると？」
DUR = CYC; NF = int(DUR * FPS); CHL = CYC / 8
LAPS = [K0 + i for i in range(NB)]; CX, CY = 540.0, 990.0; RAD = [440 - i * (364 if not BIG else 412) / (NB - 1) for i in range(NB)]; RB = 13 if not BIG else (8 if NB <= 50 else 5); MATS3 = ("wood", "bamboo", "hollow")
def chord_at(t): return int(math.floor(t / CHL + 1e-6)) % 8
def tones(ci): tt = K.canon_tones(ci, 50, 110); return [tt[min(len(tt) - 1, i if not BIG else i * 20 // NB)] for i in range(NB)]
def col(i):
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    v = a + (b - a) * (u / .5) if u < .5 else b + (c - b) * ((u - .5) / .5); return tuple(int(x) for x in v)
KIND = os.environ.get("KIND", "rev")
if KIND == "rev":                                                        # 12/20 持ち主「回転の向きごとに色変えたら」：時計回り＝あたたかい色、逆回り＝つめたい色
    _warm = col
    def col(i):
        if i % 2 == 0: return _warm(i)
        u = i / (NB - 1); a, b = np.array([120, 170, 245.]), np.array([150, 232, 222.]); return tuple(int(x) for x in a + (b - a) * u)
V3 = [(math.sin(a), -math.cos(a)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]   # 正三角形の頂点（上から時計回り）
def tri(s, r): s = (s % 1.0) * 3; k = int(s); u = s - k; (x0, y0), (x1, y1) = V3[k % 3], V3[(k + 1) % 3]; return r * (x0 + (x1 - x0) * u), r * (y0 + (y1 - y0) * u)
def _poly(n_, star):                                                     # 上の点から時計回りの頂点（star：外と内を交互に）
    if star: return [((1 if k % 2 == 0 else .42) * math.sin(math.pi * k / 5), -(1 if k % 2 == 0 else .42) * math.cos(math.pi * k / 5)) for k in range(10)]
    return [(0, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)][:]                 # 四角：上の辺のまん中から
POLY = {"square": _poly(4, False), "star": _poly(5, True), "penta": [(math.sin(2 * math.pi * k / 5), -math.cos(2 * math.pi * k / 5)) for k in range(5)]}   # penta：正五角形（上の頂点から時計回り）
def _along(V, s, closed_from_mid):
    P = V + [V[0]] if not closed_from_mid else V + [V[0]]
    L = [math.hypot(P[k + 1][0] - P[k][0], P[k + 1][1] - P[k][1]) for k in range(len(P) - 1)]; tot = sum(L); d = (s % 1) * tot
    for k, l in enumerate(L):
        if d <= l or k == len(L) - 1: u = d / l; return P[k][0] + (P[k + 1][0] - P[k][0]) * u, P[k][1] + (P[k + 1][1] - P[k][1]) * u
        d -= l
def path(s, r, i):
    if KIND in POLY:
        x, y = _along(POLY[KIND], s, KIND == "square"); k = .78 if KIND == "square" else 1.0; return r * k * x, r * k * y
    a = 2 * math.pi * s
    if KIND == "rev": a = a if i % 2 == 0 else -a; return r * math.sin(a), -r * math.cos(a)
    return r * .62 * math.sin(2 * a), -r * math.cos(a)                    # 8の字（上のはしから出て まん中を通る）
def pos(i, t): x, y = path(LAPS[i] * t / CYC, RAD[i], i); return CX + x, CY + y
OFF = 2.0                                                              # 動画の0秒＝しくみの2秒。そろう瞬間は動画の34秒
EV = sorted((m * CYC / LAPS[i], i) for i in range(NB) for m in range(LAPS[i]))
def make_bg():
    b = C.BG.copy() * .62; m = np.zeros((H, W), np.uint8)
    for r in (RAD if not BIG else RAD[::(2 if NB <= 50 else 5)]): cv2.polylines(m, [np.array([[(CX + path(k / 240, r, 0)[0]) * 16, (CY + path(k / 240, r, 0)[1]) * 16] for k in range(240)], np.float64).round().astype(np.int32)], True, 255, 2, cv2.LINE_AA, 4)
    cv2.line(m, (int(CX), int(CY - 26)), (int(CX), int(CY - RAD[0] - 34)), 255, 2, cv2.LINE_AA)
    mf = m.astype(np.float32) / 255; b[:] = b * (1 - (mf * .22)[..., None]) + np.array([.86, .72, .52], np.float32) * (mf * .22)[..., None]; return b
BG = make_bg(); SPR = [T.sprite(col(i), RB) for i in range(NB)]; GLB = T.glow(26 if not BIG else (15 if NB <= 50 else 9)); GLF = T.glow(60 if not BIG else (30 if NB <= 50 else 16)); LCOL = np.array([1.0, .93, .80], np.float32)
HEAD = {"rev": "1本おきに逆回りの光の玉でカノン進行を鳴らす", "eight": "8の字を回る光の玉でカノン進行を鳴らす", "square": "四角を回る光の玉でカノン進行を鳴らす", "star": "星の形を回る光の玉でカノン進行を鳴らす", "penta": "五角形を回る光の玉でカノン進行を鳴らす"}[KIND]
def make_frame(fi):
    t = (fi / FPS + OFF) % CYC; buf = BG.copy(); P = [pos(i, t) for i in range(NB)]
    lm = np.zeros((H, W), np.uint8); cv2.polylines(lm, [np.array([[x * 16, y * 16] for x, y in P], np.float64).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    lf = lm.astype(np.float32) / 255 * (.6 if not BIG else .5); buf[:] = buf * (1 - lf[..., None]) + LCOL * lf[..., None]
    for i in range(NB):
        e_ = (t % (CYC / LAPS[i])); x, y = P[i]
        if e_ < .7: T.add_glow(buf, GLF, CX, CY - RAD[i], col(i), (.34 if not BIG else .22) * math.exp(-e_ / .2))           # 線を通った場所が光る
        T.add_glow(buf, GLB, x, y, col(i), .42 + .5 * math.exp(-e_ / .25)); T.blit(buf, SPR[i], x, y)
    def draw(d):
        INK = (246, 238, 226, 255); left = CYC - t
        T.fit_text(d, (W / 2, 168), T.tr(HEAD, "Pachelbel's Canon, on light orbits"), 60, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr(f"{CYC:g}秒後に全部そろう", f"They all align in {CYC:g} seconds"), 66, 980, INK)
        if t < 1.3: s = T.tr("そろった", "Aligned"); c = (255, 226, 150, 255)
        else: s = T.tr(f"あと {math.ceil(left)}秒でそろう", f"Aligning in {math.ceil(left)}s"); c = (232, 224, 210, 255)
        d.text((W / 2, 350), s, font=T.fnt(46), fill=c, anchor="mm")
        names = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]; ci = chord_at(t)
        d.text((W / 2, 1530), T.tr(f"いま {names[ci]} の和音が鳴っている", f"Now: {names[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        T.fit_text(d, (W / 2, 1790), T.tr(f"外の玉は {K0}周して内の玉は {K0 + NB - 1}周する。{CYC:g}秒でどの玉もちょうど元にもどる", f"From the outside: {K0}, {K0 + 1} … {K0 + NB - 1} laps in exactly {CYC:g} s"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
def audio(path):
    a = T.Audio(DUR + 3, mat="wood", max_same=8, window=.012)
    for (t, i) in EV: a.note(t, tones(chord_at(t))[i], vel=(.6 + .2 * (1 - i / NB)) * (1 if not BIG else .38 * math.sqrt(40 / NB)), pan=.5, mat=MATS3[i % 3])
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 3, .035)
    a.write(path, room=(.14, 1.1), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]
    x = np.roll(x, -int(OFF * T.SR), 0)                                  # 動画の0秒＝しくみの2秒
    x *= .8 / max(.8, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = f"build_chordpath_{KIND}{NB if NB != 15 else ''}"; os.makedirs(BD, exist_ok=True)
    print("長さ", DUR, "音", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.3 / DUR, .28, .44, .62, .86, (CYC - 1.7) / DUR))); sys.exit()
    out = f"output/chordpath_{KIND}{NB if NB != 15 else ''}_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
