import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
exec(open("build_thumb/d3.py").read().split("# D1")[0])
def stars(seed=4):
    im=Image.new("RGBA",(W,H),(6,8,22,255)); d=ImageDraw.Draw(im); r=np.random.default_rng(seed)
    for _ in range(260):
        x,y=r.uniform(0,W),r.uniform(0,H); s=r.choice([1,1,1,2]); a=int(r.uniform(90,230)); d.ellipse([x-s,y-s,x+s,y+s],fill=(220,225,255,a))
    return im
def planet(name,size):
    im=Image.open(f"assets/planets/{name}.jpg").convert("RGB")
    if name=="saturn":
        im=im.crop(im.getbbox()); h=int(size*im.height/im.width*1.0); im=im.resize((size,h),Image.LANCZOS)
    else:
        im=im.crop(im.getbbox()); s=min(im.size); im=im.crop(((im.width-s)//2,(im.height-s)//2,(im.width+s)//2,(im.height+s)//2)).resize((size,size),Image.LANCZOS)
    g=im.convert("L"); a=g.point(lambda v: 0 if v<14 else min(255,v*6)); rgba=im.convert("RGBA"); rgba.putalpha(a.filter(ImageFilter.GaussianBlur(1))); return rgba
NAMES=["mercury","venus","mars","jupiter","saturn","uranus","neptune"]; SZ=[60,80,70,130,170,95,90]
def xmark(im,x,y,r):
    d=ImageDraw.Draw(im); 
    for a,b in (((x-r,y-r),(x+r,y+r)),((x-r,y+r),(x+r,y-r))): d.line([a,b],fill=(20,20,30),width=18); d.line([a,b],fill=(240,40,50),width=10)
# S1：星空＋7惑星の弧＋赤い帯
im=stars()
xs=[60,160,255,375,530,665,775]; ys=[610,580,605,580,610,590,615]
for n,s,x,y in zip(NAMES,SZ,xs,ys):
    p=planet(n,s); im.alpha_composite(p,(int(x-p.width/2),int(y-p.height/2))); xmark(im,x,y,int(min(s,120)*.42))
big(im,(60,80),"太陽系7惑星",76,(255,255,255),anchor="lm")
band(im,(40,195,820,395),(226,40,52,255),rot=-2)
big(im,(430,295),"移住してみた",118,(255,226,60),inner=(110,10,20),rot=-2)
z=outline(chara("assets/enc/parts/焦り_2_0.png",560),9); im.alpha_composite(z,(W-z.width+80,H-z.height+70))
im.convert("RGB").save("build_thumb/t1.jpg",quality=92)
# S2：大きい土星を背景に、文字を左に
im=stars(7); p=planet("saturn",1300); p2=Image.new("RGBA",p.size); p2=Image.blend(p2,p,.85); im.alpha_composite(p,(380,90))
dark=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(dark).rectangle([0,0,W,H],fill=(0,0,0,70)); im.alpha_composite(dark)
g=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(g)
for x in range(0,820,4): gd.rectangle([x,0,x+4,H],fill=(4,6,18,int(200*max(0,1-x/820)**.7)))
im.alpha_composite(g)
big(im,(60,72),"太陽系7惑星",70,(255,255,255),anchor="lm")
big(im,(60,258),"移住",150,(255,226,60),anchor="lm")
big(im,(60,490),"してみた",140,(255,255,255),inner=(20,20,30),anchor="lm")
z=outline(chara("assets/enc/parts/泣き_2_0.png",470),9); im.alpha_composite(z,(W-z.width-60,H-z.height+60))
im.convert("RGB").save("build_thumb/t2.jpg",quality=92)
sheet=Image.new("RGB",(1280+400,2*740),(40,40,40))
for i in (1,2):
    a=Image.open(f"build_thumb/t{i}.jpg"); sheet.paste(a,(0,(i-1)*740)); sheet.paste(a.resize((360,203),Image.LANCZOS),(1300,(i-1)*740+20))
sheet.save("build_thumb/t_sheet.jpg",quality=85)
