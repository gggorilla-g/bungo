# kaerubowl.py — すりばち形の木琴の坂に、同じ玉を4つ、2小節おきに落とす。かえるの歌の輪唱になる（つなげない版：最後まで走らせて黒く落とす）
#   12/28 持ち主「ループしない方がうちの動画的には良いのでは」「ウィニングランみたいな感じでブラックアウトでいい。まあ実験」
#   12/28 持ち主「柱の揺れとか噛み合いのモデリングがずれててきもい。萎える」→ 描き方を作り直し：
#     前は柱1本ずつの絵を奥から順に重ねていた（長い柱で前後が逆になり、継ぎ目が食い違う）。いまは画素ごとに奥行きを比べる（Zバッファ）。玉と糸も同じ奥行きで隠れる
#     柱の揺れは、当たった柱だけが少し沈んで戻る（ゆれ返し・となりへの伝わりはやめた）
#   12/28 持ち主「円柱にしたら。一つづつ」→ 音1つにつき丸い柱を1本。太さ＝音の高さ、間かく＝音の長さ。玉は柱の上から上へ跳ぶ
#   12/28 持ち主「円柱が綺麗な模様みたいな感じになって乗ったところが光ったりしたら可愛い。なんなら球をカエルのモデリングにしても可愛い」
#     → 柱を3つの輪にならべる（地面に輪の線、まん中に池）。乗った柱の上の面が光る。玉は球を組んだかえる（FROG=0 で玉にもどる）
#   はじめは2つめの玉が落ちてくる所から。4つめが最後の柱をふんで穴に落ちたあと、1.3秒で黒くなる
import os, sys, math, subprocess, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, chordwood as C, kaeruroad as R
cv2.setNumThreads(1)
W, H, FPS = 1080, 1920, 60; TK, DUR, MID, NK, ENT, ONE, Q = R.TK, R.DUR, R.MID, R.NK, R.ENT, R.ONE, R.Q
ROUT, PIT, VEL, HT, RB, G = 477.0, 104.0, 400.0, 215.0, 24.0, 2400.0; EL = math.radians(48); SE, CE = math.sin(EL), math.cos(EL); DD, FF, CYS = 7000.0, 7000.0, 1010.0; A0 = -2.5; RH = 1560; INF = np.float32(1e9)
th = np.linspace(-.9, 2 * math.pi * 3.6, 80000); rr = ROUT - PIT * th / (2 * math.pi); CUM = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rr), rr[:-1] * np.diff(th)))]); CUM -= np.interp(0, th, CUM); LT = VEL * ONE
def plan(s, off=0.0): t = np.interp(s, CUM, th); r = np.interp(s, CUM, rr) + off; return r * np.cos(A0 + t), r * np.sin(A0 + t)
def hgt(s): return HT * (1 - s / LT) + 26
def proj(x, y, z): s = FF / (DD - y * SE - z * CE); return W / 2 + x * s, CYS - (y * CE - z * SE) * s, s      # 画面の位置（1倍）と縮尺
def dep(x, y, z): return DD - y * SE - z * CE                                                                  # 奥行き（小さいほど手前）
def klen(m): return 110 * 2 ** (-(m - 60) / 9.0)
LIGHT = np.array([-.55, .83])
def face(img, zb, own, P2, D, top, color=None, tex=None, src=None, quad=None):
    h, w = zb.shape; mk = np.zeros((h, w), np.uint8); cv2.fillConvexPoly(mk, np.round(P2 * 16).astype(np.int32), 255, cv2.LINE_8, 4); ys, xs = np.nonzero(mk)
    if not len(ys): return
    co = np.linalg.lstsq(np.c_[P2, np.ones(len(P2))], D, rcond=None)[0]; d = (co[0] * xs + co[1] * ys + co[2]).astype(np.float32); ok = d < zb[ys, xs]; ys, xs, d = ys[ok], xs[ok], d[ok]; zb[ys, xs] = d; own[ys, xs] = top
    if tex is None: y0, y1 = P2[:, 1].min(), P2[:, 1].max(); img[ys, xs] = color * (1 - .55 * np.clip((ys - y0) / max(1, y1 - y0), 0, 1) ** .8)[:, None]
    else: img[ys, xs] = cv2.warpPerspective(tex, cv2.getPerspectiveTransform(src, (P2 if quad is None else quad).astype(np.float32)), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[ys, xs]
RINGS = [(450.0, 16, 205.0), (320.0, 8, 135.0), (200.0, 8, 70.0)]              # 輪の半径・1周の拍数・柱の高さ。外の輪＝はじめの4小節、中の輪＝「クワ クワ クワ クワ」、内の輪＝おわりの2小節
def _pk(k):
    b = TK[k] / Q; r = 0 if b < 16 - 1e-6 else 1 if b < 24 - 1e-6 else 2; rad, per, hh = RINGS[r]; a = A0 + 2 * math.pi * (b - (0, 16, 24)[r]) / per; return rad * math.cos(a), rad * math.sin(a), hh
PK = np.array([_pk(k) for k in range(NK)])                                       # 柱のまん中＝着地する点（x, z, 高さ）。同じ輪の上では、柱の間かく＝音の長さ
def crad(m): return 35 * 2 ** (-(m - 60) / 12.0)                                 # 柱の太さ＝音の高さ（太いほど低い）
_g = np.mgrid[0:160, 0:160].astype(np.float32); _r = np.hypot(_g[0] - 79.5, _g[1] - 79.5) / 80; _n = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, (160, 160)).astype(np.float32), (0, 0), 9) * 6
RING = (.93 + .07 * np.sin(_r * 26 + _n * 2.2) + .05 * np.clip((_r - .86) / .1, 0, 1))[..., None].astype(np.float32)     # 年輪（切り口）とふちの明るさ
def make_tread(k):
    """丸い柱を1本。多角形（44面）で描く"""
    cx, cz, ch = PK[k]; rad = crad(MID[k]); NS = 44; an = np.arange(NS) * 2 * math.pi / NS; ox, oz = cx + rad * np.cos(an), cz + rad * np.sin(an)
    u = min(1, max(0, (MID[k] - 60) / 9)); tone = np.array([.66, .43, .26], np.float32) * (1 - u) + np.array([.95, .80, .56], np.float32) * u
    tx, ty, _ = proj(ox, ch + 0 * ox, oz); bx, by, _ = proj(ox, 0 * ox, oz); td, bd = dep(ox, ch + 0 * ox, oz), dep(ox, 0 * ox, oz)
    x0 = int(math.floor(min(tx.min(), bx.min()))) - 2; y0 = int(math.floor(min(ty.min(), by.min()))) - 2; w2 = (int(math.ceil(max(tx.max(), bx.max()))) + 3 - x0) * 2; h2 = (int(math.ceil(max(ty.max(), by.max()))) + 3 - y0) * 2
    img = np.zeros((h2, w2, 3), np.float32); zb = np.full((h2, w2), INF, np.float32); own = np.zeros((h2, w2), np.float32); tp = np.stack([(tx - x0) * 2, (ty - y0) * 2], 1); bp = np.stack([(bx - x0) * 2, (by - y0) * 2], 1)
    for i in range(NS):                                                    # 側面（手前を向いた面だけ）
        j = (i + 1) % NS; am = an[i] + math.pi / NS; nn = np.array([math.cos(am), math.sin(am)])
        if nn[1] < -.05: continue
        face(img, zb, own, np.array([tp[i], tp[j], bp[j], bp[i]]), np.array([td[i], td[j], bd[j], bd[i]]), 0, color=tone * (.30 + .30 * max(0, float(nn @ LIGHT)) + .08 * max(0, nn[1])))
    sq = np.array([[-rad, -rad], [rad, -rad], [rad, rad], [-rad, rad]]); qx, qy, _ = proj(cx + sq[:, 0], ch + 0 * sq[:, 0], cz + sq[:, 1]); Q4 = np.stack([(qx - x0) * 2, (qy - y0) * 2], 1).astype(np.float32)
    face(img, zb, own, tp, td, 1, tex=(RING * tone).astype(np.float32), src=np.float32([[0, 0], [160, 0], [160, 160], [0, 160]]), quad=Q4)      # 上の面（切り口）
    return x0 * 2, y0 * 2, img, zb, own
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); dd_ = np.hypot((xx_ - W / 2) / 800, (yy_ - CYS) / 1050); BG = (np.array([.17, .115, .08], np.float32) * (np.clip(1.08 - dd_, .18, 1) ** 1.7)[..., None]).astype(np.float32)
BG2 = cv2.resize(BG[:RH], (W * 2, RH * 2), interpolation=cv2.INTER_LINEAR)
def _ground():
    a = np.linspace(0, 2 * math.pi, 400); mk = np.zeros((RH * 2, W * 2), np.uint8)
    def ring(rad): x, y, _ = proj(rad * np.cos(a), 0 * a, rad * np.sin(a)); return np.round(np.stack([x * 2, y * 2], 1) * 16).astype(np.int32)
    cv2.fillPoly(mk, [ring(118)], 255, cv2.LINE_AA, 4); f = (mk.astype(np.float32) / 255)[..., None]; BG2[:] = BG2 * (1 - f) + np.array([.035, .05, .06], np.float32) * f      # まん中の池
    mk[:] = 0; cv2.polylines(mk, [ring(118)], True, 255, 5, cv2.LINE_AA, 4); f = (mk.astype(np.float32) / 255 * .5)[..., None]; BG2[:] = BG2 * (1 - f) + np.array([.42, .33, .22], np.float32) * f
    mk[:] = 0
    for rad, _, _ in RINGS: cv2.polylines(mk, [ring(rad)], True, 255, 3, cv2.LINE_AA, 4)
    f = (mk.astype(np.float32) / 255 * .22)[..., None]; BG2[:] = BG2 * (1 - f) + np.array([.62, .48, .30], np.float32) * f                                                # 輪の線
_ground(); TR = [make_tread(k) for k in range(NK)]
FROG = os.environ.get("FROG", "1") == "1"
BCOL = [(122, 204, 92), (186, 220, 84), (84, 196, 150), (222, 214, 96)] if FROG else [C.col(0), C.col(3), C.col(6), C.col(9)]
def _spr(c): return np.clip(T.sprite(c, 44), 0, 1).astype(np.float32)
SPR = [_spr(c) for c in BCOL]; SPD = [_spr(tuple(int(v * .78) for v in c)) for c in BCOL]; SPW = _spr((244, 240, 226)); SPK = _spr((26, 24, 22)); SRAD = SPR[0].shape[0] / 2 / 44; LCOL = np.array([1.0, .93, .80], np.float32)
T0 = ENT[1] - .7; TEND = ENT[3] + TK[NK - 1]; NFV = int(round((TEND + 1.7 - T0) * FPS))
SCK = [float(proj(PK[k, 0], PK[k, 2], PK[k, 1])[2]) for k in range(NK)]
VOUT = -PK[-1, :2] / .5
def ball(tau):      # (x, 玉の底の高さ, z, 濃さ, 着地からの秒, 影を落とす高さ)。柱から柱へ、同じ重力の放物線で跳ぶ
    if tau < 0: return PK[0, 0], PK[0, 2] + .5 * G * tau * tau, PK[0, 1], 1.0, 9.0, PK[0, 2]
    j = min(NK - 1, int(np.searchsorted(TK, tau, "right")) - 1); e = tau - TK[j]
    if j == NK - 1: x, z = PK[j, :2] + VOUT * e; y = PK[j, 2] + .5 * G * .42 * e - .5 * G * e * e; return x, y, z, max(0.0, min(1, (y + 60) / 60)), e, None
    D = DUR[j]; q = PK[j] + (PK[j + 1] - PK[j]) * (e / D); return q[0], q[2] + .5 * G * e * (D - e), q[1], 1.0, e, q[2]
def region(x0, y0, w, h): a, b, c, d = max(0, x0), max(0, y0), min(W * 2, x0 + w), min(RH * 2, y0 + h); return (a, b, c, d) if c > a and d > b else None
def frame(fi):
    t = T0 + fi / FPS; buf = BG2.copy(); zb = np.full((RH * 2, W * 2), INF, np.float32); lit = {}; dip = np.zeros(NK); bl = {}
    for b in range(4):
        tau = t - ENT[b]
        if tau < -.75 or tau > ONE + .5: continue
        x, y, z, al, e, gh = ball(tau)
        if al <= 0: continue
        bl[b] = (x, y, z, al, tau, e, gh)
        if tau >= 0:
            ee = tau - TK[:NK]; on = (ee >= 0) & (ee < 1.2); dip += np.where(on, 6 * np.exp(-np.maximum(ee, 0) / .11) * (1 - np.exp(-np.maximum(ee, 0) / .012)), 0)   # 当たった柱だけ少し沈んで戻る
            for k in np.nonzero(on)[0]: lit[k] = max(lit.get(k, (0, 0)), (.72 * math.exp(-ee[k] / .3), b))
    for k in range(NK):                                                   # 柱：画素ごとに奥行きを比べて描く
        x0, y0, img, zp, own = TR[k]; y0 += int(round(dip[k] * CE * SCK[k] * 2)); r = region(x0, y0, zp.shape[1], zp.shape[0])
        if r is None: continue
        a, b_, c, d = r; sl = (slice(b_ - y0, d - y0), slice(a - x0, c - x0)); zr = zb[b_:d, a:c]; m = zp[sl] < zr; col = img[sl]
        if k in lit: av, bb = lit[k]; col = 1 - (1 - col) * (1 - (own[sl] * av)[..., None] * (np.array(BCOL[bb], np.float32) / 255))
        buf[b_:d, a:c][m] = col[m]; zr[m] = zp[sl][m]
    for b, (x, y, z, al, tau, e, gh) in bl.items():                       # 玉の影（その柱の面にだけ落とす）
        if gh is None: continue
        gx, gy, gs = proj(x, gh, z); gd = dep(x, gh, z); hh = max(0, y - gh); sg = (12 + hh * .09) * gs * 2; n = int(sg * 3); r = region(int(gx * 2) - n, int(gy * 2) - n, 2 * n + 1, 2 * n + 1)
        if r is None: continue
        a, b_, c, d = r; yy, xx = np.mgrid[b_:d, a:c].astype(np.float32); f = .46 / (1 + hh / 45) * np.exp(-((xx - gx * 2 - 6) ** 2 + ((yy - gy * 2 - 4) / SE) ** 2) / (2 * sg * sg)) * (np.abs(zb[b_:d, a:c] - gd) < 60); buf[b_:d, a:c] *= (1 - f)[..., None]
    for b, b2 in ((0, 1), (1, 2), (2, 3), (3, 0)):                         # 玉どうしをつなぐ糸（柱の向こうでは隠れる）
        if b in bl and b2 in bl and bl[b][4] >= 0 and bl[b2][4] >= 0:
            A, B = bl[b], bl[b2]; pu = math.exp(-A[5] / .22) if abs(A[5] - B[5]) < .02 else 0.0; al = min(A[3], B[3], 1, A[4] / .3, B[4] / .3) * (.55 + .45 * pu)
            ax, ay, _ = proj(A[0], A[1] + RB, A[2]); bx, by, _ = proj(B[0], B[1] + RB, B[2]); da, db = dep(A[0], A[1] + RB, A[2]), dep(B[0], B[1] + RB, B[2]); ax, ay, bx, by = ax * 2, ay * 2, bx * 2, by * 2
            r = region(int(min(ax, bx)) - 6, int(min(ay, by)) - 6, int(abs(ax - bx)) + 13, int(abs(ay - by)) + 13)
            if r is None: continue
            a, b_, c, d = r; mk = np.zeros((d - b_, c - a), np.uint8); cv2.line(mk, (int((ax - a) * 16), int((ay - b_) * 16)), (int((bx - a) * 16), int((by - b_) * 16)), 255, 4 if pu < .35 else 6, cv2.LINE_AA, 4)
            yy, xx = np.mgrid[b_:d, a:c].astype(np.float32); tt = np.clip(((xx - ax) * (bx - ax) + (yy - ay) * (by - ay)) / max(1.0, (bx - ax) ** 2 + (by - ay) ** 2), 0, 1); f = (mk.astype(np.float32) / 255 * al * (zb[b_:d, a:c] > da + (db - da) * tt - 4))[..., None]; buf[b_:d, a:c] = buf[b_:d, a:c] * (1 - f) + LCOL * f
    for b, (x, y, z, al, tau, e, gh) in sorted(bl.items(), key=lambda q: -dep(q[1][0], q[1][1], q[1][2])):   # 玉（かえる）
        kq = 1 - .2 * math.exp(-e / .05) if e < .25 else 1.0
        if not FROG: parts = [(SPR[b], 0, 0, 1, 1, kq)]
        else:
            j = min(NK - 1, int(np.searchsorted(TK, max(tau, 0), "right")) - 1); hd = (PK[j + 1, :2] - PK[j, :2]) if j < NK - 1 and tau >= 0 else (-PK[j, :2] if tau >= 0 else PK[1, :2] - PK[0, :2]); hd = hd / max(1e-6, np.hypot(*hd))
            fl = math.sin(math.pi * min(1, e / DUR[j])) if (tau >= 0 and j < NK - 1 and DUR[j] > .3) else 0.0                # とんでいる間は後ろ足がのびる
            parts = [(SPR[b], 0, 0, .66, 1.08, kq * .74)]
            for sd in (-1, 1):
                parts += [(SPD[b], sd * (.86 - .22 * fl), -.42 - .85 * fl, .28 - .1 * fl, .44, 1), (SPD[b], sd * .62, .86, .14, .22, 1),
                          (SPR[b], sd * .50, .42, 1.00 * kq, .34, 1), (SPW, sd * .52, .46, 1.24 * kq, .27, 1), (SPK, sd * .53, .52, 1.42 * kq, .12, 1)]
        pp = []
        for spr, sd, fw, up, rr_, sq in parts:
            if FROG: px, pz = x + (hd[0] * fw - hd[1] * sd) * RB, z + (hd[1] * fw + hd[0] * sd) * RB
            else: px, pz = x, z
            py = y + up * RB; pp.append((dep(px, py, pz) - rr_ * RB, spr, px, py, pz, rr_, sq))
        for dz, spr, px, py, pz, rr_, sq in sorted(pp, key=lambda q: -q[0]):
            X, Y, s_ = proj(px, py, pz); sz = max(4, int(round(rr_ * RB * s_ * 2 * SRAD * 2))); hq = max(3, int(round(sz * sq))); sp = cv2.resize(spr, (sz, hq), interpolation=cv2.INTER_AREA); x0, y0 = int(round(X * 2 - sz / 2)), int(round(Y * 2 - hq / 2)); r = region(x0, y0, sz, hq)
            if r is None: continue
            a_, b_, c_, d_ = r; s2 = sp[b_ - y0:d_ - y0, a_ - x0:c_ - x0] * al * (zb[b_:d_, a_:c_] > dz)[..., None]; q = buf[b_:d_, a_:c_]; q *= 1 - s2[..., 3:4]; q += s2[..., :3]
    full = BG.copy(); full[:RH] = cv2.resize(buf, (W, RH), interpolation=cv2.INTER_AREA)
    def draw(dr):
        T.fit_text(dr, (W / 2, 190), "同じ道を" if FROG else "かえるの歌の柱に", 64, 980, (255, 214, 128, 255)); T.fit_text(dr, (W / 2, 274), "かえる4匹が跳ぶと？" if FROG else "玉を4つ落とすと？", 64, 980, (246, 238, 226, 255))
        a = int(255 * min(1, max(0, (t - ENT[1] - .3) / .4)))
        if a > 0: T.fit_text(dr, (W / 2, 1650), "遅れて跳ぶだけで輪唱になる" if FROG else "遅れて落とすだけで輪唱になる", 50, 980, (255, 226, 150, a))
        dr.text((W / 2, 1730), "ONE PATH, FOUR FROGS, TWO BARS APART" if FROG else "ONE PATH, FOUR BALLS, TWO BARS APART", font=T.fnt(24, False), fill=(190, 178, 160, 255), anchor="mm")
    fr = T.to_frame(np.clip(full, 0, 1), draw, grain=fi); k = 1 - min(1, max(0, (t - TEND - .4) / 1.3)) ** 1.5
    return fr if k >= 1 else (fr.astype(np.float32) * k).astype(np.uint8)
def audio(path):
    L = NFV / FPS; a = T.Audio(L + 4, mat="wood", max_same=8, window=.012)
    for b in range(4):
        for k in range(NK):
            tt = ENT[b] + TK[k] - T0
            if tt >= 0: a.note(tt, MID[k] + 12, vel=(.80 if DUR[k] >= Q else .68), pan=(.32, .44, .56, .68)[b], mat="wood")
    a.write(path + ".raw.wav", room=(.14, 1.1), under=None, target_rms=.13)
    w = wave.open(path + ".raw.wav"); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768
    n = int(L * T.SR); x = x[:n].copy(); f = int(.5 * T.SR); x[-f:] *= np.linspace(1, 0, f)[:, None]; x *= .85 / max(.85, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info": print(NFV, NFV / FPS, T0, TEND, NK)
    if c == "audio": audio(sys.argv[2])
    if c == "stills":
        import time
        for n, q in enumerate(sys.argv[2].split(",")): t0 = time.time(); f = frame(round((float(q) - T0) * FPS)); print(round(time.time() - t0, 2), end=" "); cv2.imwrite(f"{sys.argv[3]}{n:02d}.jpg", f[560:1420, 60:1020, ::-1])
    if c == "part":
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
