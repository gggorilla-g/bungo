# pendwood.py — カノンボールの要領の振り子（12/24 持ち主「カノンボールの容量で上から短い→長いでいいのでは。。振り子」）。縦のショート・24秒ループ
#   きまり：振り子10個は同じ支点から下がり、上が短く下が長い。24秒のあいだに、いちばん下が12回、次が13回 … いちばん上が21回、左の板に当たる。長さは (12/回数)^2 に比例。だから24秒ごとに全部が同時に当たる
#   板に当たると同じ速さで跳ね返る（カノンボールが床の板ではねるのと同じ）。白い糸がとなりの玉どうしを順につなぐ
#   音：板に当たるたびに1音（165音＝カノンボールと同じ）。長いほど低い。和音はカノン進行（3秒ごと・ハ長調）
#   BOARD=0：板なし（12/24 持ち主「板がないと？」）。支点はまん中、左右に自由にゆれる。右向きにまん中を通る瞬間に1音
#   python3 tools/pendwood.py stills|audio|all
import math, os, sys, subprocess
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K, enaccent as EA, chordwood2 as CW
W, H, FPS, SR = T.W, T.H, T.FPS, T.SR; BOARD = os.environ.get("BOARD", "1") == "1"; BD = "build_pendwood" + ("" if BOARD else "0"); OUT = "output/pendwood_ja.mp4" if BOARD else "output/pendfree_ja.mp4"; os.makedirs(BD, exist_ok=True)
NB, CYC, OFF = 10, 24.0, 2.0; NF = int(CYC * FPS); CHL = CYC / 8; CNT = [12 + i for i in range(NB)]; PER = [CYC / n for n in CNT]      # i=0 がいちばん下（長い）
PX, PY, LMAX, AMP = (176.0, 396.0, 1080.0, math.radians(50)) if BOARD else (540.0, 396.0, 1080.0, math.radians(25)); LEN = [LMAX * (12 / n) ** 2 for n in CNT]; R = [26 - 11 * i / (NB - 1) for i in range(NB)]
NOTE = CW.NOTE; NAMES = ["C", "G", "Am", "Em", "F", "C", "F", "G"]; INK = np.array([1.0, .93, .80], np.float32)
col = lambda i: tuple(int(v) for v in ((lambda u, a, b, c: a + (b - a) * u * 2 if u < .5 else b + (c - b) * (u * 2 - 1))(i / (NB - 1), np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.]))))
tones = lambda c: [m - 2 for m in K.canon_tones(c, 52, 110)][:NB]
ang = lambda i, t: AMP * math.sin((1 if BOARD else 2) * math.pi * ((t % PER[i]) / PER[i]))
def pos(i, t): a = ang(i, t); return PX + LEN[i] * math.sin(a), PY + LEN[i] * math.cos(a)
YB = [PY + l for l in LEN]; HB = []
for i in range(NB): up = (YB[i] - YB[i + 1]) / 2 if i < NB - 1 else (YB[i - 1] - YB[i]) / 2; HB.append(min(up, (YB[i - 1] - YB[i]) / 2 if i else up) * 2 * .86)
HB = [min(h, 104) for h in HB]; TH = 40
PAD = [CW.board(int(HB[i]), TH, 60 + i) for i in range(NB)]; PAD = [np.ascontiguousarray(np.rot90(p)) for p in PAD]; SPR = [T.sprite(col(i), int(round(R[i]))) for i in range(NB)]; GL = T.glow(46); BG = CW.BG
def arcs():
    b = BG.copy(); m = np.zeros((H, W), np.uint8)                                           # 玉の通り道（うすい弧）
    for i in range(NB): p = np.array([[(PX + LEN[i] * math.sin(a)) * 16, (PY + LEN[i] * math.cos(a)) * 16] for a in np.linspace(0 if BOARD else -AMP, AMP, 90)]).round().astype(np.int32); cv2.polylines(m, [p], False, 255, 2, cv2.LINE_AA, 4)
    b += (m.astype(np.float32) / 255 * .10)[..., None] * INK; return b
BG = arcs()
def frame(fi):
    t = (fi / FPS + OFF) % CYC; buf = BG.copy(); ci = int((t + 1e-6) // CHL) % 8; tn = tones(ci); p = [pos(i, t) for i in range(NB)]; e = [t % PER[i] for i in range(NB)]; dip = [6 * math.exp(-q / .07) * math.sin(math.pi * min(1, q / .14)) if q < .4 else 0 for q in e]
    m = np.zeros((H, W), np.uint8); [cv2.line(m, (int(PX * 16), int(PY * 16)), (round(x * 16), round(y * 16)), 255, 1, cv2.LINE_AA, 4) for x, y in p]; y0, y1 = int(PY) - 10, int(PY + LMAX + 40); reg = buf[y0:y1]; reg += (m[y0:y1].astype(np.float32) / 255 * .26)[..., None] * INK
    lm = np.zeros((y1 - y0, W), np.uint8); cv2.polylines(lm, [np.array([[x * 16, (y - y0) * 16] for x, y in p]).round().astype(np.int32)], False, 255, 4, cv2.LINE_AA, 4); lf = lm.astype(np.float32) / 255; lg = cv2.resize(cv2.GaussianBlur(cv2.resize(lf, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), 2), (W, y1 - y0)); reg[:] = 1 - (1 - reg) * (1 - (lg * .26)[..., None] * INK); reg[:] = reg * (1 - (lf * .86)[..., None]) + INK * (lf * .86)[..., None]
    for i in range(NB):
        xb = PX - R[i] - TH - dip[i] if BOARD else p[i][0] - TH * .7
        if e[i] < .6: T.add_glow(buf, GL, xb + TH * .7, YB[i] if BOARD else p[i][1], col(i), (.26 - .014 * i) * math.exp(-e[i] / .13))
        if BOARD: T.paste(buf, PAD[i], int(round(xb)), int(YB[i] - PAD[i].shape[0] / 2))
    cv2.circle(buf, (int(PX * 16), int(PY * 16)), 9 * 16, (.86, .70, .45), -1, cv2.LINE_AA, 4); cv2.circle(buf, (int(PX * 16), int(PY * 16)), 4 * 16, (.25, .17, .10), -1, cv2.LINE_AA, 4)
    for i in range(NB - 1, -1, -1): T.blit(buf, SPR[i], p[i][0], p[i][1])
    left = 0 if t < 1.4 else math.ceil(CYC - t)
    def draw(d):
        T.fit_text(d, (W / 2, 176), "長さだけちがう振り子10個でカノン進行を鳴らす", 60, 960, (246, 238, 226, 255)); T.fit_text(d, (W / 2, 266), "全部そろった" if left == 0 else "1つおきに逆向きでそろった" if not BOARD and 11.9 <= t < 13.1 else f"あと{left}秒で全部そろう", 74, 960, (255, 214, 128, 255))
        for i in range(NB): BOARD and d.text((62, YB[i]), NOTE[tn[i] % 12], font=T.fnt(int(24 + 14 * (1 - i / (NB - 1)))), fill=(255, 226, 150, 255) if e[i] < .18 else (226, 214, 196, 255), anchor="mm")
        d.text((W / 2, 1572), "  ".join(NAMES), font=T.fnt(1), fill=(0, 0, 0, 0), anchor="mm")
        for k, nm in enumerate(NAMES): d.text((232 + k * 88, 1574), nm, font=T.fnt(42 if k == ci else 32, k == ci), fill=(255, 226, 150, 255) if k == ci else (150, 136, 118, 255), anchor="mm")
        EA.draw(d, W, top="TEN PENDULUMS PLAY THE CANON", bottom="SHORT ONES ARE FAST  LONG ONES ARE SLOW", jolt=None, ytop=100, ybot=1650)
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)
def audio(path):
    a = T.Audio(CYC * 3, max_same=6, window=.012); pads = []
    for r in range(3):
        for i in range(NB):
            for k in range(CNT[i]): t = k * PER[i]; a.note(r * CYC + t + .001, tones(int((t + 1e-6) // CHL) % 8)[i], vel=.60 + .27 * (1 - i / NB), pan=.35 + .3 * i / (NB - 1), mat=("bamboo", "wood", "bamboo", "hollow")[i % 4])
        for c in range(8): r_, _, f5 = K.CANON[c]; pads.append((r_ - 2, r_ + 10, f5 + 10))
    under = K.pad(pads, CHL, CYC * 3 + .5, .040)[:int(SR * CYC * 3)]; a.write(path + ".w.wav", room=(.08, .7), under=under)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(CYC + OFF), "-t", str(CYC), "-i", path + ".w.wav", "-ar", str(SR), path + ".c.wav"], check=True); z = lambda f: subprocess.run(["ffmpeg", "-i", f, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I = float(z(path + ".c.wav").split("I:")[1].split()[0])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path + ".c.wav", "-af", f"volume={-15 - I}dB,alimiter=limit=0.8:level=false:attack=2:release=60:latency=true", "-ar", str(SR), path], check=True); print(" ".join(z(path).split()))
def part(q):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", f"{BD}/v{q}.mp4"], stdin=subprocess.PIPE)
    for fi in range(NF * q // 2, NF * (q + 1) // 2): ff.stdin.write(np.asarray(frame(fi)).tobytes())
    ff.stdin.close(); ff.wait()
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        import time; z = time.time()
        for n, t in enumerate((0, 1, 3.3, 6, 10, 14, 18.6, 22.02)): Image.fromarray(np.asarray(frame(int(t * FPS)))).save(f"{BD}/s{n}.jpg", quality=90)
        print("秒/コマ", round((time.time() - z) / 8, 3)); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%d.jpg", "-vf", "scale=500:-1,tile=4x2", "-frames:v", "1", f"{BD}/m.jpg"]); sys.exit()
    audio(f"{BD}/a.wav")
    if sys.argv[1] == "all":
        import multiprocessing as mp
        ps = [mp.Process(target=part, args=(q,)) for q in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]; open(f"{BD}/l.txt", "w").write("file 'v0.mp4'\nfile 'v1.mp4'\n"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{BD}/l.txt", "-i", f"{BD}/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True); print("書き出し")
