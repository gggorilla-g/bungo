# suribachi_long.py — すり鉢の玉の睡眠用・作業用（横 1920×1080・30コマ）
#   持ち主 12/7「すり鉢睡眠用行きますか」「ショートよりゆっくりでいいかもですね」
#   ショート（suribachi.py）との違い：
#     ・1往復を 2.4秒 → 7.2秒（3倍ゆっくり）。玉は最初から8個そろったまま、入れたり出したりしない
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
PER = 7.2; OM = 2 * math.pi / PER; NFC = int(round(PER * FPS))
STYLES = ["clay", "glass", "brass", "stone"]
BD = "build_suribachi_long"

def load(style):
    """suribachi.py を質感ごとに別々に読み、横の画面・ゆっくりの周期に合わせて作り直す"""
    os.environ["STYLE"] = style
    spec = importlib.util.spec_from_file_location("suri_" + style, os.path.join(os.path.dirname(os.path.abspath(__file__)), "suribachi.py"))
    S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
    S.CX, S.CY, S.RIM, S.A = 960.0, 670.0, 440.0, 354.0
    S.PER, S.OM = PER, OM
    S.present = lambda b, t: 1.0
    bg = S.make_bg()
    for b in range(S.N): S.groove(bg, b, 1.0)                  # 玉はずっと8個なので、溝は下地に焼きこむ
    S.BG = bg
    return S
SS = {}
def get(style):
    if style not in SS: SS[style] = load(style)
    return SS[style]

def last_cross(S, t):
    """t より前で、いちばん最近まん中を通った (時刻, 玉)"""
    best = (-9.0, 0)
    for b in range(S.N):
        k = math.floor((OM * t - S.TH[b] - math.pi / 2) / math.pi); tc = (k * math.pi + S.TH[b] + math.pi / 2) / OM
        if tc > best[0]: best = (tc, b)
    return best
def ball_last(S, b, t):
    k = math.floor((OM * t - S.TH[b] - math.pi / 2) / math.pi); return (k * math.pi + S.TH[b] + math.pi / 2) / OM

def scene(style, t):
    """0..1 の絵（文字なし）"""
    S = get(style); buf = S.BG.copy()
    tl, bl = last_cross(S, t); e0 = t - tl; mx, my = S.proj(0, 0)
    cv2.ellipse(buf, (int(mx), int(my)), (22, int(22 * S.SQ)), 0, 0, 360, (.86, .66, .44), -1, cv2.LINE_AA)
    cv2.ellipse(buf, (int(mx), int(my)), (22, int(22 * S.SQ)), 0, 0, 360, (.40, .26, .16), 2, cv2.LINE_AA)
    if e0 < .9:                                                # ショートより長く、やわらかく広がる
        c = np.array(S.COL[bl], np.float32) / 255; rr_ = 22 + 110 * e0; aa_ = (1 - e0 / .9) ** 2 * .40
        y0, y1, x0, x1 = int(my - 140), int(my + 140), int(mx - 160), int(mx + 160)
        ring = np.zeros((y1 - y0, x1 - x0), np.float32); cv2.ellipse(ring, (int(mx) - x0, int(my) - y0), (int(rr_), int(rr_ * S.SQ)), 0, 0, 360, 1.0, 3, cv2.LINE_AA)
        ring = cv2.GaussianBlur(ring, (0, 0), 2) * aa_; buf[y0:y1, x0:x1] = buf[y0:y1, x0:x1] * (1 - ring[..., None]) + c * ring[..., None]
        T.add_glow(buf, S.GL, mx, my, S.COL[bl], .55 * math.exp(-e0 / .2))
    for b in sorted(range(S.N), key=lambda b: S.pos(b, t)[1]):
        x, y = S.pos(b, t); sh = S.SHD * .55; x0, y0 = int(x - S.RB * 2), int(y - S.RB * 2 + 10)
        buf[y0:y0 + sh.shape[0], x0:x0 + sh.shape[1]] *= (1 - sh)[..., None]
        e = t - ball_last(S, b, t)
        if e < .7: T.add_glow(buf, S.GL, x, y, S.COL[b], .35 * math.exp(-e / .22))
        T.blit(buf, S.SPR[b], x, y)
    return buf

def title_draw(a):
    def draw(d):
        if a <= 0: return
        T.fit_text(d, (W / 2, 78), "すり鉢の玉　まっすぐ往復するだけ", 46, 1400, (246, 238, 226, int(230 * a)))
    return draw

def clip_frame(kind, k):
    """kind = ("loop", st) / ("x", st_a, st_b)：1往復かけて重ねて移す / ("title", st, n)：n 番めの往復に題をのせる"""
    t = k / FPS
    if kind[0] == "x":
        a = T.sstep(0, PER, t); buf = scene(kind[1], t) * (1 - a) + scene(kind[2], t) * a; draw = None
    elif kind[0] == "title":
        buf = scene(kind[1], t); tt = kind[2] * PER + t; draw = title_draw(min(T.sstep(.5, 2.0, tt), 1 - T.sstep(10.5, 12.5, tt)))
    else:
        buf = scene(kind[1], t); draw = None
    return T.to_frame(buf, draw, grain=k)

def render_clip(kind):
    name = "_".join(str(v) for v in kind); out = f"{BD}/{name}.mp4"
    if os.path.exists(out): return out
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-g", str(NFC), "-bf", "0", "-video_track_timescale", "15360", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    for k in range(NFC): p.stdin.write(np.ascontiguousarray(clip_frame(kind, k)).tobytes())
    p.stdin.close(); p.wait(); os.replace(out + ".tmp.mp4", out); print("clip", name, flush=True); return out

def sequence(n_each):
    seq = []
    for si, st in enumerate(STYLES):
        seq += [("loop", st)] * n_each
        if si < len(STYLES) - 1: seq.append(("x", st, STYLES[si + 1]))
    seq[0], seq[1] = ("title", "clay", 0), ("title", "clay", 1)
    return seq

def style_at(seq, i):
    """往復 i の音色：重ねて移す往復は、半分で次の鉢の音へ"""
    kd = seq[i]
    return kd[1] if kd[0] != "x" else (kd[1], kd[2])

def audio(seq, wav):
    import kalimba as K, pleasant as P
    dur = len(seq) * PER; S0 = get("clay")
    wood = T.Audio(dur + 3, mat="wood", max_same=6, window=.012); mx = P.Mix(dur + 3)
    INST = {st: get(st).SK["inst"] for st in STYLES}
    for i in range(len(seq)):
        t0 = i * PER; sa = style_at(seq, i); chord = i % 8; tt = K.canon_tones(chord, 55, 96)
        for b in range(S0.N):
            for kk in range(4):
                tc = t0 + ((kk * math.pi + S0.TH[b] + math.pi / 2) / OM)
                if not (t0 <= tc < t0 + PER): continue
                st = sa if isinstance(sa, str) else (sa[0] if tc - t0 < PER / 2 else sa[1])
                m = tt[[0, 3, 1, 4, 2, 5, 6, 7][b] % len(tt)]; pan = .5 + .30 * math.cos(OM * tc - S0.TH[b]) * math.cos(S0.TH[b])
                fade = min(1.0, (tc + .01) / 3.0, (dur - tc) / 4.0)    # 頭と終わりはふわっと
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

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs(BD, exist_ok=True)
    if cmd == "stills":
        from PIL import Image
        ims = [Image.fromarray(clip_frame(("title", "clay", 0), int(3 * FPS)))] + [Image.fromarray(clip_frame(("loop", st), int(2.5 * FPS))) for st in STYLES[1:]] + [Image.fromarray(clip_frame(("x", "clay", "glass"), NFC // 2))]
        sh = Image.new("RGB", (960 * 3, 540 * 2))
        for k, im in enumerate(ims): sh.paste(im.resize((960, 540)), ((k % 3) * 960, (k // 3) * 540))
        sh.save(f"{BD}/s_sheet.jpg", quality=85); print(f"{BD}/s_sheet.jpg"); sys.exit()
    if cmd == "test": build(sequence(2), "output/suribachi_long_test_ja.mp4"); sys.exit()
    mins = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
    n_total = int(round(mins * 60 / PER)); n_each = max(2, (n_total - 3) // 4)
    build(sequence(n_each), "output/suribachi_long_ja.mp4")
