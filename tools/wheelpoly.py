# wheelpoly.py — でこぼこに当たるたびに角が1つ削れる三角形。いつ車輪になる？（縦のショート・ループ）
#   持ち主 12/1：CL_Animationz「When Does a Triangle Become a Wheel?」の録画 →「このループも素晴らしい」
#     →（2回め）「poly1は車輪が三角を押すところから始めてループさせてカノンで」
#   まねたのは仕組みと見せ方（厚みのある金色の多角形、坂、辺の数と1秒あたりの回数、440 回でラの音、∞ で完全な車輪、ループ）。色・音・数字は自前
#   事実：1秒に 440 回の打音は、440Hz＝ラ（A4）の音として聞こえる。角を1つ削ると辺は1つ増える
#   最後のフレーム（NF 番目）＝最初のフレーム（0 番目）。持ち主 12/1「最初のフレームと最後のフレームが同じになる」
#   ループ：坂に止まっている三角形を、転がってきた完全な車輪が押す → 三角形が転がり出す（最初）… 三角形が車輪になり、次に止まっている三角形を押す（最後＝最初）
#   音：カノン（D A Bm F#m G D G A）。長さをカノンの4周ぴったりにして、音もつながるループにする。打音は小さく下に（1秒に 440 回で「ラ」＝カノンの和音の音）
#   python3 tools/wheelpoly.py stills ／ all（LANG_OUT=en で英語）→ output/wheelpoly1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
N0, NCAP = 3, 1000
R = 230.0; ALPHA = math.radians(21); U = np.array([math.cos(ALPHA), math.sin(ALPHA)]); NRM = np.array([math.sin(ALPHA), -math.cos(ALPHA)])
C0 = np.array([W * .56, 1010.0]); LFIX = C0 - NRM * R * math.cos(math.pi / 3)   # 坂の線（止まっている三角形の辺が乗る線）。画面に固定
DEPTH = np.array([15.0, 21.0]); ADOWN = math.atan2(-NRM[1], -NRM[0])
def freq(t): return .25 * (1 - math.exp(-t / .35)) + .012 * t   # 1秒に何回転（押されて、すっと回り出す）
def edge(n): return 2 * R * math.sin(math.pi / n)
def poly(n, th): a = th + np.arange(n) * 2 * math.pi / n; return np.stack([R * np.cos(a), R * np.sin(a)], 1)
def hgt(n, phi): return R * math.cos(phi) if n < 2000 else R

def simulate(tend):
    dt = 1 / (FPS * 8); n = N0; phi = -math.pi / n; s = 0.0; ev = []; chips = []; fr = []; t = 0.0; k = 0; tcap = None
    while t <= tend + 1e-9:
        f = freq(t) if tcap is None else freq(tcap); phi += 2 * math.pi * f * dt
        s += n * f * edge(n) * dt if n < 2000 else 2 * math.pi * R * f * dt
        if phi >= math.pi / n:
            if tcap is None:
                ev.append((t, n)); chips.append((t, n))
                if n < NCAP: n += 1
                else: tcap = t; n = 10 ** 6
            phi = -math.pi / n if n < 2000 else phi - 2 * math.pi / 64
        if k % 8 == 0: fr.append((t, n, phi, s))
        t += dt; k += 1
    return fr, ev, chips, tcap
_fr, _ev, _ch, TCAP = simulate(40.0)
VW = 2 * math.pi * R * freq(TCAP)
# 車輪が止まっている三角形に触れるときの、中心どうしの距離（坂に沿って）
def _touch():
    tri = poly(3, ADOWN - math.pi / 3) + (LFIX + NRM * hgt(3, -math.pi / 3))
    for d in np.arange(2 * R, 0, -.5):
        cw = LFIX + NRM * R - U * d + U * ((LFIX + NRM * hgt(3, -math.pi / 3)) - LFIX) @ U
        a, b = tri, np.roll(tri, -1, 0); ab = b - a; u = np.clip(((cw - a) * ab).sum(1) / (ab * ab).sum(1), 0, 1); q = a + u[:, None] * ab
        if np.min(np.linalg.norm(cw - q, axis=1)) <= R: return d
    return R
DT = _touch()
# 長さ：車輪になってから 4 秒ほど転がり、次の三角形を押す。押す瞬間に坂の目地が最初と同じ位置になり、長さがカノン4周（32拍）になるように
GAP = 140.0
def _sw(t): i = min(len(_fr) - 1, int(round(t * FPS))); return _fr[i][3]
DUR = TCAP + 4.0
while True:
    stri = _sw(DUR) + DT   # 次の三角形の位置（坂に沿って、最初の三角形からの距離）
    if abs(((stri + GAP / 2) % GAP) - GAP / 2) < 2.0: break
    DUR += 1 / FPS
NF = int(round(DUR * FPS)); STRI = _sw(DUR) + DT
BEAT = DUR / 32
FR, EV, CHIPS = _fr[:NF + 1], [e for e in _ev if e[0] < DUR], [c for c in _ch if c[0] < DUR]
TB = TCAP + .8   # ここからカメラが、次の三角形の方へ寄っていく
def cam(t):
    sw = _sw(t)
    if t < TB: return sw
    e = T.sstep(TB, DUR, t); return sw + DT * e   # 車輪は画面の左へ少しずつ寄り、最後に次の三角形に触れる
def frame_at(t): i = min(len(FR) - 1, max(0, int(round(t * FPS)))); return FR[i]
# 最初の車輪：押したあと、すっと止まる（押す前の速さ＝最後の車輪の速さ）
def wheel0(t):
    T0 = .22; e = min(t, T0); return -DT + VW * (e - e * e / (2 * T0)), 2 * math.pi * freq(TCAP) * (e - e * e / (2 * T0))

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
_rr = np.random.default_rng(9)
CHP = [(t, _rr.uniform(-.6, .6), _rr.uniform(.6, 1.4), _rr.uniform(-9, 9)) for t, n in CHIPS if n < 100 or n % 10 == 0]   # 回数が多いときは、かけらを間引く
def scr(off): return off   # 坂に沿った画面の位置（C0 の三角形が 0）

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); cm = cam(t)
    draw_slope(buf, cm)
    t_, n, phi, s = frame_at(t)
    # 最初の車輪（押したあと止まる）
    w0, r0 = wheel0(t); c = center_on_line(10 ** 6, 0, w0 - cm)
    if c[0] > -R * 1.5: draw_poly(buf, 10 ** 6, ADOWN + r0, c)
    # 次の三角形（止まっている）
    c3 = center_on_line(3, -math.pi / 3, STRI - cm)
    if c3[0] < W + R * 1.5: draw_poly(buf, 3, ADOWN - math.pi / 3, c3)
    # 主役（三角形 → 車輪）
    c = center_on_line(n, phi if n < 2000 else 0, s - cm); th = ADOWN + phi
    draw_poly(buf, n, th, c)
    for (tc, vx, vy, rot) in CHP:   # 削れた角のかけら
        e = t - tc
        if 0 <= e < 1.3:
            cn = LFIX + U * (frame_at(tc)[3] - cm) + NRM * 6; p = cn + U * (-160 * e * vy) + np.array([vx * 120 * e, -260 * vy * e + 700 * e * e])
            a = rot * e; tri = np.array([[math.cos(a + k * 2.1) * 9, math.sin(a + k * 2.1) * 9] for k in range(3)]) + p
            cv2.fillConvexPoly(buf, (tri * 16).round().astype(np.int32), tuple(float(x) * (1 - e / 1.3) + .05 for x in GOLD), cv2.LINE_AA, 4)
    rt = len([1 for tt, _ in EV if t - 1.0 < tt <= t]) if t < TCAP else 0
    def draw(d):
        T.fit_text(d, (W / 2, 120), T.tr("でこぼこに当たるたびに、角が1つ削れる", "Every bump cuts off one corner"), 38, 960, (214, 222, 222, 255), bold=False)
        T.fit_text(d, (W / 2, 200), T.tr("三角形はいつ、車輪になる？", "When does a triangle become a wheel?"), 64, 960, (246, 244, 238, 255))
        last = t >= DUR - .6   # 最後の 0.6 秒：最初のフレームと同じ文字に（次の三角形の「3 辺」）
        lab = "3" if last else ("∞" if t >= TCAP else f"{n}")
        d.text((W / 2 - 10, 300), lab, font=T.fnt(84), fill=(236, 196, 110, 255), anchor="rm")
        d.text((W / 2 + 6, 312), T.tr("辺", "sides"), font=T.fnt(40), fill=(236, 196, 110, 255), anchor="lm")
        if rt >= 1 and t < TCAP: T.fit_text(d, (W / 2, 420), T.tr(f"1秒に {rt} 回", f"{rt} bumps per second"), 50, 960, (240, 240, 236, 255))
        if t < TCAP and rt >= 440: T.fit_text(d, (W / 2, 496), T.tr("1秒に440回＝ラの音", "440 per second = the note A"), 42, 960, (236, 196, 110, 255))
        elif t >= TCAP and not last: T.fit_text(d, (W / 2, 420), T.tr("でこぼこの高さゼロ＝完全な車輪", "Zero bump height: a perfect wheel"), 46, 960, (236, 196, 110, 255))
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi % NF)   # NF 番目（最後）の粒＝0 番目の粒

def click():
    n = int(SR * .05); tt = np.arange(n) / SR; rng = np.random.default_rng(1)
    x = (np.sin(2 * np.pi * 1500 * tt) * .5 + np.sin(2 * np.pi * 2350 * tt) * .25) * np.exp(-tt / .006) + np.convolve(rng.normal(0, .3, n), np.ones(6) / 6, 'same') * np.exp(-tt / .0015)
    return (x * np.minimum(1, tt / .0004)).astype(np.float32)
L1 = [78, 76, 74, 73, 71, 69, 71, 73]; L2 = [74, 73, 71, 69, 67, 66, 67, 64]
def audio(path):
    """カノン4周＋打音。3回続けて作って、まん中の1回を使う（頭と終わりの響きがつながる）"""
    N1 = int(round(SR * DUR)); N_ = 3 * N1; st = np.zeros((N_, 2), np.float32); ck = click(); tl = np.array([e[0] for e in EV])
    def put(x, t, g, pan=.5):
        i = int(t * SR); k = min(len(x), N_ - i)
        if 0 <= i and k > 0: st[i:i + k, 0] += x[:k] * g * math.cos(pan * math.pi / 2); st[i:i + k, 1] += x[:k] * g * math.sin(pan * math.pi / 2)
    for rep in range(3):
        o = rep * DUR
        for b in range(32):   # 低音（1拍ずつ）と旋律（2周目から）
            t = o + b * BEAT; c = b % 8; cyc = b // 8
            put(K.note(K.CANON[c][0] + 12, .9), t, .7); put(K.note(K.CANON[c][0], .9), t, .25)
            if cyc >= 1: put(K.bell((L1 if cyc % 2 == 1 else L2)[c], .9), t, .42, .35)
            if cyc >= 2: put(K.bell((L1 if cyc == 3 else L2)[c] - 12 + 12, .9), t + BEAT / 2, .22, .65)
        for t, n in EV:
            r = np.sum((tl > t - 1) & (tl <= t)); put(ck, o + t, .3 * min(1.0, (12 / max(1.0, r)) ** .5))
        tt = np.arange(int(SR * 2.5)) / SR; put((np.sin(2 * np.pi * 440 * tt) * np.exp(-tt / .8) * .18).astype(np.float32), o + TCAP, 1.0)
        put(ck, o + DUR - 1e-3, .5)   # 押す音
    st = K.room(st, send=.18, rt=1.5)[N1:2 * N1]
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    with wave.open(path, "wb") as w_: w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_wheelpoly", exist_ok=True)
    print("長さ", round(DUR, 2), "∞ になる時刻", round(TCAP, 2), "触れる距離", round(DT, 1), "1拍", round(BEAT, 3), "当たった回数", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_wheelpoly/s", at=(0.0, .05, .4, .75, .95, (NF - 1) / NF))); sys.exit()
    out = f"output/wheelpoly1_{T.LANG}.mp4"; audio("build_wheelpoly/a.wav"); T.encode(NF + 1, make_frame, "build_wheelpoly/a.wav", out); print(out)
