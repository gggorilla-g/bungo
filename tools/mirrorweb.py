# mirrorweb.py — 下の点から打った玉は、全部1枚の小さな鏡に集まる？（縦のショート）
#   持ち主 12/1：Kinetickle「Every Ball Flies Up to One Small Mirror. Do they all meet at one point?」（楕円の下の焦点から玉を打つ →
#     壁で跳ね返って、全部が上の焦点の小さな鏡へ → 鏡で戻って下へ。通った道が線で残り、玉の数が倍々で増えて最後はかなりの密度）の録画
#     →「これも結構そのまま同じように作って欲しい。色とかは変えていい」「最後はかなりの密度になる」
#   mirrorfx（11/30、同じ人の別の録画）とのちがい：下から打つ、上の焦点に小さな鏡、通った道が全部残る、玉は 16 → 512
#   決まり（事実）：楕円の一方の焦点を出て壁で跳ね返った玉は、必ずもう一方の焦点を通る。道の長さはどれも同じ（2a）→ 全部が同時に着く
#     小さな鏡は上の焦点を中心にした円の弧 → 当たった玉はまっすぐ焦点へ戻り、来た道をそのまま帰る
#   音：壁に当たるたびにカリンバ（高い所ほど高い音、和音の音）。全部が鏡に集まる瞬間に和音、下に戻ると低い音
#   python3 tools/mirrorweb.py stills ／ all（LANG_OUT=en で英語）→ output/mirrorweb1_<ja|en>.mp4
import math, os, sys, wave, colorsys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
CX, CY, A, B = W / 2, 1060.0, 590.0, 380.0
C_ = math.sqrt(A * A - B * B); F1 = np.array([CX, CY - C_]); F2 = np.array([CX, CY + C_])
RM, PHI = 58.0, math.radians(58)                     # 小さな鏡：上の焦点からの距離、左右に広がる角度
V = 600.0; LEN = 4 * A + 2 * RM; RT = LEN / V        # 1往復の長さと時間
COUNTS = [4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048]; INTRO, TAIL = .8, 4.0   # 持ち主 12/1「それぞれ50秒くらい」
DUR = INTRO + RT * len(COUNTS) + TAIL; NF = int(DUR * FPS)

def wall(p, d):   # 点 p から向き d で進んで、楕円に当たる点
    x, y = p[0] - CX, p[1] - CY; dx, dy = d
    a = dx * dx / (B * B) + dy * dy / (A * A); b = 2 * (x * dx / (B * B) + y * dy / (A * A)); c = x * x / (B * B) + y * y / (A * A) - 1
    tt = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a); return np.array([p[0] + dx * tt, p[1] + dy * tt])
def path_for(th):   # th：真上からの角度。F2 → 壁 → F1 → 鏡（の点）
    d = np.array([math.sin(th), -math.cos(th)]); pw = wall(F2, d); u = (F1 - pw) / np.linalg.norm(F1 - pw)
    return pw, F1 + u * RM, u
def ok(th): _, _, u = path_for(th); return math.acos(max(-1, min(1, -u[1]))) < PHI - .02
# 鏡に入る角度の範囲：壁の低い所に当たった玉は、下から焦点を通って上の鏡へ入る。真上ほど・真横より下ほど外れる → 左右それぞれ [TH0, TH1]
_g = np.linspace(.01, math.pi * .97, 2000); _ok = np.array([ok(x) for x in _g])
_i = np.flatnonzero(_ok); TH0, TH1 = float(_g[_i.min()]), float(_g[_i.max()])
THMAX = TH1
def thetas(n):
    h = np.linspace(TH0, TH1, n // 2); return np.concatenate([-h[::-1], h])
def col(th):   # 角度 → 色（落ち着いた虹）
    h = (th / TH1 + 1) / 2 * .78; r, g, b = colorsys.hsv_to_rgb(h, .5, 1.0); return np.array([r, g, b], np.float32)
ROUNDS = []
for n in COUNTS:
    ths = thetas(n); X, Y, S, Cc, info = [], [], [], [], []
    for th in ths:
        pw, pm, u = path_for(th); pl = np.array([F2, pw, F1, pm]); seg = np.linalg.norm(np.diff(pl, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
        ss = np.arange(0, cum[-1], 1.0); X.append(np.interp(ss, cum, pl[:, 0])); Y.append(np.interp(ss, cum, pl[:, 1])); S.append(ss)
        Cc.append(np.repeat(col(th)[None], len(ss), 0)); info.append((pl, cum, pw, th))
    ROUNDS.append((np.concatenate(X), np.concatenate(Y), np.concatenate(S), np.concatenate(Cc), info))
def round_at(t):
    k = int((t - INTRO) // RT); return max(0, min(len(COUNTS) - 1, k)), t - INTRO - k * RT

BG = np.zeros((H, W, 3), np.float32) + np.array([.03, .028, .04], np.float32)
FR = np.zeros((H, W, 3), np.float32)
cv2.ellipse(FR, (int(CX * 16), int(CY * 16)), (int(B * 16), int(A * 16)), 0, 0, 360, (.86, .52, .70), 5, cv2.LINE_AA, 4)
cv2.ellipse(FR, (int(F1[0] * 16), int(F1[1] * 16)), (int((RM + 4) * 16), int((RM + 4) * 16)), 0, -90 - math.degrees(PHI), -90 + math.degrees(PHI), (.98, .84, .48), 6, cv2.LINE_AA, 4)
for f in (F1, F2): cv2.circle(FR, (int(f[0] * 16), int(f[1] * 16)), 6 * 16, (.8, .78, .74), 2, cv2.LINE_AA, 4)
FRG = cv2.GaussianBlur(FR, (0, 0), 6) * .7

_DONE = {}
def DONE(k):
    if k not in _DONE:
        acc = np.zeros((W * H, 3), np.float64)
        for j in range(k):
            X, Y, S, Cc, info = ROUNDS[j]; w = .55 * (16 / COUNTS[j]) ** .55
            idx = np.clip(Y.astype(np.int32), 0, H - 1) * W + np.clip(X.astype(np.int32), 0, W - 1)
            for c in range(3): acc[:, c] += np.bincount(idx, weights=Cc[:, c] * w, minlength=W * H)
        _DONE.clear(); _DONE[k] = acc
    return _DONE[k]
def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); k, e = round_at(t); n = COUNTS[k]
    acc = DONE(k).copy()   # 前の回までの道（作りおき）
    X, Y, S, Cc, info = ROUNDS[k]; w = .55 * (16 / COUNTS[k]) ** .55
    m = S <= max(0.0, min(e, RT / 2)) * V
    if m.any():
        idx = np.clip(Y[m].astype(np.int32), 0, H - 1) * W + np.clip(X[m].astype(np.int32), 0, W - 1)
        for c in range(3): acc[:, c] += np.bincount(idx, weights=Cc[m, c] * w, minlength=W * H)
    acc = cv2.GaussianBlur(acc.reshape(H, W, 3).astype(np.float32), (0, 0), .6) * 1.5
    buf = 1 - (1 - buf) * (1 - (1 - np.exp(-acc)))
    buf = 1 - (1 - buf) * (1 - np.clip(FR + FRG, 0, 1))
    # 玉
    X, Y, S, Cc, info = ROUNDS[k]; s = max(0.0, e) * V; s_ = s if s <= LEN / 2 else LEN - s
    lay = np.zeros((H, W, 3), np.float32)
    if t >= INTRO and t < INTRO + RT * len(COUNTS):
        rr = 7 if n <= 64 else 5 if n <= 128 else 4 if n <= 512 else 3
        for pl, cum, pw, th in info:
            x = np.interp(s_, cum, pl[:, 0]); y = np.interp(s_, cum, pl[:, 1]); c = col(th)
            cv2.circle(lay, (int(x * 16), int(y * 16)), rr * 16, tuple(float(v) for v in c * .6 + .4), -1, cv2.LINE_AA, 4)
    gl = cv2.GaussianBlur(lay, (0, 0), 6) * 1.2
    buf = 1 - (1 - buf) * (1 - np.clip(lay + gl, 0, 1))
    tm = (2 * A + RM) / V   # 鏡に着く瞬間（回の頭から）
    if t >= INTRO:
        d = abs(e - tm)
        if d < .5: T.add_glow(buf, T.glow(34), F1[0], F1[1] - RM * .5, (255, 236, 196), .7 * math.exp(-d / .14) * (.6 + .4 * k / (len(COUNTS) - 1)))
    fin = t >= INTRO + RT * len(COUNTS)
    def draw(d):
        T.fit_text(d, (W / 2, 150), T.tr("全部、小さな鏡1枚に集まる？", "Do they all reach one small mirror?"), 62, 960, (246, 242, 236, 255))
        T.fit_text(d, (W / 2, 236), T.tr(f"玉　{n} 個", f"{n} balls"), 60, 960, (255, 214, 150, 255))
        cap = [T.tr("下の点から、いろんな向きに打つ", "Launch from the lower point, every direction"),
               T.tr("壁で跳ね返ると、全部が同時に上の鏡へ", "Off the wall, all reach the mirror together"),
               T.tr("楕円では、2つの焦点を結ぶ道がどれも同じ長さ", "In an ellipse, every focus-to-focus path is the same length"),
               T.tr("鏡に当たると、来た道をそのまま戻る", "The mirror sends each ball straight back"),
               T.tr("数を倍にしても", "Double the balls"), T.tr("まだ全部が1点に", "Still, all at one point"),
               T.tr("256 個", "256 balls"), T.tr("512 個", "512 balls"), T.tr("1024 個", "1024 balls"), T.tr("2048 個でも、全部が1点に", "Even 2048 meet at one point")][k]
        if fin: cap = T.tr("だから鏡は、こんなに小さくていい", "That's why the mirror can be this small")
        T.fit_text(d, (W / 2, 1790), cap, 46, 900, (236, 234, 228, 255))
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .6, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32)
    def put(x, t, vel, pan):
        i = int(t * SR); kk = min(len(x), N_ - i)
        if kk > 0: st[i:i + kk, 0] += x[:kk] * vel * math.cos(pan * math.pi / 2); st[i:i + kk, 1] += x[:kk] * vel * math.sin(pan * math.pi / 2)
    tm = (2 * A + RM) / V
    for k, n in enumerate(COUNTS):
        t0 = INTRO + k * RT; ci = k % 8; tones = K.canon_tones(ci, 60, 86)
        hb = {}
        for pl, cum, pw, th in ROUNDS[k][4]:
            for tw in (cum[1] / V, (LEN - cum[1]) / V): hb.setdefault(int(tw / .06), []).append(pw)
        for b, pws in sorted(hb.items()):
            yv = np.mean([p[1] for p in pws]); u = 1 - (yv - (CY - A)) / (2 * A); m = tones[int(min(.999, max(0, u)) * len(tones))]
            put(K.note(m, .7), t0 + b * .06, min(.75, .3 + .06 * len(pws) ** .5), .5 + .4 * (np.mean([p[0] for p in pws]) - CX) / B)
        for j, mm in enumerate(K.canon_tones(ci, 62, 86)[:5]): put(K.bell(mm, .95), t0 + tm + .02 * j, .5, .3 + .1 * j)
        put(K.note(K.CANON[ci][0], .9), t0, .7, .5)
    tf = INTRO + RT * len(COUNTS)
    put(K.note(50, 1.0), tf, .8, .5)
    for j, mm in enumerate((62, 66, 69, 74, 78)): put(K.bell(mm, 1.0), tf + .05 * j, .45, .2 + .15 * j)
    st = K.room(st, send=.2, rt=1.6)
    tt = np.arange(N_) / SR; st *= np.minimum(1, (DUR - tt) / .8).clip(0, 1)[:, None]
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_mirrorweb", exist_ok=True)
    print("長さ", round(DUR, 1), "角度", round(math.degrees(TH0), 1), "〜", round(math.degrees(TH1), 1), "連続", bool(_ok[_i.min():_i.max() + 1].all()))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_mirrorweb/s", at=(.05, .15, .3, .5, .75, .93))); sys.exit()
    out = f"output/mirrorweb1_{T.LANG}.mp4"; audio("build_mirrorweb/a.wav"); T.encode(NF, make_frame, "build_mirrorweb/a.wav", out); print(out)
