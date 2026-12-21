# zcomment3.py — 今週（12/15〜12/21）のコメントに、ずんだもんが落ち着いて返す。いつも一番乗りの @neko_mi62 さんへのお礼も入れる（いちこめのコメントは 12/8）（縦のショート 1080×1920・30コマ）
#   持ち主 12/21「今日あれだ今週のコメントの日だ」。トーンは 12/14 の zcomment2（しっとり・誠実・媚びない）と同じ
#   台本は Claude の案（Codex が使えないため）。ずんだもんの言葉は共通ルール（読点・体言止め・助詞止め・倒置・擬人化なし）で書く。コメントの文は原文のまま
#   12/21 持ち主「恣意的すぎない？スルーするところが」→ 否定的なコメントも外さずに入れる
#   名前を出すのは @neko_mi62 さんだけ（本人が紹介されたいと書いていた。12/21 持ち主了承）
#   12/15 の持ち越し：右のボタンが立ち絵の顔に重なる → 立ち絵を左へ寄せた
#   コメントは 12/15〜12/21 に妄想ヒーリングへ来た実際のもの（Studio で読んだ）。名前は出さず、文だけ出す
#   python3 tools/zcomment3.py stills ／ all → output/zcomment3_ja.mp4（立ち絵と声は CI の zcomment.yml で。tool=zcomment3.py）
import math, os, sys, wave
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "zcomment.py"), encoding="utf-8").read().split('if __name__ == "__main__":')[0]
Z = {"__name__": "zc", "__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "zcomment.py")}; exec(compile(_src, "tools/zcomment.py", "exec"), Z)
T, W, H, FPS, SR, BD = Z["T"], Z["W"], Z["H"], Z["FPS"], Z["SR"], Z["BD"]

SCRIPT = [
    ("clip", "orbit"),
    ("say", "今週のコメントに少しずつ返していくのだ。", "通常", False),
    ("cm", "音が見えて途中色々な形になったり、音色がきれいで見てて聞いてておもしろいです！", 0),
    ("say", "玉の数と回る速さだけで形が変わっていくのだ。きれいに見えたならうれしいのだ。", "通常", False),
    ("clip", "star"),
    ("cm", "途中星が重なってるのきれいだな", 0),
    ("say", "星の形の通り道では玉どうしの重なる瞬間がよく見えるのだ。", "通常", False),
    ("cm", "星は2.5角形だとされており、線と三角形の間に星が見える", 0),
    ("say", "星形五角形は5/2と書くので2.5という見方もできるのだ。おもしろい見方なのだ。", "通常", False),
    ("clip", "web"),
    ("cm", "15個のバージョンでリラックスしてたのに急にパチンコ屋バージョンになって横転", 0),
    ("say", "100個にしたら急ににぎやかになったのだ。びっくりさせてごめんなのだ。", "通常", False),
    ("clip", "canon"),
    ("cm", "何か定期的に「トン」って揃うの、聞いててイライラするな", 0),
    ("say", "そろう瞬間は音が重なって強くなるのだ。聞きやすい鳴らしかたも考えてみるのだ。", "通常", False),
    ("clip", "hex"),
    ("cm", "真ん中が埋まらないところに西洋音楽の強いトライトーン忌避の思想を感じた", 0),
    ("say", "長三和音にはトライトーンが入っていないので真ん中を通る線が出てこないのかもしれないのだ。", "通常", False),
    ("clip", "canon"),
    ("cm", "いちこめ！前とは違って、神秘的な海の奥見たいな綺麗な音がする！", 0),
    ("say", "いつも一番乗りで書いてくれてありがとうなのだ。これからもよろしくなのだ。", "通常", False),
    ("clip", "orbit"),
    ("cm", "気が付いたら6分弱観てた。", 0),
    ("say", "長く見たい人のために7分の詰め合わせも作ったのだ。", "通常", False),
    ("clear",),
    ("say", "これからも見ていて落ち着く動画を作っていくのだ。", "通常", False),
]
READ = {"今週": "こんしゅう", "5/2": "ごぶんのに", "2.5": "にてんご", "100個": "ひゃっこ", "7分": "ななふん", "長三和音": "ちょうさんわおん", "星形五角形": "ほしがたごかっけい", "通り道": "とおりみち"}
BR = {"今週のコメントに少しずつ返していくのだ。": "今週のコメントに\n少しずつ返していくのだ。",
      "玉の数と回る速さだけで形が変わっていくのだ。きれいに見えたならうれしいのだ。": "玉の数と回る速さだけで\n形が変わっていくのだ。\nきれいに見えたならうれしいのだ。",
      "星の形の通り道では玉どうしの重なる瞬間がよく見えるのだ。": "星の形の通り道では\n玉どうしの重なる瞬間が\nよく見えるのだ。",
      "星形五角形は5/2と書くので2.5という見方もできるのだ。おもしろい見方なのだ。": "星形五角形は5/2と書くので\n2.5という見方もできるのだ。\nおもしろい見方なのだ。",
      "100個にしたら急ににぎやかになったのだ。びっくりさせてごめんなのだ。": "100個にしたら\n急ににぎやかになったのだ。\nびっくりさせてごめんなのだ。",
      "長三和音にはトライトーンが入っていないので真ん中を通る線が出てこないのかもしれないのだ。": "長三和音にはトライトーンが\n入っていないので真ん中を通る線が\n出てこないのかもしれないのだ。",
      "そろう瞬間は音が重なって強くなるのだ。聞きやすい鳴らしかたも考えてみるのだ。": "そろう瞬間は音が重なって\n強くなるのだ。聞きやすい\n鳴らしかたも考えてみるのだ。",
      "いつも一番乗りで書いてくれてありがとうなのだ。これからもよろしくなのだ。": "いつも一番乗りで\n書いてくれてありがとうなのだ。\nこれからもよろしくなのだ。",
      "長く見たい人のために7分の詰め合わせも作ったのだ。": "長く見たい人のために\n7分の詰め合わせも作ったのだ。",
      "これからも見ていて落ち着く動画を作っていくのだ。": "これからも見ていて落ち着く\n動画を作っていくのだ。"}
Z.update(SCRIPT=SCRIPT, READ=READ, VO={}, FAST={}, BR=BR, SPEED=1.02, PITCH=0.0, INTON=1.0, STYLE=3)
# 名前を出すコメント（12/21 持ち主「ファンみたいな人いるから取り上げてあげようか」「だしていいか」。本人が「コメント紹介して貰えるように認知されるように頑張る」と書いていた。ほかのコメントは名前を出さない）
NAMES = {"いちこめ！前とは違って": "@neko_mi62 さんのコメント（12/8）"}
_wrap0 = Z["wrap"]
def _wrap(s_, f, maxw):                                              # コメントの改行はそのまま残す（原文どおり。空行は1行にまとめる）
    out = []
    for para in [p_ for p_ in s_.split("\n") if p_]: out += _wrap0(para, f, maxw)
    return out
Z["wrap"] = _wrap
_card0 = Z["card_layer"]
def _card(card, t):
    im = _card0(card, t); nm = next((v for k, v in NAMES.items() if card["text"].startswith(k)), None)
    if nm:
        d = ImageDraw.Draw(im); d.rectangle((36, 24, 600, 68), fill=(250, 246, 236, 255)); d.text((40, 30), nm, font=Z["fnt"](30), fill=(110, 150, 90, 255))
    return im
Z["card_layer"] = _card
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
    hz = 720; sp = Z["zunda"]("通常", mouth, blink, hz); Z["put"](buf, sp, int(W - 760), int(H - hz + 40))   # 立ち絵は動かさない（口と目だけ）。12/21 右のボタンと顔が重ならないよう左へ
    out = T.to_frame(buf, None, grain=fi)
    pil = Image.fromarray(out).convert("RGBA"); d = ImageDraw.Draw(pil)
    card = cur["card"]
    if card:                                                        # カードはふわっと出る（行きすぎない）
        cl = Z["card_layer"](card, t); u = min(1.0, max(0.0, (t - card["t0"]) / .5)); u = u * u * (3 - 2 * u)
        cl.putalpha(cl.getchannel("A").point(lambda v: int(v * u))); pil.alpha_composite(cl, (int(W / 2 - cl.width / 2), int(470 + 18 * (1 - u))))
    if say: telop(d, it[1])
    d.text((W / 2, 140), "今週（12/15〜12/21）のコメント", font=Z["fnt"](40), fill=(214, 232, 200, 255), anchor="mm")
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
        sh.save(f"{BD}/s3_sheet.jpg", quality=85); print(f"{BD}/s3_sheet.jpg"); sys.exit()
    os.makedirs("output", exist_ok=True); out = "output/zcomment3_ja.mp4"; audio(TL, DUR, V, f"{BD}/a3.wav")
    T.encode(NF, lambda i: make_frame(i, S), f"{BD}/a3.wav", out); print(out)
