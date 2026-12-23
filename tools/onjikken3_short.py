# onjikken3_short.py — onjikken3 の縦ショート（1080x1920・48秒・ループ）。きまりは同じ（n番目の玉は n 周、大きさ 1/n、前の玉の上に乗る）
#   持ち主 12/23「おもろ。ショートかして」
#   ちがい：1周＝6秒。1個めと同時に2個めが育ち始める。動画は山場の2秒あとから始まり、終わりの2秒前に山場が来る
#   python3 tools/onjikken3_short.py [stills|audio|all]
import math, os, sys, subprocess, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import onjikken as O, onjikken3 as M, enaccent as EA
T, SR, FPS, NV = M.T, M.SR, 60, 8; W, H = 1080, 1920; O.W, O.H = M.W, M.H = W, H
CYC, PEAK, DUR, OFF = 6.0, 42.0, 48.0, 44.0; M.CYC, M.PEAK, M.DUR, M.CHL = CYC, PEAK, DUR, 1.5; NF = int(DUR * FPS)
def grow(i, t):
    t = np.asarray(t, float) % DUR
    if i == 0: return np.ones_like(t)
    b = PEAK + .5 + (NV - 1 - i) * .42; return M.sst((i - 1) * CYC, i * CYC, t) * (1 - M.sst(b, b + 2.3, t))
def live(i, te): u = (te + 1e-6) % DUR; return i == 0 or ((i - 1) * CYC + .5 < u <= PEAK + .1)
M.grow, M.live = grow, live; M.EV = sorted((k * CYC / (i + 1), i) for i in range(NV) for k in range(8 * (i + 1)) if live(i, k * CYC / (i + 1)))
M.K.CANON = M.K.CANON[4:] + M.K.CANON[:4]; M.MEL = M.MEL[4:] + M.MEL[:4]      # 進行の頭をずらし、山場（42秒）でDに着く
M.ZK, M.ZP = .10, (0, 0); M.R1 = 146.0; M.REACH = M.R1 * float((1 / M.N).sum()); M.CX0, M.AX0, M.VX = 228, 806, 74.0; M.LY = lambda i: 1150 + 38 * i
GOLD, INK, SUB = (255, 214, 128), (246, 238, 226), (196, 186, 172); FM = functools.lru_cache(None)(lambda s: ImageFont.truetype("bigface/fonts/ZenKakuGothicNew-Medium.ttf", s))
CH = ["G", "D", "G", "A", "D", "A", "Bm", "F#m"]
@functools.lru_cache(64)
def words(n, c):
    p = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(p); t = lambda y, s, f, col: d.text((W / 2, y), s, font=f, fill=col, anchor="mm")
    t(196, "前の玉の上に次の玉を乗せていく", T.fnt(60), GOLD); t(280, "8個乗せると波はどんな形になる？", T.fnt(54), INK); t(372, f"いま乗っている玉は{n}個", FM(40), SUB)
    t(1548, f"いまの和音  {CH[c]}", FM(40), SUB); t(1700, "3番目の玉は1番目の3倍の速さで回り大きさは3分の1になる", FM(33), SUB); b = p.getbbox(); return p
def frame(fi):
    v = (fi / FPS) % DUR; t = (v + OFF) % DUR; im = Image.fromarray(M.frame(int(round(t * FPS)))); n = sum(float(grow(i, t)) > .5 for i in range(NV)); w = words(n, int((t + 1e-6) // 1.5) % 8); im.paste(w, (0, 0), w); d = ImageDraw.Draw(im)
    EA.draw(d, W, "PACHELBEL CANON IN D", "WHAT SHAPE WILL THE WAVE TAKE?", f"CIRCLES  {n}  /  8", v / (DUR - 2), math.exp(-(t % 1.5) / .3), t % CYC, 118, 446, 1624); return np.asarray(im)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_onjikken3_short"; os.makedirs(BD, exist_ok=True); print("発音", len(M.EV), "縦線", M.CX0 + M.REACH)
    if cmd in ("audio", "all"):
        M.audio(f"{BD}/a0.wav"); y = np.fromfile(f"{BD}/a0.wav.f32", np.float32).reshape(-1, 2); np.roll(y, -int(OFF * SR), 0).tofile(f"{BD}/a.f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", f"{BD}/a.f32", f"{BD}/a.wav"], check=True)
    if cmd == "stills":
        for n, v in enumerate((0, 2, 5, 14, 24, 35, 45.9, 46.4)): Image.fromarray(frame(int(round(v * FPS)))).save(f"{BD}/s{n}.jpg", quality=92)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%d.jpg", "-vf", "scale=540:-1,tile=4x2:padding=6", "-frames:v", "1", f"{BD}/m.jpg"]); sys.exit()
    if cmd == "all":
        out = "output/onjikken3_short_ja.mp4"; ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{BD}/a.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-g", "600", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        for fi in range(NF): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait(); print("書き出し", out)
