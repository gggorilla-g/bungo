# thumb_canontalk2_chara.py — 長尺「カノン進行とは」(s_kl_oJ5l1Y) の渋いサムネ a10 に、ずんだもんと四国めたんを足す（持ち主 12/20「サムネにずんだもんとあいつたいして」）
#   立ち絵は再配布できないので、本物は CI（.github/workflows/thumb_chara.yml）で復号して合成し、できた jpg だけを置く
#   作業場には立ち絵が無いので、手元では c1 のサムネから切り抜いた仮の絵で配置だけ確かめる（PREVIEW=1）
#   A：a10 そのまま、下の左右に2人（右下の再生時間の所は胴だけ）　B：文字を少し小さく上へ、2人を大きく
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import thumb_canontalk2_shibui as S

W, H = S.W, S.H
Z = "assets/enc/parts/指差し_2_0.png"; M = "assets/enc/parts_metan/驚き_1_0.png"
# めたんの差分は今の暗号化ファイルに入っていない。12/4 にこの作業場の出力に置いた絵（リポジトリの外）があれば、そちらを使う
LOCAL = {Z: "/mnt/user-data/outputs/thumb_canon2/zunda.png", M: "/mnt/user-data/outputs/thumb_canon2/metan.png"}
MAXW = 390   # 人物の幅の上限（「って何？」と額に重ならない）
OUTD = os.environ.get("OUTD", "build_thumb"); os.makedirs(OUTD, exist_ok=True)


def preview_cut(box):
    """c1 のサムネ（紺の地）から人物を切り抜く。配置を見るためだけの仮の絵"""
    im = Image.open("nazo/manual/long/canontalk2_thumb_c1.jpg").convert("RGB").resize((W, H)).crop(box)
    a = np.asarray(im).astype(np.float32); bg = np.array([27, 29, 41], np.float32)
    dist = np.sqrt(((a - bg) ** 2).sum(-1)); al = np.clip((dist - 18) * 6, 0, 255).astype(np.uint8)
    out = im.convert("RGBA"); out.putalpha(Image.fromarray(al)); return out.crop(out.getbbox())


def chara(path, h, crop=None, flip=False, pv=None):
    if not os.path.exists(path) and os.path.exists(LOCAL[path]): path, crop = LOCAL[path], (.56 if path == M else None)
    if os.path.exists(path):
        im = Image.open(path).convert("RGBA")
        a = im.getchannel("A").point(lambda v: 0 if v < 24 else v); im.putalpha(a)   # うすい透明の残りを消す（影が四角く出ていた）
        im = im.crop(im.getbbox())          # 先に人物の外形で切ってから
        if crop: im = im.crop((0, 0, im.width, int(im.height * crop))); im = im.crop(im.getbbox())   # 上から crop の割合（腰から上）
    else:
        im = preview_cut(pv)
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    k = min(h / im.height, MAXW / im.width); return im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)


def put(img, ch, x, y):
    """人物の下にうすい影を落として置く（地は暗い木なので、輪郭はそのまま）"""
    sh = Image.new("RGBA", ch.size, (0, 0, 0, 0)); sh.putalpha(ch.getchannel("A").point(lambda v: int(v * .55)))
    sh = Image.merge("RGBA", (*[Image.new("L", ch.size, 0)] * 3, sh.getchannel("A"))).filter(ImageFilter.GaussianBlur(14))
    img.paste(sh, (x + 10, y + 14), sh); img.paste(ch, (x, y), ch)


def make(kind):
    img = S.ground(); d = ImageDraw.Draw(img)
    if kind == "a":
        card = S.score_card(440, 152, (60, 300, 1860, 1080), warm=True); S.shadow_paste(img, card, (W - card.width) // 2, 500)
        S.kern(d, (W / 2, 296), "カノン進行", S.F(S.SERIF_K, 290, S.SKI), S.CREAM, [-86, -80, -33, -33])
        S.spaced(d, (W / 2, 458), "って何？", S.F(S.SERIF_K, 124, S.SKI), (225, 196, 140), -7, "ms")
        z = chara(Z, 420, .74, pv=(0, 300, 330, 720)); m = chara(M, 400, .74, pv=(1070, 380, 1280, 720))
        put(img, z, 10, H - z.height); put(img, m, W - m.width - 30, H - m.height)
    else:
        card = S.score_card(400, 138, (60, 300, 1860, 1080), warm=True); S.shadow_paste(img, card, (W - card.width) // 2, 520)
        S.kern(d, (W / 2, 262), "カノン進行", S.F(S.SERIF_K, 262, S.SKI), S.CREAM, [-78, -72, -30, -30])
        S.spaced(d, (W / 2, 418), "って何？", S.F(S.SERIF_K, 112, S.SKI), (225, 196, 140), -6, "ms")
        z = chara(Z, 460, .74, pv=(0, 300, 330, 720)); m = chara(M, 440, .74, pv=(1070, 380, 1280, 720))
        put(img, z, 0, H - z.height); put(img, m, W - m.width - 20, H - m.height)
    return img.convert("RGB")


if __name__ == "__main__":
    ims = {k: make(k) for k in ("a", "b")}
    for k, im in ims.items(): im.save(f"{OUTD}/canontalk2_thumb_chara_{k}.jpg", quality=92)
    sheet = Image.new("RGB", (W + 380, H * 2 + 20), (20, 20, 20))
    for i, im in enumerate(ims.values()):
        sheet.paste(im, (0, i * (H + 20))); sheet.paste(im.resize((360, 203), Image.LANCZOS), (W + 10, i * (H + 20)))
    sheet.save(f"{OUTD}/canontalk2_thumb_chara_sheet.jpg", quality=88); print("ok")
