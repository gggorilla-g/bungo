# canonpolesteps.py — カノンのらせん階段（宙に浮いた扇形の板・星空）。12/31 持ち主とのやりとりで形を決めていった：
#   「これ」（細い棒のまわりに板が浮く参考）→「支柱無くしてスケルトンにして綺麗なモデリングで」→「台は扇状にしてもっとユニバース感出して下の台も影もいらない」
#   →「スケルトンの濁り感出さない 遠く行きが感じない」→ 板の面は光を足すだけ（重なっても濁らない）、ふちの線で形を見せる。遠近をつけ、奥の板は小さく暗く。全体をゆっくり回す
#   まねるのは形の考えだけ。色のきまり・音・動きは自前
#   きまり：板1枚＝音1つ。板の幅＝音の長さ、板の色＝音の高さ（高いほど赤、低いほど紫）。1周＝2小節。玉8個が2小節ごとに1個＝2小節おくれで重なるカノン。離れた玉は真上・真下に並ぶ
#   使い方: python3 tools/canonpolesteps.py still out.jpg 秒,秒 / part A B out.mp4（音は canonsteps.py wav と同じ）
import os, sys, math, colorsys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
# 12/31 持ち主「回して下のフレーズまで行きましょう」→ 階段を10節（有名な速い旋律まで）にのばす。玉は3個（原曲どおりの3声）。
# 12/31 持ち主「5玉くらいまでみれるようにしたい」→ 1周の下がり幅をつめて（300→205）、5周ぶんが画面に入るようにする。玉は5個
# 12/31 持ち主「和音で光らせたいのと低音は流しとこうかな」→ 玉が着いた板は、いまのコードの色（5色）で光る。同じ瞬間に着いた玉が多いほど強く光る＝和音がそろう瞬間が見える。低音（通奏低音の8音）は音だけ流す
# 12/31 持ち主「サビ前に終わろうか？」→ 階段は8節まで（有名な速い旋律の手前で終わる。続きは長尺へ）
# 12/31 持ち主「大きい板のところがやっぱ挙動が不自然」「たま4こで」→ 玉は4個。跳ねの重力を強くする（750→1700。長い音でふわっと浮いて見えたのを、高くはっきり跳ぶ形に）
#   階段ぜんたいが玉に合わせて回り（1周＝2小節）、画面は先頭の玉を追って下りる。玉は手前の同じ場所で縦に並んだまま、板のほうが回って上がってくる
# 12/31 持ち主「和音が共通してるからずれても気持ちいいというのを視覚的に見せたい」→ 板の色を「音の高さ」から「その拍のコード」に変える。1周＝2小節なので、同じ向きの板は何周めでも同じコード＝同じ色の柱が縦に通る。
#   玉どうしを結ぶ細い線も、いまのコードの色にする。拍の頭で4個が同じ色の柱の上にまっすぐ並ぶ
# 12/31 持ち主「広いところのバウンドが高すぎるのと紐はいらない」「音色をもう少しマットにしたい」→ 跳ねの高さに上限（HMAX＝46）。玉を結ぶ線はなし。音はやわらかいばちで打つ木の板（woodsoft）にして高い成分を落とす
# 12/31 持ち主「音が割れてる」→ 原因：trendkit の write が山を tanh で丸める。音量をそろえる段で山が上限の1.09倍まで入り、ひずんでいた。小さい音量で書き出して丸めにかからないようにし、あとで山が-2dBになるよう全体を一度だけ持ち上げる（リミッターなし）
# 12/31 持ち主「くぐもりすぎてる」→ 旋律の音色を木琴（rosewood）に戻す。高い成分の落としは -5dB のまま（やわらかい木 woodsoft は元の音がこもっていて、落としを変えても差が出なかった）。MMAT・SHELF で変えられる
# 12/31 持ち主「割れてんだよな」（木琴に戻した版）→ 波そのものに切れや丸めは見つからず。違いは音量の作りで、山だけが高く平均が小さかった（山と平均の差 21.6dB。通ったずらしカノンは17dB）。ずらしカノンと同じ仕上げに合わせる：平均 -17.5dB にそろえ、高い成分 -3dB（4.5kHz）、山はリミッターでおさえる
# 12/31 持ち主「割れてるようなノイズが入ってる」→ 原因：音割れ対策で trendkit の write を小さい音量（16ビット）で書き出し、あとで15dBほど持ち上げていた。消えぎわの音が16ビットの段々に乗ってざらついた。write を通さず、小数のまま合成して最後まで運ぶ
# 12/31 持ち主「揺れてる」→ リミッターが山のたびに全体の音量を引いて戻していた。リミッターをやめ、山が-1dBになるよう全体を一度だけそろえる（平均は小さくなる）
# 12/31 持ち主「もうちょい鉄感だけどアタック感は減らしたい」→ 旋律を鉄の板（kalimba の iron／長い音は ironlong）に。やわらかいばち。低音は木のまま
# 12/31 持ち主「最後は余韻があるように1玉ずつリタイアする感じで回転もゆっくりなったりしたらいい」→ 階段は7節。先頭の玉が弾き終えるころ回転とカメラがゆっくり止まり、残りの玉が1個ずつ下りきって消える
os.environ.setdefault("SNPH", "7"); os.environ.setdefault("SNB", "4")
import canonsteps as S
import trendkit as T, chordwood as C, canonroad as R
from PIL import Image, ImageDraw
# 12/31 持ち主「最後ループできない？」→ 階段を輪にする（7節のあとにまた1節めが続く）。4個めの玉だけは最後まで下りきらず、そのまま次の周の1個めになる。
#   動画の長さ＝10節ぶん（LOOP）。終わりの絵と音が、はじまりの絵と音にそのままつながる
# 長尺（持ち主「ユニバース螺旋版のフルスロー長尺も作って」）：SQ=1.5 SNPH=27 EFPS=30 で曲ぜんぶ・1拍1.5秒。輪の1周は30節＝6分
LAND = bool(os.environ.get('LAND'))
W, H, FPS, NK, NB, P, LEAD, G = (1920 if LAND else S.W), (1080 if LAND else S.H), int(os.environ.get('EFPS', S.FPS)), S.NK, S.NB, S.P, 0.0, 1700.0
LOOP = S.ENT[-1] + S.ONE
R1, R2, RISE, TKN, A0 = 150.0, 315.0, 240.0, 16.0, -math.pi / 2
EL = math.radians(24); SE, CE = math.sin(EL), math.cos(EL); TH = 2 * math.pi * S.TK / P; HT = RISE * TH[-1] / (2 * math.pi)
SC, DIST, CY0 = (.60, 1500.0, 560.0) if LAND else (1.02, 1500.0, 1000.0); CAM = [HT / 2]      # CAM[0]：カメラが見ている高さ
ROT = [0.0, 1.0, 0.0]      # いまの回転角, cos, sin
def cam(x, y, z):      # → (画面x, 画面y, 手前ほど大きい奥行き, 大きさの倍率)
    xr = x * ROT[1] - z * ROT[2]; zr = x * ROT[2] + z * ROT[1]; yy = y - CAM[0]; up = yy * CE - zr * SE; dep = yy * SE + zr * CE; s = DIST / (DIST - dep); return W / 2 + xr * SC * s, CY0 - up * SC * s, dep, s
def proj(x, y, z): a = cam(x, y, z); return a[0], a[1]
THA = TH[:-1]; THB = TH[1:]; THC = (THA + THB) / 2; HK = HT - RISE * THC / (2 * math.pi); RM = (R1 + R2) / 2 + 20
MLO, MHI = int(S.MID.min()), int(S.MID.max())
def tone(m): u = (m - MLO) / max(1, MHI - MLO); return np.array(colorsys.hsv_to_rgb(.78 * (1 - u), .55, 1.0), np.float32)
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.random.RandomState(7); BG = (np.array([.022, .026, .050], np.float32) * (1.0 + .9 * np.clip(1 - np.hypot((xx_ - W / 2) / (1500 if LAND else 900), (yy_ - H * .51) / (900 if LAND else 1300)), 0, 1) ** 2)[..., None]).astype(np.float32)
for (cx_, cy_, rr_, col_) in ([(520, 300, 460, (.030, .012, .050)), (1450, 760, 560, (.008, .028, .045)), (960, 520, 320, (.020, .018, .040))] if LAND else [(300, 520, 420, (.030, .012, .050)), (820, 1300, 520, (.008, .028, .045)), (640, 880, 300, (.020, .018, .040))]):
    BG += np.exp(-(((xx_ - cx_) ** 2 + (yy_ - cy_) ** 2) / (2 * rr_ ** 2)))[..., None] * np.array(col_, np.float32)
for _ in range(900):
    sx, sy, sb = _r.randint(0, W), _r.randint(0, H), _r.uniform(.10, .85) ** 1.6; BG[sy, sx] += sb * np.array([.9, .92, 1.0], np.float32)
    if sb > .40 and 0 < sx < W - 1 and 0 < sy < H - 1: BG[sy - 1:sy + 2, sx - 1:sx + 2] += sb * .28
BG = np.clip(BG, 0, 1).astype(np.float32)
def _mask(pts, closed_line=None, w=2):
    pts = np.array(pts, np.float32); x0, y0 = int(math.floor(pts[:, 0].min())) - 3, int(math.floor(pts[:, 1].min())) - 3; x1, y1 = int(math.ceil(pts[:, 0].max())) + 4, int(math.ceil(pts[:, 1].max())) + 4; a, b, c, d = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if c <= a or d <= b: return None
    m = np.zeros((d - b, c - a), np.uint8); q = [np.round((pts - [a, b]) * 16).astype(np.int32)]
    if closed_line is None: cv2.fillPoly(m, q, 255, cv2.LINE_AA, 4)
    else: cv2.polylines(m, q, closed_line, 255, w, cv2.LINE_AA, 4)
    return a, b, c, d, m.astype(np.float32) / 255
def add(buf, pts, col, al):      # 光を足す（重なっても濁らない）
    r = _mask(pts)
    if r: a, b, c, d, m = r; buf[b:d, a:c] += m[..., None] * (np.asarray(col, np.float32) * al)
def stroke(buf, pts, col, w, al, closed=True):
    r = _mask(pts, closed, w)
    if r: a, b, c, d, m = r; f = (m * al)[..., None]; q = buf[b:d, a:c]; q[:] = q * (1 - f) + np.asarray(col, np.float32) * f
def outline(k):
    da = (THB[k] - THA[k]) * .40; n = max(3, int(da * 2 / math.radians(6)) + 2); aa = np.linspace(-da, da, n); return [(R2, q) for q in aa] + [(R1, q) for q in aa[::-1]], n
OUTL = [outline(k) for k in range(NK)]
def wxz(k, r, q): a = A0 + THC[k] + q; return r * math.cos(a), r * math.sin(a)
CHD = [0, 1, 2, 3, 4, 0, 4, 1]; CCOL = [np.array(c_, np.float32) / 255 * .7 + .3 for c_ in [(76, 154, 236), (76, 208, 32), (176, 98, 236), (236, 106, 100), (212, 136, 32)]]
def plate(buf, k, h, lit, f, cc=None, mult=0.0):      # f：奥行きの明るさ（奥 .35 〜 手前 1）。cc：いまのコードの色、mult：同じ瞬間に着いた玉の割合
    c = CCOL[CHD[int(S.TK[k] / S.Q + 1e-6) % 8]]; pts, n = OUTL[k]; o = [wxz(k, r, q) for r, q in pts]
    top = [proj(x, h, z) for x, z in o]; bot = [proj(x, h - TKN, z) for x, z in o]
    add(buf, top, c, (.17 + lit * .30) * f); add(buf, bot, c, .05 * f)
    if cc is not None and lit > .02: add(buf, top, c * .5 + .5, lit * (.25 + .55 * mult) * f); stroke(buf, top, c * .4 + .6, 4, min(1.0, lit * (.35 + .65 * mult)) * f)
    stroke(buf, bot, c * .8, 1, .40 * f)
    for i in (0, n - 1, n, 2 * n - 1): stroke(buf, [top[i], bot[i]], c * .9, 1, .55 * f, False)
    stroke(buf, top, c * .45 + .55, 2 if f > .6 else 1, min(1.0, (.80 + lit * .2) * f + .05))
def ball(tau, wrap=False):      # (x, z, 玉の底の高さ, 着地からの秒, 影の高さ, 濃さ)
    def at(th, r): a = A0 + th; return r * math.cos(a), r * math.sin(a)
    if tau < 0: e = -tau; x, z = at(THC[0] - .5 * e, RM + 320 * e); return x, z, HK[0] + .5 * G * (.5 * e + e * e), 9.0, None, max(0.0, min(1.0, (.45 - e) / .2))
    if tau >= S.ONE: e = tau - S.ONE; x, z = at(THC[-1] + .5 * e, RM + 70 * e); y = HK[-1] + .5 * G * .2 * e - .5 * G * e * e; return x, z, y, 9.0, None, max(0.0, min(1.0, 1 - e / .9))
    j = min(NK - 1, int(np.searchsorted(S.TK, tau, "right")) - 1); e = tau - S.TK[j]; D = S.DUR[j]; u = e / D; tn = THC[j + 1] if j + 1 < NK else (THC[0] + TH[-1] if wrap else THC[j]); hn = HK[j + 1] if j + 1 < NK else (HK[0] - HT if wrap else HK[j]); x, z = at(THC[j] + (tn - THC[j]) * u, RM)
    return x, z, HK[j] + (hn - HK[j]) * u + 4 * min(G * D * D / 8, HMAX) * u * (1 - u), e, HK[j] + (hn - HK[j]) * u, 1.0
HMAX = float(os.environ.get('HMAX', '46'))
SPR = T.sprite((244, 240, 232), 26); DMAX = R2 * CE + 2.2 * RISE * SE
# 12/31 持ち主「最初は球が動くようにして一定まできたらかめらがうごくようにします」→ はじめは階段もカメラも止まっていて、玉が回りながら下りる。
#   先頭の玉が画面の下のほう・手前に来た時（T0＝3.45周め）から、階段が回りはじめ、カメラが玉を追って下りる（切りかわりは0.8秒ほどでなめらかに）
T0 = (2 + (math.pi / 2 - .30 - A0) / (2 * math.pi) % 1.0) * P
# 12/31 持ち主「ユニバースショートはキャプションつけていい。カウントダウンはいらない」→ 上に1行ずつ。読点・体言止め・助詞止め・擬人化なし。長尺（SNPH が7でない）では出さない
from PIL import ImageFont
FCAP = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bigface", "fonts", "ZenOldMincho-SemiBold.ttf"), 54)
# 12/31 持ち主「ユニバースのキャプションはもはや英語でいいよ」「英語のカウントでもいい」→ 英語に。4個そろうまでの秒数を小さく添える
# 12/31 持ち主「キャプションはもう少し二段とかでキレイに文字組みして」→ 2段組み：上は小さい大文字を字間をあけて、下は大きく。間に細い線
FCAP = S.fser(62); FSUB = S.fser(27); FCNT = S.fser(24)
CAPS = [(.6, 5.2, "EACH COLOR IS", "a chord"), (6.2, 11.0, "SAME DIRECTION", "same color"), (11.8, 16.8, "EVERY TWO BARS", "a new marble enters"), (18.0, 24.0, "FOUR MARBLES", "four different notes"), (24.6, 31.0, "YET ALL FOUR SIT ON", "the same color"), (31.6, 38.6, "SO THE SHIFTED MELODIES", "still fit together"), (41.0, 47.0, "AFTER 14 BARS", "each marble leaves"), (52.2, 57.1, "THE LAST ONE", "becomes the first")] if (S.NPH == 7 and not os.environ.get("NOCAP")) else []
def _spaced(dr, cx, y, tx, font, fill, sp):
    ws = [dr.textlength(ch, font=font) for ch in tx]; x = cx - (sum(ws) + sp * (len(tx) - 1)) / 2
    for ch, w_ in zip(tx, ws): dr.text((x, y), ch, font=font, fill=fill, anchor="ls"); x += w_ + sp
def _sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
_tg = np.arange(0, LOOP + 1e-9, 1 / 240); _sp = _sm((_tg - (T0 - .9)) / 1.8) - _sm((_tg - (T0 + S.ONE - .52 * P)) / (1.04 * P)); _TT = np.concatenate([[0], np.cumsum((_sp[1:] + _sp[:-1]) / 2) / 240]); _TT = T0 + _TT * (S.ONE / _TT[-1])
def frame(fi):
    t = fi / FPS - LEAD; tt = float(np.interp(t, _tg, _TT)); a = math.pi / 2 - .30 - (A0 + 2 * math.pi * tt / P); ROT[0], ROT[1], ROT[2] = a, math.cos(a), math.sin(a); CAM[0] = HT - RISE * tt / P + RISE * 1.5; buf = BG.copy(); lit = np.zeros(NK); dip = np.zeros(NK); litg = np.zeros(NK); dipg = np.zeros(NK)
    for i in range(NB):
        e = (t - S.ENT[i]) - S.TK[:-1]; f = (e >= 0) & (e < .9); lit = np.maximum(lit, np.where(f, np.exp(-np.maximum(e, 0) / .22), 0)); dip += np.where(f, 6 * np.exp(-np.maximum(e, 0) / .13) * np.cos(2 * np.pi * e / .26), 0)
    e = (t + LOOP - S.ENT[-1]) - S.TK[:-1]; f = (e >= 0) & (e < .9); litg = np.where(f, np.exp(-np.maximum(e, 0) / .22), 0); dipg = np.where(f, 6 * np.exp(-np.maximum(e, 0) / .13) * np.cos(2 * np.pi * e / .26), 0)
    items = []; cc = CCOL[CHD[int(max(t, 0) / S.Q + 1e-6) % 8]]; land = {}; mult = np.zeros(NK)
    for i in range(NB):
        tau = t - S.ENT[i]
        if 0 <= tau < S.ONE: j = min(NK - 1, int(np.searchsorted(S.TK, tau, 'right')) - 1); land.setdefault(int(round((t - (tau - S.TK[j])) / .02)), []).append(j)
    for js in land.values():
        for j in js: mult[j] = len(js) / NB
    for cy in (-1, 0, 1):
        for k in np.nonzero(np.abs(HK - cy * HT - CAM[0]) < 2.3 * RISE)[0]: x, z = wxz(k, RM, 0); items.append((cam(x, HK[k] - cy * HT, z)[2], 0, (int(k), cy)))
    for i in range(NB):
        tau = t - S.ENT[i]
        if tau < -.45 or tau > S.ONE + .95: continue
        x, z, y, e, gh, al = ball(tau, i == NB - 1); items.append((cam(x, y, z)[2] + 8, 1, (x, z, y, e, gh, al)))
    for dep, kind, d in sorted(items, key=lambda q: q[0]):
        f = .35 + .65 * min(1, max(0, (dep + DMAX) / (2 * DMAX)))
        if kind == 0: k, cy = d; hh = HK[k] - cy * HT; l_, d_, m_ = (lit[k], dip[k], mult[k]) if cy == 0 else (litg[k], dipg[k], 1 / NB) if cy == -1 else (0.0, 0.0, 0.0); plate(buf, k, hh - d_, l_, f * min(1.0, max(0.0, (2.3 * RISE - abs(hh - CAM[0])) / (.5 * RISE))), cc, m_)
        else:
            x, z, y, e, gh, al = d; X, Y, _, s = cam(x, y + 23 / SC, z); sz = max(8, int(round(46 * SC / 1.02 * s)))
            sp = cv2.resize(SPR, (sz, sz), interpolation=cv2.INTER_AREA)
            if 0 <= e < .2: kq = 1 - .17 * math.exp(-e / .045); sp = C.squash(sp, kq); Y += sz * (1 - kq) * .3
            T.blit(buf, sp, X, Y, al * (.55 + .45 * f))
    img = Image.fromarray(T.to_frame(np.clip(buf, 0, 1), None, grain=(None if LAND else fi))); dr = ImageDraw.Draw(img, "RGBA")
    for a_, b_, t1, t2 in CAPS:
        if a_ <= t <= b_: al = int(255 * min(1, (t - a_) / .3, (b_ - t) / .3)); _spaced(dr, W / 2, 292, t1, FSUB, (206, 204, 222, al), 7); dr.line([(W / 2 - 34, 312), (W / 2 + 34, 312)], fill=(206, 204, 222, int(al * .55)), width=1); dr.text((W / 2, 386), t2, font=FCAP, fill=(244, 242, 248, al), anchor="ms", stroke_width=2, stroke_fill=(8, 10, 22, int(al * .7)))
    if CAPS and .3 < t < S.ENT[-1]: al = int(255 * min(1, (t - .3) / .3, (S.ENT[-1] - t) / .3)); _spaced(dr, W / 2, 446, f"ALL {NB} MARBLES IN {int(math.ceil(S.ENT[-1] - t))}", FCNT, (170, 168, 190, al), 5)
    dr.text((W / 2, 1030 if LAND else 1720), f"{NB} MARBLES  ·  TWO BARS APART  ·  ALWAYS ON THE SAME CHORD", font=S.F3, fill=(230, 228, 235, 255), anchor="mm"); return np.asarray(img)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "still":
        for n, q in enumerate(sys.argv[3].split(",")): cv2.imwrite(sys.argv[2].replace(".jpg", f"_{n}.jpg"), frame(round((float(q) + LEAD) * FPS))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    if c == "part":
        import subprocess
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), int(sys.argv[3])): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait()
    if c == "wav":      # 音：カノン坂・ずらしカノンと同じ作り（木琴。長い音だけ余韻の長い板）＋通奏低音を小さく。12/31 持ち主「音が微妙」→ ガラス・石・カリンバをやめて、これまで通ってきた音に戻す
        import subprocess, soundfile as sf; END = S.ENT[-1] + S.ONE; MMAT = os.environ.get("MMAT", "iron"); SHELF = os.environ.get("SHELF", "-3"); K = T.K; SR = T.SR; N = int(SR * (END + 4))
        def synth(evs):
            st = np.zeros((N, 2), np.float32)
            for n, (t_, m, vel, pan, mt) in enumerate(sorted(evs, key=lambda e: (e[0], e[1]))):
                x = K.knock(m, vel, mt, n % 7); a0 = int(t_ * SR); k = min(len(x), N - a0)
                if k > 0: st[a0:a0 + k, 0] += x[:k] * math.cos(pan * math.pi / 2) * vel; st[a0:a0 + k, 1] += x[:k] * math.sin(pan * math.pi / 2) * vel
            return K.room(st, .07, .7)
        mel = synth([(S.ENT[i] + float(S.TK[k]), int(S.MID[k]), (.70 if S.DUR[k] >= S.Q * .5 else .58 if S.DUR[k] >= S.Q * .25 else .50), .35 + .3 * i / max(1, NB - 1), ((MMAT + "long") if S.DUR[k] >= S.Q * .99 else MMAT)) for i in range(NB) for k in range(NK)])
        bas = synth([(n * S.Q, [50, 45, 47, 42, 43, 38, 43, 45][n % 8], .7, .5, "rosewoodlong") for n in range(int(round(END / S.Q)))])
        rm_ = lambda z: float(np.sqrt((z[np.abs(z).max(1) > 1e-4] ** 2).mean()))
        sf.write(sys.argv[2] + ".m.wav", mel / rm_(mel) * .13, SR, subtype="FLOAT"); sf.write(sys.argv[2] + ".b.wav", bas / rm_(bas) * float(os.environ.get("BRMS", ".05")), SR, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", sys.argv[2] + ".m.wav", "-i", sys.argv[2] + ".b.wav", "-filter_complex", f"[0:a]highshelf=f=4500:g={SHELF}[m];[m][1:a]amix=inputs=2:normalize=0", "-c:a", "pcm_f32le", sys.argv[2] + ".x.wav"], check=True)
        import soundfile as sf; x, sr = sf.read(sys.argv[2] + ".x.wav"); n_ = int(round(LOOP * sr)); tail = x[n_:n_ + n_]; x = x[:n_].copy(); x[:len(tail)] += tail; x = x * (.89 / np.abs(x).max()); sf.write(sys.argv[2] + ".x.wav", x, sr, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", sys.argv[2] + ".x.wav", "-af", "volume=1.0", "-c:a", "pcm_s24le", sys.argv[2]], check=True); os.remove(sys.argv[2] + ".x.wav")
        if not os.environ.get("KEEP"): os.remove(sys.argv[2] + ".m.wav"); os.remove(sys.argv[2] + ".b.wav")
