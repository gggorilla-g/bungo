# twinroom.py — 上と下から打った玉は、まん中の小さな鏡で出会う？ 鏡をはずすと？（縦のショート・ループ）
#   持ち主 12/1 の録画から（docs/trend/backlog.md「背中合わせの鏡」：2つの楕円を縦につなぎ、まん中に小さな鏡。玉が全部1点に集まる？）
#   まねたのは、しくみと見せ方（2つの楕円の部屋・まん中の鏡・通った道が線で残る・玉が倍々）。形の寸法・色・音・文字・結末は自前
#   mirrorweb1（楕円1つ・下から打って上の鏡へ）とのちがい：部屋が2つで上下から同時に打つ／途中で鏡をはずす／はずしたあとは上下の玉が入れかわり、4回跳ね返ってもとの点にもどる
#   決まり（事実。乱数なし）
#     ・楕円の一方の焦点を出て壁で跳ね返った玉は、必ずもう一方の焦点へ向かう。道の長さはどれも同じ（2a）→ 同時に打てば同時に着く
#     ・2つの楕円は、まん中の焦点を共有している。まん中の鏡は、その焦点を中心にした小さな円（上の半分と下の半分＝背中合わせ）→ 当たった玉は来た道をそのまま戻る
#     ・鏡をはずすと、玉は焦点を通りぬけて向こうの部屋へ。向こうの楕円でも同じ決まりなので、向こうの焦点に全部が同時に着く。4回跳ね返ると、打った点に、打った向きでもどる
#     ・打つ向きは、壁のない所（2つの部屋のつなぎ目）へ出ていく向きと、その反対の向きを除いた範囲に等間隔
#   音：玉が壁に当たるたびに1音ずつ、カリンバの音（持ち主 12/1「カリンバにして音」。その前は空洞のある木。高い所ほど高い音。その時の和音の音だけ。束ねない）。全部がそろう瞬間は、和音を下から上へ流す。打つ瞬間に低い音を1つ
#   python3 tools/twinroom.py test ／ stills ／ strip ／ all（LANG_OUT=en で英語）→ output/twinroom1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "hollow")
CX, YM = W / 2, 1030.0                               # まん中の焦点（2つの楕円が共有）
BB, SUM = 320.0, 690.0                               # 短い半径、a + c（上のはし 340・下のはし 1720）
A = (SUM + BB * BB / SUM) / 2; C = SUM - A           # 長い半径、中心から焦点まで
FM = np.array([CX, YM]); FB = np.array([CX, YM + 2 * C]); FT = np.array([CX, YM - 2 * C]); CB = np.array([CX, YM + C]); CT = np.array([CX, YM - C])
RM = 26.0                                            # まん中の鏡の半径
ALPHA = math.atan2(BB * BB / A, 2 * C)               # つなぎ目（壁のない所）が、焦点から見てひらいている角度（真上から）
TH0, TH1 = ALPHA + math.radians(2.5), math.pi - ALPHA - math.radians(2.5)
V = 362.0
MIRROR = [4, 8, 16, 32, 64, 128]                     # 鏡ありの回：1つの部屋の玉の数
OPEN = [256, 512, 1024, 1024]                        # 鏡なしの回（最後の2回は同じ玉がそのまま進む）
LM, LO = 2 * (2 * A - RM), 4 * A                     # 1回の道のり：鏡あり（行って戻る）／鏡なし（向こうの焦点まで）
ROUNDS = []; _t = 0.0
for n_ in MIRROR: ROUNDS.append(("m", n_, _t, LM / V)); _t += LM / V
for j_, n_ in enumerate(OPEN): ROUNDS.append(("o%d" % j_, n_, _t, LO / V)); _t += LO / V
DUR = _t; NF = int(round(DUR * FPS)); T_OPEN = ROUNDS[len(MIRROR)][2]; LEG = 2 * A / V

def wall(cen, p, d):   # 点 p から向き d で進んで、中心 cen の楕円に当たる点
    x, y = p[0] - cen[0], p[1] - cen[1]; dx, dy = d
    a = dx * dx / BB ** 2 + dy * dy / A ** 2; b = 2 * (x * dx / BB ** 2 + y * dy / A ** 2); c = x * x / BB ** 2 + y * y / A ** 2 - 1
    tt = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a); return np.array([p[0] + dx * tt, p[1] + dy * tt])
def orbit(th):
    """下の焦点から、真上から th の向きに打った玉の道（鏡なし）：FB → 壁 → FM → 壁 → FT → 壁 → FM → 壁 → FB。壁が実際にある所に当たったかも返す"""
    p = FB.copy(); d = np.array([math.sin(th), -math.cos(th)]); pts = [p.copy()]; ok = True
    for cen, nxt in ((CB, FM), (CT, FT), (CT, FM), (CB, FB)):
        w = wall(cen, p, d); ok &= bool((w[1] > YM) if cen is CB else (w[1] < YM)); pts += [w, nxt.copy()]; d = (nxt - w) / np.linalg.norm(nxt - w); p = nxt.copy()
    return np.array(pts), ok, d
def thetas(n):
    h = TH0 + (np.arange(n // 2) + .5) / (n // 2) * (TH1 - TH0); return np.concatenate([-h[::-1], h])
def flip(pl): q = pl.copy(); q[..., 1] = 2 * YM - q[..., 1]; return q

COOL = (np.array([.36, .60, .86]), np.array([.58, .48, .90]))    # 下から打つ玉：空色（真横へ打つ玉）→ すみれ（縦の軸に近い向き）
WARM = (np.array([.98, .74, .36]), np.array([.94, .46, .44]))    # 上から打つ玉：こはく → さんご
def pal(n, ab):
    # 鏡をはずしたあとは、同じ道を上の玉と下の玉の両方が通る（向き th の道 ＝ 上下を返した 180度−th の道）。色を「真横からの角度」で決めておくと、重なった色がにごらない（空色＋こはく＝クリーム、すみれ＋さんご＝ばら色）
    f = np.abs(thetas(n)); f = np.abs(2 * (f - TH0) / (TH1 - TH0) - 1); return (ab[0][None] * (1 - f[:, None]) + ab[1][None] * f[:, None]).astype(np.float32)

class Round:
    """1回ぶん：玉の道（折れ線）・道のり・壁に当たる時刻・道の上の点（跡を描くため）"""
    def __init__(self, kind, n):
        self.kind, self.n = kind, n; ths = thetas(n); P = []
        for th in ths:
            pts, ok, _ = orbit(th); assert ok, ("壁のない所に当たった", math.degrees(th))
            if kind == "m": u = (FM - pts[1]) / np.linalg.norm(FM - pts[1]); pl = np.array([pts[0], pts[1], FM - u * RM])
            elif kind == "o1": pl = flip(pts[0:5])          # 上の焦点に集まった「下の玉」が、下へ帰る（向きは打ち直し）
            elif kind == "o3": pl = pts[4:9]                # 同じ玉がそのまま進む（後半の2本の足）
            else: pl = pts[0:5]
            P.append(pl)
        self.cool = np.array(P); self.warm = flip(self.cool)                         # 上から打つ玉は、上下を返した道
        self.cum = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(self.cool, axis=1), axis=2), axis=1)], 1)
        self.len = float(self.cum[0, -1]); assert np.allclose(self.cum[:, -1], self.len, atol=1e-6), "道のりがそろっていない"
        self.pc, self.pw = pal(n, COOL), pal(n, WARM)
        wi = [1] if kind == "m" else [1, 3]                                          # 壁に当たる点
        self.hits = [(self.cum[i, j] / V, i, j) for i in range(n) for j in wi] + ([((2 * self.len - self.cum[i, 1]) / V, i, 1) for i in range(n)] if kind == "m" else [])
        self.ht = np.array([h[0] for h in self.hits]); self.hi = np.array([h[1] for h in self.hits]); self.hj = np.array([h[2] for h in self.hits])
        self._pts = None; assert kind != "m" or abs(2 * self.len - LM) < 1e-6
    def pos(self, s):
        """道のり s の所の玉の位置（下から打つ玉。上は上下を返す）"""
        s = min(max(s, 0.0), self.len); k = np.clip((self.cum <= s).sum(1) - 1, 0, self.cum.shape[1] - 2); r = np.arange(self.n)
        f = ((s - self.cum[r, k]) / (self.cum[r, k + 1] - self.cum[r, k]))[:, None]; return self.cool[r, k] * (1 - f) + self.cool[r, k + 1] * f
    def points(self):
        """跡：道の上の 1 画素ごとの点（道のりの順）→ (画素の番号, 色ごとの重み, 道のり)。下の玉と上の玉の両方"""
        if self._pts is None:
            X, Y, S, I = [], [], [], []
            for i in range(self.n):
                ss = np.arange(0, self.len, 1.0); X.append(np.interp(ss, self.cum[i], self.cool[i, :, 0])); Y.append(np.interp(ss, self.cum[i], self.cool[i, :, 1])); S.append(ss); I.append(np.full(len(ss), i))
            X, Y, S, I = map(np.concatenate, (X, Y, S, I)); o = np.argsort(S, kind="stable"); X, Y, S, I = X[o], Y[o], S[o].astype(np.float32), I[o]
            # 画素の間の位置は、まわり4画素に分けて置く（切り捨てると、細かい線が重なった所に縞が出る）
            Yw = 2 * YM - Y; xi = np.floor(X).astype(np.int32); fx = (X - xi).astype(np.float32); out = []
            for Y_ in (Y, Yw):
                yi = np.floor(Y_).astype(np.int32); fy = (Y_ - yi).astype(np.float32)
                out.append([((yi + dy) * W + xi + dx, (fx if dx else 1 - fx) * (fy if dy else 1 - fy)) for dy in (0, 1) for dx in (0, 1)])
            self._pts = (out[0], out[1], I.astype(np.int32), S)
        return self._pts
RD = [Round(k, n) for k, n, _, _ in ROUNDS]
def tw(n): return .62 * (8 / n) ** .62          # 跡の濃さ：玉が多い回ほど、1本は薄く
def add_trail(acc, k, s0, s1):
    """k 回めの道のうち、道のり s0〜s1 の分を acc に足す"""
    r = RD[k]; ic, iw, I, S = r.points(); a, b = np.searchsorted(S, s0, "left"), np.searchsorted(S, s1, "left")
    if b <= a: return
    w = tw(r.n)
    for corners, pl_ in ((ic, r.pc), (iw, r.pw)):
        cw = pl_[I[a:b]] * w
        for idx, wt in corners:
            for c in range(3): acc[:, c] += np.bincount(idx[a:b], weights=cw[:, c] * wt[a:b], minlength=W * H)
def smax(k): return 0.0 if RD[k].kind == "o3" else RD[k].len          # 鏡ありの回は、帰りは同じ道なので行きだけ描く。最後の回（o3）も、前の回と同じ道の集まりをなぞるので足さない
_ST = {"k": -1, "s": 0.0, "acc": None}
def trail_at(k, s):
    """k 回めの、道のり s までの跡。コマを順番に作るときは、前のコマからの差だけ足す"""
    s = min(s, smax(k))
    if _ST["k"] != k or s < _ST["s"] or _ST["acc"] is None:
        if _ST["acc"] is None or _ST["k"] > k or _ST["k"] < 0 or s < _ST["s"]: _ST["acc"] = np.zeros((W * H, 3), np.float64); k0 = 0
        else: add_trail(_ST["acc"], _ST["k"], _ST["s"], smax(_ST["k"])); k0 = _ST["k"] + 1
        for j in range(k0, k): add_trail(_ST["acc"], j, 0.0, smax(j))
        _ST["k"], _ST["s"] = k, 0.0
    add_trail(_ST["acc"], k, _ST["s"], s); _ST["s"] = s; return _ST["acc"]

# ---------- 絵 ----------
BG = (T.background((CX, YM)) * .0 + np.array([.047, .038, .034], np.float32)).astype(np.float32)
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32); BG *= (1.0 - .35 * np.clip(np.hypot((_xx - CX) / 760, (_yy - YM) / 1250), 0, 1) ** 2)[..., None]; del _yy, _xx
def _room_line():
    lay = np.zeros((H, W, 3), np.float32); g = math.asin(C / A)   # 壁があるのは、つなぎ目の高さ（YM）より外側だけ
    for cen, a0, a1 in ((CT, math.pi - g, 2 * math.pi + g), (CB, -g, math.pi + g)):
        a = np.linspace(a0, a1, 900); p = np.stack([cen[0] + BB * np.cos(a), cen[1] + A * np.sin(a)], 1)
        cv2.polylines(lay, [(p * 16).round().astype(np.int32)], False, (.70, .56, .40), 6, cv2.LINE_AA, 4)
    return lay
FR = _room_line(); FR = np.clip(FR + cv2.GaussianBlur(FR, (0, 0), 7) * .45, 0, 1)
def _mirror():
    lay = np.zeros((H, W, 3), np.float32)
    for a0, a1 in ((188, 352), (8, 172)): cv2.ellipse(lay, (int(CX * 16), int(YM * 16)), (int((RM - 3) * 16), int((RM - 3) * 16)), 0, a0, a1, (.98, .88, .62), 6, cv2.LINE_AA, 4)
    return np.clip(lay + cv2.GaussianBlur(lay, (0, 0), 5) * .5, 0, 1)
MR = _mirror()
def _dots(al_mid):
    lay = np.zeros((H, W, 3), np.float32)
    for f, al in ((FT, 1), (FB, 1), (FM, al_mid)):
        if al > 0: cv2.circle(lay, (int(f[0] * 16), int(f[1] * 16)), 7 * 16, tuple(float(v * al) for v in (.62, .58, .52)), 2, cv2.LINE_AA, 4)
    return lay
FD0, FD1 = _dots(0), _dots(1)

def round_at(t):
    for k, (_, _, t0, ln) in enumerate(ROUNDS):
        if t < t0 + ln or k == len(ROUNDS) - 1: return k, t - t0
def mirror_alpha(t): return (1 - T.sstep(T_OPEN + .15, T_OPEN + 1.0, t)) + T.sstep(DUR - 1.7, DUR - .5, t)
def trail_gain(t): return 1 - T.sstep(DUR - LEG * .92, DUR - .2, t)
def gather(t):
    """全部が1点にそろう瞬間：(時刻, 点, 強さ) の一覧。鏡（または、まん中の点）と、打つ点"""
    ev = []
    for k, (kind, n, t0, ln) in enumerate(ROUNDS):
        g = .45 + .55 * k / (len(ROUNDS) - 1)
        if kind == "m": ev.append((t0 + ln / 2, FM, g, True))
        else: ev += [(t0 + ln / 2, FM, g, True), (t0 + ln, FT, g * .7, False), (t0 + ln, FB, g * .7, False)]
        ev += [(t0, FT, g * .7, False), (t0, FB, g * .7, False)]
    return ev
GATH = gather(0)
def make_frame(fi):
    if fi >= NF: fi = 0                               # 最後のコマ＝最初のコマ（ループ）
    t = fi / FPS; k, e = round_at(t); r = RD[k]; kind, n = r.kind, r.n; s = e * V
    acc = trail_at(k, s).reshape(H, W, 3).astype(np.float32)
    acc = cv2.GaussianBlur(acc, (0, 0), .5) * (1.7 * trail_gain(t)); buf = 1 - (1 - BG) * np.exp(-acc)
    ma = min(1.0, mirror_alpha(t)); buf = 1 - (1 - buf) * (1 - FR) * (1 - MR * ma) * (1 - (FD0 + (FD1 - FD0) * (1 - ma)))
    # 玉（中心が白く、まわりに色のにじみ）と、壁に当たった所の光
    sb = s if kind != "m" or s <= r.len else 2 * r.len - s; pc = r.pos(sb); pw = flip(pc)
    rr = 10 if n <= 8 else 8 if n <= 32 else 6 if n <= 128 else 5 if n <= 256 else 4 if n <= 512 else 3.2
    lay = np.zeros((H, W, 3), np.float32); core = np.zeros((H, W), np.float32)
    m = (e - r.ht > 0) & (e - r.ht < .3)
    for th, i, j in zip(r.ht[m], r.hi[m], r.hj[m]):
        f = (1 - (e - th) / .3) ** 1.5 * .8
        for P_, pl_ in ((r.cool, r.pc), (r.warm, r.pw)):
            cv2.circle(lay, (int(P_[i, j, 0] * 16), int(P_[i, j, 1] * 16)), int((rr + 3) * 16), tuple(float(v * f) for v in pl_[i]), -1, cv2.LINE_AA, 4)
    for P_, pl_ in ((pc, r.pc), (pw, r.pw)):
        for i in range(n):
            q = (int(P_[i, 0] * 16), int(P_[i, 1] * 16)); cv2.circle(lay, q, int(rr * 16), tuple(float(v) for v in pl_[i]), -1, cv2.LINE_AA, 4); cv2.circle(core, q, int(rr * .5 * 16), .85, -1, cv2.LINE_AA, 4)
    lay = np.clip(lay + cv2.GaussianBlur(lay, (0, 0), 7) * .9, 0, 1); buf = 1 - (1 - buf) * (1 - lay); buf = 1 - (1 - buf) * (1 - core[..., None] * np.array([1, .97, .9], np.float32))
    for tg, p, g, big in GATH:
        d = abs(t - tg) if tg < DUR - 1e-6 else min(abs(t - tg), t + 1e-9)        # 最後の「打つ点にそろう」は、頭の「打つ」とつながる
        if d < .45: T.add_glow(buf, T.glow(30 if big else 20), p[0], p[1], (255, 232, 196), g * .75 * math.exp(-d / .12))
    def draw(d):
        T.fit_text(d, (W / 2, 150), T.tr("上と下の玉は、まん中で出会う？", "Top and bottom: do they meet in the middle?"), 60, 820, (244, 240, 232, 255))
        T.fit_text(d, (W / 2, 236), T.tr(f"玉　{2 * n} 個", f"{2 * n} balls"), 56, 820, (250, 212, 150, 255))
        a = T.sstep(T_OPEN - .1, T_OPEN + .3, t) * (1 - T.sstep(T_OPEN + LO / V - .6, T_OPEN + LO / V, t))
        if a > .01: T.fit_text(d, (W / 2, 1806), T.tr("鏡をはずすと？", "Now take the mirror away"), 52, 820, (240, 236, 228, int(255 * a)))
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

# ---------- 音 ----------
CH20 = list(range(8)) * 2 + [4, 5, 6, 7]            # 1本の足に和音1つ：カノン進行を2周 → G D G A（頭の D にもどる）
def audio(path):
    a = T.Audio(DUR + .05, lo=62, hi=86, mat=MAT, chord_len=LEG, max_same=3, window=.012); nwall = ngath = 0; leg0 = 0
    for k, (kind, n, t0, ln) in enumerate(ROUNDS):
        r = RD[k]; ch = (CH20[leg0], CH20[leg0 + 1]); leg0 += 2; g = k / (len(ROUNDS) - 1)
        def chord_of(tt): return ch[0] if tt < ln / 2 else ch[1]
        a.hit(t0 + .004, .02, .5 + .12 * g, chord=ch[0], octave=-1)                                   # 打つ瞬間：低い音を1つ
        # 壁：玉が当たるたびに、その時刻に1音ずつ（持ち主 12/1「バウンドした時は一球ずつ音鳴らさないと。この連なるズレが面白いんだから」）。束ねない
        #   左右で同時に当たる2個は同じ高さの1音。上の部屋の玉と下の部屋の玉は、当たった高さがちがうので別の音
        #   玉が多い回ほど1音は小さく（1秒あたりの音の数に合わせる）。0.012 秒の中で鳴るのは3音まで（T.Audio の決まり。1024個の回で効く）
        seen = set(); vel = .62 * (4 / n) ** .4
        for th_, i, j in zip(r.ht, r.hi, r.hj):
            y = float(r.cool[i, j, 1]); key = (round(float(th_), 4), round(y, 1))
            if key in seen: continue
            seen.add(key)
            for y_, v_ in ((y, vel), (2 * YM - y, vel)):
                u = .1 + .8 * (1 - (y_ - (YM - SUM)) / (2 * SUM)); a.hit(t0 + th_, u, v_, chord=chord_of(th_)); nwall += 1
        # 全部がそろう瞬間（鏡に当たる／まん中の点ですれちがう）：和音を下から上へ流す。玉が多い回ほど音を1つ多く、少し強く
        nn = 3 + (k >= 2) + (k >= 5) + (k >= 8); tg = ln / 2; vv = (.5 + .22 * g) * (1.0 if kind == "m" else .8)
        for j in range(nn): a.hit(t0 + tg + .042 * j, .2 + .68 * j / max(1, nn - 1) * (.7 + .3 * g), vv * (1 - .07 * (nn - 1 - j)), chord=ch[1]); ngath += 1
    kept = write_kalimba(a, path); return nwall, ngath, kept
def write_kalimba(a, path, target_rms=.15):
    """音色はカリンバ（kalimba.note。持ち主 12/1「カリンバにして音」）。出来事（時刻・高さ・強さ）は T.Audio で集めたものをそのまま使う。同じ瞬間（0.012 秒）に鳴るのは強い3音まで"""
    import wave, kalimba as K
    N = int(SR * a.dur); st = np.zeros((N, 2), np.float32); ev = sorted(a.ev, key=lambda e: (e[0], e[1])); kept = []; i = 0
    while i < len(ev):
        j = i
        while j < len(ev) and ev[j][0] - ev[i][0] < a.window: j += 1
        kept += sorted(ev[i:j], key=lambda e: -e[2])[:a.max_same]; i = j
    tone = {}
    for t, m, vel, pan, _ in kept:
        if m not in tone: tone[m] = np.asarray(K.note(m, .7), np.float32)
        x = tone[m]; i0 = int(t * SR)
        if i0 < 0 or i0 >= N: continue
        k = min(len(x), N - i0); st[i0:i0 + k, 0] += x[:k] * math.cos(pan * math.pi / 2) * vel; st[i0:i0 + k, 1] += x[:k] * math.sin(pan * math.pi / 2) * vel
    st = K.room(st, .08, .6)
    tt = np.arange(N) / SR; st *= (np.minimum(1, tt / .03) * np.minimum(1, (a.dur - tt) / .4))[:, None]
    act = np.abs(st).max(1) > 1e-4; rms = float(np.sqrt((st[act] ** 2).mean())); st = np.tanh(st / rms * target_rms * 1.2) / 1.2
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return len(kept)

def test():
    print(f"a={A:.1f} c={C:.1f} 離心率={C / A:.3f} 上のはし={YM - SUM:.0f} 下のはし={YM + SUM:.0f} つなぎ目の半分の幅={BB * BB / A:.1f} ひらきの角度={math.degrees(ALPHA):.1f}度 打つ向き={math.degrees(TH0):.1f}〜{math.degrees(TH1):.1f}度")
    bad = 0
    for th in np.linspace(TH0, TH1, 2001):
        pts, ok, d = orbit(th); L = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
        bad += (not ok) or abs(L - 8 * A) > 1e-6 or np.linalg.norm(d - np.array([math.sin(th), -math.cos(th)])) > 1e-6
    print("鏡なし：4回跳ね返って、打った点に打った向きでもどる・道のり 8a・壁のある所だけに当たる → はずれ", bad, "／2001")
    print(f"長さ {DUR:.2f} 秒（{NF} コマ＋1）・1本の足 {LEG:.2f} 秒・鏡をはずす {T_OPEN:.2f} 秒")
    for k, (kind, n, t0, ln) in enumerate(ROUNDS): print(f"  {k} {kind} 玉 {2 * n:5d} 個  {t0:6.2f}〜{t0 + ln:6.2f} 秒  壁に当たる時刻 {RD[k].ht.min():.2f}〜{RD[k].ht.max():.2f}")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_twinroom", exist_ok=True)
    if cmd == "test": test(); print("音（壁・そろう・間引き後）", audio("build_twinroom/a.wav")); sys.exit()
    if cmd == "stills":
        ats = [0, int(NF * .06), int(NF * .2), int(NF * .43), int((T_OPEN + LEG * 1.02) * FPS), int(NF * .62), int(NF * .8), int((DUR - LEG * 1.1) * FPS), NF - 30, NF]; ims = []
        for q, fi in enumerate(ats): im = make_frame(fi); ims.append(im); cv2.imwrite(f"build_twinroom/s_{q}.jpg", cv2.cvtColor(im, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
        sm = [cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA) for x in ims]
        cv2.imwrite(f"build_twinroom/sheet_{T.LANG}.jpg", cv2.cvtColor(np.vstack([np.hstack(sm[:5]), np.hstack(sm[5:])]), cv2.COLOR_RGB2BGR)); print("最初と最後のコマが同じ：", bool(np.array_equal(ims[0], ims[-1])), f"build_twinroom/sheet_{T.LANG}.jpg"); sys.exit()
    if cmd == "strip":   # 鏡に当たる瞬間の前後 10 コマ
        f0 = int((ROUNDS[2][2] + ROUNDS[2][3] / 2) * FPS) - 5; ims = [make_frame(f0 + q)[900:1160, 400:680] for q in range(10)]
        cv2.imwrite("build_twinroom/strip.jpg", cv2.cvtColor(np.vstack([np.hstack(ims[:5]), np.hstack(ims[5:])]), cv2.COLOR_RGB2BGR)); print("build_twinroom/strip.jpg"); sys.exit()
    out = f"output/twinroom1_{T.LANG}.mp4"; print("音", audio(f"build_twinroom/a_{T.LANG}.wav")); T.encode(NF + 1, make_frame, f"build_twinroom/a_{T.LANG}.wav", out); print(out)
