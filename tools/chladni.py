# chladni.py — 音を鳴らすと、砂が模様になる（クラドニ図形）。持ち主 12/16「とにかく物理数学音楽。キラーコンテンツ作ろう」→ 案に「いいね」
#   四角い板（ふちは自由、真ん中で支える）に砂。板のふるえ方は u(x,y) = cos(mπx)cos(nπy) ± cos(nπx)cos(mπy)（四角い板のふるえ方の近似式）
#   砂の動き：1つぶごとに、その場所のふるえの大きさ |u| に比例した幅で、でたらめな向きにはねる。ふるえない線（u=0）に来ると止まる → 線に集まる
#   音と模様の対応：板の音の高さは m²+n² に比例する。カノンの和音の根音（レ ラ シ ファ♯ ソ レ ソ ラ）ごとに、高さがいちばん近い (m,n) を使う（ずれは最大3%ほど）
#     レ3=20 (2,4)／ラ3≈30→29 (2,5)／シ3≈33.6→34 (3,5)／ファ♯3≈25.2→25 (3,4)／ソ3≈26.7→26 (1,5)／レ4=40 (2,6)／ソ4≈53.4→53 (2,7)／ラ4≈59.9→61 (5,6)
#   音：根音の持続音（正弦波と倍音）＋和音の3度・5度をうすく。砂の「ザッ」は、砂つぶの動きの大きさに合わせた雑音。足した旋律はない
#   1周 24秒（和音1つ3秒）。2周計算して2周めを使い、終わりの0.3秒で頭に溶かしてループ
#   python3 tools/chladni.py stills ／ all → output/chladni1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
CL = 3.0; NCH = 8; DUR = CL * NCH; NF = int(DUR * FPS)
MODES = [(2, 4, 1), (2, 5, -1), (3, 5, 1), (3, 4, -1), (1, 5, 1), (2, 6, -1), (2, 7, 1), (5, 6, -1)]
MIDI = [50, 57, 59, 54, 55, 62, 67, 69]; NAME_JA = ["レ", "ラ", "シ", "ファ♯", "ソ", "レ", "ソ", "ラ"]; NAME_EN = ["D", "A", "B", "F♯", "G", "D", "G", "A"]
PX0, PY0, PL = 100, 470, 880                                                # 板の左上と一辺
def u_of(x, y, mode):
    m, n, s = mode; return np.cos(m * np.pi * x) * np.cos(n * np.pi * y) + s * np.cos(n * np.pi * x) * np.cos(m * np.pi * y)
def simulate(N=70000, seed=4):
    """砂つぶの位置（0..1）を、2周ぶん。2周めの毎フレームの点と、動きの大きさを返す"""
    rng = np.random.default_rng(seed); p = rng.random((N, 2)).astype(np.float32); frames = []; energy = []
    for f in range(2 * NF):
        ci = (f // int(CL * FPS)) % NCH; tc = (f % int(CL * FPS)) / FPS; mode = MODES[ci]
        amp = .016 * (1 + 1.6 * math.exp(-tc / .25)) * min(1, tc / .06 + .2)    # 鳴りはじめは強くふるえる
        mv = 0.0
        for _ in range(2):
            a = np.abs(u_of(p[:, 0], p[:, 1], mode)).astype(np.float32); d = rng.standard_normal((N, 2)).astype(np.float32) * (amp * a)[:, None]
            p += d; np.clip(p, .004, .996, out=p); mv += float(np.abs(d).mean())
        if f >= NF: frames.append((p * 65535).astype(np.uint16)); energy.append(mv)
    return frames, np.array(energy)
def plate_bg():
    b = C.BG.copy() * .55; sh = np.zeros((H, W), np.float32); cv2.rectangle(sh, (PX0 + 10, PY0 + 18), (PX0 + PL + 10, PY0 + PL + 18), 1.0, -1); sh = cv2.GaussianBlur(sh, (0, 0), 22)
    b *= (1 - .6 * sh)[..., None]
    yy, xx = np.mgrid[0:PL, 0:PL].astype(np.float32) / PL; rng = np.random.default_rng(1)
    pl = np.empty((PL, PL, 3), np.float32); base = .085 + .03 * (1 - yy) + .012 * cv2.GaussianBlur(rng.random((PL, PL)).astype(np.float32), (0, 0), 30)   # つや消しの黒い鉄板
    pl[:] = base[..., None] * np.array([1.0, .98, .95], np.float32)
    pl[:3] += .10; pl[:, :3] += .06; pl[-3:] *= .5; pl[:, -3:] *= .6
    b[PY0:PY0 + PL, PX0:PX0 + PL] = pl; c = (PX0 + PL // 2, PY0 + PL // 2)
    cv2.circle(b, (c[0] + 2, c[1] + 3), 13, (.02, .02, .02), -1, cv2.LINE_AA); cv2.circle(b, c, 11, (.62, .50, .30), -1, cv2.LINE_AA); cv2.circle(b, (c[0] - 3, c[1] - 3), 3, (.86, .76, .52), -1, cv2.LINE_AA)   # 真ん中の止め具
    return b
SAND = np.array([.93, .86, .70], np.float32)
def make_renderer(frames):
    ST = plate_bg(); SS = 1
    def frame(fi):
        t = fi / FPS; ci = int(t // CL) % NCH; tc = t - CL * int(t // CL); p = frames[fi % NF].astype(np.float32) / 65535 * (PL - 1)
        hst = np.zeros((PL, PL), np.float32); np.add.at(hst, (p[:, 1].astype(np.int32), p[:, 0].astype(np.int32)), 1.0)
        den = cv2.GaussianBlur(hst, (0, 0), 1.1); a = 1 - np.exp(-den * .9); a2 = cv2.GaussianBlur(a, (0, 0), 6)
        buf = ST.copy(); reg = buf[PY0:PY0 + PL, PX0:PX0 + PL]; reg[:] = reg * (1 - a[..., None]) + SAND * (.80 + .20 * np.clip(a2 * 1.5, 0, 1))[..., None] * a[..., None]
        def draw(d):
            INK = (246, 238, 226, 255); al = int(255 * min(1, tc / .25))
            T.fit_text(d, (W / 2, 150), T.tr("音を鳴らすと", "Play a note,"), 70, 980, (255, 214, 128, 255))
            T.fit_text(d, (W / 2, 240), T.tr("砂が模様になる", "and the sand draws a pattern"), 70, 980, INK)
            hz = K.mtof(MIDI[ci]); T.fit_text(d, (W / 2, 370), T.tr(f"{NAME_JA[ci]}　{hz:.0f} Hz", f"{NAME_EN[ci]}  {hz:.0f} Hz"), 62, 980, (255, 226, 150, al))
            if t < CL: cap = T.tr("砂は、板がふるえない場所に集まる", "Sand gathers where the plate stays still")
            elif t < 3 * CL: cap = T.tr("音を変えると、模様も変わる", "Change the note, change the pattern")
            elif t < 5 * CL: cap = T.tr("鳴らしているのは、カノンの和音", "These are the chords of Pachelbel's Canon")
            elif t < 7 * CL: cap = T.tr("音が高いほど、模様は細かくなる", "Higher notes make finer patterns")
            else: cap = T.tr("次の音で、最初の模様にもどる", "The next note brings back the first pattern")
            T.fit_text(d, (W / 2, 1480), cap, 52, 980, (255, 226, 150, 255))
            T.fit_text(d, (W / 2, 1580), T.tr(f"和音 {ci + 1}／8", f"Chord {ci + 1} / 8"), 40, 980, (226, 216, 198, 255), bold=False)
            T.fit_text(d, (W / 2, 1800), T.tr("模様は、板のふるえ方の式から計算しています", "Patterns computed from the plate's vibration modes"), 32, 980, (190, 178, 160, 255), bold=False)
        return T.to_frame(buf, draw, grain=fi)
    return frame
def audio(path, energy):
    n = int(DUR * SR); t = np.arange(n) / SR; x = np.zeros((n, 2), np.float32); rng = np.random.default_rng(2)
    for ci in range(NCH):
        t0 = ci * CL; tt = t - t0; env = np.clip(tt / .12, 0, 1) * np.clip((CL + .5 - tt) / .5, 0, 1) * (tt >= 0); f0 = K.mtof(MIDI[ci])
        tone = np.sin(2 * np.pi * f0 * t) + .28 * np.sin(2 * np.pi * 2 * f0 * t + .4) + .10 * np.sin(2 * np.pi * 3 * f0 * t + 1.1)
        tone *= 1 + .05 * np.sin(2 * np.pi * 4.3 * t)                                            # ごくゆるいゆれ
        r, th, fi5 = K.CANON[ci]; soft = .22 * np.sin(2 * np.pi * K.mtof(th + 12) * t) + .22 * np.sin(2 * np.pi * K.mtof(fi5 + 12) * t)
        g = .16 * min(1.0, (220 / f0) ** .5); s = (tone * g + soft * .10) * env
        tail = int((t0 + CL + .5) * SR)
        if tail > n: k = tail - n; idx = np.arange(n, tail) / SR; pass
        x[:, 0] += s.astype(np.float32); x[:, 1] += s.astype(np.float32)
    # ループ：最後の和音の消えぎわ（0.5秒）を頭に重ねる
    tt = t + DUR - (NCH - 1) * CL; f0 = K.mtof(MIDI[-1]); env = np.clip((CL + .5 - tt) / .5, 0, 1); head = (np.sin(2 * np.pi * f0 * (t + DUR)) * .16 * min(1.0, (220 / f0) ** .5) * env).astype(np.float32); x[:, 0] += head; x[:, 1] += head
    e = np.interp(t, np.arange(NF) / FPS, energy / energy.max()); noise = rng.standard_normal(n).astype(np.float32)                                     # 砂の音：動きの大きさに合わせた高い雑音
    spec = np.fft.rfft(noise); fr = np.fft.rfftfreq(n, 1 / SR); spec *= np.exp(-((np.log(np.maximum(fr, 1) / 5200)) / .45) ** 2); hiss = np.fft.irfft(spec, n).astype(np.float32); hiss /= np.abs(hiss).max()
    nl = hiss * (e ** 1.3) * .22; x[:, 0] += nl * .95; x[:, 1] += np.roll(nl, 37) * .95
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CL, DUR + 1, .02)[:n]
    if under.ndim == 1: x += under[:, None]
    else: x += under[:n]
    ir_n = int(1.2 * SR); ir = (rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / (.28 * SR))).astype(np.float32); ir /= np.sqrt((ir ** 2).sum())
    from scipy.signal import fftconvolve
    wet = np.stack([fftconvolve(x[:, c], ir)[: n + ir_n] for c in (0, 1)], 1); y = x.copy(); y += .16 * wet[:n]; tl = wet[n:]; y[: len(tl)] += .16 * tl
    y *= .8 / np.abs(y).max()
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_chladni", exist_ok=True)
    frames, energy = simulate(); fr = make_renderer(frames); F0 = [None]
    def mk(fi):
        f = fr(fi); t = fi / FPS
        if t > DUR - .3:
            if F0[0] is None: F0[0] = fr(0)
            a = (t - (DUR - .3)) / .3; f = (f.astype(np.float32) * (1 - a) + F0[0].astype(np.float32) * a).astype(np.uint8)
        return f
    if cmd == "stills": print(T.stills(NF, mk, "build_chladni/s", at=(.1 / DUR, 2.8 / DUR, 5.8 / DUR, 8.8 / DUR, 14.8 / DUR, 17.8 / DUR, 20.8 / DUR, 23.6 / DUR))); sys.exit()
    out = f"output/chladni1_{T.LANG}.mp4"; audio("build_chladni/a.wav", energy); T.encode(NF, mk, "build_chladni/a.wav", out); print(out)
