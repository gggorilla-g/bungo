# canonswap1.py — 1周ごとに、先頭の玉と楽器が入れかわるカノン（コメントのリクエスト「だんだん楽器が変わってくるカノン旋律」、持ち主 12/6「2で」）
#   ・土台は canonscore5（白樺の板の楽譜、玉が符頭をはねる）。ちがい：声は3つ（先頭・追いかけ・低音）。先頭の玉は1周（8和音）ごとに素材と楽器が変わる
#     ローズウッド＝マリンバ → ガラス＝グラスハープ → 銀＝チェレスタ → 真ちゅう＝オルゴール → （最初に戻る）
#   ・先頭は周ごとに本物のカノンの旋律を順に弾く：A（2分の下りる旋律）→ B → C（8分）→ サビ（16分）。だんだん細かくなる
#   ・前の周の楽器は、中の段で1周おくれて同じ旋律を追いかける（カノン）。周の変わり目で、先頭の玉は空中で次の素材に変わり、追いかけの玉は前の先頭の素材になる
#   ・4周（32和音・51.2秒）で最初と同じ形に戻る完全ループ。t=0 の追いかけ＝オルゴールのサビ＝最後の周の先頭の続き
#   python3 tools/canonswap1.py stills ／ all → output/canonswap1_ja.mp4
import math, os, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
BPM = 37.5; BEAT = 60 / BPM; NB = 32; INTRO, OUTRO = 0.0, 0.0; DUR = NB * BEAT; NF = int(DUR * FPS); PRE = 8
def tb(b): return INTRO + b * BEAT

# ---------- 曲（拍, MIDI, 長さ） ----------
BASS = [48, 43, 45, 40, 41, 36, 41, 43]   # C3 G2 A2 E2 F2 C2 F2 G2
LA = [76, 74, 72, 71, 69, 67, 69, 71]      # ミ レ ド シ ラ ソ ラ シ
LB = [72, 71, 69, 67, 65, 64, 65, 62]      # ド シ ラ ソ ファ ミ ファ レ
LC = [72, 76, 79, 77, 76, 72, 76, 74, 72, 69, 72, 79, 77, 81, 79, 77]   # 8分：ド ミ ソ ファ ミ ド ミ レ …
# サビ（いちばん有名な16分の所。ハ長調）：1和音＝16分8つ。(音, 16分いくつ)
SABI = [[(76, 2), (72, 1), (74, 1), (76, 2), (72, 1), (74, 1)], [(76, 1), (64, 1), (65, 1), (67, 1), (69, 1), (71, 1), (72, 1), (74, 1)],
        [(72, 2), (69, 1), (71, 1), (72, 2), (64, 1), (65, 1)], [(67, 1), (69, 1), (67, 1), (65, 1), (67, 1), (72, 1), (71, 1), (72, 1)],
        [(69, 2), (72, 1), (71, 1), (69, 2), (67, 1), (65, 1)], [(67, 1), (65, 1), (64, 1), (65, 1), (67, 1), (69, 1), (71, 1), (72, 1)],
        [(69, 2), (72, 1), (71, 1), (72, 2), (71, 1), (69, 1)], [(71, 1), (72, 1), (74, 1), (72, 1), (71, 1), (72, 1), (69, 1), (71, 1)]]
def sabi(c0):
    out = []
    for k, ch in enumerate(SABI):
        u = 0
        for m, n in ch: out.append((c0 + k + u / 8, m, n / 8)); u += n
    return out
def lc(c0): return [(c0 + k * .5, m, .5) for k, m in enumerate(LC)]
def lead(off): return [x for c in range(-2, 4) for x in (sabi(c * 8) if (c + off) % 2 == 0 else lc(c * 8))]
# 周ごとの先頭：(玉の素材, 楽器, 光の色, 画面の名前)
PASS = [("rosewood", "marimba", (226, 128, 84), "マリンバ"), ("glass", "glass", (110, 186, 222), "ガラス"),
        ("steel", "celesta", (150, 164, 196), "チェレスタ"), ("brass", "orgel", (226, 172, 70), "オルゴール")]
def pass_of(b): return int(math.floor(b / 8 + 1e-6))
def melody(P):
    c0 = P * 8; k = P % 4
    if k == 0: return [(c0 + i, LA[i], 1) for i in range(8)]
    if k == 1: return [(c0 + i, LB[i], 1) for i in range(8)]
    if k == 2: return lc(c0)
    return sabi(c0)
LEAD = [x for P in range(-2, 6) for x in melody(P)]
VOICES = {   # 名前: (色, [(拍, MIDI, 長さ)], 段, 符尾の向き)。ここでの「拍」＝和音1つ（半小節）。色は使わない（周ごとの色は PASS）
    "bass": ((120, 96, 76), [(c * 8 + k, BASS[k], 1) for c in range(-2, 6) for k in range(8)], 2, -1),
    "lead": ((0, 0, 0), LEAD, 0, 1),
    "follow": ((0, 0, 0), [(b + 8, m, ln) for b, m, ln in LEAD], 1, -1),
}
def voice_pass(name, b):
    """その時の、声の素材の番号（PASS の添字）"""
    if name == "lead": return pass_of(b) % 4
    if name == "follow": return (pass_of(b) - 1) % 4
    return None

# ---------- 紙の上の座標（px）。u＝五線に沿う向き、v＝上下 ----------
BW = 360.0; U0 = 260.0 + PRE * BW; LSP = 24.0                          # 1拍の幅、最初の拍の位置、五線の間
STAFF_V = [0.0, 250.0, 520.0]                               # ト音・ト音・ヘ音の段の、いちばん下の線
LET = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6, 1: 0, 6: 3}   # 音名の段（C=0 … B=6）。D 長調なので C#→C、F#→F
def step(m):   # C0 からの全音階の段
    return (m // 12 - 1) * 7 + LET[m % 12]
def note_v(m, staff):
    base = step(64) if staff < 2 else step(43)              # いちばん下の線：E4 ／ G2
    return STAFF_V[staff] - (step(m) - base) * LSP / 2
def note_u(b): return U0 + b * BW
PW, PH, PV0 = int(U0 + (NB + 9) * BW + 1600), 1600, -650          # 紙の画像の大きさ。v=PV0 が画像の上
SS = 2                                                      # 紙の画像は2倍の細かさで描く

def ellipse_pts(u, v, a=13.5, b=9.5, ang=-22):
    th = np.linspace(0, 2 * np.pi, 28); c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    x, y = a * np.cos(th), b * np.sin(th); return np.stack([u + x * c - y * s, v + x * s + y * c], 1)

TILE_N = 1024
def build_tile():
    """木の板の質感（つなぎ目なしでくり返せる 1024×1024）：五線の向き（横）に流れる木目、板の継ぎ目、ゆるいむら"""
    rng = np.random.default_rng(5); n = TILE_N
    def wrapblur(x, sx, sy): return cv2.GaussianBlur(np.tile(x, (3, 3)), (0, 0), sigmaX=sx, sigmaY=sy)[n:2 * n, n:2 * n]
    g1 = wrapblur(rng.normal(0, 1, (n, n)).astype(np.float32), 90, 2.2); g1 = g1 / g1.std()
    g2 = wrapblur(rng.normal(0, 1, (n, n)).astype(np.float32), 60, 2.5); g2 = g2 / g2.std()
    m = wrapblur(rng.normal(0, 1, (n, n)).astype(np.float32), 60, 60); m = m / m.std()
    grain = .05 * np.sin(g1 * 2.4) + .025 * g2 + .03 * m
    yy = np.arange(n)[:, None]; seam = np.zeros((n, 1), np.float32)
    for y0 in range(0, n, 256): seam += np.exp(-((yy - y0) / 1.6) ** 2) * .16
    base = np.array([.92, .88, .80], np.float32); dark = np.array([.84, .78, .68], np.float32)   # 白樺のような白っぽい木
    k = np.clip(.5 + grain * 1.6, 0, 1)[..., None]
    img = base * (1 - k) + dark * k; img = img * (1 - .5 * seam[..., None])
    for _ in range(90):                                                         # 白樺の横向きの黒い皮目（短い線）
        x0, y0 = int(rng.uniform(0, n)), int(rng.uniform(0, n)); L = int(rng.uniform(6, 40)); th = int(rng.uniform(1, 3))
        for ox in (-n, 0, n):
            cv2.line(img, (x0 + ox, y0), (x0 + ox + L, y0), (.48, .42, .36), th, cv2.LINE_AA); img += rng.normal(0, .004, (n, n, 1)).astype(np.float32)
    return np.clip(img, 0, 1).astype(np.float32)

def build_ink():
    """譜面（紙の帯）：墨の濃さ・影・明るいふち・光る字を、それぞれ 0..255 の1枚に"""
    h, w = PH * SS, PW * SS
    ink = np.zeros((h, w), np.float32)
    def P(u, v): return int(round(u * SS)), int(round((v - PV0) * SS))
    def line(u0, v0, u1, v1, wd): cv2.line(ink, P(u0, v0), P(u1, v1), 1.0, max(1, int(wd * SS)), cv2.LINE_AA)
    for st in (0, 1, 2):
        for k in range(5): line(-2000, STAFF_V[st] - k * LSP, PW, STAFF_V[st] - k * LSP, 2.2)
    for b in range(-PRE, NB + 9, 2):   # 小節線（和音2つ＝1小節）
        u = note_u(b) - BW * .45; line(u, STAFF_V[0] - 4 * LSP, u, STAFF_V[2], 3.2)
    im = Image.fromarray((ink * 255).astype(np.uint8)); d = ImageDraw.Draw(im); f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(64 * SS))
    ink = np.array(im).astype(np.float32) / 255
    heads = []
    for name, (col, notes, st, sdir) in VOICES.items():
        for idx, (b, m, ln) in enumerate(notes):
            u, v = note_u(b), note_v(m, st); heads.append((name, idx, u, v))
            base_v = STAFF_V[st]
            for lv in np.arange(base_v + LSP, v + 1, LSP): line(u - 26, lv, u + 26, lv, 2.2)
            for lv in np.arange(base_v - 5 * LSP, v - 1, -LSP): line(u - 26, lv, u + 26, lv, 2.2)
            q = np.array([P(*p) for p in ellipse_pts(u, v)], np.int32)
            if ln >= 2: cv2.polylines(ink, [q], True, 1.0, int(4.5 * SS), cv2.LINE_AA)
            else: cv2.fillPoly(ink, [q], 1.0, cv2.LINE_AA)
            if ln < .9: continue
            su = u + (14.5 if sdir > 0 else -14.5); line(su, v - sdir * 3, su, v - sdir * 84, 3.6)
    for name, (col, notes, st, sdir) in VOICES.items():   # 8分音符は2つずつ連桁
        ev = [(b, m) for b, m, ln in notes if ln == .5]
        for k in range(0, len(ev) - 1, 2):
            (b0, m0), (b1, m1) = ev[k], ev[k + 1]; su0, su1 = note_u(b0) + 14.5 * sdir, note_u(b1) + 14.5 * sdir
            v0, v1 = note_v(m0, st), note_v(m1, st); vv = min(v0, v1) - 84 if sdir > 0 else max(v0, v1) + 84
            line(su0, v0, su0, vv, 3.6); line(su1, v1, su1, vv, 3.6)
            q = np.array([P(su0 - 1.5, vv), P(su1 + 1.5, vv), P(su1 + 1.5, vv + 11 * sdir), P(su0 - 1.5, vv + 11 * sdir)], np.int32); cv2.fillPoly(ink, [q], 1.0, cv2.LINE_AA)
    sh = cv2.GaussianBlur(np.roll(np.roll(ink, int(9 * SS), 0), int(6 * SS), 1), (0, 0), 4.5 * SS)
    gy, gx = np.gradient(cv2.GaussianBlur(ink, (0, 0), 1.6 * SS)); rim = np.clip(-(gx + gy) * 2.5, 0, 1) * ink
    em = Image.new("L", (w, h), 0); d2 = ImageDraw.Draw(em)
    for b0 in (-.3, NB - .3):                                                     # 0拍めと32拍めに同じ字（ループで同じ絵になる）
        d2.text(P(note_u(b0), STAFF_V[0] - 4 * LSP - 150), "Pachelbel's Canon", font=ImageFont.truetype(T.FJ, int(110 * SS)), fill=255, anchor="lm")
    CH8 = ["C", "G", "Am", "Em", "F", "C", "F", "G"]                                  # 持ち主 12/5「カノン進行のコードがわかるようなアピールがほしい」：和音の名前を楽譜の上に焼き印で
    for b in range(-PRE, NB + 9): d2.text(P(note_u(b) - 10, STAFF_V[0] - 4 * LSP - 70), CH8[b % 8], font=ImageFont.truetype(T.FJ, int(64 * SS)), fill=200, anchor="lm")
    em = np.array(em).astype(np.float32) / 255
    sh = np.maximum(sh, .9 * cv2.GaussianBlur(np.roll(np.roll(em, int(8 * SS), 0), int(5 * SS), 1), (0, 0), 4 * SS))
    U8 = lambda x: (np.clip(x, 0, 1) * 255).astype(np.uint8)
    return U8(ink), U8(sh), U8(rim), U8(em), heads

TILE = build_tile(); INK, SHD, RIM, EMI, HEADS = build_ink()

# ---------- カメラ（紙の上の点 (u, v) と、紙からの高さ h。v は下向きなので、世界の座標は (u, −v, h)） ----------
def W3(u, v, h=0.0): return np.array([u, -v, h], float)
def cam_target(t):
    b = t / BEAT; return W3(note_u(b) - 160, STAFF_V[1] - 30)
YAW = math.radians(24); PITCH = math.radians(42); DIST = 1050.0; FOC = 1250.0
def camera(t):
    tg = cam_target(t); dirh = np.array([math.cos(YAW), math.sin(YAW), 0.0])
    fwd = dirh * math.cos(PITCH) + np.array([0, 0, -math.sin(PITCH)]); pos = tg - fwd * DIST
    right = np.cross(fwd, np.array([0, 0, 1.0])); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    return pos, fwd, right, up, tg
def proj_many(c, P):
    pos, fwd, right, up, _ = c; d = np.atleast_2d(P) - pos; z = d @ fwd
    return np.stack([W / 2 + FOC * (d @ right) / z, H * .5 - FOC * (d @ up) / z], 1), z
def proj(c, p): xy, z = proj_many(c, p); return xy[0, 0], xy[0, 1], z[0]
def plane_H(c, sx, ox, oy):
    """紙の画像の画素 (x, y) → 画面 の透視変換。紙の (u, v) = ((x − ox)/sx, (y − oy)/sx)。カメラの前の4点で決める"""
    tg = c[4]; us = [tg[0] - 300, tg[0] + 900]; vs = [-tg[1] - 500, -tg[1] + 500]
    src = np.float32([[u * sx + ox, v * sx + oy] for u in us for v in vs])
    dst, _ = proj_many(c, np.array([W3(u, v) for u in us for v in vs])); return cv2.getPerspectiveTransform(src, dst.astype(np.float32))
# 紙の上に書く文字（3Dの中の文字）は日本語版でも英語にする（持ち主 12/1「日本語だとネタバレちっく。英語だと、お？なんだ？ってなる」）。下の字幕は日本語のまま
def warp_band(c, img):
    return cv2.warpPerspective(img, plane_H(c, SS, 0, -PV0 * SS), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

# ---------- 玉の通り道 ----------
def voice_pos(name, t):
    col, notes, st, _ = VOICES[name]; ev = [(tb(b), note_u(b), note_v(m, st), ln) for b, m, ln in notes]
    for k in range(len(ev)):
        t0, u0, v0, ln = ev[k]
        t1 = ev[k + 1][0] if k + 1 < len(ev) else t0 + ln * BEAT
        if t < t1 or k == len(ev) - 1:
            if k == len(ev) - 1: return np.array([u0, v0, 0.0]), k
            _, u1, v1, _ = ev[k + 1]; s = (t - t0) / (t1 - t0); hgt = 10 + 95 * (t1 - t0) / BEAT
            return np.array([u0 + (u1 - u0) * s, v0 + (v1 - v0) * s, 4 * hgt * s * (1 - s) + 10]), k
    return None, -1
# きらきらの粒：玉の通り道から、決まった乱数で出す（毎フレーム同じ結果になるように、出た時刻から位置を計算）
PRT = {}
for name in VOICES:
    rng = np.random.default_rng(hash(name) % 1000); col, notes, st, _ = VOICES[name]
    t_s, t_e = -3.0, DUR + .1; ts = np.sort(rng.uniform(t_s, t_e, int((t_e - t_s) * 130)))
    ps = np.array([voice_pos(name, tt)[0] for tt in ts]); vel = rng.normal(0, 1, (len(ts), 3)) * np.array([14, 14, 10]) + np.array([-25, 0, 6])
    PRT[name] = (ts, ps, vel, rng.uniform(.6, 1.6, len(ts)), rng.uniform(0, 6.3, len(ts)))

GL_M, GL_B = T.glow(16), T.glow(44)
def mat_ball(kind, col, r, ss=4):
    """材質ごとの玉（RGBA 0..1）。石＝まだらでつやなし、ガラス＝すけて縁が明るい、木＝木目、金属＝映りこみの帯、陶器＝白くてつや"""
    R = r * ss; n = int(2 * R + 8 * ss); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); c0 = (n - 1) / 2
    X = (xx - c0) / R; Y = (yy - c0) / R; d2 = X * X + Y * Y; d = np.sqrt(d2); nz = np.sqrt(np.clip(1 - d2, 0, 1)); al = np.clip((1 - d) * R + .5, 0, 1)
    lam = np.clip((-X * .5 - Y * .6 + nz * .62) , 0, 1); c = np.asarray(col, np.float32) / 255; rng = np.random.default_rng(len(kind) * 7 + r)
    # 持ち主 12/6「1の玉は音色にあったテクスチャで」：音色と同じ素材にする
    #   低音＝空洞の木の音 → 黒っぽい木（つやなし）、声1＝マリンバ → ローズウッド（赤茶の木目、少しつや）、声2＝ガラス → ガラス
    #   声3＝チェレスタ（鋼の板）→ 銀の金属、声4＝オルゴール（真ちゅうの櫛）→ 金色の真ちゅう
    def grain(base, freq, amp):
        g = np.sin((Y * freq + np.sin(X * 2.6 + Y * 1.3) * 1.4) * 3.1) * .5 + .5
        fine = cv2.GaussianBlur(rng.normal(0, 1, (n, n)).astype(np.float32), (0, 0), .8 * ss); fine = fine / (fine.std() + 1e-6)
        return np.asarray(base, np.float32) * (1 - amp + amp * g)[..., None] * (1 + .05 * fine)[..., None]
    if kind == "darkwood":
        rgb = grain([.42, .30, .21], 7, .30) * (.40 + .65 * lam)[..., None]
    elif kind == "rosewood":
        rgb = grain([.62, .33, .22], 9, .32) * (.42 + .62 * lam)[..., None]
    elif kind == "glass":
        rim = np.clip((d - .55) / .45, 0, 1) ** 2; rgb = (c * .55 + .35) * (.35 + .65 * rim)[..., None] + (.5 * lam ** 6)[..., None]; al = al * (.45 + .55 * rim)
    elif kind == "steel":
        env = .30 + .70 * np.clip(np.sin((Y - X * .3) * 4.5) * .5 + .5, 0, 1) ** 2; rgb = np.array([.84, .85, .88], np.float32) * (env * (.45 + .55 * nz))[..., None]
    elif kind == "brass":
        env = .30 + .70 * np.clip(np.sin((Y - X * .3) * 4.5) * .5 + .5, 0, 1) ** 2; rgb = np.array([.90, .72, .38], np.float32) * (env * (.45 + .55 * nz))[..., None]
    else:
        rgb = np.array([.94, .92, .88], np.float32) * (.55 + .5 * lam)[..., None]
    if kind != "darkwood":
        spec = np.exp(-(((X + .35) / .16) ** 2 + ((Y + .40) / .12) ** 2)) * {"glass": .9, "steel": .95, "brass": .85, "rosewood": .30}.get(kind, .25); rgb = rgb + spec[..., None]
    img = np.dstack([np.clip(rgb, 0, 1), al]).astype(np.float32)
    return cv2.resize(img, (n // ss, n // ss), interpolation=cv2.INTER_AREA)
BALL_BASS = [mat_ball("darkwood", (0, 0, 0), rr) for rr in range(6, 64)]
BALL_P = [[mat_ball(PASS[k][0], PASS[k][2], rr) for rr in range(6, 64)] for k in range(4)]
SWAP = .35   # 周の変わり目の手前、最後の跳ねの空中で、この和音ぶんの時間をかけて次の素材に変わる
def ball_sprite(name, t, r):
    i = min(57, max(0, int(round(r)) - 6))
    if name == "bass": return BALL_BASS[i]
    b = t / BEAT; k1 = voice_pass(name, b); nxt = 8 * (pass_of(b) + 1); s_ = (b - (nxt - SWAP)) / SWAP
    if s_ <= 0: return BALL_P[k1][i]
    k2 = voice_pass(name, nxt + 1e-3); s_ = min(1.0, s_); s_ = s_ * s_ * (3 - 2 * s_)
    return BALL_P[k1][i] * (1 - s_) + BALL_P[k2][i] * s_
def make_frame(fi):
    t = fi / FPS; c = camera(t)
    buf = cv2.warpPerspective(TILE, plane_H(c, 1.0, 0, 0), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    ink, sh, rim, em = [warp_band(c, x).astype(np.float32)[..., None] / 255 for x in (INK, SHD, RIM, EMI)]
    buf = buf * (1 - .16 * sh); buf = buf * (1 - .62 * ink) + np.array([.52, .44, .37], np.float32) * (.62 * ink) + rim * .06   # 持ち主 12/5「全体楽譜も白っぽくして、コントラストを感じない柔らかな雰囲気で」：墨はうすい茶灰、影は浅く
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vig = 1 - .18 * (((xx - W / 2) / (W * .75)) ** 2 + ((yy - H * .55) / (H * .7)) ** 2)
    buf *= np.clip(vig, .35, 1)[..., None]
    buf = buf * (1 - .35 * em)                                                       # 字は焼き印（光らせない）
    add = np.zeros_like(buf)
    for name, idx, u, v in HEADS:   # 当たった符頭が光る
        col, notes, st, _ = VOICES[name]; e = t - tb(notes[idx][0])
        if name != "bass": col = PASS[voice_pass(name, notes[idx][0] + 1e-3)][2]
        if e < 0: continue
        a = 1.1 * math.exp(-e / .7)
        if a < .02: continue
        pts, z = proj_many(c, np.array([W3(pu, pv, 2) for pu, pv in ellipse_pts(u, v, 15, 11)]))
        if (z < 50).any(): continue
        cv2.fillPoly(add, [(pts * 16).round().astype(np.int32)], tuple(float(x) / 255 * a for x in col), cv2.LINE_AA, 4)
    add = np.clip(add, 0, 1); gl = cv2.GaussianBlur(add, (0, 0), 6) * 1.1 + cv2.GaussianBlur(add, (0, 0), 20) * .6   # 持ち主「踏んだ音符のところは光らせましょう」
    buf = 1 - (1 - buf) * (1 - np.clip(add + gl, 0, 1))
    for name in VOICES:   # 玉（つやのない木の玉。紙に落ちる影つき）
        p, k = voice_pos(name, t)
        if p is None: continue
        col = VOICES[name][0]; x, y, z = proj(c, W3(*p))
        if z < 50: continue
        r = 11.5 * FOC / z; gx, gy, _ = proj(c, W3(p[0], p[1], 0)); sa = .35 * max(.15, 1 - p[2] / 180)   # 持ち主 12/5「音符のサイズと玉のサイズ合わせて」：符頭（13.5×9.5）と同じ大きさ
        sh_ = np.zeros((H, W), np.float32); cv2.ellipse(sh_, (int(gx + 4), int(gy + 3)), (int(r * 1.8), int(r * .9)), -20, 0, 360, 1.0, -1, cv2.LINE_AA)
        x0, x1, y0_, y1 = max(0, int(gx - r * 3)), min(W, int(gx + r * 3)), max(0, int(gy - r * 3)), min(H, int(gy + r * 3))
        if x1 > x0 and y1 > y0_: reg = cv2.GaussianBlur(sh_[y0_:y1, x0:x1], (0, 0), max(1, r * .35)); buf[y0_:y1, x0:x1] *= (1 - sa * reg)[..., None]
        T.blit(buf, ball_sprite(name, t, r), x, y)
    tc = t - INTRO
    def draw(d):
        if os.environ.get("NOTEXT") == "1": return                                     # 長尺（canonswap_long.py）：字なし
        CH8 = ["C", "G", "Am", "Em", "F", "C", "F", "G"]; ci = int(math.floor(t / BEAT + 1e-6)) % 8; x0 = W / 2 - 3.5 * 112   # 上に、カノン進行の8つの和音（いまの和音が色づく）
        d.text((W / 2, 128), "カノン進行", font=T.fnt(34), fill=(110, 84, 60, 255), anchor="mm", stroke_width=4, stroke_fill=(250, 246, 238, 220))
        for k, nm in enumerate(CH8):
            x = x0 + k * 112; on = k == ci
            d.rounded_rectangle([x - 50, 160, x + 50, 236], 16, fill=(232, 170, 96, 235) if on else (250, 246, 238, 190), outline=(150, 118, 86, 200), width=2)
            d.text((x, 198), nm, font=T.fnt(44 if on else 38), fill=(70, 46, 28, 255) if on else (140, 116, 92, 255), anchor="mm")
        bb = t / BEAT; kl = pass_of(bb) % 4; kf = (kl - 1) % 4; y0 = 292; pw = 224; gap = 28; xs = W / 2 - 1.5 * (pw + gap)   # 楽器の順番（先頭＝色、追いかけ＝うすい色）
        for k, (_, _, pc, nm) in enumerate(PASS):
            x = xs + k * (pw + gap); on = k == kl; fo = k == kf
            fill = tuple(int(v) for v in pc) + (235,) if on else ((tuple(int(250 * .7 + v * .3) for v in pc) + (215,)) if fo else (250, 246, 238, 170))
            d.rounded_rectangle([x - pw / 2, y0 - 36, x + pw / 2, y0 + 36], 18, fill=fill, outline=(150, 118, 86, 200), width=2)
            d.text((x, y0), nm, font=T.fnt(40 if on else 34), fill=(60, 40, 24, 255) if (on or fo) else (150, 128, 104, 255), anchor="mm")
            if k < 3: d.text((x + pw / 2 + gap / 2, y0), "›", font=T.fnt(36), fill=(150, 118, 86, 230), anchor="mm")
        cap = ["1周ごとに、玉と楽器が入れかわる", "前の楽器は、1周おくれて追いかける"][pass_of(bb) % 2]
        if cap:                                                                         # 白っぽい木の上なので、こげ茶の字に白いふち
            f = T.fnt(56); d.text((W / 2, 1640), cap, font=f, fill=(70, 46, 28, 255), anchor="mm", stroke_width=6, stroke_fill=(250, 246, 238, 235))
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = 1.0
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    """声ごとに音色を変える。低音＝木の低い音（T.Audio の空洞の木）、声1＝ガラス、声2＝マリンバ、声3＝チェレスタ、声4＝オルゴール。卒業式の旋律を弾いている声は少し大きく"""
    import pleasant as Pl
    BMAT = os.environ.get("MAT", "wood"); a = T.Audio(DUR + 3, mat=BMAT, max_same=8, window=.012)
    for b, m, ln in VOICES["bass"][1]:
        t = tb(b)
        if -.001 <= t < DUR - .001: a.note(t, m, vel=.62, pan=.5, mat=BMAT)
    under = K.pad([(r - 2, r + 10, f5 - 2) for (r, t3, f5) in K.CANON], BEAT, DUR + 3.5, .025)[: int(SR * (DUR + 3))]
    a.write(path, room=(.14, 1.1), under=under)
    w = wave.open(path); ch = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, ch) / 32768; w.close()
    if ch == 1: x = np.repeat(x, 2, 1)
    x = x * .55
    for name, pan in (("lead", .32), ("follow", .68)):
        for b, m, ln in VOICES[name][1]:
            t = tb(b)
            if not (-.001 <= t < DUR - .001): continue
            ph = ((b % 2) / 2); swell = .80 + .20 * math.sin(math.pi * ph)
            inst = PASS[voice_pass(name, b + 1e-3)][1]
            y = Pl.tone(m, inst, (.6 + .35 * swell) if name == "lead" else .55).astype(np.float32); L = min(len(y), int(SR * (ln * BEAT * 1.6 + .35))); y = y[:L].copy(); y[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR), dtype=np.float32)
            g = (.62 * swell if name == "lead" else .17 * swell) * {"glass": .9, "celesta": 1.1, "orgel": 1.0}.get(inst, 1.0); s0 = int(t * SR); k = min(L, len(x) - s0)
            x[s0:s0 + k, 0] += y[:k] * g * math.cos(pan * math.pi / 2); x[s0:s0 + k, 1] += y[:k] * g * math.sin(pan * math.pi / 2)
    N0 = int(SR * DUR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_canonswap1", exist_ok=True)
    print("長さ", round(DUR, 1))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_canonswap1/s", at=(0, .08, .3, .55, .8, .999))); sys.exit()
    out = f"output/canonswap1_{T.LANG}.mp4"; audio("build_canonswap1/a.wav"); T.encode(NF, make_frame, "build_canonswap1/a.wav", out); print(out)
