#!/usr/bin/env python3
# growgap.py — 跳ねるたびに大きくなる玉は、大きくなりすぎる前に、回る輪のすき間から出られるか
#   候補 C（docs/trend/backlog.md。円の中で跳ねるたびに玉が大きくなり、跡が色の帯で残る。円いっぱいで円がくだける）＋
#   12/1 のメモ「大きくなる前に輪のすき間から出られるか」。まねたのはしくみだけ（輪・色・文字・音は自前）。
#   決まり（乱数は、はじめの向き・すき間の位置を決めるのに1回使うだけ）
#     ・すき間が1つある輪が、同じ速さで回る。玉は重力で落ち、輪の内側とすき間の角で、はね返る（速さは失わない）
#     ・はね返るたびに、玉の半径が GROW 倍になる。通った跡は、その時の玉の太さの帯で残る（帯の色＝その跳ねで鳴った音の高さ）
#     ・玉の中心が輪の外へ出たら「出られた」。玉の直径がすき間より大きくなったら、もう通れない
#     ・次に大きくなると輪より大きくなる跳ねで、輪が割れる
#   使い方： python3 tools/growgap.py [all|stills|seed|sim]   英語版は LANG_OUT=en
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
W, H, FPS, SR = T.W, T.H, T.FPS, T.SR

MAT = os.environ.get("MAT", "wood")
SEED = int(os.environ.get("SEED", "238"))   # 乱数300個のうち出られないのは43個。その中で、すき間の角に当たる「おしい」が前半・中ほど・直前にあるもの（sim で確認）
CX, CY, R = 540.0, 1010.0, 410.0          # 輪の中心と、内側の半径
R0, GROW = 15.0, 1.04                     # はじめの半径、1回の跳ねで何倍になるか
GAPW = 176.0                              # すき間の幅（角から角までのまっすぐな長さ）
ALPHA = math.asin(GAPW / 2 / R)           # すき間の半分の角度
OMEGA = 0.55                              # 輪の回る速さ（ラジアン毎秒）
G, V0 = 820.0, 780.0                      # 重力、はじめの速さ
SUB = 10                                  # 1コマを何回に分けて計算するか
TAIL = 4.0                                # 輪が割れてから終わりまで

def simulate(seed, maxt=80.0):
    rng = np.random.default_rng(seed); a0 = rng.uniform(0, 2 * math.pi); phi0 = rng.uniform(0, 2 * math.pi)
    x, y = 0.0, -120.0; vx, vy = V0 * math.cos(a0), V0 * math.sin(a0); r = R0; dt = 1 / FPS / SUB
    path = [(x, y, r)]; ev = []; legs = [0]; esc = None; brk = None; n = int(maxt * FPS * SUB)
    for i in range(1, n + 1):
        t = i * dt; vy += G * dt; x += vx * dt; y += vy * dt; d = math.hypot(x, y); hit = None
        if d + r >= R:
            th = math.atan2(y, x); pg = phi0 + OMEGA * t; da = (th - pg + math.pi) % (2 * math.pi) - math.pi
            if abs(da) > ALPHA:                                   # 輪の内側
                nx, ny = -x / d, -y / d; vn = vx * nx + vy * ny
                if vn < 0: hit = ("wall", nx, ny, vn)
            else:                                                 # すき間の中：角（2つ）に当たるか
                for sg in (-1, 1):
                    ex, ey = R * math.cos(pg + sg * ALPHA), R * math.sin(pg + sg * ALPHA); de = math.hypot(x - ex, y - ey)
                    if de <= r:
                        nx, ny = (x - ex) / de, (y - ey) / de; evx, evy = -OMEGA * ey, OMEGA * ex; vn = (vx - evx) * nx + (vy - evy) * ny
                        if vn < 0 and (hit is None or vn < hit[3]): hit = ("corner", nx, ny, vn, ex, ey, sg)
                if hit is None and d > R + 6: esc = t; path.append((x, y, r)); break
        if hit:
            nx, ny, vn = hit[1], hit[2], hit[3]; vx -= 2 * vn * nx; vy -= 2 * vn * ny
            if r * GROW >= R - 1.0:
                ev.append((t, x, y, r, hit[0], -vn, hit[6] if hit[0] == "corner" else 0)); brk = t; path.append((x, y, r)); break
            r2 = r * GROW
            if hit[0] == "wall": x, y = -nx * (R - r2), -ny * (R - r2)
            else: x, y = hit[4] + nx * r2, hit[5] + ny * r2
            d2 = math.hypot(x, y)
            if d2 + r2 > R and hit[0] == "corner":               # 角から押しもどしたら反対側の壁にめりこむ時は、中へ寄せる
                th = math.atan2(y, x); pg = phi0 + OMEGA * t
                if abs((th - pg + math.pi) % (2 * math.pi) - math.pi) > ALPHA: x, y = x / d2 * (R - r2), y / d2 * (R - r2)
            r = r2; ev.append((t, x, y, r, hit[0], -vn, hit[6] if hit[0] == "corner" else 0)); legs.append(len(path))
        path.append((x, y, r))
    return dict(seed=seed, phi0=phi0, path=np.array(path, np.float32), ev=ev, legs=legs, esc=esc, brk=brk, vend=(vx, vy))

def info(s):
    ev = s["ev"]; tb = next((e[0] for e in ev if 2 * e[3] > GAPW), None)
    corners = [e for e in ev if e[4] == "corner"]; near = [e for e in corners if tb is None or e[0] < tb]
    return dict(esc=s["esc"], brk=s["brk"], n=len(ev), toobig=tb, corners=len(corners), near=len(near), near_t=[round(e[0], 1) for e in near],
                first=ev[0][0] if ev else None)

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "sim":
    ne = 0; rows = []
    for sd in range(300):
        s = simulate(sd); q = info(s); ne += q["esc"] is not None
        if q["esc"] is None and q["brk"]: rows.append((sd, q))
    print("出られた", ne, "/ 300")
    print("割れるまでの秒", np.percentile([q["brk"] for _, q in rows], [10, 50, 90]).round(1), "通れなくなる秒", np.percentile([q["toobig"] for _, q in rows], [10, 50, 90]).round(1))
    for sd, q in rows:
        if q["near"] >= 2: print(sd, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in q.items()})

# ---------- ここから絵と音 ----------
S = simulate(SEED); PATH = S["path"]; EV = S["ev"]; LEGS = S["legs"]; TB = S["brk"]; PHI0 = S["phi0"]
assert S["esc"] is None and TB is not None, "この乱数では玉が出てしまう（別の SEED を選ぶ）"
TBIG = next(e[0] for e in EV if 2 * e[3] > GAPW)            # すき間を通れなくなった時刻
DUR = round(TB + TAIL, 2); NF = int(DUR * FPS); XL = 1.2    # XL＝ループにつなぐ長さ（tools/loopify.py）
RADII = [R0 * GROW ** j for j in range(len(LEGS))]
BAND = 26                                                    # 輪の太さ
RB = int(R + 14); X0, Y0 = int(CX - RB), int(CY - RB); SZ = 2 * RB
YY, XX = np.mgrid[0:SZ, 0:SZ].astype(np.float32)

# 帯の色＝その跳ねで鳴った音の高さ（低い＝こげ茶 … 高い＝うすい青）。つや消しの土の色
STOPS = np.array([(118, 70, 56), (178, 92, 64), (208, 142, 72), (216, 186, 112), (150, 170, 118), (96, 150, 148), (104, 126, 172), (176, 186, 214)], np.float32) / 255
LO, HI = 62, 86
def pitch_col(m):
    u = min(1.0, max(0.0, (m - LO) / (HI - LO))) * (len(STOPS) - 1); k = min(len(STOPS) - 2, int(u)); f = u - k; return STOPS[k] * (1 - f) + STOPS[k + 1] * f
def build_audio():
    """鳴らすのは、玉が輪か角に当たった瞬間だけ。高さは、当たった場所の高さ（上で当たるほど高い）を、その時のカノン進行の和音の音に合わせる"""
    A = T.Audio(DUR, lo=LO, hi=HI, mat=MAT, chord_len=(DUR - XL) / 16); tl = np.array([e[0] for e in EV]); mids = []
    for (t, x, y, r, kind, vn, sg) in EV:
        cx, cy = (x, y) if kind == "wall" else (R * math.cos(PHI0 + OMEGA * t + sg * ALPHA), R * math.sin(PHI0 + OMEGA * t + sg * ALPHA))
        dd = math.hypot(cx, cy) + 1e-6; u = .5 - .5 * (cy / dd)                                  # 当たった所が上ほど高い
        rate = int(np.sum((tl > t - 1) & (tl <= t))); vel = (.42 + .5 * min(1.0, vn / 1000)) * min(1.0, (5 / max(1, rate)) ** .5)   # こまかく続く所は1打を小さく
        mids.append(A.hit(t, u, vel=vel))
    return A, mids
AUD, MIDS = build_audio()
COLS = [np.array([226, 212, 186], np.float32) / 255] + [pitch_col(m) for m in MIDS]          # 帯 j の色（0 本目は生成りの色）

BG = T.background(center=(CX, CY))
_tex = np.random.default_rng(7).normal(0, 1, (SZ, SZ)).astype(np.float32)
TEX = (1 + .035 * cv2.GaussianBlur(_tex, (0, 0), 1.1) / .3 + .05 * cv2.GaussianBlur(_tex, (0, 0), 9) / .04).clip(.8, 1.2)[..., None]   # 帯の手ざわり（細かい粒とゆるいむら）
RINGC = np.array([.74, .60, .42], np.float32)
def _ring_shade():
    dx, dy = XX - RB, YY - RB; rr = np.sqrt(dx * dx + dy * dy) + 1e-6; q = np.clip((rr - R) / BAND, 0, 1)
    lit = (-(dx / rr) * T.LIGHT[0] - (dy / rr) * T.LIGHT[1])                                     # 内側の面が光（左上）を向く所は明るい
    prof = .62 + .46 * np.clip(np.sin(np.pi * np.clip(q, 0, 1)), 0, 1) ** .7                                    # 丸い棒の断面
    return (RINGC[None, None] * (prof * (.86 + .22 * lit))[..., None] * TEX).astype(np.float32)
RINGIMG = _ring_shade()

class State:
    def __init__(self): self.reset()
    def reset(self):
        self.cur = 0; self.leg = 0; self.pic = BG[Y0:Y0 + SZ, X0:X0 + SZ].copy(); self.D = np.full((SZ, SZ), 1e6, np.float32); self.bb = None; self.sp = (None, None)
    def _seg(self, pts):
        """いまの帯の「道からの距離」を更新する（pts は輪の中心からの座標）"""
        if len(pts) < 2: pts = [pts[0], pts[0]]
        r = RADII[self.leg]; P = np.array(pts, np.float32)[:, :2] + RB
        xa, ya = int(max(0, P[:, 0].min() - r - 3)), int(max(0, P[:, 1].min() - r - 3)); xb, yb = int(min(SZ, P[:, 0].max() + r + 4)), int(min(SZ, P[:, 1].max() + r + 4))
        gx, gy = XX[ya:yb, xa:xb], YY[ya:yb, xa:xb]; D = self.D[ya:yb, xa:xb]
        for a, b in zip(P[:-1], P[1:]):
            ab = b - a; L2 = float(ab @ ab)
            if L2 < 1e-6: d = np.hypot(gx - a[0], gy - a[1])
            else: tt = np.clip(((gx - a[0]) * ab[0] + (gy - a[1]) * ab[1]) / L2, 0, 1); d = np.hypot(gx - (a[0] + tt * ab[0]), gy - (a[1] + tt * ab[1]))
            np.minimum(D, d, out=D)
        self.bb = (xa, ya, xb, yb) if self.bb is None else (min(xa, self.bb[0]), min(ya, self.bb[1]), max(xb, self.bb[2]), max(yb, self.bb[3]))
    def _tube(self, pic):
        """いまの帯を pic に重ねる（つや消しの丸い帯。まん中が明るく、ふちが暗い）"""
        if self.bb is None: return
        xa, ya, xb, yb = self.bb; r = RADII[self.leg]; D = self.D[ya:yb, xa:xb]; a = np.clip(r - D + .5, 0, 1)[..., None]
        s = np.sqrt(np.clip(1 - (D / r) ** 2, 0, 1)); sh = (.50 + .46 * s ** .75)[..., None] * TEX[ya:yb, xa:xb]
        reg = pic[ya:yb, xa:xb]; reg[:] = reg * (1 - a) + COLS[self.leg][None, None] * sh * a
    def advance(self, p):
        if p < self.cur: self.reset()
        pts = [PATH[self.cur]]
        for q in range(self.cur + 1, p + 1):
            if self.leg + 1 < len(LEGS) and q == LEGS[self.leg + 1]:
                self._seg(pts[::5] + [pts[-1]]); self._tube(self.pic); self.leg += 1; self.D[:] = 1e6; self.bb = None; pts = [PATH[q]]
            else: pts.append(PATH[q])
        self._seg(pts[::5] + [pts[-1]]); self.cur = p
    def picture(self):
        pic = self.pic.copy(); self._tube(pic); return pic
    def sprite(self):
        if self.sp[0] != self.leg:
            r = RADII[self.leg]; c = (COLS[self.leg] * .78 + .22) * 255; self.sp = (self.leg, T.sprite(tuple(c), r, ss=4 if r < 120 else 2))
        return self.sp[1]
ST = State()

def ring_alpha(pg):
    """すき間のある輪（2倍の細かさで描いて縮める）。角には丸い止め"""
    m = np.zeros((SZ * 2, SZ * 2), np.uint8); c = (RB * 2, RB * 2); rad = int(round((R + BAND / 2) * 2))
    a0, a1 = math.degrees(pg + ALPHA), math.degrees(pg + 2 * math.pi - ALPHA)
    cv2.ellipse(m, c, (rad, rad), 0, a0, a1, 255, int(BAND * 2), cv2.LINE_AA)
    for sg in (-1, 1):
        a = pg + sg * ALPHA; cv2.circle(m, (int(round(c[0] + rad * math.cos(a))), int(round(c[1] + rad * math.sin(a)))), int(BAND), 255, -1, cv2.LINE_AA)
    return cv2.resize(m, (SZ, SZ), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
NPIECE = 26
_pr = np.random.default_rng(5); PIECES = [(k, _pr.uniform(300, 620), _pr.uniform(-1.6, 1.6), _pr.uniform(-.25, .25)) for k in range(NPIECE)]
def draw_pieces(buf, e):
    """割れた輪：かけらは外へ飛び、重力で落ちる"""
    pg = PHI0 + OMEGA * TB; span = (2 * math.pi - 2 * ALPHA) / NPIECE; m = np.zeros((H, W), np.uint8)
    for k, v, spin, side in PIECES:
        am = pg + ALPHA + (k + .5) * span; ox = math.cos(am + side) * v * e; oy = math.sin(am + side) * v * e + .5 * G * e * e
        cv2.ellipse(m, (int(round((CX + ox) * 4)), int(round((CY + oy) * 4))), (int((R + BAND / 2) * 4), int((R + BAND / 2) * 4)), 0, math.degrees(am - span * .46 + spin * e), math.degrees(am + span * .46 + spin * e), 255, BAND, cv2.LINE_AA, 2)
    a = (m.astype(np.float32) / 255)[..., None] * (1 - T.sstep(2.2, 3.4, e)); buf[:] = buf * (1 - a) + (RINGC * .92)[None, None] * a

def make_frame(fi):
    t = fi / FPS; p = min(fi * SUB, len(PATH) - 1); ST.advance(p); e = t - TB; buf = BG.copy(); leg = ST.leg; r = RADII[leg]; col = COLS[leg]
    fade = 1 - T.sstep(.5, 2.6, e) if e > 0 else 1.0
    reg = buf[Y0:Y0 + SZ, X0:X0 + SZ]; pic = ST.picture(); reg[:] = reg + (pic - reg) * fade
    pg = PHI0 + OMEGA * min(t, TB)
    if e <= 0:
        a = ring_alpha(pg)[..., None]; reg[:] = reg * (1 - a) + RINGIMG * a
    else: draw_pieces(buf, e)
    for (te, x, y, rr, kind, vn, sg) in EV:   # 当たった所に、玉の色が映る
        d = t - te
        if 0 <= d < .32 and e <= 0.05:
            if kind == "wall": dd = math.hypot(x, y); gx, gy = CX + x / dd * (R + 4), CY + y / dd * (R + 4)
            else: gx, gy = CX + (R + 4) * math.cos(pg + sg * ALPHA), CY + (R + 4) * math.sin(pg + sg * ALPHA)
            T.add_glow(buf, T.glow(30 if kind == "wall" else 38), gx, gy, tuple(col * 255), gain=(.5 if kind == "wall" else .8) * (1 - d / .32))
    if e <= 0:
        lo = max(LEGS[leg], p - SUB + 1); pts = [(CX + q[0], CY + q[1]) for q in PATH[lo:p + 1][::(1 if r < 120 else 4)]] or [(CX + PATH[p][0], CY + PATH[p][1])]
        bx, by = CX + PATH[p][0], CY + PATH[p][1]
    else:
        bx, by = CX + PATH[-1][0] + S["vend"][0] * e, CY + PATH[-1][1] + S["vend"][1] * e + .5 * G * e * e; pts = [(bx, by)]
    if by - r < H + 10: T.blit_mb(buf, ST.sprite(), pts)
    nb = sum(1 for ev in EV if ev[0] <= t); big = t >= TBIG; dia = 2 * r
    def draw(d):
        T.fit_text(d, (W / 2, 100), T.tr(f"跳ねるたびに、玉は{round((GROW - 1) * 100)}%大きくなる", f"Every bounce makes the ball {round((GROW - 1) * 100)}% bigger"), 38, 960, (214, 222, 222, 255), bold=False)
        T.fit_text(d, (W / 2, 186), T.tr("大きくなりすぎる前に", "Can it slip out the gap"), 62, 980, (246, 244, 238, 255))
        T.fit_text(d, (W / 2, 268), T.tr("すき間から出られる？", "before it grows too big?"), 62, 980, (246, 244, 238, 255))
        if e > .7 and t < DUR - .05: T.fit_text(d, (W / 2, 380), T.tr("輪が割れて、出られた", "The ring broke. It got out."), 56, 960, (236, 196, 110, int(255 * T.sstep(.7, 1.1, e))))
        else: T.fit_text(d, (W / 2, 380), T.tr(f"跳ねた回数 {nb if e <= .7 else 0}　大きさ {(r if e <= .7 else R0) / R0:.1f}倍", f"Bounces {nb if e <= .7 else 0}   Size x{(r if e <= .7 else R0) / R0:.1f}"), 44, 960, (236, 196, 110, 255))
        # 下：玉の直径と、すき間の幅を、同じ縮尺で比べる
        yb = 1530; gl, gr = W / 2 - GAPW / 2, W / 2 + GAPW / 2; okc = (156, 184, 130, 255); ngc = (222, 116, 88, 255); dshow = dia if e <= .7 else 2 * R0
        bw = min(dshow, 1000); d.rounded_rectangle((W / 2 - bw / 2, yb - 13, W / 2 + bw / 2, yb + 13), 9, fill=ngc if (big and e <= .7) else okc)
        for gx in (gl, gr): d.line((gx, yb - 40, gx, yb + 40), fill=(240, 236, 226, 255), width=4)
        T.fit_text(d, (W / 2, yb + 78), T.tr(f"玉の直径 {dshow:.0f}　／　すき間 {GAPW:.0f}", f"Ball {dshow:.0f}   /   Gap {GAPW:.0f}"), 40, 960, (228, 228, 222, 255), bold=False)
        if big and e <= .7: T.fit_text(d, (W / 2, yb + 140), T.tr("もう、すき間は通れない", "Too big for the gap now"), 44, 960, ngc)
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "sim": sys.exit()
    os.makedirs("build_growgap", exist_ok=True); os.makedirs("output", exist_ok=True)
    print("長さ", DUR, "跳ねた回数", len(EV), "通れなくなる", round(TBIG, 2), "割れる", round(TB, 2), "材質", MAT)
    if cmd == "stills":
        at = [float(a) for a in sys.argv[2:]] or [0.02, .2, .45, .62, .8, .9, (TB + .25) / DUR, (TB + 1.6) / DUR]
        print(T.stills(NF, make_frame, f"build_growgap/s_{T.LANG}", at=at)); sys.exit()
    out = f"output/growgap1_{T.LANG}.mp4"; wav = f"build_growgap/a_{T.LANG}.wav"; print("音", AUD.write(wav))
    T.encode(NF, make_frame, wav, out); print(out)
