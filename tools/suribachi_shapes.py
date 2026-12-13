"""suribachi_shapes.py — すり鉢の長尺：同じ玉と溝のまま、形が少しずつ移り変わる（文字なし・ループ）
12/13 持ち主「すり鉢の最後のフォーマットでいろんな形になる長尺作りたい」「文字無しで -14 何ちゃらとかは入れていいのでは。何に見えるはいらない。後もっとゆっくり」
  形：転がる円1つ → 三角 → 星 → 円3つ → 四角 → 五角 → 六角 → 円1つ（1周 448秒）。星と四角は半往復ごとに一瞬そろう（玉は重なってよい）。
  形の移り変わり：出だしのずれをなめらかに変えると、途中でまん中を同時に通る玉が出てぶつかる（計算で確認）→
    ショートと同じく、玉を1個ずつ取り出して空にし、次の形のずれで1個ずつ入れ直す（8秒で出して、8秒で入れる）。
  1周を書き出して、つなぎ目なしで並べて長尺にする（tile）。
  python3 tools/suribachi_shapes.py check|stills|cycle|long [回数]
"""
import os, sys, math, subprocess
os.environ.setdefault("STYLE", "stone"); os.environ.setdefault("REAL", "1"); os.environ.setdefault("MANY", "41")
os.environ.setdefault("PER", "8"); os.environ.setdefault("BALL", "11"); os.environ.setdefault("GLOW", ".25"); os.environ.setdefault("GLOWN", "90"); os.environ.setdefault("ROUTE", "1"); os.environ.setdefault("LINE", "0")
os.environ["NOTEXT"] = "1"; os.environ["NOFADE"] = "1"
sys.path.insert(0, os.path.dirname(__file__)); sys.argv = sys.argv[:1] + ["x"] + sys.argv[1:]
import numpy as np
import suribachi as S
CMD = sys.argv[2] if len(sys.argv) > 2 else "check"
A, OM, PER = S.A, S.OM, S.PER
# 形ごとに玉の数を変える（取り出して空にしてから入れ直すので、数が変わってもよい）
#   roll：形を保ったまま回り続ける（転がる円・円3つ）。snap：半往復ごとに一瞬だけ形がそろう（星・四角）
#   12/13「ぶつかっていい。リズム的な面白さがあればいい」→ 星と四角を入れる。そろう形は、まん中を通る時刻が固まるので、音がかたまりで鳴る（リズムになる）
SHAPES = [("roll", 36, 1, 1), ("snap", 41, "tri"), ("snap", 41, "star"), ("roll", 36, 1, 3), ("snap", 41, "square"), ("snap", 41, "penta"), ("snap", 41, "hexa")]   # 12/13「多角形とかなんでもいい」
if os.environ.get("SHP"): SHAPES = eval(os.environ["SHP"])                       # 試し用：形の並びを差し替える
N = max(s_[1] for s_ in SHAPES); assert S.N == N, (S.N, N)
HOLD, TR = 4 * PER, 4 * PER; STAGE = HOLD + TR; CYC = STAGE * len(SHAPES)   # 形がそろう32秒＋入れ替え32秒（抜く16秒・入れる16秒）。1形 64秒、1周 448秒（和音8つ×8秒の倍数なので、音もつなぎ目なし）
def outline(kind):
    """形の頂点（A を 1、上向き）"""
    if kind == "star": return [((.96 if j % 2 == 0 else .40) * math.cos(math.pi / 2 + j * math.pi / 5), (.96 if j % 2 == 0 else .40) * math.sin(math.pi / 2 + j * math.pi / 5)) for j in range(10)]
    if kind == "square": return [(.96 * math.cos(math.pi / 4 + j * math.pi / 2), .96 * math.sin(math.pi / 4 + j * math.pi / 2)) for j in range(4)]
    k = {"tri": 3, "penta": 5, "hexa": 6}[kind]                       # 正多角形（頂点を上に）
    return [(.96 * math.cos(math.pi / 2 + j * 2 * math.pi / k), .96 * math.sin(math.pi / 2 + j * 2 * math.pi / k)) for j in range(k)]
def ray(pts, a):
    """中心から角度 a（画面で上向きの星になるよう y を反転）に伸ばした線が、輪郭とぶつかる距離"""
    dx, dy = math.cos(a), -math.sin(a); best = 1.0
    for j in range(len(pts)):
        (x1, y1), (x2, y2) = pts[j], pts[(j + 1) % len(pts)]; ex, ey = x2 - x1, y2 - y1; den = dx * ey - dy * ex
        if abs(den) < 1e-12: continue
        r = (x1 * ey - y1 * ex) / den; q = (x1 * dy - y1 * dx) / den
        if r > 0 and -1e-9 <= q <= 1 + 1e-9: best = r
    return best
THS, PHS = [], []
for sp in SHAPES:
    if sp[0] == "roll":
        _, n, k, g = sp; th_ = [i * math.pi / n for i in range(n)]; ph_ = [k * th_[b] + 2 * math.pi * (b % g) / g for b in range(n)]
    else:
        _, n, kind = sp; pts = outline(kind); th_ = [2 * math.pi * i / n for i in range(n)]   # n は奇数なので、溝は全部ちがう向き
        ph_ = [-math.acos(min(1, ray(pts, a))) for a in th_]                                  # 時刻 0（と半往復ごと）に輪郭の上に来る
    THS.append(np.array(th_ + [0.0] * (N - n))); PHS.append(np.array(ph_ + [0.0] * (N - n)))
ORD = [{b: q for q, b in enumerate(S._spread(sp[1]))} for sp in SHAPES]
def stage(t):
    """いま鉢に入っている形の番号（入れ替えの途中で空になった所から、次の形）"""
    t = t % CYC; i = int(t // STAGE); return i if t - i * STAGE < HOLD + TR / 2 else (i + 1) % len(SHAPES)
def ph(t): return PHS[stage(t)]
def th(t): return THS[stage(t)]
def present(b, t):
    j = stage(t); n = SHAPES[j][1]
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
    print(S.T.stills(FR, frame, "build_suribachi/shapes", at=[(k * STAGE + 24) / CYC for k in range(len(SHAPES))])); sys.exit()   # 円／星がそろう瞬間／その2秒後／円3つ／四角がそろう瞬間／2秒後
def audio(path, lufs):
    import pleasant as P, wave
    st = np.zeros((int(P.SR * (CYC + 3)), 2))
    for n, (t, b) in enumerate(EV):                                  # 鳴った順に、いまの和音の音を1段ずつ上がる（上まで行ったら下へ）
        tt = S.K.canon_tones(int(t // PER) % 8, 55, 96) if hasattr(S, "K") else None
        m = tt[n % len(tt)]
        same = sum(1 for (t2, _) in EV if abs(t2 - t) < .03)          # 同時に鳴る音（そろう形のとき）は、重なる数で割って大きくなりすぎないように
        y = P.tone(m, "marimba", .55) / math.sqrt(same); pan = .5 + .38 * math.cos(OM * t - ph(t)[b]) * math.cos(th(t)[b])
        j = int(t * P.SR); k = min(len(st), j + len(y)); st[j:k, 0] += y[:k - j] * math.sqrt(1 - pan); st[j:k, 1] += y[:k - j] * math.sqrt(pan)
    for c in range(int(CYC // PER)):                                 # 低音：カノンの根音（D A B F# G D G A）を和音の頭と半分の所で鳴らし、進行が聞こえるように
        r = S.K.CANON[c % 8][0]
        for h, v in ((0, .9), (PER / 2, .6)):
            y = P.tone(r, "bass", v) * .9; j = int((c * PER + h) * P.SR); k = min(len(st), j + len(y)); st[j:k] += y[:k - j, None] * .7
    n = int(CYC * P.SR); tail = st[n:]; st = st[:n].copy(); st[:len(tail)] += tail     # 最後の響きを頭に重ねて、つなぎ目で切れないように
    st = P.loud(st, lufs)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(P.SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
def spec():
    import re                                                        # 画面の音量表記は、できた音を測った値を入れる（決め打ちしない）
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", "build_suribachi/shapes.wav", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    lu = re.findall(r"I:\s+(-?[0-9.]+) LUFS", r)[-1]; pk = re.findall(r"Peak:\s+(-?[0-9.]+) dBFS", r)[-1]
    os.environ["SPEC"] = f"音量 {float(lu):.0f} LUFS ／ ピーク {float(pk):.1f} dB"; print(os.environ["SPEC"], flush=True)
NP = 16                                                              # 長いので16に分けて書く（1本ずつ残るので、止まっても続きから）
def part_path(j): return f"build_suribachi/shapes_part{j:02d}.mp4"
if CMD == "wav":
    os.makedirs("build_suribachi", exist_ok=True); audio("build_suribachi/shapes.wav", float(os.environ.get("LUFS", "-16"))); spec()
if CMD == "part":                                                    # part 開始 刻み：j = 開始, 開始+刻み, … の分を書く
    spec(); j0, st = int(sys.argv[3]), int(sys.argv[4])
    for j in range(j0, NP, st):
        if os.path.exists(part_path(j)): continue
        a, b = FR * j // NP, FR * (j + 1) // NP; tmp = part_path(j) + ".tmp.mp4"
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}", "-r", str(S.FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
        for i in range(a, b): p.stdin.write(np.ascontiguousarray(frame(i)).tobytes())
        p.stdin.close(); p.wait(); os.rename(tmp, part_path(j)); print("done", j, flush=True)
if CMD == "clip":                                                    # clip 開始秒 終わり秒：試し書き（音なし）
    a, b = int(float(sys.argv[3]) * S.FPS), int(float(sys.argv[4]) * S.FPS); out = os.environ.get("OUT", "build_suribachi/clip.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}", "-r", str(S.FPS), "-i", "-", "-vf", "scale=540:-2", "-c:v", "libx264", "-crf", "24", "-preset", "veryfast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(a, b): p.stdin.write(np.ascontiguousarray(frame(i)).tobytes())
    p.stdin.close(); p.wait(); print(out)
if CMD == "join":
    with open("build_suribachi/shapes_parts.txt", "w") as f: f.write("".join(f"file 'shapes_part{j:02d}.mp4'\n" for j in range(NP)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "build_suribachi/shapes_parts.txt", "-i", "build_suribachi/shapes.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", "output/suribachi_shapes_cycle.mp4"], check=True); print("output/suribachi_shapes_cycle.mp4")
if CMD == "cycle":
    os.makedirs("build_suribachi", exist_ok=True); audio("build_suribachi/shapes.wav", float(os.environ.get("LUFS", "-16")))
    import re                                                        # 画面の音量表記は、できた音を測った値を入れる（決め打ちしない）
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", "build_suribachi/shapes.wav", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    lu = re.findall(r"I:\s+(-?[0-9.]+) LUFS", r)[-1]; pk = re.findall(r"Peak:\s+(-?[0-9.]+) dBFS", r)[-1]
    os.environ["SPEC"] = f"音量 {float(lu):.0f} LUFS ／ ピーク {float(pk):.1f} dB"; print(os.environ["SPEC"])
    S.T.encode(FR, frame, "build_suribachi/shapes.wav", "output/suribachi_shapes_cycle.mp4"); print("output/suribachi_shapes_cycle.mp4")
if CMD == "long":
    k = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    with open("build_suribachi/shapes_list.txt", "w") as f: f.write("".join("file '../output/suribachi_shapes_cycle.mp4'\n" for _ in range(k)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "build_suribachi/shapes_list.txt", "-c", "copy", "-movflags", "+faststart", "output/suribachi_shapes_long.mp4"], check=True); print("output/suribachi_shapes_long.mp4")
