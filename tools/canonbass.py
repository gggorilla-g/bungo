# canonbass.py — 坂のカノンに4つ目の玉（低音）を足す試作。12/30 持ち主「カノンはカノンがいい…4つの玉か」「1で試作」
#   きまりは坂と同じ：玉は同じ速さ（1秒250）、板の長さ＝音の長さ、板の幅＝音の高さ（広いほど低い）。
#   低音は原曲どおり 8つの4分音符（レ ラ シ ファ♯ ソ レ ソ ラ）をくり返すだけなので、道は坂にならず輪になる。
#   同じきまりで作ると、1周は 150×8＝1200、半径は約191。板は幅144〜235で、坂のどの板より広い。
#   使い方: python3 tools/canonbass.py audio out.wav / still out.png [秒]
import os, sys, math, types
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "canonbowl.py")).read()
assert "CYS = 2600.0, 2130.0, 1010.0" in src
# 12/30 持ち主「なんか離れてるのは違う気がする」→ 低音の輪を坂のまん中に置く。
#   輪は外の半径が約308なので、坂のいちばん内側がそれより外で終わるよう、坂の始まりの半径を 477→600 に広げる（板の並び・傾きのきまりは同じ）。全体が入るよう少し引く
assert "ROUT, PIT, VEL, HT, RB, G = 477.0," in src
src = src.replace("ROUT, PIT, VEL, HT, RB, G = 477.0,", "ROUT, PIT, VEL, HT, RB, G = 600.0,")
src = src.replace("CYS = 2600.0, 2130.0, 1010.0", "CYS = 2600.0, 1740.0, 1000.0")
# 坂のショートの文字（「同じ木琴の坂に…」など）は出さない。日本語はカウントダウンだけにする決まり
assert "return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)" in src
src = src.replace("return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)", "return T.to_frame(np.clip(buf, 0, 1), None, grain=fi)")
M = types.ModuleType("cb"); M.__file__ = os.path.join(HERE, "canonbowl.py"); exec(compile(src.split('if __name__ == "__main__":')[0], "canonbowl.py", "exec"), M.__dict__)
import trendkit as T
Q, W, H = M.Q, M.W, M.H
BASS = [50, 45, 47, 42, 43, 38, 43, 45]                    # レ3 ラ2 シ2 ファ♯2 ソ2 レ2 ソ2 ラ2
LEAD = 8 * Q                                               # 原曲どおり、低音が2小節先に始まる
ENT = [LEAD + e for e in M.ENT]                            # 3声の入り
END = ENT[2] + M.ONE
RM = M.VEL * Q * 8 / (2 * math.pi); ZC, Y0 = 0.0, 40.0   # 輪の半径と置き場所（坂の手前）
GAP = math.radians(2.2)
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
def fser(sz):
    i = next((i for i in range(8) if "JP" in " ".join(ImageFont.truetype(SERIF, 20, index=i).getname())), 0); return ImageFont.truetype(SERIF, sz, index=i)

def audio(path):
    a = T.Audio(END + 3, mat="rosewood", max_same=8, window=.012); P = .5
    nb = int(math.ceil((END - .01) / Q))
    for i in range(nb): a.note(P + i * Q, BASS[i % 8], vel=.62, pan=.5, mat="rosewood")
    for b in range(3):
        for k in range(M.NK): a.note(P + ENT[b] + M.TK[k], int(M.MID[k]), vel=(.70 if M.DUR[k] >= Q * .5 else .58 if M.DUR[k] >= Q * .25 else .50), pan=(.36, .5, .64)[b], mat="rosewood")
    a.write(path, room=(.07, .7), under=None, target_rms=.13)

def ring_xy(ang, r): return (r * math.sin(ang), ZC - r * math.cos(ang))     # 角度0が奥。時計まわり
def P3(x, y, z): X, Y, s = M.proj(x, y, z); return (float(X), float(Y))
def still(path, t=11.4):
    fr = M.frame(int(round(max(0.0, t - LEAD) * M.FPS))) if t >= LEAD else M.frame(0)
    img = Image.fromarray(np.asarray(fr)).convert("RGBA"); ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    S2 = lambda p: (p[0] * 2, p[1] * 2)
    planks = []
    for k in range(8):
        a0, a1 = k * math.pi / 4 + GAP, (k + 1) * math.pi / 4 - GAP; w = M.klen(BASS[k]); planks.append((k, a0, a1, RM - w / 2, RM + w / 2))
    kcur = int(t / Q) % 8; u = (t / Q) % 1.0
    for k, a0, a1, r0, r1 in sorted(planks, key=lambda p: ring_xy((p[1] + p[2]) / 2, RM)[1]):
        dip = 7 * math.exp(-u * 5) * math.cos(u * 14) if k == kcur else 0.0; y = Y0 - dip
        tone = .80 + .20 * (BASS[k] - 38) / 12; base = np.array((.52, .36, .23)) * tone
        aa = np.linspace(a0, a1, 14)
        am = (a0 + a1) / 2
        # 側面（カメラ側を向く辺だけ）
        if math.cos(am) < 0:    # 手前の板：外の辺が見える
            d.polygon([S2(P3(*ring_xy(a, r1)[:1], y, ring_xy(a, r1)[1])) for a in aa] + [S2(P3(ring_xy(a, r1)[0], 0, ring_xy(a, r1)[1])) for a in aa[::-1]], fill=tuple(int(c * 255 * .55) for c in base) + (255,))
        else:                   # 奥の板：内の辺が見える
            d.polygon([S2(P3(ring_xy(a, r0)[0], y, ring_xy(a, r0)[1])) for a in aa] + [S2(P3(ring_xy(a, r0)[0], 0, ring_xy(a, r0)[1])) for a in aa[::-1]], fill=tuple(int(c * 255 * .50) for c in base) + (255,))
        for end_a in (a0, a1):  # 板の切り口
            if (math.sin(end_a) * (1 if end_a == a0 else -1)) > 0: continue
            q = [P3(ring_xy(end_a, r0)[0], y, ring_xy(end_a, r0)[1]), P3(ring_xy(end_a, r1)[0], y, ring_xy(end_a, r1)[1]), P3(ring_xy(end_a, r1)[0], 0, ring_xy(end_a, r1)[1]), P3(ring_xy(end_a, r0)[0], 0, ring_xy(end_a, r0)[1])]
            d.polygon([S2(p) for p in q], fill=tuple(int(c * 255 * .42) for c in base) + (255,))
        # 天面：木目として細い帯に分ける（帯は板の長さの向き）
        NS = 22; rng = np.random.RandomState(100 + k)
        for i in range(NS):
            ra, rb = r0 + (r1 - r0) * i / NS, r0 + (r1 - r0) * (i + 1) / NS + .6; g = 1.0 + (rng.rand() - .5) * .16 + (.06 if k == kcur else 0) * math.exp(-u * 3)
            col = tuple(int(min(255, c * 255 * g)) for c in base) + (255,)
            d.polygon([S2(P3(ring_xy(a, ra)[0], y, ring_xy(a, ra)[1])) for a in aa] + [S2(P3(ring_xy(a, rb)[0], y, ring_xy(a, rb)[1])) for a in aa[::-1]], fill=col)
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    # 低音の玉：板のまん中からまん中へ、1拍ごとに跳ぶ
    ac = lambda k: (k + .5) * math.pi / 4; a = ac(kcur) + u * math.pi / 4; hb = M.G * (Q / 2) ** 2 / 2 * 4 * u * (1 - u)
    bx, bz = ring_xy(a, RM); X, Y, s = M.proj(bx, Y0 + M.RB + hb, bz); sx, sy, _ = M.proj(bx, Y0 + 1, bz)
    d = ImageDraw.Draw(img, "RGBA"); r = M.RB * s
    d.ellipse([sx - r * 1.0, sy - r * .55, sx + r * 1.0, sy + r * .55], fill=(20, 14, 10, int(110 * max(.25, 1 - hb / 140))))
    sp = T.sprite((128, 168, 204), float(r)); arr = (np.clip(sp, 0, 1) * 255).astype(np.uint8) if sp.dtype != np.uint8 else sp
    spi = Image.fromarray(arr, "RGBA") if arr.shape[-1] == 4 else Image.fromarray(arr); img.alpha_composite(spi, (int(X - spi.width / 2), int(Y - spi.height / 2)))
    # 文字：日本語はカウントダウンだけ
    left = ENT[2] - t
    if left > 0:
        f1, f2 = fser(44), fser(84); s1, s2, s3 = "4つそろうまであと", str(int(math.ceil(left))), "秒"
        w = d.textlength(s1, font=f1) + d.textlength(s2, font=f2) + d.textlength(s3, font=f1) + 16; x = W / 2 - w / 2
        d.text((x, 250), s1, font=f1, fill=(236, 226, 205, 255), anchor="ls"); x += d.textlength(s1, font=f1) + 8
        d.text((x, 250), s2, font=f2, fill=(222, 186, 110, 255), anchor="ls"); x += d.textlength(s2, font=f2) + 8
        d.text((x, 250), s3, font=f1, fill=(236, 226, 205, 255), anchor="ls")
    fe = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 24)
    d.text((W / 2, 300), "THREE VOICES  ·  ONE BASS LOOP", font=fe, fill=(190, 178, 160, 255), anchor="mm")
    img.convert("RGB").save(path)

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "audio": audio(sys.argv[2])
    elif c == "still": still(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 11.4)
    elif c == "info": print("Q", Q, "RM", round(RM, 1), "入り", [round(e, 1) for e in ENT], "終わり", round(END, 1), "板の幅", [round(M.klen(m)) for m in BASS])
