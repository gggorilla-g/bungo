# jingleorgel.py — ジングルベルをオルゴールの円盤で鳴らす（縦のショート・クリスマス版）
#   持ち主 12/21：「ジングルベルでリズムごとにモチーフを作って例えば星とか」「多分オルゴールに近い」
#     調べた数字（vidIQ 12/21）：ジングルベルで伸びているのは「当たるたびに旋律の次の音が鳴る」マーブルミュージックの型（2.2億回・8,315万回・2,130万回）
#   決まり（本物の円盤オルゴールと同じ）：
#     ・円盤の輪＝音の高さ。内側から 低音・ド・レ・ミ・ファ・ソ
#     ・星＝ピン。旋律でその音が鳴る時刻の角度に1つずつ打ってある。円盤は32秒で1回転（120BPM でサビ16小節）
#     ・星が真上の線（くし歯）を通ると、その輪の音が鳴る。リズムの形がそのまま星の並びの形になる（タン・タン・ターンが3つの星の並び）
#     ・最後の小節の頭は、ド・ミ・ソと低音の星が同じ角度に並んでいて、そろって上の線を通る（C の和音）
#   曲：ジングルベル（J. ピアポント、1857年。パブリックドメイン）。音：自作の合成音（pleasant.orgel）。作曲AIは使っていない
#   python3 tools/jingleorgel.py stills ／ all → output/jingleorgel1_ja.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
EN = os.environ.get("EN", "1") == "1"
BPM = 120.0; BT = 60 / BPM; INTRO = 1.0; OUTRO = 2.4; REV = 64 * BT
MEL = [("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4),
       ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("E", 1), ("D", 1), ("D", 1), ("E", 1), ("D", 2), ("G", 2),
       ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4),
       ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("G", 1), ("G", 1), ("F", 1), ("D", 1), ("C", 4)]
PROG = ["C", "C", "C", "C", "F", "C", "D7", "G7", "C", "C", "C", "C", "F", "C", "G7", "C"]
ROOT = {"C": 48, "F": 41, "D7": 38, "G7": 43}
RINGS = ["低音", "ド", "レ", "ミ", "ファ", "ソ"]; NAME = {"C": 1, "D": 2, "E": 3, "F": 4, "G": 5}
MIDI = {1: 72, 2: 74, 3: 76, 4: 77, 5: 79}
PINS = []                                                                # (時刻, 輪, MIDI)
_b = 0.0
for n, d in MEL: PINS.append((INTRO + _b * BT, NAME[n], MIDI[NAME[n]])); _b += d
for k, c in enumerate(PROG): PINS.append((INTRO + 4 * k * BT, 0, ROOT[c]))   # 小節の頭に低音
TFIN = INTRO + 60 * BT
PINS += [(TFIN, 3, 76), (TFIN, 5, 79)]                                   # 最後の小節：ド・ミ・ソと低音が同じ角度（C の和音）
PINS.sort(); DUR = TFIN + OUTRO; NF = int(DUR * FPS)
CX, CY = 540, 1010; RR = [180, 252, 314, 376, 438, 500]                  # 輪の半径（内側ほど低い）
def col(r):
    u = r / 5; a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
LAPS = [int(v) for v in os.environ.get("LAPS", "1,2,3,4,5,6").split(",")]   # 32秒で何周するか（輪ごとにちがう。持ち主 12/21「動きがつけばな。物理数学的な転換が欲しい」）
#   ふつうのオルゴールは円盤が1枚で全部の輪が同じ速さ。ここでは輪ごとに速さを変え、そのぶん星の角度も速さに合わせて打ち直す
#   （星の角度＝その輪の速さ×鳴る時刻）。速さがばらばらでも、どの星も自分の時刻ぴったりに線を通るので曲はくずれない
#   どの輪も32秒でちょうど整数回まわるので、32秒たつと最初の並びにもどる
def ang(tp, t, r=0): return math.pi / 2 + 2 * math.pi * LAPS[r] * (tp - t) / REV   # 星の角度（真上＝π/2。時計回りに回って上へ来る）

DARK = (np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32))
def make_bg():
    b = np.zeros((H, W, 3), np.float32)
    panel = T.wood_stack(W, 160, 12, seed=77, gap=3, tones=DARK)
    b[:panel.shape[0]] = panel[..., :3] * panel[..., 3:4]; b[panel.shape[0]:] = panel[-1:, :, :3] * .6
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b *= (1 - .55 * np.clip(np.hypot((xx - W / 2) / W, (yy - 1000) / H) * 1.6 - .2, 0, 1) ** 1.5)[..., None]
    b *= .62; b += (np.exp(-((yy - 900) / 700) ** 2) * .05)[..., None] * np.array([1, .8, .6], np.float32)
    for r in RR:                                                         # 輪（細い線。動かない）
        m = np.zeros((H, W), np.uint8); cv2.circle(m, (CX * 16, CY * 16), r * 16, 255, 2, cv2.LINE_AA, 4)
        b = b * (1 - (m[..., None] / 255.) * .35) + (m[..., None] / 255.) * .35 * np.array([.95, .86, .70])
    m = np.zeros((H, W), np.uint8); cv2.line(m, (CX * 16, (CY - RR[0] + 30) * 16), (CX * 16, (CY - RR[-1] - 40) * 16), 255, 4, cv2.LINE_AA, 4)   # くし歯の線（真上）
    lf = m[..., None] / 255.; b = b * (1 - lf * .8) + lf * .8 * np.array([1.0, .90, .66])
    return np.clip(b, 0, 1).astype(np.float32)
BG = make_bg(); GL = T.glow(40); GLB = T.glow(90)
def star_pts(x, y, r, rot=0.0):
    p = []
    for k in range(10):
        a = rot - math.pi / 2 + k * math.pi / 5; rr = r if k % 2 == 0 else r * .45; p.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    return (np.array(p) * 16).round().astype(np.int32)

FENB = lambda s_: __import__("PIL.ImageFont", fromlist=["x"]).truetype("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", s_)
EF1, EF3 = FENB(24), FENB(24)
def _trk(d, y, s_, f, colr, track):
    w = sum(d.textlength(c, font=f) for c in s_) + track * (len(s_) - 1); x = W / 2 - w / 2
    for c in s_: d.text((x, y), c, font=f, fill=colr, anchor="lm"); x += d.textlength(c, font=f) + track
TP = np.array([p[0] for p in PINS])

def make_frame(fi):
    t = fi / FPS; buf = BG.copy()
    for (tp, r, m) in PINS:
        a = ang(tp, t, r); x = CX + RR[r] * math.cos(a); y = CY - RR[r] * math.sin(a); e_ = t - tp
        c = np.array(col(r), np.float32) / 255; sz = 18 if r else 22
        if 0 <= e_ < .5: T.add_glow(buf, GL, x, y, col(r), .9 * math.exp(-e_ / .12)); sz *= 1 + .5 * math.exp(-e_ / .08)
        R = int(sz * 1.6) + 2; x0, y0 = int(x) - R, int(y) - R                    # 星のまわりの小さい範囲だけ描く（速さのため）
        mk = np.zeros((2 * R, 2 * R), np.uint8); cv2.fillPoly(mk, [star_pts(x - x0, y - y0, sz, -a + math.pi / 2)], 255, cv2.LINE_AA, 4)
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + 2 * R), min(H, y0 + 2 * R)
        if xa < xb and ya < yb:
            f = mk[ya - y0:yb - y0, xa - x0:xb - x0].astype(np.float32)[..., None] / 255; reg = buf[ya:yb, xa:xb]
            reg[:] = reg * (1 - f) + f * (c * .55 + .45 * (1 if 0 <= e_ < .3 else .7))
    if 0 <= t - TFIN < 1.2: T.add_glow(buf, GLB, CX, CY - RR[-1] - 10, (255, 226, 150), .5 * math.exp(-(t - TFIN) / .5))
    played = int(np.searchsorted(TP, t + 1e-6, "right"))
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), "ジングルベルをオルゴールで鳴らす", 66, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), "輪ごとに回る速さがちがっても曲はくずれない", 56, 980, INK)
        d.text((W / 2, 344), f"鳴った音 {played}", font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        for r, nm in enumerate(RINGS):
            d.text((CX + 14, CY - RR[r] + 18), nm, font=T.fnt(28, False), fill=(214, 200, 180, 255), anchor="lm")
        if t >= TFIN - .05:
            a_ = int(255 * min(1, (t - TFIN + .05) / .25)); T.fit_text(d, (W / 2, 1620), "最後の和音で星が上にそろった", 54, 980, (255, 226, 150, a_))
        T.fit_text(d, (W / 2, 1790), "内側から 1周 2周 … 6周。どの星も自分の時刻ぴったりに線を通る", 32, 980, (190, 178, 160, 255), bold=False)
        if EN:
            _trk(d, 96, "JINGLE  BELLS   /   MUSIC  BOX", EF1, (176, 160, 136, 255), 7)
            _trk(d, 1716, f"{len(PINS)} PINS  /  1 TO 6 TURNS IN {REV:g} SEC  /  {BPM:g} BPM", EF3, (176, 160, 136, 255), 6)
    return T.to_frame(buf, draw, grain=fi)

def audio(path):
    import pleasant as P
    mix = P.Mix(DUR)
    for (tp, r, m) in PINS:
        mix.add(tp, m, "orgel", .78 if r else .6, pan=.25 + .5 * r / 5, human=False)
    return mix.write(path, reverb=.12, dur=DUR, texture=False)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_jingleorgel"; os.makedirs(BD, exist_ok=True)
    print("長さ", round(DUR, 2), "ピン", len(PINS))
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/s", at=(.03, .2, .5, .8, (TFIN + .2) / DUR))); sys.exit()
    out = "output/jingleorgel2_ja.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
