# canonendless.py — エンドレス・カノン（長尺）。12/30 持ち主「エンドレスは27だと思う」「スローにした方がいいかもね長尺は」
#   canonlong.py（曲ぜんぶ・27節の長い坂、横長）をそのまま使い、1拍1.5秒で、2小節（12秒）ごとに新しい玉を1つ入れる。いちばん古い玉は穴へ落ちる
#   坂の上にはいつも27個（玉は28個を使い回す。1つは落ちてから次に入るまでの待ち）。最初は1個ずつ増え、ENDT を渡すとそれより後は入れず、最後は1個になる
#   使い方: python3 tools/canonendless.py still out.jpg 秒,秒 / part A B out.mp4 / info
import os, sys, math, types
os.environ.setdefault("CQ", "1.5")
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ENDT = float(os.environ["ENDT"]) if os.environ.get("ENDT") else None
# 12/31 持ち主「音が汚いなぁ。もう何個でも変わらんって感じ」「5個版作るか大人しく」→ FIVE=1：曲の頭の5節だけの短い坂（最初のカノン坂と同じ形・同じ大きさ）。坂の上にはいつも5つ（玉は6つを使い回す）
FIVE = bool(os.environ.get("FIVE")); NPH = 5 if FIVE else 27
# 12/31 持ち主「フルよ一曲丸ごといきたいよ」→ SP=6：長い坂（曲ぜんぶ）のまま、玉を入れる間隔を 2小節×6＝12小節（72秒）にする。玉は5個を使い回し、坂の上にはいつも4個か5個
#   12小節はコードの一巡（2小節）の倍数なので、全員がいつも同じコードの上にいる。半音のぶつかりは計算上24%（2小節ごと＝27個のときは91%）。音の見本に持ち主「めっちゃきれい」
SP = int(os.environ.get("SP", "1")); NBALL = NPH // SP + 1
src = open(os.path.join(HERE, "canonlong.py")).read().split('if __name__ == "__main__":')[0]
if FIVE:
    for a, b in [("_N = F.notes(Q); NK", "_N = [n for n in F.notes(Q) if n[0] < 40 * Q - 1e-6]; NK"), ("SC = .6", "SC = 1.0"), ("ROUT, PIT, VEL, HT, RB, G = 645.0, 66.0,", "ROUT, PIT, VEL, HT, RB, G = 477.0, 104.0,"), ("HT, RB, G = 477.0, 104.0, 250.0 * SC * .6 / Q, 250.0,", "HT, RB, G = 477.0, 104.0, 250.0 * SC * .6 / Q, 215.0,"), ("DD, FF, CYS = 2600.0, 2010.0, 600.0", "DD, FF, CYS = 2600.0, 2130.0, 585.0"), ("def klen(m): return 96 * SC", "def klen(m): return 80 * SC")]:
        assert a in src, a; src = src.replace(a, b, 1)
for a, b in [("ENT = [0.0, 8 * Q, 16 * Q]; LOOP = ONE + 16 * Q", "NB = %d; SP = %d; " % (NBALL, SP) + "SAMEP = bool(__import__('os').environ.get('SAMEP')); SAMEH = bool(__import__('os').environ.get('SAMEH')); NOSTR = bool(__import__('os').environ.get('NOSTR')); ENDT = %r; ENT = [8 * Q * SP * i for i in range(NB)]; LOOP = 8 * Q * SP * NB" % ENDT),
             ("BCOL = [C.col(0), C.col(4.5), C.col(9)]", "BCOL = [C.col(12.0 * ((i * (2 if NB % 5 == 0 else 5)) % NB) / NB) for i in range(NB)]"),      # となりの玉の色が近くなりすぎないよう、色の輪を5つとびで回る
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
# 12/30 持ち主「板から球は結構面白い。あとはコードと繋げたり低音要素とかか」→ BASS=1：まん中の穴に低音の輪（板8枚＝通奏低音 D A B F# G D G A）。大きめの玉が1拍に1枚ずつ弾いて2小節で1周する
#   27個の玉は2小節ずつ離れているのでいつも同じコードの上にいる → 低音の玉が板を弾いた瞬間、板から玉への線がそのコードの色になる（5色を淡く）
BASS = bool(os.environ.get("BASS"))
if BASS:
    for a, b in [("t = fi / FPS", "t = fi / FPS; CUR[0] = chordcol(t)"), ("dp = dips(taus)", "dp = dips(taus); items += bassitems(t)"), ("        elif kind == 2:\n", "        elif kind == 3: bassdraw(buf, d)\n        elif kind == 2:\n"), ("+ LCOL * f", "+ CUR[0] * f"), ("(proj(x, gh, z)[:2], proj(x, y + RB * .4, z)[:2], .55 * al, 0.0)", "(proj(x, gh, z)[:2], proj(x, y + RB * .4, z)[:2], .8 * al, 0.0)")]:
        assert a in src, a; src = src.replace(a, b, 1)
    src = src.replace("def frame(fi):", """CUR = [LCOL]; BMID = [50, 45, 47, 42, 43, 38, 43, 45]; CHD = [0, 1, 2, 3, 4, 0, 4, 1]
CCOL = [np.array(c, np.float32) / 255 * .6 + np.array([1.0, .93, .80], np.float32) * .4 for c in [(76, 154, 236), (76, 208, 32), (176, 98, 236), (236, 106, 100), (212, 136, 32)]]
REND = float(np.interp(LT, CUM, rr)); BRO = REND - klen(71) / 2 - 16; BRI = BRO * .42; BHT = 10.0; BRB = RB * 1.3; BPK = 34.0; BSPR = T.sprite((232, 216, 184), 26)
def chordcol(t):
    n = int(t / Q + 1e-6); e = t - n * Q; a, b = CCOL[CHD[(n - 1) % 8]], CCOL[CHD[n % 8]]; u = min(1.0, e / .25); return a * (1 - u) + b * u
def bpos(k): a = A0 + math.radians(45 * k + 22.5); r = (BRO + BRI) / 2; return r * math.cos(a), r * math.sin(a)
BEND = (math.floor(ENDT / (8 * Q * SP)) * 8 * Q * SP + ONE) if ENDT is not None else None      # 最後の玉が弾き終える時刻。そこで低音の玉も止まる
def bassitems(t):
    n = int(t / Q + 1e-6); e = t - n * Q; out = []
    if BEND is not None and t >= BEND:
        n = int(BEND / Q + 1e-6); x, z = bpos(n % 8); return [(bpos(k)[1], 3, ("pl", k, 0.0, 0)) for k in range(8)] + [(z + 26, 3, ("ball", x, BHT, z, 9.0))]
    for k in range(8):
        lit = math.exp(-e / .35) if k == n % 8 else 0.0; out.append((bpos(k)[1], 3, ("pl", k, lit, CHD[n % 8])))
    (xa, za), (xb, zb) = bpos(n % 8), bpos((n + 1) % 8); u = e / Q; x, z = xa + (xb - xa) * u, za + (zb - za) * u; y = BHT + 4 * BPK * u * (1 - u); out.append((z + 26, 3, ("ball", x, y, z, e))); return out
def fillp(buf, pts, col, al=1.0):
    pts = np.array(pts, np.float32); x0, y0 = int(pts[:, 0].min()) - 2, int(pts[:, 1].min()) - 2; x1, y1 = int(pts[:, 0].max()) + 3, int(pts[:, 1].max()) + 3; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0: return
    m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [np.round((pts - [x0, y0]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); f = (m.astype(np.float32) / 255 * al)[..., None]; r = buf[y0:y1, x0:x1]; r[:] = r * (1 - f) + np.array(col, np.float32) * f
def bassdraw(buf, d):
    if d[0] == "pl":
        _, k, lit, ch = d; aa = A0 + np.radians(np.linspace(45 * k + 2.5, 45 * k + 42.5, 10)); u = (BMID[k] - 38) / 12.0; tone = np.array([.40, .26, .16], np.float32) * (1 - u) + np.array([.70, .52, .34], np.float32) * u
        P = lambda r, y, a: [proj(r * math.cos(q), y, r * math.sin(q))[:2] for q in a]
        fillp(buf, P(BRO, BHT, aa) + P(BRO, -40.0, aa[::-1]), tone * .42); fillp(buf, P(BRO, BHT, aa) + P(BRI, BHT, aa[::-1]), tone)
        if lit > .02: fillp(buf, P(BRO, BHT, aa) + P(BRI, BHT, aa[::-1]), CCOL[ch], .55 * lit)
    else:
        _, x, y, z, e = d; X, Y, s = proj(x, y + BRB, z); gx, gy, gs = proj(x, BHT, z); hh = y - BHT; R.shade(buf, gx + 2, gy + 1, (10 + hh * .09) * gs, .40 / (1 + hh / 45))
        sz = max(4, int(round(BSPR.shape[0] * s * BRB / 26))); sp = cv2.resize(BSPR, (sz, sz), interpolation=cv2.INTER_AREA)
        if e < .2: k = 1 - .17 * math.exp(-e / .045); sp = C.squash(sp, k); Y += sz * (1 - k) * .3
        T.blit(buf, sp, X, Y, 1.0)
def frame(fi):""", 1)
# 12/30 本番は30コマ/秒（EFPS=30）。27個だと1コマ0.19秒かかり、60コマでは書き出しが2時間半になるため。ゆっくりの曲なので動きの差は小さい
if os.environ.get("EFPS"): a = "W, H, FPS = 1920, 1080, 60"; assert a in src; src = src.replace(a, "W, H, FPS = 1920, 1080, %d" % int(os.environ["EFPS"]), 1)
M = types.ModuleType("cl"); M.__file__ = os.path.join(HERE, "canonlong.py"); exec(compile(src, "canonlong.py", "exec"), M.__dict__)
from PIL import Image, ImageDraw, ImageFont
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"; SERB = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
def fser(sz, path=SERIF):
    i = next((i for i in range(8) if "JP" in " ".join(ImageFont.truetype(path, 20, index=i).getname())), 0); return ImageFont.truetype(path, sz, index=i)
F1, F2, F3 = fser(40), fser(92), fser(19, SERB); FULL = 8 * M.Q * SP * (NBALL - 1) if SP > 1 else 8 * M.Q * (NPH - 1)      # 最後の玉が入ってそろう時刻
def frame(fi):      # 画面の日本語はカウントダウンだけ（左の余白）。英語は小さな飾り
    t = fi / M.FPS; a = M.frame(fi); left = FULL - t
    img = Image.fromarray(a); d = ImageDraw.Draw(img, "RGBA")
    if left > -1.2:
        al = int(255 * min(1, max(0, (left + 1.2) / 1.2))) if left < 0 else int(255 * min(1, t / 1.0)); n = str(max(0, int(math.ceil(left))))
        d.text((84, 470), "5つそろうまで" if (FIVE or NBALL == 5) else "27個そろうまで", font=F1, fill=(236, 226, 205, al), anchor="ls"); d.text((84, 548), "あと", font=F1, fill=(236, 226, 205, al), anchor="ls"); x = 84 + d.textlength("あと", font=F1) + 10
        d.text((x, 548), n, font=F2, fill=(222, 186, 110, al), anchor="ls"); d.text((x + d.textlength(n, font=F2) + 8, 548), "秒", font=F1, fill=(236, 226, 205, al), anchor="ls")
    d.text((84, 1004), "ENDLESS CANON", font=F3, fill=(190, 178, 160, 255), anchor="ls"); d.text((84, 1032), "A NEW BALL EVERY TWO BARS" if SP == 1 else "A NEW BALL EVERY %d BARS" % (2 * SP), font=F3, fill=(150, 140, 126, 255), anchor="ls")
    return np.asarray(img)
def synth(evs, dur, bass=False):      # trendkit の Audio.write と同じ鳴らし方。ただし音量は外から決める（区間ごとに音量が変わらないように）。返すのは丸める前の波
    T = M.T; a = T.Audio(dur, mat="rosewoodlong" if bass else "rosewood", max_same=8, window=.012); a.ev = evs
    import trendkit as TT; K = TT.K; SR = TT.SR; N = int(SR * dur); st = np.zeros((N, 2), np.float32); ev = sorted(evs, key=lambda e: (e[0], e[1])); kept = []; i = 0
    while i < len(ev):
        j = i
        while j < len(ev) and ev[j][0] - ev[i][0] < .012: j += 1
        kept += sorted(ev[i:j], key=lambda e: -e[2])[:8]; i = j
    for n, (t, m, vel, pan, mt) in enumerate(kept):
        x = K.knock(m, vel, mt, n % 7); a0 = int(t * SR)
        if a0 < 0 or a0 >= N: continue
        k = min(len(x), N - a0); st[a0:a0 + k, 0] += x[:k] * math.cos(pan * math.pi / 2) * vel; st[a0:a0 + k, 1] += x[:k] * math.sin(pan * math.pi / 2) * vel
    return K.room(st, .07, .7)
def notes_of(E, lo, hi, org):      # 入る時刻 E の玉の音のうち、[lo, hi) にあるもの。時刻は org を0として
    P = 8 * M.Q; out = []
    for k in range(M.NK):
        t = E + float(M.TK[k])
        if lo <= t < hi: out.append((t - org, int(M.MID[k]), (.70 if M.DUR[k] >= M.Q * .5 else .58 if M.DUR[k] >= M.Q * .25 else .50), .3 + .4 * ((int(round(E / P)) * 5) % NPH) / (NPH - 1), "rosewoodlong" if M.DUR[k] >= M.Q * .99 else "rosewood"))
    return out
def wavout(path, x):
    import wave
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(M.T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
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
        if BASS:      # 低音：1拍に1音。同時に鳴る数の間引き（max_same）で落ちないよう、別に作って重ねる。大きさは BRMS（旋律は .13）
            bb = T.Audio(P * 3 + 4, mat="rosewoodlong", max_same=8, window=.012)
            for r in range(3):
                for i in range(8): bb.note(r * P + i * M.Q, M.BMID[i], vel=.7, pan=.5, mat="rosewoodlong")
            bb.write(sys.argv[2] + ".bass.wav", room=(.07, .7), under=None, target_rms=float(os.environ.get("BRMS", ".05")))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(P), "-t", str(P), "-i", sys.argv[2] + ".raw.wav", "-ss", str(P), "-t", str(P), "-i", sys.argv[2] + ".bass.wav", "-filter_complex", "[0:a]highshelf=f=4500:g=-3[m];[m][1:a]amix=inputs=2:normalize=0,alimiter=limit=0.89:level=0", sys.argv[2]], check=True)
        else: subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(P), "-t", str(P), "-i", sys.argv[2] + ".raw.wav", "-af", "highshelf=f=4500:g=-3", sys.argv[2]], check=True)
    if c == "still":
        for n, q in enumerate(sys.argv[3].split(",")): cv2.imwrite(sys.argv[2].replace(".jpg", f"_{n}.jpg"), frame(round(float(q) * M.FPS))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    if c == "part":
        import subprocess
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{M.W}x{M.H}", "-r", str(M.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
    if c == "chunks":      # chunks <はじめの秒> <おわりの秒> <出力の頭> <何番目の係 0|1>：20秒ずつに分けて書き出す。もうあるものは飛ばす（途中で止まっても続きから）
        import subprocess; A, B, pre, w = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], int(sys.argv[5]); n = 0; t = A
        while t < B - 1e-6:
            e = min(B, t + 20); out = f"{pre}_{int(round(t)):04d}.mp4"
            if n % 2 == w and not os.path.exists(out):
                ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{M.W}x{M.H}", "-r", str(M.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out + ".tmp.mp4"], stdin=subprocess.PIPE)
                for fi in range(int(round(t * M.FPS)), int(round(e * M.FPS))): ff.stdin.write(frame(fi).tobytes())
                ff.stdin.close(); ff.wait(); os.rename(out + ".tmp.mp4", out)
            n += 1; t = e
    if c == "fullwav":      # fullwav <出力の頭>：はじまり（0〜L秒）・くり返し（L秒）・おわり（2L秒〜）の音。L=玉がひと回りする長さ。音量は「そろったあとの1単位（S秒）」で1度だけ決めて、全部に同じ倍率をかける
        import subprocess; S = 8 * M.Q * SP; SR = M.T.SR; pre = sys.argv[2]; LD = 1.0; NBL = NBALL; L = NBL * S; K0 = int(math.ceil(M.ONE / S))
        def bassn(lo, hi, org): return [(i * M.Q - org, M.BMID[i % 8], .7, .5, "rosewoodlong") for i in range(int(lo / M.Q), int(math.ceil(hi / M.Q))) if lo <= i * M.Q < hi]
        st = synth([n for j in range(-K0, 3) for n in notes_of(j * S, 0, 3 * S, -LD)], 3 * S + 4 + LD); sb = synth(bassn(0, 3 * S, -LD), 3 * S + 4 + LD, True)
        cut = lambda x, a, b: x[int((a + LD) * SR):int((b + LD) * SR)]
        rm = float(np.sqrt((cut(st, S, 2 * S) ** 2).mean())); rb = float(np.sqrt((cut(sb, S, 2 * S) ** 2).mean())); BR = float(os.environ.get("BRMS", ".05"))
        fin = lambda m, b: np.tanh(m / rm * .13 * 1.2) / 1.2 + np.tanh(b / rb * BR * 1.2) / 1.2
        unit = fin(cut(st, S, 2 * S), cut(sb, S, 2 * S)); wavout(pre + "_loop.raw.wav", np.concatenate([unit] * NBL))
        st = synth([n for j in range(NBL + 2) for n in notes_of(j * S, 0, L + S, -LD)], L + S + 4 + LD); sb = synth(bassn(0, L + S, -LD), L + S + 4 + LD, True); wavout(pre + "_intro.raw.wav", fin(cut(st, 0, L), cut(sb, 0, L)))
        O = 2 * L - (S if SP > 1 else 3 * S); E1 = 2 * L - S; END = E1 + M.ONE      # おわり：2L の少し前から鳴らしはじめ、2L から使う。2L の1単位前に入った玉が最後
        st = synth([n for j in range(int(math.floor((O - M.ONE) / S)), int(round(E1 / S)) + 1) for n in notes_of(j * S, O, END + 1, O - LD)], END - O + 8 + LD); sb = synth(bassn(O, END, O - LD), END - O + 8 + LD, True); wavout(pre + "_outro.raw.wav", fin(cut(st, 2 * L - O, END - O + 6), cut(sb, 2 * L - O, END - O + 6)))
        for nm in ("intro", "loop", "outro"): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{pre}_{nm}.raw.wav", "-af", "highshelf=f=4500:g=-3,alimiter=limit=0.89:level=0" + (",afade=t=out:st=%.1f:d=4" % (END - 2 * L + 2) if nm == "outro" else ""), f"{pre}_{nm}.wav"], check=True); os.remove(f"{pre}_{nm}.raw.wav")
        print("L=%.0f END=%.0f" % (L, END))
