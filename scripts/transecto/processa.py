import sys,os,csv,json,time,numpy as np,cv2
from prep import *
from prep2 import plates
OUT=os.path.expanduser("~/mnt/2026-11-26/_transecto")
for d in ("web","mascaras","rua"): os.makedirs(OUT+"/"+d,exist_ok=True)
def fix_sky(bs,s):
    hsv=cv2.cvtColor(bs,cv2.COLOR_BGR2HSV); S=hsv[...,1]; V=hsv[...,2]
    b,g,r=[bs[...,i].astype(np.int16) for i in range(3)]
    grad=cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.cvtColor(bs,cv2.COLOR_BGR2GRAY),cv2.CV_32F,ksize=3)),(0,0),6)
    h=s.shape[0]; pitch=np.broadcast_to(70-(np.arange(h)[:,None]+0.5)/h*84,s.shape)
    s=s.copy()
    veg=(s==8)|(s==9)
    s[veg&(g-np.maximum(r,b)<4)&(V>125)&(S<70)&(grad<35)&(pitch>3)]=10
    s[np.isin(s,[0,1])&(pitch>8)]=np.where(S[np.isin(s,[0,1])&(pitch>8)]<50,10,2)
    built=np.isin(s,[2,3,4]).astype(np.uint8)
    n,lab,stats,_=cv2.connectedComponentsWithStats(built,connectivity=8)
    row10=int((70-10)/84*h)
    for i in range(1,n):
        x,y,w,hh,a=stats[i]
        m=lab==i
        if y+hh<row10 and S[m].mean()<40: s[m]=10          # mancha flutuante cinza no ceu
        else:
            mm=m&(pitch>20)&(S<45)&(V>140)&(grad<8); s[mm]=10
    return s
def blur_box(img,x,y,w,h,pad=0.35):
    H,W=img.shape[:2]; x0=max(0,int(x-w*pad)); y0=max(0,int(y-h*pad)); x1=min(W,int(x+w*(1+pad))); y1=min(H,int(y+h*(1+pad)))
    if x1-x0<2 or y1-y0<2: return
    k=max(9,int(max(x1-x0,y1-y0)*0.6)|1); img[y0:y1,x0:x1]=cv2.GaussianBlur(img[y0:y1,x0:x1],(k,k),0)
CL={"verde":[8,9],"ceu":[10],"edificacao":[2,3,4],"via":[0],"calcada":[1],"veiculos":[13,14,15,16,17,18],"pessoas":[11,12],"mobiliario":[5,6,7]}
def run(names):
    fcsv=OUT+"/rua/indicadores_fotos.csv"; done=set()
    if os.path.exists(fcsv): done={r["arquivo"] for r in csv.DictReader(open(fcsv))}
    cols=["arquivo"]+list(CL)+["n_rostos","n_cabecas","n_placas"]
    f=open(fcsv,"a",newline=""); w=csv.DictWriter(f,cols)
    if not done and os.path.getsize(fcsv)==0: w.writeheader()
    for n in names:
        if n in done: continue
        c=crop(n); s=segment(c); small=cv2.resize(c,(s.shape[1],s.shape[0]),interpolation=cv2.INTER_AREA); s=fix_sky(small,s)
        h=s.shape[0]; wt=np.cos(np.radians(70-(np.arange(h)+0.5)/h*84))[:,None]*np.ones((1,s.shape[1])); wt/=wt.sum()
        row={"arquivo":n}
        for k,v in CL.items(): row[k]=round(float(wt[np.isin(s,v)].sum()),4)
        k=c.shape[1]/s.shape[1]
        fs=faces(c)
        for (x,y,ww,hh,sc) in fs: blur_box(c,x,y,ww,hh,0.4)
        nh=0
        nn,lab,stats,_=cv2.connectedComponentsWithStats(np.isin(s,[11,12]).astype(np.uint8),connectivity=8)
        for i in range(1,nn):
            x,y,ww,hh,a=stats[i]
            if hh<12 or a<40: continue
            sw=max(10,int(0.35*hh)); m=lab[y:y+hh,x:x+ww]==i
            for xs in range(0,ww,sw):
                rows=np.where(m[:,xs:xs+sw].any(1))[0]
                if len(rows)<8: continue
                yt,yb=rows[0],rows[-1]; wsl=min(sw,ww-xs)
                blur_box(c,int((x+xs)*k),int((y+yt)*k),int(wsl*k),int((yb-yt)*k*0.28),0.15); nh+=1
        ps=[p for p in plates(c) if 12<=p[2]<=420 and 5<=p[3]<=200 and 1.2<=p[2]/max(1,p[3])<=7]
        for (x,y,ww,hh,sc) in ps: blur_box(c,x,y,ww,hh,0.25)
        row.update(n_rostos=len(fs),n_cabecas=nh,n_placas=len(ps))
        cv2.imwrite(OUT+"/web/"+n[:8]+".jpg",cv2.resize(c,(2400,int(round(c.shape[0]*2400/c.shape[1]))),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,80])
        cv2.imwrite(OUT+"/mascaras/"+n[:8]+".png",cv2.resize(s,(768,int(round(h*768/s.shape[1]))),interpolation=cv2.INTER_NEAREST))
        w.writerow(row); f.flush()
if __name__=="__main__":
    names=[r["arquivo"] for r in csv.DictReader(open(OUT+"/trilha/fotos.csv")) if r["manter"]=="True"]
    if '--reset' in sys.argv: open(OUT+'/rua/indicadores_fotos.csv','w').close(); os.remove(OUT+'/rua/indicadores_fotos.csv') if False else None; sys.argv.remove('--reset')
    if len(sys.argv)>1 and sys.argv[1].startswith('par='): p=int(sys.argv[1][4:]); names=[n for i,n in enumerate(names) if i%2==p]; torch.set_num_threads(2); sys.argv=sys.argv[:1]
    if len(sys.argv)>1: names=sys.argv[1:]
    t=time.time(); run(names); print("ok",len(names),"%.0fs"%(time.time()-t))
