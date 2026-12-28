# zcomment4.py — 今週（12/22〜12/28）のコメントに、ずんだもんが落ち着いて返す（縦のショート 1080×1920・30コマ）
#   持ち主 12/28「月曜なのでコメントリアクション動画つくらないと」。トーンと作りは zcomment3 と同じ。名前は出さない
#   台本は Claude の案（Codex が使えないため）。ずんだもんの言葉は共通ルール（読点・体言止め・助詞止め・倒置・擬人化なし）。コメントの文は原文のまま（絵文字は Studio から文字として取れないので入っていない）
#   否定的なコメントも外さずに入れる（バックの音がズレてる／ループしてれば完璧だった）。12/21 の持ち越し「どういう仕組みなんだろう？」を入れた
#   12/28 持ち主「1コメ民はんのうしてあげるの」→ 名前なしで1枠（感想も書いてくれた1件を代表に。原文の途中の絵文字は取れないので入っていない）
#   12/28 持ち主「投稿頻度高すぎはいらないかな。なぜならAIなので」→ その1件を外した
#   12/28 持ち主「良いお年を入れようか最後に」→ 最後に年末のあいさつを1行（助詞止めをさけて「よいお年を迎えてほしいのだ」）
#   コメントは 12/22〜12/28 に妄想ヒーリングへ来た実際のもの（Studio で読んだ）
#   python3 tools/zcomment4.py all → output/zcomment4_ja.mp4（立ち絵と声は CI の zcomment.yml で。tool=zcomment4.py）
import math, os, sys, wave
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "zcomment.py"), encoding="utf-8").read().split('if __name__ == "__main__":')[0]
Z = {"__name__": "zc", "__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "zcomment.py")}; exec(compile(_src, "tools/zcomment.py", "exec"), Z)
T, W, H, FPS, SR, BD = Z["T"], Z["W"], Z["H"], Z["FPS"], Z["SR"], Z["BD"]

SCRIPT = [
    ("clip", "bowl"),
    ("say", "今週のコメントに少しずつ返していくのだ。", "通常", False),
    ("cm", "何か…似たのが…脳裏に…カノn…うっ…頭が……だがこれも美しい…！！", 0),
    ("say", "前の動画と同じ曲なのだ。今回は和音ではなく旋律をそのまま鳴らしているのだ。", "通常", False),
    ("clip", "canon"),
    ("cm", "ボールが跳ねる高さはどんな条件で決まっているのだ？", 0),
    ("say", "18秒の間にはねる回数で決まるのだ。左は12回で右は21回なのだ。回数が少ないボールほど高くはねるのだ。", "通常", False),
    ("clip", "break"),
    ("cm", "1番左かと思ったけど最後は同じで終わるんだ…どういう仕組みなんだろう？すごいな", 0),
    ("say", "左の玉は12枚で右の玉は21枚を割るのだ。枚数が多い玉ほど速く割るので18秒で同時に着くのだ。", "通常", False),
    ("clip", "orgel"),
    ("cm", "毎回全部の玉が揃った瞬間の音と、バックの音がズレてるのが気になる", 0),
    ("say", "教えてくれてありがとうなのだ。裏の音は作り方を見直すのだ。新しい動画では裏の音を入れていないのだ。", "通常", False),
    ("clip", "orbit"),
    ("cm", "いっつも思う、\nループしてれば完璧だった\n今でも十分面白いけどね", 0),
    ("say", "最近の動画は終わりから始まりへつながるように作っているのだ。", "通常", False),
    ("cm", "玉のカランコロン無しの、カノンだけを6時間くらいの睡眠導入動画あったらいいなあ", 0),
    ("say", "6時間の動画はまだないのだ。玉の音を入れない長い動画も考えてみるのだ。", "通常", False),
    ("clip", "canon"),
    ("cm", "カノン以外でやってみて", 0),
    ("say", "ほかの曲でも試してみるのだ。", "通常", False),
    ("clip", "orbit"),
    ("cm", "1コメ！2次元なのに立体になったり星や三角形、丸や四角形、ひし形なんかも見えてとても面白いですね！最後のそろう瞬間　反響もループしてて気持ちいいです！", 0),
    ("say", "今週も一番乗りのコメントがたくさん来たのだ。早く見に来てくれてありがとうなのだ。", "通常", False),
    ("clear",),
    ("say", "これからも見ていて落ち着く動画を作っていくのだ。", "通常", False),
    ("say", "今年も見てくれてありがとうなのだ。よいお年を迎えてほしいのだ。", "通常", False),
]
READ = {"今週": "こんしゅう", "今年": "ことし", "お年": "おとし", "迎えて": "むかえて", "一番乗り": "いちばんのり", "早く": "はやく", "来た": "きた", "見に来て": "みにきて", "18秒": "じゅうはちびょう", "12回": "じゅうにかい", "21回": "にじゅういっかい", "12枚": "じゅうにまい", "21枚": "にじゅういちまい", "6時間": "ろくじかん", "年末年始": "ねんまつねんし",
        "旋律": "せんりつ", "和音": "わおん", "玉": "たま", "裏の音": "うらのおと", "の間に": "のあいだに", "回数": "かいすう", "枚数": "まいすう", "左": "ひだり", "右": "みぎ", "同時": "どうじ", "割る": "わる", "速く": "はやく",
        "前の動画": "まえのどうが", "作り方": "つくりかた", "見直す": "みなおす", "終わり": "おわり", "始まり": "はじまり", "着く": "つく", "高く": "たかく", "少ない": "すくない", "多い": "おおい", "曲": "きょく", "長い": "ながい", "最近": "さいきん"}
BR = {"今週のコメントに少しずつ返していくのだ。": "今週のコメントに\n少しずつ返していくのだ。",
      "前の動画と同じ曲なのだ。今回は和音ではなく旋律をそのまま鳴らしているのだ。": "前の動画と同じ曲なのだ。\n今回は和音ではなく旋律を\nそのまま鳴らしているのだ。",
      "18秒の間にはねる回数で決まるのだ。左は12回で右は21回なのだ。回数が少ないボールほど高くはねるのだ。": "18秒の間にはねる回数で決まるのだ。\n左は12回で右は21回なのだ。\n回数が少ないボールほど高くはねるのだ。",
      "左の玉は12枚で右の玉は21枚を割るのだ。枚数が多い玉ほど速く割るので18秒で同時に着くのだ。": "左の玉は12枚で右の玉は21枚を割るのだ。\n枚数が多い玉ほど速く割るので\n18秒で同時に着くのだ。",
      "教えてくれてありがとうなのだ。裏の音は作り方を見直すのだ。新しい動画では裏の音を入れていないのだ。": "教えてくれてありがとうなのだ。\n裏の音は作り方を見直すのだ。\n新しい動画では裏の音を入れていないのだ。",
      "最近の動画は終わりから始まりへつながるように作っているのだ。": "最近の動画は\n終わりから始まりへつながるように\n作っているのだ。",
      "6時間の動画はまだないのだ。玉の音を入れない長い動画も考えてみるのだ。": "6時間の動画はまだないのだ。\n玉の音を入れない長い動画も\n考えてみるのだ。",
      "今週も一番乗りのコメントがたくさん来たのだ。早く見に来てくれてありがとうなのだ。": "今週も一番乗りのコメントが\nたくさん来たのだ。\n早く見に来てくれてありがとうなのだ。",
      "今年も見てくれてありがとうなのだ。よいお年を迎えてほしいのだ。": "今年も見てくれてありがとうなのだ。\nよいお年を迎えてほしいのだ。",
      "これからも見ていて落ち着く動画を作っていくのだ。": "これからも見ていて落ち着く\n動画を作っていくのだ。"}
Z.update(SCRIPT=SCRIPT, READ=READ, VO={}, FAST={}, BR=BR, SPEED=1.02, PITCH=0.0, INTON=1.0, STYLE=3)
# 名前を出すコメント（12/21 持ち主「ファンみたいな人いるから取り上げてあげようか」「だしていいか」。本人が「コメント紹介して貰えるように認知されるように頑張る」と書いていた。ほかのコメントは名前を出さない）
NAMES = {}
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
    d.text((W / 2, 140), "今週（12/22〜12/28）のコメント", font=Z["fnt"](40), fill=(214, 232, 200, 255), anchor="mm")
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
    p = f"{BD}/bgm4.wav"; mix.write(p, dur=DUR + .5)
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
        sh.save(f"{BD}/s4_sheet.jpg", quality=85); print(f"{BD}/s4_sheet.jpg"); sys.exit()
    os.makedirs("output", exist_ok=True); out = "output/zcomment4_ja.mp4"; audio(TL, DUR, V, f"{BD}/a4.wav")
    T.encode(NF, lambda i: make_frame(i, S), f"{BD}/a4.wav", out); print(out)
