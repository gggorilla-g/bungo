# chordfocus3.py —（はっきりした楕円。持ち主「楕円にしたら」） 楕円の焦点から出た光の玉が、もう一方の焦点に集まる（持ち主 12/23「一周回ってこれのアレンジいいかも。球同士を紐で繋げたりとか」）
#   元ネタの型：@spheresoothe「Do they all meet at one point?」（楕円の中の玉が1点に集まる）
#   きまり：
#     ・楕円の下の焦点から16個の玉を同じ速さで同時に放つ。壁では鏡のように反射する → どの玉も同じ道のり（長い直径1本ぶん）で上の焦点に着く
#     ・速さは「焦点から焦点まで＝和音1つ（2.25秒）」。集まるたびに和音が1つ進む（18秒で8回）
#     ・となりの玉どうしを紐で輪につなぐ。輪は広がり、壁で折れ、1点に縮む
#     ・音：壁に当たった玉が、その時の和音の音を鳴らす（当たる時刻は玉ごとに違う）。焦点に集まった時は和音の根音
#   2版め（持ち主「球光すぎ あと枠の造形回すとどうなんの」）：光を弱く。枠と玉をまるごと18秒で1周回す（枠だけ回すと反射の向きが変わり1点に集まらなくなる）
#   4版め（持ち主「なんかさみしいよね」）：時間を逆向きに。長い軸にほぼ重なった16個から始まり、集まるたびに輪が開く。18秒後の集合のあとがいちばん広い
#   キャプションは共通ルール。英語のあしらいつき
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import enaccent as EA
W, H, FPS = T.W, T.H, T.FPS
N, CYC, INTRO, OUTRO = 16, 18.0, .9, 2.8; CHL = CYC / 8; DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
A, B = 520.0, 437.0; C = math.sqrt(A * A - B * B); CX, CY = W / 2, 1010.0; V = 2 * A / CHL; RB = 13
F = [np.array([0.0, C]), np.array([0.0, -C])]                          # 焦点（下・上）。画面の座標（下が＋）
def hit(p, d):
    """p から向き d へ進んで楕円の壁に当たる点"""
    a_ = (d[0] / B) ** 2 + (d[1] / A) ** 2; b_ = 2 * (p[0] * d[0] / B ** 2 + p[1] * d[1] / A ** 2); c_ = (p[0] / B) ** 2 + (p[1] / A) ** 2 - 1
    s = (-b_ + math.sqrt(b_ * b_ - 4 * a_ * c_)) / (2 * a_); return p + d * s
def run(d, t0):
    t = t0; f = 0; pts = [(t, F[0].copy(), 0)]
    while t < t0 + CYC + 6:
        P = hit(F[f], d); t1 = t + np.hypot(*(P - F[f])) / V; f2 = 1 - f; t2 = t1 + np.hypot(*(F[f2] - P)) / V
        pts += [(t1, P, 1), (t2, F[f2].copy(), 0)]; d = (F[f2] - P) / np.hypot(*(F[f2] - P)); f = f2; t = t2
    return pts
PATH = []; TEND = INTRO + CYC                                            # 玉ごとの（時刻, 点, 種類）。種類 0＝焦点 1＝壁
for i in range(N):
    ang = 2 * math.pi * (i + .5) / N; d = np.array([math.sin(ang), -math.cos(ang)])
    back = [(TEND - (t - INTRO), p, k) for (t, p, k) in run(d, INTRO) if t - INTRO <= CYC + 1e-6][::-1]   # 逆向きに再生（18秒後に、向きが等間隔で下の焦点に集まる）
    PATH.append(back + run(-d, TEND)[1:])                                  # そのあとはそのまま進む
assert all(abs(p[0][0] - INTRO) < 1e-6 and abs(p[2][0] - INTRO - CHL) < 1e-6 for p in PATH)
def pos(i, t):
    pts = PATH[i]
    if t <= pts[0][0]: return pts[0][1], 0
    for k in range(len(pts) - 1):
        if t < pts[k + 1][0]: u = (t - pts[k][0]) / (pts[k + 1][0] - pts[k][0]); return pts[k][1] + (pts[k + 1][1] - pts[k][1]) * u, k
    return pts[-1][1], len(pts) - 2
def col(i):
    u = min(i, N - 1 - i) / (N / 2 - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO else 0
BG0 = T.background(center=(CX, CY)); GLS = T.glow(16); GLB = T.glow(40); GLF = T.glow(90)
def rot(p, th): c, s_ = math.cos(th), math.sin(th); return np.array([p[0] * c - p[1] * s_, p[0] * s_ + p[1] * c])
def bg_at(th):
    el = np.zeros((H, W), np.uint8); cv2.ellipse(el, (int(CX * 16), int(CY * 16)), (int(B * 16), int(A * 16)), math.degrees(th), 0, 360, 255, 3, cv2.LINE_AA, 4)
    for q in range(48):                                                  # 枠の目盛り（回っているのが見える）
        a_ = 2 * math.pi * q / 48; p0 = rot(np.array([B * math.cos(a_), A * math.sin(a_)]), th); L = 1.035 if q % 4 else 1.07
        cv2.line(el, (int((CX + p0[0]) * 16), int((CY + p0[1]) * 16)), (int((CX + p0[0] * L) * 16), int((CY + p0[1] * L) * 16)), 255 if q % 12 == 0 else 150, 2, cv2.LINE_AA, 4)
    elf = el.astype(np.float32) / 255; return BG0 * (1 - elf[..., None] * .85) + np.array([.95, .80, .55], np.float32) * (elf * .85)[..., None]
NAMES = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]; LCOL = np.array([1.0, .93, .80], np.float32)
def make_frame(fi):
    t = fi / FPS; tc = t - INTRO; th = 2 * math.pi * tc / CYC; buf = bg_at(th).astype(np.float32); S = [(rot(p, th), k) for p, k in (pos(i, t) for i in range(N))]
    lay = np.zeros((H, W, 3), np.uint8); lm = np.zeros((H, W), np.uint8)                        # 通った道（いまの区間と1つ前）
    for i in range(N):
        p, k = S[i]; pts = PATH[i]; q = [rot(pts[max(0, k - 1)][1], th), rot(pts[k][1], th), p] if k > 0 else [rot(pts[0][1], th), p]
        arr = np.array([[(CX + x) * 16, (CY + y) * 16] for x, y in q]).round().astype(np.int32)
        cv2.polylines(lay, [arr], False, col(i), 1, cv2.LINE_AA, 4); cv2.polylines(lm, [arr], False, 255, 1, cv2.LINE_AA, 4)
    l_ = (lm.astype(np.float32) / 255 * .30)[..., None]; buf[:] = buf * (1 - l_) + lay.astype(np.float32) / 255 * l_
    if tc >= 0:                                                                                 # 焦点に集まった瞬間の光
        e_ = tc % CHL; m = int(tc // CHL); f = rot(F[m % 2], th)
        if e_ < .7: T.add_glow(buf, GLF, CX + f[0], CY + f[1], (255, 240, 210), .5 * math.exp(-e_ / .16))
    for f in (rot(f, th) for f in F): cv2.circle(buf, (int((CX + f[0]) * 16), int((CY + f[1]) * 16)), 5 * 16, (.75, .66, .5), 1, cv2.LINE_AA, 4)
    ring = np.array([[(CX + S[i][0][0]) * 16, (CY + S[i][0][1]) * 16] for i in range(N)]).round().astype(np.int32)   # 紐
    lm = np.zeros((H, W), np.uint8); cv2.polylines(lm, [ring], True, 255, 2, cv2.LINE_AA, 4); l_ = (lm.astype(np.float32) / 255 * .8)[..., None]; buf[:] = buf * (1 - l_) + LCOL * l_
    for i in range(N):
        (x, y), k = S[i]; x += CX; y += CY; c_ = col(i); e_ = t - PATH[i][k][0]
        T.add_glow(buf, GLB, x, y, c_, .06 + (.35 * math.exp(-e_ / .12) if PATH[i][k][2] == 1 else 0)); T.add_glow(buf, GLS, x, y, c_, .28)
        cv2.circle(buf, (int(x * 16), int(y * 16)), RB * 16, tuple(v / 255 for v in c_), -1, cv2.LINE_AA, 4)
        cv2.circle(buf, (int((x - 2.5) * 16), int((y - 2.5) * 16)), int(RB * .38 * 16), (1, .97, .9), -1, cv2.LINE_AA, 4)
    nm = max(0, int((tc + 1e-6) // CHL)) if tc >= 0 else 0; ci = chord_at(t)
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("1点に重なった16個の光の玉", "16 balls start as one point"), 64, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("集まるたびに輪は大きく開く？", "Does the ring open wider every time they meet?"), 60, 980, INK)
        d.text((W / 2, 344), T.tr(f"集まった回数 {nm}", f"Meetings {nm}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        if tc >= 0: d.text((W / 2, 1648), T.tr(f"いまの和音  {NAMES[ci]}", f"Now: {NAMES[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        T.fit_text(d, (W / 2, 1790), T.tr("楕円の焦点から出た玉は必ずもう一方の焦点を通る", "A ball from one focus always passes the other focus"), 36, 980, (200, 190, 176, 255), bold=False)
        if T.LANG == "ja":
            e_ = tc % CHL if tc >= CHL else None
            EA.draw(d, W, "PACHELBEL  CANON  IN  D", "DOES THE RING OPEN WIDER?", f"16 BALLS  /  MEETINGS  {nm:02d}  /  18 SEC", prog=min(1, nm / 8), chord_pulse=math.exp(-((tc % CHL) if tc >= 0 else 9) / .35), jolt=e_ if e_ is not None and e_ < .4 else None, ymid=420, ybot=1716)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)
K.MATERIALS["glassdry"] = dict(K.MATERIALS["glass"], taumax=.32, L=1.1, tc=.07)
def audio(path):
    a = T.Audio(DUR, mat="glassdry", max_same=8, window=.012)
    for i in range(N):
        j = min(i, N - 1 - i)
        for (t, p, kind) in PATH[i]:
            if kind == 1 and t < DUR - .2: tn = K.canon_tones(chord_at(t), 57, 96); a.note(t, tn[j % len(tn)], vel=.55, pan=.5 + .4 * rot(p, 2 * math.pi * (t - INTRO) / CYC)[0] / A)
    m = 1
    while INTRO + m * CHL < DUR - .2:                                    # 焦点に集まった時：和音の根音
        t = INTRO + m * CHL; r_ = K.CANON[chord_at(t)][0]; a.note(t, r_ + 12, vel=.95, pan=.5); a.note(t, r_ + 24, vel=.6, pan=.5); m += 1
    under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON], CHL, DUR + .5, .02)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[: int(T.SR * DUR)]
    return a.write(path, room=(.06, .5), under=under)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordfocus4"; os.makedirs(BD, exist_ok=True)
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=tuple((INTRO + x) / DUR for x in (.5, 1.3, 2.2, 3.4, 8.0, 15.0)))); sys.exit()
    out = f"output/chordfocus4_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
