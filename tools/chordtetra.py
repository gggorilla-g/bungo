# chordtetra.py — 三角形を回る光の玉（chordtri）を、バネ（chordspring）と同じ要領で積んで三角錐にする
#   持ち主 12/21「三角形をバネの要領で三角錐（4面が三角形にしたやつ）にしたらおもろそう」
#   きまりは chordtri と同じ：15個の玉が 36秒で外から 6周 … 20周、三角形の上の角を通るたびに1音。そろう瞬間は動画の34秒（OFF=2）
#   足したのは高さだけ：輪（三角形）の高さを「正四面体になる高さ」にした。高さ＝√2 ×（いちばん外の半径 − その輪の半径）
#     → 外の三角形が底面、内へ行くほど高く小さくなり、横の3面も正三角形になる（4面とも正三角形）
#   カメラは chordspring と同じ：36秒で 上→横→上 と傾く。玉の動きそのものは変えない
#   12/21 持ち主「100個で」「ゆっくりで」→ NB=100 CYC=60 K0=1（外から 1周 … 100周、60秒でそろう）
#   12/21 持ち主「100個で」→ NB=100（外から 6周 … 105周）
#   python3 tools/chordtetra.py stills ／ all → output/chordtetra1_ja.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import chordtri as TR
import enaccent as EA

W, H, FPS = T.W, T.H, T.FPS
NB, CYC, OFF = TR.NB, TR.CYC, TR.OFF; DUR = CYC; NF = int(DUR * FPS)
CX, CY = 540.0, 1000.0; FOCAL = 2600.0; R0 = TR.RAD[0]
ZT = [math.sqrt(2) * (R0 - r) for r in TR.RAD]; ZM = math.sqrt(2) * R0 / 2   # 正四面体の高さ（底面＝0、頂点＝√2·R0）。まん中を原点に
ZS = [z - ZM for z in ZT]
def tilt(tv): return math.radians(90 - 82 * (1 - math.cos(2 * math.pi * tv / CYC)) / 2)   # 90°（真上）→ 8°（ほぼ真横）→ 90°
def proj(X, Y, Z, ph):
    up = Y * math.sin(ph) + Z * math.cos(ph); dep = Y * math.cos(ph) - Z * math.sin(ph); s = FOCAL / (FOCAL + dep)
    return CX + X * s, CY - up * s, dep, s
def p3(x, y, i, ph): return proj(x, -y, ZS[i], ph)                         # 三角形の上の角（y<0）を奥側に
BG0 = (TR.C.BG.copy() * .62).astype(np.float32)
def make_frame(fi):
    tv = fi / FPS; t = (tv + OFF) % CYC; ph = tilt(tv); buf = BG0.copy(); lm = np.zeros((H, W), np.uint8)
    for i in (range(NB) if not TR.BIG else range(0, NB, 5)):                     # 輪（三角形。100個のときは5本おき）
        pts = [p3(TR.RAD[i] * x, TR.RAD[i] * y, i, ph)[:2] for x, y in TR.V3]
        cv2.polylines(lm, [(np.array(pts) * 16).round().astype(np.int32)], True, 160, 2, cv2.LINE_AA, 4)
    a0 = [p3(0, -TR.RAD[i], i, ph)[:2] for i in range(NB)]                     # 上の角を結ぶ線
    cv2.polylines(lm, [(np.array(a0) * 16).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    mf = lm.astype(np.float32) / 255 * .22; buf[:] = buf * (1 - mf[..., None]) + np.array([.86, .72, .52], np.float32) * mf[..., None]
    P = []
    for i in range(NB):
        x, y = TR.tri(TR.LAPS[i] * t / CYC, TR.RAD[i]); P.append(p3(x, y, i, ph))
    sm = np.zeros((H, W), np.uint8); cv2.polylines(sm, [(np.array([p[:2] for p in P]) * 16).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    sf = sm.astype(np.float32) / 255 * .6; buf[:] = buf * (1 - sf[..., None]) + TR.LCOL * sf[..., None]
    for i in sorted(range(NB), key=lambda k: -P[k][2]):                        # 奥から順に
        e_ = t % (CYC / TR.LAPS[i]); x, y = P[i][:2]
        if e_ < .7: T.add_glow(buf, TR.GLF, a0[i][0], a0[i][1], TR.col(i), .34 * math.exp(-e_ / .2))
        T.add_glow(buf, TR.GLB, x, y, TR.col(i), .42 + .5 * math.exp(-e_ / .25)); T.blit(buf, TR.SPR[i], x, y)
    def draw(d):
        INK = (246, 238, 226, 255); left = CYC - t
        T.fit_text(d, (W / 2, 168), "三角形を積んだ三角錐でカノン進行を鳴らす", 60, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), "上から見て横から見る", 66, 980, INK)
        s = "そろった" if t < 1.3 else f"あと {math.ceil(left)}秒でそろう"
        d.text((W / 2, 350), s, font=T.fnt(46), fill=(255, 226, 150, 255) if t < 1.3 else (232, 224, 210, 255), anchor="mm")
        tc = (tv + OFF) % CYC; ce = tc % (CYC / 8)                                 # 英語のあしらい（12/22 全動画に）
        EA.draw(d, W, "PACHELBEL  CANON  IN  D", "WILL THEY ALL LINE UP AGAIN?", f"{NB} BALLS  /  {TR.K0} TO {TR.K0 + NB - 1} LAPS  /  {CYC:g} SEC",
                prog=tc / CYC if tc > 1.3 else 1.0, chord_pulse=math.exp(-ce / .35), jolt=tc, ymid=420, ybot=1712)
        T.fit_text(d, (W / 2, 1790), f"外から {TR.K0}周 … {TR.K0 + NB - 1}周。4つの面がどれも正三角形になる高さに積んである", 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordtetra" + (str(NB) if TR.BIG else "") + ("_slow" if CYC != 36 else ""); os.makedirs(BD, exist_ok=True)
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.5 / DUR, .22, .39, .5, .67, (CYC - 1.7) / DUR))); sys.exit()
    out = f"output/chordtetra{NB if TR.BIG else 1}{'_slow' if CYC != 36 else ''}_ja.mp4"; TR.audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
