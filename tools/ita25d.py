# 雑学チャンネルの見た目の試作：薄い板を立体の空間に並べる（2.5D）
# 表は「見えていること」、裏は「持ち主の意思や条文」。回りこむと裏が見える
# 使い方: python3 tools/ita25d.py stills  → output/outlet/ita_cut01.png, ita_cut19.png
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, SS = 1080, 1920, 2
SP = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
GP = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
_F = {}
def font(p, sz):
    k = (p, sz)
    if k not in _F:
        i = next((i for i in range(8) if "JP" in " ".join(ImageFont.truetype(p, 20, index=i).getname())), 0)
        _F[k] = ImageFont.truetype(p, sz, index=i)
    return _F[k]

INK = (26, 24, 22); CREAM = (240, 234, 220); RED = (176, 52, 40); GREEN = (46, 122, 104); MUST = (201, 152, 44)
WALL = (214, 207, 192); FLOOR = (176, 167, 150); BG = (228, 222, 208); EDGE = (120, 108, 92)

def norm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
LIGHT = norm((-0.45, -1.0, -0.55))

class Cam:
    def __init__(s, yaw, pitch, R, target, F):
        y, p = math.radians(yaw), math.radians(pitch)
        s.t = np.array(target, float)
        s.pos = s.t + R * np.array([math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p)])
        s.f = norm(s.t - s.pos); s.r = norm(np.cross(s.f, (0, 1, 0))); s.u = np.cross(s.r, s.f); s.F = F
    def proj(s, P):
        d = np.asarray(P, float) - s.pos
        z = d @ s.f
        return np.array([W * SS / 2 + s.F * SS * (d @ s.r) / z, H * SS * .46 - s.F * SS * (d @ s.u) / z]), z

def coeffs(dst, src):
    A = []; B = []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B += [u, v]
    return np.linalg.solve(np.array(A, float), np.array(B, float))

def paste_quad(canvas, tex, pts):
    # tex の四隅（左上・右上・右下・左下）を画面の pts に貼る
    w, h = tex.size
    c = coeffs(pts, [(0, 0), (w, 0), (w, h), (0, h)])
    warped = tex.transform(canvas.size, Image.PERSPECTIVE, tuple(c), Image.BICUBIC)
    canvas.alpha_composite(warped)

def tint(tex, k):
    a = np.asarray(tex).astype(np.float32); a[..., :3] *= k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

def flat(tex, col):
    a = np.asarray(tex).copy(); a[..., 0], a[..., 1], a[..., 2] = col
    return Image.fromarray(a, "RGBA")

class Board:
    def __init__(s, front, back, w, h, pos, yaw=0, t=0.05):
        s.front, s.back, s.w, s.h, s.pos, s.yaw, s.t = front, back, w, h, np.array(pos, float), math.radians(yaw), t
    def corners(s, dz, backside):
        c, sn = math.cos(s.yaw), math.sin(s.yaw)
        xs = (s.w / 2, -s.w / 2) if backside else (-s.w / 2, s.w / 2)
        loc = [(xs[0], s.h), (xs[1], s.h), (xs[1], 0), (xs[0], 0)]
        return [s.pos + np.array([x * c + dz * sn, y, -x * sn + dz * c]) for x, y in loc]
    def normal(s): return np.array([math.sin(s.yaw), 0, math.cos(s.yaw)])
    def center(s): return s.pos + np.array([0, s.h / 2, 0])

def render(boards, cam, floor=True, wall_z=None):
    img = Image.new("RGBA", (W * SS, H * SS), BG + (255,))
    d = ImageDraw.Draw(img)
    if floor:
        q = [cam.proj(p)[0] for p in [(-30, 0, -30), (30, 0, -30), (30, 0, 30), (-30, 0, 30)]]
        hz = cam.proj(cam.pos + cam.f * 100 * np.array([1, 0, 1]) + np.array([0, -cam.pos[1], 0]))[0][1]
        d.rectangle([0, int(hz), W * SS, H * SS], fill=FLOOR)
    # 影（床と壁）。板の形のまま落とす
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for b in boards:
        if getattr(b, "noshadow", False): continue
        cs = b.corners(0, False)
        fl = []
        for P in cs:
            t = -P[1] / LIGHT[1]; fl.append(P + LIGHT * t)
        pts = [cam.proj(P)[0] for P in fl]
        try: paste_quad(sh, flat(b.front, (40, 34, 28)), pts)
        except Exception: pass
        if wall_z is not None and b.pos[2] > wall_z + .02:
            wl = [P + LIGHT * ((wall_z + .03 - P[2]) / LIGHT[2]) for P in cs]
            if min(p[1] for p in wl) > -0.5:
                pts = [cam.proj(P)[0] for P in wl]
                try: paste_quad(sh, flat(b.front, (40, 34, 28)), pts)
                except Exception: pass
    sh = sh.filter(ImageFilter.GaussianBlur(9 * SS))
    a = np.asarray(sh).copy(); a[..., 3] = (a[..., 3] * .30).astype(np.uint8); sh = Image.fromarray(a, "RGBA")
    base = img
    order = sorted(boards, key=lambda b: (0 if getattr(b, "iswall", False) else 1, -np.linalg.norm(b.center() - cam.pos)))
    first_shadow_done = False
    for b in order:
        if getattr(b, "isfloorwall", False):
            pass
        facing = (cam.pos - b.center()) @ b.normal() > 0
        N = 5
        zs = np.linspace(-b.t / 2, b.t / 2, N) if facing else np.linspace(b.t / 2, -b.t / 2, N)
        edge = flat(b.front, getattr(b, "edge", EDGE))
        for i, dz in enumerate(zs):
            pts = [cam.proj(P)[0] for P in b.corners(dz, not facing)]
            if i < N - 1:
                tex = edge if facing else edge.transpose(Image.FLIP_LEFT_RIGHT)
            else:
                n = b.normal() if facing else -b.normal()
                k = 0.80 + 0.24 * max(0, n @ (-LIGHT))
                tex = tint(b.front if facing else b.back, k)
            paste_quad(base, tex, pts)
        if getattr(b, "iswall", False) and not first_shadow_done:
            base.alpha_composite(sh); first_shadow_done = True
    if not first_shadow_done:
        # 壁がない場面：影を板の下に入れ直す
        img2 = Image.new("RGBA", img.size, BG + (255,)); d2 = ImageDraw.Draw(img2)
        d2.rectangle([0, int(hz), W * SS, H * SS], fill=FLOOR); img2.alpha_composite(sh)
        for b in order:
            facing = (cam.pos - b.center()) @ b.normal() > 0
            zs = np.linspace(-b.t / 2, b.t / 2, 5) if facing else np.linspace(b.t / 2, -b.t / 2, 5)
            edge = flat(b.front, getattr(b, "edge", EDGE))
            for i, dz in enumerate(zs):
                pts = [cam.proj(P)[0] for P in b.corners(dz, not facing)]
                if i < 4: tex = edge if facing else edge.transpose(Image.FLIP_LEFT_RIGHT)
                else:
                    n = b.normal() if facing else -b.normal()
                    tex = tint(b.front if facing else b.back, 0.80 + 0.24 * max(0, n @ (-LIGHT)))
                paste_quad(img2, tex, pts)
        base = img2
    return base.resize((W, H), Image.LANCZOS)

# ---- 板の絵 ----
def T(w, h, col=None):
    return Image.new("RGBA", (w, h), (col + (255,)) if col else (0, 0, 0, 0))

def outlet_plate(px=600):
    im = T(px, int(px * 1.45)); d = ImageDraw.Draw(im); w, h = im.size
    d.rounded_rectangle([0, 0, w - 1, h - 1], 46, fill=(246, 242, 232), outline=INK, width=10)
    for cy in (h * .30, h * .70):
        d.rounded_rectangle([w * .17, cy - h * .15, w * .83, cy + h * .15], 30, fill=(232, 226, 212), outline=INK, width=7)
        d.rounded_rectangle([w * .36, cy - h * .085, w * .41, cy + h * .085], 6, fill=INK)
        d.rounded_rectangle([w * .59, cy - h * .085, w * .64, cy + h * .085], 6, fill=INK)
    return im

def wall_tex():
    im = T(2000, 1700, WALL); d = ImageDraw.Draw(im)
    d.rectangle([0, 1540, 2000, 1700], fill=(150, 138, 120)); d.line([0, 1540, 2000, 1540], fill=INK, width=8)
    d.line([0, 620, 2000, 620], fill=(196, 188, 172), width=10)
    return im

def back_tex(w, h, label=None, col=RED):
    im = T(w, h, (112, 104, 94)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(70, 64, 58), width=14)
    d.line([0, 0, w, h], fill=(92, 85, 77), width=12); d.line([w, 0, 0, h], fill=(92, 85, 77), width=12)
    for x, y in ((40, 40), (w - 40, 40), (40, h - 40), (w - 40, h - 40)): d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(60, 55, 50))
    if label:
        lw, lh = int(w * .80), int(h * .34); x0, y0 = (w - lw) // 2, int(h * .33)
        d.rectangle([x0, y0, x0 + lw, y0 + lh], fill=CREAM, outline=INK, width=8)
        d.rectangle([x0, y0, x0 + int(lw * .10), y0 + lh], fill=col)
        f = font(SP, int(lh * .46)); bb = d.textbbox((0, 0), label, font=f)
        d.text((x0 + lw * .55 - (bb[2] - bb[0]) / 2 - bb[0], y0 + lh / 2 - (bb[3] - bb[1]) / 2 - bb[1]), label, font=f, fill=INK)
    return im

def hand_tex():
    w, h = 1500, 900; im = T(w, h); d = ImageDraw.Draw(im)
    # コード
    pts = [(470, 470)]
    for i in range(1, 41):
        t = i / 40; pts.append((470 + 560 * t, 470 + 380 * t * t + 40 * math.sin(t * 3.1)))
    d.line(pts, fill=INK, width=20, joint="curve")
    # 袖と手（標識の絵のように単純な形）
    d.polygon([(900, 120), (1500, 40), (1500, 420), (940, 420)], fill=(70, 92, 110), outline=INK)
    d.line([(900, 120), (1500, 40)], fill=INK, width=10); d.line([(940, 420), (1500, 420)], fill=INK, width=10); d.line([(900, 120), (940, 420)], fill=INK, width=10)
    d.rounded_rectangle([560, 150, 960, 420], 110, fill=(226, 190, 160), outline=INK, width=10)
    d.rounded_rectangle([470, 330, 800, 430], 50, fill=(226, 190, 160), outline=INK, width=10)
    # 充電器
    d.rounded_rectangle([250, 300, 560, 560], 36, fill=(250, 248, 242), outline=INK, width=10)
    d.rectangle([150, 345, 250, 375], fill=(150, 150, 150), outline=INK, width=6); d.rectangle([150, 485, 250, 515], fill=(150, 150, 150), outline=INK, width=6)
    d.rounded_rectangle([520, 250, 820, 340], 45, fill=(226, 190, 160), outline=INK, width=10)
    return im

def counter_tex():
    im = T(2000, 380, (104, 84, 68)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 2000, 46], fill=(132, 108, 88)); d.line([0, 46, 2000, 46], fill=INK, width=8); d.line([0, 2, 2000, 2], fill=INK, width=8)
    return im

def phone_tex():
    w, h = 420, 800; im = T(w, h); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 56, fill=INK)
    d.rounded_rectangle([24, 24, w - 24, h - 24], 40, fill=(36, 40, 46))
    d.rounded_rectangle([110, 300, 290, 390], 14, outline=CREAM, width=10); d.rectangle([290, 325, 306, 365], fill=CREAM)
    d.rectangle([124, 314, 140, 376], fill=RED)
    f = font(GP, 120); bb = d.textbbox((0, 0), "1%", font=f); d.text(((w - bb[2] + bb[0]) / 2 - bb[0], 430), "1%", font=f, fill=CREAM)
    return im

def post_tex(): return T(60, 700, (96, 88, 78))
def plant_tex():
    w, h = 700, 1300; im = T(w, h); d = ImageDraw.Draw(im)
    d.polygon([(230, 950), (470, 950), (430, 1300), (270, 1300)], fill=(150, 96, 70), outline=INK); d.line([(230, 950), (470, 950)], fill=INK, width=9)
    for cx, cy, r in ((350, 520, 250), (200, 700, 170), (500, 720, 170), (350, 300, 180)): d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(74, 118, 92), outline=INK, width=8)
    return im

# ---- 画面の文字（上の札・下のテロップ） ----
def overlay(img, place, needle, lines, red, en_top="OUTLET", en_bot="ASK FIRST"):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 70, 150, W - 70, 400
    d.rectangle([x0 + 8, y0 + 10, x1 + 8, y1 + 10], fill=(150, 140, 124))
    d.rectangle([x0, y0, x1, y1], fill=CREAM, outline=INK, width=5); d.rectangle([x0 + 12, y0 + 12, x1 - 12, y1 - 12], outline=INK, width=2)
    d.text((x0 + 40, y0 + 34), place, font=font(SP, 54), fill=INK)
    d.text((x1 - 40, y0 + 52), en_top, font=font(GP, 22), fill=(120, 110, 96), anchor="ra")
    d.line([x0 + 40, y0 + 122, x1 - 40, y0 + 122], fill=INK, width=3)
    bx0, bx1, by = x0 + 40, x1 - 40, y0 + 172; seg = (bx1 - bx0) / 3
    for i, (c, jp, en) in enumerate(((GREEN, "セーフ", "SAFE"), (MUST, "グレー", "GRAY"), (RED, "アウト", "OUT"))):
        d.rectangle([bx0 + seg * i, by, bx0 + seg * (i + 1), by + 44], fill=c, outline=INK, width=3)
        d.text((bx0 + seg * (i + .5), by + 21), jp, font=font(SP, 30), fill=(255, 255, 255), anchor="mm")
    nx = bx0 + (bx1 - bx0) * needle
    d.polygon([(nx, by - 4), (nx - 20, by - 36), (nx + 20, by - 36)], fill=INK)
    d.line([nx, by + 46, nx, by + 62], fill=INK, width=5)
    # テロップ（明朝2行、色のつく語は1つ）
    f = font(SP, 76); y = 1420 if len(lines) == 2 else 1470
    for ln in lines:
        tw = d.textlength(ln, font=f); px = (W - tw) / 2
        d.rectangle([px - 30 + 6, y - 6 + 8, px + tw + 30 + 6, y + 104 + 8], fill=(120, 110, 96))
        d.rectangle([px - 30, y - 6, px + tw + 30, y + 104], fill=CREAM, outline=INK, width=4)
        if red and red in ln:
            a, b = ln.split(red, 1)
            d.text((px, y), a, font=f, fill=INK); xa = px + d.textlength(a, font=f)
            d.text((xa, y), red, font=f, fill=RED); d.text((xa + d.textlength(red, font=f), y), b, font=f, fill=INK)
        else: d.text((px, y), ln, font=f, fill=INK)
        y += 128
    d.text((W / 2, 1700), en_bot, font=font(GP, 22), fill=(110, 100, 88), anchor="mm")
    return img

def cut01():
    wall = Board(wall_tex(), back_tex(2000, 1700), 6.0, 5.1, (0, 0, 0), t=.08); wall.iswall = True; wall.noshadow = True
    op = outlet_plate()
    out = Board(op, back_tex(*op.size), .50, .725, (-.72, 1.02, .07), t=.03)
    hand = Board(hand_tex(), flat(hand_tex(), (112, 104, 94)), 2.1, 1.26, (.62, .80, .85), yaw=-6, t=.06)
    plant = Board(plant_tex(), flat(plant_tex(), (112, 104, 94)), 1.0, 1.86, (-1.85, .42, .6), yaw=10, t=.06)
    counter = Board(counter_tex(), counter_tex(), 6.0, 1.1, (0, -.55, 1.9), t=.08); counter.noshadow = True
    phone = Board(phone_tex(), flat(phone_tex(), (60, 56, 52)), .34, .65, (-1.0, .55, 2.05), yaw=24, t=.03); phone.noshadow = True
    cam = Cam(27, 5, 6.6, (-.25, 1.2, .2), 2000)
    return overlay(render([wall, out, hand, plant], cam, wall_z=0.04), "店の壁", .5, ["店のコンセントで充電したら", "どうなるのか"], "充電", en_bot="WHAT HAPPENS IF YOU CHARGE HERE")

def cut19():
    op = outlet_plate(); bs = []
    for x, lab, col in ((-1.25, "客用", GREEN), (0, "清掃用", RED), (1.25, "看板用", RED)):
        im = T(700, 900, (236, 230, 216)); d = ImageDraw.Draw(im); d.rectangle([0, 0, 699, 899], outline=INK, width=10)
        im.alpha_composite(op.resize((330, 478), Image.LANCZOS), (185, 211))
        b = Board(im, back_tex(700, 900, lab, col), .95, 1.22, (x, .95, 0), t=.05)
        p = Board(post_tex(), post_tex(), .09, .95, (x, 0, -.04), t=.05)
        bs += [p, b]
    cam = Cam(142, 9, 6.3, (0, 1.2, 0), 1900)
    return overlay(render(bs, cam), "コンセント 3つ", .5, ["コンセントの形は", "どれも同じに見える"], "同じ", en_bot="THEY ALL LOOK THE SAME FROM THE FRONT")

if __name__ == "__main__":
    os.makedirs("output/outlet", exist_ok=True)
    cut01().convert("RGB").save("output/outlet/ita_cut01.png")
    cut19().convert("RGB").save("output/outlet/ita_cut19.png")
    a, b = Image.open("output/outlet/ita_cut01.png"), Image.open("output/outlet/ita_cut19.png")
    s = Image.new("RGB", (W * 2 + 60, H), (40, 40, 40)); s.paste(a, (0, 0)); s.paste(b, (W + 60, 0)); s.resize((1110, 986)).save("output/outlet/ita_2cuts.jpg", quality=88)
