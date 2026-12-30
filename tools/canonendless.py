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
for a, b in [("ENT = [0.0, 8 * Q, 16 * Q]; LOOP = ONE + 16 * Q", "NB = 28; NOSTR = bool(__import__('os').environ.get('NOSTR')); ENDT = %r; ENT = [8 * Q * i for i in range(NB)]; LOOP = 8 * Q * NB" % ENDT),
             ("BCOL = [C.col(0), C.col(4.5), C.col(9)]", "BCOL = [C.col(12.0 * ((i * 5) % NB) / NB) for i in range(NB)]"),      # となりの玉の色が近くなりすぎないよう、色の輪を5つとびで回る
             ("for b in range(3):\n        tau", "for b in range(NB):\n        tau"), ("for b, b2 in ((0, 1), (1, 2), (2, 0)):", "for b, b2 in ([] if NOSTR else [(i, (i + 1) % NB) for i in range(NB)]):"),
             ("t = (fi % NF) / FPS", "t = fi / FPS"), ("tau = (t - ENT[b]) % LOOP", "tau = ((t - ENT[b]) % LOOP if t >= ENT[b] - .62 else -9.0)"),
             ("if tau > ONE + .5: continue", "if tau > ONE + .5 or tau < -.7 or (ENDT is not None and t - tau > ENDT + 1e-6): continue")]:
    assert a in src, a[:40]; src = src.replace(a, b, 1)
M = types.ModuleType("cl"); M.__file__ = os.path.join(HERE, "canonlong.py"); exec(compile(src, "canonlong.py", "exec"), M.__dict__)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info": print(M.NK, M.ONE, M.LOOP, M.Q)
    if c == "still":
        for n, q in enumerate(sys.argv[3].split(",")): cv2.imwrite(sys.argv[2].replace(".jpg", f"_{n}.jpg"), M.frame(round(float(q) * M.FPS))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    if c == "part":
        import subprocess
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{M.W}x{M.H}", "-r", str(M.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(M.frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
