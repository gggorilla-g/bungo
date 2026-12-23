# onjikken_short.py — 円・波・譜面を1本の縦線でつなぐ（縦 1080x1920・36秒・ループ）。onjikken2 のショート版
#   持ち主 12/23「ショートにしてもいいくらいだわ」
#   きまりは onjikken2 と同じ。時計は12秒で1周（和音8つ）。動画は、全部そろう瞬間の2秒あとから始まり、終わりの2秒前にそろう
#   python3 tools/onjikken_short.py [stills|audio|all]
import math, os, sys, subprocess, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import onjikken as O, onjikken2 as Q2, enaccent as EA
T, K, S, SR = O.T, O.K, O.S, O.SR; poly, ring, mix = O.poly, O.ring, O.mix; W, H, FPS = 1080, 1920, 60; O.W, O.H = W, H
CYC, LOOP, OFF = 12.0, 36.0, 2.0; CHL = CYC / 8; NF = int(LOOP * FPS); NV = 8; TURN = list(range(2, 10)); PER = [CYC / n for n in TURN]; TONE, COL, SPB = Q2.TONE, Q2.COL, Q2.SPB
TIN = {3: 8.0, 8: 10.5, 5: 14.4, 7: 10 * 12 / 7, 9: 14 * 12 / 9}; TOUT = {9: 2.9, 7: 3.6, 5: 4.4, 8: 5.2, 3: 6.2}      # 出入り（入りは自分の1周の区切り）
CX, X0, AX, VX = 262, 520, 800, 132.0; R = np.array([222 - 24 * i for i in range(NV)], float); LY = lambda i: 1128 + 43 * (NV - 1 - i)
def on(i, t, a=1.3, b=1.7):
    n = TURN[i]; t = t % LOOP
    return 1.0 if n not in TIN else max(S(TIN[n], TIN[n] + a, t), 1 - S(TOUT[n] - b, TOUT[n], t))
def rings(i, te): n = TURN[i]; u = (te + 1e-6) % LOOP; return n not in TIN or u >= TIN[n] - 1e-3 or u <= TOUT[n] - .5
chain = lambda t: (1 - S(.8, 7.4, t % LOOP)) + S(20.0, 30.0, t % LOOP)
EV = sorted((k * PER[i], i) for i in range(NV) for k in range(int(round(LOOP / PER[i]))) if rings(i, k * PER[i]))
MAT = lambda t: "hollow" if t < 6 or t >= 25 else "bamboo" if t < 14 else "wood"
def audio(path):
    a = T.Audio(3 * LOOP + 4, max_same=6, window=.012)
    for q in range(3):
        for t, i in EV: c = int((t % CYC + 1e-6) // CHL) % 8; m = MAT(t); a.note(q * LOOP + t, TONE[c][i], vel=(.70 + .22 * (1 - i / NV)) * O.MG[m], pan=.25 + .5 * i / (NV - 1), mat=m)
    pads = [(r, r + 12, f5 + 12) for r, _, f5 in (K.CANON[c] for c in range(8))]; under = K.pad([pads[q % 8] for q in range(75)], CHL, 3 * LOOP + 4, .050)
    a.write(path + ".w.wav", room=(.10, .9), under=under); x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path + ".w.wav", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2); n0 = int((LOOP + OFF) * SR); y = x[n0:n0 + int(LOOP * SR)]
    y.astype(np.float32).tofile(path + ".f32"); src = ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32"]
    q = subprocess.run(["ffmpeg", *src, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; I = float(q.split("Integrated loudness:")[1].split("I:")[1].split("LUFS")[0]); z = y * 10 ** ((-14.8 - I) / 20)
    z = np.where(np.abs(z) > .7, np.sign(z) * (.7 + .15 * np.tanh((np.abs(z) - .7) / .15)), z); z.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", *src, path], check=True)
F = functools.lru_cache(None)(lambda s, b=1: T.fnt(s) if b else ImageFont.truetype("bigface/fonts/ZenKakuGothicNew-Medium.ttf", s))
GOLD, INK, SUB = (255, 214, 128), (246, 238, 226), (196, 186, 172)
def fit(d, y, s, sz, c, b=1):
    while d.textlength(s, font=F(sz, b)) > 980: sz -= 1
    d.text((W / 2, y), s, font=F(sz, b), fill=c, anchor="mm")
def text(im, v, t):
    p = Image.fromarray(im); d = ImageDraw.Draw(p, "RGBA"); u = t % LOOP; e = chain(t)
    fit(d, 196, "玉の高さがそのまま波の高さになる", 60, GOLD); fit(d, 280, "8つの波を足すとどんな形になる？", 54, INK)
    cnt = sum(1.0 if n > .5 else 0 for n in (on(i, t) for i in range(NV))); fit(d, 372, f"いまの玉は{int(cnt)}個", 40, SUB, 0)
    a = "8つの音がそろって玉が一直線に並んだ" if u < 2 else "つながった円がほどけていく" if u < 6 else "円が増えるたびに波も増える" if u < 13 else "玉が右端に来た瞬間に音符が線に着いて鳴る" if u < 20.5 else "玉の上で次の玉が回り始める" if u < 28 else "先端の高さが8つの波の合計になる"
    k = min(1, *(abs(u - z) / .3 for z in (0, 2, 6, 13, 20.5, 28, 36))) if 1 else 1; d.text((W / 2, 1562), a, font=F(46), fill=GOLD + (int(255 * max(0, k)),), anchor="mm")
    fit(d, 1716, "玉は12秒で2周から9周まで回る", 34, SUB, 0); EA_draw(d, v, t); return np.asarray(p)
def EA_draw(d, v, t): EA.draw(d, W, "PACHELBEL CANON IN D", "WHAT DO EIGHT WAVES ADD UP TO?", "CIRCLE  /  WAVE  /  SCORE", v / LOOP, math.exp(-(t % CHL) / .25), t % CYC, 118, 446, 1642)
BG = None
def frame(fi):
    global BG
    if BG is None: BG = O.mkbg()
    im = BG.copy(); v = (fi / FPS) % LOOP; t = v + OFF; e = chain(t); r = R * (1 - .742 * e); V = [on(i, t) for i in range(NV)]; A = V; w = [2 * math.pi / p for p in PER]; c = np.array([CX, AX], float); C, Q = [], []
    for i in range(NV): u = np.array([math.cos(w[i] * t), -math.sin(w[i] * t)]); C.append(c.copy()); Q.append(c + u * r[i]); c = c + u * r[i] * e * A[i]
    if e > .02:
        tt = np.linspace(t - CYC * .985, t, 720); P = np.zeros((720, 2)) + [CX, AX]
        for i in range(NV): f = (e if i < NV - 1 else 1) * r[i] * A[i]; P[:, 0] += f * np.cos(w[i] * tt); P[:, 1] -= f * np.sin(w[i] * tt)
        for q in range(0, 720, 24): poly(im, P[q:q + 25], mix((238, 226, 204), e * (.10 + .55 * (q / 720) ** 1.5)), 3)
    for i in range(NV):
        if V[i] < .01: continue
        ti = TIN.get(TURN[i]); u = t % LOOP; lp = min(1, (u - ti) / PER[i]) if ti and u >= ti else 1; g = np.linspace(w[i] * t - 2 * math.pi * lp, w[i] * t, 160); P = np.stack([C[i][0] + r[i] * np.cos(g), C[i][1] - r[i] * np.sin(g)], -1); poly(im, P, mix(COL[i], .36 * V[i]), 3)
        for q in range(8): poly(im, P[104 + q * 7:112 + q * 7], mix(COL[i], (.36 + .5 * (q / 7) ** 1.4) * V[i]), 4)
        if e > .02 and i: poly(im, np.array([C[i], Q[i]]), mix(COL[i], .45 * e * V[i]), 3)
    lim = W - X0 + 30; xs = np.arange(0, lim, 3.0); tt = t + xs / VX; base = np.zeros(len(xs))
    for i in range(NV):
        s_ = np.sin(w[i] * tt); y = base + r[i] * s_; base = base + e * A[i] * r[i] * s_
        if V[i] < .01: continue
        ti = TIN.get(TURN[i]); u = t % LOOP; n = len(xs) if not ti or u < ti else max(2, int(len(xs) * S(ti, ti + 3.2, u))); last = i == NV - 1; kk = V[i] * (.85 - (0 if last else .55 * e)); col = COL[i]
        if last: col = tuple(int(col[m] + (255 - col[m]) * .55 * e) for m in range(3)); kk = min(1, kk + .15 * e)
        poly(im, np.stack([X0 + xs[:n], AX - y[:n]], -1), mix(col, kk), 5 if last and e > .5 else 4)
    poly(im, np.array([[X0, AX - 262], [X0, LY(0) + 26]]), mix((236, 228, 214), .66), 3)
    for i in range(NV):
        if V[i] > .01: poly(im, np.array([Q[i], [X0, Q[i][1]]]), mix(COL[i], .45 * V[i] * (1 - .8 * e * (i < NV - 1))), 2)
        yl = LY(i); poly(im, np.array([[X0 - 74, yl], [W + 20, yl]]), mix((150, 142, 134), .36), 2)
        for q in range(int(math.floor((t - .6) / PER[i])), int((t + lim / VX) / PER[i]) + 1):
            te = q * PER[i]; x = X0 + (te - t) * VX
            if not rings(i, te) or x < X0 - 78: continue
            fut = (TIN.get(TURN[i]) or 0); appear = 1.0 if x <= X0 or on(i, t) > .99 else S(X0 + lim, X0 + lim * .55, x) if False else 1.0; b = (.82 if x > X0 else 1) * max(0, 1 - max(0, X0 - x) / 74) * (1 - S(1000, 1084, x)); h = math.exp(-(t - te) / .16) if te <= t else 0
            if b > .02: cv2.circle(im, (int(x * 16), int(yl * 16)), int((11 + 5 * h) * 16), mix(COL[i], b), -1, cv2.LINE_AA, 4); poly(im, np.array([[x, yl - 9], [x, yl - 28]]), mix(COL[i], b), 3)
    for i in range(NV):
        d = t % PER[i]
        if V[i] > .05 and rings(i, t - d): h = math.exp(-d / .20) * V[i]; h > .03 and (ring(im, C[i] + [r[i], 0], 15 + 28 * (1 - math.exp(-d / .20)), mix(COL[i], h), 3), ring(im, (X0, Q[i][1] if e > .5 else AX), 10 + 24 * (1 - math.exp(-d / .20)), mix(COL[i], .8 * h), 2))
    for i in range(NV):
        if V[i] > .02: h = 1 + .16 * math.exp(-(t % PER[i]) / .10); O.SPB[i] = SPB[i]; O.ball(im, i, Q[i][0], Q[i][1], (21 - 1.0 * i) * (1 - .32 * e) * h * S(0, 1, V[i]))
    return text(im, v, t)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_onjikken_short"; os.makedirs(BD, exist_ok=True); print("発音", len(EV))
    if cmd in ("audio", "all"): audio(f"{BD}/a.wav")
    if cmd == "stills":
        import time
        for n, v in enumerate((0, 3.2, 7.5, 14.5, 22.5, 29.5, 34.05, 35.4)): Image.fromarray(frame(int(round(v * FPS)))).save(f"{BD}/s{n}.jpg", quality=92)
        z = time.time(); [frame(900 + q) for q in range(30)]; print("ms/コマ", (time.time() - z) / 30 * 1000); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%d.jpg", "-vf", "scale=540:-1,tile=4x2:padding=6", "-frames:v", "1", f"{BD}/m.jpg"]); sys.exit()
    if cmd == "all":
        out = "output/onjikken_short_ja.mp4"; ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{BD}/a.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-g", "600", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        for fi in range(NF): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait(); print("書き出し", out)
