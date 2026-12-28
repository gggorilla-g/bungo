# pond.py — 蓮の池のかえるの輪唱（かえるの歌）。葉29枚を3つの輪に、かえる4匹が2小節おきに同じ葉をふむ。最後は池に飛びこむ。つなげない（黒く落として終わる）
#   12/28 持ち主「水に浮かぶはすのはっぱみたいにしますか。あり得ない精度のモデリングで」「カエルはもっと青々」「モデリングはこんなもんでよくて、最後カエルが飛び込むと可愛い」
#   絵は nazo/pond/pond.frag（光の計算つきの描画：葉・水玉・かえる・水面の映りと波紋）を画面なしのブラウザで描き、文字と黒落ちをここで重ねる
#   葉の大きさ＝音の長さ、葉の色の明るさ＝音の高さ。跳ぶ高さは音の長さの2乗（同じ重力）。音は葉をふんだ瞬間だけ
#   12/29 持ち主「ちゃんと頭からやった方がいいしはすも動いた方がいい。もっと明快にしていい」→ 1匹めから始める・葉が浮いてゆれ、ふまれると沈んで押される・絵を明るく
#   python3 tools/pond.py part 始 終 出力.mp4 ｜ audio 出力.wav ｜ info ｜ finish 絵.mp4 音.wav 出力.mp4     （手分け：orch.yml scr=pond、絵だけ描かせて字は finish でのせる）
import os, sys, json, math, subprocess, tempfile, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, pond_scene as P
W, H, FPS = 1080, 1920, 60; T0, TEND, NFV = P.T0, P.TEND, P.NFV; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def overlay(img, fi):
    t = T0 + fi / FPS
    def draw(dr):
        T.fit_text(dr, (W / 2, 190), "同じ葉の道を", 64, 980, (255, 214, 128, 255)); T.fit_text(dr, (W / 2, 274), "かえる4匹が跳ぶと？", 64, 980, (246, 238, 226, 255))
        a = int(255 * min(1, max(0, (t - P.ENT[1] - .3) / .4)))
        dr.text((W / 2, 340), "WHAT IF FOUR FROGS HOP THE SAME PATH OF LEAVES?", font=T.fnt(24, False), fill=(190, 178, 160, 255), anchor="mm")      # 英語訳のあしらい（12/29 持ち主「英語訳のあしらいは入れとこうか」。訳は Claude）
        if a > 0: T.fit_text(dr, (W / 2, 1650), "遅れて跳ぶだけで輪唱になる", 50, 980, (255, 226, 150, a)); dr.text((W / 2, 1722), "JUST HOP IN LATE AND IT BECOMES A ROUND", font=T.fnt(24, False), fill=(190, 178, 160, a), anchor="mm")
    fr = T.to_frame(img.astype(np.float32) / 255, draw, grain=fi); k = 1 - min(1, max(0, (t - TEND - 1.1) / 1.3)) ** 1.5
    return fr if k >= 1 else (fr.astype(np.float32) * k).astype(np.uint8)
def part(a, b, out, aa=None):
    d = tempfile.mkdtemp(); json.dump([dict(P.scene(T0 + fi / FPS), n=fi) for fi in range(a, b)], open(d + "/s.json", "w")); env = dict(os.environ); env.setdefault("NODE_PATH", "/opt/npm-tools/node_modules")
    subprocess.run(["node", ROOT + "/nazo/pond/render.js", d + "/s.json", d + "/%d.png", str(W), str(H), str(aa or os.environ.get("AA") or "2")], check=True, env=env, stdout=subprocess.DEVNULL)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    raw = bool(os.environ.get("POND_RAW"))                # 手分けの機械には日本語の字形がないので、絵だけ描かせて字は finish で手元でのせる
    for fi in range(a, b): im = cv2.imread(f"{d}/{fi:05d}.png")[..., ::-1]; ff.stdin.write((np.ascontiguousarray(im) if raw else overlay(im, fi)).tobytes())
    ff.stdin.close(); ff.wait()
def audio(path):
    L = NFV / FPS; a = T.Audio(L + 4, mat="wood", max_same=8, window=.012)
    for b in range(4):
        for k in range(P.NK):
            tt = P.ENT[b] + P.TK[k] - T0
            if tt >= 0: a.note(tt, P.MID[k] + 12, vel=(.80 if P.DUR[k] >= P.Q else .68), pan=(.32, .44, .56, .68)[b], mat="wood")
    a.write(path + ".raw.wav", room=(.14, 1.1), under=None, target_rms=.13)
    w = wave.open(path + ".raw.wav"); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768
    n = int(L * T.SR); x = x[:n].copy()
    for td, b in P.DROPT:                                  # 裏拍の水玉が水に落ちる音（短く上がる音・小さめ）。耳では確かめていない
        i0 = int((td - T0) * T.SR); m = int(.07 * T.SR)
        if 0 <= i0 < n - m: tt = np.arange(m) / T.SR; s = np.sin(2 * np.pi * (1150 * tt + 0.5 * 9000 * tt * tt)) * np.exp(-tt / .016) * np.minimum(1, tt / .002) * .11; pn = (.32, .44, .56, .68)[b]; x[i0:i0 + m, 0] += s * (1 - pn); x[i0:i0 + m, -1] += s * pn
    f = int(.6 * T.SR); x[-f:] *= np.linspace(1, 0, f)[:, None]; x *= .85 / max(.85, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info": print(NFV, NFV / FPS, T0, TEND, P.TE)
    if c == "audio": audio(sys.argv[2])
    if c == "part": part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    if c == "finish":                                  # finish 絵だけの動画.mp4 音.wav 出力.mp4 — 字・粒・黒落ちをのせて音をつける
        rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", sys.argv[2], "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", sys.argv[3], "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", sys.argv[4]], stdin=subprocess.PIPE); fi = 0
        while True:
            b = rd.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            wr.stdin.write(overlay(np.frombuffer(b, np.uint8).reshape(H, W, 3), fi).tobytes()); fi += 1
        wr.stdin.close(); wr.wait(); print(fi)
    if c == "still":                                   # still 秒 出力.jpg [幅 高さ AA]
        d = tempfile.mkdtemp(); fi = round((float(sys.argv[2]) - T0) * FPS); json.dump(dict(P.scene(T0 + fi / FPS)), open(d + "/s.json", "w")); w, h, aa = (sys.argv[4:7] + ["540", "960", "1"])[:3] if len(sys.argv) > 4 else ("540", "960", "1")
        env = dict(os.environ); env.setdefault("NODE_PATH", "/opt/npm-tools/node_modules"); subprocess.run(["node", ROOT + "/nazo/pond/render.js", d + "/s.json", d + "/o.png", w, h, aa], check=True, env=env, stdout=subprocess.DEVNULL); cv2.imwrite(sys.argv[3], cv2.imread(d + "/o.png"))
