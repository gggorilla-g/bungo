# sndlist.py — 作った音の一覧（同じフレーズで聞きくらべ）。12/12 持ち主「作った一覧出せよ」「音だけ」→ build_snd/sounds.wav
import sys, os, numpy as np, wave
sys.path.insert(0, "tools"); import kalimba as K, pleasant as P
SR = K.SR
PH = [62, 66, 69, 74, 69, 66, 62]          # D F# A D A F# D（同じフレーズで聞きくらべ）
STEP = .26
def norm(x): x = np.asarray(x, np.float32); return x / (np.abs(x).max() + 1e-9)
def res(x, sr):
    if sr == SR: return x
    import scipy.signal as ss; return ss.resample_poly(x, SR, sr).astype(np.float32)
items = [
 ("木の板（knock wood）", lambda m: K.knock(m, .8, "wood")),
 ("竹（knock bamboo）", lambda m: K.knock(m, .8, "bamboo")),
 ("空洞のある木（knock hollow）", lambda m: K.knock(m, .8, "hollow")),
 ("ガラス（knock glass）", lambda m: K.knock(m, .8, "glass")),
 ("石（knock stone）", lambda m: K.knock(m, .8, "stone")),
 ("ビードロ（knock vidro）", lambda m: K.knock(m, .8, "vidro")),
 ("カロ・硬い（karo）", lambda m: K.karo(m + 12, .8, False, .8)),
 ("コロ・やわらかい（karo）", lambda m: K.karo(m + 12, .8, False, .1)),
 ("カリンバ（kalimba）", lambda m: K.note(m, .8)),
 ("鐘（bell）", lambda m: K.bell(m + 12, .8)),
]
for nm, inst in [("フェルトピアノ", "felt"), ("チェレスタ", "celesta"), ("グラス", "glass"), ("グラス・短い", "glass_dry"), ("ハープ", "harp"), ("マリンバ", "marimba"), ("オルゴール", "orgel"), ("ハープ・はじく", "harp_pluck")]:
    items.append((f"{nm}（{inst}）", (lambda i: (lambda m: res(norm(P.render(m, i, .7) if hasattr(P, 'render') else P.tone(m, i, .7)), P.SR)))(inst)))
segs = []; t = 0.0; lines = []
for k, (nm, f) in enumerate(items):
    L = len(PH) * STEP + 1.6; seg = np.zeros(int(SR * L), np.float32)
    for j, m in enumerate(PH):
        y = norm(f(m)) * .5; a = int(j * STEP * SR); b = min(len(seg), a + len(y)); seg[a:b] += y[:b - a]
    segs.append(seg); lines.append(f"{k + 1:2d}. {int(t // 60)}:{t % 60:04.1f}  {nm}"); t += L
x = np.concatenate(segs); x *= .8 / np.abs(x).max()
with wave.open("build_snd/sounds.wav", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
print("\n".join(lines))
