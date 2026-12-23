"""長尺「たった3つの音」：手分けした映像64本＋直し＋冒頭をつなぎ、音を合わせる。python3 tools/chordemo_join.py <取り出し先> <出力>"""
import sys, subprocess as sp, glob, re, os, numpy as np
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d, gaussian_filter1d
D, OUT = sys.argv[1], sys.argv[2]; N = 31778; SR = 48000; B = "/home/claude/bungo/"
X = "-c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p -r 60 -video_track_timescale 15360".split()
fx = sorted((int(os.path.basename(f)[:-4]), f) for f in glob.glob(D + "/fix*/*.mp4")); fx = [(a, a + int(sp.check_output(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", f])) - 61 * ("/fix/" in f), f) for a, f in fx]   # fix/ は次の場面に60コマはみ出して描いてある
assert all(p[1] <= q[0] for p, q in zip(fx, fx[1:])), [(p, q) for p, q in zip(fx, fx[1:]) if p[1] > q[0]]
L = [f"{D}/open.mp4"]; sp.run(["ffmpeg", "-v", "error", "-y", "-i", B + "output/chordemo1_b.mp4", "-an", "-vf", "fade=t=out:st=34.68:d=0.5", *X, L[0]], check=True)
for k in range(64):
    a, b = N * k // 64, N * (k + 1) // 64; f = glob.glob(f"{D}/b*/o/{k:02d}.mp4")[0]; hit = [q for q in fx if q[0] < b and q[1] > a]
    if hit:
        cur = a; ins, fl, n = [], [], 0
        def part(src, s, e):
            global n; ins.extend(["-i", src]); fl.append(f"[{n}:v]trim=start_frame={s}:end_frame={e},setpts=PTS-STARTPTS[p{n}]"); n += 1
        for s, e, g in hit:
            s2, e2 = max(s, a), min(e, b)
            if s2 > cur: part(f, cur - a, s2 - a)
            part(g, s2 - s, e2 - s); cur = e2
        if cur < b: part(f, cur - a, b - a)
        o = f"{D}/r{k:02d}.mp4"; sp.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fl) + ";" + "".join(f"[p{i}]" for i in range(n)) + f"concat=n={n}:v=1[v]", "-map", "[v]", *X, o], check=True); f = o
    L.append(f)
open(f"{D}/l.txt", "w").write("".join(f"file '{f}'\n" for f in L)); sp.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{D}/l.txt", "-c", "copy", f"{D}/v.mp4"], check=True)
o = np.frombuffer(sp.check_output(["ffmpeg", "-v", "error", "-i", B + "output/chordemo1_b.mp4", "-f", "f32le", "-ac", "2", "-ar", "48000", "-"]), np.float32).reshape(-1, 2)
n1 = round(2111 / 60 * SR); o = np.vstack([o, np.zeros((max(0, n1 - len(o)), 2), np.float32)])[:n1]; m = np.fromfile(B + "build_chordemo/a2.f32", np.float32).reshape(-1, 2)
def lufs(x): e = sp.run(["ffmpeg", "-nostats", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", "-", "-af", "ebur128=peak=true", "-f", "null", "-"], input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode().split("Summary")[1]; return float(re.search(r"I:\s+(-?[\d.]+)", e)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", e)[1])
print("冒頭", lufs(o), "本編（調整前）", lufs(m)); m = m * 10 ** ((-14 - lufs(m)[0]) / 20); y = np.vstack([o, m])
for _ in range(2):
    pk = np.abs(resample_poly(y, 4, 1, axis=0)).max(1)[:len(y) * 4].reshape(-1, 4).max(1); T = 10 ** (-1.6 / 20); g = np.minimum(1, T / np.maximum(pk, 1e-6)); g = -maximum_filter1d(-g, 480); g = gaussian_filter1d(g, 80); y = y * g[:, None]; y = y * 10 ** ((-14 - lufs(y)[0]) / 20) if _ == 0 else y
print("仕上がり", lufs(y), "いちばん下げた所 dB", round(20 * np.log10(g.min()), 1)); y.astype(np.float32).tofile(D + "/a.f32")
sp.run(["ffmpeg", "-v", "error", "-y", "-i", f"{D}/v.mp4", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", D + "/a.f32", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", OUT], check=True)
