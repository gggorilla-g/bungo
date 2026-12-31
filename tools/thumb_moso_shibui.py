import os
# thumb_moso_shibui.py — 妄想科学の長尺サムネを、カノン進行の長尺と同じ渋いテイストにそろえる（持ち主 12/5「妄想の全サムネをこのテイストにして」→「長尺」）
#   共通：暗い木の地、明朝（Noto Serif CJK JP）の生成りの大きい字＋淡い金の小さい字、主役は額か、つや消しの物。キャラなし。右下（再生時間）はあける
#   写真は NASA のパブリックドメイン（assets/planets/meta.json）。ほかは自分で描いた線と面
#   python3 tools/thumb_moso_shibui.py  → build_thumb/moso_shibui_<名前>.jpg と見本 sheet
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thumb_canontalk2_shibui as S

W, H, OUT = S.W, S.H, S.OUT
CREAM, GOLD, DIM = S.CREAM, (225, 196, 140), S.DIM
FB = lambda s: S.F(S.SERIF, s, S.SI)
FM = lambda s: S.F(S.SERIF_M, s, S.SMI)
LINE = (196, 176, 146)


def disc(name, d):
    """惑星の写真から丸い所だけを切り出し、少し落ち着いた色にして直径 d の丸にする"""
    im = Image.open(f"assets/planets/{name}.jpg").convert("RGB"); a = np.asarray(im).astype(np.float32).mean(2)
    ys, xs = np.where(a > 28); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); s = max(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; im = im.crop((int(cx - s / 2), int(cy - s / 2), int(cx + s / 2), int(cy + s / 2))).resize((d, d), Image.LANCZOS)
    im = ImageEnhance.Color(im).enhance(.75); im = ImageEnhance.Brightness(im).enhance(.92)
    m = Image.new("L", (d * 4, d * 4), 0); ImageDraw.Draw(m).ellipse([2, 2, d * 4 - 3, d * 4 - 3], fill=255); m = m.resize((d, d), Image.LANCZOS)
    return im, m


def put_disc(img, name, cx, cy, d):
    im, m = disc(name, d); sh = Image.new("RGBA", (d + 60, d + 60), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([30, 38, d + 30, d + 38], fill=(0, 0, 0, 140))
    sh = sh.filter(ImageFilter.GaussianBlur(12)); img.paste(sh, (int(cx - d / 2 - 30), int(cy - d / 2 - 30)), sh); img.paste(im, (int(cx - d / 2), int(cy - d / 2)), m)


def title(d, big, small, y_big, y_small, big_size=128, small_size=60):
    S.spaced(d, (W / 2, y_big), big, FB(big_size), CREAM, 10, "ms")
    if small: S.spaced(d, (W / 2, y_small), small, FM(small_size), GOLD, 8, "ms")


def tag(d, s):
    S.spaced(d, (W / 2, 62), s, FM(28), DIM, 6, "ms")


def solar():
    img = S.ground(); d = ImageDraw.Draw(img)
    title(d, "7惑星に移住", "してみた", 196, 290)
    items = [("mercury", 60), ("venus_hi", 86), ("mars", 70), ("jupiter_hi", 176), ("saturn", 270), ("uranus", 108), ("neptune", 104)]
    x = (W - (sum(w for _, w in items) + 36 * 6)) / 2
    for n, w in items:
        cx = x + w / 2
        if n == "saturn":
            sat = Image.open("assets/planets/saturn.jpg").convert("RGB"); sat = ImageEnhance.Color(sat).enhance(.75); h = int(w * sat.height / sat.width); sat = sat.resize((w, h), Image.LANCZOS)
            a_ = np.asarray(sat).astype(np.float32).mean(2); m = Image.fromarray(np.clip((a_ - 14) * 6, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6))
            img.paste(sat, (int(cx - w / 2), int(520 - h / 2)), m)
        else:
            put_disc(img, n, cx, 520, w)
        x += w + 36
    return img


def jidai():
    img = S.ground(); d = ImageDraw.Draw(img)
    title(d, "7つの時代に移住", "してみた", 196, 290, 116)
    x0, y0, w, h = 200, 350, 880, 290
    fr = Image.new("RGB", (w + 28, h + 28), (30, 22, 17)); ImageDraw.Draw(fr).rectangle([3, 3, w + 24, h + 24], outline=(120, 96, 66), width=2)
    S.shadow_paste(img, fr, x0 - 14, y0 - 14); d = ImageDraw.Draw(img)
    cols = [(96, 78, 60), (118, 92, 66), (84, 74, 62), (132, 104, 72), (104, 86, 68), (92, 82, 70), (122, 100, 76)]
    labs = ["5億年前", "3億年前", "2億年前", "6600万年前", "1万年前", "いま", "2億5000万年後"]
    rng = np.random.default_rng(3); yy = y0
    for i, (c, lb) in enumerate(zip(cols, labs)):
        hh = h / 7; pts = [(x0, yy)]
        top = [(x0 + k * w / 20, yy + rng.normal(0, 3)) for k in range(21)]; bot = [(x0 + k * w / 20, yy + hh + rng.normal(0, 3)) for k in range(20, -1, -1)]
        d.polygon(top + bot, fill=c); d.line(top, fill=(60, 46, 36), width=2)
        S.spaced(d, (x0 + 22, yy + hh / 2), lb, FM(22), (236, 222, 196), 2, "lm"); yy += hh
    return img


def laws():
    img = S.ground(); d = ImageDraw.Draw(img)
    title(d, "そろう法則", "7つ", 196, 290)
    bar_y, n = 360, 15; d.line([(250, bar_y), (1030, bar_y)], fill=LINE, width=3)
    for i in range(n):
        x = 290 + i * (700 / (n - 1)); L = 150 + 12 * i; ang = .32 * math.sin(i * .42)
        bx, by = x + L * math.sin(ang), bar_y + L * math.cos(ang)
        d.line([(x, bar_y), (bx, by)], fill=(150, 134, 110), width=2); r = 13
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=(222, 186, 120) if i % 5 == 0 else (206, 190, 160), outline=(90, 70, 50), width=2)
    return img


def shot_ground():
    """背景を動画のスクショに（持ち主 12/5「これは背景画像だけスクショに戻して」）。字と星の並びが読めるよう、暗くして少しぼかす"""
    im = Image.open("assets/merge_bg_shot.png").convert("RGB").crop((420, 330, 1500, 938)).resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(5)); im = ImageEnhance.Brightness(im).enhance(.36)
    a = np.asarray(im).astype(np.float32); y = np.linspace(0, 1, H)[:, None, None]; a *= (.55 + .45 * np.clip((y - .1) / .5, 0, 1))   # 上の字の所はもっと暗く
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def merge():
    img = shot_ground(); d = ImageDraw.Draw(img)
    tag(d, "睡眠用・作業用　30分"); title(d, "星が合体して", "太陽になるまで", 200, 296, 116, 62)
    seq = [("mercury", 40), ("mars", 52), ("venus_hi", 64), ("neptune", 82), ("jupiter_hi", 116)]
    x = 120
    for i, (n, dd) in enumerate(seq):
        put_disc(img, n, x, 520, dd); x += dd / 2 + 50 + (seq[i + 1][1] / 2 if i + 1 < len(seq) else 0)
        if i + 1 < len(seq): d = ImageDraw.Draw(img); S.spaced(d, (x - (seq[i + 1][1] / 2) - 25, 520), "+", FM(30), DIM, 0, "mm")
    d = ImageDraw.Draw(img); S.spaced(d, (x - 6, 520), "→", FM(40), GOLD, 0, "mm")
    sx, sr = x + 120, 110; sun = Image.new("RGBA", (sr * 2 + 80, sr * 2 + 80), (0, 0, 0, 0)); sd = ImageDraw.Draw(sun)
    for k in range(30, 0, -1): sd.ellipse([40 + sr - sr * k / 30, 40 + sr - sr * k / 30, 40 + sr + sr * k / 30, 40 + sr + sr * k / 30], fill=(int(200 + 30 * (1 - k / 30)), int(132 + 60 * (1 - k / 30)), int(60 + 50 * (1 - k / 30)), 255))
    img.paste(sun, (int(sx - sr - 40), int(520 - sr - 40)), sun)
    return img


def merge_big():
    """12/6 持ち主「睡眠用とかそっちをこれまでの感じで大きくして。実際のスクショのみでいいです」：
    背景は動画のスクショだけ（ぼかしを弱く、暗さは字の所だけ）。描き足した星の列と太陽はやめる。「睡眠用・作業用」を太い明朝で大きく、字間を詰める"""
    im = Image.open("assets/merge_bg_shot.png").convert("RGB").crop((436, 262, 1484, 852)).resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(1.2)); a = np.asarray(im).astype(np.float32)
    y = np.linspace(0, 1, H)[:, None, None]; a *= (.26 + .74 * np.clip((y - .42) / .40, 0, 1)) * .92
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    fk = lambda sz: S.F(S.SERIF_K, sz, S.SKI)

    def kern(xy, s, f, fill, gaps):
        w = sum(d.textlength(c, font=f) for c in s) + sum(gaps); x = xy[0] - w / 2
        for i, c in enumerate(s):
            d.text((x, xy[1]), c, font=f, fill=fill, anchor="ls"); x += d.textlength(c, font=f) + (gaps[i] if i < len(gaps) else 0)
    kern((W / 2, 238), "睡眠用・作業用", fk(176), CREAM, [-14, -14, -40, -40, -14, -14])
    kern((W / 2, 350), "星が合体して太陽になるまで　30分", fk(70), GOLD, [-4] * 15)
    return img


def ball30_big(src="assets/chordwood_long2_shot.png", lines_=None):
    """12/6 持ち主「これも同じようにしてみて」（LrN-gf_43WI、ボールの30分）：merge_big と同じ組み方。背景は動画の5分のコマ（assets/chordwood_long2_shot.png）だけ
    12/6「ボールの全貌は見せたい」：板の左右と下の台まで入るよう広く切り出す。字の所の暗さは弱め、字にやわらかい影
    12/6「カノンと30分の間はもうちょい詰めて」"""
    # 板の全体（上の柱の先から下の音名まで）が入るよう、コマをそのまま使う。ボールがばらついて2つの谷になる瞬間（6分56.8秒。12/6「もう少しばらつきのあるスクショがいい」。12/6「少しボールがずれてる感じの描写がいい」）。左右の説明の字だけ、となりの無地の列でうめる
    a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32).copy()
    fill = a.copy(); fill[:, 0:470] = a[:, 12:13]; fill[:, 1480:] = a[:, 1906:1907]
    m = Image.new("L", (1920, 1080), 0); md = ImageDraw.Draw(m)
    for r in ((30, 70, 470, 370), (30, 770, 470, 930), (1470, 840, 1900, 1010)): md.rectangle(r, fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(14))).astype(np.float32)[..., None] / 255
    a = a * (1 - m) + fill * m
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    im2 = Image.new("RGB", (W, H)); im2.paste(im.crop((0, 0, W, H - 60)), (0, 60)); im2.paste(im.crop((0, 0, W, 60)), (0, 0)); im = im2   # 高いボールが字にかからないよう、絵を少し下へ（下の「いまの和音」は切れる）
    a = np.asarray(im).astype(np.float32); y = np.linspace(0, 1, H)[:, None, None]; a *= (.62 + .38 * np.clip((y - .30) / .30, 0, 1))
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    fk = lambda sz: S.F(S.SERIF_K, sz, S.SKI)
    # 12/6「ボールが奏でるカノンの方を大きくしたい」：題を大きく、「作業用BGM 30分」は上に小さく
    lines = [((W / 2, 98), "作業用BGM 30分", fk(78), GOLD, [-8, -8, -2, 0, 0, -6, -4, -4]),
             ((W / 2, 244), "ボールが奏でるカノン", fk(132), CREAM, [-26, -16, -10, -8, -8, -8, -6, -30, -30])]
    lines = lines_(fk) if lines_ else lines

    def draw(d, ox, oy, col=None):
        for xy, s, f, fill, gaps in lines:
            w = sum(d.textlength(c, font=f) for c in s) + sum(gaps); x = xy[0] - w / 2 + ox
            for i, c in enumerate(s):
                d.text((x, xy[1] + oy), c, font=f, fill=col or fill, anchor="ls"); x += d.textlength(c, font=f) + (gaps[i] if i < len(gaps) else 0)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); draw(ImageDraw.Draw(sh), 0, 4, (0, 0, 0, 200)); sh = sh.filter(ImageFilter.GaussianBlur(10))
    img = Image.alpha_composite(img, sh); draw(ImageDraw.Draw(img), 0, 0)
    return img.convert("RGB")


def ball60_big():
    """12/6 持ち主「1時間の方は1時間耐久カノンボールにしておいて」（GSjFNzeI0Vk、ボールの音だけ1時間）：ball30_big と同じ組み方、同じ瞬間（6分56.8秒）"""
    return ball30_big("assets/chordwood_long4_shot.png", lambda fk: [
        ((W / 2, 98), "睡眠用・作業用", fk(78), GOLD, [-6, -6, -22, -22, -6, -6]),
        ((W / 2, 244), "1時間耐久カノンボール", fk(126), CREAM, [2, -6, -6, -8, -22, -30, -30, -16, -8, -12])])


def canonslope60(slow=False, endless=False, zura=False):
    """12/29 フルカノンの坂の1時間（canonlong）：ball60_big と同じ組み方（上に小さく「睡眠用・作業用」、下に大きく題。明朝・カタカナは詰める）。背景は tools/canonlong.py の75秒のコマを少し小さくして下へ寄せる"""
    import sys as _s; _s.path.insert(0, "tools")
    if zura:      # 12/31 ずらしカノン（canonendless.py SP=6：曲ぜんぶの坂に12小節ごとに玉1個。坂の上に玉5つの瞬間）
        os.environ.update(SP="6", NOSTR="1", STEM="1", BASS="1"); import canonendless as CE; L = CE.M; TT = 302.0; NBL = [b for b in range(len(L.ENT)) if 0 <= (TT - L.ENT[b]) % L.LOOP <= L.ONE]; TAU = {b: (TT - L.ENT[b]) % L.LOOP for b in NBL}
    elif endless:      # 12/30 エンドレス・カノン（canonfive.py の横長・終わらない版。坂の上に玉5つ）
        os.environ["LAND"] = "1"; os.environ["INF"] = "1"; import canonfive as C5; L = C5.M; TT = 40.0; NBL = [b for b in range(len(L.ENT)) if 0 <= (TT - L.ENT[b]) % L.LOOP <= L.ONE]; TAU = {b: (TT - L.ENT[b]) % L.LOOP for b in NBL}
    else:
        import canonlong as L; TT = 60.0; NBL = [0, 1, 2]; TAU = {b: TT - L.ENT[b] for b in NBL}
    NBL = sorted(NBL, key=lambda b: TAU[b]); fr = Image.fromarray(np.asarray(L.frame(round(TT * L.FPS)))[..., :3]); k = .62; fr = fr.resize((int(1920 * k), int(1080 * k)), Image.LANCZOS)
    bg = Image.new("RGB", (1920, 1080), fr.getpixel((3, 3))); mk = Image.new("L", fr.size, 0); ImageDraw.Draw(mk).rectangle((60, 60, fr.width - 60, fr.height - 1), fill=255); mk = mk.filter(ImageFilter.GaussianBlur(40)); bg.paste(fr, ((1920 - fr.width) // 2, 1080 - fr.height - 14), mk); im = bg.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32); y = np.linspace(0, 1, H)[:, None, None]; a *= (.55 + .45 * np.clip((y - .26) / .20, 0, 1)); a = np.clip(a * 1.12, 0, 255)
    img = Image.fromarray(a.astype(np.uint8)).convert("RGBA"); fk = lambda sz: S.F(S.SERIF_K, sz, S.SKI)
    # 12/29 持ち主「フルみたいな感じ入れたい。求めてるひとに伝えたい。あと追従感。3つの球とそれをむすぶ線はあしらいたい」→ 上の行を「全曲フル・1時間」に、玉3つと糸を大きく描き足す
    ox0, oy0, sc = (1920 - fr.width) // 2, 1080 - fr.height - 14, W / 1920; pts = []
    for b in NBL:
        x, y, z, al, e, gh = L.ball(TAU[b]); X, Y, _ = L.proj(x, y + L.RB, z); pts.append(((X * k + ox0) * sc, (Y * k + oy0) * sc))
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for i in range(0 if zura else len(pts) - (1 if endless else 0)): od.line([pts[i], pts[(i + 1) % len(pts)]], fill=(255, 240, 210, 225), width=3)
    img = Image.alpha_composite(img, ov); ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for b, (px, py) in zip(NBL, pts):      # 玉は動画と同じ絵（L.SPR）を大きくして置く
        sp = L.SPR[b]; sp = (np.clip(sp, 0, 1) * 255).astype(np.uint8) if sp.dtype != np.uint8 else sp; sp = Image.fromarray(sp, "RGBA").resize((22, 22), Image.LANCZOS); ov.paste(sp, (int(px - 11), int(py - 11)), sp)
    img = Image.alpha_composite(img, ov)
    lines = [
             ((W / 2, 204), "エンドレスカノン", fk(112), CREAM, [-16, -22, -20, -14, -22, -30, -22, 0]) if (zura and os.environ.get("ZHEAD") == "endless") else ((W / 2, 204), "ずらしカノン", fk(124), CREAM, [-12, -16, -8, -30, -22, 0]) if zura else ((W / 2, 204), "エンドレス・カノン", fk(104), CREAM, [-16, -22, -20, -12, -34, -40, -24, -18, 0]) if endless else (((W / 2, 204), "スローカノン", fk(124), CREAM, [-26, -14, -4, -30, -22, 0]) if slow else ((W / 2, 204), "カノンの坂", fk(136), CREAM, [-30, -22, -14, -8, -10]))]      # 「カノンの渦巻きとか」→「カノンの板でいいや」（動画の題は「坂」なので坂にした）。「睡眠用とか作業用とか」も上の行に      # 持ち主「カノンの渦巻きとか、なんか」      # 12/29「カノンの坂ってタイトルどうにかならんかね。あと英語のあしらいも入れて球は小さくていい」→ 曲名を大きく、英語を小さくそえる、玉は小さく
    def draw(d, ox, oy, col=None):
        for xy, s_, f, fill, gaps in lines:
            w = sum(d.textlength(c, font=f) for c in s_) + sum(gaps); x = xy[0] - w / 2 + ox
            for i, c in enumerate(s_):
                d.text((x, xy[1] + oy), c, font=f, fill=col or fill, anchor="ls"); x += d.textlength(c, font=f) + (gaps[i] if i < len(gaps) else 0)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); draw(ImageDraw.Draw(sh), 0, 4, (0, 0, 0, 200)); sh = sh.filter(ImageFilter.GaussianBlur(10))
    img = Image.alpha_composite(img, sh); draw(ImageDraw.Draw(img), 0, 0)
    d = ImageDraw.Draw(img)      # 12/29「枠っぽくして情報入れる」→「サムネ全体をフレーム化するみたいな」：全体を細い金の枠でかこみ、枠の線の上に情報をのせる（上＝日本語、下＝英語）
    M = 36; d.rectangle((M, M, W - M, H - M), outline=GOLD, width=2); d.rectangle((M + 7, M + 7, W - M - 7, H - M - 7), outline=(120, 98, 62), width=1)
    def on_line(txt, f, y, gaps=None, col=GOLD, sp=0):
        gaps = gaps or []; w = sum(d.textlength(c, font=f) for c in txt) + sum(gaps) + sp * (len(txt) - 1); x = W / 2 - w / 2; d.rectangle((x - 22, y - 12, x + w + 22, y + 12), fill=img.getpixel((int(x - 40), int(min(H - 4, max(3, y + (16 if y < H / 2 else -16))))))[:3])
        for i, c in enumerate(txt): d.text((x, y), c, font=f, fill=col, anchor="lm"); x += d.textlength(c, font=f) + (gaps[i] if i < len(gaps) else 0) + sp
    if zura and os.environ.get("ZHEAD") == "endless": on_line("睡眠用・作業用  12小節ごとに1玉  1時間", fk(40), M + 2, [3, 3, -8, -8, 3, 3, 0, 0, 0, 0, 0, 0, 0, -2, -2, -2, 0, 0, 0, 0, 3, 3])
    elif zura: on_line("睡眠用・作業用  12小節ずらし  1時間", fk(40), M + 2, [3, 3, -8, -8, 3, 3, 0, 0, 0, 0, 0, 0, -2, -2, -2, 0, 0, 0, 3, 3])
    elif endless: on_line("睡眠用・作業用  終わらない  1時間", fk(40), M + 2, [3, 3, -8, -8, 3, 3, 0, 0, 0, 0, -2, -2, -2, 0, 0, 0, 3, 3])
    elif slow: on_line("睡眠用・作業用  ゆっくり  1時間", fk(40), M + 2, [3, 3, -8, -8, 3, 3, 0, 0, 0, -3, -3, -3, 0, 0, 0, 3, 3])
    else: on_line("睡眠用・作業用  全曲フル  1時間", fk(40), M + 2, [3, 3, -8, -8, 3, 3, 0, 0, 0, 3, 0, -7, 0, 0, 0, 3, 3])      # 「全曲とフルの間のカーニングがキモい」→ 曲とフの間をあけ、フとルを詰める
    on_line("SAME SLOPE  ·  FIVE BALLS  ·  TWELVE BARS APART" if zura else "SAME SLOPE  ·  FIVE BALLS  ·  IT NEVER ENDS" if endless else "SAME SLOPE  ·  THREE BALLS  ·  SLOWER TEMPO" if slow else "SAME SLOPE  ·  THREE BALLS  ·  TWO BARS APART", S.F(S.SERIF_K, 22, S.SKI), H - M - 3, col=(214, 196, 160), sp=3)
    # 12/29「あんがいいいね。あとはバランスとって英語増やして英語のジャンプ率少し高めて」→ 英語に大小の差をつける（曲名を大きく、説明を小さく）。左右の枠の線にも縦に小さく
    def spaced(txt, f, y, col, sp):
        w = sum(d.textlength(c, font=f) for c in txt) + sp * (len(txt) - 1); x = W / 2 - w / 2
        for c in txt: d.text((x, y), c, font=f, fill=col, anchor="ls"); x += d.textlength(c, font=f) + sp
    spaced("ENDLESS CANON" if (zura and os.environ.get("ZHEAD") == "endless") else "SHIFTED CANON" if zura else "ENDLESS CANON" if endless else "SLOW  PACHELBEL'S CANON" if slow else "PACHELBEL'S CANON", S.F(S.SERIF_K, 50, S.SKI), 282, (236, 220, 184, 255), 7)
    spaced("PACHELBEL'S CANON  ·  1 HOUR  ·  A NEW BALL EVERY 12 BARS" if zura else "PACHELBEL'S CANON  ·  1 HOUR  ·  A NEW BALL EVERY TWO BARS" if endless else "SLOW VERSION  ·  1 HOUR  ·  11 LOOPS" if slow else "FULL VERSION  ·  1 HOUR  ·  18 LOOPS", S.F(S.SERIF_K, 19, S.SKI), 312, (196, 178, 144, 255), 4)
    def side(txt, xc, ang):
        f = S.F(S.SERIF_K, 17, S.SKI); w = int(sum(d.textlength(c, font=f) for c in txt) + 4 * (len(txt) - 1)); t = Image.new("RGBA", (w + 44, 30), img.getpixel((xc + (30 if xc < W / 2 else -30), H // 2))[:3] + (255,)); td = ImageDraw.Draw(t); x = 22
        for c in txt: td.text((x, 15), c, font=f, fill=(196, 178, 144, 255), anchor="lm"); x += td.textlength(c, font=f) + 4
        t = t.rotate(ang, expand=True); img.paste(t, (int(xc - t.width / 2), int(H / 2 - t.height / 2)))
    side("FIVE BALLS FOLLOW ONE ANOTHER" if (endless or zura) else "THREE BALLS FOLLOW ONE ANOTHER", M + 3, 90); side("THE SAME TUNE, TWELVE BARS LATER" if zura else "ONE IN, ONE OUT, EVERY TWO BARS" if endless else "EACH ENTERS TWO BARS LATER", W - M - 4, -90)
    return img.convert("RGB")

def canonzurashi60():
    # 12/31 持ち主「サムネはエンドレスカノンでタイトルでそのことがわかるように」→ ZHEAD=endless で大きい題だけ「エンドレスカノン」に（絵は同じ）
    # 12/31 持ち主「今回のはエンドレスというかむしろズラしの方がメインでは」「任せる」→ 大きい題を「ずらしカノン」に。カタカナの部分だけ強く詰める
    return canonslope60(zura=True)

def canonendless60():
    # 12/30 持ち主「エンドレス・カノンですね」→ 長尺の大きい題。カタカナは1字ずつ詰める
    return canonslope60(endless=True)

def canonslow60():
    # 12/30「ロとーを少し詰まりすぎないように」→ ロとーの間を -30 から -14 に
    # 12/30 スロー版（1拍1.5秒）の1時間。持ち主「スローはもっと表に出したいね」→ 大きい題を「スローカノン」に、英語の大きい行にも SLOW
    return canonslope60(True)

def obs():
    img = S.ground(); d = ImageDraw.Draw(img)
    tag(d, "睡眠用・ささやき"); title(d, "今夜の観測", "第1夜", 200, 294)
    sat = Image.open("assets/planets/saturn.jpg").convert("RGB"); w, h = 700, 300
    sat = sat.crop((0, int(sat.height * .06), sat.width, int(sat.height * .94))).resize((w, h), Image.LANCZOS)
    sat = ImageEnhance.Color(sat).enhance(.7); sat = ImageEnhance.Brightness(sat).enhance(.95)
    fr = Image.new("RGB", (w + 28, h + 28), (30, 22, 17)); ImageDraw.Draw(fr).rectangle([3, 3, w + 24, h + 24], outline=(120, 96, 66), width=2); fr.paste(sat, (14, 14))
    S.shadow_paste(img, fr, (W - fr.width) // 2, 352)
    return img


def ball60():
    """ボールの音だけ1時間（持ち主 12/5「オリジナルカノンは1時間にしときますか」）。主役は板の1コマを額に"""
    img = S.ground(); d = ImageDraw.Draw(img)
    tag(d, "作業用・勉強用　1時間"); title(d, "落ちるボールのカノン", "アレンジなし", 196, 290, 96)
    B = np.load("build_chordwood_long/base.npy", mmap_mode="r"); fr = Image.fromarray(np.asarray(B[150])).crop((300, 300, 1620, 1027)).resize((600, 330), Image.LANCZOS)
    fr = ImageEnhance.Color(fr).enhance(.9)
    card = Image.new("RGB", (fr.width + 28, fr.height + 28), (30, 22, 17)); ImageDraw.Draw(card).rectangle([3, 3, fr.width + 24, fr.height + 24], outline=(120, 96, 66), width=2); card.paste(fr, (14, 14))
    S.shadow_paste(img, card, (W - card.width) // 2, 342)
    return img


if __name__ == "__main__":
    if len(sys.argv) > 1:
        im = globals()[sys.argv[1]](); im.save(f"{OUT}/moso_shibui_{sys.argv[1]}.jpg", quality=92); print("ok"); sys.exit()
    ims = {"solar": solar(), "jidai": jidai(), "laws": laws(), "merge": merge(), "obs": obs()}
    for k, im in ims.items(): im.save(f"{OUT}/moso_shibui_{k}.jpg", quality=92)
    sheet = Image.new("RGB", (W + 380, (H // 2 + 10) * len(ims)), (20, 20, 20))
    for i, (k, im) in enumerate(ims.items()):
        sheet.paste(im.resize((W // 2, H // 2), Image.LANCZOS), (0, i * (H // 2 + 10))); sheet.paste(im.resize((360, 203), Image.LANCZOS), (W // 2 + 20, i * (H // 2 + 10)))
    sheet.save(f"{OUT}/moso_shibui_sheet.jpg", quality=86); print("ok")
