# canonendless.py — エンドレス・カノン（長尺）。12/30 持ち主「エンドレスは27だと思う」「スローにした方がいいかもね長尺は」
#   canonlong.py（曲ぜんぶ・27節の長い坂、横長）をそのまま使い、1拍1.5秒で、2小節（12秒）ごとに新しい玉を1つ入れる。いちばん古い玉は穴へ落ちる
#   坂の上にはいつも27個（玉は28個を使い回す。1つは落ちてから次に入るまでの待ち）。最初は1個ずつ増え、ENDT を渡すとそれより後は入れず、最後は1個になる
#   使い方: python3 tools/canonendless.py still out.jpg 秒,秒 / part A B out.mp4 / info
import os, sys, math, types
os.environ.setdefault("CQ", "1.5")
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ENDT = float(os.environ["ENDT"]) if os.environ.get("ENDT") else None
src = open(os.path.join(HERE, "canonlong.py")).read().split('if __name__ == "__main__":')[0]
for a, b in [("ENT = [0.0, 8 * Q, 16 * Q]; LOOP = ONE + 16 * Q", "NB = 28; SAMEP = bool(__import__('os').environ.get('SAMEP')); SAMEH = bool(__import__('os').environ.get('SAMEH')); NOSTR = bool(__import__('os').environ.get('NOSTR')); ENDT = %r; ENT = [8 * Q * i for i in range(NB)]; LOOP = 8 * Q * NB" % ENDT),
             ("BCOL = [C.col(0), C.col(4.5), C.col(9)]", "BCOL = [C.col(12.0 * ((i * 5) % NB) / NB) for i in range(NB)]"),      # となりの玉の色が近くなりすぎないよう、色の輪を5つとびで回る
             ("for b in range(3):\n        tau", "for b in range(NB):\n        tau"), ("for b, b2 in ((0, 1), (1, 2), (2, 0)):", "for b, b2 in ([] if NOSTR else simpairs(bl)):"), *([] if os.environ.get("SAMEH") else [("* (.55 + .45 * pu)", "* pu"), ("pu = math.exp(-A[5] / .22)", "pu = math.exp(-A[5] / .45)")]),
             ("t = (fi % NF) / FPS", "t = fi / FPS"), ("tau = (t - ENT[b]) % LOOP", "tau = ((t - ENT[b]) % LOOP if t >= ENT[b] - .62 else -9.0)"),
             ("if tau > ONE + .5: continue", "if tau > ONE + .5 or tau < -.7 or (ENDT is not None and t - tau > ENDT + 1e-6): continue")]:
    assert a in src, a[:40]; src = src.replace(a, b, 1)
# 12/30 持ち主「同時に着地した時だけ繋がるとか」→ 糸は、同じ瞬間に板へ着いた玉どうしだけを結ぶ（坂の上の順に）。着いた瞬間に出て、0.45秒ほどで消える
src = src.replace("def frame(fi):", """def simpairs(bl):
    g = {}
    for b, v in bl.items():
        if SAMEH:      # SAMEP=1 も付けると「同じ瞬間に着いた、同じ音の高さの玉どうし」だけ（12/30 持ち主「同じ音の高さにしようか」）。どちらかが次の板へ着くと消える
                       # 12/30 持ち主「同じタイミングの同じ高さだけひもでつながると」→ 同じ瞬間に着いて、同じ長さの音（＝同じ高さまで跳ぶ）の玉どうしだけ。跳んでいる間ずっと同じ高さなので、ひもは水平のまま上下する
            j = int(np.searchsorted(TK, v[4], "right")) - 1
            if v[4] >= 0 and j < NK - 1: g.setdefault((int(round(v[5] / .02)), (int(MID[j]) if SAMEP else int(round(DUR[j] / Q * 96)))), []).append((v[4], b))
        elif v[4] >= 0 and v[5] < 1.6: g.setdefault(int(round(v[5] / .02)), []).append((v[4], b))
    out = []
    for m in g.values():
        m.sort()
        out += [(m[i][1], m[i + 1][1]) for i in range(len(m) - 1)]
    return out
def frame(fi):""", 1)
# 12/30 持ち主「もしくは板から球まで線を伸ばすか」→ STEM=1 で、玉の真下の板から玉まで細い線を1本引く（玉が板にいる間は長さゼロ。跳ぶと伸びる）
if os.environ.get("STEM"):
    a = "bl[b] = (x, y, z, al, tau, e); items.append((float(z) + 26, 1, (b, x, y, z, al, e, gh)))"; assert a in src
    src = src.replace(a, a + """
        if gh is not None and y - gh > 1.5: items.append((float(z) + 25.9, 2, (proj(x, gh, z)[:2], proj(x, y + RB * .4, z)[:2], .55 * al, 0.0)))""", 1)
M = types.ModuleType("cl"); M.__file__ = os.path.join(HERE, "canonlong.py"); exec(compile(src, "canonlong.py", "exec"), M.__dict__)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info": print(M.NK, M.ONE, M.LOOP, M.Q)
    if c == "count":      # そろったあとの12秒で、ひもが何本出ているか（0.05秒きざみ）
        ns = []
        for t in np.arange(336, 348, .05):
            bl = {}
            for b in range(M.NB):
                tau = (t - M.ENT[b]) % M.LOOP
                if tau > M.ONE: continue
                j = int(np.searchsorted(M.TK, tau, "right")) - 1; bl[b] = (0, 0, 0, 1, tau, tau - M.TK[j])
            ns.append(len(M.simpairs(bl)))
        ns = np.array(ns); print("平均 %.1f本  最大 %d本  0本の時間 %.0f%%" % (ns.mean(), ns.max(), 100 * (ns == 0).mean()))
    if c == "wav":      # 27個そろったあとの12秒（2小節）。どの12秒も同じ響きなので、3回ぶん鳴らしてまん中を切り出す＝つなぎ目なし
        import wave, subprocess; T = M.T; P = 8 * M.Q; a = T.Audio(P * 3 + 4, mat="rosewood", max_same=8, window=.012)
        for r in range(3):
            for k in range(M.NK): a.note(r * P + float(M.TK[k]) % P, int(M.MID[k]), vel=(.70 if M.DUR[k] >= M.Q * .5 else .58 if M.DUR[k] >= M.Q * .25 else .50), pan=.3 + .4 * ((int(M.TK[k] / P + 1e-6) * 5) % 27) / 26, mat=("rosewoodlong" if M.DUR[k] >= M.Q * .99 else "rosewood"))
        a.write(sys.argv[2] + ".raw.wav", room=(.07, .7), under=None, target_rms=.13)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(P), "-t", str(P), "-i", sys.argv[2] + ".raw.wav", "-af", "highshelf=f=4500:g=-3", sys.argv[2]], check=True)
    if c == "still":
        for n, q in enumerate(sys.argv[3].split(",")): cv2.imwrite(sys.argv[2].replace(".jpg", f"_{n}.jpg"), M.frame(round(float(q) * M.FPS))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    if c == "part":
        import subprocess
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{M.W}x{M.H}", "-r", str(M.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(M.frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
