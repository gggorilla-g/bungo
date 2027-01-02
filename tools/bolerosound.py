# bolerosound.py — ボレロの坂の音色（1/3 持ち主「今度は音色の違いが出てくるからね」）。楽器をまねるのではなく、木の種類ごとに板の響き方を変える。土台は canonsound.py
#   見本：bolerosound.py o.mp4 ＝主題Aの最初の4小節を、4つの木で順に、最後に全部で
import sys, os, subprocess, wave, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import canonsound as CS, boleroscore as BS
from scipy.signal import butter, sosfilt
SR = CS.SR; Q = 60 / 72
# 倍音（倍率, 大きさ, 基音にくらべた余韻の長さ）、atk＝立ち上がり秒、len＝余韻の倍率、tube＝筒の響き（大きさ, ふくらむ秒）、hit＝ばちの音（大きさ, 低域, 高域）
KIND = dict(
    pale=dict(p=((2, .05, .7), (4, .035, .35)), atk=.006, len=1.25, tube=(.55, .07), hit=(.02, 900, 3800)),            # かえで：ほぼ澄んだ1音。筒の響きが遅れてふくらむ
    # 「全部鳴らしたとき弦っぽい」（1/3 持ち主）：3・5倍（ウォルナット）と2・3・4倍（さくら）が重なると、弦と同じ切れ目のない並びになる。倍音は板のもの（4倍・約10倍）と、すぐ消える3倍だけにし、ちがいは余韻・ばち・筒で出す
    dark=dict(p=((3, .26, .16), (6.1, .07, .08)), atk=.0012, len=.55, tube=(.10, .012), hit=(.16, 350, 1500)),   # ウォルナット：短く切れる、中が空いた木の音
    red=dict(p=((4, .07, .22),), atk=.004, len=1.0, tube=(.42, .035), hit=(.12, 110, 480)),    # さくら：低いコツンという当たりのあとに、太い筒の響き
    # けやき：はじめは倍音を2〜8倍まで全部並べて「ギターっぽすぎる」（1/3 持ち主）＝弦と同じ並びだった。板の倍音（2オクターブ上の4倍と、約10倍）だけにする
    gold=dict(p=((4, .46, .42), (9.9, .13, .16)), atk=.0008, len=.8, tube=(.30, .02), hit=(.10, 1200, 6000)),             # A：かたい木琴
    goldb=dict(p=((4, .30, .6), (9.9, .05, .2)), atk=.004, len=1.35, tube=(.45, .05), hit=(.03, 900, 4000), trem=(5.2, .30)))   # B：筒のふたが回って音がゆれる（ビブラフォンのしくみ）
_c = {}
def bar(kind, m, vel, dur):
    k = (kind, m, round(vel, 2), round(dur, 3))
    if k in _c: return _c[k]
    K = KIND[kind]; f = CS.mtof(m); rg = np.random.default_rng(m * 97 + len(kind)); T = min(4.6, 1.9 * (262 / f) ** .5 * (1 + .55 * max(0, dur - .6)), 2.4 * dur + .5) * K['len']
    n = int(SR * T * 1.2); t = np.arange(n) / SR; d = lambda s: np.exp(-6.91 * t / s); x = .65 * d(T) * np.sin(2 * np.pi * f * t) + .3 * d(T * 1.1) * np.sin(2 * np.pi * f * 1.0007 * t + .4)
    for r, a, s in K['p']:
        if f * r < 11000: x += a * (.5 + .7 * vel) * d(T * s) * np.sin(2 * np.pi * f * r * t + rg.uniform(0, 1))
    x += K['tube'][0] * (1 - np.exp(-t / K['tube'][1])) * d(T * 1.05) * np.sin(2 * np.pi * f * t + .7); x *= 1 - np.exp(-t / K['atk'])
    if 'trem' in K: x *= 1 - K['trem'][1] * (.5 - .5 * np.cos(2 * np.pi * K['trem'][0] * t)) * np.clip(t / .25, 0, 1)
    nn = int(SR * .04); z = sosfilt(butter(2, K['hit'][1:], 'band', fs=SR, output='sos'), rg.normal(0, 1, nn) * np.exp(-np.arange(nn) / SR / .005)); x[:nn] += z * K['hit'][0] * 2; x *= np.clip((n / SR - t) / .08, 0, 1)
    e = np.sqrt((x[:int(SR * .25)] ** 2).mean()); _c[k] = (x / e * .2 * vel).astype(np.float32); return _c[k]   # 木がちがっても、最初の1/4秒の大きさはそろえる
def drum(v, rg):
    n = int(SR * .22); tt = np.arange(n) / SR; nz = sosfilt(butter(2, [900, 5200], 'band', fs=SR, output='sos'), rg.normal(0, 1, n)) * np.exp(-tt / .032) * .30
    return (nz + np.sin(2 * np.pi * (182 * tt + 1.2 * (1 - np.exp(-tt / .012)))) * np.exp(-tt / .05) * .55 + np.sin(2 * np.pi * 331 * tt) * np.exp(-tt / .03) * .2) * (1 - np.exp(-tt / .0008)) * v
def put(st, x, t, pan):
    a = int(round(t * SR)); x = x[:max(0, len(st) - a)]; th = (pan + 1) * np.pi / 4; st[a:a + len(x), 0] += np.cos(th) * x; st[a:a + len(x), 1] += np.sin(th) * x
if __name__ == '__main__':
    from PIL import Image, ImageDraw; import trendkit as TK
    A = [n for n in BS.themeA() if n[0] < 12]; SEQ = [(('pale',), 'かえで', 'フルートの列'), (('dark',), 'ウォルナット', 'クラリネット・オーボエの列'), (('red',), 'さくら', 'ファゴット・弦の列'), (('gold',), 'けやき', 'トランペット・サックスの列'), (('pale', 'dark', 'red', 'gold'), '4つ全部', '同じ旋律を一緒に')]
    if len(sys.argv) > 2: SEQ = [(('pale', 'dark', 'red', 'gold'), '全部（けやき A）', '同じ旋律を一緒に'), (('pale', 'dark', 'red', 'goldb'), '全部（けやき B）', '同じ旋律を一緒に'), (('dark',), 'ウォルナット', '直した音'), (('red',), 'さくら', '直した音')]
    COL = dict(pale=(233, 207, 166), dark=(133, 96, 66), red=(178, 110, 71), gold=(205, 152, 84), goldb=(205, 152, 84)); LEN = 12 * Q + 1.4; DUR = LEN * len(SEQ) + 1.5; st = np.zeros((int(SR * DUR), 2)); dr = np.zeros_like(st); rg = np.random.default_rng(3)
    for i, (ks, *_r) in enumerate(SEQ):
        t0 = .5 + i * LEN
        for j, k in enumerate(ks):
            for t, d, m in A: put(st, bar(k, m, .8 if t % 1 < .01 else .68, min(d, 12 - t) * Q) * (1 if len(ks) == 1 else .32), t0 + t * Q, 0 if len(ks) == 1 else (-.5, .45, -.2, .2)[j])
        for t, d, m in BS.snare(0, 12): put(dr, drum((1. if t % 3 < .01 else .82 if d > .3 else .55) * .11 * (1 + .06 * rg.normal()), rg), t0 + t * Q, -.12)
    st = CS.hall(st, .26) + CS.hall(dr, .22); st *= .8 / np.abs(st).max(); wv = '/dev/shm/bo/snd.wav'
    with wave.open(wv, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    for i, (ks, *_r) in enumerate(SEQ):
        x = st[int((.5 + i * LEN) * SR):int((.5 + i * LEN + 11) * SR)].mean(1); F = np.abs(np.fft.rfft(x)) ** 2; fr = np.fft.rfftfreq(len(x), 1 / SR); print(_r[0], '大きさ', round(float(np.sqrt((x ** 2).mean())), 4), '音の明るさ(Hz)', round(float((F * fr).sum() / F.sum())))
    L = []
    for i, (ks, a, b) in enumerate(SEQ):
        im = Image.new('RGB', (1280, 720), (14, 10, 8)); d = ImageDraw.Draw(im); w = 560 // len(ks)
        for j, k in enumerate(ks): d.rectangle([360 + j * w, 190, 360 + (j + 1) * w - 4, 400], fill=COL[k])
        d.text((640, 480), a, font=TK.fnt(52), fill=(240, 228, 205), anchor='mm'); d.text((640, 545), b, font=TK.fnt(28), fill=(190, 175, 150), anchor='mm'); p = f'/dev/shm/bo/lab{i}.png'; im.save(p); L.append(f"file '{p}'\nduration {LEN + (.5 if i == 0 else 1. if i == len(SEQ) - 1 else 0)}\n")
    open('/dev/shm/bo/lab.txt', 'w').write(''.join(L) + f"file '/dev/shm/bo/lab{len(SEQ) - 1}.png'\n")
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', '/dev/shm/bo/lab.txt', '-i', wv, '-r', '30', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', '-b:a', '256k', '-t', str(DUR), '-movflags', '+faststart', sys.argv[1]])
