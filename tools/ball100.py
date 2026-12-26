# ball100.py — 「100個のボールが、音楽になるまで。」16:9・60fps・15分（12/27 持ち主の仕様書）
#   決まり：10×10の玉はその場で上下に跳ねるだけ（重力9.81、離陸と着地は同じ高さ）。動きは1個ごとの「着地時刻の並び」だけで決まり、間は必ず放物線
#   音：全部、着地から。板の音の高さは固定（左が低く右が高い、奥へ1音ずつ上がる。ニ長調）。和音にない板はフェルトの消音具が下りていて鳴らない
#   長く空く時は、小さく跳ねて止まり、次の着地の0.94秒前に板が打ち上げる
#   python3 tools/ball100.py check | audio | stills t,t | part a b out
import os, sys, math, subprocess, wave, functools, bisect
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
TAU = 2 * math.pi; V3 = lambda *a: np.array(a, float); BD = "build_ball100"; os.makedirs(BD, exist_ok=True)
G, BT, DUR, FPS = 9.81, .625, 900.0, 60; NF = int(DUR * FPS); W, H = 1920, 1080; CUT = 15.0; END = 897.5
DX, RB = .62, .155; XZ = [(x, z) for z in range(10) for x in range(10)]; ID = {q: i for i, q in enumerate(XZ)}
DEG = [int(2.5 * x) + z for x, z in XZ]; SC = (0, 2, 4, 5, 7, 9, 11); midi = lambda d: 38 + 12 * (d // 7) + SC[d % 7]; MID = [midi(d) for d in DEG]
CH = dict(D=(0, 2, 4), A=(4, 6, 1), Bm=(5, 0, 2), Fm=(2, 4, 6), G=(3, 5, 0), P=(0, 1, 2, 4, 5), S=(0, 1, 2, 3, 4, 5, 6)); CAN = "D A Bm Fm G D G A".split(); LAST = "D A Bm Fm G D A D A Bm Fm G D G A".split()
def chord(t):
    if t < CUT: return CAN[int(t / 2.5) % 8]
    if t < 180: return "P"
    if t < 240: return "S"
    if t < 275: return "D"
    if t < 285: return "DA"[int((t - 275 + 5) / 5) % 2]
    if t < 300: return ("D", "A", "Bm", "G")[int((t - 285) / 1.25) % 4]
    if t < 345: return "P"
    if t < 480: return ("D", "Bm", "G", "A")[int((t - 300) / 5) % 4] if t < 475 else "A"
    if t < 860: return CAN[int((t - 480) / 2.5 + 1e-6) % 8]
    return LAST[int((t - 860) / 2.5 + 1e-6)] if t < END - 1e-6 else "D"
ok = lambda i, t: DEG[i] % 7 in CH[chord(t + 1e-4)]
S = [[] for _ in XZ]; SA = [[] for _ in XZ]      # 本編と、冒頭の完成形（別撮り）
def pat(a, b, sel, P, O=0, g=.5, tgt=None, k="acc"):      # 拍の上に並べる：a〜b 秒、P 拍ごと、O 拍ずらす（O は x,z,時刻の関数でもよい）
    for i, (x, z) in enumerate(XZ):
        if not sel(x, z): continue
        n = math.floor(a / BT / P) - 6
        while n * P * BT < b + 4:
            o = O(x, z, n * P * BT) if callable(O) else O; t = (n * P + o) * BT; n += 1
            if a - 1e-6 <= t < b - 1e-6: (tgt or S)[i].append((t, g, k))
use = {}
def mel(t, d, g=1.0, col=(6, 9), k="mel"):      # 旋律の1音：その高さの板を持つ玉のうち、一番長く休んでいる玉が跳んで鳴らす
    c = [i for i, (x, z) in enumerate(XZ) if DEG[i] == d and col[0] <= x <= col[1]] or [i for i in range(100) if DEG[i] == d]; i = min(c, key=lambda i: use.get(i, -9)); use[i] = t; S[i].append((t, g, k))
def join(i, a, b, P, O, g):      # 板の反発が少しずつ強まり、周期が P に近づいていって拍に乗る
    P_ = P * BT; e = math.ceil((b / BT - O) / P) * P * BT + O * BT; n = max(3, int((b - a) / (P_ * .72))); d = np.linspace(.45, 1, n) * P_; t = e
    for q in d[::-1]:
        S[i].append((t, g, "acc")); t -= q
        if t < a: break
al = lambda x, z: True; rnd = np.random.default_rng(7); rad = lambda x, z: math.hypot(x - 4.5, z - 4.5); ang = lambda x, z: (math.atan2(z - 4.5, x - 4.5) / TAU) % 1; q4 = lambda v: round(v * 4) / 4; ID_ = lambda s: [ID[q] for q in s]; isin = lambda s: (lambda x, z: (x, z) in s)
R_, Bl = (3, 0), (2, 0)
# ---- 0:00 完成形
pat(0, 5, al, 2, lambda x, z, t: (.25 * x + .125 * z) % 2, .5, SA); pat(5, 13.4, lambda x, z: z % 2 == 0, 2, lambda x, z, t: .25 * x + .125 * z, .5, SA); pat(5, 13.4, lambda x, z: z % 2, 2, lambda x, z, t: -.25 * x + .125 * z, .5, SA)
for i in range(100): SA[i] = [q for q in SA[i] if q[0] < 13.7]; SA[i].append((15.05, .5, "acc"))
# ---- 0:15 ばらばら。電源が切れたように1個ずつ止まっていき、赤い玉だけが残る
for i, q in enumerate(XZ):
    p = {R_: .80, Bl: .56, (4, 0): 1.06, (5, 0): .43}.get(q) or rnd.uniform(.40, 1.15); t = 15 + rnd.uniform(0, p); e = {R_: 55, Bl: 58, (4, 0): 57, (5, 0): 58}.get(q) or rnd.uniform(27, 54); j = .03 if q in (R_, Bl, (4, 0), (5, 0)) else .16
    while t < e: S[i].append((t, .5, "acc")); t += p * (1 + rnd.uniform(-j, j))
pat(55, 180, isin([R_]), 1, 0, .62)
# ---- 1:00 リズム
B2, B3, B4 = (4, 1), (5, 0), (6, 1); Q8 = [(3, 2), (5, 2), (3, 4), (6, 3)]
join(ID[B2], 65, 70, 1, .5, .55); pat(70.6, 85, isin([B2]), 1, .5, .55); join(ID[B3], 75, 77.5, .5, .25, .4); pat(78, 85, isin([B3]), .5, .25, .4); join(ID[B4], 80, 82, 1, .25, .45); pat(82.5, 85, isin([B4]), 1, .25, .45)
pat(85, 87.5, isin([B2, B3, B4]), 1, 0, .6); pat(87.5, 95, isin([B2]), 1, .5, .5); pat(87.5, 95, isin([B3]), .5, .25, .38); pat(87.5, 95, isin([B4]), 1, .25, .42)
for n, q in enumerate(Q8): join(ID[q], 90 + n * .8, 94 + n * .3, 1, .25 * n, .4)
pat(95, 120, isin([B2, (3, 2), (3, 4)]), 1, lambda x, z, t: .5 * (z // 2 % 2), .5); pat(97.5, 120, isin([B3, B4, (5, 2), (6, 3)]), .5, lambda x, z, t: .25 * (z % 2), .33); pat(110, 180, isin([(0, 0), (0, 4)]), 2, lambda x, z, t: z / 4, .7)
# ---- 2:00 ちがう周期
pat(120, 180, lambda x, z: x in (1, 2) and z in (2, 5), 2, lambda x, z, t: .5 * (z == 5), .6); pat(120, 180, isin([B2, (3, 2), (3, 4)]), 1, lambda x, z, t: 0, .45); pat(130, 180, isin([B3, B4, (5, 2), (6, 3)]), .5, 0, .30)
pat(150, 180, lambda x, z: x == 7 and z in (0, 2, 4), 2 / 3, 0, .34); pat(155, 170, lambda x, z: x == 8 and z in (0, 3), 1, 0, .34); pat(170, 180, lambda x, z: x in (5, 7) and z in (6, 8), 1, lambda x, z, t: .5 * (z == 8), .32); pat(170, 180, lambda x, z: x in (3, 4) and z in (6, 8), 2, lambda x, z, t: 1.0 * (z == 8), .4)
# ---- 3:00 音の高さ
E8 = BT / 2
for n in range(8): mel(180 + n * BT, (7, 22)[n % 2], .9, (0, 9))
for n in range(8): mel(185 + n * BT, (10, 21)[n % 2], .9, (0, 9))
for n in range(8): mel(190 + n * BT, (14, 16, 18)[n % 3], .9)
for n, d in enumerate((14, 16, 18, 21, 19, 18, 16, 14)): mel(195 + n * BT, d, .9)
def run(t, x, up=True, st=E8, g=.8):
    for n in range(10): S[ID[(x, n if up else 9 - n)]].append((t + n * st, g, "mel"))
run(200, 4); run(203.125, 5); run(205, 6, g=.8); run(206.875, 4); run(210, 6, False); run(212.5, 4, False); run(215, 3); run(217.5, 7, False, g=.6)
for t in (220, 225): run(t, 3, st=BT / 2, g=.75); run(t, 6, False, st=BT / 2, g=.6)
for d in (14, 18, 21, 23): mel(228.75, d, .6)
MO = [(0, 14), (1, 16), (1.5, 18), (2, 21), (3, 19), (4, 17), (5, 19), (5.5, 21), (6, 24), (7, 23), (8, 22), (9, 20), (9.5, 18), (10, 19), (11, 20), (12, 21), (14, 21)]
for b, d in MO: mel(230 + b * BT, d, .9)
pat(230, 240, lambda x, z: (x, z) in ((3, 0), (4, 1), (0, 0), (1, 5)), 2, lambda x, z, t: 1.0 * (x in (4, 1)), .45)
# ---- 4:00 和音（基音、五度、三度 → 三角形）
TD, TA, TB, TG = [(3, 0), (4, 1), (5, 4)], [(4, 1 + 0), (5, 1), (6, 0)], [(5, 0), (5, 2), (6, 1)], [(4, 0), (5, 0), (5, 2)]; TA = [(3, 4), (5, 1), (6, 0)]; TG = [(4, 0), (4, 2), (4, 4)]; TB = [(5, 0), (6, 1), (3, 5)]
pat(240, 255, isin([TD[0]]), 2, 0, .75); pat(245, 255, isin([TD[1]]), 2, 0, .65); pat(250, 255, isin([TD[2]]), 2, 0, .65); pat(255, 257.5, isin(TD), 2, 0, .7)
for n, q in enumerate(TD): pat(257.5, 275, isin([q]), 2, .5 * n, .62)
pat(265, 300, isin([(0, 0)]), 2, 0, .8)
for n, q in enumerate(TA): pat(275, 285, isin([q]), 2, .5 * n, .6)
for n, q in enumerate(TD): pat(280, 285, isin([q]), 2, .5 * n, .6)
for c, T_ in enumerate((TD, TA, TB, TG)):
    for t in np.arange(285 + 1.25 * c, 300, 5):
        for n, q in enumerate(T_): S[ID[q]].append((t + n * E8, .55, "acc"))
pat(285, 300, isin([(1, 2), (0, 5), (1, 1)]), 2, 0, .5)
for r in (290, 295):
    for b, d in ((0, 23), (1, 21), (2, 22), (3, 20), (4, 21), (5, 23), (6, 24), (7, 21)): mel(r + b * BT, d, .85)
# ---- 5:00 波（1列 → 逆向きの列 → 3列）
rmp = lambda t, a, b: max(0, min(1, (t - a) / (b - a)))
pat(301.25, 420, lambda x, z: z == 0, 2, lambda x, z, t: .25 * x * rmp(t, 310, 318), .55); pat(330, 390, lambda x, z: z == 3, 2, lambda x, z, t: -.25 * x, .5); pat(345, 390, lambda x, z: z == 6, 2, lambda x, z, t: .25 * x + .5, .45)
pat(320, 420, isin([(0, 5), (0, 2)]), 2, lambda x, z, t: 0, .55)
# ---- 6:00 重なり
pat(360, 390, lambda x, z: z == 1, 2, lambda x, z, t: .25 * x + rmp(t, 365, 370), .45); pat(380, 390, lambda x, z: z == 8, 1, lambda x, z, t: .125 * x, .35)
pat(390, 400, lambda x, z: (x + z) % 2 == 0, 2, lambda x, z, t: .25 * (x + z), .45); pat(400, 405, lambda x, z: (x + z) % 2 == 0, 2, lambda x, z, t: .25 * (x - z), .45); pat(405, 420, lambda x, z: (x + z) % 4 == 0, 2, lambda x, z, t: .25 * (x + z), .45); pat(405, 420, lambda x, z: (x + z) % 4 == 2, 2, lambda x, z, t: .25 * (x - z), .45)
# ---- 7:00 模様（同心円、螺旋、二重螺旋、放射）
pat(420, 430, al, 2, lambda x, z, t: q4(.35 * rad(x, z)), .45); pat(430, 437, al, 2, lambda x, z, t: -q4(.35 * rad(x, z)), .45); pat(437, 440, al, 2, 0, .6); pat(440, 445, al, 2, lambda x, z, t: q4(.35 * rad(x, z)), .45)
pat(445, 455, al, 2, lambda x, z, t: q4(2 * ang(x, z) + .3 * rad(x, z)), .45); pat(455, 465, lambda x, z: (x + z) % 2 == 0, 2, lambda x, z, t: q4(2 * ang(x, z) + .3 * rad(x, z)), .45); pat(455, 465, lambda x, z: (x + z) % 2, 2, lambda x, z, t: q4(-2 * ang(x, z) + .3 * rad(x, z)), .45)
pat(465, 475, al, 2, lambda x, z, t: q4(2 * ((4 * ang(x, z)) % 1)), .45); pat(475, 480, lambda x, z: x < 3, 2, lambda x, z, t: 1.0 * (z % 2), .5)
# ---- 8:00 カノン。低い列＝ベース、中の列＝分散和音、高い列＝旋律
T1 = [[(0, d), (2, e)] for d, e in ((23, 21), (22, 20), (21, 19), (20, 18), (19, 17), (18, 16), (19, 21), (20, 22))]
T2 = [list(zip((0, 1, 2, 3), q)) for q in ((23, 21, 23, 25), (22, 18, 20, 22), (21, 19, 21, 23), (20, 18, 20, 16), (19, 17, 19, 21), (18, 16, 18, 21), (19, 21, 24, 26), (22, 20, 22, 25))]
T3 = [list(zip(np.arange(8) / 2, q)) for q in ((23, 22, 21, 22, 23, 24, 25, 23), (22, 21, 20, 21, 22, 23, 24, 22), (21, 20, 19, 20, 21, 22, 23, 21), (20, 19, 18, 19, 20, 21, 22, 20), (19, 18, 17, 18, 19, 20, 21, 19), (18, 17, 16, 17, 18, 19, 20, 21), (19, 20, 21, 22, 23, 24, 23, 21), (22, 23, 24, 25, 24, 23, 22, 20))]
RT = dict(D=0, A=4, Bm=5, Fm=2, G=3)
def tune(a, b, T_, g, oc=0, col=(6, 9)):
    t = a
    while t < b - 1e-6:
        c = int((t - 480) / 2.5 + 1e-6) % 8
        for q, d in T_[c]: mel(t + q * BT, d + 7 * oc, g, col)
        t += 2.5
def bass(a, b, g=.85):
    t = a
    while t < b - 1e-6:
        r = RT[chord(t)]
        for q, d in ((0, r), (2, r + 7 if r < 4 else r)): mel(t + q * BT, d, g, (0, 2), "bass")
        t += 2.5
mid = lambda x, z: 2 <= x <= 5; bass(480, 600); wv = lambda k, z_=.5: (lambda x, z, t: k * .5 * x + z_ * z)
pat(485, 490, lambda x, z: mid(x, z) and z % 3 == 0, 2, wv(.5), .4); pat(490, 540, lambda x, z: mid(x, z) and z % 2 == 0, 2, wv(1, .25), .36)
tune(495, 520, T1, .95); tune(520, 540, T1, .8, -1, (4, 9)); tune(520, 540, T2, .85); tune(525, 540, [[(q + 1, d) for q, d in c] for c in T1], .55)
# ---- 9:00 形として見る
pat(540, 545, mid, 2, wv(.5, .25), .32); pat(545, 550, lambda x, z: x < 6, 2, lambda x, z, t: .25 * (x + z), .32); pat(550, 555, lambda x, z: x < 6, 2, lambda x, z, t: .25 * x, .32); pat(555, 560, lambda x, z: x < 6, 2, lambda x, z, t: .25 * z, .32); pat(560, 570, lambda x, z: x < 6, 2, lambda x, z, t: .25 * (x - z), .32)
dm = lambda x, z: abs(x - 4.5) + abs(z - 4.5) - 1
pat(570, 575, lambda x, z: x < 7, 2, lambda x, z, t: .25 * dm(x, z), .32); pat(575, 580, lambda x, z: x < 7, 2, lambda x, z, t: -.25 * dm(x, z), .32); pat(580, 590, lambda x, z: x < 6, 2, lambda x, z, t: .25 * (x + z), .32); pat(590, 600, lambda x, z: x < 6, 2, lambda x, z, t: 1.0 * ((x + z) % 2), .32)
tune(540, 560, T1, .95); tune(560, 580, T2, .85); tune(560, 580, T1, .7, -1, (4, 9)); tune(580, 600, T3, .70); tune(580, 600, T1, .7, -1, (4, 9))
# ---- 10:00 静と動
bass(600, 620); pat(600, 610, lambda x, z: 2 <= x <= 4 and z % 2 == 0, 2, wv(1, .25), .34)
mel(620, 0, .6, (0, 2), "bass"); S[ID[(7, 4)]] += [(625 + n * 1.25, .55, "mel") for n in range(4)]
for r, t0 in ((4, 630), (4, 635), (5, 640), (4, 640), (4, 645), (5, 645)): pat(t0, t0 + 5, lambda x, z, r=r: z == r, 4 if t0 < 635 else 2, lambda x, z, t, r=r: .25 * abs(x - 7), .5)
bass(640, 660); pat(645, 660, lambda x, z: mid(x, z) and z % 2 == 0, 2, wv(1, .25), .34); tune(650, 660, T1, .9)
# ---- 11:00 集団
bass(660, 860, .8); pat(660, 710, lambda x, z: mid(x, z) and z % 2 == 0, 2, wv(1, .25), .34); tune(660, 680, T1, .9); tune(670, 680, T1, .55, -1, (4, 9)); pat(675, 700, lambda x, z: x in (8, 9) and z in (0, 1, 2), 2 / 3, 0, .24); pat(675, 700, lambda x, z: x == 7 and z < 2, .5, 0, .24)
tune(680, 720, T2, .82); tune(700, 720, T1, .65, -1, (4, 9)); pat(700, 720, lambda x, z: x in (0, 1) and z % 2 == 1, 4, lambda x, z, t: .5 * z, .4)
for n, (x, z) in enumerate(sorted(XZ, key=lambda q: rad(*q))): pat(710 + n * .05, 720, isin([(x, z)]), 2, lambda x, z, t: q4(.35 * rad(x, z)), .30)
# ---- 12:00 100個の演奏。低い列は大きく、高い列は細かく
def full(a, b, O, g=.30):
    pat(a, b, lambda x, z: x < 5, 2, O, g); pat(a, b, lambda x, z: 5 <= x < 8 and z % 2 == 0, 1, O, g * .85); pat(a, b, lambda x, z: 5 <= x < 8 and z % 2, 2, O, g * .85); pat(a, b, lambda x, z: x >= 8, 1, O, g * .75)
cir = lambda x, z, t: q4(.35 * rad(x, z)); spi = lambda s: (lambda x, z, t: q4(s * 2 * ang(x, z) + .3 * rad(x, z)))
full(720, 740, lambda x, z, t: .25 * x + .125 * (z % 2)); full(740, 745, lambda x, z, t: .25 * (x + z)); full(745, 750, cir); full(750, 755, spi(1)); full(755, 760, spi(-1)); full(760, 765, lambda x, z, t: .25 * abs(x - 4.5) + .125); full(765, 770, lambda x, z, t: -.25 * abs(x - 4.5) + .125); full(770, 780, cir)
full(780, 790, lambda x, z, t: .25 * x); full(790, 800, lambda x, z, t: (.25 if z % 2 else -.25) * x); full(800, 810, lambda x, z, t: .25 * (x + z), .33)
tune(720, 740, T1, .95); tune(720, 740, T1, .6, -1, (4, 9)); tune(740, 760, T2, .85); tune(740, 760, T1, .6, -1, (4, 9)); tune(760, 780, T3, .72); tune(760, 780, T1, .65, -1, (4, 9)); tune(780, 800, T1, .95); tune(780, 800, T2, .55, -1, (4, 9)); tune(800, 820, T3, .72); tune(800, 820, T1, .65, -1, (4, 9))
# ---- 13:30 そろっていく（25 → 50 → 75 → 90 → 100）
QU = lambda x, z: (x > 4) + 2 * (z > 4); JT = {0: 815, 3: 825, 1: 850, 2: 865}      # 4つの25個のかたまりが拍に乗る時刻
for i, (x, z) in enumerate(XZ):
    j = JT[QU(x, z)] + (0 if QU(x, z) != 2 else (0 if rnd.random() < .62 else 8)); o0 = .25 * (x + z)
    t = 810.0; o0 = (o0 + 1) % 2 - 1
    pat(810, 897.6, isin([(x, z)]), 2, lambda x, z, t, j=j, o0=o0: o0 * (1 - rmp(t, j, j + (6 if j < 850 else 9))), .34 if j < 850 else .32)
tune(820, 840, T1, .85); tune(840, 860, T1, .7)
for c, d in enumerate((23, 22, 21, 20, 19, 18, 20)): mel(860 + 2.5 * c, d, .6)
SY = 875.0      # ここから先は全部の玉が同じ運動
for i in range(100): S[i] = [q for q in S[i] if q[0] < SY - .4]; S[i] += [(SY + n * 1.25, .42, "acc") for n in range(18)]; S[i].append((END, .75, "fin"))
# ---- 着地の並び → 跳ぶ区間
def link(st, t_end=DUR):
    st = sorted(st); o = []
    for q in st:
        if o and q[0] - o[-1][0] < .27:
            if q[1] > o[-1][1] + .02: o.pop()
            else: continue
            if o and q[0] - o[-1][0] < .27: continue
        o.append(q)
    hop, land = [], []; prev = None
    def settle(a, lim):
        T_ = .30
        while T_ > .07 and a + T_ < lim: hop.append((a, a + T_)); a += T_; land.append((a, .05, "tap")); T_ *= .56
        return a
    for q in o:
        if prev is not None and q[0] - prev <= 1.275: hop.append((prev, q[0]))
        else:
            pre = .9375
            if prev is not None: a = settle(prev, q[0] - pre - .05); pre = min(pre, q[0] - a)
            hop.append((q[0] - pre, q[0]))
        land.append(q); prev = q[0]
    if prev is not None and prev < END - .1: settle(prev, t_end)
    return hop, sorted(land)
LK, LA = [link(s) for s in S], [link(s, CUT) for s in SA]; H0 = [[h[0] for h in l[0]] for l in LK]; HA = [[h[0] for h in l[0]] for l in LA]; L0 = [[h[0] for h in l[1]] for l in LK]; LL = [[h[0] for h in l[1]] for l in LA]
def yb(i, t):
    hp, st = (LA[i][0], HA[i]) if t < CUT else (LK[i][0], H0[i]); k = bisect.bisect_right(st, t) - 1
    if k < 0: return 0.0
    a, b = hp[k]; return .5 * G * (t - a) * (b - t) if t < b else 0.0
def last(i, t):
    ls, st = (LA[i][1], LL[i]) if t < CUT else (LK[i][1], L0[i]); k = bisect.bisect_right(st, t) - 1; return (9.0, 0, False) if k < 0 else (t - ls[k][0], ls[k][1], ls[k][2] in ("mel", "bass", "fin") and (ls[k][2] != "fin" or ok(i, ls[k][0])) or (ls[k][2] == "acc" and ok(i, ls[k][0])))
def events():
    for i in range(100):
        for (hp, ls), a, b in ((LA[i], 0, CUT), (LK[i], CUT, DUR)):
            for t, g, k in ls:
                if a <= t < b: yield t, i, g, k, k in ("mel", "bass") or (k in ("acc", "fin") and ok(i, t))
# ---- カメラ：(秒, 横の角度, 見下ろす角度, 距離, 見る所 x,y,z)。間はなめらかにつなぐ。0:15 だけ切り替え
px = lambda x: (x - 4.5) * DX; pz = lambda z: (4.5 - z) * DX; PB = [V3(px(x), 0, pz(z)) for x, z in XZ]
CA = [(0, -18, 24, 25, 0, .55, 0), (5, 0, 30, 26, 0, .5, 0), (10, 16, 34, 27, 0, .6, 0), (15, 18, 20, 27, 0, .9, 0)]
_c = lambda x, z, y=.35: (px(x), y, pz(z))
CB = [(15, 14, 26, 27, 0, .4, 0), (19, 8, 22, 24, 0, .4, 0), (24, 4, 12, 8, *_c(3, 0)), (26, 2, 12, 8, *_c(2.9, 0)), (29, -2, 12, 8, *_c(2, 0)), (34, 0, 11, 9.5, *_c(2.5, 0)), (39, 2, 11, 10, *_c(2.6, 0)), (44, 0, 9, 13.5, *_c(3.5, 0, .55)), (50, 0, 5, 13.5, *_c(3.5, 0, .6)), (54, 0, 4, 13.5, *_c(3.5, 0, .6)), (60, 3, 13, 9, *_c(3, 0)),
 (66, 6, 18, 11, *_c(3.5, .5)), (75, 0, 18, 12.5, *_c(4.2, .5)), (88, -8, 20, 14, *_c(4.5, .6)), (95, -10, 24, 18, *_c(4.4, 1.6)), (104, 0, 7, 17, *_c(4.4, 1.5)), (110, 4, 8, 17, *_c(4, 1.5)), (120, 12, 22, 21, *_c(3.6, 2, .5)),
 (130, 10, 10, 21, *_c(3.4, 2, .6)), (140, -4, 8, 22, *_c(3.8, 2, .6)), (150, -10, 18, 23, *_c(4.2, 2, .4)), (160, -14, 13, 15, *_c(7, 1.4, .3)), (169, -10, 14, 15, *_c(7, 1.4, .3)), (178, 0, 30, 27, 0, .3, 0),
 (184, 0, 16, 26, 0, .3, 0), (190, 10, 24, 17, *_c(6.4, 3)), (199, 24, 30, 19, *_c(5.5, 4)), (210, 34, 34, 21, *_c(5, 4.5)), (220, 0, 48, 25, 0, .2, 0), (229, 0, 56, 26, 0, .2, 0), (239, 12, 28, 24, *_c(5, 4)),
 (241, 8, 16, 12, *_c(3.4, .6)), (252, 4, 22, 13, *_c(4, 1.4)), (264, 0, 34, 17, *_c(3.6, 1.8)), (270, 0, 80, 19, *_c(4, 2.2, 0)), (284, 0, 78, 19.5, *_c(4.4, 2.2, 0)), (292, -8, 40, 24, *_c(4.6, 3)), (299, 0, 14, 25, 0, .5, 1),
 (301, 0, 5, 23.5, 0, .85, pz(0)), (332, 0, 5, 23.5, 0, .85, pz(0)), (342, -12, 15, 26, 0, .6, .8), (352, -28, 20, 26, 0, .5, .4), (362, -24, 18, 26, 0, .5, .4), (378, 6, 13, 26, 0, .6, .6), (389, 0, 74, 28, 0, 0, 0), (409, 0, 76, 28, 0, 0, 0), (419, 18, 40, 28, 0, .2, 0),
 (425, 20, 52, 28.5, 0, .1, 0), (437, 0, 40, 28.5, 0, .2, 0), (446, 0, 64, 28.5, 0, 0, 0), (462, -14, 58, 28.5, 0, 0, 0), (472, 0, 46, 28.5, 0, .1, 0), (479, 12, 22, 24, *_c(3, 3)),
 (484, 16, 17, 16, *_c(1.6, 2)), (490, 12, 20, 18, *_c(2.6, 2.5)), (497, -8, 22, 22, *_c(5.4, 3)), (502, 18, 13, 12, *_c(1.2, 1.4)), (507, 8, 14, 13, *_c(3.4, 1.6)), (512, -10, 15, 13, *_c(7, 1.8)), (519, -4, 24, 25.5, 0, .4, 0), (536, 10, 26, 26, 0, .4, 0),
 (543, 0, 72, 28, 0, 0, 0), (558, 0, 74, 28, 0, 0, 0), (569, 6, 58, 28, 0, .1, 0), (579, 0, 60, 28, 0, .1, 0), (583, -14, 10, 14, *_c(5, 1, .5)), (587, -10, 14, 17, *_c(5, 2, .5)), (593, 0, 56, 28, 0, .1, 0), (600, 8, 30, 26, 0, .4, 0),
 (612, 14, 18, 20, *_c(2.5, 2.4)), (620, 10, 14, 15, *_c(2, 2.4)), (627, -6, 18, 12, *_c(7, 4)), (634, -16, 22, 19, *_c(5.6, 4)), (645, -6, 26, 25, 0, .4, 0), (658, 4, 24, 26, 0, .4, 0),
 (662, 18, 14, 14, *_c(1.4, 2.2, .5)), (667, 6, 15, 14, *_c(3.6, 2.4, .5)), (672, -8, 16, 14, *_c(7.2, 2.6, .4)), (677, -14, 15, 14, *_c(8, 1.2, .4)), (685, -4, 24, 26, 0, .4, 0), (697, 8, 14, 25, 0, .6, 0), (707, 14, 40, 28, 0, .2, 0), (719, 0, 42, 28.5, 0, .3, 0),
 (724, 0, 16, 27, 0, .6, 0), (731, -20, 22, 27, 0, .5, 0), (739, 0, 60, 28.5, 0, .1, 0), (746, 0, 66, 28.5, 0, .1, 0), (758, 0, 62, 28.5, 0, .1, 0), (768, 0, 40, 28.5, 0, .3, 0), (779, 0, 27, 27.5, 0, .5, 0), (802, 0, 27, 27.5, 0, .5, 0), (808, 6, 44, 28.5, 0, .3, 0), (822, 0, 34, 28.5, 0, .4, 0), (838, -8, 26, 27.5, 0, .5, 0),
 (843, 14, 20, 17, *_c(6.5, 7, .5)), (849, 10, 18, 18, *_c(5.5, 6.5, .5)), (856, 0, 27, 27, 0, .5, 0), (868, 0, 24, 27, 0, .55, 0), (885, 0, 20, 27, 0, .6, 0), (900, 0, 20, 27, 0, .6, 0)]
from scipy.interpolate import PchipInterpolator as _P
_f = [_P([k[0] for k in K_], np.array(K_)[:, 1:]) for K_ in (CA, CB)]
_sm = np.exp(-.5 * (np.linspace(-2.5, 2.5, 21)) ** 2); _sm /= _sm.sum()
def cam(t):      # 角の立たないように、前後1.2秒で均す
    f, a, b = (_f[0], 0, CUT) if t < CUT else (_f[1], CUT, DUR); q = (f(np.clip(t + np.linspace(-1.2, 1.2, 21), a, b)) * _sm[:, None]).sum(0); return math.radians(q[0]), math.radians(q[1]), q[2] * (1 + sm((q[2] - 15) / 9) * (.17 + .17 * sm((q[1] - 30) / 25))), q[3:6]
sm = lambda x: max(0., min(1., x)) ** 2 * (3 - 2 * max(0., min(1., x)))
def damp(i, t):      # 消音具：0＝板に触れている、1＝上がっている。和音の変わり目に0.12秒で動く
    if last(i, t)[0] < .5 and last(i, t)[2]: return 1.0
    a, b = float(ok(i, max(0, t - .12))), float(ok(i, t)); r = 0
    for k in range(5): r += float(ok(i, max(0, t - .12 + .03 * k + .03)))
    return sm(r / 5)
# ---- 絵
if __name__ == "__main__" and sys.argv[1] in ("stills", "part"):
    os.environ["NOLAB"] = "1"
    import orch as M; from orch import O, WAL, BRS, GOLD, IVO, B, lit, glow, dip
    from dome import PAD
    lin = lambda c, g=.80: tuple((v / 255) ** 2.2 * .86 for v in c) + (g, 0); import colorsys
    HUE = (190, 208, 226, 352, 16, 34, 48, 78, 132, 164); COL = [lin([255 * v for v in colorsys.hsv_to_rgb(HUE[x] / 360, .52 - .008 * z, .90)]) for x, z in XZ]
    # 12/27 持ち主「球の色がちゃちい」：プラスチックに見える薄い色をやめる。A＝深い漆の虹、B＝本物の素材（黒檀→紫檀→朱漆→銅→真鍮→象牙）
    if os.environ.get("BALLS", "B") == "A": TB = [(.012, .085, .105, .90, 0), (.012, .055, .135, .90, 0), (.022, .028, .130, .90, 0), (.42, .030, .022, .90, 0), (.50, .105, .022, .90, 0), (.52, .200, .025, .88, 0), (.46, .270, .040, .88, 0), (.150, .190, .035, .90, 0), (.030, .125, .055, .90, 0), (.014, .105, .085, .90, 0)]
    else: TB = [(.020, .012, .009, .86, 0), (.058, .021, .013, .86, 0), (.125, .036, .022, .86, 0), (.50, .035, .020, .90, 0), (.78, .33, .17, .84, 1), (.80, .42, .20, .84, 1), (.82, .51, .26, .84, 1), (.86, .60, .34, .84, 1), (.88, .70, .48, .84, 1), (.70, .61, .48, .82, 0)]
    COL = [TB[x] for x, z in XZ]
    WD = lambda d: tuple(np.array((.085, .036, .018)) * (1 - d / 31) + np.array((.50, .335, .165)) * (d / 31)) + (.60, 0); ZL = [.285 - .0040 * d for d in DEG]
    YF = -1.15; LX = DX * 5 + .12
    def machine(t, D):
        b = B(); b.m[0] = [*O.BG, 0, 0, 0, 0, 0]; b.cyl(V3(0, YF - .25, 0), V3(0, YF, 0), 40, IVO, rr=.08); b.end()
        for s in (1, -1): b.box(V3(s * (LX + .10), -.34, 0), (.07, .15, LX + .17), WAL, r=.03); b.end(); b.box(V3(0, -.34, s * (LX + .10)), (LX + .17, .15, .07), WAL, r=.03); b.end()
        for a in (1, -1):
            for c in (1, -1): b.cyl(V3(a * (LX + .10), YF, c * (LX + .10)), V3(a * (LX + .10), -.16, c * (LX + .10)), .10, WAL, rr=.03); b.ball(V3(a * (LX + .10), -.12, c * (LX + .10)), .085, GOLD); b.end()
        for z in range(10):
            zc = pz(z); b.rod(V3(-LX, -.52, zc), V3(LX, -.52, zc), .035, BRS); b.box(V3(0, -.262, zc + .10), (LX, .022, .014), WAL, r=.006); b.box(V3(0, -.262, zc - .10), (LX, .022, .014), WAL, r=.006); b.end()
            for x in range(10):
                i = ID[(x, z)]; e, g_, au = last(i, t); y = -RB - .042 - .9 * dip(e) * min(1, .4 + g_); q = PB[i]; r = ZL[i]; w = DX * .40
                b.box(q + V3(0, y, 0), (w, .034, r), lit(WD(DEG[i]), e) if au else WD(DEG[i]), .34 * glow(e) if au else 0, r=.012); b.rod(q + V3(0, -.52, 0), q + V3(0, y - .03, 0), .020, BRS)
                u = damp(i, t); b.box(q + V3(w * .74, -RB - .008 + .018 + .075 * u, -r * .72), (.050, .018, .045), PAD, r=.008)
                (x % 5 == 4) and b.end()
        for i in range(100):
            q = PB[i] + V3(0, yb(i, t) - .5 * dip(last(i, t)[0]) * (yb(i, t) < .02), 0); b.ball(q, RB, COL[i]); (i % 5 == 4) and b.end()
        b.end(); return b
    M.TT, M.SLOW, M.NF = DUR, 1, NF; M.machine, M.camera = machine, cam; frame = M.frame
# ---- 音
def audio(path):
    import kalimba as K, trendkit as T; SR = T.SR; n = int(DUR * SR); st = np.zeros((n + SR * 4, 2), np.float32); ev = sorted(events()); mt = np.array([e[0] for e in ev if e[4] and e[3] == "acc"]); cnt = {}
    for t, i, g, k, au in ev: cnt[round(t, 3)] = cnt.get(round(t, 3), 0) + au
    # 音板の音：台の胴鳴りと空洞を無くし、板の響きだけにする。やわらかい槌（触れている時間を長く）で、カツッという角も取る
    for nm, tm, L_ in (("clearA", .20, 1.3), ("clearM", .42, 2.2), ("clearF", .85, 3.6)): K.MATERIALS[nm] = dict(r=(1, 2.76, 5.40), w=(1, .20, .05), q=2600, qs=.75, bar=True, tor=None, cav=(0.0, 9), body=0.0, tc=.55, taumax=tm, L=L_)
    LV = dict(mel=.80, bass=.85, acc=.50, fin=.40, tap=.0); MT = ("wood", "bamboo", "hollow"); ca = [cam(x / 4) for x in range(3601)]
    for n_, (t, i, g, k, au) in enumerate(ev):
        m = MID[i]; near = 1.0
        if 19 < t < 62:      # 寄りの間は、近い玉ほど大きく聞こえる
            az, el, D, X = ca[int(t * 4)]; E_ = np.array(X) + D * V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); d = np.linalg.norm(PB[i] - E_); w = 1 / (1 + (max(0, np.linalg.norm(PB[i] - np.array(X)) - .4) / .8) ** 2); f = sm((24 - D) / 12); near = 1 - f + f * (.10 + 1.0 * w)
        a = int(t * SR); pan = .5 + .34 * (XZ[i][0] - 4.5) / 4.5
        if not au: continue      # 消音された板は鳴らさない（12/27 持ち主「板のボコボコ音がうるさい」。フェルト越しの音が約2.5万回入っていた）
        else:
            v = LV[k] * g / .5 if k == "acc" else LV[k] * g
            if k == "acc": r = np.searchsorted(mt, t + 1.25) - np.searchsorted(mt, t - 1.25); v *= (10 / max(10, r / 2.5)) ** .42
            if cnt[round(t, 3)] > 8: v *= (8 / cnt[round(t, 3)]) ** .38
            v *= near * (.62 if m < 48 else .74 if m < 54 else .88 if m < 60 else 1) * (1 - .22 * max(0, (m - 76) / 15)); vq = round(max(.10, min(1, v)) * 12) / 12
            x = K.knock(m, vq, "clearF" if k == "fin" else "clearM" if k in ("mel", "bass") else "clearA", n_ % 3) * v
        b = min(len(x), len(st) - a); st[a:a + b, 0] += x[:b] * math.cos(pan * math.pi / 2); st[a:a + b, 1] += x[:b] * math.sin(pan * math.pi / 2)
    c = int(CUT * SR); print("素の山", np.abs(st).max()); st = K.room(st, .07, .9)[:n]; r = int(.01 * SR); st[c - r:c] *= np.linspace(1, 0, r)[:, None]
    from scipy.signal import butter, sosfilt; import pleasant as P
    lo = sosfilt(butter(1, 190 / (SR / 2), output="sos"), st, axis=0); st = st - .45 * lo      # 低い所を抑えて、すき間を作る
    st = sosfilt(butter(1, 6500 / (SR / 2), output="sos"), sosfilt(butter(2, 40 / (SR / 2), "high", output="sos"), st, axis=0), axis=0); st[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))[:, None]
    for s in range(0, 900, 60): print(f"{s // 60}分", [round(20 * math.log10(np.sqrt((st[(s + q) * SR:(s + q + 10) * SR] ** 2).mean()) + 1e-9), 1) for q in range(0, 60, 10)])
    st = P.loud(st, -17.0); tc = np.arange(5, 900, 10); Ld = np.array([20 * math.log10(np.sqrt((st[(c - 5) * SR:(c + 5) * SR] ** 2).mean()) + 1e-9) for c in tc]); gd = np.clip(.5 * (-19 - Ld), -2.5, 4.5)      # 場面ごとの大きさの差を半分に縮める（10:15〜10:35 の静けさと最後はそのまま）
    gd[(tc > 614) & (tc < 632)] = 1.0; gd[-1] = gd[-2]; st = st * (10 ** (np.interp(np.arange(n) / SR, tc, gd) / 20))[:, None]
    st = P.loud(st, -17.0); print("山", np.abs(st).max()); st = np.clip(st, -.89, .89)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
def check():
    hs = np.array([b - a for l in LK + LA for a, b in l[0]]); print("跳ぶ区間", len(hs), "最短", hs.min().round(3), "最長", hs.max().round(3), "最高", (G * hs.max() ** 2 / 8).round(3), "m")
    ov = sum(max(0, h0[1] - h1[0]) > 1e-6 for l in LK + LA for h0, h1 in zip(l[0], l[0][1:])); print("区間の重なり", ov); ev = sorted(events()); mu = [e for e in ev if e[4]]; print("着地", len(ev), "鳴る着地", len(mu)); f = [e for e in mu if abs(e[0] - END) < 1e-6]; print("最後の着地", sum(abs(e[0] - END) < 1e-6 for e in ev), "鳴る板", len(f), sorted({MID[e[1]] for e in f}))
    for s in range(0, 900, 30): print(f"{s // 60}:{s % 60:02d}", "鳴る音/秒", [round(sum(s + q <= e[0] < s + q + 5 for e in mu) / 5) for q in range(0, 30, 5)], "動く玉", [len({e[1] for e in ev if s + q <= e[0] < s + q + 5}) for q in range(0, 30, 5)])
if __name__ == "__main__" and sys.argv[1] == "check": check()
if __name__ == "__main__" and sys.argv[1] == "audio": audio(f"{BD}/a.wav")
if __name__ == "__main__" and sys.argv[1] == "stills":
    import time; z = float(os.environ.get("Z", ".3")); T_ = [float(q) for q in sys.argv[2].split(",")]; t0 = time.time()
    for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n:02d}.jpg", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
    print("秒/コマ", round((time.time() - t0) / len(T_), 2), "部品", len(machine(0, 10).p))
if __name__ == "__main__" and sys.argv[1] == "part":
    z, st = (float(os.environ.get("Z", "1")), int(os.environ.get("ST", "1"))); w_, h_ = int(W * z) // 2 * 2, int(H * z) // 2 * 2; a, e = int(sys.argv[2]), int(sys.argv[3]); ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w_}x{h_}", "-r", str(FPS // st), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
    for fi in range(a, e, st): ff.stdin.write(frame(fi, w_, h_).tobytes())
    ff.stdin.close(); ff.wait()
