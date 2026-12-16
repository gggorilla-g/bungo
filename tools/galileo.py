# galileo.py — ガリレオの坂：等間隔の棒はリズムがくずれる。1・3・5・7… に並べると、同じテンポでカノンが鳴る（オリジナル。持ち主 12/16「なんかオリジナルで」→ 案1）
#   題材：物理（坂を転がる玉は一定の割合で速くなる）＋数学（進むきょりは時間の2乗 → 間かくは 1・3・5・7…）＋音楽（カノンの旋律）
#   元の実験：ガリレオは坂に鈴（弦）を並べ、同じ間かくで鳴る置き方が 1・3・5・7… になることを確かめたと伝えられている
#   流れ：1) 棒を同じ間かくで8本 → 玉を転がすと、鳴る間かくがつまっていく  2) 棒が 1・3・5・7… の間かくへ動く → 同じテンポで鳴る
#         3) 玉を2拍おくれで3つ転がす → 同じ旋律の追いかけっこ（カノン）  4) 棒がもとの間かくへもどる（頭のコマにつながる）
#   音：玉が棒を通った瞬間だけ（木の音、MAT）。高さはカノンの旋律 ミ レ ド シ ラ ソ ラ シ
#   python3 tools/galileo.py [info|stills|sheet|all]     LANG_OUT=en で英語
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
MAT = os.environ.get("MAT", "wood")
P0 = np.array([150.0, 560.0]); P1 = np.array([940.0, 1450.0]); LEN = float(np.linalg.norm(P1 - P0)); DIR = (P1 - P0) / LEN; NRM = np.array([DIR[1], -DIR[0]])   # 坂の上と下、向き、坂から上へ離れる向き
NB = 8; RB = 34.0; BEAT = .5; UNIT = 18.0; ACC = 2 * UNIT / BEAT ** 2          # 棒の数、玉の半径、1拍、1・3・5… の「1」の長さ、坂にそった加速度
SE = np.array([UNIT * NB * NB / NB * (k + 1) for k in range(NB)])               # 等間隔（全体の長さは同じ）
SQ = np.array([UNIT * (k + 1) ** 2 for k in range(NB)])                         # 1・4・9・…（間かくは 1・3・5・…）
MEL = [76, 74, 72, 71, 69, 67, 69, 71]
TRUN = math.sqrt(2 * SQ[-1] / ACC)                                              # 1回転がす時間（どちらも 4 秒）
T1 = .9; T1E = T1 + TRUN; TMV0, TMV1 = T1E + 1.4, T1E + 3.6; T2 = TMV1 + .5; T2E = T2 + TRUN; T3 = T2E + 1.3; LAG = 2 * BEAT; T3E = T3 + TRUN + 2 * LAG
TBK0, TBK1 = T3E + 1.2, T3E + 2.9; DUR = TBK1 + .3; NF = int(round(DUR * FPS)); DUR = NF / FPS
STG = (TMV1 - TMV0 - .6) / (NB - 1)                                           # 棒は1本ずつ順に動く（動き 0.6 秒、止まった瞬間に小さく鳴る）
def bars(t):
    if t < TMV0 or t >= TBK1: return SE
    if t < TMV1: e = np.array([T.sstep(TMV0 + k * STG, TMV0 + k * STG + .6, t) for k in range(NB)]); return SE * (1 - e) + SQ * e
    if t < TBK0: return SQ
    e = T.sstep(TBK0, TBK1, t); return SQ * (1 - e) + SE * e
LANDS = [(TMV0 + k * STG + .6, k) for k in range(NB)]
RUNS = [(T1, SE, 0), (T2, SQ, 1), (T3, SQ, 2), (T3 + LAG, SQ, 2), (T3 + 2 * LAG, SQ, 2)]   # (出発の時刻, 棒の並び, 何回め)
HITS = sorted((t0 + math.sqrt(2 * s / ACC), k, run, j) for j, (t0, lay, run) in enumerate(RUNS) for k, s in enumerate(lay))
def ball_s(t, t0): return .5 * ACC * (t - t0) ** 2
def pt(s, off=0.0): return P0 + DIR * s + NRM * off

KEYC = [(232, 120, 110), (238, 160, 92), (236, 206, 104), (150, 204, 120), (104, 190, 200), (110, 150, 226), (104, 190, 200), (150, 204, 120)]   # 音の高さごとの色（同じ音は同じ色）
def build_static():
    buf = T.background(center=(W / 2, 1000)); dark = (np.array([.62, .47, .32], np.float32), np.array([.48, .35, .24], np.float32))
    plank = T.wood_stack(int(LEN) + 150, 30, 1, seed=81, gap=0, tones=dark); ang = math.atan2(DIR[1], DIR[0]); c = pt(LEN / 2 + 20, -15)
    T.paste_rot(buf, plank, c[0], c[1], ang)
    cup = T.wood_stack(150, 22, 1, seed=83, gap=0, tones=dark); e = pt(LEN + 95, 0); T.paste(buf, cup, int(e[0] - 60), int(e[1] + 36))   # 坂の下の受け皿
    return buf
BG = build_static(); BALL = T.sprite((240, 232, 214), RB); GLK = T.glow(46)
def key_img(col):
    c = np.array(col, np.float32) / 255; return T.wood_stack(18, 128, 1, seed=int(col[0]), gap=0, tones=(c, c * .78))
KEYS = [key_img(c) for c in KEYC]              # 棒（色つきの木）
TY = 1700; TX0, TX1 = 150, 930                                                 # 下の「鳴ったタイミング」の線
def make_frame(fi):
    fi = min(fi, NF); t = fi / FPS if fi < NF else 0.0; buf = BG.copy(); lay = bars(t); ang = math.atan2(DIR[1], DIR[0])
    run = 0 if t < TMV0 else (1 if t < T3 - .6 else (2 if t < TBK0 else 0))
    for k in range(NB):                                                         # 棒：坂の上に立つ。鳴った瞬間に光って少しゆれる
        last = max([h[0] for h in HITS if h[1] == k and h[0] <= t] or [-9]); e = t - last; sw = .16 * math.exp(-e * 9) * math.sin(e * 40) if e < .6 else 0
        p = pt(lay[k], 78); T.paste_rot(buf, KEYS[k], p[0], p[1], ang + sw)
        if e < .35: T.add_glow(buf, GLK, p[0], p[1], KEYC[k], .6 * (1 - e / .35))
    for j, (t0, _, r) in enumerate(RUNS):                                       # 玉
        if t < t0 - (.5 if j < 3 else LAG * (j - 2) + .5) or r != run and not (r == 0 and run == 0): continue
        if r != run: continue
        s = ball_s(t, t0) if t > t0 else 0.0
        if s > LEN + 60:
            if t > t0 + TRUN + 1.0: continue
            s = LEN + 60 + 0 * s
        p = pt(s, RB + 1); T.blit(buf, BALL, p[0], p[1]); a = s / RB; q = p + np.array([math.cos(a), math.sin(a)]) * RB * .55
        cv2.circle(buf, (int(q[0] * 16), int(q[1] * 16)), int(5 * 16), (.45, .36, .28), -1, cv2.LINE_AA, 4)   # 転がりが見える印
    # 鳴ったタイミング（下の線に、鳴った順に点を打つ）
    tr0 = T1 if run == 0 else (T2 if run == 1 else T3); span = TRUN + (2 * LAG if run == 2 else 0)
    cv2.line(buf, (TX0, TY), (TX1, TY), (.42, .44, .52), 3, cv2.LINE_AA)
    for (th, k, r, j) in HITS:
        if r == run and th <= t:
            x = TX0 + 20 + (TX1 - TX0 - 40) * (th - tr0) / span; y = TY - (0 if r < 2 else (j - 2) * 34)
            cv2.circle(buf, (int(x * 16), int(y * 16)), int(11 * 16), tuple(v / 255 for v in KEYC[k]), -1, cv2.LINE_AA, 4)
    def draw(d):
        wc = (244, 244, 250, 255); gold = (255, 226, 122, 255); lab = (196, 202, 224, 255)
        if run == 0 and t < TMV0:
            T.fit_text(d, (W / 2, 170), T.tr("木の棒を、同じ間かくで8本", "8 wooden bars, evenly spaced"), 54, 960, wc)
            T.fit_text(d, (W / 2, 250), T.tr("玉を転がすと、同じテンポで鳴る？", "Roll a ball. Does it play a steady beat?"), 50, 980, gold)
            if t > T1E - .6: T.fit_text(d, (W / 2, 340), T.tr("だんだん速くなって、つまっていく", "No. It speeds up and bunches together"), 44, 960, (240, 150, 130, int(255 * T.sstep(T1E - .6, T1E - .2, t))))
        elif run == 1 or (t >= TMV0 and t < T3 - .6):
            T.fit_text(d, (W / 2, 170), T.tr("間かくを 1・3・5・7… にすると", "Space them 1, 3, 5, 7…"), 54, 960, wc)
            if t > T2: T.fit_text(d, (W / 2, 250), T.tr("同じテンポで鳴る", "and the beat is steady"), 50, 960, gold)
            if t > TMV1 - .3:                                                    # 間かくの数字
                for k in range(NB):
                    a = 0 if k == 0 else SQ[k - 1]; p = pt((a + SQ[k]) / 2, -62); d.text((p[0], p[1]), str(2 * k + 1), font=T.fnt(34), fill=(255, 226, 122, 235), anchor="mm")
        elif run == 2:
            T.fit_text(d, (W / 2, 170), T.tr("2拍おくれで、玉を3つ", "Three balls, two beats apart"), 54, 960, wc)
            T.fit_text(d, (W / 2, 250), T.tr("同じ旋律の追いかけっこ＝カノン", "The same melody chasing itself: a canon"), 50, 980, gold)
        d.text((TX0, TY + 44), T.tr("鳴ったタイミング", "when each bar rang"), font=T.fnt(30, False), fill=lab, anchor="lm")
    return T.to_frame(buf, draw, grain=fi)
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4, max_same=3)
    for (th, k, r, j) in HITS: A.note(th, MEL[k] - (12 if (r == 2 and j == 4) else 0), vel=.78, pan=.3 + .4 * k / (NB - 1))
    for tl, k in LANDS: A.note(tl, MEL[k] - 12, vel=.42, pan=.3 + .4 * k / (NB - 1))            # 並べ直した棒が止まった音（1オクターブ下・小さく）
    return A.write(path)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_galileo", exist_ok=True)
    if cmd == "info":
        print("長さ", round(DUR, 2), "/ 等間隔", SE.round().tolist(), "/ 1・3・5", SQ.round().tolist(), "/ 坂", round(LEN)); print("1回めの鳴る時刻", [round(h[0] - T1, 2) for h in HITS if h[2] == 0]); sys.exit()
    if cmd == "sheet":
        secs = [.4, T1 + 3.3, T1E + .5, TMV1 + .2, T2 + 3.2, T3 + 4.2]; ims = [Image.fromarray(make_frame(int(round(x * FPS)))).resize((360, 640)) for x in secs]
        sh = Image.new("RGB", (360 * 3, 640 * 2)); [sh.paste(im, ((i % 3) * 360, (i // 3) * 640)) for i, im in enumerate(ims)]; sh.save(f"build_galileo/sheet_{T.LANG}.jpg", quality=90); print(f"build_galileo/sheet_{T.LANG}.jpg"); sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/galileo1_{T.LANG}.mp4"; wav = f"build_galileo/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
