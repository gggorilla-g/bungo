# chordemo2.py — 長尺「なぜ、たった3つの音で人間の感情は変わるのか？」CHAPTER 02〜10（冒頭は chordemo1.py。持ち主 12/24「素晴らしい」）
#   区間の表 TAB（台本の開始秒 → 場面・音）1つから、音と絵の時刻を同時に決める。区間の長さは声の実測＋和音だけを聞かせる時間
#   場面：A＝柱と球（柱の高さ＝音の高さ）／B＝波と図（平面）／C＝コードの台を球がはねて渡る／K＝鍵盤／P＝球をならべる
#   動きの終わり＝音の出だし。和音が鳴る間は声を出さない。BGM は入れない
#   python3 tools/chordemo2.py info|dur|stills [秒…]|audio|range 始め 終わり 出力
import os, sys, math, subprocess, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_a = sys.argv; sys.argv = ["x", "i"]
import numpy as np, cv2
from PIL import Image
import chordemo_script as CS
DJ = "tools/chordemo_d.json"
if _a[1:2] == ["dur"]: json.dump({str(c["a"]): len(CS.say(c["line"], c["who"])[0]) / 48000 for c in CS.cells() if c["who"]}, open(DJ, "w")); print("声の長さを保存"); sys.exit()
DUR_ = json.load(open(DJ)); _say = CS.say
if not os.path.isdir("vv_assets"): CS.say = lambda l, w, **k: (np.zeros(int(48000 * next(DUR_[str(c["a"])] for c in CS.cells() if c["line"] == l)), np.float32), "")
import chordemo1 as Q
sys.argv = _a
W, H, FPS, SR = Q.W, Q.H, Q.FPS, Q.SR; ss, lp, hx = Q.ss, Q.lp, Q.hx; BD = Q.BD; WHT, DARK, CHA, CRE, YEL, PUR = Q.WHT, Q.DARK, Q.CHA, Q.CRE, Q.YEL, Q.PUR
NC = dict(zip(range(12), map(hx, "ef8a5b f29a6a 5fa9d6 7d78d6 f3c04a a9b85f c65f9a 4fae9f e0707a 57b98a 6d6bc4 e58fb0".split())))
BLU, NIG, SKY, DUSK, GRN, ROSE, WHI = hx("4d6fa8"), hx("33304f"), hx("bcd9e6"), hx("d99a78"), hx("a9c7ae"), hx("8d6f9e"), hx("f1eee7")
N = {n: i for i, n in enumerate("C Db D Eb E F Gb G Ab A Bb B".split())}
def ch(s):
    m = re.match(r"([A-G]b?)(maj7|m7|7|m|dim|aug|sus4|sus2)?$", s); return [60 + N[m[1]] + k for k in {None: (0, 4, 7), "m": (0, 3, 7), "dim": (0, 3, 6), "aug": (0, 4, 8), "sus4": (0, 5, 7), "sus2": (0, 2, 7), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "7": (0, 4, 7, 10)}[m[2]]]
def voi(s):
    """進行用の置き方：C4〜B4 におさめ、低い根音を足す"""
    p = sorted({60 + (x - 60) % 12 for x in ch(s)}); return [48 + (ch(s)[0] - 60) % 12 - (12 if (ch(s)[0] - 60) % 12 > 7 else 0)] + p
# ---------- 区間の表 ----------
# w 場面, n 柱に乗せる音, bg 背景, fx 演出, o 順番（v＝声が先／m＝音が先）, s 音 [(ずれ, 種類, 音の並び, 強さ, 長さ)], d 音だけを聞かせる秒, tel 画面の文字
C3 = lambda x, L=2.6, g=.30: [(0, "felt", x, g, L)]
def arp(x, st=.22, k="felt", g=.28, L=2.0): return [(i * st, k, [m], g, L) for i, m in enumerate(x)]
def seq(cs, st=.95, L=None, last=2.4): return [(i * st, "felt", voi(c) if isinstance(c, str) else c, .24, (L or st + .25) if i < len(cs) - 1 else last) for i, c in enumerate(cs)]
def mel(ms, st, k="mar", g=.30, t0=0.0): return [(t0 + i * st, k, [m], g, 1.2) for i, m in enumerate(ms)]
CANON = "C G Am Em F C F G".split(); POP = "C G Am F".split(); ROY = "F G Em Am".split(); JAZ = [[50, 60, 65, 69, 72], [43, 59, 65, 69, 71], [48, 59, 64, 67, 71]]
M1 = [67, 72, 71, 74, 72, 76, 69, 72]; M2 = [76, 74, 74, 67, 72, 69, 77, 76]; ML = [64, 67, 69, 67, 64]
def bed(c3, st=.42): return [(0, "felt", voi(c3[0]), .20, 2 * st + .3), (2 * st, "felt", voi(c3[1]), .20, 2 * st + .3), (4 * st, "felt", voi(c3[2]), .20, 2.4)] + mel(ML, st)
TAB = {
 30: dict(w="B", fx="osc", s=[(0, "sine", [69], .16, 1.6)], d=1.5), 35: dict(w="B", fx="ruler", s=[(i * .25, "mar", [72], .12, .3) for i in range(9)], d=2.1), 40: dict(w="B", fx="sweep", s=[(0, "gliss", [48, 84], .15, 1.9)], d=1.9, tel=[]),
 45: dict(w="B", fx="a4", s=[(0, "sine", [69], .18, 1.7)], d=1.6), 50: dict(w="B", fx="oct", s=[(0, "sine", [69], .17, .8), (.85, "sine", [81], .13, 1.0)], d=1.8), 55: dict(w="B", fx="align", s=[(0, "sine", [69], .13, 1.6), (0, "sine", [81], .09, 1.6)], d=1.6, o="m"),
 60: dict(w="B", fx="ratio", s=[(0, "felt", [60, 72], .28, .9), (.9, "felt", [60, 67], .28, .9), (1.8, "felt", [60, 65], .28, 1.6)], d=2.9, tel=[]), 65: dict(w="K", fx="run", s=arp([60, 64, 67, 72, 76, 72, 67, 64, 60], .17, "mar"), d=1.7, tel=["MATHEMATICS", "× MUSIC"], bg=CRE),
 70: dict(w="A", n=[60], bg=WHI, s=C3([60]), d=1.4), 75: dict(w="A", n=[60], bg=WHI, fx="ripple", s=[(1.85, "felt", [60], .30, 3.0)], tel=[]), 80: dict(w="A", n=[60, 64], bg=WHI, s=C3([60, 64]), d=1.7), 85: dict(w="A", n=[60, 64], bg=lp(WHI, YEL, .25), fx="ripple", s=C3([60, 64]), o="m", d=1.5, tel=[]),
 90: dict(w="A", n=[60, 64, 67], bg=lp(WHI, YEL, .5), s=C3([60, 64, 67]), d=1.9), 95: dict(w="A", n=[60, 64, 67], bg=YEL, s=arp([60, 64, 67, 72, 67, 64], .2) + [(1.3, "felt", [60, 64, 67], .28, 2.4)], d=2.6), 100: dict(w="B", fx="sum3", s=arp([60, 64, 67], .45, L=.9) + [(1.5, "felt", [60, 64, 67], .3, 2.2)], d=2.9),
 105: dict(w="A", n=[60, 64, 67], bg=CRE, fx="labels", s=arp([60, 64, 67], .3, "mar"), d=1.1, tel=["TRIAD", "三和音"]), 110: dict(w="A", n=[60, 64, 67], bg=CRE, fx="labels", s=arp([67, 72], .22, "mar"), d=.7, tel=[]), 115: dict(w="A", n=[60, 64, 67], bg=CHA, fx="third", s=C3([64]), d=1.6),
 120: dict(w="K", fx="count4", bg=CRE, s=mel([60, 61, 62, 63, 64], .3, "mar"), d=1.6, tel=["4 SEMITONES", "半音4つ"]), 125: dict(w="K", fx="count3", bg=CRE, s=mel([64, 65, 66, 67], .3, "mar") + [(1.35, "felt", [60, 64, 67], .3, 2.2)], d=2.9), 130: dict(w="A", tel=["MAJOR", "0・4・7"], n=[60, 64, 67], bg=YEL, fx="dist", s=C3([60, 64, 67]), d=1.7, o="m"),
 135: dict(w="A", n=[60, 63, 67], bg=PUR, s=[(-.6, "gliss", [64, 63], .15, .6), (0, "felt", [60, 63, 67], .3, 2.6)], d=2.0, tel=[]), 140: dict(w="A", tel=["MINOR", "0・3・7"], n=[60, 63, 67], bg=PUR, fx="dist rain", s=C3([60, 63, 67]), d=1.7, o="m"), 145: dict(w="A", pair=1, bg=CRE, fx="dist", s=[(k * 1.0, "felt", [60, 63 if k % 2 else 64, 67], .3, 1.3) for k in range(4)], d=4.0, tel=["MAJOR 4 + 3　MINOR 3 + 4"]),
 150: dict(w="B", fx="swap", s=[(0, "felt", [60, 64, 67], .28, 1.1), (1.1, "felt", [60, 63, 67], .28, 1.8)], d=2.5, tel=[]), 155: dict(w="A", n=[60, 64, 67], bg=DUSK, s=[(0, "felt", [48, 60, 64, 67], .2, 3.6)], d=2.3, tel=[]), 160: dict(w="B", fx="words", s=[(0, "felt", [60, 64, 67], .28, .9), (.9, "mar", [60, 64, 67], .24, .9), (1.8, "soft", [60, 64, 67], .16, 1.5)], d=3.0, tel=[]), 165: dict(w="P", fx="palette", bg=CRE, s=arp([72, 76, 79, 84], .16, "mar", .16), d=1.2),
 170: dict(w="P", fx="ring", bg=CHA, s=arp([60, 64, 67, 71, 74], .14, "mar", .2), d=1.2), 175: dict(w="A", n=ch("C"), bg=YEL, fx="open", s=C3(ch("C")), d=2.0), 180: dict(w="A", n=ch("Cm"), bg=BLU, s=C3(ch("Cm")), d=2.0), 185: dict(w="A", n=ch("Cdim"), bg=NIG, fx="wobble", s=C3(ch("Cdim")), d=2.0), 190: dict(w="A", n=ch("Cdim"), bg=NIG, fx="wobble", s=[(2.1, "felt", ch("Cdim"), .20, 2.8)], tel=[]),
 195: dict(w="A", n=ch("Caug"), bg=GRN, fx="float", s=C3(ch("Caug")), d=2.0), 200: dict(w="A", n=ch("Caug"), bg=GRN, fx="float", s=arp(ch("Caug") + [72, 68, 64], .24), d=2.0, tel=[]), 205: dict(w="A", n=ch("Csus4"), bg=ROSE, s=C3(ch("Csus4")), d=2.0), 210: dict(w="A", n=ch("Csus4"), bg=ROSE, fx="hang", s=C3(ch("Csus4"), 3.2), d=1.8, o="m", tel=[]),
 215: dict(w="A", tel=["sus4", "→ Major"], n=ch("C"), bg=YEL, s=C3(ch("C"), 3), d=2.0, pre="Csus4"), 220: dict(w="A", n=ch("Csus2"), bg=SKY, s=C3(ch("Csus2")), d=2.0), 225: dict(w="A", n=ch("Csus2"), bg=SKY, fx="open", s=C3(ch("Csus2"), 3), d=1.7, o="m", tel=[]),
 230: dict(w="A", tel=["3 NOTES", "→ 4 NOTES"], n=ch("C"), bg=CRE, fx="slot", s=C3(ch("C")), d=1.7), 235: dict(w="A", n=ch("Cmaj7"), bg=ROSE, s=C3(ch("Cmaj7")), d=2.1), 240: dict(w="A", n=ch("Cmaj7"), bg=hx("6b5380"), s=arp([48, 60, 64, 67, 71, 76, 71, 67], .2), d=2.2, tel=[]), 245: dict(w="K", fx="seventh", bg=CRE, s=[(0, "felt", [60], .3, .7), (.6, "felt", [71], .3, .8), (1.3, "felt", ch("Cmaj7"), .27, 2.2)], d=2.8),
 250: dict(w="A", n=ch("Cm7"), bg=BLU, s=C3(ch("Cm7")), d=2.1), 255: dict(w="A", n=ch("Cm7"), bg=BLU, fx="sway", s=C3(ch("Cm7"), 3), d=1.7, o="m", tel=[]), 260: dict(w="A", n=ch("C7"), bg=DUSK, s=C3(ch("C7")), d=2.1), 265: dict(w="A", n=ch("C7"), bg=DUSK, fx="tension", s=C3([64, 70]), d=1.8),
 270: dict(w="A", n=[60, 65, 69], bg=GRN, s=[(-1.1, "felt", ch("C7"), .28, 1.2), (0, "felt", [53, 60, 65, 69], .28, 3)], d=2.4, lead=1.1), 275: dict(w="A", n=[60, 65, 69], bg=GRN, fx="open", s=[(2.6, "felt", [60, 65, 69], .20, 2.3)], tel=[]), 280: dict(w="B", fx="spring", s=[(0, "felt", ch("C7"), .28, 1.3), (1.2, "felt", [53, 60, 65, 69], .28, 2.6)], d=3.0), 285: dict(w="B", fx="expect", s=mel([67, 69, 71], .4, "felt"), d=1.6, tel=[]),
 290: dict(w="C", b=["C", "F", "G", "C"], bg=CRE, s=mel([72, 72, 72, 72], .3, "mar", .14), d=1.2), 295: dict(w="C", b=["C", "F", "G", "C"], bg=CRE, hop=[0, 1, 2, 3], st=.95, s=seq(["C", "F", "G", "C"]), d=4.6), 300: dict(w="C", b=["C", "F", "G", "C"], bg=lp(CRE, YEL, .4), s=C3(voi("C"), 3.2, .24), d=1.6),
 305: dict(w="C", b=["F", "C", "G"], bg=CRE, hop=[1], st=1, s=C3(voi("C"), 2.6, .24), d=1.6), 310: dict(w="C", b=["F", "C", "G"], bg=GRN, hop=[1, 0], st=.9, s=seq(["C", "F"], .9), d=2.4), 315: dict(w="C", b=["F", "C", "G"], bg=DUSK, hop=[2], st=1, s=C3(voi("G7"), 2.6, .24), d=1.8), 320: dict(w="C", b=["F", "C", "G"], bg=DUSK, fx="hover", s=C3(voi("G7"), 4.6, .24), d=1.4, o="m", tel=[]),
 325: dict(w="C", b=["F", "C", "G"], bg=YEL, hop=[1], st=1, s=C3(voi("C") + [72], 4.4, .27), d=4.4, bloom=1), 330: dict(w="C", b=["C", "F", "G7"], lay="ring", bg=CRE, hop=[0, 1, 2, 0], st=.8, s=seq(["C", "F", "G7", "C"], .8), d=3.9, o="m", tel=[]), 335: dict(w="C", b=CANON, lay="row", bg=CHA, s=arp([60, 62, 64, 67, 72], .12, "mar", .2), d=1.0),
 340: dict(w="C", b=CANON, lay="stair", bg=CHA, s=[], d=0), 345: dict(w="C", b=CANON, lay="stair", bg=CHA, hop=[0, 1, 2, 3], st=1.2, s=seq(CANON[:4], 1.2, last=1.4), d=4.8, m0=0), 350: dict(w="C", b=CANON, lay="stair", bg=CHA, hop=[4, 5, 6, 7], st=1.2, s=seq(CANON[4:], 1.2, last=1.4), d=4.8, m0=0), 355: dict(w="C", b=CANON, lay="ring", bg=CHA, hop=[0, 1, 2, 3, 4, 5, 6, 7, 0], st=.6, s=seq(CANON + ["C"], .6), d=6.2, m0=0, tel=[]),
 360: dict(w="C", b=CANON, lay="ring", bg=lp(CHA, PUR, .35), fx="common", s=[(i * .7, "felt", x, .22, 1.0 if i < 3 else 2.4) for i, x in enumerate(([48, 60, 64, 67], [43, 59, 62, 67], [45, 60, 64, 69], [40, 59, 64, 67]))], d=3.8), 365: dict(w="C", b=POP, lay="row", bg=CRE, hop=[0, 1, 2, 3], st=.85, s=seq(POP, .85), d=4.2), 370: dict(w="C", b=POP, lay="row", bg=CRE, hop=[0, 1, 2, 3], st=.85, mel=(M1, .425), s=seq(POP, .85) + mel(M1, .425), d=4.0, o="m", tel=[]),
 375: dict(w="C", b=POP, lay="row", bg=lp(CRE, SKY, .5), hop=[0, 1, 2, 3], st=.85, mel=(M2, .425), s=seq(POP, .85) + mel(M2, .425), d=4.0), 380: dict(w="C", b=ROY, lay="row", bg=ROSE, hop=[0, 1, 2, 3], st=.85, s=seq(ROY, .85), d=4.2), 385: dict(w="C", b=ROY, lay="row", bg=ROSE, fx="mix", hop=[0, 1, 2, 3], st=.6, s=[(i * .6 + j * .14, "felt", [m], .2, 1.0) for i, c in enumerate(ROY) for j, m in enumerate(voi(c))], d=3.0, o="m", tel=[]),
 390: dict(w="C", b=["Dm7", "G7", "CM7"], lay="row", bg=NIG, hop=[0, 1, 2], st=1.1, s=[(i * 1.1, "felt", x, .21, 1.35 if i < 2 else 3) for i, x in enumerate(JAZ)], d=4.4), 395: dict(w="C", b=["Dm7", "G7", "CM7"], lay="row", bg=lp(NIG, DUSK, .3), s=[(0, "felt", JAZ[2], .2, 3.5)], d=1.6, o="m", tel=[]),
 400: dict(w="C", b=["", "", ""], lay="row", mel=(ML, 0), bg=CRE, s=arp([72, 79], .18, "mar", .2), d=.9), 405: dict(w="C", b=["", "", ""], lay="row", bg=CRE, mel=(ML, .42), s=mel(ML, .42), d=2.8, tel=[]), 410: dict(w="C", b=["", "", ""], lay="row", bg=CRE, mel=(ML, .42), s=mel(ML, .42), d=2.8), 415: dict(w="C", b=["C", "F", "C"], lay="row", bg=lp(CRE, YEL, .5), hop=[0, 1, 2], st=.84, mel=(ML, .42), s=bed(["C", "F", "C"]), d=3.6, tel=[]),
 420: dict(w="C", b=["C", "F", "C"], lay="row", bg=YEL, hop=[0, 1, 2], st=.84, mel=(ML, .42), s=bed(["C", "F", "C"]), d=3.2, o="m"), 425: dict(w="C", b=["Am", "Dm7", "Am"], lay="row", bg=lp(PUR, CRE, .3), hop=[0, 1, 2], st=.84, mel=(ML, .42), s=bed(["Am", "Dm7", "Am"]), d=3.6, tel=[]), 430: dict(w="C", b=["Am", "Dm7", "Am"], lay="row", bg=PUR, mel=(ML, 0), s=C3(voi("Am"), 3.0, .22), d=1.3, o="m"),
 435: dict(w="C", b=["CM7", "FM7", "CM7"], lay="row", bg=lp(DUSK, CRE, .3), hop=[0, 1, 2], st=.84, mel=(ML, .42), s=bed(["Cmaj7", "Fmaj7", "Cmaj7"]), d=3.6, tel=[]), 440: dict(w="C", b=["CM7", "FM7", "CM7"], lay="row", bg=DUSK, mel=(ML, 0), s=C3(voi("Cmaj7"), 3.0, .22), d=1.3, o="m"), 445: dict(w="B", fx="three", s=[(k * 1.9 + a, *r) for k, c3 in enumerate((["C", "F", "C"], ["Am", "Dm7", "Am"], ["Cmaj7", "Fmaj7", "Cmaj7"])) for a, *r in [(x[0], x[1], x[2], x[3], min(x[4], 1.1)) for x in bed(c3, .32)]], d=5.8),
 450: dict(w="B", fx="context", s=[(0, "felt", [64], .3, 3)], d=1.6), 455: dict(w="B", fx="vib", s=[(0, "sine", [60], .16, 1.8)], d=1.6), 460: dict(w="B", fx="harm", s=arp([60, 64, 67, 71], .4, L=1.4) + [(1.8, "felt", ch("Cmaj7"), .27, 2.6)], d=3.4), 465: dict(w="B", fx="formula", s=[(i * .42, "felt", voi(c), .15, .75) for i, c in enumerate(CANON)], d=3.6), 470: dict(w="P", fx="ringlit", bg=CHA, s=[(i * .4, "felt", ch(c), .22, .7) for i, c in enumerate("C Cm Cdim Caug Csus4 Csus2 Cmaj7 Cm7 C7".split())], d=3.9, tel=[]),
 475: dict(w="A", n=[60, 64, 67], bg=YEL, s=[(0, "felt", [48, 60, 64, 67], .3, 5)], d=4.2, tel=["WHAT IS YOUR", "FAVORITE CHORD？"])}
CELL = {c["a"]: c for c in CS.cells()}; LINEFIX = {}
# 「あの曲か」の場面（12/24 持ち主「何曲か入れれば」）：進行を鳴らしながら、使っている曲の名前を出す。鳴らすのは和音だけ（権利の残る旋律は使わない）。カノンの旋律だけは権利の切れた原曲から
def pump(cs, st): return [(i * st + j * st / 2, "felt", (voi(c) if isinstance(c, str) else c)[j:], .24 - .11 * j, st * .55 + .3) for i, c in enumerate(cs) for j in (0, 1)]
def song(b, hop, st, names, **k): n = len(hop) // len(names); return dict(w="C", b=b, hop=hop, st=st, songs=[(q * n * st, (q + 1) * n * st, *x) for q, x in enumerate(names)], **k)
TAB[356] = song(CANON, list(range(8)), .6, [("カノン", "パッヘルベル")], lay="ring", bg=CHA, m0=.85, d=5.65, s=seq(CANON, .6, last=.85) + [(i * .6, "mar", [m], g, 1.2) for l, g in (([76, 74, 72, 71, 69, 67, 69, 71], .34), ([72, 71, 69, 67, 65, 64, 65, 67], .20)) for i, m in enumerate(l)], tel=["CANON PROGRESSION"])
TAB[357] = song(CANON, list(range(8)) * 3, .5, [("マリーゴールド", "あいみょん"), ("愛をこめて花束を", "Superfly"), ("クリスマス・イブ", "山下達郎")], lay="ring", bg=CHA, m0=0, d=13.4, s=pump(CANON * 3, .5) + [(12.0, "felt", voi("C"), .24, 1.6)], tel=["カノン進行を使った曲"]); TAB[357]["hop"] = TAB[357]["hop"] + [0]
TAB[376] = song(POP, [0, 1, 2, 3] * 3, .8, [("Let It Be", "The Beatles"), ("With or Without You", "U2"), ("Someone Like You", "Adele")], lay="row", bg=lp(CRE, SKY, .5), m0=.85, d=10.75, s=pump(POP * 3, .8), tel=["同じ進行の曲"])
TAB[386] = song(ROY, [0, 1, 2, 3] * 3, .8, [("怪物", "YOASOBI"), ("HANABI", "Mr.Children"), ("Never Gonna Give You Up", "Rick Astley")], lay="row", bg=ROSE, m0=.85, d=10.75, s=pump(ROY * 3, .8), tel=["同じ進行の曲"])
TAB[391] = song(["Dm7", "G7", "CM7"], [0, 1, 2] * 2, 1.2, [("枯葉", "ジョゼフ・コズマ"), ("Sunday Morning", "Maroon 5")], lay="row", bg=NIG, m0=.85, d=8.45, s=pump(JAZ * 2, 1.2), tel=["同じ進行の曲"])
for a in (356, 357, 376, 386, 391): CELL[a] = dict(CELL[a // 5 * 5], a=a, who=None, line="", telop="")
T = 0.0; SEG = []; OFF = 0.0                                             # OFF＝あとから足した場面の長さ（カメラのゆれを足す前とそろえる）
for a in sorted(TAB):
    c, k = CELL[a], TAB[a]; dv = DUR_.get(str(a), 0); d = k.get("d", 0); lead = k.get("lead", 0)
    if not c["who"]: m0, v0, L = k.get("m0", .3), None, max(4.8 if "m0" in k else 5.0, d)
    elif "m0" in k: m0, v0, L = 0, .9, max(d, dv + 1.4)
    elif k.get("o") == "m" and d: m0, v0 = .65, .65 + d + .05; L = max(5.0, v0 + dv + .4)
    else: v0 = .2; m0 = .2 + dv + .35 + lead + (.35 if a == 135 else 0) if d else 0.0; L = max(5.0, (m0 + d if d else v0 + dv) + .35)
    if a == 340: L = max(2.6, .2 + dv + .5)
    tel = k["tel"] if "tel" in k else [x for l in c["telop"].split("\n") if l for x in l.split(" / ")]
    SEG.append(dict(off=OFF, a=a, t=T, L=L, m0=T + m0, v0=None if v0 is None else T + v0, dv=dv, mus=bool(d), tel=tel, **{q: v for q, v in k.items() if q not in ("tel", "m0")})); T += L; OFF += L if "songs" in k else 0
DUR = T; NF = int(round(DUR * FPS))
def seg(t): return max((i for i, s in enumerate(SEG) if s["t"] <= t), default=0)
# ---------- 3D の土台 ----------
def ren(cam, env, sph, box):
    c = Q.camv(cam); C = np.concatenate([*c, [Q.F0]]).astype(np.float32); s = np.array([[x, y, z, r, *col, e] for x, y, z, r, col, e in sph], np.float32).reshape(-1, 8); b = np.array([[*a, *q, *col, e] for a, q, col, e in box], np.float32).reshape(-1, 10); en = np.array([*env[0], *env[1], env[2], env[3]], np.float32); im = np.zeros((H, W, 3), np.uint8); p = lambda a: a.ctypes.data_as(Q.ctypes.POINTER(Q.ctypes.c_float))
    Q.LIB.render(im.ctypes.data_as(Q.ctypes.POINTER(Q.ctypes.c_uint8)), W, H, 0, H, p(C), p(s), len(s), p(b), len(b), p(en), Q.SS); return im, c
def envof(bg): lum = float(bg @ np.array([.3, .59, .11])); return (bg, bg * .84, .62, .42 + .06 * min(1, max(0, (lum - .32) / .05)))
def ink(bg): return DARK if float(bg @ np.array([.3, .59, .11])) > .52 else WHT
def pul(t, s, m=None, d=.6):
    """この区間で鳴った音による光り。m＝音の高さ（None なら全部）"""
    return min(1.3, sum(math.exp(-(t - s["m0"] - e[0]) / d) for e in s["s"] if t >= s["m0"] + e[0] and (m is None or any((x - m) % 12 == 0 for x in e[2]))))
def line(im, P, col, w=3, a=1.0):
    P = np.asarray(P, float); lay = im if a >= .99 else im.copy(); cv2.polylines(lay, [np.round(P * 16).astype(np.int32)], False, tuple(int(v * 255) for v in col), w, cv2.LINE_AA, 4)
    if a < .99: im[:] = cv2.addWeighted(im, 1 - a, lay, a, 0)
def dot(im, x, y, r, col): cv2.circle(im, (int(x * 16), int(y * 16)), int(r * 16), tuple(int(v * 255) for v in col), -1, cv2.LINE_AA, 4)
def ballz(im, x, y, r, col):
    """平面の場面の球（3D の球と同じ光の向き）"""
    r = int(r); n = 2 * r + 5; Y, X = np.mgrid[0:n, 0:n] - (n - 1) / 2; q = np.hypot(X, Y); a = np.clip(r - q + .5, 0, 1)[..., None]; z = np.sqrt(np.clip(1 - (q / r) ** 2, 0, 1)); l = np.clip((-.42 * X - .62 * Y) / r * .62 + z * .68, 0, 1); c = (np.asarray(col) * (.30 + .80 * l[..., None]) + (np.clip(l - .93, 0, 1) * 6)[..., None] * .35).clip(0, 1) * 255; x0, y0 = int(round(x - n / 2)), int(round(y - n / 2)); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + n), min(H, y0 + n)
    if xb > xa and yb > ya: R = im[ya:yb, xa:xb]; g = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0)); R[:] = (R * (1 - a[g]) + c[g] * a[g]).astype(np.uint8)
word = lambda im, s, x, y, sz, col, a=1, tr=2, dy=0: Q.words(im, s, x, y, sz, col, a, tr, jp=True, dy=dy)
# ---------- A：柱と球 ----------
U, R0 = .235, .44
def aslots(n): k = len(n); sp = {1: 0, 2: 1.75, 3: 1.75, 4: 1.45}[k]; return [(i - (k - 1) / 2) * sp for i in range(k)]
def move(s): return (s["m0"] - .55 - (s["a"] == 135) * .05, s["m0"]) if s["mus"] and s.get("o") != "m" else (s["t"], s["t"] + .6)
def A(t, i):
    s = SEG[i]; j = i - 1; a0, a1 = move(s); u = ss(a0, a1, t); prev = SEG[j] if j >= 0 and SEG[j]["w"] == "A" and "n" in SEG[j] else None; fx = s.get("fx", ""); sph, box = [], []; post = []
    if "pair" in s:
        bg = s["bg"]; g = [min(1, sum(math.exp(-(t - s["m0"] - e[0]) / .5) for k, e in enumerate(s["s"]) if k % 2 == q and t >= s["m0"] + e[0])) for q in (0, 1)]
        for q in (0, 1):
            for x, (n, xx) in enumerate(zip((60, 64 - q, 67), (-1.42, 0, 1.42))): hg = .3 + (n - 60) * U; X = (-2.75, 2.75)[q] + xx; box.append(((X - .5, -.5, 0), (X + .5, .5, hg), WHT, 0)); sph.append((X, 0, hg + .43, .43, lp(WHT, NC[n % 12], .86 if x == 1 else .4), .05 + .55 * g[q]))
        return ((0, -10.4, 3.5), (0, 0, 1.25)), envof(bg), sph, box, [("dist2", bg)], bg
    n1 = s["n"]; n0 = prev["n"] if prev else []
    if "pre" in s: n0 = ch(s["pre"])
    k = max(len(n0), len(n1)); x1 = aslots(n1); x0 = aslots(n0) if n0 else x1; bg = lp(prev["bg"], s["bg"], ss(a0 - .1, a1 + .35, t)) if prev else s["bg"]; F = lambda key: ((1 if key in fx else 0) * ss(a1 - .2, a1 + .8, t) if not (prev and key in prev.get("fx", "")) else (1 if key in fx else 1 - ss(a0, a1, t)))
    fl, wb, op = F("float"), F("wobble"), F("open"); third = F("third"); info = []
    for q in range(k):
        if q < len(n0) and q < len(n1): n, x, v = lp(n0[q], n1[q], u), lp(x0[q], x1[q], u), 1.0; c = lp(NC[n0[q] % 12], NC[n1[q] % 12], u); tgt = n1[q]
        elif q < len(n1): n, x, v = n1[q], x1[q], u; c = NC[n1[q] % 12]; tgt = n1[q]
        else: n, x, v = n0[q], x0[q], 1 - u; c = NC[n0[q] % 12]; tgt = n0[q]
        x *= 1 + .16 * op; hg = (.3 + (n - 60) * U) * min(1, v * 1.4) - .02; dz = 6.5 * (1 - ss(0, 1, v)) if q >= len(n0) else 0; e = pul(t, s, tgt)
        if q >= len(n1): dz = -3 * (1 - v)
        y = 0; z = hg + R0 + dz
        if wb: x += wb * .050 * math.sin(t * 9.3 + q * 2.1) * (1 + .4 * math.sin(t * 2.3)); z += wb * .018 * math.sin(t * 13 + q)
        if fl: an = t * .55 + 2 * math.pi * q / 3; z += fl * (.95 + .10 * math.sin(t * 1.7 + q * 2.1)); x = lp(x, 1.55 * math.cos(an), fl * .0) ; y = fl * .25 * math.sin(an)
        sw = ss(s["t"], s["t"] + .6, t); z += (sw if "sway" in fx else 1 - sw if prev and "sway" in prev.get("fx", "") else 0) * (.10 * math.sin(t * 2.0 - q * .9) + .10)
        if "hang" in fx and q == 1: z += .55 * ss(s["t"], s["t"] + .8, t) + .12 * math.sin(t * 2.4) * ss(s["t"] + .4, s["t"] + 1.2, t)
        if i > 0 and prev and "hang" in prev.get("fx", "") and q == 1: z += .55 * (1 - u) + .12 * math.sin(t * 2.4) * (1 - u)
        dim = third * (0 if q == 1 else 1); col = lp(lp(WHT, c, .84), bg * .9, .78 * dim)
        if v > .01: box.append(((x - .54, -.54, -.5), (x + .54, .54, hg), lp(WHT, bg, .10 + .72 * dim), 0)); sph.append((x, y, z, R0, col, (.06 + .5 * e) * (1 - dim)))
        info.append((x, z, hg, n, tgt, c))
    span = (max(n1) - 60) * U; sh = -1.0 if (s["tel"] or (prev and prev["tel"])) else -.55; el = t * .05; tz = 1.05 + .28 * max(0, span - 1.6) + .35 * fl; di = 8.6 + .9 * max(0, len(n1) - 3) + .8 * op; ox = .55 * math.sin(el * 2.1 + 1)
    tz0 = 1.05 + .28 * max(0, ((max(n0) if n0 else max(n1)) - 60) * U - 1.6); di0 = 8.6 + .9 * max(0, len(n0 or n1) - 3); cam = ((sh + ox, -lp(di0, di, u), 2.9), (sh, 0, lp(tz0, tz, u) + .15)); return cam, envof(bg), sph, box, [("A", info, s, bg, t)], bg
def Apost(im, c, info, s, bg, t):
    fx = s.get("fx", ""); a = ss(s["t"] + .3, s["t"] + 1.0, t); P = lambda x, y, z: [float(v[0]) for v in Q.project(c, np.array([[x, y, z]]))]; I = ink(bg)
    if "ripple" in fx or "third" in fx or (s["a"] in (70, 80)):
        for x, z, hg, n, tg, col in info:
            if "third" in fx and tg != 64: continue
            q = [e[0] + s["m0"] for e in s["s"] if t >= e[0] + s["m0"]] or ([s["t"]] if "ripple" in fx else []); px, py, sc = P(x, 0, z)
            for t0 in q[-1:]:
                for k in range(3):
                    w = (t - t0) * .55 - k * .22
                    if 0 < w < 1.4: th = np.linspace(0, 2 * math.pi, 90); R = sc * (R0 + 1.6 * w); line(im, np.stack([px + R * np.cos(th), py + R * np.sin(th)], -1), lp(col, bg, .25), 3, .55 * (1 - w / 1.4))
    if "labels" in fx:
        for (x, z, hg, n, tg, col), l in zip(info, ("ROOT", "3RD", "5TH")): px, py, sc = P(x, -.54, .1); word(im, l, px, py + 52, 40, I, a, 3)
    if "dist" in fx and len(info) == 3:
        for p, q in ((0, 1), (1, 2)):
            xa, za, *_r = info[p]; xb, zb = info[q][:2]; A_ = P(xa + .72, 0, za); B_ = P(xa + .72, 0, zb); d = int(round(info[q][4] - info[p][4])); X = A_[0]
            line(im, [[X, A_[1]], [X, B_[1]]], I, 4, a * .9); [line(im, [[X - 13, yy], [X + 13, yy]], I, 4, a * .9) for yy in (A_[1], B_[1])]; word(im, str(d), X - 42, (A_[1] + B_[1]) / 2, 62, I, a)
    if "rain" in fx:
        rg = np.random.default_rng(3); xx = rg.random(70) * W; sp = 110 + 140 * rg.random(70); yy = (rg.random(70) * H + (t - s["t"]) * sp) % (H + 60) - 30; [line(im, [[p, q], [p - 2, q + 16 + v * .06]], lp(WHT, bg, .35), 2, 1) for p, q, v in zip(xx, yy, sp)] if a > .05 else 0
    if "slot" in fx: px, py, sc = P(2.75, 0, .3 + 11 * U + R0); R = sc * R0; th = np.linspace(0, 2 * math.pi, 60); [line(im, np.stack([px + R * np.cos(th[k:k + 3]), py + R * np.sin(th[k:k + 3])], -1), I, 4, a) for k in range(0, 58, 5)]; word(im, "？", px, py, 74, I, a)
    if "tension" in fx:
        (xa, za), (xb, zb) = info[1][:2], info[3][:2]; A_, B_ = P(xa, -.3, za), P(xb, -.3, zb); k = np.linspace(0, 1, 160); am = 14 + 9 * pul(t, s, None, .8) * math.sin(t * 46); nx, ny = -(B_[1] - A_[1]), B_[0] - A_[0]; L = math.hypot(nx, ny); w = np.sin(k * math.pi * 26) * am * np.minimum(1, np.minimum(k, 1 - k) * 9); line(im, np.stack([A_[0] + (B_[0] - A_[0]) * k + nx / L * w, A_[1] + (B_[1] - A_[1]) * k + ny / L * w], -1), WHT, 4, a)
# ---------- C：コードの台 ----------
def bpos(s):
    b = s["b"]; n = len(b); lay = s.get("lay", "row"); o = []
    for i, c in enumerate(b):
        rt = N.get(re.match(r"[A-G]b?", c)[0], 0) if c else 0; h = .78 + .070 * rt
        if lay == "row": sp = 1.95 if n <= 4 else 1.38; o.append(((i - (n - 1) / 2) * sp, 0, h))
        else: an = math.pi / 2 + 2 * math.pi * i / n + (0 if n > 3 else math.pi); R = 3.35 if n > 4 else 2.1; o.append((R * math.cos(an) * (1.42 if n > 4 else 1.2), R * math.sin(an) * .95, h + (.20 * i if lay == "stair" else 0)))
    return o
def bcol(c):
    r = re.match(r"[A-G]b?", c); return NC[N[r[0]]] if r else hx("cfc8ba")
def hops(i):
    """この場面が続くあいだに球が着く（時刻, 台の番号, 区間）"""
    o = []; s = SEG[i]; j = i
    while j > 0 and SEG[j - 1]["w"] == "C" and SEG[j - 1]["b"] == s["b"] and SEG[j - 1].get("lay", "row") == s.get("lay", "row"): j -= 1
    while j < len(SEG) and SEG[j]["w"] == "C" and SEG[j]["b"] == s["b"] and SEG[j].get("lay", "row") == s.get("lay", "row"):
        q = SEG[j]; o += [(q["m0"] + k * q["st"], b) for k, b in enumerate(q.get("hop", []))]; j += 1
    return o
def C_(t, i):
    s = SEG[i]; prev = SEG[i - 1] if i and SEG[i - 1]["w"] == "C" else None; same = prev and s["a"] != 330 and len(prev["b"]) == len(s["b"]); u = ss(s["t"], s["t"] + .9, t); P1 = bpos(s); P0 = bpos(prev) if same else P1; bg = lp(prev["bg"], s["bg"], ss(s["t"], s["t"] + .8, t)) if prev else s["bg"]; sph, box, lab = [], [], []; hp = hops(i); fx = s.get("fx", ""); n = len(P1); hw = .72 if n <= 4 else .56
    act = None; last = [h for h in hp if h[0] <= t]; nxt = [h for h in hp if h[0] > t]
    if last: act = last[-1]
    pp = [tuple(lp(P0[k], P1[k], u)) for k in range(n)]
    for k, (x, y, h) in enumerate(pp):
        e = math.exp(-(t - act[0]) / .7) if act and act[1] == k else 0; grow = 1 if prev and same else ss(s["t"] + .05 * k, s["t"] + .05 * k + .6, t); hh = h * grow - (.05 * e); c0 = bcol(s["b"][k]); c1 = bcol(prev["b"][k]) if same else c0; cc = lp(c1, c0, u); on = 1 if s["b"][k] else 0; tint = (.26 + .36 * min(1, e * 1.4) if act and act[1] == k else .26) * on
        base = 0 if s.get("lay") != "stair" else 0; box.append(((x - hw, y - hw * .8, -.1), (x + hw, y + hw * .8, hh), lp(WHT, cc, .22 + tint), .04 * e)); lab.append((x, y - hw * .8, hh, s["b"][k], e, y))
    hop = .95 if n <= 4 else .75; bx = None
    if hp and "mel" not in s or (s.get("hop") and "mel" in s):
        if not last: t1, b1 = hp[0]; x, y, h = pp[b1]; z = h + .36 + .5 * 9 * max(0, t1 - t) ** 2; bx = (x, y, z) if t1 - t < 1.2 else None
        else:
            t0, b0 = last[-1]; x, y, h = pp[b0]; z = h + .36
            if nxt:
                t1, b1 = nxt[0]; T_ = min(.8, t1 - t0); q = (t - (t1 - T_)) / T_
                if q > 0: x1, y1, h1 = pp[b1]; x, y = lp(x, x1, q), lp(y, y1, q); z = lp(h, h1, q) + .36 + 4 * hop * T_ * q * (1 - q)
            bx = (x, y, z)
    if "hover" in fx: x, y, h = pp[2]; X, Y, H_ = pp[1]; g = ss(s["t"] + .3, s["t"] + 1.6, t); bx = (lp(x, X, g * .92), 0, lp(h, H_, g) + .36 + .95 * g + .05 * math.sin(t * 3) * g)
    if s["a"] == 325: q = ss(s["t"], s["m0"], t); X, Y, H_ = pp[1]; x, y, h = pp[2]; bx = (lp(x + (X - x) * .92, X, q), 0, H_ + .36 + .95 * (1 - q ** 2) if t < s["m0"] else H_ + .36)
    if bx: sph.append((*bx, .36, lp(WHT, bcol(s["b"][act[1]]) if act and s["b"][act[1]] else WHT, .55), .10 + .35 * (math.exp(-(t - act[0]) / .4) if act else 0)))
    if s.get("bloom") and t > s["m0"]:
        for k in range(12): an = 2 * math.pi * k / 12; g = ss(s["m0"], s["m0"] + 1.3, t); R = 3.3 * g; sph.append((R * math.cos(an) * 1.15, R * math.sin(an) * .75, .20, .20, lp(WHT, NC[(k * 7) % 12], .8), .15))
    if "mel" in s:
        ms, st = s["mel"]; m = len(ms); xs = [(k - (m - 1) / 2) * (6.2 / max(4, m - 1)) for k in range(m)]; zs = [2.62 + (v - 64) * .072 for v in ms]; g = 1 if prev and "mel" in prev and len(prev["mel"][0]) == m and prev["mel"][0] == ms else ss(s["t"] + .1, s["t"] + .8, t); it = [s["m0"] + k * st for k in range(m)] if st else []
        for k in range(m): e = math.exp(-(t - it[k]) / .35) if it and t >= it[k] else 0; sph.append((xs[k], .2, zs[k], (.15 + .07 * e) * g, lp(WHT, NC[ms[k] % 12], .75), .15 + .7 * e))
    ring = s.get("lay") in ("ring", "stair"); d = {3: 9.6, 4: 10.4}.get(n, 13.2) if not ring else (14.6 if n > 4 else 10.5); hz_ = 6.6 if ring and n > 4 else 3.9; pr = prev and prev.get("lay") in ("ring", "stair") and n > 4; q = u if prev else 1; hz0 = 6.6 if pr else 3.9; d0 = d if not prev else ({3: 9.6, 4: 10.4}.get(len(prev["b"]), 13.2) if not prev.get("lay") in ("ring", "stair") else (14.6 if len(prev["b"]) > 4 else 10.5)); tz = 1.75 if "mel" in s else .95; tz0 = tz if not prev else (1.75 if "mel" in prev else .95); cam = ((.35 * math.sin((t - s["off"]) * .16), -lp(d0, d, q), lp(hz0, hz_, q)), (0, 0, lp(tz0, tz, q) + (.35 if not ring else .1)))
    return cam, envof(bg), sph, box, [("C", lab, pp, s, bg, t)], bg
def Cpost(im, c, lab, pp, s, bg, t):
    a = ss(s["t"] + .35, s["t"] + .9, t) if s["a"] not in (300, 310, 315, 320, 325, 345, 350, 360, 370, 420, 430, 440) else 1
    i = next(k for k, v in enumerate(SEG) if v is s)
    if joined(i):                                                              # 同じ並びなら名前は出したまま。並びが変わるなら前の名前を消してから出す
        if SEG[i - 1]["b"] == s["b"]: a = 1
        elif t < s["t"] + .3: a = 1 - ss(s["t"], s["t"] + .3, t); lab = [(*q[:3], SEG[i - 1]["b"][k], *q[4:]) for k, q in enumerate(lab)]
        else: a = ss(s["t"] + .35, s["t"] + .9, t)
    for x, y, h, l, e, y0 in sorted(lab, key=lambda q: -q[1]):
        if not l: continue
        lx, ly = [float(v[0]) for v in Q.project(c, np.array([[x, y - .01, max(.18, h * .5)]]))[:2]]; hid = False
        for x2, y2, h2, l2, e2, _y in lab:                                     # 手前の台にかくれる名前は書かない
            if y2 < y - .05: hw = .72 if len(lab) <= 4 else .56; c1 = Q.project(c, np.array([[x2 - hw - .12, y2, 0], [x2 + hw + .12, y2, h2 + .12]])); hid |= c1[0][0] < lx < c1[0][1] and c1[1][1] < ly < c1[1][0]
        if hid: continue
        px, py, sc = [float(v[0]) for v in Q.project(c, np.array([[x, y - .01, max(.18, h * .5)]]))]; sz = int(round(sc * (.40 if len(l) < 3 else .30) / 4) * 4); word(im, l, px, py, sz, DARK, a, 0)
    if s.get("fx") == "common":                                                # となりの和音と共通の音を線でつなぐ
        b = s["b"]; 
        for k in range(len(b)):
            m = (k + 1) % len(b); cm = {v % 12 for v in ch(b[k])} & {v % 12 for v in ch(b[m])}; A_, B_ = [Q.project(c, np.array([[pp[q][0], pp[q][1], pp[q][2] + .05]])) for q in (k, m)]
            for r, v in enumerate(sorted(cm)): g = ss(s["t"] + .5 + .12 * k, s["t"] + 1.0 + .12 * k, t); q = np.linspace(0, g, 30); X = A_[0][0] + (B_[0][0] - A_[0][0]) * q; Y = A_[1][0] + (B_[1][0] - A_[1][0]) * q - np.sin(q * math.pi) * (56 + 30 * r); line(im, np.stack([X, Y], -1), NC[v], 5, .95) if g > .02 else 0
    if s.get("fx") == "mix":
        rg = np.random.default_rng(8); m = 90; ph = rg.random((m, 3)); q = ss(s["t"], s["t"] + 3.5, t)
        for k in range(m): sd = k % 2; x0 = W * (.02 + .30 * ph[k, 0]) if sd else W * (.68 + .30 * ph[k, 0]); x1 = W * (.1 + .8 * ph[k, 2]); dot(im, x0 + (x1 - x0) * q, H * (.08 + .40 * ph[k, 1]) + 14 * math.sin((t - s["off"]) * 1.3 + k), 6 + 5 * ph[k, 2], (YEL if sd else hx("6f8fe0")))
# ---------- K：鍵盤 ----------
WP = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16]
def kx(n):
    o, p = divmod(n - 60, 12); w = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}
    return ((w[p] if p in w else w[p - 1] + .5) + 7 * o - 3) * .74, p not in w
def K(t, i):
    s = SEG[i]; bg = s["bg"]; g = ss(s["t"] - .1, s["t"] + .7, t); sph, box = [], []; ev = [(s["m0"] + e[0], e[2]) for e in s["s"]]
    for q in range(10 if s["fx"] == "run" else 8):
        n = 60 + WP[q]; x = (q - 3) * .74; e = pul(t, s, None, .25) * 0 + max([math.exp(-(t - a) / .3) for a, m in ev if t >= a and n in m] or [0]); h = (.40 - .10 * e) * g; box.append(((x - .35, -1.7, -.4), (x + .35, 1.7, h), lp(WHT, NC[n % 12], .55 * e), .05 * e))
    for n in [61, 63, 66, 68, 70] + ([73, 75] if s["fx"] == "run" else []): x, _ = kx(n); e = max([math.exp(-(t - a) / .3) for a, m in ev if t >= a and n in m] or [0]); box.append(((x - .21, -.35, -.4), (x + .21, 1.7, (.70 - .10 * e) * g), lp(hx("2b2a2e"), NC[n % 12], .5 * e), 0))
    def at(n): x, b = kx(n); return np.array([x, .15 if b else -1.05, (.70 if b else .40) + .28])
    path = {"count4": [60, 61, 62, 63, 64], "count3": [64, 65, 66, 67], "run": [60, 64, 67, 72, 76, 72, 67, 64, 60], "seventh": [60, 71]}[s["fx"]]; tm = [a for a, m in ev][:len(path)]; k = max([q for q, a in enumerate(tm) if a <= t], default=-1); p = at(path[max(k, 0)])
    if k < 0: p[2] += 3.5 * (1 - ss(tm[0] - .5, tm[0], t))
    elif k + 1 < len(path): d = tm[k + 1] - tm[k]; q = min(1, max(0, (t - tm[k + 1] + min(d, .28)) / min(d, .28))); p = lp(p, at(path[k + 1]), q); p[2] += .55 * 4 * q * (1 - q) * .6
    if s["fx"] == "seventh": 
        for n in (60, 64, 67, 71): v = ss(s["m0"] + 1.1, s["m0"] + 1.3, t) if n in (64, 67) else ss((s["m0"] if n == 60 else s["m0"] + .6) - .4, s["m0"] if n == 60 else s["m0"] + .6, t); q = at(n); q[2] += 3 * (1 - v); v > .02 and sph.append((*q, .28 * min(1, v * 6), lp(WHT, NC[n % 12], .86), .1 + .3 * pul(t, s, n)))
    else:
        sph.append((*p, .28, lp(WHT, NC[path[max(k, 0)] % 12], .8), .15))
        if s["fx"].startswith("count"): sph.append((*at(60 if s["fx"] == "count4" else 64), .16, lp(WHT, NC[0 if s["fx"] == "count4" else 4], .86), .1)) if k > 0 else 0
        if s["fx"] == "count3": sph.append((*at(60), .28, lp(WHT, NC[0], .86), .08))
    return ((.55, -3.9 - 1.2 * (s["fx"] == "run"), 7.6 + 1.6 * (s["fx"] == "run")), (.55 + .25 * (s["fx"] == "run"), .05, .2)), envof(bg), sph, box, [("K", s, k, path, at, bg, t)], bg
def Kpost(im, c, s, k, path, at, bg, t):
    if s["fx"].startswith("count"):
        for q in range(1, k + 1): p = at(path[q]); x, y, sc = [float(v[0]) for v in Q.project(c, np.array([[p[0], p[1] - .42, p[2]]]))]; word(im, str(q), x, y + 34, 58, NC[path[q] % 12] * .8 if s["fx"] else DARK, ss(0, .15, t - (s["m0"] + s["s"][q][0])), 0)
# ---------- P：球をならべる ----------
KIN = "C Cm Cdim Caug Csus4 Csus2 Cmaj7 Cm7 C7".split(); KBG = [YEL, BLU, hx("6a4f8f"), GRN, ROSE, SKY, hx("e58fb0"), hx("5a8fc0"), DUSK]
def P_(t, i):
    s = SEG[i]; bg = s["bg"]; sph, u = [], t - s["t"]
    if s["fx"] == "palette":
        for k in range(12): g = ss(.1 + .05 * k, .7 + .05 * k, u); x, y = (k % 6 - 2.5) * 1.3, (.7 if k < 6 else -.75); sph.append((x, y, .46 + 4 * (1 - g) ** 2 + .10 * math.sin(t * 2 + k) * 0, .46, lp(WHT, NC[(k * 7) % 12], .86), .05 + .12 * pul(t, s)))
        return ((0, -8.2, 5.2), (0, -.1, .75)), envof(bg), sph, [], [], bg
    for k, c in enumerate(KIN):
        n = ch(c); an = math.pi / 2 - 2 * math.pi * k / 9 + .10 * t; g = ss(.08 * k, .08 * k + .7, u) if s["fx"] == "ring" else 1; X, Y = 4.3 * math.cos(an), 3.2 * math.sin(an); e = 0
        if s["fx"] == "ringlit": a = s["m0"] + s["s"][k][0]; e = math.exp(-(t - a) / .55) if t >= a else 0
        for q, v in enumerate(n): b = 2 * math.pi * q / len(n) + t * .4; r = .26; rr = .34 if len(n) == 3 else .40; sph.append((X + rr * math.cos(b), Y + rr * math.sin(b), r + (v - 60) * .055 + 5 * (1 - g) + .35 * e, r, lp(WHT, KBG[k], .45 + .45 * max(e, .5 if s["fx"] == "ring" else .25)), .10 + .7 * e))
    return ((0, -10.6, 9.6), (0, .05, .2)), envof(bg), sph, [], [("P", s, bg, t)], bg
def Ppost(im, c, s, bg, t):
    for k, l in enumerate("C Cm Cdim Caug Csus4 Csus2 CM7 Cm7 C7".split()): an = math.pi / 2 - 2 * math.pi * k / 9 + .10 * t; x, y, sc = [float(v[0]) for v in Q.project(c, np.array([[5.35 * math.cos(an), 4.25 * math.sin(an), .1]]))]; word(im, l, x, y - 62 * max(0, math.sin(an)), 42, ink(bg), ss(s["t"] + .5 + .08 * k, s["t"] + 1 + .08 * k, t) if s["fx"] == "ring" else 1, 0)
# ---------- B：波と図 ----------
def flat(col): y = np.linspace(-.5, .5, H)[:, None]; x = np.linspace(-.5, .5, W)[None]; v = 1 - .34 * (x * x * 1.2 + y * y); return (np.asarray(col)[None, None] * v[..., None] * 255).astype(np.uint8)
_fl = {}
def B(t, i):
    s = SEG[i]; f = s["fx"]; u = t - s["t"]; m = t - s["m0"]; bgc = {"swap": CRE, "words": CRE, "spring": CRE, "expect": CRE, "ratio": CHA}.get(f, CHA); key = tuple(bgc)
    if key not in _fl: _fl[key] = flat(bgc)
    im = _fl[key].copy(); I = ink(bgc); X = np.arange(0, W + 1, 4.0); a = ss(.1, .8, u); g = min(1.0, .35 + pul(t, s, None, 1.2)) if s["s"] else .6; o, v_, gr = NC[0], NC[3], NC[7]
    def wave(y, amp, per, ph, col, w=6, al=1, xs=X, env=None): yy = y - amp * np.sin(2 * math.pi * xs / per - ph) * (1 if env is None else env); line(im, np.stack([xs, yy], -1), col, w, al)
    if f in ("osc", "vib"):
        if f == "osc":                                                         # 左の球がふるえ、空気の粒の濃い所・薄い所が右へ進む
            om = 7.5; bx = 250 + 26 * math.sin(om * t) * a
            for r in range(13):
                xs = np.arange(26) * 60 + 400 + (30 if r % 2 else 0); dx = 24 * np.sin(om * t - (xs - 250) * .0125) * np.exp(-(xs - 250) / 1900) * a
                for x, d in zip(xs, dx): dot(im, x + d, 330 + r * 44, 6.5, lp(WHT, o, .25 + .5 * min(1, abs(d) / 24)))
            ballz(im, bx, 594, 104, lp(WHT, o, .86))
        else: wave(560, 150 * g, 620, t * 5, o, 9)
    elif f == "ruler":                                                         # 1秒に4回のふるえ。目もりとカチッという音が同じ数
        x0, x1 = 330, 1590; n = 4; q = min(1.0, max(0, m)); xs = np.arange(x0, x1 + 1, 3.0); wave(500, 150, (x1 - x0) / n, 0, lp(I, bgc, .75), 4, 1, xs); xx = xs[xs <= x0 + (x1 - x0) * q]
        if len(xx) > 1: wave(500, 150, (x1 - x0) / n, 0, o, 9, 1, xx); dot(im, xx[-1], 500 - 150 * math.sin(2 * math.pi * n * q), 17, WHT)
        line(im, [[x0, 760], [x0 + (x1 - x0) * a, 760]], I, 4); [line(im, [[x0 + (x1 - x0) * k / 4, 742], [x0 + (x1 - x0) * k / 4, 778]], I, 4, a) for k in range(5)]; word(im, "1秒", W / 2, 840, 64, I, a); k = int(min(4, max(0, q * 4 + 1e-6))); word(im, f"{k} 回", 1740, 500, 78, o, a if m > 0 else 0)
    elif f == "sweep":
        q = min(1, max(0, m / 1.9)); fr = 2.2 * (12 ** ss(0, 1, q)); ph = t * 6; wave(540, 210 - 60 * q, W / fr, ph, lp(o, NC[11], q), 8); 
    elif f == "a4":
        q = ss(.2, max(.6, s["m0"] - s["t"]), u); n = int(round(440 * q)); wave(640, 120 * (.4 + .6 * g), 300, t * 9, gr, 8); word(im, f"{n} Hz", W / 2, 390, 190, I, a, 2)
        if q >= 1: word(im, "A4 ＝ ラ", W / 2, 880, 72, I, ss(s["m0"], s["m0"] + .4, t))
    elif f in ("oct", "align"):
        for r, (y, k, col, nm) in enumerate(((400, 1, o, "440 Hz"), (700, 2, gr, "880 Hz"))): e = 1 if f == "align" else (min(1, .4 + pul(t, s, 69, 9) * .6) if r == 0 else ss(.85 - .1, .95, m)); xs = np.arange(420, W - 60, 4.0); wave(y, 105 * e, 360 / k, 2 * math.pi * 420 / (360 / k), col, 8, max(.12, e), xs); word(im, nm, 230, y, 62, col, max(.25, e))
        if f == "align":
            for k in range(5): x = 420 + 360 * k + (0); q = ss(s["m0"] + .18 * k, s["m0"] + .18 * k + .3, t); line(im, [[x, 270], [x, 270 + 560 * q]], WHT, 3, .8) if q > .02 else 0; [dot(im, x, y, 13 * q, WHT) for y in (400, 700)] if q > .1 else 0
    elif f == "ratio":                                                         # 振動の比を、たてと横の動きにした図形（リサジュー）
        for k, (p, q, nm, sb) in enumerate(((1, 2, "1 : 2", "オクターブ"), (2, 3, "2 : 3", "完全5度"), (3, 4, "3 : 4", "完全4度"))):
            x = W / 2 + (k - 1) * 560; dr = ss(.2 + .35 * k, 1.6 + .35 * k, u); th = np.linspace(0, 2 * math.pi * dr, 420); e = math.exp(-(m - .9 * k) / .7) if m >= .9 * k else 0; line(im, np.stack([x + 185 * np.sin(p * th + (math.pi / 2, 0, math.pi / 2)[k]), 480 - 185 * np.sin(q * th)], -1), lp(NC[(0, 7, 5)[k]], WHT, .5 * e), 6 + int(5 * e)) if dr > .02 else 0; word(im, nm, x, 770, 84, I, a); word(im, sb, x, 860, 44, lp(I, bgc, .25), a)
    elif f == "sum3":
        q = ss(s["m0"] + 1.0, s["m0"] + 1.6, t); fr = [1, 2 ** (4 / 12), 2 ** (7 / 12)]; tot = 0
        for k in range(3): ph = t * 4 * fr[k]; w = np.sin(X * 2 * math.pi / 520 * fr[k] - ph); tot = tot + w; e = ss(.1, .4, m - .45 * k + .3) if m > -.3 + .45 * k else 0; yy = lp(300 + 240 * k, 540, q) - 80 * w; line(im, np.stack([X, yy], -1), NC[(0, 4, 7)[k]], 6, max(.15, e) * (1 - .8 * q))
        q > .05 and line(im, np.stack([X, 540 - 85 * tot], -1), WHT, 9, q)
    elif f == "swap":                                                          # 4 と 3 のブロックが入れかわる
        q = ss(m + 0 > .55 and .55 or .55, 1.1, m); sz = 100; y0 = 860
        for v, c, a0, a1, si in ((4, NC[4], 0, 3, -1), (3, NC[3], 4, 0, 1)): b = lp(a0, a1, q); x = W / 2 + si * 170 * math.sin(math.pi * q); y1, y2 = y0 - b * sz, y0 - (b + v) * sz; cv2.rectangle(im, (int(x - 130), int(y2 + 5)), (int(x + 130), int(y1 - 5)), tuple(int(z * 255) for z in lp(WHT, c, .8)), -1, cv2.LINE_AA); word(im, str(v), x, (y1 + y2) / 2, 130, DARK)
        st = 4 - ss(.55, 1.1, m)
        for v, c, nm in ((0, NC[0], "ド"), (st, lp(NC[4], NC[3], q), "ミ" if q < .5 else "ミ♭"), (7, NC[7], "ソ")): ballz(im, W / 2 + 330, y0 - v * sz, 46, lp(WHT, c, .86)); word(im, nm, W / 2 + 460, y0 - v * sz, 64, I)
        word(im, "MAJOR" if q < .5 else "MINOR", W / 2 - 520, 520, 120, I, abs(2 * q - 1))
    elif f == "words":
        for k, (w1, w2) in enumerate((("TEMPO", "テンポ"), ("TIMBRE", "音色"), ("CONTEXT", "前後の音"))): q = ss(.3 + .55 * k, .8 + .55 * k, u); e = math.exp(-(m - .9 * k) / .5) if m >= .9 * k else 0; x = W / 2 + (k - 1) * 590; word(im, w1, x, 480, 104, lp(I, NC[(0, 7, 3)[k]], .85 * e), q, 2, 20 * (1 - q)); word(im, w2, x, 620, 62, lp(I, bgc, .2), q)
    elif f == "spring":                                                        # 伸びたバネが自然な長さへもどる
        x0 = 330; r = 900 + 330 * ss(.1, 1.0, u) if m < 1.2 else 900 + 330 * math.exp(-(m - 1.2) * 3.2) * math.cos((m - 1.2) * 13); shk = 5 * math.sin(t * 50) * (1 if 0 < m < 1.2 else 0); k = np.linspace(0, 1, 500); xs = x0 + (r - 60) * k; line(im, np.stack([xs, 560 + 72 * np.sin(k * math.pi * 26) + shk * np.sin(k * math.pi)], -1), lp(NC[8], NC[7], ss(1.2, 1.7, m)), 9); cv2.rectangle(im, (250, 380), (330, 740), tuple(int(z * 255) for z in lp(CRE, DARK, .25)), -1); ballz(im, x0 + r, 560 + shk, 92, lp(WHT, NC[8] * (1 - ss(1.2, 1.7, m)) + NC[7] * ss(1.2, 1.7, m), .86))
    elif f == "expect":                                                        # 階段を上がり、最後の1つの手前で止まる
        P = [(430, 760), (780, 660), (1130, 560), (1480, 430)]; q = [s["m0"] + .4 * k for k in range(3)]
        for k, (x, y) in enumerate(P): cv2.rectangle(im, (x - 120, y + 60), (x + 120, y + 84), tuple(int(z * 255) for z in (lp(CRE, DARK, .30) if k < 3 else lp(CRE, DARK, .15))), -1)
        k = max([z for z, a_ in enumerate(q) if a_ <= t], default=0); x, y = P[k]
        if t < q[0]: y -= 500 * max(0, q[0] - t) ** 1.0 * .6
        elif k < 2 and t > q[k] + .08: z = min(1, (t - q[k] - .08) / .32); x, y = lp(P[k], P[k + 1], z); y -= 130 * 4 * z * (1 - z)
        elif k == 2 and t > q[2] + .08: z = min(.62, (t - q[2] - .08) / .32 * 1.0); z = .62 * ss(0, .55, t - q[2] - .08); x, y = lp(P[2], P[3], z); y -= 190 * 4 * z * (1 - z) + 6 * math.sin(t * 3)
        if m > 1.0: z = np.linspace(.62, 1, 12); [dot(im, lp(P[2][0], P[3][0], v), lp(P[2][1], P[3][1], v) - 760 * v * (1 - v), 6, lp(CRE, DARK, .5)) for v in z[2:]]; word(im, "？", 1480, 300, 130, I, ss(1.0, 1.4, m))
        ballz(im, x, y, 60, lp(WHT, NC[7], .86))
    elif f in ("three", "context"):
        for k, (c, nm) in enumerate(((YEL, "HOPEFUL"), (PUR, "MELANCHOLIC"), (DUSK, "NOSTALGIC"))):
            if f == "three":
                y0 = 360 * k; q = ss(.1 * k, .1 * k + .6, u); im[y0:y0 + 358] = (flat(c)[y0:y0 + 358] * q + im[y0:y0 + 358] * (1 - q)).astype(np.uint8); P = [(560 + 230 * j, y0 + 230 - (n - 64) * 22) for j, n in enumerate(ML)]; line(im, P, WHT, 4, .8 * q); md = m - 1.9 * k; word(im, nm, 250, y0 + 180, 46, ink(c), q)
                for j, (x, y) in enumerate(P): e = math.exp(-(md - .32 * j) / .3) if md >= .32 * j else 0; ballz(im, x, y, 34 + 14 * e, lp(WHT, NC[ML[j] % 12], .25 + .5 * e))
            else: x0 = 640 * k; q = 1; im[:, x0:x0 + 640] = flat(c)[:, x0:x0 + 640]; ballz(im, x0 + 320, 640 + 14 * math.sin(t * 1.4) * 0, 150, hx("d8d4cc"))
    elif f == "harm":
        n = sum(1 for k in range(4) if m >= .4 * k); fr = [2 ** (v / 12) for v in (0, 4, 7, 11)]; cs = [NC[0], NC[4], NC[7], NC[11]]; q = ss(1.6, 2.4, m)
        for k in range(max(1, n)): wave(560 + (k - 1.5) * 60 * (1 - q), 120, 640 / fr[k], t * 4 * fr[k], cs[k], 6, .85 * (1 - .75 * q))
        if q > .02:
            th = np.linspace(0, 2 * math.pi, 1200)
            for k in range(4): R = 150 + 62 * k + 22 * np.sin((4 + k) * th + t * .8 * (1 if k % 2 else -1)); line(im, np.stack([W / 2 + R * np.cos(th), 560 + R * np.sin(th)], -1), cs[k], 6, q)
    elif f == "formula":
        k = max(0, min(7, int(m / .42))); word(im, "f = 440 × 2", W / 2 - 110, 430, 116, I, a, 2); word(im, "(n−69) / 12", W / 2 + 370, 372, 58, I, a, 1); rt = N[re.match(r"[A-G]b?", CANON[k])[0]]
        for j, n in enumerate(ch(CANON[k])): fr = 2 ** ((n - 60) / 12); wave(760, 70, 520 / fr, t * 5 * fr, NC[n % 12], 6, .9)
    tl = s["tel"]; return im, bgc
# ---------- 文字と合成 ----------
def telop(im, s, bg, t):
    for a, b, n, w_ in s.get("songs", []):
        q = t - s["m0"]; k = ss(a - .04, a + .16, q) * (1 - ss(b - .14, b - .02, q) if b < s["songs"][-1][1] else 1 - ss(s["t"] + s["L"] - .25, s["t"] + s["L"], t)); word(im, n, W / 2, 922, 96, ink(bg), k, 3); word(im, w_, W / 2, 1012, 48, lp(ink(bg), bg, .15), k, 2)
    if not s["tel"] or s["fx" if "fx" in s else "w"] in ("a4",): return
    a0 = s["m0"] if s["mus"] and s.get("o") != "m" and s["w"] == "A" else s["t"] + .3
    if s["a"] in (345, 350): a0 = s["t"]
    a = ss(a0, a0 + .35, t) * (1 - ss(s["t"] + s["L"] - .25, s["t"] + s["L"], t)); I = ink(bg); dy = 16 * (1 - ss(a0, a0 + .4, t)); L = s["tel"]
    if s.get("fx") == "three": [word(im, l, 1690, 500 + 84 * k, 70, WHT, a, 3, dy) for k, l in enumerate(("SAME", "MELODY"))]; return
    if s.get("fx") == "context": [word(im, l, 320 + 640 * k, 250, 78, ink((YEL, PUR, DUSK)[k]), a, 3, dy) for k, l in enumerate(("CONTEXT", "CHANGES", "PERCEPTION"))]; return
    if s["w"] == "A" and "pair" not in s:
        w = max(len(L[0]) * .62 if L[0].isascii() else len(L[0]) * .95, 2.2); sz = int(min(190, 640 / w)); word(im, L[0], 400, 300, sz, I, a, 2, dy); [word(im, l, 400, 300 + sz * .62 + 52 + 84 * k, int(min(72, 700 / max(4, len(l) * .8))), lp(I, bg, .12), a, 2, dy) for k, l in enumerate(L[1:])]
    elif s["w"] == "K": word(im, "　".join(L), W / 2, 92, 84, I, a, 3, dy)
    else: tx = "　".join(L) if s["w"] != "C" or len(L) < 3 else " ".join(L); word(im, tx, W / 2, 120 if s["fx" if "fx" in s else "w"] != "three" else 120, int(min(92, 1500 / max(6, len(tx) * .66))), I if s.get("fx") != "three" and s.get("fx") != "context" else DARK, a, 3, dy)
def draw(t, i):
    s = SEG[i]
    if s["w"] == "B": im, bg = B(t, i)
    else:
        cam, env, sph, box, post, bg = {"A": A, "C": C_, "K": K, "P": P_}[s["w"]](t, i)
        if joined(i) and t < s["t"] + 1.0:                                       # 場面が続くときは、前の場面の終わりのカメラからなめらかに移る
            f = {"A": A, "C": C_}[s["w"]]; k = 1 - ss(s["t"], s["t"] + 1.0, t); e = f(s["t"] - 1e-4, i - 1)[0]; b = f(s["t"] + 1e-4, i)[0]; cam = tuple(tuple(v + (p - q) * k for v, p, q in zip(cam[j], e[j], b[j])) for j in (0, 1))
        im, c = ren(cam, env, sph, box)
        for p in post:
            if p[0] == "A": Apost(im, c, *p[1:])
            elif p[0] == "C": Cpost(im, c, *p[1:])
            elif p[0] == "K": Kpost(im, c, *p[1:])
            elif p[0] == "P": Ppost(im, c, *p[1:])
            elif p[0] == "dist2":
                for x0, d in ((-2.75, (4, 3)), (2.75, (3, 4))):
                    z = [.3 + .43, .3 + d[0] * U + .43, .3 + 7 * U + .43]; [(lambda A_, B_, v: (line(im, [[A_[0], A_[1]], [A_[0], B_[1]]], DARK, 4), word(im, str(v), A_[0] - 34, (A_[1] + B_[1]) / 2, 50, DARK)))([float(q[0]) for q in Q.project(c, np.array([[x0 + X, 0, z[k]]]))], [float(q[0]) for q in Q.project(c, np.array([[x0 + X, 0, z[k + 1]]]))], d[k]) for k, X in ((0, -.72), (1, .72))]
    telop(im, s, bg, t); return im
def joined(i): return i > 0 and SEG[i]["w"] == SEG[i - 1]["w"] and SEG[i]["w"] in "AC" and "pair" not in SEG[i] and "pair" not in SEG[i - 1] and SEG[i]["a"] != 330 and (SEG[i]["w"] == "A" or len(SEG[i]["b"]) == len(SEG[i - 1]["b"]))
def gone(i): p, s = SEG[i - 1], SEG[i]; return s["w"] == "C" and (p["b"] != s["b"] or ("mel" in p and p["mel"][0] != s.get("mel", [0])[0]))   # 前の球が消える場面は、溶かして消す
def frame(fi):
    t = fi / FPS; i = seg(t); s = SEG[i]; im = draw(t, i); X = .34
    if i and (not joined(i) or gone(i)) and t - s["t"] < X: k = ss(0, X, t - s["t"]); im = cv2.addWeighted(draw(s["t"] - 1e-3, i - 1), 1 - k, im, k, 0)
    if t > DUR - 1.2: im = cv2.convertScaleAbs(im, alpha=max(0, (DUR - t) / 1.2))
    if i == 0 and t < .5: im = cv2.convertScaleAbs(im, alpha=ss(0, .5, t))
    return im
# ---------- 音 ----------
def audio(path):
    from scipy.signal import butter, sosfilt, oaconvolve
    n = int((DUR + 1) * SR); mu, vo = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32); rg = np.random.default_rng(1); me = {}; tk = np.zeros(n // 48 + 2, np.float32); clash = []
    def add(b, x, t, g, pan=.5): i = int(round(t * SR)); m = min(len(x), n - i); b[i:i + m, 0] += x[:m] * g * math.cos(pan * math.pi / 2) * 1.41; b[i:i + m, 1] += x[:m] * g * math.sin(pan * math.pi / 2) * 1.41
    def tone(k, m, L):
        q = (k, m, round(L, 2))
        if q in me: return me[q]
        tt = np.arange(int((L + .1) * SR)) / SR; f = Q.hz(m)
        if k == "felt": x = Q.felt(m, L + .1)
        elif k == "mar": x = Q.marimba(m)
        elif k == "sine": x = np.sin(2 * np.pi * f * tt) * np.minimum(1, tt / .03) * np.minimum(1, (tt[-1] - tt) / .25)
        elif k == "soft": x = sum(a * np.sin(2 * np.pi * f * h * d * tt) for h, a in ((1, 1), (2, .3), (3, .12)) for d in (1, 1.003)) * np.minimum(1, tt / .15) * np.minimum(1, (tt[-1] - tt) / .5)
        me[q] = x.astype(np.float32); return me[q]
    for s in SEG:
        for a, k, ms, g, L in s["s"]:
            t = s["m0"] + a
            if k == "gliss": tt = np.arange(int((L + .15) * SR)) / SR; p = np.array([ss(0, L, x) for x in tt[::64]]); ph = 2 * np.pi * np.cumsum(Q.hz(np.interp(tt, tt[::64], ms[0] + (ms[1] - ms[0]) * p))) / SR; add(mu, ((np.sin(ph) + .2 * np.sin(2 * ph)) * np.minimum(1, tt / .04) * np.minimum(1, (tt[-1] - tt) / .15)).astype(np.float32), t, g)
            else: [add(mu, tone(k, m, L), t, g * (1 if len(ms) < 4 else .86), .5 + (q - (len(ms) - 1) / 2) * .07) for q, m in enumerate(ms)]
        if s["v0"] is not None:
            c = CELL[s["a"]]; x = _say(c["line"], c["who"])[0]; add(vo, x, s["v0"], 1.0); tk[int((s["v0"] - .12) * 1000):int((s["v0"] + s["dv"] + .05) * 1000)] = 1
            on = [s["m0"] + e[0] for e in s["s"] if s["v0"] - .05 < s["m0"] + e[0] < s["v0"] + s["dv"] - .05]; on and clash.append((s["a"], len(on)))
    ir = rg.normal(0, 1, (int(1.6 * SR), 2)) * np.exp(-np.arange(int(1.6 * SR)) / SR / .32)[:, None]; ir = sosfilt(butter(1, [220, 5200], "band", fs=SR, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0)); mu += np.stack([oaconvolve(mu[:, q], ir[:, q].astype(np.float32))[:n] for q in range(2)], -1) * .22
    w = np.hanning(160); tk = np.convolve(tk, w / w.sum(), "same"); g = np.interp(np.arange(n) / 48, np.arange(len(tk)), tk); y = mu * (1 - .66 * g)[:, None] + vo * 1.05; y = y[:int(DUR * SR)]; y[-int(1.0 * SR):] *= np.linspace(1, 0, int(1.0 * SR))[:, None]; y.astype(np.float32).tofile(path); print("声と同時に鳴りだす音のある区間", clash)
if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "info": print("長さ", round(DUR, 1), "秒 ＋冒頭", round(Q.DUR, 1), "＝", round((DUR + Q.DUR) / 60, 2), "分"); [print(s["a"], round(s["t"], 1), round(s["L"], 1), s["w"], s.get("fx", ""), s["tel"]) for s in SEG]
    if cmd == "stills":
        A_ = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [s["a"] for s in SEG]; o = []
        for a in A_: s = next(x for x in SEG if x["a"] == a); t = min(s["t"] + s["L"] - .4, max(s["m0"] + .55 * min(2.2, s.get("d", 0) or 2.2), s["t"] + 1.6)); im = Image.fromarray(frame(int(t * FPS))).resize((640, 360)); o.append(im)
        n = 4; sh = Image.new("RGB", (640 * n + 6 * (n - 1), 366 * math.ceil(len(o) / n))); [sh.paste(im, ((k % n) * 646, (k // n) * 366)) for k, im in enumerate(o)]; sh.save(sys.argv[3] if len(sys.argv) > 3 else f"{BD}/m2.jpg", quality=88)
    if cmd == "audio": audio(f"{BD}/a2.f32")
    if cmd == "range":
        a, b = int(sys.argv[2]), min(NF, int(sys.argv[3])); cv2.setNumThreads(1); ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-g", "600", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, b): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
