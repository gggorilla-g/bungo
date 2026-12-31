# canonpolesteps.py — カノンのらせん階段（細い棒＋浮いた踏み板）。12/31 持ち主：らせん階段の参考の一覧から1枚（細い棒のまわりに四角い板が浮く形、明るい灰色の地、丸い木の台）を指して「これ」
#   まねるのは形の考えだけ（棒・腕・四角い板・台）。色のきまり・音・動きは自前
#   きまり：板1枚＝音1つ。板の幅＝音の長さ、板の色＝音の高さ（高いほど赤、低いほど紫）。1周＝2小節。玉8個が2小節ごとに1個＝2小節おくれで重なるカノン。離れた玉は真上・真下に並ぶ
#   使い方: python3 tools/canonpolesteps.py still out.jpg 秒,秒 / part A B out.mp4（音は canonsteps.py wav と同じ）
import os, sys, math, colorsys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import canonsteps as S
import trendkit as T, chordwood as C, canonroad as R
from PIL import Image, ImageDraw
W, H, FPS, NK, NB, P, LEAD, G = S.W, S.H, S.FPS, S.NK, S.NB, S.P, S.LEAD, S.G
R1, R2, RISE, TKN, A0, BASER, BASEY = 175.0, 305.0, 300.0, 20.0, -math.pi / 2, 370.0, -70.0
EL = math.radians(21); SE, CE = math.sin(EL), math.cos(EL); TH = 2 * math.pi * S.TK / P; HT = RISE * TH[-1] / (2 * math.pi)
SC = 1180 / (HT * CE + 2 * BASER * SE + 120); CYS = 1530 - BASER * SE * SC
def proj(x, y, z): return W / 2 + x * SC, CYS + (-y * CE + z * SE) * SC
THA = TH[:-1]; THB = TH[1:]; THC = (THA + THB) / 2; HK = HT - RISE * THC / (2 * math.pi); RM = (R1 + R2) / 2 + 20; HWT = np.minimum(.30 * (THB - THA) * RM, 60.0)
MLO, MHI = int(S.MID.min()), int(S.MID.max())
def tone(m): u = (m - MLO) / max(1, MHI - MLO); return np.array(colorsys.hsv_to_rgb(.78 * (1 - u), .52, .93), np.float32)      # 高い音＝赤、低い音＝紫
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32)
BG = (np.array([.36, .345, .345], np.float32) * (1.0 - .16 * np.clip((1180 - yy_) / 1180, 0, 1) + .10 * np.clip((yy_ - 1180) / 500, 0, 1))[..., None] * (1 - .30 * np.clip(np.hypot((xx_ - W / 2) / 900, (yy_ - 1000) / 1500), 0, 1) ** 2)[..., None]).astype(np.float32)
def poly(buf, pts, col, al=1.0):
    pts = np.array(pts, np.float32); x0, y0 = int(math.floor(pts[:, 0].min())) - 1, int(math.floor(pts[:, 1].min())) - 1; x1, y1 = int(math.ceil(pts[:, 0].max())) + 2, int(math.ceil(pts[:, 1].max())) + 2; a, b, c, d = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if c <= a or d <= b: return
    m = np.zeros((d - b, c - a), np.uint8); cv2.fillPoly(m, [np.round((pts - [a, b]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); f = (m.astype(np.float32) / 255 * al)[..., None]; r = buf[b:d, a:c]; r[:] = r * (1 - f) + np.asarray(col, np.float32) * f
def line(buf, p, q, col, w=2):
    m = np.zeros((H, W), np.uint8); cv2.line(m, (int(p[0] * 16), int(p[1] * 16)), (int(q[0] * 16), int(q[1] * 16)), 255, w, cv2.LINE_AA, 4); ys, xs = np.nonzero(m)
    if len(ys): f = (m[ys, xs].astype(np.float32) / 255)[:, None]; buf[ys, xs] = buf[ys, xs] * (1 - f) + np.asarray(col, np.float32) * f
LIGHT = np.array([-.55, .83]); WOOD = np.array([.50, .36, .25], np.float32); ROD = np.array([.70, .69, .68], np.float32)
def base(buf):      # 丸い木の台と、床に落ちるやわらかい影
    X, Y = proj(0, BASEY - 26, 0); sh = np.zeros((H, W), np.float32); cv2.ellipse(sh, (int(X + 30), int(Y + 14)), (int(BASER * SC * 1.12), int(BASER * SE * SC * 1.12)), 0, 0, 360, .42, -1, cv2.LINE_AA); sh = cv2.GaussianBlur(sh, (0, 0), 26); buf *= (1 - sh)[..., None]
    aa = np.linspace(0, 2 * math.pi, 73); poly(buf, [proj(BASER * math.cos(a), BASEY - 26, BASER * math.sin(a)) for a in aa[:37]] + [proj(BASER * math.cos(a), BASEY, BASER * math.sin(a)) for a in aa[:37][::-1]], WOOD * .55)
    poly(buf, [proj(BASER * math.cos(a), BASEY, BASER * math.sin(a)) for a in aa], WOOD)
    sh = np.zeros((H, W), np.float32); X, Y = proj(0, BASEY, 0); cv2.ellipse(sh, (int(X + 16), int(Y + 6)), (int(R2 * SC * .95), int(R2 * SE * SC * .95)), 0, 0, 360, .30, -1, cv2.LINE_AA); sh = cv2.GaussianBlur(sh, (0, 0), 30); buf *= (1 - sh)[..., None]
def outline(k):      # 角を丸めた四角（板の上から見た形）。棒を中心にした半径の向き r と、回る向き s の座標で作る
    hw = HWT[k]; cr = min(18.0, hw * .45); pts = []
    for (r0, s0, a0) in [(R2 - cr, hw - cr, 0), (R1 + cr, hw - cr, 90), (R1 + cr, -hw + cr, 180), (R2 - cr, -hw + cr, 270)]:
        for q in np.radians(np.linspace(a0, a0 + 90, 6)): pts.append((r0 + cr * math.cos(q), s0 + cr * math.sin(q)))
    return pts
OUTL = [outline(k) for k in range(NK)]
def wpt(k, r, s_, y): a = A0 + THC[k]; ca, sa = math.cos(a), math.sin(a); return proj(r * ca - s_ * sa, y, r * sa + s_ * ca)
def polyline(buf, pts, col, w, al):
    pts = np.array(pts, np.float32); x0, y0 = int(pts[:, 0].min()) - 3, int(pts[:, 1].min()) - 3; x1, y1 = int(pts[:, 0].max()) + 4, int(pts[:, 1].max()) + 4; a_, b_, c_, d_ = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if c_ <= a_ or d_ <= b_: return
    m = np.zeros((d_ - b_, c_ - a_), np.uint8); cv2.polylines(m, [np.round((pts - [a_, b_]) * 16).astype(np.int32)], True, 255, w, cv2.LINE_AA, 4); f = (m.astype(np.float32) / 255 * al)[..., None]; r = buf[b_:d_, a_:c_]; r[:] = r * (1 - f) + np.asarray(col, np.float32) * f
def plate(buf, k, h, lit):      # すきとおった色ガラスの板：下の面→側面→上の面→ふちの光、の順に半透明で重ねる
    c = tone(int(S.MID[k])); o = OUTL[k]; n = len(o); a = A0 + THC[k]; ca, sa = math.cos(a), math.sin(a)
    top = [wpt(k, r, s_, h) for r, s_ in o]; bot = [wpt(k, r, s_, h - TKN) for r, s_ in o]
    poly(buf, bot, c * .50, .38)
    for i in range(n):
        j = (i + 1) % n; er, es = o[j][0] - o[i][0], o[j][1] - o[i][1]; nr, ns = es, -er; nz = nr * sa + ns * ca; nx = nr * ca - ns * sa; L = math.hypot(nx, nz) + 1e-6
        if nz > 0: poly(buf, [top[i], top[j], bot[j], bot[i]], c * (.48 + .30 * max(0, (nx * LIGHT[0] + nz * LIGHT[1]) / L)), .62)
    poly(buf, top, np.minimum(1, c * (.96 + lit * .25) + lit * .10), min(.95, .56 + lit * .35))
    hl = [wpt(k, r, s_, h) for r, s_ in [(R1 + 10, -HWT[k] + 8), (R2 - 10, -HWT[k] + 8), (R2 - 10, -HWT[k] * .35), (R1 + 10, -HWT[k] * .35)]]; poly(buf, hl, (1, 1, 1), .10)      # 上の面のうすい照り
    polyline(buf, top, c * .35 + .65, 2, .85)
def make_shadow():      # 板の影（色ガラスなので、うすく色のついた影）。板は動かないので1度だけ作る
    sh = np.zeros((H, W), np.float32)
    for k in range(NK):
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.array([wpt(k, r + 14, s_, BASEY) for r, s_ in OUTL[k]], np.float32) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); sh += m.astype(np.float32) / 255 * .16
    return cv2.GaussianBlur(np.minimum(sh, .5), (0, 0), 13)
SHADOW = None
PCS = sorted((RM * math.sin(A0 + THC[k]), float(HK[k]), k) for k in range(NK))
def ball(tau, i):      # (x, z, 玉の底の高さ, 着地からの秒, 影の高さ, 濃さ)
    def at(th, r): a = A0 + th; return r * math.cos(a), r * math.sin(a)
    if tau < 0: x, z = at(THC[0], RM); return x, z, HK[0] + .5 * G * 4 * tau * tau, 9.0, HK[0], 1.0
    if tau >= S.ONE:      # 最後の板から台へ下りて、台のふちに入った順に並ぶ
        e = tau - S.ONE; d = .6; u = min(1, e / d); th = THC[-1] + (.35 + .2 * i) * u; x, z = at(th, RM + (BASER - 50 - RM) * u); y = HK[-1] + (BASEY - HK[-1]) * u + (.5 * G * e * (d - e) if e < d else 0); return x, z, y, (e - d if e >= d else 9.0), (BASEY if u > .5 else None), 1.0
    j = min(NK - 1, int(np.searchsorted(S.TK, tau, "right")) - 1); e = tau - S.TK[j]; D = S.DUR[j]; u = e / D; tn = THC[j + 1] if j + 1 < NK else THC[j]; hn = HK[j + 1] if j + 1 < NK else HK[j]; x, z = at(THC[j] + (tn - THC[j]) * u, RM)
    return x, z, HK[j] + (hn - HK[j]) * u + .5 * G * e * (D - e), e, HK[j] + (hn - HK[j]) * u, 1.0
SPR = T.sprite((244, 240, 232), 26)
def frame(fi):
    global SHADOW
    t = fi / FPS - LEAD; buf = BG.copy(); lit = np.zeros(NK); dip = np.zeros(NK); base(buf)
    if SHADOW is None: SHADOW = make_shadow()
    buf *= (1 - SHADOW)[..., None]
    for i in range(NB):
        e = (t - S.ENT[i]) - S.TK[:-1]; f = (e >= 0) & (e < .9); lit = np.maximum(lit, np.where(f, np.exp(-np.maximum(e, 0) / .22), 0)); dip += np.where(f, 6 * np.exp(-np.maximum(e, 0) / .13) * np.cos(2 * np.pi * e / .26), 0)
    items = [(z, h, 0, k) for z, h, k in PCS]
    for i in range(NB):
        tau = t - S.ENT[i]
        if tau < -.45: continue
        x, z, y, e, gh, al = ball(tau, i); items.append((z + 1.0, y + 40, 1, (x, z, y, e, gh, al)))
    for z_, h_, kind, d in sorted(items, key=lambda q: (q[0], q[1])):
        if kind == 2: line(buf, proj(0, BASEY, 0), proj(0, HT + 150, 0), ROD, 5); X, Y = proj(0, HT + 165, 0); T.blit(buf, cv2.resize(SPR, (30, 30), interpolation=cv2.INTER_AREA), X, Y, 1.0)
        elif kind == 0: plate(buf, d, HK[d] - dip[d], lit[d])
        else:
            x, z, y, e, gh, al = d; X, Y = proj(x, y + 23 / SC, z)
            if gh is not None: gx, gy = proj(x, gh, z); hh = max(0, y - gh); R.shade(buf, gx + 3, gy + 1, 15 + hh * SC * .09, .42 / (1 + hh * SC / 45))
            sp = cv2.resize(SPR, (46, 46), interpolation=cv2.INTER_AREA)
            if 0 <= e < .2: kq = 1 - .17 * math.exp(-e / .045); sp = C.squash(sp, kq); Y += 46 * (1 - kq) * .3
            T.blit(buf, sp, X, Y, al)
    img = Image.fromarray(T.to_frame(np.clip(buf, 0, 1), None, grain=fi)); dr = ImageDraw.Draw(img, "RGBA")
    dr.text((W / 2, 1720), f"{NB} MARBLES  ·  ONE SPIRAL STAIRCASE  ·  ONE CANON", font=S.F3, fill=(246, 242, 234, 255), anchor="mm"); return np.asarray(img)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "still":
        for n, q in enumerate(sys.argv[3].split(",")): cv2.imwrite(sys.argv[2].replace(".jpg", f"_{n}.jpg"), frame(round((float(q) + LEAD) * FPS))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    if c == "part":
        import subprocess
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
