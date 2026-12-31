# canonspiralsteps.py — カノンのらせん階段（縦長）。12/31 持ち主：カノンの階段（canonsteps.py）を見て「螺旋上にしたら段々を」
#   きまり：canonsteps と同じ（段の長さ＝音の長さ、段の色＝音の名前、玉8個が2小節ごとに1個）。ちがいは形だけ：
#           段をらせんに並べ、1周＝2小節（コードの一巡）にする。だから2小節ずつ離れた玉は、いつも同じ向きの線の上に並ぶ（同じコードの上にいるのが目で見える）
#           外の高い段から入り、3周して、まん中の穴へ落ちる（カノンの坂と同じ向き）
#   使い方: python3 tools/canonspiralsteps.py still out.jpg 秒,秒 / part A B out.mp4（音は canonsteps.py wav と同じ）
import os, sys, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import canonsteps as S
import trendkit as T, chordwood as C, canonroad as R
from PIL import Image, ImageDraw
W, H, FPS, NK, NB, P, LEAD = S.W, S.H, S.FPS, S.NK, S.NB, S.P, S.LEAD
R0, PIT, HT, FLOOR, A0, G = 600.0, 150.0, 340.0, -70.0, -math.pi / 2, S.G
EL = math.radians(50); SE, CE = math.sin(EL), math.cos(EL); SC = 960 / (2 * (R0 + PIT / 2)); CYS = 1010.0
def proj(x, y, z): return W / 2 + x * SC, CYS + (-y * CE + z * SE) * SC
TH = 2 * math.pi * S.TK / P                       # 段の境目の角度（1周＝2小節）
def rad(th): return R0 - PIT * th / (2 * math.pi)
def hgt(th): return HT * (1 - th / TH[-1]) + 30
THA = TH[:-1]; THB = TH[1:] - .012; THC = (THA + THB) / 2; HK = hgt(THC); RC = rad(THC); HW = (PIT - 10) / 2
def pt(th, r, y): a = A0 + th; return proj(r * math.cos(a), y, r * math.sin(a))
def poly(buf, pts, col):
    pts = np.array(pts, np.float32); x0, y0 = int(math.floor(pts[:, 0].min())) - 1, int(math.floor(pts[:, 1].min())) - 1; x1, y1 = int(math.ceil(pts[:, 0].max())) + 2, int(math.ceil(pts[:, 1].max())) + 2; a, b, c, d = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if c <= a or d <= b: return
    m = np.zeros((d - b, c - a), np.uint8); cv2.fillPoly(m, [np.round((pts - [a, b]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); f = (m.astype(np.float32) / 255)[..., None]; r = buf[b:d, a:c]; r[:] = r * (1 - f) + np.asarray(col, np.float32) * f
PCS = []      # 段を12度以下の小片に分けて、奥から手前へ描く
for k in range(NK):
    n = max(1, int(math.ceil((THB[k] - THA[k]) / math.radians(12))))
    for j in range(n): ta = THA[k] + (THB[k] - THA[k]) * j / n; tb = THA[k] + (THB[k] - THA[k]) * (j + 1) / n; PCS.append((RC[k] * math.sin(A0 + (ta + tb) / 2), k, ta, tb, j == n - 1))
PCS.sort()
DARK = np.array([.075, .06, .05], np.float32)
def ball(tau):
    if tau < 0: return THC[0], RC[0], HK[0] + .5 * G * 4 * tau * tau, 9.0, HK[0], 1.0
    if tau >= S.ONE:      # 最後の段から、まん中の穴へ
        e = tau - S.ONE; r = RC[-1] * max(0, 1 - e / .5); y = HK[-1] + .5 * G * .25 * e - .5 * G * e * e; return THC[-1] + .25 * min(e, .5), r, y, 9.0, None, max(0.0, min(1.0, (y - FLOOR + 40) / 120))
    j = min(NK - 1, int(np.searchsorted(S.TK, tau, "right")) - 1); e = tau - S.TK[j]; D = S.DUR[j]; u = e / D; tn = THC[j + 1] if j + 1 < NK else THC[j]; rn = RC[j + 1] if j + 1 < NK else RC[j]; hn = HK[j + 1] if j + 1 < NK else HK[j]
    return THC[j] + (tn - THC[j]) * u, RC[j] + (rn - RC[j]) * u, HK[j] + (hn - HK[j]) * u + .5 * G * e * (D - e), e, HK[j] + (hn - HK[j]) * u, 1.0
def frame(fi):
    t = fi / FPS - LEAD; buf = S.BG.copy(); lit = np.zeros(NK); dip = np.zeros(NK)
    for i in range(NB):
        e = (t - S.ENT[i]) - S.TK[:-1]; f = (e >= 0) & (e < .9); lit = np.maximum(lit, np.where(f, .5 * np.exp(-np.maximum(e, 0) / .22), 0)); dip += np.where(f, 7 * np.exp(-np.maximum(e, 0) / .13) * np.cos(2 * np.pi * e / .26), 0)
    bl = []
    for i in range(NB):
        tau = t - S.ENT[i]
        if tau < -.45 or tau > S.ONE + .9: continue
        th, r, y, e, gh, al = ball(tau); a = A0 + th; bl.append((r * math.sin(a), r * math.cos(a), y, e, gh, al))
    bl.sort(); bi = 0
    def draw_ball(q):
        z, x, y, e, gh, al = q; X, Y = proj(x, y + 21 / SC, z)
        if gh is not None: gx, gy = proj(x, gh, z); hh = max(0, y - gh); R.shade(buf, gx + 2, gy + 1, 13 + hh * SC * .09, .40 / (1 + hh * SC / 45))
        sp = cv2.resize(S.SPR, (42, 42), interpolation=cv2.INTER_AREA)
        if 0 <= e < .2: k = 1 - .17 * math.exp(-e / .045); sp = C.squash(sp, k); Y += 42 * (1 - k) * .3
        T.blit(buf, sp, X, Y, al)
    for zc, k, ta, tb, last in PCS:
        while bi < len(bl) and bl[bi][0] + 30 < zc: draw_ball(bl[bi]); bi += 1
        c = S.tone(int(S.MID[k])); h = HK[k] - dip[k]; ro, ri = RC[k] + HW, RC[k] - HW; aa = np.linspace(ta, tb, 5); am = A0 + (ta + tb) / 2
        if math.sin(am) > 0: poly(buf, [pt(a, ro, h) for a in aa] + [pt(a, ro, FLOOR) for a in aa[::-1]], c * .10 + DARK)            # 外の壁（手前がわ）
        else: poly(buf, [pt(a, ri, h) for a in aa] + [pt(a, ri, FLOOR) for a in aa[::-1]], c * .16 + DARK * 1.2)                      # 内の壁（奥がわ）
        if last and math.cos(A0 + tb) > 0: poly(buf, [pt(tb, ri, h), pt(tb, ro, h), pt(tb, ro, FLOOR), pt(tb, ri, FLOOR)], c * .22 + DARK * 1.3)      # 段の先の面
        poly(buf, [pt(a, ro, h) for a in aa] + [pt(a, ri, h) for a in aa[::-1]], np.minimum(1, c * (1 + lit[k] * 1.1) + lit[k] * .12))
    while bi < len(bl): draw_ball(bl[bi]); bi += 1
    img = Image.fromarray(T.to_frame(np.clip(buf, 0, 1), None, grain=fi)); d = ImageDraw.Draw(img, "RGBA")
    d.text((W / 2, 1700), f"{NB} MARBLES  ·  ONE SPIRAL STAIRCASE  ·  ONE CANON", font=S.F3, fill=(190, 178, 160, 255), anchor="mm"); return np.asarray(img)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "still":
        for n, q in enumerate(sys.argv[3].split(",")): cv2.imwrite(sys.argv[2].replace(".jpg", f"_{n}.jpg"), frame(round((float(q) + LEAD) * FPS))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    if c == "part":
        import subprocess
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
