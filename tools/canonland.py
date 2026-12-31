# -*- coding: utf-8 -*-
# CANON LAND — カノンの遊園地（12/31 持ち主の企画書「カノンという音楽を物理的な空間に翻訳する」）
#   段階1：全体図（止め絵）。配置と質感を決めるための下絵で、まだ動かない
#   きまり（楽譜から決まるもの。飾りで決めたものは無い）
#     ・園全体が1つの輪。角度＝時間。1節（2小節）＝輪の27分の1。玉は輪を1周すると曲を弾き終える
#     ・輪の上の板1枚＝音1つ。板の長さ＝音の長さ、板の高さ＝音の高さ（tools/canonfull.py の楽譜データそのまま）
#     ・玉は3個、2小節おき＝となりの区画にいる。先の玉が次の区画に入ると、後ろの玉が今の区画に着く
#     ・まん中の大時計＝低音。1周＝2小節で、8本の柱（低音の8音）を順に打つ。玉の間隔と時計の1周が同じ長さ
#     ・区画の建物は、その節の音の数・長さ・跳ね幅で選ぶ（下の ATTR）
#   使い方： python3 tools/canonland.py map out.jpg
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canonfull as F
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H, SS = 1920, 1080, 2
NPH = 27; NS = F.notes(1.0); PHR = [[n for n in NS if p * 8 - 1e-6 <= n[0] < (p + 1) * 8 - 1e-6] for p in range(NPH)]
MLO = min(n[3] for n in NS); MHI = max(n[3] for n in NS)
CX, CY, S, KY, KZ = 960, 600, 1.0, .50, .86
R = 440.0; A0 = math.radians(118)      # 1節めの始まる向き（手前の左）。時計回り
def ang(beat): return A0 + 2 * math.pi * beat / (NPH * 8)
def P(x, y, z=0.0): return ((CX + x * S) * SS, (CY + y * S * KY - z * S * KZ) * SS)
def ring(a, r, z=0.0): return P(r * math.cos(a), r * math.sin(a), z)
def hz(m): return 26 + 150 * (m - MLO) / (MHI - MLO)
PAPER, GROUND, LINE = (232, 225, 211), (244, 239, 227), (70, 62, 54)
WOOD = [(202, 162, 108), (186, 144, 94), (214, 178, 126), (170, 130, 86)]
RED, TEAL, MUST, NAVY, CREAM = (196, 86, 62), (62, 138, 136), (216, 164, 66), (48, 62, 86), (250, 246, 236)
ATTR = {  # 節（1はじまり）: (名前, 英語, 色, 選んだ理由)
    1: ("観覧車", "TWIN WHEELS", RED, "8音・同じ長さ"), 3: ("回転木馬", "CAROUSEL", MUST, "16音・同じ長さ"), 4: ("振り子の広場", "PENDULUMS", TEAL, "付点のリズム"),
    5: ("螺旋塔", "SPIRAL TOWER", NAVY, "32音・同じ長さ"), 7: ("展望塔", "LOOKOUT", RED, "長い音・高い"), 9: ("コースター", "COASTER", RED, "56音・最速"),
    11: ("大階段", "GRAND STAIRS", MUST, "8音・長い"), 13: ("波の軌道", "WAVE TRACK", TEAL, "跳ね幅 4.7"), 15: ("歯車の迷宮", "GEAR MAZE", NAVY, "動き 1.1"),
    17: ("コーヒーカップ", "TEACUPS", MUST, "40音・細かい"), 19: ("鐘の列", "BELL ROW", TEAL, "10音・ばらばら"), 21: ("水路", "CANAL", NAVY, "20音・なだらか"),
    23: ("橋", "BRIDGE", MUST, "9音・まばら"), 26: ("交差する鉄道", "CROSSING", RED, "跳ね幅 7.2")}
SPAN = {1: 2, 3: 1, 4: 1, 5: 2, 7: 2, 9: 2, 11: 2, 13: 2, 15: 2, 17: 2, 19: 2, 21: 2, 23: 3, 26: 2}
def fnt(sz, bold=True):
    for p in ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"):
        if os.path.exists(p): return ImageFont.truetype(p, sz * SS)
    return ImageFont.load_default()
def ell(d, c, rx, ry, **kw): d.ellipse([c[0] - rx * SS, c[1] - ry * SS, c[0] + rx * SS, c[1] + ry * SS], **kw)
# 12/31 持ち主「もうちょい入り組んだ方がいいのでは」→ 輪1本をやめる。道は1本のまま、14の区画を星形の順（5つとばし）にめぐる。
#   道どうしが何度も交差し、高さのちがう所は橋になる。区画の中では、道そのものがアトラクションの形になる（観覧車＝たての輪、回転木馬＝横の輪、螺旋塔＝上って下りるらせん…）。
#   板は道の上に並ぶ（1枚＝1音、高さ＝音の高さ）。大時計からは全部の区画へ軸がのびる（時計が全体を回す）
KEYS = sorted(ATTR); NA = len(KEYS); RC = 400.0
CEN = [(RC * math.cos(math.radians(100) + k * 2 * math.pi * 5 / NA), RC * math.sin(math.radians(100) + k * 2 * math.pi * 5 / NA)) for k in range(NA)]
LEV = [0, 46, 0, 46, 92, 0, 46, 0, 92, 46, 0, 46, 0, 92]
def mid(a, b): return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
def shape(p0, u):      # → (道に沿う向き, 道に直角の向き, 高さ) のずれ
    w = math.sin(math.pi * u) ** .7; t = 2 * math.pi * u
    if p0 == 1: return 46 * math.sin(2 * t) * w, 0, 50 * (1 - math.cos(2 * t)) * w              # 観覧車：たての輪を2つ
    if p0 == 3: return 44 * math.sin(2 * t) * w, 44 * (1 - math.cos(2 * t)) * w, 0             # 回転木馬：横の輪
    if p0 == 4: return 0, 40 * math.sin(4 * t) * w, 14 * abs(math.sin(4 * t)) * w              # 振り子：左右にふれる
    if p0 == 5: return 34 * math.sin(5 * t) * w, 34 * (1 - math.cos(5 * t)) * w, 130 * math.sin(math.pi * u) ** 1.2   # 螺旋塔：上って下りる
    if p0 == 7: return 20 * math.sin(4 * t) * w, 20 * (1 - math.cos(4 * t)) * w, 170 * math.sin(math.pi * u)          # 展望塔：細く高い
    if p0 == 9: return 0, 30 * math.sin(3 * t) * w, 60 * (math.sin(3.5 * t) ** 2) * w + 40 * w                        # コースター：山と谷
    if p0 == 11: return 0, 0, 90 * (1 - abs(2 * u - 1))                                                               # 大階段：上って下りる
    if p0 == 13: return 0, 22 * math.sin(2 * t) * w, 70 * abs(math.sin(2.5 * t)) * w                                  # 波の軌道
    if p0 == 15: return 20 * math.sin(7 * t) * w, 20 * math.cos(7 * t) * w * (1 if int(u * 7) % 2 else -1), 0         # 歯車の迷宮：小さい輪を逆回りに
    if p0 == 17: return (34 * math.sin(2 * t) + 14 * math.sin(9 * t)) * w, (34 * (1 - math.cos(2 * t)) + 14 * math.cos(9 * t)) * w, 0   # コーヒーカップ：輪の上の輪
    if p0 == 19: return 0, 0, 12 * w                                                                                  # 鐘の列：まっすぐ
    if p0 == 21: return 0, 34 * math.sin(1.5 * t) * w, 0                                                              # 水路：ゆるく曲がる
    if p0 == 23: return 0, 0, 110 * math.sin(math.pi * u)                                                             # 橋：高い弓なり
    return 50 * math.sin(2 * t) * w, 40 * math.sin(t) * w, 30 * w                                                     # 交差する鉄道：8の字
def route(beat):       # 拍 → (x, y, 道の高さ, 区画の番号 k)
    ph = beat / 8; k = max(i for i in range(NA) if KEYS[i] - 1 <= ph + 1e-9); p0 = KEYS[k]; u = min(1.0, max(0.0, (ph - (p0 - 1)) / SPAN[p0]))
    E = mid(CEN[k - 1], CEN[k]); X = mid(CEN[k], CEN[(k + 1) % NA]); C = (2 * CEN[k][0] - (E[0] + X[0]) / 2, 2 * CEN[k][1] - (E[1] + X[1]) / 2)      # 曲線のまん中が区画の中心を通るように
    def bez(v): return ((1 - v) ** 2 * E[0] + 2 * v * (1 - v) * C[0] + v * v * X[0], (1 - v) ** 2 * E[1] + 2 * v * (1 - v) * C[1] + v * v * X[1])
    x, y = bez(u); x2, y2 = bez(min(1, u + 1e-3)); x1, y1 = bez(max(0, u - 1e-3)); tx, ty = x2 - x1, y2 - y1; L = math.hypot(tx, ty) or 1; tx, ty = tx / L, ty / L
    ds, dn, dz = shape(p0, u); zb = (LEV[k - 1] + LEV[k]) / 2 * (1 - u) ** 2 + LEV[k] * 2 * u * (1 - u) + (LEV[k] + LEV[(k + 1) % NA]) / 2 * u * u
    return x + tx * ds - ty * dn, y + ty * ds + tx * dn, zb + dz, k
def draw_map(path):
    im = Image.new("RGB", (W * SS, H * SS), PAPER); sh = Image.new("L", im.size, 0); ds_ = ImageDraw.Draw(sh)
    ell(ds_, P(0, 26), (RC + 190) * S, (RC + 190) * S * KY, fill=120); im.paste((150, 138, 120), mask=sh.filter(ImageFilter.GaussianBlur(26 * SS)).point(lambda v: int(v * .55)))
    d = ImageDraw.Draw(im, "RGBA")
    ell(d, P(0, 0), (RC + 180) * S, (RC + 180) * S * KY, fill=GROUND, outline=(206, 196, 178), width=2 * SS)
    # 大時計から区画へのびる軸（地面）
    for k in range(NA):
        d.line([P(0, 0), P(*CEN[k])], fill=(196, 184, 164, 255), width=2 * SS)
        for f in (.45, .72): g = P(CEN[k][0] * f, CEN[k][1] * f); ell(d, g, 9, 9 * KY, fill=(226, 216, 198, 255), outline=(150, 136, 116, 255), width=SS)
        ell(d, P(*CEN[k]), 62, 62 * KY, fill=(236, 229, 214, 255), outline=(200, 188, 168, 255), width=SS)
    # 道のかげ（地面）
    pts = [route(b / 6) for b in range(NPH * 8 * 6)]; d.line([P(q[0], q[1]) for q in pts] + [P(pts[0][0], pts[0][1])], fill=(206, 194, 174, 255), width=3 * SS)
    items = []
    for p in range(NPH):
        for kk, n in enumerate(PHR[p]):
            b1, b2 = n[0] + .05, n[0] + n[1] - .05; q1, q2 = route(b1), route(b2); z = .34 * (hz(n[3]) - 26); items.append(((q1[1] + q2[1]) / 2, "plate", (q1, q2, z, WOOD[(p + kk) % 4], q1[3])))
    for k, p0 in enumerate(KEYS): items.append((CEN[k][1] + 70, "label", (k, p0)))
    for ph, col in ((8.35, RED), (6.35, TEAL), (4.35, MUST)):
        q = route(ph * 8); n = [m for m in NS if m[0] <= ph * 8 < m[0] + m[1]]; items.append((q[1] + 1, "ball", (q, .34 * (hz(n[0][3]) - 26) if n else 0, col)))
    def plate(q1, q2, z, col, k):
        tx, ty = q2[0] - q1[0], q2[1] - q1[1]; L = math.hypot(tx, ty) or 1; nx, ny = -ty / L * 11, tx / L * 11; z1, z2 = q1[2] + z, q2[2] + z; mx, my, mz = (q1[0] + q2[0]) / 2, (q1[1] + q2[1]) / 2, (z1 + z2) / 2
        d.line([P(mx, my, mz), P(mx, my, 0)], fill=(150, 132, 108, 70), width=1 * SS)
        a_, b_, c_, e_ = P(q1[0] - nx, q1[1] - ny, z1), P(q2[0] - nx, q2[1] - ny, z2), P(q2[0] + nx, q2[1] + ny, z2), P(q1[0] + nx, q1[1] + ny, z1)
        lo = (c_, e_) if (ny >= 0) else (a_, b_); d.polygon([lo[0], lo[1], (lo[1][0], lo[1][1] + 6 * SS), (lo[0][0], lo[0][1] + 6 * SS)], fill=tuple(int(v * .70) for v in col))
        d.polygon([a_, b_, c_, e_], fill=col, outline=(120, 96, 66, 255))
    def label(k, p0):
        ja, en, col, why = ATTR[p0]; c = CEN[k]; f = (RC + 132) / RC; t = P(c[0] * f, c[1] * f, 0)
        d.text(t, ja, font=fnt(16), fill=LINE + (255,), anchor="mm", stroke_width=3 * SS, stroke_fill=GROUND + (255,)); d.text((t[0], t[1] + 20 * SS), f"{p0}–{p0 + SPAN[p0] - 1}  ·  {why}" if SPAN[p0] > 1 else f"{p0}  ·  {why}", font=fnt(10, False), fill=(120, 108, 92, 255), anchor="mm")
    for y_, kind, a in sorted(items, key=lambda q: q[0]):
        if kind == "plate": plate(*a)
        elif kind == "label": label(*a)
        else:
            q, z, col = a; c = P(q[0], q[1], q[2] + z + 15); ell(d, c, 13, 13, fill=col + (255,), outline=LINE + (255,), width=SS); ell(d, (c[0] - 4 * SS, c[1] - 4 * SS), 4, 4, fill=(255, 255, 255, 150))
    # まん中の大時計＝低音
    ell(d, P(0, 0), 118, 118 * KY, fill=CREAM + (255,), outline=LINE + (255,), width=2 * SS); BASS = [50, 45, 47, 42, 43, 38, 43, 45]; NM = ["D", "A", "B", "F#", "G", "D", "G", "A"]
    for k in sorted(range(8), key=lambda k: math.sin(-math.pi / 2 + k * math.pi / 4 + math.pi / 8)):
        a = -math.pi / 2 + k * math.pi / 4 + math.pi / 8; x, y = 86 * math.cos(a), 86 * math.sin(a); z = 30 + (BASS[k] - 38) * 6
        d.polygon([P(x - 8, y), P(x + 8, y), P(x + 8, y, z), P(x - 8, y, z)], fill=NAVY + (255,), outline=LINE + (255,)); ell(d, P(x, y, z), 8, 8 * KY, fill=(86, 104, 132, 255), outline=LINE + (255,), width=SS)
    d.line([P(0, 0, 6), P(64 * math.cos(1.0), 64 * math.sin(1.0), 6)], fill=RED + (255,), width=5 * SS); ell(d, P(0, 0, 6), 8, 8 * KY, fill=RED + (255,), outline=LINE + (255,), width=SS)
    d.text((70 * SS, 58 * SS), "CANON LAND", font=fnt(44), fill=LINE + (255,), anchor="lm"); d.text((72 * SS, 100 * SS), "カノンの遊園地  全体図（下絵 2）", font=fnt(18, False), fill=(110, 98, 84, 255), anchor="lm")
    for i, tx in enumerate(("道は1本。14の区画を星形の順にめぐる", "板1枚＝音1つ（592枚）。高さ＝音の高さ", "区画の中では道がアトラクションの形になる", "まん中の大時計＝低音。軸で全部の区画を回す")): d.text((72 * SS, (914 + i * 22) * SS), tx, font=fnt(13, False), fill=(110, 98, 84, 255), anchor="lm")
    im.resize((W, H), Image.LANCZOS).save(path, quality=93)
# ---------- 段階2：大時計＋観覧車（動く見本） ----------
# 12/31 持ち主「良さげだけど旋律に合わせてギミックがあるといいですね」→ 区画ごとに、旋律で形が決まる仕掛けを作る。最初は1〜2節め（8音・同じ長さ）＝ふたごの観覧車。
#   ・ゴンドラ8つ＝その節の8音。ゴンドラの床の広さ＝音の高さ（広いほど低い）。床を玉がたたくと鳴る
#   ・輪は2小節で1回転。玉は乗り場ではねているだけで、輪が次の音の床を運んでくる
#   ・前の輪＝1節め、後ろの輪＝2節め。同じ軸で回るので、2小節おくれの玉2個は同時に着地する（＝カノンの重なり）
#   ・大時計の針も2小節で1回転し、低音の柱8本を順に打つ。時計の軸がベルトで観覧車を回す
FPSW = 30; QW = float(os.environ.get("LQ", ".9")); PW_ = 8 * QW; NBALL = 3; TOTW = NBALL * PW_
WCX, WCZ, WR, WY, HANG = 250.0, 360.0, 215.0, 74.0, 50.0; CLX = -560.0
def PJ(x, y, z=0.0): return ((960 + x) * SS, (930 + y * .42 - z) * SS)
BALLC = [RED, TEAL, MUST]
def lighten(c, f): return tuple(int(v + (255 - v) * f) for v in c)
def wheel_frame(fi):
    t = fi / FPSW; im = Image.new("RGB", (W * SS, H * SS), PAPER); sh = Image.new("L", im.size, 0); ds_ = ImageDraw.Draw(sh)
    ell(ds_, PJ(-150, 30), 900, 230, fill=110); im.paste((150, 138, 120), mask=sh.filter(ImageFilter.GaussianBlur(30 * SS)).point(lambda v: int(v * .5)))
    d = ImageDraw.Draw(im, "RGBA"); ell(d, PJ(-150, 0), 880, 215, fill=GROUND, outline=(206, 196, 178), width=2 * SS)
    om = 2 * math.pi / PW_; kb = int(t / QW + 1e-6); eb = t - kb * QW
    # 地面の軸とベルト
    d.line([PJ(CLX, 0), PJ(WCX, 0)], fill=(170, 156, 134, 255), width=5 * SS)
    for gx in (-330, -100, 120): ell(d, PJ(gx, 0), 16, 7, fill=(226, 216, 198, 255), outline=LINE + (255,), width=SS)
    # 大時計
    ell(d, PJ(CLX, 0), 170, 71, fill=CREAM + (255,), outline=LINE + (255,), width=2 * SS); BASS = [50, 45, 47, 42, 43, 38, 43, 45]
    hand = -math.pi / 2 + om * t; posts = []
    for k in range(8):
        a = -math.pi / 2 + k * math.pi / 4; e = (t - k * QW) % PW_; hit = math.exp(-e / .25) if e < 1.2 else 0.0; posts.append((math.sin(a), k, a, hit))
    def post(k, a, hit):
        x, y = CLX + 122 * math.cos(a), 122 * math.sin(a); z = 34 + (BASS[k] - 38) * 7 - 5 * hit * math.cos(2 * math.pi * ((t - k * QW) % PW_) / .2); col = lighten(NAVY, .45 * hit)
        d.polygon([PJ(x - 11, y), PJ(x + 11, y), PJ(x + 11, y, z), PJ(x - 11, y, z)], fill=col + (255,), outline=LINE + (255,)); ell(d, PJ(x, y, z), 11, 4.6, fill=lighten(col, .25) + (255,), outline=LINE + (255,), width=SS)
    for sy_, k, a, hit in sorted(posts)[:4]: post(k, a, hit)
    d.line([PJ(CLX, 0, 10), PJ(CLX + 112 * math.cos(hand), 112 * math.sin(hand), 10)], fill=RED + (255,), width=6 * SS); ell(d, PJ(CLX, 0, 10), 10, 4.2, fill=RED + (255,), outline=LINE + (255,), width=SS)
    for sy_, k, a, hit in sorted(posts)[4:]: post(k, a, hit)
    # 脚（後ろ）とベルト
    for sx_ in (-1, 1): d.line([PJ(WCX + sx_ * 170, -WY - 46), PJ(WCX, -WY - 20, WCZ)], fill=(120, 108, 92, 255), width=5 * SS)
    d.line([PJ(WCX - 22, 0, 30), PJ(WCX - 22, 0, WCZ)], fill=(150, 136, 116, 255), width=2 * SS); d.line([PJ(WCX + 22, 0, 30), PJ(WCX + 22, 0, WCZ)], fill=(150, 136, 116, 255), width=2 * SS); ell(d, PJ(WCX, 0, 30), 22, 22, fill=(226, 216, 198, 255), outline=LINE + (255,), width=SS)
    d.line([PJ(WCX, 0, 30), PJ(WCX + 20 * math.cos(-om * t * 4), 0, 30 + 20 * math.sin(-om * t * 4))], fill=LINE + (255,), width=2 * SS)
    def wheel(y, ph, col):
        c = PJ(WCX, y, WCZ); ell(d, c, WR, WR, outline=col + (255,), width=5 * SS); ell(d, c, WR - 16, WR - 16, outline=lighten(col, .45) + (255,), width=2 * SS)
        gs = []
        for k in range(8):
            phi = -math.pi / 2 - om * (t - k * QW); rx, rz = WCX + WR * math.cos(phi), WCZ + WR * math.sin(phi); d.line([c, PJ(rx, y, rz)], fill=lighten(col, .25) + (255,), width=2 * SS); gs.append((k, rx, rz))
        ell(d, c, 20, 20, fill=CREAM + (255,), outline=LINE + (255,), width=2 * SS)
        for k, rx, rz in gs:
            n = PHR[ph][k]; wd = 34 + (86 - n[3]) * 2.6; e = (t - k * QW) % PW_; on = any(0 <= (t - i * PW_) - ph * PW_ < PW_ for i in range(NBALL)); hit = math.exp(-e / .22) if (e < 1.0 and on) else 0.0; dz = -6 * hit * math.cos(2 * math.pi * e / .24)
            wc = WOOD[k % 4]; z = rz - HANG + dz; d.line([PJ(rx, y, rz), PJ(rx - wd / 2 + 4, y, z)], fill=LINE + (255,), width=SS); d.line([PJ(rx, y, rz), PJ(rx + wd / 2 - 4, y, z)], fill=LINE + (255,), width=SS); ell(d, PJ(rx, y, rz), 5, 5, fill=col + (255,), outline=LINE + (255,), width=SS)
            d.polygon([PJ(rx - wd / 2, y + 16, z), PJ(rx + wd / 2, y + 16, z), PJ(rx + wd / 2, y + 16, z - 9), PJ(rx - wd / 2, y + 16, z - 9)], fill=tuple(int(v * .7) for v in wc) + (255,), outline=LINE + (255,))
            d.polygon([PJ(rx - wd / 2, y - 16, z), PJ(rx + wd / 2, y - 16, z), PJ(rx + wd / 2, y + 16, z), PJ(rx - wd / 2, y + 16, z)], fill=lighten(wc, .5 * hit) + (255,), outline=LINE + (255,))
    def balls(lane):
        zp = WCZ - WR - HANG
        for i in range(NBALL):
            tau = t - i * PW_; al = 1.0; x = WCX
            if -QW <= tau < 0: u = 1 + tau / QW; x = WCX - 300 * (1 - u); y = WY; z = zp + 150 * 4 * u * (1 - u) + 120 * (1 - u); al = min(1, u * 3); ln = 0
            elif 0 <= tau < 2 * PW_:
                e = tau % QW; u = e / QW; z = zp + 4 * 58 * u * (1 - u); y = WY if tau < PW_ - QW else (-WY if tau >= PW_ else WY - 2 * WY * (u * u * (3 - 2 * u))); ln = 0 if y > 0 else 1
            elif 2 * PW_ <= tau < 2 * PW_ + QW: u = (tau - 2 * PW_) / QW; x = WCX + 330 * u; y = -WY; z = zp + 170 * 4 * u * (1 - u) + 60 * u; al = max(0, 1 - u * 1.2); ln = 1
            else: continue
            if ln != lane: continue
            c = PJ(x, y, z + 17); col = BALLC[i % 3]; a8 = int(255 * al); ell(d, c, 17, 17, fill=col + (a8,), outline=LINE + (a8,), width=SS); ell(d, (c[0] - 5 * SS, c[1] - 5 * SS), 5, 5, fill=(255, 255, 255, int(150 * al)))
    wheel(-WY, 1, TEAL); balls(1)
    d.line([PJ(WCX, -WY, WCZ), PJ(WCX, WY, WCZ)], fill=LINE + (255,), width=7 * SS)
    wheel(WY, 0, RED); balls(0)
    for sx_ in (-1, 1): d.line([PJ(WCX + sx_ * 170, WY + 46), PJ(WCX, WY + 20, WCZ)], fill=(96, 86, 74, 255), width=6 * SS)
    d.text((70 * SS, 56 * SS), "CANON LAND", font=fnt(40), fill=LINE + (255,), anchor="lm"); d.text((72 * SS, 96 * SS), "TWIN WHEELS  ·  BARS 1–4  ·  8 GONDOLAS = 8 NOTES", font=fnt(15, False), fill=(110, 98, 84, 255), anchor="lm")
    d.text(PJ(CLX, 150), "CLOCK = BASS  ·  1 TURN = 2 BARS", font=fnt(13, False), fill=(110, 98, 84, 255), anchor="mm")
    return np.asarray(im.resize((W, H), Image.LANCZOS))
def wheel_wav(path):
    import soundfile as sf, trendkit as T; K = T.K; SR = T.SR; N = int(SR * (TOTW + 3)); mel = np.zeros((N, 2), np.float32); bas = np.zeros((N, 2), np.float32); k_ = 0
    def put(buf, t_, m, vel, pan, mt, var):
        x = K.knock(m, vel, mt, var); a0 = int(t_ * SR); k = min(len(x), N - a0)
        if k > 0: buf[a0:a0 + k, 0] += x[:k] * math.cos(pan * math.pi / 2) * vel; buf[a0:a0 + k, 1] += x[:k] * math.sin(pan * math.pi / 2) * vel
    for i in range(NBALL):
        for ph in (0, 1):
            for n in PHR[ph]:
                t_ = i * PW_ + n[0] * QW
                if t_ < TOTW - 1e-6: put(mel, t_, int(n[3]), .66, .35 + .15 * i, "rosewoodlong", k_ % 7); k_ += 1
    for b in range(int(round(TOTW / QW))): put(bas, b * QW, [50, 45, 47, 42, 43, 38, 43, 45][b % 8], .7, .5, "rosewoodlong", b % 7)
    rm = lambda z: float(np.sqrt((z[np.abs(z).max(1) > 1e-4] ** 2).mean())); x = K.room(mel, .08, .8) / rm(mel) * .13 + K.room(bas, .08, .8) / rm(bas) * .06
    x = x[:int(SR * (TOTW + 1.6))]; tt = np.arange(len(x)) / SR; x *= np.minimum(1, (TOTW + 1.6 - tt) / 1.4)[:, None]; x = x * (.89 / np.abs(x).max()); sf.write(path, x, SR, subtype="PCM_24")
# ---------- 段階2の2：コースター（9〜10節め＝いちばん有名な速い旋律。56音ずつ） ----------
#   ・まくら木1本＝音1つ。まくら木の長さ（進む向き）＝音の長さ、高さ＝音の高さ。だから速い所は細かい木が並び、線路は旋律の形に上下する
#   ・玉は同じ速さで転がる。まくら木に乗った瞬間に鳴る
#   ・手前の線路＝9節め（左→右）、奥の線路＝10節め（右→左）。2小節おくれの玉は、手前と奥ですれちがう
#   ・橋脚8本＝8拍。玉が橋脚を通る瞬間に、大時計の針が低音の柱を打つ
CP = (8, 9); CX0, CX1, CYF, CYB, CCLX, CCLY = -380.0, 830.0, 80.0, -330.0, -690.0, 60.0
def cz(m): return 70 + (m - 59) * 12.5
def ctrack(ph, lane):      # → [(x0, x1, z, 音)]
    out = []
    for n in PHR[ph]:
        b0 = n[0] - ph * 8; b1 = b0 + n[1]; xa = CX0 + (CX1 - CX0) * b0 / 8; xb = CX0 + (CX1 - CX0) * b1 / 8
        if lane == 1: xa, xb = CX0 + CX1 - xa, CX0 + CX1 - xb
        out.append((xa, xb, cz(n[3]), n, b0))
    return out
CTR = [ctrack(CP[0], 0), ctrack(CP[1], 1)]
def cpos(lane, bb):        # 拍 → 玉の (x, z)
    tr = CTR[lane]; k = max(i for i in range(len(tr)) if tr[i][4] <= bb + 1e-9); xa, xb, z, n, b0 = tr[k]; u = min(1.0, (bb - b0) / n[1]); x = xa + (xb - xa) * u
    z2 = tr[k + 1][2] if k + 1 < len(tr) else z; v = max(0.0, (u - .55) / .45); return x, z + (z2 - z) * v * v * (3 - 2 * v), k
def coaster_frame(fi):
    t = fi / FPSW; im = Image.new("RGB", (W * SS, H * SS), PAPER); sh = Image.new("L", im.size, 0); ds_ = ImageDraw.Draw(sh)
    ell(ds_, PJ(60, -90), 960, 290, fill=110); im.paste((150, 138, 120), mask=sh.filter(ImageFilter.GaussianBlur(30 * SS)).point(lambda v: int(v * .5)))
    d = ImageDraw.Draw(im, "RGBA"); ell(d, PJ(60, -120), 940, 280, fill=GROUND, outline=(206, 196, 178), width=2 * SS)
    om = 2 * math.pi / PW_
    # 大時計と軸
    d.line([PJ(CCLX, CCLY), PJ(CX0, (CYF + CYB) / 2)], fill=(170, 156, 134, 255), width=5 * SS)
    ell(d, PJ(CCLX, CCLY), 150, 63, fill=CREAM + (255,), outline=LINE + (255,), width=2 * SS); BASS = [50, 45, 47, 42, 43, 38, 43, 45]; hand = -math.pi / 2 + om * t; posts = []
    for k in range(8):
        a = -math.pi / 2 + k * math.pi / 4; e = (t - k * QW) % PW_; posts.append((math.sin(a), k, a, math.exp(-e / .25) if e < 1.2 else 0.0))
    def post(k, a, hit):
        x, y = CCLX + 108 * math.cos(a), CCLY + 108 * math.sin(a); z = 30 + (BASS[k] - 38) * 6 - 5 * hit * math.cos(2 * math.pi * ((t - k * QW) % PW_) / .2); col = lighten(NAVY, .45 * hit)
        d.polygon([PJ(x - 10, y), PJ(x + 10, y), PJ(x + 10, y, z), PJ(x - 10, y, z)], fill=col + (255,), outline=LINE + (255,)); ell(d, PJ(x, y, z), 10, 4.2, fill=lighten(col, .25) + (255,), outline=LINE + (255,), width=SS)
    for sy_, k, a, hit in sorted(posts)[:4]: post(k, a, hit)
    d.line([PJ(CCLX, CCLY, 10), PJ(CCLX + 98 * math.cos(hand), CCLY + 98 * math.sin(hand), 10)], fill=RED + (255,), width=6 * SS); ell(d, PJ(CCLX, CCLY, 10), 9, 3.8, fill=RED + (255,), outline=LINE + (255,), width=SS)
    for sy_, k, a, hit in sorted(posts)[4:]: post(k, a, hit)
    # 玉の位置
    bl = [[], []]
    for i in range(NBALL):
        tau = t - i * PW_; col = BALLC[i % 3]
        if -QW <= tau < 0: u = 1 + tau / QW; x0, z0, _ = cpos(0, 0); bl[0].append((x0 - 260 * (1 - u), CYF, z0 + 130 * 4 * u * (1 - u) + 90 * (1 - u), col, min(1, u * 3), -1))
        elif 0 <= tau < PW_:
            bb = tau / QW; x, z, k = cpos(0, bb); y = CYF; hop = 0.0
            if bb > 7.75: u = (bb - 7.75) / .25; y = CYF + (CYB - CYF) * u; x1, z1, _ = cpos(1, 0); x = x + (x1 - x) * u; z = z + (z1 - z) * u; hop = 70 * 4 * u * (1 - u)
            bl[0 if y > (CYF + CYB) / 2 else 1].append((x, y, z + hop, col, 1.0, k))
        elif PW_ <= tau < 2 * PW_: x, z, k = cpos(1, tau / QW - 8); bl[1].append((x, CYB, z, col, 1.0, k))
        elif 2 * PW_ <= tau < 2 * PW_ + QW: u = (tau - 2 * PW_) / QW; x0, z0, _ = cpos(1, 7.999); bl[1].append((x0 - 280 * u, CYB, z0 + 120 * 4 * u * (1 - u) - 40 * u, col, max(0, 1 - u * 1.2), -1))
    def track(lane, y, col):
        tr = CTR[lane]; ph = CP[lane]
        for b in range(9):      # 橋脚＝拍
            x = CX0 + (CX1 - CX0) * b / 8; x = x if lane == 0 else CX0 + CX1 - x; zt = max(q[2] for q in tr if min(q[0], q[1]) - 30 <= x <= max(q[0], q[1]) + 30)
            d.line([PJ(x, y - 22), PJ(x, y - 22, zt - 6)], fill=(120, 108, 92, 255), width=3 * SS); d.line([PJ(x, y + 22), PJ(x, y + 22, zt - 6)], fill=(96, 86, 74, 255), width=4 * SS)
            if b < 8: x2 = CX0 + (CX1 - CX0) * (b + 1) / 8; x2 = x2 if lane == 0 else CX0 + CX1 - x2; d.line([PJ(x, y + 22), PJ(x2, y + 22, 90)], fill=(150, 136, 116, 150), width=1 * SS); d.line([PJ(x2, y + 22), PJ(x, y + 22, 90)], fill=(150, 136, 116, 150), width=1 * SS)
        hits = {}
        for (bx, by, bz, bc, al, k) in bl[lane]:
            if k >= 0:
                bb_ = None
                for i in range(NBALL):
                    tau = t - i * PW_ - lane * PW_
                    if 0 <= tau < PW_ and cpos(lane, tau / QW)[2] == k: bb_ = tau - tr[k][4] * QW
                if bb_ is not None: hits[k] = math.exp(-max(0, bb_) / .18)
        for side in (-22, 22): d.line([PJ((q[0] + q[1]) / 2, y + side, q[2]) for q in tr], fill=col + (255,), width=3 * SS, joint="curve")
        for k, (xa, xb, z, n, b0) in enumerate(tr):
            h = hits.get(k, 0.0); wc = lighten(WOOD[k % 4], .55 * h); g = 2.0 if xb > xa else -2.0; xa2, xb2 = xa + g, xb - g; zz = z - 4 * h
            d.polygon([PJ(xa2, y + 26, zz), PJ(xb2, y + 26, zz), PJ(xb2, y + 26, zz - 7), PJ(xa2, y + 26, zz - 7)], fill=tuple(int(v * .7) for v in wc) + (255,))
            d.polygon([PJ(xa2, y - 26, zz), PJ(xb2, y - 26, zz), PJ(xb2, y + 26, zz), PJ(xa2, y + 26, zz)], fill=wc + (255,), outline=(120, 96, 66, 255))
        for (bx, by, bz, bc, al, k) in bl[lane]:
            c = PJ(bx, by, bz + 17); a8 = int(255 * al); ell(d, c, 17, 17, fill=bc + (a8,), outline=LINE + (a8,), width=SS); ell(d, (c[0] - 5 * SS, c[1] - 5 * SS), 5, 5, fill=(255, 255, 255, int(150 * al)))
    track(1, CYB, TEAL); track(0, CYF, RED)
    d.text((70 * SS, 56 * SS), "CANON LAND", font=fnt(40), fill=LINE + (255,), anchor="lm"); d.text((72 * SS, 96 * SS), "COASTER  ·  BARS 17–20  ·  56 SLEEPERS = 56 NOTES", font=fnt(15, False), fill=(110, 98, 84, 255), anchor="lm")
    return np.asarray(im.resize((W, H), Image.LANCZOS))
def coaster_wav(path):
    import soundfile as sf, trendkit as T; K = T.K; SR = T.SR; N = int(SR * (TOTW + 3)); mel = np.zeros((N, 2), np.float32); bas = np.zeros((N, 2), np.float32); k_ = 0
    def put(buf, t_, m, vel, pan, mt, var):
        x = K.knock(m, vel, mt, var); a0 = int(t_ * SR); k = min(len(x), N - a0)
        if k > 0: buf[a0:a0 + k, 0] += x[:k] * math.cos(pan * math.pi / 2) * vel; buf[a0:a0 + k, 1] += x[:k] * math.sin(pan * math.pi / 2) * vel
    for i in range(NBALL):
        for j, ph in enumerate(CP):
            for n in PHR[ph]:
                t_ = (i + j) * PW_ + (n[0] - ph * 8) * QW
                if t_ < TOTW - 1e-6: put(mel, t_, int(n[3]), (.66 if n[1] >= .5 else .56 if n[1] >= .25 else .50), .35 + .15 * i, ("rosewoodlong" if n[1] >= .99 else "rosewood"), k_ % 7); k_ += 1
    for b in range(int(round(TOTW / QW))): put(bas, b * QW, [50, 45, 47, 42, 43, 38, 43, 45][b % 8], .7, .5, "rosewoodlong", b % 7)
    rm = lambda z: float(np.sqrt((z[np.abs(z).max(1) > 1e-4] ** 2).mean())); x = K.room(mel, .08, .8) / rm(mel) * .13 + K.room(bas, .08, .8) / rm(bas) * .06
    x = x[:int(SR * (TOTW + 1.6))]; tt = np.arange(len(x)) / SR; x *= np.minimum(1, (TOTW + 1.6 - tt) / 1.4)[:, None]; x = x * (.89 / np.abs(x).max()); sf.write(path, x, SR, subtype="PCM_24")
# ---------- るつぼ案（止め絵） ----------
# 12/31 持ち主「ちゃちいな。遊園地ってのはある意味比喩だからね」「ギミックのるつぼてきなニュアンス」
#   → 観覧車や屋根のような「それっぽい形」をやめる。区画を広げて並べるのもやめ、14の仕掛けを1つのかたまりに詰める（3段・星形の順）。
#     材料は板だけ（1枚＝1音、592枚）。仕掛けのちがいは板の並び方だけ。道は1本で、かたまりの中を何度もくぐる。まん中の軸＝低音。
#     質感はユニバース（暗い空間に光を足す板）。まだ止め絵で、動きは無い
def crucible(path):
    os.environ["LAND"] = "1"; os.environ.setdefault("SNPH", "7"); os.environ["NOCAP"] = "1"
    import canonpolesteps as M, colorsys
    global CEN, LEV
    cen0, lev0 = CEN, LEV
    CEN = [((250 if k % 2 == 0 else 150) * math.cos(1.2 + k * 2 * math.pi * 5 / NA), (250 if k % 2 == 0 else 150) * math.sin(1.2 + k * 2 * math.pi * 5 / NA)) for k in range(NA)]
    LEV = [(0, 190, 380, 95, 285)[k % 5] for k in range(NA)]
    buf = M.BG.copy(); EL = math.radians(22); SE, CE = math.sin(EL), math.cos(EL); AZ = .55; ca, sa = math.cos(AZ), math.sin(AZ); DD = 2100.0; SCL = 1.06; CYS = 800.0
    def V(x, y, z): xr = x * ca - y * sa; yr = x * sa + y * ca; dep = z * SE + yr * CE; sc = DD / (DD - dep) * SCL; return 960 + xr * sc, CYS - (z * CE - yr * SE) * sc, dep, sc
    items = []
    for p in range(NPH):
        for kk, n in enumerate(PHR[p]):
            b1, b2 = n[0] + .04, n[0] + n[1] - .04; q1, q2 = route(b1), route(b2); zz = .30 * (hz(n[3]) - 26); u = (n[3] - MLO) / (MHI - MLO); col = np.array(colorsys.hsv_to_rgb(.78 * (1 - u), .52, 1.0), np.float32)
            tx, ty = q2[0] - q1[0], q2[1] - q1[1]; L = math.hypot(tx, ty) or 1; nx, ny = -ty / L * 13, tx / L * 13; z1, z2 = q1[2] * 1.25 + zz, q2[2] * 1.25 + zz
            pts = [V(q1[0] - nx, q1[1] - ny, z1), V(q2[0] - nx, q2[1] - ny, z2), V(q2[0] + nx, q2[1] + ny, z2), V(q1[0] + nx, q1[1] + ny, z1)]; items.append((sum(q[2] for q in pts) / 4, pts, col))
    # 道（細い線）
    ln = [V(*(lambda q: (q[0], q[1], q[2] * 1.25))(route(b / 8))) for b in range(NPH * 8 * 8)]
    for i in range(0, len(ln) - 1): M.stroke(buf, [ln[i][:2], ln[i + 1][:2]], (.55, .58, .75), 1, .16, False)
    # まん中の軸＝低音（8つの輪）
    M.stroke(buf, [V(0, 0, -60)[:2], V(0, 0, 620)[:2]], (.8, .82, 1.0), 2, .5, False)
    for k, m in enumerate([50, 45, 47, 42, 43, 38, 43, 45]):
        r = 34 + (50 - m) * 3.2; z = 20 + k * 74; ring = [V(r * math.cos(a), r * math.sin(a), z)[:2] for a in np.linspace(0, 2 * math.pi, 40)]; M.add(buf, ring, (.45, .55, .95), .10); M.stroke(buf, ring, (.62, .70, 1.0), 2, .65)
    dmin = min(q[0] for q in items); dmax = max(q[0] for q in items)
    for dep, pts, col in sorted(items, key=lambda q: q[0]):
        f = .30 + .70 * (dep - dmin) / (dmax - dmin); top = [q[:2] for q in pts]; M.add(buf, top, col, .15 * f); M.stroke(buf, top, col * .5 + .5, 2, .55 * f)
    for ph in (9.35, 7.35, 5.35):
        q = route(ph * 8); n = [m for m in NS if m[0] <= ph * 8 < m[0] + m[1]]; v = V(q[0], q[1], q[2] * 1.25 + (.30 * (hz(n[0][3]) - 26) if n else 0) + 16)
        yy, xx = np.mgrid[0:H, 0:W]; dd = np.hypot(xx - v[0], yy - v[1]); a_ = np.clip(15 * v[3] - dd + .5, 0, 1)[..., None]; buf[:] = buf * (1 - a_) + np.array([.95, .93, .90], np.float32) * a_
    im = Image.fromarray((np.clip(buf, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); f1 = M.S.fser(46); f2 = M.S.fser(20)
    d.text((70, 70), "CANON LAND", font=f1, fill=(236, 234, 244)); d.text((72, 128), "ONE LINE  ·  592 PLATES  ·  14 MECHANISMS IN ONE MASS", font=f2, fill=(170, 168, 190))
    im.save(path, quality=93); CEN, LEV = cen0, lev0
if __name__ == "__main__":
    if sys.argv[1] == "map": draw_map(sys.argv[2]); print("ok", sum(len(p) for p in PHR), "枚")
    if sys.argv[1] == "wstill":
        for i, tt in enumerate(sys.argv[3].split(",")): Image.fromarray(wheel_frame(int(round(float(tt) * FPSW)))).save(sys.argv[2].replace(".jpg", f"_{i}.jpg"), quality=92)
    if sys.argv[1] == "wwav": wheel_wav(sys.argv[2])
    if sys.argv[1] == "wpart":
        import subprocess; a, b = int(sys.argv[2]), int(sys.argv[3])
        pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPSW), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, b): pr.stdin.write(np.ascontiguousarray(wheel_frame(fi)).tobytes())
        pr.stdin.close(); pr.wait(); print("done", a, b)
    if sys.argv[1] == "cstill":
        for i, tt in enumerate(sys.argv[3].split(",")): Image.fromarray(coaster_frame(int(round(float(tt) * FPSW)))).save(sys.argv[2].replace(".jpg", f"_{i}.jpg"), quality=92)
    if sys.argv[1] == "cwav": coaster_wav(sys.argv[2])
    if sys.argv[1] == "cpart":
        import subprocess; a, b = int(sys.argv[2]), int(sys.argv[3])
        pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPSW), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, b): pr.stdin.write(np.ascontiguousarray(coaster_frame(fi)).tobytes())
        pr.stdin.close(); pr.wait(); print("done", a, b)
    if sys.argv[1] == "crucible": crucible(sys.argv[2]); print("ok")
