# canonhelixsteps.py — カノンのらせん階段（縦長・ふつうのらせん階段）。12/31 持ち主：すりばち形のらせん（canonspiralsteps.py）を見て「いや普通の螺旋階段にして」
#   形：まん中に柱。同じ半径の踏み板が柱のまわりをぐるぐる下りる。踏み板はうすい板で、下まで柱にはしない（向こうがわの段がすきまから見える）
#   きまり：canonsteps と同じ（踏み板の長さ＝音の長さ、色＝音の名前、玉8個が2小節ごとに1個）。1周＝2小節（コードの一巡）なので、2小節ずつ離れた玉は真上・真下に並ぶ
#   使い方: python3 tools/canonhelixsteps.py still out.jpg 秒,秒 / part A B out.mp4（音は canonsteps.py wav と同じ）
import os, sys, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import canonsteps as S
import trendkit as T, chordwood as C, canonroad as R
from PIL import Image, ImageDraw
W, H, FPS, NK, NB, P, LEAD, G = S.W, S.H, S.FPS, S.NK, S.NB, S.P, S.LEAD, S.G
RI, RO, RISE, TKN, A0 = 46.0, 380.0, 300.0, 16.0, -math.pi / 2
EL = math.radians(28); SE, CE = math.sin(EL), math.cos(EL); TH = 2 * math.pi * S.TK / P; HT = RISE * TH[-1] / (2 * math.pi)
SC = 1230 / (HT * CE + 2 * RO * SE); CYS = 1560 - RO * SE * SC
def proj(x, y, z): return W / 2 + x * SC, CYS + (-y * CE + z * SE) * SC
THA = TH[:-1]; THB = TH[1:] - .02; THC = (THA + THB) / 2; HK = HT - RISE * THC / (2 * math.pi); RM = RI + (RO - RI) * .62
def pt(th, r, y): a = A0 + th; return proj(r * math.cos(a), y, r * math.sin(a))
def poly(buf, pts, col):
    pts = np.array(pts, np.float32); x0, y0 = int(math.floor(pts[:, 0].min())) - 1, int(math.floor(pts[:, 1].min())) - 1; x1, y1 = int(math.ceil(pts[:, 0].max())) + 2, int(math.ceil(pts[:, 1].max())) + 2; a, b, c, d = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if c <= a or d <= b: return
    m = np.zeros((d - b, c - a), np.uint8); cv2.fillPoly(m, [np.round((pts - [a, b]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); f = (m.astype(np.float32) / 255)[..., None]; r = buf[b:d, a:c]; r[:] = r * (1 - f) + np.asarray(col, np.float32) * f
PCS = []      # 踏み板を15度以下の小片に分ける。描く順は奥から手前、同じ奥行きなら下から上
for k in range(NK):
    n = max(1, int(math.ceil((THB[k] - THA[k]) / math.radians(15))))
    for j in range(n): ta = THA[k] + (THB[k] - THA[k]) * j / n; tb = THA[k] + (THB[k] - THA[k]) * (j + 1) / n; PCS.append((RM * math.sin(A0 + (ta + tb) / 2), float(HK[k]), k, ta, tb))
PCS.sort(); POLE = np.array([.20, .145, .10], np.float32)
def ball(tau):      # (角度, 半径, 玉の底の高さ, 着地からの秒, 影の高さ, 濃さ)
    if tau < 0: return THC[0], RM, HK[0] + .5 * G * 4 * tau * tau, 9.0, HK[0], 1.0
    if tau >= S.ONE: e = tau - S.ONE; y = HK[-1] + .5 * G * .2 * e - .5 * G * e * e; return THC[-1] + .5 * e, RM + 60 * e, y, 9.0, None, max(0.0, min(1.0, 1 - e / .8))
    j = min(NK - 1, int(np.searchsorted(S.TK, tau, "right")) - 1); e = tau - S.TK[j]; D = S.DUR[j]; u = e / D; tn = THC[j + 1] if j + 1 < NK else THC[j]; hn = HK[j + 1] if j + 1 < NK else HK[j]
    return THC[j] + (tn - THC[j]) * u, RM, HK[j] + (hn - HK[j]) * u + .5 * G * e * (D - e), e, HK[j] + (hn - HK[j]) * u, 1.0
def frame(fi):
    t = fi / FPS - LEAD; buf = S.BG.copy(); lit = np.zeros(NK); dip = np.zeros(NK)
    for i in range(NB):
        e = (t - S.ENT[i]) - S.TK[:-1]; f = (e >= 0) & (e < .9); lit = np.maximum(lit, np.where(f, .5 * np.exp(-np.maximum(e, 0) / .22), 0)); dip += np.where(f, 6 * np.exp(-np.maximum(e, 0) / .13) * np.cos(2 * np.pi * e / .26), 0)
    items = [(z, h, 0, (k, ta, tb)) for z, h, k, ta, tb in PCS] + [(0.0, -1e9, 2, None)]
    for i in range(NB):
        tau = t - S.ENT[i]
        if tau < -.45 or tau > S.ONE + .8: continue
        th, r, y, e, gh, al = ball(tau); a = A0 + th; items.append((r * math.sin(a) + 1.0, y + 40, 1, (r * math.cos(a), r * math.sin(a), y, e, gh, al)))
    for z_, h_, kind, d in sorted(items, key=lambda q: (q[0], q[1])):
        if kind == 2:      # まん中の柱
            (xa, ya), (xb, yb) = proj(-RI, HT + 230, 0), proj(RI, -60, 0); cv2.rectangle(buf, (int(xa), int(ya)), (int(xb), int(yb)), POLE.tolist(), -1, cv2.LINE_AA); cv2.rectangle(buf, (int(xa), int(ya)), (int(xa + (xb - xa) * .35), int(yb)), (POLE * 1.25).tolist(), -1, cv2.LINE_AA)
        elif kind == 0:
            k, ta, tb = d; c = S.tone(int(S.MID[k])); h = HK[k] - dip[k]; aa = np.linspace(ta, tb, 5)
            if math.sin(A0 + (ta + tb) / 2) > 0: poly(buf, [pt(a, RO, h) for a in aa] + [pt(a, RO, h - TKN) for a in aa[::-1]], c * .42)      # 踏み板の厚み（手前がわの外のふち）
            poly(buf, [pt(a, RO, h) for a in aa] + [pt(a, RI, h) for a in aa[::-1]], np.minimum(1, c * (1 + lit[k] * 1.1) + lit[k] * .12))
        else:
            x, z, y, e, gh, al = d; X, Y = proj(x, y + 21 / SC, z)
            if gh is not None: gx, gy = proj(x, gh, z); hh = max(0, y - gh); R.shade(buf, gx + 2, gy + 1, 13 + hh * SC * .09, .40 / (1 + hh * SC / 45))
            sp = cv2.resize(S.SPR, (42, 42), interpolation=cv2.INTER_AREA)
            if 0 <= e < .2: kq = 1 - .17 * math.exp(-e / .045); sp = C.squash(sp, kq); Y += 42 * (1 - kq) * .3
            T.blit(buf, sp, X, Y, al)
    img = Image.fromarray(T.to_frame(np.clip(buf, 0, 1), None, grain=fi)); dr = ImageDraw.Draw(img, "RGBA")
    dr.text((W / 2, 1700), f"{NB} MARBLES  ·  ONE SPIRAL STAIRCASE  ·  ONE CANON", font=S.F3, fill=(190, 178, 160, 255), anchor="mm"); return np.asarray(img)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "still":
        for n, q in enumerate(sys.argv[3].split(",")): cv2.imwrite(sys.argv[2].replace(".jpg", f"_{n}.jpg"), frame(round((float(q) + LEAD) * FPS))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    if c == "part":
        import subprocess
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
