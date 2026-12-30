# canonfive.py — カノンの坂に玉を5つ（2小節ずつ遅れ）。12/30 視聴者コメント「理論上はセブンスやナインスコードも合わせて球5個でも成立する」→ 持ち主「試してみようか」
#   最初のカノン坂（canonbowl.py、曲の頭の5節・24秒ぶんの坂）をそのまま使い、玉だけ5つにする。5つそろうのは19.2秒目、そこから4.8秒間は5節ぶんが同時に鳴る
#   使い方: python3 tools/canonfive.py still out.jpg 秒,秒 / part A B out.mp4 / wav out.wav [taper]
import os, sys, math, types
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
# INF=1：終わらない版（12/30 持ち主「これ無限カノンできるじゃん」）。2小節ごとに新しい玉が1つ入り、いちばん古い玉が穴へ落ちる。坂の上にはいつも5つ。
#   玉は6つを使い回す（1つは落ちてから次に入るまでの待ち）。28.8秒でひと回りし、5つそろってからは2小節ぶんの響きがくり返す
INF = bool(os.environ.get("INF"))
src = open(os.path.join(HERE, "canonbowl.py")).read(); NB = 6 if INF else 5
for a, b in [("ROUT, PIT, VEL, HT, RB, G = 477.0", "ENT = [4.8 * i for i in range(%d)]; LOOP = (4.8 * len(ENT) if INFV else ONE + ENT[-1] + 3.0); NF = int(round(LOOP * FPS))\nROUT, PIT, VEL, HT, RB, G = 477.0" % NB),
             ("def klen(m): return 100 * 2 ** (-(m - 59) / 17.0)", "def klen(m): return 80 * 2 ** (-(m - 71) / 120.0)"),      # 12/30 持ち主「いたがボコボコなってるの気になる」→ 板の幅をほぼそろえる（長尺で決めた形と同じ考え。輪のふちがなめらかになる）
             ("BCOL = [C.col(0), C.col(4.5), C.col(9)]", "BCOL = [C.col(12.0 * i / %d) for i in range(%d)]" % (NB, NB)), ("for b in range(3):", "for b in range(%d):" % NB),
             ("for b, b2 in ((0, 1), (1, 2), (2, 0)):", ("for b, b2 in [(i, (i + 1) %% %d) for i in range(%d)]:" % (NB, NB)) if INF else "for b, b2 in [(i, i + 1) for i in range(%d)]:" % (NB - 1)), ("return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)", "return T.to_frame(np.clip(buf, 0, 1), None, grain=fi)")]:
    assert a in src, a[:40]; src = src.replace(a, b, 1)
# ENDT=<秒>：その時刻より後には新しい玉を入れない（12/30 持ち主「無限カノンも最初だけは1個ずつでいい。終わりは1つになっていい」）。坂の上の玉が1つずつ減り、最後の1つが弾き終えて落ちる
ENDT = float(os.environ["ENDT"]) if os.environ.get("ENDT") else None
src = src.replace("ENT = [4.8 * i", "INFV = %r; ENDT = %r; ENT = [4.8 * i" % (INF, ENDT), 1)
if INF:
    for a, b in [("t = (fi % NF) / FPS", "t = fi / FPS"), ("tau = (t - ENT[b]) % LOOP", "tau = ((t - ENT[b]) % LOOP if t >= ENT[b] - .62 else -9.0)"), ("if tau > ONE + .5: continue", "if tau > ONE + .5 or tau < -.7 or (ENDT is not None and t - tau > ENDT + 1e-6): continue")]: assert a in src, a; src = src.replace(a, b, 1)
LAND = bool(os.environ.get("LAND"))      # LAND=1：横長 1920x1080（長尺「エンドレス・カノン」用）。坂の大きさは同じで、画面のまん中に置く
if LAND:
    for a, b in [("W, H, FPS = 1080, 1920, 60", "W, H, FPS = 1920, 1080, 60"), ("2600.0, 2130.0, 1010.0", "2600.0, 2130.0, 585.0")]: assert a in src, a; src = src.replace(a, b, 1)
M = types.ModuleType("cb"); M.__file__ = os.path.join(HERE, "canonbowl.py"); exec(compile(src.split('if __name__ == "__main__":')[0], "canonbowl.py", "exec"), M.__dict__)
if LAND: import trendkit as _T; _T.W, _T.H = 1920, 1080; _T._GR = None      # 粒（to_frame）も横長にする。canonbowl の読みこみが済んでから
W, H, Q = M.W, M.H, M.Q; SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
def fser(sz):
    i = next((i for i in range(8) if "JP" in " ".join(ImageFont.truetype(SERIF, 20, index=i).getname())), 0); return ImageFont.truetype(SERIF, sz, index=i)
def frame(t):
    img = Image.fromarray(np.asarray(M.frame(int(round(t * M.FPS))))).convert("RGB"); d = ImageDraw.Draw(img); left = M.ENT[4] - t
    if left > 0:
        f1, f2 = fser(44), fser(84); s1, s2, s3 = "5つそろうまであと", str(int(math.ceil(left))), "秒"; x = W / 2 - (d.textlength(s1, font=f1) + d.textlength(s2, font=f2) + d.textlength(s3, font=f1) + 16) / 2
        yc = 150 if LAND else 250; d.text((x, yc), s1, font=f1, fill=(236, 226, 205), anchor="ls"); x += d.textlength(s1, font=f1) + 8; d.text((x, yc), s2, font=f2, fill=(222, 186, 110), anchor="ls"); x += d.textlength(s2, font=f2) + 8; d.text((x, yc), s3, font=f1, fill=(236, 226, 205), anchor="ls")
    d.text((W / 2, 1020 if LAND else 1730), ("ENDLESS CANON  ·  A NEW BALL EVERY TWO BARS" if LAND else "A NEW BALL EVERY TWO BARS  ·  IT NEVER ENDS" if INF else "SAME SLOPE  ·  FIVE BALLS  ·  TWO BARS APART"), font=ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 24), fill=(190, 178, 160), anchor="mm"); return img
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
    else:
        import trendkit as T
        taper = len(sys.argv) > 3; a = T.Audio(M.ONE + M.ENT[-1] + 3, mat="rosewood", max_same=8, window=.012)      # taper：あとから入る玉ほど小さく（1, .9, .8, .68, .56）
        if INF:
            D = float(sys.argv[3]); a = T.Audio(D + 3, mat="rosewood", max_same=8, window=.012); taper = False
        for b in range(NB):
            g = (1, .9, .8, .68, .56)[b] if taper else 1.0
            for n in range(int((float(sys.argv[3]) if INF else 0) // M.LOOP) + 1 if INF else 1):
              for k in range(M.NK):
                if INF and (M.ENT[b] + n * M.LOOP + M.TK[k] >= float(sys.argv[3]) or (ENDT is not None and M.ENT[b] + n * M.LOOP > ENDT + 1e-6)): continue
                a.note(M.ENT[b] + n * M.LOOP + M.TK[k], int(M.MID[k]), vel=g * (.70 if M.DUR[k] >= Q * .5 else .58 if M.DUR[k] >= Q * .25 else .50), pan=.28 + .11 * b, mat="rosewood")
        a.write(sys.argv[2], room=(.07, .7), under=None, target_rms=.13)
