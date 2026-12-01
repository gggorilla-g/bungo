# sakuzu.py — 黒い紙に白い鉛筆。6枚の作図が、同じ円から同時に描かれていく → 重ねると1つの図（縦のショート・ループ）
#   持ち主 12/1：Instagram の画面（黒い紙に白い鉛筆の線で、定規とコンパスの作図が何枚も同時に描かれていく）を見て
#     「いろんな図面が同時多発的に描かれていくのは綺麗そう」。まねたのは見せ方（黒い紙・白い鉛筆・何枚も同時）だけ。図と順番は自前
#   決まり：6枚とも、最初の1本は同じ大きさの円。そのあとは、その円の中だけに、コンパスと定規で描く
#     0 花びら（円周上の点を中心に、同じ半径の弧を12本）      1 六角形と星（六角形 → 六芒星 → 中の六角形 → 中の六芒星）
#     2 輪（半分の半径の円を18個。どれも中心を通り、外の円に内側からふれる）  3 四角形と円の入れ子（6段）
#     4 12の点を5つおきに結ぶ星と、その中にできる円          5 3分の1の半径の円を19個（六角形の並び）
#   鉛筆の速さは、紙ごとに一定（線の長さの合計がちがうので、紙ごとに速さがちがう）。全体では、終わりへ向けて少しずつ速くなる（最初の2倍まで）
#     → 短い線が続く所ほど、音が細かくなる。6枚は同じ瞬間（0.2秒ずつずらして）に描き終わる
#   結末：6枚がまん中へ集まって重なる。最初の円が同じなので、ぴったり1つの図になる。重なった紙から色がつく。外から消えて、最初の絵にもどる（ループ）
#   音：鉛筆が紙に着いた瞬間に1つ（ナイロン弦のギター、乾いた音）。高さは、そのとき鳴っているカノン進行の和音の音。紙ごとに音域を分ける。全体でカノン進行ちょうど2周
#   乱数は、鉛筆の濃さのむらと紙の質感だけ（動きには使わない）
#   python3 tools/sakuzu.py sim ／ stills ／ all（LANG_OUT=en で英語）→ output/sakuzu1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import pleasant as P

W, H, FPS = T.W, T.H, T.FPS
R = 190; CEN = [(330, 520), (750, 520), (330, 960), (750, 960), (330, 1400), (750, 1400)]
R2 = 385; C2 = (540, 990)
T_END = 35.2; A_WARP = .85; D0 = 2.94; HOP = .12; STAG = .2
FLY = 1.3; TL = [T_END + 1.4 + .6 * k for k in range(6)]; T_WIPE = T_END + 6.2; DUR = T_END + 8.8; NF = int(round(DUR * FPS)); CL = DUR / 16
WHITE = np.array([.93, .91, .86], np.float32)
COLS = [np.array(c, np.float32) / 255 for c in ((226, 128, 150), (228, 188, 104), (124, 178, 214), (156, 198, 132), (236, 150, 110), (168, 140, 216))]
RANK = [2, 4, 0, 5, 3, 1]          # 音域（0＝低い）。長い円を描く紙ほど低く、短い線が続く紙ほど高い
ORDER = [2, 5, 0, 4, 3, 1]         # 重ねる順（細かい図を下に）

def warp(t):
    x = min(1.0, max(0.0, t / T_END)); return T_END * (A_WARP * x + (1 - A_WARP) * x * x)
def unwarp(tau):
    y = tau / T_END; return T_END * (-A_WARP + math.sqrt(A_WARP ** 2 + 4 * (1 - A_WARP) * y)) / (2 * (1 - A_WARP))

# ---------- 図（単位円の座標。y は上向き、角度は度） ----------
def pt(r, deg): return (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))
def arc(c, r, a0, a1): return ("arc", c, r, a0, a1)
def line(p, q): return ("line", p, q)
FIRST = arc((0, 0), 1.0, 90, 90 - 360)
def sheet(k):
    s = [FIRST]
    if k == 0:
        for off in (0, 20, 40):
            for m in range(6): th = 90 + off + 60 * m; s.append(arc(pt(1, th), 1.0, th + 120, th + 240))
    elif k == 1:
        s += [line(pt(1, 90 + 60 * m), pt(1, 150 + 60 * m)) for m in range(6)]
        s += [line(pt(1, 90 + 120 * m + o), pt(1, 210 + 120 * m + o)) for o in (0, 60) for m in range(3)]
        q = 1 / math.sqrt(3)
        s += [line(pt(q, 120 + 60 * m), pt(q, 180 + 60 * m)) for m in range(6)]
        s += [line(pt(q, 120 + 120 * m + o), pt(q, 240 + 120 * m + o)) for o in (0, 60) for m in range(3)]
        s += [line(pt(1 / 3, 90 + 60 * m), pt(1 / 3, 150 + 60 * m)) for m in range(6)]
        s += [line(pt(1 / 3, 90 + 120 * m + o), pt(1 / 3, 210 + 120 * m + o)) for o in (0, 60) for m in range(3)]
    elif k == 2:
        for m in range(18): th = 90 - 20 * m; s.append(arc(pt(.5, th), .5, th, th - 360))
    elif k == 3:
        for i in range(6):
            rho = .5 ** (i / 2); a = 90 + 45 * i
            s += [line(pt(rho, a - 90 * m), pt(rho, a - 90 * (m + 1))) for m in range(4)]
            s.append(arc((0, 0), rho / math.sqrt(2), a - 45, a - 45 - 360))
    elif k == 4:
        s += [line(pt(1, 90 - 30 * m), pt(1, 60 - 30 * m)) for m in range(12)]
        s += [line(pt(1, 90 - 150 * m), pt(1, 90 - 150 * (m + 1))) for m in range(12)]
        s.append(arc((0, 0), math.cos(math.radians(75)), 90, 90 - 360))
    elif k == 5:
        cs = [(0, 0)] + [pt(1 / 3, 90 - 60 * m) for m in range(6)]
        for m in range(6): cs += [pt(2 / 3, 90 - 60 * m), pt(1 / math.sqrt(3), 60 - 60 * m)]
        for c in cs: s.append(arc(c, 1 / 3, 90, 90 - 360))
    return s
def slen(s): return abs(math.radians(s[4] - s[3])) * s[2] if s[0] == "arc" else math.hypot(s[2][0] - s[1][0], s[2][1] - s[1][1])
def sample(s, n):
    u = np.linspace(0, 1, n)
    if s[0] == "arc": a = np.radians(s[3] + (s[4] - s[3]) * u); return np.stack([s[1][0] + s[2] * np.cos(a), s[1][1] + s[2] * np.sin(a)], 1)
    return np.stack([s[1][0] + (s[2][0] - s[1][0]) * u, s[1][1] + (s[2][1] - s[1][1]) * u], 1)

class Sheet:
    def __init__(self, k):
        self.k = k; self.st = sheet(k); self.L = [slen(s) for s in self.st]; rest = sum(self.L[1:]); n = len(self.st) - 1
        v = rest / (T_END - D0 - n * HOP); self.t0, self.t1 = [0.0], [D0]; tau = D0     # v：単位円の半径いくつ分を1秒で描くか（もとの時計で）
        for j in range(1, len(self.st)): tau += HOP; self.t0.append(tau); tau += self.L[j] / v; self.t1.append(tau)
        rng = np.random.default_rng(100 + k); self.pts, self.pr = [], []
        for j, s in enumerate(self.st):
            n = max(4, int(self.L[j] * R / 1.5)); p = sample(s, n); d = np.arange(n) * 1.5
            pr = .82 + .10 * np.sin(d / rng.uniform(40, 90) + rng.uniform(0, 6.28)) + .06 * np.sin(d / rng.uniform(9, 17) + rng.uniform(0, 6.28))
            pr *= np.clip((np.minimum(d, d[::-1]) + 3) / 10, .5, 1); self.pts.append(p); self.pr.append(np.clip(pr * 255, 0, 255))
        self.j = 0; self.i = 0                                                       # 描き終えた所（線の番号・点の番号）
    def starts(self): return [unwarp(a) + STAG * self.k for a in self.t0]            # 鉛筆が紙に着く時刻（秒）
    def state(self, t):
        """時刻 t の鉛筆：(線の番号, その線の進み 0..1, 紙から離れて移動中か)"""
        tau = warp(t - STAG * self.k)
        if t - STAG * self.k >= T_END: return len(self.st) - 1, 1.0, False
        j = max(0, int(np.searchsorted(self.t0, tau, "right")) - 1)
        if tau >= self.t1[j]: return j, 1.0, True
        return j, (tau - self.t0[j]) / (self.t1[j] - self.t0[j]), False
    def px(self, p, c=None, r=R):
        c = CEN[self.k] if c is None else c; return (c[0] + r * p[0], c[1] - r * p[1])
    def draw_to(self, ink, j, f):
        """線 j の進み f まで、ink（uint8）に描き足す"""
        while self.j < j or (self.j == j and self.i < int(f * (len(self.pts[j]) - 1))):
            p = self.pts[self.j]; n = len(p)
            end = n - 1 if self.j < j else int(f * (n - 1))
            for i in range(self.i, end): seg(ink, self.px(p[i]), self.px(p[i + 1]), self.pr[self.j][i], 1)
            self.i = end
            if self.j < j: self.j += 1; self.i = 0
            else: break
    def tip(self, j, f, hop):
        p = self.pts[j]
        if hop and j + 1 < len(self.st):
            tau = warp(0); return None
        x = f * (len(p) - 1); i = min(len(p) - 2, int(x)); q = p[i] + (p[i + 1] - p[i]) * (x - i); return self.px(q)
def seg(img, a, b, v, th): cv2.line(img, (int(round(a[0] * 16)), int(round(a[1] * 16))), (int(round(b[0] * 16)), int(round(b[1] * 16))), float(v), th, cv2.LINE_AA, 4)

def hires(sh):
    """重ねたときの大きさで、1枚ぶんを描く（uint8）"""
    h = R2 + 12; im = np.zeros((2 * h, 2 * h), np.uint8)
    for p, pr in zip(sh.pts, sh.pr):
        for i in range(len(p) - 1): seg(im, (h + R2 * p[i][0], h - R2 * p[i][1]), (h + R2 * p[i + 1][0], h - R2 * p[i + 1][1]), pr[i], 2)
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
    return pap, tooth, np.sqrt((xx - C2[0]) ** 2 + (yy - C2[1]) ** 2)
def title_layer():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    T.fit_text(d, (W / 2, 196), T.tr("6枚とも、同じ円から描きはじめる。重ねると？", "Six drawings begin with the same circle. Stack them?"), 44, 820, (236, 232, 222, 235), bold=False)
    a = np.asarray(im).astype(np.float32) / 255; return a[..., :3], a[..., 3:4]

def frames(want=None):
    """コマを順に作る（鉛筆の線は描き足していくので、頭から順に回す）。want があれば、その番号のコマだけ絵にする"""
    pap, tooth, DC = paper(); trgb, ta = title_layer(); shs = [Sheet(k) for k in range(6)]; ink = np.zeros((H, W), np.uint8); ov = np.zeros((H, W), np.uint8)
    hi = None; lay1 = [None] * 6; landed = [None] * 6; h1 = R + 8; h2 = R2 + 12; g7 = T.glow(7); first = None
    for fi in range(NF + 1):
        if fi == NF: yield fi, first; break
        t = fi / FPS; need = want is None or fi in want; tips = []; ov[:] = 0
        for sh in shs:
            tk = t - STAG * sh.k
            if t < TL[sh.k] - FLY:
                j, f, hop = sh.state(t); sh.draw_to(ink, j, f); s = sh.st[j]
                if tk >= T_END: al = 1 - T.sstep(0, .25, tk - T_END); pos = sh.px(sh.pts[j][-1])
                elif hop:                                                              # 紙から離れて、次の線の始まりへ
                    a_, b_ = sh.px(sh.pts[j][-1]), sh.px(sh.pts[min(j + 1, len(sh.st) - 1)][0]); u = (warp(tk) - sh.t1[j]) / HOP; pos = (a_[0] + (b_[0] - a_[0]) * u, a_[1] + (b_[1] - a_[1]) * u); al = .35
                else:
                    pos = sh.tip(j, f, False); al = 1.0
                    if s[0] == "arc": c = sh.px(s[1]); seg(ov, c, pos, 60, 1); cv2.circle(ov, (int(round(c[0] * 16)), int(round(c[1] * 16))), 40, 120, -1, cv2.LINE_AA, 4)   # コンパスの脚と針
                    else: seg(ov, sh.px(s[1]), sh.px(s[2]), 34, 1)                                                                                          # 定規のふち
                if al > 0: tips.append((pos, al))
            elif lay1[sh.k] is None:                                                   # 紙を切り出して、飛ぶ用意
                cx, cy = CEN[sh.k]; lay1[sh.k] = ink[cy - h1:cy + h1, cx - h1:cx + h1].copy(); ink[cy - h1:cy + h1, cx - h1:cx + h1] = 0
                if hi is None: hi = [hires(s_) for s_ in shs]
        if t > DUR - .6: tips = [(sh.px(sh.pts[0][0]), T.sstep(DUR - .5, DUR - .03, t)) for sh in shs]
        if not need: continue
        buf = pap.copy(); a = np.minimum(1, cv2.GaussianBlur(ink, (0, 0), .55).astype(np.float32) * (1.25 / 255)) + ov.astype(np.float32) / 255
        buf = buf * (1 - (a * tooth * .93)[..., None]) + WHITE * (a * tooth * .93)[..., None]
        wipe = T.sstep(T_WIPE, T_WIPE + 2.3, t); mask = None
        if wipe > 0: mask = np.clip((R2 * 1.12 * (1 - wipe) ** .8 - DC) / 46 + (1 - wipe) * 1.0, 0, 1) if wipe < 1 else np.zeros_like(DC)
        for k in ORDER:
            if lay1[k] is None: continue
            p = min(1.0, (t - (TL[k] - FLY)) / FLY)
            if p >= 1 and landed[k] is not None: I = landed[k]
            else:
                e = T.sstep(0, 1, p); m = 1 + (R2 / R - 1) * e; cx = CEN[k][0] + (C2[0] - CEN[k][0]) * e; cy = CEN[k][1] + (C2[1] - CEN[k][1]) * e; s2 = m * R / R2
                A1 = cv2.warpAffine(lay1[k], np.float32([[m, 0, cx - h1 * m], [0, m, cy - h1 * m]]), (W, H), flags=cv2.INTER_LINEAR)
                A2 = cv2.warpAffine(hi[k], np.float32([[s2, 0, cx - h2 * s2], [0, s2, cy - h2 * s2]]), (W, H), flags=cv2.INTER_LINEAR)
                w = T.sstep(.05, .7, p); I = cv2.GaussianBlur(A1, (0, 0), .6).astype(np.float32) * ((1 - w) * 1.25 / 255) + cv2.GaussianBlur(A2, (0, 0), .7).astype(np.float32) * (w * 1.12 / 255)
                if p >= 1: landed[k] = I
            c = T.sstep(TL[k] - .35, TL[k] + .25, t); col = WHITE * (1 - c) + COLS[k] * c
            g = 1.0 + (.30 * math.exp(-(t - TL[k]) / .22) if t >= TL[k] else 0)        # 重なった瞬間、少しだけ明るく
            al = I * tooth * (.90 * g)
            if TL[5] + .25 < t < T_WIPE + .4: al = al * (1 + .22 * np.exp(-((DC - (t - TL[5] - .25) * 300) / 70) ** 2))   # 重なりきったあと、光の輪が中心から外へ1回
            if mask is not None: al = al * mask
            al = np.clip(al, 0, .96)[..., None]; buf = buf * (1 - al) + col * al
        for pos, al in tips:
            T.add_glow(buf, g7, pos[0], pos[1], (255, 236, 200), .55 * al); T.add_glow(buf, T.glow(2.2), pos[0], pos[1], (255, 250, 240), .95 * al)
        buf = buf * (1 - ta) + trgb * ta
        fr = T.to_frame(buf, None, grain=fi)
        if fi == 0: first = fr
        yield fi, fr

def notes():
    """(時刻, MIDI, 強さ, 左右)"""
    out = []
    for k in range(6):
        sh = Sheet(k)
        for j, t in enumerate(sh.starts()):
            tones = P.chord_tones(int(t / CL), 57, 86); i = min(len(tones) - 1, 1 + 2 * RANK[k] + (0, 1, 0, -1)[j % 4])
            out.append((t, tones[i], .42 + .30 * min(1, sh.L[j] / 3), .32 if k % 2 == 0 else .68))
    for n, k in enumerate(sorted(range(6), key=lambda k: TL[k])):
        tones = P.chord_tones(int(TL[k] / CL), 57, 86); out.append((TL[k], tones[min(len(tones) - 1, 2 + 2 * n)], .78, .5))   # 重なる瞬間：下から上へ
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
        print("長さ", round(DUR, 2), "コマ", NF, "和音1つ", round(CL, 2))
        for k in range(6):
            sh = Sheet(k); st = sh.starts(); v = sum(sh.L[1:]) / (T_END - D0 - (len(sh.st) - 1) * HOP) * R
            print(k, "線", len(sh.st), "長さの合計(半径いくつ分)", round(sum(sh.L), 1), "鉛筆の速さ px/秒", round(v * A_WARP * 0 + R * 2 * math.pi / unwarp(D0)), "→", round(v * A_WARP), "〜", round(v * (2 - A_WARP)), "最後の線の始まり", round(st[-1], 2))
        ns = notes(); ts = np.array([n[0] for n in ns]); print("音の数", len(ns))
        for a in range(0, int(DUR) + 1, 4): print(f"  {a:2d}〜{a + 4:2d}秒：1秒に {np.sum((ts >= a) & (ts < a + 4)) / 4:.2f} 音")
        print("いちばん多い1秒", max(int(np.sum((ts >= a) & (ts < a + 1))) for a in np.arange(0, DUR, .25)), "音／いちばん長い間", round(float(np.diff(np.r_[ts, DUR + ts[0]]).max()), 2), "秒")
        sys.exit()
    if cmd == "stills":
        at = [float(x) for x in sys.argv[2:]] or [.3, 3.2, 12, 22, 34, T_END + 1.2, T_END + 3.0, T_END + 5.6, T_WIPE + 1.2]; want = {int(a * FPS): a for a in at}
        for fi, fr in frames(want):
            if fi in want: Image.fromarray(fr).save(f"build_sakuzu/s_{want[fi]:05.1f}_{T.LANG}.jpg", quality=92); print(want[fi], flush=True)
        sys.exit()
    out = f"output/sakuzu1_{T.LANG}.mp4"; wav = f"build_sakuzu/a_{T.LANG}.wav"; audio(wav); it = frames()
    T.encode(NF + 1, lambda i: next(it)[1], wav, out); print(out)
