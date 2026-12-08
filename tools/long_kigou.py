# long_kigou.py — 長尺 AH「数学の記号、やさしい順に16個」（横長 1920x1080・24fps・約8分）
#   元のしくみ（docs/trend/backlog.md の AH）：番号・記号・名前・短い意味・玉の図の例を、やさしい記号から ∫・∇ まで順に。QaJkbppaEdU（4.12万回／29日、登録243人、8.8分）
#   うちの形：記号ごとに、玉の図が動いて意味を見せる。裏でカノン進行が鳴り、記号が2つ進むごとにカノンの声が1つずつ加わる（最後は本物の重なり）
#   歴史の話は、よく知られているものだけを「と言われている」で言う（＝ は 1557年レコード、∞ は 1655年ウォリス、∫ はライプニッツが S をのばした形）
#   python3 tools/long_kigou.py [stills|all]  → output/long_kigou.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import longkit as L
import pleasant as P

W, H, FPS, SR = L.W, L.H, L.FPS, L.SR
CH = 1.5
# (記号, 名前, 語り［最初の文のあとで図が動き出す］)
SYM = [
 ("+", "たす", ["1つめは、たす。", "2つのまとまりを、1つにまとめるのだ。", "3個と2個で、5個なのだ。", "足す順番を入れかえても、答えは同じなのだ。"]),
 ("−", "ひく", ["2つめは、ひく。", "まとまりから、いくつか取りのぞくのだ。", "5個から2個が出ていって、3個なのだ。", "ひく順番は、入れかえられないのだ。"]),
 ("×", "かける", ["3つめは、かける。", "同じ数のまとまりを、何回もならべるのだ。", "4個の列が3つで、12個なのだ。", "3個の列が4つでも、同じ12個なのだ。"]),
 ("÷", "わる", ["4つめは、わる。", "同じ数ずつに、分けるのだ。", "12個を3つに分けると、4個ずつなのだ。", "6つに分けたら、2個ずつなのだ。"]),
 ("=", "イコール", ["5つめは、イコール。", "左と右が、同じ大きさだということなのだ。", "この記号は、1557年にイギリスのロバート・レコードが使い始めたと言われているのだ。", "左右に同じものを足しても、つり合ったままなのだ。"]),
 ("≠", "ノットイコール", ["6つめは、ノットイコール。", "イコールに線を引くと、等しくない、という意味になるのだ。", "4個と5個は、つり合わないのだ。", "1個ちがうだけでも、イコールにはならないのだ。"]),
 ("<", "しょうなり", ["7つめは、しょうなり。", "開いている方が、大きいのだ。", "3は、7より小さいのだ。", "向きを逆にすると、だいなり。7は3より大きい、なのだ。"]),
 ("%", "パーセント", ["8つめは、パーセント。", "100個のうち、いくつか、という意味なのだ。", "100個のうち25個で、25パーセントなのだ。", "半分なら50パーセント。ぜんぶなら100パーセントなのだ。"]),
 ("√", "ルート", ["9つめは、ルート。", "正方形にならべたときの、1辺の数なのだ。", "16個を正方形にすると、1辺は4個。だから、ルート16は4なのだ。", "ルート2は、ぴったりの数にならない。1.414…と、ずっと続くのだ。"]),
 ("!", "かいじょう", ["10こめは、かいじょう。", "ならべ方が、何通りあるかを数えるのだ。", "3色の玉のならべ方は、3かける2かける1で、6通りなのだ。", "10個なら、362万8800通り。あっという間に大きくなるのだ。"]),
 ("Δ", "デルタ", ["11こめは、デルタ。", "どれだけ変わったか、変化の量を表すのだ。", "玉が動いたきょりが、デルタ x なのだ。", "温度の変化も、時間の変化も、デルタで書けるのだ。"]),
 ("Σ", "シグマ", ["12こめは、シグマ。", "ギリシャ文字のシグマで、ぜんぶ足す、という意味なのだ。", "1から10まで足すと、55なのだ。", "1から100まで足すと、5050。ガウスの話で有名なのだ。"]),
 ("π", "パイ", ["13こめは、パイ。", "円のまわりの長さは、直径のおよそ3.14倍。", "この、いつも同じ比を、パイと呼ぶのだ。", "その数字は、3.14159…と、終わらずに続くのだ。"]),
 ("∞", "むげんだい", ["14こめは、むげんだい。", "どこまでも終わらない、という意味なのだ。", "1655年に、ジョン・ウォリスが使ったのが始まりと言われているのだ。", "数をいくら大きくしても、むげんだいには届かないのだ。"]),
 ("∫", "インテグラル", ["15こめは、インテグラル。", "曲線の下の広さを、細い長方形に分けて足していくのだ。", "ライプニッツが、合計の S を、縦にのばして作った記号と言われているのだ。", "長方形を細くするほど、本当の広さに近づくのだ。"]),
 ("∇", "ナブラ", ["最後は、ナブラ。", "坂が、いちばん急に上る向きを表すのだ。", "玉は、その反対の向きへ転がっていくのだ。", "山を登るなら、ナブラの向きに進むのが、いちばんの近道なのだ。"]),
]
READ = {"362万8800通り": "さんびゃくろくじゅうにまんはっせんはっぴゃくとおり", "5050": "ごせんごじゅう", "1.414": "いってんよんいちよん", "3.14159": "さんてんいちよんいちごーきゅー", "50パーセント": "ごじゅっパーセント", "100パーセント": "ひゃくパーセント", "1557年": "せんごひゃくごじゅうななねん", "1655年": "せんろっぴゃくごじゅうごねん", "3.14倍": "さんてんいちよんばい", "25パーセント": "にじゅうごパーセント", "1辺": "いっぺん",
        "10こめ": "じゅっこめ", "11こめ": "じゅういっこめ", "12こめ": "じゅうにこめ", "13こめ": "じゅうさんこめ", "14こめ": "じゅうよんこめ", "15こめ": "じゅうごこめ", "デルタ x": "デルタエックス",
        "16個": "じゅうろっこ", "3色": "さんしょく", "6通り": "ろくとおり", "100個": "ひゃっこ", "12個": "じゅうにこ", "4個": "よんこ", "5個": "ごこ", "3個": "さんこ", "2個": "にこ", "25個": "にじゅうごこ"}
def script():
    sc = [("say", "数学の記号を、やさしい順に16個、紹介するのだ。"), ("say", "記号の意味は、玉の動きで見せるのだ。"), ("wait", .6)]
    for i, (s, nm, lines) in enumerate(SYM):
        sc += [("mark", f"s{i}"), ("say", lines[0]), ("mark", f"d{i}")]
        for ln in lines[1:]: sc.append(("say", ln))
        sc += [("until", f"d{i}", 17.5), ("wait", 1.2)]
    sc += [("mark", "out"), ("say", "16個の記号、ぜんぶ見たのだ。"), ("say", "数学の記号は、長い話を短く書くための、合言葉なのだ。"), ("wait", .5), ("mark", "fin"), ("until", "fin", 8 * CH * 5 + 2), ("mark", "end")]
    return sc
TL = L.timeline(script(), READ); M = TL["marks"]; DUR = M["end"] + .5; TL["dur"] = DUR
ST = [M[f"s{i}"] for i in range(len(SYM))] + [M["out"]]

# ---------- 音：記号が2つ進むごとに、カノンの声が1つ加わる ----------
LAYERS = [set(), set(), {"L1"}, {"L1", "L2"}, {"L1", "L2", "L3"}, {"L2", "L3", "L4"}, {"L3", "L4", "L1"}, {"L4", "L1", "L2"}]
def build_events():
    t0 = .3; n = int((M["fin"] - t0) / (8 * CH)) + 1; sets = []; chord = []
    for c in range(n):
        tc = t0 + c * 8 * CH; i = sum(1 for x in ST[:-1] if x <= tc) - 1
        sets.append(LAYERS[min(len(LAYERS) - 1, max(0, i) // 2)] if i >= 0 else set())
    ev = [e for e in L.canon_events(t0, n, CH, sets, chord=True) if not (e[3] == 9 and e[0] < ST[2])]   # 和音は3つめの記号から
    tf = t0 + n * 8 * CH
    ev += L.canon_events(tf, 5, CH, [{"L1", "L2", "L3"}, {"L2", "L3", "L4"}, {"L3", "L4", "L1"}, {"L4", "L1", "L2"}, {"L1"}], chord=True)
    ev.append((tf + 40 * CH, 50, 3, 0, "nylon", .55)); ev += [(tf + 40 * CH + .05 * j, m, 3, 9, "nylon", .3) for j, m in enumerate((62, 66, 69, 74))]
    return sorted(ev), tf
EV, TF = build_events()
DUR = max(DUR, TF + 40 * CH + 4); TL["dur"] = DUR

# ---------- 絵 ----------
BG = L.background(top=(22, 25, 34), bot=(10, 11, 16), glow_xy=(W * .64, H * .46), glow=(30, 34, 44))
COLS = [(246, 190, 120), (128, 196, 236), (176, 214, 150), (236, 150, 176), (240, 214, 132), (170, 156, 230), (124, 206, 194)]
GX, GY = 1290, 500                                   # 図のまん中
def ball(img, x, y, c, r=22, a=1.0):
    if a <= 0: return
    if a >= .99: L.ball(img, x, y, r, c)
    else:
        ov = img.copy(); L.ball(ov, x, y, r, c); img[:] = cv2.addWeighted(ov, a, img, 1 - a, 0)
def row(n, cx, cy, gap=54): return [(cx + (i - (n - 1) / 2) * gap, cy) for i in range(n)]
def lerp(p, q, u): return (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u)
def eq(img, s, a, y=860): L.text(img, s, GX, y, 64, (250, 244, 228), kind="m", alpha=a)

def scene(img, i, s):
    """s：図が動き出してからの秒"""
    E = L.ease
    if i == 0:
        A = row(3, GX - 260, GY); B = row(2, GX + 260, GY); T = row(5, GX, GY)
        for k in range(3): ball(img, *lerp(A[k], T[k], E((s - 2) / 1.2)), COLS[0])
        for k in range(2): ball(img, *lerp(B[k], T[3 + k], E((s - 2) / 1.2)), COLS[1])
        eq(img, "3 + 2 = 5", E((s - 3.5) / 1))
    elif i == 1:
        T = row(5, GX, GY)
        for k in range(5):
            if k < 3: ball(img, *T[k], COLS[2])
            else:
                u = E((s - 2) / 1.5); ball(img, T[k][0] + 420 * u, T[k][1] + 60 * u * u, COLS[3], a=1 - max(0, (s - 3) / 1))
        eq(img, "5 − 2 = 3", E((s - 3.5) / 1))
    elif i == 2:
        for r in range(3):
            a = E((s - .5 - r * 1.0) / .6)
            for k, p in enumerate(row(4, GX, GY - 120 + r * 120, 70)): ball(img, p[0] - 200 * (1 - a), p[1], COLS[r % 7], a=a)
        eq(img, "3 × 4 = 12", E((s - 4) / 1))
    elif i == 3:
        start = [(GX + (k % 6 - 2.5) * 62, GY - 40 + (k // 6) * 62) for k in range(12)]
        u = E((s - 1.5) / 1.4)
        for k in range(12):
            g = k % 3; j = k // 3; tgt = (GX + (g - 1) * 300 + (j % 2 - .5) * 60, GY - 30 + (j // 2) * 60)
            ball(img, *lerp(start[k], tgt, u), COLS[g + 3])
        if s > 3:
            for g in range(3): cv2.ellipse(img, (int(GX + (g - 1) * 300), GY), (95, 95), 0, 0, 360, (90, 96, 120), 2, cv2.LINE_AA)
        eq(img, "12 ÷ 3 = 4", E((s - 3.5) / 1))
    elif i in (4, 5):                              # てんびん
        left = 5 if i == 4 else 4; right = 5; tilt = 0.0 if i == 4 else .12 * E((s - 2) / 1.2)
        cx, cy = GX, GY + 140
        cv2.fillPoly(img, [np.array([(cx, cy - 6), (cx - 40, cy + 70), (cx + 40, cy + 70)], np.int32)], (150, 112, 74), cv2.LINE_AA)
        dx, dy = 340 * math.cos(tilt), 340 * math.sin(tilt)
        cv2.line(img, (int(cx - dx), int(cy + dy)), (int(cx + dx), int(cy - dy)), (190, 150, 104), 10, cv2.LINE_AA)
        for side, n, c in ((-1, left, COLS[1]), (1, right, COLS[0])):
            bx = cx + side * dx; by = cy - side * dy
            for k in range(n):
                if side < 0 and i == 4: c = COLS[1] if k < 2 else COLS[2]
                a = E((s - .3 - k * .15 - (side > 0) * .8) / .4); px = bx + ((k % 3) - 1) * 46; py = by - 28 - (k // 3) * 44
                ball(img, px, py - 80 * (1 - a), c, 21, a)
        eq(img, "2 + 3 = 5" if i == 4 else "4 ≠ 5", E((s - 2.5) / 1))
    elif i == 6:
        for n, cx, c in ((3, GX - 300, COLS[2]), (7, GX + 260, COLS[5])):
            for k in range(n): ball(img, cx + (k % 2) * 48 - 24 * (n > 1), GY + 160 - (k // 2) * 46, c, 21, E((s - .3 - k * .1) / .4))
        L.text(img, "<", GX - 20, GY + 70, 220, (250, 230, 170), kind="m", alpha=E((s - 1.8) / .8))
        eq(img, "3 < 7", E((s - 2.5) / 1))
    elif i == 7:
        for k in range(100):
            r, c = k // 10, k % 10; on = k < 25 and s > 1.5 + k * .06
            ball(img, GX - 270 + c * 60, GY - 300 + r * 60, COLS[3] if on else (88, 92, 110), 22, E((s - k * .015) / .3))
        eq(img, "25 / 100 = 25%", E((s - 3.5) / 1), y=920)
    elif i == 8:
        for k in range(16):
            r, c = k // 4, k % 4; a = E((s - .3 - k * .1) / .3); side = (r == 3 or c == 0) and s > 3
            ball(img, GX - 105 + c * 70, GY - 150 + r * 70, COLS[4] if side else COLS[6], 26, a)
        if s > 3: L.text(img, "4", GX - 180, GY - 45, 56, (250, 224, 150), alpha=E((s - 3) / .6)); L.text(img, "4", GX, GY + 170, 56, (250, 224, 150), alpha=E((s - 3) / .6))
        eq(img, "√16 = 4", E((s - 4) / 1), y=880)
    elif i == 9:
        perms = [(0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)]
        for r, pm in enumerate(perms):
            a = E((s - .6 - r * .55) / .4)
            for k, c in enumerate(pm): ball(img, GX - 70 + k * 70 + 300 * (1 - a), GY - 260 + r * 78, COLS[c * 2], 24, a)
        eq(img, "3! = 3 × 2 × 1 = 6", E((s - 4.2) / 1), y=920)
    elif i == 10:
        x1, x2 = GX - 320, GX + 260; u = L.smooth((s - 1.5) / 2.2); x = x1 + (x2 - x1) * u
        cv2.line(img, (GX - 520, GY + 60), (GX + 520, GY + 60), (90, 96, 120), 3, cv2.LINE_AA)
        if s > 1.5: ball(img, x1, GY + 26, (90, 92, 108), 30, .6)
        ball(img, x, GY + 26, COLS[1], 30)
        if s > 3.9:
            a = E((s - 3.9) / .8); cv2.arrowedLine(img, (x1, GY - 60), (int(x1 + (x2 - x1) * a), GY - 60), (250, 220, 150), 4, cv2.LINE_AA, tipLength=.04)
            L.text(img, "Δx", (x1 + x2) / 2, GY - 120, 60, (250, 220, 150), kind="m", alpha=a)
    elif i == 11:
        n = int(np.clip((s - .3) / .35 + 1, 0, 11)) - 1
        for c in range(max(0, n)):
            for r in range(c + 1): ball(img, GX - 300 + c * 62, GY + 230 - r * 50, COLS[c % 7], 20)
        if s > 4.2: eq(img, "1 + 2 + … + 10 = 55", E((s - 4.2) / 1), y=920)
    elif i == 12:
        R0 = 110; u = L.smooth((s - 1) / 3.5); cx = GX - 520 + 2 * math.pi * R0 * u; cy = GY + 60
        cv2.line(img, (GX - 560, int(cy + R0)), (GX + 560, int(cy + R0)), (90, 96, 120), 3, cv2.LINE_AA)
        cv2.line(img, (GX - 520, int(cy + R0)), (int(cx), int(cy + R0)), (250, 210, 140), 7, cv2.LINE_AA)
        cv2.circle(img, (int(cx), int(cy)), R0, (130, 196, 236), 4, cv2.LINE_AA)
        a = -u * 2 * math.pi + math.pi / 2; ball(img, cx + R0 * math.cos(a), cy + R0 * math.sin(a), COLS[3], 14)
        cv2.line(img, (int(cx), int(cy - R0)), (int(cx), int(cy + R0)), (130, 196, 236), 2, cv2.LINE_AA)
        if s > 4.6:
            for k in range(4): x = GX - 520 + 2 * R0 * k; cv2.line(img, (int(x), int(cy + R0 + 16)), (int(x), int(cy + R0 + 34)), (200, 204, 220), 2, cv2.LINE_AA)
            eq(img, "π ≒ 3.14159…", E((s - 4.6) / 1), y=860)
    elif i == 13:
        for k in range(22):
            ph = (s * .22 + k / 22) * 2 * math.pi; x = GX + 380 * math.sin(ph) / (1 + math.cos(ph) ** 2); y = GY + 380 * math.sin(ph) * math.cos(ph) / (1 + math.cos(ph) ** 2)
            ball(img, x, y, COLS[k % 7], 17, E((s - k * .08) / .4))
    elif i == 14:
        x0, x1, yb = GX - 460, GX + 460, GY + 260
        def f(x): return yb - 160 - 160 * math.sin((x - x0) / (x1 - x0) * math.pi * 1.2) * .8 - 60 * ((x - x0) / (x1 - x0))
        n = [4, 8, 16, 32, 64][min(4, max(0, int((s - 1) / 1.6)))] if s > 1 else 0
        for k in range(n):
            a = x0 + (x1 - x0) * k / n; b = x0 + (x1 - x0) * (k + 1) / n; c = COLS[k * 7 // max(1, n)]
            cv2.rectangle(img, (int(a) + 1, int(f((a + b) / 2))), (int(b) - 1, yb), tuple(int(v * .8) for v in c), -1, cv2.LINE_AA)
        xs = np.linspace(x0, x1, 300); pts = (np.stack([xs, [f(x) for x in xs]], 1) * 16).astype(np.int32)
        cv2.polylines(img, [pts], False, (250, 240, 216), 4, cv2.LINE_AA, 4); cv2.line(img, (x0 - 20, yb), (x1 + 20, yb), (120, 124, 140), 2, cv2.LINE_AA)
    elif i == 15:
        GXc, GYc = GX, GY + 20
        def hgt(x, y): return -1.2 * math.exp(-((x - .35) ** 2 + (y + .2) ** 2) / .18) - .9 * math.exp(-((x + .45) ** 2 + (y - .25) ** 2) / .12) + .35 * (x * x + y * y)
        if not hasattr(scene, "_cont"):
            yy, xx = np.mgrid[-1:1:420j, -1.25:1.25:520j]; Z = -1.2 * np.exp(-((xx - .35) ** 2 + (yy + .2) ** 2) / .18) - .9 * np.exp(-((xx + .45) ** 2 + (yy - .25) ** 2) / .12) + .35 * (xx ** 2 + yy ** 2)
            lev = ((Z - Z.min()) / (Z.max() - Z.min()) * 12); band = (np.abs(lev - np.round(lev)) < .06).astype(np.float32)
            scene._cont = (cv2.GaussianBlur(band, (0, 0), .8), (Z - Z.min()) / (Z.max() - Z.min()))
        band, zn = scene._cont; x0, y0 = GXc - 260 * 1.25 / 1, GYc - 260 * 1.0
        reg = img[int(y0):int(y0) + 420, int(x0):int(x0) + 520].astype(np.float32)
        tint = np.stack([50 + 90 * zn, 60 + 70 * zn, 90 + 30 * zn], -1)
        reg = reg * .55 + tint * .45 + band[..., None] * 70; img[int(y0):int(y0) + 420, int(x0):int(x0) + 520] = np.clip(reg, 0, 255).astype(np.uint8)
        def P2S(x, y): return x0 + (x + 1.25) / 2.5 * 520, y0 + (y + 1) / 2 * 420
        rng = np.random.default_rng(5)
        for k in range(14):
            x, y = rng.uniform(-.9, .9), rng.uniform(-.8, .8); T_ = max(0, s - 1.5)
            for _ in range(int(T_ * 24)):
                e = 1e-3; gx = (hgt(x + e, y) - hgt(x - e, y)) / (2 * e); gy = (hgt(x, y + e) - hgt(x, y - e)) / (2 * e); x -= .004 * gx; y -= .004 * gy; x = min(1.2, max(-1.2, x)); y = min(.95, max(-.95, y))
            ball(img, *P2S(x, y), COLS[k % 7], 9)

def progress(img, i, t):
    for k, (s, nm, _) in enumerate(SYM):
        x = 470 + k * 82; on = k == i; done = k < i
        L.text(img, s, x, 64, 40 if on else 30, (250, 226, 160) if on else ((176, 172, 160) if done else (82, 84, 98)), kind="m")
    cv2.line(img, (440, 104), (440 + 82 * 16, 104), (50, 52, 64), 2, cv2.LINE_AA)

def frame(fi):
    t = fi / FPS; img = BG.copy()
    i = sum(1 for x in ST[:-1] if x <= t) - 1
    if t < ST[0]:
        L.text(img, "数学の記号", W / 2, H / 2 - 70, 110, (250, 244, 228), alpha=L.ease(t / 1))
        L.text(img, "+  −  ×  ÷  …  ∫  ∇", W / 2, H / 2 + 70, 56, (170, 176, 196), kind="m", alpha=L.ease((t - .5) / 1))
    elif t < M["out"]:
        u = t - ST[i]; a = L.ease(u / .5) * (1 - L.ease((t - ST[i + 1] + .45) / .45))
        progress(img, i, t)
        L.text(img, f"No.{i + 1}", 300, 230, 40, (160, 166, 186), alpha=a)
        L.text(img, SYM[i][0], 300, 470, 300, (250, 240, 216), kind="m", alpha=a)
        L.text(img, SYM[i][1], 300, 720, 60, (250, 226, 160), alpha=a)
        if t >= M[f"d{i}"]:
            sub = BG.copy(); scene(sub, i, t - M[f"d{i}"]); img = img.copy()
            reg = slice(150, 1000), slice(620, 1920); img[reg] = (img[reg].astype(np.float32) * (1 - a) + sub[reg].astype(np.float32) * a).astype(np.uint8)
    else:
        u = t - M["out"]
        for k, (s, nm, _) in enumerate(SYM):
            x = 260 + (k % 8) * 200; y = 320 + (k // 8) * 280; a = L.ease((u - k * .12) / .5)
            on = any(st <= t <= st + d and v != 0 and v != 9 for st, m, d, v, ins, vel in EV[-200:]) and (int(t / (CH / 2)) % 16 == k)
            L.text(img, s, x, y, 120, (250, 226, 160) if on else (240, 236, 224), kind="m", alpha=a)
            L.text(img, nm, x, y + 100, 30, (170, 176, 196), alpha=a)
    L.caption(img, L.caption_at(TL, t), y=H - 50)
    return img

def build_audio(path):
    mx = P.Mix(DUR + 2); L.add_events(mx, EV, gain=.9); music = L.mix_to_array(mx)
    L.finish_audio(TL, music, path, duck=.5)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "info"
    print("長さ", round(DUR, 1), "秒")
    if mode == "stills":
        secs = [float(x) for x in sys.argv[2:]] or [M[f"d{i}"] + 5.5 for i in range(16)] + [M["out"] + 6]
        print(L.stills(frame, sorted(secs), f"{L.BD}/kigou"))
    if mode == "all":
        wav = f"{L.BD}/kigou.wav"; build_audio(wav); out = os.path.join(L.ROOT, "output/long_kigou.mp4"); L.encode(int(DUR * FPS), frame, wav, out); print(out)
