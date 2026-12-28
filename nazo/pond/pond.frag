#version 300 es
precision highp float;
out vec4 O;
uniform vec2 uRes; uniform int uNP, uNF, uNR, uAA;
uniform vec4 uPad[32];   // x, z, 半径, 切れこみの向き
uniform vec4 uPad2[32];  // 沈み, 色の明るさ, 光り, 種
uniform vec4 uFrA[4];    // x, y, z, 大きさ
uniform vec4 uFrB[4];    // 向きx, 向きz, とび(0..1), つぶれ
uniform vec4 uFrC[4];    // 色
uniform vec4 uRip[32]; uniform vec4 uCam; uniform vec4 uDrop[16]; uniform int uND;   // uDrop：はねた水玉（x, y, z, 半径）   // 注視点x, 注視点z, 距離, 仰角
   // x, z, 経過秒, 強さ
const vec3 LD = normalize(vec3(-.45, .78, .35));
float h1(float n){return fract(sin(n*127.1)*43758.5453);} float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+7.1;a*=.5;}return s;}
float vn3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);float n=i.x+i.y*57.+i.z*113.;return mix(mix(mix(h1(n),h1(n+1.),f.x),mix(h1(n+57.),h1(n+58.),f.x),f.y),mix(mix(h1(n+113.),h1(n+114.),f.x),mix(h1(n+170.),h1(n+171.),f.x),f.y),f.z);}
float smin(float a,float b,float k){float h=clamp(.5+.5*(b-a)/k,0.,1.);return mix(b,a,h)-k*h*(1.-h);}
float sdE(vec3 p,vec3 r){float k0=length(p/r),k1=length(p/(r*r));return k0*(k0-1.)/k1;}
float sdC(vec3 p,vec3 a,vec3 b,float r){vec3 pa=p-a,ba=b-a;return length(pa-ba*clamp(dot(pa,ba)/dot(ba,ba),0.,1.))-r;}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
// ---- 蓮の葉 ----
float padH(vec2 q,float r,float seed){float rho=length(q)/r,th=atan(q.y,q.x);return .018+.045*smoothstep(.55,1.,rho)*(1.+.35*sin(th*7.+seed*6.)+.2*sin(th*13.+seed*11.))+.012*rho*rho;}
float sdPad(vec3 p,int i,out float bead){
  vec4 a=uPad[i],b=uPad2[i];float r=a.z;float py=p.y+b.x;bead=1e3;
  float dl=length(p.xz-a.xy)-r;if(dl>.25||py>.3)return max(dl,py-.12)*.9+.02;vec2 q=rot(-a.w)*(p.xz-a.xy);   // 遠い葉は回す前に打ち切る（速くするため）
  float rho=length(q)/r,th=atan(q.y,q.x);float rr=r*(1.+.018*sin(th*9.+b.w*5.)+.012*sin(th*17.+b.w*9.));
  float d=max(length(q)-rr,abs(py-padH(q,r,b.w))-.011);
  d=max(d,((.10+.05*rho)-abs(th))*length(q)*.95);   // V字の切れこみ
  for(int j=0;j<3;j++){float s=b.w*31.+float(j)*7.3;float br=.022+.02*h1(s);vec2 c=vec2(cos(h1(s+1.)*6.283),sin(h1(s+1.)*6.283))*r*(.25+.5*h1(s+2.));bead=min(bead,length(vec3(q.x-c.x,(py-padH(c,r,b.w)-br*.55)*1.5,q.y-c.y))-br);}
  return d*.75;}
// ---- かえる ----
float sdFrog(vec3 p,int i,out float eye){
  vec4 A=uFrA[i],B=uFrB[i];vec3 q=(p-A.xyz)/A.w;eye=1e3;if(length(q-vec3(0,.45,0))>2.6)return (length(q-vec3(0,.45,0))-2.3)*A.w;
  q=vec3(B.x*q.x+B.y*q.z,q.y,abs(-B.y*q.x+B.x*q.z));float fl=B.z;q.y/=B.w;
  vec3 qb=q-vec3(-.05,.42,0);qb.xy=rot(-.30-.25*fl)*qb.xy;float d=sdE(qb,vec3(.66,.35,.46));
  vec3 qh=q-vec3(.50+.05*fl,.56+.06*fl,0);d=smin(d,sdE(qh,vec3(.36,.25,.40)),.2);
  d=smin(d,length(q-vec3(.50+.05*fl,.76+.06*fl,.27))-.165,.09);eye=length(q-vec3(.555+.05*fl,.79+.06*fl,.30))-.125;
  vec3 t0=mix(vec3(-.30,.22,.52),vec3(-.70,.34,.36),fl);vec3 qt=q-t0;qt.xz=rot(mix(.6,.12,fl))*qt.xz;d=smin(d,sdE(qt,mix(vec3(.36,.17,.17),vec3(.42,.13,.13),fl)),.1);
  d=smin(d,sdC(q,mix(vec3(-.55,.13,.63),vec3(-.98,.30,.40),fl),mix(vec3(-.02,.09,.72),vec3(-1.32,.20,.52),fl),.085),.07);
  d=smin(d,sdE(q-mix(vec3(.14,.05,.79),vec3(-1.52,.17,.58),fl),mix(vec3(.24,.04,.13),vec3(.22,.05,.10),fl)),.05);
  d=smin(d,sdC(q,vec3(.40,.40,.30),mix(vec3(.50,.09,.42),vec3(.86,.34,.33),fl),.075),.08);
  d=smin(d,sdE(q-mix(vec3(.60,.045,.46),vec3(.98,.31,.35),fl),vec3(.15,.035,.12)),.05);
  return d*A.w*B.w*.8;}
// 材質：1=葉 2=水玉 3=かえる 4=目
vec2 map(vec3 p,out int id){float d=1e3;id=-1;vec2 m=vec2(1e3,0.);
  for(int i=0;i<uNP;i++){float bd;float t=sdPad(p,i,bd);if(t<m.x){m=vec2(t,1.);id=i;}if(bd<m.x){m=vec2(bd,2.);id=i;}}
  for(int i=0;i<uND;i++){float t=length(p-uDrop[i].xyz)-uDrop[i].w;if(t<m.x){m=vec2(t,2.);id=0;}}
  for(int i=0;i<uNF;i++){float ey;float t=sdFrog(p,i,ey);if(t<m.x){m=vec2(t,3.);id=i;}ey*=uFrA[i].w*uFrB[i].w*.8;if(ey<m.x){m=vec2(ey,4.);id=i;}}
  return m;}
float mapd(vec3 p){int id;return map(p,id).x;}
vec3 nrm(vec3 p){vec2 e=vec2(.0015,0);return normalize(vec3(mapd(p+e.xyy)-mapd(p-e.xyy),mapd(p+e.yxy)-mapd(p-e.yxy),mapd(p+e.yyx)-mapd(p-e.yyx)));}
float shadow(vec3 p){float r=1.,t=.02;for(int i=0;i<26;i++){float d=mapd(p+LD*t);r=min(r,10.*d/t);t+=clamp(d,.02,.25);if(r<.02||t>5.)break;}return clamp(r,0.,1.);}
float ao(vec3 p,vec3 n){float s=0.,w=1.;for(int i=1;i<=4;i++){float h=.04*float(i);s+=w*(h-mapd(p+n*h));w*=.6;}return clamp(1.-2.4*s,0.,1.);}
vec3 sky(vec3 d){float u=clamp(d.y,0.,1.);vec3 c=mix(vec3(.16,.21,.20),vec3(.50,.60,.62),pow(u,.6));c+=vec3(1.,.93,.80)*1.6*pow(max(dot(d,LD),0.),60.)+vec3(.9,.95,1.)*.5*smoothstep(.55,.95,dot(d,normalize(vec3(.5,.7,-.5))));
  c*=.55+.45*smoothstep(.2,.7,fbm(d.xz/(d.y+.3)*2.2));return c;}
float spec(vec3 n,vec3 v,float rough){vec3 h=normalize(LD+v);float a=rough*rough;float nh=max(dot(n,h),0.);float D=a*a/(3.1416*pow(nh*nh*(a*a-1.)+1.,2.));return D*.25;}
vec3 shade(vec3 p,vec3 rd,vec2 m,int id){vec3 n=nrm(p);float sh=shadow(p+n*.01),oc=ao(p,n);float dif=max(dot(n,LD),0.)*sh;vec3 amb=mix(vec3(.10,.13,.12),vec3(.34,.42,.44),.5+.5*n.y)*oc;vec3 v=-rd;float fr=pow(1.-max(dot(n,v),0.),5.);vec3 c;
  if(m.y<1.5){vec4 a=uPad[id],b=uPad2[id];vec2 q=rot(-a.w)*(p.xz-a.xy);float rho=length(q)/a.z,th=atan(q.y,q.x)+3.1416;
    float k=th*9./3.1416;float arc=abs(fract(k)-.5)/9.*3.1416*rho*a.z;float v1=1.-smoothstep(.0,.006+.012*(1.-rho),arc);
    float k2=th*18./3.1416+.5;float arc2=abs(fract(k2)-.5)/18.*3.1416*rho*a.z;float v2=(1.-smoothstep(.0,.005,arc2))*smoothstep(.45,.62,rho);
    float cell=fbm(q*38.+b.w*9.);float fine=smoothstep(.47,.5,abs(fract(cell*6.)-.5)+.02)*.0+ (1.-smoothstep(.0,.06,abs(fract(cell*7.)-.5)))*.18;
    vec3 g1=vec3(.040,.170,.095),g2=vec3(.075,.250,.120),g3=vec3(.022,.090,.065);c=mix(g2,g1,smoothstep(.0,.8,rho));c=mix(c,g3,smoothstep(.75,1.02,rho)*.7);c*=.82+.36*fbm(q*6.+b.w*3.);c*=b.y;
    c=mix(c,vec3(.17,.36,.20)*b.y,max(v1,v2*.8)*.7);c*=1.-fine*.5;c=mix(c,vec3(.33,.22,.08),smoothstep(.62,.8,fbm(q*14.+b.w))*smoothstep(.8,1.,rho)*.8);
    c=mix(c,vec3(.10,.21,.12)*b.y,smoothstep(.10,.0,rho)*.8);n=normalize(n+vec3(0,0,0)+.25*vec3(vn(q*90.)-.5,0,vn(q*90.+9.)-.5)*(1.-max(v1,v2)));
    vec3 col=c*(amb+dif*vec3(1.25,1.15,.95))+vec3(1.,.97,.9)*spec(n,v,.32)*sh*.9+sky(reflect(rd,n))*(.03+.25*fr)*oc;col+=uFrC[int(b.z)%4].rgb*fract(b.z)*2.6*(.35+.65*smoothstep(1.,.0,rho))*c*3.;return col;}
  if(m.y<2.5){vec3 r=reflect(rd,n);vec3 base=vec3(.10,.30,.08)*(.5+dif);return base*(1.-fr)+sky(r)*(.12+.8*fr)+vec3(1.)*spec(n,v,.08)*sh*2.+vec3(.9,1.,.7)*pow(max(dot(n,-LD*vec3(1,-1,1)),0.),6.)*.35;}
  if(m.y<3.5){vec4 A=uFrA[id];vec3 q=(p-A.xyz)/A.w;vec3 g=uFrC[id].rgb;float sp_=smoothstep(.55,.7,vn3(q*5.5+float(id)*7.))*smoothstep(.35,.6,n.y+.2);c=mix(g,g*.55,sp_*.45);vec3 ql=vec3(uFrB[id].x*q.x+uFrB[id].y*q.z,q.y/uFrB[id].w,abs(-uFrB[id].y*q.x+uFrB[id].x*q.z));c=mix(c,vec3(.05,.07,.03),(1.-smoothstep(.0,.05,abs(ql.y-.60-.18*(ql.x-.5))))*smoothstep(.20,.34,ql.z)*smoothstep(.05,.3,ql.x)*.85);c=mix(c,vec3(.90,.92,.72),smoothstep(-.25,-.7,n.y)*.9);c*=.9+.2*vn3(q*17.);
    vec3 col=c*(amb*1.15+dif*vec3(1.3,1.25,1.0))+vec3(1.)*spec(n,v,.2)*sh*.9+sky(reflect(rd,n))*(.02+.25*fr)*oc+vec3(.55,1.,.30)*fr*.22*oc;return col;}
  {vec4 A=uFrA[id],B=uFrB[id];vec3 q=(p-A.xyz)/A.w;q=vec3(B.x*q.x+B.y*q.z,q.y/B.w,abs(-B.y*q.x+B.x*q.z));vec3 e=normalize(q-vec3(.555+.05*B.z,.79+.06*B.z,.30));vec3 ax=normalize(vec3(.35,.55,.76));float ca=dot(e,ax);vec3 t1=normalize(cross(ax,vec3(0,1,0))),t2=cross(ax,t1);vec2 uv=vec2(dot(e,t1),dot(e,t2));
    float pup=1.-smoothstep(.20,.24,length(uv*vec2(.62,1.45)));float iris=smoothstep(.40,.72,ca);c=mix(vec3(.10,.14,.06),mix(vec3(.80,.52,.10),vec3(.98,.78,.22),smoothstep(.2,.6,length(uv)*1.4+vn(uv*40.)*.3)),iris);c=mix(c,vec3(.01),pup*step(.5,ca));
    return c*(amb+dif*1.1)+vec3(1.)*spec(n,v,.06)*sh*3.+sky(reflect(rd,n))*(.08+.7*fr);}}
vec2 march(vec3 ro,vec3 rd,float tmax,int steps,out int id){float t=0.;id=-1;vec2 m=vec2(0.);for(int i=0;i<steps;i++){m=map(ro+rd*t,id);if(m.x<.0012*(1.+t*.3))return vec2(t,m.y);t+=m.x;if(t>tmax)break;}return vec2(-1.,0.);}
vec3 water(vec3 p,vec3 rd){vec2 g=vec2(0.);
  for(int i=0;i<uNR;i++){vec4 r=uRip[i];vec2 dv=p.xz-r.xy;float d=length(dv),R=r.z*1.25+.05;float env=r.w*exp(-r.z*1.5)*smoothstep(R+.25,R-.05,d)*smoothstep(-.02,.3,d)/(.6+d*2.);g+=dv/max(d,.001)*cos((d-R)*26.)*env*1.6;}
  g+=.035*vec2(fbm(p.xz*1.7+3.)-.5,fbm(p.xz*1.7+11.)-.5)+.012*vec2(vn(p.xz*14.)-.5,vn(p.xz*14.+5.)-.5);vec3 n=normalize(vec3(-g.x,1.,-g.y));
  float fr=.02+.98*pow(1.-max(dot(n,-rd),0.),5.);vec3 r=reflect(rd,n);vec3 refl=sky(r);int id;float near=mapd(p+vec3(0,.02,0));if(near<1.3){vec2 h=march(p+n*.01,r,6.,36,id);if(h.x>0.){refl=shade(p+r*h.x,r,vec2(0.,h.y),id)*.8;}}   // 物から遠い水面は映りこみを追わない（速くするため。映る物がない）
 float cont=smoothstep(.0,.16,near);vec3 deep=vec3(.010,.040,.048)+vec3(.010,.040,.036)*fbm(p.xz*.6+2.)*smoothstep(7.5,2.,length(p.xz));
  float sh=near<2.4?shadow(p+vec3(0,.01,0)):1.;vec3 col=deep*(.45+.55*sh)*(.55+.45*cont)+refl*fr*(.5+.5*sh)+vec3(1.,.95,.85)*pow(max(dot(r,LD),0.),600.)*6.*sh;
  col+=vec3(.55,.7,.6)*.015*(1.-cont)*smoothstep(.0,.05,near);return col;}
vec3 render(vec2 fc){vec2 uv=(fc-.5*uRes)/uRes.y;float el=uCam.w,dist=uCam.z;vec3 ta=vec3(uCam.x,.35,uCam.y);vec3 ro=ta+dist*vec3(0.,sin(el),cos(el));vec3 f=normalize(ta-ro),s=normalize(cross(f,vec3(0,1,0))),u=cross(s,f);vec3 rd=normalize(f+(uv.x*s+uv.y*u)*2.*tan(radians(20.)));
  vec2 gp=(ro+rd*(-ro.y/rd.y)).xz*vec2(1.,.92);float vg=smoothstep(9.6,4.6,length(gp));const vec3 BG=vec3(.005,.016,.021);if(vg<=0.)return BG;   // 池の外は計算しない（速くするため）
  float t0=max((4.2-ro.y)/rd.y,0.);int id;vec2 h=march(ro+rd*t0,rd,(0.-ro.y)/rd.y-t0+.2,110,id);vec3 col;
  if(h.x>0.){vec3 p=ro+rd*(t0+h.x);if(p.y>-.03){col=shade(p,rd,vec2(0.,h.y),id);}else h.x=-1.;}
  if(h.x<0.){float tw=-ro.y/rd.y;vec3 p=ro+rd*tw;col=water(p,rd);}
  return mix(vec3(.005,.016,.021),col,vg);}
void main(){vec3 c=vec3(0.);float n=0.;for(int i=0;i<uAA;i++)for(int j=0;j<uAA;j++){c+=render(gl_FragCoord.xy+(vec2(float(i),float(j))+.5)/float(uAA)-.5);n+=1.;}c/=n;
  c=c*1.45;c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);O=vec4(pow(clamp(c,0.,1.),vec3(1./2.2)),1.);}
