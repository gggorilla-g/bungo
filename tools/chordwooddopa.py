# -*- coding: utf-8 -*-
# chordwooddopa.py — 落ちるカノン（chordwood1、GMPjJfwisRo、172万回）を、見せ場まで行く形にしたもの
#   12/31 持ち主「落ちるカノンをドパ仕様にしてみて」「ドパ仕様というのはドパの人たちに響くようにという意味」
#   根拠（数字）：坂のショートのいちばん上のコメント「1番ドパれる部分来なくて寸止め」378いいね → 見せ場を出したドパカノンが83万回。
#                 落ちるボールのコメントでは「一瞬ほぼカノン」に1,810いいね（カノンに聞こえた瞬間がいちばん喜ばれた）
#   きまり（元と同じ）：10個の玉が板の上ではね続ける。1周のあいだに左から 12, 13 … 21 回はねる。半分で1つおきにそろい、1周で全部そろう
#   変えたところ：
#     ・玉が鳴らす音：元は「いまの和音の音」。今回は「着地した瞬間に、本物のカノンで鳴っている音」。
#         左の2個＝低音、次の2個＝和音の音、右の6個＝旋律（うち2個は1オクターブ下）。玉がたくさん着地するので、旋律がそのまま聞こえる
#     ・3周する：1周め＝見せ場の手前（15〜16小節）、2・3周め＝いちばん有名な速い旋律（17〜20小節）。全部そろった瞬間に見せ場が始まる
#     ・1周を18秒→12秒に速める
#     ・見せ場からは響きを足し、光を強める。そろった瞬間に画面がやわらかく光る
#     ・画面の日本語はカウントだけ（「サビまであと◯秒」「そろうまであと◯秒」）。ほかは英語
#   使い方： python3 tools/chordwooddopa.py info ／ wav out.wav ／ still out.jpg 5,13,20 ／ part A B out.mp4
import os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("CYC", "12"); os.environ["LANG_OUT"] = "en"
# 12/31 持ち主「和音グループごとに落ちるとか。コードじゃ無いと聞いてられないわな」→ 旋律をなぞる案は没。
#   玉15個を3個ずつ5組にする。同じ組の3個は同じ速さで同時に着地し、いまの和音の3つの音を鳴らす（1回の着地＝和音1つ）。
#   組は左から 12, 13, 14, 15, 16 回はねる。鳴らす音は元と同じ「いまの和音の音」を低い方から。2周して、2周めは響きを足し、いちばん高い組に1オクターブ上を重ねる
NC = 2; NBD, GRP = 15, 3
src = open(os.path.join(HERE, "chordwood.py"), encoding="utf-8").read(); src = src[:src.index('if __name__ == "__main__":')]
def rep(a, b):
    global src
    assert a in src, a[:60]; src = src.replace(a, b, 1)
rep("DUR = INTRO + CYC + OUTRO", "DUR = INTRO + NC * CYC + OUTRO")
rep("NB, CYC, INTRO, OUTRO = 10,", "NB, CYC, INTRO, OUTRO = NBD,")
rep("PER = [CYC / (12 + i) for i in range(NB)]", "PER = [CYC / (12 + i // GRP) for i in range(NB)]")
rep("def tones(ci): return K.canon_tones(ci, 52, 110)[:NB]", "def tones(ci): return K.canon_tones(ci, 45, 112)[:NB]")
rep("u = i / (NB - 1); a, b, c =", "u = (i // GRP) / (NB // GRP - 1); a, b, c =")
rep("f_note = T.fnt(40)", "f_note = T.fnt(30)")
rep("XL, XR, PADY = 72, 1008, 1330; DX = (XR - XL) / NB; RB = 25", "XL, XR, PADY = 48, 1032, 1330; DX = (XR - XL) / NB; RB = 23")
rep("t = fi / FPS; buf = BG.copy(); ci = chord_at(t); tn = tones(ci)", "t = fi / FPS; buf = BG.copy(); ci = chord_at(t); tn = [pit(i, t) for i in range(NB)]; hy = HY(t); buf += FLASH(t) * np.array([1.0, .86, .62], np.float32)")
rep("(lg * .34)[..., None] * LCOL", "(lg * (.34 + .40 * hy))[..., None] * LCOL")
rep(".55 * math.exp(-e_ / .16))", "(.55 + .40 * hy) * math.exp(-e_ / .16))")
a = src.index('        T.fit_text(d, (W / 2, 168),'); b = src.index("        for i in range(NB):\n            x = XL + (i + .5) * DX; d.text((x, PADY + 80)")
src = src[:a] + '''        tc = t - INTRO; left = (CYC - tc) if tc < CYC else (CYC - (tc % CYC)); n_ = int(math.ceil(max(0.0, left)))
        if tc < NC * CYC - .05 and tc >= 0: T.fit_text(d, (W / 2, 190), f"そろうまで あと{n_}秒", 78, 980, (255, 214, 128, 255))
        d.text((W / 2, 286), "PACHELBEL'S CANON  ·  FALLING BALLS", font=T.fnt(30, False), fill=(214, 200, 180, 255), anchor="mm")
        d.text((W / 2, 344), f"NOTES {nland}", font=T.fnt(40), fill=(232, 224, 210, 255), anchor="mm")
''' + src[b:]
a = src.index("        cap = None; tc = t - INTRO"); b = src.index("    out = T.to_frame(buf, draw, grain=fi)")
src = src[:a] + '''        cap = None; tc = t - INTRO; k_ = int(round(tc / CYC))
        if 1 <= k_ <= NC and -.1 <= tc - k_ * CYC < 2.2: cap = "ALL TOGETHER"; a0 = INTRO + k_ * CYC - .1
        if cap: T.fit_text(d, (W / 2, 1640), cap, 58, 980, (255, 226, 150, int(255 * min(1, (t - a0) / .2, max(0, (a0 + 2.3 - t) / .4)))))
        T.fit_text(d, (W / 2, 1790), f"FIVE CHORD GROUPS  ·  12, 13, 14, 15, 16 BOUNCES EVERY {SEC} s", 30, 980, (190, 178, 160, 255), bold=False)
''' + src[b:]
import canonfull as F
G_ = {"NC": NC, "NBD": NBD, "GRP": GRP, "__name__": "chordwooddopa_base", "__file__": os.path.join(HERE, "chordwood.py")}
CYC_ = float(os.environ["CYC"]); Q_ = CYC_ / 8; P0 = 7
MELN = [n for n in F.notes(Q_) if (P0 - 1) * 8 * Q_ <= n[0] < (P0 + NC + 1) * 8 * Q_]; MST = np.array([n[0] for n in MELN]); BASS = [50, 45, 47, 42, 43, 38, 43, 45]
def mel(tc): k = int(np.searchsorted(MST, tc + P0 * 8 * Q_ + 1e-6, "right")) - 1; return int(MELN[max(0, k)][3])
def pit(i, t):
    tc = max(0.0, t - G_["INTRO"]); ci = int(math.floor(tc / (CYC_ / 8) + 1e-6)) % 8; return G_["tones"](ci)[i]
def HY(t): return float(min(1.0, max(0.0, (t - (G_["INTRO"] + CYC_ - .1)) / .3)))
def FLASH(t):
    tc = t - G_["INTRO"]; k = int(round(tc / CYC_)); e = tc - k * CYC_; return .10 * math.exp(-e / .40) if (1 <= k <= NC and e >= 0) else 0.0
G_.update(pit=pit, HY=HY, FLASH=FLASH)
exec(compile(src, "chordwood_dopa_src", "exec"), G_)
T, K = G_["T"], G_["K"]; W, H, FPS, DUR, NF, EV, INTRO, NB = (G_[k] for k in ("W", "H", "FPS", "DUR", "NF", "EV", "INTRO", "NB")); frame = G_["make_frame"]
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info":
        print("長さ %.2f 秒 / 着地 %d 回 / コマ %d" % (DUR, len(EV), NF)); print("旋律の音の数（3周ぶん）", sum(1 for n in MELN if P0 * 8 * Q_ <= n[0] < (P0 + NC) * 8 * Q_))
        for k in range(NC): print("  %d周め：旋律の音 %d 個、いちばん短い音 %.2f 秒" % (k + 1, sum(1 for n in MELN if (P0 + k) * 8 * Q_ <= n[0] < (P0 + k + 1) * 8 * Q_), min(n[1] for n in MELN if (P0 + k) * 8 * Q_ <= n[0] < (P0 + k + 1) * 8 * Q_)))
    if c == "wav":
        import soundfile as sf; SR = T.SR; N = int(SR * (DUR + 3)); MATS3 = G_["MATS3"]; cut = INTRO + CYC_ - .02
        def synth(evs, send, rt):
            st = np.zeros((N, 2), np.float32)
            for n, (t_, i) in enumerate(evs):
                vel = .62 + .25 * (1 - i / NB); pan = .15 + .7 * i / (NB - 1); x = K.knock(pit(i, t_), vel, MATS3[i % 3], n % 7); a0 = int(t_ * SR); k = min(len(x), N - a0)
                if k > 0: st[a0:a0 + k, 0] += x[:k] * math.cos(pan * math.pi / 2) * vel; st[a0:a0 + k, 1] += x[:k] * math.sin(pan * math.pi / 2) * vel
            return K.room(st, send, rt)
        x = synth([e for e in EV if e[0] < cut], .12, 1.0) + synth([e for e in EV if e[0] >= cut], .24, 1.7)
        hi = np.zeros((N, 2), np.float32)
        for n, (t_, i) in enumerate(EV):
            if t_ >= cut and i >= NB - GRP: xk = K.knock(pit(i, t_) + 12, .3, 'wood', n % 7); a0 = int(t_ * SR); k = min(len(xk), N - a0); hi[a0:a0 + k] += xk[:k, None] * .22
        x = x + K.room(hi, .24, 1.7)
        under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON], CYC_ / 8, DUR + .5, .035); under = np.concatenate([np.zeros(int(SR * INTRO), np.float32), under])[:N]
        rm = float(np.sqrt((x[np.abs(x).max(1) > 1e-4] ** 2).mean())); x = x / rm * .15; x[:len(under)] += under[:, None]; x = x[:int(SR * DUR)]
        tt = np.arange(len(x)) / SR; x *= np.minimum(1, (DUR - tt) / .5)[:, None]
        # 元の動画（172万回）と同じ仕上げ：聞こえる大きさでそろえ、全部そろった瞬間の高い山だけやわらかく丸める。小数のまま（16ビットの段々は通さない）
        x = np.tanh(x * 1.2) / 1.2; sf.write(sys.argv[2], x, SR, subtype="PCM_24")
    if c == "still":
        from PIL import Image
        for i, tt in enumerate(sys.argv[3].split(",")): Image.fromarray(frame(int(round(float(tt) * FPS)))).save(sys.argv[2].replace(".jpg", f"_{i}.jpg"), quality=92)
    if c == "part":
        import subprocess; a, b = int(sys.argv[2]), min(NF, int(sys.argv[3]))
        pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, b): pr.stdin.write(np.ascontiguousarray(frame(fi)).tobytes())
        pr.stdin.close(); pr.wait(); print("done", a, b)
