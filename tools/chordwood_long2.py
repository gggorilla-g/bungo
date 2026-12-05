# chordwood_long2.py — カノンの板（落ちるボール）の作業用・30分版。ボールの上で、パッヘルベルのカノンそのものを長く弾き続ける
#   持ち主 12/4「カノンボールの長尺も作りますか。要望もあったので30分とかで、カノンの曲ももっと長くしたりして」
#   chordwood_long1（60分。同じ18秒をくり返して、10分ごとにボールの音色を替える）との違い：
#     - ボールの音はショートと同じ木の音のまま、全編そのまま（ショートを見た人にわかる音）
#     - その上で、本物のカノンと同じしくみで旋律を弾く：同じ変奏の並びを、3つの声が1周（18秒＝和音8つ）ずつ遅れて追いかける。変奏は1周ごとに替わる（12種をくり返す）
#     - 約5分ごとに旋律の楽器を替える（マリンバ → ビブラフォン → ハープ → オルゴール → ナイロン弦 → 3つ混ぜ）。区切りの1周はボールだけに戻って、また1声めから入る
#   映像は chordwood_long の1周ぶん（build_chordwood_long/base.npy）を使い回す。曲は 1700年ごろのパッヘルベルのカノン（著作権なし）のしくみと旋律の断片から作った
#   python3 tools/chordwood_long2.py [stills|all]
import math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chordwood_long as CL
import canontalk_music as M
P, K = CL.P, CL.K
W, H, FPS, SR, CYC, CHL, NFC, BD = CL.W, CL.H, CL.FPS, CL.SR, CL.CYC, CL.CHL, CL.NFC, CL.BD
NSEC = 17                                                                                   # 1区切りの周の数（17周＝5.1分）
SECS = [("マリンバ", ("marimba_s",) * 3), ("ビブラフォン", ("vibes",) * 3), ("ハープ", ("harp_pluck",) * 3), ("オルゴール", ("orgel",) * 3), ("ナイロン弦", ("nylon",) * 3), ("3つの音色で", ("marimba_s", "vibes", "harp_pluck"))]
DSCALE = [m for m in range(40, 100) if m % 12 in (2, 4, 6, 7, 9, 11, 1)]                     # ニ長調の音

def step(m, k):
    i = DSCALE.index(m); return DSCALE[i + k]
def variations():
    """変奏：1周（和音8つ）ぶんの [(1周の中の秒, MIDI, 長さ)]。どれもその時の和音に合う音を拍の頭に置く"""
    U = CHL; V = []
    def per(seq, n):                                                                        # 1つの和音に n 音
        return [(k * U + j * U / n, m, U / n) for k in range(8) for j, m in enumerate(seq[k * n:(k + 1) * n])]
    V.append(per(M.L1, 1)); V.append(per(M.L2, 1)); V.append(per(M.L3, 2)); V.append(per(M.L4, 4))
    V.append(per([step(M.L1[k], -j) for k in range(8) for j in range(4)], 4))                  # 上から4つ、音階で下りる
    V.append([(k * U + (0 if j == 0 else .75 * U), M.L3[2 * k + j], .75 * U if j == 0 else .25 * U) for k in range(8) for j in range(2)])   # 付点（タン・タ）
    V.append(per([step(M.L2[k], j) for k in range(8) for j in range(4)], 4))                  # 下から4つ、音階で上がる
    V.append(per([x for k in range(8) for x in (M.L1[k], step(M.L1[k], 1), M.L1[k], step(M.L1[k], -1))], 4))   # となりの音をはさむ
    br = []
    for k in range(8):
        t = K.canon_tones(k, 74, 93)[:4]; br += t + t[::-1]
    V.append(per(br, 8))                                                                    # 和音を上下に細かく（8つ）
    V.append(per([m + 12 for m in M.L2], 1)); V.append(per(M.L3, 2)); V.append(per(M.L1, 1))
    return V
VARS = variations()

def melody(si):
    """1区切りぶんの旋律（ステレオ float32）。周 c の声 v は、変奏 (c - 1 - v) を弾く（1周めはボールだけ）"""
    n = int(NSEC * CYC * SR) + SR * 4; st = np.zeros((n, 2), np.float32); insts = SECS[si][1]
    for c in range(1, NSEC):
        for v in range(3):
            q = c - 1 - v
            if q < 0: continue
            inst = insts[v]; pan = (.5, .2, .8)[v]; g = (.34, .3, .3)[v]
            for ot, m, d in VARS[q % len(VARS)]:
                x = P.tone(m, inst, .58 + .1 * (v == 0)).astype(np.float32); L = min(len(x), int((d * 1.6 + .25) * SR)); x = x[:L].copy(); r = min(L, int(.08 * SR)); x[-r:] *= np.linspace(1, 0, r, dtype=np.float32)
                s0 = int((c * CYC + ot) * SR); k = min(L, n - s0)
                st[s0:s0 + k, 0] += x[:k] * g * math.cos(pan * math.pi / 2); st[s0:s0 + k, 1] += x[:k] * g * math.sin(pan * math.pi / 2)
    return st

def label(si, plain=False, ballonly=False):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = lambda s, b=True: ImageFont.truetype(CL.FONT if b else CL.FONTR, s)
    d.text((60, 90), "カノン進行を", font=f(40), fill=(255, 208, 120, 255)); d.text((60, 142), "落ちるボールで", font=f(40), fill=(244, 240, 230, 255)); d.text((60, 194), "鳴らし続ける", font=f(40), fill=(244, 240, 230, 255))
    d.text((60, 300), "作業用 30分", font=f(28, False), fill=(190, 180, 160, 255))
    if not plain: d.text((60, 790), f"{si + 1} / {len(SECS)}　旋律", font=f(30, False), fill=(190, 180, 160, 255)); None if plain else d.text((60, 836), SECS[si][0], font=f(54), fill=(255, 208, 120, 255))
    for j, s in enumerate(("18秒で1周", "左から 12回、13回 … 21回", "はねて、全部そろう") if ballonly else ("18秒で1周", "ボールが和音を鳴らして", "上で3つの旋律が追いかける")): d.text((W - 60, 860 + j * 44), s, font=f(26, False), fill=(190, 180, 160, 255), anchor="ra")
    return np.asarray(im, np.float32)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; B = CL.base_frames()
    if cmd == "stills":
        L = label(5); a = L[..., 3:] / 255; Image.fromarray((B[200] * (1 - a) + L[..., :3] * a).astype(np.uint8)).save(f"{BD}/s2.jpg", quality=90); print("ok"); sys.exit()
    if cmd == "plain":                                                                      # 持ち主 12/4「楽器出されないverも」：左下の楽器の札を出さない版。音は公開版の音をそのまま使う
        clip = f"{BD}/wplain.mp4"; L = label(0, True); a = L[..., 3:] / 255
        if not os.path.exists(clip):
            ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-g", str(NFC), "-bf", "0", "-video_track_timescale", "15360", clip + ".tmp.mp4"], stdin=subprocess.PIPE)
            for k in range(NFC): ff.stdin.write((B[k] * (1 - a) + L[..., :3] * a).astype(np.uint8).tobytes())
            ff.stdin.close(); ff.wait(); os.replace(clip + ".tmp.mp4", clip)
        open(f"{BD}/list3.txt", "w").write(f"file '{os.path.abspath(clip)}'\n" * (NSEC * len(SECS)))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list3.txt", "-i", "output/chordwood_long2.mp4", "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest", "-movflags", "+faststart", "output/chordwood_long2_plain.mp4"], check=True)
        print("output/chordwood_long2_plain.mp4"); sys.exit()
    if cmd == "ballonly":                                                                   # 持ち主 12/4「どんどん足される音を無くして欲しい」：上の旋律なし。ボールの木の音だけを30分（札も旋律の説明もなし）
        clip = f"{BD}/wball.mp4"; L = label(0, True, True); a = L[..., 3:] / 255
        if not os.path.exists(clip):
            ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-g", str(NFC), "-bf", "0", "-video_track_timescale", "15360", clip + ".tmp.mp4"], stdin=subprocess.PIPE)
            for k in range(NFC): ff.stdin.write((B[k] * (1 - a) + L[..., :3] * a).astype(np.uint8).tobytes())
            ff.stdin.close(); ff.wait(); os.replace(clip + ".tmp.mp4", clip)
        NC = int(os.environ.get("NCYC", NSEC * len(SECS))); open(f"{BD}/list4.txt", "w").write(f"file '{os.path.abspath(clip)}'\n" * NC)
        ball = CL.cycle_audio(0); w = wave.open(f"{BD}/a4.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        for c in range(NC):
            x = ball.copy()
            if c == 0: f = int(SR * 2.5); x[:f] *= (np.linspace(0, 1, f, dtype=np.float32)[:, None]) ** .5
            if c == NC - 1: f = int(SR * 6); x[-f:] *= np.linspace(1, 0, f, dtype=np.float32)[:, None]
            w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
        w.close(); out = os.environ.get("OUTF", "output/chordwood_long3.mp4")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list4.txt", "-i", f"{BD}/a4.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)
        print(out, round(os.path.getsize(out) / 1e6), "MB", "ピーク", round(float(np.abs(ball).max()), 2)); sys.exit()
    ball = CL.cycle_audio(0); lst = []
    w = wave.open(f"{BD}/a2.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); tail = None; total = 0
    for si in range(len(SECS)):
        clip = f"{BD}/w{si}.mp4"; L = label(si); a = L[..., 3:] / 255
        if not os.path.exists(clip):
            ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-g", str(NFC), "-bf", "0", "-video_track_timescale", "15360", clip + ".tmp.mp4"], stdin=subprocess.PIPE)
            for k in range(NFC): ff.stdin.write((B[k] * (1 - a) + L[..., :3] * a).astype(np.uint8).tobytes())
            ff.stdin.close(); ff.wait(); os.replace(clip + ".tmp.mp4", clip)
        lst += [f"file '{os.path.abspath(clip)}'"] * NSEC
        mel = melody(si); N = int(NSEC * CYC * SR); x = np.tile(ball, (NSEC, 1))[:N] * .62
        mel = P.loud(mel.astype(np.float64), -19.0).astype(np.float32); kk = 1.0
        while kk > .4 and float(np.abs(x + mel[:N] * kk).max()) > .92: kk *= .93                     # 音割れしないよう、旋律だけ少し下げる（マリンバは粒が強い）
        mel *= kk; x += mel[:N]
        if tail is not None: k = min(len(tail), N); x[:k] += tail[:k]                         # 前の区切りの響きの残り
        tail = mel[N:].copy()
        if si == 0: f = int(SR * 2.5); x[:f] *= (np.linspace(0, 1, f, dtype=np.float32)[:, None]) ** .5
        if si == len(SECS) - 1: f = int(SR * 6); x[-f:] *= np.linspace(1, 0, f, dtype=np.float32)[:, None]
        w.writeframes((np.clip(x * 1.0, -1, 1) * 32767).astype(np.int16).tobytes()); total += N
        print(SECS[si][0], "ok", round(float(np.abs(x).max()), 2), "旋律の倍率", round(kk, 2), flush=True)
    w.close(); open(f"{BD}/list2.txt", "w").write("\n".join(lst) + "\n"); out = "output/chordwood_long2.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list2.txt", "-i", f"{BD}/a2.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total / SR / 60, 1), "分", round(os.path.getsize(out) / 1e6), "MB"); print("章：", " ／ ".join(f"{int(si * NSEC * CYC // 60)}:{int(si * NSEC * CYC % 60):02d} {SECS[si][0]}" for si in range(len(SECS))))
