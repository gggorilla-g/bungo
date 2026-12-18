# whalefall_audio.py — whalefall の音（持ち主「カノンっぽい雰囲気は残したい」。旋律は入れない）
#   192秒でひとまわり：カノン進行の8つの和音を24秒ずつ。下に和音の持続音、上でカリンバが和音の音を3秒に1つ、上って下りる（分散和音）
#   python3 tools/whalefall_audio.py <出力.wav>
import os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kalimba as K
CH, STEP = 24.0, 3.0
ORDER = [0, 1, 2, 3, 4, 3, 2, 1]                                   # 和音の中で低い音から4つ上がって、また下りる
def loop():
    n = int(K.SR * 192); tot = int(K.SR * 192 * 3); arp = np.zeros(tot, np.float32)
    for c in range(24):                                              # 3周ぶん作って、まんなかの1周を使う（鳴り終わりがつながる）
        tones = K.canon_tones(c % 8, 62, 84)
        for k, j in enumerate(ORDER):
            s = int(K.SR * (c * CH + k * STEP)); x = K.note(tones[min(j, len(tones) - 1)], vel=.35); e = min(tot, s + len(x)); arp[s:e] += x[:e - s] * .5
    ch = [(r - 12, r, f5) for (r, t3, f5) in K.CANON]; pad = K.pad(ch, CH, 192 * 3, .06)
    m = (pad[:tot] + arp)[n:2 * n]; st = np.stack([m, m], 1).astype(np.float32); st = K.room(st, .14, 1.2)
    return st / (np.abs(st).max() + 1e-9) * .5
if __name__ == "__main__":
    st = loop()
    with wave.open(sys.argv[1], "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(K.SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
