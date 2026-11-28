# yoru_long.py — 長尺「今夜の観測」（横長 1920x1080・睡眠用）。ずんだもんのささやき声で宇宙の話 × 自前の宇宙シミュ × カノンの持続音と木・竹・空洞の木の音
#   持ち主 11/29：「長尺の役割は愛着形成と再生時間の確保が第一」「宇宙の話かける培ったヒーリング音」「seも234とか駆使できそう」「ささやき入れていいです」
#   使い方: python3 tools/yoru_long.py nazo/yoru/yoru1.json [stills]  → output/yoru1.mp4
#   決まり：毎回同じ始まり（今夜の観測、第N夜）と終わり（おやすみなのだ）。後半ほど言葉を減らし、最後は映像と音だけ。
#     効果音は、映像の中で物が当たった・そろった瞬間と、話の区切りだけ。話ごとに材質（木・竹・空洞の木）を変える
#   読み：台本の "read" で置きかえてから声にする（11/29 持ち主「環をたまきとよんでた」→ 環＝ワ）。テロップは原文のまま
import json, math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kalimba as K

W, H, FPS = 1920, 1080, 24
SR = K.SR
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
GAP, CH_IN, CH_OUT, OPEN_PAD = 3.2, 4.0, 7.0, 5.0          # セリフの間・話の頭・話のあと・最初の静けさ（秒）
_f = {}
def fnt(s):
    if s not in _f: _f[s] = ImageFont.truetype(FONT, s, index=0)
    return _f[s]
def sstep(a, b, x): u = min(1.0, max(0.0, (x - a) / (b - a))); return u * u * (3 - 2 * u)

# ---------- 声と時間割 ----------
def voices(S, out_dir):
    from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
    A = "vv_assets"; v = S["voice"]
    ort = Onnxruntime.load_once(filename=f"{A}/voicevox_onnxruntime-linux-x64-1.17.3/lib/libvoicevox_onnxruntime.so.1.17.3")
    syn = Synthesizer(ort, OpenJtalk(f"{A}/open_jtalk_dic_utf_8-1.11"))
    with VoiceModelFile.open(f"{A}/{v['vvm']}") as m: syn.load_voice_model(m)
    rd = sorted(S["read"].items(), key=lambda kv: -len(kv[0])); res = {}
    for ch in S["chapters"]:
        for t in ch["lines"] + ([ch["last"]] if "last" in ch else []):
            p = os.path.join(out_dir, f"v{abs(hash((t, v['style'], v['speed']))) % 10**10}.wav")
            if not os.path.exists(p):
                r = t
                for a, b in rd: r = r.replace(a, b)
                q = syn.create_audio_query(r, v["style"]); q.speed_scale = v["speed"]; q.pre_phoneme_length = .1; q.post_phoneme_length = .3
                open(p + ".tmp", "wb").write(syn.synthesis(q, v["style"])); os.replace(p + ".tmp", p)
            with wave.open(p) as w: res[t] = (p, w.getnframes() / w.getframerate())
    return res

def timeline(S, V):
    t = OPEN_PAD; L = []; C = []
    for ci, ch in enumerate(S["chapters"]):
        c0 = t - (OPEN_PAD if ci == 0 else 0); t += CH_IN if ci else 0
        for s in ch["lines"]: L.append((t, V[s][1], s, ci)); t += V[s][1] + GAP
        if "tail" in ch: t += ch["tail"]
        if "last" in ch: L.append((t, V[ch["last"]][1], ch["last"], ci)); t += V[ch["last"]][1] + 1.5
        t += CH_OUT; C.append((c0, t, ch))
    return L, C, t + 2.0

# ---------- 背景（星） ----------
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = (yy / H)[..., None]
    b = np.array([.020, .024, .050], np.float32) * (1 - v) + np.array([.030, .026, .044], np.float32) * v
    d = np.sqrt(((xx - W * .5) / W) ** 2 + ((yy - H * .45) / H) ** 2); b *= (1 - .45 * np.clip(d - .25, 0, 1))[..., None]
    rng = np.random.default_rng(11); n = 1100; sx = rng.uniform(0, W, n); sy = rng.uniform(0, H, n); sb = rng.uniform(.06, .5, n) ** 1.6
    for x, y, a in zip(sx, sy, sb): b[int(y), int(x)] += a * np.array([.9, .93, 1.0])
    tw = rng.choice(n, 90, replace=False)
    return np.clip(b, 0, 1), (sx[tw], sy[tw], sb[tw] * 1.6, rng.uniform(0, 6.3, 90), rng.uniform(.2, .7, 90))
BG, TW = make_bg()
GL = {}
def glow(sig):
    if sig not in GL:
        n = int(sig * 3.2); yy, xx = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32); g = np.exp(-(xx * xx + yy * yy) / (2 * sig * sig)); GL[sig] = (g - g[0, n]).clip(0, 1)
    return GL[sig]
def add_glow(buf, sig, x, y, col, gain=1.0):
    g = glow(sig); h, w = g.shape; x0, y0 = int(round(x - w / 2)), int(round(y - h / 2)); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya or gain <= 0: return
    s = g[ya - y0:yb - y0, xa - x0:xb - x0, None] * (np.asarray(col, np.float32) * gain); reg = buf[ya:yb, xa:xb]; reg[:] = 1 - (1 - reg) * (1 - np.clip(s, 0, 1))
def splat(buf, x, y, col, a):
    """点をなめらかに置く（となりの4画素に分ける）。col (n,3) か (3,)、a (n,)"""
    x = np.asarray(x, np.float32); y = np.asarray(y, np.float32); m = (x > 1) & (x < W - 2) & (y > 1) & (y < H - 2)
    x, y, a = x[m], y[m], np.broadcast_to(np.asarray(a, np.float32), m.shape)[m]; col = np.broadcast_to(np.asarray(col, np.float32), (m.shape[0], 3))[m]
    x0 = x.astype(int); y0 = y.astype(int); fx = x - x0; fy = y - y0
    for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        np.add.at(buf, (y0 + dy, x0 + dx), col * (a * w)[:, None])

# ---------- 場面 ----------
EV = []                                                   # (時刻, 種類, 0..1)：音を鳴らす出来事
class Ring:
    """土星と環。内側ほど速く回る（ケプラー）。カッシーニのすき間あり"""
    def __init__(s, t0, D):
        rng = np.random.default_rng(3); s.t0, s.D = t0, D; s.cx, s.cy, s.R = 960, 480, 175; n = 9000
        r = rng.uniform(1.24, 2.28, n); r = r[(r < 1.93) | (r > 2.0)]; s.r = r * s.R; s.th = rng.uniform(0, 2 * np.pi, len(r))
        s.w = 2 * np.pi / 46 * (r / 1.24) ** -1.5; s.a = rng.uniform(.35, .85, len(r)) * np.where(r < 1.5, .5, 1.0)
        yy, xx = np.mgrid[-s.R - 2:s.R + 3, -s.R - 2:s.R + 3].astype(np.float32); d = np.sqrt(xx ** 2 + yy ** 2) / s.R
        band = .78 + .10 * np.sin(yy / s.R * 9.5) + .05 * np.sin(yy / s.R * 23); shade = np.clip(1.15 - .55 * ((xx / s.R + .45) ** 2 + (yy / s.R + .35) ** 2), .25, 1)
        s.alpha = np.clip((1 - d) * s.R, 0, 1)[..., None]; s.disk = (np.stack([.86 * band, .74 * band, .52 * band], -1) * shade[..., None]) * .55
    def draw(s, buf, t):
        u = t - s.t0; th = s.th + s.w * u; ct, st = np.cos(th), np.sin(th); tilt = -.20
        x = s.r * ct; y = s.r * st * .30; X = s.cx + x * math.cos(tilt) - y * math.sin(tilt); Y = s.cy + x * math.sin(tilt) + y * math.cos(tilt)
        back = st < 0; col = np.array([.85, .82, .74])
        splat(buf, X[back], Y[back], col, s.a[back])
        h = s.disk.shape[0]; y0, x0 = s.cy - h // 2, s.cx - h // 2; reg = buf[y0:y0 + h, x0:x0 + h]; reg[:] = reg * (1 - s.alpha) + s.disk * s.alpha
        splat(buf, X[~back], Y[~back], col, s.a[~back] * 1.1)
        add_glow(buf, 160, s.cx, s.cy, (.20, .17, .12), .35)

class Accrete:
    """ちりの円盤 → つぶが集まって、5つの惑星になる（ばらばら → ひとつに）"""
    def __init__(s, t0, D):
        rng = np.random.default_rng(8); s.t0, s.D = t0, D; s.cx, s.cy = 960, 520; s.sq = .42
        s.sr = np.array([150, 235, 330, 445, 560.0]); s.sw = 2 * np.pi / 70 * (s.sr / 150) ** -1.5; s.sth = rng.uniform(0, 2 * np.pi, 5)
        s.col = np.array([[.95, .78, .62], [.85, .9, 1.0], [.62, .8, 1.0], [1.0, .74, .56], [.96, .88, .7]])
        n = 3600; s.k = rng.integers(0, 5, n); s.dr = rng.normal(0, 46, n) + rng.uniform(-30, 30, n); s.dth = rng.uniform(-np.pi, np.pi, n)
        s.tm = np.sort(rng.uniform(.18, .86, n)) * D; rng.shuffle(s.tm); s.a = rng.uniform(.12, .32, n); s.done = np.zeros(n, bool); s.sound = rng.uniform(0, 1, n) < .035
    def draw(s, buf, t):
        u = t - s.t0; f = np.clip(1 - (s.tm - u) / 24.0, 0, 1); f = f * f * (3 - 2 * f); live = u < s.tm
        nw = (~live) & (~s.done); s.done |= nw
        for i in np.nonzero(nw & s.sound)[0]: EV.append((t, "merge", s.k[i] / 4))
        sth = s.sth + s.sw * u; th = sth[s.k] + s.dth * (1 - f); r = s.sr[s.k] + s.dr * (1 - f)
        X = s.cx + r * np.cos(th); Y = s.cy + r * np.sin(th) * s.sq
        tint = .55 + .45 * f
        splat(buf, X[live], Y[live], s.col[s.k[live]] * tint[live, None] + (1 - tint[live, None]) * np.array([.8, .7, .6]), s.a[live])
        add_glow(buf, 60, s.cx, s.cy, (1.0, .82, .55), .9); add_glow(buf, 200, s.cx, s.cy, (.5, .38, .25), .35)
        mass = np.bincount(s.k[s.done], minlength=5) / (len(s.k) / 5)
        for j in range(5):
            if mass[j] <= 0: continue
            x = s.cx + s.sr[j] * math.cos(sth[j]); y = s.cy + s.sr[j] * math.sin(sth[j]) * s.sq
            add_glow(buf, 4 + 11 * math.sqrt(mass[j]), x, y, s.col[j], .9); add_glow(buf, 2 + 4 * math.sqrt(mass[j]), x, y, (1, 1, 1), .8)

class Rose:
    """地球と金星を線でつなぐ（8年で、5枚の花びらの模様）"""
    def __init__(s, t0, D, yrs_end):
        s.t0, s.D, s.cx, s.cy, s.R = t0, D, 960, 520, 360; s.L = np.zeros((H, W, 3), np.float32); s.yrs_end = yrs_end; s.n = 0; s.step = 1 / 52.0
        s.last_conj = 0
    def pos(s, y):
        e = 2 * np.pi * y; v = 2 * np.pi * y / .61520
        return (s.cx + s.R * math.cos(e), s.cy - s.R * math.sin(e)), (s.cx + .7233 * s.R * math.cos(v), s.cy - .7233 * s.R * math.sin(v))
    def years(s, t): return 8.0 * sstep(0, 1, (t - s.t0 - 6) / s.yrs_end) if t < s.t0 + 6 + s.yrs_end else 8.0
    def draw(s, buf, t, dim=1.0):
        y = s.years(t)
        while s.n * s.step <= y:
            (ex, ey), (vx, vy) = s.pos(s.n * s.step); c = .5 + .5 * math.cos(2 * np.pi * s.n * s.step / 8)
            col = np.array([.30 + .25 * c, .32, .55 - .15 * c], np.float32) * .5
            x0, x1 = int(min(ex, vx)) - 2, int(max(ex, vx)) + 3; y0, y1 = int(min(ey, vy)) - 2, int(max(ey, vy)) + 3
            patch = np.zeros((y1 - y0, x1 - x0, 3), np.float32); cv2.line(patch, (int(ex - x0), int(ey - y0)), (int(vx - x0), int(vy - y0)), tuple(float(v) for v in col), 1, cv2.LINE_AA)
            s.L[y0:y1, x0:x1] += patch; s.n += 1
            k = int((s.n * s.step) / (8 / 5) + .5)
            if k > s.last_conj and s.n * s.step > 0.1: s.last_conj = k; EV.append((t, "conj", k / 5))
        buf += np.clip(s.L, 0, .7) * dim
        cv2.circle(buf, (s.cx, s.cy), s.R, (.07 * dim, .08 * dim, .12 * dim), 1, cv2.LINE_AA); cv2.circle(buf, (s.cx, s.cy), int(.7233 * s.R), (.07 * dim, .08 * dim, .12 * dim), 1, cv2.LINE_AA)
        add_glow(buf, 40, s.cx, s.cy, (1.0, .82, .55), .8 * dim)
        if y < 8:
            (ex, ey), (vx, vy) = s.pos(y); add_glow(buf, 9, ex, ey, (.45, .7, 1.0), dim); add_glow(buf, 8, vx, vy, (1.0, .85, .55), dim)

def build_scenes(C):
    S = []
    for c0, c1, ch in C:
        sc = ch["scene"]; D = c1 - c0
        if sc == "ring": S.append((c0, c1, Ring(c0, D)))
        elif sc == "accrete": S.append((c0, c1, Accrete(c0, D)))
        elif sc == "rose": S.append((c0, c1, Rose(c0, D, D - 20)))
        else: S.append((c0, c1, sc))
    return S

# ---------- 文字 ----------
import budoux
PARSER = budoux.load_default_japanese_parser()
def wrap(s, size, maxw):
    """文節（BudouX）で区切って、幅に収まるよう改行"""
    ph = PARSER.parse(s); lines = [""]
    for p in ph:
        if fnt(size).getlength(lines[-1] + p) > maxw and lines[-1]: lines.append(p)
        else: lines[-1] += p
    return lines

def render(S, out):
    V = voices(S, "build_yoru"); L, C, DUR = timeline(S, V); SC = build_scenes(C); NF = int(DUR * FPS)
    rose = next((o for _, _, o in SC if isinstance(o, Rose)), None)
    def frame(fi):
        t = fi / FPS; buf = BG.copy()
        tx, ty, tb, tp, tf = TW; splat(buf, tx, ty, np.array([.9, .93, 1.0]), tb * (.5 + .5 * np.sin(tp + t * tf)))
        for c0, c1, o in SC:
            if not (c0 <= t < c1): continue
            g = sstep(c0, c0 + 3.0, t) * (1 - sstep(c1 - 3.5, c1, t)) if o not in ("open", "end") else 1.0
            sub = np.zeros_like(buf) if g < .999 else None
            tgt = sub if sub is not None else buf
            if isinstance(o, Rose): o.draw(tgt, t)
            elif o == "end" and rose is not None:
                rose.years(t); dim = .9 * (1 - .55 * sstep(c0 + 20, c1 - 8, t)) * sstep(c0, c0 + 3, t)
                M = cv2.getRotationMatrix2D((rose.cx, rose.cy), (t - c0) * .6, 1.0); tmp = np.zeros_like(buf); rose.draw(tmp, t, dim); buf += cv2.warpAffine(tmp, M, (W, H))
            elif o == "open":
                add_glow(buf, 260, 960, 520, (.18, .2, .32), .5 + .1 * math.sin(t * .4))
            elif hasattr(o, "draw"): o.draw(tgt, t)
            if sub is not None: buf += sub * g
        fade = sstep(0, 2.5, t) * (1 - sstep(DUR - 6, DUR - .5, t))
        img = Image.fromarray((np.clip(buf * fade, 0, 1) * 255 + .5).astype(np.uint8)).convert("RGBA"); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        if t < 14:                                                                                         # 毎回同じ始まり
            a = sstep(2.5, 4.5, t) * (1 - sstep(10, 13, t)); d.text((960, 470), S["title"], font=fnt(76), fill=(232, 234, 248, int(235 * a)), anchor="mm")
            d.text((960, 570), "ずんだもんと、宇宙のお話", font=fnt(34), fill=(170, 176, 210, int(220 * a)), anchor="mm")
        for c0, c1, ch in C:                                                                               # 話の名前（左上に小さく）
            if ch.get("label") and c0 + 2 < t < c0 + 14:
                a = sstep(c0 + 2, c0 + 4, t) * (1 - sstep(c0 + 11, c0 + 14, t)); d.text((150, 120), ch["label"], font=fnt(36), fill=(200, 204, 230, int(210 * a)), anchor="lm")
        for t0, du, s, ci in L:                                                                            # テロップ（下に、静かに）
            if t0 - .3 < t < t0 + du + 1.2:
                a = sstep(t0 - .3, t0 + .1, t) * (1 - sstep(t0 + du + .6, t0 + du + 1.2, t)); ls = wrap(s, 46, 1500)
                for k, ln in enumerate(ls):
                    y = 975 - (len(ls) - 1 - k) * 62; d.text((962, y + 2), ln, font=fnt(46), fill=(0, 0, 0, int(150 * a)), anchor="mm"); d.text((960, y), ln, font=fnt(46), fill=(236, 238, 250, int(235 * a)), anchor="mm")
        return np.asarray(Image.alpha_composite(img, ov).convert("RGB"))
    if out == "stills":
        os.makedirs("build_yoru/st", exist_ok=True); marks = [c0 + (c1 - c0) * .6 for c0, c1, _ in C] + [8.0]
        ims = [Image.fromarray(frame(int(m * FPS))).resize((640, 360)) for m in sorted(marks)]   # 線を積む場面（Rose）は、呼ばれた時刻まで自動で追いつく
        sheet = Image.new("RGB", (640 * 3, 360 * ((len(ims) + 2) // 3))); [sheet.paste(im, (640 * (i % 3), 360 * (i // 3))) for i, im in enumerate(ims)]; sheet.save("build_yoru/st/sheet.jpg", quality=88)
        print("長さ", round(DUR, 1), "場面", [(round(a), round(b), ch["scene"]) for a, b, ch in C]); return
    tmp = out + ".v.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for fi in range(NF): p.stdin.write(np.ascontiguousarray(frame(fi)).tobytes())
    p.stdin.close(); p.wait()
    wav = "build_yoru/a.wav"; audio(S, V, L, C, DUR, wav)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out + ".tmp.mp4"], check=True)
    os.replace(out + ".tmp.mp4", out); os.remove(tmp); print(out, round(DUR, 1))

def audio(S, V, L, C, DUR, path):
    from scipy.signal import resample_poly
    N = int(SR * DUR); st = np.zeros((N, 2), np.float32); voice = np.zeros(N, np.float32)
    for t0, du, s, ci in L:
        with wave.open(V[s][0]) as w: x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; sr = w.getframerate()
        x = resample_poly(x, SR, sr).astype(np.float32); x /= np.abs(x).max() + 1e-9; a = int(t0 * SR); k = min(len(x), N - a); voice[a:a + k] += x[:k] * .62
    st += voice[:, None]
    tt = np.arange(N) / SR; thin = 1 - .5 * np.clip((tt - C[-1][0]) / max(1, DUR - C[-1][0]), 0, 1)
    pad = K.pad([K.CANON[i % 8] for i in range(int(DUR / 8) + 2)], 8.0, DUR, .055)[:N] * thin
    st += pad[:, None].astype(np.float32)
    def put(t, x, vel, pan):
        a = int(t * SR)
        if a < 0 or a >= N: return
        k = min(len(x), N - a); st[a:a + k, 0] += x[:k] * vel * math.cos(pan * math.pi / 2); st[a:a + k, 1] += x[:k] * vel * math.sin(pan * math.pi / 2)
    for ci, (c0, c1, ch) in enumerate(C):                                                                  # 話の区切り：空洞の木を低く1打
        if ci: put(c0 + .4, K.knock(50, .55, "hollow"), .32, .5)
    def mat_at(t):
        for c0, c1, ch in C:
            if c0 <= t < c1: return ch.get("mat", "wood"), c0, c1
        return "hollow", 0, DUR
    last = -9
    for t, kind, u in sorted(EV):                                                                           # 映像の中の出来事だけ鳴らす
        if t - last < .5: continue
        last = t; mt, c0, c1 = mat_at(t); tones = K.canon_tones(int(t // 8) % 8, 62, 86)
        m = tones[int(min(.999, u) * len(tones))]; put(t, K.knock(m, .45, mt, int(t * 7) % 7), .20 if kind == "merge" else .30, .3 + .4 * u)
    st = K.room(st, .30, 2.6)
    st *= (np.minimum(1, tt / 2.0) * np.minimum(1, (DUR - tt) / 4.0))[:, None]
    rms = float(np.sqrt((st[np.abs(st).max(1) > 1e-4] ** 2).mean())); st = np.tanh(st / rms * .10 * 1.2) / 1.2
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    S = json.load(open(sys.argv[1])); os.makedirs("build_yoru", exist_ok=True); os.makedirs("output", exist_ok=True)
    if "--skip-check" not in sys.argv:                                                     # 台本チェック（持ち主 11/29「常にスキルは通してね」）。通らなければ声にしない
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "jacheck")); import check as JC
        if JC.run(sys.argv[1], yomi=True): sys.exit("台本チェックを通っていない。tools/jacheck/check.py の指摘を直してから（古い台本の作り直しだけは --skip-check）")
    mode = sys.argv[2] if len(sys.argv) > 2 else "all"
    render(S, "stills" if mode == "stills" else f"output/{os.path.splitext(os.path.basename(sys.argv[1]))[0]}.mp4")
