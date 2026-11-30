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
#   python3 tools/primearc.py stills ／ all（LANG_OUT=en で英語）→ output/primearc1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
from PIL import ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
INTRO = .8; T1 = 17.0; TM = 2.2; T2 = 9.5; DUR = INTRO + T1 + TM + T2 + 1.0; NF = int(DUR * FPS)
NMAX = 100; RMAX = 42000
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
    gl = cv2.GaussianBlur(lay, (0, 0), 5) * .6
    return 1 - (1 - buf) * (1 - np.clip((lay + gl) * al, 0, 1)), lab, s

def polar_xy(p, S, rot=0.0):
    return W / 2 + p * S * np.cos(p + rot), 960 - p * S * np.sin(p + rot)
def S2(t):   # うずまきの倍率（1 あたり何 px）。100 → 42000 まで引いていく
    u = min(1.0, max(0.0, (t - INTRO - T1 - TM) / T2)); u = u * u * (3 - 2 * u)
    return 4.2 * (520 / 4.2 / (RMAX * .95 / 520 * 520 / 520) / 1) ** 0 * (110 / 42000 * 1.0) ** u if False else 4.2 * ((540 / RMAX) / 4.2) ** u

def make_frame(fi):
    t = fi / FPS; buf = np.zeros((H, W, 3), np.float32) + np.array([.012, .012, .016], np.float32); lab = []
    tm0 = INTRO + T1
    if t < tm0 + TM:
        al = 1.0 if t < tm0 else 1 - T.sstep(tm0, tm0 + TM * .8, t)
        buf, lab, s = part1(buf, min(t, tm0), al)
        if t >= tm0:   # 素数の点が、数直線から渦の位置へ動く
            e = T.sstep(tm0 + .2, tm0 + TM, t); S = S2(t)
            for p in PR[PR <= NMAX]:
                x1, y1 = X0, YB - p * s; x2, y2 = polar_xy(p, S)
                x, y = x1 + (x2 - x1) * e, y1 + (y2 - y1) * e
                cv2.circle(buf, (int(x * 16), int(y * 16)), int(max(3.5, min(11, s * .22)) * (1 - .4 * e) * 16), (1, .98, .92), -1, cv2.LINE_AA, 4)
    else:
        S = S2(t); rmax = 1100 / S
        lay = np.zeros_like(buf)
        stp = next(v * 10 ** k for k in range(6) for v in (1, 2, 5) if v * 10 ** k * S >= 34)
        for k in range(1, int(rmax / stp) + 1):   # うすい同心円
            rr = k * stp * S
            if rr > 1300: break
            cv2.circle(lay, (int(W / 2 * 16), int(960 * 16)), int(rr * 16), (.05, .055, .065), 1, cv2.LINE_AA, 4)
        ps = PR[PR <= rmax]; x, y = polar_xy(ps.astype(float), S)
        rr = max(1.6, min(6.6, 6.6 * (S / 4.2) ** .25))
        for xx, yy in zip(x, y):
            if 0 <= xx < W and 0 <= yy < H: cv2.circle(lay, (int(xx * 16), int(yy * 16)), int(rr * 16), (.96, .95, .92), -1, cv2.LINE_AA, 4)
        buf = 1 - (1 - buf) * (1 - np.clip(lay + cv2.GaussianBlur(lay, (0, 0), 4) * .5, 0, 1))
    n_ = nf(t); cnt = int(np.sum(PR <= min(n_, NMAX))); tp = t - INTRO - T1 - TM
    def draw(d):
        T.fit_text(d, (W / 2, 150), T.tr("素数はランダム…？", "Primes are random... right?"), 66, 960, (246, 244, 238, 255))
        if t < INTRO + T1 + TM * .5:
            T.fit_text(d, (W / 2, 238), T.tr(f"素数　{cnt} 個", f"Primes: {cnt}"), 54, 960, (255, 214, 150, 255))
            for k, y, col in lab:
                if YT * .4 < y < 1800: d.text((X0 - 44, y), str(k), font=FS, fill=col + (255,), anchor="rm")
            cap = T.tr("素数から、その数ずつ弧ではねる", "From each prime, hop by that prime") if t < INTRO + 6 else T.tr("弧に踏まれた数は、素数じゃない", "Any number an arc lands on isn't prime") if t < INTRO + 12 else T.tr("踏まれずに残った数が、素数", "The ones never landed on are prime")
            if t >= INTRO + T1 - .4: cap = T.tr("100 までに、素数は 25 個", "25 primes up to 100")
            T.fit_text(d, (W * .62, 1790), cap, 44, 760, (236, 234, 228, 255))
        else:
            r_now = min(RMAX, 540 / S2(t))
            T.fit_text(d, (W / 2, 238), T.tr(f"{int(r_now):,} までの素数", f"Primes up to {int(r_now):,}"), 50, 960, (255, 214, 150, 255))
            cap = T.tr("素数 p を、距離 p・角度 p の所に置くと…", "Put each prime p at distance p, angle p...") if tp < 4.0 else T.tr("うずまきが現れる", "Spirals appear")
            T.fit_text(d, (W / 2, 1720), cap, 50, 960, (240, 238, 232, 255))
            if tp > 6.0: T.fit_text(d, (W / 2, 1800), T.tr("うずの正体は、1周（2π）が 44/7 にとても近いこと", "Why: one turn (2π) is very close to 44/7"), 34, 960, (180, 178, 172, 255), bold=False)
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
    for j in range(26):
        t = INTRO + T1 + TM + j * T2 / 26 + rng.uniform(0, .1); put(K.bell(tones[rng.integers(len(tones))], .7), t, .25, rng.uniform(.2, .8))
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
