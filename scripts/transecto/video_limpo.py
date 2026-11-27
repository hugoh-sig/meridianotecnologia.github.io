import csv,os
from PIL import Image
O=os.path.expanduser("~/mnt/2026-11-26/_transecto/"); FR=os.path.expanduser("~/work/frames_limpo"); os.makedirs(FR,exist_ok=True)
W,H=1280,720
fotos=[r for r in csv.DictReader(open(O+"trilha/fotos.csv")) if r["manter"]=="True"]
for n,f in enumerate(fotos):
    im=Image.open(O+"web/"+f["arquivo"][:8]+".jpg").convert("RGB")
    ch=int(im.height*0.74); cw=int(ch*W/H); x0=(im.width-cw)//2
    im.crop((x0,im.height-ch,x0+cw,im.height)).resize((W,H),Image.LANCZOS).save(FR+"/f%04d.jpg"%n,quality=92)
print(len(fotos))
