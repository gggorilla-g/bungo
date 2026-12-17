# chordspring.py — 回る光の玉（chordorbit）を、輪ごとに高さをずらして積み、上から見て、横から見る（持ち主 12/17「バネのように中央が上下してそれを横から見たりするとなんか変な動きしそう」）
#   きまりは chordorbit と同じ：15個の玉が、36秒で外から 6周 … 20周。上の線（奥側）を通るたびに1音
#   足したのは高さだけ：内側の輪ほど高い（バネのように中央が持ち上がった形）。カメラは 36秒で 上→横→上 と傾く。玉の動きそのものは変えない
#   python3 tools/chordspring.py stills ／ all → output/chordspring1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import chordorbit as O

W, H, FPS = T.W, T.H, T.FPS
NB, CYC, DUR, NF = O.NB, O.CYC, O.DUR, O.NF
CX, CY = 540.0, 980.0; Z0 = 620.0; FOCAL = 2600.0
ZS = [-Z0 / 2 + Z0 * i / (NB - 1) for i in range(NB)]                       # 内側ほど高い
APEX = os.environ.get("APEX") == "1"   # 12/18「錐の頂点がゆっくり上下したら」：36秒で 山→平ら→すり鉢→平ら→山。カメラは斜め上で止める
def zs(i, t): return ZS[i] * math.cos(2 * math.pi * t / CYC) if APEX else ZS[i]
def tilt(t): return math.radians(35) if APEX else math.radians(90 - 82 * (1 - math.cos(2 * math.pi * t / CYC)) / 2)   # 90°（真上）→ 8°（ほぼ真横）→ 90°
def proj(X, Y, Z, ph):
    up = Y * math.sin(ph) + Z * math.cos(ph); dep = Y * math.cos(ph) - Z * math.sin(ph); s = FOCAL / (FOCAL + dep)
    return CX + X * s, CY - up * s, dep, s
BG0 = (O.C.BG.copy() * .62).astype(np.float32)
def make_frame(fi):
    t = fi / FPS; ph = tilt(t); buf = BG0.copy(); lm = np.zeros((H, W), np.uint8)
    th = np.linspace(0, 2 * math.pi, 97)
    for i in range(NB):                                                        # 輪（射影した楕円）
        pts = [proj(O.RAD[i] * math.sin(a), O.RAD[i] * math.cos(a), zs(i, t), ph)[:2] for a in th]
        cv2.polylines(lm, [np.array(pts, np.float64).__mul__(16).round().astype(np.int32)], True, 160, 2, cv2.LINE_AA, 4)
    a0 = [proj(0, O.RAD[i], zs(i, t), ph)[:2] for i in range(NB)]                 # 上の線＝各輪の奥の点を結ぶ
    cv2.polylines(lm, [np.array(a0, np.float64).__mul__(16).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    mf = lm.astype(np.float32) / 255 * .22; buf[:] = buf * (1 - mf[..., None]) + np.array([.86, .72, .52], np.float32) * mf[..., None]
    P = []
    for i in range(NB):
        a = O.ang(i, t); P.append(proj(O.RAD[i] * math.sin(a), O.RAD[i] * math.cos(a), zs(i, t), ph))
    sm = np.zeros((H, W), np.uint8); cv2.polylines(sm, [np.array([p[:2] for p in P], np.float64).__mul__(16).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    sf = sm.astype(np.float32) / 255 * .6; buf[:] = buf * (1 - sf[..., None]) + O.LCOL * sf[..., None]
    for i in sorted(range(NB), key=lambda k: -P[k][2]):                        # 奥から順に
        e_ = t % (CYC / O.LAPS[i]); x, y = P[i][:2]
        if e_ < .7: T.add_glow(buf, O.GLF, a0[i][0], a0[i][1], O.col(i), .34 * math.exp(-e_ / .2))
        T.add_glow(buf, O.GLB, x, y, O.col(i), .42 + .5 * math.exp(-e_ / .25)); T.blit(buf, O.SPR[i], x, y)
    def draw(d):
        INK = (246, 238, 226, 255); left = CYC - t
        T.fit_text(d, (W / 2, 168), T.tr("カノン進行を、回る光の玉で", "Pachelbel's Canon, played by orbiting lights"), 60, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), (T.tr("頂点が、ゆっくり上下する", "The peak rises and falls") if APEX else T.tr("上から見て、横から見る", "From above, then from the side")), 66, 980, INK)
        s = T.tr("そろった", "Aligned") if t < 1.3 else T.tr(f"そろうまで、あと {math.ceil(left)}秒", f"Aligning in {math.ceil(left)}s")
        d.text((W / 2, 350), s, font=T.fnt(46), fill=(255, 226, 150, 255) if t < 1.3 else (232, 224, 210, 255), anchor="mm")
        T.fit_text(d, (W / 2, 1790), (T.tr(f"外から {O.K0}周 … {O.K0 + NB - 1}周。輪の高さだけが、36秒で上下する", f"{O.K0} to {O.K0 + NB - 1} laps. Only the ring heights move") if APEX else T.tr(f"外から {O.K0}周 … {O.K0 + NB - 1}周。内側の輪ほど高く積んだだけ", f"{O.K0} to {O.K0 + NB - 1} laps. Inner rings sit higher")), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordspring" + ("_apex" if APEX else ""); os.makedirs(BD, exist_ok=True)
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.5 / DUR, 6 / DUR, 12 / DUR, 16 / DUR, 18 / DUR, 21 / DUR))); sys.exit()
    out = f"output/chordspring{'_apex' if APEX else '1'}_{T.LANG}.mp4"; O.audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
