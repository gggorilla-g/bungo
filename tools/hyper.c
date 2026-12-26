// hyper.c — kinetic.c に実写寄りの質感を足したもの（12/24 持ち主「質感もう少しリアルにして。ハイパーリアリティで」）。映り込み（周りの部品を1回たどる）、金属の加工跡・曇り、木目、塗装の艶、面光源。模様は部品ごとの座標と大きさで決めるので、段が変わっても同じに見える
// もとの説明：距離関数で立体を描く（KINETIC CANON 用）。部品＝22個の数：種類,材質,組, そのあと形の数
//  0 球 c r / 1 丸棒 a b r / 2 角丸の箱 c h 右 上 角丸 / 3 円柱 a b r 角丸 / 4 輪 c 軸 R r / 5 円すい台の歯車 a 軸 右 長さ r0 r1 歯数 歯の深さ
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define PN 22
typedef struct { float x, y, z; } V;
static int FLOOR = 1; static float FG0 = 1e8f, FG1 = 2e8f; void set_env(int fl, float f0, float f1) { FLOOR = fl; FG0 = f0; FG1 = f1; }   // 床の有無、奥の霞（距離）
static inline V v(float a, float b, float c) { V r = {a, b, c}; return r; }
static inline V add(V a, V b) { return v(a.x+b.x, a.y+b.y, a.z+b.z); } static inline V sub(V a, V b) { return v(a.x-b.x, a.y-b.y, a.z-b.z); } static inline V mul(V a, float s) { return v(a.x*s, a.y*s, a.z*s); }
static inline float dot(V a, V b) { return a.x*b.x+a.y*b.y+a.z*b.z; } static inline V crs(V a, V b) { return v(a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x); } static inline float len(V a) { return sqrtf(dot(a, a)); } static inline V nrm(V a) { return mul(a, 1/len(a)); }
static inline float cl(float a, float l, float h) { return a < l ? l : a > h ? h : a; }
#define P3(q) v((q)[0], (q)[1], (q)[2])
static float sd(const float *p, V x) {
    const float *q = p + 3;
    switch ((int)p[0]) {
    case 0: return len(sub(x, P3(q))) - q[3];
    case 1: { V a = P3(q), pa = sub(x, a), ba = sub(P3(q+3), a); float h = cl(dot(pa, ba)/fmaxf(dot(ba, ba), 1e-14f), 0, 1); return len(sub(pa, mul(ba, h))) - q[6]; }
    case 2: { V d = sub(x, P3(q)), U = P3(q+6), W = P3(q+9), N = crs(U, W); float r = q[12]; float a = fabsf(dot(d, U)) - q[3] + r, b = fabsf(dot(d, W)) - q[4] + r, c = fabsf(dot(d, N)) - q[5] + r; float ma = fmaxf(a, 0), mb = fmaxf(b, 0), mc = fmaxf(c, 0); return sqrtf(ma*ma+mb*mb+mc*mc) + fminf(fmaxf(a, fmaxf(b, c)), 0) - r; }
    case 3: { V a = P3(q), ba = sub(P3(q+3), a), pa = sub(x, a); float L = fmaxf(len(ba), 1e-7f); V n = mul(ba, 1/L); float h = dot(pa, n), r = q[7]; float R = sqrtf(fmaxf(dot(pa, pa) - h*h, 0)); float dx = R - q[6] + r, dy = fabsf(h - L/2) - L/2 + r; float mx = fmaxf(dx, 0), my = fmaxf(dy, 0); return sqrtf(mx*mx+my*my) + fminf(fmaxf(dx, dy), 0) - r; }
    case 4: { V d = sub(x, P3(q)), n = P3(q+3); float h = dot(d, n), R = sqrtf(fmaxf(dot(d, d) - h*h, 0)) - q[6]; return sqrtf(R*R + h*h) - q[7]; }
    case 7: { V d = sub(x, P3(q)), n = P3(q+3), U = P3(q+6), W = crs(n, U); float h = dot(d, n), a = dot(d, U), b = dot(d, W), R = sqrtf(a*a+b*b), Rc = cl(R, q[11], q[10]), A = q[13], m = q[12], kr = q[14]; if (A == 0) return fmaxf(fmaxf(h - q[9], -h), fmaxf(R - q[10], q[11] - R)); float top = q[9] + A*cosf(m*atan2f(b, a) + kr*Rc), c = 1/sqrtf(1 + A*A*(m*m/fmaxf(Rc*Rc, 1e-6f) + kr*kr)); return fmaxf(fmaxf((h - top)*c, -h), fmaxf(R - q[10], q[11] - R))*.8f; }   // 波うつ円盤（正面カム）
    case 10: { V d = sub(x, P3(q)), n = P3(q+3); float h = dot(d, n), R = sqrtf(fmaxf(dot(d, d) - h*h, 0)), a = q[9]/(q[10]*q[10]); return fmaxf(fmaxf((h + a*R*R)/sqrtf(1 + 4*a*a*R*R), -h - q[9]), R - q[10]); }   // 放物面の丘（高さ q9、半径 q10）
    case 8: { V d = sub(x, P3(q)), n = P3(q+3), U = P3(q+6), W = crs(n, U); float h = dot(d, n), a = fabsf(dot(d, U)), b = fabsf(dot(d, W)), R = sqrtf(a*a+b*b), D = q[14]; float s_ = (a+b)*.70710678f, t_ = fabsf(a-b)*.70710678f; float sl = s_ < q[11] ? sqrtf((s_-q[11])*(s_-q[11]) + t_*t_) - q[13] : t_ - q[13]; float mx_ = fmaxf(a, b), mn_ = fminf(a, b), ar = q[12] - sqrtf((mx_-D)*(mx_-D) + mn_*mn_); return fmaxf(fmaxf(fmaxf(R - q[10], -sl), ar), fabsf(h - q[9]*.5f) - q[9]*.5f); }   // ゼネバの従動車（溝4本）
    case 9: { V d = sub(x, P3(q)), n = P3(q+3), U = P3(q+6), W = crs(n, U); float h = dot(d, n), a = dot(d, U), b = dot(d, W), R = sqrtf(a*a+b*b); float ar = q[11] - sqrtf((a-q[14])*(a-q[14]) + b*b); return fmaxf(fmaxf(R - q[10], ar), fabsf(h - q[9]*.5f) - q[9]*.5f); }   // 欠けのある円盤
    case 5: { V d = sub(x, P3(q)), n = P3(q+3), U = P3(q+6), W = crs(n, U); float L = q[9], h = dot(d, n), a = dot(d, U), b = dot(d, W), R = sqrtf(a*a+b*b); float k = cl(h/L, 0, 1), r = q[10] + (q[11]-q[10])*k, th_ = q[13]*.5f*(r/fmaxf(q[10], q[11])), m_ = .7f; if (R > r - 1.6f*th_ && R < r + 2.2f*th_) { float sl = th_*2.4f*q[12]/R; m_ = 1/sqrtf(1.6f + sl*sl); r += th_*cl(2.4f*cosf(q[12]*atan2f(b, a)), -1, 1); } else if (R > r) r += th_; else r -= th_; float dx = R - r, dy = fabsf(h - L/2) - L/2; return (fmaxf(dx, dy) > 0 ? sqrtf(powf(fmaxf(dx, 0), 2) + powf(fmaxf(dy, 0), 2)) : fmaxf(dx, dy))*m_; }
    }
    return 1e9f;
}
static V ctr(const float *p, float *r) {   // 部品を包む球
    const float *q = p + 3;
    switch ((int)p[0]) { case 0: *r = q[3]; return P3(q); case 1: *r = len(sub(P3(q+3), P3(q)))/2 + q[6]; return mul(add(P3(q), P3(q+3)), .5f); case 2: *r = sqrtf(q[3]*q[3]+q[4]*q[4]+q[5]*q[5]); return P3(q);
    case 3: { float L = len(sub(P3(q+3), P3(q)))/2; *r = sqrtf(L*L + q[6]*q[6]); return mul(add(P3(q), P3(q+3)), .5f); } case 4: *r = q[6] + q[7]; return P3(q); default: { float m = fmaxf(q[10], q[11]) + q[13]; *r = sqrtf(m*m + q[9]*q[9]); return P3(q); } }
}
static void seg(const float *p, V *a, V *b, float *r) {   // 部品を包む丸棒
    const float *q = p + 3; if (p[0] == 1 || p[0] == 3) { *a = P3(q); *b = P3(q+3); *r = q[6]*(p[0] == 3 ? 1.42f : 1); if (p[0] == 3 && len(sub(*b, *a)) < q[6]) { float R; *a = *b = ctr(p, &R); *r = R; } return; }
    if (p[0] == 2) { V U = P3(q+6), W = P3(q+9), N = crs(U, W), c = P3(q); float h[3] = {q[3], q[4], q[5]}; int k = h[0] > h[1] ? (h[0] > h[2] ? 0 : 2) : (h[1] > h[2] ? 1 : 2); V d = k == 0 ? U : k == 1 ? W : N; *a = sub(c, mul(d, h[k])); *b = add(c, mul(d, h[k])); *r = sqrtf(h[(k+1)%3]*h[(k+1)%3] + h[(k+2)%3]*h[(k+2)%3]); return; }
    *a = *b = ctr(p, r);
}
typedef struct { const float *p; int n; int ng; int *g0; V *gc; float *gr; V *pc; float *pr; } S;
static float map(const S *s, V x, int *id) {   // 床 y=0 と全部の部品。組ごとの包む球で飛ばす
    float d = FLOOR ? x.y : 1e3f; int k = -1;
    for (int g = 0; g < s->ng; g++) { float e = len(sub(x, s->gc[g])) - s->gr[g]; if (e >= d) continue;
        for (int i = s->g0[g]; i < s->g0[g+1]; i++) { V c = sub(x, s->pc[i]); float t = d + s->pr[i]; if (t < 0 || dot(c, c) >= t*t) continue; float q = sd(s->p + i*PN, x); if (q < d) { d = q; k = i; } } }
    if (id) *id = k; return d;
}
static float mapl(const S *s, const int *l, int n, V x, int *id) { float d = FLOOR ? x.y : 1e3f; int k = -1; for (int j = 0; j < n; j++) { int i = l[j]; V c = sub(x, s->pc[i]); float t = d + s->pr[i]; if (t < 0 || dot(c, c) >= t*t) continue; float q = sd(s->p + i*PN, x); if (q < d) { d = q; k = i; } } if (id) *id = k; return d; }
// 影：光は平行なので、光の向きから見た升目ごとに部品の一覧を作っておく
#define GN 160
static V SL, SU, SW; static int *GS, *GI; static const float GX = 4.0f;
static int cell(float a) { float q = (a + GX)/(2*GX)*GN; int i = q < 1e6f && q > -1e6f ? (int)q : 0; return i < 0 ? 0 : i > GN-1 ? GN-1 : i; }   // 数でない値（0割り）が来ても配列の外へ出ない（12/25 書き出しの途中で落ちていた原因）
static void sgrid(const S *s, V L) { SL = L; SU = nrm(crs(v(0,1,0), L)); SW = crs(L, SU); GS = calloc(GN*GN+1, 4); GI = 0; int *cnt = 0;
    for (int pass = 0; pass < 2; pass++) { if (pass) { int a = 0; for (int i = 0; i < GN*GN; i++) { int c = GS[i]; GS[i] = a; a += c; } GS[GN*GN] = a; GI = malloc(4*(a+1)); cnt = malloc(4*GN*GN); memcpy(cnt, GS, 4*GN*GN); }
        for (int i = 0; i < s->n; i++) { V a, b; float r; seg(s->p + i*PN, &a, &b, &r); r += .11f; float ax = dot(a, SU), ay = dot(a, SW), bx = dot(b, SU), by = dot(b, SW), c = 2*GX/GN; int x0 = cell(fminf(ax,bx)-r), x1 = cell(fmaxf(ax,bx)+r), y0 = cell(fminf(ay,by)-r), y1 = cell(fmaxf(ay,by)+r); float dx = bx-ax, dy = by-ay, l2 = dx*dx+dy*dy+1e-9f;
            for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { float px = -GX+(x+.5f)*c-ax, py = -GX+(y+.5f)*c-ay, h = cl((px*dx+py*dy)/l2, 0, 1), ex = px-dx*h, ey = py-dy*h, R = r + c*.75f; if (ex*ex+ey*ey > R*R) continue; if (pass) GI[cnt[y*GN+x]++] = i; else GS[y*GN+x]++; } } }
    free(cnt); }
// 部品の升目（反射と隅の暗さ用）：升ごとに VM より近い部品の一覧。それより遠ければ VM を返す
#define VN 80
static const float VX = 4.0f, VM = .15f; static int *VS_ = 0, *VI = 0;
static void vgrid(const S *s) { long NN_ = (long)VN*VN*VN; VS_ = calloc(NN_+1, 4); VI = 0; int *cnt = 0; float c = 2*VX/VN, hd = c*.8661f;
    for (int pass = 0; pass < 2; pass++) { if (pass) { int a = 0; for (long i = 0; i < NN_; i++) { int k = VS_[i]; VS_[i] = a; a += k; } VS_[NN_] = a; VI = malloc(4L*(a+1)); cnt = malloc(4*NN_); memcpy(cnt, VS_, 4*NN_); }
        for (int i = 0; i < s->n; i++) { V a, b; float r; seg(s->p + i*PN, &a, &b, &r); float R = r + VM; int lo[3], hi[3]; float al[3] = {fminf(a.x,b.x), fminf(a.y,b.y), fminf(a.z,b.z)}, ah[3] = {fmaxf(a.x,b.x), fmaxf(a.y,b.y), fmaxf(a.z,b.z)}; int out = 0; for (int k = 0; k < 3; k++) { float u = (al[k]-R+VX)/c, w = (ah[k]+R+VX)/c; if (w < 0 || u >= VN) out = 1; lo[k] = (int)cl(u, 0, VN-1); hi[k] = (int)cl(w, 0, VN-1); } if (out) continue; V d = sub(b, a); float l2 = dot(d, d) + 1e-9f, q2 = (R+hd)*(R+hd);
            for (int z = lo[2]; z <= hi[2]; z++) for (int y = lo[1]; y <= hi[1]; y++) for (int x = lo[0]; x <= hi[0]; x++) { V p = v(-VX+(x+.5f)*c, -VX+(y+.5f)*c, -VX+(z+.5f)*c), w = sub(p, a); V e = sub(w, mul(d, cl(dot(w, d)/l2, 0, 1))); if (dot(e, e) > q2) continue; long k = ((long)z*VN+y)*VN+x; if (pass) VI[cnt[k]++] = i; else VS_[k]++; } } }
    free(cnt); }
static float mapv(const S *s, V x, int *id) { float c = VN/(2*VX); int a = (int)floorf((x.x+VX)*c), b = (int)floorf((x.y+VX)*c), e = (int)floorf((x.z+VX)*c); if (id) *id = -1; if (a < 0 || b < 0 || e < 0 || a >= VN || b >= VN || e >= VN) return VM; long k = ((long)e*VN+b)*VN+a; float d = VM; for (int j = VS_[k]; j < VS_[k+1]; j++) { int i = VI[j]; V q = sub(x, s->pc[i]); float t = d + s->pr[i]; if (t < 0 || dot(q, q) >= t*t) continue; float h = sd(s->p + i*PN, x); if (h < d) { d = h; if (id) *id = i; } } return d; }
static void bounds(S *s) { for (int i = 0; i < s->n; i++) s->pc[i] = ctr(s->p + i*PN, &s->pr[i]);
    for (int g = 0; g < s->ng; g++) { V lo = v(1e9,1e9,1e9), hi = v(-1e9,-1e9,-1e9); for (int i = s->g0[g]; i < s->g0[g+1]; i++) { V c = s->pc[i]; float r = s->pr[i]; lo = v(fminf(lo.x, c.x-r), fminf(lo.y, c.y-r), fminf(lo.z, c.z-r)); hi = v(fmaxf(hi.x, c.x+r), fmaxf(hi.y, c.y+r), fmaxf(hi.z, c.z+r)); } V c = mul(add(lo, hi), .5f); float R = 0; for (int i = s->g0[g]; i < s->g0[g+1]; i++) R = fmaxf(R, len(sub(s->pc[i], c)) + s->pr[i]); s->gc[g] = c; s->gr[g] = R; } }
static float shadow(const S *s, V o, V d, float k, float mx) { int c_ = cell(dot(o, SW))*GN + cell(dot(o, SU)), n_ = GS[c_+1] - GS[c_]; const int *l_ = GI + GS[c_]; if (!n_) return 1; float r = 1, t = .012f; for (int i = 0; i < 48 && t < mx; i++) { float h = mapl(s, l_, n_, add(o, mul(d, t)), 0); if (h < .0006f) return 0; r = fminf(r, k*h/t); t += cl(h, .008f, .5f); } r = cl(r, 0, 1); return r*r*(3-2*r); }
static float ss_(float a, float b, float x) { x = cl((x-a)/(b-a), 0, 1); return x*x*(3-2*x); }
static float hsh(int x, int y, int z) { uint32_t h = (uint32_t)x*374761393u + (uint32_t)y*668265263u + (uint32_t)z*2147483647u; h = (h^(h>>13))*1274126177u; h ^= h>>16; return (h & 0xffffff)/16777215.f; }
static float nz3(V p) { int x = (int)floorf(p.x), y = (int)floorf(p.y), z = (int)floorf(p.z); float a = p.x-x, b = p.y-y, c = p.z-z; a = a*a*(3-2*a); b = b*b*(3-2*b); c = c*c*(3-2*c); float s = 0; for (int i = 0; i < 8; i++) s += hsh(x+(i&1), y+((i>>1)&1), z+(i>>2))*((i&1)?a:1-a)*((i&2)?b:1-b)*((i&4)?c:1-c); return s; }
static float fbm(V p) { return .55f*nz3(p) + .28f*nz3(mul(p, 2.07f)) + .17f*nz3(mul(p, 4.3f)); }
static float box2(float u, float w, float a, float b, float e) { return ss_(a-e, a+e, u)*(1-ss_(b-e, b+e, u))*w; }
// スタジオの明かり：上の大きい面光源、左の縦長、右うしろの細い縁の光、下からの弱い返り
static V env(V d, float rough) { float e = .05f + rough*.55f, up = d.y; float h = .50f + .30f*ss_(-.3f, 1, up) - .16f*ss_(0, -1, up); V c = v(h*1.03f, h*.985f, h*.92f);   // 白に近いアイボリーの空間
    { float k = ss_(.25f, .60f, d.x)*(1-ss_(.72f, .95f, d.x))*ss_(-.75f, -.45f, d.y)*(1-ss_(.35f, .70f, d.y)); float k2 = ss_(-.98f, -.86f, d.x) > 0 ? 0 : 0; float k3 = ss_(.30f, .62f, -d.y)*(1-ss_(.70f, .97f, -d.y)); c = mul(c, 1 - (1-.6f*rough)*fminf(.86f*k + k2 + .62f*k3, .9f)); }   // 黒い板（金属の輪郭を出すための暗い映り込み）
    float iy = 1/fmaxf(d.y, .05f); float t = d.y > .05f ? box2((d.x*iy), 1, -1.35f, .35f, e)*box2((d.z*iy), 1, -.35f, 1.15f, e)*ss_(.05f, .35f, d.y) : 0; float g = .80f + .20f*cosf(d.x*iy*9)*(1-rough); c = add(c, mul(v(1.0f,.95f,.86f), t*2.0f*g));
    float l = d.x < -.05f ? box2(d.z/-fminf(d.x, -.05f), 1, .10f, .62f, e)*box2(d.y/-fminf(d.x, -.05f), 1, -.75f, 1.0f, e)*ss_(-.05f, -.3f, d.x) : 0; c = add(c, mul(v(1.0f,.93f,.82f), l*1.0f));
    float q = d.x > .05f ? box2(d.z/fmaxf(d.x, .05f), 1, -.75f, -.42f, e)*box2(d.y/fmaxf(d.x, .05f), 1, -.9f, 1.3f, e)*ss_(.05f, .3f, d.x) : 0; c = add(c, mul(v(.80f,.90f,1.0f), q*.6f)); return c; }
static V loc(const float *p, V x, float *R) {   // 部品ごとの座標（太さを1とする）
    const float *q = p + 3; int t = (int)p[0]; V c = P3(q), d = sub(x, c);
    if (t == 0) { *R = q[3]; return mul(d, 1/q[3]); }
    if (t == 2) { V U = P3(q+6), W = P3(q+9), N = crs(U, W); float m = fmaxf(fminf(q[3], fminf(q[4], q[5])), 1e-6f); *R = m; return v(dot(d,U)/m, dot(d,W)/m, dot(d,N)/m); }
    V n = t >= 4 ? P3(q+3) : nrm(sub(P3(q+3), c)); V U = fabsf(n.y) < .9f ? nrm(crs(n, v(0,1,0))) : nrm(crs(n, v(1,0,0))), W = crs(n, U); if (t >= 5) { U = P3(q+6); W = crs(n, U); }
    float a = dot(d, U), b = dot(d, W), h = dot(d, n);
    if (t == 4) { float r = q[7]; *R = r; return v(sqrtf(a*a+b*b)/r - q[6]/r, h/r, atan2f(b, a)*q[6]/r); }
    float r = t >= 5 ? q[10]*.25f : q[6]; *R = r; return v(a/r, b/r, h/r);
}
static V alb(const float *m, V l, int ty, float *rg) {   // 色と粗さ
    V C = P3(m); float k = m[6]; *rg = .55f - .45f*m[3];
    if (m[4] > .5f) { float n = fbm(mul(l, .55f)), f = nz3(v(l.x*1.5f, l.y*1.5f, l.z*22)); float pat = .8f*ss_(.45f, .90f, n); *rg = .13f + .10f*f + .20f*pat; C = mul(C, 1.04f - .10f*f); return v(C.x*(1-.34f*pat), C.y*(1-.42f*pat), C.z*(1-.44f*pat)); }
    if (k == 1) { float w = nz3(v(l.x*1.1f+5, l.y*1.1f, l.z*.05f))*3.4f + l.x*.55f; float g = .5f + .5f*sinf(w*7), p = nz3(v(l.x*13, l.y*13, l.z*.45f)); float q = .60f + .55f*g - .34f*ss_(.55f, .85f, p); *rg = .34f + .16f*p; return v(C.x*q*1.25f, C.y*q*1.12f, C.z*q); }
    if (k == 3) { *rg = .30f + .12f*nz3(v(l.x*3, l.y*3, l.z*2)); return C; }
    float n = fbm(mul(l, 1.6f)), sp = ss_(.80f, .86f, nz3(mul(l, 17))); *rg = (m[3] > .6f ? .075f : .26f) + .07f*ss_(.52f, .75f, n); return add(mul(C, .94f + .12f*n), v(.012f*sp, .012f*sp, .011f*sp));
}
static V KL;
static V cheap(const S *s, const float *mt, V x, V n, int id) { float R, rg; const float *p = s->p + id*PN, *m = mt + (int)p[1]*8; V C = alb(m, loc(p, x, &R), (int)p[0], &rg); float nl = cl(dot(n, KL), 0, 1); V a = env(n, 1); float met = m[4]; return v(C.x*((1-.75f*met)*(1.2f*nl) + a.x*.9f + m[5]), C.y*((1-.75f*met)*(1.13f*nl) + a.y*.9f + m[5]), C.z*((1-.75f*met)*(1.02f*nl) + a.z*.9f + m[5])); }
static V nrmal(const float *p, V x, float e) { V a = v(1,-1,-1), b = v(-1,-1,1), c = v(-1,1,-1), f = v(1,1,1); return nrm(add(add(mul(a, sd(p, add(x, mul(a, e)))), mul(b, sd(p, add(x, mul(b, e))))), add(mul(c, sd(p, add(x, mul(c, e)))), mul(f, sd(p, add(x, mul(f, e))))))); }
static V shade(const S *s, const int *la, int na, const float *mt, V E, V d, float t, int id, const float *bg) {
    V x = add(E, mul(d, t)); const float *p = s->p + id*PN; float e = .0004f*(1 + t*.25f); V n = nrmal(p, x, e); const float *m = mt + (int)p[1]*8; float R, rg; V l = loc(p, x, &R), C = alb(m, l, (int)p[0], &rg); float met = m[4];
    float px = R*900/t; float fd = ss_(2.5f, 9, px);   // 小さく写る部品には細かい凹凸を付けない（ちらつき防止）
    if (met > .5f) { float a = nz3(v(l.x*1.2f, l.y*1.2f, l.z*26)) - .5f, b = nz3(mul(l, 2.3f)) - .5f, c = nz3(v(l.y*2.3f+9, l.x*2.3f, l.z*2)) - .5f; n = nrm(add(n, mul(v(a*.035f + b*.022f, a*.028f + c*.022f, c*.022f - a*.032f), fd))); }
    else { float q = m[6] == 1 ? .16f : .018f; float a = nz3(mul(l, m[6] == 1 ? 7 : 5)) - .5f, b = nz3(mul(v(l.y+7, l.z, l.x), m[6] == 1 ? 7 : 5)) - .5f; n = nrm(add(n, mul(v(a, b, a*b*2), q*fd))); }
    V o = add(x, mul(n, .004f)); float nl = cl(dot(n, KL), 0, 1), sh = nl > 0 ? shadow(s, o, KL, 9, 5) : 0; float ao = 0, w = 1; for (int i = 1; i <= 5; i++) { float h = .028f*i*i*.45f + .008f; float q_ = mapv(s, add(x, mul(n, h)), 0); ao += w*(h - (q_ >= VM ? h : fminf(h, q_))); w *= .62f; } ao = cl(1 - ao*3.4f, .08f, 1);
    float nv = cl(-dot(n, d), 0, 1), f5 = powf(1 - nv, 5); V F0 = met > .5f ? C : v(.045f,.045f,.045f); V Fr = v(F0.x + (1-F0.x)*f5*(1-rg), F0.y + (1-F0.y)*f5*(1-rg), F0.z + (1-F0.z)*f5*(1-rg));
    V rd = sub(d, mul(n, 2*dot(d, n))); V rc = env(rd, rg);
    if (m[6] == 4) { V q = sub(x, P3(p + 3)); q = nrm(sub(q, mul(n, dot(q, n)))); rc = v(0,0,0); for (int i = 0; i < 11; i++) { float u = (i - 5)*.085f; V nn = nrm(add(n, mul(q, u))); rc = add(rc, env(sub(d, mul(nn, 2*dot(d, nn))), .22f)); } rc = mul(rc, 1/11.f); float g = (rc.x + rc.y + rc.z)/3; rc = mul(rc, .78f*g*g*g/(.35f + .3f*g*g)); }   // 旋盤で挽いた面：半径の向きにだけ映り込みがのびる
    float wt = fmaxf(Fr.x, Fr.y);
    if (wt > .06f && rg < .42f && px > 1.6f) { float tt = .012f; int k = -1; for (int i = 0; i < 26 && tt < 2.4f; i++) { int kk; float h = mapv(s, add(o, mul(rd, tt)), &kk); if (kk >= 0 && h < .0012f + tt*.002f) { k = kk; break; } tt += h; } if (k >= 0) { V y = add(o, mul(rd, tt)); V q = cheap(s, mt, y, nrmal(s->p + k*PN, y, .0008f), k); q = mul(q, .30f + .60f*ao*ss_(0, .12f, tt)); float a = 1 - ss_(1.2f, 2.4f, tt); a *= 1 - rg*.9f; rc = add(mul(rc, 1-a), mul(q, a)); } }
    V H = nrm(sub(KL, d)); float nh = cl(dot(n, H), 0, 1), a2 = rg*rg + .012f; a2 *= a2; float dn = nh*nh*(a2-1) + 1, D = a2/(3.1416f*dn*dn), vis = .25f/fmaxf((nl*(1-rg*.5f)+rg*.5f)*(nv*(1-rg*.5f)+rg*.5f), .05f); float sp = fminf(D*vis, 14)*nl*sh*1.5f;
    V am = env(n, 1); float bn = .5f - .5f*n.y; V df = v(1.15f*nl*sh + am.x*.98f*ao, 1.08f*nl*sh + am.y*.96f*ao, .98f*nl*sh + am.z*.93f*ao); float kd = met > .5f ? .06f : 1; float so = cl(ao*1.25f, 0, 1); so = so*(.35f + .65f*so);
    float wrap = met > .5f ? 0 : .06f*ss_(-.5f, .3f, dot(n, KL))*(1-nl); V out = v(C.x*(df.x*kd + wrap + m[5]) + Fr.x*(rc.x*so + sp), C.y*(df.y*kd + wrap*.8f + m[5]) + Fr.y*(rc.y*so + sp*.95f), C.z*(df.z*kd + wrap*.6f + m[5]) + Fr.z*(rc.z*so + sp*.86f));
    float f = t > FG0 ? cl((t - FG0)/(FG1 - FG0), 0, 1) : 0; f = f*f*(3-2*f); return v(out.x*(1-f) + bg[0]*f, out.y*(1-f) + bg[1]*f, out.z*(1-f) + bg[2]*f);
}
static V bgc(V d, const float *bg) { float k = 1; return v(bg[0]*k, bg[1]*k, bg[2]*k); }
static V ray(const S *s, const int *lp, int np, const int *la, int na, const float *mt, V E, V d, const float *bg, float *T, int *I) {
    float t = 0, mx = FLOOR ? 14 : fminf(FG1, 60); int id = -2; if (FLOOR && d.y < -1e-4f) mx = fminf(mx, -E.y/d.y + .01f);
    for (int i = 0; i < 160; i++) { int k; float h = mapl(s, lp, np, add(E, mul(d, t)), &k); if (h < .0004f*(1 + t*.5f)) { id = k; break; } t += h; if (t > mx) break; }
    if (FLOOR && id == -2 && d.y < -1e-4f && t >= mx - .02f && mx < 13.9f) { id = -1; t = -E.y/d.y; }
    if (id == -2) { *T = 1e9f; *I = -2; return bgc(d, bg); } *T = t; *I = id; return shade(s, la, na, mt, E, d, t, id, bg);
}
void render(float *col, float *dep, int W, int H, const float *prims, int n, const int *g0, int ng, const float *mt, const float *cam, const float *bg) {
    S s = {prims, n, ng, (int*)g0, malloc(ng*sizeof(V)), malloc(ng*4), malloc(n*sizeof(V)), malloc(n*4)}; bounds(&s); V E = P3(cam), X = P3(cam+3), Y = P3(cam+6), F = P3(cam+9); float f = cam[12]; int *idb = malloc((long)W*H*4);
    #define DIR(px, py) nrm(add(add(mul(X, ((px) - W*.5f)/f), mul(Y, (H*.5f - (py))/f)), F))
    KL = nrm(v(-.42f, .78f, .52f)); sgrid(&s, KL); vgrid(&s); enum { TS = 12 }; int tw = (W+TS-1)/TS, th = (H+TS-1)/TS; int *LS = malloc(4L*tw*th*(n+1)*2), *NP = malloc(4L*tw*th), *NA = malloc(4L*tw*th); V *sa = malloc(n*sizeof(V)), *sb = malloc(n*sizeof(V)); float *sr = malloc(n*4); for (int i = 0; i < n; i++) seg(s.p + i*PN, sa+i, sb+i, sr+i);
    for (int ty = 0; ty < th; ty++) for (int tx = 0; tx < tw; tx++) { long k = (long)ty*tw+tx; int *lp = LS + k*(n+1)*2, *la = lp + n+1, np = 0, na = 0; V d = DIR(tx*TS+TS*.5f, ty*TS+TS*.5f); float hw = TS*.78f/f;
        for (int i = 0; i < n; i++) { V u = sub(sb[i], sa[i]), w = sub(sa[i], E); float a = dot(u, u), b = dot(u, d), dd = dot(u, w), e = dot(d, w), D = a - b*b, sc = D > 1e-7f ? cl((b*e - dd)/D, 0, 1) : 0; float tc = e + b*sc; if (tc < 0) tc = 0; V q = sub(add(w, mul(u, sc)), mul(d, tc)); float ds = len(q); if (ds < sr[i] + hw*(tc + 1) + .004f) lp[np++] = i; if (ds < sr[i] + hw*(tc + 1) + .30f) la[na++] = i; } NP[k] = np; NA[k] = na; }
    #define TL(x, y) long k_ = (long)((y)/TS)*tw + (x)/TS; const int *lp = LS + k_*(n+1)*2, *la = lp + n+1; int np = NP[k_], na = NA[k_];
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { TL(x, y) long o = (long)y*W + x; V c = ray(&s, lp, np, la, na, mt, E, DIR(x+.5f, y+.5f), bg, dep + o, idb + o); col[o*3] = c.x; col[o*3+1] = c.y; col[o*3+2] = c.z; }
    float *c2 = malloc((long)W*H*12); memcpy(c2, col, (long)W*H*12);
    for (int y = 1; y < H-1; y++) for (int x = 1; x < W-1; x++) { long o = (long)y*W + x; int e = 0; for (int k = 0; k < 4 && !e; k++) { long q = o + (k == 0 ? 1 : k == 1 ? -1 : k == 2 ? W : -W); if (idb[q] != idb[o]) e = 1; else { float a = 0; for (int j = 0; j < 3; j++) a += fabsf(c2[q*3+j] - c2[o*3+j]); if (a > .10f + .12f*(c2[o*3]+c2[q*3])) e = 1; } }
        if (!e) continue; TL(x, y) static const float ox[8] = {.06f,.31f,.56f,.81f,.19f,.44f,.69f,.94f}, oy[8] = {.44f,.94f,.19f,.69f,.06f,.56f,.81f,.31f}; V a = v(0,0,0); for (int k = 0; k < 8; k++) { float T; int I; V c = ray(&s, lp, np, la, na, mt, E, DIR(x+ox[k], y+oy[k]), bg, &T, &I); a = add(a, v(cl(c.x,0,6), cl(c.y,0,6), cl(c.z,0,6))); } col[o*3] = a.x/8; col[o*3+1] = a.y/8; col[o*3+2] = a.z/8; }
    free(LS); free(NP); free(NA); free(sa); free(sb); free(sr); free(GS); free(GI); free(VS_); free(VI);
    free(c2); free(idb); free(s.gc); free(s.gr); free(s.pc); free(s.pr);
}
// 画面に細い線を重ねる（奥にある所は描かない）。点＝x,y,奥行き,濃さ。1画素に1度だけ（濃い方）
void strip(float *col, const float *dep, float *acc, int W, int H, const float *q, int n, float w, const float *rgb) {
    memset(acc, 0, (long)W*H*4);
    for (int i = 0; i + 1 < n; i++) { const float *a = q + i*4, *b = a + 4; if (a[2] < .1f || b[2] < .1f || (a[3] <= 0 && b[3] <= 0)) continue; float dx = b[0]-a[0], dy = b[1]-a[1], L2 = dx*dx+dy*dy+1e-6f; int x0 = cl(fminf(a[0], b[0])-w-1, 0, W-1), x1 = cl(fmaxf(a[0], b[0])+w+1, 0, W-1), y0 = cl(fminf(a[1], b[1])-w-1, 0, H-1), y1 = cl(fmaxf(a[1], b[1])+w+1, 0, H-1); if (L2 > 4e6f) continue;
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { float px = x+.5f-a[0], py = y+.5f-a[1], h = cl((px*dx+py*dy)/L2, 0, 1), ex = px-dx*h, ey = py-dy*h, d = sqrtf(ex*ex+ey*ey); float A = cl(w*.5f+.5f-d, 0, 1)*(a[3]+(b[3]-a[3])*h); if (A <= 0) continue; long o = (long)y*W+x; if (dep[o] < a[2]+(b[2]-a[2])*h - .012f) A *= .12f; if (A > acc[o]) acc[o] = A; } }
    for (long o = 0; o < (long)W*H; o++) if (acc[o] > 0) for (int j = 0; j < 3; j++) col[o*3+j] += (rgb[j] - col[o*3+j])*acc[o];
}
void dists(const float *prims, int n, const float *x, float *out) { for (int i = 0; i < n; i++) out[i] = sd(prims + i*PN, P3(x)); }   // 点から各部品までの距離（めり込みの確認用）

// レンズのぼけ：奥行きから円の大きさを決めて集める。q＝出力, 円の最大 mx 画素, ピントの距離 f0
void dof(const float *col, const float *dep, float *out, int W, int H, float f0, float k, float mx) {
    enum { N = 44 }; float ox[N], oy[N]; for (int i = 0; i < N; i++) { float r = sqrtf((i+.5f)/N), a = i*2.39996f; ox[i] = r*cosf(a); oy[i] = r*sinf(a); }
    float *cc = malloc((long)W*H*4), *mxn = malloc((long)W*H*4); for (long o = 0; o < (long)W*H; o++) { float z = fminf(dep[o], 30), c = k*(1 - f0/z); cc[o] = cl(c, -mx, mx*.55f); }
    int B = 8, bw = (W+B-1)/B, bh = (H+B-1)/B; float *bn = calloc(bw*bh, 4), *b2 = calloc(bw*bh, 4); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float c = fabsf(cc[(long)y*W+x]); int b = y/B*bw+x/B; if (c > bn[b]) bn[b] = c; }
    int rr = (int)(mx/B) + 1; for (int y = 0; y < bh; y++) for (int x = 0; x < bw; x++) { float m = 0; for (int j = -rr; j <= rr; j++) for (int i = -rr; i <= rr; i++) { int u = x+i, v_ = y+j; if (u < 0 || v_ < 0 || u >= bw || v_ >= bh) continue; float q = bn[v_*bw+u]; float ds = (sqrtf((float)(i*i+j*j)) - 1.5f)*B; if (q > ds && q > m) m = q; } b2[y*bw+x] = m; }
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { long o = (long)y*W+x; float R = b2[y/B*bw+x/B]; if (R < 1.5f) { for (int j = 0; j < 3; j++) out[o*3+j] = col[o*3+j]; continue; } float c0 = cc[o], z0 = dep[o]; float s[3] = {col[o*3], col[o*3+1], col[o*3+2]}, w = 1; float rt = hsh(x, y, 7)*6.2832f, cr = cosf(rt), sr = sinf(rt);
        for (int i = 0; i < N; i++) { float ax = (ox[i]*cr - oy[i]*sr)*R, ay = (ox[i]*sr + oy[i]*cr)*R; int u = x + (int)lrintf(ax), v_ = y + (int)lrintf(ay); if (u < 0 || v_ < 0 || u >= W || v_ >= H) continue; long q = (long)v_*W+u; float d = sqrtf(ax*ax+ay*ay), c = fabsf(cc[q]); if (dep[q] > z0) c = fminf(c, fabsf(c0)); float a = cl(c - d + 1, 0, 1); if (a <= 0) continue; s[0] += col[q*3]*a; s[1] += col[q*3+1]*a; s[2] += col[q*3+2]*a; w += a; }
        for (int j = 0; j < 3; j++) out[o*3+j] = s[j]/w; }
    free(cc); free(mxn); free(bn); free(b2);
}
