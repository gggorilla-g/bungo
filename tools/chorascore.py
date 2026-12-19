# chorascore.py — bachscore と同じテイストで、別の曲（持ち主 12/19「このテイストで別の音楽も」）
#   曲：J.S.バッハ カンタータ BWV 140 第7曲 コラール「目覚めよと呼ぶ声あり」（1731年、著作権なし）。楽譜データは music21 の楽譜集（bach/bwv140.7）
#   4つの声（ソプラノ・アルト・テノール・バス）に玉が1つずつ。上の段にソプラノとアルト、下の段にテノールとバス
#   字幕のきまり（持ち主 12/19）：読点・倒置法・体言止め・助詞止めを使わない
# 元：楽譜の上を、光る玉がバッハを弾いていく（縦の動画・約2分）
#   canonscore.py（カノン）と同じ見せ方。持ち主 12/1「このフォーマットをもっと複雑なフリーのクラシックとかでやっても良さそう…つまりたまと音符が増える」
#     「実際の音符の数と球の数が一致してたほうがいい」「バッハとかはできるだけ長く聴きたいから」→ 最後まで
#   曲：J.S.バッハ『平均律クラヴィーア曲集 第1巻』前奏曲 ハ長調 BWV 846（1722年、著作権なし）。楽譜データは music21 の楽譜集（corpus）
#   声：半小節ごとの5つの音を、低い順に5つの声に分ける（どの小節も同じ形：低音・その上・右手の3つ）。声1つに玉1つ（5つ）。最後の和音で5つが全部そろう
#   python3 tools/bachscore.py stills ／ all（LANG_OUT=en で英語）→ output/bachscore1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
BPM = 60; BEAT = 60 / BPM
from music21 import corpus as _corpus
_SC = _corpus.parse("bach/bwv140.7")
_ev = []   # (拍, MIDI, 長さ, 段, 全音階の段, 臨時記号)
for _pi, _p in enumerate(_SC.parts):
    for _n in _p.flatten().notes:
        for _pt in (_n.pitches if _n.isChord else [_n.pitch]):
            acc = None
            if _pt.accidental is not None and _pt.accidental.displayStatus: acc = {"sharp": "♯", "flat": "♭", "natural": "♮"}.get(_pt.accidental.name)
            _ev.append((float(_n.offset), int(_pt.midi), float(_n.quarterLength), 0 if _pi < 2 else 1, int(_pt.diatonicNoteNum), acc, _pi))
NB = int(max(e[0] for e in _ev)); INTRO, OUTRO = 1.4, 4.2; DUR = INTRO + (NB + 2.5) * BEAT + OUTRO; NF = int(DUR * FPS)
def tb(b): return INTRO + b * BEAT
_vc = {e: (e[0], 3 - e[6]) for e in _ev}                          # 声＝パート（バス 0、テノール 1、アルト 2、ソプラノ 3）
VNAME = ["bass", "tenor", "alto", "sop"]
VCOL = [(90, 230, 210), (255, 214, 90), (246, 128, 160), (176, 150, 255)]
VOICES = {}; PN = {}
for vi, nm in enumerate(VNAME):
    es = sorted([e for e in _ev if _vc[e][1] == vi], key=lambda e: e[0])
    VOICES[nm] = (VCOL[vi], [(e[0], e[1], e[2]) for e in es], 0 if vi >= 2 else 1, 1 if vi >= 2 else -1)
    for k, e in enumerate(es): PN[(nm, k)] = (e[3], e[4], e[5])
# ---------- 紙の上の座標（px）。u＝五線に沿う向き、v＝上下 ----------
BW = 150.0; U0 = 260.0; LSP = 24.0
STAFF_V = [0.0, 300.0]
from music21 import pitch as _pitch
DN_E4, DN_G2 = _pitch.Pitch("E4").diatonicNoteNum, _pitch.Pitch("G2").diatonicNoteNum
def NV(name, k):   # その音符の上下の位置（段は右手＝ト音、左手＝ヘ音）
    st, dn, _ = PN[(name, k)]; base = DN_E4 if st == 0 else DN_G2; return STAFF_V[st] - (dn - base) * LSP / 2
def note_u(b): return U0 + b * BW
PW, PH, PV0 = int(U0 + (NB + 6) * BW + 1600), 1300, -650
SS = 1.25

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
    h, w = int(PH * SS), int(PW * SS)
    ink = np.zeros((h, w), np.float32)
    def P(u, v): return int(round(u * SS)), int(round((v - PV0) * SS))
    def line(u0, v0, u1, v1, wd): cv2.line(ink, P(u0, v0), P(u1, v1), 1.0, max(1, int(wd * SS)), cv2.LINE_AA)
    for st in (0, 1):
        for k in range(5): line(-2000, STAFF_V[st] - k * LSP, PW, STAFF_V[st] - k * LSP, 2.2)
    for b in range(0, NB + 5, 4):   # 小節線
        u = note_u(b) - BW * .45; line(u, STAFF_V[0] - 4 * LSP, u, STAFF_V[1], 3.2)
    line(70, STAFF_V[0] - 4 * LSP, 70, STAFF_V[1], 5)
    heads = []; accs = []
    for name, (col, notes, st0, sdir) in VOICES.items():
        for idx, (b, m, ln) in enumerate(notes):
            st, dn, acc = PN[(name, idx)]; u, v = note_u(b), NV(name, idx); heads.append((name, idx, u, v))
            base_v = STAFF_V[st]
            for lv in np.arange(base_v + LSP, v + 1, LSP): line(u - 26, lv, u + 26, lv, 2.2)
            for lv in np.arange(base_v - 5 * LSP, v - 1, -LSP): line(u - 26, lv, u + 26, lv, 2.2)
            q = np.array([P(*p) for p in ellipse_pts(u, v)], np.int32)
            if ln >= 2: cv2.polylines(ink, [q], True, 1.0, int(4.5 * SS), cv2.LINE_AA)
            else: cv2.fillPoly(ink, [q], 1.0, cv2.LINE_AA)
            if acc: accs.append((u - 34, v, acc))
            if st == 1 and ln < 4:   # 左手：符尾は下向き（低音）・上向き（その上）
                sd = -1 if name == "bass" else 1; su = u + (14.5 if sd > 0 else -14.5); line(su, v - sd * 3, su, v - sd * 84, 3.6)
    # 右手の16分音符：拍ごとに符尾を上へ、2本の連桁
    rh = sorted([(b, NV(nm, k), ln) for nm, (c_, ns, s_, d_) in VOICES.items() for k, (b, m, ln) in enumerate(ns) if PN[(nm, k)][0] == 0 and ln <= .5])
    from itertools import groupby
    for bt, g in groupby(rh, key=lambda x: int(x[0])):
        g = list(g); top = min(v for _, v, _ in g) - 80
        for b, v, ln in g: su = note_u(b) + 14.5; line(su, v - 3, su, top, 3.2)
        if len(g) > 1:
            u0, u1 = note_u(g[0][0]) + 13, note_u(g[-1][0]) + 16
            for k in (0, 1):
                yv = top + k * 15; q = np.array([P(u0, yv), P(u1, yv), P(u1, yv + 9), P(u0, yv + 9)], np.int32); cv2.fillPoly(ink, [q], 1.0, cv2.LINE_AA)
    im = Image.fromarray((np.clip(ink, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(52 * SS))
    for u, v, a_ in accs: d.text(P(u, v), a_, font=f, fill=255, anchor="mm")
    ink = np.array(im).astype(np.float32) / 255
    sh = cv2.GaussianBlur(np.roll(np.roll(ink, int(9 * SS), 0), int(6 * SS), 1), (0, 0), 4.5 * SS)
    gy, gx = np.gradient(cv2.GaussianBlur(ink, (0, 0), 1.6 * SS)); rim = np.clip(-(gx + gy) * 2.5, 0, 1) * ink
    em = Image.new("L", (w, h), 0); d2 = ImageDraw.Draw(em)
    d2.text(P(note_u(1.2), STAFF_V[0] - 4 * LSP - 170), "Bach: Wachet auf, ruft uns die Stimme", font=ImageFont.truetype(T.FJ, int(100 * SS)), fill=255, anchor="lm")
    d2.text(P(note_u(1.2), STAFF_V[0] - 4 * LSP - 70), "Chorale from Cantata BWV 140 (1731)", font=ImageFont.truetype(T.FJ, int(54 * SS)), fill=255, anchor="lm")
    em = np.array(em).astype(np.float32) / 255
    sh = np.maximum(sh, .9 * cv2.GaussianBlur(np.roll(np.roll(em, int(8 * SS), 0), int(5 * SS), 1), (0, 0), 4 * SS))
    U8 = lambda x: (np.clip(x, 0, 1) * 255).astype(np.uint8)
    return U8(ink), U8(sh), U8(rim), U8(em), heads

TILE = build_tile(); INK, SHD, RIM, EMI, HEADS = build_ink()

# ---------- カメラ（紙の上の点 (u, v) と、紙からの高さ h。v は下向きなので、世界の座標は (u, −v, h)） ----------
def W3(u, v, h=0.0): return np.array([u, -v, h], float)
def cam_target(t):
    b = (t - INTRO) / BEAT; b = min(max(b, -1.0), NB)
    if t > INTRO + NB * BEAT: b = NB + 1.2 * T.sstep(INTRO + NB * BEAT, DUR, t)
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
    col, notes, st, _ = VOICES[name]; ev = EVC[name]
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
EVC = {nm: [(tb(b), note_u(b), NV(nm, k), ln) for k, (b, m, ln) in enumerate(VOICES[nm][1])] for nm in VOICES}
# きらきらの粒：玉の通り道から、決まった乱数で出す（毎フレーム同じ結果になるように、出た時刻から位置を計算）
PRT = {}
for name in VOICES:
    rng = np.random.default_rng(hash(name) % 1000); col, notes, st, _ = VOICES[name]
    t_s, t_e = tb(notes[0][0]) - BEAT * 1.2, tb(notes[-1][0]) + .1; ts = np.sort(rng.uniform(t_s, t_e, int((t_e - t_s) * 70)))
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
    tc = t - INTRO; bar = int(max(0, tc) / BEAT // 4) + 1
    def draw(d):
        cap = None
        if tc < 6 * BEAT: cap = T.tr("4つの声部に玉が1つずつ割り当ててある", "Four voices, one ball each")
        elif tc < 14 * BEAT: cap = T.tr("上の段にソプラノとアルトの音が並ぶ", "Soprano and alto on the upper staff")
        elif tc < 22 * BEAT: cap = T.tr("下の段にテノールとバスの音が並ぶ", "Tenor and bass below")
        elif tc >= NB * BEAT: cap = T.tr("最後は4つの音がひとつの和音になる", "At last, four voices in one chord")
        if cap: T.fit_text(d, (W / 2, 1640), cap, 54, 900, (246, 244, 238, 255))
        if tc > 0: d.text((W - 150, 1760), T.tr(f"{min(bar, NB // 4 + 1)} 小節目", f"bar {min(bar, NB // 4 + 1)}"), font=T.fnt(34, False), fill=(220, 222, 226, 200), anchor="rm")
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .6, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    """粒の立った音（持ち主 12/1「これがダメな理由は音がつぶだって無いからだ」）：1音ずつ、はじいた瞬間がはっきり聞こえる楽器（録音のナイロン弦）。
       長く鳴りつづける鐘の音と、部屋の響きをやめる。次の音が来たら前の音は短く消す（同じ声の中で音が重ならない）。音の時刻はずらさない（玉が着く瞬間と同じ）"""
    import pleasant as P
    from scipy.signal import butter, sosfilt; LPF = butter(4, 3000, fs=P.SR, output="sos")   # 12/19「ノイズ入ってるよ」→ ハープとカリンバのはじく瞬間のザラつき（2.5kHz より上）を落とす
    INST = os.environ.get("INST", ""); VI = {"sop": "kalimba", "alto": "harp_pluck", "tenor": "felt", "bass": "felt"}; mix = P.Mix(DUR); N_ = mix.N
    pans = {"bass": .5, "tenor": .40, "alto": .60, "sop": .5}; vel = {"bass": .62, "tenor": .52, "alto": .56, "sop": .68}
    for name, (col, notes, s_, _) in VOICES.items():
        ns = sorted(notes)
        for k, (b, m, ln) in enumerate(ns):
            t = tb(b); nxt = tb(ns[k + 1][0]) if k + 1 < len(ns) else t + 2.5; hold = max(.16, nxt - t)       # 同じ声の次の音まで
            x = P.tone(m, INST or VI[name], vel[name]).astype(np.float64).copy(); x = sosfilt(LPF, x) if (INST or VI[name]) != "felt" else x; n = min(len(x), int((hold + .06) * SR)); x = x[:n]; r = min(n, int(.06 * SR)); x[-r:] *= np.linspace(1, 0, r)
            i = int(t * SR); k2 = min(n, N_ - i); g = .5 * vel[name] ** 1.3; pn = pans[name]
            if k2 > 0: mix.st[i:i + k2, 0] += x[:k2] * g * math.cos(pn * math.pi / 2); mix.st[i:i + k2, 1] += x[:k2] * g * math.sin(pn * math.pi / 2)
    return mix.write(path, dur=DUR, texture=False)   # 12/19「ノイズ入ってるよ」→ 4声が重なると飽和(tanh)でにごるのでかけない
def audio_old(path):
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32)
    def put(x, t, vel, pan):
        i = int(t * SR); k = min(len(x), N_ - i)
        if k > 0: st[i:i + k, 0] += x[:k] * vel * math.cos(pan * math.pi / 2); st[i:i + k, 1] += x[:k] * vel * math.sin(pan * math.pi / 2)
    pans = {"bass": .5, "tenor": .42, "s1": .3, "s2": .58, "s3": .72}; vel = {"bass": .8, "tenor": .5, "s1": .5, "s2": .5, "s3": .52}
    for name, (col, notes, s_, _) in VOICES.items():
        for b, m, ln in notes:
            t = tb(b)
            if name in ("bass", "tenor"): put(K.note(m, min(1.6, .5 + ln * .35)), t, vel[name], pans[name]); put(K.bell(m + 12, .8), t, .12, pans[name])
            else: put(K.bell(m, .9), t, vel[name], pans[name]); put(K.note(m, .5), t, .16, pans[name])
    st = K.room(st, send=.2, rt=1.6)
    tt = np.arange(N_) / SR; st *= np.minimum(1, (DUR - tt) / .8).clip(0, 1)[:, None]
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_chorascore", exist_ok=True)
    print("長さ", round(DUR, 1))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_chorascore/s", at=(.02, .12, .4, .7, .93, .985))); sys.exit()
    out = f"output/chorascore1_{T.LANG}.mp4"; audio("build_chorascore/a.wav"); T.encode(NF, make_frame, "build_chorascore/a.wav", out); print(out)
