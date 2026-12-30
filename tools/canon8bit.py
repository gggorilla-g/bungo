# canon8bit.py — 8ビット風のカノン。旋律のデータは1本、読み取り位置が3つ（2小節ずつ遅れ）、音源は矩形波2つと三角波1つ
#   12/30 持ち主「ファミコンっぽい感じのやつ作ります？」＋視聴者コメント（同じ旋律の使い回し＝容量しばりのゲーム音楽と同じ手法）→ 20秒あまりの試作
#   きまり：データの帯が上から下へ流れる。音符の四角が読み取り線にふれている間だけ、その線の音源が鳴る。横の位置＝音の高さ、四角の長さ＝音の長さ
#   任天堂のロゴ・キャラ・実機画面の写しは使わない。低い解像度（180x320）と少ない色数だけを借りる
#   使い方: python3 tools/canon8bit.py still out.png 秒,秒 / video out.mp4（音つき）
import os, sys, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canonroad as R
LW, LH, SC, FPS = 180, 320, 6, 60; TK, DUR, MID, NK, ENT, ONE = R.TK, R.DUR, R.MID, R.NK, R.ENT, R.ONE
PPS = 18.75; YH = [70, 160, 250]; X0 = 14; PW = 6            # 1秒＝18.75ドット。読み取り線の高さ。半音1つ＝6ドット
BG, GRID, NOTE, DONE = (8, 8, 24), (24, 24, 56), (120, 124, 148), (44, 46, 70); CH = [(252, 160, 68), (248, 216, 88), (248, 120, 200)]; NAME = ["PULSE 1", "PULSE 2", "TRIANGLE"]
NESPITCH = bool(os.environ.get('NESPITCH'))
FNT = ImageFont.load_default()
try: JP = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 11)
except Exception: JP = FNT
def nx(m): return X0 + (int(m) - 59) * PW
def frame(t):
    im = Image.new("RGB", (LW, LH), BG); d = ImageDraw.Draw(im); d.fontmode = "1"
    for b in range(0, 40):                                    # 小節の線（データの帯の目もり）
        y = YH[0] - (b * 2.4 - t) * PPS
        if 30 < y < LH - 34: d.line([(X0 - 4, y), (X0 + 25 * PW + 2, y)], fill=GRID)
    for k in range(NK):
        yb = YH[0] - (TK[k] - t) * PPS; yt = YH[0] - (TK[k] + DUR[k] - t) * PPS + 1
        if yb < 30 or yt > LH - 34: continue
        col = NOTE if yb < YH[2] else DONE
        for c in range(3):
            if yt <= YH[c] <= yb and t - ENT[c] <= ONE: col = CH[c]
        d.rectangle([nx(MID[k]), max(30, yt), nx(MID[k]) + PW - 2, min(LH - 34, yb)], fill=col)
    for c in range(3):
        tau = t - ENT[c]; on = 0 <= tau <= ONE; col = CH[c] if on else (70, 70, 96)
        for x in range(X0 - 6, X0 + 25 * PW + 4, 2): d.point((x, YH[c]), fill=col)
        d.text((LW - 3, YH[c] - 12), ("P1", "P2", "TRI")[c], font=FNT, fill=col, anchor="ra")
        if on:
            j = min(NK - 1, int(np.searchsorted(TK, tau, "right")) - 1); x = nx(MID[j]) + PW // 2 - 1; e = tau - TK[j]; hop = int(round(3 * max(0, 1 - e / .08)))
            d.rectangle([x - 2, YH[c] - 7 - hop, x + 2, YH[c] - 3 - hop], fill=CH[c]); d.rectangle([x - 3, YH[c] - 6 - hop, x + 3, YH[c] - 4 - hop], fill=CH[c]); d.point((x - 1, YH[c] - 6 - hop), fill=(255, 255, 255))
    d.rectangle([0, 0, LW, 29], fill=BG); d.rectangle([0, LH - 33, LW, LH], fill=BG)
    d.text((8, 6), "MELODY DATA  x1", font=FNT, fill=(200, 204, 220)); d.text((8, 17), "CHANNELS     x%d" % sum(1 for c in range(3) if 0 <= t - ENT[c] <= ONE), font=FNT, fill=(200, 204, 220))
    left = ENT[2] - t
    if left > 0: d.text((LW - 8, 6), "3つそろうまで", font=JP, fill=(248, 216, 88), anchor="ra"); d.text((LW - 8, 18), "あと%d秒" % math.ceil(left), font=JP, fill=(248, 216, 88), anchor="ra")
    d.text((LW // 2, LH - 26), "ONE MELODY IN MEMORY", font=FNT, fill=(150, 154, 180), anchor="ma"); d.text((LW // 2, LH - 15), "READ 3 TIMES, 2 BARS APART", font=FNT, fill=(150, 154, 180), anchor="ma")
    return im.resize((LW * SC, LH * SC), Image.NEAREST)
def audio(path, dur):      # 12/30 持ち主「最後おとすぼめなくていい」→ 終わりの1.5秒で音を絞るのをやめた（最後の音まで同じ大きさ）
    sr = 44100; n = int(sr * dur); out = np.zeros(n); tt = np.arange(n) / sr
    def osc(kind, f, m):
        ph = (f * np.arange(m) / sr) % 1.0
        if kind == 2: s = np.round((1 - 4 * np.abs(ph - .5)) * 7.5) / 7.5; return s          # 三角波（16段のきざみ）
        hs = np.arange(1, int(sr / 2 / f) + 1); duty = .5 if kind == 0 else .25; s = np.zeros(m)  # 矩形波（倍音を足して作る。折り返しのざらつきを出さない）
        for h in hs: s += (2 / (h * np.pi)) * np.sin(np.pi * h * duty) * np.cos(2 * np.pi * h * (np.arange(m) * f / sr - duty / 2)) * 2
        return s
    for c in range(3):
        for k in range(NK):
            a = int((ENT[c] + TK[k]) * sr); m = int(DUR[k] * .92 * sr)
            if a >= n: continue
            m = min(m, n - a); f = 440 * 2 ** ((int(MID[k]) - 69) / 12)
            if NESPITCH: dv = 16 if c < 2 else 32; f = 1789773 / (dv * (round(1789773 / (dv * f) - 1) + 1))      # 実機の音の高さ：周期を入れる11ビットの値に丸める（少しずれる）
            s = osc(c, f, m); e = np.arange(m) / sr
            env = (np.floor(15 * np.maximum(.45, np.exp(-e / .35))) / 15 if c < 2 else np.ones(m)); env[:60] *= np.linspace(0, 1, 60)[:len(env[:60])]; env[-120:] *= np.linspace(1, 0, 120)[-len(env[-120:]):]
            out[a:a + m] += s * env * (.20, .16, .30)[c]
    out *= .5 / max(1e-9, np.sqrt(np.mean(out ** 2))) * .12 / .5 * 1.0; out = np.clip(out, -1, 1)
    w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    if sys.argv[1] == "still":
        ims = [frame(float(x)) for x in sys.argv[3].split(",")]; s = Image.new("RGB", (LW * SC * len(ims) + 30 * (len(ims) - 1), LH * SC), (0, 0, 0))
        for i, im in enumerate(ims): s.paste(im, (i * (LW * SC + 30), 0))
        s.resize((s.width * 1100 // (LH * SC), 1100), Image.NEAREST).save(sys.argv[2])
    else:
        dur = 24.0; audio("/tmp/c8.wav", dur)
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{LW * SC}x{LH * SC}", "-r", str(FPS), "-i", "-", "-i", "/tmp/c8.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", sys.argv[2]], stdin=subprocess.PIPE)
        for fi in range(int(dur * FPS)): ff.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
        ff.stdin.close(); ff.wait()
