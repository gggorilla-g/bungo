# suribachi.py — すり鉢の溝を、まっすぐ往復するだけの玉。1個ずつ足すと、円が転がって見える（縦のショート 1080×1920・60コマ）
#   持ち主 12/6「直線運動しかしてないのに円運動に見えるやつとかおもろいよね」→ 12/7「ためそ。すり鉢とかふりことかで摩擦ない無限運動で一個ずつとか」
#   しくみ（トゥースィーの対円）：まさつのない、底がなめらかなすり鉢（放物面）の中では、まん中を通る1本の溝の上を、玉は単振動で往復しつづける。
#     溝を半周ぶん等間かくに N 本（角度 θi = iπ/N）。玉 i の位置は A·cos(ωt − θi)·(cosθi, sinθi)。
#     このとき全部の玉は、半径 A/2 の円の上にいて、その円がすり鉢の中を転がる（中心が (A/2)(cosωt, sinωt) を回る）
#   流れ：問い → 玉を1個ずつ（1往復ごとに）足す → 8個そろうと円が転がって見える → 隠れていた「転がる円」を出して答え → 玉を1個ずつ取りだして、空のすり鉢に戻る（ループ）
#   音：玉が鉢の底のまん中（鳴る点）を通るたび、いまの和音（カノン進行）の音を1つ（12/7 折り返しから変更）。玉ごとに受け持つ音を変える。下じきの音は入れない（ボールの音だけ）
#   python3 tools/suribachi.py stills ／ all → output/suribachi1_ja.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
REAL = os.environ.get("REAL") == "1"                          # 12/12「質感リアルにして軌跡は尾を引く感じで発光。ルートの線は要らなくて中央の発光点が安っぽい。スピードも落としていい」「弾は一つずつ追加」「音割れ」
N, PER = int(os.environ.get("MANY", "8")), float(os.environ.get("PER", 3.6 if os.environ.get("REAL") == "1" else 2.4)); OM = 2 * math.pi / PER   # 玉の数、1往復の秒（12/12「球増やして小さくしよう」→ MANY=32 など）
CX, CY, RIM, A = 540.0, 1100.0, 488.0, 392.0; RB = int(os.environ["BALL"]) if "BALL" in os.environ else 28 if N <= 8 else max(9, round(28 * math.sqrt(8 * int(os.environ.get("CIRCLES", "1")) ** .5 / N))); SQ = .78   # 12/7 試作1回めより鉢を大きく、見下ろしを深く
DEP = 150.0                                                  # 12/7「窪み感でるといい」：ふちは底より DEP px 上に見える（放物面の深さを斜めから見る）
def proj(px, py):
    """鉢の中の平面の位置（中心から px, py）→ 画面の位置。ふちに近いほど高い所にあるので、上にずれて見える"""
    return CX + px, CY + py * SQ - DEP * (px * px + py * py) / (RIM * RIM)
T_Q = 2.0                                                    # 問いだけの時間
T_ADD = [T_Q + i * PER for i in range(N)] if N <= 8 else [T_Q + i * float(os.environ.get("GAP", min(.9, 28 / N))) for i in range(N)] if REAL else [T_Q + (0 if i == 0 else int(math.log2(i)) + 1) * PER for i in range(N)]   # 玉 i を入れる時刻（8個までは1往復ごと。それより多いときは 1, 1, 2, 4, 8…と倍に足す）
T_FULL = T_ADD[-1] + PER                                     # 8個そろった
T_REV = T_FULL + PER * 1.5                                   # 答え（転がる円）を出す
T_OUT0 = T_REV + PER * 2.5                                   # 取りだし始め
T_OUT = [T_OUT0 + i * .5 * min(1, 8 / N) for i in range(N)]                  # 玉 i を取りだす時刻（あとから入れたものから）
DUR = T_OUT[-1] + 1.4; NF = int(DUR * FPS)
TH = [i * math.pi / N for i in range(N)]
KPH = int(os.environ.get("SHAPE", "1"))                     # 12/12「円タイミングじゃないやつもできそう」：玉 b の出だしのずれを KPH×θ にする。1＝転がる円、3・5・7＝その枚数の花びら（バラ曲線）。偶数は花が欠けるので使わない
GRP = int(os.environ.get("CIRCLES", "1"))                    # 12/12「増やしてタイミングずらせば円がなんこかできる」：玉 b を b%GRP 組に分け、組ごとに出だしを 1/GRP 周ずらす → 転がる円が GRP 個（GROUPS は bash の予約変数で渡らないので CIRCLES）
PH = [KPH * th + 2 * math.pi * (b % GRP) / GRP for b, th in enumerate(TH)]
MOTIF = os.environ.get("MOTIF", "")                          # 12/12「モチーフ一つにして何の形になる？みたいなのもできそう。例えば星形」
def star_r(th, k=5, ro=.96, ri=.40):
    """星（k 角）の輪郭までの距離（A を 1 とする）：中心から角度 th の向きに伸ばした線が、星の辺とぶつかる所"""
    pts = [((ro if j % 2 == 0 else ri) * math.cos(math.pi / 2 + j * math.pi / k), (ro if j % 2 == 0 else ri) * math.sin(math.pi / 2 + j * math.pi / k)) for j in range(2 * k)]
    dx, dy = math.cos(th), -math.sin(th)                     # 画面は y が下向きなので、上向きの星になるように
    best = ro
    for j in range(2 * k):
        (x1, y1), (x2, y2) = pts[j], pts[(j + 1) % (2 * k)]; ex, ey = x2 - x1, y2 - y1; den = dx * ey - dy * ex
        if abs(den) < 1e-12: continue
        r = (x1 * ey - y1 * ex) / den; q = (x1 * dy - y1 * dx) / den
        if r > 0 and -1e-9 <= q <= 1 + 1e-9: best = r
    return best
if MOTIF == "star":
    # 玉はやっぱりまっすぐ往復するだけ。玉 i の溝の向きを 0〜360°にばらし（N は奇数なので溝は全部ちがう）、
    #   ある時刻 t0 に、ちょうど星の輪郭の上に来るように出だしをずらす：u = A·cos(OM·t0 − PH) = A·r(θ) → PH = OM·t0 − arccos(r)
    #   半周期あとは u が反対向き（中心について点対称）＝さかさの星。なので星は半周期ごとに何度も現れる
    # 12/12「物理的にもぶつからないタイミング」：そのままだと、星の形が対称なので同じ距離の玉が何個も同時にまん中を通ってぶつかる →
    #   まん中を通る時刻が全部ちがう間かくになるよう、先に「星の上での距離 r」を玉ごとに等間かくで決め、その r の点を星の10本の辺に順に割りふる。
    #   さらに半分の玉は外向き・半分は内向きで星に着く（±arccos r）ので、まん中を通る時刻が2つの帯に分かれる
    RO, RI, KS = .96, .40, 5
    SP = [((RO if j % 2 == 0 else RI) * math.cos(math.pi / 2 + j * math.pi / KS), (RO if j % 2 == 0 else RI) * math.sin(math.pi / 2 + j * math.pi / KS)) for j in range(2 * KS)]
    def on_edge(e, r):
        (x1, y1), (x2, y2) = SP[e % (2 * KS)], SP[(e + 1) % (2 * KS)]; ex, ey = x2 - x1, y2 - y1
        qa, qb, qc = ex * ex + ey * ey, 2 * (x1 * ex + y1 * ey), x1 * x1 + y1 * y1 - r * r
        q = (-qb + math.sqrt(max(0, qb * qb - 4 * qa * qc))) / (2 * qa)
        if not (0 <= q <= 1): q = (-qb - math.sqrt(max(0, qb * qb - 4 * qa * qc))) / (2 * qa)
        return x1 + q * ex, y1 + q * ey
    amin, amax = math.acos(RO), math.acos(RI); half = (N + 1) // 2; TH, PH = [], []
    for k in range(N):
        sgn = 1 if k % 2 == 0 else -1; m = k // 2; a_ = amin + (m + .5) / half * (amax - amin)
        px, py = on_edge((k * 3) % (2 * KS), math.cos(a_)); TH.append(math.atan2(-py, px)); PH.append(OM * T_REV - sgn * a_)
def _spread(n):
    """向きがばらけるように入れる順：2の累乗まで広げてビットを逆に並べ、n 未満だけ残す（100個など2の累乗でなくても使える）"""
    k = max(1, math.ceil(math.log2(n))); return [j for j in (int(format(i, f"0{k}b")[::-1], 2) for i in range(2 ** k)) if j < n]
ORDER = [0, 4, 2, 6, 1, 5, 3, 7] if N == 8 else _spread(N)   # 入れる順（向きがばらけるように。ビットを逆に並べた順）
SLOT = {b: k for k, b in enumerate(ORDER)}                   # 玉 b は k 番めに入る
def t_in(b): return T_ADD[SLOT[b]]
def t_out(b): return T_OUT[N - 1 - SLOT[b]]                  # あとから入れた玉から取りだす
def pos(b, t):
    u = A * math.cos(OM * t - PH[b]); return proj(u * math.cos(TH[b]), u * math.sin(TH[b]))
def present(b, t):
    """0〜1：入ってくる・出ていくときのやわらかい出入り"""
    return T.sstep(t_in(b), t_in(b) + .35, t) * (1 - T.sstep(t_out(b), t_out(b) + .35, t))
def chord_at(t): return int(max(0, t - T_Q) // PER) % 8
# 12/12「恣意的に対応音符変えてる？」→ 円が複数のときは、音を「まん中を通る順」に割り当てる（通るたびに1段ずつ上がるアルペジオ）。前は溝の向きの順で、鳴る順に聞くと跳び回っていた
PASS = {b: r for r, b in enumerate(sorted(range(N), key=lambda b: (PH[b] + math.pi / 2) % math.pi))}   # 星などのモチーフでも使う
def tone(b, t):
    tt = K.canon_tones(chord_at(t), 55, 96); return tt[[0, 3, 1, 4, 2, 5, 6, 7][b % 8] % len(tt)] if N <= 8 else (tt[PASS[b] % len(tt)] if (GRP > 1 or MOTIF or REAL) else tt[(b * len(tt)) // N])   # 同じ音の連打にならないよう、和音の音を下から順に上がって、上まで行ったら下に戻る
# 12/7「他の綺麗な音と質感のやつも見たい」：STYLE で鉢・玉・音をまとめて変える
#   clay ：素焼きのすり鉢＋木の音（最初の版）
#   glass：青みのガラスの鉢、ろくろ目の細い同心円＋ガラスの玉、音はグラスハープ
#   brass：真ちゅうの鉢（おりんのような金色）、ろくろ目＋銀の玉、音はビブラフォン
#   stone：黒い石の鉢（磨いた御影石）＋白い玉、音はオルゴール
STYLE = os.environ.get("STYLE", "clay")
SK = {"clay":  dict(base=(.74, .49, .32), glaze=(.44, .26, .15), comb=True,  rings=0,   spec=0.0, amb=.30, col=None, inst=None),
      "glass": dict(base=(.30, .44, .52), glaze=(.52, .66, .72), comb=False, rings=.05, spec=.22, amb=.34, col=[(206, 234, 244), (184, 222, 240), (200, 226, 214), (224, 236, 206), (236, 226, 200), (240, 214, 214), (226, 206, 236), (204, 210, 240)], inst="glass"),
      "brass": dict(base=(.78, .58, .26), glaze=(.62, .44, .18), comb=False, rings=.08, spec=.28, amb=.26, col=[(226, 228, 232)] * 8, inst="vibes"),
      "stone": dict(base=(.20, .20, .22), glaze=(.13, .13, .14), comb=False, rings=0,   spec=.20, amb=.30, col=[(244, 240, 232)] * 8, inst="orgel")}[STYLE]
BOWL = "すり鉢" if STYLE == "clay" else "鉢"
COL = SK["col"] or [(238, 128, 150), (244, 150, 126), (246, 170, 104), (244, 192, 100), (240, 214, 112), (196, 212, 124), (150, 196, 170), (150, 170, 214)]

SND = set(range(0, N, max(1, N // 32)))                     # 鳴らす玉（多いときは間引いて、1秒に約9音までにする。12/12「どのタイミングで鳴ってるか」）
def turns():
    """鉢の底（まん中）を通る時刻：ωt − θ = π/2 + kπ。12/7「弾の動きに合わせて音鳴らせない？バウンドのときみたいに」→
    折り返しは速さ0でぶつからないので、音と動きが結びつかない。底のまん中に小さな木の「鳴る点」を置き、玉が通るたびに鳴らす。
    転がる円はいつも鉢のまん中を通るので、玉が1つずつ順番に鳴る点をふんでいく形になる"""
    ev = []
    for b in range(N):
        k = math.ceil((OM * (t_in(b) + .3) - PH[b] - math.pi / 2) / math.pi)
        while True:
            t = (k * math.pi + PH[b] + math.pi / 2) / OM
            if t > t_out(b): break
            if b in SND: ev.append((t, b))   # 12/12「中心に来た時に必ず音が鳴らないと気持ち悪い」→ リアル版も、まん中を通るたびに必ず鳴らす（前は1往復に1回）。重なるぶん1音を小さく   # リアル版は1往復に1回だけ鳴らす（音が重なりすぎて割れて聞こえたため）。音はマリンバ（立ち上がりがはっきり、0.9秒で消える）
            k += 1
    return sorted(ev)
EV = turns(); TE = np.array([e[0] for e in EV])

# ---------- 絵：すり鉢（上から少し斜めに見下ろす）。地は暗い木、鉢は茶色の釉と、内側の櫛目の溝 ----------
def make_bg():
    rng = np.random.default_rng(5)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    panel = T.wood_stack(W, 170, 12, seed=91, gap=3, tones=(np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32)))
    b = np.zeros((H, W, 3), np.float32); ph = min(H, panel.shape[0]); b[:ph] = panel[:ph, :, :3]; b[ph:] = panel[ph - 1:ph, :, :3]
    b *= .55
    RCY = CY - DEP                                             # ふちの楕円の中心（画面）
    ex, ey = (xx - CX) / RIM, (yy - RCY) / (RIM * SQ); re = np.hypot(ex, ey); ang = np.arctan2(ey, ex)
    # 鉢の落ち影（机の上）
    sh = ((re >= 1.0) & (re < 1.24) & (ey > 0)).astype(np.float32); sh = cv2.GaussianBlur(sh, (0, 0), 16); b *= (1 - .5 * sh)[..., None]
    # 外のふち（釉の茶色、上面）
    rim = (re < 1.10) & (re >= 1.0)
    glaze = np.array(SK["glaze"], np.float32); b[rim] = glaze * (.72 + .28 * np.cos(ang[rim] + 2.2))[..., None]
    # 手前のふちの外側の面（厚み）：ふちの楕円の下側を、下へ少し延ばして暗く
    lip = (re >= 1.10) & (np.hypot(ex / 1.10, (yy - RCY - 26) / (RIM * SQ * 1.10)) < 1.0) & (ey > 0)
    b[lip] = glaze * .55
    # 内側：画面の点から、鉢の平面の位置（px, py）を逆算（py の2次式）
    aa = DEP / RIM ** 2; px = xx - CX; c0 = (yy - CY) + aa * px * px
    disc = SQ * SQ - 4 * aa * c0; ok = disc >= 0
    py = np.where(ok, (SQ - np.sqrt(np.maximum(disc, 0))) / (2 * aa), 9e9); rr = np.hypot(px, py) / RIM
    inner = ok & (rr < 1.0) & (re < 1.0)
    # 面の向き：z = h(r/R)^2（h は深さ）。法線 (-2h x/R^2, -2h y/R^2, 1)。光は左奥の上から
    hh = .55 * RIM; nx, ny = -2 * hh * px / RIM ** 2, -2 * hh * py / RIM ** 2; nz = np.ones_like(nx); nn = np.sqrt(nx * nx + ny * ny + nz * nz)
    L = np.array([-.42, -.50, .76]); lam = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / nn, 0, 1)
    base = np.array(SK["base"], np.float32)
    shade = SK["amb"] + .78 * lam
    if SK["spec"] > 0:                                        # 光の映りこみ（つやのある鉢）：反射の向きが目に近いほど明るい
        hv = np.array([-.25, -.55, .80]); hv = hv / np.linalg.norm(hv); sp = np.clip((nx * hv[0] + ny * hv[1] + nz * hv[2]) / nn, 0, 1) ** 40
        shade = shade + SK["spec"] * sp / np.maximum(base.mean(), .2)
    occ = 1 - .35 * np.clip((rr - .80) / .2, 0, 1) ** 2 * np.clip(-np.sin(np.arctan2(py, px)) * .8 + .5, 0, 1)   # 奥のふちぎわは、ふちの陰で少し暗い
    b[inner] = base * (shade * occ)[inner][..., None]
    # 櫛目：12の扇に分けて、それぞれ平行な細い溝（平面の座標で）
    pang = np.arctan2(py, px); sec = np.floor((pang + math.pi) / (2 * math.pi / 12)); mid = (sec + .5) * (2 * math.pi / 12) - math.pi
    off = rr * np.sin(pang - mid) * RIM
    if SK["comb"]:
        comb = (np.abs(((off / 7.0) % 1) - .5) < .12) & (rr > .16) & inner
        b[comb] *= .80
        edge = (np.abs(np.sin((pang + math.pi) * 6)) < .02) & inner & (rr > .16); b[edge] *= .93
    if SK["rings"] > 0:                                       # ろくろ目：細い同心円
        lathe = (np.abs(((rr * RIM / 5.0) % 1) - .5) < .18) & inner; b[lathe] *= (1 - SK["rings"])   # 扇のさかいは薄く（玉の溝と見まちがえないように）
    b += rng.normal(0, .012, b.shape).astype(np.float32)
    return np.clip(b, 0, 1).astype(np.float32)
BG = make_bg()
def marble(col, r, ss=4):
    """本物らしいガラス玉（RGBA）：ふちほど濃い（フレネル）、中は透けて、光の反対側の内側が明るい。左上に小さく鋭い映りこみと、窓のような四角い映りこみ"""
    R = r * ss; s_ = int(2 * R + 6 * ss); yy, xx = np.mgrid[0:s_, 0:s_].astype(np.float32); c0 = (s_ - 1) / 2
    X = (xx - c0) / R; Y = (yy - c0) / R; d2 = X * X + Y * Y; d = np.sqrt(d2); nz = np.sqrt(np.clip(1 - d2, 0, 1)); edge = np.clip((1 - d) * R + .5, 0, 1)
    c = np.asarray(col, np.float32) / 255
    fres = (1 - nz) ** 2.2                                         # ふちほど映りこみが強い
    inner = np.exp(-(((X - .30) ** 2) + ((Y - .38) ** 2)) / .16)  # 中を通った光が、右下の内側に集まる
    rgb = c[None, None, :] * (.50 + .55 * inner[..., None]) + (.45 * fres)[..., None] * np.array([.80, .86, .92], np.float32)
    spot = np.exp(-(((X + .36) ** 2) + ((Y + .40) ** 2)) / .0035)   # 小さく鋭い光
    win = ((np.abs(X + .22) < .16) & (np.abs(Y + .46) < .07)).astype(np.float32) * np.clip(nz * 2, 0, 1) * .35   # 窓の映りこみ
    rgb = rgb + (spot * 1.1 + win)[..., None]
    a = np.clip(.62 + .38 * fres + .25 * inner + spot, 0, 1) * edge   # 中は少し透ける
    img = np.dstack([np.clip(rgb, 0, 1), a]).astype(np.float32)
    return cv2.resize(img, (s_ // ss, s_ // ss), interpolation=cv2.INTER_AREA)
SPR = [(marble if REAL else T.sprite)(COL[b % len(COL)], RB) for b in range(N)]; GL = T.glow(30 if N <= 8 else 18)
SHD = np.zeros((RB * 4, RB * 4), np.float32); cv2.ellipse(SHD, (RB * 2, RB * 2), (RB, int(RB * .55)), 0, 0, 360, 1.0, -1); SHD = cv2.GaussianBlur(SHD, (0, 0), 5)
f_big = T.fnt(66)

def groove(buf, b, a):
    """玉 b の溝（まん中を通る1本の線）を、少し濃く見せる。鉢の面にそって描くので、画面では弓なりに見える"""
    if a <= 0: return
    m = np.zeros((H, W), np.uint8)
    pts = np.array([proj(u * math.cos(TH[b]), u * math.sin(TH[b])) for u in np.linspace(-RIM * .98, RIM * .98, 60)]) * 8
    cv2.polylines(m, [pts.round().astype(np.int32)], False, 255, 5, cv2.LINE_AA, 3)
    f = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.2) * a; buf *= (1 - .32 * f)[..., None]

def trails(buf, t, n=40, dt=.016):
    """通ったあとが、光の尾になって残る（半分の大きさで描いてぼかし、足し算でのせる）"""
    lay = np.zeros((H, W, 3), np.float32)                         # 12/12「軌跡が強すぎる。極細でいい」→ 等倍で1画素の線、にじみはごく少し
    for b in range(N):
        c = np.asarray(COL[b % len(COL)], np.float32) / 255; prev = None
        for k in range(n, -1, -1):                                 # 古い点から新しい点へ、線でつなぐ（点々に見えないように）
            tk = t - k * dt; a = present(b, tk) * present(b, t)
            x, y = pos(b, tk); p_ = (int(x * 8), int(y * 8))           # 8分の1画素まで（shift=3）
            if prev is not None and a > 0:
                g = (1 - k / n) ** 1.6 * a; cv2.line(lay, prev, p_, tuple(float(v) for v in c * g), 1, cv2.LINE_AA, 3)
            prev = p_
    buf += (lay * .55 + (cv2.GaussianBlur(lay, (0, 0), 2.5) * .35 if N <= 32 else 0)) * .8 * min(1, math.sqrt(24 / N))   # 玉が多いときは尾も弱く（重なって太く見えないように）

def route_glow(buf, t, n=int(os.environ.get("GLOWN", "70")), dt=.018):
    """玉が通った溝が光って、尾を引くように消えていく（約1.3秒）。芯は細い線、まわりにやわらかいにじみ"""
    lay = np.zeros((H, W, 3), np.float32)
    for b in range(N):
        c = np.asarray(COL[b % len(COL)], np.float32) / 255 * .5 + .5; prev = None
        for k in range(n, -1, -1):
            tk = t - k * dt; a = present(b, tk) * present(b, t)
            x, y = pos(b, tk); p_ = (int(x * 8), int(y * 8))
            if prev is not None and a > 0:
                g = (1 - k / n) ** 2.2 * a; cv2.line(lay, prev, p_, tuple(float(v) for v in c * g), 2, cv2.LINE_AA, 3)
            prev = p_
    gk = float(os.environ.get("GLOW", "1"))                         # 光の強さ（1 = 元の強さ）
    buf += (lay * .45 + cv2.GaussianBlur(lay, (0, 0), 6) * 1.1 + cv2.GaussianBlur(lay, (0, 0), 2) * .35) * gk

def make_frame(fi):
    t = fi / FPS; buf = BG.copy()
    for b in range(N): groove(buf, b, present(b, t) * (.6 * min(1, 24 / N) if REAL else 1))   # 玉が多いときは溝を薄く（まん中が黒くつぶれないように）   # 12/12「ルート線あったほうがいい」→ リアル版も溝を戻す（少し薄く）
    if REAL and os.environ.get("ROUTE") == "1": route_glow(buf, t)   # 12/13「玉が通ったらルート線、尾を引く感じで発光させましょうか」
    elif REAL: trails(buf, t)
    # 答え：隠れていた転がる円（半径 A/2）。中心は (A/2)(cosωt, sinωt)
    rv = T.sstep(T_REV, T_REV + .6, t) * (1 - T.sstep(T_OUT0 - .3, T_OUT0 + .3, t))
    if os.environ.get("LINE", "1") == "0": rv = 0                # 12/12「見ればわかるので最後円を線で繋がなくていい」→ LINE=0 で線を出さない
    if rv > 0:
        m = np.zeros((H, W), np.uint8); c0x, c0y = A / 2 * math.cos(OM * t), A / 2 * math.sin(OM * t)
        if KPH == 1:
            pts = [np.array([proj(A / 2 * math.cos(OM * t - 2 * math.pi * g / GRP) + A / 2 * math.cos(q), A / 2 * math.sin(OM * t - 2 * math.pi * g / GRP) + A / 2 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 120)]) * 8 for g in range(GRP)]; closed = True
        else:                                                   # バラ曲線：溝の角度 q ごとに、玉がいる位置を結ぶ
            pts = [np.array([proj(A * math.cos(OM * t - KPH * q) * math.cos(q), A * math.cos(OM * t - KPH * q) * math.sin(q)) for q in np.linspace(0, math.pi, 360)]) * 8]; closed = KPH % 2 == 1
        cv2.polylines(m, [p.round().astype(np.int32) for p in pts], closed, 255, 6, cv2.LINE_AA, 3)
        f = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.0) * rv; buf[:] = buf * (1 - .85 * f[..., None]) + np.array([1, .93, .78], np.float32) * (.85 * f[..., None])
    land = {}; last = (-9, 0)
    for (te, b) in EV:
        if te <= t: land[b] = te; last = (te, b)
    # 底のまん中の「鳴る点」：小さな木の丸。玉が通るとその玉の色で光り、輪が広がる
    mx, my = proj(0, 0); e0 = t - last[0]
    if REAL: e0 = 9                                             # リアル版は、まん中の鳴る点を描かない
    if not REAL: cv2.ellipse(buf, (int(mx), int(my)), (22, int(22 * SQ)), 0, 0, 360, (.86, .66, .44), -1, cv2.LINE_AA)
    if not REAL: cv2.ellipse(buf, (int(mx), int(my)), (22, int(22 * SQ)), 0, 0, 360, (.40, .26, .16), 2, cv2.LINE_AA)
    if e0 < .6:
        c = np.array(COL[last[1] % len(COL)], np.float32) / 255; rr_ = 22 + 120 * e0; aa_ = (1 - e0 / .6) ** 2 * .55
        ring = np.zeros((H, W), np.float32); cv2.ellipse(ring, (int(mx), int(my)), (int(rr_), int(rr_ * SQ)), 0, 0, 360, 1.0, 3, cv2.LINE_AA)
        ring = cv2.GaussianBlur(ring, (0, 0), 2) * aa_; buf[:] = buf * (1 - ring[..., None]) + c * ring[..., None]
        T.add_glow(buf, GL, mx, my, COL[last[1] % len(COL)], .9 * math.exp(-e0 / .12))
    for b in sorted(range(N), key=lambda b: pos(b, t)[1]):     # 奥から描く
        a = present(b, t)
        if a <= 0: continue
        x, y = pos(b, t); lift = (1 - a) * 220                  # 入るときは上から落ちてくる・出るときは上へ
        sh = SHD * a * .55; x0, y0 = int(x - RB * 2), int(y - RB * 2 + 10)
        if 0 <= x0 and x0 + sh.shape[1] < W: buf[y0:y0 + sh.shape[0], x0:x0 + sh.shape[1]] *= (1 - sh)[..., None]
        if REAL and a > .3: T.add_glow(buf, GL, x + RB * .9, y + RB * .8, COL[b % len(COL)], .22 * a * min(1, 12 / N))   # ガラスが集めた光が、鉢に落ちる（玉が多いと重なって白いもやになるので弱く）
        e = t - land.get(b, -9)
        if e < .5 and not REAL: T.add_glow(buf, GL, x, y, COL[b % len(COL)], .5 * math.exp(-e / .14) * a)
        if e < .45 and REAL:                                     # 12/12「どのタイミングで鳴ってるのかもうちょいわかりやすく」→ 鳴った玉が光り、玉のまわりに輪が1つ広がる
            T.add_glow(buf, GL, x, y, COL[b % len(COL)], .75 * math.exp(-e / .10) * a)
            rr_ = RB * (1.2 + 3.2 * e / .45); al_ = (1 - e / .45) ** 2 * .6 * a
            y0r, y1r, x0r, x1r = int(y - rr_ - 4), int(y + rr_ + 4), int(x - rr_ - 4), int(x + rr_ + 4)
            if 0 <= x0r and x1r < W and 0 <= y0r and y1r < H:
                ring = np.zeros((y1r - y0r, x1r - x0r), np.float32); cv2.ellipse(ring, (int((x - x0r) * 8), int((y - y0r) * 8)), (int(rr_ * 8), int(rr_ * SQ * 8)), 0, 0, 360, 1.0, 1, cv2.LINE_AA, 3)
                ring = cv2.GaussianBlur(ring, (0, 0), .8) * al_; c_ = np.asarray(COL[b % len(COL)], np.float32) / 255
                buf[y0r:y1r, x0r:x1r] = buf[y0r:y1r, x0r:x1r] * (1 - ring[..., None]) + (c_ * .5 + .5) * ring[..., None]
        T.blit(buf, SPR[b], x, y - lift, al=a)
    nb = sum(1 for b in range(N) if present(b, t) > .5)

    def draw(d):
        INK = (246, 238, 226, 255); AC = (255, 214, 128, 255)
        if os.environ.get("NOTEXT") == "1":                     # 12/13 長尺「文字無しで。-14 何ちゃらとかは入れていい」→ 音量の表記だけを下に小さく
            if os.environ.get("SPEC"): d.text((W / 2, 1780), os.environ["SPEC"], font=T.fnt(28), fill=(170, 162, 150, 255), anchor="mm")
            return
        T.fit_text(d, (W / 2, 168), "どの玉も、まっすぐ往復するだけ", 60, 960, AC)
        T.fit_text(d, (W / 2, 248), ("1個ずつ足すと、何の形になる？" if MOTIF else "1個ずつ足すと、何に見える？" if (N <= 8 or REAL) else "1、2、4…と倍に足すと、何に見える？"), 66, 960, INK)
        d.text((W / 2, 340), f"玉 {nb} 個", font=T.fnt(46), fill=(232, 224, 210, 255), anchor="mm")
        if os.environ.get("SPEC"): d.text((W / 2, 392), os.environ["SPEC"], font=T.fnt(28), fill=(200, 192, 178, 255), anchor="mm")   # 12/13「-14LUFS とか -2.2dB は入れてていい。画面内にも」
        cap, sub, a0 = None, None, 0
        petals = {3: 3, 5: 5, 7: 7}.get(KPH)                     # 奇数だけ。偶数は溝が半周ぶんしか無いので、花の半分しかできない（12/12 試して確認）
        if MOTIF == "star" and T_FULL <= t < T_REV: cap, a0 = "ときどき、何かの形が見える…？", T_FULL
        elif MOTIF == "star" and T_REV <= t < T_OUT0: cap, sub, a0 = "答え：星", "玉ごとの出だしを、星の輪郭に来るようにずらしただけ。半往復ごとに星になる", T_REV
        elif KPH == 1 and GRP > 1 and T_FULL <= t < T_REV: cap, a0 = f"円が{GRP}つ、転がっている…？", T_FULL
        elif KPH == 1 and GRP > 1 and T_REV <= t < T_OUT0: cap, sub, a0 = f"答え：転がる円が{GRP}つ", f"玉を{GRP}組に分けて、組ごとに出だしを1/{GRP}周ずらしただけ", T_REV
        elif KPH == 1 and T_FULL <= t < T_REV: cap, a0 = "円が、転がっている…？", T_FULL
        elif KPH == 1 and T_REV <= t < T_OUT0: cap, sub, a0 = "答え：玉は全部、転がる円の上にいる", f"半分の大きさの円が、{BOWL}の中を転がる（トゥースィーの対円）", T_REV
        elif petals and T_FULL <= t < T_REV: cap, a0 = "花が、回っている…？", T_FULL
        elif petals and T_REV <= t < T_OUT0: cap, sub, a0 = f"答え：花びら{petals}枚のバラ曲線", f"出だしのずれを、溝の角度の{KPH}倍にしただけ", T_REV
        if cap:
            al = int(255 * min(1, (t - a0) / .3)); T.fit_text(d, (W / 2, 1560), cap, 52, 960, (255, 226, 150, al))
            if sub: T.fit_text(d, (W / 2, 1640), sub, 32, 960, (220, 208, 190, al), bold=False)
        T.fit_text(d, (W / 2, 1780), f"まさつのない、なめらかな{BOWL}。玉は1本の溝の上を往復しつづける", 30, 960, (190, 178, 160, 255), bold=False)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .4, DUR, t))
    if os.environ.get("NOFADE") == "1": g = 1.0                 # 長尺のループ：頭とおしりで暗くしない（つなぎ目が見えないように）
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    if SK["inst"]:
        import pleasant as P
        mx = P.Mix(DUR + 2)
        for (t, b) in EV:
            fade = present(b, t)
            if fade > .05: mx.add(t, tone(b, t), ("marimba" if REAL else SK["inst"]), vel=.62 * fade * min(1, math.sqrt(8 / N)) * (.71 if REAL else 1), pan=.5 + .38 * math.cos(OM * t - PH[b]) * math.cos(TH[b]), human=False)
        return mx.write(path, reverb=(.05 if REAL else .10), dur=DUR, texture=not REAL)
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    for (t, b) in EV:
        fade = present(b, t)
        if fade > .05: a.note(t, tone(b, t), vel=.62 * fade * min(1, math.sqrt(8 / N)), pan=.5 + .38 * math.cos(OM * t - PH[b]) * math.cos(TH[b]), mat=("wood", "bamboo", "hollow")[b % 3])
    return a.write(path, room=(.06, .7))

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_suribachi", exist_ok=True); SFX = ("" if STYLE == "clay" else "_" + STYLE) + ("" if N == 8 else f"_n{N}") + ("" if KPH == 1 else f"_k{KPH}") + ("" if GRP == 1 else f"_g{GRP}") + (f"_{MOTIF}" if MOTIF else "")
    print("長さ", round(DUR, 1), "折り返し", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, f"build_suribachi/s{SFX}", at=(.03, T_ADD[2] / DUR, T_ADD[5] / DUR, (T_FULL + 1) / DUR, (T_REV + 1.5) / DUR, (T_OUT0 + 2) / DUR))); sys.exit()
    out = f"output/suribachi1{SFX}_ja.mp4"; audio(f"build_suribachi/a{SFX}.wav"); T.encode(NF, make_frame, f"build_suribachi/a{SFX}.wav", out); print(out)
