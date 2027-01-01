# fugue578.py — バッハ 小フーガ ト短調 BWV 578 の 1〜22小節の頭まで。旧バッハ全集 第38巻（1891、Naumann 校訂、著作権切れ）の紙面を目で読んで入力（1/1）
#   書き方：音名:長さ（16分音符いくつぶん）。r は休み。| は小節線。前打音・トリルは印だけ（TR）
#   使い方：check / audio o.wav [BPM] [声 SATB のどれか]
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
N = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def p(s):
    if s == 'r': return None
    return 12 * (int(s[-1]) + 1) + N[s[0]] + (1 if '#' in s else -1 if 'b' in s else 0)
S = """G4:4 D5:4 Bb4:6 A4:2 | G4:2 Bb4:2 A4:2 G4:2 F#4:2 A4:2 D4:4 | G4:2 D4:2 A4:2 D4:2 Bb4:2 A4:1 G4:1 A4:2 D4:2 | G4:2 D4:1 G4:1 A4:2 D4:1 A4:1 Bb4:2 A4:1 G4:1 A4:1 D4:1 D5:1 C5:1
| Bb4:1 A4:1 G4:1 Bb4:1 A4:1 G4:1 F#4:1 A4:1 G4:1 D4:1 G4:1 A4:1 Bb4:1 C5:1 D5:1 E5:1 | F5:1 E5:1 D5:1 F5:1 E5:1 D5:1 C#5:1 E5:1 D5:2 A4:2 D5:2 E5:2 | F5:1 G5:1 F5:1 G5:1 G5:3 F5:.5 G5:.5 A5:1 G5:1 A5:1 Bb5:1 A5:1 G5:1 F5:1 E5:1
| F5:1 A5:1 G5:1 A5:1 C#5:1 A5:1 G5:1 A5:1 D5:1 A5:1 G5:1 A5:1 C#5:1 A5:1 G5:1 A5:1 | F5:1 D5:1 C#5:1 D5:1 G5:1 D5:1 C#5:1 D5:1 A5:1 D5:1 C#5:1 D5:1 G5:1 D5:1 C#5:1 D5:1 | A4:2 F5:2 G4:2 E5:2 F4:2 A4:2 D5:2 F5:2
| Eb5:2 A5:2 r:2 Eb5:2 D5:2 G5:2 r:2 D5:2 | C5:1 Bb4:1 C5:1 D5:1 C5:1 A5:1 G5:1 A5:1 Bb4:1 G5:1 F#5:1 G5:1 A4:1 F#5:1 E5:1 F#5:1 | G5:8 r:8 | r:8 Bb4:1 D5:1 C5:1 D5:1 F#4:1 D5:1 C5:1 D5:1 | G4:1 D5:1 C5:1 D5:1 F#4:1 D5:1 C5:1 D5:1 Bb4:4 C5:4
| D5:4 C5:4 r:2 Bb4:2 r:2 A4:2 | r:2 D4:2 G4:1 A4:1 Bb4:1 G4:1 A4:2 D5:2 C#5:2 E5:2 | A5:1 Bb5:1 A5:1 G5:1 F5:1 E5:1 D5:1 C#5:1 D5:2 r:2 Bb5:2 r:2 | E5:2 r:2 r:2 A5:2 A5:8 | ~:16 | ~:8 ~:1 G5:1 A5:1 Bb5:1 A5:1 G5:1 F5:1 E5:1 | F5:8"""
A = """r:16 | r:16 | r:16 | r:16 | r:16 | D4:4 A4:4 F4:6 E4:2 | D4:2 F4:2 E4:2 D4:2 C#4:2 E4:2 A3:4 | D4:2 A3:2 E4:2 A3:2 F4:2 E4:1 D4:1 E4:2 A3:2 | D4:2 A3:1 D4:1 E4:2 A3:1 E4:1 F4:2 E4:1 D4:1 E4:1 A3:1 A4:1 G4:1
| F4:1 E4:1 D4:1 F4:1 E4:1 D4:1 C#4:1 E4:1 D4:1 A3:1 D4:1 E4:1 F4:1 G4:1 A4:1 B4:1 | C5:1 Bb4:1 C5:1 D5:1 C5:1 Bb4:1 A4:1 C5:1 Bb4:1 A4:1 Bb4:1 C5:1 Bb4:1 A4:1 G4:1 Bb4:1 | A4:2 G4:2 F#4:2 D4:2 G4:4 r:4 | r:2 D4:2 G4:2 A4:2 Bb4:1 C5:1 Bb4:1 C5:1 C5:3 Bb4:.5 C5:.5
| D5:1 C5:1 D5:1 Eb5:1 D5:1 C5:1 Bb4:1 A4:1 D4:2 r:2 C4:2 r:2 | D4:2 r:2 C4:2 r:2 r:1 G4:1 F#4:1 G4:1 r:1 G4:1 F#4:1 G4:1 | r:1 G4:1 F#4:1 G4:1 r:1 G4:1 F#4:1 G4:1 D4:4 C4:4 | Bb3:4 r:4 r:8 | r:16 | r:16 | r:16 | r:16 | r:2 A4:2 D5:2 C5:2"""
T = """r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:8 G3:4 D4:4 | Bb3:6 A3:2 G3:2 Bb3:2 A3:2 G3:2 | F#3:2 A3:2 D3:4 G3:2 D3:2 A3:2 D3:2 | Bb3:2 A3:1 G3:1 A3:2 D3:2 G3:2 D3:1 G3:1 A3:2 D3:1 A3:1
| Bb3:2 A3:1 G3:1 A3:1 D3:1 D4:1 C4:1 Bb3:1 A3:1 G3:1 Bb3:1 A3:1 G3:1 F#3:1 A3:1 | G3:1 D3:1 G3:1 A3:1 Bb3:1 C4:1 D4:1 E4:1 F4:1 E4:1 D4:1 F4:1 E4:1 D4:1 C#4:1 E4:1 | D4:2 A3:2 D4:2 E4:2 F4:1 G4:1 F4:1 G4:1 G4:3 F4:.5 G4:.5 | A4:1 G4:1 A4:1 Bb4:1 A4:1 G4:1 F4:1 E4:1 F4:1 A4:1 G4:1 A4:1 C#4:1 A4:1 G4:1 A4:1
| D4:1 A4:1 G4:1 A4:1 C#4:1 A4:1 G4:1 A4:1 F4:1 D4:1 C#4:1 D4:1 G4:1 D4:1 C#4:1 D4:1 | A4:1 D4:1 C#4:1 D4:1 G4:1 D4:1 C#4:1 D4:1 F4:2 E4:1 D4:1 C#4:3 D4:1 | D4:8"""
B = """r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:16 | r:8 D3:4 A3:4 | F3:6 E3:2 D3:2 F3:2 E3:2 D3:2 | C#3:2 E3:2 A2:4 D3:2 A2:2 E3:2 A2:2 | F3:2 E3:1 D3:1 E3:2 A2:2 D3:2 A2:1 D3:1 E3:2 A2:1 E3:1 | F3:2 E3:1 D3:1 E3:2 A2:2 D3:2 G2:2 A2:4 | D2:8"""
def parse(s):   # [(始まり, 長さ, 音)]。~ は前の音のタイ
    out = []; bars = s.split('|'); bad = []
    for b, x in enumerate(bars):
        t = b * 16.
        for w in x.split():
            n, d = w.split(':'); d = float(d)
            if n == '~': out[-1][1] += d
            elif n != 'r': out.append([t, d, p(n)])
            t += d
        if t != (b + 1) * 16 and b < 21: bad.append((b + 1, t - b * 16))
    return [tuple(q) for q in out], bad, len(bars)
V = {k: parse(v) for k, v in dict(S=S, A=A, T=T, B=B).items()}; NOTES = {k: v[0] for k, v in V.items()}
ENTRY = dict(S=0, A=5 * 16, T=11 * 16 + 8, B=16 * 16 + 8); END = 21 * 16; SUBJ = 76   # 主題の入り（16分音符で数えた位置）と長さ
if __name__ == '__main__':
    if sys.argv[1] == 'check':
        for k, (n, bad, nb) in V.items(): print(k, '小節', nb, '拍の合わない小節', bad, '音', len(n))
        sub = lambda k, a, L: [(t - a, d, m) for t, d, m in NOTES[k] if a <= t < a + L]
        ref = sub('S', 0, SUBJ)
        for k, sh in (('A', 5), ('T', 12), ('B', 17)):
            q = sub(k, ENTRY[k], SUBJ); df = [(i, r, x) for i, (r, x) in enumerate(zip(ref, q)) if (r[0], r[1], r[2] - sh) != x]; print('主題', k, len(ref), len(q), '最初のちがい', df[:1])
        a, b = sub('S', 80, 72), sub('T', 264, 72); print('対旋律 S(6小節〜) と T(17小節3拍〜)', len(a), len(b), [(x, y) for x, y in zip(a, b) if (x[0], x[1], x[2] - 12) != y][:4])
        nm = 'C C# D Eb E F F# G G# A Bb B'.split(); cl = []
        for t in range(0, END + 1, 4):
            s = [(k, m) for k in 'SATB' for q, d, m in NOTES[k] if q <= t < q + d]; f = sorted({(x - y) % 12 for _, x in s for _, y in s if x > y} & {1, 2, 6, 10, 11}); 
            if f: cl.append(f"{t // 16 + 1}小節{t % 16 // 4 + 1}拍 " + ' '.join(k + nm[m % 12] for k, m in s))
        print('拍の頭で濁る所', len(cl)); print('\n'.join(cl))
    if sys.argv[1] == 'audio':
        import trendkit as TK, subprocess
        bpm = float(sys.argv[3]) if len(sys.argv) > 3 else 90; vs = sys.argv[4] if len(sys.argv) > 4 else 'SATB'; u = 15 / bpm; P = .4; a = TK.Audio(P + END * u + 5, mat='rosewood', max_same=8, window=.012); pan = dict(S=.60, A=.42, T=.56, B=.5)
        for k in vs:
            for t, d, m in NOTES[k]:
                L = d >= 4
                if d > 16:   # 長くのばす音（楽譜はトリル）。木琴では続かないので、小さく連打する（仮）
                    for i in range(int(d * 2)): a.note(P + (t + i / 2) * u, m + (1 if i % 2 else 0), vel=.55 if i == 0 else .30, pan=pan[k], mat='rosewood')
                else: a.note(P + t * u, m, vel=(.86 if t - ENTRY[k] < SUBJ and t >= ENTRY[k] else .62) * (1.1 if k == 'B' else 1), pan=pan[k], mat='rosewoodlong' if L or m < 57 else 'rosewood')
        a.write(sys.argv[2] + '.raw.wav', room=(.09, .9), under=None, target_rms=.12); L = P + END * u + 3.2; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sys.argv[2] + '.raw.wav', '-t', f'{L:.2f}', '-af', f'afade=t=out:st={L - 1:.2f}:d=1.0', sys.argv[2]], check=True); os.remove(sys.argv[2] + '.raw.wav'); print('長さ', round(L, 1))
