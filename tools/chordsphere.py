# chordsphere.py — 回る光の玉（chordorbit）の輪を球にする（持ち主 12/20「俯瞰カノンのえんを展開して球状っぽくするやつもおもろそう」）
#   きまりは chordorbit と同じ：15個の玉が36秒で 6周 … 20周。変えたのは輪の置き場所だけ：下の輪（6周）から上の輪（20周）へ、緯度 -70°〜+70° に並べて球にする
#   どの玉も手前の経線を通るたびに1音（下の輪ほど低い）。36秒で全部が手前の経線にそろう。カメラは斜め上で止める
#   そろう瞬間は最後の2秒前（chordtri と同じく始まりを2秒ずらす。音も chordtri の audio をそのまま使う）
#   python3 tools/chordsphere.py stills ／ all → output/chordsphere1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import chordorbit as O
import chordtri as TR

W, H, FPS = T.W, T.H, T.FPS
NB, CYC = O.NB, O.CYC; OFF = TR.OFF; DUR = CYC; NF = int(DUR * FPS)
CX, CY = 540.0, 960.0; R = 400.0; FOCAL = 2600.0; PH = math.radians(22)
LAT = [math.radians(-70 + 140 * i / (NB - 1)) for i in range(NB)]
RR = [R * math.cos(l) for l in LAT]; ZZ = [R * math.sin(l) for l in LAT]
def proj(X, Y, Z):
    up = Y * math.sin(PH) + Z * math.cos(PH); dep = Y * math.cos(PH) - Z * math.sin(PH); s = FOCAL / (FOCAL + dep)
    return CX + X * s, CY - up * s, dep
def bp(i, a): return proj(RR[i] * math.sin(a), -RR[i] * math.cos(a), ZZ[i])     # a=0 が手前の経線
BG0 = (O.C.BG.copy() * .62).astype(np.float32)
def make_bg():
    b = BG0.copy(); back = np.zeros((H, W), np.uint8); front = np.zeros((H, W), np.uint8); th = np.linspace(0, 2 * math.pi, 145)
    for i in range(NB):
        P = [bp(i, a) for a in th]
        for k in range(len(P) - 1):
            m = front if P[k][2] + P[k + 1][2] < 0 else back
            cv2.line(m, (int(P[k][0] * 16), int(P[k][1] * 16)), (int(P[k + 1][0] * 16), int(P[k + 1][1] * 16)), 255, 2, cv2.LINE_AA, 4)
    mer = [bp(i, 0)[:2] for i in range(NB)]; cv2.polylines(front, [np.array(mer, np.float64).__mul__(16).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    mf = back.astype(np.float32) / 255 * .10 + front.astype(np.float32) / 255 * .24
    b[:] = b * (1 - mf[..., None]) + np.array([.86, .72, .52], np.float32) * mf[..., None]; return b
BG = make_bg()
def make_frame(fi):
    t = (fi / FPS + OFF) % CYC; buf = BG.copy(); P = [bp(i, O.ang(i, t)) for i in range(NB)]
    sm = np.zeros((H, W), np.uint8); cv2.polylines(sm, [np.array([p[:2] for p in P], np.float64).__mul__(16).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    sf = sm.astype(np.float32) / 255 * .5; buf[:] = buf * (1 - sf[..., None]) + O.LCOL * sf[..., None]
    for i in sorted(range(NB), key=lambda k: -P[k][2]):                         # 奥から順に
        e_ = t % (CYC / O.LAPS[i]); x, y, dep = P[i]; dim = .55 if dep > 0 else 1.0
        if e_ < .7: m0 = bp(i, 0); T.add_glow(buf, O.GLF, m0[0], m0[1], O.col(i), .34 * math.exp(-e_ / .2))
        T.add_glow(buf, O.GLB, x, y, O.col(i), (.42 + .5 * math.exp(-e_ / .25)) * dim); T.blit(buf, O.SPR[i], x, y)
    def draw(d):
        INK = (246, 238, 226, 255); left = CYC - t
        T.fit_text(d, (W / 2, 168), T.tr("球になった輪を回る光の玉でカノン進行を鳴らす", "Pachelbel's Canon on a sphere of orbits"), 60, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr(f"{CYC:g}秒後に全部そろう", f"They all align in {CYC:g} seconds"), 66, 980, INK)
        s = T.tr("そろった", "Aligned") if t < 1.3 else T.tr(f"あと {math.ceil(left)}秒でそろう", f"Aligning in {math.ceil(left)}s")
        d.text((W / 2, 350), s, font=T.fnt(46), fill=(255, 226, 150, 255) if t < 1.3 else (232, 224, 210, 255), anchor="mm")
        names = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
        d.text((W / 2, 1560), T.tr(f"いま {names[TR.chord_at(t)]} の和音が鳴っている", f"Now: {names[TR.chord_at(t)]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        T.fit_text(d, (W / 2, 1790), T.tr(f"下の玉は {O.K0}周して上の玉は {O.K0 + NB - 1}周する。{CYC:g}秒でどの玉もちょうど元にもどる", f"{O.K0} to {O.K0 + NB - 1} laps in exactly {CYC:g} seconds"), 32, 980, (190, 178, 160, 255))
    return T.to_frame(buf, draw, grain=fi)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordsphere"; os.makedirs(BD, exist_ok=True)
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.3 / DUR, 10 / DUR, 16 / DUR, 22.4 / DUR, 31 / DUR, 34.3 / DUR))); sys.exit()
    out = f"output/chordsphere1_{T.LANG}.mp4"; TR.audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
