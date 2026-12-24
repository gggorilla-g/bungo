// gearcanon.c — 歯車の盤面を高さの地図から立体に描く（かたむけたカメラ・影・まわりこみの暗さ・磨いた真鍮の筋の反射）
#include <math.h>
#include <stdint.h>
#include <string.h>
#define S 2                       /* 地図は1単位=2画素 */
typedef struct { float cx, cy, r, ang, sn; int n; const float *h; const float *col; } G;   // h: (2R*S)^2, col: 同じ大きさ×4（rgb, 金属度）
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
void compose(float *H, float *C, int W, int Ht, const float *bg, const float *g, int ng, const float **hm, const float **cm, const int *sz) {
    memset(H, 0, sizeof(float) * W * Ht); memcpy(C, bg, sizeof(float) * 5 * W * Ht);
    for (int k = 0; k < ng; k++) {
        float cx = g[k*4] * S, cy = g[k*4+1] * S, a = g[k*4+2]; int n = sz[k]; float R = n / 2.f, c = cosf(a), s = sinf(a); int x0 = cl(cx - R, 0, W-1), x1 = cl(cx + R, 0, W-1), y0 = cl(cy - R, 0, Ht-1), y1 = cl(cy + R, 0, Ht-1);
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            float dx = x - cx, dy = y - cy; if (dx*dx + dy*dy > (R-2)*(R-2)) continue; float u = c*dx + s*dy + R - .5f, v = -s*dx + c*dy + R - .5f; int i = (int)u, j = (int)v; if (i < 0 || j < 0 || i >= n-1 || j >= n-1) continue; float p = u - i, q = v - j; const float *h = hm[k] + j*n + i; float z = (h[0]*(1-p) + h[1]*p)*(1-q) + (h[n]*(1-p) + h[n+1]*p)*q; long o = (long)y*W + x;
            if (z > H[o]) { H[o] = z; const float *t = cm[k] + (j*n + i)*4; float *w = C + o*5; for (int e = 0; e < 4; e++) w[e] = (t[e]*(1-p) + t[e+4]*p)*(1-q) + (t[e+n*4]*(1-p) + t[e+n*4+4]*p)*q; w[4] = k + 1; }
        }
    }
}
static inline float hs(const float *H, int W, int Ht, float x, float y) { x *= S; y *= S; int i = (int)x, j = (int)y; if (i < 0 || j < 0 || i >= W-1 || j >= Ht-1) return 0; float p = x - i, q = y - j; const float *h = H + (long)j*W + i; return (h[0]*(1-p) + h[1]*p)*(1-q) + (h[W]*(1-p) + h[W+1]*p)*q; }
// ball: x,y,z,r,明るさ,ρ,回る向き,今の角度（8個ずつ）  tr=残光の濃さ
static int BSH = 0; void set_bsh(int v) { BSH = v; }   // 1＝玉の影を盤に落とす（はねる玉用）
void render(uint8_t *out, int ow, int oh, int ss, const float *H, const float *C, const float *AO, int W, int Ht, const float *g, const float *b, int ng, float tilt, float D, float yc, float vc, float tr, int r0, int r1) {
    float st = sinf(tilt), ct = cosf(tilt); float E[3] = {ow/2.f, yc + D*st, D*ct}, L[3] = {-.46f, -.50f, .735f}; const float ZM = 74;
    for (int py = r0; py < r1; py++) for (int px = 0; px < ow; px++) {
        float acc[3] = {0,0,0};
        for (int sy = 0; sy < ss; sy++) for (int sx = 0; sx < ss; sx++) {
            float u = px + (sx + .5f)/ss - ow/2.f, v = py + (sy + .5f)/ss - vc; float d[3] = {u, v*ct - D*st, -v*st - D*ct}; float t0 = (ZM - E[2])/d[2], t1 = -E[2]/d[2]; float col[3]; int hit = 0; float tb = 1e9; int ib = -1;
            for (int k = 0; k < ng; k++) { const float *q = b + k*8; float o[3] = {E[0]-q[0], E[1]-q[1], E[2]-q[2]}; float a = d[0]*d[0]+d[1]*d[1]+d[2]*d[2], bb = o[0]*d[0]+o[1]*d[1]+o[2]*d[2], c = o[0]*o[0]+o[1]*o[1]+o[2]*o[2]-q[3]*q[3], di = bb*bb - a*c; if (di > 0) { float t = (-bb - sqrtf(di))/a; if (t < tb) { tb = t; ib = k; } } }
            float dz = (E[1] + d[1]*t1) - (E[1] + d[1]*t0); float th1 = (44 - E[2])/d[2]; int N = 26; float pt = th1, t = th1; float ph = 0;
            for (int i = 0; i <= N; i++) { t = th1 + (t1 - th1)*i/N; float z = E[2] + d[2]*t, h = hs(H, W, Ht, E[0]+d[0]*t, E[1]+d[1]*t); if (z <= h + .01f) { float a = pt, c = t; for (int e = 0; e < 6; e++) { float m = (a+c)/2, zz = E[2]+d[2]*m; if (zz <= hs(H, W, Ht, E[0]+d[0]*m, E[1]+d[1]*m)) c = m; else a = m; } t = c; break; } pt = t; } (void)dz; (void)ph; (void)hit;
            if (ib >= 0 && tb < t) { const float *q = b + ib*8; float n[3]; for (int e = 0; e < 3; e++) n[e] = (E[e] + d[e]*tb - q[e])/q[3]; float nz = cl(n[1]*st + n[2]*ct, 0, 1), nl = cl(n[0]*L[0]+n[1]*L[1]+n[2]*L[2], 0, 1); float w = .62f + .50f*nz*nz + .10f*nl; float I = q[4]; float sp = powf(nl, 60)*.55f; col[0] = 1.02f*w*I + sp; col[1] = (.62f + .30f*nz*nz)*w*I + sp*.95f; col[2] = (.16f + .50f*nz*nz*nz)*w*I + sp*.8f; }
            else {
                float x = E[0]+d[0]*t, y = E[1]+d[1]*t, z = E[2]+d[2]*t; int ix = cl(x*S, 2, W-3), iy = cl(y*S, 2, Ht-3); long o = (long)iy*W + ix; const float *c = C + o*5; float hh = hs(H, W, Ht, x, y); if (hh < 3 && z > 3) z = z; float gx = (hs(H,W,Ht,x+.7f,y) - hs(H,W,Ht,x-.7f,y))/1.4f, gy = (hs(H,W,Ht,x,y+.7f) - hs(H,W,Ht,x,y-.7f))/1.4f; float l = 1/sqrtf(1 + gx*gx + gy*gy), n[3] = {-gx*l, -gy*l, l};
                float nl = cl(n[0]*L[0]+n[1]*L[1]+n[2]*L[2], 0, 1); float sh = 1; if (nl > 0) for (int i = 1; i <= 14; i++) { float s = 2.f + i*i*.36f; float zz = z + 1.2f + L[2]*s; if (zz > 44) break; float dd = hs(H,W,Ht,x+L[0]*s,y+L[1]*s) - zz; if (dd > 0) sh = fminf(sh, cl(1 - dd/(1.f + s*.10f), 0, 1)); if (sh < .02f) break; }
                if (BSH) for (int k = 0; k < ng; k++) { const float *q = b + k*8; float ox = q[0]-x, oy = q[1]-y, oz = q[2]-z, a = ox*L[0]+oy*L[1]+oz*L[2]; if (a > 0) { float d2 = ox*ox+oy*oy+oz*oz-a*a, w = 2.f + a*.05f; float v = cl((sqrtf(fmaxf(d2,0)) - q[3] + w)/(2*w), 0, 1); sh *= .12f + .88f*v; } }
                float ao = AO[((long)(iy/8))*(W/8) + ix/8]; float ac = cl(1 - cl(ao - z, 0, 34)*.024f, .28f, 1); float met = c[3]; int id = (int)(c[4] + .5f); float V[3]; float dl = 1/sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]); for (int e = 0; e < 3; e++) V[e] = -d[e]*dl; float h[3] = {L[0]+V[0], L[1]+V[1], L[2]+V[2]}; float hl = 1/sqrtf(h[0]*h[0]+h[1]*h[1]+h[2]*h[2]); for (int e = 0; e < 3; e++) h[e] *= hl; float nh = cl(n[0]*h[0]+n[1]*h[1]+n[2]*h[2], 0, 1);
                float spec = powf(nh, 34)*.10f*(1-met); float dif = .92f*nl*sh + .26f*ac*(.6f + .4f*n[2]);
                if (met > .05f && id > 0) { const float *q = g + (id-1)*4; float rx = x - q[0], ry = y - q[1], rl = 1/sqrtf(rx*rx+ry*ry+1); float tx = -ry*rl, ty = rx*rl; float ht = (h[0]*tx + h[1]*ty)/.10f, hn = (1 - nh)/.10f; float l2x = .55f, l2y = -.25f; float ht2 = (l2x*tx + l2y*ty)/.30f; spec += met*(1.05f*expf(-ht*ht)*expf(-hn)*(.25f + .75f*sh) + .22f*expf(-ht2*ht2)*n[2]*ac + .10f*ac); dif *= 1 - .45f*met; }
                float em[3] = {0,0,0}; for (int k = 0; k < ng; k++) { const float *q = b + k*8; float lx = q[0]-x, ly = q[1]-y, lz = q[2]+6-z, d2 = lx*lx+ly*ly+lz*lz; if (d2 < 32000) { float w = q[4]*q[3]*q[3]*.80f/(d2 + 300)*cl((n[0]*lx+n[1]*ly+n[2]*lz)/sqrtf(d2) + .15f, 0, 1)*(1 - d2/32000); em[0] += w; em[1] += w*.66f; em[2] += w*.28f; } }
                for (int e = 0; e < 3; e++) { static const float lc[3] = {1.0f, .95f, .86f}; col[e] = c[e]*(dif*lc[e]*ac + em[e]*1.5f) + spec*(met > .05f ? c[e]*1.5f + .08f : .8f)*lc[e] + em[e]*met*c[e]*.5f; }
                if (id > 0 && z > 20) { const float *q = g + (id-1)*4, *w = b + (id-1)*8; float rx = x-q[0], ry = y-q[1], rr = sqrtf(rx*rx+ry*ry), dd = rr - w[5]; if (fabsf(dd) < 12) { float lag = (w[7] - atan2f(ry, rx))*w[6]; lag = fmodf(lag, 6.2831853f); if (lag < 0) lag += 6.2831853f; float I = tr*expf(-lag/1.15f)*(expf(-dd*dd/9.f)*.95f + expf(-dd*dd/60.f)*.18f); col[0] += I; col[1] += I*.66f; col[2] += I*.24f; } }
            }
            for (int e = 0; e < 3; e++) acc[e] += cl(col[e], 0, 1.6f);
        }
        for (int e = 0; e < 3; e++) { float v = acc[e]/(ss*ss); v = v/(1 + .28f*v)*1.17f; out[((long)py*ow + px)*3 + e] = (uint8_t)(cl(powf(cl(v,0,1), .92f), 0, 1)*255 + .5f); }
    }
}
