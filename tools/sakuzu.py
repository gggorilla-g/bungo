# sakuzu.py — 黒い紙に白い鉛筆。6枚の作図が同じ円から同時に始まり、描けた順にまん中へ重なり、最後に回ってもう一度そろう（縦のショート・ループ）
#   持ち主 12/1：Instagram の画面（黒い紙に白い鉛筆の線で、定規とコンパスの作図が何枚も同時に描かれていく）を見て
#     「いろんな図面が同時多発的に描かれていくのは綺麗そう」。まねたのは見せ方（黒い紙・白い鉛筆・何枚も同時）だけ。図と順番は自前
#   最初の版（6枚を35秒かけて描き、最後に1回だけ重ねる）は、持ち主 12/1「展開なくてつまんないな」→ 作り直し（この版）
#   決まり：6枚とも、最初の1本は同じ大きさの円。そのあとは、その円の中だけに、コンパスと定規で描く。鉛筆の速さは6枚とも同じ
#     0 正三角形   1 六角形と六芒星   2 四角形と円の入れ子（4段）   3 正十二角形と、点を5つおきに結ぶ星、その中の円
#     4 3分の1の半径の円を19個（六角形の並び）   5 半分の半径の円を12個（どれも中心を通り、外の円に内側からふれる）
#   展開：起＝6本の鉛筆が同じ円を描く → 承＝線の少ない図から描き終わり、描けた紙からまん中の大きな円へ重なって色がつく（6段階で図が育つ）
#         転＝6枚そろったら、1枚ずつちがう速さ・向きで回す（鉛筆の速さは終わりまで一定。模様が動きつづける。図がもとの形に重なるたびに光る）
#         結＝回す角度は、どの紙も「その図がもとの形に重なる角度」の整数倍にしてあるので、最後に6枚がもう一度ぴったりそろう → 外から消えて最初の絵へ（ループ）
#   音：鉛筆が紙に着いた瞬間・紙が重なった瞬間・回っている図がもとの形に重なった瞬間に1つ（ナイロン弦、余韻を短く切った乾いた音）。高さはカノン進行の和音の音。全体でカノン進行ちょうど2周
#   乱数は、鉛筆の濃さのむらと紙の質感だけ（動きには使わない）
#   python3 tools/sakuzu.py sim ／ stills ／ all（LANG_OUT=en で英語）→ output/sakuzu1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import pleasant as P

W, H, FPS = T.W, T.H, T.FPS
R = 115; CEN = [(250, 420), (830, 1500), (830, 420), (250, 1500), (540, 420), (540, 1500)]
R2 = 380; C2 = (540, 960)
T_DRAW = 24.0; A_WARP = 1.0; HOP = .12; STAG = .12; FLY = 1.0
T_SPIN0 = 26.05; SPIN = 12.0; T_WIPE = T_SPIN0 + SPIN + .9; DUR = T_WIPE + 2.4; NF = int(round(DUR * FPS)); CL = DUR / 16
SYM = [120, 60, 90, 30, 60, 30]            # その図が、もとの形に重なる角度（度）
TOT = [240, -180, 270, -150, 120, -360]    # 回す角度（度）。どれも SYM の整数倍
WHITE = np.array([.93, .91, .86], np.float32)
COLS = [np.array(c, np.float32) / 255 for c in ((236, 150, 110), (228, 188, 104), (156, 198, 132), (226, 128, 150), (168, 140, 216), (124, 178, 214))]
RANK = [5, 4, 3, 2, 1, 0]          # 音域（0＝低い）。線の多い紙ほど低い
ORDER = [5, 4, 3, 2, 1, 0]         # 重ねて描く順（細かい図を下に）

def warp(t):
    x = min(1.0, max(0.0, t / T_DRAW)); return T_DRAW * (A_WARP * x + (1 - A_WARP) * x * x)
def unwarp(tau):
    if A_WARP >= 1: return tau
    y = tau / T_DRAW; return T_DRAW * (-A_WARP + math.sqrt(A_WARP ** 2 + 4 * (1 - A_WARP) * y)) / (2 * (1 - A_WARP))
def spin_f(u): u = min(1.0, max(0.0, u)); return u - math.sin(2 * math.pi * u) / (5 * math.pi)     # 回る角度の進み（0..1）。出だしと終わりは少しゆっくり
def spin_inv(f):
    a, b = 0.0, 1.0
    for _ in range(40):
        m = (a + b) / 2
        if spin_f(m) < f: a = m
        else: b = m
    return (a + b) / 2

# ---------- 図（単位円の座標。y は上向き、角度は度） ----------
def pt(r, deg): return (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))
def arc(c, r, a0, a1): return ("arc", c, r, a0, a1)
def line(p, q): return ("line", p, q)
FIRST = arc((0, 0), 1.0, 90, 90 - 360)
def sheet(k):
    s = [FIRST]
    if k == 0: s += [line(pt(1, 90 - 120 * m), pt(1, -30 - 120 * m)) for m in range(3)]
    elif k == 1:
        s += [line(pt(1, 90 - 120 * m - o), pt(1, -30 - 120 * m - o)) for o in (0, 60) for m in range(3)]
        s += [line(pt(1, 90 - 60 * m), pt(1, 30 - 60 * m)) for m in range(6)]
    elif k == 2:
        for i in range(4):
            rho = .5 ** (i / 2); a = 90 + 45 * i
            s += [line(pt(rho, a - 90 * m), pt(rho, a - 90 * (m + 1))) for m in range(4)]
            s.append(arc((0, 0), rho / math.sqrt(2), a - 45, a - 45 - 360))
    elif k == 3:
        s += [line(pt(1, 90 - 150 * m), pt(1, 90 - 150 * (m + 1))) for m in range(12)]
        s.append(arc((0, 0), math.cos(math.radians(75)), 90, 90 - 360))
        s += [line(pt(1, 90 - 30 * m), pt(1, 60 - 30 * m)) for m in range(12)]
    elif k == 4:
        cs = [(0, 0)] + [pt(1 / 3, 90 - 60 * m) for m in range(6)]
        for m in range(6): cs += [pt(2 / 3, 90 - 60 * m), pt(1 / math.sqrt(3), 60 - 60 * m)]
        for c in cs: s.append(arc(c, 1 / 3, 90, 90 - 360))
    elif k == 5:
        for m in range(12): th = 90 - 30 * m; s.append(arc(pt(.5, th), .5, th, th - 360))
    return s
def slen(s): return abs(math.radians(s[4] - s[3])) * s[2] if s[0] == "arc" else math.hypot(s[2][0] - s[1][0], s[2][1] - s[1][1])
def sample(s, n):
    u = np.linspace(0, 1, n)
    if s[0] == "arc": a = np.radians(s[3] + (s[4] - s[3]) * u); return np.stack([s[1][0] + s[2] * np.cos(a), s[1][1] + s[2] * np.sin(a)], 1)
    return np.stack([s[1][0] + (s[2][0] - s[1][0]) * u, s[1][1] + (s[2][1] - s[1][1]) * u], 1)
_s5 = sheet(4); V = sum(slen(s) for s in _s5) / (T_DRAW - (len(_s5) - 1) * HOP)      # 鉛筆の速さ（半径いくつ分／秒）。6枚とも同じ。いちばん線の長い紙が T_DRAW で描き終わる

class Sheet:
    def __init__(self, k):
        self.k = k; self.st = sheet(k); self.L = [slen(s) for s in self.st]; self.t0, self.t1 = [], []; tau = 0.0
        for j in range(len(self.st)):
            if j: tau += HOP
            self.t0.append(tau); tau += self.L[j] / V; self.t1.append(tau)
        self.fin = unwarp(self.t1[-1]) + STAG * k                                    # 描き終わる時刻（秒）
        self.land = self.fin + .15 + FLY                                             # まん中に重なる時刻
        rng = np.random.default_rng(100 + k); self.pts, self.pr = [], []
        for j, s in enumerate(self.st):
            n = max(4, int(self.L[j] * R / 1.5)); p = sample(s, n); d = np.arange(n) * 1.5
            pr = .82 + .10 * np.sin(d / rng.uniform(40, 90) + rng.uniform(0, 6.28)) + .06 * np.sin(d / rng.uniform(9, 17) + rng.uniform(0, 6.28))
            pr *= np.clip((np.minimum(d, d[::-1]) + 3) / 10, .5, 1); self.pts.append(p); self.pr.append(np.clip(pr * 255, 0, 255))
        self.j = 0; self.i = 0                                                       # 描き終えた所（線の番号・点の番号）
        self.clicks = [T_SPIN0 + SPIN * spin_inv(m * SYM[k] / abs(TOT[k])) for m in range(1, abs(TOT[k]) // SYM[k] + 1)]   # 回っている図が、もとの形に重なる時刻
    def starts(self): return [unwarp(a) + STAG * self.k for a in self.t0]            # 鉛筆が紙に着く時刻（秒）
    def state(self, t):
        """時刻 t の鉛筆：(線の番号, その線の進み 0..1, 紙から離れて移動中か)"""
        if t >= self.fin: return len(self.st) - 1, 1.0, False
        tau = warp(t - STAG * self.k); j = max(0, int(np.searchsorted(self.t0, tau, "right")) - 1)
        if tau >= self.t1[j]: return j, 1.0, True
        return j, (tau - self.t0[j]) / (self.t1[j] - self.t0[j]), False
    def px(self, p): c = CEN[self.k]; return (c[0] + R * p[0], c[1] - R * p[1])
    def draw_to(self, ink, j, f):
        """線 j の進み f まで、ink（uint8）に描き足す"""
        while self.j < j or (self.j == j and self.i < int(f * (len(self.pts[j]) - 1))):
            p = self.pts[self.j]; n = len(p); end = n - 1 if self.j < j else int(f * (n - 1))
            for i in range(self.i, end): seg(ink, self.px(p[i]), self.px(p[i + 1]), self.pr[self.j][i], 1)
            self.i = end
            if self.j < j: self.j += 1; self.i = 0
            else: break
    def tip(self, j, f):
        p = self.pts[j]; x = f * (len(p) - 1); i = min(len(p) - 2, int(x)); return self.px(p[i] + (p[i + 1] - p[i]) * (x - i))
    def flash(self, t):
        ev = [e for e in [self.land] + self.clicks if e <= t]; return 1.0 + (.32 * math.exp(-(t - ev[-1]) / .22) if ev else 0)
def seg(img, a, b, v, th): cv2.line(img, (int(round(a[0] * 16)), int(round(a[1] * 16))), (int(round(b[0] * 16)), int(round(b[1] * 16))), float(v), th, cv2.LINE_AA, 4)
H1 = R + 8; H2 = R2 + 12
def hires(sh):
    """重ねたときの大きさで、1枚ぶんを描く（uint8）"""
    im = np.zeros((2 * H2, 2 * H2), np.uint8)
    for p, pr in zip(sh.pts, sh.pr):
        q = np.stack([H2 + R2 * p[:, 0], H2 - R2 * p[:, 1]], 1)
        for i in range(len(q) - 1): seg(im, q[i], q[i + 1], pr[i], 2)
    return im

# ---------- 紙 ----------
def paper():
    rng = np.random.default_rng(7); n1 = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 60); n1 = n1 / n1.std() * .006
    n3 = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 5); n3 = n3 / n3.std() * .005; n2 = rng.normal(0, .007, (H, W)).astype(np.float32)
    fib = np.zeros((H, W), np.float32)
    for _ in range(9000):
        x, y = rng.uniform(0, W), rng.uniform(0, H); a = rng.uniform(0, np.pi); L = rng.uniform(5, 24)
        cv2.line(fib, (int(x), int(y)), (int(x + L * math.cos(a)), int(y + L * math.sin(a))), float(rng.uniform(-.018, .022)), 1, cv2.LINE_AA)
    fib = cv2.GaussianBlur(fib, (0, 0), .6); g = n1 + n2 + n3 + fib
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vig = 1 - .45 * np.clip((np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .75)) ** 2) - .45) / .6, 0, 1) ** 2
    base = np.array([.082, .084, .092], np.float32); pap = np.clip((base[None, None, :] + g[..., None]) * vig[..., None], 0, 1).astype(np.float32)
    t = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .75); t = t / t.std()
    tooth = np.clip(.80 + .26 * t, .35, 1).astype(np.float32)                         # 紙の目（鉛筆の線が、ところどころかすれる）
    return pap, tooth
def title_layer():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    T.fit_text(d, (W / 2, 196), T.tr("同じ円から始まる6枚。描けた順に重ねて、回すと？", "Six drawings, one starting circle. Stack them, then spin?"), 44, 820, (236, 232, 222, 235), bold=False)
    a = np.asarray(im).astype(np.float32) / 255; return a[..., :3], a[..., 3:4]

def frames(want=None):
    """コマを順に作る（鉛筆の線は描き足していくので、頭から順に回す）。want があれば、その番号のコマだけ絵にする"""
    pap, tooth = paper(); trgb, ta = title_layer(); shs = [Sheet(k) for k in range(6)]; ink = np.zeros((H, W), np.uint8); ov = np.zeros((H, W), np.uint8)
    hi = [hires(s_) for s_ in shs]; hib = [cv2.GaussianBlur(h_, (0, 0), .7).astype(np.float32) * (1.12 / 255) for h_ in hi]; lay1 = [None] * 6; g6 = T.glow(6); first = None
    sy, sx = slice(C2[1] - H2, C2[1] + H2), slice(C2[0] - H2, C2[0] + H2); tooth_s = tooth[sy, sx]
    yy, xx = np.mgrid[0:2 * H2, 0:2 * H2].astype(np.float32); DC = np.sqrt((xx - H2) ** 2 + (yy - H2) ** 2)
    for fi in range(NF + 1):
        if fi == NF: yield fi, first; break
        t = fi / FPS; need = want is None or fi in want; tips = []; ov[:] = 0
        for sh in shs:
            if t < sh.land - FLY:
                j, f, hop = sh.state(t); sh.draw_to(ink, j, f); s = sh.st[j]
                if t >= sh.fin: al = 1 - T.sstep(0, .15, t - sh.fin); pos = sh.px(sh.pts[j][-1])
                elif hop:                                                              # 紙から離れて、次の線の始まりへ
                    a_, b_ = sh.px(sh.pts[j][-1]), sh.px(sh.pts[min(j + 1, len(sh.st) - 1)][0]); u = (warp(t - STAG * sh.k) - sh.t1[j]) / HOP; pos = (a_[0] + (b_[0] - a_[0]) * u, a_[1] + (b_[1] - a_[1]) * u); al = .35
                else:
                    pos = sh.tip(j, f); al = 1.0
                    if s[0] == "arc": c = sh.px(s[1]); seg(ov, c, pos, 60, 1); cv2.circle(ov, (int(round(c[0] * 16)), int(round(c[1] * 16))), 36, 120, -1, cv2.LINE_AA, 4)   # コンパスの脚と針
                    else: seg(ov, sh.px(s[1]), sh.px(s[2]), 34, 1)                                                                                          # 定規のふち
                if al > 0: tips.append((pos, al))
            elif lay1[sh.k] is None:                                                   # 紙を切り出して、飛ぶ用意
                cx, cy = CEN[sh.k]; lay1[sh.k] = ink[cy - H1:cy + H1, cx - H1:cx + H1].copy(); ink[cy - H1:cy + H1, cx - H1:cx + H1] = 0
        if t > DUR - .6: tips = [(sh.px(sh.pts[0][0]), T.sstep(DUR - .5, DUR - .03, t)) for sh in shs]
        if not need: continue
        buf = pap.copy(); a = np.minimum(1, cv2.GaussianBlur(ink, (0, 0), .55).astype(np.float32) * (1.25 / 255)) + ov.astype(np.float32) / 255
        buf = buf * (1 - (a * tooth * .93)[..., None]) + WHITE * (a * tooth * .93)[..., None]
        wipe = T.sstep(T_WIPE, T_WIPE + 2.3, t); mask = None
        if wipe > 0: mask = np.clip((R2 * 1.12 * (1 - wipe) ** .8 - DC) / 46 + (1 - wipe), 0, 1) if wipe < 1 else np.zeros_like(DC)
        reg = buf[sy, sx]; u = (t - T_SPIN0) / SPIN
        for k in ORDER:                                                                # まん中に重なった紙
            sh = shs[k]
            if t < sh.land: continue
            if 0 < u < 1:
                M = cv2.getRotationMatrix2D((H2 - .5, H2 - .5), TOT[k] * spin_f(u), 1.0); I = cv2.GaussianBlur(cv2.warpAffine(hi[k], M, (2 * H2, 2 * H2), flags=cv2.INTER_LINEAR), (0, 0), .7).astype(np.float32) * (1.2 / 255)
            else: I = hib[k]
            c = T.sstep(sh.land - .3, sh.land + .25, t); col = WHITE * (1 - c) + COLS[k] * c; al = I * tooth_s * (.90 * sh.flash(t))
            if mask is not None: al = al * mask
            al = np.clip(al, 0, .96)[..., None]; reg[:] = reg * (1 - al) + col * al
        for k in ORDER:                                                                # 飛んでいる紙
            sh = shs[k]
            if lay1[k] is None or t >= sh.land: continue
            p = (t - (sh.land - FLY)) / FLY; e = T.sstep(0, 1, p); m = 1 + (R2 / R - 1) * e; cx = CEN[k][0] + (C2[0] - CEN[k][0]) * e; cy = CEN[k][1] + (C2[1] - CEN[k][1]) * e; s2 = m * R / R2
            A1 = cv2.warpAffine(lay1[k], np.float32([[m, 0, cx - H1 * m], [0, m, cy - H1 * m]]), (W, H), flags=cv2.INTER_LINEAR)
            A2 = cv2.warpAffine(hi[k], np.float32([[s2, 0, cx - H2 * s2], [0, s2, cy - H2 * s2]]), (W, H), flags=cv2.INTER_LINEAR)
            w = T.sstep(.05, .7, p); I = cv2.GaussianBlur(A1, (0, 0), .55).astype(np.float32) * ((1 - w) * 1.25 / 255) + cv2.GaussianBlur(A2, (0, 0), .7).astype(np.float32) * (w * 1.12 / 255)
            c = T.sstep(sh.land - .3, sh.land + .25, t); col = WHITE * (1 - c) + COLS[k] * c
            al = np.clip(I * tooth * .90, 0, .96)[..., None]; buf = buf * (1 - al) + col * al
        for pos, al in tips:
            T.add_glow(buf, g6, pos[0], pos[1], (255, 236, 200), .55 * al); T.add_glow(buf, T.glow(2.0), pos[0], pos[1], (255, 250, 240), .95 * al)
        buf = buf * (1 - ta) + trgb * ta
        fr = T.to_frame(buf, None, grain=fi)
        if fi == 0: first = fr
        yield fi, fr

def notes():
    """(時刻, MIDI, 強さ, 左右)"""
    out = []; shs = [Sheet(k) for k in range(6)]
    def tone(t, i): tones = P.chord_tones(int(t / CL), 57, 86); return tones[max(0, min(len(tones) - 1, i))]
    for k, sh in enumerate(shs):
        pan = .25 + .5 * (CEN[k][0] - 250) / 580
        for j, t in enumerate(sh.starts()): out.append((t, tone(t, 1 + 2 * RANK[k] + (0, 1, 0, -1)[j % 4]), .34 + .36 * min(1, sh.L[j] / 2.5), pan))   # 鉛筆が紙に着く
        out.append((sh.land, tone(sh.land, 2 + 2 * k), .80, .5))                                                                                    # まん中に重なる（あとの紙ほど高い）
        for n, t in enumerate(sh.clicks):
            last = n == len(sh.clicks) - 1                                                                                                          # 最後は6枚が同時にそろう → 和音を下から上へ流す
            out.append((t + (.07 * (5 - RANK[k]) if last else 0), tone(t, 1 + 2 * RANK[k] + (0 if last else (n % 3) - 1)), .78 if last else .58, .5))
    return sorted(out)
def audio(path):
    m = P.Mix(DUR + .5); tone0 = P.tone
    def dry(mi, inst="nylon", vel=.7, dur=None):                                       # 弦の余韻を短く切る（乾いた音。0.6秒で30dB以上下がる）
        x = tone0(mi, inst, vel, dur); return x * np.exp(-np.arange(len(x)) / (P.SR * .13)).astype(np.float32)
    P.tone = dry
    for t, mi, vel, pan in notes(): m.add(t, mi, "nylon", vel=vel, pan=pan)
    P.tone = tone0; return m.write(path, dur=DUR + .3)                                 # 音を少し長く書く（絵の最後の1コマが切られないように）

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_sakuzu", exist_ok=True)
    if cmd == "sim":
        print("長さ", round(DUR, 2), "コマ", NF, "和音1つ", round(CL, 2), "鉛筆の速さ px/秒", round(V * R * A_WARP), "〜", round(V * R * (2 - A_WARP)))
        for k in range(6):
            sh = Sheet(k); print(k, "線", len(sh.st), "長さ(半径いくつ分)", round(sum(sh.L), 1), "描き終わり", round(sh.fin, 2), "重なる", round(sh.land, 2), "回ってそろう", [round(c, 2) for c in sh.clicks])
        assert max(Sheet(k).land for k in range(6)) + .4 <= T_SPIN0
        ns = notes(); ts = np.array([n[0] for n in ns]); print("線の合計", sum(len(sheet(k)) for k in range(6)), "音の数", len(ns))
        for a in range(0, int(DUR) + 1, 4): print(f"  {a:2d}〜{a + 4:2d}秒：1秒に {np.sum((ts >= a) & (ts < a + 4)) / 4:.2f} 音")
        d = np.diff(ts); i = int(d.argmax()); print("いちばん多い1秒", max(int(np.sum((ts >= a) & (ts < a + 1))) for a in np.arange(0, DUR, .25)), "音／いちばん長い間", round(float(d[i]), 2), "秒（", round(float(ts[i]), 2), "から）／最後の音", round(float(ts[-1]), 2))
        sys.exit()
    if cmd == "stills":
        at = [float(x) for x in sys.argv[2:]] or [.3, 2.5, 7, 12, 19, 25, 29.5, 33, 37, 40.6, T_WIPE + 1.2]; want = {int(a * FPS): a for a in at}
        for fi, fr in frames(want):
            if fi in want: Image.fromarray(fr).save(f"build_sakuzu/s_{want[fi]:05.1f}_{T.LANG}.jpg", quality=92); print(want[fi], flush=True)
        sys.exit()
    out = f"output/sakuzu1_{T.LANG}.mp4"; wav = f"build_sakuzu/a_{T.LANG}.wav"; audio(wav); it = frames()
    T.encode(NF + 1, lambda i: next(it)[1], wav, out); print(out)
