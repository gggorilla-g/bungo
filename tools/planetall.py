# planetall.py — 太陽系の8惑星を同時に回し、となりどうしを線で結ぶ（持ち主 12/17「一緒に動いた方がいいので線の間隔減らしていんじゃね。勘所は太陽系の周期とか関係性が何かを示唆してるかもってところ」）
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

W, H, FPS = T.W, T.H, T.FPS
DUR = 44.0; NF = int(DUR * FPS); CX, CY = 540.0, 990.0; RPX = 440.0; KR = .128; R0 = 30.0   # 日/秒（最初）
CHL = DUR / 8; EVERY = 4; LIFE = 6.0; NP = len(PL)
RAD = [RPX * (p[2] / PL[-1][2]) ** (1 / 3) for p in PL]
def days(t): return R0 / KR * (math.exp(KR * t) - 1)
def rate(t): return R0 * math.exp(KR * t)
def xy(k, d): th = 2 * math.pi * d / PL[k][3]; return CX + RAD[k] * math.sin(th), CY - RAD[k] * math.cos(th)
def onscreen_period(k, t): return PL[k][3] / rate(t)
LT = [i * EVERY / FPS for i in range(int(DUR * FPS / EVERY) + 1)]
LP = [[(xy(k, days(tt)), xy(k + 1, days(tt))) for tt in LT] for k in range(NP - 1)]
BG0 = (C.BG.copy() * .5).astype(np.float32)
def make_bg():
    b = BG0.copy(); m = np.zeros((H, W), np.uint8)
    for r in RAD: cv2.circle(m, (int(CX * 16), int(CY * 16)), int(r * 16), 255, 2, cv2.LINE_AA, 4)
    cv2.line(m, (int(CX), int(CY - RAD[0] + 20)), (int(CX), int(CY - RAD[-1] - 30)), 255, 2, cv2.LINE_AA)
    mf = m.astype(np.float32) / 255 * .16; b[:] = b * (1 - mf[..., None]) + np.array([.86, .72, .52], np.float32) * mf[..., None]; return b
BG = make_bg(); SPR = [T.sprite(p[4], 11) for p in PL]; GB = T.glow(22); GS = T.glow(50); GF = T.glow(44)
def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); d = days(t); fade = 1.0 if t < DUR - 1.5 else max(0.0, (DUR - t) / 1.5)
    n = int(t * FPS / EVERY) + 1
    for k in range(NP - 1):
        ps = onscreen_period(k, t); vis = min(1.0, max(0.0, (ps - .6) / .6))     # 1.2秒→1、0.6秒→0
        if vis <= 0: continue
        lo = max(0, n - int(LIFE * FPS / EVERY))
        for g in range(4):                                                         # 古い線ほど薄く（4段）
            a0 = lo + (n - lo) * g // 4; a1 = lo + (n - lo) * (g + 1) // 4
            if a1 <= a0: continue
            lm = np.zeros((H, W), np.uint8); segs = [np.array([[a[0] * 16, a[1] * 16], [b[0] * 16, b[1] * 16]]).round().astype(np.int32) for a, b in LP[k][a0:a1]]
            cv2.polylines(lm, segs, False, 255, 1, cv2.LINE_AA, 4)
            lf = lm.astype(np.float32) / 255 * (.10 + .10 * g) * vis * fade; c = np.array(PL[k + 1][4][::-1], np.float32) / 255 * .5 + .5
            buf[:] = buf * (1 - lf[..., None]) + c[::-1] * lf[..., None]
    T.add_glow(buf, GS, CX, CY, (255, 210, 140), .4); T.add_glow(buf, GB, CX, CY, (255, 236, 200), .7)
    for k in range(NP):
        x, y = xy(k, d); per = onscreen_period(k, t); ph = (d % PL[k][3]) / rate(t)
        if per > .45 and ph < .5: T.add_glow(buf, GF, CX, CY - RAD[k], PL[k][4], .28 * math.exp(-ph / .16))
        T.add_glow(buf, GB, x, y, PL[k][4], .5); T.blit(buf, SPR[k], x, y)
    def draw(dr):
        INK = (246, 238, 226, 255)
        T.fit_text(dr, (W / 2, 168), T.tr("太陽系の8つの惑星を、同時に回す", "All eight planets, moving together"), 58, 980, (255, 214, 128, 255))
        T.fit_text(dr, (W / 2, 252), T.tr("となりどうしを、線で結ぶ", "Neighbours joined by lines"), 66, 980, INK)
        dr.text((W / 2, 350), T.tr(f"{d / 365.256:.1f}年", f"{d / 365.256:.1f} years"), font=T.fnt(46), fill=(232, 224, 210, 255), anchor="mm")
        T.fit_text(dr, (W / 2, 1640), T.tr("時間は、だんだん速くなる", "Time keeps speeding up"), 44, 980, (255, 226, 150, 255))
        T.fit_text(dr, (W / 2, 1790), T.tr("公転周期は本物。軌道の大きさは縮めて表示（順番は本物）。円で近似", "Real orbital periods. Orbit sizes compressed (order kept). Circular orbits"), 30, 980, (190, 178, 160, 255), bold=False)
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
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_planetall"; os.makedirs(BD, exist_ok=True)
    print("長さ", DUR, "最後の日数", round(days(DUR)), "年", round(days(DUR) / 365.256, 1))
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=tuple(x / DUR for x in (4, 12, 20, 28, 36, 42)))); sys.exit()
    out = f"output/planetall1_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
