# canonscore.py — 楽譜の上を、光る玉がカノンを弾いていく（縦のショート）
#   持ち主 11/30：vutronglongmusic のリール（灰色の紙に立体の黒い楽譜。カメラが五線に沿って斜めに進み、光る玉が音符から音符へはねて、
#     当たった符頭が光る。玉のうしろにきらきらの粒）の録画 →「これテクスチャとかも真似て」
#   まねたのは見せ方だけ（紙の質感、斜めの透視、立体の黒い譜面、光る玉と粒、当たった符頭が光る、紙の上に光る文字）。
#     参考の曲（戦場のメリークリスマス）は著作権があるので使わない。曲はパッヘルベルのカノン（1700年ごろ、著作権なし）。チャンネルで人気の曲
#   話の流れ：低音だけ（青緑）→ 旋律（だいだい）→ 同じ旋律を2小節おくれて2つめの声（黄）→ 3つめ（ばら色）も加わる＝「カノン」→ D の和音
#   持ち主 12/1「素晴らしいのでそのまま最後まで」「5分は無理だけどもっとキリのいいところまで」→ 3つの声が全部入るところ（32拍）まで
#   python3 tools/canonscore.py stills ／ all（LANG_OUT=en で英語）→ output/canonscore1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
BPM = 72; BEAT = 60 / BPM; NB = 32; INTRO, OUTRO = 1.2, 3.0; DUR = INTRO + NB * BEAT + OUTRO; NF = int(DUR * FPS)
def tb(b): return INTRO + b * BEAT

# ---------- 曲（拍, MIDI, 長さ） ----------
BASS = [38 + 12, 45, 47, 42, 43, 38, 43, 45]   # D3 A2 B2 F#2 G2 D2 G2 A2
L1 = [78, 76, 74, 73, 71, 69, 71, 73]          # F#5 E5 D5 C#5 B4 A4 B4 C#5
L2 = [74, 73, 71, 69, 67, 66, 67, 64]          # D5 C#5 B4 A4 G4 F#4 G4 E4
L3 = [74, 78, 81, 79, 78, 74, 78, 76, 74, 71, 74, 81, 79, 83, 81, 79]   # 8分音符
VOICES = {   # 名前: (色, [(拍, MIDI, 長さ)], 段, 符尾の向き)
    "bass": ((90, 230, 210), [(c * 8 + k, BASS[k], 1) for c in range(4) for k in range(8)] + [(32, 50, 2)], 1, -1),
    "v1": ((255, 150, 60), [(8 + k, L1[k], 1) for k in range(8)] + [(16 + k, L2[k], 1) for k in range(8)] + [(24 + k * .5, L3[k], .5) for k in range(16)] + [(32, 74, 2)], 0, 1),
    "v2": ((255, 214, 90), [(16 + k, L1[k], 1) for k in range(8)] + [(24 + k, L2[k], 1) for k in range(8)] + [(32, 78, 2)], 0, -1),
    "v3": ((246, 128, 160), [(24 + k, L1[k], 1) for k in range(8)] + [(32, 81, 2)], 0, 1),
}   # 本物のカノンの入り方：2小節ごとに声が1つずつ、同じ旋律で入ってくる（低音 → 1つめ → 2つめ → 3つめ）

# ---------- 紙の上の座標（px）。u＝五線に沿う向き、v＝上下 ----------
BW = 190.0; U0 = 260.0; LSP = 24.0                          # 1拍の幅、最初の拍の位置、五線の間
STAFF_V = [0.0, 300.0]                                      # ト音の段・ヘ音の段の、いちばん下の線
LET = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6, 1: 0, 6: 3}   # 音名の段（C=0 … B=6）。D 長調なので C#→C、F#→F
def step(m):   # C0 からの全音階の段
    return (m // 12 - 1) * 7 + LET[m % 12]
def note_v(m, staff):
    base = step(64) if staff == 0 else step(43)              # いちばん下の線：E4 ／ G2
    return STAFF_V[staff] - (step(m) - base) * LSP / 2
def note_u(b): return U0 + b * BW
PW, PH, PV0 = int(U0 + NB * BW + 1600), 1300, -650          # 紙の画像の大きさ。v=PV0 が画像の上
SS = 2                                                      # 紙の画像は2倍の細かさで描く

def ellipse_pts(u, v, a=13.5, b=9.5, ang=-22):
    th = np.linspace(0, 2 * np.pi, 28); c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    x, y = a * np.cos(th), b * np.sin(th); return np.stack([u + x * c - y * s, v + x * s + y * c], 1)

TILE_N = 1024
def build_tile():
    """紙の質感（つなぎ目なしでくり返せる 1024×1024）：青みの灰色、細かい粒、ゆるいむら、繊維"""
    rng = np.random.default_rng(5); n = TILE_N
    def wrapblur(x, s): return cv2.GaussianBlur(np.tile(x, (3, 3)), (0, 0), s)[n:2 * n, n:2 * n]
    n1 = wrapblur(rng.normal(0, 1, (n, n)).astype(np.float32), 40); n1 = n1 / n1.std() * .012
    n3 = wrapblur(rng.normal(0, 1, (n, n)).astype(np.float32), 6); n3 = n3 / n3.std() * .012
    n2 = rng.normal(0, .02, (n, n)).astype(np.float32)
    fib = np.zeros((3 * n, 3 * n), np.float32)
    for _ in range(5000):
        x, y = rng.uniform(n, 2 * n), rng.uniform(n, 2 * n); a = rng.uniform(0, np.pi); L = rng.uniform(5, 22); v = float(rng.uniform(-.035, .035))
        for ox in (-n, 0, n):
            for oy in (-n, 0, n): cv2.line(fib, (int(x + ox), int(y + oy)), (int(x + ox + L * math.cos(a)), int(y + oy + L * math.sin(a))), v, 1, cv2.LINE_AA)
    fib = cv2.GaussianBlur(fib, (0, 0), .6)[n:2 * n, n:2 * n]
    g = n1 + n2 + n3 + fib; base = np.array([.40, .44, .47], np.float32)
    return np.clip(base[None, None, :] + g[..., None] * np.array([1, 1, 1.04], np.float32), 0, 1).astype(np.float32)

def build_ink():
    """譜面（紙の帯）：墨の濃さ・影・明るいふち・光る字を、それぞれ 0..255 の1枚に"""
    h, w = PH * SS, PW * SS
    ink = np.zeros((h, w), np.float32)
    def P(u, v): return int(round(u * SS)), int(round((v - PV0) * SS))
    def line(u0, v0, u1, v1, wd): cv2.line(ink, P(u0, v0), P(u1, v1), 1.0, max(1, int(wd * SS)), cv2.LINE_AA)
    for st in (0, 1):
        for k in range(5): line(-2000, STAFF_V[st] - k * LSP, PW, STAFF_V[st] - k * LSP, 2.2)
    for b in range(0, NB + 5, 4):   # 小節線
        u = note_u(b) - BW * .45; line(u, STAFF_V[0] - 4 * LSP, u, STAFF_V[1], 3.2)
    line(70, STAFF_V[0] - 4 * LSP, 70, STAFF_V[1], 5)
    im = Image.fromarray((ink * 255).astype(np.uint8)); d = ImageDraw.Draw(im); f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(64 * SS))
    for st in (0, 1):   # 調号（♯ 2つ：F と C）
        for k, (sv, base_) in enumerate(((step(77), step(64)), (step(72), step(64))) if st == 0 else ((step(53), step(43)), (step(48), step(43)))):
            v = STAFF_V[st] - (sv - base_) * LSP / 2; d.text(P(120 + 40 * k, v), "♯", font=f, fill=255, anchor="mm")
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
    d2.text(P(note_u(-.3), STAFF_V[0] - 4 * LSP - 150), "Pachelbel's Canon", font=ImageFont.truetype(T.FJ, int(110 * SS)), fill=255, anchor="lm")
    d2.text(P(note_u(15.4), STAFF_V[0] - 4 * LSP - 150), "A second voice chases the same tune", font=ImageFont.truetype(T.FJ, int(72 * SS)), fill=255, anchor="lm")
    d2.text(P(note_u(23.4), STAFF_V[0] - 4 * LSP - 150), "Then a third voice joins in", font=ImageFont.truetype(T.FJ, int(72 * SS)), fill=255, anchor="lm")
    em = np.array(em).astype(np.float32) / 255
    sh = np.maximum(sh, .9 * cv2.GaussianBlur(np.roll(np.roll(em, int(8 * SS), 0), int(5 * SS), 1), (0, 0), 4 * SS))
    U8 = lambda x: (np.clip(x, 0, 1) * 255).astype(np.uint8)
    return U8(ink), U8(sh), U8(rim), U8(em), heads

TILE = build_tile(); INK, SHD, RIM, EMI, HEADS = build_ink()

# ---------- カメラ（紙の上の点 (u, v) と、紙からの高さ h。v は下向きなので、世界の座標は (u, −v, h)） ----------
def W3(u, v, h=0.0): return np.array([u, -v, h], float)
def cam_target(t):
    b = (t - INTRO) / BEAT; b = min(max(b, -1.0), NB)
    if t > INTRO + NB * BEAT: b = NB + .8 * T.sstep(INTRO + NB * BEAT, DUR, t)
    return W3(note_u(b) + 120, STAFF_V[0] + 40)
YAW = math.radians(24); PITCH = math.radians(42); DIST = 900.0; FOC = 1250.0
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
    if t < ev[0][0] - BEAT * 1.2: return None, -1
    if t < ev[0][0]:   # 上から入ってくる
        u = 1 - (ev[0][0] - t) / (BEAT * 1.2); return np.array([ev[0][1] - 220 * (1 - u), ev[0][2] - 60 * (1 - u), 520 * (1 - u * u)]), -1
    for k in range(len(ev)):
        t0, u0, v0, ln = ev[k]
        t1 = ev[k + 1][0] if k + 1 < len(ev) else t0 + ln * BEAT
        if t < t1 or k == len(ev) - 1:
            if k == len(ev) - 1: return np.array([u0, v0, 0.0]), k
            _, u1, v1, _ = ev[k + 1]; s = (t - t0) / (t1 - t0); hgt = 40 + 70 * (t1 - t0) / BEAT
            return np.array([u0 + (u1 - u0) * s, v0 + (v1 - v0) * s, 4 * hgt * s * (1 - s) + 10]), k
    return None, -1
# きらきらの粒：玉の通り道から、決まった乱数で出す（毎フレーム同じ結果になるように、出た時刻から位置を計算）
PRT = {}
for name in VOICES:
    rng = np.random.default_rng(hash(name) % 1000); col, notes, st, _ = VOICES[name]
    t_s, t_e = tb(notes[0][0]) - BEAT * 1.2, tb(notes[-1][0]) + .1; ts = np.sort(rng.uniform(t_s, t_e, int((t_e - t_s) * 130)))
    ps = np.array([voice_pos(name, tt)[0] for tt in ts]); vel = rng.normal(0, 1, (len(ts), 3)) * np.array([14, 14, 10]) + np.array([-25, 0, 6])
    PRT[name] = (ts, ps, vel, rng.uniform(.6, 1.6, len(ts)), rng.uniform(0, 6.3, len(ts)))

GL_M, GL_B = T.glow(16), T.glow(44)
def make_frame(fi):
    t = fi / FPS; c = camera(t)
    buf = cv2.warpPerspective(TILE, plane_H(c, 1.0, 0, 0), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    ink, sh, rim, em = [warp_band(c, x).astype(np.float32)[..., None] / 255 for x in (INK, SHD, RIM, EMI)]
    buf = buf * (1 - .6 * sh); buf = buf * (1 - ink) + np.array([.03, .03, .035], np.float32) * ink + rim * .2
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vig = 1 - .45 * (((xx - W / 2) / (W * .75)) ** 2 + ((yy - H * .55) / (H * .7)) ** 2)
    buf *= np.clip(vig, .35, 1)[..., None]
    add = em * np.array([.45, 1.0, .88], np.float32) * .95
    for name, idx, u, v in HEADS:   # 当たった符頭が光る
        col, notes, st, _ = VOICES[name]; e = t - tb(notes[idx][0])
        if e < 0: continue
        a = .6 + .5 * math.exp(-e / .35); pts, z = proj_many(c, np.array([W3(pu, pv, 2) for pu, pv in ellipse_pts(u, v, 15, 11)]))
        if (z < 50).any(): continue
        cv2.fillPoly(add, [(pts * 16).round().astype(np.int32)], tuple(float(x) / 255 * a for x in col), cv2.LINE_AA, 4)
    for name in VOICES:   # 粒
        col = np.array(VOICES[name][0], np.float32) / 255; ts, ps, vel, life, ph = PRT[name]
        m = (ts <= t) & (t - ts < life)
        if not m.any(): continue
        e = (t - ts[m])[:, None]; Pp = ps[m] + vel[m] * e + np.array([0, 0, -8]) * e * e
        xy, z = proj_many(c, np.c_[Pp[:, 0], -Pp[:, 1], Pp[:, 2]]); a = (1 - e[:, 0] / life[m]) * (.5 + .5 * np.sin(t * 13 + ph[m]) ** 2)
        for (x, y), aa, zz in zip(xy, a, z):
            if zz > 50 and 0 <= x < W and 0 <= y < H: cv2.circle(add, (int(x * 16), int(y * 16)), int(16 * 1.7), tuple(float(v_) * aa for v_ in col * 1.1 + .3), -1, cv2.LINE_AA, 4)
    gl = cv2.GaussianBlur(add, (0, 0), 7) * 1.3 + cv2.GaussianBlur(add, (0, 0), 26) * 1.0
    buf = 1 - (1 - buf) * (1 - np.clip(add + gl, 0, 1))
    for name in VOICES:   # 玉（2つ並びの光る玉）
        p, k = voice_pos(name, t)
        if p is None: continue
        col = VOICES[name][0]; x, y, z = proj(c, W3(*p))
        if z < 50: continue
        r = 15 * 1250 / z; gx, gy, _ = proj(c, W3(p[0], p[1], 0))
        T.add_glow(buf, GL_B, gx, gy, col, .2 * max(0, 1 - p[2] / 160))
        T.add_glow(buf, GL_B, x, y, col, .5); T.add_glow(buf, GL_M, x, y, col, .85)
        for dx in (0.0,):   # 持ち主 12/1「実際の音符の数と球の数が一致してたほうがいい」→ 1つの声に玉1つ（同時に鳴る音の数＝玉の数）
            cv2.circle(buf, (int((x + dx) * 16), int(y * 16)), int(r * 16), tuple(min(1, v_ / 255 * .45 + .6) for v_ in col), -1, cv2.LINE_AA, 4)
            cv2.circle(buf, (int((x + dx - r * .2) * 16), int((y - r * .2) * 16)), int(r * .55 * 16), (1, 1, .97), -1, cv2.LINE_AA, 4)
    tc = t - INTRO
    def draw(d):
        cap = None
        if -0.5 < tc < 8 * BEAT - .3: cap = T.tr("低音が、8つの和音をくり返す", "The bass repeats 8 chords")
        elif 8 * BEAT < tc < 16 * BEAT - .3: cap = T.tr("その上に、旋律", "A melody on top")
        elif 16 * BEAT < tc < 24 * BEAT - .3: cap = T.tr("同じ旋律を、2小節おくれて追いかける", "The same melody, 2 bars behind")
        elif 24 * BEAT < tc < 32 * BEAT: cap = T.tr("3つめも加わって、3人で追いかける", "A third joins. Three voices chasing")
        elif tc >= 32 * BEAT: cap = T.tr("これが「カノン」", "That's a canon")
        if cap: T.fit_text(d, (W / 2, 1640), cap, 58, 840, (246, 244, 238, 255))
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .6, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32)
    def put(x, t, vel, pan):
        i = int(t * SR); k = min(len(x), N_ - i)
        if k > 0: st[i:i + k, 0] += x[:k] * vel * math.cos(pan * math.pi / 2); st[i:i + k, 1] += x[:k] * vel * math.sin(pan * math.pi / 2)
    pans = {"bass": .5, "v1": .3, "v2": .7, "v3": .5}
    for name, (col, notes, s_, _) in VOICES.items():
        for b, m, ln in notes:
            t = tb(b)
            if name == "bass": put(K.note(m, .8), t, .85, .5); put(K.note(m + 12, .6), t, .25, .5)
            else: put(K.bell(m, .85), t, {"v1": .62, "v2": .55, "v3": .5}[name], pans[name]); put(K.note(m, .5), t, .18, pans[name])
    for k, m in enumerate((62, 66, 69, 74, 78)): put(K.bell(m, 1.0), tb(NB) + .05 * k, .4, .2 + .15 * k)
    st = K.room(st, send=.2, rt=1.6)
    tt = np.arange(N_) / SR; st *= np.minimum(1, (DUR - tt) / .8).clip(0, 1)[:, None]
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_canonscore", exist_ok=True)
    print("長さ", round(DUR, 1))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_canonscore/s", at=(.03, .2, .4, .6, .8, .96))); sys.exit()
    out = f"output/canonscore1_{T.LANG}.mp4"; audio("build_canonscore/a.wav"); T.encode(NF, make_frame, "build_canonscore/a.wav", out); print(out)
