# canonbowl2.py — カノンの坂の続き。同じ坂のつくりで、いちばん有名なところ（19〜22小節の速い旋律）を出す。手前の2小節（17〜18小節）から入り、玉3つ 4.8秒おき（24秒でつながる）
#   12/29 坂のショート（vYlAoIke4G4）が1日8時間で46.4万回。いちばん上のコメント「カノンの1番ドパれる部分来なくて今寸止めみたいになってる」（378いいね）→ 持ち主「規模を大きくする続編ではなく、止めていた見せ場を出す続編。これだ」
#   音は tools/canonfull.py（Mutopia の楽譜データ）の 8〜10番めのまとまり。絵と動きのきまりは canonbowl と同じ
#   きまり：坂は1本・同じ傾き。玉は同じ速さで転がり、板の長さ＝音の長さ、板の幅＝音の高さ（広いほど低い）。板の境目を越えた瞬間に鳴る
#           3つとも同じ道を通るので、2小節おくれの同じ旋律が重なる＝カノン。玉は上から飛びこみ、最後はまん中の穴へ落ちる（重力は1つ）
import os, sys, math, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, chordwood as C
import canonroad as R, canonfull as F
cv2.setNumThreads(1)
# 12/29 持ち主「2倍遅くていいよ」→ 4分音符 0.6秒 → 1.2秒。坂の形は同じで玉の速さが半分。跳ねる高さが同じになるよう重力は4分の1（全体がゆっくりになった形）
W, H, FPS = 1080, 1920, 60; Q = R.Q * 2; P0, P1 = 5, 12; _A = [n for n in F.notes(Q) if P0 * 8 * Q - 1e-6 <= n[0] < P1 * 8 * Q - 1e-6]; _T0 = P0 * 8 * Q; NK = len(_A); ONE = (P1 - P0) * 8 * Q; TK = np.array([n[0] - _T0 for n in _A] + [ONE]); DUR = np.array([n[1] for n in _A]); MID = np.array([n[3] for n in _A])
ENT = [0.0, 8 * Q, 16 * Q]; LOOP = ONE + 16 * Q; NF = int(round(LOOP * FPS))
# 12/29 持ち主「2フレーズ前からスタートしましょうか。あと2フレーズ奥まで」→ 6〜12番めのまとまり（13〜26小節）。さらに「あと1フレーズのばすと」→ 13番めまで（13〜28小節、96秒）。坂が長くなるので、周の間をつめて（PIT 104→74）5周あまりにする
ROUT, PIT, VEL, HT, RB, G = 500.0, 74.0, 150.0, 215.0, 17.0, 600.0; EL = math.radians(48); SE, CE = math.sin(EL), math.cos(EL); DD, FF, CYS = 2600.0, 2130.0, 1010.0; A0 = -2.5
th = np.linspace(-.9, 2 * math.pi * 6.2, 160000); rr = ROUT - PIT * th / (2 * math.pi); dth = np.diff(th); CUM = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rr), rr[:-1] * dth))]); CUM -= np.interp(0, th, CUM); LT = VEL * ONE
def plan(s, off=0.0):
    t = np.interp(s, CUM, th); r = np.interp(s, CUM, rr) + off; return r * np.cos(A0 + t), r * np.sin(A0 + t)
def hgt(s): return HT * (1 - s / LT) + 26
def proj(x, y, z): s = FF / (DD - y * SE - z * CE); return W / 2 + x * s, CYS - (y * CE - z * SE) * s, s
# 12/29 持ち主「あとモデリングもうちょい綺麗に」→ 長尺で決めた形にそろえる：板の幅をほぼ同じに（輪のふちがなめらか）、色は茶色6色（こげ茶〜アイボリー）を2小節のまとまりごとに
PAL = [np.array(c) for c in [(.45, .30, .19), (.76, .58, .39), (.55, .38, .24), (.84, .71, .52), (.66, .47, .30), (.91, .82, .65)]]
def klen(m): return 62 * 2 ** (-(m - 71) / 120.0)
LIGHT = np.array([-.55, .83])
def make_tread(k, sa, sb, f0=0.0, f1=1.0, full=None):      # f0〜f1：板の中のどの部分か（小片に分けて描くとき。木目は板1枚ぶんを切り分け、小片どうしの間の壁は描かない）
    hw = klen(MID[k]) / 2; ss = np.linspace(sa, sb, max(2, int((sb - sa) / 14) + 2)); n = len(ss)
    u = min(1, max(0, (MID[k] - 55) / 31)); tone = (PAL[int(TK[k] / (8 * Q) + 1e-6) % len(PAL)] * (.88 + .16 * u)).astype(np.float32)
    Lx, Lz = plan(ss, hw); Rx, Rz = plan(ss, -hw); hh = hgt(ss); ox = np.concatenate([Lx, Rx[::-1]]); oz = np.concatenate([Lz, Rz[::-1]]); oh = np.concatenate([hh, hh[::-1]])
    tx, ty, _ = proj(ox, oh, oz); bx, by, _ = proj(ox, 0 * oh, oz); x0 = int(math.floor(min(tx.min(), bx.min()))) - 2; y0 = int(math.floor(min(ty.min(), by.min()))) - 2; x1 = int(math.ceil(max(tx.max(), bx.max()))) + 3; y1 = int(math.ceil(max(ty.max(), by.max()))) + 3
    w2, h2 = (x1 - x0) * 2, (y1 - y0) * 2; img = np.zeros((h2, w2, 4), np.float32); P = lambda X, Y: np.stack([(X - x0) * 2, (Y - y0) * 2], -1); tp, bp = P(tx, ty), P(bx, by); m = len(ox); walls = []
    for i in range(m):
        if (i == n - 1 and f1 < 1 - 1e-6) or (i == m - 1 and f0 > 1e-6): continue
        j = (i + 1) % m; ex, ez = ox[j] - ox[i], oz[j] - oz[i]; nn = np.array([ez, -ex]) / max(1e-6, math.hypot(ex, ez)); cxm, czm = (ox[i] + ox[j]) / 2, (oz[i] + oz[j]) / 2
        if nn[0] * (cxm - ox.mean()) + nn[1] * (czm - oz.mean()) < 0: nn = -nn
        walls.append((czm, i, j, .30 + .26 * max(0, float(nn @ LIGHT)) + .10 * max(0, nn[1])))
    for czm, i, j, sh in sorted(walls):
        q = np.round(np.array([tp[i], tp[j], bp[j], bp[i]]) * 16).astype(np.int32); mk = np.zeros((h2, w2), np.uint8); cv2.fillConvexPoly(mk, q, 255, cv2.LINE_8, 4)
        yy = np.arange(h2, dtype=np.float32)[:, None]; ytop = min(tp[i][1], tp[j][1]); ybot = max(bp[i][1], bp[j][1]); gr = 1 - .55 * np.clip((yy - ytop) / max(1, ybot - ytop), 0, 1) ** .8; f = mk > 0; col = tone * sh
        img[..., :3] = np.where(f[..., None], col * gr[..., None], img[..., :3]); img[..., 3] = np.where(f, 1, img[..., 3])
    bd = T.wood_stack(max(8, int(hw * 2)), max(8, int(full or (sb - sa))), 1, seed=200 + k, gap=0, tones=(tone, tone * .90)); bd = bd[int(bd.shape[0] * f0):max(int(bd.shape[0] * f0) + 2, int(bd.shape[0] * f1))]; bd = (bd[..., :3] * bd[..., 3:4] + tone * .9 * (1 - bd[..., 3:4])).astype(np.float32); bh, bw = bd.shape[:2]; top = np.zeros((h2, w2), np.float32)
    for i in range(n - 1):
        ya, yb = bh * i / (n - 1), bh * (i + 1) / (n - 1); src = np.float32([[0, ya], [bw, ya], [bw, yb], [0, yb]]); dst = np.float32([tp[i], tp[m - 1 - i], tp[m - 2 - i], tp[i + 1]])
        wp = cv2.warpPerspective(bd, cv2.getPerspectiveTransform(src, dst), (w2, h2), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); mk = np.zeros((h2, w2), np.uint8); cv2.fillConvexPoly(mk, np.round(dst * 16).astype(np.int32), 255, cv2.LINE_8, 4); f = mk > 0
        img[..., :3] = np.where(f[..., None], wp, img[..., :3]); img[..., 3] = np.where(f, 1, img[..., 3]); top = np.where(f, 1, top)
    img[..., :3] *= img[..., 3:4]; sm = cv2.resize(img, (w2 // 2, h2 // 2), interpolation=cv2.INTER_AREA); tm = cv2.resize(top, (w2 // 2, h2 // 2), interpolation=cv2.INTER_AREA); cz = float(plan((sa + sb) / 2)[1]); return (cz, x0, y0, sm, tm)
_MP = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"; _MC = {}
def MIN(sz):      # 極太の明朝（Noto Serif CJK JP Black）
    from PIL import ImageFont
    if "i" not in _MC: _MC["i"] = next((i for i in range(8) if "JP" in " ".join(ImageFont.truetype(_MP, 20, index=i).getname())), 0)
    if sz not in _MC: _MC[sz] = ImageFont.truetype(_MP, sz, index=_MC["i"])
    return _MC[sz]
TDP = (8 - P0) * 8 * Q; DOPA = (TK[:NK] >= TDP - 1e-6) & (TK[:NK] < TDP + 2 * 8 * Q - 1e-6); DOFF = np.clip((TK[:NK] - TDP) / (2 * 8 * Q), 0, 1) * 1.1; FXC = np.array([1.0, .86, .55], np.float32)
# 12/29 持ち主「ドパの板エフェクトかなり効いてるのでもう少し持続させようかな。例えば3球が同時になったときとか」→ ドパの区間に玉がいる間、玉3つが同じ瞬間に板を踏むたびに、弱い波をもう一度走らせる
_on = [set(np.round(ENT[b] + TK[:NK], 3)) for b in range(3)]; EV3 = np.array(sorted(x for x in _on[0] if x in _on[1] and x in _on[2] and TDP + 16 * Q - 1e-6 <= x < TDP + 32 * Q))
def over(buf, x0, y0, p):
    h, w = p.shape[:2]; a, b, c, d = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if c > a and d > b: s = p[b - y0:d - y0, a - x0:c - x0]; q = buf[b:d, a:c]; q *= 1 - s[..., 3:4]; q += s[..., :3]
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); dd_ = np.hypot((xx_ - W / 2) / 800, (yy_ - CYS) / 1050); BG = (np.array([.17, .115, .08], np.float32) * (np.clip(1.08 - dd_, .18, 1) ** 1.7)[..., None]).astype(np.float32)
# 12/29 持ち主「モデリングところどころかけてる板があるんだよな」→ 原因：長い板を1枚の絵として奥行きの順に重ねていたので、となりの輪と前後が入れかわる所があった。長い板は34px以下の小片に分けて描く（動きと光り方は板ごとのまま）
TR = []; KOF = []; MIDP = []
for _k in range(NK):
    _sa, _sb = VEL * TK[_k], VEL * TK[_k + 1] - 5; _n = max(1, int(math.ceil((_sb - _sa) / 34)))
    for _j in range(_n): TR.append(make_tread(_k, _sa + (_sb - _sa) * _j / _n, _sa + (_sb - _sa) * (_j + 1) / _n, _j / _n, (_j + 1) / _n, _sb - _sa)); KOF.append(_k); MIDP.append(_j == _n // 2)
BCOL = [C.col(0), C.col(4.5), C.col(9)]; SPR = [T.sprite(c, 26) for c in BCOL]
LEN = VEL * DUR - 5; SK = VEL * TK[:NK] + LEN / 2; PK = np.stack([*plan(SK), hgt(SK)], 1)      # 板のまん中＝着地する点（x, z, 高さ）
SCK = [float(proj(PK[k, 0], PK[k, 2], PK[k, 1])[2]) for k in range(NK)]; LCOL = np.array([1.0, .93, .80], np.float32); GL = T.glow(30)
VX = (PK[-1, :2] - PK[-2, :2]) / DUR[-2]; DIR = -PK[-1, :2] / np.hypot(*PK[-1, :2]); VOUT = DIR * np.hypot(*VX) * 1.15
def ball(tau):      # (x, 玉の底の高さ, z, 濃さ, 着地からの秒, 影を落とす高さ)。板から板へ、同じ重力の放物線で跳ぶ。跳ぶ高さは音の長さの2乗に比例
    if tau < 0: return PK[0, 0], PK[0, 2] + .5 * G * tau * tau, PK[0, 1], 1.0, 9.0, PK[0, 2]
    j = min(NK - 1, int(np.searchsorted(TK, tau, "right")) - 1); e = tau - TK[j]
    if j == NK - 1:                                   # 最後の板から、まん中の穴へ跳んで落ちる
        x, z = PK[j, :2] + VOUT * e; y = PK[j, 2] + .5 * G * .15 * e - .5 * G * e * e; return x, y, z, max(0.0, min(1, (y + 150) / 90)), e, None
    D = DUR[j]; u = e / D; q = PK[j] + (PK[j + 1] - PK[j]) * u; return q[0], q[2] + .5 * G * e * (D - e), q[1], 1.0, e, q[2]
def dips(taus):     # 板のしずみ（ばね）。当たった板が沈んでゆれ戻る。となりの板にも少し遅れて伝わる
    d = np.zeros(NK)
    for tau in taus:
        e = tau - TK[:NK]
        for j, (amp, dl) in [(j, (.56 ** abs(j), .042 * abs(j))) for j in range(-7, 8)]:
            e2 = e - dl; v = np.where((e2 >= 0) & (e2 < .9), 13 * amp * np.exp(-np.maximum(e2, 0) / .13) * np.cos(2 * np.pi * e2 / .26), 0); d += np.roll(v, j) if j == 0 else (np.concatenate([np.zeros(j), v[:-j]]) if j > 0 else np.concatenate([v[-j:], np.zeros(-j)]))
    return d
def frame(fi):
    t = (fi % NF) / FPS; buf = BG.copy(); lit = {}; items = [(tr[0], 0, k) for k, tr in enumerate(TR)]; bl = {}; taus = []
    for b in range(3):
        tau = (t - ENT[b]) % LOOP
        if tau > LOOP - .62: tau -= LOOP
        if tau > ONE + .5: continue
        x, y, z, al, e, gh = ball(tau)
        if al <= 0: continue
        bl[b] = (x, y, z, al, tau, e); items.append((float(z) + 26, 1, (b, x, y, z, al, e, gh)))
        if tau >= 0:
            taus.append(tau); ee = tau - TK[:NK]
            for k in np.nonzero((ee >= 0) & (ee < .7))[0]: lit[k] = max(lit.get(k, (0, 0)), (.46 * math.exp(-ee[k] / .2), b))
    dp = dips(taus)
    FX = np.zeros(NK)      # ドパの区間に玉が入るたびに、その区間の板を光の波が走りぬけて少し持ち上がる（12/29 持ち主「ドパパートに突入したら板自体にもすこし印象的なエフェクトかけたい」）
    for st in range(3):
        e = t - TDP - st * 8 * Q
        if -.2 < e < 1.6: FX += np.where(DOPA, np.exp(-((e - DOFF) / .12) ** 2), 0) * (.8 + .2 * st)
    for ev in EV3[(EV3 > t - 1.5) & (EV3 < t + .2)]: FX += np.where(DOPA, np.exp(-((t - ev - DOFF) / .12) ** 2), 0) * .55
    FX = np.minimum(FX, 1.3)
    dp = dp - 4 * FX      # 「気づくか気づかないくらいのエフェクトでいい」→ 持ち上がり4px・明るさは弱く
    for b, b2 in ((0, 1), (1, 2), (2, 0)):                                  # 玉どうしをつなぐ糸（入った順に 1-2-3）。奥行きの順にまぜて描くので、手前の柱には隠れる
        if b in bl and b2 in bl and bl[b][4] >= 0 and bl[b2][4] >= 0:
            A, B = bl[b], bl[b2]; pu = math.exp(-A[5] / .22) if abs(A[5] - B[5]) < .02 else 0.0; al = min(A[3], B[3], 1, A[4] / .3, B[4] / .3) * (.55 + .45 * pu); pa, pb = np.array([A[0], A[1] + RB, A[2]]), np.array([B[0], B[1] + RB, B[2]])
            for i in range(14): q0, q1 = pa + (pb - pa) * i / 14, pa + (pb - pa) * (i + 1) / 14; items.append((float((q0[2] + q1[2]) / 2) + 26, 2, (proj(*q0)[:2], proj(*q1)[:2], al, pu)))
    for key, kind, d in sorted(items, key=lambda q: (q[0], q[1])):
        if kind == 0:
            _, x0, y0, p, tm = TR[d]; kk = KOF[d]; dy = dp[kk] * CE * SCK[kk]
            if abs(dy) > .03:
                iy = int(math.floor(dy)); fy = dy - iy; y0 += iy; M = np.float32([[1, 0, 0], [0, 1, fy]]); h, w = tm.shape; p = cv2.warpAffine(p, M, (w, h + 1)); tm = cv2.warpAffine(tm, M, (w, h + 1))
            over(buf, x0, y0, p)
            if kk in lit:
                a, b = lit[kk]; c = np.array(BCOL[b], np.float32) / 255; h, w = tm.shape; ya, xa = max(0, y0), max(0, x0); r = buf[ya:y0 + h, xa:x0 + w]; mm = tm[ya - y0:, xa - x0:][:r.shape[0], :r.shape[1]]; r[:] = 1 - (1 - r) * (1 - (mm * a)[..., None] * c)
                pass
            if FX[kk] > .02:
                h, w = tm.shape; ya, xa = max(0, y0), max(0, x0); r = buf[ya:y0 + h, xa:x0 + w]; mm = tm[ya - y0:, xa - x0:][:r.shape[0], :r.shape[1]]; r[:] = 1 - (1 - r) * (1 - (mm * min(1, FX[kk]) * .30)[..., None] * FXC)
            if kk in lit:
                a, b = lit[kk]
                if a > .2 and MIDP[d]: gx, gy, gs = proj(PK[kk, 0], PK[kk, 2], PK[kk, 1]); T.add_glow(buf, GL, gx, gy, BCOL[b], (a - .2) * .9)
        elif kind == 2:
            (ax, ay), (bx, by), al, pu = d; x0, y0 = int(min(ax, bx)) - 4, int(min(ay, by)) - 4; x1, y1 = int(max(ax, bx)) + 5, int(max(ay, by)) + 5; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
            if x1 > x0 and y1 > y0: m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.line(m, (int((ax - x0) * 16), int((ay - y0) * 16)), (int((bx - x0) * 16), int((by - y0) * 16)), 255, 2 if pu < .35 else 3, cv2.LINE_AA, 4); f = (m.astype(np.float32) / 255 * al)[..., None]; r = buf[y0:y1, x0:x1]; r[:] = r * (1 - f) + LCOL * f
        else:
            b, x, y, z, al, e, gh = d; X, Y, s = proj(x, y + RB, z)
            if gh is not None: gx, gy, gs = proj(x, gh, z); hh = max(0, y - gh); R.shade(buf, gx + 3 + hh * .06, gy + 2, (12 + hh * .09) * gs, .46 / (1 + hh / 45))
            sz = max(4, int(round(SPR[b].shape[0] * s * RB / 26))); sp = cv2.resize(SPR[b], (sz, sz), interpolation=cv2.INTER_AREA)
            if e < .2: k = 1 - .17 * math.exp(-e / .045); sp = C.squash(sp, k); Y += sz * (1 - k) * .3
            T.blit(buf, sp, X, Y, al)
    def draw(dr):      # 12/29 持ち主「上の文字をカウントダウンにして少し大きく。極太い明朝体」「有名な〜ではなく ドパァ にしておいて。これはもうふざけていい」
        TD = (8 - P0) * 8 * Q      # いちばん有名な旋律（9番めのまとまり）に1つめの玉が入る時刻
        if t < TD:
            a = int(255 * min(1, t / .4, (TD - t) / .15 + .0)); n = int(math.ceil(TD - t)); f1, f2 = MIN(44), MIN(84); s1, s2, s3 = "ドパるまであと", str(n), "秒"; w = dr.textlength(s1, font=f1) + dr.textlength(s2, font=f2) + dr.textlength(s3, font=f1) + 16; x = W / 2 - w / 2
            dr.text((x, 262), s1, font=f1, fill=(246, 238, 226, a), anchor="ls"); x += dr.textlength(s1, font=f1) + 8; dr.text((x, 266), s2, font=f2, fill=(255, 214, 128, a), anchor="ls"); x += dr.textlength(s2, font=f2) + 8; dr.text((x, 262), s3, font=f1, fill=(246, 238, 226, a), anchor="ls")
        elif t < ONE + .4:      # 「ドパァはもっとじんわりいやらしく出てきて欲しい。あともっと小さくていい」→ ぽんと出さず、1.8秒かけてにじみ出る。字の間がゆっくり広がる。玉が入るたびに「ァ」が1つ、同じようににじんで増える
            ez = lambda v: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, v))); fo = min(1, max(0, (ONE + .4 - t) / .6)); f = MIN(int(92 * (.94 + .06 * ez((t - TD) / 4.0)))); sp = 4 + 14 * ez((t - TD) / 24.0)
            chs = [(c, ez((t - TD) / 1.8)) for c in "ドパァ"] + [("ァ", ez((t - TD - (i + 1) * 8 * Q) / 1.8)) for i in range(2)]; chs = [(c, a) for c, a in chs if a > 0]
            w = sum((dr.textlength(c, font=f) + sp) * (1 if i < 3 else a) for i, (c, a) in enumerate(chs)) - sp; x = W / 2 - w / 2
            for i, (c, a) in enumerate(chs): dr.text((x, 262), c, font=f, fill=(255, 214, 128, int(255 * a * fo)), anchor="ls"); x += (dr.textlength(c, font=f) + sp) * (1 if i < 3 else a)
        # 英語のあしらいを多めに（12/29「あと英語のあしらいおおめで」。飾り。訳と文は Claude）
        fe = T.fnt(22, False); ec = (190, 178, 160, 255)
        fd = MIN(46); x = W / 2 - (sum(dr.textlength(c, font=fd) for c in "ドパカノン") - 4 * 5) / 2      # 「下の空いてるところにドパカノンって小さめに入れといて」（カタカナは詰める）
        for c in "ドパカノン": dr.text((x, 1612), c, font=fd, fill=(246, 238, 226, 255), anchor="ls"); x += dr.textlength(c, font=fd) - 5
        dr.text((W / 2, 318), ("COUNTDOWN TO THE FAMOUS PART" if t < TD else "DOPAMINE, SLOWLY" if t < ONE + .4 else "ONCE MORE FROM THE TOP"), font=fe, fill=(190, 178, 160, 200), anchor="mm")
        dr.text((W / 2, 150), "MOSO HEALING PRESENTS  /  CANON SLOPE NO. 2", font=fe, fill=(170, 158, 142, 255), anchor="mm")      # 「英語のあしらい下はok 上を増やしたい」→ 上に2行足す
        dr.text((W / 2, 352), "THREE BALLS FOLLOW ONE ANOTHER DOWN THE SAME SLOPE", font=T.fnt(20, False), fill=(160, 150, 134, 255), anchor="mm")
        dr.text((W / 2, 1668), "PACHELBEL'S CANON IN D  /  BARS 13 TO 26", font=fe, fill=ec, anchor="mm")
        dr.text((W / 2, 1706), "ONE SLOPE, THREE BALLS, TWO BARS APART", font=T.fnt(26, False), fill=ec, anchor="mm")
        dr.text((W / 2, 1744), "SAME MELODY, 9.6 SECONDS LATER, AGAIN AND AGAIN", font=fe, fill=ec, anchor="mm")
        dr.text((70, 1840), "NO. 2", font=fe, fill=(150, 140, 126, 255), anchor="lm"); dr.text((W - 70, 1840), "MOSO HEALING", font=fe, fill=(150, 140, 126, 255), anchor="rm")
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)
_DSC = [2, 4, 6, 7, 9, 11, 13]      # ニ長調の音階
def harm(m):
    """ドパの区間で重ねる高い音。低い音（高いミより下）には、音階で3度上をさらに1オクターブ上で（＝10度上のハモリ）。高い音には1オクターブ上
       12/29 持ち主「ドパパートの時だけ低音にハモリの高音入れたい」"""
    if m > 76: return m + 12
    pc = (m - 2) % 12 + 2; o = (m - 2) // 12
    if pc not in _DSC: return m + 12
    i = _DSC.index(pc) + 2; return 12 * (o + i // 7) + _DSC[i % 7] + 12
def audio(path):      # 長尺（canonlong）で決めた音：板は rosewood・響き .07/0.7秒・4.5kHz から上を3dB下げる（持ち主「完璧」）
    import wave
    P = 1.0; a = T.Audio(LOOP + 4, mat="rosewood", max_same=8, window=.012)
    for b in range(3):
        for k in range(NK): a.note(P + ENT[b] + TK[k], int(MID[k]), vel=(.70 if DUR[k] >= Q * .5 else .58 if DUR[k] >= Q * .25 else .50), pan=(.36, .5, .64)[b], mat="rosewood")
    # 12/29 持ち主「例のパートはちょっとどぱれるように少し印象的なサウンドエフェクトつけましょうか」→ 有名な旋律（9・10番めのまとまり）に入る所で：
    #   ① 玉が入る瞬間に澄んだ高い音を2つ（レとラ）、② その区間の音に1オクターブ上をうすく重ねる、③ 1つめの玉が入る所だけ低いレをふくらませる。耳では確かめていない
    TD = (8 - P0) * 8 * Q
    for b in range(3):
        a.note(P + ENT[b] + TD, 86, vel=.34 + .08 * b, pan=(.36, .5, .64)[b], mat="karo"); a.note(P + ENT[b] + TD + .02, 93, vel=.24 + .06 * b, pan=(.64, .5, .36)[b], mat="karo")
        for k in range(NK):
            if TD - 1e-6 <= TK[k] < TD + 2 * 8 * Q - 1e-6: a.note(P + ENT[b] + TK[k], harm(int(MID[k])), vel=(.14 if MID[k] <= 76 else .13), pan=(.36, .5, .64)[b], mat="rosewood")
    # 「すこーしリバーブかけようかドパパートだけ」→ その区間の音（旋律と1オクターブ上）だけを別に並べ、その響きだけを少し足す（量 .09・長さ 1.0秒）
    import kalimba as K
    lg = T.Audio(LOOP + 4, mat="rosewood", max_same=8, window=.012); cap = {}; room0 = K.room
    for b in range(3):
        for k in range(NK):
            if TD - 1e-6 <= TK[k] < TD + 2 * 8 * Q - 1e-6: lg.note(P + ENT[b] + TK[k], int(MID[k]), vel=(.70 if DUR[k] >= Q * .5 else .58 if DUR[k] >= Q * .25 else .50), pan=(.36, .5, .64)[b], mat="rosewood"); lg.note(P + ENT[b] + TK[k], harm(int(MID[k])), vel=(.14 if MID[k] <= 76 else .13), pan=(.36, .5, .64)[b], mat="rosewood")
    K.room = lambda st, x_, y_: cap.setdefault("L", st.copy())
    lg.write(path + ".long.wav", room=(0, .1), under=None, target_rms=.13)
    K.room = lambda st, x_, y_: room0(st, .07, .7) + (room0(cap["L"], .09, 1.0) - cap["L"])
    a.write(path + ".raw.wav", room=(.07, .7), under=None, target_rms=.13); K.room = room0
    w = wave.open(path + ".raw.wav"); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768
    N0 = int(round(LOOP * T.SR)); x = x[int(P * T.SR):]; tl = x[N0:].copy(); x = x[:N0].copy(); x[:len(tl)] += tl
    i0 = int((TD - .5) * T.SR); m = int(3.0 * T.SR); tt = np.arange(m) / T.SR; sw = (np.sin(2 * np.pi * 73.42 * tt) + .5 * np.sin(2 * np.pi * 146.83 * tt)) * np.sin(np.pi * tt / 3.0) ** 2 * .05; x[i0:i0 + m] += sw[:, None]
    x *= .85 / max(.85, float(np.abs(x).max()))
    w = wave.open(path + ".dry.wav", "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path + ".dry.wav", "-af", "highshelf=f=4500:g=-3", path], check=True)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "audio": audio(sys.argv[2])
    if c == "info": print(NF, LOOP, NK)
    if c == "stills": [cv2.imwrite(f"{sys.argv[3]}{n:02d}.jpg", cv2.resize(frame(round(float(q) * FPS)), (720, 1280), interpolation=cv2.INTER_AREA)[..., ::-1]) for n, q in enumerate(sys.argv[2].split(","))]
    if c == "part":
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
