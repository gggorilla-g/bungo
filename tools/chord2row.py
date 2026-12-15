# chord2row.py — カノンボールの新作「2段版」（持ち主 12/15「カノンショートも作って新しいやつ」→ 増える版に「うーん」→ 案2）
#   下の段：10個のボールが和音を鳴らす（左から 12〜21回／18秒。chordwood と同じ）
#   上の段：8個のボールが旋律を鳴らす（左から 8〜15回／18秒）。どの玉も、着地したときに「いま鳴らすべき旋律の音」（卒業式のあの旋律、和音1つに2音）を鳴らす
#     → 玉の数だけ同じ音がきらきら重なりながら、旋律が進んでいく
#   上下とも 18秒でちょうど整数回はねるので、18秒ごとに上下とも全部そろって、2本のまっすぐな線になる。9秒では、どちらの段も1つおきにそろう
#   36秒（2周）の完全ループ
#   python3 tools/chord2row.py stills ／ all（LANG_OUT=en で英語）→ output/chord2row1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood2 as CW

W, H, FPS = T.W, T.H, T.FPS
CYC = 18.0; DUR = 2 * CYC; NF = int(DUR * FPS); CHL = CYC / 8
NOTE = CW.NOTE
MEL = [76, 72, 74, 71, 72, 69, 71, 67, 69, 65, 67, 64, 69, 65, 71, 62]   # ミド／レシ／ドラ／シソ／ラファ／ソミ／ラファ／シレ（ハ長調）
def mel_at(t): return MEL[int(math.floor((t % CYC) / (CHL / 2) + 1e-6)) % 16]
def chord_at(t): return int(math.floor((t % CYC) / CHL + 1e-6)) % 8
def ctones(ci): return [m - 2 for m in K.canon_tones(ci, 50, 110)][:10]

class Row:
    def __init__(s, n, c0, pady, hmax, cols, xl=70, xr=1010, rb=22):
        s.n = n; s.per = [CYC / (c0 + i) for i in range(n)]; s.pady = pady; s.hmax = hmax; s.g = 8 * hmax / s.per[0] ** 2
        s.ht = [s.g * p * p / 8 for p in s.per]; s.xl, s.dx, s.rb = xl, (xr - xl) / n, rb; s.c0 = c0
        s.cols = [tuple(int(v) for v in np.array(cols[0]) + (np.array(cols[1]) - np.array(cols[0])) * (i / (n - 1))) for i in range(n)]
        s.spr = [T.sprite(c, rb) for c in s.cols]
        s.pil = [CW.board(int(s.dx) - 30, int(h), 40 + i + c0, (np.array([.80, .62, .42], np.float32), np.array([.64, .45, .28], np.float32)), vertical=True) for i, h in enumerate(s.ht)]
        s.pad = [CW.board(int(s.dx) - 14, 30, 60 + i + c0) for i in range(n)]
        s.ev = sorted((k * s.per[i], i) for i in range(n) for k in range(int(round(DUR / s.per[i]))))
    def x(s, i): return s.xl + (i + .5) * s.dx
    def y(s, i, t): ph = t % s.per[i]; return .5 * s.g * ph * (s.per[i] - ph)
    def since(s, i, t): return t % s.per[i]

LOW = Row(10, 12, 1560, 470, ((238, 128, 150), (240, 214, 112)))           # 和音（桃→黄）
TOP = Row(8, 8, 930, 430, ((132, 196, 196), (176, 170, 232)))              # 旋律（青緑→薄紫）
GL = T.glow(46); GLS = T.glow(22); LCOL = np.array([1.0, .93, .80], np.float32)
BG = CW.BG

def draw_row(buf, r, t):
    for i in range(r.n): T.paste(buf, r.pil[i], int(r.x(i) - r.pil[i].shape[1] / 2), int(r.pady - r.pil[i].shape[0]), .24)
    ST = []
    for i in range(r.n):
        e_ = r.since(i, t); dip = 6 * math.exp(-e_ / .07) * math.sin(math.pi * min(1, e_ / .14)) if e_ < .4 else 0.0; ST.append((e_, dip, r.y(i, t)))
    y0 = int(r.pady - r.hmax - 80); lm = np.zeros((r.pady + 30 - y0, W), np.uint8)
    pts = np.array([[r.x(i) * 16, (r.pady + ST[i][1] - ST[i][2] - r.rb - y0) * 16] for i in range(r.n)], np.float64).round().astype(np.int32)
    cv2.polylines(lm, [pts], False, 255, 3, cv2.LINE_AA, 4); lf = lm.astype(np.float32) / 255; lg = cv2.GaussianBlur(lf, (0, 0), 7)
    reg = buf[y0:r.pady + 30]; reg[:] = 1 - (1 - reg) * (1 - (lg * .34)[..., None] * LCOL); reg[:] = reg * (1 - (lf * .82)[..., None]) + LCOL * (lf * .82)[..., None]
    for i in range(r.n):
        x = r.x(i); e_, dip, y = ST[i]
        if e_ < .6: T.add_glow(buf, GL, x, r.pady + 6 + dip, r.cols[i], .5 * math.exp(-e_ / .16))
        T.paste(buf, r.pad[i], int(x - r.pad[i].shape[1] / 2), int(r.pady + dip))
        k = 1 - .16 * math.exp(-e_ / .045) if e_ < .25 else 1.0
        sp = r.spr[i] if k > .995 else CW.squash(r.spr[i], k)
        T.add_glow(buf, GLS, x, r.pady + dip - y - r.rb, r.cols[i], .10); T.blit(buf, sp, x, r.pady + dip - y - sp.shape[0] / 2 + 4)

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); ci = chord_at(t); tn = ctones(ci); mm = mel_at(t)
    draw_row(buf, TOP, t); draw_row(buf, LOW, t)
    names = ["C", "G", "Am", "Em", "F", "C", "F", "G"]
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 150), T.tr("カノン進行を、2段のボールで鳴らすと？", "Pachelbel's Canon on two rows of balls?"), 60, 990, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 228), T.tr("上の段は旋律、下の段は和音", "Top row: melody. Bottom row: chords"), 46, 990, INK, bold=False)
        d.text((W / 2, TOP.pady + 62), T.tr(f"旋律の音  {NOTE[mm % 12]}", f"Melody note: {NOTE[mm % 12]}"), font=T.fnt(38), fill=(200, 232, 228, 255), anchor="mm")
        for i in range(LOW.n): d.text((LOW.x(i), LOW.pady + 66), NOTE[tn[i] % 12], font=T.fnt(36), fill=(236, 226, 210, 255), anchor="mm")
        d.text((W / 2, LOW.pady + 128), T.tr(f"いまの和音  {names[ci]}", f"Now: {names[ci]}"), font=T.fnt(36, False), fill=(214, 200, 180, 255), anchor="mm")
        tc = t % CYC; cap = None; a = 255
        if 8.7 <= tc < 10.4: cap = T.tr("上も下も、1つおきにそろった", "Every other ball lines up, top and bottom"); a = int(255 * min(1, (tc - 8.7) / .25))
        if tc >= CYC - .15 or tc < 1.2: cap = T.tr("18秒で、上も下も全部そろった", "18 s: both rows land together"); a = 255 if tc < 1.2 else int(255 * min(1, (tc - CYC + .15) / .15))
        if cap: T.fit_text(d, (W / 2, 1790), cap, 50, 990, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1868), T.tr("上 8〜15回、下 12〜21回。どの玉も18秒でちょうど整数回はねる", "Top 8–15, bottom 12–21 bounces: every ball fits 18 s exactly"), 30, 990, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)

def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    for (t, i) in LOW.ev: a.note(t, ctones(chord_at(t))[i], vel=.6 + .22 * (1 - i / LOW.n), pan=.15 + .7 * i / (LOW.n - 1), mat=CW.MATS3[i % 4])
    under = K.pad([(r + 10, r + 22, f5 + 10) for (r, t3, f5) in K.CANON], CHL, DUR + .5, .03)[: int(T.SR * DUR)]
    a.write(path, room=(.14, 1.1), under=under)
    import pleasant as P                                                  # 上の段：着地のたびに、いまの旋律の音（マリンバ、少し小さめ）
    w = wave.open(path); ch = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, ch) / 32768; w.close()
    if ch == 1: x = np.repeat(x, 2, 1)
    cache = {}
    for (t, i) in TOP.ev:
        m = mel_at(t)
        if m not in cache: tone = P.tone(m, "marimba_s", .7).astype(np.float32); L = min(len(tone), int(.9 * T.SR)); tone = tone[:L].copy(); tone[-int(.05 * T.SR):] *= np.linspace(1, 0, int(.05 * T.SR), dtype=np.float32); cache[m] = tone
        tone = cache[m]; s0 = int(t * T.SR); k = min(len(tone), len(x) - s0); pan = .2 + .6 * i / (TOP.n - 1); g = .16 + .06 * (1 - i / TOP.n)
        if k > 0: x[s0:s0 + k, 0] += tone[:k] * g * math.cos(pan * math.pi / 2) * 1.4; x[s0:s0 + k, 1] += tone[:k] * g * math.sin(pan * math.pi / 2) * 1.4
    x *= .9 / max(.9, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_chord2row", exist_ok=True)
    if cmd == "stills": print(T.stills(NF, make_frame, "build_chord2row/s", at=(.01, 4.5 / DUR, 9.2 / DUR, 14 / DUR, 17.95 / DUR, 27.2 / DUR))); sys.exit()
    out = f"output/chord2row1_{T.LANG}.mp4"; audio("build_chord2row/a.wav"); T.encode(NF, make_frame, "build_chord2row/a.wav", out); print(out)
