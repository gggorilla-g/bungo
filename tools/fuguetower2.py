# fuguetower2.py — 小フーガ ト短調：4段の丸い塔、楽譜どおりの板（1/1）。板の並びは tools/fugue578.py（旧バッハ全集から入力）
#   きまり：板の高さ＝音の高さ（段ごとに主題の音域へそろえる）、板の幅＝音の長さ、低い平らな所＝休み。明るい板＝主題
#   ひとまわり＝曲の頭から最後の音まで。どの段も同じ所から始まり、同じ速さで進む
#   使い方：fuguetower2.py o.png 幅 高さ spp [時刻（16分音符で数える）]   環境変数で寸法を変える
import sys, os, math, numpy as np, mitsuba as mi, cv2
mi.set_variant('scalar_rgb'); from mitsuba import ScalarTransform4f as X
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fugue578 import NOTES, ENTRY, END, SUBJ
E = lambda k, d: float(os.environ.get(k, d))
FULL = END + 8; DA = 2 * math.pi / FULL; A0 = -SUBJ * DA / 2; SH = dict(S=0, A=5, T=12, B=17)
R0_, DR = E('R0', 2.75), E('DR', .76); R = [R0_ + DR * k for k in range(4)]; WD = E('WD', .30); ZS = E('ZS', 1.75); ZB = [3 * ZS, 2 * ZS, ZS, 0.]; HU = E('HU', .075); BASE = E('BASE', .85); GAP = .009; RB = E('RB', .22); REST = .30
rng = np.random.default_rng(3)
def wood(c, seed, n=1024):
    r = np.random.default_rng(seed); a = cv2.GaussianBlur(r.normal(0, 1, (n, n)).astype(np.float32), (0, 0), sigmaX=90, sigmaY=2.2); b = cv2.GaussianBlur(r.normal(0, 1, (n, n)).astype(np.float32), (0, 0), sigmaX=28, sigmaY=.8); w = cv2.GaussianBlur(r.normal(0, 1, (n, n)).astype(np.float32), (0, 0), sigmaX=120, sigmaY=26)
    v = 1 + .10 * a / a.std() + .055 * b / b.std() + .09 * w / w.std(); return mi.Bitmap(np.clip(np.array(c)[None, None] * v[..., None] ** np.array([1., 1.15, 1.35]), .002, .95).astype(np.float32))
def mat(c, seed, rough=.34): return {'type': 'principled', 'base_color': {'type': 'bitmap', 'bitmap': wood(c, seed), 'raw': True}, 'roughness': rough, 'specular': .45, 'clearcoat': .25, 'clearcoat_gloss': .7}
class Mesh:
    def __init__(s): s.v, s.n, s.t, s.f = [], [], [], []
    def quad(s, p, uv, nr=None):
        p = np.array(p, float)
        if nr is None: q = np.cross(p[1] - p[0], p[2] - p[0]); q = q / max(1e-9, np.linalg.norm(q)); nr = [q] * 4
        i = len(s.v); s.v += list(p); s.n += list(nr); s.t += list(uv); s.f += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    def build(s, name, bsdf):   # PLY に書いて読みこむ
        f = f'/tmp/fuguetower2_{name}.ply'; d = np.zeros(len(s.v), dtype=[(c, '<f4') for c in ('x', 'y', 'z', 'nx', 'ny', 'nz', 'u', 'v')]); q = np.concatenate([np.array(s.v), np.array(s.n), np.array(s.t)], 1)
        for i, c in enumerate(d.dtype.names): d[c] = q[:, i]
        g = np.zeros(len(s.f), dtype=[('n', 'u1'), ('i', '<i4', 3)]); g['n'] = 3; g['i'] = s.f
        with open(f, 'wb') as o: o.write(('ply\nformat binary_little_endian 1.0\nelement vertex %d\n' % len(d) + ''.join(f'property float {c}\n' for c in d.dtype.names) + 'element face %d\nproperty list uchar int vertex_indices\nend_header\n' % len(g)).encode()); o.write(d.tobytes()); o.write(g.tobytes())
        return {'type': 'ply', 'filename': f, 'bsdf': bsdf}
P = lambda r, a, z: np.array([r * math.sin(a), -r * math.cos(a), z])   # 正面＝手前（-y）、左から右へ
def plate(M, R0, a0, a1, z0, z1, bev=.022):
    bev = min(bev, (a1 - a0) * R0 * .22)
    ri, ro = R0 - WD, R0 + WD; n = max(2, int((a1 - a0) / .05) + 2); A = np.linspace(a0, a1, n); u0, v0 = rng.random(2); S = .22; ba = bev / R0; Ai = np.linspace(a0 + ba, a1 - ba, n)
    for i in range(n - 1):
        a, b, c, d = A[i], A[i + 1], Ai[i], Ai[i + 1]; U = lambda r, t: (u0 + r * S, v0 + t * R0 * S)
        M.quad([P(ri + bev, c, z1), P(ro - bev, c, z1), P(ro - bev, d, z1), P(ri + bev, d, z1)], [U(ri, c), U(ro, c), U(ro, d), U(ri, d)], [np.array([0, 0, 1.])] * 4)
        for r, r2, s in ((ro, ro - bev, 1), (ri, ri + bev, -1)):
            na, nb = P(s, a, 0), P(s, b, 0); q = [P(r, a, z0), P(r, b, z0), P(r, b, z1 - bev), P(r, a, z1 - bev)]; uv = [(u0 + z0 * S, v0 + a * r * S), (u0 + z0 * S, v0 + b * r * S), (u0 + z1 * S, v0 + b * r * S), (u0 + z1 * S, v0 + a * r * S)]
            M.quad(q if s > 0 else q[::-1], uv if s > 0 else uv[::-1], [na, nb, nb, na] if s > 0 else [na, nb, nb, na][::-1])
            k = np.array([0, 0, 1.]); q = [P(r, a, z1 - bev), P(r, b, z1 - bev), P(r2, d, z1), P(r2, c, z1)]; nn = [(x + k) / 2 ** .5 for x in (na, nb, nb, na)]; M.quad(q if s > 0 else q[::-1], [uv[3], uv[2], uv[2], uv[3]] if s > 0 else [uv[3], uv[2], uv[2], uv[3]][::-1], nn if s > 0 else nn[::-1])
    for a, c, s in ((a0, Ai[0], -1), (a1, Ai[-1], 1)):
        uv = [(u0 + ri * S, v0), (u0 + ro * S, v0), (u0 + ro * S, v0 + z1 * S), (u0 + ri * S, v0 + z1 * S)]; q = [P(ri, a, z0), P(ro, a, z0), P(ro, a, z1 - bev), P(ri, a, z1 - bev)]; M.quad(q if s < 0 else q[::-1], uv if s < 0 else uv[::-1]); q = [P(ri, a, z1 - bev), P(ro, a, z1 - bev), P(ro - bev, c, z1), P(ri + bev, c, z1)]; M.quad(q if s < 0 else q[::-1], uv if s < 0 else uv[::-1])
top = lambda k, m: ZB[k] + BASE + (m - 62) * HU
SM, FM = Mesh(), Mesh(); SEG = []
for k, v in enumerate('SATB'):
    t = ENTRY[v]; seg = []
    for a, d, m in NOTES[v]:
        if a > t: seg.append((t, a, ZB[k] + REST, None))   # 休み
        seg.append((a, a + d, top(k, m + SH[v]), a - ENTRY[v] < SUBJ and m)); t = a + d
    if t < END + 8: seg.append((t, END + 8, ZB[k] + REST, None))
    SEG.append(seg)
    for a, b, z, lit in seg: g = GAP / R[k] / 2; x = A0 - ENTRY[v] * DA; plate(SM if lit else FM, R[k], x + a * DA + g, x + b * DA - g, ZB[k] - .05, z)
T = float(sys.argv[5]) if len(sys.argv) > 5 else 300.
def ball(k):   # 時刻 T の玉。まわりの板に乗る高さ
    v = 'SATB'[k]
    if T < ENTRY[v]: return None
    q = next(q for q in SEG[k] if q[0] <= T < q[1]); c = (q[0] + min(q[1], q[0] + 8)) / 2 if q[3] is not None else T; u = R[k] * DA; z = max(h + math.sqrt(RB ** 2 - x ** 2) for a, b, h, _ in SEG[k] for x in [max(0, (a - c) * u, (c - b) * u)] if x < RB)
    return P(R[k], A0 + (c - ENTRY[v]) * DA, z)
COL = [(.80, .22, .30), (.90, .42, .12), (.86, .66, .16), (.10, .34, .36)]
fw, fh, spp = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); CZ = E('CZ', 2.9); tgt = [0, 0, CZ]; el = math.radians(E('EL', 36)); D = 34.; org = [0, -D * math.cos(el), CZ + D * math.sin(el)]
S = {'type': 'scene', 'integrator': {'type': 'path', 'max_depth': 7}, 'sensor': {'type': 'perspective', 'fov': E('FOV', 17.9), 'fov_axis': 'x', 'to_world': X().look_at(origin=org, target=tgt, up=[0, 0, 1]), 'film': {'type': 'hdrfilm', 'width': fw, 'height': fh, 'rfilter': {'type': 'gaussian'}}, 'sampler': {'type': 'independent', 'sample_count': spp}},
  'env': {'type': 'constant', 'radiance': {'type': 'rgb', 'value': [.034, .028, .025]}},
  'key': {'type': 'rectangle', 'to_world': X().look_at(origin=[-9, -9, 17], target=[0, 0, 3], up=[0, 0, 1]) @ X().scale([3.2, 3.2, 1]), 'em': {'type': 'area', 'radiance': {'type': 'rgb', 'value': [17.5, 15.0, 12.0]}}},
  'rim': {'type': 'rectangle', 'to_world': X().look_at(origin=[11, 9, 9], target=[0, 0, 4], up=[0, 0, 1]) @ X().scale([2.2, 4, 1]), 'em': {'type': 'area', 'radiance': {'type': 'rgb', 'value': [5.0, 4.6, 4.4]}}},
  'floor': {'type': 'disk', 'to_world': X().translate([0, 0, -.05]) @ X().scale([200, 200, 1]), 'bsdf': {'type': 'diffuse', 'reflectance': {'type': 'rgb', 'value': [.040, .030, .025]}}},
  'subj': SM.build('subj', {'type': 'twosided', 'b': mat((.62, .385, .19), 1)}), 'free': FM.build('free', {'type': 'twosided', 'b': mat((.185, .094, .050), 2, .30)})}
dark = {'type': 'principled', 'base_color': {'type': 'rgb', 'value': [.055, .030, .018]}, 'roughness': .38, 'specular': .4}
for k in range(4): z = ZB[k] + REST - .06; r = R[k] - WD - .02; S[f'c{k}'] = {'type': 'cylinder', 'p0': [0, 0, -.05], 'p1': [0, 0, z], 'radius': r, 'bsdf': {'type': 'twosided', 'b': dark}}; S[f'd{k}'] = {'type': 'disk', 'to_world': X().translate([0, 0, z]) @ X().scale([r, r, 1]), 'bsdf': {'type': 'twosided', 'b': dark}}
for b in range(4):
    if ball(b) is None: continue
    S[f'b{b}'] = {'type': 'sphere', 'center': list(ball(b)), 'radius': RB, 'bsdf': {'type': 'principled', 'base_color': {'type': 'rgb', 'value': list(COL[b])}, 'roughness': .16, 'specular': .5, 'clearcoat': .8, 'clearcoat_gloss': .95}}
if sys.argv[1] == 'vis':   # 玉が見える割合（カメラから玉の面へ線を引いて、手前に何かあるか）
    sc = mi.load_dict({k: v for k, v in S.items() if not (k[0] == 'b' and k[1:].isdigit())}); rr = np.random.default_rng(1); o = np.array(org)
    for k in range(4):
        out = []
        for T in np.arange(ENTRY['SATB'[k]], END + 1, 4.):
            c = ball(k); w = (o - c) / np.linalg.norm(o - c); n = 0
            for q in rr.normal(size=(40, 3)):
                q -= q @ w * w; q *= RB * rr.random() ** .5 / np.linalg.norm(q); p = c + q + w * RB; n += not sc.ray_test(mi.Ray3f(list(p), list(w)))
            out.append(n / 40)
        print('SATB'[k], ENTRY['SATB'[k]], ''.join('#' if x > .6 else '+' if x > .15 else '.' for x in out))
    sys.exit()
if sys.argv[1].endswith('.npz'):   # 動画用の下地：玉なしの塔（明るさは線形のまま）と、画素ごとの位置
    S = {k: v for k, v in S.items() if not (k[0] == 'b' and k[1:].isdigit())}; rgb = np.array(mi.render(mi.load_dict(S)))[..., :3]
    S['integrator'] = {'type': 'aov', 'aovs': 'pp:position'}; S['sampler'] = {'type': 'independent', 'sample_count': 1}; S['sensor']['film']['rfilter'] = {'type': 'box'}; pos = np.array(mi.render(mi.load_dict(S)))[..., -3:]
    np.savez(sys.argv[1], rgb=rgb.astype(np.float32), pos=pos.astype(np.float32), seg=np.array([(k, *q[:3], -1 if q[3] is None else int(bool(q[3]))) for k in range(4) for q in SEG[k]]), R=R, DA=DA, A0=A0, RB=RB, WD=WD, org=org, tgt=tgt, fov=E('FOV', 17.9), col=COL); sys.exit()
im = np.array(mi.render(mi.load_dict(S)))[..., :3]; e = 1.25 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2)
im = (im * 255).astype(np.uint8)[..., ::-1]; cv2.imwrite(sys.argv[1], im)
