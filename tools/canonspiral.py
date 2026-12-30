# canonspiral.py — 螺旋階段の木琴。玉は跳ねずに転がり、段を落ちた瞬間に鳴る。12/30 持ち主「坂で気になったのはバウンドが陳腐化すること」「転がる球で段々にするか。ようは螺旋階段のような」
#   きまり：板は1枚ごとに同じだけ低い（段）。玉は同じ速さで転がり、段のふちから落ちて次の板に着いた瞬間に鳴る。板の長さ＝音の長さ
#   まん中の高いところから外へ下る（すりばちの逆）。段が深くても全部の板が見える
#   使い方: python3 tools/canonspiral.py still out.jpg 秒,秒 / part A B out.mp4
import os, sys, math, types
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "canonbowl.py")).read()
A = "rr = ROUT - PIT * th / (2 * math.pi)"; B = "def hgt(s): return HT * (1 - s / LT) + 26"; Cc = "return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)"; D = "2600.0, 2130.0, 1010.0"
assert all(x in src for x in (A, B, Cc, D))
src = src.replace(A, "rr = 110.0 + PIT * th / (2 * math.pi)").replace(B, "STEP = 8.0\ndef hgt(s): return 26 + STEP * (NK - 1 - np.clip(np.searchsorted(VEL * TK[:NK], np.asarray(s, float) + 1e-6, 'right') - 1, 0, NK - 1))").replace(Cc, "return T.to_frame(np.clip(buf, 0, 1), None, grain=fi)").replace(D, "2600.0, 1900.0, 1090.0")
M = types.ModuleType("cb"); M.__file__ = os.path.join(HERE, "canonbowl.py"); exec(compile(src.split('if __name__ == "__main__":')[0], "canonbowl.py", "exec"), M.__dict__)
W, H, Q = M.W, M.H, M.Q
GF = 3200.0; TF = math.sqrt(2 * M.STEP / GF); HK = np.array([float(M.hgt(M.VEL * M.TK[k])) for k in range(M.NK)])
def ball(tau):      # 転がるだけ。段のふちを TF 秒前に離れ、落ちて、音の時刻ちょうどに次の板へ着く
    tt = tau + TF; NK, TK = M.NK, M.TK
    if tt < 0: x, z = M.plan(0.0); return float(x), HK[0] + M.STEP + .5 * M.G * tt * tt, float(z), 1.0, 9.0, HK[0]
    x, z = M.plan(M.VEL * tt); x, z = float(x), float(z)
    if tt >= M.ONE: e = tt - M.ONE; y = HK[-1] - .5 * M.G * e * e; return x, y, z, max(0.0, min(1, (y + 150) / 90)), e, None
    j = min(NK - 1, int(np.searchsorted(TK, tt, "right")) - 1); e = tt - TK[j]; jl = min(NK - 1, max(0, int(np.searchsorted(TK, tau, "right")) - 1))
    return x, HK[j] + max(0.0, M.STEP - .5 * GF * e * e), z, 1.0, max(0.0, tau - TK[jl]), HK[j]
M.ball = ball
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
def fser(sz):
    i = next((i for i in range(8) if "JP" in " ".join(ImageFont.truetype(SERIF, 20, index=i).getname())), 0); return ImageFont.truetype(SERIF, sz, index=i)
def frame(t):
    img = Image.fromarray(np.asarray(M.frame(int(round(t * M.FPS))))).convert("RGBA"); d = ImageDraw.Draw(img, "RGBA"); left = M.ENT[2] - t
    if left > 0:
        f1, f2 = fser(44), fser(84); s1, s2, s3 = "3つそろうまであと", str(int(math.ceil(left))), "秒"
        w = d.textlength(s1, font=f1) + d.textlength(s2, font=f2) + d.textlength(s3, font=f1) + 16; x = W / 2 - w / 2
        d.text((x, 250), s1, font=f1, fill=(236, 226, 205, 255), anchor="ls"); x += d.textlength(s1, font=f1) + 8
        d.text((x, 250), s2, font=f2, fill=(222, 186, 110, 255), anchor="ls"); x += d.textlength(s2, font=f2) + 8
        d.text((x, 250), s3, font=f1, fill=(236, 226, 205, 255), anchor="ls")
    fe = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 24)
    d.text((W / 2, 1730), "SAME STAIRS  ·  THREE BALLS", font=fe, fill=(190, 178, 160, 255), anchor="mm")
    return img.convert("RGB")
if __name__ == "__main__":
    if sys.argv[1] == "still":
        ims = [frame(float(x)) for x in sys.argv[3].split(",")]; s = Image.new("RGB", (W * len(ims) + 30 * (len(ims) - 1), H), (20, 16, 14))
        for i, im in enumerate(ims): s.paste(im, (i * (W + 30), 0))
        s.resize((int(s.width * 1100 / H), 1100), Image.LANCZOS).save(sys.argv[2], quality=90)
    elif sys.argv[1] == "part":
        import subprocess
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(M.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(np.asarray(frame(fi / M.FPS)).tobytes())
        ff.stdin.close(); ff.wait()
