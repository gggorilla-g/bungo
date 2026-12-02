# sticks.py — 1本の棒の両はしに、直角の棒をつぎ足す。これを1,024回くり返すと何本になる？（縦のショート）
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
CX, CY = 540.0, 1040.0

def simulate():
    """回ごとの棒（まん中の点と向き）。格子の点ごとに「さわっている棒の数」を数え、1 のはしだけが空いている"""
    G = 2 * (R + 3) + 1; O = R + 3; cnt = np.zeros((G, G), np.int16); rounds = []
    c = np.array([[0, 0]], np.int32); vert = True
    for n in range(1, R + 1):
        d = np.array([0, 1] if vert else [1, 0], np.int32); e = np.concatenate([c + d, c - d])
        for p in (c, e): np.add.at(cnt, (p[:, 0] + O, p[:, 1] + O), 1)
        rounds.append((c, vert))
        ex = e[cnt[e[:, 0] + O, e[:, 1] + O] == 1]; c = np.unique(ex, axis=0); vert = not vert
    return rounds
RD = simulate(); CNT = np.cumsum([len(c) for c, v in RD]); assert CNT[-1] == 699051 and list(CNT[:8]) == [1, 3, 7, 11, 15, 23, 35, 43], CNT[:8]

# ---------- 拍（動きのリズム）。持ち主 12/2「もっと動きにリズムつけて。棒が伸びる感じものっぺりしてる」 ----------
#   はじめの4回：0.6秒に1回。棒は頭の 0.26 秒で勢いよく伸びて少し行きすぎ、戻って止まる
#   そのあと：回数が2倍になる 1.9 秒を「タン・タ・タ・タン・タ・タ・タン・タン」の8拍に割る。拍の頭でまとめて増えて、残りは止まる。2倍ちょうどの拍は大きく
PAT = [2, 1, 1, 2, 1, 1, 2, 2]; STEPS = [((k - 1) * SLOW, k, k == 2 or k == 4) for k in range(1, 5)]          # (拍の時刻, その拍で着く回, 2の何乗か)
for d_ in range(8):
    cum = 0
    for j, w in enumerate(PAT):
        n_ = int(round(4 * 2 ** (d_ + (j + 1) / 8))); tt = T_FAST + DBL * (d_ + cum / sum(PAT)); cum += w
        if n_ > STEPS[-1][1]: STEPS.append((tt, n_, j == 7))                               # 回が増えない拍は休み
ST_T = np.array([x[0] for x in STEPS])
def eo(u): u = min(max(u, 0), 1); return 1 - (1 - u) ** 3
def eback(u): u = min(max(u, 0), 1); c = 2.2; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
def beat(t):
    """→ (いまの拍の番号, 拍の頭からの秒, 前の拍の回, この拍の回, 伸びの進み 0〜1)"""
    i = int(np.searchsorted(ST_T, t, side="right")) - 1; i = min(max(i, 0), len(STEPS) - 1); t0, n1, big = STEPS[i]; n0 = STEPS[i - 1][1] if i else 0; nxt = STEPS[i + 1][0] if i + 1 < len(STEPS) else t0 + .5
    return i, t - t0, n0, n1, min(1, (t - t0) / min(.26, .6 * (nxt - t0)))
def scale_at(n): return min(150.0, 440.0 / max(1.6, n + 1.4))
def hsv(h, s, v): c = cv2.cvtColor(np.uint8([[[int(h * 179) % 180, int(s * 255), int(v * 255)]]]), cv2.COLOR_HSV2RGB)[0, 0]; return np.array(c, np.float32) / 255
COL = [hsv(.14 + .68 * (math.log2(n) / 10) ** 1.15, .66, 1.0) for n in range(1, R + 1)]   # 黄 → 緑 → 青 → 紫
SEG = []                                                                                                          # 回ごとの線分（格子の座標）
for c, v in RD:
    d = np.array([0, 1] if v else [1, 0], np.float32); cf = c.astype(np.float32); SEG.append(np.stack([cf - d, cf + d], 1))

# ---------- 引いたとき用の下絵（格子1つ＝2ピクセル。回が進むたびに描き足す） ----------
MS = 2; MG = MS * 2 * (R + 3) + 1; MO = MS * (R + 3); _m = dict(n=0, img=np.zeros((MG, MG, 3), np.uint8))
def master(n):
    if n < _m["n"]: _m["n"] = 0; _m["img"][:] = 0
    for k in range(_m["n"], n):
        c, v = RD[k]; col = (COL[k] * 255).astype(np.uint8); x = c[:, 0] * MS + MO; y = c[:, 1] * MS + MO
        for o in range(-MS, MS + 1):
            if v: _m["img"][y + o, x] = col
            else: _m["img"][y, x + o] = col
    _m["n"] = n; return _m["img"]

def notes():
    out = []
    for i, (t, n, big) in enumerate(STEPS):
        u = math.log2(n) / 10; tones = K.canon_tones(int(t // 2.4) % 8, 57, 93); m = tones[int(round((.12 + .88 * u) * (len(tones) - 1)))]; long_ = i < 4 or big or (i + 1 < len(STEPS) and STEPS[i + 1][0] - t > .2)
        out.append((t, m, (.62 if long_ else .46) + .14 * u + (.1 if big else 0), .5))
        if big: lo = K.canon_tones(int(t // 2.4) % 8, 38, 52); out.append((t, lo[0], .82, .5))
    return out
def audio(path):
    import pleasant as Pl
    mix = Pl.Mix(DUR); N_ = mix.N
    for t, m, v, pn in notes():
        x = Pl.tone(m, "marimba_s", v).astype(np.float64); x = x * np.exp(-np.arange(len(x)) / (SR * (.6 if m < 56 else .22))); i = int(t * SR); g = .5 * v ** 1.3; k = min(len(x), N_ - i)
        if k > 0: mix.st[i:i + k, 0] += x[:k] * g * .707; mix.st[i:i + k, 1] += x[:k] * g * .707
    return mix.write(path, dur=DUR)

BG = T.background(center=(CX, CY)); GL = T.glow(26)
Q1 = T.tr("棒のはしに、直角の棒をつぎ足す", "Add a stick across every open end"); Q2 = T.tr("1,024回やると、何本？", "After 1,024 rounds: how many?")
def make_frame(fi):
    fi = fi % NF; t = fi / FPS; bi, bt, n0, n1, u = beat(t); big = STEPS[bi][2]; slow = n1 <= 4
    if slow: n = n0; fr = eback(u); grow = True
    else: n = n0 + int(round((n1 - n0) * eo(u))); fr = 0; grow = False
    punch = (.09 if big else .04) * math.exp(-bt / .09); s = (scale_at(n0) + (scale_at(n1) - scale_at(n0)) * eo(u)) * (1 + punch); flash = math.exp(-bt / .12)
    buf = BG.copy(); add = np.zeros((H, W, 3), np.float32)
    if s >= MS:                                                                              # 寄り：線で描く
        th = max(1, int(round(s * .075)))
        for k in range(n + (1 if grow else 0)):
            sg = SEG[k]
            col = COL[k]
            if k == n: mid = sg.mean(1, keepdims=True); sg = mid + (sg - mid) * fr; col = col + (1 - col) * .7
            elif k >= n0 and not slow: col = col + (1 - col) * .75 * flash                  # いま増えた分は白く光ってから色に落ちる
            pts = np.round((sg * s + np.array([CX, CY], np.float32)) * 16).astype(np.int32); cv2.polylines(add, list(pts), False, tuple(float(v) for v in col), th, cv2.LINE_AA, 4)
        if s > 30 and (n >= 1 or u >= 1) and (not grow or u >= 1):                                                                # 空いているはし＝次に棒がつく所（玉）
            for k in ((n if (grow and u >= 1) else n - 1),):
                for p in SEG[k].reshape(-1, 2): T.add_glow(buf, GL, CX + p[0] * s, CY + p[1] * s, tuple(int(v * 255) for v in COL[k]), .35); cv2.circle(add, (int((CX + p[0] * s) * 16), int((CY + p[1] * s) * 16)), int(max(4, s * .09) * 16), (1, 1, .96), -1, cv2.LINE_AA, 4)
    else:                                                                                    # 引き：下絵を縮める
        m = master(n); hw = int(math.ceil(W / 2 / s * MS)) + 2; hh = int(math.ceil(700 / s * MS)) + 2; x0, x1 = max(0, MO - hw), min(MG, MO + hw + 1); y0, y1 = max(0, MO - hh), min(MG, MO + hh + 1)
        crop = m[y0:y1, x0:x1]; k = s / MS; ow, oh = max(1, int(round(crop.shape[1] * k))), max(1, int(round(crop.shape[0] * k)))
        sm = cv2.resize(crop, (ow, oh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; cov = cv2.resize((crop.max(2) > 0).astype(np.float32), (ow, oh), interpolation=cv2.INTER_AREA)[..., None]
        sm = sm / np.maximum(cov, 1e-3) * np.clip(cov * min(2.4, (MS / s) ** .9), 0, 1) ** .85 * .92            # 色は回の色のまま、明るさだけ「棒のこみ具合」で決める（白く飛ばさない）
        px = int(round(CX - (MO - x0) * k)); py = int(round(CY - (MO - y0) * k)); xa, ya = max(0, px), max(0, py); xb, yb = min(W, px + ow), min(H, py + oh); add[ya:yb, xa:xb] = sm[ya - py:yb - py, xa - px:xb - px]
    if s < MS and big: add *= 1 + .5 * flash
    add = np.clip(add, 0, 1); gq = 1.0 if s >= MS else .3; gl = (cv2.GaussianBlur(add, (0, 0), 5) * .45 + cv2.GaussianBlur(add, (0, 0), 18) * .25) * gq; buf = 1 - (1 - buf) * (1 - np.clip(add + gl, 0, 1))
    done = t >= T_END; shown = n + (1 if (slow and grow and fr > .5) else 0); cnt = int(CNT[shown - 1]) if shown >= 1 else 0; lv = 0 if shown < 2 else int(math.log2(shown)); pop = int(14 * flash); fade = min(1, t / .25, (DUR - t) / .3)
    def draw(d):
        T.fit_text(d, (W / 2, 168), Q1, 46, 840, (244, 244, 250, 255)); T.fit_text(d, (W / 2, 240), Q2, 58, 840, (255, 226, 122, 255))
        c = (255, 226, 122, 255) if done else (244, 244, 250, 255); d.text((W / 2, 348), f"{cnt:,}", font=T.fnt((96 if done else 84) + pop), fill=c, anchor="mm")
        d.text((W / 2, 418), "STICKS", font=T.fnt(26, False), fill=(170, 176, 200, 255), anchor="mm")
        for k in range(10):                                                                  # 目盛り：回数が2倍になるたびに1つ
            x = W / 2 - 4.5 * 34 + k * 34; on = k < lv; d.rectangle([x - 11, 448, x + 11, 460], fill=(255, 226, 122, 255) if on else (58, 60, 82, 255))
        d.text((W / 2, 1668), f"ROUND {max(shown, 0):,}", font=T.fnt(44), fill=(196, 202, 224, 255), anchor="mm")
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)
    return out if fade >= 1 else (out.astype(np.float32) * fade).astype(np.uint8)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_sticks", exist_ok=True)
    if cmd == "info":
        nt = notes(); ts = np.array([x[0] for x in nt]); print("長さ", round(DUR, 1), "／ 音", len(nt), "／ 1秒ごと", list(np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0])); print("本数", [int(CNT[k - 1]) for k in (1, 2, 4, 8, 16, 64, 256, 1024)]); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [.3, 1.5, 2.6, 5, 9, 13, 16, T_END + 1]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_sticks/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        print("ok"); sys.exit()
    os.makedirs("output", exist_ok=True); out = f"output/sticks1_{T.LANG}.mp4"; wav = f"build_sticks/a_{T.LANG}.wav"; audio(wav); T.encode(NF, make_frame, wav, out); print(out, round(DUR, 1), "秒")
