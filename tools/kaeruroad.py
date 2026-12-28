# kaeruroad.py — 「かえるの歌」（もとはドイツ語圏の古い童謡。旋律だけ使う）の音のならびと、輪唱の入り（2小節おき・4つ）
import numpy as np
W, H, FPS, Q = 1080, 1920, 60, .45
N = {"C": 60, "D": 62, "E": 64, "F": 65, "G": 67, "A": 69}
SEQ = "C1 D1 E1 F1 E1 D1 C2 E1 F1 G1 A1 G1 F1 E2 C2 C2 C2 C2 C.5 C.5 D.5 D.5 E.5 E.5 F.5 F.5 E1 D1 C2".split()
NOTES = [(N[s[0]], float(s[1:])) for s in SEQ]; DUR = np.array([d * Q for _, d in NOTES]); TK = np.concatenate([[0], np.cumsum(DUR)]); MID = [m for m, _ in NOTES]; NK = len(NOTES)
ONE = float(TK[-1]); assert abs(ONE - 32 * Q) < 1e-6
ENT = [0.0, 8 * Q, 16 * Q, 24 * Q]; LOOP = ONE + ENT[-1]; NF = int(round(LOOP * FPS))
def shade(buf, x, y, sg, a):
    n = int(sg * 3); x0, y0 = int(x) - n, int(y) - n; xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + 2 * n + 1), min(H, y0 + 2 * n + 1)
    if xb <= xa or yb <= ya: return
    yy, xx = np.mgrid[ya:yb, xa:xb].astype(np.float32); buf[ya:yb, xa:xb] *= (1 - a * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sg * sg)))[..., None]
