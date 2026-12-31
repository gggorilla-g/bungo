# canonrace.py — カノンの脱落レース（縦長）。12/31 持ち主「たまがおっこちるレース×カノンとかいけそう。欠けても綺麗という」「ランダムに並んでいていい感じのパートが終わった時に脱落するとか」「（有名なところを）入れたい そこからスタートしたい」
#   きまり：レーン5本・玉5個。原曲でいちばん有名な速い旋律が鳴っている瞬間の並びから始める（玉0がその節、玉1は2小節前の節、…玉4は8小節前の節＝2小節ずつ後ろを追うカノン）
#           玉は同じ速さで進み、板の長さ＝音の長さ。どの玉がどのレーンかと、レーンの長さ（2小節の倍数）は乱数で決める（SEED）。レーンが尽きた玉は落ちる＝落ちるのは必ず旋律の区切り
#           最後の1個は13節ぶん（59.8秒）弾く。画面は玉を追って進み、先の板は手前（画面の下）から現れる
#   使い方: python3 tools/canonrace.py still out.jpg 秒,秒 / part A B out.mp4 / wav out.wav / info      環境変数 SEED（既定1）
import os, sys, math, random
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import trendkit as T, chordwood as C, canonroad as R, canonfull as F
cv2.setNumThreads(1)
W, H, FPS = 1080, 1920, 60; Q = float(os.environ.get('RQ', '.9')); P = 8 * Q; NB = 5; TOP = 8; NPH = int(os.environ.get('RN', '8'));      # 12/31 持ち主「あと早すぎるし」→ 1拍 .575秒 → .9秒（長尺と同じ速さ）。60秒に入るのは8節
LEAD = .35; DUR_ALL = NPH * P
SEED = int(os.environ.get("SEED", "1")); rnd = random.Random(SEED)
GAP = 2 if NPH >= 12 else 1
while True:      # 落ちる節：4つ。早すぎず（2節め以降）、間は GAP 節以上あける
    cuts = sorted(rnd.sample(range(3 if NPH >= 12 else 2, NPH - (1 if NPH >= 12 else 0)), 4))
    if all(b - a >= GAP for a, b in zip(cuts, cuts[1:])): break
LENS = cuts + [NPH]; rnd.shuffle(LENS); LANE = list(range(NB)); rnd.shuffle(LANE)      # LENS[b]：玉bのレーンの長さ（節）。LANE[b]：玉bのレーン（0〜4、左から）
VEL = 250 * .6 / Q; G = 2400 * (.6 / Q) ** 2; RB = 24.0; LW = 150.0; SL = .10; TH = 26.0      # 12/31 持ち主が「穴が増えていく床」（gaps.py、11/30）の画面を見せて「こんくらいの感じじゃ無い？」→ レーンをすきまなく並べた1枚のタイルの床にする。尽きたレーンは穴
EL = math.radians(47); SE, CE = math.sin(EL), math.cos(EL); DD, FF, CYS = 1700.0, 1700.0, 1230.0      # 12/31 持ち主「こっちから向こうに行くようなボールのイメージ」→ カメラは玉のうしろ。レーンは奥へのび、玉は向こうへ進む
_ALL = F.notes(Q); PAL = [np.array(c, np.float32) for c in [(.90, .84, .70), (.80, .72, .57)]]      # タイルはアイボリー。2小節のまとまりごとに少しだけ色を変える
def klen(m): return LW - 5
GAPF = float(os.environ.get('GAPF', '.2'))
class Ball: pass
BL = []
for b in range(NB):
    o = Ball(); sp = TOP - b; t0 = sp * P; ns = [n for n in _ALL if t0 - 1e-6 <= n[0] < t0 + LENS[b] * P - 1e-6]; o.n = len(ns)
    o.tk = np.array([n[0] - t0 for n in ns] + [LENS[b] * P]); o.dur = np.array([n[1] for n in ns]); o.mid = np.array([n[3] for n in ns]); o.ph = np.array([int((n[0] + 1e-6) / P) for n in ns]); o.x = (LANE[b] - 2) * LW; o.end = LENS[b] * P
    _a = VEL * o.tk[:-1]; _b = VEL * o.tk[1:]; o.za = _a + GAPF * (_b - _a); o.zb = _b - GAPF * (_b - _a);      # 12/31 持ち主「板の間開けて落ちるか落ちないかみたいなスリル感にしたら」→ タイルは音の長さの6割だけ。残りはすきま（長い音ほど広いすきまを跳びこえる） o.zc = (o.za + o.zb) / 2; o.h = -SL * o.zc; o.col = C.col(12.0 * ((b * 2) % NB) / NB); o.spr = T.sprite(o.col, 26); o.tex = []
    for k in range(o.n):
        u = min(1, max(0, (o.mid[k] - 55) / 31)); tone = (PAL[o.ph[k] % len(PAL)] * (.88 + .16 * u)).astype(np.float32); hw = klen(o.mid[k]) / 2
        bd = T.wood_stack(max(8, int(hw * 2)), max(8, int(o.zb[k] - o.za[k])), 1, seed=200 + b * 1000 + k, gap=0, tones=(tone, tone * .90)); bd = (bd[..., :3] * bd[..., 3:4] + tone * .9 * (1 - bd[..., 3:4])).astype(np.float32); o.tex.append((bd, tone, hw))
    BL.append(o)
def proj(x, y, z, t):      # 玉の列を追うカメラ。zr・yr は「いま玉がいるところ」からの差
    zr = VEL * t - z; yr = y + SL * VEL * t; s = FF / (DD - yr * SE - zr * CE); return W / 2 + x * s, CYS - (yr * CE - zr * SE) * s, s
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); dd_ = np.hypot((xx_ - W / 2) / 800, (yy_ - 1000) / 1150); BG = (np.array([.17, .115, .08], np.float32) * (np.clip(1.08 - dd_, .18, 1) ** 1.7)[..., None]).astype(np.float32)
VEIL = (np.clip((yy_ - 470) / 230, 0, 1) ** 1.3)[..., None].astype(np.float32)
def quad(buf, pts, col=None, tex=None, al=1.0):
    pts = np.array(pts, np.float32); x0, y0 = int(math.floor(pts[:, 0].min())) - 1, int(math.floor(pts[:, 1].min())) - 1; x1, y1 = int(math.ceil(pts[:, 0].max())) + 2, int(math.ceil(pts[:, 1].max())) + 2; a, b, c, d = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if c <= a or d <= b: return
    q = pts - [a, b]; m = np.zeros((d - b, c - a), np.uint8); cv2.fillConvexPoly(m, np.round(q * 16).astype(np.int32), 255, cv2.LINE_AA, 4); f = (m.astype(np.float32) / 255 * al)[..., None]; r = buf[b:d, a:c]
    if tex is not None:
        bh, bw = tex.shape[:2]; M = cv2.getPerspectiveTransform(np.float32([[0, 0], [bw, 0], [bw, bh], [0, bh]]), q.astype(np.float32)); wp = cv2.warpPerspective(tex, M, (c - a, d - b), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); r[:] = r * (1 - f) + wp * (col if col is not None else 1.0) * f
    else: r[:] = r * (1 - f) + np.asarray(col, np.float32) * f
def ball(o, tau):      # (x, 玉の底の高さ, z, 濃さ, 着地からの秒, 影の高さ)
    if tau < 0: return o.x, o.h[0] + .5 * G * tau * tau, o.zc[0], 1.0, 9.0, o.h[0]
    j = min(o.n - 1, int(np.searchsorted(o.tk, tau, "right")) - 1); e = tau - o.tk[j]
    if j == o.n - 1 and tau >= o.end:      # レーンが尽きた：前へ跳んで落ちる
        e2 = tau - o.end; y = o.h[j] + .5 * G * .12 * e2 - .5 * G * e2 * e2; return o.x, y, o.zc[j] + VEL * e, max(0.0, min(1.0, 1 - e2 / .9)), 9.0, None
    D = o.dur[j]; u = e / D; z = o.zc[j] + ((o.zc[j + 1] if j + 1 < o.n else o.zc[j] + VEL * D) - o.zc[j]) * u; hn = o.h[j + 1] if j + 1 < o.n else o.h[j] - SL * VEL * D; return o.x, o.h[j] + (hn - o.h[j]) * u + .5 * G * e * (D - e), z, 1.0, e, o.h[j] + (hn - o.h[j]) * u
def frame(fi):
    t = fi / FPS - LEAD; buf = BG.copy(); zc = VEL * t; items = []
    for b, o in enumerate(BL):
        e = t - o.tk[:-1]; ks = np.nonzero((o.zb > zc - 150) & (o.za < zc + 4200))[0]      # 通りすぎたタイルは手前のふちで消える
        for k in ks: items.append((o.za[k], b, k, e[k]))
    for za, b, k, e in sorted(items, reverse=True):      # 奥から手前へ
        o = BL[b]; bd, tone, hw = o.tex[k]; dip = 9 * math.exp(-e / .13) * math.cos(2 * math.pi * e / .26) if 0 <= e < .9 else 0.0; h = o.h[k] - dip; zA, zB = o.za[k], o.zb[k]; pr = lambda x, y, z: proj(x, y, z, t)[:2]
        if DD - (h + SL * VEL * t) * SE - (zc - zA) * CE < 400: continue
        sg = 0
        if sg: quad(buf, [pr(o.x + sg * hw, h, zA), pr(o.x + sg * hw, h, zB), pr(o.x + sg * hw, h - TH, zB), pr(o.x + sg * hw, h - TH, zA)], tone * .34)
        quad(buf, [pr(o.x - hw, h, zA), pr(o.x + hw, h, zA), pr(o.x + hw, h - TH, zA), pr(o.x - hw, h - TH, zA)], tone * .52)
        lit = .46 * math.exp(-e / .2) if 0 <= e < .7 else 0.0; quad(buf, [pr(o.x - hw, h, zA), pr(o.x + hw, h, zA), pr(o.x + hw, h, zB), pr(o.x - hw, h, zB)], tex=bd, col=(1 + lit * (.6 + .8 * np.array(o.col, np.float32) / 255)))
    for b, o in sorted(enumerate(BL), key=lambda q: q[1].x * 0):
        if t > o.end + 1.0: continue
        x, y, z, al, e, gh = ball(o, t)
        if al <= 0: continue
        X, Y, s = proj(x, y + RB, z, t)
        if gh is not None: gx, gy, gs = proj(x, gh, z, t); hh = max(0, y - gh); R.shade(buf, gx + 2, gy + 1, (13 + hh * .09) * gs, .42 * al / (1 + hh / 45))
        sz = max(4, int(round(o.spr.shape[0] * s * RB / 26))); sp = cv2.resize(o.spr, (sz, sz), interpolation=cv2.INTER_AREA)
        if 0 <= e < .2: k = 1 - .17 * math.exp(-e / .045); sp = C.squash(sp, k); Y += sz * (1 - k) * .3
        T.blit(buf, sp, X, Y, al)
    buf = BG + (buf - BG) * VEIL
    for b, o in enumerate(BL):      # 下の箱：落ちた玉がレーンの順に入る。12/31 持ち主「最後球落として欲しい」→ 最後の1個も弾き終えたら落ちて箱に入る（動画は57.6秒＋1.3秒）
        cx = W / 2 + (LANE[b] - 2) * 128; cv2.rectangle(buf, (int(cx - 54), 1560), (int(cx + 54), 1668), (.095, .075, .06), -1, cv2.LINE_AA); cv2.rectangle(buf, (int(cx - 54), 1560), (int(cx + 54), 1668), (.30, .24, .18), 2, cv2.LINE_AA)
        if t > o.end + .7: a_ = min(1.0, (t - o.end - .7) / .25); sp = cv2.resize(o.spr, (72, 72), interpolation=cv2.INTER_AREA); T.blit(buf, sp, cx, 1614, a_)      # 通りすぎた板は奥で闇にとける（上の文字に重ならないように）
    a = T.to_frame(np.clip(buf, 0, 1), None, grain=fi)
    from PIL import Image, ImageDraw
    img = Image.fromarray(a); d = ImageDraw.Draw(img, "RGBA"); last = sorted(LENS)[-2] * P; left = last - t      # 画面の日本語はカウントダウンだけ：最後の1個になるまで
    if False:      # 12/31 持ち主「最後の1個までみたいなカウントダウンいらないかも」→ 出さない
        al = int(255 * min(1, max(0, (left + 1.0)))) if left < 0 else 255; n = str(max(0, int(math.ceil(left)))); s1, s3 = "最後の1個まであと", "秒"; w = d.textlength(s1, font=F1) + d.textlength(n, font=F2) + d.textlength(s3, font=F1) + 16; x = W / 2 - w / 2
        d.text((x, 330), s1, font=F1, fill=(236, 226, 205, al), anchor="ls"); x += d.textlength(s1, font=F1) + 8; d.text((x, 330), n, font=F2, fill=(222, 186, 110, al), anchor="ls"); x += d.textlength(n, font=F2) + 8; d.text((x, 330), s3, font=F1, fill=(236, 226, 205, al), anchor="ls")
    d.text((W / 2, 384), "FIVE BALLS  ·  ONE CANON  ·  LAST ONE STANDING", font=F3, fill=(170, 158, 140, 255), anchor="mm"); return np.asarray(img)
from PIL import ImageFont
def fser(sz, path="/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"):
    i = next((i for i in range(8) if "JP" in " ".join(ImageFont.truetype(path, 20, index=i).getname())), 0); return ImageFont.truetype(path, sz, index=i)
F1, F2, F3 = fser(46), fser(92), fser(24, "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc")
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info": print("SEED", SEED, "玉→レーン", LANE, "レーンの長さ（節）", LENS, "落ちる秒", [round(l * P, 1) for l in sorted(LENS)])
    if c == "still":
        for n, q in enumerate(sys.argv[3].split(",")): cv2.imwrite(sys.argv[2].replace(".jpg", f"_{n}.jpg"), frame(round((float(q) + LEAD) * FPS))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    if c == "part":
        import subprocess
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
    if c == "wav":
        a = T.Audio(DUR_ALL + LEAD + 3, mat="rosewood", max_same=8, window=.012)
        for b, o in enumerate(BL):
            for k in range(o.n): a.note(LEAD + float(o.tk[k]), int(o.mid[k]), vel=(.70 if o.dur[k] >= Q * .5 else .58 if o.dur[k] >= Q * .25 else .50), pan=.5 + .3 * (LANE[b] - 2) / 2, mat="rosewood")
        a.write(sys.argv[2], room=(.07, .7), under=None, target_rms=.13)
