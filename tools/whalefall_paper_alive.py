# whalefall_paper_alive.py — 「生きて泳ぐ」場面を切り絵で動かす見本（持ち主 12/17「切り絵」「画面中央には常にクジラ」「泳いでる時は普通の魚とすれ違ったり」）
#   カメラは母クジラと並んで泳ぐ：母は中央。背景の紙の層は、奥ほどゆっくり後ろへ流れる（視差）。子クジラは母のそばで位置を少しずつ変える
#   すれ違う生き物（浅い海で実際にザトウクジラと出会うもの）：イワシの群れ、ウミガメ、イルカの群れ。どれも前から来て後ろへ抜ける
#   クジラの輪郭は tools/c/wh.c の形（尾の1往復ぶんを先に描いて、型として保存）
#   python3 tools/whalefall_paper_alive.py [秒] → output/whalefall_paper_alive.mp4
import math, os, sys, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import whalefall_paper as P
import whalefall_creatures as C
W, H, FPS = 1920, 1080, 30; BD = "build_whalefall"
def whale_ids(name, px, per, yaw, pitch, amp, dist=1.6):          # 部分の番号の絵（尾の1往復ぶん）。中心は1コマ目の体の外形の中心
    f = f"{BD}/{name}_ids.npz"
    if os.path.exists(f): return np.load(f)["a"]
    import ctypes, whalefall_alive as A
    n = int(per * FPS); w = int(px * 1.5); h = int(px * .75); eye = (dist * math.sin(yaw) * math.cos(pitch), dist * math.sin(pitch), -dist * math.cos(yaw) * math.cos(pitch)); fov = .5 / dist * 1.5 * .75 * .9
    out = []
    for k in range(n):
        o = np.zeros((h, w), np.float32); A.LIB.render_ids(w, h, A.cam(eye, (0, 0, 0)).ctypes.data_as(A.fp), ctypes.c_float(fov), ctypes.c_float(2 * math.pi * k / n), ctypes.c_float(amp), o.ctypes.data_as(A.fp)); out.append(o.astype(np.uint8))
    a = np.array(out); ys, xs = np.nonzero(a[0]); cy, cx = int((ys.min() + ys.max()) / 2), int((xs.min() + xs.max()) / 2)
    a = np.roll(np.roll(a, h // 2 - cy, 1), w // 2 - cx, 2); np.savez_compressed(f, a=a); return a
MI = whale_ids("mom_side", 1100, 4.0, .10, -.07, .14); CI = whale_ids("calf_side", 470, 3.0, .12, -.05, .16)
PAL = [((1, 2, 3, 4, 5, 6, 7), "body"), ((2, 3), "belly"), ((3,), "pleat"), ((4,), "mouth"), ((6,), "pec"), ((5,), "eye")]
def whale_layers(b, ids, cx, cy, dark, light, fin, sh):
    o = ids; ids = cv2.medianBlur(ids, 5); keep = ((o == 3) | (o == 4)) & (ids > 0); ids = np.where(keep, o, ids)   # 点状の穴は消し、のどのひだと口の細い線は残す
    m = lambda ks: (np.isin(ids, ks).astype(np.uint8) * 255)
    def put(ks, col, s_, a_):
        mm = np.zeros((H, W), np.uint8); h, w = ids.shape; x0, y0 = int(cx - w / 2), int(cy - h / 2); ys, xs = slice(max(0, y0), min(H, y0 + h)), slice(max(0, x0), min(W, x0 + w))
        mm[ys, xs] = m(ks)[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]; P.layer(b, mm, col, s_, a_)
    put((1, 2, 3, 4, 5, 7), dark, sh, .4); put((2, 3), light, 2, .2); put((3, 4), tuple(np.array(dark) * .7 + np.array(light) * .3), 0, 0); put((6,), fin, 3, .25); put((5,), (.75, .82, .82), 0, 0)
def paste(mask, m, cx, cy):
    h, w = m.shape; x0, y0 = int(cx - w / 2), int(cy - h / 2); ys, xs = slice(max(0, y0), min(H, y0 + h)), slice(max(0, x0), min(W, x0 + w))
    mask[ys, xs] |= (m[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0].astype(np.uint8) * 255)
def wave_band(y0, amp, ph, off, k=.004):
    xs = np.arange(-8, W + 16, 8); ys = y0 + amp * np.sin((xs + off) * k + ph) + amp * .4 * np.sin((xs + off) * k * 2.7 + ph * 1.3)
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.concatenate([np.stack([xs, ys], 1), [[W, H], [-8, H]]]).astype(np.int32)], 255, cv2.LINE_AA); return m
def critter(f, t, x, y, s, flip, col, buf, sh=4):
    m = np.zeros((H, W), np.uint8); shp, ho = f(t); C.draw(m, shp, ho, x, y, s, flip); P.layer(buf, m, col, sh, .3)
R = np.random.default_rng(12)
SCHOOL = [(R.normal(0, 150), R.normal(0, 55), R.uniform(0, 6), R.uniform(.8, 1.2)) for _ in range(70)]
DOLPH = [(0, 0, 0), (-170, 40, 1.3), (-90, -55, 2.1), (-260, -10, .7)]
def frame(fi):
    t = fi / FPS; b = np.zeros((H, W, 3), np.float32) + np.array([.78, .88, .86], np.float32)
    cols = [(.52, .74, .78), (.36, .60, .68), (.22, .45, .56), (.12, .30, .42), (.06, .18, .28)]
    for k, c in enumerate(cols): P.layer(b, wave_band(120 + k * 200, 18 - 2 * k, k * 1.7 + t * .15, t * (8 + 10 * k)), c, 5, .25)   # 奥の層ほどゆっくり流れる
    rm = np.zeros((H, W), np.uint8)
    for i in range(8):
        x0 = (120 + i * 265 + 40 * math.sin(i * 2.3) - t * 14) % (W + 300) - 300; w0 = 18 + 30 * ((i * 5) % 4) / 3
        cv2.fillPoly(rm, [np.array([[x0, 0], [x0 + w0, 0], [x0 + w0 * 3.2 + 190, H], [x0 + 150, H]], np.int32)], 255, cv2.LINE_AA)
    rmf = cv2.GaussianBlur(rm.astype(np.float32) / 255, (0, 0), 2) * np.linspace(.13, 0, H)[:, None] * (.85 + .15 * math.sin(t * .4)); b += rmf[..., None]
    # 奥：イワシの群れ（遠いので明るい色。前から来て後ろへ）
    sx = W + 400 - ((t - 2) * 110) % (W + 1400); sy = 300 + 30 * math.sin(t * .3)
    if -400 < sx < W + 400:
        m = np.zeros((H, W), np.uint8)
        for (dx, dy, ph, s) in SCHOOL:
            x = sx + dx + 12 * math.sin(t * .8 + ph); y = sy + dy + 8 * math.sin(t * 1.1 + ph * 1.3)
            sh, ho = C.sardine(t + ph); C.draw(m, sh, ho, x, y, 34 * s, flip=True)
        P.layer(b, m, (.40, .62, .70), 2, .15)
    # 子クジラ
    whale_layers(b, CI[fi % len(CI)], 1180 + 50 * math.sin(t * .13), 360 + 25 * math.sin(t * .17 + 1), (.10, .25, .34), (.36, .50, .56), (.48, .60, .64), 6)
    # 母クジラ（中央）
    my = 580 + 10 * math.sin(2 * math.pi * t / 4.0 - .8)
    whale_layers(b, MI[fi % len(MI)], 960, my, (.03, .08, .12), (.30, .37, .41), (.62, .68, .70), 8)
    # 手前：ウミガメ（下を、前から後ろへゆっくり）とイルカの群れ（上を速く）
    tx = W + 300 - ((t - 10) * 70) % (W + 1600)
    if -400 < tx < W + 300: critter(C.sea_turtle, t, tx, 980 + 15 * math.sin(t * .5), 260, True, (.05, .14, .20), b, 7)
    dx0 = W + 300 - ((t - 18) * 260) % (W + 4000)
    if -600 < dx0 < W + 300:
        for (ox, oy, ph) in DOLPH: critter(C.dolphin, t + ph, dx0 + ox, 200 + oy + 20 * math.sin(t * 1.5 + ph), 230, True, (.16, .34, .44), b, 5)
    for i in range(36):                                                                       # 母の息の泡（ときどき）
        tt = (t - 6 - i * .06) % 30
        if 0 < tt < 6: x, y = 1250 + 20 * math.sin(tt * 3 + i), my - 70 - tt * 140; m = np.zeros((H, W), np.uint8); cv2.circle(m, (int(x), int(y)), 3 + i % 5, 255, 2, cv2.LINE_AA); P.layer(b, m, (.85, .93, .94), 1, .1)
    return (np.clip(P.finish(b), 0, 1) * 255).astype(np.uint8)
if __name__ == "__main__":
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 30.0; out = "output/whalefall_paper_alive.mp4"
    import trendkit as T; T.W, T.H, T.FPS = W, H, FPS; import kalimba as K
    wav = f"{BD}/paper_alive.wav"; a = T.Audio(dur + 4, mat="glass", max_same=4, window=.012)
    ch = [(rr, rr + 12, f5 + 12) for (rr, t3, f5) in K.CANON]; a.write(wav, room=(.3, 2.6), under=K.pad(ch, 10.0, dur + 4, .06))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-t", str(dur),
                          "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
    for fi in range(int(dur * FPS)): p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait(); print(out)
