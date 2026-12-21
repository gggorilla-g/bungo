# enaccent.py — 英語のあしらい（12/22 持ち主「今後は全ての動画に英語あしらいつけてね」。基準は chordbreak EN=1）
#   draw(d, W, top, mid, bottom, prog, chord_pulse, jolt)
#     top/mid/bottom：上・中・下の英語（大文字）。prog：0〜1 の進み具合（中の文字が左から明るくなる）
#     chord_pulse：0〜1（和音が変わった直後に上が少し明るくなる量）。jolt：全部そろった瞬間からの秒（その瞬間だけ少し沈む。無ければ None）
import math
from PIL import ImageFont
FB = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", s)
DIM, BR, GOLD = (150, 136, 116), (240, 230, 212), (255, 214, 128)
def _mix(a, b, u): return tuple(int(a[j] + (b[j] - a[j]) * u) for j in range(3)) + (255,)
def _trk(d, W, y, s, f, cols, track, dy=0.0):
    w = sum(d.textlength(c, font=f) for c in s) + track * (len(s) - 1); x = W / 2 - w / 2
    for c, cl in zip(s, cols): d.text((x, y + dy), c, font=f, fill=cl, anchor="lm"); x += d.textlength(c, font=f) + track
def draw(d, W, top=None, mid=None, bottom=None, prog=0.0, chord_pulse=0.0, jolt=None, ytop=96, ymid=440, ybot=1716):
    jt = (lambda a: a * math.exp(-jolt / .07) * math.sin(math.pi * min(1, jolt / .14)) if jolt is not None and 0 <= jolt < .4 else 0.0)
    if top: _trk(d, W, ytop, top, FB(24), [_mix(DIM, BR, .45 * chord_pulse)] * len(top), 7, jt(2))
    if mid:
        n = len(mid); cols = [_mix(DIM, GOLD if prog >= 1 else BR, max(0.0, min(1.0, prog * (n + 3) - j))) for j in range(n)]
        _trk(d, W, ymid, mid, FB(34), cols, 3, jt(3.5))
    if bottom: _trk(d, W, ybot, bottom, FB(24), [_mix(DIM, BR, .0)] * len(bottom), 6, jt(2.5))
