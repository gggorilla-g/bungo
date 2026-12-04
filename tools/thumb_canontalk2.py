import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1280,720
FN={"black":("/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",0),"serif":("/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc",0),"kaku":("bigface/fonts/ZenKakuGothicNew-Medium.ttf",0)}
def hexc(h): h=h.lstrip("#"); return tuple(int(h[i:i+2],16) for i in (0,2,4))
def chara(path,w,crop=None):
    im=Image.open(path).convert("RGBA")
    if crop: im=im.crop((0,0,im.width,int(im.height*crop)))
    im=im.crop(im.getbbox()); return im.resize((w,int(im.height*w/im.width)),Image.LANCZOS)
def fit_text(im,box,s,font,fill,stroke,sw,shadow=(3,7,6,.6)):
    x0,y0,x1,y1=box; p,ix=FN[font]; size=10
    for sz in range(300,10,-2):
        f=ImageFont.truetype(p,sz,index=ix); b=ImageDraw.Draw(im).textbbox((0,0),s,font=f,stroke_width=sw)
        if b[2]-b[0]<=x1-x0 and b[3]-b[1]<=y1-y0: size=sz; break
    f=ImageFont.truetype(p,size,index=ix); b=ImageDraw.Draw(im).textbbox((0,0),s,font=f,stroke_width=sw)
    x=x0+(x1-x0-(b[2]-b[0]))/2-b[0]; y=y0+(y1-y0-(b[3]-b[1]))/2-b[1]
    sh=Image.new("RGBA",im.size,(0,0,0,0)); ImageDraw.Draw(sh).text((x+shadow[0],y+shadow[1]),s,font=f,fill=(0,0,0,int(255*shadow[3])),stroke_width=sw,stroke_fill=(0,0,0,int(255*shadow[3])))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(shadow[2])))
    ImageDraw.Draw(im).text((x,y),s,font=f,fill=hexc(fill),stroke_width=sw,stroke_fill=hexc(stroke))
def glowball(im,x,y,r,col):
    g=Image.new("RGBA",im.size,(0,0,0,0)); ImageDraw.Draw(g).ellipse([x-r*1.8,y-r*1.8,x+r*1.8,y+r*1.8],fill=col+(150,)); im.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
    d=ImageDraw.Draw(im); d.ellipse([x-r,y-r,x+r,y+r],fill=tuple(min(255,int(c*.6+110)) for c in col)); d.ellipse([x-r*.45-r*.2,y-r*.45-r*.2,x+r*.45-r*.2,y+r*.45-r*.2],fill=(255,255,250))
Z="assets/enc/parts/指差し_2_0.png"; M="assets/enc/parts_metan/驚き_1_0.png"
# 案1
im=Image.new("RGBA",(W,H),hexc("#171925")+(255,)); d=ImageDraw.Draw(im)
for y in (518,544,570,596,622): d.line([(355,y),(885,y)],fill=hexc("#48506C"),width=3)
pts=[(555,583),(660,531),(765,557)]
for (x,y) in pts: glowball(im,x-105,y,12,(240,110,160))
for (x,y) in pts: glowball(im,x,y,17,(80,170,240))
z=chara(Z,390); im.alpha_composite(z,(-38,330)); m=chara(M,250,.56); im.alpha_composite(m,(1000-m.width//2,H-m.height))
fit_text(im,(175,72,1105,250),"カノン進行","black","#FFE27D","#090C19",8); fit_text(im,(350,325,890,458),"って何？","black","#FFF9F1","#090C19",6)
im.convert("RGB").save("build_thumb/c1.jpg",quality=92)
# 案2
im=Image.new("RGBA",(W,H),hexc("#111A2B")+(255,)); d=ImageDraw.Draw(im)
for k in range(7):
    x=400+k*89; d.rectangle([x+2,531,x+89-2,640],fill=hexc("#69E9D3") if k==3 else (232,230,222))
for x in (489,578,756,845,934): d.rectangle([x-24,531,x+24,595],fill=(26,26,34))
for i,y in enumerate((479,440,401)): glowball(im,712,y,15,(105,233,211) if i==0 else (150,240,225) if i==1 else (210,250,240))
m=chara(M,230,.56); im.alpha_composite(m,(195,H-m.height-40)); z=chara(Z,350); im.alpha_composite(z,(-35,344))
fit_text(im,(335,62,1230,224),"カノン進行","black","#FFE27D","#07101D",8); fit_text(im,(535,242,1125,375),"って何？","kaku","#F5FCFF","#07101D",4)
im.convert("RGB").save("build_thumb/c2.jpg",quality=92)
# 案3
im=Image.new("RGBA",(W,H),hexc("#191927")+(255,))
ms=Image.open("assets/canon_img/manuscript.jpg").convert("RGBA"); ms=ms.crop((95,0,min(1820,ms.width),min(1130,ms.height))); ms=ms.resize((460,int(ms.height*460/ms.width)),Image.LANCZOS).rotate(8,expand=True,resample=Image.BICUBIC)
sh=Image.new("RGBA",im.size,(0,0,0,0)); a=ms.split()[-1]; blk=Image.new("RGBA",ms.size,(0,0,0,128)); sh.paste(blk,(int(1010-ms.width/2),int(240-ms.height/2)+10),a); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
im.alpha_composite(ms,(int(1010-ms.width/2),int(240-ms.height/2)))
z=chara(Z,355); im.alpha_composite(z,(-30,355)); m=chara(M,238,.56); im.alpha_composite(m,(842,H-m.height))
fit_text(im,(64,78,846,235),"カノン進行","serif","#FFE4A1","#0D0E18",5); fit_text(im,(268,257,742,393),"って何？","black","#FFF9EF","#0D0E18",6)
im.convert("RGB").save("build_thumb/c3.jpg",quality=92)
# 一覧（右に360px）
sheet=Image.new("RGB",(1280+400,3*740),(40,40,40))
for i in range(3):
    a=Image.open(f"build_thumb/c{i+1}.jpg"); sheet.paste(a,(0,i*740)); sheet.paste(a.resize((360,203),Image.LANCZOS),(1300,i*740+20))
sheet.save("build_thumb/c_sheet.jpg",quality=85)
