# canon8bowl.py — カノンの坂（円い木琴の坂に玉3つ）を8ビット風に。12/30 持ち主「円でファミコン風とか」
#   絵：canonbowl.py の1コマを 180x320 に縮め、決めた9色だけに置きかえ、ドットのまま拡大する。字はドットの字
#   音：canon8bit.py の矩形波2つ＋三角波1つ（玉1つが音源1つ）
#   任天堂のロゴ・キャラ・実機画面の写しは使わない
#   使い方: python3 tools/canon8bowl.py still out.png 秒,秒 / part A B out.mp4 / wav out.wav
import os, sys, math, types, subprocess
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import canon8bit as C8
LONG = bool(os.environ.get("LONG"))            # LONG=1：頭から、いちばん有名な速い旋律（9〜10番めのまとまり）の終わりまで。canonbowl2.py の坂を、もとの速さ（1拍0.6秒）で使う。57.6秒
src = open(os.path.join(HERE, "canonbowl2.py" if LONG else "canonbowl.py")).read()
if LONG:
    for a, b in [("Q = R.Q * 2; P0, P1 = 5, 12", "Q = R.Q; P0, P1 = 0, 10"), ("ROUT, PIT, VEL, HT, RB, G = 500.0, 74.0, 150.0, 215.0, 17.0, 600.0", "ROUT, PIT, VEL, HT, RB, G = 500.0, 74.0, 210.0, 215.0, 17.0, 2400.0")]: assert a in src; src = src.replace(a, b)
A = "return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)"; assert A in src
src = src.replace(A, "return T.to_frame(np.clip(buf, 0, 1), None, grain=fi)")
CHORDCOL = bool(os.environ.get("CHORD"))      # CHORD=1：板の色を「その板が鳴るときの和音」で分ける（レ・ラ・シm・ファ♯m・ソ の5色）。3つの玉はいつも同じ色の板にいる
HUE = [(64, 124, 252), (0, 176, 80), (156, 84, 236), (236, 76, 104), (244, 168, 40)]
if CHORDCOL:
    OLD = "tone = (PAL[int(TK[k] / (8 * Q) + 1e-6) % len(PAL)] * (.88 + .16 * u)).astype(np.float32)" if LONG else "u = min(1, max(0, (MID[k] - 59) / 24)); tone = np.array([.66, .43, .26], np.float32) * (1 - u) + np.array([.95, .80, .56], np.float32) * u"; assert OLD in src
    src = src.replace(OLD, "tone = CHCOL[CHORD[int(TK[k] / Q + 1e-6) % 8]]").replace("def klen(m):", "CHORD = [0, 1, 2, 3, 4, 0, 4, 1]\nCHCOL = [np.array(c, np.float32) / 255 for c in %r]\ndef klen(m):" % (HUE,), 1)
M = types.ModuleType("cb"); M.__file__ = os.path.join(HERE, "canonbowl2.py" if LONG else "canonbowl.py"); exec(compile(src.split('if __name__ == "__main__":')[0], "canonbowl.py", "exec"), M.__dict__)
LW, LH, SC = 180, 320, 6; ENT, ONE = M.ENT, M.ONE
PAL = np.array([(8, 8, 24), (52, 24, 12), (104, 52, 20), (160, 92, 40), (212, 148, 84), (248, 212, 160), (255, 120, 0), (255, 240, 0), (255, 60, 200)], np.float32)
BALL = [tuple(int(v) for v in PAL[6 + b]) for b in range(3)]
if CHORDCOL: PAL = np.array([(8, 8, 24), (20, 16, 40)] + [tuple(int(v * k) for v in h) for h in HUE for k in (1.0, .62, .36)] + [(255, 255, 255)], np.float32); BALL = [(255, 255, 255)] * 3
def frame(t):
    big = np.asarray(M.frame(int(round(t * M.FPS))))[..., :3]; sm = np.asarray(Image.fromarray(big).resize((LW, LH), Image.BOX)).astype(np.float32)
    lum = sm.mean(-1, keepdims=True); sm = np.clip((sm - lum) * 1.0 + lum * 1.15, 0, 255)          # 縮めるとくすむので、色みと明るさを少し戻してから9色にする
    idx = ((sm[:, :, None, :] - PAL[None, None]) ** 2).sum(-1).argmin(-1); im = Image.fromarray(PAL[idx].astype(np.uint8)); d = ImageDraw.Draw(im); d.fontmode = "1"
    for b in range(3):                                        # 玉は縮めると消えるので、ドットで描き直す
        tau = t - ENT[b]
        if not -.6 < tau < ONE + .5: continue
        x, y, z, al, e, gh = M.ball(tau)
        if al <= .3: continue
        X, Y, _ = M.proj(x, y + M.RB, z); cx, cy = int(round(X / SC)), int(round(Y / SC)); col = BALL[b]
        d.rectangle([cx - 2, cy - 3, cx + 2, cy + 3], fill=col); d.rectangle([cx - 3, cy - 2, cx + 3, cy + 2], fill=col); d.rectangle([cx - 2, cy - 2, cx - 1, cy - 1], fill=(255, 255, 255))
        if CHORDCOL: d.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=(8, 8, 24))
    d.text((8, 6), "MELODY DATA  x1", font=C8.FNT, fill=(200, 204, 220)); d.text((8, 17), "CHANNELS     x%d" % sum(1 for c in range(3) if 0 <= t - ENT[c] <= ONE), font=C8.FNT, fill=(200, 204, 220))
    left = ENT[2] - t
    if left > 0: d.text((LW // 2, 44), "3つそろうまで あと%d秒" % math.ceil(left), font=C8.JP, fill=(248, 216, 88), anchor="ma")
    elif LONG and t < 8 * 8 * M.Q: d.text((LW // 2, 44), "有名なところまで あと%d秒" % math.ceil(8 * 8 * M.Q - t), font=C8.JP, fill=(248, 216, 88), anchor="ma")
    d.text((LW // 2, LH - 30), "ONE SLOPE IN MEMORY", font=C8.FNT, fill=(150, 154, 180), anchor="ma"); d.text((LW // 2, LH - 19), "THREE BALLS READ IT", font=C8.FNT, fill=(150, 154, 180), anchor="ma")
    return im.resize((LW * SC, LH * SC), Image.NEAREST)
if __name__ == "__main__":
    if sys.argv[1] == "still":
        ims = [frame(float(x)) for x in sys.argv[3].split(",")]; s = Image.new("RGB", (LW * SC * len(ims) + 30 * (len(ims) - 1), LH * SC), (0, 0, 0))
        for i, im in enumerate(ims): s.paste(im, (i * (LW * SC + 30), 0))
        s.resize((s.width * 1100 // (LH * SC), 1100), Image.NEAREST).save(sys.argv[2])
    elif sys.argv[1] == "part":
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{LW * SC}x{LH * SC}", "-r", str(M.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(np.asarray(frame(fi / M.FPS)).tobytes())
        ff.stdin.close(); ff.wait()
    else:
        if LONG: C8.TK, C8.DUR, C8.MID, C8.NK, C8.ENT = M.TK, M.DUR, M.MID, M.NK, M.ENT
        C8.audio(sys.argv[2], M.LOOP if LONG else 24.0)
