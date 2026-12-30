# frere.py — フレール・ジャック（作者不詳・著作権切れの輪唱）を玉4つで。12/30 持ち主に勧めた案「同じ坂、別の輪唱」の音だけの試作
#   4声の輪唱：同じ旋律を2小節おくれで4つ重ねる。1声が2回くり返す。Q=1拍の秒
#   使い方: python3 tools/frere.py out.wav
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
Q = .5; D, E, F, G, A, B, LA = 74, 76, 78, 79, 81, 83, 69
BARS = [[(D, 1), (E, 1), (F, 1), (D, 1)]] * 2 + [[(F, 1), (G, 1), (A, 2)]] * 2 + [[(A, .5), (B, .5), (A, .5), (G, .5), (F, 1), (D, 1)]] * 2 + [[(D, 1), (LA, 1), (D, 2)]] * 2
NOTES = []; t = 0.0
for rep in range(2):
    for bar in BARS:
        for m, d in bar: NOTES.append((t, m, d)); t += d
ONE = t; ENT = [0, 8, 16, 24]; END = (ENT[-1] + ONE) * Q
if __name__ == "__main__":
    a = T.Audio(END + 3, mat="rosewood", max_same=8, window=.012)
    for b in range(4):
        for t0, m, d in NOTES: a.note((ENT[b] + t0) * Q, m, vel=(.70 if d >= 1 else .56), pan=(.30, .43, .57, .70)[b], mat="rosewood")
    a.write(sys.argv[1], room=(.07, .7), under=None, target_rms=.13); print("END", END)
