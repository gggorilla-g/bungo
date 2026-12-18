# whalefall_creatures.py — 鯨骨生物群集に実際に来る生き物を、切り絵の輪郭で描く（横から見た形。輪郭だけで何かわかるように）
#   段階1（食べに来る）：ヌタウナギ、オンデンザメ、ソコダラ、ズワイガニの仲間、タコ、ダイオウグソクムシ
#   段階2〜3（増える・分解する）：コシオリエビ、巻貝、イガイ（ムール貝の仲間）、ホネクイハナムシ
#   段階4（住みか）：イソギンチャク、ガラス海綿
#   どれも「(形の多角形のリスト, 穴の多角形のリスト)」を返す。長さ1の座標で、右が頭、t は時刻（動き）
#   python3 tools/whalefall_creatures.py → build_whalefall/zukan.png（一覧）
import math
import numpy as np, cv2
def prof(top, bot, n=80):                                  # 上の輪郭と下の輪郭（x 0..1 の関数）から、閉じた形
    xs = np.linspace(0, 1, n); return np.concatenate([np.stack([xs, [top(x) for x in xs]], 1), np.stack([xs[::-1], [bot(x) for x in xs[::-1]]], 1)])
def wav(P, A, k, t, w=3.0, fix=1.0):                       # 体のうねり：頭（x=1）ほど小さく、尾（x=0）ほど大きく
    P = P.copy(); P[:, 1] += A * (1 - P[:, 0] / fix).clip(0, 1) ** 1.5 * np.sin(k * P[:, 0] - w * t); return P
def ell(cx, cy, rx, ry, n=24, a0=0, a1=2 * math.pi): a = np.linspace(a0, a1, n); return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)
def taper(p0, p1, w0, w1, bend=0.0, n=12):                 # 先が細くなる棒（脚・触手・ひげ）
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0; L = np.linalg.norm(d); u = d / L; nv = np.array([-u[1], u[0]])
    s = np.linspace(0, 1, n); c = p0[None] + d[None] * s[:, None] + nv[None] * (bend * L * np.sin(math.pi * s))[:, None]
    w = (w0 + (w1 - w0) * s)[:, None] * .5; return np.concatenate([c + nv * w, (c - nv * w)[::-1]])
def hagfish(t=0):          # ヌタウナギ：細長い、あごがない、口のまわりに短いひげ、尾にうすいひれ
    top = lambda x: .032 + .004 * math.sin(math.pi * x) + (.018 * (1 - x / .12) if x < .12 else 0) - (.02 * ((x - .96) / .04) ** 2 if x > .96 else 0)
    bot = lambda x: -.030 - (.016 * (1 - x / .12) if x < .12 else 0) + (.02 * ((x - .96) / .04) ** 2 if x > .96 else 0)
    B = wav(prof(top, bot), .05, 9, t); out = [B]
    for k, (dy, l) in enumerate(((.012, .045), (-.004, .05), (-.018, .04))): out.append(taper((.995, dy), (1.0 + l, dy + .012 * (k - 1)), .006, .002))
    return out, [ell(.95, .012, .006, .006)]
def sleeper_shark(t=0):    # オンデンザメ：長い葉巻の形、丸い鼻先、小さな背びれ2つ、しりびれなし、上の葉が長い尾
    def h(x): return .085 * math.sin(math.pi * min(1, max(0, (x - .16) / .80))) ** .55 if x > .16 else .025
    top = lambda x: (.025 + .02 * (x - .16) / .02 if .16 < x < .18 else h(x)) if x > .16 else .02 + .005 * x / .16
    bot = lambda x: -.8 * h(x) if x > .16 else -.016
    B = prof(top, bot); tip = ell(.955, .0, .05, h(.93) * .95, 20, -math.pi / 2, math.pi / 2); tip[:, 0] = .93 + (tip[:, 0] - .955) * .8
    tail = np.array([[.17, .022], [.02, .13], [-.02, .12], [.06, .02], [.04, -.06], [.17, -.014]])
    d1 = np.array([[.50, .08], [.56, .135], [.60, .08]]); d2 = np.array([[.33, .055], [.38, .10], [.41, .045]])
    pec = np.array([[.78, -.05], [.69, -.13], [.73, -.04]]); out = [wav(B, .025, 6, t), wav(tail, .025, 6, t), d1, d2, pec, tip]
    return out, [ell(.90, .035, .010, .008)]
def rattail(t=0):          # ソコダラ：大きな頭と目、急に細くなって糸のようにとがる尾、高い第1背びれ、長いひれのふち、あごのひげ
    def h(x): return .002 + .11 * (x / .7) ** 1.6 if x < .7 else .112 - .02 * ((x - .7) / .3) ** 1.5
    top = lambda x: h(x) if x < .9 else h(.9) * (1 - ((x - .9) / .1) ** 2) ** .5 + .01
    bot = lambda x: -.8 * h(x) if x < .92 else -.8 * h(.92) * (1 - ((x - .92) / .08) ** 2) ** .5 - .01
    B = wav(prof(top, bot), .04, 8, t, fix=.8)
    d1 = np.array([[.66, .10], [.70, .25], [.74, .11]]); fr_top = prof(lambda x: h(.05 + .58 * x) + .025, lambda x: h(.05 + .58 * x), 40); fr_top[:, 0] = .05 + .58 * fr_top[:, 0]
    fr_bot = prof(lambda x: -.8 * h(.05 + .6 * x), lambda x: -.8 * h(.05 + .6 * x) - .022, 40); fr_bot[:, 0] = .05 + .6 * fr_bot[:, 0]
    out = [B, d1, wav(fr_top, .04, 8, t, fix=.8), wav(fr_bot, .04, 8, t, fix=.8), taper((.95, -.07), (.97, -.12), .006, .002), np.array([[.78, -.02], [.66, -.11], [.72, -.01]])]
    return out, [ell(.90, .04, .028, .028)]
def tanner_crab(t=0):      # ズワイガニの仲間：丸みのある甲羅、とても長い脚が4対、小さなはさみ
    out = [ell(.5, .30, .17, .11, 30, math.pi, 2 * math.pi), ell(.5, .30, .17, .045, 30, 0, math.pi)]
    for k in range(4):
        for s in (-1, 1):
            a = .25 + k * .18; kx = .5 + s * (.17 + .10 * math.cos(a)); ky = .40 - .14 * k * .3
            ph = t * 2 + k * 1.6 + (math.pi if s > 0 else 0)                       # 歩く：脚を順に持ち上げて、前後にふる
            knee = (.5 + s * (.28 + .08 * k) + .02 * math.cos(ph), .12 - .03 * k - .05 * max(0, math.sin(ph))); foot = (.5 + s * (.40 + .09 * k) + .04 * math.cos(ph), .60 - .05 * max(0, math.sin(ph)))
            out += [taper((.5 + s * .12, .32), knee, .028, .022), taper(knee, foot, .022, .006)]
    for s in (-1, 1): out += [taper((.5 + s * .14, .26), (.5 + s * .22, .14), .03, .025), ell(.5 + s * .23, .12, .035, .022)]
    P = [np.column_stack([p[:, 0], .65 - p[:, 1]]) for p in out]; return P, [ell(.45, .43, .012, .012), ell(.55, .43, .012, .012)]
def octopus(t=0):          # タコ（深海のタコ）：丸い頭（胴）、目のふくらみ、先が巻く8本の腕
    out = [ell(.5, .72, .16, .22)]
    for k in range(8):
        a = math.pi * (.08 + .84 * k / 7); base = (.5 + .12 * math.cos(a), .52); L = .45 + .05 * math.sin(k * 1.7)
        pts = []; ang = -math.pi / 2 + (a - math.pi / 2) * 1.4; x, y = base; w = .045
        for q in range(14):
            pts.append((x, y, w)); ang += (.06 + .05 * math.sin(t * .8 + k)) * (1 if math.cos(a) > 0 else -1) * (1 + q * .25); x += L / 14 * math.cos(ang); y += L / 14 * math.sin(ang); w *= .86
        for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]): out.append(taper((x0, y0), (x1, y1), w0, w1, n=4))
    out.append(ell(.40, .68, .045, .04)); out.append(ell(.60, .68, .045, .04))
    P = [np.column_stack([p[:, 0], p[:, 1]]) for p in out]; return P, [ell(.40, .68, .018, .018), ell(.60, .68, .018, .018)]
def isopod(t=0):           # ダイオウグソクムシ：背中が弓なり、節がならぶ鎧、触角、尾の扇、下に脚
    top = lambda x: .03 + .17 * math.sin(math.pi * x) ** .8; bot = lambda x: -.02 - .02 * math.sin(math.pi * x)
    B = prof(top, bot); out = [B, taper((.98, .08), (1.18, .02), .02, .006, .1), taper((.97, .05), (1.08, -.04), .016, .006)]
    fan = np.array([[.02, .04], [-.10, .08], [-.12, -.01], [.02, -.03]]); out.append(fan)
    for k in range(7): x = .15 + k * .11; ph = t * 3 - k * .9; out.append(taper((x, -.02), (x + .06 * math.sin(ph), -.11 + .02 * max(0, math.cos(ph))), .022, .010))   # 脚が前から後ろへ波のように動く
    holes = [np.array([[x, -.02], [x + .008, -.02], [x + .004 + .008, top(x) - .01], [x + .004, top(x) - .01]]) for x in np.linspace(.12, .86, 9)]
    return out, holes + [ell(.93, .09, .02, .02)]
def squat_lobster(t=0):    # コシオリエビ：小さな体、前へのびるとても長いはさみの腕、尾は体の下へ折れる
    out = [ell(.35, .10, .12, .07), ell(.22, .04, .08, .05)]
    for s, dy in ((1, .02), (-1, -.01)): out += [taper((.42, .10 + dy), (.75, .18 + dy), .025, .02), taper((.75, .18 + dy), (1.05, .16 + dy + .05 * math.sin(t * .8 + s)), .02, .014), ell(1.06, .16 + dy + .05 * math.sin(t * .8 + s), .05, .018)]
    for k in range(4):
        x = .28 + k * .06; ph = t * 2.5 + k * 1.7; kx = x + .06 + .025 * math.cos(ph); ky = -.05 + .02 * max(0, math.sin(ph))
        out += [taper((x, .06), (kx, ky), .014, .008), taper((kx, ky), (kx + .04, -.08 + .015 * max(0, math.sin(ph))), .008, .004)]
    out.append(taper((.46, .14), (.66, .30), .006, .002, .1)); return out, [ell(.43, .13, .01, .01)]
def snail(t=0):            # 巻貝：らせんのからと、足
    out = [ell(.5, .05, .32, .05)]; P = []
    for k in range(60): a = k / 59 * 3.4 * math.pi; r = .22 * math.exp(-a / 6.0); P.append((.48 + r * math.cos(a) + .07 * (k / 59), .2 + r * math.sin(a) * .9 + .12 * k / 59))
    sh = ell(.48, .22, .22, .18); out.append(sh)
    holes = [taper(P[k], P[k + 1], .012, .012, n=2) for k in range(0, 58, 2)]
    w = .03 * math.sin(t * 1.3); out.append(taper((.80, .06), (.92, .16 + w), .02, .008, .1)); out.append(taper((.78, .06), (.86, .17 - w), .016, .006, .1))   # 触角がゆっくりゆれる
    out[0] = ell(.5 + .02 * math.sin(t * .9), .05, .32 + .02 * math.sin(t * .9 + 1), .05); return out, holes
def mussel(t=0):           # イガイの仲間（深海のムール貝）：細長い二枚貝が骨にむらがる
    out = []; r = np.random.default_rng(2); holes = []
    for k in range(9):
        cx, cy, a = .1 + k * .1 + r.normal(0, .02), .1 + r.normal(0, .04), r.uniform(-.6, .6); s = r.uniform(.8, 1.2)
        e = ell(0, 0, .09 * s, .035 * s); c, sn = math.cos(a), math.sin(a); out.append(e @ np.array([[c, sn], [-sn, c]]) + [cx, cy])
        l = np.array([[-.07 * s, 0], [.07 * s, 0]]) @ np.array([[c, sn], [-sn, c]]) + [cx, cy]; holes.append(taper(l[0], l[1], .006, .004, n=2))
    return out, holes
def osedax(t=0):           # ホネクイハナムシ：骨から生える赤い小さな羽のかたまり（口も腸もない）
    out = []; r = np.random.default_rng(5)
    for k in range(14):
        x = .05 + k * .065 + r.normal(0, .01); h = r.uniform(.12, .25); sw = .03 * math.sin(t * 1.2 + k)
        out.append(taper((x, 0), (x + sw, h), .012, .008))
        for q in range(4): a = -1.2 + q * .8; out.append(taper((x + sw, h), (x + sw + .06 * math.sin(a), h + .07 * math.cos(a) + .02), .012, .004, .3))
    return out, []
def anemone(t=0):          # イソギンチャク：柱の上に、ゆれる触手の冠
    out = [prof(lambda x: .06 + .02 * x, lambda x: -.06 - .02 * x, 20) @ np.array([[0, 1], [1, 0]]) * [1, .45] + [.5, 0]]
    out[0] = np.column_stack([.5 + (out[0][:, 0] - .5), out[0][:, 1]])
    out = [np.array([[.42, 0], [.58, 0], [.62, .40], [.38, .40]])]
    for k in range(13): a = math.pi * (.05 + .9 * k / 12); out.append(taper((.5 + .1 * math.cos(a), .40), (.5 + .30 * math.cos(a) + .06 * math.sin(t * .8 + k * .7), .40 + .25 * math.sin(a) + .02 + .03 * math.cos(t * .8 + k * .7)), .03, .008, .15 * math.cos(a)))
    return out, []
def glass_sponge(t=0):     # ガラス海綿（カイロウドウケツの仲間）：少しそった筒、上はふた、根もとに細いひげ根。格子の壁
    hw = lambda y: .07 + .06 * y ** 1.3; bend = lambda y: .05 * y * y
    n = 40; ys = np.linspace(.08, 1, n); R_ = [(.5 + bend(y) + hw(y), y) for y in ys]; L_ = [(.5 + bend(y) - hw(y), y) for y in ys[::-1]]
    cap = [(.5 + bend(1) + hw(1) * math.cos(a), 1 + .05 * math.sin(a)) for a in np.linspace(0, math.pi, 12)]
    body = np.array([(x, y) for (x, y) in R_ + cap + L_])
    out = [body]
    for k in range(7): a = -.9 + k * .3; out.append(taper((.5, .1), (.5 + .14 * math.sin(a), .1 - .1 * math.cos(a)), .012, .004))   # ひげ根
    holes = []
    for j in range(9):
        y = .16 + j * .09
        for i in range(4):
            x = .5 + bend(y) - hw(y) + (i + .5 + .5 * (j % 2)) * 2 * hw(y) / 4.5
            if abs(x - .5 - bend(y)) < hw(y) - .025: holes.append(np.array([[x, y - .03], [x + .02, y], [x, y + .03], [x - .02, y]]))
    return out, holes
CAT = [("ヌタウナギ", hagfish, 1), ("オンデンザメ", sleeper_shark, 1), ("ソコダラ", rattail, 1), ("ズワイガニの仲間", tanner_crab, 1), ("タコ", octopus, 1), ("ダイオウグソクムシ", isopod, 1),
       ("コシオリエビ", squat_lobster, 3), ("巻貝", snail, 2), ("イガイの仲間", mussel, 3), ("ホネクイハナムシ", osedax, 3), ("イソギンチャク", anemone, 4), ("ガラス海綿", glass_sponge, 4)]
def draw(mask, shapes, holes, x, y, s, flip=False, ss=4):     # 多角形を、(x,y) を左下、大きさ s で mask に描く
    def tr(P): Q = np.array(P, float).copy(); Q[:, 0] = 1 - Q[:, 0] if flip else Q[:, 0]; return ((np.column_stack([x + Q[:, 0] * s, y - Q[:, 1] * s])) * ss).round().astype(np.int32)
    for P in shapes: cv2.fillPoly(mask, [tr(P)], 255, cv2.LINE_AA, 2)
    for P in holes: cv2.fillPoly(mask, [tr(P)], 0, cv2.LINE_AA, 2)
if __name__ == "__main__":
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1920, 1080; img = np.zeros((H, W, 3), np.float32) + np.array([.06, .09, .12], np.float32)
    for k, (name, f, st) in enumerate(CAT):
        cx, cy = 60 + (k % 4) * 470, 310 + (k // 4) * 350; m = np.zeros((H, W), np.uint8); sh, ho = f(0.3); draw(m, sh, ho, cx, cy, 300); m = m.astype(np.float32) / 255
        col = {1: (.78, .74, .66), 2: (.70, .62, .50), 3: (.86, .40, .38), 4: (.66, .78, .74)}[st]
        img = img * (1 - m[..., None]) + np.array(col, np.float32) * m[..., None]
    im = Image.fromarray((img * 255).astype(np.uint8)); d = ImageDraw.Draw(im); F = ImageFont.truetype("bigface/fonts/ZenOldMincho-Medium.ttf", 26)
    for k, (name, f, st) in enumerate(CAT): d.text((60 + (k % 4) * 470, 352 + (k // 4) * 350 - 0), f"{name}（段階{st}）", font=F, fill=(220, 220, 220))
    im.save("build_whalefall/zukan.png"); print("build_whalefall/zukan.png")
# ---- 浅い海（生きている1時間）ですれ違う生き物 ----
def sardine(t=0):          # イワシの仲間：紡錘形、二またの尾
    top = lambda x: .075 * math.sin(math.pi * min(1, max(0, (x - .12) / .88))) ** .7 + .012; bot = lambda x: -.065 * math.sin(math.pi * min(1, max(0, (x - .12) / .88))) ** .8 - .01
    B = wav(prof(top, bot, 40), .03, 7, t, 9); tail = wav(np.array([[.14, .0], [.0, .07], [.04, .0], [.0, -.07]]), .03, 7, t, 9)
    return [B, tail], [ell(.88, .02, .012, .012, 10)]
def sea_turtle(t=0):       # ウミガメ：前が少し高い楕円のこうら、大きな前ひれ（ゆっくり羽ばたく）、小さな後ろひれ、頭
    f = math.sin(t * 1.1)
    shell = prof(lambda x: .13 * math.sin(math.pi * x) ** .7 + .01, lambda x: -.05 * math.sin(math.pi * x) ** .9, 40); shell[:, 0] = .22 + shell[:, 0] * .58
    head = ell(.86, .035, .065, .042, 20)
    fl = prof(lambda x: .16 * (1 - x) ** .6 * (.4 + .6 * math.sin(math.pi * min(1, x * 1.6 + .2))) + .008, lambda x: -.05 * (1 - x) - .008, 20); a = -.9 - .45 * f; c, s_ = math.cos(a), math.sin(a)
    fl = fl * [.34, 1] @ np.array([[c, s_], [-s_, c]]) + [.64, .0]
    bk = prof(lambda x: .04 * (1 - x) + .006, lambda x: -.02 * (1 - x) - .006, 10); a2 = -2.6 + .2 * f; c2, s2 = math.cos(a2), math.sin(a2); bk = bk * [.14, 1] @ np.array([[c2, s2], [-s2, c2]]) + [.26, .0]
    return [shell, head, fl, bk], []
def dolphin(t=0):          # イルカ：とがった口先、高い背びれ、横向きの尾びれ
    top = lambda x: (.11 * math.sin(math.pi * min(1, max(0, (x - .1) / .78))) ** .6 + .01) if x < .88 else .03 * (1 - (x - .88) / .12) + .012
    bot = lambda x: -(.09 * math.sin(math.pi * min(1, max(0, (x - .1) / .78))) ** .7 + .008) if x < .88 else -.012
    B = wav(prof(top, bot, 60), .03, 5, t, 4); fl = wav(np.array([[.12, .0], [-.02, .08], [.02, .0], [-.02, -.08]]), .03, 5, t, 4)
    dor = np.array([[.45, .10], [.52, .21], [.58, .10]]); pec = np.array([[.70, -.06], [.60, -.15], [.64, -.05]])
    return [B, fl, dor, pec], [ell(.86, .03, .008, .008, 10)]
SHALLOW = [("イワシの仲間", sardine), ("ウミガメ", sea_turtle), ("イルカ", dolphin)]
def tuna(t=0):             # マグロ：紡錘形、三日月の尾びれ、背と腹に並ぶ小さなひれ。体はほとんど曲げず、尾だけを速く振る
    h = lambda x: .13 * math.sin(math.pi * min(1, max(0, (x - .10) / .90))) ** .62 + .014 * (1 - x)
    B = prof(lambda x: h(x) + .006, lambda x: -.9 * h(x) - .006, 60); B[:, 0] = .12 + B[:, 0] * .88; sw = .05 * math.sin(t * 11)   # 尾の付け根は細いが、つながる太さ
    up = np.array([[.15, .02], [.07, .07], [.0, .15], [-.04, .235], [.01, .215], [.06, .13], [.12, .05], [.16, .0]]); up[:, 1] += sw * up[:, 1] / .23
    lo = up * [1, -1]; lo[:, 1] += 2 * sw * (-lo[:, 1]) / .23 * 0
    tail = np.concatenate([up, lo[::-1]])   # 三日月の尾：上下の葉
    out = [B, tail, np.array([[.56, .12], [.64, .23], [.70, .11]]), np.array([[.40, .10], [.45, .16], [.49, .08]]), np.array([[.42, -.08], [.46, -.15], [.50, -.07]]),
           np.array([[.74, -.02], [.60, -.08], [.66, .0]])]
    return out, [ell(.92, .03, .012, .012, 10)]
def diver(t=0):            # ダイバー：水平に進む人の横顔、背中にタンク、腕は体にそわせ、足ひれをゆっくりあおる（泡は出さない）
    k = math.sin(t * 1.2) * .05
    body = prof(lambda x: .045 + .02 * math.sin(math.pi * x), lambda x: -.04 - .012 * math.sin(math.pi * x), 30); body[:, 0] = .32 + body[:, 0] * .50
    tank = taper((.44, .09), (.72, .09), .05, .05, n=6)
    out = [body, tank, ell(.44, .09, .025, .025, 10), ell(.72, .09, .025, .025, 10), ell(.86, .03, .05, .045, 20), np.array([[.86, .05], [.93, .055], [.93, .01], [.86, .015]]),
           taper((.36, .01), (.20, .015 + k), .055, .04), taper((.36, -.01), (.20, -.02 - k), .055, .04),
           np.array([[.21, .03 + k], [.02, .07 + 2.2 * k], [.0, .045 + 2.2 * k], [.20, .0 + k]]), np.array([[.21, -.03 - k], [.02, -.06 - 2.2 * k], [.0, -.035 - 2.2 * k], [.20, -.005 - k]]),
           taper((.74, -.02), (.62, -.05), .03, .025)]
    return out, []
SHALLOW += [("マグロ", tuna), ("ダイバー", diver)]
