# long_taisuu.py — 長尺 AQ「対数ってなに？ 数式なしで、玉と階段と木の定規で」（横長 1920x1080・24fps・約8分）
#   元のしくみ（docs/trend/backlog.md の AQ）：1つの問いを、数式なしで、たとえの絵を1つずつ積み重ねて解く。
#     ONd42CQxuoI（9.9万回／4日、登録1.13万人、12.5分）。まねるのは型だけ。絵・台本・音は自前
#   うちの組み立て：玉が2つに分かれる（何回かけた？）→ 階段（かけ算が足し算に）→ 1614年の表 → 2本の木の定規（計算尺）
#     → あいだの数（3 はどこ？・10倍の階段＝けた）→ 音の定規（鍵盤）→ 地震と星 → まとめ → 鍵盤の上に玉が落ちてカノン
#   数字（定義から計算できるもの・広く知られた事実）：
#     2^10＝1024、2^20＝1,048,576、2^30＝1,073,741,824。log2(3)≒1.585。平均律の半音 2^(1/12)≒1.0595。ラ＝110・220・440・880Hz（A4＝440Hz）
#     ジョン・ネイピア（スコットランド）が 1614年に対数の表を発表。計算尺は 1620年代に生まれ、1970年代に電卓が広まるまで使われた（約350年）
#     マグニチュードが1大きいとエネルギーは 10^1.5≒31.6倍、2大きいと 1000倍。星の等級は5等級で明るさ100倍（1等星と6等星）
#     ネイピアの表そのものは2倍の階段ではない。画面の表は「しくみの図」と書いてある
#   python3 tools/long_taisuu.py [info|stills 秒…|audio|part a b 出力|all]  → output/long_taisuu.mp4
import math, os, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import longkit as L
import pleasant as P

W, H, FPS, SR = L.W, L.H, L.FPS, L.SR
CHAPS = ["何回かけた？", "階段にする", "400年前の表", "すべらせる定規", "あいだの数", "音の定規", "地震と星"]
CH = 1.5                                            # 最後のカノンの和音1つの長さ
CHB = 2.0                                           # 語りの後ろに敷くカノン進行の和音1つの長さ
DT1, HOP = 1.15, .6                                 # 玉が分かれる間隔／階段を1段のぼる間隔
READ = {"1個": "いっこ", "2つ": "ふたつ", "0段め": "ゼロだんめ", "1.58段め": "いってんごーはちだんめ", "1.06倍": "いってんれいろくばい", "0の数": "ゼロのかず",
        "110回": "ひゃくじゅっかい", "220回": "にひゃくにじゅっかい", "440回": "よんひゃくよんじゅっかい", "880回": "はっぴゃくはちじゅっかい",
        "1等星": "いっとうせい", "6等星": "ろくとうせい", "2本": "にほん", "1本": "いっぽん", "2倍": "にばい", "10倍": "じゅうばい", "1段": "いちだん",
        "上の": "うえの", "下の": "したの", "真下": "ました", "下を": "したを", "12個": "じゅうにこ", "1大きく": "いち、おおきく", "2大きく": "に、おおきく", "何倍": "なんばい"}
SCRIPT = [
 ("say", "対数って、なんなのだ？"), ("say", "ログとも呼ばれる、あのむずかしそうなやつなのだ。"), ("say", "今日は数式を使わないで、玉と階段と、木の定規で説明するのだ。"),
 ("say", "最後は、ピアノの鍵盤のひみつまで行くのだ。"), ("wait", .5),
 ("mark", "c1"), ("say", "まず、玉を1個用意するのだ。"), ("say", "この玉は、合図のたびに、2つに分かれる。"), ("say", "回数を数えながら、見ていてほしいのだ。"),
 ("mark", "d1"), ("wait", DT1 * 10 + 1.2), ("say", "10回分かれて、1024個。"), ("say", "たった10回で、1000をこえたのだ。"),
 ("mark", "d1a"), ("say", "20回なら、およそ100万。30回なら、およそ10億なのだ。"), ("wait", .6),
 ("say", "ここで、見方をひっくり返すのだ。"), ("say", "1024個になるまでに、何回分かれた？ 答えは10回。"),
 ("mark", "d1c"), ("say", "この、何回かけたか、を数えるのが、対数なのだ。"), ("wait", 1.5),
 ("mark", "c2"), ("say", "これを階段にしてみるのだ。"), ("say", "1段のぼるたびに、数は2倍になる。"), ("mark", "d2"), ("wait", HOP * 10 + .8),
 ("say", "段の番号が、対数。0段めは1、3段めは8、10段めは1024なのだ。"), ("wait", .4),
 ("mark", "q2"), ("say", "では、8かける32は、いくつなのだ？"), ("mark", "d2a"), ("say", "8は、3段め。"), ("say", "32は、5段ぶん。"),
 ("say", "だから、3段めから、5段のぼればいいのだ。"), ("mark", "d2b"), ("wait", HOP * 5 + .6), ("mark", "d2c"), ("say", "8段め。答えは256なのだ。"),
 ("mark", "d2d"), ("say", "かけ算をしたはずなのに、やったのは、3たす5の足し算だけ。"), ("say", "対数の世界では、かけ算が、足し算になるのだ。"), ("wait", 1.5),
 ("mark", "c3"), ("say", "これに気づいて、本にまとめた人がいるのだ。"), ("say", "スコットランドのジョン・ネイピア。1614年に、対数の表を発表したのだ。"),
 ("mark", "d3"), ("say", "数と、その段の番号にあたるものを、ずらりと並べた表なのだ。"), ("say", "大きな数のかけ算は、表で段を調べて、足して、また表でもどす。"),
 ("mark", "d3b"), ("wait", 2.5), ("say", "電卓のない時代、星の動きを計算する人たちは、これで大いに助かったのだ。"), ("wait", 1.2),
 ("mark", "c4"), ("say", "でも、表を引くのは、まだめんどうなのだ。"), ("say", "そこで、段の目もりを、木の定規に刻んでしまう。"),
 ("mark", "d4"), ("say", "同じ定規を2本用意して、上の定規をすべらせるのだ。"), ("say", "上の1を、下の8に合わせる。"), ("mark", "d4a"), ("wait", 2.2),
 ("say", "上の32の真下を見ると、256。"), ("mark", "d4b"), ("say", "長さを足しただけで、かけ算ができたのだ。"), ("wait", .8),
 ("mark", "d4c"), ("say", "4かける16なら、上の1を、下の4に合わせる。"), ("wait", .6), ("mark", "d4d"), ("say", "16の下を読むと、64なのだ。"), ("wait", .8),
 ("say", "これが計算尺。電卓が広まるまで、300年以上、技術者の道具だったのだ。"), ("wait", 1.5),
 ("mark", "c5"), ("say", "でも、3や5は、どこにあるのだ？"), ("say", "階段のとちゅうにも、ちゃんと場所があるのだ。"), ("mark", "d5"),
 ("say", "3は、1段めと2段めの間。およそ1.58段めなのだ。"), ("mark", "d5a"), ("say", "1から10まで刻むと、右へ行くほど、目もりがつまっていく。"),
 ("say", "これが、本物の計算尺の目もりなのだ。"), ("wait", .8),
 ("mark", "d5b"), ("say", "1段を、2倍ではなく、10倍にしてもいいのだ。"), ("say", "すると、段の番号は、0の数になる。"), ("mark", "d5c"), ("say", "1000は3段め。"),
 ("mark", "d5d"), ("say", "100万は6段め。"), ("say", "対数は、けたを数える道具でもあるのだ。"), ("wait", 1.5),
 ("mark", "c6"), ("say", "この定規は、身近なところにかくれているのだ。"), ("say", "ピアノや木琴の、鍵盤なのだ。"),
 ("say", "低いラの音は、1秒に110回ふるえる。"), ("mark", "d6a"), ("wait", 1.4), ("say", "1オクターブ上のラは、220回。"), ("mark", "d6b"), ("wait", 1.4),
 ("say", "その上は、440回。"), ("mark", "d6c"), ("wait", 1.4), ("say", "さらに上は、880回なのだ。"), ("mark", "d6d"), ("wait", 1.6),
 ("mark", "d6e"), ("say", "ふるえる回数は2倍ずつ増えているのに、鍵盤の上では、同じ幅で並んでいるのだ。"), ("wait", .6),
 ("say", "鍵盤を1つ右へ行くと、およそ1.06倍。"), ("mark", "d6f"), ("wait", .42 * 13 + .8), ("say", "12個進むと、ちょうど2倍になるのだ。"),
 ("mark", "d6g"), ("say", "鍵盤は、音の高さの計算尺。"), ("say", "人の耳は、かけ算を、足し算のように聞いているのだ。"), ("wait", 1.5),
 ("mark", "c7"), ("say", "耳だけではないのだ。"), ("say", "けたちがいのものを並べたいとき、人は対数を使うのだ。"),
 ("mark", "d7"), ("say", "地震のマグニチュード。1大きくなると、エネルギーはおよそ32倍。"), ("mark", "d7a"), ("say", "2大きくなると、1000倍なのだ。"), ("wait", .8),
 ("mark", "d7b"), ("say", "星の明るさ。1等星は、6等星の100倍明るい。"), ("say", "目もりは1つずつ進むのに、中身は何倍、何倍と増えていくのだ。"), ("wait", 1.5),
 ("mark", "OUT"), ("say", "まとめるのだ。"), ("mark", "o1"), ("say", "対数は、何回かけたかを数える。"), ("mark", "o2"), ("say", "だから、かけ算が足し算になる。"),
 ("mark", "o3"), ("say", "そして、けたちがいの世界を、1本の定規に並べられるのだ。"), ("wait", .8),
 ("mark", "o4"), ("say", "最後に、音の定規の上で、パッヘルベルのカノンを聞いてほしいのだ。"), ("say", "玉が落ちた板の位置が、音の高さなのだ。"), ("wait", .8),
 ("mark", "fin"), ("until", "fin", 8 * CH * 9 + 4.5), ("mark", "end"),
]
TL = L.timeline(SCRIPT, READ); M = TL["marks"]; DUR = M["end"] + .5; TL["dur"] = DUR
CT = [M[f"c{k}"] for k in range(1, 8)] + [M["OUT"]]

# ---------- 出来事の時刻（絵と音で同じものを使う） ----------
SPLIT_T = [M["d1"] + j * DT1 for j in range(1, 11)]                        # j 回めに分かれ終わる時刻
HOPS = [(M["d2"] + k * HOP, k, k + 1) for k in range(10)] + [(M["d2a"] - .2, 10, 3)] + [(M["d2b"] + k * HOP, 3 + k, 4 + k) for k in range(5)]
HOPD = .46                                                                  # とぶ時間（着いた時に音）
def hop_dur(a, b): return HOPD if abs(b - a) == 1 else .9
SEMI_T = [M["d6f"] + .3 + k * .42 for k in range(13)]                       # ラ(220) から半音ずつ13個

FIN_SETS = [{"L1"}, {"L1", "L2"}, {"L1", "L2", "L3"}, {"L2", "L3", "L4"}, {"L3", "L4", "L1"}, {"L4", "L1", "L2"}, {"L1", "L2", "L3"}, {"L2", "L3"}, {"L1"}]
def fin_events():
    ev = L.canon_events(M["fin"], 9, CH, FIN_SETS, chord=True)
    ev.append((M["fin"] + 72 * CH, 50, 3, 0, "nylon", .55)); ev += [(M["fin"] + 72 * CH + .05 * j, m, 3, 9, "nylon", .3) for j, m in enumerate((62, 66, 69, 74))]
    return sorted(ev)
FIN = fin_events()
def demo_events():
    ev = []
    for key, m in (("d6a", 45), ("d6b", 57), ("d6c", 69), ("d6d", 81)): ev.append((M[key], m, 1.6, 5, "marimba_s", .7))
    for k, t in enumerate(SEMI_T): ev.append((t, 57 + k, .5, 5, "marimba_s", .6))
    for j, m in enumerate((57, 69)): ev.append((M["d6g"] + .2 + .03 * j, m, 2, 5, "marimba_s", .5))
    return ev
DEMO = demo_events()
def bed_tone(t, idx, lo=62, hi=86):
    ts = L.tones(L.chord_at(t, CHB, M["c1"]), lo, hi); return ts[int(np.clip(idx, 0, len(ts) - 1))]
def knock_events():
    kn = []
    for j, t in enumerate(SPLIT_T): kn.append((t, bed_tone(t, j * .75), .5 + .04 * j, .5))
    for t0, a, b in HOPS: t = t0 + hop_dur(a, b); kn.append((t, bed_tone(t, b * .75), .6, .3 + .04 * b))
    for key, k in (("d3b", 2), ("d4a", 3), ("d4b", 6), ("d4d", 5), ("d5", 3), ("d5c", 4), ("d5d", 7), ("d7", 2), ("d7a", 5), ("d7b", 7), ("o1", 2), ("o2", 4), ("o3", 6)):
        t = M[key] + (1.4 if key in ("d4a",) else 0); kn.append((t, bed_tone(t, k), .5, .5))
    return kn
KN = knock_events()

def build_audio(path):
    # 最後のカノン（F）と、語りの後ろの音（R：敷いた和音・実演の音）を別々に作って、大きさの比を決める（Mix.write がそれぞれを -14 LUFS にそろえるため）
    mf = P.Mix(DUR + 2); L.add_events(mf, FIN); F = L.mix_to_array(mf)
    mr = P.Mix(DUR + 2); L.add_events(mr, DEMO, gain=1.0)
    L.canon_bed(mr, M["c1"], M["c6"] + 3, CHB, {"bass", "chord"}, gain=.5)
    L.canon_bed(mr, M["c7"], M["fin"] - 1.0, CHB, {"bass", "chord"}, gain=.5)
    R = L.mix_to_array(mr); n = min(len(F), len(R)); music = F[:n] + R[:n] * R_GAIN; music = music + L.knocks(KN, n, "wood") * KN_GAIN
    L.finish_audio(TL, music, path, duck=.6)
R_GAIN = float(os.environ.get("R_GAIN", ".6"))
KN_GAIN = float(os.environ.get("KN_GAIN", "2.2"))

# ---------- 絵の部品 ----------
BG = L.background(top=(24, 26, 36), bot=(11, 12, 18), glow_xy=(W * .58, H * .45), glow=(30, 32, 42))
GOLD, CREAM, GREY, DIM, RED, BLUE = (250, 226, 160), (250, 244, 228), (170, 176, 196), (96, 98, 112), (255, 150, 140), (130, 200, 255)
INK = (44, 28, 16)
VC = {0: (120, 214, 196), 9: (150, 156, 176), 1: (110, 170, 255), 2: (255, 128, 116), 3: (130, 226, 130), 4: (255, 186, 96), 5: (246, 214, 140)}
CX, CY = 1140, 540
_wb = {}
def board(img, x, y, w, h, seed=0, bright=1.0, tone=(150, 104, 64)):
    """木の板を置く（上のふちが明るく、下と右が暗い）。画面の外は切る"""
    x, y, w, h = int(x), int(y), int(w), int(h)
    if w <= 2 or h <= 2: return
    k = (w, h, seed, tone)
    if k not in _wb:
        if len(_wb) > 600: _wb.clear()
        b = L.wood_board(w, h, seed, tone).astype(np.float32); b[:3] *= 1.22; b[-4:] *= .62; b[:, -3:] *= .7; b[:, :2] *= 1.1; _wb[k] = np.clip(b, 0, 255)
    b = _wb[k]; xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if xb <= xa or yb <= ya: return
    reg = b[ya - y:yb - y, xa - x:xb - x]
    img[ya:yb, xa:xb] = np.clip(reg * bright, 0, 255).astype(np.uint8) if bright != 1.0 else reg.astype(np.uint8)
    sh = img[yb:min(H, yb + 8), xa:xb]; sh[:] = (sh * .6).astype(np.uint8)          # 板の下の影

def ladder(img, t):
    k = sum(1 for x in CT[:7] if x <= t) - 1
    for i in range(7):
        y = 230 + i * 96; on = i == k; done = i < k
        col = GOLD if on else ((176, 172, 160) if done else DIM)
        cv2.circle(img, (86, y), 11 if on else 7, col, -1, cv2.LINE_AA)
        if i < 6: cv2.line(img, (86, y + 16), (86, y + 80), (70, 72, 86), 2, cv2.LINE_AA)
        L.text(img, f"{i + 1}", 122, y, 30 if on else 24, col, anchor="lm")
        L.text(img, CHAPS[i], 162, y, 28 if on else 23, col, anchor="lm", kind="b" if on else "r")
    L.text(img, "対数ってなに？", 70, 110, 38, CREAM, anchor="lm")
    return k
def title(img, k, u):
    a = L.ease(u / .6); L.text(img, CHAPS[k], CX, 96, 56, CREAM, alpha=a)

def fmt(n): return f"{n:,}"
def hit(t, t0, dur=1.0):
    d = t - t0; return 0.0 if d < 0 else math.exp(-d / dur * 2.5)

def guide(img, x, y, t, r=17):
    """案内の玉（宙にうかんで、ゆっくりゆれる。物に当たらないので音は鳴らさない）"""
    yy = y + 7 * math.sin(t * 2.6); L.glow(img, x, yy, 24, (255, 230, 170), .45 + .2 * math.sin(t * 3.1)); L.ball(img, x, yy, r, (246, 214, 140))
def track(pts, t, d=.55):
    """pts＝[(時刻, 値…)]。時刻が来たら、前の値から d 秒でなめらかに移る → (値…, 移りの進み 0〜1)"""
    i = max([k for k, q in enumerate(pts) if q[0] <= t] or [0]); cur = pts[i][1:]
    if i == 0 or t >= pts[i][0] + d: return tuple(cur) + (1.0,)
    u = L.smooth((t - pts[i][0]) / d); prev = pts[i - 1][1:]; return tuple(a + (b - a) * u for a, b in zip(prev, cur)) + (u,)

# ---- 1 玉が分かれる ----
GC = (1010, 545); GS = 620
def gdim(j): return 2 ** ((j + 1) // 2), 2 ** (j // 2)
def gcell(j): w, h = gdim(j); return min(92.0, GS / w)
def gpos(j, ix, iy):
    w, h = gdim(j); c = gcell(j); return GC[0] + (ix - (w - 1) / 2) * c, GC[1] + (iy - (h - 1) / 2) * c
def scene1(img, t):
    j = sum(1 for x in SPLIT_T if x - .55 <= t)                       # いま向かっている段（0〜10）
    e = 1.0 if j == 0 else L.smooth((t - (SPLIT_T[j - 1] - .55)) / .55)
    done = sum(1 for x in SPLIT_T if x <= t)
    w, h = gdim(j); c1 = gcell(j); c0 = gcell(max(0, j - 1)); r = (c0 + (c1 - c0) * e) * .42
    fl = hit(t, SPLIT_T[done - 1], .5) if done else 0
    for iy in range(h):
        for ix in range(w):
            x1, y1 = gpos(j, ix, iy)
            if j == 0: x, y = x1, y1
            else:
                w0, h0 = gdim(j - 1); px, py = (ix - w0 if ix >= w0 else ix), (iy - h0 if iy >= h0 else iy); x0, y0 = gpos(j - 1, px, py)
                x, y = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e
            new = j > 0 and (ix >= gdim(j - 1)[0] or iy >= gdim(j - 1)[1])
            col = (246, 214, 140) if not new else tuple(int(a + (b - a) * (1 - fl)) for a, b in zip((255, 244, 214), (246, 214, 140)))
            sh = max(0.0, math.sin(t * 2.2 - (ix * c1 + iy * c1) / 150)) ** 6                     # ななめに流れるきらめき（止まって見えないように）
            col = tuple(int(min(255, v * (.9 + .22 * sh))) for v in col)
            if j == 0: y += 9 * math.sin(t * 2.6)
            L.ball(img, x, y, max(2.2, r), col, hl=r > 5)
    px = 1620
    L.text(img, "分かれた回数", px, 300, 34, GREY); L.text(img, str(done), px, 400, 130, GOLD)
    L.text(img, "玉の数", px, 540, 34, GREY); L.text(img, fmt(2 ** done), px, 630, 92, CREAM, maxw=420)
    if t >= M["d1a"]:
        a = L.ease((t - M["d1a"]) / .8); L.text(img, "20回 → およそ100万", px, 760, 34, GREY, alpha=a, maxw=440)
        L.text(img, "30回 → およそ10億", px, 815, 34, GREY, alpha=L.ease((t - M["d1a"] - 2.2) / .8), maxw=440)
    if t >= M["d1c"]:
        a = L.ease((t - M["d1c"]) / .8); L.text(img, "対数 ＝ かけた回数", CX, 925, 54, GOLD, alpha=a)

# ---- 2 階段 ----
SX0, SW, SY0, SH = 470, 118, 850, 56
def step_xy(i): return SX0 + i * SW + SW / 2, SY0 - i * SH
def ball_on_steps(t):
    """→ (x, y, いまいる段／None)"""
    pos = 0; cur = None
    for t0, a, b in HOPS:
        d = hop_dur(a, b)
        if t >= t0 + d: pos = b
        elif t >= t0: cur = (t0, a, b, d)
    if cur:
        t0, a, b, d = cur; u = (t - t0) / d; xa, ya = step_xy(a); xb, yb = step_xy(b)
        x = xa + (xb - xa) * u; y = ya + (yb - ya) * u - (70 if abs(b - a) == 1 else 260) * 4 * u * (1 - u); return x, y - 24, None
    x, y = step_xy(pos); return x, y - 24, pos
def scene2(img, t):
    reached = lambda i: i == 0 or t >= M["d2"] + (i - 1) * HOP + HOPD
    q = t >= M["d2a"]
    for i in range(11):
        x, y = step_xy(i); hl = q and (i == 3 or (i == 8 and t >= M["d2c"] - .3))
        last = max([t0 + hop_dur(a, b) for t0, a, b in HOPS if b == i and t0 + hop_dur(a, b) <= t] or [-9])
        g = L.ease((t - CT[1] - .3 - i * .36) / .5)                                   # 階段は、左から1段ずつ立ち上がる
        if g <= 0: continue
        y = 905 - (905 - y) * g
        board(img, x - SW / 2 + 2, y, SW - 4, 905 - y, seed=i, bright=1.0 + .35 * hit(t, last, .6) + (.22 if hl else 0))
        if reached(i): L.text(img, fmt(2 ** i), x, y + 34, 32, INK, maxw=SW - 16)
        L.text(img, str(i), x, 945, 36, GOLD if hl else (GREY if reached(i) else DIM))
    L.text(img, "段", SX0 - 16, 945, 30, GREY, anchor="rm"); L.text(img, "数", SX0 - 16, SY0 + 34, 30, GREY, anchor="rm")
    if t >= CT[1] + .9:
        x, y, pos = ball_on_steps(t); L.glow(img, x, y, 24, (255, 230, 170), .5 + (.25 * math.sin(t * 3.1) if pos is not None else 0)); L.ball(img, x, y, 22, (246, 214, 140))
    if t >= M["q2"] and int(t * 2) % 2 == 0 and t < M["d2c"]: cv2.circle(img, (800 + 250, 300), 5, GOLD, -1, cv2.LINE_AA)
    if t >= M["q2"]:
        tx = 800; a = L.ease((t - M["q2"]) / .6)
        L.text(img, "8 × 32 ＝ " + ("256" if t >= M["d2c"] else "？"), tx, 300, 72, CREAM, alpha=a)
        if t >= M["d2a"]: L.text(img, "3段め", tx - 190, 220, 34, GOLD, alpha=L.ease((t - M["d2a"]) / .5))
        if t >= M["d2a"] + 1.6: L.text(img, "5段ぶん", tx - 10, 220, 34, GOLD, alpha=L.ease((t - M["d2a"] - 1.6) / .5))
        if t >= M["d2c"]: L.text(img, "8段め", tx + 200, 220, 34, GOLD, alpha=L.ease((t - M["d2c"]) / .5))
        if t >= M["d2d"]: L.text(img, "3 ＋ 5 ＝ 8", tx, 400, 64, GOLD, alpha=L.ease((t - M["d2d"]) / .8))

# ---- 3 1614年の表 ----
def scene3(img, t):
    u = t - CT[2]; x0, y0, rw, rh = 640, 200, 460, 62
    a = L.ease((u - .3) / 1.0)
    L.text(img, "1614", 1480, 330, 150, GOLD, alpha=L.ease(u / 1.0)); L.text(img, "ジョン・ネイピア", 1480, 460, 50, CREAM, alpha=L.ease((u - 1.5) / 1.0))
    L.text(img, "対数の表", 1480, 530, 40, GREY, alpha=L.ease((u - 2.5) / 1.0))
    if a <= 0: return
    board(img, x0 - 20, y0 - 20, rw + 40, rh * 12 + 40, seed=31, bright=.55 * a + .0, tone=(120, 86, 56))
    cv2.rectangle(img, (x0, y0), (x0 + rw, y0 + rh * 12), (236, 226, 204), -1)
    cv2.line(img, (x0 + rw // 2, y0), (x0 + rw // 2, y0 + rh * 12), (150, 140, 120), 2); cv2.rectangle(img, (x0, y0), (x0 + rw, y0 + rh), (214, 200, 170), -1)
    L.text(img, "段", x0 + rw * .25, y0 + rh / 2, 34, INK); L.text(img, "数", x0 + rw * .75, y0 + rh / 2, 34, INK)
    for i in range(11):
        y = y0 + rh * (i + 1); shown = t >= CT[2] + 1.5 + i * .9 + .3
        hl = (i in (3, 5) and t >= M["d3b"]) or (i == 8 and t >= M["d3b"] + 1.4)
        if hl: cv2.rectangle(img, (x0, y), (x0 + rw, y + rh), (255, 222, 130) if i != 8 else (255, 190, 120), -1)
        cv2.line(img, (x0, y), (x0 + rw, y), (190, 180, 160), 1)
        if shown: L.text(img, str(i), x0 + rw * .25, y + rh / 2, 36, INK, kind="b"); L.text(img, fmt(2 ** i), x0 + rw * .75, y + rh / 2, 36, INK)
    L.text(img, "（しくみの図）", x0 + rw / 2, y0 + rh * 12 + 44, 26, DIM)
    rowy = lambda i: y0 + rh * (i + 1) + rh / 2
    pts = [(CT[2] + 1.5 + i * .9, rowy(i)) for i in range(11)] + [(M["d3b"], rowy(3)), (M["d3b"] + .7, rowy(5)), (M["d3b"] + 1.4, rowy(8))]
    if u > 1.2: gy, _ = track(pts, t); guide(img, x0 - 64, gy, t)
    if t >= M["d3b"]:
        L.text(img, "8 × 32", 1480, 660, 60, CREAM, alpha=L.ease((t - M["d3b"]) / .6))
        L.text(img, "3 ＋ 5 ＝ 8 段め", 1480, 750, 52, GOLD, alpha=L.ease((t - M["d3b"] - .7) / .6))
        L.text(img, "＝ 256", 1480, 840, 60, CREAM, alpha=L.ease((t - M["d3b"] - 1.4) / .6))

# ---- 4 2本の定規 ----
RS, RX = 112, 520                                   # 1段の幅、下の定規の「1」の位置
def ruler(img, x1, y, h, up, seed, ring=(), nshow=11):
    """x1＝「1」の目もりの位置。up＝目もりが上のふちにあるか"""
    y = int(y); board(img, x1 - 44, y, RS * 10 + 88, h, seed=seed)
    for i in range(11):
        x = int(x1 + i * RS)
        if not (0 < x < W) or i >= nshow: continue
        ya, yb = (y + 3, y + 30) if up else (y + h - 30, y + h - 3); cv2.line(img, (x, ya), (x, yb), INK, 3, cv2.LINE_AA)
        L.text(img, fmt(2 ** i), x, y + h / 2 + (12 if up else -12), 30, INK, maxw=RS - 14)
    for i, col in ring:
        x = int(x1 + i * RS)
        if 0 < x < W: cv2.rectangle(img, (x - 50, y + 6), (x + 50, y + h - 6), col, 4, cv2.LINE_AA)
def scene4(img, t):
    k = 3 * L.smooth((t - M["d4a"] + .3) / 1.6) if t < M["d4c"] else 3 - 1 * L.smooth((t - M["d4c"] - .6) / 1.6)
    two = L.ease((t - M["d4"]) / 1.0); yb = 560; yt = yb - 112 - 190 * (1 - two)
    rb, rt = [], []
    if M["d4a"] + 1.4 <= t < M["d4c"]: rb.append((3, GOLD)); rt.append((0, GOLD))
    if M["d4b"] - 1.6 <= t < M["d4c"]: rt.append((5, RED)); rb.append((8, RED))
    if t >= M["d4c"] + 2.2: rb.append((2, GOLD)); rt.append((0, GOLD))
    if t >= M["d4d"]: rt.append((4, RED)); rb.append((6, RED))
    ipts = [(CT[3] + 1 + i * .55, float(i)) for i in range(11)] + [(M["d4"] + .3, 0.0), (M["d4b"] - 1.6, 5.0), (M["d4c"] + .3, 0.0), (M["d4d"] - .3, 4.0)]
    gi, _ = track(ipts, t, .6)
    ruler(img, RX, yb, 112, True, 41, rb, nshow=11 if t >= M["d4"] else int((t - CT[3] - 1) / .55 + .6) + 1)
    if t >= M["d4"]: ruler(img, RX + k * RS, yt, 112, False, 42, rt); L.text(img, "上の定規", RX - 60, yt - 34, 28, GREY, anchor="lm", alpha=two)
    L.text(img, "下の定規", RX - 60, yb + 150, 28, GREY, anchor="lm")
    if t >= CT[3] + .8: guide(img, RX + (k if t >= M["d4"] else 0) * RS + gi * RS, (yt if t >= M["d4"] else yb) - 36, t)
    if M["d4a"] + 1.4 <= t < M["d4c"]:
        L.text(img, "8 × 32 ＝ " + ("256" if t >= M["d4b"] - 1.4 else "？"), CX, 830, 70, CREAM, alpha=L.ease((t - M["d4a"] - 1.4) / .6))
    if t >= M["d4c"]:
        L.text(img, "4 × 16 ＝ " + ("64" if t >= M["d4d"] + .8 else "？"), CX, 830, 70, CREAM, alpha=L.ease((t - M["d4c"]) / .6))

# ---- 5 あいだの数 ----
def scene5(img, t):
    x1, S, y, h = 520, 350, 320, 120
    board(img, x1 - 50, y, S * 3.32 + 100, h, seed=51)
    for n in range(1, 11):
        p = math.log2(n); x = int(x1 + p * S); big = n in (1, 2, 4, 8)
        if not big and not (n == 3 and t >= M["d5"]) and not (n > 4 and t >= M["d5a"] + [5, 6, 7, 9, 10].index(n) * .6 + .35): continue
        col = (150, 30, 20) if n == 3 else INK
        cv2.line(img, (x, y + 3), (x, y + (40 if big else 28)), col, 4 if big or n == 3 else 2, cv2.LINE_AA)
        L.text(img, str(n), x, y + 76, 40 if big or n == 3 else 28, col)
    for i in range(4): L.text(img, f"{i}段め", x1 + i * S, y + h + 40, 30, GREY)
    if t >= M["d5"]:
        a = L.ease((t - M["d5"]) / .6); x = x1 + math.log2(3) * S
        cv2.line(img, (int(x), y - 72), (int(x), y - 100), RED, 3, cv2.LINE_AA); L.text(img, "3 は 1.58 段め", x, y - 130, 40, RED, alpha=a)
    if t >= M["d5b"]:
        a = L.ease((t - M["d5b"]) / 1.0); y2, S2 = 690, 196; labs = ["1", "10", "100", "1000", "1万", "10万", "100万"]
        board(img, x1 - 50, y2, S2 * 6 + 140, h, seed=52, bright=a)
        for i, s in enumerate(labs):
            x = int(x1 + i * S2); hl = (i == 3 and t >= M["d5c"]) or (i == 6 and t >= M["d5d"])
            cv2.line(img, (x, y2 + 3), (x, y2 + 40), INK, 4, cv2.LINE_AA); L.text(img, s, x, y2 + 78, 38, (150, 30, 20) if hl else INK, alpha=a)
            L.text(img, f"{i}", x, y2 + h + 44, 44 if hl else 32, GOLD if hl else GREY, alpha=a)
            if hl: cv2.rectangle(img, (x - 70, y2 + 6), (x + 70, y2 + h - 6), GOLD, 4, cv2.LINE_AA)
        L.text(img, "1段 ＝ 10倍　段の番号 ＝ 0 の数", CX, y2 - 50, 36, CREAM, alpha=a)
    L.text(img, "1段 ＝ 2倍", 520 - 50, y - 40, 32, CREAM, anchor="lm")
    X1 = lambda n: x1 + math.log2(n) * S; X2 = lambda i: x1 + i * 196
    pts = [(CT[4] + .5, X1(1), y - 36), (CT[4] + 1.6, X1(2), y - 36), (CT[4] + 2.7, X1(4), y - 36), (CT[4] + 3.8, X1(8), y - 36), (M["d5"], X1(3), y - 36)]
    pts += [(M["d5a"] + i * .6, X1(n), y - 36) for i, n in enumerate((5, 6, 7, 9, 10))]
    pts += [(M["d5b"] + .6, X2(0), 690 - 36), (M["d5c"] - 1.8, X2(1), 690 - 36), (M["d5c"] - .9, X2(2), 690 - 36), (M["d5c"], X2(3), 690 - 36),
            (M["d5c"] + .6, X2(4), 690 - 36), (M["d5c"] + 1.1, X2(5), 690 - 36), (M["d5d"], X2(6), 690 - 36)]
    gx, gy, _ = track(pts, t, .5); guide(img, gx, gy, t)

# ---- 6 音の定規（鍵盤） ----
K0, K1, KP, KX = 45, 81, 35, 500
BLACK = {1, 3, 6, 8, 10}
def key_x(m): return KX + (m - K0) * KP
def bar_len(m, lo=K0, hi=K1, a=250, b=120): return a + (b - a) * (m - lo) / (hi - lo)
def scene6(img, t):
    AS = [(45, 110, "d6a"), (57, 220, "d6b"), (69, 440, "d6c"), (81, 880, "d6d")]
    ly, lx0, sc = 250, 500, 1.44                                         # 上：ふるえる回数をそのまま並べた線
    cv2.line(img, (lx0, ly), (int(lx0 + 900 * sc), ly), (110, 114, 136), 3, cv2.LINE_AA)
    L.text(img, "ふるえる回数（1秒あたり）", lx0, ly - 100, 30, GREY, anchor="lm"); L.text(img, "鍵盤", KX - 28, 590, 30, GREY, anchor="rm")
    lit = {}
    for st, m, d, v, ins, vel in DEMO:
        if st <= t: lit[m] = max(lit.get(m, 0), hit(t, st, 1.2))
    for m in range(K0, K1 + 1):
        x = key_x(m); ln = bar_len(m); blk = m % 12 in BLACK; isA = m % 12 == 9; on = lit.get(m, 0)
        board(img, x - 14, 470, 29, ln, seed=m, bright=(.62 if blk else 1.0) * (1 + .7 * on), tone=(170, 120, 72) if isA else (150, 104, 64))
        if on > .05: L.glow(img, x, 470 + ln / 2, 26, (255, 226, 150), .5 * on)
    for m, hz, key in AS:
        if t < M[key]: continue
        a = L.ease((t - M[key]) / .5); x = key_x(m); xl = lx0 + hz * sc
        cv2.line(img, (int(xl), ly - 16), (int(xl), ly + 16), GOLD, 4, cv2.LINE_AA); L.text(img, str(hz), xl, ly - 40, 34, GOLD, alpha=a)
        cv2.line(img, (int(xl), ly + 20), (int(x), 462), (120, 110, 84), 2, cv2.LINE_AA)
        L.text(img, "ラ", x, 470 + bar_len(m) + 36, 34, GOLD, alpha=a); L.text(img, str(hz), x, 470 + bar_len(m) + 78, 28, GREY, alpha=a)
    if t >= M["d6e"]:
        a = L.ease((t - M["d6e"]) / .8)
        for j in range(3):
            xa, xb = key_x(45 + 12 * j), key_x(57 + 12 * j); yy = 840
            cv2.line(img, (int(xa + 16), yy), (int(xb - 16), yy), tuple(int(c * a) for c in BLUE), 3, cv2.LINE_AA); L.text(img, "×2", (xa + xb) / 2, yy + 36, 36, BLUE, alpha=a)
    n = sum(1 for x in SEMI_T if x <= t)
    if n and t < M["d6g"] + 6:
        m = 57 + n - 1; x = key_x(m); hz = 220 * 2 ** ((n - 1) / 12)
        L.text(img, f"{hz:.0f}", x, 440, 34, CREAM); (L.text(img, f"×1.06 を {n - 1} 回", key_x(63), 940, 40, CREAM) if n > 1 and t < M["d6g"] else None)
    cur = max([(st, m) for st, m, d, v, ins, vel in DEMO if st <= t] or [(M["c6"], 45)])
    cyc = 2 * 2 ** ((cur[1] - 45) / 12); amp = 12 + 34 * hit(t, cur[0], 2.2); xs = np.linspace(1420, 1740, 400)
    ys = 372 - amp * np.sin(2 * np.pi * cyc * (xs - 1420) / 320 - t * 9) * np.sin(np.pi * (xs - 1420) / 320)
    wp = (np.stack([xs, ys], 1) * 16).astype(np.int32); cv2.polylines(img, [wp], False, (110, 96, 60), 8, cv2.LINE_AA, 4); cv2.polylines(img, [wp], False, GOLD, 3, cv2.LINE_AA, 4)
    L.text(img, "いまの音のふるえ", 1580, 304, 26, GREY)
    if t >= M["d6g"]: L.text(img, "鍵盤 ＝ 音の高さの計算尺", CX, 950, 46, GOLD, alpha=L.ease((t - M["d6g"]) / .8))

# ---- 7 地震と星 ----
def scene7(img, t):
    br = 1 + .03 * math.sin(t * 2.4)
    xs = np.linspace(520, 1080, 500); ph = xs / 9 - t * 7; big = np.exp(-(((xs - t * 90) % 560 - 280) / 60) ** 2)      # 地震計の線（ゆれが右へ流れる）
    ys = 330 + (4 + 26 * big) * np.sin(ph) * np.sin(ph * .37 + 1); wp = (np.stack([xs, ys], 1) * 16).astype(np.int32)
    if t >= CT[6] + .8: cv2.polylines(img, [wp], False, (150, 110, 96), 2, cv2.LINE_AA, 4)
    if t >= CT[6] + .8:
        a = L.ease((t - CT[6] - .8) / .6); L.text(img, "地震のエネルギー", 760, 220, 40, CREAM, alpha=a)
        for i, (x, r, lab, key, off) in enumerate(((520, 6.2, "M5", "c7", 1.2), (630, 35, "M6", "d7", 1.8), (900, 196, "M7", "d7a", .6))):
            if t < M[key] + off: continue
            g = L.ease((t - M[key] - off) / .7); L.glow(img, x, 560, max(4, r * .5), (255, 150, 110), .25 + .12 * math.sin(t * 2.4 + i)); L.ball(img, x, 560, max(2, r * g * br), (255, 160, 120)); L.text(img, lab, x, 800, 38, GREY, alpha=g)
        if t >= M["d7"] + 2.4: L.text(img, "×32", 575, 860, 36, RED, alpha=L.ease((t - M["d7"] - 2.4) / .5))
        if t >= M["d7a"] + 1.2: L.text(img, "M5 の ×1000", 900, 860, 36, RED, alpha=L.ease((t - M["d7a"] - 1.2) / .5))
    if t >= M["d7b"]:
        a = L.ease((t - M["d7b"]) / .8); L.text(img, "星の明るさ", 1520, 220, 40, CREAM, alpha=a)
        L.glow(img, 1400, 520, 30, (255, 244, 220), (2.0 + .35 * math.sin(t * 5.3)) * a); L.glow(img, 1400, 520, 8, (255, 255, 255), 3 * a); L.text(img, "1等星", 1400, 700, 36, GREY, alpha=a)
        L.glow(img, 1680, 520, 4, (255, 244, 220), (1.2 + .5 * math.sin(t * 6.1)) * a); L.text(img, "6等星", 1680, 700, 36, GREY, alpha=a)
        L.text(img, "5等級の差 ＝ 100倍", 1540, 800, 38, BLUE, alpha=L.ease((t - M["d7b"] - 1.5) / .6))

# ---- まとめ・最後のカノン（鍵盤の上に玉が落ちる） ----
F0, F1, FP = 36, 90, 26
FX = (W - (F1 - F0) * FP) / 2; FY = 790; FALL = 1.9; TOPY = 150
def fx(m): return FX + (m - F0) * FP
def keys_fin(img, t, alpha=1.0):
    lit = {}
    for st, m, d, v, ins, vel in FIN:
        if st > t: break
        if t - st < 1.5: lit[m] = max(lit.get(m, (0, 0))[0], hit(t, st, .9)), v
    for m in range(F0, F1 + 1):
        x = fx(m); ln = bar_len(m, F0, F1, 165, 90); blk = m % 12 in BLACK; on, v = lit.get(m, (0, 0))
        if t < M["fin"]: on = max(on, .5 * max(0.0, math.sin(t * 2.4 - m * .22)) ** 8)
        board(img, x - 11, FY, 22, ln, seed=m, bright=alpha * (.62 if blk else 1.0) * (1 + .8 * on), tone=(170, 120, 72) if m % 12 == 9 else (150, 104, 64))
        if on > .05: L.glow(img, x, FY + 20, 22, VC.get(v, GOLD), .55 * on)
    for m, hz in ((45, 110), (57, 220), (69, 440), (81, 880)): L.text(img, str(hz), fx(m), FY + bar_len(m, F0, F1, 165, 90) + 30, 26, GREY, alpha=alpha)
def scene_out(img, t):
    for i, (key, s) in enumerate((("o1", "対数は、何回かけたかを数える"), ("o2", "だから、かけ算が足し算になる"), ("o3", "けたちがいの世界を、1本の定規に並べられる"))):
        if t >= M[key]:
            a = L.ease((t - M[key]) / .7) * (1 if t < M["o4"] + 3 else max(0, 1 - (t - M["o4"] - 3) / 1.5))
            L.text(img, f"{i + 1}", 420, 300 + i * 130, 60, GOLD, alpha=a); L.text(img, s, 500, 300 + i * 130, 56, CREAM, anchor="lm", alpha=a, maxw=1300)
    keys_fin(img, t, L.ease((t - M["OUT"] - .3) / 1.5))
def scene_fin(img, t):
    u = t - M["fin"]
    for st, m, d, v, ins, vel in FIN:
        if st - FALL > t: break
        if t > st + .6: continue
        col = VC.get(v, GOLD); r = 17 if v in (0,) else (11 if v == 9 else 14); x = fx(m)
        if t <= st:
            q = 1 - (st - t) / FALL; y = TOPY + (FY - r - TOPY) * q ** 1.7; a = min(1, q * 4)
            c = tuple(int(k * a) for k in col); L.glow(img, x, y - 26 * q, 10, col, .25 * a); L.glow(img, x, y, 20, col, .5 * a); L.ball(img, x, y, r, c)
        else:
            q = (t - st) / .6; y = FY - r - 90 * 4 * q * (1 - q) * .6 - 20 * q; a = 1 - q
            L.ball(img, x + (v - 2) * 6 * q, y, r * (1 - .3 * q), tuple(int(k * a) for k in col), hl=a > .5)
    keys_fin(img, t)
    ci = int(math.floor(u / CH)); names = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
    if 0 <= ci < 72: L.text(img, names[ci % 8], W - 130, 96, 54, GOLD)
    L.text(img, "Pachelbel — Canon in D", 90, 96, 38, (200, 204, 220), anchor="lm", alpha=L.ease(u / 2) * (1 if u < 20 else max(0, 1 - (u - 20) / 3)))
    if t > M["end"] - 2.5:
        img[:] = (img * max(0, (M["end"] + .3 - t) / 2.8)).astype(np.uint8)

SC = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]
def frame(fi):
    t = fi / FPS; img = BG.copy()
    if t < CT[0]:
        L.text(img, "対数ってなに？", W / 2, H / 2 - 70, 120, CREAM, alpha=L.ease(t / 1))
        L.text(img, "数式なしで、玉と階段と、木の定規で", W / 2, H / 2 + 70, 46, GREY, alpha=L.ease((t - .8) / 1))
        for i in range(11): board(img, 410 + i * 100, 830 - i * 14 - 30 * L.ease((t - .3 - i * .1) / .6), 92, 40, seed=i, bright=L.ease((t - .3 - i * .1) / .6))
        if t > 1.6:
            q = (t - 1.6) / .62; i = int(q) % 11; u = q - int(q); i2 = (i + 1) % 11
            xa, ya, xb, yb = 456 + i * 100, 800 - i * 14, 456 + i2 * 100, 800 - i2 * 14; e = L.smooth(u / .75)
            x = xa + (xb - xa) * e; y = ya + (yb - ya) * e - (60 if i2 else 150) * 4 * e * (1 - e) - 20
            L.glow(img, x, y, 22, (255, 230, 170), .5); L.ball(img, x, y, 20, (246, 214, 140))
    elif t < M["OUT"]:
        k = ladder(img, t); title(img, k, t - CT[k]); SC[k](img, t)
    elif t < M["fin"]: scene_out(img, t)
    else: scene_fin(img, t)
    if t < M["fin"] + 1: L.caption(img, L.caption_at(TL, t), y=H - 50)
    return img

def render_part(a, b, out):
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(np.ascontiguousarray(frame(fi)).tobytes())
        if (fi - a) % (FPS * 30) == 0: print(f"  {out} {fi / FPS:.0f}s", flush=True)
    p.stdin.close(); p.wait()

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "info"
    print("長さ", round(DUR, 1), "秒", {k: round(v, 1) for k, v in M.items() if k[0] == "c" or k in ("OUT", "fin", "end")})
    NF = int(DUR * FPS)
    if mode == "stills":
        secs = [float(x) for x in sys.argv[2:]]; print(L.stills(frame, sorted(secs), f"{L.BD}/tai"))
    if mode == "audio": build_audio(f"{L.BD}/tai.wav")
    if mode == "part": render_part(int(sys.argv[2]), min(NF, int(sys.argv[3])), sys.argv[4])
    if mode == "all":
        wav = f"{L.BD}/tai.wav"; build_audio(wav); n = int(os.environ.get("JOBS", "2")); cuts = [NF * i // n for i in range(n + 1)]
        ps = [subprocess.Popen([sys.executable, __file__, "part", str(cuts[i]), str(cuts[i + 1]), f"{L.BD}/tai_p{i}.mp4"]) for i in range(n)]
        for p in ps: p.wait()
        with open(f"{L.BD}/tai_list.txt", "w") as f: f.write("".join(f"file 'tai_p{i}.mp4'\n" for i in range(n)))
        out = os.path.join(L.ROOT, "output/long_taisuu.mp4"); os.makedirs(os.path.dirname(out), exist_ok=True)
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{L.BD}/tai_list.txt", "-i", wav, "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True); print(out)
