# canonpyr.py — 坂のカノンに低音を「4つ目の頂点」として足す試作。12/30 持ち主「根底に流れる伴奏的なニュアンスが出せれば。三角形が三角錐になるみたいなイメージ」
#   3つの玉を結ぶ三角形はそのまま。低音はまん中の軸の上にある1つの点で、高さ＝音の高さ（低い音ほど低い）。3つの玉と線で結ぶと三角錐になる。
#   点（低音だけ）→ 線（玉1つ）→ 面（玉2つ）→ 立体（玉3つ）と、声がふえるたびに形の次元が上がる
#   使い方: python3 tools/canonpyr.py still out.png 秒[,秒…]
import os, sys, math, types
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "canonbowl.py")).read()
assert "return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)" in src
src = src.replace("return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)", "return T.to_frame(np.clip(buf, 0, 1), None, grain=fi)")
M = types.ModuleType("cb"); M.__file__ = os.path.join(HERE, "canonbowl.py"); exec(compile(src.split('if __name__ == "__main__":')[0], "canonbowl.py", "exec"), M.__dict__)
import trendkit as T
Q, W, H = M.Q, M.W, M.H
BASS = [50, 45, 47, 42, 43, 38, 43, 45]; LEAD = 8 * Q; ENT = [LEAD + e for e in M.ENT]
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
def fser(sz):
    i = next((i for i in range(8) if "JP" in " ".join(ImageFont.truetype(SERIF, 20, index=i).getname())), 0); return ImageFont.truetype(SERIF, sz, index=i)
def apex_h(t):
    # 低音の点の高さ。音の高さで決まる（レ2=いちばん低い … レ3=いちばん高い）。音が変わるときは 0.18秒でなめらかに移る
    hh = lambda m: 330 + (m - 38) * 26.0
    k = int(t / Q); u = (t / Q) % 1.0; a, b = hh(BASS[(k - 1) % 8]), hh(BASS[k % 8]); s = min(1.0, u * Q / .18); s = s * s * (3 - 2 * s)
    return a + (b - a) * s if t >= Q else b
def still(path, t):
    tl = t - LEAD; fr = M.frame(int(round(max(0.0, tl) * M.FPS)))
    img = Image.fromarray(np.asarray(fr)).convert("RGBA")
    if tl < 0:      # 低音だけの2小節：坂には玉がいない。frame(0) の玉は入りの直前なので、そのまま使う
        pass
    ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    ax, ay, s = M.proj(0, apex_h(t), 0); pts = []
    for b in range(3):
        tau = tl - M.ENT[b]
        if tau < 0 or tau > M.ONE: continue
        x, y, z, al, e, gh = M.ball(tau); X, Y, _ = M.proj(x, y + M.RB, z); pts.append((float(X), float(Y)))
    k = int(t / Q); u = (t / Q) % 1.0; glow = math.exp(-u * 4)
    for (X, Y) in pts: d.line([ax * 2, ay * 2, X * 2, Y * 2], fill=(255, 240, 212, int(170 + 70 * glow)), width=5)
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    r = M.RB * float(s) * .95; sp = T.sprite((150, 180, 210), r); arr = (np.clip(sp, 0, 1) * 255).astype(np.uint8)
    spi = Image.fromarray(arr, "RGBA"); img.alpha_composite(spi, (int(ax - spi.width / 2), int(ay - spi.height / 2)))
    d = ImageDraw.Draw(img, "RGBA"); left = ENT[2] - t
    if left > 0:
        f1, f2 = fser(44), fser(84); s1, s2, s3 = "4つそろうまであと", str(int(math.ceil(left))), "秒"
        w = d.textlength(s1, font=f1) + d.textlength(s2, font=f2) + d.textlength(s3, font=f1) + 16; x = W / 2 - w / 2
        d.text((x, 250), s1, font=f1, fill=(236, 226, 205, 255), anchor="ls"); x += d.textlength(s1, font=f1) + 8
        d.text((x, 250), s2, font=f2, fill=(222, 186, 110, 255), anchor="ls"); x += d.textlength(s2, font=f2) + 8
        d.text((x, 250), s3, font=f1, fill=(236, 226, 205, 255), anchor="ls")
    return img.convert("RGB")
def plain(t):
    # 12/30 持ち主「音と動画欲しい」→ 低音は音だけ。絵は坂のショートのまま（物も線も足さない）。日本語は「3つそろうまであと◯秒」だけ
    tl = t - LEAD
    # くり返しをやめて1回だけ流す（低音だけの2小節は、坂に玉がいない）
    M.LOOP = 1000.0; M.NF = int(1000 * M.FPS)
    fi = int(round((tl if tl >= 0 else tl + M.LOOP) * M.FPS)) % M.NF
    img = Image.fromarray(np.asarray(M.frame(fi))).convert("RGBA"); d = ImageDraw.Draw(img, "RGBA"); left = ENT[2] - t
    if left > 0:
        f1, f2 = fser(44), fser(84); s1, s2, s3 = "3つそろうまであと", str(int(math.ceil(left))), "秒"
        w = d.textlength(s1, font=f1) + d.textlength(s2, font=f2) + d.textlength(s3, font=f1) + 16; x = W / 2 - w / 2
        d.text((x, 250), s1, font=f1, fill=(236, 226, 205, 255), anchor="ls"); x += d.textlength(s1, font=f1) + 8
        d.text((x, 250), s2, font=f2, fill=(222, 186, 110, 255), anchor="ls"); x += d.textlength(s2, font=f2) + 8
        d.text((x, 250), s3, font=f1, fill=(236, 226, 205, 255), anchor="ls")
    fe = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 24)
    d.text((W / 2, 1730), "SAME SLOPE  ·  THREE BALLS  ·  ONE BASS LINE", font=fe, fill=(190, 178, 160, 255), anchor="mm")
    return np.asarray(img.convert("RGB"))
MAIN = __name__ == "__main__"
if MAIN and sys.argv[1] == "info":
    print("ONE", M.ONE, "LOOP", M.LOOP, "ENT", M.ENT, "空のとき", (M.ENT[2] + M.ONE + .5, M.LOOP - .62)); sys.exit()
if MAIN and sys.argv[1] == "part":
    import subprocess
    a_, b_, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(M.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a_, b_): ff.stdin.write(plain(fi / M.FPS).tobytes())
    ff.stdin.close(); ff.wait(); sys.exit()
if __name__ == "__main__":
    ts = [float(x) for x in sys.argv[3].split(",")]; ims = [still(None, t) for t in ts]
    s = Image.new("RGB", (W * len(ims) + 30 * (len(ims) - 1), H), (20, 16, 14))
    for i, im in enumerate(ims): s.paste(im, (i * (W + 30), 0))
    s.resize((int(s.width * 960 / H), 960), Image.LANCZOS).save(sys.argv[2], quality=90)
