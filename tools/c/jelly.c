// jelly.c — ゼリーのかたまり（角の丸い箱の格子）と包丁を、光の計算つきで描く（レイマーチング）。tools/jellycut2.py から ctypes で呼ぶ
//   gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC tools/c/jelly.c -o build_jellycut/libjelly.so -lm
//   世界：x 右（-1..1）、y 奥（-1.5..1.5）、z 上。板は z=0。かたまりは格子の1ますに1つ（すき間のぶんだけ内側）。上の面はますごとに横へずれる（ぷるん）
#include <math.h>
#include <stdint.h>
#include <omp.h>
typedef struct { float x, y, z; } V;
static inline V v3(float x, float y, float z) { V r = {x, y, z}; return r; }
static inline V add(V a, V b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V sub(V a, V b) { return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V mul(V a, float s) { return v3(a.x * s, a.y * s, a.z * s); }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V nrm(V a) { float l = 1.0f / sqrtf(dot(a, a) + 1e-20f); return mul(a, l); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float sstep(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }

typedef struct {
  int nx, ny, nb; const float *xs, *ys, *gx, *gy, *col, *dx, *dy, *zs; float thk, rad;
  int k_on, k_axis; float k_q, k_zb, k_a0, k_a1, k_dent, k_h0, k_h1;      // 包丁：軸（0＝x=q の面、1＝y=q の面）、刃の下の高さ、刃ののびる範囲、柄の範囲
  const uint8_t *tex; int tw, th;
} S;
static inline int cell(const float *b, int n, float v) { int lo = 0, hi = n; while (hi - lo > 1) { int m = (lo + hi) >> 1; if (b[m] <= v) lo = m; else hi = m; } return lo; }
static inline float rbox(float lx, float ly, float lz, float hx, float hy, float hz, float r) {
  float qx = fabsf(lx) - (hx - r), qy = fabsf(ly) - (hy - r), qz = fabsf(lz) - (hz - r);
  float ax = qx > 0 ? qx : 0, ay = qy > 0 ? qy : 0, az = qz > 0 ? qz : 0; float m = qx > qy ? qx : qy; if (qz > m) m = qz;
  return sqrtf(ax * ax + ay * ay + az * az) + (m < 0 ? m : 0) - r;
}
static inline float box1(const S *s, int i, int j, V p) {
  int k = j * s->nx + i; float x0 = s->xs[i] + s->gx[i], x1 = s->xs[i + 1] - s->gx[i + 1], y0 = s->ys[j] + s->gy[j], y1 = s->ys[j + 1] - s->gy[j + 1];
  float hx = (x1 - x0) * .5f, hy = (y1 - y0) * .5f; if (hx < 1e-4f || hy < 1e-4f) return 9;
  float zs = s->zs[k], top = s->thk * zs, f = clampf(p.z / top, 0, 1.3f);
  float lx = p.x - (x0 + x1) * .5f - s->dx[k] * f, ly = p.y - (y0 + y1) * .5f - s->dy[k] * f;
  float r = s->rad; float mn = hx < hy ? hx : hy; if (r > mn * .45f) r = mn * .45f;
  return rbox(lx, ly, p.z - (top - .3f) * .5f, hx, hy, (top + .3f) * .5f, r) * .88f;
}
// かたまりまでの距離（id にますの番号）。step には「今いるますの壁まで」をこえない進み幅を入れる
static inline float jelly(const S *s, V p, V d, int *id, float *step) {
  if (p.z > s->thk * 1.28f) { float e = p.z - s->thk * 1.2f; *id = 0; *step = e; return e; }   // かたまりより上の空中：上の面までの高さぶんは安全に進める（ますの壁で刻まない）
  if (s->k_on && s->k_dent > 0) { float dc = (s->k_axis == 0 ? p.x : p.y) - s->k_q; float along = (s->k_axis == 0 ? p.y : p.x); if (along > s->k_a0 - .1f && along < s->k_a1 + .1f) p.z += s->k_dent * expf(-dc * dc * 70.f) * clampf(p.z / s->thk, 0, 1); }
  int i = cell(s->xs, s->nx, p.x), j = cell(s->ys, s->ny, p.y); float best = box1(s, i, j, p); int bi = i, bj = j;
  if (s->nb) {
    if (i > 0) { float e = box1(s, i - 1, j, p); if (e < best) { best = e; bi = i - 1; bj = j; } }
    if (i < s->nx - 1) { float e = box1(s, i + 1, j, p); if (e < best) { best = e; bi = i + 1; bj = j; } }
    if (j > 0) { float e = box1(s, i, j - 1, p); if (e < best) { best = e; bi = i; bj = j - 1; } }
    if (j < s->ny - 1) { float e = box1(s, i, j + 1, p); if (e < best) { best = e; bi = i; bj = j + 1; } }
  }
  *id = bj * s->nx + bi;
  float w = 1e9f;
  if (p.x > s->xs[0] && p.x < s->xs[s->nx]) { if (d.x > 1e-6f) w = (s->xs[i + 1] - p.x) / d.x; else if (d.x < -1e-6f) w = (s->xs[i] - p.x) / d.x; }
  if (p.y > s->ys[0] && p.y < s->ys[s->ny]) { float wy = 1e9f; if (d.y > 1e-6f) wy = (s->ys[j + 1] - p.y) / d.y; else if (d.y < -1e-6f) wy = (s->ys[j] - p.y) / d.y; if (wy < w) w = wy; }
  w += .002f; *step = best < w ? best : w; return best;
}
static inline float knife(const S *s, V p, int *part) {
  if (!s->k_on) return 9;
  float c = (s->k_axis == 0 ? p.x : p.y) - s->k_q, a = (s->k_axis == 0 ? p.y : p.x);
  if (fabsf(c) > .25f) { *part = 3; return fabsf(c) - .05f; }                          // 刃の面から遠い所は、ざっくりした距離で足りる
  float am = (s->k_a0 + s->k_a1) * .5f, ah = fabsf(s->k_a1 - s->k_a0) * .5f, z0 = s->k_zb;
  float tz = clampf((p.z - z0) / .14f, 0, 1); float th = .005f + .008f * tz;                        // 刃先ほどうすい
  float tipcut = 0; { float u = (s->k_axis == 0 ? (a - (s->k_a1 - .55f)) : ((s->k_a0 + .55f) - a)); if (u > 0) tipcut = u * u * .9f; if (tipcut > .40f) tipcut = .40f; }   // 先のほうは、背が丸く下がる
  float b = rbox(c, a - am, p.z - (z0 + .23f) + tipcut * .5f, th, ah, .23f - tipcut * .5f, .001f);
  float hm = (s->k_h0 + s->k_h1) * .5f, hh = fabsf(s->k_h1 - s->k_h0) * .5f;
  float h = rbox(c, a - hm, p.z - (z0 + .27f), .045f, hh, .075f, .03f);
  if (h < b) { *part = 4; return h; } *part = 3; return b;
}
static inline float scene(const S *s, V p, V d, int *type, int *id, float *step) {
  float st; int jid, kp = 3; float a = jelly(s, p, d, &jid, &st), b = knife(s, p, &kp);
  if (b < a) { *type = kp; *id = -1; *step = b < st ? b : st; return b; } *type = 1; *id = jid; *step = st; return a;
}
static inline V normal(const S *s, V p) {
  const float e = .0012f; int t, i; float st; V z = v3(0, 0, 1);
  float dx = scene(s, v3(p.x + e, p.y, p.z), z, &t, &i, &st) - scene(s, v3(p.x - e, p.y, p.z), z, &t, &i, &st);
  float dy = scene(s, v3(p.x, p.y + e, p.z), z, &t, &i, &st) - scene(s, v3(p.x, p.y - e, p.z), z, &t, &i, &st);
  float dz = scene(s, v3(p.x, p.y, p.z + e), z, &t, &i, &st) - scene(s, v3(p.x, p.y, p.z - e), z, &t, &i, &st);
  return nrm(v3(dx, dy, dz));
}
static inline float shadow(const S *s, V p, V L, V *tint) {
  float res = 1, t = .012f; int type, id; float st; float tr = 0, tg = 0, tb = 0, tw = 0;
  for (int k = 0; k < 40 && t < 2.6f; k++) {
    V q = add(p, mul(L, t)); if (q.z > s->thk * 1.5f + .9f) break;
    float d;
    if (q.z > s->thk * 1.28f) { if (!s->k_on) break; int kp; d = knife(s, q, &kp); st = d; type = 3; id = -1; }   // かたまりより上で光をさえぎるのは包丁だけ
    else d = scene(s, q, L, &type, &id, &st);
    float r = 7.f * d / t; if (r < res) { res = r; if (type == 1 && id >= 0) { float w = 1 - clampf(r, 0, 1); tr += s->col[id * 3] * w; tg += s->col[id * 3 + 1] * w; tb += s->col[id * 3 + 2] * w; tw += w; } }
    if (d < .0008f) { res = 0; break; }
    t += clampf(st, .006f, .2f);
  }
  if (tw > 0) *tint = v3(tr / tw, tg / tw, tb / tw); else *tint = v3(0, 0, 0);
  return clampf(res, 0, 1);
}
static inline float ao(const S *s, V p, V n) {
  float o = 0, w = 1; int t, i; float st;
  for (int k = 1; k <= 4; k++) { float h = .025f * k * k * .6f; float d = scene(s, add(p, mul(n, h)), n, &t, &i, &st); o += (h - d) * w; w *= .62f; }
  return clampf(1 - 2.6f * o, 0, 1);
}
static inline V env(V r) {                                                            // 映りこむ明かり：大きな四角い面の光と、小さめの光、うすい空
  V c1 = nrm(v3(-.42f, .50f, .76f)), u1 = nrm(v3(.8f, .6f, 0)), w1 = nrm(v3(-.45f, .6f, -.66f));
  float a = dot(r, u1), b = dot(r, w1), f = dot(r, c1); float box = f > 0 ? (1 - sstep(.16f, .44f, fabsf(a))) * (1 - sstep(.06f, .30f, fabsf(b))) : 0;   // ふちをぼかした面の光（平らな面に四角い形が出ないように）
  V c2 = nrm(v3(.6f, .1f, .79f)); float s2 = sstep(.975f, .992f, dot(r, c2));
  float sky = .10f + .16f * clampf(r.z, 0, 1);
  float e = sky + 1.25f * box + 1.3f * s2; return v3(e, e * .985f, e * .96f);
}
static inline V texel(const S *s, float x, float y) {                                 // 木の板（世界の xy → 画像）
  float u = (x + 3.4f) / 6.8f * s->tw, v = (5.4f - y) / 10.0f * s->th; int iu = (int)floorf(u), iv = (int)floorf(v); float fu = u - iu, fv = v - iv;
  #define TX(a, b) (s->tex + (((b) < 8 ? 8 : ((b) >= s->th - 8 ? s->th - 9 : (b))) * s->tw + ((a) < 8 ? 8 : ((a) >= s->tw - 8 ? s->tw - 9 : (a)))) * 3)
  const uint8_t *p00 = TX(iu, iv), *p10 = TX(iu + 1, iv), *p01 = TX(iu, iv + 1), *p11 = TX(iu + 1, iv + 1); V c;
  c.x = ((p00[0] * (1 - fu) + p10[0] * fu) * (1 - fv) + (p01[0] * (1 - fu) + p11[0] * fu) * fv) / 255.f;
  c.y = ((p00[1] * (1 - fu) + p10[1] * fu) * (1 - fv) + (p01[1] * (1 - fu) + p11[1] * fu) * fv) / 255.f;
  c.z = ((p00[2] * (1 - fu) + p10[2] * fu) * (1 - fv) + (p01[2] * (1 - fu) + p11[2] * fu) * fv) / 255.f;
  return v3(c.x * c.x, c.y * c.y, c.z * c.z);                                         // だいたいの線形化
}
void render(int W, int H, const float *cam, float F, float cyfrac, int nx, int ny, int nb, const float *xs, const float *ys, const float *gx, const float *gy,
            const float *col, const float *dx, const float *dy, const float *zs, float thk, float rad, const float *kn, const uint8_t *tex, int tw, int th, uint8_t *out) {
  S s; s.nx = nx; s.ny = ny; s.nb = nb; s.xs = xs; s.ys = ys; s.gx = gx; s.gy = gy; s.col = col; s.dx = dx; s.dy = dy; s.zs = zs; s.thk = thk; s.rad = rad; s.tex = tex; s.tw = tw; s.th = th;
  s.k_on = kn[0] > .5f; s.k_axis = kn[1] > .5f; s.k_q = kn[2]; s.k_zb = kn[3]; s.k_a0 = kn[4]; s.k_a1 = kn[5]; s.k_dent = kn[6]; s.k_h0 = kn[7]; s.k_h1 = kn[8];
  V C = v3(cam[0], cam[1], cam[2]), fw = v3(cam[3], cam[4], cam[5]), rt = v3(cam[6], cam[7], cam[8]), up = v3(cam[9], cam[10], cam[11]);
  V L = nrm(v3(-.50f, -.30f, .81f)); float hh = H * .5f;
  #pragma omp parallel for schedule(dynamic, 8)
  for (int py = 0; py < H; py++) for (int px = 0; px < W; px++) {
    float sx = (px + .5f - W * .5f) / hh, sy = (H * cyfrac - (py + .5f)) / hh; V d = nrm(add(mul(fw, F), add(mul(rt, sx), mul(up, sy))));
    float tg = d.z < -1e-5f ? -C.z / d.z : 1e9f; float ttop = d.z < -1e-5f ? (thk * 1.4f + 1.1f - C.z) / d.z : 0; if (ttop < 0) ttop = 0;
    float t = ttop; int type = 2, id = -1, hit = 0; float st, dd = 1;
    for (int k = 0; k < 300 && t < tg; k++) { V p = add(C, mul(d, t)); dd = scene(&s, p, d, &type, &id, &st); if (dd < .0009f) { hit = 1; break; } t += st < .0022f ? .0022f : st; }
    if (!hit && t < tg && dd < .02f) hit = 1;                                           // 回数を使い切った所は、すぐそばの面に当たったものとする（すけて見えるのを防ぐ）
    V colr;
    if (!hit) {                                                                        // 板
      t = tg; V p = add(C, mul(d, t)); V n = v3(0, 0, 1), tint; float sh = shadow(&s, add(p, v3(0, 0, .002f)), L, &tint), a = ao(&s, p, n);
      V alb = texel(&s, p.x, p.y); float key = .82f * L.z * sh, amb = .34f * a;
      colr = mul(alb, key + amb);
      float bleed = (1 - sh) * .20f * a; colr = add(colr, v3(alb.x * tint.x * bleed, alb.y * tint.y * bleed, alb.z * tint.z * bleed));   // ゼリーごしの色のついた影
      V r = v3(d.x, d.y, -d.z); float fr = .03f + .25f * powf(1 - clampf(-d.z, 0, 1), 5); V e = env(r); colr = add(colr, mul(e, fr * .35f * sh));
    } else {
      V p = add(C, mul(d, t)); V n = normal(&s, p); V v = mul(d, -1);
      if (type == 1) {
        int i = id % nx, j = id / nx; V base = v3(col[id * 3], col[id * 3 + 1], col[id * 3 + 2]);
        float x0 = xs[i] + gx[i], x1 = xs[i + 1] - gx[i + 1], y0 = ys[j] + gy[j], y1 = ys[j + 1] - gy[j + 1];
        if (n.z > .6f) { float u = ((p.x - dx[id]) - (x0 + x1) * .5f) / ((x1 - x0) * .5f + 1e-5f), w = ((p.y - dy[id]) - (y0 + y1) * .5f) / ((y1 - y0) * .5f + 1e-5f); n = nrm(v3(n.x + .16f * u, n.y + .16f * w, n.z)); }   // 上の面をごくわずかにふくらませる
        V tint; float sh = shadow(&s, add(p, mul(n, .004f)), L, &tint), a = ao(&s, p, n);
        float nl = dot(n, L), wrap = clampf((nl + .55f) / 1.55f, 0, 1); float nv = clampf(dot(n, v), 0, 1);
        float depth = clampf(p.z / (thk * zs[id]), 0, 1);                              // 側面は上ほど明るい（上から入った光がぬける）
        float trans = (1 - fabsf(n.z)) * (.25f + .55f * depth) + .35f * powf(1 - nv, 2.2f);   // すける感じ：側面とふち
        float lit = (.36f + .26f * a) + .86f * wrap * (.35f + .65f * sh);
        V sat = v3(sqrtf(base.x), sqrtf(base.y), sqrtf(base.z));                        // すけた光は、うすく明るい同じ色
        colr = add(mul(base, lit), mul(sat, trans * .42f * (.45f + .55f * a)));
        float fr = .045f + .955f * powf(1 - nv, 5); V r = sub(mul(n, 2 * dot(n, v)), v); V e = env(r);
        colr = add(mul(colr, 1 - fr * .5f), mul(e, fr * (.50f + .40f * sh)));
        V hv = nrm(add(L, v)); float sp = powf(clampf(dot(n, hv), 0, 1), 220.f) * 1.6f * sh; colr = add(colr, v3(sp, sp, sp));
      } else if (type == 3) {                                                          // 刃（鋼）
        float nv = clampf(dot(n, v), 0, 1); V r = sub(mul(n, 2 * dot(n, v)), v); V e = env(r); float g = .30f + .25f * clampf(r.z, 0, 1) + .12f * clampf(dot(n, L), 0, 1);
        float fr = .55f + .45f * powf(1 - nv, 5); colr = add(v3(g * .62f, g * .64f, g * .67f), mul(e, fr * .55f));
      } else {                                                                         // 柄（濃い木）
        float nl = clampf(dot(n, L), 0, 1); V b = v3(.085f, .048f, .028f); colr = mul(b, .35f + 1.1f * nl); V hv = nrm(add(L, v)); float sp = powf(clampf(dot(n, hv), 0, 1), 40.f) * .18f; colr = add(colr, v3(sp, sp, sp));
      }
    }
    float r_ = 1 - expf(-colr.x * 1.35f), g_ = 1 - expf(-colr.y * 1.35f), b_ = 1 - expf(-colr.z * 1.35f);   // 明るすぎる所をなだらかに
    uint8_t *o = out + (py * W + px) * 3; o[0] = (uint8_t)(255.f * powf(clampf(r_, 0, 1), .4545f) + .5f); o[1] = (uint8_t)(255.f * powf(clampf(g_, 0, 1), .4545f) + .5f); o[2] = (uint8_t)(255.f * powf(clampf(b_, 0, 1), .4545f) + .5f);
  }
}
