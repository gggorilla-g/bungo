# fuguetower.py — 小フーガ ト短調：4段の丸い塔。止め絵だけ（1/1 持ち主「ビジュアルイメージつくって」）
#   きまり：板の高さ＝音の高さ、板の幅＝音の長さ。主題はどの段でも正面、同じ形。裏手（主題のあと）の板は仮
#   主題の音は記憶から起こした物。作るときに楽譜と照合する
#   使い方：fuguetower.py o.png 幅 高さ spp
import sys, math, numpy as np, mitsuba as mi, cv2
mi.set_variant('scalar_rgb'); from mitsuba import ScalarTransform4f as X
SUBJ = [(67,4),(74,4),(70,6),(69,2),(67,2),(70,2),(69,2),(67,2),(66,2),(69,2),(62,4),(67,2),(62,2),(69,2),(62,2),(70,2),(69,1),(67,1),(69,2),(62,2),(67,2),(62,1),(67,1),(69,2),(62,1),(69,1),(70,2),(69,1),(67,1),(69,1),(62,1),(74,1),(72,1),(70,1),(69,1),(67,1),(70,1),(69,1),(67,1),(66,1),(69,1),(67,4)]
TOT = sum(d for _, d in SUBJ); ARC = math.radians(196); A0 = -ARC / 2; DA = ARC / TOT
R = [1.75, 2.72, 3.69, 4.66]; WD = .37; ZS = 2.05; ZB = [3 * ZS, 2 * ZS, ZS, 0.]; HU = .088; BASE = 1.0; GAP = .016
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
        f = f'/tmp/fuguetower_{name}.ply'; d = np.zeros(len(s.v), dtype=[(c, '<f4') for c in ('x', 'y', 'z', 'nx', 'ny', 'nz', 'u', 'v')]); q = np.concatenate([np.array(s.v), np.array(s.n), np.array(s.t)], 1)
        for i, c in enumerate(d.dtype.names): d[c] = q[:, i]
        g = np.zeros(len(s.f), dtype=[('n', 'u1'), ('i', '<i4', 3)]); g['n'] = 3; g['i'] = s.f
        with open(f, 'wb') as o: o.write(('ply\nformat binary_little_endian 1.0\nelement vertex %d\n' % len(d) + ''.join(f'property float {c}\n' for c in d.dtype.names) + 'element face %d\nproperty list uchar int vertex_indices\nend_header\n' % len(g)).encode()); o.write(d.tobytes()); o.write(g.tobytes())
        return {'type': 'ply', 'filename': f, 'bsdf': bsdf}
P = lambda r, a, z: np.array([r * math.sin(a), -r * math.cos(a), z])   # 正面＝手前（-y）、左から右へ
def plate(M, R0, a0, a1, z0, z1, bev=.028):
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
free = []; L = 2 * math.pi - ARC; x = 0; r2 = np.random.default_rng(11); m = 67   # 裏手（仮）：となりの音へ動く、低くおだやかな稜線
while x < L / DA - 1e-6: d = min(int(r2.choice([1, 1, 2, 2, 4])), L / DA - x); m = int(np.clip(m + r2.choice([-2, -1, 1, 2]), 62, 69)); free.append((m, d)); x += d
SM, FM = Mesh(), Mesh(); cen = {}
for k in range(4):
    a = A0
    for i, (m, d) in enumerate(SUBJ): plate(SM, R[k], a + GAP / R[k] / 2, a + d * DA - GAP / R[k] / 2, ZB[k] - .05, top(k, m)); cen[k, i] = (a + d * DA / 2, top(k, m)); a += d * DA
    for i, (m, d) in enumerate(free): plate(FM, R[k], a + GAP / R[k] / 2, a + d * DA - GAP / R[k] / 2, ZB[k] - .05, top(k, m)); cen[k, 100 + i] = (a + d * DA / 2, top(k, m)); a += d * DA
BAL = [(0, 100 + len(free) * 45 // 100, .0), (1, 102, .0), (2, 26, .03), (3, 1, .0)]; COL = [(.80, .22, .30), (.90, .42, .12), (.86, .66, .16), (.10, .34, .36)]; RB = .25
fw, fh, spp = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); tgt = [0, 0, 3.0]; el = math.radians(31); D = 34.; org = [0, -D * math.cos(el), 3.0 + D * math.sin(el)]
S = {'type': 'scene', 'integrator': {'type': 'path', 'max_depth': 7}, 'sensor': {'type': 'perspective', 'fov': 17.6, 'fov_axis': 'x', 'to_world': X().look_at(origin=org, target=tgt, up=[0, 0, 1]), 'film': {'type': 'hdrfilm', 'width': fw, 'height': fh, **(dict(zip(('crop_offset_x', 'crop_offset_y', 'crop_width', 'crop_height'), map(int, sys.argv[5].split(',')))) if len(sys.argv) > 5 else {}), 'rfilter': {'type': 'gaussian'}}, 'sampler': {'type': 'independent', 'sample_count': spp}},
  'env': {'type': 'constant', 'radiance': {'type': 'rgb', 'value': [.034, .028, .025]}},
  'key': {'type': 'rectangle', 'to_world': X().look_at(origin=[-9, -9, 17], target=[0, 0, 3], up=[0, 0, 1]) @ X().scale([3.2, 3.2, 1]), 'em': {'type': 'area', 'radiance': {'type': 'rgb', 'value': [17.5, 15.0, 12.0]}}},
  'rim': {'type': 'rectangle', 'to_world': X().look_at(origin=[11, 9, 9], target=[0, 0, 4], up=[0, 0, 1]) @ X().scale([2.2, 4, 1]), 'em': {'type': 'area', 'radiance': {'type': 'rgb', 'value': [5.0, 4.6, 4.4]}}},
  'floor': {'type': 'disk', 'to_world': X().translate([0, 0, -.05]) @ X().scale([200, 200, 1]), 'bsdf': {'type': 'diffuse', 'reflectance': {'type': 'rgb', 'value': [.040, .030, .025]}}},
  'subj': SM.build('subj', {'type': 'twosided', 'b': mat((.62, .385, .19), 1)}), 'free': FM.build('free', {'type': 'twosided', 'b': mat((.135, .068, .036), 2, .30)})}
dark = {'type': 'principled', 'base_color': {'type': 'rgb', 'value': [.055, .030, .018]}, 'roughness': .38, 'specular': .4}
for k in range(4): z = ZB[k] + .55; r = R[k] - WD - .02; S[f'c{k}'] = {'type': 'cylinder', 'p0': [0, 0, -.05], 'p1': [0, 0, z], 'radius': r, 'bsdf': {'type': 'twosided', 'b': dark}}; S[f'd{k}'] = {'type': 'disk', 'to_world': X().translate([0, 0, z]) @ X().scale([r, r, 1]), 'bsdf': {'type': 'twosided', 'b': dark}}
for b, (k, i, up) in enumerate(BAL): a, z = cen[k, i]; S[f'b{b}'] = {'type': 'sphere', 'center': list(P(R[k], a, z + RB + up)), 'radius': RB, 'bsdf': {'type': 'principled', 'base_color': {'type': 'rgb', 'value': list(COL[b])}, 'roughness': .16, 'specular': .5, 'clearcoat': .8, 'clearcoat_gloss': .95}}
im = np.array(mi.render(mi.load_dict(S)))[..., :3]; e = 1.25 * im; im = np.clip((e * (2.51 * e + .03)) / (e * (2.43 * e + .59) + .14), 0, 1) ** (1 / 2.2)
im = (im * 255).astype(np.uint8)[..., ::-1]; cv2.imwrite(sys.argv[1], im)
