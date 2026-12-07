# zcomment.py — ずんだもんが今週のコメントにハイテンションで返す（縦のショート 1080×1920・30コマ）
#   12/7「ずんだもんもっと早口に」→ 速さ 1.20→1.42。「今週って今週？」→ 月曜なので「今週」はおかしい。「この1週間（12/1〜12/7）」に
#   持ち主 12/7「ずんだもんがスーパハイテンションでコメント返してる動画作って初期BGMと立ち絵のアップとか使いまくって」
#     「コメントは実際に返したコメントでもいいよ」「今週１週間のコメント欄でなんか特徴的だったやつと1番コメントのついた動画の、動画にしましょう」
#     「ちいかわのうさぎくらいのテンションで」（勢いだけ。決めゼリフはまねしない）→ 台本の案に「はい」
#   コメントは 12/1〜12/7 に妄想科学へ来た実際のもの（Studio で読んだ）。名前は出さず、文だけ出す
#   絵：上に大きなテロップ、まん中に元の動画の切り抜き（assets/zcom/）とコメントのカード、下にずんだもんの立ち絵。叫ぶ行は顔のアップ
#   立ち絵は assets/enc/parts（坂本アヒル氏の素材から作った差分。暗号化して置き、制作の場でだけ開く）。BGM は初期の妄想科学と同じ「ムード２」（assets/enc/bgm_trivia_mood2.mp3、無ければ BGM なしで試し）
#   python3 tools/zcomment.py stills ／ all → output/zcomment1_ja.mp4
import glob, hashlib, io, math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
T.FPS = 30
W, H, FPS, SR = T.W, T.H, 30, 48000
BD = "build_zcom"; os.makedirs(BD, exist_ok=True)
PARTS = "assets/enc/parts"; BGM = "assets/enc/bgm_trivia_mood2.mp3"
BGM_CREDIT = "ムード２ / 今川彰人オーケストラ（OpenTracks（旧DOVA-SYNDROME））"
FONT = "bigface/fonts/ZenMaruGothic-Bold.ttf"
_f = {}
def fnt(s):
    if s not in _f: _f[s] = ImageFont.truetype(FONT, s)
    return _f[s]

# ---------- 台本 ----------
#   ("say", せりふ, 顔, アップか)：ずんだもんが言う。アップのときは顔を大きく
#   ("cm", コメントの文, いいね数)：カードが出る（声なし・ポンという音）。("rp", 返信の文)：カードの下に返信が足される
#   ("clip", 名前)：まん中の動画を替える
SCRIPT = [
    ("clip", "tri_a"),
    ("say", "この1週間のコメント、返していくのだ！", "ドヤ", True),   # 12/7 持ち主「全部は読んでない」→「ぜんぶ読む」をやめる
    ("say", "この1週間でいちばんコメントが来たのは、三角形が4つに割れる動画なのだ！", "指差し", False),
    ("cm", "天の川みたいでめっちゃ綺麗", 11),
    ("say", "天の川！？それもう宇宙なのだ！", "驚き", True),
    ("clip", "tri_b"),
    ("cm", "最後フラクタル構造なのだ！ぱないのだ！", 0),
    ("say", "ボクより先に言われたのだ！フラクタルなのだ！", "焦り", True),
    ("cm", "ちょうど全部同じ形で集まるわけなかろう！！", 1),
    ("say", "それが集まるのだ！4つに割っても、ぜんぶ同じ形の三角形なのだ！", "ドヤ", False),
    ("clip", "canon"),
    ("clear",),
    ("say", "ボールが18秒でぜんぶそろう動画には、こんなコメントが来たのだ！", "指差し", False),   # 12/7「18秒…はよくわからない。ちゃんと経緯を説明して実際にきたコメントをぽんぽんぽんと見せないと」
    ("cm", "最小公倍数求める問題として出てきそう", 272),
    ("say", "いいね272！？みんな算数好きすぎなのだ！", "驚き", True),   # 12/7 持ち主「272いいねに触れてあげたら」
    ("rp", "ずんだもん：まさに最小公倍数っぽいのだ！テストに出たらちょっと楽しいかもしれないのだ"),
    ("rp", "っぽいとかじゃなくて最小公倍数なんよ"),
    ("rp", "分子が固定で分母が違うのでどちらかというと最大公約数"),
    ("say", "コメント欄で算数バトルが始まってるのだ！ボクもまぜてほしいのだ！", "焦り", True),
    ("clip", "suri"),
    ("cm", "寝るのにちょうどいいのだ", 0),
    ("say", "寝てほしいのだ。でも今はボクがうるさいのだ！", "焦り", True),
    ("cm", "謎に登録者1000超えてないのなんで？良い動画しかないのに", 0),
    ("say", "それボクも知りたいのだ！", "泣き", True),
    ("say", "年内登録者1000人目指してるのだ！", "ドヤ", False),   # 12/7 持ち主の文のまま
    ("clear",),   # 12/7 持ち主「最後は1000人の下からチャンネル高評価〜につなげれば」
    ("say", "チャンネル登録・高評価　その他もろもろの愛を僕に送るのだ！", "指差し", True),   # 12/7 持ち主：テロップはこの文、読みは「そのたもろもろもろ…」で終わる
]
READ = {"1000人": "せんにん", "僕": "ボク", "年内": "ねんない", "高評価": "こうひょうか", "いいね272": "いいねにひゃくななじゅうに", "4つ": "よっつ", "18秒": "じゅうハチびょう", "1000": "せん", "天の川": "あまのがわ", "1週間": "いっしゅうかん", "来週": "らいしゅう", "算数": "さんすう"}
VO = {"チャンネル登録・高評価　その他もろもろの愛を僕に送るのだ！": "チャンネルとうろく、こうひょうか、そのた" + "もろ" * 12}   # 声だけ別の文（12/7 持ち主「よみはそのたもろもろもろ…で終わろう」）
SPEED, PITCH, INTON = 1.42, .05, 1.55
FAST = {"この1週間のコメント、返していくのだ！": 1.62, "この1週間でいちばんコメントが来たのは、三角形が4つに割れる動画なのだ！": 1.62, "天の川！？それもう宇宙なのだ！": 1.55, "ボクより先に言われたのだ！フラクタルなのだ！": 1.55}   # 12/7「序盤はかなりテンポ良く」
# 12/7「そうなのだ！とか ありがとうなのだはちょっと冗長かな前半は」→ 天の川・フラクタルの行を短く
END_CUT = 4.2                                                   # 12/7「最後ずっともろもろ言いながら動画終わりたい」：言い終わる前に、この秒で切って終わる                         # ハイテンション：少し速く、少し高く、抑揚を大きく
STYLE = 3
BR = {"ボールが18秒でぜんぶそろう動画には、こんなコメントが来たのだ！": "ボールが18秒でぜんぶそろう動画には、\nこんなコメントが来たのだ！",
      "いいね272！？みんな算数好きすぎなのだ！": "いいね272！？\nみんな算数好きすぎなのだ！",
      "この1週間のコメント、返していくのだ！": "この1週間のコメント、\n返していくのだ！",
      "この1週間でいちばんコメントが来たのは、三角形が4つに割れる動画なのだ！": "この1週間でいちばんコメントが来たのは、\n三角形が4つに割れる動画なのだ！",
      "天の川！？それもう宇宙なのだ！": "天の川！？\nそれもう宇宙なのだ！",
      "ボクより先に言われたのだ！フラクタルなのだ！": "ボクより先に\n言われたのだ！フラクタルなのだ！",
      "それが集まるのだ！4つに割っても、ぜんぶ同じ形の三角形なのだ！": "それが集まるのだ！4つに割っても、\nぜんぶ同じ形の三角形なのだ！",
      "コメント欄で算数バトルが始まってるのだ！ボクもまぜてほしいのだ！": "コメント欄で算数バトルが\n始まってるのだ！まぜてほしいのだ！",
      "答えは18秒、そこはみんな同じなのだ！": "答えは18秒、\nそこはみんな同じなのだ！",
      "それボクも知りたいのだ！": "それボクも\n知りたいのだ！",
      "年内登録者1000人目指してるのだ！": "年内登録者\n1000人目指してるのだ！",
      "チャンネル登録・高評価　その他もろもろの愛を僕に送るのだ！": "チャンネル登録・高評価\nその他もろもろの愛を\n僕に送るのだ！",
      "寝てほしいのだ。でも今はボクがうるさいのだ！": "寝てほしいのだ。\nでも今はボクがうるさいのだ！",
      "来週もコメント待ってるのだ！": "来週も\nコメント待ってるのだ！"}   # テロップの改行（語の途中で切らない）
CM_SEC, RP_SEC, GAP = 1.05, .75, .05

def voices():
    from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
    from scipy.signal import resample_poly
    A = "vv_assets"; lib = sorted(glob.glob(f"{A}/**/libvoicevox_onnxruntime.so.*", recursive=True))[0]; syn = None; res = {}
    rd = sorted(READ.items(), key=lambda kv: -len(kv[0]))
    for it in SCRIPT:
        if it[0] != "say": continue
        key = hashlib.md5(repr((VO.get(it[1], it[1]), FAST.get(it[1], SPEED), PITCH, INTON, STYLE, rd)).encode()).hexdigest()[:12]; p = f"{BD}/v_{key}.npy"
        if not os.path.exists(p):
            if syn is None:
                syn = Synthesizer(Onnxruntime.load_once(filename=lib), OpenJtalk(f"{A}/open_jtalk_dic_utf_8-1.11"))
                with VoiceModelFile.open(f"{A}/0.vvm") as m: syn.load_voice_model(m)
            r = VO.get(it[1], it[1])
            for a, b in rd: r = r.replace(a, b)
            q = syn.create_audio_query(r, STYLE); q.speed_scale = FAST.get(it[1], SPEED); q.pitch_scale = PITCH; q.intonation_scale = INTON; q.pre_phoneme_length = .03; q.post_phoneme_length = .06
            w = wave.open(io.BytesIO(syn.synthesis(q, STYLE))); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
            x = resample_poly(x, SR, w.getframerate()).astype(np.float32); x *= .12 / (np.sqrt((x ** 2).mean()) + 1e-9); np.save(p, x)
        res[it[1]] = np.load(p)
    return res

def timeline(V):
    """[(始まり, 終わり, 項目)] と、その時のクリップ・カード（コメントと返信）"""
    t = .0; out = []; clip = None; card = None; first_cm = True
    for it in SCRIPT:
        if it[0] == "clip": clip = it[1]; continue
        if it[0] == "clear": card = None; continue                 # 呼びかけの行はカードを消す（3行のテロップと重なるので）
        if it[0] == "cm": card = dict(text=it[1], likes=it[2], t0=t, rp=[]); d = .80 if first_cm else CM_SEC; first_cm = False   # 最初のカードは短く
        elif it[0] == "rp": card = dict(card, rp=card["rp"] + [(it[1], t)]); d = RP_SEC
        elif it[1] in VO: d = END_CUT                            # 最後の行：言い終わる前に動画が終わる
        else: d = len(V[it[1]]) / SR + (0 if it[1] in FAST else GAP)
        out.append(dict(t0=t, t1=t + d, it=it, clip=clip, card=card)); t += d
    return out, t

# ---------- 絵の部品 ----------
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b = np.zeros((H, W, 3), np.float32)
    top, bot = np.array([.16, .22, .14]), np.array([.07, .09, .07])               # 暗いずんだ色（つや消し）
    v = (yy / H)[..., None]; b[:] = top * (1 - v) + bot * v
    stripe = ((np.floor((xx + yy * .55) / 46) % 2) == 0).astype(np.float32); b *= (1 + .045 * stripe)[..., None]
    return np.clip(b, 0, 1)
BG = make_bg()
def burst_lines():
    """アップのときの集中線（細く、うすく）"""
    m = np.zeros((H, W), np.float32); rng = np.random.default_rng(3); cx, cy = W / 2, 1180
    for k in range(90):
        a = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(560, 760); wd = rng.uniform(.004, .012)
        p = np.array([[cx + math.cos(a - wd) * 2200, cy + math.sin(a - wd) * 2200], [cx + math.cos(a) * r0, cy + math.sin(a) * r0], [cx + math.cos(a + wd) * 2200, cy + math.sin(a + wd) * 2200]], np.int32)
        cv2.fillConvexPoly(m, p, 1.0, cv2.LINE_AA)
    return cv2.GaussianBlur(m, (0, 0), 1.2)
BURST = burst_lines()

_zc = {}
def zunda(face, mouth, blink, h):
    h = int(round(h / 8) * 8)
    for f in (face, "通常"):
        for b in ((blink, 0) if blink else (0,)):
            p = f"{PARTS}/{f}_{mouth}_{b}.png"; k = (p, h)
            if k not in _zc and len(_zc) > 120: _zc.clear()
            if k not in _zc and os.path.exists(p):
                im = Image.open(p).convert("RGBA"); im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
                a = np.asarray(im, np.float32) / 255; _zc[k] = (a[..., :3], a[..., 3:4])
            if k in _zc: return _zc[k]
    return None
def put(buf, sp, x0, y0, al=1.0):
    if sp is None: return
    rgb, a = sp; h, w = a.shape[:2]; xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    A = a[ya - y0:yb - y0, xa - x0:xb - x0] * al; buf[ya:yb, xa:xb] = buf[ya:yb, xa:xb] * (1 - A) + rgb[ya - y0:yb - y0, xa - x0:xb - x0] * A

class Clip:
    def __init__(self, name):
        self.cap = cv2.VideoCapture(f"assets/zcom/{name}.mp4"); self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)); self.i = -1; self.fr = None
    def get(self, k):
        k = k % max(1, self.n - 1)
        if k < self.i or self.fr is None: self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0); self.i = -1
        while self.i < k:
            ok, f = self.cap.read()
            if not ok: break
            self.i += 1; self.fr = f
        return self.fr
CLIPS = {}
CW, CY = 860, 1010                                              # 動画の窓の幅と、まん中の高さ
def clip_img(name, k):
    if name not in CLIPS: CLIPS[name] = Clip(name)
    f = CLIPS[name].get(k); f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB); h = int(f.shape[0] * CW / f.shape[1])
    return cv2.resize(f, (CW, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def ease_pop(u):
    """0→1 で少し行きすぎて戻る（カードが出るとき）"""
    u = min(max(u, 0), 1); return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2 if u < 1 else 1.0

def wrap(s, f, maxw):
    lines, cur = [], ""
    for ch in s:
        if f.getlength(cur + ch) > maxw and cur: lines.append(cur); cur = ch
        else: cur += ch
    lines.append(cur)
    for i in range(1, len(lines)):                                # 行頭に句読点・小書きの字が来ないように
        while lines[i] and lines[i][0] in "、。！？ー」）ぁぃぅぇぉっゃゅょ":
            lines[i - 1] += lines[i][0]; lines[i] = lines[i][1:]
    return [l for l in lines if l]

def card_layer(card, t):
    """コメントのカード（RGBA の PIL 画像）と、その出かたの倍率"""
    f = fnt(54); fs = fnt(38); lines = wrap(card["text"], f, 760)
    rps = [(s, t0) for s, t0 in card["rp"] if t >= t0]
    hh = 70 + 74 * len(lines) + (84 if card["likes"] >= 100 else 60 if card["likes"] else 10) + sum(20 + 56 * len(wrap(s, fs, 680)) for s, _ in rps) + 20
    im = Image.new("RGBA", (880, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 10, 874, hh - 2), 34, fill=(0, 0, 0, 90))
    d.rounded_rectangle((0, 0, 868, hh - 12), 34, fill=(250, 246, 236, 255), outline=(150, 210, 120, 255), width=6)
    d.text((40, 30), "視聴者のコメント", font=fnt(30), fill=(110, 150, 90, 255))
    y = 78
    for l in lines: d.text((40, y), l, font=f, fill=(40, 36, 32, 255)); y += 74
    if card["likes"] >= 100:                                       # いいねの多いコメントは、数を大きく
        d.text((40, y + 2), f"いいね {card['likes']:,}", font=fnt(60), fill=(220, 70, 96, 255)); y += 84
    elif card["likes"]:
        d.text((40, y + 2), f"いいね {card['likes']:,}", font=fnt(34), fill=(220, 90, 110, 255)); y += 60
    for s, t0 in rps:
        y += 14; d.rounded_rectangle((70, y, 838, y + 56 * len(wrap(s, fs, 680)) + 14), 20, fill=(232, 238, 226, 255))
        for l in wrap(s, fs, 680): d.text((96, y + 8), l, font=fs, fill=(60, 70, 56, 255)); y += 56
        y += 6
    return im

def telop(d, s, y0=300):
    lines = BR.get(s, s).split("\n"); size = 84
    while size > 40 and max(fnt(size).getlength(l) for l in lines) > 900: size -= 2
    f = fnt(size); lh = int(size * 1.22); y0 += 40 if len(lines) >= 3 else 0; y = y0 - (len(lines) - 1) * lh / 2   # 3行は見出しに重ならないよう下げる
    for l in lines:
        d.text((W / 2, y), l, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=10, stroke_fill=(40, 92, 30, 255)); y += lh

# ---------- 1コマ ----------
def make_frame(fi, S):
    V, TL, DUR, env = S; t = fi / FPS; buf = BG.copy()
    cur = next((x for x in TL if x["t0"] <= t < x["t1"]), TL[-1]); it = cur["it"]
    say = it[0] == "say"; close = say and it[3]
    # まん中の動画
    if cur["clip"]:
        im = clip_img(cur["clip"], fi); h = im.shape[0]; y0 = int(CY - h / 2); x0 = (W - CW) // 2
        dim = .45 if close else 1.0
        cv2.rectangle(buf, (x0 - 8, y0 - 8), (x0 + CW + 8, y0 + h + 8), (.62, .82, .52), -1, cv2.LINE_AA)
        ya, yb = max(0, y0), min(H, y0 + h); buf[ya:yb, x0:x0 + CW] = im[ya - y0:yb - y0] * dim
    # アップの集中線
    if close:
        u = T.sstep(cur["t0"], cur["t0"] + .18, t); buf[:] = buf * (1 - .16 * u * BURST[..., None]) + np.array([.95, 1, .9]) * (.16 * u * BURST[..., None])
    # 口と目
    ln = it[1] if say else None; mouth, blink = 0, 0
    if ln:
        e = env[ln]; k = int((t - cur["t0"]) * FPS); a = e[k] if 0 <= k < len(e) else 0; mouth = 2 if a > .55 else (1 if a > .18 else 0)
        if ln in VO and k > .40 * len(e) and a > .05: mouth = (2, 1, 0, 1)[(fi // 2) % 4]   # 12/7 持ち主「もろもろ言ってる時はくちぱくぱく」：「もろ」が続く後半は口を開け閉めし続ける
    if (fi // 7) % 23 == 0: blink = 1
    face = it[2] if say else ("驚き" if it[0] in ("cm", "rp") else "通常")
    if not say:                                                  # 直前に言った顔を引きつぐ（コメントのときは驚き）
        face = "驚き"
    # 立ち絵
    if close:
        u = T.sstep(cur["t0"], cur["t0"] + .22, t); sc = 2.55 + .25 * (1 - u) * 0 + .10 * math.sin(min(1, u) * math.pi)   # ぐっと寄って、少しはねる
        sc = sc * 1.25; hz = 600 * sc; sp = zunda(face, mouth, blink, hz)
        if sp is not None:
            fx, fy = 340 * hz / 600, 220 * hz / 600; bob = 10 * math.sin(t * 9) * (mouth > 0)
            put(buf, sp, int(W / 2 - fx), int(1180 - fy + bob))
    else:
        hz = 760; hop = 0.0
        if say: hop = -26 * abs(math.sin((t - cur["t0"]) * 7.5)) * min(1, (t - cur["t0"]) / .1)
        if it[0] == "cm": hop = -60 * math.exp(-(t - cur["t0"]) / .18) * math.sin(min(1, (t - cur["t0"]) / .18) * math.pi)
        sp = zunda(face, mouth, blink, hz)
        put(buf, sp, int(W - 640), int(H - hz + 40 + hop))
    out = T.to_frame(buf, None, grain=fi)
    pil = Image.fromarray(out).convert("RGBA"); d = ImageDraw.Draw(pil)
    # コメントのカード（アップの間は上にずらして小さく残す）
    card = cur["card"]
    if card:
        cl = card_layer(card, t); u = (t - card["t0"]) / .28; s = ease_pop(u) * (.62 if close else 1.0)
        cl = cl.resize((max(1, int(cl.width * s)), max(1, int(cl.height * s))), Image.LANCZOS)
        top = 440 if not close else 430
        pil.alpha_composite(cl, (int(W / 2 - cl.width / 2), top))
    # テロップ（ほぼ全部のコマに字）
    if say: telop(d, it[1])
    elif it[0] in ("cm", "rp"): telop(d, "コメントきたのだ！" if it[0] == "cm" else "返信バトル中…！")
    d.text((W / 2, 140), "この1週間（12/1〜12/7）のコメント返し", font=fnt(40), fill=(214, 240, 196, 255), anchor="mm")
    if 1 <= TL.index(cur) <= 1: d.text((W / 2, 470), "コメント25件", font=fnt(56), fill=(255, 226, 140, 255), anchor="mm", stroke_width=6, stroke_fill=(40, 60, 30, 255))
    return np.asarray(pil.convert("RGB"))

# ---------- 音 ----------
def pop(sr=SR):
    n = int(.16 * sr); tt = np.arange(n) / sr; f = 520 + 900 * np.exp(-tt / .03)
    return (np.sin(2 * math.pi * np.cumsum(f) / sr) * np.exp(-tt / .05) * .35).astype(np.float32)
def whoosh(sr=SR):
    n = int(.28 * sr); rng = np.random.default_rng(7); x = rng.normal(0, 1, n).astype(np.float32)
    x = np.convolve(x, np.ones(24) / 24, "same"); env = np.sin(np.linspace(0, math.pi, n)) ** 2
    return (x * env * .18).astype(np.float32)
def audio(TL, DUR, V, path):
    n = int((DUR + .5) * SR); L = np.zeros(n, np.float32); R = np.zeros(n, np.float32)
    def add(x, t, pan=.5, g=1.0):
        i = int(t * SR); j = min(n, i + len(x)); L[i:j] += x[:j - i] * g * math.cos(pan * math.pi / 2) * 1.41; R[i:j] += x[:j - i] * g * math.sin(pan * math.pi / 2) * 1.41
    P, Wh = pop(), whoosh()
    for x in TL:
        it = x["it"]
        if it[0] == "say":
            add(V[it[1]], x["t0"])
            if it[3]: add(Wh, max(0, x["t0"] - .05), g=.8)
        elif it[0] == "cm": add(P, x["t0"], g=1.0)
        elif it[0] == "rp": add(P, x["t0"], g=.7)
    y = np.stack([L, R], 1)
    if os.path.exists(BGM):                                       # 初期の妄想科学と同じ BGM（音量も同じ：0.15 × 0.8）
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", BGM, "-t", f"{DUR + .5:.2f}", "-ar", str(SR), "-ac", "2", f"{BD}/bgm.wav"], check=True)
        with wave.open(f"{BD}/bgm.wav") as w: b = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32) / 32768
        m = min(len(b), n); fade = np.minimum(1, np.minimum(np.arange(m) / (.3 * SR), (m - np.arange(m)) / (.5 * SR)))[:, None]
        y[:m] += b[:m] * .15 * .8 * 4.0 * fade                  # 声を .12 RMS にそろえているので、元の比（声1：BGM .12）に合うよう4倍
    else: print("BGM なし（復号前）。試しの音")
    y *= .9 / max(1e-6, np.abs(y).max())
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())

def build():
    V = voices(); TL, DUR = timeline(V); env = {}
    for s, x in V.items():
        hop = SR // FPS; e = np.array([np.sqrt((x[i * hop:(i + 1) * hop] ** 2).mean() + 1e-12) for i in range(len(x) // hop + 1)]); env[s] = np.clip(e / .16, 0, 1)
    return V, TL, DUR, env

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    S = build(); V, TL, DUR, env = S; NF = int(DUR * FPS)
    print("長さ", round(DUR, 1), "秒")
    if cmd == "stills":
        at = [x["t0"] + min(.6, (x["t1"] - x["t0"]) * .6) for x in TL][::2]
        ims = [Image.fromarray(make_frame(int(a * FPS), S)).resize((270, 480)) for a in at]
        sh = Image.new("RGB", (270 * len(ims), 480))
        for k, im in enumerate(ims): sh.paste(im, (k * 270, 0))
        sh.save(f"{BD}/s_sheet.jpg", quality=85); print(f"{BD}/s_sheet.jpg"); sys.exit()
    os.makedirs("output", exist_ok=True); out = "output/zcomment1_ja.mp4"; audio(TL, DUR, V, f"{BD}/a.wav")
    T.encode(NF, lambda i: make_frame(i, S), f"{BD}/a.wav", out); print(out)
    with open(f"{BD}/credit.txt", "w") as f: f.write(f"声: VOICEVOX:ずんだもん\n立ち絵: 坂本アヒル\nBGM: {BGM_CREDIT if os.path.exists(BGM) else 'なし'}\n")
