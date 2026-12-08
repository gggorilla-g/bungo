# longkit.py — 長尺（横長 1920x1080）の共通の道具：ずんだもんの語り、カノン進行の伴奏、字幕、玉の絵、書き出し
#   12/8 持ち主「再現性のある長尺でのびてるやつ」→「全部作ってカノンも活かして」（backlog の Y・AH・P・T）
#   使う側：tools/long_otosugaku.py（Y）、tools/long_kigou.py（AH）、tools/long_bin.py（T）、tools/long_michi.py（P）
#   台本の形：[("say", "せりふ"), ("wait", 秒), ("mark", "名前")] → timeline() が時刻を決める。絵と音は mark の時刻を見て動く
import glob, hashlib, io, math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pleasant as P

W, H, FPS, SR = 1920, 1080, 24, 48000
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONT = os.path.join(ROOT, "bigface/fonts/ZenMaruGothic-Bold.ttf"); FONTR = os.path.join(ROOT, "bigface/fonts/ZenKakuGothicNew-Medium.ttf")
FONTM = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"          # 数学の記号（∫ ∇ Σ など）が確実に入っている字
_f = {}
def fnt(s, kind="b"):
    k = (int(s), kind)
    if k not in _f: _f[k] = ImageFont.truetype({"b": FONT, "r": FONTR, "m": FONTM}[kind], int(s))
    return _f[k]

# ---------- 声（VOICEVOX ずんだもん。ノーマル＝3） ----------
VOICE_STYLE, SPEED = 3, 1.08
BD = os.path.join(ROOT, "build_long"); os.makedirs(BD, exist_ok=True)
_syn = None
def voice(text, read=None, style=VOICE_STYLE, speed=SPEED):
    """せりふ1つ → モノラル float32（48kHz）。読みの置きかえは read={"表記": "よみ"}"""
    global _syn
    r = text
    for a, b in sorted((read or {}).items(), key=lambda kv: -len(kv[0])): r = r.replace(a, b)
    key = hashlib.md5(repr((r, style, speed)).encode()).hexdigest()[:14]; p = f"{BD}/v_{key}.npy"
    if not os.path.exists(p):
        from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
        from scipy.signal import resample_poly
        A = os.path.join(ROOT, "vv_assets")
        if _syn is None:
            lib = sorted(glob.glob(f"{A}/**/libvoicevox_onnxruntime.so.*", recursive=True))[0]
            _syn = Synthesizer(Onnxruntime.load_once(filename=lib), OpenJtalk(f"{A}/open_jtalk_dic_utf_8-1.11"))
            with VoiceModelFile.open(f"{A}/0.vvm") as m: _syn.load_voice_model(m)
        q = _syn.create_audio_query(r, style); q.speed_scale = speed; q.pre_phoneme_length = .05; q.post_phoneme_length = .1
        w = wave.open(io.BytesIO(_syn.synthesis(q, style))); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        x = resample_poly(x, SR, w.getframerate()).astype(np.float32); x *= .11 / (np.sqrt((x ** 2).mean()) + 1e-9); np.save(p, x)
    return np.load(p)

# ---------- 時間割 ----------
GAP = .28
def timeline(script, read=None, t0=.6):
    """→ dict(says=[(t0,t1,text,声)], marks={名前: 時刻}, dur=全体の秒)"""
    t = t0; says = []; marks = {}
    for it in script:
        k = it[0]
        if k == "say": x = voice(it[1], read); d = len(x) / SR; says.append((t, t + d, it[1], x)); t += d + GAP
        elif k == "wait": t += it[1]
        elif k == "mark": marks[it[1]] = t
        elif k == "until": t = max(t, marks[it[1]] + (it[2] if len(it) > 2 else 0))   # ある mark から何秒後まで待つ
        elif k == "at": t = max(t, it[1])                                              # この時刻まで待つ（しくみの出来事に合わせる）
    return dict(says=says, marks=marks, dur=t + 1.0)

def caption_at(TL, t):
    for a, b, s, _ in TL["says"]:
        if a - .05 <= t <= b + .15: return s
    return None

# ---------- カノン（ニ長調。もとの調） ----------
PROG = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
TRI = {"D": (62, 66, 69), "A": (61, 64, 69), "Bm": (62, 66, 71), "F#m": (61, 66, 69), "G": (62, 67, 71)}
PCS = {"D": {2, 6, 9}, "A": {9, 1, 4}, "Bm": {11, 2, 6}, "F#m": {6, 9, 1}, "G": {7, 11, 2}}
BASS = [50, 45, 47, 42, 43, 38, 43, 45]
L1 = [78, 76, 74, 73, 71, 69, 71, 73]                    # ゆっくり下りる最初の旋律（1つの和音に1音）
L2 = [74, 73, 71, 69, 67, 66, 67, 64]
L3 = [74, 78, 81, 79, 78, 74, 78, 76, 74, 71, 74, 81, 79, 83, 81, 79]   # 歌える旋律（1つの和音に2音）
L4 = [86, 85, 83, 85, 81, 79, 78, 81, 79, 78, 76, 79, 78, 76, 74, 73, 71, 73, 74, 71, 73, 74, 76, 78, 79, 76, 78, 79, 81, 78, 81, 83]  # 細かい旋律（1つの和音に4音）
def chord_at(t, CH, t0=0.0): return int(math.floor((t - t0) / CH)) % 8
def tones(ci, lo=62, hi=88):
    pcs = PCS[PROG[ci % 8]]; return [m for m in range(lo, hi + 1) if m % 12 in pcs]

def canon_bed(mx, t0, t1, CH, layers, gain=1.0, inst="nylon"):
    """t0〜t1 にカノン進行を敷く。layers は {"bass","chord","L1","L2","L3","L4"} の部分集合（または 時刻→集合 の関数）"""
    k = 0; t = t0
    while t < t1 - .05:
        ci = k % 8; Ls = layers(t) if callable(layers) else layers
        if "bass" in Ls: mx.add(t, BASS[ci], "nylon", vel=.55 * gain, pan=.5)
        if "chord" in Ls:
            for j, m in enumerate(TRI[PROG[ci]]): mx.add(t + .04 * j + CH * .5, m, inst, vel=.26 * gain, pan=.42 + .08 * j)
        if "L1" in Ls: mx.add(t, L1[ci], "vibes", vel=.5 * gain, pan=.38)
        if "L2" in Ls: mx.add(t, L2[ci], "marimba_s", vel=.46 * gain, pan=.62)
        if "L3" in Ls:
            for j in range(2): mx.add(t + j * CH / 2, L3[ci * 2 + j], "vibes", vel=.5 * gain, pan=.45)
        if "L4" in Ls:
            for j in range(4): mx.add(t + j * CH / 4, L4[ci * 4 + j], "harp_s", vel=.36 * gain, pan=.58)
        k += 1; t = t0 + k * CH

SECT = {"L1": (L1, 1, "vibes", .5), "L2": (L2, 1, "marimba_s", .48), "L3": (L3, 2, "vibes", .5), "L4": (L4, 4, "harp_s", .4)}
def canon_events(t0, cycles, CH, sets, chord=True, bass=True, inst="nylon"):
    """本物のカノンの重なり：周ごとに鳴らす旋律の組（sets[c] は {"L1",...} の集合）。→ [(時刻, MIDI, 長さ, 声, 楽器, 強さ)]
       声：0 低音、9 和音、1〜4 旋律（L1〜L4）"""
    ev = []
    for c in range(cycles):
        for ci in range(8):
            t = t0 + (c * 8 + ci) * CH
            if bass: ev.append((t, BASS[ci], CH * .95, 0, "nylon", .55))
            if chord:
                for j, m in enumerate(TRI[PROG[ci]]): ev.append((t + CH * .5 + .04 * j, m, CH * .45, 9, inst, .26))
            for nm in sorted(sets[min(c, len(sets) - 1)]):
                notes, per, ins, vel = SECT[nm]
                for j in range(per): ev.append((t + j * CH / per, notes[ci * per + j], CH / per * .95, int(nm[1]), ins, vel))
    return ev
def add_events(mx, ev, gain=1.0):
    for t, m, d, v, ins, vel in ev: mx.add(t, m, ins, vel=vel * gain, pan={0: .5, 9: .5, 1: .38, 2: .62, 3: .44, 4: .58}.get(v, .5))

# ---------- 音の仕上げ：伴奏（と当たりの音）＋語り ----------
def finish_audio(TL, music_st, path, duck=.42):
    """music_st：(N,2) float。語りの間は伴奏を duck 倍に下げる（なめらかに）。最後に -14 LUFS"""
    N = int(TL["dur"] * SR) + SR; st = np.zeros((N, 2), np.float64); n = min(N, len(music_st)); st[:n] = music_st[:n]
    env = np.ones(N)
    for a, b, s, x in TL["says"]: env[int(max(0, a - .25) * SR):int((b + .35) * SR)] = duck
    k = int(.25 * SR); env = np.convolve(env, np.ones(k) / k, mode="same"); st *= env[:, None]
    m = np.sqrt((st ** 2).mean()) + 1e-9; st *= .05 / m          # 伴奏の大きさを先にそろえる
    for a, b, s, x in TL["says"]:
        i = int(a * SR); j = min(N, i + len(x)); st[i:j, 0] += x[:j - i] * 1.5; st[i:j, 1] += x[:j - i] * 1.5
    st = P.loud(st, -14.0)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
    return path

def mix_to_array(mx):
    """pleasant.Mix の中身を、仕上げ（耳に刺さる帯域の調整・やわらかい飽和）だけかけて配列で返す"""
    tmp = f"{BD}/_mx_{os.getpid()}.wav"; mx.write(tmp)
    w = wave.open(tmp); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, 2) / 32768; os.remove(tmp); return x

def knocks(events, N, mat="wood"):
    """当たりの音（kalimba.knock。234）を置く。events=[(時刻, MIDI, 強さ, pan)] → (N,2)"""
    import kalimba as K
    st = np.zeros((N, 2), np.float64)
    for i, (t, m, v, pan) in enumerate(events):
        x = K.knock(int(m), float(np.clip(v, .2, 1)), mat, i % 5).astype(np.float64); a = int(t * SR); k = min(len(x), N - a)
        if k <= 0: continue
        st[a:a + k, 0] += x[:k] * math.cos(pan * math.pi / 2) * .6; st[a:a + k, 1] += x[:k] * math.sin(pan * math.pi / 2) * .6
    return st

# ---------- 絵 ----------
def background(top=(26, 24, 34), bot=(12, 12, 18), glow_xy=(W * .5, H * .42), glow=(46, 38, 34)):
    y = np.linspace(0, 1, H)[:, None, None]; c = np.array(top)[None, None] * (1 - y) + np.array(bot)[None, None] * y
    yy, xx = np.mgrid[0:H, 0:W]; d = np.sqrt(((xx - glow_xy[0]) / W) ** 2 + ((yy - glow_xy[1]) / H) ** 2)
    c = c + np.array(glow)[None, None] * np.exp(-(d / .38) ** 2)[..., None]
    c = c * (1 - .35 * np.clip((np.sqrt(((xx - W / 2) / (W * .7)) ** 2 + ((yy - H / 2) / (H * .7)) ** 2) - .55) / .6, 0, 1))[..., None]
    rng = np.random.default_rng(3); c += rng.normal(0, 1.2, c.shape)
    return np.clip(c, 0, 255).astype(np.uint8)

def wood_board(w, h, seed=0, tone=(150, 104, 64)):
    """木の板（木目）。→ RGB uint8"""
    rng = np.random.default_rng(seed); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.sin(yy / 5.5 + 2.2 * np.sin(xx / 160 + rng.uniform(0, 6)) + .6 * np.sin(xx / 37 + yy / 90)) * .5 + .5
    n = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.2) * .08
    s = .82 + .16 * g ** 3 + n; base = np.array(tone, np.float32)[None, None] * s[..., None]
    return np.clip(base, 0, 255).astype(np.uint8)

def ball(img, x, y, r, col, hl=True):
    """光の当たった玉（cv2。小数の位置は shift で）"""
    S = 16; c = (int(round(x * S)), int(round(y * S))); R = max(1, int(round(r * S)))
    cv2.circle(img, c, R, tuple(int(v * .62) for v in col), -1, cv2.LINE_AA, 4)
    cv2.circle(img, (c[0] - R // 9, c[1] - R // 9), max(1, int(R * .84)), tuple(int(v) for v in col), -1, cv2.LINE_AA, 4)
    if hl and r >= 3: cv2.circle(img, (c[0] - int(R * .34), c[1] - int(R * .36)), max(1, int(R * .28)), tuple(int(min(255, v * .35 + 175)) for v in col), -1, cv2.LINE_AA, 4)

_gl = {}
def glow(img, x, y, r, col, gain=1.0):
    k = int(r)
    if k not in _gl:
        s = np.arange(-3 * k, 3 * k + 1, dtype=np.float32); g = np.exp(-(s[None] ** 2 + s[:, None] ** 2) / (2 * k * k)); _gl[k] = g
    g = _gl[k]; h = g.shape[0] // 2; x, y = int(x), int(y); xa, ya, xb, yb = max(0, x - h), max(0, y - h), min(W, x + h + 1), min(H, y + h + 1)
    if xb <= xa or yb <= ya: return
    gg = g[ya - y + h:yb - y + h, xa - x + h:xb - x + h, None] * np.array(col, np.float32)[None, None] * gain
    img[ya:yb, xa:xb] = np.clip(img[ya:yb, xa:xb].astype(np.float32) + gg, 0, 255).astype(np.uint8)

_ts = {}
def text_sprite(s, size, col=(246, 242, 232), kind="b", stroke=0, scol=(0, 0, 0)):
    k = (s, int(size), col, kind, stroke, scol)
    if k not in _ts:
        f = fnt(size, kind); bb = f.getbbox(s, stroke_width=stroke); w, h = bb[2] - bb[0] + 8, bb[3] - bb[1] + 8
        im = Image.new("RGBA", (max(1, w), max(1, h)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((4 - bb[0], 4 - bb[1]), s, font=f, fill=col + (255,), stroke_width=stroke, stroke_fill=scol + (255,))
        if len(_ts) > 4000: _ts.clear()
        a = np.asarray(im, np.float32) / 255; _ts[k] = (a[..., :3] * 255, a[..., 3:4])
    return _ts[k]

def put(img, sp, x, y, anchor="mm", alpha=1.0):
    rgb, a = sp; h, w = a.shape[:2]
    x0 = int(x - (w / 2 if anchor[0] == "m" else (w if anchor[0] == "r" else 0))); y0 = int(y - (h / 2 if anchor[1] == "m" else (h if anchor[1] == "b" else 0)))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya or alpha <= 0: return
    A = a[ya - y0:yb - y0, xa - x0:xb - x0] * alpha; reg = img[ya:yb, xa:xb].astype(np.float32)
    img[ya:yb, xa:xb] = (reg * (1 - A) + rgb[ya - y0:yb - y0, xa - x0:xb - x0] * A).astype(np.uint8)

def text(img, s, x, y, size, col=(246, 242, 232), anchor="mm", alpha=1.0, kind="b", maxw=None, stroke=0):
    while maxw and size > 18 and fnt(size, kind).getlength(s) > maxw: size = int(size * .92)
    put(img, text_sprite(s, size, col, kind, stroke), x, y, anchor, alpha)

def caption(img, s, y=H - 70):
    """画面下の字幕（語りの文）。黒い帯の上に白い字"""
    if not s: return
    size = 44
    while fnt(size).getlength(s) > W - 240 and size > 26: size -= 2
    w = fnt(size).getlength(s) + 60; x0, x1 = int(W / 2 - w / 2), int(W / 2 + w / 2)
    reg = img[y - 38:y + 38, x0:x1].astype(np.float32); img[y - 38:y + 38, x0:x1] = (reg * .45).astype(np.uint8)
    text(img, s, W / 2, y, size, (250, 248, 240))

def ease(x): x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3
def smooth(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

# ---------- 書き出し ----------
def encode(NF, frame_fn, wav, out, crf=20, start=0):
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-ss", f"{start / FPS:.3f}", "-i", wav, "-c:v", "libx264", "-crf", str(crf), "-preset", "veryfast", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for fi in range(start, NF):
        p.stdin.write(np.ascontiguousarray(frame_fn(fi)).tobytes())
        if fi % (FPS * 30) == 0: print(f"  {fi / FPS:.0f}s / {NF / FPS:.0f}s", flush=True)
    p.stdin.close(); p.wait(); return out

def stills(frame_fn, secs, prefix):
    out = []
    for s in secs:
        p = f"{prefix}_{s:06.1f}.jpg"; Image.fromarray(frame_fn(int(s * FPS))).save(p, quality=86); out.append(p)
    return out

def mat_log(name, mat):
    with open(os.path.join(ROOT, "nazo/trend/mat_log.txt"), "a") as f: f.write(f"{name} {mat}\n")
