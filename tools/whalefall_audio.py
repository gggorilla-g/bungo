# whalefall_audio.py — whalefall の音（持ち主「カノンっぽい雰囲気は残したい」。旋律は入れない）
#   192秒でひとまわり：カノン進行の8つの和音を24秒ずつ。下に和音の持続音、上でカリンバが和音の音を3秒に1つ、上って下りる（分散和音）
#   python3 tools/whalefall_audio.py <出力.wav>
import os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kalimba as K
CH = 24.0
#   持ち主「もう少し深い音のカノンがいいかも、恣意的にならんように」：音はカノンの楽譜の和音の並び（低音の進行）だけから出す
#   和音が変わるたび（24秒ごと）に、その和音の根音を低く（D2〜A2）1つ。12秒後にもう一度、やわらかく。あわせて和音の3つの音を、下から順にゆっくり（0.4秒ずつ）一度だけ鳴らす
def loop():
    n = int(K.SR * 192); tot = int(K.SR * 192 * 3); mel = np.zeros(tot, np.float32)
    def put(t, m, v, g):
        s_ = int(K.SR * t); x = K.note(m, vel=v); e = min(tot, s_ + len(x)); mel[s_:e] += x[:e - s_] * g
    for c in range(24):                                              # 3周ぶん作って、まんなかの1周を使う（鳴り終わりがつながる）
        r, t3, f5 = K.CANON[c % 8]; t0 = c * CH; root = r - 12 if r >= 45 else r     # 根音は D2(38)〜A2(45) あたり
        put(t0, root, .30, .55); put(t0 + 12, root, .18, .35)
        for k, m in enumerate(sorted((r, t3, f5))): put(t0 + .4 * k, m, .22, .30)
    ch = [(r - 12, r, f5) for (r, t3, f5) in K.CANON]; pad = K.pad(ch, CH, 192 * 3, .06)
    m = (pad[:tot] + mel)[n:2 * n]; st = np.stack([m, m], 1).astype(np.float32); st = K.room(st, .18, 1.6)
    return st / (np.abs(st).max() + 1e-9) * .5
if __name__ == "__main__":
    st = loop()
    with wave.open(sys.argv[1], "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(K.SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
