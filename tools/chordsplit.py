# chordsplit.py — 1つの光る玉が、はねるたびに2つに分かれていく（持ち主 12/22「増えるのはいい」「うじゃうじゃがしんどい」「すっきりする物理現象と相性いい」→ 左右対称にきれいに並ぶ案に「はい」）
#   元ネタの型：海外の「Multiplying balls (Every bounce = 2 balls)」260万・77万・59万回…（同じチャンネルで続けて当たる）。うちはカノン進行と「全部そろう」をのせる
#   きまり：
#     ・玉は着地の瞬間に2つに分かれる（分かれるのは和音の切れ目だけ）。2つは左右にまったく同じ距離だけ飛ぶ。飛ぶ距離は分かれるたびに半分 → いつも等間隔に並ぶ
#     ・分かれた玉は体積が半分（半径は 2 の 3乗根 分の1）。はねる周期は半分、高さは 4分の1（同じ重力で落ちるので高さは周期の2乗に比例）
#     ・1→2→4→8→16個。はねる刻みが倍ずつ細かくなる（カノンで音符が 四分→八分→十六分 と細かくなるのと同じ向き）。はねる高さは小さくなり、最後は16個が一列にそろって止まる
#     ・どの世代も、和音の切れ目には全部の玉が同時に着地する
#     ・音：着地した玉の音を鳴らす。その時の和音の音から、左の玉ほど低く。小さい玉の世代ほど高い音域
#     ・玉の通った跡を細くうすく残す（分かれた跡が二分木になる）
#   キャプションは共通ルール（読点・体言止め・助詞止め・倒置・擬人化なし）。英語のあしらいつき（enaccent）
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import enaccent as EA

W, H, FPS = T.W, T.H, T.FPS
CYC = 18.0; CHL = CYC / 8; P0 = CHL; INTRO = P0 / 2; OUTRO = 2.6
DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
FY, CX, R0, H0 = 1400, W / 2, 64.0, 820.0; GR = 8 * H0 / P0 ** 2
SPAN = 960.0                                                           # 16個が並ぶ幅（両端の玉の中心から中心まで＋1間隔）
# 世代 g：玉 2^g 個、周期 P0/2^g、何回はねるか（和音いくつ分か）
NBOUNCE = [2, 4, 8, 8, 16]                                             # 和音 2・2・2・1・1 つ分
S = [INTRO]
for g, n in enumerate(NBOUNCE): S.append(S[-1] + n * P0 / 2 ** g)
assert abs(S[-1] - (INTRO + CYC)) < 1e-9
NG = len(NBOUNCE)
def per(g): return P0 / 2 ** g
def hgt(g): return H0 / 4 ** g
def rad(g): return R0 / 2 ** (g / 3)
def dx(g): return SPAN / 2 ** (g + 1)                                  # 世代 g に分かれるときに左右へ飛ぶ距離（g≥1）
def xpos(g, j):
    x = CX
    for k in range(1, g + 1): b = (j >> (g - k)) & 1; x += dx(k) * (1 if b else -1)
    return x
# ↑ 世代 k で飛ぶ距離 = dx(k)：最後（g=4）の間隔が SPAN/16 になる
def col(x):                                                            # 位置の色：左＝桃 → 橙 → 右＝黄（やわらかい色）
    u = float(np.clip((x - (CX - SPAN / 2)) / SPAN, 0, 1)); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
def gen_at(t): return max(0, min(NG - 1, int(np.searchsorted(S, t, "right")) - 1))
def ball_state(g, j, t):
    """世代 g の玉 j の (x, 床からの高さ, 着地からの秒)。分かれた直後の1回目のはねで親の位置から自分の位置へ動く"""
    P = per(g); xs = xpos(g, j)
    if t < INTRO: return CX, H0 * (1 - (t / INTRO) ** 2) if g == 0 else 0, 9.0     # 最初は上から落ちてくる
    if g == NG - 1 and t >= S[-1]: return xs, 0.0, t - S[-1]                       # 最後は止まる
    u = (t - S[g]) / P; k = int(u); f = u - k
    if g >= 1 and k == 0: xp = xpos(g - 1, j >> 1); x = xp + (xs - xp) * f
    else: x = xs
    return x, 4 * hgt(g) * f * (1 - f), f * P
# 着地の出来事（時刻, 世代）
EV = [(INTRO, 0)] + [(S[g] + k * per(g), g) for g in range(NG) for k in range(1, NBOUNCE[g] + 1)]
TE = np.array(sorted(t for t, _ in EV))
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO - 1e-6 else 0
def pitches(ci, g):
    """世代 g の玉それぞれの音（左ほど低い）。音域は世代ごとに上がる。玉が多いときは同じ音を2つで受け持つ"""
    pool = K.canon_tones(ci, 48 + 5 * g, 48 + 5 * g + 23); n = 2 ** g
    return [pool[min(len(pool) - 1, (j * len(pool)) // n)] for j in range(n)]

BG = T.background(); GLS = T.glow(18); GLB = T.glow(40)
# 通った跡（分かれたときの弧）：前もって点を出しておく
ARCS = []
for g in range(1, NG):
    P = per(g)
    for j in range(2 ** g):
        ts = np.linspace(S[g], S[g] + P, 40); pts = []
        for t in ts:
            x, y, _ = ball_state(g, j, min(t, S[g] + P - 1e-6)); pts.append((x, FY - rad(g) - y))
        ARCS.append((S[g], P, np.array(pts, np.float32)))
TRC = np.array([.95, .86, .70], np.float32)
NAMES = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); g = gen_at(t); ci = chord_at(t)
    # 床
    cv2.line(buf, (int(CX - SPAN / 2 - 40), FY), (int(CX + SPAN / 2 + 40), FY), (.30, .28, .26), 1, cv2.LINE_AA)
    # 通った跡（二分木）。いま通っている弧は通ったところまで
    lm = np.zeros((H, W), np.uint8)
    for (t0, P, pts) in ARCS:
        if t <= t0: continue
        m = len(pts) if t >= t0 + P else max(2, int(len(pts) * (t - t0) / P))
        cv2.polylines(lm, [(pts[:m] * 16).round().astype(np.int32)], False, 255, 1, cv2.LINE_AA, 4)
    lf = (lm.astype(np.float32) / 255 * .22)[..., None]; buf[:] = buf * (1 - lf) + TRC * lf
    # 玉（バッハの譜面の動画と同じ光る玉：やわらかい色の玉に白い芯、まわりに二重の光）
    for j in range(2 ** g):
        x, y, e_ = ball_state(g, j, t); r = rad(g)
        k = 1 - .16 * math.exp(-e_ / .05) * (r / R0) if e_ < .25 and t >= INTRO else 1.0   # 着地の瞬間に少しつぶれる
        cy = FY - r * k - y; c_ = col(x)
        T.add_glow(buf, GLB, x, cy, c_, .42 * (r / R0) ** .5); T.add_glow(buf, GLS, x, cy, c_, .8 * (r / R0) ** .5)
        rx, ry = r / math.sqrt(k), r * k
        cv2.ellipse(buf, (int(x * 16), int(cy * 16)), (int(rx * 16), int(ry * 16)), 0, 0, 360, tuple(min(1, v / 255 * .45 + .6) for v in c_), -1, cv2.LINE_AA, 4)
        cv2.ellipse(buf, (int((x - rx * .2) * 16), int((cy - ry * .2) * 16)), (int(rx * .55 * 16), int(ry * .55 * 16)), 0, 0, 360, (1, 1, .97), -1, cv2.LINE_AA, 4)
    n = 2 ** g
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("光る玉がはねるたびに2つに分かれる", "Every bounce splits the ball in two"), 64, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("カノン進行の18秒で何個になる？", "How many after 18 seconds of Pachelbel's Canon?"), 60, 980, INK)
        d.text((W / 2, 330), T.tr(f"玉の数 {n}", f"Balls {n}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        # 和音の列（いまの和音だけ明るく）
        xs0 = CX - 3.5 * 112
        for q, nm in enumerate(NAMES):
            on = t >= INTRO and q == ci and t < S[-1]
            d.text((xs0 + q * 112, FY + 86), nm, font=T.fnt(44 if on else 36, on), fill=(255, 214, 128, 255) if on else (150, 140, 128, 255), anchor="mm")
        if t >= S[-1] - .1:
            a = int(255 * min(1, (t - S[-1] + .1) / .25)); T.fit_text(d, (W / 2, 1640), T.tr("18秒で16個になって一列にそろった", "16 balls in one neat row after 18 s"), 54, 980, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), T.tr("分かれた玉は体積が半分 はねる高さは4分の1", "Each split: half the volume, a quarter of the height"), 36, 980, (200, 190, 176, 255), bold=False)
        if T.LANG == "ja":
            tc = t - INTRO; pulse = math.exp(-((tc % CHL) if tc >= 0 else 9) / .35)
            EA.draw(d, W, "PACHELBEL  CANON  IN  D", "ONE BALL  /  SIXTEEN IN A ROW", f"{n:2d} BALL{'S' if n > 1 else ''}  /  {NAMES[ci] if t < S[-1] else 'D'}  /  18 SEC",
                    prog=min(1.0, max(0.0, (t - INTRO) / CYC)), chord_pulse=pulse, jolt=(t - S[-1]) if t >= S[-1] else None, ymid=410)
    out = T.to_frame(buf, draw, grain=fi); gg = min(T.sstep(0, .25, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if gg >= .999 else (out.astype(np.float32) * gg).astype(np.uint8)

K.MATERIALS["glassdry"] = dict(K.MATERIALS["glass"], taumax=.32, L=1.1, tc=.07)
def audio(path):
    a = T.Audio(DUR, mat="glassdry", max_same=8, window=.012)
    for (t, g) in EV:
        ci = chord_at(t + 1e-4) if t < S[-1] - 1e-6 else 0                # 最後の着地は次の周の頭（D）の音
        ps = pitches(ci, g); n = len(ps)
        for j, m in enumerate(ps):
            a.note(t, m, vel=(.95 if g == 0 else .9 / n ** .5 + .15), pan=.15 + .7 * (j + .5) / n)
    chs = K.CANON
    under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in chs], CHL, DUR + .5, .016)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[: int(T.SR * DUR)]
    return a.write(path, room=(.03, .25), under=under)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordsplit"; os.makedirs(BD, exist_ok=True)
    print("長さ", round(DUR, 2), "着地", len(EV), "世代の境", [round(s, 2) for s in S])
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.02, (S[1] + .5) / DUR, (S[3] + .3) / DUR, (S[4] + .2) / DUR, (S[-1] + .8) / DUR))); sys.exit()
    out = f"output/chordsplit_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
