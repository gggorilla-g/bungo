# chordwood_long.py — 「カノン進行を、落ちるボールで鳴らすと？」（chordwood1）の作業用・耐久版（横長 1920x1080・30コマ・約60分）
#   持ち主 12/3：chordwood1 が 7.2万回・平均視聴 102.3%。コメント「10分耐久動画作業用でつくって〜！！」を見せて「10分と言わず」
#   中身：ショートと同じ決まり（10個のボールが 18 秒で 12〜21 回はねて、18 秒ごとに全部そろう。和音はカノン進行を 18 秒で1周）を、そのままくり返す。
#     18秒の1周は最初と最後が同じ絵・同じ和音なので、切れ目なくつながる（ショートの絵をそのまま使い、動く所だけ切り出して横長に置く）
#   同じ1周を1時間くり返すだけにしない：約10分ごとに楽器を替える（木 → マリンバ → ビブラフォン → オルゴール → ナイロン弦 → ハープ）。左に、いまの楽器と何番めかを出す
#   作り方：1周 540 コマを1回だけ描く → 楽器ごとに札を焼いた 18 秒の動画を作る → 33 回ずつ並べる（映像は作り直さずにつなぐ）。音は楽器ごとに1周分を作ってくり返す
#   python3 tools/chordwood_long.py [stills|all]
import math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "chordwood.py"), encoding="utf-8").read().split('if __name__ == "__main__":')[0]
CW = {"__name__": "cw", "__file__": "tools/chordwood.py"}; _argv = sys.argv; sys.argv = ["x", "none"]; exec(compile(_src, "tools/chordwood.py", "exec"), CW); sys.argv = _argv
T, K = CW["T"], CW["K"]; import pleasant as P
_tf = T.to_frame; T.to_frame = lambda buf, draw=None, grain=None: _tf(buf, draw, None)          # 粒子なし（1時間ぶんの大きさを小さくする。くり返しの切れ目も出ない）
W, H, FPS, SR = 1920, 1080, 30, T.SR; CYC, INTRO, NB, PER, CHL = CW["CYC"], CW["INTRO"], CW["NB"], CW["PER"], CW["CHL"]; NFC = int(CYC * FPS)
REP = 33                                                                                      # 楽器1つにつき 33 周＝9.9分
INST = [("木の音", None), ("マリンバ", "marimba_s"), ("ビブラフォン", "vibes"), ("オルゴール", "orgel"), ("ナイロン弦", "nylon"), ("ハープ", "harp_pluck")]
BD = "build_chordwood_long"; FONT = "bigface/fonts/ZenMaruGothic-Bold.ttf"; FONTR = "bigface/fonts/ZenKakuGothicNew-Medium.ttf"
CY0, CY1 = 500, 1540; CWD = int(1080 * H / (CY1 - CY0)); CX0 = (W - CWD) // 2                 # ショートの絵から切り出す帯（柱・ボール・板・音の名前・いまの和音）

def base_frames():
    """1周ぶんの絵（切り出して横長に置いたもの）。build に置いて使い回す"""
    p = f"{BD}/base.npy"
    if os.path.exists(p): return np.load(p, mmap_mode="r")
    out = np.lib.format.open_memmap(p, mode="w+", dtype=np.uint8, shape=(NFC, H, W, 3)); mf = CW["make_frame"]; f0 = int(round(INTRO * CW["FPS"])); step = CW["FPS"] // FPS
    mask = np.clip(np.minimum(np.arange(CWD) / 70.0, (CWD - 1 - np.arange(CWD)) / 70.0), 0, 1).astype(np.float32)[None, :, None]
    for k in range(NFC):
        fr = mf(f0 + k * step); crop = cv2.resize(fr[CY0:CY1], (CWD, H), interpolation=cv2.INTER_AREA)
        if k == 0: bg = cv2.GaussianBlur(cv2.resize(fr[1580:1740, 100:980], (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 30).astype(np.float32) * .8   # うしろ：同じ木の暗い所をぼかして広げる
        img = bg.copy(); img[:, CX0:CX0 + CWD] = img[:, CX0:CX0 + CWD] * (1 - mask) + crop.astype(np.float32) * mask; out[k] = np.clip(img, 0, 255).astype(np.uint8)
    out.flush(); return out
def label(ci):
    """左右の札（透明の絵）。左＝題と、いまの楽器。右＝しくみ"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = lambda s, b=True: __import__("PIL.ImageFont", fromlist=["x"]).truetype(FONT if b else FONTR, s)
    d.text((60, 90), "カノン進行を", font=f(40), fill=(255, 208, 120, 255)); d.text((60, 142), "落ちるボールで", font=f(40), fill=(244, 240, 230, 255)); d.text((60, 194), "鳴らし続ける", font=f(40), fill=(244, 240, 230, 255))
    d.text((60, 300), "作業用 60分", font=f(28, False), fill=(190, 180, 160, 255))
    d.text((60, 820), f"{ci + 1} / {len(INST)}", font=f(30, False), fill=(190, 180, 160, 255)); d.text((60, 866), INST[ci][0], font=f(54), fill=(255, 208, 120, 255))
    for j, s in enumerate(("18秒で1周", "左から 12回、13回 … 21回", "はねて、全部そろう")): d.text((W - 60, 860 + j * 44), s, font=f(26, False), fill=(190, 180, 160, 255), anchor="ra")
    return np.asarray(im, np.float32)

def cycle_audio(ci):
    """1周ぶんの音（ステレオ float）。3周ぶん鳴らして、まん中の1周を取る（前の周の響きの残りが頭に入るので、くり返しても切れない）"""
    name, inst = INST[ci]; ev = [(c * CYC + k * PER[i], i) for c in range(3) for i in range(NB) for k in range(12 + i)]; path = f"{BD}/c{ci}.wav"; D3 = 3 * CYC + 3
    under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON], CHL, D3 + .5, .035)[: int(SR * D3)]
    def tn(t, i): return CW["tones"](int(math.floor(t / CHL + 1e-6)) % 8)[i]
    if inst is None:
        a = T.Audio(D3, mat="wood", max_same=6, window=.012)
        for t, i in ev: a.note(t, tn(t, i), vel=.62 + .25 * (1 - i / NB), pan=.15 + .7 * i / (NB - 1), mat=CW["MATS3"][i % 3])
        a.write(path, room=(.14, 1.1), under=under)
    else:
        mix = P.Mix(D3); N_ = mix.N
        for t, i in ev:
            v = .55 + .2 * (1 - i / NB); x = P.tone(tn(t, i), inst, v).astype(np.float64); s0 = int(t * SR); k = min(len(x), N_ - s0); pan = .15 + .7 * i / (NB - 1)
            if k > 0: mix.st[s0:s0 + k, 0] += x[:k] * .5 * math.cos(pan * math.pi / 2); mix.st[s0:s0 + k, 1] += x[:k] * .5 * math.sin(pan * math.pi / 2)
        n = min(N_, len(under)); mix.st[:n, 0] += under[:n] * 1.2; mix.st[:n, 1] += under[:n] * 1.2; mix.write(path, dur=D3)
    w = wave.open(path); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; ch = w.getnchannels(); x = x.reshape(-1, ch)
    if ch == 1: x = np.repeat(x, 2, 1)
    return P.loud(x[int(CYC * SR):int(2 * CYC * SR)].astype(np.float64), -17.0).astype(np.float32)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs(BD, exist_ok=True); os.makedirs("output", exist_ok=True); B = base_frames()
    if cmd == "stills":
        for ci, k in ((0, 2), (3, 150)):
            L = label(ci); a = L[..., 3:] / 255; Image.fromarray((B[k] * (1 - a) + L[..., :3] * a).astype(np.uint8)).save(f"{BD}/s_{ci}_{k}.jpg", quality=90)
        print("ok"); sys.exit()
    lst = []; w = wave.open(f"{BD}/a.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); n = 0      # 音は1周ずつ書き足す（1時間ぶんを一度に持つと作業場の記憶が足りない）
    for ci in range(len(INST)):
        clip = f"{BD}/v{ci}.mp4"; L = label(ci); a = L[..., 3:] / 255
        if not os.path.exists(clip):
            ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-g", str(NFC), "-bf", "0", "-video_track_timescale", "15360", clip + ".tmp.mp4"], stdin=subprocess.PIPE)
            for k in range(NFC): ff.stdin.write((B[k] * (1 - a) + L[..., :3] * a).astype(np.uint8).tobytes())
            ff.stdin.close(); ff.wait(); os.replace(clip + ".tmp.mp4", clip)
        lst += [f"file '{os.path.abspath(clip)}'"] * REP; c = cycle_audio(ci)
        for r in range(REP):
            x = c.copy()
            if ci == 0 and r == 0: f = int(SR * 2.5); x[:f] *= (np.linspace(0, 1, f)[:, None] ** .5).astype(np.float32)
            if ci == len(INST) - 1 and r == REP - 1: f = int(SR * 6); x[-f:] *= np.linspace(1, 0, f)[:, None].astype(np.float32)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); n += len(x)
        print(INST[ci][0], round(os.path.getsize(clip) / 1e6, 1), "MB／1周", flush=True)
    w.close()
    open(f"{BD}/list.txt", "w").write("\n".join(lst) + "\n"); out = "output/chordwood_long1.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list.txt", "-i", f"{BD}/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(n / SR / 60, 1), "分", round(os.path.getsize(out) / 1e6), "MB"); print("章：", " ／ ".join(f"{int(ci * REP * CYC // 60)}:{int(ci * REP * CYC % 60):02d} {INST[ci][0]}" for ci in range(len(INST))))
