# pendcanon.py — 長さだけちがう振り子12本が、カノン進行を弾く。次に全部そろうのは、いつ？（縦のショート・中身でループ）
#   持ち主 12/2：公開済みの振り子の波（pendwave1、石の音）を見て「これのカノン進行のやつやろうかな」
#   決まり：48秒のあいだに、いちばん長い振り子が12往復、次が13往復…いちばん短い振り子が23往復する長さにしてある。だから48秒後に全部が最初の形にもどる（最後のコマ＝最初のコマ）
#           24秒で左右に分かれ、16秒・32秒で3つの組に分かれる
#   音：振り子がまん中の輪を右向きに通る瞬間に1音（1往復に1回）。高さは、その時の和音の音から、長い振り子ほど低く。和音はカノン進行（3秒ごと。48秒でちょうど2周）
#       楽器は録音のビブラフォン（pleasant.py の vibes。INST で替えられる）。響きは足さない。1秒に平均 4.4 音
#   玉は光る玉（楽譜の型・鍵盤の道と同じ作り）
#   python3 tools/pendcanon.py [info|stills|all]   LANG_OUT=en で英語
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
N = 12; P = 48.0; K0 = 12; A = math.radians(24); DUR = P; NF = int(DUR * FPS); CL = P / 16
CX, PY, LMAX = 540.0, 430.0, 1060.0
LS = [LMAX * (K0 / (K0 + i)) ** 2 for i in range(N)]; PER = [P / (K0 + i) for i in range(N)]
def hsv(h, s=.62, v=1.0):
    c = cv2.cvtColor(np.uint8([[[int(h * 179), int(s * 255), int(v * 255)]]]), cv2.COLOR_HSV2RGB)[0, 0]; return tuple(int(x) for x in c)
COLS = [hsv(.02 + .78 * i / (N - 1)) for i in range(N)]
CHORDS = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
def pos(i, t):
    th = A * math.cos(2 * math.pi * t / PER[i]); return CX + LS[i] * math.sin(th), PY + LS[i] * math.cos(th)
def cross_times(i): return [(j + .75) * PER[i] for j in range(K0 + i)]     # まん中を右向きに通る時刻
CT = [cross_times(i) for i in range(N)]

def notes():
    out = []
    for i in range(N):
        for tc in CT[i]:
            tones = K.canon_tones(int(tc // CL) % 8, 50, 86); m = tones[int(round(i / (N - 1) * (len(tones) - 1)))]; out.append((tc, m, .62 - .012 * i, .2 + .6 * i / (N - 1)))
    return sorted(out)
def audio(path):
    import pleasant as Pl
    INST = os.environ.get("INST", "vibes"); mix = Pl.Mix(DUR); N_ = mix.N
    for t, m, v, pn in notes():
        # 尾を短くして、粒を立てる
        x = Pl.tone(m, INST, v).astype(np.float64); x = x * np.exp(-np.arange(len(x)) / (SR * .2)); i = int(t * SR); g = .5 * v ** 1.3
        for seg, a in ((x, i),):
            k = min(len(seg), N_ - a); mix.st[a:a + k, 0] += seg[:k] * g * math.cos(pn * math.pi / 2); mix.st[a:a + k, 1] += seg[:k] * g * math.sin(pn * math.pi / 2)
            if k < len(seg): r = len(seg) - k; mix.st[:r, 0] += seg[k:] * g * math.cos(pn * math.pi / 2); mix.st[:r, 1] += seg[k:] * g * math.sin(pn * math.pi / 2)   # 終わりをまたぐ余韻は頭へ回す（ループ）
    return mix.write(path, dur=DUR)

BG = T.background(center=(CX, 1000)); GL_M, GL_B = T.glow(18), T.glow(52)
def glowball(buf, col, x, y, r, gain=1.0):
    T.add_glow(buf, GL_B, x, y, col, .5 * gain); T.add_glow(buf, GL_M, x, y, col, .85 * gain)
    cv2.circle(buf, (int(x * 16), int(y * 16)), int(r * 16), tuple(min(1, v_ / 255 * .45 + .6) for v_ in col), -1, cv2.LINE_AA, 4)
    cv2.circle(buf, (int((x - r * .2) * 16), int((y - r * .2) * 16)), int(r * .55 * 16), (1, 1, .97), -1, cv2.LINE_AA, 4)
Q1 = T.tr("長さだけちがう振り子12本が、カノン進行を弾く", "12 pendulums of different lengths play the Canon chords"); Q2 = T.tr("次に全部そろうのは、いつ？", "When do they all line up again?")
def make_frame(fi):
    fi = fi % NF; t = fi / FPS; buf = BG.copy(); add = np.zeros((H, W, 3), np.float32)
    cv2.line(add, (int(CX - 380), int(PY)), (int(CX + 380), int(PY)), (.30, .52, .62), 4, cv2.LINE_AA)                 # 上の横木
    for i in range(N):
        col = np.array(COLS[i], np.float32) / 255; x, y = pos(i, t)
        cv2.line(add, (int(CX * 16), int(PY * 16)), (int(x * 16), int(y * 16)), tuple(float(v) * .16 for v in col), 1, cv2.LINE_AA, 4)   # 糸
        pts = np.array([pos(i, t - .30 * q / 12) for q in range(12, -1, -1)])                                             # 光の尾（0.3 秒ぶん。時刻がマイナスでも同じ式＝ループでつながる）
        for q in range(12): cv2.line(add, tuple(np.round(pts[q] * 16).astype(int)), tuple(np.round(pts[q + 1] * 16).astype(int)), tuple(float(v) * (.08 + .5 * (q + 1) / 12) for v in col), 1 + int(4 * (q + 1) / 12), cv2.LINE_AA, 4)
        e = min(((t - tc) % P) for tc in CT[i]); ry = PY + LS[i]                                                           # まん中の輪：通った瞬間に光って広がる
        cv2.circle(add, (int(CX * 16), int(ry * 16)), int(13 * 16), tuple(float(v) * .22 for v in col), 2, cv2.LINE_AA, 4)
        if e < .35: cv2.circle(add, (int(CX * 16), int(ry * 16)), int((13 + e * 90) * 16), tuple(float(v) * (1 - e / .35) ** 1.5 for v in col), 3, cv2.LINE_AA, 4)
    gl = cv2.GaussianBlur(add, (0, 0), 6) * 1.1 + cv2.GaussianBlur(add, (0, 0), 22) * .6; buf = 1 - (1 - buf) * (1 - np.clip(add + gl, 0, 1))
    for i in range(N - 1, -1, -1): x, y = pos(i, t); glowball(buf, COLS[i], x, y, 13 + 5 * (LS[i] / LMAX))
    ci = int(t // CL) % 8
    def draw(d):
        T.fit_text(d, (W / 2, 176), Q1, 44, 840, (244, 244, 250, 255)); T.fit_text(d, (W / 2, 252), Q2, 56, 840, (255, 226, 122, 255))
        d.text((W / 2 - 12, 338), T.tr("そろうまで", "Lines up in"), font=T.fnt(38), fill=(196, 202, 224, 255), anchor="rm"); d.text((W / 2 + 12, 336), str(int(math.ceil(P - t))), font=T.fnt(62), fill=(255, 226, 122, 255), anchor="lm")
        for k, nm in enumerate(CHORDS):                                                                                 # 今の和音（カノン進行の8つ）
            x = 190 + k * 100; on = k == ci; d.text((x, 1700), nm, font=T.fnt(44 if on else 34, on), fill=(255, 236, 170, 255) if on else (130, 136, 160, 255), anchor="mm")
            if k < 7: d.text((x + 50, 1700), "→", font=T.fnt(24, False), fill=(96, 100, 124, 255), anchor="mm")
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "info":
        nt = notes(); ts = np.array([x[0] for x in nt]); print("長さ", DUR, "／ 音", len(nt), "／ 1秒ごと", list(np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0])); print("振り子の長さ", [round(l) for l in LS]); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 2.2, 8, 16, 24, 31.3, 47.5]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_pendcanon/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        print("ok"); sys.exit()
    os.makedirs("output", exist_ok=True); out = f"output/pendcanon1_{T.LANG}.mp4"; wav = f"build_pendcanon/a_{T.LANG}.wav"; audio(wav); T.encode(NF + 1, make_frame, wav, out); print(out, DUR, "秒")
