# canonscale.py — 長尺：どこまで音階を変えてもカノンに聞こえる？（横長 1920x1080・60コマ・約6分50秒）
#   持ち主 12/23「長尺真面目に頑張ったほうがいい」「早速作ろう」。型は docs/research/long_reference_1223.md の A（1つの曲×1つのきまり×N通り）
#   きまり：
#     ・玉は原本のカノンボールと同じ（10個、18秒で 12〜21回）。はね方は最初から最後まで変えない
#     ・板の音だけを、その音階の「いちばん近い音」に置きかえる（同じ近さなら低い方）。低音と旋律（カノンの下りる8音）も同じ
#     ・並びは、165回の着地の音が原曲から平均で何半音ずれるか、の小さい順（計算で決まる）
#     ・切りかえは18秒ごと。全部の玉が同時に着地する瞬間
#   絵：左＝玉と板（低くなった板は青、高くなった板は朱）。右＝12本の杭の円い板。原曲の7つの音の行き先を1本の糸で結ぶ
#   python3 tools/canonscale.py [table|stills|audio|all]
import math, os, sys, subprocess, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
W, H, FPS, SR = 1920, 1080, 60, T.SR
NB, CYC, INTRO, OUTRO = 10, 18.0, .6, 3.4; CHL = CYC / 8; PER = [CYC / (12 + i) for i in range(NB)]
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]; CHN = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
MAJ = (0, 2, 4, 5, 7, 9, 11); MEL = [78, 76, 74, 73, 71, 69, 71, 73]
SC = [("長音階", "MAJOR", MAJ, "カノンの原曲はこの音階で書かれている"),
      ("ミクソリディア", "MIXOLYDIAN", (0, 2, 4, 5, 7, 9, 10), "ロックやケルト音楽でよく使われる"),
      ("リディア", "LYDIAN", (0, 2, 4, 6, 7, 9, 11), "長音階の4番めの音だけ半音高い"),
      ("ドリア", "DORIAN", (0, 2, 3, 5, 7, 9, 10), "アイルランドの民謡にも出てくる"),
      ("自然短音階", "NATURAL MINOR", (0, 2, 3, 5, 7, 8, 10), "短調のもとになる"),
      ("フリギア", "PHRYGIAN", (0, 1, 3, 5, 7, 8, 10), "2番めの音が半音低くて暗い"),
      ("ロクリア", "LOCRIAN", (0, 1, 3, 5, 6, 8, 10), "曲の中心にはめったに使われない"),
      ("和声的短音階", "HARMONIC MINOR", (0, 2, 3, 5, 7, 8, 11), "クラシックの短調で使われる"),
      ("和声的長音階", "HARMONIC MAJOR", (0, 2, 4, 5, 7, 8, 11), "長音階の6番めの音だけ半音低い"),
      ("ヨナ抜き長音階", "YONANUKI MAJOR", (0, 2, 4, 7, 9), "4番めと7番めの音がない"),
      ("ヨナ抜き短音階", "YONANUKI MINOR", (0, 2, 3, 7, 8), "演歌でよく使われる"),
      ("都節音階", "MIYAKO-BUSHI", (0, 1, 5, 7, 8), "箏や三味線の曲で使われる"),
      ("琉球音階", "RYUKYU", (0, 4, 5, 7, 11), "沖縄の民謡で使われる"),
      ("民謡音階", "MIN'YO", (0, 3, 5, 7, 10), "日本の民謡やわらべ歌で使われる"),
      ("律音階", "RITSU", (0, 2, 5, 7, 9), "雅楽で使われる"),
      ("全音音階", "WHOLE TONE", (0, 2, 4, 6, 8, 10), "となりの音との間隔が全部同じになる"),
      ("ハンガリー短音階", "HUNGARIAN MINOR", (0, 2, 3, 6, 7, 8, 11), "半音3つ分の広い間隔が2か所ある"),
      ("フリジアンドミナント", "PHRYGIAN DOMINANT", (0, 1, 4, 5, 7, 8, 10), "スペインや中東の音楽で使われる"),
      ("ダブルハーモニック", "DOUBLE HARMONIC", (0, 1, 4, 5, 7, 8, 11), "中東の音楽でよく使われる"),
      ("減音階", "OCTATONIC", (0, 1, 3, 4, 6, 7, 9, 10), "半音と全音が交互に並ぶ")]
def mp(m, sc):
    """MIDI の音 m を、D を主音とする音階 sc のいちばん近い音へ（同じ近さなら低い方）"""
    for k in range(7):
        for q in ((-k, k) if k else (0,)):
            if (m + q - 2) % 12 in sc: return m + q
TN = [K.canon_tones(c, 52, 110)[:NB] for c in range(8)]
HITS = sorted((k * PER[i], i) for i in range(NB) for k in range(12 + i)); HC = [int(math.floor(t / CHL + 1e-6)) % 8 for t, i in HITS]
def stat(sc):
    d = [mp(TN[c][i], sc) - TN[c][i] for (t, i), c in zip(HITS, HC)]; return sum(abs(x) for x in d) / len(d), sum(x != 0 for x in d), d
SC = sorted(SC, key=lambda s: stat(s[2])[:2]); ST = [stat(s[2]) for s in SC]; NS = len(SC)
NRD = NS + 2; DUR = INTRO + CYC * NRD + OUTRO; NF = int(DUR * FPS); PREV = [0, round((NS - 1) / 3), round((NS - 1) * 2 / 3), NS - 1]      # 出だしの早見せ：並びの中から等間隔に4つ
def where(t):
    """時刻 → (周, 音階の番号, 和音)"""
    tc = max(0.0, t - INTRO) + 1e-6; r = min(NRD, int(tc // CYC)); c = int((tc % CYC) // CHL) % 8
    return r, (PREV[c // 2] if r == 0 else (r - 1 if r <= NS else 0)), c

# ---------- 音 ----------
def audio(path):
    a = T.Audio(DUR, max_same=6, window=.012); N8 = int((DUR - INTRO) / CHL) + 2; pads = []
    for r in range(NRD + 1):
        for (th, i) in HITS:
            t = INTRO + r * CYC + th
            if t > DUR - .4: break
            _, s, c = where(t); a.note(t, mp(TN[c][i], SC[s][2]), vel=.62 + .25 * (1 - i / NB), pan=.15 + .7 * i / (NB - 1), mat=("wood", "bamboo", "hollow")[i % 3])
    path0 = path + ".w.wav"
    for q in range(N8):
        _, s, c = where(INTRO + q * CHL); r_, _, f5 = K.CANON[c]; sc = SC[s][2]; pads.append((mp(r_, sc), mp(r_ + 12, sc), mp(f5 + 12, sc)))
    under = np.concatenate([np.zeros(int(SR * INTRO), np.float32), K.pad(pads, CHL, DUR + .5, .040)])[: int(SR * DUR)]
    for q in range(N8):                                                     # カノンの旋律（和音1つに1音）。やわらかいカリンバ
        t = INTRO + q * CHL
        if t > DUR - 1.2: break
        _, s, c = where(t); x = K.note(mp(MEL[c], SC[s][2]), .8); i0 = int(t * SR); n = min(len(x), len(under) - i0); under[i0:i0 + n] += x[:n] * MELG
    a.write(path0, room=(.10, .9), under=under)
    fo = DUR - 2.6; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path0, "-af", f"loudnorm=I=-15:TP=-1.5:LRA=11,afade=t=out:st={fo}:d=2.5", "-ar", str(SR), path], check=True)
MELG = .16

# ---------- 絵（動かない所） ----------
MIN = "bigface/fonts/ZenOldMincho-SemiBold.ttf"; GOT = "bigface/fonts/ZenKakuGothicNew-Medium.ttf"; ENF = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
F = functools.lru_cache(None)(lambda p, s: ImageFont.truetype(p, s))
GOLD, INK, SUB, DIM = (255, 214, 128), (246, 238, 226), (206, 192, 172), (142, 128, 108); DOWN, UP = (112, 164, 214), (232, 122, 88)
XL, XR, PADY, HMAX, RB = 70, 1150, 838, 590.0, 24; DX = (XR - XL) / NB; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
CX, CY, RP = 1540, 512, 172; X = [XL + (i + .5) * DX for i in range(NB)]
MX = [1255 + 570 * i / 7 for i in range(8)]; MYF = lambda m: 985 - (m - 66) * 8.2
def tight(d, xy, s, f, fill, tr=-2, anchor="lm"):
    """字間をつめて書く（カタカナどうしは多め）"""
    kata = lambda c: "ァ" <= c <= "ー"; w = 0; ps = []
    for j, c in enumerate(s):
        ps.append(w); w += d.textlength(c, font=f)
        if j < len(s) - 1: w += tr * (2.6 if kata(c) and kata(s[j + 1]) else 1) * f.size / 60
    x0 = xy[0] - (w / 2 if anchor[0] == "m" else w if anchor[0] == "r" else 0)
    for c, p in zip(s, ps): d.text((x0 + p, xy[1]), c, font=f, fill=fill, anchor="l" + anchor[1])
def trk(d, x, y, s, sz, fill, tr=6, anchor="l"):
    f = F(ENF, sz); w = sum(d.textlength(c, font=f) for c in s) + tr * (len(s) - 1); x -= w / 2 if anchor == "m" else w if anchor == "r" else 0
    for c in s: d.text((x, y), c, font=f, fill=fill, anchor="lm"); x += d.textlength(c, font=f) + tr
def peg(pc, r=RP): a = 2 * math.pi * ((pc - 2) % 12) / 12 - math.pi / 2; return CX + r * math.cos(a), CY + r * math.sin(a)
def mkbg():
    dark = (np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32)); p = T.wood_stack(W, 135, 8, seed=77, gap=3, tones=dark); b = p[..., :3] * p[..., 3:4]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); b = b * (1 - .5 * np.clip(np.hypot((xx - W / 2) / W, (yy - 520) / H) * 1.5 - .25, 0, 1) ** 1.4)[..., None] * .50
    for i in range(NB):                                                     # うしろの柱（はねる高さ）
        q = np.ascontiguousarray(np.rot90(T.wood_stack(int(HT[i]), int(DX) - 30, 1, seed=40 + i, gap=0, tones=(np.array([.80, .62, .42], np.float32), np.array([.64, .45, .28], np.float32))))); T.paste(b, q, int(X[i] - q.shape[1] / 2), int(PADY - q.shape[0]), .22)
    R = 252; sh = np.exp(-(np.clip(np.hypot(xx - CX - 8, yy - CY - 16) - R + 14, 0, None) / 20) ** 2); b *= (1 - .55 * sh)[..., None]   # 円い板（切り株）
    d = np.hypot(xx - CX, yy - CY); rng = np.random.default_rng(5); nz = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 26) * 26; an = np.arctan2(yy - CY, xx - CX)
    rr = d + nz * 2.2 + 5 * np.sin(an * 3 + 1); ring = .5 + .5 * np.sin(rr / 2.9 + 1.6 * np.sin(rr / 21)); c = np.array([.50, .345, .21], np.float32) * (1 - .17 * ring ** 3 + .05 * np.sin(rr / 37))[..., None]
    c *= (1.10 - .22 * (yy - CY + R) / (2 * R))[..., None]; bark = np.clip((d - R + 11) / 2, 0, 1)[..., None]; c = c * (1 - bark) + np.array([.17, .11, .07], np.float32) * bark
    a = np.clip(R - d + .5, 0, 1)[..., None]; b = b * (1 - a) + c * a
    return (np.clip(b, 0, 1) * 255).astype(np.uint8)
PAD = [T.wood_stack(int(DX) - 14, 32, 1, seed=60 + i, gap=0) for i in range(NB)]
def col(i):
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.]); return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
def tint(k): return None if k == 0 else (DOWN if k < 0 else UP)
@functools.lru_cache(None)
def pad(i, k):
    p = PAD[i].copy(); c = tint(k)
    if c: g = p[..., :3].mean(2, keepdims=True) / .62; p[..., :3] = p[..., :3] * .22 + np.clip(np.array(c, np.float32) / 255 * g, 0, 1) * .78
    return pre(p)
def pre(p): return (p[..., :3] * p[..., 3:4] * 255).astype(np.float32), (1 - p[..., 3:4]).astype(np.float32)
def put(im, q, x, y):
    """小さな絵（色×濃さ、1−濃さ）を小数の位置に置く"""
    c, a = q; x0, y0 = math.floor(x), math.floor(y); fx, fy = x - x0, y - y0; h, w = a.shape[:2]
    if fx > .02 or fy > .02:
        M = np.float32([[1, 0, fx], [0, 1, fy]]); c = cv2.warpAffine(c, M, (w + 1, h + 1)); a = cv2.warpAffine(a, M, (w + 1, h + 1), borderValue=1.0)[..., None]; h, w = h + 1, w + 1
    if y0 < 0: c, a, h, y0 = c[-y0:], a[-y0:], h + y0, 0
    r = im[y0:y0 + h, x0:x0 + w]; r[:] = (r * a[:r.shape[0], :r.shape[1]] + c[:r.shape[0], :r.shape[1]]).clip(0, 255).astype(np.uint8)
def glow(im, g, x, y, c, k):
    if k < .01: return
    h, w = g.shape; x0, y0 = int(x - w / 2), int(y - h / 2); r = im[max(0, y0):y0 + h, x0:x0 + w]; gg = g[max(0, -y0):][:r.shape[0], :r.shape[1], None]; r[:] = (r + (255 - r) * gg * (np.array(c, np.float32) / 255 * k)).astype(np.uint8)
SPR = [T.sprite(col(i), RB) for i in range(NB)]; SPRP = [pre(s) for s in SPR]; MSP = pre(T.sprite((226, 224, 232), 15)); GL = T.glow(34); GS = T.glow(15)
def squash(i, k): h, w = SPR[i].shape[:2]; s = cv2.resize(SPR[i], (max(2, round(w / math.sqrt(k))), max(2, round(h * k))), interpolation=cv2.INTER_LINEAR); return pre(s), s.shape
def knots(s): return [mp(2 + q + 60, SC[s][2]) - 60 for q in MAJ]
def text_layer(kind, s, c):
    """文字と動かない印（kind：prev 早見せ／main／end 原曲に戻る周）"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); nm, en, sc, ds = SC[s]
    trk(d, XL, 46, "PACHELBEL  CANON  IN  D", 18, DIM)
    tight(d, (XL, 104), "どこまで音階を変えてもカノンに聞こえる？", F(MIN, 52), GOLD)
    for i in range(NB):
        m0 = TN[c][i]; k = mp(m0, sc) - m0; f = tint(k) or INK; d.text((X[i], PADY + 72), NOTE[(m0 + k) % 12], font=F(GOT, 36), fill=f, anchor="mm")
        if k:
            for j in range(abs(k)): y = PADY + 108 + (j if k < 0 else -j) * 0; x = X[i] + (j - (abs(k) - 1) / 2) * 20; q = 1 if k < 0 else -1; d.polygon([(x - 7, y - 5 * q), (x + 7, y - 5 * q), (x, y + 6 * q)], fill=f)
    d.text((XL, 1030), "玉のはね方は同じまま板の音だけを音階のいちばん近い音に変える", font=F(GOT, 26), fill=SUB, anchor="lm")
    d.text((XR, 1030), f"もとの和音  {CHN[c]}", font=F(GOT, 26), fill=SUB, anchor="rm")
    if kind == "end": return im
    trk(d, 1862, 46, "PREVIEW" if kind == "prev" else f"SCALE  {s + 1:02d}  /  {NS}", 18, DIM, anchor="r")
    fz = 66 if len(nm) <= 8 else 58; tight(d, (CX, 112), nm, F(MIN, fz), INK, tr=-3, anchor="mm"); trk(d, CX, 166, en, 18, GOLD, 5, "m")
    d.text((CX, 212), ds, font=F(GOT, 30), fill=SUB, anchor="mm")
    for pc in range(12):                                                    # 杭と音の名前
        on = (pc - 2) % 12 in sc; x, y = peg(pc, RP + 42); d.text((x, y), NOTE[pc], font=F(GOT, 25), fill=(255, 240, 214) if on else (158, 120, 82), anchor="mm")
    d.text((CX, 1040), "カノンの旋律", font=F(GOT, 22), fill=SUB, anchor="mm")
    return im
def over(base, im): a = np.asarray(im, np.float32); k = a[..., 3:4] / 255; return (base * (1 - k) + a[..., :3] * k).astype(np.uint8)
def ghost(im, s, c, w, al=1.0, r=RP, cx=CX, cy=CY, sh=True):
    p = np.array([(((cx + r * math.cos(a)) * 16), ((cy + r * math.sin(a)) * 16)) for a in s]).round().astype(np.int32)
    if sh: cv2.polylines(im, [p + [32, 72]], True, (38, 24, 14), w, cv2.LINE_AA, 4)
    cv2.polylines(im, [p], True, c, w, cv2.LINE_AA, 4)
ang = lambda pc: 2 * math.pi * (pc - 2) / 12 - math.pi / 2
KN = [[ang(p) for p in knots(s)] for s in range(NS)]; BG = None; BGE = None
def mkend():
    """原曲に戻る周の右側：20の音階の形を、並びのとおりに"""
    im = mkbg0(); pil = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(pil); tight(d, (1535, 104), "原曲からのずれが小さい順に並べた", F(MIN, 38), INK, anchor="mm")
    for s in range(NS):
        x = 1262 + 182 * (s % 4); y = 228 + 172 * (s // 4); cv2.circle(im, (x, y), 50, (74, 50, 31), -1, cv2.LINE_AA); g = min(1, ST[s][0] / ST[-1][0]); c = tuple(int(GOLD[q] + (DOWN[q] - GOLD[q]) * g) for q in range(3))
        ghost(im, KN[0], (118, 90, 60), 1, r=42, cx=x, cy=y, sh=False); ghost(im, KN[s], c, 2, r=42, cx=x, cy=y, sh=False)
        tight(d, (x, y + 70), SC[s][0], F(GOT, 18), INK, tr=-1, anchor="mm"); d.text((x, y + 94), f"{ST[s][0]:.2f}半音", font=F(GOT, 18), fill=SUB, anchor="mm")
    return over(im, pil)
_b0 = None
def mkbg0():
    global _b0
    if _b0 is None:
        b = mkbg(); q = BGP; b2 = b.copy(); b2[230:800, 1240:1840] = q[230:800, 1240:1840]; _b0 = b2
    return _b0.copy()
def setup():
    global BG, BGE, BGP
    BG = mkbg(); dark = (np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32)); p = T.wood_stack(W, 135, 8, seed=77, gap=3, tones=dark); b = p[..., :3] * p[..., 3:4]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    BGP = (np.clip(b * (1 - .5 * np.clip(np.hypot((xx - W / 2) / W, (yy - 520) / H) * 1.5 - .25, 0, 1) ** 1.4)[..., None] * .50, 0, 1) * 255).astype(np.uint8); BGE = mkend()
@functools.lru_cache(12)
def layer(kind, s, c):
    b = (BGE if kind == "end" else BG).copy()
    if kind != "end" and s: ghost(b, KN[0], (126, 94, 62), 2, sh=False)      # 原曲の糸のあと
    if kind != "end":
        sc = SC[s][2]; I = lambda *a: tuple(int(v * 16) for v in a)
        for pc in range(12):                                                # 杭
            x, y = peg(pc); on = (pc - 2) % 12 in sc; q = 9 if on else 5; cv2.circle(b, I(x + 2, y + 4), q * 16, (52, 34, 20), -1, cv2.LINE_AA, 4); cv2.circle(b, I(x, y), q * 16, (236, 206, 140) if on else (92, 62, 38), -1, cv2.LINE_AA, 4)
        n = [mp(m, sc) for m in MEL]                                        # 旋律：原曲の高さ（輪）と、いまの高さ（点）
        cv2.polylines(b, [np.array([I(MX[j], MYF(n[j])) for j in range(8)], np.int32)], False, (112, 98, 80), 2, cv2.LINE_AA, 4)
        for j in range(8): cv2.circle(b, I(MX[j], MYF(MEL[j])), 9 * 16, (128, 112, 90), 2, cv2.LINE_AA, 4); cv2.circle(b, I(MX[j], MYF(n[j])), 6 * 16, tint(n[j] - MEL[j]) or GOLD, -1, cv2.LINE_AA, 4)
    return over(b, text_layer(kind, s, c))
@functools.lru_cache(400)
def num(n, s, kind):
    im = Image.new("RGBA", (620, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = F(GOT, 30); a = "変わった音  "; b = f"{n}"; c = f" / 165"; e = f"      ずれの平均  {ST[s][0]:.2f}半音" if kind == "main" else ""; fb = F(MIN, 50)
    w = d.textlength(a, font=f) + d.textlength(b, font=fb) + d.textlength(c + e, font=f); x = 310 - w / 2
    d.text((x, 48), a, font=f, fill=SUB, anchor="ls"); x += d.textlength(a, font=f); d.text((x, 50), b, font=fb, fill=GOLD, anchor="ls"); x += d.textlength(b, font=fb); d.text((x, 48), c + e, font=f, fill=SUB, anchor="ls"); return np.asarray(im, np.float32)
HT0 = np.array([h[0] for h in HITS])
def frame(fi):
    t = fi / FPS; r, s, c = where(t); tc = t - INTRO; kind = "prev" if r == 0 else ("main" if r <= NS else "end"); im = layer(kind, s, c).copy(); sc = SC[s][2]; tr = tc % CYC if tc >= 0 else 0.0
    es = []; ys = []; ks = []
    for i in range(NB):
        if tc < 0: es.append(9.0); ph = PER[i] / 2 + tc + PER[i] / 2; ys.append(max(0, .5 * G * ph * (PER[i] - ph))) ; ks.append(mp(TN[c][i], sc) - TN[c][i]); continue
        ph = (tc + 1e-6) % PER[i]; es.append(ph); ys.append(.5 * G * ph * (PER[i] - ph)); ks.append(mp(TN[c][i], sc) - TN[c][i])
    dip = [6 * math.exp(-e / .07) * math.sin(math.pi * min(1, e / .14)) if e < .4 else 0.0 for e in es]
    for i in range(NB): put(im, pad(i, ks[i]), X[i] - PAD[i].shape[1] / 2, PADY + dip[i])
    p = np.array([[X[i] * 16, (PADY + dip[i] - ys[i] - RB) * 16] for i in range(NB)]).round().astype(np.int32); cv2.polylines(im, [p], False, (232, 214, 184), 3, cv2.LINE_AA, 4)
    for i in range(NB):
        if es[i] < .6: glow(im, GL, X[i], PADY + 6, tint(ks[i]) or col(i), .34 * math.exp(-es[i] / .15))
        k = 1 - .16 * math.exp(-es[i] / .045) if es[i] < .25 else 1.0; q, sh = (SPRP[i], SPR[i].shape) if k > .995 else squash(i, k); put(im, q, X[i] - sh[1] / 2, PADY + dip[i] - ys[i] - sh[0] + 5)
    if kind != "end":
        # 糸：切りかわった着地から 0.55 秒で、となりの杭へ移る
        rs = (0, 0, 0) if tc < CHL * 2 else where(t - (tr % (CHL * 2) if r == 0 else tr) - .01); u = (tr % (CHL * 2) if r == 0 else tr) / .55; u = T.sstep(0, 1, u); A = [a + (b - a) * u for a, b in zip(KN[rs[1]], KN[s])]; ghost(im, A, (244, 232, 206), 3)
        for i in range(NB):
            if es[i] < .5 and tc >= 0: x, y = peg((TN[c][i] + ks[i]) % 12); glow(im, GS, x, y, (255, 224, 150), .55 * math.exp(-es[i] / .13))
        # 旋律の玉：和音1つに1音。次の点へはねる
        v = (tr % CHL) / CHL if tc >= 0 else 0; j = c; m = MYF(mp(MEL[j], sc)); r2, s2, c2 = where(t + CHL) if tc >= 0 else (r, s, 1)
        if j < 7: x = MX[j] + (MX[j + 1] - MX[j]) * v; y = m + (MYF(mp(MEL[j + 1], SC[s2][2])) - m) * v - 4 * 26 * v * (1 - v)
        else: x = MX[7]; y = m
        if tc >= 0: glow(im, GS, MX[j], m, (255, 224, 150), .5 * math.exp(-(tr % CHL) / .2)); put(im, MSP, x - MSP[1].shape[1] / 2, y - MSP[1].shape[0] / 2 - 10)
        if kind == "main": n = int(np.searchsorted(HT0, tr + 1e-6, "right")); a = num(int(sum(x != 0 for x in ST[s][2][:n])), s, kind); k = a[..., 3:4] / 255; q = im[790:860, CX - 310:CX + 310]; q[:] = (q * (1 - k) + a[..., :3] * k).astype(np.uint8)
    g = min(1, t / .25) * min(1, (DUR - t) / 1.2)
    return im if g >= .999 else (im * max(0, g)).astype(np.uint8)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_canonscale"; os.makedirs(BD, exist_ok=True); print("長さ", round(DUR, 1), "コマ", NF, "早見せ", [SC[p][0] for p in PREV])
    for n, (s, q) in enumerate(zip(SC, ST)): print(n + 1, s[0], round(q[0], 3), q[1], [NOTE[k % 12] for k in knots(n)])
    if cmd == "table": sys.exit()
    if cmd in ("audio", "all"): audio(f"{BD}/a.wav")
    if cmd == "audio": sys.exit()
    setup()
    if cmd == "stills":
        import time
        for n, t in enumerate((.65, 12.3, INTRO + CYC * 1.6, INTRO + CYC * 9 + .25, INTRO + CYC * 12.4, INTRO + CYC * 20.7, INTRO + CYC * 21.5)): Image.fromarray(frame(int(t * FPS))).save(f"{BD}/s{n}.jpg", quality=92)
        z = time.time(); [frame(3000 + q) for q in range(60)]; print("ms/コマ", (time.time() - z) / 60 * 1000); sys.exit()
    out = "output/canonscale_ja.mp4"; ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{BD}/a.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for fi in range(NF): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait(); print("書き出し", out)
