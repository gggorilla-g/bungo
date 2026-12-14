# hexsplit.py — 六角形の中で三角形がはねる。全部そろって六角形が埋まるたびに、どの三角形も4つに割れる（6 → 24 → 96 → 384）。縦のショート・ループ
#   持ち主 12/15：海外ショート（kinetickle「Every time it fills, it splits」、六角形の中で6つの三角形がはねる）の画面録画を見せて「これ作って」
#   仕組みはうちの型に置きかえた：どの三角形も、六角形の中心から自分の位置へ向かう向きに、まっすぐ往復するだけ（すり鉢の玉と同じ）。
#     三角形 i は T 秒のあいだに n_i 回、自分の場所（家）にもどる。n_i はどれも整数なので、T 秒ごとに全部そろって六角形が埋まる → 4つに割れて次の世代
#     家にもどる（当たる）たびに、カノン進行の和音の音が鳴る。色はつや消し、光はひかえめ（持ち主の決まり）
#   最後の世代（384個）が埋まったら、割れ目の線が消えて6個にもどり、最初の絵につながる（ループ）
#   python3 tools/hexsplit.py stills ／ all（LANG_OUT=en で英語）→ output/hexsplit1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
CX, CY, RH = 540.0, 1010.0, 470.0
HEXV = np.array([[CX + RH * math.cos(math.radians(-90 + 60 * k)), CY + RH * math.sin(math.radians(-90 + 60 * k))] for k in range(6)])
TG = 8.0; SPL = 1.2; NG = 4                                            # 1世代の長さ（秒）、埋まってから割れるまで、世代の数
GEN_T0 = [g * (TG + SPL) for g in range(NG)]; MERGE = 1.4; DUR = NG * (TG + SPL) + MERGE - SPL
NF = int(round(DUR * FPS)); DUR = NF / FPS
COLS = [np.array(c, np.float32) / 255 for c in [(132, 176, 132), (112, 134, 182), (214, 168, 104), (196, 120, 136)]]   # つや消しの緑・青・黄土・薔薇
AMP = [.95, .85, .75, .65]
def split4(tri):
    a, b, c = tri; ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
    return [np.array([a, ab, ca]), np.array([ab, b, bc]), np.array([ca, bc, c]), np.array([ab, bc, ca])]
GENS = [[np.array([[CX, CY], HEXV[k], HEXV[(k + 1) % 6]]) for k in range(6)]]
for g in range(1, NG): GENS.append([s for tri in GENS[-1] for s in split4(tri)])
rng = np.random.default_rng(12)
NS = []                                                                # 各三角形が1世代で家にもどる回数
for g, P in enumerate(GENS):
    base = [list(range(3, 9)), list(range(2, 8)), list(range(1, 5)), list(range(1, 4))][g]
    NS.append(np.array([base[k % len(base)] for k in rng.permutation(len(P))]))
DIRS = []
for P in GENS:
    D = []
    for tri in P: c = tri.mean(0) - [CX, CY]; D.append(c / (np.linalg.norm(c) + 1e-9))
    DIRS.append(np.array(D))

def disp(g, i, u):
    """世代 g の三角形 i の、家からの距離（u は世代の中の時刻 0..TG）。家に当たってはね返る形（|sin|）"""
    return AMP[g] * RH * abs(math.sin(math.pi * NS[g][i] * u / TG))

def state(t):
    """(世代, 世代の中の時刻, 'move'|'split'|'merge', 進み 0..1)"""
    for g in range(NG):
        t0 = GEN_T0[g]
        if t < t0 + TG: return g, t - t0, "move", 0.0
        if g < NG - 1 and t < t0 + TG + SPL: return g, TG, "split", (t - t0 - TG) / SPL
    return NG - 1, TG, "merge", min(1.0, (t - GEN_T0[-1] - TG) / MERGE)

MASK = np.zeros((H, W), np.uint8); cv2.fillPoly(MASK, [(HEXV * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); MASKF = MASK.astype(np.float32)[..., None] / 255
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b = np.zeros((H, W, 3), np.float32) + np.array([.045, .045, .055], np.float32)
    b += (np.exp(-(((xx - CX) / 700) ** 2 + ((yy - CY) / 760) ** 2)) * .05)[..., None]
    return b
BG = make_bg(); INNER = np.array([.075, .072, .085], np.float32)

def fill_tris(img, tris, col, alpha=1.0, edge=None):
    lay = np.zeros((H, W), np.uint8)
    cv2.fillPoly(lay, [(t * 16).round().astype(np.int32) for t in tris], 255, cv2.LINE_AA, 4)
    a = lay.astype(np.float32)[..., None] / 255 * alpha; img[:] = img * (1 - a) + col * a
    if edge is not None: cv2.polylines(img, [(t * 16).round().astype(np.int32) for t in tris], True, tuple(float(x) for x in edge), 2, cv2.LINE_AA, 4)

def frame_img(t):
    g, u, mode, pr = state(t); P = GENS[g]; img = BG.copy()
    inner = img * (1 - MASKF) + INNER * MASKF; img[:] = inner
    col = COLS[g]; edge = col * .55
    hexlay = np.zeros((H, W, 3), np.float32) + INNER
    if mode == "move":
        for k, a in ((4, .10), (3, .16), (2, .24), (1, .36)):               # 残像（ひかえめ）
            uu = max(0.0, u - k * .035)
            tris = [P[i] + DIRS[g][i] * disp(g, i, uu) for i in range(len(P))]; fill_tris(hexlay, tris, col * .8, a)
        tris = [P[i] + DIRS[g][i] * disp(g, i, u) for i in range(len(P))]; fill_tris(hexlay, tris, col, 1.0, edge)
    elif mode == "split":                                              # 埋まった → 割れ目の線が走って、次の色へ
        fill_tris(hexlay, P, col * (1 + .10 * math.exp(-pr * 6)), 1.0, edge)
        Q = GENS[g + 1]; k = min(1.0, pr / .6); nxt = COLS[g + 1]
        if pr > .55: fill_tris(hexlay, Q, col + (nxt - col) * min(1, (pr - .55) / .45), 1.0, None)
        lines = np.zeros((H, W), np.uint8)
        for tri in P:
            a, b, c = tri; ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
            for p0, p1 in ((ab, bc), (bc, ca), (ca, ab)):
                q = p0 + (p1 - p0) * k; cv2.line(lines, tuple((p0 * 16).astype(int)), tuple((q * 16).astype(int)), 255, 2, cv2.LINE_AA, 4)
        lf = lines.astype(np.float32)[..., None] / 255; hexlay[:] = hexlay * (1 - lf * .7) + (COLS[g + 1] * .45) * lf * .7
    else:                                                              # 最後：線が消えて、最初の6個にもどる
        fill_tris(hexlay, P, col + (COLS[0] - col) * pr, 1.0, None)
        lines = np.zeros((H, W), np.uint8)
        cv2.polylines(lines, [(t_ * 16).round().astype(np.int32) for t_ in P], True, 255, 2, cv2.LINE_AA, 4)
        lf = lines.astype(np.float32)[..., None] / 255 * (1 - pr); hexlay[:] = hexlay * (1 - lf * .6) + (col * .55) * lf * .6
        cv2.polylines(hexlay, [(t_ * 16).round().astype(np.int32) for t_ in GENS[0]], True, tuple(float(x) for x in COLS[0] * .55 * pr), 2, cv2.LINE_AA, 4)
    img[:] = img * (1 - MASKF) + hexlay * MASKF
    cv2.polylines(img, [(HEXV * 16).astype(np.int32)], True, (.70, .60, .42), 5, cv2.LINE_AA, 4)   # 真鍮の枠
    return np.clip(img, 0, 1), g, mode

def make_frame(fi):
    t = (fi % NF) / FPS; img, g, mode = frame_img(t)
    n = len(GENS[g]) if mode != "merge" else len(GENS[-1]); total = len(GENS[-1])
    def draw(d):
        T.fit_text(d, (W / 2, 170), T.tr("カノン進行｜六角形が埋まるたび", "Canon progression | Every time it fills,"), 58, 980, (232, 214, 170, 255))
        T.fit_text(d, (W / 2, 250), T.tr("三角形は4つに割れる", "every triangle splits in four"), 64, 980, (244, 238, 226, 255))
        T.fit_text(d, (W / 2, 1600), T.tr(f"{n:,}個 ／ {total:,}個", f"{n:,} of {total:,}"), 60, 900, (240, 226, 190, 255))
        T.fit_text(d, (W / 2, 1720), T.tr("どの三角形も、中心からまっすぐ往復するだけ", "Each triangle only moves straight in and out"), 34, 980, (190, 180, 165, 255), bold=False)
    return T.to_frame(img, draw, grain=fi)

def events():
    ev = []
    for g in range(NG):
        t0 = GEN_T0[g]; P = GENS[g]
        for i in range(len(P)):
            for k in range(1, NS[g][i] + 1): ev.append((t0 + k * TG / NS[g][i], g, i))
    return sorted(ev)
def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=4, window=.02)
    for (t, g, i) in events():
        if t > DUR - .05: continue
        ci = int(t // 2.0) % 8; tn = [m - 2 for m in K.canon_tones(ci, 50, 98)]
        r = np.linalg.norm(GENS[g][i].mean(0) - [CX, CY]) / RH                 # 内側ほど低い音
        m = tn[min(len(tn) - 1, int(r * (len(tn) - 1) * .999))]
        a.note(t, m, vel=(.75 if g == 0 else .55 - .08 * g), pan=.5 + .4 * DIRS[g][i][0], mat=("bamboo", "wood", "hollow", "wood")[g])
    under = K.pad([(r + 10, r + 22, f5 + 10) for (r, t3, f5) in K.CANON], 2.0, DUR + .5, .03)[: int(T.SR * DUR)]
    a.write(path, room=(.14, 1.1), under=under); return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_hexsplit", exist_ok=True)
    print("長さ", round(DUR, 2), "個数", [len(P) for P in GENS], "当たり", len(events()))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_hexsplit/s", at=(.01, 3 / DUR, 7.9 / DUR, 8.7 / DUR, 13 / DUR, 22 / DUR, 31 / DUR, (DUR - .6) / DUR))); sys.exit()
    out = f"output/hexsplit1_{T.LANG}.mp4"; audio("build_hexsplit/a.wav"); T.encode(NF, make_frame, "build_hexsplit/a.wav", out); print(out)
