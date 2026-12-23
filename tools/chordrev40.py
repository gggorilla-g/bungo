# chordrev40.py — 1本おきに逆回りの光の玉 G-1IaTUqaTw を40個で（12/23 持ち主「先にこれ100個でやって」→ 100個版を見て「40個でいいかも」）
#   きまりは元と同じ（chordpath の KIND=rev）：外から 1周、2周 … 40周。1本おきに逆回り。40秒で全部が上の線にもどる。線は外から内へ1本
#   変えたのは数と時間だけ。しくみの説明文と和音名は出さない（12/23「理屈っぽすぎる」）。玉の光は控えめ（「球光すぎ」）
#   python3 tools/chordrev40.py stills|all → output/chordrev40_ja.mp4
import os, sys, math, subprocess
os.environ.update(NB="40", CYC="40", K0="1", KIND="rev")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw
import chordpath as P, enaccent as EA
T = P.T; W, H, FPS, NB, CYC, CX, CY = P.W, P.H, P.FPS, P.NB, P.CYC, P.CX, P.CY; NF = P.NF; RAD = np.array(P.RAD) * 1.08; LAP = np.array(P.LAPS); SG = np.where(np.arange(NB) % 2 == 0, 1, -1)
P.RAD[:] = list(RAD); BG = np.clip(P.make_bg() * 255, 0, 255).astype(np.uint8)
RB = [11.5 - 3.5 * i / (NB - 1) for i in range(NB)]; COL = [np.array(P.col(i), float) for i in range(NB)]; S = 72
def spr(i, k):
    """玉1つ（k＝鳴った直後の明るさ 0〜1）。小さい光＋まるい玉"""
    y, x = np.mgrid[0:S, 0:S] - S / 2 + .5; r = np.hypot(x, y); a = np.clip(RB[i] - r + .5, 0, 1)[..., None]; sh = np.clip(1.05 - .022 * (x + y) - .25 * (r / RB[i]) ** 2, .55, 1.25)[..., None]
    g = (np.exp(-(r / (11 + 7 * k)) ** 2) * (.20 + .34 * k))[..., None]; return (COL[i] * g * (1 - a)).astype(np.uint8), np.clip((COL[i] + (255 - COL[i]) * .35 * k) * sh, 0, 255).astype(np.float32), a.astype(np.float32)
SP = [[spr(i, k / 7) for k in range(8)] for i in range(NB)]
def pos(t): a = 2 * math.pi * LAP * t / CYC * SG; return CX + RAD * np.sin(a), CY - RAD * np.cos(a)
TXT = {}
def text(key, jolt, pr):
    if key in TXT and jolt is None: return TXT[key]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    T.fit_text(d, (W / 2, 176), "1本おきに逆回りの光の玉40個でカノン進行を鳴らす", 60, 990, (255, 214, 128, 255)); T.fit_text(d, (W / 2, 262), "40秒後に全部そろう", 74, 980, (246, 238, 226, 255))
    d.text((W / 2, 362), "そろった" if key == 0 else f"あと {key}秒でそろう", font=T.fnt(48), fill=(255, 226, 150, 255) if key == 0 else (232, 224, 210, 255), anchor="mm")
    EA.draw(d, W, top="40 LIGHTS ON ONE CANON", bottom="HALF OF THEM TURN THE OTHER WAY", jolt=jolt, ytop=100, ybot=1620)
    q = np.asarray(im); o = []
    for y0, y1 in ((70, 410), (1590, 1650)): c = q[y0:y1]; a = c[..., 3:].astype(np.uint16); o.append((y0, y1, (c[..., :3] * a // 255).astype(np.uint8), 255 - a))
    if jolt is None: TXT[key] = o
    return o
def frame(fi):
    t = (fi / FPS + P.OFF) % CYC; im = BG.copy(); x, y = pos(t); lay = np.zeros((H, W), np.uint8)
    cv2.polylines(lay, [np.stack([x * 16, y * 16], -1).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    y0, y1 = int(CY - RAD[0] - 12), int(CY + RAD[0] + 12); m = cv2.merge([cv2.convertScaleAbs(lay[y0:y1], alpha=k) for k in (.72, .66, .56)]); im[y0:y1] = cv2.add(im[y0:y1], m)
    for i in range(NB):
        e = t % (CYC / LAP[i]); k = int(round(7 * math.exp(-e / .16))) if i < 30 else int(round(4 * math.exp(-e / .10))); g, c, a = SP[i][k]; px, py = x[i] - S / 2, y[i] - S / 2; ix, iy = int(px), int(py)
        M = np.float32([[1, 0, px - ix], [0, 1, py - iy]]); a = cv2.warpAffine(a, M, (S, S))[..., None]; r = im[iy:iy + S, ix:ix + S]; r[:] = (cv2.max(r, g) * (1 - a) + c * a).astype(np.uint8)
    e = t; key = 0 if t < 1.3 else math.ceil(CYC - t)
    for a_, b_, c, ia in text(key, e if e < .4 else None, 0): im[a_:b_] = cv2.add((im[a_:b_] * ia // 255).astype(np.uint8), c)
    return im
def part(q, out):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(NF * q // 2, NF * (q + 1) // 2): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
if __name__ == "__main__":
    BD = "build_chordrev40"; os.makedirs(BD, exist_ok=True)
    if sys.argv[1] == "stills":
        for n, t in enumerate((.0, 3, 8, 11.3, 18, 24.7, 32, 37.2)): Image.fromarray(frame(int(t * FPS))).save(f"{BD}/s{n}.jpg", quality=90)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%d.jpg", "-vf", "scale=500:-1,tile=4x2", "-frames:v", "1", f"{BD}/m.jpg"]); import time; z = time.time(); [frame(600 + q) for q in range(40)]; print("ms", (time.time() - z) * 25); sys.exit()
    P.audio(f"{BD}/a.wav")
    q = subprocess.run(["ffmpeg", "-i", f"{BD}/a.wav", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; print(" ".join(q.split()))
    import multiprocessing as mp
    ps = [mp.Process(target=part, args=(q, f"{BD}/v{q}.mp4")) for q in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]
    open(f"{BD}/l.txt", "w").write("file 'v0.mp4'\nfile 'v1.mp4'\n"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{BD}/l.txt", "-i", f"{BD}/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "output/chordrev40_ja.mp4"], check=True); print("書き出し")
