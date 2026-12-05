# chordwood_mel.py — カノンの板の新作：ボールが「卒業式のあの旋律」を弾く（縦のショート 1080×1920・60コマ・36秒の完全ループ）
#   持ち主 12/5：「カノンボール関連を優先して…新作作って」「視聴者の好きそうなものを上げていこう」
#     → 楽譜の上を光る玉が弾く版（伸びなかった）の画面を見せて「これを木っぽく本家（伸びてるあのショート）っぽい感じにして、もっと球増やす、つまりメロディをもっと」
#   しくみ：15個のボールが、それぞれ1つの音（ド4〜ド6のハ長調の音）の板の上にいる。旋律にその音が出てくる瞬間に着地する。
#     次の着地までの時間が長いほど高くはねる（同じ重力：高さは時間の2乗に比例）。2.25秒より長く間があくときは、板の上で待ってから跳ぶ
#   旋律（ハ長調。持ち主 12/4「ボールが奏でるカノンはCで」「メロディもっとガンガン」）：
#     1周め：ミ・ド／レ・シ／ド・ラ／シ・ソ／ラ・ファ／ソ・ミ／ラ・ファ／シ・レ（1つの和音に2音）
#     下では、左のボールたちが和音を1音ずつ（1つの和音に4音）ずっと弾く。2周めは、上のもう1つの旋律（ド・ミ・ソ・ファ…）も重なる＝ボールがもっと動く
#   はじめ＝終わり：ド・ミ・ソのボール（7個）が同時に着地する（ダンッ）。そこから始まり、そこへ戻る
#   絵は chordwood1（本家）と同じ：暗い木の壁、木の板、木目の柱、やわらかい色のボール、ボールをつなぐ糸
#   python3 tools/chordwood_mel.py stills ／ all → output/chordwood_mel_ja.mp4
import math, os, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "chordwood.py"), encoding="utf-8").read().split('if __name__ == "__main__":')[0]
CW = {"__name__": "cw", "__file__": "tools/chordwood.py"}; _argv = sys.argv; sys.argv = ["x", "none"]; exec(compile(_src, "tools/chordwood.py", "exec"), CW); sys.argv = _argv
T, K = CW["T"], CW["K"]; import pleasant as P

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
CYC = 18.0; DUR = 2 * CYC; NF = int(DUR * FPS); CHL = CYC / 8; U = CHL / 2
PITCH = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84]; NB = len(PITCH)           # ド4〜ド6
DOREMI = ["ド", "レ", "ミ", "ファ", "ソ", "ラ", "シ"]; PC = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}
XL, XR, PADY = 44, 1036, 1330; DX = (XR - XL) / NB; RB = 22; GMAX = CHL; HMAX = 700.0; G = 8 * HMAX / GMAX ** 2
L1 = [76, 74, 72, 71, 69, 67, 69, 71]; L2 = [72, 71, 69, 67, 65, 64, 65, 62]
ZIG = [(k * CHL + j * U, m) for k in range(8) for j, m in enumerate((L1[k], L2[k]))]
TOP = [84, 79, 76, 77, 76, 72, 76, 74, 72, 69, 72, 79, 77, 81, 79, 77]                              # 2周めの上の旋律（ハ長調）
VOI = [(60, 64, 67), (62, 67, 71), (60, 64, 69), (64, 67, 71), (60, 65, 69), (60, 64, 67), (60, 65, 69), (62, 67, 71)]   # 下の分散和音（1つの和音に4音：低・中・高・中）
ARP = [(k * CHL + j * CHL / 4, VOI[k][(0, 1, 2, 1)[j]]) for k in range(8) for j in range(4)]
NOTES = sorted(set([(round(t, 4), m) for t, m in ARP] + [(round(CYC + t, 4), m) for t, m in ARP] + [(round(t, 4), m) for t, m in ZIG] + [(round(CYC + t, 4), m) for t, m in ZIG] + [(round(CYC + j * U, 4), m) for j, m in enumerate(TOP)] + [(0.0, m) for m in PITCH if m % 12 in (0, 4, 7)]))
CHORDS = ["C", "G", "Am", "Em", "F", "C", "F", "G"]
LAND = [sorted(t for t, m in NOTES if m == p) for p in PITCH]                                        # ボールごとの着地の時刻（36秒で1周）
MATS = ("wood", "bamboo", "wood", "hollow")


def col(i):
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))


def ball_state(i, t):
    """(高さ, 直前の着地からの秒)。着地が1つもないボールは板の上で休む"""
    ls = LAND[i]
    if not ls: return 0.0, 9.0
    t = t % DUR; prev = max([x for x in ls if x <= t + 1e-9], default=ls[-1] - DUR); nxt = min([x for x in ls if x > t + 1e-9], default=ls[0] + DUR)
    gap = nxt - prev; e = t - prev
    if gap > GMAX:
        st = nxt - GMAX
        if t < st: return 0.0, e
        ph = t - st; return .5 * G * ph * (GMAX - ph), e
    return .5 * G * e * (gap - e), e


KEYH = [int(820 - i * 34) for i in range(NB)]                                                          # 柱＝木琴の鍵盤（低い音ほど長い）
PILLAR = [CW["board"](int(DX) - 24, KEYH[i], 140 + i, (np.array([.80, .62, .42], np.float32), np.array([.64, .45, .28], np.float32)), vertical=True) for i in range(NB)]
PAD = [CW["board"](int(DX) - 10, 30, 160 + i) for i in range(NB)]
SPR = [T.sprite(col(i), RB) for i in range(NB)]; GL = T.glow(42); GLS = T.glow(20)
LCOL = np.array([1.0, .93, .80], np.float32); f_note = T.fnt(34)


def make_frame(fi):
    t = fi / FPS; buf = CW["BG"].copy(); ci = int(math.floor((t % CYC) / CHL + 1e-6)) % 8
    for i in range(NB):
        x = XL + (i + .5) * DX; pl = PILLAR[i]; T.paste(buf, pl, int(x - pl.shape[1] / 2), int(PADY - pl.shape[0]), .24)
    ST = []
    for i in range(NB):
        y, e = ball_state(i, t); dip = 6 * math.exp(-e / .07) * math.sin(math.pi * min(1, e / .14)) if e < .4 else 0.0; ST.append((e, dip, y))
    y0 = int(PADY - HMAX - 90); lm = np.zeros((PADY + 30 - y0, W), np.uint8)
    pts = np.array([[(XL + (i + .5) * DX) * 16, (PADY + ST[i][1] - ST[i][2] - RB - y0) * 16] for i in range(NB)], np.float64).round().astype(np.int32)
    cv2.polylines(lm, [pts], False, 255, 3, cv2.LINE_AA, 4); lf = lm.astype(np.float32) / 255; lg = cv2.GaussianBlur(lf, (0, 0), 7)
    reg = buf[y0:PADY + 30]; reg[:] = 1 - (1 - reg) * (1 - (lg * .30)[..., None] * LCOL); reg[:] = reg * (1 - (lf * .78)[..., None]) + LCOL * (lf * .78)[..., None]
    for i in range(NB):
        x = XL + (i + .5) * DX; e, dip, y = ST[i]
        if e < .6: T.add_glow(buf, GL, x, PADY + 6 + dip, col(i), .6 * math.exp(-e / .16))
        T.paste(buf, PAD[i], int(x - PAD[i].shape[1] / 2), int(PADY + dip))
        k = 1 - .16 * math.exp(-e / .045) if e < .25 else 1.0
        sp = SPR[i] if k > .995 else CW["squash"](SPR[i], k); yc = PADY + dip - y - sp.shape[0] / 2 + 4
        T.add_glow(buf, GLS, x, PADY + dip - y - RB, col(i), .10); T.blit(buf, sp, x, yc)

    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), "カノンの旋律を", 66, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), "15個のボールで弾くと？", 66, 980, INK)
        if t >= CYC: d.text((W / 2, 344), "2周め　上に、もう1つの旋律", font=T.fnt(40), fill=(232, 224, 210, int(255 * min(1, (t - CYC) / .4))), anchor="mm")
        for i in range(NB):
            x = XL + (i + .5) * DX; e = ST[i][0]; on = e < .35
            d.text((x, PADY + 76), DOREMI[PC[PITCH[i] % 12]], font=f_note, fill=((255, 226, 150, 255) if on else (226, 214, 196, 255)), anchor="mm")
        d.text((W / 2, PADY + 156), f"いまの和音  {CHORDS[ci]}", font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        tc = t % CYC
        if tc < 1.4: T.fit_text(d, (W / 2, 1640), "ド・ミ・ソが、そろって着地", 50, 980, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1790), "ボールが着くと、その音が鳴る。間があくほど高くはねる", 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)


def audio(path):
    a = T.Audio(DUR + 2, mat="wood", max_same=8, window=.012)
    for t, m in NOTES:
        i = PITCH.index(m); a.note(t, m, vel=.78 if t > 0 else .66, pan=.18 + .64 * i / (NB - 1), mat=MATS[i % 4])
    under = K.pad([(r + 10 - 12, r + 22 - 12, f5 + 10 - 12) for (r, t3, f5) in K.CANON], CHL, DUR + 2.5, .04)[: int(SR * (DUR + 2))]
    a.write(path, room=(.06, .8), under=under)   # 12/6「リバーブもうすこしさげて」：.14,1.1 → .06,.8
    w = wave.open(path); ch = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, ch) / 32768; w.close()
    if ch == 1: x = np.repeat(x, 2, 1)
    N = int(DUR * SR); tail = x[N:].copy(); x = x[:N].copy(); k = min(len(tail), N); x[:k] += tail[:k]     # 終わりの響きを頭に重ねる（ループのつなぎ目）
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_chordwood_mel", exist_ok=True)
    print("長さ", DUR, "音", len(NOTES), "ボールごとの着地", [len(l) for l in LAND])
    if cmd == "audio":   # 音だけ作り直して、今の映像に入れなおす
        audio("build_chordwood_mel/a.wav"); os.system("ffmpeg -loglevel error -y -i output/chordwood_mel_ja.mp4 -i build_chordwood_mel/a.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest output/chordwood_mel_ja_v2.mp4 && mv output/chordwood_mel_ja_v2.mp4 output/chordwood_mel_ja.mp4"); print("ok"); sys.exit()
    if cmd == "stills": print(T.stills(NF, make_frame, "build_chordwood_mel/s", at=(.0, 2.0 / DUR, 7.0 / DUR, 12.5 / DUR, 19.5 / DUR, 26.0 / DUR, 31.0 / DUR))); sys.exit()
    out = "output/chordwood_mel_ja.mp4"; audio("build_chordwood_mel/a.wav"); T.encode(NF, make_frame, "build_chordwood_mel/a.wav", out); print(out)
