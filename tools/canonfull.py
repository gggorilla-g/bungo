# canonfull.py — パッヘルベルのカノン 第1バイオリンの全部の音を、楽譜データから読む（記憶で入れない）
#   出どころ：Mutopia Project "Canon per 3 Violini e Basso"（typeset: Michael Fischer v. Mollard、CC BY 4.0、原典 IMSLP）。assets/score/ に写し
#   12/29 持ち主「調子いいうちにフルカノンの長尺作りたい」→ 楽譜データの取りこみは許可ずみ
#   python3 tools/canonfull.py  → 小節ごとの拍数を確かめて、音の数などを出す
import re, os
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "score")
STEP = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11); LET = "cdefgab"
def body(path, name):
    s = open(os.path.join(D, path)).read(); i = s.index(name); i = s.index("{", i); d = 0
    for j in range(i, len(s)):
        d += s[j] == "{"; d -= s[j] == "}"
        if d == 0: return s[i + 1:j]
def parse(txt, ref=("c", 6)):      # c'' = MIDI 72
    """LilyPond の \\relative の音符をよむ。返り値：小節のならび。小節＝[(MIDI か None(休み), 長さ(4分=1), タイで前とつながるか)]"""
    txt = re.sub(r"%.*", "", txt); txt = txt.replace("-.", " "); bars = []; cur = []; last = ref; dur = 1.0; tie = False
    for tok in re.finditer(r"\\[A-Za-z]+(?:\s*#\d+)?|\"[^\"]*\"|\||~|(r|[a-g](?:is|es)?)([',]*)\s*(\d+\.?)?", txt):
        t = tok.group(0)
        if t == "|": bars.append(cur); cur = []; continue
        if t == "~": tie = True; continue
        if tok.group(1) is None: continue
        if tok.group(3): n = tok.group(3); dur = 4.0 / int(n.rstrip(".")) * (1.5 if n.endswith(".") else 1)
        nm = tok.group(1)
        if nm == "r": cur.append((None, dur, False)); continue
        l = nm[0]; acc = 1 if nm.endswith("is") else -1 if nm.endswith("es") else 0; pl, po = last
        dd = LET.index(l) - LET.index(pl); o = po + (-1 if dd > 3 else 1 if dd < -3 else 0)      # 前の音にいちばん近い高さ（4度以内）
        o += tok.group(2).count("'") - tok.group(2).count(","); last = (l, o); cur.append((12 * o + STEP[l] + acc, dur, tie)); tie = False
    if cur: bars.append(cur)
    return bars
def voice1():
    """第1バイオリン：共通の50小節＋つづきの4小節（最後の和音の小節は入れない）"""
    com = parse(body("violin_common.ily", "violinCommon")); v1 = body("violin_one.ily", "violinone"); rest = parse(v1[v1.index("\\violinCommon") + len("\\violinCommon"):])
    return com + rest[:4]
def notes(q=0.6):
    """[(時刻, 次の音までの長さ, 鳴る長さ, MIDI)]。休みは前の音の『次までの長さ』にふくめる。タイはつなぐ"""
    out = []; t = 0.0
    for b in voice1():
        for m, d, tie in b:
            if m is None or (tie and out and out[-1][3] == m): out[-1] = (out[-1][0], out[-1][1] + d * q, out[-1][2] + (d * q if m is not None else 0), out[-1][3])
            else: out.append((t, d * q, d * q, m))
            t += d * q
    return out
if __name__ == "__main__":
    bs = voice1(); bad = [(i + 3, sum(d for _, d, _ in b)) for i, b in enumerate(bs) if abs(sum(d for _, d, _ in b) - 4) > 1e-6]; ns = notes()
    print("小節", len(bs), "拍数の合わない小節", bad, "音の数", len(ns), "長さ秒", ns[-1][0] + ns[-1][1], "音域", min(n[3] for n in ns), max(n[3] for n in ns))
    import collections; print("次までの長さ(拍)ごとの数", sorted(collections.Counter(round(n[1] / .6, 3) for n in ns).items()))
    print("頭の16音", [n[3] for n in ns[:16]])
