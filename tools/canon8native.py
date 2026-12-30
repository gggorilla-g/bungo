# canon8native.py — カノンの坂を、はじめから180x320のドットで描く版。12/30 持ち主「元のやつに8ビット風のモザイクかけたみたい…8ビットとして挙動してる(沈みとかはねとか)もみてみたい」
#   坂の形・音符・玉の道すじは canonbowl2.py（頭〜いちばん有名な旋律の終わり、1拍0.6秒、57.6秒）から借りる。絵は縮めた写しではなく、ドットの多角形で描く
#   8ビットの動き：位置はドット単位。板の沈みは 3→2→1→0 ドットのきざみ（となりの板へ3コマ遅れで伝わる）。踏んだ板は2コマ白く光る。玉は着いた3コマだけつぶれた絵になる。玉を結ぶ線は点線
#   色：板＝その板が鳴るときの和音の5色（上の面・壁・壁の下の3段）。音は canon8bit.py の矩形波2つ＋三角波1つ
#   使い方: python3 tools/canon8native.py still out.png 秒,秒 / part A B out.mp4 / wav out.wav
import os, sys, math, types, subprocess
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import canon8bit as C8
# 12/30 持ち主「もう一節増やした方が3つがどぱるとこまで行けるのでは？秒数が厳しいか」→ まとまりを1つ足して11個に（1つめの玉が残っている間に、2つめ・3つめが速い旋律に入る）。
#   60秒に収めるため、1拍 0.6秒 → 0.575秒（4%だけ速い）。全体 59.8秒
src = open(os.path.join(HERE, "canonbowl2.py")).read()
for a, b in [("Q = R.Q * 2; P0, P1 = 5, 12", "Q = .575; P0, P1 = 0, 11"), ("ROUT, PIT, VEL, HT, RB, G = 500.0, 74.0, 150.0, 215.0, 17.0, 600.0", "ROUT, PIT, VEL, HT, RB, G = 500.0, 74.0, 199.2, 215.0, 17.0, 2400.0")]: assert a in src, a[:30]; src = src.replace(a, b)
M = types.ModuleType("cb"); M.__file__ = os.path.join(HERE, "canonbowl2.py"); exec(compile(src.split('if __name__ == "__main__":')[0], "canonbowl2.py", "exec"), M.__dict__)
LW, LH, SC, FPS = 180, 320, 6, 60; TK, DUR, MID, NK, ENT, ONE, Q = M.TK, M.DUR, M.MID, M.NK, M.ENT, M.ONE, M.Q
# 12/30 持ち主「寄せてみて」→ 色を実機の色表（よく使われる 2C02 の色の値。実機は映像信号なので決まった正解のRGBは無い）から選ぶ。背景に使う色は13色まで（地の色1＋12）に収める：
#   地＝黒 $0D、板の上の面5色（$21 $2A $23 $26 $27）、板の壁5色（$11 $1A $13 $16 $17）、白 $30（光る板と字）、黄 $38（カウントダウン）。明るい中間色の段はやめた
BG = (0, 0, 0); HUE = [(76, 154, 236), (76, 208, 32), (176, 98, 236), (236, 106, 100), (212, 136, 32)]; WALL = [(8, 76, 196), (8, 124, 0), (92, 30, 228), (152, 34, 32), (120, 60, 0)]; WHITE = (236, 238, 236); YEL = (204, 210, 120); CHORD = [0, 1, 2, 3, 4, 0, 4, 1]
if os.environ.get("BROWN"):      # BROWN=1：茶色ベース（持ち主「色ブラウンベースに戻そうか迷ってる」→ 見比べ用）。実機の色表の茶系5段：$27 $17 $07 $38 $37、壁は1段暗い色
    HUE = [(212, 136, 32), (120, 60, 0), (60, 24, 0), (204, 210, 120), (228, 196, 144)]; WALL = [(120, 60, 0), (60, 24, 0), (84, 4, 0), (84, 90, 0), (212, 136, 32)]
sh = lambda c, k: tuple(int(min(255, v * k)) for v in c); lt = lambda c: tuple(int(v + (255 - v) * .55) for v in c)
OY = 30                                                     # 絵を少し下へ（上に字が入る）
def P(x, y, z): X, Y, _ = M.proj(x, y, z); return int(round(float(X) / SC)), int(round(float(Y) / SC)) + OY
PL = []                                                    # 板ごと：(奥行き, 色, [地面から上の面までの多角形を1ドットきざみで])
for k in range(NK):
    sa, sb = M.VEL * TK[k], M.VEL * TK[k + 1] - 4; hw = M.klen(MID[k]) / 2; ss = np.linspace(sa, sb, max(2, int((sb - sa) / 14) + 2)); Lx, Lz = M.plan(ss, hw); Rx, Rz = M.plan(ss, -hw)
    ox = np.concatenate([Lx, Rx[::-1]]); oz = np.concatenate([Lz, Rz[::-1]]); h = float(M.PK[k, 2]); top = [P(x, h, z) for x, z in zip(ox, oz)]; gnd = [P(x, 0, z) for x, z in zip(ox, oz)]; n = max(1, max(g[1] - t[1] for g, t in zip(gnd, top)))
    lay = [[(g[0] + round((t[0] - g[0]) * i / n), g[1] + round((t[1] - g[1]) * i / n)) for g, t in zip(gnd, top)] for i in range(n + 1)]
    PL.append((float(M.PK[k, 1]), CHORD[int(TK[k] / Q + 1e-6) % 8], lay))
ORDER = sorted(range(NK), key=lambda k: PL[k][0])
BALL = [[" ooooo ", "ooooooo", "ooWWooo", "ooW.ooo", "oo...oo", "ooooooo", " ooooo "], ["  ooooo  ", "ooooooooo", "ooWW..ooo", "ooooooooo", "  ooooo  "]]      # ふつうの玉／着いた3コマのつぶれた玉
# 12/30 持ち主「パッヘルベルカノンを英語で…ロゴ…モーションさせたい」→ 題名のロゴ。実在のロゴには似せず、自前のドット文字（5x7のます目を4倍）で作る
#   動き：CANON の5文字が1つずつ上から落ちてきて、着いたら2ドットだけ沈んで戻る。玉が入るたび（0秒・2小節後・4小節後）に、光が左から右へ1回横切る
GL = {"C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."], "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"], "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"], "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."]}
LS, LX0, LY0 = 4, (180 - (5 * 20 + 4 * 4)) // 2, 49      # 持ち主「ロゴ見えてない」→ 画面の上の端はスマホの表示に隠れる。上から1割あまり下げ、下の字も上げる
def logo(im, t):      # 12/30 持ち主「競り上がってくる感じ…ゆっくりずーんと」→ ロゴ全体が下の線の奥から、4コマに1ドットずつ、3秒かけて上がってくる（落ちてくる動きはやめた）
    f = int(round(t * FPS)); off = max(0, 47 - f // 4); CLIP = LY0 + 7 * LS + 3; lay = Image.new("RGB", (LW, LH), BG); d = ImageDraw.Draw(lay); d.fontmode = "1"
    d.text((LW // 2, 36 + off), "PACHELBEL'S", font=C8.FNT, fill=WHITE, anchor="ma"); sweep = None
    for e in ENT:
        g = f - int(round(e * FPS)) - (200 if e == 0 else 0)
        if 0 <= g < 30: sweep = LX0 - 6 + g * 5
    for i, ch in enumerate("CANON"):
        y = LY0 + off; x = LX0 + i * 24
        for pas, (ox, oy, col) in enumerate(((2, 2, WALL[3]), (0, 0, WHITE))):
            for r, row in enumerate(GL[ch]):
                for c, v in enumerate(row):
                    if v != "#": continue
                    px = x + c * LS + ox; cc = col
                    if pas == 1 and sweep is not None and sweep <= px < sweep + 8: cc = YEL
                    d.rectangle([px, y + r * LS + oy, px + LS - 1, y + r * LS + oy + LS - 1], fill=cc)
    im.paste(lay.crop((0, 30, LW, CLIP)), (0, 30))
def frame(t):
    fi = int(round(t * FPS)); im = Image.new("RGB", (LW, LH), BG); d = ImageDraw.Draw(im); d.fontmode = "1"; dip = np.zeros(NK, int); fl = np.full(NK, 99); taus = []
    for b in range(3):
        tau = t - ENT[b]
        if not 0 <= tau <= ONE + .2: taus.append(None); continue
        taus.append(tau); j = min(NK - 1, int(np.searchsorted(TK, tau + 1e-9, "right")) - 1); f = int((tau - TK[j]) * FPS + 1e-6); fl[j] = min(fl[j], f)
        for o, dl, amp in ((0, 0, 3), (-1, 3, 2), (1, 3, 2), (-2, 6, 1), (2, 6, 1)):
            if 0 <= j + o < NK and f >= dl: dip[j + o] = max(dip[j + o], max(0, amp - (f - dl) // 3))
    for k in ORDER:
        z, hue, lay = PL[k]; n = len(lay) - 1; m = max(0, n - int(dip[k]))
        for i in range(0, m): d.polygon(lay[i], fill=WALL[hue])
        d.polygon(lay[m], fill=(WHITE if fl[k] < 3 else HUE[hue]), outline=(None if fl[k] < 3 else WALL[hue]))
    pts = []
    for b in range(3):
        tau = t - ENT[b]
        if not -.6 < tau < ONE + .5: continue
        x, y, z, al, e, gh = M.ball(tau)
        if al <= .3: continue
        cx, cy = P(x, y + M.RB, z); sq = (tau >= 0 and e * FPS < 3 and gh is not None); pts.append((cx, cy, sq, (P(x, gh, z) if gh is not None else None)))
    for i in range(len(pts) - 1 if len(pts) == 2 else len(pts)):      # 玉を結ぶ点線
        if len(pts) < 2: break
        (x0, y0, *_), (x1, y1, *_) = pts[i], pts[(i + 1) % len(pts)]; n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(0, n + 1, 2): d.point((x0 + round((x1 - x0) * s / n), y0 + round((y1 - y0) * s / n)), fill=WHITE)
    for cx, cy, sq, g in pts:
        if g is not None and cy < g[1] - 5: d.line([(g[0] - 2, g[1]), (g[0] + 2, g[1])], fill=BG)      # 玉の影（板の上の短い線）
        spr = BALL[1 if sq else 0]; w, h = len(spr[0]), len(spr); x0, y0 = cx - w // 2, cy - h // 2 + (1 if sq else 0)
        for r, row in enumerate(spr):
            for c, ch in enumerate(row):
                if ch != " ": d.point((x0 + c, y0 + r), fill={"o": WHITE, "W": WHITE, ".": BG}[ch])
        d.rectangle([x0 - 1, y0 + 1, x0 - 1, y0 + h - 2], fill=BG); d.rectangle([x0 + w, y0 + 1, x0 + w, y0 + h - 2], fill=BG)
    logo(im, t); d.text((LX0, 83), "DATA x1", font=C8.FNT, fill=WHITE); d.text((LW - LX0, 83), "CH x%d" % sum(1 for c in range(3) if 0 <= t - ENT[c] <= ONE), font=C8.FNT, fill=WHITE, anchor="ra")
    left = ENT[2] - t; TD = 8 * 8 * Q
    if left > 0: d.text((LW // 2, 96), "3つそろうまで あと%d秒" % math.ceil(left), font=C8.JP, fill=YEL, anchor="ma")
    elif t < TD: d.text((LW // 2, 96), "有名なところまで あと%d秒" % math.ceil(TD - t), font=C8.JP, fill=YEL, anchor="ma")
    d.text((LW // 2, LH - 58), "ONE SLOPE IN MEMORY", font=C8.FNT, fill=WHITE, anchor="ma"); d.text((LW // 2, LH - 47), "THREE BALLS READ IT", font=C8.FNT, fill=WHITE, anchor="ma")
    return im.resize((LW * SC, LH * SC), Image.NEAREST)
if __name__ == "__main__":
    if sys.argv[1] == "still":
        ims = [frame(float(x)) for x in sys.argv[3].split(",")]; s = Image.new("RGB", (LW * SC * len(ims) + 30 * (len(ims) - 1), LH * SC), (0, 0, 0))
        for i, im in enumerate(ims): s.paste(im, (i * (LW * SC + 30), 0))
        s.resize((s.width * 1100 // (LH * SC), 1100), Image.NEAREST).save(sys.argv[2])
    elif sys.argv[1] == "part":
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{LW * SC}x{LH * SC}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
        ff.stdin.close(); ff.wait()
    else: C8.TK, C8.DUR, C8.MID, C8.NK, C8.ENT = TK, DUR, MID, NK, ENT; C8.audio(sys.argv[2], M.LOOP)
