# pleasant.py — 人が心地よいと感じる音のための道具（音色・混ぜ方・仕上げ）
#   持ち主 12/1「とにかく人間が心地よいと思う、感じる音を追求して」
#   よく知られている聴こえの性質に合わせて作る（ねらいを1行ずつ）：
#     1 協和：鳴らすのは今の和音（または五音音階）の音だけ。周波数が簡単な比になる組み合わせは濁らない
#     2 うなり（ざらつき）を避ける：低い音域で近い音を同時に鳴らさない（臨界帯域の中で 20〜200Hz のうなりがざらつきになる）。 Mix.add が自動で間引く
#     3 耳に刺さらない：立ち上がりを数 ms やわらげる。人の耳がいちばん敏感な 2〜5kHz を少し下げる。強く鳴らした音ほど明るく、弱い音は丸く（本物の楽器と同じ）
#     4 自然なゆらぎ：時刻を ±8ms、強さを ±8% ばらつかせ、同じ音の繰り返しでも機械に聞こえないようにする
#     5 空間：短い初期反射と、高い音ほど早く消える残響（部屋の響き）。かけすぎない
#     6 音量：最後に -14 LUFS（YouTube の基準）にそろえ、ピークはやわらかく丸める。急な大音を出さない
#   音色：felt（フェルトのピアノ）、celesta（チェレスタ・オルゴール）、glass（ガラス）、harp（ハープ）、marimba（木琴の丸い音）、kalimba（kalimba.py）、pad（温かい持続音）、bass（やわらかい低音）
#   使い方：
#     import pleasant as P
#     m = P.Mix(dur)                       # ステレオの入れ物
#     m.add(t, midi, "felt", vel=.7, pan=.4)
#     m.pad(t0, t1, [62, 66, 69], gain=.05)
#     m.write("a.wav")                     # 残響・耳に刺さる帯域の調整・-14 LUFS まで
#   聞き比べ：python3 tools/pleasant.py demo → output/pleasant_demo.mp4（音色ごとにカノン進行を4小節ずつ）
import math, os, sys, wave
import numpy as np
from scipy.signal import lfilter, butter, sosfilt, fftconvolve

SR = 48000
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
def _lp1(x, fc):
    a = math.exp(-2 * math.pi * min(fc, SR * .45) / SR); return lfilter([1 - a], [1, -a], x)
_cache = {}

# 録音した楽器の音（SoundFont。この作業場に入っている TimGM6mb.sf2。持ち主 12/1「テイストはあってるんだけど電子音っぽすぎる」→ 合成の正弦波ではなく、録音の音を使う）
SF2 = os.environ.get("SF2", "/usr/share/sounds/sf2/TimGM6mb.sf2")
GM = {"strings": 48, "piano": 0, "celesta_s": 8, "musicbox": 10, "vibes": 11, "marimba_s": 12, "nylon": 24, "harp_s": 46, "kalimba_s": 108}
_syn = None
def sampled(m, inst, vel=.7, hold=None):
    global _syn
    import tinysoundfont as tsf
    if _syn is None:
        _syn = tsf.Synth(samplerate=SR); _syn.sfid = _syn.sfload(SF2)
    hold = hold or (1.2 if inst in ("piano", "nylon", "harp_s") else .6)
    ch = 0; _syn.program_select(ch, _syn.sfid, 0, GM[inst]); _syn.noteon(ch, int(m), int(np.clip(vel, .05, 1) * 127))
    a = np.frombuffer(_syn.generate(int(SR * hold)), np.float32).copy(); _syn.noteoff(ch, int(m))
    b = np.frombuffer(_syn.generate(int(SR * 2.5)), np.float32).copy(); _syn.notes_off()
    x = np.concatenate([a, b]).reshape(-1, 2).mean(1)
    nz = np.flatnonzero(np.abs(x) > 1e-4); x = x[:nz[-1] + 1] if len(nz) else x
    return x.astype(np.float64)

def _body_ir(res, dec=.06, seed=1):
    """木の箱の鳴り（短い共鳴）。res＝[(周波数, 大きさ)]"""
    n = int(SR * dec * 4); tt = np.arange(n) / SR; rng = np.random.default_rng(seed)
    ir = np.zeros(n); ir[0] = 1.0
    for f, a in res: ir += a * np.sin(2 * np.pi * f * tt + rng.uniform(0, 6)) * np.exp(-tt / dec)
    return ir / np.sum(np.abs(ir)) * 8

def orgel(m, vel=.7):
    """オルゴール（物理のまね）。12/1「オルゴールのあのピンを弾く感じが出てない」
       ・櫛の歯＝片方を留めた金属の棒：振動の比は 1 : 6.27 : 17.55（上の2つはすぐ消える）
       ・ピンが歯を持ち上げて離す：離す直前の「チッ」（ごく短い金属のこすれ）→ はじけて鳴り出す瞬間に音程が少し上から落ちる
       ・となりの歯がほんの少しずれて一緒に鳴る（3セント）→ ゆらぐ輝き
       ・木の箱の鳴り（350・720・1250Hz の短い共鳴）"""
    f = mtof(m); v = float(np.clip(vel, .05, 1)); rng = np.random.default_rng(int(m) * 13)
    dec = float(np.clip(2.8 * (440 / f) ** .6, .6, 5)); L = min(5.5, dec * 3); n = int(SR * L); tt = np.arange(n) / SR
    glide = 1 + .006 * np.exp(-tt / .012)
    x = np.zeros(n)
    for k, a, d in ((1, 1, dec), (6.27, .32 * (.5 + .5 * v), .12), (17.55, .12 * v, .035)):
        if f * k > SR * .45: continue
        ph = 2 * np.pi * f * k * np.cumsum(glide) / SR; x += a * np.sin(ph + rng.uniform(0, 6)) * np.exp(-tt / d)
    x += .35 * np.sin(2 * np.pi * f * 2 ** (3 / 1200) * tt) * np.exp(-tt / (dec * .9))   # となりの歯
    # 12/1「ノイズが乗ってる感じ」→ 雑音はやめる。ピンが歯を離す瞬間は、歯の高い振動がごく短く鳴る「チッ」（澄んだ音）で表す
    x = x * np.minimum(1, tt / .0006)
    ch = int(.01 * SR); tc = np.arange(ch) / SR
    x[:ch] += .18 * v * np.sin(2 * np.pi * min(f * 9.4, 9000) * tc) * np.exp(-tc / .0018)
    x = x + .5 * fftconvolve(x, _body_ir([(350, 1), (720, .7), (1250, .4)], .05))[:len(x)]
    return x

def harp_pluck(m, vel=.7):
    """ハープ（弦の物理のまね）。12/1「ハープはなんか論外。もう少し大人びて艶やかに」
       ・弦の形で弾く（三角の形を離す。雑音で弾かない）→ 澄んだ音
       ・音程を正確に（端数の遅れ）。弦は長く鳴る（低い音ほど長い）。上の倍音から先に消える
       ・2本の弦をほんの少しずらす（1.5 セント）→ 艶。オクターブ上と5度上がかすかに共鳴する
       ・響板は低めの温かい鳴り（150・310Hz）"""
    f = mtof(m); v = float(np.clip(vel, .05, 1))
    L = min(6.0, float(np.clip(4.5 * (440 / f) ** .45, 1.5, 6))); n = int(SR * L)
    def string(fr, pos=.13):
        # 12/19「ノイズ入ってるよ」→ 1周を整数サンプルに丸めていたので弦の音程が最大30セントずれ、正確な共鳴（オクターブ・5度）とうなってザラついていた。
        #   1サンプルずつの弦（遅れ N ＋ 損失 ＋ 端数の遅れ、合計 d サンプル）を IIR で解き、音程を正確にする
        from scipy.signal import lfilter
        d = SR / fr; bright = .35 + .25 * v; N = int(d - bright - 1); frac = d - bright - N
        fb = .9992 if fr < 220 else (.9986 if fr < 600 else .997)
        # 端数の遅れは 1次オールパス（音色を変えずに遅らせる）
        eta = (1 - frac) / (1 + frac) if frac < 1 else 0.0
        if frac >= 1: N += 1; frac -= 1; eta = (1 - frac) / (1 + frac)
        b_ap = np.array([eta, 1.0]); a_ap = np.array([1.0, eta])
        num = np.convolve([1 - bright, bright], b_ap) * fb                       # 帰ってくる道：損失 × オールパス
        # y = x + z^-N * num/a_ap * y  →  y (a_ap - z^-N num) = x a_ap
        A = np.zeros(N + len(num)); A[:len(a_ap)] += a_ap; A[N:N + len(num)] -= num
        ex = np.interp(np.arange(N), [0, N * pos, N - 1], [0, 1, 0]); ex = ex - ex.mean()   # 三角の形（弾く位置 13%）
        x0 = np.zeros(n); x0[:N] = ex
        return lfilter(a_ap, A, x0)
    x = string(f) + .7 * string(f * 2 ** (1.5 / 1200), .15)
    tt = np.arange(n) / SR
    x += .06 * np.sin(2 * np.pi * 2 * f * tt) * (1 - np.exp(-tt / .08)) * np.exp(-tt / (L * .4))     # オクターブ上の共鳴
    x += .04 * np.sin(2 * np.pi * 1.5 * f * tt) * (1 - np.exp(-tt / .1)) * np.exp(-tt / (L * .35))   # 5度上の共鳴
    x = _lp1(x, 3500 + 3000 * v) * np.minimum(1, tt / .003)
    return x + .45 * fftconvolve(x, _body_ir([(150, 1), (310, .6), (620, .2)], .09, 3))[:n]

def tone(m, inst="felt", vel=.7, dur=None):
    """1音（モノラル float32）。vel が強いほど明るい"""
    key = (int(m), inst, round(vel, 2), dur)
    if key in _cache: return _cache[key]
    if inst in ("orgel", "harp_pluck"):
        x = orgel(m, vel) if inst == "orgel" else harp_pluck(m, vel); x = x / (np.max(np.abs(x)) + 1e-9); _cache[key] = x.astype(np.float32); return _cache[key]
    if inst in GM:
        x = sampled(m, inst, vel); x = x / (np.max(np.abs(x)) + 1e-9); _cache[key] = x.astype(np.float32); return _cache[key]
    f = mtof(m); v = float(np.clip(vel, .05, 1))
    if inst == "kalimba":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kalimba as K
        x = K.note(int(m), v).astype(np.float64)
    else:
        spec = {   # (倍音のずれ B、[(倍音, 大きさ, 減衰の速さ)], 減衰の時間(秒,440Hzで), 立ち上がり ms, 明るさの上限 Hz)
            "felt":    (.00025, [(1, 1, 1), (2, .45, 1.6), (3, .2, 2.2), (4, .1, 2.8), (5, .05, 3.4), (6, .03, 4)], 2.6, 6, 3200),
            "celesta": (0.0,    [(1, 1, 1), (4, .18, 3.5), (2, .08, 2)], 2.2, 2.5, 6000),
            "glass":   (0.0,    [(1, 1, 1), (2.76, .3, 6), (5.4, .1, 12)], 3.0, 3, 6000),
            "glass_dry": (0.0,  [(1, 1, 1), (2.76, .35, 5), (5.4, .14, 9)], .7, 1.5, 7000),   # 12/12「もっとドライに。反響しすぎてツブだってない」：同じ倍音で、短く消える・立ち上がりを鋭く
            "harp":    (.0001,  [(1, 1, 1), (2, .5, 1.8), (3, .25, 2.6), (4, .12, 3.4), (5, .06, 4)], 2.0, 4, 4200),
            "marimba": (0.0,    [(1, 1, 1), (4, .25, 6), (10, .05, 14)], .9, 4, 4500),
            "bass":    (0.0,    [(1, 1, 1), (2, .35, 1.5), (3, .12, 2)], 2.2, 15, 1200),
        }[inst]
        B, parts, dec0, att, bright = spec
        dec = float(np.clip(dec0 * (440 / f) ** .5, .25, 6.0))
        L = dur or min(6.0, dec * 3.2); n = int(SR * L); tt = np.arange(n) / SR
        x = np.zeros(n)
        rng = np.random.default_rng(int(m) * 7 + len(inst))
        for k, a, sp in parts:
            fk = f * k * math.sqrt(1 + B * k * k)
            if fk > SR * .45: continue
            amp = a * (v ** (.6 * (k - 1)))   # 強く鳴らすと上の倍音が出る
            x += amp * np.sin(2 * np.pi * fk * tt + rng.uniform(0, 6.28)) * np.exp(-tt * sp / dec)
        if inst in ("felt", "harp"):   # 2本の弦のわずかなずれ（ゆるい広がり）
            x += .25 * np.sin(2 * np.pi * f * 1.0009 * tt) * np.exp(-tt / dec)
        x *= np.minimum(1, tt / (att / 1000)) ** 1.5
        x = _lp1(_lp1(x, bright * (.55 + .45 * v)), bright * (.7 + .3 * v))
    x = x / (np.max(np.abs(x)) + 1e-9)
    _cache[key] = x.astype(np.float32); return _cache[key]

def _rough_ok(placed, t, m, win=.12):
    """低い音域で、近い音（全音以内）がほぼ同時に鳴っていたら False（うなり・ざらつき防止）"""
    if m >= 67: return True
    lim = 3 if m < 55 else 2
    return not any(abs(t - t2) < win and 0 < abs(m - m2) < lim for t2, m2 in placed)

class Mix:
    def __init__(self, dur, seed=1):
        self.N = int(SR * dur) + SR; self.st = np.zeros((self.N, 2), np.float32); self.rng = np.random.default_rng(seed); self.placed = []
    def add(self, t, m, inst="felt", vel=.7, pan=.5, human=True):
        if not _rough_ok(self.placed, t, m): return False
        if human: t += self.rng.normal(0, .008); vel *= 1 + self.rng.normal(0, .08)
        t = max(0.0, t); self.placed.append((t, m))
        x = tone(m, inst, float(np.clip(vel, .05, 1))); i = int(t * SR); k = min(len(x), self.N - i)
        if k <= 0: return False
        g = .5 * float(np.clip(vel, .05, 1)) ** 1.3; p = float(np.clip(pan, 0, 1))
        if inst in ("orgel", "harp_pluck"): x = x.copy(); n = 0   # 物理のまねの楽器は、手ざわりを中に持っているので足さない
        else: x = x.copy(); n = min(len(x), int(.012 * SR))   # はじく・たたく瞬間の手ざわり（12ms の色のついた雑音。高い音ほど明るい）
        if n > 0:
            cl = self.rng.normal(0, 1, n) * np.exp(-np.arange(n) / (SR * .0025)); cl = _lp1(cl, min(9000, mtof(m) * 6)); cl = cl / (np.max(np.abs(cl)) + 1e-9)
            x[:n] += (cl * .12 * float(np.clip(vel, .05, 1))).astype(np.float32)
        self.st[i:i + k, 0] += x[:k] * g * math.cos(p * math.pi / 2); self.st[i:i + k, 1] += x[:k] * g * math.sin(p * math.pi / 2); return True
    def pad(self, t0, t1, notes, gain=.05):
        """温かい持続音：少しずつずらした3本の鋸歯を丸めて、ゆっくり出入り"""
        n = int(SR * (t1 - t0)); tt = np.arange(n) / SR; x = np.zeros(n)
        for m in notes:
            f = mtof(m)
            for d in (-.0025, 0, .0025):
                ph = 2 * np.pi * f * (1 + d) * tt; x += sum(np.sin(ph * h) / h for h in range(1, 7))
        x = _lp1(_lp1(x, 900), 1400); x /= (np.max(np.abs(x)) + 1e-9)
        env = np.minimum(1, tt / 1.2) * np.minimum(1, (tt[-1] - tt) / 1.5 + 1e-9)
        i = int(t0 * SR); k = min(n, self.N - i)
        lfo = 1 + .1 * np.sin(2 * np.pi * .13 * tt)
        self.st[i:i + k, 0] += (x * env * gain * lfo)[:k]; self.st[i:i + k, 1] += (x * env * gain * (2 - lfo))[:k]
    def strings(self, t0, t1, notes, gain=.05):
        """録音の弦楽合奏で、和音をうすく伸ばす（合成の持続音より自然）"""
        for m in notes:
            x = sampled(m, "strings", .45, hold=t1 - t0); x = x / (np.max(np.abs(x)) + 1e-9)
            tt = np.arange(len(x)) / SR; x *= np.minimum(1, tt / .8)
            i = int(t0 * SR); k = min(len(x), self.N - i)
            self.st[i:i + k, 0] += (x[:k] * gain).astype(np.float32); self.st[i:i + k, 1] += (x[:k] * gain).astype(np.float32)
    def write(self, path, reverb=0.0, dur=None, texture=True):   # 12/1「2467のエコーはずして」→ 響きは既定でなし
        st = self.st.astype(np.float64)
        if reverb > 0: st = room(st, reverb, rt=.9)   # 12/1「もう少し乾いてていい」→ 少なく短く。「2467のエコーはずして」→ 既定は 0
        # 耳に刺さる帯域（2〜5kHz）を少し下げ、こもらない程度に 9kHz から上も落とす
        sos = butter(2, [2200, 4800], btype="bandpass", fs=SR, output="sos")
        st = st - .15 * sosfilt(sos, st, axis=0)
        st = sosfilt(butter(2, 15000, fs=SR, output="sos"), st, axis=0)   # 12/1「テクスチャがでるとさらにいい」→ 上の細かさは残す
        st = sosfilt(butter(2, 35, btype="high", fs=SR, output="sos"), st, axis=0)
        if dur: st = st[:int(SR * dur)]
        if texture:
            pk = np.max(np.abs(st)) + 1e-9; y = st / pk
            st = (np.tanh(y * 1.6 + .08 * y * y) / np.tanh(1.6)) * pk   # テープのやわらかい飽和（ほんの少しの偶数倍音で温かく）
            rng = np.random.default_rng(5); nz = rng.normal(0, 1, st.shape)
            nz = sosfilt(butter(1, [300, 6000], btype="bandpass", fs=SR, output="sos"), nz, axis=0)
            # 部屋のざわめきは入れない（12/1「ノイズが乗ってる感じ」）
        st = loud(st, -14.0)
        with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
        return path

def room(st, send=.16, rt=1.6, seed=7):
    """初期反射（ばらばらの 7〜40ms）＋ 高い音ほど早く消える残響。send は響きの量"""
    rng = np.random.default_rng(seed); n = int(SR * rt * 1.5); tt = np.arange(n) / SR
    out = st.copy()
    for ch in range(2):
        ir = rng.normal(0, 1, n) * np.exp(-tt * 6.9 / rt)
        lo = _lp1(ir, 2500) * 1.0; hi = (ir - _lp1(ir, 2500)) * np.exp(-tt * 6.9 / (rt * .45))   # 高い成分は早く消える
        ir = lo + .5 * hi; ir[:int(.02 * SR)] = 0   # 20ms 遅れて響き出す
        for d, a in ((.007, .5), (.013, .35), (.021, .3), (.029, .22), (.041, .15)):
            ir[int((d + .002 * ch) * SR)] += a * 30
        ir /= np.sqrt((ir ** 2).sum()) + 1e-9
        out[:, ch] = st[:, ch] + send * fftconvolve(st[:, ch], ir)[:len(st)] * 6
    return out

def loud(st, target=-14.0):
    """LUFS（ITU-R BS.1770。pyloudnorm）を target に合わせる。ピークが -1dB をこえる所だけ、やわらかく丸める（ふだんは何もしない）"""
    try:
        import pyloudnorm as pyln
        lufs = pyln.Meter(SR).integrated_loudness(st)
    except Exception:
        lufs = 20 * np.log10(np.sqrt(np.mean(st ** 2)) + 1e-12) - .7
    st = st * 10 ** ((target - lufs) / 20)
    lim = 10 ** (-1 / 20); a = np.abs(st); over = a > lim * .8
    st[over] = np.sign(st[over]) * (lim * .8 + (lim * .2) * np.tanh((a[over] - lim * .8) / (lim * .2)))
    return st

CANON = [(62, 66, 69), (57, 61, 64), (59, 62, 66), (54, 57, 61), (55, 59, 62), (50, 54, 57), (55, 59, 62), (57, 61, 64)]
def chord_tones(i, lo=60, hi=88):
    pcs = {m % 12 for m in CANON[i % 8]}; return [m for m in range(lo, hi + 1) if m % 12 in pcs]

def demo(audio_only=False):
    """音色ごとにカノン進行を4小節（1小節＝和音2つ）。画面に音色の名前"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import trendkit as T
    from PIL import Image, ImageDraw
    INSTS = [("orgel", "オルゴール（雑音なし）"), ("harp_pluck", "ハープ（作り直し）"), ("vibes", "ビブラフォン"), ("nylon", "ナイロン弦のギター")]   # 6回め（12/1）
    BEAT = 60 / 72; SEG = 16 * BEAT; dur = SEG * len(INSTS) + 2.5
    mx = Mix(dur); rng = np.random.default_rng(3)
    for si, (inst, _) in enumerate(INSTS):
        t0 = si * SEG
        for cc in range(8): mx.strings(t0 + cc * 2 * BEAT, t0 + (cc + 1) * 2 * BEAT + .2, [m for m in CANON[cc]], gain=.03)
        last = 4
        for b in range(16):
            c = b // 2 % 8; tones = chord_tones(c, 62, 86); t = t0 + b * BEAT
            mx.add(t, CANON[c][0] - 12, "piano" if inst != "nylon" else "nylon", vel=.5, pan=.5)
            for k in range(2):   # 8分で、となりの音へ少しずつ動く旋律
                last = int(np.clip(last + rng.choice([-1, 0, 1, 1]), 0, len(tones) - 1)); mx.add(t + k * BEAT / 2, tones[last], inst, vel=.55 + .2 * (k == 0), pan=.35 + .3 * rng.random())
            if b % 2 == 0:
                for j, m in enumerate(chord_tones(c, 60, 72)[:3]): mx.add(t + .03 * j, m, inst, vel=.32, pan=.5)
    os.makedirs("build_pleasant", exist_ok=True); mx.write("build_pleasant/demo.wav", dur=dur)
    if audio_only: return
    NF = int(dur * T.FPS); BG = T.background((T.W / 2, 900))
    def frame(fi):
        t = fi / T.FPS; si = min(len(INSTS) - 1, int(t // SEG)); e = (t - si * SEG) / SEG
        buf = BG.copy()
        for k in range(len(INSTS)):
            y = 620 + k * 110; col = (1, .84, .55) if k == si else (.35, .33, .38)
            buf[int(y) - 3:int(y) + 3, 200:880] = np.array(col, np.float32) * (.35 if k != si else .25)
            if k == si: buf[int(y) - 4:int(y) + 4, 200:200 + int(680 * e)] = np.array(col, np.float32)
        def draw(d):
            T.fit_text(d, (T.W / 2, 200), "音色の聞き比べ", 64, 960, (246, 244, 238, 255))
            T.fit_text(d, (T.W / 2, 290), "オルゴールの雑音をなくし、ハープを作り直し", 40, 960, (200, 198, 205, 255), bold=False)
            for k, (_, nm) in enumerate(INSTS):
                d.text((200, 620 + k * 110 - 34), f"{k + 1}  {nm}", font=T.fnt(40, k == si), fill=(255, 226, 170, 255) if k == si else (150, 148, 156, 255), anchor="ls")
        return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)
    T.encode(NF, frame, "build_pleasant/demo.wav", "output/pleasant_demo.mp4"); print("output/pleasant_demo.mp4", round(dur, 1), "秒")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "demo": demo()
    if len(sys.argv) > 1 and sys.argv[1] == "demo_audio": demo(True)
