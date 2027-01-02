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
static V wood(const float*q,int id,V p,float*gl){ float s=id*7.31f,ly=p.y-q[2]; V c=v3(q[5]*.92f,q[6]*.84f,q[7]*.80f); float sx=p.x+s*3;
  float cy=ly+2.2f+1.6f*h3(id,1,1),cz=p.z-q[3]-1.2f*h3(id,2,2)+.25f*ns(sx*.35f,s,2); float w=.35f*ns(sx*.5f,ly*1.5f,p.z*1.5f+s); float r=sqrtf(cy*cy+cz*cz)*5.2f+w*3.f; float fr=r-floorf(r); float ring=powf(fr,2.2f)*(1-cl((fr-.93f)/.07f,0,1));
  float fib=ns(sx*1.3f,ly*55,p.z*55)-.5f, fib2=ns(sx*4.f,ly*120,p.z*120)-.5f, big=ns(sx*.8f,ly*2,p.z*2+s)-.5f; float pore=ns(sx*2.6f,ly*90+9,p.z*90); pore=cl((pore-.80f)*7,0,1);
  float k=1.06f-.24f*ring+.16f*fib+.10f*fib2+.16f*big-.22f*pore; k*=.94f+.12f*h3(id,5,5); *gl=1-.5f*pore-.2f*ring; return v3(c.x*k,c.y*powf(k,1.12f),c.z*powf(k,1.28f)); }
static V env(V d){ float u=cl(d.y*.5f+.5f,0,1); V c=v3(.030f+.10f*u*u,.024f+.085f*u*u,.020f+.07f*u*u); // 暗い部屋
  float kk=dot(d,KL); V sx=nrm(crs(KL,v3(0,1,0))),sy=crs(sx,KL); float a=dot(d,sx)/fmaxf(kk,.01f),b=dot(d,sy)/fmaxf(kk,.01f); if(kk>0){float m=cl((.34f-fabsf(a))*14,0,1)*cl((.26f-fabsf(b))*14,0,1); c=add(c,mul(v3(1.f,.93f,.82f),m*6.5f));}
  V r2=nrm(v3(.85f,.35f,.25f)); float e=dot(d,r2); c=add(c,mul(v3(.55f,.62f,.75f),.45f*cl((e-.90f)*12,0,1))); return c; }
static V cosd(V n,unsigned*s){float a=6.2831853f*rnd(s),r=rnd(s),q=sqrtf(r);V t=fabsf(n.y)<.9f?v3(0,1,0):v3(1,0,0);t=nrm(crs(t,n));V b=crs(n,t);return nrm(add(add(mul(t,q*cosf(a)),mul(b,q*sinf(a))),mul(n,sqrtf(1-r))));}
static V keyd(unsigned*s){V sx=nrm(crs(KL,v3(0,1,0))),sy=crs(sx,KL);return nrm(add(KL,add(mul(sx,KA*1.25f*(2*rnd(s)-1)),mul(sy,KA*(2*rnd(s)-1)))));}
// 動かない木。key・amb（RGB）と、点の位置・向き・番号・材の色を返す
void still(int spp,float*key,float*amb,float*pos,float*nor,int*ids,float*alb){
 #pragma omp parallel for schedule(dynamic,8)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){int i=y*W+x;unsigned s=(i*2654435761u)^0x9e3779b9u;if(!s)s=1;for(int k=0;k<4;k++)rnd(&s);V K=v3(0,0,0),A=K,AL=K;ids[i]=-1;int nh=0;
  for(int p=-1;p<spp;p++){float u=p<0?.5f:rnd(&s),v=p<0?.5f:rnd(&s);V d=nrm(add(FW,add(mul(RT,(x+u-CX)/FL),mul(UP,-(y+v-CY)/FL))));float t;int f;int b=hit(C0,d,0,1e6f,&t,&f);
   if(b<0)continue;const float*q=B+8*b;V P=add(C0,mul(d,t));V n=f==0?v3(d.x>0?-1:1,0,0):f==1?v3(0,1,0):v3(0,0,d.z>0?-1:1);
   float bv=fminf(.055f,(q[4]-q[3])*.16f); V m=n; float ex=P.x<(q[0]+q[1])/2?q[0]-P.x+bv:P.x-q[1]+bv; float ez=P.z<(q[3]+q[4])/2?q[3]-P.z+bv:P.z-q[4]+bv; float ey=P.y-q[2]+bv; // 面取り
   if(f!=0&&ex>0)m.x+=(P.x<(q[0]+q[1])/2?-1:1)*ex/bv*.9f; if(f!=2&&ez>0)m.z+=(P.z<(q[3]+q[4])/2?-1:1)*ez/bv*.9f; if(f!=1&&ey>0)m.y+=ey/bv*.9f; m=nrm(m);
   if(p<0){ids[i]=b;pos[3*i]=P.x;pos[3*i+1]=P.y;pos[3*i+2]=P.z;nor[3*i]=m.x;nor[3*i+1]=m.y;nor[3*i+2]=m.z;continue;}
   nh++; float g;V a=wood(q,b,P,&g); float dep=(q[2]-P.y); float fo=1; {float fz=P.y+SLP*P.z; fo=cl(1+(fz-OFF+3.2f)*.16f,0.f,1);} V O=add(P,mul(n,2e-3f));
   V l=keyd(&s);float c=dot(m,l);float tt;int ff;float vis=c>0&&dot(n,l)>-.2f&&hit(O,l,0,60,&tt,&ff)<0?1:0; V kc=v3(1.f,.90f,.76f); V dif=mul(v3(a.x*kc.x,a.y*kc.y,a.z*kc.z),2.05f*fmaxf(c,0)*vis);
   V h=nrm(sub(l,d));float sp=powf(fmaxf(dot(m,h),0),46)*.16f*g*vis*(c>0); dif=add(dif,mul(kc,sp)); // うすいニス
   V r=sub(d,mul(m,2*dot(d,m))); float F=.035f+.5f*powf(1-fmaxf(-dot(d,m),0),5);
   V w=cosd(m,&s); V am; int hb=hit(O,w,0,40,&tt,&ff); if(hb<0){V e=env(w);float kk=dot(w,KL);if(kk>.9f)e=v3(.12f,.10f,.085f);am=mul(e,2.6f);}else{const float*z=B+8*hb;float ff2=ff==1?.30f:.10f;am=mul(v3(z[5],z[6]*.92f,z[7]*.8f),ff2*(tt<.3f?.5f:1));}
   V sA=v3(a.x*am.x,a.y*am.y,a.z*am.z); if(hit(O,r,0,30,&tt,&ff)<0){V e=env(r);if(dot(r,KL)>.9f)e=v3(.1f,.09f,.08f);sA=add(sA,mul(e,F*g));}
   K=add(K,mul(dif,fo));A=add(A,mul(sA,fo));AL=add(AL,mul(a,fo)); (void)dep;}
  float q=1.f/spp;key[3*i]=K.x*q;key[3*i+1]=K.y*q;key[3*i+2]=K.z*q;amb[3*i]=A.x*q;amb[3*i+1]=A.y*q;amb[3*i+2]=A.z*q;alb[3*i]=AL.x*q;alb[3*i+1]=AL.y*q;alb[3*i+2]=AL.z*q;(void)nh;}}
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
    V P=add(C0,mul(d,t));V N=nrm(sub(P,C));V a=v3(q[4],q[5],q[6]);float tt;int ff;float vis=0;unsigned s=12345;for(int k=0;k<4;k++){if(hit(add(P,mul(N,.01f)),keyd(&s),0,20,&tt,&ff)<0)vis+=.25f;}
    float c=cl((dot(N,KL)+.18f)/1.18f,0,1);V kc=v3(1.f,.92f,.80f);V o=mul(v3(a.x*kc.x,a.y*kc.y,a.z*kc.z),2.3f*c*vis);
    float up=.5f+.5f*N.y;V am=add(mul(v3(.30f,.28f,.27f),up),mul(v3(.34f,.22f,.13f),1-up));o=add(o,v3(a.x*am.x,a.y*am.y,a.z*am.z)); 
    float tr=powf(cl(-dot(N,KL)*.6f+.45f,0,1),2)*(1-fabsf(dot(N,d)))*.55f*vis;o=add(o,mul(v3(a.x*1.1f,a.y,a.z*.9f),tr)); // 中を通った光
    V r=sub(d,mul(N,2*dot(d,N)));float F=.045f+.95f*powf(1-cl(-dot(d,N),0,1),5);V e;int hb=hit(add(P,mul(N,.01f)),r,0,30,&tt,&ff);if(hb<0)e=env(r);else{V Q=sub(add(P,mul(r,tt)),C0);float qw=dot(Q,FW);int sx=CX+FL*dot(Q,RT)/qw,sy=CY-FL*dot(Q,UP)/qw;e=v3(.12f,.08f,.05f);if(sx>=0&&sx<W&&sy>=0&&sy<H){int j=sy*W+sx;e=v3(key[3*j]+amb[3*j],key[3*j+1]+amb[3*j+1],key[3*j+2]+amb[3*j+2]);}}
    o=add(mul(o,1-F),mul(e,F)); out[3*i]=out[3*i]*(1-cov)+o.x*cov;out[3*i+1]=out[3*i+1]*(1-cov)+o.y*cov;out[3*i+2]=out[3*i+2]*(1-cov)+o.z*cov;}}
}
