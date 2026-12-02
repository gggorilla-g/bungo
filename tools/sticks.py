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

def rnd(t):
    """時刻 → 回（小数つき。1.0 で1本めが出来上がる）"""
    if t < T_FAST: return t / SLOW
    return min(R, 4 * 2 ** ((t - T_FAST) / DBL))
def t_of(n): return n * SLOW if n <= 4 else T_FAST + DBL * math.log2(n / 4)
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
    out = []; last = -9
    for n in range(1, R + 1):
        t = t_of(n); p2 = n >= 2 and (n & (n - 1)) == 0
        if t - last < 1 / 14 and not p2: continue
        last = t; u = math.log2(n) / 10; tones = K.canon_tones(int(t // 2.4) % 8, 57, 93); m = tones[int(round((.12 + .88 * u) * (len(tones) - 1)))]
        out.append((t, m, .5 + .2 * u + (.12 if p2 else 0), .5))
        if p2: lo = K.canon_tones(int(t // 2.4) % 8, 38, 52); out.append((t, lo[0], .8, .5))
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
    fi = fi % NF; t = fi / FPS; r = rnd(t); n = min(R, int(r)); fr = r - n; grow = n < R and (t_of(n + 1) - t_of(max(n, 0) or 0) if n else SLOW) > 3 / FPS   # いま伸びている途中の回を描くか
    ext = max(1.6, r + 1.4); s = min(150.0, 440.0 / ext); buf = BG.copy(); add = np.zeros((H, W, 3), np.float32)
    if s >= MS:                                                                              # 寄り：線で描く
        th = max(1, int(round(s * .075)))
        for k in range(n + (1 if grow else 0)):
            sg = SEG[k]
            if k == n: f = min(1, fr * 1.5); mid = sg.mean(1, keepdims=True); sg = mid + (sg - mid) * f
            pts = np.round((sg * s + np.array([CX, CY], np.float32)) * 16).astype(np.int32); cv2.polylines(add, list(pts), False, tuple(float(v) for v in COL[k]), th, cv2.LINE_AA, 4)
        if s > 30 and n >= 1:                                                                # 空いているはし＝次に棒がつく所（玉）
            for k in (n - 1,):
                for p in SEG[k].reshape(-1, 2): T.add_glow(buf, GL, CX + p[0] * s, CY + p[1] * s, tuple(int(v * 255) for v in COL[k]), .35); cv2.circle(add, (int((CX + p[0] * s) * 16), int((CY + p[1] * s) * 16)), int(max(4, s * .09) * 16), (1, 1, .96), -1, cv2.LINE_AA, 4)
    else:                                                                                    # 引き：下絵を縮める
        m = master(n); hw = int(math.ceil(W / 2 / s * MS)) + 2; hh = int(math.ceil(700 / s * MS)) + 2; x0, x1 = max(0, MO - hw), min(MG, MO + hw + 1); y0, y1 = max(0, MO - hh), min(MG, MO + hh + 1)
        crop = m[y0:y1, x0:x1]; k = s / MS; ow, oh = max(1, int(round(crop.shape[1] * k))), max(1, int(round(crop.shape[0] * k)))
        sm = cv2.resize(crop, (ow, oh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; cov = cv2.resize((crop.max(2) > 0).astype(np.float32), (ow, oh), interpolation=cv2.INTER_AREA)[..., None]
        sm = sm / np.maximum(cov, 1e-3) * np.clip(cov * min(2.4, (MS / s) ** .9), 0, 1) ** .85 * .92            # 色は回の色のまま、明るさだけ「棒のこみ具合」で決める（白く飛ばさない）
        px = int(round(CX - (MO - x0) * k)); py = int(round(CY - (MO - y0) * k)); xa, ya = max(0, px), max(0, py); xb, yb = min(W, px + ow), min(H, py + oh); add[ya:yb, xa:xb] = sm[ya - py:yb - py, xa - px:xb - px]
    add = np.clip(add, 0, 1); gq = 1.0 if s >= MS else .3; gl = (cv2.GaussianBlur(add, (0, 0), 5) * .45 + cv2.GaussianBlur(add, (0, 0), 18) * .25) * gq; buf = 1 - (1 - buf) * (1 - np.clip(add + gl, 0, 1))
    done = t >= T_END; cnt = int(CNT[n - 1]) if n >= 1 else 0; lv = 0 if n < 2 else int(math.log2(n)); fade = min(1, t / .25, (DUR - t) / .3)
    def draw(d):
        T.fit_text(d, (W / 2, 168), Q1, 46, 840, (244, 244, 250, 255)); T.fit_text(d, (W / 2, 240), Q2, 58, 840, (255, 226, 122, 255))
        c = (255, 226, 122, 255) if done else (244, 244, 250, 255); d.text((W / 2, 348), f"{cnt:,}", font=T.fnt(96 if done else 84), fill=c, anchor="mm")
        d.text((W / 2, 418), "STICKS", font=T.fnt(26, False), fill=(170, 176, 200, 255), anchor="mm")
        for k in range(10):                                                                  # 目盛り：回数が2倍になるたびに1つ
            x = W / 2 - 4.5 * 34 + k * 34; on = k < lv; d.rectangle([x - 11, 448, x + 11, 460], fill=(255, 226, 122, 255) if on else (58, 60, 82, 255))
        d.text((W / 2, 1668), f"ROUND {max(n, 0):,}", font=T.fnt(44), fill=(196, 202, 224, 255), anchor="mm")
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
