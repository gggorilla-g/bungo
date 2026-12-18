# whalefall_life2.py — 生きている時期の場面のあいだを、192秒かけて少しずつ変える（持ち主「全ての変化は徐々に」）
#   AB：生まれたばかりの子が、少しずつ大きくなる ／ BC：子が離れていき、イワシの群れが奥から来る
#   CD：群れが去り、海が夜の色になり、母はゆっくり頭を下へ向けて歌う姿勢に ／ DE：夜が明けて姿勢をもどし、生まれた子が下から寄ってくる
#   EF：子が離れていき、海が冷たい色に ／ FS：泳ぎがゆっくり止まり、少し傾いて沈みはじめる（沈む場面へ）
#   RE：深海から上へもどる（骨の礁が下へ遠ざかり、海が明るくなり、最後に親子が下から上がってくる＝「親になる」場面へ）
#   python3 tools/whalefall_life2.py koma ／ tr <AB|BC|CD|DE|EF|FS|RE> → build_whalefall/l2_<名>.mp4
import math, os, sys, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import whalefall_life as Lf
K = Lf.K; C = Lf.C; W, H, FPS, L, BD = Lf.W, Lf.H, Lf.FPS, Lf.L, Lf.BD
def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def mix(a, b, u): return tuple(np.array(a) * (1 - u) + np.array(b) * u)
def mixp(P, Q, u): return [mix(a, b, u) for a, b in zip(P, Q)]
PW, PC, PN = Lf.PAL["warm"], Lf.PAL["cold"], Lf.PAL["night"]
RAY = {"A": .13, "B": .13, "C": .09, "D": .03, "E": .13, "F": .08}
def whale_s(b, ids, cx, cy, col, sh=8, ang=0.0, sc=1.0):
    if sc != 1.0: ids = cv2.resize(ids, None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST)
    Lf.whale(b, ids, cx, cy, col, sh, ang)
def bg(t, P, ray):
    b = np.zeros((H, W, 3), np.float32) + np.array(P[0], np.float32)
    for k, bd in enumerate(Lf.BANDS): bd.draw(b, t * Lf.SPD[k] * bd.period / L, P[k + 1])
    if ray > .001: K.rays(b, t, strength=ray, drift=2400 / L)
    return b
def my(t, per=8.0): return 560 + 10 * math.sin(2 * math.pi * t / per - .8)
def mom_col(P): return mix(P[5], (0, 0, 0), .55)
def calf_nb(b, fi, t, P, dx=0, dy=0, sc=1.0):
    whale_s(b, Lf.NB_[(fi // 2) % len(Lf.NB_)], 1080 + 30 * math.sin(t * 2 * math.pi / 96) + dx, 400 + 14 * math.sin(t * 2 * math.pi / 64 + 1) + dy, mix(P[4], P[5], .5), 5, sc=sc)
def calf_ci(b, fi, t, P, dx=0, dy=0):
    Lf.whale(b, Lf.CI[(fi // 2) % len(Lf.CI)], 1160 + 40 * math.sin(t * 2 * math.pi / 96) + dx, 380 + 20 * math.sin(t * 2 * math.pi / 64 + 1) + dy, mix(P[4], P[5], .45), 6)
def mom_sing(b, fi, t, P, u, sx_y):                                # u：0 泳ぐ姿 → 1 歌う姿勢（頭を下へ、ほぼ止まる）
    ang = -72 * ss(u); sc = 1.0 - .2 * ss(u); y = sx_y + (540 - sx_y) * ss(u)
    k = (fi // 2) % len(Lf.MI) if u < .3 else int(((fi // 2) % len(Lf.MI)) * (1 - ss((u - .3) / .4)))   # 尾の動きがゆっくり止まる
    col = mix(mom_col(P), mix(P[5], (0, 0, 0), .6), u)
    if u < .85: whale_s(b, Lf.MI[k], 960, y, col, 8, ang, sc)
    else:                                                          # 最後に、止まった形（歌う姿勢の絵）へ、紙を重ねかえるように移る
        w = ss((u - .85) / .15); m0 = np.zeros((H, W), np.uint8); m1 = np.zeros((H, W), np.uint8)
        Lf.paste_ids(m0, cv2.resize(Lf.MI[0], None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST), 960, y, ang); Lf.paste_ids(m1, Lf.SING, 960, y, ang)
        m = ((m0.astype(np.float32) * (1 - w) + m1.astype(np.float32) * w) > 127).astype(np.uint8) * 255; K.layer(b, m, col, 8, .35)
def tr_frame(name, i, n):
    u = i / (n - 1); t = i / 15.0; fi = 2 * i; uu = ss(u)
    if name == "AB":
        P = PW; b = bg(t, P, .13); calf_nb(b, fi, t, P, dx=80 * uu, dy=-20 * uu, sc=1 + .28 * uu)          # 子が少しずつ大きくなる（.78倍 → 1倍）
        Lf.whale(b, Lf.MI[(fi // 2) % len(Lf.MI)], 960, my(t), mom_col(P))
    elif name == "BC":
        P = PC; b = bg(t, P, mix((.13,), (.09,), uu)[0])
        sx = 2600 + (1150 - 2600) * ss(u / .8); Lf.school(b, t, sx, 300, 62, mix(P[2], P[3], .5))         # 群れが奥から来る
        if u < .7: calf_ci(b, fi, t, P, dx=1400 * ss(u / .7), dy=-60 * ss(u / .7))                       # 子が前へ離れていく
        Lf.whale(b, Lf.MI[(fi // 2) % len(Lf.MI)], 960, my(t) + 40 * uu, mom_col(P))
    elif name == "CD":
        P = mixp(PC, PN, uu); b = bg(t, P, .09 + (.03 - .09) * uu)
        sx = 1150 + 120 * math.sin(t * 2 * math.pi / L) - 2400 * ss(u / .6)
        if sx > -900: Lf.school(b, t, sx, 300, 62, mix(P[2], P[3], .5))
        mom_sing(b, fi, t, P, ss((u - .3) / .7), my(t) + 40)
    elif name == "DE":
        P = mixp(PN, PW, uu); b = bg(t, P, .03 + .10 * uu)
        v = 1 - ss(u / .6); ang = -72 * v + 2 * math.sin(t * 2 * math.pi / 96) * v; sc = 1.0 - .2 * v; y = 540 + (my(t) - 540) * (1 - v)
        if v > .15:
            w = ss((v - .15) / .1); m0 = np.zeros((H, W), np.uint8); m1 = np.zeros((H, W), np.uint8)
            Lf.paste_ids(m1, Lf.SING, 960, y, ang); Lf.paste_ids(m0, cv2.resize(Lf.MI[0], None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST), 960, y, ang)
            m = ((m0.astype(np.float32) * (1 - w) + m1.astype(np.float32) * w) > 127).astype(np.uint8) * 255; K.layer(b, m, mix(P[5], (0, 0, 0), .55 + .05 * v), 8, .35)
            mom = None
        else: mom = (Lf.MI[int(((fi // 2) % len(Lf.MI)) * ss(1 - v / .15))], 960, y, ang, sc)
        if u > .45: calf_nb(b, fi, t, P, dy=600 * (1 - ss((u - .45) / .55)))                                 # 生まれた子が、下から寄ってくる
        if mom is not None: whale_s(b, mom[0], mom[1], mom[2], mom_col(P), 8, mom[3], mom[4])
    elif name == "EF":
        P = mixp(PW, PC, uu); b = bg(t, P, .13 + (.08 - .13) * uu)
        if u < .75: calf_nb(b, fi, t, P, dx=1500 * ss(u / .75), dy=-80 * ss(u / .75), sc=1 + .28 * ss(u / .75))
        k = int(fi / (2 + uu)) % len(Lf.MI); Lf.whale(b, Lf.MI[k], 960, 560 + 10 * math.sin(2 * math.pi * t / (8 + 4 * uu) - .8), mom_col(P))
    elif name == "FS":
        import whalefall_paper_sink as S
        P = PC; b = bg(t, P, .08); v = ss(u / .8)
        k = int(((fi // 3) % len(Lf.MI)) * (1 - v)); ang = -6 * v; y = 560 + (540 - 560) * v
        m0 = np.zeros((H, W), np.uint8); Lf.paste_ids(m0, Lf.MI[k], 960, y, ang)
        if v > .8:
            m1 = np.zeros((H, W), np.uint8); Lf.paste_ids(m1, (S.DEAD > 0).astype(np.uint8), 960, 540, ang); w = ss((v - .8) / .2)
            m0 = ((m0.astype(np.float32) * (1 - w) + m1.astype(np.float32) * 255 * w) > 127).astype(np.uint8) * 255
        K.layer(b, m0, mix(mom_col(P), (.03, .08, .12), v), 8, .35)
        im = K.finish(b)
        if u > .85:                                                # 最後の約30秒で、沈む場面のはじまりの絵へ少しずつ
            w = ss((u - .85) / .15); im = im * (1 - w) + S.frame(0.0, t - (L - 0)) * w
        return (np.clip(im, 0, 1) * 255).astype(np.uint8)
    elif name == "RE":
        import whalefall_deep2 as D2
        if u < .45:                                                # 骨の礁が下へ遠ざかる（カメラが上へ）
            f = D2.frame0(4.0, t % L, t + L).astype(np.float32) / 255; dy = int(900 * ss(u / .45))
            plain = (K.finish(D2.D.BG + np.roll(D2.D.SNOWF, int(t * H / L), 0) * .6)).astype(np.float32)   # 泥のない、ただの深い水
            im = plain.copy(); im[dy:] = f[:H - dy]; wr = np.clip((np.arange(H) - dy) / 200.0, 0, 1)[:, None, None]; im = plain * (1 - wr) + im * wr   # さかいめを200pxでなじませる                      # 上は、いちばん上の水の色でうめる
            g = ss((u - .25) / .2); im = im * (1 - g) + plain * g
            return (np.clip(im, 0, 1) * 255).astype(np.uint8)
        w2 = ss((u - .45) / .35); P = mixp([tuple(np.array(Lf.PAL["night"][-1]) * .8)] * 6, PW, w2)   # 暗い紺から、あたたかい海の色へ
        tl = t - 2 * L; b = bg(tl, P, .13 * w2)
        if u > .7:
            r = 1 - ss((u - .7) / .3)                                # 親子が下から上がってくる（終わりで「親になる」場面の最初と同じ位置）
            calf_nb(b, fi, tl, P, dy=700 * r); Lf.whale(b, Lf.MI[(fi // 2) % len(Lf.MI)], 960, my(tl) + 700 * r, mom_col(P))
    return (K.finish(b) * 255).astype(np.uint8)
DUR = {"RE": 384.0}
def _tf(a): return tr_frame(*a)
def render(jobs, fn, out, seg=450):                               # 15コマ/秒で描いて1コマを2回ずつ。30秒ごとの小分けで書き出し、途中で止まっても続きから（.done のある分は飛ばす）
    from multiprocessing import Pool
    d = out[:-4] + "_seg"; os.makedirs(d, exist_ok=True); parts = []
    for s0 in range(0, len(jobs), seg):
        pf = f"{d}/{s0 // seg:04d}.mp4"; parts.append(pf)
        if os.path.exists(pf + ".done"): continue
        pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-g", "60", pf], stdin=subprocess.PIPE)
        with Pool(2) as pool:
            for im in pool.imap(fn, jobs[s0:s0 + seg], chunksize=8): bb = im.tobytes(); pr.stdin.write(bb); pr.stdin.write(bb)
        pr.stdin.close(); pr.wait(); open(pf + ".done", "w").close()
    open(f"{d}/list.txt", "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{d}/list.txt", "-c", "copy", out], check=True)
def render_tr(name, out):
    n = int(DUR.get(name, L) * 15); render([(name, i, n) for i in range(n)], _tf, out)
if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "koma":
        names = sys.argv[2].split(",") if len(sys.argv) > 2 else ["AB", "BC", "CD", "DE", "EF", "FS", "RE"]; rows = []
        for nm in names:
            n = int(DUR.get(nm, L) * 15); rows.append(np.hstack([cv2.resize(tr_frame(nm, int(u * (n - 1)), n)[..., ::-1], (480, 270)) for u in (0, .25, .5, .75, 1.0)]))
        cv2.imwrite(f"{BD}/l2_koma.jpg", np.vstack(rows)); print(f"{BD}/l2_koma.jpg")
    elif cmd == "tr": nm = sys.argv[2]; out = f"{BD}/l2_{nm}.mp4"; render_tr(nm, out); print(out)
