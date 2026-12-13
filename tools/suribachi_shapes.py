"""suribachi_shapes.py — すり鉢の長尺：同じ玉と溝のまま、形が少しずつ移り変わる（文字なし・ループ）
12/13 持ち主「すり鉢の最後のフォーマットでいろんな形になる長尺作りたい」「文字無しで -14 何ちゃらとかは入れていいのでは。何に見えるはいらない。後もっとゆっくり」
  形：転がる円1つ → 円3つ → 花びら3枚 → 5枚 → 7枚 → 円1つ（1周 320秒）。どれも玉がぶつからない形だけ。
  形の移り変わり：出だしのずれをなめらかに変えると、途中でまん中を同時に通る玉が出てぶつかる（計算で確認）→
    ショートと同じく、玉を1個ずつ取り出して空にし、次の形のずれで1個ずつ入れ直す（8秒で出して、8秒で入れる）。
  1周を書き出して、つなぎ目なしで並べて長尺にする（tile）。
  python3 tools/suribachi_shapes.py check|stills|cycle|long [回数]
"""
import os, sys, math, subprocess
os.environ.setdefault("STYLE", "stone"); os.environ.setdefault("REAL", "1"); os.environ.setdefault("MANY", "36")
os.environ.setdefault("PER", "8"); os.environ.setdefault("BALL", "7"); os.environ.setdefault("ROUTE", "1"); os.environ.setdefault("LINE", "0")
os.environ["NOTEXT"] = "1"; os.environ["NOFADE"] = "1"
sys.path.insert(0, os.path.dirname(__file__)); sys.argv = sys.argv[:1] + ["x"] + sys.argv[1:]
import numpy as np
import suribachi as S
CMD = sys.argv[2] if len(sys.argv) > 2 else "check"
A, OM, PER = S.A, S.OM, S.PER
# 形ごとに玉の数を変える（取り出して空にしてから入れ直すので、数が変わってもよい）。どれも玉どうしが 15px 以上はなれる組み合わせだけ（計算で確認）
#   転がる円 36個 / 円3つ 36個 / 花びら3枚・5枚・7枚 32個。円2つ・4つは、まん中を2つずつ同時に通ってぶつかるので使わない
SHAPES = [(36, 1, 1), (36, 1, 3), (32, 3, 1), (32, 5, 1), (32, 7, 1)]   # (玉の数, 花びらの数 K, 円の数 G)
N = max(s_[0] for s_ in SHAPES); assert S.N == N
HOLD, TR = 6 * PER, 2 * PER; STAGE = HOLD + TR; CYC = STAGE * len(SHAPES)   # 1形 64秒、1周 320秒（和音8つ×8秒の倍数なので、音もつなぎ目なし）
THS = [np.array([i * math.pi / n for i in range(n)] + [0.0] * (N - n)) for n, k, g in SHAPES]
PHS = [np.array([k * THS[j][b] + 2 * math.pi * (b % g) / g for b in range(N)]) for j, (n, k, g) in enumerate(SHAPES)]
ORD = [{b: q for q, b in enumerate(S._spread(n))} for n, k, g in SHAPES]
def stage(t):
    """いま鉢に入っている形の番号（入れ替えの途中で空になった所から、次の形）"""
    t = t % CYC; i = int(t // STAGE); return i if t - i * STAGE < HOLD + TR / 2 else (i + 1) % len(SHAPES)
def ph(t): return PHS[stage(t)]
def th(t): return THS[stage(t)]
def present(b, t):
    j = stage(t); n = SHAPES[j][0]
    if b >= n: return 0.0
    t = t % CYC; i = int(t // STAGE); u = t - i * STAGE
    if u < HOLD: return 1.0
    half = TR / 2; step = (half - .8) / n
    if u < HOLD + half: t0 = HOLD + (n - 1 - ORD[j][b]) * step; return 1 - S.T.sstep(t0, t0 + .35, u)   # あとから入れた玉から取り出す
    t0 = HOLD + half + ORD[j][b] * step; return S.T.sstep(t0, t0 + .35, u)
def pos(b, t):
    T_ = th(t); u = A * math.cos(OM * t - ph(t)[b]); return S.proj(u * math.cos(T_[b]), u * math.sin(T_[b]))
S.pos = pos; S.present = present
def events():
    """まん中を通る時刻：cos(OM·t − ph) の符号が変わる所（1/600秒ごとに調べて、間を直線で求める）"""
    ts = np.arange(0, CYC + 1e-9, 1 / 600); P = np.array([ph(t) for t in ts]); c = np.cos(OM * ts[:, None] - P)
    ev = []
    for b in range(N):
        z = np.where(np.sign(c[:-1, b]) != np.sign(c[1:, b]))[0]
        for i in z:
            if present(b, ts[i]) > .5: ev.append((float(ts[i] + (ts[i + 1] - ts[i]) * c[i, b] / (c[i, b] - c[i + 1, b])), b))
    return sorted(ev)
EV = events(); S.EV = [(t - CYC, b) for t, b in EV] + EV; S.TE = np.array([e[0] for e in S.EV])   # 前の周の分も入れて、頭の光り方もつながるように
if CMD == "check":
    best = 1e9; worst_t = 0
    for t in np.arange(0, CYC, .05):
        T_ = th(t); u = A * np.cos(OM * t - ph(t)); x = u * np.cos(T_); y = u * np.sin(T_); on = np.array([present(b, t) > .02 for b in range(N)])
        if on.sum() < 2: continue
        x, y = x[on], y[on]; d = np.hypot(x[:, None] - x[None], y[:, None] - y[None]); d[np.diag_indices(len(x))] = 1e9
        if d.min() < best: best, worst_t = d.min(), t
    print("1周", CYC, "秒 / 音", len(EV), "/ 玉どうしのいちばん近い距離", round(best, 1), "px（", round(worst_t, 1), "秒）/ 玉の直径", 2 * S.RB); sys.exit()
FR = int(CYC * S.FPS)
def frame(i):
    S.TH = list(th(i / S.FPS)); return S.make_frame(i)   # 溝の向きも、いまの形のものに
if CMD == "stills":
    print(S.T.stills(FR, frame, "build_suribachi/shapes", at=[(k * STAGE + HOLD / 2) / CYC for k in range(len(SHAPES))] + [(k * STAGE + HOLD + TR / 2) / CYC for k in (0, 3)])); sys.exit()
def audio(path, lufs):
    import pleasant as P, wave
    st = np.zeros((int(P.SR * (CYC + 3)), 2))
    for n, (t, b) in enumerate(EV):                                  # 鳴った順に、いまの和音の音を1段ずつ上がる（上まで行ったら下へ）
        tt = S.K.canon_tones(S.K.CANON[int(t // PER) % 8], 55, 96) if hasattr(S, "K") else None
        m = tt[n % len(tt)]
        y = P.tone(m, "marimba", .55); pan = .5 + .38 * math.cos(OM * t - ph(t)[b]) * math.cos(th(t)[b])
        j = int(t * P.SR); k = min(len(st), j + len(y)); st[j:k, 0] += y[:k - j] * math.sqrt(1 - pan); st[j:k, 1] += y[:k - j] * math.sqrt(pan)
    n = int(CYC * P.SR); tail = st[n:]; st = st[:n].copy(); st[:len(tail)] += tail     # 最後の響きを頭に重ねて、つなぎ目で切れないように
    st = P.loud(st, lufs)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(P.SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
if CMD == "cycle":
    os.makedirs("build_suribachi", exist_ok=True); audio("build_suribachi/shapes.wav", float(os.environ.get("LUFS", "-16")))
    S.T.encode(FR, frame, "build_suribachi/shapes.wav", "output/suribachi_shapes_cycle.mp4"); print("output/suribachi_shapes_cycle.mp4")
if CMD == "long":
    k = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    with open("build_suribachi/shapes_list.txt", "w") as f: f.write("".join("file '../output/suribachi_shapes_cycle.mp4'\n" for _ in range(k)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "build_suribachi/shapes_list.txt", "-c", "copy", "-movflags", "+faststart", "output/suribachi_shapes_long.mp4"], check=True); print("output/suribachi_shapes_long.mp4")
