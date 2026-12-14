# gymball.py — 雑学チャンネルの作業用・睡眠用の長尺（横長 1920x1080・30コマ）。落ちるボールで、ジムノペディ第1番の和音を鳴らし続ける
#   持ち主 12/14：ずんだもんチャンネル（雑学）の長尺は作業用・睡眠用。ずんだもんは出さない。実績のある「落ちるボールのカノン」（妄想 GSjFNzeI0Vk 1時間 2,208回）の型で、別の中身
#   妄想の動画と重ならないように：曲はサティのジムノペディ第1番（1888年、著作権なし）の和音（G△7 と D△7 を交互）。夜の青、ガラスの板とガラスの玉、音もガラス系
#   決まり：12個のボールが 24 秒の間に、左から 12, 13, …, 23 回はねる。24 秒ごとに全部そろう（1周＝和音8つ、3秒ずつ）
#   python3 tools/gymball.py stills ／ cycle（24秒の1周）／ long [分]（1周をくり返す）
import math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import pleasant as P
W, H, FPS, SR = 1920, 1080, 30, T.SR
T.W, T.H = W, H                                                                     # trendkit の絵の道具を横長で使う
NB, CYC = 12, 24.0; NFC = int(CYC * FPS); CHL = CYC / 8
PER = [CYC / (12 + i) for i in range(NB)]; HMAX = 560.0; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
XL, XR, PADY = 330, 1590, 900; DX = (XR - XL) / NB; RB = 21
CH = [(7, 11, 2, 6), (2, 6, 9, 1)]                                                  # G△7（ソシレファ#）、D△7（レファ#ラド#）
def tones(ci): return [m for m in range(55, 110) if m % 12 in CH[ci % 2]][:NB]
def chord_at(t): return int(math.floor((t % CYC) / CHL + 1e-6)) % 8
def col(i):                                                                         # 夜のやわらかい色：水色 → 薄紫 → 淡い金
    u = i / (NB - 1); a, b, c = np.array([150, 200, 236.]), np.array([186, 168, 232.]), np.array([238, 214, 160.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
def ypos(i, t): ph = t % PER[i]; return .5 * G * ph * (PER[i] - ph)
EV = sorted((k * PER[i], i) for i in range(NB) for k in range(12 + i))

def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top, bot = np.array([.035, .05, .11], np.float32), np.array([.07, .085, .16], np.float32); v = (yy / H)[..., None]
    b = top * (1 - v) + bot * v
    b += (np.exp(-(((xx - W / 2) / 900) ** 2 + ((yy - 760) / 420) ** 2)) * .06)[..., None] * np.array([.6, .7, 1.0], np.float32)   # まん中をほのかに
    rng = np.random.default_rng(7)                                                  # 遠くの小さな星（動かない・点滅しない）
    for _ in range(140):
        x, y = rng.uniform(0, W), rng.uniform(0, 520); r = rng.uniform(.6, 1.4); a = rng.uniform(.10, .35)
        cv2.circle(b, (int(x * 16), int(y * 16)), int(r * 16), (a * .9, a * .95, a), -1, cv2.LINE_AA, 4)
    return np.clip(b, 0, 1)
BG = make_bg()
def glass_pad(w, h):
    """ガラスの板（RGBA 0..1）：薄い水色、上のふちに細い光"""
    im = np.zeros((h, w, 4), np.float32); yy = np.arange(h, dtype=np.float32)[:, None] / h
    im[..., :3] = np.array([.55, .70, .85], np.float32) * (.55 + .25 * (1 - yy))[..., None]; im[..., 3] = .55
    im[:3, :, :3] = .95; im[:3, :, 3] = .9; im[-2:, :, 3] = .7
    return im
PAD = glass_pad(int(DX) - 22, 16); SPR = [T.sprite(col(i), RB) for i in range(NB)]; GL = T.glow(40); GLS = T.glow(20); LCOL = np.array([.80, .86, 1.0], np.float32)

def make_frame(fi):
    t = (fi % NFC) / FPS; buf = BG.copy()
    for i in range(NB):                                                             # 柱のかわりに、はねる高さまでの細い光の帯（ごく薄く）
        x = XL + (i + .5) * DX; c = np.array(col(i), np.float32) / 255
        buf[int(PADY - HT[i]):PADY, int(x - 1):int(x + 2)] += c * .05
    ST = []
    for i in range(NB):
        e_ = t % PER[i]; dip = 4 * math.exp(-e_ / .07) * math.sin(math.pi * min(1, e_ / .14)) if e_ < .4 else 0.0; ST.append((e_, dip, ypos(i, t)))
    y0 = int(PADY - HMAX - 80); lm = np.zeros((PADY + 30 - y0, W), np.uint8)       # ボールどうしをつなぐ細い線（そろうと1本のまっすぐな線）
    pts = np.array([[(XL + (i + .5) * DX) * 16, (PADY + ST[i][1] - ST[i][2] - RB - y0) * 16] for i in range(NB)], np.float64).round().astype(np.int32)
    cv2.polylines(lm, [pts], False, 255, 2, cv2.LINE_AA, 4); lf = lm.astype(np.float32) / 255; lg = cv2.GaussianBlur(lf, (0, 0), 6)
    reg = buf[y0:PADY + 30]; reg[:] = 1 - (1 - reg) * (1 - (lg * .22)[..., None] * LCOL); reg[:] = reg * (1 - (lf * .45)[..., None]) + LCOL * (lf * .45)[..., None]
    for i in range(NB):
        x = XL + (i + .5) * DX; e_, dip, y = ST[i]
        if e_ < .7: T.add_glow(buf, GL, x, PADY + 4 + dip, col(i), .42 * math.exp(-e_ / .2))   # 板にやわらかい光（点滅しないよう、ゆっくり消える）
        T.blit(buf, PAD, x, PADY + dip + PAD.shape[0] / 2)
        T.add_glow(buf, GLS, x, PADY + dip - y - RB, col(i), .08); T.blit(buf, SPR[i], x, PADY + dip - y - SPR[i].shape[0] / 2 + 4)
    return T.to_frame(np.clip(buf, 0, 1))

def cycle_audio(path):
    """1周ぶんの音。3周鳴らして、まん中の1周を取る（くり返しても響きが切れない）"""
    D3 = 3 * CYC + 3; mix = P.Mix(D3); N_ = mix.N
    for c in range(3):
        for (t0, i) in EV:
            t = c * CYC + t0; m = tones(chord_at(t0))[i]; v = .42 + .16 * (1 - i / NB); pan = .15 + .7 * i / (NB - 1)
            x = P.tone(m, "celesta" if i % 2 else "glass", v).astype(np.float64); s0 = int(t * SR); k = min(len(x), N_ - s0)
            if k > 0: mix.st[s0:s0 + k, 0] += x[:k] * .45 * math.cos(pan * math.pi / 2); mix.st[s0:s0 + k, 1] += x[:k] * .45 * math.sin(pan * math.pi / 2)
    import kalimba as K                                                             # 下に、和音のごく小さな持続音
    pc = [[43, 47, 50, 54], [38, 42, 45, 49]]
    under = K.pad([tuple(pc[(j % 8) % 2][:3]) for j in range(int(D3 / CHL) + 2)], CHL, D3 + .5, .03)[: N_]
    mix.st[:len(under), 0] += under; mix.st[:len(under), 1] += under
    mix.write(path + ".tmp.wav", dur=D3)
    w = wave.open(path + ".tmp.wav"); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; ch = w.getnchannels(); w.close(); x = x.reshape(-1, ch)
    if ch == 1: x = np.repeat(x, 2, 1)
    x = P.loud(x[int(CYC * SR):int(2 * CYC * SR)].astype(np.float64), float(os.environ.get("LUFS", "-18"))).astype(np.float32)
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close(); os.remove(path + ".tmp.wav")
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "cycle"; BD = "build_gymball"; os.makedirs(BD, exist_ok=True); os.makedirs("output", exist_ok=True)
    if cmd == "stills":
        for s in (0.0, 6.0, 12.0, 17.3, 23.9): Image.fromarray(make_frame(int(s * FPS))).save(f"{BD}/s_{s:04.1f}.jpg", quality=90)
        print("ok"); sys.exit()
    wav = cycle_audio(f"{BD}/cycle.wav")
    if cmd == "cycle":
        out = f"{BD}/cycle.mp4"; p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
        for k in range(NFC): p.stdin.write(make_frame(k).tobytes())
        p.stdin.close(); p.wait(); print(out)
    if cmd == "long":
        mins = float(sys.argv[2]) if len(sys.argv) > 2 else 60; reps = int(math.ceil(mins * 60 / CYC)); src = f"{BD}/cycle.mp4"
        with open(f"{BD}/list.txt", "w") as f: f.write(f"file 'cycle.mp4'\n" * reps)
        out = "output/gymball_long.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list.txt", "-c", "copy", out], check=True); print(out)
