# canonsteps.py — カノンの階段（縦長）。12/31 持ち主：伸びているショートの一覧（8 Marbles Playing One Song、1404万回。色つきの階段を玉が下りて1曲を弾く）を見て「1番上か。カノンでいいんじゃ無い」
#   まねるのは仕組みだけ（階段を玉がはねて下り、段が鳴る）。絵・色・音・きまりは自前
#   きまり：階段は1本。段の長さ＝音の長さ、段の色＝音の名前（同じ音は同じ色）。玉は同じ速さで下り、2小節ごとに次の玉が入る＝同じ旋律が2小節おくれで重なる（カノン）
#           階段は曲の頭の3節（32段）。玉は8個、2小節ごとに1個。下りきった玉は下の箱に入る
#   使い方: python3 tools/canonsteps.py still out.jpg 秒,秒 / part A B out.mp4 / wav out.wav / info
import os, sys, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import trendkit as T, chordwood as C, canonroad as R, canonfull as F
cv2.setNumThreads(1)
# 段を太く見せるため、階段は曲の頭の3節（32段）。玉は8個（坂の上にはいつも3個＝原曲どおりの3声）
W, H, FPS = 1080, 1920, 60; Q = float(os.environ.get("SQ", ".72")); P = 8 * Q; P0, NPH, NB = 0, int(os.environ.get("SNPH", "3")), int(os.environ.get("SNB", "8")); LEAD = .35
_A = [n for n in F.notes(Q) if P0 * P - 1e-6 <= n[0] < (P0 + NPH) * P - 1e-6]; NK = len(_A); ONE = NPH * P; TK = np.array([n[0] - P0 * P for n in _A] + [ONE]); DUR = np.array([n[1] for n in _A]); MID = np.array([n[3] for n in _A])
ENT = [P * i for i in range(NB)]; TOTAL = ENT[-1] + ONE + 1.3
VX, SLP, WS, G = 100.0 / Q, .62, 230.0, 2400 * (.6 / Q) ** 2 * .45      # 1拍＝100。段は進んだ長さの .62 倍だけ下がる
XA = VX * TK[:-1]; XB = VX * TK[1:] - 4; XC = (XA + XB) / 2; HK = -SLP * XC; FLOOR = HK[-1] - 260
PSI, TH = math.radians(38), math.radians(30); CP, SP_, CT, ST = math.cos(PSI), math.sin(PSI), math.cos(TH), math.sin(TH)
def raw(x, y, z): xr = x * CP - z * SP_; zr = x * SP_ + z * CP; return xr, -y * CT + zr * ST
_c = np.array([raw(x, y, z) for x in (XA[0], XB[-1] + 330) for y in (HK[0] + 260, FLOOR) for z in (-WS / 2, WS / 2)]); SC = min(860 / (_c[:, 0].max() - _c[:, 0].min()), 1180 / (_c[:, 1].max() - _c[:, 1].min())); OX = W / 2 - SC * (_c[:, 0].max() + _c[:, 0].min()) / 2; OY = 1020 - SC * (_c[:, 1].max() + _c[:, 1].min()) / 2
def proj(x, y, z): a, b = raw(x, y, z); return OX + a * SC, OY + b * SC
RB = 21 / SC
PCOL = {}      # 音の名前→色（色の輪を12に分けたもの。つや消しで少し落とす）
def tone(m):
    if m % 12 not in PCOL: import colorsys; PCOL[m % 12] = np.array(colorsys.hsv_to_rgb(((m % 12) * 7 % 12) / 12.0, .50, .86), np.float32)      # 5度ずつ色相を回す（となりの音どうしが近い色にならない）。つや消し
    return PCOL[m % 12]
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); dd_ = np.hypot((xx_ - W / 2) / 800, (yy_ - 1000) / 1150); BG = (np.array([.17, .115, .08], np.float32) * (np.clip(1.08 - dd_, .18, 1) ** 1.7)[..., None]).astype(np.float32)
def quad(buf, pts, col):
    pts = np.array(pts, np.float32); x0, y0 = int(math.floor(pts[:, 0].min())) - 1, int(math.floor(pts[:, 1].min())) - 1; x1, y1 = int(math.ceil(pts[:, 0].max())) + 2, int(math.ceil(pts[:, 1].max())) + 2; a, b, c, d = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if c <= a or d <= b: return
    m = np.zeros((d - b, c - a), np.uint8); cv2.fillConvexPoly(m, np.round((pts - [a, b]) * 16).astype(np.int32), 255, cv2.LINE_AA, 4); f = (m.astype(np.float32) / 255)[..., None]; r = buf[b:d, a:c]; r[:] = r * (1 - f) + np.asarray(col, np.float32) * f
SPR = T.sprite((236, 226, 205), 26); BOXX = XB[-1] + 30; BOXL = 290.0; BOXY = FLOOR + 40
def ball(tau, i):      # (x, 玉の底の高さ, z, 着地からの秒, 影の高さ)
    if tau < 0: return XC[0], HK[0] + .5 * G * 4 * tau * tau, 0.0, 9.0, HK[0]
    if tau >= ONE:      # 最後の段から箱へ。箱の中では入った順に奥から並ぶ
        e = tau - ONE; tx = BOXX + BOXL - 40 - i * (BOXL - 60) / max(1, NB - 1); d = .55; u = min(1, e / d); x = XC[-1] + (tx - XC[-1]) * u; y = HK[-1] + (BOXY - HK[-1]) * u + .5 * G * e * (d - e) if e < d else BOXY; return x, y, 0.0, (e - d if e >= d else 9.0), None if e < d else BOXY
    j = min(NK - 1, int(np.searchsorted(TK, tau, "right")) - 1); e = tau - TK[j]; D = DUR[j]; u = e / D; xn = XC[j + 1] if j + 1 < NK else XC[j] + VX * D; hn = HK[j + 1] if j + 1 < NK else HK[j]
    return XC[j] + (xn - XC[j]) * u, HK[j] + (hn - HK[j]) * u + .5 * G * e * (D - e), 0.0, e, HK[j] + (hn - HK[j]) * u
from PIL import Image, ImageDraw, ImageFont
def fser(sz, path="/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"):
    i = next((i for i in range(8) if "JP" in " ".join(ImageFont.truetype(path, 20, index=i).getname())), 0); return ImageFont.truetype(path, sz, index=i)
F3 = fser(26)
def frame(fi):
    t = fi / FPS - LEAD; buf = BG.copy(); z0, z1 = -WS / 2, WS / 2; lit = np.zeros(NK); dip = np.zeros(NK)
    for i in range(NB):
        e = (t - ENT[i]) - TK[:-1]; f = (e >= 0) & (e < .9); lit = np.maximum(lit, np.where(f, .5 * np.exp(-np.maximum(e, 0) / .22), 0)); dip += np.where(f, 7 * np.exp(-np.maximum(e, 0) / .13) * np.cos(2 * np.pi * e / .26), 0)
    for k in range(NK):      # 上（奥）の段から順に
        c = tone(int(MID[k])); h = HK[k] - dip[k]; xa, xb = XA[k], XB[k]
        quad(buf, [proj(xa, h, z1), proj(xb, h, z1), proj(xb, FLOOR, z1), proj(xa, FLOOR, z1)], c * .10 + np.array([.075, .06, .05], np.float32))      # 手前の面（柱）
        quad(buf, [proj(xb, h, z0), proj(xb, h, z1), proj(xb, FLOOR, z1), proj(xb, FLOOR, z0)], c * .22 + np.array([.10, .08, .065], np.float32))      # 段の先の面
        quad(buf, [proj(xa, h, z0), proj(xb, h, z0), proj(xb, h, z1), proj(xa, h, z1)], np.minimum(1, c * (1 + lit[k] * 1.1) + lit[k] * .12))
    bx0, bx1 = BOXX, BOXX + BOXL; wc = np.array([.20, .14, .10], np.float32)      # 下の箱
    quad(buf, [proj(bx0, BOXY, z0), proj(bx1, BOXY, z0), proj(bx1, BOXY, z1), proj(bx0, BOXY, z1)], wc * .55); quad(buf, [proj(bx0, BOXY + 70, z0), proj(bx1, BOXY + 70, z0), proj(bx1, BOXY, z0), proj(bx0, BOXY, z0)], wc * .8); quad(buf, [proj(bx1, BOXY + 70, z0), proj(bx1, BOXY + 70, z1), proj(bx1, BOXY, z1), proj(bx1, BOXY, z0)], wc * 1.0)
    for i in range(NB):
        tau = t - ENT[i]
        if tau < -.45: continue
        x, y, z, e, gh = ball(tau, i); X, Y = proj(x, y + RB, z)
        if gh is not None: gx, gy = proj(x, gh, z); hh = max(0, y - gh); R.shade(buf, gx + 2, gy + 1, (13 + hh * SC * .09), .40 / (1 + hh * SC / 45))
        sp = cv2.resize(SPR, (42, 42), interpolation=cv2.INTER_AREA)
        if 0 <= e < .2: k = 1 - .17 * math.exp(-e / .045); sp = C.squash(sp, k); Y += 42 * (1 - k) * .3
        T.blit(buf, sp, X, Y, 1.0)
    quad(buf, [proj(bx0, BOXY + 70, z1), proj(bx1, BOXY + 70, z1), proj(bx1, BOXY, z1), proj(bx0, BOXY, z1)], wc * .62)      # 箱の手前の壁（玉より手前）
    img = Image.fromarray(T.to_frame(np.clip(buf, 0, 1), None, grain=fi)); d = ImageDraw.Draw(img, "RGBA")
    d.text((W / 2, 1700), f"{NB} MARBLES  ·  ONE STAIRCASE  ·  ONE CANON", font=F3, fill=(190, 178, 160, 255), anchor="mm"); return np.asarray(img)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info": print(NK, ONE, TOTAL, SC)
    if c == "still":
        for n, q in enumerate(sys.argv[3].split(",")): cv2.imwrite(sys.argv[2].replace(".jpg", f"_{n}.jpg"), frame(round((float(q) + LEAD) * FPS))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    if c == "part":
        import subprocess
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
    if c == "wav" and os.environ.get("SMAT") == "kalimba":      # カリンバ（金属の細い板をはじく音。低い音は丸く、高い音はきらっとする）。12/31 持ち主「音が良くない」→ 石とガラスの組をやめる。低音（D A B F# G D G A を1拍に1音、先頭の玉が弾き終えるまで）も同じ音色で小さく流す。「もう少しつぶ立つといい」→ 強めにはじく・音を短く切る（音の長さの2倍まで）・残響を薄く短く（.10/.9秒 → .035/.35秒）
        import kalimba as K, wave
        N = int(K.SR * (TOTAL + LEAD + 4)) if hasattr(K, "SR") else int(T.SR * (TOTAL + LEAD + 4)); SR = getattr(K, "SR", T.SR); st = np.zeros((N, 2), np.float32)
        for i in range(NB):
            pan = .35 + .3 * i / max(1, NB - 1)
            for k in range(NK):
                x = K.note(int(MID[k]), (.95 if DUR[k] >= Q * .5 else .85 if DUR[k] >= Q * .25 else .78), length=float(min(1.5, max(.40, DUR[k] * 2.0)))); x = x * np.exp(-np.arange(len(x), dtype=np.float32) / SR / float(min(.55, max(.10, DUR[k] * .85)))); a0 = int((LEAD + ENT[i] + float(TK[k])) * SR); n = min(len(x), N - a0)
                if n > 0: st[a0:a0 + n, 0] += x[:n] * math.cos(pan * math.pi / 2); st[a0:a0 + n, 1] += x[:n] * math.sin(pan * math.pi / 2)
        if os.environ.get('SBASS', '1') != '0':
            for n_ in range(int(ONE / Q)):
                x = K.note([50, 45, 47, 42, 43, 38, 43, 45][n_ % 8], .7, length=1.6) * float(os.environ.get('SBASSG', '.55')); a0 = int((LEAD + n_ * Q) * SR); n = min(len(x), N - a0); st[a0:a0 + n, 0] += x[:n] * .707; st[a0:a0 + n, 1] += x[:n] * .707
        st = K.room(st, float(os.environ.get('SROOM', '.035')), .35); act = np.abs(st).max(1) > 1e-4; rms = float(np.sqrt((st[act] ** 2).mean())); st = np.tanh(st / rms * .13 * 1.2) / 1.2
        with wave.open(sys.argv[2], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
        sys.exit()
    if c == "wav":
        MAT = os.environ.get("SMAT", "rosewood"); THR = (int(MID.min()) + int(MID.max())) / 2
        # SMAT=split：音の高さのまん中より低い音は「少し空洞のある石」、高い音は「ガラス」（12/31 持ち主「低音と高音のメリハリが出てないので音色変えた方がいい」）
        a = T.Audio(TOTAL + LEAD + 3, mat=MAT, max_same=8, window=.012)
        for i in range(NB):
            for k in range(NK): a.note(LEAD + ENT[i] + float(TK[k]), int(MID[k]), vel=(.70 if DUR[k] >= Q * .5 else .58 if DUR[k] >= Q * .25 else .50), pan=.35 + .3 * i / max(1, NB - 1), mat=(("stone" if MID[k] < THR else "glass") if MAT == "split" else MAT))
        a.write(sys.argv[2], room=(.07, .7), under=None, target_rms=.13)
