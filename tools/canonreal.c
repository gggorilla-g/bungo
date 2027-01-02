// canonreal.c — 段々の木琴と玉の描画（canonreal.py から使う）。動かない木は最初に1回だけ念入りに光を計算し、玉・ひも・影はコマごとに重ねる
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct {float x,y,z;} V;
static inline V v3(float x,float y,float z){V a={x,y,z};return a;}
static inline V add(V a,V b){return v3(a.x+b.x,a.y+b.y,a.z+b.z);} static inline V sub(V a,V b){return v3(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V mul(V a,float s){return v3(a.x*s,a.y*s,a.z*s);} static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V nrm(V a){return mul(a,1/sqrtf(dot(a,a)+1e-20f));} static inline float cl(float x,float a,float b){return x<a?a:x>b?b:x;}
static inline V crs(V a,V b){return v3(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static int NL; static const int *LS; static const float *B; // 列ごとの始まりの番号、箱: x0 x1 ytop z0 z1 r g b（z の小さい順）
static float SLP, OFF, FL, CX, CY; static V C0, FW, RT, UP, KL; static int W,H; static float KA;
static inline float rnd(unsigned *s){*s^=*s<<13;*s^=*s>>17;*s^=*s<<5;return (*s&0xffffff)/16777216.f;}
void setup(int nl,const int*ls,const float*b,const float*p){NL=nl;LS=ls;B=b;SLP=p[0];OFF=p[1];FL=p[2];CX=p[3];CY=p[4];C0=v3(p[5],p[6],p[7]);FW=v3(p[8],p[9],p[10]);RT=v3(p[11],p[12],p[13]);UP=v3(p[14],p[15],p[16]);W=(int)p[17];H=(int)p[18];KL=nrm(v3(p[19],p[20],p[21]));KA=p[22];}
static int SILVER=0;void silver(int v){SILVER=v;}
// 光線と木。返り値：箱の番号（なければ -1）。面は *fc（0=x 1=y 2=z）
static int hit(V o,V d,float tmin,float tmax,float*to,int*fc){
  // 坂より上の何もない所をとばす：y + SLP*z < OFF になる範囲だけ
  float a=o.y+SLP*o.z-OFF,b=d.y+SLP*d.z; if(a>0){if(b>=-1e-9f)return -1;float t=-a/b;if(t>tmin)tmin=t;}
  int best=-1;float bt=tmax;
  for(int l=0;l<NL;l++){ const float*b0=B+8*LS[l]; float t0=tmin,t1=bt; float x0=b0[0],x1=b0[1];
    if(fabsf(d.x)<1e-9f){if(o.x<x0||o.x>x1)continue;} else {float ta=(x0-o.x)/d.x,tb=(x1-o.x)/d.x;if(ta>tb){float q=ta;ta=tb;tb=q;}if(ta>t0)t0=ta;if(tb<t1)t1=tb;if(t0>t1)continue;}
    int n=LS[l+1]-LS[l]; float zs=o.z+d.z*t0; int lo=0,hi=n-1; while(lo<hi){int m=(lo+hi)/2; if(b0[8*m+4]<zs)lo=m+1;else hi=m;} int i=lo; if(d.z<0){ if(b0[8*lo+3]>zs&&lo>0)i=lo-1; if(zs>b0[8*(n-1)+4])i=n-1;}
    for(;i>=0&&i<n;i+=d.z>=0?1:-1){const float*q=b0+8*i; float s0=t0,s1=t1,ta,tb;int f=-1;
      if(fabsf(d.z)>1e-9f){ta=(q[3]-o.z)/d.z;tb=(q[4]-o.z)/d.z;if(ta>tb){float w=ta;ta=tb;tb=w;} if(ta>s1)break; if(ta>s0){s0=ta;f=2;} if(tb<s1)s1=tb;} else if(o.z<q[3]||o.z>q[4])continue;
      if(d.y<-1e-9f){ta=(q[2]-o.y)/d.y;if(ta>s0){s0=ta;f=1;}} else if(d.y>1e-9f){tb=(q[2]-o.y)/d.y;if(tb<s1)s1=tb;} else if(o.y>q[2])continue;
      if(s0<=s1){ if(f<0){f=0;} bt=s0;best=LS[l]+i;*fc=f;break;} } }
  *to=bt;return best;}
static inline float h3(int x,int y,int z){unsigned n=(unsigned)(x*374761393+y*668265263+z*2147483647u*3u+z*1274126177);n=(n^(n>>13))*1274126177u;n^=n>>16;return (n&0xffff)/65535.f;}
static float ns(float x,float y,float z){int i=floorf(x),j=floorf(y),k=floorf(z);x-=i;y-=j;z-=k;x=x*x*(3-2*x);y=y*y*(3-2*y);z=z*z*(3-2*z);
#define L(a,b,t) ((a)+((b)-(a))*(t))
 return L(L(L(h3(i,j,k),h3(i+1,j,k),x),L(h3(i,j+1,k),h3(i+1,j+1,k),x),y),L(L(h3(i,j,k+1),h3(i+1,j,k+1),x),L(h3(i,j+1,k+1),h3(i+1,j+1,k+1),x),y),z);}
// 木目：中を通る年輪（立体）なので、上の面・手前の面・横の面で模様がつながる
static const int*IDM=0;void idm(const int*p){IDM=p;} // 板の通し番号のかわりに使う番号（区切って書き出しても木目が変わらないように）
static V wood(const float*q,int id,V p,float*gl){ float s=id*7.31f,ly=p.y-q[2]; V c=v3(q[5]*.92f,q[6]*.84f,q[7]*.80f); float sx=p.x+s*3;
  float cy=ly+2.2f+1.6f*h3(id,1,1),cz=p.z-q[3]-1.2f*h3(id,2,2)+.25f*ns(sx*.35f,s,2); float w=.35f*ns(sx*.5f,ly*1.5f,p.z*1.5f+s); float r=sqrtf(cy*cy+cz*cz)*5.2f+w*3.f; float fr=r-floorf(r); float ring=powf(fr,2.2f)*(1-cl((fr-.93f)/.07f,0,1));
  float fib=ns(sx*1.3f,ly*55,p.z*55)-.5f, fib2=ns(sx*4.f,ly*120,p.z*120)-.5f, big=ns(sx*.8f,ly*2,p.z*2+s)-.5f; float pore=ns(sx*2.6f,ly*90+9,p.z*90); pore=cl((pore-.80f)*7,0,1);
  float k=1.06f-.24f*ring+.16f*fib+.10f*fib2+.16f*big-.22f*pore; k*=.94f+.12f*h3(id,5,5); *gl=1-.5f*pore-.2f*ring; return v3(c.x*k,c.y*powf(k,1.12f),c.z*powf(k,1.28f)); }
static V env(V d){ float u=cl(d.y*.5f+.5f,0,1); V c=v3(.030f+.10f*u*u,.024f+.085f*u*u,.020f+.07f*u*u); // 暗い部屋
  float kk=dot(d,KL); V sx=nrm(crs(KL,v3(0,1,0))),sy=crs(sx,KL); float a=dot(d,sx)/fmaxf(kk,.01f),b=dot(d,sy)/fmaxf(kk,.01f); if(kk>0){float m=cl((.34f-fabsf(a))*14,0,1)*cl((.26f-fabsf(b))*14,0,1); c=add(c,mul(v3(1.f,.93f,.82f),m*6.5f));}
  V r2=nrm(v3(.85f,.35f,.25f)); float e=dot(d,r2); c=add(c,mul(v3(.55f,.62f,.75f),.45f*cl((e-.90f)*12,0,1))); return c; }
// 銀の玉だけに映す、撮影台の明かり：上に大きな白い幕、ふちは灰色、正面（カメラ側）は少し暗い
static V envs(V d){float u=cl(d.y,0,1);float a=cl((u-.10f)/.55f,0,1);a=a*a*(3-2*a);float g=.16f+.78f*a;float cam=-dot(d,FW);g*=1-.50f*cl((cam-.80f)*7,0,1);V c=v3(g*1.0f,g*.985f,g*.96f);
 float kk=dot(d,KL);V sx=nrm(crs(KL,v3(0,1,0))),sy=crs(sx,KL);if(kk>0){float p=dot(d,sx)/kk,q=dot(d,sy)/kk;float m=cl((.42f-fabsf(p))*9,0,1)*cl((.32f-fabsf(q))*9,0,1);c=add(c,mul(v3(1.f,.97f,.92f),m*4.5f));}return c;}
static V cosd(V n,unsigned*s){float a=6.2831853f*rnd(s),r=rnd(s),q=sqrtf(r);V t=fabsf(n.y)<.9f?v3(0,1,0):v3(1,0,0);t=nrm(crs(t,n));V b=crs(n,t);return nrm(add(add(mul(t,q*cosf(a)),mul(b,q*sinf(a))),mul(n,sqrtf(1-r))));}
static V keyd(unsigned*s){V sx=nrm(crs(KL,v3(0,1,0))),sy=crs(sx,KL);return nrm(add(KL,add(mul(sx,KA*1.25f*(2*rnd(s)-1)),mul(sy,KA*(2*rnd(s)-1)))));}
// 1つの光線が木に当たった点の色。K=明かり、A=まわりの光、AL=材の色
static void shade(int b,int f,V P,V d,unsigned*s,V*K,V*A,V*AL,V*mo){const float*q=B+8*b;V n=f==0?v3(d.x>0?-1:1,0,0):f==1?v3(0,1,0):v3(0,0,d.z>0?-1:1);
   float bv=fminf(.055f,(q[4]-q[3])*.16f); V m=n; float ex=P.x<(q[0]+q[1])/2?q[0]-P.x+bv:P.x-q[1]+bv; float ez=P.z<(q[3]+q[4])/2?q[3]-P.z+bv:P.z-q[4]+bv; float ey=P.y-q[2]+bv; // 面取り
   if(f!=0&&ex>0)m.x+=(P.x<(q[0]+q[1])/2?-1:1)*ex/bv*.9f; if(f!=2&&ez>0)m.z+=(P.z<(q[3]+q[4])/2?-1:1)*ez/bv*.9f; if(f!=1&&ey>0)m.y+=ey/bv*.9f; m=nrm(m); *mo=m; if(!K)return;
   float g;V a=wood(q,IDM?IDM[b]:b,P,&g); float fo; {float fz=P.y+SLP*P.z; fo=cl(1+(fz-OFF+3.2f)*.16f,0.f,1);} V O=add(P,mul(n,2e-3f));
   V l=keyd(s);float c=dot(m,l);float tt;int ff;float vis=c>0&&dot(n,l)>-.2f&&hit(O,l,0,60,&tt,&ff)<0?1:0; V kc=v3(1.f,.90f,.76f); V dif=mul(v3(a.x*kc.x,a.y*kc.y,a.z*kc.z),2.05f*fmaxf(c,0)*vis);
   V h=nrm(sub(l,d));float sp=powf(fmaxf(dot(m,h),0),46)*.16f*g*vis*(c>0); dif=add(dif,mul(kc,sp)); // うすいニス
   V r=sub(d,mul(m,2*dot(d,m))); float F=.035f+.5f*powf(1-fmaxf(-dot(d,m),0),5);
   V w=cosd(m,s); V am; int hb=hit(O,w,0,40,&tt,&ff); if(hb<0){V e=env(w);float kk=dot(w,KL);if(kk>.9f)e=v3(.12f,.10f,.085f);am=mul(e,2.6f);}else{const float*z=B+8*hb;float ff2=ff==1?.30f:.10f;am=mul(v3(z[5],z[6]*.92f,z[7]*.8f),ff2*(tt<.3f?.5f:1));}
   V sA=v3(a.x*am.x,a.y*am.y,a.z*am.z); if(hit(O,r,0,30,&tt,&ff)<0){V e=env(r);if(dot(r,KL)>.9f)e=v3(.1f,.09f,.08f);sA=add(sA,mul(e,F*g));}
   *K=mul(dif,fo);*A=mul(sA,fo);*AL=mul(a,fo);}
static inline V ray(float u,float v){return nrm(add(FW,add(mul(RT,(u-CX)/FL),mul(UP,-(v-CY)/FL))));}
static inline void put(float*p,int i,V a){p[3*i]=a.x;p[3*i+1]=a.y;p[3*i+2]=a.z;} static inline V get(const float*p,int i){return v3(p[3*i],p[3*i+1],p[3*i+2]);}
// 動かない木。key・amb（RGB）と、点の位置・向き・番号・材の色を返す
void still(int spp,float*key,float*amb,float*pos,float*nor,int*ids,float*alb){
 #pragma omp parallel for schedule(dynamic,8)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){int i=y*W+x;unsigned s=(i*2654435761u)^0x9e3779b9u;if(!s)s=1;for(int k=0;k<4;k++)rnd(&s);V K=v3(0,0,0),A=K,AL=K;ids[i]=-1;
  for(int p=-1;p<spp;p++){float u=p<0?.5f:rnd(&s),v=p<0?.5f:rnd(&s);V d=ray(x+u,y+v);float t;int f;int b=hit(C0,d,0,1e6f,&t,&f);if(b<0)continue;V P=add(C0,mul(d,t)),m,k1,a1,l1;
   if(p<0){shade(b,f,P,d,&s,0,0,0,&m);ids[i]=b;put(pos,i,P);put(nor,i,m);continue;} shade(b,f,P,d,&s,&k1,&a1,&l1,&m);K=add(K,k1);A=add(A,a1);AL=add(AL,l1);}
  float q=1.f/spp;put(key,i,mul(K,q));put(amb,i,mul(A,q));put(alb,i,mul(AL,q));}}
// 板が上下したコマ：動いた板のまわりだけ描き直す。板の光は止まっているときの計算を板ごとずらして使い、新しく見えた所だけその場で計算する
// b1：動いたあとの箱、dy：板ごとの上下。*0 は止まっているときの絵、うしろの並びは書きこみ先（先に *0 を写しておく）
int move(const float*b1,const float*dy,const float*key0,const float*amb0,const float*alb0,const int*ids0,float*key,float*amb,float*pos,float*nor,int*ids,float*alb,unsigned char*mk){
 const float*keep=B;memset(mk,0,W*H);int cnt=0;
 for(int l=0;l<NL;l++)for(int b=LS[l];b<LS[l+1];b++){if(fabsf(dy[b])<.002f)continue;const float*q=keep+8*b;float X0=1e9,X1=-1e9,Y0=1e9,Y1=-1e9;float lo=b==LS[l+1]-1?6:b+1<LS[l+1]?fmaxf(.3f,q[2]-keep[8*(b+1)+2]+.9f):2;
  for(int k=0;k<8;k++){V P=sub(v3(k&1?q[1]:q[0],k&2?q[2]+fmaxf(0,dy[b]):q[2]-lo,k&4?q[4]:q[3]),C0);float w=dot(P,FW),sx=CX+FL*dot(P,RT)/w,sy=CY-FL*dot(P,UP)/w;X0=fminf(X0,sx);X1=fmaxf(X1,sx);Y0=fminf(Y0,sy);Y1=fmaxf(Y1,sy);}
  int x0=cl(X0-2,0,W-1),x1=cl(X1+2,0,W-1),y0=cl(Y0-2,0,H-1),y1=cl(Y1+2,0,H-1);for(int y=y0;y<=y1;y++)memset(mk+y*W+x0,1,x1-x0+1);}
 B=b1; static const float jx[4]={.375f,.875f,.125f,.625f},jy[4]={.125f,.375f,.625f,.875f};
 for(int i=0;i<W*H;i++){if(!mk[i])continue;int x=i%W,y=i/W;unsigned s=(i*2654435761u)^0x1234567u;if(!s)s=1;rnd(&s);rnd(&s);V K=v3(0,0,0),A=K,AL=K;
  {V d=ray(x+.5f,y+.5f);float t;int f;int b=hit(C0,d,0,1e6f,&t,&f);ids[i]=b;if(b>=0){V P=add(C0,mul(d,t)),m;shade(b,f,P,d,&s,0,0,0,&m);put(pos,i,P);put(nor,i,m);}}
  for(int p=0;p<4;p++){V d=ray(x+jx[p],y+jy[p]);float t;int f;int b=hit(C0,d,0,1e6f,&t,&f);if(b<0)continue;V P=add(C0,mul(d,t));V Q=P;Q.y-=dy[b];Q=sub(Q,C0);float w=dot(Q,FW),sx=CX+FL*dot(Q,RT)/w-.5f,sy=CY-FL*dot(Q,UP)/w-.5f;int ix=floorf(sx),iy=floorf(sy);float fx=sx-ix,fy=sy-iy,W_=0;V k=v3(0,0,0),a=k,l=k;
   for(int e=0;e<4;e++){int xx=ix+(e&1),yy=iy+(e>>1);if(xx<0||yy<0||xx>=W||yy>=H)continue;int j=yy*W+xx;if(ids0[j]!=b)continue;float ww=(e&1?fx:1-fx)*(e>>1?fy:1-fy);W_+=ww;k=add(k,mul(get(key0,j),ww));a=add(a,mul(get(amb0,j),ww));l=add(l,mul(get(alb0,j),ww));}
   if(W_>.15f){float q=1/W_;K=add(K,mul(k,q));A=add(A,mul(a,q));AL=add(AL,mul(l,q));}
   else{cnt++;V m,k1,a1,l1,ks=v3(0,0,0),as=ks,ls=ks;for(int e=0;e<5;e++){shade(b,f,P,d,&s,&k1,&a1,&l1,&m);ks=add(ks,k1);as=add(as,a1);ls=add(ls,l1);}K=add(K,mul(ks,.2f));A=add(A,mul(as,.2f));AL=add(AL,mul(ls,.2f));}}
  put(key,i,mul(K,.25f));put(amb,i,mul(A,.25f));put(alb,i,mul(AL,.25f));}
 return cnt;}
void rest(void*keep){B=keep;}
// 1コマ。玉：x y z r R G B 透明度、ひも：玉の番号2つ、lit：板ごとの光（RGB）
void frame(const float*key,const float*amb,const float*pos,const float*nor,const int*ids,const float*alb,const float*bg,int nb,const float*bl,int ns_,const int*sg,const float*lit,float sr,float*out){
 V ax=nrm(crs(KL,v3(0,1,0)));(void)ax;
 for(int i=0;i<W*H;i++){ if(ids[i]<0){out[3*i]=amb[3*i]+key[3*i]+bg[3*i];out[3*i+1]=amb[3*i+1]+key[3*i+1]+bg[3*i+1];out[3*i+2]=amb[3*i+2]+key[3*i+2]+bg[3*i+2];continue;}
  V P=v3(pos[3*i],pos[3*i+1],pos[3*i+2]),N=v3(nor[3*i],nor[3*i+1],nor[3*i+2]);float ks=1,ao=1;V bn=v3(0,0,0);
  for(int b=0;b<nb;b++){const float*q=bl+8*b;V v=v3(q[0]-P.x,q[1]-P.y,q[2]-P.z);float R=q[3];float tc=dot(v,KL);float dd=dot(v,v); if(dd>200)continue;
   if(tc>-R){float w=fmaxf(tc,0)*KA*1.05f+.02f;float d=sqrtf(fmaxf(dd-tc*tc,0));if(d<R+w){float mx=fminf(1,(R/w)*(R/w));float s=cl((R+w-d)/(2*fminf(w,R)+1e-4f),0,1);s=s*s*(3-2*s);ks*=1-mx*s*q[7];}}
   if(dd<9){float di=sqrtf(dd);float c=dot(N,v)/di;float o=(R*R)/dd*cl(c*.8f+.2f,0,1);ao*=1-fminf(.85f,o)*q[7];float bb=(R*R)/dd*cl(c*.7f+.3f,0,1)*.20f*q[7];bn=add(bn,v3(q[4]*bb,q[5]*bb,q[6]*bb));}}
  for(int k=0;k<ns_;k++){const float*a=bl+8*sg[2*k],*c=bl+8*sg[2*k+1];V A=v3(a[0]-P.x,a[1]-P.y,a[2]-P.z),D=v3(c[0]-a[0],c[1]-a[1],c[2]-a[2]);V n=crs(D,KL);float nl=sqrtf(dot(n,n));n=mul(n,1/nl);float d=fabsf(dot(A,n)); if(d>.5f)continue; V m=crs(n,KL);float u=-dot(A,m)/dot(D,m);if(u<0||u>1)continue;float tc=dot(add(A,mul(D,u)),KL);if(tc<0||tc>9)continue;float w=tc*KA*1.05f+.01f;float s=fminf(1,sr*1.5f/w)*cl(1-d/(w+sr),0,1);ks*=1-.9f*s*fminf(a[7],c[7]);}
  const float*l=lit+3*ids[i]; for(int c=0;c<3;c++){float bb=c==0?bn.x:c==1?bn.y:bn.z;out[3*i+c]=key[3*i+c]*ks+amb[3*i+c]*ao+alb[3*i+c]*(l[c]+bb);} }
 // ひも
 for(int k=0;k<ns_;k++){const float*a=bl+8*sg[2*k],*c=bl+8*sg[2*k+1];V A=sub(v3(a[0],a[1],a[2]),C0),E=sub(v3(c[0],c[1],c[2]),C0);float wa=dot(A,FW),we=dot(E,FW),xa=CX+FL*dot(A,RT)/wa,ya=CY-FL*dot(A,UP)/wa,xe=CX+FL*dot(E,RT)/we,ye=CY-FL*dot(E,UP)/we;float al=fminf(a[7],c[7]);float dx=xe-xa,dy=ye-ya,L2=dx*dx+dy*dy,LL=sqrtf(L2);int x0=fminf(xa,xe)-4,x1=fmaxf(xa,xe)+4,y0=fminf(ya,ye)-4,y1=fmaxf(ya,ye)+4;
  for(int y=y0<0?0:y0;y<=y1&&y<H;y++)for(int x=x0<0?0:x0;x<=x1&&x<W;x++){float px=x+.5f-xa,py=y+.5f-ya;float u=cl((px*dx+py*dy)/L2,0,1);float d=(px*dy-py*dx)/LL;float iw=(1-u)/wa+u/we;float hw=FL*sr*iw;float m=cl(hw+.5f-fabsf(d),0,1)*al;if(m<=0)continue;int i=y*W+x;if(ids[i]>=0){V P=sub(v3(pos[3*i],pos[3*i+1],pos[3*i+2]),C0);if(dot(P,FW)<1/iw-.02f)continue;}
   float s=-d/hw*(dx>0?1:-1);float sh=.62f+.38f*cl(.5f-.6f*s*-1,0,1);out[3*i]=out[3*i]*(1-m)+m*1.5f*sh;out[3*i+1]=out[3*i+1]*(1-m)+m*1.32f*sh;out[3*i+2]=out[3*i+2]*(1-m)+m*1.02f*sh;}}
 // 玉（遠い順に渡す）
 for(int b=0;b<nb;b++){const float*q=bl+8*b;V C=v3(q[0],q[1],q[2]);V cc=sub(C,C0);float w=dot(cc,FW),X=CX+FL*dot(cc,RT)/w,Y=CY-FL*dot(cc,UP)/w,rr=FL*q[3]/w*1.02f;float R=q[3];
  for(int y=(int)fmaxf(0,Y-rr-2);y<=Y+rr+2&&y<H;y++)for(int x=(int)fmaxf(0,X-rr-2);x<=X+rr+2&&x<W;x++){V d=nrm(add(FW,add(mul(RT,(x+.5f-CX)/FL),mul(UP,-(y+.5f-CY)/FL))));float tb=dot(cc,d);float dd=sqrtf(fmaxf(dot(cc,cc)-tb*tb,0));float cov=cl((R-dd)*FL/w+.5f,0,1)*q[7];if(cov<=0)continue;float dq=fminf(dd,R*.999f);float t=tb-sqrtf(R*R-dq*dq);int i=y*W+x;
    if(ids[i]>=0){V P=sub(v3(pos[3*i],pos[3*i+1],pos[3*i+2]),C0);if(sqrtf(dot(P,P))<t-.01f)continue;}
    V P=add(C0,mul(d,t));V N=nrm(sub(P,C));V a=v3(q[4],q[5],q[6]);
    if(SILVER){ // 銀の玉：まわりの木・明かり・ほかの玉が映る。ほんの少しだけ曇らせる
      unsigned s=(unsigned)(x*73856093)^(unsigned)(y*19349663)|1u;rnd(&s);rnd(&s);V o=v3(0,0,0);const int NS=8;
      for(int k=0;k<NS;k++){V m=nrm(add(N,mul(v3(rnd(&s)-.5f,rnd(&s)-.5f,rnd(&s)-.5f),.045f)));V rr_=sub(d,mul(m,2*dot(d,m)));float F=.80f+.20f*powf(1-cl(-dot(d,m),0,1),5);V O=add(P,mul(N,.01f));float tt=1e6f;int ff;int hb=hit(O,rr_,0,40,&tt,&ff);V e;
        int ob=-1;float ot=hb<0?40:tt;for(int j=0;j<nb;j++){if(j==b)continue;V cc2=sub(v3(bl[8*j],bl[8*j+1],bl[8*j+2]),O);float tb2=dot(cc2,rr_);if(tb2<=0)continue;float d2=dot(cc2,cc2)-tb2*tb2,R2=bl[8*j+3];if(d2<R2*R2){float t2=tb2-sqrtf(R2*R2-d2);if(t2>0&&t2<ot){ot=t2;ob=j;}}}
        if(ob>=0){V Q=add(O,mul(rr_,ot));V n2=nrm(sub(Q,v3(bl[8*ob],bl[8*ob+1],bl[8*ob+2])));V r2=sub(rr_,mul(n2,2*dot(rr_,n2)));e=mul(add(envs(r2),v3(.05f,.035f,.022f)),.8f);}
        else if(hb<0)e=envs(rr_);
        else{V Q=add(O,mul(rr_,tt));V Qc=sub(Q,C0);float qw=dot(Qc,FW);int sx=CX+FL*dot(Qc,RT)/qw,sy=CY-FL*dot(Qc,UP)/qw;const float*z=B+8*hb;int ok=0;
          if(sx>=0&&sx<W&&sy>=0&&sy<H){int j=sy*W+sx;if(ids[j]==hb){V D=sub(v3(pos[3*j],pos[3*j+1],pos[3*j+2]),Q);if(dot(D,D)<.02f){e=v3(key[3*j]+amb[3*j],key[3*j+1]+amb[3*j+1],key[3*j+2]+amb[3*j+2]);ok=1;}}}
          if(!ok){V n2=ff==0?v3(rr_.x>0?-1:1,0,0):ff==1?v3(0,1,0):v3(0,0,rr_.z>0?-1:1);float c2=fmaxf(dot(n2,KL),0);float l2=.16f+1.5f*c2;e=v3(z[5]*.92f*l2,z[6]*.80f*l2,z[7]*.68f*l2);}
          float dx=bl[8*b]-Q.x,dy=bl[8*b+1]-Q.y,dz=bl[8*b+2]-Q.z;float dd2=dx*dx+dy*dy+dz*dz;e=mul(e,1-.75f*cl(1.9f-sqrtf(dd2)/R,0,1)); } // 玉のすぐ下は自分の影で暗い
        o=add(o,mul(v3(e.x*.97f,e.y*.965f,e.z*.95f),F));}
      o=mul(o,1.f/NS);out[3*i]=out[3*i]*(1-cov)+o.x*cov;out[3*i+1]=out[3*i+1]*(1-cov)+o.y*cov;out[3*i+2]=out[3*i+2]*(1-cov)+o.z*cov;continue;}
float tt;int ff;float vis=0;unsigned s=12345;for(int k=0;k<4;k++){if(hit(add(P,mul(N,.01f)),keyd(&s),0,20,&tt,&ff)<0)vis+=.25f;}
    float c=cl((dot(N,KL)+.18f)/1.18f,0,1);V kc=v3(1.f,.92f,.80f);V o=mul(v3(a.x*kc.x,a.y*kc.y,a.z*kc.z),2.3f*c*vis);
    float up=.5f+.5f*N.y;V am=add(mul(v3(.30f,.28f,.27f),up),mul(v3(.34f,.22f,.13f),1-up));o=add(o,v3(a.x*am.x,a.y*am.y,a.z*am.z)); 
    float tr=powf(cl(-dot(N,KL)*.6f+.45f,0,1),2)*(1-fabsf(dot(N,d)))*.55f*vis;o=add(o,mul(v3(a.x*1.1f,a.y,a.z*.9f),tr)); // 中を通った光
    V r=sub(d,mul(N,2*dot(d,N)));float F=.045f+.95f*powf(1-cl(-dot(d,N),0,1),5);V e;int hb=hit(add(P,mul(N,.01f)),r,0,30,&tt,&ff);if(hb<0)e=env(r);else{V Q=sub(add(P,mul(r,tt)),C0);float qw=dot(Q,FW);int sx=CX+FL*dot(Q,RT)/qw,sy=CY-FL*dot(Q,UP)/qw;e=v3(.12f,.08f,.05f);if(sx>=0&&sx<W&&sy>=0&&sy<H){int j=sy*W+sx;e=v3(key[3*j]+amb[3*j],key[3*j+1]+amb[3*j+1],key[3*j+2]+amb[3*j+2]);}}
    o=add(mul(o,1-F),mul(e,F)); out[3*i]=out[3*i]*(1-cov)+o.x*cov;out[3*i+1]=out[3*i+1]*(1-cov)+o.y*cov;out[3*i+2]=out[3*i+2]*(1-cov)+o.z*cov;}}
}
// ---- 流れる坂（canonflow.py）：板ごとに光を焼きつけておき、コマごとに貼る ----
static int BREL=0;void brel(int v){BREL=v;} // 1＝焼きつけのとき、カメラの横の位置を列からの差で決める
void cam(const float*p){C0=v3(p[0],p[1],p[2]);}
static inline V facep(const float*q,int f,float u,float v,float h){return f==0?v3(q[0]+u*(q[1]-q[0]),q[2],q[3]+v*(q[4]-q[3])):f==1?v3(q[0]+u*(q[1]-q[0]),q[2]-v*h,q[4]):v3(f==2?q[1]:q[0],q[2]-v*h,q[3]+u*(q[4]-q[3]));}
// fi：板×3面の (横, 縦, 置き場所)、fh：面の高さ、vz vy：坂の進み（z, y）、c0：列が z=0 にあるときのカメラ
void bake(int nb,const int*fi,const float*fh,int spp,float sl,const float*c0,float*tx){
 #pragma omp parallel for schedule(dynamic,4)
 for(int b=0;b<nb;b++)for(int f=0;f<4;f++){int w=fi[12*b+3*f],h=fi[12*b+3*f+1],o=fi[12*b+3*f+2];const float*q=B+8*b;
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){unsigned s=((o+y*w+x)*2654435761u)^0x51ed27u;if(!s)s=1;rnd(&s);rnd(&s);V K=v3(0,0,0),A=K,AL=K;
   for(int k=0;k<spp;k++){V P=facep(q,f,(x+rnd(&s))/w,(y+rnd(&s))/h,fh[4*b+f]);V C=v3(BREL?P.x+c0[0]:c0[0],c0[1]-sl*P.z,c0[2]+P.z);V d=nrm(sub(P,C)),k1,a1,l1,m;if(f==2)d.x=-.05f;if(f==3)d.x=.05f;shade(b,f==0?1:f==1?2:0,P,d,&s,&k1,&a1,&l1,&m);K=add(K,k1);A=add(A,a1);AL=add(AL,l1);}
   float g=1.f/spp;float*t=tx+9*(size_t)(o+y*w+x);t[0]=K.x*g;t[1]=K.y*g;t[2]=K.z*g;t[3]=A.x*g;t[4]=A.y*g;t[5]=A.z*g;t[6]=AL.x*g;t[7]=AL.y*g;t[8]=AL.z*g;}}}
void flow(const float*b1,const float*dy,const int*fi,const float*fh,const float*tx,float*key,float*amb,float*pos,float*nor,int*ids,float*alb){
 static const float jx[5]={.3f,.9f,.1f,.7f,.5f},jy[5]={.1f,.3f,.7f,.9f,.5f};B=b1;
 for(int i=0;i<W*H;i++){int x=i%W,y=i/W;float c[9]={0};int got=0;ids[i]=-1;
  for(int p=4;p>=0;p--){V d=ray(x+jx[p],y+jy[p]);float t;int f;int b=hit(C0,d,0,1e6f,&t,&f);if(b<0)continue;V P=add(C0,mul(d,t));
   if(p==4){V m;unsigned s=1;shade(b,f,P,d,&s,0,0,0,&m);ids[i]=b;put(pos,i,P);put(nor,i,m);}
   const float*q=b1+8*b;int k=f==1?0:f==2?1:P.x>(q[0]+q[1])/2?2:3;int w=fi[12*b+3*k],h=fi[12*b+3*k+1],o=fi[12*b+3*k+2];float u=k>=2?(P.z-q[3])/(q[4]-q[3]):(P.x-q[0])/(q[1]-q[0]),v=k==0?(P.z-q[3])/(q[4]-q[3]):(q[2]-P.y)/fh[4*b+k];if(v>1)continue;float dk=k&&fh[4*b+k]>5?cl((1-v)*1.25f,0,1):1;dk*=dk;  // 焼いていない深い所は闇
   float fx=cl(u*w-.5f,0,w-1.001f),fy=cl(v*h-.5f,0,h-1.001f);int ix=fx,iy=fy;fx-=ix;fy-=iy;int ix1=ix+1<w?ix+1:ix,iy1=iy+1<h?iy+1:iy;const float*a=tx+9*(size_t)(o+iy*w+ix),*e=tx+9*(size_t)(o+iy*w+ix1),*g=tx+9*(size_t)(o+iy1*w+ix),*r=tx+9*(size_t)(o+iy1*w+ix1);
   float w0=(1-fx)*(1-fy),w1=fx*(1-fy),w2=(1-fx)*fy,w3=fx*fy;for(int j=0;j<9;j++)c[j]+=(a[j]*w0+e[j]*w1+g[j]*w2+r[j]*w3)*dk;}
  for(int j=0;j<3;j++){key[3*i+j]=c[j]*.2f;amb[3*i+j]=c[3+j]*.2f;alb[3*i+j]=c[6+j]*.2f;}(void)got;}}
