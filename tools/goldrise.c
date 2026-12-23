// goldrise.c — 黄金比の床が外へ大きくせり上がる（1コマずつ光線で描く）。gcc -O3 -march=native -ffast-math -shared -fPIC
#include <math.h>
#include <stdint.h>
#include <stddef.h>
#define PHI 1.6180339887498949f
#define HP 1.5707963f
typedef struct {float x,y,z;} V; static inline V v3(float a,float b,float c){V r={a,b,c};return r;}
static inline V add(V a,V b){return v3(a.x+b.x,a.y+b.y,a.z+b.z);} static inline V mul(V a,float k){return v3(a.x*k,a.y*k,a.z*k);} static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V sub(V a,V b){return v3(a.x-b.x,a.y-b.y,a.z-b.z);} static inline V nrm(V a){return mul(a,1/sqrtf(dot(a,a)));} static inline V mx(V a,V b,float t){return add(mul(a,1-t),mul(b,t));}
static float PX,PY,TAU,ST,GW,DEP; static const uint8_t *TEX; static const int TS=1024; static float POW[64]; static int FILL,NOAM; static inline V warm(V c,float f){f=fmaxf(f,.02f);return v3(c.x*f,c.y*powf(f,1.10f),c.z*powf(f,1.24f));} static V LS1,LS2; static float HF,HB,THK[8]; typedef struct{float x,y,z,r,m[9];}Bl; static Bl BL[3]; static int NBA;
static const int CI[4]={1,0,-1,0},SI[4]={0,1,0,-1};
static V samp(int l,float x,float y,float fw){ l=((l%8)+8)%8; const uint8_t*p=TEX+(size_t)l*1398101*3; float m=log2f(fw*TS+1e-6f); if(m<0)m=0; if(m>9)m=9; int m0=(int)m; float fm=m-m0; V o={0,0,0};
  for(int q=0;q<2;q++){ int mm=m0+q; if(mm>9)mm=9; const uint8_t*pp=p; int s=TS; for(int j=0;j<mm;j++){pp+=(size_t)s*s*3;s>>=1;} float u=x*s-.5f,v=y*s-.5f; int iu=(int)floorf(u),iv=(int)floorf(v); float a=u-iu,b=v-iv; float w=q?fm:1-fm;
    for(int k=0;k<4;k++){int xx=iu+(k&1),yy=iv+(k>>1); xx=xx<0?0:xx>=s?s-1:xx; yy=yy<0?0:yy>=s?s-1:yy; float ww=w*((k&1)?a:1-a)*((k>>1)?b:1-b); const uint8_t*c=pp+((size_t)yy*s+xx)*3; o.x+=c[0]*ww;o.y+=c[1]*ww;o.z+=c[2]*ww;}} return mul(o,1/255.f);}
static inline V loc(int L,V p){float k=POW[L+24];int q=((L%4)+4)%4; return v3(PX+k*(p.x*CI[q]-p.y*SI[q]),PY+k*(p.x*SI[q]+p.y*CI[q]),p.z*k);}
static inline V locd(int L,V d){float k=POW[L+24];int q=((L%4)+4)%4; return v3(k*(d.x*CI[q]-d.y*SI[q]),k*(d.x*SI[q]+d.y*CI[q]),k*d.z);}
// 上の面（石膏）。溝は同じ石膏を彫ったもの。ふちは真ちゅう。溝の外がわの小さい鋲をボールが通ると鳴る。l はその台の向きに直した光
static V top(int L,float u,float v,float fw,V l){ V c=samp(L,u,v,fw); float e=fminf(fminf(u,1-u),fminf(v,1-v)),aw=fw*.7f+1e-4f;
  float dx=1-u,r=sqrtf(dx*dx+v*v),th=atan2f(v,dx)/HP; float gw=GW*powf(PHI,-th); float s=(r-1)/gw,as=fabsf(s);
  if(as<2.2f&&th>=-.001f&&th<=1.001f){ float aa=fw/gw*.6f+.02f; float in=fminf(1,fmaxf(0,(1-as)/aa+.5f)); V rd=v3(-dx/r,v/r,0); float up=fmaxf(.2f,l.z);
    if(in>0){ float t=s*(1.35f-.35f*as*as); V n=nrm(v3(-rd.x*t,-rd.y*t,1)); float li=fmaxf(0,dot(n,l))/up; float side=-s*(rd.x*l.x+rd.y*l.y)/sqrtf(l.x*l.x+l.y*l.y+1e-6f); float cast=1-.34f*fmaxf(0,fminf(1,-side*1.6f+.10f))*(1-.3f*as); V b=warm(c,(.42f+.58f*li)*cast*(.90f+.10f*as)); b=add(b,mul(v3(1,.93f,.80f),.05f*powf(fmaxf(0,li-.75f)*1.6f,2))); c=mx(c,b,in);}
    float lip=fmaxf(0,1-fabsf(as-1.02f)/(.07f+aa)); float ls=s>0?1:-1; float fac=ls*(rd.x*l.x+rd.y*l.y); c=mul(c,1+lip*(fac>0?.10f:-.16f)*fminf(1,fabsf(fac)*3));
    if(as>1.2f&&as<1.8f)for(int k=0;k<8;k++){ float a1=(th-THK[k])*HP/gw; if(fabsf(a1)>.4f)continue; float a2=s-1.50f,dd=sqrtf(a1*a1+a2*a2); float tk=fminf(1,fmaxf(0,(.15f-dd)/aa+.5f)); if(tk>0){float en=0; for(int q=0;q<NBA;q++){float ag=(TAU-q+L-k/8.f)*ST; if(ag>=0)en+=expf(-ag/.25f);} if(en>1)en=1; V br=mul(v3(.80f,.56f,.24f),.75f+.8f*fmaxf(0,.3f-dd*2)); c=mx(c,mx(br,v3(1.f,.93f,.70f),en),tk);} } }
  float wb=.0105f; float b=fminf(1,fmaxf(0,(wb-e)/aw+.5f)); float gl=.75f+.55f*(.5f+.5f*sinf((u-v)*4.2f+(((L%8)+8)%8)*2.3561945f)); c=mx(c,mul(v3(.78f,.52f,.22f),gl),b); float dk=fminf(1,fmaxf(0,(.0022f-e)/aw+.5f))*fminf(1,.004f/aw); float in2=fmaxf(0,1-fabsf(e-wb-.002f)/(.003f+aw))*.35f*fminf(1,.006f/aw); return mul(c,(1-.75f*dk)*(1-in2)); }
static float ballsh(V p,V l,int self){float s=1;for(int i=0;i<NBA;i++){if(i==self)continue;V c=sub(v3(BL[i].x,BL[i].y,BL[i].z),p);float b=dot(c,l);if(b<=0)continue;float d=sqrtf(fmaxf(0,dot(c,c)-b*b));float q=(d-BL[i].r)/(.16f*b+.004f);q=q<-1?-1:q>1?1:q;float k=.5f+.5f*(q*1.5f-.5f*q*q*q);s*=i==1?.45f+.55f*k:k;}return s;}
static float ballao(V p){float a=1;for(int i=0;i<NBA;i++){float dx=p.x-BL[i].x,dy=p.y-BL[i].y,z=p.z-BL[i].z,R=BL[i].r;float q=R*R/(dx*dx+dy*dy+z*z+1e-6f);a*=1-.62f*fminf(1,q*q);}return a;}
static V amber(V p,V l){ // ガラスの玉を通った光が、影のまん中を明るくする
  if(NBA<2)return v3(0,0,0); V c=sub(v3(BL[1].x,BL[1].y,BL[1].z),p);float b=dot(c,l);if(b<=0)return v3(0,0,0);float d2=(dot(c,c)-b*b)/(BL[1].r*BL[1].r);float k=expf(-d2*5.5f)*.55f;return v3(k,k*.46f,k*.10f);}
static V brass(float g,float dz){float k=.42f+.75f*g;float bnd=.80f+.35f*expf(-powf((dz-.10f)/.07f,2));return mul(v3(.72f,.47f,.19f),k*bnd);}
static int box(V o,V d,V a,V b,float*t,int*n){float t0=1e-4f,t1=1e9f;int k=-1;float O[3]={o.x,o.y,o.z},D[3]={d.x,d.y,d.z},A[3]={a.x,a.y,a.z},B[3]={b.x,b.y,b.z};for(int i=0;i<3;i++){float iv=1/(fabsf(D[i])<1e-9f?1e-9f:D[i]);float p=(A[i]-O[i])*iv,q=(B[i]-O[i])*iv;int s=0;if(p>q){float z=p;p=q;q=z;s=1;}if(p>t0){t0=p;k=i*2+s;}if(q<t1)t1=q;if(t0>t1)return 0;}if(k<0)return 0;*t=t0;*n=k;return 1;}
static int hitA(V p,V d,float*t,int*n){float k=POW[FILL+24];return box(loc(FILL,p),locd(FILL,d),v3(0,0,-HF*k),v3(PHI,1,0),t,n);}
static int hitB(V p,V d,float*t,int*n){if(HB<=-HF)return 0;int L=FILL-1;float k=POW[L+24];return box(loc(L,p),locd(L,d),v3(0,0,-HF*k-.2f),v3(1,1,HB*k),t,n);}
static float sha(V p,V l){float t;int n;return hitA(p,l,&t,&n)||hitB(p,l,&t,&n)?0:1;}
static int SUB; static float NZC;
static float fnoise(V p){ // 暗い台座のむら。どの倍率でも同じに見えるよう、大きさの違う同じ模様を重ねる
  float c=0,w=0;for(int j=-8;j<8;j+=2){float x=j+TAU-2.0f;x-=16*floorf((x+8)/16);float e=expf(-x*x*.35f);if(e<.01f)continue;float s=powf(PHI,x)*.55f;float u=p.x*s+.37f*0+50,v=p.y*s+50;u-=floorf(u);v-=floorf(v);u=fabsf(u*2-1);v=fabsf(v*2-1);V q=samp(0,u,v,.004f);c+=e*(q.y/.80f-1);w+=e;}return c/w;}
static V shade(V o,V d,V l,float px,float*bt){
  float t=d.z<0?(-HF-o.z)/d.z:1e9f; int kind=0,n=0; float tt;int nn; if(hitA(o,d,&tt,&nn)&&tt<t){t=tt;kind=1;n=nn;} if(hitB(o,d,&tt,&nn)&&tt<t){t=tt;kind=2;n=nn;} *bt=t; V p=add(o,mul(d,t)); float inv=1/fmaxf(.25f,-d.z);
  if(kind==0){ V q=v3(p.x,p.y,-HF+1e-3f); float s=sha(q,l)*ballsh(q,l,-1); float ao=1; V f=loc(FILL,p); float k=1/POW[FILL+24]; float ex=fmaxf(fmaxf(-f.x,f.x-PHI),0)*k,ey=fmaxf(fmaxf(-f.y,f.y-1),0)*k; ao*=1-.55f*expf(-sqrtf(ex*ex+ey*ey)/(HF*.45f)); if(HB>-HF){V g=loc(FILL-1,p);k=1/POW[FILL+23];ex=fmaxf(fmaxf(-g.x,g.x-1),0)*k;ey=fmaxf(fmaxf(-g.y,g.y-1),0)*k;ao*=1-.5f*expf(-sqrtf(ex*ex+ey*ey)/(HF*.35f))*fminf(1,(HB+HF)/HF);} if(SUB==0||NZC<-8)NZC=fnoise(p); float nz=1+1.1f*NZC; float fall=1/(1+.030f*(p.x*p.x+p.y*p.y)); return mul(v3(.200f,.158f,.130f),nz*(.36f+.74f*s)*ao*fall); }
  if(n==5){ if(kind==2){int L=FILL-1; V q=loc(L,p); V c=top(L,q.x,q.y,px*t*POW[L+24]*1.2f*inv,nrm(locd(L,l))); float s=sha(add(p,v3(0,0,2e-3f)),l)*ballsh(p,l,-1); return warm(c,.42f+.62f*s);} 
    for(int L=FILL;L<FILL+16;L++){ V q=loc(L,p); if((q.x>=0&&q.x<=1&&q.y>=0&&q.y<=1)||L==FILL+15){ V c=top(L,fminf(1,fmaxf(0,q.x)),fminf(1,fmaxf(0,q.y)),px*t*POW[L+24]*1.2f*inv,nrm(locd(L,l))); if(NOAM)return mul(c,1.12f); float s=sha(add(p,v3(0,0,2e-3f)),l)*ballsh(p,l,-1); return add(warm(c,(.42f+.62f*s)*ballao(p)),amber(p,l)); } } }
  int L=kind==1?FILL:FILL-1; float h=(kind==1?0:HB)-p.z; V nl=v3(n==0?-1:n==1?1:0,n==2?-1:n==3?1:0,0); V ll=nrm(locd(L,l)); float df=fmaxf(0,dot(nl,ll)); float s=df>0?sha(add(p,mul(d,-3e-3f)),l):0; float dz=h/HF; float g=.18f+.85f*df*s; V q=loc(L,p); float al=(n>>1)?q.x:q.y; float hl=.88f+.22f*sinf(al*5.1f+1.f); V c=mul(brass(g,dz*.5f),hl*(dz<.05f?1.35f:1)*(1-.45f*fminf(1,dz))); return c; }
static V env(V r){ float z=r.z; V c=mx(v3(.20f,.135f,.085f),v3(.62f,.47f,.33f),fmaxf(0,z)); // 暗い部屋と、大きなやわらかい照明2つ
  float a=dot(r,LS1),b=dot(r,LS2); float k=fminf(1,fmaxf(0,(a-.80f)*9)); c=add(c,mul(v3(1.5f,1.38f,1.18f),k)); k=fminf(1,fmaxf(0,(b-.90f)*12)); return add(c,mul(v3(.75f,.60f,.42f),k)); }
static V refl(V p,V r,V l,float px){ if(r.z>-.02f)return env(r); float bt; V c=shade(p,r,l,px*3,&bt); float f=expf(-bt*.16f); return mx(env(v3(r.x,r.y,.05f)),c,f); }
void render(uint8_t*out,int W,int H,int y0,int y1,const uint8_t*tex,double tau,int fill,const float*cam,const float*b,int nb,const float*pr,int ss){
  TEX=tex; double ph=1.6180339887498949,de=1+1/(ph*ph); PX=(1+1/ph)/de; PY=(1-1/ph)/de; for(int k=0;k<64;k++)POW[k]=pow(ph,k-24+tau); TAU=tau;FILL=fill;ST=pr[0];GW=pr[1];HF=pr[2];HB=pr[3];for(int k=0;k<8;k++)THK[k]=1-(powf(PHI,k/8.f)-1)/(PHI-1); NBA=nb; for(int i=0;i<nb;i++){BL[i].x=b[i*13];BL[i].y=b[i*13+1];BL[i].z=b[i*13+2];BL[i].r=b[i*13+3];for(int k=0;k<9;k++)BL[i].m[k]=b[i*13+4+k];}
  V o=v3(cam[0],cam[1],cam[2]),f=v3(cam[3],cam[4],cam[5]),r=v3(cam[6],cam[7],cam[8]),up=v3(cam[9],cam[10],cam[11]); float F=cam[12],cy=cam[13],px=1/F; V L0=nrm(v3(cam[14],cam[15],cam[16])); LS1=L0; LS2=nrm(add(mul(r,.9f),v3(0,0,.7f))); static const float JX[8]={.0625f,-.1875f,.3125f,-.3125f,-.0625f,.4375f,-.4375f,.1875f},JY[8]={-.1875f,.1875f,.0625f,-.0625f,.4375f,-.4375f,-.3125f,.3125f};
  for(int y=y0;y<y1;y++)for(int x=0;x<W;x++){ V acc={0,0,0};
    NZC=-9; for(int s=0;s<ss;s++){ SUB=s; float jx=JX[s]*(ss>4?1:1.25f),jy=JY[s]*(ss>4?1:1.6f); V d=nrm(add(f,add(mul(r,(x+.5f+jx-W*.5f)/F),mul(up,(cy-(y+.5f+jy))/F)))); V l=nrm(add(L0,v3(JX[s]*.11f,JY[s]*.11f,0))); float bt; V c=shade(o,d,l,px,&bt);
      float zb=1e9f; for(int i=0;i<NBA;i++){ float BR=BL[i].r; V BP=v3(BL[i].x,BL[i].y,BL[i].z),cc=sub(BP,o); float bb=dot(cc,d),q=bb*bb-dot(cc,cc)+BR*BR; if(q<=0)continue; float tb=bb-sqrtf(q); if(tb>bt+BR*.30f||tb>zb)continue; zb=tb;
        V p=add(o,mul(d,tb)),n=mul(sub(p,BP),1/BR); const float*R=BL[i].m; float mz=R[6]*n.x+R[7]*n.y+R[8]*n.z; float dn=dot(n,d); V rr=sub(d,mul(n,2*dn)); float fr=powf(1-fmaxf(0,-dn),5); V P2=add(p,mul(n,1e-3f));  V hv=nrm(sub(l,d)); float sp=powf(fmaxf(0,dot(n,hv)),260)*1.2f; float occ=.55f+.45f*fminf(1,fmaxf(0,(n.z+1)*.9f));
        if(i==0){ V e=refl(P2,rr,l,px); V t=mx(v3(1.0f,.74f,.38f),v3(1,.97f,.90f),fr); c=v3(e.x*t.x,e.y*t.y,e.z*t.z); c=add(mul(c,occ),mul(v3(.20f,.125f,.045f),.45f+.55f*fmaxf(0,dot(n,l)))); float ln=fabsf(fabsf(mz)-.0f); c=mul(c,1-.62f*fminf(1,fmaxf(0,(.055f-ln)*30))); }
        else { float et=1/1.5f,k=1-et*et*(1-dn*dn); V t1=add(mul(d,et),mul(n,-et*dn-sqrtf(k))); float ln=-2*dot(t1,n); V p2=add(p,mul(t1,ln*BR)),n2=mul(sub(p2,BP),1/BR); float c2=dot(t1,n2),k2=1-2.25f*(1-c2*c2); V t2=k2>0?add(mul(t1,1.5f),mul(n2,-1.5f*c2+sqrtf(k2))):sub(t1,mul(n2,2*c2)); if(p2.z<2e-3f&&BP.z<BR*1.05f)p2.z=2e-3f; NOAM=1; V e=refl(p2,nrm(t2),l,px); NOAM=0; float ab=ln; e=v3(e.x*expf(-.06f*ab)*1.08f,e.y*expf(-.50f*ab),e.z*expf(-1.45f*ab)); V g=refl(P2,rr,l,px); float F0=.04f+.96f*fr; c=add(mul(e,(1-F0)*(.22f+.44f*powf(fmaxf(0,-dn),1.3f))),mul(g,F0)); float bk=fmaxf(0,dot(n,mul(l,-1))); c=add(c,mul(v3(1.0f,.50f,.10f),1.15f*bk*bk*(.35f+.65f*fmaxf(0,-dn)))); }
        c=add(c,mul(v3(1,.95f,.85f),sp)); }
      c.x=c.x>1?1:c.x;c.y=c.y>1?1:c.y;c.z=c.z>1?1:c.z; acc=add(acc,c);}
    float vx=(x-W*.5f)/W,vy=(y-H*.5f)/H,vg=(1-.55f*(vx*vx*.8f+vy*vy))*255/ss; uint8_t*q=out+((size_t)y*W+x)*3; q[0]=acc.x*vg;q[1]=acc.y*vg;q[2]=acc.z*vg; }}
