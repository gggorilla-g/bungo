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
def draw_map(path):
    im = Image.new("RGB", (W * SS, H * SS), PAPER); sh = Image.new("L", im.size, 0); ds = ImageDraw.Draw(sh)
    ell(ds, P(0, 26), (R + 150) * S, (R + 150) * S * KY, fill=120); im.paste((150, 138, 120), mask=sh.filter(ImageFilter.GaussianBlur(26 * SS)).point(lambda v: int(v * .55)))
    d = ImageDraw.Draw(im, "RGBA")
    ell(d, P(0, 0), (R + 140) * S, (R + 140) * S * KY, fill=GROUND, outline=(206, 196, 178), width=2 * SS)
    for rr, wd in ((R - 46, 1), (R + 46, 1)): ell(d, P(0, 0), rr * S, rr * S * KY, outline=(214, 205, 188), width=wd * SS)
    items = []
    # 区画の線と番号
    for p in range(NPH):
        a = ang(p * 8); d.line([ring(a, R - 60), ring(a, R + 128)], fill=(206, 196, 178, 255), width=1 * SS)
        am = ang(p * 8 + 4); d.text(ring(am, R + 112), str(p + 1), font=fnt(13, False), fill=(150, 138, 120, 255), anchor="mm")
    # 音の板（輪の上。1枚＝1音）
    for p in range(NPH):
        for k, n in enumerate(PHR[p]):
            a1, a2 = ang(n[0] + .04), ang(n[0] + n[1] - .04); z = hz(n[3]); col = WOOD[(p + k) % 4]
            am = (a1 + a2) / 2; items.append((R * math.sin(am), "plate", (a1, a2, z, col)))
    # 建物（下絵：形だけ）
    for p0, (ja, en, col, why) in ATTR.items():
        am = ang((p0 - 1) * 8 + SPAN[p0] * 4); items.append((R * math.sin(am) + .5, "attr", (p0, am, ja, en, col, why)))
    # 玉3個（9・8・7節めにいる所）
    for i, (ph, col) in enumerate(((8.35, RED), (7.35, TEAL), (6.35, MUST))):
        b = ph * 8; n = [q for q in NS if q[0] <= b < q[0] + q[1]]; z = hz(n[0][3]) if n else 60; a = ang(b); items.append((R * math.sin(a) + 1, "ball", (a, z + 16, col)))
    def plate(a1, a2, z, col):
        q = [ring(a1, R - 20, z), ring(a2, R - 20, z), ring(a2, R + 20, z), ring(a1, R + 20, z)]; am = (a1 + a2) / 2
        d.line([ring(am, R, z), ring(am, R, 0)], fill=(150, 132, 108, 110), width=1 * SS)
        d.polygon([ring(a1, R + 20, z), ring(a2, R + 20, z), ring(a2, R + 20, z - 7), ring(a1, R + 20, z - 7)], fill=tuple(int(v * .72) for v in col))
        d.polygon(q, fill=col, outline=(120, 96, 66, 255))
    def attr(p0, am, ja, en, col, why):
        x, y = (R + 86) * math.cos(am), (R + 86) * math.sin(am); base = P(x, y)
        ell(d, base, 30, 30 * KY, fill=(226, 216, 198, 255), outline=(196, 184, 164, 255), width=SS)
        if p0 in (1, 9, 13, 26):      # 輪もの・軌道もの：たての輪
            c = P(x, y, 62); ell(d, c, 44, 44, outline=col + (255,), width=3 * SS); d.line([P(x - 26, y), c, P(x + 26, y)], fill=LINE + (255,), width=2 * SS, joint="curve")
            for g in range(8): ga = g * math.pi / 4; ell(d, (c[0] + 44 * SS * math.cos(ga), c[1] + 44 * SS * math.sin(ga)), 6, 6, fill=CREAM + (255,), outline=col + (255,), width=SS)
        elif p0 in (5, 7, 11, 19):    # 塔もの
            for k in range(6): ell(d, P(x, y, 14 + k * 20), 22 - k * 2, (22 - k * 2) * KY, fill=(CREAM if k % 2 else col) + (255,), outline=LINE + (255,), width=SS)
            d.polygon([P(x - 12, y, 124), P(x + 12, y, 124), P(x, y, 156)], fill=col + (255,), outline=LINE + (255,))
        else:                         # 台もの：円盤と屋根
            ell(d, P(x, y, 10), 30, 30 * KY, fill=CREAM + (255,), outline=LINE + (255,), width=SS)
            for g in range(8): ga = g * math.pi / 4; d.line([P(x + 26 * math.cos(ga), y + 26 * math.sin(ga), 10), P(x + 26 * math.cos(ga), y + 26 * math.sin(ga), 46)], fill=LINE + (255,), width=SS)
            d.polygon([P(x - 34, y, 46), P(x + 34, y, 46), P(x, y, 84)], fill=col + (255,), outline=LINE + (255,)); ell(d, P(x, y, 46), 34, 34 * KY * .6, fill=col + (255,), outline=LINE + (255,), width=SS)
        lx, ly = (R + 205) * math.cos(am), (R + 205) * math.sin(am); t = P(lx, ly, 20 if math.sin(am) < 0 else -10)
        d.text(t, ja, font=fnt(17), fill=LINE + (255,), anchor="mm"); d.text((t[0], t[1] + 21 * SS), f"{en}  ·  {why}", font=fnt(11, False), fill=(120, 108, 92, 255), anchor="mm")
    for y_, kind, a in sorted(items, key=lambda q: q[0]):
        if kind == "plate": plate(*a)
        elif kind == "attr": attr(*a)
        else:
            c = ring(a[0], R, a[1]); ell(d, ring(a[0], R, a[1] - 15), 10, 5, fill=(60, 50, 40, 70)); ell(d, c, 13, 13, fill=a[2] + (255,), outline=LINE + (255,), width=SS); ell(d, (c[0] - 4 * SS, c[1] - 4 * SS), 4, 4, fill=(255, 255, 255, 150))
    # まん中の大時計＝低音
    ell(d, P(0, 0), 150, 150 * KY, fill=CREAM + (255,), outline=LINE + (255,), width=2 * SS); BASS = [50, 45, 47, 42, 43, 38, 43, 45]; NM = ["D", "A", "B", "F#", "G", "D", "G", "A"]
    for k in range(8):
        a = -math.pi / 2 + k * math.pi / 4 + math.pi / 8; x, y = 112 * math.cos(a), 112 * math.sin(a); z = 30 + (BASS[k] - 38) * 6
        d.polygon([P(x - 9, y), P(x + 9, y), P(x + 9, y, z), P(x - 9, y, z)], fill=NAVY + (255,), outline=LINE + (255,)); ell(d, P(x, y, z), 9, 9 * KY, fill=(86, 104, 132, 255), outline=LINE + (255,), width=SS)
        d.text(P(x * 1.36, y * 1.36), NM[k], font=fnt(13), fill=NAVY + (255,), anchor="mm")
    d.line([P(0, 0, 6), P(86 * math.cos(-math.pi / 2 + 2.6), 86 * math.sin(-math.pi / 2 + 2.6), 6)], fill=RED + (255,), width=5 * SS); ell(d, P(0, 0, 6), 9, 9 * KY, fill=RED + (255,), outline=LINE + (255,), width=SS)
    d.text(P(0, 0, -30), "大時計＝低音", font=fnt(15), fill=LINE + (255,), anchor="mm"); d.text((P(0, 0, -30)[0], P(0, 0, -30)[1] + 19 * SS), "1 TURN = 2 BARS = 8 BASS NOTES", font=fnt(10, False), fill=(120, 108, 92, 255), anchor="mm")
    d.text((70 * SS, 58 * SS), "CANON LAND", font=fnt(44), fill=LINE + (255,), anchor="lm"); d.text((72 * SS, 100 * SS), "カノンの遊園地  全体図（下絵）", font=fnt(18, False), fill=(110, 98, 84, 255), anchor="lm")
    for i, tx in enumerate(("輪の1周＝曲ぜんぶ（27節・54小節）", "板1枚＝音1つ。長さ＝音の長さ、高さ＝音の高さ", "玉3個は2小節おき＝となりの区画", "大時計の1周＝2小節＝玉の間隔")): d.text((72 * SS, (980 + i * 22) * SS - 66 * SS), tx, font=fnt(13, False), fill=(110, 98, 84, 255), anchor="lm")
    im.resize((W, H), Image.LANCZOS).save(path, quality=93)
if __name__ == "__main__":
    if sys.argv[1] == "map": draw_map(sys.argv[2]); print("ok", sum(len(p) for p in PHR), "枚")
