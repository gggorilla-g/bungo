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
NG, NL, CYC, INTRO, OUTRO = 6, 6, 18.0, .9, 2.8; NB0 = 8   # 6×6、輪は6つ。真ん中 8回 … 角 13回（持ち主 11/29「球の数減らして間隔開けて」「もうちょいゆっくり」）
DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
MATS3 = ("wood", "bamboo", "hollow"); CHL = CYC / 8
# ---- マス目と輪 ----
CELLS = []
for gi in range(NG):
    for gj in range(NG):
        x, z = gi - (NG - 1) / 2, gj - (NG - 1) / 2; CELLS.append((x, z, math.hypot(x, z)))
RMIN, RMAX = min(c[2] for c in CELLS), max(c[2] for c in CELLS)
UR = sorted({round(c[2], 4) for c in CELLS}); LV = [min(NL - 1, int(round(UR.index(round(c[2], 4)) * (NL - 1) / max(1, len(UR) - 1)))) for c in CELLS]   # 距離の順に 0（真ん中）… NL−1（角）
PER = [CYC / (NB0 + l) for l in range(NL)]; HMAX = 4.4; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO - 1e-6 else 0
def tones(ci): return K.canon_tones(ci, 55, 100)[::2][:NL]
def yh(l, t):
    """床からの高さ。t=INTRO で全員が着地。その前は上から落ちてくる"""
    if t < INTRO:
        tau = INTRO - t; return max(0.0, .5 * G * tau * (PER[l] - tau)) if tau < PER[l] / 2 else HT[l]
    ph = (t - INTRO) % PER[l]; return .5 * G * ph * (PER[l] - ph)
EV = sorted((INTRO + k * PER[l], l) for l in range(NL) for k in range(int((DUR - .3 - INTRO) / PER[l]) + 1))
TE = np.array([e[0] for e in EV])
# ---- カメラ（斜め上から） ----
CAMH, CAMD, FOC, CY0 = 8.0, 7.6, 1500.0, 960.0
TH = math.atan2(CAMH, CAMD) * .92
def proj(x, y, z):
    py, pz = y - CAMH, z + CAMD
    yc = py * math.cos(TH) + pz * math.sin(TH); zc = -py * math.sin(TH) + pz * math.cos(TH)
    return W / 2 + FOC * x / zc, CY0 - FOC * yc / zc, zc
def col(l):   # やわらかい色（マット）：桃 → 橙 → 黄（chordwood と同じ並び）
    u = l / (NL - 1); a, b, c = np.array([226, 132, 150.]), np.array([234, 170, 112.]), np.array([228, 206, 120.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
# ---- 背景（暗い木の部屋）と床（タイルは止まっているので、最初に1回だけ描く） ----
DARK = (np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32))
def make_bg():
    b = np.zeros((H, W, 3), np.float32); panel = T.wood_stack(W, 160, 12, seed=77, gap=3, tones=DARK)
    b[:panel.shape[0]] = panel[..., :3] * panel[..., 3:4]; b[panel.shape[0]:] = panel[-1:, :, :3] * .6
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b *= (1 - .55 * np.clip(np.hypot((xx - W / 2) / W, (yy - 1250) / H) * 1.6 - .2, 0, 1) ** 1.5)[..., None]; b *= .55
    TILE = (np.array([.80, .62, .42], np.float32), np.array([.62, .44, .28], np.float32)); gap = .17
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
SPR = {}
def spr(l, r):
    k = (l, int(round(r)))
    if k not in SPR: SPR[k] = T.sprite(col(l), max(3, k[1]))
    return SPR[k]
GL = T.glow(30)
RB = .24   # ボールの半径（タイル1枚＝1）

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); ci = chord_at(t)
    st = []
    for k, (x, z, r) in enumerate(CELLS):
        l = LV[k]; y = yh(l, t)
        last = [e[0] for e in EV if e[1] == l and e[0] <= t + 1e-9]; e_ = t - last[-1] if last else 9.0
        st.append((z, x, y, l, e_))
    # 影（床の上、高いほど小さく薄く）と、着地したタイルのやわらかい光
    sh = np.zeros((H, W), np.float32)
    for z, x, y, l, e_ in st:
        sx, sy, zc = proj(x, 0, z); s = FOC * RB / zc * (1.05 - .25 * min(1, y / HMAX)); al = .55 * (1 - .6 * min(1, y / HMAX))
        cv2.ellipse(sh, (int(sx), int(sy)), (max(1, int(s)), max(1, int(s * .42))), 0, 0, 360, al, -1, cv2.LINE_AA)
    buf *= (1 - cv2.GaussianBlur(sh, (0, 0), 3))[..., None]
    for z, x, y, l, e_ in st:
        if e_ < .5: sx, sy, zc = proj(x, 0, z); T.add_glow(buf, GL, sx, sy, col(l), .30 * math.exp(-e_ / .14))
    # ボール（奥から手前へ）
    for z, x, y, l, e_ in sorted(st, key=lambda s_: -s_[0]):
        sx, sy, zc = proj(x, y + RB, z); r = FOC * RB / zc
        sp = spr(l, r)
        if e_ < .2:   # 着地で少しつぶれる
            kq = 1 - .16 * math.exp(-e_ / .045); h_, w_ = sp.shape[:2]; sp = cv2.resize(sp, (max(2, int(w_ / math.sqrt(kq))), max(2, int(h_ * kq))), interpolation=cv2.INTER_LINEAR); sy += r * (1 - kq)
        T.blit(buf, sp, sx, sy)
    nland = int(np.searchsorted(TE, t, "right"))
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("36個のボールを、カノン進行で", "36 balls, Pachelbel's Canon chords"), 64, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 250), T.tr("18秒後、全部そろう？", "Do they ALL line up at 18 s?"), 64, 980, INK)
        d.text((W / 2, 340), T.tr(f"鳴った音 {nland}", f"Notes played {nland}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        cap = None; tc = t - INTRO
        if 8.7 <= tc < 10.4: cap = T.tr("半分の輪が、そろった", "Half the rings line up")
        if tc >= CYC - .15: cap = T.tr("18秒後、全部そろった", "18 seconds later, all together again")
        if cap:
            a0 = (INTRO + 8.7) if tc < 12 else (INTRO + CYC - .15); a = int(255 * min(1, (t - a0) / .25))
            T.fit_text(d, (W / 2, 1650), cap, 54, 980, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), T.tr("真ん中から 8回、9回 … 角は 13回。18秒でちょうど整数回はねる", "Center 8 bounces, then 9 … corners 13, in exactly 18 s"), 32, 980, (190, 178, 160, 255), bold=False)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    for (t, l) in EV:
        m = tones(chord_at(t))[l]; a.note(t, m, vel=.62 + .25 * (1 - l / NL), pan=.5, mat=MATS3[l % 3])
    under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON], CHL, DUR + .5, .035)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[: int(T.SR * DUR)]
    return a.write(path, room=(.14, 1.1), under=under)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_ripplefloor", exist_ok=True)
    print("長さ", round(DUR, 2), "着地", len(EV), "輪ごとの数", [LV.count(l) for l in range(NL)])
    if cmd == "stills": print(T.stills(NF, make_frame, "build_ripplefloor/s", at=(.03, (INTRO + 2.2) / DUR, (INTRO + 5.3) / DUR, (INTRO + 9.0) / DUR, (INTRO + 13.7) / DUR, (INTRO + CYC + .1) / DUR))); sys.exit()
    out = f"output/ripplefloor1_{T.LANG}.mp4"; audio("build_ripplefloor/a.wav"); T.encode(NF, make_frame, "build_ripplefloor/a.wav", out); print(out)
