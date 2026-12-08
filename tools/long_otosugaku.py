# long_otosugaku.py — 長尺 Y「音の数学、レベル1からレベル10まで」（横長 1920x1080・24fps・約10分）
#   元のしくみ（docs/trend/backlog.md の Y）：1つのお題を9〜10段に分け、やさしい順に話す。aEGc3vsUkTE（83.3万回／15日、登録1,860人、13.5分）
#   うちのお題：音の数学。ふるえ → 回数 → 2倍（オクターブ）→ 3:2（5度）→ 4:5:6（和音）→ 倍音 → 5度12回のずれ → 平均律 → 低音が動く（カノン進行）→ 追いかけっこ（カノン）
#   最後に、パッヘルベルのカノンを本物の重なり（2小節おくれで同じ旋律）で通して弾く
#   数字（すべて定義から計算できるもの）：A4＝440Hz（国際的な基準の高さ）。オクターブ 2:1、5度 3:2、長三和音 4:5:6。(3/2)^12 / 2^7 ＝ 531441/524288 ≒ 1.0136（ピタゴラスのコンマ、約23.5セント）。
#     平均律の半音 2^(1/12) ≒ 1.0595、平均律の5度 2^(7/12) ≒ 1.4983。カノンの3つの声は2小節ずつおくれて入る（docs/long/canon-kaisetsu.md で確かめた事実）
#   python3 tools/long_otosugaku.py [stills|all]  → output/long_otosugaku.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import longkit as L
import pleasant as P

W, H, FPS, SR = L.W, L.H, L.FPS, L.SR
LEVELS = ["音は、ふるえ", "高さは、ふるえる回数", "2倍は、同じ音", "3対2は、5度", "4対5対6は、和音", "1本の弦に、和音", "5度を12回", "12に等分する", "低音が動く", "追いかけっこ"]
CH = 1.5                                            # カノンの和音1つの長さ
READ = {"220回": "にひゃくにじゅっかい", "440回": "よんひゃくよんじゅっかい", "880回": "はっぴゃくはちじゅっかい", "2倍": "にばい", "3対2": "さんたいに", "4対5対6": "よんたいごたいろく",
        "1.4パーセント": "いってんよんパーセント", "1.0595": "いってんれいごーきゅーごー", "1.498": "いってんよんきゅーはち", "1.5": "いってんご", "5度": "ごど", "12等分": "じゅうにとうぶん",
        "12乗根": "じゅうにじょうこん", "2小節": "にしょうせつ", "300年": "さんびゃくねん", "4番め": "よんばんめ", "5番め": "ごばんめ", "6番め": "ろくばんめ", "1本": "いっぽん", "3人め": "さんにんめ", "2人め": "ふたりめ", "1人め": "ひとりめ"}
SCRIPT = [
 ("say", "音の数学を、レベル1から順番に話していくのだ。"), ("say", "最後は、ある有名な曲のしくみまで行くのだ。"), ("wait", .5),
 ("mark", "L1"), ("say", "レベル1。音は、ふるえなのだ。"), ("say", "弦をはじくと、弦が行ったり来たりする。"), ("mark", "d1"), ("wait", 2.5),
 ("say", "そのふるえが空気を押して、耳まで届くのだ。"), ("wait", 1.5),
 ("mark", "L2"), ("say", "レベル2。音の高さは、1秒に何回ふるえるかで決まるのだ。"), ("say", "この音は、1秒に220回。"), ("mark", "d2a"), ("wait", 1.8),
 ("say", "これは440回。"), ("mark", "d2b"), ("wait", 1.8), ("say", "これは880回なのだ。"), ("mark", "d2c"), ("wait", 1.8), ("say", "回数が多いほど、高い音になるのだ。"), ("wait", 1),
 ("mark", "L3"), ("say", "レベル3。今の3つの音は、名前がどれもラなのだ。"), ("say", "回数がちょうど2倍になると、高さはちがうのに、同じ音に聞こえる。"),
 ("say", "これがオクターブなのだ。"), ("mark", "d3"), ("wait", 2.5), ("say", "2つの波を重ねると、片方の2回に1回、山がぴったりそろうのだ。"), ("wait", 1.5),
 ("mark", "L4"), ("say", "レベル4。次にきれいに重なるのは、3対2なのだ。"), ("say", "片方が3回ふるえる間に、もう片方が2回。"), ("say", "この2つの音の間を、5度というのだ。"), ("mark", "d4"), ("wait", 2.5),
 ("say", "2つのふるえを、横と縦に分けて描くと、こんな形になるのだ。"), ("wait", 3), ("say", "比がかんたんな整数ほど、形はすっきりして、音もにごらないのだ。"), ("wait", 1.5),
 ("mark", "L5"), ("say", "レベル5。3つの音を重ねたものが、和音なのだ。"), ("say", "ふるえる回数が、4対5対6になるように重ねると、明るい和音になるのだ。"), ("mark", "d5"), ("wait", 3),
 ("say", "4回、5回、6回。3つの波は、ときどき全部そろうのだ。"), ("wait", 1.5),
 ("mark", "L6"), ("say", "レベル6。実は、1本の弦は、1つの高さだけでふるえているわけではないのだ。"), ("say", "全体でふるえながら、半分ずつ、3分の1ずつにも分かれてふるえている。"),
 ("say", "これを倍音というのだ。下から順に鳴らしてみるのだ。"), ("mark", "d6"), ("wait", 6.5),
 ("say", "4番め、5番め、6番めを見るのだ。"), ("mark", "d6b"), ("say", "4対5対6。さっきの和音が、1本の弦の中に、もう入っていたのだ。"), ("wait", 2),
 ("mark", "L7"), ("say", "レベル7。5度を、12回重ねてみるのだ。"), ("mark", "d7"), ("wait", 8.5),
 ("say", "12回で、ほとんど元の音にもどってくる。でも、ぴったりではないのだ。"), ("mark", "d7b"),
 ("say", "2分の3を12回かけると、7オクターブより、およそ1.4パーセント高くなる。"), ("say", "このずれを、ピタゴラスのコンマというのだ。"), ("wait", 1.5),
 ("mark", "L8"), ("say", "レベル8。そこで今のピアノは、オクターブを12等分しているのだ。"), ("say", "となりの音との比は、2の12乗根。およそ1.0595なのだ。"), ("mark", "d8"), ("wait", 7),
 ("say", "そのかわり、5度は1.5ではなく1.498。"), ("say", "ほんの少しずつずらして、どの音から始めても、同じように弾けるようにしたのだ。"), ("wait", 1.5),
 ("mark", "L9"), ("say", "レベル9。和音は、つぎつぎに移り変わるのだ。"), ("say", "いちばん下の音、低音が動くと、上の和音も変わる。"), ("mark", "d9"),
 ("say", "この8つの和音の並びは、300年以上前の曲から来ているのだ。"), ("say", "低音は、レ、ラ、シ、ファのシャープ、ソ、レ、ソ、ラ。"), ("say", "この8つを、ずっとくり返すだけなのだ。"), ("until", "d9", 8 * CH * 2 + .5),
 ("mark", "L10"), ("say", "レベル10。低音が同じ8つをくり返すから、上には同じ旋律を、少しおくらせて重ねられるのだ。"),
 ("say", "1人めが歌い始めて、2小節おくれて2人め。"), ("say", "さらに2小節おくれて、3人め。"), ("mark", "d10"), ("say", "1人めの旋律を、2人めが追いかけていくのだ。"), ("until", "d10", 8 * CH * 3 + .3),
 ("say", "これが、追いかけっこの曲、カノンなのだ。"), ("wait", .5),
 ("mark", "OUT"), ("say", "音はふるえ。高さは回数。きれいな重なりは、かんたんな整数の比。"), ("say", "最後に、パッヘルベルのカノンを、まとめて聞いてほしいのだ。"), ("wait", .6),
 ("mark", "fin"), ("until", "fin", 8 * CH * 9 + 3), ("mark", "end"),
]
TL = L.timeline(SCRIPT, READ); M = TL["marks"]; DUR = M["end"] + .5; TL["dur"] = DUR
LV_T = [M[f"L{k}"] for k in range(1, 11)] + [M["OUT"]]

# ---------- 音（実演） ----------
FIN_SETS = [{"L1"}, {"L1", "L2"}, {"L1", "L2", "L3"}, {"L2", "L3", "L4"}, {"L3", "L4", "L1"}, {"L4", "L1", "L2"}, {"L1", "L2", "L3"}, {"L2", "L3"}, {"L1"}]
def demo_events():
    ev = []
    def n(t, m, d=1.6, v=5, ins="nylon", vel=.6): ev.append((t, m, d, v, ins, vel))
    for k in range(3): n(M["d1"] + k * .8, 57, 1.5, 5, "nylon", .65)
    n(M["d2a"], 57); n(M["d2b"], 69); n(M["d2c"], 81, ins="vibes")
    n(M["d3"], 50, 2.4); n(M["d3"] + 1.0, 62, 2.4, 6); n(M["d3"] + 1.0, 50, 2.4)
    n(M["d4"], 50, 2.4); n(M["d4"] + 1.0, 57, 2.4, 6); n(M["d4"] + 1.0, 50, 2.4); n(M["d4"] + 6.5, 50, 2.4); n(M["d4"] + 6.5, 57, 2.4, 6)
    for j, m in enumerate((62, 66, 69)): n(M["d5"] + j * .6, m, 2.6, 5 + j, "vibes", .55)
    for j, m in enumerate((62, 66, 69)): n(M["d5"] + 2.4 + .03 * j, m, 2.6, 5 + j, "vibes", .5)
    for j, m in enumerate(HARM_M): n(M["d6"] + j * .75, m, 1.2, 5, "harp_s", .6)
    for j in (3, 4, 5): n(M["d6b"] + .4 + .03 * j, HARM_M[j], 2.2, 5, "harp_s", .55)
    for j in range(13): n(M["d7"] + .2 + j * .62, 62 + FIFTH_PC[j % 12] if j < 12 else 74, .8, 5, "vibes", .55)
    for j in range(13): n(M["d8"] + .2 + j * .45, 62 + j, .6, 5, "marimba_s", .55)
    ev += L.canon_events(M["d9"], 2, CH, [set()], chord=True)
    ev += L.canon_events(M["d10"], 3, CH, [{"L1"}, {"L1", "L2"}, {"L1", "L2", "L3"}], chord=False)
    ev += L.canon_events(M["fin"], 9, CH, FIN_SETS, chord=True)
    ev.append((M["fin"] + 72 * CH, 50, 3, 0, "nylon", .55)); ev += [(M["fin"] + 72 * CH + .05 * j, m, 3, 9, "nylon", .3) for j, m in enumerate((62, 66, 69, 74))]
    return sorted(ev)
HARM_M = [38, 50, 57, 62, 66, 69, 72, 74]                      # D2 の倍音 1〜8（7番めは平均律より少し低いが、いちばん近い C で鳴らす）
FIFTH_PC = [(7 * j) % 12 for j in range(12)]
EV = demo_events()

# ---------- 絵 ----------
BG = L.background(top=(24, 26, 36), bot=(11, 12, 18), glow_xy=(W * .58, H * .45), glow=(30, 32, 42))
VC = {0: (120, 214, 196), 9: (150, 156, 176), 1: (110, 170, 255), 2: (255, 128, 116), 3: (130, 226, 130), 4: (255, 186, 96), 5: (246, 214, 140), 6: (130, 200, 255), 7: (255, 150, 170)}
CX, CY = 1140, 520                                   # 絵のまん中
def ladder(img, t):
    k = sum(1 for x in LV_T[:10] if x <= t) - 1
    for i in range(10):
        y = 140 + i * 78; on = i == k; done = i < k
        col = (250, 226, 160) if on else ((176, 172, 160) if done else (96, 98, 112))
        cv2.circle(img, (86, y), 11 if on else 7, col, -1, cv2.LINE_AA)
        if i < 9: cv2.line(img, (86, y + 14), (86, y + 64), (70, 72, 86), 2, cv2.LINE_AA)
        L.text(img, f"{i + 1}", 122, y, 30 if on else 24, col, anchor="lm")
        L.text(img, LEVELS[i], 166, y, 26 if on else 22, col, anchor="lm", kind="b" if on else "r")
    return k
def title(img, k, u):
    a = L.ease(u / .6)
    L.text(img, f"LEVEL {k + 1}", CX, 92, 34, (170, 176, 196), alpha=a)
    L.text(img, LEVELS[k], CX, 150, 58, (250, 244, 228), alpha=a)

def wave(img, x0, x1, y, amp, cyc, ph, col, th=3, env=None):
    xs = np.linspace(x0, x1, 600); u = (xs - x0) / (x1 - x0); e = np.ones_like(u) if env is None else env(u)
    ys = y - amp * e * np.sin(2 * np.pi * cyc * u + ph); pts = (np.stack([xs, ys], 1) * 16).astype(np.int32)
    cv2.polylines(img, [pts], False, tuple(int(c * .35) for c in col), th + 6, cv2.LINE_AA, 4)
    cv2.polylines(img, [pts], False, col, th, cv2.LINE_AA, 4)

def note_hit(t, t0, dur=1.2):
    """t0 に鳴った音の明るさ（0〜1）"""
    d = t - t0; return 0.0 if d < 0 else math.exp(-d / dur * 2.5)

def scene(img, k, t):
    u = t - LV_T[k]
    if k == 0:                                    # 弦がふるえ、空気の波が右へ
        x0, x1, y = 560, 1160, CY
        a = sum(note_hit(t, M["d1"] + j * .8, 2.0) for j in range(3)) + .35
        wave(img, x0, x1, y, 90 * min(1.2, a) * math.cos(2 * math.pi * 3 * t), .5, 0, (246, 214, 140), 4)
        for px in (x0, x1): L.ball(img, px, y, 12, (180, 140, 100))
        for j in range(24):                        # 空気のつぶ（押されて、こんで、すく）
            for i in range(9):
                bx = 1240 + j * 24; by = CY - 160 + i * 40; dx = 10 * min(1, a) * math.sin(2 * math.pi * (1.2 * t - j / 8))
                cv2.circle(img, (int(bx + dx), by), 5, (120, 150, 190), -1, cv2.LINE_AA)
    elif k == 1:                                   # 220・440・880
        for j, (lab, cyc, key) in enumerate((("220 回/秒", 3, "d2a"), ("440 回/秒", 6, "d2b"), ("880 回/秒", 12, "d2c"))):
            y = 330 + j * 190; on = note_hit(t, M[key], 2.5); a = .35 + .65 * on if t >= M[key] else .15
            wave(img, 600, 1640, y, 60 * a, cyc, -2 * np.pi * t * .5 * (j + 1), (246, 214, 140) if on > .1 else (150, 150, 168), 3)
            L.text(img, lab, 1680, y, 32, (240, 230, 210) if t >= M[key] else (110, 110, 124), anchor="lm")
    elif k == 2:                                   # 1:2 を重ねる
        on = t >= M["d3"] + 1
        wave(img, 520, 1760, 420, 110, 4, 0, VC[5], 3);
        if t >= M["d3"] + 1: wave(img, 520, 1760, 420, 110 * L.ease((t - M["d3"] - 1) / .8), 8, 0, VC[6], 3)
        if on:
            for j in range(5):
                x = 520 + (1240 / 4) * j + 1240 / 16; L.glow(img, x, 420 - 110, 18, (255, 240, 190), .8 * L.ease((t - M["d3"] - 1.5) / 1))
        L.text(img, "1 : 2", CX, 720, 80, (250, 240, 216), alpha=L.ease(u / 1.5))
    elif k == 3:                                   # 3:2 のリサジュー
        s = max(0.0, t - M["d4"] - 1); n = int(min(1, s / 6) * 1600)
        th = np.linspace(0, 2 * np.pi * min(1, s / 6), max(2, n)); x = CX + 300 * np.sin(3 * th); y = CY - 30 + 300 * np.sin(2 * th + np.pi / 4)
        if n > 2:
            pts = (np.stack([x, y], 1) * 16).astype(np.int32); cv2.polylines(img, [pts], False, (90, 120, 170), 8, cv2.LINE_AA, 4); cv2.polylines(img, [pts], False, (200, 220, 255), 3, cv2.LINE_AA, 4)
            L.glow(img, x[-1], y[-1], 16, (255, 240, 200), 1.0)
        L.text(img, "3 : 2", 1660, 860, 64, (250, 240, 216), alpha=L.ease(u / 1.5))
    elif k == 4:                                   # 4:5:6
        for j, c in enumerate((4, 5, 6)):
            on = t >= M["d5"] + j * .6; wave(img, 520, 1760, 330 + j * 150, 55 * (1 if on else .2), c * 2, 0, VC[5 + j] if on else (90, 90, 104), 3)
            L.text(img, str(c), 470, 330 + j * 150, 46, VC[5 + j], anchor="rm")
        if t > M["d5"] + 3:
            for q in range(3): x = 520 + 1240 * (q / 2); cv2.line(img, (int(x), 260), (int(x), 660), (255, 240, 190), 2, cv2.LINE_AA)
        L.text(img, "4 : 5 : 6", CX, 800, 70, (250, 240, 216), alpha=L.ease(u / 1.5))
    elif k == 5:                                   # 倍音 1〜8
        names = ["レ", "レ", "ラ", "レ", "ファ#", "ラ", "ド", "レ"]
        for j in range(8):
            y = 236 + j * 74; st = M["d6"] + j * .75; on = note_hit(t, st, 2.0); vis = t >= st
            hl = j in (3, 4, 5) and t >= M["d6b"]
            col = VC[5 + j - 3] if hl else ((246, 214, 140) if vis else (80, 82, 96))
            amp = 26 * (0.55 + .45 * on) * (1 if vis else .3)
            wave(img, 560, 1500, y, amp * math.cos(2 * math.pi * (1.5 + j * .3) * t), (j + 1) / 2, 0, col, 2, env=lambda u: np.ones_like(u))
            L.text(img, f"{j + 1}", 520, y, 30, col, anchor="rm"); L.text(img, names[j], 1540, y, 30, col, anchor="lm", alpha=1 if vis else .4)
    elif k == 6:                                   # 5度を12回（らせん）
        c = 0.0; pts = []
        for j in range(13):
            lg = j * math.log2(1.5); a = 2 * math.pi * (lg % 1) - math.pi / 2; r = 230 + 7 * j
            pts.append((CX + r * math.cos(a), CY + 10 + r * math.sin(a)))
        nshow = int(np.clip((t - M["d7"] - .2) / .62 + 1, 0, 13))
        for j in range(12): a = 2 * math.pi * j / 12 - math.pi / 2; cv2.line(img, (CX, CY + 10), (int(CX + 330 * math.cos(a)), int(CY + 10 + 330 * math.sin(a))), (44, 46, 60), 1, cv2.LINE_AA)
        for j in range(1, nshow): cv2.line(img, tuple(int(v) for v in pts[j - 1]), tuple(int(v) for v in pts[j]), (110, 130, 180), 2, cv2.LINE_AA)
        for j in range(nshow): L.ball(img, *pts[j], 13 if j in (0, 12) else 10, (246, 214, 140) if j not in (0, 12) else (255, 150, 140))
        if t > M["d7b"]:
            aa = L.ease((t - M["d7b"]) / 1); a1 = -math.pi / 2; a2 = 2 * math.pi * ((12 * math.log2(1.5)) % 1) - math.pi / 2
            cv2.ellipse(img, (CX, CY + 10), (360, 360), 0, math.degrees(a1), math.degrees(a1) + (math.degrees(a2 - a1) * aa), (255, 150, 140), 6, cv2.LINE_AA)
            L.text(img, "ずれ", CX + 60, CY + 10 - 400, 36, (255, 170, 160), alpha=aa)
            L.text(img, "(3/2)¹² ÷ 2⁷ ≒ 1.0136", CX, 900, 48, (250, 240, 216), kind="m", alpha=L.ease((t - M["d7b"]) / 1))
    elif k == 7:                                   # 12等分
        for j in range(12):
            a = 2 * math.pi * j / 12 - math.pi / 2; on = t >= M["d8"] + .2 + j * .45
            L.ball(img, CX + 280 * math.cos(a), CY - 40 + 280 * math.sin(a), 14, (246, 214, 140) if on else (80, 82, 96))
        cv2.circle(img, (CX, CY - 40), 280, (60, 64, 82), 2, cv2.LINE_AA)
        L.text(img, "2^(1/12) ≒ 1.0595", CX, CY - 40, 46, (250, 240, 216), kind="m", alpha=L.ease(u / 2))
        if t > M["d8"] + 6:
            a = L.ease((t - M["d8"] - 6) / 1.2)
            for j, (lab, v, col) in enumerate((("3/2", 1.5, (246, 214, 140)), ("2^(7/12)", 2 ** (7 / 12), (130, 200, 255)))):
                y = 820 + j * 64; L.text(img, lab, 700, y, 34, col, anchor="rm", kind="m", alpha=a)
                w = int(800 * (v - 1.40) / .12 * a); cv2.rectangle(img, (730, y - 16), (730 + w, y + 16), col, -1, cv2.LINE_AA)
                L.text(img, f"{v:.4f}", 750 + w, y, 30, col, anchor="lm", kind="m", alpha=a)
    else:                                          # レベル9・10・最後：流れる楽譜
        roll(img, t, k)

# 流れる楽譜（時間＝左右、高さ＝上下。今の時刻は x＝PX）
PX = 820; PPS = 150
def roll(img, t, k):
    lo, hi = 36, 90
    def Y(m): return 880 - (m - lo) / (hi - lo) * 660
    for a in range(lo, hi + 1, 12): cv2.line(img, (420, int(Y(a + 2))), (1880, int(Y(a + 2))), (38, 40, 52), 1, cv2.LINE_AA)
    cv2.line(img, (PX, 210), (PX, 890), (90, 96, 120), 2, cv2.LINE_AA)
    for st, m, d, v, ins, vel in EV:
        if st > t + (1880 - PX) / PPS or st + d < t - (PX - 420) / PPS or st < M["d9"] - .5: continue
        x0 = PX + (st - t) * PPS; x1 = PX + (st + d - t) * PPS; y = Y(m); col = VC.get(v, (200, 200, 200))
        on = st <= t <= st + d; a = 1.0 if on else (.55 if st > t else .35)
        x0c, x1c = max(420, x0), min(1880, x1)
        if x1c <= x0c: continue
        cv2.rectangle(img, (int(x0c), int(y - 5)), (int(x1c), int(y + 5)), tuple(int(c * a) for c in col), -1, cv2.LINE_AA)
        if on: L.glow(img, PX, y, 14, col, .9 * (1 - (t - st) / max(d, .3)) + .2); L.ball(img, PX, y, 9, col)
    # 和音の名前（いま鳴っている和音）
    if t >= M["d9"]:
        base = M["d9"] if t < M["d10"] else (M["d10"] if t < M["fin"] else M["fin"])
        ci0 = int(math.floor((t - base) / CH)); names = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
        for c in range(ci0 - 4, ci0 + 9):
            if c < 0: continue
            tc = base + c * CH; x = PX + (tc - t) * PPS + CH * PPS / 2
            if 440 < x < 1860: on = c == ci0; L.text(img, names[c % 8], x, 940, 40 if on else 30, (250, 226, 160) if on else (110, 112, 128))
def frame(fi):
    t = fi / FPS; img = BG.copy()
    if t < LV_T[0]:
        L.text(img, "音の数学", W / 2, H / 2 - 60, 110, (250, 244, 228), alpha=L.ease(t / 1))
        L.text(img, "LEVEL 1 → 10", W / 2, H / 2 + 60, 44, (170, 176, 196), alpha=L.ease((t - .5) / 1))
    elif t < M["OUT"]:
        k = ladder(img, t); title(img, k, t - LV_T[k]); scene(img, k, t)
    else:
        u = t - M["OUT"]; roll(img, t, 10)
        L.text(img, "Pachelbel — Canon in D", CX, 110, 40, (200, 204, 220), alpha=L.ease(u / 2) * (1 if t < M["fin"] + 20 else max(0, 1 - (t - M["fin"] - 20) / 3)))
    L.caption(img, L.caption_at(TL, t), y=H - 50)
    return img

def build_audio(path):
    mx = P.Mix(DUR + 2); L.add_events(mx, EV); music = L.mix_to_array(mx)
    L.finish_audio(TL, music, path, duck=.55)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "info"
    print("長さ", round(DUR, 1), "秒", {k: round(v, 1) for k, v in M.items() if k.startswith("L") or k in ("OUT", "fin")})
    if mode == "stills":
        secs = [float(x) for x in sys.argv[2:]] or [1.5] + [M[f"d{k}"] + 2.5 for k in (1, 3, 4, 5, 7, 8, 9, 10)] + [M["d2c"] + 1, M["d6b"] + 2, M["d7b"] + 2, M["fin"] + 40]
        print(L.stills(frame, sorted(secs), f"{L.BD}/oto"))
    if mode == "all":
        wav = f"{L.BD}/oto.wav"; build_audio(wav); out = os.path.join(L.ROOT, "output/long_otosugaku.mp4"); L.encode(int(DUR * FPS), frame, wav, out); print(out)
