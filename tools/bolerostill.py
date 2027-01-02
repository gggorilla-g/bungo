# bolerostill.py — ボレロの坂、静止画の試作（1/3 持ち主「はい」＝始まりと終わり近くの2枚）
#   列0＝小太鼓の2小節のリズム（169回）。列 k＝k 回めの旋律で入る玉。だれも抜けないので、始まりは1列、最後の主題では19列
#   音は Nicolas Sceaux の総譜（github.com/nsceaux/ravel_bolero、CC0）から読む。最後の主題の列の割りふりは練習番号17の総譜をもとに、1列＝1種類の動き（旋律・リズム・拍）に整理したもの
#   使い方：bolerostill.py o.png start|end 拍   S（1=1280x720）SPP AZ EL D FL CXF CYF、SRC=総譜の置き場所
import sys, os, re, math, subprocess, ctypes, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); E = lambda k, d: float(os.environ.get(k, d))
from PIL import Image
SRC = open(os.environ.get('SRC', '/home/claude/nsceaux/ravel_bolero') + '/common.ily').read()
STEP = dict(do=0, re=2, mi=4, fa=5, sol=7, la=9, si=11)
def body(name):
    s = SRC[re.search(r'^' + name + r' =', SRC, re.M).start():]; i = s.index('#{') + 2 if s[:400].find('#{') >= 0 and 'define-music' in s[:200] else s.index('{') + 1
    return s[i:s.index('#}')] if 'define-music' in s[:200] else s[i:s.index('\n}')]
def parse(s):   # 絶対音高・長さの引きつぎ・3連・タイだけを読む
    s = re.sub(r'%.*', '', s); s = re.sub(r"\\once\\override[^\n]*", '', s); s = re.sub(r'\\new Voice << \$voice-modifier \{([^}]*)\} >>', r'\1', s); s = re.sub(r'\\noBeam|\\breathe|\$voice-modifier|[\^_]_|\^>|->|-_|-\.', ' ', s)
    out, t, d, tr, tie = [], 0., 1., 1., False
    for m in re.finditer(r"\\tuplet 3/2 \{|\}|(do|re|mi|fa|sol|la|si|r|s(?![a-z]))(dd|d|bb|b)?([',]*)[!?]?(\d+\.?)?(\*2/3)?|~", s):
        k = m.group(0)
        if k.startswith('\\tuplet'): tr = 2 / 3
        elif k == '}': tr = 1.
        elif k == '~': tie = True
        else:
            if m.group(4): d = 4 / int(m.group(4).rstrip('.')) * (1.5 if m.group(4).endswith('.') else 1)
            L = d * tr * (2 / 3 if m.group(5) else 1)
            if m.group(1) in 'rs':
                if out: out[-1][1] += L   # 休みの間も板は続く
            else:
                p = 48 + STEP[m.group(1)] + {'d': 1, 'dd': 2, 'b': -1, 'bb': -2, None: 0}[m.group(2)] + 12 * (m.group(3).count("'") - m.group(3).count(','))
                if tie and out and out[-1][2] == p: out[-1][1] += L
                else: out.append([t, L, p])
            tie = False; t += L
    return out, t
R1 = [.5] + [1 / 6] * 3 + [.5] + [1 / 6] * 3 + [.5, .5]; R2 = [.5] + [1 / 6] * 3 + [.5] + [1 / 6] * 9; assert abs(sum(R1 + R2) - 6) < 1e-9
def loop(durs, pits, b0, b1):
    P_ = sum(durs); o = []; n = math.floor(b0 / P_)
    while n * P_ < b1:
        t = n * P_
        for d, p in zip(durs, pits):
            if b0 - 1e-6 <= t < b1: o.append([t, d, p])
            t += d
        n += 1
    return o
def tile(mel, total, b0, b1, off=0): return [[t + off + n * total, d, p] for n in range(-2, 3) for t, d, p in mel if b0 - 1e-6 <= t + off + n * total < b1]
RY = lambda a, b: [a] * 8 + [b] * 2 + [a] * 5 + [b] * 9
S = E('S', 1.5); W, H = int(1280 * S), int(720 * S); mode, now = sys.argv[2], float(sys.argv[3])
STR = 2.; VZ, VY = 2.25 * STR, 1.125 * STR; PH = .033; LW, RB, G, Q = 2.97, .57, 18., 60 / 72
SN = lambda a, b: loop(R1 + R2, [60] * 24, a, b); SNARE = lambda a, b: loop(R1 + R2, [67] * (len(R1) + len(R2)), a, b)
A, la = parse(body('themeA')); BI, lb = parse(body('themeFinal')); BQ, lq = parse(body('themeFinalQuarte')); BS, ls_ = parse(body('themeFinalSixteBase')); print('主題A', len(A), '音', la, '拍  最後', len(BI), lb, len(BQ), lq, len(BS), ls_)
b0, b1 = now - E('BACK', 14), now + E('FWD', 14)
rh = lambda a, b: loop(R1 + R2, (RY(a, b))[:len(R1 + R2)], b0, b1); bt = lambda p, n: loop([1, 1, .5, .5][:n] if n == 4 else [1] * 5 + [.5, .5], p, b0, b1)
if mode == 'start': L = [loop(R1 + R2, [67] * len(R1 + R2), b0, b1)]
else:
    M = lambda m, n: [x for x in tile(m, n, b0, b1)]
    BL = [48, 48, 43, 48, 48, 43, 43]
    L = [loop(R1 + R2, [67] * len(R1 + R2), b0, b1),
         rh(76, 74), rh(64, 62), bt([48, 60, 60, 60], 4), rh(72, 71), rh(79, 76), M(BI, lb), M([[t, d, p - 12] for t, d, p in BI], lb), M(BI, lb), rh(67, 67), rh(74, 72), bt([64, 64, 62, 64, 64, 62, 62], 7), bt(BL, 7),
         M(BI, lb), M(BQ, lq), rh(79, 79), rh(72, 71), M(BS, ls_), M(BI, lb)]
lin = lambda c: np.where(np.asarray(c, float) <= .04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + .055) / 1.055) ** 2.4)
WOOD = dict(drum=([.34, .20, .13], [.46, .29, .19]), pale=([.74, .60, .44], [.95, .86, .70]), dark=([.38, .255, .175], [.66, .48, .33]), red=([.55, .30, .185], [.84, .57, .38]), gold=([.66, .44, .22], [.95, .75, .45]))   # くるみ（小太鼓）／かえで（フルート）／ウォルナット（クラリネット・オーボエ）／さくら（ファゴット・弦）／けやき（金管・サックス）
KIND = 'drum pale dark red dark dark gold gold gold gold dark gold dark red red red red gold red'.split()
NL = len(L); BX, LS, up_ = [], [0], 0
for a, N in enumerate(L):
    N.sort(); N = [[t, (N[i + 1][0] if i < len(N) - 1 else t + d) - t, m] for i, (t, d, m) in enumerate(N)]; L[a] = N; PB = 0 if a == 0 else PH
    N = [[t + j * d / k, d / k, m] for t, d, m in N for k in [max(1, math.ceil(d / E('CAP', 1.01)))] for j in range(k)]; L[a] = N   # 長くのばす音は1拍ずつの段に分ける（1枚のままだと坂から水平に突き出して形がこわれる）
    Y = [-t * VY + (m - 71) * PB for t, d, m in N]; bk = [.6 if i == 0 else .28 if min(N[i][1], N[i - 1][1]) < .3 else max(.28, min(.5 * VZ * N[i][1], math.sqrt(2 * max(.05, Y[i - 1] - Y[i]) / G) * VZ / Q)) for i in range(len(N))] + [0.]; up_ += sum(Y[i + 1] > Y[i] + 1e-6 for i in range(len(N) - 1))
    if a == 0: bk = [.28] * len(N) + [0.]
    for i, (t, d, m) in enumerate(N):
        u = min(1, max(0, (m - 55) / 30)); c = np.array([.66, .43, .26]) * (1 - u) + np.array([.95, .80, .56]) * u
        if a == 0: c = np.array([.40, .245, .155])   # 小太鼓の列だけ濃い木。最初から最後まで変わらない
        if E('TIM', 0):   # 1/3 持ち主「パートごとに単色になるのも、色が氾濫してカラフルになりすぎるのも避けたい」→ 全部木のまま、楽器の仲間ごとに樹種を変える。明るさは高さ＋1枚ごとの個体差で、となりの列と幅が重なる
            lo, hi = WOOD[KIND[a]]; j = ((int(round(t * 12)) * 7919 + a * 104729) * 2654435761 % 2 ** 32) / 2 ** 32; j2 = ((int(round(t * 12)) * 31337 + a * 7) * 2654435761 % 2 ** 32) / 2 ** 32
            u = min(1, max(0, (m - 50) / 38)); u = min(1, max(0, .5 + (u - .5) * .7 + (j - .5) * E('JIT', .55))); k_ = 1. if a == 0 else E('TIM', 0); w_ = np.array(lo) * (1 - u) + np.array(hi) * u; base = np.array([.66, .43, .26]) * (1 - u) + np.array([.95, .80, .56]) * u; c = base * (1 - k_) + w_ * k_; c = c * (1 + .05 * (j2 - .5) * np.array([1, 0, -1]))
        BX.append([LW * a + .035, LW * (a + 1) - .035, Y[i], t * VZ - bk[i], (t + d) * VZ - bk[i + 1] - .025, *lin(c)])
    LS.append(len(BX))
BX = np.array(BX, np.float32); LS = np.array(LS, np.int32); print('列', NL, '板', len(BX), '登る段', up_)
SLP = VY / VZ; OFF = float((BX[:, 2] + SLP * BX[:, 4]).max()) + .8; az, el, D = math.radians(E('AZ', -35)), math.radians(E('EL', 36)), E('D', 22.7 if mode == 'start' else 90); FL = E('FL', 1600) * S; CX, CY = W * E('CXF', .5), H * E('CYF', .5)
back = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); fw = -back; rt = np.cross(fw, [0, 1., 0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw)
at = np.array([LW * E('AT', .5 if mode == 'start' else NL / 2), -now * VY + .5, now * VZ]); C0 = at + back * D
so = f'/tmp/bolero{os.getpid()}.so'; subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-w', os.path.join(HERE, 'canonreal.c'), '-o', so, '-lm']); LIB = ctypes.CDLL(so); os.remove(so); ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
PR = np.array([SLP, OFF, FL, CX, CY, *C0, *fw, *rt, *up, W, H, -.52, .80, .36, .17], np.float32); LIB.silver(1); LIB.setup(NL, ptr(LS), ptr(BX), ptr(PR))
key, amb, pos, nor, alb = [np.zeros((H, W, 3), np.float32) for _ in range(5)]; ids = np.zeros((H, W), np.int32); LIB.still(int(E('SPP', 16)), ptr(key), ptr(amb), ptr(pos), ptr(nor), ptr(ids), ptr(alb))
yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot((xx - W / 2) / (W * .56), (yy - H * .5) / (H * .72)); bg = (lin(np.array([.17, .115, .08])) * (np.clip(1.08 - rr, 0, 1) ** 1.5)[..., None] * .35 + .0006).astype(np.float32)
bl, lit = [], np.zeros((len(BX), 3), np.float32); gl = np.array([.42, .36, .29])
for a, N in enumerate(L):
    TT = np.array([n[0] for n in N]); z = now * VZ; B_ = BX[LS[a]:LS[a + 1]]; d = np.maximum(0, np.maximum(B_[:, 3] - z, z - B_[:, 4])); m = d < RB
    bl.append([LW * (a + .5), float((B_[m, 2] + np.sqrt(RB ** 2 - d[m] ** 2)).max()), z, RB, *gl, 1.]); e = (now - TT) * Q; lit[LS[a]:LS[a + 1]] = (np.where(e >= 0, np.exp(-np.maximum(e, 0) / .25), 0)[:, None] * gl * .5)
bl.sort(key=lambda p: -(np.array(p[:3]) - C0) @ fw); AA = np.array(bl, np.float32); SG = np.zeros((1, 2), np.int32); out = np.zeros((H, W, 3), np.float32); LIB.frame(*[ptr(a) for a in (key, amb, pos, nor, ids, alb)], ptr(bg), len(bl), ptr(AA), 0, ptr(SG), ptr(lit), ctypes.c_float(.05), ptr(out))
pool = (1.12 - .55 * np.clip(rr * 1.1, 0, 1.25) ** 2).clip(.15, 2)[..., None]; x = out * pool * E('EXP', .62); x = x * (1 + x / 5.) / (1 + x * .62) * 1.05; x = np.clip(x, 0, 1); x = np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
Image.fromarray((x * 255 + .5).astype(np.uint8)).save(sys.argv[1])
