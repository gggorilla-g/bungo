# mergetri.py — 同じ星が3つ重なると、1つ大きい星になる。月を何個落とすと、太陽になる？（backlog の G2。mergecol の続き）
#   mergecol（2つで合体・512個）から変えたもの＝決まり：3つで合体（3倍ずつ）。2つ並んで3つめを待つので、管が口の近くまで積み上がる
#   しくみ：月が1個ずつ落ちる。同じ星が3つ重なると1つ大きい星（月→水星→火星→地球→海王星→木星→太陽）。
#           管に残っている星は、落とした数を3進数で書いたもの（上の列の点）。728個めで全部の星が2つずつ＝いちばん高い。729個めで全部が1つになる
#   速さ：数が3倍になるたびに、落とす速さもおよそ3倍（1秒に 1.4 → 2.7 → 6.9 → 19 → 54 個）
#   音：合体の瞬間にだけ1音（材質は MAT）。大きい合体ほど高く強い。1秒に5回をこえる速い合体は鳴らさない（どの段でも1秒に3〜4音）。
#       合体の型なので、少しのエコーと裏の低い持続音（カノン進行の根音）を足す（持ち主 11/27）。検査は --echo
#   python3 tools/mergetri.py [info|stills|all]     LANG_OUT=en で英語。ループは、書き出したあと tools/loopify.py
import math, os, sys
from collections import deque
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

# 星の絵は mergecol.py と同じもの。先頭の「星」の部分だけを読みこむ（全体を import すると、mergecol の音と絵の書き出しが走るため）
_ns = {"__name__": "mergecol_stars"}
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mergecol.py"), encoding="utf-8").read().split("# ---------- 時間割")[0], _ns)

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "wood")
KIDX = [0, 1, 2, 4, 5, 8, 9]; NL = 7                                   # mergecol の星の番号（月・水星・火星・地球・海王星・木星・太陽）
NAMES = T.tr(["月", "水星", "火星", "地球", "海王星", "木星", "太陽"], ["Moon", "Mercury", "Mars", "Earth", "Neptune", "Jupiter", "Sun"])
RAD = [20.0, 26.0, 32.0, 40.0, 48.0, 59.0, 124.0]                      # 728個め（全部が2つずつ）の高さ＝4×225＝900px。管は 946px
GLOWC = [_ns["GLOW"][k] for k in KIDX]
def spr(l, r=None): return _ns["sprite"](KIDX[l], RAD[l] if r is None else r)   # 色に濃さをかけ済みの RGBA

# ---------- 時間割 ----------
NDROP = 729; STG = [None, 4.2, 6.6, 7.8, 8.4, 9.0]
TL = {1: .6, 2: 1.35, 3: 2.1}; DI = {1: .75, 2: .75, 3: .75}; t0 = 2.1; STAGE_END = [2.1]
for s in range(1, 6):
    cnt = 2 * 3 ** s; di = STG[s] / cnt
    for q in range(1, cnt + 1): TL[3 ** s + q] = t0 + q * di; DI[3 ** s + q] = di
    t0 += STG[s]; STAGE_END.append(t0)
T728 = TL[728]; TL[729] = T728 + 1.5; DI[729] = 1.0                    # 最後の1個の前に、ひと呼吸
FIN = [.16, .18, .20, .24, .28, .34]                                   # 最後の1個：下の段ほどゆっくり合体していく
def dm(n, j): return FIN[j - 1] if n == NDROP else min(.11, .3 * 3 ** j * DI[n])

# ---------- 出来事 ----------
ents = []      # [段, 生まれた時刻, 消える時刻, 沈み方 (相手, はじめ, おわり, 何個ぶん上から) か None]
merges = []    # (時刻, できた段, 何個め, その段の何回め, できた星の番号)
cur = [[] for _ in range(NL)]; cntl = [0] * NL
for n in range(1, NDROP + 1):
    ents.append([0, TL[n], 1e9, None]); casc = len(ents) - 1; tm = TL[n]; lv = 0
    while len(cur[lv]) == 2:
        d = dm(n, lv + 1); a, b = cur[lv]; ents[b][3] = (a, tm, tm + d, 1); ents[casc][3] = (a, tm, tm + d, 2); tm += d
        for i in (a, b, casc): ents[i][2] = tm
        cur[lv] = []; lv += 1; ents.append([lv, tm, 1e9, None]); casc = len(ents) - 1; merges.append((tm, lv, n, cntl[lv], casc)); cntl[lv] += 1
    cur[lv].append(casc)
TSUN = merges[-1][0]; DUR = TSUN + 4.4; NF = int(DUR * FPS)
EB = np.array([e[1] for e in ents]); order = np.argsort(EB, kind="stable")
FIRST = {}
for tm, lv, n, q, i in merges: FIRST.setdefault(lv, tm)

# ---------- 置き場所 ----------
CX, YB, YNOZ, HW = 540, 1420, 474, 138
RX0, RY0, RW, RH = CX - 176, YNOZ, 352, 1446 - YNOZ
def stack(t, act):
    """t の時点で管にある星を下から。[(番号, 段, 中心のy)]、いちばん上の y"""
    a = sorted((i for i in act if ents[i][1] <= t < ents[i][2]), key=lambda i: (-ents[i][0], ents[i][1])); out = []; base = float(YB); pos = {}
    for i in a:
        k, b, d, sk = ents[i]; r = RAD[k]
        if sk is not None and t >= sk[1] and sk[0] in pos:
            f = min(1.0, (t - sk[1]) / max(1e-6, sk[2] - sk[1])); f = f * f * (3 - 2 * f); y = pos[sk[0]] - sk[3] * 2 * r * (1 - f)   # 下の同じ星へ沈む
        else: y = base - r
        pos[i] = y; base = min(base, y - r); out.append((i, k, y))
    return out, base
class Act:
    def __init__(s): s.p = 0; s.a = set()
    def upto(s, t):
        while s.p < len(order) and EB[order[s.p]] <= t: s.a.add(int(order[s.p])); s.p += 1
        for i in [i for i in s.a if ents[i][2] <= t]: s.a.discard(i)
        return s.a
G = 5000.0; _a = Act(); V0 = {}; EMIT = {}; YTOP = {}; TOPMIN = (9e9, 0)
for n in range(1, NDROP + 1):   # 月は、ちょうど TL[n] に列のてっぺんへ着くように、口を出る時刻を逆算する
    st, base = stack(TL[n] - 1e-7, _a.upto(TL[n] - 1e-7)); YTOP[n] = base - RAD[0]; D = YTOP[n] - YNOZ; TOPMIN = min(TOPMIN, (base, n - 1))
    g = 1800.0 if n == NDROP else G; V0[n] = 120.0 if n == NDROP else max(300.0, 52.0 / DI[n]); EMIT[n] = TL[n] - (-V0[n] + math.sqrt(V0[n] ** 2 + 2 * g * max(1.0, D))) / g
TN = np.array([TL[n] for n in range(1, NDROP + 1)])

# ---------- 音 ----------
UL = {1: .12, 2: .30, 3: .47, 4: .63, 5: .78, 6: .92}
def notes():
    out = []   # (時刻, u, 強さ)
    for n in range(1, NDROP + 1):
        if DI[n] > .3 and n < NDROP: out.append((TL[n], .0, .30))                       # 月が着く音（ゆっくりの間だけ）
    for tm, lv, n, q, i in merges:
        if n == NDROP:
            if lv < 6: out.append((tm, UL[lv], .60 + .05 * lv))
            else: out += [(tm, .55, .85), (tm + .06, .75, .85), (tm + .12, .95, .9)]      # 太陽：和音を下から上へ
            continue
        if 1.0 / (DI[n] * 3 ** lv) > 5.0: continue                                        # 速すぎる合体は鳴らさない
        out.append((tm, UL[lv] + (.0, .05, -.04)[q % 3], .46 + .08 * lv))
    return out
def audio(path):
    A = T.Audio(DUR, lo=57, hi=90, mat=MAT, chord_len=2.4)
    for t, u, v in notes(): A.hit(t, u, vel=v)
    under = K.pad([(K.CANON[i % 8][0], K.CANON[i % 8][0] + 12) for i in range(int(DUR / 2.4) + 1)], 2.4, DUR, gain=.028)
    return A.write(path, room=(.20, 1.5), under=under)

# ---------- 絵：動かない部分 ----------
def build_static():
    bg = T.background(center=(CX, 1000)); rs = np.random.default_rng(5)
    im = Image.fromarray((bg * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
    for _ in range(150):
        x, y = rs.uniform(0, W), rs.uniform(0, H); b = int(rs.uniform(40, 130)); r = rs.choice([1, 1, 1, 2]); d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 20), 255))
    o = HW + 6; yc = YB + 6 - o; yt = 492
    d.rectangle([CX - HW, yt, CX + HW, yc], fill=(150, 170, 255, 9)); d.pieslice([CX - HW, yc - HW, CX + HW, yc + HW], 0, 180, fill=(150, 170, 255, 9))
    T.fit_text(d, (W / 2, 176), T.tr("同じ星が3つ重なると、1つ大きい星になる", "Three of the same merge into a bigger one"), 47, 840, (244, 244, 250, 255))
    T.fit_text(d, (W / 2, 248), T.tr("月を何個落とすと、太陽になる？", "How many Moons to make a Sun?"), 52, 840, (255, 226, 122, 255))
    S = 2; fr = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); f = ImageDraw.Draw(fr); col = (176, 190, 226, 170)   # ガラスの管（手前に重ねる）
    f.line([(CX - o) * S, yt * S, (CX - o) * S, yc * S], fill=col, width=3 * S); f.line([(CX + o) * S, yt * S, (CX + o) * S, yc * S], fill=col, width=3 * S)
    f.arc([(CX - o) * S, (yc - o) * S, (CX + o) * S, (yc + o) * S], 0, 180, fill=col, width=3 * S)
    f.ellipse([(CX - o - 12) * S, (yt - 9) * S, (CX + o + 12) * S, (yt + 9) * S], outline=(176, 190, 226, 150), width=3 * S)
    from PIL import ImageFilter
    hi = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); h = ImageDraw.Draw(hi)
    h.rounded_rectangle([(CX - HW + 14) * S, (yt + 40) * S, (CX - HW + 26) * S, (yc - 10) * S], radius=6 * S, fill=(255, 255, 255, 34)); h.rounded_rectangle([(CX + HW - 20) * S, (yt + 120) * S, (CX + HW - 15) * S, (yc - 60) * S], radius=3 * S, fill=(255, 255, 255, 18))
    fr = Image.alpha_composite(fr, hi.filter(ImageFilter.GaussianBlur(5 * S))); f = ImageDraw.Draw(fr)
    f.rounded_rectangle([(CX - 66) * S, 424 * S, (CX + 66) * S, 470 * S], radius=12 * S, fill=(22, 24, 42, 255), outline=(176, 190, 226, 200), width=2 * S)   # 上の口
    f.ellipse([(CX - 26) * S, 462 * S, (CX + 26) * S, 478 * S], fill=(6, 6, 14, 255), outline=(150, 166, 210, 220), width=2 * S)
    for q in (-44, 44): f.ellipse([(CX + q - 3) * S, 444 * S, (CX + q + 3) * S, 450 * S], fill=(176, 190, 226, 200))
    fr = np.asarray(fr.resize((W, H), Image.LANCZOS), np.float32) / 255; x0, x1, y0, y1 = CX - 170, CX + 170, 410, 1440
    pm = np.dstack([fr[y0:y1, x0:x1, :3] * fr[y0:y1, x0:x1, 3:4], fr[y0:y1, x0:x1, 3:4]])
    return np.asarray(im.convert("RGB"), np.float32) / 255, pm, (x0, y0)
BG, FRONT, FXY = build_static()
IX = [150 + 130 * k for k in range(NL)]; IY = 350
ICON = [spr(l, 24.0) for l in range(NL)]
_m = spr(0); MOON = np.dstack([_m[..., :3] / np.maximum(_m[..., 3:4], 1e-4), _m[..., 3:4]]).astype(np.float32)   # 落ちてくる月（T.blit_mb 用に、濃さをかける前の色）
SUNG = T.glow(150)

def over4(buf, s, cx, cy):   # 濃さをかけ済みの RGBA どうしを重ねる
    sh, sw = s.shape[:2]; x0 = int(round(cx - sw / 2)); y0 = int(round(cy - sh / 2)); xa, ya = max(0, x0), max(0, y0); xb, yb = min(buf.shape[1], x0 + sw), min(buf.shape[0], y0 + sh)
    if xa >= xb or ya >= yb: return
    p = s[ya - y0:yb - y0, xa - x0:xb - x0]; buf[ya:yb, xa:xb] = buf[ya:yb, xa:xb] * (1 - p[..., 3:4]) + p

class Renderer:
    def __init__(s): s.reset()
    def reset(s): s.act = Act(); s.yv = {}; s.q = deque(); s.cs = np.zeros(NL); s.last = None
    def sub(s, t, dt):
        buf = np.zeros((RH, RW, 4), np.float32); st, base = stack(t, s.act.upto(t)); kk = 1 - math.exp(-dt / .028) if dt > 0 else 1.0; live = set(); cn = np.zeros(NL)
        for i, k, y in st:
            live.add(i); yv = s.yv.get(i, y); yv += (y - yv) * kk; s.yv[i] = yv; age = t - ents[i][1]; cn[k] += 1
            pop = 1 + (.22 * math.exp(-age / .075) if (k > 0 and ents[i][2] - ents[i][1] > .12) else 0)        # 合体してできた星は、ぷるんと一度ふくらむ
            if k == 6: pop *= 1 + .018 * math.sin(max(0, age) * 2.4)
            over4(buf, spr(k, RAD[k] * pop), CX - RX0, yv - RY0)
        for i in [i for i in s.yv if i not in live]: del s.yv[i]
        return buf, cn
    def frame(s, fi):
        t = fi / FPS; dt = 1 / FPS
        if s.last is None or fi != s.last + 1: s.reset()
        s.last = fi; nd = int(np.searchsorted(TN, t, "right")); di = DI[max(1, min(NDROP, nd if nd else 1))] if t < T728 + .02 else 1.0
        Ks = 2 if di > .1 else (3 if di > .03 else 6); win = 1 if di > .07 else (2 if di > .04 else (3 if di > .02 else 4))
        acc = np.zeros((RH, RW, 4), np.float32); cn = np.zeros(NL)
        for q in range(Ks):
            b, c = s.sub(t - dt + (q + 1) * dt / Ks, dt / Ks); acc += b; cn += c / Ks
        s.q.append(acc / Ks)
        while len(s.q) > win: s.q.popleft()
        lay = sum(s.q) / len(s.q); s.cs += (cn - s.cs) * (1 - math.exp(-dt / .07))
        buf = BG.copy(); roi = buf[RY0:RY0 + RH, RX0:RX0 + RW]
        for n in range(nd + 1, min(NDROP, nd + 80) + 1):                                     # まだ着いていない月（空中）
            tau = t - EMIT[n]
            if tau < 0: continue
            g = 1800.0 if n == NDROP else G; ys = [YNOZ + V0[n] * u + .5 * g * u * u - RY0 for u in (max(0, tau - dt), max(0, tau - dt / 2), tau)]
            T.blit_mb(roi, MOON, [(CX - RX0, y) for y in ys])
        roi[:] = roi * (1 - lay[..., 3:4]) + lay[..., :3]
        for tm, lv, n, q, i in merges:                                                       # 合体した所が光る（音が鳴る合体だけ）
            if tm > t: break
            life = 1.6 if lv == 6 else .45
            if t - tm > life or i not in s.yv or (n < NDROP and 1.0 / (DI[n] * 3 ** lv) > 5.0): continue
            p = (t - tm) / life; T.add_glow(buf, T.glow(int(RAD[lv] * (1.5 if lv < 6 else 1.2))), CX, s.yv[i], GLOWC[lv], gain=.42 * (1 - p) ** 1.6)
        if t >= TSUN:                                                                        # 太陽のまわりの、ひかえめな明かり
            ys_ = [s.yv[i] for i in s.yv if ents[i][0] == 6]
            if ys_: T.add_glow(buf, SUNG, CX, ys_[0], (255, 170, 80), gain=.20 * min(1, (t - TSUN) / .8))
        T._over(buf, FRONT, FXY[0], FXY[1])
        for l in range(NL):                                                                  # 上の列：今ある星は明るい
            if l == 0 or (l in FIRST and FIRST[l] <= t): T._over(buf, ICON[l], IX[l] - ICON[l].shape[1] // 2, IY - ICON[l].shape[0] // 2, .28 + .72 * float(min(1, s.cs[l])))
        ypos = {}
        for i, y in s.yv.items(): ypos.setdefault(ents[i][0], y)
        def draw(d):
            for l in range(NL):
                x = IX[l]
                if not (l == 0 or (l in FIRST and FIRST[l] <= t)):
                    d.ellipse([x - 25, IY - 25, x + 25, IY + 25], outline=(120, 130, 170, 150), width=2); d.text((x, IY), "?", font=T.fnt(26), fill=(130, 140, 180, 200), anchor="mm"); continue
                if l == 6: continue
                for q in range(2):                                                          # 点＝その星が今いくつあるか（0・1・2）＝3進数のけた
                    b = float(min(1, max(0, s.cs[l] - q))); c = int(70 + 185 * b); xx = x - 9 + 18 * q; d.ellipse([xx - 5, IY + 40, xx + 5, IY + 50], fill=(c, c, min(255, c + 12), 255))
            d.text((846, 560), T.tr("落とした月", "Moons dropped"), font=T.fnt(T.tr(34, 28)), fill=(196, 202, 224, 255), anchor="mm")
            d.text((846, 632), str(nd), font=T.fnt(84), fill=(244, 244, 250, 255), anchor="mm")
            for l, tm in FIRST.items():                                                      # 初めての星の名前（管の左）
                e = t - tm; L_ = 3.4 if l == 6 else 1.7
                if e < 0 or e > L_: continue
                a = min(1, e / .08) * min(1, (L_ - e) / .3); y = min(1370, max(600, ypos.get(l, YB - RAD[l]))) - 14 * min(1, e / .5); A = int(255 * a)
                d.text((250, y), NAMES[l], font=T.fnt(T.tr(62, 50)), fill=((255, 226, 122, A) if l == 6 else (248, 248, 252, A)), anchor="mm", stroke_width=5, stroke_fill=(6, 6, 16, A))
                d.text((250, y + 56), T.tr(f"月 {3 ** l}個ぶん", f"= {3 ** l} Moons"), font=T.fnt(T.tr(36, 32)), fill=(255, 226, 122, A), anchor="mm", stroke_width=4, stroke_fill=(6, 6, 16, A))
            if T728 + .15 < t < TL[729]:
                A = int(255 * min(1, (t - T728 - .15) / .15)); d.text((846, 760), T.tr("あと1個", "One more"), font=T.fnt(T.tr(56, 48)), fill=(255, 226, 122, A), anchor="mm", stroke_width=5, stroke_fill=(6, 6, 16, A))
        return T.to_frame(buf, draw, grain=fi)

R_ = Renderer()
def make_frame(i): return R_.frame(i)
def still_at(sec):
    f0 = int(sec * FPS); im = None
    for fi in range(max(0, f0 - 12), min(NF - 1, f0) + 1): im = R_.frame(fi)
    return im

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_mergetri", exist_ok=True)
    if cmd == "info":
        nt = sorted(notes()); print("長さ", round(DUR, 2), "秒 / 太陽", round(TSUN, 2), "秒 / 最初の月が口を出る", round(EMIT[1], 3), "/ 合体", len(merges), "回 / 鳴らす音", len(nt))
        print("段の終わり", [round(x, 1) for x in STAGE_END], "/ いちばん高い時：", TOPMIN[1], "個め、てっぺん y =", round(TOPMIN[0], 1), "（口は", YNOZ, "）")
        for l, tm in sorted(FIRST.items()): print("  初めての", NAMES[l], round(tm, 2), "秒")
        ts = np.array([x[0] for x in nt]); per = np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]; print("1秒ごとの音の数", list(per)); print("音のあいだの最大", round(float(np.diff(ts).max()), 2), "秒")
        sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 2.0, DUR * .5, T728 + 1.0, TSUN + 2.0, (NF - 1) / FPS]
        for x in secs: Image.fromarray(still_at(x)).save(f"build_mergetri/s_{T.LANG}_{x:05.2f}.jpg", quality=90); print(f"build_mergetri/s_{T.LANG}_{x:05.2f}.jpg")
        sys.exit()
    out = f"output/mergetri1_{T.LANG}.mp4"; wav = f"build_mergetri/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF, make_frame, wav, out); print(out, round(DUR, 2), "秒")
