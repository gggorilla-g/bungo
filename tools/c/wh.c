// wh.c — ザトウクジラ1頭を光の計算で描く（whalefall の「生きて泳ぐ」場面の部品）。体の長さ L=1、頭が -x、尾が +x、上が +y
// 形：胴（断面が楕円で、太さが長さにそってかわる）＋長い胸びれ＋小さな背びれ＋幅の広い尾びれ。尾は上下にゆれる（ph：泳ぎの位相）
// 色：背中は暗い灰黒、腹と胸びれは白っぽい（北大西洋のザトウクジラに多い色）。のどの「ひだ」は腹側の溝として陰影だけで出す
// 光：上からの日の光（水面のゆらぎ caustics なし）、青い水の散乱、距離による吸収。出力は RGBA（A は体にあたったかどうか）
#include <math.h>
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
static inline float smin(float a, float b, float k) { float h = clampf(.5f + .5f * (b - a) / k, 0, 1); return mixf(b, a, h) - k * h * (1 - h); }
static float PH, AMP; static float PREL = 0;   // PREL：胸びれの力を抜く（0 泳ぐ形 → 1 死んで体にそってだらりと下がる）
void set_pec_relax(float r) { PREL = r; }   // 泳ぎの位相と、尾のゆれの大きさ
// 長さにそった中心線の上下（尾ほど大きくゆれる。体の後ろ半分だけ）
static float cy(float u) { float a = AMP * clampf((u - .45f) / .55f, 0, 1); a = a * a * 1.6f; return a * sinf(PH - 6.0f * u); }
// 胴の太さ（高さ・幅）。頭は平たく、胴の前1/3がいちばん太い、尾の付け根で細い
static void rad(float u, float *ry, float *rz) {
  float b = powf(clampf(u, 0, 1), .45f) * powf(clampf(1 - u, 0, 1), .62f) * 1.5f; float t = clampf((u - .78f) / .2f, 0, 1);
  *ry = .128f * b * (1 - .55f * t) + .004f; *rz = .138f * b * (1 - .75f * t) + .004f;
}
static float sd_body(v3 p) {
  float u = p.x + .5f; float uc = clampf(u, 0, 1); float ry, rz; rad(uc, &ry, &rz);
  float y = p.y - cy(uc) + .02f * (1 - uc) * (1 - uc); // 頭は少し下向き
  float dx = u < 0 ? -u : (u > 1 ? u - 1 : 0);
  float e = sqrtf((y / ry) * (y / ry) + (p.z / rz) * (p.z / rz)); float d = (e - 1) * fminf(ry, rz);
  return dx > 0 ? sqrtf(dx * dx + fmaxf(d, 0) * fmaxf(d, 0)) : d;
}
// 平たい翼の形（2D の多角形を厚みで押し出す）：胸びれ・尾びれ・背びれ
static float seg2(float px, float py, float ax, float ay, float bx, float by) { float pax = px - ax, pay = py - ay, bax = bx - ax, bay = by - ay; float h = clampf((pax * bax + pay * bay) / (bax * bax + bay * bay), 0, 1); float dx = pax - bax * h, dy = pay - bay * h; return sqrtf(dx * dx + dy * dy); }
static float sd_fluke(v3 p) {   // 尾びれ：xz 平面の、後ろへ流れた翼の形（前縁は後ろへ反り、後縁は中央に小さな切れこみと細かいぎざぎざ）
  float yc = cy(1.0f); float sl = (cy(1.0f) - cy(.97f)) / .03f; v3 q = V(p.x - .49f, p.y - yc, p.z);
  float ang = atanf(sl); float c = cosf(ang), s = sinf(ang); float qx = c * q.x + s * q.y, qy = -s * q.x + c * q.y;
  float w = .175f; float az = fabsf(q.z); float a = clampf(az / w, 0, 1);
  float lead = .32f * w * a * a;                                       // 前縁：外へ行くほど後ろ
  float chord = .08f * (1 - a * a) * (1 - .25f * a) + .004f;           // 弦の長さ：根元が広く、先は細い
  float trail = lead + chord - .018f * expf(-az / .012f) + .0025f * sinf(az * 190) * a;   // 後縁：中央の切れこみ＋ぎざぎざ
  float dx = fmaxf(lead - qx, qx - trail), dz = az - w; float d2 = fmaxf(dx, dz);
  float th = .012f * (1 - a) + .0025f; return fmaxf(d2, fabsf(qy) - th) * .8f;
}
static float sd_pec(v3 p, float side) {   // 胸びれ：体長の約1/3の細長い翼。下向き外向きに伸び、先へ細くなる。前の縁に小さなこぶ
  v3 o = V(-.25f, -.06f, side * .095f); v3 q = sub(p, o); q.z *= side; float sw = .16f * sinf(PH + 1.2f);   // 胸びれは尾の1往復に合わせて、ゆっくり大きくあおぐ（ループで切れないよう PH の周期）
  v3 d0 = V(.32f, -.42f - sw, .62f), d1 = V(.88f, -.24f, .20f); v3 dir = nrm(add(mul(d0, 1 - PREL), mul(d1, PREL))); float Lp = .32f; float t = clampf(dot(q, dir), 0, Lp); v3 r = sub(q, mul(dir, t));
  v3 wa = nrm(V(1, 0, 0)); wa = nrm(sub(wa, mul(dir, dot(wa, dir)))); v3 ta = V(dir.y * wa.z - dir.z * wa.y, dir.z * wa.x - dir.x * wa.z, dir.x * wa.y - dir.y * wa.x);
  float a = dot(r, wa), b = dot(r, ta); float f = t / Lp;
  float wdt = .042f * (1 - f) * (1 - .3f * f) + .006f; float knob = a < 0 ? .0018f * sinf(t * 75) : 0;   // 前の縁（-a 側）にこぶ
  float th = .012f * (1 - f) + .003f;
  float e = sqrtf((a / (wdt + knob)) * (a / (wdt + knob)) + (b / th) * (b / th)); float de = (e - 1) * fminf(wdt, th) * .9f; float along = dot(q, dir); float ex = fmaxf(along - Lp, 0) + fmaxf(-along, 0);
  return ex > 0 ? sqrtf(fmaxf(de, 0) * fmaxf(de, 0) + ex * ex) : de;
}
static float sd_dorsal(v3 p) { float u = .62f; v3 q = V(p.x - (u - .5f), p.y - (cy(u) + .075f), p.z); float d2 = fmaxf(fmaxf(-q.y, q.y - .028f), fmaxf(-q.x - .03f + q.y * .4f, q.x - .03f + q.y * 1.3f)); return fmaxf(d2, fabsf(q.z) - .006f); }
static int MAT;
static float sd(v3 p) {
  float d = sd_body(p); MAT = 0;
  float f = sd_fluke(p); if (f < d) MAT = 1; d = smin(d, f, .012f);
  for (int s = -1; s <= 1; s += 2) { float e = sd_pec(p, (float)s); if (e < d) MAT = 2; d = smin(d, e, .02f); }
  d = smin(d, sd_dorsal(p), .015f); return d;
}
static v3 normal(v3 p) { float e = .0008f; return nrm(V(sd(V(p.x + e, p.y, p.z)) - sd(V(p.x - e, p.y, p.z)), sd(V(p.x, p.y + e, p.z)) - sd(V(p.x, p.y - e, p.z)), sd(V(p.x, p.y, p.z + e)) - sd(V(p.x, p.y, p.z - e)))); }
// cam: 位置・前・右・上（12）。scale：体長の実寸（m）—吸収の計算に使う
void render(int W, int H, float *cam, float fov, float ph, float amp, float meters, float *out) {
  PH = ph; AMP = amp; v3 ro = V(cam[0], cam[1], cam[2]), fw = V(cam[3], cam[4], cam[5]), rt = V(cam[6], cam[7], cam[8]), up = V(cam[9], cam[10], cam[11]);
  v3 SUN = nrm(V(.15f, 1, .25f));
  #pragma omp parallel for schedule(dynamic, 4)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
    float u = (2 * (i + .5f) - W) / H * fov, v = -(2 * (j + .5f) - H) / H * fov; v3 rd = nrm(add(fw, add(mul(rt, u), mul(up, v))));
    float t = 0; int hit = 0; float tmax = len(ro) + 1.5f;
    for (int k = 0; k < 200; k++) { v3 p = add(ro, mul(rd, t)); float d = sd(p); if (d < .0006f) { hit = 1; break; } t += d * .55f; if (t > tmax) break; }
    int o = (j * W + i) * 4;
    if (!hit) { out[o] = out[o + 1] = out[o + 2] = out[o + 3] = 0; continue; }
    v3 p = add(ro, mul(rd, t)); v3 n = normal(p); int m = MAT;
    // 色：背中（上）は暗く、腹（下）は明るい。胸びれは白っぽい。尾びれの裏は白い模様
    float belly = clampf(-n.y * 1.1f + .05f, 0, 1); belly = belly * belly * (3 - 2 * belly); float uu = p.x + .5f;
    v3 dark = V(.055f, .065f, .075f), light = V(.62f, .64f, .63f);
    float bl = 1 - .45f * clampf((uu - .5f) / .25f, 0, 1); v3 alb = add(mul(dark, 1 - belly), mul(light, belly * bl));
    if (m == 2) alb = add(mul(alb, .25f), mul(V(.70f, .72f, .70f), .75f));
    if (m == 1 && n.y < 0) alb = add(mul(alb, .5f), mul(V(.65f, .66f, .64f), .5f));
    // のどのひだ：腹側、体の前半に細い溝（法線をゆらして陰を作る）
    if (m == 0 && uu < .52f && uu > .04f && p.y < cy(uu) - .02f) { float g = sinf(p.z * 260); n = nrm(add(n, V(0, 0, .35f * g * belly))); alb = mul(alb, .86f + .14f * fabsf(g)); }
    // 頭のこぶ（結節）：頭の上に小さな点
    if (m == 0 && uu < .16f && n.y > .5f) { float kz = sinf(p.x * 150) * sinf(p.z * 150); if (kz > .92f) alb = mul(alb, 1.35f); }
    if (m == 0 && uu < .30f) { float ml = cy(uu) - .012f - .05f * (1 - uu / .3f) * 0; float dm = fabsf(p.y - (cy(uu) - .02f + .03f * uu)); if (dm < .004f && fabsf(p.z) > .03f) alb = mul(alb, .35f); }   // 口の線
    float dif = fmaxf(dot(n, SUN), 0); float sky = .5f + .5f * n.y;
    v3 lit = V(alb.x * (dif * .55f + sky * .22f), alb.y * (dif * .72f + sky * .38f), alb.z * (dif * .82f + sky * .52f));
    float fr = powf(1 - fmaxf(dot(n, mul(rd, -1)), 0), 3); lit = add(lit, V(.02f * fr, .06f * fr, .09f * fr));
    out[o] = lit.x; out[o + 1] = lit.y; out[o + 2] = lit.z; out[o + 3] = t;
  }
}

// 切り絵用：色ではなく「部分の番号」を返す。0=外 1=背中 2=腹 3=のどのひだの線 4=口の線 5=目 6=胸びれ 7=尾びれ 8=頭のこぶ
void render_ids(int W, int H, float *cam, float fov, float ph, float amp, float *out) {
  PH = ph; AMP = amp; v3 ro = V(cam[0], cam[1], cam[2]), fw = V(cam[3], cam[4], cam[5]), rt = V(cam[6], cam[7], cam[8]), up = V(cam[9], cam[10], cam[11]);
  #pragma omp parallel for schedule(dynamic, 4)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
    float u = (2 * (i + .5f) - W) / H * fov, v = -(2 * (j + .5f) - H) / H * fov; v3 rd = nrm(add(fw, add(mul(rt, u), mul(up, v))));
    float t = 0; int hit = 0; float tmax = len(ro) + 1.5f;
    for (int k = 0; k < 200; k++) { v3 p = add(ro, mul(rd, t)); float d = sd(p); if (d < .0006f) { hit = 1; break; } t += d * .55f; if (t > tmax) break; }
    if (!hit) { out[j * W + i] = 0; continue; }
    v3 p = add(ro, mul(rd, t)); int m = MAT; float uu = p.x + .5f; float c = cy(clampf(uu, 0, 1)); float ry, rz; rad(clampf(uu, 0, 1), &ry, &rz); float id = 1;
    if (m == 2) id = 6; else if (m == 1) id = 7;
    else {
      float rel = (p.y - c) / ry;
      if (rel < -.15f + .25f * clampf((uu - .55f) / .3f, 0, 1)) id = 2;
      if (id == 2 && uu < .50f && uu > .06f && fabsf(sinf((p.y - c) * 330)) > .93f) id = 3;
      if (uu < .30f && fabsf(p.y - (c - .022f + .035f * uu)) < .0032f) id = 4;
      float ex = (uu - .275f) / .009f, ey = (p.y - (c - .005f)) / .006f; if (ex * ex + ey * ey < 1 && fabsf(p.z) > rz * .5f) id = 5;
    }
    out[j * W + i] = id;
  }
}
