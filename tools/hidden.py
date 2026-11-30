# hidden.py — はねる玉の床に、絵がかくれている。全部見つけられる？（縦のショート）
#   持ち主 11/30：thel.ab67 のリール（振り子がたくさん並び、ある瞬間だけ一部がそろって光り、絵が浮かぶ。「CAN YOU SPOT EVERY PICTURE?」）の録画
#   まねたのは仕組みだけ（1周の間にゆれる回数が整数 → 1/q 周の瞬間には「回数が q の倍数」の玉だけがそろう）。絵・色・音・見せ方は自前（うねる床の玉）
#   決まり：16×16 の玉。1周（T 秒）の間にはねる回数 n を玉ごとに決める
#     音符の玉 → 5 の倍数、星の玉 → 3 の倍数、ハートの玉 → 2 の倍数（2つの絵にまたがる玉は、かけ算）。どの絵でもない玉 → 11, 13, 17 … など
#     → T/5 で音符、T/3 で星、T/2 でハートの玉だけが同時に着地して光る。T で全部そろう
#   着地した玉だけが光る（持ち主 11/30「接地した玉だけ光らせる」と同じ）。下に「床に着いている玉の割合」のグラフ
#   python3 tools/hidden.py stills ／ all（LANG_OUT=en で英語）→ output/hidden1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
NG = 16; TP = 30.0; INTRO, OUTRO = 1.0, 2.6; DUR = INTRO + TP + OUTRO; NF = int(DUR * FPS)

def bitmap(draw_fn):
    im = Image.new("L", (NG * 8, NG * 8), 0); d = ImageDraw.Draw(im); draw_fn(d, NG * 8)
    return np.array(im.resize((NG, NG), Image.BOX)) > 110
def heart(d, s):
    d.ellipse([s * .12, s * .16, s * .52, s * .56], fill=255); d.ellipse([s * .48, s * .16, s * .88, s * .56], fill=255); d.polygon([(s * .14, s * .44), (s * .86, s * .44), (s * .5, s * .88)], fill=255)
def star(d, s):
    c = s / 2; pts = [(c + s * (.44 if k % 2 == 0 else .19) * math.cos(-math.pi / 2 + k * math.pi / 5), c + s * (.44 if k % 2 == 0 else .19) * math.sin(-math.pi / 2 + k * math.pi / 5) + s * .03) for k in range(10)]; d.polygon(pts, fill=255)
def note(d, s):
    d.ellipse([s * .14, s * .62, s * .44, s * .86], fill=255); d.ellipse([s * .52, s * .54, s * .82, s * .78], fill=255)
    d.rectangle([s * .36, s * .14, s * .44, s * .74], fill=255); d.rectangle([s * .74, s * .08, s * .82, s * .66], fill=255); d.polygon([(s * .36, s * .14), (s * .82, s * .06), (s * .82, s * .22), (s * .36, s * .30)], fill=255)
def moon(d, s):
    d.ellipse([s * .14, s * .12, s * .86, s * .84], fill=255); d.ellipse([s * .36, s * .02, s * 1.04, s * .72], fill=0)
PICS = [(5, "音符", "Note", bitmap(note)), (3, "星", "Star", bitmap(star)), (2, "ハート", "Heart", bitmap(heart))]   # 7（月）は、ほかの絵と重なる玉の回数が大きくなりすぎるのでやめた
rng = np.random.default_rng(7)
POW = {2: [8, 16, 32], 3: [9, 27], 5: [25]}; BACK = [7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 49]
N = np.zeros((NG, NG), int)
for i in range(NG):
    for j in range(NG):
        qs = [q for q, _, _, bm in PICS if bm[i, j]]
        if not qs: N[i, j] = rng.choice(BACK)
        elif len(qs) == 1: N[i, j] = rng.choice(POW[qs[0]])
        else: pr = int(np.prod(qs)); N[i, j] = pr * (2 if pr < 10 and 2 in qs else 4 if pr < 10 else 1) if pr < 10 else pr   # 2つ以上の絵の玉は、かけ算（6→12、10→20、15→15、30→30）
for q, _, _, bm in PICS:   # たしかめ：T/q の瞬間にそろう玉 ＝ その絵の玉（ほかの絵の玉と重なる分は、かけ算でそろう）
    pass
PER = TP / N; HB = 70.0 * (PER / PER.max()) ** .45 * 2.2   # はねる高さ（px）。速い玉ほど低い（ゆるめ）
GX, GY, SP = W / 2 - (NG - 1) * 29, 560, 58

def height(i, j, t):
    if t < INTRO: tau = (INTRO - t) / INTRO; return 260 * tau * tau
    if t >= INTRO + TP: tau = (t - INTRO - TP) / OUTRO; return 260 * (2 * tau - tau * tau) if tau < 1 else 260
    p = PER[i, j]; ph = ((t - INTRO) % p) / p; return 4 * HB[i, j] * ph * (1 - ph)
def since_land(i, j, t):
    if t < INTRO: return 9.0
    if t >= INTRO + TP: return t - INTRO - TP
    ph = (t - INTRO) % PER[i, j]; return 0.0 if PER[i, j] - ph < 1e-6 else ph   # ちょうど着地の瞬間は 0（割り算の誤差で1周ぶんにならないように）
# 床に着いている割合（グラフ用）
GT = np.linspace(INTRO, INTRO + TP, 900)
GV = np.array([np.mean([(min((tt - INTRO) % PER[i, j], PER[i, j] - (tt - INTRO) % PER[i, j]) < .05) for i in range(NG) for j in range(NG)]) for tt in GT])

BG = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG += np.array([.035, .03, .05], np.float32) + (np.exp(-((xx - W / 2) ** 2 + (yy - 980) ** 2) / (2 * 600 ** 2)) * .06)[..., None] * np.array([.8, .6, .9], np.float32)
for i in range(NG):
    for j in range(NG):
        x, y = GX + j * SP, GY + i * SP; cv2.rectangle(BG, (int(x - 22), int(y + 8)), (int(x + 22), int(y + 16)), (.16, .13, .12), -1)
DIM, LIT = (150, 120, 105), (255, 214, 140)
SPR_D = T.sprite(DIM, 15); SPR_L = [T.sprite(tuple(int(a + (b - a) * k / 5) for a, b in zip(DIM, LIT)), 15) for k in range(6)]
GL = T.glow(26)

def make_frame(fi):
    t = fi / FPS; buf = BG.copy()
    for i in range(NG):
        for j in range(NG):
            x, y0 = GX + j * SP, GY + i * SP; h = height(i, j, t); e = since_land(i, j, t)
            lv = max(0.0, 1 - e / .22) if e < .22 else 0.0
            sh = max(.15, 1 - h / 250); cv2.ellipse(buf, (int(x), int(y0 + 12)), (int(14 * sh + 4), int(4 * sh + 1)), 0, 0, 360, (.02, .02, .02), -1, cv2.LINE_AA)
            if lv > .05: T.add_glow(buf, GL, x, y0, LIT, .5 * lv)
            T.blit(buf, SPR_L[int(round(lv * 5))] if lv > 0 else SPR_D, x, y0 - h - 2)
    # グラフ（床に着いている割合）
    gx0, gx1, gy0, gy1 = 150, 930, 1690, 1560
    k = int(np.searchsorted(GT, t)); pts = np.stack([gx0 + (GT[:k] - INTRO) / TP * (gx1 - gx0), gy0 - GV[:k] * (gy0 - gy1)], 1)
    cv2.line(buf, (gx0, gy0), (gx1, gy0), (.25, .22, .28), 2, cv2.LINE_AA)
    if len(pts) > 1: cv2.polylines(buf, [(pts * 16).round().astype(np.int32)], False, (1.0, .82, .5), 3, cv2.LINE_AA, 4)
    tc = t - INTRO; cap = None
    for q, ja, en, bm in PICS:
        if abs(tc - TP / q) < 1.0: cap = (ja, en)
    def draw(d):
        T.fit_text(d, (W / 2, 160), T.tr("はねる玉の床に、絵がかくれている", "Pictures are hidden in the bouncing floor"), 56, 960, (240, 236, 246, 255))
        T.fit_text(d, (W / 2, 240), T.tr("全部見つけられる？", "Can you spot every picture?"), 66, 960, (255, 214, 140, 255))
        if cap and tc > 0: d.text((W / 2, 1490), T.tr(f"{cap[0]}が見えた？", f"See the {cap[1].lower()}?"), font=T.fnt(48), fill=(255, 226, 170, 255), anchor="mm")
        if tc >= TP - .05: d.text((W / 2, 1490), T.tr("そして全部そろう", "And then, all together"), font=T.fnt(48), fill=(255, 226, 170, 255), anchor="mm")
        d.text((150, 1725), T.tr("床に着いている玉の割合", "Share of balls on the floor"), font=T.fnt(28, False), fill=(170, 166, 180, 255), anchor="lm")
        d.text((W / 2, 1800), T.tr("1周の間に、5の倍数・3の倍数・2の倍数の回数はねる玉で絵を描いた", "Each picture's balls bounce a multiple of 5, 3 or 2 times per loop"), font=T.fnt(26, False), fill=(150, 146, 160, 255), anchor="mm")
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    a = T.Audio(DUR, lo=60, hi=90, mat="wood", max_same=3, window=.03)
    ev = sorted((INTRO + k * PER[i, j], i, j) for i in range(NG) for j in range(NG) for k in range(int(round(N[i, j]))))
    tl = np.array([e[0] for e in ev]); last = -9
    for t, i, j in ev:   # 同じ瞬間に着地した玉が多いほど強く。少ないときは間引いて小さく
        if t - last < .07: continue
        cnt = int(np.sum(np.abs(tl - t) < .02)); last = t
        a.hit(t, j / (NG - 1), vel=min(.95, .22 + .02 * cnt))
    ci = 0
    for q, *_ in PICS:   # 絵が出る瞬間：和音
        for m in K.canon_tones(ci % 8, 55, 80)[:4]: a.note(INTRO + TP / q, m, vel=.75, mat="bamboo")
        ci += 2
    for k_, m in enumerate((62, 66, 69, 74, 78)): a.note(INTRO + TP + .02 * k_, m, vel=.85, mat="bamboo")
    return a.write(path)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_hidden", exist_ok=True)
    print("長さ", round(DUR, 1), "回数", int(N.min()), "〜", int(N.max()))
    for q, ja, en, bm in PICS: print(ja, "T/%d" % q, "=", round(TP / q, 2), "秒  そろう玉", int(np.sum(N % q == 0)), "絵の玉", int(bm.sum()))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_hidden/s", at=tuple((INTRO + TP / q) / DUR for q, *_ in PICS) + ((INTRO + 2.0) / DUR, (INTRO + TP) / DUR))); sys.exit()
    out = f"output/hidden1_{T.LANG}.mp4"; audio("build_hidden/a.wav"); T.encode(NF, make_frame, "build_hidden/a.wav", out); print(out)
