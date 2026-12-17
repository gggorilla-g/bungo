# venusrose.py — 金星と地球を、4日ごとに線で結びつづける。8年でカノン進行1回（持ち主 12/17「太陽系の動きそのもので音楽奏でたり」「太陽系でもいいけどね」）
#   きまり（本物の数字）：地球の公転 365.256日、金星 224.701日。円軌道で近似、半径は 1 : 0.723（天文単位の比）。8年で地球8周、金星13周（ほぼもとにもどる。ずれは約1.5°）
#   音：上の線を通るたびに鳴る（地球は低い音、金星は高い音）。和音は1年に1つ進む＝8年でカノン進行1回。金星が地球と太陽のあいだに来た瞬間（内合）は2つ同時に鳴る
#   絵：4日ごとに、金星と地球を結ぶ線を1本ずつ残す。最後の1.5秒で線が消えて、ループの頭にもどる
#   python3 tools/venusrose.py stills ／ all → output/venusrose1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS = T.W, T.H, T.FPS
YS = 5.0; YEARS = 8; DUR = YS * YEARS; NF = int(DUR * FPS)                   # 1年＝5秒
PE, PV = 365.256, 224.701; CX, CY = 540.0, 990.0; RE = 430.0; RV = RE * .7233; STEP = 4.0
def ang(per, t): return 2 * math.pi * (t / YS) * 365.256 / per
def pos(r, per, t): a = ang(per, t); return CX + r * math.sin(a), CY - r * math.cos(a)
CE, CV = (150, 196, 246), (246, 206, 140)
NL = int(YEARS * 365.256 / STEP)
LINES = [(pos(RE, PE, k * STEP / 365.256 * YS), pos(RV, PV, k * STEP / 365.256 * YS)) for k in range(NL + 1)]
def make_bg():
    b = C.BG.copy() * .55; m = np.zeros((H, W), np.uint8)
    for r in (RE, RV): cv2.circle(m, (int(CX * 16), int(CY * 16)), int(r * 16), 255, 2, cv2.LINE_AA, 4)
    cv2.line(m, (int(CX), int(CY - RV + 30)), (int(CX), int(CY - RE - 34)), 255, 2, cv2.LINE_AA)
    mf = m.astype(np.float32) / 255 * .2; b[:] = b * (1 - mf[..., None]) + np.array([.86, .72, .52], np.float32) * mf[..., None]; return b
BG = make_bg(); SE, SV = T.sprite(CE, 15), T.sprite(CV, 12); GB = T.glow(28); GS = T.glow(90); GF = T.glow(60)
def ev():
    out = []
    for per, who in ((PE, 0), (PV, 1)):
        m = 0
        while True:
            t = m * per / 365.256 * YS
            if t >= DUR - 1e-6: break
            out.append((t, who)); m += 1
    sy = 1 / (1 / PV - 1 / PE)                                                   # 会合周期（約584日）
    k = 1
    while k * sy / 365.256 * YS < DUR - .5: out.append((k * sy / 365.256 * YS, 2)); k += 1
    return sorted(out)
EV = ev()
def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); nl = min(NL + 1, int(t / YS * 365.256 / STEP) + 1)
    fade = 1.0 if t < DUR - 1.5 else max(0.0, (DUR - t) / 1.5)
    lm = np.zeros((H, W), np.uint8)
    if nl > 0:
        segs = [np.array([[a[0] * 16, a[1] * 16], [b[0] * 16, b[1] * 16]], np.float64).round().astype(np.int32) for a, b in LINES[:nl]]
        cv2.polylines(lm, segs, False, 255, 1, cv2.LINE_AA, 4)
    lf = lm.astype(np.float32) / 255 * .34 * fade; buf[:] = buf * (1 - lf[..., None]) + np.array([1.0, .90, .74], np.float32) * lf[..., None]
    T.add_glow(buf, GS, CX, CY, (255, 210, 140), .55); T.add_glow(buf, GB, CX, CY, (255, 236, 200), .9)   # 太陽
    e = pos(RE, PE, t); v = pos(RV, PV, t)
    for (x, y), c, sp, per in ((e, CE, SE, PE), (v, CV, SV, PV)):
        ph = (t % (per / 365.256 * YS))
        if ph < .7: T.add_glow(buf, GF, CX, CY - (RE if per == PE else RV), c, .3 * math.exp(-ph / .2))
        T.add_glow(buf, GB, x, y, c, .5 + .4 * math.exp(-ph / .25)); T.blit(buf, sp, x, y)
    def draw(d):
        INK = (246, 238, 226, 255); yr = min(YEARS, int(t // YS) + 1)
        T.fit_text(d, (W / 2, 168), T.tr("金星（黄）と地球（青）を、4日ごとに線で結ぶ", "Connect Venus and Earth every 4 days"), 58, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("8年たつと", "After 8 years"), 66, 980, INK)
        d.text((W / 2, 350), T.tr(f"{yr}年目", f"Year {yr}"), font=T.fnt(46), fill=(232, 224, 210, 255), anchor="mm")
        T.fit_text(d, (W / 2, 1640), T.tr("1年で和音が1つ進む。8年でカノン進行1回", "One chord per year. 8 years = one Canon progression"), 44, 980, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1790), T.tr("公転周期は本物（地球 365.26日、金星 224.70日）。軌道は円で近似", "Real orbital periods (Earth 365.26 d, Venus 224.70 d). Orbits drawn as circles"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
def audio(path):
    a = T.Audio(DUR + 3, mat="wood", max_same=6, window=.012)
    for (t, who) in EV:
        ci = min(7, int(t // YS)); tt = K.canon_tones(ci, 45, 96)
        if who == 0: a.note(t, tt[0], vel=.75, pan=.42, mat="wood")
        elif who == 1: a.note(t, tt[min(len(tt) - 1, 6)], vel=.6, pan=.58, mat="bamboo")
        else:
            for k in (2, 4, 7): a.note(t + .02 * k, tt[min(len(tt) - 1, k)], vel=.42, pan=.5, mat="hollow")
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, YS, DUR + 3, .03)
    a.write(path, room=(.16, 1.3), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]; x *= .8 / max(.8, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_venusrose"; os.makedirs(BD, exist_ok=True)
    print("長さ", DUR, "音", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.3 / DUR, 5 / DUR, 12 / DUR, 20 / DUR, 30 / DUR, 38.3 / DUR))); sys.exit()
    out = f"output/venusrose1_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
