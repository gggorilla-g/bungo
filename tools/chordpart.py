# chordpart.py — カノンボールの新作「惜しい、もうちょっと」（持ち主 12/16「カノンボールでなんか」→ 案「途中の一部だけそろう瞬間を見せる」に「ほい」）
#   chordwood1 と同じ10個（18秒に左から12〜21回はねる、同じ重力、木・竹・空洞の木の音、カノン進行）。変えるのは「途中のそろいを見せる」ことだけ
#   途中でそろうのは計算で決まる：時刻 18×a/b 秒には、回数が b の倍数の玉だけが同時に着地する
#     4.5秒＝4の倍数（12・16・20）3個 → 6秒＝3の倍数（12・15・18・21）4個 → 9秒＝偶数 5個 → 12秒 4個 → 13.5秒 3個 → 18秒 10個
#   そろった玉どうしを金の細い線で結ぶ。音はそのまま（そろった玉だけが同時に鳴るので、自然に和音になる）。足す音はない
#   動画は位相1.5秒から18秒ぶん（19.5秒＝1.5秒にもどる）。継ぎ目なしでループする。全部そろうのは動画の16.5秒め
#   python3 tools/chordpart.py stills ／ all → output/chordpart1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS = T.W, T.H, T.FPS
NB, CYC, PER, HT, G, XL, DX, PADY, RB = C.NB, C.CYC, C.PER, C.HT, C.G, C.XL, C.DX, C.PADY, C.RB
OFF = 1.5; DUR = CYC; NF = int(round(DUR * FPS)); CHL = CYC / 8
def syncs():
    """3個以上が同時に着地する時刻と、その玉（0..18秒）"""
    out = []
    for b in (4, 3, 2):
        for a in range(1, b):
            if math.gcd(a, b) != 1: continue
            out.append((CYC * a / b, [i for i in range(NB) if (12 + i) % b == 0], b))
    out.append((CYC, list(range(NB)), 1)); return sorted(out)
SY = syncs()
def ph(t): return (t + OFF) % CYC                                         # 動画の時刻 → 18秒の中の位置
def chord_at(tau): return int(math.floor(tau / CHL + 1e-6)) % 8
def ball(i, tau):
    P = PER[i]; e = tau % P
    if e > P - 1e-6: e = 0.0
    return .5 * G * e * (P - e), e
def last_sync(tau):
    """いちばん近い過去のそろい（経過時間つき）。18秒のそろいは0秒にもある"""
    best = None
    for (ts, mem, b) in SY:
        for tt in (ts, ts - CYC):
            dt = tau - tt
            if 0 <= dt < 2.2 and (best is None or dt < best[0]): best = (dt, mem, b)
    return best
WHY = {4: ("12・16・20回の玉", "the 12, 16, 20 balls"), 3: ("12・15・18・21回の玉", "the 12, 15, 18, 21 balls"), 2: ("回数が偶数の玉", "the even-count balls"), 1: ("どの玉も、18秒でちょうど整数回はねるから", "every ball bounces a whole number of times in 18 s")}
def make_frame(fi):
    t = fi / FPS; tau = ph(t); buf = C.BG.copy(); ST = [ball(i, tau) for i in range(NB)]; X = [XL + (i + .5) * DX for i in range(NB)]
    for i in range(NB):
        pl = C.PILLAR[i]; T.paste(buf, pl, int(X[i] - pl.shape[1] / 2), int(PADY - pl.shape[0]), .26)
    dips = [6 * math.exp(-e / .07) * math.sin(math.pi * min(1, e / .14)) if e < .4 else 0.0 for (y, e) in ST]
    y0 = int(PADY - C.HMAX - 90); lm = np.zeros((PADY + 30 - y0, W), np.uint8)
    pts = np.array([[X[i] * 16, (PADY + dips[i] - ST[i][0] - RB - y0) * 16] for i in range(NB)], np.float64).round().astype(np.int32)
    cv2.polylines(lm, [pts], False, 255, 3, cv2.LINE_AA, 4); lf = lm.astype(np.float32) / 255; lg = cv2.GaussianBlur(lf, (0, 0), 7)
    reg = buf[y0:PADY + 30]; reg[:] = 1 - (1 - reg) * (1 - (lg * .34)[..., None] * C.LCOL); reg[:] = reg * (1 - (lf * .82)[..., None]) + C.LCOL * (lf * .82)[..., None]
    ls = last_sync(tau)
    if ls:                                                                # そろった玉どうしを金の線で結ぶ（そろった瞬間から、ゆっくり消える）
        dt, mem, b = ls; al = math.exp(-dt / .9) * min(1, dt / .05 + .3)
        gm = np.zeros((PADY + 30 - y0, W), np.uint8)
        gp = np.array([[X[i] * 16, (PADY + dips[i] - ST[i][0] - RB - y0) * 16] for i in mem], np.float64).round().astype(np.int32)
        cv2.polylines(gm, [gp], False, 255, 4, cv2.LINE_AA, 4); gf = gm.astype(np.float32) / 255; gg = cv2.GaussianBlur(gf, (0, 0), 9)
        GC = np.array([1.0, .82, .45], np.float32); reg[:] = 1 - (1 - reg) * (1 - (gg * .5 * al)[..., None] * GC); reg[:] = reg * (1 - (gf * .9 * al)[..., None]) + GC * (gf * .9 * al)[..., None]
        for i in mem: T.add_glow(buf, C.GL, X[i], PADY + 6, (255, 210, 120), .22 * al)
    for i in range(NB):
        y, e = ST[i]; x = X[i]; dip = dips[i]
        if e < .6: T.add_glow(buf, C.GL, x, PADY + 6 + dip, C.col(i), .30 * math.exp(-e / .16))
        T.paste(buf, C.PAD[i], int(x - C.PAD[i].shape[1] / 2), int(PADY + dip))
        k = 1 - .16 * math.exp(-e / .045) if e < .25 else 1.0; sp = C.SPR[i] if k > .995 else C.squash(C.SPR[i], k)
        T.add_glow(buf, C.GLS, x, PADY + dip - y - RB, C.col(i), .10); T.blit(buf, sp, x, PADY + dip - y - sp.shape[0] / 2 + 4)
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("カノン進行のボール10個", "Ten Pachelbel's Canon balls"), 66, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("全部そろうまで、何回惜しい？", "How many near misses before all ten?"), 66, 980, INK)
        n = sum(1 for (ts, m, b) in SY if ts <= tau + 1e-6 and b != 1) if tau >= OFF else 5
        d.text((W / 2, 344), T.tr(f"途中でそろった回数 {n}", f"Partial lineups {n}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        for i in range(NB): d.text((X[i], PADY + 80), str(12 + i), font=C.f_note, fill=(236, 226, 210, 255), anchor="mm")
        d.text((W / 2, PADY + 150), T.tr("18秒ではねる回数", "bounces in 18 s"), font=T.fnt(34, False), fill=(200, 188, 170, 255), anchor="mm")
        if ls and ls[0] < 1.6:
            dt, mem, b = ls; a = int(255 * min(1, dt / .12) * min(1, (1.6 - dt) / .3))
            big = T.tr(f"{len(mem)}個、そろった", f"{len(mem)} line up") if b != 1 else T.tr("10個、全部そろった", "All ten, together")
            T.fit_text(d, (W / 2, 1640), big, 58, 980, (255, 226, 150, a))
            T.fit_text(d, (W / 2, 1716), T.tr(f"{WHY[b][0]}" + (f"（{b}の倍数）" if b > 2 else ""), WHY[b][1]), 36, 980, (230, 214, 186, a), bold=False)
        else:
            T.fit_text(d, (W / 2, 1640), T.tr("まだ、そろわない", "Not yet"), 50, 980, (200, 186, 164, 200))
        T.fit_text(d, (W / 2, 1800), T.tr("18秒ちょうどで、全部がまた同時に着地する", "In exactly 18 s, all ten land together again"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
def audio(path):
    a = T.Audio(DUR + 3, mat="wood", max_same=10, window=.012)
    for i in range(NB):
        P = PER[i]; m = 0
        while m * P < OFF + CYC - 1e-6:
            tau = m * P
            if tau >= OFF - 1e-6: a.note(tau - OFF, C.tones(chord_at(tau))[i], vel=.62 + .25 * (1 - i / NB), pan=.15 + .7 * i / (NB - 1), mat=C.MATS3[i % 3])
            m += 1
    for i in range(NB): a.note(CYC - OFF, C.tones(0)[i], vel=.62 + .25 * (1 - i / NB), pan=.15 + .7 * i / (NB - 1), mat=C.MATS3[i % 3])   # 18秒のそろい（位相0＝18）
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; pad = K.pad(ch, CHL, 2 * CYC + 3, .035); s0 = int(OFF * T.SR)
    under = pad[s0: s0 + int((DUR + 3) * T.SR)]
    a.write(path, room=(.14, 1.1), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_chordpart", exist_ok=True)
    print("そろい", [(round(ts, 2), len(m)) for ts, m, b in SY])
    if cmd == "stills": print(T.stills(NF, make_frame, "build_chordpart/s", at=(.5 / DUR, 3.1 / DUR, 4.6 / DUR, 7.6 / DUR, 16.6 / DUR, 17.3 / DUR))); sys.exit()
    out = f"output/chordpart1_{T.LANG}.mp4"; audio("build_chordpart/a.wav"); T.encode(NF, make_frame, "build_chordpart/a.wav", out); print(out)
