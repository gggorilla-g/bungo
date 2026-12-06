# suribachi.py — すり鉢の溝を、まっすぐ往復するだけの玉。1個ずつ足すと、円が転がって見える（縦のショート 1080×1920・60コマ）
#   持ち主 12/6「直線運動しかしてないのに円運動に見えるやつとかおもろいよね」→ 12/7「ためそ。すり鉢とかふりことかで摩擦ない無限運動で一個ずつとか」
#   しくみ（トゥースィーの対円）：まさつのない、底がなめらかなすり鉢（放物面）の中では、まん中を通る1本の溝の上を、玉は単振動で往復しつづける。
#     溝を半周ぶん等間かくに N 本（角度 θi = iπ/N）。玉 i の位置は A·cos(ωt − θi)·(cosθi, sinθi)。
#     このとき全部の玉は、半径 A/2 の円の上にいて、その円がすり鉢の中を転がる（中心が (A/2)(cosωt, sinωt) を回る）
#   流れ：問い → 玉を1個ずつ（1往復ごとに）足す → 8個そろうと円が転がって見える → 隠れていた「転がる円」を出して答え → 玉を1個ずつ取りだして、空のすり鉢に戻る（ループ）
#   音：玉が溝のはし（折り返し）に着くたび、いまの和音（カノン進行）の音を1つ。玉ごとに受け持つ音を変える。下じきの音は入れない（ボールの音だけ）
#   python3 tools/suribachi.py stills ／ all → output/suribachi1_ja.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
N, PER = 8, 2.4; OM = 2 * math.pi / PER                      # 玉の数、1往復の秒
CX, CY, RIM, A = 540.0, 1010.0, 488.0, 392.0; RB = 28; SQ = .78   # 12/7 試作1回めより鉢を大きく、見下ろしを深く
T_Q = 2.0                                                    # 問いだけの時間
T_ADD = [T_Q + i * PER for i in range(N)]                    # 玉 i を入れる時刻（1往復ごと）
T_FULL = T_ADD[-1] + PER                                     # 8個そろった
T_REV = T_FULL + PER * 1.5                                   # 答え（転がる円）を出す
T_OUT0 = T_REV + PER * 2.5                                   # 取りだし始め
T_OUT = [T_OUT0 + i * .5 for i in range(N)]                  # 玉 i を取りだす時刻（あとから入れたものから）
DUR = T_OUT[-1] + 1.4; NF = int(DUR * FPS)
TH = [i * math.pi / N for i in range(N)]
ORDER = [0, 4, 2, 6, 1, 5, 3, 7]                             # 入れる順（向きがばらけるように）
SLOT = {b: k for k, b in enumerate(ORDER)}                   # 玉 b は k 番めに入る
def t_in(b): return T_ADD[SLOT[b]]
def t_out(b): return T_OUT[N - 1 - SLOT[b]]                  # あとから入れた玉から取りだす
def pos(b, t):
    u = A * math.cos(OM * t - TH[b]); return CX + u * math.cos(TH[b]), CY + u * math.sin(TH[b]) * SQ   # 少し上から見下ろす（縦を 0.62 倍）
def present(b, t):
    """0〜1：入ってくる・出ていくときのやわらかい出入り"""
    return T.sstep(t_in(b), t_in(b) + .35, t) * (1 - T.sstep(t_out(b), t_out(b) + .35, t))
def chord_at(t): return int(max(0, t - T_Q) // PER) % 8
def tone(b, t):
    tt = K.canon_tones(chord_at(t), 55, 96); return tt[[0, 3, 1, 4, 2, 5, 6, 7][b] % len(tt)]
COL = [(238, 128, 150), (244, 150, 126), (246, 170, 104), (244, 192, 100), (240, 214, 112), (196, 212, 124), (150, 196, 170), (150, 170, 214)]

def turns():
    """折り返し（溝のはし）に着く時刻：ωt − θ = kπ"""
    ev = []
    for b in range(N):
        k = math.ceil((OM * t_in(b) - TH[b]) / math.pi)
        while True:
            t = (k * math.pi + TH[b]) / OM
            if t > t_out(b): break
            ev.append((t, b)); k += 1
    return sorted(ev)
EV = turns(); TE = np.array([e[0] for e in EV])

# ---------- 絵：すり鉢（上から少し斜めに見下ろす）。地は暗い木、鉢は茶色の釉と、内側の櫛目の溝 ----------
def make_bg():
    rng = np.random.default_rng(5)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    panel = T.wood_stack(W, 170, 12, seed=91, gap=3, tones=(np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32)))
    b = np.zeros((H, W, 3), np.float32); ph = min(H, panel.shape[0]); b[:ph] = panel[:ph, :, :3]; b[ph:] = panel[ph - 1:ph, :, :3]
    b *= .55
    ex, ey = (xx - CX) / RIM, (yy - CY) / (RIM * SQ); r = np.hypot(ex, ey); ang = np.arctan2(ey, ex)
    # 外のふち（釉の茶色）
    rim = (r < 1.10) & (r >= 1.0)
    glaze = np.array([.42, .24, .14], np.float32); b[rim] = glaze * (.75 + .25 * np.cos(ang[rim] + 2.2))[..., None]
    # 内側：素焼きの赤土色。ふちほど明るく、底へ向かって暗い。左上から光
    inner = r < 1.0
    base = np.array([.70, .46, .30], np.float32)
    shade = (.55 + .45 * r) * (1 + .10 * np.cos(ang + 2.4) * r)
    b[inner] = base * shade[inner][..., None]
    # 櫛目：12の扇に分けて、それぞれ平行な細い溝（すり鉢の目）
    sec = np.floor((ang + math.pi) / (2 * math.pi / 12)); mid = (sec + .5) * (2 * math.pi / 12) - math.pi
    off = r * np.sin(ang - mid) * RIM                          # 扇のまん中の線からの距離（px）
    comb = (np.abs(((off / 7.0) % 1) - .5) < .12) & (r > .16) & inner
    b[comb] *= .78
    edge = (np.abs(np.sin((ang + math.pi) * 6)) < .02) & inner & (r > .16); b[edge] *= .93   # 扇のさかいは薄く（玉の溝と見まちがえないように）   # 扇のさかい
    b += rng.normal(0, .012, b.shape).astype(np.float32)
    # 鉢の落ち影
    sh = ((r >= 1.10) & (r < 1.22) & (ey > 0)).astype(np.float32); sh = cv2.GaussianBlur(sh, (0, 0), 14); b *= (1 - .45 * sh)[..., None]
    return np.clip(b, 0, 1).astype(np.float32)
BG = make_bg()
SPR = [T.sprite(COL[b], RB) for b in range(N)]; GL = T.glow(30)
SHD = np.zeros((RB * 4, RB * 4), np.float32); cv2.ellipse(SHD, (RB * 2, RB * 2), (RB, int(RB * .55)), 0, 0, 360, 1.0, -1); SHD = cv2.GaussianBlur(SHD, (0, 0), 5)
f_big = T.fnt(66)

def groove(buf, b, a):
    """玉 b の溝（まん中を通る1本の線）を、少し濃く見せる"""
    if a <= 0: return
    m = np.zeros((H, W), np.uint8); x0, y0 = CX - RIM * .98 * math.cos(TH[b]), CY - RIM * .98 * math.sin(TH[b]) * SQ
    x1, y1 = CX + RIM * .98 * math.cos(TH[b]), CY + RIM * .98 * math.sin(TH[b]) * SQ
    cv2.line(m, (int(x0 * 8), int(y0 * 8)), (int(x1 * 8), int(y1 * 8)), 255, 5 * 8 // 8, cv2.LINE_AA, 3)
    f = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.2) * a; buf *= (1 - .32 * f)[..., None]

def make_frame(fi):
    t = fi / FPS; buf = BG.copy()
    for b in range(N): groove(buf, b, present(b, t))
    # 答え：隠れていた転がる円（半径 A/2）。中心は (A/2)(cosωt, sinωt)
    rv = T.sstep(T_REV, T_REV + .6, t) * (1 - T.sstep(T_OUT0 - .3, T_OUT0 + .3, t))
    if rv > 0:
        m = np.zeros((H, W), np.uint8); cx, cy = CX + A / 2 * math.cos(OM * t), CY + A / 2 * math.sin(OM * t) * SQ
        cv2.ellipse(m, (int(cx * 8), int(cy * 8)), (int(A / 2 * 8), int(A / 2 * SQ * 8)), 0, 0, 360, 255, 3 * 8 // 4, cv2.LINE_AA, 3)
        f = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.0) * rv; buf[:] = buf * (1 - .85 * f[..., None]) + np.array([1, .93, .78], np.float32) * (.85 * f[..., None])
    land = {}
    for (te, b) in EV:
        if te <= t: land[b] = te
    for b in sorted(range(N), key=lambda b: pos(b, t)[1]):     # 奥から描く
        a = present(b, t)
        if a <= 0: continue
        x, y = pos(b, t); lift = (1 - a) * 220                  # 入るときは上から落ちてくる・出るときは上へ
        sh = SHD * a * .55; x0, y0 = int(x - RB * 2), int(y - RB * 2 + 10)
        if 0 <= x0 and x0 + sh.shape[1] < W: buf[y0:y0 + sh.shape[0], x0:x0 + sh.shape[1]] *= (1 - sh)[..., None]
        e = t - land.get(b, -9)
        if e < .5: T.add_glow(buf, GL, x, y, COL[b], .5 * math.exp(-e / .14) * a)
        T.blit(buf, SPR[b], x, y - lift, al=a)
    nb = sum(1 for b in range(N) if present(b, t) > .5)

    def draw(d):
        INK = (246, 238, 226, 255); AC = (255, 214, 128, 255)
        T.fit_text(d, (W / 2, 168), "どの玉も、まっすぐ往復するだけ", 60, 960, AC)
        T.fit_text(d, (W / 2, 248), "1個ずつ足すと、何に見える？", 66, 960, INK)
        d.text((W / 2, 340), f"玉 {nb} 個", font=T.fnt(46), fill=(232, 224, 210, 255), anchor="mm")
        cap, sub, a0 = None, None, 0
        if T_FULL <= t < T_REV: cap, a0 = "円が、転がっている…？", T_FULL
        elif T_REV <= t < T_OUT0: cap, sub, a0 = "答え：玉は全部、転がる円の上にいる", "半分の大きさの円が、すり鉢の中を転がる（トゥースィーの対円）", T_REV
        if cap:
            al = int(255 * min(1, (t - a0) / .3)); T.fit_text(d, (W / 2, 1560), cap, 52, 960, (255, 226, 150, al))
            if sub: T.fit_text(d, (W / 2, 1640), sub, 32, 960, (220, 208, 190, al), bold=False)
        T.fit_text(d, (W / 2, 1780), "まさつのない、なめらかなすり鉢。玉は1本の溝の上を往復しつづける", 30, 960, (190, 178, 160, 255), bold=False)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .4, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    for (t, b) in EV:
        fade = present(b, t)
        if fade > .05: a.note(t, tone(b, t), vel=.62 * fade, pan=.5 + .38 * math.cos(OM * t - TH[b]) * math.cos(TH[b]), mat=("wood", "bamboo", "hollow")[b % 3])
    return a.write(path, room=(.06, .7))

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_suribachi", exist_ok=True)
    print("長さ", round(DUR, 1), "折り返し", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_suribachi/s", at=(.03, T_ADD[2] / DUR, T_ADD[5] / DUR, (T_FULL + 1) / DUR, (T_REV + 1.5) / DUR, (T_OUT0 + 2) / DUR))); sys.exit()
    out = "output/suribachi1_ja.mp4"; audio("build_suribachi/a.wav"); T.encode(NF, make_frame, "build_suribachi/a.wav", out); print(out)
