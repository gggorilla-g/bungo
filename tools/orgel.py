# orgel.py — オルゴールを作る（長尺「オルゴールを作る」の見た目と音の試し）。縦 1080×1920・60コマ
#   持ち主 12/7：「作りたいものを視聴者と共有できるモチーフがいい（あーあれね、どうやるんだろ、難しそう）」→ オルゴール「いいね」
#   いちばん大事な場面だけを先に作って、見た目と音を確かめる：まわる円筒（ドラム）のピンが、櫛の歯をはじいてカノンを鳴らす
#   しくみ：
#     ・櫛の歯は、片方を留めた金属の板。音の高さは長さの2乗に反比例するので、高い音ほど短い（歯の長さ ∝ 1/√周波数）
#     ・円筒の表面に、楽譜どおりにピンを打つ。横の位置＝どの歯（音の高さ）、まわる向きの位置＝いつ鳴るか
#     ・ピンが歯の先を持ち上げて、離した瞬間に歯がふるえて鳴る
#   python3 tools/orgel.py stills ／ all → output/orgel_test_ja.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import pleasant as P

W, H, FPS = T.W, T.H, T.FPS
PITCH = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84]; NB = len(PITCH)        # ド4〜ド6（ハ長調）
DOREMI = ["ド", "レ", "ミ", "ファ", "ソ", "ラ", "シ"]; PC = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}
CYC = 18.0; DUR = 2 * CYC; NF = int(DUR * FPS); CHL = CYC / 8; U = CHL / 2
L1 = [76, 74, 72, 71, 69, 67, 69, 71]; L2 = [72, 71, 69, 67, 65, 64, 65, 62]
TOP = [84, 79, 76, 77, 76, 72, 76, 74, 72, 69, 72, 79, 77, 81, 79, 77]
VOI = [(60, 64, 67), (62, 67, 71), (60, 64, 69), (64, 67, 71), (60, 65, 69), (60, 64, 67), (60, 65, 69), (62, 67, 71)]
NOTES = sorted(set([(round(c * CYC + k * CHL + j * CHL / 4, 4), VOI[k][(0, 1, 2, 1)[j]]) for c in range(2) for k in range(8) for j in range(4)]
                   + [(round(c * CYC + k * CHL + j * U, 4), m) for c in range(2) for k in range(8) for j, m in enumerate((L1[k], L2[k]))]
                   + [(round(CYC + j * U, 4), m) for j, m in enumerate(TOP)]))
# ---- 形 ----
XL, XR = 150.0, 930.0; DXT = (XR - XL) / NB                          # 歯と円筒の横の範囲
CYY, CR = 760.0, 210.0                                               # 円筒のまん中の高さと半径（手前の半分が見える）
TIP = CYY + CR - 6                                                   # 歯の先（円筒のいちばん手前の下）
REV = 9.0                                                            # 円筒1回転の秒（36秒で4回転）
def tooth_len(m): return 300.0 * math.sqrt(P.mtof(60) / P.mtof(m)) + 120   # 高い音ほど短い
BASE = [TIP + tooth_len(m) for m in PITCH]                           # 歯の根もと
COMBY = max(BASE) + 30
def pin_phase(t): return (t / REV) % 1.0                             # 鳴る時刻 → 円筒の上の位置（回転の割合）

BG = T.background((540, 1000))
def make_bg():
    b = BG.copy(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # 木の箱（下地）：暗い木
    box = (yy > CYY - CR - 70) & (yy < COMBY + 90) & (xx > 70) & (xx < W - 70)
    b[box] = np.array([.24, .16, .11], np.float32) * (1 + .05 * np.sin(xx[box] / 7 + np.sin(yy[box] / 90) * 2))[..., None]
    # 円筒：真ちゅう。上下の向きで明るさを変えて丸く見せる
    cyl = (np.abs(yy - CYY) < CR) & (xx > XL - 30) & (xx < XR + 30)
    n = np.clip((yy - CYY) / CR, -1, 1); lam = np.clip(.35 + .65 * np.sqrt(1 - n * n) - .35 * n, 0, 1.2)
    b[cyl] = (np.array([.62, .48, .24], np.float32) * (.35 + .75 * lam[cyl])[..., None]) + (np.exp(-((n[cyl] + .45) / .10) ** 2) * .20)[..., None]
    for xe in (XL - 30, XR + 30):                                    # 円筒のはしの板
        cv2.rectangle(b, (int(xe - 14), int(CYY - CR - 20)), (int(xe + 14), int(CYY + CR + 20)), (.40, .30, .16), -1)
    # 櫛の根もとの台（鋼の板）
    cv2.rectangle(b, (int(XL - 20), int(COMBY - 10)), (int(XR + 20), int(COMBY + 46)), (.50, .51, .54), -1)
    return b
BG2 = make_bg()
f_lab = T.fnt(30)

def tooth_state(i, t):
    """歯 i の先の横ゆれ（px）と、直前に鳴ってからの秒"""
    ls = [tt for tt, m in NOTES if m == PITCH[i] and tt <= t]
    if not ls: return 0.0, 9.0
    e = t - ls[-1]; f_vis = 7.0 + i * .5                            # 見た目のふるえ（本物は速すぎるので遅くして見せる）
    return 6.0 * math.exp(-e / .35) * math.sin(2 * math.pi * f_vis * e), e

def make_frame(fi):
    t = fi / FPS; buf = BG2.copy()
    # ピン：円筒の手前の半分に見えるもの。鳴る時刻 tt のピンは、t=tt で歯の先（いちばん下＝角度0）に来る
    for tt, m in NOTES:
        ph = -math.pi / 2 + 2 * math.pi * (tt - t) / REV                # 円筒の手前の面での角度：+π/2 が上のはし、-π/2 が下のはし（歯の先）
        if ph < -math.pi / 2 - .04 or ph > math.pi / 2: continue          # 歯を過ぎたピンと、まだ裏にあるピンは見えない
        i = PITCH.index(m); x = XL + (i + .5) * DXT; py = CYY - CR * math.sin(ph)
        cph = max(0.0, math.cos(ph)); sh = .55 + .45 * cph; r = 4 + 4 * cph ** .5     # 正面ほど明るく大きい（はしは斜めに見える）
        cv2.ellipse(buf, (int(x), int(py)), (int(r + 1), max(1, int(r * (.4 + .6 * cph)))), 0, 0, 360, (.95 * sh, .93 * sh, .88 * sh), -1, cv2.LINE_AA)
    # 歯
    for i in range(NB):
        x = XL + (i + .5) * DXT; dx, e = tooth_state(i, t); w = DXT * .62
        pts = np.array([[x - w / 2, BASE[i]], [x + w / 2, BASE[i]], [x + w / 2 * .8 + dx, TIP], [x - w / 2 * .8 + dx, TIP]], np.float32)
        c = (.74, .76, .80) if e > .4 else (.92, .88, .76)
        cv2.fillConvexPoly(buf, pts.round().astype(np.int32), c, cv2.LINE_AA)
        cv2.polylines(buf, [pts.round().astype(np.int32)], True, (.35, .36, .40), 1, cv2.LINE_AA)
        cv2.rectangle(buf, (int(x - DXT / 2), int(BASE[i])), (int(x + DXT / 2) + 1, int(COMBY)), (.52, .53, .57), -1)   # 歯の根もとから下は、切れ目のない鋼の板（低い音ほど深く切ってある）
        if e < .3: T.add_glow(buf, T.glow(18), x + dx, TIP, (255, 226, 160), .5 * math.exp(-e / .1))

    def draw(d):
        T.fit_text(d, (W / 2, 168), "オルゴールを作る", 66, 960, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 250), "まわる円筒のピンが、歯をはじく", 46, 960, (240, 232, 220, 255))
        for i in range(NB):
            x = XL + (i + .5) * DXT; e = tooth_state(i, t)[1]
            d.text((x, COMBY + 90), DOREMI[PC[PITCH[i] % 12]], font=f_lab, fill=((255, 226, 150, 255) if e < .35 else (220, 208, 192, 255)), anchor="mm")
        T.fit_text(d, (W / 2, 1760), "高い音ほど歯が短い（長さの2乗に反比例）", 32, 960, (196, 184, 166, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)

def audio(wav):
    mx = P.Mix(DUR + 3)
    for tt, m in NOTES: mx.add(tt, m, "orgel", vel=.66, pan=.2 + .6 * PITCH.index(m) / (NB - 1), human=False)
    return mx.write(wav, reverb=.08, dur=DUR)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_orgel", exist_ok=True)
    print("音", len(NOTES), "長さ", DUR)
    if cmd == "stills": print(T.stills(NF, make_frame, "build_orgel/s", at=(.02, .2, .55))); sys.exit()
    out = "output/orgel_test_ja.mp4"; audio("build_orgel/a.wav"); T.encode(NF, make_frame, "build_orgel/a.wav", out); print(out)
