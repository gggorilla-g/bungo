# long_michi.py — 長尺 P「1万個の玉で、一本道を埋めつくす」（横長 1920x1080・24fps・約9分）
#   元のしくみ（docs/trend/backlog.md の P）：1万個のビー玉が長い一本道を満たす。行き止まりが埋まると列が後ろへ詰まる。Tk1ThHsPhOQ（34万回、登録1,360人、13分）
#   うちの決まり：木の板に彫った一本道（3本の段を折り返す）。道のわきに部屋が6つ、いちばん奥は行き止まりの部屋。
#     玉は、前が空いていればまっすぐ進む。前が詰まって止まった玉だけが、横の部屋へ押しこまれる。
#     → 奥の部屋から順に埋まり、列のしっぽが入り口へ向かって下がっていく（渋滞の最後尾が後ろへ下がるのと同じ）。最後に埋まるのは入り口のそば
#   語り：ずんだもん（「最後に埋まるのはどこ？」→ 渋滞のしくみ）。音：玉が部屋に収まる瞬間の当たり（234 の空洞のある木）。高さはカノン進行の和音、部屋が埋まるほど高く
#   python3 tools/long_michi.py [stills|all]  → output/long_michi.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import longkit as L
import pleasant as P

W, H, FPS, SR = L.W, L.H, L.FPS, L.SR
MAT = os.environ.get("MAT", "hollow")
R = 4.3; D = 2 * R + .2                              # 玉の半径・列の間かく（px）
V = 430.0; GAP_IN = 20.0                             # 進む速さ（px/秒）、入り口で出す間かく → 毎秒およそ 18.7 個
LANES = [132, 472, 812]; XL, XR = 150, 1700; UR = 170

# ---------- 道（折れ線）と部屋 ----------
def road():
    pts = [(60, LANES[0]), (XR, LANES[0])]
    for a in np.linspace(-math.pi / 2, math.pi / 2, 40)[1:]: pts.append((XR + UR * math.cos(a), (LANES[0] + LANES[1]) / 2 + UR * math.sin(a)))
    pts.append((XL, LANES[1]))
    for a in np.linspace(-math.pi / 2, -1.5 * math.pi, 40)[1:]: pts.append((XL + UR * math.cos(a), (LANES[1] + LANES[2]) / 2 + UR * math.sin(a)))
    pts.append((1600, LANES[2]))
    P_ = np.array(pts, float); seg = np.sqrt((np.diff(P_, axis=0) ** 2).sum(1)); S = np.concatenate([[0], np.cumsum(seg)])
    return P_, S
RP, RS = road(); LTOT = RS[-1]
def at_s(s):
    s = np.clip(s, 0, LTOT); i = np.clip(np.searchsorted(RS, s) - 1, 0, len(RS) - 2); u = (s - RS[i]) / (RS[i + 1] - RS[i])
    return RP[i] + (RP[i + 1] - RP[i]) * u[..., None] if np.ndim(s) else RP[i] + (RP[i + 1] - RP[i]) * u
def s_of(x, lane):
    """道の上の点 (x, LANES[lane]) の s"""
    for i in range(len(RP) - 1):
        a, b = RP[i], RP[i + 1]
        if abs(a[1] - LANES[lane]) < .5 and abs(b[1] - LANES[lane]) < .5 and min(a[0], b[0]) - .1 <= x <= max(a[0], b[0]) + .1: return RS[i] + abs(x - a[0])
    raise ValueError

ROOMS = []    # dict(x0,y0,x1,y1, door=(x,y), s=道の上の位置, slots=[...]（遠い順）)
def hexslots(x0, y0, x1, y1, door, seed):
    out = []; j = 0
    while y0 + R + 1 + j * D * .866 <= y1 - R - 1:
        y = y0 + R + 1 + j * D * .866; x = x0 + R + 1 + (j % 2) * D / 2
        while x <= x1 - R - 1: out.append((x, y)); x += D
        j += 1
    out = np.array(out); rng = np.random.default_rng(seed); d = np.sqrt(((out - door) ** 2).sum(1)) + rng.uniform(0, D * 1.2, len(out))
    return out[np.argsort(-d)]
for lane, xs in ((0, (300, 820, 1340)), (1, (330, 805, 1280))):
    for i, x in enumerate(xs):
        w, h = 330, 290; y0 = LANES[lane] + 18; dx = x + w / 2; door = np.array([dx, y0])
        ROOMS.append(dict(x0=x, y0=y0, x1=x + w, y1=y0 + h, door=door, s=s_of(dx, lane), slots=hexslots(x, y0, x + w, y0 + h, door, len(ROOMS))))
FIN = dict(x0=1618, y0=600, x1=1880, y1=1000, door=np.array([1618, LANES[2]]), s=LTOT)    # いちばん奥（行き止まり）
FIN["slots"] = hexslots(FIN["x0"], FIN["y0"], FIN["x1"], FIN["y1"], FIN["door"], 99); ROOMS.append(FIN)
NR = len(ROOMS); CAPS = [len(r["slots"]) for r in ROOMS]

# ---------- しくみ（1本の列） ----------
DT = 1 / 48
def simulate(T0):
    """→ 道の上の玉（コマごと）と、部屋に入った玉の記録"""
    s = np.zeros(0); ids = np.zeros(0, int); nxt = 0; t = 0.0; last_in = -9; fill = [0] * NR; last_door = [-9] * NR
    rec_road = {}; rooms_ev = []                       # rooms_ev: (玉の番号, 部屋, 何番め, 入った時刻, 入った時の位置)
    fpf = int(round(1 / (DT * FPS))); step = 0; tail_stop = False; full_at = [None] * NR; tail_log = []; inlet_full = None
    while True:
        # 入り口：前の玉が GAP_IN 進んでいたら1個出す（詰まっていたら出せない）
        if (len(s) == 0 or s[-1] >= GAP_IN or (tail_stop and s[-1] >= D)) and inlet_full is None:
            s = np.append(s, 0.0); ids = np.append(ids, nxt); nxt += 1
        elif len(s) and s[-1] < D * .98 and all(f >= c for f, c in zip(fill, CAPS)) and inlet_full is None and step > 100:
            inlet_full = t
        # 進む（前の玉をこえない）
        cap = LTOT - R if fill[-1] >= CAPS[-1] else LTOT + 50
        n = len(s); i = np.arange(n); a = np.minimum(s + V * DT, cap) + i * D; snew = np.minimum.accumulate(a) - i * D
        snew = np.maximum(snew, s)                       # 後ろには下がらない
        blocked = snew < s + V * DT * .5
        rm = np.zeros(n, bool)
        # 行き止まりの部屋：奥に着いた玉は入る
        if fill[-1] < CAPS[-1]:
            for k in np.flatnonzero(snew >= LTOT - R):
                if fill[-1] >= CAPS[-1]: break
                rooms_ev.append((ids[k], NR - 1, fill[-1], t, at_s(LTOT))); fill[-1] += 1; rm[k] = True
                if fill[-1] == CAPS[-1]: full_at[-1] = t
        # わきの部屋：戸の前で止まった玉は押しこまれる
        for r in range(NR - 1):
            if fill[r] >= CAPS[r] or t - last_door[r] < .045: continue
            ds = ROOMS[r]["s"]; cand = np.flatnonzero((~rm) & blocked & (np.abs(snew - ds) < D * .6))
            if len(cand):
                k = cand[0]; rooms_ev.append((ids[k], r, fill[r], t, at_s(snew[k]))); fill[r] += 1; rm[k] = True; last_door[r] = t
                if fill[r] == CAPS[r]: full_at[r] = t
        s = snew[~rm]; ids = ids[~rm]; tail_stop = bool(len(s)) and bool(blocked[~rm][-1])
        if step % fpf == 0:
            fi = int(round((T0 + t) * FPS)); rec_road[fi] = (ids.copy(), s.astype(np.float32).copy())
            # 列のしっぽ：止まっている玉のうち、いちばん入り口に近いもの
            st = s[np.concatenate([blocked[~rm]])] if len(s) else s
            tail_log.append((T0 + t, float(st.min()) if len(st) else None))
        t += DT; step += 1
        if inlet_full is not None and t > inlet_full + 2.5: break
        if t > 900: break
    return dict(road=rec_road, rooms=rooms_ev, full_at=[T0 + x if x is not None else None for x in full_at], end=T0 + inlet_full, total=nxt, tail=tail_log)

READ = {"1万": "いちまん", "6つ": "むっつ"}
INTRO = [("say", "1本の道に、玉を流しこむのだ。"), ("say", "道のわきには部屋が6つ。いちばん奥は、行き止まりの部屋なのだ。")]
T0 = L.timeline(INTRO, READ)["dur"] - .4
SIM = simulate(T0)
FA = SIM["full_at"]; END = SIM["end"]
order = sorted(range(NR - 1), key=lambda r: FA[r])
def script():
    sc = list(INTRO) + [("at", T0 + 2),
        ("say", "決まりは2つ。前が空いていれば、玉はまっすぐ進む。"), ("say", "前が詰まって止まった玉だけが、横の部屋へ押しこまれるのだ。"), ("wait", 2),
        ("say", "さて問題。最後に埋まるのは、どこだと思うのだ？"), ("wait", 4),
        ("say", "道はとても長いのだ。先頭の玉は、まだ奥へ向かっているのだ。"),
        ("at", FA[-1] - 6), ("say", "行き止まりの部屋が、もうすぐいっぱいなのだ。"), ("at", FA[-1] + .5),
        ("say", "いっぱいになったのだ。ここから、列が止まり始めるのだ。"), ("wait", 3),
        ("say", "前の玉が止まると、すぐ後ろの玉も止まる。"), ("say", "止まった所は、玉が流れてくるのと逆の向きに、のびていくのだ。"),
        ("at", FA[order[0]] - 10), ("say", "列のしっぽが、奥の部屋の戸の前まで来たのだ。"), ("say", "止まった玉が、1個ずつ部屋へ押しこまれていくのだ。"),
        ("at", FA[order[0]] + 1), ("say", "部屋がいっぱいになると、しっぽはまた後ろへ下がるのだ。"),
        ("at", FA[order[1]] + 1), ("say", "高速道路の渋滞も、同じしくみなのだ。"), ("say", "車は前へ進んでいるのに、渋滞の最後尾は、後ろへ下がっていくのだ。"),
        ("at", FA[order[2]] + 1), ("say", "ここまでで、半分の部屋が埋まったのだ。"),
        ("at", FA[order[3]] + 1), ("say", "最初の問題の答えが、だんだん見えてきたのだ。"),
        ("at", FA[order[4]] + 1), ("say", "残る部屋は、あと1つなのだ。"),
        ("at", FA[order[5]] + 1), ("say", "全部の部屋が埋まったのだ。あとは道だけなのだ。"),
        ("at", END - 9), ("say", "答えは、入り口のすぐそば。いちばん最初に玉が通った所が、最後に埋まるのだ。"),
        ("at", END + .5), ("mark", "full"), ("say", f"これで、ぜんぶで{SIM['total']}個。道のはしから、はしまで、いっぱいなのだ。"), ("wait", 12), ("mark", "end")]
    return sc
TL = L.timeline(script(), READ); M = TL["marks"]; DUR = M["end"] + .5; TL["dur"] = DUR

# 玉の色：入り口を出た順に、やわらかい色を少しずつ変える
PAL = np.array([(236, 172, 126), (238, 208, 132), (172, 210, 150), (122, 200, 190), (128, 188, 222), (164, 152, 222), (230, 150, 172), (236, 172, 126)], np.float32)
def col_of(i):
    u = (i / max(1, SIM["total"] - 1)) * (len(PAL) - 1); k = min(len(PAL) - 2, int(u)); f = u - k; return tuple(int(v) for v in PAL[k] * (1 - f) + PAL[k + 1] * f)

# ---------- 絵 ----------
def board():
    img = L.wood_board(W, H, seed=7, tone=(158, 112, 70)).astype(np.float32)
    mask = np.zeros((H, W), np.uint8)
    cv2.polylines(mask, [(RP * 16).astype(np.int32)], False, 255, int(2 * (R + 3)), cv2.LINE_AA, 4)
    for r in ROOMS:
        cv2.rectangle(mask, (int(r["x0"]), int(r["y0"])), (int(r["x1"]), int(r["y1"])), 255, -1)
        dx, dy = r["door"]
        if r is FIN: cv2.rectangle(mask, (int(dx) - 30, int(dy - R - 3)), (int(dx) + 2, int(dy + R + 3)), 255, -1)
        else: cv2.rectangle(mask, (int(dx - R - 3), int(dy) - 20), (int(dx + R + 3), int(dy) + 2), 255, -1)
    m = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), 1.0)
    sh = cv2.GaussianBlur(np.roll(np.roll(mask, 4, 0), 3, 1).astype(np.float32) / 255, (0, 0), 3)   # 彫った溝の影
    img = img * (1 - .38 * m[..., None]) - 26 * np.clip(sh - m * .3, 0, 1)[..., None] * m[..., None]
    rim = cv2.GaussianBlur(cv2.Canny(mask, 50, 150).astype(np.float32) / 255, (0, 0), .8)
    img = img + 30 * rim[..., None]
    # 入り口のじょうご
    cv2.circle(img, (60, LANES[0]), 26, (70, 48, 30), -1, cv2.LINE_AA); cv2.circle(img, (60, LANES[0]), 26, (200, 160, 112), 2, cv2.LINE_AA)
    vig = 1 - .25 * np.clip((np.sqrt(((np.mgrid[0:H, 0:W][1] - W / 2) / W) ** 2 + ((np.mgrid[0:H, 0:W][0] - H / 2) / H) ** 2) - .35) / .5, 0, 1)
    return np.clip(img * vig[..., None], 0, 255).astype(np.uint8)
BOARD = board()

# 部屋に入った玉：入った時刻から .35 秒で、戸から置き場所へ
REV = SIM["rooms"]; REV_T = np.array([e[3] for e in REV]) + T0
REV_POS = np.array([ROOMS[e[1]]["slots"][e[2]] for e in REV]); REV_FROM = np.array([e[4] for e in REV]); REV_COL = [col_of(e[0]) for e in REV]
MOVE = .35
class Layer:
    def __init__(self): self.img = None; self.n = 0; self.t = -1
    def get(self, t):
        if self.img is None or t < self.t: self.img = BOARD.copy(); self.n = 0
        k = np.searchsorted(REV_T + MOVE, t, side="right")
        for i in range(self.n, k): L.ball(self.img, REV_POS[i][0], REV_POS[i][1], R, REV_COL[i])
        self.n = max(self.n, k); self.t = t; return self.img
LAY = Layer()
FILL_T = [[] for _ in range(NR)]
for i, e in enumerate(REV): FILL_T[e[1]].append(REV_T[i])

def frame(fi):
    t = fi / FPS; img = LAY.get(t).copy()
    lo = np.searchsorted(REV_T, t - MOVE); hi = np.searchsorted(REV_T, t)
    for i in range(lo, hi):
        u = L.smooth((t - REV_T[i]) / MOVE); x = REV_FROM[i][0] + (REV_POS[i][0] - REV_FROM[i][0]) * u; y = REV_FROM[i][1] + (REV_POS[i][1] - REV_FROM[i][1]) * u
        L.ball(img, x, y, R, REV_COL[i])
    keys = SIM["road"]; fk = fi if fi in keys else (max(k for k in keys if k <= fi) if fi > min(keys) else None)
    if fk is not None and t <= END + 3:
        ids, ss = keys[fk]
        if len(ss):
            pts = at_s(ss.astype(np.float64))
            for j in range(len(ss)): L.ball(img, pts[j][0], pts[j][1], R, col_of(ids[j]))
    # 数
    placed = int((REV_T <= t).sum()); onroad = len(keys[fk][1]) if fk is not None and t <= END + 3 else 0
    if t > END + 3: onroad = len(keys[max(keys)][1])
    n = placed + onroad
    L.text(img, f"{n:,}", 1880, 56, 60, (252, 246, 232), anchor="rm", stroke=4)
    L.caption(img, L.caption_at(TL, t), y=H - 46)
    return img

# ---------- 音 ----------
CH = 1.6
def build_audio(path):
    N = int(DUR * SR) + SR; ev = []; rng = np.random.default_rng(4); last = -9
    for i, e in enumerate(REV):
        tl = REV_T[i] + MOVE
        if tl - last < .24: continue
        r, k = e[1], e[2]; fr = k / CAPS[r]; ci = L.chord_at(tl, CH); tn = L.tones(ci, 60, 86)
        m = tn[min(len(tn) - 1, int(fr * len(tn)))]; ev.append((tl, m, .5 + .35 * rng.random(), float(np.clip(REV_POS[i][0] / W, .15, .85)))); last = tl
    kn = L.knocks(ev, N, MAT)
    mx = P.Mix(DUR + 1)
    def layers(t):
        Ls = {"bass"}
        if t > FA[-1]: Ls |= {"chord"}
        if t > FA[order[1]]: Ls |= {"L1"}
        if t > FA[order[3]]: Ls |= {"L2"}
        if t > END: Ls = {"bass", "chord", "L1", "L2", "L3"}
        return Ls
    L.canon_bed(mx, .2, DUR - .5, CH * 2, layers, gain=.8)
    bed = L.mix_to_array(mx); n = min(len(bed), N); music = np.zeros((N, 2)); music[:n] = bed[:n] * .55
    kn = kn / (np.sqrt((kn ** 2).mean()) + 1e-9) * np.sqrt((music ** 2).mean() + 1e-12) * 1.5
    L.finish_audio(TL, music + kn, path, duck=.5)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "info"
    print("部屋の数", CAPS, "道の長さ", int(LTOT), "全部", SIM["total"], "埋まる時刻", [round(x, 1) for x in FA], "おわり", round(END, 1), "長さ", round(DUR, 1))
    if mode == "stills":
        secs = [float(x) for x in sys.argv[2:]] or [T0 + 6, FA[-1] - 5, FA[-1] + 20, FA[order[1]] + 3, FA[order[4]] + 5, END - 5, END + 6]
        print(L.stills(frame, sorted(secs), f"{L.BD}/michi"))
    if mode == "all":
        wav = f"{L.BD}/michi.wav"; build_audio(wav); out = os.path.join(L.ROOT, "output/long_michi.mp4"); L.encode(int(DUR * FPS), frame, wav, out); print(out)
