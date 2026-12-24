// kinetic.c — 距離関数で立体を描く（KINETIC CANON 用）。部品＝22個の数：種類,材質,組, そのあと形の数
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
    case 1: { V a = P3(q), pa = sub(x, a), ba = sub(P3(q+3), a); float h = cl(dot(pa, ba)/dot(ba, ba), 0, 1); return len(sub(pa, mul(ba, h))) - q[6]; }
    case 2: { V d = sub(x, P3(q)), U = P3(q+6), W = P3(q+9), N = crs(U, W); float r = q[12]; float a = fabsf(dot(d, U)) - q[3] + r, b = fabsf(dot(d, W)) - q[4] + r, c = fabsf(dot(d, N)) - q[5] + r; float ma = fmaxf(a, 0), mb = fmaxf(b, 0), mc = fmaxf(c, 0); return sqrtf(ma*ma+mb*mb+mc*mc) + fminf(fmaxf(a, fmaxf(b, c)), 0) - r; }
    case 3: { V a = P3(q), ba = sub(P3(q+3), a), pa = sub(x, a); float L = len(ba); V n = mul(ba, 1/L); float h = dot(pa, n), r = q[7]; float R = sqrtf(fmaxf(dot(pa, pa) - h*h, 0)); float dx = R - q[6] + r, dy = fabsf(h - L/2) - L/2 + r; float mx = fmaxf(dx, 0), my = fmaxf(dy, 0); return sqrtf(mx*mx+my*my) + fminf(fmaxf(dx, dy), 0) - r; }
    case 4: { V d = sub(x, P3(q)), n = P3(q+3); float h = dot(d, n), R = sqrtf(fmaxf(dot(d, d) - h*h, 0)) - q[6]; return sqrtf(R*R + h*h) - q[7]; }
    case 5: { V d = sub(x, P3(q)), n = P3(q+3), U = P3(q+6), W = crs(n, U); float L = q[9], h = dot(d, n), a = dot(d, U), b = dot(d, W), R = sqrtf(a*a+b*b); float k = cl(h/L, 0, 1), r = q[10] + (q[11]-q[10])*k; if (R < r + .05f && R > r*.6f) r += q[13]*.5f*cl(2.4f*cosf(q[12]*atan2f(b, a)), -1, 1)*(r/fmaxf(q[10], q[11])); float dx = R - r, dy = fabsf(h - L/2) - L/2; return (fmaxf(dx, dy) > 0 ? sqrtf(powf(fmaxf(dx, 0), 2) + powf(fmaxf(dy, 0), 2)) : fmaxf(dx, dy))*.7f; }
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
static int cell(float a) { return (int)cl((a + GX)/(2*GX)*GN, 0, GN-1); }
static void sgrid(const S *s, V L) { SL = L; SU = nrm(crs(v(0,1,0), L)); SW = crs(L, SU); GS = calloc(GN*GN+1, 4); GI = 0; int *cnt = 0;
    for (int pass = 0; pass < 2; pass++) { if (pass) { int a = 0; for (int i = 0; i < GN*GN; i++) { int c = GS[i]; GS[i] = a; a += c; } GS[GN*GN] = a; GI = malloc(4*(a+1)); cnt = malloc(4*GN*GN); memcpy(cnt, GS, 4*GN*GN); }
        for (int i = 0; i < s->n; i++) { V a, b; float r; seg(s->p + i*PN, &a, &b, &r); r += .17f; float ax = dot(a, SU), ay = dot(a, SW), bx = dot(b, SU), by = dot(b, SW), c = 2*GX/GN; int x0 = cell(fminf(ax,bx)-r), x1 = cell(fmaxf(ax,bx)+r), y0 = cell(fminf(ay,by)-r), y1 = cell(fmaxf(ay,by)+r); float dx = bx-ax, dy = by-ay, l2 = dx*dx+dy*dy+1e-9f;
            for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { float px = -GX+(x+.5f)*c-ax, py = -GX+(y+.5f)*c-ay, h = cl((px*dx+py*dy)/l2, 0, 1), ex = px-dx*h, ey = py-dy*h, R = r + c*.75f; if (ex*ex+ey*ey > R*R) continue; if (pass) GI[cnt[y*GN+x]++] = i; else GS[y*GN+x]++; } } }
    free(cnt); }
static void bounds(S *s) { for (int i = 0; i < s->n; i++) s->pc[i] = ctr(s->p + i*PN, &s->pr[i]);
    for (int g = 0; g < s->ng; g++) { V lo = v(1e9,1e9,1e9), hi = v(-1e9,-1e9,-1e9); for (int i = s->g0[g]; i < s->g0[g+1]; i++) { V c = s->pc[i]; float r = s->pr[i]; lo = v(fminf(lo.x, c.x-r), fminf(lo.y, c.y-r), fminf(lo.z, c.z-r)); hi = v(fmaxf(hi.x, c.x+r), fmaxf(hi.y, c.y+r), fmaxf(hi.z, c.z+r)); } V c = mul(add(lo, hi), .5f); float R = 0; for (int i = s->g0[g]; i < s->g0[g+1]; i++) R = fmaxf(R, len(sub(s->pc[i], c)) + s->pr[i]); s->gc[g] = c; s->gr[g] = R; } }
static float shadow(const S *s, V o, V d, float k, float mx) { int c_ = cell(dot(o, SW))*GN + cell(dot(o, SU)), n_ = GS[c_+1] - GS[c_]; const int *l_ = GI + GS[c_]; if (!n_) return 1; float r = 1, t = .012f; for (int i = 0; i < 48 && t < mx; i++) { float h = mapl(s, l_, n_, add(o, mul(d, t)), 0); if (h < .0006f) return 0; r = fminf(r, k*h/t); t += cl(h, .008f, .5f); } r = cl(r, 0, 1); return r*r*(3-2*r); }
static float env(V d, V *c) { // まわりの明かり（大きな面光源を上と左に）
    float up = d.y*.5f+.5f; float a = .16f + .50f*up*up; float s1 = cl((d.y - .55f)*4, 0, 1)*cl(1 - fabsf(d.x + .15f)*1.6f, 0, 1); float s2 = cl((-d.x - .45f)*4, 0, 1)*cl(1 - fabsf(d.y - .25f)*2.2f, 0, 1); float w = a + s1*1.5f + s2*.8f; *c = v(w*1.0f, w*.95f, w*.87f); return w; }
static V shade(const S *s, const int *la, int na, const float *mt, V E, V d, float t, int id, const float *bg) {
    V x = add(E, mul(d, t)); float e = .0008f*(1 + t*.25f); V n;
    if (id < 0) n = v(0, 1, 0); else { V a = v(1,-1,-1), b = v(-1,-1,1), c = v(-1,1,-1), f = v(1,1,1); const float *p = s->p + id*PN; n = nrm(add(add(mul(a, sd(p, add(x, mul(a, e)))), mul(b, sd(p, add(x, mul(b, e))))), add(mul(c, sd(p, add(x, mul(c, e)))), mul(f, sd(p, add(x, mul(f, e))))))); }
    const float *m = mt + (id < 0 ? 0 : (int)s->p[id*PN+1])*8;   // 色3 つや 金属 光る ...
    V L = nrm(v(-.42f, .78f, .52f)); V o = add(x, mul(n, .004f)); float nl = cl(dot(n, L), 0, 1), sh = nl > 0 ? shadow(s, o, L, 11, 5) : 0; float ao = 0, w = 1; for (int i = 1; i <= 5; i++) { float h = .03f*i*i*.45f + .012f; ao += w*(h - fminf(h, mapl(s, la, na, add(x, mul(n, h)), 0))); w *= .62f; } ao = cl(1 - ao*3.0f, .12f, 1);
    V R = sub(d, mul(n, 2*dot(d, n))), ec; env(R, &ec); V H = nrm(sub(L, d)); float nh = cl(dot(n, H), 0, 1), fr = powf(cl(1 + dot(n, d), 0, 1), 5); float g = m[3]; float sp = powf(nh, 8 + g*g*260)*(.04f + g*.9f)*sh;
    V am; env(n, &am); am = v(.34f + .30f*n.y, .32f + .28f*n.y, .31f + .25f*n.y); V C = P3(m), out; float met = m[4]; V df = v(1.55f*nl*sh + am.x*ao, 1.47f*nl*sh + am.y*ao, 1.34f*nl*sh + am.z*ao);
    float kd = 1 - met*.82f, ks = met*.85f + (1-met)*(.05f + .5f*fr)*g; float oc = ao*(.35f + .65f*sh*0 + .65f*ao);
    out = v(C.x*df.x*kd + ec.x*ks*oc*(met > .5f ? C.x : 1) + sp*(met > .5f ? C.x*1.6f : 1) + C.x*m[5], C.y*df.y*kd + ec.y*ks*oc*(met > .5f ? C.y : 1) + sp*(met > .5f ? C.y*1.6f : 1) + C.y*m[5], C.z*df.z*kd + ec.z*ks*oc*(met > .5f ? C.z : 1) + sp*(met > .5f ? C.z*1.6f : 1) + C.z*m[5]);
    float f = id < 0 ? cl((sqrtf(x.x*x.x + (x.z+.6f)*(x.z+.6f)) - 1.6f)/4.2f, 0, 1) : 0; if (t > FG0) f = fmaxf(f, cl((t - FG0)/(FG1 - FG0), 0, 1)); f = f*f*(3-2*f); out = v(out.x*(1-f) + bg[0]*f, out.y*(1-f) + bg[1]*f, out.z*(1-f) + bg[2]*f); return out;
}
static V bgc(V d, const float *bg) { float k = cl(1 - fabsf(d.y)*.9f, .55f, 1); return v(bg[0]*k, bg[1]*k, bg[2]*k); }
static V ray(const S *s, const int *lp, int np, const int *la, int na, const float *mt, V E, V d, const float *bg, float *T, int *I) {
    float t = 0, mx = FLOOR ? 14 : fminf(FG1, 60); int id = -2; if (FLOOR && d.y < -1e-4f) mx = fminf(mx, -E.y/d.y + .01f);
    for (int i = 0; i < 160; i++) { int k; float h = mapl(s, lp, np, add(E, mul(d, t)), &k); if (h < .0004f*(1 + t*.5f)) { id = k; break; } t += h; if (t > mx) break; }
    if (FLOOR && id == -2 && d.y < -1e-4f && t >= mx - .02f && mx < 13.9f) { id = -1; t = -E.y/d.y; }
    if (id == -2) { *T = 1e9f; *I = -2; return bgc(d, bg); } *T = t; *I = id; return shade(s, la, na, mt, E, d, t, id, bg);
}
void render(float *col, float *dep, int W, int H, const float *prims, int n, const int *g0, int ng, const float *mt, const float *cam, const float *bg) {
    S s = {prims, n, ng, (int*)g0, malloc(ng*sizeof(V)), malloc(ng*4), malloc(n*sizeof(V)), malloc(n*4)}; bounds(&s); V E = P3(cam), X = P3(cam+3), Y = P3(cam+6), F = P3(cam+9); float f = cam[12]; int *idb = malloc((long)W*H*4);
    #define DIR(px, py) nrm(add(add(mul(X, ((px) - W*.5f)/f), mul(Y, (H*.5f - (py))/f)), F))
    sgrid(&s, nrm(v(-.42f, .78f, .52f))); enum { TS = 12 }; int tw = (W+TS-1)/TS, th = (H+TS-1)/TS; int *LS = malloc(4L*tw*th*(n+1)*2), *NP = malloc(4L*tw*th), *NA = malloc(4L*tw*th); V *sa = malloc(n*sizeof(V)), *sb = malloc(n*sizeof(V)); float *sr = malloc(n*4); for (int i = 0; i < n; i++) seg(s.p + i*PN, sa+i, sb+i, sr+i);
    for (int ty = 0; ty < th; ty++) for (int tx = 0; tx < tw; tx++) { long k = (long)ty*tw+tx; int *lp = LS + k*(n+1)*2, *la = lp + n+1, np = 0, na = 0; V d = DIR(tx*TS+TS*.5f, ty*TS+TS*.5f); float hw = TS*.78f/f;
        for (int i = 0; i < n; i++) { V u = sub(sb[i], sa[i]), w = sub(sa[i], E); float a = dot(u, u), b = dot(u, d), dd = dot(u, w), e = dot(d, w), D = a - b*b, sc = D > 1e-7f ? cl((b*e - dd)/D, 0, 1) : 0; float tc = e + b*sc; if (tc < 0) tc = 0; V q = sub(add(w, mul(u, sc)), mul(d, tc)); float ds = len(q); if (ds < sr[i] + hw*(tc + 1) + .004f) lp[np++] = i; if (ds < sr[i] + hw*(tc + 1) + .30f) la[na++] = i; } NP[k] = np; NA[k] = na; }
    #define TL(x, y) long k_ = (long)((y)/TS)*tw + (x)/TS; const int *lp = LS + k_*(n+1)*2, *la = lp + n+1; int np = NP[k_], na = NA[k_];
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { TL(x, y) long o = (long)y*W + x; V c = ray(&s, lp, np, la, na, mt, E, DIR(x+.5f, y+.5f), bg, dep + o, idb + o); col[o*3] = c.x; col[o*3+1] = c.y; col[o*3+2] = c.z; }
    float *c2 = malloc((long)W*H*12); memcpy(c2, col, (long)W*H*12);
    for (int y = 1; y < H-1; y++) for (int x = 1; x < W-1; x++) { long o = (long)y*W + x; int e = 0; for (int k = 0; k < 4 && !e; k++) { long q = o + (k == 0 ? 1 : k == 1 ? -1 : k == 2 ? W : -W); if (idb[q] != idb[o]) e = 1; else { float a = 0; for (int j = 0; j < 3; j++) a += fabsf(c2[q*3+j] - c2[o*3+j]); if (a > .10f) e = 1; } }
        if (!e) continue; TL(x, y) static const float ox[8] = {.06f,.31f,.56f,.81f,.19f,.44f,.69f,.94f}, oy[8] = {.44f,.94f,.19f,.69f,.06f,.56f,.81f,.31f}; V a = v(0,0,0); for (int k = 0; k < 8; k++) { float T; int I; V c = ray(&s, lp, np, la, na, mt, E, DIR(x+ox[k], y+oy[k]), bg, &T, &I); a = add(a, v(cl(c.x,0,1.6f), cl(c.y,0,1.6f), cl(c.z,0,1.6f))); } col[o*3] = a.x/8; col[o*3+1] = a.y/8; col[o*3+2] = a.z/8; }
    free(LS); free(NP); free(NA); free(sa); free(sb); free(sr); free(GS); free(GI);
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
