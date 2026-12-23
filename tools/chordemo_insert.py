"""「あの曲か」の場面を差し込む。もとの完成版（冒頭2111コマつき）＋新しく描いたコマ。python3 tools/chordemo_insert.py <plan.json> <新しいコマの置き場> <もとの動画> <出力>"""
import sys, json, glob, os, re, subprocess as sp, numpy as np
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d, gaussian_filter1d
P, D, SRC, OUT = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3], sys.argv[4]; O = 2111; SR = 48000; X = "-an -c:v libx264 -preset fast -crf 17 -g 300 -pix_fmt yuv420p -r 60 -video_track_timescale 15360".split(); L = []; T = D + "/join"; os.makedirs(T, exist_ok=True)
cnt = lambda f: int(sp.check_output(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", f]))
for k, (w, a, b) in enumerate(P):
    f = f"{T}/{k:02d}.mp4"; L.append(f)
    if w == "old":
        s, e = (a + O if k else 0), b + O
        if not (os.path.exists(f) and cnt(f) == e - s): sp.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, (s - .5) / 60):.5f}", "-i", SRC, "-frames:v", str(e - s), *X, f], check=True)
        assert cnt(f) == e - s, (f, cnt(f), e - s)
    else:
        q = sorted((int(os.path.basename(g)[:-4]), g) for g in glob.glob(D + "/*.mp4") if a <= int(os.path.basename(g)[:-4]) < b); open(T + "/n.txt", "w").write("".join(f"file '{g}'\n" for _, g in q)); sp.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", T + "/n.txt", *X, f], check=True); assert cnt(f) == b - a, (f, cnt(f), b - a)
open(T + "/l.txt", "w").write("".join(f"file '{f}'\n" for f in L)); sp.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", T + "/l.txt", "-c", "copy", T + "/v.mp4"], check=True)
o = np.frombuffer(sp.check_output(["ffmpeg", "-v", "error", "-i", "output/chordemo1_b.mp4", "-f", "f32le", "-ac", "2", "-ar", "48000", "-"]), np.float32).reshape(-1, 2); n1 = round(O / 60 * SR); o = np.vstack([o, np.zeros((max(0, n1 - len(o)), 2), np.float32)])[:n1]; m = np.fromfile("build_chordemo/a2.f32", np.float32).reshape(-1, 2)
def lufs(x): e = sp.run(["ffmpeg", "-nostats", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", "-", "-af", "ebur128=peak=true", "-f", "null", "-"], input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode().split("Summary")[1]; return float(re.search(r"I:\s+(-?[\d.]+)", e)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", e)[1])
m = m * 10 ** ((-14 - lufs(m)[0]) / 20); y = np.vstack([o, m])
for _ in range(2):
    pk = np.abs(resample_poly(y, 4, 1, axis=0)).max(1)[:len(y) * 4].reshape(-1, 4).max(1); g = np.minimum(1, 10 ** (-1.6 / 20) / np.maximum(pk, 1e-6)); g = gaussian_filter1d(-maximum_filter1d(-g, 480), 80); y = y * g[:, None]; y = y * 10 ** ((-14 - lufs(y)[0]) / 20) if _ == 0 else y
print("仕上がり", lufs(y)); y.astype(np.float32).tofile(T + "/a.f32")
sp.run(["ffmpeg", "-v", "error", "-y", "-i", T + "/v.mp4", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", T + "/a.f32", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", OUT], check=True)
