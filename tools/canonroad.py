# canonroad.py — 1本の木琴の道を、3つの玉が2小節おくれで通る。同じ鍵盤を順にふむだけで、パッヘルベルのカノンになる（33.6秒ループ）
#   きまり：道の上の鍵盤は1列だけ（第1ヴァイオリンの旋律 5フレーズ＝10小節）。玉は同じ速さで進み、鍵盤の長さ＝音の長さ、鍵盤の幅＝音の高さ（長いほど低い）
#           玉は 0・4.8・9.6 秒に入る（原曲と同じ2小節おくれ）。はねる高さは音の長さの2乗に比例（同じ重力）。裏の音なし
#   python3 tools/canonroad.py stills 秒,秒 先頭 ｜ audio 出力 ｜ part 始 終 出力
import os, sys, math, subprocess, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chordwood as C, trendkit as T, kalimba as K
cv2.setNumThreads(1)
W, H, FPS, Q = 1080, 1920, 60, .6; PHR = 8 * Q; ONE = 5 * PHR; LOOP = 7 * PHR; NF = int(round(LOOP * FPS)); ENT = [0.0, PHR, 2 * PHR]; RB = 21
N = {n: i for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}
def mm(s): return [12 * (int(x[-1]) + 1) + N[x[:-1]] for x in s.split()]
P1 = [(m, 1) for m in mm("F#5 E5 D5 C#5 B4 A4 B4 C#5")]; P2 = [(m, 1) for m in mm("D5 C#5 B4 A4 G4 F#4 G4 E4")]
P3 = [(m, .5) for m in mm("D4 F#4 A4 G4 F#4 D4 F#4 E4 D4 B3 D4 A4 G4 B4 A4 G4")]
P4 = [(m, .5) for m in mm("F#4 D4 E4 C#5 D5 F#5 A5 A4 B4 G4 A4 F#4 D4 D5")] + [(74, .75), (73, .25)]
P5 = [(m, .25) for m in mm("D5 C#5 D5 D4 C#4 A4 E4 F#4 D4 D5 C#5 B4 C#5 F#5 A5 B5 G5 F#5 E5 G5 F#5 E5 D5 C#5 B4 A4 G4 F#4 E4 G4 F#4 E4")]
NOTES = P1 + P2 + P3 + P4 + P5; DUR = np.array([d * Q for _, d in NOTES]); TK = np.concatenate([[0], np.cumsum(DUR)]); MID = [m for m, _ in NOTES]; NK = len(NOTES)
assert abs(TK[-1] - ONE) < 1e-6
# ---------- 道（つづら折り） ----------
ROWS, Y0, RP, XA, XB = 8, 470, 150, 165, 915; RT = RP / 2
def build_path():
    p = []
    for i in range(ROWS):
        y = Y0 + i * RP; xs = np.arange(XA, XB, 1.0) if i % 2 == 0 else np.arange(XB, XA, -1.0); p += [(x, y) for x in xs]
        if i < ROWS - 1:
            a = np.linspace(-math.pi / 2, math.pi / 2, 240, endpoint=False); sg = 1 if i % 2 == 0 else -1; cx = XB if i % 2 == 0 else XA
            p += [(cx + sg * RT * math.cos(t), y + RT + RT * math.sin(t)) for t in a]
    p.append((XA if ROWS % 2 == 0 else XB, Y0 + (ROWS - 1) * RP)); p = np.array(p); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); return p, d
PTS, CUM = build_path(); LEN = CUM[-1]; S0 = 46.0; VEL = (LEN - S0 - 70) / (ONE + .5 * Q)
def pos(s): return np.array([np.interp(s, CUM, PTS[:, 0]), np.interp(s, CUM, PTS[:, 1])])
def nrm(s): a, b = pos(s - 2), pos(s + 2); t = (b - a) / max(1e-6, np.hypot(*(b - a))); return np.array([-t[1], t[0]])
LAND = [pos(S0 + VEL * t) for t in TK]; HOLE = LAND[-1]; G = 8 * 64 / Q ** 2
def klen(m): return 134 * 2 ** (-(m - 59) / 17.0)
def make_static():
    wood = np.ascontiguousarray(np.rot90(T.wood_stack(H, W, 1, seed=31, gap=0, ss=1)[..., :3]))[:H, :W].astype(np.float32)
    bg = C.BG.copy(); keys = []; rng = np.random.default_rng(5); sh = np.zeros((H, W), np.float32); allm = np.zeros((H, W), np.float32); gains = np.zeros((H, W), np.float32)
    for k in range(NK):
        a = min(26.0, .45 * VEL * DUR[k]); sa = S0 + VEL * TK[k] - a; sb = S0 + VEL * TK[k + 1] - a - 7; hf = klen(MID[k]) / 2; ss = np.linspace(sa, sb, max(2, int((sb - sa) / 6) + 1))
        L = [pos(s) + nrm(s) * hf for s in ss]; R = [pos(s) - nrm(s) * hf for s in ss]; poly = np.array(L + R[::-1]); x0, y0 = np.floor(poly.min(0)).astype(int) - 2; x1, y1 = np.ceil(poly.max(0)).astype(int) + 3
        m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [np.round((poly - [x0, y0]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); m = m.astype(np.float32) / 255
        g = (.74 + .30 * (MID[k] - 59) / 24) * (1 + rng.uniform(-.035, .035)); keys.append((x0, y0, m))
        allm[y0:y1, x0:x1] = np.maximum(allm[y0:y1, x0:x1], m); gains[y0:y1, x0:x1] = np.where(m > 0, g, gains[y0:y1, x0:x1])
    sh = cv2.GaussianBlur(np.roll(np.roll(allm, 7, 0), 4, 1), (0, 0), 5); bg *= (1 - .55 * sh)[..., None]
    edge = np.clip(allm - np.roll(np.roll(allm, 2, 0), 1, 1), 0, 1)                    # 左上のふちを少し明るく
    bg = bg * (1 - allm[..., None]) + np.clip(wood * gains[..., None] * (1 + .16 * edge[..., None]), 0, 1) * allm[..., None]
    hm = np.zeros((H, W), np.uint8); cv2.circle(hm, tuple(np.round(HOLE * 16).astype(int)), 30 * 16, 255, -1, cv2.LINE_AA, 4); cv2.circle(hm, tuple(np.round(HOLE * 16).astype(int)), 24 * 16, 90, -1, cv2.LINE_AA, 4)
    hf_ = hm.astype(np.float32) / 255; rim = (hf_ > .6); bg = np.where(rim[..., None], wood * .62, bg); inner = np.clip((hf_ - .05) * 4, 0, 1) * (~rim); bg = bg * (1 - inner[..., None]) + np.array([.035, .025, .02], np.float32) * inner[..., None]
    return bg.astype(np.float32), keys
ST, KEYS = make_static()
BCOL = [C.col(0), C.col(4.5), C.col(9)]; SPR = [T.sprite(c, RB) for c in BCOL]; GL = T.glow(40)
EV = sorted((ENT[b] + TK[k], k, b) for b in range(3) for k in range(NK))
def shade(buf, x, y, sg, a):
    n = int(sg * 3); x0, y0 = int(x) - n, int(y) - n; xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + 2 * n + 1), min(H, y0 + 2 * n + 1)
    if xb <= xa or yb <= ya: return
    yy, xx = np.mgrid[ya:yb, xa:xb].astype(np.float32); buf[ya:yb, xa:xb] *= (1 - a * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sg * sg)))[..., None]
def ball(tau):
    """(x, y, 高さ, 着地からの秒, 濃さ, 大きさ)"""
    if tau < 0: return (*LAND[0], .5 * G * tau * tau, 9.0, 1.0, 1.0)
    if tau >= ONE: e = tau - ONE; return (*HOLE, -min(14, e * 60), e, max(0.0, 1 - e / .3), max(.55, 1 - e * 1.4))
    j = min(NK - 1, int(np.searchsorted(TK, tau, "right")) - 1); e = tau - TK[j]; u = e / DUR[j]; p = LAND[j] + (LAND[j + 1] - LAND[j]) * u; return (p[0], p[1], .5 * G * e * (DUR[j] - e), e, 1.0, 1.0)
def frame(fi):
    t = (fi % NF) / FPS; buf = ST.copy()
    for th, k, b in EV:                                                               # ふまれた鍵盤が、その玉の色でやわらかく光る
        e = (t - th) % LOOP
        if e < .75:
            x0, y0, m = KEYS[k]; a = .40 * math.exp(-e / .2); c = np.array(BCOL[b], np.float32) / 255; r = buf[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]; r[:] = 1 - (1 - r) * (1 - (m * a)[..., None] * c)
            if e < .5: T.add_glow(buf, GL, *LAND[k], BCOL[b], .30 * math.exp(-e / .14))
    bs = []
    for b in range(3):
        tau = (t - ENT[b]) % LOOP
        if tau > LOOP - .95: tau -= LOOP
        if tau > ONE + .3: continue
        bs.append((b, ball(tau)))
    for b, (x, y, h, e, al, sc) in bs:
        if h >= 0 and al > .05: shade(buf, x + 3, y + 5, 13 + min(60, h) * .12, .42 / (1 + max(0, h) / 70) * al)
    for b, (x, y, h, e, al, sc) in sorted(bs, key=lambda q: q[1][1] - q[1][2]):
        sp = SPR[b]
        if sc < .999: s = max(4, int(sp.shape[0] * sc)); sp = cv2.resize(sp, (s, s), interpolation=cv2.INTER_AREA)
        elif e < .2 and h >= 0: sp = C.squash(sp, 1 - .15 * math.exp(-e / .04))
        T.blit(buf, sp, x, y - h - (RB - sp.shape[0] / 2 + 4 if sc >= .999 else 0) * 0, al)
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 150), "1本の木琴を", 66, 980, (255, 214, 128, 255)); T.fit_text(d, (W / 2, 236), "3つの玉で鳴らすと？", 66, 980, INK)
        a = int(255 * min(1, max(0, (t - ENT[2]) / .4)) * min(1, max(0, (ENT[0] + ONE + .2 - t) / .4)))
        if a > 0: T.fit_text(d, (W / 2, 1690), "3つ重なるとカノンになる", 54, 980, (255, 226, 150, a))
        d.text((W / 2, 1770), "ONE MELODY, THREE BALLS, TWO BARS APART", font=T.fnt(24, False), fill=(190, 178, 160, 255), anchor="mm")
    return T.to_frame(buf, draw, grain=fi)
def audio(path):
    P = 1.0; a = T.Audio(LOOP + 4, mat="wood", max_same=8, window=.012)
    for b in range(3):
        for k in range(NK): a.note(P + ENT[b] + TK[k], MID[k], vel=(.80 if DUR[k] >= Q * .5 else .66), pan=(.36, .5, .64)[b], mat="wood")
    a.write(path + ".raw.wav", room=(.14, 1.1), under=None, target_rms=.13)
    w = wave.open(path + ".raw.wav"); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768
    N0 = int(round(LOOP * T.SR)); x = x[int(P * T.SR):]; tl = x[N0:].copy(); x = x[:N0].copy(); x[:len(tl)] += tl; x *= .85 / max(.85, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info": print("道", round(LEN), "速さ", round(VEL, 1), "鍵盤", NK, "コマ", NF, "幅", round(VEL * Q * .25), round(VEL * Q))
    if c == "stills": [cv2.imwrite(f"{sys.argv[3]}{n:02d}.jpg", cv2.resize(frame(round(float(q) * FPS)), (540, 960), interpolation=cv2.INTER_AREA)[..., ::-1]) for n, q in enumerate(sys.argv[2].split(","))]
    if c == "audio": audio(sys.argv[2])
    if c == "part":
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
