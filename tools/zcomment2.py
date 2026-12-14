# zcomment2.py — 今週（12/8〜12/14）のコメントに、ずんだもんが落ち着いて返す（縦のショート 1080×1920・30コマ）。最後に登録者1000人のお礼
#   持ち主 12/14「今週のコメントコーナーをしっとりとした癒しっぽいトーンで作って。前みたいにウケ狙いみたいな感じゃない感じで誠実な感じでついでに1000人感謝」
#     台本は Claude の案（Codex が使えないため）。「あんまり媚びなくていい」「そっけなくもならないように」で直した版に「ほい」
#   zcomment.py（12/7 のハイテンション版）の部品（立ち絵・カード・字幕・声）を使い、次を変えた：
#     声はふつうの速さ・抑揚ひかえめ／アップ・集中線・はねる動きなし／カードはふわっと出る（行きすぎない）／ポンの音のかわりに小さな鈴／BGM は自作の静かなカノン（ムード２は使わない）
#   コメントは 12/8〜12/14 に妄想科学へ来た実際のもの（Studio で読んだ）。名前は出さず、文だけ出す
#   python3 tools/zcomment2.py stills ／ all → output/zcomment2_ja.mp4（立ち絵と声は CI の zcomment.yml で。tool=zcomment2.py）
import math, os, sys, wave
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "zcomment.py"), encoding="utf-8").read().split('if __name__ == "__main__":')[0]
Z = {"__name__": "zc", "__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "zcomment.py")}; exec(compile(_src, "tools/zcomment.py", "exec"), Z)
T, W, H, FPS, SR, BD = Z["T"], Z["W"], Z["H"], Z["FPS"], Z["SR"], Z["BD"]

SCRIPT = [
    ("clip", "canon"),
    ("say", "今週のコメントに、少しずつ返していくのだ。", "通常", False),
    ("cm", "揃う瞬間回りが良すぎていつの間にかループしてる…", 0),
    ("say", "そろう瞬間が気持ちいいように、18秒で全部そろう数にしてあるのだ。", "通常", False),
    ("cm", "もっと長いバージョン見たいｗ", 0),
    ("say", "1時間の版を作ったのだ。作業のおともにどうぞなのだ。", "通常", False),
    ("clip", "hex"),
    ("cm", "最初きらきら星みたいになってた", 0),
    ("say", "言われてみると、出だしがよく似ているのだ。いい耳なのだ。", "通常", False),
    ("clip", "canon"),
    ("cm", "なんでループするようにしないんだ...", 0),
    ("say", "その声もあって、最近は終わりと始まりがつながるように作っているのだ。", "通常", False),
    ("clip", "fib"),
    ("cm", "全動画見ました。YouTube Playablesとの親和性が高いと思いますので、動画閲覧→ゲームプレイまで持っていけるとイノベーターになると思います。", 0),
    ("say", "全部見てくれてありがとうなのだ。ゲームにする案、じっくり考えてみるのだ。", "通常", False),
    ("clip", "canon"),
    ("clear",),
    ("say", "それから、登録してくれた人が1000人をこえたのだ。ありがとうなのだ。", "通常", False),
    ("say", "これからも、見ていて落ち着く動画を作っていくのだ。", "通常", False),
]
READ = {"1000人": "せんにん", "18秒": "じゅうはちびょう", "1時間": "いちじかん", "今週": "こんしゅう", "版": "ばん", "出だし": "でだし", "耳": "みみ"}
BR = {"そろう瞬間が気持ちいいように、18秒で全部そろう数にしてあるのだ。": "そろう瞬間が気持ちいいように、\n18秒で全部そろう数にしてあるのだ。",
      "1時間の版を作ったのだ。作業のおともにどうぞなのだ。": "1時間の版を作ったのだ。\n作業のおともにどうぞなのだ。",
      "言われてみると、出だしがよく似ているのだ。いい耳なのだ。": "言われてみると、出だしが\nよく似ているのだ。いい耳なのだ。",
      "その声もあって、最近は終わりと始まりがつながるように作っているのだ。": "その声もあって、最近は終わりと始まりが\nつながるように作っているのだ。",
      "全部見てくれてありがとうなのだ。ゲームにする案、じっくり考えてみるのだ。": "全部見てくれてありがとうなのだ。\nゲームにする案、じっくり考えてみるのだ。",
      "それから、登録してくれた人が1000人をこえたのだ。ありがとうなのだ。": "それから、登録してくれた人が\n1000人をこえたのだ。ありがとうなのだ。",
      "これからも、見ていて落ち着く動画を作っていくのだ。": "これからも、見ていて落ち着く\n動画を作っていくのだ。",
      "今週のコメントに、少しずつ返していくのだ。": "今週のコメントに、\n少しずつ返していくのだ。"}
Z.update(SCRIPT=SCRIPT, READ=READ, VO={}, FAST={}, BR=BR, SPEED=1.02, PITCH=0.0, INTON=1.0, STYLE=3)
Z.update(CM_SEC=1.6, RP_SEC=1.0, GAP=.55)                          # 間を長めに
TAIL = 2.6                                                          # 最後の行のあと、絵と音だけ残す

def telop(d, s, y0=300):
    lines = BR.get(s, s).split("\n"); size = 62; fnt = Z["fnt"]
    while size > 36 and max(fnt(size).getlength(l) for l in lines) > 940: size -= 2
    f = fnt(size); lh = int(size * 1.3); y = y0 - (len(lines) - 1) * lh / 2
    for l in lines: d.text((W / 2, y), l, font=f, fill=(250, 248, 240, 255), anchor="mm", stroke_width=6, stroke_fill=(30, 44, 28, 255)); y += lh

def make_frame(fi, S):
    V, TL, DUR, env = S; t = fi / FPS; buf = Z["BG"].copy()
    cur = next((x for x in TL if x["t0"] <= t < x["t1"]), TL[-1]); it = cur["it"]; say = it[0] == "say"
    if cur["clip"]:                                                 # まん中の動画（枠は細く、つや消し）
        im = Z["clip_img"](cur["clip"], fi); h = im.shape[0]; CW, CY = Z["CW"], Z["CY"]; y0 = int(CY - h / 2); x0 = (W - CW) // 2
        Z["cv2"].rectangle(buf, (x0 - 4, y0 - 4), (x0 + CW + 4, y0 + h + 4), (.46, .58, .40), -1, Z["cv2"].LINE_AA)
        ya, yb = max(0, y0), min(H, y0 + h); buf[ya:yb, x0:x0 + CW] = im[ya - y0:yb - y0] * .92
    ln = it[1] if say else None; mouth, blink = 0, 0
    if ln:
        e = env[ln]; k = int((t - cur["t0"]) * FPS); a = e[k] if 0 <= k < len(e) else 0; mouth = 2 if a > .55 else (1 if a > .18 else 0)
    if (fi // 7) % 31 == 0: blink = 1
    hz = 720; sp = Z["zunda"]("通常", mouth, blink, hz); Z["put"](buf, sp, int(W - 620), int(H - hz + 40))   # 立ち絵は動かさない（口と目だけ）
    out = T.to_frame(buf, None, grain=fi)
    pil = Image.fromarray(out).convert("RGBA"); d = ImageDraw.Draw(pil)
    card = cur["card"]
    if card:                                                        # カードはふわっと出る（行きすぎない）
        cl = Z["card_layer"](card, t); u = min(1.0, max(0.0, (t - card["t0"]) / .5)); u = u * u * (3 - 2 * u)
        cl.putalpha(cl.getchannel("A").point(lambda v: int(v * u))); pil.alpha_composite(cl, (int(W / 2 - cl.width / 2), int(470 + 18 * (1 - u))))
    if say: telop(d, it[1])
    d.text((W / 2, 140), "今週（12/8〜12/14）のコメント", font=Z["fnt"](40), fill=(214, 232, 200, 255), anchor="mm")
    if say and "1000人" in it[1] or (TL.index(cur) == len(TL) - 1):  # 登録者1000人（行の間も、最後まで残す）
        a = min(1.0, (t - next(x["t0"] for x in TL if x["it"][0] == "say" and "1000人" in x["it"][1])) / .8)
        d.text((W / 2, 560), "登録者 1000人", font=Z["fnt"](88), fill=(255, 232, 170, int(255 * a)), anchor="mm", stroke_width=6, stroke_fill=(40, 52, 30, int(255 * a)))
    return np.asarray(pil.convert("RGB"))

def bell(sr=SR):
    import pleasant as P
    return (P.tone(84, "celesta", .35).astype(np.float32) * .5)
def music(DUR):
    """自作の静かなカノン（フェルトのピアノで和音をゆっくり分散）"""
    import pleasant as P, kalimba as K
    mix = P.Mix(DUR + 1); CL = 3.2
    for j in range(int(DUR / CL) + 1):
        tn = K.canon_tones(j % 8, 55, 79)
        for q, m in enumerate(tn[:4]): mix.add(j * CL + q * CL / 4, m, "felt", vel=.32, pan=.35 + .1 * q)
    p = f"{BD}/bgm2.wav"; mix.write(p, dur=DUR + .5)
    with wave.open(p) as w: x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; ch = w.getnchannels()
    return x.reshape(-1, ch) if ch == 2 else np.repeat(x[:, None], 2, 1)
def audio(TL, DUR, V, path):
    n = int((DUR + .5) * SR); y = np.zeros((n, 2), np.float32); B = bell()
    def add(x, t, g=1.0): i = int(t * SR); j = min(n, i + len(x)); y[i:j] += (x[:j - i] * g)[:, None]
    for x in TL:
        it = x["it"]
        if it[0] == "say": add(V[it[1]], x["t0"])
        elif it[0] == "cm": add(B, x["t0"], .5)
    m = music(DUR); k = min(len(m), n); fade = np.minimum(1, np.minimum(np.arange(k) / (.6 * SR), (k - np.arange(k)) / (1.5 * SR)))[:, None]
    y[:k] += m[:k] * fade * (.12 / (np.sqrt((m ** 2).mean()) + 1e-9)) * .35    # 声（.12 RMS）の 0.35 倍くらい
    y *= .9 / max(1e-6, np.abs(y).max())
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    S = Z["build"](); V, TL, DUR, env = S; TL[-1]["t1"] += TAIL; DUR += TAIL; S = (V, TL, DUR, env); NF = int(DUR * FPS)
    print("長さ", round(DUR, 1), "秒")
    if cmd == "stills":
        at = [x["t0"] + min(.8, (x["t1"] - x["t0"]) * .7) for x in TL]
        ims = [Image.fromarray(make_frame(int(a * FPS), S)).resize((270, 480)) for a in at]
        sh = Image.new("RGB", (270 * len(ims), 480))
        for k, im in enumerate(ims): sh.paste(im, (k * 270, 0))
        sh.save(f"{BD}/s2_sheet.jpg", quality=85); print(f"{BD}/s2_sheet.jpg"); sys.exit()
    os.makedirs("output", exist_ok=True); out = "output/zcomment2_ja.mp4"; audio(TL, DUR, V, f"{BD}/a2.wav")
    T.encode(NF, lambda i: make_frame(i, S), f"{BD}/a2.wav", out); print(out)
