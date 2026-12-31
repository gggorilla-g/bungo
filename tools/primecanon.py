# -*- coding: utf-8 -*-
# 素数カノン（12/31 持ち主「素数と絡めてオリジナルのカノン作ってみて」）
#   しくみ：同じ旋律を4個の玉が弾く。ちがうのは1音の長さだけで、2拍・3拍・5拍・7拍（素数）。
#           4個が同時に着地するのは 2×3×5×7＝210拍に1回だけ。210拍で動画が1周し、終わりがはじまりにつながる。
#   絵：らせん階段（ユニバースの見た目）。1周＝30拍（2×3×5）。レーンは4本で、板の長さがその玉の1音の長さ。
#       2・3・5のレーンは毎周おなじ所に継ぎ目が来る（たてにそろう）。7のレーンだけ毎周2拍ずつずれ、7周でそろう。
#   旋律：自作（Claude が書いた）。ニ長調の5音音階（レ ミ ファ# ラ シ）だけを使うので、どうずれても半音でぶつからない。
#   音：鉄の板（kalimba の iron）。小数のまま合成、リミッターなし
#   使い方： python3 tools/primecanon.py info ／ wav out.wav ／ still out.jpg 0,20,40 ／ part A B out.mp4
import os, sys, math, colorsys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SNPH", "7"); os.environ.setdefault("SNB", "4"); os.environ["NOCAP"] = "1"
import canonpolesteps as M
T, S = M.T, M.S
from PIL import Image, ImageDraw
W, H, FPS = 1080, 1920, int(os.environ.get("EFPS", 60))
PR = [2, 3, 5, 7]; LCM = 210; TURN = 30
# 12/31 持ち主「リズムの違いが出ないとメリハリがない」→ 1拍を .27→.18 秒に速める（1周 37.8 秒）。玉ごとに音色と強さを変える：2拍＝鉄の高い音を軽く、3拍＝木、5拍＝鉄の長い音、7拍＝木の低い音を強く。左右にも広げる
BEAT = float(os.environ.get("PBEAT", ".18")); LOOP = LCM * BEAT
SCALE = [0, 2, 4, 7, 9]
MEL = [5, 4, 3, 2, 3, 4, 5, 7, 6, 5, 4, 3, 4, 5, 3, 2,  3, 5, 4, 3, 2, 1, 2, 0, 2, 3, 4, 5, 4, 3, 5, 7,  8, 7, 5, 7, 6, 5, 4, 5, 3, 4, 5, 7, 5, 4, 3, 2,
       5, 4, 3, 2, 3, 4, 5, 7, 8, 7, 6, 5, 7, 5, 4, 3,  2, 3, 5, 4, 3, 2, 1, 0, 1, 2, 3, 5, 4, 5, 7, 8,  9, 8, 7, 5, 6, 5, 4, 3, 5, 4, 3, 2, 1, 2, 3, 5,  4, 3, 2, 1, 2, 3, 1, 0, 0]
assert len(MEL) == 105
OCT = {2: 12, 3: 0, 5: -12, 7: -24}
def midi(p, n): d = MEL[n]; return 62 + 12 * (d // 5) + SCALE[d % 5] + OCT[p]
# レーン：速い玉ほど外
LANE = {2: (338, 408), 3: (262, 330), 5: (186, 254), 7: (110, 178)}
RISE, TKN, EL = 250.0, 14.0, math.radians(27); SE, CE = math.sin(EL), math.cos(EL); SC, DIST, CY0 = 1.0, 1700.0, 1060.0
DTH = 2 * math.pi / TURN; TV = math.pi / 2 - .62; HMAX = 44.0; G = 1700.0
DCOL = [np.array(colorsys.hsv_to_rgb(h, .50, 1.0), np.float32) for h in (.58, .36, .76, .02, .11)]      # 音階の5つの音の色
def view(rel, r, y, camy):      # rel：玉の列から見た角（拍）→ 画面
    a = TV + rel * DTH; x = r * math.cos(a); z = r * math.sin(a); yy = y - camy; up = yy * CE - z * SE; dep = yy * SE + z * CE; s = DIST / (DIST - dep); return W / 2 + x * SC * s, CY0 - up * SC * s, dep, s
def hgt(b): return -RISE * b / TURN
SPR = None
def sprite(rad):
    n = int(rad * 2 + 6); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); c = (n - 1) / 2; d = np.hypot(xx - c, yy - c); a = np.clip(rad - d + .5, 0, 1); sh = np.clip(1 - np.hypot(xx - c + rad * .3, yy - c + rad * .35) / (rad * 1.5), 0, 1); col = (.55 + .45 * sh)[..., None] * np.array([.96, .94, .91], np.float32); return col, a
def blit(buf, x, y, rad, al=1.0):
    col, a = sprite(rad); n = a.shape[0]; x0 = int(round(x - n / 2)); y0 = int(round(y - n / 2)); a0, b0, a1, b1 = max(0, x0), max(0, y0), min(W, x0 + n), min(H, y0 + n)
    if a1 <= a0 or b1 <= b0: return
    aa = (a[b0 - y0:b1 - y0, a0 - x0:a1 - x0] * al)[..., None]; q = buf[b0:b1, a0:a1]; q[:] = q * (1 - aa) + col[b0 - y0:b1 - y0, a0 - x0:a1 - x0] * aa
FB, FS, FC, F3 = S.fser(62), S.fser(27), S.fser(24), S.fser(26)
CAPS = [(.5, 6.5, "FOUR MARBLES", "one melody"), (7.2, 14.5, "EACH NOTE LASTS", "2, 3, 5 or 7 beats"), (15.2, 23.0, "PRIME NUMBERS", "share no common beat"), (23.8, 32.0, "2 × 3 × 5 × 7", "= 210 beats"), (32.8, 41.0, "THREE LANES REPEAT", "every turn"), (41.8, 49.5, "THE SEVEN LANE", "drifts for 7 turns"), (50.3, 56.2, "THEN ALL FOUR", "land together")]
def frame(fi):
    t = (fi / FPS) % LOOP; b = t / BEAT; buf = M.BG.copy(); camy = hgt(b) + .9 * RISE; items = []
    for p in PR:
        r1, r2 = LANE[p]; rm = (r1 + r2) / 2; n0 = int(math.floor(b / p))
        for n in range(n0 - int(2.2 * TURN / p) - 1, n0 + int(2.6 * TURN / p) + 2):
            bs = n * p; y = hgt(bs + p / 2)
            if abs(y - camy) > 2.3 * RISE: continue
            e = (b - bs) * BEAT; lit = math.exp(-e / .30) if 0 <= e < 1.6 else 0.0; dip = 5 * math.exp(-e / .13) * math.cos(2 * math.pi * e / .26) if 0 <= e < .9 else 0.0
            items.append((view(bs + p / 2 - b, rm, y, camy)[2], 0, (p, n, bs, y - dip, lit)))
        # 玉
        e = (b - n0 * p) * BEAT; D = p * BEAT; u = e / D; y0 = hgt(n0 * p + p / 2); y1 = hgt(n0 * p + p + p / 2); yb = y0 + (y1 - y0) * u + 4 * min(G * D * D / 8, HMAX) * u * (1 - u) + 15
        px, py, dep, s = view(0, rm, yb, camy); items.append((dep + 1, 1, (px, py, s)))
    for dep, kind, d in sorted(items, key=lambda q: q[0]):
        if kind == 1: blit(buf, d[0], d[1], 15 * SC * d[2]); continue
        p, n, bs, y, lit = d; r1, r2 = LANE[p]; c = DCOL[MEL[n % (LCM // p)] % 5]; g = .10; aa = np.linspace(bs + g - b, bs + p - g - b, max(3, int(p * 2.2) + 2))
        f = (.35 + .65 * min(1.0, max(0.0, (dep + 420) / 840))) * min(1.0, max(0.0, (2.3 * RISE - abs(y - camy)) / (.5 * RISE)))
        top = [view(q, r2, y, camy)[:2] for q in aa] + [view(q, r1, y, camy)[:2] for q in aa[::-1]]; bot = [view(q, r2, y - TKN, camy)[:2] for q in aa] + [view(q, r1, y - TKN, camy)[:2] for q in aa[::-1]]
        M.add(buf, bot, c, .05 * f); M.add(buf, top, c, (.16 + lit * .34) * f); M.stroke(buf, top, c * .55 + .45, 2, (.50 + .5 * lit) * f)
        if lit > .02: M.stroke(buf, top, c * .4 + .6, 4, min(1.0, lit) * f)
    im = Image.fromarray((np.clip(buf, 0, 1) * 255).astype(np.uint8)).convert("RGBA"); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
    for a_, b_, t1, t2 in CAPS:
        a_ *= LOOP / 56.7; b_ *= LOOP / 56.7
        if a_ <= t <= b_: al = int(255 * min(1, (t - a_) / .3, (b_ - t) / .3)); M._spaced(dr, W / 2, 292, t1, FS, (206, 204, 222, al), 7); dr.line([(W / 2 - 34, 312), (W / 2 + 34, 312)], fill=(206, 204, 222, int(al * .55)), width=1); dr.text((W / 2, 386), t2, font=FB, fill=(244, 242, 248, al), anchor="ms", stroke_width=2, stroke_fill=(8, 10, 22, int(al * .7)))
    left = LCM - b
    if .3 < t < LOOP - .2: M._spaced(dr, W / 2, 446, f"ALL 4 TOGETHER IN {int(math.ceil(left))} BEATS", FC, (170, 168, 190, 235), 5)
    M._spaced(dr, W / 2, 1728, "PRIME CANON  ·  2  3  5  7", F3, (196, 194, 214, 200), 6)
    return np.asarray(Image.alpha_composite(im, ov).convert("RGB"))
def events():
    ev = []
    for i, p in enumerate(PR):
        for n in range(LCM // p): ev.append((n * p * BEAT, midi(p, n), {2: .40, 3: .60, 5: .62, 7: .85}[p], .18 + .21 * i, {2: "iron", 3: "rosewood", 5: "ironlong", 7: "rosewoodlong"}[p]))
    return ev
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info":
        on = {p: set(range(0, LCM, p)) for p in PR}; cnt = [sum(bt in on[p] for p in PR) for bt in range(LCM)]
        print("LOOP %.2f 秒 / 1拍 %.3f 秒" % (LOOP, BEAT)); print("同時に着く玉の数ごとの拍数", {k: cnt.count(k) for k in range(5)})
        cl = 0
        for bt in range(LCM):
            pc = {midi(p, bt // p) % 12 for p in PR}; cl += any((q + 1) % 12 in pc for q in pc)
        print("半音のぶつかり %.1f%%" % (100 * cl / LCM)); print("音域", {p: (min(midi(p, n) for n in range(LCM // p)), max(midi(p, n) for n in range(LCM // p))) for p in PR})
    if c == "wav":
        import soundfile as sf; K = T.K; SR = T.SR; N = int(SR * (LOOP + 5)); st = np.zeros((N, 2), np.float32)
        for n, (t_, m, vel, pan, mt) in enumerate(sorted(events())):
            x = K.knock(m, vel, mt, n % 7); a0 = int(t_ * SR); k = min(len(x), N - a0); st[a0:a0 + k, 0] += x[:k] * math.cos(pan * math.pi / 2) * vel; st[a0:a0 + k, 1] += x[:k] * math.sin(pan * math.pi / 2) * vel
        st = K.room(st, .07, .7); n_ = int(round(LOOP * SR)); tail = st[n_:n_ + n_]; x = st[:n_].copy(); x[:len(tail)] += tail; x = x * (.89 / np.abs(x).max()); sf.write(sys.argv[2], x, SR, subtype="PCM_24")
    if c == "still":
        for i, tt in enumerate(sys.argv[3].split(",")): Image.fromarray(frame(int(round(float(tt) * FPS)))).save(sys.argv[2].replace(".jpg", f"_{i}.jpg"), quality=92)
    if c == "part":
        import subprocess; a, b = int(sys.argv[2]), int(sys.argv[3])
        pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, b): pr.stdin.write(np.ascontiguousarray(frame(fi)).tobytes())
        pr.stdin.close(); pr.wait(); print("done", a, b)
