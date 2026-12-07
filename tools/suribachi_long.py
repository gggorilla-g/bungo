# suribachi_long.py — すり鉢の玉の睡眠用・作業用（横 1920×1080・30コマ）
#   持ち主 12/7「すり鉢睡眠用行きますか」「ショートよりゆっくりでいいかもですね」
#   ショート（suribachi.py）との違い：
#     ・1往復を 2.4秒 → 3.6秒（12/7 7.2秒は「ゆっくりしすぎてると加速度を感じないからダメ」）
#     ・12/7「増えていく感じはやっていい」：鉢ごとに、1個から1往復おきに玉を足して8個に → しばらくそのまま → 1個ずつ減らして1個に → 次の鉢へ
#     ・12/7「もっとよっていい」：鉢を大きく（ふちは画面の上で切れる）
#     ・鉢を4つの質感で順に替える（素焼き → ガラス → 真ちゅう → 黒い石）。替わり目は1往復かけて重ねて移す。音も鉢ごとに替える
#     ・音は、玉が底のまん中を通るたびに1音（ショートと同じしくみ）。和音は1往復ごとにカノン進行で進む
#     ・字は出だしの題だけ
#   絵は1往復ぶんで同じ形にもどるので、1往復のコマだけ描いて、つなげてくり返す
#   python3 tools/suribachi_long.py stills ／ test（約1.5分）／ all [分]（既定30分）→ output/suribachi_long_ja.mp4
import importlib.util, math, os, subprocess, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
T.W, T.H, T.FPS = 1920, 1080, 30                             # suribachi を読む前に横の大きさにする
W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
PER = 3.6; OM = 2 * math.pi / PER; NFC = int(round(PER * FPS))
STYLES = ["clay", "glass", "brass", "stone"]
BD = "build_suribachi_long"

def load(style):
    """suribachi.py を質感ごとに別々に読み、横の画面・ゆっくりの周期に合わせて作り直す"""
    os.environ["STYLE"] = style
    spec = importlib.util.spec_from_file_location("suri_" + style, os.path.join(os.path.dirname(os.path.abspath(__file__)), "suribachi.py"))
    S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
    S.CX, S.CY, S.RIM, S.A, S.DEP, S.RB = 960.0, 690.0, 620.0, 500.0, 210.0, 38
    S.PER, S.OM = PER, OM
    S.SPR = [T.sprite(S.COL[b], S.RB) for b in range(S.N)]; S.GL = T.glow(40)
    R = S.RB; S.SHD = np.zeros((R * 4, R * 4), np.float32); cv2.ellipse(S.SHD, (R * 2, R * 2), (R, int(R * .55)), 0, 0, 360, 1.0, -1); S.SHD = cv2.GaussianBlur(S.SHD, (0, 0), 6)
    S.BG = S.make_bg(); S.GBG = {}
    return S
def bg_with(S, balls):
    """溝は、いる玉のぶんだけ下地に焼きこむ（数ごとに1回だけ作る）"""
    key = tuple(sorted(balls))
    if key not in S.GBG:
        b = S.BG.copy()
        for k in key: S.groove(b, k, 1.0)
        S.GBG[key] = b
    return S.GBG[key]
SS = {}
def get(style):
    if style not in SS: SS[style] = load(style)
    return SS[style]

def last_cross(S, t, balls):
    """t より前で、いちばん最近まん中を通った (時刻, 玉)"""
    best = (-9.0, 0)
    for b in balls:
        k = math.floor((OM * t - S.TH[b] - math.pi / 2) / math.pi); tc = (k * math.pi + S.TH[b] + math.pi / 2) / OM
        if tc > best[0]: best = (tc, b)
    return best
def ball_last(S, b, t):
    k = math.floor((OM * t - S.TH[b] - math.pi / 2) / math.pi); return (k * math.pi + S.TH[b] + math.pi / 2) / OM

def balls_of(S, n): return list(S.ORDER[:n])
def scene(style, t, n, move=0):
    """0..1 の絵（文字なし）。玉 n 個。move=+1：この往復で n 個めが入る／-1：この往復で n 個めが出ていく"""
    S = get(style); full = balls_of(S, n); stay = balls_of(S, n - 1) if move else full
    al = {b: 1.0 for b in full}
    if move:
        mv = full[-1]; al[mv] = T.sstep(.3, 1.8, t) if move > 0 else 1 - T.sstep(.3, 1.8, t)
    buf = bg_with(S, stay).copy()
    if move:                                                    # 動く玉の溝は、玉といっしょに濃く・薄く
        m = np.zeros((H, W), np.uint8); pts = np.array([S.proj(u * math.cos(S.TH[mv]), u * math.sin(S.TH[mv])) for u in np.linspace(-S.RIM * .98, S.RIM * .98, 60)]) * 8
        cv2.polylines(m, [pts.round().astype(np.int32)], False, 255, 5, cv2.LINE_AA, 3); f = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.2) * al[mv]; buf *= (1 - .32 * f)[..., None]
    sounding = [b for b in full if al[b] > .05]
    tl, bl = last_cross(S, t, sounding); e0 = t - tl; mx, my = S.proj(0, 0)
    cv2.ellipse(buf, (int(mx), int(my)), (22, int(22 * S.SQ)), 0, 0, 360, (.86, .66, .44), -1, cv2.LINE_AA)
    cv2.ellipse(buf, (int(mx), int(my)), (22, int(22 * S.SQ)), 0, 0, 360, (.40, .26, .16), 2, cv2.LINE_AA)
    if e0 < .9:                                                # ショートより長く、やわらかく広がる
        c = np.array(S.COL[bl], np.float32) / 255; rr_ = 22 + 110 * e0; aa_ = (1 - e0 / .9) ** 2 * .40
        y0, y1, x0, x1 = int(my - 140), int(my + 140), int(mx - 160), int(mx + 160)
        ring = np.zeros((y1 - y0, x1 - x0), np.float32); cv2.ellipse(ring, (int(mx) - x0, int(my) - y0), (int(rr_), int(rr_ * S.SQ)), 0, 0, 360, 1.0, 3, cv2.LINE_AA)
        ring = cv2.GaussianBlur(ring, (0, 0), 2) * aa_; buf[y0:y1, x0:x1] = buf[y0:y1, x0:x1] * (1 - ring[..., None]) + c * ring[..., None]
        T.add_glow(buf, S.GL, mx, my, S.COL[bl], .55 * math.exp(-e0 / .2))
    for b in sorted(full, key=lambda b: S.pos(b, t)[1]):
        a = al[b]
        if a <= 0: continue
        x, y = S.pos(b, t); lift = (1 - a) * 300; sh = S.SHD * .55 * a; x0, y0 = int(x - S.RB * 2), int(y - S.RB * 2 + 12)
        buf[y0:y0 + sh.shape[0], x0:x0 + sh.shape[1]] *= (1 - sh)[..., None]
        e = t - ball_last(S, b, t)
        if e < .7: T.add_glow(buf, S.GL, x, y, S.COL[b], .35 * math.exp(-e / .22) * a)
        T.blit(buf, S.SPR[b], x, y - lift, al=a)
    return buf

def title_draw(a):
    def draw(d):
        if a <= 0: return
        T.fit_text(d, (W / 2, 78), "すり鉢の玉　まっすぐ往復するだけ", 46, 1400, (246, 238, 226, int(230 * a)))
    return draw

def clip_frame(kind, k):
    """kind = (st, n, move, title)：鉢 st・玉 n 個・move（+1 入る／-1 出る／0）・title（題をのせる往復の番号、なければ -1）
       ("x", st_a, st_b)：玉1個のまま、1往復かけて次の鉢へ重ねて移す"""
    t = k / FPS; draw = None
    if kind[0] == "x":
        a = T.sstep(0, PER, t); buf = scene(kind[1], t, 1) * (1 - a) + scene(kind[2], t, 1) * a
    else:
        st, n, mv, ti = kind; buf = scene(st, t, n, mv)
        if ti >= 0: tt = ti * PER + t; draw = title_draw(min(T.sstep(.5, 2.0, tt), 1 - T.sstep(10.5, 12.5, tt)))
    return T.to_frame(buf, draw, grain=k)

def render_clip(kind):
    name = "_".join(str(v) for v in kind); out = f"{BD}/{name}.mp4"
    if os.path.exists(out): return out
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-g", str(NFC), "-bf", "0", "-video_track_timescale", "15360", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    for k in range(NFC): p.stdin.write(np.ascontiguousarray(clip_frame(kind, k)).tobytes())
    p.stdin.close(); p.wait(); os.replace(out + ".tmp.mp4", out); print("clip", name, flush=True); return out

def sequence(hold, per_n=2, first=2):
    """鉢ごと：1個（first 往復）→ 1往復おきに1個ずつ足す（各 per_n 往復）→ 8個で hold 往復 → 1個ずつ減らす → 次の鉢へ"""
    seq = []
    for si, st in enumerate(STYLES):
        seq += [(st, 1, 0, -1)] * first
        for n in range(2, 9): seq += [(st, n, 1, -1)] + [(st, n, 0, -1)] * (per_n - 1)
        seq += [(st, 8, 0, -1)] * hold
        for n in range(8, 1, -1): seq += [(st, n, -1, -1)] + [(st, n - 1, 0, -1)] * (per_n - 1)
        if si < len(STYLES) - 1: seq.append(("x", st, STYLES[si + 1]))
    for i in range(min(len(seq), int(math.ceil(12.5 / PER)))): seq[i] = (seq[i][0], seq[i][1], seq[i][2], i)   # 題は約12秒
    return seq

def notes_in(kind):
    """この往復で鳴る玉と、その強さ（入る・出る玉は途中から・途中まで）"""
    if kind[0] == "x": return [("x", 0)]
    return kind[1], kind[2]

def audio(seq, wav):
    import kalimba as K, pleasant as P
    dur = len(seq) * PER; S0 = get("clay")
    wood = T.Audio(dur + 3, mat="wood", max_same=6, window=.012); mx = P.Mix(dur + 3)
    INST = {st: get(st).SK["inst"] for st in STYLES}
    for i, kd in enumerate(seq):
        t0 = i * PER; chord = i % 8; tt = K.canon_tones(chord, 55, 96)
        if kd[0] == "x": n, mv = 1, 0
        else: n, mv = kd[1], kd[2]
        full = list(S0.ORDER[:n])
        for b in full:
            for kk in range(4):
                lt = (kk * math.pi + S0.TH[b] + math.pi / 2) / OM; tc = t0 + lt
                if lt >= PER: continue
                st = kd[0] if kd[0] != "x" else (kd[1] if lt < PER / 2 else kd[2])
                g = 1.0
                if mv and b == full[-1]: g = T.sstep(.3, 1.8, lt) if mv > 0 else 1 - T.sstep(.3, 1.8, lt)
                if g < .05: continue
                m = tt[[0, 3, 1, 4, 2, 5, 6, 7][b] % len(tt)]; pan = .5 + .30 * math.cos(OM * tc - S0.TH[b]) * math.cos(S0.TH[b])
                fade = g * min(1.0, (tc + .01) / 3.0, (dur - tc) / 4.0)
                if INST[st]: mx.add(tc, m, INST[st], vel=.50 * fade, pan=pan, human=False)
                else: wood.note(tc, m, vel=.55 * fade, pan=pan, mat=("wood", "bamboo", "hollow")[b % 3])
    wood.write(f"{BD}/aw.wav", room=(.08, .9)); mx.write(f"{BD}/am.wav", reverb=.14, dur=dur + 3)
    def rd(p):
        with wave.open(p) as w: n = w.getnframes(); ch = w.getnchannels(); return np.frombuffer(w.readframes(n), np.int16).reshape(-1, ch).astype(np.float32) / 32768
    a, b = rd(f"{BD}/aw.wav"), rd(f"{BD}/am.wav"); n = int(dur * SR); a, b = a[:n], b[:n]
    a = np.pad(a, ((0, n - len(a)), (0, 0))); b = np.pad(b, ((0, n - len(b)), (0, 0)))
    def rms(x): return float(np.sqrt(np.mean(x[np.abs(x).sum(1) > 1e-4] ** 2)) + 1e-9)
    b *= rms(a) / rms(b)                                        # 木の音とほかの音の大きさをそろえる
    y = a + b; y *= .5 / max(1e-6, np.abs(y).max())
    with wave.open(wav, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())
    return wav

def build(seq, out):
    clips = [render_clip(kd) for kd in seq]
    with open(f"{BD}/list.txt", "w") as f:
        for c in clips: f.write(f"file '{os.path.abspath(c)}'\n")
    audio(seq, f"{BD}/a.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list.txt", "-i", f"{BD}/a.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-af", "loudnorm=I=-18:TP=-2:LRA=11", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(len(seq) * PER / 60, 1), "分")

# ---- 1つの鉢だけで1本（12/8 持ち主「すり鉢耐久行きますか マリンバならマリンバ、木なら木で一本作っていいです」）----
#   鉢は替えない。1個 → 1往復おきに足して8個 → しばらく8個 → 1個ずつ減らす、をくり返す
#   1回のくり返しを8往復の倍数にすると、和音（8往復で1周）もぴったりくり返すので、音は1回ぶんだけ作って並べる（1時間ぶんを一度に作るとメモリが足りない）
def sequence_one(style, cycles, hold, per_n=2, first=2):
    one = [(style, 1, 0, -1)] * first
    for n in range(2, 9): one += [(style, n, 1, -1)] + [(style, n, 0, -1)] * (per_n - 1)
    one += [(style, 8, 0, -1)] * hold
    for n in range(8, 1, -1): one += [(style, n, -1, -1)] + [(style, n - 1, 0, -1)] * (per_n - 1)
    assert len(one) % 8 == 0, len(one)
    seq = one * cycles
    for i in range(int(math.ceil(12.5 / PER))): seq[i] = (seq[i][0], seq[i][1], seq[i][2], i)
    return seq, len(one)

def audio_one(seq, clen, inst, wav):
    """1回ぶん（clen 往復）の音を作り、残響ごと重ねて並べる"""
    import kalimba as K, pleasant as P
    S0 = get(seq[0][0]); cd = clen * PER; mx = P.Mix(cd + 4); wood = None if inst else T.Audio(cd + 4, mat="wood", max_same=6, window=.012)
    for i in range(clen):
        kd = seq[i]; t0 = i * PER; tt = K.canon_tones(i % 8, 55, 96); n, mv = kd[1], kd[2]; full = list(S0.ORDER[:n])
        for b in full:
            for kk in range(4):
                lt = (kk * math.pi + S0.TH[b] + math.pi / 2) / OM; tc = t0 + lt
                if lt >= PER: continue
                g = 1.0
                if mv and b == full[-1]: g = T.sstep(.3, 1.8, lt) if mv > 0 else 1 - T.sstep(.3, 1.8, lt)
                if g < .05: continue
                m = tt[[0, 3, 1, 4, 2, 5, 6, 7][b] % len(tt)]; pan = .5 + .30 * math.cos(OM * tc - S0.TH[b]) * math.cos(S0.TH[b])
                if inst: mx.add(tc, m, inst, vel=.50 * g, pan=pan, human=False)
                else: wood.note(tc, m, vel=.55 * g, pan=pan, mat=("wood", "bamboo", "hollow")[b % 3])
    if inst: mx.write(f"{BD}/ac.wav", reverb=.14, dur=cd + 4)
    else: wood.write(f"{BD}/ac.wav", room=(.08, .9))
    with wave.open(f"{BD}/ac.wav") as w: c = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32) / 32768
    if c.shape[1] == 1: c = np.repeat(c, 2, 1)
    # 1回ぶんを、残響のしっぽを次の頭に足した「つなぎ目なしの1回」にして、それを並べて少しずつ書く（1時間ぶんを一度にメモリに置かない）
    cycles = len(seq) // clen; C = int(round(cd * SR)); loop = c[:C].copy(); loop[:len(c) - C] += c[C:]
    head = c[:C]; g = .5 / max(1e-6, np.abs(loop).max(), np.abs(head).max()); N = cycles * C; fi, fo = int(3 * SR), int(5 * SR)
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        for k in range(cycles):
            y = (head if k == 0 else loop) * g
            if k == 0: y = y.copy(); y[:fi] *= (np.arange(fi) / fi)[:, None]                     # 頭3秒はふわっと
            if k == cycles - 1: y = y.copy(); y[-fo:] *= (1 - np.arange(fo) / fo)[:, None]       # 終わり5秒もふわっと
            w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    return wav

def build_one(style, inst, cycles, hold, out):
    seq, clen = sequence_one(style, cycles, hold)
    clips = [render_clip(kd) for kd in seq]
    with open(f"{BD}/list.txt", "w") as f:
        for c in clips: f.write(f"file '{os.path.abspath(c)}'\n")
    audio_one(seq, clen, inst, f"{BD}/a.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list.txt", "-i", f"{BD}/a.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-af", "loudnorm=I=-18:TP=-2:LRA=11", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(len(seq) * PER / 60, 1), "分", "1回", round(clen * PER, 1), "秒")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs(BD, exist_ok=True)
    if cmd == "stills":
        from PIL import Image
        ks = [(("clay", 1, 0, 0), int(3 * FPS)), (("clay", 3, 1, -1), int(1.0 * FPS)), (("clay", 8, 0, -1), int(2.5 * FPS)), (("glass", 5, 0, -1), int(2.5 * FPS)), (("brass", 8, 0, -1), int(5 * FPS)), (("stone", 8, 0, -1), int(1 * FPS))]
        sh = Image.new("RGB", (960 * 3, 540 * 2))
        for j, (kd, k) in enumerate(ks): sh.paste(Image.fromarray(clip_frame(kd, k)).resize((960, 540)), ((j % 3) * 960, (j // 3) * 540))
        sh.save(f"{BD}/s_sheet.jpg", quality=85); print(f"{BD}/s_sheet.jpg"); sys.exit()
    if cmd == "test":
        STYLES[:] = ["clay", "glass"]; seq = sequence(1, 1, 1)[:-0 or None]
        seq = seq[:seq.index(("x", "clay", "glass")) + 3]; build(seq, "output/suribachi_long_test_ja.mp4"); sys.exit()
    if cmd == "one":                                            # python3 tools/suribachi_long.py one clay marimba 12 → 木のすり鉢・マリンバ・約63分
        st, inst, cyc = sys.argv[2], sys.argv[3], int(sys.argv[4]); STYLES[:] = [st]
        build_one(st, None if inst == "wood" else inst, cyc, 58, f"output/suribachi_long_{st}_{inst}_ja.mp4"); sys.exit()
    mins = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
    n_total = int(round(mins * 60 / PER)); base = len(sequence(0))
    build(sequence(max(4, (n_total - base) // 4)), "output/suribachi_long_ja.mp4")
