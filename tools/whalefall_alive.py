# whalefall_alive.py — 「生きて泳ぐ」場面（whalefall の最初の1時間）の見本。青い海で、母クジラと子クジラが並んで泳ぐ
#   クジラは tools/c/wh.c で光の計算をして描き、海（色の層・上からの光のすじ・水面のゆらぎ・浮遊する粒）と重ねる
#   遠いものほど海の色に溶ける（水の中の見え方）。字は出さない
#   python3 tools/whalefall_alive.py still → build_whalefall/alive.png
import ctypes, math, os, sys
import numpy as np, cv2
BD = "build_whalefall"; LIB = ctypes.CDLL(os.path.abspath(f"{BD}/libwh.so")); fp = ctypes.POINTER(ctypes.c_float)
W, H = 1920, 1080
def cam(eye, tgt):
    eye, tgt = np.array(eye, float), np.array(tgt, float); f = tgt - eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    return np.concatenate([eye, f, r, u]).astype(np.float32)
def whale(px, ph, yaw=0.0, pitch=0.0, dist=1.6, amp=.06):        # 体長が横 px ピクセルくらいになる大きさで、RGBA（A は深さ）を返す
    w = int(px * 1.5); h = int(px * .75)
    eye = (dist * math.sin(yaw) * math.cos(pitch), dist * math.sin(pitch), -dist * math.cos(yaw) * math.cos(pitch))
    out = np.zeros((h, w, 4), np.float32); fov = .5 / dist * 1.5 * .75 / 1.0 * .9
    LIB.render(w, h, cam(eye, (0, 0, 0)).ctypes.data_as(fp), ctypes.c_float(fov), ctypes.c_float(ph), ctypes.c_float(amp), ctypes.c_float(13), out.ctypes.data_as(fp))
    return out
def sea(t=0.0):
    y = np.linspace(0, 1, H)[:, None, None]
    top, mid, bot = np.array([.20, .55, .70], np.float32), np.array([.06, .28, .44], np.float32), np.array([.012, .07, .14], np.float32)
    b = np.where(y < .35, top * (1 - y / .35) + mid * (y / .35), mid * (1 - (y - .35) / .65) + bot * ((y - .35) / .65)).astype(np.float32)
    b = np.broadcast_to(b, (H, W, 3)).copy()
    m = np.zeros((H // 4, W // 4), np.float32)                                     # 光のすじ（水面から斜めに）
    for i in range(14):
        x0 = (i * 151 + 40 * math.sin(t * .2 + i * 1.7)) % (W // 4); wd = 4 + (i * 7) % 9
        cv2.fillPoly(m, [np.array([[x0 - wd, 0], [x0 + wd, 0], [x0 + wd * 2.5 + 60, H // 4], [x0 - wd * 1.5 + 60, H // 4]], np.int32)], .4 + .6 * ((i * 5) % 7) / 6)
    m = cv2.GaussianBlur(m, (0, 0), 6); m = cv2.resize(m, (W, H)) * (1 - np.linspace(0, 1, H)[:, None]) ** 1.8
    b += (m * .22)[..., None] * np.array([.75, .95, 1.0], np.float32)
    sh = np.zeros((H // 4, W // 4), np.float32)                                    # 水面のゆらぎ（上のほうの明るい網目）
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    sh = (np.sin(xx * .21 + np.sin(yy * .13 + t) * 2 + t * .7) * np.sin(yy * .27 + np.sin(xx * .11 - t * .5) * 2)) ** 8
    sh = cv2.GaussianBlur(sh.astype(np.float32), (0, 0), 1.2); sh = cv2.resize(sh, (W, H)) * np.clip(1 - np.linspace(0, 1, H)[:, None] / .18, 0, 1)
    b += (sh * .35)[..., None] * np.array([.8, .95, 1.0], np.float32)
    r = np.random.default_rng(3); pm = np.zeros((H, W), np.uint8)
    for x, yv, s in zip(r.uniform(0, W, 500), r.uniform(0, H, 500), r.uniform(.6, 2.0, 500)): cv2.circle(pm, (int(x * 4), int(yv * 4)), int(s * 3), 255, -1, cv2.LINE_AA, 2)
    b += (cv2.GaussianBlur(pm.astype(np.float32) / 255, (0, 0), .8) * .10)[..., None] * np.array([.8, .9, 1.0], np.float32)
    return b
def put(buf, spr, cx, cy, fog, tint):                                              # 遠いほど海の色へ溶かす
    a = (spr[..., 3] > 0).astype(np.float32); a = cv2.GaussianBlur(a, (0, 0), .7)[..., None]
    h, w = spr.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xs, ys = slice(max(0, x0), min(W, x0 + w)), slice(max(0, y0), min(H, y0 + h)); sx, sy = slice(xs.start - x0, xs.stop - x0), slice(ys.start - y0, ys.stop - y0)
    c = spr[sy, sx, :3] * (1 - fog) + np.array(tint, np.float32) * fog
    buf[ys, xs] = buf[ys, xs] * (1 - a[sy, sx]) + c * a[sy, sx]
def tone(x): return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)
if __name__ == "__main__" and (len(sys.argv) < 2 or sys.argv[1] == "still"):
    b = sea(0.0)
    mom = whale(1000, 1.1, yaw=.55, pitch=-.38); calf = whale(430, 2.6, yaw=.6, pitch=-.30, amp=.08)
    put(b, calf, 1240, 420, .38, (.07, .30, .46)); put(b, mom, 860, 560, .08, (.05, .26, .42))
    cv2.imwrite(f"{BD}/alive.png", (tone(b * 1.15)[..., ::-1] * 255).astype(np.uint8)); print(f"{BD}/alive.png")
# ---- 動く見本：カメラがクジラと並んで泳ぐ（クジラは画面中央）。尾の1往復ぶんを先に描いておき、くり返して使う ----
def sprites(px, per, yaw, pitch, amp, fps=30):
    n = int(per * fps); return [whale(px, 2 * math.pi * k / n, yaw=yaw, pitch=pitch, amp=amp) for k in range(n)]
def anim(dur=20.0, fps=30, out="output/whalefall_alive_preview.mp4"):
    import subprocess, wave, sys as _s
    _s.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import trendkit as T; T.W, T.H, T.FPS = W, H, fps; import kalimba as K
    M = sprites(1000, 4.0, .55, -.38, .06); Cf = sprites(430, 3.0, .6, -.30, .08); print("sprites", len(M), len(Cf), flush=True)
    r = np.random.default_rng(9); NPT = 700; PX, PY, PZ = r.uniform(0, W, NPT), r.uniform(0, H, NPT), r.uniform(.3, 1.6, NPT)   # 粒：近いほど速く流れる（PZ）
    def frame(fi):
        t = fi / fps; b = sea(t * .6)
        pm = np.zeros((H, W), np.uint8); x = (PX - t * 60 * PZ) % W; y = (PY + 8 * np.sin(t * .3 + PX)) % H
        for xx, yy, s in zip(x, y, PZ): cv2.circle(pm, (int(xx * 4), int(yy * 4)), int(s * 3.5), 255, -1, cv2.LINE_AA, 2)
        b += (cv2.GaussianBlur(pm.astype(np.float32) / 255, (0, 0), .9) * .10)[..., None] * np.array([.8, .9, 1.0], np.float32)
        cx, cy = 1240 + 40 * math.sin(t * .13), 420 + 25 * math.sin(t * .17 + 1)            # 子は母のそばで少しずつ位置を変える
        put(b, Cf[fi % len(Cf)], cx, cy, .38, (.07, .30, .46))
        put(b, M[fi % len(M)], 900, 560 + 10 * math.sin(2 * math.pi * t / 4.0 - .8), .08, (.05, .26, .42))
        return (tone(b * 1.15) * 255).astype(np.uint8)
    wav = f"{BD}/alive.wav"; a = T.Audio(dur + 4, mat="glass", max_same=4, window=.012)
    ch = [(rr, rr + 12, f5 + 12) for (rr, t3, f5) in K.CANON]; under = K.pad(ch, 10.0, dur + 4, .06); a.write(wav, room=(.3, 2.6), under=under)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", wav, "-t", str(dur),
                          "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
    for fi in range(int(dur * fps)): p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait(); print(out)
if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "anim": anim()
