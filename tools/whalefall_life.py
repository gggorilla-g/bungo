# whalefall_life.py — 「1頭のクジラの一生」（whalefall の最初の2時間）を切り絵で作る。文字は出さない。チープな動きはしない
#   場面（実際のザトウクジラの一生）：A 生まれる（あたたかい海）／B 旅をする（あたたかい海→冷たい海）／C 食べる（冷たい海、イワシの群れとマグロ）
#   ／D 歌う（あたたかい海の夜。頭を下にして、ほぼ動かずに歌う）／E 親になる（自分の子と）／F 年をとる（冷たい海、ひとりでゆっくり）
#   どの場面も、主役のクジラは画面の中央。カメラは並んで泳ぐ。紙の層は奥ほどゆっくり後ろへ流れる
#   各場面は 192秒でぴったり元にもどるループ（尾は4秒・3秒周期、和音は12秒×8、層と光は 192秒で1まわり）
#   python3 tools/whalefall_life.py preview → build_whalefall/life_<場面>.jpg（各場面のコマ）
#   python3 tools/whalefall_life.py clip A → build_whalefall/life_A.mp4（192秒、映像だけ）
import math, os, sys, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kirie as K
import whalefall_creatures as C
W, H, FPS = 1920, 1080, 30; BD = "build_whalefall"; L = 192.0
MI = np.load(f"{BD}/mom_side_ids.npz")["a"]; CI = np.load(f"{BD}/calf_side_ids.npz")["a"]
def scaled(ids, s): return np.array([cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST) for f in ids])
NB_ = scaled(CI, .78)                                                        # 生まれたばかりの子（母の約3分の1の長さ）
DEAD = np.load(f"{BD}/dead_ids.npz")["a"] if os.path.exists(f"{BD}/dead_ids.npz") else MI[0]
SING = cv2.resize(DEAD, None, fx=.8, fy=.8, interpolation=cv2.INTER_NEAREST)
PAL = {  # 上（水面近く）と5枚の帯。あたたかい海＝明るい青緑、冷たい海＝灰色がかった青、夜＝深い紺
    "warm": [(.80, .92, .88), (.55, .80, .78), (.38, .67, .68), (.24, .52, .56), (.14, .38, .44), (.08, .25, .32)],
    "cold": [(.72, .78, .80), (.50, .60, .65), (.37, .47, .54), (.26, .36, .44), (.17, .26, .34), (.10, .17, .24)],
    "night": [(.20, .28, .38), (.14, .21, .31), (.10, .16, .25), (.07, .12, .20), (.05, .09, .16), (.035, .065, .12)],
}
BANDS = [K.Band(120 + k * 200, 18 - 2 * k, (0, 0, 0), seed=k, sh_a=.22) for k in range(5)]
SPD = [1, 1, 1, 1, 1]                                                         # 192秒で1まわり（約25px/秒）。速い動きは出さない
def mix(a, b, u): return tuple(np.array(a) * (1 - u) + np.array(b) * u)
def pal(scene, t):
    if scene == "B": u = .5 - .5 * math.cos(math.pi * min(1, t / L)); return [mix(a, b, u) for a, b in zip(PAL["warm"], PAL["cold"])]
    return PAL[{"A": "warm", "C": "cold", "D": "night", "E": "warm", "F": "cold"}[scene]]
def paste_ids(mask, ids, cx, cy, ang=0.0):
    m = (ids > 0).astype(np.uint8) * 255; h, w = m.shape
    if ang: m = cv2.warpAffine(m, cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0), (w, h))
    x0, y0 = int(cx - w / 2), int(cy - h / 2); ys, xs = slice(max(0, y0), min(H, y0 + h)), slice(max(0, x0), min(W, x0 + w))
    if ys.stop > ys.start and xs.stop > xs.start: mask[ys, xs] |= m[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
def whale(b, ids, cx, cy, col, sh=8, ang=0.0):
    m = np.zeros((H, W), np.uint8); paste_ids(m, ids, cx, cy, ang); K.layer(b, m, col, sh, .35)
# ---- イワシの群れ：1匹ずつ向きと速さが少しちがう。群れの形はゆっくりふくらんだり細長くなったりする。マグロが来るとよける ----
R = np.random.default_rng(31); NF_ = 140
FISH = np.c_[R.normal(0, 1, NF_), R.normal(0, 1, NF_), R.uniform(0, 6.28, NF_), R.uniform(.8, 1.2, NF_), R.uniform(-.15, .15, NF_)]
def Lw(w): return 2 * math.pi * max(1, round(w * L / (2 * math.pi))) / L     # 192秒でぴったり元にもどる角速度に丸める
def school(b, t, cx, cy, size, col, tunas=()):
    a = 1 + .35 * math.sin(t * Lw(.21)); bb = 1 / a; rot = .25 * math.sin(t * Lw(.13))
    m = np.zeros((H, W), np.uint8)
    for (fx, fy, ph, sp, dh) in FISH:
        x = fx * size * 3.2 * a; y = fy * size * 1.1 * bb;   # まばらに広げる（重なって塊に見えないように） x, y = x * math.cos(rot) - y * math.sin(rot), x * math.sin(rot) + y * math.cos(rot)
        x += cx + size * .08 * math.sin(t * Lw(.18 * sp) + ph); y += cy + size * .05 * math.sin(t * Lw(.22 * sp) + ph * 1.3)
        for (tx, ty) in tunas:                                                # マグロからよける（近いほど強く押される）
            dx, dy = x - tx, y - ty; d = math.hypot(dx, dy) + 1; k = 9000 / (d * d) * size / 40
            x += dx / d * min(k, 120); y += dy / d * min(k, 120)
        sh_, ho = C.sardine(t * Lw(9 * .3 * sp) / 9 + ph); C.draw(m, [p @ np.array([[math.cos(dh), math.sin(dh)], [-math.sin(dh), math.cos(dh)]]) for p in sh_], [], x, y, size * .9, flip=True)
    K.layer(b, m, col, 2, .12)
def critter(b, f, t, x, y, s, col, flip=True, sh=4):
    m = np.zeros((H, W), np.uint8); shp, ho = f(t); C.draw(m, shp, ho, x, y, s, flip); K.layer(b, m, col, sh, .3)
def pass_x(t, t0, dur, x_from=W + 300, x_to=-500):                               # t0 から dur 秒かけて、前（右）から後ろ（左）へ
    u = (t - t0) / dur; return None if not (0 <= u <= 1) else x_from + (x_to - x_from) * u
def frame(scene, fi):
    t = fi / FPS; tl = t % L; P = pal(scene, tl); b = np.zeros((H, W, 3), np.float32) + np.array(P[0], np.float32)
    for k, bd in enumerate(BANDS): bd.draw(b, tl * SPD[k] * bd.period / L, P[k + 1])
    K.rays(b, tl, strength={"D": .03, "C": .09, "F": .08}.get(scene, .13), drift=2400 / L)
    my = 560 + 10 * math.sin(2 * math.pi * tl / 8.0 - .8)
    if scene in ("A", "E"):                                                    # 母と、生まれたばかりの子（母の頭の上あたりにぴったり）
        if scene == "E":
            dx_ = pass_x(tl, 60, 70, W + 200, -300)
            if dx_ is not None: critter(b, C.diver, tl, dx_, 250 + 30 * math.sin(tl * .1), 150, mix(P[2], P[4], .35), True, 3)
        whale(b, NB_[(fi // 2) % len(NB_)], 1080 + 30 * math.sin(tl * 2 * math.pi / 96), 400 + 14 * math.sin(tl * 2 * math.pi / 64 + 1), mix(P[4], P[5], .5), 5)
        whale(b, MI[(fi // 2) % len(MI)], 960, my, mix(P[5], (0, 0, 0), .55))
    elif scene == "B":                                                         # 旅：1歳くらいの子と並んで、遠くまで泳ぐ
        whale(b, CI[(fi // 2) % len(CI)], 1160 + 40 * math.sin(tl * 2 * math.pi / 96), 380 + 20 * math.sin(tl * 2 * math.pi / 64 + 1), mix(P[4], P[5], .45), 6)
        whale(b, MI[(fi // 2) % len(MI)], 960, my, mix(P[5], (0, 0, 0), .55))
    elif scene == "C":                                                         # 食べる：奥にイワシの群れ、ときどきマグロが突っこむ
        tun = []   # マグロの突っこみ（群れがよける動き）は安っぽいので出さない
        sx = 1150 + 120 * math.sin(tl * 2 * math.pi / L); school(b, tl, sx, 300, 62, mix(P[2], P[3], .5), tun)
        whale(b, MI[(fi // 2) % len(MI)], 960, my + 40, mix(P[5], (0, 0, 0), .55))
    elif scene == "D":                                                         # 歌う：頭を下にして、ほとんど動かない（実際に歌うときの姿勢）
        whale(b, SING, 960, 540 + 8 * math.sin(tl * 2 * math.pi / 48), mix(P[5], (0, 0, 0), .6), 8, ang=-72 + 2 * math.sin(tl * 2 * math.pi / 96))   # 頭（右）を下へ
    elif scene == "F":                                                         # 年をとる：ひとりで、ゆっくり
        whale(b, MI[(fi // 3) % len(MI)], 960, 560 + 10 * math.sin(2 * math.pi * tl / 12.0 - .8), mix(P[5], (0, 0, 0), .5))
    return (K.finish(b) * 255).astype(np.uint8)
def clip(scene, out, dur=L, start=0):
    from multiprocessing import Pool
    n = int(dur * FPS); p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                              "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-g", "60", out], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for im in pool.imap(_f, [(scene, start + i) for i in range(n)], chunksize=8): p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
def _f(a): return frame(*a)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "preview"
    if cmd == "preview":
        import time
        for sc in "ABCDEF":
            t0 = time.time(); ims = [cv2.resize(frame(sc, int(s * FPS))[..., ::-1], (640, 360)) for s in (10, 70, 150)]
            cv2.imwrite(f"{BD}/life_{sc}.jpg", np.hstack(ims)); print(sc, round((time.time() - t0) / 3, 2), "秒/コマ", flush=True)
    elif cmd == "clip": sc = sys.argv[2]; d = float(sys.argv[3]) if len(sys.argv) > 3 else L; clip(sc, f"{BD}/life_{sc}.mp4", d); print(f"{BD}/life_{sc}.mp4")
