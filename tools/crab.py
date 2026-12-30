# crab.py — バッハ「蟹のカノン」（音楽の捧げもの BWV1079 の Canon a 2 cancrizans、1747年・著作権切れ）。音だけの試作。12/30 持ち主「蟹やってみて」
#   1本の旋律を、頭からと終わりからで同時に弾く。18小節・2分の2拍子。E=8分音符の秒
#   注意：音符は記憶から起こした物で、楽譜とは突き合わせていない（Mutopia にこの曲は無かった）。
#         確かめたのは「逆向きと重ねたとき、どの拍も協和音になるか」だけ（check で出る）。公開の前に必ず楽譜と照合する
#   使い方: python3 tools/crab.py check / python3 tools/crab.py wav out.wav
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
N = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
def midi(tok):      # LilyPond 風：es=♭ is=♯、' で1オクターブ上（c'=60）
    nm = tok.rstrip("'"); o = len(tok) - len(nm); p = N[nm[0]]; acc = nm[1:]
    p += {"": 0, "es": -1, "s": -1, "is": 1}[acc]; return 48 + p + 12 * o
SRC = """c'4 es'4 | g'4 as'4 | b4 r2 g'2 | fis'4 f'4 | e'4 es'4~ | es'2 d'2 des'2 c'2 | b2 g2 c'2 f'2 | es'4 d'4 | c'4 es'4 |
g'1 f'1 g'1 c''1 g'1 es'1 d'1 es'1 | f'1 g'1 a'1 b'1 c''1 es'1 f'1 g'1 | as'1 d'1 es'1 f'1 g'1 f'1 es'1 d'1 | es'1 f'1 g'1 as'1 bes'1 as'1 g'1 f'1 |
g'1 as'1 bes'1 c''1 des''1 bes'1 as'1 g'1 | a'1 b'1 c''1 d''1 es''1 c''1 b'1 a'1 | b'1 c''1 d''1 es''1 f''1 d''1 g'1 d''1 | c''1 d''1 es''1 f''1 es''1 d''1 c''1 b'1 | c''2 g'2 es'2 c'2"""
NOTES = []; t = 0; tie = False       # (始まり, 長さ, 音)。単位は8分音符。数字は長さ（8分音符いくつ分）
for tok in SRC.replace("|", " ").split():
    hold = tok.endswith("~"); tok = tok.rstrip("~"); i = max(j for j, ch in enumerate(tok) if not ch.isdigit()) + 1; nm, d = tok[:i], int(tok[i:])
    if nm == "r": t += d; continue
    if tie: s, dd, m = NOTES[-1]; NOTES[-1] = (s, dd + d, m)
    else: NOTES.append((t, d, midi(nm)))
    tie = hold; t += d
TOT = t; assert TOT == 144, TOT
BACK = sorted((TOT - s - d, d, m) for s, d, m in NOTES)
def at(v, u): return next((m for s, d, m in v if s <= u < s + d), None)
if __name__ == "__main__":
    if sys.argv[1] == "check":
        nm = {0: "同音/8度", 1: "短2", 2: "長2", 3: "短3", 4: "長3", 5: "完全4", 6: "増4", 7: "完全5", 8: "短6", 9: "長6", 10: "短7", 11: "長7"}; cnt = {}; strong = {}
        for u in range(TOT):
            a, b = at(NOTES, u), at(BACK, u)
            if a is None or b is None: continue
            k = abs(a - b) % 12; cnt[k] = cnt.get(k, 0) + 1
            if u % 4 == 0: strong[k] = strong.get(k, 0) + 1
        tot = sum(cnt.values()); print("全体", {nm[k]: f"{100 * v / tot:.0f}%" for k, v in sorted(cnt.items())}); ts = sum(strong.values()); print("拍の頭", {nm[k]: f"{100 * v / ts:.0f}%" for k, v in sorted(strong.items())})
    else:
        import trendkit as T
        E = .21; a = T.Audio(TOT * E + 3, mat="rosewood", max_same=8, window=.012)
        for v, pan in ((NOTES, .34), (BACK, .66)):
            for s, d, m in v: a.note(.4 + s * E, m, vel=(.72 if d >= 4 else .64 if d >= 2 else .54), pan=pan, mat=("rosewoodlong" if d >= 4 else "rosewood"))
        a.write(sys.argv[2], room=(.07, .7), under=None, target_rms=.13); print("秒", TOT * E)
