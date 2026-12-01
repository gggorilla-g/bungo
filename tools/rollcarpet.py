# rollcarpet.py — 1枚の正方形を、角を軸にころがして、通ったマスに写しを残す。左下から2手に分かれて輪を一周すると8枚。その8枚をひとかたまりにして、また同じことをする。6回で 262,144枚（縦のショート・中身でループ）
#   持ち主 12/1：録画（「1 Square Flips Itself Into 32,768」7.6万いいね）を送って「つくれ」。12/1 のまね方「結構そのまま同じように作って欲しい。色とかは変えていい」
#   まねたのは、しくみ（角を軸に90度ころがして写す。左下から上回りと右回りの2手、右上で出会って8枚。まん中は空く）と流れ（ふえる → 引く → くり返す → 巻きもどって1枚）
#   自前：色（金・珊瑚・薔薇・すみれ・空・若葉が斜めに流れる。つや消し）、段の数（6段で 262,144枚。参考は5段）、できあがりに寄って細かいもようを見せる、文字、音
#   flipcross.py（11/28、保留）とのちがい：あちらは辺で裏返す十字。こちらは角でころがす輪で、まん中に穴があく（シェルピンスキーのカーペット）
#   音：少し空洞のある石（kalimba の stone。flipcross への持ち主 11/28「ガラス石で乾いたマット&エコー」）。着いた瞬間に1打。カノン進行の和音の音だけ。ころがる間は小さな「シャッ」
#   python3 tools/rollcarpet.py [info|stills|all]   LANG_OUT=en で英語 → output/rollcarpet1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K, loopkit as L

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
NS = 6; FIT = 820.0; CX, CY = 540.0, 1050.0; X0, YB = CX - FIT / 2, CY + FIT / 2; UL = FIT / 3          # 段の数、できあがりの幅、左下の角、段の中での1かたまりの幅
FL = [1.75, 1.55, 1.4, 1.3, 1.2, 1.12]; LAG = .16; GAP = .06; ZM = .95; T0 = .2                          # 1回ころがる時間（段ごと）、右回りの遅れ、次までの間、引く時間
PA = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)]; PB = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2)]             # 上回りと右回りの道（マス。y は上向き）
PVA = [(0, 1), (0, 2), (1, 3), (2, 3)]; PVB = [(1, 0), (2, 0), (3, 1), (3, 2)]                          # ころがる軸（輪の外側の角）
MOVES = []; ZOOMS = []; t = T0                                                                          # MOVES＝(段, 手, 道, 始まり, 終わり)
for k in range(NS):
    for m in range(4):
        MOVES.append((k, m, 0, t, t + FL[k])); MOVES.append((k, m, 1, t + LAG, t + LAG + FL[k])); t += FL[k] + LAG + GAP
    if k < NS - 1: ZOOMS.append((k, t, t + ZM)); t += ZM
TEND = t + .15; HOLD = 4.2; TREW = 4.6; DUR = TEND + HOLD + TREW; NF = int(round(DUR * FPS))
ST_A = [MOVES[8 * k][3] for k in range(NS)]; ST_B = [MOVES[8 * k + 7][4] for k in range(NS)]

# ---------- 形 ----------
MASK = [np.ones((1, 1), np.float32)]
for _ in range(NS): MASK.append(np.kron(np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], np.float32), MASK[-1]))
_TC = {}
def tex(k, size):
    """段 k のもよう（3^k マス四方）を size px で描く。(明るさ×濃さ, 濃さ) の2枚。マスが大きい時は、すき間と、ふちの落ち（つや消しの板）。向きを変えても同じ絵になるよう、陰は上下左右同じ"""
    size = int(round(size)); key = (k, size)
    if key in _TC: return _TC[key]
    n = 3 ** k; s = size / n; ss = max(1, min(4, int(math.ceil(4400 / size)) if s < 8 else 2)); ss = max(ss, 2) if size * 2 <= 4400 else 1; S = size * ss
    c = (np.arange(S, dtype=np.float32) + .5) * n / S; i = np.minimum(n - 1, c.astype(np.int32)); f = c - i; a = MASK[k][np.ix_(i, i)]; v = np.ones_like(a)
    if s >= 5:
        g = min(.07, 1.3 / s); e = np.minimum(f, 1 - f); inn = np.clip((e - g) / max(1e-6, 1.2 / s), 0, 1); bev = np.clip((e - g) / .16, 0, 1)        # すき間、ふちの落ち
        a = a * (inn[:, None] * inn[None, :]); v = .80 + .20 * np.minimum(bev[:, None], bev[None, :])
    out = np.dstack([v * a, a]).astype(np.float32)
    if ss > 1: out = cv2.resize(out, (size, size), interpolation=cv2.INTER_AREA)
    if len(_TC) > 40: _TC.clear()
    _TC[key] = out; return out
def put(buf, img, x0, y0, gain=1.0):
    x0, y0 = int(round(x0)), int(round(y0)); h, w = img.shape[:2]; xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    s = img[ya - y0:yb - y0, xa - x0:xb - x0]; reg = buf[ya:yb, xa:xb]; reg[:] = reg * (1 - s[..., 1:2]); reg[..., 0] += s[..., 0] * gain; reg[..., 1] += s[..., 1]
def warp(buf, img, M, gain=1.0, shadow=0.0):
    out = cv2.warpAffine(img, np.float32(M), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if shadow > 0:                                                         # 浮いている板の影（下の板だけが少し暗くなる）
        sh = cv2.warpAffine(out[..., 1], np.float32([[1, 0, 7], [0, 1, 11]]), (W, H)); buf[..., 0] *= 1 - shadow * sh
    buf[:] = buf * (1 - out[..., 1:2]); buf[..., 0] += out[..., 0] * gain; buf[..., 1] += out[..., 1]
def cell_xy(c): return X0 + c[0] * UL, YB - (c[1] + 1) * UL                # マスの左上（画面）
def pt_xy(p): return X0 + p[0] * UL, YB - p[1] * UL                        # 格子の点（画面）
def roll(src, dst, piv, u):
    """マス src の板を、角 piv を軸に u（0〜1）だけころがした時の、絵 → 画面の変換。ころがり切ると dst に重なる"""
    px, py = pt_xy(piv); sx, sy = cell_xy(src); dx, dy = cell_xy(dst); cs = np.array([sx + UL / 2 - px, sy + UL / 2 - py]); cd = np.array([dx + UL / 2 - px, dy + UL / 2 - py])
    sg = 1 if abs(-cs[1] - cd[0]) + abs(cs[0] - cd[1]) < 1e-3 else -1; th = sg * math.pi / 2 * u; c, s = math.cos(th), math.sin(th)
    return [[c, -s, px + c * (sx - px) - s * (sy - py)], [s, c, py + s * (sx - px) + c * (sy - py)]], (px, py)

# ---------- 色（場所で決まる。斜めに6色が流れ、段が進むと色が回る） ----------
STOPS = np.array([(246, 214, 136), (240, 140, 112), (216, 100, 146), (146, 112, 204), (98, 168, 226), (112, 208, 182)], np.float32) / 255   # 金・珊瑚・薔薇・すみれ・空・若葉
_x = np.linspace(0, 6, 1536, endpoint=False); _i = np.floor(_x).astype(int); _f = (_x - _i)[:, None]; _f = _f * _f * (3 - 2 * _f); LUT = (STOPS[_i % 6] * (1 - _f) + STOPS[(_i + 1) % 6] * _f).astype(np.float32)
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32); DIAG = ((_xx - X0) + (YB - _yy)) / (2 * FIT) * 1.7 + .12 * np.sin((_xx - _yy) / 260.0)
def color(ts): return LUT[((DIAG + 4.0 + 5.2 * ts / TEND) % 6 * 256).astype(np.int32) % 1536]
BG = T.background(center=(CX, CY))
WIN = (np.clip((_yy[:, :1] - 478) / 46, 0, 1) * np.clip((1588 - _yy[:, :1]) / 46, 0, 1) * np.ones((1, W), np.float32)).astype(np.float32); WIN = WIN * WIN * (3 - 2 * WIN)   # 寄る時の窓（上の文字と下の字幕にかからない）

# ---------- 1コマ ----------
def scene(ts, z=1.0):
    """中の時刻 ts の絵。buf＝(明るさ, 濃さ)。返すのは (buf, 枚数, 軸の光 [(x, y, 強さ)])"""
    buf = np.zeros((H, W, 2), np.float32); glows = []
    if ts >= TEND - 1e-6 or z > 1.0005:                                    # できあがり（寄る時は、大きく描いた絵から切り出す）
        need = FIT * z; size = next(sz for sz in (820, 1230, 1640, 2460) if sz >= need - 1 or sz == 2460); tx = tex(NS, size); sc = need / size; fx, fy = .5 + .5 / 3 + .5 / 9, .5 - .5 / 3 - .5 / 9     # 寄る先：右上のかたまりの中
        e = (z - 1) / (ZMAX - 1); ox = (X0 + fx * FIT) * (1 - e) + CX * e - fx * need; oy = (YB - FIT + fy * FIT) * (1 - e) + CY * e - fy * need
        warp(buf, tx, [[sc, 0, ox], [0, sc, oy]]); buf *= WIN[..., None] ** min(1.0, (z - 1) * 6); return buf, 8 ** NS, glows
    for k, a, b in ZOOMS:
        if a <= ts < b:                                                    # 引く：できた輪が、左下のマスにおさまる
            e = T.sstep(a, b, ts); sz = FIT * (1 - 2 / 3 * e); tx = tex(k + 1, 820); warp(buf, tx, [[sz / 820, 0, X0], [0, sz / 820, YB - sz]]); return buf, 8 ** (k + 1), glows
    k = max(kk for kk in range(NS) if ts >= ST_A[kk] or kk == 0); u_tex = tex(k, UL); done = {(0, 0)}; act = []
    for kk, m, path, a, b in MOVES:
        if kk != k: continue
        P, PV = (PA, PVA) if path == 0 else (PB, PVB)
        if ts >= b: done.add(P[m + 1])
        elif ts > a: act.append((P[m], P[m + 1], PV[m], (ts - a) / (b - a)))
    for c in sorted(done): put(buf, u_tex, *cell_xy(c))
    for src, dst, piv, u in act:
        e = u * u * u * (u * (6 * u - 15) + 10); M, (px, py) = roll(src, dst, piv, e); lift = math.sin(math.pi * e); warp(buf, u_tex, M, gain=1 + .10 * lift, shadow=.34 * lift); glows.append((px, py, .35 + .65 * lift))
    return buf, 8 ** k * len(done), glows
ZMAX = 2.6
def timeline(tv):
    """動画の時刻 → (中の時刻, 寄り, 巻きもどし中か)。ふえる → できあがりに寄る → 引きながら早回しでもどる → 1枚（頭のコマ）"""
    if tv <= TEND: return tv, 1.0, False
    if tv <= TEND + HOLD: return TEND, 1 + (ZMAX - 1) * T.sstep(0, 1, (tv - TEND) / HOLD) ** .9, False
    x = (tv - TEND - HOLD) / TREW; zo = .13
    if x < zo: return TEND, 1 + (ZMAX - 1) * (1 - T.sstep(0, zo, x)), True
    y = (x - zo) / (1 - zo); return max(0.0, (TEND - .16) * (1 - (.82 * y + .18 * T.sstep(0, 1, y)))), 1.0, True
Q1 = T.tr("1枚の正方形を、角でころがして写す", "Roll one square on its corners, leaving copies"); Q2 = T.tr("くり返すと、どんなもようになる？", "Keep going. What pattern appears?")
INK = (244, 246, 255, 255); GOLD = (255, 226, 150, 255); SUB = (184, 190, 216, 255)
def make_frame(fi):
    fi = fi % NF; tv = fi / FPS; ts, z, rew = timeline(tv); buf2, cnt, glows = scene(ts, z)
    a = np.clip(buf2[..., 1:2], 0, 1); buf = BG * (1 - a) + color(ts) * np.clip(buf2[..., 0:1], 0, 1.15) * .97
    for x, y, g in glows: T.add_glow(buf, T.glow(16), x, y, (255, 244, 220), gain=.55 * g); T.add_glow(buf, T.glow(5), x, y, (255, 255, 255), gain=.9 * g)
    fin = tv > TEND and not rew
    def draw(d):
        T.fit_text(d, (W / 2, 150), Q1, 56, 980, INK); T.fit_text(d, (W / 2, 226), Q2, 50, 980, GOLD)
        d.text((W / 2, 338), f"{cnt:,}", font=T.fnt(100), fill=INK, anchor="mm"); d.text((W / 2, 424), T.tr("枚", "SQUARES" if cnt > 1 else "SQUARE"), font=T.fnt(30, False), fill=SUB, anchor="mm")
        if fin: al = int(255 * T.sstep(TEND + .2, TEND + .9, tv)); T.fit_text(d, (W / 2, 1672), T.tr(f"1枚から {8 ** NS:,}枚（シェルピンスキーのカーペット）", f"{8 ** NS:,} squares from one (Sierpinski carpet)"), 46, 1000, GOLD[:3] + (al,))
        elif rew and tv < DUR - .25: T.fit_text(d, (W / 2, 1672), T.tr("◀◀ 巻きもどし", "◀◀ Rewind"), 50, 1000, INK)
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

# ---------- 音 ----------
def whoosh(dur, rng):
    """板がころがる間の、紙をめくるような小さな「シャッ」（息のような音。高さの中心が上がっていく）"""
    from scipy.signal import lfilter
    n = int(SR * dur); x = rng.normal(0, 1, n).astype(np.float32); tt = np.arange(n) / SR; out = np.zeros(n, np.float32); fc = 600 * (4.0 ** (tt / dur)); r = .97
    for i in range(0, n, 256): th = 2 * math.pi * fc[i] / SR; out[i:i + 256] = lfilter([(1 - r * r) / 2, 0, -(1 - r * r) / 2], [1, -2 * r * math.cos(th), r * r], x[i:i + 256])
    return out * np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 1.6 * (.4 + .6 * tt / dur)
def audio(path):
    fwd = TEND + HOLD; a = T.Audio(fwd, mat="stone", max_same=3, window=.02); ns = int(SR * fwd); under = np.zeros(ns, np.float32); rng = np.random.default_rng(5)
    for kk, m, pth, ta, tb in MOVES:                                       # 着いた瞬間に1打。和音は1手ごとに進む（カノン進行）。上回りは高め・左、右回りは低め・右。段が進むと少し高く
        tn = K.canon_tones((kk * 4 + m) % 8, 57 + kk, 81 + kk); j = (len(tn) * (3 + m) // 8 + (2 if pth == 0 else 0)) % len(tn); last = m == 3
        a.note(tb, tn[min(len(tn) - 1, j + (1 if last and pth else 0))], vel=.60 + .03 * kk + (.08 if last else 0), pan=.34 if pth == 0 else .66)
        if pth == 0: w = whoosh(tb - ta, rng); i0 = int(ta * SR); w *= .010 / (np.sqrt((w ** 2).mean()) + 1e-9); k_ = min(len(w), ns - i0); under[i0:i0 + k_] += w[:k_]
    tn = K.canon_tones(0, 60, 88)
    for j in range(4): a.note(TEND + .25 + .5 * j, tn[min(len(tn) - 1, 1 + 2 * j)], vel=.5, pan=.35 + .1 * j)   # 寄っていく間：和音を下から上へ、ゆっくり
    tmp = path + ".fwd.wav"; a.write(tmp, room=(.12, 1.0), under=under)
    with wave.open(tmp) as w: x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32) / 32768
    y = L.rewind_audio(x[: int(SR * TEND)].mean(1), SR, TREW); dense = math.sqrt(float((x[int(SR * (TEND - 6)):int(SR * TEND)] ** 2).mean())) + 1e-9; y *= .5 * dense / (math.sqrt(float((y ** 2).mean())) + 1e-9)   # 巻きもどしの音＝それまでの音を逆向きに早回し
    N = int(SR * DUR); out = np.zeros((N, 2), np.float32); out[: min(N, len(x))] = x[:N]; a0 = int(SR * fwd); k_ = min(len(y), N - a0); out[a0:a0 + k_] += y[:k_, None]; out = np.tanh(out * 1.2) / 1.2
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())
    os.remove(tmp)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_rollcarpet", exist_ok=True)
    if cmd == "info": print("長さ", round(DUR, 2), "／ ふえ終わる", round(TEND, 2), "／ 段の始まり", [round(x, 1) for x in ST_A], "／ 最後", f"{8 ** NS:,}", "／ 音", len(MOVES) + 4); sys.exit()
    if cmd == "stills":
        from PIL import Image
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 1.1, 5.0, ST_A[1] + .9, ST_A[3] + 2.0, ST_A[5] + 3.3, TEND + 1.5, TEND + HOLD - .1, TEND + HOLD + 2.2, DUR - .05]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_rollcarpet/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        print("ok", secs); sys.exit()
    os.makedirs("output", exist_ok=True); out = f"output/rollcarpet1_{T.LANG}.mp4"; wav = f"build_rollcarpet/a_{T.LANG}.wav"; audio(wav); T.encode(NF + 1, make_frame, wav, out); print(out, round(DUR, 2), "秒")
