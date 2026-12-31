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
if __name__ == "__main__":
    if sys.argv[1] == "map": draw_map(sys.argv[2]); print("ok", sum(len(p) for p in PHR), "枚")
