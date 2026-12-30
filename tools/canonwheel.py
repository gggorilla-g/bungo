# canonwheel.py — 坂そのものを和音のルーレットにする試作（渦の1周＝2小節。同じ和音の板が同じ方角に並び、3つの玉はいつも同じ方角＝1本の針になる）。12/30 持ち主「和音のルーレットみたいなのが回転して…」「やってみて」
# もとは canonchord.py — 12/30 持ち主「価値があるのは音楽理論を視覚化したところ」「それで作って」
#   カノンの和音は1拍ごとに変わり、8拍（2小節）でひと回りする：レ・ラ・シm・ファ♯m・ソ・レ・ソ・ラ（種類は5つ）。
#   玉のずれも2小節なので、3つの玉はどの瞬間も同じ和音の板の上にいる＝重ねても濁らない理由が色で見える。
#   色は茶色の濃淡だけ（こげ茶〜アイボリーの5段）。物は足さない
#   使い方: python3 tools/canonchord.py still out.jpg 秒,秒 / part A B out.mp4
import os, sys, math, types
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "canonbowl.py")).read()
OLD = "u = min(1, max(0, (MID[k] - 59) / 24)); tone = np.array([.66, .43, .26], np.float32) * (1 - u) + np.array([.95, .80, .56], np.float32) * u"
assert OLD in src and "return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)" in src
src = src.replace(OLD, "tone = CHCOL[CHORD[int(TK[k] / Q + 1e-6) % 8]]")
src = src.replace("return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)", "return T.to_frame(np.clip(buf, 0, 1), None, grain=fi)")
A = "ROUT, PIT, VEL, HT, RB, G = 477.0, 104.0, 250.0, 215.0, 19.0, 2400.0"; B = "CUM -= np.interp(0, th, CUM)"; Cc = "th = np.linspace(-.9, 2 * math.pi * 3.6, 80000)"; D = "def klen(m): return 100 * 2 ** (-(m - 59) / 17.0)"; E = "2600.0, 2130.0, 1010.0"
assert all(x in src for x in (A, B, Cc, D, E))
src = src.replace(A, "ROUT, PIT, VEL, HT, RB, G = 600.0, 90.0, 250.0, 215.0, 19.0, 2400.0").replace(Cc, "th = np.linspace(-.9, 2 * math.pi * 5.3, 80000)").replace(B, "CUM = VEL * 8 * Q * th / (2 * math.pi)").replace(D, "def klen(m): return 80 * 2 ** (-(m - 59) / 17.0)").replace(E, "2600.0, 1740.0, 1010.0")
src = src.replace("def klen(m):", "CHORD = [0, 1, 2, 3, 4, 0, 4, 1]\nCHCOL = [np.array(c, np.float32) for c in [(.80, .64, .44), (.58, .40, .25), (.42, .28, .17), (.69, .50, .32), (.93, .84, .67)]]\ndef klen(m):", 1)
M = types.ModuleType("cb"); M.__file__ = os.path.join(HERE, "canonbowl.py"); exec(compile(src.split('if __name__ == "__main__":')[0], "canonbowl.py", "exec"), M.__dict__)
W, H, Q = M.W, M.H, M.Q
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
    d.text((W / 2, 1730), "ONE TURN  ·  EIGHT CHORDS  ·  THREE BALLS", font=fe, fill=(190, 178, 160, 255), anchor="mm")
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
