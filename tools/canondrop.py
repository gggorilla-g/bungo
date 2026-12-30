# canondrop.py — 落とす高さで、ずれを決める（止め絵の試作）
#   きまり：後ろの玉は坂の入口の真上から落ちる。落ちる時間＝前の玉とのずれ。時間は高さの平方根なので、ずれ2倍には高さ4倍
#           1拍=高さ1、2拍=4、4拍=16、8拍（本物のカノン）=64。塔の重さの値は動画用（比は守る）
#   使い方: python3 tools/canondrop.py still out.png <秒>
import os, sys, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "canonbowl.py")).read().split('if __name__ == "__main__":')[0]
def rep(a, b):
    global src
    assert a in src, a; src = src.replace(a, b)
rep("DD, FF, CYS = 2600.0, 2130.0, 1010.0", "DD, FF, CYS = 20000.0, 8000.0, 1500.0")
rep("for b in range(3):\n        tau = (t - ENT[b]) % LOOP", "for b in range(1):\n        tau = (t - ENT[b]) % LOOP")
rep('T.fit_text(dr, (W / 2, 190), "同じ木琴の坂に", 64, 980, (255, 214, 128, 255)); T.fit_text(dr, (W / 2, 274), "玉を3つ落とすと？", 64, 980, (246, 238, 226, 255))', "labels(dr)")
rep('if a > 0: T.fit_text(dr, (W / 2, 1650), "遅れて落とすだけでカノンになる", 50, 980, (255, 226, 150, a))', "pass")
rep('dr.text((W / 2, 1730), "SAME SLOPE, THREE BALLS, 4.8 SECONDS APART"', 'dr.text((W / 2, 1790), "DROP HEIGHT SETS THE DELAY   4x HIGHER = 2x LATER"')
rep("return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)", "tower(buf); return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)")
UNIT = 2800 / 64.0; STEPS = [(1, 1), (2, 4), (4, 16), (8, 64)]      # (ずれの拍, 高さの倍)
def tower(buf):
    x, z, y0 = PK[0, 0], PK[0, 1], PK[0, 2]
    pts = [proj(x, y0 + h, z)[:2] for h in np.linspace(0, 64 * UNIT + 60, 40)]
    m = np.zeros((H, W), np.uint8)
    for a, b in zip(pts[:-1], pts[1:]): cv2.line(m, (int(a[0] * 16) + 26 * 16, int(a[1] * 16)), (int(b[0] * 16) + 26 * 16, int(b[1] * 16)), 255, 3, cv2.LINE_AA, 4)
    for bt, hh in STEPS:                                          # 棚（玉を置く小さな板）
        X, Y, s = proj(x, y0 + hh * UNIT, z); cv2.rectangle(m, (int(X) - 22, int(Y) + 9), (int(X) + 30, int(Y) + 13), 255, -1)
    f = (m.astype(np.float32) / 255 * .82)[..., None]; buf[:] = buf * (1 - f) + np.array([.62, .44, .28], np.float32) * f
    for i, (bt, hh) in enumerate(STEPS):
        X, Y, s = proj(x, y0 + hh * UNIT + RB, z); sp = SPR[1 if hh < 64 else 2]; sz = max(4, int(round(sp.shape[0] * s * RB / 26))); T.blit(buf, cv2.resize(sp, (sz, sz), interpolation=cv2.INTER_AREA), X, Y, 1.0 if hh == 64 else .55)
def labels(dr):
    x, z, y0 = PK[0, 0], PK[0, 1], PK[0, 2]
    T.fit_text(dr, (W / 2, 190), "カノンになるまで", 60, 980, (246, 238, 226, 255)); T.fit_text(dr, (W / 2, 272), "あと12秒", 60, 980, (255, 214, 128, 255))
    for bt, hh in STEPS:
        X, Y, s = proj(x, y0 + hh * UNIT, z); big = hh == 64; col = (255, 214, 128, 255) if big else (214, 200, 180, 255)
        dr.text((X + 58, Y), f"x{hh}", font=T.fnt(44 if big else 34, True), fill=col, anchor="lm")
        dr.text((X - 40, Y), f"{bt}", font=T.fnt(44 if big else 34, True), fill=col, anchor="rm")
exec(src)
if __name__ == "__main__":
    if sys.argv[1] == "still": cv2.imwrite(sys.argv[2], frame(round(float(sys.argv[3]) * FPS))[..., ::-1])
