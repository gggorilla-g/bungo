# geartooth.py — 8つの歯車の実験：42枚の歯を1枚減らして41枚にすると、次に全部そろうのはいつか（12/24）
#   噛み合いの速さは gearcanon と同じ（毎秒28歯）。ほかの7個は30秒ごとに必ずそろう。41枚の1個だけは30秒で20と20/41回転
#   → 30秒ごとの位置が41通りを1度ずつ通り、全部そろうのは 30×41＝1230秒（20分30秒）後。1分後は歯1枚分だけ足りない
#   ショート：t=-0.4〜32.0秒（そろう瞬間から始まり、30秒で1つだけそろわない）。答えは動画に出さない
#   python3 tools/geartooth.py check|stills t,t|audio|part a b out
import sys, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gearcanon.py")).read().split('if __name__ == "__main__":')[0]
def r(a, b):
    global src
    assert src.count(a) == 1, (src.count(a), a[:60]); src = src.replace(a, b)
r("Z = [24, 42,", "Z = [24, 41,"); r("NN = [MM // z for z in Z]", "NN = [MM / z for z in Z]"); r("TT, OFF = 30.0, .7;", "TT, OFF = 30.0, -.4;"); r('BD = "build_gear"', 'BD = "build_tooth"')
r("vt = (t - OFF) % TT; tr", "vt = t - OFF; tr"); r(" * (1 - sm(28.6, 30, vt))", ""); r("t = (vt + OFF) % TT; im", "t = vt + OFF; im"); r(" * (1 - sm(29.4, 30, vt)) ;", ";"); r("allhit = math.exp(-t / .35)", "allhit = math.exp(-t / .35) if t >= 0 else 0")
r("c = int((t + 1e-6) // CHL) % 8; tn", "c = int(((t + 1e-6) % TT) // CHL) % 8; tn")
r('"8つの歯車でカノン進行を鳴らすと？", 60', '"歯車の歯を1枚だけ減らしてみた", 60'); r('"すべてが揃った。" if vt >= TT - OFF - 1e-6 else "30秒後、すべてが揃う。", 72', '"1つだけそろわなかった" if t >= TT - 1e-6 else "次に全部そろうまで何秒かかる？", 66')
r('f"{NN[i]}回転", font=T.fnt(26, False), fill=(168, 150, 128, 255)', '"42→41枚" if i == 1 else f"{Z[i]}枚", font=T.fnt(30 if i == 1 else 26, i == 1), fill=(GLD if i == 1 else (168, 150, 128)) + (255,)')
r('"" if vt >= TT - OFF - 1e-6 else f"あと{lf}秒"', 'f"{max(0, int(t + 1e-6))}秒"'); r('"EIGHT GEARS PLAY THE CANON"', '"ONE TOOTH LESS"')
assert src.count("t % (TT / NN[i])") == 2; src = src.replace("t % (TT / NN[i])", "(t + 1e-7) % (TT / NN[i])").replace("-(t % (TT / n))", "-((t + 1e-7) % (TT / n))")
exec(src)
DUR = 32.4
def ev2(a, b): return sorted((k * TT / NN[i], i) for i in range(NG) for k in range(math.ceil(a * NN[i] / TT - 1e-9), int(b * NN[i] / TT) + 1))
def audio2(path):
    pre = 4.0; n = int((DUR + pre + 4) * SR); y = np.zeros((n, 2)); lv = [1.0, .82, .72, .64, .56, .50, .44, .38]
    for t, i in ev2(OFF - pre, OFF + DUR):
        x = voice(names(int(((t + 1e-6) % TT) // CHL) % 8)[VO[i]], VO[i] / 7) * lv[VO[i]]; s = int(round((t - OFF + pre) * SR)); pan = .5 + .14 * SIDE[i]
        if s < 0: continue
        x = x[:n - s]; y[s:s + len(x), 0] += x * math.cos(pan * math.pi / 2); y[s:s + len(x), 1] += x * math.sin(pan * math.pi / 2)
    rg = np.random.default_rng(5); L = int(1.5 * SR); ir = rg.normal(0, 1, (L, 2)) * np.exp(-np.arange(L) / SR / .36)[:, None]; F = np.fft.rfft(y, axis=0); I = np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); fr = np.fft.rfftfreq(n, 1 / SR)
    wet = np.fft.irfft(F * I * (1 / (1 + (fr / 2600) ** 2) * (fr > 140))[:, None], n, axis=0); y = y + wet * (.13 * np.sqrt((y ** 2).mean()) / np.sqrt((wet ** 2).mean())); y = y[int(pre * SR):int(pre * SR) + int(DUR * SR)]; k = int(.01 * SR); y[:k] *= np.linspace(0, 1, k)[:, None]; k = int(.7 * SR); y[-k:] *= (np.cos(np.linspace(0, math.pi, k)) * .5 + .5)[:, None]; y /= np.abs(y).max()
    for k in range(3):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); s = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(s.split("I:")[1].split()[0])
        if k < 2: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .62, np.sign(y) * (.62 + .22 * np.tanh((np.abs(y) - .62) / .22)), y)
    print(" ".join(s.split()), "音", len(ev2(OFF, OFF + DUR)))
def check2():
    print("中心間のずれ", max(abs(math.hypot(CX[i] - CX[i + 1], CY[i] - CY[i + 1]) - R[i] - R[i + 1]) for i in range(7)), "全部そろうまで", math.lcm(*Z) / 28, "秒"); worst = -9
    for i in range(7):
        a = math.atan2(CY[i + 1] - CY[i], CX[i + 1] - CX[i]); yy, xx = np.mgrid[-60:60:241j, -60:60:241j]; px, py = CX[i] + R[i] * math.cos(a) + xx, CY[i] + R[i] * math.sin(a) + yy
        for t in list(np.linspace(0, 1 / 28, 8, endpoint=False)) + [17.013, 31.77, 611.3]: s = [tooth_sd(j, np.hypot(px - CX[j], py - CY[j]), np.arctan2(py - CY[j], px - CX[j]) - ang(j, t)) for j in (i, i + 1)]; worst = max(worst, float(np.minimum(*s).max()))
    print("歯の食いこみ（正ならぶつかる）", round(worst, 3)); 
    for t in (0, 30, 60, 1170, 1200, 1230): print(t, "秒 線の上の玉", sum(abs((t * n / TT + .5) % 1 - .5) < 1e-6 for n in NN))
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "check": check2()
    elif c == "stills":
        for n, t in enumerate(float(q) for q in sys.argv[2].split(",")): Image.fromarray(frame(round((t - OFF) * FPS))).save(f"{BD}/s{n}.png")
    elif c == "audio": audio2(f"{BD}/a.wav")
    elif c == "part": part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
