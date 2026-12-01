# nestroll.py — 入れ子の四角形：内側が1周するたび、外側が1つ転がる。全部がもとの角にそろうのは何回め？（縦のショート・ループ）
#   持ち主 12/1 の録画から（候補の一覧「入れ子の四角形（内側の四角形が1周すると外の四角形が1つ転がる。引いていくと何重にも）」）
#   まねたのは仕組みと見せ方（入れ子の四角形、内側の1周＝外側の1回、引いていくと何重にも）。色・質感・音・文字・数字は自前
#   決まり（1つだけ）：四角形は、ひとつ外の四角形の内側を、角を軸に 90 度ずつ転がって回る。4回で1周。1周し終える瞬間に、ひとつ外の四角形が1回転がる
#     いちばん小さい四角形が 4 回 → 2番めが 1 回、16 回 → 3番めが 1 回、64 回 → 4番めが 1 回。4つ全部がもとの角にそろうのは 4×4×4×4＝256 回め（4進数の桁上がりと同じ）
#   ループ：256 回めで全部がもとの角に着く → カメラがいちばん小さい四角形まで寄る → 最初のフレームと同じ絵
#   音：着いた瞬間に木の板の音が1つ。高さは、そのときの和音（カノン進行。16 回ごとに次の和音、256 回でちょうど2周）の音。外側の四角形ほど高く強い。同時に着くときは下から上へ流す
#   python3 tools/nestroll.py nums ／ stills ／ strip ／ all（LANG_OUT=en で英語）→ output/nestroll1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "wood")
NL = 4                      # 動く四角形の数（0＝いちばん小さい … 3）。4 番は動かない台
NB = 4 ** NL                # 256 回で全部がもとの角にそろう
EPS = .035; RHO = .5 * (1 - 2 * EPS)       # ふちの幅（外の辺の 3.5%）と、ひとつ内側との大きさの比
A = [RHO ** -j for j in range(NL + 1)]    # 辺の長さ（いちばん小さい四角形＝1）
DMAX = .5                   # 1回転がるのにかける時間の上限（秒）。間がこれより短いときは、ずっと転がりつづける
REST = 3.5                  # そろったあと、カメラが寄ってもどる時間

# ---------- 時間（何回めが何秒か） ----------
R0, R1, R2 = 2.2, 6.6, 2.6  # 1秒に転がる回数：はじめ → まん中 → 最後（そろう直前はゆっくり）
def rate(p):
    if p < 4: return R0
    if p < 60: return R0 * (R1 / R0) ** T.sstep(4, 60, p)
    if p < NB - 14: return R1
    return R1 * (R2 / R1) ** T.sstep(NB - 14, NB, p)
_pp = np.linspace(0, NB, NB * 200 + 1); _tt = np.concatenate([[0], np.cumsum(np.diff(_pp) / np.array([rate(p) for p in (_pp[:-1] + _pp[1:]) / 2]))])
def t_of(p): return float(np.interp(p, _pp, _tt))
def p_of(t): return float(np.interp(t, _tt, _pp))
TE = t_of(NB); NF = int(round((TE + REST) * FPS)); DUR = NF / FPS
TL = [np.array([t_of(k * 4 ** j) for k in range(1, NB // 4 ** j + 1)]) for j in range(NL)]   # 段ごとの、着く時刻
def ease(u): return u ** 1.9                                                                   # 倒れこむ動き（だんだん速く、着いた瞬間に止まる）
def tip(j, t):
    """段 j の四角形：(着いた回数を4で割った余り, いま転がっている途中の割合 0..1, 最後に着いてからの秒)"""
    n = int(np.searchsorted(TL[j], t + 1e-9, "right")); since = t - TL[j][n - 1] if n else 9.0
    if n >= len(TL[j]): return 0, 0.0, since
    tl = TL[j][n]; d = min(DMAX, tl - (TL[j][n - 1] if n else 0.0)); u = min(1.0, max(0.0, (t - (tl - d)) / d))
    return n % 4, ease(u), since

# ---------- 形（y は上向き。段 j の四角形の自分の座標は [0, A[j]] の正方形） ----------
def rot(p, ang):   # 点 p のまわりに、時計回りに ang
    c, s = math.cos(ang), math.sin(ang); R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]); Tm = np.eye(3); Tm[:2, 2] = p; Ti = np.eye(3); Ti[:2, 2] = (-p[0], -p[1]); return Tm @ R @ Ti
def cell(j):       # 段 j の四角形が入る、外の四角形（段 j+1）の中のます：ふちの幅 m、ますの辺 c
    return EPS * A[j + 1], A[j]
def pivots(j): m, c = cell(j); return [(m + c, m), (m + 2 * c, m + c), (m + c, m + 2 * c), (m, m + c)]
def walls(j):  m, c = cell(j); return [((m + c, m), (m + 2 * c, m)), ((m + 2 * c, m + c), (m + 2 * c, m + 2 * c)), ((m + c, m + 2 * c), (m, m + 2 * c)), ((m, m + c), (m, m))]   # n 回めに着く壁
MB = []
for j in range(NL):
    m, c = cell(j); Ms = [np.eye(3)]; Ms[0][:2, 2] = (m, m)
    for n in range(4): Ms.append(rot(pivots(j)[n], math.pi / 2) @ Ms[-1])
    assert np.allclose(Ms[4], Ms[0], atol=1e-9); MB.append(Ms[:4])   # 4回で、もとの場所・もとの向き
def world(t):
    """各段の、台（段 NL）の座標への変換。[W_0 … W_NL]"""
    Wm = [None] * (NL + 1); Wm[NL] = np.eye(3)
    for j in range(NL - 1, -1, -1):
        n, e, _ = tip(j, t); Wm[j] = Wm[j + 1] @ rot(pivots(j)[n], math.pi / 2 * e) @ MB[j][n]
    return Wm

# ---------- カメラ ----------
XS = EPS * A[NL] / (1 - RHO)             # 全部がもとの角にあるとき、どの段から見ても同じ位置になる点（ここを中心に寄る・引く）
BX0, BX1, BY1 = 120.0, 960.0, 1500.0     # 見せる枠（見切れない幅 840）。左下の角
ZE = (BX1 - BX0) / A[NL]                 # 引ききったときの拡大率（台が幅 840）
CS = (BX0 + XS * ZE, BY1 - XS * ZE)
TA0, TA1, TB0, TB1 = t_of(4.6), t_of(13.2), t_of(30), t_of(57)
def lam(t):      # 何段ぶん引いたか（0＝段2が枠いっぱい … 2＝台が枠いっぱい）
    if t >= TE: return 2 - 2 * T.sstep(TE + 1.7, DUR - .05, t)
    return T.sstep(TA0, TA1, t) + T.sstep(TB0, TB1, t)
def zoom(t): return ZE * RHO ** (lam(t) - 2)
MIR = BX0 + BX1                           # 左右を鏡にうつす（持ち主 12/1「逆回りになってない？」→ 右下の角から、左へ倒れていく。回る向きは時計回りの1周）
def to_scr(P, z): P = np.asarray(P, np.float64); return np.stack([MIR - (CS[0] + z * (P[..., 0] - XS)), CS[1] - z * (P[..., 1] - XS)], -1)

# ---------- 絵 ----------
COL = [np.array(c, np.float32) / 255 for c in [(240, 224, 190), (226, 156, 88), (190, 92, 78), (116, 72, 106), (62, 60, 98)]]   # 小さい方から：生成り・琥珀・れんが・すみれ茶・藍（つや消し）
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG = (np.array([.060, .052, .056], np.float32) + (np.exp(-((xx - W / 2) ** 2 + (yy - 1000) ** 2) / (2 * 700 ** 2)) * .035)[..., None] * np.array([1.0, .9, .9], np.float32)).astype(np.float32)
_rng = np.random.default_rng(5); TS = 1024
def _wb(x, sx, sy=None):   # つなぎ目の出ないぼかし（端をくり返してからぼかす）
    sy = sy or sx; p = int(max(sx, sy) * 3) + 2; return cv2.GaussianBlur(np.pad(x, p, mode="wrap"), (0, 0), sigmaX=sx, sigmaY=sy)[p:-p, p:-p]
def _tex():
    nz = lambda: _rng.normal(0, 1, (TS, TS)).astype(np.float32)
    a = _wb(nz(), 1.1) * .030; b = _wb(nz(), 9) * .30; f = _wb(nz(), 14, .8) * .045   # 細かい粒・大きなむら・紙のせんい
    return (1 + a + b + f).astype(np.float32)
TEX = _tex(); TOFF = _rng.uniform(0, TS, (NL + 1, 2))
LDIR = np.array([-.6, -.8])                                                      # 光は左上から（画面の座標）
def _fix(pts): return (np.asarray(pts) * 16).round().astype(np.int32)
def draw_plate(buf, j, Wj, z, flash):
    a = A[j]; loc = np.array([[0, 0], [a, 0], [a, a], [0, a]], np.float64); wp = (Wj[:2, :2] @ loc.T).T + Wj[:2, 2]; sp = to_scr(wp, z); side = a * z
    x0, y0 = np.floor(sp.min(0)).astype(int) - 2; x1, y1 = np.ceil(sp.max(0)).astype(int) + 3
    hp = float(np.clip(side * .028, 1.2, 13))                                     # 板の厚み → 影のずれ
    # 影（下の板に落ちる）
    sx0, sy0, sx1, sy1 = max(0, x0 - 8), max(0, y0 - 8), min(W, x1 + int(4 * hp) + 8), min(H, y1 + int(4 * hp) + 8)
    if sx1 > sx0 and sy1 > sy0 and j < NL:
        q = 4; mw, mh = (sx1 - sx0) // q + 2, (sy1 - sy0) // q + 2; mk = np.zeros((mh, mw), np.float32)
        cv2.fillPoly(mk, [_fix((sp + (hp * .55, hp * .9) - (sx0, sy0)) / q)], 1.0, cv2.LINE_AA, 4); mk = cv2.GaussianBlur(mk, (0, 0), max(.6, hp * .75 / q))
        mk = cv2.resize(mk, (mw * q, mh * q), interpolation=cv2.INTER_LINEAR)[: sy1 - sy0, : sx1 - sx0]; reg = buf[sy0:sy1, sx0:sx1]; reg *= (1 - .42 * mk)[..., None]
    # 板（つや消しの紙の質感。もようは板といっしょに回る）
    cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if cx1 <= cx0 or cy1 <= cy0: return sp
    mk = np.zeros((cy1 - cy0, cx1 - cx0), np.float32); cv2.fillPoly(mk, [_fix(sp - (cx0, cy0))], 1.0, cv2.LINE_AA, 4)
    Wi = np.linalg.inv(Wj); k = ZE * 1.6                                          # 画面 → 板の座標 → もようの座標
    S2w = np.array([[-1 / z, 0, XS + (MIR - cx0 - CS[0]) / z], [0, -1 / z, XS + (CS[1] - cy0) / z], [0, 0, 1.0]]); Mt = (np.diag([k, k, 1.0]) @ Wi @ S2w)[:2].copy(); Mt[:, 2] += TOFF[j]
    tex = cv2.warpAffine(TEX, Mt.astype(np.float32), (cx1 - cx0, cy1 - cy0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_WRAP)
    c = COL[j] * (1 + .16 * flash); reg = buf[cy0:cy1, cx0:cx1]; reg[:] = reg * (1 - mk[..., None]) + (c[None, None, :] * tex[..., None]) * mk[..., None]
    # 面取り：光の側のふちは明るく、反対側は暗く
    bw = float(np.clip(side * .011, 1.0, 5.0)); cen = sp.mean(0)
    for p, q_ in zip(sp, np.roll(sp, -1, 0)):
        e = q_ - p; L = np.linalg.norm(e) + 1e-9; nrm = np.array([e[1], -e[0]]) / L
        if (p + q_) @ nrm / 2 - cen @ nrm < 0: nrm = -nrm
        lit = float(nrm @ LDIR); ins = -nrm * bw * .5; pa, pb = p + ins + e / L * bw * .5, q_ + ins - e / L * bw * .5
        col = c * (1 + .34 * lit) if lit > 0 else c * (1 + .42 * lit)
        cv2.line(buf, tuple(_fix(pa)), tuple(_fix(pb)), tuple(float(v) for v in np.clip(col, 0, 1)), max(1, int(round(bw))), cv2.LINE_AA, 4)
    return sp

# 光の軌跡（展開の1つめ）：いちばん小さい四角形の角が通った道を、台の上に残す。256 回で1つのもようになる
_TP = np.linspace(0, NB, NB * 24 + 1); _TT = np.array([t_of(p) for p in _TP])
TRAIL = np.array([(world(tt)[0] @ np.array([A[0], A[0], 1.0]))[:2] for tt in _TT])
def draw_trail(buf, t, z):
    n = int(np.searchsorted(_TT, min(t, TE), "right")); al = 1.0 if t < TE + 1.3 else max(0.0, 1 - (t - TE - 1.3) / .7)
    if n < 2 or al <= 0: return buf
    sp = to_scr(TRAIL[:n], z); g = np.zeros((H // 2, W // 2, 3), np.float32); wd = max(1, int(round(np.clip(A[0] * z * .03, 2.4, 4) / 2 + .4)))
    cv2.polylines(g, [_fix(sp / 2)], False, (1.0, .86, .58), wd, cv2.LINE_AA, 4)
    g = g * .55 + cv2.GaussianBlur(g, (0, 0), 3.5) * .6; g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * al
    return 1 - (1 - buf) * (1 - np.clip(g, 0, .8))
def base(t):
    """文字をのせる前の絵（0..1）"""
    buf = BG.copy(); z = zoom(t); Wm = world(t); st = [tip(j, t) for j in range(NL)]; glow = None
    for j in range(NL, -1, -1):
        fl = math.exp(-st[j][2] / .16) if j < NL and t > 1e-6 else 0.0
        draw_plate(buf, j, Wm[j], z, fl)
        if j < NL and st[j][2] < .5 and t < TE + .5:                              # 着いた壁が、着いた四角形の色でほんのり光る
            n = (st[j][0] - 1) % 4; a, b = walls(j)[n]; seg = to_scr((Wm[j + 1][:2, :2] @ np.array([a, b]).T).T + Wm[j + 1][:2, 2], z)
            if glow is None: glow = np.zeros((H // 2, W // 2, 3), np.float32)
            g = math.exp(-st[j][2] / .17) * (.50 + .12 * j); col = np.minimum(1, COL[j] * 1.15 + .12) * g
            cv2.line(glow, tuple(_fix(seg[0] / 2)), tuple(_fix(seg[1] / 2)), tuple(float(v) for v in col), max(1, int(round(np.clip(A[j] * z * .018, 1.5, 7) / 2 + .5))), cv2.LINE_AA, 4)
    if glow is not None:
        g = glow + cv2.GaussianBlur(glow, (0, 0), 5) * .9; g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR); buf = 1 - (1 - buf) * (1 - np.clip(g, 0, .85))
    return draw_trail(buf, t, z)
CREAM = (246, 240, 228, 255); AMB = (236, 196, 110, 255)
def make_frame(fi):
    fi = fi % NF; t = fi / FPS; buf = base(t)                                    # NF 番め（最後）＝0 番め（最初）
    cnt = 0 if t > DUR - .55 else min(NB, int(p_of(t) + 1e-6)) if t < TE else NB
    def draw(d):
        T.fit_text(d, (W / 2, 150), T.tr("内側が1周するたび、外側が1つ転がる", "Each full lap inside rolls the outer square once"), 38, 840, (232, 226, 214, 255), bold=False)
        T.fit_text(d, (W / 2, 232), T.tr("全部が角にそろうのは、何回め？", "When are they all home again?"), 60, 840, CREAM)
        s = f"{cnt}"; f = T.fnt(92); u = T.tr("回", "rolls"); fu = T.fnt(40, False); w1 = d.textlength(s, font=f); w2 = d.textlength(u, font=fu); x = W / 2 - (w1 + 12 + w2) / 2
        d.text((x, 400), s, font=f, fill=AMB, anchor="lm"); d.text((x + w1 + 12, 414), u, font=fu, fill=AMB, anchor="lm")
        if not (TE <= t <= DUR - .55):                                           # 展開の2つめ：四角形ごとの数字（4進数の桁上がり。色は四角形の色）
            for j in range(NL):
                dg = (cnt // 4 ** j) % 4; c = tuple(int(v * 255) for v in np.minimum(1, COL[j] * 1.35 + .12)) + (255,)
                x = W / 2 + (1.5 - j) * 84; d.rounded_rectangle([x - 30, 462, x + 30, 540], radius=8, outline=c, width=3); d.text((x, 500), str(dg), font=T.fnt(50), fill=c, anchor="mm")
        if TE <= t <= DUR - .55: T.fit_text(d, (W / 2, 500), "4 × 4 × 4 × 4 = 256", 46, 840, (246, 240, 228, int(255 * min(1, (t - TE) / .25, (DUR - .55 - t) / .2 + .001))))
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

# ---------- 音 ----------
def events():
    """(時刻, 段, 着いたます 0..3, 何回め) を、時刻の順に"""
    ev = []
    for p in range(1, NB + 1):
        for j in range(NL):
            if p % 4 ** j == 0: ev.append((t_of(p), j, (p // 4 ** j) % 4, p))
    return ev
RNG = [(57, 69), (66, 81), (76, 90), (81, 93)]   # 段ごとの音域（外側ほど高い）
def audio(path):
    a = T.Audio(DUR + .1, mat=MAT, max_same=4, window=.012); n = 0
    for t, j, q, p in events():
        ci = (p // 16) % 8; tones = K.canon_tones(ci, *RNG[j])                    # 16 回ごとに次の和音。256 回でカノン進行ちょうど2周（最後は A → D でもどる）
        m = tones[[0, 1, 2, 1][q]] if j == 0 else tones[min(len(tones) - 1, [0, 1, 2, 3][q] + (1 if j == 3 else 0))]
        r = rate(p - .5); vel = [.34 * min(1.0, (R0 / r) ** 1.0), .52, .70, .86][j]
        Wm = world(t + 1e-4); cx = to_scr((Wm[j] @ np.array([A[j] / 2, A[j] / 2, 1.0]))[:2], zoom(t))[0]
        a.note(t + .034 * j, m, vel, float(np.clip(.5 + .38 * (cx - W / 2) / (W / 2), .12, .88))); n += 1   # 同時に着くときは、下から上へ流す
    k = a.write(path, room=(.07, .6)); return n, k

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_nestroll", exist_ok=True); os.makedirs("output", exist_ok=True)
    print("長さ", round(DUR, 2), "秒 ／ そろう時刻", round(TE, 2), "／ コマ", NF, "／ 比", round(RHO, 3), "／ 引ききったときの辺(px)", [round(a * ZE, 1) for a in A])
    if cmd == "nums":
        for j in range(NL): print(f"段{j}: {len(TL[j])} 回。最初に着く {TL[j][0]:.2f} 秒、間隔 {np.diff(np.concatenate([[0], TL[j]])).min():.2f}〜{np.diff(np.concatenate([[0], TL[j]])).max():.2f} 秒")
        ev = events(); ts = np.array([e[0] for e in ev]); print("音の数", len(ev), "／ 5秒ごとの、1秒あたりの音（全部）", [round(((ts >= s) & (ts < s + 5)).sum() / 5, 1) for s in range(0, int(DUR), 5)])
        t1 = np.array([e[0] for e in ev if e[1] >= 1]); print("段1より外だけ", [round(((t1 >= s) & (t1 < s + 5)).sum() / 5, 1) for s in range(0, int(DUR), 5)])
        print("引きはじめ・終わり", [round(x, 2) for x in (TA0, TA1, TB0, TB1)], "段2が最初に動き出す", round(TL[2][0] - DMAX, 2), "段3が最初に動き出す", round(TL[3][0] - DMAX, 2))
        # 四角形が外の四角形からはみ出さない・画面の枠から出ないことを数で確かめる
        worst = 0; out = 0
        for fi in range(0, NF, 2):
            t = fi / FPS; Wm = world(t); z = zoom(t)
            for j in range(NL):
                a = A[j]; loc = np.array([[0, 0, 1], [a, 0, 1], [a, a, 1], [0, a, 1.0]]); pj = (np.linalg.inv(Wm[j + 1]) @ Wm[j] @ loc.T).T[:, :2]
                worst = max(worst, float(-(pj.min()) ), float(pj.max() - A[j + 1])); sp = to_scr((Wm[j] @ loc.T).T[:, :2], z)
                if tip(j, t)[1] > 0: out = max(out, float(BX0 - sp[:, 0].min()), float(sp[:, 0].max() - BX1), float(sp[:, 1].max() - BY1))
        print("外の四角形からのはみ出し（負なら内側）", round(worst, 4), "／ 動いている四角形の、枠からのはみ出し px（負なら内側）", round(out, 1)); sys.exit()
    if cmd == "stills": print(T.stills(NF, make_frame, "build_nestroll/s", at=(0.0, .06, .22, .45, .7, (TE + .1) / DUR, (TE + 1.2) / DUR, (NF - 1) / NF))); sys.exit()
    if cmd == "strip":   # 着く前後を 10 コマ並べる（段2が最初に着く瞬間）
        f0 = int(TL[2][0] * FPS) - 5; ims = [make_frame(f0 + k)[500:1540:2, 60:1020:2] for k in range(10)]; cv2.imwrite("build_nestroll/strip.jpg", cv2.cvtColor(np.vstack([np.hstack(ims[:5]), np.hstack(ims[5:])]), cv2.COLOR_RGB2BGR)); print("build_nestroll/strip.jpg"); sys.exit()
    out = f"output/nestroll1_{T.LANG}.mp4"; print("音", audio("build_nestroll/a_%s.wav" % T.LANG)); T.encode(NF + 1, make_frame, "build_nestroll/a_%s.wav" % T.LANG, out); print(out)
