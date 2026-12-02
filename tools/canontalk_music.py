# canontalk_music.py — 長尺「カノン進行の解説」で鳴らす短い実演（クリップ）の中身。tools/canontalk.py から使う
#   1つのクリップ＝音の一覧 [(始まりの秒, MIDI, 長さの秒, 声の番号, 楽器, 強さ)] と、和音の一覧 [(秒, 名前)]、長さ
#   声の番号：0 低音（青緑）／1 青／2 赤／3 緑／4 だいだい／9 和音（うすい灰）
#   曲はすべて著作権の切れたもの：パッヘルベルのカノン（1700年ごろ）、きらきら星（18世紀のフランスの旋律）、蛍の光（スコットランド民謡）、もろびとこぞりて（1836年の旋律「アンティオック」）
PROG = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
TRI = {"D": (62, 66, 69), "A": (61, 64, 69), "Bm": (62, 66, 71), "F#m": (61, 66, 69), "G": (62, 67, 71)}
PCS = {"D": {2, 6, 9}, "A": {9, 1, 4}, "Bm": {11, 2, 6}, "F#m": {6, 9, 1}, "G": {7, 11, 2}}
BASS = [50, 45, 47, 42, 43, 38, 43, 45]            # レ ラ シ ファ# ソ レ ソ ラ（もとの低音。上がる所もある）
L1 = [78, 76, 74, 73, 71, 69, 71, 73]; L2 = [74, 73, 71, 69, 67, 66, 67, 64]
L3 = [74, 78, 81, 79, 78, 74, 78, 76, 74, 71, 74, 81, 79, 83, 81, 79]
L4 = [k for ch in PROG for k in (TRI[ch][0] + 12, TRI[ch][1] + 12, TRI[ch][2] + 12, TRI[ch][1] + 12)]   # 和音を1音ずつ（16分）

def pad(prog, ch, t0=0.0, inst="nylon", vel=.34, bass=None, strum=.035, bass_inst="nylon", bvel=.6):
    """和音をぽろんと鳴らす＋低音。bass＝低音の一覧（無ければ鳴らさない）"""
    n = []; cs = []
    for k, c in enumerate(prog):
        t = t0 + k * ch; cs.append((t, c))
        for j, m in enumerate(TRI[c]): n.append((t + j * strum, m, ch * .95, 9, inst, vel))
        if bass is not None: n.append((t, bass[k], ch * .98, 0, bass_inst, bvel))
    return n, cs
def line(notes, unit, t0, voice, inst="marimba_s", vel=.62, tr=0):
    """notes：MIDI の一覧（1つが unit 秒）か、(MIDI, 何 unit ぶん) の一覧。None は休み"""
    out = []; t = t0
    for x in notes:
        m, d = (x, 1) if not isinstance(x, tuple) else x
        if m is not None: out.append((t, m + tr, d * unit * .95, voice, inst, vel))
        t += d * unit
    return out

# 歌（ニ長調。1つの和音＝2拍。数字は拍の数）
TWINKLE = [(74, 1), (74, 1), (81, 1), (81, 1), (83, 1), (83, 1), (81, 2), (79, 1), (79, 1), (78, 1), (78, 1), (76, 1), (76, 1), (74, 2)]            # 16拍＝1周
AULD = [(69, 1), (74, 1.5), (74, .5), (74, 1), (78, 1), (76, 1.5), (74, .5), (76, 1), (78, 1), (74, 1.5), (74, .5), (78, 1), (81, 1), (83, 3),
        (83, 1), (81, 1.5), (78, .5), (78, 1), (74, 1), (76, 1.5), (74, .5), (76, 1), (78, 1), (74, 1.5), (71, .5), (71, 1), (69, 1), (74, 3)]   # 頭の1拍は前の周の最後に乗る。32拍＝2周
JOY = [(86, 2), (85, 1.5), (83, .5), (81, 3), (79, 1), (78, 2), (76, 2), (74, 3), (None, 1)]                                                       # 16拍＝1周（ゆっくり下がる）

def clips(CH=1.2):
    B = CH / 2; C = {}
    def mk(name, notes, chords, dur, cap=""): C[name] = dict(notes=sorted(notes), chords=chords, dur=dur, cap=cap)
    # 1 つかみ
    p, cs = pad(PROG, CH, bass=BASS); mk("ab_a", p + line(L1, CH, 0, 1), cs, 8 * CH + .8)
    p, cs = pad(PROG, CH, bass=BASS); mk("ab_b", p + line(L3, CH / 2, 0, 2, inst="vibes"), cs, 8 * CH + .8)
    p1, c1 = pad(PROG, CH * .8, bass=BASS, vel=0); p2, c2 = pad(PROG, CH * .8, t0=8 * CH * .8 + .6, bass=BASS, vel=0); mk("ab_bass", [x for x in p1 + p2 if x[3] == 0], c1 + c2, 16 * CH * .8 + 1.4)
    p, cs = pad(PROG, CH * 1.1, bass=BASS, vel=.5); mk("chords8", p, cs, 8 * CH * 1.1 + .9)
    # 2 正体
    p1, c1 = pad(PROG, CH, bass=BASS); p2, c2 = pad(PROG, CH, t0=8 * CH, bass=BASS); mk("two_cycles", p1 + p2 + line(L1, CH, 0, 1) + line(L3, CH / 2, 8 * CH, 1), c1 + c2, 16 * CH + .8)
    mk("bass_twice", [x for x in p1 + p2 if x[3] == 0], c1 + c2, 16 * CH + .8)
    # 3 追いかけっこ
    p, cs = pad(PROG, CH, bass=BASS, vel=.22); mk("v1", p + line(L1, CH, 0, 1), cs, 8 * CH + .8)
    p1, c1 = pad(PROG, CH, bass=BASS, vel=.22); p2, c2 = pad(PROG, CH, t0=8 * CH, bass=BASS, vel=.22)
    mk("v12", p1 + p2 + line(L1, CH, 0, 1) + line(L2, CH, 8 * CH, 1) + line(L1, CH, 8 * CH, 2, inst="vibes"), c1 + c2, 16 * CH + .8)
    p3, c3 = pad(PROG, CH, t0=16 * CH, bass=BASS, vel=.22)
    mk("v123", p1 + p2 + p3 + line(L1, CH, 0, 1) + line(L2, CH, 8 * CH, 1) + line(L3, CH / 2, 16 * CH, 1) + line(L1, CH, 8 * CH, 2, inst="vibes") + line(L2, CH, 16 * CH, 2, inst="vibes") + line(L1, CH, 16 * CH, 3, inst="nylon", vel=.7), c1 + c2 + c3, 24 * CH + .8)
    # 4 順番と足元
    for nm, pr in (("order_a", ["G", "D", "G", "A", "D"]), ("order_b", ["G", "D", "A", "G", "D"])):
        bs = {"G": 43, "D": 50, "A": 45}; p, cs = pad(pr, CH, bass=[bs[c] if not (k == 4) else 38 for k, c in enumerate(pr)], vel=.5); mk(nm, p, cs, 5 * CH + 1.0)
    p, cs = pad(PROG[:5], CH, bass=[50, 45, 47, 42, 43], vel=.42); mk("bass_orig", p, cs, 5 * CH + .9)
    p, cs = pad(PROG[:5], CH, bass=[50, 49, 47, 45, 43], vel=.42); mk("bass_step", p, cs, 5 * CH + .9)
    # 5 着替え（最初の4つの和音）
    def four(ch, inst="marimba_s", sub=False, pinst="nylon"):
        p, cs = pad(PROG[:4], ch, bass=BASS[:4], vel=.3 if not sub else 0, inst=pinst); mel = line(L1[:4], ch, 0, 1, inst=inst)
        if sub: mel = line([k for c in PROG[:4] for k in (TRI[c][0] + 12, TRI[c][1] + 12, TRI[c][2] + 12, TRI[c][1] + 12)], ch / 4, 0, 1, inst=inst)
        return p + mel, cs, 4 * ch + .8
    mk("slow", *four(1.5)); mk("fast", *four(.6)); mk("once", *four(1.2)); mk("sub", *four(1.2, sub=True)); mk("inst_a", *four(1.2, inst="vibes")); mk("inst_b", *four(1.2, inst="nylon"))
    p, cs = pad(PROG, .6, bass=BASS, vel=0); mk("all", p + line([k for c in PROG for k in (TRI[c][0] + 12, TRI[c][1] + 12, TRI[c][2] + 12, TRI[c][1] + 12)], .15, 0, 1, inst="nylon", vel=.7), cs, 8 * .6 + .9)
    # 6 歌を乗せる
    p, cs = pad(PROG, CH, bass=BASS, vel=.26); mk("twinkle", p + line(TWINKLE, B, 0, 1), cs, 8 * CH + .8)
    p1, c1 = pad(PROG, CH, t0=B, bass=BASS, vel=.26); p2, c2 = pad(PROG, CH, t0=B + 8 * CH, bass=BASS, vel=.26); mk("auld", p1 + p2 + line(AULD, B, 0, 3, inst="vibes"), c1 + c2, B + 16 * CH + .8)
    p, cs = pad(PROG, CH, bass=BASS, vel=.26); mk("joy", p + line(JOY, B, 0, 4, inst="nylon", vel=.7), cs, 8 * CH + .8)
    p1, c1 = pad(PROG, CH, t0=B, bass=BASS, vel=.2); mk("mash_fail", p1 + line(TWINKLE, B, B, 1, vel=.7) + line(AULD[:14], B, 0, 3, inst="marimba_s", vel=.7) + line(JOY, B, B, 4, inst="marimba_s", vel=.7, tr=-12), c1, B + 8 * CH + .8)
    n = []; cs = []
    for k in range(4):
        p, c = pad(PROG, CH, t0=B + k * 8 * CH, bass=BASS, vel=.2); n += p; cs += c
        n += line(TWINKLE, B, B + k * 8 * CH, 1, vel=.62 if k < 2 else .5)                                   # 青：まん中の高さ。ずっと
    n += line(AULD, B, 8 * CH, 3, inst="vibes", vel=.6, tr=12)                                               # 緑：2周めから、1オクターブ上で
    n += line(JOY, B, B + 24 * CH, 4, inst="nylon", vel=.78, tr=-12)                                         # だいだい：4周めに、1オクターブ下で
    mk("mash_ok", n, cs, B + 32 * CH + 1.2)
    # 8 通し：パッヘルベルのカノン（短くまとめた版）。低音はずっと同じ。声は1周ずつ遅れて、同じ順に旋律を弾く
    CF = 1.5; n = []; cs = []; SEQ = [L1, L2, L3, L4, L1, L2]; NCY = 8
    for k in range(NCY):
        p, c = pad(PROG, CF, t0=k * 8 * CF, bass=BASS, vel=.16); n += p; cs += c
    for v, (st, inst, vel) in enumerate([(1, "marimba_s", .6), (2, "vibes", .55), (3, "nylon", .68)], start=1):
        for j, L in enumerate(SEQ):
            cy = st + j
            if cy >= NCY: break
            n += line(L, CF * 8 / len(L), cy * 8 * CF, v, inst=inst, vel=vel * (.85 if len(L) > 8 else 1))
    te = NCY * 8 * CF
    for j, m in enumerate((38, 50, 62, 66, 69, 74)): n.append((te + j * .06, m, 3.2, 0 if j < 2 else 9, "nylon", .55))
    cs.append((te, "D")); mk("canon_full", n, cs, te + 4.0)
    # ---- 第2版（レベル1〜10）で足した実演 ----
    p, cs = pad(PROG, CH, bass=BASS, vel=0); mk("bass1", [x for x in p if x[3] == 0], cs, 8 * CH + .6)
    p, cs = pad(PROG, CH, bass=BASS, vel=.3); mk("bad_mel", p + line([75, 70, 72, 68, 77, 63, 80, 70], CH, 0, 2), cs, 8 * CH + .6)       # わざと和音の外の音だけ
    JZ = [(66, 69, 73, 76), (64, 69, 71, 73), (62, 66, 69, 73), (61, 64, 66, 69), (62, 66, 69, 71), (61, 66, 69, 73), (59, 62, 66, 71), (62, 64, 67, 71)]   # 和音に1〜2音足したもの（並びは同じ）
    n = []; cs = []; CJ = CH * 1.25
    for k, v in enumerate(JZ):
        t = k * CJ; cs.append((t, PROG[k])); n.append((t, BASS[k], CJ * .98, 0, "nylon", .55))
        for j, m in enumerate(v): n.append((t + j * .05, m, CJ * .95, 9, "vibes", .34))
    mk("jazzy", n + line(L1, CJ, 0, 1, inst="vibes", vel=.6), cs, 8 * CJ + 1.0)
    HK = 1.0; p1, c1 = pad(PROG, HK, bass=BASS, vel=.18); mk("hook", p1 + line(L3, HK / 2, 0, 1) + line(L1, HK, 0, 2, inst="vibes", vel=.5) + line(L4, HK / 4, 0, 3, inst="nylon", vel=.5), c1, 8 * HK + .5)
    # ---- 第3版：和音を知らない人向けの入口 ----
    mk("note1", [(0.2, 62, 2.2, 1, "marimba_s", .7)], [(0.0, "D")], 2.8)
    mk("stack", [(0.2, 62, 1.0, 1, "marimba_s", .66), (1.5, 62, 1.0, 1, "marimba_s", .6), (1.5, 66, 1.0, 2, "marimba_s", .6), (2.8, 62, 2.4, 1, "marimba_s", .6), (2.8, 66, 2.4, 2, "marimba_s", .6), (2.8, 69, 2.4, 3, "marimba_s", .6)], [(0.0, "D")], 5.6)
    n = []
    for k, (c, t) in enumerate((("D", .2), ("Bm", 2.6), ("D", 5.0), ("Bm", 7.4))):
        for j, m in enumerate(TRI[c]): n.append((t + j * .04, m, 2.0, j + 1, "marimba_s", .6))
    mk("bright_dark", n, [(.2, "D"), (2.6, "Bm"), (5.0, "D"), (7.4, "Bm")], 9.8)
    return C

def clash(C):
    """歌の音が、その時の和音とぶつかっていないか（半音でぶつかる長い音を数える）"""
    out = {}
    for nm in ("twinkle", "auld", "joy", "mash_ok", "mash_fail"):
        c = C[nm]; bad = 0; tot = 0
        for t, m, d, v, inst, vel in c["notes"]:
            if v in (0, 9) or d < .5: continue
            ch = [x for x in c["chords"] if x[0] <= t + 1e-6]; ch = ch[-1][1] if ch else c["chords"][0][1]; tot += 1
            if any((m - p) % 12 in (1, 11) for p in PCS[ch]) and (m % 12) not in PCS[ch]: bad += 1
        out[nm] = (bad, tot)
    return out
if __name__ == "__main__":
    C = clips(); print({k: round(v["dur"], 1) for k, v in C.items()}); print("ぶつかる長い音／長い音の数", clash(C)); print("実演の合計", round(sum(v["dur"] for v in C.values()), 1), "秒")
