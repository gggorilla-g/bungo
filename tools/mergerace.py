# mergerace.py — 2本の管の競争：左は「2つで合体」、右は「3つで合体」。先に太陽になるのは、どっち？（backlog の G3。mergecol・mergetri の続き）
#   mergecol・mergetri から変えたもの＝問い（どちらが先か）。同じ時刻に、同じ数の月を両方の管へ落として比べる
#   決まり：同じ星が2つ（右は3つ）重なると、合体して1つの星になる。重さは足し算（左は 1・2・4・8…、右は 1・3・9・27…）。星の大きさは重さで決まる（半径＝R0×重さ^PW）
#           月 GOAL 個ぶんより重くなった星は、太陽になる。左は 256 個め（2の8乗）、右は 243 個め（3の5乗）で太陽
#   見どころ：いちばん重い星は、3個めで右、4個めで左、9で右、16で左、27で右、32で左、81で右、128で左…と抜きつ抜かれつ（管の下の数）。
#             242個めで、右の管は全部の星が2つずつ＝口のすぐ下まで積み上がる。243個めで右が先に太陽。左は 13 個おくれて 256 個めで太陽
#   速さ：落とす間は A/(n+B) 秒（だんだん速く。0.57 秒 → 0.07 秒）。237 個めからゆっくりにして、決着を見せる
#   音：合体の瞬間にだけ1音（材質は MAT）。重い合体ほど高く強い。同じ重さの合体が1秒に 1.5 回をこえる間は鳴らさない。
#       合体の型なので、少しのエコーと裏の低い持続音（カノン進行の根音）を足す（持ち主 11/27）。検査は --echo
#   python3 tools/mergerace.py [info|stills|all]     LANG_OUT=en で英語。ループは、書き出したあと tools/loopify.py
import math, os, sys
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

# 星の絵は mergecol.py と同じもの。先頭の「星」の部分だけを読みこむ（mergetri.py と同じやり方）
_ns = {"__name__": "mergecol_stars"}
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mergecol.py"), encoding="utf-8").read().split("# ---------- 時間割")[0], _ns)

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "bamboo")
GOAL = 200; NDROP = 256; R0, PW = 13.5, .445
def rad_of(m): return R0 * m ** PW
def kind_of(m): return 9 if m >= GOAL else (0, 1, 2, 3, 4, 5, 6, 8)[min(7, int(round(math.log2(m))))]   # 絵は重さの近い星（月・水星・火星・金星・地球・海王星・天王星・木星）。GOAL より重ければ太陽
GLOW = _ns["GLOW"]

# ---------- 時間割（両方の管で共通）----------
A_, B_ = 17.0, 30.0
TL = {}; DI = {}
for n in range(1, 237): TL[n] = .5 + A_ * math.log(1 + (n - 1) / B_); DI[n] = TL[n] - TL[n - 1] if n > 1 else .6
for n, d in zip(range(237, 243), (.09, .12, .16, .21, .27, .32)): TL[n] = TL[n - 1] + d; DI[n] = d
TL[243] = TL[242] + 1.3; DI[243] = 1.0                                  # 右の「あと1個」の前に、ひと呼吸
TL[244] = TL[243] + 2.0; DI[244] = .26
for n in range(245, 256): TL[n] = TL[n - 1] + .26; DI[n] = .26
TL[256] = TL[255] + 1.1; DI[256] = 1.0                                  # 左の「あと1個」
TN = np.array([TL[n] for n in range(1, NDROP + 1)])
FIN = [.14, .15, .17, .19, .22, .25, .29, .34]                          # 太陽になる1個：下の段ほどゆっくり合体していく

CXL, CXR, YB, YNOZ, HW = 322, 758, 1420, 474, 176
RWH = 244; RY0 = YNOZ; RH = 1446 - YNOZ; G = 5000.0

class Tube:
    def __init__(s, kk, cx, nfin):
        s.K, s.cx, s.nfin = kk, cx, nfin; s.NL = int(round(math.log(nfin, kk))) + 1; s.mass = [kk ** l for l in range(s.NL)]; s.rad = [rad_of(m) for m in s.mass]; s.kind = [kind_of(m) for m in s.mass]
        s.ents = []      # [段, 生まれた時刻, 消える時刻, 沈み方 (相手, はじめ, おわり, 何個ぶん上から) か None]
        s.merges = []    # (時刻, できた段, 何個め, できた星の番号)
        cur = [[] for _ in range(s.NL)]; ents = s.ents
        for n in range(1, NDROP + 1):
            ents.append([0, TL[n], 1e9, None]); casc = len(ents) - 1; tm = TL[n]; lv = 0
            while len(cur[lv]) == kk - 1 and lv < s.NL - 1:
                d = FIN[lv] if n == nfin else min(.11, .3 * kk ** (lv + 1) * DI[n]); base = cur[lv][0]
                for q, b in enumerate(cur[lv][1:]): ents[b][3] = (base, tm, tm + d, q + 1)
                ents[casc][3] = (base, tm, tm + d, kk - 1); tm += d
                for i in cur[lv] + [casc]: ents[i][2] = tm
                cur[lv] = []; lv += 1; ents.append([lv, tm, 1e9, None]); casc = len(ents) - 1; s.merges.append((tm, lv, n, casc))
            cur[lv].append(casc)
        s.TSUN = s.merges[[m[1] for m in s.merges].index(s.NL - 1)][0]
        s.EB = np.array([e[1] for e in ents]); s.order = np.argsort(s.EB, kind="stable")
        s.big = sorted((tm, s.mass[lv]) for tm, lv, n, i in s.merges)        # いちばん重い星の移りかわり
        s.bigt = []; mx = 1
        for tm, m in s.big:
            if m > mx: mx = m; s.bigt.append((tm, m))
        # 月は、ちょうど TL[n] に列のてっぺんへ着くように、口を出る時刻を逆算する
        s.p = 0; s.a = set(); s.V0 = {}; s.EMIT = {}; s.topmin = (9e9, 0)
        for n in range(1, NDROP + 1):
            st, base = s.stack(TL[n] - 1e-7, s.upto(TL[n] - 1e-7)); D = base - s.rad[0] - YNOZ; s.topmin = min(s.topmin, (base, n - 1))
            slow = n == nfin; g = 1800.0 if slow else G; s.V0[n] = 120.0 if slow else max(300.0, 52.0 / DI[n]); s.EMIT[n] = TL[n] - (-s.V0[n] + math.sqrt(s.V0[n] ** 2 + 2 * g * max(1.0, D))) / g
        s.reset()
    def upto(s, t):
        while s.p < len(s.order) and s.EB[s.order[s.p]] <= t: s.a.add(int(s.order[s.p])); s.p += 1
        for i in [i for i in s.a if s.ents[i][2] <= t]: s.a.discard(i)
        return s.a
    def stack(s, t, act):
        """t の時点で管にある星を下から。[(番号, 段, 中心のy)]、いちばん上の y"""
        ents = s.ents; a = sorted((i for i in act if ents[i][1] <= t < ents[i][2]), key=lambda i: (-ents[i][0], ents[i][1])); out = []; base = float(YB); pos = {}
        for i in a:
            k, b, d, sk = ents[i]; r = s.rad[k]
            if sk is not None and t >= sk[1] and sk[0] in pos:
                f = min(1.0, (t - sk[1]) / max(1e-6, sk[2] - sk[1])); f = f * f * (3 - 2 * f); y = pos[sk[0]] - sk[3] * 2 * r * (1 - f)   # 下の同じ星へ沈む
            else: y = base - r
            pos[i] = y; base = min(base, y - r); out.append((i, k, y))
        return out, base
    def reset(s): s.p = 0; s.a = set(); s.yv = {}; s.q = deque()
    def spr(s, k, r=None): return _ns["sprite"](s.kind[k], s.rad[k] if r is None else r)
    def sub(s, t, dt):
        buf = np.zeros((RH, 2 * RWH, 4), np.float32); st, base = s.stack(t, s.upto(t)); kk = 1 - math.exp(-dt / .028) if dt > 0 else 1.0; live = set()
        for i, k, y in st:
            live.add(i); yv = s.yv.get(i, y); yv += (y - yv) * kk; s.yv[i] = yv; age = t - s.ents[i][1]
            pop = 1 + (.22 * math.exp(-age / .075) if (k > 0 and s.ents[i][2] - s.ents[i][1] > .12 and k < s.NL - 1) else 0)   # 合体してできた星は、ぷるんと一度ふくらむ
            if k == s.NL - 1: pop *= 1 + .012 * math.sin(max(0, age) * 2.4) + .05 * math.exp(-age / .12)
            over4(buf, s.spr(k, s.rad[k] * pop), RWH, yv - RY0)
        for i in [i for i in s.yv if i not in live]: del s.yv[i]
        return buf
    def layer(s, t, dt, Ks, win):
        acc = np.zeros((RH, 2 * RWH, 4), np.float32)
        for q in range(Ks): acc += s.sub(t - dt + (q + 1) * dt / Ks, dt / Ks)
        s.q.append(acc / Ks)
        while len(s.q) > win: s.q.popleft()
        return sum(s.q) / len(s.q)
    def biggest(s, t):
        m = 1; tm0 = -9.0
        for tm, mm in s.bigt:
            if tm > t: break
            m = mm; tm0 = tm
        return m, tm0
    def sounding(s, n, lv): return n == s.nfin or 1.0 / (DI[n] * s.mass[lv]) <= 1.5

def over4(buf, sp, cx, cy):   # 濃さをかけ済みの RGBA どうしを重ねる
    sh, sw = sp.shape[:2]; x0 = int(round(cx - sw / 2)); y0 = int(round(cy - sh / 2)); xa, ya = max(0, x0), max(0, y0); xb, yb = min(buf.shape[1], x0 + sw), min(buf.shape[0], y0 + sh)
    if xa >= xb or ya >= yb: return
    p = sp[ya - y0:yb - y0, xa - x0:xb - x0]; buf[ya:yb, xa:xb] = buf[ya:yb, xa:xb] * (1 - p[..., 3:4]) + p

TL_, TR_ = Tube(2, CXL, 256), Tube(3, CXR, 243); TUBES = (TL_, TR_)
TWIN, TEND = TR_.TSUN, TL_.TSUN; DUR = TEND + 4.0; NF = int(DUR * FPS)

# ---------- 音 ----------
def u_of(m): return .08 + .84 * math.log(m) / math.log(256)
def notes():
    out = []   # (時刻, u, 強さ)
    for n in range(1, NDROP + 1):
        if DI[n] > .3 and n not in (243, 256): out.append((TL[n], .0, .28))                # 月が着く音（ゆっくりの間だけ）
    for tb in TUBES:
        for tm, lv, n, i in tb.merges:
            m = tb.mass[lv]
            if lv == tb.NL - 1: out += [(tm, .55, .85), (tm + .06, .75, .85), (tm + .12, .95, .9)]   # 太陽：和音を下から上へ
            elif tb.sounding(n, lv): out.append((tm, u_of(m), .44 + .05 * math.log2(m)))
    return out
def audio(path):
    A = T.Audio(DUR, lo=57, hi=90, mat=MAT, chord_len=2.4)
    for t, u, v in notes(): A.hit(t, u, vel=v)
    under = K.pad([(K.CANON[i % 8][0], K.CANON[i % 8][0] + 12) for i in range(int(DUR / 2.4) + 1)], 2.4, DUR, gain=.028)
    return A.write(path, room=(.20, 1.5), under=under)

# ---------- 絵：動かない部分 ----------
def build_static():
    bg = T.background(center=(540, 1000)); rs = np.random.default_rng(5)
    im = Image.fromarray((bg * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
    for _ in range(150):
        x, y = rs.uniform(0, W), rs.uniform(0, H); b = int(rs.uniform(40, 130)); r = rs.choice([1, 1, 1, 2]); d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 20), 255))
    o = HW + 6; yc = YB + 6 - o; yt = 492
    for cx in (CXL, CXR):
        d.rectangle([cx - HW, yt, cx + HW, yc], fill=(150, 170, 255, 9)); d.pieslice([cx - HW, yc - HW, cx + HW, yc + HW], 0, 180, fill=(150, 170, 255, 9))
    T.fit_text(d, (W / 2, 150), T.tr(f"月{GOAL}個ぶんより重い星は、太陽になる", f"Heavier than {GOAL} Moons = a Sun"), 44, 820, (244, 244, 250, 255))
    T.fit_text(d, (W / 2, 226), T.tr("先に太陽になるのは、どっち？", "Which tube makes a Sun first?"), 56, 820, (255, 226, 122, 255))
    T.fit_text(d, (CXL, 398), T.tr("2つで合体", "2 merge"), 44, 330, (236, 238, 248, 255)); T.fit_text(d, (CXR, 398), T.tr("3つで合体", "3 merge"), 44, 330, (236, 238, 248, 255))
    S = 2; fr = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); f = ImageDraw.Draw(fr); col = (176, 190, 226, 170)   # ガラスの管（手前に重ねる）
    hi = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); h = ImageDraw.Draw(hi)
    for cx in (CXL, CXR):
        f.line([(cx - o) * S, yt * S, (cx - o) * S, yc * S], fill=col, width=3 * S); f.line([(cx + o) * S, yt * S, (cx + o) * S, yc * S], fill=col, width=3 * S)
        f.arc([(cx - o) * S, (yc - o) * S, (cx + o) * S, (yc + o) * S], 0, 180, fill=col, width=3 * S)
        f.ellipse([(cx - o - 10) * S, (yt - 9) * S, (cx + o + 10) * S, (yt + 9) * S], outline=(176, 190, 226, 150), width=3 * S)
        h.rounded_rectangle([(cx - HW + 14) * S, (yt + 40) * S, (cx - HW + 26) * S, (yc - 10) * S], radius=6 * S, fill=(255, 255, 255, 34)); h.rounded_rectangle([(cx + HW - 20) * S, (yt + 120) * S, (cx + HW - 15) * S, (yc - 60) * S], radius=3 * S, fill=(255, 255, 255, 18))
    fr = Image.alpha_composite(fr, hi.filter(ImageFilter.GaussianBlur(5 * S))); f = ImageDraw.Draw(fr)
    for cx in (CXL, CXR):
        f.rounded_rectangle([(cx - 60) * S, 432 * S, (cx + 60) * S, 470 * S], radius=12 * S, fill=(22, 24, 42, 255), outline=(176, 190, 226, 200), width=2 * S)   # 上の口
        f.ellipse([(cx - 22) * S, 462 * S, (cx + 22) * S, 478 * S], fill=(6, 6, 14, 255), outline=(150, 166, 210, 220), width=2 * S)
        for q in (-40, 40): f.ellipse([(cx + q - 3) * S, 448 * S, (cx + q + 3) * S, 454 * S], fill=(176, 190, 226, 200))
    fr = np.asarray(fr.resize((W, H), Image.LANCZOS), np.float32) / 255; y0, y1 = 420, 1440
    pm = np.dstack([fr[y0:y1, :, :3] * fr[y0:y1, :, 3:4], fr[y0:y1, :, 3:4]])
    return np.asarray(im.convert("RGB"), np.float32) / 255, pm, (0, y0)
BG, FRONT, FXY = build_static()
_m = _ns["sprite"](0, rad_of(1)); MOON = np.dstack([_m[..., :3] / np.maximum(_m[..., 3:4], 1e-4), _m[..., 3:4]]).astype(np.float32)   # 落ちてくる月（T.blit_mb 用）
SUNG = T.glow(190); GOLD = (255, 226, 122); WHITE = (238, 240, 250); DIM = (168, 174, 198)

_last = [None]
def frame(fi):
    t = fi / FPS; dt = 1 / FPS
    if _last[0] is None or fi != _last[0] + 1:
        for tb in TUBES: tb.reset()
    _last[0] = fi; nd = int(np.searchsorted(TN, t, "right")); di = DI[max(1, min(NDROP, nd if nd else 1))]
    Ks = 2 if di > .1 else 4; win = 1 if di > .09 else 2
    buf = BG.copy()
    for tb in TUBES:
        lay = tb.layer(t, dt, Ks, win); x0 = tb.cx - RWH; roi = buf[RY0:RY0 + RH, x0:x0 + 2 * RWH]
        for n in range(nd + 1, min(NDROP, nd + 40) + 1):                                     # まだ着いていない月（空中）
            tau = t - tb.EMIT[n]
            if tau < 0: continue
            g = 1800.0 if n == tb.nfin else G; ys = [YNOZ + tb.V0[n] * u + .5 * g * u * u - RY0 for u in (max(0, tau - dt), max(0, tau - dt / 2), tau)]
            T.blit_mb(roi, MOON, [(RWH, y) for y in ys])
        roi[:] = roi * (1 - lay[..., 3:4]) + lay[..., :3]
        for tm, lv, n, i in tb.merges:                                                       # 合体した所が光る（音が鳴る合体だけ）
            if tm > t: break
            sun = lv == tb.NL - 1; life = 1.6 if sun else .45
            if t - tm > life or i not in tb.yv or not tb.sounding(n, lv): continue
            p = (t - tm) / life; T.add_glow(buf, T.glow(int(tb.rad[lv] * (1.5 if not sun else 1.15))), tb.cx, tb.yv[i], GLOW[tb.kind[lv]], gain=.42 * (1 - p) ** 1.6)
        if t >= tb.TSUN:                                                                     # 太陽のまわりの、ひかえめな明かり
            ys_ = [tb.yv[i] for i in tb.yv if tb.ents[i][0] == tb.NL - 1]
            if ys_: T.add_glow(buf, SUNG, tb.cx, ys_[0], (255, 170, 80), gain=.18 * min(1, (t - tb.TSUN) / .8))
    T._over(buf, FRONT, FXY[0], FXY[1])
    bl, tl = TL_.biggest(t); br, t_r = TR_.biggest(t)
    def draw(d):
        d.text((540, 312), T.tr(f"落とした月 {nd}", f"Moons dropped: {nd}"), font=T.fnt(T.tr(46, 42)), fill=(204, 210, 232, 255), anchor="mm")
        for tb, b, tb0, other in ((TL_, bl, tl, br), (TR_, br, t_r, bl)):                    # 管の下：いま、いちばん重い星（月何個ぶん）。重いほうが金色。決着のあとは、先に太陽になった右が金色のまま
            lead = (b > other and t < TWIN) or (tb is TR_ and t >= TWIN); e = t - tb0; sz = int(round((92 if lead else 76) * (1 + .16 * math.exp(-max(0, e) / .12)))) if e >= 0 else 76
            col = GOLD if lead else (WHITE if (b == other or t >= tb.TSUN) else DIM)
            d.text((tb.cx, 1508), str(b), font=T.fnt(sz), fill=col + (255,), anchor="mm", stroke_width=4, stroke_fill=(6, 6, 16, 255))
            sun = t >= tb.TSUN; left1 = (tb.nfin == 243 and TL[242] + .15 < t < TL[243]) or (tb.nfin == 256 and TL[255] + .15 < t < TL[256])
            if sun:
                A = int(255 * min(1, (t - tb.TSUN) / .2)); d.text((tb.cx, 1598), T.tr("先に太陽", "Sun first") if tb is TR_ else T.tr("13個おくれ", "13 later"), font=T.fnt(T.tr(50, 46)), fill=(GOLD if tb is TR_ else WHITE) + (A,), anchor="mm", stroke_width=4, stroke_fill=(6, 6, 16, A))
            elif left1:
                d.text((tb.cx, 1598), T.tr("あと1個", "One more"), font=T.fnt(T.tr(50, 46)), fill=GOLD + (255,), anchor="mm", stroke_width=4, stroke_fill=(6, 6, 16, 255))
            else:
                d.text((tb.cx, 1592), T.tr("月の何個ぶん", "Moons' worth"), font=T.fnt(T.tr(32, 30), False), fill=(170, 178, 204, 255), anchor="mm")
    return T.to_frame(buf, draw, grain=fi)

def make_frame(i): return frame(i)
def still_at(sec):
    f0 = int(sec * FPS); im = None
    for fi in range(max(0, f0 - 12), min(NF - 1, f0) + 1): im = frame(fi)
    return im

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_mergerace", exist_ok=True); os.makedirs("output", exist_ok=True)
    if cmd == "info":
        nt = sorted(notes()); print("長さ", round(DUR, 2), "秒 / 右が太陽", round(TWIN, 2), "秒 / 左が太陽", round(TEND, 2), "秒 / 最初の月が口を出る", round(TL_.EMIT[1], 3), "/ 鳴らす音", len(nt))
        for nm, tb in (("左（2つ）", TL_), ("右（3つ）", TR_)):
            print(nm, "段", tb.NL, "重さ", tb.mass, "半径", [round(r, 1) for r in tb.rad], "絵", tb.kind, "/ 合体", len(tb.merges), "回 / いちばん高い時：", tb.topmin[1], "個め、てっぺん y =", round(tb.topmin[0], 1), "（口は", YNOZ, "）")
            print("   いちばん重い星が変わる時刻", [(round(a, 1), m) for a, m in tb.bigt])
        ev = sorted([(a, "左", m) for a, m in TL_.bigt] + [(a, "右", m) for a, m in TR_.bigt]); bl = br = 1; lead = "同じ"; ch = []
        for a, s_, m in ev:
            if s_ == "左": bl = m
            else: br = m
            l2 = "左" if bl > br else ("右" if br > bl else "同じ")
            if l2 != lead: ch.append((round(a, 1), l2)); lead = l2
        print("先頭の入れかわり", ch)
        ts = np.array([x[0] for x in nt]); per = np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]; print("1秒ごとの音の数", list(per)); print("音のあいだの最大", round(float(np.diff(ts).max()), 2), "秒")
        sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 2.0, DUR * .5, TL[242] + .8, TWIN + 1.0, TEND + 2.0, (NF - 1) / FPS]
        for x in secs: Image.fromarray(still_at(x)).save(f"build_mergerace/s_{T.LANG}_{x:05.2f}.jpg", quality=90); print(f"build_mergerace/s_{T.LANG}_{x:05.2f}.jpg")
        sys.exit()
    out = f"output/mergerace1_{T.LANG}.mp4"; wav = f"build_mergerace/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF, make_frame, wav, out); print(out, round(DUR, 2), "秒")
