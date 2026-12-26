# chordtilt.py — 回る光の玉（chordorbit）の俯瞰の輪を、そのままじょじょに傾ける（持ち主 12/20「俯瞰の円をそのままじょじょに回転させるいめーじ」「球にはならんかも」）
#   きまりは chordorbit と同じ：15個の玉が36秒で外から 6周 … 20周。上の点を通るたびに1音
#   足したのは輪の向きだけ：どの輪も、上の点と下の点を通る縦の軸のまわりに傾く。傾きは内側の輪ほど大きく、36秒で 0 → 最大 → 0（なめらかに）
#   軸が上の点を通るので、上の点は動かない。だから36秒で全部が上の点にそろうのは同じ。そろう瞬間は輪も平らにもどる
#   python3 tools/chordtilt.py stills ／ all → output/chordtilt1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import chordorbit as O
import chordtri as TR

W, H, FPS = T.W, T.H, T.FPS
NB, CYC = O.NB, O.CYC; OFF = TR.OFF; DUR = CYC; NF = int(DUR * FPS)
CX, CY = 540.0, 990.0; FOCAL = 2400.0
FULL = os.environ.get("FULL", "1") == "1"   # 12/20 持ち主「もっとちゃんと360回転網羅したい」
TMAX = [math.radians(165 * i / (NB - 1)) for i in range(NB)]             # 外の輪は傾かない。内ほど大きく
SPIN = os.environ.get("SPIN") == "1"      # 12/26 コメント「わの回転が玉と同じように回転して最後に揃うようにして」：輪 i も玉 i と同じ回数（6〜20回）だけ縦の軸で回る。玉は球の上に8の字（ヴィヴィアーニの曲線）を描く
if SPIN: PH = math.radians(float(os.environ.get("PHD", "70")))
def th(i, t): return O.ang(i, t) if SPIN else 2 * math.pi * (t / CYC + i / NB) if FULL else TMAX[i] * math.sin(math.pi * t / CYC) ** 2   # FULL：どの輪も36秒で360°を1回転。始まりの向きを 360/15° ずつずらし、いつでも全方向を網羅する
NOLINE = os.environ.get("NOLINE") == "1"      # 12/26 持ち主「線なしでこれつくるか」：玉どうしをつなぐ線を消し、輪を玉と同じ色で見せる
PH = math.radians(58) if not SPIN else PH                                                    # 斜め上から見る（真上だと傾きが「つぶれ」に見えるため）
def bp(i, a, t):
    r = O.RAD[i]; x, y = r * math.sin(a), r * math.cos(a); q = th(i, t); X, Z = x * math.cos(q), x * math.sin(q)
    up = y * math.sin(PH) + Z * math.cos(PH); dep = y * math.cos(PH) - Z * math.sin(PH); s = FOCAL / (FOCAL + dep)
    return CX + X * s, CY - up * s, dep
BG = (O.C.BG.copy() * .62).astype(np.float32)
def make_frame(fi):
    t = (fi / FPS + OFF) % CYC; buf = BG.copy(); P = [bp(i, O.ang(i, t), t) for i in range(NB)]
    back = np.zeros((H, W), np.uint8); front = np.zeros((H, W), np.uint8); A = np.linspace(0, 2 * math.pi, 121)
    rg = np.zeros((H, W, 3), np.uint8) if NOLINE else None; seg = []
    for i in range(NB):
        Q = [bp(i, a, t) for a in A]
        if NOLINE:
            c = np.array(O.col(i), float); c = c / c.max() * 255; e_ = t % (CYC / O.LAPS[i]); g = 1 + .7 * math.exp(-e_ / .3)
            for k in range(len(Q) - 1): seg.append(((Q[k][2] + Q[k + 1][2]) / 2, Q[k], Q[k + 1], c * min(1.6, g)))
            continue
        for k in range(len(Q) - 1):
            m = back if Q[k][2] + Q[k + 1][2] > 0 else front
            cv2.line(m, (int(Q[k][0] * 16), int(Q[k][1] * 16)), (int(Q[k + 1][0] * 16), int(Q[k + 1][1] * 16)), 255, 2, cv2.LINE_AA, 4)
    if SPIN:      # 玉の通った跡：半周ぶん、うしろほど薄く
        tr = np.zeros((H, W, 3), np.float32)
        for i in range(NB):
            n = 26; dt = CYC / O.LAPS[i] * .5 / n; Q = [bp(i, O.ang(i, t - k * dt), t - k * dt) for k in range(n + 1)]; c = np.array(O.col(i), np.float32); c = c / max(1, c.max())
            for k in range(n): cv2.line(tr, (int(Q[k][0] * 16), int(Q[k][1] * 16)), (int(Q[k + 1][0] * 16), int(Q[k + 1][1] * 16)), [float(v) for v in c * (.42 if NB < 30 else .26) * (1 - k / n) ** 1.5], 3 if NB < 30 else 2, cv2.LINE_AA, 4)
        buf[:] = np.maximum(buf, buf * .5 + tr)
    tp = bp(0, 0, t); cv2.line(front, (int(CX * 16), int(CY * 16)), (int(tp[0] * 16), int((tp[1] - 30) * 16)), 255, 2, cv2.LINE_AA, 4)
    mf = (back.astype(np.float32) / 255 * .10 + front.astype(np.float32) / 255 * .22) * (1 if NB < 30 else .62)
    buf[:] = buf * (1 - mf[..., None]) + np.array([.86, .72, .52], np.float32) * mf[..., None]
    for d_, q0, q1, c in sorted(seg, key=lambda v: -v[0]):      # 奥から順に。手前ほど明るく、なめらかに
        cv2.line(rg, (int(q0[0] * 16), int(q0[1] * 16)), (int(q1[0] * 16), int(q1[1] * 16)), [float(v) for v in c * (.34 - .20 * max(-1, min(1, d_ / 300)))], 2, cv2.LINE_AA, 4)
    if NOLINE: buf[:] = np.maximum(buf, rg.astype(np.float32) / 255 * .85)
    sm = np.zeros((H, W), np.uint8); (NOLINE and os.environ.get("LINE") != "1") or cv2.polylines(sm, [np.array([p[:2] for p in P], np.float64).__mul__(16).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
    sf = sm.astype(np.float32) / 255 * .5; buf[:] = buf * (1 - sf[..., None]) + O.LCOL * sf[..., None]
    for i in sorted(range(NB), key=lambda k: -P[k][2]):                         # 奥から順に
        e_ = t % (CYC / O.LAPS[i]); x, y, dep = P[i]; dim = .55 if dep > 0 else 1.0
        if e_ < .7: m0 = bp(i, 0, t); T.add_glow(buf, O.GLF, m0[0], m0[1], O.col(i), (.07 if NOLINE else .18 if SPIN else .34) * math.exp(-e_ / .2))
        T.add_glow(buf, O.GLB, x, y, O.col(i), (.42 + .5 * math.exp(-e_ / .25)) * dim * (.36 if NOLINE else .6 if SPIN else 1)); T.blit(buf, O.SPR[i], x, y)
    def draw(d):
        INK = (246, 238, 226, 255); left = CYC - t
        if SPIN:
            import enaccent as EA
            T.fit_text(d, (W / 2, 140), "コメントでもらったお題" + (f"を{NB}個でやってみた" if NB != 15 else ""), 38, 980, (214, 200, 180, 255)); T.fit_text(d, (W / 2, 204), "わの回転が玉と同じように回転して最後に揃うようにして", 46, 980, (255, 214, 128, 255)); T.fit_text(d, (W / 2, 292), f"{CYC:g}秒後に全部そろう", 66, 980, INK)
            s = "そろった" if t < 1.3 else f"あと {math.ceil(left)}秒でそろう"; d.text((W / 2, 384), s, font=T.fnt(44), fill=(255, 226, 150, 255) if t < 1.3 else (232, 224, 210, 255), anchor="mm")
            T.fit_text(d, (W / 2, 1600), f"玉も輪も外は{O.K0}回まわって内は{O.K0 + NB - 1}回まわる", 40, 980, (214, 200, 180, 255)); EA.draw(d, W, top="ORBITS THAT SPIN", bottom=None, jolt=None, ytop=1668); return
        T.fit_text(d, (W / 2, 168), T.tr(("光の玉の輪をゆっくり1回転させてカノン進行を鳴らす" if FULL else "光の玉の輪をゆっくり傾けてカノン進行を鳴らす"), "Pachelbel's Canon on tilting orbits"), 60, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr(f"{CYC:g}秒後に全部そろう", f"They all align in {CYC:g} seconds"), 66, 980, INK)
        s = T.tr("そろった", "Aligned") if t < 1.3 else T.tr(f"あと {math.ceil(left)}秒でそろう", f"Aligning in {math.ceil(left)}s")
        d.text((W / 2, 350), s, font=T.fnt(46), fill=(255, 226, 150, 255) if t < 1.3 else (232, 224, 210, 255), anchor="mm")
        names = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
        d.text((W / 2, 1560), T.tr(f"いま {names[TR.chord_at(t)]} の和音が鳴っている", f"Now: {names[TR.chord_at(t)]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        T.fit_text(d, (W / 2, 1790), T.tr(f"外の玉は {O.K0}周して内の玉は {O.K0 + NB - 1}周する。{CYC:g}秒でどの玉もちょうど元にもどる", f"{O.K0} to {O.K0 + NB - 1} laps in exactly {CYC:g} seconds"), 32, 980, (190, 178, 160, 255))
    return T.to_frame(buf, draw, grain=fi)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordtilt" + ("_spin" if SPIN else "_full" if FULL else ""); os.makedirs(BD, exist_ok=True)
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=((.1, 5, 10.7, 17, 26, 34.05) if SPIN else (.3, 10, 16, 22.4, 31, 34.3)) and tuple(v / DUR for v in ((.1, .13 * DUR, .3 * DUR, .47 * DUR, .72 * DUR, DUR - 1.95) if SPIN else (.3, 10, 16, 22.4, 31, 34.3))))); sys.exit()
    out = f"output/chordtilt{('_spin' + (str(NB) if NB != 15 else '')) if SPIN else '_full' if FULL else '1'}{'_noline' if NOLINE else ''}_{T.LANG}.mp4"; TR.audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
