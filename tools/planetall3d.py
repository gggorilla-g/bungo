# planetall3d.py — planetall を斜めから見る3D版（持ち主 12/17「線が3次元的に見えるとより綺麗かなと思った」）。軌道の傾き（傾斜角と昇交点）は本物、カメラは斜め上からゆっくり回る
# もと：planetall.py — 太陽系の8惑星を同時に回し、となりどうしを線で結ぶ（持ち主 12/17「一緒に動いた方がいいので線の間隔減らしていんじゃね。勘所は太陽系の周期とか関係性が何かを示唆してるかもってところ」）
#   きまり：公転周期は本物。全員同じ時計で動く。時計はだんだん速くなる（最初は水星が見える速さ、最後は海王星が1周する速さ）
#   軌道の大きさは見やすさのため縮める（半径を 軌道長半径の1/3乗 に比例。並び順は本物）。線は4コマごとに、となりの組すべてに1本ずつ引き、6秒で消える
#   速くなりすぎた組（内側の惑星が画面で1周1.2秒より速い）の線は薄くして消す。速すぎる惑星（1周0.45秒より速い）は鳴らさない
#   音：上の線を通るたびに鳴る（内側ほど高い）。和音は 44/8 秒ごとに進む
#   python3 tools/planetall.py stills ／ all → output/planetall1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C
from planetrose import PL
INC = [7.00, 3.39, 0.0, 1.85, 1.30, 2.49, 0.77, 1.77]; NODE = [48.3, 76.7, 0.0, 49.6, 100.5, 113.7, 74.0, 131.8]   # 度（地球の軌道面基準）
EL0, AZ0, AZ1, FOC = 40.0, -20.0, 40.0, 1500.0   # カメラ：見下ろす角度、方位（はじめ→おわり）

W, H, FPS = T.W, T.H, T.FPS
DUR = 44.0; NF = int(DUR * FPS); CX, CY = 540.0, 990.0; RPX = 440.0; KR = .128; R0 = 30.0   # 日/秒（最初）
CHL = DUR / 8; EVERY = 4; LIFE = 6.0; NP = len(PL)
RAD = [RPX * 1.1 * (p[2] / PL[-1][2]) ** (1 / 3) for p in PL]
def days(t): return R0 / KR * (math.exp(KR * t) - 1)
def rate(t): return R0 * math.exp(KR * t)
def p3(k, d, r=None):
    th = 2 * math.pi * d / PL[k][3]; r = RAD[k] if r is None else r; x, y = r * math.sin(th - math.radians(NODE[k])), -r * math.cos(th - math.radians(NODE[k]))
    i = math.radians(INC[k]); y, z = y * math.cos(i), -y * math.sin(i)            # 昇交点の線のまわりに傾ける
    n = math.radians(NODE[k]); return x * math.cos(n) - y * math.sin(n), x * math.sin(n) + y * math.cos(n), z
def cam(t): u = t / DUR; return math.radians(EL0), math.radians(AZ0 + (AZ1 - AZ0) * (.5 - .5 * math.cos(math.pi * u)))
def proj(P, t):
    el, az = cam(t); x, y, z = P; x, y = x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az)
    up = -y * math.sin(el) + z * math.cos(el); dep = -y * math.cos(el) - z * math.sin(el); s = FOC / (FOC + dep)
    return CX + x * s, CY - 40 - up * s, dep
def xy(k, d, t): return proj(p3(k, d), t)[:2]
DEG = 120; KEEP = 240                                                               # 1周を120本（3°ごと）、残すのは2周ぶん
def p3v(k, dd, t):                                                                  # p3 → proj をまとめて（numpy）
    th = 2 * np.pi * dd / PL[k][3] - math.radians(NODE[k]); x, y = RAD[k] * np.sin(th), -RAD[k] * np.cos(th)
    i = math.radians(INC[k]); y, z = y * math.cos(i), -y * math.sin(i); n = math.radians(NODE[k]); x, y = x * math.cos(n) - y * math.sin(n), x * math.sin(n) + y * math.cos(n)
    el, az = cam(t); x, y = x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az)
    up = -y * math.sin(el) + z * math.cos(el); dep = -y * math.cos(el) - z * math.sin(el); sc = FOC / (FOC + dep)
    return np.stack([CX + x * sc, CY - 40 - up * sc], -1)
def onscreen_period(k, t): return PL[k][3] / rate(t)
LT = [i * EVERY / FPS for i in range(int(DUR * FPS / EVERY) + 1)]

BG0 = (C.BG.copy() * .5).astype(np.float32)
def make_bg(t):
    b = BG0.copy(); m = np.zeros((H, W), np.uint8)
    for k in range(NP):
        pts = [proj(p3(k, PL[k][3] * j / 120), t)[:2] for j in range(121)]; cv2.polylines(m, [(np.array(pts) * 16).round().astype(np.int32)], True, 255, 2, cv2.LINE_AA, 4)
    mf = m.astype(np.float32) / 255 * .16; b[:] = b * (1 - mf[..., None]) + np.array([.86, .72, .52], np.float32) * mf[..., None]; return b
SPR = [T.sprite(p[4], 11) for p in PL]; GB = T.glow(22); GS = T.glow(50); GF = T.glow(44)
def make_frame(fi):
    t = fi / FPS; buf = make_bg(t); d = days(t); fade = 1.0 if t < DUR - 1.5 else max(0.0, (DUR - t) / 1.5)
    n = int(t * FPS / EVERY) + 1
    for k in range(NP - 1):                                                        # 12/17「線の密度を統一すれば」：どの組も、内側の惑星が3°進むごとに1本。最新の KEEP 本だけ残す
        ps = onscreen_period(k, t); vis = min(1.0, max(0.0, (ps - .6) / .6))
        if vis <= 0: continue
        step = PL[k][3] / DEG; j1 = int(d // step); j0 = max(0, j1 - KEEP + 1)
        if j1 < 0: continue
        dd = np.arange(j0, j1 + 1) * step; A = p3v(k, dd, t); B = p3v(k + 1, dd, t); age = (j1 - np.arange(j0, j1 + 1)) / KEEP
        c = np.array(PL[k + 1][4][::-1], np.float32) / 255 * .5 + .5
        for g in range(4):
            sel = (age >= 1 - (g + 1) / 4) & (age < 1 - g / 4 + 1e-9)
            if not sel.any(): continue
            lm = np.zeros((H, W), np.uint8); segs = np.stack([A[sel], B[sel]], 1).__mul__(16).round().astype(np.int32)
            cv2.polylines(lm, list(segs), False, 255, 1, cv2.LINE_AA, 4)
            lf = lm.astype(np.float32) / 255 * (.10 + .10 * g) * vis * fade; buf[:] = buf * (1 - lf[..., None]) + c[::-1] * lf[..., None]
    sx, sy, _ = proj((0, 0, 0), t); T.add_glow(buf, GS, sx, sy, (255, 210, 140), .4); T.add_glow(buf, GB, sx, sy, (255, 236, 200), .7)
    for k in range(NP):
        x, y = xy(k, d, t); per = onscreen_period(k, t); ph = (d % PL[k][3]) / rate(t)
        if per > .45 and ph < .5: T.add_glow(buf, GF, x, y, PL[k][4], .28 * math.exp(-ph / .16))
        T.add_glow(buf, GB, x, y, PL[k][4], .5); T.blit(buf, SPR[k], x, y)
    def draw(dr):
        INK = (246, 238, 226, 255)
        T.fit_text(dr, (W / 2, 168), T.tr("太陽系の8つの惑星を、同時に回す", "All eight planets, moving together"), 58, 980, (255, 214, 128, 255))
        T.fit_text(dr, (W / 2, 252), T.tr("となりどうしを、線で結ぶ", "Neighbours joined by lines"), 66, 980, INK)
        dr.text((W / 2, 350), T.tr(f"{d / 365.256:.1f}年", f"{d / 365.256:.1f} years"), font=T.fnt(46), fill=(232, 224, 210, 255), anchor="mm")
        T.fit_text(dr, (W / 2, 1640), T.tr("時間は、だんだん速くなる", "Time keeps speeding up"), 44, 980, (255, 226, 150, 255))
        T.fit_text(dr, (W / 2, 1790), T.tr("公転周期と軌道の傾きは本物。軌道の大きさは縮めて表示（順番は本物）。円で近似", "Real orbital periods. Orbit sizes compressed (order kept). Circular orbits"), 30, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
def audio(path):
    a = T.Audio(DUR + 3, mat="wood", max_same=8, window=.012)
    for k in range(NP):
        m = 1
        while True:
            dd = m * PL[k][3]; t = math.log(dd * KR / R0 + 1) / KR
            if t >= DUR - .3: break
            if onscreen_period(k, t) > .45:
                ci = int(t // CHL) % 8; tt = K.canon_tones(ci, 43, 100); idx = min(len(tt) - 1, (NP - 1 - k) + 1)
                a.note(t, tt[idx], vel=.5 + .3 * k / NP, pan=.5, mat=("bamboo", "wood", "hollow")[k % 3])
            m += 1
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 3, .03)
    a.write(path, room=(.16, 1.3), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]; x *= .8 / max(.8, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_planetall3d"; os.makedirs(BD, exist_ok=True)
    print("長さ", DUR, "最後の日数", round(days(DUR)), "年", round(days(DUR) / 365.256, 1))
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=tuple(x / DUR for x in (4, 12, 20, 28, 36, 42)))); sys.exit()
    out = f"output/planetall3d_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
