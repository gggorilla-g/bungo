# chordspring_long.py — 回る光の玉の1時間版を、内側ほど高く積んだ輪で、視点を動かしながら見る（持ち主 12/17「回転カノンは視点移動込みでいいのでは」「内側ほど高く積みましょうか」）
#   横 1920×1080・字なし・頭にフェードイン（長尺の決まり）。玉のきまりは chordorbit_long と同じ（96秒で外から 1周 … 15周、上の線＝奥の点を通ると1音）
#   足したのは2つだけ：内側の輪ほど高い（chordspring と同じ）、カメラが 384秒（4周期）で 真上→ほぼ真横→真上 と傾く。384秒の1本をくり返して1時間
#   python3 tools/chordspring_long.py stills ／ clip ／ long <分>
import os, sys, math, subprocess, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import numpy as np, cv2
import chordorbit as O
T.W, T.H = 1920, 1080; O.W, O.H = T.W, T.H; W, H = T.W, T.H
O.C.BG = cv2.resize(np.ascontiguousarray(O.C.BG[:608]), (1920, 1080), interpolation=cv2.INTER_CUBIC)
O.CYC = 96.0; O.DUR = O.CYC; O.CHL = O.CYC / 8; O.K0 = 1; NB = O.NB
O.LAPS = [1 + i for i in range(NB)]; O.RAD = [430 - i * 360 / (NB - 1) for i in range(NB)]
O.EV = sorted((m * O.CYC / O.LAPS[i], i) for i in range(NB) for m in range(O.LAPS[i]))
CAMP = 4 * O.CYC; NF = int(CAMP * T.FPS); CX, CY = 960.0, 560.0; Z0 = 360.0; FOCAL = 2600.0
ZS = [-Z0 / 2 + Z0 * i / (NB - 1) for i in range(NB)]
TOPONLY = os.environ.get("TOP") == "1"   # 12/17「序盤は真上からでいい」：真上に固定した96秒（1周期）を別に作って頭にならべる
def tilt(t): return math.radians(90) if TOPONLY else math.radians(90 - 82 * (1 - math.cos(2 * math.pi * t / CAMP)) / 2)
def proj(X, Y, Z, ph):
    up = Y * math.sin(ph) + Z * math.cos(ph); dep = Y * math.cos(ph) - Z * math.sin(ph); s = FOCAL / (FOCAL + dep)
    return CX + X * s, CY - up * s, dep
BG0 = (O.C.BG.copy() * .62).astype(np.float32); TH = np.linspace(0, 2 * math.pi, 129)
def make_frame(fi):
    t = fi / T.FPS; ph = tilt(t); buf = BG0.copy(); lm = np.zeros((H, W), np.uint8)
    for i in range(NB):
        pts = [proj(O.RAD[i] * math.sin(a), O.RAD[i] * math.cos(a), ZS[i], ph)[:2] for a in TH]
        cv2.polylines(lm, [(np.array(pts) * 16).round().astype(np.int32)], True, 160, 2, cv2.LINE_AA, 4)
    a0 = [proj(0, O.RAD[i], ZS[i], ph)[:2] for i in range(NB)]
    cv2.polylines(lm, [(np.array(a0) * 16).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    mf = lm.astype(np.float32) / 255 * .22; buf[:] = buf * (1 - mf[..., None]) + np.array([.86, .72, .52], np.float32) * mf[..., None]
    tc = t % O.CYC; P = []
    for i in range(NB): a = O.ang(i, tc); P.append(proj(O.RAD[i] * math.sin(a), O.RAD[i] * math.cos(a), ZS[i], ph))
    sm = np.zeros((H, W), np.uint8); cv2.polylines(sm, [(np.array([p[:2] for p in P]) * 16).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    sf = sm.astype(np.float32) / 255 * .55; buf[:] = buf * (1 - sf[..., None]) + O.LCOL * sf[..., None]
    for i in sorted(range(NB), key=lambda k: -P[k][2]):
        e_ = tc % (O.CYC / O.LAPS[i]); x, y = P[i][:2]
        if e_ < .9: T.add_glow(buf, O.GLF, a0[i][0], a0[i][1], O.col(i), .3 * math.exp(-e_ / .28))
        T.add_glow(buf, O.GLB, x, y, O.col(i), .4 + .4 * math.exp(-e_ / .35)); T.blit(buf, O.SPR[i], x, y)
    return T.to_frame(buf, None, grain=fi)
BD = "build_chordspring_long"; os.makedirs(BD, exist_ok=True)
cmd = sys.argv[1] if len(sys.argv) > 1 else "stills"
if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(0, 40 / CAMP, 100 / CAMP, 150 / CAMP, 192 / CAMP, 300 / CAMP))); sys.exit()
if cmd == "clip":
    O.audio(f"{BD}/a1.wav"); w = wave.open(f"{BD}/a1.wav"); prm = w.getparams(); fr = w.readframes(w.getnframes()); w.close()
    w = wave.open(f"{BD}/a.wav", "wb"); w.setparams(prm); w.writeframes(fr * 4); w.close()
    T.encode(NF, make_frame, f"{BD}/a.wav", f"{BD}/clip.mp4"); print(f"{BD}/clip.mp4"); sys.exit()
if cmd == "top":
    O.audio(f"{BD}/a1.wav"); T.encode(int(O.CYC * T.FPS), make_frame, f"{BD}/a1.wav", f"{BD}/top.mp4"); print(f"{BD}/top.mp4"); sys.exit()
if cmd == "long":                                                     # 頭は真上（top.mp4 を NTOP 回）、そのあと視点が動く（clip.mp4 を NCL 回）。どちらも玉がそろった瞬間でつながる
    NTOP, NCL = int(os.environ.get("NTOP", "13")), int(os.environ.get("NCL", "6")); tot = NTOP * O.CYC + NCL * CAMP
    V = ["-an", "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "4M", "-bufsize", "8M", "-g", "60", "-pix_fmt", "yuv420p"]
    for src, name, vf in (("top", "t_in", "fade=t=in:st=0:d=3"), ("top", "t_mid", "null"), ("clip", "v_mid", "null"), ("clip", "v_out", f"fade=t=out:st={CAMP - 4}:d=4")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/{src}.mp4", "-vf", vf, *V, f"{BD}/{name}.mp4"], check=True)
    with open(f"{BD}/list.txt", "w") as f: f.write("file 't_in.mp4'\n" + "file 't_mid.mp4'\n" * (NTOP - 1) + "file 'v_mid.mp4'\n" * (NCL - 1) + "file 'v_out.mp4'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", str(NTOP + NCL * 4 - 1), "-i", f"{BD}/a1.wav", "-af", f"afade=t=in:st=0:d=3,afade=t=out:st={tot - 4}:d=4,alimiter=limit=0.8:level=false",
                    "-t", str(tot), "-c:a", "aac", "-b:a", "192k", f"{BD}/a_long.m4a"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list.txt", "-i", f"{BD}/a_long.m4a",
                    "-map", "0:v", "-map", "1:a", "-c", "copy", "-t", str(tot), "output/chordspring_long.mp4"], check=True)
    print("output/chordspring_long.mp4", round(tot / 60, 1), "分")
