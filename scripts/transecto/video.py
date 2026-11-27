import csv,json,os,math,sys
from PIL import Image,ImageDraw,ImageFont
O=os.path.expanduser("~/mnt/2026-11-26/_transecto/"); FR=os.path.expanduser("~/work/frames"); os.makedirs(FR,exist_ok=True)
W,H=1920,1080
F=lambda n,s: ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-%s.ttf"%n,s)
fotos=[{"arquivo":f["f"]+".36P","lat":f["lat"],"lon":f["lon"],"dist_m":f["d"]} for f in json.load(open(O+"pacote_site/transecto/dados/transecto.json"))["fotos"]]
cz={int(r["seg"]):r for r in csv.DictReader(open(O+"pacote_site/transecto/dados/cruzamento_segmentos.csv"))}
N=len(cz); 
series=[("Verde visto da rua","rua_verde",lambda v:"%d%%"%round(v*100),(122,201,110)),
        ("NDVI do satélite","ndvi_atual",lambda v:("%.2f"%v).replace(".",","),(214,226,120)),
        ("Temperatura de superfície","lst_atual",lambda v:("%.1f °C"%v).replace(".",","),(242,154,74))]
vals={k:[float(cz[s][k]) for s in range(N)] for _,k,_,_ in series}
def interp(k,d):
    x=d/50-0.5; i=max(0,min(N-2,int(math.floor(x)))); t=max(0,min(1,x-i)); return vals[k][i]*(1-t)+vals[k][i+1]*t
DT=float(fotos[-1]["dist_m"])
# ---- mapa
b=json.load(open(O+"orbital/corredor.json")); ndvi=Image.open(O+"orbital/camada_ndvi_atual.png").convert("RGB"); mw,mh=ndvi.size
my=lambda lat: math.log(math.tan(math.pi/4+math.radians(lat)/2))
def pxy(lon,lat): return ((lon-b["oeste"])/(b["leste"]-b["oeste"])*mw,(my(b["norte"])-my(lat))/(my(b["norte"])-my(b["sul"]))*mh)
P=[pxy(float(f["lon"]),float(f["lat"])) for f in fotos]
xs=[p[0] for p in P]; ys=[p[1] for p in P]; MW,MH=470,264
cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2; sw=(max(xs)-min(xs))*1.12; sh=sw*MH/MW
if sh<(max(ys)-min(ys))*1.25: sh=(max(ys)-min(ys))*1.25; sw=sh*MW/MH
box=(cx-sw/2,cy-sh/2,cx+sw/2,cy+sh/2)
mapa=ndvi.crop(tuple(int(v) for v in box)).resize((MW,MH),Image.LANCZOS)
mapa=Image.blend(mapa,Image.new("RGB",(MW,MH),(20,33,28)),0.25)
Q=[((p[0]-box[0])/sw*MW,(p[1]-box[1])/sh*MH) for p in P]
# ---- camada estatica
PX,PY=40,128; CX0=PX+MW+36; CW=W-CX0-40; RH=88
base=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(base)
for y in range(140): d.line([(0,H-1-y),(W,H-1-y)],fill=(10,18,15,int(120*(1-y/140)**1.5)))
for y in range(520): d.line([(0,y),(W,y)],fill=(10,18,15,int(225*(1-y/520)**1.6)))
d.text((40,34),"TRANSECTO BH",font=F("Black",30),fill=(255,255,255,255))
d.text((40,74),"4,5 km · rua e satélite na mesma medida",font=F("Medium",25),fill=(255,255,255,255))
d.rounded_rectangle([CX0-22,PY-14,W-26,PY+MH+8],radius=10,fill=(12,20,17,205))
base.paste(mapa,(PX,PY)); d.rectangle([PX,PY,PX+MW,PY+MH],outline=(255,255,255,90),width=1)
d.line([(PX+x,PY+y) for x,y in Q],fill=(20,33,28,255),width=6); d.line([(PX+x,PY+y) for x,y in Q],fill=(255,255,255,235),width=2)
d.text((PX+10,PY+MH-28),"NDVI · Sentinel-2",font=F("Semibold",17),fill=(255,255,255,235))
curves=[]
for i,(lab,k,fmt,col) in enumerate(series):
    y0=PY+i*RH; v=vals[k]; lo,hi=min(v),max(v)
    pts=[(CX0+(s+0.5)/N*CW, y0+RH-12-(v[s]-lo)/(hi-lo)*(RH-46)) for s in range(N)]
    d.line(pts,fill=col+(255,),width=4,joint="curve")
    d.text((CX0,y0),lab,font=F("Semibold",20),fill=(235,240,237,255)); curves.append((y0,lo,hi))
    d.line([(CX0,y0+RH-4),(CX0+CW,y0+RH-4)],fill=(255,255,255,40),width=1)
d.text((W-40,34),"Meridiano Tecnologia",font=F("Semibold",22),fill=(255,255,255,230),anchor="ra")
fv=F("Bold",26); fk=F("Bold",24)
a0,a1=int(sys.argv[1]),int(sys.argv[2])
for n in range(a0,min(a1,len(fotos))):
    f=fotos[n]; im=Image.open(O+"web2/"+f["arquivo"][:8]+".jpg").convert("RGB")
    ch=int(im.height*0.70); cw=int(ch*W/H); x0=(im.width-cw)//2; im=im.crop((x0,im.height-ch,x0+cw,im.height)).resize((W,H),Image.LANCZOS).convert("RGBA")
    im.alpha_composite(base); dd=ImageDraw.Draw(im); dist=float(f["dist_m"])
    dd.line([(PX+x,PY+y) for x,y in Q[:n+1]]+[(PX+Q[n][0],PY+Q[n][1])],fill=(255,90,60,255),width=5)
    qx,qy=PX+Q[n][0],PY+Q[n][1]; dd.ellipse([qx-9,qy-9,qx+9,qy+9],fill=(255,90,60,255),outline=(255,255,255,255),width=3)
    xc=CX0+dist/DT*CW
    dd.line([(xc,PY),(xc,PY+3*RH-4)],fill=(255,255,255,200),width=2)
    for (lab,k,fmt,col),(y0,lo,hi) in zip(series,curves):
        v=interp(k,dist); yy=y0+RH-12-(v-lo)/(hi-lo)*(RH-46)
        dd.ellipse([xc-7,yy-7,xc+7,yy+7],fill=col+(255,),outline=(255,255,255,255),width=2)
        dd.text((CX0+CW,y0-3),fmt(v),font=fv,fill=col+(255,),anchor="ra")
    dd.text((W-40,66),("km %.2f"%(dist/1000)).replace(".",","),font=fk,fill=(255,255,255,255),anchor="ra")
    im.convert("RGB").save(FR+"/f%04d.jpg"%n,quality=92)
print("ok",a0,a1)
