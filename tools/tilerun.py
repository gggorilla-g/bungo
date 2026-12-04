# tilerun.py — 鍵盤の道の上で、8色の玉が跳ねつづける。黒い玉が先の板を割っていく。最後まで残るのは、どの色？（縦のショート）
#   持ち主 12/1 の録画から（「あとこれも作って」。候補の一覧 A と同じチャンネルの型：32万回／7日）
#   まねたのは仕組みと見せ方（奥へのびる板の道、手前で跳ねる8色の玉、奥に落ちる黒い玉が板を割る、落ちた色は下の箱へ、落ちた色の名前が出る）。色・質感・音・文字・数は自前
#   決まり：道は1秒に1列ずつ手前へ流れる。玉は1秒に1回、今いる列に着地する（8つの玉は2つずつ、1/4 秒ずれて着く）。着地のたびに、となりの列へ動ける（左・そのまま・右）。
#           玉は、次の列で穴でない所をえらぶ（その先に逃げ道が多い方）。ほかの玉と同じ板には乗れない。えらべる板が全部穴なら、落ちる。
#           黒い玉は、8列先の板に落ちて割る。割れる板の割合は、だんだん増える（22% → 72%）。乱数の種は、落ちる間かくがばらけるものを選んである（SEED）
#   音：録音のマリンバ（持ち主 12/1「マリンバで」）。玉が板に着いた瞬間に1音（左の列ほど低い。和音はカノン進行）。黒い玉が板を割った瞬間に低い1音。落ちた玉は箱の上でも跳ねつづけ、小さく低い音が鳴る
#   玉は光る玉（楽譜の型と同じ作り。持ち主 12/1「発光玉で」「下に行ってもバウンドで」）
#   python3 tools/tilerun.py [info|stills|all]   LANG_OUT=en で英語。ループは、書き出したあと tools/loopify.py
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "hollow")
NC = 11; NB = 8; RA = 8; TH = 1.0; SEED = int(os.environ.get("SEED", "4417"))
COLS = [(226, 74, 70), (236, 140, 62), (240, 200, 70), (84, 178, 110), (70, 184, 208), (72, 118, 220), (150, 104, 214), (232, 112, 170)]
NAMES = T.tr(["赤", "だいだい", "黄", "緑", "水色", "青", "紫", "もも"], ["RED", "ORANGE", "YELLOW", "GREEN", "CYAN", "BLUE", "PURPLE", "PINK"])

# ---------- 決まり（数だけで先に全部決める） ----------
def run(seed, r0=.2, r1=.72, kr=34, K_=60):
    rng = np.random.default_rng(seed); holes = {r: set() for r in range(RA)}; col = [0, 1, 3, 4, 6, 7, 9, 10]
    alive = list(range(NB)); pos = {i: col[i] for i in range(NB)}; out = []; hist = [dict(pos)]
    for k in range(K_):
        rho = r0 + (r1 - r0) * min(1, k / kr); h = {c for c in range(NC) if rng.random() < rho}
        while len(h) > NC - 2: h.discard(int(rng.integers(NC)))
        holes[k + RA] = h; taken = set(); new = {}
        for i in rng.permutation(alive):
            c = pos[i]; opts = [x for x in (c - 1, c, c + 1) if 0 <= x < NC and x not in taken] or [c]
            safe = [x for x in opts if x not in holes.get(k + 1, set())]
            if safe:
                cont = lambda x: sum(1 for y in (x - 1, x, x + 1) if 0 <= y < NC and y not in holes.get(k + 2, set()))
                best = max(cont(x) for x in safe); x = int(rng.choice([x for x in safe if cont(x) == best]))
            else: x = int(rng.choice(opts))
            new[i] = x; taken.add(x)
        pos = new; hist.append(dict(pos)); dead = [i for i in alive if pos[i] in holes.get(k + 1, set())]
        for i in dead: out.append((k + 1, i)); alive.remove(i)
        if len(alive) <= 1: break
    return out, alive, holes, hist, rng
OUT, ALIVE, HOLES, HIST, _rng = run(SEED)
WIN = ALIVE[0]; KD = {i: k for k, i in OUT}; KLAST = OUT[-1][0]; PHI = [(i % 4) / 4 for i in range(NB)]
for _r in list(HOLES):                                                    # 勝ちが決まったあと：残った玉は同じ列で跳ねつづける。その列の先の板は割らない
    if _r > KLAST: HOLES[_r].discard(HIST[-1][WIN])
DUR = (KLAST + 1) * TH + 3.6; NF = int(DUR * FPS)
_r2 = np.random.default_rng(SEED + 1)
HITT = {(r, c): (r - RA + (.25, .75)[int(_r2.integers(2))]) * TH for r, hs in HOLES.items() for c in hs}   # 1列ぶんの黒い玉は、2回に分けて落ちる                 # 黒い玉が板を割る時刻
ORDER = [i for k, i in OUT]; SLOT = {i: j for j, i in enumerate(ORDER)}
def ball_state(i, t):
    """玉 i：(列の位置 x, 高さ y, 落ちている最中か, 落ちはじめてからの秒)"""
    u = t / TH - PHI[i]; k = int(math.floor(u)); f = u - k; kd = KD.get(i, 10 ** 9)
    if k >= kd: td = (kd + PHI[i]) * TH; return float(HIST[kd][i]), 0.0, True, t - td
    L_ = len(HIST) - 1; a = HIST[min(L_, max(0, k))].get(i, HIST[0][i]); b = HIST[min(L_, max(0, k + 1))].get(i, a)
    if k < 0: a = b = HIST[0][i]
    e = f * f * (3 - 2 * f); return a + (b - a) * e, .85 * 4 * f * (1 - f), False, 0.0

# ---------- 見え方（奥へのびる道） ----------
D_, W0, Y0, YH, CX = 7.0, 80.0, 1250.0, 420.0, 540.0
def sc(z): return D_ / (z + D_)
def proj(x, z, y=0.0):
    s = sc(z); return CX + (x - NC / 2) * W0 * s, YH + (Y0 - YH) * s - y * W0 * s
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); g = np.clip((yy / H), 0, 1)[..., None]; bg = np.array([62, 38, 26], np.float32) / 255 * (1 - g) + np.array([98, 60, 38], np.float32) / 255 * g
    rs = np.random.default_rng(3); st = np.zeros((H, W), np.float32)
    for _ in range(26):
        x0 = rs.uniform(-200, W + 200); w = rs.uniform(20, 70); a = rs.uniform(.03, .08); pts = np.array([[x0, 0], [x0 + w, 0], [x0 + w + 500, H], [x0 + 500, H]], np.int32) if rs.random() < .5 else np.array([[x0, 0], [x0 + w, 0], [x0 + w - 500, H], [x0 - 500, H]], np.int32); cv2.fillPoly(st, [pts], float(a))
    st = cv2.GaussianBlur(st, (0, 0), 9); bg = bg * (1 + st[..., None] * 2.2) * (1 - .25 * ((xx - CX) / CX) ** 2)[..., None]; return np.clip(bg, 0, 1).astype(np.float32)
BG = make_bg() * .8; FOG = np.array([70, 44, 30], np.float32)
def sphere(col, R=64, dark=False):
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32) / R; d2 = xx ** 2 + yy ** 2; a = np.clip((1 - np.sqrt(d2)) * R / 1.5, 0, 1); nz = np.sqrt(np.clip(1 - d2, 0, 1))
    lam = np.clip(.38 + .62 * (-.45 * xx - .55 * yy + .7 * nz), 0, 1.2); c = np.asarray(col, np.float32) / 255; rgb = c[None, None, :] * lam[..., None]
    hl = np.exp(-((xx + .36) ** 2 + (yy + .42) ** 2) / .035); rgb = rgb + hl[..., None] * (.5 if not dark else .35); rgb = rgb * (.72 + .28 * nz)[..., None]
    return np.dstack([np.clip(rgb, 0, 1) * a[..., None], a]).astype(np.float32)        # 色に濃さをかけ済み
SPH = [sphere(c) for c in COLS]; BLK = sphere((40, 40, 46), dark=True)
GL_M, GL_B = T.glow(18), T.glow(52)
def put_glowball(buf, col, x, y, r, gain=1.0):
    """光る玉（楽譜の型と同じ作り：色の光の輪 ＋ 明るい玉 ＋ 白い芯）。持ち主 12/1「発光玉で」"""
    #   12/4 持ち主「玉が同化しすぎかも」→ 白い鍵盤の上で白っぽい玉が溶けていた。玉は色をそのまま濃く出し、縁を暗く、下に影を落とす。光の輪と白い芯は小さく
    cv2.ellipse(buf, (int(x * 16), int((y + r * .95) * 16)), (int(r * 1.05 * 16), int(r * .32 * 16)), 0, 0, 360, (.08, .05, .04), -1, cv2.LINE_AA, 4)
    T.add_glow(buf, GL_B, x, y, col, .22 * gain); T.add_glow(buf, GL_M, x, y, col, .4 * gain)
    cv2.circle(buf, (int(x * 16), int(y * 16)), int((r + 2.5) * 16), tuple(v_ / 255 * .35 for v_ in col), -1, cv2.LINE_AA, 4)
    cv2.circle(buf, (int(x * 16), int(y * 16)), int(r * 16), tuple(min(1, v_ / 255 * 1.05) for v_ in col), -1, cv2.LINE_AA, 4)
    cv2.circle(buf, (int((x - r * .3) * 16), int((y - r * .3) * 16)), int(r * .28 * 16), (1, 1, .97), -1, cv2.LINE_AA, 4)
def put_sphere(buf, pm, x, y, r):
    k = max(3, int(round(r * 2))); im = cv2.resize(pm, (k, k), interpolation=cv2.INTER_AREA); T._over(buf, im, int(round(x - k / 2)), int(round(y - k / 2)))
_tone = np.random.default_rng(9).uniform(.93, 1.04, (400, NC))
RX0, RW, RY = 124.0, 104.0, 1500.0                                                         # 下の箱（落ちた順に左から）
CREAM = (238, 228, 206)

def make_frame(fi):
    t = fi / FPS; scroll = t / TH; img = (BG * 255).astype(np.uint8); fallen = []
    states = [ball_state(i, t) for i in range(NB)]
    # 落ちている玉（道の下へ。板にかくれる）
    for i, (x, y, dead, dt) in enumerate(states):
        if dead and dt < .5: px, py = proj(x + .5, 0, -9 * dt * dt); fallen.append((i, px, py, 26 * (1 - .3 * dt)))
    buf0 = img.astype(np.float32) / 255
    for i, px, py, r in fallen: put_glowball(buf0, COLS[i], px, py, r * .8)
    img = (np.clip(buf0, 0, 1) * 255).astype(np.uint8)
    # 板（奥から手前へ）
    r_lo = int(math.floor(scroll - 1.8)); frags = []
    for r in range(r_lo + 19, r_lo - 1, -1):
        if r < 0: continue
        zc = r + .5 - scroll
        if zc < -1.7 or zc > 17: continue
        fog = min(1.0, max(0.0, (zc - 3) / 15)) * .62
        for c in range(NC):
            th = HITT.get((r, c))
            if th is not None and t >= th:
                if t - th < .6: frags.append((r, c, t - th))
                continue
            g = .04; z0, z1 = zc - .5 + g, zc + .5 - g; x0, x1 = c + g, c + 1 - g; col = np.array(CREAM, np.float32) * _tone[r % 400, c] * (1 - .10 * (c % 2)); col = col * (1 - fog) + FOG * fog
            q = np.array([proj(x0, z0), proj(x1, z0), proj(x1, z1), proj(x0, z1)]); cv2.fillPoly(img, [np.round(q * 16).astype(np.int32)], tuple(int(v) for v in col), cv2.LINE_AA, 4)
            e = np.array([proj(x0, z0), proj(x1, z0), proj(x1, z0, -.16), proj(x0, z0, -.16)]); cv2.fillPoly(img, [np.round(e * 16).astype(np.int32)], tuple(int(v * .55) for v in col), cv2.LINE_AA, 4)   # 手前の厚み
    buf = img.astype(np.float32) / 255
    # 割れた板のかけら
    for r, c, dt in frags:
        zc = r + .5 - scroll; rs = np.random.default_rng(r * 31 + c)
        for j in range(6):
            vx, vy = rs.uniform(-1.2, 1.2), rs.uniform(1.5, 3.2); px, py = proj(c + .5 + vx * dt, zc, vy * dt - 7 * dt * dt); s = sc(zc) * W0 * rs.uniform(.12, .2)
            cv2.rectangle(buf, (int(px - s), int(py - s * .6)), (int(px + s), int(py + s * .6)), tuple(float(v) / 255 * (1 - dt / .6) + float(f) / 255 * dt / .6 for v, f in zip(CREAM, FOG)), -1, cv2.LINE_AA)
    # 黒い玉（奥の板へ落ちてくる）
    for (r, c), th in HITT.items():
        dt = th - t
        if 0 < dt < .75: zc = r + .5 - scroll; px, py = proj(c + .5, zc, .3 + 16 * dt * dt + 2 * dt); put_sphere(buf, BLK, px, py, .34 * W0 * sc(zc))
    # 色の玉（着いた板が光る → 粒 → 床に落ちる光 → 玉）
    add = np.zeros((H, W, 3), np.float32)
    for i, (x, y, dead, dt) in enumerate(states):
        if dead: continue
        u = t / TH - PHI[i]; k = int(math.floor(u)); e = (u - k) * TH
        if k < 0: continue
        c0 = HIST[min(len(HIST) - 1, k)].get(i, HIST[0][i]); zc = k + .5 - scroll; col = np.array(COLS[i], np.float32) / 255
        if e < .5:
            q = np.array([proj(c0 + .04, zc - .46), proj(c0 + .96, zc - .46), proj(c0 + .96, zc + .46), proj(c0 + .04, zc + .46)]); cv2.fillPoly(add, [np.round(q * 16).astype(np.int32)], tuple(float(v) * .55 * (1 - e / .5) ** 1.5 for v in col), cv2.LINE_AA, 4)
        if e < .6:
            rs = np.random.default_rng(i * 977 + k)
            for _ in range(7):
                vx, vy = rs.uniform(-.9, .9), rs.uniform(.8, 2.2); px, py = proj(c0 + .5 + vx * e, zc, .1 + vy * e - 2.4 * e * e); a_ = (1 - e / .6) * (.5 + .5 * math.sin(t * 13 + rs.uniform(0, 6)) ** 2)
                cv2.circle(add, (int(px * 16), int(py * 16)), int(16 * 2.0), tuple(float(v) * a_ for v in col * 1.1 + .3), -1, cv2.LINE_AA, 4)
    if add.any(): gl = cv2.GaussianBlur(add, (0, 0), 6) * 1.2 + cv2.GaussianBlur(add, (0, 0), 22) * .8; buf = 1 - (1 - buf) * (1 - np.clip(add + gl, 0, 1))
    for i, (x, y, dead, dt) in enumerate(states):
        if dead: continue
        gx, gy = proj(x + .5, 0, 0); T.add_glow(buf, GL_B, gx, gy, COLS[i], .28 * max(0, 1 - y / 1.2))
        px, py = proj(x + .5, 0, y + .40); put_glowball(buf, COLS[i], px, py, 26)
    buf[1462:] = BG[1462:]; buf[1456:1462] *= .55                                             # 道の手前の端（ここで切る。下は箱の場所）
    # 下の箱
    for j in range(NB - 1):
        x0 = RX0 + j * (RW + 16); cv2.rectangle(buf, (int(x0), int(RY)), (int(x0 + RW), int(RY + 150)), (.20, .21, .25), -1, cv2.LINE_AA); cv2.rectangle(buf, (int(x0), int(RY)), (int(x0 + RW), int(RY + 5)), (.34, .35, .40), -1)
    for i, (x, y, dead, dt) in enumerate(states):
        if not dead or dt < .5: continue
        j = SLOT[i]; cx = RX0 + j * (RW + 16) + RW / 2; e = min(1.0, (dt - .5) / .45); sx, _ = proj(x + .5, 0, 0); bx = sx + (cx - sx) * e; by = 1400 + (RY - 22 - 1400) * e * e
        if e >= 1:
            c = np.array(COLS[i], np.float32) / 255 * .9; cv2.rectangle(buf, (int(cx - RW / 2), int(RY)), (int(cx + RW / 2), int(RY + 150)), tuple(float(v) for v in c), -1, cv2.LINE_AA); cv2.rectangle(buf, (int(cx - RW / 2), int(RY)), (int(cx + RW / 2), int(RY + 5)), tuple(float(v) * 1.15 for v in c), -1)
            f_ = (t / TH - PHI[i]) % 1.0; by = RY - 22 - 46 * 4 * f_ * (1 - f_)                      # 箱の上でも、同じ拍で跳ねつづける（持ち主 12/1「下に行ってもバウンドで」）
        put_glowball(buf, COLS[i], bx, by, 20, .8)
    nalive = sum(1 for s_ in states if not s_[2])
    def draw(d):
        T.fit_text(d, (W / 2, 180), T.tr("最後まで残るのは、どの色？", "Which color lasts the longest?"), 58, 840, (255, 226, 122, 255))
        T.fit_text(d, (W / 2, 262), T.tr("色を1つ選んで、見ていてね", "Pick one color and watch"), 42, 840, (244, 240, 232, 255), bold=False)
        d.text((W / 2, 340), T.tr(f"のこり {nalive}", f"{nalive} left"), font=T.fnt(40), fill=(232, 220, 200, 255), anchor="mm")
        for n_, (k, i) in enumerate(OUT):                                                     # 落ちた色の名前（同時に落ちた時は並べる）
            td = (k + PHI[i]) * TH; grp = [(kk, ii) for kk, ii in OUT if kk == k]
            if grp[0][1] != i: continue
            t0 = min((kk + PHI[ii]) * TH for kk, ii in grp); t1 = max((kk + PHI[ii]) * TH for kk, ii in grp) + 1.9
            if t0 + .15 < t < t1 and not (k == KLAST and t > t1 - .2):
                A = int(255 * min(1, (t - t0 - .15) / .15, (t1 - t) / .25)); names = [NAMES[ii] for kk, ii in grp]; x = W / 2; f = T.fnt(56)
                if len(grp) == 1: d.text((x, 1730), T.tr(f"{names[0]}、脱落", f"{names[0]} OUT"), font=f, fill=COLS[i] + (A,), anchor="mm")
                else:
                    d.text((x, 1700), T.tr("2つ同時に脱落", "DOUBLE OUT"), font=f, fill=(244, 240, 232, A), anchor="mm"); w1 = d.textlength(names[0], font=T.fnt(46)); w2 = d.textlength(names[1], font=T.fnt(46)); xs = x - (w1 + 60 + w2) / 2
                    d.text((xs, 1766), names[0], font=T.fnt(46), fill=COLS[grp[0][1]] + (A,), anchor="lm"); d.text((xs + w1 + 30, 1766), "+", font=T.fnt(46), fill=(244, 240, 232, A), anchor="mm"); d.text((xs + w1 + 60, 1766), names[1], font=T.fnt(46), fill=COLS[grp[1][1]] + (A,), anchor="lm")
        tw = (KLAST + PHI[OUT[-1][1]]) * TH + 1.4
        if t > tw: A = int(255 * min(1, (t - tw) / .3)); d.text((W / 2, 1730), T.tr(f"最後まで残ったのは、{NAMES[WIN]}", f"{NAMES[WIN]} WINS"), font=T.fnt(58), fill=COLS[WIN] + (A,), anchor="mm")
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

# ---------- 音（マリンバ。持ち主 12/1「マリンバで」） ----------
def notes():
    """(時刻, 高さ 0..1, 強さ, 種類)。種類：0＝道の板に着く／1＝黒い玉が板を割る／2＝箱の上で跳ねる"""
    out = []
    for i in range(NB):
        kd = KD.get(i, 10 ** 9); k = 0
        while (k + PHI[i]) * TH < DUR - .3:
            tt = (k + PHI[i]) * TH
            if k < kd: out.append((tt, .12 + .8 * HIST[min(k, len(HIST) - 1)].get(i, 0) / (NC - 1), .55, 0))
            elif tt > (kd + PHI[i]) * TH + .95: out.append((tt, .5 * SLOT[i] / (NB - 1), .2, 2))      # 箱の上：小さく、低く
            k += 1
    for (r, c), th in HITT.items():
        if 0 < th < DUR - .5: out.append((th, .0, .3, 1))
    return sorted(out)
def audio(path):
    import pleasant as P
    mix = P.Mix(DUR); N_ = mix.N; CL = 2 * TH; seen = {}
    for t, u, v, kind in notes():
        key = (round(t, 2), kind)
        if kind == 1 and key in seen: continue                                                # 同時に割れた板は、1音にまとめる
        seen[key] = 1; tones = K.canon_tones(int(t // CL) % 8, 55, 86) if kind == 0 else K.canon_tones(int(t // CL) % 8, 43, 62)
        m = tones[int(min(.999, max(0, u)) * len(tones))]; x = P.tone(m, "marimba_s", float(np.clip(v, .2, 1))).astype(np.float64); x = x * np.exp(-np.arange(len(x)) / (SR * .3))
        i = int(t * SR); k = min(len(x), N_ - i); g = .5 * v ** 1.3; pn = .2 + .6 * min(1, max(0, u)) if kind == 0 else .5
        if k > 0: mix.st[i:i + k, 0] += x[:k] * g * math.cos(pn * math.pi / 2); mix.st[i:i + k, 1] += x[:k] * g * math.sin(pn * math.pi / 2)
    return mix.write(path, dur=DUR)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_tilerun", exist_ok=True)
    if cmd == "info":
        print("長さ", round(DUR, 2), "／ 落ちた順", [(k, NAMES[i]) for k, i in OUT], "／ 残った", NAMES[WIN]); nt = notes(); ts = np.array([x[0] for x in nt]); print("音", len(nt), list(np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0])); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.2, 4.3, 8.4, 10.6, 16.9, 24, 30, 37.8, DUR - .3]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_tilerun/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        print("ok"); sys.exit()
    os.makedirs("output", exist_ok=True); out = f"output/tilerun1_{T.LANG}.mp4"; wav = f"build_tilerun/a_{T.LANG}.wav"; audio(wav); T.encode(NF, make_frame, wav, out); print(out, round(DUR, 2), "秒")
