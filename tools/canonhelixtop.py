# canonhelixtop.py — canonhelix を真上からのぞく版（12/30 持ち主「真上かな」）。玉が踏み終えた段は消える。カメラは軸の真上、玉は正三角形で止まったまま
# もとの説明: 3本のらせん階段（DNAのような等幅の階段）。玉はカメラに追従して画面の同じ所にいて、階段が下から上へ回りながら上がってくる
#   12/30 持ち主「dna的な等幅の階段で…球はカメラに追従して、つまり階段が下から上へ動くような それが３本あるような」→ 形と動きの試作
#   きまり：3本は同じ階段。2小節ぶんずつ低い所から始まる。段の長さ＝音の長さ。玉は転がり、段を落ちて着いた瞬間に鳴る。段の色＝音の高さ
#   使い方: python3 tools/canonhelix.py still out.jpg 秒,秒 / part A B out.mp4（30fps）
import os, sys, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canonroad as R
cv2.setNumThreads(1)
W, H, SS, FPS = 1080, 1920, 2, 30; Q = R.Q; TK, DUR, MID, NK, ENT = R.TK, R.DUR, R.MID, R.NK, R.ENT
TURN, V, RIN, ROUT, TH, RB = 9.6, 100.0, 150.0, 400.0, 16.0, 20.0; RM = (RIN + ROUT) / 2; OM = 2 * math.pi / TURN
EL = math.radians(90); SE, CE = math.sin(EL), math.cos(EL); DD, FF, CY = 1500.0, 1800.0, 960.0; LEAD = .07
PH = [math.radians(a) for a in (270, 30, 150)]            # 玉のいる方角（カメラから見て固定）。1つ目が手前
def proj(x, y, z):
    yd = y * CE - z * SE; zu = z * CE + y * SE; s = FF / (DD + yd); return (W / 2 + x * s) * SS, (CY - zu * s) * SS, yd
def tone(m): u = min(1, max(0, (m - 59) / 24)); return np.array([.50, .32, .19]) * (1 - u) + np.array([.95, .84, .64]) * u
BCOL = [(232, 150, 80), (226, 204, 96), (226, 110, 150)]
def frame(t):
    img = np.zeros((H * SS, W * SS, 3), np.uint8); img[:] = (15, 21, 30); zc = -V * t; items = []
    for b in range(3):
        tb = t - ENT[b]                                    # この階段の「いま」。玉 b は時刻 tb の方角・高さにいる
        for k in range(NK):
            z = -V * (TK[k] + ENT[b]) - zc
            if not -3000 < z < 400: continue
            a0 = PH[b] + OM * (TK[k] - tb); a1 = PH[b] + OM * (TK[k] + DUR[k] - tb) - 5.0 / RM; n = max(1, int((a1 - a0) / .10) + 1); e = tb - TK[k]; lit = math.exp(-e / .22) if 0 <= e < .8 else 0.0
            col = tone(int(MID[k])) * (1 + .40 * lit); fog = max(.04, min(1, 1.0 + z / 2300)) ** 1.6; gone = tb - TK[k] - DUR[k]
            if gone > .5: continue
            fade = 1.0 if gone <= 0 else 1 - gone / .5
            for i in range(n):
                b0, b1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n; c = [(RIN * math.cos(b0), RIN * math.sin(b0)), (ROUT * math.cos(b0), ROUT * math.sin(b0)), (ROUT * math.cos(b1), ROUT * math.sin(b1)), (RIN * math.cos(b1), RIN * math.sin(b1))]
                top = [proj(x, y, z) for x, y in c]; bot = [proj(x, y, z - TH) for x, y in c]; items.append((sum(p[2] for p in top) / 4 + (0 if z > 0 else 0), 0, (top, bot, col, fog, i == 0, i == n - 1, fade)))
    bp = []
    for b in range(3):
        tb = t - ENT[b]
        if tb < -.6 or tb > R.ONE: continue
        if tb < 0: zb = -V * ENT[b] - zc + .5 * 2400 * tb * tb
        else:
            tt = tb + LEAD; j = min(NK - 1, int(np.searchsorted(TK, tt, "right")) - 1); e = tt - TK[j]; drop = V * DUR[j - 1] if j > 0 else 0.0
            zb = -V * (TK[j] + ENT[b]) - zc + drop * max(0.0, 1 - (e / LEAD) ** 2)
        x, y = RM * math.cos(PH[b]), RM * math.sin(PH[b]); px, py, yd = proj(x, y, zb + RB); s = FF / (DD + yd); bp.append((b, px, py)); items.append((-1e9, 1, (b, px, py, RB * s * SS)))
    def poly(pts, col): cv2.fillPoly(img, [np.round(np.array([(p[0], p[1]) for p in pts]) * 16).astype(np.int32)], tuple(int(min(255, 255 * v)) for v in col[::-1]), cv2.LINE_AA, 4)
    for key, kind, d in sorted(items, key=lambda q: -q[0]):
        if kind == 0:
            top, bot, col, fog, first, last, fade = d; c = col * fog; keep = img.copy() if fade < 1 else None; up = top[0][1] > bot[0][1] - 1e9 and (top[0][1] < bot[0][1])
            poly(bot, c * .30)
            for i, j, sh in ((1, 2, .62), (0, 3, .40), (0, 1, .50), (3, 2, .50)):
                if (i, j) == (0, 1) and not first: continue
                if (i, j) == (3, 2) and not last: continue
                poly([top[i], top[j], bot[j], bot[i]], c * sh)
            if (top[2][0] - top[0][0]) * (top[1][1] - top[3][1]) - (top[2][1] - top[0][1]) * (top[1][0] - top[3][0]) != 0 or True: poly(top, c)
            if keep is not None: img[:] = cv2.addWeighted(img, fade, keep, 1 - fade, 0)
        else:
            b, px, py, r = d; c = BCOL[b][::-1]; cv2.circle(img, (int(px), int(py)), int(r), c, -1, cv2.LINE_AA); cv2.circle(img, (int(px - r * .3), int(py - r * .35)), int(r * .28), tuple(min(255, v + 45) for v in c), -1, cv2.LINE_AA)
    if len(bp) >= 2:
        for i in range(len(bp)):
            a, b2 = bp[i], bp[(i + 1) % len(bp)]
            if len(bp) == 2 and i == 1: break
            cv2.line(img, (int(a[1]), int(a[2])), (int(b2[1]), int(b2[2])), (196, 222, 236), SS, cv2.LINE_AA)
    im = Image.fromarray(cv2.cvtColor(cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im); left = ENT[2] - t
    if left > 0:
        i = next((i for i in range(8) if "JP" in " ".join(ImageFont.truetype(SERIF, 20, index=i).getname())), 0); f1, f2 = ImageFont.truetype(SERIF, 44, index=i), ImageFont.truetype(SERIF, 84, index=i); s1, s2, s3 = "3つそろうまであと", str(int(math.ceil(left))), "秒"
        x = W / 2 - (d.textlength(s1, font=f1) + d.textlength(s2, font=f2) + d.textlength(s3, font=f1) + 16) / 2
        d.text((x, 210), s1, font=f1, fill=(236, 226, 205), anchor="ls"); x += d.textlength(s1, font=f1) + 8; d.text((x, 210), s2, font=f2, fill=(222, 186, 110), anchor="ls"); x += d.textlength(s2, font=f2) + 8; d.text((x, 210), s3, font=f1, fill=(236, 226, 205), anchor="ls")
    d.text((W / 2, 1800), "THREE STAIRCASES  ·  ONE MELODY  ·  SEEN FROM ABOVE", font=ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 24), fill=(190, 178, 160), anchor="mm"); return im
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
def _faces_up(top):      # 上の面が見えているか（画面上で時計回りかどうか）
    a = 0.0
    for i in range(4): x0, y0 = top[i][0], top[i][1]; x1, y1 = top[(i + 1) % 4][0], top[(i + 1) % 4][1]; a += x0 * y1 - x1 * y0
    return a < 0
if __name__ == "__main__":
    if sys.argv[1] == "still":
        ims = [frame(float(x)) for x in sys.argv[3].split(",")]; s = Image.new("RGB", (W * len(ims) + 30 * (len(ims) - 1), H), (20, 16, 14))
        for i, im in enumerate(ims): s.paste(im, (i * (W + 30), 0))
        s.resize((int(s.width * 1100 / H), 1100), Image.LANCZOS).save(sys.argv[2], quality=90)
    else:
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
        ff.stdin.close(); ff.wait()
