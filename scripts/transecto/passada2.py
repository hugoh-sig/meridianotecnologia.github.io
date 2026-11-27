import sys,os,csv,glob,time,numpy as np,cv2
sys.path.insert(0,os.path.expanduser("~/work/models"))
from lpd_yunet import LPD_YuNet
O=os.path.expanduser("~/mnt/2026-11-26/_transecto/"); LOG=os.path.expanduser("~/work/passada2.csv")
done=set(l.split(",")[0] for l in open(LOG)) if os.path.exists(LOG) else set()
M={}
def lpd(img,thr=0.35,tw=640,th=480):
    if (tw,th) not in M: M[(tw,th)]=LPD_YuNet(os.path.expanduser("~/work/models/lpd.onnx"),inputSize=[tw,th],confThreshold=thr)
    m=M[(tw,th)]; out=[]
    for y in range(0,max(1,img.shape[0]-th//3),th-120):
        for x in range(0,max(1,img.shape[1]-tw//3),tw-120):
            t=img[y:y+th,x:x+tw]
            if t.shape[0]<th or t.shape[1]<tw: t=cv2.copyMakeBorder(t,0,th-t.shape[0],0,tw-t.shape[1],cv2.BORDER_CONSTANT)
            for d in m.infer(t):
                p=d[:8].reshape(4,2); out.append((p[:,0].min()+x,p[:,1].min()+y,p[:,0].max()+x,p[:,1].max()+y,float(d[8])))
    return out
FD=cv2.FaceDetectorYN.create(os.path.expanduser("~/work/models/yunet.onnx"),"",(1200,700),0.3,0.3,500)
def blur(img,x0,y0,x1,y1,pad):
    H,W=img.shape[:2]; w=x1-x0; h=y1-y0; a=max(0,int(x0-w*pad)); b=max(0,int(y0-h*pad)); c=min(W,int(x1+w*pad)); d=min(H,int(y1+h*pad))
    if c-a<2 or d-b<2: return
    k=max(9,int(max(c-a,d-b)*0.7)|1); img[b:d,a:c]=cv2.GaussianBlur(img[b:d,a:c],(k,k),0)
t0=time.time(); f=open(LOG,"a")
for p in sorted(glob.glob(O+"web/GSAB*.jpg")):
    n=os.path.basename(p)
    if n in done: continue
    if time.time()-t0>150: break
    im=cv2.imread(p); H,W=im.shape[:2]; y0=int(H*0.55); band=im[y0:]; boxes=[]
    for sc in (1.0,1.6,0.6):
        b2=band if sc==1 else cv2.resize(band,None,fx=sc,fy=sc,interpolation=cv2.INTER_CUBIC if sc>1 else cv2.INTER_AREA)
        for (a,b,c,d,s) in lpd(b2):
            a,b,c,d=a/sc,b/sc+y0,c/sc,d/sc+y0; w=c-a; h=d-b
            if 8<=w<=330 and 4<=h<=150 and 1.2<=w/max(1,h)<=7: boxes.append((a,b,c,d))
    nf=0
    for (ty,tx) in ((y0-80,0),(y0-80,1200)):
        t=im[ty:ty+700,tx:tx+1200]
        if t.shape[0]<700 or t.shape[1]<1200: t=cv2.copyMakeBorder(t,0,700-t.shape[0],0,1200-t.shape[1],cv2.BORDER_CONSTANT)
        _,fs=FD.detect(t)
        if fs is not None:
            for r in fs:
                if r[2]<=140: blur(im,r[0]+tx,r[1]+ty,r[0]+r[2]+tx,r[1]+r[3]+ty,0.4); nf+=1
    for (a,b,c,d) in boxes: blur(im,a,b,c,d,0.3)
    if boxes or nf: cv2.imwrite(p,im,[cv2.IMWRITE_JPEG_QUALITY,88])
    f.write("%s,%d,%d\n"%(n,len(boxes),nf)); f.flush()
print(sum(1 for _ in open(LOG)))
