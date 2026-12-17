// wf.c — 鯨骨生物群集（whalefall）の、動かない部分（海底・骨）を光の計算で描く。カメラは固定なので、段階ごとに1回だけ描けばよい
// 照明は深海の撮影と同じく、カメラの横の2つのライト（ROVのライト）。水は赤い光ほど早く吸う。粒の散乱（もや）も足す
// 骨は「部品」の並び：0=カプセル(a,b,r) 1=楕円体(c,rx,ry,rz) 2=円盤（軸 a→b、半径 r、角の丸み q）。一様グリッドで、点の近くの部品だけを調べる
// 出力：色（線形 RGB）と、深さ（カメラからの距離）
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline v3 mul(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline float len(v3 a) { return sqrtf(dot(a, a)); }
static inline v3 nrm(v3 a) { float l = len(a); return mul(a, 1.0f / (l + 1e-9f)); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
// ---- ノイズ ----
static inline float hash3(int x, int y, int z) { unsigned h = (unsigned)(x * 374761393 + y * 668265263 + z * 2147483647u); h = (h ^ (h >> 13)) * 1274126177u; return (float)(h & 0xffffff) / 16777215.0f; }
static float vnoise(v3 p) {
  int ix = (int)floorf(p.x), iy = (int)floorf(p.y), iz = (int)floorf(p.z); float fx = p.x - ix, fy = p.y - iy, fz = p.z - iz;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
  float a = mixf(mixf(hash3(ix, iy, iz), hash3(ix + 1, iy, iz), fx), mixf(hash3(ix, iy + 1, iz), hash3(ix + 1, iy + 1, iz), fx), fy);
  float b = mixf(mixf(hash3(ix, iy, iz + 1), hash3(ix + 1, iy, iz + 1), fx), mixf(hash3(ix, iy + 1, iz + 1), hash3(ix + 1, iy + 1, iz + 1), fx), fy);
  return mixf(a, b, fz);
}
static float fbm(v3 p) { float s = 0, a = .5f; for (int i = 0; i < 4; i++) { s += a * vnoise(p); p = mul(p, 2.03f); a *= .5f; } return s; }
// ---- 部品 ----
static int NP; static float *PR;   // 部品ごとに 12 個：type, p0..p10
static float sd_part(int i, v3 p) {
  float *q = PR + i * 12; int t = (int)q[0];
  if (t == 0) { v3 a = V(q[1], q[2], q[3]), b = V(q[4], q[5], q[6]); float r0 = q[7], r1 = q[8]; v3 pa = sub(p, a), ba = sub(b, a); float h = clampf(dot(pa, ba) / dot(ba, ba), 0, 1); return len(sub(pa, mul(ba, h))) - mixf(r0, r1, h); }
  if (t == 1) { v3 c = V(q[1], q[2], q[3]); v3 d = V((p.x - c.x) / q[4], (p.y - c.y) / q[5], (p.z - c.z) / q[6]); float k0 = len(d), k1 = len(V(d.x / q[4], d.y / q[5], d.z / q[6])); return k0 * (k0 - 1) / (k1 + 1e-6f); }
  { v3 a = V(q[1], q[2], q[3]), b = V(q[4], q[5], q[6]); float r = q[7], rr = q[8]; v3 ax = sub(b, a); float hl = len(ax) * .5f; ax = mul(ax, 1 / (2 * hl)); v3 c = mul(add(a, b), .5f); v3 pc = sub(p, c);
    float y = dot(pc, ax); float x = len(sub(pc, mul(ax, y))); float dx = x - (r - rr), dy = fabsf(y) - (hl - rr); float o = len(V(fmaxf(dx, 0), fmaxf(dy, 0), 0)) + fminf(fmaxf(dx, dy), 0); return o - rr; }
}
// グリッド
static float GMIN[3], GMAX[3], GCS; static int GN[3]; static int *GSTART, *GLIST;
static float smin(float a, float b, float k) { float h = clampf(.5f + .5f * (b - a) / k, 0, 1); return mixf(b, a, h) - k * h * (1 - h); }
static float sd_bone(v3 p, int *which) {
  float bx = fmaxf(fmaxf(GMIN[0] - p.x, p.x - GMAX[0]), fmaxf(fmaxf(GMIN[1] - p.y, p.y - GMAX[1]), fmaxf(GMIN[2] - p.z, p.z - GMAX[2])));
  if (bx > 0) { *which = -1; return bx + GCS * .5f; }
  int ix = (int)((p.x - GMIN[0]) / GCS), iy = (int)((p.y - GMIN[1]) / GCS), iz = (int)((p.z - GMIN[2]) / GCS);
  if (ix >= GN[0]) ix = GN[0] - 1; if (iy >= GN[1]) iy = GN[1] - 1; if (iz >= GN[2]) iz = GN[2] - 1;
  int c = (iz * GN[1] + iy) * GN[0] + ix; float d = GCS; int w = -1;
  for (int k = GSTART[c]; k < GSTART[c + 1]; k++) { int i = GLIST[k]; float e = sd_part(i, p); if (e < d) { w = i; } d = smin(d, e, .05f); }
  *which = w; return d;
}
static float FLOORY;
static float floor_h(float x, float z) { return FLOORY + .06f * fbm(V(x * .7f, 0, z * .7f)) + .015f * vnoise(V(x * 6, 3, z * 6)); }
static float sd_scene(v3 p, int *mat) {
  int w; float db = sd_bone(p, &w); float df = p.y - floor_h(p.x, p.z);
  if (db < df) { *mat = w < 0 ? 0 : 1; return db; } *mat = 0; return df;
}
static v3 normal(v3 p) { int m; float e = .002f; return nrm(V(sd_scene(V(p.x + e, p.y, p.z), &m) - sd_scene(V(p.x - e, p.y, p.z), &m), sd_scene(V(p.x, p.y + e, p.z), &m) - sd_scene(V(p.x, p.y - e, p.z), &m), sd_scene(V(p.x, p.y, p.z + e), &m) - sd_scene(V(p.x, p.y, p.z - e), &m))); }
static float shadow(v3 p, v3 L, float maxd) { float res = 1, t = .02f; int m; for (int i = 0; i < 48 && t < maxd; i++) { float h = sd_scene(add(p, mul(L, t)), &m); res = fminf(res, 10 * h / t); if (res < .01f) return 0; t += clampf(h, .01f, .25f); } return clampf(res, 0, 1); }
static float ao(v3 p, v3 n) { float o = 0, s = 1; int m; for (int i = 1; i <= 5; i++) { float h = .04f * i; o += (h - sd_scene(add(p, mul(n, h)), &m)) * s; s *= .7f; } return clampf(1 - 2.5f * o, 0, 1); }
// stage：0 なし 1 食べに来る（骨はまだ影＝扱いは python 側） 2 泥が黒くなる 3 細菌のマット 4 住みか
void build(int np, float *parts, float cell) {
  NP = np; PR = parts; GCS = cell; for (int a = 0; a < 3; a++) { GMIN[a] = 1e9; GMAX[a] = -1e9; }
  float *bb = malloc(sizeof(float) * 6 * np);
  for (int i = 0; i < np; i++) { float *q = PR + i * 12; int t = (int)q[0]; float lo[3], hi[3];
    if (t == 1) { for (int a = 0; a < 3; a++) { lo[a] = q[1 + a] - q[4 + a]; hi[a] = q[1 + a] + q[4 + a]; } }
    else { float r = fmaxf(q[7], t == 0 ? q[8] : q[7]); for (int a = 0; a < 3; a++) { lo[a] = fminf(q[1 + a], q[4 + a]) - r; hi[a] = fmaxf(q[1 + a], q[4 + a]) + r; } }
    for (int a = 0; a < 3; a++) { bb[i * 6 + a] = lo[a]; bb[i * 6 + 3 + a] = hi[a]; if (lo[a] < GMIN[a]) GMIN[a] = lo[a]; if (hi[a] > GMAX[a]) GMAX[a] = hi[a]; } }
  for (int a = 0; a < 3; a++) { GMIN[a] -= cell; GMAX[a] += cell; GN[a] = (int)ceilf((GMAX[a] - GMIN[a]) / cell); GMAX[a] = GMIN[a] + GN[a] * cell; }
  int nc = GN[0] * GN[1] * GN[2]; GSTART = calloc(nc + 1, sizeof(int)); int cap = np * 64, cnt = 0; GLIST = malloc(sizeof(int) * cap);
  for (int c = 0; c < nc; c++) { int ix = c % GN[0], iy = (c / GN[0]) % GN[1], iz = c / (GN[0] * GN[1]); float lo[3] = {GMIN[0] + ix * cell, GMIN[1] + iy * cell, GMIN[2] + iz * cell};
    GSTART[c] = cnt;
    for (int i = 0; i < np; i++) { int ok = 1; for (int a = 0; a < 3; a++) if (bb[i * 6 + 3 + a] < lo[a] - cell || bb[i * 6 + a] > lo[a] + 2 * cell) ok = 0;
      if (ok) { if (cnt >= cap) { cap *= 2; GLIST = realloc(GLIST, sizeof(int) * cap); } GLIST[cnt++] = i; } } }
  GSTART[nc] = cnt; free(bb);
}
void render(int W, int H, float *cam, float fov, float floory, int stage, float boneA, float *out, float *depth) {
  FLOORY = floory; v3 ro = V(cam[0], cam[1], cam[2]), fw = V(cam[3], cam[4], cam[5]), rt = V(cam[6], cam[7], cam[8]), up = V(cam[9], cam[10], cam[11]);
  v3 L1 = add(ro, add(mul(rt, -1.8f), mul(up, 1.6f))), L2 = add(ro, add(mul(rt, 1.8f), mul(up, 1.6f)));
  const v3 ABS = V(.065f, .032f, .026f); const v3 LC = V(1.0f, .88f, .72f);   // ライトの色（あたたかい白）   // 水の吸収（赤が早く消える）
  #pragma omp parallel for schedule(dynamic, 4)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
    float u = (2 * (i + .5f) - W) / H * fov, v = -(2 * (j + .5f) - H) / H * fov; v3 rd = nrm(add(fw, add(mul(rt, u), mul(up, v))));
    float t = .05f; int m = 0; int hit = 0;
    for (int k = 0; k < 220 && t < 40; k++) { v3 p = add(ro, mul(rd, t)); float d = sd_scene(p, &m); if (d < .0015f * t) { hit = 1; break; } t += d * .9f; }
    v3 col = V(0, 0, 0); float dist = hit ? t : 60;
    if (hit) {
      v3 p = add(ro, mul(rd, t)), n = normal(p); float a_ = ao(p, n);
      v3 alb;
      if (m == 1) { // 骨：古びた白。段階3でマット（白とピンク）、段階4は少し灰色に
        float g = fbm(mul(p, 3)); alb = V(.72f, .68f, .58f); alb = mul(alb, .75f + .35f * g);
        if (stage >= 3) { float w = fbm(add(mul(p, 5), V(4, 1, 2))); float pk = fbm(add(mul(p, 7), V(9, 3, 1)));
          float k = clampf((w - .46f) * 8, 0, 1); v3 mc = pk > .55f ? V(.95f, .58f, .66f) : V(.96f, .95f, .91f); alb = add(mul(alb, 1 - k * .85f), mul(mc, k * .85f));
          float os = vnoise(mul(p, 38)); float ko = clampf((os - .78f) * 12, 0, 1) * clampf((fbm(mul(p, 2.5f)) - .4f) * 5, 0, 1); alb = add(mul(alb, 1 - ko), mul(V(.80f, .14f, .16f), ko)); }   // ホネクイハナムシ（赤い点々）
        if (stage >= 4) alb = mul(alb, .8f);
        alb = mul(alb, boneA);
      } else { // 泥：灰色。骨の近くは黒っぽく（段階2〜3：硫化物で黒くなる泥）、段階3は白い細菌のマットが点々と
        float g = fbm(mul(p, 2.2f)); alb = mul(V(.34f, .32f, .29f), .8f + .4f * g);
        if (stage >= 2) { float sx = clampf(p.x, 1.0f, 12.6f); float wdt = sx < 4 ? 1.3f : 1.6f * (1 - (sx - 4) / 10); float dz = fabsf(p.z) - wdt; float dxx = fabsf(p.x - sx); float db = sqrtf(fmaxf(dz, 0) * fmaxf(dz, 0) + dxx * dxx); float near = clampf(1 - db / 1.4f, 0, 1);   // 骨のまわり（だいたいの外形）からの距離
          alb = mul(alb, 1 - .55f * near);
          if (stage >= 3) { float w = fbm(add(mul(p, 4.5f), V(2, 7, 3))); float k = clampf((w - .55f) * 9, 0, 1) * near; alb = add(mul(alb, 1 - k), mul(V(.86f, .86f, .80f), k * .9f)); } }
      }
      for (int li = 0; li < 2; li++) { v3 Lp = li ? L2 : L1; v3 ld = sub(Lp, p); float dl = len(ld); ld = mul(ld, 1 / dl);
        float dif = fmaxf(dot(n, ld), 0) * shadow(add(p, mul(n, .01f)), ld, dl); float spot = powf(fmaxf(dot(mul(ld, -1), fw), 0), 3.0f);
        float att = 26.0f / (dl * dl + 1); float tr = dl + t; v3 T_ = V(expf(-ABS.x * tr), expf(-ABS.y * tr), expf(-ABS.z * tr));
        col = add(col, V(LC.x * alb.x * dif * att * spot * T_.x, LC.y * alb.y * dif * att * spot * T_.y, LC.z * alb.z * dif * att * spot * T_.z)); }
      col = add(col, V(alb.x * .002f * a_, alb.y * .006f * a_, alb.z * .010f * a_));   // 遠くから来るかすかな青い光
      col = mul(col, .55f + .45f * a_);
    }
    // もや（ライトの光が粒に当たって戻る分）：光の円すいの中を、カメラから少しずつ進んで足す
    v3 fog = V(0, 0, 0); float tm = fminf(dist, 14); int ns = 24;
    for (int s = 0; s < ns; s++) { float ts = (s + .5f) / ns * tm; v3 q = add(ro, mul(rd, ts));
      for (int li = 0; li < 2; li++) { v3 Lp = li ? L2 : L1; v3 ld = sub(q, Lp); float dl = len(ld); float spot = powf(fmaxf(dot(mul(ld, 1 / dl), fw), 0), 3.0f);
        float tr = dl + ts; float a = spot * 2.5f / (dl * dl + 1) * (tm / ns) * .006f; fog = add(fog, V(a * expf(-ABS.x * tr), a * expf(-ABS.y * tr), a * expf(-ABS.z * tr))); } }
    col = add(col, fog); col = add(col, V(.0004f, .0016f, .003f));   // 深海の暗い青
    int o = (j * W + i) * 3; out[o] = col.x; out[o + 1] = col.y; out[o + 2] = col.z; depth[j * W + i] = dist;
  }
}
