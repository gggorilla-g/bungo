# canonlong.py — カノンの坂の長尺。第1バイオリンの全部の音（592音・54小節）を1本の長いらせんの坂に並べ、玉を3つ 4.8秒おきに転がす（139.2秒でつながる）
#   きまり：坂は1本・同じ傾き。玉は同じ速さで転がり、板の長さ＝音の長さ、板の幅＝音の高さ（広いほど低い）。板の境目を越えた瞬間に鳴る
#           3つとも同じ道を通るので、2小節おくれの同じ旋律が重なる＝カノン。玉は上から飛びこみ、最後はまん中の穴へ落ちる（重力は1つ）
#   12/29 持ち主「調子いいうちにフルカノンの長尺作りたい。かのんの続きやループのリクエストもあった」。音は tools/canonfull.py（Mutopia の楽譜データ）から。絵と動きのきまりは canonbowl と同じで、大きさだけ 0.6 倍
import os, sys, math, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, chordwood as C
import canonroad as R, canonfull as F
cv2.setNumThreads(1)
W, H, FPS = 1920, 1080, 60; Q = .9;       # さらに「もう少しゆっくりしたのが聞きたい」→ 0.9秒（1分67拍）      # 12/29 持ち主「もう少しゆっくりでいいのかも」→ 4分音符 0.6秒 → 0.75秒（坂の形は同じで、玉がゆっくり転がる）。玉は3つのまま
_N0 = None; _N = F.notes(Q); NK = len(_N); ONE = _N[-1][0] + _N[-1][1]; TK = np.array([n[0] for n in _N] + [ONE]); DUR = np.array([n[1] for n in _N]); SND = np.array([n[2] for n in _N]); MID = np.array([n[3] for n in _N])      # 楽譜どおりの高さ（ショートの80音と同じ）
ENT = [0.0, 8 * Q, 16 * Q]; LOOP = ONE + 16 * Q; NF = int(round(LOOP * FPS)); SC = .6
ROUT, PIT, VEL, HT, RB, G = 645.0, 66.0, 250.0 * SC * .6 / Q, 250.0, 19.0 * SC, 2400.0 * SC; EL = math.radians(48); SE, CE = math.sin(EL), math.cos(EL); DD, FF, CYS = 2600.0, 2010.0, 600.0; A0 = -2.5
th = np.linspace(-.9, 2 * math.pi * 9.3, 400000); rr = ROUT - PIT * th / (2 * math.pi); dth = np.diff(th); CUM = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rr), rr[:-1] * dth))]); CUM -= np.interp(0, th, CUM); LT = VEL * ONE
def plan(s, off=0.0):
    t = np.interp(s, CUM, th); r = np.interp(s, CUM, rr) + off; return r * np.cos(A0 + t), r * np.sin(A0 + t)
def hgt(s): return HT * (1 - s / LT) + 26
def proj(x, y, z): s = FF / (DD - y * SE - z * CE); return W / 2 + x * s, CYS - (y * CE - z * SE) * s, s
def klen(m): return 96 * SC * 2 ** (-(m - 71) / 120.0)      # 12/29 持ち主「もう少しがたつきをなくしたい」→ 板の幅をほぼそろえる（音の高さは色の明るさで見せる。幅の差は1割ほど）
LIGHT = np.array([-.55, .83])
# 12/29 持ち主「ジャンルごと？に色がやんわりわかるような。もう少し色を丸くして欲しい」→ 2小節のまとまり（変奏）ごとに、木の色をやわらかく変える。音の高さは明るさで少しだけ
PAL = [np.array(c) for c in [(.45, .30, .19), (.76, .58, .39), (.55, .38, .24), (.84, .71, .52), (.66, .47, .30), (.91, .82, .65)]]      # 12/29 持ち主「茶色系統　ダークブラウンからアイボリーくらいでまとめて」→ こげ茶・キャラメル・くるみ・砂色・栗色・アイボリーを順に
def make_tread(k):
    sa, sb = VEL * TK[k], VEL * TK[k + 1] - 3; hw = klen(MID[k]) / 2; ss = np.linspace(sa, sb, max(2, int((sb - sa) / 9) + 2)); n = len(ss)
    u = min(1, max(0, (MID[k] - 55) / 31)); tone = (PAL[int(TK[k] / (8 * Q) + 1e-6) % len(PAL)] * (.88 + .16 * u)).astype(np.float32)
    Lx, Lz = plan(ss, hw); Rx, Rz = plan(ss, -hw); hh = hgt(ss); ox = np.concatenate([Lx, Rx[::-1]]); oz = np.concatenate([Lz, Rz[::-1]]); oh = np.concatenate([hh, hh[::-1]])
    tx, ty, _ = proj(ox, oh, oz); bx, by, _ = proj(ox, 0 * oh, oz); x0 = int(math.floor(min(tx.min(), bx.min()))) - 2; y0 = int(math.floor(min(ty.min(), by.min()))) - 2; x1 = int(math.ceil(max(tx.max(), bx.max()))) + 3; y1 = int(math.ceil(max(ty.max(), by.max()))) + 3
    w2, h2 = (x1 - x0) * 2, (y1 - y0) * 2; img = np.zeros((h2, w2, 4), np.float32); P = lambda X, Y: np.stack([(X - x0) * 2, (Y - y0) * 2], -1); tp, bp = P(tx, ty), P(bx, by); m = len(ox); walls = []
    for i in range(m):
        j = (i + 1) % m; ex, ez = ox[j] - ox[i], oz[j] - oz[i]; nn = np.array([ez, -ex]) / max(1e-6, math.hypot(ex, ez)); cxm, czm = (ox[i] + ox[j]) / 2, (oz[i] + oz[j]) / 2
        if nn[0] * (cxm - ox.mean()) + nn[1] * (czm - oz.mean()) < 0: nn = -nn
        walls.append((czm, i, j, .30 + .26 * max(0, float(nn @ LIGHT)) + .10 * max(0, nn[1])))
    for czm, i, j, sh in sorted(walls):
        q = np.round(np.array([tp[i], tp[j], bp[j], bp[i]]) * 16).astype(np.int32); mk = np.zeros((h2, w2), np.uint8); cv2.fillConvexPoly(mk, q, 255, cv2.LINE_8, 4)
        yy = np.arange(h2, dtype=np.float32)[:, None]; ytop = min(tp[i][1], tp[j][1]); ybot = max(bp[i][1], bp[j][1]); gr = 1 - .55 * np.clip((yy - ytop) / max(1, ybot - ytop), 0, 1) ** .8; f = mk > 0; col = tone * sh
        img[..., :3] = np.where(f[..., None], col * gr[..., None], img[..., :3]); img[..., 3] = np.where(f, 1, img[..., 3])
    bd = T.wood_stack(max(8, int(hw * 2)), max(8, int(sb - sa)), 1, seed=200 + k, gap=0, tones=(tone, tone * .90)); bd = (bd[..., :3] * bd[..., 3:4] + tone * .9 * (1 - bd[..., 3:4])).astype(np.float32); bh, bw = bd.shape[:2]; top = np.zeros((h2, w2), np.float32)
    for i in range(n - 1):
        ya, yb = bh * i / (n - 1), bh * (i + 1) / (n - 1); src = np.float32([[0, ya], [bw, ya], [bw, yb], [0, yb]]); dst = np.float32([tp[i], tp[m - 1 - i], tp[m - 2 - i], tp[i + 1]])
        wp = cv2.warpPerspective(bd, cv2.getPerspectiveTransform(src, dst), (w2, h2), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); mk = np.zeros((h2, w2), np.uint8); cv2.fillConvexPoly(mk, np.round(dst * 16).astype(np.int32), 255, cv2.LINE_8, 4); f = mk > 0
        img[..., :3] = np.where(f[..., None], wp, img[..., :3]); img[..., 3] = np.where(f, 1, img[..., 3]); top = np.where(f, 1, top)
    img[..., :3] *= img[..., 3:4]; sm = cv2.resize(img, (w2 // 2, h2 // 2), interpolation=cv2.INTER_AREA); tm = cv2.resize(top, (w2 // 2, h2 // 2), interpolation=cv2.INTER_AREA); cz = float(plan((sa + sb) / 2)[1]); return (cz, x0, y0, sm, tm)
def over(buf, x0, y0, p):
    h, w = p.shape[:2]; a, b, c, d = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if c > a and d > b: s = p[b - y0:d - y0, a - x0:c - x0]; q = buf[b:d, a:c]; q *= 1 - s[..., 3:4]; q += s[..., :3]
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); dd_ = np.hypot((xx_ - W / 2) / 1250, (yy_ - CYS) / 760); BG = (np.array([.17, .115, .08], np.float32) * (np.clip(1.08 - dd_, .18, 1) ** 1.7)[..., None]).astype(np.float32)
TR = [make_tread(k) for k in range(NK)]; BCOL = [C.col(0), C.col(4.5), C.col(9)]; SPR = [T.sprite(c, 26) for c in BCOL]
LEN = VEL * DUR - 3; SK = VEL * TK[:NK] + LEN / 2; PK = np.stack([*plan(SK), hgt(SK)], 1)      # 板のまん中＝着地する点（x, z, 高さ）
SCK = [float(proj(PK[k, 0], PK[k, 2], PK[k, 1])[2]) for k in range(NK)]; LCOL = np.array([1.0, .93, .80], np.float32); GL = T.glow(30)
VX = (PK[-1, :2] - PK[-2, :2]) / DUR[-2]; DIR = -PK[-1, :2] / np.hypot(*PK[-1, :2]); VOUT = DIR * np.hypot(*VX) * 1.15
def ball(tau):      # (x, 玉の底の高さ, z, 濃さ, 着地からの秒, 影を落とす高さ)。板から板へ、同じ重力の放物線で跳ぶ。跳ぶ高さは音の長さの2乗に比例
    if tau < 0: return PK[0, 0], PK[0, 2] + .5 * G * tau * tau, PK[0, 1], 1.0, 9.0, PK[0, 2]
    j = min(NK - 1, int(np.searchsorted(TK, tau, "right")) - 1); e = tau - TK[j]
    if j == NK - 1:                                   # 最後の板から、まん中の穴へ跳んで落ちる
        x, z = PK[j, :2] + VOUT * e; y = PK[j, 2] + .5 * G * .15 * e - .5 * G * e * e; return x, y, z, max(0.0, min(1, (y + 150) / 90)), e, None
    D = DUR[j]; u = e / D; q = PK[j] + (PK[j + 1] - PK[j]) * u; return q[0], q[2] + .5 * G * e * (D - e), q[1], 1.0, e, q[2]
def dips(taus):     # 板のしずみ（ばね）。当たった板が沈んでゆれ戻る。となりの板にも少し遅れて伝わる
    d = np.zeros(NK)
    for tau in taus:
        e = tau - TK[:NK]
        for j, (amp, dl) in [(j, (.56 ** abs(j), .042 * abs(j))) for j in range(-7, 8)]:
            e2 = e - dl; v = np.where((e2 >= 0) & (e2 < .9), 13 * SC * amp * np.exp(-np.maximum(e2, 0) / .13) * np.cos(2 * np.pi * e2 / .26), 0); d += np.roll(v, j) if j == 0 else (np.concatenate([np.zeros(j), v[:-j]]) if j > 0 else np.concatenate([v[-j:], np.zeros(-j)]))
    return d
def frame(fi):
    t = (fi % NF) / FPS; buf = BG.copy(); lit = {}; items = [(tr[0], 0, k) for k, tr in enumerate(TR)]; bl = {}; taus = []
    for b in range(3):
        tau = (t - ENT[b]) % LOOP
        if tau > LOOP - .62: tau -= LOOP
        if tau > ONE + .5: continue
        x, y, z, al, e, gh = ball(tau)
        if al <= 0: continue
        bl[b] = (x, y, z, al, tau, e); items.append((float(z) + 26, 1, (b, x, y, z, al, e, gh)))
        if tau >= 0:
            taus.append(tau); ee = tau - TK[:NK]
            for k in np.nonzero((ee >= 0) & (ee < .7))[0]: lit[k] = max(lit.get(k, (0, 0)), (.46 * math.exp(-ee[k] / .2), b))
    dp = dips(taus)
    for b, b2 in ((0, 1), (1, 2), (2, 0)):                                  # 玉どうしをつなぐ糸（入った順に 1-2-3）。奥行きの順にまぜて描くので、手前の柱には隠れる
        if b in bl and b2 in bl and bl[b][4] >= 0 and bl[b2][4] >= 0:
            A, B = bl[b], bl[b2]; pu = math.exp(-A[5] / .22) if abs(A[5] - B[5]) < .02 else 0.0; al = min(A[3], B[3], 1, A[4] / .3, B[4] / .3) * (.55 + .45 * pu); pa, pb = np.array([A[0], A[1] + RB, A[2]]), np.array([B[0], B[1] + RB, B[2]])
            for i in range(14): q0, q1 = pa + (pb - pa) * i / 14, pa + (pb - pa) * (i + 1) / 14; items.append((float((q0[2] + q1[2]) / 2) + 26, 2, (proj(*q0)[:2], proj(*q1)[:2], al, pu)))
    for key, kind, d in sorted(items, key=lambda q: (q[0], q[1])):
        if kind == 0:
            _, x0, y0, p, tm = TR[d]; dy = dp[d] * CE * SCK[d]
            if abs(dy) > .03:
                iy = int(math.floor(dy)); fy = dy - iy; y0 += iy; M = np.float32([[1, 0, 0], [0, 1, fy]]); h, w = tm.shape; p = cv2.warpAffine(p, M, (w, h + 1)); tm = cv2.warpAffine(tm, M, (w, h + 1))
            over(buf, x0, y0, p)
            if d in lit:
                a, b = lit[d]; c = np.array(BCOL[b], np.float32) / 255; h, w = tm.shape; ya, xa = max(0, y0), max(0, x0); r = buf[ya:y0 + h, xa:x0 + w]; mm = tm[ya - y0:, xa - x0:][:r.shape[0], :r.shape[1]]; r[:] = 1 - (1 - r) * (1 - (mm * a)[..., None] * c)
                if a > .2: gx, gy, gs = proj(PK[d, 0], PK[d, 2], PK[d, 1]); T.add_glow(buf, GL, gx, gy, BCOL[b], (a - .2) * .9)
        elif kind == 2:
            (ax, ay), (bx, by), al, pu = d; x0, y0 = int(min(ax, bx)) - 4, int(min(ay, by)) - 4; x1, y1 = int(max(ax, bx)) + 5, int(max(ay, by)) + 5; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
            if x1 > x0 and y1 > y0: m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.line(m, (int((ax - x0) * 16), int((ay - y0) * 16)), (int((bx - x0) * 16), int((by - y0) * 16)), 255, 2 if pu < .35 else 3, cv2.LINE_AA, 4); f = (m.astype(np.float32) / 255 * al)[..., None]; r = buf[y0:y1, x0:x1]; r[:] = r * (1 - f) + LCOL * f
        else:
            b, x, y, z, al, e, gh = d; X, Y, s = proj(x, y + RB, z)
            if gh is not None: gx, gy, gs = proj(x, gh, z); hh = max(0, y - gh); R.shade(buf, gx + 3 + hh * .06, gy + 2, (12 + hh * .09) * gs, .46 / (1 + hh / 45))
            sz = max(4, int(round(SPR[b].shape[0] * s * RB / 26))); sp = cv2.resize(SPR[b], (sz, sz), interpolation=cv2.INTER_AREA)
            if e < .2: k = 1 - .17 * math.exp(-e / .045); sp = C.squash(sp, k); Y += sz * (1 - k) * .3
            T.blit(buf, sp, X, Y, al)
    def draw(dr): pass
    return (np.clip(buf, 0, 1) ** (1 / 1.0) * 255 + .5).astype(np.uint8)      # 横長なので trendkit の to_frame（縦長用の粒）は使わない
def audio(path):      # ショートと同じ木の音。1周ぶん（LOOP 秒）で、終わりの響きを頭に重ねてつなぐ
    import wave
    MAT = os.environ.get("CL_MAT", "woodsoft"); P = 1.0; a = T.Audio(LOOP + 4, mat=MAT, max_same=8, window=.012)      # 12/29 持ち主「空洞が開いてるような木の音色にすると？」→ kalimba の hollow（空洞のある木）。→ 聞いて「音色は前のやつがいい」→ 板の木（wood）にもどす。CL_MAT=hollow で空洞の木
    for b in range(3):
        for k in range(NK): a.note(P + ENT[b] + TK[k], int(MID[k]), vel=(.70 if DUR[k] >= Q * .5 else .58 if DUR[k] >= Q * .25 else .50) + .12 * min(1, max(0, (MID[k] - 72) / 12)) - .10 * min(1, max(0, (69 - MID[k]) / 12)), pan=(.36, .5, .64)[b], mat=MAT)
    # 「ロングトーンだけ若干リバーブかけたい」→ 1拍以上の音だけを別に並べ、その響きだけを足す（短い音は乾いたまま）
    import kalimba as K
    lg = T.Audio(LOOP + 4, mat=MAT, max_same=8, window=.012); cap = {}; room0 = K.room
    for b in range(3):
        for k in range(NK):
            if DUR[k] >= Q - 1e-6: lg.note(P + ENT[b] + TK[k], int(MID[k]), vel=.70 + .12 * min(1, max(0, (MID[k] - 72) / 12)) - .10 * min(1, max(0, (69 - MID[k]) / 12)), pan=(.36, .5, .64)[b], mat=MAT)
    K.room = lambda st, x, y: cap.setdefault("L", st.copy())
    lg.write(path + ".long.wav", room=(0, .1), under=None, target_rms=.13)
    K.room = lambda st, x, y: room0(st, .03, .4) + (room0(cap["L"], .07, .9) - cap["L"])      # 「リバーブかけすぎてノイズ入ってる」→ 足す量を3分の1に（この響きは雑音を畳みこんで作るので、多いとサーッと聞こえる）
    a.write(path + ".raw.wav", room=(.05, .5), under=None, target_rms=.13); K.room = room0      # 12/29 持ち主「リバーブ下げてもうほんの少しドライかつ柔らかく」→ 響きを半分・短く、打つ強さを少し弱く、高い成分を少し下げる。「かつ高音がもうほんの少し粒立つように」→ 高い音ほど少し強く打つ・下げるのは7kHzから上だけ2dB。「低音を少しマットにして柔らかく全体的に鋭さを少しだけ抑えて」→ 低い音ほど少し弱く打つ・420Hzあたりを1.5dB・3.2kHzあたりを2dB下げる
    w = wave.open(path + ".raw.wav"); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768
    N0 = int(round(LOOP * T.SR)); x = x[int(P * T.SR):]; tl = x[N0:].copy(); x = x[:N0].copy(); x[:len(tl)] += tl; x *= .85 / max(.85, float(np.abs(x).max()))
    w = wave.open(path + ".dry.wav", "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path + ".dry.wav", "-af", "highshelf=f=7000:g=-2,equalizer=f=3200:t=q:w=0.8:g=-2,equalizer=f=420:t=q:w=1.0:g=-1.5", path], check=True)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "audio": audio(sys.argv[2])
    if c == "info": print(NF, LOOP, NK)
    if c == "stills": [cv2.imwrite(f"{sys.argv[3]}{n:02d}.jpg", cv2.resize(frame(round(float(q) * FPS)), (1280, 720), interpolation=cv2.INTER_AREA)[..., ::-1]) for n, q in enumerate(sys.argv[2].split(","))]
    if c == "part":
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
