# wheelpoly.py — でこぼこに当たるたびに角が1つ削れる三角形。いつ車輪になる？（縦のショート・ループ）
#   持ち主 12/1：CL_Animationz「When Does a Triangle Become a Wheel?」（金色の三角形が坂を転がり、当たるたびに角が1つ削れて辺が1つ増える。
#     1秒に 440 回＝ラの音、最後は辺が ∞ の完全な車輪 → 転がって出ていき、次の三角形が入ってきて最初に戻るループ）の録画 →「このループも素晴らしい」
#   まねたのは仕組みと見せ方（厚みのある金色の多角形、坂、辺の数と1秒あたりの回数、440 回でラの音、∞ で完全な車輪、ループ）。色・音・数字は自前
#   事実：1秒に 440 回の打音は、440Hz＝ラ（A4）の音として聞こえる。角を1つ削ると辺は1つ増える
#   ループ：最後に車輪が出ていき、最初と同じ向き・同じ位置の三角形が入ってくる（最後の絵＝最初の絵）
#   python3 tools/wheelpoly.py stills ／ all（LANG_OUT=en で英語）→ output/wheelpoly1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
N0, NCAP = 3, 1000
R = 230.0; ALPHA = math.radians(21); U = np.array([math.cos(ALPHA), math.sin(ALPHA)]); NRM = np.array([math.sin(ALPHA), -math.cos(ALPHA)])
C0 = np.array([W * .5, 1010.0]); LFIX = C0 - NRM * R * math.cos(math.pi / 3)   # 坂の線（最初の三角形の辺が乗る線）。画面に固定
DEPTH = np.array([15.0, 21.0]); ADOWN = math.atan2(-NRM[1], -NRM[0])
def freq(t): return .25 + .012 * t                  # 1秒に何回転
def edge(n): return 2 * R * math.sin(math.pi / n)
def poly(n, th): a = th + np.arange(n) * 2 * math.pi / n; return np.stack([R * np.cos(a), R * np.sin(a)], 1)
def hgt(n, phi):   # 角が坂に着いているとき（真下からのずれ phi）の、中心の高さ
    return R * math.cos(phi) if n < 2000 else R

# ---------- 転がり：A（削れていく）→ B（完全な車輪）→ C（出ていく・次の三角形が入る） ----------
def simulate():
    dt = 1 / (FPS * 8); n = N0; phi = -math.pi / n; s = 0.0; ev = []; chips = []; fr = []; t = 0.0; k = 0; tcap = None
    while True:
        f = freq(t) if tcap is None else freq(tcap); phi += 2 * math.pi * f * dt
        s += n * f * edge(n) * dt if n < 2000 else 2 * math.pi * R * f * dt
        if phi >= math.pi / n:
            if tcap is None:
                ev.append((t, n)); chips.append((t, n))
                if n < NCAP: n += 1
                else: tcap = t; n = 10 ** 6   # ∞（完全な車輪）
            phi = -math.pi / n if n < 2000 else phi - 2 * math.pi / 64
        if k % 8 == 0: fr.append((t, n, phi, s))
        t += dt; k += 1
        if tcap is not None and t > tcap + 4.0: break
    return fr, ev, chips, tcap
FR, EV, CHIPS, TCAP = simulate()
TB = TCAP + 4.0; VW = 2 * math.pi * R * freq(TCAP)   # B の終わり、車輪の速さ（px／秒）
# C：カメラ（坂の流れ）を止める。止まった所で、坂の目地が最初と同じ位置になるように、止まるまでの長さを決める
S_B = FR[-1][3]; GAP = 140.0
_need = (-S_B) % GAP
while _need < VW * .55 / 2: _need += GAP
TD = 2 * _need / VW                                  # 止まるまでの時間（等しく遅くなる）
TENTER = 3.4                                         # 次の三角形が入ってくる時間
DUR = TB + TD + 1.6 + TENTER * 0 + 1.4; DUR = max(DUR, TB + TENTER + .2); NF = int(round(DUR * FPS))
F0 = freq(0.0); VTRI = 3 * F0 * edge(3)              # 入ってくる三角形の速さ（最初と同じ）
def cam_s(t):
    if t < TB: return frame_at(t)[3]
    e = min(t - TB, TD); return S_B + VW * e - VW * e * e / (2 * TD)
def frame_at(t):
    i = min(len(FR) - 1, max(0, int(round(t * FPS)))); return FR[i]

# ---------- 絵 ----------
BG = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG += (np.array([.05, .08, .08], np.float32) + (np.exp(-((xx - W / 2) ** 2 + (yy - 820) ** 2) / (2 * 620 ** 2)) * .14)[..., None] * np.array([.42, .6, .58], np.float32))
TS = 640; _r = np.hypot(*np.mgrid[-TS / 2:TS / 2, -TS / 2:TS / 2]).astype(np.float32); _rng = np.random.default_rng(2)
TEX = (.9 + .012 * np.sin(_r / 2.3) + .01 * np.sin(_r / 9.0 + 1) - .07 * (np.abs(_r - 96) < 2) - .06 * (np.abs(_r - 152) < 1.6) - .05 * (np.abs(_r - 42) < 1.6)
       + cv2.GaussianBlur(_rng.normal(0, .025, (TS, TS)).astype(np.float32), (0, 0), 1.2))
GOLD = np.array([.86, .68, .38], np.float32); GOLD_S = np.array([.55, .40, .18], np.float32)

def draw_slope(buf, soff):
    p0, p1 = LFIX - U * 1600, LFIX + U * 1600; dn = -NRM * 330
    cv2.fillConvexPoly(buf, (np.array([p0, p1, p1 + dn, p0 + dn], np.float32) * 16).round().astype(np.int32), (.84, .87, .88), cv2.LINE_AA, 4)
    cv2.fillConvexPoly(buf, (np.array([p0 + dn, p1 + dn, p1 + dn + (0, 120), p0 + dn + (0, 120)], np.float32) * 16).round().astype(np.int32), (.62, .66, .68), cv2.LINE_AA, 4)
    for k in range(-30, 31):
        q = LFIX + U * (k * GAP - (soff % GAP)); cv2.line(buf, (int(q[0] * 16), int(q[1] * 16)), (int((q + dn * .985)[0] * 16), int((q + dn * .985)[1] * 16)), (.76, .79, .80), 2, cv2.LINE_AA, 4)
    cv2.line(buf, (int(p0[0] * 16), int(p0[1] * 16)), (int(p1[0] * 16), int(p1[1] * 16)), (.97, .98, .98), 4, cv2.LINE_AA, 4)
def draw_poly(buf, n, th, c):
    base = c - NRM * (np.min(poly(min(n, 720), th) @ NRM) * -1)
    sh = np.zeros((H, W), np.float32); cv2.ellipse(sh, (int(base[0] + 30), int(base[1] + 6)), (int(R * .8), 26), math.degrees(ALPHA), 0, 360, 1, -1, cv2.LINE_AA)
    buf *= (1 - .35 * cv2.GaussianBlur(sh, (0, 0), 18))[..., None]
    v = poly(min(n, 720), th) + c
    for k in range(12, 0, -1):
        cv2.fillPoly(buf, [((v + DEPTH * k / 12) * 16).round().astype(np.int32)], tuple(float(x) for x in GOLD_S * (.75 + .25 * (1 - k / 12))), cv2.LINE_AA, 4)
    for a, b in zip(v, np.roll(v, -1, 0)):
        e = b - a; nn = np.array([e[1], -e[0]]) / (np.linalg.norm(e) + 1e-9); lit = max(0, nn @ np.array([.6, .8]))
        if lit > .05: cv2.fillConvexPoly(buf, (np.array([a, b, b + DEPTH, a + DEPTH], np.float32) * 16).round().astype(np.int32), tuple(float(x) for x in GOLD_S * (1 + .9 * lit)), cv2.LINE_AA, 4)
    M = cv2.getRotationMatrix2D((TS / 2, TS / 2), -math.degrees(th), 1.0); M[:, 2] += (c[0] - TS / 2, c[1] - TS / 2)
    tex = cv2.warpAffine(TEX, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    mk = np.zeros((H, W), np.float32); cv2.fillPoly(mk, [(v * 16).round().astype(np.int32)], 1.0, cv2.LINE_AA, 4)
    shade = .92 + .16 * np.clip(((c[1] - yy) * .6 + (c[0] - xx) * .4) / R, -1, 1)
    buf[:] = buf * (1 - mk[..., None]) + (GOLD[None, None, :] * (tex * shade)[..., None]) * mk[..., None]
    if n < 200:
        for a, b in zip(v, np.roll(v, -1, 0)):
            e = b - a; nn = np.array([-e[1], e[0]]) / (np.linalg.norm(e) + 1e-9); lit = max(0, nn @ np.array([-.6, -.8]))
            if lit > .2: cv2.line(buf, (int(a[0] * 16), int(a[1] * 16)), (int(b[0] * 16), int(b[1] * 16)), tuple(float(x) for x in np.minimum(1, GOLD * (1.05 + .3 * lit))), 3, cv2.LINE_AA, 4)
def center_on_line(n, phi, off):   # 坂の線から、角が着いた多角形の中心
    return LFIX + U * off + NRM * hgt(n, phi)
def tri_pose(tau):   # 入ってくる三角形（tau ≤ 0 は「最初の時刻から何秒前」）
    phi = -math.pi / 3 + 2 * math.pi * F0 * tau; w = 2 * math.pi / 3; phw = ((phi + math.pi / 3) % w) - math.pi / 3
    off = VTRI * tau + (C0 - center_on_line(3, -math.pi / 3, 0)) @ U; return phw, off
_rr = np.random.default_rng(9)
CHP = [(t, _rr.uniform(-.6, .6), _rr.uniform(.6, 1.4), _rr.uniform(-9, 9)) for t, n in CHIPS if n < 100 or n % 10 == 0]   # 回数が多いときは、かけらを間引く

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); sc = cam_s(t)
    draw_slope(buf, sc)
    t_, n, phi, s = frame_at(min(t, TB))
    if t < TB: c = center_on_line(n, phi, (C0 - center_on_line(3, -math.pi / 3, 0)) @ U); th = ADOWN + phi
    else:
        sw = S_B + VW * (t - TB); off = (C0 - center_on_line(3, -math.pi / 3, 0)) @ U + (sw - sc)
        c = center_on_line(n, 0, off); th = ADOWN + phi + 2 * math.pi * freq(TCAP) * (t - TB)
    if -R * 1.5 < c[0] < W + R * 1.5: draw_poly(buf, n, th, c)
    tau = t - DUR
    if tau > -TENTER:   # 次の三角形
        ph3, off3 = tri_pose(tau); c3 = center_on_line(3, ph3, off3); draw_poly(buf, 3, ADOWN + ph3, c3)
    # 削れた角のかけら
    for (tc, vx, vy, rot) in CHP:
        e = t - tc
        if 0 <= e < 1.3 and t < TB:
            cn = C0 - NRM * R * .5; p = cn + U * (-160 * e * vy) + np.array([vx * 120 * e, -260 * vy * e + 700 * e * e])
            a = rot * e; tri = np.array([[math.cos(a + k * 2.1) * 9, math.sin(a + k * 2.1) * 9] for k in range(3)]) + p
            cv2.fillConvexPoly(buf, (tri * 16).round().astype(np.int32), tuple(float(x) * (1 - e / 1.3) + .05 for x in GOLD), cv2.LINE_AA, 4)
    rt = len([1 for tt, _ in EV if t - 1.0 < tt <= t]) if t < TCAP else 0
    show_n = n if t < TCAP else None
    if tau > -1.8: show_n = 3; rt = -1
    def draw(d):
        T.fit_text(d, (W / 2, 120), T.tr("でこぼこに当たるたびに、角が1つ削れる", "Every bump cuts off one corner"), 38, 960, (214, 222, 222, 255), bold=False)
        T.fit_text(d, (W / 2, 200), T.tr("三角形はいつ、車輪になる？", "When does a triangle become a wheel?"), 64, 960, (246, 244, 238, 255))
        lab = "∞" if show_n is None else f"{show_n}"
        d.text((W / 2 - 10, 300), lab, font=T.fnt(84), fill=(236, 196, 110, 255), anchor="rm")
        d.text((W / 2 + 6, 312), T.tr("辺", "sides"), font=T.fnt(40), fill=(236, 196, 110, 255), anchor="lm")
        if rt >= 1 and t < TCAP: T.fit_text(d, (W / 2, 420), T.tr(f"1秒に {rt} 回", f"{rt} bumps per second"), 50, 960, (240, 240, 236, 255))
        if t < TCAP and rt >= 440: T.fit_text(d, (W / 2, 496), T.tr("1秒に440回＝ラの音", "440 per second = the note A"), 42, 960, (236, 196, 110, 255))
        elif TCAP <= t < DUR - 2.4: T.fit_text(d, (W / 2, 420), T.tr("でこぼこの高さゼロ＝完全な車輪", "Zero bump height: a perfect wheel"), 46, 960, (236, 196, 110, 255))
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)
    return out

def click():
    n = int(SR * .05); tt = np.arange(n) / SR; rng = np.random.default_rng(1)
    x = (np.sin(2 * np.pi * 1500 * tt) * .5 + np.sin(2 * np.pi * 2350 * tt) * .25) * np.exp(-tt / .006) + np.convolve(rng.normal(0, .3, n), np.ones(6) / 6, 'same') * np.exp(-tt / .0015)   # 高い音を控えめに
    return (x * np.minimum(1, tt / .0004)).astype(np.float32)
def audio(path):
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32); ck = click(); tl = np.array([e[0] for e in EV])
    def put(x, t, g):
        i = int(t * SR); k = min(len(x), N_ - i)
        if 0 <= i and k > 0: st[i:i + k] += x[:k, None] * g
    for t, n in EV:
        r = np.sum((tl > t - 1) & (tl <= t)); put(ck, t, .55 * min(1.0, (12 / max(1.0, r)) ** .5))
    # 完全な車輪：音が消えて、ラの余韻だけ
    tt = np.arange(int(SR * 3.0)) / SR; put((np.sin(2 * np.pi * 440 * tt) * np.exp(-tt / .9) * .25).astype(np.float32), TCAP, 1.0)
    # 次の三角形：入ってくる間も角が着くたびに打音（最初の打音とつながるように）
    w = 2 * math.pi / 3
    for j in range(1, 40):
        tau = -j * w / (2 * math.pi * F0)
        if tau < -TENTER: break
        put(ck, DUR + tau, .55)
    st = K.room(st, send=.08, rt=.6)
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    with wave.open(path, "wb") as w_: w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_wheelpoly", exist_ok=True)
    print("長さ", round(DUR, 2), "∞ になる時刻", round(TCAP, 2), "止まるまで", round(TD, 2), "当たった回数", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_wheelpoly/s", at=(0.0, .25, .5, .7, .85, .999))); sys.exit()
    out = f"output/wheelpoly1_{T.LANG}.mp4"; audio("build_wheelpoly/a.wav"); T.encode(NF, make_frame, "build_wheelpoly/a.wav", out); print(out)
