# onjikken_talk.py — 音楽実験室「回る玉だけでカノンを描く」（onjikken_long に、ずんだもんと四国めたんの掛け合いを足した長尺。504秒・ループ）
#   持ち主 12/23「いやずんだもんとめたんだして」。台本の注意（docs/long/ongaku_jikken_01_daihon.txt）：会話は短く、鑑賞の時間を残す。めたんは整理、ずんだもんは好奇心
#   画面の組みは最後まで動かさない（12/3「デカくなる時に画面がフラッシュしてストレス」）。字幕は共通ルール（読点・倒置・体言止め・助詞止め・擬人化なし）
#   立ち絵（坂本アヒル氏の素材）は GitHub の制作の場でだけ開ける。無い所では光る玉
#   python3 tools/onjikken_talk.py [info|stills|audio|all]
import glob, hashlib, io, math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d as gf
from scipy.signal import resample_poly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import onjikken_long as L
W, H, FPS, SR, DUR, NF = L.W, L.H, L.FPS, L.SR, L.DUR, L.NF; BD = "build_onjikken_talk"; os.makedirs(BD, exist_ok=True)
SPK = {"z": (3, (150, 226, 140)), "m": (2, (246, 150, 196))}; SPEED = 1.08
READ = {"1周": "いっしゅう", "2つめ": "ふたつめ", "3つめ": "みっつめ", "2倍": "ニバイ", "逆って": "ギャクって", "ひとつぶん": "ひとつブン", "何の曲": "ナンノ曲", "3倍": "さんばい", "3分の1": "さんぶんのいち", "4つ": "よっつ", "奇数番": "キスウバン", "1か所": "イッカショ", "上": "うえ", "1段": "いちだん", "丸い": "まるい", "平ら": "たいら", " ": "、"}
S_ = [(1.6, "z", "めたん ちょっとこれを見てほしいのだ", "指差し"), (5, "m", "玉がひとつ回っているわね"), (8, "z", "1周するたびに音が鳴るのだ"),
 (14, "z", "この玉の上に次の玉を乗せるのだ", "指差し"), (18.5, "m", "2つめは少し速く回るのね"), (22, "z", "2倍の速さで大きさは半分なのだ"), (27, "m", "じゃあ3つめは3倍の速さで大きさは3分の1かしら"), (32.5, "z", "その通りなのだ"),
 (62, "m", "右の線がだんだんとがってきたわ"), (66, "z", "線が高くなるほど音も大きくなるのだ", "指差し"),
 (98.6, "m", "全部まっすぐに並んだわ", "驚き"), (102.4, "z", "丸い動きしか使っていないのだ"),
 (112.5, "z", "次は乗せる玉を変えてみるのだ"), (131, "m", "今度は花の形になったわ", "驚き"), (155, "z", "使っている玉は4つだけなのだ", "指差し"),
 (170.5, "z", "今度は奇数番の玉だけを乗せるのだ"), (207, "m", "丸い動きから四角い波ができたわ", "驚き"), (211.5, "z", "音も鳴るときと静かなときに分かれるのだ"),
 (267.5, "m", "今度はどの玉も同じ大きさなのね"), (272, "z", "ばらばらに回って1か所だけで全部そろうのだ", "指差し"), (303, "m", "静かなぶんだけ大きく聞こえるわ"),
 (327, "z", "最後は逆をやってみるのだ"), (330.6, "m", "逆ってどういうことかしら"), (334, "z", "先に曲を決めて玉の大きさをあとから決めるのだ", "指差し"), (339.6, "m", "曲から玉の動きを作るのね"), (350, "z", "カノンのメロディーを玉だけで描くのだ"),
 (400, "m", "線が階段みたいになってきたわ"), (404, "z", "1段が音ひとつぶんなのだ", "指差し"),
 (482.5, "m", "回る動きが音楽になったわね"), (486.2, "z", "音楽も回る動きになったのだ"), (490, "m", "次は何の曲で試すのかしら"), (493.6, "z", "聴きたい曲をコメントで教えてほしいのだ")]
def voices():
    from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
    A = "vv_assets"; syn = Synthesizer(Onnxruntime.load_once(filename=sorted(glob.glob(f"{A}/**/libvoicevox_onnxruntime.so.*", recursive=True))[0]), OpenJtalk(f"{A}/open_jtalk_dic_utf_8-1.11")); out = []; t = 0
    with VoiceModelFile.open(f"{A}/0.vvm") as m: syn.load_voice_model(m)
    for it in S_:
        r = it[2]
        for a, b in sorted(READ.items(), key=lambda kv: -len(kv[0])): r = r.replace(a, b)
        sid = SPK[it[1]][0]; q = syn.create_audio_query(r, sid); q.speed_scale = SPEED; q.pre_phoneme_length = .05; q.post_phoneme_length = .12; w = wave.open(io.BytesIO(syn.synthesis(q, sid)))
        x = resample_poly(np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768, SR, w.getframerate()).astype(np.float32); x *= .125 / (np.sqrt((x ** 2).mean()) + 1e-9); a = max(it[0], t + .35); t = a + len(x) / SR; out.append((a, t, it[1], it[2], it[3] if len(it) > 3 else "通常", x)); print(f"{a:6.1f}-{t:6.1f} {'' if a == it[0] else 'ずれ ' + str(round(a - it[0], 2))} {it[2]} ／ {q.kana}", flush=True)
    return out
def audio(V, path):
    if not os.path.exists("build_onjikken_long/a.wav.f32"): os.makedirs("build_onjikken_long", exist_ok=True); L.audio("build_onjikken_long/a.wav")
    y = np.fromfile("build_onjikken_long/a.wav.f32", np.float32).reshape(-1, 2).copy(); n = len(y); h10 = SR // 100
    sl = np.sqrt(gf(np.add.reduceat((y ** 2).mean(1), np.arange(0, n, h10))[:int(DUR * 100)] / h10, 500, mode="wrap")); up = (sl.max() / sl) ** .55; up = gf(up, 200, mode="wrap")   # 12秒ごとの盛り上がりは残し、楽章ごとの音量の差だけ縮める（前半が聞こえないほど小さくなるため）
    y *= np.interp(np.arange(n) / SR, np.arange(len(up)) / 100, up).astype(np.float32)[:, None] * .80; tk = np.zeros(int(DUR * 100))
    for a, b, *_ in V: tk[max(0, int((a - .25) * 100)):int((b + .3) * 100)] = 1
    lv = gf(np.sqrt(np.add.reduceat((y ** 2).mean(1), np.arange(0, n, SR // 100))[:len(tk)] / (SR // 100)), 40, mode="wrap"); need = np.minimum(1, .040 / (lv + 1e-6)); g = 1 + gf(tk, 22, mode="wrap") * (gf(need, 30, mode="wrap") - 1)   # 話のあいだは、声より約11dB下まで曲を下げる
    y *= np.interp(np.arange(n) / SR, np.arange(len(tk)) / 100, g).astype(np.float32)[:, None]
    for a, b, w, _, _, x in V: i = int(a * SR); p = .46 if w == "z" else .54; y[i:i + len(x), 0] += x * math.cos(p * math.pi / 2) * 1.35; y[i:i + len(x), 1] += x * math.sin(p * math.pi / 2) * 1.35
    y = np.where(np.abs(y) > .6, np.sign(y) * (.6 + .24 * np.tanh((np.abs(y) - .6) / .24)), y); y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True)

# ---------- 絵 ----------
K_ = .83; SW, SH = int(W * K_) // 2 * 2, int(H * K_) // 2 * 2; X0, Y0 = (W - SW) // 2, 0; FULL = None; SMALL = None; CH = 356; CDIR = {"z": "assets/enc/parts", "m": "assets/enc/parts_metan"}; _c = {}; _t = {}
_mx = np.clip(np.minimum(np.arange(SW), np.arange(SW)[::-1]) / 90, 0, 1) ** 1.2; _my = np.clip(np.arange(SH)[::-1] / 40, 0, 1); MASK = cv2.merge([(255 * _my[:, None] * _mx[None]).astype(np.uint8)] * 3)
def chara(who, face, mouth, blink):
    k = (who, face, mouth, int(blink))
    if k not in _c:
        d = CDIR[who]; p = next((q for q in (f"{d}/{face}_{mouth}_{k[3]}.png", f"{d}/{face}_{mouth}_0.png", f"{d}/通常_{mouth}_{k[3]}.png", f"{d}/通常_{mouth}_0.png", f"{d}/通常_0_0.png") if os.path.exists(q)), None)
        if p is None: _c[k] = None
        else:
            im = Image.open(p).convert("RGBA"); im = im.crop((0, 0, im.width, int(im.height * .56))) if who == "m" else im; a = np.asarray(im.resize((int(im.width * CH / im.height), CH), Image.LANCZOS)); al = a[..., 3:].astype(np.uint16); _c[k] = ((a[..., :3] * al // 255).astype(np.uint8), 255 - al)
    return _c[k]
def paste(im, sp, x, y):
    c, ia = sp; h, w = c.shape[:2]; xa, xb, yb = max(0, x), min(W, x + w), min(H, y + h); r = im[y:yb, xa:xb]; s = (slice(0, yb - y), slice(xa - x, xb - x)); r[:] = cv2.add((r * ia[s] // 255).astype(np.uint8), c[s].copy())
def caption(s, col, a):
    """せりふ（いつも同じ場所。白に近い字と、ふちの影）"""
    if s not in _t:
        f = ImageFont.truetype("bigface/fonts/ZenMaruGothic-Bold.ttf", 54); w = int(f.getlength(s)) + 40; m = Image.new("RGBA", (w, 100), (0, 0, 0, 0)); d = ImageDraw.Draw(m); d.text((20, 50), s, font=f, fill=tuple(int(v * .3 + 178) for v in col) + (255,), anchor="lm", stroke_width=5, stroke_fill=(18, 16, 22, 255)); q = np.asarray(m).astype(np.float32); _t[s] = (q[..., :3] * q[..., 3:] / 255, q[..., 3:])
    c, al = _t[s]; return (c * a).astype(np.uint8), (255 - al * a).astype(np.uint16)
def frame(fi, V, E):
    global FULL, SMALL
    b = L.frame(fi); t = fi / FPS
    if FULL is None: FULL = L.BG; SMALL = L.BG
    d = cv2.resize(cv2.subtract(b, cv2.convertScaleAbs(SMALL, alpha=L.frame.al)), (SW, SH), interpolation=cv2.INTER_AREA); im = cv2.convertScaleAbs(FULL, alpha=L.frame.al); r = im[Y0:Y0 + SH, X0:X0 + SW]; r[:] = cv2.add(r, cv2.multiply(d, MASK, scale=1 / 255))
    now = next((k for k, v in enumerate(V) if v[0] - .1 <= t < v[1] + .35), None)
    for who, cx in (("z", 158), ("m", W - 158)):
        on = now is not None and V[now][2] == who; e = 0.0
        if on: q = int((t - V[now][0]) * FPS); e = float(E[now][q]) if 0 <= q < len(E[now]) else 0.0
        sp = chara(who, V[now][4] if on else "通常", 2 if e > .5 else 1 if e > .16 else 0, (t + (1.7 if who == "m" else 0)) % 4.2 < .13)
        if sp is None: cv2.circle(im, (cx, 940), int(46 + 14 * e), SPK[who][1], -1, cv2.LINE_AA)
        else: paste(im, sp, cx - sp[0].shape[1] // 2, H - CH + 14 - int(5 * e))
    if now is not None: v = V[now]; a = float(np.clip((t - v[0] + .1) / .15, 0, 1) * np.clip((v[1] + .35 - t) / .2, 0, 1)); c = caption(v[3], SPK[v[2]][1], a); paste(im, c, W // 2 - c[0].shape[1] // 2, 952)
    return im
def envs(V): h = SR // FPS; return [np.clip(gf(np.array([np.sqrt((v[5][k:k + h] ** 2).mean()) for k in range(0, len(v[5]), h)]), 1.2) / .19, 0, 1) for v in V]
def part(q, n, V, E):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-g", "600", "-pix_fmt", "yuv420p", f"{BD}/v{q}.mp4"], stdin=subprocess.PIPE); cv2.setNumThreads(1)
    for fi in range(NF * q // n, NF * (q + 1) // n): ff.stdin.write(frame(fi, V, E).tobytes())
    ff.stdin.close(); ff.wait()
if __name__ == "__main__":
    cmd = sys.argv[1]; V = voices(); E = envs(V)
    if cmd == "stills":
        import time
        for n, t in enumerate((2.5, 67, 97, 132, 208, 288, 405, 470, 495)): Image.fromarray(frame(int(t * FPS), V, E)).save(f"{BD}/s{n}.jpg", quality=90)
        z = time.time(); [frame(27000 + q, V, E) for q in range(40)]; print("ms", (time.time() - z) * 25); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%d.jpg", "-vf", "scale=720:-1,tile=3x3:padding=6", "-frames:v", "1", f"{BD}/m.jpg"])
    if cmd in ("audio", "all"): audio(V, f"{BD}/a.wav"); print("音", flush=True)
    if cmd == "all":
        import multiprocessing as mp
        n = os.cpu_count(); ps = [mp.Process(target=part, args=(q, n, V, E)) for q in range(n)]; [p.start() for p in ps]; [p.join() for p in ps]; open(f"{BD}/l.txt", "w").write("".join(f"file 'v{q}.mp4'\n" for q in range(n)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{BD}/l.txt", "-i", f"{BD}/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", "output/onjikken_talk.mp4"], check=True); print("書き出し")
