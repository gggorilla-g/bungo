# fate.py — どの道を選んでも、行き着く先は同じ？ 放物線の鏡と玉（縦のショート 1080×1920・60コマ・ループ）
#   持ち主 12/7：参考の画面録画（放物線の鏡に平行な線が当たって、全部が1点に集まる。「選んだ道」と「ほかの道」）を見て「これループも含めいいです」
#   参考からまねるのは「しくみ」と「語り口」だけ。絵・字・音はこちらで作る（暗い木の地、つや消し、カノン進行の音）
#   しくみ：下の線から玉をまっすぐ上へ。放物線の鏡ではね返ると、どの玉も焦点へ向かう。下の線から焦点までの道のりは、どこから出ても同じ
#     （放物線の「焦点までの距離＝準線までの距離」）。だから全部が同時に焦点に着く。焦点には小さな丸い鏡があり、玉は来た道をそのまま戻る。
#     下の線で床にはね返って、また上へ。まさつなし、重力なし（光と同じ動き）で、いつまでもくり返す
#   流れ：1個（あなたの道）→ 2個（ほかの道も）→ 8個 → 32個（2往復）→ 1個にもどる（ループ）
#   python3 tools/fate.py stills ／ all → output/fate1_ja.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
CX, YA, FOC, M, YB = 540.0, 560.0, 230.0, 440.0, 1420.0     # 鏡のてっぺん、焦点距離、鏡の半幅、下の線
FY = YA + FOC; RR = 20.0                                     # 焦点と、小さな丸い鏡の半径
V = 700.0                                                    # 玉の速さ（px/秒）
LF = (YB - YA) + FOC - RR                                    # 下の線から小さな鏡までの道のり（どこから出ても同じ）
CYC = 2 * LF / V                                             # 1往復
STAGE = [[-250], [-250, 330], [-250, 330, -330, 250, -150, 150, -60, 60], None, None, [-250]]
STAGE[3] = STAGE[2] + [float(round(v)) for v in np.linspace(-430, 430, 24) if all(abs(v - w) > 14 for w in STAGE[2])]
STAGE[4] = STAGE[3]
NS = len(STAGE); DUR = NS * CYC; NF = int(round(DUR * FPS))
def yh(d): return YA + d * d / (4 * FOC)                     # 鏡の高さ（画面の y）

def path(d):
    """玉 d の1往復の折れ線（点の列）と、各点までの道のり"""
    p0 = np.array([CX + d, YB]); p1 = np.array([CX + d, yh(d)]); f = np.array([CX, FY]); u = (p1 - f) / np.linalg.norm(p1 - f); p2 = f + u * RR
    pts = [p0, p1, p2, p1, p0]; s = [0.0]
    for a, b in zip(pts[:-1], pts[1:]): s.append(s[-1] + float(np.linalg.norm(b - a)))
    return np.array(pts), np.array(s)
def at(d, u):
    """1往復のうち道のり u の位置"""
    pts, s = path(d); u = min(max(u, 0), s[-1]); i = min(int(np.searchsorted(s, u, side="right")) - 1, len(pts) - 2)
    k = (u - s[i]) / max(1e-9, s[i + 1] - s[i]); return pts[i] + (pts[i + 1] - pts[i]) * k, pts, s, i

COL0 = (246, 196, 120); COL1 = (150, 196, 230); COLS = (226, 214, 196)
def col(si, d):
    if d == -250: return COL0
    if d == 330 and si <= 2: return COL1
    return COLS
SPR = {c: T.sprite(c, 15) for c in (COL0, COL1, COLS)}; SPR_S = {c: T.sprite(c, 10) for c in (COL0, COL1, COLS)}; GL = T.glow(26); GLF = T.glow(60)
BG = T.background((CX, 900))

def draw_mirror(buf):
    m = np.zeros((H, W), np.uint8); xs = np.linspace(-M, M, 200); pts = np.stack([CX + xs, yh(xs)], 1) * 8
    cv2.polylines(m, [pts.round().astype(np.int32)], False, 255, 7 * 8, cv2.LINE_AA, 3)
    f = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.0)
    wood = np.array([.50, .35, .23], np.float32); buf[:] = buf * (1 - f[..., None]) + wood * f[..., None]
    m2 = np.zeros((H, W), np.uint8); cv2.polylines(m2, [(pts + [0, 3 * 8]).round().astype(np.int32)], False, 255, 2 * 8, cv2.LINE_AA, 3)   # 下の面（鏡の面）：つや消しの明るい線
    g2 = cv2.GaussianBlur(m2.astype(np.float32) / 255, (0, 0), 1.0) * .7; buf[:] = buf * (1 - g2[..., None]) + np.array([.92, .84, .70], np.float32) * g2[..., None]
    # 下の線（床）
    cv2.line(buf, (60, int(YB + 16)), (W - 60, int(YB + 16)), (.50, .38, .27), 3, cv2.LINE_AA)
    # 焦点の小さな丸い鏡
    cv2.circle(buf, (int(CX), int(FY)), int(RR), (.80, .66, .46), 2, cv2.LINE_AA)

def make_frame(fi):
    t = fi / FPS; si = min(int(t // CYC), NS - 1); tc = t - si * CYC; u = tc * V; buf = BG.copy(); draw_mirror(buf)
    ds = STAGE[si]; prev = STAGE[si - 1] if si > 0 else STAGE[-1]
    # 通った道（この往復のぶん）
    tr = np.zeros((H, W), np.uint8)
    for d in ds:
        p, pts, s, i = at(d, u); poly = np.vstack([pts[:i + 1], p[None]]) * 8
        cv2.polylines(tr, [poly.round().astype(np.int32)], False, 255 if d == -250 else 150, 2 * 8 // 2, cv2.LINE_AA, 3)
    tf = cv2.GaussianBlur(tr.astype(np.float32) / 255, (0, 0), .8) * .55; buf[:] = buf * (1 - tf[..., None]) + np.array([.95, .88, .74], np.float32) * tf[..., None]
    # 焦点に着いた瞬間：光る
    ef = abs(u - LF) / V
    if ef < .5: T.add_glow(buf, GLF, CX, FY, (255, 226, 160), .55 * math.exp(-ef / .12) * min(1, len(ds) / 4 + .4))
    for d in ds:
        p, pts, s, i = at(d, u); fade = 1.0
        if d not in prev: fade = T.sstep(0, .35, tc)                 # 新しく入る玉は、下の線でふわっと出る
        c = col(si, d); sp = SPR[c] if len(ds) <= 8 else SPR_S[c]
        eh = min(abs(u - s[1]), abs(u - s[3])) / V
        if eh < .3: T.add_glow(buf, GL, p[0], p[1], c, .45 * math.exp(-eh / .08))
        T.blit(buf, sp, p[0], p[1], al=fade)
    gone = [d for d in prev if d not in ds]                          # 消える玉：下の線で、ふわっと消える
    for d in gone:
        a = 1 - T.sstep(0, .35, tc)
        if a > 0: T.blit(buf, SPR_S[COLS], CX + d, YB, al=a)

    def draw(d):
        INK = (246, 238, 226, 255); AC = (255, 214, 128, 255)
        if si <= 1 or si == NS - 1: l1, l2 = "あなたが選んだ道と、ほかの道。", "行き着く先は？"
        else: l1, l2 = "どの道を選んでも、", "行き着く先は同じ？"
        T.fit_text(d, (W / 2, 168), l1, 60, 960, AC); T.fit_text(d, (W / 2, 250), l2, 66, 960, INK)
        if si <= 1 or si == NS - 1:
            d.text((CX - 250, YB + 64), "あなたの道", font=T.fnt(34), fill=(255, 214, 140, 255), anchor="mm")
            if si == 1: d.text((CX + 330, YB + 64), "ほかの道", font=T.fnt(34), fill=(170, 206, 236, int(255 * T.sstep(0, .4, tc))), anchor="mm")
        cap, sub = None, None
        if si == 1 and u > LF - 20: cap = "同じ点に、同じ時間で着く"
        elif si in (3, 4) and u > LF - 20: cap, sub = f"{len(ds)}本の道。着くのは全部、同じ点・同じ瞬間", "下の線から焦点までの道のりが、どこから出ても同じだから"
        if cap:
            a = int(255 * min(1, (u - LF + 20) / 120)); T.fit_text(d, (W / 2, 1600), cap, 50, 960, (255, 226, 150, a))
            if sub: T.fit_text(d, (W / 2, 1676), sub, 32, 960, (220, 208, 190, a), bold=False)
        T.fit_text(d, (W / 2, 1800), "放物線の鏡。まっすぐ入った玉は、はね返ると全部が焦点へ向かう", 30, 960, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)

def audio(path):
    a = T.Audio(DUR + 1, mat="wood", max_same=6, window=.012)
    for si in range(NS):
        t0 = si * CYC; ds = STAGE[si]; tt = K.canon_tones(si % 8, 52, 100); g = 1 / math.sqrt(max(1, len(ds) / 3))
        for d in ds:
            pts, s = path(d)
            k = int((d + M) / (2 * M) * (len(tt) - 1)); m = tt[k]
            a.note(t0 + s[1] / V, m, vel=.55 * g, pan=.5 + .4 * d / M, mat="bamboo")          # 鏡に当たる（行き）
            a.note(t0 + s[3] / V, m, vel=.40 * g, pan=.5 + .4 * d / M, mat="bamboo")          # 鏡に当たる（帰り）
        for m in K.CANON[si % 8]: a.note(t0 + LF / V, m + 12, vel=.55, pan=.5, mat="hollow")   # 焦点にそろって着く：和音
        a.note(t0 + 1e-3, K.CANON[si % 8][0] - 12, vel=.5, pan=.5, mat="wood")                  # 下の線（床）
    return a.write(path, room=(.05, .7))

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_fate", exist_ok=True)
    print("1往復", round(CYC, 2), "秒 全体", round(DUR, 1), "秒 玉", [len(s) for s in STAGE])
    if cmd == "stills": print(T.stills(NF, make_frame, "build_fate/s", at=(.3 / DUR, (CYC * .45) / DUR, (CYC * 1.5) / DUR, (CYC * 2.47) / DUR, (CYC * 3.5) / DUR, (CYC * 4.8) / DUR))); sys.exit()
    out = "output/fate1_ja.mp4"; audio("build_fate/a.wav"); T.encode(NF, make_frame, "build_fate/a.wav", out); print(out)
