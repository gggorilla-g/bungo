# 「たった3つの音」のサムネ：左＝Cメジャー（黄）、右＝Cマイナー（青紫）。絵は本編のコードで描いた本物
import sys; sys.argv = ["x", "i"]; sys.path.insert(0, "tools")
import numpy as np, cv2, chordemo2 as C
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1280, 720; B = "bigface/fonts/ZenOldMincho-Bold.ttf"
def half(a):
    s = next(s for s in C.SEG if s["a"] == a); s["tel"] = []; s["fx"] = ""; f = C.frame(int((s["m0"] + 2.2) * 60)); q = cv2.resize(f[:, 590:1690], (640, 628), interpolation=cv2.INTER_AREA); up = cv2.GaussianBlur(cv2.resize(q[:3], (640, 190)), (0, 0), 8); return np.vstack([up, q[:530]])
im = np.hstack([half(130), half(140)]).copy(); x = np.linspace(0, W, 1600)
for r, c in ((4, C.NC[0]), (5, C.NC[4]), (6, C.NC[7])):
    k = np.where(x < 640, 1, 1); P = np.stack([x, 694 + 13 * np.sin(2 * np.pi * r * x / W)], 1); cv2.polylines(im, [np.round(P * 16).astype(np.int32)], False, tuple(int(v * 255) for v in np.clip(np.array(c) * 1.05, 0, 1)), 5, cv2.LINE_AA, 4)
im = Image.fromarray(im).convert("RGBA")
def big(s, sz, cx, y, tr=.90):
    f = ImageFont.truetype(B, sz); xs = [0]
    for c in s[:-1]: xs.append(xs[-1] + sz * (.62 if c == "、" else .74 if c == "る" else tr))
    x0 = cx - (xs[-1] + sz * (.45 if s[-1] == "、" else .9)) / 2
    m = Image.new("L", im.size, 0); d = ImageDraw.Draw(m); [d.text((x0 + p, y), c, font=f, fill=255, anchor="lm", stroke_width=3, stroke_fill=255) for p, c in zip(xs, s)]
    e = Image.fromarray(cv2.GaussianBlur(cv2.dilate(np.asarray(m), cv2.getStructuringElement(2, (17, 17))), (0, 0), 1)); im.paste((36, 26, 40, 255), (0, 0), e); im.paste((255, 250, 238, 255), (0, 0), m)
big("音には、", 112, 372, 72); big("感情がある？", 190, 640, 212)
im = im.convert("RGB"); im.save("nazo/manual/chordemo/chordemo_thumb.jpg", quality=93)
S = Image.new("RGB", (1660, 720), "white"); S.paste(im, (0, 0)); S.paste(im.resize((360, 203), Image.LANCZOS), (1290, 0)); S.save("build_thumb/ce/sheet.jpg", quality=90)
