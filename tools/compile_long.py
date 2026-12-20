# compile_long.py — 長尺の詰め合わせ「カノン進行で全部そろうしかけ」（横 1920×1080・30コマ）
#   持ち主 12/20「長編バズは」→ 調べた結果（英語圏で 8〜9分の「N Satisfying Physics Simulations」が 23万〜230万回）→「詰め合わせでもじありで」
#   ショートの切り貼りにはしない：各しかけの絵だけを、文字なしで横長の画面に描き直し、右に文字の欄を置く
#     （元のショートの文字は消す。T.to_frame の文字書きを空にして、遊び場の正方形だけを切り出す）
#   文字は共通ルール：読点・体言止め・助詞止め・倒置・擬人化なし
#   1しかけ＝1区間。区間ごとに別のプロセスで描く（環境変数でしかけを切り替えるため・途中で落ちても続きから）
#   python3 tools/compile_long.py seg K ／ still K ／ all（全区間→つなぐ）
import math, os, sys, subprocess, json, wave
import numpy as np

SEGS = [
    dict(mod="chordwood", env={}, main="10個のボールが\n板の上ではねる", sub="左から12回 13回 … 21回はねる\n18秒で全部そろう", align=18.9, y0=450),
    dict(mod="chordwood_q", env={"Q": "many"}, main="ボールを40個に\nしてもそろう", sub="左から12回 … 51回はねる\nやはり18秒で全部そろう", align=18.9, y0=450),
    dict(mod="chordwood_q", env={"Q": "hundred"}, main="ボールを100個に\nしてもそろう", sub="左から12回 … 111回はねる\nやはり18秒で全部そろう", align=18.9, y0=450),
    dict(mod="chordbreak", env={"MODE": "break"}, main="玉が重ねた板を\n1枚ずつ割っていく", sub="12枚 … 21枚の柱を18秒でちょうど割りきる", align=18.9, y0=410),
    dict(mod="chordorbit", env={}, shift=2, main="15個の光の玉が\n輪を回る", sub="外の玉は6周して内の玉は20周する\n36秒で全部そろう", align=34, y0=450),
    dict(mod="chordorbit", env={"NB": "100"}, shift=2, main="光の玉を100個に\nしてもそろう", sub="外から6周 … 105周する\nやはり36秒で全部そろう", align=34, y0=450),
    dict(mod="chordtri", env={}, main="通り道を\n三角形にする", sub="上の角を通るたびに1音鳴る", align=34, y0=450),
    dict(mod="chordpath", env={"KIND": "square"}, main="通り道を\n四角にする", sub="上の辺のまん中を通るたびに1音鳴る", align=34, y0=450),
    dict(mod="chordpath", env={"KIND": "star"}, main="通り道を\n星の形にする", sub="いちばん上の角を通るたびに1音鳴る", align=34, y0=450),
    dict(mod="chordpath", env={"KIND": "eight"}, main="通り道を\n8の字にする", sub="どの玉もまん中を通る", align=34, y0=450),
    dict(mod="chordpath", env={"KIND": "rev"}, main="1本おきに\n逆向きに回す", sub="時計回りはあたたかい色で逆回りは青い色になる", align=34, y0=450),
    dict(mod="chordspring", env={"APEX": "1"}, shift=2, main="輪を山の形に積む", sub="頂点が下がってすり鉢になりまた山にもどる", align=34, y0=450),
    dict(mod="chordtilt", env={"FULL": "0"}, main="輪を縦の軸で傾ける", sub="内側の輪ほど大きく傾いて平らにもどる", align=34, y0=450),
    dict(mod="chordtilt", env={"FULL": "1"}, main="輪を1回転させる", sub="縦の軸のまわりでどの輪も36秒で360°回る", align=34, y0=450),
]
OW, OH, OFPS = 1920, 1080, 30
BD = "build_compile"; OUT = "output/compile_canon1_ja.mp4"
TITLE = "カノン進行で全部そろうしかけ"

def seg(k, still=False):
    s = SEGS[k]; os.environ.update(s["env"]); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import importlib
    import trendkit as T
    from PIL import Image, ImageDraw
    M = importlib.import_module(s["mod"])
    _tf = T.to_frame; T.to_frame = lambda buf, draw, grain=0: _tf(buf, lambda d: None, grain=grain)   # 元の文字を書かない
    FPS = T.FPS; NF = M.NF; DUR = NF / FPS; sh = s.get("shift", 0)
    # 背景：暗い木の色の無地（遊び場のふちをなじませる）
    bgc = np.array([30, 21, 15], np.float32)
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32); vig = 1 - .45 * np.clip(np.hypot((xx - 640) / OW, (yy - 540) / OH) * 1.5, 0, 1) ** 1.6
    BG = (bgc[None, None, :] * vig[..., None])
    S = 1080; X0 = 100
    fm = np.ones((S, S), np.float32); e = 90
    r = np.minimum(np.arange(S), np.arange(S)[::-1]).astype(np.float32); w1 = np.clip(r / e, 0, 1); fm = np.minimum(w1[None, :], w1[:, None]); fm = (fm * fm * (3 - 2 * fm))[..., None]
    fN, fNs, fS, fM, fB, fC, fCs = T.fnt(150), T.fnt(44), T.fnt(26, False), T.fnt(68), T.fnt(30, False), T.fnt(170), T.fnt(36)
    def compose(fi_out):
        t = fi_out / OFPS; src = int(round(((t + sh) % DUR) * FPS)) % NF
        fr = M.make_frame(src); y0 = s["y0"]; sq = fr[y0:y0 + S, :S].astype(np.float32)
        img = BG.copy(); reg = img[:, X0:X0 + S]; reg[:] = reg * (1 - fm) + sq * fm
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); xL = 1240; MW = 620
        def wrap(txt, font):
            out = []
            for para in txt.split("\n"):
                cur = ""
                for ch in para:
                    if d.textlength(cur + ch, font=font) > MW: out.append(cur); cur = ch
                    else: cur += ch
                out.append(cur)
            return out
        nb = f"{k + 1:02d}"; d.text((xL - 6, 70), nb, font=fN, fill=(255, 214, 128))
        wn = d.textlength(nb, font=fN); d.text((xL + wn + 10, 70 + 150 - 62), f"/ {len(SEGS)}", font=fNs, fill=(150, 132, 108))
        d.text((xL, 250), TITLE, font=fS, fill=(150, 132, 108))
        y = 320
        for ln in wrap(s["main"], fM): d.text((xL, y), ln, font=fM, fill=(255, 238, 205)); y += 88
        y += 18
        for ln in wrap(s["sub"], fB): d.text((xL, y), ln, font=fB, fill=(190, 178, 160)); y += 46
        left = s["align"] - t; yb = 960
        if left > .05:
            n = str(math.ceil(left)); d.text((xL, yb), "あと", font=fCs, fill=(190, 178, 160), anchor="ls")
            x = xL + d.textlength("あと", font=fCs) + 12; d.text((x, yb + 8), n, font=fC, fill=(255, 214, 128), anchor="ls")
            x += d.textlength(n, font=fC) + 12; d.text((x, yb), "秒でそろう", font=fCs, fill=(190, 178, 160), anchor="ls")
        else: d.text((xL, yb), "全部そろった", font=T.fnt(84), fill=(255, 226, 150), anchor="ls")
        return np.asarray(im)
    os.makedirs(BD, exist_ok=True)
    if still:
        from PIL import Image
        for tt in (1.0, s["align"] - 6, s["align"] + .2): Image.fromarray(compose(int(tt * OFPS))).save(f"{BD}/still_{k:02d}_{int(tt)}.jpg", quality=85)
        return
    nout = int(DUR * OFPS); wav = f"{BD}/seg{k:02d}.wav"
    if s["mod"] in ("chordtri", "chordpath", "chordtilt"):
        import chordtri as TR; TR.audio(wav)
    elif s["mod"] == "chordspring":
        import chordorbit as O; O.audio(wav)
    else: M.audio(wav)
    if sh:                                                             # 絵と同じだけ音もずらす
        w = wave.open(wav); c = w.getnchannels(); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, c); w.close()
        x = np.roll(x, -int(sh * sr), axis=0); w = wave.open(wav, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(sr); w.writeframes(x.tobytes()); w.close()
    out = f"{BD}/seg{k:02d}.mp4"; tmp = out + ".tmp.mp4"; fo = .5
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(OFPS), "-i", "-", "-i", wav,
                          "-vf", f"fade=t=in:st=0:d=0.4,fade=t=out:st={nout / OFPS - fo}:d={fo}", "-af", f"afade=t=in:st=0:d=0.15,afade=t=out:st={nout / OFPS - fo}:d={fo},apad",
                          "-t", f"{nout / OFPS}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", tmp], stdin=subprocess.PIPE)
    for k2 in range(nout): p.stdin.write(compose(k2).tobytes())
    p.stdin.close(); p.wait(); os.replace(tmp, out); print(out)

def all_():
    for k in range(len(SEGS)):
        if not os.path.exists(f"{BD}/seg{k:02d}.mp4"): subprocess.run([sys.executable, __file__, "seg", str(k)], check=True)
    with open(f"{BD}/list.txt", "w") as f:
        for k in range(len(SEGS)): f.write(f"file 'seg{k:02d}.mp4'\n")
    tmp = OUT + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list.txt", "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", tmp], check=True)
    os.replace(tmp, OUT); print(OUT)

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "seg": seg(int(sys.argv[2]))
    elif cmd == "still": seg(int(sys.argv[2]), still=True)
    else: all_()
