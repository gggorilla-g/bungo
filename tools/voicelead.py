# voicelead.py — カノン進行を1音から組み立てる（長尺の土台。横 1920×1080・30コマ）
#   持ち主 12/8：参考の画面録画（1つの音が11の声部に分かれ、和音が替わるたびに線がなめらかに動く）を見て
#     「こんくらいの緻密さとクオリティのやつ作りたい 洗練された感じ。幼稚じゃない大人っぽい感じ」→ 長尺を「両方」（作業用・睡眠用と、企画もの）
#   参考からまねるのは「しくみ」と「緻密さ」だけ。色・字・音・配置はこちらで作る（暗い藍と墨、つや消し、光はひかえめ）
#   しくみ：
#     ・声部（線）1本＝1つの音の流れ。横が時間（右から左へ流れ、左寄りの縦線が「いま」）、縦が音の高さ
#     ・和音が替わるとき、各声部は「次の和音の音のうち、いちばん近い音」へ動く（声部の進行＝ボイスリーディング）。音の数をそろえながら、動きの合計が最小になる組み合わせを探す
#     ・まわるごとに声部を足す：1周め 4声（三和音）→ 2周め 7の和音 → 3周め 9の和音 → 4周め 11・13（いちばん多いところで11声）
#     ・最初は1つのドから、線が分かれて広がる
#   python3 tools/voicelead.py stills ／ test（4周）→ output/voicelead_test.mp4
import itertools, math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import pleasant as P
W, H, FPS = 1920, 1080, 30
T.W, T.H, T.FPS = W, H, FPS
BD = "build_voicelead"; os.makedirs(BD, exist_ok=True)

# ---- 和音（ハ長調のカノン進行 C G Am Em F C F G）。各周の名前・度数・音（ピッチクラス）・根音
NAMES = ["C", "G", "Am", "Em", "F", "C", "F", "G"]; DEG = ["I", "V", "vi", "iii", "IV", "I", "IV", "V"]
ROOT = [0, 7, 9, 4, 5, 0, 5, 7]
EXT = {  # 周ごとに足す音（根音からの半音数）と、和音の名前のうしろ
    0: {"C": ([0, 4, 7], ""), "G": ([0, 4, 7], ""), "Am": ([0, 3, 7], ""), "Em": ([0, 3, 7], ""), "F": ([0, 4, 7], "")},
    1: {"C": ([0, 4, 7, 11], "maj7"), "G": ([0, 4, 7, 10], "7"), "Am": ([0, 3, 7, 10], "7"), "Em": ([0, 3, 7, 10], "7"), "F": ([0, 4, 7, 11], "maj7")},
    2: {"C": ([0, 4, 7, 11, 14], "maj9"), "G": ([0, 4, 7, 10, 14], "9"), "Am": ([0, 3, 7, 10, 14], "9"), "Em": ([0, 3, 7, 10], "7"), "F": ([0, 4, 7, 11, 14], "maj9")},
    3: {"C": ([0, 4, 7, 11, 14], "maj9"), "G": ([0, 4, 7, 10, 14, 21], "13"), "Am": ([0, 3, 7, 10, 14, 17], "11"), "Em": ([0, 3, 7, 10, 17], "11"), "F": ([0, 4, 7, 11, 14, 18], "maj9♯11")},
}
NVOICE = [4, 6, 9, 11]                                           # 周ごとの声部の数（根音は1本、上の声部が残り）
NOTE = ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"]

def chord(rd, k):
    nm = NAMES[k]; iv, suf = EXT[min(rd, 3)][nm]; r = ROOT[k]
    base = nm[:-1] if nm.endswith("m") else nm; q = "m" if nm.endswith("m") else ""
    if suf in ("maj7", "maj9", "maj9♯11"): label = base + suf
    else: label = base + q + suf
    return label, [(r + i) % 12 for i in iv], r

def lead(prev, pcs, root, n):
    """prev（前の声部の高さ、低い順）から、n 声で和音 pcs へ。根音はいちばん下。
       上の声部は、和音の音の中から重ならない高さを n-1 個えらぶ：和音の音を全部ふくむ組み合わせのうち、低い順に前の声部と結んだときの動きの合計が最小のもの。
       声部が増えるときは、いちばん上の声部を写して「そこから分かれる」とみなす"""
    cand_b = [m for m in range(36, 56) if m % 12 == root]; bass = min(cand_b, key=lambda m: abs(m - prev[0]))
    nu = n - 1; up = sorted(prev[1:])
    while len(up) < nu: up.append(up[-1])
    if len(up) > nu: up = [up[i] for i in np.round(np.linspace(0, len(up) - 1, nu)).astype(int)]   # 声部が減るときは、上下にまんべんなく残す（いちばん上の線が大きく飛ばないように）
    lo, hi = max(bass + 3, min(up) - 8), min(88, max(up) + 12 + 2 * max(0, nu - len(prev) + 1))
    pool = [m for m in range(lo, hi + 1) if m % 12 in pcs]
    need = set(pcs) - {bass % 12}
    best, bc = None, 1e18
    for combo in itertools.combinations(pool, nu):
        if not need <= {m % 12 for m in combo} and len(need) <= nu: continue
        c = sum(abs(a - b) for a, b in zip(combo, up)) + sum(1.5 for a, b in zip(combo, combo[1:]) if b - a <= 2) + (2.0 if combo[0] - bass < 7 else 0)
        if c < bc: best, bc = combo, c
    if best is None: best = tuple(pool[:nu])
    return [bass] + list(best)

# ---- 曲の段取り
SLEEP = os.environ.get("VL_MODE") == "sleep"                     # 12/9「完成したら睡眠用として即アップしていい」
CH = 6.0 if SLEEP else 3.0                                      # 和音1つの秒
RSEQ = [0, 1, 2, 3, 3, 2, 1, 0] if SLEEP else [0, 1, 2, 3]       # 睡眠用：声部を増やして、また減らし、最後は1つのドにもどる（そこから次の1回へ）
def plan():
    ev = []; prev = [60]
    for ri, rd in enumerate(RSEQ):
        for k in range(8):
            label, pcs, r = chord(rd, k); n = NVOICE[min(rd, 3)]
            v = lead(prev, pcs, r, n) if ev else lead([48, 60, 60, 60], pcs, r, n)
            ev.append(dict(t=len(ev) * CH, rd=rd, k=k, label=label, deg=DEG[k], v=v, pcs=pcs)); prev = v
    if SLEEP: ev.append(dict(t=len(ev) * CH, rd=0, k=0, label="C", deg="I", v=[60] * len(prev), pcs=[0], merge=True))   # 全部の声部が1つのドに集まる
    return ev
EV = plan(); CYC = len(EV) * CH; DUR = CYC if SLEEP else CYC + 4

# ---- 絵
PX0 = 640                                                       # 「いま」の縦線の x
SPX = 260 / CH                                                  # 1秒あたりの横の移動（px）
def py(m): return 860 - (m - 36) * 13.2                         # 高さ→画面の y
VCOL = [(.80, .66, .46), (.78, .56, .50), (.72, .52, .62), (.58, .54, .72), (.48, .62, .74), (.46, .68, .64), (.56, .70, .52), (.72, .70, .48), (.82, .62, .40), (.70, .48, .48), (.60, .60, .66)]
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top, bot = np.array([.055, .060, .085]), np.array([.030, .040, .050])
    v = (yy / H)[..., None]; b = top * (1 - v) + bot * v
    b += (np.exp(-(((xx - PX0) / 700) ** 2 + ((yy - 420) / 420) ** 2)) * .025)[..., None] * np.array([.6, .7, 1.0])
    rng = np.random.default_rng(5); n = rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32); n = cv2.resize(cv2.GaussianBlur(n, (0, 0), 3), (W, H)); b += (n * .006)[..., None]
    return np.clip(b, 0, 1)
BG = make_bg()
F_CH = ImageFont.truetype("bigface/fonts/ZenOldMincho-Medium.ttf", 120); F_CHS = ImageFont.truetype("bigface/fonts/ZenOldMincho-Medium.ttf", 58)
F_SM = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 22) if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf") else F_CHS
F_SYM = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 52)
F_TINY = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 16) if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf") else F_CHS

def voice_at(t):
    """時刻 t の各声部の高さ（なめらかに移る）と、本数"""
    if SLEEP: t = t % CYC                                         # 睡眠用は1回ぶんをくり返すので、前後もつながった形で描く
    i = max(0, min(len(EV) - 1, int(t // CH))); a = EV[i]; u = (t - a["t"]) / CH
    if i == 0:                                                   # 1つの音（ド）から分かれる
        k = T.sstep(.15, .75, u); return [60 + (m - 60) * k for m in a["v"]], len(a["v"])
    b = EV[i - 1]; k = T.sstep(0, .65 if a.get("merge") else .22, u)                        # 和音が替わってすぐ、0.22 往復ぶんでなめらかに移る
    pv = b["v"][:]; tv = a["v"][:]
    while len(pv) < len(tv): pv.append(pv[-1])
    if len(pv) > len(tv):                                         # 声部が減るとき：あまった声部は、いちばん近い声部へ寄って重なる
        tv = tv + [min(tv[1:] or tv, key=lambda m: abs(m - p)) for p in pv[len(tv):]]
    return [p + (m - p) * k for p, m in zip(pv, tv)], len(tv)

def ev_x(t):
    offs = (-CYC, 0, CYC) if SLEEP else (0,)
    return [(e, PX0 + (e["t"] + o - t) * SPX) for o in offs for e in EV]
XS = np.arange(W, dtype=np.float32); FADE = np.repeat(np.where(XS < PX0, .95, .95 - .70 * np.clip((XS - PX0) / 900, 0, 1))[None, :], H, 0).astype(np.float32)
def draw_lines(buf, t):
    lay = np.zeros((H, W), np.float32); col = np.zeros((H, W, 3), np.float32)
    x0t = t - PX0 / SPX; x1t = t + (W - PX0) / SPX
    ts = np.arange(x0t, x1t, 1 / 30) if SLEEP else np.arange(max(0, x0t), min(DUR, x1t), 1 / 30)
    if len(ts) < 2: return
    vs = [voice_at(tt) for tt in ts]; nmax = max(n for _, n in vs)
    for j in range(nmax):
        pts = []
        for tt, (v, n) in zip(ts, vs):
            if j < n: pts.append((PX0 + (tt - t) * SPX, py(v[j])))
            elif pts: break
        if len(pts) < 2: continue
        p = (np.array(pts) * 8).round().astype(np.int32)
        c = tuple(float(x) for x in VCOL[j % len(VCOL)])
        cv2.polylines(col, [p], False, c, 2 * 8 // 2, cv2.LINE_AA, 3); cv2.polylines(lay, [p], False, 1.0, 2 * 8 // 2, cv2.LINE_AA, 3)
    fade = FADE                                                   # 過ぎた線ははっきり、先の線は薄く
    a = np.clip(lay, 0, 1) * fade; buf[:] = buf * (1 - a[..., None]) + col * fade[..., None]
    sm = cv2.resize(col, (W // 4, H // 4), interpolation=cv2.INTER_AREA); g = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 2.0), (W, H)) * .55   # にじみは1回だけ（縮めてぼかす）
    buf[:] += g * fade[..., None]
    # 和音の替わり目の細い縦線（時間の目盛り）
    for e, x in ev_x(t):
        if -10 < x < W + 10: cv2.line(buf, (int(x), 285), (int(x), 900), (.16, .17, .22), 1, cv2.LINE_AA)
    cv2.line(buf, (PX0, 270), (PX0, 920), (.42, .40, .36), 1, cv2.LINE_AA)
    # いまの点
    v, n = voice_at(t); tc = t % CYC if SLEEP else t; i = max(0, min(len(EV) - 1, int(tc // CH))); e = tc - EV[i]["t"]
    for j in range(n):
        c = VCOL[j % len(VCOL)]; y = py(v[j]); g = .55 * math.exp(-e / .6) + .18
        T.add_glow(buf, T.glow(14), PX0, y, tuple(int(255 * x) for x in c), g)
        cv2.circle(buf, (PX0, int(y)), 5, tuple(min(1, x * 1.25) for x in c), -1, cv2.LINE_AA)

KEYS_Y, KEY_W = 960, 1600 / 52
def draw_keys(buf, t):
    v, n = voice_at(t); on = {}
    tc = t % CYC if SLEEP else t; i = max(0, min(len(EV) - 1, int(tc // CH)))
    for j, m in enumerate(EV[i]["v"]): on[m] = VCOL[j % len(VCOL)]
    x0 = (W - 1600) / 2; wi = 0; whites = []
    for m in range(36, 89):
        if m % 12 in (1, 3, 6, 8, 10): continue
        x = x0 + wi * KEY_W; whites.append((m, x)); wi += 1
    for m, x in whites:
        c = on.get(m); base = (.20, .21, .24) if c is None else tuple(.25 + .6 * k for k in c)
        cv2.rectangle(buf, (int(x + 1), KEYS_Y), (int(x + KEY_W - 1), KEYS_Y + 70), base, -1)
    for m in range(36, 89):
        if m % 12 not in (1, 3, 6, 8, 10): continue
        xw = [x for mm, x in whites if mm == m - 1][0] + KEY_W * .68; c = on.get(m)
        cv2.rectangle(buf, (int(xw), KEYS_Y), (int(xw + KEY_W * .62), KEYS_Y + 42), (.07, .07, .09) if c is None else tuple(.2 + .6 * k for k in c), -1)

def frame(fi):
    t = fi / FPS; buf = BG.copy(); draw_lines(buf, t); draw_keys(buf, t)
    tc = t % CYC if SLEEP else t
    i = max(0, min(len(EV) - 1, int(tc // CH))); a = EV[i]; u = tc - a["t"]
    def draw(d):
        al = int(150 + 105 * min(1, u / .3)) if (i or SLEEP) else int(255 * T.sstep(.2, .8, u / CH))   # 名前が一瞬消えないように、うすい所から出す
        lab = a["label"]; m = 0
        while m < len(lab) and (lab[m].isupper() or lab[m] in "♯♭"): m += 1
        head, tail = lab[:m], lab[m:]
        wh = d.textlength(head, font=F_CH); wt = d.textlength(tail, font=F_CHS) if tail else 0; x = W / 2 - (wh + 10 + wt) / 2
        d.text((x, 30), head, font=F_CH, fill=(236, 226, 206, al))
        if tail: d.text((x + wh + 10, 80), tail, font=F_CHS if "♯" not in tail else F_SYM, fill=(214, 204, 186, al))
        notes = "  ".join(NOTE[p] for p in sorted(set(a["pcs"]), key=lambda p: (p - ROOT[a["k"]]) % 12))
        d.text((W / 2, 206), a["deg"], font=F_SM, fill=(170, 164, 150, al), anchor="mm")
        d.text((W / 2, 236), notes, font=F_TINY, fill=(150, 146, 136, al), anchor="mm")
        for e, x in ev_x(t):                                     # 時間の目盛りの上に、小さく和音名
            if 0 < x < W - 40 and e is not a: d.text((x + 6, 262), e["label"], font=F_TINY, fill=(120, 118, 112, 160))
        d.text((60, 1046), "ONE NOTE, EIGHT CHORDS", font=F_TINY, fill=(120, 118, 112, 200))
    return T.to_frame(buf, draw, grain=fi)

def audio(wav):
    mx = P.Mix(DUR + 3)
    for e in EV:
        for j, m in enumerate(e["v"]):
            vel = (.40 if j == 0 else .26) * (1.0 if e["rd"] else 1.0); mx.add(e["t"] + .01 * j, m, "felt", vel=vel, pan=.5 + .32 * ((j / max(1, len(e["v"]) - 1)) - .5), human=False)
    return mx.write(wav, reverb=.20, dur=DUR)

def audio_cycle():
    """睡眠用：1回ぶん。残響のしっぽは頭に足して、つなぎ目なしでくり返せる形に"""
    import wave
    mx = P.Mix(CYC + 8)
    for e in EV:
        vs = sorted(set(e["v"]))
        for j, m in enumerate(vs):
            mx.add(e["t"] + .045 * j, m, "felt", vel=(.30 if j == 0 else .17), pan=.5 + .30 * ((j / max(1, len(vs) - 1)) - .5), human=False)   # 下から上へ、そっと分けて鳴らす
    mx.write(f"{BD}/ac.wav", reverb=.24, dur=CYC + 8)
    with wave.open(f"{BD}/ac.wav") as w: c = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32) / 32768
    C = int(round(CYC * 48000)); lp = c[:C].copy(); lp[:len(c) - C] += c[C:]
    return lp

def build_sleep(reps, out):
    import subprocess, wave
    NF = int(round(CYC * FPS)); cyc = f"{BD}/cycle.mp4"
    if not os.path.exists(cyc):
        p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-g", "300", cyc + ".tmp.mp4"], stdin=subprocess.PIPE)
        for k in range(NF): p.stdin.write(np.ascontiguousarray(frame(k)).tobytes())
        p.stdin.close(); p.wait(); os.replace(cyc + ".tmp.mp4", cyc)
    lp = audio_cycle(); g = .5 / max(1e-6, np.abs(lp).max()); fi, fo = 3 * 48000, 6 * 48000
    with wave.open(f"{BD}/a_sleep.wav", "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
        for k in range(reps):
            y = lp * g
            if k == 0: y = y.copy(); y[:fi] *= (np.arange(fi) / fi)[:, None]
            if k == reps - 1: y = y.copy(); y[-fo:] *= (1 - np.arange(fo) / fo)[:, None]
            w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    with open(f"{BD}/list.txt", "w") as f:
        for _ in range(reps): f.write(f"file '{os.path.abspath(cyc)}'\n")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list.txt", "-i", f"{BD}/a_sleep.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-af", "loudnorm=I=-18:TP=-2:LRA=11", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(reps * CYC / 60, 1), "分")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "test"; NF = int(DUR * FPS)
    for e in EV[:8] + EV[24:32]: print(e["label"], e["v"])
    if cmd == "sleep":                                             # VL_MODE=sleep python3 tools/voicelead.py sleep 10 → 約64分
        build_sleep(int(sys.argv[2]) if len(sys.argv) > 2 else 10, "output/voicelead_sleep_ja.mp4"); sys.exit()
    if cmd == "stills":
        ims = [Image.fromarray(frame(int(s * FPS))).resize((960, 540)) for s in (1.0, 2.6, 3.5, 25.0, 52.0, 80.0)]
        sh = Image.new("RGB", (960 * 3, 540 * 2))
        for k, im in enumerate(ims): sh.paste(im, ((k % 3) * 960, (k // 3) * 540))
        sh.save(f"{BD}/s_sheet.jpg", quality=86); print(f"{BD}/s_sheet.jpg"); sys.exit()
    os.makedirs("output", exist_ok=True); audio(f"{BD}/a.wav"); T.encode(NF, frame, f"{BD}/a.wav", "output/voicelead_test.mp4"); print("output/voicelead_test.mp4")
