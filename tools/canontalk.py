# canontalk.py — 長尺「カノン進行の解説」（横長 1920x1080・30fps・掛け合い）
#   持ち主 12/1〜12/2：「カノン進行解説とかでいい」「ちゃんと企画したい」「展開作って。掛け合いにしてもいい」「コーデックスと台本とかリサーチ協力しながらつくって」「長尺出してはやく」
#   企画と下調べ：docs/long/canon-kaisetsu.md。台本の土台は Codex の第1稿（docs/long/codex/script_v1.md）。作りやすいように実演を整理して書き直した
#   形：ずんだもん（案内役）と四国めたん（疑う役）の掛け合い。声は VOICEVOX。説明したことは、その場で鳴らして見せる（実演＝tools/canontalk_music.py）
#   絵：横に流れる楽譜（音の高さ＝上下、時間＝左右）の上を、声ごとの光る玉が弾いていく。下に和音のカード。話している側の玉が光る。立ち絵は使わない
#   音：声は乾いたまま。実演は録音の楽器（マリンバ・ビブラフォン・ナイロン弦）。響きは足さない
#   python3 tools/canontalk.py [info|stills|all]  → output/canontalk1.mp4
import glob, hashlib, io, math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canontalk_music as M

W, H, FPS, SR = 1920, 1080, 30, 48000
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"; FONTR = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
_f = {}
def fnt(s, bold=True):
    if (s, bold) not in _f: _f[(s, bold)] = ImageFont.truetype(FONT if bold else FONTR, s, index=0)
    return _f[(s, bold)]
SPK = {"z": dict(name="ずんだもん", style=3, col=(150, 226, 140)), "m": dict(name="四国めたん", style=2, col=(246, 150, 196))}
SPEED = 1.14
READ = {"A": "エー", "B": "ビー", "10分": "じゅっぷん", "2小節": "にしょうせつ", "1919年": "せんきゅうひゃくじゅうきゅうねん", "1968年": "せんきゅうひゃくろくじゅうはちねん", "300年": "さんびゃくねん", "下": "した", "上": "うえ", "頭": "あたま", "1周め": "いっしゅうめ", "2周め": "にしゅうめ", "3人": "さんにん", "足元": "あしもと"}

# ---------- 台本（("ch", 章の題)／("z"|"m", せりふ)／("play", 実演の名前, 画面に出す説明)） ----------
SCRIPT = [
 ("ch", "1　和音8つだけで10分？"),
 ("m", "和音8つだけで10分？ もたないでしょ。"), ("z", "じゃあ賭けるのだ。まず2つの曲を聞いてほしいのだ。"),
 ("play", "ab_a", "1つめ"), ("play", "ab_b", "2つめ"),
 ("m", "別の曲じゃない。ゆったりと、せかせかよ。"), ("z", "上の音を消して、下の音だけにしてみるのだ。"),
 ("play", "ab_bass", "下の音だけ（1つめ → 2つめ）"),
 ("m", "あれ。下はまったく同じ。"), ("z", "この8つの和音が、カノン進行なのだ。"),
 ("play", "chords8", "カノン進行の8つの和音"),
 ("m", "聞いたことある。でも、これで10分はもたないわよ。"), ("z", "最後に、歌を3つ同時に乗せてみせるのだ。"), ("m", "全部聞き分けられたら、あんたの勝ちね。"),
 ("ch", "2　300年前の、同じ8つ"),
 ("z", "もとは300年以上前の曲なのだ。"), ("z", "パッヘルベルという人の、カノンという曲なのだ。"), ("m", "昔の人が、丁寧に作りこんだ曲なんでしょ。"),
 ("z", "それが、低い音は同じ8つを繰り返すだけなのだ。"),
 ("play", "two_cycles", "1周め → 2周め"),
 ("m", "2周めは忙しくなったわよ。下も変えたでしょ。"), ("z", "下だけ並べて、聞いてみるのだ。"),
 ("play", "bass_twice", "下の音だけ（1周め → 2周め）"),
 ("m", "同じだわ。まさか、最後までずっとこれ？"), ("z", "最後までずっとなのだ。"), ("m", "手抜きじゃない。"),
 ("z", "楽譜が初めて出版されたのは、1919年なのだ。"), ("z", "広く知られたのは、1968年の録音からなのだ。"), ("m", "長いあいだ、埋もれてた曲なのね。"),
 ("z", "下が同じだから、上で何が起きたかを追えるのだ。"),
 ("ch", "3　追いかけっこ"),
 ("z", "青い玉が弾くのが、最初の旋律なのだ。"),
 ("play", "v1", "青：最初の旋律"),
 ("m", "ゆっくり下がっていく音ね。"), ("z", "2小節あとに、赤い玉が入るのだ。"), ("z", "赤は、何を弾くと思うのだ？"), ("m", "青の続きを弾くんでしょ。"),
 ("play", "v12", "青のあとから、赤が入る"),
 ("m", "待って。赤が弾いたの、青の最初と同じ音よ。"), ("z", "そうなのだ。同じ旋律を、遅れて追いかけるのだ。"), ("z", "3人めの緑も、同じなのだ。"),
 ("play", "v123", "青 → 赤 → 緑"),
 ("m", "3人とも同じ曲を、別の場所から始めてるのね。"), ("z", "これがカノン。追いかけっこの音楽なのだ。"),
 ("ch", "4　実験：順番と足元"),
 ("m", "でも和音の順番なんて、どうでもいいでしょ。"), ("z", "最後の2枚だけ、入れかえてみるのだ。"), ("z", "どっちが元の順番か、当ててほしいのだ。"),
 ("play", "order_a", "A"), ("play", "order_b", "B"),
 ("m", "Aのほうが、ちゃんと家に帰った感じがした。"), ("z", "正解なのだ。Aが元の順番なのだ。"),
 ("z", "次は、いちばん下の音なのだ。2つを聞き比べるのだ。"),
 ("play", "bass_orig", "もとの低い音"), ("play", "bass_step", "低い音だけ替えたもの"),
 ("m", "2つめは、階段みたいに下がった。和音も替えたでしょ。"), ("z", "和音は同じなのだ。"), ("z", "和音の中の音を、いちばん下に置き直しただけなのだ。"),
 ("m", "同じ和音でも、足元で景色が変わるのね。"),
 ("ch", "5　実験：着替えさせる"),
 ("m", "でも速さを変えたら、もう別の曲でしょ。"), ("z", "1つずつ替えてみるのだ。まずは速さ。"),
 ("play", "slow", "ゆっくり"), ("play", "fast", "速く"),
 ("m", "速いと、前へ転がっていく感じね。"), ("z", "次は刻み方なのだ。和音の長さは同じなのだ。"),
 ("play", "once", "和音ごとに1音"), ("play", "sub", "和音ごとに4音"),
 ("z", "最後は楽器なのだ。"),
 ("play", "inst_a", "ビブラフォン"), ("play", "inst_b", "ナイロン弦のギター"),
 ("z", "3つとも替えると、こうなるのだ。"),
 ("play", "all", "速さ・刻み方・楽器を全部替えた"),
 ("m", "もう別の曲にしか聞こえない。"), ("z", "それでも和音は、あの8つのままなのだ。"),
 ("ch", "6　実験：歌を3つ乗せる"),
 ("m", "さて、賭けの時間よ。歌を3つ乗せるんでしょ。"), ("z", "まず1曲ずつなのだ。青は、きらきら星。"),
 ("play", "twinkle", "青：きらきら星"),
 ("z", "緑は、蛍の光。"),
 ("play", "auld", "緑：蛍の光"),
 ("z", "だいだいは、もろびとこぞりて。"),
 ("play", "joy", "だいだい：もろびとこぞりて"),
 ("m", "3つとも、ちゃんと合ってる。でも同時は無理でしょ。"), ("z", "そのまま重ねると、こうなるのだ。"),
 ("play", "mash_fail", "3つを同じ高さで、同時に"),
 ("m", "ほら、ごちゃごちゃ。私の勝ちね。"), ("z", "入る場所と高さを、ずらすのだ。"), ("z", "青、緑、だいだいの順に入るのだ。"),
 ("play", "mash_ok", "青 → 緑（高く）→ だいだい（低く）"),
 ("m", "青、緑、だいだい。全部聞こえた。"), ("z", "下の8つが同じだから、上は自由に重ねられるのだ。"), ("m", "負けました。"),
 ("ch", "7　おさらい"),
 ("z", "おさらいなのだ。下の8つは、ずっと同じ。"), ("z", "順番と足元で、景色が変わる。"), ("z", "速さや楽器を替えても、和音はそのまま。"),
 ("m", "次に街で聞こえたら、低い音を数えてみるわ。"), ("z", "最後に、パッヘルベルのカノンを通して弾くのだ。"), ("m", "赤が入る場所、今度は当てるわよ。"),
 ("play", "canon_full", "パッヘルベルのカノン（短くまとめた版）"),
]
CLIPS = M.clips()
VC = {0: (86, 214, 196), 1: (110, 170, 255), 2: (255, 120, 110), 3: (130, 226, 130), 4: (255, 176, 84), 9: (150, 156, 176)}
BD = "build_canontalk"; os.makedirs(BD, exist_ok=True)

# ---------- 声 ----------
def voices():
    from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
    from scipy.signal import resample_poly
    A = "vv_assets"; lib = sorted(glob.glob(f"{A}/**/libvoicevox_onnxruntime.so.*", recursive=True))[0]; syn = None; res = {}; rd = sorted(READ.items(), key=lambda kv: -len(kv[0]))
    for it in SCRIPT:
        if it[0] not in SPK: continue
        key = hashlib.md5(repr((it, SPEED, rd)).encode()).hexdigest()[:12]; p = f"{BD}/v_{key}.npy"
        if not os.path.exists(p):
            if syn is None:
                syn = Synthesizer(Onnxruntime.load_once(filename=lib), OpenJtalk(f"{A}/open_jtalk_dic_utf_8-1.11"))
                with VoiceModelFile.open(f"{A}/0.vvm") as m: syn.load_voice_model(m)
            r = it[1]
            for a, b in rd: r = r.replace(a, b)
            sid = SPK[it[0]]["style"]; q = syn.create_audio_query(r, sid); q.speed_scale = SPEED; q.pre_phoneme_length = .05; q.post_phoneme_length = .12
            w = wave.open(io.BytesIO(syn.synthesis(q, sid))); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
            x = resample_poly(x, SR, w.getframerate()).astype(np.float32); x *= .11 / (np.sqrt((x ** 2).mean()) + 1e-9); np.save(p, x)
        res[it] = np.load(p)
    return res

# ---------- 時間割 ----------
GAP, PLAY_PRE, PLAY_POST, CH_SEC = .28, .5, .5, 2.2
def timeline(V):
    """[(始まり, 終わり, 種類, 中身, 章の番号)]"""
    t = .6; out = []; ch = -1
    for it in SCRIPT:
        if it[0] == "ch": ch += 1; out.append((t, t + CH_SEC, "ch", it, ch)); t += CH_SEC
        elif it[0] == "play": t += PLAY_PRE; d = CLIPS[it[1]]["dur"]; out.append((t, t + d, "play", it, ch)); t += d + PLAY_POST
        else: d = len(V[it]) / SR; out.append((t, t + d, "say", it, ch)); t += d + GAP
    return out, t + 1.5

# ---------- 音 ----------
def audio(TL, DUR, V, path):
    import pleasant as P
    st = np.zeros((int(DUR * SR) + SR, 2), np.float64); cache = {}
    def tone(m, inst, vel):
        k = (m, inst, round(vel, 2))
        if k not in cache: cache[k] = P.tone(m, inst, vel).astype(np.float64)
        return cache[k]
    for t0, t1, kind, it, ch in TL:
        if kind == "say":
            x = V[it]; a = int(t0 * SR); pan = .44 if it[0] == "z" else .56; st[a:a + len(x), 0] += x * math.cos(pan * math.pi / 2) * 1.35; st[a:a + len(x), 1] += x * math.sin(pan * math.pi / 2) * 1.35
        elif kind == "play":
            for t, m, d, v, inst, vel in CLIPS[it[1]]["notes"]:
                if vel <= 0: continue
                x = tone(m, inst, vel); n = min(len(x), int((d + .25) * SR)); x = x[:n].copy(); r = min(n, int(.12 * SR)); x[-r:] *= np.linspace(1, 0, r); x *= np.exp(-np.arange(n) / (SR * (.9 if v in (0, 9) else .55)))
                a = int((t0 + t) * SR); pan = {0: .5, 9: .5, 1: .36, 2: .64, 3: .42, 4: .58}.get(v, .5); g = .5 * vel ** 1.3
                st[a:a + n, 0] += x * g * math.cos(pan * math.pi / 2); st[a:a + n, 1] += x * g * math.sin(pan * math.pi / 2)
    st = st[:int(DUR * SR)]; st = P.loud(st, -15.0)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
    return path

# ---------- 絵 ----------
X0, X1, Y0, Y1 = 150, 1770, 190, 730
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); g = (yy / H)[..., None]; bg = np.array([20, 22, 34], np.float32) * (1 - g) + np.array([30, 28, 44], np.float32) * g
    bg *= (1 - .28 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2)[..., None]
    cv2.rectangle(bg, (X0 - 30, Y0 - 30), (X1 + 30, Y1 + 30), (26, 28, 42), -1, cv2.LINE_AA); cv2.rectangle(bg, (X0 - 30, Y0 - 30), (X1 + 30, Y1 + 30), (58, 62, 84), 2, cv2.LINE_AA)
    return np.clip(bg, 0, 255).astype(np.uint8)
BG = make_bg()
def glow_sprite(r):
    yy, xx = np.mgrid[-r * 3:r * 3 + 1, -r * 3:r * 3 + 1].astype(np.float32); d = np.sqrt(xx ** 2 + yy ** 2) / r; return (np.exp(-d * d / 1.2) * .55 + np.exp(-d * d / .18) * .5).astype(np.float32)
GS = {r: glow_sprite(r) for r in (14, 20, 34, 46)}
def add_glow(img, x, y, r, col, gain=1.0):
    s = GS[r]; k = s.shape[0] // 2; x, y = int(x), int(y); x0, y0, x1, y1 = max(0, x - k), max(0, y - k), min(W, x + k + 1), min(H, y + k + 1)
    if x1 <= x0 or y1 <= y0: return
    sub = s[y0 - (y - k):y1 - (y - k), x0 - (x - k):x1 - (x - k)]; reg = img[y0:y1, x0:x1].astype(np.float32); reg += sub[..., None] * np.array(col, np.float32)[None, None, :] * gain; img[y0:y1, x0:x1] = np.clip(reg, 0, 255).astype(np.uint8)
def ball(img, x, y, r, col, gain=1.0):
    add_glow(img, x, y, 34 if r > 12 else 20, col, .8 * gain); cv2.circle(img, (int(x * 16), int(y * 16)), int(r * 16), tuple(int(min(255, v * .45 + 150)) for v in col), -1, cv2.LINE_AA, 4); cv2.circle(img, (int((x - r * .2) * 16), int((y - r * .2) * 16)), int(r * .55 * 16), (255, 255, 248), -1, cv2.LINE_AA, 4)
_txt = {}
def text_sprite(s, size, col, bold=True, maxw=None):
    k = (s, size, col, bold, maxw)
    if k not in _txt:
        f = fnt(size, bold); w = int(f.getlength(s)) + 8
        while maxw and w > maxw and size > 20: size -= 2; f = fnt(size, bold); w = int(f.getlength(s)) + 8
        im = Image.new("RGBA", (w, int(size * 1.5)), (0, 0, 0, 0)); ImageDraw.Draw(im).text((4, int(size * .72)), s, font=f, fill=col + (255,), anchor="lm"); a = np.asarray(im, np.float32) / 255; _txt[k] = (a[..., :3] * 255, a[..., 3:4])
    return _txt[k]
def put_text(img, s, x, y, size, col, bold=True, anchor="m", alpha=1.0, maxw=None):
    rgb, a = text_sprite(s, size, col, bold, maxw); h, w = a.shape[:2]; x0 = int(x - w / 2) if anchor == "m" else int(x) if anchor == "l" else int(x - w); y0 = int(y - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    A = a[ya - y0:yb - y0, xa - x0:xb - x0] * alpha; reg = img[ya:yb, xa:xb].astype(np.float32); img[ya:yb, xa:xb] = (reg * (1 - A) + rgb[ya - y0:yb - y0, xa - x0:xb - x0] * A).astype(np.uint8)

WIN = 15.0
def roll(img, clip, tp, cap=None):
    """楽譜の絵。tp＝実演の中の秒（None なら、鳴らす前の下見＝全部うすく）"""
    notes = clip["notes"]; dur = clip["dur"]; ms = [n[1] for n in notes]; lo, hi = min(ms) - 2, max(ms) + 2
    def Y(m): return Y1 - 18 - (m - lo) / (hi - lo) * (Y1 - Y0 - 36)
    fit = dur <= 31; t = tp if tp is not None else 0.0
    if fit: pps = (X1 - X0 - 60) / dur; xf = lambda u: X0 + 30 + u * pps
    else: pps = (X1 - X0) / WIN; head = X0 + .32 * (X1 - X0); ts = min(max(t, 0), dur); off = min(max(ts - .32 * WIN, 0), dur - WIN); xf = lambda u: X0 + (u - off) * pps
    hb = int(np.clip((Y1 - Y0) / (hi - lo) * 1.15, 12, 24))
    for ct, nm in clip["chords"]:                                                           # 和音の区切り（うすい縦線）
        x = int(xf(ct))
        if X0 <= x <= X1: cv2.line(img, (x, Y0), (x, Y1), (40, 43, 60), 1)
    act = {}
    for nt, m, d, v, inst, vel in notes:
        xa, xb = xf(nt), xf(nt + d)
        if xb < X0 or xa > X1: continue
        xa, xb = max(X0, int(xa)), min(X1, max(int(xb) - 3, int(xa) + 4)); y = int(Y(m)); col = VC[v]
        if v == 9:
            if vel > 0: cv2.rectangle(img, (xa, y - 2), (xb, y + 2), tuple(int(c * (.5 if (tp is not None and nt <= t < nt + d) else .22)) for c in col), -1)
            continue
        on = tp is not None and nt <= t < nt + d; past = tp is not None and t >= nt + d; k = 1.0 if on else .72 if past else .42 if tp is not None else .55
        cv2.rectangle(img, (xa, y - hb // 2), (xb, y + hb // 2), tuple(int(c * k) for c in col), -1, cv2.LINE_AA)
        if on: act[v] = (y, col, (t - nt) / max(d, 1e-6)); add_glow(img, (xa + xb) // 2, y, 34, col, .55 * max(.25, 1 - (t - nt) / .6))
    if tp is not None:
        px = int(xf(t)) if fit else int(head if off < dur - WIN and t > .32 * WIN else xf(t)); px = min(max(px, X0), X1); cv2.line(img, (px, Y0), (px, Y1), (120, 126, 150), 1)
        for v, (y, col, u) in sorted(act.items()): ball(img, px, y - hb // 2 - 17 - 12 * math.sin(min(1, u * 3) * math.pi) * (1 if u < .34 else 0), 16, col, 1.3)
    if cap: put_text(img, cap, X0 - 10, Y0 - 58, 40, (236, 232, 222), anchor="l")
def cards(img, clip, tp):
    cs = clip["chords"]; names = [c[1] for c in cs]
    if len(names) > 8:                                                                       # 長い実演は、カノン進行の8枚をくり返し光らせる
        idx = None if tp is None else max((i for i, c in enumerate(cs) if c[0] <= tp + 1e-6), default=None); show = M.PROG; cur = None if idx is None else (idx % 8 if names[idx] == M.PROG[idx % 8] else None)
        if idx is not None and idx == len(cs) - 1 and len(cs) % 8 == 1: cur = 0
    else: show = names; cur = None if tp is None else max((i for i, c in enumerate(cs) if c[0] <= tp + 1e-6), default=None)
    n = len(show); cw, gap = 150, 26; x0 = W / 2 - (n * cw + (n - 1) * gap) / 2; y0 = 782
    for i, nm in enumerate(show):
        x = int(x0 + i * (cw + gap)); on = cur == i
        cv2.rectangle(img, (x, y0), (x + cw, y0 + 76), (236, 222, 186) if on else (48, 50, 70), -1, cv2.LINE_AA); cv2.rectangle(img, (x, y0), (x + cw, y0 + 76), (250, 240, 210) if on else (78, 82, 108), 2, cv2.LINE_AA)
        put_text(img, nm, x + cw / 2, y0 + 38, 42, (40, 34, 26) if on else (170, 176, 200))
        if on: add_glow(img, x + cw / 2, y0 + 38, 46, (236, 210, 150), .35)

# ---------- ずんだもんの立ち絵（坂本アヒル氏の素材から作った差分。暗号化して置いてあり、GitHub の制作の場でだけ開ける。無い所では光る玉だけ） ----------
ZDIR = "assets/enc/parts"; ZH = 330; _zp = {}
def zunda(mouth, blink):
    k = f"通常_{mouth}_{1 if blink else 0}"
    if k not in _zp:
        p = next((q for q in (f"{ZDIR}/{k}.png", f"{ZDIR}/通常_{mouth}_0.png", f"{ZDIR}/通常_0_0.png") if os.path.exists(q)), None)
        if p is None: _zp[k] = None
        else: im = Image.open(p).convert("RGBA"); im = im.resize((int(im.width * ZH / im.height), ZH), Image.LANCZOS); a = np.asarray(im, np.float32) / 255; _zp[k] = (a[..., :3] * 255, a[..., 3:4])
    return _zp[k]
def put_rgba(img, sp, x0, y0):
    rgb, a = sp; h, w = a.shape[:2]; xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    A = a[ya - y0:yb - y0, xa - x0:xb - x0]; reg = img[ya:yb, xa:xb].astype(np.float32); img[ya:yb, xa:xb] = (reg * (1 - A) + rgb[ya - y0:yb - y0, xa - x0:xb - x0] * A).astype(np.uint8)

def build():
    V = voices(); TL, DUR = timeline(V); NF = int(DUR * FPS)
    env = {}
    for it, x in V.items():
        n = len(x) // (SR // FPS) + 1; e = np.nan_to_num(np.array([np.sqrt((x[i * (SR // FPS):(i + 1) * (SR // FPS)] ** 2).mean() + 1e-12) if i * (SR // FPS) < len(x) else 0.0 for i in range(n)])); env[it] = np.clip(e / .16, 0, 1)
    # せりふ・章の間に見せる実演：その章の「次に鳴らすもの」。無ければ「直前に鳴らしたもの」
    ctx = []
    for i, (t0, t1, kind, it, ch) in enumerate(TL):
        nx = next((x for x in TL[i + 1:] if x[4] == ch and x[2] == "play"), None); pv = next((x for x in reversed(TL[:i]) if x[4] == ch and x[2] == "play"), None)
        near = nx is not None and sum(1 for x in TL[i + 1:TL.index(nx)] if x[2] == "say") <= 1          # 次の実演の直前（残り1行まで）は、次の楽譜を先に見せる。それより前は、いま聞いた楽譜を残す
        ctx.append(nx if (near or pv is None) else pv)
    return V, TL, DUR, NF, env, ctx
def make_frame(fi, S):
    V, TL, DUR, NF, env, ctx = S; t = fi / FPS; img = BG.copy()
    i = max((k for k, x in enumerate(TL) if x[0] <= t), default=0); t0, t1, kind, it, ch = TL[i]; inside = t < t1
    chs = [x for x in TL if x[2] == "ch"]; title = chs[ch][3][1] if ch >= 0 else ""
    if title: put_text(img, title, X0 - 20, 80, 46, (255, 226, 122), anchor="l")
    put_text(img, "カノン進行は、なぜ飽きないのか", X1 + 20, 80, 30, (150, 156, 180), bold=False, anchor="r")
    spk = None
    if kind == "play" and inside:
        c = CLIPS[it[1]]; roll(img, c, t - t0, it[2]); cards(img, c, t - t0)
    else:
        cx = ctx[i] if kind != "play" else (ctx[i + 1] if i + 1 < len(ctx) and TL[i + 1][2] != "ch" else None)
        if kind == "play" and not inside and i + 1 < len(TL) and TL[i + 1][2] == "play": cx = TL[i + 1]
        if cx is not None:
            c = CLIPS[cx[3][1]]; done = cx[1] <= t; roll(img, c, c["dur"] - .01 if done else None, cx[3][2]); cards(img, c, None)
        if kind == "say" and inside: spk = it[0]
    for k, (x, lab) in (("z", (118, "ずんだもん")), ("m", (W - 118, "めたん"))):
        col = SPK[k]["col"]; on = spk == k; e = float(env[it][min(len(env[it]) - 1, int((t - t0) * FPS))]) if on else 0.0
        if k == "z":
            zp = zunda(0 if not on else (2 if e > .5 else 1 if e > .16 else 0), (t % 4.3) < .13)
            if zp is not None:
                if on: add_glow(img, 150, 900, 46, col, .5)
                put_rgba(img, zp, 150 - zp[1].shape[1] // 2, H - ZH + 14 - int(6 * e)); continue
        if on: ball(img, x, 950, 26 + 10 * e, col, 1.0 + e)
        else: cv2.circle(img, (x, 950), 20, tuple(int(v * .32) for v in col), -1, cv2.LINE_AA); cv2.circle(img, (x, 950), 20, tuple(int(v * .5) for v in col), 2, cv2.LINE_AA); put_text(img, lab, x, 1022, 26, col if on else tuple(int(v * .6) for v in col), bold=False)
    if spk:
        col = tuple(int(v * .35 + 165) for v in SPK[spk]["col"]); s = it[1]; rgb, a = text_sprite(s, 54, col, True, 1380); h, w = a.shape[:2]
        cv2.rectangle(img, (int(W / 2 - w / 2 - 34), 950 - 52), (int(W / 2 + w / 2 + 34), 950 + 52), (14, 15, 24), -1, cv2.LINE_AA); cv2.rectangle(img, (int(W / 2 - w / 2 - 34), 950 - 52), (int(W / 2 + w / 2 + 34), 950 + 52), tuple(int(v * .5) for v in SPK[spk]["col"]), 2, cv2.LINE_AA)
        put_text(img, s, W / 2, 950, 54, col, maxw=1380)
    if kind == "ch" and inside:                                                              # 章の頭：題を大きく
        u = (t - t0) / CH_SEC; a = min(1, u / .15, (1 - u) / .2); ov = img.astype(np.float32) * (1 - .78 * a); img = ov.astype(np.uint8); put_text(img, it[1], W / 2, 500, 84, (255, 232, 150), alpha=a)
    if t < .5: img = (img.astype(np.float32) * (t / .5)).astype(np.uint8)
    if t > DUR - .8: img = (img.astype(np.float32) * max(0, (DUR - t) / .8)).astype(np.uint8)
    return img

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; S = build(); V, TL, DUR, NF, env, ctx = S
    if cmd == "info":
        say = sum(x[1] - x[0] for x in TL if x[2] == "say"); pl = sum(x[1] - x[0] for x in TL if x[2] == "play"); print(f"長さ {DUR / 60:.1f} 分（語り {say / 60:.1f} 分・実演 {pl / 60:.1f} 分）。せりふ {sum(1 for x in TL if x[2] == 'say')} 行")
        print("章立て（説明欄用）："); [print(f"{int(x[0] // 60)}:{int(x[0] % 60):02d} {x[3][1].split('　', 1)[1]}") for x in TL if x[2] == "ch"]; pc = next(x for x in TL if x[2] == "play" and x[3][1] == "canon_full"); print(f"{int(pc[0] // 60)}:{int(pc[0] % 60):02d} パッヘルベルのカノン（通し）"); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [1.5, 8, 14, 40, 120, 250, 400, DUR - 60]
        for x in secs: Image.fromarray(make_frame(int(x * FPS), S)).save(f"{BD}/s_{x:06.1f}.jpg", quality=88)
        print("ok"); sys.exit()
    wav = audio(TL, DUR, V, f"{BD}/a.wav"); out = "output/canontalk1.mp4"; os.makedirs("output", exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for fi in range(NF):
        p.stdin.write(make_frame(fi, S).tobytes())
        if fi % 1800 == 0: print("frame", fi, "/", NF, flush=True)
    p.stdin.close(); p.wait(); print(out, round(DUR / 60, 2), "分")
