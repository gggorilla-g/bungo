# whalefall3d.py — 鯨骨生物群集の、動かない部分（海底と骨）を光の計算（tools/c/wf.c）で描く。カメラは固定
#   単位は 1 = 1m。ザトウクジラ（全長およそ13m）の骨を、海底に横たわった形で並べる：頭の骨（吻と頭蓋）、下あご2本、背骨の椎骨約50個（突起つき）、肋骨14対（左右に倒れて広がる）
#   照明は深海の撮影と同じ、カメラ横の2灯。水は赤から先に吸う（遠いほど青緑）
#   python3 tools/whalefall3d.py <段階0-4> [幅] → build_whalefall/r<段階>.png
import ctypes, math, os, subprocess, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); BD = "build_whalefall"; os.makedirs(BD, exist_ok=True)
SO = f"{BD}/libwf.so"
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(f"{HERE}/c/wf.c"):
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", f"{HERE}/c/wf.c", "-o", SO, "-lm"], check=True)
LIB = ctypes.CDLL(os.path.abspath(SO)); fp = ctypes.POINTER(ctypes.c_float)
def F(a): return np.ascontiguousarray(a, np.float32).ctypes.data_as(fp)
R = np.random.default_rng(5)
def cap(a, b, r0, r1=None): return [0, *a, *b, r0, r0 if r1 is None else r1, 0, 0, 0]
def ell(c, rx, ry, rz): return [1, *c, rx, ry, rz, 0, 0, 0, 0, 0]
def disc(a, b, r, rr): return [2, *a, *b, r, rr, 0, 0, 0]
def skeleton():
    P = []; Y0 = .26
    # 頭の骨：上から見ると細長い三角（ザトウクジラの吻）。平たい楕円体を先へ行くほど細く並べ、後ろに幅の広い頭蓋
    for k in range(7):
        u = k / 6; P.append(ell((.5 + 2.4 * u, .16 + .12 * u, .05), .55, .10 + .10 * u, .18 + .62 * u ** .8))
    P += [ell((3.2, .38, .05), .55, .30, .95), ell((3.55, .30, .05), .35, .26, .7)]
    for s in (-1, 1):                                                     # 下あご：外へ弓なりの長い骨（はずれて横に落ちている）
        pts = [(.2 + k * .42, .12, s * (.55 + .55 * math.sin(math.pi * k / 8) + .25 * k / 8)) for k in range(9)]
        for a, b in zip(pts, pts[1:]): P.append(cap(a, b, .085, .08))
    # 背骨：x=3.8〜12.6、尾へ行くほど小さい。少しうねる
    N = 50; xs = np.linspace(3.8, 12.6, N)
    for k, x in enumerate(xs):
        u = k / (N - 1); r = .24 * (1 - .78 * u ** 1.3) + .03; z = .18 * math.sin(x * .45) ; y = Y0 * (1 - .55 * u) + .02
        w = .14 * (1 - .6 * u) + .03
        P.append(disc((x - w / 2, y, z), (x + w / 2, y, z), r, .035))
        if u < .75:                                                       # 神経棘（上）と横突起（左右）
            h = .22 * (1 - u) + .05; P.append(cap((x, y + r * .8, z), (x + .07, y + r + h, z + .02), .04 * (1 - u) + .018, .025))
            if .1 < u < .6:
                for s in (-1, 1): P.append(cap((x, y, z + s * r * .8), (x + .02, y - .05, z + s * (r + .35 * (1 - u))), .03, .018))
    # 肋骨：14対。背骨の横から外へ出て、すぐ海底まで倒れ、泥の上に弧を描いて横たわる
    for k in range(14):
        x0 = 4.0 + k * .26; u = k / 13; L = 1.9 * (1 - .45 * abs(u - .35)); z0 = .18 * math.sin(x0 * .45)
        for s in (-1, 1):
            pts = []
            for q in range(8):
                v = q / 7; ang = v * 1.2
                pts.append((x0 + .35 * v + .04 * R.normal(), max(.04, Y0 + .06 - .5 * min(1, v * 2.5)) + .02 * math.sin(math.pi * v), z0 + s * (.22 + L * math.sin(ang) * .95)))
            for a, b in zip(pts, pts[1:]): P.append(cap(a, b, .045, .04))
    return np.array(P, np.float32)
PARTS = skeleton(); LIB.build(len(PARTS), F(PARTS), ctypes.c_float(.5))
def cam(eye, tgt):
    eye, tgt = np.array(eye, float), np.array(tgt, float); f = tgt - eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    return np.concatenate([eye, f, r, u]).astype(np.float32)
CAM = cam((6.2, 3.4, -7.4), (6.4, .15, .3)); FOV = .52
def render(stage, w=1920, h=1080, boneA=1.0):
    out = np.zeros((h, w, 3), np.float32); dep = np.zeros((h, w), np.float32)
    LIB.render(w, h, F(CAM), ctypes.c_float(FOV), ctypes.c_float(0.0), stage, ctypes.c_float(boneA), out.ctypes.data_as(fp), dep.ctypes.data_as(fp)); return out, dep
def tone(x, ex=1.0): x = x * ex; return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)
if __name__ == "__main__":
    import time; st = int(sys.argv[1]) if len(sys.argv) > 1 else 3; w = int(sys.argv[2]) if len(sys.argv) > 2 else 960
    t0 = time.time(); img, dep = render(st, w, w * 9 // 16); print(len(PARTS), "部品", round(time.time() - t0, 1), "秒")
    np.save(f"{BD}/r{st}_lin.npy", img); np.save(f"{BD}/r{st}_dep.npy", dep)
    cv2.imwrite(f"{BD}/r{st}.png", (tone(img, 1.6)[..., ::-1] * 255).astype(np.uint8)); print(f"{BD}/r{st}.png")
