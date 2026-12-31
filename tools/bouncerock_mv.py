# bouncerock の絵と音。使い方（output/bouncerock で）：info / wav a.wav / still o.jpg t,t / part a b o.mp4
import sys, math, json, os; sys.path.insert(0, '/home/claude/bungo/tools'); _a = sys.argv; sys.argv = ['x', 'B']
import numpy as np, cv2, subprocess, mking_mv as M, bouncerock as BR; sys.argv = _a
MS = M.MS; W, H = 1080, 1920; KW = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bouncerock_kw.json')))
p, EV, TR, SH = BR.sim(**KW); DY = 1400 - BR.geo(p)[1]; TR[:, 2] += DY; p['y0'] += DY   # 計算のあとで、絵の位置だけ下げる
for e in EV: e['c'] = e['c'] + [0, DY]; e['cut'] = None if e['cut'] is None else e['cut'] + [0, DY]
TR = TR[:int(np.argmax(TR[:, 2] > H + 120)) or len(TR)]
TEND = TR[-1][0]; DUR = TEND + 1.8; ya, yb = BR.geo(p); al = math.radians(p['half']); ca, sa = math.cos(al), math.sin(al); half = lambda y: np.where(np.asarray(y) < yb, p['neck'] + (yb - np.asarray(y)) * math.tan(al), p['neck'])
G = []   # 続けて当たる細かい接触（0.03秒以内・同じ壁）は1つの音にまとめる
for e in EV:
    o = next((q for q in reversed(G[-3:]) if q['k'] == e['k'] and e['t'] - q['t'] < .03), None)
    if o: o['v'] = max(o['v'], e['v']); continue
    G.append(dict(e))
YTOP = min(e['c'][1] for e in G) - 30; NP = 18; HT = float(half(YTOP)); ED = [yb - (HT * (p['neck'] / HT) ** (i / NP) - p['neck']) / math.tan(al) for i in range(NP + 1)]; SC = [50, 52, 54, 57, 59]; NT = [SC[i % 5] - 12 + 12 * (i // 5) for i in range(NP)]   # ニ長調の5音。下の板ほど高い
for e in G: e['i'] = int(np.clip(np.searchsorted(ED, e['c'][1]) - 1, 0, NP - 1))
MEL = []   # 1/1 持ち主「四角の方はあくまで山の魔王の音階は踏む」→ 当たるたびに、旋律の次の音が1つ鳴る。順番は曲、時刻は物理
for m, b in [(M.MB, 59), (M.MB, 59), (M.MF, 59), (M.MF, 71), (M.MB, 59), (M.MB, 71), (M.MB, 71), (M.MF, 71), (M.MB, 71), (M.MB, 71)]: MEL += [b + q for _, q in m]
for j, e in enumerate(G): e['m'] = MEL[j % len(MEL)]
VM = np.percentile([e['v'] for e in G], 92); gain = lambda v: min(1.15, (v / VM)) ** .62
def wav(out):
    import kalimba as K, soundfile as sf; SR = K.SR; st = np.zeros((int(SR * (DUR + 2)), 2), np.float32)
    for j, e in enumerate(G):
        g = gain(e['v']); x = K.knock(e['m'], .35 + .6 * min(1, g), 'iron', j % 7); a = int(e['t'] * SR); st[a:a + len(x)] += x[:len(st) - a, None] * g * .5 * (np.array([.66, .34]) if e['k'] < 0 else np.array([.34, .66]))
    x = K.room(st, .13, 1.2)[:int(SR * DUR)]; tt = np.arange(len(x)) / SR; x *= np.minimum(1, (DUR - tt) / .5)[:, None]; sf.write(out, x * (.89 / np.abs(x).max()), SR, subtype='PCM_24')
F = M.FB.__new__(M.FB); rng = np.random.default_rng(5); F.tex = np.clip(1 + .07 * cv2.resize(rng.normal(0, 1, (60, 60)).astype(np.float32), (760, 760), interpolation=cv2.INTER_CUBIC) + .05 * cv2.resize(rng.normal(0, 1, (240, 240)).astype(np.float32), (760, 760), interpolation=cv2.INTER_CUBIC), .7, 1.3)
def shard(t, P0, v, om):
    c = P0.mean(0); P1 = P0 - c; q = []; a = 0.; dt = 1 / 120; rr = np.hypot(*P1.T).max() * .5; x = c.astype(float).copy()
    for _ in range(600):
        q.append((x[0], x[1], a)); v[1] += p['g'] * dt; x = x + v * dt; a += om * dt; hw = float(half(x[1]))
        for g in (-1, 1):
            n = np.array([-g * ca, -sa]) if x[1] < yb else np.array([-g, 0.]); ov = g * (x[0] - 540) - (hw - rr)
            if ov > 0:
                x[0] -= g * ov; vn = v @ n
                if vn < 0: v = v - 1.5 * vn * n; om = om * .7 + g * abs(vn) * .01
        if x[1] > H + 60: break
    return t, np.array(q), P1
DB = []
for e in EV:
    if e['cut'] is None: continue
    A = abs(BR.area(e['cut'])); C0 = e['cut']; ax = np.array([-e['n'][1], e['n'][0]]); u = C0 @ ax; nk = max(1, int((u.max() - u.min()) / 46)); PC = []
    for q in range(nk):   # 長いかけらは、いくつかに割れる
        lo, hi = u.min() + (u.max() - u.min()) * q / nk, u.min() + (u.max() - u.min()) * (q + 1) / nk; c1, _ = BR.clip(C0, ax, hi) if q < nk - 1 else (C0, 0); c1 = BR.clip(c1, -ax, -lo)[0] if q and len(c1) > 2 else c1; PC.append(c1)
    for C1 in PC:
      if len(C1) > 2 and abs(BR.area(C1)) > 22: DB.append(shard(e['t'], C1, np.array([e['n'][0] * rng.uniform(40, 260), -rng.uniform(40, 300)]), rng.uniform(-14, 14)))
    if e['v'] > 120:
        for _ in range(2): L = rng.uniform(3, 7); aa = np.sort(rng.uniform(0, 6.28, 5)); DB.append(shard(e['t'], e['c'] + e['n'] * 8 + L * np.stack([np.cos(aa), np.sin(aa)], 1), np.array([e['n'][0] * rng.uniform(60, 420), -rng.uniform(60, 460)]), rng.uniform(-14, 14)))
def bg():
    y = np.linspace(0, 1, H)[:, None, None]; im = ((np.array([20, 24, 31.]) * (1 - y) + np.array([34, 38, 45.]) * y) * np.ones((H, W, 1))).astype(np.float32); Y = np.array([-40, yb, H + 40.]); g = half(Y); L, R = np.stack([540 - g, Y], 1), np.stack([540 + g, Y], 1); MS.poly(im, np.concatenate([L, R[::-1]]), (11, 13, 17)); return im
BG = bg(); warm = np.array([1.15, .95, .66]); TT = TR[:, 0]; ST = np.array([q[0] for q in SH]); ET = np.array([e['t'] for e in EV]); GT = np.array([e['t'] for e in G])
def plate(k, i, out=0.):   # 壁の板。下ほど短い
    y0, y1 = ED[i], ED[i + 1]; gp = (y1 - y0) * .05; n = np.array([k * ca, sa]) if True else 0; th = 58 - 28 * i / NP; a, b = np.array([540 + k * float(half(y0 + gp)), y0 + gp]), np.array([540 + k * float(half(y1 - gp)), y1 - gp]); o = n * (3 + out); return np.array([a + o, b + o, b + o + n * th, a + o + n * th])
def frame(t):
    im = BG.copy(); g = np.zeros_like(im); Y = np.array([-40, YTOP]); lit = {}
    for e in G:
        a = t - e['t']
        if a < 0: break
        if a < 1.2: z = gain(e['v']) * math.exp(-a / .20); q = lit.setdefault((e['k'], e['i']), [0, 0, 0]); q[2] = e['m'] if z >= q[0] else q[2]; q[0] = max(q[0], z); q[1] += 13 * gain(e['v']) * math.exp(-a / .09) * math.sin(a * 48)
    for k in (-1, 1):
        for A, B in (((540 + k * float(half(-40)), -40), (540 + k * float(half(YTOP)), YTOP)), ((540 + k * p['neck'], yb), (540 + k * p['neck'], H + 40))):
            n = np.array([k * ca, sa]) if B[1] < yb else np.array([k, 0.]); A, B = np.array(A), np.array(B)
            for q in range(5): cv2.line(im, tuple(int(v * 16) for v in A + n * (4 + 8 * q)), tuple(int(v * 16) for v in B + n * (4 + 8 * q)), tuple(float(v) for v in np.array([96, 106, 116]) * .55 ** q + [22, 26, 33]), 9, cv2.LINE_AA, 4)
        for i in range(NP):
            f, o, m_ = lit.get((k, i), (0, 0, 0)); c = M.pal(66) * .9; c = c + (M.pal(m_) * 1.15 - c) * min(1, f * 2) if m_ else c; q = plate(k, i, max(-3, min(16, o))); MS.poly(im, q, c * .40 + c * warm * f * 1.3); n = np.array([k * ca, sa]); MS.poly(im, np.array([q[0], q[1], q[1] + n * 7, q[0] + n * 7]), c * .72 + c * warm * f)
            if f > .02: MS.poly(g, q, c * warm * min(1, f))
    for tt, q, P1 in DB:
        u = (t - tt) * 120
        if 0 <= u < len(q) - 1: j = int(u); x, y, a = q[j] + (q[j + 1] - q[j]) * (u - j); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); MS.poly(im, P1 @ R.T + [x, y], (92, 89, 83)); MS.poly(im, P1 * .72 @ R.T + [x - 1, y - 1.5], (158, 153, 144))
    if t < TEND - .01:
        x, y, a = (np.interp(t, TT, TR[:, c]) for c in (1, 2, 3)); V = SH[max(0, int(np.searchsorted(ST, t, 'right')) - 1)][1]; i = int(np.searchsorted(ET, t, 'right')) - 1; e = None; A = 0
        for e_ in EV[max(0, i - 5):i + 1]:
            tau = t - e_['t']; A_ = .17 * min(1, e_['v'] / 650) * math.exp(-tau / .07) * math.sin(tau * 2 * math.pi * 8)
            if abs(A_) > abs(A): A = A_; e = dict(n=-e_['n'], h=e_['size'])
        F.body(im, np.array([x, y]), V, float(a), e, A)
    im = M.finish(im, g * .9); from PIL import Image, ImageDraw; import trendkit as TK
    n = int(np.searchsorted(GT, t, 'right')); Q = Image.fromarray(im.astype(np.uint8)).convert('RGBA'); O = Image.new('RGBA', Q.size); d = ImageDraw.Draw(O)
    if n: d.text((W / 2, 150), str(n), font=TK.fnt(72), fill=(250, 244, 232, 240), anchor='mm'); d.text((W / 2, 212), "bounces  ·  Aufpralle" if n > 1 else "bounce  ·  Aufprall", font=TK.fnt(28, False), fill=(250, 244, 232, 170), anchor='mm')
    return np.asarray(Image.alpha_composite(Q, O).convert('RGB'))
if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'info': print(round(TEND, 2), len(EV), len(G), 'y', round(YTOP), round(yb), 'half', round(float(half(YTOP)))); print(np.histogram(GT, np.arange(0, TEND + 2, 2))[0]); print('plates', np.bincount([e['i'] for e in G], minlength=NP)); print([(round(e['t'], 2), NT[e['i']]) for e in G[:24]]); print('size', EV[0]['size'], EV[-1]['size'], len(SH[-1][1]), 'ymin', TR[:, 2].min(), 'frames', int(DUR * 60))
    elif c == 'wav': wav(sys.argv[2])
    elif c == 'still': cv2.imwrite(sys.argv[2], np.concatenate([cv2.resize(frame(float(v)), (450, 800), interpolation=cv2.INTER_AREA) for v in sys.argv[3].split(',')], 1)[..., ::-1], [1, 92])
    else:
        q = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', sys.argv[4]], stdin=subprocess.PIPE)
        for i in range(int(sys.argv[2]), min(int(DUR * 60), int(sys.argv[3]))): q.stdin.write(cv2.resize(frame(i / 60), (720, 1280), interpolation=cv2.INTER_AREA).tobytes())
        q.stdin.close(); q.wait(); print('done')
