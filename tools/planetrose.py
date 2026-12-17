# planetrose.py — 太陽系の惑星を、となりどうし線で結ぶ。水星と金星から、海王星まで（持ち主 12/17「これ太陽系全部でやろうぜ線で繋いで」）
#   venusrose（金星と地球）の広げた版。きまり（本物の数字）：8惑星の公転周期と軌道半径（天文単位）。軌道は円で近似
#   1組ずつ順に描く：水星-金星、金星-地球 … 天王星-海王星の7組。2つは上の線から同時に出発し、外側の惑星が n 周（形がほぼ閉じる回数を計算で選ぶ）するまで線を引く
#   時間の速さは組ごとに変える（6秒で描く）。カメラは組ごとに引いていく（半径は本物の比のまま。内側の形は小さくなっていく）。最後は全部の形を見せて、頭へもどる
#   音：上の線を通るたびに鳴る（内側の惑星は高い音、外側は低い音）。和音は組ごとに1つ進む＝7組＋最後でカノン進行1回
#   python3 tools/planetrose.py stills ／ all → output/planetrose1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS = T.W, T.H, T.FPS
PL = [("水星", "Mercury", .387, 87.969, (196, 186, 176)), ("金星", "Venus", .723, 224.701, (246, 206, 140)), ("地球", "Earth", 1.0, 365.256, (150, 196, 246)),
      ("火星", "Mars", 1.524, 686.98, (240, 140, 110)), ("木星", "Jupiter", 5.203, 4332.59, (232, 190, 150)), ("土星", "Saturn", 9.537, 10759.22, (236, 214, 160)),
      ("天王星", "Uranus", 19.19, 30688.5, (160, 222, 226)), ("海王星", "Neptune", 30.07, 60182.0, (120, 150, 240))]
NPAIR = 7; SEG = 6.0; DRAW = 5.0; DUR = SEG * 8; NF = int(DUR * FPS); CX, CY = 540.0, 990.0; RPX = 430.0; NLINE = 420
def nlaps(i):
    pi, po = PL[i][3], PL[i + 1][3]; return min(range(1, 10), key=lambda n: abs(n * po / pi - round(n * po / pi)) + .004 * n)
SPAN = [nlaps(i) * PL[i + 1][3] for i in range(NPAIR)]                       # 日
def xy(a, per, d): th = 2 * math.pi * d / per; return a * math.sin(th), -a * math.cos(th)   # AU、上から時計回り
LN = []
for i in range(NPAIR):
    ds = np.linspace(0, SPAN[i], NLINE + 1); LN.append(np.array([[xy(PL[i][2], PL[i][3], d), xy(PL[i + 1][2], PL[i + 1][3], d)] for d in ds]))
def scale(t):                                                                  # px/AU。組ごとに外側の軌道が RPX になるよう、区切りの最後0.8秒で引く。最後の1.5秒で頭へもどる
    s = min(NPAIR - 1, int(t // SEG)); u = t - s * SEG
    a0 = PL[s + 1][2]; a1 = PL[min(NPAIR, s + 2)][2]
    if t >= DUR - 1.5: e = T.sstep(DUR - 1.5, DUR, t); return RPX / math.exp(math.log(PL[NPAIR][2]) * (1 - e) + math.log(PL[1][2]) * e)
    if s >= NPAIR - 1 or u < SEG - .8: return RPX / (a0 if t < NPAIR * SEG else PL[NPAIR][2])
    e = T.sstep(SEG - .8, SEG, u); return RPX / math.exp(math.log(a0) * (1 - e) + math.log(a1) * e)
def stage(t):
    s = int(t // SEG); u = t - s * SEG
    if s >= NPAIR: return NPAIR, 1.0
    return s, min(1.0, u / DRAW)
BG0 = (C.BG.copy() * .5).astype(np.float32); SPR = [T.sprite(p[4], 13) for p in PL]; GB = T.glow(26); GS = T.glow(80); GF = T.glow(56)
def make_frame(fi):
    t = fi / FPS; S = scale(t); s, f = stage(t); buf = BG0.copy(); fade = 1.0 if t < DUR - 1.5 else max(0.0, (DUR - 1.0 - t) / .5)
    om = np.zeros((H, W), np.uint8)
    for p in PL:
        r = p[2] * S
        if 3 < r < 1400: cv2.circle(om, (int(CX * 16), int(CY * 16)), int(r * 16), 255, 2, cv2.LINE_AA, 4)
    mf = om.astype(np.float32) / 255 * .16; buf[:] = buf * (1 - mf[..., None]) + np.array([.86, .72, .52], np.float32) * mf[..., None]
    lm = np.zeros((H, W), np.uint8)
    for i in range(min(s + 1, NPAIR)):
        n = NLINE + 1 if i < s else int(f * NLINE) + 1; L = LN[i][:n] * S
        L[..., 0] += CX; L[..., 1] += CY; cv2.polylines(lm, list((L * 16).round().astype(np.int32)), False, 255, 1, cv2.LINE_AA, 4)
    lf = lm.astype(np.float32) / 255 * .36 * fade; buf[:] = buf * (1 - lf[..., None]) + np.array([1.0, .90, .74], np.float32) * lf[..., None]
    sg = min(1.0, max(.12, S / (RPX / .723))); T.add_glow(buf, GS, CX, CY, (255, 210, 140), .45 * sg); T.add_glow(buf, GB, CX, CY, (255, 236, 200), .75 * sg)   # 引くほど太陽の光を小さく（内側の形を隠さない）
    if s < NPAIR:
        d = f * SPAN[s]
        for k in (s, s + 1):
            x, y = xy(PL[k][2], PL[k][3], d); per_t = PL[k][3] / SPAN[s] * DRAW; ph = (min(t - s * SEG, DRAW)) % per_t
            if t - s * SEG < DRAW and ph < .6: T.add_glow(buf, GF, CX, CY - PL[k][2] * S, PL[k][4], .3 * math.exp(-ph / .18))
            T.add_glow(buf, GB, CX + x * S, CY + y * S, PL[k][4], .55); T.blit(buf, SPR[k], CX + x * S, CY + y * S)
    def draw(dr):
        INK = (246, 238, 226, 255)
        T.fit_text(dr, (W / 2, 168), T.tr("太陽系の惑星を、となりどうし線で結ぶ", "Connect neighbouring planets with lines"), 58, 980, (255, 214, 128, 255))
        if s < NPAIR:
            a, b = PL[s], PL[s + 1]; yrs = SPAN[s] / 365.256 * f
            T.fit_text(dr, (W / 2, 252), T.tr(f"{a[0]}と{b[0]}", f"{a[1]} and {b[1]}"), 66, 980, INK)
            dr.text((W / 2, 350), T.tr(f"{yrs:.1f}年", f"{yrs:.1f} years"), font=T.fnt(46), fill=(232, 224, 210, 255), anchor="mm")
        else: T.fit_text(dr, (W / 2, 252), T.tr("水星から海王星まで", "Mercury to Neptune"), 66, 980, INK)
        T.fit_text(dr, (W / 2, 1640), T.tr("組が変わるたびに、和音が1つ進む", "Each pair moves the chord one step"), 44, 980, (255, 226, 150, 255))
        T.fit_text(dr, (W / 2, 1790), T.tr("公転周期と軌道の大きさは本物の比。軌道は円で近似。時間の速さは組ごとにちがう", "Real periods and orbit sizes. Circular orbits. Time speed differs per pair"), 30, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
def audio(path):
    a = T.Audio(DUR + 3, mat="wood", max_same=8, window=.012)
    for i in range(NPAIR):
        tt = K.canon_tones(i, 45, 98)
        for k, idx, mat, vel in ((i, 7, "bamboo", .55), (i + 1, 2, "wood", .72)):
            per_t = PL[k][3] / SPAN[i] * DRAW; m = 0
            while m * per_t < DRAW - 1e-6:
                a.note(i * SEG + m * per_t, tt[min(len(tt) - 1, idx + (m % 3 if k == i else 0))], vel=vel * (.8 if per_t < .3 else 1), pan=.5, mat=mat); m += 1
        a.note(i * SEG + DRAW, tt[0], vel=.6, pan=.5, mat="hollow")                     # 形が閉じたところ（両方が上の線の近くにもどる）
    tt = K.canon_tones(7, 45, 98)
    for k in (0, 2, 4, 7): a.note(NPAIR * SEG + .03 * k, tt[min(len(tt) - 1, k)], vel=.45, pan=.5, mat="hollow")
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, SEG, DUR + 3, .03)
    a.write(path, room=(.16, 1.3), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]; x *= .8 / max(.8, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_planetrose"; os.makedirs(BD, exist_ok=True)
    print("長さ", DUR, [round(x / 365.256, 1) for x in SPAN])
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=tuple(x / DUR for x in (5.5, 11.5, 17.5, 29.5, 41.5, 45)))); sys.exit()
    out = f"output/planetrose1_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
