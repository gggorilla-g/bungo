# whalefall_bgv.py — 鯨骨生物群集を、水槽を眺めるように見せる BGV の見本（持ち主 12/17「生物は多様にいた方がいい」「水槽を見てるような感じで BGV としても成立するくらい」
#   「カノンも組み合わせられるとさらにいいが、ギミック的になりすぎるとオシャレ感が損なわれる」）
#   字は出さない。カメラは固定（奥・中・手前の粒がわずかに違う速さで流れる）。生き物は影と淡い光だけ（グロなし）
#   音：カノン進行の和音を静かに敷く（12秒ごと）。クラゲが傘を縮めるたびに、そのクラゲの音（いまの和音の中の決まった1音）が小さく鳴る。旋律は入れない
#   python3 tools/whalefall_bgv.py stills ／ all → output/whalefall_bgv_preview.mp4（48秒、「骨が住みかになる」段階）
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
T.W, T.H = 1920, 1080; T.FPS = 30
import kalimba as K
import whalefall as WF
W, H, FPS = 1920, 1080, 30
DUR = 48.0; NF = int(DUR * FPS); CHL = 12.0
R = np.random.default_rng(11)
# ---- 動かない背景（海・海底・骨・細菌のマット・骨の上の小さな生き物の色） ----
def make_bg():
    b = WF.sea(1.0); WF.lamp(b, 960, 700, 1000, 420, .13); WF.floor(b, 830)
    WF.skeleton(b, 960, 782, 1300, .62, (.60, .59, .54))
    m = np.zeros((H, W), np.float32); cv2.ellipse(m, (960, 836), (880, 34), 0, 0, 360, 1.0, -1); m = cv2.GaussianBlur(m, (0, 0), 16)
    b += (m * .07)[..., None] * np.array([.9, .95, .85], np.float32)
    WF.glow_dots(b, R.uniform([340, 760], [1600, 830], (260, 2)), (.85, .55, .6), 1.3, .22)       # 骨の上に住む小さな生き物（色の点）
    return b
BG = make_bg()
# ---- 生き物 ----
JEL = [dict(x=R.uniform(250, 1700), y=R.uniform(180, 520), w=R.uniform(26, 52), per=R.uniform(3.2, 5.4), ph=R.uniform(0, 6), dx=R.uniform(-8, 8),
            col=[(.55, .85, .95), (.95, .65, .85), (.75, .7, 1.0)][k % 3], tone=k % 5) for k in range(7)]
SCH = [(R.normal(0, 70), R.normal(0, 26), R.uniform(0, 6)) for _ in range(46)]                   # ハダカイワシの群れ
EEL = [dict(x0=R.uniform(500, 1400), y=R.uniform(760, 815), L=R.uniform(110, 170), sp=R.uniform(10, 22) * (1 if k % 2 else -1), ph=R.uniform(0, 6)) for k in range(4)]
CRAB = [dict(x0=R.uniform(300, 1650), y=R.uniform(836, 860), sp=R.uniform(4, 9), ph=R.uniform(0, 6)) for _ in range(5)]
PLUME = [(R.uniform(420, 1580), 0, R.uniform(0, 6)) for _ in range(180)]
SNOW = np.c_[R.uniform(0, W, 700), R.uniform(0, H, 700), R.uniform(.5, 1.6, 700), R.uniform(0, 6, 700)]
def pulse(j, t): u = ((t + j["ph"]) % j["per"]) / j["per"]; return math.exp(-((u - .08) / .07) ** 2)      # 傘が縮む瞬間に1
def spine_y(x): u = (x - (960 - 650 + 1300 * .18)) / (1300 * .8); return 782 - 1300 * .02 * math.sin(math.pi * min(1, max(0, u)))
def make_frame(fi):
    t = fi / FPS; buf = BG.copy()
    gm = np.zeros((H // 2, W // 2), np.float32); gc = np.zeros((H // 2, W // 2, 3), np.float32)       # 光（半分の大きさで描いてぼかす）
    sm = np.zeros((H, W), np.uint8)                                                                 # 影
    # マリンスノー（ゆっくり沈む）
    sy = (SNOW[:, 1] + t * 9 * SNOW[:, 2]) % H; sx = SNOW[:, 0] + 6 * np.sin(t * .2 + SNOW[:, 3])
    snow = np.zeros((H, W), np.uint8)
    for x, y, s in zip(sx, sy, SNOW[:, 2]): cv2.circle(snow, (int(x * 4), int(y * 4)), int(s * 3), 255, -1, cv2.LINE_AA, 2)
    sf = cv2.GaussianBlur(snow.astype(np.float32) / 255, (0, 0), .7) * .09; buf += sf[..., None] * np.array([.8, .85, .9], np.float32)
    # 骨の上のホネクイハナムシ（赤い小さな羽がゆれる）
    pl = np.zeros((H, W), np.uint8)
    for x, _, p in PLUME:
        y = spine_y(x) - 2; a = .5 * math.sin(t * .8 + p); cv2.line(pl, (int(x * 4), int(y * 4)), (int((x + 7 * math.sin(a)) * 4), int((y - 9 * math.cos(a)) * 4)), 255, 4, cv2.LINE_AA, 2)
    pf = cv2.GaussianBlur(pl.astype(np.float32) / 255, (0, 0), .6) * .55; buf[:] = buf * (1 - pf[..., None]) + np.array([.75, .28, .30], np.float32) * pf[..., None]
    # ヌタウナギ（骨のまわりを、くねって進む細長い影）
    for e in EEL:
        xh = e["x0"] + ((e["sp"] * t + 300) % 1000 - 500); n = 16
        pts = [(xh - math.copysign(1, e["sp"]) * e["L"] * k / n, e["y"] + 6 * math.sin(k * .7 - t * 3 + e["ph"])) for k in range(n + 1)]
        cv2.polylines(sm, [(np.array(pts) * 4).astype(np.int32)], False, 255, 26, cv2.LINE_AA, 2)
    # カニ（海底を横に歩く）
    for c in CRAB:
        x = c["x0"] + 40 * math.sin(t * c["sp"] / 40 + c["ph"]); y = c["y"]
        cv2.ellipse(sm, (int(x * 4), int(y * 4)), (40, 24), 0, 0, 360, 255, -1, cv2.LINE_AA, 2)
        for k in (-1, 1):
            for l in range(3): cv2.line(sm, (int(x * 4), int(y * 4)), (int((x + k * (9 + 2 * l)) * 4), int((y + 5 + 2 * math.sin(t * 6 + l)) * 4)), 255, 5, cv2.LINE_AA, 2)
    # ダンボオクトパス（ゆっくり上下、耳のようなひれをはばたく）
    ox, oy = 1450 + 60 * math.sin(t * .11), 470 + 30 * math.sin(t * .23); fl = math.sin(t * 2.2)
    cv2.ellipse(sm, (int(ox * 4), int(oy * 4)), (110, 96), 0, 0, 360, 255, -1, cv2.LINE_AA, 2)
    for k in (-1, 1): cv2.ellipse(sm, (int((ox + k * 26) * 4), int((oy - 10 - 8 * fl) * 4)), (52, 22), k * (20 + 25 * fl), 0, 360, 255, -1, cv2.LINE_AA, 2)
    for k in range(6): cv2.line(sm, (int((ox - 18 + k * 7) * 4), int((oy + 18) * 4)), (int((ox - 24 + k * 10 + 4 * math.sin(t + k)) * 4), int((oy + 42) * 4)), 255, 14, cv2.LINE_AA, 2)
    # ハダカイワシの群れ（ゆっくり8の字。体の横の光る点）
    cx, cy = 820 + 360 * math.sin(t * .09), 360 + 80 * math.sin(t * .18); dirx = 1 if math.cos(t * .09) > 0 else -1
    for (ax, ay, p) in SCH:
        x = cx + ax + 10 * math.sin(t * .7 + p); y = cy + ay + 6 * math.sin(t * .9 + p)
        cv2.ellipse(sm, (int(x * 4), int(y * 4)), (34, 11), 0, 0, 360, 255, -1, cv2.LINE_AA, 2)
        cv2.circle(gm, (int(x / 2), int(y / 2)), 1, 1.0, -1)
    sf = cv2.GaussianBlur(sm.astype(np.float32) / 255, (0, 0), 1.0) * .78
    buf[:] = buf * (1 - sf[..., None]) + np.array([.11, .15, .19], np.float32) * sf[..., None]   # 生き物は、淡く照らされた灰青の影
    # クラゲ（半透明の傘と明るいふち、細い触手。傘が縮む瞬間に少し上がって、ふわっと光る）
    for k, j in enumerate(JEL):
        p = pulse(j, t); x = j["x"] + j["dx"] * t + 20 * math.sin(t * .1 + k); y = j["y"] + 24 * math.sin(t * .07 + k) - 6 * p
        w = j["w"] * (1 - .16 * p); h = j["w"] * .72 * (1 + .12 * p)
        x0, y0 = int(x - w * 1.6), int(y - h * 1.6); x1, y1 = int(x + w * 1.6), int(y + j["w"] * 2.6)
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H: continue
        bw, bh = x1 - x0, y1 - y0; fill = np.zeros((bh, bw), np.uint8); rim = np.zeros((bh, bw), np.uint8); ten = np.zeros((bh, bw), np.uint8)
        cx_, cy_ = (x - x0) * 4, (y - y0) * 4
        cv2.ellipse(fill, (int(cx_), int(cy_)), (int(w * 4), int(h * 4)), 0, 180, 360, 255, -1, cv2.LINE_AA, 2)
        cv2.ellipse(rim, (int(cx_), int(cy_)), (int(w * 4), int(h * 4)), 0, 180, 360, 255, 5, cv2.LINE_AA, 2)
        cv2.line(rim, (int(cx_ - w * 4), int(cy_)), (int(cx_ + w * 4), int(cy_)), 160, 4, cv2.LINE_AA, 2)
        for q in range(7):
            xa = x - x0 - w * .85 + q * w * .28; pts = [(xa + 5 * math.sin(t * 1.1 + q * .9 + s_ * .25) * s_ / 14, (y - y0) + 2 + s_ * j["w"] * .14) for s_ in range(15)]
            cv2.polylines(ten, [(np.array(pts) * 4).astype(np.int32)], False, 255, 3, cv2.LINE_AA, 2)
        col = np.array(j["col"], np.float32); f_ = fill.astype(np.float32) / 255; r_ = cv2.GaussianBlur(rim.astype(np.float32) / 255, (0, 0), .8); t_ = cv2.GaussianBlur(ten.astype(np.float32) / 255, (0, 0), .6)
        gl_ = cv2.GaussianBlur(f_, (0, 0), w * .5)
        add = f_ * (.10 + .10 * p) + r_ * (.35 + .25 * p) + t_ * .16 + gl_ * (.12 + .30 * p)
        buf[y0:y1, x0:x1] += add[..., None] * col
    g = cv2.GaussianBlur(gm, (0, 0), 4); buf += cv2.resize(g, (W, H))[..., None] * np.array([.4, .7, .9], np.float32) * .9   # ハダカイワシの光る点
    v = np.linspace(-1, 1, W)[None, :] ** 2 * .25 + np.linspace(-1, 1, H)[:, None] ** 2 * .35; buf *= (1 - .5 * v)[..., None]   # 水槽のふちのような暗さ
    return T.to_frame(buf, None, grain=fi)
def audio(path):
    a = T.Audio(DUR + 4, mat="glass", max_same=6, window=.012)
    for k, j in enumerate(JEL):
        n = 0
        while True:
            tt = n * j["per"] - j["ph"] + .08 * j["per"]
            if tt >= DUR: break
            if tt >= 0:
                ci = int(tt // CHL) % 8; tn = K.canon_tones(ci, 62, 96); a.note(tt, tn[min(len(tn) - 1, 1 + j["tone"])], vel=.28, pan=min(.9, max(.1, j["x"] / W)), mat="glass")
            n += 1
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 4, .05)
    a.write(path, room=(.30, 2.4), under=under)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stills"; BD = "build_whalefall"; os.makedirs(BD, exist_ok=True)
    if cmd == "stills": print(T.stills(NF, make_frame, f"{BD}/b", at=(.05, .4, .8))); sys.exit()
    audio(f"{BD}/bgv.wav"); T.encode(NF, make_frame, f"{BD}/bgv.wav", "output/whalefall_bgv_preview.mp4"); print("output/whalefall_bgv_preview.mp4")
