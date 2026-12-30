# canoncrab2.py — 蟹のカノンの板をまっすぐ2列に並べる版。12/30 持ち主「板を綺麗に並べたい」
#   曲をまん中で折って2列にする。左の列＝前半、右の列＝後半。2つの玉はいつも同じ高さで並んで進み、手前の端で入れかわる。板の幅＝音の高さ（木琴と同じ）
# もとの説明: canoncrab.py — 蟹のカノンを木琴の道で。道は1本、玉は2つ。1つは外から内へ、1つは内から外へ、同じ板を逆の順に踏む。12/30 持ち主「音だけ出してもな」→ 絵つきの試作
#   canonbowl.py の道と描き方を借りる（道は平ら。坂にすると片方が上りになるため）。音符は tools/crab.py（記憶から起こした物。楽譜との照合はまだ）
#   休符は音の出ない板として置いてある（1枚だけ）
#   使い方: python3 tools/canoncrab.py still out.jpg 秒,秒 / part A B out.mp4 / wav out.wav
import os, sys, math, types
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crab as CR, canonroad as _R
E = .21; PL = []; t = 0                                  # 板：(始まり, 長さ, 音, 鳴るか)。休符も板にする
for s, d, m in CR.NOTES:
    if s > t: PL.append((t, s - t, 59, False))
    PL.append((s, d, m, True)); t = s + d
F = types.SimpleNamespace(); F.NK = len(PL); F.TK = np.array([p[0] * E for p in PL] + [CR.TOT * E]); F.DUR = np.array([p[1] * E for p in PL]); F.MID = np.array([p[2] for p in PL]); F.ONE = CR.TOT * E; F.LOOP = F.ONE + 6; F.NF = int(round(F.LOOP * 60)); F.Q = E * 2; F.ENT = [0.0, 0.0, 0.0]; F.shade = _R.shade
src = open(os.path.join(HERE, "canonbowl.py")).read()
for a, b in [("import canonroad as R", "R = FAKE"), ("ROUT, PIT, VEL, HT, RB, G = 477.0, 104.0, 250.0, 215.0, 19.0, 2400.0", "ROUT, PIT, VEL, HT, RB, G = 477.0, 104.0, 92.0, 0.0, 19.0, 2400.0; XC = 150.0"), ("EL = math.radians(48)", "EL = math.radians(64)"), ("2600.0, 2130.0, 1010.0", "2600.0, 2500.0, 930.0"), ("def klen(m): return 100 * 2 ** (-(m - 59) / 17.0)", "def klen(m): return 250 * 2 ** (-(m - 59) / 17.0)"),
             ("    t = np.interp(s, CUM, th); r = np.interp(s, CUM, rr) + off; return r * np.cos(A0 + t), r * np.sin(A0 + t)", "    s = np.asarray(s, float); h = LT / 2; left = s < h - 1e-6; return np.where(left, -XC + off, XC - off), np.where(left, -h / 2 + s, h / 2 - (s - h))"),
             ("for b in range(3):", "for b in range(2):"), ("x, y, z, al, e, gh = ball(tau)", "x, y, z, al, e, gh = (ball(tau) if b == 0 else rball(tau))"),
             ("taus.append(tau); ee = tau - TK[:NK]", "(taus.append(tau) if b == 0 else None); ee = tau - (TK[:NK] if b == 0 else ONE - TK[1:NK + 1])"),
             ("return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)", "return T.to_frame(np.clip(buf, 0, 1), None, grain=fi)"),
             ("def dips(taus):", "def rball(u):      # 逆向きの玉。板 j のまん中に ONE-TK[j+1] で着き、板 j-1 へ跳ぶ\n    if u < 0: return PK[-1, 0], PK[-1, 2] + .5 * G * u * u, PK[-1, 1], 1.0, 9.0, PK[-1, 2]\n    w = ONE - u\n    if w <= 0: return PK[0, 0], PK[0, 2] + .5 * G * .3 * (-w) - .5 * G * w * w, PK[0, 1], max(0.0, 1 + w / .5), -w, None\n    j = min(NK - 1, max(0, int(np.searchsorted(TK, w, 'left')) - 1)); e = TK[j + 1] - w; D = DUR[j]; q = PK[j] + (PK[max(0, j - 1)] - PK[j]) * (e / D); return q[0], q[2] + .5 * G * e * (D - e), q[1], 1.0, e, q[2]\ndef dips(taus):")]:
    assert a in src, a[:50]; src = src.replace(a, b)
M = types.ModuleType("cb"); M.__file__ = os.path.join(HERE, "canonbowl.py"); M.FAKE = F; exec(compile(src.split('if __name__ == "__main__":')[0], "canonbowl.py", "exec"), M.__dict__)
W, H = M.W, M.H
def frame(t):
    img = Image.fromarray(np.asarray(M.frame(int(round(t * M.FPS))))).convert("RGB"); d = ImageDraw.Draw(img); fe = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 24)
    d.text((W / 2, 1730), "ONE MELODY  ·  FORWARD AND BACKWARD  ·  AT THE SAME TIME", font=fe, fill=(190, 178, 160), anchor="mm"); return img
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
        a = T.Audio(F.ONE + 3, mat="rosewood", max_same=8, window=.012)
        for v, pan in ((CR.NOTES, .34), (CR.BACK, .66)):
            for s, d, m in v: a.note(s * E, m, vel=(.72 if d >= 4 else .64 if d >= 2 else .54), pan=pan, mat=("rosewoodlong" if d >= 4 else "rosewood"))
        a.write(sys.argv[2], room=(.07, .7), under=None, target_rms=.13)
