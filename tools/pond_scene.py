# pond_scene.py — 蓮の池の場面データ（葉・かえる・波紋）を、時刻ごとに JSON にする。ならびと動きは kaerubowl と同じ（3つの輪）
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kaeruroad as R
TK, DUR, MID, NK, ENT, ONE, Q = R.TK, R.DUR, R.MID, R.NK, R.ENT, R.ONE, R.Q; A0 = -2.5; G = 24.0
RINGS = [(4.6, 16, 0.0), (3.1, 8, math.pi / 4), (1.75, 8, 0.0)]      # 輪の半径・1周の拍数・角度のずらし
# 12/29 持ち主「（小さくそろえた方が）可愛いかも」→ 葉は全部いちばん小さい大きさ。POND_BIG=1 で前の（音の長さ＝大きさ）
# 12/29 動画で見て「葉っぱの大きさ違った方がいいかも…」→ 音の長さ＝大きさにもどす。ただし差は前より小さく（.33/.52/.68。前は .33/.58/.78）。POND_SMALL=1 でそろえた版
def pk(k):
    b = TK[k] / Q; r = 0 if b < 16 - 1e-6 else 1 if b < 24 - 1e-6 else 2; rad, per, off = RINGS[r]; a = A0 + off + 2 * math.pi * (b - (0, 16, 24)[r]) / per; return np.array([rad * math.cos(a), rad * math.sin(a)])
PK = np.array([pk(k) for k in range(NK)]); PR = np.array([{.5: .33, 1.0: .52, 2.0: .68}[round(d / Q, 1)] for d in DUR]) if not os.environ.get('POND_SMALL') else np.full(NK, .33); TONE = np.array([(m - 60) / 9.0 for m in MID])      # 葉の大きさ＝音の長さ、色の明るさ＝音の高さ
COLS = [[.13, .78, .05, 0], [.22, .84, .04, 0], [.09, .72, .10, 0], [.28, .80, .03, 0]]      # あざやかな緑（持ち主「カエルはもっと青々（いわゆる鮮やかな緑）に」）
OUT0 = PK[0] / np.hypot(*PK[0]); TE = TK[NK - 1] + .5                                        # TE：池へ飛びこむ時刻（最後の葉をふんでから0.5秒）
T0 = -.9; TEND = ENT[3] + TK[NK - 1]; FPS = 60; NFV = int(round((TEND + 2.5 - T0) * FPS))   # 1匹めが跳んで入ってくる所から（12/29 持ち主「ちゃんと頭からやった方がいい」）、4匹めが飛びこんで波紋が広がるまで
HIDE = [0.0, -50.0, 0.0, .42, 1.0, 0.0, 0.0, 1.0]
HD = np.array([(PK[min(k + 1, NK - 1)] - PK[k]) if k < NK - 1 else -PK[k] for k in range(NK)]); HD = HD / np.hypot(HD[:, 0], HD[:, 1])[:, None]      # 葉をふんだかえるが次へ跳ぶ向き
def pads_at(t):
    """葉の位置・向きのずれ・沈み（12/29 持ち主「はすも動いた方がいい」）。水に浮いてゆっくりゆれ、ふまれると沈んで押され、ゆれながら戻る"""
    k = np.arange(NK); ph = k * 2.399; pos = PK + .05 * np.stack([np.sin(t * .8 + ph), np.cos(t * .63 + ph * 1.7)], 1); ang = .07 * np.sin(t * .55 + ph * .9); dip = .006 * np.sin(t * 1.3 + ph)
    for b in range(4):
        e = t - ENT[b] - TK[:NK]; m = (e >= 0) & (e < 4.0); w = np.where(m, np.exp(-np.maximum(e, 0) / .55), 0.0)
        dip += .055 * w * np.cos(e * 7.5) * m; pos -= HD * (.13 * w * np.sin(np.maximum(e, 0) * 5.0))[:, None] * (.6 + .4 * (PR < .5))[:, None]; ang += .16 * w * np.sin(np.maximum(e, 0) * 4.2) * np.where(k % 2 == 0, 1, -1)
    return pos, ang, dip
SIDE = np.stack([-HD[:, 1], HD[:, 0]], 1) * np.where(np.arange(NK) % 2 == 0, 1, -1)[:, None]; DROPK = np.nonzero(DUR >= Q - 1e-6)[0]; DT = Q / 2      # 水玉がはねる葉（1拍以上の音）と、はねてから水に落ちるまで＝半拍
def drops_at(t):
    """裏拍の水玉（12/29 持ち主「水玉とかでうらはくとれない？」）。かえるが葉をふむと葉の上の水玉が1つはね、半拍あとに水へ落ちて小さな輪をつくる"""
    dr = []; rp = []
    for b in range(4):
        for k in DROPK:
            e = t - ENT[b] - TK[k]
            if 0 <= e < DT: p = PK[k] + SIDE[k] * (.12 + (PR[k] + .30) * e / DT); dr.append([float(p[0]), float(.07 + .5 * 90 * e * (DT - e)), float(p[1]), .065])
            elif DT <= e < DT + 1.1: p = PK[k] + SIDE[k] * (PR[k] + .42); rp.append((e - DT, [float(p[0]), float(p[1]), float(e - DT), .45]))
    return dr, rp
DROPT = sorted((ENT[b] + TK[k] + DT, b) for b in range(4) for k in DROPK)      # 水玉が水に落ちる時刻（音をつける）
def frog(tau, PK=PK):
    """(x, 高さ, z, 向き, とび, つぶれ)。いないときは None"""
    if tau < -.6: return None
    if tau < 0:                                                    # 外から跳んで入ってくる
        e = tau + .6; p = PK[0] + OUT0 * 3.0 * (-tau / .6); return [p[0], .5 * G * e * (.6 - e), p[1], -OUT0, min(1, e / .08) * min(1, -tau / .1), 1.0]
    j = min(NK - 1, int(np.searchsorted(TK, tau, "right")) - 1); e = tau - TK[j]
    if j == NK - 1:                                                # 最後の葉から池のまん中へ飛びこむ
        if e > .95: return None
        p = PK[j] * max(0, 1 - e / .5); hd = -PK[j] / np.hypot(*PK[j]); y = .5 * G * e * (.5 - e) if e < .5 else -(e - .5) * 2.4; return [p[0], y, p[1], hd, min(1, e / .08), 1.0]
    D = DUR[j]; u = e / D; p = PK[j] + (PK[j + 1] - PK[j]) * u; hd = (PK[j + 1] - PK[j]); hd = hd / np.hypot(*hd); y = .5 * G * e * (D - e)
    fl = min(1, e / .08) * min(1, (D - e) / .10) if D > .2 else .0; sq = 1 - .22 * math.exp(-e / .05); return [p[0], y, p[1], hd, fl, sq]
def scene(t):
    PKt, ang, dip = pads_at(t); lit = np.zeros(NK); rips = []; frogs = []
    for b in range(4):
        tau = t - ENT[b]; f = frog(tau, PKt)
        if tau >= 0:
            e = tau - TK[:NK]
            for k in np.nonzero((e >= 0) & (e < 2.2))[0]:
                rips.append((e[k], [float(PK[k, 0]), float(PK[k, 1]), float(e[k]), float(.5 + .5 * min(1, DUR[k] / .9))]))
                if e[k] < 1.0: lit[k] = max(lit[k], b + .999 * .5 * math.exp(-e[k] / .3))
            if 0 <= tau - TE < 3.0: rips.append((tau - TE, [0.0, 0.0, float(tau - TE), 2.2])); rips.append((tau - TE + .001, [0.0, 0.0, float(tau - TE) * .55, 1.4]))   # 飛びこみの波紋（大小2つ）
        if f is None: frogs.append(HIDE); continue
        j = min(NK - 1, int(np.searchsorted(TK, max(tau, 0), "right")) - 1); frogs.append([float(f[0]), float(f[1] + .03 - (dip[j] if (f[4] == 0 and tau >= 0) else 0)), float(f[2]), .42, float(f[3][0]), float(f[3][1]), float(f[4]), float(f[5])])
    drops, rp = drops_at(t); rips = [r for _, r in sorted(rips + rp, key=lambda q: q[0])[:32]]
    pads = [[float(PKt[k, 0]), float(PKt[k, 1]), float(PR[k]), float(math.atan2(-PK[k, 1], -PK[k, 0]) + math.sin(k * 12.9898) * .9 + ang[k]), float(dip[k]), float(.72 + .5 * TONE[k]), float(lit[k]), float((k * 0.7548) % 1)] for k in range(NK)]
    return {"pads": pads, "frogs": frogs, "cols": COLS, "rips": rips, "drops": drops[:16]}
if __name__ == "__main__":
    json.dump(scene(float(sys.argv[1])), open(sys.argv[2], "w"))
