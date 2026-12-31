# joya108.py — 除夜の鐘108回をカノン進行で鳴らす（年内最後の1本。持ち主 12/31「バズらせようぜ年内最後に」）
#   根拠：いちばん伸びた「落ちるボール」（193万回）と同じ型。10＋11＋12＋13＋14＋15＋16＋17＝108 なので、玉8個でちょうど108回になる
#   きまり：8個の玉は板の上で休んでいて、同時にはね上がる。18秒の間に左から 10, 11 … 17 回着地する。着地の合計が108回で、101〜108回目は8個が同時に着く。着いたら止まる
#   音：着地した玉が「いまの和音の音」を低い方から1つずつ（鉄の板）。108回目だけ、同時に大きな鐘が鳴る
#   python3 tools/joya108.py info|wav a.wav|still o.jpg t,t|part a b out.mp4
import os, sys, math, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); src = open(os.path.join(HERE, "chordwood.py"), encoding="utf-8").read(); src = src[:src.index('if __name__ == "__main__":')]
def rep(a, b):
    global src
    assert a in src, a[:60]; src = src.replace(a, b, 1)
rep('NB, CYC, INTRO, OUTRO = 10, float(os.environ.get("CYC", "18")), .9, 2.8', 'NB, CYC, INTRO, OUTRO = 8, 18.0, .9, 4.6')
rep("CYC / (12 + i)", "CYC / (10 + i)"); rep("PADY = 72, 1008, 1330", "PADY = 60, 1020, 1330"); rep("RB = 25", "RB = 31"); rep("K.canon_tones(ci, 52, 110)[:NB]", "K.canon_tones(ci, 50, 110)[:NB]")
a = src.index("def ypos(i, t):"); b = src.index("EV = landings()")
src = src[:a] + '''def ypos(i, t):
    if t <= INTRO or t >= INTRO + CYC - 1e-6: return 0.0
    ph = (t - INTRO) % PER[i]; return .5 * G * ph * (PER[i] - ph)
def landings(): return sorted((INTRO + k * PER[i], i) for i in range(NB) for k in range(1, 11 + i))
''' + src[b:]
rep("PAD = [board(int(DX) - 14, 34, 60 + i) for i in range(NB)]", "BRZ = (np.array([.72, .55, .30], np.float32), np.array([.50, .40, .24], np.float32)); PAD = [board(int(DX) - 14, 38, 60 + i, BRZ) for i in range(NB)]")
rep("nland = int(np.searchsorted(TE, t, \"right\"))", "nland = int(np.searchsorted(TE, t + 1e-6, \"right\")); fin = t - INTRO - CYC; buf += (.16 * math.exp(-fin / .9) if fin >= 0 else 0) * np.array([1.0, .80, .48], np.float32)")
a = src.index("        INK = (246, 238, 226, 255)"); b = src.index("    out = T.to_frame(buf, draw, grain=fi)")
src = src[:a] + '''        gold = (255, 214, 128, 255); left = 108 - nland
        if left:
            T.fit_text(d, (W / 2, 180), "除夜の鐘108回まで", 70, 960, (246, 238, 226, 255)); d.text((W / 2, 322), f"あと{left}回", font=T.fnt(136), fill=gold, anchor="mm")
        else: d.text((W / 2, 280), "108", font=T.fnt(230), fill=gold, anchor="mm")
        d.text((W / 2, 446), "108 NEW YEAR'S EVE BELLS  ·  CANON CHORDS", font=T.fnt(28, False), fill=(206, 192, 170, 255), anchor="mm")
        for i in range(NB):
            x = XL + (i + .5) * DX; c_ = sum(1 for q, j in EV if j == i and q <= t + 1e-6); e_ = ST[i][0]; k = math.exp(-e_ / .2) if e_ < 1.5 else 0; d.text((x, PADY + 104), str(c_), font=T.fnt(58), fill=tuple(int(u + (v - u) * k) for u, v in zip((214, 202, 184), (255, 222, 140))) + (255,), anchor="mm")
        d.text((W / 2, 1580), "10 + 11 + 12 + 13 + 14 + 15 + 16 + 17 = 108", font=T.fnt(38), fill=(232, 220, 200, 255), anchor="mm")
        names = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
        for k, nm in enumerate(names): on = t >= INTRO and k == ci; d.text((W / 2 + (k - 3.5) * 108, 1690), nm, font=T.fnt(50 if on else 36, on), fill=(gold if on else (140, 124, 104, 255)), anchor="mm")
        if fin > .5: d.text((W / 2, 1800), "HAPPY NEW YEAR", font=T.fnt(50), fill=(255, 226, 150, int(255 * min(1, (fin - .5) / .5))), anchor="mm")
''' + src[b:]
G_ = {"__name__": "joya_base", "__file__": os.path.join(HERE, "chordwood.py")}; exec(compile(src, "joya_src", "exec"), G_); T, K = G_["T"], G_["K"]; W, H, FPS, DUR, NF, EV, INTRO, CYC, NB = (G_[k] for k in ("W", "H", "FPS", "DUR", "NF", "EV", "INTRO", "CYC", "NB")); frame = G_["make_frame"]
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info": from collections import Counter; q = Counter(round(e[0], 4) for e in EV); print("着地", len(EV), "最後に同時", q[max(q)], "長さ", round(DUR, 2), "コマ", NF, "着地の回数", [sum(1 for e in EV if e[1] == i) for i in range(NB)])
    if c == "wav":
        import soundfile as sf; SR = T.SR; N = int(SR * (DUR + 1)); st = np.zeros((N, 2), np.float32)
        def put(x, t, pan, g): a0 = int(t * SR); k = min(len(x), N - a0); st[a0:a0 + k, 0] += x[:k] * math.cos(pan * math.pi / 2) * g; st[a0:a0 + k, 1] += x[:k] * math.sin(pan * math.pi / 2) * g
        for n, (t, i) in enumerate(EV): vel = .66 + .16 * (1 - i / NB); put(K.knock(G_["tones"](G_["chord_at"](t))[i], vel, "ironlong", n % 7), t, .2 + .6 * i / (NB - 1), vel * (.5 if t > INTRO + CYC - .001 else 1))
        pk = np.abs(st).max(); tt = np.arange(int(SR * 5)) / SR; bell = sum(a * (np.sin(2 * np.pi * f * tt) + .8 * np.sin(2 * np.pi * (f + dt) * tt)) * np.exp(-tt / d) for f, a, d, dt in ((73.42, .5, 3.6, .9), (146.83, 1.0, 3.2, 1.2), (220.2, .55, 2.2, 1.6), (293.9, .45, 1.6, 1.9), (441.5, .22, 1.0, 2.3), (622, .12, .5, 3))); r = np.random.default_rng(1); bell = (bell + np.convolve(r.normal(0, 1, len(tt)), np.ones(40) / 40, "same") * np.exp(-tt / .03) * 1.5) * np.minimum(1, tt / .004); put((bell / np.abs(bell).max()).astype(np.float32), INTRO + CYC, .5, pk * .85)
        x = K.room(st, .12, 1.3)[:int(SR * DUR)]; tt = np.arange(len(x)) / SR; x *= np.minimum(1, (DUR - tt) / .9)[:, None]; sf.write(sys.argv[2], x * (.89 / np.abs(x).max()), SR, subtype="PCM_24")
    if c == "still":
        from PIL import Image
        for i, t in enumerate(sys.argv[3].split(",")): Image.fromarray(frame(round(float(t) * FPS))).save(sys.argv[2].replace(".jpg", f"_{i}.jpg"), quality=92)
    if c == "part":
        a, b = int(sys.argv[2]), min(NF, int(sys.argv[3])); pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, b): pr.stdin.write(np.ascontiguousarray(frame(fi)).tobytes())
        pr.stdin.close(); pr.wait(); print("done", a, b)
