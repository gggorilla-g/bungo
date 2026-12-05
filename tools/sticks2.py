# sticks2.py — sticks1 のちがう模様版（持ち主 12/5「これ違う模様でブラッシュアップして、登録に繋げたい」）
#   はじめの棒を4本（四角の角）にする。決まりは同じ。4本なら4倍の約280万本になりそうで、ぶつかり合って 720,680 本（1本のときの約1.03倍）にしかならない＝驚き
#   最後は「次は何本からはじめる？」とコメントを呼ぶ。ループ：最後はまん中へ飛びこみ、最初の4本に戻る
# 元：sticks.py — 1本の棒の両はしに、直角の棒をつぎ足す。これを1,024回くり返すと何本になる？（縦のショート）
#   持ち主 12/2：画面収録（1本の棒が 1,024 回で 699,051 本に増える動画）を見せて「このかんじ」。まねるのは仕組みと見え方だけ
#   決まり（つまようじの数列。OEIS A139250）：棒の「空いているはし」（ほかの棒にさわっていないはし）の全部に、直角の棒をまん中でつぎ足す。これが1回
#           本数は 1, 3, 7, 11, 15, 23, 35, 43 …。2 の何乗の回（2, 4, 8 … 1,024）で、形がきれいな四角に戻る。1,024回で 699,051 本
#   見せ方：はじめの4回はゆっくり（決まりを見せる）。そのあと 1.9 秒ごとに回数が2倍。引きながら最後まで。色は回数で変わる（黄 → 緑 → 青 → 紫）
#   音：1回＝1音（録音のマリンバ。カノン進行の和音の音。回が進むほど高く）。速くなったら 1秒14音まで。四角に戻る回（2の何乗）だけ、低い音を足す
#   python3 tools/sticks.py [info|stills|all]   LANG_OUT=en で英語
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
R = 1024; SLOW, DBL = .6, 1.9; T_FAST = 4 * SLOW; T_END = T_FAST + 8 * DBL; HOLD = 3.2; DUR = T_END + HOLD; NF = int(DUR * FPS)
CX, CY = 540.0, 1086.0

SEEDS = [(-3, -3), (3, -3), (-3, 3), (3, 3)]; OFF = 3; S0 = 528.0 / (1.6 + OFF)   # 12/6「もっと画面いっぱいにおっきくなっていい」：440→528（横幅いっぱい）
def simulate():
    """回ごとの棒（まん中の点・向き・親の棒から見て外向きの符号）。格子の点ごとに「さわっている棒の数」を数え、1 のはしだけが空いている"""
    G = 2 * (R + 12) + 1; O = R + 12; cnt = np.zeros((G, G), np.int16); rounds = []
    c = np.array(SEEDS, np.int32); sg = np.zeros(len(SEEDS), np.float32); vert = True
    for n in range(1, R + 1):
        d = np.array([0, 1] if vert else [1, 0], np.int32); e = np.concatenate([c + d, c - d]); es = np.concatenate([np.ones(len(c), np.float32), -np.ones(len(c), np.float32)])
        for p in (c, e): np.add.at(cnt, (p[:, 0] + O, p[:, 1] + O), 1)
        rounds.append((c, vert, sg))
        m = cnt[e[:, 0] + O, e[:, 1] + O] == 1; c = e[m]; sg = es[m]; vert = not vert
    return rounds
RD = simulate(); CNT = np.cumsum([len(x[0]) for x in RD]); assert CNT[-1] == 720680 and list(CNT[:8]) == [4, 12, 28, 44, 60, 84, 104, 120], CNT[:8]

# ---------- 動き。持ち主 12/2「もっと動きにリズムつけて。棒が伸びる感じものっぺりしてる」→ 拍で止める版は「そういうことじゃない」（12/3） ----------
#   見せてもらった収録をコマで見直した：新しい棒は、まん中から伸びるのではなく、親の棒の先から2本にたたまれて出て、左右にパカッと開く（Y の形 → T の形）。
#   時間の流れは止めない（はじめの4回はゆっくり、そのあと 1.9 秒ごとに回数が2倍）。四角に戻る回（2の何乗）だけ、全体が白く光る
#   12/3「動きとかタイミングはトレースして、あとは工夫して」→ 収録の本数の字が変わる時刻を1コマずつ測って写した（下の表）。色・字・音はこちらで決める
#   測った結果：2〜8回めは約0.53秒に1回、9〜16回めは約0.19秒、17〜32回めは約0.094秒、そこから先は 0.73 秒ごとに回数が2倍。＝2の何乗の回でテンポが一段上がる
_A = [0, .33, .83, 1.39, 1.91, 2.64, 3.16, 3.70, 3.89, 4.08, 4.29, 4.48, 4.67, 4.86, 5.05, 5.26]
A = np.array(_A + [5.26 + .094 * k for k in range(1, 17)] + [6.764 + .7272 * math.log2(n / 32) for n in range(33, R + 1)])   # A[n-1]＝n回めの棒が出はじめる時刻
T_END = float(A[-1]); T_DIVE = T_END + .7; DIVE = 1.7; DUR = T_DIVE + DIVE; NF = int(DUR * FPS)
#   12/3「驚きがない」→ 収録に無い2つを足す：(1) 問いを「100万本をこえる？」の二択にする（答えは「こえない」。倍々に見えて 699,051 本） (2) 最後に、出来上がった絵のまん中へ飛びこむ。
#   そこには最初の1本がそのまま残っていて、ほかの棒が消えると最初のコマに戻る（切れ目のないループ）
def t_of(n): return float(A[min(max(n, 1), R) - 1])
def eback(u, c=2.6): u = min(max(u, 0), 1); return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
P2T = [t_of(2 ** k) + .2 for k in range(1, 6)] + [t_of(2 ** k) for k in range(6, 11)]
def hsv(h, s, v): c = cv2.cvtColor(np.uint8([[[int(h * 179) % 180, int(s * 255), int(v * 255)]]]), cv2.COLOR_HSV2RGB)[0, 0]; return np.array(c, np.float32) / 255
COL = [hsv(.14 + .68 * (math.log2(n) / 10) ** 1.15, .66, 1.0) for n in range(1, R + 1)]   # 黄 → 緑 → 青 → 紫
SEG = []                                                                                                          # 回ごとの線分（格子の座標）
DV, OV = [], []                                                                                                   # 棒の向き／親から見た外向き（開く動きに使う）
for c, v, sg in RD:
    d = np.array([0, 1] if v else [1, 0], np.float32); cf = c.astype(np.float32); SEG.append(np.stack([cf - d, cf + d], 1)); DV.append(d); OV.append(sg[:, None] * np.array([1, 0] if v else [0, 1], np.float32))

# ---------- 引いたとき用の下絵（格子1つ＝2ピクセル。回が進むたびに描き足す） ----------
MS = 2; MG = MS * 2 * (R + 12) + 1; MO = MS * (R + 12); _m = dict(n=0, img=np.zeros((MG, MG, 3), np.uint8))
def master(n):
    if n < _m["n"]: _m["n"] = 0; _m["img"][:] = 0
    for k in range(_m["n"], n):
        c, v, _ = RD[k]; col = (COL[k] * 255).astype(np.uint8); x = c[:, 0] * MS + MO; y = c[:, 1] * MS + MO
        for o in range(-MS, MS + 1):
            if v: _m["img"][y + o, x] = col
            else: _m["img"][y, x + o] = col
    _m["n"] = n; return _m["img"]

def notes():
    CL = DUR / 8; out = []; last = -9                                                         # 1周でカノン進行をちょうど1回
    for n in range(1, R + 1):
        t = t_of(n) + (.12 if n <= 16 else 0); p2 = n >= 2 and (n & (n - 1)) == 0                 # 開ききる所で鳴る
        if t - last < 1 / 14 and not p2: continue
        last = t; u = math.log2(n) / 10; tones = K.canon_tones(int(t // CL) % 8, 57, 93); mm = tones[int(round((.12 + .88 * u) * (len(tones) - 1)))]
        out.append((t, mm, .5 + .2 * u + (.12 if p2 else 0), .5))
        if p2 and n >= 8: lo = K.canon_tones(int(t // CL) % 8, 38, 52); out.append((t, lo[0], .8, .5))
    for j in range(int(DIVE * 12)):                                                           # 飛びこむ所：高い音から下りてくる
        t = T_DIVE + .1 + j / 12; u = 1 - j / (DIVE * 12 - 1); tones = K.canon_tones(int(t // CL) % 8, 57, 93); out.append((t, tones[int(round((.12 + .88 * u) * (len(tones) - 1)))], .4 + .2 * u, .5))
    return [x for x in out if x[0] < DUR - .12]
def audio(path):
    import pleasant as Pl
    mix = Pl.Mix(DUR); N_ = mix.N
    for t, m, v, pn in notes():
        x = Pl.tone(m, "marimba_s", v).astype(np.float64); x = x * np.exp(-np.arange(len(x)) / (SR * (.6 if m < 56 else .22))); i = int(t * SR); g = .5 * v ** 1.3; k = min(len(x), N_ - i)
        if k > 0: mix.st[i:i + k, 0] += x[:k] * g * .707; mix.st[i:i + k, 1] += x[:k] * g * .707
    return mix.write(path, dur=DUR)

BG = T.background(center=(CX, CY)); GL = T.glow(26)
Q1 = T.tr("1本なら、1,024回で約70万本", "From 1 stick: about 700,000"); Q2 = T.tr("4本からなら、4倍の280万本？", "From 4 sticks: 4 times as many?"); ANS = T.tr("72万本。ほとんど増えない", "720,680. Barely more"); MID = T.tr("次は何本からはじめる？ コメントで", "How many sticks next? Comment")
EXT = np.maximum.accumulate([float(np.abs(x).max()) for x in SEG])   # 回ごとの形の半幅（格子の単位、それまでの最大）
ALLSEG = np.concatenate(SEG); ALLK = np.concatenate([np.full(len(x), k, np.int32) for k, x in enumerate(SEG)]); ALLC = ALLSEG.mean(1); QB = (np.log2(ALLK + 1) * 6).astype(np.int32)
def make_frame(fi):
    fi = fi % NF; t = fi / FPS; mr = int(np.searchsorted(A, t, side="right")); nxt = float(A[mr]) if mr < R else T_END + .3; ud = min(.24, .9 * (nxt - float(A[mr - 1])))   # mr＝いま出てきている回
    fr = min(1, (t - float(A[mr - 1])) / ud); n = mr if fr >= 1 else mr - 1; grow = fr < 1 and ud > 2.5 / FPS; rd = ud
    if not grow or mr == 1: n = mr; fr = 1; grow = False
    u = eback(fr, 1.5) if ud > .15 else eback(fr, .8) if ud > .06 else fr                          # 開き具合（1 で直角。ゆっくりの間は少し行きすぎて戻る）
    r = (mr - 1) + (1 - (1 - fr) ** 2); ext = EXT[max(mr - 2, 0)] + (EXT[mr - 1] - EXT[max(mr - 2, 0)]) * fr; s = min(S0, 520.0 / (ext + 1.0)); pt = max([x for x in P2T if x <= t], default=-9); flash = math.exp(-(t - pt) / .16) if t - pt < 1 else 0   # s：12/6「もっと画面いっぱいに」→ 形のじっさいの半幅（EXT）から、いつも横幅いっぱい（半幅 520px）になるように
    buf = BG.copy(); add = np.zeros((H, W, 3), np.float32); ctr = np.array([CX, CY], np.float32); dive = t >= T_DIVE; keep = 1.0
    if dive:                                                                                 # まん中へ飛びこむ
        ud_ = (t - T_DIVE) / DIVE; e = ud_ * ud_ * (3 - 2 * ud_); s = s * (S0 / s) ** e; keep = min(1, (DUR - t) / .32); flash = 0
    if dive and s >= MS:
        hx = W / 2 / s + 1.5; hy = 1150 / s + 1.5; sel = np.nonzero((np.abs(ALLC[:, 0]) < hx) & (np.abs(ALLC[:, 1]) < hy))[0]; th = max(3, int(round(s * .11))); qs = QB[sel]
        for q in np.unique(qs):
            ii = sel[qs == q]; kk = int(ALLK[ii[0]]); col = COL[kk] * (1.0 if kk == 0 else keep)
            pts = np.round((ALLSEG[ii] * s + ctr) * 16).astype(np.int32); cv2.polylines(add, list(pts), False, tuple(float(v) for v in col), th, cv2.LINE_AA, 4)
        if s > 30:
            for pp in SEG[0].reshape(-1, 2): T.add_glow(buf, GL, CX + pp[0] * s, CY + pp[1] * s, tuple(int(v * 255) for v in COL[0]), .35 * (1 - keep)); cv2.circle(add, (int((CX + pp[0] * s) * 16), int((CY + pp[1] * s) * 16)), int(max(4, s * .09) * 16), tuple(float(v * (1 - keep)) for v in (1, 1, .96)), -1, cv2.LINE_AA, 4)
    elif s >= MS:                                                                              # 寄り：線で描く
        th = max(3, int(round(s * .11)))
        for k in range(n):
            col = COL[k] + (1 - COL[k]) * .6 * flash
            pts = np.round((SEG[k] * s + ctr) * 16).astype(np.int32); cv2.polylines(add, list(pts), False, tuple(float(v) for v in col), th, cv2.LINE_AA, 4)
        if grow:                                                                             # いま出てきている回：たたまれて出て、左右に開く
            col = COL[n] + (1 - COL[n]) * .55 * (1 - fr); c = RD[n][0].astype(np.float32)
            if n == 0: f = fr; tri = np.stack([c - DV[0] * f, c, c + DV[0] * f], 1)
            else: th_ = u * math.pi / 2; a = math.cos(th_) * OV[n]; b = math.sin(th_) * DV[n]; tri = np.stack([c + a + b, c, c + a - b], 1)
            pts = np.round((tri * s + ctr) * 16).astype(np.int32); cv2.polylines(add, list(pts), False, tuple(float(v) for v in col), th, cv2.LINE_AA, 4)
        if s > 30 and n >= 1:                                                                # 空いているはし＝次に棒が出る所（玉）
            for p in SEG[n - 1].reshape(-1, 2): T.add_glow(buf, GL, CX + p[0] * s, CY + p[1] * s, tuple(int(v * 255) for v in COL[n - 1]), .35); cv2.circle(add, (int((CX + p[0] * s) * 16), int((CY + p[1] * s) * 16)), int(max(4, s * .09) * 16), (1, 1, .96), -1, cv2.LINE_AA, 4)
    else:                                                                                    # 引き：下絵を縮める
        m = master(n); hw = int(math.ceil(W / 2 / s * MS)) + 2; hh = int(math.ceil(700 / s * MS)) + 2; x0, x1 = max(0, MO - hw), min(MG, MO + hw + 1); y0, y1 = max(0, MO - hh), min(MG, MO + hh + 1)
        crop = m[y0:y1, x0:x1]; k = s / MS; ow, oh = max(1, int(round(crop.shape[1] * k))), max(1, int(round(crop.shape[0] * k)))
        sm = cv2.resize(crop, (ow, oh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; cov = cv2.resize((crop.max(2) > 0).astype(np.float32), (ow, oh), interpolation=cv2.INTER_AREA)[..., None]
        sm = sm / np.maximum(cov, 1e-3) * np.clip(cov * max(2.6, 1.6 * (MS / s) ** .9), 0, 1) ** .6 * .95   # 持ち主 12/5「途中から明らかに暗くなるのが残念」：引いた所も寄りと同じ明るさに            # 色は回の色のまま、明るさだけ「棒のこみ具合」で決める（白く飛ばさない）
        px = int(round(CX - (MO - x0) * k)); py = int(round(CY - (MO - y0) * k)); xa, ya = max(0, px), max(0, py); xb, yb = min(W, px + ow), min(H, py + oh); add[ya:yb, xa:xb] = sm[ya - py:yb - py, xa - px:xb - px]
    if s < MS: add *= 1 + .6 * flash
    if dive:                                                                                 # 字の後ろを暗くする（絵が画面いっぱいになるので）
        yy = np.arange(H, dtype=np.float32); sh = np.clip((600 - yy) / 110, 0, 1) + np.clip((yy - 1560) / 90, 0, 1) * np.clip((1760 - yy) / 60, 0, 1); add *= (1 - .88 * np.clip(sh, 0, 1) * min(1, (t - T_DIVE) / .3) * min(1, keep * 2 + .0))[:, None, None]
    add = np.clip(add, 0, 1); gq = 1.0 if s >= MS else .75; gl = (cv2.GaussianBlur(add, (0, 0), 5) * .45 + cv2.GaussianBlur(add, (0, 0), 18) * .25) * gq; buf = 1 - (1 - buf) * (1 - np.clip(add + gl, 0, 1))
    done = t >= T_END; shown = mr; cnt = int(CNT[shown - 1]) if shown >= 1 else 0; lv = 0 if shown < 2 else int(math.log2(shown)); pop = int(12 * flash); fade = 1; cnt = cnt if (not dive or keep > .5) else 1; lv = lv if (not dive or keep > .5) else 0; shown = shown if (not dive or keep > .5) else 1
    def draw(d):
        T.fit_text(d, (W / 2, 168), Q1, 46, 840, (244, 244, 250, 255)); T.fit_text(d, (W / 2, 240), Q2, 58, 840, (255, 226, 122, 255))
        c = (255, 226, 122, 255) if (done and cnt > 1) else (244, 244, 250, 255); d.text((W / 2, 348), f"{cnt:,}", font=T.fnt((96 if done else 84) + pop), fill=c, anchor="mm")
        d.text((W / 2, 418), "STICKS", font=T.fnt(26, False), fill=(170, 176, 200, 255), anchor="mm")
        for k in range(10):                                                                  # 目盛り：回数が2倍になるたびに1つ
            x = W / 2 - 4.5 * 34 + k * 34; on = k < lv; d.rectangle([x - 11, 448, x + 11, 460], fill=(255, 226, 122, 255) if on else (58, 60, 82, 255))
        if done and (not dive or keep > .5): T.fit_text(d, (W / 2, 520), ANS if t < T_DIVE + .5 else MID, 50, 840, (255, 226, 122, 255))
        d.text((W / 2, 1668), f"ROUND {max(shown, 0):,}", font=T.fnt(44), fill=(196, 202, 224, 255), anchor="mm")
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)
    return out if fade >= 1 else (out.astype(np.float32) * fade).astype(np.uint8)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_sticks2", exist_ok=True)
    if cmd == "info":
        nt = notes(); ts = np.array([x[0] for x in nt]); print("長さ", round(DUR, 1), "／ 音", len(nt), "／ 1秒ごと", list(np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0])); print("本数", [int(CNT[k - 1]) for k in (1, 2, 4, 8, 16, 64, 256, 1024)]); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [.3, 1.5, 2.6, 5, 9, 13, 16, T_END + 1]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_sticks2/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        print("ok"); sys.exit()
    os.makedirs("output", exist_ok=True); out = f"output/sticks2_{T.LANG}.mp4"; wav = f"build_sticks2/a_{T.LANG}.wav"; audio(wav); T.encode(NF, make_frame, wav, out); print(out, round(DUR, 1), "秒")
