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
FONT = "bigface/fonts/ZenMaruGothic-Bold.ttf"; FONTR = "bigface/fonts/ZenKakuGothicNew-Medium.ttf"   # 持ち主 12/2「日本語フォント変えて」→ 丸ゴシック（リポジトリに入っている Zen Maru Gothic）
_f = {}
def fnt(s, bold=True):
    if (s, bold) not in _f: _f[(s, bold)] = ImageFont.truetype(FONT if bold else FONTR, s, index=0)
    return _f[(s, bold)]
SPK = {"z": dict(name="ずんだもん", style=3, col=(150, 226, 140)), "m": dict(name="四国めたん", style=2, col=(246, 150, 196))}
SPEED = 1.14
READ = {"A": "エー", "B": "ビー", "10分": "じゅっぷん", "2小節": "にしょうせつ", "1919年": "せんきゅうひゃくじゅうきゅうねん", "1968年": "せんきゅうひゃくろくじゅうはちねん", "300年": "さんびゃくねん", "下": "した", "上": "うえ", "頭": "あたま", "1周め": "いっしゅうめ", "2周め": "にしゅうめ", "3人": "さんにん", "足元": "あしもと", "8つ": "やっつ", "8枚": "ハチマイ", "以上": "いじょう", "曲って": "キョクって", "何のために": "なんのために", "日本では": "ニホンでは", "1回": "いっかい", "1音": "いちおん", "3人め": "さんにんめ", "3曲": "さんきょく", "本家": "ほんけ", "元ネタ": "もとねた", "右上": "みぎうえ", "低い音": "ひくいおと", "1つ": "ひとつ", "3つ": "みっつ", "2つめ": "ふたつめ", "4つめ": "よっつめ", "和音": "わおん", "3曲同時": "さんきょくどうじ", "2小節": "にしょうせつ", "90年代": "きゅうじゅうねんだい", "型": "かた", "写した": "うつした", "縛りプレイ": "しばりぷれい", "定番": "ていばん", "並び": "ならび", "3人": "さんにん", "本人": "ほんにん", "手書き": "てがき", "大絶賛": "だいぜっさん"}

# ---------- 台本（("ch", 章の題)／("z"|"m", せりふ)／("play", 実演の名前, 画面に出す説明)） ----------
SCRIPT = [
 # 第3版（持ち主 12/2）：「和音とはなんぞやって人が見る」→ 音1つから始める。「これ、和音は8つだけ、みたいな文章はいらない」→ 実演の上の字は、鳴っている物の名前だけ
 # 12/3「会話から入った方がいいのでは」→ 曲を先に鳴らさず、2人の話から入って、話の答えとして曲を鳴らす
 # 12/3 持ち主「最初はコードとかカノンとか、事前情報を掛け合いで」「何が発明なのか、どういう扱いなのか」「カノンやパッヘルベルまわりのフリー画像があれば載せる」
 ("ch", "まず、何の話？"),
 ("z", "めたん、卒業式で泣いたことあるのだ？"), ("m", "ない。……あの曲が流れるまでは。", "おこ"), ("z", "あの曲って、これなのだ？", "指差し"),
 ("play", "hook", None),
 ("m", "それ！ なんで泣けるの、これ。", "驚き"), ("z", "パッヘルベルのカノンなのだ。300年以上前の、ドイツの曲。"),
 # 12/3 持ち主「ポップスのゴッドファーザー！？ カノン進行とは、的な。冒頭にちょうど触れた方がいいか」
 ("z", "この曲の和音の並びは、ポップスのゴッドファーザーとまで呼ばれてるのだ。", "指差し"), ("m", "ゴッドファーザー！？", "驚き"), ("z", "なんでそう呼ばれるのか、順番に見ていくのだ。"),
 ("img", "signature", "ヨハン・パッヘルベル（1653〜1706）のサイン", "Wikimedia Commons／パブリックドメイン"),
 ("m", "パッヘルベル。名前しか知らない。"), ("z", "教会のオルガン弾きなのだ。これが本人のサイン。"),
 ("img", "manuscript", "いちばん古い楽譜（1838〜42年ごろの写し）", "ベルリン州立図書館 Mus.ms. 16481/8／パブリックドメイン"),
 ("z", "でも、この曲の本人の手書きは見つかってないのだ。"), ("m", "じゃあこれは？"), ("z", "亡くなって130年くらいあとに、誰かが写したものなのだ。", "指差し"),
 ("z", "いつ書いたのか、何のために書いたのかも、わかってないのだ。"), ("m", "そんな曲が、なんで卒業式に。", "おこ"),
 ("z", "楽譜が出版されたのが1919年。広まったのは、1968年のレコードからなのだ。"), ("m", "300年のうち、最近だけじゃない。", "驚き"),
 ("img", None),
 ("m", "で、カノンって何？ コードって何？"), ("z", "カノンは、同じメロディーを追いかけて弾く形のこと。"), ("z", "コードは和音。音をいくつか重ねたものなのだ。"),
 ("z", "この曲の和音の並びが、いまカノン進行と呼ばれてるのだ。", "指差し"), ("m", "全部わからない。", "おこ"), ("z", "音1つから、順番に作ってみせるのだ。"),
 ("ch", "音を1つ"),
 ("play", "note1", "音を1つ"),
 ("m", "ポーン。……で？", "おこ"),
 ("ch", "3つ重ねる"),
 ("z", "1つおきに、3つ重ねるのだ。"),
 ("play", "stack", "1つ → 2つ → 3つ"),
 ("m", "あ、急に音楽っぽい。"), ("z", "この3つ重ねを、和音と呼ぶのだ。", "指差し"), ("z", "重ねる場所を変えると、気分が変わるのだ。"),
 ("play", "bright_dark", "明るい和音 → 暗い和音"),
 ("m", "2つめ、急に失恋した。", "驚き"),
 ("ch", "和音を8つ並べる"),
 ("z", "明るいのと暗いのを、この順で8つ並べるのだ。"),
 ("play", "chords8", "カノン進行"),
 ("m", "これ！ さっきのやつ！", "驚き"), ("z", "ここから先、この並びは一度も変えないのだ。"), ("m", "言ったわね。変えたら負けよ。"),
 ("ch", "メロディー"),
 ("z", "上に、適当に音をのせてみるのだ。"),
 ("play", "bad_mel", "適当にのせた"),
 ("m", "気持ち悪い。帰っていい？", "おこ"), ("z", "待つのだ。和音の3つの音から選ぶのだ。", "泣き"),
 ("play", "v1", "和音の音から選んだ"),
 ("m", "急にまとも。"),
 ("ch", "追いかける"),
 ("m", "で、次のメロディーは？"), ("z", "考えないのだ。"), ("m", "は？", "おこ"), ("z", "同じのを、遅れてもう1回弾くのだ。", "指差し"), ("m", "コピペじゃない。", "おこ"),
 ("play", "v12", "青のあとから、赤が同じことを弾く"),
 ("m", "……ずるい。厚くなった。", "驚き"), ("z", "この追いかけっこの名前が、カノンなのだ。"),
 ("ch", "3人で追いかける"),
 ("m", "まさか、3人めも。"), ("z", "コピペなのだ。"),
 ("play", "v123", "青 → 赤 → 緑"),
 ("m", "手抜きなのに、いちばん豪華じゃない。"),
 ("ch", "何が発明？"),
 ("m", "で、パッヘルベルは何を発明したの？ この和音の並び？"), ("z", "並びは発明じゃないのだ。"), ("m", "え。", "驚き"),
 ("z", "当時よく使われていた型で、研究者はロマネスカと呼ぶのだ。"), ("m", "じゃあ何がすごいの。", "おこ"),
 ("img", "manuscript", "上の3段がバイオリン。3段とも同じメロディー", "ベルリン州立図書館 Mus.ms. 16481/8／パブリックドメイン"),
 ("z", "同じ8つをくり返す低い音の上で、バイオリン3人が、まったく同じメロディーを弾くのだ。", "指差し"), ("z", "2小節ずつ遅れて、最後まで。それで一度もぶつからない。"),
 ("m", "縛りプレイじゃない。", "驚き"), ("z", "型を使って、いちばん難しい遊びをやりきった。そこなのだ。"),
 ("img", None),
 ("ch", "刻む"),
 ("m", "でも遅い。眠くなる。"), ("z", "和音はそのまま、細かく刻むのだ。"),
 ("play", "sub", "1つの和音を4つに刻む"), ("play", "all", "さらに速く"),
 ("m", "起きた。"),
 ("ch", "おしゃれにする"),
 ("m", "もっと大人っぽいのがいい。"), ("z", "3つ重ねに、4つめの音を足すのだ。"),
 ("play", "jazzy", "4つめの音を足した"),
 ("m", "カフェになった。"), ("m", "ほんとに並び、変えてない？"), ("z", "下のカードを見るのだ。同じ8枚なのだ。", "指差し"),
 ("ch", "知ってる歌をのせる"),
 ("m", "知ってる曲がいい。"),
 ("play", "twinkle", "きらきら星"),
 ("m", "きらきら星！ 合うの？", "驚き"), ("z", "合うのだ。"), ("m", "じゃあ3曲同時にやれば？"), ("z", "やるのだ。"),
 ("play", "mash_fail", "3曲を同じ高さで同時に"),
 ("z", "ぐちゃぐちゃなのだ。", "泣き"), ("m", "ほらね。"), ("z", "入る場所と高さを、ずらすのだ。"),
 ("play", "mash_ok", "きらきら星 → 蛍の光 → もろびとこぞりて"),
 ("m", "……全部聞こえる。くやしい。", "おこ"),
 ("ch", "いまの扱い"),
 ("m", "この並び、いまはどういう扱いなの？"), ("z", "ポップスの定番なのだ。日本ではカノン進行、カノンコードと呼ばれるのだ。"),
 ("z", "90年代から2000年代のヒット曲に、特に多いと言われてるのだ。"), ("m", "ほめられてるの？"),
 ("z", "イギリスの有名なプロデューサーは、ポップスのゴッドファーザーみたいなもの、と言ったのだ。"), ("m", "最初に言ってたの、それね。", "驚き"),
 ("z", "逆に、どこへ行ってもこの並びが追いかけてくる、とネタにしたコメディアンもいるのだ。"), ("m", "愛されてるのか、飽きられてるのか。", "おこ"), ("z", "両方なのだ。"),
 ("ch", "300年前の本家"),
 ("z", "最後は元ネタなのだ。300年前の、パッヘルベルのカノン。"), ("m", "あの8つの並び、まだ同じなの？"), ("z", "最初から最後まで同じなのだ。右上で数えるのだ。", "指差し"),
 ("play", "canon_full", "パッヘルベルのカノン（短くまとめた版）"),
 ("m", "結局、最後まで聞いちゃったじゃない。"), ("z", "カノン進行の曲、ほかにもあったらコメントで教えてほしいのだ。"),
]
CLIPS = M.clips()
# 12/3 持ち主「楽譜とか音階とかドレミとかは下に出した方が親切では」→ ドレミで読みやすいよう、全部をハ長調（ド＝C）に移す（元はニ長調）。和音の名前も C G Am Em F C F G
_CN = {"D": "C", "A": "G", "Bm": "Am", "F#m": "Em", "G": "F"}; PROGC = [_CN[x] for x in M.PROG]
for _c in CLIPS.values():
    _c["notes"] = [(a, m - 2, d, v, inst, vel) for a, m, d, v, inst, vel in _c["notes"]]; _c["chords"] = [(a, _CN.get(n, n)) for a, n in _c["chords"]]
DOREMI = ["ド", "ド#", "レ", "レ#", "ミ", "ファ", "ファ#", "ソ", "ソ#", "ラ", "ラ#", "シ"]
_ROOT = {"C": 0, "G": 7, "Am": 9, "Em": 4, "F": 5, "D": 2, "A": 9, "Bm": 11, "F#m": 6}
def chord_doremi(nm): r = _ROOT[nm]; return "・".join(DOREMI[(r + k) % 12] for k in ((0, 3, 7) if nm.endswith("m") else (0, 4, 7)))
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
            if r == "は？": r = "ハ？"                                                        # 1文字の「は」は助詞の「ワ」と読まれる
            sid = SPK[it[0]]["style"]; q = syn.create_audio_query(r, sid); q.speed_scale = SPEED; q.pre_phoneme_length = .05; q.post_phoneme_length = .12
            w = wave.open(io.BytesIO(syn.synthesis(q, sid))); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
            x = resample_poly(x, SR, w.getframerate()).astype(np.float32); x *= .11 / (np.sqrt((x ** 2).mean()) + 1e-9); np.save(p, x)
        res[it] = np.load(p)
    return res

# ---------- 時間割 ----------
GAP, PLAY_PRE, PLAY_POST, CH_SEC = .16, .25, .3, .6
def timeline(V):
    """[(始まり, 終わり, 種類, 中身, 章の番号)]"""
    t = .2; out = []; ch = -1
    for it in SCRIPT:
        if it[0] == "img": out.append((t, t, "img", it, ch)); continue
        if it[0] == "ch": ch += 1; out.append((t, t + CH_SEC, "ch", it, ch)); t += CH_SEC
        elif it[0] == "play": t += PLAY_PRE; d = CLIPS[it[1]]["dur"]; out.append((t, t + d, "play", it, ch)); t += d + PLAY_POST
        else: d = len(V[it]) / SR; out.append((t, t + d, "say", it, ch)); t += d + GAP
    return out, t + 1.5

# ---------- 音 ----------
BASSC = [48, 43, 45, 40, 41, 36, 41, 43]; CB = 1.2; BASS_COL = (120, 214, 196)
def bgm_events(TL, DUR):
    """12/3 持ち主「BGMもないし。裏でカノン進行の低音鳴らしといて」→ 実演と実演のあいだを、低音の8つ（ド ソ ラ ミ ファ ド ファ ソ）で 1.2 秒ずつ埋める。→ [(時刻, 長さ, 音の高さ, 何番め)]"""
    plays = sorted((t0, t1) for t0, t1, kind, it, ch in TL if kind == "play"); gaps = []; c = 0.0; out = []; k = 0
    for a, b in plays + [(DUR - 1.5, DUR)]:
        if a - c > .5: gaps.append((c, a))
        c = max(c, b)
    for a, b in gaps:
        t = a
        while t < b - .3: out.append((t, min(CB, b - t), BASSC[k % 8], k)); t += CB; k += 1
    return out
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
    # 12/3 持ち主「BGMもないし。裏でカノン進行の低音鳴らしといて」→ 実演以外のあいだ、低音の8つ（ド ソ ラ ミ ファ ド ファ ソ）を 1.2 秒ずつ、ずっと鳴らす
    for t, L, m, k in bgm_events(TL, DUR):
        x = tone(m, "nylon", .5); n = min(len(x), int((L + .05) * SR)); x = x[:n].copy(); r = min(n, int(.1 * SR)); x[-r:] *= np.linspace(1, 0, r); s0 = int(t * SR); g = .5 * .5 ** 1.3 * .55
        st[s0:s0 + n, 0] += x * g * .707; st[s0:s0 + n, 1] += x * g * .707
    st = st[:int(DUR * SR)]; st = P.loud(st, -15.0)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
    return path

# ---------- 絵 ----------
X0, X1, Y0, Y1 = 150, 1770, 132, 548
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
        if xb - xa >= 54 and tp is not None: put_text(img, DOREMI[m % 12], xa + 6, y - hb // 2 - 13, 20, tuple(int(c * (.95 if on else .6)) for c in col), anchor="l")
        if on: act[v] = (y, col, (t - nt) / max(d, 1e-6), m); add_glow(img, (xa + xb) // 2, y, 34, col, .55 * max(.25, 1 - (t - nt) / .6))
    if tp is not None:
        px = int(xf(t)) if fit else int(head if off < dur - WIN and t > .32 * WIN else xf(t)); px = min(max(px, X0), X1); cv2.line(img, (px, Y0), (px, Y1), (120, 126, 150), 1)
        for v, (y, col, u, m_) in sorted(act.items()): ball(img, px, y - hb // 2 - 17 - 12 * math.sin(min(1, u * 3) * math.pi) * (1 if u < .34 else 0), 16, col, 1.3)
    if cap: put_text(img, cap, X0 - 10, Y0 - 34, 36, (236, 232, 222), anchor="l")
def cards(img, clip, tp):
    cs = clip["chords"]; names = [c[1] for c in cs]
    if len(names) > 8:                                                                       # 長い実演は、カノン進行の8枚をくり返し光らせる
        idx = None if tp is None else max((i for i, c in enumerate(cs) if c[0] <= tp + 1e-6), default=None); show = PROGC; cur = None if idx is None else (idx % 8 if names[idx] == PROGC[idx % 8] else None)
        if idx is not None and idx == len(cs) - 1 and len(cs) % 8 == 1: cur = 0
    else: show = names; cur = None if tp is None else max((i for i, c in enumerate(cs) if c[0] <= tp + 1e-6), default=None)
    n = len(show); cw, gap = 168, 20; x0 = W / 2 - (n * cw + (n - 1) * gap) / 2; y0 = 566
    for i, nm in enumerate(show):
        x = int(x0 + i * (cw + gap)); on = cur == i; mi = nm.endswith("m")
        cv2.rectangle(img, (x, y0), (x + cw, y0 + 60), ((176, 204, 244) if mi else (244, 222, 170)) if on else ((40, 50, 78) if mi else (62, 54, 48)), -1, cv2.LINE_AA); cv2.rectangle(img, (x, y0), (x + cw, y0 + 60), (250, 240, 210) if on else ((84, 104, 150) if mi else (130, 110, 84)), 2, cv2.LINE_AA)
        put_text(img, nm, x + cw / 2, y0 + 30, 38, (40, 34, 26) if on else (170, 176, 200))
        put_text(img, ("暗　" if mi else "明　") + chord_doremi(nm), x + cw / 2, y0 + 82, 22, ((150, 180, 236) if mi else (226, 198, 146)) if on else ((104, 128, 180) if mi else (160, 140, 104)), bold=False)

# ---------- 下の段：五線（いま鳴っている音）と、ドレミを書いた鍵盤 ----------
KX0, KX1, KY0, KY1 = 590, 1600, 690, 838; KLO = 48; NWH = 22; KW = (KX1 - KX0) / NWH                 # ド（C3）から3オクターブ
_WH = [0, 2, 4, 5, 7, 9, 11]
def fold(m):
    while m < KLO: m += 12
    while m > KLO + 36: m -= 12
    return m
_IMG = {}
def picture(img, key, cap, credit):
    """楽譜の絵の場所に、資料の画像を出す（パブリックドメインのものだけ。出どころを下に書く）"""
    if key not in _IMG:
        im = Image.open(next(f for f in (f"assets/canon_img/{key}.jpg", f"assets/canon_img/{key}.png") if os.path.exists(f)))
        if im.mode in ("LA", "RGBA"): bgw = Image.new("RGB", im.size, (238, 232, 216)); bgw.paste(im.convert("RGB"), mask=im.split()[-1]); im = bgw
        im = im.convert("RGB")
        if key == "manuscript": im = im.crop((0, 0, im.width, int(im.height * .56)))            # 題と最初の2段だけ（読める大きさにする）
        k = min((X1 - X0 - 40) / im.width, (Y1 + 96 - Y0) / im.height); _IMG[key] = np.asarray(im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS))
    a = _IMG[key]; h, w = a.shape[:2]; x = (W - w) // 2; y = Y0 + (Y1 + 96 - Y0 - h) // 2; img[y:y + h, x:x + w] = a; cv2.rectangle(img, (x - 2, y - 2), (x + w + 1, y + h + 1), (90, 94, 120), 2)
    put_text(img, cap, X0 - 10, Y0 - 34, 36, (236, 232, 222), anchor="l"); put_text(img, credit, X1 + 10, Y0 - 30, 22, (150, 154, 176), bold=False, anchor="r")
def keyboard(img, active):
    """active＝[(音の高さ, 色)]"""
    lit = {}
    for m, col in active: lit[fold(m)] = col
    for k in range(NWH):
        m = KLO + 12 * (k // 7) + _WH[k % 7]; x = int(KX0 + k * KW); col = lit.get(m)
        cv2.rectangle(img, (x + 1, KY0), (int(KX0 + (k + 1) * KW) - 1, KY1), tuple(int(c * .9 + 25) for c in col) if col else (216, 214, 206), -1, cv2.LINE_AA)
        put_text(img, DOREMI[m % 12], x + KW / 2, KY1 - 20, 20 if m % 12 != 5 else 16, (30, 30, 40) if col else ((150, 60, 50) if m % 12 == 0 else (110, 110, 120)), bold=m % 12 == 0)
    for k in range(NWH - 1):
        if k % 7 in (2, 6): continue
        m = KLO + 12 * (k // 7) + _WH[k % 7] + 1; x = int(KX0 + (k + 1) * KW); col = lit.get(m)
        cv2.rectangle(img, (x - 14, KY0), (x + 14, KY0 + 88), tuple(int(c * .85) for c in col) if col else (26, 26, 34), -1, cv2.LINE_AA)
SX0, SX1, SYB, SSP = 336, 566, 800, 16                                                              # 五線（ト音記号の段）。SYB＝いちばん下の線（ミ）
_STEP = [0, 0, 1, 1, 2, 3, 3, 4, 4, 5, 5, 6]
def staff(img, active):
    for k in range(5): cv2.line(img, (SX0, SYB - k * SSP), (SX1, SYB - k * SSP), (150, 154, 176), 2, cv2.LINE_AA)
    put_text(img, "五線", SX0 + 4, SYB - 4 * SSP - 30, 20, (120, 124, 150), bold=False, anchor="l")
    ms = sorted({m for m, col in active}); cols = dict((m, col) for m, col in active)
    for j, m in enumerate(ms):
        mm = m
        while mm < 60: mm += 12
        while mm > 81: mm -= 12
        st = 7 * (mm // 12) + _STEP[mm % 12] - (7 * 5 + 2); x = int(SX0 + 70 + (j % 4) * 38 + (18 if j % 2 else 0)); y = int(SYB - st * SSP / 2); col = cols[m]
        for l in range(-2, st - 1, -2) if st < 0 else range(10, st + 1, 2): cv2.line(img, (x - 20, int(SYB - l * SSP / 2)), (x + 20, int(SYB - l * SSP / 2)), (150, 154, 176), 2, cv2.LINE_AA)
        cv2.ellipse(img, (x, y), (12, 9), -20, 0, 360, tuple(int(c) for c in col), -1, cv2.LINE_AA)
        if mm % 12 in (1, 3, 6, 8, 10): put_text(img, "#", x - 26, y, 26, tuple(int(c) for c in col))

# ---------- ずんだもんの立ち絵（坂本アヒル氏の素材から作った差分。暗号化して置いてあり、GitHub の制作の場でだけ開ける。無い所では光る玉だけ） ----------
CDIR = {"z": "assets/enc/parts", "m": "assets/enc/parts_metan"}; _zp = {}      # ずんだもん・四国めたん：どちらも坂本アヒル氏の立ち絵素材から作った差分。リポジトリには開けられる形で置かない
def zunda(mouth, blink, face="通常", zh=330, who="z"):
    k = (who, face, mouth, 1 if blink else 0, zh); d = CDIR[who]
    if k not in _zp:
        p = next((q for q in (f"{d}/{face}_{mouth}_{k[3]}.png", f"{d}/{face}_{mouth}_0.png", f"{d}/通常_{mouth}_{k[3]}.png", f"{d}/通常_{mouth}_0.png", f"{d}/通常_0_0.png") if os.path.exists(q)), None)
        if p is None: _zp[k] = None
        else:
            im = Image.open(p).convert("RGBA")
            if who == "m": im = im.crop((0, 0, im.width, int(im.height * .56)))            # めたんは全身の絵なので、胸から上だけ使う
            im = im.resize((int(im.width * zh / im.height), zh), Image.LANCZOS); a = np.asarray(im, np.float32) / 255; _zp[k] = (a[..., :3] * 255, a[..., 3:4])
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
    global BGM; BGM = bgm_events(TL, DUR)
    return V, TL, DUR, NF, env, ctx
def make_frame(fi, S):
    """12/3 持ち主「レベル●みたいなのいらない」「ずんだもん達がデカくなる時に画面がフラッシュしてストレス」→ 画面の組みは最後まで動かさない。
    上＝楽譜の絵（音の名前つき）／中＝和音の札（明・暗と中身の3音）／下＝五線・ドレミの鍵盤／いちばん下＝左右に2人（大きさは変えない）とせりふ。暗転・寄り引き・札は無し"""
    V, TL, DUR, NF, env, ctx = S; t = fi / FPS; img = BG.copy()
    i = max((k for k, x in enumerate(TL) if x[0] <= t), default=0); t0, t1, kind, it, ch = TL[i]; inside = t < t1
    spk = None; playing = kind == "play" and inside; active = []
    if playing:
        c = CLIPS[it[1]]; tp = t - t0; roll(img, c, tp, it[2]); cards(img, c, tp)
        active = [(m, VC[v]) for nt, m, d, v, inst, vel in c["notes"] if nt <= tp < nt + d and vel > 0 and v != 9] + [(m, (236, 222, 170)) for nt, m, d, v, inst, vel in c["notes"] if nt <= tp < nt + d and vel > 0 and v == 9]
        if it[1] == "canon_full": put_text(img, f"8つの並び　{min(8, int(tp // 12) + 1)}周め", X1 + 10, Y0 - 34, 34, (255, 226, 122), anchor="r")
    else:
        cx = ctx[i] if kind != "play" else (ctx[i + 1] if i + 1 < len(ctx) and TL[i + 1][2] != "ch" else None)
        if kind == "play" and not inside and i + 1 < len(TL) and TL[i + 1][2] == "play": cx = TL[i + 1]
        if kind == "ch": cx = None
        pic = None
        for x in reversed(TL[:i + 1]):
            if x[2] in ("play", "ch"): break
            if x[2] == "img": pic = x[3] if x[3][1] else None; break
        if pic is not None: cx = None; picture(img, pic[1], pic[2], pic[3])
        if cx is not None:
            c = CLIPS[cx[3][1]]; done = cx[1] <= t; roll(img, c, c["dur"] - .01 if done else None, cx[3][2]); cards(img, c, None)
        if kind == "say" and inside: spk = it[0]
    if not playing:                                                                          # 12/3「下の音階が死んでる」→ 話のあいだも、裏で鳴っている低音を光らせる
        ev = next((e for e in BGM if e[0] <= t < e[0] + e[1]), None)
        if ev is not None and cx is not None and len(CLIPS[cx[3][1]]["chords"]) >= 8: cards(img, {"chords": [(float(i), PROGC[i % 8]) for i in range(9)]}, float(ev[3] % 8))   # 和音の札も、いまの低音の所を光らせる
        if ev is not None: active = [(ev[2], BASS_COL)]; put_text(img, "いまの低音　" + DOREMI[ev[2] % 12], SX0 + 4, SYB + 30, 22, BASS_COL, bold=False, anchor="l")
    staff(img, [a for a in active if a[1] != (236, 222, 170)][:6]); keyboard(img, active)
    ttl = next((x[3][1] for x in reversed(TL[:i + 1]) if x[2] == "ch"), ""); put_text(img, "カノン進行" + ("　｜　" + ttl if ttl else ""), X0 - 20, 46, 32, (170, 176, 200), anchor="l")
    for who_, x_ in (("z", 150), ("m", W - 150)):                                            # 2人：場所も大きさも変えない。話す側だけ口が動いて、少しだけ弾む
        on = spk == who_; e = float(env[it][min(len(env[it]) - 1, int((t - t0) * FPS))]) if on else 0.0; face = (it[2] if len(it) > 2 else "通常") if on else "通常"
        zp = zunda((2 if e > .5 else 1 if e > .16 else 0) if on else 0, ((t + (1.7 if who_ == "m" else 0)) % 4.3) < .13, face, 380, who_)
        if zp is not None: put_rgba(img, zp, x_ - zp[1].shape[1] // 2 + (20 if who_ == "z" else -20), H - 366 - int(5 * e))
        else: ball(img, x_, 940 - 8 * e, 44 + 14 * e, SPK[who_]["col"], (1.0 + e) if on else .5)
    cv2.rectangle(img, (340, 880), (1580, 1048), (14, 15, 24), -1, cv2.LINE_AA); cv2.rectangle(img, (340, 880), (1580, 1048), (58, 62, 86), 2, cv2.LINE_AA)   # せりふの箱（いつも同じ場所）
    if spk:
        col = SPK[spk]["col"]; xb = 340 if spk == "z" else 1580; cv2.rectangle(img, (xb - 5, 880), (xb + 5, 1048), col, -1); put_text(img, it[1], W / 2, 964, 58, tuple(int(v * .3 + 178) for v in col), maxw=1180)
    if t < .3: img = (img.astype(np.float32) * (t / .3)).astype(np.uint8)
    if t > DUR - .8: img = (img.astype(np.float32) * max(0, (DUR - t) / .8)).astype(np.uint8)
    return img

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; S = build(); V, TL, DUR, NF, env, ctx = S
    if cmd == "info":
        say = sum(x[1] - x[0] for x in TL if x[2] == "say"); pl = sum(x[1] - x[0] for x in TL if x[2] == "play"); print(f"長さ {DUR / 60:.1f} 分（語り {say / 60:.1f} 分・実演 {pl / 60:.1f} 分）。せりふ {sum(1 for x in TL if x[2] == 'say')} 行")
        print("章立て（説明欄用）："); [print(f"{int(x[0] // 60)}:{int(x[0] % 60):02d} {x[3][1]}") for x in TL if x[2] == "ch"]; pc = next(x for x in TL if x[2] == "play" and x[3][1] == "canon_full"); print(f"{int(pc[0] // 60)}:{int(pc[0] % 60):02d} パッヘルベルのカノン（通し）"); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [1.5, 8, 14, 40, 120, 250, 400, DUR - 60]
        for x in secs: Image.fromarray(make_frame(int(x * FPS), S)).save(f"{BD}/s_{x:06.1f}.jpg", quality=88)
        print("ok"); sys.exit()
    wav = audio(TL, DUR, V, f"{BD}/a.wav"); out = "output/canontalk11.mp4"; os.makedirs("output", exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for fi in range(NF):
        p.stdin.write(make_frame(fi, S).tobytes())
        if fi % 1800 == 0: print("frame", fi, "/", NF, flush=True)
    p.stdin.close(); p.wait(); print(out, round(DUR / 60, 2), "分")
