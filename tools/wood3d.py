# wood3d.py — 「カノン進行を落ちるボールで鳴らすと？」（chordwood1、172万回）を3Dの世界で作り直す（12/26 持ち主「ヒット作を3Dの世界観で再現」「音も原本再現」）
#   決まりと音は chordwood と同じ：10個のボールが18秒に 12,13…21 回はねる。高さは周期の2乗に比例。音の高さ・音色（木・竹・空洞）・強さ・下に敷く和音も同じ関数で作る
#   変えた所：板は回る木の筒に付いている。筒は18秒で1回転。i 番目の列には 12+i 枚が等間隔。1枚は1回転に1度だけ叩かれるので、音の高さは板が持つ（原本は時刻で和音を切り替えていた）
#   python3 tools/wood3d.py check|audio|stills t,t|part a b out
import os, sys, math, subprocess, functools, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import orch as M
from orch import O, geneva9, chain, WAL, BRS, GOLD, COP, BLK, IVO, W, H, FPS, FL, B, lit, glow, dip
import chordwood as C, trendkit as T, kalimba as K
from dome import MPL, PAD, POR
TAU = 2 * math.pi; V3 = lambda *a: np.array(a, float); Y3 = V3(0, 1, 0); X3 = V3(1, 0, 0); NB = int(os.environ.get("NBALL", "10")); BD = "build_wood3d" + ("" if NB == 10 else str(NB)); os.makedirs(BD, exist_ok=True)
CYC = 18.0; NF = int(FPS * CYC); PER = [CYC / (12 + i) for i in range(NB)]; DX = 6.4 / NB; RB = .170 if NB == 10 else .058;      # NBALL=40：12/26「板ボールを40個にしたら？」（_kGCIFYJ2aI、23万回）の木の世界版。左から 12〜51 回、板1,260枚
RD = 1.62; TH = .055      # 列の幅、玉、筒の半径（板の面まで）、板の厚みの半分
HMAX = .64 * 760 / 93.6; HT = [HMAX * (p / PER[0]) ** 2 for p in PER]; G = 8 * HMAX / PER[0] ** 2; START = .72      # そろって鳴った0.72秒後（最初の落ちる途中）から始める（12/26 持ち主：YouTubeのループのカクつきは避けられないので、そろう瞬間の前でなく後に置く）
xs = lambda i: (i - (NB - 1) / 2) * DX
yb = lambda i, t: RD + RB + .5 * G * (t % PER[i]) * (PER[i] - t % PER[i])
note = lambda i, k: K.canon_tones(int(k * PER[i] / (CYC / 8) + 1e-6) % 8, 52, 110)[i * 10 // NB]
_n0 = note
def note(i, k):      # 40個版：12/26 持ち主「もっと心地よいほうが」→ 高い音は1オクターブ下げる（一番高い音が B5 まで）
    m = _n0(i, k)
    while NB != 10 and m > 83: m -= 12
    return m
lin = lambda c, g=.86: tuple((v / 255) ** 2.2 * .86 for v in c) + (g, 0)
COLS = [lin((236, 96, 110)), lin((238, 106, 104)), lin((240, 118, 96)), lin((242, 130, 88)), lin((244, 142, 80)), lin((245, 156, 76)), lin((246, 170, 74)), lin((246, 184, 76)), lin((244, 198, 82)), lin((242, 212, 92))]      # 原本の 桃→橙→黄
MATS = [(.24, .105, .042, .64, 0), (.42, .27, .115, .55, 0), (.13, .035, .018, .72, 0)]      # 木、竹、空洞のある木（原本の音色の並び）
CCOL = os.environ.get("CCOL", "1") == "1"      # 12/26 持ち主「和音ごとに下の板の色が変わるってのは」：筒の1周＝和音8つ。色を足すと「汚い」「今のブラウンの感じは残して」→ 和音ごとに木の種類（D 桜、A 楓、Bm 黒檀、F#m 紫檀、G 楢）
CHC = dict(D=(.24, .105, .042, .64, 0), A=(.50, .335, .165, .55, 0), Bm=(.050, .024, .014, .74, 0), Fm=(.125, .040, .020, .70, 0), G=(.36, .205, .085, .58, 0)); CHS = "D A Bm Fm G D G A".split()
pcol = lambda i, k: CHC[CHS[int(k * PER[i] / (CYC / 8) + 1e-6) % 8]] if CCOL else MATS[i % 3]
if NB != 10: COLS = [tuple(np.array(COLS[int(u)][:3]) * (1 - u % 1) + np.array(COLS[min(9, int(u) + 1)][:3]) * (u % 1)) + (.86, 0) for u in np.linspace(0, 9, NB)]
QS = 10 / NB      # 細かい部品の縮み
def machine(t, D):
    b = B(); b.m[0] = [*O.BG, 0, 0, 0, 0, 0]; hw = NB * DX / 2; w = TAU / CYC; yf = -RD - 1.05
    b.cyl(Y3 * (yf - .25), Y3 * yf, 7.2, IVO, rr=.08); b.end()
    # 筒（軸は横）、両はしの輪、受け
    b.cyl(-X3 * (hw + .04), X3 * (hw + .04), RD - .20, WAL, rr=.04); b.end()
    for s in (1, -1):
        b.cyl(X3 * s * (hw + .05), X3 * s * (hw + .20), RD + .02, GOLD, rr=.03); b.end(); b.rod(X3 * s * (hw + .1), X3 * s * (hw + .78), .11, BRS)
        for z in (.75, -.75): b.rod(X3 * s * (hw + .52), V3(s * (hw + .52), yf, z), .10, WAL)
        b.ball(X3 * s * (hw + .80), .16, GOLD); b.end()
        for k in range(12): a = w * t + TAU * k / 12; b.ball(V3(s * (hw + .20), (RD - .28) * math.cos(a), -(RD - .28) * math.sin(a)), .055, BRS)
        b.end()
    for i in range(NB + 1):      # 列の仕切り
        b.ring(X3 * (i - NB / 2) * DX, (1, 0, 0), RD - .20, .020 * max(.4, QS), BRS); (i % 4 == 0 or NB == 10) and b.end()
    # 板：i 列目に 12+i 枚。手前の面が上がってきて、てっぺんで叩かれる
    for i in range(NB):
        n = 12 + i
        for k in range(n):
            ph = w * (k * PER[i] - t); u = V3(0, math.cos(ph), math.sin(ph)); v = V3(0, -math.sin(ph), math.cos(ph)); e = (t - k * PER[i]) % CYC; m = note(i, k); L = (.285 - .0042 * (m - 52)) * QS; r = RD - TH - .9 * dip(e); c = X3 * xs(i) + u * r
            if NB != 10 and float(u @ VW(t)) < -.30: continue
            b.box(c, (max(.12 * QS, L) if NB == 10 else DX * .43, TH, min(.155, .40 * TAU * RD / n)), lit(pcol(i, k), e), (.8 if NB == 10 else .5) * glow(e), u=(1, 0, 0), v=tuple(u), r=.018 if NB == 10 else .008)
            for s in (1, -1) if NB == 10 else (): b.rod(X3 * (xs(i) + s * .07) + u * (RD - .24), X3 * (xs(i) + s * .07) + u * (r - TH), .020, BRS)
        b.end()
    # うしろの管（高さ ＝ はねる高さ。原本の柱）
    NP = os.environ.get('NOPIPE') == '1'      # 12/26 持ち主「後ろの筒とったイメージ」
    zb = -RD - .55; NP or b.box(V3(0, yf + .30, zb), (hw + .28, .30, .42), WAL, r=.05); b.end()
    for i in range(0 if NP else NB):
        top = RD + RB + HT[i]; b.cyl(V3(xs(i), yf + .55, zb), V3(xs(i), top, zb), .225 * QS * (1 if NB == 10 else 1.15), GOLD if i % 2 == 0 else BRS, rr=.03 * QS); b.cyl(V3(xs(i), top - .01, zb), V3(xs(i), top + .06, zb), .255 * QS * (1 if NB == 10 else 1.12), BRS, rr=.025 * QS); NB == 10 and b.box(V3(xs(i), RD + .30, zb + .205), (.085, .13, .05), BLK, r=.02); (NB == 10 or i % 5 == 4) and b.end()
    # 玉と、つなぐ糸
    P = [V3(xs(i), yb(i, t) - .9 * dip(t % PER[i]) * (t % PER[i] < .06), 0) for i in range(NB)]
    for p, q in zip(P, P[1:]): b.rod(p, q, .021 if NB == 10 else .012, BRS if NP else POR)
    b.end()
    for i, p in enumerate(P):
        b.ball(p, RB, COLS[i]); a = 1.1 * math.sin(TAU * (t / CYC * 2 + i / NB)); n = V3(math.cos(.5 + i) * .6, .5, .75 + .2 * math.sin(a)); n /= np.linalg.norm(n); b.ring(p, tuple(n), RB * .99, .009 if NB == 10 else .005, GOLD); (i % 4 == 3) and b.end()
    b.end(); return b
def VW(t): az, el = camera(t)[:2]; return V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))
def camera(t):   # ゆっくり1往復：正面 → 斜め上から板の並びをのぞく → 正面。そろう瞬間（0秒）は正面
    if os.environ.get('VIEW') == 'en': s = .5 - .5 * math.cos(TAU * t / CYC); return math.radians(18 - 36 * s), math.radians(24 - 9 * s), 26.6 - .4 * s, V3(.05 - .1 * s, 2.15 - .1 * s, 0)      # 英語版：右の斜め上から始めて左の低い所へ
    s = .5 - .5 * math.cos(TAU * t / CYC); q = math.sin(TAU * t / CYC); return math.radians(-5 + 33 * s), math.radians(9 + 17 * s), 26.5 - .6 * s, V3(.15 * s, 2.35 + (.1 if NB == 10 else .32) * s, 0)
M.TT, M.SLOW, M.NF = CYC, 1, NF; M.machine, M.camera = machine, camera; frame = M.frame
HIDB = float(os.environ.get("HIDB", "8"))      # 12/26 持ち主「高い音だけ強調しようかな徐々に」：つなぎ目からそろう瞬間まで、高い音ほど少しずつ大きく（一番高い音でHIDB は打つ強さの指定。20（約+5dB）は「やり過ぎた」。8 で約 +2dB）
def rise(t, m): q = 1.0 if t < START else (t - START) / (CYC - START); return 10 ** (HIDB * max(0, min(1, (m - 66) / 24)) ** .8 * q ** 1.3 / 40)
def audio(path):   # chordwood.audio と同じ作り。18秒の輪にして、余韻を頭へ重ねる
    PRE = 1.0; a = T.Audio(CYC + 4, mat="wood", max_same=NB, window=.012)      # 原本は6音までで、そろう瞬間に高い4音が消えて別の音に聞こえた（12/26 持ち主・視聴者「揃う時の音変えないで」）。10音とも普段と同じ音で同時に鳴らす
    for i in range(NB):
        for k in range(12 + i): a.note(PRE + k * PER[i], note(i, k), vel=(.62 + .25 * (1 - i / NB)) * (1 if NB == 10 else .42 * (PER[i] / PER[0]) ** .5) * rise(k * PER[i], note(i, k)), pan=.15 + .7 * i / (NB - 1), mat=C.MATS3[i % 3])
    under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON], CYC / 8, CYC + 3, .035 if NB == 10 else .045); under = np.concatenate([np.zeros(int(T.SR * PRE), np.float32), under])[: int(T.SR * (CYC + 4))]; a.write(path, room=(.14, 1.1) if NB == 10 else (.06, .5), under=under, target_rms=.15 if NB == 10 else .07)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close(); x = x[int(PRE * T.SR):]; N0 = int(CYC * T.SR);      # 先頭の丸め（0.05秒）が、そろう瞬間の立ち上がりにかからないように1秒前から作って切る
    tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]; x = np.roll(x, -int(START * T.SR), 0); 
    if NB != 10:      # 角を取る：4kHz から上をなだらかに落とす（輪のまま通す）。大きさは -16.5 LUFS
        from scipy.signal import butter, lfilter; import pleasant as P
        bl, al = butter(2, 4000 / (T.SR / 2)); x = lfilter(bl, al, np.concatenate([x, x]), axis=0)[len(x):]; x = P.loud(x.astype(np.float64), -16.5)
    x = x * (.85 / max(.85, float(np.abs(x).max())))
    w = wave.open(path.replace("a.wav", "b.wav"), "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
def check():
    ev = [(k * PER[i] + C.INTRO, i, note(i, k)) for i in range(NB) for k in range(12 + i)]; og = {(round(t, 4), i): C.tones(C.chord_at(t))[i] for t, i in C.EV if t < C.INTRO + CYC - 1e-4}; print("着地", len(ev), "原本と音の高さ・時刻が同じ", sum(og.get((round(t, 4), i)) == m for t, i, m in ev), "/", len(og))
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".3")); T_ = [float(q) for q in sys.argv[2].split(",")]; [os.remove(f"{BD}/{f}") for f in os.listdir(BD) if f.startswith("s") and f.endswith(".png")]; t0 = time.time()
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n:02d}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2), "部品", len(machine(0, 10).p))
    elif c == "audio": audio(f"{BD}/a.wav")
    elif c == "check": check()
    elif c == "part":
        z, st = (float(os.environ.get("Z", "1")), int(os.environ.get("ST", "1"))); w_, h_ = int(W * z), int(H * z); a, e = int(sys.argv[2]), int(sys.argv[3]); ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w_}x{h_}", "-r", str(FPS // st), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, e, st): ff.stdin.write(frame((fi + round(START * FPS)) % NF, w_, h_).tobytes())
        ff.stdin.close(); ff.wait()
