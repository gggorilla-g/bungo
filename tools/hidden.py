# hidden.py — 256個の振り子に、絵がかくれている。全部見つけられる？（縦のショート）
#   持ち主 11/30（2回め）：「1個1個は振り子みたいな感じなのでは」「音はもっと工夫したい…人間が心地よいと思う音を追求して」→ 玉を振り子に、音を作り直し
#   持ち主 11/30：thel.ab67 のリール（振り子がたくさん並び、ある瞬間だけ一部がそろって光り、絵が浮かぶ。「CAN YOU SPOT EVERY PICTURE?」）の録画
#   まねたのは仕組みだけ（1周の間にゆれる回数が整数 → 1/q 周の瞬間には「回数が q の倍数」の玉だけがそろう）。絵・色・音・見せ方は自前（うねる床の玉）
#   決まり：16×16 の玉。1周（T 秒）の間にはねる回数 n を玉ごとに決める
#     音符の玉 → 5 の倍数、星の玉 → 3 の倍数、ハートの玉 → 2 の倍数（2つの絵にまたがる玉は、かけ算）。どの絵でもない玉 → 11, 13, 17 … など
#     → T/5 で音符、T/3 で星、T/2 でハートの玉だけが同時に着地して光る。T で全部そろう
#   着地した玉だけが光る（持ち主 11/30「接地した玉だけ光らせる」と同じ）。下に「床に着いている玉の割合」のグラフ
#   python3 tools/hidden.py stills ／ all（LANG_OUT=en で英語）→ output/hidden1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
NG = 16; TP = 30.0; INTRO, OUTRO = 1.0, 2.6; DUR = INTRO + TP + OUTRO; NF = int(DUR * FPS)

def bitmap(draw_fn):
    im = Image.new("L", (NG * 8, NG * 8), 0); d = ImageDraw.Draw(im); draw_fn(d, NG * 8)
    return np.array(im.resize((NG, NG), Image.BOX)) > 110
def heart(d, s):
    d.ellipse([s * .12, s * .16, s * .52, s * .56], fill=255); d.ellipse([s * .48, s * .16, s * .88, s * .56], fill=255); d.polygon([(s * .14, s * .44), (s * .86, s * .44), (s * .5, s * .88)], fill=255)
def star(d, s):
    c = s / 2; pts = [(c + s * (.44 if k % 2 == 0 else .19) * math.cos(-math.pi / 2 + k * math.pi / 5), c + s * (.44 if k % 2 == 0 else .19) * math.sin(-math.pi / 2 + k * math.pi / 5) + s * .03) for k in range(10)]; d.polygon(pts, fill=255)
def note(d, s):
    d.ellipse([s * .14, s * .62, s * .44, s * .86], fill=255); d.ellipse([s * .52, s * .54, s * .82, s * .78], fill=255)
    d.rectangle([s * .36, s * .14, s * .44, s * .74], fill=255); d.rectangle([s * .74, s * .08, s * .82, s * .66], fill=255); d.polygon([(s * .36, s * .14), (s * .82, s * .06), (s * .82, s * .22), (s * .36, s * .30)], fill=255)
def moon(d, s):
    d.ellipse([s * .14, s * .12, s * .86, s * .84], fill=255); d.ellipse([s * .36, s * .02, s * 1.04, s * .72], fill=0)
PICS = [(5, "音符", "Note", bitmap(note)), (3, "星", "Star", bitmap(star)), (2, "ハート", "Heart", bitmap(heart))]   # 7（月）は、ほかの絵と重なる玉の回数が大きくなりすぎるのでやめた
rng = np.random.default_rng(7)
POW = {2: [8, 16, 32], 3: [9, 27], 5: [25]}; BACK = [7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 49]
N = np.zeros((NG, NG), int)
for i in range(NG):
    for j in range(NG):
        qs = [q for q, _, _, bm in PICS if bm[i, j]]
        if not qs: N[i, j] = rng.choice(BACK)
        elif len(qs) == 1: N[i, j] = rng.choice(POW[qs[0]])
        else: pr = int(np.prod(qs)); N[i, j] = pr * (2 if pr < 10 and 2 in qs else 4 if pr < 10 else 1) if pr < 10 else pr   # 2つ以上の絵の玉は、かけ算（6→12、10→20、15→15、30→30）
for q, _, _, bm in PICS:   # たしかめ：T/q の瞬間にそろう玉 ＝ その絵の玉（ほかの絵の玉と重なる分は、かけ算でそろう）
    pass
PER = TP / N
GX, GY, SP = W / 2 - (NG - 1) * 29, 600, 58
LS, AMP = 34.0, math.radians(34)      # 糸の長さ（px）と、ふれる角度（どの振り子も同じ）。t=0 で全部を右に引いて、同時に離す

def phase(i, j, t):   # 0..1（0＝右のはし＝離した位置）
    if t < INTRO or t >= INTRO + TP: return 0.0
    ph = ((t - INTRO) % PER[i, j]) / PER[i, j]; return 0.0 if 1 - ph < 1e-7 else ph
def angle(i, j, t):
    if t < INTRO: return AMP * T.sstep(0, INTRO * .7, t)            # はじめ：右に引いていく
    if t >= INTRO + TP: return AMP
    return AMP * math.cos(2 * math.pi * phase(i, j, t))
def since_back(i, j, t):   # 右のはしから何秒はなれているか（前後どちらも）
    if t < INTRO: return 9.0 if t < INTRO * .7 else 0.0
    if t >= INTRO + TP: return 0.0
    ph = phase(i, j, t); return min(ph, 1 - ph) * PER[i, j]   # 戻る直前も、戻った直後も（前後対称に光る）
# そろっている割合（グラフ用）：右のはしの近く（±0.05 秒）にいる振り子の割合
GT = np.linspace(INTRO, INTRO + TP, 900)
def share(tt):
    d = (tt - INTRO) % PER; d = np.minimum(d, PER - d); return float(np.mean(d < .05))
GV = np.array([share(tt) for tt in GT])

BG = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG += np.array([.035, .03, .05], np.float32) + (np.exp(-((xx - W / 2) ** 2 + (yy - 1000) ** 2) / (2 * 600 ** 2)) * .06)[..., None] * np.array([.8, .6, .9], np.float32)
for i in range(NG):   # 振り子をつるす横木（行ごと）
    y = GY + i * SP - LS; cv2.line(BG, (int(GX - 30), int(y)), (int(GX + (NG - 1) * SP + 30), int(y)), (.13, .11, .10), 3, cv2.LINE_AA)
DIM, LIT = (150, 120, 105), (255, 214, 140)
SPR_D = T.sprite(DIM, 14); SPR_L = [T.sprite(tuple(int(a + (b - a) * k / 5) for a, b in zip(DIM, LIT)), 14) for k in range(6)]
GL = T.glow(26)

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); hold = 1 - T.sstep(INTRO + TP + OUTRO * .55, INTRO + TP + OUTRO, t) if t >= INTRO + TP else 1.0   # 全部そろったら、しばらく光ったまま
    lay = np.zeros_like(buf)
    for i in range(NG):
        for j in range(NG):
            px, py = GX + j * SP, GY + i * SP - LS; th = angle(i, j, t); e = since_back(i, j, t)
            bx, by = px + LS * 1.6 * math.sin(th), py + LS * math.cos(th)
            lv = (max(0.0, 1 - e / .16) if e < .16 else 0.0) * hold
            cv2.line(lay, (int(px * 16), int(py * 16)), (int(bx * 16), int(by * 16)), (.30, .27, .25), 2, cv2.LINE_AA, 4)
            if lv > .05: T.add_glow(buf, GL, bx, by, LIT, .45 * lv)
    buf = np.maximum(buf, lay)
    for i in range(NG):
        for j in range(NG):
            px, py = GX + j * SP, GY + i * SP - LS; th = angle(i, j, t); e = since_back(i, j, t)
            lv = (max(0.0, 1 - e / .16) if e < .16 else 0.0) * hold
            T.blit(buf, SPR_L[int(round(lv * 5))] if lv > 0 else SPR_D, px + LS * 1.6 * math.sin(th), py + LS * math.cos(th))
    # グラフ（床に着いている割合）
    gx0, gx1, gy0, gy1 = 150, 930, 1690, 1560
    k = int(np.searchsorted(GT, t)); pts = np.stack([gx0 + (GT[:k] - INTRO) / TP * (gx1 - gx0), gy0 - GV[:k] * (gy0 - gy1)], 1)
    cv2.line(buf, (gx0, gy0), (gx1, gy0), (.25, .22, .28), 2, cv2.LINE_AA)
    if len(pts) > 1: cv2.polylines(buf, [(pts * 16).round().astype(np.int32)], False, (1.0, .82, .5), 3, cv2.LINE_AA, 4)
    tc = t - INTRO; cap = None
    for q, ja, en, bm in PICS:
        if abs(tc - TP / q) < 1.0: cap = (ja, en)
    def draw(d):
        T.fit_text(d, (W / 2, 160), T.tr("256個の振り子に、絵がかくれている", "Pictures hidden in 256 pendulums"), 56, 960, (240, 236, 246, 255))
        T.fit_text(d, (W / 2, 240), T.tr("全部見つけられる？", "Can you spot every picture?"), 66, 960, (255, 214, 140, 255))
        if cap and tc > 0: d.text((W / 2, 1490), T.tr(f"{cap[0]}が見えた？", f"See the {cap[1].lower()}?"), font=T.fnt(48), fill=(255, 226, 170, 255), anchor="mm")
        if tc >= TP - .05: d.text((W / 2, 1490), T.tr("そして全部そろう", "And then, all together"), font=T.fnt(48), fill=(255, 226, 170, 255), anchor="mm")
        d.text((150, 1725), T.tr("右のはしにそろっている振り子の割合", "Share of pendulums lined up"), font=T.fnt(28, False), fill=(170, 166, 180, 255), anchor="lm")
        d.text((W / 2, 1800), T.tr("1周の間に、5の倍数・3の倍数・2の倍数の回数ゆれる振り子で絵を描いた", "Each picture's pendulums swing a multiple of 5, 3 or 2 times per loop"), font=T.fnt(26, False), fill=(150, 146, 160, 255), anchor="mm")
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

CHL = TP / 8   # 和音1つの長さ。8つで1周（カノン進行 D A Bm F#m G D G A）。T/2 はちょうど5つめ（G）の頭
def audio(path):
    """心地よさのために決めたこと：
       ・鳴らす音は、そのとき鳴っている和音の音だけ（ぶつからない＝協和）
       ・振り子がたくさんそろう瞬間ほど、高く大きく。絵が出る瞬間は、和音を下から上へ流して鳴らす（つまびき）
       ・1秒に 3〜5 音まで。となりの音へ少しずつ動く（とびすぎない旋律）
       ・澄んだオルゴールの音（基音が主役、立ち上がり 6ms）＋下に温かい持続音＋少し広い残響"""
    from scipy.signal import find_peaks
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32)
    def put(x, t, vel, pan):
        i = int(t * SR); k = min(len(x), N_ - i)
        if k > 0: st[i:i + k, 0] += x[:k] * vel * math.cos(pan * math.pi / 2); st[i:i + k, 1] += x[:k] * vel * math.sin(pan * math.pi / 2)
    # そろい具合の山をさがす
    ts = np.arange(INTRO + .02, INTRO + TP - .02, 1 / 200); A = np.array([share(tt) for tt in ts])
    pk, pr = find_peaks(A, distance=int(.2 * 200), prominence=.02)
    base = np.median(A); evs = [(ts[k], A[k]) for k in pk if A[k] > base * 1.7]
    big = {INTRO + TP / q for q, *_ in PICS}
    evs = [(t, a_) for t, a_ in evs if min(abs(t - b_) for b_ in big) > .3]
    last_i = None
    for t, a_ in evs:
        c = int((t - INTRO) // CHL) % 8; tones = K.canon_tones(c, 69, 93)
        want = int(np.clip((a_ - base) / (.25 - base), 0, 1) * (len(tones) - 1))
        if last_i is not None: want = int(np.clip(want, last_i - 2, last_i + 2))
        want = min(want, len(tones) - 1); last_i = want
        put(K.bell(tones[want], .8), t, .28 + 1.4 * min(.4, a_), .25 + .5 * (want / max(1, len(tones) - 1)))
    for q, *_ in PICS:   # 絵が出る瞬間：和音を下から上へ（つまびき）＋低い根音
        t = INTRO + TP / q; c = int((t - INTRO + 1e-6) // CHL) % 8; tones = K.canon_tones(c, 62, 86)
        for k, m in enumerate(tones): put(K.bell(m, .9), t + .045 * k, .55, .2 + .6 * k / max(1, len(tones) - 1))
        put(K.note(K.CANON[c][0] + 12, .8), t, .9, .5)
    t = INTRO + TP; tones = K.canon_tones(0, 62, 93)   # 全部そろう：D の和音を長く
    for k, m in enumerate(tones): put(K.bell(m, 1.0), t + .06 * k, .6, .15 + .7 * k / max(1, len(tones) - 1))
    put(K.note(50, 1.0), t, 1.0, .5); put(K.note(38 + 12, 1.0), t, .8, .5)
    # 温かい持続音（カノン進行。そろい終わりは D のまま）
    chords = [tuple(m + 12 for m in K.CANON[i]) for i in range(8)]
    pd = K.pad(chords, CHL, TP + 1, gain=.05); i0 = int(INTRO * SR); k = min(len(pd), N_ - i0)
    env = np.minimum(1, np.arange(k) / (SR * 1.0)); st[i0:i0 + k, 0] += pd[:k] * env; st[i0:i0 + k, 1] += pd[:k] * env
    tail = K.pad([tuple(m + 12 for m in K.CANON[0])], OUTRO + 1, OUTRO + 1, gain=.05); i1 = int((INTRO + TP - .5) * SR); k = min(len(tail), N_ - i1)
    st[i1:i1 + k] += tail[:k, None] * .8
    st = K.room(st, send=.2, rt=1.6)
    tt = np.arange(N_) / SR; st *= np.minimum(1, (DUR - tt) / .8).clip(0, 1)[:, None]
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    import wave
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    print("音の数", len(evs), "（1秒あたり", round(len(evs) / TP, 1), "）")
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_hidden", exist_ok=True)
    print("長さ", round(DUR, 1), "回数", int(N.min()), "〜", int(N.max()))
    for q, ja, en, bm in PICS: print(ja, "T/%d" % q, "=", round(TP / q, 2), "秒  そろう玉", int(np.sum(N % q == 0)), "絵の玉", int(bm.sum()))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_hidden/s", at=tuple((INTRO + TP / q) / DUR for q, *_ in PICS) + ((INTRO + 2.0) / DUR, (INTRO + TP) / DUR))); sys.exit()
    out = f"output/hidden1_{T.LANG}.mp4"; audio("build_hidden/a.wav"); T.encode(NF, make_frame, "build_hidden/a.wav", out); print(out)
