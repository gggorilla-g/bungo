# canonlongstill.py — カノン全曲の横長版、静止画の試作。1/2 持ち主「長尺だったら横ストロークなななめ上アングルでボール追っかけで全旋律作って一列ずつで1個ずつ追加されていって一個ずつ死んでいく」
#   27列＝曲の54小節を2小節ずつ、左から曲の順。1列は同じ2小節が3回ぶんの坂。玉は2小節ごとに右の列へ1個ずつ入り、3回弾いて終わる＝いつも3個＝原曲の3声部と同じ重なり
#   光の計算は canonreal.c。使い方：canonlongstill.py o.png wide|track 列の番号（小数で途中）   S（1=1280x720）、SPP
import sys, os, math, subprocess, ctypes, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); E = lambda k, d: float(os.environ.get(k, d))
import canonfull as F, trendkit as TK
from PIL import Image, ImageDraw
S = E('S', 1.5); W, H = int(1280 * S), int(720 * S); Q, P, NP, NL = 1., 8., 3, 27; LW = 2.97; RB = .57; BK = .60; PH = E('PH', .033); STR = E('STR', 2.0); VZ, VY = 2.25 * STR, 1.125 * STR;  # STR＝板の伸び（1.5倍ゆっくりにして玉の速さは同じ。1/2 持ち主「で長くなるんじゃない今ガッチリ詰まってるから」）
# 1/2 持ち主「もう少し伸ばしますか。ディティールが見える分段差の矛盾が目立つ」→ 下り坂なのに次の板が高い所（1.5倍・1半音.11 で 592段のうち106段）を0にする：STR/PH が 60.4 以上（17半音を16分音符で上がる所が限界）なら必ず下る
X0 = -LW * NL / 2
ALL = F.notes(1.0); lin = lambda c: np.where(np.asarray(c, float) <= .04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + .055) / 1.055) ** 2.4)
def cut(q): b = 8. * q; return [(n[0] - b, min(n[1], b + 8 - n[0]), n[3]) for n in ALL if b - 1e-6 <= n[0] < b + 8 - 1e-6]
LN = [[(t + 8 * c, d, m) for c in range(NP) for t, d, m in cut(q)] for q in range(NL)]
BX, LS = [], [0]
for a, L in enumerate(LN):
    for t, d, m in L: u = min(1, max(0, (m - 59) / 24)); BX.append([X0 + LW * a + .035, X0 + LW * (a + 1) - .035, -t * VY + (m - 71) * PH, t * VZ - BK, (t + d) * VZ - BK - .025, *lin(np.array([.66, .43, .26]) * (1 - u) + np.array([.95, .80, .56]) * u)])
    LS.append(len(BX))
print('登る段', sum(BX[i + 1][2] > BX[i][2] + 1e-6 for a in range(NL) for i in range(LS[a], LS[a + 1] - 1)), '/', len(BX)); BX = np.array(BX, np.float32); LS = np.array(LS, np.int32); SLP = VY / VZ; OFF = float((BX[:, 2] + SLP * BX[:, 4]).max()) + .8; ZL = NP * P * VZ
mode, now = sys.argv[2], float(sys.argv[3]); nrm = lambda v: v / np.linalg.norm(v); az, el = math.radians(E('AZ', -20 if mode == 'wide' else -24)), math.radians(E('EL', 42 if mode == 'wide' else 40)); FL = E('FL', 1900) * S
back = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); fw = -back; rt = nrm(np.cross(fw, [0, 1., 0])); up = np.cross(rt, fw)
if mode == 'wide': pts = np.array([[x, -z * SLP + h, z] for x in (X0, -X0) for z in (0, ZL) for h in (-1, 2)]); mx, my = .46, .40; CYc = H * .545
elif mode == 'close':   # いちばん新しい玉を近くで追う（1/2 持ち主「全体写すというよりもっと寄る感」）
    a_ = int(now); zc = (now % 1) * P * VZ; xc = X0 + LW * (a_ + .5); hw = E('HW', 7); pts = np.array([[xc + dx, -zc * SLP + dy, zc + dz] for dx in (-hw, hw) for dy, dz in ((-2, 3), (2, -3))]); mx, my = .5, 9.; CYc = H * E('CYF', .60)
else: k = now - 1; xc = X0 + LW * (k + .5); zc = (P * 1. + (now % 1) * P) * VZ + P * VZ * .15; pts = np.array([[xc + dx, -(zc + dz) * SLP, zc + dz] for dx in (-E('DX', 5), E('DX', 5)) for dz in (-E('DZ', 22), E('DZ', 22))]); mx, my = .5, .5; CYc = H * .5
at = pts.mean(0); D = 20.
for _ in range(60):   # 画面に収まる距離と中心を求める
    C0 = at + back * D; v = pts - C0; w = v @ fw; px, py_ = FL * (v @ rt) / w, FL * (v @ up) / w; at = at + rt * (px.max() + px.min()) / 2 * D / FL + up * (py_.max() + py_.min()) / 2 * D / FL; D *= max((px.max() - px.min()) / 2 / (W * mx), (py_.max() - py_.min()) / 2 / (H * my))
C0 = at + back * D; print('カメラ距離', round(D, 1), '板', len(BX))
so = '/tmp/canonlong.so'; subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-w', os.path.join(HERE, 'canonreal.c'), '-o', so, '-lm']); LIB = ctypes.CDLL(so); ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
PR = np.array([SLP, OFF, FL, W / 2, CYc, *C0, *fw, *rt, *up, W, H, -.52, .80, .36, .17], np.float32); LIB.silver(1); LIB.setup(NL, ptr(LS), ptr(BX), ptr(PR))
key, amb, pos, nor, alb = [np.zeros((H, W, 3), np.float32) for _ in range(5)]; ids = np.zeros((H, W), np.int32); LIB.still(int(E('SPP', 16)), ptr(key), ptr(amb), ptr(pos), ptr(nor), ptr(ids), ptr(alb))
yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot((xx - W / 2) / (W * .56), (yy - H * .54) / (H * .72)); bg = (lin(np.array([.17, .115, .08])) * (np.clip(1.08 - rr, 0, 1) ** 1.5)[..., None] + .0008).astype(np.float32)
bl, lit = [], np.zeros((len(BX), 3), np.float32); gl = np.array([.42, .36, .29])
for a in range(NL):
    tau = (now - a) * P
    if not 0 <= tau < NP * P: continue
    TT = np.array([n[0] for n in LN[a]]); k = int(np.searchsorted(TT, tau + 1e-9, 'right')) - 1; z = tau * VZ; B_ = BX[LS[a]:LS[a + 1]]; d = np.maximum(0, np.maximum(B_[:, 3] - z, z - B_[:, 4])); m = d < RB
    bl.append([X0 + LW * (a + .5), float((B_[m, 2] + np.sqrt(RB ** 2 - d[m] ** 2)).max()), z, RB, *gl, 1.]); e = tau - TT; lit[LS[a]:LS[a + 1]] += (np.where(e >= 0, np.exp(-np.maximum(e, 0) / .22), 0)[:, None] * gl * .55).astype(np.float32)
bl.sort(key=lambda b: b[2]); A = np.array(bl, np.float32); SG = np.zeros((1, 2), np.int32); out = np.zeros((H, W, 3), np.float32)
LIB.frame(*[ptr(a) for a in (key, amb, pos, nor, ids, alb)], ptr(bg), len(bl), ptr(A), 0, ptr(SG), ptr(lit), ctypes.c_float(.05), ptr(out))
if mode == 'close':   # 寄りの画だけ、玉にピントを合わせて手前と奥を少しぼかす
    import cv2; zb = float((np.array(bl[0][:3]) - C0) @ fw) if len(bl) == 1 else float((np.array(min(bl, key=lambda b: b[2])[:3]) - C0) @ fw); dz = np.where(ids >= 0, (pos - C0.astype(np.float32)) @ fw.astype(np.float32), zb * 3); coc = np.clip((np.abs(dz - zb) / np.maximum(dz, 1) - .07) * E('DOF', 11) * S, 0, 7 * S).astype(np.float32); coc = cv2.GaussianBlur(coc, (0, 0), 2 * S); lv = [0, 1.5 * S, 3.5 * S, 7 * S]; im_ = [out] + [cv2.GaussianBlur(out, (0, 0), v * .6) for v in lv[1:]]; o2 = np.zeros_like(out)
    for i in range(4): wt = np.interp(coc, lv, np.eye(4)[i]).astype(np.float32); o2 += im_[i] * wt[..., None]
    out = o2
pool = (1.12 - .55 * np.clip(rr * (.8 if mode == 'wide' else 1.2 if mode == 'close' else 1), 0, 1.25) ** 2).clip(.15, 2)[..., None]; x = out * pool * E('EXP', .62); x = x * (1 + x / 5.) / (1 + x * .62) * 1.05; x = np.clip(x, 0, 1); x = np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
Image.fromarray((x * 255 + .5).astype(np.uint8)).save(sys.argv[1])
