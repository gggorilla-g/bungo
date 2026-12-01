# trisplit.py — 当たるたび、三角形は4つの小さい三角形に割れる。4096枚は、もとの三角形にもどれる？（縦のショート・中身でループ）
#   乗っている文脈（12/1 夜の調査）：「当たるたび、小さい三角形4つ」（1.8万回／5日、登録51人）。参考は、1024枚の粒が漂って終わる
#   うちで足した展開（持ち主 12/1「これやるならかなり展開作らないと」）：割れ方をきっちり4等分にして、割れきったあと全部が元の場所へもどる。
#     組み上がったら寄って、細かいもようを見せる。組み上がると、まん中だった三角形だけ色がちがうので、入れ子の三角形のもよう（シェルピンスキーの三角形）がうかび上がる → 1色にもどって、また跳ねはじめる（最後のコマ＝最初のコマ）
#   決まり：三角形は箱の中をまっすぐ進み、回りながら、壁ではね返る。壁に当たると4つに割れる（頂点側の3つと、まん中の逆さの1つ）。6回割れた三角形（4096分の1）は、もう割れない
#   音：割れた瞬間に1音（録音のマリンバ、カノン進行。小さい三角形ほど高い。1秒に 8 回まで）。組み上がる間は、列がはまるたびに1音。もようが出た瞬間に和音を下から上へ
#   python3 tools/trisplit.py [info|stills|all]   LANG_OUT=en で英語
import math, os, sys, pickle, hashlib
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "hollow")
BX0, BX1, BY0, BY1 = 110.0, 970.0, 470.0, 1520.0; HOME = np.array([540.0, 1020.0])
SIDE = 430.0; LMAX = 6; NMAX = 4 ** LMAX
V0 = float(os.environ.get("V0", "320")); CDS = float(os.environ.get("CDS", "1.0"))    # 速さ、割れた直後に割れない時間
DRIFT = 2.0; RET_D = 1.8; RET_SPREAD = 9.0                       # 割れきってから漂う時間、もどるのにかける時間、出発のずれ
h_ = SIDE * math.sqrt(3) / 2; V_HOME = np.array([[0, -2 * h_ / 3], [SIDE / 2, h_ / 3], [-SIDE / 2, h_ / 3]])     # もとの三角形（重心が原点。上向き）

def simulate():
    rng = np.random.default_rng(int(os.environ.get("SEED", "4")))
    P = [dict(c=HOME.copy(), th=0.0, v=np.array([V0 * math.cos(-.62), V0 * math.sin(-.62)]), w=.9, L=0, lv=V_HOME.copy(), hc=np.zeros(2), nc=0, cd=0.0, id=0, born=0.0)]
    shapes = {0: (0, V_HOME.copy(), 0, np.zeros(2))}
    tick = []; nid = 1; SUB = 2; dt = 1 / (FPS * SUB); frames = []; ev = []; tfull = None; fi = -1
    while True:
        fi += 1
        for q in range(SUB):
            t = fi / FPS + q * dt; new = []
            for p in P:
                p["c"] = p["c"] + p["v"] * dt; p["th"] += p["w"] * dt; p["cd"] -= dt
                c, s = math.cos(p["th"]), math.sin(p["th"]); R = np.array([[c, -s], [s, c]]); wv = p["lv"] @ R.T + p["c"]; hit = False
                for ax, lo, hi in ((0, BX0, BX1), (1, BY0, BY1)):
                    mn, mx = wv[:, ax].min(), wv[:, ax].max()
                    if mn < lo and p["v"][ax] < 0: p["v"][ax] *= -1; p["c"][ax] += lo - mn; hit = True
                    elif mx > hi and p["v"][ax] > 0: p["v"][ax] *= -1; p["c"][ax] -= mx - hi; hit = True
                if hit:
                    p["w"] = -p["w"] * .7 + rng.uniform(-.8, .8)
                    if p["L"] == LMAX: tick.append(t)
                    if p["L"] < LMAX and p["cd"] <= 0:
                        A, B, C = p["lv"]; mAB, mBC, mCA = (A + B) / 2, (B + C) / 2, (C + A) / 2
                        for k, tri in enumerate(([A, mAB, mCA], [mAB, B, mBC], [mCA, mBC, C], [mAB, mBC, mCA])):
                            tri = np.array(tri); g = tri.mean(0); off = R @ g; push = off / (np.linalg.norm(off) + 1e-9) * V0 * (.16 if k < 3 else 0); tang = np.array([-off[1], off[0]]) * p["w"]
                            v = p["v"] + push + tang * .6; v = v / np.linalg.norm(v) * V0 * rng.uniform(.9, 1.1)
                            new.append(dict(c=p["c"] + off, th=p["th"], v=v, w=p["w"] + rng.uniform(-1.2, 1.2), L=p["L"] + 1, lv=tri - g, hc=p["hc"] + g, nc=p["nc"] + (k == 3), cd=CDS * rng.uniform(.8, 1.3), id=nid, born=t)); shapes[nid] = (p["L"] + 1, tri - g, p["nc"] + (k == 3), p["hc"] + g); nid += 1
                        ev.append((t, p["L"] + 1, float(p["c"][0]), float(p["c"][1]))); p["dead"] = True
            if new: P = [p for p in P if not p.get("dead")] + new
        frames.append([(p["id"], p["c"][0], p["c"][1], p["th"]) for p in P])
        if tfull is None and len(P) >= NMAX: tfull = fi / FPS
        if (tfull is not None and fi / FPS >= tfull + DRIFT) or fi / FPS > 40: break
    return frames, ev, P, shapes, tick
def load():
    key = hashlib.md5(open(__file__, encoding="utf-8").read().split("def load")[0].encode() + f"{V0}{CDS}{os.environ.get('SEED', '4')}".encode()).hexdigest()[:10]; p = f"build_trisplit/sim_{key}.pkl"; os.makedirs("build_trisplit", exist_ok=True)
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    fr, ev, P, shapes, tick = simulate(); d = (fr, ev, shapes, tick); pickle.dump(d, open(p, "wb")); return d
FR, EV, SH, TICK = load()
T_RET = (len(FR) - 1) / FPS; T_PAT = T_RET + RET_D + RET_SPREAD; T_FADE = T_PAT + 5.6; DUR = T_FADE + 2.4; NF = int(DUR * FPS)
EVT = np.array([e[0] for e in EV]); LAST = FR[-1]; NP_ = len(LAST)
# もどる動き：かけらごとに、出発を少しずつずらす（下の列から順に、もとの場所へ）
_ids = [r[0] for r in LAST]; _hc = np.array([SH[i][3] for i in _ids]); _ord = np.argsort(-_hc[:, 1] * 1.0 + _hc[:, 0] * .02); DELAY = np.zeros(NP_); DELAY[_ord] = np.linspace(0, RET_SPREAD, NP_)
ROWS = sorted(set(np.round(_hc[:, 1], 1)))                                # 列（高さ）ごとに、はまる時刻
LCOL = np.array([(232, 176, 92), (226, 138, 88), (206, 108, 110), (160, 104, 160), (108, 122, 190), (92, 160, 178), (120, 186, 150)], np.float32) / 255      # 段ごとの色（つや消し）：琥珀 → 橙 → ばら → すみれ → 青 → 青みどり
PCOL = np.array([(240, 224, 190), (226, 156, 88), (190, 92, 78), (116, 72, 106), (72, 70, 112), (56, 56, 92)], np.float32) / 255            # もようの色：まん中だった回数 0（生成り）→ 多い（藍）
TFL = [T_PAT + 1.5 + .55 * k for k in range(6)]                            # もようの色ごとに光る時刻
def state(t):
    """t 秒の、全部のかけら [(id, x, y, 角度)] と、色をもようへ寄せる割合"""
    if t <= T_RET: return FR[min(len(FR) - 1, int(t * FPS))], None
    out = []; mix = np.zeros(NP_)
    for j, (i, x, y, th) in enumerate(LAST):
        u = min(1.0, max(0.0, (t - T_RET - DELAY[j]) / RET_D)); e = u * u * u * (u * (6 * u - 15) + 10); hx, hy = HOME + SH[i][3]; th0 = (th + math.pi) % (2 * math.pi) - math.pi
        out.append((i, x + (hx - x) * e, y + (hy - y) * e, th0 * (1 - e))); mix[j] = e
    return out, mix

# ---------- 音 ----------
def notes():
    out = []; last = -9
    for t, L, x, y in EV:
        if t - last < .125 and L > 1: continue
        last = t; out.append((t, .1 + .14 * (L - 1) + (.0, .05, -.04)[len(out) % 3], .85 - .06 * L))
    hy = _hc[:, 1]; k = 0
    lt = -9
    for t in TICK:                                                        # 割れきった小さい三角形が壁に当たる音（小さく。1秒に3回まで）
        if t - lt >= .33 and t > (EV[-1][0] if EV else 0) - 2: out.append((t, .9, .3)); lt = t
    for r in ROWS[::-1][::3]:                                             # 組み上がる間：下から1列おきに、はまった瞬間
        tt = T_RET + RET_D + float(DELAY[np.abs(hy - r) < .2].max()); out.append((tt, .15 + .7 * k / max(1, len(ROWS) // 3), .5)); k += 1
    out += [(T_PAT + .25 + .09 * j, .15 + .24 * j, .85) for j in range(4)]
    out += [(TFL[k], .9 - .15 * k, .6) for k in range(6)] + [(T_FADE + .1, .12, .6)]
    return sorted(out)
def audio(path):
    """マリンバでカノン進行（持ち主 12/1「いいね マリンバでカノンにして」）。録音のマリンバ（pleasant.py の marimba_s）。響きなし。
       和音は動画1本でカノン進行をちょうど2周（8つの和音 × 2）。鳴らすのは、その時の和音の音だけ"""
    import pleasant as P
    INST = os.environ.get("INST", "marimba_s"); CL = DUR / 16; mix = P.Mix(DUR); N_ = mix.N
    for t, u, v in notes():
        tones = K.canon_tones(int(t // CL) % 8, 55, 88); m = tones[int(min(.999, max(0, u)) * len(tones))]; x = P.tone(m, INST, float(np.clip(v, .2, 1))).astype(np.float64); x = x * np.exp(-np.arange(len(x)) / (SR * .3))   # 尾を短くして、1音ずつの粒を立てる
        i = int(t * SR); k = min(len(x), N_ - i); g = .5 * v ** 1.3; pn = .2 + .6 * min(1, max(0, u))
        if k > 0: mix.st[i:i + k, 0] += x[:k] * g * math.cos(pn * math.pi / 2); mix.st[i:i + k, 1] += x[:k] * g * math.sin(pn * math.pi / 2)
    return mix.write(path, dur=DUR)

# ---------- 絵 ----------
BG = T.background(center=(W / 2, 1000))
def _frame_layer():
    lay = np.zeros((H, W, 3), np.float32); cv2.rectangle(lay, (int(BX0) - 4, int(BY0) - 4), (int(BX1) + 4, int(BY1) + 4), (.62, .64, .74), 3, cv2.LINE_AA); return lay
FRAME = _frame_layer()
Q1 = T.tr("壁に当たるたび、4つの小さい三角形に割れる", "Every wall hit splits it into 4 smaller triangles"); Q2 = T.tr("4096枚は、もとの三角形にもどれる？", "Can 4,096 pieces become one triangle again?")
def make_frame(fi):
    fi = fi % NF; t = fi / FPS; st, mix = state(t); buf = BG.copy(); buf = 1 - (1 - buf) * (1 - FRAME * .9)
    fade = T.sstep(T_FADE, DUR - .25, t)                                    # もよう → 1色（頭の絵と同じ）
    sh = np.zeros((H, W), np.float32); col = np.zeros((H, W, 3), np.uint8); al = np.zeros((H, W), np.uint8); polys = []
    for j, (i, x, y, th) in enumerate(st):
        L, lv, nc, hc = SH[i]; c, s = math.cos(th), math.sin(th); wv = lv @ np.array([[c, s], [-s, c]]) + (x, y); m = 0.0 if mix is None else mix[j]
        cc = LCOL[L] * (1 - m) + PCOL[min(5, nc)] * m
        tk = TFL[min(5, nc)]
        if tk <= t < tk + 1.2: cc = cc * (1 + .45 * math.exp(-(t - tk) / .28))   # もようの色ごとに、順に光る（生成り → 藍）
        cc = cc * (1 - fade) + LCOL[0] * fade; polys.append((wv, cc, L))
    for wv, cc, L in polys:
        if L <= 4: o = max(2.0, 9 - 2 * L); cv2.fillPoly(sh, [np.round((wv + (o * .6, o)) * 16).astype(np.int32)], 1.0, cv2.LINE_AA, 4)
    if sh.any(): buf *= (1 - .38 * cv2.GaussianBlur(sh, (0, 0), 6))[..., None]
    for wv, cc, L in polys:
        q = np.round(wv * 16).astype(np.int32); c8 = tuple(int(v * 255) for v in np.clip(cc, 0, 1)); cv2.fillPoly(col, [q], c8, cv2.LINE_AA, 4); cv2.fillPoly(al, [q], 255, cv2.LINE_AA, 4)
    a = (al.astype(np.float32) / 255)[..., None]; buf = buf * (1 - a) + col.astype(np.float32) / 255 * a
    z = 1 + .85 * (T.sstep(T_PAT + .3, T_PAT + 2.0, t) - T.sstep(T_FADE - .2, DUR - .3, t)) + .22 * T.sstep(T_PAT + 1.2, T_FADE, t) * (1 - T.sstep(T_FADE - .2, DUR - .3, t))   # もようが出たら、寄って細かい所を見せる → 引いて頭の絵へ
    if z > 1.001: buf = cv2.warpAffine(buf, np.float32([[z, 0, HOME[0] * (1 - z)], [0, z, (HOME[1] + 20) * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    nd = int(np.searchsorted(EVT, t, "right"))
    for tm, L, x, y in EV[max(0, nd - 30):nd]:                                # 割れた所が、ほんのり光る
        if t - tm < .35: T.add_glow(buf, T.glow(int(30 + 110 * .5 ** (L - 1))), x, y, tuple(int(v * 255) for v in LCOL[L]), gain=.30 * (1 - (t - tm) / .35) ** 1.5)
    n = len(st) if t < T_FADE else (len(st) if fade < .5 else 1)
    def draw(d):
        T.fit_text(d, (W / 2, 190), Q1, 44, 840, (244, 244, 250, 255)); T.fit_text(d, (W / 2, 270), Q2, 54, 840, (255, 226, 122, 255))
        d.text((W / 2 - 14, 1630), T.tr("三角形の数", "Triangles"), font=T.fnt(38), fill=(196, 202, 224, 255), anchor="rm"); d.text((W / 2 + 10, 1628), f"{n:,}", font=T.fnt(68), fill=(244, 244, 250, 255), anchor="lm")
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "info":
        cnt = np.array([len(f) for f in FR]); print("長さ", round(DUR, 2), "／ 最後の数", cnt[-1], "／ 割れた回数", len(EV), "／ 全部割れきる", round(float(np.argmax(cnt >= NMAX)) / FPS, 2) if cnt[-1] >= NMAX else "まだ", "／ 16・64・256 になる", [round(float(np.argmax(cnt >= k)) / FPS, 2) for k in (16, 64, 256)])
        nt = notes(); ts = np.array([x[0] for x in nt]); print("音", len(nt), list(np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0])); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 3.5, 7, 11, T_RET - .5, T_RET + 4, T_RET + 7.5, T_PAT + 1.5, T_FADE + 1.2, DUR - .1]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_trisplit/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        print("ok"); sys.exit()
    os.makedirs("output", exist_ok=True); out = f"output/trisplit1_{T.LANG}.mp4"; wav = f"build_trisplit/a_{T.LANG}.wav"; audio(wav); T.encode(NF + 1, make_frame, wav, out); print(out, round(DUR, 2), "秒")
