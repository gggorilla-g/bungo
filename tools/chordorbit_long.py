# chordorbit_long.py — 回る光の玉（chordorbit1、2FCNntSFY_I）の横長・作業用／睡眠用の長尺（持ち主 12/17「回転角形のやつ長尺作ってリンクした方がいいわ」）
#   長尺は横 1920×1080・頭にフェードイン・字なし（持ち主の決まり）。きまりは同じ（輪を回る光る玉、上の線を通ると1音）
#   ゆっくりにする：1周期 96秒で、外から 1周、2周 … 15周（コメントの要望「いちばん遅い玉が1周するのも」と同じ形）。和音は12秒ごと。96秒で全部そろって、くり返す
#   python3 tools/chordorbit_long.py stills ／ cycle ／ long <分>
import os, sys, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import numpy as np, cv2
import chordorbit as O                                                # 縦の寸法で読みこんでから、横に切りかえる（chordwood の板の絵は縦用）
T.W, T.H = 1920, 1080; O.W, O.H = T.W, T.H
O.C.BG = cv2.resize(np.ascontiguousarray(O.C.BG[:608]), (1920, 1080), interpolation=cv2.INTER_CUBIC)
O.CYC = 96.0; O.DUR = O.CYC; O.NF = int(O.DUR * T.FPS); O.CHL = O.CYC / 8; O.K0 = 1
O.LAPS = [1 + i for i in range(O.NB)]; O.CX, O.CY = 960.0, 560.0; O.RAD = [430 - i * 360 / (O.NB - 1) for i in range(O.NB)]
O.EV = sorted((m * O.CYC / O.LAPS[i], i) for i in range(O.NB) for m in range(O.LAPS[i]))
O.BG = O.make_bg()
def make_frame(fi):
    t = fi / T.FPS; buf = O.BG.copy(); P = [O.pos(i, t) for i in range(O.NB)]
    lm = np.zeros((T.H, T.W), np.uint8); cv2.polylines(lm, [np.array([[x * 16, y * 16] for x, y in P], np.float64).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    lf = lm.astype(np.float32) / 255 * .55; buf[:] = buf * (1 - lf[..., None]) + O.LCOL * lf[..., None]
    for i in range(O.NB):
        e_ = t % (O.CYC / O.LAPS[i]); x, y = P[i]
        if e_ < .9: T.add_glow(buf, O.GLF, O.CX, O.CY - O.RAD[i], O.col(i), .3 * math.exp(-e_ / .28))
        T.add_glow(buf, O.GLB, x, y, O.col(i), .4 + .4 * math.exp(-e_ / .35)); T.blit(buf, O.SPR[i], x, y)
    return T.to_frame(buf, None, grain=fi)
BD = "build_chordorbit_long"; os.makedirs(BD, exist_ok=True)
cmd = sys.argv[1] if len(sys.argv) > 1 else "stills"
if cmd == "stills": print(T.stills(O.NF, make_frame, f"{BD}/s", at=(0, 12 / 96, 24 / 96, 32 / 96, 48 / 96, 72 / 96))); sys.exit()
if cmd == "cycle": O.audio(f"{BD}/a.wav"); T.encode(O.NF, make_frame, f"{BD}/a.wav", f"{BD}/cycle.mp4"); print(f"{BD}/cycle.mp4"); sys.exit()
if cmd == "long":                                                    # canonswap_long と同じ：1周を3種類に書き出して、つなぐだけ。音は全体を1本
    mins = float(sys.argv[2]) if len(sys.argv) > 2 else 60; reps = int(mins * 60 / O.DUR) + 1; tot = reps * O.DUR
    V = ["-an", "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "4M", "-bufsize", "8M", "-g", "60", "-pix_fmt", "yuv420p"]
    for name, vf in (("v_in", "fade=t=in:st=0:d=3"), ("v_mid", "null"), ("v_out", f"fade=t=out:st={O.DUR - 4}:d=4")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/cycle.mp4", "-vf", vf, *V, f"{BD}/{name}.mp4"], check=True)
    with open(f"{BD}/list.txt", "w") as f: f.write("file 'v_in.mp4'\n" + "file 'v_mid.mp4'\n" * (reps - 2) + "file 'v_out.mp4'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", str(reps - 1), "-i", f"{BD}/a.wav", "-af", f"afade=t=in:st=0:d=3,afade=t=out:st={tot - 4}:d=4,alimiter=limit=0.8:level=false",
                    "-t", str(tot), "-c:a", "aac", "-b:a", "192k", f"{BD}/a_long.m4a"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list.txt", "-i", f"{BD}/a_long.m4a",
                    "-map", "0:v", "-map", "1:a", "-c", "copy", "-t", str(tot), "output/chordorbit_long.mp4"], check=True)
    print("output/chordorbit_long.mp4", round(tot / 60, 1), "分")
