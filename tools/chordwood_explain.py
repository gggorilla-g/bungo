# chordwood_explain.py — カノンの板（chordwood1, GMPjJfwisRo）のコメント「途中式込みで説明して」に答えるショート＋最後にクイズ（持ち主 12/5「試しに作ってみて」）
#   映像はショートと同じ板（tools/chordwood.py の make_frame）を、時間を付け替えて使う。上の題と下の説明は隠して、字幕と途中式を重ねる
#   声：nazo/shorts/cw_explain_ja.json（kaizo3d.py voice で作る）。音：板の木の音（chordwood と同じ T.Audio）＋声
#   板の時間：はじめから b5 までは「18秒で1周」をそのまま流し、b5 の途中で全部そろう。b6 は 9秒の所で止める。b7 はクイズの3つのボール。b8 は最初の絵へつながる（ループ）
#   python3 tools/chordwood_explain.py [stills|all]
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "chordwood.py"), encoding="utf-8").read().split('if __name__ == "__main__":')[0]
CW = {"__name__": "cw", "__file__": "tools/chordwood.py"}; _argv = sys.argv; sys.argv = ["x", "none"]; exec(compile(_src, "tools/chordwood.py", "exec"), CW); sys.argv = _argv
T, K = CW["T"], CW["K"]
W, H, SR = 1080, 1920, T.SR; FPS = 30
INTRO, CYC, NB, PER, CHL, XL, DX = CW["INTRO"], CW["CYC"], CW["NB"], CW["PER"], CW["CHL"], CW["XL"], CW["DX"]
ID = "cw_explain_ja"; SP = json.load(open(f"nazo/shorts/{ID}.json")); TL = json.load(open(f"nazo/kaizo/specs/{ID}_timeline.json"))
BT = {b["id"]: b for b in TL["beats"]}; LN = {l["id"]: l for l in SP["lines"]}; DUR = TL["total"]
T0 = lambda i, a=0: BT[i]["t0"] + a * BT[i]["voice"]
TSYNC = T0("b5", .35); OFF = TSYNC - 2 * CYC   # OFF は前の版の名残                                     # 板の1周めの始まり（はじめは途中から流れている）
BD = "build_cw_explain"; os.makedirs(BD, exist_ok=True)
fnt = T.fnt
CREAM, GOLD, DIM, BG = (246, 238, 222), (255, 208, 120), (190, 178, 158), (32, 24, 19)
CNT = [12 + i for i in range(NB)]
COMMENT = ["ごめんなさい有識者の方々､わかりやすく", "説明してくれませんか?……途中式込みで"]


def line_at(t):
    cur = SP["lines"][0]
    for l in SP["lines"]:
        if BT[l["id"]]["t0"] <= t + 1e-3: cur = l
    return cur


# 持ち主 12/5「まずコメントを読んでから、解説始めてところどころ止めたり」：板は止まる所がある。止まっている間は板の時間が進まない
PAUSES = [(T0("b1"), T0("b2"))]                                                    # 「12回、13回…」の間は止めて数を見せる
def playing(t):
    return not any(a_ <= t < b_ for a_, b_ in PAUSES)
_G = np.arange(0, 120, .002)
_PL = np.array([playing(t) for t in _G], np.float32)
def tau_before_sync(t):
    """TSYNC で 18 になるように、そこまでに流れる時間を引く（止まっている所は数えない）"""
    i0, i1 = int(t / .002), int(TSYNC / .002); return CYC * 2 - float(_PL[i0:i1].sum()) * .002
TAU0 = tau_before_sync(0)
def board_tau(t):
    """板の時間（そろってから何秒か）。None はそろった後の止め絵"""
    if t < TSYNC: return tau_before_sync(t)
    if t < T0("b8"): return None
    return TAU0 - (DUR - t)
def board_s(t):
    """その時の板の時間（chordwood の t）"""
    if t < TSYNC: return INTRO + (board_tau(t) % CYC)
    if t < T0("b6"): return INTRO + CYC                                           # 全部そろった所で止める
    if t < T0("b7"):
        k = min(1, (t - T0("b6")) / .5); s0 = INTRO + CYC; return s0 + (INTRO + 9.05 - s0) * (k * k * (3 - 2 * k))
    if t < T0("b8"): return INTRO + 9.05
    return INTRO + (board_tau(t) % CYC)
def paused(t):
    return (not playing(t) and t < TSYNC) or (TSYNC + .25 <= t < T0("b7"))


def px(i): return XL + DX * (i + .5)


def panel(d, y0, y1, a=255):
    d.rectangle([0, y0, W, y1], fill=BG + (a,))


def caption(d, l, t):
    c = l["cap"]; k = min(1, (t - BT[l["id"]]["t0"]) / .15) if l["id"] != "b0" else 1
    if len(c) > 1: d.text((W / 2, 210 + (1 - k) * 8), c[0], font=fnt(42, False), fill=DIM + (int(255 * k),), anchor="mm")
    d.text((W / 2, 318 + (1 - k) * 8), c[-1], font=fnt(76 if len(c[-1]) <= 11 else 62, True), fill=CREAM + (int(255 * k),), anchor="mm", stroke_width=5, stroke_fill=BG)


def counts_row(d, y, vals, hi=None, size=34, unit=None):
    for i, v in enumerate(vals):
        on = hi is None or hi(i)
        d.text((px(i), y), v, font=fnt(size, True), fill=(GOLD if on else (120, 110, 96)) + (255,), anchor="mm")
    if unit: d.text((W / 2, y + 52), unit, font=fnt(30, False), fill=DIM + (255,), anchor="mm")


def quiz(img, t):
    """問題の3つのボール：2秒・3秒・5秒に1回。高さは秒の2乗に比例（同じ重力）"""
    d = ImageDraw.Draw(img, "RGBA"); d.rectangle([0, 470, W, 1540], fill=(20, 15, 12, 225))
    tt = t - T0("b7", .3); PY = 1330
    for j, (p, x, col) in enumerate(((2, 300, (226, 120, 120)), (3, 540, (232, 170, 96)), (5, 780, (226, 204, 110)))):
        hmax = 30 * p * p; d.rectangle([x - 34, PY - hmax - 20, x + 34, PY], fill=(90, 64, 44, 120)); d.rectangle([x - 44, PY, x + 44, PY + 22], fill=(206, 166, 112, 255))
        ph = (tt % p) / p if tt > 0 else 0; y = PY - 4 * hmax * ph * (1 - ph) - 26
        d.ellipse([x - 26, y - 26, x + 26, y + 26], fill=col + (255,), outline=(70, 46, 30, 255), width=3)
        d.text((x, PY + 64), f"{p}秒に1回", font=fnt(34, True), fill=CREAM + (255,), anchor="mm")
    d.text((W / 2, 560), f"{max(0.0, tt):4.1f} 秒", font=fnt(40, False), fill=DIM + (255,), anchor="mm")


def frame(t):
    s = board_s(t); fr = CW["make_frame"](int(round(s * CW["FPS"])))
    img = Image.fromarray(fr).convert("RGBA"); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov, "RGBA")
    l = line_at(t); fx = l["fx"]
    panel(d, 0, 470)
    for y in range(470, 530): d.line([(0, y), (W, y)], fill=BG + (int(255 * (530 - y) / 60),))
    if fx in ("read", "hook"):                                                       # コメントの札
        d.rounded_rectangle([80, 70, 1000, 300], 28, fill=(250, 246, 238, 255)); d.ellipse([112, 102, 168, 158], fill=(150, 130, 200, 255))
        d.text((190, 130), "視聴者さんのコメント", font=fnt(30, False), fill=(110, 100, 92, 255), anchor="lm")
        for j, s_ in enumerate(COMMENT): d.text((112, 200 + j * 54), s_, font=fnt(38, True), fill=(40, 34, 30, 255), anchor="lm")
        d.text((W / 2, 395), l["cap"][-1], font=fnt(70, True), fill=CREAM + (255,), anchor="mm", stroke_width=5, stroke_fill=BG)
    else:
        caption(d, l, t)
    if fx in ("setup", "period", "drift", "key", "half", "quiz", "end", "hook", "read"):
        panel(d, 1470, H)
        for y in range(1430, 1470): d.line([(0, y), (W, y)], fill=BG + (int(255 * (y - 1430) / 40),))
    if fx in ("setup", "key"): counts_row(d, 1520, [str(c) for c in CNT], unit="18秒ではねる回数")
    if fx == "key": d.text((W / 2, 1660), "どれも、ちょうど整数回", font=fnt(46, True), fill=GOLD + (255,), anchor="mm")
    if fx in ("period", "drift"):
        counts_row(d, 1520, [str(c) for c in CNT], size=30); counts_row(d, 1580, [f"{CYC / c:.2f}".rstrip("0").rstrip(".") for c in CNT], size=27)
        d.text((W / 2, 1660), "18 ÷ 回数 ＝ 1回の秒数", font=fnt(40, True), fill=CREAM + (255,), anchor="mm")
    if fx == "half":
        counts_row(d, 1520, [str(c) for c in CNT], hi=lambda i: CNT[i] % 2 == 0, size=30)
        counts_row(d, 1580, [(str(c // 2) if c % 2 == 0 else f"{c / 2:.1f}") for c in CNT], hi=lambda i: CNT[i] % 2 == 0, size=27)
        d.text((W / 2, 1660), "9秒では 回数が半分 → 整数になるのは偶数だけ", font=fnt(34, True), fill=CREAM + (255,), anchor="mm")
    if fx == "end": d.text((W / 2, 1560), "ヒント：最小公倍数", font=fnt(40, True), fill=GOLD + (255,), anchor="mm")
    if fx in ("read", "hook"): d.text((W / 2, 1560), "カノン進行を、落ちるボールで鳴らすと？", font=fnt(36, False), fill=DIM + (255,), anchor="mm")
    if paused(t) and fx != "quiz":                                                    # 一時停止の印
        d.rounded_rectangle([W - 200, 548, W - 56, 604], 14, fill=(20, 15, 12, 200)); d.rectangle([W - 182, 562, W - 172, 590], fill=CREAM + (255,)); d.rectangle([W - 162, 562, W - 152, 590], fill=CREAM + (255,))
        d.text((W - 140, 576), "停止", font=fnt(28, True), fill=CREAM + (255,), anchor="lm")
    img = Image.alpha_composite(img, ov)
    if fx == "quiz": quiz(img, t)
    return np.asarray(img.convert("RGB"))


def audio(path):
    """板の木の音（流れている所だけ）＋クイズの3つのボールの音＋声"""
    D = DUR + 1.5; a = T.Audio(D, mat="wood", max_same=6, window=.012)
    def tn(tau, i): return CW["tones"](int(math.floor(tau / CHL + 1e-6)) % 8)[i]
    prev = None
    for t in np.arange(0, DUR - .02, .002):
        tau = board_tau(t) if (t < TSYNC or t >= T0("b8")) else None
        if tau is not None and prev is not None and playing(t):
            for i in range(NB):
                if math.floor(tau / PER[i] + 1e-9) > math.floor(prev / PER[i] + 1e-9) and abs(t - TSYNC) > .02:
                    a.note(t, tn((math.floor(tau / PER[i] + 1e-9) * PER[i]) % CYC, i), vel=.5 + .2 * (1 - i / NB), pan=.15 + .7 * i / (NB - 1), mat=CW["MATS3"][i % 3])
        prev = tau
    for i in range(NB): a.note(TSYNC, CW["tones"](0)[i], vel=.7, pan=.15 + .7 * i / (NB - 1), mat=CW["MATS3"][i % 3])
    for p, m in ((2, 74), (3, 78), (5, 81)):
        k = 1
        while T0("b7", .3) + k * p < T0("b8"): a.note(T0("b7", .3) + k * p, m, vel=.6, pan=.5, mat="wood"); k += 1
    a.write(f"{BD}/board.wav", room=(.14, 1.1))
    w = wave.open(f"{BD}/board.wav"); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; ch = w.getnchannels(); x = x.reshape(-1, ch)
    if ch == 1: x = np.repeat(x, 2, 1)
    out = np.zeros((int(D * SR), 2), np.float32); n = min(len(x), len(out)); out[:n] = x[:n] * .2                         # 持ち主 12/5「音楽の方がやかましい」：板の音を下げる（.45→.2）
    for b in TL["beats"]:
        v = wave.open(f"build_kaizo/{ID}/{b['id']}.wav"); vs = v.getframerate(); y = np.frombuffer(v.readframes(v.getnframes()), np.int16).astype(np.float32) / 32768
        if v.getnchannels() == 2: y = y.reshape(-1, 2).mean(1)
        if vs != SR: y = np.interp(np.arange(int(len(y) * SR / vs)) / SR, np.arange(len(y)) / vs, y).astype(np.float32)
        s0 = int(b["t0"] * SR); k = min(len(y), len(out) - s0); out[s0:s0 + k] += y[:k, None] * .9
    out *= .9 / max(.9, float(np.abs(out).max()))
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "stills":
        for t in (1, 7, 12, 20, 30, 34, 40, 47, 52): Image.fromarray(frame(t)).resize((360, 640)).save(f"{BD}/s_{t}.jpg", quality=88)
        print("ok"); sys.exit()
    audio(f"{BD}/a.wav"); NF = int(DUR * FPS)
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{BD}/a.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", f"output/{ID}.mp4"], stdin=subprocess.PIPE)
    for f in range(NF):
        ff.stdin.write(frame(f / FPS).tobytes())
        if f % 300 == 0: print("frame", f, flush=True)
    ff.stdin.close(); ff.wait(); print(f"output/{ID}.mp4", round(DUR, 1), "秒")
