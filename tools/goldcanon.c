// goldcanon.c — 黄金らせんのカノン：途切れた溝を、玉が来る直前にブロックがせり上がってつなぐ（1コマずつ光線で描く）。gcc -O3 -march=native -ffast-math -shared -fPIC
#include <math.h>
#include <stdint.h>
#include <stddef.h>
#define PHI 1.6180339887498949f
#define HP 1.5707963f
typedef struct {float x,y,z;} V; static inline V v3(float a,float b,float c){V r={a,b,c};return r;}
static inline V add(V a,V b){return v3(a.x+b.x,a.y+b.y,a.z+b.z);} static inline V mul(V a,float k){return v3(a.x*k,a.y*k,a.z*k);} static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V sub(V a,V b){return v3(a.x-b.x,a.y-b.y,a.z-b.z);} static inline V nrm(V a){return mul(a,1/sqrtf(dot(a,a)));} static inline V mx(V a,V b,float t){return add(mul(a,1-t),mul(b,t));}
static float PX,PY,TAU,ST,GW,DEP; static const uint8_t *TEX; static const int TS=1024; static float POW[64]; static int FILL,NOAM; static inline V warm(V c,float f){f=fmaxf(f,.02f);return v3(c.x*f,c.y*powf(f,1.10f),c.z*powf(f,1.24f));} static V LS1,LS2; static float C_[64],S_[64],HH[64],LR0,A0,PEX,PEY; static int NOTOP; typedef struct{float x,y,z,r,m[9];}Bl; static Bl BL[3]; static int NBA;
static V samp(int l,float x,float y,float fw){ l=((l%8)+8)%8; const uint8_t*p=TEX+(size_t)l*1398101*3; float m=log2f(fw*TS+1e-6f); if(m<0)m=0; if(m>9)m=9; int m0=(int)m; float fm=m-m0; V o={0,0,0};
  for(int q=0;q<2;q++){ int mm=m0+q; if(mm>9)mm=9; const uint8_t*pp=p; int s=TS; for(int j=0;j<mm;j++){pp+=(size_t)s*s*3;s>>=1;} float u=x*s-.5f,v=y*s-.5f; int iu=(int)floorf(u),iv=(int)floorf(v); float a=u-iu,b=v-iv; float w=q?fm:1-fm;
    for(int k=0;k<4;k++){int xx=iu+(k&1),yy=iv+(k>>1); xx=xx<0?0:xx>=s?s-1:xx; yy=yy<0?0:yy>=s?s-1:yy; float ww=w*((k&1)?a:1-a)*((k>>1)?b:1-b); const uint8_t*c=pp+((size_t)yy*s+xx)*3; o.x+=c[0]*ww;o.y+=c[1]*ww;o.z+=c[2]*ww;}} return mul(o,1/255.f);}
// E：玉が止まって見える座標（1枚ごとに90°回り φ 倍に寄る）。ブロック n の座標＝極＋E・φ^x・e^(iπx/2)、x=n-τ
static inline V loc(int L,V p){float c=C_[L+24],s=S_[L+24];return v3(PX+p.x*c-p.y*s,PY+p.x*s+p.y*c,p.z*POW[L+24]);}
static inline V locd(int L,V d){float c=C_[L+24],s=S_[L+24];return v3(d.x*c-d.y*s,d.x*s+d.y*c,d.z*POW[L+24]);}
#define LNP .48121183f
// 上の面（石膏）。溝は同じ石膏を彫ったもの。ふちは真ちゅう。溝の外がわの小さい鋲をボールが通ると鳴る。l はその台の向きに直した光
#define GD 1.05f
static inline float gs(float x,float y,float*rr){ float r=sqrtf(x*x+y*y)+1e-9f; float D=logf(r)-LR0-(atan2f(y,x)-A0)/HP*LNP,P4=4*LNP; D-=P4*roundf(D/P4); *rr=r; return D*.9562f/GW; }
static inline float gdep(float x,float y){ float r,s=gs(x,y,&r); if(fabsf(s)>=1)return 0; return GD*GW*r*sqrtf(1-s*s)*(1-.25f*s*s); } // 溝の深さ（ほぼ半円）
static V VDIR;
static V top(int L,float u,float v,float fw,V l){ float gz=0,gsh=1; { float r0,s0=gs(u-PX,v-PY,&r0); if(fabsf(s0)<1.02f){ // 溝の中：視線を彫りの底まで進める
      float ix=VDIR.x/fmaxf(.2f,-VDIR.z),iy=VDIR.y/fmaxf(.2f,-VDIR.z),mxd=GD*GW*r0*1.1f,a=0,b=mxd; int hit=0; for(int k=1;k<=10;k++){float z=mxd*k/10; if(z>=gdep(u+ix*z-PX,v+iy*z-PY)){b=z;a=mxd*(k-1)/10;hit=1;break;}} if(hit)for(int k=0;k<5;k++){float m=.5f*(a+b); if(m>=gdep(u+ix*m-PX,v+iy*m-PY))b=m;else a=m;} gz=b; u+=ix*gz;v+=iy*gz;
      float lx=l.x/fmaxf(.2f,l.z),ly=l.y/fmaxf(.2f,l.z),oc=0; for(int k=1;k<=7;k++){float z=gz*(1-k/7.5f); float g=gdep(u+lx*(gz-z)-PX,v+ly*(gz-z)-PY); oc=fmaxf(oc,(z-g)/(GD*GW*r0*.16f));} gsh=1-fminf(1,fmaxf(0,oc)); } }
  int M=L; if(gz>0&&(u>1||v<0)){ int N=u>1?L+1:L-1; if(fabsf(HH[N+24]/POW[N+24]-HH[L+24]/POW[L+24])*POW[L+24]<.02f){ float x=u-PX,y=v-PY; if(u>1){u=PX-y*PHI;v=PY+x*PHI;fw*=PHI;l=v3(-l.y,l.x,l.z);}else{u=PX+y/PHI;v=PY-x/PHI;fw/=PHI;l=v3(l.y,-l.x,l.z);} M=N; } else { float g=fminf(1,(u>1?u-1:-v)*7); return v3(.13f*(1-.7f*g),.085f*(1-.7f*g),.045f*(1-.7f*g)); } } L=M;
  V c=samp(L,u,v,fw); float e=fminf(fminf(u,1-u),fminf(v,1-v)),aw=fw*.7f+1e-4f;
  float dx=u-PX,dy=v-PY,r=sqrtf(dx*dx+dy*dy)+1e-9f,an=atan2f(dy,dx); float D=logf(r)-LR0-(an-A0)/HP*LNP; float P4=4*LNP; D-=P4*roundf(D/P4); // 対数らせん r=r0·φ^(θ/90°) からのずれ
  float s=D*.9562f/GW,as=fabsf(s);
  if(as<2.2f){ float aa=fw/(GW*r)*.6f+.02f; float in=fminf(1,fmaxf(0,(1-as)/aa+.5f)); float ca=dx/r,sa=dy/r; V rd=v3(.9562f*ca+.2929f*sa,.9562f*sa-.2929f*ca,0); float up=fmaxf(.2f,l.z);
    if(in>0){ float q=fminf(.97f,as); float t=GD*s/sqrtf(1-q*q)*.92f; V n=nrm(v3(-rd.x*t,-rd.y*t,1)); float li=fmaxf(0,dot(n,l)); float dn=gz/(GD*GW*r); V b=warm(c,(.34f*(1-.42f*dn)+.80f*li*gsh)); c=mx(c,b,in);}
    float lip=fmaxf(0,1-fabsf(as-1.03f)/(.05f+aa)); c=mx(c,v3(.82f,.58f,.27f),lip*.85f); // 溝のふちは細い真ちゅう
    if(as>1.2f&&as<1.9f&&s>0){ float ph=(A0-an)/HP; ph-=4*floorf(ph/4); ph+=D/P4*0; float k=roundf(ph*8); float a1=(ph-k/8)*HP/GW,a2=s-1.55f,dd=sqrtf(a1*a1+a2*a2); int ki=((int)k)%8; float tk=fminf(1,fmaxf(0,(.15f-dd)/aa+.5f)); if(tk>0&&ph<1.02f){float en=0; for(int q=0;q<2;q++){float ag=(TAU-q-L-ki/8.f)*ST; if(ag>=0)en+=expf(-ag/.28f);} if(en>1)en=1; V br=mul(v3(.80f,.56f,.24f),.75f+.8f*fmaxf(0,.3f-dd*2)); c=mx(c,mx(br,v3(1.f,.95f,.78f),en),tk);} } }
  float wb=.0078f; float b=fminf(1,fmaxf(0,(wb-e)/aw+.5f)); float gl=.75f+.55f*(.5f+.5f*sinf((u-v)*4.2f+(((L%8)+8)%8)*2.3561945f)); c=mx(c,mul(v3(.78f,.52f,.22f),gl),b); float dk=fminf(1,fmaxf(0,(.0022f-e)/aw+.5f))*fminf(1,.004f/aw); float in2=fmaxf(0,1-fabsf(e-wb-.002f)/(.003f+aw))*.35f*fminf(1,.006f/aw); return mul(c,(1-.45f*dk)*(1-.25f*in2)); }
static float ballsh(V p,V l,int self){float s=1;for(int i=0;i<NBA;i++){if(i==self)continue;V c=sub(v3(BL[i].x,BL[i].y,BL[i].z),p);float b=dot(c,l);if(b<=0)continue;float d=sqrtf(fmaxf(0,dot(c,c)-b*b));float q=(d-BL[i].r)/(.16f*b+.004f);q=q<-1?-1:q>1?1:q;float k=.5f+.5f*(q*1.5f-.5f*q*q*q);s*=k;}return s;}
static float ballao(V p){float a=1;for(int i=0;i<NBA;i++){float dx=p.x-BL[i].x,dy=p.y-BL[i].y,z=p.z-BL[i].z,R=BL[i].r;float q=R*R/(dx*dx+dy*dy+z*z+1e-6f);a*=1-.62f*fminf(1,q*q);}return a;}
static V amber(V p,V l){ // ガラスの玉を通った光が、影のまん中を明るくする
  if(NBA<2)return v3(0,0,0); V c=sub(v3(BL[1].x,BL[1].y,BL[1].z),p);float b=dot(c,l);if(b<=0)return v3(0,0,0);float d2=(dot(c,c)-b*b)/(BL[1].r*BL[1].r);float k=expf(-d2*5.5f)*.55f;return v3(k,k*.46f,k*.10f);}
static V brass(float g,float dz){float k=.42f+.75f*g;float bnd=.80f+.35f*expf(-powf((dz-.10f)/.07f,2));return mul(v3(.72f,.47f,.19f),k*bnd);}
static int col(V o,V d,float h,float*t,int*n){float t0=-1e9f,t1=1e9f;int k=-1;float O[2]={o.x,o.y},D[2]={d.x,d.y};for(int i=0;i<2;i++){float iv=1/(fabsf(D[i])<1e-9f?1e-9f:D[i]);float p=-O[i]*iv,q=(1-O[i])*iv;int s=0;if(p>q){float z=p;p=q;q=z;s=1;}if(p>t0){t0=p;k=i*2+s;}if(q<t1)t1=q;if(t0>t1)return 0;}
  if(t1<1e-4f)return 0; if(t0<1e-4f){t0=1e-4f;k=5;if(o.z<h)return 0;} if(o.z+d.z*t0>h){ if(d.z>=0)return 0; float tz=(h-o.z)/d.z; if(tz>t1)return 0; t0=tz;k=4;} *t=t0;*n=k;return 1;}
static int find(V p){ float r=sqrtf(p.x*p.x+p.y*p.y)+1e-9f; int L0=(int)floorf(TAU-logf(r/1.39f)/LNP),best=0;float bd=1e9f; for(int q=0;q<6;q++){int L=L0-q;if(L<-22)L=-22;if(L>38)L=38;V a=loc(L,p);float e=fmaxf(fmaxf(-a.x,a.x-1),fmaxf(-a.y,a.y-1));if(e<=0)return L;if(e<bd){bd=e;best=L;}} return best; }
static float sh2(V p,V l){ if(p.z>-1e-3f)return 1; V q=add(p,mul(l,-p.z/l.z)); int a=find(p),b=find(q); if(a>b){int t=a;a=b;b=t;} {int m=(int)floorf(TAU)-2; if(m<a-2)a=m+2;} for(int L=a-2;L<=b+3;L++){if(L<-20||L>38)continue;float t;int n;V o=loc(L,p);if(o.z>HH[L+24])continue;if(col(o,locd(L,l),HH[L+24],&t,&n))return 0;}return 1;}
static V shade(V o,V d,V l,float px,float*bt){
  float t=-o.z/d.z; V p=add(o,mul(d,t)); *bt=t; float inv=1/fmaxf(.25f,-d.z); int L=find(p),kn=4; float tt=0;
  if(HH[L+24]<-1e-4f){ float best=1e9f;int bl=L; int qa=(int)floorf(TAU)-3; if(L-6<qa)qa=L-6; for(int q=qa;q<=L+7;q++){if(q<-20||q>38)continue;float x;int n;if(col(loc(q,p),locd(q,d),HH[q+24],&x,&n)&&x<best){best=x;bl=q;kn=n;}} if(best<1e8f){L=bl;tt=best;} }
  V q=add(p,mul(d,tt)); *bt=t+tt; V a=loc(L,q),ll=nrm(locd(L,l)); VDIR=nrm(locd(L,d)); float hd=-q.z*POW[L+24];
  if(kn==4){ V c=top(L,a.x,a.y,px*(*bt)*POW[L+24]*1.2f*inv,ll); if(NOAM)return mul(c,1.12f); float s=sh2(add(q,v3(0,0,1e-4f)),l)*ballsh(q,l,-1); float e=fminf(fminf(a.x,1-a.x),fminf(a.y,1-a.y)); float dn=fminf(1,hd*2.4f); return warm(c,(.42f+.62f*s)*ballao(q)*(1-.42f*dn)*(1-.25f*dn*expf(-e*7))); }
  V nl=v3(kn==0?-1:kn==1?1:0,kn==2?-1:kn==3?1:0,0); float df=fmaxf(0,dot(nl,ll)); float s=df>0?sh2(add(q,mul(d,-3e-3f)),l):0; float dz=HH[L+24]-a.z; float al=(kn>>1)?a.x:a.y; float hl=.88f+.22f*sinf(al*5.1f+1.f); return mul(brass(.22f+.85f*df*s,dz*1.2f),hl*(dz<.014f?1.4f:1)*(1-.5f*fminf(1,dz*1.6f))*(1-.30f*fminf(1,hd*1.5f))); }
static V env(V r){ float z=r.z; V c=mx(v3(.20f,.135f,.085f),v3(.62f,.47f,.33f),fmaxf(0,z)); // 暗い部屋と、大きなやわらかい照明2つ
  float a=dot(r,LS1),b=dot(r,LS2); float k=fminf(1,fmaxf(0,(a-.80f)*9)); c=add(c,mul(v3(1.5f,1.38f,1.18f),k)); k=fminf(1,fmaxf(0,(b-.90f)*12)); return add(c,mul(v3(.75f,.60f,.42f),k)); }
static V refl(V p,V r,V l,float px){ if(r.z>-.02f)return env(r); float bt; V c=shade(p,r,l,px*3,&bt); float f=expf(-bt*.16f); return mx(env(v3(r.x,r.y,.05f)),c,f); }
void render(uint8_t*out,int W,int H,int y0,int y1,const uint8_t*tex,double tau,int fill,const float*cam,const float*b,int nb,const float*pr,const float*hh,int ss){
  TEX=tex; double ph=1.6180339887498949,de=1+1/(ph*ph); PX=(1+1/ph)/de; PY=(1-1/ph)/de; for(int k=0;k<64;k++){double x=k-24-tau,m=pow(ph,x);POW[k]=m;C_[k]=m*cos(x*1.5707963267948966);S_[k]=m*sin(x*1.5707963267948966);HH[k]=hh[k];} TAU=tau;FILL=fill;ST=pr[0];GW=pr[1];LR0=pr[2];A0=pr[3]; NBA=nb; for(int i=0;i<nb;i++){BL[i].x=b[i*13];BL[i].y=b[i*13+1];BL[i].z=b[i*13+2];BL[i].r=b[i*13+3];for(int k=0;k<9;k++)BL[i].m[k]=b[i*13+4+k];}
  V o=v3(cam[0],cam[1],cam[2]),f=v3(cam[3],cam[4],cam[5]),r=v3(cam[6],cam[7],cam[8]),up=v3(cam[9],cam[10],cam[11]); float F=cam[12],cy=cam[13],px=1/F; V L0=nrm(v3(cam[14],cam[15],cam[16])); LS1=L0; LS2=nrm(add(mul(r,.9f),v3(0,0,.7f))); static const float JX[8]={.0625f,-.1875f,.3125f,-.3125f,-.0625f,.4375f,-.4375f,.1875f},JY[8]={-.1875f,.1875f,.0625f,-.0625f,.4375f,-.4375f,-.3125f,.3125f};
  for(int y=y0;y<y1;y++)for(int x=0;x<W;x++){ V acc={0,0,0}; float ig=.06711056f*x+.00583715f*y; ig-=floorf(ig); ig*=52.9829189f; ig=(ig-floorf(ig))*6.2831853f; float jc=cosf(ig),js=sinf(ig);
    for(int s=0;s<ss;s++){ float jx=JX[s]*(ss>4?1:1.25f),jy=JY[s]*(ss>4?1:1.6f); V d=nrm(add(f,add(mul(r,(x+.5f+jx-W*.5f)/F),mul(up,(cy-(y+.5f+jy))/F)))); V l=nrm(add(L0,v3((JX[s]*jc-JY[s]*js)*.15f,(JX[s]*js+JY[s]*jc)*.15f,0))); float bt; V c=shade(o,d,l,px,&bt);
      float zb=1e9f; for(int i=0;i<NBA;i++){ float BR=BL[i].r; V BP=v3(BL[i].x,BL[i].y,BL[i].z),cc=sub(BP,o); float bb=dot(cc,d),q=bb*bb-dot(cc,cc)+BR*BR; if(q<=0)continue; float tb=bb-sqrtf(q); if(tb>bt+BR*.30f||tb>zb)continue; zb=tb;
        V p=add(o,mul(d,tb)),n=mul(sub(p,BP),1/BR); const float*R=BL[i].m; float mz=R[6]*n.x+R[7]*n.y+R[8]*n.z; float dn=dot(n,d); V rr=sub(d,mul(n,2*dn)); float fr=powf(1-fmaxf(0,-dn),5); V P2=add(p,mul(n,1e-3f));  V hv=nrm(sub(l,d)); float sp=powf(fmaxf(0,dot(n,hv)),260)*1.2f; float occ=.55f+.45f*fminf(1,fmaxf(0,(n.z+1)*.9f));
        if(1){ V e=refl(P2,rr,l,px); V t=mx(i==0?v3(1.0f,.74f,.38f):v3(.96f,.93f,.90f),v3(1,.97f,.92f),fr); c=v3(e.x*t.x,e.y*t.y,e.z*t.z); c=add(mul(c,occ),mul(i==0?v3(.20f,.125f,.045f):v3(.10f,.095f,.09f),.45f+.55f*fmaxf(0,dot(n,l)))); float ln=fabsf(fabsf(mz)-.0f); c=mul(c,1-.62f*fminf(1,fmaxf(0,(.036f-ln)*40))); }
        else { float et=1/1.5f,k=1-et*et*(1-dn*dn); V t1=add(mul(d,et),mul(n,-et*dn-sqrtf(k))); float ln=-2*dot(t1,n); V p2=add(p,mul(t1,ln*BR)),n2=mul(sub(p2,BP),1/BR); float c2=dot(t1,n2),k2=1-2.25f*(1-c2*c2); V t2=k2>0?add(mul(t1,1.5f),mul(n2,-1.5f*c2+sqrtf(k2))):sub(t1,mul(n2,2*c2)); if(p2.z<2e-3f&&BP.z<BR*1.05f)p2.z=2e-3f; NOAM=1; V e=refl(p2,nrm(t2),l,px); NOAM=0; float ab=ln; e=v3(e.x*expf(-.06f*ab)*1.08f,e.y*expf(-.50f*ab),e.z*expf(-1.45f*ab)); V g=refl(P2,rr,l,px); float F0=.04f+.96f*fr; c=add(mul(e,(1-F0)*(.22f+.44f*powf(fmaxf(0,-dn),1.3f))),mul(g,F0)); float bk=fmaxf(0,dot(n,mul(l,-1))); c=add(c,mul(v3(1.0f,.50f,.10f),1.15f*bk*bk*(.35f+.65f*fmaxf(0,-dn)))); }
        c=add(c,mul(v3(1,.95f,.85f),sp)); }
      c.x=c.x>1?1:c.x;c.y=c.y>1?1:c.y;c.z=c.z>1?1:c.z; acc=add(acc,c);}
    float vx=(x-W*.5f)/W,vy=(y-H*.5f)/H,vg=(1-.55f*(vx*vx*.8f+vy*vy))*255/ss; uint8_t*q=out+((size_t)y*W+x)*3; q[0]=acc.x*vg;q[1]=acc.y*vg;q[2]=acc.z*vg; }}
