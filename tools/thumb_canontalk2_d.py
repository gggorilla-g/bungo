import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1280,720; BLK="/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
f=lambda s: ImageFont.truetype(BLK,s)
Z="assets/enc/parts/指差し_2_0.png"; ZS="assets/enc/parts/驚き_2_0.png"; M="assets/enc/parts_metan/驚き_1_0.png"
def chara(p,h,crop=None):
    im=Image.open(p).convert("RGBA")
    if crop: im=im.crop((0,0,im.width,int(im.height*crop)))
    im=im.crop(im.getbbox()); return im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
def outline(c,w,col=(255,255,255,255)):
    a=c.split()[-1].filter(ImageFilter.MaxFilter(w*2+1)); o=Image.new("RGBA",c.size,col); o.putalpha(a); o.alpha_composite(c); return o
def burst(c0,c1,cx,cy,n=36):
    im=Image.new("RGBA",(W,H),c0); d=ImageDraw.Draw(im); R=1600
    for k in range(n):
        a0=2*math.pi*k/n; a1=a0+math.pi/n*.9
        d.polygon([(cx,cy),(cx+R*math.cos(a0),cy+R*math.sin(a0)),(cx+R*math.cos(a1),cy+R*math.sin(a1))],fill=c1)
    v=Image.new("L",(W,H),0); ImageDraw.Draw(v).ellipse([cx-700,cy-500,cx+700,cy+500],fill=255); v=v.filter(ImageFilter.GaussianBlur(160))
    dark=Image.new("RGBA",(W,H),(0,0,0,150)); dark.putalpha(Image.eval(v,lambda x:int(150*(1-x/255)))); im.alpha_composite(dark); return im
def big(im,xy,s,size,fill,inner=(20,20,30),outer=(255,255,255),anchor="mm",rot=0):
    L=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(L)
    d.text((xy[0]+8,xy[1]+10),s,font=f(size),fill=(0,0,0,140),anchor=anchor,stroke_width=26,stroke_fill=(0,0,0,140))
    L=L.filter(ImageFilter.GaussianBlur(4)); d=ImageDraw.Draw(L)
    d.text(xy,s,font=f(size),fill=outer,anchor=anchor,stroke_width=24,stroke_fill=outer)
    d.text(xy,s,font=f(size),fill=fill,anchor=anchor,stroke_width=12,stroke_fill=inner)
    if rot: L=L.rotate(rot,center=xy,resample=Image.BICUBIC)
    im.alpha_composite(L)
def band(im,box,col,rot=-3):
    L=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(L).rectangle(box,fill=col); L=L.rotate(rot,center=((box[0]+box[2])/2,(box[1]+box[3])/2),resample=Image.BICUBIC)
    sh=L.copy().filter(ImageFilter.GaussianBlur(8)); sh2=Image.new("RGBA",(W,H),(0,0,0,0)); sh2.paste(Image.new("RGBA",(W,H),(0,0,0,120)),(6,10),sh); im.alpha_composite(sh2); im.alpha_composite(L)
# D1：集中線＋赤い帯
im=burst((24,40,96,255),(36,60,140,255),640,300)
band(im,(330,320,950,470),(226,40,52,255))
big(im,(640,160),"カノン進行",190,(255,226,60))
big(im,(640,395),"って何？",125,(255,255,255),inner=(120,10,20),rot=3)
z=outline(chara(Z,430),8); im.alpha_composite(z,(-90,H-z.height+20))
m=outline(chara(M,300,.56),8); im.alpha_composite(m,(1110-m.width//2,H-m.height-60))
im.convert("RGB").save("build_thumb/d1.jpg",quality=92)
# D2：黄色地＋黒文字＋ずんだもん驚き
im=burst((255,214,60,255),(255,198,30,255),900,360,28)
z=outline(chara(ZS,600),10); im.alpha_composite(z,(W-z.width+60,90))
big(im,(40,160),"カノン進行",165,(30,30,40),inner=(255,255,255),outer=(30,30,40),anchor="lm")
band(im,(30,295,600,445),(30,30,40,255),rot=-2)
big(im,(315,370),"って何？",125,(255,226,60),inner=(30,30,40),rot=2)
m=outline(chara(M,230,.56),8); im.alpha_composite(m,(80,H-m.height))
im.convert("RGB").save("build_thumb/d2.jpg",quality=92)
# D3：写本を背景いっぱい（暗く）＋赤丸
ms=Image.open("assets/canon_img/manuscript.jpg").convert("RGB"); ms=ms.resize((W,int(ms.height*W/ms.width)),Image.LANCZOS).crop((0,0,W,H))
im=Image.fromarray((np.asarray(ms).astype(np.float32)*.45+np.array([10,14,30])*.55).astype(np.uint8)).convert("RGBA")
d=ImageDraw.Draw(im); d.ellipse([480,470,800,640],outline=(240,40,50),width=12)
big(im,(640,150),"カノン進行",190,(255,226,60))
big(im,(640,335),"って何？",130,(255,255,255),inner=(20,20,30))
z=outline(chara(Z,380),8); im.alpha_composite(z,(-60,H-z.height+20))
m=outline(chara(M,270,.56),8); im.alpha_composite(m,(1000-m.width//2,H-m.height))
im.convert("RGB").save("build_thumb/d3.jpg",quality=92)
sheet=Image.new("RGB",(1280+400,3*740),(40,40,40))
for i in range(3):
    a=Image.open(f"build_thumb/d{i+1}.jpg"); sheet.paste(a,(0,i*740)); sheet.paste(a.resize((360,203),Image.LANCZOS),(1300,i*740+20))
sheet.save("build_thumb/d_sheet.jpg",quality=85)
