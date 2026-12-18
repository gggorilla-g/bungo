# whalefall_paper_sink.py — 「死んで沈む」場面（切り絵）。カメラはクジラと一緒に沈む：クジラは画面の中央、海の色が青から黒へ、光のすじが消える
#   クジラは動かない（尾もひれも止まる）。体はゆっくり傾いていく（2D の回転だけ。ゆっくりなので安っぽくならない範囲）
#   粒（マリンスノー）は、カメラが沈むぶん上へ流れる
#   python3 tools/whalefall_paper_sink.py stills → build_whalefall/sink_sheet.jpg
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import whalefall_paper as P
import whalefall_paper_alive as Q
W, H = 1920, 1080; BD = "build_whalefall"
def still_ids():                                                     # 止まったクジラ：尾のゆれ 0、ひれは自然に下がった形
    f = f"{BD}/dead_ids.npz"
    if os.path.exists(f): return np.load(f)["a"]
    import ctypes, whalefall_alive as A
    px, yaw, pitch, dist = 1100, .10, -.07, 1.6; w = int(px * 1.5); h = int(px * .75)
    eye = (dist * math.sin(yaw) * math.cos(pitch), dist * math.sin(pitch), -dist * math.cos(yaw) * math.cos(pitch)); fov = .5 / dist * 1.5 * .75 * .9
    o = np.zeros((h, w), np.float32); A.LIB.render_ids(w, h, A.cam(eye, (0, 0, 0)).ctypes.data_as(A.fp), ctypes.c_float(fov), ctypes.c_float(-1.2 - math.pi / 2), ctypes.c_float(0.0), o.ctypes.data_as(A.fp))
    a = cv2.medianBlur(o.astype(np.uint8), 5); ys, xs = np.nonzero(a); cy, cx = int((ys.min() + ys.max()) / 2), int((xs.min() + xs.max()) / 2)
    a = np.roll(np.roll(a, h // 2 - cy, 0), w // 2 - cx, 1); np.savez_compressed(f, a=a); return a
DEAD = still_ids()
def mixc(a, b, u): return tuple(np.array(a) * (1 - u) + np.array(b) * u)
SHAL = [(.52, .74, .78), (.36, .60, .68), (.22, .45, .56), (.12, .30, .42), (.06, .18, .28)]
DEEP = [(.07, .11, .15), (.06, .095, .13), (.05, .08, .11), (.04, .065, .095), (.032, .055, .08)]   # 深くても真っ黒にしない（シルエットが見える暗い紺）
R = np.random.default_rng(21); SN = np.c_[R.uniform(0, W, 500), R.uniform(0, H, 500), R.uniform(.5, 1.6, 500)]
def frame(u, t):                                                     # u：沈んだ深さ 0（水面近く）〜1（光の届かない深さ）
    top = mixc((.78, .88, .86), (.08, .12, .16), min(1, u * 1.4))
    b = np.zeros((H, W, 3), np.float32) + np.array(top, np.float32)
    for k in range(5):
        c = mixc(SHAL[k], DEEP[k], min(1, u * 1.2)); y0 = 120 + k * 200 - u * 900 + k * u * 120       # 層は上へ流れ去る
        P.layer(b, Q.wave_band(y0, 18 - 2 * k, k * 1.7 + t * .02, t * (2 + 2 * k)), c, 5, .25 * (1 - u))
    rays = max(0, 1 - u * 2.2)
    if rays > 0:
        rm = np.zeros((H, W), np.uint8)
        for i in range(8):
            x0 = 120 + i * 265 + 40 * math.sin(i * 2.3); w0 = 18 + 30 * ((i * 5) % 4) / 3
            cv2.fillPoly(rm, [np.array([[x0, 0], [x0 + w0, 0], [x0 + w0 * 3.2 + 190, H], [x0 + 150, H]], np.int32)], 255, cv2.LINE_AA)
        b += (cv2.GaussianBlur(rm.astype(np.float32) / 255, (0, 0), 2) * np.linspace(.13, 0, H)[:, None] * rays)[..., None]
    sm = np.zeros((H, W), np.uint8)                                   # マリンスノー（上へ流れる。深いほど見える）
    for x, y, s in zip(SN[:, 0], (SN[:, 1] - t * 6 * SN[:, 2]) % H, SN[:, 2]): cv2.circle(sm, (int(x * 4), int(y * 4)), int(s * 3.2), 255, -1, cv2.LINE_AA, 2)
    b += (cv2.GaussianBlur(sm.astype(np.float32) / 255, (0, 0), .7) * (.05 + .10 * u))[..., None] * np.array([.75, .82, .85], np.float32)
    ang = -6 - 14 * u                                                  # ゆっくり頭が下がり、少しずつ傾く
    ids = DEAD; h, w = ids.shape; M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0); r = cv2.warpAffine((ids > 0).astype(np.uint8) * 255, M, (w, h), flags=cv2.INTER_LINEAR)
    mm = np.zeros((H, W), np.uint8); x0, y0 = int(960 - w / 2), int(540 - h / 2); ys, xs = slice(max(0, y0), min(H, y0 + h)), slice(max(0, x0), min(W, x0 + w))
    mm[ys, xs] = r[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
    P.layer(b, mm, mixc((.03, .08, .12), (.006, .012, .018), u), 8, .4 * (1 - u * .5))
    return np.clip(P.finish(b), 0, 1)
def clip(out, dur=600.0, fps=30):                                    # 10分。動きがゆっくりなので15コマ/秒で描き、1コマを2回ずつ流す
    import subprocess
    from multiprocessing import Pool
    n = int(dur * 15); p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                                              "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-g", "60", out], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for im in pool.imap(_f, [(i / (n - 1), i / 15) for i in range(n)], chunksize=8): bb = im.tobytes(); p.stdin.write(bb); p.stdin.write(bb)
    p.stdin.close(); p.wait()
def _f(a): return (frame(*a) * 255).astype(np.uint8)

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "clip": clip(f"{BD}/sink.mp4"); print(f"{BD}/sink.mp4")
elif __name__ == "__main__":
    ims = [cv2.resize((frame(u, u * 60)[..., ::-1] * 255).astype(np.uint8), (640, 360)) for u in (0, .25, .5, .75, 1.0, .9)]
    cv2.imwrite(f"{BD}/sink_sheet.jpg", np.vstack([np.hstack(ims[:3]), np.hstack(ims[3:])])); print(f"{BD}/sink_sheet.jpg")
