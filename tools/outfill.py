# outfill.py — 輪かくの中で玉がふえて、中から絵になる（縦のショート・中身でループ）
#   乗っている文脈（12/1 夜の調査）：「輪かくの中で玉が増えて、中から絵になる」リクエスト連載（12.7万回／4日、17秒）。12月なので、形は冬のもの3つ
#   まねたのは仕組みと見せ方（輪かく → 壁に当たるたび2倍 → 埋まる → 玉の色が絵の色に変わる → 輪かくにもどる）。絵・色・音・文字は自前
#   決まり：玉は輪かくの中をまっすぐ進み、壁ではね返る。壁に当たると2つに分かれる（分かれた直後 CD 秒は分かれない）。ますの数（NT）に達したら増えない。
#           そのあと、玉は1つずつ自分のますへ動き、色がそのますの絵の色に変わる。最後に、なめらかな絵に入れかわる
#   3つの絵（木 → おくりもの → 雪だるま）で 14 秒ずつ。3つめの絵が消えると、1つめの輪かくと玉1個にもどる（最後のコマ＝最初のコマ）
#   音：壁に当たった瞬間の音（材質 MAT）。玉が増えるほど、高く・こまかく（1秒に 2 → 9 回まで）。ますに入る間は小さく、絵になる瞬間に和音を下から上へ、消える時に低い1音
#   python3 tools/outfill.py [info|stills|all]   LANG_OUT=en で英語
import math, os, sys, pickle, hashlib
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "hollow")
SEG = 14.0; NPIC = 3; DUR = SEG * NPIC; NF = int(DUR * FPS)
T_GO, T_SET, T_REV, T_HOLD, T_OUT = .5, 8.6, 10.6, 11.4, 13.1     # 1つの絵の中の時刻：動きだす／ますへ向かう／なめらかな絵に入れかわる／見せる／消えはじめる
BR = 5.5; GRID = 11.5; V = 540.0; TFULL = 7.6; SUB = 2

# ---------- 絵（自前。2倍で描いて縮める） ----------
def _canvas(): return Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
def _fin(im): return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
def pic_tree():
    im = _canvas(); d = ImageDraw.Draw(im); S = 2; cx = 540
    d.rectangle([(cx - 46) * S, 1330 * S, (cx + 46) * S, 1450 * S], fill=(122, 84, 58, 255))
    for k, (yt, yb, hw) in enumerate([(640, 930, 190), (800, 1130, 255), (980, 1345, 320)]):
        g = (58 + 14 * k, 138 - 8 * k, 92 - 4 * k, 255); d.polygon([(cx * S, yt * S), ((cx + hw) * S, yb * S), ((cx - hw) * S, yb * S)], fill=g)
        d.polygon([(cx * S, yt * S), ((cx + hw) * S, yb * S), ((cx + hw * .25) * S, yb * S)], fill=(g[0] - 14, g[1] - 22, g[2] - 14, 255))
    st = [(cx + (62 if i % 2 == 0 else 27) * math.sin(i * math.pi / 5), 628 - (62 if i % 2 == 0 else 27) * math.cos(i * math.pi / 5)) for i in range(10)]; d.polygon([(x * S, y * S) for x, y in st], fill=(238, 196, 88, 255))
    for x, y, c in [(500, 860, (214, 84, 72)), (590, 900, (238, 196, 88)), (450, 1050, (238, 196, 88)), (560, 1020, (98, 150, 214)), (650, 1080, (214, 84, 72)), (400, 1260, (98, 150, 214)), (520, 1230, (214, 84, 72)), (640, 1270, (238, 196, 88)), (740, 1290, (98, 150, 214)), (330, 1300, (214, 84, 72))]:
        d.ellipse([(x - 19) * S, (y - 19) * S, (x + 19) * S, (y + 19) * S], fill=c + (255,))
    return _fin(im)
def pic_gift():
    im = _canvas(); d = ImageDraw.Draw(im); S = 2; cx = 540
    d.rounded_rectangle([(cx - 250) * S, 960 * S, (cx + 250) * S, 1420 * S], radius=18 * S, fill=(198, 70, 66, 255)); d.rectangle([(cx + 120) * S, 960 * S, (cx + 250) * S, 1410 * S], fill=(176, 58, 58, 255))
    d.rounded_rectangle([(cx - 280) * S, 850 * S, (cx + 280) * S, 980 * S], radius=18 * S, fill=(214, 86, 78, 255))
    d.rectangle([(cx - 44) * S, 850 * S, (cx + 44) * S, 1420 * S], fill=(238, 196, 88, 255)); d.rectangle([(cx - 250) * S, 1150 * S, (cx + 250) * S, 1226 * S], fill=(238, 196, 88, 255))
    for sg in (-1, 1):
        d.ellipse([(cx + sg * 120 - 110) * S, 690 * S, (cx + sg * 120 + 110) * S, 870 * S], fill=(238, 196, 88, 255)); d.ellipse([(cx + sg * 126 - 52) * S, 742 * S, (cx + sg * 126 + 52) * S, 826 * S], fill=(206, 160, 62, 255))
    d.ellipse([(cx - 50) * S, 790 * S, (cx + 50) * S, 880 * S], fill=(226, 180, 72, 255))
    return _fin(im)
def pic_snow():
    im = _canvas(); d = ImageDraw.Draw(im); S = 2; cx = 540
    d.ellipse([(cx - 250) * S, 1010 * S, (cx + 250) * S, 1460 * S], fill=(238, 240, 244, 255)); d.ellipse([(cx - 170) * S, 740 * S, (cx + 170) * S, 1070 * S], fill=(246, 247, 250, 255))
    d.rectangle([(cx - 150) * S, 716 * S, (cx + 150) * S, 760 * S], fill=(64, 66, 84, 255)); d.rounded_rectangle([(cx - 104) * S, 560 * S, (cx + 104) * S, 740 * S], radius=14 * S, fill=(64, 66, 84, 255)); d.rectangle([(cx - 104) * S, 690 * S, (cx + 104) * S, 722 * S], fill=(198, 70, 66, 255))
    d.rounded_rectangle([(cx - 176) * S, 1020 * S, (cx + 176) * S, 1082 * S], radius=26 * S, fill=(198, 70, 66, 255)); d.rounded_rectangle([(cx + 70) * S, 1050 * S, (cx + 134) * S, 1230 * S], radius=22 * S, fill=(214, 86, 78, 255))
    for sg in (-1, 1): d.ellipse([(cx + sg * 62 - 17) * S, 850 * S, (cx + sg * 62 + 17) * S, 884 * S], fill=(52, 54, 66, 255))
    d.polygon([(cx * S, 900 * S), ((cx + 96) * S, 930 * S), (cx * S, 958 * S)], fill=(232, 142, 70, 255))
    for y in (1170, 1260, 1350): d.ellipse([(cx - 20) * S, (y - 20) * S, (cx + 20) * S, (y + 20) * S], fill=(64, 66, 84, 255))
    return _fin(im)
PICS = [pic_tree(), pic_gift(), pic_snow()]
MASK = [(p[..., 3] > .5).astype(np.uint8) for p in PICS]
def prep(mk):
    sdf = cv2.distanceTransform(mk, cv2.DIST_L2, 5).astype(np.float32); g = cv2.GaussianBlur(sdf, (0, 0), 2.5); gy, gx = np.gradient(g); n = np.sqrt(gx ** 2 + gy ** 2) + 1e-6
    ys, xs = np.mgrid[0:int(H / GRID), 0:int(W / GRID)]; px = (xs + .5 + .5 * (ys % 2)) * GRID; py = (ys + .5) * GRID * .88   # ますは、互いちがいにつめる
    ok = (py < H - 1) & (px < W - 1); px, py = px[ok], py[ok]; ins = sdf[py.astype(int), px.astype(int)] > BR * .9; tg = np.stack([px[ins], py[ins]], 1).astype(np.float32)
    cn, _ = cv2.findContours(mk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return sdf, gx / n, gy / n, tg, max(cn, key=len)
PREP = [prep(m) for m in MASK]

def simulate(k, CD, assign=True):
    sdf, nx, ny, tg, _ = PREP[k]; NT = len(tg); rng = np.random.default_rng(20 + k)
    iy, ix = np.unravel_index(np.argmax(cv2.GaussianBlur(sdf, (0, 0), 30)), sdf.shape); pos = np.zeros((NT, 2), np.float32); vel = np.zeros((NT, 2), np.float32); cd = np.zeros(NT, np.float32); gen = np.zeros(NT, np.int16)
    pos[0] = (ix, iy); a0 = -1.05; vel[0] = (V * math.cos(a0), V * math.sin(a0)); n = 1; dt = 1 / (FPS * SUB); fr = []; cnt = []; hits = []
    nf = int((T_SET - T_GO) * FPS) + 1
    for fi in range(nf):
        h = 0
        for q in range(SUB):
            p = pos[:n]; p += vel[:n] * dt; xi = np.clip(p[:, 0].astype(int), 0, W - 1); yi = np.clip(p[:, 1].astype(int), 0, H - 1); d = sdf[yi, xi]; hit = d < BR
            if hit.any():
                idx = np.nonzero(hit)[0]; nn = np.stack([nx[yi[idx], xi[idx]], ny[yi[idx], xi[idx]]], 1); vn = (vel[idx] * nn).sum(1); m = vn < 0
                vel[idx[m]] -= 2 * vn[m, None] * nn[m]; pos[idx] += nn * (BR - d[idx])[:, None]; h += int(m.sum())
                sp = idx[m & (cd[idx] <= 0)]
                if len(sp) and n < NT:
                    sp = sp[: NT - n]; ang = rng.uniform(.35, .9, len(sp)) * rng.choice([-1, 1], len(sp)); c, s = np.cos(ang), np.sin(ang); v0 = vel[sp]
                    pos[n:n + len(sp)] = pos[sp]; vel[n:n + len(sp)] = np.stack([v0[:, 0] * c - v0[:, 1] * s, v0[:, 0] * s + v0[:, 1] * c], 1); gen[n:n + len(sp)] = gen[sp] + 1; gen[sp] += 1
                    cd[sp] = CD; cd[n:n + len(sp)] = CD; n += len(sp)
            cd[:n] -= dt
        fr.append(pos[:n].copy()); cnt.append(n); hits.append(h)
    if not assign: return np.array(cnt), NT
    from scipy.optimize import linear_sum_assignment
    P = fr[-1]; m = len(P); cost = ((P[:, None, :] - tg[None, :m, :]) ** 2).sum(2) if m <= NT else None; r, c = linear_sum_assignment(cost); dest = tg[c]
    return fr, np.array(cnt), np.array(hits), dest, gen[:m].copy(), NT
def load():
    key = hashlib.md5(open(__file__, encoding="utf-8").read().split("def load")[0].encode() ).hexdigest()[:10]; p = f"build_outfill/sim_{key}.pkl"; os.makedirs("build_outfill", exist_ok=True)
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    d = []
    for k in range(NPIC):                                                 # 分かれない時間 CD を、絵ごとに合わせる：ますが全部うまるのが TFULL 秒ごろになるように（2分法）
        lo, hi = .02, .8
        for _ in range(9):
            mid = (lo + hi) / 2; cnt, NT = simulate(k, mid, False); full = T_GO + np.argmax(cnt >= NT) / FPS if cnt[-1] >= NT else 99
            if full > TFULL: hi = mid
            else: lo = mid
        d.append(simulate(k, lo) + (lo,))
    pickle.dump(d, open(p, "wb")); return d
SIM = load()
PAL = np.array([(236, 120, 96), (240, 176, 84), (226, 210, 110), (128, 196, 140), (104, 178, 206), (136, 140, 220), (196, 128, 204)], np.float32) / 255   # 分かれた回数で色が変わる（つや消し）
def ball_cols(k):
    fr, cnt, hits, dest, gen, NT, CDK = SIM[k]; pic = PICS[k]; return PAL[gen % len(PAL)], pic[dest[:, 1].astype(int), dest[:, 0].astype(int), :3]
COLS = [ball_cols(k) for k in range(NPIC)]

# ---------- 音 ----------
def notes():
    out = []
    for k in range(NPIC):
        fr, cnt, hits, dest, gen, NT, CDK = SIM[k]; t0 = k * SEG; last = -9
        for fi in range(len(cnt)):
            t = T_GO + fi / FPS; lv = math.log2(max(1, cnt[fi])) / math.log2(NT); gap = 1 / (2 + 7 * lv)
            if hits[fi] and t - last >= gap: out.append((t0 + t, .12 + .8 * lv + (.0, .06, -.05)[len(out) % 3], .5 + .3 * lv)); last = t
        out += [(t0 + T_SET + .25 + .21 * j, .3 + .07 * j, .42) for j in range(7)]              # ますに入っていく間：小さく、だんだん高く
        out += [(t0 + T_REV + .08 * j, .2 + .22 * j, .8) for j in range(4)]                       # 絵になる瞬間：和音を下から上へ
        out += [(t0 + T_OUT, .15, .6)]                                                            # 絵が消えて、輪かくにもどる
    return out
def audio(path):
    A = T.Audio(DUR, lo=59, hi=90, mat=MAT, chord_len=SEG / 4)
    for t, u, v in notes(): A.hit(t, min(.98, max(0, u)), vel=v)
    return A.write(path)

# ---------- 絵を動かす ----------
BG = T.background(center=(W / 2, 1040))
def outline_layer(k):
    cn = PREP[k][4]; lay = np.zeros((H, W, 3), np.float32); cv2.polylines(lay, [cn], True, (1.0, .86, .6), 4, cv2.LINE_AA); return lay * .8 + cv2.GaussianBlur(lay, (0, 0), 7) * .35
OUTL = [outline_layer(k) for k in range(NPIC)]
Q1 = T.tr("壁に当たるたび、玉は2つに分かれる", "Every wall hit splits the ball in two"); Q2 = T.tr("中から、何の絵が出てくる？", "What picture appears from inside?")
def scene(k, tl):
    """絵 k の、頭から tl 秒の絵（文字なし）と、玉の数"""
    fr, cnt, hits, dest, gen, NT, CDK = SIM[k]; c0, c1 = COLS[k]; buf = BG.copy()
    oa = 1.0 if tl < T_REV else max(0.0, 1 - (tl - T_REV) / .6) if tl < T_OUT else 0.0
    if tl < T_SET:
        i = min(len(fr) - 1, max(0, int((tl - T_GO) * FPS))) if tl >= T_GO else 0; P = fr[i]; C = c0[:len(P)]; n = len(P)
    else:
        u = min(1.0, (tl - T_SET) / (T_REV - T_SET - .5)); e = u * u * (3 - 2 * u); P = fr[-1] * (1 - e) + dest * e; C = c0 * (1 - e) + c1 * e; n = len(P)
    pa = 1.0 if tl < T_REV else max(0.0, 1 - (tl - T_REV) / (T_HOLD - T_REV))                      # 玉 → なめらかな絵
    if pa > 0:
        lay = np.zeros((H, W, 3), np.uint8); al = np.zeros((H, W), np.uint8); Pi = np.round(P * 16).astype(np.int32); Ci = np.round(np.clip(C, 0, 1) * 255).astype(int)
        for (x, y), c in zip(Pi.tolist(), Ci.tolist()): cv2.circle(lay, (x, y), int(BR * 16), c, -1, cv2.LINE_AA, 4); cv2.circle(al, (x, y), int(BR * 16), 255, -1, cv2.LINE_AA, 4)
        a = (al.astype(np.float32) / 255 * pa)[..., None]; buf = buf * (1 - a) + lay.astype(np.float32) / 255 * a
    if tl >= T_REV:
        pic = PICS[k]; fa = min(1.0, (tl - T_REV) / (T_HOLD - T_REV)) * (1.0 if tl < T_OUT else max(0.0, 1 - (tl - T_OUT) / (SEG - T_OUT - .15))); a = pic[..., 3:4] * fa; buf = buf * (1 - a) + pic[..., :3] * a
    if oa > 0: buf = 1 - (1 - buf) * (1 - OUTL[k] * oa)
    return buf, n
def make_frame(fi):
    fi = fi % NF; t = fi / FPS; k = int(t // SEG); tl = t - k * SEG; buf, n = scene(k, tl)
    if tl > T_OUT:                                                          # 次の輪かくと、最初の玉が、うすく出てくる
        kn = (k + 1) % NPIC; nb, _ = scene(kn, 0.0); a = T.sstep(T_OUT + .2, SEG, tl); buf = buf * (1 - a) + np.maximum(buf * 0, nb) * a if tl > SEG - .16 else 1 - (1 - buf) * (1 - OUTL[kn] * a)
    def draw(d):
        T.fit_text(d, (W / 2, 190), Q1, 46, 840, (244, 244, 250, 255)); T.fit_text(d, (W / 2, 270), Q2, 56, 840, (255, 226, 122, 255))
        d.text((W / 2, 350), f"{k + 1} / {NPIC}", font=T.fnt(30, False), fill=(170, 176, 200, 255), anchor="mm")
        if tl < T_OUT: d.text((W / 2 - 14, 1600), T.tr("玉の数", "Balls"), font=T.fnt(38), fill=(196, 202, 224, 255), anchor="rm"); d.text((W / 2 + 10, 1598), f"{n:,}", font=T.fnt(68), fill=(244, 244, 250, 255), anchor="lm")
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "info":
        for k in range(NPIC):
            fr, cnt, hits, dest, gen, NT, CDK = SIM[k]; print(k, "ますの数", NT, "／ 最後の玉の数", cnt[-1], "／ 半分になる", round(T_GO + float(np.argmax(cnt >= NT / 2)) / FPS, 2), "秒 ／ 全部そろう", round(T_GO + float(np.argmax(cnt >= NT)) / FPS, 2) if cnt[-1] >= NT else "まだ", "／ 100個", round(T_GO + float(np.argmax(cnt >= 100)) / FPS, 2), "／ CD", round(CDK, 3))
        nt = notes(); ts = np.array([x[0] for x in nt]); print("音", len(nt), list(np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0])); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 3, 6, 8.5, 10, 11.5, 13.6, 20, 25.5, 39.5]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_outfill/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        print("ok"); sys.exit()
    os.makedirs("output", exist_ok=True); out = f"output/outfill1_{T.LANG}.mp4"; wav = f"build_outfill/a_{T.LANG}.wav"; audio(wav); T.encode(NF + 1, make_frame, wav, out); print(out, DUR, "秒")
