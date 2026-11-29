# ripplefloor.py — うねる床：10×10 の木のタイルで 100 個のボールがはねる。18秒後に全部そろう（縦のショート）
#   持ち主 11/29：chordwood1（カノン進行を落ちるボールで鳴らす：ほかのショートの4.4倍・36時間で登録+19・維持率115.8%）の「これ系」を
#     マンネリにしないアイデア → 案2「見る角度：10×10 のマス目を斜め上から。床全体がうねって、18秒で平らにそろう」を採用
#   決まり：18秒の間にはねる回数を、真ん中からの距離で1回ずつ増やす（真ん中 12回 … 角 21回）。全部整数なので 18秒で全部が同時に着地。
#     同じ距離のボールは同時に着くので、同心円の波紋になる。はねる高さは周期の2乗に比例（同じ重力）＝真ん中が高く、外ほど低い
#   音：chordwood と同じ。輪（距離）ごとに1音、カノン進行の和音の音を低い方から。材質は輪ごとに 木・竹・空洞の木 の順
#   python3 tools/ripplefloor.py stills ／ all（LANG_OUT=en で英語）→ output/ripplefloor1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS = T.W, T.H, T.FPS
NG, CYC, INTRO, OUTRO = 30, 24.0, 1.25, 1.25; NB0 = 8; SUBC = 24.0; STEP = .75   # 持ち主 11/29「早くない？」→ 24秒で 真ん中 8回 … 角 35回   # 30×30。真ん中からの距離 0.5 マスごとに、18秒ではねる回数を1回ずつ増やす（持ち主 11/29「二列ずつ固定されてる。全体がウェーブするように」）
DUR = INTRO + CYC + OUTRO; NF = int(round(DUR * FPS))   # はじめ：高い所から全部いっしょに落ちる（INTRO 秒）。おわり：全部いっしょに同じ高さまで跳び上がる → 頭につながる（ループ）
MATS3 = ("wood", "bamboo", "hollow"); CHL = DUR / 8   # 和音は動画1本でちょうど1周（ループでつながる）
# ---- マス目と輪 ----
CELLS = []
for gi in range(NG):
    for gj in range(NG):
        x, z = gi - (NG - 1) / 2, gj - (NG - 1) / 2; CELLS.append((x, z, math.hypot(x, z)))
RMIN, RMAX = min(c[2] for c in CELLS), max(c[2] for c in CELLS)
LV = [int(round((c[2] - RMIN) / STEP)) for c in CELLS]; NL = max(LV) + 1   # 0（真ん中）… 約40
PER = [SUBC / (NB0 + l) for l in range(NL)]; HMAX = 7.0; G = 8 * HMAX / PER[0] ** 2
HT = [HMAX * (p / PER[0]) ** .75 for p in PER]; GRV = [8 * h / p ** 2 for h, p in zip(HT, PER)]   # 高さの差はゆるめる（外が速すぎて止まって見えないように）
def chord_at(t): return int(math.floor((t % DUR + 1e-6) / CHL)) % 8
def tones(ci): tn = K.canon_tones(ci, 48, 112); return (tn * 4)[:NL]
def yh(l, t):
    """床からの高さ。t=INTRO で全員が着地。その前は上から落ちてくる"""
    if t < INTRO: tau = INTRO - t; return .5 * G * tau * tau                    # 落ちてくる（全部同じ高さから）
    if t >= INTRO + CYC: tau = t - INTRO - CYC; return .5 * G * tau * (2 * OUTRO - tau)   # 跳び上がる（てっぺんで終わる＝はじめと同じ高さ）
    ph = (t - INTRO) % PER[l]; return .5 * GRV[l] * ph * (PER[l] - ph)
EV = sorted((INTRO + k * PER[l], l) for l in range(NL) for k in range(int(round(CYC / PER[l])) + 1))   # 0 秒から 18 秒の手前まで（18 秒＝次の周の 0 秒）
TE = np.array([e[0] for e in EV])
# ---- カメラ（斜め上から） ----
CAMH, CAMD, FOC, CY0 = 37.5, 35.5, 1330.0, 1000.0
TH = math.atan2(CAMH, CAMD) * .92
def proj(x, y, z):
    py, pz = y - CAMH, z + CAMD
    yc = py * math.cos(TH) + pz * math.sin(TH); zc = -py * math.sin(TH) + pz * math.cos(TH)
    return W / 2 + FOC * x / zc, CY0 - FOC * yc / zc, zc
PAL = [(206, 170, 122), (184, 134, 90), (214, 182, 118), (166, 112, 82), (196, 164, 136), (148, 100, 74)]   # 茶色寄りの6色（持ち主 11/29「球は茶色傾倒」）：生成り茶・キャラメル・蜂蜜・肉桂・ラテ・栗。床はさらに暗い木にして、球を浮かせる
def col(l): return PAL[l % len(PAL)]   # 輪ごとに順に（木の色と離して、輪の形を見やすく）
# ---- 背景（暗い木の部屋）と床（タイルは止まっているので、最初に1回だけ描く） ----
DARK = (np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32))
def make_bg():
    b = np.zeros((H, W, 3), np.float32); panel = T.wood_stack(W, 160, 12, seed=77, gap=3, tones=DARK)
    b[:panel.shape[0]] = panel[..., :3] * panel[..., 3:4]; b[panel.shape[0]:] = panel[-1:, :, :3] * .6
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b *= (1 - .55 * np.clip(np.hypot((xx - W / 2) / W, (yy - 1250) / H) * 1.6 - .2, 0, 1) ** 1.5)[..., None]; b *= .55
    TILE = (np.array([.33, .25, .18], np.float32), np.array([.25, .18, .13], np.float32)); gap = .10   # タイルは落ち着いた暗めの木（ボールが浮くように）
    for k, (x, z, r) in sorted(enumerate(CELLS), key=lambda e: -e[1][1]):   # 奥から
        q = [proj(x + sx * (.5 - gap), 0, z + sz * (.5 - gap))[:2] for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        tex = T.wood_stack(160, 160, 1, seed=200 + k, gap=0, tones=TILE)
        if k % 2: tex = np.ascontiguousarray(np.rot90(tex))
        M = cv2.getPerspectiveTransform(np.float32([[0, 0], [159, 0], [159, 159], [0, 159]]), np.float32(q))
        wp = cv2.warpPerspective(tex, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        a = wp[..., 3:4]; b = b * (1 - a) + wp[..., :3] * a
        th = np.float32([q[3], q[2], [q[2][0], q[2][1] + 10], [q[3][0], q[3][1] + 10]])   # 手前の厚み
        m = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(m, th.astype(np.int32), 255); mm = (m > 0)[..., None]
        b = np.where(mm, b * .35 + np.array([.30, .20, .12], np.float32) * .3, b)
    return np.clip(b, 0, 1).astype(np.float32)
BG = make_bg()
TQ = [np.array([proj(x + sx * .43, 0, z + sz * .43)[:2] for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]).round().astype(np.int32) for (x, z, r) in CELLS]   # タイルの面（光らせる用）
GLOWC = np.array([1.0, .66, .32], np.float32)   # 床の光の色（あたたかい琥珀）
SPR = {}
CIN, COUT, BALL1 = np.array([222, 190, 128.]), np.array([118, 76, 54.]), np.array([255, 210, 142.])   # 玉の色は真ん中（蜂蜜）→ 外（栗）のグラデーション（持ち主 11/30「ボールの並び自体で中央からのグラデーション」）。接地した瞬間だけ明るい琥珀に
NGR = 14
GRB = [min(NGR - 1, int((c[2] - RMIN) / (RMAX - RMIN + 1e-9) * NGR)) for c in CELLS]   # 真ん中からの距離で 0 … NGR−1
def spr(gb, lv, r):
    k = (gb, lv, int(round(r)))
    if k not in SPR:
        base = CIN + (COUT - CIN) * (gb / (NGR - 1)); c = base + (BALL1 - base) * (lv / 6); SPR[k] = T.sprite(tuple(int(v) for v in c), max(3, k[2]))
    return SPR[k]
GL = T.glow(30)
RB = .34   # ボールの半径（タイル1枚＝1）

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); ci = chord_at(t)
    st = []
    for k, (x, z, r) in enumerate(CELLS):
        l = LV[k]; y = yh(l, t)
        e_ = (min((t - INTRO) % PER[l], t - INTRO) if t < INTRO + CYC + .5 else t - INTRO - CYC) if t >= INTRO else 9.0
        st.append((z, x, y, l, e_, GRB[k]))
    # 影（床の上、高いほど小さく薄く）と、着地したタイルのやわらかい光
    sh = np.zeros((H, W), np.float32)
    for z, x, y, l, e_, _g in st:
        sx, sy, zc = proj(x, 0, z); s = FOC * RB / zc * (1.05 - .25 * min(1, y / HMAX)); al = .55 * (1 - .6 * min(1, y / HMAX))
        cv2.ellipse(sh, (int(sx), int(sy)), (max(1, int(s)), max(1, int(s * .42))), 0, 0, 360, al, -1, cv2.LINE_AA)
    buf *= (1 - cv2.GaussianBlur(sh, (0, 0), 3))[..., None]
    # 床も光る（持ち主 11/30「床も光らせましょ」）：玉が近いほどタイルがほのかに明るく、着地の瞬間に少し強く光ってすぐ消える（強さは 11/30「強すぎ」を受けて弱めた値）
    lm = np.zeros((H, W), np.float32)
    for k, (z, x, y, l, e_, _g) in enumerate(st):
        v = .25 * math.exp(-y / 1.0) + (.45 * math.exp(-e_ / .12) if e_ < .5 else 0)
        if v > .02: cv2.fillConvexPoly(lm, TQ[k], float(v), cv2.LINE_AA)
    lm = lm + cv2.GaussianBlur(lm, (0, 0), 12) * .45
    buf[:] = 1 - (1 - buf) * (1 - np.clip(lm, 0, 1)[..., None] * GLOWC * .5)
    # ボール（奥から手前へ）
    for z, x, y, l, e_, gb_ in sorted(st, key=lambda s_: -s_[0]):
        sx, sy, zc = proj(x, y + RB, z); r = FOC * RB / zc
        g_ = math.exp(-e_ / .16) if e_ < .7 else 0.0; sp = spr(gb_, int(round(g_ * 6)), r)   # 接地してからの時間で明るさ（7段）
        if e_ < .2:   # 着地で少しつぶれる
            kq = 1 - .16 * math.exp(-e_ / .045); h_, w_ = sp.shape[:2]; sp = cv2.resize(sp, (max(2, int(w_ / math.sqrt(kq))), max(2, int(h_ * kq))), interpolation=cv2.INTER_LINEAR); sy += r * (1 - kq)
        T.blit(buf, sp, sx, sy)
    nland = int(np.searchsorted(TE, t, "right"))
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("900個のボールを、カノン進行で", "900 balls, Pachelbel's Canon chords"), 64, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 250), T.tr("24秒後、全部そろう？", "Do they ALL line up at 24 s?"), 64, 980, INK)
        cap = None; tc = t - INTRO
        if cap:
            a0 = 8.85; a = int(255 * max(0, min(1, (tc - a0) / .25, (10.6 - tc) / .3)))
            T.fit_text(d, (W / 2, 1650), cap, 54, 980, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), T.tr("24秒の間に、真ん中 8回、9回 … 角は 34回。ちょうど整数回はねる", "In 24 s: center 8 bounces, then 9 … corners 34"), 32, 980, (190, 178, 160, 255), bold=False)
    out = T.to_frame(buf, draw, grain=fi); g = 1.0   # ループするので、出だしと終わりのフェードはしない
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    """ループ用：同じ1本ぶんを3回鳴らして、2回めだけを切り出す（前の回の響きが頭に残るので、つなぎ目で音が切れない）"""
    L3 = 3 * DUR; a = T.Audio(L3, mat="wood", max_same=6, window=.012)
    for rep_ in (0, 1, 2):
        for (t, l) in EV:   # 音は3段ごとに1つ（全部鳴らすと多すぎる）。最初と最後の全部そろう着地は全部の声で
            if l % 3 and abs(t - INTRO) > .01 and abs(t - INTRO - CYC) > .01: continue
            vq = l // 3; m = tones(chord_at(t))[vq % NL]; a.note(t + rep_ * DUR, m, vel=.62 + .25 * (1 - l / NL), pan=.5, mat=MATS3[vq % 3])
    under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON], CHL, L3 + .5, .035)[: int(T.SR * L3)]
    tmp = path + ".full.wav"; a.write(tmp, room=(.14, 1.1), under=under)
    import soundfile as sf
    x, sr = sf.read(tmp); n = int(round(NF / FPS * sr)); sf.write(path, x[n:2 * n], sr); return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_ripplefloor", exist_ok=True)
    print("長さ", round(DUR, 2), "着地", len(EV), "輪ごとの数", [LV.count(l) for l in range(NL)])
    if cmd == "stills": print(T.stills(NF, make_frame, "build_ripplefloor/s", at=(0, .7 / DUR, (INTRO + 5.3) / DUR, (INTRO + 9.0) / DUR, (INTRO + CYC + .7) / DUR, .995))); sys.exit()
    out = f"output/ripplefloor1_{T.LANG}.mp4"; audio("build_ripplefloor/a.wav"); T.encode(NF, make_frame, "build_ripplefloor/a.wav", out); print(out)
