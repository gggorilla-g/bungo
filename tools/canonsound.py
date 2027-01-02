# canonsound.py — カノン用の音づくり（1/2 持ち主「カノンはもっと音は美しくなれるな」「音的にも価値のあるチャンネルにしましょう」）
#   前の音（trendkit の Audio）の問題：(1) 大きさをそろえる tanh が山を潰して歪む (2) 倍音と箱鳴りが調に合わない高さで鳴る (3) 全部同じ音色で響きが短い
#   ここでは：倍音を 1・4・10 倍に調律したマリンバの板（基音・2オクターブ上・約3オクターブ上の長3度）、共鳴管、やわらかいばち、列ごとの立ち位置、ホールの響き。歪ませる処理は使わない
import numpy as np, wave
from scipy.signal import fftconvolve, butter, sosfilt, sosfiltfilt
SR = 48000; RING = 1.; WET = .20   # RING＝余韻の長さの倍率（ゆっくりの長尺で使う）
mtof = lambda m: 440. * 2 ** ((m - 69) / 12.); _c = {}
def bar(m, vel, dur, tone=.5, var=0, bass=False):
    """マリンバの板1打（ステレオではない）。vel 0..1＝強いほど倍音が増える、dur＝音符の長さ（細かい音は響きを短くして次の音に場所をゆずる）、tone＝ばちの硬さ"""
    k = (m, round(vel, 2), round(dur, 3), round(tone, 2), var, bass)
    if k in _c: return _c[k]
    f = mtof(m); rg = np.random.default_rng(m * 97 + var * 13 + 5); T = min(2.4, max(.5, 1.75 * (262 / f) ** .62)); T = min(T, 2.2 * dur + .42)
    if bass: T = 1.7
    T *= RING
    n = int(SR * min(3.2, T * 1.25 + .05)); t = np.arange(n) / SR; d = lambda s: np.exp(-6.91 * t / s); br = (.35 + .65 * vel) * (.55 + .9 * tone)
    # 基音：わずかに高さの違う2つのゆれ（板のたてよこ）＋少しおくれてふくらむ管の共鳴
    x = .62 * d(T) * np.sin(2 * np.pi * f * t) + .30 * d(T * 1.12) * np.sin(2 * np.pi * f * 1.0006 * t + .4) + .22 * (1 - np.exp(-t / .035)) * d(T * .9) * np.sin(2 * np.pi * f * t + .9)
    for r, a, s in ((4.0, .150, .26), (10.0, .050, .11), (2.0, .018, .5)):      # 4倍・10倍は調律ずみの板の倍音。2倍はごく少し（あたたかさ）
        if f * r < 9000: x += a * br * (1 + .12 * rg.normal()) * d(T * s) * np.sin(2 * np.pi * f * r * t + rg.uniform(0, 1))
    x *= 1 - np.exp(-t / (.0011 + .0012 * (1 - tone) + (.0018 if bass else 0)))
    nn = int(SR * .03); z = rg.normal(0, 1, nn) * np.exp(-np.arange(nn) / SR / .0045); z = sosfilt(butter(2, [240, 1500 + 1500 * tone], 'band', fs=SR, output='sos'), z); x[:nn] += z * .045 * (.4 + .6 * vel)     # ばちが木に触れる音
    x *= np.clip((n / SR - t) / .06, 0, 1); x *= (f / 440) ** -.16 * vel; _c[k] = x.astype(np.float32); return _c[k]
def hall(st, wet=.20, seed=4):
    """木のホール：はじめの反射（壁・天井）と、低いほど長く残る響き。響きの低い所は切って、にごりを防ぐ"""
    n = int(SR * 2.6); t = np.arange(n) / SR; rg = np.random.default_rng(seed); out = []
    for c in (0, 1):
        ir = np.zeros(n)
        for lo, hi, rt, g in ((180, 500, 1.75, 1.), (500, 1400, 1.60, .9), (1400, 3500, 1.15, .6), (3500, 8000, .65, .28)): ir += g * sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), rg.normal(0, 1, n)) * np.exp(-6.91 * t / rt)
        ir *= 1 - np.exp(-np.maximum(0, t - .024) / .03); ir /= np.sqrt((ir ** 2).sum())
        er = np.zeros(n)
        for dl, g in zip((.0113, .0171, .0237, .0313, .0419, .0533), (.5, .42, .36, .30, .24, .18)): er[int(SR * dl * (1.07 if c else 1.))] += g * (1 if rg.random() > .5 else -1)
        er = sosfilt(butter(1, 4500, 'low', fs=SR, output='sos'), er); er /= np.sqrt((er ** 2).sum()); src = .72 * st[:, c] + .28 * st[:, 1 - c]
        w = fftconvolve(src, ir * .92 + er * .42)[:len(st)]; out.append(sosfilt(butter(2, 170, 'high', fs=SR, output='sos'), w))
    return st + wet * np.stack(out, 1)
def render(ev, dur, path, lufs_rms=.118):
    """ev：(時刻, 高さ, 強さ 0..1, 位置 -1..1, 音符の長さ秒, ばちの硬さ, 低音か)"""
    N = int(SR * dur); st = np.zeros((N, 2)); rg = np.random.default_rng(2)
    for i, (t, m, v, p, d, tone, bs) in enumerate(sorted(ev)):
        x = bar(int(m), float(np.clip(v * (1 + .035 * rg.normal()), .05, 1)), d, tone, i % 5, bs); a = int(round(t * SR))
        if a >= N: continue
        x = x[:N - a]; th = (p + 1) * np.pi / 4; lag = int(abs(p) * .00028 * SR)      # 左右は大きさと、ごくわずかな時間差で
        gl, gr = np.cos(th), np.sin(th); L0, R0 = (lag, 0) if p > 0 else (0, lag); st[a + L0:a + len(x), 0] += gl * x[:len(x) - L0]; st[a + R0:a + len(x), 1] += gr * x[:len(x) - R0]
    st = hall(st, WET); st = sosfilt(butter(2, 32, 'high', fs=SR, output='sos'), st, axis=0); tt = np.arange(N) / SR; st *= np.clip((dur - tt) / .5, 0, 1)[:, None]
    # 大きさ：ゆっくりした音量の調整だけ（0.4秒の窓で大きい所をなだらかに下げる）。波形は潰さない
    e = np.sqrt(np.convolve((st ** 2).mean(1), np.hanning(int(SR * .8)) / np.hanning(int(SR * .8)).sum(), 'same') + 1e-9) if False else None
    from scipy.ndimage import uniform_filter1d, maximum_filter1d
    e = np.sqrt(uniform_filter1d((st ** 2).mean(1), int(SR * .6)) + 1e-9); g = (e / np.percentile(e, 90)).clip(.25, 4) ** -.42; st *= uniform_filter1d(g, int(SR * .4))[:, None]
    st *= lufs_rms / np.sqrt((st ** 2).mean()); pk = maximum_filter1d(np.abs(st).max(1), int(SR * .006)); g = np.minimum(1, .86 / np.maximum(pk, 1e-6)); red = float((g < .999).mean()); st *= uniform_filter1d(g, int(SR * .004))[:, None]
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -.98, .98) * 32767).astype(np.int16).tobytes())
    return dict(peak=float(np.abs(st).max()), limited=red)
