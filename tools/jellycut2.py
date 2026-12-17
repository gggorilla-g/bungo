# jellycut2.py — 切るたびにピクセルが増えるゼリー・質感を追いこんだ版（英語チャンネル用）。持ち主 12/17「ゼリーのクオリティと気持ちよさ心地よさ自然さをとにかく追求して、別の素材で英語版に上げて」
#   jellycut1（面を塗り分けた絵）は「キャラメルの箱」に見えた。今回は光の計算をする：tools/c/jelly.c（レイマーチング。角の丸いかたまり、映りこみ、すける側面、色のついた影、包丁）
#   絵は別の素材：scikit-image 付属のロケットの写真（rocket、SpaceX が CC0 で公開）。きまりは jellycut1 と同じ（1回切るたびに、かたまりが2つに分かれ、その場所の平均の色になる。78回で 1536ピクセル）
#   ぷるん：切られた両側は、刃に押されて上の面が外へ開き、ゆれながらもどる（遠いかたまりほど小さく、少し遅れる）。上下にも少しはずむ
#   作り方：gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC tools/c/jelly.c -o build_jellycut/libjelly.so -lm
#   python3 tools/jellycut2.py stills ／ all → output/jellycut2_en.mp4（絵は毎秒30コマで計算し、60コマに並べる）
import math, os, sys, wave, ctypes
os.environ.setdefault("LANG_OUT", "en")
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS = T.W, T.H, T.FPS
NX, NY = 32, 48; THK, RAD, SS = .42, .055, 1.5
LIB = ctypes.CDLL(os.path.abspath("build_jellycut/libjelly.so")); FP = ctypes.POINTER(ctypes.c_float); UP = ctypes.POINTER(ctypes.c_uint8)
LIB.render.argtypes = [ctypes.c_int, ctypes.c_int, FP, ctypes.c_float, ctypes.c_float, ctypes.c_int, ctypes.c_int, ctypes.c_int, FP, FP, FP, FP, FP, FP, FP, FP, ctypes.c_float, ctypes.c_float, FP, UP, ctypes.c_int, ctypes.c_int, UP]
def fp(a): return a.ctypes.data_as(FP)
PIC = os.environ.get("PIC", "rocket"); ANS = {"rocket": "It's a rocket.", "coffee": "It's a cup of coffee.", "cat": "It's a cat.", "panda": "It's a panda.", "lion": "It's a lion.", "penguin": "It's a penguin."}[PIC]; REV = PIC != "rocket"; GAPMAX, GAPK = ((.060, .12) if PIC in ("rocket", "coffee") else (.024, .055))   # REV：切りおわったら真上に寄って見せる
CROPS = {"panda": ("panda.jpg", 80, 40, 960), "lion": ("lion.jpg", 1380, 60, 760), "penguin": ("penguin.jpg", 1330, 0, 2040)}
def load():
    from skimage import data
    if PIC in CROPS:                                                                       # Commons の PD／CC0 の写真（assets/jelly_animals、meta.json に出典）
        f, x0, y0, h_ = CROPS[PIC]; im = cv2.imread("assets/jelly_animals/" + f)[y0:y0 + h_, x0:x0 + h_ * 2 // 3, ::-1].astype(np.float32) / 255
        im = cv2.resize(im, (NX * 8, NY * 8), interpolation=cv2.INTER_AREA); g = im.mean(2, keepdims=True); return np.clip((im - g) * 1.3 + g * 1.04, 0, 1)
    if PIC == "cat": im = data.chelsea()[0:300, 150:350].astype(np.float32) / 255; im = cv2.resize(im, (NX * 8, NY * 8), interpolation=cv2.INTER_AREA); g = im.mean(2, keepdims=True); return np.clip((im - g) * 1.35 + g * 1.06, 0, 1)   # 顔のアップ。目と鼻で猫とわかる
    if PIC == "coffee": im = data.coffee()[0:400, 167:434].astype(np.float32) / 255; im = cv2.resize(im, (NX * 8, NY * 8), interpolation=cv2.INTER_AREA); g = im.mean(2, keepdims=True); return np.clip((im - g) * 1.25 + g * 1.05, 0, 1)   # 画面いっぱいのカップ。32×48 でも形が読める
    im = data.rocket()[:, 85:370].astype(np.float32) / 255; im = cv2.resize(im, (NX * 8, NY * 8), interpolation=cv2.INTER_AREA)
    im = np.clip(im * 1.2 + .04, 0, 1) ** .85; g = im.mean(2, keepdims=True); return np.clip((im - g) * 1.9 + g * .96, 0, 1)     # 夜の写真なので明るく、あざやかに
IMG = load(); II = cv2.integral(IMG)
def mean_col(u0, u1, v0, v1):
    a, b, c, d = int(round(u0 * NX * 8)), int(round(u1 * NX * 8)), int(round(v0 * NY * 8)), int(round(v1 * NY * 8)); n = max(1, (b - a) * (d - c))
    return (II[d, b] - II[c, b] - II[d, a] + II[c, a]) / n
def plan():
    ev = []; t = .9; xs = [0.0, 1.0]; ys = [0.0, 1.0]; dts = [.52, .52, .46, .46, .38, .38, .26, .26, .14, .14]
    for p in range(10):
        ax = "y" if p % 2 == 0 else "x"; b = ys if ax == "y" else xs
        new = [1 / 3, 2 / 3] if p == 0 else [(b[i] + b[i + 1]) / 2 for i in range(len(b) - 1)]
        for q in new: ev.append((t, ax, q, dts[p])); t += dts[p]
        b.extend(new); b.sort(); t += .20
    return ev, t
EV, TEND = plan(); HOLD = 3.8 if REV else 2.8; DUR = TEND + HOLD; NF = int(DUR * FPS); BTIME = {(ax, round(q, 6)): te for (te, ax, q, dt) in EV}
def wq(ax, q): return (q * 2 - 1) if ax == "x" else (1.5 - q * 3)                       # 絵の中の位置（0..1）→ 世界の位置
CAM = np.array([1.45, -5.7, 5.5]); TGT = np.array([0.0, -.12, .12]); FWD = (TGT - CAM) / np.linalg.norm(TGT - CAM); RGT = np.cross(FWD, [0, 0, 1.0]); RGT /= np.linalg.norm(RGT); UPV = np.cross(RGT, FWD)
CAMV = np.concatenate([CAM, FWD, RGT, UPV]).astype(np.float32); FOC = 3.0; CYF = .515
def camv(t):
    e = T.sstep(TEND + .15, TEND + 1.5, t) if REV else 0.0
    if e <= 0: return CAMV, FOC, CYF, 0.0
    cam = CAM * (1 - e) + np.array([.0, -1.5, 8.6]) * e; tg = TGT * (1 - e) + np.array([0, 0, .2]) * e; f = (tg - cam) / np.linalg.norm(tg - cam); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r)
    return np.concatenate([cam, f, r, np.cross(r, f)]).astype(np.float32), FOC + .55 * e, CYF + (.5 - CYF) * e, e
def make_tex():
    wl = (np.array([.86, .74, .56], np.float32), np.array([.79, .65, .46], np.float32)); t = C.board(1100, 1620, 41, wl, vertical=True)[..., :3]
    return np.ascontiguousarray((np.clip(t, 0, 1) * 255).astype(np.uint8))
TEX = make_tex()
def state(t):
    xs = sorted([0.0, 1.0] + [q for (te, ax, q, dt) in EV if ax == "x" and te - .04 <= t]); ys = sorted([0.0, 1.0] + [q for (te, ax, q, dt) in EV if ax == "y" and te - .04 <= t])
    nx, ny = len(xs) - 1, len(ys) - 1; size = min(2 / nx, 3 / ny); gap = 0.0 if nx * ny == 1 else min(GAPMAX, size * GAPK)
    XB = np.array([u * 2 - 1 for u in xs], np.float32); YB = np.array([1.5 - v * 3 for v in ys[::-1]], np.float32)                     # y は小さい順（手前から奥）
    gx = np.array([gap * T.sstep(0, .18, t - (BTIME.get(("x", round(u, 6)), -9) - .04)) for u in xs], np.float32); gx[0] = gx[-1] = 0
    gy = np.array([gap * T.sstep(0, .18, t - (BTIME.get(("y", round(v, 6)), -9) - .04)) for v in ys[::-1]], np.float32); gy[0] = gy[-1] = 0
    cx = ((XB[:-1] + XB[1:]) / 2)[None, :].repeat(ny, 0); cy = ((YB[:-1] + YB[1:]) / 2)[:, None].repeat(nx, 1)
    dx = np.zeros((ny, nx), np.float32); dy = np.zeros((ny, nx), np.float32); zs = np.ones((ny, nx), np.float32)
    amp = min(.115, .9 * gap + .05 * min(1.0, size / .7) + .004); frq = 3.2 + 3.0 * (1 - min(1.0, size / .7)); dec = .22 + .30 * min(1.0, size / .7)
    for (te, ax, q, dt) in EV:
        tau0 = t - te
        if tau0 < -.02 or tau0 > 2.4: continue
        c = cx if ax == "x" else cy; qq = wq(ax, q); dist = np.abs(c - qq); sgn = np.sign(c - qq); tau = tau0 - dist * .09
        f = np.where(tau > 0, np.clip(tau / .07, 0, 1) * np.exp(-tau / dec) * (.42 + .58 * np.cos(2 * np.pi * frq * tau)), 0) * np.exp(-dist / .55)   # 外へ開いて、ゆれながらもどる
        if ax == "x": dx += (amp * f * sgn).astype(np.float32)
        else: dy += (amp * f * sgn).astype(np.float32)
        zs += (.085 * np.where(tau > 0, np.exp(-tau / .24) * np.sin(2 * np.pi * 4.6 * tau + math.pi), 0) * np.exp(-dist / max(.18, size))).astype(np.float32)   # 上下にはずむ
    col = np.zeros((ny, nx, 3), np.float32)
    for j in range(ny):
        jj = ny - 1 - j
        for i in range(nx): col[j, i] = np.clip(mean_col(xs[i], xs[i + 1], ys[jj], ys[jj + 1]), 0, 1) ** 2.2
    kn = np.zeros(9, np.float32); cur = [e for e in EV if e[0] - max(.22, e[3] * .6) <= t < e[0] + max(.22, e[3] * .6)]
    if cur:
        te, ax, q, dt = min(cur, key=lambda e: abs(t - e[0])); win = max(.22, dt * .6); ph = (t - te) / win
        zb = (1.05 * (-ph) ** 1.6) if ph < 0 else (0.0 if ph < .18 else 1.0 * ((ph - .18) / .82) ** 1.5); zb -= .012; sl = .34 * (1 - min(1, abs(ph))) ** 1.2      # sl：引きながら切る
        dent = .07 * T.sstep(THK + .10, THK - .06, zb) if ph < 0 else 0.0
        if ax == "x": a0, a1 = -2.05 - sl, 1.85 - sl; kn[:] = [1, 0, wq(ax, q), zb, a0, a1, dent, a0 - .85, a0]
        else: a0, a1 = -1.50 + sl, 1.18 + sl; kn[:] = [1, 1, wq(ax, q), zb, a0, a1, dent, a1, a1 + .85]
    nb = 1 if max(float(np.abs(dx).max()), float(np.abs(dy).max())) > gap * .8 else 0
    return nx, ny, nb, XB, YB, gx, gy, col, dx, dy, zs, kn
def render(t, ss=SS):
    nx, ny, nb, XB, YB, gx, gy, col, dx, dy, zs, kn = state(t); cv_, foc, cyf, e = camv(t); gx = gx * (1 - .7 * e); gy = gy * (1 - .7 * e); w, h = int(W * ss), int(H * ss); out = np.empty((h, w, 3), np.uint8)
    arr = [np.ascontiguousarray(a, np.float32) for a in (XB, YB, gx, gy, col, dx, dy, zs)]
    LIB.render(w, h, fp(cv_), foc, cyf, nx, ny, nb, *[fp(a) for a in arr], THK, RAD, fp(kn), TEX.ctypes.data_as(UP), TEX.shape[1], TEX.shape[0], out.ctypes.data_as(UP))
    return cv2.resize(out, (W, H), interpolation=cv2.INTER_AREA) if ss != 1 else out
def make_frame(fi):
    t = fi / FPS; img = render(t); cuts = sum(1 for e in EV if e[0] <= t)
    nx = 1 + sum(1 for e in EV if e[1] == "x" and e[0] <= t); ny = 1 + sum(1 for e in EV if e[1] == "y" and e[0] <= t); px = nx * ny
    def draw(d):
        INK = (255, 255, 255, 255); SH = (24, 16, 10, 235)
        def tx(y, s, size_, colr):
            for ox_, oy_ in ((-3, 0), (3, 0), (0, -3), (0, 3), (2, 2), (-2, -2), (2, -2), (-2, 2)): T.fit_text(d, (W / 2 + ox_, y + oy_), s, size_, 840, SH)
            T.fit_text(d, (W / 2, y), s, size_, 840, colr)
        tx(170, "WHICH ANIMAL IS IN THE JELLY?" if PIC not in ("rocket", "coffee") else "WHAT'S HIDING IN THE JELLY?", 62, (255, 226, 150, 255))
        tx(256, "Every cut adds pixels" if t < TEND + .3 else ANS, 50 if t < TEND + .3 else 60, INK)
        tx(1630, f"{cuts} CUT" + ("" if cuts == 1 else "S"), 50, INK); tx(1722, f"{px} PIXEL" + ("" if px == 1 else "S"), 80, (255, 226, 150, 255))
    return T.to_frame(img.astype(np.float32) / 255, draw, grain=fi)
_C = {}
def mk(fi):
    k = (fi // 2) * 2                                                                     # 絵は毎秒30コマ
    if k not in _C: _C.clear(); _C[k] = make_frame(k)
    f = _C[k]; t = fi / FPS
    if t > DUR - .4:
        if "f0" not in _C: _C["f0"] = make_frame(0)
        a = (t - (DUR - .4)) / .4; f = cv2.addWeighted(f, 1 - a, _C["f0"], a, 0)
    return f
def audio(path):
    a = T.Audio(DUR + 2, mat="wood", max_same=4, window=.012); scale = [50, 53, 55, 57, 60, 62, 65, 67, 69, 72]; p = -1; last = None
    for (te, ax, q, dt) in EV:
        if (ax, dt) != last: p += 1; last = (ax, dt)
        a.note(te, scale[p], vel=.70 - .03 * p, pan=.5 if ax == "y" else .2 + .6 * q, mat="wood" if ax == "x" else "hollow")
    for m in (62, 69, 74): a.note(TEND + .3, m, vel=.6, pan=.5, mat="wood")
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, DUR / 8, DUR + 2, .025); a.write(path, room=(.12, .9), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]; x *= .8 / max(.8, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    import time
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_jellycut", exist_ok=True); print("切る回数", len(EV), "長さ", round(DUR, 2))
    if cmd == "stills":
        ts = tuple(float(x) for x in os.environ.get("TS", "4.3,9,16").split(",")) + (TEND + 2.5,); ims = []
        for t in ts: t0 = time.time(); f = make_frame(int(t * FPS)); print(t, round(time.time() - t0, 2), "秒"); ims.append(cv2.resize(f, (432, 768), interpolation=cv2.INTER_AREA))
        cv2.imwrite("build_jellycut/s2_sheet.jpg", np.hstack(ims)[:, :, ::-1]); sys.exit()
    out = "output/jellycut2_en.mp4" if PIC == "rocket" else f"output/jellycut_{PIC}_en.mp4"; wav = f"build_jellycut/a_{PIC}.wav"; audio(wav)
    import subprocess; NS = 10; segs = []                                                # 途中で止まっても続きから作れるよう、10本に分けて書き出してからつなぐ
    for k in range(NS):
        a, b = NF * k // NS, NF * (k + 1) // NS; sp = f"build_jellycut/seg_{PIC}_{k}.mp4"; segs.append(sp)
        if os.path.exists(sp): continue
        pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", sp + ".tmp.mp4"], stdin=subprocess.PIPE)
        for i in range(a, b): pr.stdin.write(np.ascontiguousarray(mk(i)).tobytes())
        pr.stdin.close(); pr.wait(); os.replace(sp + ".tmp.mp4", sp); print("seg", k, flush=True)
    open(f"build_jellycut/list_{PIC}.txt", "w").write("".join(f"file '{os.path.basename(x)}'\n" for x in segs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"build_jellycut/list_{PIC}.txt", "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True); print(out)
