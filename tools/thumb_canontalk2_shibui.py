# thumb_canontalk2_shibui.py — 長尺「カノン進行とは」(s_kl_oJ5l1Y) のサムネを、30分版ボールのサムネのように渋くする（持ち主 12/5）
#   暗い木の色の地、明朝の落ち着いた文字、つや消し。主役は本家の楽譜（assets/canon_img/manuscript.jpg、パブリックドメイン）を額に入れて置く
#   A：上に文字、下に額（ボールの30分版 C と同じ組み方）　B：左に文字、右に額、右下は空ける
#   python3 tools/thumb_canontalk2_shibui.py  → build_thumb/canon_shibui_{a,b}.jpg と見本 sheet
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

W, H = 1280, 720
OUT = "build_thumb"; os.makedirs(OUT, exist_ok=True)
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
SERIF_M = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Medium.ttc"
GOTH = "bigface/fonts/ZenKakuGothicNew-Medium.ttf"
F = lambda p, s, i=0: ImageFont.truetype(p, s, index=i)
JP = 0  # ttc の中の日本語の番号は下で探す


def jp_index(path):
    for i in range(10):
        try:
            f = ImageFont.truetype(path, 20, index=i)
            if "JP" in " ".join(f.getname()):
                return i
        except Exception:
            break
    return 0


SERIF_K = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
SI, SMI, SKI = jp_index(SERIF), jp_index(SERIF_M), jp_index(SERIF_K)
CREAM, GOLD, DIM = (240, 228, 205), (222, 186, 120), (176, 160, 138)


def ground():
    """暗い木の地：縦の木目をうっすら、まん中を少し明るく、つや消し"""
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.array([44, 33, 26], np.float32)
    grain = (np.sin(x / 9.0 + np.sin(y / 140.0) * 3) * .5 + np.sin(x / 2.3) * .2) * 3.5
    lit = 1 + .28 * np.exp(-(((x - W / 2) / 620) ** 2 + ((y - H * .55) / 420) ** 2))
    img = base[None, None, :] * lit[..., None] + grain[..., None] + rng.normal(0, 2.2, (H, W, 1))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def score_card(w, h, crop, warm=False):
    """本家の楽譜を、少し暗いセピアにして額に入れる"""
    m = Image.open("assets/canon_img/manuscript.jpg").convert("RGB").crop(crop).resize((w, h), Image.LANCZOS)
    m = ImageEnhance.Color(m).enhance(.55); m = ImageEnhance.Brightness(m).enhance(.86); m = ImageEnhance.Contrast(m).enhance(1.12)
    tint = Image.new("RGB", m.size, (120, 92, 60)); m = Image.blend(m, tint, .16)
    if warm: m = Image.blend(ImageEnhance.Brightness(m).enhance(.86), Image.new("RGB", m.size, (168, 140, 104)), .14)
    fr = Image.new("RGB", (w + 28, h + 28), (30, 22, 17)); ImageDraw.Draw(fr).rectangle([3, 3, w + 24, h + 24], outline=(120, 96, 66), width=2)
    fr.paste(m, (14, 14)); return fr


def shadow_paste(img, card, x, y):
    sh = Image.new("RGBA", (card.width + 80, card.height + 80), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([40, 48, card.width + 40, card.height + 48], fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(18)); img.paste(sh, (x - 40, y - 40), sh); img.paste(card, (x, y))


def spaced(d, xy, s, font, fill, sp, anchor="la"):
    """字の間を少しあけて書く"""
    w = sum(d.textlength(c, font=font) for c in s) + sp * (len(s) - 1)
    x, y = xy
    if anchor[0] == "m": x -= w / 2
    for c in s:
        d.text((x, y), c, font=font, fill=fill, anchor="l" + anchor[1]); x += d.textlength(c, font=font) + sp
    return w


def make_a():
    # Codex の評価（12/5）で直した：上の小さい一行を外す、「って何？」を大きく明るく、額を小さくして下をあける、紙をベージュに
    img = ground(); d = ImageDraw.Draw(img)
    card = score_card(680, 296, (60, 300, 1860, 1080), warm=True); shadow_paste(img, card, (W - card.width) // 2, 356)
    spaced(d, (W / 2, 190), "カノン進行", F(SERIF, 140, SI), CREAM, 10, "ms")
    spaced(d, (W / 2, 290), "って何？", F(SERIF_M, 62, SMI), (225, 196, 140), 8, "ms")
    return img


def make_a3():
    # 持ち主 12/5「って何？まで大きくしましょうか」：「カノン進行って何？」を同じ大きさで1行に
    img = ground(); d = ImageDraw.Draw(img)
    card = score_card(680, 296, (60, 300, 1860, 1080), warm=True); shadow_paste(img, card, (W - card.width) // 2, 340)
    f = F(SERIF, 116, SI); sp = 6
    w1 = sum(d.textlength(c, font=f) for c in "カノン進行") + sp * 5; w2 = sum(d.textlength(c, font=f) for c in "って何？") + sp * 3
    x0 = (W - (w1 + w2)) / 2
    spaced(d, (x0, 230), "カノン進行", f, CREAM, sp, "ls"); spaced(d, (x0 + w1, 230), "って何？", f, (225, 196, 140), sp, "ls")
    return img


def make_a4():
    # 持ち主 12/5「カノン進行の部分をもっと大きく太い明朝体にして」：A のまま、「カノン進行」だけ Noto Serif CJK Black・168 に
    img = ground(); d = ImageDraw.Draw(img)
    card = score_card(640, 270, (60, 300, 1860, 1080), warm=True); shadow_paste(img, card, (W - card.width) // 2, 384)
    spaced(d, (W / 2, 222), "カノン進行", F(SERIF_K, 168, SKI), CREAM, 10, "ms")
    spaced(d, (W / 2, 318), "って何？", F(SERIF_M, 62, SMI), (225, 196, 140), 8, "ms")
    return img


def make_a5():
    # 持ち主 12/5「もっと大きくていい」：「カノン進行」を Black・212 に。額はさらに小さく下へ
    img = ground(); d = ImageDraw.Draw(img)
    card = score_card(580, 232, (60, 300, 1860, 1080), warm=True); shadow_paste(img, card, (W - card.width) // 2, 420)
    spaced(d, (W / 2, 258), "カノン進行", F(SERIF_K, 212, SKI), CREAM, 6, "ms")
    spaced(d, (W / 2, 356), "って何？", F(SERIF_M, 62, SMI), (225, 196, 140), 8, "ms")
    return img


def make_a6():
    # 持ち主 12/5「トラッキング詰めてもっとおっきく」：「カノン進行」を Black・262、字の間を -30 に。額はさらに小さく
    img = ground(); d = ImageDraw.Draw(img)
    card = score_card(540, 200, (60, 300, 1860, 1080), warm=True); shadow_paste(img, card, (W - card.width) // 2, 446)
    spaced(d, (W / 2, 290), "カノン進行", F(SERIF_K, 262, SKI), CREAM, -30, "ms")
    spaced(d, (W / 2, 384), "って何？", F(SERIF_M, 62, SMI), (225, 196, 140), 8, "ms")
    return img


def make_a7():
    # 持ち主 12/5「って何？も太く大きく」：a6 の「って何？」を Black・112 に。額はさらに小さく下へ
    img = ground(); d = ImageDraw.Draw(img)
    card = score_card(480, 168, (60, 300, 1860, 1080), warm=True); shadow_paste(img, card, (W - card.width) // 2, 486)
    spaced(d, (W / 2, 280), "カノン進行", F(SERIF_K, 262, SKI), CREAM, -30, "ms")
    spaced(d, (W / 2, 432), "って何？", F(SERIF_K, 112, SKI), (225, 196, 140), -6, "ms")
    return img


def kern(d, xy, s, font, fill, gaps):
    """字ごとに間を変えて、まん中そろえ・ベースラインで書く（gaps は字と字のあいだの px、len(s)-1 個）"""
    w = sum(d.textlength(c, font=font) for c in s) + sum(gaps); x, y = xy[0] - w / 2, xy[1]
    for i, c in enumerate(s):
        d.text((x, y), c, font=font, fill=fill, anchor="ls"); x += d.textlength(c, font=font) + (gaps[i] if i < len(gaps) else 0)


def make_a8():
    # 持ち主 12/5「カとノのあいだをとくにつめて」：a7 の「カ」と「ノ」の間だけ大きくつめる（ほかは -30 のまま）
    img = ground(); d = ImageDraw.Draw(img)
    card = score_card(480, 168, (60, 300, 1860, 1080), warm=True); shadow_paste(img, card, (W - card.width) // 2, 486)
    kern(d, (W / 2, 280), "カノン進行", F(SERIF_K, 262, SKI), CREAM, [-78, -30, -30, -30])
    spaced(d, (W / 2, 432), "って何？", F(SERIF_K, 112, SKI), (225, 196, 140), -6, "ms")
    return img


def make_a9():
    # 持ち主 12/5「ノとンの間も詰めて」：a8 に加えて「ノ」と「ン」の間もつめる
    img = ground(); d = ImageDraw.Draw(img)
    card = score_card(480, 168, (60, 300, 1860, 1080), warm=True); shadow_paste(img, card, (W - card.width) // 2, 486)
    kern(d, (W / 2, 280), "カノン進行", F(SERIF_K, 262, SKI), CREAM, [-78, -72, -30, -30])
    spaced(d, (W / 2, 432), "って何？", F(SERIF_K, 112, SKI), (225, 196, 140), -6, "ms")
    return img


def make_a10():
    # 持ち主 12/5「もうちょっとだけ全体大きく」：a9 を約1.1倍（字の間も同じ比で）。額は少し小さく
    img = ground(); d = ImageDraw.Draw(img)
    card = score_card(440, 152, (60, 300, 1860, 1080), warm=True); shadow_paste(img, card, (W - card.width) // 2, 500)
    kern(d, (W / 2, 296), "カノン進行", F(SERIF_K, 290, SKI), CREAM, [-86, -80, -33, -33])
    spaced(d, (W / 2, 458), "って何？", F(SERIF_K, 124, SKI), (225, 196, 140), -7, "ms")
    return img


def make_b():
    img = ground(); d = ImageDraw.Draw(img)
    card = score_card(560, 470, (80, 280, 1300, 1300)); shadow_paste(img, card, 640, 92)
    spaced(d, (86, 110), "ポップスの", F(SERIF_M, 30, SMI), DIM, 6)
    spaced(d, (86, 154), "ゴッドファーザー", F(SERIF_M, 30, SMI), DIM, 6)
    spaced(d, (80, 250), "カノン", F(SERIF, 132, SI), CREAM, 10)
    spaced(d, (80, 410), "進行", F(SERIF, 132, SI), CREAM, 10)
    spaced(d, (88, 590), "って何？", F(SERIF_M, 52, SMI), GOLD, 8)
    d.line([(86, 206), (380, 206)], fill=(120, 96, 66), width=2)
    return img


if __name__ == "__main__":
    ims = {"a": make_a(), "a3": make_a3(), "a4": make_a4(), "a5": make_a5(), "a6": make_a6(), "a7": make_a7(), "a8": make_a8(), "a9": make_a9(), "a10": make_a10(), "b": make_b()}
    for k, im in ims.items(): im.save(f"{OUT}/canon_shibui_{k}.jpg", quality=92)
    sheet = Image.new("RGB", (W + 380, H * len(ims) + 20 * len(ims)), (20, 20, 20))
    for i, (k, im) in enumerate(ims.items()):
        sheet.paste(im, (0, i * (H + 20))); sm = im.resize((360, 203), Image.LANCZOS); sheet.paste(sm, (W + 10, i * (H + 20)))
    sheet.save(f"{OUT}/canon_shibui_sheet.jpg", quality=88); print("ok")
