# mochi.py — やわらかさ 0% → 100%：同じ玉を、やわらかさだけ変えて5つ並べ、3つの場面でくらべる（縦のショート・ループ）
#   乗っている文脈（持ち主 12/1「バズってる文脈に乗りたい」）：「0% vs 100% のやわらかさ比べ」（11/30 の調査で 1,163万・870万・日本語 821万回）と、もちもちの手ざわり
#   まねたのは見せ方（やわらかさを % で並べて同じ場面に通す）だけ。絵・場面・色・音・数字は自前（2D、押し合いは自前の計算）
#   場面：1 すきま（だんだんせまくなる4つのすきま。どこまで通れる？）／2 はねる（同じ高さから落とす。どこまではね返る？）／3 おもり（同じおもりをのせる。高さは何%になる？）
#   やわらかい玉のしくみ：輪に並べた30個の粒を、ばねでつなぐ（となり・2つとなり・向かい）。中の面積がへると、外へ押し返す力がはたらく。やわらかさ＝ばねと押し返す力の弱さ
#   音：もちの音を自前で作る（下の「音」）。当たった瞬間・すきまを抜けた瞬間にだけ鳴る。かたい玉はコツ、やわらかい玉はぽむ
#   python3 tools/mochi.py [info|stills|all]   LANG_OUT=en で英語。ループは、書き出したあと tools/loopify.py
import math, os, sys, pickle, hashlib
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "hollow")
NLANE = 5; PCT = [0, 25, 50, 75, 100]; KS = eval(os.environ.get('KS', '[3.0, .3, .1, .03, .012]'))
R = 60.0; PR = 6.5; N = 30; RR = R - PR
LW = 188.0; LX = [58 + 196 * k for k in range(NLANE)]; YT, YF = 430.0, 1570.0
GATES = [(720.0, 112.0), (950.0, 96.0), (1180.0, 72.0), (1400.0, 44.0)]; SLOPE = math.radians(28); TIPH = 26.0
DROP = 520.0                                  # 落としはじめの高さ（玉のまん中）
SLOW = .72                                    # 見せる速さ（計算の 0.72 倍＝少しスローモーション。つぶれる形をゆっくり見せる）
ORDER = [0, 1, 3, 2]                          # 見せる順：0 すきま → 1 はねる → 3 鉄の玉 → 2 おもり
SD = {0: 8.6, 1: 7.4, 3: 6.6, 2: 8.0}          # 場面ごとの、計算の中の長さ（秒）
RD = {r: SD[r] / SLOW for r in SD}; FADE = .35
T0 = {}; _t = 0.0
for _r in ORDER: T0[_r] = _t; _t += RD[_r]
DUR = _t; NF = int(DUR * FPS); BALL_R, BALL_M, T_BALL = 21.0, 6.0, .8
COL = [np.array(c, np.float32) / 255 for c in [(126, 140, 158), (140, 170, 150), (222, 186, 110), (236, 158, 128), (246, 214, 208)]]   # かたい＝石の青ねず → やわらかい＝もちの白桃（つや消し）
EL = eval(os.environ.get('EL', '[.86, .7, .52, .28, .02]')); VI = eval(os.environ.get('VI', '[.03, .03, .03, .03, .03]')); DM = eval(os.environ.get('DM', '[0, 2, 6, 15, 30]'))
ELB = [.8, .62, .45, .25, 0.0]
PLATE_M = 30.0; T_PLATE, T_LIFT = 1.0, 5.8

def sim(rd, ks, li):
    import pymunk
    sp = pymunk.Space(); sp.gravity = (0, 1500); sp.iterations = 20; cx = LW / 2
    def seg(a, b, el=0.0):
        s = pymunk.Segment(sp.static_body, a, b, 4); s.friction = .15; s.elasticity = el; sp.add(s)
    seg((0, -400), (0, YF + 200)); seg((LW, -400), (LW, YF + 200)); 
    seg((-50, YF + 4), (LW + 50, YF + 4), 0.0)                 # 場面2の床は、押し返すばね（はね返りで失う分を、玉のやわらかさだけで決めるため）
    if rd == 0:
        for yg, gap in GATES:
            xl, xr = cx - gap / 2, cx + gap / 2
            seg((0, yg - xl * math.tan(SLOPE)), (xl, yg)); seg((LW, yg - (LW - xr) * math.tan(SLOPE)), (xr, yg)); seg((xl, yg), (xl, yg + TIPH)); seg((xr, yg), (xr, yg + TIPH))
    cy0 = YF - R - 1 if rd >= 2 else DROP; ksb = ks; el = EL[li] if rd == 1 else 0.0; visc = VI[li] if rd == 1 else 6.0
    ps = []
    for i in range(N):
        a = 2 * math.pi * i / N; b = pymunk.Body(1, float("inf")); b.position = (cx + RR * math.cos(a), cy0 + RR * math.sin(a)); c = pymunk.Circle(b, PR); c.friction = .15; c.elasticity = el; c.filter = pymunk.ShapeFilter(group=1); sp.add(b, c); ps.append(b)
    L1 = 2 * RR * math.sin(math.pi / N); L2 = 2 * RR * math.sin(2 * math.pi / N); ke = 9000 * ks + 600; kb = 2500 * ks; dmp = 30 if rd != 1 else DM[li]
    for i in range(N):
        sp.add(pymunk.DampedSpring(ps[i], ps[(i + 1) % N], (0, 0), (0, 0), L1, ke, dmp))
        if kb > 0: sp.add(pymunk.DampedSpring(ps[i], ps[(i + 2) % N], (0, 0), (0, 0), L2, kb, 10)); sp.add(pymunk.DampedSpring(ps[i], ps[(i + N // 2) % N], (0, 0), (0, 0), 2 * RR, kb * .6, 10))
    A0 = .5 * N * RR * RR * math.sin(2 * math.pi / N); PK = 260000 * ks + 9000
    plate = None; ball = None
    if rd == 3:
        ball = pymunk.Body(BALL_M, float("inf")); ball.position = (cx, YT + 60); bs = pymunk.Circle(ball, BALL_R); bs.friction = .2; bs.elasticity = 0.0; sp.add(ball, bs)
        for b in ps:
            for c in b.shapes: c.elasticity = 0.0
    if rd == 2:
        plate = pymunk.Body(PLATE_M, float("inf")); plate.position = (cx, YT - 120); psh = pymunk.Poly.create_box(plate, (LW - 10, 60)); psh.friction = .3; psh.elasticity = 0; sp.add(plate, psh)
        sp.add(pymunk.GrooveJoint(sp.static_body, plate, (cx, -2000), (cx, 4000), (0, 0)))
    sb = {"in": False, "v": 0.0, "k": False, "vmax": 0.0}
    st = {"in": False, "v": 0.0, "k": False, "vmax": 0.0}
    SUB = 8; dt = 1 / (FPS * SUB); fr = []; pl = []; nfr = int(SD[rd] * FPS) + 2; bl = []
    for fi in range(nfr):
        for q in range(SUB):
            t = fi / FPS + q * dt
            P = np.array([b.position for b in ps]); Q = np.roll(P, -1, 0); cr = float(np.sum(P[:, 0] * Q[:, 1] - Q[:, 0] * P[:, 1])); A = .5 * abs(cr); pr = PK * (A0 - A) / A0; sg = 1 if cr > 0 else -1
            release = .55 if rd < 2 else 0.0
            for i in range(N):
                e = Q[i] - P[i]; f = (e[1] * sg * pr * .01, -e[0] * sg * pr * .01)
                ps[i].apply_force_at_world_point(f, ps[i].position); ps[(i + 1) % N].apply_force_at_world_point(f, ps[(i + 1) % N].position)
                ps[i].velocity = ps[i].velocity * (1 - visc * dt)
                if t < release: ps[i].velocity = (0, 0); ps[i].apply_force_at_world_point((0, -1500), ps[i].position)   # 落とす前は、その場で待つ
            if rd == 1:                                               # 床に当たって、つぶれきった瞬間に、落ちてきた速さの EL 倍で上へ返す（はね返りの強さ＝やわらかさで決める。つぶれる形は計算のまま）
                vc = sum(b.velocity.y for b in ps) / N; touch = P[:, 1].max() + PR > YF - 1
                if touch:
                    if not st["in"]: st["in"] = True; st["v"] = max(st["vmax"], vc); st["k"] = False
                    if not st["k"] and vc < .06 * st["v"]:
                        st["k"] = True
                        for b in ps: b.velocity = (0, -EL[li] * st["v"])
                elif st["in"] and P[:, 1].max() + PR < YF - 6: st["in"] = False; st["vmax"] = 0.0
                if not st["in"]: st["vmax"] = max(st["vmax"], vc)
            if ball is not None:
                if t < T_BALL: ball.velocity = (0, 0); ball.apply_force_at_world_point((0, -1500 * BALL_M), ball.position)
                else:                                                 # 鉄の玉：しずみきった瞬間に、落ちてきた速さの ELB 倍で上へ返す（やわらかいほど、のみこまれる）
                    bp = np.array(ball.position); touch = float(np.hypot(*(P - bp).T).min()) < BALL_R + PR + 1.5; vb = ball.velocity.y
                    if touch:
                        if not sb["in"]: sb["in"] = True; sb["v"] = max(sb["vmax"], vb); sb["k"] = False
                        if not sb["k"] and vb < .06 * sb["v"]: sb["k"] = True; ball.velocity = (ball.velocity.x * .4, -ELB[li] * sb["v"])
                    elif sb["in"]: sb["in"] = False; sb["vmax"] = 0.0
                    if not sb["in"]: sb["vmax"] = max(sb["vmax"], vb)
            if plate is not None:
                if t < T_PLATE: plate.velocity = (0, 0); plate.apply_force_at_world_point((0, -1500 * PLATE_M), plate.position)
                elif t > T_LIFT: plate.velocity = (0, -520 * min(1, (t - T_LIFT) / .25)); plate.apply_force_at_world_point((0, -1500 * PLATE_M), plate.position)
            sp.step(dt)
        fr.append(np.array([b.position for b in ps], np.float32)); pl.append(float(plate.position.y) if plate is not None else 0.0); bl.append(tuple(ball.position) if ball is not None else (0.0, 0.0))
    return np.array(fr), np.array(pl, np.float32), np.array(bl, np.float32)
def load():
    key = hashlib.md5(open(__file__, encoding="utf-8").read().split("def load")[0].encode()).hexdigest()[:10]; p = f"build_mochi/sim_{key}.pkl"; os.makedirs("build_mochi", exist_ok=True)
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    d = [[sim(rd, 1.0 if (rd == 2 and li == 0) else KS[li], li) for li in range(NLANE)] for rd in range(4)]; pickle.dump(d, open(p, "wb")); return d
SIM = load()
def cen(rd, li): return SIM[rd][li][0].mean(1)                       # コマごとの、玉のまん中
def top(rd, li): return SIM[rd][li][0][:, :, 1].min(1) - PR
def bot(rd, li): return SIM[rd][li][0][:, :, 1].max(1) + PR

# ---------- 数（場面ごとの答え） ----------
def passed(li):                                                       # 場面1：通りぬけたすきまの数と、その時刻
    out = []; tp = top(0, li)
    for yg, gap in GATES:
        k = np.nonzero(tp > yg + TIPH)[0]
        if len(k): out.append(k[0] / FPS)
    return out
def bounce(li):                                                       # 場面2：はね返りの高さ（落とした高さに対する %）、床に当たった時刻と強さ
    c = cen(1, li)[:, 1]; v = np.diff(c) * FPS; hits = [(i / FPS, float(max(v[max(0, i - 8):i]))) for i in range(1, len(v)) if v[i - 1] > 0 and v[i] <= 0 and max(v[max(0, i - 8):i]) > 60]
    if not hits: return 0.0, None, hits
    i0 = int(hits[0][0] * FPS); i1 = int(hits[1][0] * FPS) if len(hits) > 1 else len(c) - 1; ip = i0 + int(np.argmin(c[i0:i1 + 1])); rest = YF - R
    return max(0.0, (rest - c[ip]) / (rest - DROP) * 100), ip, hits
def squash(li):                                                       # 場面3：おもりをのせた時の高さ（もとの高さに対する %）
    pl = SIM[2][li][1]; i = int((T_LIFT - .2) * FPS); h = (YF - (pl[i] + 30)); k = np.nonzero((top(2, li) - (pl + 30) < 4) & (np.arange(len(pl)) / FPS > T_PLATE))[0]
    return h / (2 * R) * 100, (k[0] / FPS if len(k) else None)
def ballb(li):                                                        # 場面（鉄の玉）：玉に当たった時刻、はね返った高さ（落とした高さに対する %）、いちばん高い所のコマ
    y = SIM[3][li][2][:, 1]; v = np.diff(y) * FPS; k = [i for i in range(3, len(v)) if max(v[i - 3:i]) > 80 and v[i] <= 0 and v[i - 1] > 0]
    if not k: return None, 0.0, None
    i0 = k[0]; i1 = k[1] if len(k) > 1 else len(y) - 1; ip = i0 + int(np.argmin(y[i0:i1 + 1])); return i0 / FPS, max(0.0, (y[i0] - y[ip]) / (y[i0] - (YT + 60)) * 100), ip

# ---------- 音（もちの音。持ち主 12/1「音作って。今なんか木の音になってるから」） ----------
#   当たる音：物が当たる時間が長いほど、音は丸くなる（かたい玉は 1ms 弱＝コツ、やわらかい玉は 14ms＝ぽむ）。その短い押しで、棚の板（高さは今の和音の音）を鳴らす。
#             やわらかい玉は、板より玉そのものがふるえる：低い音が少し下がりながら消える（ぽよ）
#   通りぬける音：すきまから抜けた瞬間の「ぽんっ」（高さがすっと上がって消える。あわがはじける音と同じ形）
#   雑音は足さない。響きも足さない（乾いた音）。裏の低い持続音は、ごく小さく
import wave
from scipy.signal import fftconvolve, butter, sosfilt
def _ir(f, dec, modes=((1, 1.0), (2.76, .34), (5.4, .12))):
    n = int(SR * dec * 6); tt = np.arange(n) / SR; return sum(a * np.sin(2 * np.pi * f * r * tt) * np.exp(-tt / (dec / (1 + .9 * k))) for k, (r, a) in enumerate(modes))
def thud(f, soft, vel):
    """soft：0＝かたい … 1＝やわらかい"""
    tc = .0008 + .013 * soft ** 1.3; n = max(2, int(SR * tc)); pulse = np.sin(np.pi * np.arange(n) / n) ** 2; pulse /= pulse.sum()
    x = fftconvolve(_ir(f, .16 - .09 * soft), pulse) * (1 - .55 * soft)
    m = int(SR * .5); tt = np.arange(m) / SR; fb = f / 2; ph = 2 * np.pi * np.cumsum(fb * (1 + .45 * np.exp(-tt / .045))) / SR
    body = np.sin(ph) * np.exp(-tt / (.07 + .09 * soft)) * np.minimum(1, tt / (.002 + .006 * soft)) * (.25 + 1.1 * soft)
    y = np.zeros(max(len(x), m)); y[:len(x)] += x; y[:m] += body; return (y * vel).astype(np.float32)
def pop(f, vel):
    m = int(SR * .3); tt = np.arange(m) / SR; fr = f * (.62 + .7 * (1 - np.exp(-tt / .022))); ph = 2 * np.pi * np.cumsum(fr) / SR
    return ((np.sin(ph) + .18 * np.sin(2 * ph)) * np.minimum(1, tt / .003) * np.exp(-tt / .055) * vel).astype(np.float32)
def events():
    """(時刻, 種類, 列, 強さ 0..1)。種類：land＝玉が板や床に当たる／pop＝すきまを抜ける／ball＝鉄の玉が当たる／plate＝おもりがのる／lift＝おもりが上がって、玉がもどる"""
    out = []
    for li in range(NLANE):
        c = cen(0, li)[:, 1]; v = np.diff(c) * FPS; last = -9
        for i in range(2, len(v)):
            if v[i - 1] > 220 and v[i] < v[i - 1] * .45 and i / FPS - last > .25: out.append((T0[0] + i / FPS / SLOW, "land", li, min(1, v[i - 1] / 700))); last = i / FPS
        for tp in passed(li): out.append((T0[0] + tp / SLOW, "pop", li, .8))
        for tt, sp_ in bounce(li)[2][:6]:
            if sp_ > 90: out.append((T0[1] + tt / SLOW, "land", li, min(1, sp_ / 1100)))
        yb = SIM[3][li][2][:, 1]; vb = np.diff(yb) * FPS; nb = 0
        for i in range(3, len(vb)):
            if max(vb[i - 3:i]) > 120 and vb[i] <= 0 and vb[i - 1] > 0 and nb < 5: out.append((T0[3] + i / FPS / SLOW, "ball", li, min(1, .35 + max(vb[i - 3:i]) / 1500))); nb += 1
        tl = squash(li)[1]
        if tl: out.append((T0[2] + tl / SLOW, "plate", li, .8))
        out.append((T0[2] + (T_LIFT + .1) / SLOW, "lift", li, .5))
    return sorted(out)
def audio(path):
    N_ = int(SR * DUR); st = np.zeros((N_ + SR, 2)); sf = [0.0, .25, .5, .75, 1.0]
    for t, kind, li, vel in events():
        ci = int(t // 2.4) % 8; pan = .22 + .14 * li; soft = sf[li]
        if kind == "land": tn = K.canon_tones(ci, 57, 76); x = thud(440 * 2 ** ((tn[min(len(tn) - 1, 4 - li)] - 69) / 12), soft, .9 * (.45 + .55 * vel))
        elif kind == "pop": tn = K.canon_tones(ci, 69, 84); x = pop(440 * 2 ** ((tn[min(len(tn) - 1, li)] - 69) / 12), .5)
        elif kind == "ball": tn = K.canon_tones(ci, 74, 90); x = thud(440 * 2 ** ((tn[min(len(tn) - 1, 4 - li)] - 69) / 12), soft, .55 * vel) * (1 - .4 * soft)
        elif kind == "plate": tn = K.canon_tones(ci, 50, 62); x = thud(440 * 2 ** ((tn[0] - 69) / 12), .35 + .65 * soft, .8)
        else:
            if soft < .2: continue
            tn = K.canon_tones(ci, 62, 76); x = pop(440 * 2 ** ((tn[min(len(tn) - 1, li)] - 69) / 12), .3 * soft)
        a = int((t + .012 * li) * SR); k = min(len(x), len(st) - a)   # 同時の出来事は、左の列から少しずつずらす
        if k > 0: st[a:a + k, 0] += x[:k] * math.cos(pan * math.pi / 2); st[a:a + k, 1] += x[:k] * math.sin(pan * math.pi / 2)
    under = np.asarray(K.pad([(K.CANON[i % 8][0], K.CANON[i % 8][0] + 12) for i in range(int(DUR / 2.4) + 1)], 2.4, DUR, gain=1.0), np.float64)
    pk = np.abs(st).max() + 1e-9; st /= pk; un = under[:N_] / (np.abs(under).max() + 1e-9) * .035; st[:len(un)] += un[:, None]
    st = sosfilt(butter(2, 35, btype="high", fs=SR, output="sos"), st[:N_], axis=0); tt = np.arange(N_) / SR; st *= (np.minimum(1, tt / .05) * np.minimum(1, (DUR - tt) / .3))[:, None]
    import pleasant as P
    st = P.loud(st, -14.0)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
    return path

# ---------- 絵 ----------
def build_bg(rd):   # rd：0 すきま／1 はねる／2 おもり／3 鉄の玉
    bg = T.background(center=(W / 2, 1000)); im = Image.fromarray((bg * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
    for k in range(NLANE):
        x0, x1 = LX[k], LX[k] + LW; d.rectangle([x0, YT, x1, YF + 8], fill=(255, 255, 255, 7)); d.line([x0 - 3, YT, x0 - 3, YF + 8], fill=(150, 160, 186, 150), width=3); d.line([x1 + 3, YT, x1 + 3, YF + 8], fill=(150, 160, 186, 150), width=3)
        d.rectangle([x0 - 4, YF + 8, x1 + 4, YF + 20], fill=(112, 96, 84, 255)); d.line([x0 - 4, YF + 8, x1 + 4, YF + 8], fill=(160, 140, 122, 255), width=2)
        if rd == 0:
            cx = x0 + LW / 2
            for yg, gap in GATES:
                xl, xr = cx - gap / 2, cx + gap / 2
                for poly in ([(x0, yg - (xl - x0) * math.tan(SLOPE)), (xl, yg), (xl, yg + TIPH), (x0, yg + TIPH)], [(x1, yg - (x1 - xr) * math.tan(SLOPE)), (xr, yg), (xr, yg + TIPH), (x1, yg + TIPH)]):
                    d.polygon(poly, fill=(112, 96, 84, 255)); d.line([poly[0], poly[1]], fill=(168, 148, 128, 255), width=3)
    return np.asarray(im.convert("RGB"), np.float32) / 255
BGS = [build_bg(rd) for rd in range(4)]
def chaikin(P, n=2):
    for _ in range(n): Q = np.roll(P, -1, 0); P = np.stack([.75 * P + .25 * Q, .25 * P + .75 * Q], 1).reshape(-1, 2)
    return P
def draw_body(buf, P, col, ox):
    c = P.mean(0); Pn = np.roll(P, -1, 0); Pp = np.roll(P, 1, 0); tg = Pn - Pp; nr = np.stack([tg[:, 1], -tg[:, 0]], 1); nr /= (np.linalg.norm(nr, axis=1, keepdims=True) + 1e-9)
    if ((P - c) * nr).sum() < 0: nr = -nr
    O = chaikin(P + nr * PR) + (ox, 0); S = 2; x0, y0 = np.floor(O.min(0)).astype(int) - 10; x1, y1 = np.ceil(O.max(0)).astype(int) + 14
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0: return
    mk = np.zeros(((y1 - y0) * S, (x1 - x0) * S), np.uint8); cv2.fillPoly(mk, [np.round((O - (x0, y0)) * S * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    cv2.polylines(mk, [np.round((P + (ox, 0) - (x0, y0)) * S * 16).astype(np.int32)], True, 255, int(2 * PR * S), cv2.LINE_AA, 4)   # 折れ重なった所に穴があかないよう、輪の帯も塗る
    dist = cv2.distanceTransform(mk, cv2.DIST_L2, 3) / S; sh = np.clip(dist / 30, 0, 1); sh = sh * sh * (3 - 2 * sh)
    yy, xx = np.mgrid[0:mk.shape[0], 0:mk.shape[1]].astype(np.float32) / S; hx, hy = c[0] + ox - x0 - R * .3, c[1] - y0 - R * .34; hl = np.exp(-((xx - hx) ** 2 + (yy - hy) ** 2) / (2 * (R * .36) ** 2))
    rgb = col[None, None, :] * (.74 + .26 * sh)[..., None] + (.11 * hl * sh)[..., None]; a = mk.astype(np.float32) / 255
    rgb = cv2.resize(rgb, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    sx, sy = 5, 8; shd = np.zeros((y1 - y0, x1 - x0), np.float32); shd[sy:, sx:] = a[:-sy, :-sx]; shd = cv2.GaussianBlur(shd, (0, 0), 5) * .28 * (1 - a)
    reg = buf[y0:y1, x0:x1]; reg *= (1 - shd)[..., None]; reg[:] = reg * (1 - a[..., None]) + rgb * a[..., None]
Q2 = T.tr(["せまいすきまを、どこまで通れる？", "同じ高さから落とすと、どこまではねる？", "同じおもりをのせると、どうなる？", "鉄の玉を落とすと、どうなる？"], ["How far through the narrowing gaps?", "Dropped from the same height. How high?", "Same weight on top. What happens?", "Drop an iron ball on it. What happens?"])
BN = [bounce(li) for li in range(NLANE)]; SQ = [squash(li) for li in range(NLANE)]; PS = [passed(li) for li in range(NLANE)]; BB = [ballb(li) for li in range(NLANE)]
def make_frame(fi):
    t = fi / FPS; seg_ = max(i for i, r in enumerate(ORDER) if t >= T0[r] - 1e-9); rd = ORDER[seg_]; tl = t - T0[rd]; ts = tl * SLOW; k = min(int(ts * FPS), len(SIM[rd][0][0]) - 1); buf = BGS[rd].copy()
    for li in range(NLANE):
        fr, pl, bl = SIM[rd][li]; x0 = LX[li]
        if rd == 2:
            y = pl[k]; cv2.rectangle(buf, (int(x0 + 5), int(y - 30)), (int(x0 + LW - 5), int(y + 30)), (.36, .37, .42), -1, cv2.LINE_AA); cv2.rectangle(buf, (int(x0 + 5), int(y - 30)), (int(x0 + LW - 5), int(y - 26)), (.52, .53, .58), -1)
        draw_body(buf, fr[k].astype(np.float64), COL[li], x0)
        if rd == 3:                                                                               # 鉄の玉（つやのある暗い灰色）
            bx, by = float(bl[k][0] + x0), float(bl[k][1]); cv2.circle(buf, (int(bx * 16), int(by * 16)), int(BALL_R * 16), (.30, .31, .35), -1, cv2.LINE_AA, 4); cv2.circle(buf, (int((bx - 6) * 16), int((by - 7) * 16)), int(6 * 16), (.56, .57, .62), -1, cv2.LINE_AA, 4)
            if BB[li][2] is not None and k >= BB[li][2]: yp = float(bl[BB[li][2]][1] - BALL_R); cv2.line(buf, (int(x0 + 14), int(yp)), (int(x0 + LW - 14), int(yp)), tuple(float(v) for v in COL[li]), 2, cv2.LINE_AA)
        if rd == 1 and BN[li][1] is not None and k >= BN[li][1]:                                 # いちばん高くはねた所に、線を残す
            yp = float(top(1, li)[BN[li][1]]); cv2.line(buf, (int(x0 + 14), int(yp)), (int(x0 + LW - 14), int(yp)), tuple(float(v) for v in COL[li]), 2, cv2.LINE_AA)
    a = min(1.0, tl / FADE if seg_ > 0 else 1.0, (RD[rd] - tl) / FADE if seg_ < len(ORDER) - 1 else 1.0)   # 場面の切りかえは暗転（頭と最後はループでつなぐので暗くしない）
    if a < 1: buf = T.background(center=(W / 2, 1000)) * (1 - a) + buf * a
    def draw(d):
        T.fit_text(d, (W / 2, 170), T.tr("やわらかさ 0% → 100%", "Softness 0% to 100%"), 60, 840, (244, 244, 250, 255))
        T.fit_text(d, (W / 2, 252), Q2[rd], 46, 840, (255, 226, 122, int(255 * a)))
        d.text((W / 2, 318), f"{seg_ + 1} / {len(ORDER)}", font=T.fnt(30, False), fill=(170, 176, 200, 255), anchor="mm")
        for li in range(NLANE):
            cx = LX[li] + LW / 2; c = tuple(int(v * 255) for v in np.minimum(1, COL[li] * 1.08)) + (255,); d.text((cx, 392), f"{PCT[li]}%", font=T.fnt(40), fill=c, anchor="mm")
            A = int(255 * a); s = None
            if rd == 0 and ts > 6.9: s = T.tr(f"{len(PS[li])} こ", f"{len(PS[li])}")                 # 通れたすきまの数
            if rd == 1 and BN[li][1] is not None and k >= BN[li][1] + 12: s = f"{BN[li][0]:.0f}%"
            if rd == 2 and SQ[li][1] and SQ[li][1] + 1.4 < ts < T_LIFT: s = f"{SQ[li][0]:.0f}%"
            if rd == 3 and BB[li][2] is not None and k >= BB[li][2] + 10: s = f"{BB[li][1]:.0f}%"
            if rd == 3 and BB[li][2] is None and ts > 3.2: s = "0%"
            if s: d.text((cx, YF + 62), s, font=T.fnt(44), fill=c[:3] + (A,), anchor="mm")
        cap = [T.tr("通れたすきまの数", "Gaps passed"), T.tr("はね返った高さ", "Bounce height"), T.tr("おもりの下の高さ", "Height under the weight"), T.tr("鉄の玉がはね返った高さ", "Iron ball bounce height")][rd]
        if (rd == 0 and ts > 6.9) or (rd == 1 and ts > 3.2) or (rd == 2 and 3.6 < ts < T_LIFT) or (rd == 3 and ts > 3.2): d.text((W / 2, YF + 122), cap, font=T.fnt(34, False), fill=(200, 204, 222, int(255 * a)), anchor="mm")
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "info":
        print("長さ", DUR, "秒")
        for li in range(NLANE): print(f"  {PCT[li]:3d}%：鉄の玉 {BB[li][1]:.0f}%（当たる {BB[li][0]}）／通れたすきま {len(PS[li])}（{[round(x, 2) for x in PS[li]]} 秒）／はね返り {BN[li][0]:.0f}%（床に当たる {[round(h[0], 2) for h in BN[li][2][:4]]}）／おもりの下 {SQ[li][0]:.0f}%（着く {SQ[li][1]}）")
        nt = events(); ts = np.array([x[0] for x in nt]); print("音の数", len(nt), "／ 1秒ごと", list(np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0])); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 4, 10.5, 13.5, 17, 21.5, 24.5, 27, 30, 33.5, 37, 40]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_mochi/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        print("ok"); sys.exit()
    os.makedirs("output", exist_ok=True); out = f"output/mochi1_{T.LANG}.mp4"; wav = f"build_mochi/a_{T.LANG}.wav"; audio(wav); T.encode(NF, make_frame, wav, out); print(out, DUR, "秒")
