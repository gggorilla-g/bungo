# primearc.py — 素数はランダム？ 弧のふるい → うずまき（縦のショート）
#   持ち主 12/1：Beyond-The-Math「Primes are random... right?」（たての数直線で、数ごとに半円の弧がはねていき、踏まれなかった数が光る。
#     最後に、素数を点にして引いていくとうずまき）の録画 →「これも結構再現して欲しい」「オチはこんな感じのうずまに」
#   まねたのは仕組みと見せ方（黒地、たての数直線と目盛り、細い青白い弧、白い点、最後のうずまき）。曲・字・細部は自前
#   中身（事実）：
#     1) エラトステネスのふるい：素数 p から、p ずつ半円の弧ではねる。弧に踏まれた数は素数ではない（灰色）。踏まれずに残った数が素数（白）
#        弧の先は、数を順に調べる先頭とぴったり同じ速さで進む（p の倍数に着く瞬間＝先頭がその数に着く瞬間）
#     2) 100 まで：素数は 25 個
#     3) 素数 p を、中心から p の距離、角度 p ラジアンの所に置いて引いていくと、うずまきが現れる
#        うずが出るのは、2π（1周）が 44/7 や 710/113 にとても近いから（素数そのものの模様ではない）
#   持ち主 12/1（2回め）「全然ダメ。渦巻きへの繋がりがおかしいし、もっと普通に真似ていい」→ 数直線そのものが中心から巻いていって（0 が中心）、うずまきになる
#   python3 tools/primearc.py stills ／ all（LANG_OUT=en で英語）→ output/primearc1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
from PIL import ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
INTRO = .8; T1 = 25.0; TMV, TCU = 1.6, 5.4; TM = TMV + TCU; T2 = 15.0; DUR = INTRO + T1 + TM + T2 + 1.6; NF = int(DUR * FPS)   # 持ち主 12/1「それぞれ50秒くらいあっていいのでは」
NMAX = 150; RMAX = 42000
def sieve(n):
    s = np.ones(n + 1, bool); s[:2] = False
    for p in range(2, int(n ** .5) + 1):
        if s[p]: s[p * p::p] = False
    return s
ISP = sieve(RMAX); PR = np.flatnonzero(ISP)
def nf(t):   # 先頭（調べ終わった数）。2 → 100 を、はじめゆっくり、だんだん速く
    u = min(1.0, max(0.0, (t - INTRO) / T1)); return 2 * (NMAX / 2) ** u if t >= INTRO else 2.0
X0, YB, YT = W * .27, 1700.0, 300.0
def scale(n_): return (YB - YT) / (n_ * 1.18 + 2.5)
FS = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 40)
ARC = (.62, .78, .86)

def part1(buf, t, al=1.0):
    n_ = nf(t); s = scale(n_)
    def Y(v): return YB - v * s
    lay = np.zeros_like(buf); lab = []
    cv2.line(lay, (int(X0 * 16), int(Y(0) * 16)), (int(X0 * 16), int(YT * .4 * 16)), (.9, .9, .92), 3, cv2.LINE_AA, 4)
    top = int((YB - YT * .4) / s) + 2
    for k in range(0, min(top, 5000) + 1):   # 目盛り
        if s >= 6: L = 14 if k % 5 else 22; cv2.line(lay, (int((X0 - L) * 16), int(Y(k) * 16)), (int((X0 + L) * 16), int(Y(k) * 16)), (.75, .75, .78), 2, cv2.LINE_AA, 4)
        for q in range(1, 10):
            if s / 10 >= 3.5: cv2.line(lay, (int((X0 - 7) * 16), int(Y(k + q / 10) * 16)), (int((X0 + 7) * 16), int(Y(k + q / 10) * 16)), (.4, .4, .43), 1, cv2.LINE_AA, 4)
    stp = next(v for v in (1, 2, 5, 10, 20, 50) if v * s >= 46)
    for k in range(0, top + 1, stp):
        if k == 0: lab.append((k, Y(k), (150, 150, 155))); continue
        if k > n_ + 1e-6: lab.append((k, Y(k), (210, 210, 214)))
        else: lab.append((k, Y(k), (250, 244, 228) if ISP[k] else (90, 90, 96)))
    # 弧：素数 p から p ずつ
    for p in PR[PR <= n_]:
        a = p
        while a <= n_ and a + p <= n_ + p:
            u = min(1.0, (n_ - a) / p); r = p / 2 * s; cy = Y(a + p / 2)
            if r * 16 > 1:
                th0, th1 = 90, 90 - 180 * u   # 下（a）から右を回って上（a+p）へ
                bright = u < 1
                cv2.ellipse(lay, (int(X0 * 16), int(cy * 16)), (int(r * 16), int(r * 16)), 0, -th0, -th1, tuple(c * (.95 if bright else .42) for c in ARC), 2, cv2.LINE_AA, 4)
                if bright:
                    ang = math.radians(th1); hx, hy = X0 + r * math.cos(ang), cy + r * math.sin(ang)
                    cv2.circle(lay, (int(hx * 16), int(hy * 16)), 4 * 16, (.95, .97, 1), -1, cv2.LINE_AA, 4)
            if u < 1: break
            a += p
    for k in range(2, int(n_) + 1):   # 点：素数は白、踏まれた数は灰
        y = Y(k)
        if y < YT * .4: break
        if ISP[k]: rr = max(3.5, min(11, s * .22)); cv2.circle(lay, (int(X0 * 16), int(y * 16)), int(rr * 16), (1, .98, .92), -1, cv2.LINE_AA, 4)
        elif s > 9: cv2.circle(lay, (int(X0 * 16), int(y * 16)), int(max(2.5, min(6, s * .1)) * 16), (.35, .35, .38), -1, cv2.LINE_AA, 4)
    lay[:300] *= np.clip((np.arange(300, dtype=np.float32) - 230) / 70, 0, 1)[:, None, None]   # 上の題名・個数の所には描かない（重なり防止）
    gl = cv2.GaussianBlur(lay, (0, 0), 5) * .6
    return 1 - (1 - buf) * (1 - np.clip((lay + gl) * al, 0, 1)), lab, s

# ---------- 数直線が巻いて、うずまきになる ----------
#   数 u の位置：中心 O から u·s の距離、角度 90°（真上）＋ λ·u ラジアン。λ=0 はまっすぐ上にのびた数直線、λ=1 で「距離 n・角度 n」
OC = np.array([W / 2, 1000.0])
def curl_xy(u, O, s, lam):
    th = math.pi / 2 + lam * u; return O[0] + u * s * np.cos(th), O[1] - u * s * np.sin(th)
S_CURL = 430 / NMAX
def S2(t):   # 巻き終わったあとの倍率。100 → 42000 まで引いていく
    u = min(1.0, max(0.0, (t - INTRO - T1 - TM) / T2)); u = u * u * (3 - 2 * u)
    return S_CURL * ((540 / RMAX) / S_CURL) ** u
def line_layer(buf, O, s, lam, nmax, tick_a=1.0, comp_a=1.0, line_a=1.0, prime_r=None):
    lay = np.zeros_like(buf)
    if line_a > .01:   # 数直線（巻いていく線）
        uu = np.linspace(0, nmax, int(nmax * 12) + 2); x, y = curl_xy(uu, O, s, lam)
        cv2.polylines(lay, [(np.stack([x, y], 1) * 16).round().astype(np.int32)], False, tuple(.9 * line_a for _ in range(3)), 3, cv2.LINE_AA, 4)
    if tick_a > .01:
        for k in range(1, int(nmax) + 1):
            th = math.pi / 2 + lam * k; nx, ny = math.cos(th - math.pi / 2), -math.sin(th - math.pi / 2)
            x, y = curl_xy(k, O, s, lam); L = 14 if k % 5 else 22
            cv2.line(lay, (int((x - nx * L) * 16), int((y - ny * L) * 16)), (int((x + nx * L) * 16), int((y + ny * L) * 16)), tuple(.7 * tick_a for _ in range(3)), 2, cv2.LINE_AA, 4)
    for k in range(2, int(nmax) + 1):
        x, y = curl_xy(k, O, s, lam)
        if ISP[k]: cv2.circle(lay, (int(x * 16), int(y * 16)), int(prime_r * 16), (1, .98, .92), -1, cv2.LINE_AA, 4)
        elif comp_a > .01: cv2.circle(lay, (int(x * 16), int(y * 16)), int(3 * 16), tuple(.35 * comp_a for _ in range(3)), -1, cv2.LINE_AA, 4)
    return 1 - (1 - buf) * (1 - np.clip(lay + cv2.GaussianBlur(lay, (0, 0), 4) * .5, 0, 1))

def make_frame(fi):
    t = fi / FPS; buf = np.zeros((H, W, 3), np.float32) + np.array([.012, .012, .016], np.float32); lab = []
    tm0 = INTRO + T1; tc0 = tm0 + TMV; tz0 = tm0 + TM
    s_end = scale(NMAX); O0 = np.array([X0, YB])
    if t < tm0:
        buf, lab, s = part1(buf, t)
    elif t < tc0:   # 弧が消えながら、数直線が中心へ（0 が中心）
        e = T.sstep(tm0, tc0, t); fa = 1 - T.sstep(tm0, tm0 + .7, t)
        if fa > 0: buf, lab, _ = part1(buf, tm0, fa)
        O = O0 + (OC - O0) * e; s = s_end + (S_CURL - s_end) * e
        buf = line_layer(buf, O, s, 0.0, NMAX, tick_a=1 - e * .5, comp_a=1, line_a=1, prime_r=max(3.5, min(11, s_end * .22)) * (1 - .3 * e))
    elif t < tz0:   # 巻いていく
        lam = T.sstep(tc0, tz0 - .3, t)
        buf = line_layer(buf, OC, S_CURL, lam, NMAX, tick_a=.5 * (1 - lam), comp_a=1 - lam, line_a=1 - .75 * lam, prime_r=max(3.5, min(11, s_end * .22)) * .7)
    else:   # 引いていく：素数をふやしながら
        S = S2(t); rmax = 1100 / S; lay = np.zeros_like(buf)
        stp = next(v * 10 ** k for k in range(6) for v in (1, 2, 5) if v * 10 ** k * S >= 34)
        for k in range(1, int(rmax / stp) + 1):   # うすい同心円
            rr = k * stp * S
            if rr > 1300: break
            cv2.circle(lay, (int(OC[0] * 16), int(OC[1] * 16)), int(rr * 16), (.05, .055, .065), 1, cv2.LINE_AA, 4)
        la = max(0.0, .25 * (1 - (t - tz0) / 1.5))
        if la > 0:
            uu = np.linspace(0, min(rmax, 400), 4000); x, y = curl_xy(uu, OC, S, 1.0)
            cv2.polylines(lay, [(np.stack([x, y], 1) * 16).round().astype(np.int32)], False, (la, la, la), 2, cv2.LINE_AA, 4)
        ps = PR[PR <= rmax].astype(float); x, y = curl_xy(ps, OC, S, 1.0)
        rr = max(1.6, min(7.7, 7.7 * (S / S_CURL) ** .3))
        for xx, yy in zip(x, y):
            if 0 <= xx < W and 0 <= yy < H: cv2.circle(lay, (int(xx * 16), int(yy * 16)), int(rr * 16), (.96, .95, .92), -1, cv2.LINE_AA, 4)
        buf = 1 - (1 - buf) * (1 - np.clip(lay + cv2.GaussianBlur(lay, (0, 0), 4) * .5, 0, 1))
    n_ = nf(t); cnt = int(np.sum(PR <= min(n_, NMAX)))
    def draw(d):
        T.fit_text(d, (W / 2, 150), T.tr("素数はランダム…？", "Primes are random... right?"), 66, 960, (246, 244, 238, 255))
        if t < tm0 + .4:
            a = int(255 * (1 - T.sstep(tm0, tm0 + .4, t)))
            T.fit_text(d, (W / 2, 238), T.tr(f"素数　{cnt} 個", f"Primes: {cnt}"), 54, 960, (255, 214, 150, a))
            for k, y, col in lab:
                if 300 < y < 1800: d.text((X0 - 44, y), str(k), font=FS, fill=col + (a,), anchor="rm")
            cap = T.tr("素数から、その数ずつ弧ではねる", "From each prime, hop by that prime") if t < INTRO + 6 else T.tr("踏まれずに残った数が、素数", "The ones never landed on are prime")
            T.fit_text(d, (W * .62, 1790), cap, 44, 760, (236, 234, 228, a))
        elif t < tz0:
            T.fit_text(d, (W / 2, 1760), T.tr("この数直線を、巻いてみる", "Now wind the number line up"), 48, 960, (240, 238, 232, 255))
        else:
            r_now = min(RMAX, 540 / S2(t))
            T.fit_text(d, (W / 2, 238), T.tr(f"{int(r_now):,} までの素数", f"Primes up to {int(r_now):,}"), 50, 960, (255, 214, 150, 255))
            if t > tz0 + 3.0: T.fit_text(d, (W / 2, 1760), T.tr("うずまきが現れる", "Spirals appear"), 52, 960, (240, 238, 232, 255))
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .6, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def t_of(n):   # 先頭が n に着く時刻
    return INTRO + T1 * math.log(n / 2) / math.log(NMAX / 2)
def audio(path):
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32)
    def put(x, t, vel, pan):
        i = int(t * SR); k = min(len(x), N_ - i)
        if k > 0: st[i:i + k, 0] += x[:k] * vel * math.cos(pan * math.pi / 2); st[i:i + k, 1] += x[:k] * vel * math.sin(pan * math.pi / 2)
    # 素数：澄んだ音で、和音の音を下から順に（D の五音：レ ミ ファ# ラ シ）
    PENT = [m + 12 * o for o in range(4) for m in (62, 64, 66, 69, 71)]
    pi_ = 0
    for p in PR[PR <= NMAX]:
        if p == 2: continue
        put(K.bell(PENT[min(pi_, len(PENT) - 1)] - 12 if pi_ < 5 else PENT[min(pi_ - 5, len(PENT) - 1)], .85), t_of(p), .55, .35 + .3 * (pi_ % 2)); pi_ += 1
    put(K.bell(62, .85), INTRO, .55, .5)
    # 踏まれた数：やわらかい木の音（間を空けて）
    last = -1
    for n in range(4, NMAX + 1):
        if ISP[n]: continue
        t = t_of(n)
        if t - last < .09: continue
        put(K.knock(55, .35, "wood", 0), t, .22, .5); last = t
    t0 = INTRO + T1; put(K.note(50, 1.0), t0, .8, .5)
    for k, m in enumerate((62, 66, 69, 74)): put(K.bell(m, 1.0), t0 + .04 * k, .45, .2 + .2 * k)
    # うずまき：持続音がふくらみ、星のような音が少しずつ
    pd = K.pad([(62, 66, 69), (59, 62, 66), (55, 59, 62, 67), (57, 61, 64, 69)], (T2 + TM) / 4, T2 + TM + 1.5, gain=.06); i0 = int((INTRO + T1) * SR); k = min(len(pd), N_ - i0)
    env = np.minimum(1, np.arange(k) / (SR * 2.0)); st[i0:i0 + k, 0] += pd[:k] * env; st[i0:i0 + k, 1] += pd[:k] * env
    rng = np.random.default_rng(3); tones = [74, 76, 78, 81, 83, 86]
    for j in range(int(T2 * 3)):
        t = INTRO + T1 + TM + j / 3.0 + rng.uniform(0, .1); put(K.bell(tones[rng.integers(len(tones))], .7), t, .25, rng.uniform(.2, .8))
    tf = DUR - 3.2
    for k, m in enumerate((50, 62, 66, 69, 74, 78)): put(K.bell(m, 1.0), tf + .05 * k, .4, .2 + .12 * k)
    st = K.room(st, send=.22, rt=1.8)
    tt = np.arange(N_) / SR; st *= np.minimum(1, (DUR - tt) / .8).clip(0, 1)[:, None]
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_primearc", exist_ok=True)
    print("長さ", round(DUR, 1), "素数", len(PR))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_primearc/s", at=(.08, .25, .45, .6, .75, .93))); sys.exit()
    out = f"output/primearc1_{T.LANG}.mp4"; audio("build_primearc/a.wav"); T.encode(NF, make_frame, "build_primearc/a.wav", out); print(out)
