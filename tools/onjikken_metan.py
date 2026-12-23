# onjikken_metan.py — onjikken_talk の書き出し（めたんの所が丸のまま）に、四国めたんの立ち絵を重ねる。立ち絵はリポジトリに置かない（手元の metan.png 1枚から、口だけ3つに描き分ける）
import os, sys, subprocess, multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw
import onjikken_talk as A
L = A.L; W, H, FPS, NF, CH = A.W, A.H, A.FPS, A.NF, A.CH; SRC, OUT = sys.argv[1], sys.argv[2]
def faces():
    b = Image.open("/mnt/user-data/outputs/thumb_canon2/metan.png").convert("RGBA"); o = []; Q = 4
    for m in range(3):
        im = b.copy()
        if m != 1:
            big = im.crop((176, 162, 202, 188)).resize((26 * Q, 26 * Q), Image.LANCZOS); d = ImageDraw.Draw(big); d.ellipse((5 * Q, 5 * Q, 22 * Q, 21 * Q), fill=(255, 244, 227, 255)); K = (74, 48, 50, 255)
            if m == 0: d.arc((8 * Q, 4 * Q, 20 * Q, 14 * Q), 35, 150, fill=K, width=int(1.5 * Q))
            else: d.ellipse((7.5 * Q, 5.5 * Q, 19.5 * Q, 20.5 * Q), fill=(230, 124, 128, 255), outline=K, width=int(1.6 * Q))
            im.paste(big.resize((26, 26), Image.LANCZOS), (176, 162))
        im = im.crop((0, 0, im.width, int(im.height * .56))); a = np.asarray(im.resize((int(im.width * CH / im.height), CH), Image.LANCZOS)); al = a[..., 3:].astype(np.uint16); o.append(((a[..., :3] * al // 255).astype(np.uint8), 255 - al))
    return o
def alpha(t):
    c, w = L.coef(t); a = np.abs(c); o = c * np.exp(-1j * 2 * np.pi * L.N * t / L.CYC); g = float(np.clip(o.sum().imag / 1.75, -1, 1)) * .5 + .5; return 1 + .6 * g * min(1, a.sum() / 2.6)
def part(q, n, V, E, F):
    a, b = NF * q // n, NF * (q + 1) // n; cv2.setNumThreads(1); bg = L.O.mkbg(); X = W - 158
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a / FPS:.5f}", "-i", SRC, "-frames:v", str(b - a), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=1 << 24)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-g", "600", "-pix_fmt", "yuv420p", f"{A.BD}/m{q}.mp4"], stdin=subprocess.PIPE)
    for fi in range(a, b):
        im = np.frombuffer(r.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3).copy(); t = fi / FPS; im[874:1006, X - 66:X + 66] = cv2.convertScaleAbs(bg[874:1006, X - 66:X + 66].copy(), alpha=alpha(t))
        k = next((k for k, v in enumerate(V) if v[2] == "m" and v[0] - .1 <= t < v[1] + .35), None); e = 0.0
        if k is not None: z = int((t - V[k][0]) * FPS); e = float(E[k][z]) if 0 <= z < len(E[k]) else 0.0
        s = F[2 if e > .5 else 1 if e > .16 else 0]; A.paste(im, s, X - s[0].shape[1] // 2, H - CH + 14 - int(5 * e)); p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
if __name__ == "__main__":
    V = A.voices(); E = A.envs(V); F = faces(); ps = [mp.Process(target=part, args=(q, 2, V, E, F)) for q in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]
    open(f"{A.BD}/lm.txt", "w").write("file 'm0.mp4'\nfile 'm1.mp4'\n"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{A.BD}/lm.txt", "-i", SRC, "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", OUT], check=True); print("書き出し")
